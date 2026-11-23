/* Broker tradebook CSV, read in the browser only (spec 6.3). Nothing is hard-coded to one broker: the owner maps the columns once and the
   mapping is saved under the header's signature, so the same file layout skips the mapping step next time. */
import type { DateFmt, FieldKey, Fill, Mapping, Side } from "./model";

export const MAX_BYTES = 5 * 1024 * 1024;
export const REQUIRED: FieldKey[] = ["symbol", "side", "qty", "price", "date"];
export const OPTIONAL: FieldKey[] = ["time", "trade_id", "order_id", "exchange", "product"];
export const FIELD_LABEL: Record<FieldKey, string> = { symbol: "Symbol", side: "Buy or sell", qty: "Quantity", price: "Price", date: "Trade date", time: "Trade time", trade_id: "Trade id", order_id: "Order id", exchange: "Exchange", product: "Product" };

export interface CsvRow { line: number; cells: string[] }
/** RFC 4180 reader: quoted fields (commas, quotes "" and line breaks inside), a byte-order mark, CRLF or LF. Each record keeps the line it starts on. */
export function parseCsv(text: string): CsvRow[] {
  const s = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  const rows: CsvRow[] = []; let cells: string[] = [], cell = "", q = false, line = 1, start = 1, any = false;
  const end = () => { cells.push(cell); if (cells.length > 1 || cells[0]!.trim() !== "") rows.push({ line: start, cells }); cells = []; cell = ""; any = false; };
  for (let i = 0; i < s.length; i++) {
    const ch = s[i]!;
    if (q) { if (ch === '"') { if (s[i + 1] === '"') { cell += '"'; i++; } else q = false; } else { if (ch === "\n") line++; cell += ch; } continue; }
    if (ch === '"' && cell === "") { q = true; any = true; }
    else if (ch === ",") { cells.push(cell); cell = ""; any = true; }
    else if (ch === "\r") { if (s[i + 1] === "\n") i++; end(); line++; start = line; }
    else if (ch === "\n") { end(); line++; start = line; }
    else { cell += ch; any = true; }
  }
  if (any || cell !== "" || cells.length) end();
  return rows;
}

/** FNV-1a, 32-bit, as 8 hex characters (twice, seeded differently, for 16) */
export function hash(s: string): string {
  const h = (seed: number) => { let x = seed >>> 0; for (let i = 0; i < s.length; i++) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619) >>> 0; } return x.toString(16).padStart(8, "0"); };
  return h(2166136261) + h(0x9747b28c);
}
/** the header's signature: lower-cased, trimmed names joined in order, hashed */
export const signature = (header: string[]) => hash(header.map((h) => h.trim().toLowerCase()).join("|"));

const NAMES: Record<FieldKey, RegExp> = {
  symbol: /^(symbol|scrip|instrument|trading ?symbol|tradingsymbol|security|stock|scrip ?name|name)$/,
  side: /^(side|buy\/?sell|b\/?s|transaction ?type|trade ?type|type|action)$/,
  qty: /^(qty|quantity|traded ?qty|trade ?qty|filled ?qty|shares|no\.? of shares)$/,
  price: /^(price|trade ?price|traded ?price|avg\.? ?price|average ?price|rate|exec(uted)? ?price)$/,
  date: /^(date|trade ?date|order ?date|execution ?date|traded ?on|trade ?time ?stamp|time ?stamp|datetime)$/,
  time: /^(time|trade ?time|execution ?time|order ?time|exch(ange)? ?time)$/,
  trade_id: /^((exch(ange)? )?trade ?(id|no\.?|number)|fill ?id)$/,
  order_id: /^(order ?id|order ?no\.?|order ?number|exchange ?order ?id)$/,
  exchange: /^(exchange|exch|segment|exchange ?segment)$/,
  product: /^(product|product ?type|order ?product)$/,
};
/** likely columns from common names; the owner confirms every one on the mapping step */
export function guessColumns(header: string[]): Partial<Record<FieldKey, number>> {
  const out: Partial<Record<FieldKey, number>> = {}, taken = new Set<number>(), norm = header.map((h) => h.trim().toLowerCase().replace(/[_\s]+/g, " ").replace(/\s*\(.*\)$/, ""));
  for (const k of [...REQUIRED, ...OPTIONAL]) { const i = norm.findIndex((h, j) => !taken.has(j) && NAMES[k].test(h)); if (i >= 0) { out[k] = i; taken.add(i); } }
  return out;
}

