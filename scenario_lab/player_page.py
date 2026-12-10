"""Player view for live games: the page served at / by the facilitator server.

Choose a scenario and variant, tick the actors that human players take, then
play turn by turn: briefing, one tab per human actor with its options, the
model plays the rest, and the outcome follows. Briefings, team sheets and
outcomes print as handouts for a room. Games are ordinary live runs, so they
move freely between the browser and the CLI. Self-contained: no build step and no external assets, so it works
offline on the facilitator's laptop.
"""

# Light palette: warm paper, darker accents so text keeps at least 4.5:1
# contrast on white. Applied when the computer prefers light and no choice is
# stored, or when the toggle sets data-theme="light".
_LIGHT_VARS = """
  color-scheme: light;
  --bg: #f5f3ee;
  --bg-grid: rgba(0,0,0,.035);
  --panel: #ffffff;
  --panel-2: #f4f1eb;
  --line: #e3ded4;
  --line-strong: #c8c0b1;
  --text: #1d2330;
  --muted: #555e6d;
  --faint: #7e8592;
  --accent: #9a6008;
  --accent-dim: rgba(154,96,8,.10);
  --accent-line: rgba(154,96,8,.45);
  --signal: #1d7366;
  --signal-dim: rgba(29,115,102,.10);
  --alert: #b3372a;
  --alert-dim: rgba(179,55,42,.08);
  --topbar-bg: rgba(245,243,238,.93);
  --bar-bg: rgba(255,255,255,.97);
  --scrim: rgba(40,44,52,.42);
  --on-accent: #ffffff;
  --accent-hover: #845205;
  --signal-hover: #155a50;
  --prose: #232a36;
  --strong: #000;
  --body-2: #39414e;
  --card-back: #fbf1dc;
  --card-back-line: rgba(154,96,8,.35);
  --card-back-new: #e6f3f0;
  --card-back-new-line: rgba(29,115,102,.35);
  --warn-text: #5e4006;
  --alert-text: #8a281e;
  --signal-line: rgba(29,115,102,.45);
  --alert-line: rgba(179,55,42,.5);
  --band-outer: rgba(29,115,102,.13);
  --band-inner: rgba(29,115,102,.28);
  --chart-dot: #1d2330;
"""

