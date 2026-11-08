import { afterEach, describe, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { convexHull, peerLabelSet, PeerScatter, PEER_LABEL_CAP, type PeerPoint } from "./PeerScatter";
import { readViewMode, writeViewMode } from "@/components/viz";

/* 1 stock + 40 same-sub-industry peers + 160 others: a dense industry, the case the 3-second test fails on today */
const dense: PeerPoint[] = [
  { s: "SELF", rs: 72, ti: 1.2, inSub: true, above50: true },
  ...Array.from({ length: 40 }, (_, i): PeerPoint => ({ s: `SUB${i}`, rs: 30 + i, ti: 0.9 + i * 0.02, inSub: true, above50: i % 2 === 0 })),
  ...Array.from({ length: 160 }, (_, i): PeerPoint => ({ s: `OTH${i}`, rs: i % 100, ti: 0.8 + (i % 10) * 0.05, inSub: false, above50: null })),
];

afterEach(() => { vi.unstubAllGlobals(); });

describe("SC5 peers scatter: label cap and one ink dot", () => {
  it("labels the stock plus at most 6 peers", () => {
    const set = peerLabelSet(dense, "SELF");
    expect(set[0]).toBe("SELF");
    expect(set.length).toBeLessThanOrEqual(PEER_LABEL_CAP + 1);
    expect(new Set(set).size).toBe(set.length);
  });
  it("renders at most 7 peer labels and exactly one ink dot", () => {
    const html = renderToStaticMarkup(<PeerScatter points={dense} self="SELF" subName="Sub X" above={{ k: 21, n: 201 }} classic={<i>CLASSIC_VIEW</i>} />);
    const labels = html.match(/class="pc-lab/g)?.length ?? 0;
    expect(labels).toBeGreaterThan(0);
    expect(labels).toBeLessThanOrEqual(PEER_LABEL_CAP + 1);
    expect(html.match(/pc-dot is-self/g)?.length ?? 0).toBe(1);
    expect(html).toContain("<b>21 of 201</b> industry peers above their 50-day average");
  });
  it("no two peer labels overlap as boxes, including the ones flipped to the left of their mark", () => {
    const html = renderToStaticMarkup(<PeerScatter points={dense} self="SELF" subName="Sub X" above={{ k: 1, n: 2 }} classic={<i>C</i>} />);
    const boxes = [...html.matchAll(/<text x="([\d.]+)" y="([\d.]+)" text-anchor="(start|end)" class="pc-lab/g)].map((m) => {
      const x = Number(m[1]), y = Number(m[2]), w = 70;
      return { y, l: m[3] === "end" ? x - w : x, r: m[3] === "end" ? x : x + w };
    });
    expect(boxes.some((b) => b.r > 600 - 2)).toBe(false); /* the fallback chart width is 600; labels stay inside the frame */
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i]!, b = boxes[j]!;
      if (Math.abs(a.y - b.y) < 12) expect(a.r <= b.l || b.r <= a.l).toBe(true);
    }
  });
  it("says so when the 50-day average is not in the data", () => {
    const html = renderToStaticMarkup(<PeerScatter points={dense} self="SELF" subName="Sub X" above={{ k: 0, n: 0 }} classic={<i>C</i>} />);
    expect(html).toContain("50-day average not in the data yet");
  });
});

describe("SC5 classic toggle: NEW by default, CLASSIC one click away, persisted per chart", () => {
  it("defaults to NEW and does not render the classic view", () => {
    vi.stubGlobal("localStorage", undefined);
    const html = renderToStaticMarkup(<PeerScatter points={dense} self="SELF" subName="Sub X" above={{ k: 1, n: 2 }} classic={<i>CLASSIC_VIEW</i>} />);
    expect(html).toContain('data-view-active="new"');
    expect(html).toContain('data-view="classic"');
    expect(html).not.toContain("CLASSIC_VIEW");
  });
  it("renders the classic view when sm.viz.SC5 is classic", () => {
    vi.stubGlobal("localStorage", { getItem: (k: string) => (k === "sm.viz.SC5" ? "classic" : null), setItem: () => undefined });
    const html = renderToStaticMarkup(<PeerScatter points={dense} self="SELF" subName="Sub X" above={{ k: 1, n: 2 }} classic={<i>CLASSIC_VIEW</i>} />);
    expect(html).toContain('data-view-active="classic"');
    expect(html).toContain("CLASSIC_VIEW");
    expect(html).not.toContain("pc-svg");
  });
  it("reads and writes the key sm.viz.SC5, and a storage failure falls back to NEW", () => {
    const store = new Map<string, string>();
    vi.stubGlobal("localStorage", { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => { store.set(k, v); } });
    writeViewMode("SC5", "classic");
    expect(store.get("sm.viz.SC5")).toBe("classic");
    expect(readViewMode("SC5")).toBe("classic");
    vi.stubGlobal("localStorage", { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } });
    expect(readViewMode("SC5")).toBe("new");
    expect(() => writeViewMode("SC5", "classic")).not.toThrow();
  });
});

describe("SC5 hull for the same-sub-industry legend (M2)", () => {
  it("draws the hull of a square's corners and ignores interior points", () => {
    const hull = convexHull([[0, 0], [10, 0], [10, 10], [0, 10], [5, 5]]);
    expect(hull.length).toBe(4);
  });
  it("draws no hull under three non-collinear points", () => {
    expect(convexHull([[0, 0], [1, 1]])).toEqual([]);
    expect(convexHull([[0, 0], [1, 1], [2, 2]])).toEqual([]);
  });
});
