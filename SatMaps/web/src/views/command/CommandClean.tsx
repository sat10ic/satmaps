/* COMMAND in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (not old blocks in new cards).
   Same documents and the same lib functions as CommandV2 (fpRows, readyLink, footprintState, signTally, swarm, industryStacks, dipVerdict,
   coachLanes), all computed once in CommandV2 and handed in, so no number can differ between the looks. Every datapoint of the classic face
   is here: a tile row, the mood ribbon in the header, big buyers as a ranked ten-sign heat strip (the same form as TONIGHT card 3), the
   ready list as a dot histogram on the 0-100 report card, industries as bars with member names, strong stocks that dipped as small
   candle cards with their buy and stop lines, coach grades as dot strips. The classic drawers sit unchanged in the last card. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { usePeDoc } from "@/components/pe/PeEngine";
import { commandV2Hero, moodVerdictWord, PHASE_WORDS, teacherName } from "@/lib/plain";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type CalSession, type DeskLane, type Mood } from "@/lib/deskData";
import { dipVerdict, industryStacks, swarm, type FpRow } from "@/lib/commandV2";
import { unusualRows } from "@/lib/tonight";
import type { Presence } from "@/lib/presence";
import { useWheel } from "@/lib/conceptPresence";
import { loadBars, type BarSet } from "@/lib/bars";
import type { Snipes, Cand } from "@/lib/snipes";
import type { drMap } from "@/lib/useDecisions";
type DrLike = ReturnType<ReturnType<typeof drMap>["get"]>;
import { Card, Seg, Tile } from "@/views/desk/DeskClean";
import { coachEvidence } from "./CoachLanes";
import { RowSpark } from "./RowSpark";
import { coachLanes, heroNoFootprint, laneLabels, SIGN_KEYS, SIGN_NAME, stackLabels, useWidth, type CoachLane, type FpState, type TeachersDoc } from "./commandFace";
import { MoodStrip, PageHead } from "@/views/clean/MoodStrip";
import { Finding, FindingTrio } from "@/views/clean/Finding";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "./command-clean.css";
import { FreshBuyersCard, FreshLead } from "@/views/clean/FreshCards";
import { AxisBackdrop, AxisChips, MarketBackdrop } from "@/views/clean/FreshCards";
import { SecHead } from "@/views/clean/dates";

type Strip = { state: { router?: string; phase?: string; small_mid_state?: string; effective_state?: string | null }; tonight_mood?: { mood?: string } | null; lanes?: DeskLane[] | null };
interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }
type GradedStocks = Record<string, { graded?: { score_0_100?: number | null } | null }> | undefined;
type SnipeByMood = Record<string, { last40?: { n?: number; sessions?: number; meanR?: number | null; ci95?: [number, number] | null; insufficient?: boolean } }> | undefined;

const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const rs = (v: number | null | undefined) => (v == null ? "–" : `₹${v >= 1000 ? Math.round(v).toLocaleString("en-IN") : v.toFixed(v >= 100 ? 1 : 2)}`);
const ND = new Set(["dvz", "tz"]); /* delivery and order size: the classic face treats them as "not in tonight's file" on a no-footprint night */
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

export interface CommandCleanProps {
  ds: Strip | null; cal: MoodCal | null; ms: MState | null; ready: boolean; size: { face: string; hover: string };
  P: Presence | null; failed: boolean; replay: string | null; stale: boolean; expected: string | null;
  rows: FpRow[]; link: { total: number; scored: number; onReady: number }; fp: FpState; tally: { key: string; n: number }[];
  stocks: GradedStocks; readyAll: string[] | undefined; stLoaded: boolean; bigSet: Set<string>; readySet: Set<string>;
  sn: Snipes | null; byMood: SnipeByMood; mood: Mood | null; eff: string | null; cut: number;
  drFor: (s: string) => DrLike; drm: ReturnType<typeof drMap>; onOpen: (s: string) => void; onNav: (t: string) => void; drawers: ReactNode;
}

