import { formingCount } from "@/lib/archetypes";
const otherSetupCount = formingCount;
import { CommandVerdict } from "./CommandVerdict";
import { TeacherLanes } from "./TeacherLanes";
import { plain, sizeWord, resultsWord } from "@/lib/plain";
import { eventChip } from "@/lib/eventGuard";
/* COMMAND (W7-B, wave 1 of the attention revamp 2026-10-28): the one daily screen. Order = honesty line + regime band (C7) → PRESENCE → leader pullbacks (C4 row spark) → other setups → GROUPS (C6) → positions.
   No page scroll at 1600x1000. Every number sits beside a visual; the reason for anything is in the hover. Blue is reserved for ACT rows (none on a day with 0 buyable names). */
import { useEffect, useMemo, useState, type CSSProperties, type KeyboardEvent } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { useFreshness } from "@/components/freshness/Freshness";
import { hooks, actOfRow } from "@/lib/testhooks";
import { drMap, useDecisions } from "@/lib/useDecisions";
import { loadJson } from "@/lib/fileMeta";
import { dayLabel } from "@/lib/honesty";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { footprintWord, type Footprint } from "@/components/visual/FootprintStrip";
import { useJlaw, useRsQuality, rsQualityOf, floorsOf } from "@/lib/edges";
import { SnipeChips, snipeChips } from "@/components/visual/SnipeChips";
import { EventChip } from "@/components/visual/EventChip";
import { PlanRuler } from "@/components/visual/PlanRulerMini";
import { OtherSetups } from "./OtherSetups";
import { useFitRows } from "@/lib/fitRows";
import { useArchetypes, type ArchCand } from "@/lib/archetypes";
import { useEventGuard, type EventRow } from "@/lib/eventGuard";
import type { Plan, Cand, Snipes, LpContext } from "@/lib/snipes";
import { sizeWords, type BrakeLike } from "@/lib/regimeSay";
import { nothingProven } from "@/lib/featureRegistry";
import { useEdge, EdgeStockDrawer } from "../today/edge/EdgeDrawer";
import type { Slice, Row } from "@/lib/todaySlice";
import type { AlertEv } from "@/lib/stories";
import { usePresence } from "@/lib/presence";
import { PresenceWheelPanel } from "./PresenceWheel";
import { RowSpark } from "./RowSpark";
import { TopBand } from "./TopBand";
import { EngineFilterPill, useEngFilter } from "@/components/pe/PeLinks";
import { GroupsCard, type Radar, type PosCopilot } from "./GroupsCard";
import { CommandV2 } from "./CommandV2";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "./command.css";

const ARTBOARD = 1600;
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dmon = (d: string | null | undefined) => (d ? `${Number(d.slice(8, 10))} ${MON[Number(d.slice(5, 7)) - 1]}` : "–");
const px = (v: number | null | undefined) => (v == null ? "–" : v >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : v.toFixed(1));

/* ---------------------------------------------------------------- snipe data */
/* snipe payload types live in lib/snipes.ts (shared with the stock drawer) */
export type { Footprint };

function whyStatus(c: Cand, regime: string | undefined): string {
  if (c.status === "ACT") return "Buy window: enter at today's close (next open also works, untested). Stop = 5-day low. Sell at the day-3 close if it is under +0.5R, otherwise at day 5.";
  if (regime === "FLUSH") return "Flush day: no new buys today. Watch it for the next 1–2 days.";
  if ((c.reasons ?? []).some((r) => /brake|size/i.test(r))) return "Size is cut to zero right now by the brake.";
  return "Watch only: today is not a buy day for this setup.";
}

/* The snipe table, 6 columns (design/LIVE_AUDIT_BACKLOG_2026-10-26.md Part II Move 1). Constants that do not vary by row (mode, time-stop, quantity, evidence) are said ONCE in the header;
   the rows keep only what differs: who, what to do, how good a leader, what supports it, the R ruler, the room. The 20 delivery pins per name live on the drawer chart (one synthesised verdict here).
   Sources: ~/.claude/skills/lieflat-charts (F12 / hairline R-ruler grammar kept, one scale for every row; card anatomy: conclusion title, constants in the subtitle) and
   ~/.claude/skills/visualization-builder (one message per column; direct words instead of micro-marks; nothing removed without a hover or Layer 2 home).
   Data: setups.json snipes (+ the wave 3 fields rsQuality / confluence / eventChip when present), rs_quality.json, jlaw_edges.json, edge.json (volume). Provisional and untested: readings, never gates. */
