/* Tonight, five steps (design v3 rev 2, 16 Nov 2026: design/LAYMAN_DESIGN_V3_2026-11-16.md). Clean look only; a preview, not the default landing (main session, 16 Nov 2026: the clean landing stays Tonight's read; the masthead links here as "Preview: new design").
   Routes: #step/1 .. #step/5 and #step/4/<SYMBOL>. The step bar shows the five questions shortened (Market · Movers · Candidates ·
   Plan · Proof), the current one, Back / Next at top and bottom, arrow keys, and "Step N of 5" for screen readers.
   Every step: the question, one verdict word and one sentence from data, one hero picture, then follow-up pictures whose titles are
   the follow-up questions (the first two open), "See everything" into the existing screens, and the date line. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import "@/views/desk/desk-clean.css";
import "@/views/clean/kit.css";
import "./steps.css";
import { useStepData, type StepData } from "./data";
import * as M from "./model";
import { marketWord, W } from "./words";
import { MarketYear, NestedBars, FlowRibbons, MirroredBars, PastSpells } from "./pictures/market";
import { MarketMap, RankRace, DotRows, BusyMap, RotationQuarters } from "./pictures/movers";
import { CandidateMap, Funnel, Shortlist, DotPile, ProgressRings, underWords } from "./pictures/candidates";
import { PriceRiskAim, AccountBar, PathFan, PeerRow, PlanTimeline } from "./pictures/plan";
import { SetupSquares, Connectors, ResultsLine, CallTimeline, SlowRuleYears, taxOf, type SlowHist } from "./pictures/proof";
import { day, price, rupees, sgn } from "./pictures/kit";
import { DateLine, useCandCloses, useCandles, useShortlist } from "./parts";

export const STEPS = [
  { n: 1, short: "Market", q: "Is the market helping or hurting tonight?" },
  { n: 2, short: "Movers", q: "What moved today, and where is money going?" },
  { n: 3, short: "Candidates", q: "Which stocks are worth a look tonight?" },
  { n: 4, short: "Plan", q: "If I buy this one: where, how much, and when am I wrong?" },
  { n: 5, short: "Proof", q: "Has any of this actually worked?" },
] as const;

export function parseStep(hash: string): { n: number; sym: string | null } {
  const m = /^#\/?step(?:\/(\d))?(?:\/([^/?#]+))?/.exec(hash);
  const n = m?.[1] ? Number(m[1]) : 1;
  return { n: n >= 1 && n <= 5 ? n : 1, sym: m?.[2] ? decodeURIComponent(m[2]).toUpperCase() : null };
}
const go = (n: number, sym?: string | null) => { const h = `#step/${n}${sym ? `/${encodeURIComponent(sym)}` : ""}`; if (window.location.hash !== h) window.location.hash = h; window.scrollTo?.(0, 0); };


function StepBar({ n, where }: { n: number; where: "top" | "bottom" }) {
  return (
    <nav className={`st-bar is-${where}`} aria-label="Tonight's five steps" data-step-bar={where}>
      <span className="st-sr" data-el="ST-SR">Step {n} of 5</span>
      <a className="st-nav st-back" href={n > 1 ? `#step/${n - 1}` : undefined} aria-disabled={n === 1 ? "true" : undefined} data-go="back" onClick={(e) => { e.preventDefault(); if (n > 1) go(n - 1); }}>← Back</a>
      <ol className="st-steps">
        {STEPS.map((s) => <li key={s.n}><a href={`#step/${s.n}`} className={`st-step${s.n === n ? " is-on" : s.n < n ? " is-done" : ""}`} aria-current={s.n === n ? "step" : undefined} data-n={s.n} title={s.q} onClick={(e) => { e.preventDefault(); go(s.n); }}><b>{s.n}</b><span>{s.short}</span></a></li>)}
      </ol>
      {n < 5 ? <a className="st-nav st-next" href={`#step/${n + 1}`} data-go="next" onClick={(e) => { e.preventDefault(); go(n + 1); }}>Next →</a>
        : <a className="st-nav st-next" href="#step/1" data-go="next" onClick={(e) => { e.preventDefault(); go(1); }}>Start again</a>}
      {where === "top" ? <a className="st-gal" href="#viz" data-el="ST-VIZ">Picture gallery</a> : null}
    </nav>
  );
}

export function StepsScreen({ onNav }: { onNav: (t: string) => void }) {
  const [r, setR] = useState(() => parseStep(typeof window === "undefined" ? "" : window.location.hash));
  useEffect(() => {
    /* a bare #step is written as #step/1 (the preview is reached only by #step...; an unknown hash lands on Tonight's read in App) */
    if (/^#\/?step\/?$/.test(window.location.hash)) { try { window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}#step/${r.n}`); } catch { /* ignore */ } }
    const f = () => setR(parseStep(window.location.hash));
    window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return; const t = e.target as HTMLElement | null; if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return;
      if (e.key === "ArrowRight" && r.n < 5) { e.preventDefault(); go(r.n + 1); } else if (e.key === "ArrowLeft" && r.n > 1) { e.preventDefault(); go(r.n - 1); } };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, [r.n]);
  const D = useStepData(), s = STEPS[r.n - 1]!;
  return (
    <div className="satmaps-app dc-root" data-screen="steps" data-look="clean">
      <div className="sm-root"><Masthead current="step" onNav={onNav} /></div>
      <StepBar n={r.n} where="top" />
      <main className="dc st-main" data-el="STEP" data-step={r.n}>
        <header className="st-head">
          <h1 className="st-q">{s.q}</h1>
          {D ? <DateLine dd={D.dd} /> : null}
        </header>
        {!D ? <p className="dc-meta">Loading tonight’s data…</p> : !D.P ? <p className="dc-meta">Tonight’s engine read (poly_read.json) is missing.</p>
          : r.n === 1 ? <Step1 D={D} /> : r.n === 2 ? <Step2 D={D} /> : r.n === 3 ? <Step3 D={D} /> : r.n === 4 ? <Step4 D={D} sym={r.sym} /> : <Step5 D={D} />}
      </main>
      <StepBar n={r.n} where="bottom" />
    </div>
  );
}

