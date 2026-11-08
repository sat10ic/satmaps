import { describe, expect, it } from "vitest";
import { floatPlacement } from "./VizScope";
import { gatesAllPass, shownStatus } from "@/lib/armed";

describe("floating card placement (M4): beside the mark, never off the viewport", () => {
  const mark = { left: 500, right: 520, top: 300, bottom: 316 };
  it("sits to the right of the mark when there is room", () => {
    const p = floatPlacement(mark, 1600, 1000);
    expect(p.left).toBe(520 + 12);
  });
  it("flips to the left of the mark near the right edge", () => {
    const p = floatPlacement({ left: 1500, right: 1520, top: 300, bottom: 316 }, 1600, 1000);
    expect(p.left).toBe(1500 - 12 - 280);
  });
  it("clamps vertically inside the viewport", () => {
    expect(floatPlacement({ left: 10, right: 20, top: 2, bottom: 4 }, 1600, 1000).top).toBe(8);
    expect(floatPlacement({ left: 10, right: 20, top: 995, bottom: 999 }, 1600, 1000).top).toBeLessThanOrEqual(1000 - 120);
  });
});

describe("U11: ARMED and shares need every hard gate to pass", () => {
  const gates = (statuses: string[]) => ({ gates: statuses.map((status, i) => ({ id: "g" + i, label: "g" + i, soft: false, status })) });
  it("a READY with one failed hard gate is shown as NEAR, not ARMED", () => {
    expect(shownStatus("READY", gates(["PASS", "PASS", "PASS", "FAIL"]))).toBe("NEAR");
    expect(gatesAllPass(gates(["PASS", "PASS", "PASS", "FAIL"]))).toBe(false);
  });
  it("a READY with all four hard gates passing stays READY", () => {
    expect(shownStatus("READY", gates(["PASS", "PASS", "PASS", "PASS"]))).toBe("READY");
  });
  it("missing gate data never counts as a pass", () => {
    expect(shownStatus("READY", null)).toBe("NEAR");
    expect(shownStatus("WATCH", null)).toBe("WATCH");
  });
});

import { renderToStaticMarkup } from "react-dom/server";
import { placeCard, candidatesFor } from "./VizScope";
import { VerdictStamp } from "@/views/today/edge/EdgeDrawer";

describe("card docking (R3): never over chrome, label column or controls", () => {
  const chart = { left: 100, right: 900, top: 200, bottom: 600 };
  const mark = { left: 500, right: 515, top: 300, bottom: 316 };
  const band = { left: 100, right: 900, top: 296, bottom: 320 };
  it("docks beside the chart when the chart's side is clear", () => {
    const p = placeCard(mark, 1600, 1000, 70, [], band, chart);
    expect(p.left).toBe(chart.right + 12);
  });
  it("skips a side whose area holds a label column and picks a clear candidate", () => {
    const labelCol = { left: 912, right: 1200, top: 150, bottom: 700 };
    const p = placeCard(mark, 1600, 1000, 70, [labelCol], band, chart);
    const box = { left: p.left, right: p.left + 280, top: p.top, bottom: p.top + 70 };
    const hit = [labelCol].some((r) => r.left < box.right && box.left < r.right && r.top < box.bottom && box.top < r.bottom);
    expect(hit).toBe(false);
  });
  it("offers only candidates that fit the viewport", () => {
    for (const c of candidatesFor(mark, 1600, 1000, 70, band, chart)) {
      expect(c.left).toBeGreaterThanOrEqual(0);
      expect(c.left + 280).toBeLessThanOrEqual(1600);
    }
  });
});

describe("U11 (R3): VerdictStamp shows ARMED only when every hard gate passes", () => {
  it("READY with gates passing is ARMED", () => {
    expect(renderToStaticMarkup(<VerdictStamp v="READY" gatesPass />)).toContain("ARMED");
  });
  it("READY with a failed gate is NEAR, never ARMED", () => {
    const html = renderToStaticMarkup(<VerdictStamp v="READY" gatesPass={false} />);
    expect(html).toContain("NEAR");
    expect(html).not.toContain("ARMED");
  });
  it("READY with no gate information is CHECK GATES, never ARMED", () => {
    const html = renderToStaticMarkup(<VerdictStamp v="READY" />);
    expect(html).toContain("CHECK GATES");
    expect(html).not.toContain("ARMED");
  });
});
