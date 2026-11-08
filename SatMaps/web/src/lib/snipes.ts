/* Snipe payload types shared by COMMAND and the stock drawer (setups.json -> snipes). The optional flags are added by the snipe engine; every consumer renders them only when present. */
import type { Footprint } from "@/components/visual/FootprintStrip";

export interface Plan { entry: number; stop: number; riskPct: number; riskAdr: number; timeStop?: { date: string; level: number; rule: string }; maxHold?: { date: string }; room?: { firstSupplyPrice?: number | null; firstSupplyR?: number | null; openSky?: boolean | null }; optionalExit?: { oneR?: number }; size?: { shares: number; riskRupees: number; notional: number; binding?: string; basis?: string } }
export interface SnipeTrigger { status: "RECLAIMED" | "WAIT_RECLAIM" | string; price?: number | null; why?: string | null }
export interface SnipeFlags { supplyWall?: boolean | null; timeStopAboveSupply?: boolean | null; gaveItBack?: boolean | null; trigger?: SnipeTrigger | null }
/* Wave 3 display fields from snipes.py. Each is optional and every consumer renders it only when present (an older setups.json degrades silently). Shapes are read leniently. */
export interface SnipeEdgeFields { eventStatus?: string | null; eventChip?: string | { text?: string; tone?: string; tip?: string } | null; catalystWindow?: boolean | null; confluence?: { count?: number | null; present?: string[]; text?: string | null } | null; rsQuality?: string | { class?: string | null; state?: string | null; rsFp?: number | null; why?: string | null } | null }
export interface Cand extends SnipeFlags, SnipeEdgeFields { s: string; px: number; rs63: number; rs5: number; theme?: string; adrPct?: number; status: string; rank: number; reasons: string[]; warnings: string[]; hazardInfo?: string[] | null; plan?: Plan; footprint?: Footprint | null }
export interface Blocked { s: string; px: number; rs63: number; rs5: number; reasons: string[] }
export interface Snipes { status?: string; sizeMultiplier?: number; sizing?: { riskPct?: number; capital?: number; maxOpenHeatPct?: number }; candidates: Cand[]; blocked: Blocked[]; universe?: { lpQualified?: number; listed?: number; blocked?: number } }

/* What the drawer needs to judge a stock by the archetype it was opened from (leader pullback). `cand` is set for listed names, `blocked` for names the engine refused. */
export interface LpContext { s: string; cand?: Cand; blocked?: Blocked }

/* The three leader-pullback gates (snipes.py lp_post_flush): RS63 >= 70, RS5 <= 50, close above a rising 50-day average. */
export function lpGates(c: LpContext): { name: string; ok: boolean; value: string; why: string }[] {
  const rs63 = c.cand?.rs63 ?? c.blocked?.rs63, rs5 = c.cand?.rs5 ?? c.blocked?.rs5, reasons = c.cand?.reasons ?? c.blocked?.reasons ?? [];
  const failed = (re: RegExp) => reasons.some((r) => re.test(r) && /\b(fail|below|under|not|needs|blocked|no )/i.test(r));
  return [
    { name: "STRONG LEADER", ok: rs63 != null && rs63 >= 70, value: rs63 == null ? "–" : `RS63 ${Math.round(rs63)} of 100`, why: "3-month strength at or above 70" },
    { name: "DIPPED", ok: rs5 != null && rs5 <= 50, value: rs5 == null ? "–" : `RS5 ${Math.round(rs5)} of 100`, why: "5-day strength at or below 50: it has pulled back" },
    { name: "TREND INTACT", ok: !!c.cand || !failed(/50-day|sma50/i), value: c.cand ? "above a rising 50-day" : "see reasons", why: "close above a rising 50-day average" },
  ];
}
