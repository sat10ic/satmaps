/* COMMAND v2 (overhaul v2 grammar pass, 8 Nov 2026). Brief: design/ux_overhaul/briefs/V2_COMMAND_2026-11.md.
   One question: who are the big buyers in tonight, how strong is their footprint versus the stock's own normal, and which of them are also on the ready list?
   Band (two-tier mood + state ribbon) → hero sentence + the watch rule once → 1 ranked big buyers with footprint small multiples → 2 ready-list dot strip →
   3 industries as stacked bars → 4 strong stocks that dipped (3 rows) → closed drawers holding every v1 panel unchanged.
   No black bars, no chips, no tables, no pills. Blue only on ACT (theme/act.css, [data-act="1"]). */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { usePeDoc } from "@/components/pe/PeEngine";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { useFreshness } from "@/components/freshness/Freshness";
import { RowSpark } from "./RowSpark";
import { PlanRuler } from "@/components/visual/PlanRulerMini";
import { COMMAND_V2_EXPLAIN, COMMAND_V2_WATCH, commandV2Hero, explainer, moodVerdictWord, PHASE_WORDS } from "@/lib/plain";
import { sizeWords } from "@/lib/regimeSay";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type CalSession, type DeskLane, type Mood } from "@/lib/deskData";
import { dipVerdict, fpRows, industryStacks, readyLink, swarm, MOVE_MAX, type FpRow, type SnipeWin, type GradedLite } from "@/lib/commandV2";
import { usePresence, type Presence } from "@/lib/presence";
import { hindFace, unusualRows } from "@/lib/tonight";
import { useWheel } from "@/lib/conceptPresence";
import { drMap, useDecisions } from "@/lib/useDecisions";
import { actOfRow } from "@/lib/testhooks";
import { dayLabel } from "@/lib/honesty";
import { loadJson } from "@/lib/fileMeta";
import { useArchetypes, formingCount, type ArchCand } from "@/lib/archetypes";
import { useEventGuard } from "@/lib/eventGuard";
import { useEdge, EdgeStockDrawer } from "../today/edge/EdgeDrawer";
import type { Slice, Row } from "@/lib/todaySlice";
import type { AlertEv } from "@/lib/stories";
import type { Snipes, LpContext } from "@/lib/snipes";
import { SnipeTable } from "./CommandScreen";
import { PresenceBars, PresenceWheel } from "./PresenceWheel";
import { TopBand } from "./TopBand";
import { TeacherLanes } from "./TeacherLanes";
import { OtherSetups } from "./OtherSetups";
import { GroupsCard, type Radar, type PosCopilot } from "./GroupsCard";
import { CoachLanes } from "./CoachLanes";
import { EngineStateLineLive } from "@/components/pe/PeLinks";
import { CommandClean } from "./CommandClean";
import { dealLine, footprintState, heroNoFootprint, NO_FP_EXPLAIN, signTally, SIGN_GROUPS, SIGN_KEYS, SIGN_NAME, stackLabels, useWidth, type FpState } from "./commandFace";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "./command.css";
import "../tonight/tonight-v2.css";
import "./command-v2.css";
import { SizingTable } from "@/views/clean/FreshCards";
import { DataDate } from "@/views/clean/dates";
import { isCleanLook } from "@/views/clean/WeeklyBase";

type Strip = { state: { router?: string; phase?: string; small_mid_state?: string; effective_state?: string | null }; tonight_mood?: { mood?: string } | null; lanes?: DeskLane[] | null };
interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }
interface SetupsDoc { readyAll?: string[]; stocks?: Record<string, { graded?: GradedLite | null }> }
interface SnipeSum { byMood?: Record<string, { last40?: SnipeWin }> }

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
const ROWS = 10; /* 9 Nov: 14 → 10 to make room for block 5 (coach lanes); ready-list names below the cut are pinned under the list */
const lpOf = (sn: Snipes | null, sym: string): LpContext | undefined => { const cand = sn?.candidates.find((x) => x.s === sym), blocked = sn?.blocked.find((x) => x.s === sym); return cand || blocked ? { s: sym, cand, blocked } : undefined; };