function Answer({ word, tone, children }: { word: string; tone: "teal" | "amber" | "grey" | "ink"; children: ReactNode }) {
  return <div className="st-ans" data-el="ST-ANSWER"><span className={`st-word is-${tone}`} data-el="ST-WORD">{word}</span><p className="st-say" data-el="ST-SAY">{children}</p></div>;
}
function SeeAll({ links }: { links: [string, string][] }) {
  return <section className="st-see" data-el="ST-SEE"><h2>See everything</h2><p>{links.map(([l, h], i) => <span key={h}>{i ? " · " : ""}<a href={`#${h}`}>{l}</a></span>)}</p></section>;
}
function Why({ q, open, children }: { q: string; open?: boolean; children: ReactNode }) {
  return <details className="st-why" open={open} data-el="ST-WHY"><summary>{q}</summary><div className="st-why-in">{children}</div></details>;
}
/* ---------------- Step 1 ---------------- */
export function Step1({ D }: { D: StepData }) {
  const run = M.runOf(D.cm, D.P), w = marketWord(D.P.market.state), b = Number(D.P.market.breadth_pct_above_50d_average), sp = M.spellsFrom(D.ax), fl = M.flowsFrom(D.ax);
  return (<>
    <Answer word={w} tone={w === "Helping" ? "teal" : w === "Hurting" ? "amber" : "grey"}>{Math.round(b)} of 100 stocks are in an uptrend; {w.toLowerCase()} for {run.sessions} trading days{sp ? `; spells like this usually last ${sp.median}` : ""}.</Answer>
    <MarketYear days={M.yearDays(D.cm)} run={run} change={M.breadthChange(D.cm)} />
    <div className="st-whys">
      <Why q="Is the strength new or old?" open><NestedBars {...M.trendShares(D.cm)} /></Why>
      <Why q="What usually comes next?" open>{fl ? <FlowRibbons {...fl} /> : <p className="dc-meta">Not on file.</p>}</Why>
      <Why q="Are more stocks breaking out than breaking down?"><MirroredBars days={M.highsLows(D.cm)} /></Why>
      <Why q="How long do spells like this last?">{sp ? <PastSpells {...sp} /> : <p className="dc-meta">Not on file.</p>}</Why>
    </div>
    <SeeAll links={[["Market", "market"], ["Today", "today"], ["Map", "map"], ["Radar", "radar"], ["Flow", "flow"]]} />
  </>);
}

