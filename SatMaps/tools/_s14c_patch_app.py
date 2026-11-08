# -*- coding: utf-8 -*-
"""S-14c patch: app.js (cards grid merge; theme-card flag mood + reactor label;
Settings Display & Risk pane wiring; default-window persistence) + app.css
(settings gear stays visible in beginner mode). Anchored splices, bottom-up;
asserts every anchor; .bak_s14c copy first."""
import io, time

def patch(path, pairs):
    src = io.open(path, "r", encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in src[:8000] else "\n"
    work = src.replace("\r\n", "\n")
    for old, new in pairs:
        assert work.count(old) == 1, (path, "anchor count %d for %r" % (work.count(old), old[:80]))
    for old, new in pairs:
        work = work.replace(old, new)
    io.open(path, "w", encoding="utf-8", newline="").write(work.replace("\n", nl))
    print("patched", path)

APP = "ui/js/app.js"
import shutil
shutil.copyfile(APP, APP + ".bak_s14c_" + time.strftime("%Y%m%d_%H%M%S"))

A = []

# --- A1: grid merge head ---
A.append((
"""    for (const grp of sec.groups) {
      const gEl = document.createElement("div");
      gEl.className = "group";
      const gc = sum(grp.inds, (i) => sum(i.subs, (s) => s.rows.length));
      gEl.innerHTML = `<div class="grouphead">${grp.name} — ${gc}</div>`;

      for (const ind of grp.inds) {
        const iEl = document.createElement("div");
        iEl.className = "industry";
        const cards = document.createElement("div");
        cards.className = "cards";""",
"""    for (const grp of sec.groups) {
      const gEl = document.createElement("div");
      gEl.className = "group";
      const gc = sum(grp.inds, (i) => sum(i.subs, (s) => s.rows.length));
      gEl.innerHTML = `<div class="grouphead">${grp.name} — ${gc}</div>`;

      /* S-14c (owner: replicate the previews / fix empty blocks): ONE grid per
         GROUP, not one per industry. The `div.industry` wrappers are invisible
         (they carry no header of their own) but each restarted its own 3-column
         grid at column 1, so a 1-2 theme industry left the row half-empty — the
         blank band the owner flagged above the theme list. Card ORDER is
         unchanged (industry iteration order is untouched); only the packing is. */
      const cards = document.createElement("div");
      cards.className = "cards";

      for (const ind of grp.inds) {"""))

# --- A2: grid merge tail ---
A.append((
"""        iEl.appendChild(cards);
        gEl.appendChild(iEl);
      }
      secEl.appendChild(gEl);""",
"""      }
      gEl.appendChild(cards);
      secEl.appendChild(gEl);"""))

# --- A3: mood stamp onto the flag (styleguide 09 order: flag carries the state badge) ---
A.append((
"""              <button type="button" class="cardhead-help" aria-label="legend" title="top: today &middot; strips: 5 days | 1 month &middot; a green tile with red strips rose today but fell over the week and month">?</button>
            </div>
            <div class="cardbody">
              <span class="hudpill ${median >= 0 ? "up" : ""}"${explainMark("hudpill-median")}>${median !== null ? (median >= 0 ? "+" : "") + median.toFixed(1) + "%" : "—"}</span>
              <div class="cardmeta">
                <span class="cardhead-mood ${moodWord}">${moodWord}</span>""",
"""              <button type="button" class="cardhead-help" aria-label="legend" title="top: today &middot; strips: 5 days | 1 month &middot; a green tile with red strips rose today but fell over the week and month">?</button>
              <span class="cardhead-mood ${moodWord}">${moodWord}</span>
            </div>
            <div class="cardbody">
              <span class="hudpill ${median >= 0 ? "up" : ""}"${explainMark("hudpill-median")}>${median !== null ? (median >= 0 ? "+" : "") + median.toFixed(1) + "%" : "—"}</span>
              <div class="cardmeta">"""))

# --- A4: reactor label per reference ("Nx reactor") ---
A.append((
"""<span class="hudpill ${themeMeta.reactor >= 1.8 ? "hot" : ""}"${explainMark("hudpill-reactor")}>reactor ${themeMeta.reactor}</span>""",
"""<span class="hudpill ${themeMeta.reactor >= 1.8 ? "hot" : ""}"${explainMark("hudpill-reactor")}>${themeMeta.reactor}x reactor</span>"""))

# --- A5: openSettingsModal opens the Display & Risk pane ---
A.append((
"""function openSettingsModal() {
  const dlg = document.getElementById("settings-dialog");
  if (!dlg) return;
  populateGatesUI();
  updateGateImpactCounters();
  refreshFyersAuthLink();""",
"""function openSettingsModal() {
  const dlg = document.getElementById("settings-dialog");
  if (!dlg) return;
  populateGatesUI();
  updateGateImpactCounters();
  refreshFyersAuthLink();
  // S-14c: the Display & Risk pane is the reference frame-13 surface; populate it
  // from live STATE and open it first (gates stay one tab away).
  try { populateDisplayRiskUI(); switchSettingsTab("display"); } catch (e) {}"""))

# --- A6: Display & Risk writers + exports ---
A.append((
"""window.openSettingsModal = openSettingsModal;
window.closeSettingsModal = closeSettingsModal;
window.switchSettingsTab = switchSettingsTab;
window.saveGatesSettings = saveGatesSettings;
window.resetGatesSettings = resetGatesSettings;""",
"""/* ── S-14c: Display & Risk pane (reference frame 13). Every write goes through the
   ONE existing writer for that setting — setMode(), the period buttons, and the
   sizing inputs' own change handlers — so state, localStorage and every surface
   stay consistent by construction; nothing here re-implements a calculation. */
function populateDisplayRiskUI() {
  const modeSel = document.getElementById("dr-mode");
  if (modeSel) modeSel.value = (STATE.mode === "pro") ? "pro" : "beginner";
  const winSel = document.getElementById("dr-window");
  if (winSel) winSel.value = String(STATE.period || 1);
  const rp = document.getElementById("dr-risk-pct");
  if (rp) rp.value = STATE.riskPct;
  const me = document.getElementById("dr-max-exp");
  if (me) me.value = STATE.maxExpPct;
  const saved = document.getElementById("dr-saved");
  if (saved) saved.textContent = "";
}

function applyDisplayRisk() {
  const saved = document.getElementById("dr-saved");
  const modeSel = document.getElementById("dr-mode");
  if (modeSel && modeSel.value !== STATE.mode) {
    try { setMode(modeSel.value); } catch (e) {}
  }
  const winSel = document.getElementById("dr-window");
  if (winSel) {
    const p = Number(winSel.value) || 1;
    try { localStorage.setItem("satmaps_period", String(p)); } catch (e) {}
    if (p !== STATE.period) {
      const btn = document.querySelector('.modes button[data-period="' + p + '"]');
      if (btn) btn.click();
      else { STATE.period = p; try { renderWithFlip(); } catch (e) {} }
    }
  }
  const rp = document.getElementById("dr-risk-pct");
  if (rp) {
    const v = Number(rp.value);
    if (isFinite(v) && v > 0 && v !== STATE.riskPct) {
      const inp = document.getElementById("inp-risk-pct");
      if (inp) { inp.value = String(v); inp.dispatchEvent(new Event("change")); }
      else { STATE.riskPct = v; try { localStorage.setItem("satmaps_user_risk_pct", String(v)); } catch (e) {} try { renderRadar(); } catch (e) {} }
    }
  }
  const me = document.getElementById("dr-max-exp");
  if (me) {
    const v = Number(me.value);
    if (isFinite(v) && v > 0 && v !== STATE.maxExpPct) {
      const inp = document.getElementById("inp-max-exp");
      if (inp) { inp.value = String(v); inp.dispatchEvent(new Event("change")); }
      else { STATE.maxExpPct = v; try { localStorage.setItem("satmaps_max_exp", String(v)); } catch (e) {} try { renderRadar(); } catch (e) {} }
    }
  }
  if (saved) saved.textContent = "Saved — applies now and persists on this machine.";
}

window.openSettingsModal = openSettingsModal;
window.closeSettingsModal = closeSettingsModal;
window.switchSettingsTab = switchSettingsTab;
window.saveGatesSettings = saveGatesSettings;
window.resetGatesSettings = resetGatesSettings;
window.populateDisplayRiskUI = populateDisplayRiskUI;
window.applyDisplayRisk = applyDisplayRisk;
(function () {
  const drSave = document.getElementById("dr-save");
  if (drSave) drSave.addEventListener("click", applyDisplayRisk);
})();"""))

# --- A7: stored default window reapplies at boot via the same button path ---
A.append((
"""document.querySelectorAll(".modes button[data-period]").forEach((btn) => {
  btn.addEventListener("click", () => {
    STATE.period = Number(btn.dataset.period);
    document.querySelectorAll(".modes button[data-period]").forEach((b) => b.classList.toggle("on", b === btn));
    updateWindowLabel();
    renderWithFlip();
  });
});""",
"""document.querySelectorAll(".modes button[data-period]").forEach((btn) => {
  btn.addEventListener("click", () => {
    STATE.period = Number(btn.dataset.period);
    document.querySelectorAll(".modes button[data-period]").forEach((b) => b.classList.toggle("on", b === btn));
    updateWindowLabel();
    renderWithFlip();
  });
});

// S-14c: a stored DEFAULT WINDOW (set in Settings → Display & Risk) re-applies at
// boot through the SAME button path, so the label, the .on state and the render
// can never disagree with STATE.period.
(function () {
  try {
    const stored = getStoredNum("satmaps_period", 1);
    if (stored !== 1) {
      const b = document.querySelector('.modes button[data-period="' + stored + '"]');
      if (b) setTimeout(() => { try { b.click(); } catch (e) {} }, 0);
    }
  } catch (e) {}
})();"""))

# --- A8: STATE.period init reads the stored default ---
A.append((
"""  period: 1,
  inset: false,""",
"""  // S-14c: the Settings → Display & Risk "Default window" persists (satmaps_period).
  period: getStoredNum("satmaps_period", 1),
  inset: false,"""))

patch(APP, A)

CSS = "ui/css/app.css"
shutil.copyfile(CSS, CSS + ".bak_s14c_" + time.strftime("%Y%m%d_%H%M%S"))
patch(CSS, [(
"""/* W15-F8: one settings entry point per mode — beginner uses the step-bar one */
body.mode-beginner #btn-open-settings { display: none !important; } /* inline style on the button needs the override */""",
"""/* W15-F8 → S-14c (2026-09-29): the per-mode single-entry rule hid the ONLY settings
   entry whenever the beginner step-bar was itself hidden — the cards-hero Today screen
   hides the stepper (setMode()), which is exactly where a cold load lands, so settings
   were unreachable there (owner: "the settings don't end up anywhere"). The gear now
   stays visible in both modes; the step-bar button remains as a second entry. */""")])
print("ALL APP PATCHES OK")
