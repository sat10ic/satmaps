/* One status per stock (design v3): every branch of statusOf, and the reason is at most 12 plain words. */
import { describe, expect, it } from "vitest";
import { heldFrom, statusOf } from "./status";
import { workshopIn } from "./words";

const row = (sym: string, tier: string, plan: string) => ({ sym, evidence: { tier_class: tier }, plan: { status: plan } });
const words = (s: string) => s.split(/\s+/).filter(Boolean).length;

describe("statusOf", () => {
  it("Watch: better than random and a plan within the tested limit", () => { const s = statusOf(row("A", "beats", "plan")); expect(s.status).toBe("Watch"); });
  it("Ready to buy tomorrow: made money and a plan", () => expect(statusOf(row("A", "money", "plan")).status).toBe("Ready to buy tomorrow"));
  it("Nothing to do: better than random but the exit price is too wide", () => { const s = statusOf(row("A", "beats", "stop too wide: no plan")); expect(s.status).toBe("Nothing to do"); expect(s.reason).toMatch(/too far/); });
  it("Nothing to do: made money but no plan", () => expect(statusOf(row("A", "money", "stop too wide: no plan")).status).toBe("Nothing to do"));
  it("Nothing to do: no advantage", () => expect(statusOf(row("A", "none", "plan")).reason).toMatch(/no advantage/));
  it("Nothing to do: never tested", () => expect(statusOf(row("A", "not_tested", "plan")).reason).toMatch(/never tested/));
  it("Holding and Exit only from the holdings payload", () => {
    const held = heldFrom({ positions: [{ sym: "A" }, { symbol: "b", decision: { action: "EXIT" } }] });
    expect(statusOf(row("A", "none", "plan"), held).status).toBe("Holding");
    expect(statusOf(row("B", "beats", "plan"), held).status).toBe("Exit");
    expect(statusOf(row("C", "beats", "plan"), held).status).toBe("Watch");
    expect(heldFrom({ positions: [] }).size).toBe(0); expect(heldFrom(null).size).toBe(0);
  });
  it("every reason is at most 12 words and free of workshop words", () => {
    const held = heldFrom({ positions: [{ sym: "H" }, { sym: "X", decision: { action: "sell" } }] });
    const all = [["beats", "plan"], ["money", "plan"], ["beats", "x"], ["money", "x"], ["none", "plan"], ["not_tested", "plan"]].map(([t, p]) => statusOf(row("Z", t!, p!)).reason)
      .concat([statusOf(row("H", "none", "plan"), held).reason, statusOf(row("X", "none", "plan"), held).reason]);
    for (const r of all) { expect(words(r)).toBeLessThanOrEqual(12); expect(workshopIn(r)).toEqual([]); }
  });
  it("Ready to buy tomorrow never appears while no kind of setup has made money", () => {
    expect(statusOf(row("A", "money", "plan"), undefined, false).status).toBe("Watch");
    expect(statusOf(row("A", "money", "plan"), undefined, true).status).toBe("Ready to buy tomorrow");
  });
});

/* tonight's payload: scan every row */
const nodeFs = "node:fs", nodeUrl = "node:url";
const { readFileSync, existsSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (p: string, enc: "utf8") => string; existsSync: (p: string) => boolean };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const at = fileURLToPath(new URL("../../../public/data/poly_read.json", import.meta.url));
const P = existsSync(at) ? JSON.parse(readFileSync(at, "utf8")) : null;
describe.skipIf(!P)("tonight's rows", () => {
  it("one status each; no 'Ready to buy tomorrow' unless the board holds a kind that made money", async () => {
    const { candidates, boardHasMoney } = await import("./model");
    const C = candidates(P);
    expect(C.all.length).toBe(P.rows.length);
    for (const c of C.all) expect(["Nothing to do", "Watch", "Ready to buy tomorrow", "Holding", "Exit"]).toContain(c.st.status);
    if (!boardHasMoney(P)) expect(C.all.filter((c) => c.st.status === "Ready to buy tomorrow")).toEqual([]);
    expect(new Set(C.list.map((c) => c.sym)).size).toBe(C.list.length);
  });
});
