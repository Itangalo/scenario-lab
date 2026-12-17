"""Tests for the live-game web UI server (scenario_lab/facilitator.py).

Uses the same MockLLMClient pattern as test_live.py so no network is needed.
"""

import json
import shutil
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import scenario_lab.facilitator as fac
from scenario_lab.facilitator import (
    LiveError,
    create_server,
    game_state,
    get_job,
    list_play_scenarios,
    list_runs,
    list_scenarios,
    llm_actors_for,
    metric_history,
    prepare_turn,
    resolve_turn,
    submit_job,
    target_info,
    turn_payload,
    validate_picks,
)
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

The teams made their moves. Capability crept forward while cooperation slipped a point.

## Notepad

Live turn resolved from team picks.
"""


def _live_mock() -> MockLLMClient:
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
    """Copied live-toy-example under tmp; runs resolve under <scenario>/runs/."""
    dest = tmp_path / "live-toy-example"
    shutil.copytree(
        Path("scenarios/live-toy-example"), dest, ignore=shutil.ignore_patterns("runs")
    )
    monkeypatch.setattr(fac, "LLM_CLIENT", _live_mock())
    return dest


@pytest.fixture
def prepared_game(scenario_dir):
    """A new game with turn-1 menus prepared; returns the run dir string."""
    result = prepare_turn(str(scenario_dir), turn=1, max_options=3)
    return result["run_dir"]


def test_list_scenarios_finds_workshop_only(tmp_path):
    (tmp_path / "plain").mkdir()
    (tmp_path / "plain" / "scenario.yaml").write_text("name: Plain\n")
    live = tmp_path / "live-one"
    live.mkdir()
    (live / "scenario.yaml").write_text("name: Live One\nworkshop:\n  tone: plain\n")
    found = list_scenarios(tmp_path)
    assert [s["name"] for s in found] == ["Live One"]


def test_prepare_turn_starts_new_game(scenario_dir):
    result = prepare_turn(str(scenario_dir), turn=1, max_options=3)
    run_dir = Path(result["run_dir"])
    assert run_dir.name.startswith("live-")
    assert (run_dir / "turn-01" / "live" / "menu.json").exists()
    assert (run_dir / "turn-01" / "live" / "briefing.md").exists()


def test_prepare_turn_records_overrides(scenario_dir):
    result = prepare_turn(
        str(scenario_dir), turn=1, max_options=3,
        overrides=["output_language=German"],
    )
    menu_json = Path(result["run_dir"]) / "turn-01" / "live" / "menu.json"
    assert json.loads(menu_json.read_text())["config_overrides"] == [
        "output_language=German"
    ]


def test_game_state_pending_after_prepare(prepared_game):
    state = game_state(prepared_game)
    assert state["pending_turn"] == 1
    assert state["completed_turns"] == 0
    assert {a["id"] for a in state["actors"]} == {"us-gov", "us-labs", "china", "eu"}
    assert state["turns"] == [{"turn": 1, "has_menus": True, "resolved": False}]


def test_turn_payload_carries_menus(prepared_game):
    payload = turn_payload(prepared_game, 1)
    assert payload["resolved"] is False
    assert set(payload["menus"]) == {"us-gov", "us-labs", "china", "eu"}
    assert payload["menus"]["eu"]["options"][0]["title"] == "Sign the accord"
    assert "Workshop briefing" in payload["briefing_md"]


def test_validate_picks_ok_missing_unknown(prepared_game):
    picks = {"us-gov": "1", "us-labs": "2", "china": "1", "eu": "Hold firm"}
    assert validate_picks(prepared_game, 1, picks) == picks
    with pytest.raises(LiveError):
        validate_picks(prepared_game, 1, {"eu": "1"})
    with pytest.raises(LiveError):
        validate_picks(
            prepared_game, 1,
            {"us-gov": "1", "us-labs": "1", "china": "1", "eu": "1", "narnia": "1"},
        )
    with pytest.raises(LiveError):
        validate_picks(
            prepared_game, 1,
            {"us-gov": "9", "us-labs": "1", "china": "1", "eu": "1"},
        )


def test_resolve_turn_advances_game(prepared_game):
    result = resolve_turn(
        prepared_game, 1,
        {"us-gov": "1", "us-labs": "2", "china": "1", "eu": "Hold firm"},
    )
    assert result["turn"] == 1
    state = result["game"]
    assert state["completed_turns"] == 1
    assert state["pending_turn"] == 2  # next menus chained automatically
    assert turn_payload(prepared_game, 1)["resolved"] is True


PICKS = {"us-gov": "1", "us-labs": "2", "china": "1", "eu": "Hold firm"}


def test_resolved_turn_carries_outcome(prepared_game):
    resolve_turn(prepared_game, 1, PICKS)
    payload = turn_payload(prepared_game, 1)
    assert payload["outcome_md"].startswith("# Outcome – turn 1")
    assert "Capability crept forward" in payload["outcome_md"]
    assert "game is over" not in payload["outcome_md"]
    assert turn_payload(prepared_game, 2)["outcome_md"] == ""


def test_final_turn_shows_how_the_game_ended(prepared_game):
    max_turns = game_state(prepared_game)["max_turns"]
    for turn in range(1, max_turns + 1):
        assert game_state(prepared_game)["finished"] is False
        result = resolve_turn(prepared_game, turn, PICKS)
    state = result["game"]
    assert state["finished"] is True
    assert state["pending_turn"] is None
    assert state["completed_turns"] == max_turns
    final = turn_payload(prepared_game, max_turns)
    assert final["resolved"] is True
    assert final["outcome_md"].startswith(f"# Final outcome – turn {max_turns}")
    assert "Capability crept forward" in final["outcome_md"]
    assert "**The game is over.**" in final["outcome_md"]


def test_outcome_falls_back_to_narrative_for_older_games(prepared_game):
    resolve_turn(prepared_game, 1, PICKS)
    (Path(prepared_game) / "turn-01" / "live" / "outcome.md").unlink()
    outcome = turn_payload(prepared_game, 1)["outcome_md"]
    assert outcome.startswith("# Outcome – turn 1")
    assert "Capability crept forward" in outcome


def test_list_runs_sees_prepared_game(scenario_dir, prepared_game):
    runs = list_runs(str(scenario_dir))
    assert len(runs) == 1
    assert runs[0]["pending_turn"] == 1


def test_jobs_run_in_background_with_log():
    events: list[str] = []

    def fn(log):
        log("halfway")
        events.append("ran")
        return {"ok": True}

    job_id = submit_job("test", fn)
    for _ in range(100):
        job = get_job(job_id)
        assert job is not None
        if job["status"] == "done":
            break
        time.sleep(0.05)
    assert job["status"] == "done"
    assert job["result"] == {"ok": True}
    assert job["log"] == ["Started.", "halfway", "Done."]
    assert get_job("job-nope") is None


def _get(server, path):
    port = server.server_address[1]
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}") as r:
        return r.status, r.read().decode("utf-8")


def test_http_api_smoke(tmp_path, scenario_dir, prepared_game):
    server = create_server(port=0, scenarios_dir=tmp_path)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, body = _get(server, "/")
        assert status == 200 and "Take a seat at the table" in body

        status, body = _get(server, "/api/scenarios")
        assert status == 200 and "Live Toy Example" in body

        run = prepared_game
        status, body = _get(server, f"/api/game?run={run}")
        assert status == 200
        assert json.loads(body)["pending_turn"] == 1

        status, body = _get(server, f"/api/turn?run={run}&turn=1")
        assert status == 200
        payload = json.loads(body)
        assert payload["menus"]["eu"]["options"][0]["title"] == "Sign the accord"
    finally:
        server.shutdown()
        thread.join()


# ---------------------------------------------------------------------------
# Player view (served at /): variants, actor choice, metric history.


def test_list_play_scenarios_lists_base_and_live_variants(tmp_path):
    (tmp_path / "plain").mkdir()
    (tmp_path / "plain" / "scenario.yaml").write_text("name: Plain\n")
    both = tmp_path / "both"
    (both / "live").mkdir(parents=True)
    (both / "scenario.yaml").write_text("name: Both\nworkshop:\n  tone: plain\n")
    (both / "live" / "live.yaml").write_text(
        "base: ../scenario.yaml\nname: Both (live)\nworkshop:\n  tone: brisk\n"
    )
    (both / "live" / "notes.yaml").write_text("name: Not live\n")
    variant_only = tmp_path / "variant-only"
    (variant_only / "live").mkdir(parents=True)
    (variant_only / "scenario.yaml").write_text("name: Variant Only\ndescription: A  test.\n")
    (variant_only / "live" / "live.yaml").write_text("workshop:\n  tone: plain\n")
    found = {s["name"]: s for s in list_play_scenarios(tmp_path)}
    assert set(found) == {"Both", "Variant Only"}
    assert [t["label"] for t in found["Both"]["targets"]] == ["Base scenario", "Both (live)"]
    assert [t["label"] for t in found["Variant Only"]["targets"]] == ["live"]
    assert found["Variant Only"]["description"] == "A test."


def test_target_info_lists_actors(scenario_dir):
    info = target_info(str(scenario_dir))
    assert info["name"] == "Live Toy Example"
    assert info["max_turns"] == 3
    assert [a["id"] for a in info["actors"]] == ["us-gov", "us-labs", "china", "eu"]
    assert all(a["name"] and a["description"] for a in info["actors"])


def test_llm_actors_for_complements_humans(scenario_dir):
    assert llm_actors_for(str(scenario_dir), ["eu"]) == ["us-gov", "us-labs", "china"]
    with pytest.raises(LiveError):
        llm_actors_for(str(scenario_dir), [])
    with pytest.raises(LiveError):
        llm_actors_for(str(scenario_dir), ["narnia"])


def test_game_with_one_human_actor(scenario_dir, monkeypatch):
    mock = _live_mock()
    mock.responses["which actions you want to take during the turn"] = (
        "## Actions\n\nThe actor carries on with its current plans."
    )
    monkeypatch.setattr(fac, "LLM_CLIENT", mock)
    llm = llm_actors_for(str(scenario_dir), ["eu"])
    run = prepare_turn(str(scenario_dir), turn=1, max_options=3, llm_actors=llm)["run_dir"]
    assert set(turn_payload(run, 1)["menus"]) == {"eu"}
    state = game_state(run)
    assert state["human_actors"] == ["eu"]
    assert state["periods"]["1"]
    result = resolve_turn(run, 1, {"eu": "2"})
    assert result["game"]["completed_turns"] == 1
    assert set(turn_payload(run, 2)["menus"]) == {"eu"}  # chained menus keep the mode


def test_metric_history_tracks_start_and_turns(prepared_game):
    before = metric_history(prepared_game)["metrics"]
    assert all(len(m["values"]) == 1 for m in before)
    resolve_turn(prepared_game, 1, PICKS)
    after = {m["id"]: m for m in metric_history(prepared_game)["metrics"]}
    assert after["frontier_capability"]["values"][-1] == 34
    assert after["public_trust"]["values"][-1] == 48
    assert all(len(m["values"]) == 2 for m in after.values())
    assert after["frontier_capability"]["name"]


def test_http_prepare_with_human_actors(tmp_path, scenario_dir):
    server = create_server(port=0, scenarios_dir=tmp_path)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]

    def post(body):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/prepare",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    try:
        status, body = _get(server, "/api/play/scenarios")
        assert status == 200 and "Live Toy Example" in body
        status, body = _get(server, f"/api/target?path={scenario_dir}")
        assert status == 200 and json.loads(body)["actors"][0]["id"] == "us-gov"

        status, data = post({"target": str(scenario_dir), "human_actors": []})
        assert status == 400 and "at least one" in data["error"]
        status, data = post({"target": str(scenario_dir), "human_actors": ["china"]})
        assert status == 200
        for _ in range(200):
            job = get_job(data["job"])
            if job["status"] != "running":
                break
            time.sleep(0.05)
        assert job["status"] == "done", job
        run = job["result"]["run_dir"]
        assert set(turn_payload(run, 1)["menus"]) == {"china"}
        status, body = _get(server, f"/api/history?run={run}")
        assert status == 200 and json.loads(body)["metrics"]
    finally:
        server.shutdown()
        thread.join()


def test_parse_actions_handles_the_formats_actors_write():
    from scenario_lab.facilitator import parse_actions

    human = "## Actions\n\n### Hold the line\n\nThe US waits for allies.\n"
    assert parse_actions(human) == [{"title": "Hold the line", "text": "The US waits for allies."}]
    bold = "## Actions\n\n1. **Action 1: Build compute:** Fund a new campus.\n\n**Talk to China** Open a channel.\n"
    assert [a["title"] for a in parse_actions(bold)] == ["Build compute", "Talk to China"]
    numbered = "## Actions\n\n**1. Publish a framework.** Details.\n\n**2. Secure compute.** More.\n"
    assert [a["title"] for a in parse_actions(numbered)] == ["Publish a framework.", "Secure compute."]
    assert parse_actions(bold)[0]["text"] == "Fund a new campus."
    plain = "## Actions\n\nThe EU enforces its rules on all models. It also funds testing labs.\n"
    assert parse_actions(plain) == [
        {"title": "The EU enforces its rules on all models", "text": "It also funds testing labs."}
    ]
    long = "## Actions\n\n" + "word " * 60 + "\n"
    action = parse_actions(long)[0]
    assert action["title"].endswith(" …") and len(action["title"]) < 120
    assert action["text"].startswith("… word")


def test_resolved_turn_payload_lists_moves(prepared_game):
    resolve_turn(prepared_game, 1, PICKS)
    moves = turn_payload(prepared_game, 1)["moves"]
    assert set(moves) == {"us-gov", "us-labs", "china", "eu"}
    assert all(m["human"] for m in moves.values())
    assert moves["us-gov"]["actions"][0]["title"] == "Sign the accord"
    assert turn_payload(prepared_game, 2)["moves"] == {}


def test_turn_unit_names_the_turn_length():
    from scenario_lab.facilitator import turn_unit

    assert turn_unit("6 months per turn") == "half year"
    assert turn_unit("1 year per turn") == "year"
    assert turn_unit("3 months per turn") == "quarter"
    assert turn_unit("2 weeks per turn") == "2 weeks"
    assert turn_unit("1 day per turn") == "day"
    assert turn_unit("whenever") == "turn"


EVENT_TEXTS = json.dumps([
    {"id": "science_windfall", "headline": "Lab model cracks a decades-old protein puzzle",
     "text": "Researchers credit an AI system with the result."},
    {"id": "not_triggered", "headline": "Ignored", "text": "Not an event this turn."},
])


def _with_events(run_dir: str, turn: int, events: list[dict]) -> None:
    path = Path(run_dir) / f"turn-{turn:02d}" / "1-events.json"
    path.write_text(json.dumps(events))


def test_event_texts_are_written_and_shown(prepared_game, monkeypatch):
    from scenario_lab.facilitator import write_event_texts

    _with_events(prepared_game, 1, [
        {"id": "science_windfall", "probability": 0.3},
        {"id": "emergent_odd_weather", "emergent": True, "description": "A strange storm season."},
    ])
    before = turn_payload(prepared_game, 1)["events"]
    assert [e["emergent"] for e in before] == [False, True]
    assert before[0]["headline"] == "" and before[0]["description"]
    assert before[1]["title"] == "Odd weather" and before[1]["description"] == "A strange storm season."

    mock = _live_mock()
    mock.responses["write the in-world item players read"] = EVENT_TEXTS
    monkeypatch.setattr(fac, "LLM_CLIENT", mock)
    logged: list[str] = []
    result = write_event_texts(prepared_game, 1, log=logged.append)
    assert result["count"] == 1
    assert any("news" in line for line in logged)
    after = {e["id"]: e for e in turn_payload(prepared_game, 1)["events"]}
    assert after["science_windfall"]["headline"].startswith("Lab model")
    assert after["emergent_odd_weather"]["headline"] == ""
    assert (Path(prepared_game) / "turn-01" / "live" / "event-texts.json").exists()


def test_event_texts_failure_is_not_fatal(prepared_game, monkeypatch):
    from scenario_lab.facilitator import write_event_texts

    _with_events(prepared_game, 1, [{"id": "science_windfall", "probability": 0.3}])
    mock = _live_mock()
    mock.responses["write the in-world item players read"] = "no json here"
    monkeypatch.setattr(fac, "LLM_CLIENT", mock)
    logged: list[str] = []
    assert write_event_texts(prepared_game, 1, log=logged.append)["count"] == 0
    assert any("Could not write" in line for line in logged)
    assert turn_payload(prepared_game, 1)["events"][0]["headline"] == ""


def test_engine_prints_reach_the_job_log():
    fac._install_stdout_capture()

    def fn(log):
        print("  … China (model-played, waiting)...")
        return {"ok": True}

    job_id = submit_job("test", fn)
    for _ in range(100):
        job = get_job(job_id)
        if job["status"] == "done":
            break
        time.sleep(0.05)
    assert "… China (model-played, waiting)..." in job["log"]


def test_game_state_has_turn_unit(prepared_game):
    assert game_state(prepared_game)["turn_unit"] == "year"
    assert game_state(prepared_game)["actor_actions"] is None


def test_card_text_drops_game_master_instructions():
    from scenario_lab.event_flavour import card_text

    text = ("Researchers publish a method. Others reproduce it within weeks. "
            "The Game Master may raise international_coordination by up to 10.")
    assert card_text(text) == "Researchers publish a method. Others reproduce it within weeks."
    assert card_text("Something good happens. Decide what it is from the world.") == "Something good happens."


def test_expand_option_refs_adds_referenced_option_texts(prepared_game):
    from scenario_lab.facilitator import expand_option_refs
    from scenario_lab.live import read_menus

    menu = read_menus(Path(prepared_game), 1)["eu"]  # options: 1 Sign the accord, 2 Hold back
    assert expand_option_refs("2", menu) == "2"
    combined = expand_option_refs("1 and 2, combined", menu)
    assert "Option 1, Sign the accord" in combined and "Option 2, Hold back" in combined
    assert combined.startswith("1 and 2, combined")
    noted = expand_option_refs("Option 2 plus a public statement on AI", menu)
    assert "Option 2, Hold back" in noted and "Option 1" not in noted
    plain = "Invest 3 billion in 2 new labs"
    assert expand_option_refs(plain, menu) == plain
    assert expand_option_refs("9 and 7", menu) == "9 and 7"
    composed = (
        "A combined move: options 1 and 2 from this turn's menu, carried out together.\n\n"
        f"- {menu.options[0].title}: {menu.options[0].text}\n- {menu.options[1].title}: {menu.options[1].text}"
    )
    assert expand_option_refs(composed, menu) == composed


def test_resolve_sends_expanded_combined_move(prepared_game):
    resolve_turn(prepared_game, 1, {"us-gov": "1 and 2", "us-labs": "2", "china": "1", "eu": "Hold firm"})
    doc = (Path(prepared_game) / "turn-01" / "2-actors" / "us-gov.md").read_text()
    assert "Option 1, Sign the accord" in doc and "Option 2, Hold back" in doc
    moves = turn_payload(prepared_game, 1)["moves"]["us-gov"]["actions"]
    assert len(moves) == 1 and "Hold back" in moves[0]["text"]


def test_list_runs_marks_finished_games(scenario_dir, prepared_game):
    first = list_runs(str(scenario_dir))[0]
    assert first["finished"] is False and first["max_turns"] == 3
    for turn in range(1, 4):
        resolve_turn(prepared_game, turn, PICKS)
    done = list_runs(str(scenario_dir))[0]
    assert done["finished"] is True and done["ended_early"] is False


def test_event_texts_follow_the_games_language(scenario_dir, monkeypatch):
    from scenario_lab.facilitator import write_event_texts

    run = prepare_turn(str(scenario_dir), turn=1, max_options=3, overrides=["output_language=German"])["run_dir"]
    _with_events(run, 1, [{"id": "science_windfall", "probability": 0.3}])
    mock = _live_mock()
    mock.responses["write the in-world item players read"] = EVENT_TEXTS
    monkeypatch.setattr(fac, "LLM_CLIENT", mock)
    write_event_texts(run, 1)
    prompt = next(user for _, user in mock.calls if "write the in-world item players read" in user)
    assert "Write in German." in prompt


def test_opening_briefing_is_translated_when_a_language_is_set(scenario_dir, monkeypatch):
    mock = _live_mock()
    mock.responses["Translate the text below into"] = "# Die Welt im Juli 2026\n\nEine übersetzte Lage."
    monkeypatch.setattr(fac, "LLM_CLIENT", mock)
    run = prepare_turn(str(scenario_dir), turn=1, max_options=3, overrides=["output_language=German"])["run_dir"]
    payload = turn_payload(run, 1)
    assert "Eine übersetzte Lage." in payload["briefing_md"]
    assert payload["needs_translation"] is False
    assert (Path(run) / "turn-01" / "live" / "opening-translation.json").exists()
    prompt = next(user for _, user in mock.calls if "Translate the text below into" in user)
    assert "into German" in prompt


def test_opening_briefing_untouched_without_language(prepared_game):
    payload = turn_payload(prepared_game, 1)
    assert payload["needs_translation"] is False
    assert not (Path(prepared_game) / "turn-01" / "live" / "opening-translation.json").exists()
