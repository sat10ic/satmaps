/* TONIGHT in the clean look (12 Nov 2026): a native build in the DESK's language, not a skin over TonightV2.
   Same documents and the same lib functions as TonightV2 (so no number can differ between the looks); every datapoint of the
   classic face is here, drawn as: a tile row, a market card (size steps, breadth scale, 120-session breadth line, month bars,
   six backdrop marks), setup types as range bars with their paper record, big buyers as a ten-sign heat strip, and the open
   as an order line with candle cards from the DESK's watch list. Drawers keep the explainers. */
import { useMemo, useState } from "react";
import { breadthSentence, breadthWord, PHASE_WORDS } from "@/lib/plain";
import { sizeWords } from "@/lib/regimeSay";
import { buildRibbon, MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { MoodStrip, PageHead } from "@/views/clean/MoodStrip";
import { actionLine, backdropMarks, capBars, capMeter, laneV2, lanesV2, liftX, openVerdict, signsWithoutData, sizeStop, SIZE_STOPS, type LaneV2, type PaperView } from "@/lib/tonightV2";
import { excCells, unusualCount, type Presence } from "@/lib/presence";
import { unusualRows, pinModel, lastWeekdays } from "@/lib/tonight";
import { SPECIAL_SESSIONS } from "@/lib/specialSessions";
import { drMap } from "@/lib/useDecisions";
import { toggleSymbol } from "@/lib/mylist";
import { toast } from "@/components/foundation/GlobalKeys";
import type { useRegimeEngine } from "@/components/regime/RegimeClock";
import { Card, Seg, Tile, useBars, WatchCard } from "@/views/desk/DeskClean";
import { BreadthLine, type MonitorFile } from "@/views/desk/DeskForms";
import { TipProvider } from "@/views/desk/dash";
import { edgeAction, type EdgeBookFile } from "@/views/desk/EdgeBook";
import { useJson, type TeachersFile } from "@/views/desk/Router";
import type { ConvictionFile } from "@/views/desk/Conviction";
import { Drawers, type Ledgers, type MoodCal, type MState, type PosFile, type Strip } from "./TonightV2";
import { Finding, OlderStudy } from "@/views/clean/Finding";
import "@/views/desk/desk-clean.css";
import "./tonight-clean.css";
import { FreshBuyersCard, FreshLead } from "@/views/clean/FreshCards";
import { SecHead } from "@/views/clean/dates";

const MOODS: Mood[] = ["sunny", "bumpy", "stormy"];
const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const rs = (v: number | null) => (v == null ? "–" : `₹${v >= 1000 ? Math.round(v).toLocaleString("en-IN") : v.toFixed(v >= 100 ? 1 : 2)}`);
const sg = (v: number, d = 1) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}`;

function Lift({ r }: { r: LaneV2 }) {
  if (!(r.proof && r.mean != null)) return <span className="tn-lift is-none" title={r.hover}>not enough cases yet</span>;
  const z = liftX(0), m = liftX(r.mean);
  return (
    <span className="tn-lift" data-mean={r.mean} title={`${r.verdict}: ${sg(r.mean, 2)} normal days over a random stock, ${r.n} cases${r.lo != null && r.hi != null ? `, likely range ${sg(r.lo, 2)} to ${sg(r.hi, 2)}` : ""}`}>
      <i className="tn-lift-0" style={{ left: `${z}%` }} />
      {r.lo != null && r.hi != null && <i className="tn-lift-r" style={{ left: `${liftX(r.lo)}%`, width: `${liftX(r.hi) - liftX(r.lo)}%` }} />}
      <i className={`tn-lift-b ${r.works ? "is-up" : r.mean < 0 ? "is-dn" : "is-ink"}`} style={{ left: `${Math.min(z, m)}%`, width: `${Math.abs(m - z)}%` }} />
    </span>);
}
function Paper({ p }: { p: PaperView | null }) {
  if (!p || !p.total) return <span className="tn-paper is-none" data-share="label">no paper trades yet</span>;
  const w = (n: number) => `${(100 * n) / p.total}%`;
  return (
    <span className="tn-paper" data-total={p.total} data-won={p.won} data-lost={p.lost} title={`${p.total} paper entries since ${p.since ?? "?"}: ${p.won} won, ${p.lost} lost, ${p.open} open, ${p.void} could not be scored`}>
      <span className="tn-paper-b"><i className="is-won" style={{ width: w(p.won) }} /><i className="is-lost" style={{ width: w(p.lost) }} /><i className="is-open" style={{ width: w(p.open) }} /><i className="is-void" style={{ width: w(p.void) }} /></span>
      <em>{p.won} won · {p.lost} lost · {p.open} open{p.void ? ` · ${p.void} unscored` : ""}</em>
    </span>);
}

export function TonightClean({ ds, cal, ms, led, pos, posReady, ready, mult, brake, coach, P, failed, drm, pins, session, doneDays, onDone, onOpen, onNav }: {
  ds: Strip | null; cal: MoodCal | null; ms: MState | null; led: Ledgers | null; pos: PosFile | null; posReady: boolean; ready: boolean; mult: number | null; brake: ReturnType<typeof useRegimeEngine>["brake"];
  coach: { teacher: string; fired: number }[] | null; P: Presence | null; failed: boolean; drm: ReturnType<typeof drMap>; pins: string[]; session: string; doneDays: string[]; onDone: () => void; onOpen: (s: string) => void; onNav: (t: string) => void;
}) {
  const [all, setAll] = useState<"state" | "all">("state");
  const mon = useJson<MonitorFile>("monitor.json"), cv = useJson<ConvictionFile>("conviction.json"), teachers = useJson<TeachersFile>("teachers.json"), ebDoc = useJson<EdgeBookFile>("edge_book.json");
  /* market */
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null, router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const mood: Mood | null = ((ds?.tonight_mood?.effective_mood as Mood | undefined) ?? (eff ? MOOD_OF_STATE[eff] : undefined)) ?? null;
  const large = ((ds?.tonight_mood?.large_cap_mood ?? ds?.tonight_mood?.mood) as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null);
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const m = mult ?? (brake?.active == null ? null : brake.active ? brake.strikeMultiplier ?? 0.5 : 1), sw = sizeWords(m, brake), stop = sizeStop(m), stopI = stop == null ? null : Math.round(stop);
  const pct = ds?.state.pct_above_50d ?? null, caps = capBars(ds?.state), maxAbs = Math.max(5, ...caps.map((c) => Math.abs(c.pct)));
  const marks = useMemo(() => backdropMarks(ms), [ms]);
  /* header strip (shared kit): same rule and inputs as the classic band strips, today = the large-cap mood */
  const calTonight = String(cal?.tonight_session ?? ms?.session ?? session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, calTonight, 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, calTonight, ds, router, phase]);
  /* setup types */
  const lv = ds?.lanes?.length && mood ? lanesV2(ds.lanes, mood, led?.lanes) : null, byId = new Map((ds?.lanes ?? []).map((l) => [l.id, l]));
  const nW = lv ? lv.proof.filter((x) => x.works).length : 0, nL = lv ? lv.proof.length + lv.thin.length : 0;
  const asof = lv ? lv.proof[0]?.asof ?? lv.thin.find((x) => x.asof)?.asof ?? null : null, since = lv ? [...lv.proof, ...lv.thin].map((x) => x.paper?.since).filter(Boolean).sort()[0] ?? null : null;
  const maxFired = Math.max(1, ...(coach ?? []).map((c) => c.fired));
  /* big buyers */
  const urows = P ? unusualRows(P, (s) => drm.get(`PRESENCE:${s}`), false, 6) : [], nAct = P ? unusualRows(P, (s) => drm.get(`PRESENCE:${s}`), false, 99).filter((x) => x.act).length : 0;
  const nd = P ? signsWithoutData(P.rows as never) : [], prow = (s: string) => P?.rows.find((r) => r.s === s), head = urows[0] && prow(urows[0].sym) ? excCells(prow(urows[0].sym)!) : [];
  /* the open */
  const models = pins.map((s) => pinModel(s, P, drm.get(`PRESENCE:${s}`), false)), nOrders = models.filter((x) => x.act).length;
  const meter = capMeter(pos?.guardrails?.trade_caps, nOrders), v = openVerdict(models.length, nOrders, meter), ebAct = ebDoc ? edgeAction(ebDoc) : null;
  const focus = (cv?.focus ?? []).slice(0, 3), barsets = useBars(focus), held = pos?.positions ?? [];
  const dd = session ? lastWeekdays(session, 20, [session, ...Object.keys(SPECIAL_SESSIONS)]) : [], doneToday = !!session && doneDays.includes(session);
  if (!ready) return <main className="dc" data-el="TN"><p className="dc-empty">Market read loading.</p></main>;
  if (!ds && !ms) return <main className="dc" data-el="TN"><p className="dc-empty" data-missing="1">Market read not built tonight · no new buys until it is.</p></main>;
  const lane = (r: LaneV2, thin: boolean) => (
    <div className={`tn-lane${thin ? " is-thin" : ""}`} key={r.id} data-lane={r.id} data-n={r.n ?? ""} data-tonight={r.tonight ?? ""} title={r.hover}>
      <span className="tn-ln"><b>{r.name}</b>{!thin && <em className={r.works ? "is-up" : ""} data-share="label">{r.verdict}</em>}</span>
      {all === "all" ? <span className="tn-mood3">{MOODS.map((mm) => <span key={mm} className={mm === mood ? "is-now" : ""}><Lift r={laneV2(byId.get(r.id)!, mm, led?.lanes)} /></span>)}</span> : <Lift r={r} />}
      <Paper p={r.paper} />
      <span className="tn-tn">{r.tonight == null ? <em data-share="label">not read tonight</em> : <><b>{r.tonight}</b>{(r.id === "PRESENCE" ? [] : r.names).slice(0, 2).map((s) => <button type="button" key={s} className="tn-sym" onClick={() => onOpen(s)}>{s}</button>)}</>}</span>
    </div>);
  return (
    <TipProvider>
      <main className="dc tn" data-el="TN" data-screen="tonight-clean">
        <header className="fz-top" data-el="TN-TOP"><h1>Tonight’s routine</h1><FreshLead kind="buyers" el="TN-LEAD" /></header>
<section className="fz-sec" data-el="TN-SEC-FRESH"><SecHead kind="fresh" /><div className="dc-grid"><FreshBuyersCard el="TN-FRESH" n={8} onOpen={onOpen} /></div></section>
<section className="fz-sec" data-el="TN-SEC-NIGHTLY"><SecHead kind="nightly" />
<PageHead side={<><MoodStrip el="TN-RIBBON" wrapEl="TN-MOODSTRIP" cells={cells} smallToday={mood} />
          <div className="tn-done" data-el="TN-DONE">
            <span className="tn-dstrip" aria-label="Finished evenings, last 20 sessions">{dd.map((x) => <i key={x} className={doneDays.includes(x) ? "is-on" : ""} title={`${x}${SPECIAL_SESSIONS[x] ? ` · ${SPECIAL_SESSIONS[x]}` : ""}`} data-date={x} />)}</span>
            <button type="button" className="tn-donebtn" onClick={onDone} disabled={!session || doneToday}>{doneToday ? "Done ✓" : "Mark tonight done"}</button>
          </div></>}>
          <p className="dc-meta" data-el="TN-META">{day(session)} close · small and mid caps {mood ?? "not read"} · large caps {large ?? "not read"}{phase ? ` · ${PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` day ${days}` : ""}</p>
        </PageHead>

        <div className="dc-tiles" data-el="TN-TILES">
          <Tile el="TN-T-SIZE" tone={stopI === 3 ? "teal" : stopI === 0 ? "amber" : "ink"} label="Size for a new buy" value={stopI == null ? "–" : cap1(SIZE_STOPS[stopI]!.word)} sub={stopI == null ? "size not read tonight" : stopI === 3 ? "your usual amount a trade" : stopI === 0 ? "no new buys tonight" : "of your usual amount a trade"} />
          <Tile el="TN-T-BREADTH" label="Above their 50-day average" value={pct == null ? "–" : <>{Math.round(pct)}<small> of 100</small></>} sub={pct == null ? "breadth not read today" : `${breadthWord(pct)} · weak under 40, strong over 60`} />
          <Tile el="TN-T-WORKS" tone={nW ? "teal" : "amber"} label="Setup types that work now" value={lv ? <>{nW}<small> of {nL}</small></> : "–"} sub={<>{lv ? `in ${mood} markets · ${lv.thin.length} lack proof` : "no study by market state yet"}<OlderStudy /></>} />
          <Tile el="TN-T-BUYERS" label="Unusual buying today" value={P ? unusualCount(P) : "–"} sub={!P ? (failed ? "scan did not run tonight" : "scan loading") : nAct === 0 ? "stocks · none is a buy yet" : `stocks · ${nAct} ready to buy`} />
          <Tile el="TN-T-WATCH" label="Top watch name" value={focus[0]?.s ?? "–"} sub={focus[0] ? `confidence ${focus[0].score} of 100 tonight` : "watch list not built tonight"} />
          <Tile el="TN-T-FREE" tone={meter?.blocked ? "amber" : "ink"} label="New trades free tomorrow" value={meter ? <>{meter.left}<small> of {meter.cap}</small></> : "–"} sub={meter ? (nOrders > 0 ? `${nOrders} pinned and ready` : "no order lined up") : "daily cap not read"} />
        </div>

        <div className="dc-grid" data-tab="all">
          <Card el="TN-MARKET" span="is-5" title={`1 · ${sw.face.split(":")[0]}`} sub={pct == null ? "Breadth not read today" : <span title={`${breadthSentence(pct)}. 785-name list, share above the 50-day average, today.`}>{Math.round(pct)} of 100 stocks sit above their 50-day average: {breadthWord(pct)}</span>}>
            <div className="tn-steps" data-el="TN-SIZE" data-stop={stopI ?? ""} title={`${sw.face}. ${sw.hover}`}>{SIZE_STOPS.map((s, i) => <span key={s.word} className={stopI === i ? "is-on" : stopI != null && i < stopI ? "is-under" : ""}>{s.word}</span>)}</div>
            {pct != null && <div className="tn-scale" data-el="TN-BREADTH" data-pct={Math.round(pct)}><span className="tn-scale-t"><i className="is-weak" style={{ width: "40%" }} /><i className="is-mixed" style={{ width: "20%" }} /><i className="is-strong" style={{ width: "40%" }} /><b style={{ left: `${Math.max(0, Math.min(100, pct))}%` }} /></span>
              <span className="tn-scale-l"><em style={{ left: "0%" }}>0</em><em style={{ left: "40%" }}>40</em><em style={{ left: "60%" }}>60</em><em style={{ left: "100%" }}>100</em></span></div>}
            <h3 className="dc-h3 tn-h3">Above the 50-day average, last 120 sessions</h3>
            <BreadthLine mon={mon} moods={cal?.sessions as Record<string, { mood?: string | null }> | undefined} tonightMood={mood} />
            <p className="dc-sub">Shading = that session’s large-cap mood. The line counts a wider list{mon?.universe?.n ? ` of ${mon.universe.n.toLocaleString("en-IN")} stocks` : ""} than the scale above.</p>
            <div className="tn-two">
              {caps.length > 0 && <div data-el="TN-CAPS" title="1 month: Nifty 50 (large caps) and Smallcap 250"><h3 className="dc-h3 tn-h3">Last month</h3>
                {caps.map((c) => <div className="tn-bar" key={c.key} data-pct={c.pct}><span>{c.label}</span><span className="tn-bar-t"><i className={c.pct >= 0 ? "is-up" : "is-dn"} style={{ width: `${(Math.abs(c.pct) / maxAbs) * 100}%` }} /></span><b>{sg(c.pct)}%</b></div>)}</div>}
              {marks.length > 0 && <div data-el="TN-BACKDROP" title={ms?.backdrop_sentence ?? undefined}><h3 className="dc-h3 tn-h3">Backdrop</h3>
                <div className="tn-mks">{marks.map((k) => <div key={k.id} className={`tn-mk is-${k.tone}`} data-layer={k.id} data-word={k.word ?? ""} title={k.hover}><i /><b>{k.name}</b><span>{k.word ? k.word.toLowerCase() : "not covered"}</span></div>)}</div></div>}
            </div>
          </Card>

          <Card el="TN-WORKS" span="is-7" title={lv ? `2 · ${nW} of ${nL} setup types ${nW === 1 ? "works" : "work"} in ${mood} markets` : "2 · What works in this market?"}
            sub={lv ? <>Bar = extra move over a random stock in the 20 sessions after the signal, thin line = likely range · studies to {day(asof ?? undefined)} · paper trades since {day(since ?? undefined)}</> : undefined}
            side={lv ? <Seg label="Scope" value={all} set={setAll} options={[["state", "This market"], ["all", "All three"]]} /> : undefined}>
            <Finding id="average_stock" lead="These verdicts: older study file. In the replay:" />
            {!lv ? <p className="dc-empty" data-missing="1">No study by market state yet · built when the nightly conditions setups by state.</p> : <div className="tn-lanes" data-el="TN-LANES" data-scope={all}>
              <div className="tn-lane tn-lane-h" aria-hidden="true"><span />{all === "all" ? <span className="tn-mood3">{MOODS.map((mm) => <span key={mm} className={mm === mood ? "is-now" : ""}>{mm}</span>)}</span> : <span className="tn-axis"><span>worse than random</span><span>better</span></span>}<span>paper trades</span><span>names tonight</span></div>
              {lv.proof.map((r) => lane(r, false))}
              {lv.thin.length > 0 && <p className="tn-thin-h" title="fewer than 20 cases in this market state">Not enough proof yet in {mood} markets</p>}
              {lv.thin.map((r) => lane(r, true))}
              <p className="dc-legend"><span><i className="is-teal" />works / won</span><span><i className="is-amber" />lost</span><span><i className="is-grey" />being tested / open</span><span className="dc-link"><button type="button" onClick={() => onNav("lab")}>all studies in LAB →</button></span></p>
            </div>}
            {coach && coach.length > 0 && <div data-el="TN-COACH"><h3 className="dc-h3 tn-h3">Rules that fired tonight, by coach</h3>
              <div className="tn-coach">{coach.map((c) => <div className="tn-bar" key={c.teacher} data-fired={c.fired}><span>{cap1(c.teacher.toLowerCase())}</span><span className="tn-bar-t"><i className="is-ink" style={{ width: `${(c.fired / maxFired) * 100}%` }} /></span><b>{c.fired}</b></div>)}</div></div>}
          </Card>

          <Card el="TN-BUYERS" span="is-5" title={!P ? "3 · Who had big buyers today?" : `3 · ${unusualCount(P)} stocks had big buyers; ${nAct === 0 ? "none is a buy yet" : `${nAct} ready to buy`}`}
            sub={P && urows.length ? <>Top six by big-buyer score · each cell is one of ten signs, measured against the stock’s own normal · every market state together (no per-state data yet)</> : undefined}
            side={<span className="dc-link"><button type="button" onClick={() => onNav("command")}>all of them in COMMAND →</button></span>}>
            <Finding id="sign_delivery" />
            {!P ? <p className="dc-empty" data-missing="1">{failed ? "Big-buyer scan did not run tonight." : "Big-buyer scan loading."}</p> : !urows.length ? <p className="dc-empty">Quiet day: no stock had big buyers today.</p> : <div className="tn-buy" data-el="TN-BUY-ROWS">
              <div className="tn-brow tn-brow-h" aria-hidden="true"><span /><span className="tn-cells">{head.map((c) => <em key={c.key} title={c.name}>{c.name}</em>)}</span><span>score</span></div>
              {urows.map((r) => { const pr = prow(r.sym), sc = Math.round((pr?.score ?? 0) * 100), cells = pr ? excCells(pr) : [];
                return <div className="tn-brow" key={r.sym} data-sym={r.sym} data-signs={r.n} data-score={sc} title={`${r.sym}: ${r.reason}${r.risk ? ` · ${r.risk}` : ""} · ${r.call.toLowerCase()}\n${r.hover}`}>
                  <button type="button" className="tn-sym" onClick={() => onOpen(r.sym)}>{r.sym}</button>
                  <span className="tn-cells">{cells.map((c) => <i key={c.key} className={(nd as string[]).includes(c.key) ? "is-nd" : c.on ? "is-on" : ""} title={`${c.name}: ${(nd as string[]).includes(c.key) ? "no data in tonight's file" : c.on ? c.words ?? "on" : "not on"}`} />)}</span>
                  <b className="tn-score">{sc}</b>
                </div>; })}
              <p className="dc-legend"><span><i className="is-teal tn-sq" />sign on</span><span><i className="is-grey tn-sq" />not on</span>{nd.length > 0 && <span data-el="TN-NODATA"><i className="tn-sq tn-sq-nd" />no data tonight: {nd.map((k) => (k === "dvz" ? "delivery" : "ticket size")).join(", ")}</span>}</p>
            </div>}
          </Card>

          <Card el="TN-OPEN" span="is-7" title={`4 · ${v.word}`} sub={<span data-el="TN-ACTION" data-src={ebAct ? "edge_book" : "decision_strip"}>{models.length > 0 ? `${v.why} ` : ""}{ebAct ?? actionLine(ds?.sentence.implication)}</span>}>
            {meter ? <div className="tn-cap" data-el="TN-CAP" data-left={meter.left} data-cap={meter.cap} title={`Trades today ${pos?.guardrails?.trade_caps?.today?.count ?? 0} of ${meter.cap} (daily cap) · ${meter.left} left for the next session`}>{meter.squares.map((q, i) => <i key={i} className={`is-${q}`} />)}<span>{meter.left} of {meter.cap} new trades free for the next session</span></div> : <p className="dc-empty">Daily cap not read.</p>}
            <h3 className="dc-h3 tn-h3">{models.length ? "My pinned list" : "Watch list"}</h3>
            <Finding id="descriptive_list" share />
            {models.length > 0 ? <div className="tn-pins" data-el="TN-PINS" data-pinned={models.length}>{models.map((x) => <div className="tn-pin" key={x.sym} data-sym={x.sym} title={`${x.hover}\n${x.risk} · ${x.reason}`}>
              <button type="button" className="tn-sym" onClick={() => onOpen(x.sym)}>{x.sym}</button><span>{x.call}</span><span>buy above {rs(x.entry)}</span><span className="is-stop">out below {rs(x.stop)}</span>
              <button type="button" className="tn-unpin" onClick={() => toast(toggleSymbol(x.sym).toast)} aria-label={`Unpin ${x.sym}`}>unpin</button></div>)}</div>
              : focus.length ? <div className="dc-watches tn-watches" data-el="TN-WATCH">{focus.map((r) => <WatchCard key={r.s} r={r} set={barsets[r.s]} teachers={teachers} sel={false} dim={false} onSelect={() => onOpen(r.s)} />)}</div>
              : <p className="dc-empty" data-missing="1">{cv === undefined ? "Watch list loading." : "No name earns a place on the watch list tonight."}</p>}
            <h3 className="dc-h3 tn-h3">Holdings</h3>
            <div data-el="TN-HOLD">{!posReady ? <p className="dc-empty">loading</p> : !pos ? <p className="dc-empty" data-missing="1">Holdings file not read tonight.</p> : held.length === 0 ? <p className="dc-empty">None on file.</p> : held.map((h) => {
              const sym = h.symbol ?? h.s ?? "?", st = h.levels?.catastrophic?.level ?? h.levels?.trading_stop ?? null, close = h.trade?.close ?? null, gap = st != null && close ? Math.max(0, ((close - st) / close) * 100) : null;
              return <div className="tn-bar" key={sym} title={h.decision?.headline ?? ""}><button type="button" className="tn-sym" onClick={() => onOpen(sym)}>{sym}</button><span className="tn-bar-t"><i className="is-dn" style={{ width: `${Math.min(100, (gap ?? 0) * 5)}%` }} /></span><b>{gap == null ? "no stop on file" : `stop ${gap.toFixed(0)}% below today`}</b></div>; })}</div>
          </Card>

          <Card el="TN-MORE" span="is-12" title="Explain this screen" sub="What each word means, why tonight’s market state was chosen, and every value behind the page"><Drawers ds={ds} P={P} coach={coach} /></Card>
        </div>
      </section>
</main>
    </TipProvider>);
}
