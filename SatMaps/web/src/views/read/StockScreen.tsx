/* STOCK (15 Nov 2026): the single-stock workbench of the five-page clean shell (spec section 14, screen 3). The app had no
   standalone stock view, so this page hosts the existing stock card (the same EdgeStockDrawer the overlay opens from every
   screen: chart, readings, plan, EP / IPO specifics) inline under a symbol search, with tonight's read band on top.
   Address: #stock (opens on the first name of tonight's best-tier playbook) or #stock/<SYMBOL>. Nothing here is computed. */
import { useEffect, useMemo, useState } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { EdgeStockDrawer, useEdge } from "@/views/today/edge/EdgeDrawer";
import { loadJson } from "@/lib/fileMeta";
import type { Slice, Row } from "@/lib/todaySlice";
import "@/views/desk/desk-clean.css";
import "@/views/clean/kit.css";
import { ReadBand } from "./ReadBand";
import { dayLong, tierClassOf, usePolyRead } from "./polyRead";
import "./read.css";
import { AxesPanel } from "@/views/clean/FreshCards";

const symFromHash = () => { const m = /^#\/?stock\/([^/?#]+)/.exec(typeof window === "undefined" ? "" : window.location.hash); return m ? decodeURIComponent(m[1]!).toUpperCase() : null; };
const RANK: Record<string, number> = { money: 3, beats: 2, none: 1, not_tested: 0 };

export function StockScreen({ onNav }: { onNav: (t: string) => void }) {
  const P = usePolyRead(), edge = useEdge();
  const [slice, setSlice] = useState<Slice | null>(null);
  useEffect(() => { void loadJson<Slice>("today_slice.json").then(setSlice); }, []);
  const rowsBy = useMemo(() => new Map<string, Row>((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  const [sym, setSym] = useState<string | null>(symFromHash);
  const [q, setQ] = useState("");
  useEffect(() => { const f = () => { const s = symFromHash(); if (s) setSym(s); }; window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); }, []);
  /* suggestions: tonight's names in the playbooks above "no advantage", best tier first, as the file lists them */
  const top = useMemo(() => (P?.rows ?? []).map((r) => ({ r, k: RANK[tierClassOf(r.evidence.tier, r.evidence.tier_class)] ?? 0 })).filter((x) => x.k >= 2).sort((a, b) => b.k - a.k).map((x) => x.r.sym), [P]);
  const all = useMemo(() => [...new Set([...(P?.rows ?? []).map((r) => r.sym), ...Object.keys(edge?.stocks ?? {})])].sort(), [P, edge]);
  const cur = sym ?? top[0] ?? null;
  const pick = (s: string) => { const v = s.trim().toUpperCase(); if (!v) return; setSym(v); setQ(""); try { window.history.replaceState(null, "", `#stock/${encodeURIComponent(v)}`); } catch { /* ignore */ } };
  return (
    <div className="satmaps-app dc-root" data-screen="stock-clean" data-look="clean">
      <div className="sm-root"><Masthead current="stock" onNav={onNav} /></div>
      <HonestyLine screen="stock" el="ST-HON" what="one stock: tonight's read, its chart and its plan" doText="check the plan before the open" files={["poly_read.json", "edge.json", "today_slice.json"]} primary="poly_read.json" />
      <main className="dc st" data-el="ST" data-sym={cur ?? ""}>
        <header className="rd-top">
          <div className="rd-headl"><h1>{cur ?? "Stock"}</h1><p className="dc-meta">The stock card for one name, with tonight’s read on top. Search any symbol.</p></div>
          <form className="st-find" data-el="ST-FIND" onSubmit={(e) => { e.preventDefault(); pick(q); }}>
            <label className="dc-sub" htmlFor="st-q">Symbol</label>
            <input id="st-q" list="st-syms" value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. FIEMIND" autoComplete="off" spellCheck={false} />
            <datalist id="st-syms">{all.map((s) => <option key={s} value={s} />)}</datalist>
            <button type="submit" className="rd-copy">Open</button>
          </form>
        </header>
        {top.length > 0 && <p className="st-chips" data-el="ST-CHIPS"><span className="dc-sub">Tonight’s better-tier names:</span>{top.slice(0, 10).map((s) => <button key={s} type="button" className={`tn-sym${s === cur ? " is-on" : ""}`} onClick={() => pick(s)}>{s}</button>)}</p>}
        {cur && <ReadBand sym={cur} poly={P === undefined ? undefined : P} />}
        {cur && <div className="dc-grid st-axes"><AxesPanel sym={cur} /></div>}
        {cur && P && (edge || slice) && (() => {
          /* audit 084: the read band (poly_read.json) and the card body (edge.json, today_slice.json) are built on different days;
             both dates sit on the face so an older card cannot pass for tonight's */
          const rd = P.market?.session ?? P._meta.session, cd = edge?.session ?? slice?.session ?? undefined, older = !!cd && cd < rd;
          return <p className={`dc-meta st-dates${older ? " is-older" : ""}`} data-el="ST-DATES" data-read={rd} data-card={cd ?? ""} data-older={older ? 1 : 0}>
            Band above: tonight’s read, prices to {dayLong(rd)}. Card below: prices to {dayLong(cd)}{older ? ", older than the read" : ""}.</p>;
        })()}
        {cur && <div className="st-card" data-el="ST-CARD" data-sym={cur}>
          {edge && slice ? <div className="sm-drawer ed-drawer st-drawer"><EdgeStockDrawer sym={cur} r={rowsBy.get(cur)} e={edge.stocks[cur]} edge={edge} rowsBy={rowsBy} onGroup={() => undefined} onClose={() => onNav("read")} legacy={<div className="sm-empty">The previous panel is in LAB.</div>} /></div>
            : <p className="dc-empty" aria-busy="true">Loading the stock card for {cur}…</p>}
        </div>}
        {!cur && <p className="dc-empty">Type a symbol to open its card.</p>}
      </main>
    </div>);
}
