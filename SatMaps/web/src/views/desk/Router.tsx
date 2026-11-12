/* DESK state machine (12 Nov 2026, owner: "polymorphic rebuild... I still don't see any signs").
   The polymorphic engine already runs nightly (web/tools/teachers/dispatch → teachers.json): 51 coach rules, each switched on or off
   by the market state, each with its own exit rule; exit_versions.json holds the per-state trade management. This card puts that on
   the desk: one square per rule in four coach lanes (filled = switched on in the viewed state, hatched = switched off), a state switch
   that shows what the other state would run, and the exit track for the viewed state. Display only; every count is the file's own.
   Coach rules are untested (teachers.json status): they point attention; the edge card below is the tested evidence. */
import { useEffect, useMemo, useState } from "react";
import { tipProps, useTip, type TipLine } from "./dash";

export interface TSetup { setup_id: string; teacher: string; intended_states: string[] | null; mechanism?: string; exit_policy?: string; horizon?: number; disabled_reason?: string | null; intended_today?: boolean; provisional?: boolean }
export interface TFired { setup_id: string; teacher: string; exit_policy?: string; horizon?: number; mechanism?: string }
export interface TeachersFile {
  status?: string; session?: string; market?: { router?: string; phase?: string };
  counts?: { stocks_evaluated?: number; stocks_with_fires?: number; fired_rows?: number; by_teacher?: Record<string, number>; by_setup?: Record<string, number> };
  fire_rates?: Record<string, { fired: number; evaluated: number }>; shadow_would_fire?: Record<string, number>; suppressed_by_state?: Record<string, string>;
  setups?: TSetup[]; stocks?: Record<string, { fired?: TFired[] }>;
}
interface ExitState { partial: string | null; frac: number; be: string | number; trail: string; trims?: string[] }
export interface ExitFile { poly_default?: { label?: string; close_rule?: string } & Record<string, unknown> }

export type RState = "EXPANDING" | "CHOPPY";
export const STATE_WORD: Record<RState, string> = { EXPANDING: "trending", CHOPPY: "choppy" };
export const COACH: Record<string, string> = { MANAS: "Manas", UMANG: "Umang", SAKATA_DALTON: "Sakata & Dalton", CHHIRAG: "Chhirag", SHARED: "Shared" };
const LANES = ["MANAS", "UMANG", "SAKATA_DALTON", "CHHIRAG", "SHARED"];
const SMALL = new Set(["on", "at", "in", "of", "and", "to", "the"]);
/* "MANAS_BASE_ON_BASE" → "Base on base": the coach prefix is dropped (the lane names the coach), tags and build suffixes too */
export function ruleName(id: string): string {
  const w = id.split("_"); const first = w[0] === "SAKATA" || w[0] === "DALTON" || w[0] === "MANAS" || w[0] === "UMANG" || w[0] === "CHHIRAG" ? w.slice(1) : w;
  const body = first.filter((x) => x !== "TAG" && x !== "ARCH");
  return body.map((x, i) => (/^\d/.test(x) || x.length <= 3 && !SMALL.has(x.toLowerCase()) ? x : i === 0 ? x[0] + x.slice(1).toLowerCase() : x.toLowerCase())).join(" ") || id;
}
export function exitName(p?: string): string {
  const m: Record<string, string> = { MANAS_MA20_TRAIL: "trail under the 20-day average", UMANG_EMA20_CLOSE_TRAIL: "out on a close under the 20-day average", SAKATA_PIVOT_LOW_TRAIL: "trail under the last swing lows", CHHIRAG_STRUCTURAL_STOP_TIME: "stop under the base, with a time limit", DALTON_ACCEPTANCE_FAIL: "out when price is not accepted above the level", MANAS_EMERGENCY_SWING_STOP: "hard stop under the swing low" };
  return p ? m[p] ?? p.toLowerCase().replace(/_/g, " ") : "not given";
}

export function useJson<T>(file: string): T | null | undefined {
  const [v, setV] = useState<T | null | undefined>(undefined);
  useEffect(() => { let live = true; fetch(`/data/${file}`).then((r) => (r.ok && !(r.headers.get("content-type") ?? "").includes("text/html") ? r.json() : null)).then((j) => { if (live) setV(j as T | null); }).catch(() => { if (live) setV(null); }); return () => { live = false; }; }, [file]);
  return v;
}

const onIn = (s: TSetup, st: RState) => !s.disabled_reason && (s.intended_states ?? []).includes(st);

