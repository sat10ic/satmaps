/* Evidence lines (14 Nov 2026): what the replay found about the thing a card shows, in one plain line under the card's sub-line.
   Every word and number comes from findings.json (web/tools/build_findings.py, generated from the two audited studies and the
   forward paper ledgers); nothing is typed here. A missing finding renders nothing. Colour role by verdict: teal = shown to make
   money, grey = beats a random stock but not shown to make money (and plain descriptions), amber = no advantage shown.
   data-finding / data-verdict / data-numbers / data-window carry the values for the verifiers. */
import { useEffect, useState } from "react";
import "./finding.css";

export type Verdict = "shown to make money" | "beats a random stock; not shown to make money" | "no advantage shown" | "not_measured";
export interface FindingDoc {
  id: string; study: string; window: string; as_of: string; headline: string; short?: string; note?: string; verdict: Verdict; caveat?: string; kind?: string;
  numbers: Record<string, number | string | null | string[] | number[] | boolean>; stats?: Record<string, { q: string | null; q_line: number; q_note: string; n: string | null; unit: string; n_eff: number | null; n_eff_note: string; too_few: boolean }>; name?: string; state?: string; type?: string; names?: Record<string, string>; lanes?: Record<string, string>; defs?: Record<string, string>; ladder?: number[];
}
export interface FindingsFile {
  _meta: { sentence: string; cost_pct?: number; sign_chart?: { label: string; finding: string; lift: string; share?: string; days?: string; compression?: boolean }[]; verdicts: string[]; windows: Record<string, string>; sessions: Record<string, string>; lab_title: string; lab_title_numbers: Record<string, number>; lab_sub?: string; stat_rule?: { q_line: number; n_eff_min: number; explainer: string; n_eff_note: string };
    tonight_state: { value: string | null; session: string; measure: string } };
  findings: Record<string, FindingDoc>;
}

let cache: Promise<FindingsFile | null> | null = null;
const load = () => (cache ??= fetch("/data/findings.json").then((r) => (r.ok && !(r.headers.get("content-type") ?? "").includes("text/html") ? (r.json() as Promise<FindingsFile>) : null)).catch(() => null));
/** findings.json, fetched once per page load and shared by every evidence line */
export function useFindings(): FindingsFile | null | undefined {
  const [v, setV] = useState<FindingsFile | null | undefined>(undefined);
  useEffect(() => { let live = true; void load().then((j) => { if (live) setV(j); }); return () => { live = false; }; }, []);
  return v;
}

/** the short verdict word on the face (owner: "tool screens = verdict word + plain sentence"); descriptive findings carry none */
export const VERDICT_WORD: Record<Verdict, string | null> = { "shown to make money": "Made money", "beats a random stock; not shown to make money": "Beats random only", "no advantage shown": "No advantage", not_measured: null };
export const toneOf = (v: Verdict | undefined) => (v === "shown to make money" ? "teal" : v === "no advantage shown" ? "amber" : "grey");
/** where the line's evidence comes from: a replay of history, or the forward paper ledger, or tonight's lists */
export const whereOf = (f: FindingDoc) => (f.kind === "paper" ? "forward paper" : f.kind === "tonight" ? "tonight's lists" : "replay");
const MINUS = "−";
export const dayW = (iso?: string | null) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
export const sgn = (v: number, d = 2) => { const s = Math.abs(v).toFixed(d); return `${v < 0 && Number(s) !== 0 ? MINUS : "+"}${s}`; };

function LabLink() {
  return <a className="cl-fnd-a" href="#lab" data-share="label" title="LAB holds the studies behind this line">see LAB</a>;
}

/** one evidence line: verdict dot, the verdict word, the finding's short sentence (at most 110 characters) and "see LAB". The full sentence, the
    verdict phrase, the window and the caveat sit in the hover (title) and in data-*; LAB carries them on its face.
    `mode="note"` prints the finding's note (a page-head line) instead of its short sentence. */
