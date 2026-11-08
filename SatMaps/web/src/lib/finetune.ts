/* Screen Edge Finetune Shared Helpers (X1–X7) & Plain-Word Chip Kit (K1–K7).
 * Source: SatMaps/design/SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md §0.1–§0.2.
 */

import { face as glossaryFace } from "./glossary";

// ---------------------------------------------------------------------------
// X1: One plain-English regime word everywhere
// Words come from glossary.ts face() only (STRIKE -> "Bounce window", FLUSH -> "Sell-off day",
// RECOVERY -> "Recovering"). The legacy code name stays in the hover.
// ---------------------------------------------------------------------------
export interface RegimeWordOut {
  face: string;
  hover: string;
  code: string;
}

export function formatRegimeWord(state: string | null | undefined, day?: number | null): RegimeWordOut {
  const raw = (state ?? "UNKNOWN").toUpperCase();
  const dayTxt = day != null && day > 0 ? `, day ${day}` : "";
  switch (raw) {
    case "FLUSH":
    case "SELL_OFF":
      return {
        face: glossaryFace("FLUSH"),
        hover: `${glossaryFace("FLUSH")} (code: FLUSH): market sold off sharply; avoid aggressive new dip-buys.`,
        code: raw,
      };
    case "RECOVERY":
      return {
        face: `${glossaryFace("RECOVERING")}${dayTxt}`,
        hover: `${glossaryFace("RECOVERING")} (code: RECOVERY${dayTxt}): rebound under way; be selective.`,
        code: raw,
      };
    case "BOUNCE":
    case "STRIKE":
      return {
        face: `${glossaryFace("STRIKE")}${dayTxt}`,
        hover: `${glossaryFace("STRIKE")} (code: ${raw === "STRIKE" ? "STRIKE, legacy name" : "BOUNCE"}${dayTxt}): historically the best window for strong stocks that dipped.`,
        code: raw,
      };
    case "NORMAL":
      return {
        face: glossaryFace("NORMAL"),
        hover: `Normal regime (code: NORMAL): no recent flush or active bounce window in effect.`,
        code: raw,
      };
    case "UNKNOWN":
    default:
      return {
        face: "Unclear",
        hover: `Regime state unclear (code: ${raw}): insufficient data or undefined regime.`,
        code: raw,
      };
  }
}

// ---------------------------------------------------------------------------
// X2: One breadth print everywhere
// "N in 100" (raw % in hover; the box label says ABOVE 50-DAY AVG) or "N of 100 rose today"
// ---------------------------------------------------------------------------
export interface BreadthPrintOut {
  face: string;
  hover: string;
  count: number | null;
}

export function formatBreadthPrint(
  pct: number | null | undefined,
  kind: "above50" | "roseToday" = "above50"
): BreadthPrintOut {
  if (pct == null || !Number.isFinite(pct)) {
    return {
      face: kind === "above50" ? "breadth not read" : "breadth not read",
      hover: "Breadth data unavailable or uncomputed",
      count: null,
    };
  }
  const n = Math.round(pct);
  if (kind === "roseToday") {
    return {
      face: `${n} of 100 rose today`,
      hover: `${pct.toFixed(1)}% of stocks rose today across Nifty 500 universe.`,
      count: n,
    };
  }
  return {
    face: `${n} in 100`,
    hover: `${pct.toFixed(1)}% of stocks above their 50-day moving average.`,
    count: n,
  };
}

// ---------------------------------------------------------------------------
// X3: One session date helper
// formatSessionDate: keeps single canonical date on face, secondary sources in hover
// ---------------------------------------------------------------------------
export interface SessionDateOut {
  face: string;
  hover: string;
}

const MON_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function formatShortDate(isoDate: string | null | undefined): string {
  if (!isoDate || typeof isoDate !== "string") return "unknown date";
  const m = isoDate.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!m) return isoDate;
  const day = Number(m[3]);
  const monthIdx = Number(m[2]) - 1;
  const mon = MON_NAMES[monthIdx] ?? m[2];
  return `${day} ${mon}`;
}

