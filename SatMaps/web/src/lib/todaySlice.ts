// Types and pure helpers for the Today screen. Data comes from web/public/data/today_slice.json,
// written by web/tools/export_today_slice.cjs from the legacy build (read-only).

export const PERIODS = ["1D", "3D", "5D", "7D", "14D", "1M", "3M", "6M"] as const;
export type Period = (typeof PERIODS)[number];
export const PERIOD_WORDS: Record<Period, string> = {
  "1D": "today", "3D": "3 days", "5D": "1 week", "7D": "7 days", "14D": "2 weeks", "1M": "1 month", "3M": "3 months", "6M": "6 months",
};

export interface WinStat { median: number | null; legacyMedian: number | null; up: number; n: number; tw?: number | null; lead?: number | null; spread?: number | null; upPct?: number | null }
export interface Plan {
  family: string | null; pattern: string | null; entry: number | null; pivot: number | null; stop: number | null; target: number | null;
  stopPct: number | null; distPct: number | null; rr: number | null; entryState: string | null; style: string | null; styleNote: string | null;
  shares: number | null; riskRupees: number | null; capital: number | null; riskPct: number | null; refuseReason: string | null;
  flags: string[]; withheld: boolean; withheldReason: string | null; gate: { passed: boolean; reason: string | null; tier: string | null } | null;
}
export interface Row {
  s: string; px: number | null; sub: string; ind: string; sector: string; ret: Record<Period, number | null>; seq: (number | null)[];
  rs63Pctile: number | null; rs20Pctile: number | null; adtvCr: number | null; rvol20: number | null; distHi: number | null;
  hazards: string[]; setups: string[]; ipo: boolean; rmv?: number | null; listed?: string | null;
  glyphs?: { k: string; t: string }[]; thin?: { adtvCr: number | null; floor: number } | null; id?: IdFacts;
  reactor?: number | null; reactorSurge?: boolean; reactorDir?: string | null; reactorStreak?: number; reactorHist?: [string, number, string][]; stage: string | null; above50: boolean | null; above200: boolean | null; plan: Plan | null;
}
export interface Group {
  name: string; sector: string | null; ind: string | null; count: number; state: string | null; turnoverCr: number | null; volumeX: number | null;
  vsMarket1M: number | null; rel: Record<string, number | null>; legacyRank3M: number | null; legacyRank1M: number | null; concentration: string | null;
  win: Record<Period, WinStat>; members: string[]; seq20?: [string, number | null][]; up20?: [string, number | null, number | null][];
  surgeShare?: number | null; reactorTop?: [string, number] | null; relTw?: Record<string, number | null>; vsMarketTw1M?: number | null; seq20tw?: [string, number | null][]; reactor?: number | null; reactorN?: number; reactorMax?: number | null; surgeN?: number; surgeAccum?: number; surgeDist?: number; surge5N?: number;
}
export interface Move {
  kind: string; lane: string; sym: string | null; theme: string | null; top: boolean; c7: number | null; c21: number | null; c63: number | null; c126: number | null;
  rs63Pctile: number | null; stageTxt: string | null; stageSessions: number | null; planFamily: string | null; distHi: number | null; hazards: string[];
  adtvCr: number | null; liquid: boolean | null; near: boolean;
}
export interface MbiDay {
  date: string; score: number; dayColour: string; carried: boolean; warning: boolean;
  cols: Record<string, number>; colours: Record<string, string>; scores?: Record<string, number>;
}
export type Candle = [number, number, number, number, number, string];
export interface Slice {
  session: string; source: string;
  statRow: { regime: string; substate: string; sessionsSinceFlip: number; flipSession: string; breadthEnergy: number | null; breadthEnergyRaw: { band?: string } | null;
    advances: number; declines: number; netBreadth: number; above50: number; above20: number; above200: number; above50Spark: (number | null)[]; medianReturn: number; n500?: Record<string, number | null>; upPct?: Record<string, number | null>; n500Date?: string;
    openRisk: number; surveillance: number | null };
  mbiDays: MbiDay[]; callScore: string | null; positions: unknown[];
  fzHeader: { since?: string; n?: number } | null;
  groups: { theme: Group[]; industry: Group[] }; rows: Row[]; moves: Move[];
  plans: { sym: string; plan: Plan | null; last20: Candle[] }[];
  legacyCounts: Record<string, number>; attribution: Record<string, unknown>;
}

