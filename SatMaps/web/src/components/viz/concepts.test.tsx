import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi, afterEach } from "vitest";
// the app has no @types/node; this test only reads its own stylesheet
// @ts-expect-error node builtin without types
import { readFileSync } from "node:fs";
import { ViewPick, PickedView, useViewPick } from "./ViewPick";
import { LABEL_CAP, motionClass, placeLabels } from "@/lib/conceptLayout";
import { buildConstellation, type TodayIn } from "@/lib/conceptConstellation";
import { buildCoil } from "@/lib/conceptCoil";
import { buildBreadth } from "@/lib/conceptBreadth";
import { buildWheel } from "@/lib/conceptPresence";
import type { Presence } from "@/lib/presence";
import { GroupConstellation } from "@/views/radar/GroupConstellation";
import { CoilMap } from "@/views/flow/CoilMap";
import { BreadthRiver } from "@/views/market/BreadthRiver";
import { PresenceWheel } from "@/views/command/PresenceWheel";

afterEach(() => { vi.unstubAllGlobals(); });

const OPTS = [["new", "NEW"], ["classic", "CLASSIC"], ["dots", "DOT HEAT"]] as const;

describe("view toggle (NEW | CLASSIC | DOT HEAT)", () => {
  it("marks the chosen option and keeps every option one click away", () => {
    const html = renderToStaticMarkup(<ViewPick id="T-1" value="classic" options={OPTS} onChange={() => undefined} />);
    expect(html).toContain('aria-pressed="true"');
    expect(html).toContain(">NEW<");
    expect(html).toContain(">CLASSIC<");
    expect(html).toContain(">DOT HEAT<");
    expect(html).toContain('data-viz-toggle="T-1"');
  });

  it("renders only the chosen view; the others are not mounted", () => {
    const html = renderToStaticMarkup(<PickedView<"new" | "classic" | "dots"> value="dots" views={{ new: <i>CONSTELLATION</i>, classic: <i>STRIP</i>, dots: <i>DOTHEAT</i> }} />);
    expect(html).toContain("DOTHEAT");
    expect(html).not.toContain("CONSTELLATION");
    expect(html).not.toContain("STRIP");
  });

  it("reads the stored choice and falls back to the default when storage is blocked or holds junk", () => {
    const Probe = ({ id }: { id: string }) => { const [v] = useViewPick(id, ["new", "classic"] as const, "new"); return <b>{v}</b>; };
    vi.stubGlobal("localStorage", { getItem: () => "classic", setItem: () => undefined });
    expect(renderToStaticMarkup(<Probe id="T-2" />)).toContain("<b>classic</b>");
    vi.stubGlobal("localStorage", { getItem: () => "garbage", setItem: () => undefined });
    expect(renderToStaticMarkup(<Probe id="T-3" />)).toContain("<b>new</b>");
    vi.stubGlobal("localStorage", { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } });
    expect(renderToStaticMarkup(<Probe id="T-4" />)).toContain("<b>new</b>");
  });
});

describe("reduced motion", () => {
  it("no motion class for a reduced-motion reader, and the stylesheet switches every transition off", () => {
    expect(motionClass(true)).toBe("");
    expect(motionClass(false)).toBe("cv-motion");
    const css = readFileSync(new URL("./concepts.css", import.meta.url), "utf8") as string;
    expect(css).toContain("@media (prefers-reduced-motion: reduce)");
    expect(css).toMatch(/prefers-reduced-motion: reduce\) \{[\s\S]*transition: none !important/);
  });
});

describe("label cap", () => {
  it("never draws more labels than the cap, however many marks compete", () => {
    const items = Array.from({ length: 60 }, (_, i) => ({ id: `G${i}`, x: 40 + (i % 10) * 90, y: 40 + Math.floor(i / 10) * 60, r: 6, w: 70, h: 13 }));
    expect(placeLabels(items, 1000, 700).length).toBeLessThanOrEqual(LABEL_CAP);
  });
});

/* ---- the four views rendered from small fixtures: no NaN, no undefined, the calm words are printed ---- */
const DATES = ["2026-10-23", "2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"];
const MH = { dates: DATES.slice(1), members: { X: { d1: [1, 1, 1, 1, 1] }, Y: { d1: [0, 1, 0, 1, 0] } } };
const TODAY: TodayIn = {
  session: "2026-10-30",
  groups: { industry: [
    { name: "Banks", count: 6, state: "ACTIVE", vsMarket1M: 1.2, members: ["X", "Y"], seq20: DATES.map((d) => [d, 1]), up20: DATES.map((d) => [d, 60, 6]), win: { "5D": { median: 4, upPct: 80, spread: 2 } } },
    { name: "Chemicals", count: 4, state: "COOLING", vsMarket1M: -2, members: ["Z"], seq20: DATES.map((d) => [d, -0.5]), up20: DATES.map((d) => [d, 30, 4]) },
  ] },
  rows: [{ s: "X", ind: "Banks", ret: { "1D": 1, "5D": 5, "1M": 9 }, rs63Pctile: 70, adtvCr: 12 }, { s: "Y", ind: "Banks" }, { s: "Z", ind: "Chemicals" }],
};

