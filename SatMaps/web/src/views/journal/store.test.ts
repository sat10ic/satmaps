/* The journal store (spec 8): localStorage round trip, export -> clear -> import, merge by id with newer-wins conflicts, double import adds 0,
   the sample is refused as an import. A fake Storage stands in for the browser's. All records here are invented. */
import { describe, expect, it } from "vitest";
import { KEY, UNDO_KEY, asJournal, exportFile, localStore, memoryStore, mergeJournal } from "./store";
import { emptyJournal, type Journal } from "./model";

const nodeFs = "node:fs", nodeUrl = "node:url";
const { readFileSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (p: string, enc: "utf8") => string };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };

function fakeStorage() { const m = new Map<string, string>(); return { m, getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k) }; }
const sample = (): Journal => {
  const j = emptyJournal();
  j.plans = [{ plan_id: "p1", created_at: "2026-11-02T20:00:00", updated_at: "2026-11-02T20:00:00", symbol: "AAA", plan_date: "2026-11-03", valid_sessions: 3, entry_kind: "limit", buy_price: 100, exit_price: 95, exit_basis: "close", max_fill: null, shares: 60, risk_rs: 300, lane: "my own", reason: "test", account_rs: 150000, risk_pct: 1, revisions: [] }];
  j.fills = [{ fill_id: "t:1", symbol: "AAA", exchange: "NSE", side: "BUY", qty: 60, price: 101, traded_at: "2026-11-03T09:30:00", source: "manual", imported_at: "x", updated_at: "2026-11-03T09:31:00" }];
  j.settings.week_cap = 5; return j;
};

describe("localStorage round trip", () => {
  it("save -> load returns the same journal; an empty or broken store loads as empty", () => {
    const ls = fakeStorage(), s = localStore(ls); expect(s.load()).toEqual(emptyJournal());
    s.save(sample()); expect(JSON.parse(ls.m.get(KEY)!).schema).toBe("satmaps-journal-1"); expect(localStore(ls).load()).toEqual(sample());
    ls.m.set(KEY, "{not json"); expect(localStore(ls).load()).toEqual(emptyJournal());
  });
  it("a blocked storage (accessor throws) still loads empty and saving does not throw", () => {
    const bad = { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); }, removeItem: () => { throw new Error("blocked"); } };
    const s = localStore(bad); expect(s.load()).toEqual(emptyJournal()); expect(() => s.save(sample())).not.toThrow();
  });
  it("export -> clear -> import gives back every plan, fill and setting; the pre-import snapshot allows undo", () => {
    const ls = fakeStorage(), s = localStore(ls); s.save(sample());
    const ex = exportFile(s.load(), "2026-11-23T20:00:00"); expect(ex.name).toBe("satmaps-journal-2026-11-23.json"); expect(ex.after.meta.last_export).toBe("2026-11-23T20:00:00");
    ls.m.delete(KEY); expect(s.load().plans).toHaveLength(0);
    const inc = asJournal(JSON.parse(ex.text)).j!; const before = s.load(); s.saveUndo(before);
    const r = mergeJournal(before, inc, "2026-11-23T20:05:00"); s.save(r.merged);
    expect(r.added).toBe(2); expect(s.load().plans).toEqual(sample().plans); expect(s.load().fills).toEqual(sample().fills); expect(s.load().settings.week_cap).toBe(5);
    expect(ls.m.has(UNDO_KEY)).toBe(true); expect(s.loadUndo()!.plans).toHaveLength(0);
    /* the same file again adds nothing */
    const r2 = mergeJournal(s.load(), inc, "2026-11-23T20:06:00"); expect([r2.added, r2.updated, r2.same]).toEqual([0, 0, 2]);
  });
});

describe("merge and schema", () => {
  it("same id, different content: the newer updated_at wins and the pair is listed", () => {
    const a = sample(), b = sample(); b.fills[0] = { ...b.fills[0]!, price: 102, updated_at: "2026-11-04T10:00:00" };
    const r = mergeJournal(a, b, "now"); expect(r.merged.fills[0]!.price).toBe(102); expect(r.updated).toBe(1); expect(r.conflicts).toEqual(["fill AAA BUY 2026-11-03T09:30:00: kept the imported copy (newer)"]);
    const r2 = mergeJournal(b, a, "now"); expect(r2.merged.fills[0]!.price).toBe(102); expect(r2.conflicts[0]).toMatch(/kept the stored copy/);
  });
  it("refuses another schema and the invented sample", () => {
    expect(asJournal({ schema: "other", plans: [], fills: [] }).problem).toMatch(/schema/);
    const s = JSON.parse(readFileSync(fileURLToPath(new URL("./sample/journal_sample.json", import.meta.url)), "utf8")) as unknown;
    expect(asJournal(s).problem).toMatch(/sample/);
  });
  it("the memory store (sample mode) never touches the browser's storage", () => {
    const m = memoryStore(sample()); m.save(emptyJournal()); expect(m.load().plans).toHaveLength(0); expect(m.kind).toBe("memory");
  });
});
