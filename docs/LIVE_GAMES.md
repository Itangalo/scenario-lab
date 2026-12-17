# Live Workshop Games

Run a Scenario Lab scenario as a live game: human players or teams play some of the actors, choosing from a short menu of LLM-generated options each turn, and the model plays the rest. One computer is enough: play on screen, or print handouts for teams around a room.

## In the browser (no terminal)

```bash
scenario-lab-facilitate   # or: python3 -m scenario_lab.facilitator; then open http://127.0.0.1:8000/
```

The page covers the whole game, solo or with several teams:

1. Choose a scenario and a variant: the scenario itself if its `scenario.yaml` has a `workshop:` block, and every variant under `live/` that has one. Earlier games of the scenario are listed to continue.
2. Tick the actors that human players take. Every unticked actor is played by the model; at least one must be human. "Game settings" sets the most options per team (six by default), how options are written (fast, one call per team, or faithful: free drafts first, then distilled) and the language of everything the game writes. The settings are recorded with the game and kept for every turn. Warnings about outdated model settings show here too.
3. Each turn has a Briefing tab and one tab per human actor with its options as cards, plus a free-text move. A dot on each tab shows who has chosen; "Resolve the half year" unlocks when everyone has.

   On an actor's tab a click chooses an option and "+ Combine" adds further options to it; the text box adds a note to the chosen options, or stands as a move of its own when none is chosen. A combined move is sent to the Game Master as free text with every chosen option's full text. A typed move that names options by number ("3 and 6, combined", "option 2 plus a public statement") gets the named options' texts attached on the server, since the Game Master never sees the menu. Menus offer up to the configured number of options (six by default); the model may offer fewer when there are fewer distinct moves.
   The briefing opens with a recap of the last turn (your moves, the biggest shifts, a link to the full outcome), then what has happened, then the turn's events as cards. Each event card shows an in-world news item on the front, written by one extra model call per turn from the current narrative (saved as `turn-NN/live/event-texts.json`, display only, never fed back into a prompt). Clicking turns the card to the event as defined in events.md, without the Game Master's instructions. Games started before this feature get their news items written when the turn is first opened.
4. While the model resolves the turn (one to two minutes) a progress overlay shows what is happening now (which actor is deciding, which Game Master step is running) and a row of steps, from the engine's own progress lines. When it is done the view moves straight to the next turn's briefing; after the final turn it shows the final outcome.
5. A Situation panel shows every metric with its change since the last turn. The turn track in the top bar opens earlier outcomes (your moves, what happened, the biggest shifts, the events). After the final turn a "Course of the game" tab charts every metric and (ECHO 2026-12-10) lists every event turn by turn – the scenario's own events, improvised events (emergent events the Game Master improvised) and events the facilitator added, the last two marked – with the news headline, the event card on a click and a link to each turn's outcome. The printed course sheet lists them too.
6. "Reveal the other actors' moves" on the start page adds a collapsed "behind the scenes" section with every model-played actor's actions to the recap and outcomes. Off by default, so players know what their real-world counterparts would know. The choice is stored in the browser per game.

(ECHO 2026-12-10) Wording: the player view says "measures" and the workshop desk "metrics" for the same thing – plain words for the room, the files' own word for authors. Emergent events are called "improvised events" in the interface, since everything players see happen is a new development.

(ECHO 2026-12-08) Both pages have a light and a dark theme. They follow the computer's setting until someone uses the sun/moon button in the top bar, which switches theme and remembers the choice in that browser (shift-click goes back to following the computer). The light theme is meant for projectors in bright rooms, where dark pages wash out. Printed sheets are black on white in both. The colours live as variables in `BASE_CSS` (`_LIGHT_VARS` holds the light set); charts take theirs from the same variables.

Turn wording follows the scenario's `time_scale` ("half year" for 6 months, "year", "quarter" and so on).

Picks are kept in the browser until the turn is resolved, so a reload loses nothing; the URL holds the game, so a reload or a second window reopens it. Finished games are listed dimmed, to review but not to play further.

### Printing for a room

Tabs on one screen mean every team sees every team's options. When that matters, print: each tab has print buttons, and the browser's print dialog can also save a PDF.