BASE_CSS = r""":root {
  color-scheme: dark;
  --bg: #0b0e13;
  --bg-grid: rgba(255,255,255,.025);
  --panel: #12171f;
  --panel-2: #171d27;
  --line: #252d3a;
  --line-strong: #344052;
  --text: #dbe1ea;
  --muted: #8691a2;
  --faint: #5b6575;
  --accent: #e3a83c;
  --accent-dim: rgba(227,168,60,.14);
  --accent-line: rgba(227,168,60,.45);
  --signal: #5fb7a8;
  --signal-dim: rgba(95,183,168,.14);
  --alert: #e2675a;
  --alert-dim: rgba(226,103,90,.14);
  --topbar-bg: rgba(11,14,19,.92);
  --bar-bg: rgba(18,23,31,.97);
  --scrim: rgba(6,8,11,.82);
  --on-accent: #17120a;
  --accent-hover: #f0b850;
  --signal-hover: #7fd3c4;
  --prose: #e4e8ee;
  --strong: #fff;
  --body-2: #c9d0da;
  --card-back: #1b1710;
  --card-back-line: rgba(227,168,60,.35);
  --card-back-new: #111c1b;
  --card-back-new-line: rgba(95,183,168,.35);
  --warn-text: #f0d6a6;
  --alert-text: #f3c3bd;
  --signal-line: rgba(95,183,168,.42);
  --alert-line: rgba(226,103,90,.55);
  --band-outer: rgba(95,183,168,.16);
  --band-inner: rgba(95,183,168,.34);
  --chart-dot: #dbe1ea;
  --mono: "SF Mono", ui-monospace, Menlo, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, system-ui, sans-serif;
  --serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
}
* { box-sizing: border-box; }
html, body { margin: 0; min-height: 100%; }
body {
  background: var(--bg);
  background-image:
    linear-gradient(var(--bg-grid) 1px, transparent 1px),
    linear-gradient(90deg, var(--bg-grid) 1px, transparent 1px);
  background-size: 32px 32px;
  color: var(--text);
  font: 15px/1.55 var(--sans);
}
button { font: inherit; cursor: pointer; }
.label {
  font: 600 11px/1.2 var(--mono);
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--muted);
}
.spacer { flex: 1; }
.hidden { display: none !important; }

/* Top bar */
.topbar {
  position: sticky; top: 0; z-index: 20;
  display: flex; align-items: center; gap: 20px;
  padding: 12px 28px;
  background: var(--topbar-bg);
  backdrop-filter: blur(6px);
  border-bottom: 1px solid var(--line);
}
.wordmark { display: flex; align-items: center; gap: 12px; cursor: pointer; }
.wordmark .mark {
  width: 18px; height: 18px; border: 1.5px solid var(--accent);
  transform: rotate(45deg); display: grid; place-items: center;
}
.wordmark .mark::after { content: ""; width: 5px; height: 5px; background: var(--accent); }
.wordmark span { font: 700 13px/1 var(--mono); letter-spacing: .22em; }
.game-title { color: var(--muted); font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.turntrack { display: flex; align-items: center; gap: 6px; }
.pip { width: 30px; height: 6px; background: var(--line-strong); border: 0; padding: 0; transition: background .2s; cursor: default; }
.pip.done { background: var(--signal); cursor: pointer; }
.pip.done:hover { background: var(--signal-hover); }
.pip.current { background: var(--accent); cursor: pointer; }
.pip.viewing { outline: 1px solid var(--text); outline-offset: 3px; }
.period-chip {
  font: 600 12px/1 var(--mono); letter-spacing: .08em; color: var(--accent);
  border: 1px solid var(--accent-line); background: var(--accent-dim);
  padding: 6px 10px; white-space: nowrap;
}

main { max-width: 1280px; margin: 0 auto; padding: 28px; }

/* Setup */
.hero { margin: 24px 0 36px; }
.hero h1 { font: 600 36px/1.15 var(--serif); margin: 10px 0 10px; letter-spacing: -.01em; }
.hero p { color: var(--muted); max-width: 680px; margin: 0; }
.step { margin-bottom: 38px; }
.step-head { display: flex; align-items: baseline; gap: 14px; margin-bottom: 14px; }
.step-num { font: 700 12px/1 var(--mono); color: var(--accent); }
.step-head h2 { font: 600 18px/1.2 var(--sans); margin: 0; }
.grid { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); }
.tile {
  position: relative; text-align: left; color: var(--text);
  display: flex; flex-direction: column; justify-content: flex-start;
  background: var(--panel); border: 1px solid var(--line);
  padding: 16px 18px 18px; transition: border-color .15s, background .15s;
}
.tile:hover { border-color: var(--line-strong); background: var(--panel-2); }
.tile.selected { border-color: var(--accent); background: linear-gradient(180deg, var(--accent-dim), transparent 70%), var(--panel); }
.tile h3 { margin: 0 0 6px; font: 600 16px/1.3 var(--sans); }
.tile p { margin: 0; color: var(--muted); font-size: 13.5px; }
.tile .check {
  position: absolute; top: 14px; right: 14px; width: 18px; height: 18px;
  border: 1.5px solid var(--line-strong); display: grid; place-items: center;
  font: 700 12px/1 var(--mono); color: var(--on-accent);
}
.tile.selected .check { background: var(--accent); border-color: var(--accent); }
.tile .role { position: absolute; bottom: 12px; left: 18px; }
.tile.actor { padding-right: 44px; padding-bottom: 36px; }
.variant-row { display: flex; flex-wrap: wrap; gap: 8px; }
.chip-btn { background: var(--panel); color: var(--text); border: 1px solid var(--line); padding: 8px 14px; font-size: 14px; }
.chip-btn:hover { border-color: var(--line-strong); }
.chip-btn.selected { border-color: var(--accent); color: var(--accent); background: var(--accent-dim); }
.frame { display: flex; flex-wrap: wrap; gap: 32px; margin: 18px 0 18px; }
.frame b { display: block; font: 600 15px/1.3 var(--sans); margin-top: 5px; }
.runs { display: grid; gap: 8px; max-width: 720px; }
.run-row {
  display: flex; align-items: center; gap: 14px; text-align: left; color: var(--text);
  background: var(--panel); border: 1px solid var(--line); padding: 10px 14px;
}
.run-row:hover { border-color: var(--line-strong); }
.run-row .mono { font: 13px var(--mono); color: var(--muted); }
.run-row .go { color: var(--accent); }
.run-row.finished { background: transparent; border-style: dashed; color: var(--faint); }
.run-row.finished .mono { color: var(--faint); }
.run-row.finished .go { color: var(--muted); }
.run-row.finished:hover { border-color: var(--line-strong); color: var(--muted); }
.run-row .status { border: 1px solid var(--line-strong); padding: 3px 6px; color: var(--faint); }

.btn-primary {
  background: var(--accent); color: var(--on-accent); border: 0;
  font: 700 13px/1 var(--mono); letter-spacing: .12em; text-transform: uppercase;
  padding: 14px 22px;
}
.btn-primary:hover:not(:disabled) { background: var(--accent-hover); }
.btn-primary:disabled { background: var(--line-strong); color: var(--faint); cursor: default; }
.btn-ghost {
  background: transparent; color: var(--text); border: 1px solid var(--line-strong);
  font: 600 12px/1 var(--mono); letter-spacing: .1em; text-transform: uppercase; padding: 11px 16px;
}
.btn-ghost:hover { border-color: var(--text); }
.actions-row { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.hint { color: var(--muted); font-size: 13.5px; }

/* Game layout */
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 24px; align-items: start; }
@media (max-width: 1000px) { .layout { grid-template-columns: 1fr; } }
.tabs { display: flex; gap: 2px; border-bottom: 1px solid var(--line); overflow-x: auto; }
.tab {
  background: transparent; color: var(--muted); border: 0; border-bottom: 2px solid transparent;
  padding: 12px 18px 11px; font: 600 12px/1 var(--mono); letter-spacing: .1em; text-transform: uppercase;
  white-space: nowrap; display: flex; align-items: center; gap: 8px;
}
.tab:hover { color: var(--text); }
.tab.active { color: var(--text); border-bottom-color: var(--accent); background: var(--panel); }
.tab .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--line-strong); }
.tab .dot.ready { background: var(--signal); }
.panel { background: var(--panel); border: 1px solid var(--line); border-top: 0; padding: 28px 32px 32px; min-height: 420px; }
.panel-head { margin-bottom: 18px; display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }
.print-tools { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.print-tools .btn-ghost { padding: 8px 11px; font-size: 11px; }
#print-area { display: none; }
@media print {
  @page { margin: 16mm 16mm 18mm; }
  html, body { background: #fff !important; color: #111 !important; }
  body > *:not(#print-area) { display: none !important; }
  #print-area { display: block !important; font: 11pt/1.5 Georgia, "Iowan Old Style", serif; color: #111; }
  .sheet { page-break-after: always; break-after: page; }
  .sheet:last-child { page-break-after: auto; break-after: auto; }
  .sheet .kicker { font: 600 8pt/1.2 Menlo, monospace; letter-spacing: .14em; text-transform: uppercase; color: #555; }
  .sheet h1 { font: 600 19pt/1.2 Georgia, serif; margin: 4pt 0 10pt; }
  .sheet h2 { font: 600 8.5pt/1.2 Menlo, monospace; letter-spacing: .12em; text-transform: uppercase; color: #444; margin: 16pt 0 6pt; border-bottom: .5pt solid #999; padding-bottom: 3pt; }
  .sheet h3 { font: 600 11.5pt/1.3 Georgia, serif; margin: 10pt 0 3pt; }
  .sheet p { margin: 0 0 7pt; }
  .sheet .muted { color: #555; font-size: 9.5pt; }
  .sheet .item { break-inside: avoid; margin-bottom: 8pt; }
  .sheet .opt { display: grid; grid-template-columns: 22pt 1fr; gap: 6pt; break-inside: avoid; margin-bottom: 9pt; }
  .sheet .opt .n { font: 700 11pt/1.3 Menlo, monospace; border: .8pt solid #333; text-align: center; height: 18pt; line-height: 18pt; }
  .sheet table { border-collapse: collapse; width: 100%; font: 9.5pt/1.35 -apple-system, "Segoe UI", sans-serif; }
  .sheet td, .sheet th { border-bottom: .4pt solid #bbb; padding: 3pt 4pt; text-align: left; }
  .sheet th { font-weight: 600; }
  .sheet td.num { text-align: right; font-family: Menlo, monospace; white-space: nowrap; }
  .sheet .lines { margin-top: 6pt; }
  .sheet .lines div { border-bottom: .5pt solid #888; height: 22pt; }
  .sheet .foot { margin-top: 14pt; font: 8pt/1.3 Menlo, monospace; color: #777; }
}
.panel-head h2 { font: 600 27px/1.2 var(--serif); margin: 8px 0 0; }
.prose { font: 16.5px/1.7 var(--serif); color: var(--prose); max-width: 72ch; }
.prose h3 {
  font: 600 12px/1.2 var(--mono); letter-spacing: .12em; text-transform: uppercase;
  color: var(--accent); margin: 26px 0 8px;
}
.prose p { margin: 0 0 14px; }
.prose strong { color: var(--strong); }
.prose code { font: 13px var(--mono); color: var(--muted); }
.prose ul { padding-left: 20px; }
.section-label { margin: 30px 0 12px; display: flex; align-items: center; gap: 12px; }
.section-label::after { content: ""; flex: 1; height: 1px; background: var(--line); }
.events { display: grid; gap: 10px; }
.event { border-left: 3px solid var(--accent); background: var(--panel-2); padding: 12px 16px; }
.event.new { border-left-color: var(--signal); }
.event h4 { margin: 0 0 4px; font: 600 15px/1.35 var(--sans); }
.event p { margin: 0; color: var(--muted); font-size: 14px; }
.event .tag { margin-left: 10px; color: var(--signal); }

/* Options */
.actor-intro { color: var(--muted); max-width: 72ch; margin: 6px 0 0; }
.options { display: grid; gap: 10px; margin-top: 20px; }
.option {
  display: grid; grid-template-columns: 40px 1fr; gap: 14px; align-items: start; text-align: left; color: var(--text);
  background: var(--panel-2); border: 1px solid var(--line); padding: 16px 18px;
  transition: border-color .15s, background .15s;
}
.option:hover { border-color: var(--line-strong); }
.option.selected { border-color: var(--accent); background: linear-gradient(90deg, var(--accent-dim), transparent 60%), var(--panel-2); }
.option { position: relative; }
.option .combine {
  position: absolute; top: 10px; right: 10px; background: transparent; color: var(--faint);
  border: 1px solid var(--line-strong); padding: 5px 8px; font: 600 10.5px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase;
}
.option .combine:hover { color: var(--accent); border-color: var(--accent-line); }
.option.selected .combine { color: var(--accent); border-color: var(--accent-line); background: var(--accent-dim); }
.option > span:nth-child(2) { padding-right: 96px; }
.option { cursor: pointer; }
.option .num {
  width: 32px; height: 32px; border: 1px solid var(--line-strong);
  display: grid; place-items: center; font: 700 14px/1 var(--mono); color: var(--muted);
}
.option.selected .num { background: var(--accent); border-color: var(--accent); color: var(--on-accent); }
.option h4 { margin: 2px 0 4px; font: 600 16px/1.35 var(--sans); }
.option p { margin: 0; color: var(--muted); font-size: 14.5px; }
.own-move { margin-top: 18px; }
.own-move textarea {
  width: 100%; min-height: 84px; margin-top: 8px; resize: vertical;
  background: var(--bg); color: var(--text); border: 1px solid var(--line-strong);
  padding: 12px 14px; font: 15px/1.5 var(--sans);
}
.own-move textarea:focus { outline: none; border-color: var(--accent); }
.own-move.selected textarea { border-color: var(--accent); }
.choice-line { margin-top: 16px; font-size: 14px; color: var(--muted); }
.choice-line b { color: var(--signal); font-weight: 600; }

/* Command bar */
.commandbar {
  position: sticky; bottom: 0; z-index: 15; margin-top: 18px;
  display: flex; align-items: center; gap: 18px;
  background: var(--bar-bg); border: 1px solid var(--line-strong);
  padding: 14px 18px;
}
.ready-list { display: flex; gap: 16px; flex-wrap: wrap; font-size: 13.5px; color: var(--muted); }
.ready-list span::before { content: "○ "; color: var(--faint); }
.ready-list span.ok { color: var(--text); }
.ready-list span.ok::before { content: "● "; color: var(--signal); }

/* Situation panel */
.side { position: sticky; top: 74px; max-height: calc(100vh - 92px); overflow-y: auto; scrollbar-width: thin; scrollbar-color: var(--line-strong) transparent; }
.situation-head { position: sticky; top: 0; background: var(--panel); z-index: 1; }
.situation { background: var(--panel); border: 1px solid var(--line); }
.situation-head { padding: 14px 18px; border-bottom: 1px solid var(--line); display: flex; justify-content: space-between; align-items: baseline; }
.metric { padding: 9px 18px 10px; border-bottom: 1px solid var(--line); }
.metric:last-child { border-bottom: 0; }
.metric-top { display: flex; align-items: baseline; gap: 8px; }
.metric-name { font-size: 13px; flex: 1; }
.metric-val { font: 700 15px/1 var(--mono); }
.metric-delta { font: 12px/1 var(--mono); width: 40px; text-align: right; color: var(--faint); }
.metric-delta.up { color: var(--accent); }
.metric-delta.down { color: var(--signal); }
.metric-bar { position: relative; height: 3px; background: var(--line); margin-top: 8px; }
.metric-bar i { position: absolute; left: 0; top: 0; bottom: 0; background: var(--muted); }
.metric svg { display: block; margin-top: 6px; }
.metric.flag-on { background: var(--alert-dim); }
.metric.flag-on .metric-val { color: var(--alert); }
.metric-ref { font-size: 12px; color: var(--faint); margin-top: 6px; line-height: 1.4; }

/* Overlay */
.overlay { position: fixed; inset: 0; z-index: 50; display: grid; place-items: center; background: var(--scrim); backdrop-filter: blur(3px); }
.overlay-box { width: min(560px, 92vw); background: var(--panel); border: 1px solid var(--line-strong); padding: 28px 30px; }
.overlay-box h2 { font: 600 25px/1.2 var(--serif); margin: 10px 0 6px; }
.scan { height: 2px; background: var(--line); position: relative; overflow: hidden; margin: 18px 0; }
.scan::after {
  content: ""; position: absolute; top: 0; bottom: 0; width: 30%;
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
  animation: scan 1.6s linear infinite;
}
@keyframes scan { from { left: -30%; } to { left: 100%; } }
.joblog { font: 12.5px/1.6 var(--mono); color: var(--muted); max-height: 160px; overflow-y: auto; margin-top: 8px; }
.timer { font: 600 13px var(--mono); color: var(--accent); }

/* Event cards: in-world front, event card on the back */
.flips { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.flip { perspective: 1400px; cursor: pointer; }
.flip-inner { display: grid; transition: transform .55s cubic-bezier(.3,.7,.2,1); transform-style: preserve-3d; height: 100%; }
.flip.flipped .flip-inner { transform: rotateY(180deg); }
.face {
  grid-area: 1 / 1; backface-visibility: hidden; -webkit-backface-visibility: hidden;
  background: var(--panel-2); border: 1px solid var(--line); border-top: 3px solid var(--accent);
  padding: 14px 16px 34px; position: relative;
}
.face.back { transform: rotateY(180deg); background: var(--card-back); border-color: var(--card-back-line); border-top-color: var(--accent); }
.flip.emergent .face.front { border-top-color: var(--signal); }
.flip.emergent .face.back { background: var(--card-back-new); border-color: var(--card-back-new-line); border-top-color: var(--signal); }
.face h4 { margin: 8px 0 6px; font: 600 17px/1.3 var(--serif); }
.face p { margin: 0; color: var(--muted); font-size: 14px; line-height: 1.55; }
.face.front p { color: var(--body-2); }
.face .turn-hint { position: absolute; left: 16px; bottom: 11px; color: var(--faint); }
.flip:hover .turn-hint { color: var(--accent); }
.flip.static { cursor: default; }
.recap { border: 1px solid var(--line); background: var(--panel-2); padding: 16px 18px; margin-bottom: 6px; }
.recap .moves { margin-top: 10px; }
.linkish { background: none; border: 0; padding: 0; color: var(--accent); font: 600 12px/1.2 var(--mono); letter-spacing: .1em; text-transform: uppercase; }
.linkish:hover { text-decoration: underline; }
details.settings { margin-top: 22px; max-width: 900px; border: 1px solid var(--line); background: var(--panel); }
details.settings > summary { cursor: pointer; list-style: none; padding: 12px 16px; font: 600 12px/1.2 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
details.settings > summary::-webkit-details-marker { display: none; }
details.settings > summary::before { content: "▸ "; color: var(--accent); }
details.settings[open] > summary::before { content: "▾ "; }
.settings-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 18px; padding: 4px 16px 16px; }
.settings-grid label { display: flex; flex-direction: column; gap: 6px; }
.settings-grid input, .settings-grid select {
  background: var(--bg); color: var(--text); border: 1px solid var(--line-strong); padding: 9px 10px; font: 14px var(--sans);
}
.settings-grid input:focus, .settings-grid select:focus { outline: none; border-color: var(--accent); }
.settings-grid .hint { font-size: 12.5px; }
.warn { border: 1px solid var(--accent-line); background: var(--accent-dim); color: var(--warn-text); padding: 10px 14px; margin: 14px 0 0; font-size: 13.5px; max-width: 900px; }
.toggle { display: flex; align-items: flex-start; gap: 12px; margin-top: 22px; cursor: pointer; max-width: 720px; }
.toggle input { position: absolute; opacity: 0; }
.toggle .box { flex: none; width: 36px; height: 20px; border: 1px solid var(--line-strong); background: var(--panel); position: relative; transition: background .15s; margin-top: 1px; }
.toggle .box::after { content: ""; position: absolute; top: 3px; left: 3px; width: 12px; height: 12px; background: var(--muted); transition: left .15s, background .15s; }
.toggle input:checked + .box { background: var(--accent-dim); border-color: var(--accent); }
.toggle input:checked + .box::after { left: 19px; background: var(--accent); }
.toggle b { display: block; font-weight: 600; font-size: 14.5px; }
.now { font: 600 17px/1.4 var(--sans); color: var(--text); margin: 4px 0 0; min-height: 24px; }
.steps { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 14px; }
.steps span { font: 11px/1 var(--mono); letter-spacing: .06em; padding: 5px 7px; border: 1px solid var(--line); color: var(--faint); }
.steps span.done { color: var(--signal); border-color: var(--signal-line); }
.steps span.active { color: var(--accent); border-color: var(--accent-line); background: var(--accent-dim); }
.banner { border: 1px solid var(--alert); background: var(--alert-dim); color: var(--alert-text); padding: 12px 16px; margin-bottom: 18px; }
.moves { display: grid; gap: 10px; }
.move { background: var(--panel-2); border-left: 3px solid var(--signal); padding: 12px 16px; }
.move .who { color: var(--signal); margin-bottom: 6px; }
.move h4 { margin: 0 0 4px; font: 600 15.5px/1.35 var(--sans); }
.move p { margin: 0; color: var(--muted); font-size: 14px; }
details.others { margin-top: 12px; border: 1px solid var(--line); }
details.others > summary {
  cursor: pointer; list-style: none; padding: 12px 16px;
  font: 600 12px/1.2 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted);
}
details.others > summary::-webkit-details-marker { display: none; }
details.others > summary::before { content: "▸ "; color: var(--accent); }
details.others[open] > summary::before { content: "▾ "; }
.other { padding: 12px 16px; border-top: 1px solid var(--line); }
.other .who { color: var(--text); margin-bottom: 6px; }
.other ul { margin: 0; padding-left: 18px; color: var(--muted); font-size: 14px; }
.other li { margin-bottom: 4px; }
.other li b { color: var(--text); font-weight: 600; }
.card-grid { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); }
.card { background: var(--panel-2); border: 1px solid var(--line); padding: 14px 16px; }
footer { color: var(--faint); font-size: 12.5px; text-align: center; padding: 28px; }

/* Facilitator tools and admin desk (shared) */
.fac-box { width: min(860px, 94vw); max-height: 88vh; overflow-y: auto; }
.fac-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }
.fac-section { border-top: 1px solid var(--line); margin-top: 22px; padding-top: 18px; }
.fac-section h3 { font: 600 16px/1.3 var(--sans); margin: 0 0 6px; }
.field { display: flex; flex-direction: column; gap: 6px; margin-top: 12px; }
.field input, .field select, .field textarea, .inline-input {
  background: var(--bg); color: var(--text); border: 1px solid var(--line-strong); padding: 9px 10px; font: 14px/1.45 var(--sans);
}
.field textarea { min-height: 76px; resize: vertical; }
.field input:focus, .field select:focus, .field textarea:focus, .inline-input:focus { outline: none; border-color: var(--accent); }
.row { display: flex; gap: 12px; flex-wrap: wrap; align-items: flex-end; }
.row > .field { flex: 1; min-width: 160px; }
.pick-list { display: grid; gap: 6px; max-height: 260px; overflow-y: auto; margin-top: 10px; padding-right: 4px; }
.pick { display: grid; grid-template-columns: 18px 1fr; gap: 10px; text-align: left; color: var(--text); background: var(--panel-2); border: 1px solid var(--line); padding: 10px 12px; cursor: pointer; }
.pick:hover { border-color: var(--line-strong); }
.pick.selected { border-color: var(--accent); background: linear-gradient(90deg, var(--accent-dim), transparent 60%), var(--panel-2); }
.pick .radio { width: 14px; height: 14px; border: 1.5px solid var(--line-strong); border-radius: 50%; margin-top: 3px; }
.pick.selected .radio { background: var(--accent); border-color: var(--accent); }
.pick b { font-weight: 600; }
.pick p { margin: 3px 0 0; color: var(--muted); font-size: 13px; }
.badge { font: 600 10.5px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase; border: 1px solid var(--line-strong); color: var(--muted); padding: 3px 6px; white-space: nowrap; }
.badge.accent { color: var(--accent); border-color: var(--accent-line); }
.badge.signal { color: var(--signal); border-color: var(--signal-line); }
.badge.alert { color: var(--alert); border-color: var(--alert-line); }
.list-line { display: flex; align-items: center; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--line); font-size: 14px; }
.list-line:last-child { border-bottom: 0; }
.seg { display: inline-flex; border: 1px solid var(--line-strong); }
.seg button { background: transparent; color: var(--muted); border: 0; padding: 8px 12px; font: 600 11.5px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase; }
.seg button.on { background: var(--accent-dim); color: var(--accent); }
.btn-small { padding: 7px 10px !important; font-size: 11px !important; }
.btn-danger { border-color: var(--alert-line) !important; color: var(--alert-text) !important; }
.btn-danger:hover { border-color: var(--alert) !important; }
.band-legend { display: flex; gap: 16px; flex-wrap: wrap; font-size: 12.5px; color: var(--muted); margin: 6px 0 14px; }
.band-legend i { display: inline-block; width: 18px; height: 8px; margin-right: 6px; vertical-align: middle; }
table.plain { border-collapse: collapse; width: 100%; font-size: 13.5px; }
table.plain td, table.plain th { border-bottom: 1px solid var(--line); padding: 7px 8px; text-align: left; vertical-align: top; }
table.plain th { font: 600 11px/1.2 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
table.plain td.num { text-align: right; font-family: var(--mono); white-space: nowrap; }
.chartable { cursor: pointer; position: relative; transition: border-color .15s; }
.chartable:hover, .chartable:focus-visible { border-color: var(--accent-line); outline: none; }
.chartable::after { content: "\2197"; position: absolute; top: 10px; right: 12px; font-size: 12px; color: var(--faint); }
.chartable:hover::after { color: var(--accent); }
.chartable .metric-top { padding-right: 16px; }
svg.chart text { font-family: var(--mono); fill: var(--faint); }
.chart-box { width: min(1000px, 94vw); max-height: 92vh; overflow-y: auto; }
.chart-wrap { position: relative; margin-top: 16px; }
.chart-tip {
  position: absolute; top: 8px; z-index: 2; pointer-events: none; min-width: 190px; max-width: 300px;
  background: var(--panel); border: 1px solid var(--line-strong); padding: 10px 12px; font-size: 13px; line-height: 1.5;
  box-shadow: 0 6px 18px rgba(0,0,0,.18);
}
.chart-tip b { font-weight: 600; }
.chart-tip .k { color: var(--muted); }
.chart-tip .v { font-family: var(--mono); color: var(--text); }
.ev-row { border-top: 1px solid var(--line); padding: 8px 0; }
.ev-row:first-of-type { border-top: 0; }
.ev-row > summary { cursor: pointer; list-style: none; }
.ev-row > summary::-webkit-details-marker { display: none; }
.ev-row > summary:hover b { color: var(--accent); }
.sharebar { position: relative; height: 6px; background: var(--line); width: 120px; display: inline-block; vertical-align: middle; }
.sharebar i { position: absolute; left: 0; top: 0; bottom: 0; background: var(--muted); }
footer a { color: var(--muted); }
.theme-btn {
  background: transparent; color: var(--muted); border: 1px solid var(--line-strong);
  width: 32px; height: 32px; display: grid; place-items: center; font-size: 15px; line-height: 1; padding: 0;
}
.theme-btn:hover { color: var(--accent); border-color: var(--accent-line); }
""" + ':root[data-theme="light"] {' + _LIGHT_VARS + """}
@media (prefers-color-scheme: light) { :root:not([data-theme="dark"]) {""" + _LIGHT_VARS + """} }
""" + r""""""

