/* SETUPS face (polymorphic overhaul, 2026-11-08; desk redesign round 2, 2026-11-08): the trigger funnel, the ranked desk table,
   the expandable desk card and the coach band. Data: setups.json deskBoard[].graded (+ stocks[sym].graded fallback), plan prices from stocks[sym].plan, teachers.json diagnostics. */
import { HoverTerm } from "@/components/HoverTerm";
import { COACHES, subWord, SUB_LABEL, isWeakSub, whyLine, type CoachId, type SubKind } from "@/lib/plain";
import { PiNote, ChartNote } from "./advisor";
import { CheckBars, type GateRow } from "./CheckBars";

export interface Graded { score_0_100: number | null; base: number | null; nature: number | null; readiness: number | null; presence: number | null; presence_state?: string; not_covered?: string[]; rescued_by_graded?: boolean; legacy_pass?: boolean; graded_rank?: number | null }
export interface DeskItem {
  s: string; typeName: string; coach: CoachId | null; typeVerdict: string; group: string; ep: boolean; ipo: boolean;
  graded: Graded | null; rank: number | null; pivot: number | null; stop: number | null; stopPct: number | null; target: number | null; rr: number | null;
  state: string; legacyScore: number | null; trend: number | null; rs: number | null; cp10: number | null; backdrop: string | null;
  /* One verdict word per row, shared with the stock card it opens (deskVerdictWord in plain.ts). */
  verdict?: string;
  px?: number | null;
  /* deskBoard[].gates: the five hard gates, drawn by CheckBars in the opened card (v2). */
  gates?: GateRow[] | null;
}
export interface TeacherRow { id: string; name: string; fired: number | null }

const fmt = (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "–" : v.toLocaleString("en-IN", { maximumFractionDigits: 2 }));
const whole = (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "–" : String(Math.round(v)));
const coachName = (id: CoachId | null) => COACHES.find((c) => c.id === id)?.name ?? "–";

/** The weakest measured sub-score, if it is weak. Returned as "base: weak", "big buyers: not on the presence list" and so on. */
export function weakReasonOf(g: Graded | null): string | null {
  if (!g) return null;
  const rows: [SubKind, number | null | undefined][] = [["base", g.base], ["nature", g.nature], ["readiness", g.readiness], ["presence", g.presence]];
  const measured = rows.filter((r): r is [SubKind, number] => r[1] != null && Number.isFinite(r[1]));
  const weakest = [...measured].sort((a, b) => a[1] - b[1])[0];
  if (!weakest) return null;
  const word = subWord(weakest[0], weakest[1], g.presence_state);
  return isWeakSub(word) ? `${SUB_LABEL[weakest[0]]}: ${word}` : null;
}

export function SetupFunnel({ steps, sentence, basis }: { steps: { label: string; n: number | null; hover: string; total: number }[]; sentence: string; basis: string }) {
  return (
    <div className="su-funnel" aria-label="From the 741 names to the desk">
      <div className="su-fsteps">
        {steps.map((st, i) => (
          <div key={st.label} className="su-fstep">
            {i > 0 && <span className="su-farrow" aria-hidden="true">→</span>}
            <HoverTerm term={st.label} detail={st.hover}>
              <span className="su-fnum">{st.n ?? "–"}</span>
              <span className="su-flab">{st.label}</span>
              <i className="su-fbar" aria-hidden="true"><em style={{ width: `${st.n == null ? 0 : Math.max(2, Math.min(100, (100 * st.n) / (st.total || 1)))}%` }} /></i>
            </HoverTerm>
          </div>
        ))}
      </div>
      <p className="su-fsent">{sentence}</p>
      <p className="su-fbasis">{basis}</p>
    </div>
  );
}

/** Four sub-bars with words; a null sub-score is hatched "not measured". */
export function SubBars({ g }: { g: Graded }) {
  const rows: [SubKind, number | null | undefined][] = [["base", g.base], ["nature", g.nature], ["readiness", g.readiness], ["presence", g.presence]];
  return (
    <ul className="su-subs" aria-label="Four sub-scores">
      {rows.map(([k, v]) => {
        const na = v == null || !Number.isFinite(v);
        const word = subWord(k, v, g.presence_state);
        return (
          <li key={k} className={(na ? "is-na " : "") + (isWeakSub(word) ? "is-weak" : "")}>
            <span>{SUB_LABEL[k]}</span>
            <i aria-hidden="true"><em style={{ width: `${na ? 0 : Math.max(0, Math.min(100, (v as number) * 100))}%` }} /></i>
            <b>{word}</b>
          </li>
        );
      })}
    </ul>
  );
}