export function CommandClean(p: CommandCleanProps) {
  const { ds, cal, ms, P, rows, link, fp, tally, mood, eff } = p;
  const [scope, setScope] = useState<"top" | "all">("top");
  /* market band: same inputs as the classic Band */
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, ds, router, phase]);
  const sizeWord = p.size.face.split(":")[0]!;
  /* hero: the classic Hero's sentence and verdict, same lib calls */
  const lane = ds?.lanes?.find((l) => l.id === "PRESENCE") ?? null, bm = mood ? lane?.by_mood?.[mood] : undefined;
  const verdict = moodVerdictWord(bm?.word ?? "UNTESTED", mood, typeof bm?.n === "number" ? bm.n : 0);
  const top = [...tally].filter((t) => t.n > 0 && !ND.has(t.key)).sort((a, b) => b.n - a.n || SIGN_KEYS.indexOf(a.key) - SIGN_KEYS.indexOf(b.key))[0] ?? null;
  const stood = fp === "none" ? "stood out" : "had big buyers";
  /* titles carry the answer: the same lib calls the cards draw from */
  const { model: wm } = useWheel(P, p.drFor as never, false, p.stale);
  const ind = useMemo(() => industryStacks((wm?.items ?? []).filter((x) => x.strong).map((x) => ({ s: x.s, ind: x.ind && x.ind !== "Unknown" ? x.ind : null, exc: x.exc }))), [wm]);
  const dv = dipVerdict(p.byMood, mood), nDip = p.sn?.candidates.length ?? null;
  const tdoc = usePeDoc<TeachersDoc>("teachers.json"), lanesT = useMemo(() => coachLanes(tdoc.doc, p.bigSet, p.readySet), [tdoc.doc, p.bigSet, p.readySet]);
  const bestLane = lanesT.find((l) => l.fires.length > 0) ?? null, linkedN = new Set(lanesT.flatMap((l) => l.big.map((f) => f.s))).size;

  if (!p.ready && !P) return <main className="dc cc" data-el="CC"><p className="dc-empty">Big-buyer scan loading.</p></main>;
  return (
    <main className="dc cc" data-el="CC" data-screen="command-clean">
      <header className="fz-top" data-el="CC-TOP"><h1>Big buyers today</h1><FreshLead kind="buyers" el="CC-LEAD" /></header>
<section className="fz-sec" data-el="CC-SEC-FRESH"><SecHead kind="fresh" /><div className="dc-grid"><FreshBuyersCard el="CC-FRESH" onOpen={p.onOpen} /></div></section>
<section className="fz-sec" data-el="CC-SEC-NIGHTLY"><SecHead kind="nightly" />
<PageHead side={<MoodStrip el="CC-RIBBON" wrapEl="CC-MOOD" cells={cells} smallToday={(((ds?.tonight_mood as { effective_mood?: string } | null | undefined)?.effective_mood) ?? null)} />}>
          <p className="cl-hero" data-el="CC-HERO" data-fp={fp}>{!P ? (p.failed ? "The big-buyer scan did not run tonight." : "Reading tonight's big buyers…") : heroText(p)}</p>
          <p className="dc-meta" data-el="CC-META">{day(tonight || P?.session)} close · <span data-el="CC-HEAD-SMALL">{tierHeadline(eff, "small")}</span> · <span data-el="CC-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</span></p>
          <p className="cl-signal" data-el="CC-VERDICT" title={bm?.number ?? "decision_strip.json has no PRESENCE lane row for tonight's mood."}>Big-buyer signal: <b className={/^Works/.test(verdict) ? "is-up" : /^Not working/.test(verdict) ? "is-dn" : ""}>{verdict}</b></p>
          {p.replay && P && <p className="dc-sub" data-el="CC-STALE">Replay of {p.replay}, not tonight's file.</p>}
          {p.stale && !p.replay && P && <span hidden data-el="CC-STALE" data-stale={`Big-buyer file is from ${P.session}; tonight expects ${p.expected ?? "a newer close"}.`} />}
      </PageHead>

      <div className="dc-tiles" data-el="CC-TILES">
        <Tile el="CC-T-STOOD" label={fp === "none" ? "Stood out today" : "Big buyers today"} value={P ? rows.length : "–"} sub={P ? `stocks, ranked by big-buyer score` : p.failed ? "scan did not run tonight" : "scan loading"} />
        <Tile el="CC-T-TOP" label="Strongest name" value={rows[0]?.s ?? "–"} sub={rows[0] ? `score ${rows[0].score100} of 100 today · ${rows[0].signs} of 10 signs` : "no name tonight"} />
        <Tile el="CC-T-SIGN" label="Most common sign" value={top ? cap1(SIGN_NAME[top.key] ?? top.key) : "–"} sub={top ? `on ${top.n} of the ${rows.length} names today` : "no sign on today"} />
        <Tile el="CC-T-READY" tone={link.onReady ? "teal" : "ink"} label="Also on the ready list" value={<>{link.onReady}<small> of {link.total}</small></>} sub={link.onReady ? "names on tonight’s ready list" : "none on tonight’s ready list"} />
        <Tile el="CC-T-CARD" label="Have a report card" value={<>{link.scored}<small> of {link.total}</small></>} sub="graded 0–100 tonight" />
        <Tile el="CC-T-SIZE" tone={/^No new/.test(sizeWord) ? "amber" : /^Full/.test(sizeWord) ? "teal" : "ink"} label="Size for a new buy" value={cap1(sizeWord.replace(/ size tonight$/, "").replace(/ tonight$/, "")) || "–"} sub={<span title={p.size.hover}>{sizeWord.toLowerCase()}</span>} />
      </div>

      <div className="dc-grid">
        <Card el="CC-RANKED" span="is-12" title={!P ? "1 · Who stood out today?" : !rows.length ? "1 · Quiet day: no stock stood out" : `1 · ${rows.length} stocks ${stood} today${top ? `; most common sign: ${SIGN_NAME[top.key]} (${top.n})` : ""}`}
          sub={P && rows.length ? <>Each square is one of ten signs, measured against the stock’s own normal; teal = on today · <MarketBackdrop el="CC-AXES-MARKET" /></> : undefined}
          side={P && rows.length > p.cut ? <Seg label="How many names" value={scope} set={setScope} options={[["top", `Top ${p.cut}`], ["all", `All ${rows.length}`]]} /> : undefined}>
          <Finding id="sign_delivery" />
          <Finding id="sign_volume" />
          <Ranked {...p} scope={scope} setScope={setScope} />
        </Card>

        <Card el="CC-READYC" span="is-5" title={`2 · ${!P ? "On the ready list?" : `${link.onReady === 0 ? "None" : link.onReady} of the ${link.total} ${link.onReady === 1 ? "is" : "are"} on tonight’s ready list; ${link.scored} ${link.scored === 1 ? "has" : "have"} a report card`}`}
          sub="Every stock with a report card tonight, by score 0–100 · one dot per stock">
          <Ready {...p} />
        </Card>

        <Card el="CC-INDC" span="is-7" title={!wm ? "3 · Industries with two or more names" : ind.stacks.length ? `3 · ${plural(ind.stacks.length, "industry has", "industries have")} two or more names; ${ind.stacks[0]!.ind} leads with ${ind.stacks[0]!.names.length}` : "3 · No industry has two or more names today"} sub="Bar length = signs on today, one segment per name">
          <Finding id="sign_group_sympathy" />
          <Industries {...p} />
        </Card>

        <Card el="CC-DIPC" span="is-5" title={nDip == null ? "4 · Strong stocks that dipped" : `4 · ${plural(nDip, "strong stock", "strong stocks")} dipped; buying dips: ${dv.word.charAt(0).toLowerCase()}${dv.word.slice(1)}`} sub="Daily prices with the trigger and the stop">
          <FindingTrio type="PULLBACK" el="CC-DIP-TRIO" />
          <Dipped {...p} />
        </Card>

        <Card el="CC-COACHC" span="is-7" title={!tdoc.doc ? "5 · Coaches’ grades tonight" : bestLane ? `5 · ${bestLane.name}’s names grade highest tonight (middle ${bestLane.median?.toFixed(0) ?? "not read"}); ${linkedN} of the ${p.bigSet.size} are flagged by a coach` : "5 · No coach flagged a name tonight"} sub="Grey = every name a coach flagged tonight, graded 0–100 · dots = names that also stood out today">
          <Coaches {...p} />
        </Card>

        <Card el="CC-MORE" span="is-12" title="Explain this screen" sub="What each word means and every list behind the page, in full">{p.drawers}</Card>
      </div>
    </section>
</main>
  );
}