describe("views render from fixtures", () => {
  it("group constellation: the data gap is named, labels are capped, no NaN", () => {
    const model = buildConstellation(TODAY, MH);
    const html = renderToStaticMarkup(<GroupConstellation model={model} />);
    expect(html).toContain('data-el="RD-CONST"');
    expect(html).toContain("Missing:");
    expect(html).toContain("member history");
    expect(html).not.toMatch(/NaN|undefined/);
    expect((html.match(/class="cv-halo"/g) ?? []).length).toBeLessThanOrEqual(LABEL_CAP);
  });

  it("group constellation (compact, MARKET): no play controls, no how-to", () => {
    const html = renderToStaticMarkup(<GroupConstellation model={buildConstellation(TODAY, MH)} compact />);
    expect(html).toContain('data-compact="1"');
    expect(html).not.toContain("How to read");
  });

  it("coil map: edge-case list stays on screen and the calm words are printed", () => {
    const model = buildCoil({ flowCohortAsOf: "2026-10-30", flowCohort: [
      { s: "MANOMAY", ind: "Textiles", tightState: "ULTRA", rmvTrue: 5, rsPct: 91, primeCoil: true },
      { s: "TCS", ind: "IT", tightState: "TIGHT", rmvTrue: 13.3, rsPct: 79 },
      { s: "LOOSEY", ind: "IT", tightState: "LOOSE", rmvTrue: 40, rsPct: 30 },
    ] });
    const html = renderToStaticMarkup(<CoilMap model={model} />);
    expect(html).toContain('data-el="FL-COIL"');
    expect(html).toContain("Tightest and strongest");
    expect(html).toContain("MANOMAY");
    expect(html).toContain("All industries");
    expect(html).not.toMatch(/NaN|undefined/);
  });

  it("breadth river: the regime sentence and the stance and strip controls are present", () => {
    const days = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"];
    const s = (v: number) => days.map((_, i) => v + i);
    const model = buildBreadth({
      hist: { d: days, adv: s(300), dec: s(900), up4: s(2), dn4: s(1), a20: s(20), a50: s(15), a200: s(30), nh: s(3), nl: s(4) },
      chart: { d: days, verdict: ["DEFENSIVE", "DEFENSIVE", "STAND ASIDE", "STAND ASIDE", "RECOVERY"] },
      verdict: { verdict: "RECOVERY", regime: { state: "RECOVERY", daysSinceFlush: 4, lastFlush: "2026-10-26" } },
    }, null, null, 60);
    const html = renderToStaticMarkup(<BreadthRiver model={model} />);
    expect(html).toContain("Right now");
    expect(html).toContain("market state not read");
    expect(html).toContain("Legacy dip-buy model");
    expect(html).toContain("River of");
    expect(html).toContain("Above 50d");
    expect(html).not.toMatch(/NaN|undefined/);
  });

  it("presence wheel: a failed input shows the E1 calm state, a pending one E0", () => {
    const failed = renderToStaticMarkup(<PresenceWheel model={null} state="error" failFile="presence.json" building={false} onBuilding={() => undefined} />);
    expect(failed).toContain('data-calm="E1"');
    expect(failed).not.toContain("Loading");
    const pending = renderToStaticMarkup(<PresenceWheel model={null} state="loading" building={false} onBuilding={() => undefined} />);
    expect(pending).toContain('data-calm="E0"');
  });

  it("presence wheel: the calm READY line and the centre count are printed", () => {
    const P = { session: "2026-10-30", rows: [
      { s: "ALPHA", tier: "IGNITED", score: 0.9, rank: 1, plain: "x", exceptionCount: 7, footprintClass: "ACCUMULATION", parts: {}, dimensions: { V: 1 } },
      { s: "DELTA", tier: "NOISE", score: 0.3, rank: 9, plain: "y", footprintClass: "DISTRIBUTION", parts: {} },
    ], counts: { BUILDING: 0 } } as unknown as Presence;
    const model = buildWheel(P, () => undefined, new Map([["ALPHA", "Pharma"], ["DELTA", "Banks"]]), false);
    const html = renderToStaticMarkup(<PresenceWheel model={model} state="ready" building={false} onBuilding={() => undefined} />);
    expect(html).toContain('data-el="C-PH-WHEEL-VIEW"');
    expect(html).toContain("unusual shown");
    expect(html).toContain("BUY (ACT only)");
    expect(html).toContain("Selling (avoid for now)");
    expect(html).not.toMatch(/NaN|undefined/);
  });
});
