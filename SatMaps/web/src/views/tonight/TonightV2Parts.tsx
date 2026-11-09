/* TONIGHT v2, 9 Nov repair: the screen's own marks (review design/agent_briefs/_V2_TONIGHT_REVIEW_2026-11-09.md).
   TonightRibbon draws gaps and a split today tile here, so the shared components/StateRibbon stays unchanged for other screens.
   Every mark reads a named payload field; the field is in its title. */
import { switchboardModel } from "@/lib/polyEngine";
import { usePeDoc } from "@/components/pe/PeEngine";
import { PHASE_WORD, STATE_WORD } from "@/lib/deskData";
import type { BackdropMark, CapMeter, PinRuler, RibbonCellV2 } from "@/lib/tonightV2";
import type { ExcCell } from "@/lib/presence";

/* ---------- band: ribbon (history = large-cap mood; today tile split: small/mid on top, large caps below) ---------- */
const cellTitle = (c: RibbonCellV2): string => c.kind === "gap"
  ? `${c.date} · no row in mood_calendar.json (not recorded, or a market holiday)`
  : `${c.date} · ${c.mood ?? "no mood assigned"}${c.router ? ` (${STATE_WORD[c.router] ?? c.router.toLowerCase()})` : ""}${c.phase ? ` · ${PHASE_WORD[c.phase] ?? c.phase.toLowerCase()}` : ""}${c.tick ? " · state changed" : ""}`;
export function TonightRibbon({ cells, effWord, largeWord }: { cells: RibbonCellV2[]; effWord: string; largeWord: string }) {
  const hist = cells.filter((c) => c.kind !== "today"), today = cells.find((c) => c.kind === "today");
  const cols = { gridTemplateColumns: `repeat(${Math.max(1, hist.length)}, minmax(0, 1fr))` };
  return (
    <div className="t2r" role="img" data-ribbon="1" data-n={cells.length} aria-label={`Mood by session, last ${cells.length} sessions; today small and mid caps ${today?.mood ?? "not read"}, large caps ${today?.large ?? "not read"}`}>
      <div className="t2r-row" style={cols}>
        {hist.map((c) => <span key={c.date} data-date={c.date} data-kind={c.kind} className={`t2r-cell ${c.kind === "gap" ? "is-gap" : c.mood ? `m-${c.mood}` : "m-none"} ph-${(c.phase ?? "none").toLowerCase()}`} title={cellTitle(c)} />)}
      </div>
      {today && (
        <span className="t2r-today" data-kind="today" data-date={today.date} title={`${today.date} (tonight) · top: small and mid caps ${effWord} · bottom: large caps ${largeWord}${today.phase ? ` · ${PHASE_WORD[today.phase] ?? today.phase.toLowerCase()}` : ""}`}>
          <i className={`t2r-eff ${today.mood ? `m-${today.mood}` : "m-none"}`} data-el="T2-TODAY-EFF" data-mood={today.mood ?? ""} />
          <i className={`t2r-large ${today.large ? `m-${today.large}` : "m-none"}`} data-el="T2-TODAY-LARGE" data-mood={today.large ?? ""} />
        </span>
      )}
      <div className="t2r-row t2r-ticks" style={cols}>{hist.map((c) => <span key={c.date} className={c.tick ? "t2r-tick" : ""} />)}</div>
    </div>
  );
}

/* ---------- band: backdrop L0-L5 as six marks ---------- */
export function BackdropStrip({ marks, sentence }: { marks: BackdropMark[]; sentence: string | null }) {
  if (!marks.length) return null;
  return (
    <div className="t2-bd" data-el="T2-BACKDROP" title={`market_state.json backdrop_sentence: ${sentence ?? "not built"}\nGreen = helps buyers, rust = hurts, paper = neither, hatched = not built.`}>
      {marks.map((m) => <span key={m.id} className={`t2-bdm is-${m.tone}`} title={m.hover} data-layer={m.id}><i /><em data-chart-label>{m.name}</em></span>)}
    </div>
  );
}

