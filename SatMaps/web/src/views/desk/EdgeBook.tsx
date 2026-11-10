/* DESK edge book (10 Nov 2026): which setup types have an after-cost backtested edge in tonight's market, and which of
   tonight's names belong to them. One small multiple per setup type (question: "which of these N"), same R axis in every tile.
   Data: edge_book.json (web/tools/build_edge_book.py; sources named in its _meta). A lens only: it changes no rank, rule or size.
   Words: "edge here" = the 16-year table's KEEP verdict in tonight's regime (CI low above 0, validation 2020+, after costs).
   Evidence words stay in LAB; this block prints plain words and the count behind them. */
import type { ReactNode } from "react";

export interface EdgeCell { verdict: string; entry: string; exit: string; n: number | null; mean_net_r: number | null; ci_low: number | null; ci_high: number | null; strength: string | null }
export interface EdgeName { s: string; plan: string; state: string | null; pivot: number | null; stop: number | null; px: number | null; dcr: number | null; past_adr: number | null; closed_strong_today: boolean }
export interface EdgeFamily {
  family: string; name: string; tonight_word: string; by_regime: Record<string, EdgeCell>;
  live_15_sessions: { n: number | null; mean_net_r: number | null; ci95: [number, number] | null; status?: string } | null;
  tonight: { with_plan: number; at_trigger: number; closed_strong_today: number; names: EdgeName[] };
}
export interface EdgeBookFile {
  special_session?: string | null;
  regime?: { label: string | null; breadth_pct: number | null; rule?: string };
  table?: { val_start?: string; unit?: string; keep_rule?: string };
  entry_words?: Record<string, string>; exit_words?: Record<string, string>; cautions?: string[];
  families?: EdgeFamily[];
  desk_check?: { rows: { s: string; family: string; tonight_word: string }[]; with_edge_here: number; total: number };
  dip_buy_by_washout_age?: { buckets: { sessions_since_washout: string; n: number; mean_net_r: number; episodes: number; episodes_positive: number; ci90_by_episode: [number, number] }[] } | null;
}

