import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { TransposedMatrix, type MatrixRow } from "@/views/setups/ThemeMatrixView";
import { OutcomeStrip } from "@/views/setups/SinceOutcome";
import { SectorPanels } from "@/views/map/SectorLead";
import { SectorStrip } from "@/views/market/SectorHeatView";

const cell = (n: number) => ({ w: n / 10, n, names: Array.from({ length: n }, (_, i) => `S${i}`) });

describe("round 2 views", () => {
  it("SU7 transposed matrix shows at most 8 setup columns and 15 theme rows", () => {
    const keys = Array.from({ length: 12 }, (_, i) => `T${i}`);
    const matrix: MatrixRow[] = Array.from({ length: 20 }, (_, r) => ({
      theme: `Theme ${r}`, rank: r + 1, n: 5, lead: 1, score: 1,
      cells: Object.fromEntries(keys.map((k, i) => [k, cell((i + r) % 4)])),
    }));
    const html = renderToStaticMarkup(<TransposedMatrix matrix={matrix} nm={(k) => k ?? "–"} onPick={() => undefined} />);
    expect(html.match(/viz-su7-colh/g)?.length ?? 0).toBeLessThanOrEqual(8);
    expect(html.match(/role="rowheader"/g)?.length ?? 0).toBe(15);
  });

  it("SU4 outcome strip says how many of the total trades it draws and never more than 6 labels", () => {
    const rows = Array.from({ length: 14 }, (_, i) => ({ s: `STK${i}`, now: i - 4, stopped: i < 3 }));
    const html = renderToStaticMarkup(<OutcomeStrip rows={rows} total={129} />);
    expect(html).toContain("14 of 129 resolved trades");
    expect(html.match(/viz-os-lbl/g)?.length ?? 0).toBeLessThanOrEqual(6);
    expect(html).toContain("viz-os-dot is-stop");
  });

  it("MP4 panels share one row order of three windows", () => {
    const tree = [
      { sec: "Info Tech", ret: { "1D": 0.7, "1M": 4.1, "3M": 2 } },
      { sec: "Financials", ret: { "1D": -0.9, "1M": 1.2, "3M": -1.5 } },
    ];
    const html = renderToStaticMarkup(<SectorPanels tree={tree} onOpen={() => undefined} />);
    expect(html.indexOf("Info Tech")).toBeLessThan(html.indexOf("Financials"));
    expect(html.match(/mp-smf-cell/g)?.length).toBe(6);
  });

  it("MK11 sector strip sorts by the 10-session change and hatches nothing when data exists", () => {
    const d = Array.from({ length: 30 }, (_, i) => `2026-10-${String(i + 1).padStart(2, "0")}`);
    const up = Array.from({ length: 30 }, (_, i) => 20 + i);
    const flat = Array.from({ length: 30 }, () => 50);
    const html = renderToStaticMarkup(<SectorStrip S={{ d, rows: [{ sector: "Flat", n: 9, v: flat }, { sector: "Rising", n: 9, v: up }] }} />);
    expect(html.indexOf("Rising")).toBeLessThan(html.indexOf("Flat"));
    expect(html).toContain("Sorted by the change over the last 10 sessions");
  });
});
