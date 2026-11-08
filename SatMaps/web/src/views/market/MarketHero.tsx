/* W7-L MARKET layman layer: plain top line, health gauge (+ ghost needle 5 sessions ago), 60-day up/down colour strip, and plain tile sentences.
   Every figure comes from monitor.json (hist / bands / kpis / verdict); the wording thresholds are explained in the hovers. */
import type { ReactNode } from "react";
import { breadthSentence } from "@/lib/plain";
import { ChartCard, MON3 } from "@/components/lieflat/core";
import { F11TickGauge } from "@/components/lieflat/F11TickGauge";
import { L3BarcodeLollipop, type L3Day } from "@/components/lieflat/L3BarcodeLollipop";

/* Words for a reading against its own history (percentile since 2016 -> plain words). */
export function vsNormal(pct: number | null | undefined): string {
  if (pct == null) return "no history to compare";
  if (pct <= 15) return "much weaker than usual";
  if (pct <= 35) return "weaker than usual";
  if (pct < 65) return "about normal";
  if (pct < 85) return "stronger than usual";
  return "much stronger than usual";
}

export const HEADLINE: Record<string, { head: string; todo: string }> = {
  ATTACK: { head: "Good time to buy. Most stocks are rising.", todo: "Buy the strongest breakouts at normal size." },
  SELECTIVE: { head: "Be picky. Only the strongest stocks are working.", todo: "Buy only the best stocks, at normal size." },
  DEFENSIVE: { head: "Be careful. Half the market is weak.", todo: "Buy small, and only the very best stocks." },
  "STAND ASIDE": { head: "Not a good time to buy. Most stocks are weak.", todo: "Wait for the market to steady before buying." },
};

/* Market health = share of liquid stocks above their 50-day average. lieflat F11 Tick Gauge (basics-gallery C7): one tick = one percent, inked up to today, hollow bead = 5 sessions ago.
   The zone words (weak / mixed / strong) sit on the dial; there is no red / amber / green. */
export function HealthGauge({ now, ago, typical }: { now: number | null; ago: number | null; typical: number | null }) {
  if (now == null) return <div className="mk-na">Market health is not measured.</div>;
  return (
    <ChartCard id="F11" flush title={`${Math.round(now)} in 100 stocks are in an uptrend`} sub={`one tick = one percent · hollow bead = 5 sessions ago${ago != null ? ` (${Math.round(ago)})` : ""}`} src="Tick gauge · NSE end-of-day breadth">
      <F11TickGauge value={now} ghost={ago} ghostTitle={ago != null ? `5 sessions ago: ${Math.round(ago)} in 100` : undefined} center={String(Math.round(now))} sub="IN 100" r={92}
        marks={[{ v: 40 }, { v: 60 }, { v: 20, label: "WEAK" }, { v: 50, label: "MIXED" }, { v: 80, label: "STRONG" }]} label={`Market health: ${Math.round(now)} in 100 stocks are in an uptrend`}
        title={`Market health = share of liquid stocks above their 50-day average. Weak under 40, mixed 40-60, strong above 60.${typical != null ? ` ${Math.round(typical)} = usual on a wider stock list.` : ""}`} />
    </ChartCard>
  );
}

/* 60 sessions of breadth: lieflat L3 Barcode Lollipop, diverging. Position above / below the zero line says more stocks rose / fell, so no red or green is needed; today is the blue dot. */
export function DayStrip({ d, adv, dec }: { d: string[]; adv: (number | null)[]; dec: (number | null)[] }) {
  const N = Math.min(60, d.length), s0 = d.length - N;
  const days: L3Day[] = Array.from({ length: N }, (_, i) => {
    const a = adv[s0 + i] ?? 0, b = dec[s0 + i] ?? 0, t = a + b || 1, v = (a - b) / t;
    return { d: d[s0 + i]!, v, cls: i === N - 1 ? 0 : 2, label: `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(Math.round(v * 100))}%`, title: `${d[s0 + i]}: ${a} rose, ${b} fell (${v >= 0 ? "▲" : "▼"} ${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(Math.round(v * 100))}% net)` };
  });
  const up = days.filter((x) => (x.v ?? 0) > 0).length;
  const lab = (x: string) => `${Number(x.slice(8))} ${MON3[Number(x.slice(5, 7)) - 1]}`;
  return (
    <ChartCard id="L3" flush title={`${up} of the last ${N} sessions had more risers than fallers`} sub="one lollipop = one session · above the line = more stocks rose, below = more fell · ink = today" src="Barcode lollipop · NSE end-of-day breadth">
      <L3BarcodeLollipop days={days.map((x, i) => ({ ...x, label: i === 0 || i === N - 1 ? undefined : x.label }))} base={0} domain={[-1, 1]} h={86} marginL={2} marginR={2} peaks={2} ariaLabel={`Last ${N} sessions: ${up} had more stocks rising than falling`} fmt={(v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(Math.round(v * 100))}%`} />
      <div className="mk-hcap">{lab(d[s0]!)} to {lab(d[d.length - 1]!)}</div>
    </ChartCard>
  );
}

export interface PlainTile { label: string; line: ReactNode; tip: string }
type Last = (a: (number | null)[]) => number | null | undefined;
const f0 = (v: number | null | undefined) => (v == null ? "–" : String(Math.round(v)));
/* One plain label + one plain sentence per key number (see W7 spec 9.1). */
export function plainTile(k: { k: string; v: number | null; pct: number | null }, H: Record<string, (number | null)[]>, typicalA50: number | null, last: Last): PlainTile {
  const w = vsNormal(k.pct);
  switch (k.k) {
    case "ad10": return { label: "Stocks up vs down (10 days)", line: `${(k.v ?? 0) < 0 ? "More falling than rising" : "More rising than falling"}: ${w}`, tip: "Rising minus falling stocks, 10-day average" };
    case "r10": return { label: "Big up days vs big down days", line: (k.v ?? 0) >= 1 ? "More big jumps than big drops: a good sign" : "More big drops than big jumps: a bad sign", tip: "4% up ÷ 4% down, 10-day ratio" };
    case "a50": return { label: "Above the 50-day average today", line: breadthSentence(k.v), tip: `Share of the 785-name list above the 50-day average today${typicalA50 != null ? `. ${f0(typicalA50)} = usual on a wider stock list.` : ""}` };
    case "nhnl10": return { label: "Stocks at yearly highs vs lows", line: `${f0(last(H.nh!))} at highs, ${f0(last(H.nl!))} at lows`, tip: "New 52-week highs minus lows, 10-day average" };
    case "tt": return { label: "Stocks in a healthy long uptrend", line: `${f0(k.v)} in 100: ${w}`, tip: "Share passing the trend template (7 price checks)" };
    case "q25net": return { label: "Stocks up 25%+ vs down 25%+ (3 months)", line: `${f0(last(H.q25up!))} up vs ${f0(last(H.q25dn!))} down: ${(k.v ?? 0) >= 0 ? "more winners" : "more losers"}`, tip: "25% up minus 25% down in a quarter" };
    default: return { label: k.k, line: w, tip: k.k };
  }
}
