/* PATTERNS FORMING (19 Nov 2026). Owner: "check the daily data to notice short term patterns, trends forming (accumulation, liquidity etc) and be
   confident about it". Seven fixed patterns looked for every evening (web/tools/patterns_core.py, build_patterns_tonight.py -> patterns_tonight.json),
   each beside the confidence it earned on 2011-2026 prices (design/data/daily_patterns.json; registered design/DAILY_PATTERNS_PREREG_2026-11-19.md).
   One row a pattern, two pictures: how many stocks show it new tonight against a usual evening (bar and tick), and what prices did afterwards
   against the average stock (a range on one axis, zero in the middle). Then the names. A noticing layer: no cost, no exit price, not an order.
   Display only: every number is the file's own (verify: tools/ux_overhaul/verify_patterns_clean.cjs). A missing file draws one plain line. */
import { useEffect, useState } from "react";
import { loadJson } from "@/lib/fileMeta";
import { DataDate, CARD_SRC } from "@/views/clean/dates";
import { dayShort } from "./polyRead";
import "./patterns-tonight.css";

interface PStock { sym: string; measure_x: number; close: number; change_1d_pct: number; change_10d_pct: number; turnover_cr: number }
interface Past { signals: number; mean_r20_pct: number; base_r20_pct: number; mean_excess_pct: number; excess_range90_pct: [number, number]; up10_per_100: number; base_up10_per_100: number; dn10_per_100: number; base_dn10_per_100: number; slices_above_zero: number; slices_counted: number }
interface Pattern { code: string; name: string; plain: string; measure: string; grade: "high" | "medium" | "low" | "fades" | "too few"; lean: string; past: Past; new_tonight: number; showing_tonight: number; usual_new_per_evening: number | null; stocks: PStock[] }
interface Doc { _meta: { session: string; note: string; stocks_looked_at: number }; market: { money_traded_cr: number; usual_20_sessions_cr: number; against_usual_x: number }; patterns: Pattern[] }

