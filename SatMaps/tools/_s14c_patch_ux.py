# -*- coding: utf-8 -*-
"""S-14c patch: shell.html (Settings → Display & Risk tab+pane) + explore.js
(Ctrl-K command palette per reference frame 14) + hero.css (new disc/p/palette CSS).
Anchored splices with assertions; .bak_s14c copies first."""
import io, time, shutil

def patch(path, pairs):
    src = io.open(path, "r", encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in src[:8000] else "\n"
    work = src.replace("\r\n", "\n")
    for old, new in pairs:
        assert work.count(old) == 1, (path, "anchor count %d for %r" % (work.count(old), old[:90]))
    for old, new in pairs:
        work = work.replace(old, new)
    io.open(path, "w", encoding="utf-8", newline="").write(work.replace("\n", nl))
    print("patched", path)

# ─────────────────────────── shell.html ───────────────────────────
SH = "ui/html/shell.html"
shutil.copyfile(SH, SH + ".bak_s14c_" + time.strftime("%Y%m%d_%H%M%S"))

PANE = """    <!-- Tab 0 (S-14c 2026-09-29): Display & Risk — the reference frame-13 surface -->
    <div class="sm-tab-pane" id="sm-tab-display" style="display:block;">
      <div class="sm-section-card">
        <div class="sm-card-head">
          <div>
            <div class="sm-card-title">Display &amp; Risk</div>
            <div class="sm-card-desc">Words vs numbers, the default ranking window, and what a plan may risk. Saved on this machine; applies immediately through the same writers the header toggles and the sizing panels use.</div>
          </div>
        </div>
        <div class="sm-controls-grid">
          <div class="sm-field">
            <label for="dr-mode">Number mode</label>
            <select id="dr-mode">
              <option value="beginner">Words — plain English</option>
              <option value="pro">Numbers — dense figures</option>
            </select>
            <span class="sm-hint">Same switch as the header's Words / Numbers toggle.</span>
          </div>
          <div class="sm-field">
            <label for="dr-window">Default window</label>
            <select id="dr-window">
              <option value="1">today</option>
              <option value="3">3D</option>
              <option value="5">5D</option>
              <option value="7">7D</option>
              <option value="14">14D</option>
              <option value="21">1M</option>
              <option value="63">3M</option>
              <option value="126">6M</option>
            </select>
            <span class="sm-hint">The window every card ranks by when the desk loads.</span>
          </div>
        </div>
      </div>
      <div class="sm-section-card">
        <div class="sm-card-head">
          <div>
            <div class="sm-card-title">Risk</div>
            <div class="sm-card-desc">Risk per trade sizes the position; the cap per name limits one name's exposure. Gate thresholds live in the Gates tab and are not touched here.</div>
          </div>
        </div>
        <div class="sm-controls-grid">
          <div class="sm-field">
            <label for="dr-risk-pct">Risk per trade %</label>
            <div class="sm-input-group">
              <input type="number" id="dr-risk-pct" value="2.0" step="0.25" min="0.1" max="10">
              <span>%</span>
            </div>
            <span class="sm-hint">The same input the sizing panels expose as "Risk %".</span>
          </div>
          <div class="sm-field">
            <label for="dr-max-exp">Cap per name %</label>
            <div class="sm-input-group">
              <input type="number" id="dr-max-exp" value="25.0" step="5" min="5" max="100">
              <span>%</span>
            </div>
            <span class="sm-hint">Maximum position value in one name ("Max Exp %").</span>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:10px; margin-top:10px;">
          <button type="button" class="ctrlbtn" id="dr-save" style="font-weight:700; padding:8px 16px;">Save</button>
          <span class="sm-hint" id="dr-saved"></span>
        </div>
      </div>
    </div>
    <!-- Tab 1: Quality & Anti-Rigging Gates -->
    <div class="sm-tab-pane" id="sm-tab-gates" style="display:none;">"""

SH_PAIRS = [
    ("""    <div class="sm-tabs" role="tablist">""",
     """    <div class="sm-tabs" role="tablist">
      <button type="button" class="sm-tab active" data-tab="display" onclick="switchSettingsTab('display')"><svg class="ic" width="12" height="12" viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false" style="vertical-align:-0.14em;"><path d="M8 5.4a2.6 2.6 0 1 0 0 5.2 2.6 2.6 0 0 0 0-5.2Z"/><path d="M8 1.4v1.8M8 12.8v1.8M1.4 8h1.8M12.8 8h1.8M3.3 3.3 4.6 4.6M11.4 11.4l1.3 1.3M12.7 3.3l-1.3 1.3M4.6 11.4l-1.3 1.3"/></svg> Display &amp; Risk</button>"""),
    ("""class="sm-tab active" data-tab="gates\"""",
     """class="sm-tab" data-tab="gates\""""),
    ("""  <div class="sm-body">
    <!-- Tab 1: Quality & Anti-Rigging Gates -->
    <div class="sm-tab-pane" id="sm-tab-gates" style="display:block;">""",
     """  <div class="sm-body">
""" + PANE),
]
patch(SH, SH_PAIRS)

# ─────────────────────────── explore.js ───────────────────────────
EX = "ui/js/explore.js"
shutil.copyfile(EX, EX + ".bak_s14c_" + time.strftime("%Y%m%d_%H%M%S"))

PALETTE = """  /* ── Ctrl-K command palette (reference frame 14). Minimal, inline, local:
     symbols + themes + navigation commands, keyboard-driven, no CDN. ─────────── */
  let PALETTE = null;
  function paletteRows(q) {
    const out = [];
    const query = (q || "").trim().toUpperCase();
    let rows = [];
    try { rows = (typeof window.allActiveRows === "function") ? window.allActiveRows() : (((window.DATA || {}).rows) || []); } catch (e) { rows = []; }
    const symSeen = new Set();
    for (const r of rows) {
      if (out.length >= 6) break;
      const s = String(r.s || "").toUpperCase();
      if (!s || symSeen.has(s)) continue;
      const hay = s + " " + String(r.ind || "") + " " + String(r.sector || "");
      if (query && !hay.toUpperCase().includes(query)) continue;
      symSeen.add(s);
      const move = (typeof r.c === "number" && isFinite(r.c)) ? ` · ${r.c >= 0 ? "+" : ""}${r.c.toFixed(1)}%` : "";
      out.push({
        kind: "sym", label: s, sub: (r.ind || r.sector || "stock") + move,
        run: () => { try { if (typeof window.openDrawer === "function") window.openDrawer(r.s); } catch (e) {} },
      });
    }
    let themes = [];
    try { themes = (window.DATA && Array.isArray(window.DATA.themes)) ? window.DATA.themes : []; } catch (e) { themes = []; }
    for (const t of themes) {
      if (out.length >= 10) break;
      const nm = String((t && t.name) || "");
      if (!nm) continue;
      if (query && !nm.toUpperCase().includes(query)) continue;
      out.push({
        kind: "theme", label: nm, sub: "theme · " + (t.sector || ""),
        run: () => {
          const card = document.getElementById("card-" + encodeURIComponent(nm));
          if (card && card.scrollIntoView) card.scrollIntoView({ block: "center" });
          else { try { if (typeof window.openThemeDrawer === "function") window.openThemeDrawer(nm); } catch (e) {} }
        },
      });
    }
    const cmds = [
      ["Go to Today", "today"], ["Go to Map", "market"], ["Go to Flow", "flow"],
      ["Go to Breadth", "breadth"], ["Go to Setups", "setups"], ["Go to Record", "record"],
      ["Go to RRG", "rrg"], ["Go to Matrix", "matrix"], ["Go to Health", "health"],
    ];
    for (const [label, key] of cmds) {
      if (query && !label.toUpperCase().includes(query) && !key.toUpperCase().includes(query)) continue;
      out.push({ kind: "nav", label, sub: "navigate", run: () => { if (key === "today") goToday(); else go(key); } });
    }
    return out.slice(0, 12);
  }

  function openCommandPalette() {
    if (PALETTE) { try { PALETTE.input.focus(); PALETTE.input.select(); } catch (e) {} return; }
    const wrap = el("div", "cmd-palette");
    wrap.id = "cmd-palette";
    const input = el("input", "cmd-input");
    input.type = "text";
    input.placeholder = "Search symbols, themes, commands…";
    input.setAttribute("aria-label", "Command palette");
    const list = el("div", "cmd-results");
    wrap.appendChild(input);
    wrap.appendChild(list);
    document.body.appendChild(wrap);
    const state = { items: [], sel: 0, input };
    const renderList = () => {
      list.innerHTML = "";
      state.items.forEach((it, i) => {
        const row = el("button", "cmd-row" + (i === state.sel ? " sel" : ""));
        row.type = "button";
        row.appendChild(el("span", "cmd-label", it.label));
        if (it.sub) row.appendChild(el("span", "cmd-sub", it.sub));
        row.addEventListener("click", () => { closePalette(); it.run(); });
        row.addEventListener("mousemove", () => { if (state.sel !== i) { state.sel = i; renderList(); } });
        list.appendChild(row);
      });
      if (!state.items.length) list.appendChild(el("div", "cmd-empty muted", "no matches"));
    };
    const refresh = () => { state.items = paletteRows(input.value); state.sel = 0; renderList(); };
    const closePalette = () => {
      try { wrap.remove(); } catch (e) {}
      document.removeEventListener("keydown", onKey, true);
      PALETTE = null;
    };
    const onKey = (ev) => {
      if (ev.key === "Escape") { ev.preventDefault(); closePalette(); }
      else if (ev.key === "ArrowDown") { ev.preventDefault(); state.sel = Math.min(state.items.length - 1, state.sel + 1); renderList(); }
      else if (ev.key === "ArrowUp") { ev.preventDefault(); state.sel = Math.max(0, state.sel - 1); renderList(); }
      else if (ev.key === "Enter") { ev.preventDefault(); const it = state.items[state.sel]; if (it) { closePalette(); it.run(); } }
    };
    input.addEventListener("input", refresh);
    document.addEventListener("keydown", onKey, true);
    wrap.addEventListener("click", (ev) => { if (ev.target === wrap) closePalette(); });
    PALETTE = state;
    refresh();
    input.focus();
  }

  // Kept as a no-op for older app.js builds that still call this hook. Navigation
  // now lives in the SatMaps masthead.
  function mountMenu() { return false; }"""

EX_PAIRS = [
    ("""    const search = document.getElementById("header-search-button"), input = document.getElementById("fb-search");
    if (search && input && !search.dataset.wired) { search.addEventListener("click", () => { input.focus(); input.scrollIntoView({ block: "nearest" }); }); search.dataset.wired = "1"; }
    document.addEventListener("keydown", (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") { ev.preventDefault(); if (input) input.focus(); }
    });""",
     """    const search = document.getElementById("header-search-button"), input = document.getElementById("fb-search");
    if (search && input && !search.dataset.wired) { search.addEventListener("click", () => { openCommandPalette(); }); search.dataset.wired = "1"; }
    document.addEventListener("keydown", (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") { ev.preventDefault(); openCommandPalette(); }
    });"""),
    ("""  // Kept as a no-op for older app.js builds that still call this hook. Navigation
  // now lives in the SatMaps masthead.
  function mountMenu() { return false; }""",
     PALETTE),
]
patch(EX, EX_PAIRS)

# ─────────────────────────── hero.css (append S-14c block) ───────────────────────────
HC = "ui/css/hero.css"
shutil.copyfile(HC, HC + ".bak_s14c_" + time.strftime("%Y%m%d_%H%M%S"))

CSS_TAIL = """@media (prefers-reduced-motion: reduce) {
  html[data-theme="signal"] .today-hero-layout.is-today {
    transition: none !important;
  }
}"""

CSS_NEW = CSS_TAIL + """

/* ══ S-14c (2026-09-29) — reference-parity pass CSS ═══════════════════════════
   1. Moves-row anatomy (screens/01b): right flag group, metric-pills line, dashed
      OBSERVED · NOT VALIDATED stamp.
   2. Plan-row metrics line (styleguide 10): RETEST/TRIGGER · STOP · SH · RISK.
   3. Theme-card flag carries the state badge (styleguide 09 element order).
   4. Ctrl-K command palette (reference frame 14).
   Visual only — every selector renders fields that already existed. */
html[data-theme="signal"] #today .disc-right {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 6px;
  flex: 0 0 auto;
}
html[data-theme="signal"] #today .disc-pills {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 7px 8px 0;
}
html[data-theme="signal"] #today .disc-pills .disc-badge {
  padding: 0 5px;
  border: 1px solid var(--sig-ink);
  font: 700 11px/1.6 var(--font-num);
  letter-spacing: .04em;
  text-transform: uppercase;
  color: var(--sig-ink);
  background: transparent;
  white-space: nowrap;
}
html[data-theme="signal"] #today .disc-stamp {
  display: inline-block;
  align-self: flex-start;
  margin: 6px 8px 8px;
  padding: 1px 6px;
  border: 1px dashed color-mix(in srgb, var(--sig-ink) 70%, transparent);
  font: 700 11px var(--font-num);
  letter-spacing: .05em;
  text-transform: uppercase;
  color: color-mix(in srgb, var(--sig-ink) 78%, transparent);
}
html[data-theme="signal"] #today .p-metrics {
  font: 500 12px var(--font-num);
  color: var(--sig-ink);
  letter-spacing: .01em;
  overflow-wrap: anywhere;
}
html[data-theme="signal"] .cards-map-slot .cardhead .row1 .cardhead-mood {
  order: 3;
  margin-left: auto;
  margin-right: 2px;
  flex: 0 0 auto;
}
/* Ctrl-K command palette (reference frame 14): floating panel, no backdrop dim. */
.cmd-palette {
  position: fixed;
  top: 64px;
  left: 50%;
  transform: translateX(-50%);
  width: min(560px, 92vw);
  max-height: 60vh;
  z-index: 4000;
  background: #FFFDF7;
  border: 2px solid #121212;
  box-shadow: 6px 6px 0 #121212;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.cmd-palette .cmd-input {
  border: 0;
  border-bottom: 2px solid #121212;
  padding: 10px 12px;
  font: 600 14px var(--font-num, monospace);
  background: transparent;
  color: #121212;
  outline: none;
}
.cmd-palette .cmd-results { overflow: auto; }
.cmd-palette .cmd-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  text-align: left;
  padding: 8px 12px;
  border: 0;
  border-bottom: 1px solid rgba(18, 18, 18, 0.18);
  background: transparent;
  color: #121212;
  font: 600 13px var(--font-num, monospace);
  cursor: pointer;
}
.cmd-palette .cmd-row.sel { background: #121212; color: #F4F1EA; }
.cmd-palette .cmd-row.sel .cmd-sub { color: rgba(244, 241, 234, 0.75); }
.cmd-palette .cmd-sub { font: 500 11px var(--font-num, monospace); color: #6B6558; }
.cmd-palette .cmd-empty { padding: 10px 12px; font: 500 12px var(--font-num, monospace); }"""

patch(HC, [(CSS_TAIL, CSS_NEW)])
print("ALL UX PATCHES OK")
