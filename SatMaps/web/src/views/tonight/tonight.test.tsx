import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { scanFace } from "@/lib/glossary";
import { MAX_PINS, MYLIST_KEY, loadPins, savePins, togglePin } from "@/lib/mylist";
import { STEPS, goTo, markOf, nextStep, prevStep, hindFace, lastWeekdays, markDone, loadDone, weatherAnswer, breadthLine, type SpineState, type StepId } from "@/lib/tonight";
import { drRow, drLoad, noPositions, presRow, presence, tonightData, freshness } from "@/test/fixtures";
import { TonightView } from "./TonightView";
import { PresencePanel } from "../command/PresencePanel";
import { TopBand } from "../command/TopBand";

const noop = () => undefined;
const view = (step: StepId, data = tonightData()) =>
  renderToStaticMarkup(<TonightView data={data} st={{ current: step, visited: [] }} onGo={noop} onNext={noop} onUnpin={noop} onOpen={noop} />);
/* the face = the text nodes only. Attributes (hover text, titles) are not face. */
const faceText = (html: string) => html.replace(/<span id="[^"]*" role="tooltip" class="hover-card">[\s\S]*?<\/span><\/span>/g, "").replace(/<[^>]*>/g, " ").replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").replace(/\s+/g, " ");
const dataEls = (html: string) => [...html.matchAll(/data-el="([^"]+)"/g)].map((m) => m[1]!);
const memStore = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), m }; };

describe("TONIGHT step navigation", () => {
  it("n goes forward and stops at done; N goes back and stops at weather", () => {
    expect(STEPS).toEqual(["weather", "unusual", "mylist", "holdings", "done"]);
    let s: StepId = "weather"; const seen: StepId[] = [s];
    for (let i = 0; i < 6; i++) { s = nextStep(s); seen.push(s); }
    expect(seen.slice(0, 6)).toEqual(["weather", "unusual", "mylist", "holdings", "done", "done"]);
    expect(prevStep("weather")).toBe("weather"); expect(prevStep("done")).toBe("holdings");
    expect(nextStep("done", true)).toBe("weather"); /* the Next button restarts from done: it never disappears */
  });
  it("the spine marks current, done, skipped and todo", () => {
    let st: SpineState = { current: "weather", visited: [] };
    st = goTo(st, "unusual"); st = goTo(st, "holdings");
    expect(markOf(st, "holdings")).toBe("current"); expect(markOf(st, "weather")).toBe("done"); expect(markOf(st, "unusual")).toBe("done");
    expect(markOf(st, "mylist")).toBe("skipped"); expect(markOf(st, "done")).toBe("todo");
    expect(markOf({ current: "mylist", visited: [] }, "unusual", ["unusual"])).toBe("done"); /* a quiet day completes step 2 by itself */
  });
  it("the last-20 strip is 20 weekdays ending at the expected session", () => {
    const d = lastWeekdays("2026-10-28", 20); expect(d).toHaveLength(20); expect(d[19]).toBe("2026-10-28"); expect(d.every((x) => ![0, 6].includes(new Date(`${x}T00:00:00Z`).getUTCDay()))).toBe(true);
    const st = memStore(); markDone("2026-10-28", st); markDone("2026-10-28", st); expect(loadDone(st)).toEqual(["2026-10-28"]);
  });
  it("a special session on a weekend (Muhurat, Sunday 8 Nov 2026) is on the strip and can be marked done", () => {
    expect(lastWeekdays("2026-11-08", 20)).not.toContain("2026-11-08");
    const d = lastWeekdays("2026-11-08", 20, ["2026-11-08"]); expect(d).toHaveLength(20); expect(d[19]).toBe("2026-11-08"); expect(d[18]).toBe("2026-11-06");
    const next = lastWeekdays("2026-11-09", 20, ["2026-11-08"]); expect(next.slice(-2)).toEqual(["2026-11-08", "2026-11-09"]); expect(next).not.toContain("2026-11-07");
    const st = memStore(); markDone("2026-11-08", st); expect(d.filter((x) => loadDone(st).includes(x))).toEqual(["2026-11-08"]);
  });
});

