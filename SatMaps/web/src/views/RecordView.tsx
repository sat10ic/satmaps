import { useEffect, useMemo, useState } from "react";
import { loadJson, type EventsStore } from "@/lib/stores";
import SegmentedControl from "@/components/arc/segmented-control/segmented-control";
import { fmtNum, type Pack } from "@/lib/pack";

type Board = "ep" | "listings" | "golden";
type Row = { symbol: string; date: string; label: string; detail: string; kind: Board };

/* Record = the event board over the same frozen events store. Explicit date and
   population scope at the top (the horizon-honesty rule from the Record audit);
   three declared populations, no pooled fallback. */
export function RecordView({ pack, onOpenSymbol }: { pack: Pack; onOpenSymbol: (s: string) => void }) {
  const [events, setEvents] = useState<EventsStore | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [board, setBoard] = useState<Board>("ep");
  const [dir, setDir] = useState<"desc" | "asc">("desc");

  useEffect(() => {
    loadJson<EventsStore>("/data/rts_events.json").then(setEvents).catch((e: unknown) => setError(e instanceof Error ? e.message : String(e)));
  }, []);

  const pxBySymbol = useMemo(() => new Map(pack.units.map((u) => [u.symbol, u])), [pack]);

  const rows = useMemo<Row[]>(() => {
    if (!events) return [];
    const out: Row[] = [];
    if (board === "ep") {
      for (const [symbol, ev] of Object.entries(events.cohort)) {
        const ep = ev.ep;
        if (!ep?.filing_day) continue;
        out.push({
          symbol,
          date: ep.filing_day,
          label: `${ep.quarter_label ?? ""} ${ep.company_name ?? ""}`.trim() || symbol,
          detail: [
            ep.timing ? `filed ${ep.timing.toLowerCase()} market hours` : null,
            ep.quality ? `quality ${ep.quality.toLowerCase()}` : null,
            ep.market_cap ? `mcap ₹${fmtNum(ep.market_cap, 0)} Cr (${ep.cap_type ?? ""})` : null,
            ep.eps_yoy != null ? `EPS yoY +${fmtNum(ep.eps_yoy, 0)}%` : null,
          ].filter(Boolean).join(" · "),
          kind: "ep",
        });
      }
    } else if (board === "listings") {
      for (const l of events.listings) {
        out.push({
          symbol: l.symbol,
          date: l.listing_date,
          label: l.symbol,
          detail: `${l.sessions_since_listing} sessions since listing · source ${l.source} · in-cohort: ${l.in_cohort ? "yes" : "no"}`,
          kind: "listings",
        });
      }
    } else {
      for (const symbol of events.golden_strict) {
        const ev = events.cohort[symbol];
        const u = pxBySymbol.get(symbol);
        out.push({
          symbol,
          date: events.asof,
          label: symbol,
          detail: ev?.ep?.company_name ? ev.ep.company_name : (u ? `${u.industry}` : "cohort event"),
          kind: "golden",
        });
      }
    }
    return out;
  }, [events, board, pxBySymbol]);

  const sorted = useMemo(
    () => [...rows].sort((a, b) => (dir === "asc" ? a.date.localeCompare(b.date) : b.date.localeCompare(a.date)) || a.symbol.localeCompare(b.symbol)),
    [rows, dir],
  );

  if (error) return <div className="satmaps-panel satmaps-error" role="alert"><h2>Events unavailable</h2><p>{error}</p></div>;

  return (
    <section className="satmaps-view" aria-label="Record">
      <div className="satmaps-panel">
        <h2>Record — event board</h2>
        <p className="satmaps-hint">
          Population and date scope are stated per board and are never pooled: this store's as-of is
          {" "}<strong>{events?.asof ?? "…"}</strong> and each row carries its own exact date. Open a name
          for its detail.
        </p>
        <div className="satmaps-controls">
          <SegmentedControl
            label="Board"
            options={[
              { value: "ep", label: `EP filings (${rows.filter((r) => r.kind === "ep").length || (events ? "—" : "…")}${board === "ep" ? ` = ${sorted.length}` : ""})` },
              { value: "listings", label: `New listings ${board === "listings" ? `(${sorted.length})` : ""}` },
              { value: "golden", label: `Golden strict ${board === "golden" ? `(${sorted.length})` : ""}` },
            ]}
            value={board}
            onValueChange={(v: string) => setBoard(v as Board)}
          />
          <SegmentedControl
            label="Order"
            options={[{ value: "desc", label: "Newest first" }, { value: "asc", label: "Oldest first" }]}
            value={dir}
            onValueChange={(v: string) => setDir(v as "asc" | "desc")}
          />
        </div>
        <table className="satmaps-stat satmaps-num" style={{ width: "100%" }}>
          <thead>
            <tr><th>Date</th><th>Name</th><th>What was declared</th></tr>
          </thead>
          <tbody>
            {!events && <tr><td colSpan={3}>Loading events…</td></tr>}
            {events && sorted.length === 0 && <tr><td colSpan={3}>No events on this board for the store's as-of date.</td></tr>}
            {sorted.map((r, i) => (
              <tr key={`${r.symbol}-${r.date}-${i}`}>
                <th scope="row">{r.date}</th>
                <td>
                  <button type="button" className="satmaps-chip satmaps-num" onClick={() => onOpenSymbol(r.symbol)}>{r.symbol}</button>
                </td>
                <td>
                  <strong>{r.label}</strong>
                  {r.detail ? <span> · {r.detail}</span> : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="satmaps-hint" style={{ marginTop: 12 }}>
          Provenance: {events?.attribution_id ?? "…"}. Rows: {sorted.length}. Every unavailable field the
          pack declares stays unavailable here — never zero-filled.
        </p>
      </div>
    </section>
  );
}
