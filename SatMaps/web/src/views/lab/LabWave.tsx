/* LAB, the 16 Nov 2026 wave: the studies done since the last LAB update, drawn in the house LAB style (visual first), and the statistics
   stamps every LAB study row carries (STAT_BH_FDR_Q, STAT_NEFF_INSUFFICIENT_N). Every value comes from findings.json (web/tools/build_findings.py,
   each number traced by key path, web/tools/test_build_findings.py); nothing is typed here. Drawn values carry data-finding / data-key / data-v
   (and data-lo-key / data-hi-key for a range) so verify_findings.cjs can read each one back against findings.json.
   Cards: riding the wave · strong stock, strong group · the tool's own signals · the first-entry trap · the market-state table. Every one of
   these studies is exploratory: no card says more than "exploratory" / "unproven in this window, not rejected". */
import { useState, type ReactNode } from "react";
import { Card } from "@/views/desk/DeskClean";
import type { FindingDoc, FindingsFile } from "@/views/clean/Finding";
import "./lab-wave.css";

type F = FindingDoc | undefined;
const nv = (f: F, k: string): number | null => { const v = f?.numbers?.[k]; return typeof v === "number" && Number.isFinite(v) ? v : null; };
const sv = (f: F, k: string): string => { const v = f?.numbers?.[k]; return typeof v === "string" ? v : ""; };
const sg = (v: number | null, d = 2) => (v == null ? "–" : `${v < 0 && Number(Math.abs(v).toFixed(d)) !== 0 ? "−" : "+"}${Math.abs(v).toFixed(d)}`);
const fmtN = (n: number) => n.toLocaleString("en-IN");
/** half-up at 3 decimals, as build_findings.py's sgh prints the 16 Nov corrections (a stored 0.0445 is +0.045) */
const sgh = (v: number | null) => (v == null ? "–" : sg(Math.sign(v) * (Math.round(Math.abs(v) * 1000 + 1e-7) / 1000), 3));
const clamp = (v: number, [a, b]: [number, number]) => ((Math.max(a, Math.min(b, v)) - a) / (b - a)) * 100;
const pct = (v: number | null, d = 1) => (v == null ? "–" : `${v.toFixed(d)}%`);
const day = (iso?: string | null) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };

/* ---- the statistics stamp: the study's own q against 0.10 (or "not corrected"), and the count with its unit. Where the study stores the
   per-evening series (stats.<k>.effective, 57 rows of studies 1 and 2), the pill prints the effective sample in evenings and "not enough to judge"
   follows it; elsewhere the count is labelled "(raw count)", never an effective sample (hover says why); under 30: too few to judge ---- */