/* ---------------- Step 2 ---------------- */
export function Step2({ D }: { D: StepData }) {
  /* the answer reads tonight's group moves (cloud_groups.json, the price session); the map below reads group_history.json and says its own date */
  const mg = M.mapGroups(D.gh), G = M.todayGroups(D.cg), big = G.filter((g) => g.members >= 5), up = G.filter((g) => g.move > 0).length;
  const top = [...(big.length ? big : G)].sort((a, b) => b.move - a.move).slice(0, 3).map((g) => g.name);
  const st = ((D.mv?.lists?.gainers_normal_days?.names ?? []) as string[]).slice(0, 3);
  const down = up * 2 < G.length;
  return (<>
    <Answer word={down ? "Mostly down" : "Mostly up"} tone={down ? "amber" : "teal"}>{down ? `${G.length - up} of ${G.length} groups fell; holding up best: ${top.join(", ")}.` : `${up} of ${G.length} groups rose, led by ${top.join(", ")}.`} Biggest moves for their usual size: {st.join(", ")}.</Answer>
    <MarketMap {...mg} level="industry" asOf={D.gh?._meta?.session} prices={D.dd?.prices} />
    <div className="st-whys">
      <Why q="Which groups are climbing over the weeks, not just today?" open><RankRace {...M.raceGroups(D.gh)} asOf={D.gh?._meta?.session} prices={D.dd?.prices} /></Why>
      <Why q="Did the whole group move, or one stock?" open><DotRows rows={M.dotRowsFrom(D.gh)} asOf={D.gh?._meta?.session} prices={D.dd?.prices} /></Why>
      <Why q="Which stocks were unusually busy, and was it buying or selling?"><BusyMap dots={M.busyDots(D.mv)} named={10} /></Why>
      <Why q="Is money rotating between groups?"><RotationQuarters groups={M.rotation(D.gh)} named={3} asOf={D.gh?._meta?.session} prices={D.dd?.prices} /></Why>
    </div>
    <SeeAll links={[["Market", "market"], ["Today", "today"], ["Map", "map"], ["Radar", "radar"], ["Flow", "flow"], ["Command", "command"]]} />
  </>);
}

