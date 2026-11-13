/* DESK v2 (redesign pass, 9 Nov 2026): the state-driven home screen. Five blocks in the method's order:
   1 where is the market · 2 what works here · 3 who qualifies tonight · 4 how much · 5 what do I hold.
   Each block: one hero picture that answers its question, one plain sentence, one "open" link into the drill-down.
   Brief: design/ux_overhaul/briefs/V2_DESK_2026-11.md. Data: web/public/data payloads only; the math is in ./deskV2Data.ts and lib/deskData.ts.
   Each block reads only its own payloads and prints one plain sentence when one is missing; the desk never goes blank. */
import { applyLook } from "@/theme/init";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { StateRibbon } from "@/components/StateRibbon";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import { loadJson } from "@/lib/fileMeta";
import { buildRibbon, exitLine, orderText, sizeParts, tierHeadline, MOOD_OF_STATE, PHASE_WORD, STATE_WORD, type BoardRow, type CalSession, type DeskLane, type Graded, type Mood } from "@/lib/deskData";
import {
  cap, cellX, inr, isMood, MOODS, oddsView, pct, readyRanked, roomView, score1, setupName, shortDay, sizeSteps, smRows, swarm, worksSentence,
  type Cell, type SmRow, type SnipeWindow,
} from "./deskV2Data";
import { EdgeBook, type EdgeBookFile } from "./EdgeBook";
import { Conviction, num, type ConvictionFile } from "./Conviction";
import { BreadthStrip, TipProvider } from "./dash";
import { REGIME_WORD } from "./EdgeBook";
import { DeskClean } from "./DeskClean";
import "./desk.css";

/* ---------- payload shapes (only the fields the desk reads) ---------- */
interface MarketState {
  session?: string;
  router?: { state?: { value?: string } };
  phase?: { value?: string };
  days_since_flush?: { value?: number };
  backdrop_sentence?: string;
  transitions?: { median_run_sessions?: number | null; p_holds?: Record<string, number | null> | null; state?: string | null; not_covered?: string; asof?: string };
  absorption?: { pc1_share_20d?: number; tercile_label?: string; tercile_cuts_pct?: number[]; fixed_bucket_label?: string; asof?: string };
}
interface DecisionStrip {
  state?: { router?: string; effective_state?: string; small_mid_state?: string };
  tonight_mood?: { mood?: string; effective_mood?: string; large_cap_mood?: string; note?: string };
  lanes?: (DeskLane & { examples?: string[] })[];
}
interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
interface Setups {
  totals?: { ready?: number };
  readyAll?: string[];
  deskBoard?: (BoardRow & { alphaRank?: number })[];
  stocks?: Record<string, { th?: string; graded?: Graded | null }>;
  snipes?: { sizeMultiplier?: number };
  setupTypeEdge?: { setupType?: string; name?: string; state_used?: string; meanR15d?: number; meanR15dN?: number }[];
}
interface Presence { rows?: { s: string; tier?: string }[] }
interface Snipe { brake?: { active?: boolean; strikeMultiplier?: number; reason?: string }; byMood?: Record<string, { last40?: SnipeWindow }> }
interface LabProv { lanes?: { id: string; maturity?: string }[] }
interface Positions {
  status?: string; asof?: string; positions?: { symbol?: string; s?: string; decision?: { headline?: string } }[];
  guardrails?: { trade_caps?: { today?: { count?: number; cap?: number }; week?: { count?: number; cap?: number } } };
  limits?: { pnl?: Record<string, { pct?: number; drawdown_pct?: number; limit_pct?: number; used_fraction?: number; hit?: boolean }>; state?: string };
}
interface Data { ms: MarketState | null; ds: DecisionStrip | null; cal: MoodCal | null; st: Setups | null; pr: Presence | null; sb: Snipe | null; lp: LabProv | null; pos: Positions | null; eb: EdgeBookFile | null; cv: ConvictionFile | null }

const FILES = { ms: "market_state.json", ds: "decision_strip.json", cal: "mood_calendar.json", st: "setups.json", pr: "presence.json", sb: "snipe_ledger_summary.json", lp: "lab_provenance.json", pos: "positions_copilot.json", eb: "edge_book.json", cv: "conviction.json" } as const;
type Key = keyof typeof FILES;

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}

export function DeskScreen({ onNav }: { onNav: (t: string) => void }) {
  const [d, setD] = useState<Data | null>(null);
  const small = useSmall();
  const [open, setOpen] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    Promise.all((Object.keys(FILES) as Key[]).map(async (k) => [k, await loadJson(FILES[k]).catch(() => null)] as const)).then((rows) => {
      if (live) setD(Object.fromEntries(rows.map(([k, v]) => [k, v ?? null])) as unknown as Data);
    });
    return () => { live = false; };
  }, []);
  const missing = d ? (Object.keys(FILES) as Key[]).filter((k) => !d[k]).map((k) => FILES[k]) : [];
  /* two looks for the same desk (owner, 12 Nov 2026): "clean" (default) and "classic" (the newsprint desk). The choice is kept
     in this browser; ?desk=classic or ?desk=clean in the address forces one, which is how the verifiers pin the look they test. */
  const [look, setLook] = useState<"clean" | "classic">(() => {
    try { const q = new URLSearchParams(window.location.search).get("desk"); if (q === "classic" || q === "clean") return q; const v = window.localStorage.getItem("satmaps.deskLook"); return v === "classic" ? "classic" : "clean"; } catch { return "clean"; }
  });
  const pick = (v: "clean" | "classic") => { setLook(v); applyLook(v, true); };
  const switcher = (
    <div className="dc-seg desk-look" role="group" aria-label="Desk look" data-el="DESK-LOOK">
      <button type="button" aria-pressed={look === "clean"} className={look === "clean" ? "is-on" : ""} onClick={() => pick("clean")}>Clean</button>
      <button type="button" aria-pressed={look === "classic"} className={look === "classic" ? "is-on" : ""} onClick={() => pick("classic")}>Classic</button>
    </div>
  );
  return (
    <div className={`satmaps-app desk-root${look === "clean" ? " dc-root" : ""}`} data-desk="1" data-look={look}>
      <div className="sm-root"><Masthead current="desk" onNav={onNav} /></div>
      <HonestyLine screen="desk" what="where the market is, what works in it, who qualifies" doText="size it and hold it" files={["decision_strip.json", "market_state.json", "mood_calendar.json", "setups.json"]} primary="decision_strip.json" />
      {!d && <div className="desk-wait" role="status">Loading the desk…</div>}
      {d && look === "clean" && <DeskClean d={d} onNav={onNav} onOpen={setOpen} switchTheme={null /* the Clean / Classic switch lives in the clean masthead on every screen (nav/MastNav.tsx) */} steps={cleanSteps(d)}
        extra={<><Lanes d={d} effMood={effOf(d)} onNav={onNav} /><Qualify d={d} onNav={onNav} onOpen={setOpen} /><Hold d={d} onNav={onNav} /></>} />}
      {d && look === "classic" && <><div className="desk-lookbar">{switcher}</div><DeskBody d={d} small={small} onNav={onNav} onOpen={setOpen} missing={missing} /></>}
      {open && <StockOverlay sym={open} onClose={() => setOpen(null)} />}
    </div>
  );
}

