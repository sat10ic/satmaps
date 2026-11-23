/* The drawers of "Your trades against your plan" (spec 4.3): write a plan, add fills (broker CSV with a saved column mapping, or by hand),
   one trade's plan and fills, the tray of unmatched fills, and settings. They open over the face; nothing here makes a network request
   except the static GET of tonight's poly_read.json for "Fill from tonight's plan". */
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { loadJson } from "@/lib/fileMeta";
import { DATE_FMTS, FIELD_LABEL, MAX_BYTES, OPTIONAL, REQUIRED, dateFormatsFor, guessColumns, handFill, parseCsv, parseDate, readFills, sideValues, signature, type CsvRow, type ReadResult } from "./csv";
import { DEFAULTS, dShort, inr, planProblems, riskOf, sizeByRule, type Analysis, type DateFmt, type EntryKind, type FieldKey, type Fill, type Journal, type Mapping, type Plan, type Settings, type Side, type ToolPlan, type Trade } from "./model";
import { newId, stamp } from "./store";

export function Drawer({ el, title, onClose, children }: { el: string; title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLElement>(null);
  useEffect(() => { const k = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); }; window.addEventListener("keydown", k); ref.current?.querySelector<HTMLElement>("input, select, button.tj-x")?.focus(); return () => window.removeEventListener("keydown", k); }, [onClose]);
  return (
    <div className="tj-scrim" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <aside ref={ref} className="tj-drawer" role="dialog" aria-modal="true" aria-label={title} data-el={el}>
        <header className="tj-dh"><h2>{title}</h2><button type="button" className="tj-x" onClick={onClose} aria-label="Close">Close</button></header>
        <div className="tj-db">{children}</div>
      </aside>
    </div>);
}
const Field = ({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) => <label className="tj-f"><span>{label}</span>{children}{hint ? <em>{hint}</em> : null}</label>;
const n = (s: string) => (s.trim() === "" ? NaN : Number(s.replace(/[,₹\s]/g, "")));
const nextSession = (today: string) => { const d = new Date(`${today}T00:00:00Z`); do d.setUTCDate(d.getUTCDate() + 1); while (d.getUTCDay() === 0 || d.getUTCDay() === 6); return d.toISOString().slice(0, 10); };

/* ---------------- TJ-PLAN-FORM ---------------- */
interface PolyRow { sym: string; playbook?: { id?: string; name?: string }; plan?: { entry_kind?: string; reference_entry?: number; trigger?: number | null; stop?: number; shares?: number; risk_rs?: number; plus3r?: number | null; status?: string } }
export function PlanForm({ settings, plan, onSave, onClose }: { settings: Settings; plan?: Plan | null; onSave: (p: Plan) => void; onClose: () => void }) {
  const today = stamp().slice(0, 10);
  const [v, setV] = useState(() => ({ symbol: plan?.symbol ?? "", plan_date: plan?.plan_date ?? nextSession(today), entry_kind: (plan?.entry_kind ?? "buy_above") as EntryKind, buy: plan ? String(plan.buy_price) : "",
    exit: plan ? String(plan.exit_price) : "", basis: plan?.exit_basis ?? "close", max: plan?.max_fill != null ? String(plan.max_fill) : "", shares: plan ? String(plan.shares) : "", lane: plan?.lane ?? "my own", reason: plan?.reason ?? "" }));
  const [tool, setTool] = useState<ToolPlan | null>(plan?.tool_plan ?? null), [problems, setProblems] = useState<string[]>([]);
  const [poly, setPoly] = useState<{ session: string; rows: PolyRow[]; lanes: string[] } | null>(null);
  useEffect(() => { let live = true; void loadJson<{ market?: { session?: string }; rows?: PolyRow[]; playbooks?: Record<string, { name?: string }> }>("poly_read.json").then((j) => { if (live && j?.rows) setPoly({ session: j.market?.session ?? "", rows: j.rows, lanes: Object.values(j.playbooks ?? {}).map((p) => p.name ?? "").filter(Boolean) }); }); return () => { live = false; }; }, []);
  const set = (k: keyof typeof v) => (e: { target: { value: string } }) => setV((o) => ({ ...o, [k]: e.target.value }));
  const sym = v.symbol.trim().toUpperCase(), row = poly?.rows.find((r) => r.sym === sym && r.plan?.stop != null && r.plan.status === "plan");
  const b = n(v.buy), s = n(v.exit), sh = n(v.shares), risk = b > s && sh > 0 ? riskOf({ shares: sh, buy_price: b, exit_price: s }) : null;
  const fromTool = () => { if (!row?.plan) return; const p = row.plan, entry = p.trigger ?? p.reference_entry ?? 0;
    setV((o) => ({ ...o, entry_kind: p.entry_kind === "NEXT_OPEN" ? "next_open" : p.trigger != null ? "buy_above" : "limit", buy: String(entry), exit: String(p.stop), shares: String(p.shares ?? ""), lane: row.playbook?.name ?? o.lane }));
    setTool({ file: "poly_read.json", session: poly!.session, playbook_id: row.playbook?.id ?? "", entry, stop: p.stop!, shares: p.shares ?? 0, risk_rs: p.risk_rs ?? 0, plus3r: p.plus3r ?? null }); };
  const save = () => {
    const now = stamp(), maxf = v.max.trim() === "" ? null : n(v.max);
    const draft = { symbol: sym, buy_price: b, exit_price: s, shares: sh, max_fill: maxf, reason: v.reason };
    const pr = planProblems(draft); setProblems(pr); if (pr.length) return;
    const base: Plan = plan ? { ...plan } : { plan_id: newId("plan"), created_at: now, updated_at: now, symbol: sym, plan_date: v.plan_date, valid_sessions: settings.valid_sessions, entry_kind: v.entry_kind, buy_price: b, exit_price: s, exit_basis: v.basis as Plan["exit_basis"], max_fill: maxf, shares: sh, risk_rs: 0, lane: v.lane, reason: v.reason, tool_plan: tool, account_rs: settings.account_rs, risk_pct: settings.risk_pct, revisions: [] };
    /* once a plan exists its price fields change only by a revision (spec 6.1) */
    const revs = [...base.revisions];
    if (plan) for (const [k, nv] of [["buy_price", b], ["exit_price", s], ["max_fill", maxf], ["shares", sh]] as const) if ((plan[k] ?? null) !== nv) revs.push({ at: now, field: k, from: plan[k] ?? null, to: nv });
    onSave({ ...base, symbol: sym, plan_date: v.plan_date, entry_kind: v.entry_kind, buy_price: b, exit_price: s, exit_basis: v.basis as Plan["exit_basis"], max_fill: maxf, shares: sh, risk_rs: riskOf({ shares: sh, buy_price: b, exit_price: s }), lane: v.lane, reason: v.reason, tool_plan: tool, revisions: revs, updated_at: now });
  };
  return (
    <Drawer el="TJ-PLAN-FORM" title={plan ? `Edit the plan for ${plan.symbol}` : "Write a plan"} onClose={onClose}>
      <div className="tj-form">
        <Field label="Symbol"><input value={v.symbol} onChange={set("symbol")} autoCapitalize="characters" placeholder="e.g. GLENMARK" disabled={!!plan} /></Field>
        {row && !plan ? <button type="button" className="tj-b2" onClick={fromTool} data-el="TJ-FROM-TOOL">Fill from tonight's plan ({poly!.session ? dShort(poly!.session) : "tonight"})</button> : null}
        <Field label="Plan for" hint="the session you plan to buy in"><input type="date" value={v.plan_date} onChange={set("plan_date")} /></Field>
        <Field label="Buy kind"><select value={v.entry_kind} onChange={set("entry_kind")}><option value="buy_above">Buy above a price</option><option value="next_open">At the next open</option><option value="limit">Limit</option></select></Field>
        <Field label={v.entry_kind === "next_open" ? "Buy price (your estimate of the open)" : "Buy price"}><input inputMode="decimal" value={v.buy} onChange={set("buy")} /></Field>
        <Field label="Exit price if wrong"><input inputMode="decimal" value={v.exit} onChange={set("exit")} /></Field>
        <Field label="Exit when"><select value={v.basis} onChange={set("basis")}><option value="close">A close under it (as on Step 4)</option><option value="intraday">Any trade under it</option></select></Field>
        <Field label="Highest price you'd pay" hint="optional"><input inputMode="decimal" value={v.max} onChange={set("max")} /></Field>
        <div className="tj-f"><span>Shares</span><div className="tj-row"><input inputMode="numeric" value={v.shares} onChange={set("shares")} />
          <button type="button" className="tj-b2" disabled={!(b > s)} onClick={() => setV((o) => ({ ...o, shares: String(sizeByRule(settings.account_rs, settings.risk_pct, b, s)) }))}>Size by my rule</button></div>
          <em>floor(min({inr(settings.account_rs)} × {settings.risk_pct}% / (buy − exit), {inr(settings.account_rs)} × 25% / buy))</em></div>
        <p className="tj-ro" data-el="TJ-PLAN-RISK">Rupees at risk: <b>{risk == null ? "—" : inr(risk)}</b></p>
        <Field label="Kind of setup"><select value={v.lane} onChange={set("lane")}>{["my own", ...(poly?.lanes ?? [])].filter((x, i, a) => a.indexOf(x) === i).concat(v.lane && !["my own", ...(poly?.lanes ?? [])].includes(v.lane) ? [v.lane] : []).map((l) => <option key={l}>{l}</option>)}</select></Field>
        <Field label="Reason" hint={`${v.reason.length} of 140`}><input value={v.reason} maxLength={140} onChange={set("reason")} /></Field>
        {problems.length ? <ul className="tj-bad" role="alert">{problems.map((p) => <li key={p}>{p}</li>)}</ul> : null}
        <div className="tj-row"><button type="button" className="tj-b1" onClick={save}>Save plan</button><button type="button" className="tj-b2" onClick={onClose}>Cancel</button></div>
        <p className="tj-fine">Saved only in this browser. A plan counts once it is written before the first buy.</p>
      </div>
    </Drawer>);
}

/* ---------------- TJ-FILLS and TJ-MAP ---------------- */
export function FillsDrawer({ j, onAdd, onClose, preset }: { j: Journal; onAdd: (fills: Fill[], mapping?: Mapping) => void; onClose: () => void; preset?: Partial<Record<"symbol" | "side", string>> }) {
  const [tab, setTab] = useState<"csv" | "hand">(preset ? "hand" : "csv");
  return (
    <Drawer el="TJ-FILLS" title="Add fills" onClose={onClose}>
      <div className="dc-seg tj-tabs" role="tablist">{([["csv", "Broker file (CSV)"], ["hand", "By hand"]] as const).map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className={tab === k ? "is-on" : ""} onClick={() => setTab(k)}>{l}</button>)}</div>
      {tab === "csv" ? <CsvImport j={j} onAdd={onAdd} /> : <ByHand j={j} onAdd={onAdd} preset={preset} />}
    </Drawer>);
}
function CsvImport({ j, onAdd }: { j: Journal; onAdd: (fills: Fill[], mapping?: Mapping) => void }) {
  const [file, setFile] = useState<{ name: string; rows: CsvRow[] } | null>(null), [err, setErr] = useState<string | null>(null);
  const [map, setMap] = useState<Mapping | null>(null), [known, setKnown] = useState(false);
  const have = useMemo(() => new Set(j.fills.map((f) => f.fill_id)), [j.fills]);
  const pick = async (f: File | undefined) => {
    setErr(null); setMap(null); setFile(null); if (!f) return;
    if (f.size > MAX_BYTES) { setErr(`The file is ${(f.size / 1048576).toFixed(1)} MB; files over 5 MB are refused.`); return; }
    const rows = parseCsv(await f.text()); if (rows.length < 2) { setErr("The file has no rows under its header."); return; }
    setFile({ name: f.name, rows }); const sig = signature(rows[0]!.cells), m = j.mappings.find((x) => x.signature === sig);
    setKnown(!!m); if (m) setMap(m);
  };
  const res: ReadResult | null = file && map ? readFills(file.rows.slice(1), map, have, stamp()) : null;
  return (
    <div className="tj-form" data-el="TJ-CSV">
      <p className="tj-fine">Download the tradebook from your broker yourself and pick it here. It is read in this browser and never uploaded.</p>
      <input type="file" accept=".csv,text/csv" aria-label="Broker tradebook CSV" data-el="TJ-FILE" onChange={(e) => void pick(e.target.files?.[0])} />
      {err ? <p className="tj-bad" role="alert">{err}</p> : null}
      {file && !map ? <MapStep rows={file.rows} onDone={(m) => setMap(m)} /> : null}
      {file && map && res ? <div className="tj-preview" data-el="TJ-PREVIEW" data-new={res.fills.length} data-dup={res.dup} data-bad={res.bad.length} data-known={known ? 1 : 0}>
        {known ? <p className="tj-fine">Known layout: using your saved mapping “{map.name}”.</p> : null}
        <p><b>{res.fills.length} new fill{res.fills.length === 1 ? "" : "s"}</b>, {res.dup} already on file, {res.bad.length} row{res.bad.length === 1 ? "" : "s"} not read{res.bad[0] ? ` (line ${res.bad[0].line}: ${res.bad[0].reason})` : ""}.</p>
        {res.bad.length > 1 ? <ul className="tj-bad">{res.bad.map((b) => <li key={b.line}>Line {b.line}: {b.reason}</li>)}</ul> : null}
        <div className="tj-row"><button type="button" className="tj-b1" disabled={!res.fills.length && known} onClick={() => { onAdd(res.fills, known ? undefined : map); setFile(null); setMap(null); }}>Save {res.fills.length} fill{res.fills.length === 1 ? "" : "s"}</button>
          {!known ? <button type="button" className="tj-b2" onClick={() => setMap(null)}>Change the mapping</button> : null}</div>
      </div> : null}
    </div>);
}
export function MapStep({ rows, onDone }: { rows: CsvRow[]; onDone: (m: Mapping) => void }) {
  const header = rows[0]!.cells, data = rows.slice(1);
  const [cols, setCols] = useState<Partial<Record<FieldKey, number>>>(() => guessColumns(header)), [name, setName] = useState("My broker tradebook");
  const sv = cols.side != null ? sideValues(data, cols.side) : [];
  const [sides, setSides] = useState<Record<string, Side | "">>({});
  const sideOf = (v: string) => (sides[v] !== undefined ? sides[v] : sv.find((x) => x.value === v)?.side ?? "");
  const dates = cols.date != null ? data.map((r) => r.cells[cols.date!] ?? "") : [], fmts = dateFormatsFor(dates);
  const [fmt, setFmt] = useState<DateFmt | "">("");
  const useFmt: DateFmt | "" = fmt || (!fmts.ambiguous && fmts.fits.length ? fmts.fits[0]! : "");
  const missing = REQUIRED.filter((k) => cols[k] == null), unsided = sv.filter((x) => !sideOf(x.value));
  const ok = !missing.length && !unsided.length && !!useFmt && name.trim() !== "";
  return (
    <div className="tj-map" data-el="TJ-MAP" data-ambiguous={fmts.ambiguous ? 1 : 0}>
      <h3>Match the columns once</h3>
      <div className="tj-tablewrap"><table className="pc-table"><thead><tr>{header.map((h, i) => <th key={i}>{h}</th>)}</tr></thead><tbody>{data.slice(0, 5).map((r) => <tr key={r.line}>{header.map((_, i) => <td key={i}>{r.cells[i] ?? ""}</td>)}</tr>)}</tbody></table></div>
      <div className="tj-mapgrid">
        {[...REQUIRED, ...OPTIONAL].map((k) => <Field key={k} label={`${FIELD_LABEL[k]}${REQUIRED.includes(k) ? "" : " (optional)"}`}>
          <select value={cols[k] ?? ""} data-field={k} onChange={(e) => setCols((o) => ({ ...o, [k]: e.target.value === "" ? undefined : Number(e.target.value) }))}><option value="">—</option>{header.map((h, i) => <option key={i} value={i}>{h}</option>)}</select></Field>)}
      </div>
      {sv.length ? <div className="tj-sides"><h4>Buy or sell values</h4>{sv.map((x) => <Field key={x.value} label={`“${x.value}” (${x.n} rows)`}><select value={sideOf(x.value)} data-side={x.value} onChange={(e) => setSides((o) => ({ ...o, [x.value]: e.target.value as Side | "" }))}><option value="">—</option><option value="BUY">Buy</option><option value="SELL">Sell</option></select></Field>)}</div> : null}
      {cols.date != null ? <div className="tj-dates"><Field label={fmts.ambiguous ? "Date format (every date fits day-month and month-day: choose)" : "Date format"}>
        <select value={useFmt} data-el="TJ-DATEFMT" onChange={(e) => setFmt(e.target.value as DateFmt)}><option value="">—</option>{DATE_FMTS.map((f) => <option key={f.id} value={f.id} disabled={!fmts.fits.includes(f.id)}>{f.label}</option>)}</select></Field>
        {useFmt ? <p className="tj-fine">Read as: {dates.filter(Boolean).slice(0, 3).map((d) => `${d} → ${parseDate(d, useFmt) ?? "not a date"}`).join(" · ")}</p> : null}</div> : null}
      <Field label="Save this mapping as"><input value={name} onChange={(e) => setName(e.target.value)} /></Field>
      {missing.length ? <p className="tj-bad">Pick a column for: {missing.map((k) => FIELD_LABEL[k]).join(", ")}.</p> : null}
      <button type="button" className="tj-b1" disabled={!ok} data-el="TJ-MAP-OK" onClick={() => onDone({ name: name.trim(), signature: signature(header), cols, date_format: useFmt as DateFmt, sides: Object.fromEntries(sv.map((x) => [x.value, sideOf(x.value) as Side])) })}>Save mapping and preview</button>
    </div>);
}
function ByHand({ j, onAdd, preset }: { j: Journal; onAdd: (fills: Fill[]) => void; preset?: Partial<Record<"symbol" | "side", string>> }) {
  const [v, setV] = useState({ symbol: preset?.symbol ?? "", side: preset?.side ?? "BUY", qty: "", price: "", date: stamp().slice(0, 10), time: "", exchange: "NSE" }), [msg, setMsg] = useState<string | null>(null);
  const set = (k: keyof typeof v) => (e: { target: { value: string } }) => setV((o) => ({ ...o, [k]: e.target.value }));
  const add = () => { const r = handFill(v, new Set(j.fills.map((f) => f.fill_id)), stamp()); if (r.problem) { setMsg(r.problem); return; } onAdd([r.fill!]); setMsg(`Added: ${r.fill!.side === "BUY" ? "buy" : "sell"} ${r.fill!.qty} ${r.fill!.symbol} at ${r.fill!.price}.`); setV((o) => ({ ...o, qty: "", price: "" })); };
  return (
    <div className="tj-form" data-el="TJ-HAND">
      <Field label="Symbol"><input value={v.symbol} onChange={set("symbol")} /></Field>
      <Field label="Buy or sell"><select value={v.side} onChange={set("side")}><option value="BUY">Buy</option><option value="SELL">Sell</option></select></Field>
      <Field label="Quantity"><input inputMode="numeric" value={v.qty} onChange={set("qty")} /></Field>
      <Field label="Price"><input inputMode="decimal" value={v.price} onChange={set("price")} /></Field>
      <Field label="Trade date"><input type="date" value={v.date} onChange={set("date")} /></Field>
      <Field label="Trade time" hint="optional, e.g. 09:32"><input value={v.time} onChange={set("time")} /></Field>
      <Field label="Exchange"><select value={v.exchange} onChange={set("exchange")}><option>NSE</option><option>BSE</option></select></Field>
      {msg ? <p className="tj-fine" role="status">{msg}</p> : null}
      <button type="button" className="tj-b1" onClick={add}>Add fill</button>
    </div>);
}

/* ---------------- TJ-CARD-DRAWER ---------------- */
export function CardDrawer({ t, a, onEdit, onMatch, onDeletePlan, onDeleteFills, onClose }: { t: Trade; a: Analysis; onEdit: (p: Plan) => void; onMatch: (key: string, planId: string | null) => void; onDeletePlan: (id: string) => void; onDeleteFills: (ids: string[]) => void; onClose: () => void }) {
  const p = t.plan, cands = a.plans.filter((x) => x.plan.symbol === t.symbol);
  const [pick, setPick] = useState(p?.plan_id ?? "none");
  return (
    <Drawer el="TJ-CARD-DRAWER" title={`${t.symbol}: the plan and every fill`} onClose={onClose}>
      {p ? <section className="tj-sec"><h3>The plan{t.how === "after" ? " (written after the buy)" : t.how === "manual" ? " (matched by you)" : ""}</h3>
        <dl className="tj-dl"><dt>Written</dt><dd>{p.created_at.replace("T", " ")}</dd><dt>For</dt><dd>{dShort(p.plan_date)}, valid {p.valid_sessions} sessions</dd>
          <dt>Buy</dt><dd>{p.entry_kind === "next_open" ? "at the next open" : p.entry_kind === "buy_above" ? "above" : "limit"} {p.buy_price}{t.entry?.bSrc === "open" ? ` (real open ${t.b})` : t.entry?.bSrc === "estimate" ? " (estimate; open not on file)" : ""}</dd>
          <dt>Exit price</dt><dd>{p.exit_price} ({p.exit_basis === "close" ? "a close under it" : "any trade under it"})</dd><dt>Highest you'd pay</dt><dd>{p.max_fill ?? "—"}</dd>
          <dt>Shares</dt><dd>{p.shares} · {inr(p.risk_rs)} at risk{Math.abs(riskOf(p) - p.risk_rs) > 0.5 ? ` (recomputed ${inr(riskOf(p))}: they differ)` : ""}</dd><dt>Setup</dt><dd>{p.lane}</dd><dt>Reason</dt><dd>{p.reason || "—"}</dd></dl>
        {p.revisions.length ? <><h4>Revisions</h4><ul className="tj-list">{p.revisions.map((r, i) => <li key={i}>{r.at.replace("T", " ")}: {r.field.replace("_", " ")} {String(r.from)} → {String(r.to)}{r.field === "exit_price" && Number(r.to) < Number(r.from) ? " (lowered: the meter keeps the higher price)" : ""}</li>)}</ul></> : null}
        {p.tool_plan ? <p className="tj-fine">Tonight's plan copied at save ({p.tool_plan.file}, {dShort(p.tool_plan.session)}): entry {p.tool_plan.entry}, exit {p.tool_plan.stop}, {p.tool_plan.shares} shares, {inr(p.tool_plan.risk_rs)} at risk.</p> : null}
        <div className="tj-row"><button type="button" className="tj-b2" onClick={() => onEdit(p)}>Edit</button><button type="button" className="tj-b2" onClick={() => { if (window.confirm("Delete this plan? Its fills stay.")) onDeletePlan(p.plan_id); }}>Delete plan</button></div>
      </section> : <section className="tj-sec"><h3>No plan</h3><p className="tj-fine">No plan written before the first buy matched this trade. It counts for too many trades and in the verdict only.</p></section>}
      <section className="tj-sec"><h3>Fills</h3><ul className="tj-list">{t.fills.map((f) => <li key={f.fill_id}>{f.traded_at.replace("T", " ")} · {f.side === "BUY" ? "bought" : "sold"} {f.qty} at {f.price} · {f.source}</li>)}</ul>
        {t.timeUnknown ? <p className="tj-fine">Buy time unknown: the plan had to be written before 15:30 that day.</p> : null}
        <button type="button" className="tj-b2" onClick={() => { if (window.confirm(`Delete these ${t.fills.length} fills?`)) onDeleteFills(t.fills.map((f) => f.fill_id)); }}>Delete these fills</button></section>
      <section className="tj-sec"><h3>Re-match</h3><div className="tj-row"><select value={pick} onChange={(e) => setPick(e.target.value)} aria-label="Plan for this trade"><option value="none">No plan</option>{cands.map((c) => <option key={c.plan.plan_id} value={c.plan.plan_id}>{dShort(c.plan.plan_date)} plan, written {c.plan.created_at.replace("T", " ")} ({c.status})</option>)}</select>
        <button type="button" className="tj-b2" onClick={() => onMatch(t.key, pick === "none" ? null : pick)}>Match</button><button type="button" className="tj-b2" onClick={() => onMatch(t.key, "")}>Back to the rules</button></div></section>
    </Drawer>);
}

/* ---------------- TJ-TRAY drawer ---------------- */
export function TrayDrawer({ a, onIgnore, onAddBuy, onOpen, onClose }: { a: Analysis; onIgnore: (id: string) => void; onAddBuy: (sym: string) => void; onOpen: (key: string) => void; onClose: () => void }) {
  return (
    <Drawer el="TJ-TRAY-DRAWER" title="Fills not matched to a plan" onClose={onClose}>
      <ul className="tj-list">{a.tray.map((x) => <li key={x.fill.fill_id}>{x.fill.symbol} {x.fill.side === "BUY" ? "buy" : "sell"} {dShort(x.fill.traded_at)}: {x.kind === "orphan" ? "a sell with no buy on file (opening shares unknown)" : "no plan written before the buy"}
        <div className="tj-row">{x.kind === "orphan" ? <><button type="button" className="tj-b2" onClick={() => onAddBuy(x.fill.symbol)}>Add the buy</button><button type="button" className="tj-b2" onClick={() => onIgnore(x.fill.fill_id)}>Ignore</button></> : <button type="button" className="tj-b2" onClick={() => onOpen(x.key!)}>Match to a plan</button>}</div></li>)}</ul>
    </Drawer>);
}

/* ---------------- TJ-SET-DRAWER ---------------- */
const SET_ROWS: { k: keyof Settings; label: string; from: string; step: string }[] = [
  { k: "account_rs", label: "Account (₹)", from: "the plan step's sizing (poly_read.json capital_rs)", step: "1000" },
  { k: "risk_pct", label: "Risk a trade (%)", from: "the plan step's sizing (poly_read.json risk_pct_per_trade). Holdings uses 2% (₹3,000).", step: "0.1" },
  { k: "week_cap", label: "New trades a week, at most", from: "config/risk.json max_trades_per_week. Holdings' tile reads 12.", step: "1" },
  { k: "entry_tol", label: "Bought late after (x planned risk)", from: "your setting, not a tested number", step: "0.01" },
  { k: "late_sessions", label: "Sessions allowed after the first close under the exit", from: "config/risk.json late_exit_escalate_after_sessions", step: "1" },
  { k: "size_lo", label: "Size band, low (x plan)", from: "your setting, not a tested number", step: "0.05" },
  { k: "size_hi", label: "Size band, high (x plan)", from: "your setting, not a tested number", step: "0.05" },
  { k: "micro", label: "Much smaller than your rule, under (x rule)", from: "your setting, not a tested number", step: "0.05" },
  { k: "valid_sessions", label: "A plan stays valid (sessions)", from: "the tool's limit plans (valid 3 sessions)", step: "1" },
];
export function SettingsDrawer({ settings, onSave, onClose }: { settings: Settings; onSave: (s: Settings) => void; onClose: () => void }) {
  const [v, setV] = useState<Record<string, string>>(() => Object.fromEntries(SET_ROWS.map((r) => [r.k, String(settings[r.k])])));
  const out = Object.fromEntries(SET_ROWS.map((r) => [r.k, n(v[r.k] ?? "")])) as unknown as Settings, bad = SET_ROWS.filter((r) => !(out[r.k] > 0) && !(r.k === "late_sessions" && out[r.k] === 0));
  return (
    <Drawer el="TJ-SET-DRAWER" title="Settings" onClose={onClose}>
      <div className="tj-form">
        {SET_ROWS.map((r) => <Field key={r.k} label={r.label} hint={`Default ${DEFAULTS[r.k]}: ${r.from}`}><input inputMode="decimal" value={v[r.k]} data-set={r.k} onChange={(e) => setV((o) => ({ ...o, [r.k]: e.target.value }))} /></Field>)}
        {bad.length ? <p className="tj-bad">Each setting must be a number above 0.</p> : null}
        <div className="tj-row"><button type="button" className="tj-b1" disabled={!!bad.length} onClick={() => onSave(out)}>Save settings</button><button type="button" className="tj-b2" onClick={() => setV(Object.fromEntries(SET_ROWS.map((r) => [r.k, String(DEFAULTS[r.k])])))}>Back to the defaults</button></div>
      </div>
    </Drawer>);
}