/* ---------------- Step 3 ---------------- */
export function Step3({ D }: { D: StepData }) {
  const { C3, S, rows } = useShortlist(D);
  const [all, setAll] = useState(false);
  if (!C3 || !S) return null;
  const list = C3.list, ready = C3.ready.length, more = list.length - S.eight.length;
  const pick = (s: string) => go(4, s);
  const kinds = M.kindRecords(D.P), mw = marketWord(D.P.board.market_state).toLowerCase();
  const rings = D.paper ? M.ringsFrom(D.paper) : [];
  return (<>
    {list.length ? <Answer word={ready ? "Ready" : "Watch"} tone={ready ? "teal" : "amber"}>{`${S.eight.length} to look at first tonight; ${more} more qualify; ${ready ? `${ready} ready to buy tomorrow` : "none is ready to buy, as no kind of setup has made money"}.`}</Answer>
      : <Answer word="None tonight" tone="grey">{C3.all.length ? "No stock fits a kind of setup that beats picking at random with a tested exit price. The closest two are below." : "No rows tonight."}</Answer>}
    {list.length ? <Shortlist rows={rows} onPick={pick} /> : null}
    {more > 0 ? <button type="button" className="st-more" data-el="ST-MORE" onClick={() => setAll((v) => !v)}>{all ? "Hide the others" : `Show the other ${more}`}</button> : null}
    {(all || !list.length) ? <ol className="st-list" data-el="ST-LIST" data-n={list.length ? S.rest.length : C3.closest.length}>
      {(list.length ? S.rest : C3.closest).map((c, i) => <li key={c.sym} data-sym={c.sym} data-status={c.st.status}>
        <a href={`#step/4/${encodeURIComponent(c.sym)}`} onClick={(e) => { e.preventDefault(); pick(c.sym); }}>
          <span className="st-i">{i + 9}</span><b className="st-sym">{c.sym}</b><span className="st-desc" data-el="ST-DESC" data-dist={c.dist}>{c.desc}</span>
          <span className={`st-chip is-${c.st.tone}`} data-el="ST-STATUS">{c.st.status}</span><span className="st-str" title="how many of five things line up">{"count" in c ? `${(c as M.Short).count} of 5` : ""}</span></a></li>)}
    </ol> : null}
    <div className="st-whys">
      <Why q="How have stocks like these done?" open>
        <DotPile shape={M.shapesOf(D.os, M.mainKind(list) ?? "NEAR_HIGH", String(D.P.board.market_state))} />
        <details className="st-maths" data-maths="1"><summary>The maths</summary><ul>{kinds.map((k) => <li key={k.id}>{k.name}: {k.per100 == null ? "never tested as a trade" : `${sgn(k.per100 / 100, 4)} rupees per ₹1 risked a trade (${k.scope === "all" ? W.allMarkets : `${mw} markets`}, ${k.trades ?? "?"} trades)`}</li>)}</ul></details>
      </Why>
      {list.length ? <Why q="Where do these sit among everything that qualifies?" open><CandidateMap dots={M.candDots(list)} highlight={rows.map((x) => x.sym)} onPick={pick} /></Why> : null}
      <Why q="Why so few?"><Funnel bands={M.funnel(D.P, D.ax, list.length, S.ready, S.three, S.eight.length)} /></Why>
      <Why q="What is being tested right now?"><ProgressRings rings={M.stepRings(rings)} /></Why>
    </div>
    <SeeAll links={[["Tonight’s read", "read"], ["Desk", "desk"], ["Tonight", "tonight"], ["Command", "command"], ["Setups", "setups"], ["EP", "ep"], ["IPO", "ipo"]]} />
  </>);
}

