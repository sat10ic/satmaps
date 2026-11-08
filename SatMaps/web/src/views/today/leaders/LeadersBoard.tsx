/* Today: Leaders & Setups board - four named lists (ANALYTICS_RESEARCH.md #2 #5 #7 #8). Every row opens the stock panel. */
import { useState, type ReactNode, type KeyboardEvent } from "react";
import { VerdictStamp } from "../edge/EdgeDrawer";
import { HELP, ttLabel, ttTip, type Leaders, type LRow } from "@/lib/leaders";
import "./leaders.css";

type Key = "lol" | "rsnh" | "ready" | "mb";
const TABS: [Key, string, string][] = [
  ["lol", "Leaders of leaders", "8/8 trend checks, RS 90+, top-3 in a top-20 theme, near the high"],
  ["rsnh", "RS line new high first", "beating the Nifty 500 to a new high before the price"],
  ["ready", "Ready to break out", "contracting base or tight closes, within 5% of the pivot"],
  ["mb", "Momentum bursts", "4% day after a quiet stretch, or 10% in 3 days (last 3 sessions)"],
];
const md = (d: string) => { const [, m, day] = d.split("-"); return `${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(m) - 1]} ${Number(day)}`; };
const sg = (v: number | null | undefined, n = 1) => (v == null ? "—" : `${v > 0 ? "+" : ""}${v.toFixed(n)}%`);

