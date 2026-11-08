from pathlib import Path
p = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps\ui\js\explore.js")
text = p.read_text(encoding="utf-8")
old = '''  function dhSessionIndex(sessionDates, d) {
    if (!d || !sessionDates || !sessionDates.length) return -1;
    return sessionDates.indexOf(String(d));
  }'''
new = '''  function dhSessionIndex(sessionDates, d) {
    if (!d || !sessionDates || !sessionDates.length) return -1;
    return sessionDates.indexOf(String(d));
  }

  function dhSessionIndexOrFloor(sessionDates, d) {
    // Exact session match, else latest session on or before d (display only).
    const exact = dhSessionIndex(sessionDates, d);
    if (exact >= 0) return { i: exact, exact: true };
    if (!d) return { i: -1, exact: false };
    const s = String(d);
    let best = -1;
    for (let i = 0; i < sessionDates.length; i++) {
      if (sessionDates[i] <= s) best = i;
      else break;
    }
    return { i: best, exact: false };
  }'''
if "dhSessionIndexOrFloor" not in text:
    assert old in text
    text = text.replace(old, new, 1)

# Replace the bar placement logic inside paintFreshnessTimeline
old2 = '''    info.feeds.forEach((f) => {
      const row = el("div", "dh-fresh-row");
      row.setAttribute("data-feed", f.id);
      const lab = el("div", "dh-fresh-lab", f.label);
      const track = el("div", "dh-fresh-track");
      const asOfI = dhSessionIndex(win, f.asOf);
      const freshEnd = asOfI >= 0 ? asOfI + 1 : 0;
      const freshPct = (freshEnd / n) * 100;
      const stalePct = Math.max(0, 100 - freshPct);
      const fresh = el("i", "dh-fresh-bar");
      fresh.style.width = freshPct + "%";
      const stale = el("i", "dh-fresh-stale");
      stale.style.width = stalePct + "%";
      track.appendChild(fresh);
      if (stalePct > 0.5) track.appendChild(stale);
      const mark = el("i", "dh-fresh-end");
      mark.style.left = Math.min(100, freshPct) + "%";
      track.appendChild(mark);
      const gap = (sessionI >= 0 && asOfI >= 0)
        ? (sessionI - (startI + asOfI))
        : null;
      // recompute gap on full calendar when possible
      const fullAsOf = dhSessionIndex(sessionDates, f.asOf);
      const gapSessions = (sessionI >= 0 && fullAsOf >= 0) ? (sessionI - fullAsOf) : null;
      let status = "as-of " + f.asOf;
      if (gapSessions === 0) status += " · aligned";
      else if (gapSessions != null && gapSessions > 0) status += " · " + gapSessions + " session" + (gapSessions === 1 ? "" : "s") + " behind";
      else if (gapSessions != null && gapSessions < 0) status += " · " + Math.abs(gapSessions) + " ahead";
      else status += " · distance n/a";
      row.title = f.label + ": " + status + " (" + f.note + ")";
      const val = el("div", "dh-fresh-val", status);
      row.appendChild(lab);
      row.appendChild(track);
      row.appendChild(val);
      box.appendChild(row);
    });'''

new2 = '''    info.feeds.forEach((f) => {
      const row = el("div", "dh-fresh-row");
      row.setAttribute("data-feed", f.id);
      const lab = el("div", "dh-fresh-lab", f.label);
      const track = el("div", "dh-fresh-track");
      const placed = dhSessionIndexOrFloor(sessionDates, f.asOf);
      const fullAsOf = placed.i;
      // Map full-calendar index into the visible window
      let winI = -1;
      if (fullAsOf >= 0) {
        const asOfDate = sessionDates[fullAsOf];
        winI = win.indexOf(asOfDate);
      }
      const freshEnd = winI >= 0 ? winI + 1 : 0;
      const freshPct = (freshEnd / n) * 100;
      const stalePct = Math.max(0, 100 - freshPct);
      const fresh = el("i", "dh-fresh-bar");
      fresh.style.width = freshPct + "%";
      const stale = el("i", "dh-fresh-stale");
      stale.style.width = stalePct + "%";
      track.appendChild(fresh);
      if (stalePct > 0.5) track.appendChild(stale);
      const mark = el("i", "dh-fresh-end");
      mark.style.left = Math.min(100, Math.max(0, freshPct)) + "%";
      track.appendChild(mark);
      const gapSessions = (sessionI >= 0 && fullAsOf >= 0) ? (sessionI - fullAsOf) : null;
      let status = "as-of " + f.asOf;
      if (!placed.exact && fullAsOf >= 0) status += " (session floor " + sessionDates[fullAsOf] + ")";
      if (gapSessions === 0) status += " · aligned";
      else if (gapSessions != null && gapSessions > 0) status += " · " + gapSessions + " session" + (gapSessions === 1 ? "" : "s") + " behind";
      else if (gapSessions != null && gapSessions < 0) status += " · " + Math.abs(gapSessions) + " ahead";
      else status += " · distance n/a";
      row.title = f.label + ": " + status + " (" + f.note + ")";
      const val = el("div", "dh-fresh-val", status);
      row.appendChild(lab);
      row.appendChild(track);
      row.appendChild(val);
      box.appendChild(row);
    });'''

if old2 not in text:
    raise SystemExit("freshness forEach block not found for replace")
text = text.replace(old2, new2, 1)
p.write_text(text, encoding="utf-8")
print("explore freshness floor OK", p.stat().st_size)
