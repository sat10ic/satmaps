/* STOCK CARD hero (UX stock-card brief, 8 Nov, rounds 1-2): when a stock card is opened from a SETUPS desk row, the report card that ranked the row leads.
   The numbers and the verdict word are the row's own (passed in as `card`); this component never recomputes them. */
import "./StockCardHero.css";
import { subWord, SUB_LABEL, isWeakSub, rankBasisWords, explainer, oldEdgeScoreLine, type SubKind } from "@/lib/plain";
import { useThemeTellsMap, themeStateOf } from "@/lib/edges";
import type { Check } from "./EdgeDrawer";

export interface CardHero {
  score: number | null;
  verdict: string;
  rank: number | null;
  parts: Partial<Record<SubKind, number | null>> & { presence_state?: string } | null;
  levels?: { px: number | null; pivot: number | null; stop: number | null } | null;
  /* one explainer line for the card face (round 2 item 5); the hover carries the rest */
  why?: string;
  whyHover?: string;
  /* CARDS v2: first sell point and reward:risk of the row's plan, and the row's backdrop sentence (L0-L7) */
  target?: number | null;
  rr?: number | null;
  backdrop?: string | null;
}

const whole = (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "–" : String(Math.round(v)));
const inr = (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "–" : v.toLocaleString("en-IN", { maximumFractionDigits: 0 }));

/* round 2 item 4: the distance to the buy point as a sentence with the number, from the row's own price, pivot and stop */
export function nearSentence(l: { px: number | null; pivot: number | null; stop: number | null } | null | undefined): string | null {
  if (!l || l.px == null || l.pivot == null || !l.pivot) return null;
  const d = ((l.px - l.pivot) / l.pivot) * 100;
  const side = d < 0 ? "below" : "above";
  return `${Math.abs(d).toFixed(1)}% ${side} the buy point (₹${inr(l.pivot)})${l.stop != null ? ` · stop ₹${inr(l.stop)}` : ""}`;
}

export function ReportCardHero({ card }: { card: CardHero }) {
  const parts = card.parts;
  const rows: [SubKind, number | null | undefined][] = [["base", parts?.base], ["nature", parts?.nature], ["readiness", parts?.readiness], ["presence", parts?.presence]];
  const score = card.score;
  const near = nearSentence(card.levels);
  return (
    <section className="sc-hero" aria-label="Report card" data-card-score={score == null ? undefined : whole(score)} data-card-verdict={card.verdict} data-card-rank={card.rank ?? undefined}>
      <div className="sc-hero-top">
        {score == null
          ? <span className="sc-hero-none">report card not computed for this name yet</span>
          : <><b title={explainer("graded")}>{whole(score)}</b><span>/100 report card</span></>}
        <em className="sc-hero-verdict">{card.verdict}</em>
      </div>
      {near && <p className="sc-hero-near" data-card-near={near}>{near}</p>}
      {parts && (
        <ul className="sc-hero-subs" aria-label="Four sub-scores">
          {rows.map(([k, v]) => {
            const na = v == null || !Number.isFinite(v);
            const word = subWord(k, v as number, parts.presence_state);
            return (
              <li key={k} className={(na ? "is-na " : "") + (isWeakSub(word) ? "is-weak" : "")}>
                <span>{SUB_LABEL[k]}</span>
                <i aria-hidden="true"><em style={{ width: `${na ? 0 : Math.max(0, Math.min(100, (v as number) * 100))}%` }} /></i>
                <b>{word}</b>
              </li>
            );
          })}
        </ul>
      )}
      <p className="sc-hero-rank">{card.rank != null ? `Desk #${card.rank} · ${rankBasisWords(score != null)}` : rankBasisWords(score != null)}</p>
      {card.why && <p className="sc-why" title={card.whyHover}>{card.why}</p>}
    </section>
  );
}

/* round 2 item 2: the five old tiles leave the face; the ticks sit on the retired score line, each tick's hover is its tile text */
export function OldScoreLine({ passes, checks }: { passes: number; checks: Check[] }) {
  return (
    <p className="sc-old">
      {oldEdgeScoreLine(passes)}{" "}
      <span className="sc-ticks" aria-label="Five older signals">
        {checks.map(([name, ok, text], i) => <i key={i} className={"sc-tick" + (ok ? " is-on" : "")} title={`${name}: ${text}`} />)}
      </span>
    </p>
  );
}

/* round 2 item 3: a candidate not yet bought gets one context line about its group; the exit sentence goes to the hover */
export function ContextTheme({ sym, theme }: { sym: string; theme: string | undefined }) {
  const TT = useThemeTellsMap();
  const th = themeStateOf(TT, theme, sym);
  if (!th) return null;
  const word = th.word.toLowerCase();
  const verb = word.startsWith("too few") ? "has" : "is";
  return <p className="sc-context" title={`Exit: ${th.exit}. ${th.tip}`}>{`Its group (${th.name}) ${verb} ${word}`}</p>;
}

/* THEME card hero (UX stock-card brief, 8 Nov): the theme's own rank and share bars lead; the five-signal score is secondary. */
export function ThemeCardHero({ rank, uni, climb, sharePct, nA, nD, passes, total, name }: { rank: number | null; uni: number; climb: number; sharePct: number; nA: number; nD: number; passes: number; total: number; name: string }) {
  const clamp = (v: number) => Math.max(0, Math.min(100, v));
  return (
    <section className="sc-hero sc-hero-theme" aria-label="Theme rank" data-card-rank={rank ?? undefined} data-card-name={name}>
      <div className="sc-hero-top">
        {rank == null ? <span className="sc-hero-none">rank not computed for this group yet</span> : <><b>#{rank}</b><span>of {uni} in the list you opened from</span></>}
        <em className="sc-hero-verdict">{`climbed ${climb >= 0 ? "" : "down "}${Math.abs(climb)} places in 20 sessions`}</em>
      </div>
      <ul className="sc-hero-subs" aria-label="Theme shares">
        <li><span>members above their 50-day average</span><i aria-hidden="true"><em style={{ width: `${clamp(sharePct)}%` }} /></i><b>{`${Math.round(sharePct)}%`}</b></li>
        <li><span>strong-close surges vs weak</span><i aria-hidden="true"><em style={{ width: `${nA + nD > 0 ? clamp((100 * nA) / (nA + nD)) : 0}%` }} /></i><b>{`${nA} strong · ${nD} weak`}</b></li>
      </ul>
      <p className="sc-old">{oldEdgeScoreLine(passes, total)}</p>
    </section>
  );
}
