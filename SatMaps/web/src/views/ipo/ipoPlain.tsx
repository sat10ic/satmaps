/* W7-L IPO layman layer: ONE verdict per listing, and the dot-strip hero (one dot per IPO, placed by % above/below its IPO price).
   The specialist verdict (EDGE / WAIT / NO EDGE) and the shared selection status stay in the row's details and in the drawer.
   2026-11-08 overhaul: the NEW/CLASSIC toggle is gone; CLASSIC (jitter strip) moved to RetiredIpoViews.tsx. */
import type { IpoItem } from "./IpoScreen";
import { ChartCard } from "@/components/lieflat/core";
import { EmphasisStrip, type EmPt } from "@/components/viz";
import { HoverTerm } from "@/components/HoverTerm";

export type IpoVerdictKey = "near" | "rest" | "far" | "below" | "cant" | "other";
export const IPO_VERDICT: Record<IpoVerdictKey, { word: string; tip: string; rank: number }> = {
  near: { word: "Near buy point", tip: "Within 5% of its buy point (or breaking out today), above its IPO price, and liquid enough to trade.", rank: 0 },
  rest: { word: "Resting", tip: "Building a base: moving sideways after the listing run. Not near the buy point yet.", rank: 1 },
  far: { word: "Too far", tip: "No base to buy, or already well above its buy point. Wait.", rank: 2 },
  below: { word: "Below IPO price", tip: "Trades under its IPO price. Buyers from the issue are losing money.", rank: 3 },
  cant: { word: "can't buy (thin)", tip: "Trades too thinly to buy and sell in size.", rank: 4 },
  other: { word: "Not an IPO", tip: "A relisting, demerger or direct listing: the IPO rules do not apply.", rank: 5 },
};

/* ONE near-buy rule for every IPO count, chip and table on the screen: a breakout, or within 5% below the buy point. */
export function nearBuy(x: IpoItem): boolean { return x.kind === "ipo" && !!x.liq && !(x.retI != null && x.retI < 0) && (!!x.bo || (x.dist != null && x.dist >= 0 && x.dist <= 5)); }
export function ipoVerdict(x: IpoItem): IpoVerdictKey {
  if (x.kind !== "ipo") return "other";
  if (!x.liq) return "cant";
  if (x.retI != null && x.retI < 0) return "below";
  if (nearBuy(x)) return "near";
  if (x.inBase) return "rest";
  return "far";
}

export function IpoChip({ x }: { x: IpoItem }) {
  const k = ipoVerdict(x), v = IPO_VERDICT[k];
  return <span className={`ipv-chip is-${k}`} title={`${v.tip} Specialist read: ${x.v}. ${x.why}`}>{v.word}</span>;
}

export const ageWord = (x: IpoItem) => (x.age < 5 ? `listed ${x.age + 1} day${x.age ? "s" : ""} ago` : x.months >= 1 ? `listed ${x.months} month${x.months === 1 ? "" : "s"} ago` : `listed ${x.age} days ago`);

export type IpoState = "rest" | "up" | "down";
export const ipoState = (x: IpoItem): IpoState => (x.inBase ? "rest" : x.sma20 != null && x.close >= x.sma20 ? "up" : "down");
export const IPO_ROWS: [IpoState, string, string][] = [["rest", "RESTING", "building a base"], ["up", "RISING", "above its 20-day average"], ["down", "FALLING", "below its 20-day average"]];
export const IPO_AXIS = { lo: -80, hi: 200 };

/* Dot strip = lieflat emphasis strip (3.3): one dot per IPO on a shared axis (% gain or loss against the IPO price, the ink rule is the IPO price),
   one row per state, an ink dot labelled on each IPO near a buy point. Signed-log x un-crowds the core. The hover keeps the true figure. */
export function DotStrip({ L, onOpen }: { L: IpoItem[]; onOpen: (s: string) => void; session?: string }) {
  return <div className="ip-viz"><DotStripNew L={L} onOpen={onOpen} /></div>;
}

export function DotStripNew({ L, onOpen }: { L: IpoItem[]; onOpen: (s: string) => void }) {
  const P = L.filter((x) => x.kind === "ipo" && x.retI != null);
  const near = P.filter(nearBuy);
  const pts: EmPt[] = P.map((x) => {
    const isNear = nearBuy(x);
    const sg = `${x.retI! > 0 ? "▲ +" : x.retI! < 0 ? "▼ −" : ""}${Math.abs(x.retI!).toFixed(0)}%`;
    return {
      key: x.s, x: x.retI!, row: ipoState(x), emph: isNear, label: isNear ? x.s : undefined, priority: isNear ? 100 - Math.min(99, Math.abs(x.dist ?? 99)) : 0,
      title: `${x.s}: ${sg} vs IPO price${isNear ? ", near a buy point" : ""}`, onOpen: () => onOpen(x.s),
    };
  });
  const ticks = [-50, 0, 50, 100, 150, 200].map((v) => ({ v, text: v === 0 ? "0" : `${v > 0 ? "+" : "−"}${Math.abs(v)}%` }));
  return (
    <ChartCard id="G15" flush className="ip-dotcard" title={`${near.length} recent ${near.length === 1 ? "IPO is" : "IPOs are"} near a buy point`}
      src={<HoverTerm term="Emphasis strip · NSE listings · latest session" detail="Each dot is one listing in the latest NSE session. Axis: % against the IPO price, signed-log scale (fine near 0, compressed at the tails). Click a dot to open it.">Source: NSE listings, latest session</HoverTerm>}>
      <EmphasisStrip id="IP1" ariaLabel="IPOs against their IPO price" rows={IPO_ROWS.map(([k, label]) => ({ key: k, label }))} pts={pts} domain={[IPO_AXIS.lo, IPO_AXIS.hi]} transform="signedLog" ticks={ticks} rowH={26} labelW={92} labelCap={8}
        rule={{ x: 0, label: "IPO price" }} caption="Each dot is one new listing, placed by its gain since the IPO price; named dots are near a buy point." />
    </ChartCard>
  );
}
