import "./visual_primitives.css";

/* VG-05: the 5-gate matrix replaces the SelectionSummary paragraph. One row, 22px, no prose. */
export type GateStatus = "PASS" | "NEAR" | "FAIL";
export interface Gate {
  id: string;
  label: string;
  value: string;
  status: GateStatus;
  pctOfThreshold?: number | null;
  parts?: Record<string, GateStatus>;
  soft?: boolean; /* a label, not a gate: shown neutral and left out of the count */
}
export interface SoftMargin {
  layerAVetoes?: { liquidityOk?: boolean; surveillanceOk?: boolean; overheadRoomOk?: boolean; allClear?: boolean };
  pillars?: { compression?: number; trendBeta?: number; participation?: number; alphaRankScore?: number };
  gates?: Gate[];
  tier?: string;
  gatesPassed?: number;
  gatesNear?: number;
  nearMiss?: boolean;
  pathEfficiency?: string | null; /* smooth | choppy | unknown (web/tools/focus_rank.py) */
}

const MARK: Record<GateStatus, string> = { PASS: "✓", NEAR: "~", FAIL: "✕" };
const WORD: Record<GateStatus, string> = { PASS: "passes", NEAR: "is near", FAIL: "fails" };

const hard = (gates: Gate[]) => gates.filter((g) => !g.soft);
export const gateSentence = (gates: Gate[]) => {
  const h = hard(gates);
  return h.length ? `${h.filter((g) => g.status === "PASS").length} of ${h.length} hard gates pass.` : "Quality gates are not measured yet.";
};
const pathWord = (path?: string | null) => (path === "smooth" || path === "choppy" ? path : "unknown");

export function GatePillStrip({ gates, compact = false, pathEfficiency, isWatch = false }: { gates?: Gate[] | null; compact?: boolean; pathEfficiency?: string | null; isWatch?: boolean }) {
  if (!gates?.length) return null;
  const H = hard(gates);
  const passed = H.filter((g) => g.status === "PASS").length;
  const cols = { gridTemplateColumns: `repeat(${gates.length}, minmax(0, 1fr))` };
  return (
    <div className={"vz-gates" + (compact ? " is-compact" : "")} role="group" style={compact ? undefined : cols}
      aria-label={`Hard gates: ${passed} of ${H.length} pass`}
      title={gates.map((g) => g.soft ? `Path is ${pathWord(pathEfficiency)} (a label, not a gate)` : `${g.label} ${WORD[g.status]} (${g.value})`).join(" · ")}>
      {gates.map((g) => g.soft ? (
        <span key={g.id} className="vz-gate is-label" title="A label, not a gate: choppy paths are allowed, they are only flagged.">
          <b>Path:</b><em>{pathWord(pathEfficiency)}</em>
        </span>
      ) : (
        <span key={g.id} className={"vz-gate is-" + (isWatch && g.status === "PASS" ? "watch-pass" : g.status.toLowerCase())}>
          <b>{g.label}</b><em><s aria-hidden="true">{MARK[g.status]}</s>{g.value}</em>
        </span>
      ))}
      {compact && <span className="vz-gatecount">{passed}/{H.length}</span>}
    </div>
  );
}

/* VG-05b: the three continuous pillars. Bars, not sentences. */
export function SoftMarginPillarBars({ sm, compact = false }: { sm?: SoftMargin | null; compact?: boolean }) {
  const p = sm?.pillars;
  if (!p) return null;
  const rows: [string, number | undefined, string][] = [
    ["Compression", p.compression, ""],
    ["Trend + beta", p.trendBeta, "is-trend"],
    ["Participation", p.participation, "is-part"],
  ];
  const veto = sm?.layerAVetoes;
  return (
    <div className="vz-pillars" aria-label="Soft-margin pillars from 0 to 100">
      {rows.map(([label, v, cls]) => (
        <div key={label} className="vz-pillar">
          <b>{label}</b>
          <i><em className={cls} style={{ width: `${Math.max(0, Math.min(100, v ?? 0))}%` }} /></i>
          <u>{v == null ? "–" : Math.round(v)}</u>
        </div>
      ))}
      <div className="vz-alpha">
        <span>{veto?.allClear ? "Safety vetoes clear" : "Safety veto tripped"}</span>
        <span>Alpha rank {p.alphaRankScore == null ? "–" : Math.round(p.alphaRankScore)}</span>
        {!compact && sm?.tier && <span>{tierWords(sm.tier)}</span>}
      </div>
    </div>
  );
}

export const tierWords = (tier: string) =>
  tier === "STRICT_READY" ? "4/4 hard gates"
    : tier === "NEAR_MISS_READY" ? "one gate near"
      : tier === "FORMING_WATCH" ? "forming"
        : tier === "VETOED" ? "vetoed" : tier;
