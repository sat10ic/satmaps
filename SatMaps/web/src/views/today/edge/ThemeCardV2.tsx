/* CARDS v2 (8 Nov 2026, Opus): the theme card face. One question: "Is this group worth hunting in tonight, and who inside it is ready?"
   Hero: the row's rank + the group verdict with the mood; rank over 3 months as a slope strip; today's money-weighted return against the group's
   own 60-session normal as a band. Then members on the 0-100 report-card axis (filled = big buyers), ready names with their report-card bars,
   k of n up with the window and n, the 20-session heat strip of member moves, and the five v1 group checks as ticks.
   Brief: design/ux_overhaul/briefs/V2_CARDS_2026-11.md */
import "./cards-v2.css";
import { themeVerdictLine, shareLine, CARD_HEAT_LEGEND, unusualBuying, zBandWord } from "@/lib/plain";
import { useThemeTellsMap, themeStateOf } from "@/lib/edges";
import { usePeDoc } from "@/components/pe/PeEngine";
import type { Row } from "@/lib/todaySlice";
import type { EdgeData, EdgeTheme } from "./EdgeDrawer";
import { useWidth, SPECIAL_SESSIONS } from "./MotherChild";
import { twAvg } from "@/lib/groupStats";
import { mapPhaseWord } from "@/lib/plain";

const GREEN = "#2f7d4f", RUST = "#b3412b";
interface Gr { score_0_100?: number | null }
interface SetupsDoc { readyAll?: string[]; stocks?: Record<string, { graded?: Gr | null; bucket?: string }> }
interface MH { dates?: string[]; members?: Record<string, { d1?: (number | null)[] }> }
const sgn = (v: number | null | undefined, n = 1) => (v == null || !Number.isFinite(v) ? "–" : `${v > 0 ? "+" : ""}${v.toFixed(n)}`);

/* the opening row's own window numbers (TODAY: the selected window; SETUPS: today), so the card never recomputes the row's return or share */
export interface RowWin { ret: number | null; up: number; n: number; word: string }

