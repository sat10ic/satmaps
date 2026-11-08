/* Plain wording for the W3 regime, the live edge and the size brake. One place, so COMMAND, MARKET, TODAY and the RegimeClock say the same thing.
   Expert numbers belong in hovers; these strings are the layman line. */
import { face } from "./glossary";
export interface RegimeLike { state?: string; daysSinceFlush?: number | null; idx3Pct?: number | null; flushCutPct?: number | null; lastFlush?: string | null; context?: { breadthAbove50Pct?: number | null } | null }
export interface BrakeLike { active?: boolean; strikeMultiplier?: number; reason?: string; window?: number; minTrades?: number; minSessions?: number; sessions?: number; n?: number; meanR?: number;
  /* the newer ledger summary, only when it disagrees with the brake that sized the cards */
  newer?: { active?: boolean; meanR?: number; sessions?: number; asof?: string | null; reason?: string } }

/* The brake that SIZED tonight's cards is setups.json snipes.brake. snipe_ledger_summary.json is the ledger after this run; when the two disagree the sized brake stays and the newer one goes in the hover. */
export function brakeDiffers(a: BrakeLike | null | undefined, b: BrakeLike | null | undefined): boolean {
  if (!a || !b) return false;
  return (a.active ?? null) !== (b.active ?? null) || (a.strikeMultiplier ?? 1) !== (b.strikeMultiplier ?? 1) || (a.meanR ?? null) !== (b.meanR ?? null);
}
export function withNewer(sized: BrakeLike | null | undefined, ledger: BrakeLike | null | undefined, asof?: string | null): BrakeLike | null {
  if (!sized) return ledger ?? null;
  if (!brakeDiffers(sized, ledger)) return sized;
  return { ...sized, newer: { active: ledger!.active, meanR: ledger!.meanR, sessions: ledger!.sessions, asof: asof ?? null, reason: ledger!.reason } };
}
export function brakeNote(b: BrakeLike | null | undefined): string | null {
  if (!b?.newer) return null;
  const nw = b.newer;
  return `Sized tonight from setups.json (the brake the cards used). A newer ledger summary${nw.asof ? ` (${nw.asof})` : ""} reads ${nw.active ? "ON" : "OFF"}, ${fmtR(nw.meanR)} over ${nw.sessions ?? "?"} sessions.`;
}
export interface LedgerCutLike { n: number; meanR: number | null; medianR?: number | null; winPct?: number | null; ci95?: [number, number] | null }
export interface LedgerLike { byState?: Record<string, { last20?: LedgerCutLike; last40?: LedgerCutLike; all?: LedgerCutLike }>; curve?: Record<string, [string, number, number][]> }

export const fmtR = (v: number | null | undefined, nd = 2) => (v == null ? "–" : `${v < 0 ? "−" : "+"}${Math.abs(v).toFixed(nd)}R`);
/** Reasons from the W3 snipe engine are not the PE router's market state. */
export const labelW3Reason = (reason: string): string => /^(FLUSH|STRIKE|RECOVERY|NORMAL):/.test(reason) ? `Legacy W3 dip-buy state — ${reason}` : reason;
const days = (d: number | null | undefined) => `${d ?? "?"} day${d === 1 ? "" : "s"}`;

/* The ledger state that matters for today's decision: the strike window is when the tested buys happen. */
export function edgeStateOf(state: string | undefined): string { return state === "FLUSH" || state === "STRIKE" ? "STRIKE" : state === "RECOVERY" ? "RECOVERY" : "NORMAL"; }

