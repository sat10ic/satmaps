/* The desk's verdict, carried to the stock card (12 Nov 2026, reader's audit section 4: "nothing follows a stock from screen to screen").
   One band above the card, the same facts the DESK prints: confidence and its parts, the setup type with its tested result in
   tonight's market, where the last close sits against the buy zone, the coach engines that fired, buy zone and stop, and the
   candles with those levels drawn. A separate component on purpose: the card itself (CARDS v2, built on the local machine) is untouched.
   Names not on tonight's lists still get candles and one plain line saying so. Display only. */
import { Candles } from "@/components/charts/Candles";
import { num, type ConvictionFile, type ConvRow } from "./Conviction";
import { PART_ORDER } from "./dash";
import { REGIME_WORD, type EdgeBookFile } from "./EdgeBook";
import { COACH, exitName, ruleName, useJson, type TeachersFile } from "./Router";
import type { StalkFile } from "./DeskStalk";
import "./desk-strip.css";

const MAX: Record<string, number> = { "setup edge": 35, "strong close": 20, group: 15, "strong, not chased": 15, "clean risk": 10, freshness: 5 };
const sg = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`;

export function DeskStrip({ sym, last }: { sym: string; last: number | null }) {
  const cv = useJson<ConvictionFile>("conviction.json"), eb = useJson<EdgeBookFile>("edge_book.json"), t = useJson<TeachersFile>("teachers.json"), sk = useJson<StalkFile>("stalk.json");
  if (cv === undefined) return null;
  const lists: [string, ConvRow[] | undefined][] = [["on the watch list", cv?.focus], ["next in line", cv?.bench], ["past its buy zone", cv?.past_zone]];
  let row: ConvRow | undefined, where = ""; for (const [w, l] of lists) { const r = l?.find((x) => x.s === sym); if (r) { row = r; where = w; break; } }
  const reg = eb?.regime?.label ?? null, cell = row && reg ? eb?.families?.find((f) => f.family === row!.family)?.by_regime?.[reg] : null;
  const fired = t?.stocks?.[sym]?.fired ?? [], coaches = [...new Set(fired.map((f) => f.teacher))];
  const stalk = sk?.stocks?.find((x) => x.s === sym);
  const px = row?.last ?? stalk?.last ?? last;
  const zone = row ? (row.last < row.trigger ? "before" : row.last <= row.max_buy ? "in" : "past") : null;
  return (
    <section className={`dstrip${row ? ` is-${row.confidence}` : ""}`} data-el="DESK-STRIP" data-sym={sym} data-on={row ? 1 : 0} data-stalk={stalk ? stalk.score : ""} data-where={where} data-score={row?.score ?? ""} data-zone={zone ?? ""}>
      <header className="dstrip-h">
        <h2>{sym} <span>on tonight’s desk</span></h2>
        {row ? <p className="dstrip-say"><b>Confidence {row.score}</b> · {where} · {row.setup}{cell && cell.mean_net_r != null && reg ? <> · {sg(cell.mean_net_r)} R a trade in a {REGIME_WORD[reg]} market over {(cell.n ?? 0).toLocaleString("en-IN")} trades since 2020</> : null}</p>
          : stalk ? <p className="dstrip-say" data-el="DESK-STRIP-STALK"><b>Stalk score {stalk.score}</b> · day {stalk.days_on_list} on the stalk list · {stalk.below_adr} normal days under its trigger {num(stalk.trigger)} · a stop under the last 3 days’ low is at most {stalk.early_stop_pct}% away · {stalk.theme ?? "theme not read"}: {stalk.theme_state ?? "too small to judge"}</p>
          : <p className="dstrip-say" data-missing="1">Not at a trigger in a setup type with an edge tonight, and not on the stalk list.</p>}
      </header>
      {row && <div className="dstrip-row">
        <div className="dstrip-parts" role="img" aria-label={`Confidence ${row.score} of 100 by part`} data-el="DESK-STRIP-PARTS">
          {PART_ORDER.map((k, i) => { const p = row!.parts.find((q) => q.k === k); const pts = Math.max(0, p?.points ?? 0); return <i key={k} className={`s${i}`} style={{ width: `${pts}%` }} data-k={k} data-points={p?.points ?? 0} title={`${k}: ${p?.points ?? 0} of ${MAX[k]}. ${p?.why ?? ""}`} />; })}
          <em style={{ width: `${100 - Math.max(0, row.parts.reduce((a, p) => a + Math.max(0, p.points), 0))}%` }} />
        </div>
        <dl className="dstrip-facts">
          <div className={`is-${zone}`}><dt>tonight</dt><dd data-el="DESK-STRIP-ZONE">{zone === "before" ? "not through the trigger yet" : zone === "in" ? "inside the buy zone" : "past the buy zone: wait for a pullback"}</dd></div>
          <div><dt>buy in</dt><dd>{num(row.trigger)}–{num(row.max_buy)}</dd></div>
          <div className="is-stop"><dt>out below</dt><dd>{num(row.stop)}</dd></div>
          {coaches.length > 0 && <div><dt>engines</dt><dd data-el="DESK-STRIP-ENGS">{coaches.map((c) => <span key={c} className="dstrip-eng" title={fired.filter((f) => f.teacher === c).map((f) => `${ruleName(f.setup_id)}: ${exitName(f.exit_policy)}`).join(" · ")}>{COACH[c] ?? c}</span>)}</dd></div>}
        </dl>
      </div>}
      {row && <p className="dstrip-watch" title={`${row.wrong} ${row.drop} ${row.manage}`}>{row.watch}</p>}
      {px != null && <Candles key={sym} sym={sym} last={px} el="DESK-STRIP-CHART" height={260} levels={row ? [{ k: "trigger", price: row.trigger, tone: "trigger" }, { k: "buy up to", price: row.max_buy, tone: "zone" }, { k: "stop", price: row.stop, tone: "stop" }] : stalk ? [{ k: "trigger", price: stalk.trigger, tone: "trigger" }] : []} />}
    </section>
  );
}
