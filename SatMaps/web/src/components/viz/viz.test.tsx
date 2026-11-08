import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi, afterEach } from "vitest";
import { createHoverBus } from "./HoverBus";
import { ViewToggle, ViewSwap } from "./ViewToggle";
import { HeatStrip } from "./HeatStrip";
import { cardPlacement } from "./HoverCard";
import { coilState, fisheye, motionMs, nudgeTicks, placeLabels, readViewMode, shareBucket, signedLog, togetherRuns, vizKey, writeViewMode, LABEL_CAP } from "./vizCore";
import { buildLadder, directLabelOrder, tightestRail, DEFAULT_LADDER, type LadderIn } from "@/lib/coilLadder";

afterEach(() => { vi.unstubAllGlobals(); });

describe("label placement (rule L): cap 10, no overlap, drop beyond the nudge", () => {
  it("never places more than 10 labels, even when 30 candidates are offered", () => {
    const items = Array.from({ length: 30 }, (_, i) => ({ key: "k" + i, x: 100 + i * 80, y: 50, priority: i }));
    const out = placeLabels(items);
    expect(out.length).toBeLessThanOrEqual(LABEL_CAP);
    expect(LABEL_CAP).toBe(10);
  });
  it("placed labels never overlap (|dx| < w and |dy| < gap is forbidden)", () => {
    const items = Array.from({ length: 8 }, (_, i) => ({ key: "k" + i, x: 100 + (i % 2) * 10, y: 50 + i, priority: 8 - i }));
    const out = placeLabels(items, { gap: 12, w: 56, cap: 10 });
    for (let a = 0; a < out.length; a += 1) for (let b = a + 1; b < out.length; b += 1) {
      const A = out[a]!, B = out[b]!;
      expect(Math.abs(A.x - B.x) >= 56 || Math.abs(A.y - B.y) >= 12).toBe(true);
    }
  });
  it("a label that cannot be nudged within 24 px drops to the hover card", () => {
    const items = Array.from({ length: 6 }, (_, i) => ({ key: "k" + i, x: 100, y: 50, priority: 10 - i }));
    const out = placeLabels(items, { gap: 12, w: 56, maxNudge: 24, cap: 10 });
    expect(out.length).toBeLessThan(6);
    for (const l of out) expect(Math.abs(l.y - 50)).toBeLessThanOrEqual(24);
  });
});

describe("classic toggle: NEW by default, persisted per chart, storage failures are silent", () => {
  it("defaults to NEW when storage is absent", () => {
    expect(readViewMode("FL1")).toBe("new");
  });
  it("reads a stored classic choice from sm.viz.<ID>", () => {
    vi.stubGlobal("localStorage", { getItem: (k: string) => (k === vizKey("FL1") ? "classic" : null), setItem: () => undefined });
    expect(vizKey("FL1")).toBe("sm.viz.FL1");
    expect(readViewMode("FL1")).toBe("classic");
    expect(readViewMode("RD2")).toBe("new");
  });
  it("an unknown stored value falls back to NEW", () => {
    vi.stubGlobal("localStorage", { getItem: () => "sideways", setItem: () => undefined });
    expect(readViewMode("TD3")).toBe("new");
  });
  it("a throwing storage never throws out of read or write", () => {
    vi.stubGlobal("localStorage", { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } });
    expect(readViewMode("SU3")).toBe("new");
    expect(() => writeViewMode("SU3", "classic")).not.toThrow();
  });
  it("the toggle renders NEW and CLASSIC with NEW pressed", () => {
    const html = renderToStaticMarkup(<ViewToggle id="FL1" mode="new" onMode={() => undefined} />);
    expect(html).toContain("NEW");
    expect(html).toContain("CLASSIC");
    expect(html).toMatch(/data-view="new"[^>]*aria-pressed="true"|aria-pressed="true"[^>]*data-view="new"/);
  });
  it("the swap renders only the chosen view", () => {
    const html = renderToStaticMarkup(<ViewSwap mode="classic" reduced views={{ new: <b>NEWVIEW</b>, classic: <i>OLDVIEW</i> }} />);
    expect(html).toContain("OLDVIEW");
    expect(html).not.toContain("NEWVIEW");
  });
});