export function ThemeCardV2({ kind, name, t, edge, rowsBy, members, meta, rowRank, rowWin, onStock, onClose }: { kind: "theme" | "industry"; name: string; t: EdgeTheme; edge: EdgeData; rowsBy: Map<string, Row>; members: string[]; meta: React.ReactNode; rowRank?: number; rowWin?: RowWin; onStock: (s: string) => void; onClose: () => void }) {
  const TT = useThemeTellsMap();
  const ds = usePeDoc<{ tonight_mood?: { effective_mood?: string }; state?: { effective_state?: string } }>("decision_strip.json").doc;
  const setups = usePeDoc<SetupsDoc>("setups.json").doc;
  const pres = usePeDoc<{ rows?: { s: string; tier: string }[] }>("presence.json").doc;
  const mh = usePeDoc<MH>("member_history.json").doc;
  const [swRef, swW] = useWidth();
  const [slRef, slW] = useWidth();

  const mood = ds?.tonight_mood?.effective_mood ?? ds?.state?.effective_state ?? null;
  const th = kind === "theme" ? themeStateOf(TT, name, "") : null;
  /* group word: the theme tell when one exists, else the map phase of the group (plain.ts words), else "Not read" */
  const ph = (kind === "industry" ? edge.phase?.industries : edge.phase?.themes)?.[name];
  const phWord = ph?.ph ? mapPhaseWord(ph.ph) : null;
  const word = th && th.word !== "Neutral" ? th.word : phWord ? phWord.charAt(0).toUpperCase() + phWord.slice(1) : th?.word ?? null;
  const verdict = themeVerdictLine(word, mood);
  const uni = Object.keys(kind === "industry" ? edge.industries : edge.themes).length;

  /* rank slope over the payload's sessions (about 3 months) */
  const R = t.rank, D = edge.rankDates, r0 = R[0] ?? null, rN = R[R.length - 1] ?? null;
  /* today's money-weighted return vs the group's own 60-session normal */
  /* the index is a cumulative % return from the window start; daily return = (1 + b%) / (1 + a%) - 1. The special (Muhurat) session is left out of the normal. */
  const lvl = (kind === "industry" ? edge.idx.industries : edge.idx.themes)[name] ?? [];
  const rets: number[] = []; for (let i = 1; i < lvl.length; i++) { const a = lvl[i - 1], b = lvl[i]; if (a != null && b != null && !SPECIAL_SESSIONS[edge.idxDates[i] ?? ""]) rets.push(((1 + b / 100) / (1 + a / 100) - 1) * 100); }
  /* today = the row's own money-weighted 1-day return over the members (same weighting as the TODAY row) */
  const oneDay = !rowWin || rowWin.word === "today";
  const today = rowWin ? rowWin.ret : twAvg(members.map((s) => { const x = rowsBy.get(s); return [x?.ret["1D"] ?? null, x?.adtvCr ?? null]; })), past = rets.slice(-60);
  const mean = past.length ? past.reduce((a, b) => a + b, 0) / past.length : null;
  const sd = past.length > 2 && mean != null ? Math.sqrt(past.reduce((a, b) => a + (b - mean) ** 2, 0) / (past.length - 1)) : null;
  /* the normal is a 1-session normal: it is compared only when the row's window is one session */
  const z = oneDay && today != null && mean != null && sd ? (today - mean) / sd : null;

  /* members: graded score, big buyers, ready */
  const big = new Set((pres?.rows ?? []).filter((x) => unusualBuying(x.tier)).map((x) => x.s));
  const ready = new Set(setups?.readyAll ?? []);
  const M = members.map((s) => ({ s, g: setups?.stocks?.[s]?.graded?.score_0_100 ?? null, big: big.has(s), ready: ready.has(s) || setups?.stocks?.[s]?.bucket === "ready", d1: rowsBy.get(s)?.ret["1D"] ?? null }));
  const graded = M.filter((m) => m.g != null).sort((a, b) => (b.g ?? 0) - (a.g ?? 0));
  const readyNames = M.filter((m) => m.ready).sort((a, b) => (b.g ?? -1) - (a.g ?? -1)).slice(0, 5);
  const withD1n = M.filter((m) => m.d1 != null).length;
  const shareN = rowWin ? rowWin.n : withD1n, up = rowWin ? rowWin.up : M.filter((m) => (m.d1 ?? 0) > 0).length, winWord = rowWin?.word ?? "today";

  /* heat strip rows */
  const heatRows = [...M].sort((a, b) => (b.g ?? -1) - (a.g ?? -1) || a.s.localeCompare(b.s)).filter((m) => mh?.members?.[m.s]?.d1).slice(0, 12);
  const hDates = (mh?.dates ?? []).slice(-20);
  const cell = (v: number | null | undefined) => { if (v == null) return "var(--sunken)"; const a = Math.min(1, Math.abs(v) / 5) * 0.85 + 0.12; return `color-mix(in srgb, ${v >= 0 ? GREEN : RUST} ${Math.round(a * 100)}%, transparent)`; };

  /* swarm geometry */
  const sw = Math.max(280, swW), sx = (g: number) => 14 + (g / 100) * (sw - 28);
  const placed: { s: string; x: number; y: number; big: boolean; g: number }[] = [];
  for (const m of graded) { const x = sx(m.g!); let y = 30; for (let k = 0; k < 8; k++) { const yy = 30 + (k % 2 ? -1 : 1) * Math.ceil(k / 2) * 9; if (!placed.some((p) => Math.abs(p.x - x) < 9 && Math.abs(p.y - yy) < 9)) { y = yy; break; } } placed.push({ s: m.s, x, y, big: m.big, g: m.g! }); }
  const slw = Math.max(240, slW), sh = 54, slx = (i: number) => 4 + (i / Math.max(1, R.length - 1)) * (slw - 70), sly = (rk: number) => 6 + ((rk - 1) / Math.max(1, uni - 1)) * (sh - 12);

  return (
    <div className="tcv" data-el="TC-FACE">
      <header className="scv-head">
        <h2>{name}</h2>
        <span className="scv-path">{meta}</span>
        <span className="scv-acts"><button type="button" className="scv-close" onClick={onClose} aria-label="Close">Close ✕</button></span>
      </header>
      <section className="tcv-top">
        <div>
          <p className="tcv-rank sc-hero-theme" data-el="TC-HERO" data-card-rank={rowRank ?? undefined} data-card-name={name}>
            {rowRank != null ? <><b>#{rowRank}</b><span className="tcv-line">in the list you opened from</span></> : <span className="tcv-line">opened outside a ranked list</span>}
            <em data-el="TC-VERDICT" title={`${th ? `Exit: ${th.exit}. ${th.tip}` : "No theme tell for this group; exit by each stock's own rule."}${ph?.ph ? ` Map phase: ${ph.ph.toLowerCase()} (3-month return vs the Nifty 500 ${sgn(ph.rel)}%, change over 10 sessions ${sgn(ph.d10)}).` : ""}`}>{verdict}</em>
          </p>
          <div className="tcv-share" data-el="TC-BAND" title={`Money-weighted return today ${sgn(today, 2)}% against the group's own normal over the previous ${past.length} sessions: mean ${sgn(mean, 2)}%, one sd ${sd != null ? sd.toFixed(2) : "–"}%.`}>
            <span>{winWord} {sgn(today, 1)}% <span className="scv-grey">money-weighted</span></span>
            {oneDay && today != null && mean != null && sd ? (() => { const lo = Math.min(mean - 2.5 * sd, today), hi = Math.max(mean + 2.5 * sd, today), P = (v: number) => `${(((v - lo) / (hi - lo)) * 100).toFixed(1)}%`;
              return <span className="scv-scale" style={{ width: 220, margin: 0, display: "inline-block" }}><i style={{ left: P(mean - sd), width: `calc(${P(mean + sd)} - ${P(mean - sd)})`, background: "color-mix(in srgb, var(--text) 18%, transparent)" }} /><b className="is-buy" style={{ left: P(today), background: today >= 0 ? GREEN : RUST }} /></span>; })() : null}
            <span>{z == null ? (oneDay ? "normal not measured" : "normal is for one session only") : zBandWord(z)}</span>
          </div>
        </div>
        <div ref={slRef} data-el="TC-SLOPE" title={`Derived rank (the leaders' 63-session return vs every ${kind}), ${R.length} sessions: #${r0} on ${D[0] ?? ""} to #${rN} today; ${t.climb >= 0 ? "up" : "down"} ${Math.abs(t.climb)} places in 20 sessions.`}>
          <p className="tcv-line">Rank by 3-month return, each day for 3 months (of {uni}, top is better)</p>
          {slW > 0 && <svg width={slw} height={sh} role="img" aria-label={`rank ${r0} to ${rN}`}>
            <line x1="4" x2={slw - 70} y1={sly(Math.round(uni / 4))} y2={sly(Math.round(uni / 4))} stroke="var(--grey-5)" strokeDasharray="2 3" />
            <polyline points={R.map((rk, i) => `${slx(i).toFixed(1)},${sly(rk).toFixed(1)}`).join(" ")} fill="none" stroke="var(--text)" strokeWidth="1.6" />
            {rN != null && <circle cx={slx(R.length - 1)} cy={sly(rN)} r="4" fill="var(--text)" />}
            <text x={slw - 62} y={rN != null ? sly(rN) + 4 : 12} className="scv-lab is-b" data-chart-label="1">#{r0}→#{rN}</text>
            <text x="6" y={sly(Math.round(uni / 4)) - 3} className="scv-lab is-grey" data-chart-label="1">top 25%</text>
          </svg>}
        </div>
      </section>

      <section className="tcv-mid">
        <div>
          <h3>Members on the report card</h3>
          <div ref={swRef} data-el="TC-SWARM" title={`${graded.length} of ${M.length} members carry a report card; filled dot = big buyers on the presence list. ${M.length - graded.length} not graded.`}>
            {!graded.length && <p className="scv-grey">No member carries a report card tonight (the nightly grades the setup candidates only).</p>}
            {swW > 0 && graded.length > 0 && <svg width={sw} height={66} role="img" aria-label="members on the 0 to 100 report-card axis">
              <line x1={sx(0)} x2={sx(100)} y1="56" y2="56" stroke="var(--text)" />
              {[0, 50, 100].map((v) => <text key={v} x={sx(v)} y="66" textAnchor="middle" className="scv-lab is-grey" data-chart-label="1">{v}</text>)}
              {placed.map((p) => <circle key={p.s} cx={p.x} cy={p.y} r="4" fill={p.big ? "var(--text)" : "var(--card)"} stroke="var(--text)" style={{ cursor: "pointer" }} onClick={() => onStock(p.s)}><title>{`${p.s}: report card ${Math.round(p.g)}${p.big ? " · big buyers" : ""}`}</title></circle>)}
            </svg>}
          </div>
          <div className="tcv-ready" data-el="TC-READY">
            {readyNames.length ? readyNames.map((m) => <button type="button" key={m.s} onClick={() => onStock(m.s)} title={`${m.s}: ready on the setups board${m.big ? ", big buyers on the list" : ""}`}><b>{m.s}</b><i><em style={{ width: `${m.g ?? 0}%` }} /></i><span>{m.g != null ? Math.round(m.g) : "–"}</span><span className="scv-grey">{m.big ? "big buyers" : ""}</span></button>)
              : <p className="scv-grey">No member is ready on the setups board tonight.</p>}
          </div>
          <div className="tcv-share" data-el="TC-SHARE" data-n={shareN} title={`Members up over the row's window (window: ${winWord}, n = ${shareN}); the same numbers as the row you opened.`}>
            {shareN >= 5 && <span className="tcv-sbar"><i style={{ width: `${(100 * up) / shareN}%` }} /></span>}
            <span>{shareLine(up, shareN, winWord)}</span>
          </div>
        </div>
        <div>
          <h3>Member moves, 20 sessions</h3>
          <div className="tcv-heat" data-el="TC-HEAT" title={`${hDates[0] ?? ""} to ${hDates[hDates.length - 1] ?? ""}; ${heatRows.length} of ${M.length} members shown (best report card first).`}>
            {heatRows.map((m) => { const d = (mh?.members?.[m.s]?.d1 ?? []).slice(-20);
              return <div key={m.s} className="tcv-hrow"><button type="button" onClick={() => onStock(m.s)}>{m.s}</button><span className="tcv-cells">{d.map((v, i) => <i key={i} style={{ background: cell(v) }} title={`${m.s} ${hDates[i] ?? ""}: ${sgn(v, 2)}%`} />)}</span></div>; })}
            {!heatRows.length && <p className="scv-grey">No member history for this group.</p>}
          </div>
          <p className="tcv-line" data-chart-label="1">{CARD_HEAT_LEGEND}</p>
        </div>
      </section>
      <p className="scv-ticks" data-el="TC-TICKS"><span>Older signals</span>
        {t.checks.map(([n, ok, txt]) => <i key={n} className={"scv-tick" + (ok ? " is-on" : "")} title={`${n}: ${txt}`} aria-label={`${n}: ${txt}`} />)}
        <span className="scv-grey">full panels in LAB › Retired</span></p>
    </div>
  );
}