export function LeadersBoard({ L, onStock, onGroup }: { L: Leaders | null; onStock: (s: string) => void; onGroup: (n: string) => void }) {
  const [tab, setTab] = useState<Key>("lol");
  const [all, setAll] = useState(false);
  const [help, setHelp] = useState(false);
  if (!L) return null;
  const rows = L.lists[tab] as LRow[]; const shown = all ? rows : rows.slice(0, 10);
  const tt = (s: string) => { const x = L.stocks[s]; return x ? <span className={"ls-tt" + (x.tp === 8 - x.tn && !x.tn ? " is-full" : "")} title={ttTip(x)}>{ttLabel(x)}</span> : "—"; };
  const name = (r: LRow) => <td className="ls-sym"><b>{r.s}</b>{L.stocks[r.s]?.rsBefore && tab !== "rsnh" && <span className="ls-flag" title="RS line made a new high before the price (last 10 days)">RS↑</span>}</td>;
  const grp = (r: LRow, extra?: ReactNode) => <td className="ls-grp"><button type="button" className="ls-glink" onClick={(e) => { e.stopPropagation(); onGroup(r.th); }} title={`Open ${r.th}`}>{r.th}</button>{extra && <small>{extra}</small>}</td>;
  const open = (s: string) => ({ role: "button" as const, tabIndex: 0, onClick: () => onStock(s), onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onStock(s); } } });
  const lead = rows.slice(0, 3).map((r) => r.s).join(", ");
  const answer = !rows.length ? "None today." : tab === "lol" ? `${rows.length} names. Strongest: ${lead}.` : tab === "rsnh" ? `${rows.length} names quietly beating the market. First: ${lead}.` : tab === "ready" ? `${rows.length} bases near their pivot. Closest: ${lead}.` : `${rows.length} bursts, ${rows.filter((r) => (r as unknown as { ago: number }).ago === 0).length} today. Biggest today: ${rows.filter((r) => (r as unknown as { ago: number }).ago === 0).slice(0, 3).map((r) => r.s).join(", ") || "none"}.`;
  return (
    <section className="ls-board" aria-label="Leaders and setups">
      <div className="ls-head">
        <h2>Leaders &amp; setups</h2>
        <div className="ls-tabs" role="tablist">{TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className={tab === k ? "is-on" : ""} onClick={() => { setTab(k); setAll(false); }}>{l} <b>{L.lists[k].length}</b></button>)}</div>
        <span className="ls-mkt" title={`Share of liquid, non-SME stocks passing the 7 price checks of the trend template (${L.market.universe} stocks). For the Market tab.`}>Market: <b>{L.market.series[L.market.series.length - 1]?.[1] ?? "—"}%</b> pass the trend template</span>
      </div>
      <p className="ls-q"><b>{TABS.find((t) => t[0] === tab)![2]}.</b> {answer} <button type="button" className="np-link" aria-expanded={help} onClick={() => setHelp(!help)}>What does this mean?</button></p>
      {help && <p className="ls-help">{HELP[tab]} {tab !== "lol" && HELP.tt}</p>}
      <table className="ls-table">
        <thead>{tab === "lol" ? <tr><th>Stock</th><th>Theme · why it's top</th><th>RS</th><th>From high</th><th>Trend</th><th>Setup readiness</th><th>Verdict</th></tr>
          : tab === "rsnh" ? <tr><th>Stock</th><th>Theme</th><th>RS</th><th>RS line high</th><th>RS line 20d</th><th>Price from high</th><th>Trend</th><th>Verdict</th></tr>
          : tab === "ready" ? <tr><th>Stock</th><th>Theme</th><th>Base, pullback by pullback</th><th>Pivot</th><th>To pivot</th><th>Volume dry-up</th><th>Tight closes</th><th>Trend</th></tr>
          : <tr><th>Stock</th><th>Theme</th><th>Day</th><th>Move</th><th>Close in range</th><th>Volume vs prior</th><th>Constructive 10d</th><th>Trend</th></tr>}</thead>
        <tbody>{shown.map((r0) => {
          if (tab === "lol") { const r = r0 as (typeof L.lists.lol)[number]; return <tr key={r.s} {...open(r.s)}>{name(r)}{grp(r, `${r.grp} · #${r.inTheme} in theme`)}<td>{r.rs?.toFixed(0)}</td><td>{-r.fromHi === 0 ? "at high" : `−${r.fromHi.toFixed(1)}%`}</td><td>{tt(r.s)}</td><td className={r.ready.startsWith("ready") ? "ls-up" : ""}>{r.ready}</td><td><VerdictStamp v={r.v} small /></td></tr>; }
          if (tab === "rsnh") { const r = r0 as (typeof L.lists.rsnh)[number]; return <tr key={r.s} {...open(r.s)}>{name(r)}{grp(r)}<td>{r.rs?.toFixed(0) ?? "—"}</td><td>{md(r.day)}</td><td className={(r.chg ?? 0) >= 0 ? "ls-up" : "ls-dn"}>{sg(r.chg)}</td><td>−{r.fromHi.toFixed(1)}%</td><td>{tt(r.s)}</td><td><VerdictStamp v={r.v} small /></td></tr>; }
          if (tab === "ready") { const r = r0 as (typeof L.lists.ready)[number]; return <tr key={r.s} {...open(r.s)}>{name(r)}{grp(r)}<td className="ls-base">{r.depths.map((d) => `${Math.round(d)}%`).join(" → ")}{r.contracting ? "" : <small> (not contracting)</small>}</td><td>₹{r.pivot}</td><td>{r.dist <= 0 ? <span className="ls-up">at / through</span> : `${r.dist.toFixed(1)}%`}</td><td>{r.dry != null ? `${Math.round(r.dry * 100)}% of usual` : "—"}</td><td>{r.tightN >= 3 ? `${r.tightN} closes` : "—"}</td><td>{tt(r.s)}</td></tr>; }
          const r = r0 as (typeof L.lists.mb)[number]; return <tr key={r.s} {...open(r.s)}>{name(r)}{grp(r)}<td>{r.ago === 0 ? <b>today</b> : md(r.d)}</td><td className="ls-up">{sg(r.ch)}{r.kind === "3 days" ? " in 3d" : ""}</td><td>{Math.round(r.dcr * 100)}%</td><td>{r.vx.toFixed(1)}×</td><td>{r.cp10}/10</td><td>{tt(r.s)}</td></tr>;
        })}</tbody>
      </table>
      {rows.length > 10 && <button type="button" className="sm-btn sm-btn--secondary ls-all" onClick={() => setAll(!all)}>{all ? "Show top 10 only" : `Show all ${rows.length} ▸`}</button>}
    </section>
  );
}
