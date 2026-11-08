/* The stock drawer host used by COMMAND, RADAR and LAB: scrim + EdgeStockDrawer, no per-screen copy. */
import { useMemo } from "react";
import { EdgeStockDrawer, useEdge } from "@/views/today/edge/EdgeDrawer";
import type { Row, Slice } from "@/lib/todaySlice";

export function StockPanel({ sym, slice, onClose }: { sym: string | null; slice: Slice | null; onClose: () => void }) {
  const edge = useEdge();
  const rowsBy = useMemo(() => new Map<string, Row>((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  if (!sym || !edge || !slice) return null;
  return (
    <div className="np-scrim" onClick={onClose}>
      <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={sym} onClick={(e) => e.stopPropagation()}>
        <EdgeStockDrawer sym={sym} r={rowsBy.get(sym)} e={edge.stocks[sym]} edge={edge} rowsBy={rowsBy} onClose={onClose} onGroup={() => undefined} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />
      </div>
    </div>
  );
}
