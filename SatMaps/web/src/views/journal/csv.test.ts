/* Broker CSV import (spec 6.3): quotes, byte-order mark, CRLF, ambiguous dates, side maps, repeat-number ids, re-import adds 0, bad rows listed.
   The files here are invented (sample/dhan_like_sample.csv has made-up headers). */
import { describe, expect, it } from "vitest";
import { cleanSymbol, dateFormatsFor, guessColumns, handFill, parseCsv, parseDate, readFills, sideValues, signature, timeIn } from "./csv";
import type { Mapping } from "./model";

const nodeFs = "node:fs", nodeUrl = "node:url";
const { readFileSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (p: string, enc: "utf8") => string };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const SAMPLE = readFileSync(fileURLToPath(new URL("./sample/dhan_like_sample.csv", import.meta.url)), "utf8");

describe("parseCsv", () => {
  it("reads a byte-order mark, CRLF, quoted commas, doubled quotes and a line break inside quotes; keeps each record's first line", () => {
    const rows = parseCsv('﻿a,b,c\r\n"1,5","say ""hi""",x\r\n"two\nlines",y,z\r\n\r\nlast,,\n');
    expect(rows.map((r) => r.cells)).toEqual([["a", "b", "c"], ["1,5", 'say "hi"', "x"], ["two\nlines", "y", "z"], ["last", "", ""]]);
    expect(rows.map((r) => r.line)).toEqual([1, 2, 3, 6]);
  });
  it("the header signature ignores case and spaces around names, not their order", () => {
    expect(signature([" Trade Date", "QTY "])).toBe(signature(["trade date", "qty"])); expect(signature(["qty", "trade date"])).not.toBe(signature(["trade date", "qty"]));
  });
});

describe("column mapping", () => {
  const rows = parseCsv(SAMPLE), header = rows[0]!.cells, data = rows.slice(1);
  it("pre-selects likely columns from common names (the owner confirms them)", () => {
    expect(guessColumns(header)).toEqual({ date: 0, time: 1, symbol: 2, side: 3, qty: 4, price: 5, trade_id: 6, order_id: 7, exchange: 8, product: 9 });
  });
  it("side values: B / BUY / S / SELL read by default; an unknown value waits for the owner", () => {
    expect(sideValues(data, 3).map((v) => [v.value, v.side])).toEqual([["B", "BUY"], ["BUY", "BUY"], ["S", "SELL"], ["SELL", "SELL"]]);
    expect(sideValues([{ line: 2, cells: ["Purchase"] }], 0)[0]!.side).toBeNull();
  });
  it("dates: when every value fits day-month and month-day differently, the owner must choose; 23-11 fits only day-month", () => {
    expect(dateFormatsFor(["03-11-2026", "05-11-2026"])).toEqual({ fits: ["dmy", "mdy"], ambiguous: true });
    expect(dateFormatsFor(["03-11-2026", "23-11-2026"])).toEqual({ fits: ["dmy"], ambiguous: false });
    expect(dateFormatsFor(["2026-11-03"]).fits).toEqual(["ymd"]); expect(parseDate("03-Nov-2026 10:15", "dmony")).toBe("2026-11-03");
    expect(parseDate("03-11-2026", "mdy")).toBe("2026-03-11"); expect(parseDate("31-02-2026", "dmy")).toBeNull();
    expect(timeIn("2026-11-03 3:05 PM")).toBe("15:05:00"); expect(timeIn("09:41:12")).toBe("09:41:12");
  });
  it("symbols cleaned: upper case, NSE:/BSE: prefixes and -EQ/-BE suffixes dropped", () => {
    expect(["NSE:GLENMARK-EQ", " pnb ", "BSE:ABC-BE", "XYZ EQ"].map(cleanSymbol)).toEqual(["GLENMARK", "PNB", "ABC", "XYZ"]);
  });
  const map: Mapping = { name: "Sample broker file", signature: signature(header), cols: guessColumns(header), sides: { B: "BUY", BUY: "BUY", S: "SELL", SELL: "SELL" }, date_format: "dmy" };
  it("reads the sample: 4 fills, the bad row listed with its line and reason; re-import adds 0", () => {
    const r = readFills(data, map, new Set(), "2026-11-23T20:00:00");
    expect(r.fills.map((f) => [f.symbol, f.side, f.qty, f.price, f.traded_at, f.fill_id])).toEqual([
      ["GLENMARK", "BUY", 30, 2412.5, "2026-11-03T09:41:12", "t:SAMPLE-T-0001"], ["PNB", "BUY", 500, 130.2, "2026-11-03T10:15:00", "t:SAMPLE-T-0002"],
      ["GLENMARK", "SELL", 30, 2480, "2026-11-05T14:48:00", "t:SAMPLE-T-0003"], ["PNB", "SELL", 500, 131.05, "2026-11-06T11:02:30", "t:SAMPLE-T-0004"]]);
    expect(r.bad).toEqual([{ line: 6, reason: "quantity is empty" }]);
    const again = readFills(data, map, new Set(r.fills.map((f) => f.fill_id)), "x"); expect(again.fills).toHaveLength(0); expect(again.dup).toBe(4);
  });
  it("no trade id: two identical rows stay two fills (repeat numbers), and a re-import of the same file adds none", () => {
    const m2: Mapping = { ...map, cols: { symbol: 0, side: 1, qty: 2, price: 3, date: 4 } };
    const rows2 = parseCsv("s,side,q,p,d\nAAA,B,10,100,03-11-2026\nAAA,B,10,100,03-11-2026\nAAA,X,10,100,03-11-2026\nAAA,B,10,,03-11-2026\nAAA,B,10,100,31-31-2026\n").slice(1);
    const r = readFills(rows2, m2, new Set(), "x"); expect(r.fills).toHaveLength(2); expect(r.fills[0]!.fill_id).not.toBe(r.fills[1]!.fill_id);
    expect(r.bad).toEqual([{ line: 4, reason: '"X" is not mapped to buy or sell' }, { line: 5, reason: "price is empty" }, { line: 6, reason: 'trade date "31-31-2026" does not fit the date format' }]);
    expect(readFills(rows2, m2, new Set(r.fills.map((f) => f.fill_id)), "x").fills).toHaveLength(0);
  });
  it("by hand: the same checks, and a repeat gets a new id", () => {
    const v = { symbol: "nse:abc-eq", side: "BUY", qty: "10", price: "99.5", date: "2026-11-03", time: "09:30", exchange: "NSE" };
    const a = handFill(v, new Set(), "x"); expect(a.fill!.symbol).toBe("ABC"); expect(a.fill!.traded_at).toBe("2026-11-03T09:30:00");
    expect(handFill(v, new Set([a.fill!.fill_id]), "x").fill!.fill_id).not.toBe(a.fill!.fill_id);
    expect(handFill({ ...v, qty: "1.5" }, new Set(), "x").problem).toMatch(/whole number/);
  });
});
