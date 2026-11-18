/* PAPER ACCOUNTS (17 Nov 2026; four more on 18 Nov). Rs 1,50,000 paper accounts run forward by fixed rules: three "ride the leaders" accounts
   (paper_portfolio_leaders.json, web/tools/paper_portfolio_leaders.py), "leaders on a dip" (paper_portfolio_dip.json,
   web/tools/paper_portfolio_dip.py) and four from edge hunt D (paper_portfolio_core.json, web/tools/paper_portfolio_core.py). PAPER ONLY: nothing here places an order.
   Each account answers three questions with a picture: what would it buy at the next open (price ladders), is it ahead of simply
   holding every stock (two lines from the same start), and how did its trades end (one square per trade).
   Display only: every number is the file's own (verify: tools/ux_overhaul/verify_accounts_clean.cjs). A missing file draws one plain line. */
import { useEffect, useState } from "react";
import { loadJson } from "@/lib/fileMeta";
import { dayShort } from "./polyRead";
import "./paper-accounts.css";

type J = Record<string, unknown>;
interface Order { sym: string; rank?: number; rsi2?: number; shares: number; estimated_entry: number; exit_price: number; risk_rs: number; value_rs: number }
interface Hold { sym: string; shares: number; exit_if_below: number; sell_at_next_open?: boolean }
interface Trade { sym: string; status: "closed" | "open"; signal_date: string; fill_date: string; exit_date?: string; result_rs?: number; result_pct?: number; net_r?: number; result_rs_now?: number; exit_reason?: string }
interface Tonight { orders: Order[]; none_because?: string; holding?: Hold[]; signal_evening?: string; market_state?: string; account_equity_rs?: number }
interface Counters { weeks_run: number; closed_trades: number; open_positions: number; end_equity_rs: number; return_pct: number; hold_every_seasoned_stock_pct: number | null; max_drawdown_pct: number; win_rate_pct?: number | null; study?: { win_rate_pct_per_trade?: number }; plus5r_trades?: number }
export interface Pf { id: string; rule: string; status: string; first_signal_evening: string | null; first_entry_session: string | null; counters: Counters; tonight: Tonight; trades: Trade[]; equity: [string, number, number | null][] }
interface Doc { _meta: { session: string; paper_only?: boolean; preview_not_counted?: J }; portfolios: Pf[] }

