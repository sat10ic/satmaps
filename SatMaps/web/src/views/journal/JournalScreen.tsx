/* TRADE › Your trades (#journal, clean look only): "Did I trade my plan?" Spec: design/TRADE_JOURNAL_SPEC_2026-11-23.md (wireframes 4.1 / 4.2,
   element manifest 5). Real trades live only in this browser (localStorage, export / import JSON); #journal/sample shows invented trades
   in memory under the TJ-SAMPLE banner. The only requests are static GETs: bars/<S>.json (on localhost / 127.0.0.1 only) and poly_read.json
   when the plan form opens. */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { loadBars } from "@/lib/bars";
import "@/views/desk/desk-clean.css";
import "@/views/clean/kit.css";
import "@/views/steps/steps.css";
import "./journal.css";
import { analyse, dShort, inr, readWindow, type Fill, type Journal, type Mapping, type Plan, type Prices, type Settings, type Trade, type Win } from "./model";
import { asJournal, clone, exportFile, localStore, memoryStore, mergeJournal, stamp, touched, type Store } from "./store";
import { fixtureOf, sampleJournal, type Fixture } from "./sample";
import { CountMeter, EntryMeter, ExitMeter, Hero, Ladder, LadderKey, SizeMeter, x1 } from "./pictures";
import { CardDrawer, FillsDrawer, PlanForm, SettingsDrawer, TrayDrawer } from "./drawers";

const WINS: [Win, string, string][] = [["4w", "Last 4 weeks", "4 weeks"], ["13w", "13 weeks", "13 weeks"], ["all", "All", "All"]];
const localHost = () => typeof location !== "undefined" && /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname);
const usePhone = () => {
  const q = "(max-width: 760px)", [v, setV] = useState(() => typeof matchMedia === "function" && matchMedia(q).matches);
  useEffect(() => { if (typeof matchMedia !== "function") return; const m = matchMedia(q), f = () => setV(m.matches); m.addEventListener("change", f); return () => m.removeEventListener("change", f); }, []);
  return v;
};
type DrawerState = null | { k: "plan"; plan?: Plan | null } | { k: "fills"; preset?: Partial<Record<"symbol" | "side", string>> } | { k: "card"; key: string } | { k: "tray" } | { k: "set" };

