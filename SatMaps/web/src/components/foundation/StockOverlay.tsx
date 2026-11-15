/* Stock overlay: the one door every row opens (TONIGHT, RADAR, PLANS). It hosts the existing stock drawer (chart, readings, EP / IPO specifics), so those charts live in the card, not on a screen's face.
   Esc closes and focus returns to the row that opened it. */
import { useEffect, useMemo, useState } from "react";
import { EdgeStockDrawer, useEdge } from "@/views/today/edge/EdgeDrawer";
import { loadJson } from "@/lib/fileMeta";
import type { Slice, Row } from "@/lib/todaySlice";
import { ReadBand } from "@/views/read/ReadBand";

export function StockOverlay({ sym, onClose }: { sym: string; onClose: () => void }) {
  const edge = useEdge(); const [slice, setSlice] = useState<Slice | null>(null);
  useEffect(() => { void loadJson<Slice>("today_slice.json").then(setSlice); }, []);
  const rowsBy = useMemo(() => new Map<string, Row>((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopPropagation(); onClose(); } };
    window.addEventListener("keydown", k, true);
    return () => { window.removeEventListener("keydown", k, true); prev?.focus?.(); };
  }, [onClose]);
  /* clean look (15 Nov 2026): tonight's read band (playbook, market state, tier, why, plan from poly_read.json) on top of the card; the classic card is unchanged */
  const clean = typeof document !== "undefined" && document.documentElement.dataset.look === "clean";
  return (
    <div className="np-scrim" onClick={onClose}>
      <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={sym} onClick={(e) => e.stopPropagation()}>
        {clean && <ReadBand sym={sym} />}
        {edge && slice ? <EdgeStockDrawer sym={sym} r={rowsBy.get(sym)} e={edge.stocks[sym]} edge={edge} rowsBy={rowsBy} onGroup={() => undefined} onClose={onClose} legacy={<div className="sm-empty">The previous panel is in LAB.</div>} /> : <div className="sm-empty" aria-busy="true">Loading {sym}…</div>}
      </div>
    </div>
  );
}