const FP_WORD: Record<string, string> = { ACCUMULATION: "Buyers adding", HEAVY_DELIVERY_UP: "Heavy delivery, late lift missing", ABSORPTION: "Buyers soaking up supply", QUIET: "Quiet dip", CHURN: "Churning" };
export function SnipeTable({ sn, regime, brake, onOpen, events, rvol, actFor }: { sn: Snipes | null; regime: string | undefined; brake?: BrakeLike | null; onOpen: (s: string) => void; events: Map<string, EventRow> | undefined; rvol: (s: string) => number | null | undefined; actFor: (s: string) => boolean }) {
  const ef = useEngFilter();
  const rows = (sn?.candidates ?? []).filter((c) => !ef.syms || ef.syms.has(c.s));
  const RSQ = useRsQuality(), JL = useJlaw();
  const [all, setAll] = useState(false);
  const flushNote = regime === "FLUSH" ? "Flush day: no new buys today. The list shows what to stalk for the next 1–2 days." : null;
  const mult = sn?.sizeMultiplier;
  /* fit by construction: rows that fit inside the card are shown; "+N more" opens the rest and the list then scrolls inside the card (the page never scrolls) */
  const { cardRef, listRef: tbRef, shown } = useFitRows<HTMLElement, HTMLDivElement>(rows.length, "cm-tr", 1, [events, RSQ, JL], 36, all);
  const nAct = rows.filter((c) => c.status === "ACT").length, nStalk = rows.length - nAct;
  const tsDates = [...new Set(rows.map((c) => c.plan?.timeStop?.date).filter(Boolean))] as string[];
  const qty = rows.reduce((a, c) => a + (c.plan?.size?.shares ?? 0), 0);
  const mode = nAct === 0 ? `All ${rows.length} watch only` : nStalk === 0 ? `All ${rows.length} in the buy window` : `${nAct} in the buy window · ${nStalk} watch only`;
  const consts = [mode, tsDates.length === 1 ? `Exit check: day-3 close if it has not gained half its risk, else day 5` : tsDates.length > 1 ? "Exit check: hover a row" : "", qty === 0 && mult != null ? sizeWord(mult, brake) : "", "Tested on 2021–26 sell-offs"].filter(Boolean);
  const more = rows.length - shown;
  return (
    <section className={"cm-card cm-snipes" + (nAct > 0 ? " has-act" : "") + (all ? " is-all" : "")} aria-label="Strong stocks that dipped" ref={cardRef} {...hooks("C-LP", { mt: "CONTRADICTED", act: rows.some((c) => c.status === "ACT" && actFor(c.s)) })}>
      {ef.eng ? <EngineFilterPill eng={ef.eng} label={ef.pill ?? undefined} onClear={() => ef.setEng(null)} /> : null}
      <div className="cm-h"><h2>{rows.length ? `Strong stocks that dipped · ${rows.length}` : "No strong stock dipped today"}</h2><CommandVerdict id="lp_post_flush" />
        <span className="cm-sub" data-rank-header>{flushNote ?? (rows.length ? "Ranked by published pullback rank today; watch until proven." : "None today.")}</span></div>
      <div className="cm-tb" ref={tbRef}>
        {rows.length > 0 && <div className="cm-th"><span>Stock</span><span title="What to do now: the buy trigger and the event guard">What to do</span><span title="3-month strength against all stocks, and whether it was earned on buying days">How strong</span><span title="Support floors under the pullback, and the last 20 sessions as a hairline of the close. Glyphs sit on the day they happened: delivery delivery well above its usual, ▲ the close was lifted late in the day, ■ it closed near the day's high. Hover the line for the dates.">Support</span><span title="Last 20 sessions as a hairline of the close. delivery delivery well above its usual; ▲ close lifted late; ■ closed near high. Hover for dates.">20 days</span><span title="Stop, entry and one risk up on one scale (one risk = the distance to the stop); the dark run is the room before first supply">Plan: wrong below → buy at → one risk up</span></div>}
        {rows.map((c, i) => {
          const p = c.plan, room = p?.room?.firstSupplyR, warnRoom = room != null && room < 1, oneR = p ? (p.optionalExit?.oneR ?? p.entry + (p.entry - p.stop)) : null;
          const rq = rsQualityOf(c, RSQ?.get(c.s)), fl = floorsOf(c, JL?.get(c.s)), fpc = c.footprint?.latest ?? null, rv = rvol(c.s);
          const dist = fpc === "DISTRIBUTION", fpWord = dist ? `${plain("DISTRIBUTION").body}${rv != null ? ` (${rv.toFixed(1)}× its usual volume today)` : ""}` : fpc ? FP_WORD[fpc] ?? footprintWord(fpc) : "";
          const weak = c.rs63 < 75 || rq?.warn || fl.n === 0;
          const rankReason = weak ? `Ranked by published pullback rank; ${c.rs63 < 75 ? "3-month strength" : rq?.warn ? "buying-day strength" : "support"} weak` : "";
          const ev = events?.get(c.s), guard = eventChip(ev, c.catalystWindow);
          const evChip = guard && ev ? <span className={`ev-chip is-${guard.tone}`} title={guard.tip}>{resultsWord(ev.eventStatus, ev.sessionsAway, !!c.catalystWindow)}</span> : typeof c.eventChip === "string" && c.eventChip && !/clear/i.test(c.eventStatus ?? "") ? <span className="ev-chip is-med" title={c.eventChip}>{resultsWord(c.eventStatus ?? "")}</span> : null;
          return (
            <div key={c.s} className="cm-tr" data-rank={i+1} data-weak={weak || undefined} data-weak-reason={rankReason || undefined} {...act(() => onOpen(c.s))} title={`${whyStatus(c, regime)} ${fpWord ? fpWord + ". " : ""}${c.s}: ${c.reasons.join(" · ")}${c.warnings.length ? ` · ${c.warnings.join(" · ")}` : ""}${c.hazardInfo?.length ? ` · ${c.hazardInfo.join(", ")}` : ""}${p ? ` · time-stop ${dmon(p.timeStop?.date)}${p.timeStop?.rule ? ` (${p.timeStop.rule})` : ""} · qty ${p.size?.shares ?? 0}${p.size?.basis ? ` (${p.size.basis})` : ""}` : ""}`}>
              <span className="cm-sym"><span className="cm-rk">{i + 1}</span><b title={c.theme ?? ""}>{c.s}</b>{rankReason && <small className="cm-rank-reason">{rankReason}</small>}</span>
              <span className="cm-act">
                {c.status === "ACT" && actFor(c.s) && <span className="cm-chip is-act" data-act={actFor(c.s) ? "1" : undefined} title={whyStatus(c, regime)}>BUY</span>}
                <SnipeChips f={c} compact status={c.status} />
                {c.status !== "ACT" && !snipeChips(c, c.status).some((x) => x.key === "trg") && <span className="cm-chip is-watch" title={whyStatus(c, regime)}>WATCH</span>}
                {evChip}
              </span>
              <span className="cm-lq" title={`${c.s}: 3-month strength (code RS63) ${Math.round(c.rs63)} of 100, 5-day ${Math.round(c.rs5)}.${rq ? " " + rq.tip : " Quality reading not available for this name."}`}><b>beats {Math.round(c.rs63)} in 100 over 3 months</b>{rq && <span className={rq.warn ? "is-warn" : ""}> · {rq.warn ? "⚠ " : ""}{rq.word}</span>}</span>
              <span className={"cm-sf" + (dist ? " is-dist" : "")} title={`${fl.label ? `${fl.label} meet under the pullback. ` : ""}${fl.text}${fl.text ? " · " : ""}Last session: ${footprintWord(fpc)}${c.footprint?.dvz != null ? `, delivery value z ${c.footprint.dvz.toFixed(1)}` : ""}${c.footprint?.ls != null ? `, late strength ${c.footprint.ls >= 0 ? "+" : ""}${c.footprint.ls.toFixed(2)} ADR` : ""}. The 20-day delivery strip is on the drawer chart.`}>
                <span className="cm-sft">{fl.label && <span className={fl.n === 0 ? "is-none" : ""}>{fl.label}</span>}{dist && <b className="is-dist">{fpWord}</b>}{!dist && fpWord && <span>{fpWord}</span>}{!fl.label && !fpWord && <span className="cm-na">–</span>}</span></span><span className="cm-spark"><RowSpark sym={c.s} /></span>
              <span className="cm-rl" title={`Stop ${px(p?.stop)} (${p?.riskPct ?? "–"}% below entry, ${p?.riskAdr ?? "–"} average daily ranges) · entry ${px(p?.entry)} · +1R ${px(oneR)} · first supply room ${room ?? "not read"}R`}><PlanRuler p={p} w={150} ink={c.status !== "ACT"} /><span className="cm-rn">{px(p?.stop)} → <b>{px(p?.entry)}</b> → {px(oneR)}</span></span>
            </div>
          );
        })}
        {!rows.length && <div className="cm-empty">No candidates: {regime === "FLUSH" ? "washout day; watch for the next 1–2 days." : "no strong stock passed the pullback rules today."}{(sn?.blocked?.length ?? 0) > 0 && <> {sn!.blocked.length} blocked (see the map).</>}</div>}
      </div>
      {(more > 0 || all) && <button type="button" className="cm-more-btn" onClick={() => setAll((v) => !v)} aria-expanded={all} title={all ? "Show only the rows that fit" : `${more} more candidate${more === 1 ? "" : "s"}: ${rows.slice(shown).map((c) => c.s).join(", ")}`}>{all ? "▴ show fewer" : `▾ +${more} more`}</button>}
      <div className="cm-table-details">
        <details className="cm-drawer"><summary>Size &amp; risk tonight</summary><p title={`Capital ${sn?.sizing?.capital ?? "?"}, risk ${sn?.sizing?.riskPct ?? "?"}% per trade, max open heat ${sn?.sizing?.maxOpenHeatPct ?? "?"}%. Size multiplier ×${mult ?? "?"} comes from the regime and the brake. ${brake?.reason ?? ""}`}>{sizeWord(mult, brake)} · {sn?.sizing?.riskPct ?? "Not read"}% of the account per trade · {sn?.sizing?.maxOpenHeatPct ?? "Not read"}% open risk limit</p></details>
        <details className="cm-drawer"><summary>How this list is made</summary><p>{consts.join(" · ")}</p></details>
      </div>
    </section>
  );
}