export function JournalScreen({ onNav }: { onNav: (t: string) => void }) {
  const [fx, setFx] = useState<Fixture | null>(() => fixtureOf(typeof location === "undefined" ? "" : location.hash));
  useEffect(() => { const f = () => setFx(fixtureOf(location.hash)); window.addEventListener("hashchange", f); window.addEventListener("popstate", f); return () => { window.removeEventListener("hashchange", f); window.removeEventListener("popstate", f); }; }, []);
  const store = useMemo<Store>(() => (fx ? memoryStore(sampleJournal(fx)) : localStore()), [fx]);
  const [j, setJ] = useState<Journal>(() => store.load());
  useEffect(() => { setJ(store.load()); }, [store]);
  const [win, setWin] = useState<Win>(() => { try { const v = localStorage.getItem("satmaps-journal-1:window"); return v === "13w" || v === "all" ? v : "4w"; } catch { return "4w"; } });
  const pickWin = (w: Win) => { setWin(w); try { localStorage.setItem("satmaps-journal-1:window", w); } catch { /* storage blocked */ } };
  const [drawer, setDrawer] = useState<DrawerState>(null), [all, setAll] = useState(false), [note, setNote] = useState<{ text: string; undo?: boolean } | null>(null);
  const phone = usePhone();

  /* prices: the symbols traded, from bars/<S>.json, fetched only on this machine (a deployed copy cannot learn which symbols he traded) */
  const syms = useMemo(() => [...new Set(j.fills.map((f) => f.symbol))].sort(), [j.fills]);
  const [prices, setPrices] = useState<Prices>({});
  useEffect(() => {
    if (!localHost() || !syms.length) { setPrices({}); return; } let live = true;
    void Promise.all(syms.map(async (s) => [s, await loadBars(s, 0)] as const)).then((rs) => { if (!live) return; const out: Prices = {}; for (const [s, b] of rs) if (b && b.kind === "ohlc") out[s] = b.bars.map((x) => ({ t: x.t, o: x.o, h: x.h, l: x.l, c: x.c })); setPrices(out); });
    return () => { live = false; };
  }, [syms]);
  const a = useMemo(() => analyse(j, prices, stamp().slice(0, 10)), [j, prices]);
  const w = useMemo(() => readWindow(a, win, j.plans.length), [a, win, j.plans.length]);

  const persistAsked = useRef(false);
  const commit = useCallback((next: Journal) => {
    const t = touched(next, stamp()); store.save(t); setJ(t);
    if (store.kind === "local" && !persistAsked.current) { persistAsked.current = true; try { void navigator.storage?.persist?.(); } catch { /* not offered */ } }
  }, [store]);
  const savePlan = (p: Plan) => { const has = j.plans.some((x) => x.plan_id === p.plan_id); commit({ ...j, plans: has ? j.plans.map((x) => (x.plan_id === p.plan_id ? p : x)) : [...j.plans, p] }); setDrawer(null); };
  const addFills = (fs: Fill[], m?: Mapping) => { commit({ ...j, fills: [...j.fills, ...fs], mappings: m && !j.mappings.some((x) => x.signature === m.signature) ? [...j.mappings, m] : j.mappings }); setNote({ text: `${fs.length} fill${fs.length === 1 ? "" : "s"} saved.` }); };
  const match = (key: string, planId: string | null) => { const m = { ...j.matches }; if (planId === "") delete m[key]; else m[key] = planId ?? "none"; commit({ ...j, matches: m }); setDrawer(null); };

  const fileRef = useRef<HTMLInputElement>(null);
  const doExport = () => { const ex = exportFile(j, stamp()); const url = URL.createObjectURL(new Blob([ex.text], { type: "application/json" })); const el = document.createElement("a"); el.href = url; el.download = ex.name; document.body.appendChild(el); el.click(); el.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000); store.save(ex.after); setJ(ex.after); setNote({ text: `Saved a copy: ${ex.name}.` }); };
  const doImport = async (f: File | undefined) => {
    if (!f) return; let o: unknown = null; try { o = JSON.parse(await f.text()); } catch { setNote({ text: "That file is not JSON." }); return; }
    const r = asJournal(o); if (!r.j) { setNote({ text: r.problem! }); return; }
    store.saveUndo(clone(j)); const m = mergeJournal(j, r.j, stamp()); store.save(m.merged); setJ(m.merged);
    setNote({ text: `Imported ${f.name}: ${m.added} added, ${m.updated} updated, ${m.same} already on file.${m.conflicts.length ? ` Conflicts: ${m.conflicts.join("; ")}.` : ""}`, undo: true });
    if (fileRef.current) fileRef.current.value = "";
  };
  const undo = () => { const u = store.loadUndo(); if (!u) return; store.save(u); store.saveUndo(null); setJ(u); setNote({ text: "Import undone." }); };

  const limit = phone ? 5 : 8;
  const cards = [...w.trades].sort((p, q) => (p.firstDate < q.firstDate ? 1 : -1)), shownCards = all ? cards : cards.slice(0, limit);
  const card = drawer?.k === "card" ? a.trades.find((t) => t.key === drawer.key) ?? null : null;
  const restPast = w.word === "Past your exit" ? w.past.slice(1) : [];
  const old = j.meta.last_export ? (Date.now() - new Date(j.meta.last_export).getTime()) / 864e5 : null;
  const origin = typeof location === "undefined" ? "this browser" : location.host;

  return (
    <div className="satmaps-app dc-root" data-screen="journal-clean" data-look="clean">
      <div className="sm-root"><Masthead current="journal" onNav={onNav} /></div>
      <main className="dc tj" data-el="TJ" data-fixture={fx ?? ""} data-asof={a.asOf} data-window={win} data-trades={w.trades.length}>
        {fx ? <p className="tj-sample" data-el="TJ-SAMPLE" role="note"><b>Sample: invented trades, not yours.</b> Kept in this page only. <a href="#journal">Open your own</a></p> : null}
        <section className="tj-top">
          <div className="tj-qrow">
            <h1 className="st-q" data-el="TJ-Q">Did I trade my plan?</h1>
            <div className="dc-seg" role="group" aria-label="Window" data-el="TJ-WINDOW">{WINS.map(([k, l, ls]) => <button key={k} type="button" aria-pressed={win === k} className={win === k ? "is-on" : ""} onClick={() => pickWin(k)}><span className="tj-wl">{l}</span><span className="tj-ws">{ls}</span></button>)}</div>
          </div>
          <div className="st-ans tj-ans"><span className={`st-word is-${w.tone}`} data-el="TJ-WORD" data-word={w.word}>{w.word}</span><p className="st-say" data-el="TJ-SAY">{w.say}</p></div>
          {restPast.length ? <p className="tj-past" data-el="TJ-PAST">! Also past the exit price you wrote: {restPast.map((t) => `${t.symbol} (${t.exit!.k} sessions, ${inr(t.exit!.pending)} under)`).join(", ")}.</p> : null}
          <div className="tj-act" data-act="1" data-el="TJ-ACT"><button type="button" className="tj-actb" onClick={() => setDrawer({ k: "plan" })}>Write a plan</button><button type="button" className="tj-actb" onClick={() => setDrawer({ k: "fills" })}>Add fills</button></div>
        </section>

        <div className="tj-hero"><Hero a={a} w={w} /></div>

        <section className="tj-trades" data-el="TJ-TRADES" data-n={w.trades.length} data-shown={shownCards.length}>
          <header className="tj-th"><h2>Every trade against its plan: {w.trades.length}{w.trades.length ? ", newest first" : ""}</h2>{w.trades.length ? <LadderKey /> : null}</header>
          {!w.trades.length ? <p className="pc-empty tj-empty">No trades yet. Plans you write appear here once a buy matches them.</p> :
            <div className="tj-cards">{shownCards.map((t) => <Card key={t.key} t={t} sel={card?.key === t.key} onOpen={() => setDrawer({ k: "card", key: t.key })} />)}</div>}
          {w.trades.length > limit ? <p className="tj-more" data-el="TJ-MORE">{all ? null : <span>{w.trades.length - limit} more · </span>}<button type="button" className="st-more" onClick={() => setAll((v) => !v)}>{all ? `Show ${limit}` : `Show all ${w.trades.length}`}</button></p> : null}
        </section>

        <div className="tj-m"><EntryMeter a={a} w={w} /></div>
        <div className="tj-m"><ExitMeter a={a} w={w} /></div>
        <div className="tj-m"><SizeMeter a={a} w={w} /></div>
        <div className="tj-m"><CountMeter a={a} w={w} /></div>

        <footer className="tj-foot">
          {a.tray.length ? <p className="tj-tray" data-el="TJ-TRAY" data-n={a.tray.length}>{a.tray.length} fill{a.tray.length === 1 ? "" : "s"} not matched to a plan: {a.tray.map((x) => `${x.fill.symbol} ${x.fill.side === "BUY" ? "buy" : "sell"} ${dShort(x.fill.traded_at)}`).join(", ")}. <button type="button" className="tj-b2" onClick={() => setDrawer({ k: "tray" })}>Match them</button></p> : null}
          <p className="tj-priv" data-el="TJ-PRIV" data-origin={origin} data-store={store.kind}>{fx ? "Sample: kept in this page only, never stored." : !j.plans.length && !j.fills.length ? "Nothing stored yet." : <>Stored only in this browser ({origin}), never sent anywhere. {j.meta.last_export ? `Last copy saved ${dShort(j.meta.last_export)}.` : "No copy saved yet."}{(old == null || old > 7) && j.meta.changed_since_export ? <b> Save a fresh copy.</b> : null}</>}</p>
          {note ? <p className="tj-note" role="status">{note.text}{note.undo ? <> <button type="button" className="tj-b2" onClick={undo}>Undo</button></> : null}</p> : null}
          <div className="tj-frow">
            <div className="tj-row">
              <button type="button" className="tj-b2" data-el="TJ-EXPORT" disabled={!!fx} title={fx ? "The sample is not exported" : undefined} onClick={doExport}>Export</button>
              <button type="button" className="tj-b2" data-el="TJ-IMPORT" disabled={!!fx} title={fx ? "Open your own journal to import" : undefined} onClick={() => fileRef.current?.click()}>Import</button>
              <input ref={fileRef} type="file" accept=".json,application/json" hidden data-el="TJ-IMPORT-FILE" onChange={(e) => void doImport(e.target.files?.[0])} />
              <button type="button" className="tj-b2" data-el="TJ-SET" onClick={() => setDrawer({ k: "set" })}>Settings</button>
            </div>
            <p className="tj-date" data-el="TJ-DATE" data-fill={a.lastFill ?? ""} data-close={a.lastClose ?? ""}>{a.lastFill ? `Your trades to ${dShort(a.lastFill)}${a.lastClose ? `; prices to ${dShort(a.lastClose)}` : "; no prices on file"}.` : "No trades on file."}</p>
          </div>
        </footer>
      </main>
      {drawer?.k === "plan" ? <PlanForm settings={j.settings} plan={drawer.plan} onSave={savePlan} onClose={() => setDrawer(null)} /> : null}
      {drawer?.k === "fills" ? <FillsDrawer j={j} preset={drawer.preset} onAdd={addFills} onClose={() => setDrawer(null)} /> : null}
      {drawer?.k === "tray" ? <TrayDrawer a={a} onClose={() => setDrawer(null)} onIgnore={(id) => commit({ ...j, ignored: [...j.ignored, id] })} onAddBuy={(s) => setDrawer({ k: "fills", preset: { symbol: s, side: "BUY" } })} onOpen={(key) => setDrawer({ k: "card", key })} /> : null}
      {drawer?.k === "set" ? <SettingsDrawer settings={j.settings} onClose={() => setDrawer(null)} onSave={(s: Settings) => { commit({ ...j, settings: s }); setDrawer(null); }} /> : null}
      {card ? <CardDrawer t={card} a={a} onClose={() => setDrawer(null)} onEdit={(p) => setDrawer({ k: "plan", plan: p })} onMatch={match}
        onDeletePlan={(id) => { commit({ ...j, plans: j.plans.filter((p) => p.plan_id !== id) }); setDrawer(null); }} onDeleteFills={(ids) => { commit({ ...j, fills: j.fills.filter((f) => !ids.includes(f.fill_id)) }); setDrawer(null); }} /> : null}
    </div>);
}

