"""Workshop desk: the page served at /admin by the facilitator server.

For workshop leaders, scenario authors and administrators: inspect a
scenario (actors, measures, events, variants, validation, models, cost),
dry-run a live game with stand-in players, browse and tidy the archive of
games, and start or follow batches of simulated runs. Games themselves are
played in the player view at /. Same styling and constraints as that page:
one self-contained string, no build step, no external assets.
"""

from .player_page import BASE_CSS, THEME_BUTTON, THEME_HEAD, THEME_JS

ADMIN_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Scenario Lab · Workshop desk</title>
""" + THEME_HEAD + r"""
<style>
""" + BASE_CSS + r"""
.desk { display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 24px; align-items: start; }
@media (max-width: 900px) { .desk { grid-template-columns: 1fr; } }
.scen-list { display: grid; gap: 6px; position: sticky; top: 74px; }
.scen-item { text-align: left; color: var(--text); background: var(--panel); border: 1px solid var(--line); padding: 10px 12px; }
.scen-item:hover { border-color: var(--line-strong); }
.scen-item.selected { border-color: var(--accent); background: linear-gradient(90deg, var(--accent-dim), transparent 70%), var(--panel); }
.scen-item small { display: block; color: var(--faint); font: 11px/1.3 var(--mono); letter-spacing: .06em; text-transform: uppercase; margin-top: 3px; }
.navtabs { display: flex; gap: 2px; }
.navtabs a { color: var(--muted); text-decoration: none; padding: 8px 14px; font: 600 12px/1 var(--mono); letter-spacing: .1em; text-transform: uppercase; border-bottom: 2px solid transparent; }
.navtabs a.on { color: var(--text); border-bottom-color: var(--accent); }
.navtabs a:hover { color: var(--text); }
.kv { display: flex; flex-wrap: wrap; gap: 28px; margin: 14px 0 6px; }
.kv b { display: block; font: 600 15px/1.3 var(--sans); margin-top: 5px; }
.ev-card { background: var(--panel-2); border: 1px solid var(--line); border-top: 3px solid var(--accent); padding: 12px 14px; }
.ev-card h4 { margin: 0 0 6px; font: 600 15px/1.3 var(--sans); }
.ev-card p { margin: 0; color: var(--muted); font-size: 13.5px; }
.ev-card .meta { margin-top: 8px; display: flex; gap: 6px; flex-wrap: wrap; }
.ev-card .meta .badge { white-space: normal; overflow-wrap: anywhere; line-height: 1.35; }
.ev-card code { font: 11.5px var(--mono); color: var(--faint); }
.ok-line { color: var(--signal); }
.err-line { color: var(--alert); }
.game-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 12px; align-items: center; background: var(--panel); border: 1px solid var(--line); padding: 12px 14px; }
.game-row.archived { opacity: .55; border-style: dashed; }
.game-row .top { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
.game-row .mono { font: 12.5px var(--mono); color: var(--muted); }
.game-row .tools { display: flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end; }
.game-row a.btn-ghost { text-decoration: none; display: inline-block; }
.label-edit { background: transparent; border: 1px solid transparent; color: var(--text); font: 600 14.5px var(--sans); padding: 3px 6px; min-width: 220px; }
.label-edit:hover { border-color: var(--line); }
.label-edit:focus { outline: none; border-color: var(--accent); background: var(--bg); }
pre.tail { font: 12px/1.5 var(--mono); color: var(--muted); background: var(--bg); border: 1px solid var(--line); padding: 8px 10px; margin: 8px 0 0; white-space: pre-wrap; max-height: 140px; overflow-y: auto; }
.prose-small { font-size: 14px; color: var(--body-2); max-width: 80ch; }
.prose-small h3 { font: 600 12px/1.2 var(--mono); letter-spacing: .12em; text-transform: uppercase; color: var(--accent); margin: 18px 0 6px; }
.prose-small p { margin: 0 0 10px; }
</style>
</head>
<body>
<div class="topbar">
  <a class="wordmark" href="/" style="text-decoration:none;color:inherit" title="Player view"><div class="mark"></div><span>SCENARIO LAB</span></a>
  <div class="game-title">Workshop desk</div>
  <div class="spacer"></div>
  <nav class="navtabs" id="nav">
    <a href="#scenarios" data-view="scenarios">Scenarios</a>
    <a href="#games" data-view="games">Games</a>
    <a href="#batches" data-view="batches">Batches</a>
    <a href="#keys" data-view="keys">Model access</a>
  </nav>
  """ + THEME_BUTTON + r"""
  <a class="btn-ghost btn-small" href="/" style="text-decoration:none">Player view →</a>
</div>

<main>
  <div id="error" class="banner hidden"></div>
  <div class="desk">
    <aside><div class="label" style="margin-bottom:10px">Scenarios</div><div class="scen-list" id="scen-list"></div></aside>
    <section id="view"><p class="hint">Choose a scenario.</p></section>
  </div>
</main>

<div class="overlay hidden" id="overlay">
  <div class="overlay-box">
    <div class="label" id="overlay-label">In progress</div>
    <h2 id="overlay-title">Working</h2>
    <p class="hint" id="overlay-text"></p>
    <div class="scan"></div>
    <div class="label">Now</div>
    <div class="now" id="overlay-now">Starting…</div>
    <div class="actions-row" style="justify-content:space-between;margin-top:18px"><span class="label">Log</span><span class="timer" id="timer">0:00</span></div>
    <div class="joblog" id="joblog"></div>
  </div>
</div>

<footer>Scenario Lab · workshop desk · localhost only</footer>

<script>
const $ = (id) => document.getElementById(id);
const D = { scenarios: [], scenario: null, info: null, view: "scenarios", showArchived: false, dry: { humans: new Set(), target: null }, poll: null };

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function inline(t) {
  return esc(t).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>").replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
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
async function api(path, body) {
  const opts = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  const r = await fetch(path, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok || data.error) throw new Error(data.error || ("Request failed: " + r.status));
  return data;
}
function showError(msg) { const e = $("error"); e.textContent = msg; e.classList.remove("hidden"); window.scrollTo(0, 0); }
function clearError() { $("error").classList.add("hidden"); }
function usd(v) { return v == null ? "–" : (v < 0.01 && v > 0 ? "<$0.01" : "$" + v.toFixed(2)); }
function secs(s) { s = Math.round(s); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }
function playerLink(run, tab) { return "/#run=" + encodeURIComponent(run) + (tab ? "&tab=" + tab : ""); }

async function waitJob(jobId, label, title, text) {
  $("overlay-label").textContent = label; $("overlay-title").textContent = title; $("overlay-text").textContent = text;
  $("overlay-now").textContent = "Starting…"; $("joblog").innerHTML = ""; $("timer").textContent = "0:00";
  $("overlay").classList.remove("hidden");
  const t0 = Date.now();
  const tick = setInterval(() => { $("timer").textContent = secs((Date.now() - t0) / 1000); }, 500);
  try {
    for (;;) {
      await new Promise((r) => setTimeout(r, 1500));
      const job = await api("/api/job?id=" + encodeURIComponent(jobId));
      const lines = job.log.map((l) => l.replace(/\s*\(waiting for the model\)/, "").replace(/\.\.\.$/, "…"));
      $("joblog").innerHTML = lines.slice(-60).map((l) => "› " + esc(l)).join("<br>");
      $("joblog").scrollTop = 1e6;
      const last = [...job.log].reverse().find((l) => /^(Dry run|Resolving turn|Generating menus|Preparing turn|Rolling events|  … )/.test(l));
      if (last) $("overlay-now").textContent = last.trim().replace(/\s*\(waiting for the model\)/, "").replace(/\.\.\.$/, "…");
      if (job.status === "done") return job.result;
      if (job.status === "error") throw new Error(job.error);
    }
  } finally { clearInterval(tick); $("overlay").classList.add("hidden"); }
}

/* ---------- Navigation ---------- */
async function boot() {
  try { D.scenarios = (await api("/api/admin/scenarios")).scenarios; } catch (e) { showError(e.message); return; }
  const m = location.hash.match(/^#(\w+)(?:\/(.+))?$/);
  if (m) { D.view = m[1]; if (m[2]) D.scenario = decodeURIComponent(m[2]); }
  if (!D.scenario && D.scenarios.length) D.scenario = (D.scenarios.find((s) => s.live) || D.scenarios[0]).id;
  renderList(); go();
}
function renderList() {
  $("scen-list").innerHTML = D.scenarios.map((s) =>
    `<button class="scen-item ${s.id === D.scenario ? "selected" : ""}" data-id="${esc(s.id)}">${esc(s.name)}<small>${s.live ? "Live-ready" : "Simulation only"}</small></button>`).join("") || '<p class="hint">No scenarios found.</p>';
  document.querySelectorAll(".scen-item").forEach((b) => b.onclick = () => { D.scenario = b.dataset.id; D.info = null; renderList(); go(); });
  document.querySelectorAll("#nav a").forEach((a) => {
    a.classList.toggle("on", a.dataset.view === D.view);
    a.onclick = (ev) => { ev.preventDefault(); D.view = a.dataset.view; renderList(); go(); };
  });
}
function go() {
  clearError();
  if (D.poll) { clearInterval(D.poll); D.poll = null; }
  if (D.view === "keys") { history.replaceState(null, "", "#keys"); return showKeys(); }
  if (!D.scenario) return;
  history.replaceState(null, "", "#" + D.view + "/" + encodeURIComponent(D.scenario));
  if (D.view === "games") return showGames();
  if (D.view === "batches") return showBatches();
  if (D.view === "keys") return showKeys();
  return showScenario();
}

/* ---------- Model access (API keys) ---------- */
async function showKeys(note) {
  let data;
  try { data = await api("/api/keys"); } catch (e) { showError(e.message); return; }
  const src = { environment: "From the environment", saved: "Remembered on this computer", session: "This session only" };
  const rows = data.keys.map((k) => `<div class="card"><div class="top" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><b style="font-size:15.5px">${esc(k.name)}</b>
      ${k.set ? `<span class="badge signal">Key set</span><code style="color:var(--muted);font-size:12px">${esc(k.masked)}</code>` : '<span class="badge">No key</span>'}${k.set ? `<span class="hint" style="font-size:12.5px">${esc(src[k.source] || "")}</span>` : ""}</div>
      <p class="hint" style="margin:6px 0 0;font-size:12.5px">Used by scenarios whose models start with <code>${esc(k.prefix)}</code>. Environment variable: <code>${esc(k.env)}</code>.</p>
      ${data.local ? `<div class="row" style="margin-top:4px"><label class="field"><span class="label">${k.set ? "Replace the key" : "Add a key"}</span><input type="password" autocomplete="off" spellcheck="false" id="key-${k.provider}" placeholder="Paste the key"></label></div>
      <label class="toggle" style="margin-top:10px"><input type="checkbox" id="rem-${k.provider}" ${k.remembered ? "checked" : ""}><span class="box"></span><span><b>Remember on this computer</b><span class="hint">Saved to a file in your user folder that only you can read, and used again next time the server starts. Off: the key is forgotten when the server stops.</span></span></label>
      <div class="actions-row" style="margin-top:12px"><button class="btn-ghost btn-small" data-save="${k.provider}">Save</button>${k.set ? `<button class="btn-ghost btn-small" data-test="${k.provider}">Test the key</button><button class="btn-ghost btn-small btn-danger" data-remove="${k.provider}">Remove</button>` : ""}<span class="hint" id="out-${k.provider}"></span></div>` : ""}</div>`).join("");
  $("view").innerHTML = `<div class="panel-head" style="margin-bottom:6px"><div><div class="label">Model access</div><h2 style="font:600 28px/1.2 var(--serif);margin:8px 0 0">API keys</h2></div></div>
    <p class="prose-small">Scenario Lab calls the models with your own API keys, so the games and batches you run are billed to your account. A key entered here is used from the next model call on, including batches started from this page. It is never written into games, logs or cost files, and this page only ever shows it masked.</p>
    ${data.local ? "" : '<div class="banner">This server listens on the network, not only on this computer, so keys cannot be managed here. Restart it with the default <code>--host 127.0.0.1</code>.</div>'}
    <p class="hint">Remembered keys are kept in <code>${esc(data.file)}</code>. A key set in the environment before the server started (a shell variable or a <code>.env</code> file) is used as it is; removing it here only clears it until the next start.</p>
    <p class="hint">Spending: on OpenRouter you can set a credit limit on each key in your account settings – the simplest cap on what a workshop can cost. "Test the key" shows what the key has used and its limit.</p>
    ${note ? `<div class="warn">${esc(note)}</div>` : ""}
    <div style="display:grid;gap:10px;margin-top:14px">${rows}</div>`;
  document.querySelectorAll("[data-save]").forEach((b) => b.onclick = async () => {
    const pr = b.dataset.save, input = $("key-" + pr), out = $("out-" + pr);
    const cur = data.keys.find((k) => k.provider === pr);
    const key = input.value.trim(), remember = $("rem-" + pr).checked;
    if (!key) { out.textContent = cur.set ? "Paste the key (again) to replace it or change whether it is remembered." : "Paste a key first."; return; }
    try {
      await api("/api/keys", { provider: pr, key, remember });
      input.value = "";
      showKeys(`${cur.name} key saved${remember ? " and remembered on this computer" : " for this session"}.`);
    } catch (e) { out.textContent = e.message; }
  });
  document.querySelectorAll("[data-test]").forEach((b) => b.onclick = async () => {
    const pr = b.dataset.test, out = $("out-" + pr);
    out.textContent = "Testing…";
    try { const r = await api("/api/keys/test", { provider: pr }); out.innerHTML = `<span class="${r.ok ? "ok-line" : "err-line"}">${esc(r.detail)}</span>`; }
    catch (e) { out.textContent = e.message; }
  });
  document.querySelectorAll("[data-remove]").forEach((b) => b.onclick = async () => {
    const pr = b.dataset.remove, cur = data.keys.find((k) => k.provider === pr);
    if (!confirm(`Remove the ${cur.name} key? Games and batches using ${cur.name} models stop working until a key is added again.`)) return;
    try { await api("/api/keys/remove", { provider: pr }); showKeys(`${cur.name} key removed.`); } catch (e) { $("out-" + pr).textContent = e.message; }
  });
}

/* ---------- Scenario inspector ---------- */
async function loadInfo() {
  if (D.info && D.info.path === D.scenario) return D.info;
  $("view").innerHTML = '<p class="hint">Reading the scenario…</p>';
  D.info = await api("/api/admin/scenario?path=" + encodeURIComponent(D.scenario));
  D.info.path = D.scenario;
  return D.info;
}
function liveTargets(info) {
  const t = [];
  if (info.has_workshop) t.push({ path: info.path, label: "Base scenario" });
  for (const v of info.live_variants) if (v.workshop) t.push({ path: v.path, label: v.name });
  return t;
}
async function showScenario() {
  let info;
  try { info = await loadInfo(); } catch (e) { showError(e.message); $("view").innerHTML = ""; return; }
  const v = info.validation;
  const valid = v.errors.length ? `<div class="err-line">${v.errors.length} error${v.errors.length === 1 ? "" : "s"}:</div><ul>${v.errors.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : '<div class="ok-line">✓ Validates without errors.</div>';
  const warns = v.warnings.length ? `<details class="others" style="margin-top:8px"><summary>${v.warnings.length} warning${v.warnings.length === 1 ? "" : "s"}</summary><div class="other"><ul>${v.warnings.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div></details>` : "";
  const mw = info.model_warnings.length ? `<div class="warn"><b>Model settings:</b> ${info.model_warnings.map(esc).join("<br>")}</div>` : "";
  const actors = info.actors.map((a) => `<div class="card"><b>${esc(a.name)}</b> <code style="color:var(--faint);font-size:11px">${esc(a.id)}</code><p class="hint" style="margin:6px 0 0">${esc(a.short_description || a.description || "")}</p></div>`).join("");
  const metrics = info.metrics.map((m) => `<tr><td><b>${esc(m.name || m.id)}</b><div class="hint" style="font-size:12.5px">${esc((m.description || "").slice(0, 220))}</div></td><td class="num">${m.start_value}</td><td class="num">${m.min}–${m.max}${m.unit ? " " + esc(m.unit) : ""}</td><td class="hint" style="font-size:12.5px">${(m.reference_points || []).map((r) => `<div><b style="color:var(--text)">${r.value}</b> ${esc(r.label)}</div>`).join("")}</td></tr>`).join("");
  const events = info.events.map((e) => `<div class="ev-card"><h4>${esc(e.title || e.id)}</h4><p>${esc(e.card || e.description)}</p><div class="meta"><span class="badge">${esc(String(e.probability))}</span>${e.condition && !/^\s*no conditions?\.?\s*$/i.test(e.condition) ? `<span class="badge accent" title="Condition">if ${esc(e.condition)}</span>` : ""}${e.can_repeat ? '<span class="badge">Can repeat</span>' : '<span class="badge">Once only</span>'}<code>${esc(e.id)}</code></div></div>`).join("");
  const variants = (list, kind) => list.length ? list.map((x) => `<div class="list-line"><span style="flex:1"><b>${esc(x.name)}</b> <code style="color:var(--faint);font-size:11px">${esc(x.file)}</code>${x.note ? `<div class="hint" style="font-size:12.5px">${esc(x.note)}</div>` : ""}</span>${x.workshop ? '<span class="badge accent">Playable live</span>' : ""}</div>`).join("") : `<p class="hint">No ${kind}.</p>`;
  const llm = info.llm;
  const models = ["events", "actors", "rules", "metrics", "summary", "referee"].map((k) => `<tr><td>${k}</td><td><code>${esc(llm[k])}</code></td></tr>`).join("");
  const rc = info.run_counts;
  const ws = info.workshop || {};
  const rq = info.research_question_md ? `<details class="others" style="margin-top:26px"><summary>Research question</summary><div class="other prose-small">${md(info.research_question_md)}</div></details>` : "";
  const targets = liveTargets(info);
  $("view").innerHTML = `
    <div class="panel-head" style="margin-bottom:0"><div><div class="label">Scenario</div><h2 style="font:600 30px/1.2 var(--serif);margin:8px 0 0">${esc(info.name)}</h2></div></div>
    <p class="prose-small" style="margin-top:10px">${esc(info.description || "")}</p>
    <div class="kv"><div><span class="label">Starts</span><b>${esc(info.time.start_date)}</b></div><div><span class="label">Each turn</span><b>${esc(String(info.time.time_scale).replace(/ per turn$/, ""))}</b></div><div><span class="label">Turns</span><b>${info.time.max_turns}</b></div><div><span class="label">Actors</span><b>${info.actors.length}</b></div><div><span class="label">Events</span><b>${info.events.length}</b></div><div><span class="label">Runs</span><b>${rc.live} live · ${rc.dry_runs} dry · ${rc.simulated} simulated</b></div></div>
    <div class="section-label label">Health</div>${valid}${warns}${mw}
    <div class="actions-row" style="margin-top:12px"><button class="btn-ghost btn-small" id="est-btn">Estimate the cost of one run</button><span class="hint" id="est-out"></span></div>
    ${targets.length ? dryRunHtml(targets) : `<div class="section-label label">Dry run</div><p class="hint">Not playable live: add a <code>workshop:</code> block to scenario.yaml or a variant under <code>live/</code>.</p>`}
    ${rq}
    <div class="section-label label">Actors</div><div class="card-grid">${actors}</div>
    <div class="section-label label">Measures</div><table class="plain"><thead><tr><th>Measure</th><th class="num">Start</th><th class="num">Range</th><th>Reference points</th></tr></thead><tbody>${metrics}</tbody></table>
    <div class="section-label label">Events (${info.events.length})</div><p class="hint" style="margin-top:-4px">These are the events a facilitator can add to a live game from the player view's Facilitator tools.</p><div class="card-grid">${events}</div>
    <div class="section-label label">Live versions</div>${variants(info.live_variants, "live variants")}
    <div class="section-label label">Counterfactual variants</div>${variants(info.counterfactuals, "counterfactual variants")}
    <div class="section-label label">Settings</div>
    <div class="card-grid">
      <div class="card"><span class="label">Workshop</span><p class="hint" style="margin:6px 0 0"><b style="color:var(--text)">Audience:</b> ${esc(ws.audience || "–")}<br><b style="color:var(--text)">Tone:</b> ${esc(ws.tone || "–")}<br><b style="color:var(--text)">Actions per model-played actor:</b> ${esc(ws.actor_actions || "not capped")}</p></div>
      <div class="card"><span class="label">Engine</span><p class="hint" style="margin:6px 0 0">Emergent events: ${info.emergent_events.enabled ? "on" : "off"}<br>Negotiations: ${info.negotiations.enabled ? "on" : "off"}<br>Rule changes frozen until turn: ${esc(info.rule_evolution.freeze_until_turn || "–")}<br>Constitution: ${info.constitution.present ? info.constitution.constraints + " constraints" : "none"}</p></div>
      <div class="card"><span class="label">Models</span><table class="plain" style="margin-top:6px">${models}</table></div>
    </div>`;
  $("est-btn").onclick = async () => {
    $("est-out").textContent = "Estimating…";
    try { const e = await api("/api/estimate?target=" + encodeURIComponent(info.path)); $("est-out").textContent = `About ${usd(e.per_run_usd)} per simulated run of ${e.turns} turns (${usd(e.per_turn_usd)} per turn).${e.warning ? " " + e.warning : ""}`; }
    catch (e) { $("est-out").textContent = e.message; }
  };
  if (targets.length) bindDryRun(targets);
}

/* ---------- Dry run ---------- */
function dryRunHtml(targets) {
  if (!D.dry.target || !targets.some((t) => t.path === D.dry.target)) { D.dry.target = targets[targets.length - 1].path; D.dry.humans = new Set(); }
  return `<div class="section-label label">Dry run</div>
    <p class="prose-small" style="margin-top:-4px">Plays a whole live game before the workshop: stand-in players pick a random option for the teams you tick, the model plays the rest. You get the real time per turn and the real cost, and a full game – briefings, options, outcomes, printouts – to read through. It is marked as a dry run in the archive.</p>
    <div class="variant-row" id="dry-targets" style="margin-top:12px">${targets.map((t) => `<button class="chip-btn ${t.path === D.dry.target ? "selected" : ""}" data-path="${esc(t.path)}">${esc(t.label)}</button>`).join("")}</div>
    <div class="grid" id="dry-actors" style="margin-top:12px"></div>
    <div class="row" style="margin-top:6px"><label class="field" style="max-width:160px"><span class="label">Options per team</span><input type="number" id="dry-opts" min="1" max="12" value="6"></label>
      <label class="field" style="max-width:220px"><span class="label">How options are written</span><select id="dry-strategy"><option value="direct">Fast: one call per team</option><option value="sample-distill">Faithful: drafts first</option></select></label>
      <label class="field" style="max-width:160px"><span class="label">Turns (blank = all)</span><input type="number" id="dry-turns" min="1"></label>
      <label class="field" style="max-width:220px"><span class="label">Language</span><input id="dry-lang" placeholder="Scenario default"></label></div>
    <div class="actions-row" style="margin-top:14px"><button class="btn-primary" id="dry-go" disabled>Start the dry run</button><span class="hint" id="dry-hint"></span></div>
    <div id="dry-result"></div>`;
}
async function bindDryRun(targets) {
  document.querySelectorAll("#dry-targets .chip-btn").forEach((b) => b.onclick = () => { D.dry.target = b.dataset.path; D.dry.humans = new Set(); showScenario(); });
  let tinfo;
  try { tinfo = await api("/api/target?path=" + encodeURIComponent(D.dry.target)); } catch (e) { $("dry-hint").textContent = e.message; return; }
  const draw = () => {
    $("dry-actors").innerHTML = tinfo.actors.map((a) => { const on = D.dry.humans.has(a.id);
      return `<button class="tile actor ${on ? "selected" : ""}" data-id="${esc(a.id)}"><span class="check">${on ? "✓" : ""}</span><h3>${esc(a.name)}</h3><span class="label role" style="color:${on ? "var(--accent)" : "var(--faint)"}">${on ? "Stand-in player" : "Played by the model"}</span></button>`; }).join("");
    document.querySelectorAll("#dry-actors .tile").forEach((b) => b.onclick = () => { const id = b.dataset.id; D.dry.humans.has(id) ? D.dry.humans.delete(id) : D.dry.humans.add(id); draw(); });
    const n = D.dry.humans.size;
    $("dry-go").disabled = !n;
    $("dry-hint").textContent = n ? `${n} team${n === 1 ? "" : "s"} with stand-in players, as in the workshop. ${tinfo.max_turns} turns of about one to two minutes each.` : "Tick the actors your teams will play.";
  };
  draw();
  $("dry-go").onclick = async () => {
    clearError();
    const turns = parseInt($("dry-turns").value, 10);
    const lang = $("dry-lang").value.trim();
    let est = null;
    try { est = await api("/api/estimate?target=" + encodeURIComponent(D.dry.target) + (turns ? "&turns=" + turns : "")); } catch (e) { /* optional */ }
    const msg = `Start a dry run of ${turns || tinfo.max_turns} turns?` + (est ? `\n\nA simulated run costs about ${usd(est.per_run_usd)}; the options for each team add to that.` : "");
    if (!confirm(msg)) return;
    try {
      const { job } = await api("/api/dry-run", { target: D.dry.target, human_actors: [...D.dry.humans], max_options: Math.max(1, parseInt($("dry-opts").value, 10) || 6), strategy: $("dry-strategy").value, turns: turns || null, overrides: lang ? ["output_language=" + lang] : null });
      const res = await waitJob(job, "Dry run", "Playing the game with stand-ins", "Every turn: options for the teams, a random pick each, then the model resolves the turn. This takes a few minutes; the page can stay open.");
      const rows = res.timings.map((t) => `<tr><td>Turn ${t.turn}</td><td>${esc(t.step)}</td><td class="num">${secs(t.seconds)}</td></tr>`).join("");
      $("dry-result").innerHTML = `<div class="card" style="margin-top:16px"><span class="label">Dry run finished</span><div class="kv"><div><span class="label">Turns</span><b>${res.turns}</b></div><div><span class="label">Model time</span><b>${secs(res.total_seconds)}</b></div><div><span class="label">Cost</span><b>${usd(res.cost_usd)}</b></div></div>
        <table class="plain">${rows}</table><p class="hint">Model time only: add the time the teams need to read, deliberate and present. The workshop guide budgets about 25 minutes per turn.</p>
        <div class="actions-row"><a class="btn-ghost btn-small" style="text-decoration:none" href="${playerLink(res.run_dir)}">Open the game →</a><a class="btn-ghost btn-small" style="text-decoration:none" href="${playerLink(res.run_dir, "debrief")}">Compare with simulations →</a></div></div>`;
      D.info = null;
    } catch (e) { showError(e.message); }
  };
}

/* ---------- Games (archive) ---------- */
async function showGames() {
  $("view").innerHTML = '<p class="hint">Reading the games…</p>';
  let data;
  try { data = await api("/api/archive?scenario=" + encodeURIComponent(D.scenario)); } catch (e) { showError(e.message); $("view").innerHTML = ""; return; }
  const name = (D.scenarios.find((s) => s.id === D.scenario) || {}).name || "";
  const games = data.games.filter((g) => D.showArchived || !g.archived);
  const hidden = data.games.filter((g) => g.archived).length;
  const rows = games.map((g) => {
    const played = `${g.completed_turns || 0}${g.max_turns ? " of " + g.max_turns : ""} turns`;
    const badges = [g.dry_run ? '<span class="badge">Dry run</span>' : "", g.branched_from ? `<span class="badge signal" title="Replay of ${esc(g.branched_from.run)}">Replay from turn ${g.branched_from.turn}</span>` : "",
      g.finished ? (g.ended_early ? '<span class="badge alert">Ended early</span>' : '<span class="badge">Finished</span>') : '<span class="badge accent">In progress</span>', g.archived ? '<span class="badge">Archived</span>' : ""].join("");
    return `<div class="game-row ${g.archived ? "archived" : ""}"><div><div class="top"><input class="label-edit" data-run="${esc(g.run_dir)}" value="${esc(g.label)}" placeholder="Add a name…">${badges}</div>
      <div class="mono" style="margin-top:4px">${esc(g.name)} · started ${esc(g.started)} · ${played} · ${usd(g.cost_usd)}</div></div>
      <div class="tools"><a class="btn-ghost btn-small" href="${playerLink(g.run_dir)}">${g.finished ? "Review" : "Continue"}</a>${g.completed_turns ? `<a class="btn-ghost btn-small" href="${playerLink(g.run_dir, "debrief")}">Debrief</a>` : ""}<button class="btn-ghost btn-small" data-archive="${esc(g.run_dir)}" data-on="${g.archived ? "0" : "1"}">${g.archived ? "Restore" : "Archive"}</button></div></div>`;
  }).join("");
  $("view").innerHTML = `<div class="panel-head" style="margin-bottom:6px"><div><div class="label">Games · ${esc(name)}</div><h2 style="font:600 28px/1.2 var(--serif);margin:8px 0 0">Live games, dry runs and replays</h2></div></div>
    <p class="prose-small">Name a game to find it again, archive test games to keep the player view's list short. Archiving only hides a game; its files stay in <code>runs/</code>.</p>
    <label class="toggle" style="margin:10px 0 16px"><input type="checkbox" id="show-arch" ${D.showArchived ? "checked" : ""}><span class="box"></span><span><b>Show archived games</b><span class="hint">${hidden} archived</span></span></label>
    <div style="display:grid;gap:8px">${rows || '<p class="hint">No games yet.</p>'}</div>`;
  $("show-arch").onchange = () => { D.showArchived = $("show-arch").checked; showGames(); };
  document.querySelectorAll(".label-edit").forEach((inp) => {
    const save = async () => { if (inp.dataset.saved === inp.value) return; try { await api("/api/run-meta", { run: inp.dataset.run, label: inp.value }); inp.dataset.saved = inp.value; } catch (e) { showError(e.message); } };
    inp.dataset.saved = inp.value;
    inp.onblur = save; inp.onkeydown = (ev) => { if (ev.key === "Enter") inp.blur(); };
  });
  document.querySelectorAll("[data-archive]").forEach((b) => b.onclick = async () => {
    try { await api("/api/run-meta", { run: b.dataset.archive, archived: b.dataset.on === "1" }); showGames(); } catch (e) { showError(e.message); }
  });
}

/* ---------- Batches ---------- */
async function showBatches(keepForm) {
  let data, info;
  try { [data, info] = await Promise.all([api("/api/archive?scenario=" + encodeURIComponent(D.scenario)), loadInfo()]); }
  catch (e) { showError(e.message); return; }
  const targets = [{ path: info.path, label: "Base scenario" }].concat(info.counterfactuals.map((v) => ({ path: v.path, label: v.name + " (" + v.file + ")" })));
  const rows = data.batches.map((b) => {
    const job = b.job;
    const status = job ? (job.running ? '<span class="badge accent">Running</span>' : (job.stopped ? '<span class="badge">Stopped</span>' : (job.exit_code === 0 ? '<span class="badge signal">Done</span>' : `<span class="badge alert">Exit ${job.exit_code}</span>`))) : "";
    const target = job ? job.repeat : null;
    return `<div class="game-row"><div><div class="top"><b>${esc(b.id)}</b>${status}</div>
      <div class="mono" style="margin-top:4px">${b.completed} of ${target || b.runs} runs completed${b.runs > b.completed ? ` · ${b.runs - b.completed} unfinished` : ""} · ${usd(b.cost_usd)}${b.started ? " · from " + esc(b.started) : ""}</div>
      ${job && (job.running || job.exit_code) ? `<pre class="tail">${esc(job.tail.join("\n"))}</pre>` : ""}</div>
      <div class="tools">${job && job.running ? `<button class="btn-ghost btn-small btn-danger" data-stop="${esc(job.id)}">Stop</button>` : ""}</div></div>`;
  }).join("");
  const running = data.batches.some((b) => b.job && b.job.running);
  const form = $("batch-form-wrap");
  const formHtml = `<div id="batch-form-wrap"><div class="section-label label">New batch</div>
    <p class="prose-small" style="margin-top:-4px">Runs the scenario many times with the model playing every actor, for comparing how outcomes spread and for the debrief view of live games. Above ${"$"}1 in estimated cost you are asked to confirm.</p>
    <div class="row"><label class="field"><span class="label">Version</span><select id="b-target">${targets.map((t) => `<option value="${esc(t.path)}">${esc(t.label)}</option>`).join("")}</select></label>
      <label class="field" style="max-width:130px"><span class="label">Runs</span><input type="number" id="b-repeat" min="1" max="500" value="10"></label>
      <label class="field" style="max-width:130px"><span class="label">Turns</span><input type="number" id="b-turns" min="1" placeholder="${info.time.max_turns}"></label>
      <label class="field" style="max-width:130px"><span class="label">At a time</span><input type="number" id="b-conc" min="1" max="16" value="4"></label>
      <label class="field"><span class="label">Folder name</span><input id="b-name" placeholder="batch-${new Date().toISOString().slice(0, 10)}"></label></div>
    <div class="actions-row" style="margin-top:14px"><button class="btn-primary" id="b-go">Start the batch</button><span class="hint" id="b-hint"></span></div></div>`;
  $("view").innerHTML = `<div class="panel-head" style="margin-bottom:6px"><div><div class="label">Batches · ${esc(info.name)}</div><h2 style="font:600 28px/1.2 var(--serif);margin:8px 0 0">Simulated runs</h2></div></div>
    <div style="display:grid;gap:8px;margin-top:12px">${rows || '<p class="hint">No simulated runs yet.</p>'}</div>` + formHtml;
  if (keepForm && form) $("batch-form-wrap").replaceWith(form);
  document.querySelectorAll("[data-stop]").forEach((b) => b.onclick = async () => {
    if (!confirm("Stop this batch? Finished runs stay; unfinished ones can be resumed later with batch-resume.")) return;
    try { await api("/api/batch/stop", { id: b.dataset.stop }); showBatches(); } catch (e) { showError(e.message); }
  });
  $("b-go").onclick = startBatch;
  if (running && !D.poll) D.poll = setInterval(() => { if (D.view === "batches") showBatches(true); }, 5000);
  if (!running && D.poll) { clearInterval(D.poll); D.poll = null; }
}
async function startBatch() {
  clearError();
  const body = { target: $("b-target").value, repeat: parseInt($("b-repeat").value, 10) || 0, turns: parseInt($("b-turns").value, 10) || null,
    concurrency: parseInt($("b-conc").value, 10) || 4, name: $("b-name").value.trim() || $("b-name").placeholder };
  $("b-hint").textContent = "Estimating the cost…";
  try {
    let res = await api("/api/batch/start", body);
    if (res.needs_confirm) {
      if (!confirm(`This batch is estimated at about ${usd(res.estimate_usd)} (${usd(res.per_run_usd)} per run × ${body.repeat}). Start it?`)) { $("b-hint").textContent = "Not started."; return; }
      res = await api("/api/batch/start", { ...body, confirm: true });
    }
    $("b-hint").textContent = `Started ${res.subdir} (estimated ${usd(res.estimate_usd)}).`;
    showBatches();
  } catch (e) { $("b-hint").textContent = ""; showError(e.message); }
}

""" + THEME_JS + r"""
boot();
</script>
</body>
</html>
"""
