/* C4 (UAR section C): the row spark. One 90x28 mark per snipe row = the last 20 closes as an ink hairline, with a glyph drawn on each day the big players showed up:
   delivery delivery well above its usual (dvz >= 2), ▲ the close lifted into the late session (late strength >= 0.5 ADR), ■ closed in the top 15% of the day's range (dcr >= 0.85).
   Static (no motion), ink only (blue is reserved for ACT). Data: footprint/<SYM>.json strip (d, ret, dcr, dvz, ls); the close path is rebuilt from the daily returns, rebased to 100,
   so it shows shape and not price. When a stock has no strip, or the strip has no returns, the cell says so instead of drawing nothing. */
import { useFootprint } from "../today/edge/footprint";
import type { FpDay } from "@/components/visual/FootprintStrip";

type Day = FpDay & { ret?: number | null; dcr?: number | null };
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dmon = (d: string) => `${Number(d.slice(8, 10))} ${MON[Number(d.slice(5, 7)) - 1]}`;
export const GLYPH = { delivery: "delivery", lift: "▲", close: "■" } as const;

export function sparkEvents(S: Day[]): { i: number; d: string; g: (keyof typeof GLYPH)[] }[] {
  return S.map((x, i) => ({ i, d: x.d, g: [x.dvz != null && x.dvz >= 2 ? "delivery" : null, x.ls != null && x.ls >= 0.5 ? "lift" : null, x.dcr != null && x.dcr >= 0.85 ? "close" : null].filter((v): v is keyof typeof GLYPH => v != null) })).filter((e) => e.g.length > 0);
}
export function closePath(S: Day[]): number[] | null {
  if (S.length < 2 || S.some((x) => x.ret == null)) return null;
  const out = [100]; for (let i = 1; i < S.length; i++) out.push(out[i - 1]! * (1 + (S[i]!.ret as number) / 100)); return out;
}

export function RowSpark({ sym, w = 90, h = 28 }: { sym: string; w?: number; h?: number }) {
  const st = useFootprint(sym);
  if (st.status !== "ok") return <span className="cm-na" title={st.status === "loading" ? "Loading the 20-day strip" : `No 20-day footprint strip for ${sym}`}>{st.status === "loading" ? "…" : "–"}</span>;
  const S = (st.fp.strip as Day[]).slice(-20), P = closePath(S), ev = sparkEvents(S), n = S.length;
  if (!P) return <span className="cm-na" title={`${sym}: the strip has no daily returns, so no 20-day close line`}>–</span>;
  const lo = Math.min(...P), hi = Math.max(...P), X = (i: number) => 3 + (i / (n - 1)) * (w - 8), Y = (v: number) => h - 3 - ((v - lo) / (hi - lo || 1)) * (h - 14);
  const tip = `${sym}, last ${n} sessions (shape of the close, not the price). ${ev.length ? ev.map((e) => `${dmon(e.d)}: ${e.g.map((g) => `${GLYPH[g]} ${g === "delivery" ? "delivery well above its usual" : g === "lift" ? "bought into the close" : "closed near the high"}`).join(", ")}`).join("; ") : "No day stood out."} delivery delivery · ▲ close lift · ■ closed in the top of its range.`;
  return (
    <svg className="cm-rspark" width={w} height={h} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={tip}>
      <title>{tip}</title>
      <path d={P.map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join(" ")} fill="none" stroke="var(--text)" strokeWidth="1.2" />
      <circle cx={X(n - 1)} cy={Y(P[n - 1]!)} r="2.4" fill="var(--text)" />
      {ev.map((e) => e.g.map((g, k) => {
        const x = X(e.i), y = Math.max(4, Y(P[e.i]!) - 6 - k * 6);
        return g === "delivery" ? <text key={e.i + g} x={x} y={y} fontSize="12" textAnchor="middle">D</text>
          : g === "lift" ? <path key={e.i + g} d={`M${x},${y - 3.4} L${x + 3.4},${y + 2.8} L${x - 3.4},${y + 2.8} Z`} fill="var(--card)" stroke="var(--text)" strokeWidth="1.1" />
          : <rect key={e.i + g} x={x - 2.8} y={y - 2.8} width="5.6" height="5.6" fill="var(--text)" opacity=".55" />;
      }))}
    </svg>
  );
}