export function Router({ t, x, smallMid }: { t: TeachersFile | null | undefined; x: ExitFile | null | undefined; smallMid: string | null }) {
  const tip = useTip();
  const gate = (t?.market?.router === "CHOPPY" ? "CHOPPY" : "EXPANDING") as RState;
  const [view, setView] = useState<RState | null>(null); const st = view ?? gate, live = st === gate;
  const lanes = useMemo(() => LANES.map((k) => ({ k, rules: (t?.setups ?? []).filter((s) => s.teacher === k) })).filter((l) => l.rules.length), [t]);
  if (t === undefined) return <p className="dc-sub" data-el="DC-ROUTER-BODY" data-kind="loading">Loading the rule switchboard…</p>;
  if (!t?.setups?.length) return <p className="dc-none" data-el="DC-ROUTER-BODY" data-missing="1">Rule switchboard not built tonight (teachers.json).</p>;
  const fired = (id: string) => t.fire_rates?.[id]?.fired ?? t.counts?.by_setup?.[id] ?? 0, would = (id: string) => t.shadow_would_fire?.[id] ?? 0;
  const all = t.setups, nOn = all.filter((s) => onIn(s, st)).length, nOff = all.length - nOn;
  const laneCount = (rules: TSetup[]) => rules.filter((s) => onIn(s, st)).reduce((a, s) => a + (live ? fired(s.setup_id) : onIn(s, gate) ? fired(s.setup_id) : would(s.setup_id)), 0);
  const max = Math.max(1, ...lanes.map((l) => laneCount(l.rules)));
  const ex = (x?.poly_default?.[st] ?? null) as ExitState | null;
  const beR = ex ? (typeof ex.be === "number" ? ex.be : ex.partial ? 1 : null) : null, sells = !!ex?.partial;
  const RX = (r: number) => `${((r + 1) / 5) * 100}%`;
  const mismatch = smallMid && smallMid !== gate;
  return (
    <div className="dc-router" data-el="DC-ROUTER-BODY" data-gate={gate} data-view={st} data-on={nOn} data-off={nOff} data-total={all.length}>
      <div className="dc-router-top">
        <div className="dc-seg" role="group" aria-label="Market state to view" data-el="DC-ROUTER-SEG">
          {(["EXPANDING", "CHOPPY"] as RState[]).map((k) => <button key={k} type="button" aria-pressed={k === st} className={k === st ? "is-on" : ""} data-state={k} onClick={() => setView(k)}>{STATE_WORD[k][0]!.toUpperCase() + STATE_WORD[k].slice(1)}{k === gate ? " · tonight" : ""}</button>)}
        </div>
        <p className="dc-router-say" data-el="DC-ROUTER-SAY"><b>{nOn} of {all.length} rules switched on</b>{live ? `, ${(t.counts?.fired_rows ?? 0).toLocaleString("en-IN")} signals on ${(t.counts?.stocks_with_fires ?? 0).toLocaleString("en-IN")} stocks tonight` : ` if the market were ${STATE_WORD[st]}`}</p>
      </div>
      <div className="dc-router-grid">
        <div className="dc-lanes" data-el="DC-LANES" role="list">
          {lanes.map((l) => { const n = laneCount(l.rules), on = l.rules.filter((s) => onIn(s, st)).length; return (
            <div key={l.k} className="dc-lane" role="listitem" data-lane={l.k} data-on={on} data-rules={l.rules.length} data-count={n}>
              <span className="dc-lane-n" data-chart-label="1">{COACH[l.k] ?? l.k}</span>
              <span className="dc-lane-sq">
                {[...l.rules].sort((a, b) => Number(onIn(b, st)) - Number(onIn(a, st)) || fired(b.setup_id) - fired(a.setup_id)).map((s) => {
                  const on1 = onIn(s, st), f = fired(s.setup_id), w = would(s.setup_id), hot = on1 && (live ? f > 0 : (onIn(s, gate) ? f : w) > 0);
                  const lines: TipLine[] = [[`${COACH[s.teacher] ?? s.teacher}`, "coach"], [(s.intended_states ?? []).map((k) => STATE_WORD[k as RState] ?? k.toLowerCase()).join(" and ") || "no state", "runs when the market is"],
                    s.disabled_reason ? ["switched off by rule", "tonight"] : onIn(s, gate) ? [`${f.toLocaleString("en-IN")} stocks`, "fired tonight"] : [`${w.toLocaleString("en-IN")} stocks`, "would have fired tonight"],
                    [exitName(s.exit_policy), "exit"], ...(s.horizon ? [[`${s.horizon} sessions`, "holding window"] as TipLine] : []), ...(s.mechanism ? [[s.mechanism] as TipLine] : [])];
                  return <i key={s.setup_id} tabIndex={0} className={`dc-sq${on1 ? " is-on" : " is-off"}${hot ? " is-hot" : ""}`} data-rule={s.setup_id} data-on={on1 ? 1 : 0} aria-label={`${ruleName(s.setup_id)}: ${on1 ? "on" : "off"} in a ${STATE_WORD[st]} market`} {...tipProps(tip, ruleName(s.setup_id), lines)} />;
                })}
              </span>
              <span className="dc-lane-bar"><i style={{ width: `${(n / max) * 100}%` }} /></span>
              <span className="dc-lane-v" data-chart-label="1">{n.toLocaleString("en-IN")}</span>
            </div>
          ); })}
          <p className="dc-key" data-chart-label="1"><span><i className="dc-sq is-on is-hot" />on, firing</span><span><i className="dc-sq is-on" />on, quiet</span><span><i className="dc-sq is-off" />switched off in this state</span><span className="dc-key-r">bar = signals {live ? "tonight" : `tonight’s tape would give`}</span></p>
        </div>
        <div className="dc-exit" data-el="DC-EXIT" data-state={st} data-be={beR ?? ""} data-partial={sells ? 1 : 0}>
          <h3 className="dc-h3">How a trade is managed when {STATE_WORD[st]}</h3>
          {ex ? <>
            <div className="dc-rtrack" role="img" aria-label={sells ? `Sell ${Math.round(ex.frac * 100)}% when the gain equals the risk or at plus 5 percent, then move the stop to the buy price` : `Keep the first stop until the gain is ${beR} times the risk, then move it to the buy price; no early sale`}>
              <i className="dc-rt-loss" style={{ left: 0, width: RX(0) }} /><i className="dc-rt-hold" style={{ left: RX(0), width: `calc(${RX(beR ?? 0)} - ${RX(0)})` }} /><i className="dc-rt-free" style={{ left: RX(beR ?? 0), right: 0 }} />
              {[-1, 0, 1, 2, 3, 4].map((r) => <em key={r} className={r === -1 ? "is-l" : r === 4 ? "is-r" : ""} style={{ left: RX(r) }} data-chart-label="1">{r === -1 ? "stop" : r === 0 ? "buy" : `${r}× risk`}</em>)}
              {beR != null && <b style={{ left: RX(beR) }} {...tipProps(tip, sells ? `Sell ${Math.round(ex.frac * 100)}% here` : `Stop moves to the buy price here`, [[sells ? "when the gain equals the risk, or at +5% from the buy price, whichever comes first; then the stop moves to the buy price" : `the first stop stays until the gain is ${beR} times the risk; nothing is sold early`]])} tabIndex={0} />}
            </div>
            <p className="dc-exit-say">{sells ? <>Bank <b>{Math.round(ex.frac * 100)}%</b> of the position once the gain equals the risk (or +5% from the buy price), then the stop moves to the buy price.</> : <>No early sale: the first stop stays until the gain is <b>{beR}× the risk</b>, then moves to the buy price.</>}</p>
            <p className="dc-sub" title={String(x?.poly_default?.label ?? "")}>Then each stock trails by its own rule · stretched moves get trimmed</p>
          </> : <p className="dc-none" data-missing="1">Exit plan for this state not in tonight’s file.</p>}
        </div>
      </div>
      {mismatch && <p className="dc-flag" data-el="DC-ROUTER-FLAG">The switch reads large caps: {STATE_WORD[gate]}. Small and mid caps read {STATE_WORD[smallMid as RState] ?? smallMid.toLowerCase()} tonight, so view the other state before trusting a breakout rule.</p>}
    </div>
  );
}

/* per-stock: which coach engines fired on this name tonight (the asset's own character picks the engine) */
export function EngineChips({ t, sym }: { t: TeachersFile | null | undefined; sym: string }) {
  const tip = useTip(); const f = t?.stocks?.[sym]?.fired ?? [];
  if (!f.length) return null;
  const by = new Map<string, TFired[]>(); for (const r of f) by.set(r.teacher, [...(by.get(r.teacher) ?? []), r]);
  return <span className="dc-engs" data-el="DC-ENGS" data-n={f.length} data-chart-label="1">{[...by].map(([k, rs]) => <i key={k} className="dc-eng" data-coach={k} data-share="label" tabIndex={0} {...tipProps(tip, `${COACH[k] ?? k} engine`, rs.flatMap((r) => [[ruleName(r.setup_id), "rule fired"], [exitName(r.exit_policy), "its exit"]] as TipLine[]))}>{COACH[k] ?? k}</i>)}</span>;
}
