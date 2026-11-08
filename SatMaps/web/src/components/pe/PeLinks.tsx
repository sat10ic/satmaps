/* PE_UI interlink components (design/PE_UI_INTERLINK_SPEC_2026-11-01.md sections 2-4). Ink and greys only; blue is ACT only and is not used here.
   Every block says EXPERIMENTAL / attention only and falls back to a calm line when its file is missing. */
import { HoverTerm } from "@/components/HoverTerm";
import { stateSentence, sizeWord, moodWord, verdictWord } from "@/lib/plain";
import type { BrakeLike } from "@/lib/regimeSay";
import { useEffect, type CSSProperties } from "react";
import { useHoverPublisher } from "@/components/viz/HoverBus";
import { hashWithEng, useEngineFilter } from "@/lib/useEngineFilter";
import { engSymbols, engPillText, at, engineStateModel, switchboardModel, teacherChipsFor, teacherSetupRows, teacherSetupWords, stageFor, sizeNoteFor, kalmanFor, exitPlanModel, panelFromHash, EXIT_VERSION_DEFAULT, type SwitchCell, type SwitchModel, type TeacherChip, type EngineState } from "@/lib/polyEngine";
import { PeCalm, PeStateStripView, PeStateTableView, usePeDoc } from "./PeEngine";

/* ---------------------------------------------------------------- state line (TOP BAND, MARKET hero) */

export function EngineStateLineView({ ms, t }: { ms: unknown | null; t: unknown | null }) {
  if (ms === null || ms === undefined) return <PeCalm what="Market state" file="market_state.json" builder="web/tools/market_state.py" />;
  const e: EngineState | null = engineStateModel(ms, t);
  if (!e) return <PeCalm what="Market state" file="market_state.json" builder="web/tools/market_state.py" />;
  return (
    <a className="pe-state-line" href="#market?panel=state" data-pe="state-line" title="Open the MARKET state panel: the router tests and the setup switches">
      <b>{e.head}</b>
      <span className="pe-state-sub">{e.sub}</span>
    </a>
  );
}

/** The three router tests as pass / fail ticks, for the state panel and the hover. */
export function RouterTestsView({ ms, t }: { ms: unknown | null; t: unknown | null }) {
  const e = engineStateModel(ms, t);
  if (!e) return null;
  return (
    <ul className="pe-tests" aria-label="Router tests" data-pe="router-tests">
      {e.tests.map((x) => (
        <li key={x.label}><i aria-hidden="true">{x.pass === true ? "✓" : x.pass === false ? "✗" : "–"}</i> {x.label}: <b>{x.word}</b></li>
      ))}
    </ul>
  );
}

/* ---------------------------------------------------------------- switchboard (MARKET full, TONIGHT compact) */

function CellView({ c, max, compact, onPick }: { c: SwitchCell; max: number; compact?: boolean; onPick: (id: string) => void }) {
  const pub = useHoverPublisher();
  const style = { "--pe-w": `${Math.round((c.fired / max) * 100)}%` } as CSSProperties;
  const tip = `${c.words}: ${c.mechanism}. Setup id: ${c.setupId}. Intended in ${c.gate}; ${c.on ? "ON today" : "OFF today"}${c.on ? "" : c.shadow != null ? `, would fire ${c.shadow} if EXPANDING` : ""}. ${c.provisional ? "PROVISIONAL parameters. " : ""}EXPERIMENTAL: attention only.`;
  return (
    <button
      type="button"
      className={"pe-cell-sw" + (c.on ? " is-on" : " is-off") + (c.provisional ? " is-prov" : "")}
      style={style}
      title={tip}
      onMouseEnter={() => pub(`setup:${c.setupId}`, c.members)}
      onMouseLeave={() => pub(null)}
      onFocus={() => pub(`setup:${c.setupId}`, c.members)}
      onBlur={() => pub(null)}
      onClick={() => onPick(c.setupId)}
      data-pe="switch-cell"
      data-viz-bus-owner="true"
    >
      <span className="pe-sw-name">{compact ? c.words.split(" ")[0] : c.words}</span>
      <span className="pe-sw-bar" aria-hidden="true"><i /></span>
      <span className="pe-sw-n">{c.fired}{!c.on && c.shadow != null ? ` · ${c.shadow} if EXPANDING` : ""}</span>
    </button>
  );
}

