/* Every step picture (design v3 rev 2, section 3): a takeaway title, at least one pointer drawn on the picture, a "how to read this"
   line of at most 15 words, a "show as table" switch, role="img" with a text alternative that carries the numbers drawn, and no
   workshop word. Plus the layout helpers (treemap areas, label placement) and the colour rules (diverging midpoint grey). */
import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import type { ReactElement } from "react";
import { MarketYear, YearCalendar, NestedBars, FlowRibbons, MirroredBars, PastSpells } from "./market";
import { MarketMap, RankRace, DotRows, BusyMap, RotationQuarters, squarify } from "./movers";
import { CandidateMap, Funnel, Shortlist, DotPile, ProgressRings, zoneOf, underWords } from "./candidates";
import { PriceRiskAim, AccountBar, PathFan, PeerRow, PlanTimeline } from "./plan";
import { SetupSquares, Connectors, ResultsLine, CallTimeline } from "./proof";
import { diverge, place } from "./kit";
import { workshopIn } from "../words";
/* a small shape in outcome_shapes.json's form (design/V3_DATA_FIELD_GUIDE_2026-11-16.md) */
const Q = [...Array.from({ length: 37 }, (_, i) => -104 - (i % 5)), ...Array.from({ length: 13 }, (_, i) => 20 + i * 60)];
const FAN = { p10: Array.from({ length: 21 }, (_, i) => -20 - i * 6), p25: Array.from({ length: 21 }, (_, i) => -10 - i * 5), p50: [0, -40, -80, -104, ...Array(17).fill(-104)], p75: Array.from({ length: 21 }, (_, i) => i * 5), p90: Array.from({ length: 21 }, (_, i) => i * 20), open_pct: Array(21).fill(50), stop_level_per_100: -100, losers: { out_by_session_2_pct: 55, out_by_session_5_pct: 74, out_by_session_10_pct: 86 } };
const SHAPE = { id: "NEAR_HIGH", name: "Strong, resting near its high", state: "choppy", newlyPct: 2.9, nullReason: null,
  seasoned: { trades: 18295, too_few: false, dot_pile: { quantiles_per_100: Q, mean_per_100: -27.34, median_per_100: -111.49, lost_pct: 74.7, stopped_within_3_sessions_pct: 41.5, reached_3x_risk_pct: 22.2, median_cost_per_100: 14.8 }, path_fan: FAN },
  all: { trades: 18846, too_few: false, dot_pile: { quantiles_per_100: Q, mean_per_100: -26, median_per_100: -110, lost_pct: 74, stopped_within_3_sessions_pct: 41, reached_3x_risk_pct: 22, median_cost_per_100: 14.8 }, path_fan: FAN } };