const SIDE_DEFAULT: Record<string, Side> = { b: "BUY", buy: "BUY", bought: "BUY", s: "SELL", sell: "SELL", sold: "SELL" };
/** the side values in the file, with the default reading of each (null = the owner must assign it) */
export function sideValues(rows: CsvRow[], col: number): { value: string; side: Side | null; n: number }[] {
  const m = new Map<string, number>(); for (const r of rows) { const v = (r.cells[col] ?? "").trim(); if (v) m.set(v, (m.get(v) ?? 0) + 1); }
  return [...m.entries()].map(([value, n]) => ({ value, n, side: SIDE_DEFAULT[value.toLowerCase()] ?? null }));
}

const MONS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
const iso = (y: number, m: number, d: number) => {
  if (y < 100) y += 2000; if (!(m >= 1 && m <= 12 && d >= 1 && d <= 31 && y >= 1990 && y <= 2100)) return null;
  const dt = new Date(Date.UTC(y, m - 1, d)); if (dt.getUTCMonth() !== m - 1) return null;
  return `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
};
export const DATE_FMTS: { id: DateFmt; label: string }[] = [{ id: "dmy", label: "day-month-year (23-11-2026)" }, { id: "mdy", label: "month-day-year (11-23-2026)" }, { id: "ymd", label: "year-month-day (2026-11-23)" }, { id: "dmony", label: "day-name of month-year (23-Nov-2026)" }];
/** the date part of a cell in one format -> "YYYY-MM-DD", else null. A time after the date (space or T) is ignored here (timeIn reads it). */
export function parseDate(cell: string, fmt: DateFmt): string | null {
  const s = cell.trim().split(/[\sT]+/)[0] ?? "";
  if (fmt === "dmony") { const m = /^(\d{1,2})[-/. ]([A-Za-z]{3})[A-Za-z]*[-/. ](\d{2,4})$/.exec(s); if (!m) return null; const mo = MONS.indexOf(m[2]!.toLowerCase()); return mo < 0 ? null : iso(+m[3]!, mo + 1, +m[1]!); }
  const m = /^(\d{1,4})[-/.](\d{1,2})[-/.](\d{1,4})$/.exec(s); if (!m) return null;
  const [a, b, c] = [+m[1]!, +m[2]!, +m[3]!];
  if (fmt === "ymd") return m[1]!.length === 4 ? iso(a, b, c) : null;
  if (m[3]!.length < 2 || m[1]!.length > 2) return null;
  return fmt === "dmy" ? iso(c, b, a) : iso(c, a, b);
}
/** formats every non-empty value fits; "ambiguous" when every value fits both day-month and month-day (the owner must choose) */
export function dateFormatsFor(values: string[]): { fits: DateFmt[]; ambiguous: boolean } {
  const vs = values.map((v) => v.trim()).filter(Boolean);
  const fits = DATE_FMTS.map((f) => f.id).filter((f) => vs.length > 0 && vs.every((v) => parseDate(v, f) != null));
  return { fits, ambiguous: fits.includes("dmy") && fits.includes("mdy") && vs.some((v) => parseDate(v, "dmy") !== parseDate(v, "mdy")) };
}
/** "HH:MM[:SS][ AM|PM]" anywhere in a cell -> "HH:MM:SS", else null */
export function timeIn(cell: string): string | null {
  const m = /(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp][Mm])?/.exec(cell); if (!m) return null;
  let h = +m[1]!; const ap = m[4]?.toLowerCase(); if (ap === "pm" && h < 12) h += 12; if (ap === "am" && h === 12) h = 0;
  if (h > 23 || +m[2]! > 59) return null;
  return `${String(h).padStart(2, "0")}:${m[2]}:${(m[3] ?? "00").padStart(2, "0")}`;
}
/** upper case; NSE:/BSE: prefixes and -EQ/-BE suffixes dropped */
export const cleanSymbol = (s: string) => s.trim().toUpperCase().replace(/^(NSE|BSE)\s*:\s*/, "").replace(/[-\s](EQ|BE)$/, "").trim();
const num = (s: string) => { const t = s.replace(/[₹,\s]/g, "").replace(/^Rs\.?/i, ""); return t === "" ? NaN : Number(t); };

export interface ReadResult { fills: Fill[]; dup: number; bad: { line: number; reason: string }[]; rows: number }
/** the data rows through a mapping: new fills (ids not on file), how many were already on file, and every row not read with its line and reason */
export function readFills(rows: CsvRow[], map: Mapping, have: Set<string>, now: string): ReadResult {
  const c = map.cols, out: Fill[] = [], bad: ReadResult["bad"] = [], seen = new Map<string, number>(); let dup = 0;
  const get = (r: CsvRow, k: FieldKey) => (c[k] == null ? "" : (r.cells[c[k]!] ?? "").trim());
  for (const r of rows) {
    const symRaw = get(r, "symbol"), sideRaw = get(r, "side"), q = num(get(r, "qty")), p = num(get(r, "price")), dRaw = get(r, "date");
    const why = !symRaw ? "symbol is empty" : !sideRaw ? "buy or sell is empty" : map.sides[sideRaw] == null ? `"${sideRaw}" is not mapped to buy or sell` : get(r, "qty") === "" ? "quantity is empty" : !(q > 0) || !Number.isInteger(q) ? "quantity is not a whole number above 0" : get(r, "price") === "" ? "price is empty" : !(p > 0) ? "price is not a number above 0" : !dRaw ? "trade date is empty" : parseDate(dRaw, map.date_format) == null ? `trade date "${dRaw}" does not fit the date format` : null;
    if (why) { bad.push({ line: r.line, reason: why }); continue; }
    const date = parseDate(dRaw, map.date_format)!, time = (c.time != null ? timeIn(get(r, "time")) : null) ?? timeIn(dRaw.replace(/^\S+/, ""));
    const sym = cleanSymbol(symRaw), side = map.sides[sideRaw]!, exRaw = get(r, "exchange").toUpperCase();
    const tid = get(r, "trade_id");
    let id: string;
    if (tid) id = `t:${tid}`;
    else {
      /* no trade id: a hash of the fill plus its repeat number among identical rows in this file, so two real identical fills stay two and a re-import adds none */
      const base = [date, time ?? "", sym, side, q, p].join("|"), n = (seen.get(base) ?? 0) + 1; seen.set(base, n); id = `h:${hash(`${base}#${n}`)}`;
    }
    if (have.has(id) || out.some((f) => f.fill_id === id)) { dup++; continue; }
    out.push({ fill_id: id, symbol: sym, exchange: /BSE/.test(exRaw) ? "BSE" : "NSE", side, qty: q, price: p, traded_at: time ? `${date}T${time}` : date,
      order_id: get(r, "order_id") || null, product: get(r, "product") || null, source: `csv:${map.name}`, imported_at: now, updated_at: now });
  }
  return { fills: out, dup, bad, rows: rows.length };
}
/** one fill typed by hand, with the same checks as a CSV row */
export function handFill(v: { symbol: string; side: string; qty: string; price: string; date: string; time: string; exchange: string }, have: Set<string>, now: string): { fill?: Fill; problem?: string } {
  const sym = cleanSymbol(v.symbol), q = num(v.qty), p = num(v.price), d = parseDate(v.date, "ymd"), t = v.time ? timeIn(v.time) : null;
  if (!sym) return { problem: "Symbol is empty." }; if (v.side !== "BUY" && v.side !== "SELL") return { problem: "Pick buy or sell." };
  if (!(q > 0) || !Number.isInteger(q)) return { problem: "Quantity must be a whole number above 0." }; if (!(p > 0)) return { problem: "Price must be above 0." };
  if (!d) return { problem: "Date must be a real date (YYYY-MM-DD)." }; if (v.time && !t) return { problem: "Time must look like 09:32." };
  const base = [d, t ?? "", sym, v.side, q, p].join("|"); let n = 1, id = `m:${hash(`${base}#${n}`)}`; while (have.has(id)) { n++; id = `m:${hash(`${base}#${n}`)}`; }
  return { fill: { fill_id: id, symbol: sym, exchange: v.exchange === "BSE" ? "BSE" : "NSE", side: v.side, qty: q, price: p, traded_at: t ? `${d}T${t}` : d, order_id: null, product: null, source: "manual", imported_at: now, updated_at: now } };
}
