/* Candle chart (TradingView lightweight-charts), clean theme (12 Nov 2026, owner: candles or bars over lines, indicators shown cleanly).
   One readout line on top (date, open, high, low, close, change, volume) that follows the crosshair; indicator chips switch each
   overlay on and off and double as the legend; every overlay is also labelled at the right edge of its own line.
   Levels (trigger, top of the buy zone, stop) are price lines on the same axis. Display only: nothing here changes a number. */
import { useEffect, useMemo, useRef, useState } from "react";
import { CandlestickSeries, ColorType, createChart, CrosshairMode, HistogramSeries, LineSeries, LineStyle, type IChartApi, type ISeriesApi, type Time } from "lightweight-charts";
import { loadBars, type Bar, type BarSet } from "@/lib/bars";
import { useThemeVersion } from "@/theme/theme";
import "./candles.css";

export interface Level { k: string; price: number; tone: "trigger" | "zone" | "stop" }
const UP = "#0b9a9c", DOWN = "#c2452d", AVG = ["#6d4fc4", "#2f6fd0"], RS = "#8a8a84";
/* Palette: inside a clean page (.dc-root) the chart reads the --dc-* tokens, so it follows light / dark and the colour roles
   (teal up, amber down, ink levels, grey averages); anywhere else the original constants above, unchanged. Read when the chart is built. */
interface Pal { up: string; down: string; avg: string[]; rs: string; text: string; grid: string; ink: string; stop: string; zone: string; vol: string; volUp: string; volDown: string }
const BASE_PAL: Pal = { up: UP, down: DOWN, avg: AVG, rs: RS, text: "#6b6b66", grid: "#ecebe6", ink: "#141413", stop: "#c77700", zone: "#7fbfa0", vol: "#9fb5b5", volUp: "rgba(11,154,156,.38)", volDown: "rgba(194,69,45,.38)" };
const rgba = (hex: string, a: number) => { const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex); return m ? `rgba(${parseInt(m[1]!, 16)},${parseInt(m[2]!, 16)},${parseInt(m[3]!, 16)},${a})` : hex; };
function palette(el: Element | null): Pal {
  const root = el?.closest(".dc-root"); if (!root) return BASE_PAL;
  const cs = getComputedStyle(root), t = (k: string, f: string) => cs.getPropertyValue(k).trim() || f;
  const up = t("--dc-mark-teal", UP), down = t("--dc-down", DOWN), ink3 = t("--dc-ink3", RS);
  return { up, down, avg: [t("--dc-ink2", AVG[0]!), ink3], rs: t("--dc-grey", RS), text: ink3, grid: t("--dc-line", BASE_PAL.grid), ink: t("--dc-ink", BASE_PAL.ink), stop: t("--dc-amber", BASE_PAL.stop), zone: t("--dc-sunny", BASE_PAL.zone), vol: t("--dc-grey", BASE_PAL.vol), volUp: rgba(up, 0.38), volDown: rgba(down, 0.38) };
}
const n2 = (v: number) => v.toLocaleString("en-IN", { maximumFractionDigits: v >= 1000 ? 0 : 2 });
const vol = (v: number) => (v >= 1e7 ? `${(v / 1e7).toFixed(2)} cr` : v >= 1e5 ? `${(v / 1e5).toFixed(2)} lakh` : v.toLocaleString("en-IN"));
const dd = (t: string) => { const [y, m, d] = t.split("-"); return `${Number(d)} ${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(m) - 1]} ${y}`; };