- Briefing tab: "Print briefing" (what has happened, the events as news with their event cards, the world in numbers, the teams) and "Print all handouts" (the briefing plus one sheet per human team, each on its own page).
- A team's tab: "Print options" (that team's options, the rules for combining moves, and lines to write the team's move) and "Print all handouts".
- Outcome tab: "Print outcome" (the players' moves, what happened, the world in numbers with changes, the events; with the other actors' moves when revealed).
- Course of the game: "Print course" (every measure, turn by turn).

Sheets print in black on white whatever the screen looks like. Collect the teams' moves from the sheets and enter them on the teams' tabs before resolving.

The server binds localhost only, needs no new dependencies and writes exactly the same `turn-NN/live/` files as the CLI below, so one game can mix the two.

### Facilitator tools and the workshop desk (ECHO 2026-12-08)

During a game, the **Facilitator** button in the top bar opens four tools:

- **Add an event.** Pick one of the scenario's events (searchable, with its card text and whether it has already happened) or write a new one with a headline and what happens. Added to the turn the teams are deciding on, it joins the turn's events at once: the news is written again and, by default, every team's options are rewritten so they can respond (choices already made are cleared). Added to a later turn, it waits in the game's queue (`live-injects.json`) and joins that turn's events when they are rolled. Players see an added event as ordinary news; the Game Master gets it with the turn's other events. Events you added can be taken back.
- **Rewrite options.** A fresh draw of options for every team or one team, with the same events and settings – for options that are too similar or miss an obvious move.
- **Undo a turn.** The last resolved turn goes back to waiting for the teams' choices, with the same events and options; the next turn's prepared briefing is removed. For a move entered wrongly. Nothing is deleted: the removed files move to `undone/<time>/` in the game folder, events you had added to the removed turn go back into the queue, and the cost of the calls stays in `costs.json`.
- **Replay from a turn.** A copy of the game from the start of any turn, with the same events and options, so the room can choose differently and compare where it leads. The original game is not touched; the copy is labelled "Replay of … from turn N".

After a resolved turn, the tab **Compared with simulations** sets the game against the scenario's simulated runs: for every measure the game's path over the spread of the simulated runs turn by turn (8 of 10 runs, the middle half, the median) and where the game ends among them; the game's own events turn by turn – each with how often it happened in the simulated runs within the game's span and in that very turn, events in fewer than 1 in 5 runs marked rare, improvised events and events added by the facilitator marked as unique to the game – and, folded away, every event by how often it happened in the simulated runs; and how often the runs ended early. By default it compares with the runs of the same scenario variant as the game (a live variant counts as the variant or base scenario it builds on) played with the same actor model, so counterfactual arms and model-swap batches stay out. Charts here and under "Course of the game" use each measure's full scale (usually 0–100) with gridlines at the quarters, so cards compare at a glance and small differences are not blown up. Click a chart for a large view; hovering a turn shows the game's value and, in the debrief, the median, middle half and 8-of-10 range of the simulated runs that reached that turn. A selector picks any folder and variant instead (one folder can hold several arms), or all simulated runs. It cannot see rule changes between batches of the same variant: when the scenario's files changed between batches, pick the batch played on the current rules.

(ECHO 2026-12-10) **Two windows.** The player view follows changes made elsewhere: every four seconds it checks a fingerprint of the game's files (`GET /api/stamp`) and redraws in place when a turn is resolved, an event added, options rewritten or a turn undone – in another window, on another computer's browser pointed at the same server, or from the CLI. So the projector can show the player view while the facilitator works the tools from a second window on the laptop. It waits while that window is busy (a job running, a panel open, someone typing) and never starts a model call on its own. Choices clicked on a team's tab stay in the window where they were made, so enter them in one window only.

The **workshop desk** at `/admin` (linked in the footer and the facilitator panel) has three views per scenario:

