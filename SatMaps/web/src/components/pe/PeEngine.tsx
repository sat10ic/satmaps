/* PE_UI small reusable pieces (plan PE_UI, 2026-11-01). Presentational: each takes the parsed JSON (or its reader output) as a prop,
   so a missing file renders a calm "not built yet" line, never a made-up value. Teacher pieces always say EXPERIMENTAL / attention only.
   Ink and greys only (existing tokens); Electric Blue is reserved for ACT and is not used here. */
import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import { loadJson } from "@/lib/fileMeta";
import {
  stateVector, stateTable, marketLine, teacherChipsFor, sizeNoteFor,
  type StateCell, type StateTableRow, type TeacherChip, type StageInfo, type IpoClassInfo, type SizeNote, type KalmanHint, type MarketLine,
} from "@/lib/polyEngine";
import "./pe.css";

/** Loads one data file once per page (shared cache in loadJson). ready is false until the fetch settles. */
export function usePeDoc<T = unknown>(file: string): { doc: T | null; ready: boolean } {
  const [doc, setDoc] = useState<T | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let alive = true;
    void loadJson<T>(file).then((d) => { if (alive) { setDoc(d); setReady(true); } });
    return () => { alive = false; };
  }, [file]);
  return { doc, ready };
}

/** Calm line for a missing file: says what is missing and how it is built. */
export function PeCalm({ what, file, builder }: { what: string; file: string; builder: string }) {
  return <span className="pe-calm" role="status" data-pe="calm">{what} not built yet: {file} is missing. Builder: {builder}.</span>;
}

/* ---------------------------------------------------------------- TONIGHT top line */

export function PeMarketLineView({ ms, t }: { ms: unknown | null; t: unknown | null }) {
  if (ms === null || ms === undefined) return <PeCalm what="Market state" file="market_state.json" builder="web/tools/market_state.py" />;
  const line: MarketLine | null = marketLine(ms, t);
  if (!line) return <PeCalm what="Market state" file="market_state.json" builder="web/tools/market_state.py" />;
  return (
    <div className="pe-mline" data-pe="market-line" title={`Router ${line.state}. Phase ${line.phase || "not read"}. Setup switches come from teachers.json; teacher setups are EXPERIMENTAL and attention only.`}>
      {line.text}
    </div>
  );
}

/* ---------------------------------------------------------------- MARKET state strip */

export function PeStateStripView({ ms }: { ms: unknown | null }) {
  if (ms === null || ms === undefined) return <PeCalm what="State vector" file="market_state.json" builder="web/tools/market_state.py" />;
  const cells: StateCell[] = stateVector(ms);
  if (!cells.length) return <PeCalm what="State vector" file="market_state.json" builder="web/tools/market_state.py" />;
  return (
    <div className="pe-strip" role="list" aria-label="Market state vector" data-pe="state-strip">
      {cells.filter((c) => c.k !== "router" && c.k !== "phase").map((c) => (
        /* every box gets a bar: the value's place on its own scale (percentile of the year, or a fixed scale named in the hover); an empty track = not read */
        <div key={c.k} role="listitem" className={"pe-cell has-bar" + (c.pct == null ? " is-unread" : "")} title={c.tip} data-pe-cell={c.k}>
          <span className="pe-cell-k">{c.label}</span>
          <b className="pe-cell-v">{c.value}</b>
          <span className={"pe-bar" + (c.mark != null ? " has-mark" : "")} aria-hidden="true" style={c.mark != null ? ({ "--pe-mark": `${c.mark}%` } as CSSProperties) : undefined}>
            <i style={{ width: `${c.pct == null ? 0 : Math.max(0, Math.min(100, c.pct))}%` }} />
          </span>
        </div>
      ))}
    </div>
  );
}

/* ---------------------------------------------------------------- LAB full vector table */

export function PeStateTableView({ ms }: { ms: unknown | null }) {
  if (ms === null || ms === undefined) return <PeCalm what="State vector table" file="market_state.json" builder="web/tools/market_state.py" />;
  const rows: StateTableRow[] = stateTable(ms);
  if (!rows.length) return <PeCalm what="State vector table" file="market_state.json" builder="web/tools/market_state.py" />;
  return (
    <table className="pe-table" data-pe="state-table">
      <thead><tr><th>Reading</th><th>Value</th></tr></thead>
      <tbody>{rows.map((r) => <tr key={r.k} title={r.label}><td>{r.label}</td><td><b>{r.value}</b></td></tr>)}</tbody>
    </table>
  );
}

/* ---------------------------------------------------------------- row chips (SETUPS / drawer) */

export function TeacherChipView({ chip }: { chip: TeacherChip }) {
  return (
    <span className={"pe-chip is-experimental" + (chip.provisional ? " is-provisional" : "")} data-pe="teacher-chip" title={`${chip.label}. Setup id: ${chip.key}. ${chip.mechanism}. ${chip.provisional ? "PROVISIONAL parameters. " : ""}EXPERIMENTAL: attention only, not sized.`}>
      {chip.label}{chip.provisional ? " · provisional" : ""}
    </span>
  );
}

/** Up to two teacher chips for one stock. Renders nothing when there is no fire or no teachers.json. */
export function TeacherChipsFor({ t, sym, max = 2 }: { t: unknown | null; sym: string; max?: number }) {
  const chips = teacherChipsFor(t, sym, max);
  if (!chips.length) return null;
  return <>{chips.map((c) => <TeacherChipView key={c.key} chip={c} />)}</>;
}

export function StageChipView({ info }: { info: StageInfo | null }) {
  if (!info) return null;
  return <span className={"pe-chip" + (info.veto ? " is-veto" : "")} data-pe="stage-chip" title={info.tip}>{info.headline}</span>;
}

export function IpoClassChipView({ info }: { info: IpoClassInfo | null }) {
  if (!info) return null;
  return <span className="pe-chip" data-pe="ipo-class" title={info.rule}>{info.label}</span>;
}

/** Sizing cell: "₹3,000 risk · bound by: liquidity cap (ADV)". The rule list is in the hover. */
export function SizeCellView({ size }: { size: unknown | null }) {
  const n: SizeNote | null = sizeNoteFor(size);
  if (!n) return null;
  const rules = n.hasRules ? n.rules.join("; ") : "rule list not in this setups.json: rebuild with web/tools/build_setups.py to see every rule";
  return <span className="pe-size" data-pe="size-cell" title={rules}>{n.text}</span>;
}

/** Drawer hint: velocity and residual from kalman.json. Null when the symbol is absent. */
export function KalmanHintView({ h }: { h: KalmanHint | null }) {
  if (!h) return null;
  return <span className="pe-kalman" data-pe="kalman" title="Kalman filter read: UNTESTED, PROVISIONAL constants. A description, not a signal.">{h.text}</span>;
}

/** Shared frame for a labelled block in a drawer or screen. */
export function PeBlock({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <div className="pe-block" data-pe="block">
      <div className="pe-block-h"><b>{title}</b>{note ? <span className="pe-note">{note}</span> : null}</div>
      {children}
    </div>
  );
}