/* ONE source for the size words on every screen (TOP BAND, TONIGHT, MARKET, COMMAND). mult = setups.json snipes.sizeMultiplier, the engine's total (it already folds the brake in on STRIKE days); brake = snipes.brake for the reason. */
export function sizeWords(mult: number | null | undefined, brake?: BrakeLike | null): { face: string; hover: string; ratio: string } {
  if (mult == null || !Number.isFinite(mult)) return { face: "Size guidance unavailable", hover: "The engine did not publish a size multiplier (setups.json snipes.sizeMultiplier).", ratio: "" };
  const ratio = `×${mult}`;
  const amount = ({ 1: "Full size tonight", 0.5: "Half size tonight", 0.25: "Quarter size tonight", 0: "No new buys tonight" } as Record<number,string>)[mult] ?? `${mult} times normal size tonight`;
  const cause = mult <= 0 ? (brake?.active ? "brake on" : "new entries blocked") : mult >= 1 ? "engine allows normal size" : brake?.active ? `brake on (last ${brake.n ?? brake.window ?? 40} dip-buys lost)` : "not a strike day";
  return { face: `${amount}: ${cause}`, hover: `Engine multiplier ${ratio}. ${brake?.reason ?? ""} ${brakeLine(brake) ?? ""}`.trim(), ratio };
}

export function brakeLine(b: BrakeLike | null | undefined): string | null {
  if (!b || b.active == null) return null;
  const mult = b.strikeMultiplier ?? 1;
  const size = mult <= 0 ? "no new size" : mult < 1 ? (mult === 0.5 ? "size is halved" : `size is cut to ×${mult}`) : "full size";
  if (!b.active && b.sessions != null && b.minSessions != null && b.sessions < b.minSessions) {
    return `Not enough sessions to judge the size brake yet (${b.sessions} of ${b.minSessions} needed), so full size`;
  }
  return b.active
    ? `Recent snipes have lost (${fmtR(b.meanR)} avg over ${b.n ?? b.window ?? "?"}), so ${size}`
    : "Recent snipes are holding up, so full size";
}

const PHASE_NAME: Record<string, string> = { STRIKE: "bounce window", RECOVERY: "recovering", NORMAL: "normal" };
export function edgeLine(state: string | undefined, ledger: LedgerLike | null | undefined): string | null {
  const c = ledger?.byState?.[edgeStateOf(state)]?.last40;
  if (!c || !c.n) return null;
  return `Legacy dip-buy model: last ${c.n} ${PHASE_NAME[edgeStateOf(state)] ?? "phase"} buys: ${fmtR(c.meanR)} average${c.winPct != null ? `, ${Math.round(c.winPct)} in 100 won` : ""}`;
}

export interface RegimeSay { head: string; state: string; todo: string; short: string }
export function regimeSay(r: RegimeLike | null | undefined, brake?: BrakeLike | null, ledger?: LedgerLike | null): RegimeSay | null {
  if (!r?.state || r.state === "UNKNOWN") return null;
  const d = r.daysSinceFlush ?? null;
  const drop = r.idx3Pct != null ? `${Math.abs(r.idx3Pct).toFixed(1)}%` : null;
  const bl = brake?.active ? " (recent results for this have been weak, so size is halved)" : "";
  switch (r.state) {
    case "FLUSH":
      return { state: `Sharp sell-off: the market fell ${drop ?? "hard"} in 3 days (a flush)`, head: "Sharp sell-off today. Don't buy into it.",
        todo: `The next 1–2 days are the window to look for strong stocks that dipped${bl}.`, short: "Sharp sell-off: don't buy into it today" };
    case "STRIKE":
      return { state: `${days(d)} after a flush: historically the best time to buy strong stocks that dipped`, head: `${face("STRIKE")}: strong stocks that dipped.`,
        todo: `Historically the best time to buy strong stocks that dipped${bl}.`, short: `${face("STRIKE")}: strong stocks that dipped` };
    case "RECOVERY": {
      const rc = ledger?.byState?.RECOVERY?.last20;
      const weak = rc && rc.n >= 10 && (rc.meanR ?? 0) < 0 ? " Recent buys in this phase lost money." : "";
      return { state: `Day ${d ?? "?"} after a flush: the rebound is under way`, head: "Rebound under way.", todo: `Be selective: strong stocks that dipped only.${weak}`, short: "Rebound under way: be selective" };
    }
    case "NORMAL":
      return { state: "No sell-off in the last 10 sessions", head: "No sell-off now: nothing special to act on.", todo: "This edge works after a flush. Wait for the next one.", short: "No sell-off now" };
    default:
      return null;
  }
}