export function SwitchboardView({ m, compact = false, onPick }: { m: SwitchModel | null; compact?: boolean; onPick: (id: string) => void }) {
  if (!m) return <PeCalm what="Setup switchboard" file="teachers.json" builder="web/tools/teachers/dispatcher.py" />;
  return (
    <div className={"pe-switch" + (compact ? " is-compact" : "")} data-pe="switchboard" aria-label="Teacher setups by state">
      {m.columns.map((col) => (
        <div key={col.teacher} className="pe-sw-col">
          <div className="pe-sw-h">{col.teacher} <span>{col.on} on · {col.fired} fired</span></div>
          {col.cells.filter((c) => c.on).sort((a, b) => b.fired - a.fired).map((c) => <CellView key={c.setupId} c={c} max={m.maxFired} compact={compact} onPick={onPick} />)}
          {!compact && col.cells.some((c) => !c.on) && <details className="pe-off-group"><summary>{col.cells.filter((c) => !c.on).length} off today (need {Array.from(new Set(col.cells.filter((c) => !c.on).map((c) => c.gate))).join(" / ")}) · would fire {col.cells.filter((c) => !c.on).reduce((n, c) => n + (c.shadow ?? 0), 0)}</summary>{col.cells.filter((c) => !c.on).map((c) => <CellView key={c.setupId} c={c} max={m.maxFired} onPick={onPick} />)}</details>}
        </div>
      ))}
      {!compact && m.shared.length > 0 && <div className="pe-sw-note">Shared: {m.shared.map((c) => c.words).join(", ")}</div>}
      {!compact && <div className="pe-sw-note">Bar length uses one shared scale: fired count relative to the busiest setup shown. Solid = ON in {m.state ?? "today's"} state; striped = OFF; dotted border = provisional.</div>}
      {compact && <div className="pe-sw-note">EXPERIMENTAL · attention only · dotted border = provisional.</div>}
    </div>
  );
}

/** The ?eng= filter for a list screen: the setup id, its setter, the symbols that fired it (null = no filter, or teachers.json missing) and the pill text. */
export function useEngFilter(): { eng: string | null; setEng: (id: string | null) => void; syms: Set<string> | null; pill: string | null } {
  const [eng, setEng] = useEngineFilter();
  const t = usePeDoc<unknown>("teachers.json");
  return { eng, setEng, syms: engSymbols(t.doc, eng), pill: engPillText(t.doc, eng) };
}

/** Live: reads teachers.json and market_state.json, sets ?eng= on click. */
export function SwitchboardLive({ compact = false }: { compact?: boolean }) {
  const ms = usePeDoc<unknown>("market_state.json"), t = usePeDoc<unknown>("teachers.json");
  const [, setEng] = useEngineFilter();
  if (!ms.ready || !t.ready) return null;
  return <SwitchboardView m={switchboardModel(t.doc, ms.doc)} compact={compact} onPick={(id) => setEng(id)} />;
}

/** One compact count bar per teacher on TONIGHT; selecting it opens MARKET's full switchboard. */
export function TonightTeacherSummary() {
  const ms = usePeDoc<unknown>("market_state.json"), t = usePeDoc<unknown>("teachers.json");
  if (!ms.ready || !t.ready) return null;
  const m = switchboardModel(t.doc, ms.doc);
  if (!m) return <section className="pe-tonight-summary mk-panel" role="status"><div className="pe-tonight-head mk-ph"><b>ENGINE TONIGHT</b><span>setups fired tonight · being tested</span></div><div className="pe-tonight-empty">Teacher summary not built yet.</div></section>;
  const max = Math.max(1, ...m.columns.map((c) => c.fired));
  return (
    <section className="pe-tonight-summary mk-panel" aria-label="Teacher setup activity tonight" data-pe="tonight-teachers">
      <div className="pe-tonight-head mk-ph"><b>ENGINE TONIGHT</b><span>setups fired tonight · being tested</span></div>
      <div className="pe-tonight-bars">
        {m.columns.map((c) => <a key={c.teacher} href="#market?panel=state" title={`${c.teacher}: ${c.fired} setup-stock fires today. Open MARKET for the full switchboard.`}>
          <b>{c.teacher}</b><span className="pe-tonight-track" aria-hidden="true"><i style={{ width: `${Math.round((c.fired / max) * 100)}%` }} /></span><span>{c.fired}</span>
        </a>)}
      </div>
    </section>
  );
}

