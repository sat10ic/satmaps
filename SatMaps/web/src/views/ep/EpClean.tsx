/* EP in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (not old blocks in new cards).
   Same documents and the same functions as the classic EP face (ep.json read once in EpScreen; epV2Data waffleGroups, epVerdict,
   multiples, yMax, buyRows, day2, day2History, brokeShare; deskData buildRibbon / tierHeadline), handed in, so no number can differ.
   Drawn by question: a tile row; how many recent jumps still hold as one stacked bar with a dot per name; what usually happens after a
   jump of each size as small multiples on one shared scale; the names that can still be bought as cards with real daily candles (jump
   day marked, the jump-day low as the stop, the buy zone as a band) plus every buyable name ranked by distance to its stop; how each
   jump is doing as sorted diverging bars since the jump with the day count; did the next day confirm as a two-part bar.
   The classic drawers (Full study, Read all values, Learn) sit unchanged in the last card. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { PHASE_WORDS } from "@/lib/plain";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { loadBars, type BarSet } from "@/lib/bars";
import { Card, Seg, Tile } from "@/views/desk/DeskClean";
import { useWidth } from "@/views/command/commandFace";
import { brokeShare, buyRows, day2, day2History, epVerdict, HORIZON_TICK, HORIZON_WORD, monYear, MOOD_ROUTER, multiples, N_MIN, SERIES_ORDER, sgn, STATE_PLAIN, waffleGroups, yMax, type EpLane, type HoldState, type Ladder, type Panel, type StudyRow } from "./epV2Data";
import { dm, ST_HOVER, TYPE_PLAIN, type MoodCal, type MState, type ShowF, type SortF, type StF, type Strip, type TypF } from "./EpV2";
import type { EpData, EpEvent } from "./EpScreen";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "@/views/command/command-clean.css";
import "./ep-clean.css";

const day = (iso?: string | null) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const PHASE_PLAIN: Record<string, string> = { BOUNCE: "rebounding" }; /* same rule as the classic band */
const ST_KEY: Record<HoldState, string> = { Holding: "hold", "Pulled back": "pb", Broken: "brk" };
const CARDS0 = 6;
const andJoin = (a: string[]) => (a.length <= 1 ? a.join("") : `${a.slice(0, -1).join(", ")} and ${a[a.length - 1]}`);

/* hover texts: the classic face's own sentences, character for character (verify_ep_clean.cjs compares them) */
const dotTitle = (e: EpEvent) => `${e.s}: jumped ${sgn(e.move, 0)}% on ${dm(e.d)} (${TYPE_PLAIN[e.type] ?? e.type}), ${STATE_PLAIN[e.state].toLowerCase()} today${e.actionable ? "; can still be bought" : ""}. Click for its chart.`;
const buyTitle = (e: EpEvent) => `${e.s}: ${STATE_PLAIN[e.state].toLowerCase()}. Today's close down to the jump-day low (the stop) is ${e.risk.toFixed(1)}%, or ${e.riskAdr?.toFixed(2) ?? "–"} usual daily moves (ADR). ${sgn(e.drift)}% since the jump-day close.${e.delayed ? ` Delayed jump: still holding on day ${e.age}.` : ""}`;
const holdTitle = (e: EpEvent) => `Today's close ₹${e.close.toFixed(1)} against the jump day: low ₹${e.l.toFixed(1)} (the stop), 70% line ₹${e.hold.toFixed(1)}, high ₹${e.h.toFixed(1)}.`;
const ndTitle = (e: EpEvent) => `${e.s}, jumped ${dm(e.d)}: ${e.ft ? "confirmed the next day" : e.ft === false ? "no confirmation the next day" : "next day not known"}`;

export interface EpCleanProps {
  D: EpData; list: EpEvent[];
  ds: Strip | null; cal: MoodCal | null; ms: MState | null; marketReady: boolean;
  eff: Mood | null; large: Mood | null; lane: EpLane | null;
  typ: TypF; setTyp: (v: TypF) => void; stF: StF; setStF: (v: StF) => void; show: ShowF; setShow: (v: ShowF) => void; sort: SortF; setSort: (v: SortF) => void; q: string; setQ: (v: string) => void;
  allStates: boolean; setAllStates: (b: boolean) => void; nGrp: number;
  callWord: (s: string) => string | null; hoverExtra: (s: string) => string;
  onOpen: (s: string) => void; drawers: ReactNode;
}

