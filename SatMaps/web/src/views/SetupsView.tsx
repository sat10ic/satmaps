import { useEffect, useMemo, useState } from "react";
import { loadJson, type EventsStore } from "@/lib/stores";
import SegmentedControl from "@/components/arc/segmented-control/segmented-control";
import { fmtNum, type Pack } from "@/lib/pack";

type SetupRow = {
  symbol: string;
  setups: string[];
  golden: boolean;
  px?: number;
  industry?: string;
};

/* Setups = one queue of the cohort's declared detector hits (RTS_EVENTS.cohort),
   no second summary. Readiness states come from the same declared values the
   pack carries (golden flag, setup count) — no new scoring, no invented gates. */
export function SetupsView({ pack, onOpenSymbol }: { pack: Pack; onOpenSymbol: (s: string) => void }) {
  const [events, setEvents] = useState<EventsStore | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [readiness, setReadiness] = useState("all");
  const [dir, setDir] = useState<"desc" | "asc">("desc");

  const pxBySymbol = useMemo(() => new Map(pack.units.map((u) => [u.symbol, u])), [pack]);

  useEffect(() => {
    loadJson<EventsStore>("/data/rts_events.json").then(setEvents).catch((e: unknown) => setError(e instanceof Error ? e.message : String(e)));
  }, []);

  const rows = useMemo<SetupRow[]>(() => {
    if (!events) return [];
    const out: SetupRow[] = [];
    for (const [symbol, ev] of Object.entries(events.cohort)) {
      const hits = ev.detectorHits?.list ?? [];
      if (!hits.length) continue;
      const u = pxBySymbol.get(symbol);
      out.push({ symbol, setups: hits, golden: ev.golden === true, px: u?.px, industry: u?.industry });
    }
    return out;
  }, [events, pxBySymbol]);

  const filtered = useMemo(() => {
    let out = rows;
    if (readiness === "golden") out = out.filter((r) => r.golden);
    if (readiness === "regular") out = out.filter((r) => !r.golden);
    out = [...out].sort((a, b) => {
      const d = dir === "desc" ? -1 : 1;
      return d * (a.setups.length - b.setups.length || a.symbol.localeCompare(b.symbol));
    });
    return out;
  }, [rows, readiness, dir]);

  if (error) return <div className="satmaps-panel satmaps-error" role="alert"><h2>Events unavailable</h2><p>{error}</p></div>;

  return (
    <section className="satmaps-view" aria-label="Setups">
      <div className="satmaps-panel">
        <h2>Setups — one queue of declared detector hits</h2>
        <p className="satmaps-hint">
          Each row is a name in the 32-name frozen cohort whose detectors fired this session. The events
          store also declares a separate Golden list over a wider universe; none of this session's cohort
          names carries that flag, so the Golden filter is empty for this cohort — shown as empty rather
          than relabelled. No view-local scoring.
        </p>
        <div className="satmaps-controls">
          <SegmentedControl
            label="Readiness"
            options={[
              { value: "all", label: "All" },
              { value: "golden", label: "Golden" },
              { value: "regular", label: "Regular" },
            ]}
            value={readiness}
            onValueChange={(v: string) => setReadiness(v)}
          />
          <SegmentedControl
            label="Order"
            options={[{ value: "desc", label: "Most hits first" }, { value: "asc", label: "Fewest hits first" }]}
            value={dir}
            onValueChange={(v: string) => setDir(v as "asc" | "desc")}
          />
        </div>
        <table className="satmaps-stat satmaps-num" style={{ width: "100%" }}>
          <thead>
            <tr><th>Symbol</th><th>Industry</th><th>Price</th><th>Setups (declared)</th></tr>
          </thead>
          <tbody>
            {rows.length === 0 && !events && <tr><td colSpan={4}>Loading events…</td></tr>}
            {rows.length === 0 && events && <tr><td colSpan={4}>No detector hits declared for this session.</td></tr>}
            {filtered.map((r) => (
              <tr key={r.symbol}>
                <th scope="row">
                  <button type="button" className="satmaps-chip satmaps-num" onClick={() => onOpenSymbol(r.symbol)}>{r.symbol}</button>
                </th>
                <td>{r.industry ?? "—"}</td>
                <td>{fmtNum(r.px ?? null)}</td>
                <td>
                  {r.setups.join(", ")}
                  {r.golden ? <span className="satmaps-tag satmaps-tag-top" style={{ marginLeft: 8 }}>Golden</span> : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="satmaps-hint" style={{ marginTop: 12 }}>
          Rows shown: {filtered.length} of {rows.length} names with declared hits · readiness filter and
          ordering change only this display; membership and values stay as the pack declares.
        </p>
      </div>
    </section>
  );
}
