import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { up20Cells, up20Dates, up20OnDates, type Up20 } from "./up20";
import { HeatCells } from "@/components/viz/HeatCells";
import { pathBands } from "@/views/setups/SinceOutcome";

const up: Up20 = [["2026-10-27", 40, 9], ["2026-10-28", null, 9], ["2026-10-29", 80, 9], ["2026-10-30", 60, 9]];

describe("groups.*.up20 helpers: real values only, nulls stay null, missing is missing", () => {
  it("returns the last n sessions oldest first, keeping null sessions", () => {
    expect(up20Cells(up, 3)).toEqual([null, 80, 60]);
    expect(up20Dates(up, 2)).toEqual(["2026-10-29", "2026-10-30"]);
  });
  it("returns null (calm) when the group has no series at all", () => {
    expect(up20Cells(undefined, 10)).toBeNull();
    expect(up20Cells([], 10)).toBeNull();
  });
  it("aligns to a fixed date list and leaves absent dates null", () => {
    expect(up20OnDates(up, ["2026-10-28", "2026-10-29", "2026-10-31"])).toEqual([null, 80, null]);
    expect(up20OnDates(undefined, ["2026-10-28"])).toBeNull();
  });
});

describe("HeatCells", () => {
  it("hatches a null session and never shades it", () => {
    const html = renderToStaticMarkup(<HeatCells cells={[null, 70]} count={9} />);
    expect(html).toContain("tex-hatch");
    expect(html.match(/var\(--up-tint\)/g)?.length ?? 0).toBe(1);
  });
  it("hatches a whole group under 5 members", () => {
    const html = renderToStaticMarkup(<HeatCells cells={[90, 90]} count={3} />);
    expect(html.match(/tex-hatch/g)?.length).toBe(2);
    expect(html).toContain("few stocks");
  });
  it("shows the calm state when the series is missing", () => {
    expect(renderToStaticMarkup(<HeatCells cells={null} />)).toContain("breadth field building");
  });
});

describe("SU4 median path band", () => {
  it("gives the median and 10 to 90 band per session from the trades that reached it", () => {
    const rows = [
      { s: "A", now: 1, stopped: false, path: [0, 1, 2] },
      { s: "B", now: -1, stopped: true, path: [0, -1] },
      { s: "C", now: 2, stopped: false, path: [0, 2, 4] },
    ];
    const b = pathBands(rows);
    expect(b.length).toBe(3);
    expect(b[0]!.n).toBe(3);
    expect(b[2]!.n).toBe(2);
    expect(b[1]!.p50).toBeCloseTo(1, 5);
  });
});