export function CommandV2({ onNav }: { onNav: (tab: string) => void }) {
  const ds = usePeDoc<Strip>("decision_strip.json"), cal = usePeDoc<MoodCal>("mood_calendar.json"), ms = usePeDoc<MState>("market_state.json");
  const st = usePeDoc<SetupsDoc>("setups.json"), sb = usePeDoc<SnipeSum>("snipe_ledger_summary.json");
  const { regime, snipes, brake } = useRegimeEngine(); const { P, replay, failed } = usePresence(); const F = useFreshness(); const DRL = useDecisions();
  const edge = useEdge(); const ARCH = useArchetypes(); const EV = useEventGuard();
  const small = useSmall();
  const [slice, setSlice] = useState<Slice | null>(null);
  const [sym, setSymRaw] = useState<string | null>(null); const [arch, setArch] = useState<ArchCand | null>(null);
  const setSym = (s: string | null) => { setSymRaw(s); setArch(null); }; const openArch = (c: ArchCand) => { setSymRaw(c.s); setArch(c); };
  useEffect(() => { void fetch("/data/today_slice.json").then((r) => (r.ok ? r.json() : null)).then((x) => x && setSlice(x as Slice)).catch(() => undefined); }, []);
  useEffect(() => { const k = (e: KeyboardEvent) => { if (e.key === "Escape") setSym(null); }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, []);
  const rowsBy = useMemo(() => new Map<string, Row>((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  const drm = useMemo(() => drMap(DRL), [DRL]);
  const drFor = useMemo(() => (s: string) => (replay ? undefined : drm.get(`PRESENCE:${s}`)), [replay, drm]);
  const stale = !replay && !!F && !!P && P.session < F.expected;
  const eff = ds.doc?.state.effective_state ?? ds.doc?.state.small_mid_state ?? null;
  const mood: Mood | null = eff ? MOOD_OF_STATE[eff] ?? null : null;
  const rows = useMemo(() => (P ? fpRows(P.rows, st.doc?.stocks, st.doc?.readyAll) : []), [P, st.doc]);
  const link = readyLink(rows);
  const fp: FpState = footprintState(rows);
  const tally = useMemo(() => signTally((P?.rows ?? []).filter((r) => rows.some((x) => x.s === r.s))), [P, rows]);
  const bigSet = useMemo(() => new Set(rows.map((r) => r.s)), [rows]);
  const readySet = useMemo(() => new Set(st.doc?.readyAll ?? []), [st.doc]);
  const sn = snipes as Snipes | null;
  const size = sizeWords(snipes?.sizeMultiplier ?? (brake?.active == null ? null : brake.active ? brake.strikeMultiplier ?? 0.5 : 1), brake);
  const drawers = <Drawers P={P} replay={replay} failed={failed} drFor={drFor} stale={stale} sn={sn} regimeState={regime?.state} brake={brake} regime={regime} sizeMult={snipes?.sizeMultiplier}
    events={EV?.byS} rvol={(x) => edge?.stocks[x]?.ind.rvol20} actFor={(x) => !replay && actOfRow(drm.get(`LEADER_PULLBACK:${x}`))} arch={ARCH} archRegime={ARCH?.regime?.state ?? regime?.state} onOpen={setSym} onArch={openArch} expected={F ? dayLabel(F.expected) : null} lastGood={DRL && DRL.kind !== "unavailable" ? dayLabel(DRL.doc.lastGoodSession ?? undefined) : null}
    fp={fp} big={bigSet} ready={readySet} mood={mood} eff={eff} />;
  const stockDrawer = sym && edge && slice && (
    <div className="np-scrim" onClick={() => setSym(null)}>
      <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={sym} onClick={(e) => e.stopPropagation()}>
        {/* clean look (16 Nov 2026, SIZING_PROFILE_NAMES): the three-profile sizing table of the Stock workbench, same component, on top of the drawer */}
        {isCleanLook() && <div className="cc-dsize" data-el="CC-DRAWER-SIZE"><p className="cc-dsize-h"><b>How many shares, by sizing profile</b><DataDate src={["stock_axes.json"]} /></p><SizingTable sym={sym} el="CC-DRAWER-SIZING" /></div>}
        <EdgeStockDrawer sym={sym} r={rowsBy.get(sym)} e={edge.stocks[sym]} edge={edge} rowsBy={rowsBy} onClose={() => setSym(null)} onGroup={() => undefined} lp={arch ? undefined : lpOf(sn, sym)} arch={arch ?? undefined} archData={ARCH ?? undefined} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />
      </div>
    </div>
  );
  /* clean look (12 Nov 2026): the same documents and the same rows drawn natively in the DESK's language; this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app t2-root dc-root" data-screen="command-clean" data-look="clean">
      <div className="sm-root"><Masthead current="command" onNav={onNav} /></div>
      <HonestyLine screen="command" el="C-HON" what="who had big buyers today" doText="watch them; none is an entry on its own" files={["presence.json", "setups.json", "decision_strip.json", "snipe_ledger_summary.json"]} primary="presence.json" />
      <CommandClean ds={ds.doc} cal={cal.doc} ms={ms.doc} ready={ds.ready && cal.ready && ms.ready} size={size} P={P} failed={failed} replay={replay} stale={stale} expected={F ? dayLabel(F.expected) : null}
        rows={rows} link={link} fp={fp} tally={tally} stocks={st.doc?.stocks} readyAll={st.doc?.readyAll} stLoaded={st.ready} bigSet={bigSet} readySet={readySet}
        sn={sn} byMood={sb.doc?.byMood} mood={mood} eff={eff} cut={ROWS} drFor={drFor} drm={drm} onOpen={setSym} onNav={onNav} drawers={drawers} />
      {stockDrawer}
    </div>);
  return (
    <div className="satmaps-app t2-root c2-root" data-screen="command-v2">
      <div className="sm-root"><Masthead current="command" onNav={onNav} /></div>
      <HonestyLine screen="command" el="C-HON" what="who had big buyers today" doText="watch them; none is an entry on its own" files={["presence.json", "setups.json", "decision_strip.json", "snipe_ledger_summary.json"]} primary="presence.json" />
      <main className="t2 c2">
        <Band ds={ds.doc} cal={cal.doc} ms={ms.doc} small={small} ready={ds.ready && cal.ready && ms.ready} size={size} />
        <Hero P={P} failed={failed} rows={rows} link={link} ds={ds.doc} mood={mood} stale={stale} replay={replay} expected={F ? dayLabel(F.expected) : null} fp={fp} tally={tally} />
        <div className="c2-grid">
          <div className="c2-left">
            <Block n={1} q={fp === "none" ? "Who stood out, strongest first?" : "Who are the big buyers, strongest first?"} open={["setups", "SETUPS"]} onNav={onNav} el="C2-B1" wide>
              <Ranked rows={rows} P={P} drFor={drFor} replay={!!replay} drm={drm} onOpen={setSym} fp={fp} tally={tally} />
            </Block>
            <Block n={5} q="Which coaches flag them?" el="C2-B5">
              <CoachLanes big={bigSet} ready={readySet} mood={mood} onOpen={setSym} />
            </Block>
          </div>
          <div className="c2-right">
            <Block n={2} q="On the ready list?" el="C2-B2">
              <ReadyStrip stocks={st.doc?.stocks} readyAll={st.doc?.readyAll} rows={rows} link={link} loaded={st.ready} />
            </Block>
            <Block n={3} q="Bunched in one industry?" el="C2-B3">
              <Industries P={P} drFor={drFor} stale={stale} onOpen={setSym} />
            </Block>
            <Block n={4} q="Strong stocks that dipped?" el="C2-B4">
              <Dipped sn={sn} byMood={sb.doc?.byMood} mood={mood} onOpen={setSym} />
            </Block>
          </div>
        </div>
        {drawers}
      </main>
      {stockDrawer}
    </div>
  );
}

function Block({ n, q, open, onNav, el, wide, children }: { n: number; q: string; open?: [string, string]; onNav?: (t: string) => void; el: string; wide?: boolean; children: ReactNode }) {
  return (
    <section className={`t2-block c2-block${wide ? " is-wide" : ""}`} data-el={el} aria-label={q}>
      <header className="t2-bh"><h2><span className="t2-num">{n}</span>{q}</h2>{open && onNav && <button type="button" className="t2-open" onClick={() => onNav(open[0])}>open {open[1]} →</button>}</header>
      {children}
    </section>
  );
}

/* ---------- band: where is the market (same grammar as TONIGHT v2) ---------- */
function Band({ ds, cal, ms, small, ready, size }: { ds: Strip | null; cal: MoodCal | null; ms: MState | null; small: boolean; ready: boolean; size: { face: string; hover: string } }) {
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, small ? 40 : 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, small, ds, router, phase]);
  if (!ready) return <section className="t2-band" data-el="C2-BAND"><p className="t2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="t2-band" data-el="C2-BAND"><p className="t2-grey">Market read not built tonight.</p></section>;
  return (
    <section className="t2-band" data-el="C2-BAND">
      <div className="t2-head">
        <p className="t2-h1" data-el="C2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}.`}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="t2-h2" data-el="C2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""} · <HoverTerm term="Size guidance" detail={size.hover}><b>{size.face.split(":")[0]!.toLowerCase()}</b></HoverTerm></p>
      </div>
      <div className="t2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label="Large-cap mood by session, last 120 sessions, today outlined at the right" /> : <p className="t2-grey">Mood history not built yet.</p>}
        <p className="t2-cap" data-chart-label><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>large-cap mood · last {cells.length} sessions · today outlined</span></p>
      </div>
    </section>
  );
}

/* ---------- hero: the answer, and the watch rule said once ---------- */
function Hero({ P, failed, rows, link, ds, mood, stale, replay, expected, fp, tally }: { P: Presence | null; failed: boolean; rows: FpRow[]; link: ReturnType<typeof readyLink>; ds: Strip | null; mood: Mood | null; stale: boolean; replay: string | null; expected: string | null; fp: FpState; tally: { key: string; n: number }[] }) {
  const lane = ds?.lanes?.find((l) => l.id === "PRESENCE") ?? null;
  const bm = mood ? lane?.by_mood?.[mood] : undefined;
  const verdict = moodVerdictWord(bm?.word ?? "UNTESTED", mood, typeof bm?.n === "number" ? bm.n : 0);
  /* 9 Nov: with no delivery / order-size field on any big-buyer row, the hero names tonight's actual signs and never says "big buyers" by a definition with no data */
  const head = fp === "none" ? heroNoFootprint(rows.length, tally, link.onReady) : commandV2Hero(rows.length, link.scored, link.onReady);
  return (
    <section className="c2-hero" data-el="C2-HERO-BLOCK" data-fp={fp}>
      <p className="c2-h" data-el="C2-HERO" title={fp === "none" ? `Signs on tonight across the ${rows.length} names: ${tally.filter((t) => t.n > 0).sort((a, b) => b.n - a.n).map((t) => `${SIGN_NAME[t.key]} ${t.n}`).join(" · ")}. Delivery and order size (presence.json deliv_z_20d, ticket_z_20d) are empty on every row; ${link.scored} of the names have a report card.` : undefined}>{!P ? (failed ? "The big-buyer scan did not run tonight." : "Reading tonight's big buyers…") : head}</p>
      <p className="c2-watch" data-el="C2-WATCH"><HoverTerm term={`Evidence ${bm?.word ?? "UNTESTED"} · ${mood ?? "mood not read"}`} detail={`${COMMAND_V2_WATCH} (said once on the face, in the line under the masthead). ${bm?.number ?? "decision_strip.json has no PRESENCE lane row for tonight's mood."} ${P ? hindFace(P.hindcast) : ""} ${P?.status ?? ""}`}>Big-buyer signal: <b>{verdict}</b></HoverTerm></p>
      {replay && P && <p className="t2-grey" data-el="C2-STALE">Replay of {replay}, not tonight's file.</p>}
      {stale && !replay && P && <span hidden data-el="C2-STALE" data-stale={`Big-buyer file is from ${dayLabel(P.session)}; tonight expects ${expected ?? "a newer close"} (the honesty line says so).`} />}
    </section>
  );
}

/* ---------- block 1: ranked big buyers, footprint as small multiples ---------- */
function Ranked({ rows, P, drFor, replay, drm, onOpen, fp, tally }: { rows: FpRow[]; P: Presence | null; drFor: (s: string) => ReturnType<ReturnType<typeof drMap>["get"]>; replay: boolean; drm: ReturnType<typeof drMap>; onOpen: (s: string) => void; fp: FpState; tally: { key: string; n: number }[] }) {
  if (!P) return <p className="t2-grey">Big-buyer scan loading.</p>;
  if (!rows.length) return <p className="t2-grey">Quiet day: no stock had big buyers today.</p>;
  const um = new Map(unusualRows(P, drFor, false, 999).map((u) => [u.sym, u]));
  const byS = new Map(P.rows.map((r) => [r.s, r]));
  const anyAll = P.rows.some((r) => r.state_used && !/pooled/i.test(r.state_used));
  /* ready-list names below the cut are pinned under the list with their own rank, so "is it on the ready list" is always on the face (display only) */
  const shown = [...rows.slice(0, ROWS), ...rows.slice(ROWS).filter((r) => r.ready)];
  const none = fp === "none", partial = fp === "partial";
  const tmax = Math.max(1, ...tally.map((t) => t.n));
  return (
    <div className={`c2-rank-b${none ? " is-nofp" : ""}`} data-el="C2-RANK" data-fp={fp}>
      <p className="t2-list-h" data-rank-header>ranked by big-buyer score · {anyAll ? "in this state" : "all states (no per-mood data yet)"}</p>
      {none ? (
        <>
          <div className="c2-rgrid c2-rhead" aria-hidden="true" data-chart-label><span /><span>score · signs on, of 10</span><span className="c2-sighead">which signs · names with it</span><span>vs their cost</span><span>move</span><span>report card</span></div>
          <div className="c2-rgrid c2-tally" data-el="C2-TALLY"><p className="c2-nofp" data-el="C2-NOFP"><i className="c2-k-hatch" /> delivery and order size: not in tonight's file</p>
            <span className="c2-cells is-tally">{SIGN_KEYS.map((k) => { const n = tally.find((t) => t.key === k)?.n ?? 0, gone = k === "dvz" || k === "tz"; return <span key={k} className={`c2-tcell${gone ? " is-gone" : ""}`} title={`${SIGN_NAME[k]}: ${gone ? "not in tonight's file" : `${n} of ${rows.length} names`}`}><i style={{ height: `${gone ? 100 : Math.max(n ? 8 : 0, (n / tmax) * 100)}%` }} /><em data-chart-label>{gone ? "" : n}</em></span>; })}</span>
            <span /><span /><span />
          </div>
        </>
      ) : (
        <div className="c2-rgrid c2-rhead" aria-hidden="true" data-chart-label><span /><span>score · signs on, of 10</span><span>delivery</span><span>order size</span><span>vs their cost</span><span>move</span><span>report card</span></div>
      )}
      <div className="c2-rhead is-small" aria-hidden="true" data-chart-label>{none ? <><span>which signs</span><span /><span>vs their cost</span></> : <><span>delivery</span><span>order size</span><span>vs their cost</span></>}</div>
      <ol className="c2-rank">
        {shown.map((r, i) => {
          const u = um.get(r.s); const act = !replay && !!u?.act && !!drm.get(`PRESENCE:${r.s}`);
          /* "below their cost" is already the rust dot on the cost strip: only the delivery / order-size reasons are printed */
          const why = (r.weakReason ?? "").split(" · ").filter((w) => w && w !== "below their cost").join(" · ") || null;
          const weak = r.rank <= 5 && !!why, pinned = i >= ROWS;
          const ex = new Set(byS.get(r.s)?.exceptions ?? []);
          return (
            <li key={r.s} className={`c2-rgrid c2-row${pinned ? " is-pinned" : ""}`} data-rank={r.rank} data-sym={r.s} {...(pinned ? { "data-pinned": "ready" } : {})} {...(act ? { "data-act": "1" } : {})} {...(weak ? { "data-weak": "true", "data-weak-reason": why! } : {})} {...(r.rank <= 5 && r.weakReason && !why ? { "data-weak-glyph": "below their cost (rust dot)" } : {})}
              title={`${r.s} · rank ${r.rank} · big-buyer score ${r.score100} of 100 · ${r.signs} of 10 signs on today · ${u?.call?.toLowerCase() ?? "watch"}${r.weakReason ? ` · ${r.weakReason}` : ""}\n${r.hover}${u ? `\n${u.hover}` : ""}`}>
              <span className="c2-name">{pinned && <em className="c2-pin" data-chart-label>#{r.rank}</em>}<button type="button" className="t2-sym" data-chart-label onClick={() => onOpen(r.s)}>{r.s}</button>{weak && <small className="c2-why">{why}</small>}</span>
              <span className="c2-score"><span className="c2-sbar"><i style={{ width: `${Math.max(2, r.score100)}%` }} /></span><em data-chart-label>{r.signs}/10</em></span>
              {none ? (
                <><span className="c2-cells" data-k="signs">{SIGN_KEYS.map((k) => { const gone = k === "dvz" || k === "tz"; return <span key={k} className={`c2-scell${gone ? " is-gone" : ex.has(k) ? " is-on" : ""}`} title={`${SIGN_NAME[k]}: ${gone ? "not in tonight's file" : ex.has(k) ? "on today" : "off"}`} />; })}</span><FpStrip s={r.strips[2]!} /></>
              ) : r.strips.map((s) => <FpStrip key={s.key} s={s} />)}
              <MoveBar v={r.move} />
              <CardTrack g={r.graded} ready={r.ready} />
            </li>
          );
        })}
      </ol>
      <p className="c2-foot" data-chart-label>{none ? <><span className="c2-key-cell" /> sign on <span className="c2-key-band" /> at their cost <span className="c2-key-dot is-rust" /> below</> : <><span className="c2-key-band" /> normal for this stock <span className="c2-key-dot" /> today{partial ? <><span className="c2-key-dash" /> not read</> : null}</>}<span className="c2-key-ring" /> ready list{rows.length > shown.length ? ` · +${rows.length - shown.length} more under “All big-buyer names”` : ""}</p>
    </div>
  );
}
function FpStrip({ s }: { s: FpRow["strips"][number] }) {
  return (
    <span className={`c2-fp is-${s.key}`} data-k={s.key} title={`${s.word}. ${s.hover}`}>
      <svg viewBox="0 0 100 14" preserveAspectRatio="none" role="img" aria-label={s.word}>
        <line x1="0" x2="100" y1="7" y2="7" stroke="var(--hair-strong)" strokeWidth="1" vectorEffect="non-scaling-stroke" />
        <rect className="c2-band" x={s.band[0] * 100} y="2" width={(s.band[1] - s.band[0]) * 100} height="10" />
        {s.key === "cost" && <line x1={s.band[0] * 100 + ((s.band[1] - s.band[0]) * 100) / 2} x2={s.band[0] * 100 + ((s.band[1] - s.band[0]) * 100) / 2} y1="0" y2="14" stroke="var(--text-2)" strokeWidth="1" vectorEffect="non-scaling-stroke" />}
      </svg>
      {s.x != null ? <i className={`c2-dot${s.x > s.band[1] ? " is-out" : s.x < s.band[0] ? " is-low" : ""}${s.clipped ? " is-clip" : ""}`} style={{ left: `clamp(5px, ${(s.x * 100).toFixed(1)}%, calc(100% - 5px))` }} /> : <i className="c2-nodot" />}
    </span>
  );
}
function MoveBar({ v }: { v: number | null }) {
  if (v == null) return <span className="c2-move" title="Today's move not read" />;
  const w = Math.min(1, Math.abs(v) / MOVE_MAX) * 100;
  return <span className="c2-move" title={`Price today ${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}%`}><i className={v >= 0 ? "is-up" : "is-down"} style={{ width: `${Math.max(3, w).toFixed(0)}%` }} /></span>;
}
function CardTrack({ g, ready }: { g: number | null; ready: boolean }) {
  return (
    <span className={`c2-card${g == null ? " is-none" : ""}`} title={g == null ? "No report card: not scored by the 0-to-100 report card tonight (setups.json stocks[].graded)" : `Report card ${g.toFixed(0)} of 100${ready ? " · on tonight's ready list" : " · not on tonight's ready list"}`}>
      <span className="c2-ctrack" />
      {g != null && <i className={`c2-cdot${ready ? " is-ready" : ""}`} style={{ left: `${Math.max(0, Math.min(100, g)).toFixed(0)}%` }} />}
    </span>
  );
}

/* ---------- block 2: which are on the ready list (dot strip on the report card) ---------- */
function ReadyStrip({ stocks, readyAll, rows, link, loaded }: { stocks: SetupsDoc["stocks"]; readyAll?: string[]; rows: FpRow[]; link: ReturnType<typeof readyLink>; loaded: boolean }) {
  const big = useMemo(() => new Set(rows.map((r) => r.s)), [rows]);
  const ready = useMemo(() => new Set(readyAll ?? []), [readyAll]);
  const dots = useMemo(() => swarm(stocks, big, ready), [stocks, big, ready]);
  const [ref, W] = useWidth<HTMLDivElement>(500);
  if (!loaded) return <p className="t2-grey">Report cards loading.</p>;
  if (!dots.length) return <p className="t2-grey">No report cards built tonight.</p>;
  /* 9 Nov: the svg is drawn at its measured width (labels stay 12 px at 390), labels sit in greedy rows so none overlap, and a ready-list big-buyer dot carries a page-coloured gap and an outer ring */
  const bigDots = dots.filter((d) => d.big).sort((a, b) => a.score - b.score);
  const X = (u: number) => 10 + u * (W - 20);
  const placed = stackLabels(bigDots.map((d) => ({ s: d.s, x: X(d.x) })), 3, 7.3, 10, 2, W - 2);
  const lrows = Math.max(1, ...placed.map((p) => p.row + 1));
  const top = 4 + lrows * 16, H = top + 72, base = H - 26, maxK = Math.max(...dots.map((d) => d.k));
  const step = Math.min(5, (base - top - 10) / Math.max(1, maxK));
  return (
    <div className="c2-ready" data-el="C2-READY" data-scored={dots.length} data-big={bigDots.length} ref={ref}>
      <p className="t2-list-h" data-rank-header>sorted by report card · all states (no per-mood data yet)</p>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${dots.length} stocks with a report card; ${bigDots.length} of them had big buyers; ${link.onReady} big-buyer names on the ready list`}>
        <line x1="10" x2={W - 10} y1={base + 4} y2={base + 4} stroke="var(--text)" strokeWidth="1" />
        {[0, 50, 100].map((v) => <g key={v}><line x1={X(v / 100)} x2={X(v / 100)} y1={base + 2} y2={base + 8} stroke="var(--text)" /><text data-chart-label x={X(v / 100)} y={H - 4} textAnchor={v === 0 ? "start" : v === 100 ? "end" : "middle"}>{v}</text></g>)}
        {dots.filter((d) => !d.big).map((d) => <circle key={d.s} cx={X(d.x)} cy={base - d.k * step} r="2.2" className={d.ready ? "c2-sw is-ready" : "c2-sw"}><title>{`${d.s}: report card ${d.score.toFixed(0)}${d.ready ? " · on the ready list" : ""}`}</title></circle>)}
        {bigDots.map((d) => {
          const p = placed.find((q) => q.s === d.s)!, x = X(d.x), y = base - d.k * step, ly = 14 + p.row * 16, lx = p.x + (d.s.length * 7.3) / 2;
          return <g key={d.s} data-big-dot={d.s} data-ready={d.ready ? "1" : undefined}>
            <polyline points={`${x},${y - 5} ${x},${ly + 6} ${lx},${ly + 3}`} fill="none" stroke="var(--text-2)" strokeWidth="0.8" />
            {d.ready && <circle cx={x} cy={y} r="8" className="c2-ring" />}
            <circle cx={x} cy={y} r="4.5" className={`c2-big${d.ready ? " is-ready" : ""}`}><title>{`${d.s}: big buyers today · report card ${d.score.toFixed(0)}${d.ready ? " · on the ready list" : ""}`}</title></circle>
            <text data-chart-label x={p.x} y={ly} className={`c2-blabel${d.ready ? " is-ready" : ""}`}>{d.s}</text>
          </g>;
        })}
      </svg>
      <p className="c2-legend" data-chart-label><i className="c2-k-grey" /> scored stock <i className="c2-k-ring" /> ready list <i className="c2-k-ink" /> big buyers <i className="c2-k-inkring" /> both <span className="c2-line" data-el="C2-READY-LINE">· <b>{link.onReady} of {link.total}</b> on the ready list · {link.scored} scored</span></p>
    </div>
  );
}

/* ---------- block 3: industries, stacked bar of signs ---------- */
function Industries({ P, drFor, stale, onOpen }: { P: Presence | null; drFor: (s: string) => ReturnType<ReturnType<typeof drMap>["get"]>; stale: boolean; onOpen: (s: string) => void }) {
  const { model, err } = useWheel(P, drFor as never, false, stale);
  const items = useMemo(() => (model?.items ?? []).filter((p) => p.strong).map((p) => ({ s: p.s, ind: p.ind && p.ind !== "Unknown" ? p.ind : null, exc: p.exc })), [model]);
  const { stacks, singles, noIndustry } = useMemo(() => industryStacks(items), [items]);
  if (err) return <p className="t2-grey">Industry list did not load.</p>;
  if (!model) return <p className="t2-grey">Industries loading.</p>;
  if (!stacks.length) return <p className="t2-grey" data-el="C2-IND">No industry has two or more big-buyer names today.</p>;
  const max = Math.max(...stacks.map((s) => s.signs));
  const shown = stacks.slice(0, 4);
  return (
    <div className="c2-ind" data-el="C2-IND">
      <p className="t2-list-h" data-rank-header>sorted by signs · all states (no per-mood data yet)</p>
      {shown.map((g) => (
        <div key={g.ind} className="c2-irow" data-ind={g.ind} title={`${g.ind}: ${g.names.map((n) => `${n.s} ${n.signs} of 10`).join(" · ")}`}>
          <span className="c2-iname" data-chart-label>{g.ind}</span>
          {/* bars carry size only; names sit beside them as whole words (no clipped stubs at any width) */}
          <span className="c2-itrack"><span className="c2-istack" style={{ width: `${((g.signs / max) * 100).toFixed(1)}%` }}>
            {g.names.map((n) => <i key={n.s} className="c2-iseg" style={{ flexGrow: Math.max(1, n.signs) }} title={`${n.s}: ${n.signs} of 10 signs on today`} />)}
          </span></span>
          <span className="c2-inames" data-chart-label>{g.names.map((n) => <button type="button" key={n.s} className="c2-ibtn" onClick={() => onOpen(n.s)} aria-label={`${n.s}, ${n.signs} of 10 signs`} title={`${n.s}: ${n.signs} of 10 signs on today`}>{n.s}</button>)}</span>
          <em data-chart-label>{g.names.length}</em>
        </div>
      ))}
      <p className="c2-foot" data-chart-label>two or more names · segment = one name, sized by signs{stacks.length > 4 ? ` · +${stacks.length - 4} more` : ""} · {singles} with one name{noIndustry ? ` · ${noIndustry} unmapped` : ""}</p>
    </div>
  );
}

/* ---------- block 4: strong stocks that dipped ---------- */
function Dipped({ sn, byMood, mood, onOpen }: { sn: Snipes | null; byMood: SnipeSum["byMood"]; mood: Mood | null; onOpen: (s: string) => void }) {
  const v = dipVerdict(byMood, mood);
  const c = sn?.candidates ?? [];
  if (!sn) return <p className="t2-grey">Dip list loading.</p>;
  return (
    <div className="c2-dip" data-el="C2-DIP">
      <p className="c2-verdict" title={v.hover}><b className={/Not working/.test(v.word) ? "is-rust" : ""}>{v.word}</b></p>
      <p className="t2-list-h" data-rank-header>ranked by pullback rank · {v.window}</p>
      {c.length === 0 ? <p className="t2-grey">No strong stock dipped today.</p> : (
        <ol className="c2-dlist">
          {c.slice(0, 3).map((x) => (
            <li key={x.s} className="c2-drow" title={`${x.s}: stronger than ${Math.round(x.rs63)} of 100 stocks over 3 months · ${x.reasons.join(" · ")}`}>
              <button type="button" className="t2-sym" data-chart-label onClick={() => onOpen(x.s)}>{x.s}</button>
              <span className="c2-spark"><RowSpark sym={x.s} /></span>
              <span className="c2-ruler"><PlanRuler p={x.plan} w={150} ink={x.status !== "ACT"} /></span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

/* ---------- drawers: every v1 panel, unchanged, closed ---------- */
function Lazy({ label, el, children }: { label: string; el: string; children: () => ReactNode }) {
  const [open, setOpen] = useState(false);
  return <details className="t2-drawer c2-drawer" data-el={el} onToggle={(e) => setOpen(e.currentTarget.open)}><summary>{label}</summary>{open && <div className="t2-dbody c2-dbody">{children()}</div>}</details>;
}
export function Drawers(p: {
  P: Presence | null; replay: string | null; failed: boolean; drFor: (s: string) => ReturnType<ReturnType<typeof drMap>["get"]>; stale: boolean; sn: Snipes | null; regimeState: string | undefined; brake: ReturnType<typeof useRegimeEngine>["brake"]; regime: ReturnType<typeof useRegimeEngine>["regime"]; sizeMult?: number | null;
  events: ReturnType<typeof useEventGuard> extends infer E ? (E extends { byS: infer B } ? B : undefined) | undefined : undefined; rvol: (s: string) => number | null | undefined; actFor: (s: string) => boolean; arch: ReturnType<typeof useArchetypes>; archRegime: string | undefined;
  onOpen: (s: string) => void; onArch: (c: ArchCand) => void; expected: string | null; lastGood: string | null;
  fp: FpState; big: Set<string>; ready: Set<string>; mood: Mood | null; eff: string | null;
}) {
  const [weights, setWeights] = useState("flags are rough counts, not votes · weights: default (k/20 sessions)");
  useEffect(() => { void loadJson<{ fitDate?: string }>("presence_weights.json").then((j) => { if (j?.fitDate) setWeights(`flags are rough counts, not votes · weights: fitted ${dayLabel(j.fitDate)}`); }); }, []);
  const lit = useMemo(() => new Set((p.P?.rows ?? []).filter((r) => r.tier !== "NOISE" && r.exceptionCount >= 4).map((r) => r.s)), [p.P]);
  const nForm = p.arch ? formingCount(p.arch.candidates) : null;
  return (
    <div className="t2-drawers c2-drawers" data-el="C2-DRAWERS">
      <p className="coherence-explainer t2-explain" data-explains="command" data-el="C2-EXPLAIN">{p.fp === "none" ? NO_FP_EXPLAIN : COMMAND_V2_EXPLAIN}</p>
      <div className="t2-drow">
        <Lazy label="All big-buyer names" el="C2-D-ALL">{() => <AllNames P={p.P} drFor={p.drFor} stale={p.stale} onOpen={p.onOpen} />}</Lazy>
        <Lazy label="Wheel view" el="C2-D-WHEEL">{() => <WheelDrawer P={p.P} drFor={p.drFor} stale={p.stale} failed={p.failed} onOpen={p.onOpen} />}</Lazy>
        <Lazy label={`Strong stocks that dipped (${p.sn?.candidates.length ?? "…"})`} el="C2-D-DIP">{() => <SnipeTable sn={p.sn} regime={p.regimeState} brake={p.brake} onOpen={p.onOpen} events={p.events as never} rvol={p.rvol} actFor={p.actFor} />}</Lazy>
        <Lazy label={`Other setups forming (${nForm ?? "…"})`} el="C2-D-OTHER">{() => <OtherSetups data={p.arch} events={p.events as never} regime={p.archRegime} onOpen={p.onArch} all />}</Lazy>
        <Lazy label="Groups moving together" el="C2-D-GROUPS">{() => <GroupsLoader lit={lit} onOpen={p.onOpen} />}</Lazy>
        <Lazy label="Four specialist coaches" el="C2-D-COACH">{() => <div className="c2-coach"><TeacherLanes onOpen={p.onOpen} big={p.big} ready={p.ready} mood={p.mood} bare /></div>}</Lazy>
        <Lazy label="Market today" el="C2-D-MARKET">{() => <div className="c2-market"><p data-el="C2-M-SMALL">{tierHeadline(p.eff, "small")}</p><p data-el="C2-M-LARGE">Below, the file's market read is for large caps:</p><div className="c2-engine" data-el="C2-ENGINE"><EngineStateLineLive /></div><TopBand regime={p.regime} brake={p.brake} sizeMult={p.sizeMult} /></div>}</Lazy>
        <Lazy label="Read all values" el="C2-D-VALUES">{() => <Values P={p.P} weights={weights} replay={p.replay} expected={p.expected} lastGood={p.lastGood} />}</Lazy>
      </div>
    </div>
  );
}
function AllNames({ P, drFor, stale, onOpen }: { P: Presence | null; drFor: (s: string) => ReturnType<ReturnType<typeof drMap>["get"]>; stale: boolean; onOpen: (s: string) => void }) {
  const { model } = useWheel(P, drFor as never, false, stale);
  return model ? <PresenceBars model={model} all onOpen={onOpen} /> : <p className="t2-grey">Loading.</p>;
}
function WheelDrawer({ P, drFor, stale, failed, onOpen }: { P: Presence | null; drFor: (s: string) => ReturnType<ReturnType<typeof drMap>["get"]>; stale: boolean; failed: boolean; onOpen: (s: string) => void }) {
  const [building, setBuilding] = useState(false);
  const { model, err } = useWheel(P, drFor as never, building, stale);
  const rows = P ? unusualRows(P, drFor, stale, 999) : [];
  return <PresenceWheel model={model} state={failed || err ? "error" : !P || !model ? "loading" : "ready"} failFile={failed ? "presence.json" : "today_slice.json"} building={building} onBuilding={setBuilding} onOpen={onOpen} rowDetails={new Map(rows.map((r) => [r.sym, r.hover]))} />;
}
function GroupsLoader({ lit, onOpen }: { lit: Set<string>; onOpen: (s: string) => void }) {
  const [R, setR] = useState<Radar | null>(null); const [A, setA] = useState<{ latestSession: string; events: AlertEv[] } | null>(null); const [pos, setPos] = useState<PosCopilot | null>(null);
  useEffect(() => {
    void loadJson<Radar>("cluster_radar.json").then((x) => x && setR(x));
    void loadJson<{ latestSession: string; events: AlertEv[] }>("alerts.json").then((x) => x && setA(x));
    void loadJson<PosCopilot>("positions_copilot.json").then((x) => x && setPos(x));
  }, []);
  return <GroupsCard R={R} A={A} pos={pos} lit={lit} onOpen={onOpen} />;
}
function Values({ P, weights, replay, expected, lastGood }: { P: Presence | null; weights: string; replay: string | null; expected: string | null; lastGood: string | null }) {
  if (!P) return <p>Big-buyer file not read.</p>;
  const c = P.counts ?? {};
  return (
    <div>
      <p>{hindFace(P.hindcast)}</p>
      <p>{weights}</p>
      <p>Counts today: {Object.entries(c).filter(([, v]) => typeof v === "number").map(([k, v]) => `${k.toLowerCase()} ${v}`).join(" · ")}</p>
      <p>Status: {P.status ?? "not read"}</p>
      {P.params?.presentRule && <p>List rule: {P.params.presentRule}</p>}
      {P.params?.buildingRule && <p>Building rule: {P.params.buildingRule}</p>}
      <p>Results due within three sessions: {(P.windowRows ?? []).map((w) => w.s).slice(0, 30).join(", ") || "none"}</p>
      <p data-el="C2-DEAL">{dealLine(P.rows.filter((r) => r.tier === "PRESENT" || r.tier === "IGNITED"))}</p>
      <p>{replay ? `Replay of ${replay}.` : ""} {expected ? `Expected session ${expected}.` : ""} {lastGood ? `Last good decisions: ${lastGood}.` : ""}</p>
      <p>{explainer("command")}</p>
      <p>{explainer("presence")}</p>
    </div>
  );
}
