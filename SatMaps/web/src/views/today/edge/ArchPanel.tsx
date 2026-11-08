/* Stock drawer, opened from an archetype row (dEP, U&R reclaim, IPO, snap-back): judged by THAT setup, never by the breakout rubric (no 5-signal strip, no REJECTED banner, no trend template on top).
   Shows: the verdict in one plain line, the plan (buy level, stop, room, exit plan), the side-by-side R ruler (reclaim entry vs breakout entry, same scale, plus the engine's verdict line),
   the gates for this archetype (pass / not yet / fail, a value you can read), and what would kill it. Every number has words beside it. Everything is UNTESTED and outlined: nothing here is a buy signal.
   Source skills: ~/.claude/skills/lieflat-charts (F12 Dumbbell: one shared scale, hairline marks; card anatomy: conclusion line first) and
   ~/.claude/skills/visualization-builder (one message per chart: "which entry leaves more room per unit of risk"; direct labels; same scale so two rulers compare honestly). */
import { PlanRuler } from "@/components/visual/PlanRulerMini";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { UntestedBadge } from "@/components/evidence/UntestedBadge";
import { GROUP_META, STALE_WORD, archDef, archGates, armedStyle, capR, capVerdictR, exitLine, groupOf, invalWord, plainStop, plainTrigger, rs, staleTrigger, statusLabel, type ArchCand, type ArchData, type DualSide, type GateState } from "@/lib/archetypes";
import { Bullet } from "./EdgeDrawer";

const SAY: Record<string, string> = {
  TRIGGER_READY: "ready to trigger", STALK: "still forming, not ready", WATCH: "watch only, no fresh entry", INVALIDATED: "the setup broke, nothing to do", EXPIRED: "the window has closed, nothing to do", UNBUYABLE: "cannot be bought right now",
};

/* one mode of the side-by-side ruler: the R scale is shared by both columns, so the room in R is what you compare */
function Mode({ title, side, px, tip, na }: { title: string; side: DualSide | undefined; px: number; tip: string; na: string }) {
  const ok = side && side.entry != null && side.stop != null && side.entry > side.stop;
  if (!ok) return <div className="ar-mode is-na" title={tip}><h5>{title}</h5><p>{na}</p></div>;
  const e = side.entry!, risk = side.risk ?? e - side.stop!, off = (px / e - 1) * 100;
  const room = side.openSky && side.firstSupplyR == null ? "open sky above" : side.firstSupplyR != null ? `${side.firstSupplyR > 10 ? "10R+" : "+" + side.firstSupplyR + "R"} of room to ${rs(side.firstSupplyPrice)}` : "no supply data";
  return (
    <div className="ar-mode" title={tip}>
      <h5>{title}</h5>
      <div className="ar-pr"><b>{rs(e)}</b> entry · <b>{rs(side.stop)}</b> stop</div>
      <PlanRuler p={{ entry: e, stop: side.stop!, room: { firstSupplyPrice: side.firstSupplyPrice, firstSupplyR: side.firstSupplyR, openSky: side.openSky } }} w={250} />
      <div className="ar-fact">Risk {rs(risk)} a share ({((risk / e) * 100).toFixed(1)}% of the price)</div>
      <div className="ar-fact">{room}</div>
      <div className="ar-fact">{Math.abs(off) < 0.3 ? `Price ${rs(px)} is at this entry` : off > 0 ? `Price ${rs(px)} is already ${off.toFixed(1)}% above this entry` : `Price ${rs(px)} is ${Math.abs(off).toFixed(1)}% below this entry`}</div>
    </div>
  );
}

export function DualRuler({ a }: { a: ArchCand }) {
  const d = a.dualMode; if (!d) return null;
  const noBreak = d.breakoutMode.entry == null;
  return (
    <div className="ar-dual" aria-label="Reclaim entry against breakout entry">
      <div className="ar-dual-h">Two ways in, same R scale <span>(1R = the risk to the stop; the blue run is the room before the first supply)</span></div>
      <div className="ar-dual-b">
        <Mode title="RECLAIM ENTRY" side={d.reclaimMode} px={a.px} na="No reclaim entry" tip="Buy on the reclaim: the level the stock must close back above (an average price or the flag's own pivot)." />
        <Mode title="BREAKOUT ENTRY" side={d.breakoutMode} px={a.px} na={noBreak ? "No breakout entry for this setup: a snap-back is a bounce buy, not a breakout." : "No breakout entry"} tip="Buy the breakout above the recent high: a higher price, a wider stop and usually less room." />
      </div>
      <div className="ar-verdict" title="The engine's own comparison of the two entries."><b>Which is better:</b> {capVerdictR(d.verdict)}</div>
    </div>
  );
}