# Applied in <head>, before anything is drawn, so a stored choice never
# flashes the other theme. No stored choice: follow the computer's setting.
THEME_HEAD = """<script>try{var t=localStorage.getItem("theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}</script>"""

THEME_BUTTON = """<button class="theme-btn" id="theme-btn" type="button"></button>"""

# The toggle switches between light and dark and remembers the choice in this
# browser; shift-click goes back to following the computer's setting.
THEME_JS = r"""
(function themeToggle() {
  const btn = document.getElementById("theme-btn");
  const media = window.matchMedia("(prefers-color-scheme: light)");
  const current = () => document.documentElement.dataset.theme || (media.matches ? "light" : "dark");
  const paint = () => {
    const light = current() === "light";
    btn.textContent = light ? "\u263E" : "\u2600";
    btn.title = (light ? "Switch to the dark theme" : "Switch to the light theme") + " (shift-click: follow the computer)";
  };
  btn.onclick = (ev) => {
    if (ev.shiftKey) { delete document.documentElement.dataset.theme; localStorage.removeItem("theme"); }
    else { const next = current() === "light" ? "dark" : "light"; document.documentElement.dataset.theme = next; localStorage.setItem("theme", next); }
    paint();
  };
  media.addEventListener("change", paint);
  paint();
})();
"""


PLAYER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Scenario Lab</title>
""" + THEME_HEAD + r"""
<style>
""" + BASE_CSS + r"""</style>
</head>
<body>
<div class="topbar">
  <div class="wordmark" id="home" title="Back to start"><div class="mark"></div><span>SCENARIO LAB</span></div>
  <div class="game-title" id="game-title"></div>
  <div class="spacer"></div>
  <div class="turntrack" id="turntrack"></div>
  <div class="period-chip hidden" id="period-chip"></div>
  """ + THEME_BUTTON + r"""
  <button class="btn-ghost btn-small hidden" id="fac-btn" title="Add events, rewrite options, undo a turn, replay from a turn">Facilitator</button>
</div>

<main>
  <div id="error" class="banner hidden"></div>

  <section id="setup">
    <div class="hero">
      <div class="label">Live strategic simulation</div>
      <h1>Take a seat at the table.</h1>
      <p>Choose a scenario and the actors you will play. The model plays everyone else, and each turn the world moves on from what all of you decide.</p>
    </div>
    <div class="step">
      <div class="step-head"><span class="step-num">01</span><h2>Scenario</h2></div>
      <div class="grid" id="scenario-list"></div>
    </div>
    <div class="step hidden" id="step-variant">
      <div class="step-head"><span class="step-num">02</span><h2>Variant</h2></div>
      <div class="variant-row" id="variant-list"></div>
      <div class="frame" id="frame"></div>
      <div id="hygiene"></div>
      <div class="hidden" id="runs-wrap">
        <div class="label" style="margin-bottom:10px">Or open an earlier game</div>
        <div class="runs" id="run-list"></div>
      </div>
    </div>
    <div class="step hidden" id="step-actors">
      <div class="step-head"><span class="step-num">03</span><h2>Who plays whom</h2></div>
      <p class="hint" style="margin:-4px 0 14px">Tick the actors that human players take. Unticked actors are played by the model.</p>
      <div class="grid" id="actor-list"></div>
      <div class="actions-row" style="margin-top:22px">
        <button class="btn-primary" id="start-btn" disabled>Begin the game</button>
        <span class="hint" id="start-hint">Choose at least one actor.</span>
      </div>
      <details class="settings">
        <summary>Game settings</summary>
        <div class="settings-grid">
          <label><span class="label">Options per team</span><input type="number" id="set-maxopts" min="1" max="12" value="6"><span class="hint">At most this many; the model offers fewer when there are fewer distinct moves.</span></label>
          <label><span class="label">How options are written</span><select id="set-strategy"><option value="direct">Fast: one call per team</option><option value="sample-distill">Faithful: drafts first, slower</option></select><span class="hint">Faithful drafts several free moves for the actor first and distills the options from them.</span></label>
          <label><span class="label">Language</span><input type="text" id="set-lang" placeholder="Scenario default (e.g. Swedish, German)"><span class="hint">Options, briefings, news and outcomes are written in this language.</span></label>
        </div>
      </details>
      <label class="toggle"><input type="checkbox" id="reveal-toggle"><span class="box"></span><span><b>Reveal the other actors' moves</b><span class="hint">After each turn, show what the model-played actors did behind the scenes. Off keeps players to what their real-world counterparts would know.</span></span></label>
    </div>
  </section>

  <section id="game" class="hidden">
    <div class="layout">
      <div>
        <div class="tabs" id="tabs"></div>
        <div class="panel" id="panel"></div>
        <div class="commandbar hidden" id="commandbar">
          <div class="ready-list" id="ready-list"></div>
          <div class="spacer"></div>
          <button class="btn-primary" id="resolve-btn" disabled>Resolve</button>
        </div>
      </div>
      <aside class="side">
        <div class="situation">
          <div class="situation-head"><span class="label">Situation</span><span class="label" id="situation-when"></span></div>
          <div id="metrics"></div>
        </div>
      </aside>
    </div>
  </section>
</main>

<div class="overlay hidden" id="overlay">
  <div class="overlay-box">
    <div class="label" id="overlay-label">In progress</div>
    <h2 id="overlay-title">The other actors are moving</h2>
    <p class="hint" id="overlay-text"></p>
    <div class="scan"></div>
    <div class="label">Now</div>
    <div class="now" id="overlay-now">Starting…</div>
    <div class="steps" id="overlay-steps"></div>
    <div class="actions-row" style="justify-content:space-between;margin-top:18px"><span class="label">Log</span><span class="timer" id="timer">0:00</span></div>
    <div class="joblog" id="joblog"></div>
  </div>
</div>

<div class="overlay hidden" id="chart-modal">
  <div class="overlay-box chart-box">
    <div class="fac-head"><div><div class="label" id="chart-label"></div><h2 id="chart-title" style="margin-top:8px"></h2></div><button class="btn-ghost btn-small" id="chart-close">Close</button></div>
    <div class="chart-wrap" id="chart-wrap"></div>
    <div id="chart-notes"></div>
  </div>
</div>

<div class="overlay hidden" id="fac">
  <div class="overlay-box fac-box">
    <div class="fac-head"><div><div class="label">Facilitator tools</div><h2 id="fac-title" style="margin-top:8px">This game</h2></div><button class="btn-ghost btn-small" id="fac-close">Close</button></div>
    <div id="fac-body"></div>
  </div>
</div>

<footer>Scenario Lab · simulated futures, not forecasts · <a href="/admin">Workshop desk</a></footer>
<div id="print-area"></div>