/* One state label everywhere. It is the legacy builder's group state (build_theme_matrix.py:9767), which the
   legacy drawer showed. The legacy card instead showed a breadth word (strong >= 65% of members up in the window,
   fading <= 35%), which is why one group read STRONG on its card and EMERGING in its panel. Breadth is now shown
   as a number and a bar, never as a state word. */
export const STATE_LABEL: Record<string, { word: string; tone: "up" | "down" | "flat" | "warn"; plain: string }> = {
  LEADING: { word: "Leading", tone: "up", plain: "Beats the market over 1 month by 2 points or more, 65% or more of its stocks rose, and volume is 1.2x usual or more." },
  EMERGING: { word: "Gaining", tone: "up", plain: "Beats the market over 1 month, with volume at or above usual." },
  NEUTRAL: { word: "Steady", tone: "flat", plain: "Close to the market over 1 month." },
  FADING: { word: "Fading", tone: "down", plain: "Trails the market over 1 month by more than 2 points." },
  LOW_SAMPLE: { word: "Few stocks", tone: "warn", plain: "Fewer than 4 stocks, so the group reading is weak." },
};
export const stateOf = (s: string | null) => STATE_LABEL[s ?? ""] ?? { word: "No state", tone: "flat" as const, plain: "The legacy build has no state for this group." };

/* Rising inflow (plain words):
   Rank every group by the money-weighted return of its stocks over 3 months, 1 month, 1 week and today (rank 1 = best).
   A group has "rising inflow" when
     1. its rank gets better at each step: 1 month is better than 3 months, and 1 week is better than 1 month,
     2. it climbed at least 15% of the list from 3 months to 1 week (for 185 groups: 28 places),
     3. today's rank is no worse than its 3-month rank, and
     4. at least half of its stocks rose over the week, and it has 3 or more stocks.
   The arrow shows places climbed from 3 months to 1 week. */
export interface Flow { r3M: number | null; r1M: number | null; r5D: number | null; r1D: number | null; climb: number | null; rising: boolean }
export function computeFlow(groups: Group[]): Map<string, Flow> {
  const rankBy = (p: Period) => {
    const list = groups.filter((g) => g.win[p]?.lead != null)
      .sort((a, b) => (b.win[p].lead as number) - (a.win[p].lead as number));
    const m = new Map<string, number>(); list.forEach((g, i) => m.set(g.name, i + 1)); return m;
  };
  const R3 = rankBy("3M"), R1 = rankBy("1M"), R5 = rankBy("5D"), RD = rankBy("1D");
  const minClimb = Math.ceil(groups.length * 0.15);
  const out = new Map<string, Flow>();
  for (const g of groups) {
    const r3M = R3.get(g.name) ?? null, r1M = R1.get(g.name) ?? null, r5D = R5.get(g.name) ?? null, r1D = RD.get(g.name) ?? null;
    const climb = r3M !== null && r5D !== null ? r3M - r5D : null;
    const w = g.win["5D"];
    const rising = g.count >= 3 && r3M !== null && r1M !== null && r5D !== null && r1D !== null && climb !== null
      && r1M < r3M && r5D < r1M && climb >= minClimb && r1D <= r3M && w.n > 0 && w.up / w.n >= 0.5;
    out.set(g.name, { r3M, r1M, r5D, r1D, climb, rising });
  }
  return out;
}

export const fmtPct = (v: number | null | undefined, d = 2) => (v === null || v === undefined ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d) + "%");
export const fmtPp = (v: number | null | undefined) => (v === null || v === undefined ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1));
export const tone = (v: number | null | undefined) => (v === null || v === undefined || v === 0 ? "flat" : v > 0 ? "up" : "down");
export const fmtNum = (v: number | null | undefined, d = 2) => (v === null || v === undefined ? "–" : v.toLocaleString("en-IN", { maximumFractionDigits: d, minimumFractionDigits: d }));

