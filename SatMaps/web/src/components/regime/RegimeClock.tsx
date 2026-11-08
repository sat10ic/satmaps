/* RegimeClock: the one regime read for TODAY / MARKET / MAP (W7-A). Source: setups.json.regime (W3 engine, web/tools/regime.py)
   and setups.json.ledgerSummary. When the engine block is absent (data built before W3) it says so and shows the legacy verdict
   as secondary text. It never invents a state. The legacy verdict always stays in the hover title. */
import { useEffect, useState, type KeyboardEvent } from "react";
import { formatRegimeWord, formatBreadthPrint } from "@/lib/finetune";
import { face as glossaryFace } from "@/lib/glossary";
import { regimeSay, brakeLine, brakeNote, edgeLine, edgeStateOf, fmtR, withNewer, type BrakeLike, type LedgerLike } from "@/lib/regimeSay";
import { usePeDoc } from "@/components/pe/PeEngine";
import { marketHead, routerSentence, at } from "@/lib/polyEngine";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { ChartCard } from "@/components/lieflat/core";
import { F11TickGauge, TickLine } from "@/components/lieflat/F11TickGauge";
import { F12DumbbellQueue } from "@/components/lieflat/F12DumbbellQueue";
import { F2Spark } from "@/components/lieflat/F2HairlineLine";
import "./regime.css";

export type RegimeState = "FLUSH" | "STRIKE" | "RECOVERY" | "NORMAL" | "UNKNOWN";
export interface RegimeData {
  asof?: string | null; state: RegimeState | string; label?: string; reason?: string | null; daysSinceFlush?: number | null; lastFlush?: string | null;
  idx3Pct?: number | null; flushCutPct?: number | null; breadthPct?: number | null; universe?: number | null;
  context?: { breadthAbove50Pct?: number | null; breadthSlope10d?: number | null; idxVs50dmaPct?: number | null } | null;
}
export type LedgerSummary = LedgerLike & { asof?: string };
/* eslint-disable-next-line @typescript-eslint/no-explicit-any */
interface Engine { regime: RegimeData | null; ledger: LedgerSummary | null; brake: BrakeLike | null; snipes: any | null }

let cache: Promise<Engine> | null = null;
/* eslint-disable-next-line @typescript-eslint/no-explicit-any */
export function useRegimeEngine(): { loaded: boolean; regime: RegimeData | null; ledger: LedgerSummary | null; brake: BrakeLike | null; snipes: any | null } {
  const [e, setE] = useState<Engine | null>(null);
  useEffect(() => {
    // One source for the ledger and the size brake: snipe_ledger_summary.json. setups.json is the fallback only.
    cache ??= Promise.all([
      fetch("/data/setups.json").then((r) => (r.ok ? r.json() : null)),
      fetch("/data/snipe_ledger_summary.json").then((r) => (r.ok ? r.json() : null)).catch(() => null),
    ])
      .then(([d, L]): Engine => ({ regime: d?.regime && typeof d.regime === "object" ? d.regime : null, ledger: L ?? d?.ledgerSummary ?? null, brake: withNewer(d?.snipes?.brake ?? d?.ledgerSummary?.brake ?? null, L?.brake ?? null, L?.asof ?? null), snipes: d?.snipes ?? null }))
      .catch((): Engine => { cache = null; return { regime: null, ledger: null, brake: null, snipes: null }; });
    cache.then(setE);
  }, []);
  return { loaded: !!e, regime: e?.regime ?? null, ledger: e?.ledger ?? null, brake: e?.brake ?? null, snipes: e?.snipes ?? null };
}

const COL: Record<string, string> = { FLUSH: "var(--down)", STRIKE: "var(--text)", RECOVERY: "var(--text-2)", NORMAL: "var(--ink-muted)", UNKNOWN: "var(--warn)" };
const PLAIN: Record<string, string> = {
  FLUSH: "Selling climax in progress. Wait for the close.",
  STRIKE: "Days 1-2 after a flush. The strike window.",
  RECOVERY: "Days 3-10 after a flush. Rebound under way.",
  NORMAL: "No flush in the last 10 sessions.",
  UNKNOWN: "The engine could not read the regime.",
};
const sgn = (v: number | null | undefined, nd = 1) => (v == null ? "–" : `${v > 0 ? "+" : ""}${v.toFixed(nd)}`);