export interface StatDoc { q: string | null; q_line: number; q_note: string; n: string | null; unit: string; n_eff: number | null; n_eff_note: string; too_few: boolean; effective?: Effective }
/** the real effective sample where the study stores the per-evening series (16 Nov 2026, build_series_sidecars.py; stats.<k>.effective) */
export interface Effective { n_eff: number; rho: number; n_evenings: number; too_few: boolean; note: string }
const effN = (e: Effective) => Math.round(e.n_eff);
const fewOf = (s: StatDoc) => (s.effective ? s.effective.too_few : s.too_few);
/** the count part of a pill: "142 trades · effective sample 124 evenings" where an effective sample exists, else "142 trades (raw count)" */
const countWords = (n: number, s: StatDoc) => (s.effective ? `${fmtN(n)} ${s.unit} · effective sample ${effN(s.effective)} evenings` : `${fmtN(n)} ${s.unit} (raw count)`) + (fewOf(s) ? ": not enough to judge" : "");
const qWord = (q: number | null, line: number) => (q == null ? "not corrected" : `q ${q < 0.01 ? q.toFixed(3) : q.toFixed(2)} ${q <= line ? "≤" : ">"} 0.10`);
const qTip = (q: number | null, note: string) => (q == null ? `${note}.` : `Many-tests q ${q}: ${q <= 0.1 ? "at or under" : "over"} the 0.10 line (Benjamini-Hochberg, inside the study's own family of tests).`);
const effTip = (n: number, unit: string, e: Effective) => `${fmtN(n)} ${unit}; effective sample ${effN(e)} of ${fmtN(e.n_evenings)} evenings (evenings that move together counted once; lag-1 correlation ${e.rho.toFixed(2)})${e.too_few ? ": under 30, not enough to judge" : ""}. ${e.note}.`;
const nTip = (n: number, unit: string, note: string) => `${fmtN(n)} ${unit}, a raw count${n < 30 ? " (under 30: too few to judge)" : ""}. Effective sample not yet computed: ${note}.`;
export function Stamp({ f, k = "main" }: { f: F; k?: string }) {
  const s = (f as (FindingDoc & { stats?: Record<string, StatDoc> }) | undefined)?.stats?.[k];
  if (!f || !s) return null;
  const q = s.q ? nv(f, s.q) : null, n = s.n ? nv(f, s.n) : null, pass = q != null && q <= s.q_line;
  return (
    <span className="lw-st" data-stamp={k} data-finding-stamp={f.id} data-q={q ?? ""} data-q-key={s.q ?? ""} data-n={n ?? ""} data-n-key={s.n ?? ""} data-unit={s.unit} data-too-few={fewOf(s) ? "1" : ""} data-neff={s.effective ? s.effective.n_eff : ""}>
      <em className={`lw-pill is-${q == null ? "none" : pass ? "pass" : "fail"}${fewOf(s) ? " is-few" : ""}`} data-share="label" title={[qTip(q, s.q_note), n != null ? (s.effective ? effTip(n, s.unit, s.effective) : nTip(n, s.unit, s.n_eff_note)) : ""].join(" ")}>
        <span className="lw-q">{qWord(q, s.q_line)}</span>{n != null && <span className="lw-n"> · {countWords(n, s)}</span>}
      </em>
    </span>);
}
/** one pill for a paired row (two results drawn together): both counts, and one q when both carry the same */
export function StampPair({ f, a, b }: { f: F; a: string; b: string }) {
  const S = (f as (FindingDoc & { stats?: Record<string, StatDoc> }) | undefined)?.stats, sa = S?.[a], sb = S?.[b];
  if (!f || !sa || !sb) return null;
  const qa = sa.q ? nv(f, sa.q) : null, qb = sb.q ? nv(f, sb.q) : null, na = sa.n ? nv(f, sa.n) : null, nb = sb.n ? nv(f, sb.n) : null, few = fewOf(sa) || fewOf(sb);
  const both = !!(sa.effective && sb.effective);
  const qt = qa === qb ? qWord(qa, sa.q_line) : `${qWord(qa, sa.q_line)} / ${qWord(qb, sb.q_line)}`;
  return (
    <span className="lw-st" data-stamp={`${a}|${b}`} data-finding-stamp={f.id} data-q={`${qa ?? ""}|${qb ?? ""}`} data-q-key={`${sa.q ?? ""}|${sb.q ?? ""}`} data-n={`${na ?? ""}|${nb ?? ""}`} data-n-key={`${sa.n ?? ""}|${sb.n ?? ""}`} data-unit={sa.unit} data-too-few={few ? "1" : ""} data-neff={`${sa.effective?.n_eff ?? ""}|${sb.effective?.n_eff ?? ""}`}>
      <em className={`lw-pill is-${qa == null && qb == null ? "none" : (qa ?? 1) <= sa.q_line || (qb ?? 1) <= sb.q_line ? "pass" : "fail"}${few ? " is-few" : ""}`} data-share="label" title={[qTip(qa, sa.q_note), na != null ? nTip(na, sa.unit, sa.n_eff_note) : "", qb !== qa ? qTip(qb, sb.q_note) : "", nb != null ? nTip(nb, sb.unit, sb.n_eff_note) : ""].filter(Boolean).join(" ")}>
        <span className="lw-q">{qt}</span>{na != null && nb != null && <span className="lw-n"> · {fmtN(na)} / {fmtN(nb)} {sa.unit}{both ? ` · effective sample ${effN(sa.effective!)} / ${effN(sb.effective!)} evenings` : sa.effective || sb.effective ? ` · effective sample ${sa.effective ? effN(sa.effective) : "raw count"} / ${sb.effective ? effN(sb.effective) : "raw count"}` : " (raw count)"}{few ? ": not enough to judge" : ""}</span>}
      </em>
    </span>);
}
/** the same stamp for an older study row (lab_provenance.json): no q in that payload, only a case count */
export function StampRaw({ n, unit = "cases" }: { n: number | null; unit?: string }) {
  return (
    <span className="lw-st" data-stamp="older" data-q="" data-n={n ?? ""} data-unit={unit} data-too-few={n != null && n < 30 ? "1" : ""}>
      <em className={`lw-pill is-none${n != null && n < 30 ? " is-few" : ""}`} data-share="label" title={`Not corrected: this payload carries no many-tests q for the study.${n != null ? ` ${fmtN(n)} ${unit}, a raw count; effective sample not yet computed: the stored result keeps no per-evening series.` : ""}`}>
        <span className="lw-q">not corrected</span>{n != null && <span className="lw-n"> · {fmtN(n)} {unit} (raw count){n < 30 ? ": not enough to judge" : ""}</span>}
      </em>
    </span>);
}

function WSub({ f, q, kind = "replay" }: { f: F; q: string; kind?: string }) { return <>{q} · <span data-share="label">{kind}, {f?.window ?? "window not read"}</span></>; }
/** "what this does not show": the first sentence on the face, the whole caveat in the hover */
function WNot({ f, more }: { f: F; more?: string }) {
  const c = [f?.caveat, more].filter(Boolean).join(" ");
  if (!c) return null;
  const first = (/^.*?\.(\s|$)/.exec(c)?.[0] ?? c).trim();
  return <p className="lc-fnot" data-el="LC-F-NOT" title={c}><b data-share="label">What this does not show:</b> {first}</p>;
}
const Leg = ({ items }: { items: [string, ReactNode][] }) => <p className="dc-legend lw-leg">{items.map(([c, w], i) => <span key={i}><i className={c} />{w}</span>)}</p>;
/** the secondary blocks of a card (text budget: a face holds the headline drawing and the one-line answer, 180 visible words or fewer);
   rendered into the DOM only once opened, so every value still carries its data-* for the verifiers after the click */
function More({ el, what, children }: { el: string; what: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="lw-more" data-el={el} data-more={open ? "open" : "closed"}>
      <button type="button" className="lw-more-b" aria-expanded={open} onClick={() => setOpen((o) => !o)}>{open ? "Less" : `More: ${what}`}</button>
      {open && <div className="lw-more-c">{children}</div>}
    </div>);
}

