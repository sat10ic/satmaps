import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { calmText, CalmState } from "./CalmState";
import { DecisionRow, MAX_ROW_PARTS, partsOf, ROW_PART_ORDER } from "./DecisionRow";
import { HonestyLineView } from "./HonestyLine";
import { honestyModel, builtLabel, mastDate } from "@/lib/honesty";
import { GO_KEYS, ignoreKey, resolveGo, stepGo } from "@/lib/keys";
import { actOfRow, hooks } from "@/lib/testhooks";
import { staleOverride } from "@/lib/attention";
import { scanFace } from "@/lib/glossary";
import { drRow, drLoad, freshness, presence } from "@/test/fixtures";

describe("calm states: exact texts (UX v2 section 2.9)", () => {
  it("E0 loading is a hatched skeleton with a kicker, no spinner", () => {
    expect(calmText("E0", { file: "presence.json" })).toBe("loading presence.json");
    const html = renderToStaticMarkup(<CalmState code="E0" file="presence.json" />);
    expect(html).toContain("tex-hatch"); expect(html).toContain("loading presence.json"); expect(html).not.toMatch(/spinner|<svg/);
  });
  it("E1 failed", () => expect(calmText("E1", { step: "unusual-buying step", file: "presence.json", lastGood: "27 Oct" })).toBe("Tonight's unusual-buying step did not run (presence.json). Showing nothing rather than old names. Last good: 27 Oct."));
  it("E2 stale", () => expect(calmText("E2", { asOf: "23 Oct", expected: "28 Oct" })).toBe("Showing 23 Oct; latest trading day 28 Oct."));
  it("E3 quiet carries the checked count and never says 'no opportunities'", () => {
    expect(calmText("E3", { checked: 1443, total: 1540 })).toBe("Quiet: nothing crossed its usual today (checked 1,443 of 1,540).");
    expect(calmText("E3", { checked: 1, total: 2 })).not.toMatch(/no opportunities/i);
  });
  it("E4 is the maturity word on a halftone", () => {
    expect(calmText("E4", { maturity: "EXPERIMENTAL" })).toBe("Not yet proven");
    expect(renderToStaticMarkup(<CalmState code="E4" maturity="HISTORICALLY_STUDIED" />)).toContain("tex-halftone");
  });
  it("E5 frozen", () => expect(calmText("E5", { since: "18 Sep" })).toBe("frozen since 18 Sep"));
  it("E6 partial input", () => expect(calmText("E6", { feed: "Bulk deals", range: "21 to 28 Oct", what: "the big-buyer read" })).toBe("Bulk deals missing for 21 to 28 Oct; the big-buyer read is limited."));
  it("no calm text carries a banned code", () => { for (const c of ["E0", "E1", "E2", "E3", "E4", "E5", "E6"] as const) expect(scanFace(calmText(c, { maturity: "SUPPORTED", file: "presence.json" }))).toEqual([]); });
});