/* The bold rail line. Same decision table as legacy today.js t2Sentence (DESK_V2 A4.4), in short plain words. */
export function adviceFor(d: MbiDay | undefined, regime: string): { line: string; legacy: string } {
  const T = {
    GREEN_BEAR: ["Careful start: half size, up to 3 new trades.", "Early green; BEAR: use half size, up to 3 new trades, strong-close entry (E2)."],
    GREEN_OTHER: ["Green light: normal size, up to 5 new trades.", "Early green otherwise: normal size, up to 5 new trades, break-trigger entry (E1) or strong-close entry (E2)."],
    STILL_GREEN: ["Hold course: normal size, no chasing.", "Green state continues: normal size; do not chase an entry."],
    STILL_RED: ["Go slow: small size, buy only on pullbacks.", "Red state continues: small size; retest-price entries only (E3)."],
    RED_OR_WARNING: ["Stay defensive: small size, 3 new trades at most, or sit out.", "Red day or warning: small size, at most 3 new trades, retest-price entries only (E3), or stay out."],
  } as const;
  let k: keyof typeof T | null = null;
  if (!d) return { line: "No market-health data today.", legacy: "MBI data unavailable." };
  if (d.warning) k = "RED_OR_WARNING";
  else if (d.dayColour === "RED") k = d.carried ? "STILL_RED" : "RED_OR_WARNING";
  else if (d.dayColour === "GREEN") k = d.carried ? "STILL_GREEN" : regime === "BEAR" ? "GREEN_BEAR" : "GREEN_OTHER";
  if (!k) return { line: "No advice for the first day.", legacy: "First session: no prior day colour." };
  return { line: T[k][0], legacy: T[k][1] };
}

export const REGIME_WORDS: Record<string, string> = {
  BEAR: "Most stocks are below their 50-day average. The market is falling.",
  BULL: "Most stocks are above their 50-day average. The market is rising.",
  CHOP: "Stocks are split. The market has no clear direction.",
};

export const HEALTH_COLS: { key: string; short: string; plain: string }[] = [
  { key: "r10", short: "10D", plain: "10-day up/down ratio" },
  { key: "r20", short: "20D", plain: "20-day up/down ratio" },
  { key: "r50", short: "50D", plain: "Stocks above 50-day average" },
  { key: "r200", short: "200D", plain: "Stocks above 200-day average" },
  { key: "nhnl", short: "HI−LO", plain: "New 52-week highs minus new lows" },
  { key: "r45", short: "BIG", plain: "Big movers up vs down" },
];

export const HAZARD_WORDS: Record<string, string> = {
  T2T: "Trade-to-trade: no intraday trading",
  CIRCUIT_2PCT: "Price limit 2% a day",
  CIRCUIT_5PCT: "Price limit 5% a day",
  CIRCUIT_10PCT: "Price limit 10% a day",
  THIN: "Low daily turnover",
};

/* Preview colour scale for chip strips and the 20-day strip: pale for small moves, full green/red at 4% or more. */
export function moveColour(v: number | null | undefined): string | undefined {
  if (v === null || v === undefined || !Number.isFinite(v) || Math.abs(v) < 0.05) return undefined;
  const k = Math.min(1, Math.abs(v) / 4) * 0.85 + 0.15;
  const [r, g, b] = v > 0 ? [0, 122, 80] : [200, 16, 46];
  const mix = (c: number) => Math.round(255 + (c - 255) * k);
  return `rgb(${mix(r)},${mix(g)},${mix(b)})`;
}

/* ---------- Identifier glyphs: design/previews/newsprint_lab.html #s20 (spec 6.3) ----------
   Top-right of the chip, at most 2, priority EP > IPO > E > square. Thin dot is separate and not counted.
   EP-E = EP with results filed <= 10 sessions ago (Lab rule). Missing field -> no glyph, never inferred. */
export interface IdFacts { ep: boolean; epSetups: string[]; epGapPct: number | null; epRvol: number | null; eSess: number | null; eDate: string | null; eQuality: string | null;
  ipo: boolean; ipoSess: number | null; ipoOrigin: string | null; ipoIdentity: string | null; otherSetup: boolean }
