import { useEffect, useMemo, useState } from "react";
import { loadJson, type OhlcStore, type HistoryStore, type OhlcBar } from "@/lib/stores";
import { fmtNum, type Pack } from "@/lib/pack";

const CANDLE_H = 220, AXIS_X = 46, RMV_H = 90, GAP = 24;

/* Candle + strip drawing for one selected name, from the real frozen OHLC store.
   Bars = the session pack's own OHLC rows (dates may gap — sessions, not calendar).
   Strip below = the raw-RMV history with declared tight/ultra markers (display
   only, never a trigger — the desk's own rule). */
export function StockChart({ symbol, pack }: { symbol: string; pack: Pack }) {
  const [ohlc, setOhlc] = useState<OhlcStore | null>(null);
  const [hist, setHist] = useState<HistoryStore | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [hover, setHover] = useState<number | null>(null);

  useEffect(() => {
    Promise.all([
      loadJson<OhlcStore>("/data/rts_ohlc.json"),
      loadJson<HistoryStore>("/data/rts_histories.json"),
    ]).then(([o, h]) => { setOhlc(o); setHist(h); }).catch((e: unknown) => setError(e instanceof Error ? e.message : String(e)));
  }, []);

  const bars = useMemo<OhlcBar[]>(() => ohlc?.bars[symbol] ?? [], [ohlc, symbol]);
  const hs = useMemo(() => hist?.symbols[symbol], [hist, symbol]);

  const stats = useMemo(() => {
    if (!bars.length) return null;
    const hi = Math.max(...bars.map((b) => b.h));
    const lo = Math.min(...bars.map((b) => b.l));
    return { hi, lo, span: hi - lo || 1 };
  }, [bars]);

  if (error) return <p className="satmaps-hint" role="alert">Chart data unavailable: {error}</p>;
  if (!bars.length) return <p className="satmaps-hint">{hs ? `No OHLC bars for ${symbol} in the frozen store.` : `Loading candle data for ${symbol}…`}</p>;
  if (!stats) return null;

  const maxVolume = Math.max(...bars.map((b) => b.v));
  const barW = Math.min(14, Math.max(3, 700 / bars.length - 2));
  const W = AXIS_X + bars.length * (barW + 3) + 16;
  const H = CANDLE_H + GAP + RMV_H;
  const lastDate = bars[bars.length - 1]!.t;
  const rmvDates = hist?.dates ?? [];
  const lastRmv = hs?.rmv?.length ? hs.rmv[hs.rmv.length - 1]! : null;
  const packUnit = pack.units.find((u) => u.symbol === symbol);

  const y = (price: number) => 12 + (1 - (price - stats.lo) / stats.span) * (CANDLE_H - 24);

  return (
    <div>
      <svg role="img" aria-label={`${symbol} candle chart`} viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", border: "1px solid var(--border-subtle)", background: "var(--surface)" }}
        onMouseLeave={() => setHover(null)}
      >
        {/* price axis */}
        <text x={4} y={16} fontSize={11} fill="var(--text-muted)" className="satmaps-num">{fmtNum(stats.hi, 1)}</text>
        <text x={4} y={CANDLE_H - 6} fontSize={11} fill="var(--text-muted)" className="satmaps-num">{fmtNum(stats.lo, 1)}</text>
        {bars.map((b, i) => {
          const x = AXIS_X + i * (barW + 3);
          const up = b.c >= b.o;
          const color = up ? "var(--success)" : "var(--danger)";
          const cx = x + barW / 2;
          return (
            <g key={b.t + "-" + i} onMouseEnter={() => setHover(i)}>
              <line x1={cx} x2={cx} y1={y(b.h)} y2={y(b.l)} stroke={color} strokeWidth={1} />
              <rect x={cx - barW / 2} y={y(Math.max(b.o, b.c))} width={barW}
                height={Math.max(1, Math.abs(y(b.o) - y(b.c)))} fill={color} />
              {/* volume faint bar */}
              <rect x={cx - barW / 2} y={CANDLE_H - 8 * (b.v / maxVolume)} width={barW} height={8 * (b.v / maxVolume)}
                fill={color} opacity={0.18} />
            </g>
          );
        })}
        {/* last close line */}
        <line x1={AXIS_X} x2={W - 8} y1={y(bars[bars.length - 1]!.c)} y2={y(bars[bars.length - 1]!.c)}
          stroke="var(--text)" strokeDasharray="3 3" strokeWidth={1} opacity={0.7} />
        {/* hover tooltip */}
        {hover != null && bars[hover] && (() => {
          const b = bars[hover]!;
          const tx = Math.min(AXIS_X + hover * (barW + 3) + barW + 6, W - 130);
          return (
            <g>
              <rect x={tx} y={4} width={124} height={44} fill="var(--surface-raised)" stroke="var(--border)" />
              <text x={tx + 6} y={16} fontSize={11} fill="var(--foreground)" className="satmaps-num">{b.t} · O {fmtNum(b.o)} C {fmtNum(b.c)}</text>
              <text x={tx + 6} y={28} fontSize={11} fill="var(--foreground)" className="satmaps-num">H {fmtNum(b.h)} · L {fmtNum(b.l)}</text>
              <text x={tx + 6} y={40} fontSize={11} fill="var(--text-muted)" className="satmaps-num">vol {fmtNum(b.v / 1e6, 2)}M</text>
            </g>
          );
        })()}
        {/* RMV strip */}
        {hs?.rmv?.length ? (() => {
          const top = CANDLE_H + GAP;
          const lo = Math.min(...hs.rmv), hi = Math.max(...hs.rmv);
          const span = hi - lo || 1;
          const rmvY = (v: number) => top + 10 + (1 - (v - lo) / span) * (RMV_H - 20);
          const dates = rmvDates.slice(-hs.rmv.length);
          return (
            <g>
              <text x={4} y={top + 12} fontSize={11} fill="var(--text-muted)" className="satmaps-num">{fmtNum(hi, 0)}</text>
              <text x={4} y={top + RMV_H - 8} fontSize={11} fill="var(--text-muted)" className="satmaps-num">{fmtNum(lo, 0)}</text>
              <text x={AXIS_X} y={top - 6} fontSize={11} fill="var(--text-secondary)">Raw RMV tightness · higher = more contracted · display only</text>
              <polyline fill="none" stroke="var(--text)" strokeWidth={1.6}
                points={hs.rmv.map((v, i) => `${AXIS_X + (i + 0.5) * ((W - AXIS_X - 16) / hs.rmv.length)},${rmvY(v)}`).join(" ")} />
              {hs.rmv.map((v, i) => {
                const cx = AXIS_X + (i + 0.5) * ((W - AXIS_X - 16) / hs.rmv.length);
                const tight = hs.rmv_tight[i], ultra = hs.rmv_ultra[i];
                return <circle key={i} cx={cx} cy={rmvY(v)} r={ultra || tight ? 3.5 : 2}
                  fill={ultra ? "var(--danger)" : tight ? "var(--warning)" : "var(--sunken)"} />;
              })}
              <text x={AXIS_X} y={top + RMV_H + 2} fontSize={11} fill="var(--text-muted)" className="satmaps-num">
                {dates[0]} … {dates[dates.length - 1]} ({hs.rmv.length} sessions)
              </text>
            </g>
          );
        })() : null}
      </svg>
      <p className="satmaps-hint" style={{ marginTop: 6 }}>
        {bars.length} sessions through {lastDate}. {lastRmv != null ? `Latest RMV ${fmtNum(lastRmv, 1)} · ` : ""}
        {packUnit?.base_depth_pct != null ? `base depth ${fmtNum(packUnit.base_depth_pct, 1)}% · ` : ""}
        {packUnit?.dist_hi != null ? `${fmtNum(-packUnit.dist_hi, 1)}% below its 63-day high` : ""}
        {hs?.rmv_tight?.some(Boolean) ? " · tightness markers are display only, never a trigger." : ""}
      </p>
    </div>
  );
}