<script>
const $ = (id) => document.getElementById(id);
const S = {
  scenarios: [], scenario: null, target: null, info: null, humans: new Set(),
  run: null, game: null, history: null, turn: null, payload: null, tab: "briefing", sel: {},
};

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function inline(t) {
  return esc(t)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
}
function md(src) {
  let out = "", inList = false;
  const close = () => { if (inList) { out += "</ul>"; inList = false; } };
  for (const line of String(src || "").split("\n")) {
    let m;
    if (/^\s*\|/.test(line)) continue;
    if ((m = line.match(/^(#{1,4})\s+(.*)/))) { close(); out += "<h3>" + inline(m[2]) + "</h3>"; }
    else if (/^\s*[-*]\s+/.test(line)) { if (!inList) { out += "<ul>"; inList = true; } out += "<li>" + inline(line.replace(/^\s*[-*]\s+/, "")) + "</li>"; }
    else if (line.trim() === "") close();
    else { close(); out += "<p>" + inline(line) + "</p>"; }
  }
  close();
  return out;
}
/* Split a briefing or outcome sheet into narrative and events; the metrics
   table and team list are shown elsewhere in this view. */
function parseSheet(src) {
  const parts = String(src || "").split(/\n(?=## )/);
  const head = (parts.shift() || "").replace(/^# .*\n?/, "");
  const sheet = { narrative: head.trim(), events: [] };
  for (const part of parts) {
    const title = part.split("\n")[0].replace(/^##\s+/, "").toLowerCase();
    if (title.startsWith("events")) {
      for (const line of part.split("\n").slice(1)) {
        const m = line.match(/^\s*-\s+\*\*(.+?)\*\*:?\s*(.*)$/);
        if (m) sheet.events.push({ title: m[1], text: m[2] });
        else if (/^\s*-\s+/.test(line)) sheet.events.push({ title: line.replace(/^\s*-\s+/, ""), text: "" });
      }
    } else if (!title.startsWith("world metrics") && !title.startsWith("teams")) {
      sheet.narrative += "\n\n" + part;
    }
  }
  sheet.narrative = sheet.narrative.replace(/\*\*The game is over\.\*\*/, "").trim();
  return sheet;
}

async function api(path, body) {
  const opts = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  const r = await fetch(path, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok || data.error) throw new Error(data.error || ("Request failed: " + r.status));
  return data;
}
function showError(msg) { const e = $("error"); e.textContent = msg; e.classList.remove("hidden"); window.scrollTo(0, 0); }
function clearError() { $("error").classList.add("hidden"); }

/* ---------- Setup ---------- */
async function loadSetup() {
  S.run = null; S.game = null; history.replaceState(null, "", location.pathname);
  $("setup").classList.remove("hidden"); $("game").classList.add("hidden");
  $("game-title").textContent = ""; $("turntrack").innerHTML = ""; $("period-chip").classList.add("hidden"); $("fac-btn").classList.add("hidden");
  try { S.scenarios = (await api("/api/play/scenarios")).scenarios; }
  catch (e) { showError(e.message); return; }
  const list = $("scenario-list");
  if (!S.scenarios.length) {
    list.innerHTML = '<p class="hint">No scenarios are ready for live play. A scenario becomes playable with a <code>workshop:</code> block in its scenario.yaml or in a variant under <code>live/</code>.</p>';
    return;
  }
  list.innerHTML = S.scenarios.map((s, i) => {
    const d = s.description.length > 220 ? s.description.slice(0, 220) + "…" : s.description;
    return `<button class="tile" data-i="${i}"><h3>${esc(s.name)}</h3><p>${esc(d)}</p></button>`;
  }).join("");
  list.querySelectorAll(".tile").forEach((b) => b.onclick = () => pickScenario(+b.dataset.i));
}
function pickScenario(i) {
  S.scenario = S.scenarios[i]; S.target = null; S.info = null; S.humans = new Set();
  document.querySelectorAll("#scenario-list .tile").forEach((b) => b.classList.toggle("selected", +b.dataset.i === i));
  $("step-variant").classList.remove("hidden"); $("step-actors").classList.add("hidden"); $("frame").innerHTML = "";
  const v = $("variant-list");
  v.innerHTML = S.scenario.targets.map((t, j) => `<button class="chip-btn" data-j="${j}">${esc(t.label)}</button>`).join("");
  v.querySelectorAll(".chip-btn").forEach((b) => b.onclick = () => pickTarget(+b.dataset.j));
  loadRuns();
  if (S.scenario.targets.length === 1) pickTarget(0);
}
async function loadRuns() {
  try {
    const runs = (await api("/api/runs?scenario=" + encodeURIComponent(S.scenario.id))).runs;
    $("runs-wrap").classList.toggle("hidden", !runs.length);
    $("run-list").innerHTML = runs.slice(0, 8).map((r) => {
      const n = r.completed_turns || 0;
      const played = `${n}${r.max_turns ? " of " + r.max_turns : ""} turn${(r.max_turns || n) === 1 ? "" : "s"} played`;
      const status = r.finished ? (r.ended_early ? "Ended early" : "Finished") : "";
      const tags = (r.dry_run ? '<span class="badge">Dry run</span>' : "") + (r.label && !r.dry_run ? `<span>${esc(r.label)}</span>` : "");
      return `<button class="run-row ${r.finished ? "finished" : ""}" data-run="${esc(r.run_dir)}"><span class="mono">${esc(r.name)}</span>${tags}<span>${played}</span>${status ? `<span class="label status">${status}</span>` : ""}<span class="spacer"></span><span class="label go">${r.finished ? "Review →" : "Continue →"}</span></button>`;
    }).join("");
    $("run-list").querySelectorAll(".run-row").forEach((b) => b.onclick = () => openGame(b.dataset.run));
  } catch (e) { /* listing earlier games is optional */ }
}
async function pickTarget(j) {
  S.target = S.scenario.targets[j].path; S.humans = new Set();
  document.querySelectorAll("#variant-list .chip-btn").forEach((b) => b.classList.toggle("selected", +b.dataset.j === j));
  clearError();
  try { S.info = await api("/api/target?path=" + encodeURIComponent(S.target)); }
  catch (e) { showError(e.message); return; }
  $("frame").innerHTML =
    `<div><span class="label">Starts</span><b>${esc(S.info.start_date)}</b></div>` +
    `<div><span class="label">Each turn</span><b>${esc(S.info.time_scale.replace(/ per turn$/, ""))}</b></div>` +
    `<div><span class="label">Turns</span><b>${S.info.max_turns}</b></div>` +
    `<div><span class="label">Actors</span><b>${S.info.actors.length}</b></div>`;
  $("step-actors").classList.remove("hidden");
  renderActors();
  $("hygiene").innerHTML = "";
  try {
    const hyg = await api("/api/hygiene?scenario=" + encodeURIComponent(S.target));
    if (hyg.warnings && hyg.warnings.length) $("hygiene").innerHTML = `<div class="warn"><b>Model settings:</b> ${hyg.warnings.map(esc).join("<br>")}</div>`;
  } catch (e) { /* warnings are optional */ }
}
function renderActors() {
  const list = $("actor-list");
  list.innerHTML = S.info.actors.map((a) => {
    const on = S.humans.has(a.id);
    return `<button class="tile actor ${on ? "selected" : ""}" data-id="${esc(a.id)}"><span class="check">${on ? "✓" : ""}</span><h3>${esc(a.name)}</h3><p>${esc(a.description)}</p><span class="label role" style="color:${on ? "var(--accent)" : "var(--faint)"}">${on ? "Human player" : "Played by the model"}</span></button>`;
  }).join("");
  list.querySelectorAll(".tile").forEach((b) => b.onclick = () => {
    const id = b.dataset.id;
    if (S.humans.has(id)) S.humans.delete(id); else S.humans.add(id);
    renderActors();
  });
  const n = S.humans.size;
  $("start-btn").disabled = n === 0;
  $("start-hint").textContent = n === 0 ? "Choose at least one actor." :
    `${n} human player${n === 1 ? "" : "s"}, ${S.info.actors.length - n} played by the model.`;
}
$("start-btn").onclick = async () => {
  clearError();
  try {
    const humans = S.info.actors.filter((a) => S.humans.has(a.id)).map((a) => a.name);
    const lang = $("set-lang").value.trim();
    const { job } = await api("/api/prepare", {
      target: S.target, human_actors: [...S.humans],
      max_options: Math.max(1, parseInt($("set-maxopts").value, 10) || 6),
      strategy: $("set-strategy").value,
      overrides: lang ? ["output_language=" + lang] : null,
    });
    const res = await waitJob(job, "New game", "Setting the scene",
      "The model rolls the opening events, writes the options for each human player and the news for the first briefing. This takes about a minute.",
      prepareSteps(humans, !!lang));
    if (res) {
      localStorage.setItem("reveal:" + res.run_dir, $("reveal-toggle").checked ? "1" : "0");
      openGame(res.run_dir);
    }
  } catch (e) { showError(e.message); }
};

/* ---------- Background jobs ---------- */
/* Engine progress lines, as players should read them. */
const PROGRESS = [
  [/^Rolling events/, () => "Rolling the dice for this period's events"],
  [/^… (.+): sampling/, (m) => `Drafting options for ${m[1]}`],
  [/^… (.+): requesting options/, (m) => `Writing the options for ${m[1]}`],
  [/^… (.+): retrying/, (m) => `Writing the options for ${m[1]} (second try)`],
  [/^→ (.+): \d+ options/, (m) => `Options ready for ${m[1]}`],
  [/^Resolving turn/, () => "Collecting the moves"],
  [/^… (.+) \(model-played/, (m) => `${m[1]} is deciding`],
  [/^→ (.+): model-played/, (m) => `${m[1]} has decided`],
  [/^→ (.+): (option \d+|free text)/, (m) => `${m[1]}: your move is in`],
  [/Updating metric rules/, () => "The Game Master reviews how the world works"],
  [/Updating metrics and narrative/, () => "The Game Master works out what happened"],
  [/Checking constitution/, () => "Checking the result for consistency"],
  [/Summarizing the turn/, () => "Writing the record of the period"],
  [/^Preparing turn \d+ menus/, () => "Preparing the next briefing"],
  [/^Writing the news/, () => "Writing the news for the briefing"],
  [/^Translating the opening briefing into (.+?)\.*$/, (m) => `Translating the opening briefing into ${m[1]}`],
  [/^Turn \d+ resolved/, () => "The period is resolved"],
  [/^Done\.$/, () => "Done"],
];
function friendly(line) {
  for (const [re, f] of PROGRESS) { const m = line.match(re); if (m) return f(m); }
  return null;
}
function prepareSteps(humanNames, translate) {
  return [{ label: "Events", re: /^Rolling events/ }]
    .concat(humanNames.map((n) => ({ label: "Options: " + n, re: new RegExp("^… " + reEsc(n) + ": (requesting|sampling)") })))
    .concat(translate ? [{ label: "Translation", re: /^Translating the opening/ }] : [])
    .concat([{ label: "News", re: /^Writing the news/ }]);
}
function resolveSteps() {
  const humans = new Set(S.game.human_actors || []);
  const steps = [{ label: "Moves", re: /^Resolving turn/ }];
  for (const a of S.game.actors) if (!humans.has(a.id)) steps.push({
    label: a.name, actor: true,
    re: new RegExp("^… " + reEsc(a.name) + " \\(model-played"),
    doneRe: new RegExp("^→ " + reEsc(a.name) + ": model-played"),
  });
  return steps.concat([
    { label: "Rules", re: /Updating metric rules/ },
    { label: "Game Master", re: /Updating metrics and narrative/ },
    { label: "Record", re: /Summarizing the turn/ },
    { label: "Next briefing", re: /^(Preparing turn|Rolling events)/ },
    { label: "News", re: /^Writing the news/ },
  ]);
}
function reEsc(t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
/* Step states from the log. Steps with a done pattern (the actors, who
   decide in parallel) are done when it appears; the others count as done
   once a later step has started. */
function stepStates(steps, log, finished) {
  let last = -1;
  steps.forEach((st, i) => { if (log.some((l) => st.re.test(l))) last = Math.max(last, i); });
  return steps.map((st, i) => {
    const started = log.some((l) => st.re.test(l));
    if (finished) return "done";
    if (st.doneRe) return log.some((l) => st.doneRe.test(l)) ? "done" : (started ? "active" : "");
    return i < last ? "done" : (i === last ? "active" : "");
  });
}
function renderSteps(steps, log, finished) {
  if (!steps || !steps.length) { $("overlay-steps").innerHTML = ""; return null; }
  const states = stepStates(steps, log, finished);
  // Actors light up while they are deciding and go back to the base state
  // when done; the other steps keep their done marking.
  $("overlay-steps").innerHTML = steps.map((st, i) =>
    `<span class="${st.actor && states[i] === "done" ? "" : states[i]}">${esc(st.label)}</span>`).join("");
  const working = steps.some((st, i) => st.actor && states[i] === "active");
  if (!working) return null;
  let lastDone = null;
  for (const line of log) {
    const st = steps.find((x) => x.actor && x.doneRe.test(line));
    if (st) lastDone = st.label;
  }
  return lastDone ? `${lastDone} has decided` : "The other actors are deciding";
}
async function waitJob(jobId, label, title, text, steps) {
  $("overlay-label").textContent = label; $("overlay-title").textContent = title; $("overlay-text").textContent = text;
  $("overlay-now").textContent = "Starting…"; renderSteps(steps, [], false);
  $("joblog").innerHTML = ""; $("timer").textContent = "0:00"; $("overlay").classList.remove("hidden");
  const t0 = Date.now();
  const tick = setInterval(() => {
    const s = Math.floor((Date.now() - t0) / 1000);
    $("timer").textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
  }, 500);
  try {
    for (;;) {
      await new Promise((r) => setTimeout(r, 1500));
      const job = await api("/api/job?id=" + encodeURIComponent(jobId));
      const lines = job.log.map((l) => l.replace(/\s*\(waiting for the model\)/, "").replace(/\.\.\.$/, "…"));
      $("joblog").innerHTML = lines.map((l) => "› " + esc(l)).join("<br>");
      $("joblog").scrollTop = 1e6;
      const nice = job.log.map(friendly).filter(Boolean);
      const parallel = renderSteps(steps, job.log, job.status === "done");
      if (parallel) $("overlay-now").textContent = parallel;
      else if (nice.length) $("overlay-now").textContent = nice[nice.length - 1];
      if (job.status === "done") return job.result;
      if (job.status === "error") throw new Error(job.error);
    }
  } finally { clearInterval(tick); $("overlay").classList.add("hidden"); }
}

/* ---------- Game ---------- */
async function openGame(runDir, tab) {
  clearError();
  S.run = runDir; history.replaceState(null, "", "#run=" + encodeURIComponent(runDir));
  $("setup").classList.add("hidden"); $("game").classList.remove("hidden"); $("fac-btn").classList.remove("hidden");
  S.debrief = null;
  await refreshGame();
  if (tab && S.payload && S.payload.resolved) { S.tab = tab; render(); }
}
async function refreshGame(preferOutcome) {
  try {
    S.game = await api("/api/game?run=" + encodeURIComponent(S.run));
    S.history = await api("/api/history?run=" + encodeURIComponent(S.run));
  } catch (e) { showError(e.message); return; }
  const g = S.game;
  setGameTitle();
  if (g.pending_turn && !preferOutcome) return showTurn(g.pending_turn);
  const last = g.completed_turns || 0;
  if (last > 0) return showTurn(last);
  if (!g.finished) return prepareNext();
}
/* ---------- Sync: follow changes made in another window ----------
   The projector can show this view while the facilitator works from a
   second window (or the CLI): every few seconds the game's fingerprint is
   checked, and on a change the view is redrawn in place. Not while this
   window is busy (a job, a panel, typing), and never starting model calls. */
const SYNC = { stamp: null, timer: null, pending: false };
async function syncStamp() {
  if (!S.run) return;
  try { SYNC.stamp = (await api("/api/stamp?run=" + encodeURIComponent(S.run))).stamp; } catch (e) { /* next tick */ }
}
function syncBusy() {
  const open = (id) => !$(id).classList.contains("hidden");
  const typing = document.activeElement && /^(TEXTAREA|INPUT|SELECT)$/.test(document.activeElement.tagName);
  return open("overlay") || open("fac") || open("chart-modal") || typing || document.visibilityState !== "visible";
}
async function syncTick() {
  if (!S.run || $("game").classList.contains("hidden") || !SYNC.stamp) return;
  let stamp;
  try { stamp = (await api("/api/stamp?run=" + encodeURIComponent(S.run))).stamp; } catch (e) { return; }
  if (stamp === SYNC.stamp && !SYNC.pending) return;
  if (syncBusy()) { SYNC.pending = stamp !== SYNC.stamp || SYNC.pending; return; }
  SYNC.pending = false;
  await softRefresh();
}
async function softRefresh() {
  const keep = { tab: S.tab, turn: S.turn, y: window.scrollY, resolved: S.payload && S.payload.resolved };
  const oldMenus = S.payload && S.payload.menus ? JSON.stringify(S.payload.menus) : null;
  const oldMenusObj = S.payload && S.payload.menus;
  try {
    S.game = await api("/api/game?run=" + encodeURIComponent(S.run));
    S.history = await api("/api/history?run=" + encodeURIComponent(S.run));
  } catch (e) { return; }
  const g = S.game, done = g.completed_turns || 0;
  setGameTitle();
  const known = (g.turns || []).find((t) => t.turn === keep.turn);
  let target = keep.turn;
  // Follow the game when the viewed turn is gone (undone) or was resolved
  // elsewhere while this window was waiting on it.
  if (!known || (!keep.resolved && known.resolved)) target = g.pending_turn || done;
  else if (keep.resolved && !known.resolved) target = keep.turn;  // undone: the turn is open again
  if (!target) { await syncStamp(); return; }
  S.debrief = null;
  await showTurn(target);
  if (target === keep.turn && S.payload && oldMenusObj && S.payload.menus && JSON.stringify(S.payload.menus) !== oldMenus) {
    // Options rewritten elsewhere: drop this window's picks of changed menus.
    for (const id of Object.keys(S.payload.menus)) {
      const a = JSON.stringify((oldMenusObj[id] || {}).options || []), b = JSON.stringify(S.payload.menus[id].options);
      if (a !== b && S.sel[id]) S.sel[id].opts = [];
    }
    savePicks();
  }
  const tabs = [...document.querySelectorAll("#tabs .tab")].map((t) => t.dataset.tab);
  if (target === keep.turn && tabs.includes(keep.tab)) { S.tab = keep.tab; render(); }
  if (target === keep.turn) window.scrollTo({ top: keep.y });
  await syncStamp();
}
SYNC.timer = setInterval(syncTick, 4000);
document.addEventListener("focusout", () => { if (SYNC.pending) setTimeout(syncTick, 300); });

function setGameTitle() {
  const g = S.game;
  $("game-title").textContent = g.scenario_name + (g.meta && g.meta.label ? " · " + g.meta.label : "");
}
async function prepareNext() {
  clearError();
  try {
    const { job } = await api("/api/prepare", { target: S.run });
    await waitJob(job, "Next " + unit(), "Preparing the briefing", `The model rolls this ${unit()}'s events, writes the options and the news.`,
      prepareSteps((S.game.human_actors || []).map(actorName)));
    await refreshGame();
  } catch (e) { showError(e.message); }
}
async function showTurn(n) {
  try { S.payload = await api(`/api/turn?run=${encodeURIComponent(S.run)}&turn=${n}`); }
  catch (e) { showError(e.message); return; }
  syncStamp();
  S.turn = n; S.prev = null;
  if (!S.payload.resolved) {
    S.sel = {};
    try {
      const saved = JSON.parse(sessionStorage.getItem(pickKey()) || "{}");
      for (const [id, v] of Object.entries(saved)) {
        if (v && typeof v === "object") S.sel[id] = { opts: (v.opts || []).map(Number), text: String(v.text || "") };
        else if (/^\d+$/.test(String(v))) S.sel[id] = { opts: [+v], text: "" };
        else S.sel[id] = { opts: [], text: String(v) };
      }
    } catch (e) { S.sel = {}; }
    S.tab = "briefing";
    if (n > 1) {
      try { S.prev = await api(`/api/turn?run=${encodeURIComponent(S.run)}&turn=${n - 1}`); } catch (e) { S.prev = null; }
    }
    requestEventTexts(n);
  } else {
    S.tab = "outcome";
  }
  render();
  window.scrollTo({ top: 0 });
}
/* Older games have no in-world event texts yet: write them once, quietly. */
async function requestEventTexts(n) {
  const evs = S.payload.events || [];
  const key = "texts:" + S.run + ":" + n;
  const missingNews = evs.length && !evs.some((e) => e.headline || e.text);
  if ((!missingNews && !S.payload.needs_translation) || S[key]) return;
  S[key] = true; S.textsPending = true;
  try {
    const { job } = await api("/api/event-texts", { run: S.run, turn: n });
    for (let i = 0; i < 120; i++) {
      await new Promise((r) => setTimeout(r, 1500));
      const st = await api("/api/job?id=" + encodeURIComponent(job));
      if (st.status !== "running") break;
    }
    const fresh = await api(`/api/turn?run=${encodeURIComponent(S.run)}&turn=${n}`);
    if (S.turn === n && S.payload && !S.payload.resolved) {
      S.payload.events = fresh.events; S.payload.briefing_md = fresh.briefing_md; S.payload.needs_translation = fresh.needs_translation;
      S.textsPending = false; render();
    }
  } catch (e) { /* the general descriptions stay */ }
  S.textsPending = false;
}
function unit() { return (S.game && S.game.turn_unit) || "turn"; }
function revealed() { return localStorage.getItem("reveal:" + S.run) === "1"; }
function pickKey() { return "picks:" + S.run + ":" + S.turn; }
function humanIds() { return S.payload && S.payload.menus ? Object.keys(S.payload.menus) : []; }
function periodOf(n) { return (S.game.periods || {})[String(n)] || ("Turn " + n); }
function isFinal() { return S.game.finished && S.turn === (S.game.completed_turns || 0); }

function render() {
  const g = S.game, p = S.payload, resolved = p.resolved, humans = humanIds();
  const done = g.completed_turns || 0;

  let pips = "";
  for (let i = 1; i <= g.max_turns; i++) {
    const cls = i <= done ? "done" : (i === g.pending_turn ? "current" : "");
    pips += `<button class="pip ${cls} ${i === S.turn ? "viewing" : ""}" data-t="${i}" title="Turn ${i}: ${esc(periodOf(i))}"></button>`;
  }
  $("turntrack").innerHTML = pips;
  $("turntrack").querySelectorAll(".pip.done, .pip.current").forEach((b) => b.onclick = () => showTurn(+b.dataset.t));
  const chip = $("period-chip");
  chip.textContent = `Turn ${S.turn} / ${g.max_turns} · ${periodOf(S.turn)}`;
  chip.classList.remove("hidden");

  const tabs = [];
  if (!resolved) {
    tabs.push({ id: "briefing", label: "Briefing" });
    for (const id of humans) tabs.push({ id, label: p.menus[id].actor_name, dot: true, ready: isReady(id) });
  } else {
    tabs.push({ id: "outcome", label: isFinal() ? "Final outcome" : "Outcome" });
    if (isFinal()) tabs.push({ id: "course", label: "Course of the game" });
    if (S.turn === done) tabs.push({ id: "debrief", label: "Compared with simulations" });
  }
  if (!tabs.find((t) => t.id === S.tab)) S.tab = tabs[0].id;
  $("tabs").innerHTML = tabs.map((t) =>
    `<button class="tab ${t.id === S.tab ? "active" : ""}" data-tab="${esc(t.id)}">${t.dot ? `<span class="dot ${t.ready ? "ready" : ""}"></span>` : ""}${esc(t.label)}</button>`).join("");
  $("tabs").querySelectorAll(".tab").forEach((b) => b.onclick = () => { S.tab = b.dataset.tab; render(); });

  const panel = $("panel");
  if (S.tab === "briefing") panel.innerHTML = renderBriefing();
  else if (S.tab === "outcome") panel.innerHTML = renderOutcome();
  else if (S.tab === "course") panel.innerHTML = renderCourse();
  else if (S.tab === "debrief") panel.innerHTML = renderDebrief();
  else panel.innerHTML = renderActor(S.tab);
  bindPanel();

  const bar = $("commandbar"), btn = $("resolve-btn");
  bar.classList.remove("hidden");
  if (!resolved) {
    updateReady();
    btn.textContent = "Resolve the " + unit();
    btn.onclick = resolveTurn;
  } else if (S.turn === done && !isFinal()) {
    $("ready-list").innerHTML = `<span class="ok">${esc(periodOf(S.turn))} resolved</span>`;
    btn.textContent = "Continue to " + periodOf(S.turn + 1); btn.disabled = false;
    btn.onclick = () => g.pending_turn ? showTurn(g.pending_turn) : prepareNext();
  } else if (S.turn < done) {
    $("ready-list").innerHTML = `<span>Looking back at ${esc(periodOf(S.turn))}</span>`;
    btn.textContent = "Back to the current turn"; btn.disabled = false;
    btn.onclick = () => refreshGame();
  } else {
    bar.classList.add("hidden");
  }
  renderMetrics();
}

function eventsHtml(events) {
  if (!events || !events.length) return '<p class="hint">No special events.</p>';
  const pending = S.textsPending && !events.some((e) => e.headline || e.text);
  const cards = events.map((e) => {
    const kind = e.emergent ? "New development" : "Event";
    const backText = e.emergent
      ? `<p>Not one of the scenario's prepared events: the Game Master introduced it from the state of the world.</p>${e.card ? `<p style="margin-top:8px">${esc(e.card)}</p>` : ""}`
      : `<p>${esc(e.card || e.description)}</p>`;
    if (!(e.headline || e.text)) {
      return `<div class="flip static ${e.emergent ? "emergent" : ""}"><div class="flip-inner"><div class="face"><div class="label">${kind} card</div><h4>${esc(e.title)}</h4>${backText}</div></div></div>`;
    }
    return `<div class="flip ${e.emergent ? "emergent" : ""}" title="Click to turn the card"><div class="flip-inner">
      <div class="face front"><div class="label">${e.emergent ? "New development" : "News"}</div><h4>${esc(e.headline || e.title)}</h4><p>${esc(e.text)}</p><span class="label turn-hint">↻ ${kind} card</span></div>
      <div class="face back"><div class="label">${kind} card</div><h4>${esc(e.title)}</h4>${backText}<span class="label turn-hint">↻ News</span></div>
    </div></div>`;
  }).join("");
  return (pending ? '<p class="hint" style="margin:-4px 0 10px">Writing the news for these events…</p>' : "") + `<div class="flips">${cards}</div>`;
}
function recapHtml() {
  const prev = S.prev;
  if (!prev || !prev.resolved) return "";
  const n = S.turn - 1;
  const moves = prev.moves || {};
  const mine = Object.keys(moves).filter((id) => moves[id].human).map((id) => moves[id].actions.map((a) =>
    `<div class="move"><div class="label who">${esc(actorName(id))}</div>${/^chosen action$/i.test(a.title) ? `<h4>${esc(moveTitle(a))}</h4><p>${esc(a.text)}</p>` : `<h4>${esc(a.title)}</h4>`}</div>`).join("")).join("");
  const moved = metricsAt(n).filter((d) => Math.abs(d.delta) >= 1 && !isFlag(d))
    .sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta)).slice(0, 4);
  const shifts = moved.length ? '<div class="card-grid" style="margin-top:10px">' + moved.map((d) =>
    `<div class="card"><div class="metric-top"><span class="metric-name">${esc(d.name)}</span><span class="metric-val">${fmt(d.value, d)}</span>${deltaHtml(d.delta)}</div></div>`).join("") + "</div>" : "";
  return `<div class="recap"><div class="actions-row" style="justify-content:space-between"><span class="label">Last ${esc(unit())} · ${esc(periodOf(n))}</span><button class="linkish" data-turn="${n}">Full outcome →</button></div>
    ${mine ? `<div class="moves">${mine}</div>` : ""}${shifts}${othersHtml(moves)}</div>`;
}
function renderBriefing() {
  const sh = parseSheet(S.payload.briefing_md);
  const first = S.turn === 1;
  const humans = humanIds();
  const next = humans.map((id) => `<button class="btn-ghost" data-goto="${esc(id)}">${esc(S.payload.menus[id].actor_name)}: your options →</button>`).join("");
  return `<div class="panel-head"><div><div class="label">Briefing · ${esc(periodOf(S.turn))}</div><h2>${first ? "The world as the game begins" : "Where things stand"}</h2></div>${printTools("briefing")}</div>
    ${recapHtml()}
    <div class="section-label label">${first ? "The situation" : "What has happened"}</div>${S.textsPending && S.payload.needs_translation ? '<p class="hint" style="margin:-4px 0 10px">Translating the briefing…</p>' : ""}<div class="prose">${md(sh.narrative)}</div>
    <div class="section-label label">Events this ${esc(unit())}${(S.payload.events || []).some((e) => e.headline) ? " · click a card to turn it" : ""}</div>${eventsHtml(S.payload.events)}
    <div class="actions-row" style="margin-top:26px">${next}</div>`;
}
function sel(id) { return S.sel[id] || (S.sel[id] = { opts: [], text: "" }); }
function isReady(id) { const x = sel(id); return x.opts.length > 0 || !!x.text.trim(); }
/* What is sent for an actor: an option number, or a free-text move that
   carries the full text of every option it combines. */
function spec(id) {
  const x = sel(id), text = x.text.trim(), menu = S.payload.menus[id];
  if (x.opts.length === 1 && !text) return String(x.opts[0]);
  if (!x.opts.length) return text;
  const chosen = x.opts.map((i) => menu.options.find((o) => o.index === i)).filter(Boolean);
  const nums = chosen.map((o) => o.index).join(" and ");
  let out = (chosen.length > 1 ? `A combined move: options ${nums} from this turn's menu, carried out together.` : `Option ${nums} from this turn's menu, with an addition.`) + "\n\n";
  out += chosen.map((o) => `- ${o.title}: ${o.text}`).join("\n");
  if (text) out += `\n\nThe player adds: ${text}`;
  return out;
}
function choiceLine(id) {
  const x = sel(id), text = x.text.trim();
  if (!x.opts.length) return text ? "Chosen: <b>your own move</b>" : "No choice yet.";
  const opts = x.opts.length === 1 ? `option ${x.opts[0]}` : `options ${x.opts.join(" + ")}, combined`;
  return `Chosen: <b>${esc(opts)}</b>${text ? " <b>with your note</b>" : ""}`;
}
function renderActor(id) {
  const m = S.payload.menus[id];
  const x = sel(id);
  const opts = m.options.map((o) => {
    const on = x.opts.includes(o.index);
    return `<div class="option ${on ? "selected" : ""}" data-opt="${o.index}" role="button" tabindex="0"><span class="num">${o.index}</span><span><h4>${esc(o.title)}</h4><p>${esc(o.text)}</p></span><button class="combine" data-add="${o.index}" title="Combine this option with others">${on && x.opts.length > 1 ? "✓ Combined" : "+ Combine"}</button></div>`;
  }).join("");
  const cap = S.game.actor_actions ? ` For comparison, each model-played actor takes at most ${(["", "one action", "two actions", "three actions", "four actions", "five actions"][S.game.actor_actions] || S.game.actor_actions + " actions")} per ${esc(unit())}.` : "";
  return `<div class="panel-head"><div><div class="label">Your move · ${esc(periodOf(S.turn))}</div><h2>${esc(m.actor_name)}</h2></div>${printTools("team", id)}</div>
    <p class="actor-intro">Choose an option, combine several with <b>+ Combine</b>, or write a move of your own below. The other actors decide at the same time.</p>
    <div class="options">${opts}</div>
    <div class="own-move ${x.text.trim() ? "selected" : ""}"><div class="label">Your own move, or a note to the chosen options</div>
      <p class="hint" style="margin:8px 0 0;max-width:72ch">Anything you write here is added to the options you have chosen, or stands as a move of your own if none is chosen. The Game Master judges how likely each move is to succeed in the world as it stands: the more you try at once, and the more ambitious it is, the more likely it is to stall or only partly work.${cap}</p>
      <textarea id="own-move" placeholder="Describe what ${esc(m.actor_name)} does this ${esc(unit())}, or how to carry out the chosen options…">${esc(x.text)}</textarea></div>
    <div class="choice-line" id="choice-line">${choiceLine(id)}</div>`;
}
function renderOutcome() {
  const sh = parseSheet(S.payload.outcome_md);
  const moved = metricsAt(S.turn).filter((d) => Math.abs(d.delta) >= 1 && !isFlag(d))
    .sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta)).slice(0, 6);
  const movedHtml = moved.length ? '<div class="card-grid">' + moved.map((d) =>
    `<div class="card"><div class="metric-top"><span class="metric-name">${esc(d.name)}</span><span class="metric-val">${fmt(d.value, d)}</span>${deltaHtml(d.delta)}</div></div>`).join("") + "</div>"
    : '<p class="hint">No measure moved noticeably.</p>';
  const final = isFinal();
  return `<div class="panel-head"><div><div class="label">${final ? "Final outcome" : "Outcome"} · ${esc(periodOf(S.turn))}</div><h2>${final ? "How it ended" : `What the ${esc(unit())} brought`}</h2></div>${printTools("outcome")}</div>
    ${movesHtml()}
    <div class="section-label label">What happened</div><div class="prose">${md(sh.narrative)}</div>
    <div class="section-label label">Biggest shifts</div>${movedHtml}
    <div class="section-label label">Events this ${esc(unit())}</div>${eventsHtml(S.payload.events)}`;
}
function moveTitle(a) {
  if (!/^chosen action$/i.test(a.title)) return a.title;
  if (/^A combined move/.test(a.text)) return "Combined move";
  if (/^Option \d+ from this turn's menu, with an addition/.test(a.text)) return "Chosen option, with your note";
  return "Your own move";
}
function actorName(id) {
  const a = (S.game.actors || []).find((x) => x.id === id);
  return a ? a.name : id;
}
function movesHtml() {
  const moves = S.payload.moves || {};
  const ids = Object.keys(moves);
  if (!ids.length) return "";
  const human = ids.filter((id) => moves[id].human);
  const others = ids.filter((id) => !moves[id].human);
  const mine = human.map((id) => moves[id].actions.map((a) =>
    `<div class="move"><div class="label who">${esc(actorName(id))}</div><h4>${esc(moveTitle(a))}</h4>${a.text ? `<p>${esc(a.text)}</p>` : ""}</div>`).join("")).join("");
  return (human.length ? `<div class="section-label label">${human.length === 1 ? "Your move" : "Your moves"}</div><div class="moves">${mine}</div>` : "") +
    othersHtml(moves);
}
function othersHtml(moves) {
  const others = Object.keys(moves || {}).filter((id) => !moves[id].human);
  if (!others.length || !revealed()) return "";
  const rest = others.map((id) =>
    `<div class="other"><div class="label who">${esc(actorName(id))}</div><ul>${moves[id].actions.map((a) =>
      `<li><b>${esc(a.title)}</b>${a.text ? ". " + esc(a.text.length > 260 ? a.text.slice(0, 260) + "…" : a.text) : ""}</li>`).join("")}</ul></div>`).join("");
  return `<details class="others"><summary>What the other actors did, behind the scenes</summary>${rest}</details>`;
}
function renderCourse() {
  const cards = S.history.metrics.map((m) => {
    const chart = !isFlag(m);
    return `<div class="card${chart ? " chartable" : ""}"${chart ? ` data-chart="course:${esc(m.id)}" tabindex="0" role="button" title="Larger chart, with values"` : ""}><div class="metric-top"><span class="metric-name">${esc(m.name)}</span><span class="metric-val">${fmt(m.values[m.values.length - 1], m)}</span></div>${chart ? chartSvg(courseSpec(m), 240, 110, false) : ""}<div class="metric-ref">${esc(m.reference)}</div></div>`;
  }).join("");
  return `<div class="panel-head"><div><div class="label">After ${S.game.completed_turns} turns</div><h2>The course of the game</h2></div>${printTools("course")}</div>
    <p class="actor-intro">Each measure from the start of the game to the end. One playthrough is one possible future, not a forecast.</p>
    <div class="card-grid" style="margin-top:20px">${cards}</div>
    <div class="section-label label">Events, turn by turn</div>${courseEventsHtml()}`;
}
function eventKindBadge(kind) {
  if (kind === "emergent") return '<span class="badge signal" title="Not one of the scenario\'s prepared events: the Game Master introduced it from the state of the world">New development</span>';
  if (kind === "injected") return '<span class="badge accent">Added by the facilitator</span>';
  return "";
}
function courseEventsHtml() {
  const evs = (S.history && S.history.events) || [];
  const done = S.game.completed_turns || 0;
  if (!done) return '<p class="hint">No turn has been played yet.</p>';
  const counts = { listed: 0, emergent: 0, injected: 0 };
  evs.forEach((e) => { counts[e.kind] = (counts[e.kind] || 0) + 1; });
  const summary = `<p class="hint" style="margin-top:-4px">${evs.length} event${evs.length === 1 ? "" : "s"} in ${done} ${done === 1 ? "turn" : "turns"}: ${counts.listed} from the scenario, ${counts.emergent} new development${counts.emergent === 1 ? "" : "s"}${counts.injected ? `, ${counts.injected} added by the facilitator` : ""}. Click an event for its card.</p>`;
  let html = "";
  for (let t = 1; t <= done; t++) {
    const rows = evs.filter((e) => e.turn === t).map((e) =>
      `<details class="ev-row"><summary><b>${esc(e.title)}</b> ${eventKindBadge(e.kind)}${e.headline ? `<div class="hint" style="font-size:13px;margin-top:2px">News: ${esc(e.headline)}</div>` : ""}</summary><p class="hint" style="margin:8px 0 4px;font-size:13.5px">${esc(e.card || "")}</p></details>`).join("");
    html += `<div class="card" style="margin-bottom:10px"><div class="actions-row" style="justify-content:space-between"><span class="label">Turn ${t} · ${esc(periodOf(t))}</span><button class="linkish" data-turn="${t}">Outcome →</button></div>${rows || '<p class="hint" style="margin:6px 0 0">No special events.</p>'}</div>`;
  }
  return summary + html;
}
function bindPanel() {
  document.querySelectorAll("[data-goto]").forEach((b) => b.onclick = () => { S.tab = b.dataset.goto; render(); });
  bindCharts();
  const setSel = $("debrief-set");
  if (setSel) setSel.onchange = () => loadDebrief(setSel.value);
  document.querySelectorAll(".flip:not(.static)").forEach((c) => c.onclick = () => c.classList.toggle("flipped"));
  document.querySelectorAll("[data-turn]").forEach((b) => b.onclick = () => showTurn(+b.dataset.turn));
  document.querySelectorAll("[data-print]").forEach((b) => b.onclick = () => printSheets(b.dataset.print, b.dataset.actor));
  document.querySelectorAll(".option").forEach((b) => b.onclick = () => {
    const x = sel(S.tab), i = +b.dataset.opt;
    x.opts = x.opts.length === 1 && x.opts[0] === i ? [] : [i];
    savePicks(); keepScroll(render);
  });
  document.querySelectorAll(".combine").forEach((b) => b.onclick = (ev) => {
    ev.stopPropagation();
    const x = sel(S.tab), i = +b.dataset.add;
    x.opts = x.opts.includes(i) ? x.opts.filter((k) => k !== i) : x.opts.concat([i]).sort((a, c) => a - c);
    savePicks(); keepScroll(render);
  });
  const ta = $("own-move");
  if (!ta) return;
  ta.oninput = () => {
    sel(S.tab).text = ta.value;
    savePicks();
    ta.parentElement.classList.toggle("selected", !!ta.value.trim());
    $("choice-line").innerHTML = choiceLine(S.tab);
    updateReady();
  };
}
function keepScroll(fn) { const y = window.scrollY; fn(); window.scrollTo({ top: y }); }
function savePicks() { sessionStorage.setItem(pickKey(), JSON.stringify(S.sel)); }
function updateReady() {
  const humans = humanIds();
  $("ready-list").innerHTML = humans.map((id) => `<span class="${isReady(id) ? "ok" : ""}">${esc(S.payload.menus[id].actor_name)}</span>`).join("");
  $("resolve-btn").disabled = !humans.every((id) => isReady(id));
  document.querySelectorAll(".tab").forEach((t) => {
    const dot = t.querySelector(".dot");
    if (dot) dot.classList.toggle("ready", isReady(t.dataset.tab));
  });
}
async function resolveTurn() {
  clearError();
  try {
    const picks = {};
    for (const id of humanIds()) picks[id] = spec(id);
    const { job } = await api("/api/resolve", { run: S.run, turn: S.turn, picks });
    await waitJob(job, "Resolving " + periodOf(S.turn), "The other actors are moving",
      `The model plays the other actors, works out what the ${unit()} brings and prepares the next briefing. This usually takes one to two minutes.`,
      resolveSteps());
    sessionStorage.removeItem(pickKey());
    await refreshGame();
  } catch (e) { showError(e.message); }
}

/* ---------- Printing ---------- */
function printTools(kind, actorId) {
  const humans = humanIds();
  const btn = (what, label, actor) => `<button class="btn-ghost" data-print="${what}"${actor ? ` data-actor="${esc(actor)}"` : ""}>⎙ ${label}</button>`;
  if (kind === "briefing") return `<div class="print-tools">${btn("briefing", "Print briefing")}${humans.length ? btn("all", "Print all handouts") : ""}</div>`;
  if (kind === "team") return `<div class="print-tools">${btn("team", "Print options", actorId)}${btn("all", "Print all handouts")}</div>`;
  if (kind === "outcome") return `<div class="print-tools">${btn("outcome", isFinal() ? "Print final outcome" : "Print outcome")}</div>`;
  if (kind === "course") return `<div class="print-tools">${btn("course", "Print course")}</div>`;
  return "";
}
function sheetHead(kicker, title) {
  return `<div class="kicker">${esc(S.game.scenario_name)} · ${esc(kicker)}</div><h1>${esc(title)}</h1>`;
}
function sheetFoot() {
  return `<div class="foot">Scenario Lab · ${esc(S.game.name || "")} · simulated futures, not forecasts</div>`;
}
function measuresTable(n, withDelta) {
  const rows = metricsAt(n).map((m) =>
    `<tr><td>${esc(m.name)}</td><td class="num">${fmt(m.value, m)}${isFlag(m) ? "" : ` / ${fmt(m.max, m)}`}</td>${withDelta ? `<td class="num">${!isFlag(m) && Math.abs(m.delta) >= 0.5 ? (m.delta > 0 ? "+" : "−") + Math.abs(m.delta).toFixed(0) : ""}</td>` : ""}</tr>`).join("");
  return `<table><thead><tr><th>Measure</th><th class="num">Level</th>${withDelta ? '<th class="num">Change</th>' : ""}</tr></thead><tbody>${rows}</tbody></table>`;
}
function eventsPrint(events) {
  if (!events || !events.length) return '<p class="muted">No special events.</p>';
  return events.map((e) => {
    const news = e.headline || e.text;
    return `<div class="item"><h3>${esc(news ? e.headline || e.title : e.title)}</h3>${news ? `<p>${esc(e.text)}</p>` : ""}<p class="muted">${e.emergent ? "New development" : "Event card"}: ${esc(e.title)}${e.card ? " – " + esc(e.card) : ""}</p></div>`;
  }).join("");
}
function briefingSheet() {
  const sh = parseSheet(S.payload.briefing_md);
  const first = S.turn === 1;
  const humans = humanIds().map((id) => S.payload.menus[id].actor_name);
  return `<div class="sheet">${sheetHead(`Briefing · turn ${S.turn} of ${S.game.max_turns} · ${periodOf(S.turn)}`, first ? "The world as the game begins" : "Where things stand")}
    <h2>${first ? "The situation" : "What has happened"}</h2>${md(sh.narrative)}
    <h2>Events this ${esc(unit())}</h2>${eventsPrint(S.payload.events)}
    <h2>${S.turn === 1 ? "The world in numbers" : `The world in numbers, after turn ${S.turn - 1}`}</h2>${measuresTable(S.turn - 1, S.turn > 1)}
    ${humans.length ? `<h2>Teams</h2><p>Played by people: ${esc(humans.join(", "))}. Every other actor is played by the model.</p>` : ""}
    ${sheetFoot()}</div>`;
}
function teamSheet(id) {
  const m = S.payload.menus[id];
  const cap = S.game.actor_actions ? ` Each model-played actor takes at most ${(["", "one action", "two actions", "three actions", "four actions", "five actions"][S.game.actor_actions] || S.game.actor_actions + " actions")} per ${esc(unit())}.` : "";
  return `<div class="sheet">${sheetHead(`Team sheet · turn ${S.turn} of ${S.game.max_turns} · ${periodOf(S.turn)}`, m.actor_name)}
    <p>Choose one option, combine several, or write a move of your own. The Game Master judges how likely each move is to succeed in the world as it stands: the more you try at once, and the more ambitious it is, the more likely it is to stall or only partly work.${cap}</p>
    <h2>Your options</h2>
    ${m.options.map((o) => `<div class="opt"><div class="n">${o.index}</div><div><h3 style="margin-top:0">${esc(o.title)}</h3><p>${esc(o.text)}</p></div></div>`).join("")}
    <h2>Our move</h2><p class="muted">Option number(s), and anything you add or change:</p>
    <div class="lines"><div></div><div></div><div></div><div></div></div>
    ${sheetFoot()}</div>`;
}
function outcomeSheet() {
  const sh = parseSheet(S.payload.outcome_md);
  const moves = S.payload.moves || {};
  const human = Object.keys(moves).filter((id) => moves[id].human);
  const others = Object.keys(moves).filter((id) => !moves[id].human);
  const final = isFinal();
  return `<div class="sheet">${sheetHead(`${final ? "Final outcome" : "Outcome"} · turn ${S.turn} of ${S.game.max_turns} · ${periodOf(S.turn)}`, final ? "How it ended" : `What the ${unit()} brought`)}
    ${human.length ? `<h2>The players' moves</h2>${human.map((id) => moves[id].actions.map((a) => `<div class="item"><h3>${esc(actorName(id))}: ${esc(moveTitle(a))}</h3>${a.text ? `<p>${esc(a.text)}</p>` : ""}</div>`).join("")).join("")}` : ""}
    <h2>What happened</h2>${md(sh.narrative)}
    <h2>The world in numbers, after turn ${S.turn}</h2>${measuresTable(S.turn, true)}
    <h2>Events this ${esc(unit())}</h2>${eventsPrint(S.payload.events)}
    ${others.length && revealed() ? `<h2>Behind the scenes</h2>${others.map((id) => `<div class="item"><h3>${esc(actorName(id))}</h3>${moves[id].actions.map((a) => `<p><b>${esc(a.title)}</b>${a.text ? ". " + esc(a.text) : ""}</p>`).join("")}</div>`).join("")}` : ""}
    ${sheetFoot()}</div>`;
}
function courseSheet() {
  const n = S.game.completed_turns || 0;
  const head = `<tr><th>Measure</th>${Array.from({ length: n + 1 }, (_, i) => `<th class="num">${i === 0 ? "Start" : "T" + i}</th>`).join("")}</tr>`;
  const rows = S.history.metrics.map((m) => `<tr><td>${esc(m.name)}</td>${m.values.map((v) => `<td class="num">${fmt(v, m)}</td>`).join("")}</tr>`).join("");
  return `<div class="sheet">${sheetHead(`After ${n} turns`, "The course of the game")}
    <p class="muted">Each measure from the start of the game to the end. One playthrough is one possible future, not a forecast.</p>
    <table><thead>${head}</thead><tbody>${rows}</tbody></table>
    <h2>Events, turn by turn</h2>${courseEventsPrint(n)}${sheetFoot()}</div>`;
}
function courseEventsPrint(n) {
  const evs = (S.history && S.history.events) || [];
  const kind = { emergent: " (new development)", injected: " (added by the facilitator)", listed: "" };
  let out = "";
  for (let t = 1; t <= n; t++) {
    const list = evs.filter((e) => e.turn === t);
    out += `<div class="item"><h3>Turn ${t} · ${esc(periodOf(t))}</h3>${list.length ? list.map((e) => `<p>${esc(e.title)}${kind[e.kind] || ""}</p>`).join("") : '<p class="muted">No special events.</p>'}</div>`;
  }
  return out;
}
function printSheets(what, actorId) {
  let html = "";
  if (what === "briefing") html = briefingSheet();
  else if (what === "team") html = teamSheet(actorId);
  else if (what === "all") html = briefingSheet() + humanIds().map(teamSheet).join("");
  else if (what === "outcome") html = outcomeSheet();
  else if (what === "course") html = courseSheet();
  $("print-area").innerHTML = html;
  window.print();
}

/* ---------- Debrief: this game against the simulated runs ---------- */
function renderDebrief() {
  const d = S.debrief;
  if (!d || d.run_dir !== S.run || d.turns !== (S.game.completed_turns || 0)) {
    if (!S.debriefLoading) loadDebrief(d && d.run_dir === S.run ? d.batch : "");
    return `<div class="panel-head"><div><div class="label">Debrief</div><h2>Compared with simulations</h2></div></div><p class="hint">Reading the simulated runs…</p>`;
  }
  const sets = d.sets || [];
  const setSel = `<label class="field" style="max-width:380px;margin:0"><span class="label">Compare with</span><select id="debrief-set"><option value="">${esc(d.matching.label)} (${d.matching.runs})</option>${sets.map((x) => `<option value="${esc(x.id)}" ${x.id === d.batch ? "selected" : ""}>${esc(x.label)} (${x.runs})</option>`).join("")}<option value="all" ${d.batch === "all" ? "selected" : ""}>All simulated runs, every variant and model (${d.total_runs})</option></select></label>`;
  const head = `<div class="panel-head"><div><div class="label">Debrief · after ${d.turns} ${d.turns === 1 ? "turn" : "turns"}</div><h2>Compared with simulations</h2></div>${sets.length ? setSel : ""}</div>`;
  if (!d.runs) return head + (d.total_runs
    ? `<p class="hint">No simulated run matches this choice. Pick another set above, or start a batch of this variant from the <a href="/admin" style="color:var(--accent)">workshop desk</a>.</p>`
    : `<p class="hint">This scenario has no simulated runs to compare with yet. Start a batch from the <a href="/admin" style="color:var(--accent)">workshop desk</a>.</p>`);
  const legend = `<div class="band-legend"><span><i style="background:var(--band-outer)"></i>8 of 10 simulated runs</span><span><i style="background:var(--band-inner)"></i>middle half</span><span><i style="height:0;border-top:1.5px dashed var(--signal)"></i>median</span><span><i style="height:3px;background:var(--accent)"></i>this game</span></div>`;
  const cards = d.metrics.map((m) => {
    const f = m.final;
    let where = "";
    if (f.percentile != null && f.n) {
      const p = f.percentile;
      where = p >= 90 ? "Higher than almost all simulated runs" : p <= 10 ? "Lower than almost all simulated runs" :
        p >= 70 ? `Higher than most simulated runs (${p}%)` : p <= 30 ? `Lower than most simulated runs (${100 - p}% end higher)` : "Within the usual range";
    } else where = "No simulated run reached this turn";
    const chart = !isFlag(m);
    return `<div class="card${chart ? " chartable" : ""}"${chart ? ` data-chart="debrief:${esc(m.id)}" tabindex="0" role="button" title="Larger chart, with values"` : ""}><div class="metric-top"><span class="metric-name">${esc(m.name)}</span><span class="metric-val">${fmt(f.value, m)}</span></div>${chart ? chartSvg(debriefSpec(m), 240, 118, false) : ""}<div class="metric-ref">${esc(where)}</div></div>`;
  }).join("");
  const term = d.terminations;
  const termLine = term.simulated || term.game ? `<p class="hint" style="margin-top:10px">Ended early (a termination condition such as a global catastrophe): ${term.simulated} of ${d.runs} simulated runs within ${d.turns} turns; this game ${term.game ? "<b style=\"color:var(--alert)\">did</b>" : "did not"}.</p>` : "";
  const evRows = d.events.slice(0, 30).map((e) =>
    `<tr><td>${esc(e.title)}</td><td class="num"><span class="sharebar"><i style="width:${Math.round((e.share || 0) * 100)}%"></i></span> ${e.share == null ? "–" : Math.round(e.share * 100) + "%"}</td><td>${e.in_game ? '<span class="badge accent">Happened</span>' : '<span class="hint">–</span>'}</td></tr>`).join("");
  return head + `<p class="actor-intro">Where this game went, against ${d.runs} simulated run${d.runs === 1 ? "" : "s"} of the same scenario in which the model played every actor. A game outside the usual range is worth discussing: which moves took it there?</p>
    <div class="section-label label">Measures, turn by turn</div>${legend}<div class="card-grid">${cards}</div>${termLine}
    <div class="section-label label">Events in this game, turn by turn</div>${timelineHtml(d)}
    <details class="others" style="margin-top:18px"><summary>Every event, by how often it happened in the simulated runs</summary><div class="other">
    <table class="plain"><thead><tr><th>Event</th><th class="num">Share of simulated runs</th><th>This game</th></tr></thead><tbody>${evRows}</tbody></table></div></details>
    <div class="section-label label">What if?</div><p class="hint">Replay the game from any turn, with the same events and options, and choose differently: <button class="linkish" id="debrief-replay">Facilitator tools → Replay</button></p>`;
}
function timelineHtml(d) {
  const items = d.timeline || [];
  if (!items.length) return '<p class="hint">No events happened in this game.</p>';
  const pct = (x) => Math.round(x * 100) + "%";
  const turns = [...new Set(items.map((e) => e.turn))];
  return turns.map((t) => {
    const rows = items.filter((e) => e.turn === t).map((e) => {
      let tag = "", note = "";
      if (e.kind === "emergent") { tag = '<span class="badge signal">New development</span>'; note = "Introduced by the Game Master from the state of the world, so unique to this game."; }
      else if (e.kind === "injected") { tag = '<span class="badge accent">Added by the facilitator</span>'; }
      if (e.kind !== "emergent" && e.share != null) {
        note = `In ${pct(e.share)} of the simulated runs within ${d.turns} ${d.turns === 1 ? "turn" : "turns"}` +
          (e.share_same_turn != null ? `, in ${pct(e.share_same_turn)} in this very turn` : "") + ".";
      } else if (e.kind === "injected" && e.share == null) note = "Written for this game, so not in the simulated runs.";
      const rare = e.kind !== "emergent" && e.share != null && e.share < 0.2;
      return `<div class="list-line" style="align-items:flex-start"><span style="flex:1"><b>${esc(e.title)}</b> ${tag}${rare ? ' <span class="badge alert" title="Happened in fewer than 1 in 5 simulated runs">Rare</span>' : ""}<div class="hint" style="font-size:13px;margin-top:2px">${esc(note)}</div></span>${e.share != null ? `<span class="sharebar" title="Share of simulated runs" style="margin-top:6px"><i style="width:${Math.round(e.share * 100)}%"></i></span>` : ""}</div>`;
    }).join("");
    return `<div class="card" style="margin-bottom:10px"><div class="label" style="margin-bottom:4px">Turn ${t} · ${esc(periodOf(t))}</div>${rows}</div>`;
  }).join("");
}
async function loadDebrief(batch) {
  S.debriefLoading = true;
  try {
    S.debrief = await api(`/api/debrief?run=${encodeURIComponent(S.run)}${batch ? "&batch=" + encodeURIComponent(batch) : ""}`);
  } catch (e) { showError(e.message); S.debrief = { run_dir: S.run, turns: S.game.completed_turns || 0, runs: 0, total_runs: 0, matching: { label: "", runs: 0 }, metrics: [], events: [], sets: [], terminations: {} }; }
  S.debriefLoading = false;
  if (S.tab === "debrief") { keepScroll(render); const b = $("debrief-replay"); if (b) b.onclick = () => openFac("replay"); }
}
/* ---------- Charts: one renderer for cards and the large view ---------- */
/* c: {min, max, unit, game: [values from the start], bands?: [{turn, n, p10..p90}], slots}.
   Always the measure's full scale, so charts compare at a glance and small
   differences are not blown up; gridlines at the quarters. */
function chartSvg(c, W, H, big) {
  const L = big ? 44 : 26, R = big ? 18 : 6, T = big ? 14 : 7, B = big ? 34 : 7;
  const pw = W - L - R, ph = H - T - B;
  const lo = c.min, hi = c.max === c.min ? c.min + 1 : c.max;
  const slots = Math.max(1, c.slots);
  const x = (t) => L + (t / slots) * pw;
  const y = (v) => T + ph - ((Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * ph;
  const f1 = (n) => n.toFixed(1);
  let g = "";
  for (const q of [0, 0.25, 0.5, 0.75, 1]) {
    const v = lo + q * (hi - lo), yy = f1(y(v));
    g += `<line x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}" style="stroke:var(--line)" stroke-width="1"${q > 0 && q < 1 ? ' stroke-dasharray="2 4"' : ""}/>`;
    if (big || q === 0 || q === 0.5 || q === 1) g += `<text x="${L - 6}" y="${f1(y(v) + (big ? 4 : 3))}" text-anchor="end" font-size="${big ? 12 : 9}">${esc(fmt(v, c))}</text>`;
  }
  const bands = (c.bands || []).filter((b) => b.n);
  if (bands.length > 1) {
    const area = (a, b) => bands.map((d) => `${f1(x(d.turn))},${f1(y(d[a]))}`).join(" ") + " " + bands.slice().reverse().map((d) => `${f1(x(d.turn))},${f1(y(d[b]))}`).join(" ");
    g += `<polygon points="${area("p90", "p10")}" style="fill:var(--band-outer)"/><polygon points="${area("p75", "p25")}" style="fill:var(--band-inner)"/>`;
    g += `<polyline points="${bands.map((d) => `${f1(x(d.turn))},${f1(y(d.p50))}`).join(" ")}" fill="none" style="stroke:var(--signal)" stroke-width="${big ? 1.5 : 1.2}" stroke-dasharray="3 3"/>`;
  }
  if (c.game.length > 1) g += `<polyline points="${c.game.map((v, i) => `${f1(x(i))},${f1(y(v))}`).join(" ")}" fill="none" style="stroke:var(--accent)" stroke-width="${big ? 2.4 : 1.8}"/>`;
  g += c.game.map((v, i) => `<circle cx="${f1(x(i))}" cy="${f1(y(v))}" r="${big ? 4 : 2.4}" style="fill:var(--accent)"/>`).join("");
  if (big) {
    for (let t = 0; t <= slots; t++) g += `<text x="${f1(x(t))}" y="${H - 12}" text-anchor="middle" font-size="12">${t === 0 ? "Start" : "T" + t}</text>`;
    g += `<line id="chart-guide" x1="0" x2="0" y1="${T}" y2="${T + ph}" style="stroke:var(--muted);display:none" stroke-dasharray="3 3"/>`;
    const colW = pw / slots;
    for (let t = 0; t < c.game.length; t++) g += `<rect data-t="${t}" x="${f1(x(t) - colW / 2)}" y="${T}" width="${f1(colW)}" height="${ph}" fill="transparent"/>`;
  }
  return `<svg class="chart${big ? " big" : ""}" viewBox="0 0 ${W} ${H}" width="100%" style="display:block;margin-top:8px;max-width:${W}px">${g}</svg>`;
}
function debriefSpec(m) { return { min: m.min, max: m.max, unit: m.unit, game: m.game, bands: m.bands, slots: m.game.length - 1 }; }
function courseSpec(m) { return { min: m.min, max: m.max, unit: m.unit, game: m.values, slots: Math.max(S.game.max_turns || 1, m.values.length - 1) }; }

/* Large view: click a chart card; hover a turn for its values. */
function openChart(kind, id) {
  let m, spec, sub, notes;
  if (kind === "debrief") {
    m = (S.debrief.metrics || []).find((x) => x.id === id); if (!m) return;
    spec = debriefSpec(m);
    sub = `Debrief · against ${S.debrief.runs} simulated run${S.debrief.runs === 1 ? "" : "s"}`;
    notes = `<div class="band-legend" style="margin-top:12px"><span><i style="background:var(--band-outer)"></i>8 of 10 simulated runs</span><span><i style="background:var(--band-inner)"></i>middle half</span><span><i style="height:0;border-top:1.5px dashed var(--signal)"></i>median</span><span><i style="height:3px;background:var(--accent)"></i>this game</span></div>`;
  } else {
    m = (S.history.metrics || []).find((x) => x.id === id); if (!m) return;
    spec = courseSpec(m);
    sub = "The course of the game";
    notes = m.reference ? `<p class="hint" style="margin-top:12px">${esc(m.reference)}</p>` : "";
  }
  $("chart-label").textContent = sub;
  $("chart-title").textContent = m.name;
  $("chart-wrap").innerHTML = chartSvg(spec, 940, 400, true) + '<div class="chart-tip hidden" id="chart-tip"></div>';
  $("chart-notes").innerHTML = notes + '<p class="hint" style="margin-top:6px">Hover over a turn for its values. Full scale of the measure: ' + esc(fmt(m.min, m)) + "–" + esc(fmt(m.max, m)) + (m.unit && !/^(percent|%)$/i.test(m.unit) ? " " + esc(m.unit) : "") + ".</p>";
  $("chart-modal").classList.remove("hidden");
  const wrap = $("chart-wrap"), tip = $("chart-tip"), guide = wrap.querySelector("#chart-guide");
  wrap.querySelectorAll("rect[data-t]").forEach((r) => r.onmouseenter = () => {
    const t = +r.dataset.t;
    const cx = +r.getAttribute("x") + +r.getAttribute("width") / 2;
    guide.setAttribute("x1", cx); guide.setAttribute("x2", cx); guide.style.display = "";
    tip.innerHTML = chartTip(kind, m, spec, t);
    tip.classList.remove("hidden");
    const box = r.getBoundingClientRect(), outer = wrap.getBoundingClientRect();
    const mid = box.left - outer.left + box.width / 2;
    if (mid > outer.width / 2) { tip.style.left = ""; tip.style.right = (outer.width - mid + 14) + "px"; }
    else { tip.style.right = ""; tip.style.left = (mid + 14) + "px"; }
  });
  wrap.querySelector("svg").onmouseleave = () => { tip.classList.add("hidden"); guide.style.display = "none"; };
}
function chartTip(kind, m, spec, t) {
  const when = t === 0 ? "At the start" : `Turn ${t} · ${esc(periodOf(t))}`;
  const v = spec.game[t];
  const row = (k, val) => `<div><span class="k">${k}</span> <span class="v">${val}</span></div>`;
  let html = `<b>${when}</b>`;
  const prev = t > 0 ? spec.game[t - 1] : null;
  const delta = prev != null && Math.abs(v - prev) >= 0.5 ? ` (${v > prev ? "▲" : "▼"}${Math.abs(v - prev).toFixed(0)})` : "";
  html += row(kind === "debrief" ? "This game:" : "Level:", esc(fmt(v, m)) + delta);
  if (kind === "debrief") {
    const b = (spec.bands || []).find((x) => x.turn === t);
    if (t === 0) html += `<div class="k" style="margin-top:4px">Every run starts here.</div>`;
    else if (b && b.n) {
      html += row("Median of runs:", esc(fmt(b.p50, m)));
      html += row("Middle half:", `${esc(fmt(b.p25, m))}–${esc(fmt(b.p75, m))}`);
      html += row("8 of 10 runs:", `${esc(fmt(b.p10, m))}–${esc(fmt(b.p90, m))}`);
      html += `<div class="k" style="margin-top:4px">${b.n} simulated run${b.n === 1 ? "" : "s"} reached this turn</div>`;
    } else html += `<div class="k" style="margin-top:4px">No simulated run reached this turn.</div>`;
  }
  return html;
}
function closeChart() { $("chart-modal").classList.add("hidden"); }
function bindCharts() {
  document.querySelectorAll("[data-chart]").forEach((el) => {
    const [kind, id] = el.dataset.chart.split(":");
    el.onclick = () => openChart(kind, id);
    el.onkeydown = (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); openChart(kind, id); } };
  });
}

/* ---------- Facilitator tools ---------- */
const F = { section: "event", data: null, pick: null, mode: "listed", query: "" };
$("fac-btn").onclick = () => openFac();
$("chart-close").onclick = closeChart;
$("chart-modal").onclick = (ev) => { if (ev.target.id === "chart-modal") closeChart(); };
document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && !$("chart-modal").classList.contains("hidden")) closeChart(); });
$("fac-close").onclick = () => $("fac").classList.add("hidden");
async function openFac(section) {
  if (section) F.section = section;
  F.pick = null; F.query = "";
  $("fac").classList.remove("hidden");
  $("fac-body").innerHTML = '<p class="hint">Loading…</p>';
  try { F.data = await api("/api/game-events?run=" + encodeURIComponent(S.run)); }
  catch (e) { $("fac-body").innerHTML = `<div class="banner">${esc(e.message)}</div>`; return; }
  renderFac();
}
function renderFac() {
  const d = F.data, g = S.game;
  const pending = d.pending_turn, done = d.completed_turns;
  $("fac-title").textContent = g.scenario_name + (pending ? ` · turn ${pending} of ${g.max_turns}` : "");
  const segs = [["event", "Add an event"], ["options", "Rewrite options"], ["undo", "Undo a turn"], ["replay", "Replay from a turn"]];
  let html = `<div class="seg" style="margin-top:16px">${segs.map(([k, l]) => `<button data-sec="${k}" class="${F.section === k ? "on" : ""}">${l}</button>`).join("")}</div>`;
  if (F.section === "event") html += facEventHtml(d);
  else if (F.section === "options") html += facOptionsHtml(d);
  else if (F.section === "undo") html += facUndoHtml(d);
  else html += facReplayHtml(d);
  html += `<p class="hint" style="margin-top:22px">More tools – scenario inspector, dry runs, game archive and batches – are on the <a href="/admin" style="color:var(--accent)">workshop desk</a>.</p>`;
  $("fac-body").innerHTML = html;
  bindFac();
}
function facTurnChoices(d) {
  const out = [];
  const first = d.pending_turn || (d.completed_turns + 1);
  for (let t = first; t <= d.max_turns; t++) out.push(t);
  return out;
}
function facEventHtml(d) {
  const turns = facTurnChoices(d);
  if (!turns.length) return `<div class="fac-section"><p class="hint">The game is over: there is no turn left to add an event to.</p></div>`;
  const q = F.query.toLowerCase();
  const list = d.events.filter((e) => !q || (e.title + " " + e.card).toLowerCase().includes(q)).map((e) =>
    `<div class="pick ${F.pick === e.id ? "selected" : ""}" data-ev="${esc(e.id)}"><span class="radio"></span><span><b>${esc(e.title)}</b> ${e.happened ? '<span class="badge">Has happened</span>' : ""}${e.can_repeat ? "" : ' <span class="badge">Once only</span>'}<p>${esc(e.card.length > 240 ? e.card.slice(0, 240) + "…" : e.card)}</p></span></div>`).join("");
  const current = (d.current || []).map((e) => `<div class="list-line"><span style="flex:1"><b>${esc(e.title)}</b></span>${e.injected ? `<span class="badge accent">Added by you</span><button class="btn-ghost btn-small" data-takeback="${esc(e.id)}" data-turn="${d.pending_turn}">Take back</button>` : '<span class="badge">Rolled</span>'}</div>`).join("");
  const queued = Object.entries(d.queue || {}).flatMap(([t, evs]) => evs.map((e) => `<div class="list-line"><span class="badge">Turn ${t}</span><span style="flex:1"><b>${esc(e.title)}</b></span><button class="btn-ghost btn-small" data-takeback="${esc(e.id)}" data-turn="${t}">Take back</button></div>`)).join("");
  const whenOpts = turns.map((t) => `<option value="${t}">${t === d.pending_turn ? `This turn (${t}) – the teams have not decided yet` : `Turn ${t}${t === (d.pending_turn || 0) + 1 ? " – the next one" : ""}`}</option>`).join("");
  return `<div class="fac-section"><h3>Add an event</h3><p class="hint" style="margin:0">The event reaches the teams' briefing and the Game Master like any other event of the turn. Players see it as ordinary news.</p>
    <div class="row"><label class="field"><span class="label">When</span><select id="fac-when">${whenOpts}</select></label></div>
    <div class="seg" style="margin-top:14px"><button data-mode="listed" class="${F.mode === "listed" ? "on" : ""}">From the scenario</button><button data-mode="new" class="${F.mode === "new" ? "on" : ""}">Write a new one</button></div>
    ${F.mode === "listed" ? `<label class="field"><input id="fac-q" placeholder="Search events…" value="${esc(F.query)}"></label><div class="pick-list" id="fac-list">${list || '<p class="hint">No event matches.</p>'}</div>`
      : `<label class="field"><span class="label">Headline</span><input id="fac-title-in" placeholder="e.g. A frontier model is found copying itself to outside servers"></label>
         <label class="field"><span class="label">What happens</span><textarea id="fac-desc" placeholder="Describe the event as the Game Master should apply it: what happened, who knows, what it puts at stake."></textarea></label>`}
    <label class="toggle" id="fac-rewrite-wrap"><input type="checkbox" id="fac-rewrite" checked><span class="box"></span><span><b>Rewrite the teams' options so they can respond</b><span class="hint">Only for this turn. Takes about a minute; choices already made on the teams' tabs are cleared.</span></span></label>
    <div class="actions-row" style="margin-top:16px"><button class="btn-primary" id="fac-add">Add the event</button></div>
    ${current ? `<div class="fac-section"><h3>Events this turn</h3>${current}</div>` : ""}
    ${queued ? `<div class="fac-section"><h3>Waiting for a later turn</h3>${queued}</div>` : ""}</div>`;
}
function facOptionsHtml(d) {
  if (!d.pending_turn) return `<div class="fac-section"><p class="hint">No turn is waiting for the teams' choices.</p></div>`;
  const teams = (S.game.human_actors || []);
  return `<div class="fac-section"><h3>Rewrite the options of turn ${d.pending_turn}</h3><p class="hint" style="margin:0">A fresh draw of options with the same events and settings, for example when options are too similar or miss an obvious move. Choices already made for the rewritten teams are cleared.</p>
    <div class="row"><label class="field"><span class="label">For</span><select id="fac-team"><option value="">Every team</option>${teams.map((id) => `<option value="${esc(id)}">${esc(actorName(id))}</option>`).join("")}</select></label></div>
    <div class="actions-row" style="margin-top:16px"><button class="btn-primary" id="fac-rewrite-go">Rewrite options</button></div></div>`;
}
function facUndoHtml(d) {
  if (!d.completed_turns) return `<div class="fac-section"><p class="hint">No turn has been resolved yet.</p></div>`;
  const n = d.completed_turns;
  return `<div class="fac-section"><h3>Undo turn ${n} (${esc(periodOf(n))})</h3><p class="hint" style="margin:0">The turn goes back to waiting for the teams' choices, with the same events and options${d.pending_turn ? `; the prepared briefing for turn ${d.pending_turn} is removed` : ""}. Use it when a move was entered wrongly. The removed files are kept in the game's <code>undone/</code> folder; the cost of the calls stays.</p>
    <div class="actions-row" style="margin-top:16px"><button class="btn-ghost btn-danger" id="fac-undo-go">Undo turn ${n}</button></div></div>`;
}
function facReplayHtml(d) {
  const last = d.pending_turn || d.completed_turns;
  if (!last) return `<div class="fac-section"><p class="hint">Nothing to replay yet.</p></div>`;
  const opts = []; for (let t = 1; t <= last; t++) opts.push(`<option value="${t}" ${t === Math.max(1, d.completed_turns) ? "selected" : ""}>Turn ${t} · ${esc(periodOf(t))}</option>`);
  return `<div class="fac-section"><h3>Replay from a turn</h3><p class="hint" style="margin:0">Starts a copy of this game at the chosen turn, with the same events and options, so the room can choose differently and compare where it leads. This game stays as it is.</p>
    <div class="row"><label class="field"><span class="label">From</span><select id="fac-from">${opts.join("")}</select></label><label class="field"><span class="label">Name (optional)</span><input id="fac-label" placeholder="e.g. What if China signs"></label></div>
    <div class="actions-row" style="margin-top:16px"><button class="btn-primary" id="fac-replay-go">Start the replay</button></div></div>`;
}
function bindFac() {
  document.querySelectorAll("#fac [data-sec]").forEach((b) => b.onclick = () => { F.section = b.dataset.sec; renderFac(); });
  document.querySelectorAll("#fac [data-mode]").forEach((b) => b.onclick = () => { F.mode = b.dataset.mode; renderFac(); });
  document.querySelectorAll("#fac [data-ev]").forEach((b) => b.onclick = () => { F.pick = b.dataset.ev; document.querySelectorAll("#fac [data-ev]").forEach((x) => x.classList.toggle("selected", x === b)); });
  const q = $("fac-q");
  if (q) q.oninput = () => { F.query = q.value; const pos = q.selectionStart; renderFac(); const n = $("fac-q"); n.focus(); n.setSelectionRange(pos, pos); };
  const when = $("fac-when");
  const syncRewrite = () => { const w = $("fac-rewrite-wrap"); if (w && when) w.classList.toggle("hidden", +when.value !== F.data.pending_turn); };
  if (when) { when.onchange = syncRewrite; syncRewrite(); }
  const add = $("fac-add");
  if (add) add.onclick = facAdd;
  document.querySelectorAll("#fac [data-takeback]").forEach((b) => b.onclick = () => facTakeBack(b.dataset.takeback, +b.dataset.turn));
  const rw = $("fac-rewrite-go");
  if (rw) rw.onclick = facRewrite;
  const un = $("fac-undo-go");
  if (un) un.onclick = facUndo;
  const rp = $("fac-replay-go");
  if (rp) rp.onclick = facReplay;
}
function clearPicks(turn, actors) {
  const key = "picks:" + S.run + ":" + turn;
  if (!actors) { sessionStorage.removeItem(key); return; }
  try { const saved = JSON.parse(sessionStorage.getItem(key) || "{}"); for (const a of actors) delete saved[a]; sessionStorage.setItem(key, JSON.stringify(saved)); } catch (e) { sessionStorage.removeItem(key); }
}
async function facJob(path, body, title, text, after) {
  $("fac").classList.add("hidden");
  clearError();
  try {
    const { job } = await api(path, body);
    const res = await waitJob(job, "Facilitator", title, text, null);
    if (after) after(res);
    await refreshGame();
  } catch (e) { showError(e.message); }
}
async function facAdd() {
  const turn = +$("fac-when").value;
  const rewrite = turn === F.data.pending_turn && $("fac-rewrite").checked;
  const body = { run: S.run, turn, rewrite_options: rewrite };
  if (F.mode === "listed") {
    if (!F.pick) { alert("Choose an event first."); return; }
    body.event_id = F.pick;
  } else {
    body.title = ($("fac-title-in").value || "").trim(); body.description = ($("fac-desc").value || "").trim();
    if (!body.title || !body.description) { alert("Write a headline and what happens."); return; }
  }
  const now = turn === F.data.pending_turn;
  await facJob("/api/inject", body, now ? "Adding the event" : "Queueing the event",
    now ? (rewrite ? "The model writes the news and new options for every team. About a minute." : "The model writes the news for the briefing.") : `It joins turn ${turn}'s events when they are rolled.`,
    () => { if (rewrite) clearPicks(turn); });
}
async function facTakeBack(id, turn) {
  const now = turn === F.data.pending_turn;
  const rewrite = now && confirm("Rewrite the teams' options without this event? (Cancel keeps the current options.)");
  await facJob("/api/inject/remove", { run: S.run, turn, event_id: id, rewrite_options: rewrite }, "Taking the event back", "Updating the briefing.",
    () => { if (rewrite) clearPicks(turn); });
}
async function facRewrite() {
  const team = $("fac-team").value;
  const turn = F.data.pending_turn;
  await facJob("/api/rewrite-options", { run: S.run, turn, actors: team ? [team] : null }, "Rewriting options",
    team ? `New options for ${actorName(team)}.` : "New options for every team. About a minute.", () => clearPicks(turn, team ? [team] : null));
}
async function facUndo() {
  const n = F.data.completed_turns;
  if (!confirm(`Undo turn ${n}? The teams choose again for ${periodOf(n)}.`)) return;
  $("fac").classList.add("hidden");
  try {
    await api("/api/undo", { run: S.run });
    clearPicks(n + 1);
    S.debrief = null;
    await refreshGame();
  } catch (e) { showError(e.message); }
}
async function facReplay() {
  const turn = +$("fac-from").value;
  const label = ($("fac-label").value || "").trim();
  $("fac").classList.add("hidden");
  try {
    const res = await api("/api/branch", { run: S.run, turn, label: label || null });
    if (revealed()) localStorage.setItem("reveal:" + res.run_dir, "1");
    await openGame(res.run_dir);
  } catch (e) { showError(e.message); }
}