describe("pins (key p): max 5, satmaps.mylist, never throws", () => {
  it("the sixth pin is refused with a toast and the list is unchanged", () => {
    let pins: string[] = []; const toasts: string[] = [];
    for (const s of ["A", "B", "C", "D", "E", "F"]) { const r = togglePin(pins, s); pins = r.pins; toasts.push(r.toast); }
    expect(pins).toEqual(["A", "B", "C", "D", "E"]); expect(pins).toHaveLength(MAX_PINS);
    expect(toasts[3]).toBe("D pinned · 4 of 5"); expect(toasts[4]).toBe("E pinned · 5 of 5"); expect(toasts[5]).toBe("5 of 5 pinned: unpin one first");
    expect(togglePin(pins, "B").pins).toEqual(["A", "C", "D", "E"]); /* p again unpins */
  });
  it("persists to localStorage key satmaps.mylist and survives a blocked store", () => {
    const st = memStore(); savePins(["A", "B"], st); expect(st.m.get(MYLIST_KEY)).toBe('["A","B"]'); expect(loadPins(st)).toEqual(["A", "B"]);
    const broken = { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } };
    expect(loadPins(broken)).toEqual([]); expect(() => savePins(["A"], broken)).not.toThrow();
    st.m.set(MYLIST_KEY, "not json"); expect(loadPins(st)).toEqual([]);
    st.m.set(MYLIST_KEY, JSON.stringify(["1", "2", "3", "4", "5", "6", "7"])); expect(loadPins(st)).toHaveLength(5);
  });
});

describe("TONIGHT face: no banned code, in any step (glossary section 2.12)", () => {
  for (const step of STEPS) {
    it(`step ${step}: scanFace finds nothing`, () => { const t = faceText(view(step)); expect(scanFace(t)).toEqual([]); expect(t.length).toBeGreaterThan(40); });
  }
  it("stale data, a failed file and a quiet day are also clean", () => {
    for (const d of [tonightData({ F: freshness("2026-10-30") }), tonightData({ P: null, presenceFailed: true }), tonightData({ P: presence(0), pins: [] }), tonightData({ regime: null, pos: null })])
      for (const step of STEPS) expect(scanFace(faceText(view(step, d)))).toEqual([]);
  }, 60_000);
  it("uses the glossary words: Bounce window, Unusual buying, Watch, Sizes halved", () => {
    expect(faceText(view("weather"))).toContain("Market weather not read tonight.");
    expect(faceText(view("weather"))).toContain("Half size tonight");
    expect(faceText(view("weather"))).toContain("24 of every 100 stocks are above their 50-day average today: weak");
    const u = faceText(view("unusual")); expect(u).toContain("big buyers present"); expect(u).toContain("big buyers and price moving"); expect(u).toContain("WATCH");
    expect(u).toContain("Yesterday's list: 0 of 29 moved big, 4 fell. Watch, don't chase.");
  });
  it("does not show a size reassurance when breadth is unavailable", () => {
    const h = faceText(view("weather", tonightData({ regime: { state: "STRIKE", daysSinceFlush: 2, breadthPct: null } })));
    expect(h).toContain("Breadth reading unavailable");
    expect(h).toContain("Size guidance unavailable");
    expect(h).not.toContain("sizes normal");
  });
  it("the pure copy helpers", () => {
    expect(weatherAnswer("FLUSH", 0, 15)).not.toMatch(/buy now/i); expect(breadthLine(null)).toBe("breadth not read tonight"); expect(hindFace(null)).toBe("First night: no score yet.");
  });
});

