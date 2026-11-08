/* Data freshness strip, mismatch warning, stock-panel dates and stale-plan greying (FRESHNESS_PLAN.md D).
   Reads /data/freshness.json, written by web/tools/refresh_all.py after every rebuild. Own component + CSS on purpose. */
import { useEffect, useState } from "react";
import "./freshness.css";

type Src = { label: string; as_of: string | null; max_lag: number; lag: number | null; status: "ok" | "stale" | "unknown" };
type FileInfo = { as_of: string | null; built_at: string | null; builder: string; frozen: string | null; lag: number | null };
type ScreenInfo = { as_of: string | null; files: string[]; frozen: boolean; lag: number | null };
export type Freshness = {
  expected: string; run_id: string; status: "OK" | "FAILED"; error: string | null; generated_at: string;
  sessions: string[]; sources: Record<string, Src>; files: Record<string, FileInfo>; screens: Record<string, ScreenInfo>;
};
export type ScreenKey = "today" | "market" | "map" | "ipo" | "ep" | "setups" | "flow" | "record" | "compare";

let cache: Promise<Freshness | null> | null = null;
export function useFreshness() {
  const [f, setF] = useState<Freshness | null>(null);
  useEffect(() => {
    cache ??= fetch("/data/freshness.json", { cache: "no-store" }).then((r) => (r.ok ? (r.json() as Promise<Freshness>) : null)).catch(() => null);
    void cache.then(setF);
  }, []);
  return f;
}

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
export function fmtDay(d: string | null | undefined, dow = false) {
  if (!d) return "—";
  const [y, m, dd] = d.slice(0, 10).split("-").map(Number);
  const t = new Date(Date.UTC(y!, m! - 1, dd!));
  return `${dow ? DOW[t.getUTCDay()] + " " : ""}${dd} ${MON[m! - 1]}${y !== new Date().getFullYear() ? " " + y : ""}`;
}
const behind = (n: number | null) => (n == null ? "date unknown" : n === 0 ? "up to date" : `${n} session${n === 1 ? "" : "s"} behind`);

/** Feeds a screen depends on, in strip order. */
const SCREEN_SRC: Record<ScreenKey, string[]> = {
  today: ["prices", "index", "events"], market: ["prices", "index"], map: ["prices", "index"], ipo: ["prices", "ipoList"],
  ep: ["prices", "events", "earnings"], setups: ["prices", "index", "events"], flow: ["prices"], record: ["deals"], compare: [],
};

function Timeline({ F }: { F: Freshness }) {
  const S = F.sessions; const n = S.length;
  const pos = (d: string | null) => { if (!d) return -1; let i = -1; S.forEach((s, k) => { if (s <= d.slice(0, 10)) i = k; }); return i; };
  const rows: [string, string | null][] = [
    ...Object.entries(F.screens).map(([k, s]) => [`${k[0]!.toUpperCase()}${k.slice(1)} screen${s.frozen ? " (frozen)" : ""}`, s.as_of] as [string, string | null]),
    ...Object.values(F.sources).map((s) => [s.label, s.as_of] as [string, string | null]),
  ];
  return (
    <div className="fr-tl" data-el="freshness-timeline">
      <div className="fr-tl-h">Data through each date · last 15 sessions · right edge = {fmtDay(F.expected, true)}</div>
      <div className="fr-tl-axis"><span>{fmtDay(S[0])}</span><span>{fmtDay(S[n - 1])}</span></div>
      {rows.map(([lab, d]) => {
        const i = pos(d); const fresh = i >= 0 ? ((i + 1) / n) * 100 : 0; const gap = i >= 0 ? n - 1 - i : null;
        return (
          <div key={lab} className="fr-tl-row">
            <span className="fr-tl-lab">{lab}</span>
            <span className="fr-tl-track"><i className="fr-tl-fresh" style={{ width: `${fresh}%` }} />{fresh < 99.5 && <i className="fr-tl-stale" style={{ width: `${100 - fresh}%` }} />}</span>
            <span className={"fr-tl-v" + (gap ? " is-late" : "")}>{d ? fmtDay(d) : "—"}{gap ? ` · ${gap} behind` : ""}{i < 0 && d ? " · older" : ""}</span>
          </div>
        );
      })}
    </div>
  );
}