const GATE_WORD: Record<GateState, string> = { pass: "PASS", wait: "NOT YET", fail: "FAIL" };
function Gates({ a, regime }: { a: ArchCand; regime: string | undefined }) {
  const G = archGates(a, regime); if (!G.length) return null;
  return (
    <div className="ar-gates ed-strip" style={{ gridTemplateColumns: `repeat(${Math.min(5, G.length)}, minmax(0, 1fr))` }}>
      {G.map((g) => (
        <div key={g.name} className={`ed-ck ar-g is-${g.state}`} title={g.why}>
          <div className="ed-ck-h"><span>{g.name}</span><span className="ed-pf">{GATE_WORD[g.state]}</span></div>
          <div className="ed-ck-v">{g.value}</div>
          {g.bar ? <Bullet v={g.bar.v} lo={g.bar.lo} hi={g.bar.hi} okLo={g.bar.okLo} okHi={g.bar.okHi} label={g.bar.label} /> : <div className="ar-nobar" />}
          <div className="ed-ck-w">{g.why}</div>
        </div>
      ))}
    </div>
  );
}

export function ArchPanel({ a, data, regime }: { a: ArchCand; data: ArchData | undefined; regime: string | undefined }) {
  const key = groupOf(a), g = GROUP_META[key], st = statusLabel(a), live = a.status === "TRIGGER_READY" || a.status === "STALK", flush = regime === "FLUSH", stale = staleTrigger(a);
  const lead = stale ? `${g.word}: ${STALE_WORD}.` : `${g.word}: ${SAY[a.status] ?? st.word.toLowerCase()}${live && a.trigger?.price != null ? `, ${plainTrigger(a)}, ${plainStop(a)}` : ""}.${live && flush ? " The market is in a flush: watch only, no new buys today." : ""}`;
  const exit = exitLine(a), sup = a.firstSupplyR;
  return (
    <>
      <div className="ed-verdict lp-verdict ar-verdict-box">
        <span className={`ed-stamp is-arch is-${st.armed ? "armed" : a.status.toLowerCase()}`} style={st.armed ? { ...armedStyle, fontSize: 18, padding: "6px 12px" } : undefined} title={st.tip}>{st.word}</span>
        <div className="ed-vtext"><div>{lead}<small className="lp-why">{a.why}</small></div></div>
      </div>
      <div className="lp-chiprow ar-badges">
        <span className="os-tag" title={`${g.word}. ${archDef(data ?? null, a)}`}>{g.tag}</span>
        {g.reg ? <EvidenceBadge id={g.reg} /> : <UntestedBadge tip={archDef(data ?? null, a) || "Untested: every cut-off is a provisional constant."} />}
        {a.dayCount != null && <span className="ar-day" title="Sessions since the setup's anchor day (results day, listing day or first pullback day).">day {a.dayCount}</span>}
        {(a.blocked ?? []).map((b) => <span key={b} className="ar-block" title="The engine blocks this setup today.">■ {b}</span>)}
      </div>
      {a.trigger?.price != null && a.stop?.price != null && !stale && (
        <div className="ed-levels lp-plan" title={`${a.trigger.why} · stop: ${a.stop.why}`}>
          <span><b>{rs(a.trigger.price)}</b> {a.status === "TRIGGER_READY" && a.trigger.type === "RECLAIM_CLOSE" ? "entry (reclaim close)" : "buy level"}</span>
          <span><b>{rs(a.stop.price)}</b> stop{a.riskPct != null ? ` (${a.riskPct}% below)` : ""}</span>
          <span><b>{sup != null ? capR(sup) : a.openSky ? "open sky" : "–"}</b> room to first supply</span>
        </div>
      )}
      <DualRuler a={a} />
      <Gates a={a} regime={regime} />
      <div className="ar-notes">
        {a.invalidations.length > 0 && <div className="ar-inv"><b>What would kill it:</b> {a.invalidations.map((i) => <span key={i.rule} className={i.hit ? "is-hit" : ""} title={i.hit ? "This has already happened." : "Has not happened."}>{i.hit ? "✖" : "○"} {invalWord(i.rule)}</span>)}</div>}
        {exit && <div className="ar-exit" title={a.exitPlan?.rule}><b>If it works:</b> {exit}</div>}
      </div>
    </>
  );
}