const FILES = ["paper_portfolio_leaders.json", "paper_portfolio_dip.json", "paper_portfolio_core.json"] as const;
const NAME: Record<string, [string, string]> = {
  LEADER_ACCOUNT: ["Ride the leaders", "Buys the strongest stocks, cuts losers fast, lets winners run"],
  LEADER_ACCOUNT_GATE: ["Ride the leaders, sit out falling markets", "The same, but no new buys while the market is falling"],
  LEADER_ACCOUNT_ATR2: ["Ride the leaders, wider exit", "The same, with more room before it gives up on a stock"],
  LEADER_DIP_ACCOUNT: ["Leaders on a dip", "Buys a strong stock after a sharp dip, sells the first bounce"],
  LEADER_CORE20: ["Ride the leaders, keep a core", "Sells half at 3x the risk, then holds the rest until the trend breaks"],
  LEADER_WIDE: ["Ride the leaders, never a tight exit", "The first account, with the exit price at least 3.5% away"],
  DIP_CORE20_WIDE: ["Leaders after a pullback, keep a core", "Strong stocks off their high, room to breathe, half held for the trend"],
  GAP_CORE20: ["Gap up that held, keep a core", "Buys the day after a 5% gap that did not fade, half held for the trend"],
};
const START = 150000;
const inr = (v: number) => `${v < 0 ? "−" : ""}₹${Math.abs(Math.round(v)).toLocaleString("en-IN")}`;
const px = (v: number) => `₹${v.toLocaleString("en-IN", { maximumFractionDigits: v >= 1000 ? 0 : 2 })}`;
const sg = (v: number, d = 1) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`;

export function usePaperAccounts(): { pfs: Pf[]; session: string | null; missing: string[] } | undefined {
  const [v, setV] = useState<{ pfs: Pf[]; session: string | null; missing: string[] } | undefined>(undefined);
  useEffect(() => {
    let live = true;
    void Promise.all(FILES.map((f) => loadJson<Doc>(f))).then((docs) => {
      if (!live) return;
      const ok = docs.map((d) => (d && typeof d === "object" && Array.isArray(d.portfolios) ? d : null));
      setV({ pfs: ok.flatMap((d) => d?.portfolios ?? []), session: ok.map((d) => d?._meta?.session ?? null).filter(Boolean).sort().pop() ?? null, missing: FILES.filter((_, i) => !ok[i]) });
    });
    return () => { live = false; };
  }, []);
  return v;
}

/* ---- is it ahead of holding every stock? two lines from the same Rs 1,50,000, ends labelled ---- */
function Lines({ pf }: { pf: Pf }) {
  const eq = pf.equity, W = 340, H = 136, L = 4, R = 106, T = 10, B = 18;
  if (eq.length < 2) {
    return <div className="pa-lines is-empty" data-el="PA-LINES" data-points={eq.length}><span>{pf.first_entry_session ? `The line starts with the first buys, ${dayShort(pf.first_entry_session)} open` : pf.first_signal_evening ? `First buys at the next open after ${dayShort(pf.first_signal_evening)}` : "Not started yet: its first evening has not traded"}</span></div>;
  }
  const a = eq.map((r) => r[1]), h = eq.map((r) => r[2] ?? START), all = [...a, ...h, START];
  const lo = Math.min(...all), hi = Math.max(...all), pad = Math.max((hi - lo) * 0.12, START * 0.004), y0 = lo - pad, y1 = hi + pad;
  const X = (i: number) => L + (i / (eq.length - 1)) * (W - L - R), Y = (v: number) => T + (1 - (v - y0) / (y1 - y0)) * (H - T - B);
  const path = (s: number[]) => s.map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join("");
  const ea = a[a.length - 1]!, eh = h[h.length - 1]!, xe = X(eq.length - 1);
  let ya = Y(ea), yh = Y(eh); if (Math.abs(ya - yh) < 13) { const m = (ya + yh) / 2, up = ea >= eh ? -1 : 1; ya = m + up * 6.5; yh = m - up * 6.5; }
  return (
    <svg className="pa-lines" data-el="PA-LINES" data-points={eq.length} data-end={ea} data-hold={eh} viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`Account ${inr(ea)} against ${inr(eh)} for holding every stock, from ${dayShort(eq[0]![0])} to ${dayShort(eq[eq.length - 1]![0])}`}>
      <line className="pa-base" x1={L} x2={W - R} y1={Y(START)} y2={Y(START)} />
      <path className="pa-hold" d={path(h)} /><path className="pa-acct" d={path(a)} />

      <circle className="pa-hold-dot" cx={xe} cy={Y(eh)} r={3} /><circle className="pa-acct-dot" cx={xe} cy={Y(ea)} r={4} />
      <text className="pa-end is-acct" x={xe + 8} y={ya + 4}>{inr(ea)}</text><text className="pa-end is-hold" x={xe + 8} y={yh + 4}>{inr(eh)} held</text>
      <text className="pa-ax" x={L} y={H - 3}>{dayShort(eq[0]![0])}: ₹1,50,000 (flat line)</text><text className="pa-ax is-r" x={W - R} y={H - 3}>{dayShort(eq[eq.length - 1]![0])}</text>
    </svg>);
}

/* ---- how did its trades end? one bar per trade, oldest left: up = money made, down = money lost, height = rupees. Open trades hollow.
   The shape is the point: a few tall winners over many small losses, or many small wins with the odd deeper loss. ---- */
function Tape({ pf }: { pf: Pf }) {
  const cl = pf.trades.filter((t) => t.status === "closed"), op = pf.trades.filter((t) => t.status === "open"), wins = cl.filter((t) => (t.result_rs ?? 0) > 0).length;
  const study = pf.counters.study?.win_rate_pct_per_trade;
  if (!cl.length && !op.length) return <p className="pa-tape-say" data-el="PA-TAPE" data-closed={0}>No trades yet.</p>;
  const bars = [...cl.slice(-160).map((t) => ({ v: t.result_rs ?? 0, open: false, t })), ...op.map((t) => ({ v: t.result_rs_now ?? 0, open: true, t }))];
  const W = 340, H = 74, hi = Math.max(1, ...bars.map((b) => b.v)), lo = Math.min(-1, ...bars.map((b) => b.v)), z = 4 + (hi / (hi - lo)) * (H - 8), k = (H - 8) / (hi - lo);
  const bw = Math.min(9, W / bars.length), gap = bw > 3 ? 1 : 0.4;
  const best = cl.reduce((m, t) => Math.max(m, t.result_rs ?? 0), 0), worst = cl.reduce((m, t) => Math.min(m, t.result_rs ?? 0), 0);
  return (
    <div className="pa-tape" data-el="PA-TAPE" data-closed={cl.length} data-wins={wins} data-open={op.length} data-best={best} data-worst={worst}>
      <svg className="pa-bars" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${wins} of ${cl.length} finished trades made money; biggest gain ${inr(best)}, biggest loss ${inr(worst)}; ${op.length} still open`}>
        {bars.map((b, i) => { const h = Math.max(1.2, Math.abs(b.v) * k); return (
          <rect key={i} className={b.open ? "is-open" : b.v > 0 ? "is-win" : "is-loss"} x={i * bw} width={Math.max(0.8, bw - gap)} y={b.v > 0 ? z - h : z} height={h}>
            <title>{b.open ? `${b.t.sym}: open, ${inr(b.v)} so far` : `${b.t.sym}: ${sg(b.t.result_pct ?? 0)}% (${inr(b.v)}), out ${dayShort(b.t.exit_date)}`}</title></rect>); })}
        <line className="pa-zero" x1={0} x2={W} y1={z} y2={z} />
      </svg>
      <p className="pa-tape-say">{cl.length ? <><b>{wins} of {cl.length}</b> finished trades made money{cl.length >= 10 ? ` (${Math.round((100 * wins) / cl.length)}%)` : ""}. Best {inr(best)}, worst {inr(worst)}</> : "No finished trade yet"}
        {op.length ? `; ${op.length} open` : ""}{study ? <span title="edge hunt C, per trade, 2025-06-17 to 2026-09-15">. The study saw {Math.round(study)} of 100 win</span> : null}.</p>
    </div>);
}

