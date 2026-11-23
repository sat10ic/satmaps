/* LAB, 18 Nov 2026: the long-history tests (daily files from 2010, rules registered before each run; main session alone, no independent auditor).
   Four cards, each answering one question with a picture; every value comes from findings.json (web/tools/build_findings.py, kind "long") and carries
   data-finding / data-key / data-v so tools/ux_overhaul/verify_lab_long.cjs reads it back.
     LL-ACCTS   did the evening rules hold on prices they had never seen?  one mark pair per window: the leader account against holding every stock
     LL-MOM     did anything hold?  the monthly strongest-15: yearly return against holding and random, and its 13 one-change versions on one strip
     LL-SOFT    can its fall be softened?  each softener against the line of simply keeping part in cash
     LL-SETUPS  new listings and tight ranges: average result a signal with its range, against a leader's first signal */
import { useEffect, useState } from "react";
import { Card } from "@/views/desk/DeskClean";
import { loadJson } from "@/lib/fileMeta";
import type { FindingDoc } from "@/views/clean/Finding";
import { Stamp } from "./LabWave";
import "./lab-long.css";

type F = FindingDoc | undefined;
type FX = (FindingDoc & { version_names?: string[]; softener_names?: string[] }) | undefined;
const nv = (f: F, k: string): number | null => { const v = f?.numbers?.[k]; return typeof v === "number" && Number.isFinite(v) ? v : null; };
const sv = (f: F, k: string): string => { const v = f?.numbers?.[k]; return typeof v === "string" ? v : ""; };
const sg = (v: number | null, d = 1) => (v == null ? "–" : `${v < 0 && Number(Math.abs(v).toFixed(d)) !== 0 ? "−" : "+"}${Math.abs(v).toFixed(d)}`);
const Sub = ({ q, f }: { q: string; f: F }) => <>{q} · <span data-share="label">replay, {f?.window ?? "window not read"}</span></>;
/** "what this does not show": the first sentence of the caveat on the face, the whole of it in the hover (the LAB house line) */
function Not({ f, more }: { f: F; more?: string }) {
  const c = [f?.caveat, more].filter(Boolean).join(" "); if (!c) return null;
  const first = (/^.*?\.(\s|$)/.exec(c)?.[0] ?? c).trim();
  return <p className="lc-fnot" data-el="LC-F-NOT" title={c}><b data-share="label">What this does not show:</b> {first}</p>;
}
const V = ({ f, k, d = 1, pct = true, plain }: { f: F; k: string; d?: number; pct?: boolean; plain?: boolean }) => { const v = nv(f, k); return <b data-finding={f?.id} data-key={k} data-v={v ?? ""}>{v == null ? "–" : plain ? v.toLocaleString("en-IN") : `${sg(v, d)}${pct ? "%" : ""}`}</b>; };