/** two results on one row: name, two stacked bars (first grey, second ink), both values; one pair stamp */
function PairBar({ f, a, b, sa, sb, D, label, fmt }: { f: F; a: string; b: string; sa: string; sb: string; D: [number, number]; label: ReactNode; fmt: (v: number | null) => string }) {
  const va = nv(f, a), vb = nv(f, b), z = clamp(0, D), P = (x: number) => clamp(x, D);
  return (
    <div className="lw-bar lw-pr" data-finding={f?.id} data-key={a} data-v={va ?? ""} data-key2={b} data-v2={vb ?? ""} title={f?.headline}>
      <span className="lw-bl"><span data-share="label">{label}</span><StampPair f={f} a={sa} b={sb} /></span>
      <span className="lw-prt"><i className="lw-b0" style={{ left: `${z}%` }} />
        {va != null && <i className="lw-bf is-a" style={{ left: `${Math.min(z, P(va))}%`, width: `${Math.abs(P(va) - z)}%` }} />}
        {vb != null && <i className="lw-bf is-b" style={{ left: `${Math.min(z, P(vb))}%`, width: `${Math.abs(P(vb) - z)}%` }} />}</span>
      <b className="lw-bv lw-prv"><span>{fmt(va)}</span><span className="is-b">{fmt(vb)}</span></b>
    </div>);
}
/** a horizontal bar from a base (0 or 1x) to the value, a thin range line, base marked; value carried for the verifier */
function Bar({ f, k, lo, hi, D, base = 0, tone = "grey", log = false, label, val, st, cls }: { f: F; k: string; lo?: string; hi?: string; D: [number, number]; base?: number; tone?: string; log?: boolean; label: ReactNode; val?: string; st?: string; cls?: string }) {
  const v = nv(f, k), l = lo ? nv(f, lo) : null, h = hi ? nv(f, hi) : null;
  const P = (x: number) => (log ? clamp(Math.log(x), [Math.log(D[0]), Math.log(D[1])]) : clamp(x, D)), z = P(base);
  return (
    <div className={`lw-bar ${cls ?? ""}`} data-finding={f?.id} data-key={k} data-v={v ?? ""} data-lo-key={lo ?? ""} data-hi-key={hi ?? ""} data-lo={l ?? ""} data-hi={h ?? ""} title={f?.headline}>
      <span className="lw-bl"><span data-share="label">{label}</span>{st && <Stamp f={f} k={st} />}</span>
      <span className={`lw-bt is-${tone}`}>
        <i className="lw-b0" style={{ left: `${z}%` }} />
        {v != null && <i className="lw-bf" style={{ left: `${Math.min(z, P(v))}%`, width: `${Math.abs(P(v) - z)}%` }} />}
        {l != null && h != null && <i className="lw-br" style={{ left: `${P(l)}%`, width: `${Math.max(0.5, P(h) - P(l))}%` }} />}
      </span>
      <b className="lw-bv">{val ?? (v == null ? "–" : log ? `${v.toFixed(2)}x` : sg(v))}</b>
    </div>);
}
function Ticks({ D, ticks, fmt, log = false, unit }: { D: [number, number]; ticks: number[]; fmt: (t: number) => string; log?: boolean; unit: string }) {
  const P = (x: number) => (log ? clamp(Math.log(x), [Math.log(D[0]), Math.log(D[1])]) : clamp(x, D));
  return <div className="lw-bar lw-ticks" aria-hidden="true"><span className="lw-bl" data-share="label">{unit}</span><span className="lw-tk">{ticks.map((t) => <em key={t} style={{ left: `${P(t)}%` }}>{fmt(t)}</em>)}</span><b /></div>;
}

