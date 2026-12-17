"""Tests for the facilitator and admin tools (scenario_lab/admin.py).

Same MockLLMClient fixtures as test_facilitator.py, so no network is needed.
"""

import json
import shutil
import threading
import urllib.request
from pathlib import Path

import pytest

import scenario_lab.facilitator as fac
from scenario_lab import admin
from scenario_lab.facilitator import (
    LiveError,
    create_server,
    game_state,
    prepare_turn,
    resolve_turn,
    turn_payload,
)
from scenario_lab.live import read_inject_queue, read_menus
from scenario_lab.llm import MockLLMClient

MENU_JSON = json.dumps([
    {"title": "Sign the accord", "text": "The actor signs the accord this turn."},
    {"title": "Hold back", "text": "The actor waits and watches this turn."},
])

METRICS_MD = """## Metrics

```json
{"frontier_capability": 34, "governance_strength": 37, "us_china_cooperation": 39, "public_trust": 48}
```

## Narrative

The teams made their moves.

## Notepad

Live turn resolved from team picks.
"""


def _mock() -> MockLLMClient:
    return MockLLMClient(
        {
            "list of potential external events": "[]",
            "propose at most": MENU_JSON,
            "A JSON object describing all metrics": METRICS_MD,
            "CURRENT NARRATIVE": "Live turn summarized.",
        }
    )


@pytest.fixture
def scenario_dir(tmp_path, monkeypatch):
    dest = tmp_path / "live-toy-example"
    shutil.copytree(
        Path("scenarios/live-toy-example"), dest, ignore=shutil.ignore_patterns("runs")
    )
    monkeypatch.setattr(fac, "LLM_CLIENT", _mock())
    return dest


@pytest.fixture
def game(scenario_dir):
    return prepare_turn(str(scenario_dir), turn=1, max_options=3)["run_dir"]


def _all_picks(run: str, turn: int) -> dict[str, str]:
    return {aid: "1" for aid in read_menus(Path(run), turn)}


def _events(run: str, turn: int) -> list[dict]:
    return json.loads((Path(run) / f"turn-{turn:02d}" / "1-events.json").read_text())


# --- paths and metadata ----------------------------------------------------


def test_within_rejects_paths_outside_root(tmp_path):
    inside = tmp_path / "a" / "b"
    assert admin.within(tmp_path, inside) == inside.resolve()
    with pytest.raises(LiveError):
        admin.within(tmp_path / "a", tmp_path / "elsewhere")


def test_run_meta_label_and_archive(game):
    admin.set_run_meta(game, label="Rehearsal", archived=True)
    assert admin.read_meta(Path(game)) == {"label": "Rehearsal", "archived": True}
    admin.set_run_meta(game, label="", archived=False)
    assert admin.read_meta(Path(game)) == {}
    assert not (Path(game) / admin.META_FILENAME).exists()


def test_archived_games_are_hidden_from_the_start_screen(scenario_dir, game):
    assert len(fac.list_runs(str(scenario_dir))) == 1
    admin.set_run_meta(game, archived=True)
    assert fac.list_runs(str(scenario_dir)) == []


# --- inspector ---------------------------------------------------------------


def test_inspect_scenario_names_metrics_events_and_validation(scenario_dir, game):
    info = admin.inspect_scenario(str(scenario_dir))
    assert info["name"] == "Live Toy Example"
    assert all("name" in m for m in info["metrics"])
    assert all("title" in e and "card" in e for e in info["events"])
    assert "errors" in info["validation"]
    assert info["run_counts"]["live"] == 1
    assert info["has_workshop"] is True


def test_list_all_scenarios_includes_non_live(tmp_path):
    (tmp_path / "plain").mkdir()
    (tmp_path / "plain" / "scenario.yaml").write_text("name: Plain\n")
    found = admin.list_all_scenarios(tmp_path)
    assert found == [{"id": str(tmp_path / "plain"), "name": "Plain", "description": "", "live": False}]


# --- events added by the facilitator ------------------------------------------


