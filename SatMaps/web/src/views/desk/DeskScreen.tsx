/* DESK (UX overhaul v2, step 2): the state-driven home screen. Five blocks in the method's order:
   1 where is the market · 2 what works here · 3 who qualifies tonight · 4 how much · 5 what do I hold.
   Each block: one hero visual, one sentence, one "open" link into the drill-down that holds the depth.
   Data: web/public/data payloads only; the math lives in lib/deskData.ts. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { StateRibbon } from "@/components/StateRibbon";
import { loadJson } from "@/lib/fileMeta";
import {
  barTone, buildRibbon, candidates, clip1, exitLine, laneRow, orderText, PHASE_WORD, sizeParts, snipeRow, tierHeadline, MOOD_OF_STATE,
  type Cand, type DeskLane, type LaneRow, type Mood, type SizeParts, type BoardRow, type CalSession, type Graded,
} from "@/lib/deskData";
import "./desk.css";

/* ---------- payload shapes (only the fields the desk reads) ---------- */
interface MarketState {
  session?: string;
  router: { state: { value: string } };
  phase: { value: string };
  days_since_flush: { value: number };
  backdrop_sentence?: string;
  transitions?: { median_run_sessions?: number; p_holds?: Record<string, number | null> };
  absorption?: { pc1_share_20d?: number; tercile_label?: string };
}
interface DecisionStrip {
  state: { router: string; effective_state: string; small_mid_state: string };
  tonight_mood?: { mood: string };
  lanes: DeskLane[];
}
interface MoodCal { tonight_session?: string; sessions: Record<string, CalSession> }
interface Setups {
  totals?: { ready?: number };
  readyAll?: string[];
  deskBoard?: (BoardRow & { alphaRank?: number })[];
  stocks?: Record<string, { th?: string; graded?: Graded | null }>;
  snipes?: { sizeMultiplier?: number };
}
interface Presence { rows?: { s: string; tier?: string }[] }
interface Snipe { brake?: { active?: boolean; strikeMultiplier?: number }; byMood?: Record<string, { last40?: { n?: number; meanR?: number | null; ci95?: [number, number] | null; insufficient?: boolean } }> }
interface LabProv { lanes?: { id: string; maturity?: string }[] }
interface Positions { status?: string; positions?: unknown[] }

interface Data { ms: MarketState; ds: DecisionStrip; cal: MoodCal; st: Setups; pr: Presence; sb: Snipe; lp: LabProv; pos: Positions }

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}

export function DeskScreen({ onNav }: { onNav: (t: string) => void }) {
  const [d, setD] = useState<Data | null>(null);
  const [missing, setMissing] = useState<string[]>([]);
  const small = useSmall();
  useEffect(() => {
    const files = { ms: "market_state.json", ds: "decision_strip.json", cal: "mood_calendar.json", st: "setups.json", pr: "presence.json", sb: "snipe_ledger_summary.json", lp: "lab_provenance.json", pos: "positions_copilot.json" } as const;
    let live = true;
    Promise.all(Object.entries(files).map(async ([k, f]) => [k, await loadJson(f)] as const)).then((rows) => {
      const got: Record<string, unknown> = Object.fromEntries(rows);
      const miss = rows.filter(([, v]) => !v).map(([k]) => files[k as keyof typeof files]);
      if (live) { setMissing(miss); if (got.ms && got.ds && got.cal && got.st) setD(got as unknown as Data); }
    });
    return () => { live = false; };
  }, []);

  return (
    <div className="satmaps-app desk-root" data-desk="1" data-act="1">
      <div className="sm-root"><Masthead current="desk" onNav={onNav} /></div>
      <HonestyLine screen="desk" what="where the market is, what works in it, who qualifies" doText="size it and hold it" files={["decision_strip.json", "market_state.json", "mood_calendar.json", "setups.json"]} primary="decision_strip.json" />
      {!d && <div className="desk-wait" role="status">{missing.length ? `Data missing: ${missing.join(", ")}` : "Loading the desk…"}</div>}
      {d && <DeskBody d={d} small={small} onNav={onNav} />}
    </div>
  );
}