export function formatSessionDate(
  sessionDate: string | null | undefined,
  secondarySources?: Record<string, string | null | undefined>
): SessionDateOut {
  const face = sessionDate ? `${formatShortDate(sessionDate)} · EOD` : "EOD";
  const secondaryEntries = Object.entries(secondarySources ?? {}).filter(([, v]) => v != null);
  let hover = sessionDate ? `Canonical trading session: ${sessionDate}` : "Session date not set";
  if (secondaryEntries.length > 0) {
    const secStrs = secondaryEntries.map(([k, v]) => `${k}: ${v}`);
    hover += ` · secondary sources: ${secStrs.join(", ")}`;
  }
  return { face, hover };
}

// ---------------------------------------------------------------------------
// X5: Zero data-blue outside ACT
// bluelaw compliance helper & caption scrubber
// ---------------------------------------------------------------------------
export function isDataBlueAllowed(isAct: boolean): boolean {
  return isAct === true;
}

export function sanitizeCaption(caption: string): string {
  return caption
    .replace(/blue\s*=\s*today/gi, "ink = today")
    .replace(/blue\s*=\s*listed/gi, "ink = listed")
    .replace(/blue\s*=\s*on the focus list/gi, "ink = on the Focus list")
    .replace(/blue\s*=\s*biggest/gi, "ink = biggest")
    .replace(/blue\s*=\s*constructive/gi, "ink = constructive")
    .replace(/blue\s*=\s*half or more/gi, "ink = half or more")
    .replace(/blue\s*ring/gi, "ink ring")
    .replace(/blue\s*frame/gi, "ink frame");
}

// ---------------------------------------------------------------------------
// X7: Unified maturity word
// "watch — not yet proven" instead of conflicting FAILED vs yes badges
// ---------------------------------------------------------------------------
export interface MaturityWordOut {
  face: string;
  hover: string;
  isProven: boolean;
}

export function formatMaturityWord(rawMaturity: string | null | undefined, isProven = false): MaturityWordOut {
  const norm = (rawMaturity ?? "").toUpperCase();
  if (isProven || norm === "SUPPORTED" || norm === "PROVEN") {
    return {
      face: "Proven",
      hover: `Maturity: Proven (${norm || "SUPPORTED"}). Passed machine validation gate.`,
      isProven: true,
    };
  }
  return {
    face: "watch — not yet proven",
    hover: `Maturity: ${rawMaturity || "unproven"}. Live test has not proven an edge.`,
    isProven: false,
  };
}

// ---------------------------------------------------------------------------
// K1–K7 Plain-word chip kit formatters with calm empty states
// ---------------------------------------------------------------------------

// K1: Lifecycle + maturity pair
export interface K1ChipOut {
  face: string;
  hover: string;
  lifecycle: string;
  maturity: string;
}

export function formatK1Chip(
  lifecycleState?: string | null,
  maturityState?: string | null,
  meta?: {
    lane?: string;
    strategy_version?: string;
    lifecycle_reason?: string;
    first_detected?: string;
    cycle?: number;
  }
): K1ChipOut {
  const lc = (lifecycleState ?? "WATCH").toUpperCase();
  const mt = (maturityState ?? "HISTORICALLY_STUDIED").toUpperCase();

  let lcFace = "Watch";
  if (lc === "ARMED") lcFace = "Watch · trigger set";
  else if (lc === "TRIGGERED") lcFace = "Triggered, not proven";
  else if (lc === "INVALIDATED") lcFace = "Avoid for now";
  else if (lc === "HOLD") lcFace = "Hold";
  else if (lc === "TRIM") lcFace = "Trim";
  else if (lc === "EXIT") lcFace = "Exit";

  let mtFace = "Not yet proven";
  if (mt === "HISTORICALLY_STUDIED") mtFace = "Studied, not live";
  else if (mt === "FORWARD_OBSERVED") mtFace = "Watching live";
  else if (mt === "SUPPORTED") mtFace = "Proven";
  else if (mt === "CONTRADICTED") mtFace = "Failed";

  const face = `${lcFace} · ${mtFace}`;
  const hoverParts = [
    `Lane: ${meta?.lane ?? "–"}`,
    `Strategy: ${meta?.strategy_version ?? "–"}`,
    `Reason: ${meta?.lifecycle_reason ?? "–"}`,
    `First detected: ${meta?.first_detected ?? "–"}`,
    `Cycle: ${meta?.cycle ?? 1}`,
  ];
  return {
    face,
    hover: hoverParts.join(" · "),
    lifecycle: lc,
    maturity: mt,
  };
}

