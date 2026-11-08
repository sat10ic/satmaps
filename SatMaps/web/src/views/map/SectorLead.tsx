/* MAP "Which sectors lead?" (UX overhaul brief 6): three diverging bar panels, 1D | 1M | 3M, sharing one sector order (sorted by 1M).
   The CLASSIC dot plot and the view toggle are retired (LAB > Retired MAP views). */

type Tree = { sec: string; ret: Record<string, number | null> }[];
const WINS = ["1D", "1M", "3M"] as const;

export function SectorLead({ tree, onOpen }: { tree: Tree; onOpen: (s: string) => void }) {
  return (
    <div className="mp-panel mp-lead">
      <h4>Which sectors lead?</h4>
      <SectorPanels tree={tree} onOpen={onOpen} />
    </div>
  );
}

export function SectorPanels({ tree, onOpen }: { tree: Tree; onOpen: (s: string) => void }) {
  const rows = [...tree].sort((a, b) => (b.ret["1M"] ?? -99) - (a.ret["1M"] ?? -99));
  const max = Math.max(0.5, ...rows.flatMap((r) => WINS.map((w) => Math.abs(r.ret[w] ?? 0))));
  return (
    <div className="mp-smf" data-viz-chart="" role="table" aria-label="Sector returns over 1 day, 1 month and 3 months, one shared row order">
      <div className="mp-smf-row mp-smf-head" role="row"><span role="columnheader">Sector · sorted by 1M</span>{WINS.map((w) => <span key={w} role="columnheader">{w}</span>)}</div>
      {rows.map((r, i) => (
        <div key={r.sec} className={"mp-smf-row" + (i < 3 ? " is-lead" : "")} role="row" onClick={() => onOpen(r.sec)} title={`${r.sec}: ${WINS.map((w) => `${w} ${r.ret[w] ?? "–"}%`).join(", ")}`}>
          <span role="cell" className="mp-smf-name">{r.sec}</span>
          {WINS.map((w) => {
            const v = r.ret[w] ?? null, half = v == null ? 0 : Math.min(46, (Math.abs(v) / max) * 46);
            return (
              /* U2: the bar lives in its own track; the value sits in a fixed column after it, so no bar can cover its number */
              <span key={w} role="cell" className="mp-smf-cell" data-viz-mark={`${r.sec}:${w}`} data-hc-title={`${r.sec} · ${w}`} data-hc-lines={v == null ? "no return for this window" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}% over ${w === "1D" ? "one day" : w === "1M" ? "one month" : "three months"}`}>
                <span className="mp-smf-track">
                  <i className="mp-smf-zero" />
                  {v != null && <i className={"mp-smf-bar " + (v >= 0 ? "is-up" : "is-down")} style={{ left: v >= 0 ? "50%" : `${50 - half}%`, width: `${half}%` }} />}
                </span>
                <b>{v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}`}</b>
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
}
