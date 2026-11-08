import { describe, expect, it } from "vitest";
import { LABEL_CAP, comp, dlabel, dlong, dockCard, fx, motionClass, placeLabels, sgn } from "./conceptLayout";

describe("label placement: cap and no overlap", () => {
  it("never returns more labels than the cap, even for 40 crowded marks", () => {
    const items = Array.from({ length: 40 }, (_, i) => ({ id: `N${i}`, x: 100 + (i % 8) * 4, y: 100 + Math.floor(i / 8) * 4, r: 3, w: 50, h: 13 }));
    const out = placeLabels(items, 800, 600, 2);
    expect(out.length).toBeLessThanOrEqual(LABEL_CAP);
    expect(out.length).toBeGreaterThan(0);
  });

  it("honours an explicit smaller cap", () => {
    const items = Array.from({ length: 10 }, (_, i) => ({ id: `S${i}`, x: 50 + i * 60, y: 200, r: 4, w: 40, h: 13 }));
    expect(placeLabels(items, 900, 400, 2, 3).length).toBe(3);
  });

  it("placed labels do not overlap each other", () => {
    const items = Array.from({ length: 12 }, (_, i) => ({ id: `O${i}`, x: 200 + (i % 4) * 10, y: 150 + Math.floor(i / 4) * 10, r: 2, w: 60, h: 13 }));
    const out = placeLabels(items, 900, 600, 2);
    for (let a = 0; a < out.length; a++) {
      for (let b = a + 1; b < out.length; b++) {
        const A = out[a]!, B = out[b]!;
        const wa = 60, wb = 60;
        const overlap = !(A.x + wa < B.x || B.x + wb < A.x || A.y + 13 < B.y || B.y + 13 < A.y);
        expect(overlap).toBe(false);
      }
    }
  });
});

describe("card docking", () => {
  it("docks to the right of an anchor when there is room", () => {
    const p = dockCard(100, 200, 262, 180, 1000, 600, 16);
    expect(p.left).toBe(116);
  });

  it("flips to the left near the right edge and stays inside the box", () => {
    const p = dockCard(950, 200, 262, 180, 1000, 600, 16);
    expect(p.left).toBe(950 - 16 - 262);
    expect(p.top).toBeGreaterThanOrEqual(6);
    expect(p.top + 180).toBeLessThanOrEqual(594);
  });
});

describe("words and numbers", () => {
  it("prints missing for absent values rather than NaN or undefined", () => {
    expect(fx(null)).toBe("missing");
    expect(fx(Number.NaN)).toBe("missing");
    expect(sgn(undefined)).toBe("missing");
    expect(fx(1.25, 1)).toBe("1.3");
    expect(sgn(2.04, 1)).toBe("+2.0");
  });

  it("compounds daily percent returns and returns null when a day is missing", () => {
    expect(comp([10, 10])).toBeCloseTo(21, 6);
    expect(comp([10, null])).toBeNull();
  });

  it("dates read as day-month and weekday words", () => {
    expect(dlabel("2026-10-30")).toBe("30 Oct");
    expect(dlong("2026-10-30")).toBe("Fri 30 Oct 2026");
    expect(dlabel(null)).toBe("missing");
  });

  it("motion is off for a reduced-motion reader", () => {
    expect(motionClass(true)).toBe("");
    expect(motionClass(false)).toBe("cv-motion");
  });
});
