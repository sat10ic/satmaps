/* DESK stalk board (12 Nov 2026, owner: "difficult to decide what's worth stalking for a few days, or even taking an early risk").
   Two charts from stalk.json (web/tools/build_stalk.py):
   StalkMap  : strong stocks still UNDER their trigger. Across = tightness (last 3 days' span in normal days, tighter to the right),
               up = straightness (percentile of liquid stocks), dot size = normal daily range, filled = its theme has quiet buying
               and has not moved yet. Below it one row a name: where the score comes from, how far under the trigger, the early stop.
   ThemeMap  : themes. Across = the median member's 10-session move against the median liquid stock, up = share of members with
               quiet buying. Top-left = money arriving before the price.
   The score orders attention; only "strong" and theme breadth have measured evidence in this repo and the card says so. Display only. */
import { tipProps, useTip } from "./dash";

export interface StalkPart { k: string; points: number; max: number; why: string }
export interface StalkRow { s: string; theme: string | null; score: number; parts: StalkPart[]; last: number; trigger: number; below_adr: number; adr_pct: number; coil3_adr: number; linear_pct: number | null; rs63: number; quiet_signs: number; early_stop_pct: number; plan_stop_pct: number | null; quiet_run: number; theme_state: string | null; early_entry_tested: boolean; days_on_list: number }
export interface StalkTheme { theme: string; n: number; quiet_n: number; quiet_pct: number; move10_pct: number | null; strong_pct: number; state: string; stalk_names: string[] }
export interface StalkFile { _meta?: { session?: string; note?: string; ledger_sessions?: number }; evidence?: Record<string, string>; gates?: string; counts?: { liquid: number; passed_gates: number; listed: number; themes: number; themes_quiet_unmoved: number };
  early_entry?: { name: string; regime: string; verdict: string; mean_net_r: number; n: number } | null; theme_cuts?: { quiet_pct_top_quarter: number; market_move10_pct: number; rule: string }; sign_rule?: string; stocks?: StalkRow[]; themes?: StalkTheme[] }

const n2 = (v: number) => v.toLocaleString("en-IN", { maximumFractionDigits: v >= 1000 ? 0 : 2 });
type Box = { x0: number; y0: number; x1: number; y1: number };
const hit = (p: Box, q: Box) => p.x0 < q.x1 && p.x1 > q.x0 && p.y0 < q.y1 && p.y1 > q.y0;
/* each label takes the first free spot around its dot (right, left, above, below) */
function placeLabels(pts: { id: string; cx: number; cy: number; r: number; text: string }[], b: Box) {
  const boxes: Box[] = pts.map((q) => ({ x0: q.cx - q.r - 1, y0: q.cy - q.r - 1, x1: q.cx + q.r + 1, y1: q.cy + q.r + 1 })); const out = new Map<string, { x: number; y: number; a: "start" | "end" | "middle" }>();
  for (const q of pts) { const w = q.text.length * 7.2 + 4, g = q.r + 5;
    const c: { x: number; y: number; a: "start" | "end" | "middle"; b: Box }[] = [
      { x: q.cx + g, y: q.cy + 4, a: "start", b: { x0: q.cx + g - 2, y0: q.cy - 8, x1: q.cx + g + w, y1: q.cy + 8 } }, { x: q.cx - g, y: q.cy + 4, a: "end", b: { x0: q.cx - g - w, y0: q.cy - 8, x1: q.cx - g + 2, y1: q.cy + 8 } },
      { x: q.cx, y: q.cy - g, a: "middle", b: { x0: q.cx - w / 2, y0: q.cy - g - 13, x1: q.cx + w / 2, y1: q.cy - g + 2 } }, { x: q.cx, y: q.cy + g + 11, a: "middle", b: { x0: q.cx - w / 2, y0: q.cy + g - 2, x1: q.cx + w / 2, y1: q.cy + g + 13 } },
      { x: q.cx + g, y: q.cy + 18, a: "start", b: { x0: q.cx + g - 2, y0: q.cy + 7, x1: q.cx + g + w, y1: q.cy + 22 } }, { x: q.cx - g, y: q.cy - 10, a: "end", b: { x0: q.cx - g - w, y0: q.cy - 22, x1: q.cx - g + 2, y1: q.cy - 7 } }];
    const ok = c.find((k) => k.b.x0 > b.x0 && k.b.x1 < b.x1 && k.b.y0 > b.y0 && k.b.y1 < b.y1 && !boxes.some((bx) => hit(bx, k.b))) ?? c[0]!; out.set(q.id, ok); boxes.push(ok.b); }
  return out;
}