- **Scenarios** – the inspector: description, health (validation errors and warnings, model warnings), a cost estimate per simulated run, the research question, actors, measures with their reference points, every event with its probability, condition and card text (the events the facilitator can add), live and counterfactual variants, workshop and engine settings, and the models. Live-ready scenarios also get the **dry run**: tick the actors your teams will play, and stand-in players pick a random option for each of them every turn while the model plays the rest. It plays the whole game (or a set number of turns) and reports model time per turn and the real cost, and leaves an ordinary live game, marked as a dry run, to read and print.
- **Games** – every live game of the scenario, with dry runs and replays marked. Name a game, open it, open its debrief, or archive it. Archived games disappear from the player view's list; their files stay in `runs/`.
- **Batches** – the scenario's simulated runs grouped by `runs/` folder, with runs completed, cost and dates. A new batch runs `batch-run --repeat N --output-subdir batch-<name>` in the background; above $1 of estimated cost it asks for confirmation first. A batch started from the page shows its status and the end of its log, and can be stopped (finished runs stay; others can be resumed with `batch-resume`). Batches started from the page are tracked only while the server runs.
- (ECHO 2026-12-08) **Model access** – API keys for OpenRouter, Anthropic and OpenAI-compatible providers, so a facilitator without a terminal can run games and batches on their own account. A key entered here goes into the server's environment and is used from the next model call on, batches included. By default it is forgotten when the server stops; "Remember on this computer" saves it to `~/.config/scenario-lab/keys.json` (owner-only file, never in the Scenario Lab folder). A key already in the environment (shell or `.env`) wins over a remembered one. The page only shows keys masked, and keys never go into games, logs or cost files. "Test the key" makes one free request; for OpenRouter it shows what the key has used and its credit limit – setting a limit on the key in the OpenRouter account is the simplest spending cap for a workshop. Keys can only be managed while the server listens on this computer alone (the default `--host 127.0.0.1`). A scenario whose models need a provider without a key gets a warning on the start screen and in the inspector.

### How the web UI is built

Server and page:

- `scenario_lab/facilitator.py` – stdlib `HTTPServer` on localhost (`--host`, `--port`, `--scenarios`), entry point `scenario-lab-facilitate`. A thin layer over `live.py` (`run_menu_turn`, `run_resolve_turn`, `read_menus`): no rule or prompt logic. Model calls run as background jobs (`submit_job`, polled via `/api/job`); one lock per run and turn stops double submits. `LLM_CLIENT` is the test seam (tests set a `MockLLMClient`).
- `scenario_lab/player_page.py` – the whole page as one string, `PLAYER_HTML` (HTML, CSS, vanilla JS; no build step, no external assets). Served at `/` and `/play`. Its stylesheet is `BASE_CSS`, shared with the workshop desk.
- (ECHO 2026-12-08) `scenario_lab/admin_page.py` – the workshop desk, `ADMIN_HTML`, served at `/admin`.
- (ECHO 2026-12-08) `scenario_lab/keys.py` – API keys entered on the desk: status (masked), set, remove, check, the remembered-keys file (`SCENARIO_LAB_KEYS_FILE` overrides its location, used by the tests), loaded by `create_server`. `main` also loads a `.env` from the working folder, like the CLI.
- (ECHO 2026-12-08) `scenario_lab/admin.py` – the facilitator and admin tools behind both pages: inspector, events added to a game, undo, replay, dry run, debrief, archive metadata and batch processes. Orchestration only, like the rest of the web layer. Labels, the archive flag, dry-run timings and replay origin live in a sidecar `run-meta.json` in the run folder, so the engine's own records stay untouched. In `live.py`, `ensure_turn_events` takes queued events, `regenerate_menus` rewrites a pending turn's options with its recorded settings, and `rewrite_briefing` rewrites the sheets without a model call.
- `scenario_lab/event_flavour.py` – in-world news per event: one call to the scenario's `summary` model per turn, saved as `turn-NN/live/event-texts.json`. `card_text()` strips Game Master instructions from event descriptions for the card backs.
- `scenario_lab/opening_translation.py` – when a game has `output_language`, translates the opening narrative in `turn-01/live/briefing.md` once (marker `opening-translation.json`). Display only; the run's world state keeps the original.

JSON API (all paths are absolute run or scenario paths; localhost only, no auth – do not expose it publicly without adding auth. Every endpoint refuses paths outside the scenarios folder):