/* the archetype the drawer was opened from: a listed snipe candidate, or a name the engine blocked (both are leader-pullback context) */
const lpOf = (sn: Snipes | null, sym: string): LpContext | undefined => { const cand = sn?.candidates.find((x) => x.s === sym), blocked = sn?.blocked.find((x) => x.s === sym); return cand || blocked ? { s: sym, cand, blocked } : undefined; };

/* ---------------------------------------------------------------- screen */
/* Overhaul v2 (8 Nov 2026): #command renders CommandV2 (brief design/ux_overhaul/briefs/V2_COMMAND_2026-11.md). The v1 screen is kept whole below as CommandScreenV1;
   its panels are mounted unchanged inside the v2 drawers, and the v1 big-buyer header + bars live in LAB › Retired. */
export function CommandScreen({ onNav }: { onNav: (tab: string) => void }) { return <CommandV2 onNav={onNav} />; }
export function CommandScreenV1({ onNav }: { onNav: (tab: string) => void }) {
  const { regime, snipes, brake } = useRegimeEngine(); const edge = useEdge(); const { P, replay, failed } = usePresence();
  const [slice, setSlice] = useState<Slice | null>(null); const [radar, setRadar] = useState<Radar | null>(null); const [alerts, setAlerts] = useState<{ latestSession: string; events: AlertEv[] } | null>(null);
  const [pos, setPos] = useState<PosCopilot | null>(null); const [sym, setSymRaw] = useState<string | null>(null); const [arch, setArch] = useState<ArchCand | null>(null); const [h, setH] = useState(window.innerHeight);
  const ARCH = useArchetypes(); const EV = useEventGuard(); const F = useFreshness(); const DRL = useDecisions(); const [weights, setWeights] = useState("flags are rough counts, not votes · weights: default (k/20 sessions)");
  useEffect(() => { void loadJson<{ fitDate?: string }>("presence_weights.json").then((j) => { if (j?.fitDate) setWeights(`flags are rough counts, not votes · weights: fitted ${dayLabel(j.fitDate)}`); }); }, []);
  /* one door for the drawer: a row opens it with the archetype it came from (so the drawer judges the stock by that setup, never by the breakout rubric) */
  const setSym = (s: string | null) => { setSymRaw(s); setArch(null); }; const openArch = (c: ArchCand) => { setSymRaw(c.s); setArch(c); };
  useEffect(() => { const f = () => setH(window.innerHeight); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  useEffect(() => {
    const j = <T,>(u: string, set: (x: T) => void) => fetch(u).then((r) => (r.ok ? r.json() : null)).then((x) => x && set(x as T)).catch(() => undefined);
    void j<Slice>("/data/today_slice.json", setSlice); void j<Radar>("/data/cluster_radar.json", setRadar); void j<{ latestSession: string; events: AlertEv[] }>("/data/alerts.json", setAlerts);
    void j<PosCopilot>("/data/positions_copilot.json", setPos);
  }, []);
  useEffect(() => { const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") setSym(null); }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, []);
  const rowsBy = useMemo(() => new Map<string, Row>((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  /* members lit in Presence (4+ flags, not a stand-aside name): the GROUPS card counts them per group */
  const lit = useMemo(() => new Set((P?.rows ?? []).filter((r) => r.tier !== "NOISE" && r.exceptionCount >= 4).map((r) => r.s)), [P]);
  const drm = useMemo(() => drMap(DRL), [DRL]);
  /* a replay of an older presence file must not borrow today's decision record, and an old file is not "stale": it is a replay on purpose */
  const drFor = (s: string) => (replay ? undefined : drm.get(`PRESENCE:${s}`));
  const presStale = !replay && !!F && !!P && P.session < F.expected;
  const sn = snipes as Snipes | null; const rootStyle = { height: h, maxWidth: ARTBOARD, width: "100%", margin: "0 auto" } as CSSProperties;
  const nAct = sn ? sn.candidates.filter((c) => c.status === "ACT").length : null;
  return (
    <div className="sm-root cm-root" style={rootStyle}>
      <Masthead current="command" onNav={onNav} />
      <HonestyLine screen="command" el="C-HON" unproven={nothingProven(["lp_post_flush", "cluster_radar_states"])} what="Names with unusual buying and strong stocks that dipped" doText={nAct == null ? "loading" : nAct === 0 ? "watch, nothing is ready" : `${nAct} can be bought, see the pullbacks`} />
      <div className="cm-body">
        <TopBand regime={regime} brake={brake} sizeMult={snipes?.sizeMultiplier} />
        <PresenceWheelPanel P={P} replay={replay} failed={failed} onOpen={setSym} drFor={drFor} stale={presStale} expected={F ? dayLabel(F.expected) : null} lastGood={DRL && DRL.kind !== "unavailable" ? dayLabel(DRL.doc.lastGoodSession ?? undefined) : null} weights={weights} />
        <SnipeTable sn={sn} regime={regime?.state} brake={brake} onOpen={setSym} events={EV?.byS} rvol={(x) => edge?.stocks[x]?.ind.rvol20} actFor={(x) => !replay && actOfRow(drm.get(`LEADER_PULLBACK:${x}`))} />
        <div className="cm-secondary">
          <TeacherLanes onOpen={setSym}/>
          <details className="cm-drawer"><summary>Other setups forming ({ARCH ? otherSetupCount(ARCH.candidates) : "…"})</summary><OtherSetups data={ARCH} events={EV?.byS} regime={ARCH?.regime?.state ?? regime?.state} onOpen={openArch} all /></details>
          <details className="cm-drawer"><summary>Groups moving together</summary><GroupsCard R={radar} A={alerts} pos={pos} lit={lit} onOpen={setSym} /></details>
        </div>
      </div>
      {sym && edge && slice && (
        <div className="np-scrim" onClick={() => setSym(null)}>
          <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={sym} onClick={(e) => e.stopPropagation()}>
            <EdgeStockDrawer sym={sym} r={rowsBy.get(sym)} e={edge.stocks[sym]} edge={edge} rowsBy={rowsBy} onClose={() => setSym(null)} onGroup={() => undefined} lp={arch ? undefined : lpOf(sn, sym)} arch={arch ?? undefined} archData={ARCH ?? undefined} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />
          </div>
        </div>
      )}
    </div>
  );
}