/* ---- (a) riding the wave ---- */
const POOL: [string, string][] = [["C3R", "History of big moves"], ["OWNER_COMBO", "Your combination"], ["MOTION_20", "Up 20% in five sessions"], ["DAY_TWO", "Day two of a big move"], ["JUST_EXPLODED", "Exploded 2 to 5 sessions ago"], ["ALL_VOLATILE", "Any very volatile stock"]];
function Split({ f, k, n, st, label, a, b, tone }: { f: F; k: string; n: string; st: string; label: string; a: string; b: string; tone: string }) {
  const v = nv(f, k) ?? 0;
  return (
    <div className="lw-split" data-finding={f?.id} data-key={k} data-v={nv(f, k) ?? ""} title={f?.headline}>
      <p className="lw-split-h"><b>{fmtN(nv(f, n) ?? 0)}</b> {label}<Stamp f={f} k={st} /></p>
      <span className="lw-split-b"><i className="is-a" style={{ width: `${v}%` }}><em>{pct(v)}</em></i><i className={`is-b is-${tone}`} style={{ width: `${100 - v}%` }} /></span>
      <span className="lw-split-l"><span>{a}</span><span>{b}</span></span>
    </div>);
}
export function WaveCard({ G }: { G: (id: string) => F }) {
  const po = G("wave_path_order"), pb = G("wave_pullback"), pt = G("wave_patience"), wt = G("wave_wide_trail"), rc = G("wave_recipes"), nl = G("wave_newly_liquid");
  const dec = ["p10", "p20", "p30", "p40", "p50", "p60", "p70", "p80", "p90"], DD: [number, number] = [-20, 0];
  const vals = POOL.flatMap(([p]) => ["top_net_pct", "ref_net_pct", "top_without_top5_pct", "ref_without_top5_pct"].map((x) => nv(rc, `${p}.${x}`) ?? 0));
  const RD: [number, number] = [Math.floor(Math.min(-2, ...vals)) - 1, Math.ceil(Math.max(2, ...vals)) + 1];
  const P = (x: number) => clamp(x, RD);
  /* one pool of the recipe grid: best-ranked against the usual exit, % of the entry a trade, tick = without the five best stocks (one scale for all six) */
  const gridPool = ([p, w]: [string, string]) => (
    <div key={p} className="lw-gr" data-pool={p} title={`${p}: best-ranked ${sv(rc, `${p}.top`)}, reference ${sv(rc, "reference")}. ${rc?.caveat ?? ""}`}>
      <span className="lw-gn" data-wide-top3={(sv(wt, `${p}.rank1`) + sv(wt, `${p}.rank2`) + sv(wt, `${p}.rank3`)).match(/X[34]/) ? "1" : ""}><span data-share="label">{w}</span><StampPair f={rc} a={`${p}.top`} b={`${p}.ref`} /></span>
      {(["top", "ref"] as const).map((t) => { const v = nv(rc, `${p}.${t}_net_pct`), x = nv(rc, `${p}.${t}_without_top5_pct`), z = P(0); return (
        <div key={t} className={`lw-gb is-${t}`} data-finding={rc?.id} data-key={`${p}.${t}_net_pct`} data-v={v ?? ""} data-tick-key={`${p}.${t}_without_top5_pct`} data-tick={x ?? ""}>
          <span className="lw-gw" data-share="label">{t === "top" ? "best-ranked" : "usual exit"}</span>
          <span className="lw-gt"><i className="lw-b0" style={{ left: `${z}%` }} />{v != null && <i className={`lw-bf ${v < 0 ? "is-neg" : ""}`} style={{ left: `${Math.min(z, P(v))}%`, width: `${Math.abs(P(v) - z)}%` }} />}{x != null && <i className="lw-tick" style={{ left: `${P(x)}%` }} title={`without the five best stocks: ${sg(x)}%`} />}</span>
          <b className="lw-bv">{sg(v)}%</b>
        </div>); })}
    </div>);
  return (
    <Card el="LC-F-WAVE" span="is-12" src={["findings.json"]}
      title={`Riding the wave: ${nv(rc, "cells_q_le_010") ?? "–"} of ${fmtN(nv(rc, "cells_tested") ?? 0)} exit recipes survive the many-tests check, and only ${pct(nv(po, "c3r_fallers_first_up10_pct"))} of the big falls had first risen 10%`}
      sub={<WSub f={rc} q="Exit recipes in the volatile pools · exploratory" />}>
      <div className="lw-3" data-el="LC-F-WAVE-PANELS">
        <div className="lw-p" data-el="LC-F-WAVE-PATH">
          <h3 className="lc-h3">Which came first?</h3>
          <Split f={po} k="c3r_fallers_first_up10_pct" n="c3r_fallers" st="fallers" label="falls of 15% or more" a="first rose 10%" b="never worked" tone="amber" />
          <Split f={po} k="c3r_winners_first_down10_pct" n="c3r_winners" st="winners" label="gains of 20% or more" a="first fell 10%" b="went straight up" tone="teal" />
        </div>
        <div className="lw-p lw-span2">
          <h3 className="lc-h3">Best-ranked recipe against the usual exit, % of the entry a trade · tick = without the five best stocks</h3>
          <div className="lw-grid is-2" data-el="LC-F-WAVE-GRID">{POOL.slice(0, 2).map(gridPool)}</div>
        </div>
      </div>
      <More el="LC-F-WAVE-MORE" what="the dip, patience, newly-liquid entries, four more pools">
        <div className="lw-3">
          <div className="lw-p" data-el="LC-F-WAVE-DIP">
            <h3 className="lc-h3">The dip a rider sits through</h3>
            <div className="lw-dec" data-finding={pb?.id} data-key="close_p50" data-v={nv(pb, "close_p50") ?? ""} title={pb?.headline}>
              <span className="lw-dec-t">{dec.map((d) => { const v = nv(pb, `close_${d}`); return v == null ? null : <i key={d} className={d === "p50" ? "is-mid" : d === "p10" ? "is-deep" : ""} data-dec={d} data-v={v} style={{ left: `${clamp(v, DD)}%` }} title={`${d}: ${v.toFixed(1)}%`} />; })}</span>
              <span className="lw-dec-a"><em style={{ left: "0%" }}>−20%</em><em style={{ left: "50%" }}>−10%</em><em style={{ left: "100%" }}>0</em></span>
              <p className="lw-dec-l">one tick per tenth of the {nv(pb, "big_winners")} big winners: <b>{sg(nv(pb, "close_p50"), 1)}%</b> median, <b>{sg(nv(pb, "close_p10"), 1)}%</b> one in ten<Stamp f={pb} k="main" /></p>
            </div>
            <Bar f={pt} k="winners_under3_after10_pct" D={[0, 100]} label="+20% winners still under +3% after 10 sessions" val={pct(nv(pt, "winners_under3_after10_pct"))} st="main" cls="is-pct" />
          </div>
          <div className="lw-p" data-el="LC-F-WAVE-NL">
            <h3 className="lc-h3">Without newly-liquid entries</h3>
            <p className="lw-mini" data-share="label">History of big moves, per ₹1 risked a trade: all entries, then without them</p>
            {([["ref", "Usual exit"], ["wide", "Wide trail"]] as [string, string][]).map(([t, w]) => (
              <PairBar key={t} f={nl} a={`c3r_${t}_with`} b={`c3r_${t}_without`} sa={`${t}_with`} sb={`${t}_without`} D={[-0.3, 0.4]} label={w} fmt={sgh} />))}
            <Ticks D={[-0.3, 0.4]} ticks={[-0.2, 0, 0.2, 0.4]} fmt={(t) => (t === 0 ? "0" : sg(t, 1))} unit="per ₹1 risked" />
          </div>
          <div className="lw-p">
            <h3 className="lc-h3">The wide trail</h3>
            <p className="lw-say" data-el="LC-F-WAVE-WIDE" title={wt?.headline}>{wt?.short}<Stamp f={wt} k="main" /></p>
          </div>
        </div>
        <h3 className="lc-h3">The other four pools, same scale</h3>
        <div className="lw-grid" data-el="LC-F-WAVE-GRID-MORE">{POOL.slice(2).map(gridPool)}</div>
        <Leg items={[["lw-k is-top", "best-ranked of many (luck expected)"], ["lw-k is-ref", "the usual exit"], ["lw-k is-tick", "without the five best stocks"]]} />
      </More>
      <WNot f={wt} more={[rc?.caveat, nl?.headline].filter(Boolean).join(" ")} />
    </Card>);
}

