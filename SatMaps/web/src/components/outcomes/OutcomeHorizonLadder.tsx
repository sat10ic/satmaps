import { useMemo, useState } from "react";
import "./outcome-ladder.css";

export type HorizonValue = {
  n: number;
  median_return_pct: number | null;
  win_pct: number | null;
  median_mfe_pct: number | null;
  plus_2adr_before_low_close_pct: number | null;
  target_n: number;
  target_stopped_n: number;
  target_unknown_adr_n: number;
  scale_break_excluded_n: number;
  not_mature_n: number;
};
export type LadderMode = { n_filled: number; unfilled_n: number; missing_fill_n: number; execution_evidence_missing_n?: number; trigger_basis?: string | null; horizons: Record<string, HorizonValue> };
export type OutcomeLadderCell = {
  cohort: string; router_state: string; row: string; shape: string; n_candidates: number; fills: Record<string, LadderMode>;
};
export type OutcomeLadderData = {
  horizons: string[]; drift_horizon?: string; cohorts: Record<string, string>; cohort_label?: string; coverage_subject?: string; rows: string[]; row_label: string; row_labels?: Record<string, string>; plot_row_labels?: Record<string, string>; shapes: string[]; shape_label?: string; shape_labels?: Record<string, string>; router_states: string[];
  fill_definitions: Record<string, string>; fill_labels?: Record<string, string>; entry_notes?: Record<string, string>; anchor_note?: string; first_horizon_note?: string;
  evidence_status: string; use_note: string; caveat: string; coverage_summary?: string; coverage_note?: string; cells: OutcomeLadderCell[];
};

const fmt = (n: number | null | undefined, suffix = "%") => n == null || !Number.isFinite(n) ? "—" : `${n > 0 ? "+" : ""}${n.toFixed(1)}${suffix}`;
const fmtRate = (n: number | null | undefined) => n == null || !Number.isFinite(n) ? "—" : `${n.toFixed(1)}%`;
const fmtMetric = (n: number | null | undefined, metric: string) => metric === "win_pct" || metric === "plus_2adr_before_low_close_pct" ? fmtRate(n) : fmt(n);
const modeName: Record<string, string> = { day2_open: "Next session open", day2_high_touch: "Next session high touch" };
const shapeName: Record<string, string> = { gap: "Gap", no_gap: "No gap", unknown_shape: "Unknown shape" };
const stateName: Record<string, string> = { EXPANDING: "Expanding", CHOPPY: "Choppy", UNKNOWN_HISTORY: "Unknown history", UNKNOWN_STATE: "Unknown state" };

