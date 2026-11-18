/* LAB in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (not old blocks in new cards).
   Same documents and the same lib functions as the classic face (ladder, heroSentence, paperRace, moodRows, studyRows, ledgerRows,
   labRibbon, bandDetail, raceHover, brakeRule, curveHover, brakeLine, edgeCounts), fed the same props LabScreen builds once, so no
   number can differ between looks. Drawn by question: a tile row; every idea as one dot on the step it has reached; the paper
   record; every setup type by market mood in the house evidence form (bar, likely-range line, zero, cases); every study grouped by
   the question it answers; the live dip-buying ledger by day type with its size brake and rolling line. The classic drawers and
   LAB › Retired sit unchanged in the last card. LAB is the one screen where evidence words belong; they are printed in plain words. */
import { useMemo, useState, type ReactNode } from "react";
import { MOOD_OF_STATE, tierHeadline, type Mood } from "@/lib/deskData";
import { brakeLine } from "@/lib/regimeSay";
import { Card, Seg, Tile } from "@/views/desk/DeskClean";
import { useJson } from "@/views/desk/Router";
import type { EdgeBookFile } from "@/views/desk/EdgeBook";
import { edgeCounts, EDGE_PTR_HOVER } from "./EdgeTable";
import { bandDetail, brakeRule, curveHover, labRibbon, raceHover, type LabCal, type LabLedger, type LabStrip } from "./LabV2Face";
import { heroSentence, ladder, ledgerRows, moodRows, MOODS, paperRace, studyRows, type LaneLike, type LedgerLaneLike, type MoodCell, type MoodRow, type Rung, type Square, type StudyLike, type StudyRow } from "./labV2";
import { MoodStrip, PageHead } from "@/views/clean/MoodStrip";
import { toneOf, whereOf, useFindings, type FindingDoc, type FindingsFile, type Verdict, OlderStudy, VERDICT_WORD, dayW } from "@/views/clean/Finding";
import "@/views/desk/desk-clean.css";
import "@/views/command/command-clean.css";
import "./lab-clean.css";
import { SecHead } from "@/views/clean/dates";
import { GroupCard, LoaderRow, RegimeCard, Stamp, StampRaw, ToolsCard, TrapCard, WaveCard } from "./LabWave";
import { LongCards } from "./LabLong";

