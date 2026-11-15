/* CARD_UP_DOWN_BASE_LABEL (16 Nov 2026): the up-base / down-base label on the stock card's weekly pane, with its date.
   Source: stock_axes.json rows[sym].base (web/tools/build_stock_axes.py); structure.json, which the build-graph acceptance names, carries
   no UP_BASE / DOWN_BASE label in this copy. Clean look only (the classic card is unchanged). A stock outside stock_axes.json shows nothing;
   a stock without a current and a previous weekly base says so. */
import { useEffect, useState } from "react";
import { loadJson } from "@/lib/fileMeta";
import { dShort } from "./dates";

interface Ax { _meta?: { session?: string }; rows?: Record<string, { base?: { label?: string | null; detail?: string | null } } | undefined> }
const W: Record<string, string> = { UP_BASE: "up-base", DOWN_BASE: "down-base" };
export const isCleanLook = () => typeof document !== "undefined" && document.documentElement?.dataset?.look === "clean";
export function WeeklyBaseLabel({ sym, el = "SC-WBASE" }: { sym: string; el?: string }) {
  const [A, setA] = useState<Ax | null | undefined>(undefined);
  useEffect(() => { let live = true; void loadJson<Ax>("stock_axes.json").then((j) => { if (live) setA(j && typeof j === "object" ? j : null); }); return () => { live = false; }; }, []);
  const r = A?.rows?.[sym];
  if (!A || !r) return null;
  const lab = r.base?.label ?? null, w = lab ? W[lab] ?? lab.toLowerCase().replace(/_/g, "-") : null, d = A._meta?.session;
  return (
    <span className="fz-wbase" data-el={el} data-sym={sym} data-label={lab ?? ""} data-date={d ?? ""}
      title={lab === "UP_BASE" ? "This weekly base is higher than the last one (stock_axes.json)." : lab ? `This weekly base is lower than the last one${r.base?.detail ? ` (${r.base.detail.toLowerCase().replace(/_/g, " ")})` : ""} (stock_axes.json).` : "No current and previous weekly base to compare (stock_axes.json)."}>
      <b>{w ?? "no base pair"}</b><em>weekly · {dShort(d)}</em>
    </span>);
}