const WORD: Record<Pattern["grade"], string> = { high: "tends to go on", medium: "slight lean up", low: "no reliable lean", fades: "tends to lag after", "too few": "too few cases" };
const TONE: Record<Pattern["grade"], string> = { high: "is-up", medium: "is-up", low: "is-flat", fades: "is-dn", "too few": "is-flat" };
const sg = (v: number, d = 2) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`;
const AXIS = 1.5;                                   // the lean axis runs from -1.5% to +1.5% against the average stock, 20 sessions on
const X = (v: number) => 50 + (Math.max(-AXIS, Math.min(AXIS, v)) / AXIS) * 50;
/** "more than usual" = at least half as many again as a usual evening, and at least 3 more */
const busy = (p: Pattern) => p.usual_new_per_evening != null && p.new_tonight >= 1.5 * p.usual_new_per_evening && p.new_tonight - p.usual_new_per_evening >= 3;

export function PatternsTonight({ onOpen }: { onOpen: (s: string) => void }) {
  const [d, setD] = useState<Doc | null | undefined>(undefined);
  useEffect(() => { let live = true; void loadJson<Doc>("patterns_tonight.json").then((v) => { if (live) setD(v && Array.isArray(v.patterns) ? v : null); }); return () => { live = false; }; }, []);
  if (d === undefined) return null;
  if (!d) return <section className="dc-card rd-card" data-el="RD-PATTERNS" data-missing="1"><header className="dc-card-h"><div><h2>Patterns forming</h2></div></header><p className="dc-empty" data-missing="1">Tonight’s patterns are not built (patterns_tonight.json). The evening run writes them.</p></section>;
  const more = d.patterns.filter(busy), cmax = Math.max(1, ...d.patterns.flatMap((p) => [p.new_tonight, p.usual_new_per_evening ?? 0]));
  const strong = d.patterns.filter((p) => p.grade === "high"), fades = d.patterns.filter((p) => p.grade === "fades"), top = [...d.patterns].sort((x, y) => y.past.mean_excess_pct - x.past.mean_excess_pct)[0]!;
  const title = more.length ? `More than usual tonight: ${more.map((p) => `${p.name.toLowerCase()} (${p.new_tonight} new, usual ${p.usual_new_per_evening})`).join("; ")}` : "Patterns forming tonight: about a usual evening";
  return (
    <section className="dc-card rd-card pt" data-el="RD-PATTERNS" data-session={d._meta.session} data-busy={more.map((p) => p.code).join(",")}>
      <header className="dc-card-h"><div><h2>{title}</h2>
        <p className="dc-sub" data-el="PT-SUB">Seven patterns in today’s prices across {d._meta.stocks_looked_at.toLocaleString("en-IN")} stocks, {dayShort(d._meta.session)}. The lean is what prices did in the 20 sessions after each pattern since 2011, against the average stock: no cost, not a trade signal.</p></div><DataDate src={CARD_SRC["RD-PATTERNS"]} /></header>
      <div className="pt-head" aria-hidden="true"><span>Pattern</span><span>New tonight <i className="pt-k-tick" />usual evening</span><span>Afterwards, against the average stock <em>−{AXIS}%</em><em>0</em><em>+{AXIS}%</em></span><span>Showing it tonight</span></div>
      {d.patterns.map((p) => { const [lo, hi] = p.past.excess_range90_pct, tone = TONE[p.grade], names = p.stocks.slice(0, 6); return (
        <div key={p.code} className={`pt-row ${tone}`} data-el="PT-ROW" data-code={p.code} data-grade={p.grade} data-new={p.new_tonight} data-usual={p.usual_new_per_evening ?? ""} data-excess={p.past.mean_excess_pct} data-lo={lo} data-hi={hi} data-busy={busy(p) ? "1" : "0"}>
          <div className="pt-name" title={`${p.plain}. ${p.past.signals.toLocaleString("en-IN")} past cases; above zero in ${p.past.slices_above_zero} of ${p.past.slices_counted} periods.`}><b>{p.name}</b><span className={`pt-word ${tone}`} data-el="PT-WORD">{WORD[p.grade]}</span></div>
          <div className="pt-count" role="img" aria-label={`${p.new_tonight} stocks show it new tonight; a usual evening has ${p.usual_new_per_evening ?? "no figure"}`}>
            <span className="pt-cap" data-share="label">new tonight</span><span className="pt-track"><i className="pt-bar" style={{ width: `${(100 * p.new_tonight) / cmax}%` }} />{p.usual_new_per_evening != null && <i className="pt-tick" style={{ left: `${(100 * p.usual_new_per_evening) / cmax}%` }} />}</span>
            <em data-el="PT-COUNT">{`${p.new_tonight} · usual ${p.usual_new_per_evening ?? "–"}`}</em></div>
          <div className="pt-lean" role="img" aria-label={`In the 20 sessions after, ${sg(p.past.mean_excess_pct)}% against the average stock (likely range ${sg(lo)}% to ${sg(hi)}%); ${p.past.up10_per_100} in 100 rose 10% or more against ${p.past.base_up10_per_100} for any stock`}>
            <span className="pt-cap" data-share="label">afterwards</span><span className="pt-axis"><i className="pt-zero" /><i className="pt-rng" style={{ left: `${X(lo)}%`, width: `${Math.max(1, X(hi) - X(lo))}%` }} /><i className="pt-dot" style={{ left: `${X(p.past.mean_excess_pct)}%` }} /></span>
            <em data-el="PT-LEAN">{`${sg(p.past.mean_excess_pct)}%`}</em></div>
          <div className="pt-names" data-el="PT-NAMES" data-n={p.stocks.length}>{names.length === 0 ? <span className="pt-none">none tonight</span> : names.map((s) => <button key={s.sym} type="button" className="tn-sym pt-sym" data-sym={s.sym} title={`${p.measure}: ${s.measure_x}×; ${sg(s.change_10d_pct, 1)}% in 10 sessions; ₹${s.turnover_cr.toLocaleString("en-IN")} crore traded`} onClick={() => onOpen(s.sym)}>{s.sym}</button>)}
            {p.stocks.length > names.length && <span className="pt-more" data-el="PT-MORE" title={p.stocks.slice(6).map((s) => s.sym).join(", ")}>{`+${p.stocks.length - names.length}`}</span>}</div>
        </div>); })}
      <p className="pt-foot" data-el="PT-FOOT" data-strong={strong.length} data-fades={fades.length} data-top={top.past.mean_excess_pct}>Money traded today: <b data-el="PT-MONEY" data-x={d.market.against_usual_x}>{d.market.against_usual_x.toFixed(2)}×</b> a usual session.{" "}
        {strong.length ? `${strong.map((p) => p.name).join(" and ")} ${strong.length > 1 ? "have" : "has"} tended to go on.` : `No pattern has a strong lean: the largest is ${sg(top.past.mean_excess_pct)}% over 20 sessions (${top.name.toLowerCase()}).`}
        {fades.length ? ` ${fades.length} of ${d.patterns.length} tend to lag afterwards (${fades.map((p) => p.name.toLowerCase()).join("; ")}): seeing one is not a reason to chase.` : ""}</p>
    </section>);
}