export function StalkMap({ rows, sel, onPick }: { rows: StalkRow[]; sel: string | null; onPick: (s: string) => void }) {
  const tip = useTip(); const W = 640, H = 290, L = 46, R = 14, T = 22, B = 40;
  const xs = rows.map((r) => r.coil3_adr), x0 = Math.max(2, Math.max(...xs) + 0.15), x1 = Math.min(0.4, Math.min(...xs) - 0.1);   // reversed: tighter to the right
  const ys = rows.map((r) => r.linear_pct ?? 50), y0 = Math.max(0, Math.min(...ys) - 8), y1 = Math.min(100, Math.max(...ys) + 8);
  const X = (v: number) => L + ((x0 - v) / (x0 - x1)) * (W - L - R), Y = (v: number) => T + (1 - (v - y0) / (y1 - y0)) * (H - T - B), Rr = (adr: number) => 4 + Math.min(8, adr);
  const pts = rows.map((r) => ({ id: r.s, cx: X(r.coil3_adr), cy: Y(r.linear_pct ?? 50), r: Rr(r.adr_pct), text: r.s }));
  const lab = placeLabels([...pts].sort((a, b) => b.r - a.r), { x0: L, y0: T - 14, x1: W - R, y1: H - B });
  return (
    <svg className="dc-stalkmap" viewBox={`0 0 ${W} ${H}`} width="100%" role="img" data-el="DC-STALK-MAP" data-n={rows.length} aria-label={`${rows.length} stalk names by tightness and straightness`}>
      <rect x={X(1)} y={T} width={W - R - X(1)} height={H - T - B} className="dc-sm-zone" />
      <text x={W - R - 4} y={T + 14} textAnchor="end" className="dc-tzl is-buy" data-chart-label="1">3 days inside one normal day’s range</text>
      {[y0 + 8, (y0 + y1) / 2, y1 - 8].map((v) => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} className="dc-tgrid" /><text x={L - 6} y={Y(v) + 4} textAnchor="end" className="dc-tick" data-chart-label="1">{Math.round(v)}</text></g>)}
      {[1.5, 1, 0.5].filter((v) => v < x0 && v > x1).map((v) => <g key={v}><line x1={X(v)} x2={X(v)} y1={H - B} y2={H - B + 5} className="dc-tax is-trig" /><text x={X(v)} y={H - B + 18} textAnchor="middle" className="dc-tick" data-chart-label="1">{v}×</text></g>)}
      <text x={6} y={12} className="dc-tick" data-chart-label="1">straighter ↑ (of 100 liquid stocks)</text>
      <text x={W - R} y={H - 5} textAnchor="end" className="dc-tick" data-chart-label="1">tighter → last 3 days’ span, in normal days</text><text x={L} y={H - 5} className="dc-tick" data-chart-label="1">dot size = normal daily range</text>
      {rows.map((r) => { const p = pts.find((q) => q.id === r.s)!, lb = lab.get(r.s)!, hot = !!r.theme_state?.startsWith("quiet buying, price"); return (
        <g key={r.s} className={`dc-smdot${hot ? " is-hot" : ""}${sel === r.s ? " is-sel" : ""}`} data-sym={r.s} data-x={r.coil3_adr} data-y={r.linear_pct ?? ""} data-hot={hot ? 1 : 0} tabIndex={0} role="button" onClick={() => onPick(r.s)} onKeyDown={(e) => { if (e.key === "Enter") onPick(r.s); }}
          {...tipProps(tip, `${r.s} · stalk score ${r.score}`, [[`${r.coil3_adr}× a normal day`, "last 3 days’ span"], [r.linear_pct == null ? "not read" : `straighter than ${r.linear_pct} in 100`, "trend"], [`${r.adr_pct}%`, "normal daily range"], [`${r.below_adr} normal days`, "under its trigger"], [r.theme ?? "not read", "theme"], [r.theme_state ?? "theme too small to judge", "theme money"]])}>
          <circle cx={p.cx} cy={p.cy} r={p.r} /><text x={lb.x} y={lb.y} textAnchor={lb.a} data-chart-label="1">{r.s}</text>
        </g>); })}
    </svg>
  );
}

