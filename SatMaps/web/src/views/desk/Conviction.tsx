/* DESK block 3 (dashboard pass, 10 Nov 2026): the few names worth watching, as cards.
   Each card: a confidence ring (one arc per evidence component, hover an arc for its reason), a 60-session price line with
   the trigger, the buy zone and the stop on the same price axis (hover for any day's close), and the three numbers to act on.
   Click a card to select it: block 4 sizes that name. Cards dim when block 2 has another setup type selected.
   Data: conviction.json (web/tools/build_conviction.py); price line from footprint/<symbol>.json daily returns.
   Confidence is a sum of evidence-backed components, not a probability. A lens only: nothing is ranked or sized elsewhere by it. */
import { useEffect, useState, type ReactNode } from "react";
import { closesFromReturns, ConfidenceRing, PART_ORDER, PriceSpark, tipProps, useTip, type Spark } from "./dash";

export interface ConvPart { k: string; points: number; why: string }
export interface ConvRow {
  s: string; family?: string; setup: string; score: number; confidence: "high" | "medium" | "low"; parts: ConvPart[];
  trigger: number; stop: number; last: number; max_buy: number; risk_per_share?: number; stop_pct: number | null; state: string; theme?: string;
  days_in_top20: number; watch: string; wrong: string; drop: string; manage: string;
}
export interface ConvictionFile {
  special_session?: string | null;
  bands?: { high: number; medium: number };
  counts?: { considered: number; high: number; medium: number; low: number };
  focus?: ConvRow[]; bench?: ConvRow[]; past_zone?: ConvRow[]; zone_counts?: { before: number; in: number; past: number }; zone_rule?: string;
  rank_finding?: { text: string; source: string };
  _meta?: { note?: string };
}

export const num = (v: number) => v.toLocaleString("en-IN", { maximumFractionDigits: v >= 1000 ? 0 : 2 });

function useSparks(rows: ConvRow[]): Record<string, Spark[] | null> {
  const [m, setM] = useState<Record<string, Spark[] | null>>({});
  const key = rows.map((r) => r.s).join(",");
  useEffect(() => {
    let live = true;
    rows.forEach((r) => {
      /* fable: nightly footprint on purpose, not the fresh copy (lib/freshData): the line is rebuilt from conviction.json's nightly last price */
      fetch(`/data/footprint/${encodeURIComponent(r.s)}.json`).then((x) => (x.ok ? x.json() : null))
        .then((j: { strip?: { d: string; ret: number | null }[] } | null) => { if (live) setM((p) => ({ ...p, [r.s]: j?.strip?.length ? closesFromReturns(r.last, j.strip) : null })); })
        .catch(() => { if (live) setM((p) => ({ ...p, [r.s]: null })); });
    });
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return m;
}

function Card({ r, pts, selected, dim, mixed, onSelect, onOpen }: { r: ConvRow; pts: Spark[] | null | undefined; selected: boolean; dim: boolean; mixed: boolean; onSelect: () => void; onOpen: (s: string) => void }) {
  return (
    <div role="button" tabIndex={0} className={`dk-card${selected ? " is-sel" : ""}${dim ? " is-dim" : ""}`} data-el="D3-ROW" data-sym={r.s} data-confidence={r.confidence} data-score={r.score} aria-pressed={selected}
      onClick={onSelect} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect(); } }} onDoubleClick={() => onOpen(r.s)}>
      <div className="dk-card-top">
        <ConfidenceRing score={r.score} parts={r.parts} size={62} />
        <div className="dk-card-id">
          <span className="dk-card-s" data-chart-label="1">{r.s}</span>
          <span className="dk-card-w" data-chart-label="1" title={r.setup}>{mixed ? <b>{r.setup} · </b> : null}{r.theme ?? "group not read"}</span>
          {r.state !== "closed strong" && <span className="dk-card-c" data-chart-label="1">not through the trigger yet</span>}
        </div>
      </div>
      <PriceSpark pts={pts ?? null} trigger={r.trigger} stop={r.stop} maxBuy={r.max_buy} last={r.last} sym={r.s} />
      <div className="dk-nums" data-chart-label="1" title={`${r.watch} ${r.wrong} ${r.drop} ${r.manage}`}>
        <span className="dk-num"><i>buy in</i><b data-el="D3-BUY">{num(r.trigger)}–{num(r.max_buy)}</b></span>
        <span className="dk-num is-stop"><i>out below</i><b data-el="D3-STOP">{num(r.stop)}</b></span>
      </div>
    </div>
  );
}