/* Phase ticks (lieflat F11, straightened): one tick = one session since the last flush, inked up to today, the current tick is the HERO. */
const PHASE_LABELS = [{ from: 0, to: 0, text: glossaryFace("FLUSH") }, { from: 1, to: 2, text: glossaryFace("STRIKE") }, { from: 3, to: 10, text: glossaryFace("RECOVERING") }, { from: 11, to: 11, text: glossaryFace("NORMAL") }];
export function PhaseTicks({ state, day, w, labels, hero = true }: { state: string; day: number | null; w: number; labels?: boolean; hero?: boolean }) {
  const cur = state === "NORMAL" ? 11 : state === "UNKNOWN" ? null : day;
  const tick = <TickLine n={12} value={cur} w={w} hero={hero} labels={[]} title={`Days since the last flush: ${cur == null ? "unknown" : cur >= 11 ? "none in 10" : cur}. One tick = one session.`} />;
  // Labels sit in a legend row, not on the ticks: tick labels at 1-2 and 3-10 collided on a 260 px strip.
  if (!labels) return tick;
  return (
    <div className="rc-phase" style={{ display: "grid", gap: 4 }}>
      {tick}
      <div className="rc-phase-legend" style={{ display: "flex", flexWrap: "wrap", gap: "2px 10px", fontSize: 10, color: "var(--ink-muted)" }}>
        {PHASE_LABELS.map((l) => <span key={l.text} style={{ whiteSpace: "nowrap" }}>{l.text}</span>)}
      </div>
    </div>
  );
}

/* Live edge: the rolling net R of the tested buys in this phase (lieflat F2 mini, zero rule) and the size brake, in words. Numbers are in the hover. */
function EdgeRow({ ledger, state, brake }: { ledger: LedgerSummary | null; state: string; brake: BrakeLike | null }) {
  const es = edgeStateOf(state), c40 = ledger?.byState?.[es]?.last40, curve = (ledger?.curve?.[es] ?? []).slice(-40);
  const el = edgeLine(state, ledger), bl = brakeLine(brake);
  if (!el && !bl) return null;
  const v = curve.map((p) => p[1]);
  const bn = brakeNote(brake);
  const tip = c40 ? `Live edge, ${es} phase. Last ${c40.n} resolved buys: mean ${fmtR(c40.meanR, 3)}, median ${fmtR(c40.medianR, 3)}, ${c40.winPct ?? "–"}% won${c40.ci95 ? `, 95% interval ${c40.ci95[0]} to ${c40.ci95[1]}R` : ", interval not computed yet"}. All history: ${fmtR(ledger?.byState?.[es]?.all?.meanR, 3)} over ${ledger?.byState?.[es]?.all?.n} buys.${brake ? ` Brake: ${brake.reason ?? ""}.` : ""}` : "";
  return (
    <div className="rc-edge" title={tip}>
      <F2Spark values={v} w={120} h={28} zero={0} title="Rolling net R of recent buys in this phase; dashed line = zero" />
      <div className="rc-edge-t">{el && <span>{el}</span>}{bl && <span className={brake?.active ? "is-brake" : ""} title={bn ?? undefined}><b>Brake:</b> {bl}</span>}</div>
    </div>
  );
}