describe("reduced-motion path: every effect is an instant state change", () => {
  it("motionMs is zero under reduced motion and the budget otherwise", () => {
    expect(motionMs(160, true)).toBe(0);
    expect(motionMs(160, false)).toBe(160);
    expect(motionMs(320, true)).toBe(0);
  });
  it("ViewSwap under reduced motion renders without an entrance transition", () => {
    const html = renderToStaticMarkup(<ViewSwap mode="new" reduced views={{ new: <b>N</b>, classic: <i>C</i> }} />);
    expect(html).toContain("<b>N</b>");
    expect(html).not.toMatch(/opacity:0/);
  });
});

describe("hover bus: one group published, every reader sees it, clearing is explicit", () => {
  it("publishes members and notifies subscribers", () => {
    const bus = createHoverBus();
    let calls = 0;
    const off = bus.subscribe(() => { calls += 1; });
    bus.set({ groupId: "Textiles", members: ["AAA", "BBB"] });
    expect(bus.get().groupId).toBe("Textiles");
    expect(bus.get().members).toEqual(["AAA", "BBB"]);
    bus.set({ groupId: null, members: [] });
    expect(bus.get().groupId).toBeNull();
    expect(calls).toBe(2);
    off();
    bus.set({ groupId: "X", members: [] });
    expect(calls).toBe(2);
  });

  it("a later publisher cancels another publisher's delayed clear; a normal clear still expires", () => {
    vi.useFakeTimers();
    try {
      const bus = createHoverBus();
      bus.clearAfter(120); // VizScope schedules while the page scrolls to the linked chart.
      bus.set({ groupId: "setup:SAKATA_SHAKEOUT_RECLAIM", members: ["AAA", "BBB"] }); // focused switchboard cell publishes.
      vi.advanceTimersByTime(150);
      expect(bus.get()).toEqual({ groupId: "setup:SAKATA_SHAKEOUT_RECLAIM", members: ["AAA", "BBB"] });
      bus.clearAfter(120); // leaving focus/hover clears normally.
      vi.advanceTimersByTime(120);
      expect(bus.get()).toEqual({ groupId: null, members: [] });
    } finally {
      vi.useRealTimers();
    }
  });
});

describe("heat strip: runs, buckets and the calm state", () => {
  it("finds an up run of three or more cells at 60 or more", () => {
    expect(togetherRuns([70, 70, 70, 10, 50, 70, 70])).toEqual([{ from: 0, to: 2, dir: "up" }]);
  });
  it("finds a down run at 40 or less and ignores runs of two", () => {
    expect(togetherRuns([10, 10, 10, 10, 90, 90])).toEqual([{ from: 0, to: 3, dir: "down" }]);
  });
  it("buckets the five diverging classes at the spec edges", () => {
    expect([0, 19.9, 20, 39.9, 40, 59.9, 60, 79.9, 80, 100].map(shareBucket)).toEqual([0, 0, 1, 1, 2, 2, 3, 3, 4, 4]);
  });
  it("hatches the strip when no up20 breadth exists, and never shades it", () => {
    const html = renderToStaticMarkup(
      <HeatStrip rows={[{ key: "A", label: "Textiles", cells: null, count: 9 }, { key: "B", label: "Tiny", cells: null, count: 2 }]}
        dates={Array.from({ length: 20 }, (_, i) => `2026-10-${String(i + 1).padStart(2, "0")}`)} mode="share" sortLabel="sorted by rank" ariaLabel="test strip" />,
    );
    expect(html).toContain("missing for the last 20 sessions");
    expect(html).toContain("tex-hatch");
    expect(html).not.toMatch(/viz-hs-c(?![^>]*tex-hatch)[^>]*background/);
    expect(html).toContain("few");
  });
});

