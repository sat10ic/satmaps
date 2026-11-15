/* lib/freshData: the one loader for the seven payloads with a fresh cloud copy (16 Nov 2026). Fetch is mocked per case. */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as FD from "./freshData";

type Files = Record<string, unknown>;
const mockFetch = (files: Files) => vi.fn(async (url: string) => {
  const k = url.replace(/^\//, ""); if (!(k in files)) return { ok: true, text: async () => "<!doctype html><html></html>" } as unknown as Response; // dev server: index.html, 200
  return { ok: true, text: async () => JSON.stringify(files[k]) } as unknown as Response;
});
const setLook = (look: string | null) => { (globalThis as { document?: unknown }).document = look == null ? undefined : { documentElement: { dataset: { look } } }; };
const RS = { lenses: {}, history: {} };
const DD = { "data/data_dates.json": { prices: "2026-11-13", files: { "cluster_radar.json": "2026-11-08", "footprint/": "2026-11-08" } } };

describe("freshData", () => {
  beforeEach(() => { FD.resetFreshCache(); });
  afterEach(() => { vi.unstubAllGlobals(); setLook(null); });
  it("dateIn / staleIn / freshKey on any shape", () => {
    expect(FD.dateIn(null)).toBeNull(); expect(FD.dateIn({ meta: { session: "2026-11-13" } })).toBe("2026-11-13"); expect(FD.dateIn({ latestSession: "2026-11-13" })).toBe("2026-11-13");
    expect(FD.dateIn({ _meta: { as_of: "2026-11-13" }, session: "2026-11-08" })).toBe("2026-11-13");
    expect(FD.staleIn({ _cloud: { inputs_stale: [{ id: "a", as_of: "2026-11-08", part: "p" }, null, "x"] }, _meta: { inputs_stale: "no" } })).toEqual([{ id: "a", as_of: "2026-11-08", part: "p" }]);
    expect(FD.freshKey("cluster_radar.json")).toBe("cluster_radar.json"); expect(FD.freshKey("footprint/ABC.json")).toBe("footprint/"); expect(FD.freshKey("presence.json")).toBeNull();
  });
  it("clean look, fresh copy newer: reads the fresh copy with its date and stale inputs", async () => {
    setLook("clean"); vi.stubGlobal("fetch", mockFetch({ ...DD, "data_fresh/cluster_radar.json": { ...RS, meta: { session: "2026-11-13" }, _cloud: { inputs_stale: [{ id: "seed", as_of: "2026-11-08", part: "x" }] } }, "data/cluster_radar.json": { meta: { session: "2026-11-08" } } }));
    const p = await FD.pickData("cluster_radar.json");
    expect(p.src).toBe("fresh"); expect(p.date).toBe("2026-11-13"); expect(p.stale.map((s) => s.id)).toEqual(["seed"]);
  });
  it("clean look, folder absent (index.html answer): reads the nightly file", async () => {
    setLook("clean"); vi.stubGlobal("fetch", mockFetch({ ...DD, "data/cluster_radar.json": { meta: { session: "2026-11-08" } } }));
    const p = await FD.pickData("cluster_radar.json"); expect(p.src).toBe("nightly"); expect(p.date).toBe("2026-11-08");
  });
  it("clean look, fresh copy not newer: reads the nightly file", async () => {
    setLook("clean"); vi.stubGlobal("fetch", mockFetch({ ...DD, "data_fresh/cluster_radar.json": { ...RS, meta: { session: "2026-11-08" } }, "data/cluster_radar.json": { ...RS, meta: { session: "2026-11-08" }, n: 1 } }));
    const p = await FD.pickData("cluster_radar.json"); expect(p.src).toBe("nightly"); expect((p.doc as { n?: number }).n).toBe(1);
  });
  it("classic look: always the nightly file", async () => {
    const f = mockFetch({ ...DD, "data_fresh/cluster_radar.json": { ...RS, meta: { session: "2026-11-13" } }, "data/cluster_radar.json": { ...RS, meta: { session: "2026-11-08" } }, "data_fresh/footprint/_index.json": { session: "2026-11-13", stocks: {} }, "data_fresh/footprint/A.json": { session: "2026-11-13", strip: [1] } });
    setLook("classic"); vi.stubGlobal("fetch", f);
    expect((await FD.pickData("cluster_radar.json")).src).toBe("nightly");
    for (const k of FD.FRESH_FILES) await FD.pickData(k); expect((await FD.pickData("footprint/A.json")).src).toBe("nightly");
    expect(f.mock.calls.map((c) => String(c[0])).filter((u) => u.includes("data_fresh"))).toEqual([]);
  });
  it("footprint folder: decided from _index.json; a stock missing from the fresh folder falls back to the nightly file", async () => {
    setLook("clean"); vi.stubGlobal("fetch", mockFetch({ ...DD, "data_fresh/footprint/_index.json": { session: "2026-11-13", stocks: {} }, "data_fresh/footprint/A.json": { session: "2026-11-13", strip: [1] }, "data/footprint/B.json": { session: "2026-11-08", strip: [2] } }));
    expect((await FD.pickData("footprint/A.json")).src).toBe("fresh"); expect((await FD.pickData("footprint/B.json")).src).toBe("nightly");
    expect((await FD.pickData("footprint/")).date).toBe("2026-11-13");
  });
  it("malformed fresh file (not JSON, no date, or a different schema): reads the nightly file", async () => {
    const night = { ...RS, meta: { session: "2026-11-08" }, n: 7 };
    for (const bad of ["{not json", { ...RS }, { meta: { session: "2026-11-13" } }, { meta: { session: "2026-11-13" }, lenses: [], history: {} }, [1, 2]]) {
      FD.resetFreshCache(); setLook("clean");
      vi.stubGlobal("fetch", vi.fn(async (url: string) => ({ ok: true, text: async () => (url.includes("data_fresh") ? (typeof bad === "string" ? bad : JSON.stringify(bad)) : JSON.stringify(url.includes("data_dates") ? DD["data/data_dates.json"] : night)) }) as unknown as Response));
      const p = await FD.pickData("cluster_radar.json"); expect(p.src).toBe("nightly"); expect((p.doc as { n?: number }).n).toBe(7);
    }
  });
  it("every fresh payload is checked against the keys its readers use", () => {
    expect(FD.shapeOk("member_history.json", { dates: [], members: {} })).toBe(true); expect(FD.shapeOk("member_history.json", { dates: [] })).toBe(false);
    expect(FD.shapeOk("rs_quality.json", { stocks: {} })).toBe(true); expect(FD.shapeOk("rs_quality.json", { stocks: [] })).toBe(false);
    expect(FD.shapeOk("features.json", { stocks: {} })).toBe(true); expect(FD.shapeOk("kalman.json", { symbols: [], cols: {} })).toBe(true); expect(FD.shapeOk("kalman.json", { symbols: {} , cols: {} })).toBe(false);
    expect(FD.shapeOk("alerts.json", { events: [] })).toBe(true); expect(FD.shapeOk("alerts.json", { events: {} })).toBe(false);
    expect(FD.shapeOk("footprint/_index.json", { stocks: {} })).toBe(true); expect(FD.shapeOk("footprint/X.json", { strip: [] })).toBe(true); expect(FD.shapeOk("footprint/X.json", { strip: null })).toBe(false);
    expect(FD.shapeOk("cluster_radar.json", null)).toBe(false); expect(FD.shapeOk("cluster_radar.json", [])).toBe(false);
  });
  it("fresh footprint index with a different schema, or a fresh stock file with no strip: the nightly folder / file", async () => {
    setLook("clean"); vi.stubGlobal("fetch", mockFetch({ ...DD, "data_fresh/footprint/_index.json": { session: "2026-11-13" }, "data_fresh/footprint/A.json": { session: "2026-11-13", strip: [1] }, "data/footprint/A.json": { session: "2026-11-08", strip: [2] } }));
    expect((await FD.pickData("footprint/A.json")).src).toBe("nightly"); expect((await FD.pickData("footprint/")).src).toBe("nightly");
    FD.resetFreshCache();
    vi.stubGlobal("fetch", mockFetch({ ...DD, "data_fresh/footprint/_index.json": { session: "2026-11-13", stocks: {} }, "data_fresh/footprint/A.json": { session: "2026-11-13" }, "data/footprint/A.json": { session: "2026-11-08", strip: [2] } }));
    const p = await FD.pickData("footprint/A.json"); expect(p.src).toBe("nightly"); expect((p.doc as { strip: number[] }).strip).toEqual([2]);
  });
  it("nightly date missing from data_dates.json: compares with the nightly file's own date (older fresh copy loses)", async () => {
    setLook("clean"); vi.stubGlobal("fetch", mockFetch({ "data/data_dates.json": { files: {} }, "data_fresh/alerts.json": { events: [], latestSession: "2026-11-07" }, "data/alerts.json": { events: [1], latestSession: "2026-11-08" } }));
    const p = await FD.pickData("alerts.json"); expect(p.src).toBe("nightly"); expect(p.date).toBe("2026-11-08"); expect((p.doc as { events: number[] }).events).toEqual([1]);
  });
  it("one decision per payload per page: every reader gets the same copy (no mixed fresh / nightly state)", async () => {
    setLook("clean"); const f = mockFetch({ ...DD, "data_fresh/cluster_radar.json": { ...RS, meta: { session: "2026-11-13" } }, "data/cluster_radar.json": { ...RS, meta: { session: "2026-11-08" } } }); vi.stubGlobal("fetch", f);
    const [a, b] = await Promise.all([FD.pickData("cluster_radar.json"), FD.pickData("cluster_radar.json")]); const c = await FD.loadData("cluster_radar.json");
    expect(a).toBe(b); expect(c).toBe(a.doc); expect(f.mock.calls.filter((x) => String(x[0]).endsWith("cluster_radar.json")).length).toBe(1);
  });
  it("no fetch at all (server render): nightly, null document, never throws", async () => {
    setLook("clean"); vi.stubGlobal("fetch", undefined);
    const p = await FD.pickData("alerts.json"); expect(p.doc).toBeNull();
  });
});