export function OutcomeHorizonLadder({ ladder, title = "What happens after this setup?", currentRouterState = null }: { ladder: OutcomeLadderData; title?: string; currentRouterState?: string | null }) {
  const [cohort, setCohort] = useState(() => Object.keys(ladder.cohorts)[0] ?? "");
  const [fill, setFill] = useState(() => Object.keys(ladder.fill_definitions)[0] ?? "");
  const [routerOverride, setRouterOverride] = useState<string | null>(null);
  const router = routerOverride ?? (currentRouterState && ladder.router_states.includes(currentRouterState) ? currentRouterState : "UNKNOWN_STATE");
  const [shape, setShape] = useState(() => ladder.shapes[0] ?? "");
  const [metric, setMetric] = useState<"median_return_pct" | "win_pct" | "median_mfe_pct" | "plus_2adr_before_low_close_pct">("median_return_pct");
  const horizons = ladder.horizons;
  const driftHorizon = ladder.drift_horizon && horizons.includes(ladder.drift_horizon) ? ladder.drift_horizon : null;
  const timeHorizons = horizons.filter((h) => h !== driftHorizon);
  const hasWideRowLabels = ladder.rows.some((row) => (ladder.row_labels?.[row] ?? row).length > 10);
  const plotWidth = hasWideRowLabels ? 520 : 390;
  const plotLeft = hasWideRowLabels ? 160 : 28;
  const plotStart = plotLeft + 24;
  const plotEnd = driftHorizon ? plotWidth - 98 : plotWidth - 38;
  const xPositions = timeHorizons.map((_, i) => timeHorizons.length <= 1 ? (plotStart + plotEnd) / 2 : plotStart + (i * ((plotEnd - plotStart) / (timeHorizons.length - 1))));
  if (driftHorizon) xPositions.push(plotWidth - 38);
  const selected = useMemo(() => ladder.cells.filter((c) => c.cohort === cohort && c.router_state === router && c.shape === shape), [ladder.cells, cohort, router, shape]);
  const byBucket = ladder.rows.map((row) => selected.find((c) => c.row === row) ?? null);
  const vals = byBucket.flatMap((c) => c ? ladder.horizons.map((day) => c.fills[fill]?.horizons[day]?.[metric] ?? null).filter((n): n is number => n != null) : []);
  const candidateN = byBucket.reduce((n, c) => n + (c?.n_candidates ?? 0), 0);
  const filledN = byBucket.reduce((n, c) => n + (c?.fills[fill]?.n_filled ?? 0), 0);
  const matureHorizonN = byBucket.reduce((n, c) => n + ladder.horizons.reduce((a, day) => a + (c?.fills[fill]?.horizons[day]?.n ?? 0), 0), 0);
  const executionUnknownN = byBucket.reduce((n, c) => n + (c?.fills[fill]?.execution_evidence_missing_n ?? 0), 0);
  const chartTop = 70;
  const rowPitch = 40;
  const chartHeight = chartTop + ladder.rows.length * rowPitch + 20;
  const limit = Math.max(1, ...vals.map(Math.abs));
  const known = ladder.cells.filter((c) => c.cohort === cohort && !c.router_state.startsWith("UNKNOWN")).reduce((n, c) => n + c.n_candidates, 0);
  const unknown = ladder.cells.filter((c) => c.cohort === cohort && c.router_state.startsWith("UNKNOWN")).reduce((n, c) => n + c.n_candidates, 0);
  const shownMetric = metric === "median_return_pct" ? "Median return" : metric === "win_pct" ? "Win rate" : metric === "median_mfe_pct" ? "Median best move" : "+2 ADR before close below low";
  const noDataText = candidateN === 0 ? "No candidates match this cohort, router state, row, and shape." : filledN === 0 ? `No entries filled from ${candidateN} matching candidates.` : matureHorizonN === 0 ? `${candidateN} candidates include ${filledN} filled entries, but none has a mature horizon observation yet.` : `No ${shownMetric.toLowerCase()} values are available in the selected cells.`;
  const cellValue = (c: OutcomeLadderCell | null, day: string) => c?.fills[fill]?.horizons[day];
  return <section className="ohl-root" aria-labelledby="ohl-title">
    <header className="ohl-head mk-ph"><div><h3 id="ohl-title">{title}</h3><span className="ohl-badge">NOT YET PROVEN</span></div><p className="mk-pr">Descriptive outcomes only. No setup or entry recommendation.</p></header>
    <div className="ohl-controls mp-toolbar" aria-label="Outcome study filters">
      <label>{ladder.cohort_label ?? "Cohort"}<select className="sm-select ohl-cohort-select" value={cohort} onChange={(e) => setCohort(e.target.value)}>
        {Object.entries(ladder.cohorts).map(([k, label]) => <option key={k} value={k}>{label}</option>)}
      </select></label>
      <label>Entry<select className="sm-select" value={fill} onChange={(e) => setFill(e.target.value)}>{Object.entries(ladder.fill_definitions).map(([k]) => <option key={k} value={k}>{ladder.fill_labels?.[k] ?? modeName[k] ?? k}</option>)}</select></label>
      <label>Router state<select className="sm-select" value={router} onChange={(e) => setRouterOverride(e.target.value)}>{ladder.router_states.map((s) => <option key={s} value={s}>{stateName[s] ?? s}</option>)}</select></label>
      <label>{ladder.shape_label ?? "Shape"}<select className="sm-select" value={shape} onChange={(e) => setShape(e.target.value)}>{ladder.shapes.map((s) => <option key={s} value={s}>{ladder.shape_labels?.[s] ?? shapeName[s] ?? s}</option>)}</select></label>
      <label>Show<select className="sm-select" value={metric} onChange={(e) => setMetric(e.target.value as typeof metric)}><option value="median_return_pct">Median return</option><option value="win_pct">Win rate</option><option value="median_mfe_pct">Median best move</option><option value="plus_2adr_before_low_close_pct">+2 ADR before low close</option></select></label>
    </div>
    <p className="ohl-coverage"><b>Coverage:</b> {known} router-known / {unknown} history-unknown {ladder.coverage_subject ?? "observations"}; unknowns stay separate. {executionUnknownN > 0 && `${executionUnknownN} selected lack execution-bar evidence. `}{ladder.coverage_summary}</p>
    <p className="ohl-entry">{ladder.entry_notes?.[fill] ?? ladder.fill_definitions[fill]} {ladder.anchor_note} {ladder.first_horizon_note}</p>
    <p className="ohl-scale">Shared scale: {fmt(limit)} to {fmt(-limit)} with zero shown in each row. Values never connect across missing horizons.</p>
    <p className="ohl-scroll-cue">Scroll chart/table horizontally for all horizons →</p>
    <div className={"ohl-chart" + (!vals.length ? " is-empty" : "") + (hasWideRowLabels ? " is-wide-plot" : "")}>
      {!vals.length ? <div className="ohl-empty" role="status"><b>No plotted outcomes for this view.</b><span>{noDataText} {executionUnknownN ? `${executionUnknownN} candidates also lack required execution evidence.` : ""} The empty chart does not mean a zero return.</span>{ladder.router_states.includes("UNKNOWN_HISTORY") && router !== "UNKNOWN_HISTORY" && <button className="sm-select" type="button" onClick={() => setRouterOverride("UNKNOWN_HISTORY")}>View unknown-history outcomes separately</button>}</div> : <div className="ohl-plot-wrap" style={{ width: plotWidth }}><svg width={plotWidth} viewBox={`0 0 ${plotWidth} ${chartHeight}`} role="img" aria-label={`${shownMetric} by ${ladder.row_label} and horizon. Shared vertical scale includes zero; missing observations are not connected.`}>
        {byBucket.map((c, row) => {
          const top = chartTop + row * rowPitch;
          const rowY = (v: number) => top + 20 - (v / limit) * 14;
          return <g key={ladder.rows[row]}>
            <line x1={plotLeft} x2={plotWidth - 10} y1={top + 20} y2={top + 20} className="ohl-zero" />
            <line x1={plotLeft} x2={plotWidth - 10} y1={top + 39} y2={top + 39} className="ohl-guide" />
            {c && <>
              {timeHorizons.slice(1).map((day, j) => {
                const prev = cellValue(c, timeHorizons[j]!); const next = cellValue(c, day);
                const a = prev?.[metric], b = next?.[metric];
                return a != null && b != null ? <line key={day} x1={xPositions[j]} y1={rowY(a)} x2={xPositions[j + 1]} y2={rowY(b)} className="ohl-link" /> : null;
              })}
              {timeHorizons.map((day, j) => {
                const v = cellValue(c, day); const n = v?.[metric];
                return !v || n == null ? null : <circle key={day} cx={xPositions[j]} cy={rowY(n)} r="4" className={v.n < 30 ? "ohl-point is-small" : "ohl-point"}><title>{`${ladder.rows[row]} · ${day}: ${fmtMetric(n, metric)}; n=${v.n}`}</title></circle>;
              })}
              {driftHorizon && (() => { const v = cellValue(c, driftHorizon); const n = v?.[metric]; return !v || n == null ? null : <circle cx={xPositions[xPositions.length - 1]} cy={rowY(n)} r="4" className={v.n < 30 ? "ohl-point is-small" : "ohl-point"}><title>{`${ladder.rows[row]} · ${driftHorizon} drift: ${fmtMetric(n, metric)}; n=${v.n}`}</title></circle>; })()}
            </>}
          </g>;
        })}
        {ladder.horizons.map((day, i) => <text key={day} x={xPositions[i]} y={chartHeight - 2} textAnchor="middle" className="ohl-axis">{day === driftHorizon ? `${day} drift` : day}</text>)}
        {ladder.rows.map((row, i) => <text key={row} x="2" y={chartTop + i * rowPitch + 24} className="ohl-axis">{ladder.plot_row_labels?.[row] ?? ladder.row_labels?.[row] ?? row}</text>)}
      </svg></div>}
      <div className="ohl-table-wrap"><table className="ohl-table"><caption>{shownMetric} and available sample count by {ladder.row_label} and horizon</caption><thead><tr><th scope="col">{ladder.row_label}</th>{ladder.horizons.map((day) => <th key={day} scope="col">{day === driftHorizon ? `${day} drift` : day}</th>)}</tr></thead>
        <tbody>{byBucket.map((c, i) => <tr key={ladder.rows[i]}><th scope="row">{ladder.row_labels?.[ladder.rows[i]!] ?? ladder.rows[i]}</th>{ladder.horizons.map((day) => { const v = cellValue(c, day); const n = v?.[metric]; return <td key={day} className={v && v.n < 30 ? "is-small" : ""} title={v ? `n=${v.n}; median return ${fmt(v.median_return_pct)}; win ${fmtRate(v.win_pct)}; median best move ${fmt(v.median_mfe_pct)}; +2 ADR before low close ${fmtRate(v.plus_2adr_before_low_close_pct)}; target n=${v.target_n}` : "No filled observations"}>{v ? <>{fmtMetric(n, metric)}<small>n={v.n}</small></> : <>—<small>n=0</small></>}</td>; })}</tr>)}</tbody></table></div>
    </div>
    <details className="ohl-details"><summary>How to read this study</summary><p>{ladder.use_note} {ladder.caveat}</p><p>{ladder.fill_definitions[fill]}</p><p>{ladder.coverage_note}</p><p>Grey outlined marks have fewer than 30 observations; each cell shows its own available n. Empty cells show n=0. The chart uses one shared scale across rows and always includes zero.</p></details>
  </section>;
}