export function EpClean(p: EpCleanProps) {
  const { D, ds, cal, ms, eff, large, lane, onOpen } = p;
  const R = D.recent, C = D.counts;
  /* market band: same inputs as the classic Band */
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const effS = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, ds, router, phase]);
  const largeLine = `${tierHeadline(router, "large")}${phase ? ` · ${PHASE_PLAIN[phase] ?? PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}${typeof days === "number" ? ` · ${days} sessions since the washout` : ""}`;
  /* answers */
  const G = waffleGroups(R), nHold = G[0]!.items.length, nAct = R.filter((e) => e.actionable).length;
  const share = brokeShare(D.study.all as { brk20?: number; n20?: number } | null);
  const v = epVerdict(lane, eff), vl = epVerdict(lane, large);
  const buys = buyRows(R), nd = day2(R), ndYes = nd.filter((e) => e.ft).length;
  const above = R.filter((e) => e.drift > 0).length, best = [...R].sort((a, b) => b.drift - a.drift)[0] ?? null;
  const vlText = `8–12% jumps, sunny markets (large caps today): ${vl.word.charAt(0).toLowerCase()}${vl.word.slice(1).replace(/ in sunny markets$/, "")}`;
  const here = eff ? MOOD_ROUTER[eff] ?? null : null;
  const hereP = useMemo(() => multiples(D.study.ladder as unknown as Ladder, here ? [here] : []), [D, here]);
  const m20 = hereP.map((pp) => ({ pp, pt: pp.series[0]?.pts.find((x) => x.h === "D20") })).filter((x) => x.pt?.enough);
  const nm = (pp: Panel) => (pp.key === "burst" ? "no-gap bursts" : `${pp.label.replace(" gap day", "")} gaps`);
  const upN = m20.filter((x) => x.pt!.med! > 0).map((x) => nm(x.pp)), dnN = m20.filter((x) => x.pt!.med! <= 0).map((x) => nm(x.pp));
  const t2 = !eff ? "2 · What a jump of each size usually did next" : upN.length ? `2 · In ${eff} markets, ${andJoin(upN)} were up a month after the jump${dnN.length ? `; ${andJoin(dnN)} were down` : ""}` : `2 · In ${eff} markets, no jump size was up a month later`;

  return (
    <main className="dc ec" data-el="EC" data-screen="ep-clean">
      <header className="dc-head ec-head">
        <div className="ec-headl">
          <h1>Stocks that jumped on news</h1>
          <p className="ec-hero" data-el="EC-HERO">{`${nHold} of ${R.length} jumps from the last 60 sessions still hold; ${nAct} can still be bought.`}</p>
          {!p.marketReady ? <p className="dc-meta">Market read loading.</p> : !ds && !ms ? <p className="dc-meta" data-missing="1">Market read not built tonight.</p> :
            <p className="dc-meta" data-el="EC-META">{`${day(D.session)} close · `}<span data-el="EC-HEAD-SMALL" title={`Effective state ${effS ?? "not read"}: decision_strip.json state.effective_state = ${effS}; small_mid_state = ${ds?.state.small_mid_state}. Most EP names are small and mid caps, so this is the mood the study block reads.`}>{tierHeadline(effS, "small")}</span>{" · "}<span data-el="EC-HEAD-LARGE">{largeLine}</span></p>}
          <p className="ec-signal" data-el="EC-VERDICT" data-word={v.word} title={`Evidence ${v.evidence} · ${v.mood ?? "mood not read"}: EP gap 8–12% lane, decision_strip.json by_mood.${v.mood}: ${v.number}`}><b className={/^Works/.test(v.word) ? "is-up" : /^Not working/.test(v.word) ? "is-dn" : ""}>{v.word}</b>{` ${v.sentence}`}</p>
          <p className="ec-signal" data-el="EC-VERDICT-LARGE" title={`Evidence ${vl.evidence} · ${vl.mood ?? "mood not read"}: EP gap 8–12% lane, decision_strip.json by_mood.${vl.mood} (n ${vl.n ?? "–"}): ${vl.number}. Below 20 cases this reads "Not enough proof yet".`}>{vlText}</p>
        </div>
        <div className="cc-mood ec-mood" data-el="EC-MOOD">
          <p className="cc-mood-h">{`Large-cap mood, last ${cells.length} sessions`}</p>
          {cells.length > 1 ? <div className="dc-ribbon cc-ribbon" data-el="EC-RIBBON" data-n={cells.length} role="img" aria-label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`}>
            {cells.map((x) => <i key={x.date} className={`is-${x.mood ?? "none"}${x.today ? " is-today" : ""}`} data-date={x.date} data-mood={x.mood ?? ""} title={`${day(x.date)}: ${x.mood ?? "not recorded"}${x.today ? " (today)" : ""}`} />)}
          </div> : <p className="dc-empty">Mood history not built yet.</p>}
          <p className="dc-legend cc-mood-k"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span>today outlined</span></p>
        </div>
      </header>

      <div className="dc-tiles" data-el="EC-TILES">
        <Tile el="EC-T-HOLD" tone="teal" label="Still holding" value={<>{nHold}<small>{` of ${R.length}`}</small></>} sub="jumps from the last 60 sessions above 70% of the jump-day range and the 20-day average" />
        <Tile el="EC-T-PB" label="Pulled back" value={G[1]!.items.length} sub="slipped under the 70% line or the 20-day average, still above the jump-day low" />
        <Tile el="EC-T-BRK" tone="amber" label="Gave it all back" value={G[2]!.items.length} sub={share ? `closed under the jump-day low; in the past, ${share}` : "closed under the jump-day low"} />
        <Tile el="EC-T-BUY" tone="teal" label="Can still buy" value={C.actionable} sub="within 1 usual day's move of the jump-day close, or a late jump still holding" />
        <Tile el="EC-T-D2" label="Confirmed next day" value={<>{ndYes}<small>{` of ${nd.length}`}</small></>} sub="jumps from the last 10 sessions" />
        <Tile el="EC-T-LATE" label="Late jumps holding" value={C.delayed} sub={`still holding on day ${D.rules.dEpMin}–${D.rules.dEpMax} after the jump`} />
      </div>

      <div className="dc-grid">
        <Card el="EC-HOLDC" span="is-5" title={`1 · ${nHold} of ${R.length} recent jumps still hold; ${G[2]!.items.length} gave it all back`}
          sub="Every stock that jumped in the last 60 sessions, by where today's close sits against its jump day · click a part of the bar to show only those in card 4">
          <Holders R={R} share={share} stF={p.stF} setStF={p.setStF} onOpen={onOpen} />
        </Card>

        <Card el="EC-MULTC" span="is-7" title={t2}
          sub={`Typical (median) return after buying at the next day's open, from the next day to 3 months · one shared scale · shaded = gain or loss against zero · hollow dot = fewer than ${N_MIN} past jumps`}
          side={<Seg value={p.allStates ? "all" : "here"} set={(k) => p.setAllStates(k === "all")} options={[["here", "This mood"], ["all", "Every mood"]]} label="Which market moods" />}>
          <Multiples ladder={D.study.ladder as unknown as Ladder} eff={eff} allStates={p.allStates} />
        </Card>

        <Card el="EC-BUYC" span="is-12" title={buys.length ? `3 · ${buys.length} jumps can still be bought; ${buys[0]!.s} is closest to its stop, ${buys[0]!.risk.toFixed(0)}% below today's close` : "3 · None can be bought today"}
          sub="Daily candles · shaded column = the jump day · teal band = buy zone, within 1 usual day's move of the jump-day close · dashed amber line = the jump-day low, the stop">
          <BuyCards rows={buys} onOpen={onOpen} />
          <BuyList rows={buys} onOpen={onOpen} />
        </Card>

        <Card el="EC-LISTC" span="is-12" title={best ? `4 · ${above} of ${R.length} jumps are above their jump-day close; ${best.s} has gained the most, ${sgn(best.drift)}%` : "4 · How each jump is doing"}
          sub="Each bar = change since the jump-day close, to today · teal = above it, amber = below it · dot = hold state today, ring = can still be bought">
          <JumpBars p={p} />
        </Card>

        <Card el="EC-D2C" span="is-12" title={`5 · ${ndYes} of ${nd.length} jumps from the last 10 sessions were confirmed the next day`}
          sub="Confirmed = the day after the jump closed higher, on at least half the jump day's volume, in the top half of its range">
          <NextDay R={R} rows={D.study.rows as StudyRow[]} onOpen={onOpen} />
        </Card>

        <Card el="EC-MORE" span="is-12" title="Explain this screen" sub="The full study, every count and how a jump is found">
          <div className="ec-drawers">{p.drawers}</div>
        </Card>
      </div>
      <p className="dc-foot">Analytics tool — not investment advice and not research. Levels are computed from end-of-day public data.</p>
    </main>
  );
}