function DeskBody({ d, small, onNav }: { d: Data; small: boolean; onNav: (t: string) => void }) {
  const eff = d.ds.state.effective_state;
  const effMood: Mood | null = MOOD_OF_STATE[eff] ?? null;
  const tonight = String(d.cal.tonight_session ?? d.ms.session ?? "");
  const tm = d.ds.tonight_mood?.mood as Mood | undefined;
  const ribbon = useMemo(() => buildRibbon(d.cal.sessions, tonight, small ? 40 : 120, {
    mood: tm ?? MOOD_OF_STATE[d.ms.router.state.value] ?? null, router: d.ms.router.state.value, phase: d.ms.phase.value,
  }), [d, tonight, small, tm]);
  return (
    <main className="desk" data-desk-body="1">
      <div className="desk-grid">
        <Block n={1} title="Where is the market?" side={`large caps ${(d.ms.router.state.value).toLowerCase()} · ${d.ms.days_since_flush.value} sessions since the washout`} open={["market", "MARKET"]} onNav={onNav} wide>
          <p className="desk-answer" data-el="D1-HEAD">{tierHeadline(eff, "small")}</p>
          <p className="desk-answer2">{tierHeadline(d.ms.router.state.value, "large")}</p>
          <StateRibbon cells={ribbon} label="Last sessions by mood, router basis, today at the right edge" />
          <p className="desk-note">history: large-cap mood by session; small and mid history not recorded yet · today from the live state</p>
          <p className="desk-sub">{d.ms.backdrop_sentence ?? "Backdrop sentence not in payload."}</p>
          <p className="desk-sub">{holdLine(d.ms, effMood ?? "bumpy")}</p>
          <Absorb pc1={d.ms.absorption?.pc1_share_20d} />
        </Block>
        <Lanes d={d} effMood={effMood} onNav={onNav} />
        <Qualify d={d} onNav={onNav} />
        <Size d={d} onNav={onNav} />
        <Hold d={d} onNav={onNav} />
      </div>
      <footer className="desk-foot">analytics, not advice · every number on this screen is read from a payload field; the data behind it is in each drill-down</footer>
    </main>
  );
}

/* ---------- shared pieces ---------- */
function Block({ n, title, side, open, onNav, children, wide }: { n: number; title: string; side: string; open: [string, string]; onNav: (t: string) => void; children: ReactNode; wide?: boolean }) {
  return (
    <section className={`desk-block${wide ? " is-wide" : ""}`} data-desk-block={String(n)} data-el={`D${n}`}>
      <header className="desk-bt"><h2><span className="desk-num">{n}</span> {title}</h2><span className="desk-side">{side}</span><button type="button" className="desk-open" onClick={() => onNav(open[0])} data-open={open[0]}>open {open[1]} →</button></header>
      {children}
    </section>
  );
}

function holdLine(ms: MarketState, mood: Mood): string {
  const med = ms.transitions?.median_run_sessions;
  const p = ms.transitions?.p_holds ?? {};
  const odds = (x: number | null | undefined) => (x == null ? "not computed yet" : x <= 0 ? "none in history" : `about 1 in ${Math.max(1, Math.round(1 / x))}`);
  return `${mood} days usually last ${med != null ? `${med} sessions` : "not computed yet"} · chance it still holds in 5: ${odds(p["5"])} · in 10: ${odds(p["10"])} · in 20: ${odds(p["20"])} · stocks moving together: ${ms.absorption?.tercile_label ?? "not read"}`;
}

function Absorb({ pc1 }: { pc1?: number }) {
  if (typeof pc1 !== "number") return <p className="desk-note">Stocks moving together: not in payload.</p>;
  const pct = pc1 * 100;
  return (
    <div className="desk-absorb" data-el="D1-ABSORB">
      <div className="desk-gauge"><i style={{ width: `${Math.min(100, (pct / 50) * 100).toFixed(1)}%` }} /></div>
    </div>
  );
}

/* ---------- block 2: what works ---------- */
function Lanes({ d, effMood, onNav }: { d: Data; effMood: Mood | null; onNav: (t: string) => void }) {
  const mood: Mood = effMood ?? "bumpy";
  const rows: LaneRow[] = [];
  for (const l of d.ds.lanes) { const r = laneRow(l, mood); if (r) rows.push(r); }
  const snip = snipeRow(d.sb.byMood, mood);
  if (snip) rows.push(snip);
  const proof = rows.filter((r) => r.state === "proof");
  const green = proof.filter((r) => barTone(r) === "up").length, rust = proof.filter((r) => barTone(r) === "down").length;
  return (
    <Block n={2} title={`What works in ${mood} markets?`} side={`tonight judged by the small and mid state (decision_strip)`} open={["lab", "LAB"]} onNav={onNav}>
      {rows.length === 0 ? (
        <p className="desk-grey" data-el="D2-ONE-LINE">No ledger by mood yet · built when the nightly conditions trades by state.</p>
      ) : (
        <>
          <p className="desk-answer">{proof.length} of {rows.length} rows have n of 20 or more in {mood} markets; {green} green, {rust} rust.</p>
          <div className="desk-lanes" data-el="D2-ROWS">
            {rows.map((r) => <LaneBar key={r.id} r={r} />)}
          </div>
          <div className="desk-axis"><span>−1</span><span>0</span><span>+1</span></div>
        </>
      )}
      <p className="desk-grey">Coaches: pooled across all moods (setups.setupTypeEdge), not split by mood yet · not drawn. Lane figures are lift vs random, not R.</p>
    </Block>
  );
}
const eff = (d: Data) => d.ds.state.effective_state;