const pct2 = (v: number) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}%`;

export function RegimeClock({ variant = "compact", legacy, legacyDetail, legacyNote, onOpen, className }: {
  variant?: "compact" | "full"; legacy?: string | null; legacyDetail?: string | null; legacyNote?: string | null; onOpen?: () => void; className?: string;
}) {
  const { loaded, regime, ledger, brake } = useRegimeEngine();
  /* the state word comes from market_state.json (router + phase); the old regime label stays in the hover. Without that file the old word is shown. */
  const ms = usePeDoc<unknown>("market_state.json");
  const mh = ms.ready ? marketHead(ms.doc) : null;
  const msDays = ms.ready ? at(ms.doc, "days_since_flush", "value") : null;
  const legacyTxt = legacy ? `Legacy verdict: ${legacy}${legacyDetail ? ` (${legacyDetail})` : ""}.${legacyNote ? " " + legacyNote : ""}` : "";
  const open = onOpen ? { role: "link", tabIndex: 0, onClick: onOpen, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter") onOpen(); } } : {};
  const cls = `rc rc--${variant}${className ? " " + className : ""}${onOpen ? " is-link" : ""}`;

  if (!loaded && !mh) return <div className={cls + " is-wait"} aria-busy="true"><span className="rc-k">MARKET STATE</span><span className="rc-sub">loading</span></div>;

  // No engine block in the data: say so, show the legacy label as secondary, never fake a state.
  if (!regime) {
    return (
      <div className={cls + " is-await"} {...open} title={`Regime engine: awaiting next refresh. setups.json has no regime block yet. ${legacyTxt}`.trim()}>
        <span className="rc-k">MARKET STATE</span>
        <span className="rc-state rc-state--await">{mh ?? "MARKET STATE NOT READ"}</span>
        {legacy && <span className="rc-legacy">legacy verdict: <b>{legacy}</b>{legacyDetail ? <> &middot; {legacyDetail}</> : null}</span>}
        {variant === "full" && <span className="rc-sub">The legacy W3 dip-buy state is unavailable in setups.json.</span>}
      </div>
    );
  }

  const st = String(regime.state || "UNKNOWN").toUpperCase(); const col = COL[st] ?? COL.UNKNOWN;
  const d = regime.daysSinceFlush ?? null;
  const ctx = regime.context ?? null;
  const dayTxt = st === "FLUSH" ? "day 0" : st === "STRIKE" || st === "RECOVERY" ? `day ${d} after flush` : st === "NORMAL" ? (regime.lastFlush ? `last flush ${regime.lastFlush}` : "no recent flush") : (regime.reason ?? "no read");
  const title = `${regime.label ?? st}. ${PLAIN[st] ?? ""} 3-day index ${sgn(regime.idx3Pct, 2)}% vs flush cut ${sgn(regime.flushCutPct, 2)}%. ${legacyTxt}`.trim();
  const say = regimeSay(regime, brake, ledger);
  const rw = formatRegimeWord(st, d);

  if (variant === "compact") {
    return (
      <div className={cls} {...open} title={title}>
        <span className="rc-k">MARKET STATE</span>
        <span className="rc-state" style={{ color: mh ? "var(--text)" : (st === "STRIKE" ? "var(--text)" : col), borderColor: mh ? "var(--text)" : col }} title={`Legacy dip-buy model: ${rw.hover}`}>{mh ?? `Market state unavailable · legacy dip-buy: ${rw.face}`}</span>
        <PhaseTicks state={mh ? "PHASE" : st} day={mh ? (typeof msDays === "number" ? msDays : null) : d} w={108} />
        <span className="rc-sub">{mh ? (typeof msDays === "number" ? `${msDays} sessions since flush` : "sessions since flush not read") : `Legacy dip-buy: ${dayTxt}`}</span>
        {regime.idx3Pct != null && <span className="rc-sub">W3 index <b>{regime.idx3Pct < 0 ? "▼" : "▲"} {pct2(regime.idx3Pct)}</b> vs cut {regime.flushCutPct != null ? pct2(regime.flushCutPct) : "not read"}</span>}
      </div>
    );
  }

  // Full variant: three lieflat cards in a row (F11 phase ticks, F11 breadth dial, F12 index dumbbells), then the live edge.
  const idx = regime.idx3Pct, cut = regime.flushCutPct, b = regime.breadthPct ?? ctx?.breadthAbove50Pct ?? null /* B2: regime.breadthPct (regime.py) is the one breadth number */, slope = ctx?.breadthSlope10d ?? null, v50 = ctx?.idxVs50dmaPct ?? null;
  const span = Math.max(4, Math.abs(idx ?? 0) * 1.2, Math.abs(cut ?? 0) * 1.5);
  const phaseTitle = st === "FLUSH" ? "Flush day: the window opens tomorrow" : st === "STRIKE" ? `Strike window, day ${d} after the flush` : st === "RECOVERY" ? `Recovery, day ${d} after the flush` : st === "NORMAL" ? "No flush in the last 10 sessions" : "Regime not readable";
  return (
    <div className={cls} {...open} title={title}>
      <div className="rc-head">
        <span className="rc-k" title={legacyTxt || undefined}>MARKET STATE</span>
        <span className="rc-state rc-state--big" style={{ color: mh ? "var(--text)" : (st === "STRIKE" ? "var(--text)" : col), borderColor: mh ? "var(--text)" : col }} title={`Legacy dip-buy model: ${rw.hover}`}>{mh ?? `Market state unavailable · legacy dip-buy: ${rw.face}`}</span>
        <span className="rc-sub rc-day">{mh ? (typeof msDays === "number" ? `${msDays} sessions since flush` : "sessions since flush not read") : `Legacy dip-buy: ${dayTxt}`}</span>
        <div className="rc-say rc-say-i" title={`Legacy dip-buy: ${say ? say.state : PLAIN[st]}`}>{mh ? (routerSentence(ms.doc) ?? "Router explanation not read") : `Legacy dip-buy model: ${say ? say.state : PLAIN[st]}`}</div>
      </div>
      <div className="rc-grid">
        <ChartCard id="F11-phase" flush title={`Legacy dip-buy timeline: ${phaseTitle}`} sub="W3 model · one tick = one session since its last flush">
          <EvidenceBadge id="regime_flush_strike" />
          <PhaseTicks state={st} day={d} w={260} labels />
        </ChartCard>
        {b != null && (
          <ChartCard id="F11-breadth" flush title={formatBreadthPrint(b, "above50").face} sub={`one tick = one percent above their 50-day average · hollow bead = 10 sessions ago${slope != null ? ` (${Math.round(b - slope)})` : ""}`}>
            <F11TickGauge value={b} ghost={slope != null ? b - slope : null} ghostTitle={slope != null ? `10 sessions ago: ${(b - slope).toFixed(1)}%` : undefined} center={`${Math.round(b)}`} r={46} marks={[{ v: 25 }, { v: 50, label: "50" }, { v: 75 }]} label={`Breadth: ${b.toFixed(1)} percent of liquid stocks above their 50-day average`} title={`${b.toFixed(1)}% of the liquid universe is above its 50-day average${slope != null ? `, ${sgn(slope)} points over 10 sessions` : ""}`} />
          </ChartCard>
        )}
        {idx != null && cut != null && (
          <ChartCard id="F12-index" flush title={`Index ${pct2(idx)}: ${idx <= cut ? "past" : "short of"} the ${pct2(cut)} flush line`} sub="hollow = the line · solid = the index · one bead = 0.5 point">
            <F12DumbbellQueue rows={[
              { key: "idx3", label: "3-DAY INDEX", from: cut, to: idx, hero: idx <= cut, title: `3-day index return ${pct2(idx)} against the flush cut ${pct2(cut)} (10th percentile of the last 250 sessions)` },
              ...(v50 != null ? [{ key: "v50", label: "INDEX VS 50D", from: 0, to: v50, title: `Equal-weight index versus its 50-day average: ${pct2(v50)}` }] : []),
            ]} domain={[-span, span]} unit={0.5} zero={0} fmt={(v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}`} labelW={98} rowH={38} />
          </ChartCard>
        )}
      </div>
      <EdgeRow ledger={ledger} state={st} brake={brake} />
    </div>
  );
}