const SEG = ["strong", "tight", "linear", "quiet buying", "theme"];
export function StalkRows({ rows, sel, onPick, onOpen }: { rows: StalkRow[]; sel: string | null; onPick: (s: string) => void; onOpen: (s: string) => void }) {
  const tip = useTip();
  return (
    <div className="dc-stalkrows" data-el="DC-STALK-ROWS" role="list">
      <div className="dc-sr is-head" aria-hidden="true"><span /><span className="dc-sr-key">{SEG.map((k, i) => <i key={k}><b className={`q${i}`} />{k}</i>)}</span><span>under trigger</span><span>early stop</span><span>on list</span></div>
      {rows.map((r) => (
        <div key={r.s} role="listitem" className={`dc-sr${sel === r.s ? " is-sel" : ""}`} data-sym={r.s} data-score={r.score} data-days={r.days_on_list} onPointerEnter={() => onPick(r.s)}>
          <button type="button" className="dc-sr-s" onClick={() => onOpen(r.s)} title={`${r.s}: last ${n2(r.last)}, trigger ${n2(r.trigger)}. ${r.theme ?? ""}`}>{r.s}<i>{r.score}</i></button>
          <span className="dc-sr-bar" role="img" aria-label={`stalk score ${r.score} of 100`}>{SEG.map((k, i) => { const p = r.parts.find((q) => q.k === k); return <i key={k} className={`q${i}`} style={{ width: `${p?.points ?? 0}%` }} data-k={k} data-points={p?.points ?? 0} tabIndex={0} {...tipProps(tip, `${k}: ${p?.points ?? 0} of ${p?.max ?? 0}`, [[p?.why ?? ""]])} />; })}</span>
          <span className="dc-sr-n" title="Normal days from the last close up to its trigger">{r.below_adr.toFixed(2)} days<em className="dc-sr-m"> under</em></span>
          <span className={`dc-sr-n${r.plan_stop_pct != null && r.early_stop_pct < r.plan_stop_pct ? " is-tight" : ""}`} title={`A stop under the last 3 days’ low is at most ${r.early_stop_pct}% away${r.plan_stop_pct != null ? `; the trigger plan’s stop is ${r.plan_stop_pct}% away` : ""}${r.early_entry_tested ? ". This name has a flat-base early-entry plan, a type with a tested edge here." : ""}`}><em className="dc-sr-m">stop </em>≤ {r.early_stop_pct.toFixed(1)}%{r.early_entry_tested && <b className="dc-sr-t" aria-label="tested early-entry type" />}</span>
          <span className="dc-sr-n" title={`${r.quiet_run} quiet closes in a row`}>day {r.days_on_list}</span>
        </div>))}
    </div>
  );
}

