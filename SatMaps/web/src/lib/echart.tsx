/* Small React wrapper for Apache ECharts, styled to the newsprint tokens. Used for the analytics tiles only;
   price charts stay on Observable Plot (Deepvue OHLC bars). SVG renderer so text stays crisp at 1.5x. */
import { useEffect, useRef } from "react";
import * as echarts from "echarts";
import { Tc, echartsTheme } from "@/theme/theme";

/* Colour names the chart code already uses, now resolved from the tokens at access time (see theme/theme.ts). */
export const NP = {
  get ink() { return Tc.text; }, get paper() { return Tc.card; }, get blue() { return Tc.sky; }, get up() { return Tc.up; }, get down() { return Tc.down; },
  get pink() { return Tc.down; }, get grey() { return Tc.g4; }, get rule() { return Tc.hair; }, get muted() { return Tc.muted; }, get signal() { return Tc.signal; },
  get mono() { return Tc.ui; },
};
export const VERDICT_FILL: Record<string, string> = {
  get EDGE() { return Tc.up; }, get WAIT() { return Tc.amber; }, get WATCH() { return Tc.sky; }, get "NO EDGE"() { return Tc.g3; }, get "—"() { return Tc.g2; },
};

function theme() { echarts.registerTheme("satmaps", echartsTheme()); }

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function EChart({ option, height, onEvents, group, onReady }: { option: any; height: number; onEvents?: Record<string, (p: any) => void>; group?: string; onReady?: (c: echarts.ECharts) => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  useEffect(() => {
    theme(); const el = ref.current!; const c = echarts.init(el, "satmaps", { renderer: "svg" }); chart.current = c;
    if (group) { c.group = group; echarts.connect(group); }
    const ro = new ResizeObserver(() => c.resize()); ro.observe(el); onReady?.(c);
    return () => { ro.disconnect(); c.dispose(); chart.current = null; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { chart.current?.setOption(option, true); }, [option]);
  useEffect(() => {
    const c = chart.current; if (!c || !onEvents) return;
    Object.entries(onEvents).forEach(([k, f]) => c.on(k, f));
    return () => { if (!c.isDisposed()) Object.keys(onEvents).forEach((k) => c.off(k)); };
  }, [onEvents]);
  return <div ref={ref} style={{ width: "100%", height }} />;
}