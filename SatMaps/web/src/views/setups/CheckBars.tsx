/* SETUPS v2 (9 Nov 2026): the v1 gate chips (✓/✗ RS · Wicks · Pullback vol, GateChips.tsx) re-drawn as band strips with the
   threshold tick, plus the five hard gates of the desk row (setups.json deskBoard[].gates) as one five-bar strip.
   Same readings, same thresholds (RS >= 70 and not stretched; wicks < 0.70; pullback volume flagged by features.json vduOk at 0.65x),
   no new rule. Descriptive, never a gate; all three are untested. Rendered inside the opened desk card and the Watch-next cards. */
import { useFeatures } from "../today/edge/StockCharacter";
import { rsQualityOf, useRsQuality } from "@/lib/edges";

export interface GateRow { id: string; label: string; value: string; status: "PASS" | "NEAR" | "FAIL"; pctOfThreshold?: number; soft?: boolean }

function Strip({ label, v, max, tick, ok, text, tip, low }: { label: string; v: number | null; max: number; tick: number; ok: boolean | null; text: string; tip: string; low?: boolean }) {
  const x = (n: number) => 4 + (Math.max(0, Math.min(max, n)) / max) * 112;
  return (
    <span className="su2-cb" title={tip} data-check={label}>
      <span className="su2-cb-l">{label}</span>
      <svg viewBox="0 0 120 14" className="su2-cb-s" role="img" aria-label={`${label}: ${text}`}>
        <rect x="4" y="5" width="112" height="4" fill="var(--sunken)" />
        <rect x={low ? 4 : x(tick)} y="5" width={low ? x(tick) - 4 : 116 - x(tick)} height="4" fill="var(--hair)" />
        <line x1={x(tick)} x2={x(tick)} y1="1" y2="13" stroke="var(--text)" strokeWidth="1" />
        {v != null && <circle cx={x(v)} cy="7" r="4" fill={ok ? "var(--text)" : "var(--page)"} stroke="var(--text)" strokeWidth="1.4" />}
      </svg>
      <span className="su2-cb-v" data-chart-label>{text}</span>
    </span>
  );
}

/** Three readings as band strips; the shaded side of each strip is the side that passes. */
export function CheckBars({ s, rs, gates }: { s: string; rs?: number | null; gates?: GateRow[] | null }) {
  const F = useFeatures(), f = F?.stocks[s], RSQ = useRsQuality(), q = rsQualityOf(undefined, RSQ?.get(s));
  const r = rs ?? RSQ?.get(s)?.rs63 ?? null;
  const rsOk = r != null && r >= 70 && !(q?.warn);
  const rsWord = q ? q.word.split("-")[0]! : "";
  const wick = f?.wickNoise ?? null, vdu = f?.pullbackVdu ?? null;
  return (
    <span className="su2-checks" aria-label={`${s}: quick checks`}>
      {gates && gates.length > 0 && <GateStrip gates={gates} />}
      <Strip label="strength" v={r} max={100} tick={70} ok={r == null ? null : rsOk} text={r == null ? "not read" : `${Math.round(r)} of 100${rsWord ? ` · ${rsWord}` : ""}`}
        tip={`3-month strength ${r == null ? "unknown" : Math.round(r) + " of 100"}; passes at 70 or more and not stretched or borrowed.${q ? " " + q.tip : ""}`} />
      <Strip label="wicks" v={wick} max={1.2} tick={0.7} low ok={wick == null ? null : wick < 0.7} text={wick == null ? "not read" : `${wick.toFixed(2)} ${wick < 0.7 ? "clean" : "noisy"}`}
        tip="Median of (upper wick + lower wick) over the full range, 20 bars. Under 0.70 is clean enough for a breakout stop. Untested." />
      <Strip label="pullback volume" v={vdu} max={2} tick={0.65} low ok={vdu == null ? null : !!f?.vduOk} text={vdu == null ? "not read" : `${vdu.toFixed(2)}× normal`}
        tip="Median volume of the down days in the current pullback against the 50-day median. 0.65× or less means selling dried up. Untested." />
    </span>
  );
}

/** Five hard gates as five bars: length = value against its threshold (1 = at the threshold, capped at 2), ink = pass, hatched = near, hollow = fail. */
export function GateStrip({ gates }: { gates: GateRow[] }) {
  return (
    <span className="su2-gates" data-el="S2-GATES" title={gates.map((g) => `${g.label} ${g.value}: ${g.status.toLowerCase()}${g.soft ? " (soft margin, not pass or fail)" : ""}`).join(" · ")}>
      <svg viewBox="0 0 300 30" className="su2-gs" role="img" aria-label={`Five hard gates: ${gates.filter((g) => g.status === "PASS").length} pass`}>
        <defs><pattern id="su2-hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="4" stroke="var(--text)" strokeWidth="1" /></pattern></defs>
        {gates.map((g, i) => {
          const x0 = i * 60, w = (Math.max(0, Math.min(2, g.pctOfThreshold ?? (g.status === "PASS" ? 1 : 0.5))) / 2) * 52;
          return (
            <g key={g.id} data-gate={g.id} data-status={g.status}>
              <rect x={x0} y="2" width="52" height="8" fill="var(--sunken)" />
              <line x1={x0 + 26} x2={x0 + 26} y1="0" y2="12" stroke="var(--hair-strong)" />
              <rect x={x0} y="2" width={w} height="8" fill={g.status === "PASS" ? "var(--text)" : g.status === "NEAR" ? "url(#su2-hatch)" : "var(--page)"} stroke="var(--text)" strokeWidth={g.status === "FAIL" ? 1 : 0} />
              <text data-chart-label x={x0} y="24" className="su2-gt">{`${g.label} ${g.value}`}</text>
            </g>
          );
        })}
      </svg>
    </span>
  );
}
