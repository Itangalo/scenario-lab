"""Forcing and suppressing events in named turns (--force-event EVENT_ID@TURN).

A forced event fires in its turn whatever its condition, eligibility gate,
probability and one-shot status, and whether or not the events step listed
it; it wins its event group. Specs are validated before any LLM call, and the
overrides are recorded in config.json and the evaluation artifacts.
"""

import argparse
import json

import pytest

from scenario_lab.causal import _override_mode_for_event
from scenario_lab.cli import build_batch_run_command, resolve_run_event_overrides
from scenario_lab.event_forcing import build_event_overrides, parse_override_spec
from scenario_lab.event_groups import EventGroup
from scenario_lab.llm import MockLLMClient
from scenario_lab.loader import load_scenario
from scenario_lab.models import EventOverride, EventOverrides
from scenario_lab.orchestrator import Orchestrator
from scenario_lab.output import OutputManager


@pytest.fixture
def scenario():
    return load_scenario("scenarios/sweden-ai-2030")


def _client(payload) -> MockLLMClient:
    return MockLLMClient(
        {"list of potential external events looks like this": json.dumps(payload)}
    )


def _run_events(scenario, tmp_path, payload, turn=1):
    scenario.config.random_seed = 5
    om = OutputManager(scenario, tmp_path)
    om.run_dir = tmp_path / "run-test"
    om.run_dir.mkdir(parents=True, exist_ok=True)
    orchestrator = Orchestrator(scenario, _client(payload), output_manager=om)
    triggered = orchestrator._run_events_step(turn=turn)
    evaluations = json.loads(
        (om.run_dir / f"turn-{turn:02d}" / "1-event-evaluations.json").read_text(encoding="utf-8")
    )
    return triggered, evaluations


def _event(scenario, event_id):
    return next(e for e in scenario.events if e.id == event_id)


# ---------------------------------------------------------------------------
# Parsing and validation
# ---------------------------------------------------------------------------


class TestParsing:
    def test_id_at_turn(self):
        assert parse_override_spec("x@3", "--force-event", None) == EventOverride("x", 3)

    def test_bare_id_needs_a_turn_outside_branch(self):
        with pytest.raises(ValueError, match="needs a turn"):
            parse_override_spec("x", "--force-event", None)

    def test_bare_id_takes_the_default_turn_in_branch(self):
        assert parse_override_spec("x", "--force-event", 4) == EventOverride("x", 4)

    @pytest.mark.parametrize("spec", ["x@", "@3", "x@0", "x@-1", "x@two", "x@1.5"])
    def test_malformed(self, spec):
        with pytest.raises(ValueError, match="Malformed"):
            parse_override_spec(spec, "--force-event", None)


class TestValidation:
    def test_valid_specs(self, scenario):
        overrides = build_event_overrides(
            ["ai_breakthrough@2", "ai_breakthrough@2"], ["strike@3"], scenario, 1, 10
        )
        assert overrides.force == [EventOverride("ai_breakthrough", 2)]  # deduplicated
        assert overrides.suppress == [EventOverride("strike", 3)]

    def test_no_specs_is_none(self, scenario):
        assert build_event_overrides(None, None, scenario, 1, 10) is None

    def test_unknown_id(self, scenario):
        with pytest.raises(ValueError, match="unknown event id"):
            build_event_overrides(["nope@1"], None, scenario, 1, 10)

    def test_emergent_cannot_be_forced(self, scenario):
        with pytest.raises(ValueError, match="emergent events"):
            build_event_overrides(["emergent_coup@1"], None, scenario, 1, 10)

    @pytest.mark.parametrize("turn", [0, 11])
    def test_turn_outside_run(self, scenario, turn):
        spec = f"strike@{turn}"
        with pytest.raises(ValueError):
            build_event_overrides([spec], None, scenario, 1, 10)

    def test_turn_respects_turns_flag(self, scenario):
        args = argparse.Namespace(turns=2, force_event=["strike@3"], suppress_event=None)
        with pytest.raises(ValueError, match=r"outside the turns this command runs \(1\.\.2\)"):
            resolve_run_event_overrides(args, scenario)

    def test_forced_and_suppressed_same_turn(self, scenario):
        with pytest.raises(ValueError, match="both forced and suppressed"):
            build_event_overrides(["strike@2"], ["strike@2"], scenario, 1, 10)

    def test_two_forced_members_of_one_group(self, scenario):
        scenario.config.event_groups = [
            EventGroup(id="taiwan", members=("taiwan_blockade", "taiwan_blockade_deescalation"))
        ]
        with pytest.raises(ValueError, match="mutually exclusive event group 'taiwan'"):
            build_event_overrides(
                ["taiwan_blockade@2", "taiwan_blockade_deescalation@2"], None, scenario, 1, 10
            )
        # Different turns are fine.
        build_event_overrides(
            ["taiwan_blockade@2", "taiwan_blockade_deescalation@3"], None, scenario, 1, 10
        )

    def test_every_error_reported_at_once(self, scenario):
        with pytest.raises(ValueError) as info:
            build_event_overrides(["nope@1", "strike"], None, scenario, 1, 10)
        assert "unknown event id" in str(info.value)
        assert "needs a turn" in str(info.value)