| Endpoint | What it does |
| --- | --- |
| `GET /api/play/scenarios` | Playable scenarios and their targets (base if it has `workshop:`, plus `live/*.yaml` with `workshop:`) |
| `GET /api/target?path=` | Frame and actors of a scenario or variant |
| `GET /api/runs?scenario=` | Live games of a scenario, with `finished`, `ended_early`, `max_turns` |
| `GET /api/game?run=` | Game state: turns, `pending_turn`, `human_actors`, `periods`, `turn_unit`, `actor_actions` |
| `GET /api/turn?run=&turn=` | Briefing, menus, outcome, `moves` (parsed actions per actor), `events` (card, news), `needs_translation` |
| `GET /api/history?run=` | Every metric's value at the start and after each turn |
| `GET /api/job?id=` | Job status and log |
| `GET /api/hygiene?scenario=` | Model-setting warnings |
| `POST /api/prepare` | Start a game (`target`, `human_actors`, `max_options`, `strategy`, `overrides`) or prepare the next menus (`target` = run dir) |
| `POST /api/resolve` | Resolve a turn (`run`, `turn`, `picks` {actor: spec}) |
| `POST /api/event-texts` | Write missing news texts (and turn-1 translation) for an older game |

(ECHO 2026-12-08) Facilitator and admin endpoints (`admin.py`):

| Endpoint | What it does |
| --- | --- |
| `GET /admin` | The workshop desk |
| `GET /api/admin/scenarios` | Every scenario under the scenarios folder, live-ready or not |
| `GET /api/admin/scenario?path=` | Inspector data: `describe` overview plus names, card texts, variants, validation, model warnings, run counts |
| `GET /api/stamp?run=` | Fingerprint of the game's files, for the player view to notice changes made elsewhere |
| `GET /api/estimate?target=&turns=` | Cost estimate of one simulated run |
| `GET /api/game-events?run=` | The scenario's events, the pending turn's events and the inject queue |
| `GET /api/debrief?run=&batch=` | The game against simulated runs: bands per measure and turn, event shares, early endings. `batch` empty = same variant and actor model as the game, `all`, or a set id `<folder>\|<variant file>` |
| `GET /api/archive?scenario=` | Live games with metadata, and batch folders with progress and cost |
| `POST /api/inject` | Add an event (`run`, `turn`, `event_id` or `title` + `description`, `rewrite_options`); job |
| `POST /api/inject/remove` | Take back an added event (`run`, `turn`, `event_id`, `rewrite_options`); job |
| `POST /api/rewrite-options` | New options for the pending turn (`run`, `turn`, `actors` or null for all); job |
| `POST /api/undo` | Reopen the last resolved turn (`run`) |
| `POST /api/branch` | Replay copy from a turn (`run`, `turn`, `label`) |
| `POST /api/dry-run` | Dry run (`target`, `human_actors`, `max_options`, `strategy`, `turns`, `overrides`); job |
| `POST /api/run-meta` | Set a game's `label` and `archived` flag |
| `POST /api/batch/start` | Start a batch (`target`, `repeat`, `name`, `turns`, `concurrency`, `confirm`); returns `needs_confirm` above $1 |
| `POST /api/batch/stop` | Stop a batch started from the page (`id`) |
| `GET /api/keys` | Key status per provider (masked), whether the server is local-only, the remembered-keys file |
| `POST /api/keys` | Set a key (`provider`, `key`, `remember`); local-only servers |
| `POST /api/keys/remove` | Remove a key (`provider`) |
| `POST /api/keys/test` | Check the key with one free request (`provider`) |

Behaviour worth knowing:

- Progress: the engine reports progress with `print()`. `_JobStdout` copies those lines into the running job's log; the page maps them to plain text (`PROGRESS` in the page) and to the step row (`resolveSteps`, `prepareSteps`).
- Picks: kept in the browser (`sessionStorage`, key `picks:<run>:<turn>`) as `{opts: [...], text}` per actor until resolve. `spec()` turns them into what the engine takes: an option number, or free text that carries every combined option's full text. On the server, `expand_option_refs()` attaches option texts to typed references like "3 and 6" (during `validate_picks`, so before the engine's multi-pick check).
- Reveal toggle: `localStorage` key `reveal:<run>`; only affects display.
- `parse_actions()` turns each actor's `2-actors/<id>.md` into headline plus text for the outcome and recap; it handles `###` headings (human picks), `**Bold:**` items, numbered lists and plain paragraphs.
- Model-played actors resolve in parallel in `run_resolve_turn` (as in `Orchestrator._run_actors_step`); `workshop.actor_actions` caps their actions via the actor prompt.
- Settings chosen at game start (`max_options`, `strategy`, `output_language`) are recorded in each turn's `menu.json` and reapplied by the chained menus, the news texts and the translation – not in the run's `config.json`.
- Tests: `tests/test_facilitator.py` (server, helpers, parsing, translation, news) and `tests/test_admin.py` (facilitator and admin tools) with the copied `scenarios/live-toy-example` fixture.
- (ECHO 2026-12-08) Locks: the facilitator tools take the game's own lock (`prepare:<run>`), and a resolve takes it too, so an undo or an added event can never run alongside a resolve.

Not built yet (ideas from use): team devices on a local router with per-team links and server-side picks; a compact team sheet and copies per team for printing; translating the interface's own labels, metric names and event-card backs.

## The loop

One command starts or resumes a game – it finds the live-ready scenario, asks new-or-resume when there is anything to ask, and prepares the menus:

```bash
python -m scenario_lab.cli live --skip-model-checks
```

(With a single live-ready scenario and no previous games, it asks nothing at all. Pass a scenario or run directory to skip the questions: `live scenarios/live-toy-example` starts a new game, `live <run-dir>` continues one at its next unfinished turn.)

Then the whole workshop runs on that one command, repeated:

- `live` with fresh menus → print handouts, teams deliberate.
- `live` again → enters the picks through the picker (headers in the terminal, details on paper; `back` revisits, final summary with per-team redo), resolves the turn, and prepares the next turn's menus on the spot.

```bash
python -m scenario_lab.cli live --skip-model-checks   # menus (or picks, if menus are ready)
# print turn-NN/live/*, teams deliberate, repeat
```

`live-resolve` remains for direct use (and `--actor-action` flags for scripting), and `live-menu` for starting a game or regenerating a turn's menus. `live` with a pending turn and `--actor-action` flags resolves non-interactively.