/* ---------------- Step 4 ---------------- */
export function orderText(sym: string, r: { plan: Record<string, number | string | null>; close: number }, status: string, reason: string, session: string, capital: number): string {
  const t = M.tradeOf(r, false)!; const p = r.plan;
  return [`${status.toUpperCase()}: ${reason}`, `${sym}: ${p.entry_kind === "NEXT_OPEN" ? `buy at the next open (about ${price(t.entry)})` : `buy above ${price(t.entry)}`}, ${t.shares} shares.`,
    `Exit price if wrong: ${price(t.stop)} (a close under it). First target: ${price(t.target)}.`, `Risk ${rupees(t.riskRs)} on a ${rupees(capital)} account. Plan from ${day(session)} prices.`, "Text only: no order has been placed."].join("\n");
}
async function copyText(s: string): Promise<boolean> {
  try { if (navigator.clipboard?.writeText) { await navigator.clipboard.writeText(s); return true; } } catch { /* fall back */ }
  try { const ta = document.createElement("textarea"); ta.value = s; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta); ta.select(); const ok = document.execCommand("copy"); ta.remove(); return ok; } catch { return false; }
}
export function Step4({ D, sym }: { D: StepData; sym: string | null }) {
  const { C3, S } = useShortlist(D);
  const pickSym = sym ?? S?.eight[0]?.sym ?? C3?.list[0]?.sym ?? C3?.closest[0]?.sym ?? null, c = C3?.all.find((x) => x.sym === pickSym) ?? null;
  const cl = useCandCloses(D, c ? [c.sym] : []), x = c ? cl[c.sym] : undefined, cb = useCandles(D, c ? [c.sym] : []);
  const [copied, setCopied] = useState<string | null>(null);
  if (!C3) return null;
  if (!c) return <p className="dc-meta" data-el="ST-NONE">{pickSym ? `${pickSym} is not in tonight’s engine read.` : "No stock tonight."} <a href="#step/3">Back to the list</a></p>;
  const r = c.row, plan = r.plan, has = plan?.status === "plan", act = c.st.status === "Watch" || c.st.status === "Ready to buy tomorrow";
  const t = M.tradeOf(r, !act), cap = Number(D.P._meta.inputs.capital_rs), session = String(D.P.market.session), state = String(D.P.board.market_state);
  const drawTrade = has || act ? t : null;   // the engine gives no usable plan when the exit price is too wide: nothing is drawn
  const pe = M.peers(D.P, D.ax, D.gh, c.sym), shape = M.shapesOf(D.os, String(r.playbook.id), state), stt = D.ax?.rows?.[c.sym]?.stop_trust;
  const pa = { sym: c.sym, closes: x?.closes ?? [], dates: x?.dates ?? [], lastDate: x?.last ?? null, source: x?.source ?? "", tonight: { d: session, close: Number(r.close) }, trade: drawTrade, bars: cb[c.sym] ?? null, usualPct: Number(r.state?.normal_day_pct) || null };
  return (<>
    <Answer word={c.st.status} tone={c.st.tone}>{c.sym}: {c.st.reason.charAt(0).toLowerCase() + c.st.reason.slice(1)}</Answer>
    <div className="st-plan">
      <div className="st-plan-l"><PriceRiskAim {...pa} /></div>
      <aside className="st-box-col">
        <div className="st-box" data-el="ST-BOX" data-sym={c.sym}>
          <h2>{act ? (c.st.status === "Watch" ? "Plan (watch only)" : "Plan for tomorrow") : "No plan tonight"}</h2>
          {!act ? <p className="st-box-why">{c.st.reason}{drawTrade ? " The lines are for reference only." : ""}</p> : null}
          {t && (act || has) ? <dl>
            <div data-k="entry"><dt>{plan.entry_kind === "NEXT_OPEN" ? "Buy at next open, about" : "Buy above"}</dt><dd>{price(t.entry)}</dd></div>
            <div data-k="stop"><dt>Exit below</dt><dd>{price(t.stop)}</dd></div>
            <div data-k="shares"><dt>Shares, rupees at risk</dt><dd>{t.shares} shares · {rupees(t.riskRs)}</dd></div>
          </dl> : null}
          {act && t ? <><button type="button" className="st-copy" data-el="ST-COPY" onClick={() => { void copyText(orderText(c.sym, r, c.st.status, c.st.reason, session, cap)).then((ok) => setCopied(ok ? "Copied: plain text only, no order placed." : "Could not copy here.")); }}>Copy order</button>
            <p className="st-copied" role="status" data-el="ST-COPIED">{copied ?? "Text only; places no order."}</p></> : null}
          {stt && typeof stt.hit_within_3_pct === "number" ? <p className="st-hit" data-el="ST-HIT" data-pct={stt.hit_within_3_pct} data-hits={stt.hits} data-tries={stt.entries}>Exits this tight were hit within three days {Math.round(stt.hit_within_3_pct)} of 100 times here ({stt.hits} of {stt.entries}).</p> : null}
        </div>
        {t ? <AccountBar capital={cap} position={Number(plan.position_rs)} risk={t.riskRs} /> : null}
      </aside>
    </div>
    {/* second row: the trade at its own scale, beside how plans like it ended */}
    <div className={`st-plan2${drawTrade ? "" : " one"}`} data-el="ST-PLAN2">{drawTrade ? <PriceRiskAim {...pa} zoom /> : null}<DotPile shape={shape} compact /></div>
    {t ? <div className="st-whys">
      <Why q="What usually happens next?" open><PathFan shape={shape} /></Why>
      {pe ? <Why q="Is its group and the market behind it?"><PeerRow sym={c.sym} {...pe} asOf={D.gh?._meta?.session} prices={D.dd?.prices} />
        <p className="st-real" data-el="ST-MKT">The market: {Math.round(Number(D.P.market.breadth_pct_above_50d_average))} of 100 stocks in an uptrend ({marketWord(D.P.market.state)}).</p></Why> : null}
      <Why q="When would the plan change?"><PlanTimeline rules={M.rulesOf(r)} horizon={40} />
        <ul className="st-change" data-el="ST-CHANGE">{M.changes(D.P, r).map((s2) => <li key={s2}>{s2}</li>)}</ul></Why>
    </div> : null}
    <p className="st-real" data-el="ST-UNDER">{c.sym} sits {underWords(c.dist)}.</p>
    <SeeAll links={[[`Everything on ${c.sym}`, `stock/${encodeURIComponent(c.sym)}`], ["Holdings", "holdings"], ["Back to the list", "step/3"]]} />
  </>);
}