function LaneBar({ r }: { r: LaneRow }) {
  const tone = barTone(r);
  const name = /%/.test(r.label) ? `${r.label} · tonight` : r.label;
  if (r.state === "grey" || r.mean === null) {
    return (
      <div className="desk-lane is-grey" title={r.hover}>
        <span className="desk-ln">{name}</span>
        <span className="desk-track"><span className="desk-nb">Not enough proof yet</span></span>
        <span className="desk-n">{r.n != null ? `n ${r.n}` : "n —"}</span>
        <Squares n={r.tonight} />
      </div>
    );
  }
  const v = clip1(r.mean), left = v >= 0 ? 50 : 50 + 50 * v, width = Math.abs(v) * 50;
  const wh = r.lo !== null && r.hi !== null ? { l: 50 + 50 * clip1(r.lo), w: 50 * (clip1(r.hi) - clip1(r.lo)) } : null;
  return (
    <div className={`desk-lane tone-${tone}`} title={`${r.hover} · value ${r.mean >= 0 ? "+" : ""}${r.mean}${r.unit === "R" ? "R" : ""}${v !== r.mean ? " (clipped at ±1)" : ""}`}>
      <span className="desk-ln">{name}</span>
      <span className="desk-track">
        <i className="desk-zero" />
        <i className={`desk-bar ${tone}`} style={{ left: `${left.toFixed(1)}%`, width: `${width.toFixed(1)}%` }} />
        {wh && <i className="desk-wh" style={{ left: `${wh.l.toFixed(1)}%`, width: `${Math.max(0, wh.w).toFixed(1)}%` }} />}
      </span>
      <span className="desk-n">n {r.n}</span>
      <Squares n={r.tonight} />
    </div>
  );
}
function Squares({ n }: { n: number }) {
  return <span className="desk-sq" aria-label={`${n} tonight`}>{Array.from({ length: Math.min(n, 12) }, (_, i) => <i key={i} />)}<em>{n ? `${n} tonight` : ""}</em></span>;
}

/* ---------- block 3: who qualifies ---------- */
function Qualify({ d, onNav }: { d: Data; onNav: (t: string) => void }) {
  const big = new Set((d.pr.rows ?? []).filter((r) => r.tier === "PRESENT" || r.tier === "IGNITED").map((r) => r.s));
  const all = useMemo(() => candidates(d.st.stocks ?? {}, big), [d, big]);
  const ready = d.st.totals?.ready ?? 0;
  const top = all.slice(0, 8);
  const themes = useMemo(() => {
    const set = new Set<string>();
    for (const s of d.st.readyAll ?? []) { const th = d.st.stocks?.[s]?.th; if (th) set.add(th); }
    return [...set].slice(0, 4);
  }, [d]);
  return (
    <Block n={3} title="Who qualifies tonight?" side={`${ready} ready · ${d.st.deskBoard?.length ?? 0} on the board`} open={["setups", "SETUPS"]} onNav={onNav}>
      <p className="desk-answer">{ready} names are ready tonight{top.length ? `; the top ${top.length} score ${Math.round(top[top.length - 1]!.score)} or more` : ""}.</p>
      <Swarm all={all} />
      <div className="desk-axis"><span>0</span><span>report card 0–100 (stocks[s].graded.score_0_100)</span><span>100</span></div>
      <ol className="desk-top" data-el="D3-TOP">
        {top.map((c) => <TopRow key={c.s} c={c} />)}
      </ol>
      {themes.length > 0 && <p className="desk-themes">{themes.map((t) => <span key={t}>{t.slice(0, 22)}</span>)}</p>}
      <p className="desk-grey">Filled dot = big buyer · ticks = base, mover, readiness, big buyers</p>
    </Block>
  );
}
function Swarm({ all }: { all: Cand[] }) {
  const bins = new Map<number, number>();
  return (
    <div className="desk-swarm" aria-hidden="true">
      {all.map((c) => {
        const b = Math.min(49, Math.floor(c.score / 2));
        const k = bins.get(b) ?? 0; bins.set(b, k + 1);
        return <i key={c.s} className={c.bigBuyer ? "is-big" : ""} style={{ left: `${(b * 2 + 1).toFixed(1)}%`, bottom: `${k * 6}px` }} />;
      })}
    </div>
  );
}
function TopRow({ c }: { c: Cand }) {
  const g = c.g;
  const ticks: [string, number | null | undefined][] = [["base", g.base], ["mover", g.nature], ["readiness", g.readiness], ["big buyers", g.presence]];
  return (
    <li className="desk-cand" title={`${c.s} · ${c.score.toFixed(1)}`}>
      <span className="desk-cn">{c.s}</span>
      <span className="desk-cbar"><i style={{ width: `${Math.max(0, Math.min(100, c.score)).toFixed(0)}%` }} /></span>
      <span className="desk-ticks">{ticks.map(([k, v]) => <i key={k} title={`${k} ${v ?? "n/a"}`} style={{ height: `${Math.round((v ?? 0) * 12)}px` }} />)}</span>
      <span className="desk-th">{c.theme.slice(0, 18)}</span>
    </li>
  );
}