# ---------------------------------------------------------------------------
# Orchestrator behaviour
# ---------------------------------------------------------------------------


class TestForcedEventFires:
    def test_fires_when_unlisted(self, scenario, tmp_path):
        scenario.config.event_overrides = EventOverrides.single_turn(2, force=["strike"])
        triggered, evaluations = _run_events(scenario, tmp_path, [], turn=2)
        assert [e["id"] for e in triggered] == ["strike"]
        entry = next(e for e in evaluations if e["id"] == "strike")
        assert entry["forced"] is True
        assert entry["triggered"] is True
        assert entry["unlisted_by_model"] is True
        assert entry["probability"] is None
        assert {"turn": 2, "id": "strike"} in scenario.event_log

    def test_only_in_its_turn(self, scenario, tmp_path):
        scenario.config.event_overrides = EventOverrides.single_turn(2, force=["strike"])
        triggered, _ = _run_events(scenario, tmp_path, [], turn=1)
        assert triggered == []

    def test_overrides_eligibility_gate(self, scenario, tmp_path):
        _event(scenario, "strike").eligible = "turn == 99"
        scenario.config.event_overrides = EventOverrides.single_turn(1, force=["strike"])
        payload = [{"id": "strike", "probability": 0.0}]
        triggered, evaluations = _run_events(scenario, tmp_path, payload)
        assert [e["id"] for e in triggered] == ["strike"]
        entry = next(e for e in evaluations if e["id"] == "strike")
        assert entry["forced"] is True and "skipped" not in entry
        assert entry["forced_past"] == ["eligibility gate: turn == 99"]

    def test_overrides_can_repeat(self, scenario, tmp_path):
        event = _event(scenario, "general_election_2026")
        event.can_repeat = False
        event.occurred = True
        scenario.config.event_overrides = EventOverrides.single_turn(
            3, force=["general_election_2026"]
        )
        payload = [{"id": "general_election_2026", "probability": 0.2}]
        triggered, evaluations = _run_events(scenario, tmp_path, payload, turn=3)
        assert [e["id"] for e in triggered] == ["general_election_2026"]
        entry = next(e for e in evaluations if e["id"] == "general_election_2026")
        assert entry["forced_past"] == ["already occurred and cannot repeat"]

    def test_other_events_roll_normally(self, scenario, tmp_path):
        scenario.config.event_overrides = EventOverrides.single_turn(1, force=["strike"])
        payload = [
            {"id": "ai_breakthrough", "probability": 1.0},
            {"id": "ai_stall", "probability": 0.0},
        ]
        triggered, evaluations = _run_events(scenario, tmp_path, payload)
        assert {e["id"] for e in triggered} == {"ai_breakthrough", "strike"}
        by_id = {e["id"]: e for e in evaluations}
        assert "forced" not in by_id["ai_breakthrough"]
        assert by_id["ai_stall"]["triggered"] is False

    def test_suppressed_in_named_turn(self, scenario, tmp_path):
        scenario.config.event_overrides = EventOverrides(
            suppress=[EventOverride("ai_breakthrough", 2)]
        )
        payload = [{"id": "ai_breakthrough", "probability": 1.0}]
        triggered, _ = _run_events(scenario, tmp_path, payload, turn=2)
        assert triggered == []


