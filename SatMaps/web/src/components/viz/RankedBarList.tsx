/* Ranked bar list (3.1): 22px rows, a bar of at most 8px on a fixed track, the value at the tip, optional end text.
   The track domain is explicit (default 0-100). Bars never encode n when the question is a share. Blue only for Ready rows. */
import { motion, useReducedMotion } from "motion/react";
import { motionMs, VIZ_MS } from "./vizCore";

export interface BarRow {
  key: string; label: string; value: number | null; display: string; end?: string;
  ready?: boolean; emphasis?: boolean; hatch?: boolean; title?: string; highlight?: boolean;
  onOpen?: () => void; onHover?: (on: boolean) => void;
}

export function RankedBarList({ rows, domain = [0, 100], reversed = false, sortLabel, ariaLabel, labelW = 180, track = 160, empty }: {
  rows: BarRow[]; domain?: [number, number]; reversed?: boolean; sortLabel: string; ariaLabel: string; labelW?: number; track?: number; empty?: string;
}) {
  const reduced = useReducedMotion() ?? false;
  const [lo, hi] = domain;
  const pos = (v: number) => {
    const t = Math.max(0, Math.min(1, (v - lo) / (hi - lo || 1)));
    return reversed ? 1 - t : t;
  };
  return (
    <div className="viz-rbl" role="list" aria-label={ariaLabel} data-viz-rbl data-viz-chart="">
      <div className="viz-rbl-sort">{sortLabel}</div>
      {rows.length === 0 && <div className="viz-rbl-empty">{empty ?? "Nothing to rank."}</div>}
      {rows.map((r) => {
        const w = r.value == null ? 0 : pos(r.value) * 100;
        return (
          <motion.div key={r.key} layout={reduced ? false : "position"} role="listitem"
            transition={{ duration: motionMs(VIZ_MS.layout, reduced) / 1000, ease: [0.16, 1, 0.3, 1] }}
            className={"viz-rbl-row" + (r.highlight ? " is-hl" : "") + (r.ready ? " is-ready" : "") + (r.emphasis ? " is-emph" : "")}
            style={{ gridTemplateColumns: `${labelW}px ${track}px 1fr` }}
            data-viz-mark={r.key} data-hc-title={r.label} data-hc-lines={r.title ?? ""} tabIndex={r.onOpen ? 0 : undefined}
            onClick={r.onOpen} onMouseEnter={() => r.onHover?.(true)} onMouseLeave={() => r.onHover?.(false)}
            onKeyDown={(e) => { if (r.onOpen && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); r.onOpen(); } }}>
            <span className="viz-rbl-name">{r.ready ? "◆ " : ""}{r.label}</span>
            <span className="viz-rbl-track" aria-hidden="true">
              {r.hatch ? <i className="viz-rbl-bar tex-hatch" style={{ width: "100%" }} />
                : <i className="viz-rbl-bar" style={{ width: `${w}%` }} />}
            </span>
            <span className="viz-rbl-val">{r.display}{r.end ? <em> {r.end}</em> : null}</span>
          </motion.div>
        );
      })}
    </div>
  );
}

/* Share bar (TD3 breadth column): one fixed 0-100 track, 8px ink fill, k/n at the tip. Under 5 members the track is hatched and labelled "few".
   The bar is a share, never a count, so 3 of 6 reads longer than 18 of 53 when the share is higher. */
export function ShareBar({ k, n, w = 118, words = false }: { k: number; n: number; w?: number; words?: boolean }) {
  const pct = n > 0 ? Math.max(0, Math.min(100, (100 * k) / n)) : 0;
  const few = n < 5;
  return (
    <span className="viz-share" style={{ width: w }} data-viz-mark="share" data-hc-title="Stocks up" data-hc-lines={`${k} of ${n} stocks up${few ? "\n(few: under 5 stocks, hatched)" : ""}`}>
      <i className="viz-share-track">{few ? <u className="tex-hatch" style={{ width: "100%" }} /> : <u style={{ width: `${pct}%` }} />}</i>
      <b>{n > 0 ? (words ? `${k} of ${n} up` : `${k}/${n}`) : "–"}</b>
      {few && <em className="viz-hs-few">few</em>}
    </span>
  );
}
