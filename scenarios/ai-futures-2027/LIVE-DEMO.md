# Live demo: facilitator guide (TANDEM 2026-12-05)

Live play uses the variant `live/live.yaml`: same world, actors, events and models as the scenario, plus a `workshop:` block that writes menus and narratives for policy and diplomacy professionals and rules frozen for all turns (faster, steadier turns). The base `scenario.yaml` is untouched, so normal runs and batches are unaffected. Run every command from the repo root (`Scenario Lab 3/`) in a real terminal.

## Easiest: the player view in the browser (TANDEM 2026-12-08)

From the repo root, run `python3 -m scenario_lab.facilitator` and open http://127.0.0.1:8000/. Choose AI Futures 2027–2029, the version "AI Futures 2027–2029 (live)" and the actors to play (US government for a solo demo), then "Begin the game". Each turn: read the Briefing tab, pick an option or write a move on the actor's tab, press "Resolve the half year", read the outcome, continue. Earlier games can be continued from the start page. The terminal steps below do the same thing and work on the same game folders.

## Start a game

Actor ids: `us-government`, `china`, `eu`, `india`, `uae`, `northlight`, `vantage`, `tianqiao`. Everyone not human-played goes in `--llm-actors`.

One human team (US government, also the solo rehearsal):

```bash
python3 -m scenario_lab.cli live scenarios/ai-futures-2027/live/live.yaml --skip-model-checks --llm-actors china,eu,india,uae,northlight,vantage,tianqiao
```

Two human teams (US government and China):

```bash
python3 -m scenario_lab.cli live scenarios/ai-futures-2027/live/live.yaml --skip-model-checks --llm-actors eu,india,uae,northlight,vantage,tianqiao
```

To play Northlight instead, drop it from the list and add `us-government` or `china`. No human teams: live mode needs at least one, so use an ordinary run instead (`python3 -m scenario_lab.cli run scenarios/ai-futures-2027/live/live.yaml --turns 2`, narrative in `runs/run-*/turn-NN/4-world-state.md`).

The start takes about 15 seconds and prints the game folder, e.g. `scenarios/ai-futures-2027/runs/live-20261205-085619`. Call it `RUN` below. The guided `live` without arguments does not list this variant, so always pass the path.

## A turn, from the keyboard

1. Show `RUN/turn-NN/live/briefing.md` (start of turn 1: the world in January 2027). The metrics table gives each measure by name, its level and the reference point it has reached, and the events list gives each event's title and one sentence.
2. Show each team's `RUN/turn-NN/live/menu-<actor>.md`: six short options in plain language, under a short list of the current world metrics. The players discuss and pick one, or say something of their own.
3. Run `python3 -m scenario_lab.cli live RUN --skip-model-checks`. The terminal lists each human team's option titles; type the number (or the team's own wording as free text), then `Y` to accept. `back` and team-number redo work before accepting.
4. Wait about 1.5 minutes: the model plays the other actors, resolves the turn and prepares the next menus. Talk through what the players chose while it runs.
5. Show `RUN/turn-NN/live/outcome.md`: what happened in that half year, with the players' choice visible in it. Then go back to step 1 for the next turn.

Each turn is six months. Tested cost: about one cent per turn.

## 30-minute demo

Intro and briefing 5 min, turn 1 about 10 min, turn 2 about 10 min, debrief 5 min. To end, simply stop after a resolved turn and show its `outcome.md`; the game is complete as a record wherever it stops. The next turn's menus already exist and can be ignored.

## If something goes wrong

- Picker aborted, terminal closed or a model call failed: run `live RUN` again. It continues at the first unfinished turn and reuses the rolled events.
- A menu reads badly: regenerate it with `python3 -m scenario_lab.cli live-menu RUN --turn N` (same events, new options).
- Non-interactive fallback: `python3 -m scenario_lab.cli live RUN --skip-model-checks --actor-action us-government=4` (or `=free text`).
- Ready-made game: `scenarios/ai-futures-2027/runs/live-20261205-085619` (US government human, two turns resolved, turn 3 menus waiting) can be shown or continued if a fresh start fails.