/* ---------------------------------------------------------------- filter pill */

export function EngineFilterPill({ eng, label, onClear }: { eng: string | null; label?: string; onClear: () => void }) {
  if (!eng) return null;
  return (
    <div className="pe-pill" role="status" data-pe="filter-pill">
      <span>Showing: {label ?? eng}</span>
      <button type="button" className="pe-pill-x" aria-label="Clear the setup filter" onClick={onClear}>✕</button>
    </div>
  );
}

/* ---------------------------------------------------------------- row chips (budget: 2 chips per row) */

export function TeacherChipChip({ chip }: { chip: TeacherChip }) {
  return (
    <span className={"pe-chip is-experimental" + (chip.provisional ? " is-provisional" : "")} data-pe="teacher-chip" title={`${chip.label}. Setup id: ${chip.key}. ${chip.mechanism}. Intended today: ${chip.intendedToday ? "yes" : "no"}. ${chip.provisional ? "PROVISIONAL parameters. " : ""}EXPERIMENTAL: attention only, not sized.`}>
      {chip.label}{chip.provisional ? " · prov." : ""}
    </span>
  );
}

/** Up to one teacher chip plus one stage chip (budget: 2 per row), with "+N" for the rest. Renders nothing without the files. */
export function PeRowChips({ sym, teacherDoc, structureDoc }: { sym: string; teacherDoc: unknown | null; structureDoc: unknown | null }) {
  const chips = teacherChipsFor(teacherDoc, sym, 2);
  const st = stageFor(structureDoc, sym);
  if (!chips.length && !st) return null;
  const first = chips[0];
  return (
    <span className="pe-rowchips" data-pe="row-chips">
      {first ? <TeacherChipChip chip={first} /> : null}
      {st ? <span className={"pe-chip" + (st.veto ? " is-veto" : "")} data-pe="stage-chip" title={st.tip}>{st.headline}</span> : null}
      {chips.length > 1 ? <span className="pe-more" title={chips.slice(1).map((c) => c.label).join(" · ")}>+{chips.length - 1}</span> : null}
    </span>
  );
}

/** Live row chips: loads both files once and renders PeRowChips. */
export function PeRowChipsLive({ sym }: { sym: string }) {
  const t = usePeDoc<unknown>("teachers.json"), s = usePeDoc<unknown>("structure.json");
  if (!t.ready || !s.ready) return null;
  return <PeRowChips sym={sym} teacherDoc={t.doc} structureDoc={s.doc} />;
}

/* ---------------------------------------------------------------- exit line and sizing (card / SETUPS / HOLDINGS) */

/** Today's exit branch in plain words, read from exit_versions.json (the version the producer names, default poly_default).
 *  The other branch and the legacy rule are in the hover. Calm line when the file is missing. */
export function ExitPlanLineView({ vx, state, version, plain = false }: { vx: unknown | null; state: string | null; version?: string | null; plain?: boolean }) {
  if (vx === null || vx === undefined) return <span className="pe-calm" data-pe="exit-line">Exit wording not built yet: exit_versions.json is missing. Builder: web/tools/archetypes.py --export-exit-versions.</span>;
  const x = exitPlanModel(vx, state, version ?? EXIT_VERSION_DEFAULT);
  if (!x) return <span className="pe-calm" data-pe="exit-line">Exit version {version ?? EXIT_VERSION_DEFAULT} is not in exit_versions.json.</span>;
  return <span className="pe-exit" data-pe="exit-line" data-exit-state={x.state ?? "none"} title={`${x.line}\n${x.hover}`}>{plain ? x.line.replace(/router/gi, "market mood").replace(/legacy rule/gi, "older rule").replace(/CHOPPY|EXPANDING|TRENDING|RECOVERING/g, word => (moodWord(word).replace(/^Trend: /, "").split(",")[0] ?? word)).replace(/([+]?[\d.]+)R\b/g, "$1 times the entry risk") : x.line}</span>;
}

/** Live: reads exit_versions.json once. */
export function ExitPlanLineLive({ state, version, plain = false }: { state: string | null; version?: string | null; plain?: boolean }) {
  const vx = usePeDoc<unknown>("exit_versions.json");
  if (!vx.ready) return null;
  return <ExitPlanLineView vx={vx.doc} state={state} version={version} plain={plain} />;
}