export function Conviction({ file, onNav, onOpen, sel, setSel, fam }: { file: ConvictionFile | null; onNav: (t: string) => void; onOpen: (s: string) => void; sel: string | null; setSel: (s: string) => void; fam: string | null }): ReactNode {
  const tip = useTip();
  const focus = file?.focus ?? [], bench = file?.bench ?? [];
  const sparks = useSparks(focus);
  const head = (
    <header className="desk-bt"><h2><span className="desk-num">3</span> Which few do I watch?</h2>
      <span className="desk-scope" data-el="D3-SCOPE" data-rank-header title={`${file?._meta?.note ?? ""} ${file?.rank_finding?.text ?? ""} (${file?.rank_finding?.source ?? ""})`}>in this state · ranked by confidence, 0–100 · click a card to size it</span>
      <button type="button" className="desk-open" onClick={() => onNav("setups")} data-open="setups">open SETUPS →</button></header>
  );
  if (!file || !file.focus) {
    return <section className="desk-block is-wide" data-desk-block="3" data-el="D3">{head}<p className="desk-grey" data-missing="1" data-el="D3-ANSWER">Conviction list not built tonight: run web/tools/build_conviction.py.</p></section>;
  }
  const c = file.counts, high = focus.filter((r) => r.confidence === "high").length;
  const setups0 = [...new Set(focus.map((r) => r.setup))], mixed0 = setups0.length > 1; void mixed0;
  const answer = focus.length === 0 ? "No name is at a trigger in a setup type with an edge here: nothing to watch."
    : high > 0 ? `${c?.high ?? high} of ${c?.considered ?? "?"} names earn high confidence${setups0.length > 1 ? "" : `, all ${setups0[0]?.toLowerCase()}`}.` : `No name earns high confidence tonight; the best ${focus.length} are below.`;
  const cur = sel ?? focus[0]?.s ?? null;
  const setups = [...new Set(focus.map((r) => r.setup))], mixed = setups.length > 1;
  return (
    <section className="desk-block is-wide" data-desk-block="3" data-el="D3">
      {head}
      <p className="desk-answer" data-el="D3-ANSWER">{answer}</p>
      <div className="dk-cards" data-el="D3-ROWS">
        {focus.map((r) => <Card key={r.s} r={r} pts={sparks[r.s]} selected={r.s === cur} mixed={mixed} dim={!!fam && !!r.family && r.family !== fam} onSelect={() => setSel(r.s)} onOpen={onOpen} />)}
      </div>
      <div className="dk-bench" data-el="D3-BENCH" data-chart-label="1">
        <span className="desk-legend" data-explains="1">{PART_ORDER.map((k, i) => <span key={k}><i className={`dk-k s${i}`} />{k}</span>)}</span>
        <span className="desk-grey">· line = trigger · band = buy zone · dashed = stop · next:</span>
        {bench.slice(0, 5).map((r) => <button key={r.s} type="button" className="dk-chip" onClick={() => onOpen(r.s)} {...tipProps(tip, `${r.s} · confidence ${r.score}`, [[r.setup], [`${num(r.trigger)}–${num(r.max_buy)}`, "buy a strong close"], [num(r.stop), "out below"], [r.state, "tonight"]])}>{r.s}<i>{r.score}</i></button>)}
      </div>
      <p className="desk-grey" data-el="D3-RULES">Buy only a strong close: above the trigger, near the day’s high, near 3:15 pm · trail under 3-day lows · expire in 5 sessions{file.special_session ? " · one-hour session" : ""}</p>
    </section>
  );
}
