/* CARDS v2 (8 Nov 2026, Opus): the stock card face. One question: "Should I act on this name tonight, and where exactly?"
   Hero line (report card + four sub-score bars + verdict with the mood), price ladder to scale, the mother/child chart, big buyers vs the
   stock's own normal, why it fired (coach lines, evidence words in hovers), exit rule in words, backdrop once, group line, older-signal ticks.
   Every number is the row's own (card prop) or read from a payload; nothing is recomputed into a new headline. Brief: design/ux_overhaul/briefs/V2_CARDS_2026-11.md */
import { useState } from "react";
import "./cards-v2.css";
import { subWord, SUB_LABEL, isWeakSub, explainer, rankBasisWords, exitRuleWords, bigBuyersLine, zBandWord, buyDistanceWords, COACHES, teacherName, type SubKind } from "@/lib/plain";
import { useThemeTellsMap, themeStateOf } from "@/lib/edges";
import { usePeDoc } from "@/components/pe/PeEngine";
import { usePins, toggleSymbol } from "@/lib/mylist";
import { useLeaders } from "@/lib/leaders";
import type { Row } from "@/lib/todaySlice";
import type { EdgeStock, Series } from "./EdgeDrawer";
import type { FpState } from "./footprint";
import type { CardHero } from "./StockCardHero";
import { MotherChild, inr, type Level } from "./MotherChild";
import { isCleanLook, WeeklyBaseLabel } from "@/views/clean/WeeklyBase";

interface Fired { setup_id: string; teacher: string; trigger?: number | null; stop?: number | null; exit_policy?: string | null; horizon?: number | null; evidence?: string[]; mechanism?: string; provisional?: boolean; grade?: { score?: number | null; passed?: string[] } | null }
interface PresRow { s: string; tier: string; chips?: string[]; catalystKey?: string | null; close_vs_dvwap120_pct?: number | null; dvwap120?: number | null; dvwap_chip_state?: string | null; deliv_z_20d?: number | null; ticket_z_20d?: number | null; backdrop_sentence?: string | null }
interface Kal { symbols: string[]; cols: Record<string, (number | null)[]>; window?: { last?: string } }

const whole = (v: number | null | undefined) => (v == null || !Number.isFinite(v) ? "–" : String(Math.round(v)));
const sgn = (v: number | null | undefined, n = 1) => (v == null || !Number.isFinite(v) ? "–" : `${v > 0 ? "+" : ""}${v.toFixed(n)}`);
const GREEN = "#2f7d4f", RUST = "#b3412b";

