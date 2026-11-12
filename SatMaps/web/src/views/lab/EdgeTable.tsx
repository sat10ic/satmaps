/* LAB drawer "Edge table" (10 Nov 2026): the 16-year after-cost trade table behind the DESK's edge book, whole.
   Question: which setup type works in which market, and how far can each cell be trusted?
   Form: one heat cell per setup type x market (many groups, three states), value printed in the cell, tonight's market outlined;
   era columns for the cells the engine audit measured; then the cautions, the dip-buy ledger by washout age, and the
   conviction ledger's grade so far. Data: edge_book.json, conviction_score.json. LAB may print the table's own verdict words. */
import { useEffect, useState } from "react";
import type { EdgeBookFile, EdgeCell } from "../desk/EdgeBook";

interface Eras { disc_2010_19?: [number, number]; val_2020_22?: [number, number]; val_2023_26?: [number, number]; top5_share_pct?: number; next_open_net_r?: number }
interface ScoreFile { status?: string; sessions_logged?: number; bands?: Record<string, Record<string, { n: number; word?: string; mean_excess_pct?: number; beat_list_pct?: number }>>; _meta?: { basis?: string; min_n?: number } }
const REG = ["BULL", "CHOP", "BEAR"] as const;
const REG_WORD: Record<string, string> = { BULL: "rising market", CHOP: "choppy market", BEAR: "falling market" };
const sg = (v: number | null | undefined) => (v == null ? "n/a" : `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`);
const shade = (c: EdgeCell | undefined): string => {
  if (!c || c.mean_net_r == null) return "transparent";
  if (c.verdict === "KEEP") return `rgba(47,125,79,${Math.min(0.85, 0.25 + (c.ci_low ?? 0) * 1.8).toFixed(2)})`;
  if (c.verdict === "REJECT" && (c.ci_high ?? 0) < 0) return "rgba(179,65,43,.45)";
  return "transparent";
};