/* the classic hero sentence (heroNoFootprint / commandV2Hero), passed through unchanged */
function heroText(p: CommandCleanProps): string {
  return p.fp === "none" ? heroNoFootprint(p.rows.length, p.tally, p.link.onReady) : commandV2Hero(p.rows.length, p.link.scored, p.link.onReady);
}

/* ---------- 1 · ranked ten-sign heat strip (the same form as TONIGHT card 3) ---------- */
function Ranked({ P, rows, fp, tally, cut, scope, setScope, drFor, drm, replay, onOpen }: CommandCleanProps & { scope: "top" | "all"; setScope: (v: "top" | "all") => void }) {
  if (!P) return <p className="dc-empty" data-missing="1">Big-buyer scan loading.</p>;
  if (!rows.length) return <p className="dc-empty">Quiet day: no stock had big buyers today.</p>;
  const um = new Map(unusualRows(P, drFor, false, 999).map((u) => [u.sym, u]));
  const byS = new Map(P.rows.map((r) => [r.s, r]));
  const anyAll = P.rows.some((r) => r.state_used && !/pooled/i.test(r.state_used));
  /* same cut as the classic list: top ten, then ready-list names below the cut pinned with their own rank */
  const classic = [...rows.slice(0, cut), ...rows.slice(cut).filter((r) => r.ready)];
  const shown = scope === "all" ? rows : classic;
  const more = rows.length - classic.length;
  const none = fp === "none";
  const gone = (k: string) => none && ND.has(k);
  const tmax = Math.max(1, ...tally.filter((t) => !gone(t.key)).map((t) => t.n));
  return (
    <div className="cc-rank" data-el="CC-RANK" data-fp={fp} data-scope={scope} data-more={more}>
      <p className="cc-rh" data-rank-header>ranked by big-buyer score, today · {anyAll ? "in this state" : "all states (no per-mood data yet)"}</p>
      <div className="cc-row cc-row-h" aria-hidden="true">
        <span className="cc-c-rank">#</span><span className="cc-c-sym">stock</span><span className="cc-c-score">big-buyer score, today</span>
        <span className="cc-c-cells cc-tally" data-el="CC-TALLY">{SIGN_KEYS.map((k) => { const n = tally.find((t) => t.key === k)?.n ?? 0, g = gone(k); return (
          <span key={k} className={`cc-tcell${g ? " is-nd" : ""}`} data-key={k} data-n={g ? "" : n} title={`${SIGN_NAME[k]}: ${g ? "not in tonight's file" : `on for ${n} of the ${rows.length} names today`}`}>
            <b>{g ? "" : n}</b><i style={{ height: `${g ? 0 : Math.max(n ? 3 : 0, (n / tmax) * 22)}px` }} /><em>{SIGN_NAME[k]}</em></span>); })}</span>
        <span className="cc-c-signs">signs on, of 10</span><span className="cc-c-cost">vs their six-month cost</span><span className="cc-c-move">move today</span><span className="cc-c-card">report card</span>
      </div>
      <ol className="cc-list">
        {shown.map((r, i) => {
          const u = um.get(r.s), act = !replay && !!u?.act && !!drm.get(`PRESENCE:${r.s}`);
          const why = (r.weakReason ?? "").split(" · ").filter((w) => w && w !== "below their cost").join(" · ") || null;
          const weak = r.rank <= 5 && !!why, pinned = scope === "top" && i >= cut;
          const ex = new Set(byS.get(r.s)?.exceptions ?? []), cost = r.strips[2]!;
          const on = SIGN_KEYS.filter((k) => !gone(k) && ex.has(k)).length;
          return (
            <li key={r.s} className={`cc-row${r.ready ? " is-ready" : ""}${pinned ? " is-pinned" : ""}`} data-sym={r.s} data-rank={r.rank} data-score={r.score100} data-signs={r.signs} data-on={on}
              data-cost={cost.value ?? ""} data-move={r.move ?? ""} data-card={r.graded ?? ""} data-ready={r.ready ? "1" : "0"} {...(pinned ? { "data-pinned": "ready" } : {})} {...(act ? { "data-act": "1" } : {})} {...(weak ? { "data-weak": "true", "data-weak-reason": why! } : {})}
              title={`${r.s} · rank ${r.rank} · big-buyer score ${r.score100} of 100 · ${r.signs} of 10 signs on today · ${u?.call?.toLowerCase() ?? "watch"}${r.weakReason ? ` · ${r.weakReason}` : ""}\n${r.hover}${u ? `\n${u.hover}` : ""}`}>
              <span className="cc-c-rank">{r.rank}</span>
              <span className="cc-c-sym"><button type="button" className="tn-sym" onClick={() => onOpen(r.s)}>{r.s}</button>{weak && <small className="cc-why">{why}</small>}{act && <small className="cc-act">ready to buy</small>}</span>
              <span className="cc-c-score"><span className="cc-sbar"><i style={{ width: `${Math.max(2, r.score100)}%` }} /></span><b>{r.score100}</b></span>
              <span className="cc-c-cells tn-cells">{SIGN_KEYS.map((k) => <i key={k} data-key={k} className={gone(k) ? "is-nd" : ex.has(k) ? "is-on" : ""} title={`${SIGN_NAME[k]}: ${gone(k) ? "not in tonight's file" : ex.has(k) ? "on today" : "off"}`} />)}</span>
              <span className="cc-c-signs"><b>{r.signs}</b></span>
              <Cost s={cost} />
              <span className={`cc-c-move${r.move == null ? "" : r.move >= 0 ? " is-up" : " is-dn"}`} title={r.move == null ? "Today's move not read" : `Price today ${r.move >= 0 ? "+" : "−"}${Math.abs(r.move).toFixed(1)}%`}>{r.move == null ? "–" : `${r.move >= 0 ? "+" : "−"}${Math.abs(r.move).toFixed(1)}% today`}</span>
              <span className="cc-c-card" title={r.graded == null ? "No report card: not scored by the 0-to-100 report card tonight" : `Report card ${r.graded.toFixed(0)} of 100 tonight${r.ready ? " · on tonight's ready list" : " · not on tonight's ready list"}`}>
                <span className="cc-ctrack">{r.graded != null && <i className={r.ready ? "is-ready" : ""} style={{ left: `${Math.max(0, Math.min(100, r.graded)).toFixed(0)}%` }} />}</span>
                <b className={r.graded == null ? "is-none" : ""}>{r.graded == null ? "none" : r.graded.toFixed(0)}</b>{r.ready && <em className="cc-rl" data-share="label">ready list</em>}
              </span>
              <AxisChips sym={r.s} el="CC-AXES" />
              <AxisBackdrop sym={r.s} el="CC-AXES-BACKDROP" line />
            </li>);
        })}
      </ol>
      <p className="dc-legend cc-key" data-explains="command"><span><i className="is-teal cc-sq" />sign on</span><span><i className="is-grey cc-sq" />not on</span>{none && <span data-el="CC-NODATA"><i className="cc-sq cc-sq-nd" />delivery and order size: not in tonight’s file</span>}<span><i className="is-amber" />below their six-month cost</span><span data-share="label"><i className="is-teal cc-ring" />on the ready list</span><span>late lift = price rose into the close</span></p>
      {more > 0 && <p className="cc-more" data-el="CC-MORE-N">{scope === "top" ? <button type="button" className="dc-ghost" onClick={() => setScope("all")}>+{more} more names: show all {rows.length}</button> : <button type="button" className="dc-ghost" onClick={() => setScope("top")}>show the top {cut} only</button>}</p>}
    </div>
  );
}
function Cost({ s }: { s: FpRow["strips"][number] }) {
  if (s.x == null || s.value == null) return <span className="cc-c-cost" title={`${s.word}. ${s.hover}`}><span className="cc-cost-t" /><em className="cc-none">not read</em></span>;
  const tone = s.x < s.band[0] ? "is-dn" : s.x > s.band[1] ? "is-up" : "is-near";
  const mid = (s.band[0] + s.band[1]) / 2;
  return (
    <span className={`cc-c-cost ${tone}`} title={`${s.word}. ${s.hover}`}>
      <span className="cc-cost-t"><i className="cc-cost-b" style={{ left: `${s.band[0] * 100}%`, width: `${(s.band[1] - s.band[0]) * 100}%` }} /><i className="cc-cost-0" style={{ left: `${mid * 100}%` }} /><i className="cc-cost-d" style={{ left: `clamp(5px, ${(s.x * 100).toFixed(1)}%, calc(100% - 5px))` }} /></span>
      <em>{s.value >= 0 ? `${Math.abs(s.value).toFixed(0)}% above` : `${Math.abs(s.value).toFixed(0)}% below`}</em>
    </span>);
}