// K2: Evidence glyphs (■ disclosed · ◇ inferred)
export function formatK2Evidence(
  kind: "disclosed" | "inferred" | string | null | undefined,
  reason: string,
  meta?: { ref?: string; source?: string; text?: string }
): { face: string; hover: string; glyph: string } {
  const glyph = kind === "disclosed" ? "■" : "◇";
  const face = `${glyph} ${reason}`;
  const hover = [
    `Kind: ${kind ?? "inferred"} (${glyph === "■" ? "disclosed filing/sast/deal" : "inferred from tape/delivery"})`,
    meta?.source ? `Source: ${meta.source}` : null,
    meta?.ref ? `Ref: ${meta.ref}` : null,
    meta?.text ? `Detail: ${meta.text}` : null,
  ]
    .filter(Boolean)
    .join(" · ");
  return { face, hover, glyph };
}

// K3: Flow word formatter (structure.json flow)
export interface K3FlowOut {
  face: string;
  hover: string;
  calm: boolean;
}

export function formatK3Flow(
  flow?: {
    fund_footprint?: boolean;
    promoter_conviction?: boolean;
    short_covering?: boolean;
    score?: number;
    basis?: string;
    pit_date?: string;
  } | null
): K3FlowOut {
  if (!flow) {
    return {
      face: "shape and flow reads: not built yet",
      hover: "structure.json is not served yet; flow reads pending EGE_W3",
      calm: true,
    };
  }
  const dateStr = flow.pit_date ? ` · public at ${flow.pit_date}` : "";
  const basisStr = flow.basis ? ` · basis: ${flow.basis}` : "";
  if (flow.promoter_conviction) {
    return {
      face: "promoter bought ■",
      hover: `Promoter bought (disclosed SAST filing)${basisStr}${dateStr}`,
      calm: false,
    };
  }
  if (flow.fund_footprint) {
    return {
      face: "funds added ■",
      hover: `Institutional funds added (disclosed bulk/block deal or holding filing)${basisStr}${dateStr}`,
      calm: false,
    };
  }
  if (flow.short_covering) {
    return {
      face: "short covering ◇",
      hover: `Short covering inferred from delivery and OI contraction${basisStr}${dateStr}`,
      calm: false,
    };
  }
  return {
    face: "normal flow",
    hover: `Flow is within own normal distribution${basisStr}${dateStr}`,
    calm: false,
  };
}

// K4: Shape word formatter (structure.json fired detectors)
export interface K4ShapeOut {
  face: string;
  hover: string;
  calm: boolean;
}

const SHAPE_PRIORITY = [
  "three_weeks_tight",
  "flag",
  "pennant",
  "cup_handle",
  "ma50_pullback",
  "ema50_break_retest",
  "breakout_confirmed",
  "inside_cluster",
  "order_block",
  "fvg",
  "choch",
  "choch_down",
  "bos",
  "gap_go_eod",
  "ma_reclaim_after_failed_bo",
] as const;