/* ---------- block 4: how much ---------- */
function Size({ d, onNav }: { d: Data; onNav: (t: string) => void }) {
  const maturity = d.lp.lanes?.find((l) => l.id === "MANAS:MANAS_MA_PULLBACK")?.maturity ?? null;
  const p: SizeParts = sizeParts(Number(d.st.snipes?.sizeMultiplier ?? 1), maturity, d.sb.brake ?? null);
  const top = d.st.deskBoard?.[0];
  const text = orderText(top, p.size);
  const [copied, setCopied] = useState(false);
  const steps: [string, string, number][] = [["base size", `${p.base}% per trade`, p.base], ["mood", `${Math.round(p.mood * 100)}% of normal`, p.mood], ["evidence (pilot)", `${Math.round(p.pilot * 100)}% of normal`, p.pilot], ["brake", `${Math.round(p.brake * 100)}% of normal`, p.brake]];
  let run = 0;
  const copy = async () => { try { await navigator.clipboard?.writeText(text); setCopied(true); } catch { setCopied(false); } };
  return (
    <Block n={4} title="How much?" side="one trade on the top candidate" open={["command", "COMMAND"]} onNav={onNav}>
      <p className="desk-size">{p.size.toFixed(2)}% of capital per trade tonight</p>
      <p className="desk-assume">base {p.base}% is an assumption (no payload field holds it) · pilot cut applies while Manas MA_PULLBACK maturity is {maturity ?? "not in payload"}</p>
      <div className="desk-dial">
        {steps.map(([label, shown, v], i) => {
          run = i === 0 ? v : run * v;
          return (
            <div className="desk-seg" key={label}>
              <span className="desk-sl">{label}</span>
              <span className="desk-sbar"><i style={{ width: `${Math.max(2, Math.min(100, run * 20)).toFixed(0)}%` }} /></span>
              <span className="desk-sv">{shown}</span>
            </div>
          );
        })}
      </div>
      <div className="desk-order">
        <span className="desk-grey">{top ? `Top candidate: ${top.s} (${top.setupType ?? "setup"}, pivot ${top.pivot ?? "n/a"}, stop ${top.stop ?? "n/a"})` : "No candidate on the desk board."}</span>
        <button type="button" className="desk-copy" onClick={copy} disabled={!top} data-act-button="1">{copied ? "Copied" : "Copy order"}</button>
      </div>
    </Block>
  );
}

/* ---------- block 5: what do I hold ---------- */
function Hold({ d, onNav }: { d: Data; onNav: (t: string) => void }) {
  const n = d.pos.positions?.length ?? 0;
  const onTonight = d.ds.lanes.filter((l) => (l.tonight_count ?? 0) > 0);
  return (
    <Block n={5} title="What do I hold?" side={d.pos.status ? `holdings: ${d.pos.status.toLowerCase().replace(/_/g, " ")}` : "no holdings payload"} open={["holdings", "HOLDINGS"]} onNav={onNav}>
      <p className="desk-answer">{n} open trades</p>
      {onTonight.length === 0 ? <p className="desk-grey">No lane is on tonight.</p> : onTonight.map((l) => <p className="desk-grey" key={l.id}>{exitLine(l)}</p>)}
    </Block>
  );
}

