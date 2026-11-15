/* Drawer, Layer 2: "Stock character", how THIS stock usually behaves, in plain words. Source: public/data/features.json (web/tools/features.py), all UNTESTED (no backtest, provisional cut-offs).
   Answers: act / hold / exit, is it the kind of stock that holds up, runs a week, fails breakouts, dries up on dips. One tick row or one bullet per answer, the number stays in the sentence.
   Source skills: ~/.claude/skills/lieflat-charts (F5 Tick Rows inline: one tick = one honest unit, named in the sentence) and ~/.claude/skills/visualization-builder
   (state the finding in the label, not the variable name; the normal band is shaded so a value reads without a legend). */
import { useEffect, useState, type ReactNode } from "react";
import { loadData } from "@/lib/freshData";
import { TickInline } from "@/components/lieflat/F5TickRows";
import { UntestedBadge } from "@/components/evidence/UntestedBadge";
import { Bullet } from "./EdgeDrawer";

export interface StockFeat {
  ddr20Excess: number | null; ddr20Days: number | null; wickNoise: number | null; pullbackOnly: boolean | null; pullbackVdu: number | null; vduOk: boolean | null; pullbackRedDays: number | null;
  pocketPivot: boolean | null; pocketPivot20: number | null; medianBurstDays: number | null; burstRuns: number | null; roundTripRate: number | null; roundTripBreakouts: number | null; roundTrips: number | null;
}
interface FeatData { session?: string; status?: string; stocks: Record<string, StockFeat> }
let cache: Promise<FeatData | null> | null = null;
export function useFeatures(): FeatData | null | undefined {
  const [d, setD] = useState<FeatData | null | undefined>(undefined);
  useEffect(() => { cache ??= loadData<FeatData>("features.json"); /* fresh cloud copy in the clean look when newer (lib/freshData) */ let live = true; void cache.then((x) => live && setD(x)); return () => { live = false; }; }, []);
  return d;
}

