/* The per-stock read band (15 Nov 2026): one strip at the top of the stock card in the clean look, saying which playbook tonight's
   engine routed the stock to, in which market state, the playbook's tier (verdict word + dot), why in one line, and the plan.
   Every word and number is the stock's row in poly_read.json. A stock not in tonight's read says so and draws nothing else. */
import { ceilingOf, dayShort, entryOf, entryWord, hasPlan, px, stateWord, tierClassOf, TIER_TONE, TIER_WORD, usePolyRead, type PolyRead } from "./polyRead";
import "./read.css";

export function ReadBand({ sym, poly }: { sym: string; poly?: PolyRead | null }) {
  const own = usePolyRead(poly === undefined);
  const P = poly === undefined ? own : poly;
  if (P === undefined) return <div className="rd-band" data-el="RD-BAND" data-kind="loading" data-sym={sym}><span className="rd-band-w">Tonight’s read loading…</span></div>;
  if (!P) return <div className="rd-band" data-el="RD-BAND" data-missing="1" data-sym={sym}><span className="rd-band-w">Tonight’s read not built (poly_read.json).</span></div>;
  const r = P.rows.find((x) => x.sym === sym);
  if (!r) return <div className="rd-band" data-el="RD-BAND" data-missing="row" data-sym={sym}><span className="rd-band-w">{sym} is not in tonight’s read ({P.rows.length.toLocaleString("en-IN")} stocks read on {P._meta.session}).</span></div>;
  const tc = tierClassOf(r.evidence.tier, r.evidence.tier_class), p = r.plan, ok = hasPlan(p), ceil = ceilingOf(p);
  const rs = P.market?.session ?? P._meta.session; // the read's data date on the face, so an older card body below cannot pass for it
  return (
    <div className={`rd-band is-${TIER_TONE[tc]}`} data-el="RD-BAND" data-sym={sym} data-playbook={r.playbook.id} data-market={r.state.market} data-tier={r.evidence.tier ?? ""} data-tier-class={tc}
      data-status={p.status} data-entry={entryOf(p)} data-stop={p.stop} data-target={p.plus3r ?? ""} data-shares={p.shares ?? ""} data-risk={p.risk_pct}>
      <span className="rd-band-t"><i className="rd-dot" aria-hidden="true" /><b className="rd-word" data-el="RD-BAND-WORD" title={`The playbook's record: ${r.evidence.tier_words}`}>{TIER_WORD[tc]}</b></span>
      <span className="rd-band-p"><b>{r.playbook.name}</b> · {stateWord(r.state.market)} market · <span className="rd-band-d" data-el="RD-BAND-DATE" data-session={rs}>read of {dayShort(rs)}</span></span>
      <span className="rd-band-why" data-el="RD-BAND-WHY">{r.playbook.why}</span>
      <span className="rd-band-plan" data-el="RD-BAND-PLAN">{ok
        ? <>{entryWord(p)} {px(entryOf(p))} · stop {px(p.stop)} · 3× target {px(p.plus3r)} · {p.shares} shares</>
        : <span title={p.reason}>No plan: risk {p.risk_pct}%{ceil != null ? ` over the ${ceil}% limit` : ""}</span>}</span>
    </div>);
}
