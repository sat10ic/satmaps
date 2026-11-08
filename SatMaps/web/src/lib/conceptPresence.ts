/* Concept 4 adapter (COMMAND unusual-buying wheel): presence.json rows, the PRESENCE decision record for each name (call word, lifecycle, maturity)
   and the industry of each name from today_slice.json. The call word follows the rule the table uses: Ready to buy only when the decision record
   says actionable and it is not CONTRADICTED; distribution or noise rows are Avoid for now; everything else is Watch. */
import { useMemo } from "react";
import { useJsonOnce } from "@/components/viz/dataOnce";
import type { Presence, PresRow } from "./presence";
import type { DecisionRow } from "./decisions";
import type { TodayIn } from "./conceptConstellation";
import { isAct } from "./glossary";
import { unusualBuying, readyUntested } from "./plain";

export type Call = "BUY" | "READY, UNTESTED" | "WATCH" | "AVOID";
export type WheelTier = "IGNITED" | "PRESENT" | "BUILDING" | "NOISE" | string;

export interface WheelItem {
  s: string; ind: string; tier: WheelTier; score: number; rank: number | null; foot: string | null; dir: string | null;
  ret: number | null; adr: number | null; exc: number | null; mdv: number | null; plain: string; catalyst: string | null;
  dims: Record<string, number> | null; life: string | null; maturity: string | null; actionable: boolean;
  entry: number | null; stop: number | null; call: Call; avoid: boolean; strong: boolean;
}
export interface WheelModel {
  session: string | null; items: WheelItem[]; all: WheelItem[];
  ready: number; ignited: number; present: number; building: number; selling: number;
  noIndustry: number; missing: string[];
}

export const isAvoid = (tier: string | null | undefined, foot: string | null | undefined) => foot === "DISTRIBUTION" || tier === "NOISE";
export const isStrong = unusualBuying;

export type WheelState = "loading" | "error" | "ready";
/* the wheel's three states: a failed or erroring input is an error (E1 calm state), a pending input is loading, a loaded input is ready */
export function wheelState(i: { P: unknown | null; failed: boolean; err: string | null; model: WheelModel | null }): WheelState {
  if (i.failed || i.err) return "error";
  if (!i.P || !i.model) return "loading";
  return "ready";
}

export function callOf(actionable: boolean, maturity: string | null, avoid: boolean, lifecycle?: string | null, stale = false): Call {
  if (avoid) return "AVOID";
  if (isAct({ actionable, maturity: maturity ?? "", lifecycle: lifecycle ?? "", stale })) return "BUY";
  return readyUntested(lifecycle,maturity,stale) ? "READY, UNTESTED" : "WATCH";
}

type DrLike = Pick<DecisionRow, "actionable" | "maturity" | "lifecycle_state"> | undefined;

export function buildWheel(P: Presence, dr: (s: string) => DrLike, indOf: Map<string, string | null>, showBuilding = true, stale = false): WheelModel {
  const all: WheelItem[] = P.rows.map((p: PresRow) => {
    const d = dr(p.s);
    const avoid = isAvoid(p.tier, p.footprintClass ?? null);
    const actionable = d?.actionable?.value === true;
    const maturity = d?.maturity ?? null;
    /* the six dimension scores (V A G C F P) are written as `dimensions` in presence.json; dim_scores is the same block under its older name */
    const dims = ((p as PresRow & { dimensions?: Record<string, number> | null }).dimensions ?? p.dim_scores ?? null) as Record<string, number> | null;
    return {
      s: p.s, ind: indOf.get(p.s) ?? "", tier: p.tier, score: p.score, rank: p.rank ?? null, foot: p.footprintClass ?? null, dir: p.direction ?? null,
      ret: p.retPct ?? null, adr: p.adrPct ?? null, exc: p.exceptionCount ?? null, mdv: p.mdvtCr ?? null, plain: p.plain ?? "",
      catalyst: p.parts?.catalystWindow ?? null, dims, life: d?.lifecycle_state ?? null, maturity, actionable,
      entry: p.entry?.level ?? null, stop: p.stop?.level ?? null,
      call: callOf(actionable, maturity, avoid, d?.lifecycle_state, stale || (d as { stale?: boolean } | undefined)?.stale), avoid, strong: isStrong(p.tier),
    };
  });
  const noIndustry = all.filter((x) => !x.ind).length;
  const items = all.filter((x) => !!x.ind && (showBuilding || x.tier !== "BUILDING"));
  const missing: string[] = [];
  if (noIndustry) missing.push(`industry missing for ${noIndustry} names (today_slice rows[].ind)`);
  const nb = P.counts?.BUILDING ?? all.filter((x) => x.tier === "BUILDING").length;
  if (!showBuilding && nb) missing.push(`${nb} building names hidden until "+ Building" is switched on`);
  if (!all.some((x) => x.life != null)) missing.push("decision records: missing (decisions.json PRESENCE lane)");
  return {
    session: P.session ?? null, items, all,
    ready: all.filter((x) => x.call === "BUY").length,
    ignited: all.filter((x) => x.tier === "IGNITED").length,
    present: all.filter((x) => x.tier === "PRESENT").length,
    building: all.filter((x) => x.tier === "BUILDING").length,
    selling: all.filter((x) => x.avoid).length,
    noIndustry, missing,
  };
}

/* the wheel's own data: presence.json for the rows, today_slice for industries. drFor is the decision lookup COMMAND already has. */
export function useWheel(P: Presence | null, drFor: (s: string) => DrLike, showBuilding: boolean, stale = false): { model: WheelModel | null; err: string | null } {
  const { data, err } = useJsonOnce<TodayIn>("/data/today_slice.json");
  const indOf = useMemo(() => new Map((data?.rows ?? []).map((r) => [r.s, r.ind ?? null] as const)), [data]);
  const model = useMemo(() => (P ? buildWheel(P, drFor, indOf, showBuilding, stale) : null), [P, drFor, indOf, showBuilding, stale]);
  return { model, err: err ?? null };
}