const SHAPE_NAMES: Record<string, string> = {
  three_weeks_tight: "3 weeks tight",
  flag: "flag",
  pennant: "pennant",
  cup_handle: "cup and handle",
  ma50_pullback: "50-MA pullback",
  ema50_break_retest: "50-EMA break-retest",
  breakout_confirmed: "breakout confirmed",
  inside_cluster: "inside cluster",
  order_block: "order block",
  fvg: "fair value gap",
  choch: "change of character",
  choch_down: "trend turned down",
  bos: "break of structure",
  gap_go_eod: "gap and go",
  ma_reclaim_after_failed_bo: "reclaim after failed breakout",
};

export function formatK4Shape(
  fired?: string[] | null,
  levels?: { price?: number; adrDistance?: number }
): K4ShapeOut {
  if (!fired || fired.length === 0) {
    return {
      face: "shape and flow reads: not built yet",
      hover: "structure.json is not served yet; shape detectors pending EGE_W3",
      calm: true,
    };
  }
  const match = SHAPE_PRIORITY.find((name) => fired.includes(name));
  if (!match) {
    // Only named shapes reach the face. Other detector names (mtf_ladder, volume_profile...) stay in the hover.
    // Face is empty: a name with no named shape gets an empty shape cell, not a word.
    return { face: "", hover: `No shape word fired. Detectors (untested): ${fired.join(", ")}`, calm: false };
  }
  const name = SHAPE_NAMES[match] ?? match;
  const lvlStr = levels?.price != null ? ` · ₹${levels.price}` : "";
  const adrStr = levels?.adrDistance != null ? ` · ${levels.adrDistance.toFixed(1)} ADR` : "";
  return {
    face: name,
    hover: `Detector: ${match} (untested)${lvlStr}${adrStr} · all fired: ${fired.join(", ")}`,
    calm: false,
  };
}

// K5: Lane ledger dot formatter
export interface K5LaneLedgerOut {
  dot: string;
  face: string;
  hover: string;
}

export function formatK5LaneLedger(stats?: {
  n?: number;
  netR?: number;
  ci?: [number, number];
  version?: string;
  firstSession?: string;
} | null): K5LaneLedgerOut {
  const n = stats?.n ?? 0;
  const net = stats?.netR ?? 0;
  const sign = net > 0 ? "+" : net < 0 ? "−" : "";
  const netStr = `${sign}${Math.abs(net).toFixed(1)}×`;
  const face = `paper n ${n}, net ${netStr}`;
  const ciStr = stats?.ci ? `[${stats.ci[0]}R, ${stats.ci[1]}R]` : "–";
  const hover = `Lane paper forward ledger: ${n} trades, net ${netStr} risk (95% CI ${ciStr}) · strategy: ${stats?.version ?? "v1"} · started ${stats?.firstSession ?? "–"}`;
  return { dot: "●", face, hover };
}

// K6: Study stamp formatter
export interface K6StudyOut {
  face: string;
  hover: string;
}

export function formatK6Study(study: {
  verdict: string;
  n?: number;
  ci?: [number, number];
  preregHash?: string;
  filePath?: string;
}): K6StudyOut {
  const ciStr = study.ci ? ` · 95% CI [${study.ci[0]}, ${study.ci[1]}]` : "";
  const nStr = study.n != null ? ` · n=${study.n}` : "";
  const hashStr = study.preregHash ? ` · prereg: ${study.preregHash}` : "";
  const fileStr = study.filePath ? ` · file: ${study.filePath}` : "";
  return {
    face: study.verdict,
    hover: `Study verdict: ${study.verdict}${nStr}${ciStr}${hashStr}${fileStr}`,
  };
}

// K7: Risk word formatter
export interface K7RiskOut {
  face: string;
  hover: string;
  isRisk: boolean;
}

