/** Forward paper ledger (12 Nov 2026): three frozen rules graded every evening by web/tools/paper_ledger.py. No real orders.
 *  One column per rule: progress to the 30 closed trades the read rule needs, then one row per name on a shared scale
 *  (move since the paper entry, stop tick, zero line). Rows signalled before the freeze are grey and never counted. */
export interface PaperRow { engine: string; sym: string; signal_date: string; window: "forward" | "gap"; status: "waiting" | "no entry" | "open" | "closed"; signal_high?: number; stop: number; entry?: number; ret_pct?: number; vs_avg_net_pct?: number; exit?: string; sessions?: number }
export interface PaperSum { engine: string; label: string; window: string; signals: number; waiting: number; no_entry: number; open: number; closed: number; stopped: number; avg_net_pct: number | null; avg_vs_avg_net_pct: number | null; read_at: number }
export interface PaperFile { _meta: { session: string; frozen_on: string; cost_pct: number; read_rule: string; exit_rule: string }; summary: PaperSum[]; rows: PaperRow[] }
const LO = -10, HI = 16, pos = (v: number) => `${(100 * (Math.max(LO, Math.min(HI, v)) - LO)) / (HI - LO)}%`;
const sg = (v: number) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}%`;
const rs = (v: number | undefined) => v == null ? "–" : `₹${v >= 1000 ? Math.round(v).toLocaleString("en-IN") : v.toFixed(v >= 100 ? 1 : 2)}`;
const HOW: Record<string, string> = { A_CORE: "Buy at the next close, only if it ends above the first push’s high", ENGINE_B: "Buy at the next open", AVWAP: "Buy at the next open" };
const MAXR = 9;

function Row({ r, onOpen }: { r: PaperRow; onOpen: (s: string) => void }) {
  const live = r.status === "open" || r.status === "closed", ret = r.ret_pct ?? 0, stopPct = live && r.entry ? (r.stop / r.entry - 1) * 100 : null;
  const word = r.status === "waiting" ? (r.engine === "A_CORE" ? `needs a close above ${rs(r.signal_high)}` : "buys at the next open") : r.status === "no entry" ? "weak second day, skipped"
    : r.status === "open" ? `${sg(ret)} in ${r.sessions} ${r.sessions === 1 ? "session" : "sessions"}` : `${sg(ret)} · ${r.exit === "10 sessions" ? "sold at the 10th session close" : "stopped out"}, ${r.sessions} sessions`;
  return (
    <div className={`dc-pp-r is-${r.status.replace(" ", "-")}${r.window === "gap" ? " is-gap" : ""}`} data-sym={r.sym} data-engine={r.engine} data-date={r.signal_date} data-status={r.status} data-ret={r.ret_pct ?? ""}>
      <button type="button" className="dc-fw-s" onClick={() => onOpen(r.sym)} title={`${r.sym}: signal on the ${r.signal_date} close; stop ${rs(r.stop)}${r.entry ? `; paper entry ${rs(r.entry)}` : ""}`}>{r.sym}</button>
      <span className="dc-pp-t" aria-hidden="true">
        <i className="dc-pp-zero" style={{ left: pos(0) }} />
        {stopPct != null && <i className="dc-pp-stop" style={{ left: pos(stopPct) }} />}
        {live && <i className={`dc-pp-bar ${ret >= 0 ? "is-up" : "is-dn"}`} style={ret >= 0 ? { left: pos(0), width: `calc(${pos(ret)} - ${pos(0)})` } : { left: pos(ret), width: `calc(${pos(0)} - ${pos(ret)})` }} />}
        {live && <i className={`dc-pp-dot ${ret >= 0 ? "is-up" : "is-dn"}${r.status === "closed" ? " is-closed" : ""}`} style={{ left: pos(ret) }} />}
      </span>
      <span className="dc-pp-w" data-share="label">{word}</span>
    </div>);
}

export function PaperLedger({ p, onOpen }: { p: PaperFile; onOpen: (s: string) => void }) {
  const fw = p.summary.filter((s) => s.window === "forward");
  return (
    <div className="dc-pp" data-el="DC-PAPER-COLS">
      {fw.map((s) => { const rows = p.rows.filter((r) => r.engine === s.engine), order = { open: 0, waiting: 1, closed: 2, "no entry": 3 } as const;
        const shown = [...rows].sort((a, b) => Number(a.window === "gap") - Number(b.window === "gap") || order[a.status] - order[b.status] || (b.ret_pct ?? -99) - (a.ret_pct ?? -99)).slice(0, MAXR);
        return (
          <div className="dc-pp-col" key={s.engine} data-engine={s.engine} data-closed={s.closed} data-open={s.open} data-waiting={s.waiting}>
            <h3 className="dc-h3">{s.label}</h3>
            <p className="dc-sub" data-share="label">{HOW[s.engine]}</p>
            <div className="dc-pp-prog" title={p._meta.read_rule}><span><i style={{ width: `${Math.min(100, (100 * s.closed) / s.read_at)}%` }} /></span><b>{s.closed} of {s.read_at} trades closed</b></div>
            <p className="dc-pp-res" data-share="label">{s.closed ? <>So far <b className={(s.avg_vs_avg_net_pct ?? 0) >= 0 ? "is-up" : "is-dn"}>{sg(s.avg_vs_avg_net_pct ?? 0)}</b> a trade against the average stock over the same sessions, after cost</> : <>No result yet · {s.open} running · {s.waiting} waiting for entry</>}</p>
            {shown.map((r) => <Row key={`${r.sym}${r.signal_date}`} r={r} onOpen={onOpen} />)}
            {rows.length > shown.length && <p className="dc-sub" data-share="label">+{rows.length - shown.length} more in the ledger file</p>}
          </div>); })}
    </div>);
}
