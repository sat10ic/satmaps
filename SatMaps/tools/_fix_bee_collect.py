from pathlib import Path
app = Path("ui/js/app.js")
txt = app.read_text(encoding="utf-8")
old = '''function trBeeCollectDots(doc, meta, state, shownDays) {
  // Selected day only when a day is chosen; otherwise all shown-tier days (capped).
  const CAP = 500;
  const out = [];
  const days = [];
  if (meta) days.push(meta);
  else if (Array.isArray(shownDays)) {
    for (let i = 0; i < shownDays.length; i++) days.push(shownDays[i]);
  }
  let total = 0;
  for (let di = 0; di < days.length; di++) {
    const m = days[di];
    const rows = trackRows(doc, m);
    total += rows.length;
    for (let ri = 0; ri < rows.length; ri++) {
      if (out.length >= CAP) continue;
      const row = rows[ri];
      const rr = trBeeRFromRow(row, 5);
      out.push({
        id: String(row.symbol || "") + "|" + String(row.fam || "") + "|" + String(m.date || ""),
        symbol: row.symbol,
        fam: row.fam || "?",
        date: m.date,
        rPct: rr ? rr.rPct : null,
        h: rr ? rr.h : null,
        openOnly: !rr,
        basis: row.basis === true
      });
    }
  }
  return { dots: out, total: total, capped: total > CAP, cap: CAP };
}'''
new = '''function trBeeCollectDots(doc, meta, state, shownDays) {
  // Selected day only when a day is chosen; otherwise all shown-tier days (capped).
  // Prefer closed-horizon rows, then published tier, so the CAP is not wasted on
  // open-only newest-day entries when falling back across the filter.
  const CAP = 500;
  const days = [];
  if (meta) days.push(meta);
  else if (Array.isArray(shownDays)) {
    for (let i = 0; i < shownDays.length; i++) days.push(shownDays[i]);
  }
  const closed = [];
  const open = [];
  let total = 0;
  for (let di = 0; di < days.length; di++) {
    const m = days[di];
    const rows = trackRows(doc, m);
    total += rows.length;
    for (let ri = 0; ri < rows.length; ri++) {
      const row = rows[ri];
      const rr = trBeeRFromRow(row, 5);
      const dot = {
        id: String(row.symbol || "") + "|" + String(row.fam || "") + "|" + String(m.date || ""),
        symbol: row.symbol,
        fam: row.fam || "?",
        date: m.date,
        rPct: rr ? rr.rPct : null,
        h: rr ? rr.h : null,
        openOnly: !rr,
        basis: row.basis === true,
        tier: m.tier || ""
      };
      if (rr) closed.push(dot); else open.push(dot);
    }
  }
  // Published closed first, then other closed, then open.
  const rank = (d) => (d.tier === "published" ? 0 : (d.tier === "reconstructed-validated" ? 1 : 2));
  closed.sort((a, b) => rank(a) - rank(b) || String(b.date).localeCompare(String(a.date)));
  const out = closed.concat(open).slice(0, CAP);
  return { dots: out, total: total, capped: total > CAP, cap: CAP };
}'''
if old not in txt:
    raise SystemExit("collect fn not found exact")
txt = txt.replace(old, new, 1)
app.write_text(txt, encoding="utf-8")
print("collect prefer-closed ok")
