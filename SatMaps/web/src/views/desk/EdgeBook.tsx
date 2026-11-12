/* DESK block 2 (dashboard pass, 10 Nov 2026): which setup types have an after-cost edge, in which market.
   Form: a heat matrix (setup type x market; many groups, three states), tonight's market column framed, plus a detail
   panel for the selected setup type (big number, era bars, tonight's names). Click a row or cell to select it; the watch
   cards below dim to the selected type. Hover or focus any cell for its trades, mean and likely range.
   Data: edge_book.json (web/tools/build_edge_book.py). A lens only: it changes no rank, rule or size.
   "Edge" = the 16-year table's KEEP verdict (CI low above 0, validation 2020+, after costs). Evidence words stay in LAB. */
import type { ReactNode } from "react";
import { tipProps, useTip } from "./dash";

export interface EdgeEras { disc_2010_19?: [number, number]; val_2020_22?: [number, number]; val_2023_26?: [number, number]; top5_share_pct?: number; next_open_net_r?: number }
export interface EdgeCell { verdict: string; entry: string; exit: string; n: number | null; mean_net_r: number | null; ci_low: number | null; ci_high: number | null; strength: string | null; eras?: EdgeEras | null }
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

const REG = ["BULL", "CHOP", "BEAR"] as const;
export const REGIME_WORD: Record<string, string> = { BULL: "rising", CHOP: "choppy", BEAR: "falling" };
const signed = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`;
const cellBg = (c: EdgeCell | undefined): string | undefined => {
  if (!c || c.mean_net_r == null || c.verdict === "INSUFFICIENT") return undefined;
  if (c.verdict === "KEEP") return `rgba(47,125,79,${Math.min(0.9, 0.28 + (c.ci_low ?? 0) * 2).toFixed(2)})`;
  if ((c.ci_high ?? 0) < 0) return "rgba(179,65,43,.5)";
  return undefined;
};

/* The sentence a beginner reads first. Every count is a field of edge_book.json. */
/* one action line from the tested table: what to favour and what to skip in tonight's market (best two with an edge, the types that lose) */
export function edgeAction(b: EdgeBookFile): string | null {
  const reg = b.regime?.label; if (!reg) return null;
  const cells = (b.families ?? []).map((f) => ({ f, c: f.by_regime[reg] })).filter((x) => x.c && x.c.mean_net_r != null);
  const keep = cells.filter((x) => x.c!.verdict === "KEEP").sort((p, q) => q.c!.mean_net_r! - p.c!.mean_net_r!).slice(0, 2), lose = cells.filter((x) => x.c!.verdict === "REJECT" && x.c!.mean_net_r! < 0);
  if (!keep.length) return `No setup type has a tested edge in a ${REGIME_WORD[reg] ?? reg.toLowerCase()} market: stand aside.`;
  return `Tested here: favour ${keep.map((x) => x.f.name.toLowerCase()).join(" and ")}${lose.length ? `; skip ${lose.map((x) => x.f.name.toLowerCase()).join(" and ")}` : ""}.`;
}
export function edgeSentence(b: EdgeBookFile): string {
  const here = (b.families ?? []).filter((f) => f.tonight_word === "edge here");
  const reg = b.regime?.label ? REGIME_WORD[b.regime.label] ?? b.regime.label.toLowerCase() : null;
  if (!reg) return "Market regime not read tonight: the edge table cannot be matched.";
  if (here.length === 0) return `No setup type has an edge in a ${reg} market: no watch list tonight.`;
  return `${here.length} setup type${here.length === 1 ? " has" : "s have"} an edge in a ${reg} market.`;
}

function Detail({ f, regime, onOpen }: { f: EdgeFamily; regime: string | null; onOpen: (s: string) => void }) {
  const tip = useTip();
  const c = regime ? f.by_regime[regime] : undefined;
  const has = !!c && c.mean_net_r != null && c.verdict !== "INSUFFICIENT";
  const tone = f.tonight_word === "edge here" ? "is-up" : has && (c!.ci_high ?? 0) < 0 ? "is-down" : "";
  const eras = c?.eras && c.eras.val_2023_26 ? c.eras : null;
  const eraList: [string, [number, number] | undefined][] = eras ? [["2010–19", eras.disc_2010_19], ["2020–22", eras.val_2020_22], ["2023–26", eras.val_2023_26]] : [];
  const maxAbs = Math.max(0.2, ...eraList.map(([, v]) => Math.abs(v?.[0] ?? 0)));
  const names = f.tonight.names.filter((n) => n.closed_strong_today || n.state === "at").slice(0, 8);
  return (
    <div className="dk-det" data-el="DE-DETAIL" data-family={f.family}>
      <p className="dk-det-k" data-chart-label="1">{f.name} · {regime ? `${REGIME_WORD[regime]} market` : "market not read"}</p>
      <p className={`dk-det-h ${tone}`} data-el="DE-BIG" data-chart-label="1">{has ? `${signed(c!.mean_net_r!)} R a trade` : f.tonight_word === "too few cases" ? "Too few trades" : "No edge on file"}</p>
      <p className="dk-det-s" data-chart-label="1">
        {has ? <>{c!.n?.toLocaleString("en-IN")} trades since 2020 · likely {signed(c!.ci_low ?? 0)} to {signed(c!.ci_high ?? 0)}</> : <>{c?.n ?? 0} trades in this market: not enough to judge.</>}
        {f.tonight_word === "edge in another market" ? " Edge in another market, not this one." : ""}
      </p>
      {eras ? (<>
        <div className="dk-eras" data-el="DE-ERAS" data-chart-label="1">
          {eraList.map(([k, v]) => (
            <span key={k} className={`dk-era${(v?.[0] ?? 0) < 0 ? " is-neg" : ""}`} tabIndex={0} {...tipProps(tip, `${f.name}, ${k}`, [[v ? signed(v[0]) + " R" : "n/a", "mean a trade"], [v ? signed(v[1]) + " R" : "n/a", "low end"], [k === "2010–19" ? "discovery years, never used to pick cells" : "validation years"]])}>
              <b>{v ? signed(v[0]) : "n/a"}</b><i style={{ height: `${Math.max(3, (Math.abs(v?.[0] ?? 0) / maxAbs) * 40)}px` }} />
            </span>
          ))}
        </div>
        <div className="dk-era-l" data-chart-label="1">{eraList.map(([k]) => <span key={k}>{k}</span>)}</div>
      </>) : <p className="desk-grey" data-chart-label="1">era split not measured for this cell · see LAB</p>}
      {names.length > 0 && (
        <div className="dk-chips" data-el="DE-NAMES" data-chart-label="1">
          {names.map((n) => <button key={n.s} type="button" className={`dk-chip${n.closed_strong_today ? " is-on" : ""}`} onClick={() => onOpen(n.s)}
            {...tipProps(tip, n.s, [[n.closed_strong_today ? "closed strong above the trigger" : "at the trigger, not through it"], [String(n.pivot ?? "n/a"), "trigger"], [String(n.stop ?? "n/a"), "stop"], [String(n.px ?? "n/a"), "last"]])}>{n.s}</button>)}
          {f.tonight.at_trigger + f.tonight.closed_strong_today > names.length && <span className="desk-grey">+{f.tonight.at_trigger + f.tonight.closed_strong_today - names.length}</span>}
        </div>
      )}
    </div>
  );
}

export function EdgeBook({ book, onNav, onOpen, fam, setFam }: { book: EdgeBookFile | null; onNav: (t: string) => void; onOpen: (s: string) => void; fam: string | null; setFam: (f: string | null) => void }): ReactNode {
  const tip = useTip();
  if (!book || !book.families) {
    return <section className="desk-block is-wide desk-edge" data-el="D-EDGE" data-desk-block="2"><header className="desk-bt"><h2><span className="desk-num">2</span> What has an edge here?</h2></header><p className="desk-grey" data-missing="1">Edge book not built tonight: run web/tools/build_edge_book.py.</p></section>;
  }
  const regime = book.regime?.label ?? null;
  const fams = book.families.filter((f) => f.family !== "AVWAP_PP" || f.tonight.with_plan > 0);
  const sel = fams.find((f) => f.family === fam) ?? fams.find((f) => f.tonight_word === "edge here") ?? fams[0]!;
  const maxTon = Math.max(1, ...fams.map((f) => f.tonight.at_trigger + f.tonight.closed_strong_today));
  const worst = book.dip_buy_by_washout_age?.buckets.find((k) => k.sessions_since_washout === "21+");
  return (
    <section className="desk-block is-wide desk-edge" data-el="D-EDGE" data-desk-block="2" data-regime={regime ?? ""}>
      <header className="desk-bt">
        <h2><span className="desk-num">2</span> What has an edge here?</h2>
        <span className="desk-scope" data-el="DE-SCOPE" title={`${book.regime?.breadth_pct ?? "n/a"} in 100 above their 50-day average tonight. ${book.regime?.rule ?? ""}. Table: every trade since ${book.table?.val_start ?? "2020"}, ${book.table?.unit ?? "net R"}; edge = ${book.table?.keep_rule ?? "CI low above 0"}.${book.special_session ? " Tonight was a one-hour special session: closes are thin." : ""}`}>backtest since 2020, after costs · click a row</span>
        <button type="button" className="desk-open" onClick={() => onNav("lab")} data-open="lab">open LAB →</button>
      </header>
      <p className="desk-answer" data-el="DE-ANSWER" title={book.desk_check ? `The watch list below is drawn only from these types. Old desk board: ${book.desk_check.with_edge_here} of ${book.desk_check.total} names belonged to a type with an edge here.` : undefined}>{edgeSentence(book)}</p>
      <div className="dk-edge">
        <div className="dk-mx" data-el="DE-ROW" role="table" aria-label="Setup type by market, mean result per trade">
          <div className="dk-mx-row dk-mx-head" data-chart-label="1" role="row"><span /> {REG.map((r) => <span key={r} className={r === regime ? "is-now" : ""} role="columnheader">{REGIME_WORD[r]}{r === regime ? " · now" : ""}</span>)}<span role="columnheader">tonight</span></div>
          {fams.map((f) => {
            const ton = f.tonight.at_trigger + f.tonight.closed_strong_today;
            return (
              <div key={f.family} className={`dk-mx-row${f.family === sel.family ? " is-sel" : ""}`} data-el="DE-TILE" data-family={f.family} data-word={f.tonight_word} data-chart-label="1" role="row">
                <button type="button" className="dk-mx-name" onClick={() => setFam(f.family === fam ? null : f.family)} aria-pressed={f.family === sel.family} role="rowheader">{f.name}</button>
                {REG.map((r) => {
                  const c = f.by_regime[r]; const few = !c || c.mean_net_r == null || c.verdict === "INSUFFICIENT";
                  return <button key={r} type="button" role="cell" className={`dk-mx-cell${r === regime ? " is-now" : ""}${few ? " is-few" : ""}`} style={{ background: cellBg(c) }} data-verdict={c?.verdict ?? ""}
                    onClick={() => setFam(f.family)}
                    {...tipProps(tip, `${f.name} · ${REGIME_WORD[r]} market`, c ? [[few ? "too few to judge" : `${signed(c.mean_net_r!)} R`, "mean a trade"], [few ? "n/a" : `${signed(c.ci_low ?? 0)} to ${signed(c.ci_high ?? 0)}`, "likely range"], [`${c.n?.toLocaleString("en-IN") ?? 0}`, "trades since 2020"], [c.verdict === "KEEP" ? "edge" : few ? "too few" : "no edge", "verdict"], ...(c.strength ? [[c.strength] as [string]] : [])] : [["no row in the table"]])}>
                    {few ? "·" : signed(c!.mean_net_r!)}
                  </button>;
                })}
                <span className="dk-mx-ton" role="cell" title={`${f.tonight.at_trigger} at the trigger, ${f.tonight.closed_strong_today} closed strong, ${f.tonight.with_plan} with a plan`}><i style={{ width: `${(ton / maxTon) * 46}px` }} /><span>{ton}</span></span>
              </div>
            );
          })}
        </div>
        <div>
          <Detail f={sel} regime={regime} onOpen={onOpen} />
          {worst && worst.ci90_by_episode[1] < 0 ? <p className="desk-grey dk-avoid" data-chart-label="1"><span data-el="DE-AVOID" {...tipProps(tip, "Leader dip-buys, 21+ sessions after a washout", [[`${signed(worst.mean_net_r)} R`, "mean a trade"], [`${worst.n.toLocaleString("en-IN")}`, "paper trades"], [`${worst.episodes_positive} of ${worst.episodes}`, "episodes positive"]])} tabIndex={0}>avoid buying dips 21+ sessions after a washout ({signed(worst.mean_net_r)} R)</span></p> : null}
        </div>
      </div>
      <p className="desk-grey dke-key" data-el="DE-KEY" data-chart-label="1">
        number = average result a trade, in units of the risk taken (R) · green = edge · rust = loses · dot = not enough trades
      </p>
    </section>
  );
}