/* ---- what would it buy at the next open? one ladder per order: exit-if-wrong price on the left, buy price on the right ---- */
function Orders({ pf, equity }: { pf: Pf; equity: number }) {
  const t = pf.tonight, hold = t.holding ?? [], sell = hold.filter((h) => h.sell_at_next_open);
  return (
    <div className="pa-orders" data-el="PA-ORDERS" data-n={t.orders.length} data-evening={t.signal_evening ?? ""}>
      <h4>At the next open{t.signal_evening ? <em> · plan from the {dayShort(t.signal_evening)} close</em> : null}</h4>
      {sell.length > 0 && <p className="pa-sell" data-el="PA-SELL"><b>Sell</b> {sell.map((h) => `${h.sym} (${h.shares})`).join(", ")}: bounced</p>}
      {t.orders.length === 0 ? <p className="pa-none" data-el="PA-NONE">No buy: {t.none_because ?? "nothing qualifies"}.</p>
        : t.orders.map((o) => {
          const gap = 100 * (1 - o.exit_price / o.estimated_entry), share = (100 * o.value_rs) / equity;
          return (
            <div key={o.sym} className="pa-order" data-el="PA-ORDER" data-sym={o.sym} data-shares={o.shares} data-entry={o.estimated_entry} data-exit={o.exit_price} data-risk={o.risk_rs} data-value={o.value_rs}>
              <div className="pa-o-top"><b>Buy {o.sym}</b><span>{o.shares} shares · {inr(o.value_rs)} · {Math.round(share)}% of the account</span></div>
              <div className="pa-ladder" role="img" aria-label={`Buy near ${px(o.estimated_entry)}; exit if it falls to ${px(o.exit_price)}, ${gap.toFixed(1)}% lower; ${inr(o.risk_rs)} at risk`}>
                <div className="pa-l-track"><i className="pa-l-bar" /></div>
                <div className="pa-l-lab"><span>exit if below <b>{px(o.exit_price)}</b></span><em>{gap.toFixed(1)}% lower</em><span>buy near <b>{px(o.estimated_entry)}</b></span></div>
              </div>
              <div className="pa-o-risk">Loss if wrong: <b>{inr(o.risk_rs)}</b> ({(100 * o.risk_rs / equity).toFixed(1)}% of the account)</div>
            </div>);
        })}
      {hold.length > 0 && <p className="pa-hold-l" data-el="PA-HOLDING">Holding {hold.length}: {hold.slice(0, 8).map((h) => h.sym).join(", ")}</p>}
    </div>);
}