describe("Unusual entry status and signal copy", () => {
  it("entry maturity sits above the plain, unbadged hindcast", () => {
    const html = view("unusual");
    const status = html.match(/<div class="tn-entry-status">([\s\S]*?)<\/div>/)?.[1] ?? "";
    const hind = html.match(/<div class="tn-hind"[^>]*>([\s\S]*?)<\/div>/)?.[1] ?? "";
    expect(faceText(status)).toContain("Unusual buying as an entry: Not working now · watch only");
    expect(faceText(hind)).toContain("Yesterday's list:");
    expect(hind).not.toContain("tn-mt");
    expect(html.indexOf('class="tn-entry-status"')).toBeLessThan(html.indexOf('class="tn-hind"'));
  });
  it("missing maturity is being tested", () => {
    expect(faceText(view("unusual", tonightData({ dr: null })))).toContain("Unusual buying as an entry: Being tested · watch only");
  });
  for (const [id, words] of [["T1B_NAV_FIX_POST_RMS_SWEEP", "quiet recovery after a sweep lower"], ["FUTURE_SIGNAL_UNKNOWN", "signal being tested"]] as const) it(`keeps ${id} in hover only`, () => {
    const html = view("unusual", tonightData({ P: presence(1, { rows: [presRow(0, { microTells: [id] })] }) }));
    expect(faceText(html)).toContain(words);
    expect(faceText(html)).not.toContain(id);
    expect(html).toContain(`(${id})`);
  });
});

describe("TONIGHT manifest, load and the blue law", () => {
  const ids = (step: StepId) => dataEls(view(step));
  it("renders the manifest elements of each step with their data-el ids", () => {
    expect(ids("weather")).toEqual(expect.arrayContaining(["T-SPINE", "T-ANS", "T-W-GAUGE", "T-W-BRAKE", "T-COUNT", "T-NEXT"]));
    expect(ids("unusual")).toEqual(expect.arrayContaining(["T-SPINE", "T-ANS", "T-U-HIND", "T-U-ROWS", "T-U-ROWS.row", "T-U-MORE", "T-COUNT", "T-NEXT"]));
    expect(ids("mylist")).toEqual(expect.arrayContaining(["T-L-ROWS", "T-L-ROWS.row", "T-L-ORD"]));
    expect(ids("holdings")).toEqual(expect.arrayContaining(["T-H-ROWS"]));
    expect(ids("done")).toEqual(expect.arrayContaining(["T-DONE"]));
  });
  it("load stays within 14 data-el nodes on every step (the mast and the honesty line are separate)", () => { for (const s of STEPS) expect(ids(s).length).toBeLessThanOrEqual(14); });
  it("Next is rendered in every step", () => { for (const s of STEPS) expect(ids(s)).toContain("T-NEXT"); });
  it("at most 5 list rows, at most 5 FLASH-3", () => {
    const h = view("unusual", tonightData({ P: presence(30), dr: null }));
    expect([...h.matchAll(/data-el="T-U-ROWS\.row"/g)].length).toBeLessThanOrEqual(5);
    expect([...h.matchAll(/data-att="3"/g)].length).toBeLessThanOrEqual(5);
  });
  it("zero data blue: no data-act anywhere, whatever the decision record says today", () => { for (const s of STEPS) expect(view(s)).not.toContain("data-act"); });
  it("stale presence demotes every FLASH to CONTEXT", () => {
    const fresh = view("unusual"), stale = view("unusual", tonightData({ F: freshness("2026-10-30") }));
    expect(fresh).toMatch(/data-att="3"/); expect(stale).not.toMatch(/data-att="[23]"/); expect(faceText(stale)).toContain("Showing 28 Oct; latest trading day 30 Oct.");
  });
  it("the quiet day (E3) says so, with the checked count, and is not a blank panel", () => {
    const t = faceText(view("unusual", tonightData({ P: presence(0) })));
    expect(t).toContain("Quiet day: nothing unusual. Done in one step."); expect(t).toContain("Quiet: nothing crossed its usual today (checked 1,443 of 1,540).");
  });
  it("a failed presence.json shows the amber E1 line, not an empty list", () => {
    const h = view("unusual", tonightData({ P: null, presenceFailed: true }));
    expect(faceText(h)).toContain("did not run (presence.json). Showing nothing rather than old names."); expect(h).toContain('data-calm="E1"');
  });
  it("my list: empty state, pins, and the orders line that never reads blank", () => {
    expect(faceText(view("mylist", tonightData({ pins: [] })))).toContain("Nothing pinned. Press p on any row.");
    const t = faceText(view("mylist")); expect(t).toContain("2 of 5 pinned"); expect(t).toContain("Orders to place tomorrow: 0 · nothing pinned is proven yet"); expect(t).toContain("wrong if < ₹499.45");
  });
  it("holdings: nothing on file is a calm line with the how-to", () => {
    expect(faceText(view("holdings"))).toContain("You hold nothing on file. Add holdings: import a Zerodha CSV or log in to Dhan");
  });
  it("trade count reads positions_copilot, and says so when the log is not current", () => {
    expect(faceText(view("weather"))).toContain("trades today 0 / 3");
    expect(faceText(view("weather", tonightData({ F: freshness("2026-10-30") })))).toContain("trade log not read");
  });
});