export function Candles({ sym, last, levels = [], height = 320, el = "CANDLES" }: { sym: string; last: number; levels?: Level[]; height?: number; el?: string }) {
  const box = useRef<HTMLDivElement>(null);
  const [set, setSet] = useState<BarSet | null | undefined>(undefined);
  const [on, setOn] = useState<Record<string, boolean>>({ a0: true, a1: true, vol: true, lv: true, rs: false });
  const [hi, setHi] = useState<number | null>(null);
  useEffect(() => { let live = true; setSet(undefined); setHi(null); loadBars(sym, last).then((s) => { if (live) setSet(s); }); return () => { live = false; }; }, [sym, last]);
  const lvKey = levels.map((l) => `${l.k}:${l.price}`).join("|");
  const themeV = useThemeVersion(), [pal, setPal] = useState<Pal>(BASE_PAL);
  useEffect(() => { setPal(palette(box.current)); }, [themeV, set]);

  useEffect(() => {
    if (!box.current || !set) return;
    const chart: IChartApi = createChart(box.current, {
      autoSize: true, layout: { background: { type: ColorType.Solid, color: "transparent" }, textColor: pal.text, fontSize: 12, fontFamily: "Inter, system-ui, sans-serif" },
      grid: { vertLines: { visible: false }, horzLines: { color: pal.grid } }, rightPriceScale: { borderVisible: false, scaleMargins: { top: 0.08, bottom: on.vol && set.bars.some((b) => b.v != null) ? 0.24 : 0.06 } },
      timeScale: { borderVisible: false, rightOffset: 2 }, crosshair: { mode: CrosshairMode.Magnet }, handleScale: { axisPressedMouseMove: false },
    });
    const candles: ISeriesApi<"Candlestick"> = chart.addSeries(CandlestickSeries, { upColor: pal.up, downColor: pal.down, borderUpColor: pal.up, borderDownColor: pal.down, wickUpColor: pal.up, wickDownColor: pal.down, priceLineVisible: false, lastValueVisible: true });
    candles.setData(set.bars.map((b) => ({ time: b.t as Time, open: b.o, high: b.h, low: b.l, close: b.c })));
    if (on.vol && set.bars.some((b) => b.v != null)) {
      const v = chart.addSeries(HistogramSeries, { priceScaleId: "vol", priceFormat: { type: "volume" }, lastValueVisible: false, priceLineVisible: false });
      chart.priceScale("vol").applyOptions({ scaleMargins: { top: 0.82, bottom: 0 }, visible: false });
      v.setData(set.bars.filter((b) => b.v != null).map((b) => ({ time: b.t as Time, value: b.v!, color: b.c >= b.o ? pal.volUp : pal.volDown })));
    }
    set.avgs.slice(0, 2).forEach((a, i) => {
      if (!on[`a${i}`]) return;
      const s = chart.addSeries(LineSeries, { color: pal.avg[i]!, lineWidth: 2, lineStyle: i ? LineStyle.Dashed : LineStyle.Solid, title: `${a.period}-day avg`, priceLineVisible: false, crosshairMarkerVisible: false });
      s.setData(set.bars.map((b, k) => ({ time: b.t as Time, value: a.vals[k] })).filter((p): p is { time: Time; value: number } => typeof p.value === "number"));
    });
    if (on.rs && set.rs) {
      const s = chart.addSeries(LineSeries, { color: pal.rs, lineWidth: 1, priceScaleId: "rs", title: "strength vs market", priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
      chart.priceScale("rs").applyOptions({ visible: false, scaleMargins: { top: 0.1, bottom: 0.3 } });
      s.setData(set.bars.map((b, k) => ({ time: b.t as Time, value: set.rs![k] })).filter((p): p is { time: Time; value: number } => typeof p.value === "number"));
    }
    if (on.lv) for (const l of levels) candles.createPriceLine({ price: l.price, color: l.tone === "stop" ? pal.stop : l.tone === "zone" ? pal.zone : pal.ink, lineWidth: l.tone === "trigger" ? 2 : 1, lineStyle: l.tone === "trigger" ? LineStyle.Solid : LineStyle.Dashed, axisLabelVisible: true, title: l.k });
    if (set.bars.length > 130) chart.timeScale().setVisibleLogicalRange({ from: set.bars.length - 110, to: set.bars.length + 2 }); else chart.timeScale().fitContent();   // open on the last five months; drag or scroll for the rest
    const idx = new Map(set.bars.map((b, i) => [b.t, i]));
    chart.subscribeCrosshairMove((p) => { const i = p.time != null ? idx.get(String(p.time)) : undefined; setHi(i ?? null); });
    return () => chart.remove();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [set, on, lvKey, pal]);

  const chips = useMemo(() => {
    if (!set) return [];
    const c: { id: string; label: string; color: string; dash?: boolean }[] = [];
    set.avgs.slice(0, 2).forEach((a, i) => c.push({ id: `a${i}`, label: `${a.period}-day average`, color: pal.avg[i]!, dash: i > 0 }));
    if (set.bars.some((b) => b.v != null)) c.push({ id: "vol", label: "Volume", color: pal.vol });
    if (levels.length) c.push({ id: "lv", label: "Buy and stop levels", color: pal.ink });
    if (set.rs) c.push({ id: "rs", label: "Strength vs market", color: pal.rs });
    return c;
  }, [set, levels.length, pal]);

  if (set === undefined) return <div className="cd-wrap" data-el={el} data-sym={sym} data-kind="loading" style={{ minHeight: height }}><p className="cd-note">Loading {sym}…</p></div>;
  if (set === null) return <div className="cd-wrap" data-el={el} data-sym={sym} data-kind="none" data-missing="1"><p className="cd-note">No daily prices for {sym} in this copy.</p></div>;
  const i = hi ?? set.bars.length - 1, b: Bar = set.bars[i]!, prev = i > 0 ? set.bars[i - 1]!.c : null, chg = prev ? (b.c / prev - 1) * 100 : null, up = b.c >= b.o;
  return (
    <div className="cd-wrap" data-el={el} data-sym={sym} data-kind={set.kind} data-bars={set.bars.length} data-src={set.src} data-last={b.c}>
      <div className="cd-read" data-el={`${el}-READ`} data-chart-label="1">
        <b>{dd(b.t)}</b>
        {set.kind === "ohlc" ? <><span><i>O</i>{n2(b.o)}</span><span><i>H</i>{n2(b.h)}</span><span><i>L</i>{n2(b.l)}</span></> : <span><i>prior close</i>{n2(Number(b.o.toFixed(2)))}</span>}
        <span><i>{set.kind === "ohlc" ? "C" : "close"}</i><em className={up ? "is-up" : "is-down"}>{n2(Number(b.c.toFixed(2)))}</em></span>
        {chg != null && <em className={chg >= 0 ? "is-up" : "is-down"}>{chg >= 0 ? "+" : "−"}{Math.abs(chg).toFixed(2)}%</em>}
        {b.v != null && <span><i>Vol</i>{vol(b.v)}</span>}
      </div>
      <div className="cd-chips" data-el={`${el}-CHIPS`} role="group" aria-label="Chart overlays">
        {chips.map((c) => <button key={c.id} type="button" className={`cd-chip${on[c.id] ? " is-on" : ""}`} aria-pressed={!!on[c.id]} data-chip={c.id} onClick={() => setOn((p) => ({ ...p, [c.id]: !p[c.id] }))}><i style={{ borderTopColor: c.color, borderTopStyle: c.dash ? "dashed" : "solid" }} />{c.label}</button>)}
      </div>
      <div ref={box} className="cd-canvas" style={{ height }} role="img" aria-label={`${sym}: ${set.bars.length} daily ${set.kind === "ohlc" ? "candles" : "close-to-close bars"} to ${dd(set.bars[set.bars.length - 1]!.t)}${levels.map((l) => `; ${l.k} ${n2(l.price)}`).join("")}`} />
      {set.kind === "closes" && <p className="cd-note" data-el={`${el}-NOTE`}>Bars run from the prior close to the close: this copy holds daily closes only for {sym}, so highs and lows are not drawn.</p>}
    </div>
  );
}