/* ---------------- Step 5 ---------------- */
export function Step5({ D }: { D: StepData }) {
  const sq = M.setupCounts(D.F, D.board), rings = D.paper ? M.ringsFrom(D.paper) : [], closed = rings.reduce((s2, r) => s2 + r.closed, 0), calls = M.callsOf(D.tr);
  const slow = D.mom?.portfolios?.[0], hist = slow?.history as SlowHist | undefined;
  return (<>
    <Answer word={sq && sq.money > 0 ? "Some" : "Not yet"} tone={sq && sq.money > 0 ? "teal" : "amber"}>{sq ? `${sq.money} of ${sq.total} evening setups have been shown to make money; ${D.paperFinished ?? closed} paper trades have finished.${hist ? " One slow monthly rule beat holding every stock on past prices." : ""}` : "The study counts are not on file."}</Answer>
    <div className={`st-proof${hist ? "" : " one"}`} data-el="ST-PROOF">{sq ? <SetupSquares {...sq} /> : null}{hist ? <SlowRuleYears h={hist} started={slow.first_entry_session ? day(String(slow.first_entry_session)) : null} asOf={String(D.mom._meta.session)} low={D.audit ? { pct: Number(D.audit.renamed_frozen_yearly_pct), n: Number(D.audit.renamed_or_merged_holdings) } : null} tax={taxOf(D.tax)} /> : null}</div>
    <div className="st-whys">
      <Why q="What changed when the trap was removed?" open><Connectors pairs={M.correctionPairs(D.F)} what="rupees per ₹100 risked a trade" beforeWord="with stocks new to active trading" afterWord="without them" /></Why>
      <Why q="Which ideas came closest?" open><ResultsLine items={M.results(D.F, D.P)} /></Why>
      <Why q="How are the paper tests doing?"><ProgressRings rings={rings} /></Why>
      <Why q="How have the tool's own calls gone?">{calls.length ? <CallTimeline calls={calls} latest={String(D.tr?._meta?.latest_price_session ?? "")} /> : <p className="dc-meta">The track record is not on file.</p>}
        {D.tr?._meta?.what_this_is_not ? <ul className="st-change" data-el="ST-CAVEATS">{(D.tr._meta.what_this_is_not as string[]).slice(0, 3).map((x2) => <li key={x2}>{x2}</li>)}</ul> : null}</Why>
    </div>
    <SeeAll links={[["Lab", "lab"], ["Forward paper", "paper"]]} />
  </>);
}