describe("COMMAND face: Presence list on DecisionRow (section 4.2)", () => {
  const P = presence(12);
  const panel = (extra: Partial<Parameters<typeof PresencePanel>[0]> = {}) =>
    renderToStaticMarkup(<PresencePanel P={P} replay={null} failed={false} onOpen={noop} drFor={(s) => (s === "STOCK0" ? drRow("STOCK0") : undefined)} stale={false} expected="28 Oct" {...extra} />);
  it("no banned code on the face of the panel, the band or the empty states", () => {
    const band = renderToStaticMarkup(<TopBand regime={{ state: "STRIKE", daysSinceFlush: 2, breadthPct: 23.5 }} brake={{ active: true, strikeMultiplier: 0.5 }} />);
    for (const h of [panel(), band, panel({ P: presence(0) }), panel({ P: null, failed: true }), panel({ stale: true })]) expect(scanFace(faceText(h))).toEqual([]);
  });
  it("each row has at most 6 parts and the manifest ids", () => {
    const h = panel(); const rows = h.split('data-el="C-PR.row"').slice(1);
    expect(rows.length).toBeGreaterThan(0); expect(rows.length).toBeLessThanOrEqual(7);
    for (const r of rows) expect((r.split('class="dr-go"')[0]!.match(/data-part=/g) ?? []).length).toBeLessThanOrEqual(6);
    expect(dataEls(h)).toEqual(expect.arrayContaining(["C-PH", "C-PR", "C-PM"]));
  });
  it("FLASH-3 stays at 5 or fewer, no '+N' chip counters, no dates in the header, verbs within Watch / Avoid for now / Ready to buy", () => {
    const h = panel(); expect([...h.matchAll(/data-att="3"/g)].length).toBeLessThanOrEqual(5);
    expect(faceText(h)).not.toMatch(/\+\d+ (?:chips?|flags?)/); expect(h).not.toContain("data-act");
    const calls = [...h.matchAll(/class="dr-call[^"]*" data-part="call">([^<]*)</g)].map((m) => m[1]!);
    for (const c of calls) expect(c).toMatch(/^(WATCH|AVOID|BUY|READY, UNTESTED)/);
  });
  it("a stale file shows the amber line and no FLASH", () => { const h = panel({ stale: true }); expect(h).not.toMatch(/data-att="[23]"/); });
  it("an empty file is E3 with the checked count; a missing file is E1", () => {
    expect(faceText(panel({ P: presence(0) }))).toContain("checked 1,443 of 1,540"); expect(panel({ P: null, failed: true })).toContain('data-calm="E1"');
  });
  it("the decision record's lifecycle drives the call word", () => { expect(faceText(panel())).toContain("WATCH"); });
});

describe("fixtures sanity", () => { it("presRow builds ten flags", () => { expect(presRow(0).exceptions.length).toBe(7); expect(drLoad([]).kind).toBe("degraded"); expect(noPositions.positions).toEqual([]); }); });
