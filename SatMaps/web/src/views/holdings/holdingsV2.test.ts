/* HOLDINGS v2 pure functions. Positions below are a CLEARLY SYNTHETIC fixture (symbols FIXTURE*), shaped like web/tools/copilot.py output; never real holdings. */
import { describe, expect, it } from "vitest";
import { heroSentence, legOf, limitBars, orderText, policyOf, scaleOf, sortPositions, sourcesOf, trackOf, verdictOf, type PosFile, type Position } from "./holdingsV2";

const fx = (symbol: string, state: string | null, action: string | null, qty_action: number | null, r_now = 0.5): Position => ({
  symbol, qty: 100, avg_price: 100, trade: { close: 100 + r_now * 5, r_now, mfe_r: 1.2, days_held: 3 },
  levels: { trading_stop: 95, R_per_share: 5, catastrophic: { level: 90, r_at_level: -2 } }, decision: { state, action, qty_action, exit_policy: { router_state: "CHOPPY", version: "poly_default" } },
});
const nodeFs = "node:fs", nodeUrl = "node:url";
const { readFileSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (p: string, enc: "utf8") => string };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const data = <T,>(f: string): T => JSON.parse(readFileSync(fileURLToPath(new URL(`../../../public/data/${f}`, import.meta.url)), "utf8")) as T;
const vx = data<unknown>("exit_versions.json");
const realPos = data<PosFile>("positions_copilot.json");

describe("verdict words never soften an exit", () => {
  it("every EXIT-family state reads as exit", () => {
    for (const s of ["EXIT", "EXIT_BEFORE", "UNSELLABLE"]) expect(verdictOf(s, "SELL_ALL").kind).toBe("exit");
    expect(verdictOf("TRIM_HALF_RECLAIM_WATCH", "SELL_HALF").word).toBe("Trim half");
    expect(verdictOf("TAKE_PROFIT", "SELL_TRANCHE").kind).toBe("trim");
    expect(verdictOf("HOLD", "NONE").word).toBe("Hold");
    expect(verdictOf(null, null).word).toBe("Check by hand");
  });
  it("sorts exit, trim, hold", () => {
    const s = sortPositions([fx("FIXTUREC", "HOLD", "NONE", null), fx("FIXTUREA", "EXIT", "SELL_ALL", 100), fx("FIXTUREB", "TAKE_PROFIT", "SELL_TRANCHE", 33)]);
    expect(s.map((p) => p.symbol)).toEqual(["FIXTUREA", "FIXTUREB", "FIXTUREC"]);
  });
});

describe("Copy order text comes only from decide()'s quantity", () => {
  it("sell and buy-back lines; none without a quantity", () => {
    expect(orderText(fx("FIXTUREA", "EXIT", "SELL_ALL", 100))).toBe("SELL 100 FIXTUREA NSE at the open");
    expect(orderText(fx("FIXTUREA", "RE_ENTER", "ADD_BACK", 50))).toBe("BUY 50 FIXTUREA NSE at the open");
    expect(orderText(fx("FIXTUREC", "HOLD", "NONE", null))).toBeNull();
  });
});

describe("exit leg and tracks", () => {
  it("reads poly_default legs from exit_versions.json", () => {
    const c = legOf(vx, "poly_default", "CHOPPY")!, e = legOf(vx, "poly_default", "EXPANDING")!;
    expect(c.firstR).toBe(1); expect(c.beAfterFirst).toBe(true);
    expect(e.firstR).toBeNull(); expect(e.beR).toBe(2.5);
    expect(legOf(vx, "poly_default", "FLUSH")).toBeNull();
  });
  it("exit_policy is read where the producer puts it (decision.exit_policy)", () => {
    expect(policyOf(fx("FIXTUREA", "HOLD", "NONE", null))?.router_state).toBe("CHOPPY");
  });
  it("track: stop at -1R, price at r_now, shared scale covers every mark", () => {
    const t = trackOf(fx("FIXTUREA", "HOLD", "NONE", null, 0.8), legOf(vx, "poly_default", "CHOPPY"));
    expect(t.stop).toBe(-1); expect(t.now).toBe(0.8); expect(t.first).toBe(1); expect(t.stopPctBelow).toBe(8.7) /* (104 - 95) / 104 */;
    const [lo, hi] = scaleOf([t]); expect(lo).toBeLessThanOrEqual(-2); expect(hi).toBeGreaterThanOrEqual(1.2);
  });
});

describe("real snapshot payload (no holdings on file)", () => {
  it("hero sentence says nothing to sell; sources read from the file", () => {
    expect(heroSentence(realPos.positions ?? [])).toBe("Nothing to sell at the open: you hold nothing on file.");
    const s = sourcesOf(realPos); expect(s.map((x) => x.id)).toEqual(["manual", "zerodha", "dhan"]);
    expect(s[0]!.status).toBe((realPos.sources?.manual?.status ?? "").toLowerCase());
  });
  it("four loss-limit bars with their limits", () => {
    expect(limitBars(realPos.limits).map((b) => b.limit)).toEqual([realPos.limits!.pnl!.day!.limit_pct, realPos.limits!.pnl!.week!.limit_pct, realPos.limits!.pnl!.month!.limit_pct, realPos.limits!.pnl!.account!.limit_pct]);
  });
  it("counts exit and trim in the hero sentence", () => {
    expect(heroSentence([fx("FIXTUREA", "EXIT", "SELL_ALL", 100), fx("FIXTUREC", "HOLD", "NONE", null)])).toBe("2 held: 1 to exit at the open.");
  });
});