/* ---------- 1 · one stacked bar, then a dot per name for each state ---------- */
function Holders({ R, share, stF, setStF, onOpen }: { R: EpEvent[]; share: string | null; stF: StF; setStF: (v: StF) => void; onOpen: (s: string) => void }) {
  const G = waffleGroups(R), t = Math.max(1, R.length);
  return (
    <div className="ec-hold" data-el="EC-HOLD">
      <div className="ec-sbar" role="group" aria-label="Recent jumps by hold state">
        {G.map((g) => (
          <button key={g.state} type="button" className={`ec-seg is-${ST_KEY[g.state]}${stF === g.state ? " is-on" : ""}`} data-group={g.state} data-count={g.items.length} data-ringed={g.ringed} aria-pressed={stF === g.state} style={{ width: `${(100 * g.items.length) / t}%` }}
            onClick={() => setStF(stF === g.state ? "all" : g.state)}
            title={`${ST_HOVER[g.state]}${g.state === "Broken" && share ? ` History: ${share}.` : ""} ${g.ringed} of these can still be bought. Click to show only these in the list.`}>{g.items.length}</button>
        ))}
      </div>
      <ul className="ec-groups">
        {G.map((g) => (
          <li key={g.state} className={`ec-grp is-${ST_KEY[g.state]}`} data-group={g.state}>
            <span className="ec-gl"><b>{g.items.length}</b><span data-share="label">{` ${g.label.toLowerCase()}`}</span><em>{g.ringed ? `${g.ringed} can still be bought` : ""}</em></span>
            <span className="ec-dots">{g.items.map((e) => <button key={e.s + e.d} type="button" className={`ec-dot is-${ST_KEY[e.state]}${e.actionable ? " is-ring" : ""}`} data-sym={e.s} data-ring={e.actionable ? "1" : "0"} aria-label={`${e.s}, ${STATE_PLAIN[e.state]}`} title={dotTitle(e)} onClick={() => onOpen(e.s)} />)}</span>
          </li>
        ))}
      </ul>
      <p className="dc-legend ec-key"><span><i className="ec-k-hold" />holding: above 70% of the jump day and the 20-day average</span><span><i className="ec-k-pb" />pulled back</span><span><i className="ec-k-brk" />gave it back: under the jump-day low</span><span><i className="ec-k-ring" />ring = can still be bought</span></p>
      <p className="ec-act" data-el="EC-ACTION">Watch the ones still holding.</p>
    </div>
  );
}