function Accounts({ G }: { G: (id: string) => F }) {
  const f = G("long_accounts"), db = G("long_dip_bounce"); if (!f) return null;
  const ks = Array.from({ length: nv(f, "windows") ?? 0 }, (_, i) => (nv(f, "windows") ?? 0) - i);          // oldest window first
  const pts = ks.map((k) => ({ k, lead: nv(f, `leader.${k}`) ?? 0, hold: nv(f, `hold.${k}`) ?? 0, from: sv(f, `from.${k}`) }));
  const W = 460, H = 232, T = 20, B = 44, all = pts.flatMap((p) => [p.lead, p.hold, 0]), hi = Math.max(...all), lo = Math.min(...all), Y = (v: number) => T + ((hi - v) / (hi - lo)) * (H - T - B), sw = W / Math.max(1, pts.length);
  const held = nv(f, "accounts_holding") ?? 0;
  return (
    <Card el="LL-ACCTS" span="is-6" title={`On prices the rules had never seen, ${held === 0 ? "none" : held} of ${nv(f, "accounts")} evening-rule accounts held up`} sub={<span data-el="LL-ACCTS-SUB"><Sub q="The leader account against simply holding every stock, signals taken every trading day" f={f} /></span>}>
      <svg className="ll-svg" data-el="LL-ACCTS-CHART" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`The leader account beat holding every stock in ${nv(f, "leader_beats_holding")} of ${nv(f, "windows")} unseen windows`}>
        <line className="ll-zero" x1={0} x2={W} y1={Y(0)} y2={Y(0)} />
        {pts.map((p, i) => { const cx = sw * (i + 0.5), up = p.lead > p.hold; return (
          <g key={p.k} data-el="LL-WIN" data-k={p.k} data-ahead={up ? "1" : "0"}>
            <line className={`ll-link ${up ? "is-up" : "is-dn"}`} x1={cx} x2={cx} y1={Y(p.lead)} y2={Y(p.hold)} />
            <line className="ll-hold" x1={cx - 9} x2={cx + 9} y1={Y(p.hold)} y2={Y(p.hold)} data-finding={f.id} data-key={`hold.${p.k}`} data-v={p.hold} />
            <circle className={`ll-lead ${up ? "is-up" : "is-dn"}`} cx={cx} cy={Y(p.lead)} r={5} data-finding={f.id} data-key={`leader.${p.k}`} data-v={p.lead} />
            <text className={`ll-v ${up ? "is-up" : "is-dn"}`} x={cx} y={p.lead >= p.hold ? Y(p.lead) - 9 : Y(p.lead) + 18}>{sg(p.lead, 0)}</text>
            <text className="ll-x" x={cx} y={H - 6}>{`’${p.from.slice(2, 4)}`}</text>
            <title>{`Signals from ${p.from}: leader account ${sg(p.lead)}%, holding every stock ${sg(p.hold)}%`}</title>
          </g>); })}
      </svg>
      <p className="dc-legend"><span><i className="is-teal" />leader account, ahead of holding</span><span><i className="is-amber" />behind</span><span><i className="ll-key-tick" />holding every stock</span><span>numbers: the leader account, %</span></p>
      <p className="lw-say" data-el="LL-ACCTS-SAY">Ahead in <V f={f} k="leader_beats_holding" plain /> of <V f={f} k="windows" plain />; middle window <V f={f} k="leader_middle_window_pct" />, worst <V f={f} k="leader_worst_window_pct" />. On the prices it was built on it had made <V f={f} k="leader_seen_window_pct" />.</p>
      {db && <p className="lw-say" data-el="LL-DIP-SAY" title={db.caveat}>Leaders on a dip, sold on the first bounce: positive in <V f={db} k="windows_positive" plain /> of <V f={db} k="windows" plain /> windows (middle <V f={db} k="middle_window_pct" />), ahead of holding in <V f={db} k="beats_holding" plain />. A steadier ride, not more money.</p>}
      <Not f={f} />
    </Card>);
}