function Meter({ label, have, need }: { label: string; have: number; need: number }) {
  return <div className="pa-meter" title={`${have} of ${need}`}><span>{label}</span><i><b style={{ width: `${Math.min(100, (100 * have) / need)}%` }} /></i><em>{have} of {need}</em></div>;
}

function Account({ pf, compact }: { pf: Pf; compact?: boolean }) {
  const c = pf.counters, [name, what] = NAME[pf.id] ?? [pf.id, ""], eq = c.end_equity_rs ?? START, started = pf.equity.length > 0;
  const vs = c.hold_every_seasoned_stock_pct === null || c.hold_every_seasoned_stock_pct === undefined ? null : c.return_pct - c.hold_every_seasoned_stock_pct;
  const need = /(\d+) weeks and (\d+) closed/.exec(pf.status), stopped = pf.status === "stopped";
  return (
    <article className={`pa-acct-card${stopped ? " is-stopped" : ""}`} data-el="PA-ACCOUNT" data-id={pf.id} data-equity={eq} data-return={c.return_pct} data-closed={c.closed_trades} data-open={c.open_positions} data-status={pf.status}>
      <header><h3>{name}</h3><p>{what}</p></header>
      <div className="pa-hero">
        <b className="pa-val" data-el="PA-VALUE">{inr(eq)}</b>
        <span className={`pa-vs${vs === null ? "" : vs >= 0 ? " is-up" : " is-dn"}`} data-el="PA-VS">
          {!started ? "starts at ₹1,50,000" : vs === null ? `${sg(c.return_pct)}%` : `${sg(c.return_pct)}% · ${Math.abs(vs).toFixed(1)} points ${vs >= 0 ? "ahead of" : "behind"} holding every stock`}</span>
      </div>
      <Lines pf={pf} />
      <Orders pf={pf} equity={pf.tonight.account_equity_rs ?? eq} />
      {!compact && <Tape pf={pf} />}
      {!compact && (need ? <div className="pa-meters" data-el="PA-METERS"><p>Too early to judge. First check after:</p><Meter label="weeks run" have={c.weeks_run} need={Number(need[1])} /><Meter label="finished trades" have={c.closed_trades} need={Number(need[2])} /></div>
        : <p className={`pa-status${stopped ? " is-stopped" : ""}`} data-el="PA-STATUS">{pf.status}</p>)}
      {!compact && started && <p className="pa-dd" data-el="PA-DD">Deepest fall so far {sg(c.max_drawdown_pct)}%</p>}
    </article>);
}

export function PaperAccounts({ compact, el = "PA" }: { compact?: boolean; el?: string }) {
  const v = usePaperAccounts();
  if (v === undefined) return <p className="dc-empty" data-el={el} data-kind="loading">Loading the paper accounts…</p>;
  if (!v.pfs.length) return <p className="dc-empty" data-el={el} data-missing="1">Paper accounts are not built yet (paper_portfolio_leaders.json, paper_portfolio_dip.json, paper_portfolio_core.json). The evening run writes them.</p>;
  return (
    <div className="pa" data-el={el} data-accounts={v.pfs.length} data-session={v.session ?? ""} data-compact={compact ? "1" : "0"}>
      <p className="pa-note" data-el="PA-NOTE">Paper only: no order is placed. Each account starts with ₹1,50,000 and follows one fixed rule every evening. Tested on 2011 to 2025 prices on 18 Nov: none of these rules beat simply holding every stock. Kept running as a record, not as a recommendation.</p>
      <div className="pa-grid">{v.pfs.map((pf) => <Account key={pf.id} pf={pf} compact={compact} />)}</div>
      {v.missing.length > 0 && <p className="dc-empty" data-missing="1">Not built tonight: {v.missing.join(", ")}.</p>}
    </div>);
}