const day = (iso?: string | null) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const sg = (v: number, d = 2) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}`;
const fmtN = (n: number) => n.toLocaleString("en-IN");
const pos = (v: number, [a, b]: [number, number]) => ((Math.max(a, Math.min(b, v)) - a) / (b - a)) * 100;
/* range tone: teal = likely range clear above zero, amber = clear below zero, grey = it straddles zero (or no range) */
const rangeTone = (lo: number | null, hi: number | null) => (lo != null && lo > 0 ? "teal" : hi != null && hi < 0 ? "amber" : "grey");
const RUNG_WORD: Record<Rung, string> = { PROVEN: "works", PROMISING: "promising", UNTESTED: "being tested", CONTRADICTED: "failed" };
/* the study face words, printed plainly: the classic word is kept in data-word and in the hover */
const STUDY_WORD: Record<string, string> = { "Too few trades to judge": "Not enough trades yet", "Not yet proven": "Not proven yet" };
/* display words only: the one payload lane name with a banned compound ("dip-buy") is printed in plain words; hovers keep the payload name */
const plain = (n: string) => n.replace(/dip-buy/gi, "dip buying").replace(/\s*\/\s*presence\b/gi, "");
const LIFT_D: [number, number] = [-1, 3], R_D: [number, number] = [-1.1, 0.5], F_D: [number, number] = [-0.5, 0.7];

/* ---- the evidence form: a bar from zero to the average, a thin likely-range line, zero marked ---- */
function Ev({ mean, lo, hi, D, ring, fams, tone }: { mean: number | null; lo: number | null; hi: number | null; D: [number, number]; ring?: number | null; fams?: { label: string; mean: number; hover: string }[]; tone?: string }) {
  const z = pos(0, D), t = tone ?? rangeTone(lo, hi);
  return (
    <span className={`lc-ev is-${t}`} data-tone={t}>
      <i className="lc-ev-0" style={{ left: `${z}%` }} />
      {mean != null && <i className="lc-ev-b" style={{ left: `${Math.min(z, pos(mean, D))}%`, width: `${Math.abs(pos(mean, D) - z)}%` }} />}
      {lo != null && hi != null && <i className="lc-ev-r" style={{ left: `${pos(lo, D)}%`, width: `${pos(hi, D) - pos(lo, D)}%` }} />}
      {(fams ?? []).map((f) => <i key={f.label} className="lc-ev-f" data-fam={f.label} style={{ left: `${pos(f.mean, D)}%` }} title={f.hover} />)}
      {ring != null && <i className="lc-ev-ring" style={{ left: `${pos(ring, D)}%` }} />}
      {mean != null && <i className="lc-ev-d" style={{ left: `${pos(mean, D)}%` }} />}
    </span>);
}
function Axis({ D, ticks, unit, cls }: { D: [number, number]; ticks: number[]; unit: string; cls?: string }) {
  return <div className={`lc-axis ${cls ?? ""}`} aria-hidden="true"><span data-share="label">{unit}</span><span className="lc-axis-t">{ticks.map((t) => <em key={t} style={{ left: `${pos(t, D)}%` }}>{t === 0 ? "0" : sg(t, 1)}</em>)}</span><span /></div>;
}

/* ---- 1 · the ladder: every idea as one dot on the furthest step it has reached ---- */
type Step = "idea" | "studied" | "paper" | "promising" | "proven" | "failed";
const STEPS: { k: Step; word: string; sub: string }[] = [
  { k: "idea", word: "Idea", sub: "not tested yet" },
  { k: "studied", word: "Studied in history", sub: "on past data, not live" },
  { k: "paper", word: "Paper trades running", sub: "logged before the open, not scored yet" },
  { k: "promising", word: "Promising", sub: "a study found a lift" },
  { k: "proven", word: "Works", sub: "passed the live test" },
  { k: "failed", word: "Failed live", sub: "its live trade record said no" },
];
const stepOf = (s: Square): Step => (s.rung === "PROVEN" ? "proven" : s.rung === "PROMISING" ? "promising" : s.rung === "CONTRADICTED" ? "failed" : s.hasLedger && s.waiting > 0 ? "paper" : s.mark ? "studied" : "idea");

/* What a failed-live verdict rests on, in the payload: the live dip-buying ledger's per-idea cut (snipe_ledger_summary.json
   byLane.<lane id>.all, the same ledger as card 5) when it has trades; scored paper trades (lab_provenance lanes[].paper_n / mean_r)
   when those exist; otherwise the page says the verdict has no scored trades in this copy. Never "paper trades say" without paper_n > 0. */
type LaneCut = { n?: number | null; meanR?: number | null; ci95?: [number, number] | null; from?: string | null; to?: string | null };
type LedgerWithLanes = LabLedger & { byLane?: Record<string, { all?: LaneCut }> };
function failEvidence(l: LaneLike | undefined, L: LedgerWithLanes | null): { kind: "ledger" | "paper" | "none"; text: string; n: number | null; mean: number | null; from: string | null } {
  const c = l ? L?.byLane?.[l.id]?.all : undefined;
  const entries = l?.ledger_n_frozen != null ? ` Its ${fmtN(l.ledger_n_frozen)} new paper entries (${l.ledger_n_filled ?? 0} filled) are not scored yet.` : "";
  if (c?.n && c.meanR != null) return { kind: "ledger", n: c.n, mean: c.meanR, from: c.from ?? null,
    text: `Its live ledger of buying the dip in leaders averages ${sg(c.meanR)} per ₹1 risked over ${fmtN(c.n)} trades since ${day(c.from)}${c.ci95 ? `, likely range ${sg(c.ci95[0], 3)} to ${sg(c.ci95[1], 3)}` : ""} (the ledger in card 5).${entries}` };
  if (l?.paper_n && l.mean_r != null) return { kind: "paper", n: l.paper_n, mean: l.mean_r, from: null, text: `Live paper trades say it does not work: ${sg(l.mean_r)} per ₹1 risked over ${fmtN(l.paper_n)} scored trades.` };
  return { kind: "none", n: null, mean: null, from: null, text: `Marked failed by the nightly; this copy holds no scored trades for it${l?.ledger_n_frozen != null ? ` (${fmtN(l.ledger_n_frozen)} entries, ${l.ledger_n_filled ?? 0} filled)` : ""}.` };
}
function LadderCard({ lanes, L: LL }: { lanes: LaneLike[]; L: LabLedger | null }) {
  const L = useMemo(() => ladder(lanes), [lanes]);
  const all = useMemo(() => (["PROVEN", "PROMISING", "UNTESTED", "CONTRADICTED"] as Rung[]).flatMap((k) => L.rungs[k]), [L]);
  const by = (k: Step) => all.filter((s) => stepOf(s) === k);
  const failed = L.rungs.CONTRADICTED, saidNo = L.rungs.UNTESTED.filter((s) => s.mark === "history-no");
  const [pick, setPick] = useState<string | null>(null);
  const cur = all.find((s) => s.id === pick) ?? failed[0] ?? all[0] ?? null, lane = cur ? lanes.find((l) => l.id === cur.id) : undefined;
  const open = L.rungs.UNTESTED.length + L.rungs.PROMISING.length;
  if (!lanes.length) return <Card el="LC-LADDER" span="is-7" title="1 · Where does each idea stand?"><p className="dc-empty" data-missing="1">Lane list not loaded · nothing on this card is read yet.</p></Card>;
  return (
    <Card el="LC-LADDER" span="is-7" title={`1 · ${L.provenLive} of ${L.total} ideas are proven; ${open} are still being tested${L.contradictedLive ? ` and ${L.contradictedLive} failed live` : ""}`}
      sub="One dot per idea, on the furthest step it has reached · every market mood together (no paper trades by mood yet) · counts as of tonight · click a dot to read it">
      <div className="lc-ladder" data-el="LC-LADDER-STEPS" data-total={L.total}>
        {STEPS.map((st, i) => { const d = by(st.k); return (
          <div key={st.k} className={`lc-step is-${st.k}`} data-step={st.k} data-count={d.length} style={{ ["--lift" as string]: i < 5 ? i : 0 }}>
            <b className="lc-step-n">{d.length}</b>
            <span className="lc-step-w">{st.word}</span>
            <span className="lc-step-s">{st.sub}</span>
            <span className="lc-dots">{d.length === 0 ? <em className="lc-none">none yet</em> : d.map((s) => (
              <button key={s.id} type="button" className={`lc-dot is-${st.k}${s.mark ? ` m-${s.mark}` : ""}${cur?.id === s.id ? " is-sel" : ""}`} data-lane={s.id} data-rung={s.rung} data-mark={s.mark ?? ""} data-waiting={s.hasLedger ? s.waiting : ""}
                title={s.hover} aria-label={plain(s.name)} aria-pressed={cur?.id === s.id} onClick={() => setPick(s.id)} />))}</span>
          </div>); })}
        <span className="lc-brace" aria-hidden="true"><i />no live verdict yet · {open}</span>
      </div>
      <p className="dc-legend lc-key"><span data-share="label"><i className="lc-k is-grey" />being tested</span><span><i className="lc-k is-ring" />a history study said no</span><span><i className="lc-k is-teal" />works</span><span><i className="lc-k is-amber" />failed live</span></p>
      {cur && <div className="lc-pick" data-el="LC-PICK" data-lane={cur.id}>
        <b data-share="label">{plain(cur.name)}</b>
        <span className={`lc-word is-${cur.rung === "CONTRADICTED" ? "amber" : cur.rung === "PROVEN" ? "teal" : "grey"}`} data-rung={cur.rung}>{STEPS.find((s) => s.k === stepOf(cur))!.word.toLowerCase()}{cur.rung === "UNTESTED" || cur.rung === "PROMISING" ? ` · ${RUNG_WORD[cur.rung]}` : ""}</span>
        <span>{cur.hasLedger ? `${fmtN(cur.waiting)} paper entries logged before the open: ${lane?.ledger_n_filled ?? 0} filled, ${lane?.ledger_n_open ?? 0} still open` : "no paper trades logged yet"}{cur.mark === "history-no" ? " · a history study said no; live paper has not decided" : cur.mark === "history-studied" ? " · studied in history, not live" : ""}</span>
      </div>}
      {(failed.length > 0 || saidNo.length > 0) && <div className="lc-fail" data-el="LC-FAILED">
        {failed.map((s) => { const l = lanes.find((x) => x.id === s.id), ev = failEvidence(l, LL as LedgerWithLanes | null); return <p key={s.id} data-lane={s.id} data-basis={ev.kind} data-n={ev.n ?? ""} data-mean={ev.mean ?? ""} data-from={ev.from ?? ""}><b data-share="label">Failed live: {plain(s.name)}.</b> {ev.text}</p>; })}
        {saidNo.length > 0 && <p data-el="LC-SAIDNO" data-lanes={saidNo.map((s) => s.id).join(",")}><b>A history study said no:</b> {saidNo.map((s) => plain(s.name)).join(", ")}. Only a live trade record can fail an idea, so these stay on “being tested”.</p>}
      </div>}
    </Card>);
}

/* ---- 2 · the paper record ---- */
function PaperCard({ ledgers, lanes }: { ledgers: Record<string, LedgerLaneLike> | null; lanes: LaneLike[] }) {
  const R = paperRace(ledgers), sq = ladder(lanes);
  const rows = (["PROVEN", "PROMISING", "UNTESTED", "CONTRADICTED"] as Rung[]).flatMap((k) => sq.rungs[k]).filter((s) => s.hasLedger && s.waiting > 0).sort((a, b) => b.waiting - a.waiting);
  const top = rows.slice(0, 8), mx = Math.max(1, ...top.map((s) => s.waiting)), seg = (k: number) => (R.frozen ? (k / R.frozen) * 100 : 0);
  if (!ledgers) return <Card el="LC-PAPER" span="is-5" title="2 · How far along are the paper trades?"><p className="dc-empty" data-missing="1">Paper ledgers not read tonight.</p></Card>;
  return (
    <Card el="LC-PAPER" span="is-5" title={`2 · ${fmtN(R.scored)} of ${fmtN(R.frozen)} paper trades scored since ${day(R.since)}; the best idea has ${R.bestScored} of the 20 it needs`}
      sub="Paper trade = logged before the open, scored once it closes · an idea needs 20 scored trades before the live test can speak · counts as of tonight">
      <div className="lc-race" data-el="LC-RACE" data-frozen={R.frozen} data-open={R.open} data-scored={R.scored} data-unscorable={R.unscorable} data-best={R.bestScored} data-since={R.since ?? ""} title={raceHover(R)}>
        <span className="lc-stack"><i className="is-scored" style={{ width: `${seg(R.scored)}%` }} /><i className="is-open" style={{ width: `${seg(R.open)}%` }} /><i className="is-void" style={{ width: `${seg(R.unscorable)}%` }} /></span>
        <span className="lc-stack-l"><b className="is-teal">{fmtN(R.scored)} scored</b><b>{fmtN(R.open)} waiting</b><b className="is-muted" data-share="label">{fmtN(R.unscorable)} could not be scored</b></span>
        <h3 className="lc-h3">Best idea so far, scored trades of the 20 needed</h3>
        <span className="lc-need"><i style={{ width: `${Math.min(100, (R.bestScored / 20) * 100)}%` }} />{Array.from({ length: 19 }, (_, i) => <em key={i} style={{ left: `${((i + 1) / 20) * 100}%` }} />)}</span>
        <span className="lc-need-l"><b>{R.bestScored} of 20</b> scored · {R.lanesWithEntries} of {R.lanes} ideas have entries since {day(R.since)}</span>
      </div>
      <h3 className="lc-h3">Where the waiting entries sit</h3>
      <div className="lc-pl" data-el="LC-PAPER-LANES">
        {top.map((s) => <div key={s.id} className="lc-plr" data-lane={s.id} data-waiting={s.waiting} title={s.hover}><span data-share="label">{plain(s.name)}</span><span className="lc-plt"><i style={{ width: `${(s.waiting / mx) * 100}%` }} /></span><b>{fmtN(s.waiting)}</b></div>)}
        {rows.length > top.length && <p className="dc-sub">and {rows.length - top.length} more ideas with entries · every idea is in the “Every lane” drawer below</p>}
      </div>
      <p className="dc-legend"><span><i className="is-teal" />scored</span><span><i className="is-grey" />waiting to be scored</span><span data-share="label"><i className="lc-k is-soft" />could not be scored</span></p>
    </Card>);
}

/* ---- 3 · by market mood: each setup type, three moods side by side on one scale ---- */
function Cell({ c, r, now, dim }: { c: MoodCell; r: MoodRow; now: boolean; dim: boolean }) {
  const thin = c.tone === "thin", D = r.unit === "R" ? R_D : LIFT_D, unit = r.unit === "R" ? "trades" : "cases";
  return (
    <span className={`lc-cell${now ? " is-now" : ""}${dim ? " is-dim" : ""}${thin ? " is-thin" : ""}`} data-mood={c.mood} data-n={c.n ?? ""} data-thin={thin ? "1" : ""} data-word={c.word ?? ""} data-mean={c.mean ?? ""} data-lo={c.lo ?? ""} data-hi={c.hi ?? ""} title={c.hover}>
      {thin ? <><em className="lc-cw" data-share="label">not enough {unit} yet</em><span className="lc-cv">{c.n ?? 0} {unit}, needs 20</span></>
        : <><em data-share="label" className={`lc-cw is-${c.word === "PROMISING" || c.word === "PROVEN" ? "teal" : c.word === "CONTRADICTED" ? "amber" : "grey"}`}>{c.word ? RUNG_WORD[c.word] : "last 40 trades"}</em>
          <Ev mean={c.mean} lo={c.lo} hi={c.hi} D={D} />
          <span className="lc-cv"><b>{c.mean != null ? sg(c.mean) : "–"}</b> · {c.n} {unit}</span></>}
    </span>);
}
function MoodAxis({ D, ticks, unit }: { D: [number, number]; ticks: number[]; unit: string }) {
  return <div className="lc-mrow lc-maxrow" aria-hidden="true"><span data-share="label">{unit}</span>{MOODS.map((m) => <span key={m} className="lc-axis-t">{ticks.map((t) => <em key={t} style={{ left: `${pos(t, D)}%` }}>{t === 0 ? "0" : sg(t, 1)}</em>)}</span>)}</div>;
}
function MoodCard({ ds, L }: { ds: LabStrip | null; L: LabLedger | null }) {
  const [scope, setScope] = useState<"state" | "all">("state");
  const eff = ds?.state?.effective_state ?? ds?.state?.small_mid_state ?? null, today: Mood | null = eff ? MOOD_OF_STATE[eff] ?? null : null;
  const rows = moodRows(ds?.lanes, L?.byMood ?? null, today);
  const drawn = rows.filter((r) => r.cells.some((c) => c.tone !== "thin")), empty = rows.filter((r) => r.cells.every((c) => c.tone === "thin"));
  const lift = drawn.filter((r) => r.unit !== "R"), led = drawn.filter((r) => r.unit === "R");
  const asof = rows.map((r) => r.asof).filter(Boolean).sort()[0] ?? null;
  const tc = (r: MoodRow) => r.cells.find((c) => c.mood === today);
  const m = lift.filter((r) => tc(r) && tc(r)!.tone !== "thin").length, k = lift.filter((r) => tc(r)?.word === "PROMISING" || tc(r)?.word === "PROVEN").length;
  if (!rows.length) return <Card el="LC-MOOD" span="is-12" title="3 · Does it work in this mood?"><p className="dc-empty" data-missing="1">No study by mood yet · built when the nightly conditions setups by state.</p></Card>;
  const head = <div className="lc-mrow lc-mrow-h" aria-hidden="true"><span />{MOODS.map((mm) => <span key={mm} className={mm === today ? "is-now" : ""}>{mm}{mm === today ? " · now" : ""}</span>)}</div>;
  const row = (r: MoodRow) => <div key={r.id} className={`lc-mrow${r.unit === "R" ? " is-ledger" : ""}`} data-row={r.id} data-unit={r.unit} title={r.hover}><span className="lc-mname">{r.name}</span>{r.cells.map((c) => <Cell key={c.mood} c={c} r={r} now={c.mood === today} dim={scope === "state" && c.mood !== today} />)}</div>;
  return (
    <Card el="LC-MOOD" span="is-12" title={`3 · In ${today ?? "this"} markets, ${k} of ${m} setup types with enough cases look promising${empty.length ? `; ${empty.length} have no cases in any mood yet` : ""}`}
      sub={<span data-el="LC-MOOD-SUB">{scope === "state" ? <>Showing {today ?? "today's"} markets, the mood now (small and mid caps)</> : "All three moods"} · studies to {day(asof)} · sorted by cases in {today ?? "this"} markets · one scale per block</span>}
      side={<Seg label="Scope" value={scope} set={setScope} options={[["state", "This mood"], ["all", "All three"]]} />}>
      <div className="lc-mood" data-el="LC-MOOD-ROWS" data-scope={scope} data-today={today ?? ""}>
        <h3 className="lc-h3">Studies: extra move over a random stock in the 20 sessions after the signal, in normal days</h3>
        {head}
        {lift.map(row)}
        {lift.length > 0 && <MoodAxis D={LIFT_D} ticks={[-1, 0, 1, 2, 3]} unit="normal days" />}
        {empty.length > 0 && <p className="lc-empty" data-el="LC-MOOD-EMPTY" data-rows={empty.map((r) => r.id).join(",")} title={empty.map((r) => r.cells.map((c) => c.hover).join(" | ")).join("\n")}>No cases in any mood yet: {empty.map((r) => r.name).join(" · ")}</p>}
        {led.length > 0 && <><h3 className="lc-h3">Live ledger: average result per ₹1 risked after costs, the last 40 trades in each mood</h3>{head}{led.map(row)}<MoodAxis D={R_D} ticks={[-1, -0.5, 0]} unit="per ₹1 risked" /></>}
      </div>
      <p className="dc-legend"><span><i className="is-teal" />likely range above zero</span><span><i className="is-amber" />likely range below zero</span><span><i className="is-grey" />range crosses zero: not decided</span><span>bar = average · thin line = likely range · upright line = zero · fewer than 20 cases: no bar</span></p>
    </Card>);
}

/* ---- 4 · studies, grouped by the question each one answers ---- */
const QGROUP: [string, string[]][] = [
  ["Does buying weak stocks pay?", ["WASHOUT_W5A"]],
  ["Can the tool rank or time its own trades?", ["PAYOFF_MODEL", "ROUTER_REPL"]],
  ["Do chart setups pay after costs?", ["PA_DIALS", "BATCH1_CATALOGUE", "BATCH2_STUDY", "BATCH3_STUDY"]],
  ["Does news pay?", ["CATALYST_W5"]],
];
function StudyRowV({ r }: { r: StudyRow }) {
  const w = STUDY_WORD[r.word] ?? r.word, t = rangeTone(r.lo, r.hi);
  return (
    <div className="lc-srow" data-study={r.id} data-word={r.word} data-mean={r.mean ?? ""} data-lo={r.lo ?? ""} data-hi={r.hi ?? ""} data-n={r.n ?? ""} data-fams={r.fams.length} title={r.hover}>
      <span className="lc-sname">{r.name}{r.fams.length > 0 && <em data-share="label">{r.fams.length} separate cells, hollow dots</em>}<StampRaw n={r.n ?? null} /></span>
      {r.countText ? <span className="lc-count" data-el="LC-COUNT">{r.countText}</span> : <Ev mean={r.mean} lo={r.lo} hi={r.hi} D={F_D} fams={r.fams} />}
      <span className="lc-send"><b className={`is-${t}`}>{r.mean != null ? sg(r.mean) : "–"}</b><em data-share="label">{w}</em><em data-share="label">{r.n != null ? `${fmtN(r.n)} cases` : r.countText ? "count only" : "no case count"}</em></span>
    </div>);
}
function StudiesCard({ studies }: { studies: StudyLike[] }) {
  const rows = studyRows(studies);
  if (!rows.length) return <Card el="LC-STUDIES" span="is-7" title="4 · What did the studies find?"><p className="dc-empty" data-missing="1">Study list not loaded.</p></Card>;
  const clear = rows.filter((r) => r.lo != null && r.lo > 0).length;
  const words = [...rows.reduce((m, r) => m.set(STUDY_WORD[r.word] ?? r.word, (m.get(STUDY_WORD[r.word] ?? r.word) ?? 0) + 1), new Map<string, number>())];
  const used = new Set(QGROUP.flatMap(([, ids]) => ids)), groups: [string, StudyRow[]][] = [...QGROUP.map(([q, ids]) => [q, rows.filter((r) => ids.includes(r.id))] as [string, StudyRow[]]), ["Other studies", rows.filter((r) => !used.has(r.id))] as [string, StudyRow[]]].filter(([, rs]) => rs.length);
  return (
    <Card el="LC-STUDIES" span="is-7" title={`4 · ${clear === 0 ? "None" : clear} of ${rows.length} studies ${clear === 1 ? "shows" : "show"} a result clear above zero after costs: ${words.map(([w, n]) => `${n} ${w.toLowerCase()}`).join(", ")}`}
      sub="Bar = average result per ₹1 risked after costs, over each study's test years · thin line = likely range · every market mood together (studies are pooled) · near zero = not proven, not rejected">
      <div className="lc-studies" data-el="LC-STUDY-ROWS" data-studies={rows.length}>
        {groups.map(([q, rs]) => <div key={q} className="lc-sgroup" data-q={q}><h3 className="lc-h3">{q}</h3>{rs.map((r) => <StudyRowV key={r.id} r={r} />)}</div>)}
        <Axis D={F_D} ticks={[-0.4, -0.2, 0, 0.2, 0.4, 0.6]} unit="per ₹1 risked" />
      </div>
      <p className="dc-legend"><span><i className="is-teal" />range above zero</span><span><i className="is-amber" />range below zero</span><span><i className="is-grey" />range crosses zero</span><span><i className="lc-k is-hollow" />one of the study's cells</span></p>
    </Card>);
}

/* ---- 5 · the live ledger: buying the dip in leaders, by day type ---- */
function LedgerCard({ L, failed }: { L: LabLedger | null; failed: boolean }) {
  if (!L) return <Card el="LC-LEDGER" span="is-5" title="5 · Is buying the dip in leaders making money?"><p className="dc-empty" data-missing="1">{failed ? "Ledger not built tonight." : "Loading the ledger…"}</p></Card>;
  const rows = ledgerRows(L.byState), s = rows.find((r) => r.key === "STRIKE"), brake = brakeLine(L.brake);
  const curve = L.curve.STRIKE ?? [], v = curve.map((p) => p[1]);
  const W = 400, H = 110, lo = Math.min(-0.05, ...v), hi = Math.max(0.05, ...v), X = (i: number) => (i / Math.max(1, v.length - 1)) * W, Y = (x: number) => 8 + (1 - (x - lo) / (hi - lo)) * (H - 16);
  return (
    <Card el="LC-LEDGER" span="is-5" title={s?.last != null ? `5 · Buying the dip in leaders is ${s.last < 0 ? "losing" : "paying"}: strike-window buys average ${sg(s.last)} per ₹1 risked over the last 40 trades` : "5 · Is buying the dip in leaders making money?"}
      sub={<>Live ledger since {day(L.firstSession)} · every market mood together · bar = last 40 trades, thin line = likely range, ring = all history · per ₹1 risked after costs</>}>
      <p className={`lc-brake${L.brake?.active ? " is-on" : ""}`} data-el="LC-BRAKE" data-active={L.brake?.active ? "1" : "0"} title={brakeRule(L)}>{brake ?? "No brake read yet."}</p>
      <div className="lc-led" data-el="LC-LEDGER-ROWS" data-rows={rows.length}>
        {rows.map((r) => <div key={r.key} className={`lc-lrow${r.key === "STRIKE" ? " is-hero" : ""}`} data-day={r.key} data-n={r.n} data-all={r.all} data-last={r.last ?? ""} data-lo={r.lo ?? ""} data-hi={r.hi ?? ""} title={r.hover}>
          <span className="lc-lname">{r.label}<em data-share="label">{fmtN(r.n)} trades in all</em></span>
          <Ev mean={r.last} lo={r.lo} hi={r.hi} D={R_D} ring={r.all} />
          <b data-share="label" className={`is-${rangeTone(r.lo, r.hi)}`}>{r.last != null ? `${sg(r.last)} lately` : "no recent trades"}</b>
        </div>)}
        <Axis D={R_D} ticks={[-1, -0.5, 0]} unit="per ₹1 risked" />
      </div>
      <p className="dc-legend"><span data-share="label"><i className="lc-k is-bar" />last 40 trades</span><span><i className="lc-k is-hollow" />all history</span></p>
      <h3 className="lc-h3">Strike-window average, rolling, against zero</h3>
      {v.length >= 2 ? <div className="lc-curve" data-el="LC-CURVE" data-n={v.length} data-from={curve[0]?.[0]} data-to={curve[curve.length - 1]?.[0]} data-now={v[v.length - 1]} title={curveHover(curve)}>
        <svg viewBox={`0 0 ${W} ${H}`} width="100%" height={H} preserveAspectRatio="none" role="img" aria-label="Strike-window rolling average against zero">
          <rect x={0} y={Y(0)} width={W} height={Math.max(0, H - 8 - Y(0))} className="lc-curve-neg" />
          <line x1={0} x2={W} y1={Y(0)} y2={Y(0)} className="lc-curve-0" vectorEffect="non-scaling-stroke" />
          <polyline points={v.map((x, i) => `${X(i).toFixed(1)},${Y(x).toFixed(1)}`).join(" ")} className="lc-curve-l" vectorEffect="non-scaling-stroke" />
        </svg>
        <span className="lc-curve-k"><em>{day(curve[0]?.[0])}</em><b className={v[v.length - 1]! < 0 ? "is-amber" : "is-teal"}>now {sg(v[v.length - 1]!)}</b><em>{day(curve[curve.length - 1]?.[0])}</em></span>
        <p className="dc-sub">Shaded = below zero. Under zero for long enough, the brake cuts new size.</p>
      </div> : <p className="dc-empty">No strike history yet.</p>}
      <p className="dc-sub lc-foot" data-el="LC-LEDGER-FOOT" data-counted={L.counted} data-records={L.records} data-voided={L.voided} title={L.definition}>{fmtN(L.counted)} counted of {fmtN(L.records)} records since {day(L.firstSession)} · {L.voided} voided · repeats inside 4 sessions are not counted</p>
    </Card>);
}

/* ---- 0 · the two audited studies (13 and 14 Nov 2026): every value from findings.json (web/tools/build_findings.py) ---- */
const TIER_WORD: Record<string, Verdict> = { "MAKES MONEY": "shown to make money", "BEATS RANDOM ONLY": "beats a random stock; not shown to make money", NOTHING: "no advantage shown", EDGE: "shown to make money", LEAD: "beats a random stock; not shown to make money", NONE: "no advantage shown" };
const STATES = ["rising", "choppy", "falling"] as const;
const RULE_IDS = ["rule_ignition", "rule_ignition_gated", "rule_first_push", "rule_group_push", "rule_quiet_buying", "rule_tight_above_cost", "stalk_list", "stalk_fires"];
const TYPES: [string, string][] = [["YOUNG", "Recent listings"], ["BOUNCE", "Beaten-down stocks"], ["IN_MOTION", "Stocks already moving"], ["NEAR_HIGH", "Strong, near their high"], ["PULLBACK", "Strong, pulling back"], ["QUIET", "Quiet stocks (the rest)"]];
const nv = (f: FindingDoc | undefined, k: string): number | null => { const v = f?.numbers?.[k]; return typeof v === "number" ? v : null; };
const pc = (v: number | null, d = 1) => (v == null ? "–" : `${v.toFixed(d)}%`);
function Vword({ v }: { v: Verdict }) { const t = toneOf(v); return <em className={`lc-vw is-${t}`} data-share="label" data-tone={t}>{v === "not_measured" ? "a description" : v}</em>; }
function Not({ f, more }: { f: FindingDoc | undefined; more?: string }) {
  const c = [f?.caveat, more].filter(Boolean).join(" ");
  return c ? <p className="lc-fnot" data-el="LC-F-NOT" title={c}><b data-share="label">What this does not show:</b> {c}</p> : null;
}
/** the "does not show" line in its first sentence (full text in the hover): the 16 Nov correction cards keep their faces at 180 words or fewer */
function NotShort({ f, more }: { f: FindingDoc | undefined; more?: string }) {
  const c = [f?.caveat, more].filter(Boolean).join(" "), first = (c.split(/(?<=[.;])\s/)[0] ?? c).replace(/;$/, "");
  return c ? <p className="lc-fnot" data-el="LC-F-NOT" data-short={first !== c ? 1 : 0} title={c}><b data-share="label">What this does not show:</b> {first}{first !== c ? <span data-share="label"> … (the rest in the hover)</span> : null}</p> : null;
}
function FSub({ f, q }: { f: FindingDoc | undefined; q: string }) { return <>{q} · <span data-share="label">replay, {f?.window ?? "window not read"}</span></>; }
/** one labelled evidence bar, its value carried in data-* for verify_findings.cjs */
function EvRow({ f, k, label, D, lo, hi, tone, ring, unit = "per ₹1 risked", cls, st }: { f: FindingDoc | undefined; k: string; label: ReactNode; D: [number, number]; lo?: string; hi?: string; tone?: string; ring?: string; unit?: string; cls?: string; st?: string }) {
  const v = nv(f, k), l = lo ? nv(f, lo) : null, h = hi ? nv(f, hi) : null, r = ring ? nv(f, ring) : null;
  return (
    <div className={`lc-frow ${cls ?? ""}`} data-finding={f?.id} data-key={k} data-v={v ?? ""} data-lo={l ?? ""} data-hi={h ?? ""} data-lo-key={lo ?? ""} data-hi-key={hi ?? ""} data-ring={r ?? ""} title={f?.headline}>
      <span className="lc-fname">{label}{st && <Stamp f={f} k={st} />}</span>
      <Ev mean={v} lo={l} hi={h} D={D} ring={r} tone={tone} />
      <b className="lc-fval">{v != null ? sg(v) : "–"}<em data-share="label">{unit}</em></b>
    </div>);
}
function PctRow({ f, k, label, max, tone, st }: { f: FindingDoc | undefined; k: string; label: string; max: number; tone: string; st?: string }) {
  const v = nv(f, k);
  return <div className="lc-frow" data-finding={f?.id} data-key={k} data-v={v ?? ""}><span className="lc-fname"><span data-share="label">{label}</span>{st && <Stamp f={f} k={st} />}</span><span className="lc-fpct"><i className={`is-${tone}`} style={{ width: `${v == null ? 0 : (v / max) * 100}%` }} /></span><b className="lc-fval">{pc(v)}</b></div>;
}

function FindingsSection({ F }: { F: FindingsFile }) {
  const G = (id: string) => F.findings[id];
  const zl = G("zero_line"), av = G("average_stock"), rp = G("random_picks"), tt = G("tightness"), mo = G("in_motion_20"), ld = G("leaders"), bh = G("buy_and_hold"),
    ex = G("explosions_per_day"), lt = G("list_tiers"), d2 = G("list_day_two"), pf = G("paper_forward"), now = F._meta.tonight_state?.value ?? null;
  const RD: [number, number] = [-0.6, 0.6];
  /* card f scale: every return on the card, with zero */
  const lk = ["lane_return_pct", "starts_median_pct", "without_top3_pct", "without_top5_pct", "without_top10_pct", "buy_and_hold_pct", "corrected_return_pct", "corrected_starts_median_pct", "corrected_without_top3_pct", "corrected_without_top5_pct", "corrected_without_top10_pct"];
  /* the 16 Nov tier correction (findings _meta.tier_corrections, design/data/tier_corrections.json): its date for the two cards it changes */
  const corr = (F._meta as { tier_corrections?: { applied: { date: string; from: string; to: string }[] } }).tier_corrections?.applied?.[0];
  const cday = corr ? dayW(corr.date).replace(/ \d{4}$/, "") : "16 Nov";
  const kTiers = ["k10.tier", "tier", "k40.tier"].map((k) => String(mo?.numbers?.[k] ?? "")), kSame = kTiers.every((t) => t && t === kTiers[0]);
  const TIERW: Record<string, string> = { EDGE: VERDICT_WORD["shown to make money"]!, LEAD: VERDICT_WORD["beats a random stock; not shown to make money"]!, NONE: VERDICT_WORD["no advantage shown"]! };
  const lv = lk.map((k) => nv(ld, k) ?? 0), LD: [number, number] = [Math.min(0, ...lv) - 5, Math.max(...lv) + 5];
  /* card g: log scale around 1x */
  const lifts = F._meta.sign_chart ?? [];
  const sd = nv(ex, "stock_days") ?? 1, lmax = Math.max(2, ...lifts.map((r) => nv(G(r.finding), r.lift) ?? 1)), lmin = Math.min(0.5, ...lifts.map((r) => nv(G(r.finding), r.lift) ?? 1));
  const LX = (v: number) => ((Math.log(v) - Math.log(lmin * 0.9)) / (Math.log(lmax * 1.05) - Math.log(lmin * 0.9))) * 100;
  const lists = Object.keys((lt?.names ?? {}) as Record<string, string>);
  const pmax = Math.max(1, ...lists.map((k) => nv(lt, `${k}.right_pct`) ?? 0));
  const lanes = Object.keys(pf?.lanes ?? {}), rules = Object.keys(pf?.numbers ?? {}).filter((k) => k.endsWith(".label")).map((k) => k.slice(0, -6));
  const lad = G("combo_ladder")?.ladder ?? [];
  const comboRows: { id: string; label: string; all: string; same: string; fall: string; net?: string; sub?: boolean; st?: string }[] = [
    { id: "combo_owner", label: "Your combination", all: "lift_all", same: "lift_same_vol", fall: "fall_lift_all", net: "net_per_trade" },
    { id: "combo_big_moves", label: "History of big moves alone", all: "lift_all", same: "lift_same_vol", fall: "fall_lift_all", net: "net_per_trade" },
    { id: "combo_stage", label: "Stage 1 or early stage 2 alone", all: "lift_all", same: "lift_same_vol", fall: "fall_lift_all", net: "net_per_trade" },
    { id: "combo_adr", label: "High normal daily range alone", all: "lift_all", same: "lift_same_vol", fall: "fall_lift_all", net: "net_per_trade" },
    { id: "combo_vcp", label: "Two shrinking ranges in a base", all: "lift_all", same: "lift_same_vol", fall: "fall_lift_all", net: "net_per_trade" },
    { id: "combo_vcp", label: "Plain three-day tightness", all: "tight_lift_all", same: "tight_lift_same_vol", fall: "tight_fall_lift_all", net: "tight_net_per_trade", st: "tight" },
    { id: "combo_insider", label: "Promoter and insider buying (short window)", all: "lift_all", same: "lift_same_vol", fall: "fall_lift_all", net: "net_per_trade" },
    ...lad.map((k) => ({ id: "combo_ladder", label: `${k} of the seven factors at once`, all: `${k}.lift_all`, same: `${k}.lift_same_vol`, fall: `${k}.fall_lift_all`, sub: true, st: String(k) })),
  ];
  const cv = comboRows.flatMap((r) => [r.all, r.same, r.fall].map((k) => nv(G(r.id), k) ?? 1)), cmin = Math.min(0.5, ...cv) * 0.9, cmax = Math.max(3, ...cv) * 1.05;
  const CX = (v: number) => ((Math.log(Math.max(v, cmin)) - Math.log(cmin)) / (Math.log(cmax) - Math.log(cmin))) * 100;
  const need = (k: string) => { const r = pf?.numbers?.[`${k}.read_at`]; return typeof r === "number" ? r : typeof r === "string" ? Number((/\d+/.exec(r) ?? ["0"])[0]) : 0; };
  return (<>
    <Card el="LC-F-HEAD" span="is-12" title={F._meta.lab_title} sub={<span data-el="LC-F-SUB">{F._meta.lab_sub ?? F._meta.sentence}</span>}>
      <p className="lw-stats" data-el="LC-F-STATS" data-q-line={F._meta.stat_rule?.q_line ?? ""} data-neff-min={F._meta.stat_rule?.n_eff_min ?? ""}><b>Reading the pills:</b> {F._meta.stat_rule?.explainer} Results are after a {F._meta.cost_pct}% round-trip cost, per ₹1 risked (₹1 = the distance from the entry to the first stop); replays of NSE's daily files.</p>
      <LoaderRow G={G} />
      <p className="dc-sub lc-fwins" data-el="LC-F-WINDOWS">Windows behind every line on the other screens: {[...new Set(Object.values(F.findings).map((f) => `${whereOf(f)}, ${f.window}`))].map((w) => <span key={w} data-window-item={w}>{w}</span>)}</p>
      <p className="lc-fkey" data-el="LC-F-KEY">{F._meta.verdicts.map((v) => <span key={v}><Vword v={v as Verdict} /></span>)}<span className="lc-fkey-n">Each card below answers one question; every line on the other screens that says what the replay found points here.</span></p>
    </Card>

    <LongCards G={G} />
    <WaveCard G={G} />
    <GroupCard G={G} />
    <ToolsCard G={G} />
    <TrapCard G={G} />
    <RegimeCard G={G} />

    <Card el="LC-F-ZERO" span="is-6" title={`A trade with no edge averages ${sg(nv(zl, "net_per_trade") ?? 0)} per ₹1 risked after cost; a random stock did worse, ${sg(nv(av, "net_per_trade") ?? 0)}`}
      sub={<FSub f={av} q="What a trade with no edge does, against a random stock and random picks · bar = average a trade" />}>
      <div className="lc-fbars" data-el="LC-F-ZERO-BARS">
        <EvRow f={zl} k="net_per_trade" label="No edge: made-up prices that drift neither way" D={RD} st="main" />
        <EvRow f={av} k="net_per_trade" label="A random liquid stock, every evening" D={RD} st="main" />
        <EvRow f={rp} k="net_per_trade" label="The account rules on random names" D={RD} st="main" />
        <Axis D={RD} ticks={[-0.6, -0.3, 0, 0.3, 0.6]} unit="per ₹1 risked" />
      </div>
      <Not f={av} more={zl?.headline} />
    </Card>

    <Card el="LC-F-TIGHT" span="is-6" title={`Being tight did not help: the tightest stocks were stopped out within three sessions ${pc(nv(tt, "tight_stopped3_pct"))} of the time, the loosest ${pc(nv(tt, "loose_stopped3_pct"))}`}
      sub={<FSub f={tt} q={`Does being tight help? Tightest = ${tt?.defs?.tight ?? "the tightest group"}; loosest = ${tt?.defs?.loose ?? "the loosest group"}`} />}>
      <div className="lc-fbars lc-fpair" data-el="LC-F-TIGHT-BARS">
        <h3 className="lc-h3">Stopped out within three sessions</h3>
        <PctRow f={tt} k="tight_stopped3_pct" label="tightest" max={100} tone="amber" st="tight" /><PctRow f={tt} k="loose_stopped3_pct" label="loosest" max={100} tone="grey" st="loose" />
        <h3 className="lc-h3">Reached three times the risk before the stop</h3>
        <PctRow f={tt} k="tight_reach_3x_pct" label="tightest" max={100} tone="amber" st="tight" /><PctRow f={tt} k="loose_reach_3x_pct" label="loosest" max={100} tone="grey" st="loose" />
        <h3 className="lc-h3">Average a trade after cost</h3>
        <EvRow f={tt} k="tight_net_per_trade" label={<span data-share="label">tightest</span>} D={RD} tone="amber" st="tight" />
        <EvRow f={tt} k="loose_net_per_trade" label={<span data-share="label">loosest</span>} D={RD} tone="grey" st="loose" />
        <Axis D={RD} ticks={[-0.6, -0.3, 0, 0.3, 0.6]} unit="per ₹1 risked" />
      </div>
      <Not f={tt} />
    </Card>

    <Card el="LC-F-TYPES" span="is-12" title={`By kind of stock and market: ${TYPES.flatMap(([t]) => STATES.map((s) => G(`type_${t}_${s}`))).filter((f) => f?.verdict === "shown to make money").length} of ${TYPES.length * STATES.length} cells made money on their own`}
      sub={<FSub f={G("type_QUIET_rising")} q="Which kinds of stock, in which market · bar = own result a day with its likely range, ring = against a random stock · market = the study's own measure, tonight's column outlined" />}>
      <div className="lc-ftypes" data-el="LC-F-TYPES-GRID" data-now={now ?? ""}>
        <div className="lc-ftr lc-ftr-h" aria-hidden="true"><span />{STATES.map((s) => <span key={s} className={s === now ? "is-now" : ""} data-asof={s === now ? F._meta.tonight_state.session : undefined}>{s} market{s === now ? ` · ${day(F._meta.tonight_state.session)} close` : ""}</span>)}</div>
        {TYPES.map(([t, w]) => <div key={t} className="lc-ftr" data-type={t}><span className="lc-mname">{w}</span>
          {STATES.map((s) => { const f = G(`type_${t}_${s}`), tone = toneOf(f?.verdict); return (
            <span key={s} className={`lc-ftc${s === now ? " is-now" : ""}`} data-finding={f?.id} data-key="own_per_day" data-v={nv(f, "own_per_day") ?? ""} data-lo={nv(f, "own_per_day_lo") ?? ""} data-hi={nv(f, "own_per_day_hi") ?? ""} data-ring={nv(f, "excess_per_day") ?? ""} data-verdict={f?.verdict} data-tone={tone} title={f ? `${f.headline} ${f.caveat ?? ""}` : "not in findings.json"}>
              <Ev mean={nv(f, "own_per_day")} lo={nv(f, "own_per_day_lo")} hi={nv(f, "own_per_day_hi")} ring={nv(f, "excess_per_day")} D={[-0.7, 0.6]} tone={tone} />
              <span className="lc-cv" data-share="label"><b>{nv(f, "own_per_day") != null ? sg(nv(f, "own_per_day")!) : "–"}</b> a day · ring {nv(f, "excess_per_day") != null ? sg(nv(f, "excess_per_day")!) : "–"}</span>
              <Stamp f={f} k="main" />
            </span>); })}
        </div>)}
        <div className="lc-ftr lc-maxrow" aria-hidden="true"><span data-share="label">per ₹1 risked a day</span>{STATES.map((s) => <span key={s} className="lc-axis-t">{[-0.6, 0, 0.6].map((x) => <em key={x} style={{ left: `${pos(x, [-0.7, 0.6])}%` }}>{x === 0 ? "0" : sg(x, 1)}</em>)}</span>)}</div>
      </div>
      <p className="dc-legend"><span><i className="is-teal" />shown to make money</span><span><i className="is-grey" />beats a random stock only</span><span><i className="is-amber" />no advantage shown</span><span data-share="label"><i className="lc-k is-hollow" />against a random stock</span></p>
      <Not f={G("type_YOUNG_falling")} />
    </Card>

    <Card el="LC-F-RULES" span="is-7" title={`The tool's own rules and lists: ${RULE_IDS.filter((k) => G(k)?.verdict === "shown to make money").length} of ${RULE_IDS.length} made money on its own; ${RULE_IDS.filter((k) => G(k)?.verdict === "beats a random stock; not shown to make money").length} of ${RULE_IDS.length} beat a random stock`}
      sub={<FSub f={G("stalk_list")} q="The existing rules and lists · left = own result a day, right = against a random stock, each with its likely range" />}>
      <div className="lc-frules" data-el="LC-F-RULES-ROWS">
        <div className="lc-frr lc-frr-h" aria-hidden="true"><span /><span data-share="label">own result a day</span><span data-share="label">against a random stock</span><span /></div>
        {RULE_IDS.map((k) => { const f = G(k); return (
          <div key={k} className="lc-frr" data-finding={k} data-own={nv(f, "own_per_day") ?? ""} data-excess={nv(f, "excess_per_day") ?? ""} data-verdict={f?.verdict} title={f ? `${f.headline} ${f.caveat ?? ""}` : ""}>
            <span className="lc-fname" data-share="label">{f?.name ?? k}<Stamp f={f} k="main" /></span>
            <span><Ev mean={nv(f, "own_per_day")} lo={nv(f, "own_per_day_lo")} hi={nv(f, "own_per_day_hi")} D={[-0.9, 0.5]} /><em className="lc-fsv">{nv(f, "own_per_day") != null ? sg(nv(f, "own_per_day")!) : "–"}</em></span>
            <span><Ev mean={nv(f, "excess_per_day")} lo={nv(f, "excess_per_day_lo")} hi={nv(f, "excess_per_day_hi")} D={[-0.9, 0.5]} /><em className="lc-fsv">{nv(f, "excess_per_day") != null ? sg(nv(f, "excess_per_day")!) : "–"}</em></span>
            {f && <Vword v={f.verdict} />}
          </div>); })}
      </div>
      <Not f={G("stalk_list")} />
    </Card>

    <Card el="LC-F-ONE" span="is-5" title={`${nv(mo, "rows_passing_after")} of ${nv(mo, "rows_total")?.toLocaleString("en-IN")} setups pass the pre-set rule after the ${cday} correction (${nv(mo, "rows_passing_before")} before): the one that passed now beats a random stock only`}
      sub={<FSub f={mo} q="Up a fifth or more in five sessions, before and after newly liquid stocks are removed · bar = own result a day, line = likely range" />}>
      <div className="lc-fbars" data-el="LC-F-ONE-BARS">
        <EvRow f={mo} k="own_per_day" lo="own_per_day_lo" hi="own_per_day_hi" cls="lc-pair-a" tone="grey" label={<>Before: all {nv(mo, "trades")?.toLocaleString("en-IN")} trades</>} D={[-0.4, 0.6]} st="main" />
        <EvRow f={mo} k="corrected_own_per_day" lo="corrected_own_per_day_lo" hi="corrected_own_per_day_hi" cls="lc-pair-b" label={<>After: {nv(mo, "corrected_trades")?.toLocaleString("en-IN")} trades, newly liquid removed</>} D={[-0.4, 0.6]} st="corrected" />
        <p className="lc-ftier" data-el="LC-F-ONE-TIER" data-before={String(mo?.numbers?.tier_original ?? "")} data-after={String(mo?.numbers?.tier ?? "")}>
          <span data-share="label">Tier word</span> <s data-share="label">{TIERW[String(mo?.numbers?.tier_original)] ?? "–"}</s> before → <b data-share="label">{TIERW[String(mo?.numbers?.tier)] ?? "–"}</b> after
        </p>
        <Axis D={[-0.4, 0.6]} ticks={[-0.4, 0, 0.4]} unit="per ₹1 risked a day" />
        {/* the definition check (first 10 / 20 / 40 liquid evenings), the before-correction robustness rows and the full sentence sit behind "More" so
            the face stays at 180 words or fewer and the row beside LC-F-RULES stays balanced; the summary carries the definition answer */}
        <details className="lc-fmore" data-el="LC-F-ONE-MORE" data-tiers={kTiers.join(",")}>
        <summary className="lc-fsubh" data-share="label">{kSame ? `Same if newly liquid means the first 10, 20 or 40 evenings: ${TIERW[kTiers[0]!] ?? "–"}` : `Newly liquid as the first 10, 20 or 40 evenings: the tier changes`} · More</summary>
        <p className="lc-fsubh" data-share="label">Newly liquid counted as a stock's first 10, 20 or 40 evenings on the list:</p>
        {(["10", "20", "40"] as const).map((d) => d === "20"
          ? <EvRow key={d} f={mo} k="corrected_own_per_day" lo="corrected_own_per_day_lo" hi="corrected_own_per_day_hi" cls="lc-pair-r" label={<>First {d}: {nv(mo, "corrected_trades")?.toLocaleString("en-IN")} trades · <span data-share="label">{TIERW[String(mo?.numbers?.tier)]}</span></>} D={[-0.4, 0.6]} st="corrected" />
          : <EvRow key={d} f={mo} k={`k${d}.own_per_day_mean`} lo={`k${d}.own_per_day_lo`} hi={`k${d}.own_per_day_hi`} cls="lc-pair-r" label={<>First {d}: {nv(mo, `k${d}.trades`)?.toLocaleString("en-IN")} trades · <span data-share="label">{TIERW[String(mo?.numbers?.[`k${d}.tier`])]}</span></>} D={[-0.4, 0.6]} st={`k${d}`} />)}
        <p className="lc-fsubh" data-share="label">Before the correction:</p>
        <EvRow f={mo} k="without_top5_per_day" lo="without_top5_per_day_lo" hi="without_top5_per_day_hi" label={<>Without {(mo?.numbers?.top5_stocks as string[] | undefined)?.join(", ")}</>} D={[-0.4, 0.6]} st="robust" />
        <EvRow f={mo} k="normal_day_stop_per_day" lo="normal_day_stop_per_day_lo" hi="normal_day_stop_per_day_hi" label="Same signals, stop one normal day wide" D={[-0.4, 0.6]} st="robust" />
        <p className="lc-fline" data-el="LC-F-ONE-LINE">{mo?.headline}</p>
        </details>
      </div>
      <NotShort f={mo} />
    </Card>

    <Card el="LC-F-LEAD" span="is-6" title={`Leaders as one account, newly liquid stocks removed: ${sg(nv(ld, "corrected_return_pct") ?? 0, 1)}% from the first start (was ${sg(nv(ld, "lane_return_pct") ?? 0, 1)}%), ${sg(nv(ld, "corrected_without_top5_pct") ?? 0, 1)}% without the top five stocks, against ${sg(nv(ld, "buy_and_hold_pct") ?? 0, 1)}% for holding every stock`}
      sub={<FSub f={ld} q="The strongest stocks by three-month move, as one simulated account · dashed line = holding every stock" />}>
      <div className="lc-flead" data-el="LC-F-LEAD-BARS">
        {([["lane_return_pct", "corrected_return_pct", "First of ten start dates"], ["starts_median_pct", "corrected_starts_median_pct", "Median of ten start dates"], ["without_top3_pct", "corrected_without_top3_pct", "Without its top three stocks"], ["without_top5_pct", "corrected_without_top5_pct", "Without its top five stocks"], ["without_top10_pct", "corrected_without_top10_pct", "Without its top ten stocks"], ["buy_and_hold_pct", null, "Holding every stock"]] as [string, string | null, string][]).flatMap(([k0, k1, w]) => ([[k0, w, "a"], ...(k1 ? [[k1, "after", "b"]] : [])] as [string, string, string][])).map(([k, w, side]) => { const v = nv(ld, k) ?? 0, z = pos(0, LD), x = pos(v, LD), b = pos(nv(ld, "buy_and_hold_pct") ?? 0, LD); return (
          <div key={k} className={`lc-flr${k === "buy_and_hold_pct" ? " is-bench" : ""} is-side-${side}`} data-finding="leaders" data-key={k} data-v={v} data-side={k === "buy_and_hold_pct" ? "bench" : side === "a" ? "before" : "after"}>
            <span className="lc-fname" title={side === "b" ? `after the ${cday} correction` : undefined}>{w}</span>
            <span className="lc-flt"><i className="lc-flt-0" style={{ left: `${z}%` }} /><i className={`lc-flt-b ${k === "buy_and_hold_pct" ? "is-ink" : side === "a" ? "is-ghost" : v > (nv(ld, "buy_and_hold_pct") ?? 0) ? "is-grey" : "is-amber"}`} style={{ left: `${Math.min(z, x)}%`, width: `${Math.abs(x - z)}%` }} /><i className="lc-flt-m" style={{ left: `${b}%` }} /></span>
            <b className="lc-fval">{sg(v, 1)}%</b>
          </div>); })}
        <p className="dc-legend" data-el="LC-F-LEAD-KEY"><span data-share="label"><i className="lc-k is-hollow" />before the {cday} correction</span><span data-share="label"><i className="lc-k is-bar" />after it</span><span data-share="label"><i className="lc-k is-amberbar" />after, below holding every stock</span></p>
      </div>
      <p className="dc-sub lw-stats" data-el="LC-F-LEAD-STAMP">The leader row behind these accounts: <Stamp f={ld} k="main" /></p>
      <details className="lc-fmore" data-el="LC-F-LEAD-MORE"><summary className="lc-fsubh" data-share="label">Holding every stock, and random picks with the same rules · More</summary>
        <p className="dc-sub" data-el="LC-F-LEAD-BH" data-finding="buy_and_hold" data-v={nv(bh, "return_pct") ?? ""}>{bh?.headline} {G("random_picks")?.headline}</p>
      </details>
      <NotShort f={ld} />
    </Card>

    {/* forward paper sits beside the leaders: since the 16 Nov correction its lanes are the test of these accounts (and it balances the row) */}
    <Card el="LC-F-PAPER" span="is-6" title={`Forward paper is the only judge: ${lanes.length + rules.length} lanes are recording; ${[...lanes.map((k) => [k, "closed_picked"]), ...rules.map((k) => [k, "closed"])].filter(([k, c]) => (nv(pf, `${k}.${c}`) ?? 0) >= need(k!) && need(k!) > 0).length} of them have the closed trades to be read`}
      sub={<>Forward paper: the only judge · <span data-share="label">{pf?.window}</span> · bar = closed trades of the count each lane needs before it is read</>}>
      <div className="lc-fpaper" data-el="LC-F-PAPER-ROWS">
        {[...lanes.map((k) => [k, pf?.lanes?.[k] ?? k, "closed_picked"] as const), ...rules.map((k) => [k, String(pf?.numbers?.[`${k}.label`] ?? k), "closed"] as const)].map(([k, w, ck]) => { const c = nv(pf, `${k}.${ck}`) ?? 0, nd = need(k), m = nv(pf, `${k}.mean_r_net`); return (
          <div key={k} className="lc-fpr" data-finding="paper_forward" data-lane={k} data-closed={c} data-need={nd} data-waiting={nv(pf, `${k}.waiting`) ?? ""} data-open={nv(pf, `${k}.open`) ?? ""}>
            <span className="lc-fname" data-share="label">{w}</span>
            <span className="lc-need"><i style={{ width: `${nd ? Math.min(100, (c / nd) * 100) : 0}%` }} /></span>
            <b className="lc-fval">{c} of {nd}<em data-share="label">{m != null ? `${sg(m)} per ₹1 risked so far` : `${nv(pf, `${k}.waiting`) ?? 0} waiting, ${nv(pf, `${k}.open`) ?? 0} running`}</em></b>
          </div>); })}
      </div>
      <p className="dc-sub" data-el="LC-F-PAPER-LINE">{pf?.headline}</p>
      <Not f={pf} />
    </Card>

    <Card el="LC-F-EXPL" span="is-6" title={`About ${nv(ex, "a_day")?.toFixed(1)} liquid stocks a day explode; the evening before, the strongest signs raise the odds ${(nv(G("sign_just_exploded"), "today_lift") ?? 0).toFixed(1)} times and compression lowers them`}
      sub={<FSub f={ex} q="Explosive days and what showed the evening before · bar = how many times the normal rate, from 1x; bar thickness = share of stock-days it covers" />}>
      <div className="lc-fexp" data-el="LC-F-EXPL-BARS">
        {lifts.map((r) => { const f = G(r.finding), v = nv(f, r.lift) ?? 1, sh = r.share ? nv(f, r.share) ?? 0 : ((nv(f, r.days ?? "") ?? 0) / sd) * 100, a = LX(1), x = LX(v); return (
          <div key={r.label} className={`lc-fer${r.compression ? " is-comp" : ""}`} data-finding={r.finding} data-key={r.lift} data-v={v} data-share-pct={sh.toFixed(3)} title={`${f?.headline ?? ""}`}>
            <span className="lc-fname">{r.label}<Stamp f={f} k={r.lift} /></span>
            <span className="lc-fet"><i className="lc-fet-1" style={{ left: `${a}%` }} /><i className={`lc-fet-b ${v > 1 ? "is-grey" : "is-amber"}`} style={{ left: `${Math.min(a, x)}%`, width: `${Math.abs(x - a)}%`, height: `${Math.max(3, Math.min(16, 3 + Math.sqrt(sh) * 2.2))}px` }} /></span>
            <b className="lc-fval">{v.toFixed(2)}x<em data-share="label">{sh.toFixed(sh < 1 ? 2 : 1)}% of days</em></b>
          </div>); })}
        <div className="lc-fer lc-maxrow" aria-hidden="true"><span data-share="label">times the normal rate</span><span className="lc-axis-t">{[0.5, 1, 2, 5, 10].filter((t) => t >= lmin * 0.9 && t <= lmax * 1.05).map((t) => <em key={t} style={{ left: `${LX(t)}%` }}>{t}x</em>)}</span><span /></div>
      </div>
      <p className="dc-sub" data-el="LC-F-EXPL-LINE">{ex?.headline} {G("explosion_reachable")?.headline}</p>
      <Not f={G("sign_compression")} more="A lift in explosions is not a measured profit; no list built on these signs made money." />
    </Card>

    <Card el="LC-F-LISTS" span="is-6" title={`Lists fixed in advance: ${lists.filter((k) => lt?.numbers?.[`${k}.tier`] === "MAKES MONEY").length} of ${lists.length} made money; ${lists.filter((k) => lt?.numbers?.[`${k}.tier`] === "BEATS RANDOM ONLY").length} beat a random stock`} sub={<FSub f={lt} q="Lists written down before the results · right = share of names that exploded the next day, tick = any stock · own result a day after cost" />}>
      <div className="lc-flists" data-el="LC-F-LISTS-ROWS">
        {lists.map((k) => { const tier = lt?.numbers?.[`${k}.tier`] as string | undefined, v = (tier ? TIER_WORD[tier] : undefined) ?? "no advantage shown", r = nv(lt, `${k}.right_pct`) ?? 0, b = nv(lt, `${k}.any_stock_pct`) ?? 0; return (
          <div key={k} className="lc-flir" data-finding="list_tiers" data-list={k} data-right={r} data-any={b} data-own={nv(lt, `${k}.own_per_day`) ?? ""} data-verdict={v}>
            <span className="lc-fname">{(lt?.names as Record<string, string>)[k]}<Stamp f={lt} k={k} /></span>
            <span className="lc-fpct"><i className="is-grey" style={{ width: `${(r / pmax) * 100}%` }} /><em style={{ left: `${(b / pmax) * 100}%` }} /></span>
            <b className="lc-fval">{r.toFixed(2)}%</b>
            <Ev mean={nv(lt, `${k}.own_per_day`)} lo={nv(lt, `${k}.own_per_day_lo`)} hi={nv(lt, `${k}.own_per_day_hi`)} D={[-0.9, 0.6]} />
            <Vword v={v} />
          </div>); })}
      </div>
      <p className="dc-sub" data-el="LC-F-LT">{lt?.headline}</p>
      <p className="dc-sub" data-el="LC-F-D2" data-finding="list_day_two">{d2?.headline}</p>
      <Not f={d2} more={G("buy_stop_capture")?.headline} />
    </Card>


    <Card el="LC-F-COMBO" span="is-12" title={`Combining factors: ${nv(G("combo_pools"), "pools_making_money")} of ${nv(G("combo_pools"), "pools")} factor pools made money; your combination found big moves ${(nv(G("combo_owner"), "lift_all") ?? 0).toFixed(2)} times as often as any stock but ${(nv(G("combo_owner"), "lift_same_vol") ?? 0).toFixed(2)} times as often as stocks just as volatile`}
      sub={<FSub f={G("combo_owner")} q="Does combining factors help? Big move within 20 sessions: grey bar = against any stock, teal or ink bar = against stocks just as volatile, amber = sharp fall against any stock, all from 1x · right = traded with a buy-stop, per ₹1 risked" />}>
      <div className="lc-fcombo" data-el="LC-F-COMBO-ROWS">
        <div className="lc-fcr lc-fcr-h" aria-hidden="true"><span /><span data-share="label">times as often as the comparison</span><span data-share="label">traded, per ₹1 risked</span></div>
        {comboRows.map((r) => { const f = G(r.id), a = nv(f, r.all), m = nv(f, r.same), fl = nv(f, r.fall), t = r.net ? nv(f, r.net) : null; return (
          <div key={r.label} className={`lc-fcr${r.sub ? " is-sub" : ""}`} data-finding={r.id} data-all={a ?? ""} data-same={m ?? ""} data-fall={fl ?? ""} data-net={t ?? ""} data-verdict={f?.verdict} title={f?.headline}>
            <span className="lc-fname">{r.label}</span>
            <span className="lc-fcl">{([["is-all", a, "any stock"], ["is-same", m, "just as volatile"], ["is-fall", fl, "sharp fall"]] as [string, number | null, string][]).map(([c, v, w]) => v == null ? null : (
              <span key={c} className={`lc-fcb ${c}`}><span className="lc-fet"><i className="lc-fet-1" style={{ left: `${CX(1)}%` }} /><i className={`lc-fet-b ${c}`} style={{ left: `${Math.min(CX(1), CX(v))}%`, width: `${Math.abs(CX(v) - CX(1))}%`, height: "7px" }} /></span><em data-share="label">{v.toFixed(2)}x {w}</em></span>))}</span>
            <span className="lc-fct">{t != null ? <><Ev mean={t} lo={null} hi={null} D={[-0.5, 0.5]} tone={t > 0 ? "grey" : "amber"} /><em className="lc-fsv">{sg(t)}</em></> : <em className="lc-fsv" data-share="label">not traded on its own</em>}<Stamp f={f} k={r.st ?? "main"} /></span>
          </div>); })}
        <p className="dc-legend"><span><i className="lc-k is-bar" />against any stock</span><span><i className="lc-k is-ink" />against stocks just as volatile</span><span><i className="lc-k is-amberbar" />sharp fall, against any stock</span><span>upright line = 1x, the normal rate · log scale</span></p>
      </div>
      <h3 className="lc-h3">Follow-up tests, exploratory (formed after looking at this same window)</h3>
      <div className="lc-fbars" data-el="LC-F-FOLLOWUP-ROWS">
        <EvRow f={G("fu_contraction_10high")} k="high10_net_per_trade" label="Contraction bought at its 10-session high" D={[-0.6, 0.6]} unit="per ₹1 risked a trade" st="high10" />
        <EvRow f={G("fu_contraction_10high")} k="high10_block_stop_net_per_trade" label="Same, stop under the whole contraction" D={[-0.6, 0.6]} unit="per ₹1 risked a trade" st="block" />
        <EvRow f={G("fu_stop_floor")} k="narrow_floor_net_R" label="Tightest stocks, stop floor as published" D={[-0.6, 0.6]} unit="per ₹1 risked a trade" st="narrow" />
        <EvRow f={G("fu_stop_floor")} k="wide_floor_net_R" label="Tightest stocks, wider stop floor" D={[-0.6, 0.6]} unit="per ₹1 risked a trade" st="wide" />
        <EvRow f={G("fu_who_history")} k="who_history_net_per_trade" label="Insider or foreign buying plus a big-move history" D={[-0.6, 0.6]} unit="per ₹1 risked a trade" st="main" />
        <Axis D={[-0.6, 0.6]} ticks={[-0.6, -0.3, 0, 0.3, 0.6]} unit="per ₹1 risked" />
      </div>
      <p className="dc-sub" data-el="LC-F-FOLLOWUP-LINES">{["fu_contraction_10high", "fu_stop_floor", "fu_who_history"].map((k) => G(k)?.headline).filter(Boolean).join(" ")} <span data-share="label">Replay, {[...new Set(["fu_contraction_10high", "fu_stop_floor", "fu_who_history"].map((k) => G(k)?.window).filter(Boolean))].join("; ")}.</span></p>
      <p className="dc-sub" data-el="LC-F-COMBO-LINES">{G("combo_owner")?.headline} {G("combo_account")?.headline} {G("combo_pools")?.headline}</p>
      <Not f={G("combo_owner")} more={[G("combo_insider")?.caveat, G("combo_foreign")?.headline, G("combo_foreign")?.caveat].filter(Boolean).join(" ")} />
    </Card>

  </>);
}