/* ---------------- TJ-CARD ---------------- */
type Chip = { text: string; tone: "amber" | "teal" | "grey" };
export function chipsOf(t: Trade): Chip[] {
  if (!t.plan) return [{ text: "No plan", tone: "grey" }];
  const c: Chip[] = [];
  if (t.how === "after") c.push({ text: "Plan written after the buy", tone: "grey" });
  if (t.entry?.off) c.push({ text: `Bought late ${x1(t.entry.gap)}${t.entry.aboveMax ? ", past highest" : ""}`, tone: "amber" });
  const e = t.exit;
  if (e?.late) c.push({ text: e.noPrices ? "Sold under your exit: sessions not counted" : t.open ? `Past your exit: ${e.k} sess.` : `Sold late ${e.k} sess.`, tone: "amber" });
  else if (e?.gap) c.push({ text: "Sold late 0 sess.: gap", tone: "grey" });
  if (t.size?.off) c.push({ text: `Size off plan ${t.size.vsPlan.toFixed(1)}x`, tone: "amber" });
  else if (t.size?.micro) c.push({ text: "Much smaller than your rule", tone: "grey" });
  if (t.overCap) c.push({ text: "Past the weekly cap", tone: "amber" });
  if (!c.some((x) => x.tone === "amber")) c.unshift({ text: "On plan", tone: "teal" });
  return c;
}
const span = (t: Trade) => { if (t.open) return `${dShort(t.firstDate)}, open`; if (t.firstDate === t.lastDate) return dShort(t.firstDate); const [d1, m1] = dShort(t.firstDate).split(" "), [d2, m2] = dShort(t.lastDate).split(" "); return m1 === m2 ? `${d1}–${d2} ${m2}` : `${d1} ${m1}–${d2} ${m2}`; };
function Card({ t, sel, onOpen }: { t: Trade; sel: boolean; onOpen: () => void }) {
  const res = t.result ?? t.mark, ch = chipsOf(t);
  return (
    <article className={`tj-card${sel ? " is-sel" : ""}`} data-act={sel ? "1" : undefined} data-el="TJ-CARD" data-sym={t.symbol} data-key={t.key} data-open={t.open ? 1 : 0} data-result={res == null ? "" : Math.round(res)} data-chips={ch.map((c) => c.text).join("|")}
      role="button" tabIndex={0} aria-label={`${t.symbol}: open the plan and fills`} onClick={onOpen} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(); } }}>
      <header className="tj-ch"><b>{t.symbol}</b><span>{span(t)}</span><span className={`tj-res${res == null ? "" : res < 0 ? " is-dn" : " is-up"}`} title={res != null && t.R ? `${(res / t.R).toFixed(1)} times your planned risk${t.open ? ", at the last close" : ""}` : undefined}>{res == null ? "—" : inr(res)}</span></header>
      <Ladder t={t} />
      <div className="tj-chips">{ch.map((c) => <span key={c.text} className={`st-chip is-${c.tone}`}>{c.text}</span>)}</div>
    </article>);
}