/** Sizing cell with the survival ladder in the hover; attentionOnly for teacher lanes ("attention only · 0 sh"). */
export function SizingCellView({ size, attentionOnly = false, plain = false }: { size: unknown | null; attentionOnly?: boolean; plain?: boolean }) {
  if (attentionOnly) return <span className="pe-size" data-pe="size-cell" title="Teacher lanes are attention only: never sized until forward paper proves them.">attention only · 0 sh (experimental)</span>;
  const n = sizeNoteFor(size);
  if (!n) return null;
  const sh = n.shares != null && n.shares > 0 ? ` · ${n.shares} sh` : "";
  const bindingKey = typeof (size as { binding?: unknown })?.binding === "string" ? String((size as { binding: string }).binding) : "";
  const ladder = n.hasRules ? n.rules.map((r) => (bindingKey && r.toLowerCase().includes(bindingKey === "adtv" ? "liquidity" : bindingKey) ? `▸ ${r}` : `  ${r}`)).join("\n") : "rule list not in this setups.json: rebuild with web/tools/build_setups.py to see the full ladder";
  return <span className="pe-size" data-pe="size-cell" title={`${n.text}\n${ladder}`}>{plain ? (n.shares != null ? `${n.shares} shares (${bindingKey === "adtv" ? "limited by daily volume" : `limited by ${n.bound}`})` : "Size not available") : n.text.replace(" · bound by", `${sh} · bound by`)}</span>;
}

/* ---------------------------------------------------------------- WHY IT FIRED (stock card, top section) */

export function WhyFiredBlockView({ sym, t, structure, kalman, state }: { sym: string; t: unknown | null; structure: unknown | null; kalman: unknown | null; state: string | null }) {
  const chips = teacherChipsFor(t, sym, 2);
  const st = stageFor(structure, sym);
  const kh = kalmanFor(kalman, sym);
  if (!chips.length && !st && !kh) return null;
  return (
    <section className="pe-why mk-panel" aria-label="Why it fired" data-pe="why-fired">
      <div className="pe-block-h mk-ph"><b>WHY IT FIRED</b><span className="pe-note">EXPERIMENTAL · attention only</span></div>
      {chips.map((c) => (
        <div key={c.key} className="pe-why-row">
          <TeacherChipChip chip={c} />
          <span className="pe-why-mech">{c.mechanism}</span>
          <span className={"pe-why-ok"}>{c.intendedToday ? `✓ allowed in ${state ?? "today's state"}` : `✗ not allowed in ${state ?? "today's state"}`}</span>
        </div>
      ))}
      {st ? <div className="pe-why-row"><span className="pe-chip" title={st.tip}>{st.headline}</span></div> : null}
      {kh ? <div className="pe-why-row"><span className="pe-kalman" title="Kalman filter read: UNTESTED, PROVISIONAL constants.">Kalman: {kh.text}</span></div> : null}
    </section>
  );
}

/** Live card block: loads the four files it needs. */
export function WhyFiredBlockLive({ sym }: { sym: string }) {
  const t = usePeDoc<unknown>("teachers.json"), s = usePeDoc<unknown>("structure.json"), k = usePeDoc<unknown>("kalman.json"), ms = usePeDoc<unknown>("market_state.json");
  if (!t.ready || !s.ready || !k.ready || !ms.ready) return null;
  const state = (ms.doc as { router?: { state?: { value?: string } } } | null)?.router?.state?.value ?? null;
  return <WhyFiredBlockView sym={sym} t={t.doc} structure={s.doc} kalman={k.doc} state={state} />;
}

/* ---------------------------------------------------------------- TONIGHT top band line (live) */

export function EngineStateLineLive({ plainSize, plainBrake }: { plainSize?: number | null; plainBrake?: BrakeLike | null } = {}) {
  const ms = usePeDoc<unknown>("market_state.json"), t = usePeDoc<unknown>("teachers.json");
  if (!ms.ready || !t.ready) return null;
  if (plainSize !== undefined) return <a className="pe-state-line" href="#market"><HoverTerm term={engineStateModel(ms.doc, t.doc)?.head ?? "Market state"} detail={engineStateModel(ms.doc, t.doc)?.sub}>{stateSentence(ms.doc)} {sizeWord(plainSize, plainBrake)}.</HoverTerm></a>;
  return <EngineStateLineView ms={ms.doc} t={t.doc} />;
}