`live-menu` is only needed to start a game (or to regenerate a turn's menus, or with `--no-auto-menu` on the resolve). It rolls the turn's events first (same seeded dice as a simulated turn), so the menus already reflect this turn's shocks. Re-running it reuses the recorded events and overwrites the menus – the teams' situation never changes under a regenerated menu.

`live-resolve` shows each team's option headers in the terminal (descriptions stay on the printed sheets); answer with a number (`3`, `option 3`) or free text for an off-menu move. `back` revisits the previous team, and a final summary lets you redo any team by number or name before confirming. Every team must pick exactly one option. For scripting or tests, pass picks non-interactively instead:

```bash
python -m scenario_lab.cli live-resolve <run> --turn 1 \
  --actor-action us-gov=2 --actor-action us-labs=1 \
  --actor-action china="we propose a joint safety summit" --actor-action eu=4
```

## Finding the files

Live games live under `scenarios/<name>/runs/live-YYYYMMDD-HHMMSS/` (instead of `run-*`). Per turn, `turn-NN/live/` holds `briefing.md` (world summary, metrics, events – present or print for everyone; metrics appear by readable name with their scale and closest reference point, events by their `events.md` title plus one sentence, so the sheets carry no internal ids apart from the team ids the facilitator types), one `menu-<actor>.md` per team, and `menu.json` (machine-readable, for shorthand resolution). Once the turn is resolved, `outcome.md` holds what it produced (narrative, metrics after the turn, events); after the final turn it is titled "Final outcome" and is the only place the ending appears, so present or print it for the debrief. The facilitator UI shows it in place of the menus for any resolved turn, and opens a finished game on it. Everything else in the turn folder is the standard artifact layout, so `costs`, `check-run-integrity`, `resume`, and `branch` all work on live runs unchanged. Note: while teams deliberate, the newest turn holds menus but no resolution yet – `check-run-integrity` reports that honestly as "menus generated, awaiting resolve (pending live turn)" with a warning, not an error.

## Tuning the generated language

To tune what Scenario Lab itself writes – menu options and turn narratives fitted to the room – declare a `workshop:` block in scenario.yaml:

```yaml
workshop:
  audience: "professional colleagues with no AI background"
  tone: "plain, jargon-free, brisk"
```

An optional `actor_actions: 2` in the same block caps how many actions each model-played actor takes per turn. Human teams pick one option per turn, while model-played actors otherwise write three to five actions each and outweigh them. Since it changes the actor prompt, set it in a live variant rather than in a scenario used for batches.

The audience and tone render into the menu and narrative prompts (as `workshop_guidance`, overridable per prompt type like any template). For a non-English group, use `output_language` (e.g. `--override output_language=German`) – menus and briefing content follow. The workshop leader knows the audience and picks the voice herself; there is deliberately no leader-facing notes file.

## 90-minute checklist

- **Use a short scenario.** `live-toy-example` (4 teams, 3 turns) is built for this. Fewer actors = less facilitation load.
- **Freeze rule evolution** (`rule_evolution.freeze_until_turn` covering all turns) so turns resolve fast and the world stays legible.
- **Use cheap models.** Menus cost one call per team per turn; the default `live-toy-example` config runs on the free contributor tier, so a full 3-turn game costs nothing marginal (cost reports show $0.00 for it).
- **Budget ~25 minutes per turn:** 5 min briefing, 10 min team deliberation + cross-team negotiation, 5 min picks + resolution, 5 min presenting the new world state. 3 turns + intro/debrief fits 90 minutes.
- **Decide the end in advance.** Tell the teams how many turns you will play; the leader can stop after any resolved turn – the run is complete as a record wherever it stops.
- **Dry-run the full game** with `--actor-action` flags before the workshop to check timing and handout readability.

## Mixed player modes (some actors model-played)

A game can mix human teams with model-played actors – useful for a small room (three teams plus a model-run fourth) or for keeping a minor actor in play without staffing it:

```bash
python -m scenario_lab.cli live-menu scenarios/live-toy-example --turn 1 --llm-actors eu
python -m scenario_lab.cli live-resolve <run> --turn 1 --actor-action us-gov=2 ...
```

Model-played actors get no menu and no handout; at resolve their actions generate with the same call a simulated turn uses. The choice is recorded in `menu.json`, so later turns (`live-resolve` without the flag, chained auto-menus, the `live` launcher) keep the same mode. Giving a pick for a model-played actor is an error, and so is naming an unknown actor. An explicit `--llm-actors none` switches back to all-human; regenerating a turn's menus never falls back to an older mode. New games can start in a subfolder (`--output-subdir`), and `live-resolve` accepts `--override` flags that apply on top of the menu.json record and ride into later turns.

When the scenario enables negotiations, model-played actors exchange private notes among themselves at resolve (same rounds, contacts, and `2-negotiations/` artifacts as a simulated turn). Human teams negotiate face-to-face in the room – notes addressed to them are rejected with that reason, and the Game Master record carries only model-to-model notes. In an all-human game the rounds are skipped entirely, and a model-played actor with no other model-played actor to write to sits out too (it would only have human teams to write to).

## Options and limitations

- `--max-options N` caps the menu length (default 6). No "do nothing" option is added by default; restraint appears only when the model judges it a genuine move.
- `--strategy sample-distill --samples N` draws N free-form drafts per actor first, then distills them into a menu. More faithful to what the simulation would do, but slower and pricier – `direct` (default) is right for a live clock.
- Teams cannot rewrite statement ledgers or persistent store tables from paper; picks resolve as actions only. Prefer storeless scenarios for live play.
- A live run can be continued with `resume` (the LLM takes over the actors) or forked with `branch` for what-if counterfactuals – handy for a debrief ("what if China had picked option 2?").