const days = Array.from({ length: 30 }, (_, i) => ({ d: `2026-10-${String(i + 1).padStart(2, "0")}`, state: i < 10 ? "falling" : i < 25 ? "choppy" : "rising", uptrend: 30 + i }));
const PICS: [string, () => ReactElement, string[]][] = [
  ["market-year", () => <MarketYear days={days.map((x, i) => ({ ...x, highs: i, lows: 30 - i, explosive: i % 4 }))} run={{ state: "rising", sessions: 5 }} change={{ week: 3.2, month: -11.6 }} />, ["Helping on 5 days, Mixed on 15, Hurting on 10", "peaked at 59 of 100", "fell to 30"]],
  ["year-calendar", () => <YearCalendar days={days} run={{ state: "rising", sessions: 5 }} />, ["Helping on 5", "Mixed on 15", "Hurting on 10"]],
  ["nested-bars", () => <NestedBars short={75.2} mid={53.3} long={56.2} />, ["75.2", "53.3", "56.2"]],
  ["flow-ribbons", () => <FlowRibbons from="choppy" total={142} flows={[{ to: "rising", count: 27, p: 0.19 }, { to: "choppy", count: 74, p: 0.52 }, { to: "falling", count: 41, p: 0.29 }]} />, ["Mixed 74 (52 of 100)"]],
  ["mirrored-bars", () => <MirroredBars days={[{ d: "2026-11-12", highs: 20, lows: 5 }, { d: "2026-11-13", highs: 37, lows: 4 }]} />, ["57 new one-year highs", "37 highs and 4 lows"]],
  ["past-spells", () => <PastSpells state="choppy" lengths={[1, 2, 4, 9]} current={5} median={3} reached={2} longer={1} />, ["median 3", "5 days so far"]],
  ["market-map", () => <MarketMap level="industry" sizeBy="number of actively traded stocks" groups={[{ name: "A", size: 10, move: 1.2, members: 10 }, { name: "B", size: 5, move: -0.4, members: 5 }, { name: "C", size: 2, move: 3, members: 2 }]} />, ["Best of the bigger groups A +1.20%"]],
  ["rank-race", () => <RankRace of={3} stamps={["20 days ago", "5 days ago", "today"]} groups={[{ name: "A", ranks: [3, 2, 1] }, { name: "B", ranks: [1, 1, 2] }, { name: "C", ranks: [2, 3, 3] }]} />, ["A 3 to 2 to 1"]],
  ["dot-rows", () => <DotRows rows={[{ group: "G", members: [{ sym: "X", move: 1 }, { sym: "Y", move: 2 }, { sym: "Z", move: -1 }, { sym: "W", move: 0.5 }] }]} />, ["G: 4 stocks, 3 up"]],
  ["busy-map", () => <BusyMap named={1} dots={[{ sym: "X", volx: 5, move: 4 }, { sym: "Y", volx: 0.8, move: -1 }]} />, ["1 at twice usual or more and up"]],
  ["rotation-quarters", () => <RotationQuarters named={1} groups={[{ name: "A", x: 2, y: 1 }, { name: "B", x: -1, y: 2 }]} />, ["leading 1", "improving 1"]],
  ["candidate-map", () => <CandidateMap highlight={["X"]} dots={[{ sym: "X", dist: -0.2, strength: 90, status: "Watch" }, { sym: "Y", dist: -3, strength: 80, status: "Watch" }]} />, ["1 not there yet", "1 in the ready zone"]],
  ["funnel", () => <Funnel bands={[{ label: "all", count: 100, rule: "r" }, { label: "listed", count: 7, rule: "r" }]} />, ["all: 100", "listed: 7"]],
  ["mini-charts", () => <Shortlist rows={[{ sym: "X", desc: "Strong, near its high", status: "Watch", tone: "amber", group: { name: "Banks", word: "leading" }, marks: [true, true, true, false, true], count: 4, dist: -0.4, mini: { sym: "X", closes: [1, 2, 3], dates: ["2026-11-11", "2026-11-12", "2026-11-13"], high: 3.1, band: 3, kind: "NEAR_HIGH" } }]} />, ["X: 4 of 5", "0.4 usual daily moves under its high", "Banks, leading"]],
  ["call-timeline", () => <CallTimeline latest="2026-11-13" calls={[{ id: "a", sym: "A", lane: "EP", day: "2026-11-09", status: "OPEN", basis: "marked", pct: -2, avg: 1 }, { id: "b", sym: "B", lane: "EP", day: "2026-11-05", status: "CLOSED", basis: "closed", pct: 3, avg: 0 }]} />, ["2 saved calls", "1 closed, 1 still open"]],
  ["dot-pile", () => <DotPile shape={SHAPE} />, ["75 of 100 lost", "average −₹27", "18295 trades"]],
  ["progress-rings", () => <ProgressRings rings={[{ id: "a", label: "Lane A", closed: 3, need: 60 }]} />, ["Lane A: 3 of 60"]],
  ["price-risk-aim", () => <PriceRiskAim sym="X" closes={[10, 11, 12]} dates={["2026-11-11", "2026-11-12", "2026-11-13"]} lastDate="2026-11-13" source="NSE daily file" tonight={{ d: "2026-11-13", close: 12 }} trade={{ entry: 12, stop: 11, target: 15, shares: 100, riskRs: 100, aimRs: 300, entryLabel: "buy above" }} />, ["risk ₹100 to aim for ₹300"]],
  ["account-bar", () => <AccountBar capital={150000} position={37500} risk={1500} />, ["₹37,500 (25.0%)", "₹1,500 (1.00%)"]],
  ["path-fan", () => <PathFan shape={SHAPE} />, ["sessions 0 to 20", "74 of 100 losing trades were out within 5 sessions"]],
  ["peer-row", () => <PeerRow sym="X" group="G" members={[{ sym: "X", move: 5 }, { sym: "Y", move: 1 }]} groups={[{ name: "G", move: 2 }, { name: "H", move: -1 }]} />, ["X +5.0%", "G +2.0%"]],
  ["plan-timeline", () => <PlanTimeline horizon={40} rules={[{ day: 0, text: "buy at the open", tone: "ink" }, { day: null, text: "exit if it closes under ₹10", tone: "amber" }, { day: 40, text: "out", tone: "ink" }]} />, ["any day: exit if it closes under ₹10"]],
  ["setup-squares", () => <SetupSquares total={487} money={0} beats={99} />, ["0 made money", "99 better than picking at random", "388 showed no advantage"]],
  ["connectors", () => <Connectors what="rupees per ₹100 risked a trade" beforeWord="with" afterWord="without" pairs={[{ label: "A", before: 16.1, after: 12.3 }]} />, ["A: +16.1 with, +12.3 without"]],
  ["results-line", () => <ResultsLine items={[{ id: "a", label: "A", mean: -5, lo: -9, hi: 1 }, { id: "b", label: "B", mean: -20, lo: -30, hi: -10 }]} />, ["A: −5.0 (likely −9.0 to +1.0)"]],
];

