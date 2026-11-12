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
import "@/views/desk/desk-clean.css";
import "@/views/command/command-clean.css";
import "./lab-clean.css";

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
function Ev({ mean, lo, hi, D, ring, fams }: { mean: number | null; lo: number | null; hi: number | null; D: [number, number]; ring?: number | null; fams?: { label: string; mean: number; hover: string }[] }) {
  const z = pos(0, D), t = rangeTone(lo, hi);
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
      <span className="lc-sname">{r.name}{r.fams.length > 0 && <em data-share="label">{r.fams.length} separate cells, hollow dots</em>}</span>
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

export interface LabCleanProps {
  lanes: LaneLike[]; studies: StudyLike[]; L: LabLedger | null; ledgerFailed: boolean; ds: LabStrip | null; cal: LabCal | null; phase: string | null;
  ledgers: Record<string, LedgerLaneLike> | null; explain: string; drawers: ReactNode; retired: ReactNode; onNav: (t: string) => void;
}
export function LabClean(p: LabCleanProps) {
  const eb = useJson<EdgeBookFile>("edge_book.json"), ec = eb?.families ? edgeCounts(eb) : null;
  const router = p.ds?.state?.router ?? null, eff = p.ds?.state?.effective_state ?? p.ds?.state?.small_mid_state ?? null;
  const ribbon = useMemo(() => labRibbon(p.ds, p.cal, p.phase, 120), [p.ds, p.cal, p.phase]);
  const Lad = ladder(p.lanes), R = paperRace(p.ledgers), strike = p.L ? ledgerRows(p.L.byState).find((r) => r.key === "STRIKE") : undefined;
  const open = Lad.rungs.UNTESTED.length + Lad.rungs.PROMISING.length;
  const failKinds = Lad.rungs.CONTRADICTED.map((q) => failEvidence(p.lanes.find((x) => x.id === q.id), p.L as LedgerWithLanes | null).kind);
  return (
    <main className="dc lc" data-el="LC" data-screen="lab-clean">
      <header className="dc-head lc-head">
        <div className="lc-headl">
          <h1>What has been proven</h1>
          <p className="lc-hero" data-el="LC-HERO">{heroSentence(p.lanes)}</p>
          <p className="dc-meta" data-el="LC-META">{day(p.ds?.session ?? p.cal?.tonight_session)} close · {p.ds ? <><span data-el="LC-MOOD-SMALL" title={bandDetail(p.ds, eff, p.phase)}>{tierHeadline(eff, "small")}</span> · <span data-el="LC-MOOD-LARGE">{tierHeadline(router, "large")}</span></> : "market read not loaded"}</p>
        </div>
        <div className="cc-mood lc-mood" data-el="LC-MOODSTRIP">
          <p className="cc-mood-h">Large-cap mood, last {ribbon.length} sessions</p>
          {ribbon.length > 1 ? <div className="dc-ribbon cc-ribbon" data-el="LC-RIBBON" data-n={ribbon.length} role="img" aria-label={`Large-cap mood by session, last ${ribbon.length} sessions, today outlined at the right`}>
            {ribbon.map((c) => <i key={c.date} className={`is-${c.mood ?? "none"}${c.today ? " is-today" : ""}`} data-date={c.date} data-mood={c.mood ?? ""} data-phase={c.phase ?? ""} data-tick={c.tick ? "1" : ""}
              title={`${day(c.date)}: ${c.mood ?? "not recorded"} (large caps)${c.phase ? ` · ${c.phase.toLowerCase()}` : ""}${c.tick ? " · large-cap state changed" : ""}`} />)}
          </div> : <p className="dc-empty">Mood history not built yet.</p>}
          <p className="dc-legend cc-mood-k"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span>today outlined</span></p>
        </div>
      </header>

      <div className="dc-tiles" data-el="LC-TILES">
        <Tile el="LC-T-PROVEN" tone={Lad.provenLive ? "teal" : "ink"} label="Proven: works" value={p.lanes.length ? <>{Lad.provenLive}<small> of {Lad.total}</small></> : "–"} sub="ideas that passed the live paper test, as of tonight" />
        <Tile el="LC-T-FAILED" tone={Lad.contradictedLive ? "amber" : "ink"} label="Failed the live test" value={p.lanes.length ? Lad.contradictedLive : "–"} sub={!Lad.contradictedLive ? "no idea has failed its live record" : failKinds.every((k) => k === "ledger") ? "its live ledger of buying the dip loses after costs (card 1)" : failKinds.every((k) => k === "paper") ? "live paper trades said it does not work" : "see card 1 for what each verdict rests on"} />
        <Tile el="LC-T-TESTING" label="Still being tested" value={p.lanes.length ? <>{open}<small> of {Lad.total}</small></> : "–"} sub={`no live verdict yet tonight · ${Lad.rungs.PROMISING.length} promising in a study`} />
        <Tile el="LC-T-PAPER" label="Paper trades scored" value={p.ledgers ? <>{fmtN(R.scored)}<small> of {fmtN(R.frozen)}</small></> : "–"} sub={p.ledgers ? `by tonight, logged since ${day(R.since)} · best idea ${R.bestScored} of 20 needed` : "paper ledgers not read tonight"} />
        <span title={EDGE_PTR_HOVER} className="lc-tilewrap"><Tile el="LC-T-EDGE" tone="teal" label="Backtest cells with an edge" value={ec ? <>{ec.keep}<small> of {ec.cells}</small></> : "–"} sub={ec ? "setup type by market, trades from 2020 to this year, after costs" : "edge table not built tonight"} /></span>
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
    </main>);
}