/* ---------------------------------------------------------------- MARKET engine block (state line, router tests, state strip, full switchboard) */

export function MarketEngineBlock({ onOpenGroupChart }: { onOpenGroupChart?: () => void }) {
  const ms = usePeDoc<unknown>("market_state.json"), t = usePeDoc<unknown>("teachers.json");
  useEffect(() => {
    if (!ms.ready || !t.ready || panelFromHash(window.location.hash) !== "state") return;
    const el = document.getElementById("pe-state");
    el?.scrollIntoView({ behavior: "smooth", block: "start" });
    el?.classList.add("is-targeted");
    const timer = window.setTimeout(() => el?.classList.remove("is-targeted"), 2400);
    return () => window.clearTimeout(timer);
  }, [ms.ready, t.ready]);
  if (!ms.ready || !t.ready) return null;
  return (
    <section className="pe-market mk-panel" id="pe-state" aria-label="Market engine: state and setup switches" data-pe="market-engine">
      <div className="pe-market-head mk-ph"><h2>Which setups are on today?</h2><span>EXPERIMENTAL · attention only</span></div>
      <SwitchboardView m={switchboardModel(t.doc, ms.doc)} onPick={(id) => { window.location.hash = hashWithEng("#command", id); }} />
      <div className="pe-brush-cue"><span>Hover a setup to highlight matching groups below.</span>{onOpenGroupChart && <button type="button" onClick={onOpenGroupChart}>Open group chart</button>}</div>
    </section>
  );
}

/* ---------------------------------------------------------------- LAB: setup sheets, full state table, coverage */

export function LabEngineBlock() {
  const ms = usePeDoc<unknown>("market_state.json"), t = usePeDoc<unknown>("teachers.json");
  if (!ms.ready || !t.ready) return null;
  const rows = teacherSetupRows(t.doc);
  const cov = at(t.doc, "coverage");
  const diag = at(t.doc, "diagnostics") as Record<string, { fired?: number; evaluated?: number }> | undefined;
  return (
    <section className="cm-card lb-pe" aria-label="Engine: setup sheets, state vector, coverage" data-pe="lab-engine">
      <div className="cm-h"><h2>Engine: setup sheets, state vector, coverage</h2><span className="cm-sub">EXPERIMENTAL · attention only · untested</span></div>
      <h3 className="pe-sub">Setup sheets</h3>
      {!rows.length ? <PeCalm what="Setup sheets" file="teachers.json" builder="web/tools/teachers/dispatcher.py" /> : (
        <table className="pe-table" data-pe="setup-sheets">
          <thead><tr><th>Setup</th><th>Teacher</th><th>Intended states</th><th>Mechanism</th><th>Fired today</th><th>Status</th></tr></thead>
          <tbody>{rows.map((r) => {
            const d = diag?.[r.setup];
            return <tr key={r.setup}><td>{teacherSetupWords(r.setup)}</td><td>{r.teacher}</td><td>{r.gate || "not stated"}</td><td title={r.mechanism}>{r.mechanism.slice(0, 90)}{r.mechanism.length > 90 ? "…" : ""}</td><td>{d?.fired ?? 0}{d?.evaluated ? ` of ${d.evaluated}` : ""}</td><td>{r.provisional ? "provisional" : "doc-only or set"} · {r.intendedToday ? "on today" : "off today"} · forward-paper n: 0</td></tr>;
          })}</tbody>
        </table>
      )}
      <h3 className="pe-sub">State vector (all fields)</h3>
      <PeStateTableView ms={ms.doc} />
      <h3 className="pe-sub">Rule coverage</h3>
      {!isCov(cov) ? <PeCalm what="Coverage" file="teachers.json" builder="web/tools/teachers/dispatcher.py" /> : (
        <ul className="pe-tests">{Object.entries(cov).map(([k, v]) => {
          const c = v as { rules_total?: number; cited_by_a_setup?: number };
          const pct = c.rules_total ? Math.round(((c.cited_by_a_setup ?? 0) / c.rules_total) * 100) : null;
          return <li key={k}><i aria-hidden="true">·</i> {k}: {pct != null ? `${pct}% of rules cited by a setup` : "no count"}</li>;
        })}</ul>
      )}
    </section>
  );
}

const isCov = (x: unknown): x is Record<string, unknown> => !!x && typeof x === "object" && !Array.isArray(x);