describe("geometry helpers", () => {
  it("classifies the true RMV bands at the spec edges", () => {
    expect(coilState(10)).toBe("ULTRA");
    expect(coilState(10.1)).toBe("TIGHT");
    expect(coilState(15)).toBe("TIGHT");
    expect(coilState(25)).toBe("NEAR");
    expect(coilState(25.1)).toBe("LOOSE");
  });
  it("fisheye leaves the centre and the lens edge fixed and magnifies inside", () => {
    expect(fisheye(50, 50, 3, 60)).toBe(50);
    expect(fisheye(110, 50, 3, 60)).toBe(110);
    expect(fisheye(60, 50, 3, 60)).toBeGreaterThan(60);
  });
  it("nudged ticks never move more than 3 px", () => {
    const xs = [10, 10, 11, 12, 30];
    const out = nudgeTicks(xs);
    out.forEach((x, i) => expect(Math.abs(x - xs[i]!)).toBeLessThanOrEqual(3));
  });
  it("signed log is odd and compresses the tails", () => {
    expect(signedLog(0)).toBe(0);
    expect(signedLog(-20)).toBeCloseTo(-signedLog(20), 10);
    expect(signedLog(200)).toBeLessThan(200 / 10);
  });
  it("card placement stays inside the box", () => {
    const p = cardPlacement(850, 20, 900, 300);
    expect(p.left).toBeGreaterThanOrEqual(0);
    expect(p.left + 280).toBeLessThanOrEqual(900);
    expect(p.top).toBeGreaterThanOrEqual(0);
  });
});

describe("coil ladder population (FL1)", () => {
  const row = (s: string, ind: string | null, rs: number, rmv: number, adtv = 10): LadderIn => ({ s, ind, sub: ind, rs63Pctile: rs, rmv, adtvCr: adtv, ret1D: 1 });
  const rows: LadderIn[] = [
    row("A1", "Textiles", 90, 5), row("A2", "Textiles", 88, 8), row("A3", "Textiles", 85, 12), row("A4", "Textiles", 82, 30),
    row("B1", "Metals", 91, 6), row("B2", "Metals", 95, 9), row("B3", "Metals", 90, 40),
    row("C1", "Chemicals", 60, 4), row("C2", "Chemicals", 62, 5), row("C3", "Chemicals", 61, 6),
    row("D1", "Textiles", 99, 3, 0.5),
  ];
  const ready = new Set(["A2"]);
  const l = buildLadder(rows, ready, DEFAULT_LADDER, new Map([["Textiles", 1]]), new Map([["Textiles", 75]]));
  it("keeps only strong names with enough liquidity (weak RS and thin names drop out)", () => {
    expect(l.rows.map((r) => r.key)).toEqual(["Textiles"]);
    expect(l.rows[0]!.strong).toBe(4);
  });
  it("counts tight names as TIGHT or ULTRA coiling, with the group up share from the slice", () => {
    const t = l.rows[0]!;
    expect(t.tight).toBe(3);
    expect(t.coiling).toBe(3);
    expect(t.upToday).toBe(75);
    expect(t.tightest?.s).toBe("A1");
  });
  it("names alone in a group go to On their own, tight ones only", () => {
    expect(l.own.map((m) => m.s)).toEqual(["B1", "B2"]);
  });
  it("direct labels: Ready first, then the lowest RMV, capped at 10", () => {
    const d = directLabelOrder(l, DEFAULT_LADDER.rsMin).map((x) => x.key);
    expect(d[0]).toBe("A2");
    expect(d.length).toBeLessThanOrEqual(10);
  });
  it("the right rail lists strong names only, tightest first", () => {
    const rail = tightestRail(l, 80, 12).map((m) => m.s);
    expect(rail).not.toContain("C1");
    expect(rail[0]).toBe("A1");
  });
});