describe("DecisionRow (UX v2 section 2.11)", () => {
  const html = (att: 0 | 1 | 2 | 3) => renderToStaticMarkup(<DecisionRow el="T-U-ROWS" name="SHREEPUSHK" reason="Unusual buying · results Mon" call="Watch" risk="thin" att={att} mt="EXPERIMENTAL" hover="code PRESENT" />);
  it("has at most 6 parts, in order, with the call second-to-last", () => {
    const parts = partsOf(html(3));
    expect(parts.length).toBeLessThanOrEqual(MAX_ROW_PARTS);
    expect(parts).toEqual([...ROW_PART_ORDER]);
    expect(parts[parts.length - 2]).toBe("call");
  });
  it("renders the hooks: data-el <ID>.row, data-att, data-mt, no data-act without ACT", () => {
    const h = html(3);
    expect(h).toContain('data-el="T-U-ROWS.row"'); expect(h).toContain('data-att="3"'); expect(h).toContain('data-mt="EXPERIMENTAL"'); expect(h).not.toContain("data-act");
  });
  it("FLASH-3 gets the inverted ink name flag, FLASH-2 a 2 px rule class, CONTEXT neither", () => {
    expect(html(3)).toMatch(/flash-3[^"]*"/); expect(html(3)).toContain("flash-name");
    expect(html(2)).toContain("flash-2"); expect(html(2)).not.toContain("flash-name");
    expect(html(1)).not.toMatch(/flash-[23]/);
  });
  it("hover text is an attribute, never face text", () => {
    const text = html(1).replace(/<[^>]*>/g, " "); expect(text).not.toContain("PRESENT");
  });
  it("data-act appears only when the row says ACT", () => expect(renderToStaticMarkup(<DecisionRow el="X" name="A" reason="r" call="Ready to buy" att={1} act />)).toContain('data-act="1"'));
});

describe("test hooks (section 2.1) and the ACT gate (section 2.3)", () => {
  it("hooks() sets data-el and only the attributes asked for", () => {
    expect(hooks("C-PR")).toEqual({ "data-el": "C-PR" });
    expect(hooks("C-PR", { att: 3, act: true, mt: "SUPPORTED" })).toEqual({ "data-el": "C-PR", "data-att": "3", "data-act": "1", "data-mt": "SUPPORTED" });
  });
  it("actOfRow needs all four conditions; today's decision rows never pass", () => {
    const ok = drRow("A", { actionable: { value: true, reasons: [] }, maturity: "SUPPORTED", lifecycle_state: "ARMED", stale: false });
    expect(actOfRow(ok)).toBe(true);
    expect(actOfRow({ ...ok, stale: true })).toBe(false);
    expect(actOfRow({ ...ok, maturity: "CONTRADICTED" })).toBe(false);
    expect(actOfRow({ ...ok, lifecycle_state: "FORMING" })).toBe(false);
    expect(actOfRow({ ...ok, actionable: { value: false, reasons: [] } })).toBe(false);
    expect(actOfRow(undefined)).toBe(false);
  });
  it("stale data demotes every FLASH to CONTEXT (section 2.4)", () => {
    expect(staleOverride([3, 2, 1, 0], true)).toEqual([1, 1, 1, 0]);
    expect(staleOverride([3, 2, 1, 0], false)).toEqual([3, 2, 1, 0]);
  });
});

describe("honesty line (section 2.10)", () => {
  const files = [{ file: "presence.json", json: presence() }];
  it("is OK when the file session meets the expected day; the row count is the file's own", () => {
    const m = honestyModel({ screen: "command", F: freshness(), files, primary: "presence.json" });
    expect(m.kind).toBe("yes"); expect(m.count).toEqual({ n: 9, unit: "names", file: "presence.json" }); expect(m.built).toBe("04:59 29 Oct"); expect(m.computed).toBe(true);
  });
  it("computes staleness from the file's own session when freshness.json has no screens.<name>", () => {
    const m = honestyModel({ screen: "tonight", F: freshness("2026-10-30"), files, primary: "presence.json" });
    expect(m.kind).toBe("stale"); expect(m.text).toBe("stale since 28 Oct");
  });
  it("a missing file is failed, not empty", () => {
    const m = honestyModel({ screen: "command", F: freshness(), files: [{ file: "presence.json", json: null }], primary: "presence.json" });
    expect(m.kind).toBe("failed"); expect(m.missing).toEqual(["presence.json"]);
  });
  it("renders the plain status and retains producing metadata with data-el", () => {
    const html = renderToStaticMarkup(<HonestyLineView el="T-HON" m={honestyModel({ screen: "tonight", F: freshness(), files, primary: "presence.json" })} what="tonight's routine" doText="4 steps, ~10 min" />);
    expect(html).toContain('data-el="T-HON"'); expect(html).toContain("Tonight&#x27;s routine. 4 steps, ~10 min. Data as of 28 Oct close."); expect(html).toContain("<summary>Data behind this screen</summary>"); expect(html).toContain("Producing:"); expect(html).toContain("9 names (presence.json)");
  });
  it("formats the build stamp", () => expect(builtLabel("2026-10-29T04:59:31+05:30")).toBe("04:59 29 Oct"));
});

describe("keyboard map (section 2.5)", () => {
  it("g then a letter goes to the screen", () => {
    expect(Object.keys(GO_KEYS)).toEqual(expect.arrayContaining(["t", "m", "d", "a", "r", "c", "w", "e", "i", "s", "l"]));
    expect(resolveGo("t")).toBe("tonight"); expect(resolveGo("c")).toBe("command"); expect(resolveGo("l")).toBe("lab"); expect(resolveGo("z")).toBeNull();
    const a = stepGo(null, "g", 1000); expect(a.prefixAt).toBe(1000); expect(a.consumed).toBe(true);
    expect(stepGo(a.prefixAt, "m", 1500).go).toBe("market");
    expect(stepGo(a.prefixAt, "m", 3000).go).toBeNull(); /* the prefix expired */
  });
  it("keys typed in a field or with a modifier are ignored", () => {
    expect(ignoreKey({ key: "f", target: { tagName: "INPUT" } })).toBe(true);
    expect(ignoreKey({ key: "f", ctrlKey: true })).toBe(true);
    expect(ignoreKey({ key: "f", target: { tagName: "DIV" } })).toBe(false);
  });
});

describe("one freshness function for every screen (defect 2, 6)", () => {
  const P = presence(), old = { session: "2026-10-20", counts: 3, rows: [] };
  it("two screens reading the same presence.json agree; a lagging side input is listed, not the headline", () => {
    const t = honestyModel({ screen: "tonight", F: freshness(), files: [{ file: "presence.json", json: P }, { file: "snipe_ledger_summary.json", json: { asof: "2026-10-20" } }], primary: "presence.json" });
    const c = honestyModel({ screen: "command", F: freshness(), files: [{ file: "presence.json", json: P }, { file: "setups.json", json: { session: "2026-10-28" } }], primary: "presence.json" });
    expect(t.kind).toBe("yes"); expect(c.kind).toBe(t.kind); expect(t.older).toEqual(["snipe_ledger_summary.json 20 Oct"]); expect(c.older).toEqual([]);
  });
  it("stale since is the primary file's last good session", () => {
    const m = honestyModel({ screen: "tonight", F: freshness(), files: [{ file: "presence.json", json: old }], primary: "presence.json" });
    expect(m.text).toBe("stale since 20 Oct");
  });
  it("G-DATE is the data day the decision record read, and the lag is explained", () => {
    const dr = drLoad([drRow("A")]);
    const md = mastDate(freshness("2026-10-28"), dr);
    expect(md.date).toBe("2026-10-28"); expect(md.note).toContain("built for 30 Oct from 28 Oct data");
    expect(mastDate(freshness("2026-10-28"), null)).toEqual({ date: "2026-10-28", note: "" });
    const m = honestyModel({ screen: "tonight", F: freshness(), files: [{ file: "presence.json", json: P }], primary: "presence.json", dr });
    expect(m.drNote).toBe("decision record: stale (for 30 Oct, from 28 Oct data)");
  });
});
