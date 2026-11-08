/* RTS payload data layer — the pack is the frozen real SatMaps payload
(window.RTS from design/build/desk.html, exported with attribution intact). */

export type ReplayRow = {
  session: string;
  px: number;
  rs63_pp: number;
  rs20_pp: number;
  rvol20: number;
  adtv_cr: number;
  above50: boolean;
  setups: string[];
};

export type Pillar = { n: number; key: string; label: string; state: string; value: string; lit: boolean; provenance?: string; note?: string };

export type Unit = {
  symbol: string;
  industry: string;
  sub_industry: string;
  px: number;
  c1: number;
  rs20_pp: number;
  rs63_pp: number;
  rs20_pctile: number;
  rs63_pctile: number;
  rvol20: number;
  adtv_cr: number;
  adr20?: number;
  atrp20?: number;
  accel5?: number;
  above20?: boolean;
  above50?: boolean;
  above200?: boolean;
  setups: string[];
  base_hi?: number;
  base_lo?: number;
  hist_sessions?: number;
  dist_hi?: number;
  industry_rank?: { industry: string; rank_within_industry: number; industry_universe_size: number };
  replay?: ReplayRow[];
  base_depth_pct?: number | null;
  composites?: { coil: number | null; accum: number | null; thrust: number | null };
  pillars?: Pillar[];
  [k: string]: unknown;
};

export type SubTerritory = {
  id: string;
  name: string;
  parent: string;
  members: string[];
  member_count: number;
  median_rs63_pp: number;
  richness: number;
  provenance?: Record<string, string>;
};

export type Territory = {
  id: string;
  name: string;
  members: string[];
  member_count: number;
  median_rs63_pp: number;
  median_rs63_pctile: number;
  median_rs20_pp: number;
  turnover_cr: number;
  with_setup: number;
  richness: number;
  sub_territories: SubTerritory[];
  provenance?: Record<string, string>;
};

export type Pack = {
  attribution_id: string;
  session: string;
  sessions: string[];
  regime: { session: string; regime: "BEAR" | "BULL" | "CHOP"; substate: string; breadth_above50: number };
  territories: Territory[];
  units: Unit[];
  source_disclosure: string;
  universe: { basis: string; industries_covered: number; industries_excluded: number; symbols_in_cohort: number; symbols_excluded: number };
};

/* Ordering — defined here once, used by every view (owner ask: ascending AND
   descending ordering of themes/sectors/industries). */
export type Dir = "asc" | "desc";

export function cmpNum(dir: Dir): (a: number, b: number) => number {
  return dir === "asc" ? (a, b) => a - b : (a, b) => b - a;
}

export function cmpStr(dir: Dir): (a: string, b: string) => number {
  const c = new Intl.Collator("en", { sensitivity: "base" });
  return dir === "asc" ? (a, b) => c.compare(a, b) : (a, b) => c.compare(b, a);
}

/* Stable ordering: value compare, ties broken by name; index as the final tie.
   Nulls sort to the far end in both directions and stay null — no zero fill. */
export function orderRows<K>(
  rows: readonly K[],
  value: (row: K) => number | null,
  dir: Dir,
  name: (row: K) => string = () => "",
): K[] {
  const withIdx = rows.map((row, i) => ({ row, v: value(row), n: name(row), i }));
  const nullsMin = dir === "asc";
  withIdx.sort((a, b) => {
    const av = a.v, bv = b.v;
    if (av == null && bv == null) return cmpStr("asc")(a.n, b.n) || a.i - b.i;
    if (av == null) return nullsMin ? -1 : 1;
    if (bv == null) return nullsMin ? 1 : -1;
    return cmpNum(dir)(av, bv) || cmpStr("asc")(a.n, b.n) || a.i - b.i;
  });
  return withIdx.map((x) => x.row);
}

/* Card metric catalogue shared by Today and Compare (label + exact pack semantics). */
export type MetricKey = "median_rs63_pp" | "median_rs20_pp" | "turnover_cr" | "member_count" | "richness";

export const territoryMetric: Record<MetricKey, { label: string; unit: string; value: (t: Territory) => number | null }> = {
  median_rs63_pp: { label: "3-mo relative strength (median)", unit: "pp", value: (t) => t.median_rs63_pp },
  median_rs20_pp: { label: "3-wk relative strength (median)", unit: "pp", value: (t) => t.median_rs20_pp },
  turnover_cr: { label: "Traded value today", unit: "₹ Cr", value: (t) => (t.turnover_cr > 0 ? t.turnover_cr : null) },
  member_count: { label: "Names in cohort", unit: "", value: (t) => t.member_count },
  richness: { label: "Declared richness tier", unit: "", value: (t) => t.richness },
};

export function fmtNum(v: number | null | undefined, digits = 2): string {
  if (v == null || !Number.isFinite(v)) return "—";
  return v.toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

/* Arc treemap node tree. Arc computes each branch's area as the SUM OF ITS LEAF
   VALUES, so the weights must sit at the leaves: value = the sub-industry's
   members' own traded value (unit.adtv_cr, a real declared input). Shade = 3-mo
   RS median. Area then means traded value at every level — never cohort count. */
export type TreemapLeaf = {
  id: string;
  label: string;
  value: number;
  color: number;
  children?: TreemapLeaf[];
};

export function packToTreemap(pack: Pack): TreemapLeaf {
  const bySymbol = new Map(pack.units.map((u) => [u.symbol, u]));
  return {
    id: "all",
    label: "All industries",
    value: 0, // recomputed by Arc from leaves
    color: 0,
    children: pack.territories.map((t) => ({
      id: t.id,
      label: t.name,
      value: 0,
      color: t.median_rs63_pp,
      children: t.sub_territories?.length
        ? t.sub_territories.map((s) => ({
            id: s.id,
            label: s.name,
            value: s.members.reduce((sum, sym) => sum + (bySymbol.get(sym)?.adtv_cr ?? 0), 0),
            color: s.median_rs63_pp,
          }))
        : [{ id: t.id + "::self", label: t.name, value: t.members.reduce((sum, sym) => sum + (bySymbol.get(sym)?.adtv_cr ?? 0), 0), color: t.median_rs63_pp }],
    })),
  };
}