class TestGroups:
    @pytest.fixture
    def grouped(self, scenario):
        scenario.config.event_groups = [
            EventGroup(
                id="taiwan",
                members=("taiwan_blockade", "taiwan_blockade_deescalation"),
                resolution="exactly_one",
                due_turns=(4,),
                default="taiwan_blockade_deescalation",
            )
        ]
        return scenario

    def test_forced_member_wins_listed(self, grouped, tmp_path):
        grouped.config.event_overrides = EventOverrides.single_turn(4, force=["taiwan_blockade"])
        payload = [
            {"id": "taiwan_blockade", "probability": 0.0},
            {"id": "taiwan_blockade_deescalation", "probability": 1.0},
        ]
        triggered, evaluations = _run_events(grouped, tmp_path, payload, turn=4)
        assert [e["id"] for e in triggered] == ["taiwan_blockade"]
        by_id = {e["id"]: e for e in evaluations}
        assert by_id["taiwan_blockade"]["forced"] is True
        assert by_id["taiwan_blockade"]["group_basis"] == "forced"
        assert by_id["taiwan_blockade_deescalation"]["suppressed_by_group"] == "taiwan"

    def test_forced_member_fires_outside_due_turns_and_unlisted(self, grouped, tmp_path):
        grouped.config.event_overrides = EventOverrides.single_turn(2, force=["taiwan_blockade"])
        payload = [{"id": "taiwan_blockade_deescalation", "probability": 1.0}]
        triggered, evaluations = _run_events(grouped, tmp_path, payload, turn=2)
        assert [e["id"] for e in triggered] == ["taiwan_blockade"]
        forced = [e for e in evaluations if e.get("id") == "taiwan_blockade"]
        assert len(forced) == 1
        assert forced[0]["forced"] is True and forced[0]["unlisted_by_model"] is True
        other = next(e for e in evaluations if e["id"] == "taiwan_blockade_deescalation")
        assert other["triggered"] is False

    def test_suppressed_default_fires_nothing(self, grouped, tmp_path):
        grouped.config.event_overrides = EventOverrides.single_turn(
            4, suppress=["taiwan_blockade_deescalation"]
        )
        triggered, _ = _run_events(grouped, tmp_path, [], turn=4)
        assert triggered == []


# ---------------------------------------------------------------------------
# Recording and plumbing
# ---------------------------------------------------------------------------


class TestRecording:
    def test_config_json_records_overrides(self, scenario, tmp_path):
        scenario.config.event_overrides = EventOverrides(
            force=[EventOverride("strike", 2)], suppress=[EventOverride("ai_stall", 3)]
        )
        om = OutputManager(scenario, tmp_path)
        run_dir = om.start_run()
        config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
        assert config["event_overrides"] == {
            "force": [{"id": "strike", "turn": 2}],
            "suppress": [{"id": "ai_stall", "turn": 3}],
        }

    def test_round_trip(self):
        overrides = EventOverrides(force=[EventOverride("a", 1)], suppress=[EventOverride("b", 2)])
        assert EventOverrides.from_dict(overrides.to_dict()) == overrides

    def test_reads_legacy_branch_shape(self):
        legacy = {"turn": 4, "force": ["a"], "suppress": ["b"]}
        assert EventOverrides.from_dict(legacy) == EventOverrides.single_turn(
            4, force=["a"], suppress=["b"]
        )

    def test_unreadable_is_none(self):
        assert EventOverrides.from_dict(None) is None
        assert EventOverrides.from_dict({"force": [], "suppress": []}) is None

    def test_causal_reads_both_shapes(self):
        assert _override_mode_for_event({"event_overrides": {"turn": 2, "force": ["a"]}}, "a") == "force"
        new = {"event_overrides": {"force": [], "suppress": [{"id": "a", "turn": 2}]}}
        assert _override_mode_for_event(new, "a") == "suppress"

    def test_batch_run_forwards_specs(self, tmp_path):
        args = argparse.Namespace(
            turns=None, model=None, validate=False, seed=None, log_llm_io=False,
            output_subdir=None, override=None,
            force_event=["a@1", "b@2"], suppress_event=["c@3"],
        )
        command = build_batch_run_command(tmp_path, args)
        assert command[-6:] == [
            "--force-event", "a@1", "--force-event", "b@2", "--suppress-event", "c@3"
        ]


class TestCliValidation:
    def test_run_rejects_bad_spec_before_any_llm_call(self, capsys):
        from scenario_lab.cli import main
        import sys

        argv = sys.argv
        sys.argv = [
            "scenario_lab.cli", "run", "scenarios/sweden-ai-2030",
            "--force-event", "nope@1", "--skip-model-checks",
        ]
        try:
            assert main() == 1
        finally:
            sys.argv = argv
        assert "unknown event id" in capsys.readouterr().out