const attr = (html: string, name: string) => [...html.matchAll(new RegExp(`${name}="([^"]*)"`, "g"))].map((m) => m[1]!);
const unesc = (s: string) => s.replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">");

describe.each(PICS)("%s", (pic, el, inAlt) => {
  const html = renderToStaticMarkup(el());
  it("frame: data-pic, title, how (<= 15 words), table switch, role=img with a text alternative", () => {
    expect(attr(html, "data-pic")).toEqual([pic]);
    const title = /<h3 class="pc-title"[^>]*>([^<]+)<\/h3>/.exec(html)?.[1] ?? ""; expect(title.length).toBeGreaterThan(20);
    const how = /<p class="pc-how"[^>]*><span[^>]*>How to read this:<\/span> ([^<]+)/.exec(html)?.[1]?.trim() ?? ""; expect(how.split(/\s+/).length).toBeLessThanOrEqual(15); expect(how.length).toBeGreaterThan(10);
    expect(html).toContain('data-pc="switch"'); expect(html).toContain("Show as table");
    expect(html).toMatch(/role="img" aria-label="[^"]{20,}"/);
  });
  it("at least one pointer drawn on the picture", () => expect(html).toMatch(/data-pc="pointer"/));
  it("the text alternative carries the numbers drawn", () => { const alt = unesc(/role="img" aria-label="([^"]*)"/.exec(html)![1]!); for (const s of inAlt) expect(alt).toContain(s); });
  it("no workshop word on the face or in the alternative", () => { const t = unesc(html.replace(/<[^>]+>/g, " ")); expect(workshopIn(t)).toEqual([]); expect(workshopIn(unesc(attr(html, "aria-label").join(" ")))).toEqual([]); });
  it("hover targets carry the exact figure", () => expect(attr(html, "data-tip").length).toBeGreaterThan(0));
});

describe("dot pile and path fan empty states", () => {
  it("too few trades or never tested: a plain sentence, nothing drawn", () => {
    const few = renderToStaticMarkup(<DotPile shape={{ ...SHAPE, seasoned: { trades: 12, too_few: true, dot_pile: null } }} />); expect(few).toContain("Not enough past trades to draw this"); expect(few).not.toContain("<circle");
    const nt = renderToStaticMarkup(<PathFan shape={{ ...SHAPE, seasoned: null, all: null, nullReason: "no study holds a trade record" }} />); expect(nt).toContain("Never tested as a trade");
  });
});

describe("helpers", () => {
  it("squarify keeps every area proportional and inside the box", () => {
    const L = squarify([{ size: 6 }, { size: 3 }, { size: 1 }], { x: 0, y: 0, w: 100, h: 50 });
    const tot = L.reduce((s, b) => s + b.w * b.h, 0); expect(tot).toBeCloseTo(5000, 3);
    for (const b of L) { expect(b.w * b.h).toBeCloseTo((b.size / 10) * 5000, 3); expect(b.x + b.w).toBeLessThanOrEqual(100.0001); expect(b.y + b.h).toBeLessThanOrEqual(50.0001); }
  });
  it("place: no two labels overlap", () => {
    const P = place([{ x: 0, y: 10, w: 50 }, { x: 10, y: 12, w: 50 }, { x: 20, y: 11, w: 50 }, { x: 300, y: 10, w: 50 }], 13);
    for (const a of P) for (const b of P) if (a !== b && a.x < b.x + b.w && b.x < a.x + a.w) expect(Math.abs(a.ly - b.ly)).toBeGreaterThanOrEqual(13);
    expect(P.find((l) => l.x === 300)!.ly).toBe(10);
  });
  it("diverging colour: grey at zero, teal above, amber below", () => { expect(diverge(0)).toBe("var(--dc-grey-soft)"); expect(diverge(0.5)).toContain("--dc-teal"); expect(diverge(-0.5)).toContain("--dc-amber"); });
  it("candidate zones and names", () => {
    expect([zoneOf(-2), zoneOf(-0.5), zoneOf(0.4), zoneOf(0.6)]).toEqual(["not there yet", "ready zone", "ready zone", "already ran"]);
    expect([underWords(-1.24), underWords(0), underWords(0.3)]).toEqual(["1.2 usual daily moves under its high", "at its recent high", "0.3 usual daily moves above its high"]);
  });
});