/* ---- (b) strong stock, strong group ---- */
export function GroupCard({ G }: { G: (id: string) => F }) {
  const lf = G("rs_like_for_like"), pl = G("rs_placebo"), ps = G("rs_persistence");
  const cell = (c: string, w: string) => { const v = nv(lf, `${c}.lift`), t = v == null ? 0 : Math.max(-1, Math.min(1, (v - 1) / 0.15)); return (
    <div className={`lw-hc ${t > 0 ? "is-up" : "is-dn"}`} style={{ ["--a" as string]: Math.abs(t).toFixed(2) }} data-finding={lf?.id} data-key={`${c}.lift`} data-v={v ?? ""} data-lo-key={`${c}.lo`} data-hi-key={`${c}.hi`} data-lo={nv(lf, `${c}.lo`) ?? ""} data-hi={nv(lf, `${c}.hi`) ?? ""} title={`${w}: ${v?.toFixed(2)}x (${nv(lf, `${c}.lo`)?.toFixed(2)} to ${nv(lf, `${c}.hi`)?.toFixed(2)}). Registered first-entry read q ${nv(lf, `${c}.first_entry_q`)}.`}>
      <b>{v == null ? "–" : `${v.toFixed(2)}x`}</b><span data-share="label">{nv(lf, `${c}.lo`)?.toFixed(2)} to {nv(lf, `${c}.hi`)?.toFixed(2)}</span><Stamp f={lf} k={c} />
    </div>); };
  const band = (k: string, w: string) => { const D: [number, number] = [0.94, 1.1], r = nv(pl, `${k}.real`), a = nv(pl, `${k}.placebo_p5`), b = nv(pl, `${k}.placebo_p95`); return (
    <div className="lw-pb" data-finding={pl?.id} data-key={`${k}.real`} data-v={r ?? ""} data-lo-key={`${k}.placebo_p5`} data-hi-key={`${k}.placebo_p95`} data-lo={a ?? ""} data-hi={b ?? ""} title={pl?.headline}>
      <span className="lw-bl">{w}</span>
      <span className="lw-pbt"><i className="lw-b0" style={{ left: `${clamp(1, D)}%` }} />{a != null && b != null && <i className="lw-pbb" style={{ left: `${clamp(a, D)}%`, width: `${clamp(b, D) - clamp(a, D)}%` }} />}{r != null && <i className={`lw-pbr ${a != null && b != null && (r > b || r < a) ? "is-out" : ""}`} style={{ left: `${clamp(r, D)}%` }} />}</span>
      <b className="lw-bv">{r?.toFixed(2)}</b>
    </div>); };
  const s20 = nv(ps, "after_20_still_pct"), s60 = nv(ps, "after_60_still_pct"), ch = nv(ps, "chance_pct"), W = 240, H = 120, X = (s: number) => 24 + (s / 60) * (W - 34), Y = (p: number) => 8 + (1 - p / 100) * (H - 30);
  return (
    <Card el="LC-F-GROUP" span="is-12" src={["findings.json"]}
      title={`Strong stock, strong group: like for like, a weaker stock in a strong group had ${nv(lf, "SN_GS.lift")?.toFixed(2)}x the big moves of same-strength stocks; a strong stock in a strong group ${nv(lf, "SS_GS.lift")?.toFixed(2)}x`}
      sub={<WSub f={lf} q="Exploratory · big move within 20 sessions, against same-strength stocks" />}>
      <div className="lw-2">
        <div className="lw-p" data-el="LC-F-GROUP-2X2">
          <h3 className="lc-h3">Every evening in the cell</h3>
          <div className="lw-heat"><span /><span className="lw-hh">strong group</span><span className="lw-hh">other group</span>
            <span className="lw-hr">strong stock</span>{cell("SS_GS", "strong stock, strong group")}{cell("SS_GN", "strong stock, other group")}
            <span className="lw-hr">weaker stock</span>{cell("SN_GS", "weaker stock, strong group")}{cell("SN_GN", "weaker stock, other group")}</div>
        </div>
        <div className="lw-p" data-el="LC-F-GROUP-PLACEBO">
          <h3 className="lc-h3">Real lift against {nv(pl, "shuffles")} shuffles of the group labels</h3>
          {band("group", "Any stock in a strong group")}{band("strong_in_strong", "Strong stock, strong group")}
          <Ticks D={[0.94, 1.1]} ticks={[1, 1.05, 1.1]} fmt={(t) => `${t.toFixed(2)}x`} unit="times the big moves" />
          <Stamp f={pl} k="main" />
          <Leg items={[["lw-k is-band", "shuffles"], ["lw-k is-real", "real value"]]} />
        </div>
      </div>
      <More el="LC-F-GROUP-MORE" what="how long a strong industry stays strong">
      <div className="lw-2">
        <div className="lw-p">
          <h3 className="lc-h3">Reading the colours</h3>
          <Leg items={[["lw-k is-up", "more big moves than 1x"], ["lw-k is-dn", "fewer"], ["lw-k is-band", "middle nine in ten of the shuffles"], ["lw-k is-real", "the real value"]]} />
          <p className="lw-say">{pl?.short}</p>
        </div>
        <div className="lw-p" data-el="LC-F-GROUP-PERSIST" data-finding={ps?.id} data-key="after_20_still_pct" data-v={s20 ?? ""} title={ps?.headline}>
          <h3 className="lc-h3">Does a strong industry stay strong?</h3>
          <svg viewBox={`0 0 ${W} ${H}`} width="100%" height={H} role="img" aria-label="Share of top-fifth industries still in the top fifth after 20 and 60 sessions, against chance">
            {ch != null && <><line x1={X(0)} x2={X(60)} y1={Y(ch)} y2={Y(ch)} className="lw-chance" /><text x={X(0) + 4} y={Y(ch) - 5} className="lw-svgt">chance {ch.toFixed(0)}%</text></>}
            {s20 != null && s60 != null && <polyline points={`${X(0)},${Y(100)} ${X(20)},${Y(s20)} ${X(60)},${Y(s60)}`} className="lw-curve" />}
            {s20 != null && <><circle cx={X(20)} cy={Y(s20)} r={4} className="lw-pt" /><text x={X(20) + 6} y={Y(s20) - 6} className="lw-svgt is-b">{s20.toFixed(1)}%</text></>}
            {s60 != null && <><circle cx={X(60)} cy={Y(s60)} r={4} className="lw-pt" /><text x={X(60) - 4} y={Y(s60) + 16} textAnchor="end" className="lw-svgt is-b">{s60.toFixed(1)}%</text></>}
            {[0, 20, 60].map((s) => <text key={s} x={X(s)} y={H - 4} textAnchor="middle" className="lw-svgt">{s === 0 ? "today" : `${s} sessions`}</text>)}
          </svg>
          <Stamp f={ps} k="after_20" /><Stamp f={ps} k="after_60" />
        </div>
      </div>
      </More>
      <WNot f={lf} more={pl?.caveat} />
    </Card>);
}