/** Compact newsprint strip under the masthead + red warning rule when this screen is out of step. */
export function FreshStrip({ screen }: { screen: ScreenKey }) {
  const F = useFreshness();
  const [open, setOpen] = useState(false);
  const me = F?.screens[screen];
  const planStale = !!F && (F.screens.setups?.as_of ?? "") < F.expected;
  useEffect(() => {
    if (!F) return;
    document.documentElement.dataset.planStale = planStale ? "1" : "0";
    document.documentElement.dataset.planDate = F.screens.setups?.as_of ?? "";
  }, [F, planStale]);
  if (!F || !me) return <div className="fr-strip" data-el="freshness-strip"><span className="fr-k">Data</span><span className="fr-muted">freshness unknown — run web/tools/refresh_all.py</span></div>;
  const srcs = SCREEN_SRC[screen].flatMap((k) => { const s = F.sources[k]; return s ? [[k, s] as [string, Src]] : []; });
  const others = Object.entries(F.screens).filter(([k, s]) => k !== screen && !s.frozen && s.as_of && s.as_of !== me.as_of);
  const warn: string[] = [];
  if (F.status === "FAILED") warn.push(`Last refresh failed: ${F.error ?? "unknown error"}. Showing the last good data.`);
  if (me.frozen) warn.push(`This tab shows a frozen prototype pack from ${fmtDay(me.as_of, true)}, not today's data.`);
  else if (me.as_of !== F.expected) warn.push(`This screen shows ${fmtDay(me.as_of, true)}; the latest trading day is ${fmtDay(F.expected, true)} (${behind(me.lag)}).`);
  if (!me.frozen && others.length) warn.push(`Other screens are on a different date: ${others.map(([k, s]) => `${k} ${fmtDay(s.as_of)}`).join(", ")}.`);
  for (const [, s] of srcs) if (s.status === "stale") warn.push(`${s.label} is ${behind(s.lag)} (allowed ${s.max_lag}).`);
  const ok = !warn.length;
  const frozenLate = Object.values(F.screens).some((s) => s.frozen && s.as_of && s.as_of < F.expected);
  return (
    <div className="fr-wrap" data-el="freshness-strip" data-ok={ok ? "1" : "0"}>
      <div className="fr-strip" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} tabIndex={0}
        aria-label="Data freshness, hover for the 15-session timeline">
        <span className="fr-k">Data as of</span><b className="fr-date">{fmtDay(me.as_of, true)}</b>
        {srcs.map(([k, s]) => <span key={k} className={"fr-src is-" + s.status} title={`${s.label}: ${s.as_of ?? "unknown"} · ${behind(s.lag)}`}>{s.label.split(" (")[0]} {s.status === "ok" ? "✓" : s.status === "stale" ? `${s.lag} behind` : "?"}</span>)}
        <span className={"fr-all " + (ok ? "is-ok" : "is-bad")} title={frozenLate ? "Flow, Record and Compare still use the 18 Sep prototype. The live screens match." : undefined}>{ok ? (frozenLate ? "live screens aligned" : "all screens aligned") : "check dates"}</span>
        <span className="fr-muted fr-built">built {F.generated_at.slice(11, 16)} IST {fmtDay(F.generated_at)}</span>
        {open && <div className="fr-pop" role="tooltip"><Timeline F={F} /></div>}
      </div>
      {!ok && <div className="fr-warn" role="alert">{warn.map((w) => <div key={w}>⚠ {w}</div>)}</div>}
    </div>
  );
}

/** Dates behind a stock panel: prices, results, edge/leaders and the setup plan. */
export function StockDates({ eDate }: { eDate?: string | null }) {
  const F = useFreshness();
  if (!F) return null;
  const f = F.files; const late = (d?: string | null) => !!d && d < F.expected;
  const items: [string, string | null | undefined][] = [
    ["Prices", F.sources.prices?.as_of], ["Results filed", eDate ?? null], ["Signals", f["edge.json"]?.as_of],
    ["Leaders", f["leaders.json"]?.as_of], ["Plan", f["setups.json"]?.as_of],
  ];
  /* one stamp (PRICES) stays on the header; the other dates move to the hover (audit 2026-10-28: four date stamps above the chart were noise). A stale date still shows: the stamp turns late and the hover says which. */
  const all = items.map(([k, d]) => `${k} ${d ? fmtDay(d) : "—"}${k !== "Results filed" && late(d) ? " (late)" : ""}`).join(" · ");
  const [pk, pd] = items[0]!; const lateOther = items.slice(1).some(([k, d]) => k !== "Results filed" && late(d));
  return <div className="fr-stock" data-el="stock-dates" title={all}><span className={late(pd) || lateOther ? "is-late" : ""}><em>{pk}</em> {pd ? fmtDay(pd) : "—"}</span></div>;
}