/* helpers for the clean look: the same mood and size steps the classic blocks compute */
const effOf = (d: Data): Mood | null => { const eff = d.ds?.state?.effective_state ?? null; return (eff ? MOOD_OF_STATE[eff] : null) ?? (isMood(d.ds?.tonight_mood?.effective_mood) ? d.ds!.tonight_mood!.effective_mood as Mood : null); };
function cleanSteps(d: Data) {
  if (!d.st || typeof d.st.snipes?.sizeMultiplier !== "number") return [];
  const maturity = d.lp?.lanes?.find((l) => l.id === "MANAS:MANAS_MA_PULLBACK")?.maturity ?? null;
  return sizeSteps(sizeParts(Number(d.st.snipes.sizeMultiplier), maturity, d.sb?.brake ?? null), maturity, d.sb?.brake?.reason, effOf(d)).map((s) => ({ key: s.key, word: s.word, run: s.run, hover: s.hover }));
}

function DeskBody({ d, small, onNav, onOpen, missing }: { d: Data; small: boolean; onNav: (t: string) => void; onOpen: (s: string) => void; missing: string[] }) {
  const eff = d.ds?.state?.effective_state ?? null;
  const effMood: Mood | null = (eff ? MOOD_OF_STATE[eff] : null) ?? (isMood(d.ds?.tonight_mood?.effective_mood) ? d.ds!.tonight_mood!.effective_mood as Mood : null);
  const [sel, setSel] = useState<string | null>(null);   // selected watch card (block 3) -> sized in block 4
  const [fam, setFam] = useState<string | null>(null);   // selected setup type (block 2) -> dims other cards
  return (
    <TipProvider>
    <main className="desk" data-desk-body="1">
      <div className="desk-grid is-dash">
        <Where d={d} small={small} effMood={effMood} onNav={onNav} />
        <EdgeBook book={d.eb} onNav={onNav} onOpen={onOpen} fam={fam} setFam={setFam} />
        <Conviction file={d.cv} onNav={onNav} onOpen={onOpen} sel={sel} setSel={setSel} fam={fam} />
        <Size d={d} effMood={effMood} onNav={onNav} sel={sel} />
        <Hold d={d} onNav={onNav} />
      </div>
      <footer className="desk-foot">
        <details className="desk-old" data-el="D2-OLD-DRAWER"><summary title={`Forward paper by mood, ${d.ds?.lanes?.length ?? 0} lanes`}>Forward paper</summary><Lanes d={d} effMood={effMood} onNav={onNav} /></details>
        <details className="desk-old" data-el="D3-OLD-DRAWER"><summary title="All ready names, ranked by report card (the older list)">All {d.st?.totals?.ready ?? d.st?.readyAll?.length ?? 0} ready names</summary><Qualify d={d} onNav={onNav} onOpen={onOpen} /></details>
        <Drawer d={d} effMood={effMood} missing={missing} />
        <span className="desk-foot-r">analytics, not advice</span>
      </footer>
    </main>
    </TipProvider>
  );
}

/* ---------- shared pieces ---------- */
function Block({ n, title, open, onNav, children, wide, side, old }: { n: number; title: string; open: [string, string]; onNav: (t: string) => void; children: ReactNode; wide?: boolean; side?: ReactNode; old?: boolean }) {
  return (
    <section className={`desk-block${wide ? " is-wide" : ""}`} data-desk-block={old ? undefined : String(n)} data-el={old ? `D${n}-OLD` : `D${n}`}>
      <header className="desk-bt"><h2>{!old && <span className="desk-num">{n}</span>} {title}</h2>{side}<button type="button" className="desk-open" onClick={() => onNav(open[0])} data-open={open[0]}>open {open[1]} →</button></header>
      {children}
    </section>
  );
}
const Missing = ({ children, el }: { children: ReactNode; el?: string }) => <p className="desk-grey" data-el={el ?? "D-MISSING"} data-missing="1">{children}</p>;
const moodWord = (state: string | null | undefined): string => (state ? MOOD_OF_STATE[state] ?? STATE_WORD[state] ?? state.toLowerCase() : "not read");