/* ---- (c) the tool's own signals ---- */
export function ToolsCard({ G }: { G: (id: string) => F }) {
  const ms = G("ts_mswing"), mb = G("ts_mbi"), mr = G("ts_mbi_red"), re = G("ts_reactor"), LD: [number, number] = [0.6, 3];
  const tk = <Ticks D={LD} ticks={[1, 2, 3]} log fmt={(t) => `${t}x`} unit="times the big moves" />;
  const ev = [["green_evenings_all", "GREEN", "is-teal"], ["neutral_evenings_all", "NEUTRAL", "is-grey"], ["red_evenings_all", "RED", "is-amber"]] as const, tot = nv(mb, "evenings") ?? 1;
  return (
    <Card el="LC-F-TOOLS" span="is-12" src={["findings.json"]}
      title={`The tool's own signals: no entry or gate held up in this window; Mswing ${nv(ms, "same_strength.lift")?.toFixed(2)}x against same-strength stocks but ${nv(ms, "same_vol.lift")?.toFixed(2)}x against same-volatility ones`}
      sub={<WSub f={ms} q="Read like for like · exploratory: unproven in this window, not rejected" />}>
      <div className="lw-3">
        <div className="lw-p" data-el="LC-F-TOOLS-MSWING">
          <h3 className="lc-h3">Mswing, top 10%, every evening</h3>
          <Bar f={ms} k="same_strength.lift" lo="same_strength.lo" hi="same_strength.hi" D={LD} base={1} log label="against same-strength stocks" />
          <Bar f={ms} k="same_vol.lift" lo="same_vol.lo" hi="same_vol.hi" D={LD} base={1} log label="against same-volatility stocks" tone="ink" />
          <StampPair f={ms} a="same_strength" b="same_vol" />
          {tk}
        </div>
        <div className="lw-p" data-el="LC-F-TOOLS-MBI">
          <h3 className="lc-h3">MBI-EM: stocks already running, per ₹1 risked a day</h3>
          <Bar f={mb} k="green.per_day" lo="green.lo" hi="green.hi" D={[-0.3, 1]} label="GREEN evenings" tone="teal" />
          <Bar f={mb} k="neutral.per_day" lo="neutral.lo" hi="neutral.hi" D={[-0.3, 1]} label="NEUTRAL evenings" />
          <StampPair f={mb} a="green" b="neutral" />
          <Ticks D={[-0.3, 1]} ticks={[0, 0.5, 1]} fmt={(t) => (t === 0 ? "0" : sg(t, 1))} unit="per ₹1 risked a day" />
          <div className="lw-evs" data-finding={mb?.id} data-key="red_evenings_all" data-v={nv(mb, "red_evenings_all") ?? ""} title={mr?.headline}>
            <span className="lw-evs-b">{ev.map(([k, w, c]) => <i key={k} className={c} style={{ width: `${((nv(mb, k) ?? 0) / tot) * 100}%` }} title={`${w}: ${nv(mb, k)} evenings`} />)}</span>
            <span className="lw-evs-l">{ev.map(([k, w]) => <span key={k}>{w} {nv(mb, k)}</span>)}<span>of {tot} evenings</span></span>
            <p className="lw-say is-few" data-finding-say={mr?.id}>GREEN against RED: not enough RED evenings to test<Stamp f={mr} k="main" /></p>
          </div>
        </div>
        <div className="lw-p" data-el="LC-F-TOOLS-REACTOR-SAY">
          <h3 className="lc-h3">Reactor accumulation surge</h3>
          <p className="lw-say" data-finding-say={re?.id} title={re?.headline}>{re?.short}</p>
        </div>
      </div>
      <More el="LC-F-TOOLS-MORE" what="Reactor's bars, Mswing in one line">
      <div className="lw-3">
        <div className="lw-p">
          <h3 className="lc-h3">Mswing in one line</h3>
          <p className="lw-say" data-finding-say={ms?.id}>{ms?.short}</p>
        </div>
        <div className="lw-p" data-el="LC-F-TOOLS-REACTOR">
          <h3 className="lc-h3">Reactor accumulation surge</h3>
          <p className="lw-mini" data-share="label">the next day</p>
          <Bar f={re} k="next.same_strength.lift" lo="next.same_strength.lo" hi="next.same_strength.hi" D={LD} base={1} log label="against same-strength stocks" />
          <Bar f={re} k="next.same_vol.lift" lo="next.same_vol.lo" hi="next.same_vol.hi" D={LD} base={1} log label="against same-volatility stocks" tone="ink" />
          <StampPair f={re} a="next.same_strength" b="next.same_vol" />
          <p className="lw-mini" data-share="label">over 20 sessions</p>
          <Bar f={re} k="x20.same_strength.lift" lo="x20.same_strength.lo" hi="x20.same_strength.hi" D={LD} base={1} log label="against same-strength stocks" />
          <Bar f={re} k="x20.same_vol.lift" lo="x20.same_vol.lo" hi="x20.same_vol.hi" D={LD} base={1} log label="against same-volatility stocks" tone="ink" />
          <StampPair f={re} a="x20.same_strength" b="x20.same_vol" />
          {tk}
        </div>
      </div>
      <Leg items={[["lw-k is-bar", "against same-strength stocks"], ["lw-k is-ink", "against same-volatility stocks"], ["lw-k is-line", "1x = the normal rate (log scale)"]]} />
      </More>
      <WNot f={mb} more={[ms?.caveat, re?.caveat].filter(Boolean).join(" ")} />
    </Card>);
}