/* ---------- 2 · small multiples on one shared scale ---------- */
const MH = 170, ML = 36, MR = 14, MT = 8, MB = 22;
function MultPanel({ pp, ym }: { pp: Panel; ym: number }) {
  const [ref, MW] = useWidth<HTMLDivElement>(220);
  const x = (i: number) => ML + (i / 5) * (MW - ML - MR), y = (val: number) => MT + ((ym - Math.max(-ym, Math.min(ym, val))) / (2 * ym)) * (MH - MT - MB);
  const main = pp.series[0], m = main?.pts.find((q) => q.h === "D20");
  return (
    <div className={`ec-mp${pp.lane ? " is-lane" : ""}`} data-panel={pp.key} data-series={pp.series.length}>
      <p className="ec-mph"><b>{pp.label}</b>{pp.lane && <em data-share="label">the setup TONIGHT tracks</em>}</p>
      <p className={`ec-mpv${m?.enough ? (m.med! > 0 ? " is-up" : " is-dn") : ""}`} data-d20={m?.med ?? ""}>{!main ? "no past jumps in this mood" : m?.enough ? `1 month later: ${sgn(m.med)}%` : `1 month later: fewer than ${N_MIN} past jumps`}</p>
      <div ref={ref} className="ec-mbox">
        <svg width={MW} height={MH} viewBox={`0 0 ${MW} ${MH}`} className="ec-msvg" role="img" aria-label={`${pp.label}: median return after buying at the next open, next day to 3 months`}>
          <line x1={ML} x2={MW - MR} y1={y(0)} y2={y(0)} className="ec-zero" />
          <text x={ML - 4} y={MT + 9} className="ec-tick" textAnchor="end">{`+${ym}%`}</text><text x={ML - 4} y={y(0) + 4} className="ec-tick" textAnchor="end">0</text><text x={ML - 4} y={MH - MB} className="ec-tick" textAnchor="end">{`−${ym}%`}</text>
          {["D1", "D3", "D5", "D10", "D20", "D60"].map((h, i) => (MW < 300 && (h === "D3" || h === "D10")) ? null : <text key={h} x={x(i)} y={MH - 4} className="ec-tick" textAnchor="middle">{HORIZON_TICK[h]}</text>)}
          {pp.series.map((s, si) => {
            const pts = s.pts.map((q, i) => ({ ...q, i })).filter((q) => q.med != null && q.n > 0), solid = pts.filter((q) => q.enough);
            const area = si === 0 && solid.length > 1 ? `M${x(solid[0]!.i)},${y(0)} ${solid.map((q) => `L${x(q.i)},${y(q.med!)}`).join(" ")} L${x(solid[solid.length - 1]!.i)},${y(0)} Z` : null;
            return (
              <g key={s.router} className={`ec-ser s-${s.router.toLowerCase()}${si ? " is-other" : ""}`} data-router={s.router}>
                {area && <><clipPath id={`ecu-${pp.key}`}><rect x={0} y={0} width={MW} height={y(0)} /></clipPath><clipPath id={`ecd-${pp.key}`}><rect x={0} y={y(0)} width={MW} height={MH} /></clipPath>
                  <path d={area} className="ec-area-up" clipPath={`url(#ecu-${pp.key})`} /><path d={area} className="ec-area-dn" clipPath={`url(#ecd-${pp.key})`} /></>}
                {solid.length > 1 && <polyline points={solid.map((q) => `${x(q.i)},${y(q.med!)}`).join(" ")} className="ec-line" />}
                {pts.map((q) => <circle key={q.h} cx={x(q.i)} cy={y(q.med!)} r={q.enough ? 3.4 : 3} className={q.enough ? "ec-pt" : "ec-pt is-thin"} data-n={q.n} data-h={q.h} data-med={q.med!}><title>{`${pp.label}, ${s.word}, ${HORIZON_WORD[q.h]}: median ${sgn(q.med, 2)}% from the next-day open${q.win != null ? `, ${q.win}% of jumps up` : ""} (n ${q.n})${q.enough ? "" : ` · fewer than ${N_MIN} cases: not enough to read`}`}</title></circle>)}
              </g>
            );
          })}
          {!pp.series.length && <text x={MW / 2} y={y(0) - 6} className="ec-tick" textAnchor="middle">no cases</text>}
        </svg>
      </div>
    </div>
  );
}
function Multiples({ ladder, eff, allStates }: { ladder: Ladder | null; eff: Mood | null; allStates: boolean }) {
  const here = eff ? MOOD_ROUTER[eff] ?? null : null;
  const routers = allStates ? [...SERIES_ORDER] : here ? [here] : [];
  const panels = useMemo(() => multiples(ladder, routers), [ladder, routers.join(",")]); // eslint-disable-line react-hooks/exhaustive-deps
  const ym = yMax(panels);
  const win = `${monYear(ladder?.sample_window?.from)}–${monYear(ladder?.sample_window?.to)}`;
  return (
    <div className="ec-mult" data-el="EC-MULT" data-view={allStates ? "all" : "state"}>
      <p className="ec-rh" data-el="EC-MULT-SCOPE" title={`Which jumps: ep.json study.ladder: jumps shaped like an EP (news or not), bought at the next session's open, median return to each horizon. 'Bumpy' = the ladder's CHOPPY market-state cell, which also holds washout days (stormy is not split out yet). Sample ${ladder?.sample_window?.from ?? "?"} to ${ladder?.sample_window?.to ?? "?"}. Hollow dots: fewer than ${N_MIN} jumps. Full table with every cohort and entry in Full study.`}>
        {allStates ? `all states · each mood its own line · ${win}` : here ? `in this state · bumpy (choppy days) · bought at the next open · ${win}` : `mood not read · ${win}`}
      </p>
      <div className="ec-mgrid">{panels.map((pp) => <MultPanel key={pp.key} pp={pp} ym={ym} />)}</div>
      <p className="dc-legend ec-key"><span><i className="ec-k-line" />bumpy (choppy days)</span>{allStates && <><span><i className="ec-k-line is-sunny" />sunny</span><span><i className="ec-k-line is-unk" />mood not read or not recorded</span></>}<span><i className="ec-k-thin" />{`fewer than ${N_MIN} past jumps`}</span><span><i className="ec-k-up" />above zero</span><span><i className="ec-k-dn" />below zero</span><span>1d next day · 1w a week · 1m a month · 3m three months</span></p>
    </div>
  );
}