/** One desk row, collapsed: the table line for a name. Click (or Enter) expands it into the full card. */
export function DeskRow({ x, onOpen, onToggle }: { x: DeskItem; onOpen: (s: string) => void; onToggle: () => void }) {
  const g = x.graded;
  const stopTag = x.stopPct == null ? null : `(−${fmt(x.stopPct)}% below buy)`;
  return (
    <div className="su-drow" role="button" tabIndex={0} aria-expanded="false" data-sym={x.s} data-rank={x.rank ?? undefined} data-score={g ? whole(g.score_0_100) : undefined} data-verdict={x.verdict}
      onClick={onToggle} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onToggle(); } }}>
      <span className="su-dc su-dc-rk">#{x.rank}</span>
      <span className="su-dc su-dc-name"><button type="button" className="su-rname" onClick={(e) => { e.stopPropagation(); onOpen(x.s); }}>{x.s}</button>{x.verdict && <small className="su-dc-verdict">{x.verdict}</small>}</span>
      <span className="su-dc su-dc-coach">{coachName(x.coach)}</span>
      <span className="su-dc su-dc-setup">{x.typeName}</span>
      <span className="su-dc su-dc-score">
        {g ? <><i className="su-sbar" aria-hidden="true"><em style={{ width: `${Math.max(0, Math.min(100, g.score_0_100 ?? 0))}%` }} /></i><b>{whole(g.score_0_100)}/100</b></> : <span>older rules {whole(x.legacyScore)}/100</span>}
      </span>
      <span className="su-dc su-dc-num"><small>buy at</small>{`₹${fmt(x.pivot)}`}</span>
      <span className="su-dc su-dc-num"><small>wrong below</small>{`₹${fmt(x.stop)}`}{stopTag ? <em> {stopTag}</em> : null}</span>
      <span className="su-dc su-dc-num"><small>first sell</small>{`₹${fmt(x.target)}`}</span>
      <span className="su-dc su-dc-why">{g ? whyLine(g) : "scored by the older rules"}</span>
    </div>
  );
}

/** Column labels for the desk table; the two sentences that need a definition hover to it. */
export function DeskHead() {
  return (
    <div className="su-drow su-dhead" aria-hidden="true">
      <span className="su-dc">#</span>
      <span className="su-dc">name</span>
      <span className="su-dc">coach</span>
      <span className="su-dc">setup in words</span>
      <span className="su-dc"><HoverTerm term="report card" detail="A 0-to-100 score built from four sub-scores: base, mover, readiness and big buyers. Shadow: it re-orders the desk; the old pass or fail rules are in the hover of the desk title.">report card</HoverTerm></span>
      <span className="su-dc">buy at</span>
      <span className="su-dc">wrong below</span>
      <span className="su-dc">first sell</span>
      <span className="su-dc"><HoverTerm term="big buyers" detail="Following the footprints of market elephants: how many shares were actually taken home (delivery), whether orders came in huge tickets, and the average price those big buyers paid over six months. Not on the presence list = the stock is not tracked there at all.">why (one line)</HoverTerm></span>
    </div>
  );
}