export interface Glyph { kind: "ep" | "ipo" | "sme" | "e" | "setup"; label: string; tip: string; muted: boolean }
export function glyphsFor(r: Row): Glyph[] {
  const i = r.id; if (!i) return [];
  const out: Glyph[] = [];
  const epE = i.ep && i.eSess !== null && i.eSess <= 10;
  if (i.ep) out.push({ kind: "ep", label: epE ? "EP·E" : "EP", muted: false, tip: "Episodic pivot: a big news-driven jump." + (i.epGapPct !== null ? ` Gap ${i.epGapPct > 0 ? "+" : ""}${i.epGapPct.toFixed(1)}%.` : "") + (i.epRvol !== null ? ` Volume ${i.epRvol.toFixed(1)}x usual.` : "") + (epE ? ` With results filed ${i.eSess} sessions ago.` : "") });
  if (i.ipo && i.ipoSess !== null && i.ipoSess <= 60) { const sme = i.ipoOrigin === "sme"; const muted = !i.ipoIdentity;
    out.push({ kind: sme ? "sme" : "ipo", label: sme ? "IPO SME" : "IPO", muted, tip: `New listing: listed ${r.listed ?? "?"} (${i.ipoSess} sessions ago).` + (sme ? " SME board." : "") + (muted ? " Flag only, not in identity file." : "") }); }
  if (i.eSess !== null && i.eSess <= 10 && !epE) out.push({ kind: "e", label: "E", muted: false, tip: `Results filed ${i.eDate} (${i.eSess} sessions ago). Feed quality: ${i.eQuality ?? "unknown"}.` });
  if (i.otherSetup) out.push({ kind: "setup", label: "■", muted: false, tip: "Setup present: " + r.setups.join(", ").toLowerCase().replace(/_/g, " ") });
  return out;
}
/** Thin dot only under Rs 50 lakh a day; 0.5-2 Cr is a tooltip note. */
export const THIN_DOT_CR = 0.5;

/* ---------- Reactor Scale (unidesk activity.py) ----------
   score = 1.165*q + 1.046*d + 1.152*(q*d)^0.84 - 0.214, q = trade size vs 20-day usual, d = delivery % vs 19-day usual.
   A usual day (q = d = 1) scores about 3.15. Surge = 5.0 or more (builder REACTOR_SURGE_THRESHOLD; legacy UI's 1.8 is not used). */
export const REACTOR_USUAL = 3.15;
export const REACTOR_SURGE = 5.0;
export const REACTOR_MAX = 6;
export function reactorWord(v: number | null | undefined): { word: string; colour: string } {
  if (v === null || v === undefined) return { word: "No data", colour: "var(--ink-muted)" };
  if (v < 2.5) return { word: "Quiet", colour: "var(--ink-muted)" };
  if (v < 4) return { word: "Usual", colour: "var(--ink)" };
  if (v < REACTOR_SURGE) return { word: "Busy", colour: "var(--text)" };
  return { word: "Surge", colour: "var(--text)" };
}
export const REACTOR_PLAIN = "Reactor = unusual-activity score. It rises when trades are bigger than usual and more shares are taken for delivery. A usual day scores about 3.15; 5.0 or more is a surge. It does not say buy or sell: on a surge day, closed strong = close above the day's average price, closed weak = below.";

/* Emerging: theme with 3+ stocks, climbing the ranks (3M -> 1W), busier than usual (20%+ of stocks surging, or 2+ stocks surging and closing strong),
   with strong closes at least matching weak ones. Busiest first. */
export function emergingThemes(groups: Group[], flow: Map<string, Flow>): Group[] {
  return groups.filter((g) => { const f = flow.get(g.name); return g.count >= 3 && g.surgeShare != null && f?.climb != null && f.climb > 0
      && ((g.surgeShare ?? 0) >= 20 || (g.surgeAccum ?? 0) >= 2) && (g.surgeAccum ?? 0) >= (g.surgeDist ?? 0); })
    .sort((a, b) => (b.surgeShare ?? 0) - (a.surgeShare ?? 0) || (flow.get(b.name)?.climb ?? 0) - (flow.get(a.name)?.climb ?? 0));
}