export interface LabCleanProps {
  lanes: LaneLike[]; studies: StudyLike[]; L: LabLedger | null; ledgerFailed: boolean; ds: LabStrip | null; cal: LabCal | null; phase: string | null;
  ledgers: Record<string, LedgerLaneLike> | null; explain: string; drawers: ReactNode; retired: ReactNode; onNav: (t: string) => void;
}
export function LabClean(p: LabCleanProps) {
  const eb = useJson<EdgeBookFile>("edge_book.json"), ec = eb?.families ? edgeCounts(eb) : null, FND = useFindings();
  const router = p.ds?.state?.router ?? null, eff = p.ds?.state?.effective_state ?? p.ds?.state?.small_mid_state ?? null;
  const ribbon = useMemo(() => labRibbon(p.ds, p.cal, p.phase, 120), [p.ds, p.cal, p.phase]);
  const Lad = ladder(p.lanes), R = paperRace(p.ledgers), strike = p.L ? ledgerRows(p.L.byState).find((r) => r.key === "STRIKE") : undefined;
  const open = Lad.rungs.UNTESTED.length + Lad.rungs.PROMISING.length;
  const failKinds = Lad.rungs.CONTRADICTED.map((q) => failEvidence(p.lanes.find((x) => x.id === q.id), p.L as LedgerWithLanes | null).kind);
  return (
    <main className="dc lc" data-el="LC" data-screen="lab-clean">
      <header className="fz-top" data-el="LC-TOP"><h1>What has been proven</h1></header>
<section className="fz-sec" data-el="LC-SEC-FRESH"><SecHead kind="studies" />
{FND && <section className="lc-fsec" data-el="LC-FINDINGS" aria-label="The two audited studies"><div className="dc-grid lc-fgrid"><FindingsSection F={FND} /></div></section>}
</section>
<section className="fz-sec" data-el="LC-SEC-NIGHTLY"><SecHead kind="nightly" />
<PageHead side={<MoodStrip el="LC-RIBBON" wrapEl="LC-MOODSTRIP" cells={ribbon} smallToday={(((p.ds?.tonight_mood as { effective_mood?: string } | null | undefined)?.effective_mood) ?? null)} />}>
          <p className="cl-hero" data-el="LC-HERO">{heroSentence(p.lanes)}</p>
          <p className="dc-meta" data-el="LC-META">{day(p.ds?.session ?? p.cal?.tonight_session)} close · {p.ds ? <><span data-el="LC-MOOD-SMALL" title={bandDetail(p.ds, eff, p.phase)}>{tierHeadline(eff, "small")}</span> · <span data-el="LC-MOOD-LARGE">{tierHeadline(router, "large")}</span></> : "market read not loaded"}</p>
      </PageHead>

      <div className="dc-tiles" data-el="LC-TILES">
        <Tile el="LC-T-PROVEN" tone={Lad.provenLive ? "teal" : "ink"} label="Proven: works" value={p.lanes.length ? <>{Lad.provenLive}<small> of {Lad.total}</small></> : "–"} sub="ideas that passed the live paper test, as of tonight" />
        <Tile el="LC-T-FAILED" tone={Lad.contradictedLive ? "amber" : "ink"} label="Failed the live test" value={p.lanes.length ? Lad.contradictedLive : "–"} sub={!Lad.contradictedLive ? "no idea has failed its live record" : failKinds.every((k) => k === "ledger") ? "its live ledger of buying the dip loses after costs (card 1)" : failKinds.every((k) => k === "paper") ? "live paper trades said it does not work" : "see card 1 for what each verdict rests on"} />
        <Tile el="LC-T-TESTING" label="Still being tested" value={p.lanes.length ? <>{open}<small> of {Lad.total}</small></> : "–"} sub={`no live verdict yet tonight · ${Lad.rungs.PROMISING.length} promising in a study`} />
        <Tile el="LC-T-PAPER" label="Paper trades scored" value={p.ledgers ? <>{fmtN(R.scored)}<small> of {fmtN(R.frozen)}</small></> : "–"} sub={p.ledgers ? `by tonight, logged since ${day(R.since)} · best idea ${R.bestScored} of 20 needed` : "paper ledgers not read tonight"} />
        <span title={EDGE_PTR_HOVER} className="lc-tilewrap"><Tile el="LC-T-EDGE" tone="teal" label="Backtest cells with an edge" value={ec ? <>{ec.keep}<small> of {ec.cells}</small></> : "–"} sub={<>{ec ? "setup type by market, trades from 2020 to this year, after costs" : "edge table not built tonight"}<OlderStudy onLab /></>} /></span>
        <Tile el="LC-T-DIP" tone={strike?.last == null ? "ink" : strike.last < 0 ? "amber" : "teal"} label="Buying the dip in leaders" value={strike?.last != null ? <>{sg(strike.last)}<small> per ₹1</small></> : "–"} sub={strike?.last != null ? "strike window, average of the last 40 trades" : "no recent strike-window trades"} />
      </div>

      
      <div className="dc-grid">
        <LadderCard lanes={p.lanes} L={p.L} />
        <PaperCard ledgers={p.ledgers} lanes={p.lanes} />
        <MoodCard ds={p.ds} L={p.L} />
        <StudiesCard studies={p.studies} />
        <LedgerCard L={p.L} failed={p.ledgerFailed} />
        <Card el="LC-MORE" span="is-12" title="Explain this screen" sub="What each word means, every lane and study in full, the edge table, the engine, feeds, and the older drawings">
          <p className="coherence-explainer lc-explain" data-explains="lab" data-el="LC-EXPLAIN">{p.explain}</p>
          {p.drawers}
          {p.retired}
        </Card>
      </div>
      <p className="dc-foot" title="Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst.">Analytics, not advice</p>
    </section>
</main>);
}