export function ThemeMap({ themes, cuts }: { themes: StalkTheme[]; cuts: StalkFile["theme_cuts"] }) {
  const tip = useTip(); const W = 520, H = 300, L = 40, R = 14, T = 22, B = 38;
  const t = themes.filter((x) => x.move10_pct != null); if (!t.length || !cuts) return <p className="dc-none" data-missing="1">Theme money not read tonight.</p>;
  const mx = t.map((x) => x.move10_pct!), x0 = Math.min(...mx, cuts.market_move10_pct) - 1.5, x1 = Math.max(...mx, cuts.market_move10_pct) + 1.5, y1 = Math.max(60, ...t.map((x) => x.quiet_pct)) + 8;
  const X = (v: number) => L + ((v - x0) / (x1 - x0)) * (W - L - R), Y = (v: number) => T + (1 - v / y1) * (H - T - B), Rr = (n: number) => 3.5 + Math.sqrt(n) * 1.3;
  const run3 = t.filter((x) => x.state === "quiet buying, already moving").sort((p, q) => q.quiet_pct - p.quiet_pct).slice(0, 3).map((x) => x.theme);
  const named = t.filter((x) => x.state.startsWith("quiet buying, price") || x.stalk_names.length > 0 || run3.includes(x.theme));   // the rest are named on hover
  const pts = named.map((x) => ({ id: x.theme, cx: X(x.move10_pct!), cy: Y(x.quiet_pct), r: Rr(x.n), text: x.theme.length > 24 ? `${x.theme.slice(0, 22)}…` : x.theme }));
  const lab = placeLabels([...pts].sort((a, b) => Number(named.find((x) => x.theme === b.id)!.state.startsWith("quiet buying, price")) - Number(named.find((x) => x.theme === a.id)!.state.startsWith("quiet buying, price"))), { x0: L, y0: T - 12, x1: W - R, y1: H - B });
  return (
    <svg className="dc-thememap" viewBox={`0 0 ${W} ${H}`} width="100%" role="img" data-el="DC-THEME-MAP" data-share="labels" data-n={t.length} aria-label={`${t.length} themes by 10-session move and share of members with quiet buying`}>
      <rect x={L} y={T} width={X(cuts.market_move10_pct) - L} height={Y(cuts.quiet_pct_top_quarter) - T} className="dc-sm-zone" />
      <text x={L + 6} y={T + 14} className="dc-tzl is-buy" data-chart-label="1">quiet buying, price not moved yet</text>
      <line x1={X(cuts.market_move10_pct)} x2={X(cuts.market_move10_pct)} y1={T} y2={H - B + 5} className="dc-tax" /><text x={X(cuts.market_move10_pct)} y={H - B + 18} textAnchor="middle" className="dc-tick" data-chart-label="1">median stock {cuts.market_move10_pct >= 0 ? "+" : "−"}{Math.abs(cuts.market_move10_pct).toFixed(1)}%</text>
      <line x1={L} x2={W - R} y1={Y(cuts.quiet_pct_top_quarter)} y2={Y(cuts.quiet_pct_top_quarter)} className="dc-tax" />
      {[0, Math.round(y1 / 2 / 10) * 10].map((v) => <text key={v} x={L - 6} y={Y(v) + 4} textAnchor="end" className="dc-tick" data-chart-label="1">{v}%</text>)}
      <text x={6} y={12} className="dc-tick" data-chart-label="1">members with quiet buying ↑</text><text x={W - R} y={H - 5} textAnchor="end" className="dc-tick" data-chart-label="1">group’s 10-session move →</text>
      {t.map((x) => { const st = x.state.startsWith("quiet buying, price") ? "is-hot" : x.state.startsWith("quiet buying") ? "is-run" : "is-none"; const lb = lab.get(x.theme), p = pts.find((q) => q.id === x.theme); return (
        <g key={x.theme} className={`dc-tmdot ${st}`} data-theme={x.theme} data-state={x.state} data-q={x.quiet_pct} data-m={x.move10_pct} tabIndex={0}
          {...tipProps(tip, x.theme, [[`${x.quiet_n} of ${x.n} members`, "show quiet buying"], [`${x.move10_pct! >= 0 ? "+" : "−"}${Math.abs(x.move10_pct!).toFixed(1)}%`, "median member, 10 sessions"], [`${x.strong_pct}%`, "members that are strong"], [x.state, "read"], ...(x.stalk_names.length ? [[x.stalk_names.join(", "), "on the stalk list"] as [string, string]] : [])])}>
          <circle cx={X(x.move10_pct!)} cy={Y(x.quiet_pct)} r={Rr(x.n)} />{lb && p && <text x={lb.x} y={lb.y} textAnchor={lb.a} data-chart-label="1">{p.text}</text>}
        </g>); })}
    </svg>
  );
}