/* ---------- block 1: where is the market ---------- */
function Where({ d, small, effMood, onNav }: { d: Data; small: boolean; effMood: Mood | null; onNav: (t: string) => void }) {
  const ms = d.ms, ds = d.ds;
  const router = ms?.router?.state?.value ?? ds?.state?.router ?? null;
  const largeMood: Mood | null = isMood(ds?.tonight_mood?.mood) ? ds!.tonight_mood!.mood as Mood : router ? MOOD_OF_STATE[router] ?? null : null;
  const tonight = String(d.cal?.tonight_session ?? ms?.session ?? "");
  const ribbon = useMemo(() => (d.cal?.sessions ? buildRibbon(d.cal.sessions, tonight, small ? 40 : 120, { mood: largeMood, router, phase: ms?.phase?.value ?? null }) : null), [d, tonight, small, largeMood, router, ms]);
  const phase = ms?.phase?.value ? PHASE_WORD[ms.phase.value] ?? ms.phase.value.toLowerCase() : null;
  const days = ms?.days_since_flush?.value;
  const sub = [router ? `large caps ${moodWord(router)}` : null, phase === "bounce" ? "rebounding" : phase, typeof days === "number" ? `${days} sessions since the washout` : null].filter(Boolean).join(" · ");
  return (
    <Block n={1} title="Where is the market?" open={["market", "MARKET"]} onNav={onNav} wide>
      <div className="dk-where"><BreadthStrip label={d.eb?.regime?.label ? REGIME_WORD[d.eb.regime.label] ?? null : null} marks={[
        { k: "20-day", v: (d.ms as { breadth?: Record<string, { value?: number }> } | null)?.breadth?.pct_above_20d?.value ?? null },
        { k: "50-day", v: d.eb?.regime?.breadth_pct ?? (d.ms as { breadth?: Record<string, { value?: number }> } | null)?.breadth?.pct_above_50d?.value ?? null, main: true },
        { k: "200-day", v: (d.ms as { breadth?: Record<string, { value?: number }> } | null)?.breadth?.pct_above_200d?.value ?? null }]} />
      <div className="desk-where">
        <div className="desk-where-l">
          {eff(d) ? (
            <p className="desk-head" data-el="D1-HEAD" title={`${tierHeadline(eff(d), "small")} (decision_strip.json state.effective_state)`}>
              <i className={`desk-sw m-${effMood ?? "none"}`} aria-hidden="true" />{cap(effMood ?? "not read")} for small and mid caps
            </p>
          ) : <Missing el="D1-HEAD">Mood not read tonight: the market state file is missing.</Missing>}
          {sub && <p className="desk-sub2" title={router ? `${tierHeadline(router, "large")} (market_state.json router.state.value)` : ""}>{sub}</p>}
          {ms?.backdrop_sentence ? <p className="desk-backdrop" title="market_state.json backdrop_sentence (layers L0–L4)">{ms.backdrop_sentence}</p> : ms ? <p className="desk-grey">Backdrop not in tonight's file.</p> : null}
        </div>
        <div className="desk-where-r">
          {ribbon ? (
            <div className="desk-rib" data-el="D1-RIBBON">
              <StateRibbon cells={ribbon} label="Large-cap mood by session, last sessions, today at the right edge" />
              <Tile large={largeMood} small={effMood} />
            </div>
          ) : <Missing el="D1-RIBBON">Mood history missing tonight (mood calendar file not loaded).</Missing>}
          {ribbon && <p className="desk-cap" data-chart-label="1"><span><Key m="sunny" /> sunny <Key m="bumpy" /> bumpy <Key m="stormy" /> stormy</span><span>large-cap mood · last {ribbon.length} sessions</span><span className="desk-cap-tile">tonight, two tiers →</span></p>}
          <div className="desk-where-meters">
            {ms ? <Absorb a={ms.absorption} /> : null}
            {ms ? <OddsStrip t={ms.transitions} router={router} /> : <Missing>Market state file missing: no backdrop, gauge or odds tonight.</Missing>}
          </div>
        </div>
      </div>
      </div>
    </Block>
  );
}
const eff = (d: Data) => d.ds?.state?.effective_state ?? null;
const Key = ({ m }: { m: Mood }) => <i className={`desk-key m-${m}`} aria-hidden="true" />;

/* Two-tier tonight tile: top = large caps (router), bottom = small and mid (effective state). Sits at the ribbon's right edge. */
function Tile({ large, small }: { large: Mood | null; small: Mood | null }) {
  return (
    <div className="desk-tile" data-el="D1-TILE" role="img" aria-label={`tonight: large caps ${large ?? "not read"}, small and mid caps ${small ?? "not read"}`}>
      <span className={`m-${large ?? "none"}`} data-tier="large" title={`Large caps tonight: ${large ?? "not read"} (decision_strip.json tonight_mood.mood)`}><b data-chart-label="1">large</b></span>
      <span className={`m-${small ?? "none"}`} data-tier="small" title={`Small and mid caps tonight: ${small ?? "not read"} (decision_strip.json tonight_mood.effective_mood)`}><b data-chart-label="1">small·mid</b></span>
    </div>
  );
}

/* Stocks moving together: share of the 20-day moves explained by one common factor; 0-50 % scale, ticks at the tercile cuts. */
function Absorb({ a }: { a: MarketState["absorption"] }) {
  if (!a || typeof a.pc1_share_20d !== "number") return <p className="desk-grey" data-el="D1-ABSORB">Stocks moving together: not in tonight's file.</p>;
  const v = a.pc1_share_20d * 100, X = (p: number) => `${Math.max(0, Math.min(100, (p / 50) * 100)).toFixed(1)}%`;
  const cuts = (a.tercile_cuts_pct ?? []).filter((c) => typeof c === "number");
  return (
    <div className="desk-absorb" data-el="D1-ABSORB" title={`One common factor explains ${v.toFixed(1)}% of the last 20 days' moves; history cuts ${cuts.map((c) => `${c}%`).join(" / ")} (market_state.json absorption.pc1_share_20d, tercile_cuts_pct)`}>
      <span className="desk-ml" data-chart-label="1">moving together</span>
      <span className="desk-gauge">
        {cuts.map((c) => <i key={c} className="desk-tick" data-tercile-tick="1" style={{ left: X(c) }} />)}
        <i className="desk-gdot" style={{ left: X(v) }} />
      </span>
      <span className="desk-mv" data-chart-label="1">{a.tercile_label ?? "?"} · {v.toFixed(0)}% of 20-day moves</span>
    </div>
  );
}

/* Odds the mood holds: three dots (5 / 10 / 20 sessions), area = chance. Router (large-cap) based, so labelled with the large-cap mood. */
function OddsStrip({ t, router }: { t: MarketState["transitions"]; router: string | null }) {
  const o = oddsView(t);
  const day = shortDay(t?.asof);
  if (!o.any) return <p className="desk-grey" data-el="D1-ODDS" title={`market_state.json transitions: ${t?.not_covered ?? "no fields"}`}>Mood odds not computed.</p>;
  return (
    <div className="desk-odds" data-el="D1-ODDS" title="market_state.json transitions.p_holds, median_run_sessions (large-cap router basis)">
      <span className="desk-ml" data-chart-label="1">large caps' {moodWord(t?.state ?? router)} spell holds</span>
      {o.dots.map((x) => <span key={x.h} className="desk-odot" data-chart-label="1"><i style={{ transform: `scale(${x.p == null ? 0 : Math.sqrt(Math.max(0, Math.min(1, x.p)))})` }} className={x.p == null ? "is-na" : ""} />{x.h}s {x.p == null ? "n/a" : `${Math.round(x.p * 100)}%`}</span>)}
      <span className="desk-mv" data-chart-label="1">usually {o.median ?? "?"} sessions</span>
    </div>
  );
}

/* ---------- block 2: what works here (lane x mood small multiples) ---------- */
function Lanes({ d, effMood, onNav }: { d: Data; effMood: Mood | null; onNav: (t: string) => void }) {
  const mood: Mood = effMood ?? "bumpy";
  const { drawn, thin } = useMemo(() => smRows(d.ds?.lanes, d.sb?.byMood ?? null, mood), [d, mood]);
  const asof = d.ds?.lanes?.map((l) => l.by_mood?.[mood]?.asof).filter((x): x is string => !!x && x.length >= 10).sort()[0];
  if (!d.ds?.lanes) return <Block n={2} old title="What works here?" open={["lab", "LAB"]} onNav={onNav}><Missing el="D2-ONE-LINE">Lane file missing tonight: what works by mood cannot be drawn.</Missing></Block>;
  const nullTonight = thin.filter((r) => r.tonight === null && r.id !== "LEADER_PULLBACK");
  const countedThin = thin.filter((r) => r.tonight !== null);
  return (
    <Block n={2} old title={`Forward paper: what works in ${mood} markets?`} open={["lab", "LAB"]} onNav={onNav}>
      <p className="desk-answer" data-el="D2-ANSWER">{worksSentence(drawn, thin)}</p>
      <p className="desk-scope" data-el="D2-SCOPE" title={`Tonight's mood = small and mid state (decision_strip.json state.effective_state); other moods drawn beside it from the same lanes[].by_mood fields`}>in this state (outlined) · studies to {shortDay(asof)}</p>
      {drawn.length > 0 ? (
        <div className="desk-sm" data-el="D2-SM" role="table" aria-label="Lanes by market mood">
          <div className="desk-sm-h" role="row" data-chart-label="1">
            <span />
            {MOODS.map((m) => <span key={m} className={m === mood ? "is-tonight" : ""} data-tonight-col={m === mood ? "1" : undefined}>{m === mood ? `${m} · tonight` : m}</span>)}
            <span>names tonight</span>
          </div>
          {drawn.map((r) => <SmRowView key={r.id} r={r} mood={mood} />)}
        </div>
      ) : <Missing el="D2-SM">No lane has 20 or more cases in {mood} markets yet.</Missing>}
      {thin.length > 0 && (
        <p className="desk-thin" data-el="D2-THIN" title={thin.map((r) => r.cells[mood].hover).join("\n")}>
          <span className="desk-thin-h" title="fewer than 20 cases in this mood">Not enough proof yet:</span>{" "}
          {countedThin.map((r) => <span key={r.id} className="desk-thin-i">{cap(r.short)} <Squares n={r.tonight} /></span>)}
          {nullTonight.length > 0 && <span className="desk-thin-i">{nullTonight.map((r) => cap(r.short)).join(", ")} <em className="desk-nc">tonight not counted</em></span>}
        </p>
      )}
      <p className="desk-legend" data-chart-label="1" data-explains="1"><i className="desk-lg-dot" /> average <i className="desk-lg-wh" /> likely range · right of centre = better than random picks (leaders bought on a dip: R per trade)</p>
    </Block>
  );
}
function SmRowView({ r, mood }: { r: SmRow; mood: Mood }) {
  const c = r.cells[mood];
  return (
    <div className="desk-sm-r" role="row" data-lane={r.id} data-tone={r.tone}>
      <span className="desk-sm-n"><b data-chart-label="1">{r.name}</b><em className={`desk-vw tone-${r.tone}`}>{c.verdict}</em></span>
      {MOODS.map((m) => <CellView key={m} c={r.cells[m]} unit={r.unit} tonight={m === mood} />)}
      <span className="desk-sm-t">{r.id === "LEADER_PULLBACK" ? <em className="desk-nc" title="The leader dip ledger has no count of names tonight" data-chart-label="1">—</em> : <Squares n={r.tonight} />}</span>
    </div>
  );
}
function CellView({ c, unit, tonight }: { c: Cell; unit: SmRow["unit"]; tonight: boolean }) {
  const cls = `desk-cell${tonight ? " is-tonight" : ""}${c.drawn ? ` tone-${c.tone}` : (c.n ?? 0) > 0 ? " is-few" : " is-none"}`;
  return (
    <span className={cls} data-mood={c.mood} data-drawn={c.drawn ? "1" : "0"} data-verdict={c.verdict} title={`${c.hover}${c.n != null ? ` · ${c.n} cases` : ""}`} role="cell">
      <i className="desk-zero" />
      {c.drawn && c.lo !== null && c.hi !== null && <i className="desk-wh" style={{ left: `${cellX(c.lo, unit).toFixed(1)}%`, width: `${Math.max(0.5, cellX(c.hi, unit) - cellX(c.lo, unit)).toFixed(1)}%` }} />}
      {c.drawn && c.mean !== null && <i className="desk-dot" style={{ left: `${cellX(c.mean, unit).toFixed(1)}%` }} />}
    </span>
  );
}
function Squares({ n }: { n: number | null }) {
  if (n === null) return <em className="desk-nc">not counted</em>;
  return <span className="desk-sq" aria-label={`${n} tonight`} data-chart-label="1">{Array.from({ length: Math.min(n, 12) }, (_, i) => <i key={i} />)}{n > 12 && <b className="desk-sq-more">+</b>}<em>{n}</em></span>;
}

/* ---------- block 3: who qualifies tonight ---------- */
const BOX = 40;
function Qualify({ d, onNav, onOpen }: { d: Data; onNav: (t: string) => void; onOpen: (s: string) => void }) {
  const st = d.st;
  const big = useMemo(() => new Set((d.pr?.rows ?? []).filter((r) => r.tier === "PRESENT" || r.tier === "IGNITED").map((r) => r.s)), [d]);
  const ready = useMemo(() => readyRanked(st?.readyAll, st?.stocks, big), [st, big]);
  const readySet = useMemo(() => new Set(ready.map((r) => r.s)), [ready]);
  const graded = useMemo(() => Object.entries(st?.stocks ?? {}).flatMap(([s, v]) => (typeof v.graded?.score_0_100 === "number" ? [{ s, score: v.graded.score_0_100, big: big.has(s) }] : [])), [st, big]);
  const sw = useMemo(() => swarm(graded, readySet, BOX), [graded, readySet]);
  if (!st) return <Block n={3} old title="All ready names by report card" open={["setups", "SETUPS"]} onNav={onNav}><Missing el="D3-TOP">Setups file missing tonight: no ready list.</Missing></Block>;
  const nReady = st.totals?.ready ?? st.readyAll?.length ?? 0;
  const top = ready.slice(0, 6);
  const board0 = st.deskBoard?.[0];
  const boardRow = board0 && !top.some((r) => r.s === board0.s) ? ready.find((r) => r.s === board0.s) ?? null : null;
  const best = ready[0];
  return (
    <Block n={3} old title="All ready names by report card" open={["setups", "SETUPS"]} onNav={onNav}>
      <p className="desk-answer" data-el="D3-HEAD">{nReady} {nReady === 1 ? "name is" : "names are"} ready tonight{best ? `; best report card: ${best.s}, ${score1(best.score)}` : ""}.</p>
      <p className="desk-scope" data-rank-header title="setups.json readyAll, ranked by stocks[s].graded.score_0_100">ready tonight, ranked by report card · all states (no per-mood data yet)</p>
      {!d.pr && <Missing>Big-buyer list missing tonight: no big-buyer marks.</Missing>}
      <div className="desk-swarm" data-el="D3-SWARM" role="img" aria-label={`${graded.length} graded names on a 0 to 100 report card; ${ready.length} ready names in ink`} style={{ height: `${BOX}px` }}>
        {sw.dots.map((t) => <i key={t.s} className={`${t.ready ? "is-ready" : ""}${t.big ? " is-big" : ""}`} title={`${t.s} · report card ${score1(t.score)}${t.ready ? " · ready tonight" : ""}${t.big ? " · big buyers" : ""}`} style={{ left: `calc(${t.x}% + ${(t.dx * (t.size / 2 + 0.5)).toFixed(1)}px)`, bottom: `${t.y}px`, width: `${t.size}px`, height: `${t.size}px` }} />)}
      </div>
      <p className="desk-axis" data-chart-label="1"><span>0</span><span>50</span><span>100</span></p>
      <p className="desk-legend" data-chart-label="1"><i className="desk-lg-ink" /> ready ({ready.length}) <i className="desk-lg-hollow" /> not ready ({graded.length - ready.length}) · ■ big buyers · ticks = base, mover, readiness, big buyers</p>
      <ol className="desk-top" data-el="D3-TOP">
        {top.map((c) => <ReadyRow key={c.s} c={c} board={board0?.s === c.s} onOpen={onOpen} />)}
        {boardRow && <ReadyRow c={boardRow} board onOpen={onOpen} of={ready.length} />}
      </ol>
      {board0 && !boardRow && !top.some((r) => r.s === board0.s) && <p className="desk-grey" data-el="D3-BOARD-TOP">Top of the setups board ({board0.s}) has no report card tonight.</p>}
    </Block>
  );
}
function ReadyRow({ c, board, onOpen, of }: { c: ReturnType<typeof readyRanked>[number]; board?: boolean; onOpen: (s: string) => void; of?: number }) {
  const g = c.g;
  const ticks: [string, number | null | undefined][] = [["base", g.base], ["mover", g.nature], ["readiness", g.readiness], ["big buyers", g.presence]];
  return (
    <li className={`desk-cand${of ? " is-board" : ""}`} data-rank={c.rank} data-board={board ? "1" : undefined} data-el={of ? "D3-BOARD-TOP" : undefined} title={`${c.s} · report card ${score1(c.score)} · ${c.rank} of the ready names · theme: ${c.theme || "n/a"}`}>
      <button type="button" className="desk-cn" onClick={() => onOpen(c.s)} data-chart-label="1">{c.s}</button>
      <span className="desk-cbar"><i style={{ width: `${Math.max(0, Math.min(100, c.score)).toFixed(1)}%` }} /></span>
      <span className="desk-cv" data-chart-label="1">{score1(c.score)}</span>
      <span className="desk-ticks">{ticks.map(([k, v]) => <i key={k} title={`${k} ${v == null ? "n/a" : v.toFixed(2)}`} style={{ height: `${Math.max(1, Math.round((v ?? 0) * 12))}px` }} />)}</span>
      <span className="desk-bb" title={c.bigBuyer ? "big buyers today (presence.json tier PRESENT or IGNITED)" : ""}>{c.bigBuyer ? "■" : ""}</span>
      {board && <span className="desk-why" data-chart-label="1">{of ? `${c.rank} of ${of} · ` : ""}top of the setups board</span>}
    </li>
  );
}

/* ---------- block 4: how much ---------- */
function Size({ d, effMood, onNav, sel }: { d: Data; effMood: Mood | null; onNav: (t: string) => void; sel: string | null }) {
  const [copied, setCopied] = useState(false);
  /* account size for the sizer: typed by the owner, kept in this browser only (never sent anywhere, never in a payload) */
  const [capital, setCapital] = useState<number>(() => { try { const v = Number(window.localStorage.getItem("satmaps.capital")); return Number.isFinite(v) && v > 0 ? v : 150000; } catch { return 150000; } });
  const saveCapital = (v: number) => { setCapital(v); try { window.localStorage.setItem("satmaps.capital", String(v)); } catch { /* private mode: keep it in memory */ } };
  const st = d.st;
  const maturity = d.lp?.lanes?.find((l) => l.id === "MANAS:MANAS_MA_PULLBACK")?.maturity ?? null;
  const ok = !!st && typeof st.snipes?.sizeMultiplier === "number";
  const p = sizeParts(Number(st?.snipes?.sizeMultiplier ?? NaN), maturity, d.sb?.brake ?? null);
  const steps = sizeSteps(p, maturity, d.sb?.brake?.reason, effMood);
  /* Owner decision 10 Nov 2026: the desk's candidate comes from the setup types with an edge in tonight's market
     (conviction.json focus[0]); the old board top (setups.json deskBoard[0]) is the fallback and stays in the hover. */
  const cv0 = d.cv?.focus?.find((r) => r.s === sel) ?? d.cv?.focus?.[0];
  const board0 = st?.deskBoard?.[0];
  const top = cv0 ? { s: cv0.s, setupType: cv0.setup, pivot: cv0.trigger, stop: cv0.stop } : board0;
  const text = cv0
    ? `Buy ${cv0.s} only on a strong close between ${cv0.trigger} and ${cv0.max_buy} (above the trigger, near the day's high, checked near 3:15 pm); stop ${cv0.stop}; ${p.size.toFixed(2)}% of capital = ${Math.max(0, Math.floor((capital * p.size / 100) / Math.max(0.01, cv0.trigger - cv0.stop)))} shares on ₹${capital} (${cv0.setup}, confidence ${cv0.score}). Analytics, not advice.`
    : orderText(board0, p.size);
  const copy = async () => { try { await navigator.clipboard?.writeText(text); setCopied(true); } catch { setCopied(false); } };
  return (
    <Block n={4} title="How much?" open={["tonight", "TONIGHT"]} onNav={onNav}>
      <div className="dk-size2"><div>
      {ok ? <p className="desk-size" data-el="D4-SIZE">{`${pct(p.size)} of capital per trade`}</p> : <Missing el="D4-SIZE">Size not read tonight: the setups file or its mood multiplier is missing.</Missing>}
      {!d.lp && <Missing>Lab file missing: evidence step assumed at full size.</Missing>}
      {!d.sb && <Missing>Leader dip ledger missing: brake step assumed off.</Missing>}
      {ok && <Waterfall steps={steps} base={p.base} />}
      </div><div>
      {ok && cv0 && (() => {
        const perShare = cv0.trigger - cv0.stop, riskRs = capital * p.size / 100;
        const shares = perShare > 0 ? Math.floor(riskRs / perShare) : 0, value = shares * cv0.trigger, atRisk = shares * perShare;
        const vPct = capital > 0 ? Math.min(100, (value / capital) * 100) : 0, rPct = capital > 0 ? Math.min(100, (atRisk / capital) * 100) : 0;
        return (
          <div className="dk-sizer" data-el="D4-SIZER" data-shares={shares} data-chart-label="1">
            <label className="dk-sz-in">my account ₹ <input type="number" min={10000} step={10000} value={capital} onChange={(e) => saveCapital(Math.max(0, Number(e.target.value) || 0))} aria-label="Account size in rupees" data-el="D4-CAPITAL" />
              <input type="range" min={50000} max={2000000} step={10000} value={Math.min(2000000, Math.max(50000, capital))} onChange={(e) => saveCapital(Number(e.target.value))} aria-label="Account size slider" /></label>
            <p className="dk-sz-big" data-el="D4-SHARES">{shares > 0 ? <>{shares.toLocaleString("en-IN")} shares of {cv0.s}</> : <>Too small for 1 share of {cv0.s}</>}</p>
            <div className="dk-sz-bar" role="img" aria-label={`position ₹${num(Math.round(value))} is ${vPct.toFixed(0)}% of the account; ₹${num(Math.round(atRisk))} at risk`} title={`Risk a trade = ${pct(p.size)} of ₹${num(capital)} = ₹${num(Math.round(riskRs))}; risk a share = trigger − stop = ₹${num(Number(perShare.toFixed(2)))}; shares = floor(risk ÷ risk a share).`}><i style={{ width: `${vPct}%` }} /><em style={{ width: `${rPct}%` }} /></div>
            <span className="desk-grey">₹{num(Math.round(value))} position ({vPct.toFixed(0)}% of account) · ₹{num(Math.round(atRisk))} lost if the stop hits</span>
          </div>
        );
      })()}
      </div></div>
      <div className="desk-order" data-act="1" data-el="D4-ORDER">
        {top ? (
          <span className="desk-otext" data-el="D4-TEXT" data-source={cv0 ? "conviction" : "board"} title={`${cv0 ? "conviction.json focus[0]" : "setups.json deskBoard[0]"}; old board top: ${board0?.s ?? "none"}; ${text}`}>
            {cv0
              ? <><b>{cv0.s}</b> · confidence {cv0.score} · {inr(cv0.trigger)}–{inr(cv0.max_buy)} · out below {inr(cv0.stop)}</>
              : <><b>{top!.s}</b> · {setupName(top!.setupType, st?.setupTypeEdge)} · buy above {inr(top!.pivot)} · wrong below {inr(top!.stop)}
                {(() => { const w = d.eb?.desk_check?.rows.find((r) => r.s === top!.s)?.tonight_word; return w && w !== "edge here" ? <em className="desk-noedge" data-el="D4-NOEDGE"> · this setup type: {w}</em> : null; })()}</>}
          </span>
        ) : <span className="desk-grey">No name on the setups board tonight.</span>}
        <button type="button" className="desk-copy" onClick={copy} disabled={!top} data-act-button="1">{copied ? "Copied" : "Copy order"}</button>
      </div>
    </Block>
  );
}
/* Step-down waterfall: outlined bar = size kept after the step, dashed box = the part the step removed, solid bar = tonight's size.
   Labels = the running size (2% → 1% → 0.25% → 0.25%); the factor word sits under each bar. SVG with % x so text never scales. */
function Waterfall({ steps, base }: { steps: ReturnType<typeof sizeSteps>; base: number }) {
  const H = 24, Y0 = 16, h = (v: number) => Math.max(1.5, (v / base) * H);
  return (
    <svg className="desk-wf" data-el="D4-WF" width="100%" height={Y0 + H + 22} role="img" aria-label={`size steps ${steps.map((s) => pct(s.run)).join(" → ")}`}>
      <line x1="0" x2="100%" y1={Y0 + H} y2={Y0 + H} className="desk-wf-base" />
      {steps.map((s, i) => {
        const cx = 12.5 + 25 * i, last = i === steps.length - 1;
        return (
          <g key={s.key} data-step={s.key} data-run={pct(s.run)}>
            <title>{s.hover}</title>
            {s.prev > s.run && <rect x={`${cx - 7}%`} width="14%" y={Y0 + H - h(s.prev)} height={h(s.prev) - h(s.run)} className="desk-wf-cut" />}
            <rect x={`${cx - 7}%`} width="14%" y={Y0 + H - h(s.run)} height={h(s.run)} className={last ? "desk-wf-now" : "desk-wf-kept"} />
            <text x={`${cx}%`} y={Y0 + H - h(s.prev) - 5} textAnchor="middle" className={`desk-wf-v${last ? " is-now" : ""}`}>{pct(s.run)}</text>
            <text x={`${cx}%`} y={Y0 + H + 16} textAnchor="middle" className="desk-wf-w">{s.word}</text>
          </g>
        );
      })}
    </svg>
  );
}

/* ---------- block 5: what do I hold ---------- */
function Hold({ d, onNav }: { d: Data; onNav: (t: string) => void }) {
  const pos = d.pos;
  const n = pos?.positions?.length ?? 0;
  const room = roomView(pos);
  const onTonight = (d.ds?.lanes ?? []).filter((l) => (l.tonight_count ?? 0) > 0);
  const noRule = onTonight.filter((l) => /not in any payload/.test(exitLine(l)));
  const withRule = onTonight.filter((l) => !/not in any payload/.test(exitLine(l)));
  return (
    <Block n={5} title="What do I hold?" open={["holdings", "HOLDINGS"]} onNav={onNav}>
      {!pos ? <Missing el="D5-HEAD">Holdings file missing tonight: holdings and room left not read.</Missing> : (
        <>
          <p className="desk-answer" data-el="D5-HEAD" title={`positions_copilot.json status ${pos.status ?? "n/a"}, as of ${pos.asof ?? "n/a"}`}>{n === 0 ? "Nothing held" : `${n} open ${n === 1 ? "trade" : "trades"}`}</p>
          {n > 0 && <ul className="desk-pos" data-el="D5-POS">{pos.positions!.slice(0, 6).map((p, i) => <li key={i} data-chart-label="1">{p.symbol ?? p.s ?? "?"}<em>{p.decision?.headline ?? ""}</em></li>)}</ul>}
          <div className="desk-room" data-el="D5-ROOM">
            {room.today && <Caps label="entries today" c={room.today} el="D5-TODAY" />}
            {room.week && <Caps label="this week" c={room.week} el="D5-WEEK" />}
            {room.limits.length > 0 && (
              <div className="desk-rr" title="Loss so far against each account limit (positions_copilot.json limits.pnl; limits are provisional)">
                <span className="desk-ml" data-chart-label="1">loss so far</span>
                <span className="desk-lims">{room.limits.map((l) => (
                  <span key={l.key} className={`desk-lim${l.hit ? " is-hit" : ""}`} data-limit={l.key} data-chart-label="1">
                    <span className="desk-lg"><i style={{ width: `${(l.used * 100).toFixed(0)}%` }} /></span>{l.label} {String(l.limit).replace("-", "−")}%
                  </span>
                ))}</span>
              </div>
            )}
          </div>
        </>
      )}
      {onTonight.length > 0 && (
        <p className="desk-grey" data-el="D5-EXIT" title={onTonight.map(exitLine).join("\n")}>
          {noRule.length > 0 && <span data-chart-label="1" title={`No exit rule on file: ${noRule.map((l) => SHORT_LANE(l)).join(", ")}`} />}
          {withRule.length > 0 && <> {withRule.map((l) => `${SHORT_LANE(l)}: exit rule on file`).join("; ")}.</>}
        </p>
      )}
    </Block>
  );
}
const SHORT_LANE = (l: DeskLane) => cap(({ EP_8_12_GAP: "8–12% results jumps", PRESENCE: "unusual buying", WASHOUT: "washout dips", IPO_SHALLOW_NARROW: "new listings", A1_PULLBACK_RECLAIM: "pullback reclaims" } as Record<string, string>)[l.id] ?? l.label);
function Caps({ label, c, el }: { label: string; c: { count: number; cap: number }; el: string }) {
  return (
    <div className="desk-rr" data-el={el} title={`${c.count} used of ${c.cap} (positions_copilot.json guardrails.trade_caps)`}>
      <span className="desk-ml" data-chart-label="1">{label}</span>
      <span className="desk-caps">{Array.from({ length: Math.min(c.cap, 20) }, (_, i) => <i key={i} className={i < c.count ? "is-used" : ""} />)}</span>
      <span className="desk-mv" data-chart-label="1">{Math.max(0, c.cap - c.count)} of {c.cap} left</span>
    </div>
  );
}

/* ---------- drawer: every value moved off the face ---------- */
function Drawer({ d, effMood, missing }: { d: Data; effMood: Mood | null; missing: string[] }) {
  const mood: Mood = effMood ?? "bumpy";
  const t = d.ms?.transitions;
  const ready = readyRanked(d.st?.readyAll, d.st?.stocks, new Set());
  const themes = [...new Set(ready.map((r) => r.theme).filter(Boolean))];
  const maturity = d.lp?.lanes?.find((l) => l.id === "MANAS:MANAS_MA_PULLBACK")?.maturity ?? "not in payload";
  const p = sizeParts(Number(d.st?.snipes?.sizeMultiplier ?? NaN), maturity, d.sb?.brake ?? null);
  return (
    <details className="desk-drawer" data-el="D-DRAWER">
      <summary>Read all values</summary>
      <div className="desk-dr">
        <h3>Where is the market</h3>
        <p>Ribbon history: large-cap mood by session (mood_calendar.json, router basis); small and mid history not recorded yet; today from the live state. {d.ds?.tonight_mood?.note ?? ""}</p>
        <p>Odds the mood holds (market_state.json transitions, router basis): median run {t?.median_run_sessions ?? "not computed"} sessions; holds in 5 / 10 / 20: {["5", "10", "20"].map((h) => t?.p_holds?.[h] ?? "not computed").join(" / ")}{t?.not_covered ? ` (${t.not_covered})` : ""}.</p>
        <p>Stocks moving together: {d.ms?.absorption?.tercile_label ?? "n/a"} ({d.ms?.absorption?.fixed_bucket_label ?? "n/a"}), share {d.ms?.absorption?.pc1_share_20d ?? "n/a"}, cuts {(d.ms?.absorption?.tercile_cuts_pct ?? []).join(" / ")}.</p>
        <h3>What works, every mood</h3>
        <ul>{(d.ds?.lanes ?? []).map((l) => <li key={l.id}>{l.label}: {MOODS.map((m) => `${m} ${l.by_mood?.[m]?.word ?? "n/a"} — ${l.by_mood?.[m]?.number ?? "no row"}`).join(" | ")}</li>)}
          {d.sb?.byMood && <li>Leaders bought on a dip (snipe_ledger_summary.json byMood, last 40 trades): {MOODS.map((m) => { const w = d.sb!.byMood![m]?.last40; return `${m} n ${w?.n ?? "?"}, ${w?.meanR ?? "?"}R, CI ${w?.ci95?.join(" to ") ?? "n/a"}, ${w?.sessions ?? "?"} sessions ${shortDay(w?.from)}–${shortDay(w?.to)}`; }).join(" | ")}</li>}
        </ul>
        <p>Tonight's column = {mood} (small and mid state, decision_strip.json state.effective_state). Lane figures are lift vs random picks at 20 sessions, not R. Coaches: pooled across all moods (setups.json setupTypeEdge), not split by mood yet, so not drawn on the desk.</p>
        <h3>Who qualifies</h3>
        <p>All {ready.length} ready names by report card: {ready.map((r) => `${r.s} ${score1(r.score)}`).join(", ")}.</p>
        <p>Setups board ({d.st?.deskBoard?.length ?? 0} names, ranked by alpha rank): {(d.st?.deskBoard ?? []).map((b) => `${b.s} ${b.alphaRank ?? "?"}`).join(", ")}.</p>
        <p>Themes of the ready names: {themes.join(" · ") || "n/a"}.</p>
        <h3>How much</h3>
        <p>Base {p.base}% per trade is an assumption (no payload field holds it). Mood {Math.round(p.mood * 100)}% of normal; evidence {Math.round(p.pilot * 100)}% while the Manas pullback lane is {maturity}; brake {Math.round(p.brake * 100)}% ({d.sb?.brake?.reason ?? "n/a"}).</p>
        <p>Order text: {orderText(d.st?.deskBoard?.[0], p.size)}</p>
        <h3>Files</h3>
        <p>Every number on the desk is read from a payload field: {Object.values(FILES).join(", ")}.{missing.length ? ` Missing tonight: ${missing.join(", ")}.` : ""}</p>
      </div>
    </details>
  );
}