/* ---- (d) the first-entry trap ---- */
export function TrapCard({ G }: { G: (id: string) => F }) {
  const t = G("first_entry_trap"), c = G("first_entry_contamination");
  const pre = nv(t, "crossers_prior20_median_pct"), nxt = nv(t, "crossers_next20_median_pct"), BD: [number, number] = [-5, 25];
  const rows: [string, string][] = [["study3.PI", "Insider purchases"], ["study3.C3R", "History of big moves"], ["study3.OWNER_COMBO", "Your combination"], ["ride_the_wave.C3R", "Ride the wave, big moves"], ["ride_the_wave.OWNER_COMBO", "Ride the wave, your combination"]];
  const pair = ([k, w]: [string, string]) => <PairBar key={k} f={c} a={`${k}.with`} b={`${k}.without`} sa={`${k}.with`} sb={`${k}.without`} D={[-0.25, 0.45]} label={w} fmt={sgh} />;
  const tick = <Ticks D={[-0.25, 0.45]} ticks={[-0.2, 0, 0.2, 0.4]} fmt={(x) => (x === 0 ? "0" : sg(x, 1))} unit="per ₹1 risked a trade" />;
  const odd = (r: string, w: string) => (
    <><span className="lw-hr">{w}</span>{(["same_strength", "same_vol"] as const).map((k) => { const v = nv(t, `${r}_lift_${k}`), up = v != null && v > 1; return (
      <div key={k} className={`lw-hc ${up ? "is-up" : "is-dn"}`} style={{ ["--a" as string]: v == null ? 0 : Math.min(1, Math.abs(v - 1) / 0.6).toFixed(2) }} data-finding={t?.id} data-key={`${r}_lift_${k}`} data-v={v ?? ""} data-lo-key={`${r}_lift_${k}_lo`} data-hi-key={`${r}_lift_${k}_hi`} data-lo={nv(t, `${r}_lift_${k}_lo`) ?? ""} data-hi={nv(t, `${r}_lift_${k}_hi`) ?? ""}>
        <b>{v == null ? "–" : `${v.toFixed(2)}x`}</b><span data-share="label">{nv(t, `${r}_lift_${k}_lo`)?.toFixed(2)} to {nv(t, `${r}_lift_${k}_hi`)?.toFixed(2)}</span>
      </div>); })}</>);
  return (
    <Card el="LC-F-TRAP" span="is-12" src={["findings.json"]}
      title={`The first-entry trap: stocks new to the liquid list had already risen a median ${sg(pre, 1)}% in the 20 sessions before, then moved ${sg(nxt, 1)}%`}
      sub={<WSub f={t} kind="audit" q="Stocks just joining the liquid list · descriptive, after the studies" />}>
      <div className="lw-3">
        <div className="lw-p" data-el="LC-F-TRAP-MOVE">
          <h3 className="lc-h3">Median move, first-time joiners</h3>
          {([["crossers_prior20_median_pct", "20 sessions before joining", "grey"], ["crossers_next20_median_pct", "20 sessions after", "amber"]] as [string, string, string][]).map(([k, w, tone]) =>
            <Bar key={k} f={t} k={k} D={BD} label={w} tone={tone} val={`${sg(nv(t, k), 1)}%`} cls="is-big" />)}
          <Ticks D={BD} ticks={[0, 10, 20]} fmt={(x) => (x === 0 ? "0" : `+${x}%`)} unit="median move" />
          <Stamp f={t} k="crossers" />
        </div>
        <div className="lw-p" data-el="LC-F-TRAP-ODDS">
          <h3 className="lc-h3">Big-move odds, against</h3>
          <div className="lw-heat"><span /><span className="lw-hh">same strength</span><span className="lw-hh">same volatility</span>
            {odd("first20", "new to the list")}{odd("seasoned", "seasoned")}</div>
          <p className="lw-say">Their extra big moves are mostly volatility.<Stamp f={t} k="first20" /><Stamp f={t} k="seasoned" /></p>
        </div>
        <div className="lw-p" data-el="LC-F-TRAP-WITHOUT">
          <h3 className="lc-h3">Earlier results with and without them, per ₹1 risked a trade</h3>
          {rows.slice(0, 1).map(pair)}
          {tick}
        </div>
      </div>
      <More el="LC-F-TRAP-MORE" what="four more earlier results with and without them">
        <div className="lw-p" data-el="LC-F-TRAP-WITHOUT-MORE">
          {rows.slice(1).map(pair)}
          {tick}
        </div>
        <Leg items={[["lw-k is-bar", "with every first entry"], ["lw-k is-ink", "without the newly liquid"]]} />
      </More>
      <WNot f={t} more={c?.caveat} />
    </Card>);
}