/* edge hunt F3 (slow_rule_after_tax.json, tools/research/f3_payload.py): the same rule after Indian tax and costs; not findings.json, so no data-finding keys */
interface Tax { yearly_after_tax_pct: number; every_stock_yearly_after_tax_pct: number; random_middle_yearly_after_tax_pct: number; random_below_rule: number; random_runs: number; word: string; more: string }
function useTax(): Tax | null {
  const [t, setT] = useState<Tax | null>(null);
  useEffect(() => { let live = true; void loadJson<Tax>("slow_rule_after_tax.json").then((j) => { if (live && j && typeof j.yearly_after_tax_pct === "number" && typeof j.more === "string") setT(j); }).catch(() => {}); return () => { live = false; }; }, []);
  return t;
}
function Momentum({ G }: { G: (id: string) => F }) {
  const tax = useTax();
  const f = G("momentum_15y") as FX; if (!f) return null;
  const names = f.version_names ?? [], vs = names.map((nm, i) => ({ nm, ahead: nv(f, `version.${i}.ahead_points`) ?? 0, fall: nv(f, `version.${i}.worst_fall_pct`) ?? 0, i }));
  const bars: [string, string, string][] = [["yearly_return_pct", "Strongest 15, monthly", "is-teal"], ["all_yearly_pct", "Holding every liquid stock", "is-ink"], ["random_median_yearly_pct", "15 picked at random (middle run)", "is-grey"]];
  const bmax = Math.max(1, ...bars.map(([k]) => nv(f, k) ?? 0)), W = 460, H = 78, L = 10, R = 12, smax = Math.max(20, ...vs.map((v) => v.ahead), nv(f, "primary_ahead_points") ?? 0) + 1, X = (v: number) => L + (Math.max(0, v) / smax) * (W - L - R);
  return (
    <Card el="LL-MOM" span="is-6" title={`One rule held: the strongest 15 stocks, changed monthly, made ${sg(nv(f, "yearly_return_pct"))}% a year against ${sg(nv(f, "all_yearly_pct"))}% for holding every stock`}
      sub={<span data-el="LL-MOM-SUB">Ranked on each month's last trading day. It also fell <b data-finding={f.id} data-key="worst_fall_pct" data-v={nv(f, "worst_fall_pct") ?? ""}>{Math.abs(nv(f, "worst_fall_pct") ?? 0).toFixed(1)}%</b> from a high once (holding every stock fell <b data-finding={f.id} data-key="all_worst_fall_pct" data-v={nv(f, "all_worst_fall_pct") ?? ""}>{Math.abs(nv(f, "all_worst_fall_pct") ?? 0).toFixed(1)}%</b>) · <span data-share="label">replay, {f.window}</span> <Stamp f={f} /></span>}>
      <div className="ll-bars" data-el="LL-MOM-BARS">{bars.map(([k, label, tone]) => { const v = nv(f, k) ?? 0; return (
        <div key={k} className="ll-bar" data-finding={f.id} data-key={k} data-v={v}><span data-share="label">{label}</span><i><b className={tone} style={{ width: `${(100 * Math.max(0, v)) / bmax}%` }} /></i><em>{sg(v)}% a year</em></div>); })}</div>
      <h4 className="ll-h">Is it one lucky setting? One change at a time, points a year ahead of holding every stock</h4>
      <svg className="ll-svg" data-el="LL-MOM-STRIP" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${nv(f, "versions_ahead")} of ${nv(f, "versions")} one-change versions stayed 5 points a year or more ahead`}>
        <line className="ll-axis" x1={L} x2={W - R} y1={44} y2={44} />
        {[0, 5, 10, 15, 20].map((t) => <g key={t}><line className={t === 5 ? "ll-need" : "ll-tk"} x1={X(t)} x2={X(t)} y1={t === 5 ? 12 : 40} y2={48} /><text className="ll-x" x={X(t)} y={66}>{t === 5 ? "5 needed" : `+${t}`}</text></g>)}
        {vs.map((v) => <circle key={v.i} className={`ll-ver ${v.ahead >= 5 ? "is-up" : "is-dn"}`} cx={X(v.ahead)} cy={32 - (v.i % 3) * 7} r={4.5} data-finding={f.id} data-key={`version.${v.i}.ahead_points`} data-v={v.ahead}><title>{`${v.nm}: ${sg(v.ahead)} points a year ahead; worst fall ${sg(v.fall)}%`}</title></circle>)}
        <circle className="ll-prim" cx={X(nv(f, "primary_ahead_points") ?? 0)} cy={44} r={6} data-finding={f.id} data-key="primary_ahead_points" data-v={nv(f, "primary_ahead_points") ?? ""}><title>{`The rule as registered: ${sg(nv(f, "primary_ahead_points"))} points a year ahead`}</title></circle>
      </svg>
      <p className="dc-legend"><span><i className="is-teal" />one changed setting</span><span><i className="ll-key-ring" />the rule as registered</span></p>
      <p className="lw-say" data-el="LL-MOM-SAY"><V f={f} k="versions_ahead" plain /> of <V f={f} k="versions" plain /> versions stayed ahead; ahead in <V f={f} k="years_ahead" plain /> of <V f={f} k="full_years" plain /> full years; without its five best stocks <V f={f} k="without_top5_yearly_pct" /> a year; at 0.50% cost a side <V f={f} k="cost050_yearly_pct" />. </p>
      {tax && <p className="lw-say" data-el="LL-MOM-TAX" data-v={tax.yearly_after_tax_pct} data-bench={tax.every_stock_yearly_after_tax_pct} data-random={tax.random_middle_yearly_after_tax_pct} title={tax.more}>
        <b data-share="label">After Indian tax and costs ({tax.word}):</b> <b>{sg(tax.yearly_after_tax_pct)}%</b> a year against {sg(tax.every_stock_yearly_after_tax_pct)}% for holding every stock; above {tax.random_below_rule} of {tax.random_runs} random portfolios (middle {sg(tax.random_middle_yearly_after_tax_pct)}%). <span className="pc-more" aria-label={tax.more}>ⓘ</span></p>}
      <Not f={f} />
    </Card>);
}

const TONE: Record<string, string> = { useful: "is-up", "worse than keeping part in cash": "is-dn", "no better than keeping part in cash": "is-ink" };
function Soften({ G }: { G: (id: string) => F }) {
  const f = G("momentum_soften") as FX; if (!f) return null;
  const names = f.softener_names ?? [], ws = Object.keys(f.numbers ?? {}).filter((k) => /^cash\.\d\.\d\d\.yearly_pct$/.test(k)).map((k) => k.slice(5, 9)).sort();
  const soft = names.map((nm, i) => ({ nm, i, y: nv(f, `soft.${i}.yearly_pct`) ?? 0, fall: nv(f, `soft.${i}.worst_fall_pct`) ?? 0, over: nv(f, `soft.${i}.over_dilution_points`) ?? 0, verdict: sv(f, `soft.${i}.verdict`) }));
  const cash = ws.map((w) => ({ w, y: nv(f, `cash.${w}.yearly_pct`) ?? 0, fall: nv(f, `cash.${w}.worst_fall_pct`) ?? 0 })), ry = nv(f, "rule_yearly_pct") ?? 0, rf = nv(f, "rule_worst_fall_pct") ?? 0;
  const W = 460, H = 270, L = 36, R = 24, T = 10, B = 46, xs = [...soft.map((s) => -s.fall), ...cash.map((c) => -c.fall), -rf], ys = [...soft.map((s) => s.y), ...cash.map((c) => c.y), ry];
  const x0 = Math.floor(Math.min(...xs) / 5) * 5, x1 = Math.ceil(Math.max(...xs) / 5) * 5, y0 = Math.floor(Math.min(...ys) / 5) * 5, y1 = Math.ceil(Math.max(...ys) / 5) * 5;
  const X = (v: number) => L + ((v - x0) / (x1 - x0)) * (W - L - R), Y = (v: number) => T + ((y1 - v) / (y1 - y0)) * (H - T - B);
  const ticks = (a: number, b: number) => Array.from({ length: Math.round((b - a) / 5) + 1 }, (_, i) => a + 5 * i);
  return (
    <Card el="LL-SOFT" span="is-6" title={`Softening that fall: ${nv(f, "brake_nearby_useful")} of ${nv(f, "brake_nearby")} fall-brake settings pass; nothing clearly beats keeping part in cash`}
      sub={<span data-el="LL-SOFT-SUB"><Sub q="Each way of softening against the grey line (a fixed share in the rule, the rest in cash, reset on the month's last trading day); above the line is better than plain dilution" f={f} /></span>}>
      <svg className="ll-svg" data-el="LL-SOFT-CHART" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Yearly return against worst fall for each softener, with the line of simply keeping part in cash">
        {ticks(y0, y1).map((t) => <g key={`y${t}`}><line className="ll-grid" x1={L} x2={W - R} y1={Y(t)} y2={Y(t)} /><text className="ll-yt" x={L - 5} y={Y(t) + 4}>{`${t}%`}</text></g>)}
        {ticks(x0, x1).map((t) => <text key={`x${t}`} className="ll-x" x={X(t)} y={H - 26}>{`−${t}%`}</text>)}
        <text className="ll-ax" x={W - R} y={H - 6}>worst fall from a high (left is better); up the side: yearly return</text>
        <path className="ll-cash" d={cash.map((c, i) => `${i ? "L" : "M"}${X(-c.fall).toFixed(1)},${Y(c.y).toFixed(1)}`).join("")} />
        {cash.map((c) => <circle key={c.w} className="ll-cash-dot" cx={X(-c.fall)} cy={Y(c.y)} r={2.2} data-finding={f.id} data-key={`cash.${c.w}.yearly_pct`} data-v={c.y} data-fall-key={`cash.${c.w}.worst_fall_pct`} data-fall={c.fall}><title>{`${Math.round(Number(c.w) * 100)}% in the rule, the rest in cash: ${sg(c.y)}% a year, worst fall ${sg(c.fall)}%`}</title></circle>)}
        {cash.filter((c) => ["0.30", "0.50", "0.70"].includes(c.w)).map((c) => { const left = X(-c.fall) - 96 > L; return <text key={c.w} className={`ll-cl${left ? " is-end" : ""}`} x={X(-c.fall) + (left ? (soft.some((d) => Math.abs(X(-d.fall) - X(-c.fall) + 14) < 24 && Math.abs(Y(d.y) - Y(c.y) + 10) < 22) ? -32 : -8) : 8)} y={Y(c.y) + (left ? -7 : 16)}>{`${Math.round(Number(c.w) * 100)}% in the rule`}</text>; })}
        <circle className="ll-rule" cx={X(-rf)} cy={Y(ry)} r={7} data-finding={f.id} data-key="rule_yearly_pct" data-v={ry} data-fall-key="rule_worst_fall_pct" data-fall={rf}><title>{`The rule as it is: ${sg(ry)}% a year, worst fall ${sg(rf)}%`}</title></circle>
        {soft.map((s) => <g key={s.i} data-el="LL-SOFT-DOT" data-i={s.i} data-finding={f.id} data-key={`soft.${s.i}.yearly_pct`} data-v={s.y} data-fall-key={`soft.${s.i}.worst_fall_pct`} data-fall={s.fall}>
          <circle className={`ll-sd ${TONE[s.verdict] ?? "is-ink"}`} cx={X(-s.fall)} cy={Y(s.y)} r={9} /><text className="ll-sn" x={X(-s.fall)} y={Y(s.y) + 4.2}>{s.i + 1}</text><title>{`${s.nm}: ${sg(s.y)}% a year, worst fall ${sg(s.fall)}%; ${s.verdict}`}</title></g>)}
      </svg>
      <p className="dc-legend"><span><i className="ll-key-rule" />the rule as it is</span><span><i className="ll-key-cash" />a fixed share in the rule, the rest in cash</span><span><i className="is-teal" />passed the pre-set tests</span><span><i className="is-amber" />worse than plain dilution</span></p>
      <ol className="ll-softkey" data-el="LL-SOFT-KEY">{soft.map((s) => (
        <li key={s.i} className={TONE[s.verdict] ?? "is-ink"} data-finding={f.id} data-key={`soft.${s.i}.over_dilution_points`} data-v={s.over} data-verdict-key={`soft.${s.i}.verdict`} data-verdict-word={s.verdict}><i>{s.i + 1}</i><span data-share="label">{s.nm.toLowerCase()}</span><em>{`${sg(s.over)} pts vs dilution`}</em></li>))}</ol>
      <p className="lw-say" data-el="LL-SOFT-SAY">The brake passed its pre-set tests only just; a second calculation puts its worst fall at <V f={f} k="brake_second_route_fall_pct" />. The falls of 20% or more are few (<V f={f} k="falls_of_20" plain /> in 16 years), so this rests on one or two episodes.</p>
      <Not f={f} />
    </Card>);
}

const SETUPS: [string, string, string, string][] = [["long_new_listings", "any", "Any new listing, after its first days", "is-ref"], ["long_new_listings", "new_high", "New listing: new high after a rest", ""], ["long_new_listings", "pullback", "New listing: pullback that turns", ""],
  ["long_new_listings", "tight_break", "New listing: tight-range break", ""], ["long_tight_ranges", "setup", "Tight ranges, drying volume: the setup", ""], ["long_tight_ranges", "breakout", "Its breakout", ""],
  ["long_tight_ranges", "new_listing_setup", "The setup on a new listing", ""], ["long_tight_ranges", "new_listing_breakout", "Its breakout on a new listing", ""]];
function Setups({ G }: { G: (id: string) => F }) {
  const nl = G("long_new_listings"), tr = G("long_tight_ranges"); if (!nl || !tr) return null;
  const rows = SETUPS.map(([id, k, label, cls]) => { const f = id === "long_new_listings" ? nl : tr; return { id, k, label, cls, f, mean: nv(f, `${k}.mean_pct`) ?? 0, lo: nv(f, `${k}.lo`) ?? 0, hi: nv(f, `${k}.hi`) ?? 0, few: sv(f, `${k}.verdict`) === "too few to read" }; });
  const ref = nv(tr, "leader.mean_pct") ?? 0, a = Math.floor(Math.min(0, ...rows.filter((r) => !r.few).map((r) => r.lo))) - 1, b = Math.ceil(Math.max(...rows.filter((r) => !r.few).map((r) => r.hi))) + 1, P = (v: number) => ((Math.max(a, Math.min(b, v)) - a) / (b - a)) * 100;
  return (
    <Card el="LL-SETUPS" span="is-6" title={`New listings and tight ranges with drying volume: positive, none clear of a leader's first signal (${sg(ref, 2)}% a signal)`}
      sub={<span data-el="LL-SETUPS-SUB"><Sub q="Average result a signal over the next 60 trading days, after cost, with the range it could plausibly sit in" f={nl} /></span>}>
      <div className="ll-rows" data-el="LL-SETUPS-ROWS">
        {rows.map((r) => (
          <div key={`${r.id}.${r.k}`} className={`ll-row ${r.cls}${r.few ? " is-few" : ""}`} data-el="LL-SETUP" data-finding={r.id} data-key={`${r.k}.mean_pct`} data-v={r.mean} data-lo-key={`${r.k}.lo`} data-lo={r.lo} data-hi-key={`${r.k}.hi`} data-hi={r.hi}>
            <span className="ll-rl2"><span data-share="label">{r.label}</span><Stamp f={r.f} k={r.k} /></span>
            <span className="ll-track"><i className="ll-ref" style={{ left: `${P(ref)}%` }} /><i className="ll-z" style={{ left: `${P(0)}%` }} />{!r.few && <><i className="ll-rng" style={{ left: `${P(r.lo)}%`, width: `${P(r.hi) - P(r.lo)}%` }} /><i className="ll-dot" style={{ left: `${P(r.mean)}%` }} /></>}</span>
            <b className="ll-rv">{r.few ? "not enough" : `${sg(r.mean, 2)}%`}</b>
          </div>))}
      </div>
      <p className="dc-legend"><span><i className="ll-key-dot" />average a signal</span><span><i className="ll-key-rng" />its plausible range</span><span><i className="ll-key-ref" />a leader's first signal, <b data-finding={tr.id} data-key="leader.mean_pct" data-v={ref}>{sg(ref, 2)}%</b></span></p>
      <p className="lw-say" data-el="LL-SETUPS-SAY">None clears its comparison by the pre-set margin. A stock listed under 63 sessions is still invisible to the evening engines.</p>
      <Not f={nl} more={tr.caveat} />
    </Card>);
}

export function LongCards({ G }: { G: (id: string) => F }) {
  if (!G("long_accounts") && !G("momentum_15y")) return null;
  return (<><Accounts G={G} /><Momentum G={G} /><Soften G={G} /><Setups G={G} /></>);
}