/* ---------- block 1: the four coach lanes (teachers.json via polyEngine.switchboardModel) ---------- */
export function useCoach(): { teacher: string; fired: number }[] | null {
  const ms = usePeDoc<unknown>("market_state.json"), t = usePeDoc<unknown>("teachers.json");
  if (!ms.ready || !t.ready) return null;
  return switchboardModel(t.doc, ms.doc)?.columns.map((c) => ({ teacher: c.teacher, fired: c.fired })) ?? [];
}
export function CoachStrip({ cols }: { cols: { teacher: string; fired: number }[] | null }) {
  if (cols == null) return null;
  if (!cols.length) return <p className="t2-grey" data-el="T2-COACH">Teacher setups not built tonight.</p>;
  const max = Math.max(1, ...cols.map((c) => c.fired));
  return (
    <div className="t2-coach" data-el="T2-COACH">
      <p className="t2-cap-w" title="Teacher setups that fired tonight; all four are being tested (no proven entry)">setups fired tonight</p>
      {cols.map((c) => (
        <a key={c.teacher} className="t2-crow" href="#market?panel=state" title={`${c.teacher}: ${c.fired} setup-stock fires today (teachers.json). Being tested: no proven entry. Open MARKET for the switchboard.`}>
          <em data-chart-label>{c.teacher}</em><span className="t2-ctrack"><i style={{ width: `${Math.round((c.fired / max) * 100)}%` }} /></span><b data-chart-label>{c.fired}</b>
        </a>
      ))}
    </div>
  );
}

/* ---------- block 3: the ten signs, one cell each; hatched = no data tonight ---------- */
export function SignStrip({ cells, noData }: { cells: ExcCell[]; noData: readonly string[] }) {
  return (
    <span className="t2-signs" aria-label={`${cells.filter((c) => c.on).length} of 10 signs on`}>
      {cells.map((c) => {
        const nd = noData.includes(c.key);
        return <i key={c.key} data-sign={c.key} className={nd ? "is-nd" : c.on ? "is-on" : ""} title={nd ? `${c.name}: no data tonight` : `${c.name}: ${c.on ? c.words ?? "on" : "not unusual today"}${c.raw ? ` (${c.raw})` : ""}`} />;
      })}
    </span>
  );
}

/* ---------- block 4: order meter against the daily cap ---------- */
export function CapMeterView({ m }: { m: CapMeter }) {
  return (
    <span className="t2-capm" data-el="T2-CAPM" {...(m.ready > 0 ? { "data-act": "1" } : {})} role="img"
      aria-label={`Daily cap ${m.cap}: ${m.used} used, ${m.ready} ready, ${m.left - m.ready} free`}
      title={`positions_copilot.json guardrails.trade_caps: daily cap ${m.cap} · ${m.used} used · ${m.left} left for the next session${m.blocked ? " · entries blocked" : ""}. Filled = used, blue = order ready, hollow = room.`}>
      {m.squares.map((s, i) => <i key={i} className={`t2-capsq is-${s}`} />)}
    </span>
  );
}

/* ---------- block 4: one ruler per name, on a shared % scale: stop ▪ at the left, today's close ●, entry ◆ at the right ---------- */
export function PinRulerView({ r, scale, ghost }: { r: PinRuler | null; scale: number; ghost?: boolean }) {
  const W = 160, x0 = 6, x1 = W - 8, VW = W + 52;
  if (!r) return <svg className="t2-pr" viewBox={`0 0 ${VW} 16`} aria-label="no levels on file"><line x1={x0} x2={x1} y1="8" y2="8" stroke="var(--hair-strong)" strokeDasharray="2 3" /><text x={W + 4} y="12" className="t2-prt">no levels</text></svg>;
  const xs = x1 - (Math.min(r.riskPct, scale) / scale) * (x1 - x0), xc = r.closeFrac == null ? null : xs + r.closeFrac * (x1 - xs);
  const ink = ghost ? "var(--text-muted)" : "var(--text)";
  return (
    <svg className={`t2-pr${ghost ? " is-ghost" : ""}`} viewBox={`0 0 ${VW} 16`} role="img" aria-label={`stop ${r.riskPct.toFixed(1)}% below the entry`}>
      <line x1={x0} x2={x1} y1="8" y2="8" stroke="var(--hair)" />
      <line x1={xs} x2={x1} y1="8" y2="8" stroke={ink} strokeWidth="3" />
      <rect x={xs - 3} y="4" width="6" height="8" fill={ink} />
      {xc != null && <circle cx={xc} cy="8" r="3" fill="var(--page)" stroke={ink} strokeWidth="1.5" />}
      <path d={`M${x1},3 L${x1 + 5},8 L${x1},13 L${x1 - 5},8 Z`} fill={ink} />
      <text x={W + 4} y="12" className="t2-prt" data-risk="1">−{r.riskPct.toFixed(1)}%</text>
    </svg>
  );
}
