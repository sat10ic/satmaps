import { useMemo, useState } from "react";
import { SortableDataTable, type DataColumn } from "@/components/arc/sortable-data-table/sortable-data-table";
import { FilterToolbar, type FilterChip, type FilterField } from "@/components/arc/filter-toolbar/filter-toolbar";
import { territoryMetric, fmtNum, type Pack, type Territory } from "@/lib/pack";

type Row = Territory & Record<string, unknown>;

const NUM_COLS: { key: string; label: string; digits?: number; suffix?: string }[] = [
  { key: "median_rs63_pp", label: "3-mo strength (median, pp)", digits: 2 },
  { key: "median_rs20_pp", label: "3-wk strength (median, pp)", digits: 2 },
  { key: "turnover_cr", label: "Traded value (₹ Cr)", digits: 1 },
  { key: "member_count", label: "Names", digits: 0 },
  { key: "with_setup", label: "With setup", digits: 0 },
  { key: "richness", label: "Tier", digits: 0 },
];

/* Distinct comparison table (the matrix rebuild demand): metric columns over one
   grain, filtering by chips, visible sort, and export of exactly the shown rows. */
export function MatrixView({ pack }: { pack: Pack }) {
  const [chips, setChips] = useState<FilterChip[]>([]);
  const [sort, setSort] = useState<{ key: string; direction: "asc" | "desc" } | null>(null);

  const tiers = useMemo(
    () => Array.from(new Set(pack.territories.map((t) => String(t.richness)))).sort(),
    [pack],
  );

  const fields: FilterField[] = useMemo(
    () => [
      { id: "tier", label: "Richness tier", options: tiers.map((t) => ({ value: t, label: `Tier ${t}` })) },
      {
        id: "industry",
        label: "Industry",
        options: pack.territories.map((t) => ({ value: t.name, label: t.name })).slice(0, 50),
      },
    ],
    [pack, tiers],
  );

  const rows = useMemo(() => {
    let out: Row[] = pack.territories.map((t) => ({ ...t }) as Row);
    for (const chip of chips) {
      // Arc's FilterToolbar passes the option's LABEL as chip.value (row.label),
      // so the comparison is label-based; keep it in one place here.
      if (chip.id === "tier") out = out.filter((t) => `Tier ${t.richness}` === chip.value);
      if (chip.id === "industry") out = out.filter((t) => t.name === chip.value);
    }
    if (sort) {
      const col = NUM_COLS.find((c) => c.key === sort.key);
      const key = col ? col.key : "name";
      out = [...out].sort((a, b) => {
        if (key === "name") {
          return sort.direction === "asc"
            ? String(a.name).localeCompare(String(b.name))
            : String(b.name).localeCompare(String(a.name));
        }
        const av = Number(a[key]), bv = Number(b[key]);
        const an = Number.isFinite(av), bn = Number.isFinite(bv);
        if (an && bn) return sort.direction === "asc" ? av - bv : bv - av;
        if (an) return sort.direction === "asc" ? -1 : 1;
        if (bn) return sort.direction === "asc" ? 1 : -1;
        return 0;
      });
    }
    return out;
  }, [pack, chips, sort]);

  const columns: DataColumn<Row>[] = useMemo(
    () => [
      { key: "name", label: "Industry", sortable: true, width: 260 },
      ...NUM_COLS.map((c) => ({
        key: c.key,
        label: c.label,
        sortable: true,
        numeric: true,
        render: (v: unknown) => fmtNum(Number(v), c.digits ?? 2),
      })),
    ],
    [],
  );

  function exportCsv() {
    const header = ["industry", ...NUM_COLS.map((c) => c.key)];
    const lines = rows.map((r) => [r.name, ...NUM_COLS.map((c) => (r[c.key] == null ? "" : String(r[c.key])))]);
    const csv = [header, ...lines].map((cells) => cells.map((s) => `"${s.replace(/"/g, '""')}"`).join(",")).join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `satmaps_matrix_${pack.session}_${rows.length}rows.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section className="satmaps-view" aria-label="Matrix">
      <div className="satmaps-panel">
        <h2>Matrix — compare industries</h2>
        <p className="satmaps-hint">Click a column header to sort; filters above narrow the rows; CSV exports exactly what is shown.</p>
        <FilterToolbar
          filters={chips}
          onRemove={(id) => setChips((c) => c.filter((f) => f.id !== id))}
          onClearAll={() => setChips([])}
          addFilter={{ fields, onAdd: (chip) => setChips((c) => [...c.filter((f) => f.id !== chip.id), chip]) }}
        >
          <button type="button" className="satmaps-btn" onClick={exportCsv}>
            Export shown ({rows.length})
          </button>
        </FilterToolbar>
        <SortableDataTable
          rows={rows}
          columns={columns}
          rowKey={(r) => r.id}
          onSortChange={(s) => setSort(s)}
          caption={`Industry comparison table, ${rows.length} industries, session ${pack.session}`}
        />
      </div>
    </section>
  );
}
