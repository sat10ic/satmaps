/* A bare row of heat cells (no label, no axis): the shared 5-class share colours (3.2). null = hatched (no data), never shaded.
   Groups under 5 members are hatched whole ("few"). Used by the TODAY rows, the emerging cards and the FLOW ladder. */
import { shareBucket, SHARE_FILL } from "./vizCore";

export function HeatCells({ cells, count, cellW = 10, cellH = 14, gap = 2, label = "stocks up, by session" }: {
  cells: (number | null)[] | null; count?: number | null; cellW?: number; cellH?: number; gap?: number; label?: string;
}) {
  const few = count != null && count < 5;
  const list = cells ?? [];
  if (!cells || cells.length === 0) {
    return <span className="viz-heat-cells" aria-label={`${label}: breadth field building`} style={{ display: "inline-flex", gap }}>
      {Array.from({ length: 10 }, (_, i) => <i key={i} className="viz-hs-c tex-hatch" style={{ width: cellW, height: cellH }} />)}
    </span>;
  }
  return (
    <span className="viz-heat-cells" aria-label={`${label}, ${list.length} sessions${few ? ", few stocks" : ""}`} style={{ display: "inline-flex", gap }}>
      {list.map((v, i) => {
        const today = i === list.length - 1;
        const cls = "viz-hs-c" + (v == null || few ? " tex-hatch" : "") + (today ? " is-today" : "");
        const style = { width: cellW, height: cellH, background: v == null || few ? undefined : SHARE_FILL[shareBucket(v)] };
        const back = list.length - 1 - i;
        const when = today ? "today" : `${back} ${back === 1 ? "session" : "sessions"} ago`;
        return <i key={i} className={cls} style={style} data-viz-mark={`cell:${i}`} data-hc-title={label} data-hc-lines={`${when}\n${v == null ? "no breadth recorded this session" : `${v}% of stocks up`}`} />;
      })}
    </span>
  );
}