/* ---------- 3 · buyable names: candle cards, then every buyable name by distance to its stop ---------- */
function BuyCards({ rows, onOpen }: { rows: EpEvent[]; onOpen: (s: string) => void }) {
  const [all, setAll] = useState(false);
  const shown = all ? rows : rows.slice(0, CARDS0);
  const [sets, setSets] = useState<Record<string, BarSet | null>>({});
  const key = shown.map((e) => e.s).join(",");
  useEffect(() => { let live = true; shown.forEach((e) => { void loadBars(e.s, e.close).then((b) => { if (live) setSets((q) => ({ ...q, [e.s]: b })); }); }); return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  if (!rows.length) return <p className="dc-empty" data-el="EC-BUY">None can be bought today: no jump sits near its jump-day close.</p>;
  return (
    <div data-el="EC-CARDS" data-n={rows.length} data-shown={shown.length}>
      <div className="ec-cards">{shown.map((e, i) => <BuyCard key={e.s} e={e} rank={i + 1} set={sets[e.s]} onOpen={onOpen} />)}</div>
      <p className="dc-legend ec-key"><span><i className="ec-k-jday" />the jump day</span><span><i className="ec-k-zone" />buy zone: within 1 usual day's move of the jump-day close</span><span><i className="ec-k-stop" />stop: the jump-day low</span><span><i className="ec-k-up ec-sq" />up day</span><span><i className="ec-k-down ec-sq" />down day</span>
        {rows.length > CARDS0 && <button type="button" className="dc-ghost" data-el="EC-CARDS-MORE" onClick={() => setAll(!all)}>{all ? `show the closest ${CARDS0} only` : `+${rows.length - CARDS0} more: a chart for all ${rows.length}`}</button>}</p>
    </div>
  );
}
function BuyCard({ e, rank, set, onOpen }: { e: EpEvent; rank: number; set: BarSet | null | undefined; onOpen: (s: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(200);
  const all = set?.bars ?? [], ji0 = all.findIndex((b) => b.t === e.d);
  const start = Math.max(0, Math.min(all.length - 30, ji0 >= 0 ? ji0 - 8 : all.length - 40));
  const bars = all.slice(start), n = bars.length, ji = ji0 >= 0 ? ji0 - start : -1;
  const zLo = e.c * (1 - e.adrNow / 100), zHi = e.c * (1 + e.adrNow / 100); /* entryAdr rule in build_ep.py: |close / jump-day close − 1| within 1 ADR */
  const H = 120, lo = n ? Math.min(...bars.map((b) => b.l), e.l, zLo) : 0, hi = n ? Math.max(...bars.map((b) => b.h), zHi) : 1;
  const step = n ? W / n : 1, bw = Math.max(1.5, step * 0.62), X = (i: number) => (i + 0.5) * step, Y = (val: number) => 6 + (1 - (val - lo) / (hi - lo || 1)) * (H - 12);
  const zx = ji >= 0 ? X(ji) - step / 2 : 0;
  return (
    <div className={`ec-card is-${ST_KEY[e.state]}`} data-el="EC-CARD" data-sym={e.s} data-rank={rank} data-risk={e.risk} data-risk-adr={e.riskAdr ?? ""} data-drift={e.drift} data-age={e.age} data-delayed={e.delayed ? "1" : "0"} data-kind={set?.kind ?? (set === null ? "none" : "loading")} data-bars={n} data-jday={ji >= 0 ? "1" : "0"} title={buyTitle(e)}>
      <div className="ec-card-h"><span className="ec-rk">{rank}</span><button type="button" className="tn-sym ec-csym" onClick={() => onOpen(e.s)}>{e.s}</button><em className={`ec-st is-${ST_KEY[e.state]}`}>{STATE_PLAIN[e.state]}</em></div>
      <div className="ec-cchart" ref={ref}>
        {n ? <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${e.s}: last ${n} daily ${set!.kind === "ohlc" ? "candles" : "close-to-close bars"}, jump day ${day(e.d)}`}>
          <title>{`${e.s}: ${n} sessions to ${day(bars[n - 1]?.t)} · jump day ${day(e.d)}: low ₹${e.l}, high ₹${e.h}, close ₹${e.c} · buy zone ₹${zLo.toFixed(1)}–₹${zHi.toFixed(1)} · source ${set!.src}`}</title>
          {ji >= 0 && <rect className="ec-jday" x={zx} y={0} width={step} height={H} />}
          <rect className="ec-zone" x={ji >= 0 ? zx : 0} width={Math.max(0, W - (ji >= 0 ? zx : 0))} y={Y(zHi)} height={Math.max(1, Y(zLo) - Y(zHi))} />
          <line className="ec-stop" x1={0} x2={W} y1={Y(e.l)} y2={Y(e.l)} />
          {bars.map((b, i) => { const up = b.c >= b.o; return <g key={b.t} className={`dc-cdl ${up ? "is-up" : "is-down"}`}>
            {b.h > Math.max(b.o, b.c) || b.l < Math.min(b.o, b.c) ? <line x1={X(i)} x2={X(i)} y1={Y(b.h)} y2={Y(b.l)} /> : null}
            <rect x={X(i) - bw / 2} width={bw} y={Y(Math.max(b.o, b.c))} height={Math.max(1, Math.abs(Y(b.o) - Y(b.c)))} /></g>; })}
          <text className="ec-slab" x={W - 3} y={Y(e.l) + 13} textAnchor="end">{`stop ₹${Math.round(e.l)}`}</text>
        </svg> : set === null ? <p className="dc-empty">No daily prices in this copy.</p> : <p className="dc-empty">Loading prices…</p>}
      </div>
      <p className="ec-cnum">
        <span data-share="label"><b><N t={`${e.risk.toFixed(0)}%`} fs={15} /></b>to the stop today</span>
        <span data-share="label"><b className={e.drift >= 0 ? "is-up" : "is-dn"}><N t={`${sgn(e.drift)}%`} fs={15} /></b>since the jump day</span>
        <span data-share="label"><b>{`day ${e.age}`}</b>{e.delayed ? "late jump, holding" : "since the jump"}</span>
      </p>
    </div>
  );
}
const NEAR = 1;
/* a bare value drawn as a small svg label (the classic face's rule: a bare percentage sits inside a chart, its window in the row or card) */
function N({ t, fs = 13, end }: { t: string; fs?: number; end?: boolean }) {
  const w = Math.ceil(t.length * fs * 0.62) + 2, h = Math.round(fs * 1.3);
  return <svg className="ec-n" width={w} height={h} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={t}><text x={end ? w : 0} y={Math.round(fs * 1.02)} textAnchor={end ? "end" : "start"} style={{ fontSize: fs }}>{t}</text></svg>;
}
function BuyList({ rows, onOpen }: { rows: EpEvent[]; onOpen: (s: string) => void }) {
  if (!rows.length) return null;
  const mx = Math.max(2, ...rows.map((e) => e.riskAdr ?? 0)), X = (val: number) => `calc(6px + (100% - 12px) * ${(Math.min(mx, Math.max(0, val)) / mx).toFixed(4)})`, Wd = (val: number) => `calc((100% - 12px) * ${(Math.min(mx, Math.max(0, val)) / mx).toFixed(4)})`;
  return (
    <div className="ec-buyl" data-el="EC-BUY">
      <h3 className="dc-h3 ec-h3" data-rank-header>{`All ${rows.length}, ranked by stop distance, closest first · all states (no per-mood data yet)`}</h3>
      <div className="ec-brow ec-brow-h" aria-hidden="true"><span>#</span><span>stock</span><span>distance to the stop in usual daily moves · shaded = within 1</span><span>since the jump day</span><span>age</span></div>
      <ol className="ec-blist" style={{ ["--ec-rows" as string]: Math.ceil(rows.length / 3) }}>
        {rows.map((e, i) => (
          <li key={e.s} className={`ec-brow is-${ST_KEY[e.state]}`} data-sym={e.s} data-rank={i + 1} data-risk-adr={e.riskAdr ?? ""} data-risk={e.risk} data-drift={e.drift} data-delayed={e.delayed ? "1" : "0"} title={buyTitle(e)}>
            <span className="ec-rk">{i + 1}</span>
            <button type="button" className="tn-sym" onClick={() => onOpen(e.s)}>{e.s}</button>
            <span className="ec-btrack"><i className="ec-bnear" style={{ width: Wd(NEAR) }} /><i className="ec-bstop" /><i className="ec-bline" style={{ width: Wd(e.riskAdr ?? 0) }} /><i className="ec-bdot" style={{ left: X(e.riskAdr ?? 0) }} /><b className={(e.riskAdr ?? 0) / mx > 0.4 ? "is-l" : ""} style={{ left: X(e.riskAdr ?? 0) }}><N t={`${e.risk.toFixed(0)}%`} fs={12} /></b></span>
            <span className={`ec-bv ${e.drift >= 0 ? "is-up" : "is-dn"}`}><N t={`${sgn(e.drift)}%`} end /></span>
            <span className="ec-bage">{`day ${e.age}`}{e.delayed && <em> · late</em>}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

/* ---------- 4 · every jump: diverging bars since the jump, sorted ---------- */
type Ord = "drift" | SortF;
const ORD_WORD: Record<Ord, string> = { drift: "most gained since the jump", new: "newest first", gap: "biggest jump", vol: "most volume" };
function JumpBars({ p }: { p: EpCleanProps }) {
  const [ord, setOrd] = useState<Ord>("drift");
  const R = p.D.recent, C = p.D.counts;
  const rows = useMemo(() => (ord === "drift" ? [...p.list].sort((a, b) => b.drift - a.drift) : p.list), [p.list, ord]);
  const dmx = Math.max(5, ...R.map((e) => Math.abs(e.drift)));
  const W = (val: number) => `${(Math.min(dmx, Math.abs(val)) / dmx) * 50}%`;
  return (
    <div className="ec-jl" data-el="EC-LIST">
      <div className="ec-filters">
        <Seg value={p.stF} set={p.setStF} label="Hold state" options={[["all", "Any state"], ["Holding", "Holding"], ["Pulled back", "Pulled back"], ["Broken", "Gave it back"]]} />
        <Seg value={p.typ} set={p.setTyp} label="Which jumps" options={[["all", "All jumps"], ["EP", "On news"], ["Thrust", "Without news"]]} />
        <Seg value={p.show} set={p.setShow} label="Show" options={[["all", "Show all"], ["act", `Can still buy (${C.actionable})`], ["grp", `Strongest groups (${p.nGrp})`]]} />
        <Seg value={ord} set={(k) => { setOrd(k); if (k !== "drift") p.setSort(k); }} label="Sort" options={[["drift", "Since the jump"], ["new", "Newest"], ["gap", "Biggest jump"], ["vol", "Most volume"]]} />
        <input className="ec-find" placeholder="find a stock" aria-label="Find a stock" value={p.q} onChange={(e) => p.setQ(e.target.value)} />
      </div>
      <p className="ec-rh" data-rank-header>{`sorted by ${ORD_WORD[ord]} · ${p.list.length} of ${R.length} · last 60 sessions · all states (no per-mood data yet)`}</p>
      <div className="ec-jrow ec-jrow-h" aria-hidden="true"><span /><span>stock</span><span className="ec-jax"><b>← below the jump-day close</b><b>above →</b></span><span>since</span><span>age</span><span>jump</span></div>
      <ol className="ec-jlist" style={{ ["--ec-rows" as string]: Math.max(1, Math.ceil(rows.length / 2)) }}>
        {rows.map((e) => {
          const cw = p.callWord(e.s);
          return (
            <li key={e.s + e.d} className={`ec-jrow is-${ST_KEY[e.state]}`} data-sym={e.s} data-state={e.state} data-act-row={e.actionable ? "1" : "0"} data-drift={e.drift} data-age={e.age} data-move={e.move} data-hold={holdTitle(e)}
              title={`${e.s}: jumped ${sgn(e.move, 0)}% on ${dm(e.d)} ${TYPE_PLAIN[e.type] ?? ""}${e.tag ? ` (${e.tag})` : ""}, ${e.rvol.toFixed(0)}× normal volume. ${ST_HOVER[e.state]}${e.actionable ? " Can still be bought." : ""}${cw ? ` Call word: ${cw}.` : ""}${p.hoverExtra(e.s)}`}>
              <i className={`ec-jdot is-${ST_KEY[e.state]}${e.actionable ? " is-ring" : ""}`} title={holdTitle(e)} />
              <button type="button" className="tn-sym" onClick={() => p.onOpen(e.s)}>{e.s}</button>
              <span className="ec-jtrack"><i className="ec-j0" /><i className={`ec-jbar ${e.drift >= 0 ? "is-up" : "is-dn"}`} style={e.drift >= 0 ? { left: "50%", width: W(e.drift) } : { right: "50%", width: W(e.drift) }} /></span>
              <span className={`ec-jv ${e.drift >= 0 ? "is-up" : "is-dn"}`}><N t={`${sgn(e.drift)}%`} end /></span>
              <span className="ec-jage">{`day ${e.age}`}</span>
              <span className="ec-jmv"><N t={`${sgn(e.move, 0)}%`} fs={12} />{" jump"}</span>
            </li>
          );
        })}
      </ol>
      {!p.list.length && <p className="dc-empty">No jumps match. Clear the filters.</p>}
      <p className="dc-legend ec-key"><span><i className="ec-k-hold" />holding</span><span><i className="ec-k-pb" />pulled back</span><span data-share="label"><i className="ec-k-brk" />gave it back</span><span><i className="ec-k-ring" />can still be bought</span><span>day N = sessions since the jump · jump = the jump day's move</span></p>
    </div>
  );
}

/* ---------- 5 · did the next day confirm: two-part bar, the names, then what history says a month later ---------- */
function NextDay({ R, rows, onOpen }: { R: EpEvent[]; rows: StudyRow[]; onOpen: (s: string) => void }) {
  const D = day2(R), yes = D.filter((e) => e.ft), no = D.filter((e) => !e.ft), H = day2History(rows);
  const t = Math.max(1, D.length);
  const mx = Math.max(5, Math.abs(H?.yes.med ?? 0), Math.abs(H?.no.med ?? 0));
  return (
    <div className="ec-nd" data-el="EC-D2">
      <div className="ec-ndl">
        <div className="ec-nbar" role="img" aria-label={`${yes.length} of ${D.length} recent jumps confirmed the next day`}>
          <span className="is-yes" data-n={yes.length} style={{ width: `${(100 * yes.length) / t}%` }}>{`${yes.length} confirmed`}</span>
          <span className="is-no" data-n={no.length} style={{ width: `${(100 * no.length) / t}%` }}>{`${no.length} not confirmed`}</span>
        </div>
        <div className="ec-nnames">
          {D.map((e) => <button key={e.s + e.d} type="button" className={`ec-nname${e.ft ? " is-yes" : ""}`} data-sym={e.s} data-ft={e.ft ? "1" : "0"} title={ndTitle(e)} onClick={() => onOpen(e.s)}>{e.s}<em>{`day ${e.age}`}</em></button>)}
        </div>
        <p className="dc-legend ec-key"><span><i className="ec-k-hold" />confirmed</span><span><i className="ec-k-pb" />no confirmation</span><span>day N = sessions since the jump, newest first</span></p>
      </div>
      <div className="ec-ndr">
        <h3 className="dc-h3 ec-h3">What history says, 1 month later</h3>
        {H ? <>
          <div className="ec-ndbars" data-el="EC-NDBARS" title={`ep.json study.rows "Second day": returns measured from the day-2 close, median at 20 sessions. Confirmed n ${H.yes.n}, not confirmed n ${H.no.n}.`}>
            {([["confirmed", H.yes.med, H.yes.n], ["not confirmed", H.no.med, H.no.n]] as const).map(([w, val, n]) => (
              <div key={w} className="ec-ndrow" data-k={w} data-med={val ?? ""}>
                <span>{w}</span>
                <span className="ec-ndt"><i className="ec-j0" />{val != null && <i className={`ec-jbar ${val >= 0 ? "is-up" : "is-dn"}`} style={val >= 0 ? { left: "50%", width: `${(Math.abs(val) / mx) * 50}%` } : { right: "50%", width: `${(Math.abs(val) / mx) * 50}%` }} />}</span>
                <b className={val != null && val >= 0 ? "is-up" : "is-dn"}><N t={`${sgn(val)}%`} end /></b><em>{`${n ?? "–"} past jumps, at 1 month`}</em>
              </div>
            ))}
          </div>
          <p className="ec-ndsay" data-el="EC-NDSAY">{H.sentence}<span>{" · all states (no per-mood data yet)"}</span></p>
        </> : <p className="dc-empty">Next-day history not in the study yet.</p>}
      </div>
    </div>
  );
}