const REGIME_WORD: Record<string, string> = { BULL: "rising", CHOP: "choppy", BEAR: "falling" };
const LO = -0.5, HI = 1.0, W = 120, H = 22; // shared R axis for every tile
const x = (r: number) => ((Math.max(LO, Math.min(HI, r)) - LO) / (HI - LO)) * W;
const signed = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`;

/* The sentence a beginner reads first. Every count is a field of edge_book.json. */
export function edgeSentence(b: EdgeBookFile): string {
  const fams = b.families ?? [];
  const here = fams.filter((f) => f.tonight_word === "edge here");
  const reg = b.regime?.label ? REGIME_WORD[b.regime.label] ?? b.regime.label.toLowerCase() : null;
  const dk = b.desk_check;
  // Owner decision 10 Nov 2026: the watch list is drawn only from these types; the old board's overlap stays in the hover.
  const desk = ".";
  void dk;
  if (!reg) return "Market regime not read tonight: the edge table cannot be matched.";
  if (here.length === 0) return `No setup type has an edge in a ${reg} market: no watch list tonight.`;
  return `${here.length} setup type${here.length === 1 ? " has" : "s have"} an edge in a ${reg} market${desk}`;
}

function Tile({ f, regime, onOpen }: { f: EdgeFamily; regime: string | null; onOpen: (s: string) => void }) {
  const c = regime ? f.by_regime[regime] : undefined;
  const tone = f.tonight_word === "edge here" ? "up" : c && c.ci_high !== null && c.ci_high < 0 ? "down" : "ink";
  const drawn = !!c && c.mean_net_r !== null && c.ci_low !== null && c.ci_high !== null && c.mean_net_r > LO - 1 && c.verdict !== "INSUFFICIENT";
  const names = f.tonight.names.filter((n) => n.closed_strong_today || n.state === "at").slice(0, 3);
  const hover = c
    ? `${f.name}, ${regime} market: ${c.verdict}; ${c.n ?? "no"} trades since 2020, mean ${c.mean_net_r === null ? "n/a" : signed(c.mean_net_r)} R after costs, likely range ${c.ci_low === null ? "n/a" : signed(c.ci_low)} to ${c.ci_high === null ? "n/a" : signed(c.ci_high)}; entry ${c.entry}, exit ${c.exit}${c.strength ? `; ${c.strength}` : ""}`
    : `${f.name}: no row for this market in the edge table`;
  return (
    <div className={`dke-tile is-${tone}${f.tonight_word === "edge here" ? " is-here" : ""}`} data-chart-label="1" data-el="DE-TILE" data-family={f.family} data-word={f.tonight_word} title={hover}>
      <div className="dke-name">{f.name}</div>
      <svg className="dke-plot" viewBox={`0 0 ${W} ${H}`} width="100%" height={H} role="img" aria-label={hover} preserveAspectRatio="none">
        <line x1={x(0)} x2={x(0)} y1={2} y2={H - 2} className="dke-zero" />
        {drawn ? (<>
          <line x1={x(c!.ci_low!)} x2={x(c!.ci_high!)} y1={H / 2} y2={H / 2} className="dke-ci" />
          <circle cx={x(c!.mean_net_r!)} cy={H / 2} r={4} className="dke-dot" />
        </>) : <line x1={4} x2={W - 4} y1={H / 2} y2={H / 2} className="dke-none" />}
      </svg>
      <div className="dke-word">{f.tonight_word === "edge here" && c?.mean_net_r !== null && c ? `${signed(c.mean_net_r!)} R a trade` : f.tonight_word}</div>
      <div className="dke-n">{c?.n ? `n ${c.n.toLocaleString("en-IN")}` : "n 0"}{f.tonight.at_trigger + f.tonight.closed_strong_today > 0 ? ` · ${f.tonight.at_trigger + f.tonight.closed_strong_today} tonight` : ""}</div>
      {f.tonight_word === "edge here" && names.length > 0 && (
        <div className="dke-syms">{names.map((n) => <button key={n.s} type="button" className="dke-sym" onClick={() => onOpen(n.s)} title={`${n.s}: trigger ${n.pivot ?? "n/a"}, stop ${n.stop ?? "n/a"}, last ${n.px ?? "n/a"}${n.closed_strong_today ? "; closed above the trigger in the top 30% of the day's range" : "; at the trigger, not through it"}`}>{n.s}{n.closed_strong_today ? " ●" : ""}</button>)}</div>
      )}
    </div>
  );
}

export function EdgeBook({ book, onNav, onOpen }: { book: EdgeBookFile | null; onNav: (t: string) => void; onOpen: (s: string) => void }): ReactNode {
  if (!book || !book.families) {
    return <section className="desk-block is-wide desk-edge" data-el="D-EDGE" data-desk-block="2"><header className="desk-bt"><h2><span className="desk-num">2</span> What has an edge here?</h2></header><p className="desk-grey" data-missing="1">Edge book not built tonight: run web/tools/build_edge_book.py.</p></section>;
  }
  const regime = book.regime?.label ?? null;
  const fams = book.families.filter((f) => f.family !== "AVWAP_PP" || f.tonight.with_plan > 0);
  const worst = book.dip_buy_by_washout_age?.buckets.find((k) => k.sessions_since_washout === "21+");
  return (
    <section className="desk-block is-wide desk-edge" data-el="D-EDGE" data-desk-block="2" data-regime={regime ?? ""}>
      <header className="desk-bt">
        <h2><span className="desk-num">2</span> What has an edge here?</h2>
        <span className="desk-scope" data-el="DE-SCOPE" title={`${book.regime?.rule ?? ""}. ${book.regime?.breadth_pct ?? "n/a"} in 100 above their 50-day average tonight. Table: every trade since ${book.table?.val_start ?? "2020"}, ${book.table?.unit ?? "net R"}; edge = ${book.table?.keep_rule ?? "CI low above 0"}; n = trades.${book.special_session ? " Tonight was a one-hour special session: closes are thin." : ""}`}>
          backtest since 2020, after costs
        </span>
        <button type="button" className="desk-open" onClick={() => onNav("lab")} data-open="lab">open LAB →</button>
      </header>
      <p className="desk-answer" data-el="DE-ANSWER" title={book.desk_check ? `The watch list below is drawn only from these types. Old desk board: ${book.desk_check.with_edge_here} of ${book.desk_check.total} names belonged to a type with an edge here (${book.desk_check.rows.map((r) => `${r.s} ${r.family}`).join(", ")}).` : undefined}>{edgeSentence(book)}</p>
      <div className="dke-row" data-el="DE-ROW">{fams.map((f) => <Tile key={f.family} f={f} regime={regime} onOpen={onOpen} />)}</div>
      <p className="desk-grey dke-key" data-el="DE-KEY">
        <span title={`${book.entry_words?.E2 ?? ""}. ${book.exit_words?.P6 ?? ""}`}>● closed strong</span>
        {worst && worst.ci90_by_episode[1] < 0 ? <> · <span data-el="DE-AVOID" title={`Leader dip-buy paper ledger: ${worst.n} trades entered 21 or more sessions after a washout day lost ${Math.abs(worst.mean_net_r).toFixed(2)} R a trade; ${worst.episodes_positive} of ${worst.episodes} episodes positive; likely range ${signed(worst.ci90_by_episode[0])} to ${signed(worst.ci90_by_episode[1])}.`}>avoid dip-buys 21+ sessions after a washout ({signed(worst.mean_net_r)} R)</span></> : null}
      </p>
    </section>
  );
}