/* Edge-cell counts (cells with an edge / all cells), shared by EdgeTable, EdgePointer and the clean look. */
export function edgeCounts(b: EdgeBookFile): { keep: number; cells: number } {
  return { keep: (b.families ?? []).reduce((n, f) => n + REG.filter((r) => f.by_regime[r]?.verdict === "KEEP").length, 0), cells: (b.families ?? []).reduce((n, f) => n + REG.filter((r) => f.by_regime[r]).length, 0) };
}
export function EdgeTable() {
  const [b, setB] = useState<EdgeBookFile | null | undefined>(undefined);
  const [sc, setSc] = useState<ScoreFile | null>(null);
  useEffect(() => {
    fetch("/data/edge_book.json").then((r) => (r.ok ? r.json() : null)).then(setB).catch(() => setB(null));
    fetch("/data/conviction_score.json").then((r) => (r.ok ? r.json() : null)).then(setSc).catch(() => setSc(null));
  }, []);
  if (b === undefined) return <p className="lb2-grey">Loading the edge table…</p>;
  if (!b || !b.families) return <p className="lb2-grey" data-missing="1">Edge table not built tonight: run web/tools/build_edge_book.py.</p>;
  const tonight = b.regime?.label ?? null;
  const { keep, cells } = edgeCounts(b);
  const eraRows = b.families.flatMap((f) => REG.flatMap((r) => { const c = f.by_regime[r] as (EdgeCell & { eras?: Eras | null }) | undefined; return c?.eras?.val_2023_26 ? [{ name: f.name, r, c, e: c.eras }] : []; }));
  return (
    <div className="lbe" data-el="LBE">
      <p className="lbe-lead" data-el="LBE-LEAD">{keep} of {cells} setup-and-market cells made money after costs since {b.table?.val_start?.slice(0, 4) ?? "2020"}; tonight is a {tonight ? REG_WORD[tonight] : "market not read"} ({b.regime?.breadth_pct ?? "n/a"} in 100 above their 50-day average).</p>
      <p className="lb2-grey">{b.table?.unit ?? "mean net R per trade after costs"} · best exit per cell · edge = {b.table?.keep_rule ?? "CI low above 0"} · n = trades · green = edge, rust = loses, plain = unproven or too few</p>
      <div className="lbe-grid" role="table" aria-label="Setup type by market">
        <div className="lbe-row lbe-head" role="row"><span role="columnheader">setup type</span>{REG.map((r) => <span key={r} role="columnheader" className={r === tonight ? "is-now" : ""}>{REG_WORD[r]}{r === tonight ? " · now" : ""}</span>)}<span role="columnheader">live, last 15 sessions</span><span role="columnheader">tonight</span></div>
        {b.families.map((f) => (
          <div key={f.family} className="lbe-row" role="row" data-family={f.family}>
            <span role="rowheader" className="lbe-name">{f.name}</span>
            {REG.map((r) => { const c = f.by_regime[r]; return (
              <span key={r} role="cell" className={"lbe-cell" + (r === tonight ? " is-now" : "")} style={{ background: shade(c) }} data-verdict={c?.verdict ?? ""}
                title={c ? `${f.name}, ${REG_WORD[r]}: ${c.verdict}; mean ${sg(c.mean_net_r)} R, likely range ${sg(c.ci_low)} to ${sg(c.ci_high)}, ${c.n} trades; entry ${c.entry} (${b.entry_words?.[c.entry] ?? ""}); exit ${c.exit}${b.exit_words?.[c.exit] ? ` (${b.exit_words[c.exit]})` : ""}${c.strength ? `; ${c.strength}` : ""}` : "no row"}>
                {c && c.mean_net_r != null && c.verdict !== "INSUFFICIENT" ? <><b>{sg(c.mean_net_r)}</b><i>n {c.n?.toLocaleString("en-IN")}</i></> : <i>{c ? `too few · n ${c.n}` : "no row"}</i>}
              </span>); })}
            <span role="cell" className="lbe-live">{f.live_15_sessions?.n ? <>{sg(f.live_15_sessions.mean_net_r)} <i>n {f.live_15_sessions.n}{f.live_15_sessions.n < 20 ? " · too few" : ""}</i></> : <i>none</i>}</span>
            <span role="cell" className="lbe-live"><i>{f.tonight.with_plan} with a plan · {f.tonight.at_trigger} at trigger · {f.tonight.closed_strong_today} closed strong</i></span>
          </div>
        ))}
      </div>
      {eraRows.length > 0 && <>
        <h4 className="lbe-h">Did it hold in every era?</h4>
        <p className="lb2-grey">mean R (low end of likely range) · 2010–19 was the discovery period, never used to pick cells · next open = same trade bought the next morning instead of at the close</p>
        <div className="lbe-grid lbe-eras" role="table" aria-label="Era stability">
          <div className="lbe-row lbe-head" role="row"><span>cell</span><span>2010–19</span><span>2020–22</span><span>2023–26</span><span>top 5 names’ share</span><span>at next open</span></div>
          {eraRows.map(({ name, r, c, e }) => (
            <div key={name + r} className="lbe-row" role="row">
              <span className="lbe-name">{name} · {REG_WORD[r]}</span>
              {(["disc_2010_19", "val_2020_22", "val_2023_26"] as const).map((k) => { const v = e[k]; return <span key={k} className="lbe-cell" style={{ background: v && v[1] > 0 ? "rgba(47,125,79,.35)" : v && v[0] < 0 ? "rgba(179,65,43,.35)" : "transparent" }}>{v ? <><b>{sg(v[0])}</b><i>({sg(v[1])})</i></> : <i>n/a</i>}</span>; })}
              <span className="lbe-live">{e.top5_share_pct != null ? `${e.top5_share_pct}%` : "n/a"}</span>
              <span className="lbe-live">{e.next_open_net_r != null ? sg(e.next_open_net_r) : <i>not measured</i>}</span>
              <span hidden>{c.strength}</span>
            </div>
          ))}
        </div>
      </>}
      <h4 className="lbe-h">Read before trusting a cell</h4>
      <ul className="lbe-list">{(b.cautions ?? []).map((t) => <li key={t}>{t}</li>)}</ul>
      {b.dip_buy_by_washout_age && <>
        <h4 className="lbe-h">Leader dip-buys, by sessions since the last washout day</h4>
        <p className="lb2-grey">paper ledger, net R per trade after costs · likely range from whole washout episodes, so a few lucky episodes cannot carry it</p>
        <div className="lbe-grid lbe-wash" role="table">
          <div className="lbe-row lbe-head" role="row"><span>sessions since washout</span><span>trades</span><span>mean R</span><span>likely range</span><span>episodes positive</span></div>
          {b.dip_buy_by_washout_age.buckets.map((k) => (
            <div key={k.sessions_since_washout} className="lbe-row" role="row">
              <span className="lbe-name">{k.sessions_since_washout}</span><span className="lbe-live">{k.n.toLocaleString("en-IN")}</span>
              <span className="lbe-cell" style={{ background: k.ci90_by_episode[1] < 0 ? "rgba(179,65,43,.45)" : k.ci90_by_episode[0] > 0 ? "rgba(47,125,79,.45)" : "transparent" }}><b>{sg(k.mean_net_r)}</b></span>
              <span className="lbe-live">{sg(k.ci90_by_episode[0])} to {sg(k.ci90_by_episode[1])}</span><span className="lbe-live">{k.episodes_positive} of {k.episodes}</span>
            </div>
          ))}
        </div>
      </>}
      <h4 className="lbe-h">Is the confidence score earning its number?</h4>
      <p className="lbe-lead" data-el="LBE-SCORE">
        {!sc ? "Conviction score file not built yet." : sc.status === "graded" && Object.keys(sc.bands ?? {}).length > 0
          ? Object.entries(sc.bands!).map(([band, h]) => `${band}: ${Object.entries(h).map(([hz, v]) => (v.word ? `${hz} sessions, ${v.word} (n ${v.n})` : `${hz} sessions ${v.mean_excess_pct! >= 0 ? "+" : "−"}${Math.abs(v.mean_excess_pct!).toFixed(2)}% vs the day’s list, ${v.beat_list_pct}% beat it (n ${v.n})`)).join("; ")}`).join(" · ")
          : `Not enough proof yet: ${sc.sessions_logged ?? 0} session${sc.sessions_logged === 1 ? "" : "s"} logged, no 5-session outcome closed. The score’s parts have evidence; the combined score is graded here as nights close.`}
      </p>
      {sc?._meta?.basis && <p className="lb2-grey">{sc._meta.basis} · at least {sc._meta.min_n ?? 20} graded names before an average is printed</p>}
    </div>
  );
}

export const EDGE_PTR_HOVER = "16-year after-cost trade table, validation from 2020; open the Edge table drawer below for every cell, its eras and its cautions";
/* One line under the LAB headline: the live test is not the only evidence on file. Counts from edge_book.json. */
export function EdgePointer() {
  const [b, setB] = useState<EdgeBookFile | null>(null);
  useEffect(() => { fetch("/data/edge_book.json").then((r) => (r.ok ? r.json() : null)).then(setB).catch(() => setB(null)); }, []);
  if (!b?.families) return null;
  const { keep, cells } = edgeCounts(b);
  return <p className="lb2-edgeptr" data-el="LB2-EDGEPTR" title={EDGE_PTR_HOVER}>Backtest since 2020: {keep} of {cells} setup-and-market cells have an edge.</p>;
}
