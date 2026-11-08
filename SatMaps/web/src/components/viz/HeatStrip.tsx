/* Group heat strip (3.2): the ONE co-movement pattern. Rows = groups, columns = sessions (oldest left, today framed in 1px ink).
   Cells carry no digits; a legend of five swatches with words says what the colour means. Ink underline = a together run.
   A null cell is hatched (no data), never shaded: a missing series never looks like a quiet one. */
import { useState, type ReactNode } from "react";
import { CalmState } from "@/components/foundation/CalmState";
import { inkMix, rankShade, SHARE_FILL, SHARE_WORD, shareBucket, togetherRuns } from "./vizCore";

export interface HeatRow { key: string; label: string; cells: (number | null)[] | null; count?: number | null; end?: ReactNode; title?: string; selected?: boolean; highlight?: boolean; onOpen?: () => void; onHover?: (on: boolean) => void;
  /** dimmed by a hover elsewhere on the screen (CSS .is-dim); group overrides the VizScope group key (null = not in any group) */
  dim?: boolean; group?: string | null }
export type HeatMode = "share" | "rank" | "sequential";

export function HeatStrip({ rows, dates, mode, sortLabel, ariaLabel, cellW = 14, cellH = 16, gap = 2, labelW = 170, rankN = 0, calmText, cellTitle, extra, cellMark, showAxis = true, showLegend = true }: {
  rows: HeatRow[]; dates: string[]; mode: HeatMode; sortLabel: string; ariaLabel: string; cellW?: number; cellH?: number; gap?: number; labelW?: number;
  rankN?: number; calmText?: string; cellTitle?: (r: HeatRow, i: number, v: number | null) => string; extra?: ReactNode;
  /* an overlay drawn over the cells of one row (e.g. the unusual-score dots on RADAR) */
  cellMark?: (r: HeatRow, i: number) => ReactNode; showAxis?: boolean; showLegend?: boolean;
}) {
  const cols = Math.max(0, ...rows.map((r) => r.cells?.length ?? dates.length));
  const pitch = cellW + gap;
  const allMissing = rows.length > 0 && rows.every((r) => r.cells == null);
  const [hot, setHot] = useState<string | null>(null);
  const cell = (r: HeatRow, v: number | null, i: number) => {
    const today = i === cols - 1;
    const base = { width: cellW, height: cellH, marginRight: gap };
    let cls = "viz-hs-c", style: Record<string, string | number> = { ...base };
    if (v == null) cls += " tex-hatch";
    else if (mode === "share") style = { ...style, background: SHARE_FILL[shareBucket(v)] };
    else if (mode === "sequential") style = { ...style, background: inkMix(v / 100) };
    else { const sh = rankShade(v, rankN); style = { ...style, background: sh.top ? "var(--text)" : sh.fill }; }
    if (today) cls += " is-today";
    const day = dates[dates.length - cols + i] ?? "";
    const extra = cellTitle ? cellTitle(r, i, v) : "";
    const lines = [day, v == null ? "no breadth recorded this session" : `${v}% of members up`, extra].filter((l) => l).join("\n");
    return <i key={i} className={cls} style={style} data-viz-mark={`${r.key}:${i}`} data-v={v ?? ""} data-hc-title={r.label} data-hc-lines={lines} />;
  };
  return (
    <div className="viz-hs" role="table" aria-label={ariaLabel} data-viz-hs={mode} data-viz-chart="">
      <div className="viz-hs-sort">{sortLabel}</div>
      {allMissing && <CalmState code="E6" feed="Stocks-up breadth (up20)" range="the last 20 sessions" what="the heat strip" />}
      {calmText && allMissing && <div className="viz-hs-calm">{calmText}</div>}
      {rows.map((r) => {
        const few = r.count != null && r.count < 5;
        const runs = mode === "share" && r.cells ? togetherRuns(r.cells) : [];
        const on = hot === r.key || !!r.highlight || !!r.selected;
        return (
          <div key={r.key} role="row" className={"viz-hs-row" + (on ? " is-on" : "") + (few ? " is-few" : "") + (r.selected ? " is-sel" : "") + (r.dim ? " is-dim" : "")}
            title={r.title} onClick={r.onOpen} onMouseEnter={() => { setHot(r.key); r.onHover?.(true); }} onMouseLeave={() => { setHot(null); r.onHover?.(false); }}
            data-viz-row={r.key} data-viz-g={r.group === undefined ? r.key : (r.group ?? undefined)}>
            <span role="cell" className="viz-hs-name" style={{ width: labelW }}>{r.label}{few && <em className="viz-hs-few">few</em>}</span>
            <span role="cell" className="viz-hs-cells" style={{ width: cols * pitch, height: cellH + 4 }}>
              {(r.cells ?? Array.from({ length: cols }, () => null)).map((v, i) => cell(r, v, i))}
              {cellMark && Array.from({ length: cols }, (_, i) => <span key={"m" + i} className="viz-hs-mark" style={{ left: i * pitch }}>{cellMark(r, i)}</span>)}
              {runs.map((u, k) => <b key={k} className={"viz-hs-run" + (u.dir === "down" ? " is-down" : "")} style={{ left: u.from * pitch, width: (u.to - u.from + 1) * pitch - gap }} />)}
            </span>
            {r.end != null && <span role="cell" className="viz-hs-end">{r.end}</span>}
          </div>
        );
      })}
      {showAxis && <div className="viz-hs-axis" style={{ marginLeft: labelW, width: cols * pitch }}>
        {[...new Set([0, Math.floor((cols - 1) / 2), cols - 1])].map((i) => {
          const d = dates[dates.length - cols + i];
          return d ? <span key={i} style={{ left: i * pitch }}>{d.slice(5)}</span> : null;
        })}
      </div>}
      {showLegend && mode !== "rank" && (
        <div className="viz-hs-legend" aria-label="Colour key">
          {(mode === "share" ? SHARE_WORD : ["below", "", "", "", "above"]).map((w, i) => (
            <span key={i}><i style={{ background: mode === "share" ? SHARE_FILL[i] : inkMix(i / 4) }} />{w}</span>
          ))}
        </div>
      )}
      {showLegend && mode === "rank" && <div className="viz-hs-legend" aria-label="Colour key"><span><i style={{ background: "var(--text)" }} />top 10%</span><span><i style={{ background: inkMix(0.7) }} />upper</span><span><i style={{ background: inkMix(0.2) }} />lower</span></div>}
      {extra}
    </div>
  );
}