const sg = (v: number, d = 2) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`;
function Row({ q, a, tone, tip, viz }: { q: string; a: string; tone?: "yes" | "no"; tip: string; viz?: ReactNode }) {
  return (
    <div className="sc-row" title={tip}>
      <span className="sc-q">{q}</span>
      <span className={"sc-a" + (tone ? " is-" + tone : "")}>{tone === "yes" ? "✓ " : tone === "no" ? "✗ " : "– "}{a}</span>
      <span className="sc-v">{viz}</span>
    </div>
  );
}

/* red-day bar: how many percentage points the stock beat (right of the line) or lagged (left) the market on the market's red days */
function RedDayBar({ v }: { v: number }) {
  const W = 200, c = W / 2, w = Math.min(c - 4, Math.abs(v) * 26);
  return (
    <svg width={W} height="22" viewBox={`0 0 ${W} 22`} role="img" aria-label={`${sg(v)} percentage points against the market on red days`}>
      <title>{`${sg(v)} percentage points against the market on its red days`}</title>
      <rect x="2" y="9" width={W - 4} height="4" fill="var(--sunken)" />
      <rect x={v >= 0 ? c : c - w} y="6" width={Math.max(2, w)} height="10" fill={v >= 0 ? "var(--text)" : "url(#sc-hatch)"} stroke="var(--text)" strokeWidth="1" />
      <defs><pattern id="sc-hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="4" height="4" fill="var(--card)" /><line x1="0" y1="0" x2="0" y2="4" stroke="var(--text)" strokeWidth="2" /></pattern></defs>
      <line x1={c} x2={c} y1="2" y2="20" stroke="var(--text)" strokeWidth="2" />
    </svg>
  );
}

export function StockCharacter({ sym }: { sym: string }) {
  const F = useFeatures(); const f = F?.stocks[sym];
  if (F === undefined) return <div className="ed-empty" aria-busy="true">Loading…</div>;
  if (!f) return <div className="ed-empty">No stock-character data for {sym}{F ? ": it is not in the liquid-stock panel yet (too new or too thin)." : ": features.json did not load."}</div>;
  const ex = f.ddr20Excess, exDays = f.ddr20Days ?? 0, burst = f.medianBurstDays, rtN = f.roundTripBreakouts ?? 0, rt = f.roundTrips ?? 0;
  const redTone = ex == null || exDays < 5 ? undefined : ex >= 0.1 ? "yes" : ex <= -0.1 ? "no" : undefined;
  return (
    <div className="sc-block">
      <div className="sc-h"><UntestedBadge tip={F?.status ?? "Untested: no backtest, provisional cut-offs."} /><span>as of {F?.session ?? "?"} · plain words, the numbers are in the hovers</span></div>
      <Row q="Holds up on red market days" tone={redTone}
        a={ex == null || exDays < 5 ? "not enough red market days yet (needs 5)" : `${ex >= 0.1 ? "yes" : ex <= -0.1 ? "no" : "about the same as the market"} (${sg(ex)}% vs market on ${exDays} red days)`}
        tip="On the recent market-down days (market median under -0.5%), the stock's average return minus the market's, in percentage points. Untested." viz={ex != null && exDays >= 5 ? <RedDayBar v={ex} /> : undefined} />
      <Row q="Usual burst lasts" a={burst != null ? `${burst} days (from ${f.burstRuns ?? "?"} past bursts)` : "too few past bursts to say (needs 3)"}
        tip="Median length of this stock's past runs: closes above a rising 10-day average that end on a 20-day closing high, over 250 sessions. Use it to size how long to hold. Untested." viz={burst != null ? <TickInline value={burst} unit={1} of={Math.max(12, Math.ceil(burst))} end={`${burst}d`} w={200} title={`Usual burst: ${burst} sessions (one tick = one session)`} /> : undefined} />
      <Row q="Breakouts that failed" tone={f.roundTripBreakouts == null || rtN < 3 ? undefined : rt === 0 ? "yes" : rt / rtN >= 0.3 ? "no" : undefined}
        a={rtN >= 3 ? `${rt} in ${rtN}` : "too few breakouts to say (needs 3)"}
        tip="Over 250 sessions, 20-day-high breakouts that ran 0.7 daily ranges and then closed under the breakout day's low within 5 sessions: the stock round-tripped. Untested." viz={rtN >= 3 ? <TickInline value={rt} unit={1} of={rtN} end={`${rt}/${rtN}`} w={200} title={`${rt} of ${rtN} breakouts round-tripped (one tick = one breakout)`} /> : undefined} />
      <Row q="Selling dried up on this pullback" tone={f.vduOk == null ? undefined : f.vduOk ? "yes" : "no"}
        a={f.vduOk == null ? "no down day in this pullback to judge" : `${f.vduOk ? "yes" : "no"} (down days traded ${f.pullbackVdu != null ? `${Math.round(f.pullbackVdu * 100)}%` : "?"} of normal volume)`}
        tip="Median volume on the down days of the current pullback against the 50-day median. Dried up means 65% of normal or less. Untested." viz={f.pullbackVdu != null ? <Bullet v={f.pullbackVdu} lo={0} hi={1.5} okLo={0} okHi={0.65} label="≤0.65×" /> : undefined} />
      <Row q="Candles are clean enough for a breakout stop" tone={f.wickNoise == null ? undefined : f.pullbackOnly ? "no" : "yes"}
        a={f.wickNoise == null ? "no reading" : f.pullbackOnly ? `no, wicks are long (noise ${f.wickNoise.toFixed(2)}): buy pullbacks, not breakout stops` : `yes (wick noise ${f.wickNoise.toFixed(2)})`}
        tip="Median of (upper wick + lower wick) over the full range on 20 bars. 0.70 or more means hair-trigger candles: a tight breakout stop gets hit. Untested." viz={f.wickNoise != null ? <Bullet v={f.wickNoise} lo={0} hi={1} okLo={0} okHi={0.7} label="<0.70" /> : undefined} />
      <Row q="Big-volume up day today" tone={f.pocketPivot == null ? undefined : f.pocketPivot ? "yes" : undefined}
        a={f.pocketPivot == null ? "no down day in the last 10 sessions to compare" : `${f.pocketPivot ? "yes" : "no"} · ${f.pocketPivot20 ?? 0} in the last 20 sessions`}
        tip="A pocket pivot: today closed up in the top 35% of its range on more volume than the biggest down day of the last 10 sessions. Untested." viz={f.pocketPivot20 != null ? <TickInline value={f.pocketPivot20} unit={1} of={20} end={`${f.pocketPivot20}/20`} w={200} title={`${f.pocketPivot20} pocket-pivot days in the last 20 sessions (one tick = one day)`} /> : undefined} />
    </div>
  );
}