export function formatK7Risk(risk?: {
  foBan?: boolean;
  asOf?: string;
  source?: string;
} | null): K7RiskOut | null {
  if (!risk || !risk.foBan) return null;
  return {
    face: "F&O ban",
    hover: `Market risk: under F&O ban (no fresh derivative leverage allowed) · as of ${risk.asOf ?? "latest"} · source: ${risk.source ?? "fo_ban.jsonl"}`,
    isRisk: true,
  };
}

// ---------------------------------------------------------------------------
// Study verdict stamp (K6, plus defect (d)).
// A study's own label (PROMISING, LIFT ONLY, CONFIRMED...) is a research label, not a proof.
// Positive labels never print a positive word on the face: they print the maturity word
// "Not yet proven" (glossary EXPERIMENTAL). Only the machine gate (SUPPORTED) prints "Proven".
// The study's own label and the numbers stay in the hover.
// ---------------------------------------------------------------------------
export interface StudyVerdictOut {
  face: string;
  hover: string;
  positive: boolean;
}

const POSITIVE_STUDY_LABELS = new Set(["PROMISING", "LIFT ONLY", "PROFITABLE AFTER COSTS", "CONFIRMED", "PASS", "SUPPORTED", "PROVEN"]);

export function formatStudyVerdict(
  label: string | null | undefined,
  meanNetR?: number | null,
  ci?: [number, number] | null
): StudyVerdictOut {
  const raw = (label ?? "").trim().toUpperCase();
  const numbers = [
    meanNetR != null && Number.isFinite(meanNetR) ? `mean net R ${meanNetR >= 0 ? "+" : "−"}${Math.abs(meanNetR).toFixed(3)}` : null,
    ci ? `95% CI [${ci[0]}, ${ci[1]}]` : null,
  ].filter(Boolean).join(" · ");
  if (!raw) return { face: "Not yet proven", hover: "No verdict label recorded.", positive: false };
  if (raw === "SUPPORTED" || raw === "PROVEN") {
    return { face: "Proven", hover: `Study label ${raw}: passed the machine gate. ${numbers}`.trim(), positive: true };
  }
  if (POSITIVE_STUDY_LABELS.has(raw)) {
    const neg = meanNetR != null && meanNetR < 0 ? " Net R is negative, so it does not pay after costs." : "";
    return {
      face: "Not yet proven",
      hover: `Study label: ${raw}. The label is a lift or research flag, not a proof.${neg} ${numbers}`.trim(),
      positive: false,
    };
  }
  if (raw.includes("NO EDGE") || raw.includes("NO CONDITIONAL EDGE")) return { face: "No edge seen", hover: `Study label: ${raw}. ${numbers}`.trim(), positive: false };
  if (raw === "NOT CONFIRMED") return { face: "Not confirmed", hover: `Study label: ${raw}, on the locked year. ${numbers}`.trim(), positive: false };
  if (raw === "CONTRADICTED" || raw === "FAILED") return { face: "Failed", hover: `Study label: ${raw}. ${numbers}`.trim(), positive: false };
  if (raw === "UNDERPOWERED") return { face: "Too few trades to judge", hover: `Study label: ${raw}. ${numbers}`.trim(), positive: false };
  return { face: "Not yet proven", hover: `Study label: ${raw}. ${numbers}`.trim(), positive: false };
}

// Legacy breadth verdicts (monitor.json / setups.json `verdict`) printed on a face. Regime codes go through glossary face();
// the other legacy verdict words (ATTACK, SELECTIVE, DEFENSIVE, STAND ASIDE) print in sentence case.
export function legacyVerdictFace(v: string | null | undefined): string {
  const raw = (v ?? "").trim().toUpperCase();
  if (!raw) return "–";
  if (raw === "RECOVERY") return glossaryFace("RECOVERING");
  if (raw === "STRIKE") return glossaryFace("STRIKE");
  if (raw === "FLUSH") return glossaryFace("FLUSH");
  if (raw === "NORMAL") return glossaryFace("NORMAL");
  return raw.charAt(0) + raw.slice(1).toLowerCase();
}
