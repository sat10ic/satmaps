// Declutter (owner decision 2026-11-01): five screens, ONE ranked list (15 rows or fewer, lane chips), ONE plan list grouped by lane (if/then rows), old hashes redirect, the mast shows six items.
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { DecisionRow, partsOf } from "@/components/foundation/DecisionRow";
import { NAV_ALIAS, NAV_GROUPS } from "@/components/nav/MastNav";
import { scanFace } from "@/lib/glossary";
import { LANE_CHIPS, planGroups, plansAnswer, radarAnswer, rankedList } from "@/lib/lists";
import { REDIRECT, resolveRoute } from "@/lib/routes";
import { drLoad, drRow, presence } from "@/test/fixtures";
import type { DecisionRow as DR } from "@/lib/decisions";

const LANES = ["PRESENCE", "LEADER_PULLBACK", "EARNINGS_REACTION", "IPO_WINDOW", "SETUP", "PULLBACK_REACCUM", "IN_PLAY"];
const many = (n: number): DR[] => Array.from({ length: n }, (_, i) => drRow(i < 9 ? `STOCK${i}` : `OTHER${i}`, { lane: LANES[i % LANES.length]!, attention_rank: i + 1, row_id: `r${i}`, lifecycle_state: i % 3 === 0 ? "ARMED" : "FORMING", maturity: i % 2 ? "EXPERIMENTAL" : "CONTRADICTED", expiry: "2026-11-03" }));
const text = (html: string) => html.replace(/<[^>]*>/g, " ").replace(/&#x27;/g, "'").replace(/&lt;/g, "<").replace(/&amp;/g, "&").replace(/\s+/g, " ");

describe("the mast and the routes (the 12-to-5 merge was reverted)", () => {
  it("lists TONIGHT and every original screen", () => {
    const items = NAV_GROUPS.flatMap((g) => g.items.map(([, k]) => k)); expect(items).toEqual(["desk", "tonight", "market", "today", "map", "radar", "command", "flow", "ep", "ipo", "setups", "holdings", "lab"]);
  });
  it("every original hash opens its own screen, with no redirect", () => {
    expect(Object.keys(REDIRECT)).toEqual([]);
    for (const n of ["desk", "tonight", "holdings", "market", "today", "map", "radar", "command", "flow", "ep", "ipo", "setups", "lab", "record"]) expect(resolveRoute(n).tab).toBe(n);
    expect(resolveRoute("compare").tab).toBe("matrix"); expect(resolveRoute("desk").tab).toBe("desk"); expect(resolveRoute("").tab).toBe("desk"); expect(resolveRoute("nonsense").tab).toBe("desk");
  });
  it("Record and Compare highlight LAB", () => { expect(NAV_ALIAS.record).toBe("lab"); expect(NAV_ALIAS.compare).toBe("lab"); });
});

describe("ranked list model (kept for reuse, not mounted)", () => {
  const dr = drLoad(many(40)), P = presence(9);
  it("has 15 rows or fewer, whatever the record holds", () => { expect(rankedList(dr, P, "all", 15).rows.length).toBeLessThanOrEqual(15); expect(rankedList(dr, P, "all").total).toBe(40); });
  it("the five lane chips filter the same list", () => {
    expect(LANE_CHIPS.map((c) => c.label)).toEqual(["All", "Unusual buying", "Strong dip", "Results", "IPO", "Setup forming"]);
    const u = rankedList(dr, P, "unusual"); expect(u.rows.every((r) => r.lane === "PRESENCE")).toBe(true); expect(u.rows.length).toBeGreaterThan(0);
    const s = rankedList(dr, P, "setup"); expect(s.rows.every((r) => ["SETUP", "PULLBACK_REACCUM", "IN_PLAY", "WASHOUT"].includes(r.lane))).toBe(true);
    expect(rankedList(dr, P).chips.find((c) => c.chip.id === "dip")!.n).toBeGreaterThan(0);
  });
  it("expired and broken ideas are not listed; a missing record is empty, not 'no opportunities'", () => {
    const l = drLoad([drRow("A", { attention_rank: 1, lifecycle_state: "EXPIRED" }), drRow("B", { attention_rank: 2, lifecycle_state: "INVALIDATED" }), drRow("C", { attention_rank: 3 })]);
    expect(rankedList(l, null).rows.map((r) => r.sym)).toEqual(["C"]); expect(rankedList(null, null).rows).toEqual([]);
  });
  it("a degraded record demotes every FLASH; the call is never the buy word without ACT", () => {
    const rl = rankedList(dr, P); expect(rl.stale).toBe(true); expect(rl.rows.every((r) => r.att <= 1 && !r.act)).toBe(true); expect(rl.rows.every((r) => !/Ready to buy/.test(r.call))).toBe(true);
  });
  it("rows render as DecisionRow (6 parts or fewer) and the face carries no banned code", () => {
    const rl = rankedList(dr, P);
    const html = rl.rows.map((r, i) => renderToStaticMarkup(<DecisionRow el="R-LIST" sym={r.sym} name={r.name} reason={r.reason} call={r.call} callKind={r.callKind} risk={r.risk} att={r.att} act={r.act} mt={r.mt} hover={r.hover} index={i} />)).join("");
    for (const row of html.split('data-el="R-LIST.row"').slice(1)) expect(partsOf(row.split('class="dr-go"')[0]!).length).toBeLessThanOrEqual(6);
    expect(scanFace(text(html) + " " + radarAnswer(rl, true))).toEqual([]); expect(html).not.toContain("data-act");
  });
});

describe("plan list model (kept for reuse, not mounted)", () => {
  const dr = drLoad(many(60));
  it("15 rows or fewer, grouped, every row has a trigger and a wrong-if level", () => {
    const g = planGroups(dr, 15); const n = g.reduce((a, x) => a + x.rows.length, 0);
    expect(n).toBeLessThanOrEqual(15); expect(g.length).toBeGreaterThan(1); expect(g.every((x) => x.rows.every((r) => r.trigger != null && r.stop != null))).toBe(true);
    expect(g.map((x) => x.label)).toEqual(expect.arrayContaining(["Strong dip"]));
  });
  it("rows without both levels are not plans", () => { const l = drLoad([drRow("A", { lane: "SETUP", attention_rank: 1, trigger: null, plan: { entry: null, stop: null, target: null } })]); expect(planGroups(l)).toEqual([]); });
  it("decide-by comes from the expiry", () => { expect(planGroups(dr)[0]!.rows[0]!.decideBy).toBe("decide by Tue"); });
  it("the answer sentence says what setups are doing, and the face is clean", () => {
    const a = plansAnswer({ n: 88, stopped: 72, avgR: -0.84, since: "2026-09-15" }, planGroups(dr), true);
    expect(a).toContain("Setups are not paying: 88 picks since 15 Sep, 72 stopped, average −0.84× the risk."); expect(scanFace(a)).toEqual([]);
  });
});
