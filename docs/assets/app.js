/* Curriculum Verification Atlas
   All indicators are computed in the browser from data/atlas.json (built by analysis/build_atlas.py). */
(() => {
  "use strict";
  const CFG = window.ATLAS_CONFIG || {};
  const MIN_N = 5;
  const $ = (id) => document.getElementById(id);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const pct = (x) => (x == null || Number.isNaN(x) ? "–" : `${(100 * x).toFixed(1)} %`);
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage unavailable */ } },
  };
  const tip = $("tip");
  const showTip = (e, html) => {
    tip.innerHTML = html; tip.style.display = "block";
    tip.style.left = `${Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8)}px`; tip.style.top = `${e.clientY + 14}px`;
  };
  const hideTip = () => { tip.style.display = "none"; };

  /* ---------- state ---------- */
  const DEFAULT = { family: "phase", phase: "3", lex: 0, unit: "prog", count: "main", degree: "", itype: "", state: "", comp: "", subject: "", digital: "", quality: "", by: "phase" };
  let S = { ...DEFAULT };
  let D, GEO, M, H, N;

  function readHash() {
    const p = new URLSearchParams(location.hash.slice(1));
    for (const k of Object.keys(DEFAULT)) if (p.has(k)) S[k] = k === "lex" ? +p.get(k) : p.get(k);
  }
  function writeHash() {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(S)) if (v !== DEFAULT[k]) p.set(k, v);
    history.replaceState(null, "", `#${p}`);
  }

  /* ---------- computation ---------- */
  const phaseBits = (ph) => (ph === "345" ? 0b11100 : 1 << (+ph - 1));
  function hbPass(h, s) {
    if (s.degree && H.degree[h] !== s.degree) return false;
    if (s.itype && H.itype[h] !== s.itype) return false;
    if (s.state !== "" && H.state[h] !== +s.state) return false;
    if (s.quality === "green" && H.rating[h] !== "green") return false;
    if (s.quality === "recent" && !(H.year[h] >= 2022)) return false;
    return true;
  }
  function modPass(i, s) {
    if (s.comp !== "" && M.c[i] !== +s.comp) return false;
    if (s.subject !== "" && M.s[i] !== +s.subject) return false;
    if (s.digital !== "" && M.d[i] !== +s.digital) return false;
    return true;
  }
  function flagOf(i, s) {
    if (s.family === "lex") return (M.lex[i] >> s.lex) & 1;
    const mask = s.count === "any" ? M.anyp[i] : s.count === "l2" ? M.l2[i] : M.main[i];
    return (mask & phaseBits(s.phase)) ? 1 : 0;
  }
  function compute(s) {
    const hbIn = new Uint8Array(H.degree.length), hbHit = new Uint8Array(H.degree.length);
    let mods = 0, modHit = 0, sent = 0, sentHit = 0;
    for (let i = 0; i < N; i++) {
      const h = M.h[i];
      if (!hbPass(h, s) || !modPass(i, s)) continue;
      const f = flagOf(i, s);
      hbIn[h] = 1; if (f) hbHit[h] = 1;
      mods++; modHit += f;
      sent += M.n[i];
      if (s.family === "phase") sentHit += s.phase === "345" ? M.k3[i] + M.k4[i] + M.k5[i] : M[`k${s.phase}`][i];
    }
    let progs = 0, progHit = 0, covered = 0;
    for (let h = 0; h < hbIn.length; h++) if (hbIn[h]) { progs++; progHit += hbHit[h]; covered += H.programmes[h]; }
    const r = { progs, mods, sent, covered };
    if (s.unit === "prog") Object.assign(r, { value: progs ? progHit / progs : null, n: progs, hits: progHit });
    if (s.unit === "mod") Object.assign(r, { value: mods ? modHit / mods : null, n: mods, hits: modHit });
    if (s.unit === "out") Object.assign(r, { value: sent ? sentHit / sent : null, n: sent, hits: sentHit });
    return r;
  }

  /* ---------- wording ---------- */
  const unitNoun = { prog: "handbooks", mod: "modules", out: "learning outcomes" };
  function measureText(s) {
    if (s.family === "lex") return `that explicitly names “${D.lexicon[s.lex].toLowerCase()}”`;
    const ph = s.phase === "345" ? "phases 3–5 (cross-check, judge, decide)" : `phase ${s.phase} (${D.phases[+s.phase - 1].toLowerCase()})`;
    if (s.unit === "out" || s.count === "main") return `whose main activity is in ${ph}`;
    if (s.count === "l2") return `whose main activity is in ${ph} at level 2 or 3`;
    return `that requires ${ph} as main or further activity`;
  }
  function filterText(s) {
    const parts = [];
    if (s.degree) parts.push(s.degree);
    if (s.itype) parts.push(s.itype === "university" ? "universities" : "universities of applied sciences");
    if (s.state !== "") parts.push(D.states[+s.state]);
    if (s.comp !== "") parts.push(["compulsory modules", "elective modules", "modules with unclear status"][+s.comp]);
    if (s.subject !== "") parts.push(D.subjects[+s.subject]);
    if (s.digital !== "") parts.push(s.digital === "1" ? "digital modules" : "non-digital modules");
    if (s.quality === "green") parts.push("fully verified handbooks");
    if (s.quality === "recent") parts.push("handbook versions from 2022");
    return parts.length ? parts.join(" · ") : "all analysed programmes";
  }
  function chipList(s) {
    const c = [];
    if (s.degree) c.push(["degree", s.degree]);
    if (s.itype) c.push(["itype", s.itype === "university" ? "Universities" : "Universities of applied sciences"]);
    if (s.state !== "") c.push(["state", D.states[+s.state]]);
    if (s.comp !== "") c.push(["comp", ["Compulsory modules", "Elective modules", "Status unclear"][+s.comp]]);
    if (s.subject !== "") c.push(["subject", D.subjects[+s.subject]]);
    if (s.digital !== "") c.push(["digital", s.digital === "1" ? "Digital modules" : "Other modules"]);
    if (s.quality) c.push(["quality", s.quality === "green" ? "Fully verified handbooks" : "Versions from 2022"]);
    return c;
  }
  function definition(s) {
    if (s.unit === "prog") return `Share of programmes with at least one learning outcome ${measureText(s)}.`;
    if (s.unit === "mod") return `Share of modules with at least one learning outcome ${measureText(s)}.`;
    return `Share of learning outcomes ${measureText(s)}.`;
  }

  /* ---------- controls ---------- */
  const SEGS = ["family", "unit", "count", "degree", "itype", "comp", "digital", "by"];
  const FILTERS = ["degree", "itype", "state", "comp", "subject", "digital", "quality"];
  function fillSelect(id, labels) {
    const el = $(id);
    labels.forEach((l, i) => el.insertAdjacentHTML("beforeend", `<option value="${i}">${l}</option>`));
  }
  const UNIT_HELP = {
    prog: "Share of programmes with at least one matching learning outcome. Programmes sharing one handbook count once.",
    mod: "Share of modules with at least one matching learning outcome.",
    out: "Share of all learning-outcome sentences whose main activity is the selected phase.",
  };
  function syncControls() {
    const lex = S.family === "lex";
    if (lex && S.unit === "out") S.unit = "prog";
    if (lex && S.by === "phase") S.by = "degree";
    for (const id of SEGS) document.querySelectorAll(`#${id} button`).forEach((b) => b.classList.toggle("on", b.dataset.v === S[id]));
    for (const id of ["state", "subject", "quality"]) $(id).value = S[id];
    document.querySelectorAll("#phase button").forEach((b) => b.classList.toggle("on", b.dataset.v === S.phase));
    document.querySelectorAll("#lex button").forEach((b) => b.classList.toggle("on", +b.dataset.v === S.lex));
    $("phaseBox").hidden = lex; $("lexBox").hidden = !lex;
    document.querySelector('#unit button[data-v="out"]').disabled = lex;
    document.querySelector('#by button[data-v="phase"]').disabled = lex;
    $("countBox").hidden = lex || S.unit === "out";
    $("unitHelp").textContent = UNIT_HELP[S.unit];
  }
  const PRESETS = [
    ["Cross-checking anywhere in a programme", { phase: "3", unit: "prog", by: "degree" }],
    ["… in a compulsory module", { phase: "3", unit: "prog", comp: "0", by: "degree" }],
    ["… at level 2 or higher", { phase: "3", unit: "prog", count: "l2", by: "degree" }],
    ["Share of modules with cross-checking", { phase: "3", unit: "mod", by: "subject" }],
    ["Digital vs. other modules", { phase: "3", unit: "mod", by: "digital" }],
    ["All phases in the learning outcomes", { phase: "3", unit: "out", by: "phase" }],
    ["Named activities: independent check", { family: "lex", lex: 3, unit: "prog", by: "degree" }],
    ["Differences between federal states", { phase: "3", unit: "prog", by: "state" }],
  ];
  function drawPresets() {
    $("presets").innerHTML = PRESETS.map(([t], i) => `<button class="chip q" data-i="${i}">${t}</button>`).join("");
    $("presets").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; S = { ...DEFAULT, ...PRESETS[+b.dataset.i][1] }; update(); };
  }
  function bind() {
    for (const id of SEGS) $(id).onclick = (e) => { const b = e.target.closest("button"); if (b && !b.disabled) { S[id] = b.dataset.v; update(); } };
    $("phase").onclick = (e) => { const b = e.target.closest("button"); if (b) { S.phase = b.dataset.v; update(); } };
    $("lex").onclick = (e) => { const b = e.target.closest("button"); if (b) { S.lex = +b.dataset.v; update(); } };
    for (const id of ["state", "subject", "quality"]) $(id).onchange = (e) => { S[id] = e.target.value; update(); };
    $("chips").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; if (b.dataset.k === "*") FILTERS.forEach((k) => (S[k] = "")); else S[b.dataset.k] = ""; update(); };
    $("add").onclick = addFigure;
    $("copy").onclick = () => copy(`${$("value").textContent} – ${$("definition").textContent} ${$("basis").textContent}`);
    $("link").onclick = () => copy(location.href);
    $("csv").onclick = () => download("atlas_breakdown.csv", toCsv(lastBreakdown));
    document.querySelectorAll(".tabs button").forEach((b) => (b.onclick = () => showView(b.dataset.view)));
    $("theme").onclick = (e) => { const b = e.target.closest("button"); if (b) { store.set("cva-theme", b.dataset.t); applyTheme(b.dataset.t); update(); drawAbout(); } };
    $("expCsv").onclick = () => download("atlas_figures.csv", toCsv(figures.map(figRow)));
    $("expMd").onclick = () => copy(toMarkdown(figures.map(figRow)));
    $("clear").onclick = () => { figures = []; saveFigures(); };
    let t; addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => { update(); drawAbout(); }, 150); });
  }
  function applyTheme(t) {
    if (t === "light" || t === "dark") document.documentElement.dataset.theme = t; else delete document.documentElement.dataset.theme;
    document.querySelectorAll("#theme button").forEach((b) => b.classList.toggle("on", b.dataset.t === (t || "auto")));
  }
  function showView(v) {
    document.querySelectorAll(".view").forEach((el) => el.classList.toggle("on", el.id === v));
    document.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("on", b.dataset.view === v));
    if (v === "about") drawAbout();
  }

  /* ---------- main figure ---------- */
  let current;
  function update() {
    syncControls(); writeHash();
    current = compute(S);
    $("value").textContent = pct(current.value);
    $("definition").textContent = definition(S);
    const fmt = (v) => v.toLocaleString("en");
    $("basis").textContent = S.unit === "prog"
      ? `${fmt(current.hits)} of ${fmt(current.progs)} module handbooks (covering ${fmt(current.covered)} programmes)`
      : `${fmt(current.hits)} of ${fmt(current.n)} ${unitNoun[S.unit]} in ${fmt(current.progs)} handbooks (${fmt(current.covered)} programmes)`;
    const chips = chipList(S);
    $("chips").innerHTML = chips.length
      ? chips.map(([k, l]) => `<button class="chip f" data-k="${k}" title="Remove filter">${l} <span aria-hidden="true">×</span></button>`).join("") + (chips.length > 1 ? `<button class="chip clear" data-k="*">Clear all</button>` : "")
      : `<span class="quiet">All analysed programmes · no filter</span>`;
    $("value").style.color = current.progs < MIN_N ? css("--quiet") : "";
    drawMap(); drawBars(); drawDist();
  }

  /* ---------- map ---------- */
  function drawMap() {
    const el = $("map"), w = Math.min(380, el.clientWidth || 380), h = Math.round(w * 1.2);
    const values = new Map(D.states.map((name, i) => [name, compute({ ...S, state: String(i) })]));
    const ok = [...values.values()].filter((r) => r.progs >= MIN_N && r.value != null).map((r) => r.value);
    const max = Math.max(0.0001, d3.max(ok) ?? 1);
    const color = d3.scaleLinear().domain([0, max]).range([css("--map-0"), css("--map-1")]);
    const proj = d3.geoMercator().fitSize([w, h], GEO), path = d3.geoPath(proj);
    const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const defs = svg.append("defs").append("pattern").attr("id", "hatch").attr("width", 6).attr("height", 6).attr("patternUnits", "userSpaceOnUse").attr("patternTransform", "rotate(45)");
    defs.append("rect").attr("width", 6).attr("height", 6).attr("fill", css("--surface"));
    defs.append("line").attr("x1", 0).attr("y1", 0).attr("x2", 0).attr("y2", 6).attr("stroke", css("--hatch")).attr("stroke-width", 2);
    svg.append("g").selectAll("path").data(GEO.features).join("path").attr("d", path)
      .attr("fill", (f) => { const r = values.get(f.properties.name); return !r || r.progs < MIN_N || r.value == null ? "url(#hatch)" : color(r.value); })
      .attr("stroke", (f) => (S.state !== "" && D.states[+S.state] === f.properties.name ? css("--red") : css("--bg")))
      .attr("stroke-width", (f) => (S.state !== "" && D.states[+S.state] === f.properties.name ? 2.2 : 1))
      .style("cursor", "pointer")
      .on("mousemove", (e, f) => {
        const r = values.get(f.properties.name);
        showTip(e, `<b>${f.properties.name}</b><br>${r && r.progs ? `${pct(r.value)} · n = ${r.n.toLocaleString("en")} ${unitNoun[S.unit]}, ${r.progs} handbooks` : "no analysed programme"}${r && r.progs > 0 && r.progs < MIN_N ? "<br>fewer than 5 handbooks" : ""}`);
      })
      .on("mouseleave", hideTip)
      .on("click", (e, f) => { const i = D.states.indexOf(f.properties.name); if (i >= 0) { S.state = S.state === String(i) ? "" : String(i); update(); } });
    $("mapLegend").innerHTML = `<span>0 %</span><span class="ramp" style="background:linear-gradient(90deg,${css("--map-0")},${css("--map-1")})"></span><span>${(100 * max).toFixed(0)} %</span><span><i style="background:repeating-linear-gradient(45deg,${css("--hatch")} 0 2px,${css("--surface")} 2px 5px)"></i>fewer than 5 handbooks</span>`;
  }

  /* ---------- breakdown ---------- */
  let lastBreakdown = [];
  function categories(by) {
    switch (by) {
      case "phase": return [1, 2, 3, 4, 5].map((p) => ({ label: `${p} ${D.phases[p - 1]}`, patch: { phase: String(p) }, key: "phase", v: String(p) })).concat([{ label: "3–5 combined", patch: { phase: "345" }, key: "phase", v: "345" }]);
      case "degree": return ["Bachelor", "Master"].map((d) => ({ label: d, patch: { degree: d }, key: "degree", v: d }));
      case "itype": return [["university", "University"], ["university of applied sciences", "University of applied sciences"]].map(([v, l]) => ({ label: l, patch: { itype: v }, key: "itype", v }));
      case "comp": return ["Compulsory", "Elective", "Status unclear"].map((l, i) => ({ label: l, patch: { comp: String(i) }, key: "comp", v: String(i) }));
      case "subject": return D.subjects.map((l, i) => ({ label: l, patch: { subject: String(i) }, key: "subject", v: String(i) }));
      case "digital": return [["1", "Digital modules"], ["0", "Other modules"]].map(([v, l]) => ({ label: l, patch: { digital: v }, key: "digital", v }));
      case "state": return D.states.map((l, i) => ({ label: l, patch: { state: String(i) }, key: "state", v: String(i) }));
      default: return [];
    }
  }
  function drawBars() {
    const cats = categories(S.by);
    const rows = cats.map((c) => ({ ...c, r: compute({ ...S, ...c.patch }) })).filter((c) => c.r.n > 0);
    if (S.by === "subject" || S.by === "state") rows.sort((a, b) => (b.r.value ?? -1) - (a.r.value ?? -1));
    lastBreakdown = rows.map((c) => ({ group: c.label, value_percent: c.r.value == null ? "" : (100 * c.r.value).toFixed(1), n: c.r.n, unit: unitNoun[S.unit], programmes: c.r.progs, definition: definition({ ...S, ...c.patch }), filters: filterText({ ...S, ...c.patch }) }));
    const el = $("bars"), w = el.clientWidth || 520, labelW = Math.min(210, w * 0.42), rowH = 24, h = rows.length * rowH + 22;
    const max = Math.max(0.05, d3.max(rows, (c) => c.r.value ?? 0));
    const x = d3.scaleLinear().domain([0, max * 1.08]).range([labelW, w - 70]);
    const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    svg.append("g").selectAll("line").data(x.ticks(4)).join("line").attr("class", "gridline").attr("x1", x).attr("x2", x).attr("y1", 0).attr("y2", h - 18);
    svg.append("g").selectAll("text").data(x.ticks(4)).join("text").attr("x", x).attr("y", h - 4).attr("text-anchor", "middle").style("font-size", "10.5px").text((d) => `${Math.round(d * 100)} %`);
    const active = (c) => S[c.key] === c.v;
    const g = svg.selectAll("g.row").data(rows).join("g").attr("class", "row").attr("transform", (c, i) => `translate(0,${i * rowH})`);
    g.append("rect").attr("x", 0).attr("y", 0).attr("width", w).attr("height", rowH).attr("fill", "transparent");
    g.append("text").attr("x", labelW - 8).attr("y", rowH / 2 + 4).attr("text-anchor", "end")
      .style("font-weight", (c) => (active(c) ? 700 : 400)).style("fill", (c) => (active(c) ? css("--ink") : null)).text((c) => c.label);
    g.append("rect").attr("class", "b").attr("x", labelW).attr("y", 5).attr("height", rowH - 10).attr("rx", 2)
      .attr("width", (c) => Math.max(1, x(c.r.value ?? 0) - labelW))
      .attr("fill", (c) => (c.r.progs < MIN_N ? css("--muted") : active(c) ? css("--ink") : css("--bar")));
    g.append("text").attr("x", (c) => x(c.r.value ?? 0) + 6).attr("y", rowH / 2 + 4).style("font-size", "11px")
      .text((c) => `${pct(c.r.value)}  (n = ${c.r.n.toLocaleString("en")})`);
    const ref = compute({ ...S, [cats[0]?.key]: S.by === "phase" ? S.phase : "" });
    if (S.by !== "phase" && ref.value != null) {
      svg.insert("line", "g.row").attr("class", "refline").attr("x1", x(ref.value)).attr("x2", x(ref.value)).attr("y1", -2).attr("y2", h - 18);
    }
    g.on("mousemove", (e, c) => showTip(e, `<b>${c.label}</b><br>${pct(c.r.value)} of ${c.r.n.toLocaleString("en")} ${unitNoun[S.unit]}<br>${c.r.progs} handbooks`))
      .on("mouseleave", hideTip)
      .on("click", (e, c) => { S[c.key] = active(c) && c.key !== "phase" ? "" : c.v; update(); });
  }

  /* ---------- spread across programmes ---------- */
  function drawDist() {
    const nH = H.degree.length, mods = new Uint16Array(nH), hits = new Uint16Array(nH);
    const s = S;
    for (let i = 0; i < N; i++) {
      const h = M.h[i];
      if (!hbPass(h, s) || !modPass(i, s)) continue;
      mods[h]++; hits[h] += flagOf(i, s);
    }
    const shares = [];
    for (let h = 0; h < nH; h++) if (mods[h] >= 5) shares.push(hits[h] / mods[h]);
    const el = $("dist"), w = el.clientWidth || 800, h = 170;
    $("distHelp").textContent = "Each bar counts module handbooks by the share of their modules (in the current selection) with at least one matching learning outcome. Handbooks with fewer than 5 selected modules are left out.";
    if (shares.length < MIN_N) { d3.select(el).html(`<p class="empty">Too few handbooks for this selection.</p>`); $("distNote").textContent = ""; return; }
    const top = Math.min(1, Math.max(0.2, Math.ceil(d3.quantile(shares.slice().sort(d3.ascending), 0.97) * 10) / 10));
    const step = top <= 0.3 ? 0.02 : top <= 0.6 ? 0.05 : 0.1;
    const thr = d3.range(0, top + 1e-9, step);
    const bins = d3.bin().domain([0, top + step]).thresholds(thr)(shares.map((v) => Math.min(v, top + step / 2)));
    const med = d3.median(shares);
    $("distNote").textContent = `median ${pct(med)} of modules · ${shares.length} handbooks`;
    const x = d3.scaleLinear().domain([0, top + step]).range([36, w - 12]);
    const y = d3.scaleLinear().domain([0, d3.max(bins, (b) => b.length)]).nice().range([h - 22, 22]);
    const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    svg.append("g").selectAll("line").data(y.ticks(3)).join("line").attr("class", "gridline").attr("x1", 36).attr("x2", w - 12).attr("y1", y).attr("y2", y);
    svg.append("g").selectAll("text").data(y.ticks(3)).join("text").attr("x", 30).attr("y", (d) => y(d) + 4).attr("text-anchor", "end").text((d) => d);
    svg.append("g").selectAll("rect").data(bins).join("rect").attr("x", (b) => x(b.x0) + 1).attr("width", (b) => Math.max(1, x(b.x1) - x(b.x0) - 2))
      .attr("y", (b) => y(b.length)).attr("height", (b) => y(0) - y(b.length)).attr("rx", 2).attr("fill", css("--bar"))
      .on("mousemove", (e, b) => showTip(e, `${b.length} handbooks<br>${(100 * b.x0).toFixed(0)}–${b.x1 > top ? "100" : (100 * b.x1).toFixed(0)} % of modules`)).on("mouseleave", hideTip);
    svg.append("line").attr("class", "refline").attr("x1", x(med)).attr("x2", x(med)).attr("y1", 16).attr("y2", h - 22);
    svg.append("text").attr("x", x(med) + 5).attr("y", 12).style("fill", css("--red")).text(`median ${pct(med)}`);
    svg.append("g").selectAll("text").data(thr.filter((d, i) => i % Math.ceil(thr.length / 8) === 0)).join("text")
      .attr("x", x).attr("y", h - 6).attr("text-anchor", "middle").text((d) => `${Math.round(d * 100)} %`);
    svg.append("text").attr("x", x(top + step)).attr("y", h - 6).attr("text-anchor", "end").text("more");
  }

  /* ---------- my figures ---------- */
  let figures = store.get("cva-figures", []);
  const figRow = (f) => ({ value_percent: (100 * f.value).toFixed(1), definition: f.definition, filters: f.filters, n: f.n, unit: f.unit, programmes: f.progs, link: f.link });
  function addFigure() {
    if (current.value == null) return;
    figures.push({ value: current.value, definition: definition(S), filters: filterText(S), n: current.n, unit: unitNoun[S.unit], progs: current.progs, link: location.href });
    saveFigures(); flash("Added to My figures.");
  }
  function saveFigures() {
    store.set("cva-figures", figures);
    $("figCount").textContent = figures.length;
    $("figList").innerHTML = figures.length
      ? `<table class="t"><thead><tr><th>Value</th><th>Definition</th><th class="n">n</th><th></th></tr></thead><tbody>${
        figures.map((f, i) => `<tr><td class="v">${pct(f.value)}</td><td>${f.definition}<br><span class="quiet">${f.filters} · <a href="${f.link}">open</a></span></td><td class="n">${f.n.toLocaleString("en")} ${f.unit}${f.unit !== "programmes" ? `<br><span class="quiet">${f.progs} programmes</span>` : ""}</td><td><button class="x" data-i="${i}" title="Remove">×</button></td></tr>`).join("")
      }</tbody></table>`
      : `<p class="empty">No figures yet. Choose an indicator in Explore and click “Add to my figures”.</p>`;
    $("figList").querySelectorAll(".x").forEach((b) => (b.onclick = () => { figures.splice(+b.dataset.i, 1); saveFigures(); }));
    $("figList").querySelectorAll("a").forEach((a) => (a.onclick = () => { setTimeout(() => { readHash(); update(); showView("explore"); }, 0); }));
  }

  /* ---------- export helpers ---------- */
  function toCsv(rows) {
    if (!rows.length) return "";
    const cols = Object.keys(rows[0]);
    const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    return [cols.join(","), ...rows.map((r) => cols.map((c) => esc(r[c])).join(","))].join("\n");
  }
  function toMarkdown(rows) {
    if (!rows.length) return "";
    const cols = ["value_percent", "definition", "filters", "n", "unit"];
    return [`| ${cols.join(" | ")} |`, `|${cols.map(() => "---").join("|")}|`, ...rows.map((r) => `| ${cols.map((c) => r[c]).join(" | ")} |`)].join("\n");
  }
  function download(name, text) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  function copy(text) { navigator.clipboard?.writeText(text).then(() => flash("Copied."), () => flash("Copy not available.")); }
  function flash(t) { $("msg").textContent = t; setTimeout(() => { $("msg").textContent = ""; }, 2200); }

  /* ---------- about ---------- */
  function drawAbout() {
    if (!$("about").classList.contains("on")) return;
    const m = D.meta;
    $("facts").innerHTML = [
      [m.programmes_in_scope, `programmes in scope at ${m.institutions_in_scope} institutions`],
      [m.programmes_analysed, `programmes analysed at ${m.institutions_analysed} institutions`],
      [m.modules.toLocaleString("en"), "modules with coded learning outcomes"],
      [m.sentences.toLocaleString("en"), "coded learning-outcome sentences"],
    ].map(([v, t]) => `<div><b>${v}</b><span>${t}</span></div>`).join("");
    const el = $("frameMap"), w = el.clientWidth || 400, h = Math.round(w * 1.2);
    const proj = d3.geoMercator().fitSize([w, h], GEO), path = d3.geoPath(proj);
    const frame = new Map(D.frame.map((f) => [f.state, f]));
    const color = d3.scaleLinear().domain([0, 1]).range([css("--map-0"), css("--map-1")]);
    const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    svg.append("g").selectAll("path").data(GEO.features).join("path").attr("d", path)
      .attr("fill", (f) => { const r = frame.get(f.properties.name); return r ? color(r.analysed / r.in_scope) : css("--surface-2"); }).attr("stroke", css("--bg"))
      .on("mousemove", (e, f) => { const r = frame.get(f.properties.name); showTip(e, `<b>${f.properties.name}</b><br>${r ? `${r.analysed} of ${r.in_scope} programmes analysed` : "no programme in scope"}`); }).on("mouseleave", hideTip);
    const inst = D.institutions.filter((d) => d.lat != null).sort((a, b) => b.in_scope - a.in_scope);
    const r = d3.scaleSqrt().domain([0, d3.max(inst, (d) => d.in_scope)]).range([0, w / 40]);
    svg.append("g").selectAll("circle").data(inst).join("circle")
      .attr("cx", (d) => proj([d.lon, d.lat])[0]).attr("cy", (d) => proj([d.lon, d.lat])[1]).attr("r", (d) => Math.max(2.5, r(d.in_scope)))
      .attr("fill", (d) => (d.analysed ? css("--ink") : "none")).attr("fill-opacity", 0.75).attr("stroke", (d) => (d.analysed ? css("--bg") : css("--quiet")))
      .on("mousemove", (e, d) => showTip(e, `<b>${d.name}</b><br>${d.location}<br>${d.in_scope} programmes in scope, ${d.analysed} analysed`)).on("mouseleave", hideTip);
    $("frameTable").innerHTML = `<table class="t"><thead><tr><th>Federal state</th><th class="n">Analysed</th><th class="n">In scope</th></tr></thead><tbody>${
      [...D.frame].sort((a, b) => b.in_scope - a.in_scope).map((f) => `<tr><td>${f.state}</td><td class="n">${f.analysed}</td><td class="n">${f.in_scope}</td></tr>`).join("")
    }</tbody></table><p class="quiet">${m.programmes_in_scope - d3.sum(D.frame, (f) => f.in_scope)} programmes (distance learning, international) have no federal state.</p>`;
    const T = D.validation.test, mm = D.validation.model_vs_model;
    $("valTable").innerHTML = `<table class="t"><thead><tr><th>Model</th><th class="n">Sentences</th><th class="n">Agreement</th><th class="n">κ main phase</th><th class="n">κ phases 3–5 vs. rest</th><th class="n">Cross-check precision / recall</th></tr></thead><tbody>${
      Object.entries(T).map(([k, r]) => `<tr><td>${k}</td><td class="n">${r.n}</td><td class="n">${(100 * r.agreement).toFixed(0)} %</td><td class="n">${r.kappa.toFixed(2)}</td><td class="n">${r.kappa_edge.toFixed(2)}</td><td class="n">${r.cross_check.precision.toFixed(2)} / ${r.cross_check.recall.toFixed(2)}</td></tr>`).join("")
    }</tbody></table><p class="quiet">Agreement between the two models on the same test sentences: κ ${mm.kappa.toFixed(2)} (main phase), ${mm.kappa_edge.toFixed(2)} (phases 3–5 vs. rest), n = ${mm.n}.</p>`;
    $("cite").innerHTML = `${CFG.citation || ""} ${CFG.repository ? `<a href="${CFG.repository}">${CFG.repository}</a>` : ""}`;
  }

  /* ---------- start ---------- */
  applyTheme(store.get("cva-theme", "auto"));
  Promise.all([d3.json("data/atlas.json"), d3.json("assets/germany_states.geojson")]).then(([data, geo]) => {
    D = data; GEO = geo; M = data.modules; H = data.handbooks; N = M.h.length;
    $("lex").innerHTML = D.lexicon.map((l, i) => `<button data-v="${i}">${l}</button>`).join(""); drawPresets(); fillSelect("subject", D.subjects); fillSelect("state", D.states);
    readHash(); bind(); update(); saveFigures();
    addEventListener("hashchange", () => { readHash(); update(); });
  }).catch((err) => {
    $("main").insertAdjacentHTML("afterbegin", `<p class="empty">The data could not be loaded (${err.message}). Serve the folder through a web server, e.g. <code>python -m http.server -d docs</code>.</p>`);
  });
})();