/* ---------- 2 · the ready list: one dot per scored stock on the 0-100 report card, overlap highlighted ---------- */
function Ready({ stocks, readyAll, rows, link, stLoaded, onOpen }: CommandCleanProps) {
  const big = useMemo(() => new Set(rows.map((r) => r.s)), [rows]);
  const ready = useMemo(() => new Set(readyAll ?? []), [readyAll]);
  const dots = useMemo(() => swarm(stocks, big, ready), [stocks, big, ready]);
  const [ref, W] = useWidth<HTMLDivElement>(480);
  if (!stLoaded) return <p className="dc-empty">Report cards loading.</p>;
  if (!dots.length) return <p className="dc-empty" data-missing="1">No report cards built tonight.</p>;
  const bigDots = dots.filter((d) => d.big).sort((a, b) => a.score - b.score), nReady = dots.filter((d) => d.ready).length, both = dots.filter((d) => d.big && d.ready).length;
  const X = (u: number) => 12 + u * (W - 24);
  const placed = stackLabels(bigDots.map((d) => ({ s: d.s, x: X(d.x) })), 3, 7.6, 10, 2, W - 2), lrows = Math.max(1, ...placed.map((q) => q.row + 1));
  const maxK = Math.max(...dots.map((d) => d.k)), step = 6.4, top = 6 + lrows * 17, base = top + 18 + (maxK + 1) * step, H = base + 30;
  return (
    <div className="cc-ready" data-el="CC-READY" data-scored={dots.length} data-big={bigDots.length} data-ready-n={nReady} data-both={both} ref={ref}>
      <p className="cc-rh" data-rank-header>sorted by tonight’s report card, 0 to 100 · all states (no per-mood data yet)</p>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${dots.length} stocks with a report card tonight; ${nReady} on the ready list; ${bigDots.length} of them stood out today; ${both} both`}>
        <line x1="12" x2={W - 12} y1={base + 4} y2={base + 4} className="cc-axis" />
        {[0, 25, 50, 75, 100].map((v) => <g key={v}><line x1={X(v / 100)} x2={X(v / 100)} y1={base + 4} y2={base + 9} className="cc-axis" /><text x={X(v / 100)} y={H - 6} className="cc-tick" textAnchor={v === 0 ? "start" : v === 100 ? "end" : "middle"}>{v}</text></g>)}
        {dots.filter((d) => !d.big).map((d) => <circle key={d.s} data-dot={d.s} data-ready={d.ready ? "1" : undefined} cx={X(d.x)} cy={base - 3 - d.k * step} r="2.8" className={d.ready ? "cc-dot is-ready" : "cc-dot"}><title>{`${d.s}: report card ${d.score.toFixed(0)} tonight${d.ready ? " · on the ready list" : ""}`}</title></circle>)}
        {bigDots.map((d) => {
          const q = placed.find((z) => z.s === d.s)!, x = X(d.x), y = base - 3 - d.k * step, ly = 16 + q.row * 17, lx = q.x + (d.s.length * 7.6) / 2;
          return <g key={d.s} data-dot={d.s} data-big-dot={d.s} data-ready={d.ready ? "1" : undefined} className="cc-bigdot" onClick={() => onOpen(d.s)}>
            <polyline points={`${x},${y - 6} ${x},${ly + 6} ${lx},${ly + 4}`} className="cc-lead" />
            {d.ready && <circle cx={x} cy={y} r="8.5" className="cc-ring" />}
            <circle cx={x} cy={y} r="5" className={`cc-big${d.ready ? " is-ready" : ""}`}><title>{`${d.s}: stood out today · report card ${d.score.toFixed(0)}${d.ready ? " · on the ready list" : ""}`}</title></circle>
            <text x={q.x} y={ly} className={`cc-blab${d.ready ? " is-ready" : ""}`}>{d.s}</text>
          </g>;
        })}
      </svg>
      <p className="dc-legend cc-key" data-el="CC-READY-LINE">
        <span><i className="cc-k-grey" />{dots.length} scored tonight</span><span data-share="label"><i className="cc-k-teal" />{nReady} on the ready list</span><span><i className="cc-k-ink" />{bigDots.length} stood out and have a card</span><span><i className="cc-k-both" />{both} both</span>
        <span className="cc-sumline">{link.onReady} of {link.total} names on the ready list · {link.scored} scored</span>
      </p>
    </div>
  );
}

/* ---------- 3 · industries with two or more names: bars by signs, member names beside ---------- */
function Industries({ P, drFor, stale, onOpen }: CommandCleanProps) {
  const { model, err } = useWheel(P, drFor as never, false, stale);
  const items = useMemo(() => (model?.items ?? []).filter((x) => x.strong).map((x) => ({ s: x.s, ind: x.ind && x.ind !== "Unknown" ? x.ind : null, exc: x.exc })), [model]);
  const { stacks, singles, noIndustry } = useMemo(() => industryStacks(items), [items]);
  const [all, setAll] = useState(false);
  if (err) return <p className="dc-empty" data-missing="1">Industry list did not load.</p>;
  if (!model) return <p className="dc-empty">Industries loading.</p>;
  if (!stacks.length) return <p className="dc-empty" data-el="CC-IND">No industry has two or more big-buyer names today.</p>;
  const max = Math.max(...stacks.map((g) => g.signs)), shown = all ? stacks : stacks.slice(0, 4);
  return (
    <div className="cc-ind" data-el="CC-IND" data-stacks={stacks.length} data-singles={singles} data-unmapped={noIndustry}>
      <p className="cc-rh" data-rank-header>sorted by signs on today · all states (no per-mood data yet)</p>
      {shown.map((g, i) => (
        <div key={g.ind} className={`cc-irow${i === 0 ? " is-lead" : ""}`} data-ind={g.ind} data-names={g.names.map((n) => n.s).join(",")} data-signs={g.signs} title={`${g.ind}: ${g.names.map((n) => `${n.s} ${n.signs} of 10`).join(" · ")}`}>
          <span className="cc-iname" data-share="label">{g.ind}</span>
          <span className="cc-itrack"><span className="cc-istack" style={{ width: `${((g.signs / max) * 100).toFixed(1)}%` }}>{g.names.map((n) => <i key={n.s} style={{ flexGrow: Math.max(1, n.signs) }} title={`${n.s}: ${n.signs} of 10 signs on today`} />)}</span></span>
          <b className="cc-icount">{g.names.length}</b>
          <span className="cc-inames">{g.names.map((n) => <button type="button" key={n.s} className="cc-chip" onClick={() => onOpen(n.s)} title={`${n.s}: ${n.signs} of 10 signs on today`}>{n.s}<i>{n.signs}</i></button>)}</span>
        </div>
      ))}
      <p className="dc-legend cc-key"><span>segment = one name · number = its signs on, of 10</span>{stacks.length > 4 && <button type="button" className="dc-ghost" data-el="CC-IND-MORE" onClick={() => setAll(!all)}>{all ? "show the top 4" : `+${stacks.length - 4} more industries`}</button>}<span data-el="CC-IND-FOOT">{singles} with one name{noIndustry ? ` · ${noIndustry} not mapped` : ""}</span></p>
    </div>
  );
}

/* ---------- 4 · strong stocks that dipped: small candle cards with the buy and stop lines ---------- */
function useDipBars(c: Cand[]): Record<string, BarSet | null> {
  const [m, setM] = useState<Record<string, BarSet | null>>({}); const key = c.map((x) => `${x.s}:${x.px}`).join(",");
  useEffect(() => { let live = true; c.forEach((x) => { void loadBars(x.s, x.px).then((b) => { if (live) setM((q) => ({ ...q, [x.s]: b })); }); }); return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return m;
}
function Dipped({ sn, byMood, mood, onOpen }: CommandCleanProps) {
  const v = dipVerdict(byMood, mood), c = (sn?.candidates ?? []).slice(0, 3), sets = useDipBars(c);
  if (!sn) return <p className="dc-empty">Dip list loading.</p>;
  const tone = /^Not working/.test(v.word) ? "is-dn" : /^Works/.test(v.word) ? "is-up" : "";
  return (
    <div className="cc-dip" data-el="CC-DIP" data-n={sn.candidates.length}>
      <p className={`cc-verdict ${tone}`} data-el="CC-DIP-VERDICT" title={v.hover.replace(/ Evidence word [A-Z_-]+\./, "")}>Buying these dips: <b>{v.word}</b></p>
      <p className="cc-rh" data-rank-header>ranked by pullback rank · {v.window} · room = distance from the trigger to the first supply (where sellers last stood)</p>
      {c.length === 0 ? <p className="dc-empty">No strong stock dipped today.</p> : <div className="cc-dips">
        {c.map((x) => <DipCard key={x.s} x={x} set={sets[x.s]} onOpen={onOpen} />)}
      </div>}
      {sn.candidates.length > c.length && <p className="dc-sub cc-dipnote">Top {c.length} of {sn.candidates.length} shown · the full list is in the drawer below</p>}
    </div>
  );
}
function DipCard({ x, set, onOpen }: { x: Cand; set: BarSet | null | undefined; onOpen: (s: string) => void }) {
  const p = x.plan, ok = !!p && p.entry > p.stop;
  const risk = ok ? p!.entry - p!.stop : 0, sup = p?.room?.firstSupplyPrice ?? null, sr = ok ? p!.room?.firstSupplyR ?? (sup != null ? +((sup - p!.entry) / risk).toFixed(2) : null) : null, open = ok && !!p!.room?.openSky && sr == null;
  const room = !ok ? "–" : open ? "open" : sr != null ? (sr >= 10 ? "10×+" : `${sr.toFixed(1)}×`) : "–";
  return (
    <div className="cc-dcard" data-el="CC-DCARD" data-sym={x.s} data-entry={ok ? p!.entry : ""} data-stop={ok ? p!.stop : ""} data-price={x.px} data-room={room} data-kind={set?.kind ?? (set === null ? "none" : "loading")}
      title={`${x.s}: stronger than ${Math.round(x.rs63)} of 100 stocks over 3 months · ${x.reasons.join(" · ")}`}>
      <div className="cc-dcard-h"><button type="button" className="tn-sym cc-dsym" onClick={() => onOpen(x.s)}>{x.s}</button><span className="cc-rs">{`stronger than ${Math.round(x.rs63)} of 100 stocks over 3 months`}</span></div>
      {set ? <MiniCandles set={set} entry={ok ? p!.entry : null} stop={ok ? p!.stop : null} sym={x.s} /> : set === null ? <span className="cc-spark"><RowSpark sym={x.s} w={220} h={60} /></span> : <p className="dc-empty">Loading prices…</p>}
      {ok ? <Ruler entry={p!.entry} stop={p!.stop} price={x.px} oneR={p!.optionalExit?.oneR ?? p!.entry + risk} sr={sr} open={open} room={room} /> : <p className="dc-empty">No plan on file.</p>}
    </div>);
}
function MiniCandles({ set, entry, stop, sym }: { set: BarSet; entry: number | null; stop: number | null; sym: string }) {
  const W = 300, H = 110, L = 2, R = 74, T = 8, B = 8;
  const bars = set.bars.slice(-40), n = bars.length;
  const lo = Math.min(stop ?? Infinity, ...bars.map((b) => b.l)) * 0.99, hi = Math.max(entry ?? -Infinity, ...bars.map((b) => b.h)) * 1.01;
  const step = n ? (W - L - R) / n : 1, bw = Math.max(1.5, step * 0.62), X = (i: number) => L + (i + 0.5) * step, Y = (v: number) => T + (1 - (v - lo) / (hi - lo || 1)) * (H - T - B);
  const yE = entry != null ? Y(entry) : null, yS = stop != null ? Y(stop) : null, near = yE != null && yS != null && Math.abs(yE - yS) < 13;
  return (
    <svg className="cc-candles" viewBox={`0 0 ${W} ${H}`} width="100%" height={H} role="img" data-n={n} data-kind={set.kind} aria-label={`${sym}: last ${n} daily ${set.kind === "ohlc" ? "candles" : "close-to-close bars"}${entry != null ? `; buy line ${rs(entry)}` : ""}${stop != null ? `; stop ${rs(stop)}` : ""}`}>
      <title>{`${sym}: last ${n} sessions to ${day(bars[n - 1]?.t)}${set.kind === "closes" ? " (close-to-close bars: this copy has closes only)" : ""}`}</title>
      {yE != null && <line x1={L} x2={W - R} y1={yE} y2={yE} className="dc-trig" />}
      {yS != null && <line x1={L} x2={W - R} y1={yS} y2={yS} className="dc-stop" />}
      {bars.map((b, i) => { const up = b.c >= b.o; return <g key={b.t} className={`dc-cdl ${up ? "is-up" : "is-down"}`}>
        {b.h > Math.max(b.o, b.c) || b.l < Math.min(b.o, b.c) ? <line x1={X(i)} x2={X(i)} y1={Y(b.h)} y2={Y(b.l)} /> : null}
        <rect x={X(i) - bw / 2} width={bw} y={Y(Math.max(b.o, b.c))} height={Math.max(1, Math.abs(Y(b.o) - Y(b.c)))} /></g>; })}
      {yE != null && <text x={W - R + 6} y={yE + (near ? -3 : 4)} className="dc-lab">buy {rs(entry)}</text>}
      {yS != null && <text x={W - R + 6} y={yS + (near ? 11 : 4)} className="dc-lab is-stop">stop {rs(stop)}</text>}
    </svg>);
}
function Ruler({ entry, stop, price, oneR, sr, open, room }: { entry: number; stop: number; price: number; oneR: number; sr: number | null; open: boolean; room: string }) {
  /* one scale for every card, the stop to 2.5 times the risk above the buy line (same scale as the classic ruler) */
  const risk = entry - stop, MAX = 2.5, U = (r: number) => `${((Math.max(-1, Math.min(MAX, r)) + 1) / (MAX + 1)) * 100}%`;
  const reward = open ? MAX : Math.min(sr ?? 0, MAX), pr = (price - entry) / risk, thin = sr != null && sr < 1;
  return (
    <div className="cc-ruler" data-el="CC-RULER" title={`Stop ${rs(stop)} · buy line ${rs(entry)} · price ${rs(price)} · one risk above the buy line ${rs(oneR)}${open ? " · open sky above" : sr != null ? ` · first supply ${sr} times the risk above the buy line` : ""}`}>
      <span className="cc-ruler-t">
        <i className="cc-r-risk" style={{ left: U(-1), width: `calc(${U(0)} - ${U(-1)})` }} />
        {reward > 0 && <i className={`cc-r-room${thin ? " is-thin" : ""}`} style={{ left: U(0), width: `calc(${U(reward)} - ${U(0)})` }} />}
        <i className="cc-r-stop" style={{ left: U(-1) }} /><i className="cc-r-entry" style={{ left: U(0) }} /><i className="cc-r-one" style={{ left: U(1) }} />
        <i className="cc-r-px" style={{ left: U(pr) }} />
      </span>
      <span className="cc-ruler-l"><span className="is-stop">stop {rs(stop)}</span><span>price {rs(price)}</span><span>buy {rs(entry)}</span><b className={thin ? "is-dn" : ""}>room {room}</b></span>
    </div>);
}

/* ---------- 5 · coaches: each coach's grades tonight as a dot strip on one 0-100 axis ---------- */
const BIN = 4;
function binsOf(l: CoachLane): number[] { const b = new Array(Math.ceil(100 / BIN)).fill(0) as number[]; for (const f of l.fires) if (f.g != null) { const i = Math.min(b.length - 1, Math.floor(f.g / BIN)); b[i] = (b[i] ?? 0) + 1; } return b; }
function Coaches({ bigSet, readySet, mood, onOpen }: CommandCleanProps) {
  const t = usePeDoc<TeachersDoc>("teachers.json");
  const lanes = useMemo(() => coachLanes(t.doc, bigSet, readySet), [t.doc, bigSet, readySet]);
  if (!t.ready) return <p className="dc-empty">Coach grades loading.</p>;
  if (!t.doc) return <p className="dc-empty" data-missing="1">Coach file not built tonight.</p>;
  const linked = new Set(lanes.flatMap((l) => l.big.map((f) => f.s)));
  const held = lanes.reduce((a, l) => a + l.held.length, 0), router = t.doc.market?.router ?? null;
  const maxBin = Math.max(1, ...lanes.flatMap((l) => binsOf(l)));
  const v = moodVerdictWord(coachEvidence(t.doc), mood, null);
  return (
    <div className="cc-coach" data-el="CC-COACH" data-linked={linked.size}>
      <p className={`cc-verdict${/^Works/.test(v) ? " is-up" : /^Not working/.test(v) ? " is-dn" : ""}`} data-el="CC-COACH-VERDICT" title={`teachers.json status: ${t.doc.status ?? "not read"}`}>Coach rules: <b>{v}</b></p>
      <p className="cc-rh" data-rank-header>sorted by middle grade, 0 to 100 tonight · all states</p>
      <div className="cc-lanes">{lanes.map((l) => <CoachRow key={l.key} l={l} maxBin={maxBin} onOpen={onOpen} />)}<CoachAxis /></div>
      <p className="dc-legend cc-key"><span><i className="cc-k-grey" />every name the coach flagged</span><span><i className="cc-k-ink" />also stood out today</span><span><i className="cc-k-both" />and on the ready list</span><span><i className="cc-k-tick" />middle grade</span></p>
      {held > 0 && <p className="dc-sub" data-el="CC-COACH-GATE" title={lanes.flatMap((l) => l.held.map((h) => `${teacherName(h.id)}: ${h.why}`)).join("\n")}>{held} coach setups are switched off tonight: they wait for the large-cap mood (now {router ? MOOD_OF_STATE[router] ?? router.toLowerCase() : "not read"})</p>}
    </div>
  );
}
function CoachAxis() {
  const [ref, w] = useWidth<HTMLSpanElement>(420);
  const X = (g: number) => 8 + (g / 100) * (w - 16);
  return <div className="cc-lane is-axis" aria-hidden="true"><span className="cc-lname" /><span className="cc-lplot" ref={ref}><svg width={w} height={18} viewBox={`0 0 ${w} 18`}>{[0, 25, 50, 75, 100].map((v) => <g key={v}><line x1={X(v)} x2={X(v)} y1={0} y2={4} className="cc-axis" /><text x={X(v)} y={16} className="cc-tick" textAnchor={v === 0 ? "start" : v === 100 ? "end" : "middle"}>{v}</text></g>)}</svg></span><span className="cc-linfo">grade</span></div>;
}
function CoachRow({ l, maxBin, onOpen }: { l: CoachLane; maxBin: number; onOpen: (s: string) => void }) {
  const [ref, w] = useWidth<HTMLSpanElement>(420);
  const X = (g: number) => 8 + (g / 100) * (w - 16), BASE = 26, H = 50;
  const bins = binsOf(l), top = l.fires[0];
  const labels = laneLabels(l.big.filter((f) => f.g != null).map((f) => ({ s: f.s, x: X(f.g!) - 3, pri: f.ready })), 7.6, 8, w);
  return (
    <div className="cc-lane" data-coach={l.key} data-n={l.fires.length} data-big={l.big.length} data-best={top?.s ?? ""} data-best-g={top?.g ?? ""} data-median={l.median ?? ""}
      title={`${l.name}: ${l.edge}. ${l.fires.length} names flagged tonight, middle grade ${l.median?.toFixed(0) ?? "not read"} of 100.${l.held.length ? ` ${l.held.length} setups switched off by the file (${l.held.map((h) => teacherName(h.id)).join(", ")}).` : ""}`}>
      <span className="cc-lname"><b>{l.name}</b><em>{l.edge}</em></span>
      <span className="cc-lplot" ref={ref}>
        <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} role="img" aria-label={`${l.name}: ${l.fires.length} names by grade; ${l.big.length} also stood out today`}>
          <line x1="8" x2={w - 8} y1={BASE} y2={BASE} className="cc-axis is-soft" />
          {bins.map((n, i) => n > 0 && <rect key={i} className="cc-lbin" x={X(i * BIN) + 0.5} y={BASE - Math.max(2, Math.sqrt(n / maxBin) * 18)} width={Math.max(1, X(BIN) - X(0) - 1)} height={Math.max(2, Math.sqrt(n / maxBin) * 18)}><title>{`${n} names graded ${i * BIN}–${i * BIN + BIN - 1}`}</title></rect>)}
          {l.median != null && <line className="cc-lmed" x1={X(l.median)} x2={X(l.median)} y1={2} y2={BASE + 4}><title>{`middle grade ${l.median.toFixed(0)}`}</title></line>}
          {l.big.filter((f) => f.g != null).map((f) => <g key={f.s} className="cc-bigdot" onClick={() => onOpen(f.s)}>
            {f.ready && <circle cx={X(f.g!)} cy={BASE} r="8" className="cc-ring" />}
            <circle cx={X(f.g!)} cy={BASE} r="4.8" className={`cc-big${f.ready ? " is-ready" : ""}`}><title>{`${f.s}: ${l.name} grade ${f.g} (${teacherName(f.setup)}) · stood out today${f.ready ? " · on the ready list" : ""}`}</title></circle>
          </g>)}
          {labels.map((b) => <text key={b.names[0]} x={b.x} y={H - 3} className="cc-blab" data-names={b.names.join(",")}>{b.text}<title>{b.names.join(", ")}</title></text>)}
        </svg>
      </span>
      <span className="cc-linfo"><b>{l.fires.length}</b> names<br />best {top ? <button type="button" className="tn-sym" onClick={() => onOpen(top.s)}>{top.s}</button> : "none"} {top?.g ?? ""}</span>
    </div>);
}