export function Finding({ id, mode = "line", lead, share }: { id: string; mode?: "line" | "note"; lead?: string; share?: boolean }) {
  const F = useFindings(), f = F?.findings?.[id];
  if (!f) return null;
  const text = mode === "note" ? f.note : f.short ?? f.headline;
  if (!text) return null;
  const tone = toneOf(f.verdict);
  const hover = [f.verdict !== "not_measured" ? `Replay verdict: ${f.verdict}.` : "", f.headline, f.caveat, `${whereOf(f)}: ${f.study}, ${f.window}.`, F?._meta?.sentence].filter(Boolean).join(" ");
  return (
    <p className={`cl-fnd is-${tone}${mode === "note" ? " is-note" : ""}`} data-finding={id} data-mode={mode} data-verdict={f.verdict} data-tone={tone} data-window={f.window} data-as-of={f.as_of}
      data-numbers={JSON.stringify(f.numbers)} title={hover}>
      <i className="cl-fnd-dot" aria-hidden="true" />
      {VERDICT_WORD[f.verdict] && <b className="cl-fnd-v" data-verdict-word="1" data-share="label">{VERDICT_WORD[f.verdict]}: </b>}
      {lead && <b className="cl-fnd-l">{lead} </b>}
      <span className="cl-fnd-h" data-share={share ? "label" : undefined}>{text}</span>
      <span className="cl-fnd-w" data-share="label"> · </span>
      <LabLink />
    </p>);
}

/** the three market-state cells of one stock type, side by side, by the study's own market measure; tonight's state (by that
    measure, read from the forward ledger) outlined. Used where a screen's own mood words are a different measure. */
export function FindingTrio({ type, el }: { type: string; el?: string }) {
  const F = useFindings();
  const ids = ["rising", "choppy", "falling"].map((s) => `type_${type}_${s}`), fs = ids.map((k) => F?.findings?.[k]).filter(Boolean) as FindingDoc[];
  if (!F || fs.length !== 3) return null;
  const now = F._meta.tonight_state?.value ?? null, f0 = fs[0]!;
  return (
    <div className="cl-ftrio" data-el={el} data-finding-trio={type} data-window={f0.window} data-now={now ?? ""} title={`${f0.caveat ?? ""} Replay, ${f0.window}. ${F._meta.sentence}`}>
      <p className="cl-ftrio-h" title={`${f0.caveat ?? ""} Replay, ${f0.window}.`}><span className="cl-fnd-h">{f0.name}, by the study's own market measure{now ? ` (${now} on ${dayW(F._meta.tonight_state.session)})` : ""}</span>
        <span className="cl-fnd-w" data-share="label"> · </span><LabLink /></p>
      <div className="cl-ftrio-c">
        {fs.map((f) => { const tone = toneOf(f.verdict), net = f.numbers.net_per_trade as number, tr = f.numbers.trades as number, ex = f.numbers.excess_per_day as number;
          return (
            <span key={f.id} className={`cl-ftrio-cell is-${tone}${f.state === now ? " is-now" : ""}`} data-finding={f.id} data-verdict={f.verdict} data-tone={tone} data-window={f.window} data-numbers={JSON.stringify(f.numbers)} title={f.headline}>
              <b data-share="label">{f.state} market{f.state === now ? ` · ${dayW(F._meta.tonight_state.session)}` : ""}</b>
              <span className="cl-fnd-v" data-share="label"><i className="cl-fnd-dot" aria-hidden="true" />{f.verdict}</span>
              <span className="cl-ftrio-n" data-share="label">{sgn(net)} per ₹1 risked a trade over {tr.toLocaleString("en-IN")} trades; {sgn(ex)} a day against a random stock</span>
            </span>); })}
      </div>
    </div>);
}

/** a short qualifier for a tile whose claim ("works", "edge") comes from an older study file, not the replay studies in LAB */
export function OlderStudy({ onLab }: { onLab?: boolean }) {
  return <span className="cl-old" data-older-study="1" data-share="label">{onLab ? "older study file, not the replays above" : <>older study file, not the replay · <a className="cl-fnd-a" href="#lab">see LAB</a></>}</span>;
}