def test_add_listed_event_to_current_turn_rewrites_the_turn(game, scenario_dir):
    info = admin.game_events(game)
    event_id = info["events"][0]["id"]
    admin.add_event(game, 1, event_id=event_id, llm_client=_mock())
    events = _events(game, 1)
    assert any(e["id"] == event_id and e["injected"] for e in events)
    briefing = (Path(game) / "turn-01" / "live" / "briefing.md").read_text()
    assert info["events"][0]["title"] in briefing
    current = admin.game_events(game)["current"]
    assert any(e["id"] == event_id and e["injected"] for e in current)


def test_add_new_event_shows_its_title_and_reaches_the_game_master(game):
    admin.add_event(
        game, 1, title="Cable cut", description="A subsea cable is cut.",
        rewrite_options=False, llm_client=_mock(),
    )
    payload = turn_payload(game, 1)
    card = next(e for e in payload["events"] if e["id"] == "inject_cable_cut")
    assert card["title"] == "Cable cut" and card["emergent"] is False
    assert "Cable cut" in (Path(game) / "turn-01" / "live" / "briefing.md").read_text()
    from scenario_lab.live import open_live_state
    from scenario_lab.prompts import PromptBuilder

    scenario, _ = open_live_state(Path(game), 1)
    text = PromptBuilder(scenario)._format_triggered_events(_events(game, 1))
    assert "**Cable cut:** A subsea cable is cut." in text


def test_queued_event_joins_the_next_turn(game):
    admin.add_event(game, 2, title="Summit", description="A summit is called.")
    assert "2" in read_inject_queue(Path(game))
    resolve_turn(game, 1, _all_picks(game, 1))
    assert any(e["id"] == "inject_summit" for e in _events(game, 2))
    assert read_inject_queue(Path(game)) == {}


def test_remove_event_only_for_facilitator_events(game):
    admin.add_event(game, 1, title="Leak", description="A model leaks.", rewrite_options=False)
    admin.remove_event(game, 1, "inject_leak", rewrite_options=False)
    assert not any(e["id"] == "inject_leak" for e in _events(game, 1))
    admin.add_event(game, 3, title="Later", description="Something later.")
    admin.remove_event(game, 3, "inject_later")
    assert read_inject_queue(Path(game)) == {}


def test_add_event_refuses_resolved_turns(game):
    resolve_turn(game, 1, _all_picks(game, 1))
    with pytest.raises(LiveError):
        admin.add_event(game, 1, title="Too late", description="x")


# --- undo, rewrite and branch ---------------------------------------------------


def test_rewrite_options_for_one_team_keeps_the_others(game, monkeypatch):
    menus = read_menus(Path(game), 1)
    first, *rest = list(menus)
    monkeypatch.setattr(fac, "LLM_CLIENT", MockLLMClient({
        "list of potential external events": "[]",
        "propose at most": json.dumps([{"title": "Fresh idea", "text": "Something new."}]),
    }))
    admin.rewrite_options(game, 1, actors=[first], llm_client=fac.LLM_CLIENT)
    after = read_menus(Path(game), 1)
    assert after[first].options[0].title == "Fresh idea"
    for aid in rest:
        assert after[aid].options[0].title == menus[aid].options[0].title


def test_undo_reopens_the_last_turn_and_keeps_a_backup(game):
    resolve_turn(game, 1, _all_picks(game, 1))
    assert game_state(game)["pending_turn"] == 2
    result = admin.undo_last_turn(game)
    state = game_state(game)
    assert state["pending_turn"] == 1 and state["completed_turns"] == 0
    assert not (Path(game) / "turn-02").exists()
    assert (Path(result["backup"]) / "turn-02").is_dir()
    summary = json.loads((Path(game) / "summary.json").read_text())
    assert summary["history"] == [] and summary["total_turns"] == 0
    resolve_turn(game, 1, {aid: "2" for aid in read_menus(Path(game), 1)})
    assert game_state(game)["completed_turns"] == 1


def test_undo_requeues_events_added_to_the_removed_turn(game):
    resolve_turn(game, 1, _all_picks(game, 1))
    admin.add_event(game, 2, title="Leak", description="A leak.", rewrite_options=False)
    admin.undo_last_turn(game)
    assert [e["id"] for e in read_inject_queue(Path(game))["2"]] == ["inject_leak"]