export function StockCardV2({ sym, r, e, card, S, FP, onGroup, onClose }: { sym: string; r: Row; e: EdgeStock; card: CardHero; S: Series | null | "none"; FP: FpState; onGroup: (n: string) => void; onClose: () => void }) {
  const TT = useThemeTellsMap();
  const teachers = usePeDoc<{ stocks?: Record<string, { fired?: Fired[] }> }>("teachers.json").doc;
  const pres = usePeDoc<{ rows?: PresRow[] }>("presence.json").doc;
  const kal = usePeDoc<Kal>("kalman.json").doc;
  const setups = usePeDoc<{ session?: string; stocks?: Record<string, { tp?: number | null; base?: string | null; basePivot?: number | null; rs?: number | null; plan?: { target?: number | null; rr?: number | null } | null }> }>("setups.json").doc;
  const LD = useLeaders();
  const pins = usePins();
  const [copied, setCopied] = useState(false);

  const fp = FP.status === "ok" ? FP.fp : null;
  const fired = teachers?.stocks?.[sym]?.fired ?? [];
  const pr = pres?.rows?.find((x) => x.s === sym) ?? null;
  const st = setups?.stocks?.[sym];
  const lv = card.levels ?? { px: r.px ?? null, pivot: e.pivot, stop: e.risk };
  const buy = lv.pivot ?? e.pivot, stop = lv.stop ?? e.risk, px = lv.px ?? e.c;
  const sell = card.target ?? st?.plan?.target ?? null, rr = card.rr ?? st?.plan?.rr ?? null;
  const dist = buyDistanceWords(px, buy);
  const d1 = r.ret["1D"];

  /* levels on the chart (words at the right edge) */
  const levels: Level[] = [
    { key: "buy", label: "buy point", short: "buy", y: buy, style: "solid", tone: "ink", hover: `Buy point ₹${inr(buy)}: the trigger of the desk row. Entry zone ₹${inr(e.zone[0])}–₹${inr(e.zone[1])}; above ₹${inr(e.stretch)} is stretched (more than 2 ADR).` },
    { key: "stop", label: "stop", short: "stop", y: stop, style: "dash", tone: "rust", hover: `Stop ₹${inr(stop)}: the trade is wrong below this.` },
  ];
  if (sell != null) levels.push({ key: "sell", label: "first sell", short: "sell", y: sell, style: "dot", tone: "green", hover: `First sell point ₹${inr(sell)} (the swing high in the plan).` });
  if (fp?.avwap?.event) levels.push({ key: "avwap-event", label: "AVWAP event", short: "event", y: fp.avwap.event.px, style: "dot", tone: "grey", hover: `Average price paid since the event day (${fp.avwap.event.date}): ₹${inr(fp.avwap.event.px)}.` });
  if (fp?.avwap?.baseLow) levels.push({ key: "avwap-base", label: "AVWAP base low", short: "base lo", y: fp.avwap.baseLow.px, style: "dot", tone: "grey", hover: `Average price paid since the base low (${fp.avwap.baseLow.date}): ₹${inr(fp.avwap.baseLow.px)}.` });

  /* Kalman line for the why hover */
  const ki = kal?.symbols?.indexOf(sym) ?? -1;
  const kc = (c: string) => (ki >= 0 ? kal?.cols?.[c]?.[ki] ?? null : null);
  const kalLine = ki >= 0 ? `Kalman: level ₹${inr(kc("L"))}, slope ${sgn((kc("T") ?? 0) * 100, 2)}% a session, ${kc("gate") ? "gate open" : "gate shut"}, trail ₹${inr(kc("trail"))} (${kal?.window?.last ?? "date not read"}).` : "Kalman: not computed for this name.";

  /* group line */
  const th = themeStateOf(TT, r.sub, sym);
  const exit = fired[0] ? exitRuleWords(fired[0].exit_policy, fired[0].horizon) : exitRuleWords(null);

  /* older signals: the five v1 tiles + trend template, base, RS line, momentum burst (full panels in LAB > Retired) */
  const L = LD?.stocks?.[sym];
  const ttOk = L ? L.tt.filter(([, ok]) => ok).length : st?.tp ?? null, ttN = L ? L.tt.length : 8;
  const ticks: [string, boolean | null, string][] = [
    ...e.checks.map(([name, ok, text]) => [name, ok, `${name}: ${text}`] as [string, boolean, string]),
    ["Trend template", ttOk == null ? null : ttOk >= ttN, `Trend template ${ttOk ?? "–"} of ${ttN}`],
    ["Base", L?.vcp ? !!L.vcp.ready : st?.base === "ready", `Base: ${L?.vcp?.ready ? "ready" : L?.vcp?.contracting ? "contracting" : st?.base ?? "not read"}${st?.basePivot ? `, pivot ₹${inr(st.basePivot)}` : ""}`],
    ["RS line", L ? !!(L.rsNh || L.rsBefore) : null, `RS line ${L?.rsChg20 != null ? `${sgn(L.rsChg20)}% in 20 sessions` : "not read"}${L?.rsBefore ? ", new high before price" : L?.rsNh ? ", new high" : ""}`],
    ["Momentum burst", L ? !!L.mb : null, L?.mb ? `Momentum burst ${sgn(L.mb.ch)}% on ${L.mb.d}` : "No momentum burst in 3 sessions"],
  ];

  const copy = () => {
    const txt = `${sym} BUY above ₹${inr(buy)} · stop ₹${inr(stop)}${sell != null ? ` · first sell ₹${inr(sell)}` : ""}${rr != null ? ` · ${rr.toFixed(1)}R` : ""}`;
    try { void navigator.clipboard?.writeText(txt).then(() => setCopied(true), () => setCopied(false)); } catch { /* clipboard blocked */ }
  };
  const parts = card.parts;
  const rows: [SubKind, number | null | undefined][] = [["base", parts?.base], ["nature", parts?.nature], ["readiness", parts?.readiness], ["presence", parts?.presence]];

  /* ladder scale */
  const lo = Math.min(stop, px) * 0.998, hi = Math.max(sell ?? buy * 1.05, px) * 1.002, P = (v: number) => `${(((v - lo) / (hi - lo)) * 100).toFixed(2)}%`;
  const strip = (fp?.strip ?? []).slice(-20);
  const lastOf = (k: "dvz" | "tz") => { for (let i = strip.length - 1; i >= 0; i--) { const v = strip[i]?.[k]; if (v != null && Number.isFinite(v)) return v; } return null; };
  const rowDate = setups?.session ? new Date(setups.session + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }) : null;
  const lastDate = S && S !== "none" ? S.d[S.d.length - 1] : null;

  return (
    <div className="scv" data-el="SC-FACE">
      <header className="scv-head">
        <h2>{sym}</h2>
        <span className="scv-px" title={`Last price in the price file${lastDate ? ` (${lastDate}${lastDate === "2026-11-08" ? ", Muhurat session" : ""})` : ""}; the ladder uses the desk row's close.`}>₹{inr(e.c)} <span style={{ color: d1 != null && d1 < 0 ? RUST : GREEN }}>{d1 == null ? "" : `${sgn(d1, 2)}% last session`}</span></span>
        <span className="scv-path">{r.sector} › {r.ind} › <button type="button" className="scv-link" onClick={() => onGroup(r.sub)}>{r.sub}</button></span>
        <span className="scv-acts">
          <button type="button" className="scv-pin" data-el="SC-PIN" onClick={() => toggleSymbol(sym)}>{pins.includes(sym) ? "Pinned" : "Pin to my list"}</button>
          <span data-act={card.verdict.startsWith("Ready") ? "1" : undefined}><button type="button" className="scv-copy" data-el="SC-COPY" onClick={copy}>{copied ? "Copied" : "Copy order"}</button></span>
          <button type="button" className="scv-close" onClick={onClose} aria-label="Close">Close ✕</button>
        </span>
      </header>

      <section className="scv-top">
        <div className="scv-hero" data-el="SC-HERO" data-card-score={card.score == null ? undefined : whole(card.score)} data-card-verdict={card.verdict} data-card-rank={card.rank ?? undefined}>
          <p className="scv-verdict">
            {card.score == null ? <span className="scv-grey">report card not computed for this name yet</span>
              : <span title={`${explainer("graded")} ${card.rank != null ? `Desk #${card.rank} · ` : ""}${rankBasisWords(true)}.`}><b className="scv-score">{whole(card.score)}</b><span className="scv-of">/100 report card</span></span>}
            <em>{card.verdict}</em>
          </p>
          {parts && <ul className="scv-subs" data-el="SC-SUBS" aria-label="Four sub-scores">
            {rows.map(([k, v]) => { const na = v == null || !Number.isFinite(v); const word = subWord(k, v as number, parts.presence_state);
              return <li key={k} className={(na ? "is-na " : "") + (isWeakSub(word) ? "is-weak" : "")} title={`${SUB_LABEL[k]}: ${na ? "not measured" : `${Math.round((v as number) * 100)} of 100`}`}>
                <span>{SUB_LABEL[k]}</span><i aria-hidden="true"><em style={{ width: `${na ? 0 : Math.max(0, Math.min(100, (v as number) * 100))}%` }} /></i><b>{word}</b></li>; })}
          </ul>}
        </div>
        <div className="scv-ladder" data-el="SC-LADDER">
          <div className="scv-nums">
            <span><small>buy point</small><b>₹{inr(buy)}</b></span>
            <span><small>stop</small><b style={{ color: RUST }}>₹{inr(stop)}</b></span>
            <span><small>first sell</small><b style={{ color: GREEN }}>{sell != null ? `₹${inr(sell)}` : "–"}</b></span>
            <span><small>reward : risk</small><b>{rr != null ? `${rr.toFixed(1)}R` : "–"}</b></span>
          </div>
          <div className="scv-scale" role="img" aria-label={`Risk ₹${inr(buy - stop)} below the buy point, reward ₹${sell != null ? inr(sell - buy) : "–"} above it, drawn to scale`}>
            <i className="is-risk" style={{ left: P(stop), width: `calc(${P(buy)} - ${P(stop)})` }} title={`Risk: ₹${inr(buy - stop)} a share (${(((buy - stop) / buy) * 100).toFixed(1)}%)`} />
            {sell != null && <i className="is-reward" style={{ left: P(buy), width: `calc(${P(sell)} - ${P(buy)})` }} title={`Reward to the first sell: ₹${inr(sell - buy)} a share (${(((sell - buy) / buy) * 100).toFixed(1)}%)`} />}
            <b className="is-buy" style={{ left: P(buy) }} />
            <span className="is-px" style={{ left: P(px) }} title={`Today ₹${inr(px)}`}>▼</span>
          </div>
          {dist && <p className="scv-dist" data-card-near={dist}><b>{dist}</b> <span className="scv-grey">at the {rowDate ?? "row's"} close ₹{inr(px)}</span></p>}
        </div>
      </section>

      {S === null ? <div className="scv-grey" aria-busy="true">Loading chart…</div> : S === "none" ? <div className="scv-grey">No price series for this name.</div>
        : <MotherChild S={S} fp={fp} levels={levels} eDate={e.eDate} basePivot={st?.basePivot ?? null} surges={(r.reactorHist ?? []) as [string, number, string][]} head={isCleanLook() ? <WeeklyBaseLabel sym={sym} /> : undefined} />}

      <section className="scv-low">
        <div className="scv-blk" data-el="SC-BIG">
          <h3>{bigBuyersLine(pr?.tier)}</h3>
          <Band label="delivery" vals={strip.map((x) => x.dvz)} now={lastOf("dvz")} hover={`Delivery value against the stock's own 20-session normal (z), last ${strip.length} sessions. Grey band = normal (−1 to +1).`} />
          <Band label="order size" vals={strip.map((x) => x.tz)} now={lastOf("tz")} hover={`Average ticket size against its own normal (z). Late strength today ${fp?.ls ?? "–"}.`} />
          <div className="scv-band" title="Close against the 120-session delivery-weighted average price (DVWAP120); computed only for names on the presence list.">
            <span>vs DVWAP120</span>
            {pr?.close_vs_dvwap120_pct != null ? <><svg width="120" height="14" aria-hidden="true"><line x1="60" x2="60" y1="0" y2="14" stroke="var(--grey-5)" /><circle cx={60 + Math.max(-58, Math.min(58, pr.close_vs_dvwap120_pct * 4))} cy="7" r="4" fill="var(--text)" /></svg><b>{sgn(pr.close_vs_dvwap120_pct)}%</b></>
              : <><svg width="120" height="14" aria-hidden="true" /><b className="scv-grey">not computed (not on the list)</b></>}
          </div>
          <div className="scv-band" title={pr?.chips?.join(" · ") ?? "No presence row for this name."}><span>deal buyers</span><svg width="120" height="14" aria-hidden="true" /><b className={pr ? "" : "scv-grey"}>{pr ? (pr.chips?.find((c) => /deal/i.test(c)) ?? (pr.catalystKey && pr.catalystKey !== "none" ? pr.catalystKey : "none on the list")) : "not computed (not on the list)"}</b></div>
        </div>
        <div className="scv-blk" data-el="SC-WHY">
          <h3>Why it fired</h3>
          {fired.length ? fired.slice(0, 4).map((f) => <p key={f.setup_id} className="scv-why" title={`${f.setup_id} · evidence ${f.evidence?.join(", ") || "none listed"} · grade ${f.grade?.score != null ? Math.round(f.grade.score * 100) : "–"} of 100${f.provisional ? " · provisional" : ""} · ${card.whyHover ?? ""}. ${kalLine}`}>
            <b>{COACHES.find((c) => c.id === f.teacher)?.name ?? teacherName(f.teacher)}:</b> {f.mechanism ?? f.setup_id.toLowerCase().replace(/_/g, " ")}</p>)
            : <p className="scv-why" title={`${card.whyHover ?? ""}. ${kalLine}`}>{card.why ?? "No coach rule fired for this name tonight."}</p>}
        </div>
        <div className="scv-blk" data-el="SC-EXIT">
          <h3>Exit</h3>
          <p className="scv-why" title={th ? `Group exit note: ${th.exit}. ${th.tip}` : "No group exit note."}>{exit}.</p>
        </div>
      </section>

      <p className="scv-backdrop" data-el="SC-BACKDROP" title="The market backdrop, levels L0 to L7, from the nightly state vector.">{card.backdrop ?? pr?.backdrop_sentence ?? "Backdrop not in any payload for this name."}</p>
      {th && <p className="scv-group" data-el="SC-GROUP" title={`Exit: ${th.exit}. ${th.tip}`}>Its group <button type="button" className="scv-link" onClick={() => onGroup(r.sub)}>{th.name}</button> {th.word.toLowerCase().startsWith("too few") ? "has" : "is"} {th.word.toLowerCase()} <span className="scv-grey">› open the theme card</span></p>}
      <p className="scv-ticks" data-el="SC-TICKS"><span>Older signals</span>
        {ticks.map(([n, ok, t]) => <i key={n} className={"scv-tick" + (ok ? " is-on" : ok === false ? "" : " is-na")} title={t} aria-label={t} />)}
        <span className="scv-grey">full panels in LAB › Retired</span></p>
    </div>
  );
}

/* one small multiple: last 20 z values as bars around zero, grey band = own normal (−1..+1) */
function Band({ label, vals, now, hover }: { label: string; vals: (number | null | undefined)[]; now: number | null; hover: string }) {
  const w = 120, h = 18, m = Math.max(2, ...vals.map((v) => Math.abs(v ?? 0))), Y = (v: number) => h / 2 - (v / m) * (h / 2 - 1), bw = w / Math.max(1, vals.length);
  return (
    <div className="scv-band" title={hover}>
      <span>{label}</span>
      {vals.length ? <svg width={w} height={h} aria-hidden="true"><rect x="0" y={Y(1)} width={w} height={Y(-1) - Y(1)} fill="var(--sunken)" />
        {vals.map((v, i) => v == null ? null : <rect key={i} x={i * bw + 0.5} y={Math.min(Y(0), Y(v))} width={Math.max(1, bw - 1.5)} height={Math.max(1, Math.abs(Y(v) - Y(0)))} fill={v >= 1 ? GREEN : v <= -1 ? RUST : "var(--grey-5)"} />)}</svg>
        : <svg width={w} height={h} aria-hidden="true" />}
      <b>{now == null ? "not measured" : `${zBandWord(now)} (${sgn(now)})`}</b>
    </div>
  );
}
