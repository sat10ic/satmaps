/* TONIGHT'S READ (15 Nov 2026, owner: "No sign of the polymorphic one yet either"). The home of the Funnel page in the clean look.
   The polymorphic engine (web/tools/poly_core.py, built nightly into poly_read.json by build_poly_read.py) reads the market state,
   routes every stock to one playbook (a sign first, else the stock's type) and puts the playbook's tested record beside it.
   Above the fold: (i) the headline with the data date, (ii) the market block, (iii) THE BOARD (ten playbooks x three market states,
   tonight's column outlined, every cell drawn), (iv) what to do tonight. Below: every routed stock by playbook, and forward paper.
   Display only: every number and word is the file's own (verify: tools/ux_overhaul/verify_read_clean.cjs). */
import { useMemo, useState, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import "@/views/desk/desk-clean.css";
import "@/views/clean/kit.css";
import {
  ceilingOf, dayLong, dayShort, entryOf, entryWord, firstSentence, hasPlan, isPooled, orderText, px, rs, scopeFace, sg, STATES, stateWord, tierClassOf, TIER_TONE, TIER_WORD,
  usePolyRead, type Cell, type PolyRead, type PolyRow, type StateKey, type TierClass,
} from "./polyRead";
import { PaperStrip } from "./PaperStrip";
import { PaperAccounts } from "./PaperAccounts";
import { PatternsTonight } from "./PatternsTonight";
import "./read.css";
import { CARD_SRC, DataDate } from "@/views/clean/dates";
import { RunLine } from "@/views/clean/FreshCards";

export function ReadScreen({ onNav }: { onNav: (t: string) => void }) {
  const P = usePolyRead();
  const [open, setOpen] = useState<string | null>(null);
  const session = P?.market?.session ?? P?._meta?.session;
  return (
    <div className="satmaps-app dc-root" data-screen="read-clean" data-look="clean">
      <div className="sm-root"><Masthead current="read" onNav={onNav} /></div>
      <HonestyLine screen="read" el="RD-HON" what="which playbook each stock is in tonight and what its record says" doText="act only on a record shown to make money; since the 16 Nov correction there is none, so the forward-paper lanes are the test" files={["poly_read.json"]} primary="poly_read.json" />
      {P === undefined ? <main className="dc rd" data-el="RD" data-kind="loading"><p className="dc-empty">Loading tonight’s read…</p></main>
        : !P ? <main className="dc rd" data-el="RD" data-missing="1"><h1>Tonight’s read</h1><p className="dc-empty" data-missing="1">Tonight’s read is not built (poly_read.json). It is written by the evening run (web/tools/build_poly_read.py).</p><Card title="Forward paper" el="RD-PAPER-CARD"><PaperStrip /></Card></main>
        : <ReadBody P={P} onOpen={setOpen} />}
      {open && <StockOverlay sym={open} onClose={() => setOpen(null)} />}
    </div>);
}

function Card({ title, sub, el, children, side }: { title: string; sub?: string; el: string; children: ReactNode; side?: ReactNode }) {
  return <section className="dc-card rd-card" data-el={el}><header className="dc-card-h"><div><h2>{title}</h2>{sub && <p className="dc-sub">{sub}</p>}</div><DataDate src={CARD_SRC[el]} />{side}</header>{children}</section>;
}

function ReadBody({ P, onOpen }: { P: PolyRead; onOpen: (s: string) => void }) {
  const m = P.market, session = m.session;
  return (
    <main className="dc rd" data-el="RD" data-session={session}>
      <header className="rd-top">
        <div className="rd-headl">
          <h1>Tonight’s read</h1>
          <p className="cl-hero rd-hero" data-el="RD-HEADLINE">{firstSentence(P.headline)}</p>
          <p className="dc-meta" data-el="RD-DATE" title={`${m.liquid_stocks.toLocaleString("en-IN")} liquid stocks read`} data-liquid={m.liquid_stocks}>{dayLong(session)} close · {P._meta.not_a_recommendation}</p>
        </div>
        <Market P={P} />
      </header>
      <div className="rd-mid">
        <Board P={P} />
        <Todo P={P} onOpen={onOpen} />
      </div>
      <PatternsTonight onOpen={onOpen} />
      <Card title="Paper accounts: what each candidate rule would do at the next open" sub="Nine ₹1,50,000 accounts on paper; orders, value and how each compares with holding every stock" el="RD-ACCOUNTS"><PaperAccounts compact el="RD-PA" /></Card>
      <Lists P={P} onOpen={onOpen} />
      <Card title="Forward paper: is any of this working after the study?" sub="Every paper lane, closed trades against the count its rule needs before it is judged" el="RD-PAPER-CARD"><PaperStrip /></Card>
    </main>);
}

/* ---- (ii) the market block: breadth on its 0-100 scale with the two thresholds, the state word, the run, explosions today ---- */
function Market({ P }: { P: PolyRead }) {
  const m = P.market, b = m.breadth_pct_above_50d_average, lo = m.thresholds.falling_at_or_below_pct, hi = m.thresholds.rising_at_or_above_pct;
  const runs = [...m.previous_six_runs, { ...m.current_run, now: true }], tot = runs.reduce((a, r) => a + r.sessions, 0);
  const e = m.explosions_today, X = (v: number) => `${e.max > e.min ? ((v - e.min) / (e.max - e.min)) * 100 : 50}%`;
  return (
    <section className="rd-mkt" data-el="RD-MARKET" data-state={m.state} data-breadth={b} data-lo={lo} data-hi={hi} data-run={m.current_run.sessions} data-run-state={m.current_run.state}
      data-expl={e.tonight} data-expl-fewer={e.sessions_with_fewer} data-expl-more={e.sessions_with_more} data-expl-sessions={e.sessions} data-expl-median={e.median} data-expl-min={e.min} data-expl-max={e.max}>
      <div className="rd-mkt-top">
        <b className={`rd-state is-${m.state}`} data-el="RD-STATE">{stateWord(m.state)}</b>
        <span className="rd-run" data-el="RD-RUN">{m.current_run.sessions} sessions in a row</span>
      </div>
      <div className="rd-scale" role="img" aria-label={`${b}% of liquid stocks above their 50-day average; ${lo}% or less is falling, ${hi}% or more is rising`} title={m.breadth_rule}>
        <i className="rd-z is-falling" style={{ left: 0, width: `${lo}%` }}><span>≤{lo} falling</span></i><i className="rd-z is-choppy" style={{ left: `${lo}%`, width: `${hi - lo}%` }} /><i className="rd-z is-rising" style={{ left: `${hi}%`, right: 0 }}><span>≥{hi} rising</span></i>
        <b className="rd-mark" style={{ left: `${b}%` }} data-el="RD-BREADTH" title={`${b.toFixed(1)}% of liquid stocks above their 50-day average`}><span>{b.toFixed(1)}%</span></b>
      </div>
      <div className="rd-runl">
        <div className="rd-runs" data-el="RD-RUNS" role="img" aria-label={`Last ${runs.length} runs of the market state, oldest left`} title={`Runs counted from ${dayLong(m.runs_counted_from)}`}>
          {runs.map((r, i) => <i key={i} className={`is-${r.state}${"now" in r ? " is-now" : ""}`} style={{ flexGrow: r.sessions }} data-state={r.state} data-sessions={r.sessions} title={`${stateWord(r.state)}, ${r.sessions} sessions${"now" in r ? " (now)" : ""}`} />)}
        </div>
        <span className="rd-runs-k">last {runs.length} runs, {tot} sessions</span>
      </div>
      <div className="rd-expl" data-el="RD-EXPL" title={m.explosion_definition}>
        <span className="rd-expl-t"><i className="rd-expl-r" /><i className="rd-expl-md" style={{ left: X(e.median) }} /><b style={{ left: X(e.tonight) }} /></span>
        <span className="rd-expl-say"><b>{e.tonight} big up days today</b> · {e.sessions_with_fewer} of the last {e.sessions} sessions had fewer, {e.sessions_with_more} more (typical {e.median})</span>
      </div>
      <RunLine />
    </section>);
}

/* ---- (iii) THE BOARD: playbook x market state, each cell a drawn record ---- */
const domOf = (P: PolyRead) => { let v = 0.1; for (const st of Object.values(P.board.matrix)) for (const c of Object.values(st)) if (c.tested && c.net_r_per_day && c.excess_over_random_per_day) v = Math.max(v, Math.abs(c.net_r_per_day.lo), Math.abs(c.net_r_per_day.hi), Math.abs(c.excess_over_random_per_day.mean)); return Math.ceil(v * 10 + 0.5) / 10; };

function Track({ c, D }: { c: Cell; D: number }) {
  const n = c.net_r_per_day!, ex = c.excess_over_random_per_day!, X = (v: number) => `${((Math.max(-D, Math.min(D, v)) + D) / (2 * D)) * 100}%`;
  const a = Math.min(0, n.mean), w = Math.abs(n.mean);
  return (
    <span className="rd-track" aria-hidden="true">
      <i className="rd-zero" style={{ left: X(0) }} />
      <i className="rd-fill" data-part="own" style={{ left: X(a), width: `${(Math.min(w, D) / (2 * D)) * 100}%` }} />
      <i className="rd-whisk" data-part="range" style={{ left: X(n.lo), width: `${((Math.min(D, n.hi) - Math.max(-D, n.lo)) / (2 * D)) * 100}%` }} />
      <i className="rd-ring" data-part="random" style={{ left: X(ex.mean) }} />
    </span>);
}

function cellTitle(name: string, st: string, c: Cell, pooled: boolean) {
  const lines = [`${name}, ${pooled ? "all market states pooled" : `${st} market`}: ${c.tier_words}.`, `Scope: ${c.scope}.`];
  if (c.tested && c.net_r_per_day && c.excess_over_random_per_day) lines.push(`Own result: ${sg(c.net_r_per_day.mean)} per ₹1 risked a day (likely range ${sg(c.net_r_per_day.lo)} to ${sg(c.net_r_per_day.hi)}, ${c.net_r_per_day.days} days, ${c.trades?.toLocaleString("en-IN")} trades).`, `Against a random stock: ${sg(c.excess_over_random_per_day.mean)} a day (${sg(c.excess_over_random_per_day.lo)} to ${sg(c.excess_over_random_per_day.hi)}).`);
  const ts = c.tonight_state;
  if (ts?.net_r_per_day) lines.push(`Inside ${ts.state} markets only${c.correction ? ", before the correction" : ""}: ${sg(ts.net_r_per_day.mean)} a day (${sg(ts.net_r_per_day.lo)} to ${sg(ts.net_r_per_day.hi)}, ${ts.days} days).`);
  else if (ts && typeof ts.net_r_per_trade === "number") lines.push(`Inside ${ts.state} markets only: ${sg(ts.net_r_per_trade)} per ₹1 risked a trade over ${ts.trades} trades (${ts.note}).`);
  if (c.correction) lines.push(`Corrected ${dayShort(c.correction.date)}: was "${c.correction.original_short}" (${c.original?.trades?.toLocaleString("en-IN") ?? "?"} trades) before stocks newly on the liquid list were removed; ${c.correction.reason}`);
  if (c.concentration) lines.push(`${c.correction ? "Before the correction, its" : "Its"} five best stocks (${c.concentration.top5_stocks.join(", ")}) carry ${(c.concentration.top5_share_of_gross_r * 100).toFixed(1)}% of the gain; without them ${sg(c.concentration.net_r_per_trade_without_top5, 4)} per ₹1 risked a trade.`);
  const ca = c.correction?.concentration_after;
  if (ca) lines.push(`After the correction, its five best stocks (${ca.top5_stocks.join(", ")}): without them ${sg(ca.net_r_per_trade_without_top5, 4)} per ₹1 risked a trade (${sg(ca.net_r_per_day_without_top5, 4)} a day); the check stores no share of the gain for the corrected row.`);
  const en = c.explosion_next_day, pn = en?.p_next_day_pct ?? en?.p_pct;
  if (en && typeof pn === "number" && typeof en.lift === "number") lines.push(`Odds of a 10%+ day next session: ${pn.toFixed(2)}% (${en.lift.toFixed(2)}x a random stock-day)${c.tested ? "" : "; no trade record"}.`);
  return lines.join(" ");
}

function Board({ P }: { P: PolyRead }) {
  const D = useMemo(() => domOf(P), [P]), now = P.board.market_state as StateKey, ids = Object.keys(P.board.matrix), ni = STATES.indexOf(now);
  return (
    <section className="dc-card rd-card rd-boardc" data-el="RD-BOARD" data-now={now} data-dom={D} data-rows={ids.length}>
      <header className="dc-card-h"><div><h2 title="A stock goes to the first sign it shows (top four rows), else to its type">Every playbook in every market</h2><p className="dc-sub">Top four rows are signs, checked first</p></div><DataDate src={CARD_SRC["RD-BOARD"]} /></header>
      <div className="rd-board" style={{ ["--nrows" as string]: ids.length + 1 }}>
        <span className="rd-bh rd-bh-l" style={{ ["--r" as string]: 1 }}>Playbook</span>
        {STATES.map((s, j) => <span key={s} className={`rd-bh${s === now ? " is-now" : ""}`} data-state={s} style={{ ["--r" as string]: 1, ["--c" as string]: j + 2 }}>{stateWord(s)}{s === now ? <span className="rd-bh-n" data-el="RD-COUNT-H"> · stocks tonight</span> : ""}</span>)}
        {ni >= 0 && <i className="rd-now" aria-hidden="true" style={{ ["--c" as string]: ni + 2 }} data-el="RD-NOW-COL" />}
        {ids.map((id, i) => {
          const row = P.board.matrix[id]!, pb = P.playbooks[id], name = pb?.name ?? id, r = i + 2, c0 = row[now] ?? row.choppy, pooled = isPooled(c0);
          const label = <span key={`${id}-l`} className="rd-pl" style={{ ["--r" as string]: r }} data-playbook={id} title={`${pb?.kind === "overlay" ? "Sign, checked first" : "Stock type"}: ${pb?.what ?? ""}`} data-kind={pb?.kind}><b>{name}</b></span>;
          if (pooled) {
            const tc = tierClassOf(c0.tier, c0.tier_class), n = row[now]?.stocks_routed_tonight;
            return [label,
              <div key={`${id}-p`} className={`rd-cell is-span is-${TIER_TONE[tc]}`} data-playbook={id} data-states={STATES.join(",")} data-pooled="1" data-tier={c0.tier ?? ""} data-tier-class={tc} data-scope={c0.scope}
                data-tested={c0.tested ? 1 : 0} data-mean={c0.net_r_per_day?.mean ?? ""} data-lo={c0.net_r_per_day?.lo ?? ""} data-hi={c0.net_r_per_day?.hi ?? ""} data-ex={c0.excess_over_random_per_day?.mean ?? ""} data-trades={c0.trades ?? ""} data-count={n ?? ""}
                title={cellTitle(name, now, c0, true)} tabIndex={0} style={{ ["--r" as string]: r, ["--nc" as string]: ni + 1, ["--wc" as string]: ni === 0 ? 2 : 1 }}>
                <span className="rd-cell-w"><i className="rd-dot" aria-hidden="true" /><b data-el="RD-CELL-WORD">{TIER_WORD[tc]}</b><span className="rd-scope" data-el="RD-SCOPE">{scopeFace(c0.scope)}</span>{c0.correction && <span className="rd-corr" data-el="RD-CORR" data-was={c0.correction.original_tier} data-now={c0.correction.corrected_tier} title={`${c0.correction.note} Was “${c0.correction.original_short}” before it.`}>corrected {dayShort(c0.correction.date)}</span>}</span>
                {c0.tested && c0.net_r_per_day && c0.excess_over_random_per_day ? <span className="rd-span-t"><Track c={c0} D={D} /></span> : <span className="rd-span-t rd-untested" title="No trade record: the studies hold next-day odds only" aria-label="no trade record">–</span>}
                <span className="rd-cell-n" data-el="RD-COUNT" title={n != null ? `${n.toLocaleString("en-IN")} stocks tonight` : undefined}>{n != null ? n.toLocaleString("en-IN") : ""}</span>
              </div>];
          }
          return [label, ...STATES.map((s, j) => {
            const c = row[s]!, tc = tierClassOf(c.tier, c.tier_class), n = s === now ? c.stocks_routed_tonight : undefined;
            return (
              <div key={`${id}-${s}`} className={`rd-cell is-${TIER_TONE[tc]}${s === now ? " is-now" : ""}`} style={{ ["--r" as string]: r, ["--c" as string]: j + 2 }} data-playbook={id} data-state={s} data-tier={c.tier ?? ""} data-tier-class={tc} data-scope={c.scope}
                data-tested={c.tested ? 1 : 0} data-mean={c.net_r_per_day?.mean ?? ""} data-lo={c.net_r_per_day?.lo ?? ""} data-hi={c.net_r_per_day?.hi ?? ""} data-ex={c.excess_over_random_per_day?.mean ?? ""} data-trades={c.trades ?? ""} data-count={n ?? ""}
                title={cellTitle(name, s, c, false)} tabIndex={0}>
                <span className="rd-cell-w"><i className="rd-dot" aria-hidden="true" /><b data-el="RD-CELL-WORD" className={s === now ? undefined : "rd-sr"}>{TIER_WORD[tc]}</b>{n != null && <span className="rd-cell-n" data-el="RD-COUNT" title={`${n.toLocaleString("en-IN")} stocks tonight`}>{n.toLocaleString("en-IN")}</span>}</span>
                {c.tested && c.net_r_per_day && c.excess_over_random_per_day ? <Track c={c} D={D} /> : <span className="rd-untested" title="No trade record" aria-label="no trade record">–</span>}
              </div>);
          })];
        })}
      </div>
      <p className="dc-legend rd-key" data-el="RD-KEY">
        <span title="Bar: the record's own result a day, per ₹1 risked, after cost"><i className="rd-k-fill" />own result a day, after cost</span><span title="Whisker: the likely range"><i className="rd-k-whisk" />range</span><span title="Ring: the result against a random stock"><i className="rd-k-ring" />vs random</span>
        <span className="rd-k-sc" title={`Scale ${sg(-D, 1)} to ${sg(D, 1)} per ₹1 risked a day`}>{sg(-D, 1)} to {sg(D, 1)}</span>
        <span className="rd-kws" data-el="RD-KEY-WORDS">{(["money", "beats", "none", "not_tested"] as TierClass[]).map((k) => <span key={k} className={`rd-kw is-${TIER_TONE[k]}`}><i className="rd-dot" />{TIER_WORD[k]}{k === "money" && P.board.correction?.legend_money ? <em className="rd-kw-note" data-el="RD-KEY-MONEY-NOTE">({P.board.correction.legend_money})</em> : null}</span>)}</span>
      </p>
    </section>);
}

/* ---- (iv) what to do tonight ---- */
function Todo({ P, onOpen }: { P: PolyRead; onOpen: (s: string) => void }) {
  const B = P.board, now = B.market_state as StateKey;
  const moneyRows = P.rows.filter((r) => tierClassOf(r.evidence.tier, r.evidence.tier_class) === "money");
  const wide = moneyRows.filter((r) => !hasPlan(r.plan)), listed = B.shown_to_make_money.names.map((n) => (typeof n === "string" ? n : n.sym));
  const listedRows = listed.map((s) => P.rows.find((r) => r.sym === s)).filter(Boolean) as PolyRow[];
  const conc = moneyRows[0] ? B.matrix[moneyRows[0].playbook.id]?.[now]?.concentration : undefined;
  const sentence = firstSentence(B.nothing_to_do_sentence ?? ""), [head, ...rest] = sentence.split(": ");
  /* the face sentence (owner's ~180-word budget): built from the file's fields; the file's full sentence stays one click away */
  const nWide = B.shown_to_make_money.routed_but_stop_too_wide, nMoney = Object.values(B.matrix).filter((row) => tierClassOf(row[now]?.tier, row[now]?.tier_class) === "money").length;
  const face = B.nothing_to_do && nWide > 0 && nWide === wide.length && B.shown_to_make_money.count === 0
    ? `The ${nWide === 1 ? "stock" : `${nWide} stocks`} in ${nMoney === 1 ? "the only record" : `the ${nMoney} records`} that made money need${nWide === 1 ? "s" : ""} ${nWide === 1 ? "a stop" : "stops"} wider than the study tested.` : null;
  /* 16 Nov correction (poly_read.json board.correction): no money record left; the face sentence is the file's, and the names routed to the
     downgraded playbook with stops over the study's limit stay as description */
  const C = B.nothing_to_do && B.correction?.face ? B.correction : null;
  const shown = C ? P.rows.filter((r) => r.playbook.id === C.playbook && !hasPlan(r.plan)) : wide;
  /* the corrected record's own concentration, as far as the check stores it (no share of the gain): replaces the before-correction 84.1% caveat */
  const ca = C?.playbook ? B.matrix[C.playbook]?.[now]?.correction?.concentration_after : undefined;
  const mx = Math.max(1, ...shown.map((r) => Math.max(r.plan.risk_pct, ceilingOf(r.plan) ?? 0))) * 1.08;
  return (
    <section className="dc-card rd-card rd-todo" data-el="RD-TODO" data-nothing={B.nothing_to_do ? 1 : 0} data-correction={C ? 1 : 0}>
      <header className="dc-card-h"><div><h2>What to do tonight</h2></div><DataDate src={CARD_SRC["RD-TODO"]} /></header>
      {B.nothing_to_do ? <>
        {C ? <>
          <p className="rd-todo-say" data-el="RD-TODO-SAY" data-sentence={sentence} data-face="1" data-correction="1" title={`${sentence} ${C.note}`}><b>{head}.</b> {C.face}</p>
          <details className="rd-todo-full" data-el="RD-TODO-FULL"><summary>In full</summary><p>{sentence}</p></details>
        </> : face ? <>
          <p className="rd-todo-say" data-el="RD-TODO-SAY" data-sentence={sentence} data-face="1" title={sentence}><b>{head}.</b> {face}</p>
          <details className="rd-todo-full" data-el="RD-TODO-FULL"><summary>In full</summary><p>{sentence}</p></details>
        </> : <p className="rd-todo-say" data-el="RD-TODO-SAY" data-sentence={sentence}><b>{head}</b>{rest.length ? `: ${rest.join(": ")}` : ""}</p>}
        {shown.length > 0 && <div className="rd-wide" data-el="RD-WIDE" data-n={shown.length} data-playbook={C?.playbook ?? ""}>
          <p className="rd-wide-h" data-el="RD-WIDE-H" title="Risk to the stop, as % of the entry, against the study's limit">{C?.wide_note ?? "Risk vs the study’s limit"}</p>
          {shown.map((r) => { const c = ceilingOf(r.plan); return (
            <div key={r.sym} className="rd-wide-r" data-sym={r.sym} data-risk={r.plan.risk_pct} data-ceiling={c ?? ""} title={r.plan.reason}>
              <button type="button" className="tn-sym" onClick={() => onOpen(r.sym)}>{r.sym}</button>
              <span className="rd-wide-b"><span><i className="is-risk" style={{ width: `${(r.plan.risk_pct / mx) * 100}%` }} /></span><em>risk {r.plan.risk_pct}%</em></span>
              <span className="rd-wide-b"><span><i className="is-ceil" style={{ width: `${((c ?? 0) / mx) * 100}%` }} /></span><em>limit {c ?? "n/a"}%</em></span>
            </div>); })}
        </div>}
        {ca && <p className="rd-todo-c" data-el="RD-TODO-CAVEAT" data-after="1" data-wo5={ca.net_r_per_trade_without_top5} title={`After the correction, its five best stocks: ${ca.top5_stocks.join(", ")}; without them ${sg(ca.net_r_per_trade_without_top5, 4)} per ₹1 risked a trade, ${sg(ca.net_r_per_day_without_top5, 4)} a day. The check stores no share of the gain.`}>Still rests on five stocks: {sg(ca.net_r_per_trade_without_top5)} a trade without them.</p>}
        {!ca && conc && <p className="rd-todo-c" data-el="RD-TODO-CAVEAT" data-share={conc.top5_share_of_gross_r}>Five stocks carry {(conc.top5_share_of_gross_r * 100).toFixed(1)}% of that record’s gain; without them {sg(conc.net_r_per_trade_without_top5)} per ₹1 risked a trade.</p>}
      </> : <>
        <p className="rd-todo-say" data-el="RD-TODO-SAY"><b>{listedRows.length} {listedRows.length === 1 ? "stock fits" : "stocks fit"} a record that made money.</b></p>
        <div className="rd-rows" data-el="RD-TODO-ROWS">{listedRows.map((r) => <Row key={r.sym} r={r} P={P} onOpen={onOpen} max={25} />)}</div>
      </>}
    </section>);
}

/* ---- routed lists: one group per playbook ---- */
const upFirst = (x: string) => x.charAt(0).toUpperCase() + x.slice(1);
const RANK: Record<TierClass, number> = { money: 3, beats: 2, none: 1, not_tested: 0 };
const SHOW = 12;
function Lists({ P, onOpen }: { P: PolyRead; onOpen: (s: string) => void }) {
  const now = P.board.market_state as StateKey, ids = Object.keys(P.board.matrix), cap = P._meta.inputs.capital_rs;
  const by = useMemo(() => { const m = new Map<string, PolyRow[]>(); for (const r of P.rows) m.set(r.playbook.id, [...(m.get(r.playbook.id) ?? []), r]); return m; }, [P]);
  const tierOf = (id: string) => { const c = P.board.matrix[id]?.[now]; return tierClassOf(c?.tier, c?.tier_class); };
  const [openG, setOpenG] = useState<Record<string, boolean>>(() => Object.fromEntries(ids.map((id) => [id, RANK[tierOf(id)] > RANK.none])));
  const [all, setAll] = useState<Record<string, boolean>>({});
  const max = Math.ceil(Math.max(1, ...P.rows.map((r) => r.plan.risk_pct)) / 5) * 5;
  /* the engine's six extension slots: the ones empty on every row are named once ("awaiting an audited study"); slots some rows fill
     carry descriptive readings only (no tier), so they are named as such and not drawn as evidence */
  const META = new Set(["reason", "filled_descriptive", "filled_note"]);
  const slots = [...new Set(P.rows.flatMap((r) => Object.keys(r.ext ?? {})))].filter((k) => !META.has(k));
  const ext = slots.filter((k) => P.rows.every((r) => r.ext?.[k] == null)), filled = slots.filter((k) => !ext.includes(k));
  /* a filled vcp slot is a GARCH volatility reading, not a VCP pattern test (the file's own note), so it is named for what it is */
  const EXT_FILLED: Record<string, string> = { vcp: "volatility squeeze (GARCH, not a VCP test)" };
  const EXT: Record<string, string> = { stage: "stage", base: "base type", rhs: "right side of the base", vcp: "tightening (VCP)", presence: "smart-money presence", catalyst_dates: "catalyst dates" };
  return (
    <Card title="Every stock read tonight, by playbook" el="RD-LISTS"
      sub={`${P.rows.length.toLocaleString("en-IN")} stocks · shares sized on ${rs(cap)}, ${P._meta.inputs.risk_pct_per_trade}% risked a trade, at most ${P._meta.inputs.position_cap_pct}% of it in one stock · plans use tonight’s prices`}>
      {ext.length > 0 && <p className="rd-ext" data-el="RD-EXT" data-slots={ext.join(",")} data-filled={filled.join(",")}>Not read for any stock yet: {ext.map((k) => EXT[k] ?? k).join(", ")}; awaiting an audited study.{filled.length ? ` ${upFirst(filled.map((k) => EXT_FILLED[k] ?? EXT[k] ?? k).join(", "))}: descriptive, no verdict.` : ""}</p>}
      <div className="rd-groups">
        {ids.map((id) => {
          const rows = by.get(id) ?? [], tc = tierOf(id), o = !!openG[id], pb = P.playbooks[id], c = P.board.matrix[id]?.[now], shown = all[id] ? rows : rows.slice(0, SHOW);
          return (
            <div key={id} className={`rd-g is-${TIER_TONE[tc]}`} data-el="RD-GROUP" data-playbook={id} data-tier-class={tc} data-count={pb?.routed_tonight ?? rows.length} data-rows={rows.length} data-open={o ? 1 : 0}>
              <button type="button" className="rd-g-h" aria-expanded={o} onClick={() => setOpenG((p) => ({ ...p, [id]: !o }))}>
                <span className="rd-g-c" aria-hidden="true">{o ? "−" : "+"}</span>
                <span className="rd-cell-w"><i className="rd-dot" aria-hidden="true" /><b>{TIER_WORD[tc]}</b></span>
                <b className="rd-g-n">{pb?.name ?? id}</b>
                <span className="rd-g-k">{(pb?.routed_tonight ?? rows.length).toLocaleString("en-IN")} {(pb?.routed_tonight ?? rows.length) === 1 ? "stock" : "stocks"}</span>
                <span className="rd-g-w" title={c?.scope}>{pb?.what}</span>
              </button>
              {o && <div className="rd-rows">
                {shown.map((r) => <Row key={r.sym} r={r} P={P} onOpen={onOpen} max={max} />)}
                {rows.length > SHOW && <button type="button" className="dc-ghost rd-more" data-el="RD-MORE" onClick={() => setAll((p) => ({ ...p, [id]: !all[id] }))}>{all[id] ? "Show fewer" : `Show all ${rows.length.toLocaleString("en-IN")}`}</button>}
              </div>}
            </div>);
        })}
      </div>
    </Card>);
}

function Row({ r, P, onOpen, max }: { r: PolyRow; P: PolyRead; onOpen: (s: string) => void; max: number }) {
  const p = r.plan, ok = hasPlan(p), [copied, setCopied] = useState(false), ceil = ceilingOf(p);
  const txt = orderText(r, P._meta.inputs.capital_rs);
  const copy = async () => { try { await navigator.clipboard?.writeText(txt); setCopied(true); } catch { setCopied(false); } };
  return (
    <div className="rd-row" data-el="RD-ROW" data-sym={r.sym} data-playbook={r.playbook.id} data-status={p.status} data-entry={entryOf(p)} data-stop={p.stop} data-target={p.plus3r ?? ""} data-shares={p.shares ?? ""} data-risk={p.risk_pct}>
      <button type="button" className="tn-sym rd-row-s" onClick={() => onOpen(r.sym)}>{r.sym}</button>
      <span className="rd-row-w" data-el="RD-WHY">{r.playbook.why}</span>
      <span className="rd-row-r" title={`Risk to the stop: ${p.risk_pct}% of the entry`}><span className="rd-rbar"><i className={ok ? "" : "is-wide"} style={{ width: `${Math.min(100, (p.risk_pct / max) * 100)}%` }} /></span><em>{p.risk_pct}%</em></span>
      {ok ? <span className="rd-row-p" data-el="RD-PLAN" title={p.entry_note}>{entryWord(p)} {px(entryOf(p))} · stop {px(p.stop)} · 3× target {px(p.plus3r)} · {p.shares} shares</span>
        : <span className="rd-row-p is-none" data-el="RD-PLAN" title={p.reason}>No plan: stop wider than the {ceil != null ? `${ceil}% ` : ""}limit</span>}
      {ok ? <button type="button" className="rd-copy" data-el="RD-COPY" data-order={txt} onClick={copy}>{copied ? "Copied" : "Copy order"}</button> : <span />}
    </div>);
}