export function DeskCard({ x, onOpen, onNav, onCollapse }: { x: DeskItem; onOpen: (s: string) => void; onNav: (t: string) => void; onCollapse?: () => void }) {
  const weak = weakReasonOf(x.graded);
  const notCovered = x.graded?.not_covered ?? [];
  const to = x.ep ? "ep" : x.ipo ? "ipo" : null;
  return (
    <article className={"su-cc" + (x.graded?.rescued_by_graded ? " is-rescued" : "")} data-rank={x.rank ?? undefined} data-sym={x.s} data-score={x.graded ? whole(x.graded.score_0_100) : undefined} data-verdict={x.verdict} data-weak={weak ? "true" : "false"} data-weak-reason={weak ?? undefined} aria-label={`${x.s} ${x.typeName}`}>
      <header className="su-cc-h">
        {x.rank ? <span className="su-rk">#{x.rank}</span> : null}
        <button type="button" className="su-cc-name" onClick={() => onOpen(x.s)}>{x.s}</button>
        {x.verdict && <span className="su-cc-verdict">{x.verdict}</span>}
        <span className="su-cc-type">{`${x.typeName} · ${x.state}`}</span>
        {onCollapse && <button type="button" className="su-cc-close" aria-label={`Collapse ${x.s}`} onClick={onCollapse}>▴ collapse</button>}
      </header>
      <div className="su-cc-body">
        <div className="su-levels">
          <span><small>BUY AT</small><b>{`₹${fmt(x.pivot)}`}</b></span>
          <span><small>WRONG BELOW</small><b>{`₹${fmt(x.stop)}`}</b><em>{x.stopPct == null ? "stop not set" : `${fmt(x.stopPct)}% below buy`}</em></span>
          <span><small>FIRST SELL POINT</small><b>{`₹${fmt(x.target)}`}</b></span>
        </div>
        <div className="su-cc-m">
          {x.graded ? (
            <>
              <div className="su-score"><b>{whole(x.graded.score_0_100)}</b><span>/100 report card</span></div>
              <SubBars g={x.graded} />
            </>
          ) : (
            <>
              <div className="su-score"><span>scored by the older rules</span><b>{whole(x.legacyScore)}</b><span>/100</span></div>
              <p className="su-facts">trend {x.trend ?? "–"} of 8 checks · stronger than {x.rs == null ? "–" : Math.round(x.rs)} of 100 over 3 months · {x.cp10 ?? "–"} of the last 10 sessions constructive</p>
            </>
          )}
        </div>
        <div className="su-cc-r">
          {weak && <p className="su-weak">ranked by graded score; {weak}</p>}
          {x.backdrop && <p className="su-back">{x.backdrop}</p>}
          {x.graded?.rescued_by_graded && (
            <HoverTerm term="Old rules would have missed this" detail="The graded report card scores it high enough; the older pass or fail gates did not pass it.">
              <span className="su-chip">old rules would have missed this</span>
            </HoverTerm>
          )}
          <details className="su-why">
            <summary>▸ Why</summary>
            <div className="su-why-body">
              <div><CheckBars s={x.s} rs={x.rs} gates={x.gates ?? null} /></div>
              <p>{x.typeVerdict} · {x.rr == null ? "no target on the plan" : `${fmt(x.rr)} risk-units to the first sell point`}</p>
              {x.graded && <p>Presence: {x.graded.presence_state ?? "not read"}{notCovered.length ? ` · not measured yet: ${notCovered.length} inputs` : ""}</p>}
              {notCovered.length > 0 && <p className="su-nc">{notCovered.map((k) => k.replace(/_/g, " ")).join(", ")}</p>}
              <PiNote s={x.s} />
              <ChartNote s={x.s} />
              {to && <span className="su-link" role="button" tabIndex={0} onClick={() => onNav(to)} onKeyDown={(e) => { if (e.key === "Enter") onNav(to); }}>{to === "ep" ? "EP tab →" : "IPO tab →"}</span>}
            </div>
          </details>
        </div>
      </div>
    </article>
  );
}

/** One coach cell of the band under the desk. Zero on the desk still shows the fired counts, in one line. */
export function CoachBand({ name, edge, verdict, onDesk, teacherRows, session }: {
  name: string; edge: string; verdict: string; onDesk: number; teacherRows: TeacherRow[]; session: string;
}) {
  return (
    <section className="su-bcell" aria-label={`${name} coach`}>
      <header><b>{name}</b> <span className="su-bedge">{edge}</span></header>
      <em className="su-bv">{verdict}</em>
      <p className="su-bn">{`on the desk: ${onDesk}${onDesk === 0 ? " · none on the desk tonight" : ""}`}</p>
      <p className="su-bf">{teacherRows.length ? `fired on ${session}: ${teacherRows.map((r) => `${r.name} ${r.fired == null ? "not in the run" : r.fired}`).join(" · ")}` : "no teacher checks listed"}</p>
    </section>
  );
}