/* ---------- Metrics ---------- */
function isFlag(m) { return m.unit === "flag" && m.min === 0 && m.max === 1; }
function fmt(v, m) {
  if (isFlag(m)) return v >= 1 ? "YES" : "No";
  if (/^(percent|%)$/i.test(m.unit || "")) return Math.round(v) + "%";
  return String(Math.round(v * 10) / 10);
}
function deltaHtml(d) {
  if (Math.abs(d) < 0.5) return '<span class="metric-delta">–</span>';
  return `<span class="metric-delta ${d > 0 ? "up" : "down"}">${d > 0 ? "▲" : "▼"}${Math.abs(d).toFixed(0)}</span>`;
}
/* Index into each metric's values: 0 is the start, n is after turn n. */
function idx(n) { return Math.max(0, Math.min(n, S.history.metrics[0].values.length - 1)); }
function metricsAt(n) {
  const i = idx(n);
  return S.history.metrics.map((m) => ({ ...m, value: m.values[i], delta: i > 0 ? m.values[i] - m.values[i - 1] : 0 }));
}
function renderMetrics() {
  const n = S.payload.resolved ? S.turn : S.turn - 1;
  const i = idx(n);
  $("situation-when").textContent = i === 0 ? "At the start" : "After turn " + i;
  $("metrics").innerHTML = metricsAt(n).map((m) => {
    const flag = isFlag(m);
    const pct = Math.max(0, Math.min(100, ((m.value - m.min) / ((m.max - m.min) || 1)) * 100));
    return `<div class="metric ${flag && m.value >= 1 ? "flag-on" : ""}" title="${esc(m.reference)}">
      <div class="metric-top"><span class="metric-name">${esc(m.name)}</span><span class="metric-val">${fmt(m.value, m)}</span>${flag ? "" : deltaHtml(m.delta)}</div>
      ${flag ? "" : `<div class="metric-bar"><i style="width:${pct}%"></i></div>`}</div>`;
  }).join("");
}

""" + THEME_JS + r"""
$("home").onclick = () => loadSetup();
(function boot() {
  const m = location.hash.match(/run=([^&]+)/);
  const t = location.hash.match(/tab=([^&]+)/);
  if (m) openGame(decodeURIComponent(m[1]), t ? decodeURIComponent(t[1]) : null); else loadSetup();
})();
</script>
</body>
</html>
"""
