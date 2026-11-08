/* LAB > Retired for the CARDS (overhaul v2, 8 Nov 2026, Opus): the v1 stock card in full for any name (the five PASS/FAIL tiles,
   the verdict stamp, trend template, base, RS line, momentum burst, the "Where is the edge?" chart) and the v1 five-check strip of any theme.
   The stock card face (StockCardV2) shows these only as one tick row with hovers; here they render unchanged (same components, same data). */
import { useEffect, useMemo, useState } from "react";
import type { Row, Slice } from "@/lib/todaySlice";
import { EdgeStockDrawer, Strip, useEdge } from "./EdgeDrawer";

export function RetiredCardViews() {
  const [open, setOpen] = useState(false);
  return <details className="cm-card lb-retired" data-el="RETIRED-CARDS" onToggle={(e) => setOpen(e.currentTarget.open)}>
    <summary>Retired stock and theme card panels · moved 8 Nov 2026</summary>
    {open && <RetiredCardContent />}
  </details>;
}

function RetiredCardContent() {
  const edge = useEdge();
  const [slice, setSlice] = useState<Slice | null>(null);
  const [sym, setSym] = useState("PTCIL");
  const [theme, setTheme] = useState("Castings & Forgings");
  useEffect(() => { fetch("/data/today_slice.json").then((r) => (r.ok ? r.json() : null)).then(setSlice).catch(() => setSlice(null)); }, []);
  const rowsBy = useMemo(() => new Map((slice?.rows ?? []).map((r: Row) => [r.s, r])), [slice]);
  if (!edge || !slice) return <p>Loading the retired card panels…</p>;
  const t = edge.themes[theme];
  return (
    <div className="lb-retired-cards">
      <p><label>Stock <input className="sm-input" value={sym} onChange={(e) => setSym(e.target.value.toUpperCase().trim())} aria-label="Stock symbol" /></label>{" "}
        <label>Theme <input className="sm-input" value={theme} onChange={(e) => setTheme(e.target.value)} aria-label="Theme name" /></label></p>
      <h3>v1 stock card (five tiles, verdict stamp, trend template, base, RS line, momentum burst, edge chart)</h3>
      {edge.stocks[sym] ? <EdgeStockDrawer sym={sym} r={rowsBy.get(sym)} e={edge.stocks[sym]} edge={edge} rowsBy={rowsBy} onGroup={setTheme} onClose={() => undefined} legacy={<div className="sm-empty">Retired view.</div>} />
        : <p>No edge data for {sym}.</p>}
      <h3>v1 theme checks: {theme}</h3>
      {t ? <Strip checks={t.checks} viz={t.checks.map(() => null)} why={t.checks.map(([n]) => n)} /> : <p>No edge signals for {theme}.</p>}
    </div>
  );
}