def test_undo_without_resolved_turn_fails(game):
    with pytest.raises(LiveError):
        admin.undo_last_turn(game)


def test_branch_replays_a_turn_in_a_new_game(game):
    resolve_turn(game, 1, _all_picks(game, 1))
    resolve_turn(game, 2, _all_picks(game, 2))
    result = admin.branch_game(game, 2)
    child = result["run_dir"]
    assert child != game
    state = game_state(child)
    assert state["completed_turns"] == 1 and state["pending_turn"] == 2
    assert read_menus(Path(child), 2).keys() == read_menus(Path(game), 2).keys()
    assert admin.read_meta(Path(child))["branched_from"] == {"run": Path(game).name, "turn": 2}
    assert game_state(game)["completed_turns"] == 2  # original untouched


# --- dry run -------------------------------------------------------------------------


def test_dry_run_plays_the_whole_game(scenario_dir, monkeypatch):
    mock = _mock()
    mock.responses["which actions you want to take during the turn"] = (
        "## Actions\n\nThe actor carries on with its current plans."
    )
    monkeypatch.setattr(fac, "LLM_CLIENT", mock)
    actors = [a["id"] for a in fac.target_info(str(scenario_dir))["actors"]]
    result = admin.dry_run(str(scenario_dir), actors[:2], max_options=2)
    run = Path(result["run_dir"])
    max_turns = fac.target_info(str(scenario_dir))["max_turns"]
    assert result["turns"] == max_turns
    assert len(result["timings"]) == max_turns + 1
    assert admin.read_meta(run)["dry_run"]["picker"] == "random"


# --- debrief ----------------------------------------------------------------------------


def _fake_sim(
    scenario_dir: Path, folder: str, name: str, values: list[float],
    version: str = "scenario.yaml", model: "str | None" = None,
) -> None:
    run = scenario_dir / "runs" / folder / name
    (run / "turn-01").mkdir(parents=True)
    if model is None:
        live = next((scenario_dir / "runs").glob("live-*"))
        model = json.loads((live / "config.json").read_text())["llm"]["actors"]
    config = {"scenario_source": str(scenario_dir / version), "llm": {"actors": model}}
    (run / "config.json").write_text(json.dumps(config))
    history = [
        {"turn": i + 1, "metrics": {"public_trust": v}} for i, v in enumerate(values)
    ]
    (run / "summary.json").write_text(json.dumps({"status": "completed", "history": history}))
    (run / "turn-01" / "1-events.json").write_text(json.dumps([{"id": "x_event"}]))


def test_debrief_places_the_game_among_simulated_runs(scenario_dir, game):
    resolve_turn(game, 1, _all_picks(game, 1))
    for i, v in enumerate([10, 20, 30, 40]):
        _fake_sim(scenario_dir, "batch-a", f"run-20260101-00000{i}", [v])
    _fake_sim(scenario_dir, "batch-b", "run-20260101-000009", [90])
    # Not comparable by default: another version, and another model.
    (scenario_dir / "variants").mkdir(exist_ok=True)
    (scenario_dir / "variants" / "arm.yaml").write_text("base: ../scenario.yaml\nname: Arm\n")
    _fake_sim(scenario_dir, "batch-b", "run-20260101-000010", [5], version="variants/arm.yaml")
    _fake_sim(scenario_dir, "batch-c", "run-20260101-000011", [5], model="other:model")
    report = admin.debrief(game)
    assert report["runs"] == 5 and report["total_runs"] == 7
    assert report["matching"]["runs"] == 5
    trust = next(m for m in report["metrics"] if m["id"] == "public_trust")
    assert trust["final"]["value"] == 48 and trust["final"]["n"] == 5
    assert trust["final"]["percentile"] == 80
    assert trust["bands"][1]["n"] == 5
    assert any(e["id"] == "x_event" and e["share"] == 1.0 for e in report["events"])
    only_a = admin.debrief(game, batch="batch-a|scenario.yaml")
    assert only_a["runs"] == 4
    assert {s["id"] for s in only_a["sets"]} == {
        "batch-a|scenario.yaml", "batch-b|scenario.yaml", "batch-b|variants/arm.yaml", "batch-c|scenario.yaml",
    }
    assert admin.debrief(game, batch="all")["runs"] == 7