/* ---- (e) the market-state table (REGIME_TRANSITION_TABLE) ---- */
const S3 = ["rising", "choppy", "falling"] as const;
export function RegimeCard({ G }: { G: (id: string) => F }) {
  const r = G("regime_transitions"), cur = sv(r, "current.state");
  const grid = (g: string, w: string) => (
    <div className="lw-p" data-el={`LC-F-REGIME-${g.toUpperCase()}`}>
      <h3 className="lc-h3">{w}</h3>
      <div className="lw-tm"><span className="lw-tmc">from ↓ to →</span>{S3.map((b) => <span key={b} className="lw-hh">{b}</span>)}
        {S3.map((a) => <div key={a} className="lw-tmr" data-from={a}>
          <span className="lw-hr"><span className={a === cur ? "lw-hr is-now" : undefined}>{a}{a === cur ? " · now" : ""}</span><Stamp f={r} k={`${g}.${a}`} /></span>
          {S3.map((b) => { const p = nv(r, `${g}.${a}.${b}.p`), c = nv(r, `${g}.${a}.${b}.count`), thin = r?.numbers?.[`${g}.${a}.${b}.thin`] === true; return (
            <span key={b} className={`lw-tc${thin ? " is-thin" : ""}${a === b ? " is-same" : ""}`} style={{ ["--a" as string]: (p ?? 0).toFixed(2) }} data-finding={r?.id} data-key={`${g}.${a}.${b}.p`} data-v={p ?? ""} data-count={c ?? ""} data-thin={thin ? "1" : ""}
              title={`${a} to ${b}: ${c} of ${nv(r, `${g}.${a}.from`)} sessions${thin ? " · thin: under 20, read as a rough count" : ""}`}>
              <b>{p == null ? "–" : `${(p * 100).toFixed(0)}%`}</b><em data-share="label">{c} of {nv(r, `${g}.${a}.from`)}{thin ? " · thin" : ""}</em>
            </span>); })}
        </div>)}
      </div>
    </div>);
  const mx = Math.max(1, ...S3.flatMap((s) => (r?.numbers?.[`runs.${s}.lengths`] as number[] | undefined) ?? []));
  return (
    <Card el="LC-F-REGIME" span="is-12" src={["findings.json"]}
      title={`The market state mostly holds: after a choppy session the next was choppy ${pct((nv(r, "next.choppy.choppy.p") ?? 0) * 100)} of the time; five sessions on, ${pct((nv(r, "ahead5.choppy.choppy.p") ?? 0) * 100)}`}
      sub={<WSub f={r} kind="history" q="Cells under 20 sessions are thin (hatched)" />}>
      <div className="lw-2">
        {grid("next", "The next session")}
        <div className="lw-p" data-el="LC-F-REGIME-RUNS">
          <h3 className="lc-h3">Run lengths, one bar per run</h3>
          {S3.map((s) => { const L = (r?.numbers?.[`runs.${s}.lengths`] as number[] | undefined) ?? [], m = nv(r, `runs.${s}.median`), thin = r?.numbers?.[`runs.${s}.thin`] === true; return (
            <div key={s} className="lw-run" data-finding={r?.id} data-key={`runs.${s}.median`} data-v={m ?? ""} data-runs={L.length} data-thin={thin ? "1" : ""}>
              <span className="lw-bl">{s}{s === cur ? ` · now ${nv(r, "current.sessions")} sessions` : ""}<em data-share="label">{nv(r, `runs.${s}.runs`)} runs, median {m?.toFixed(0)}{thin ? " · thin" : ""}</em></span>
              <span className="lw-runs">{L.map((x, i) => <i key={i} className={`is-${s}`} style={{ height: `${Math.max(8, (Math.sqrt(x) / Math.sqrt(mx)) * 100)}%` }} title={`${x} sessions`} />)}</span>
            </div>); })}
          <p className="lw-say" data-finding-say={r?.id}>Of the {nv(r, "current.past_runs_that_reached_this_length")} past {cur} runs that reached {nv(r, "current.sessions")} sessions, {nv(r, "current.of_those_went_longer")} went on longer.</p>
        </div>
      </div>
      <More el="LC-F-REGIME-MORE" what="the same grid five sessions on">
        <div className="lw-2">{grid("ahead5", "Five sessions on")}</div>
      </More>
      <WNot f={r} />
    </Card>);
}

/* ---- (f) the loader fix, one compact row (inside the section head card) ---- */
export function LoaderRow({ G }: { G: (id: string) => F }) {
  const l = G("loader_fix");
  if (!l) return null;
  return (
    <p className="lw-loader" data-el="LC-F-LOADER" data-finding={l.id} data-key="tier_changes" data-v={nv(l, "tier_changes") ?? ""} title={`${l.headline} ${l.caveat ?? ""} ${l.window}.`}>
      <b data-share="label">Price loader fix, {day(l.as_of)}:</b> {l.short} <span data-share="label">{fmtN(nv(l, "values_compared") ?? 0)} values compared; {nv(l, "screen_numbers_moved")} of {nv(l, "screen_numbers_shown")} printed numbers moved past the third decimal.</span>
    </p>);
}
export const WAVE_CARDS = ["LC-F-WAVE", "LC-F-GROUP", "LC-F-TOOLS", "LC-F-TRAP", "LC-F-REGIME"] as const;
export type { FindingsFile };
