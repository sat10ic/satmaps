/* Loaders for the remaining frozen stores (all exported from design/build/desk.html
   with their attribution ids intact): OHLC candles, RMV/rvol histories, tracker
   metrics, and the event board (EP filings, listings, golden detector). */

export type OhlcBar = { t: string; o: number; h: number; l: number; c: number; v: number };

export type OhlcStore = {
  attribution_id: string;
  asof: string;
  source: string;
  bars: Record<string, OhlcBar[]>;
  missing: unknown[];
};

export type HistoryStore = {
  attribution_id: string;
  asof: string;
  dates: string[];
  symbols: Record<string, {
    rmv: number[]; rmv_tight: boolean[]; rmv_ultra: boolean[];
    rvol20?: number[]; rs63_pp?: number[];
  }>;
};

export type MetricsStore = {
  attribution_id: string;
  asof: string;
  note: string;
  symbols: Record<string, {
    adrmax?: number; adrmaxPct?: number; rangeVsAdrMax?: number; thrustRange?: boolean;
    atrMult50?: number; chop?: number; vscr?: number; tiRatio?: number; tiScalar?: number; tiRegime?: string;
    rmvByDate?: Record<string, number>;
  }>;
};

export type EpInfo = {
  filing_day?: string; timing?: string; quarter_label?: string; period_end?: string;
  company_name?: string; quality?: string; market_cap?: number; cap_type?: string; eps_yoy?: number;
  [k: string]: unknown;
};

export type CohortEvent = {
  golden: boolean;
  detectorHits: { n: number; list: string[] };
  ep?: EpInfo;
  [k: string]: unknown;
};

export type EventsStore = {
  attribution_id: string;
  asof: string;
  golden: string[];
  golden_def: string;
  golden_strict_def: string;
  golden_strict: string[];
  cohort: Record<string, CohortEvent>;
  listings: { symbol: string; listing_date: string; sessions_since_listing: number; in_scan: boolean; in_cohort: boolean; source: string; available_at: string; [k: string]: unknown }[];
  unavailable: { symbol: string; field: string; reason: string }[];
};

export async function loadJson<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`);
  return (await r.json()) as T;
}