def test_debrief_compares_a_live_variant_with_its_base(scenario_dir):
    (scenario_dir / "live").mkdir()
    (scenario_dir / "live" / "room.yaml").write_text(
        "base: ../scenario.yaml\nname: Room\nworkshop:\n  tone: plain\n"
    )
    run = prepare_turn(str(scenario_dir / "live" / "room.yaml"), turn=1, max_options=3)["run_dir"]
    resolve_turn(run, 1, _all_picks(run, 1))
    _fake_sim(scenario_dir, "batch-a", "run-20260101-000001", [10])
    assert admin.debrief(run)["runs"] == 1


# --- archive and batches -----------------------------------------------------------------


def test_archive_lists_games_and_batches(scenario_dir, game):
    _fake_sim(scenario_dir, "batch-a", "run-20260101-000001", [10])
    listing = admin.archive_listing(str(scenario_dir))
    assert [g["run_dir"] for g in listing["games"]] == [game]
    assert listing["batches"][0]["id"] == "batch-a"
    assert listing["batches"][0]["completed"] == 1


def test_start_batch_needs_confirmation_above_a_dollar(scenario_dir, monkeypatch):
    monkeypatch.setattr(admin, "estimate_target", lambda t, n=None: {"per_run_usd": 0.5})
    out = admin.start_batch(str(scenario_dir), repeat=10, name="try")
    assert out == {"needs_confirm": True, "estimate_usd": 5.0, "per_run_usd": 0.5}


def test_start_batch_rejects_unsafe_names(scenario_dir):
    with pytest.raises(LiveError):
        admin.start_batch(str(scenario_dir), repeat=1, name="../escape")


# --- HTTP ----------------------------------------------------------------------------------


def _req(server, path, body=None):
    port = server.server_address[1]
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data,
        headers={"Content-Type": "application/json"} if data else {},
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def test_http_admin_endpoints(tmp_path, scenario_dir, game):
    server = create_server(port=0, scenarios_dir=tmp_path)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/admin") as r:
            assert "Workshop desk" in r.read().decode()
        status, body = _req(server, "/api/admin/scenarios")
        assert status == 200 and body["scenarios"][0]["name"] == "Live Toy Example"
        status, body = _req(server, f"/api/admin/scenario?path={scenario_dir}")
        assert status == 200 and body["name"] == "Live Toy Example"
        status, body = _req(server, f"/api/game-events?run={game}")
        assert status == 200 and body["pending_turn"] == 1
        status, body = _req(server, "/api/run-meta", {"run": game, "label": "Pilot"})
        assert status == 200 and body["label"] == "Pilot"
        status, body = _req(server, "/api/run-meta", {"run": "/etc", "label": "x"})
        assert status == 400
        status, body = _req(server, f"/api/archive?scenario={scenario_dir}")
        assert status == 200 and body["games"][0]["label"] == "Pilot"
        status, body = _req(server, "/api/undo", {"run": game})
        assert status == 400  # nothing resolved yet
        # The player endpoints refuse paths outside the scenarios folder too.
        outside = str(tmp_path.parent)
        for path in (f"/api/game?run={outside}", f"/api/turn?run={outside}&turn=1",
                     f"/api/target?path={outside}", f"/api/runs?scenario={outside}"):
            status, body = _req(server, path)
            assert status == 400 and "Not inside" in body["error"], path
        status, body = _req(server, "/api/prepare", {"target": outside})
        assert status == 400 and "Not inside" in body["error"]
        status, body = _req(server, "/api/resolve", {"run": outside, "turn": 1, "picks": {}})
        assert status == 400 and "Not inside" in body["error"]
    finally:
        server.shutdown()
        thread.join()


