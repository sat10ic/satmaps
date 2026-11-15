/* cluster_radar.json (web/tools/cluster_radar.py): types, loader and the plain state words shared by COMMAND and RADAR. */
import { useEffect, useState } from "react";
import { loadData } from "./freshData";

export interface RLeader { s: string; ret10?: number; chasing?: boolean; hint?: string; stretchAdr?: number }
export interface RMetrics { meanRet?: number; pctUp?: number; turnoverShareZ?: number; deliveryValueZ?: number; lateStrength?: number; lateStrengthN?: number; auctionCloseK?: number; accBreadth?: { k: number; n: number; pct: number }; distBreadth?: { k: number; n: number; pct: number }; excess?: Record<string, number> }
export interface RIlliquid { count: number; top?: { s: string; medTurnCr?: number; ret10?: number; why?: string }[]; warning?: string }
export interface RGroup { id: string; lens: string; name: string; rank: number | null; score: number; state: string | null; prevState?: string | null; n: number; nTotal: number; members: string[]; metrics: RMetrics; smallN?: boolean; leaders?: RLeader[]; illiquid?: RIlliquid | null }
export interface Radar {
  meta: { session: string; status?: string; scoreFormula?: string; rrg?: any[] };
  lenses: Record<"sub" | "industry" | "super" | "emergent", { label: string; ranked: number; groups: RGroup[] }>;
  microClusters: RGroup[]; emergentClusters?: RGroup[];
  history: { dates: string[]; groups: Record<string, { lens: string; name: string; score: (number | null)[]; rank?: (number | null)[]; state?: (string | null)[] }> };
  rrg?: any[];
}

let cache: Promise<Radar | null> | null = null;
export function useRadar(): Radar | null {
  const [R, setR] = useState<Radar | null>(null);
  useEffect(() => { cache ??= loadData<Radar>("cluster_radar.json"); /* fresh cloud copy in the clean look when newer (lib/freshData) */ cache.then(setR); }, []);
  return R;
}

export const STATE_ORDER = ["EMERGING", "ACTIVE", "COOLING", "EXIT_WATCH", "DORMANT"] as const;
export const STATE_WORD: Record<string, { word: string; cls: string; tip: string }> = {
  EMERGING: { word: "Starting to move", cls: "is-up", tip: "The group has just begun to move together on unusual money flow." },
  ACTIVE: { word: "Moving together", cls: "is-up", tip: "Stocks in this group are rising together on unusual money flow." },
  COOLING: { word: "Cooling", cls: "is-amber", tip: "The group is fading from the top of the ranking." },
  EXIT_WATCH: { word: "Losing steam", cls: "is-down", tip: "Leaders have slipped back from their recent high." },
  DORMANT: { word: "Quiet", cls: "is-quiet", tip: "Nothing unusual in this group." },
};
export const stateWord = (s: string | null | undefined) => STATE_WORD[s ?? "DORMANT"] ?? STATE_WORD.DORMANT!;
