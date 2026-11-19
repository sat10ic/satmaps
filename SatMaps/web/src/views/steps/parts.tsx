/* Small shared parts of the step screens and the gallery: the date line and the closes hook. */
import { useEffect, useMemo, useState } from "react";
import type { ShortRow } from "./pictures/candidates";
import type { StepData } from "./data";
import * as M from "./model";
import { day } from "./pictures/kit";
import { loadCandles, loadCloses, type Closes } from "./prices";
import type { Bars } from "./pictures/candles";

export function DateLine({ dd }: { dd: StepData["dd"] }) {
  const d = M.dateLine(dd);
  return <p className="st-date" data-el="ST-DATE" data-prices={d.prices ?? ""} data-older={d.older ?? ""}>Prices: {d.prices ? day(d.prices) : "not read"}.{d.older && d.prices && d.older < d.prices ? <> Older parts: {day(d.older)}.</> : null}</p>;
}

export function useCandCloses(D: StepData | null, syms: string[]): Record<string, Closes | null> {
  const [m, setM] = useState<Record<string, Closes | null>>({}); const key = syms.join(",");
  useEffect(() => { if (!D?.P) return; let live = true; const session = String(D.P.market?.session ?? "");
    syms.forEach((s) => { const r = (D.P.rows as { sym: string; close: number }[]).find((x) => x.sym === s); void loadCloses(s, r?.close ?? 0, session).then((c) => { if (live) setM((q) => ({ ...q, [s]: c })); }); });
    return () => { live = false; }; }, [D?.P, key]); // eslint-disable-line react-hooks/exhaustive-deps
  return m;
}

export function useCandles(D: StepData | null, syms: string[]): Record<string, Bars | null> {
  const [m, setM] = useState<Record<string, Bars | null>>({}); const key = syms.join(",");
  useEffect(() => { if (!D?.P) return; let live = true; const session = String(D.P.market?.session ?? "");
    syms.forEach((s) => { void loadCandles(s, session).then((c) => { if (live) setM((q) => ({ ...q, [s]: c })); }); });
    return () => { live = false; }; }, [D?.P, key]); // eslint-disable-line react-hooks/exhaustive-deps
  return m;
}

/** tonight's eight with their mini charts (Step 3, Step 4's default stock, the gallery) */
export function useShortlist(D: StepData | null) {
  const C3 = useMemo(() => (D?.P ? M.candidates(D.P, D.held) : null), [D?.P, D?.held]);
  const S = useMemo(() => (C3 && D ? M.eightOf(M.scoreFive(C3.list, D.ax, D.buyers)) : null), [C3, D]);
  const cl = useCandCloses(D, S ? S.eight.map((x) => x.sym) : []), cb = useCandles(D, S ? S.eight.map((x) => x.sym) : []);
  const rows: ShortRow[] = (S?.eight ?? []).map((c) => { const x = cl[c.sym], nd = Number(c.row.state.normal_day_pct), high = c.row.close * (1 + (Number(c.row.state.normal_days_under_20d_high) * nd) / 100);
    return { sym: c.sym, desc: c.desc, status: c.st.status, tone: c.st.tone, group: c.group, marks: c.marks, count: c.count, dist: c.dist, mini: x ? { sym: c.sym, closes: x.closes.slice(-60), dates: x.dates.slice(-60), high, band: high * (1 - nd / 100), kind: c.row.playbook.id } : null, bars: cb[c.sym] ?? null }; });
  return { C3, S, rows };
}