def test_both_pages_have_the_theme_toggle_and_light_palette():
    from scenario_lab.admin_page import ADMIN_HTML
    from scenario_lab.player_page import PLAYER_HTML

    for page in (PLAYER_HTML, ADMIN_HTML):
        assert 'id="theme-btn"' in page
        assert ':root[data-theme="light"]' in page
        assert "prefers-color-scheme: light" in page
        # The stored choice is applied in <head>, before the page draws.
        assert page.index('localStorage.getItem("theme")') < page.index("<body>")


def test_metric_charts_are_clickable_with_a_large_view():
    from scenario_lab.player_page import PLAYER_HTML

    assert 'id="chart-modal"' in PLAYER_HTML
    assert 'data-chart="debrief:' in PLAYER_HTML and 'data-chart="course:' in PLAYER_HTML
    # Full scale: the renderer reads the measure's own min and max, no zoom.
    assert "const lo = c.min, hi = c.max === c.min ? c.min + 1 : c.max;" in PLAYER_HTML


def test_game_stamp_changes_when_the_game_changes(game):
    first = admin.game_stamp(game)["stamp"]
    assert admin.game_stamp(game)["stamp"] == first
    import time as _t
    _t.sleep(0.01)
    admin.add_event(game, 1, title="Leak", description="A leak.", rewrite_options=False)
    second = admin.game_stamp(game)["stamp"]
    assert second != first
    resolve_turn(game, 1, _all_picks(game, 1))
    assert admin.game_stamp(game)["stamp"] != second


def test_debrief_timeline_lists_the_games_events_by_turn(scenario_dir, game):
    admin.add_event(game, 1, title="Leak", description="A leak.", rewrite_options=False)
    resolve_turn(game, 1, _all_picks(game, 1))
    _fake_sim(scenario_dir, "batch-a", "run-20260101-000001", [10])
    report = admin.debrief(game)
    leak = next(e for e in report["timeline"] if e["id"] == "inject_leak")
    assert leak["turn"] == 1 and leak["kind"] == "injected" and leak["share"] is None
    assert all(e["id"] != "inject_leak" for e in report["events"])


def test_forced_event_runs_are_their_own_comparison_set(scenario_dir, game):
    resolve_turn(game, 1, _all_picks(game, 1))
    _fake_sim(scenario_dir, "batch-a", "run-20260101-000001", [10])
    _fake_sim(scenario_dir, "batch-a", "run-20260101-000002", [90])
    forced = scenario_dir / "runs" / "batch-a" / "run-20260101-000002" / "config.json"
    data = json.loads(forced.read_text())
    data["event_overrides"] = {"force": [{"id": "x_event", "turn": 1}], "suppress": []}
    forced.write_text(json.dumps(data))
    report = admin.debrief(game)
    assert report["runs"] == 1
    assert "batch-a|scenario.yaml|forced" in {s["id"] for s in report["sets"]}


def test_prompts_present_events_as_facts_of_the_turn():
    root = Path("templates")
    gm = (root / "user-prompts" / "metrics-update.md").read_text()
    assert "These events are facts of this turn, not proposals." in gm
    assert "not to the turn's external events" in (root / "system-prompts" / "metrics-update.md").read_text()
    assert "you cannot prevent or reverse them" in (root / "user-prompts" / "actor.md").read_text()


def test_history_lists_every_event_of_resolved_turns_with_its_turn(game):
    admin.add_event(game, 1, title="Leak", description="A leak.", rewrite_options=False)
    events = json.loads((Path(game) / "turn-01" / "1-events.json").read_text())
    events.append({"id": "emergent_odd_thing", "description": "Something new.", "emergent": True})
    (Path(game) / "turn-01" / "1-events.json").write_text(json.dumps(events))
    assert fac.metric_history(game)["events"] == []  # turn 1 not resolved yet
    resolve_turn(game, 1, _all_picks(game, 1))
    log = fac.metric_history(game)["events"]
    kinds = {e["id"]: (e["turn"], e["kind"]) for e in log}
    assert kinds["inject_leak"] == (1, "injected")
    assert kinds["emergent_odd_thing"] == (1, "emergent")
