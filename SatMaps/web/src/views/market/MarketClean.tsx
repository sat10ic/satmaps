/* MARKET in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (not old blocks in new cards).
   The weather page: where is the market, and is it changing? Same documents and the same lib functions as the classic face
   (MarketV2Face + marketV2Data: ribbonWithGaps, riverDays, risersWon, holdDots/holdState, gaugeCells, backdropCells, sectorRows,
   industryBars, cashBars, tierBars, blockBars, betsSeries/betsCover, calendarShort/Line, specialSessions), so no number can differ
   between the looks. Every datapoint of the classic face is here: a tile row, the mood ribbon in the header, rise/fall columns and the
   50-day line, will-it-hold odds with the sessions since the sharp fall, the nine readings on their own scales with the 20/50/200-day
   marks on one scale, the backdrop layers, sectors as a heat strip, industries as bars around "half up", who is buying as diverging
   bars. The classic drawers sit unchanged in the last card. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { tierHeadline, MOOD_OF_STATE, PHASE_WORD, STATE_WORD, type Mood } from "@/lib/deskData";
import {
  backdropCells, betsCover, betsSeries, blockBars, calendarLine, calendarShort, cashBars, holdDots, holdState, industryBars, ribbonWithGaps, riverDays, risersWon, sectorRows, specialSessions, tierBars,
  type RiverDay, type Special,
} from "./marketV2Data";
import { dayWord, gaugeCells, SCOPE, SHORT_SECTOR, spWord, type V2Docs } from "./MarketV2Face";
import { Card, Tile } from "@/views/desk/DeskClean";
import { BreadthLine, type MonitorFile } from "@/views/desk/DeskForms";
import { TipProvider } from "@/views/desk/dash";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "./market-clean.css";

type Obj = Record<string, unknown>;
const get = (o: unknown, ...p: string[]): unknown => p.reduce<unknown>((a, k) => (a && typeof a === "object" ? (a as Obj)[k] : undefined), o);
const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : null);
const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const sgn = (v: number | null | undefined, d = 0) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d })}`);
const fmt = (v: number | null | undefined, d = 0) => (v == null ? "–" : v.toFixed(d));
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;
const toneOfMood = (m: string | null | undefined): "teal" | "amber" | "ink" => (m === "sunny" ? "teal" : m === "stormy" ? "amber" : "ink");
/* scope words: none of MARKET's lists or charts has per-mood data in the payload (classic: SCOPE), said in plain words */
const SCOPE_WORDS = "every market state together (no per-mood data yet)";
function Scope() { return <span className="mc-scope" data-scope="1" data-share="label" title={SCOPE}>{SCOPE_WORDS}</span>; }

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}

export function MarketClean({ docs, explain, drawers, footer, onNav }: { docs: V2Docs; explain: string; drawers: ReactNode; footer: ReactNode; onNav: (t: string) => void }) {
  const small = useSmall();
  const { ms, ds, cal, mon, flow, fresh } = docs;
  /* the same reads as MarketV2Face */
  const router = String(get(ms, "router", "state", "value") ?? ds?.state?.router ?? "");
  const eff = ds?.state?.effective_state ?? null;
  const phase = String(get(ms, "phase", "value") ?? "");
  const days = num(get(ms, "days_since_flush", "value"));
  const tonight = String(cal?.tonight_session ?? get(ms, "session") ?? "");
  const effMood = (ds?.tonight_mood?.effective_mood as Mood | undefined) ?? (eff ? MOOD_OF_STATE[eff] : undefined) ?? (ds?.tonight_mood?.mood as Mood | undefined);
  const largeMood = MOOD_OF_STATE[router] ?? null;
  const hd = mon?.hist?.d;
  const ribbon = useMemo(() => ribbonWithGaps(cal?.sessions ?? {}, hd ?? [], tonight, 120, { mood: effMood ?? MOOD_OF_STATE[router] ?? null, router: router || null, phase: phase || null }), [cal, hd, tonight, effMood, router, phase]);
  const specials = useMemo(() => specialSessions(fresh), [fresh]);
  const spT = specials[tonight] ?? null;
  const largeLine = `${tierHeadline(router, "large")} · ${PHASE_WORD[phase] ?? "phase not read"} · ${days != null ? `${days} sessions since sharp fall` : "sessions since the last sharp fall not read"}`;
  /* river */
  const rdays: RiverDay[] = useMemo(() => riverDays(mon?.hist ?? null, cal?.sessions ?? null, small ? 60 : 120), [mon, cal, small]);
  const won10 = risersWon(rdays.slice(-10)), n10 = Math.min(10, rdays.length);
  const lastA50 = rdays.length ? rdays[rdays.length - 1]!.a50 : null;
  const band = mon?.bands?.a50 ?? null;
  /* hold */
  const tr = get(ms, "transitions") as { p_holds?: Record<string, number | null>; median_run_sessions?: number | null; n_runs?: number | null; state?: string | null; not_covered?: string | null; asof?: string | null } | undefined;
  const hs = holdState(tr), dots = holdDots(tr), med = num(tr?.median_run_sessions);
  /* readings, backdrop, groups, money */
  const gauges = useMemo(() => gaugeCells(ms, !!spT), [ms, spT]);
  const layers = useMemo(() => backdropCells(ms), [ms]);
  const secs = useMemo(() => sectorRows(mon?.secHeat ?? null), [mon]);
  const inds = useMemo(() => industryBars(ms), [ms]);
  const missing = [get(ms, "vol", "garch_qml_vol_pct_rank") == null ? "jumpiness" : null, get(ms, "stop_trust", "band_active") == null ? "stop reliability" : null].filter((x): x is string => !!x);
  const uni = num(get(ms, "breadth", "universe", "value"));
  const g = (k: string) => gauges.find((c) => c.k === k);
  const away = gauges.filter((c) => /^(high|low|calm)$/.test(c.word)).map((c) => `${c.label.toLowerCase()} ${c.word}`);
  const help = layers.filter((l) => l.tone === "tail"), hurt = layers.filter((l) => l.tone === "head");
  const top = secs[0], bottom = secs.filter((r) => r.n >= 5).slice(-1)[0];
  const ranked = inds.filter((b) => !b.small), indTop = ranked.filter((b) => b.side === "top")[0], indBot = ranked.filter((b) => b.side === "bottom")[0];
  const capSentence = String(get(flow, "cap_spread", "sentence") ?? "");
  const fw = g("fii");
  const vix = g("vix");

  if (!ms && !mon) return <main className="dc mc" data-el="MC"><p className="dc-empty" data-missing="1">Market read not built tonight.</p></main>;
  return (
    <TipProvider>
      <main className="dc mc" data-el="MC" data-screen="market-clean">
        <header className="dc-head mc-head">
          <div className="mc-headl">
            <h1>Where the market is</h1>
            <p className="mc-hero" data-el="MC-HEAD" title={`decision_strip.state: small and mid ${ds?.state?.small_mid_state ?? "not read"}, effective ${eff ?? "not read"}, large caps ${router || "not read"}.`}>{tierHeadline(eff, "small")}</p>
            <p className="dc-meta" data-el="MC-META">{day(tonight)} close{spT ? ` · ${spT.minutes === 60 ? "one-hour " : ""}${spT.kind.toLowerCase() === "muhurat" ? "Muhurat" : "special"} session` : ""} · <span data-el="MC-LARGE">{largeLine}</span></p>
          </div>
          <div className="mc-mood" data-el="MC-MOOD">
            <p className="mc-mood-h">Mood of each session, last {ribbon.length} · today = small and mid caps, earlier = large caps</p>
            <div className="mc-ribbon" data-el="MC-RIBBON" data-n={ribbon.length} role="img" aria-label={`Market mood for the last ${ribbon.length} sessions, today outlined at the right`}>
              {ribbon.map((c) => <i key={c.date} className={`is-${c.mood ?? "none"}${c.today ? " is-today" : ""}`} data-date={c.date} data-mood={c.mood ?? ""} data-phase={c.phase ?? ""} data-tick={c.tick ? "1" : ""} data-gap={!c.today && c.mood == null ? "1" : ""}
                title={`${day(c.date)}: ${c.mood ?? "no record"}${c.router ? ` (${(STATE_WORD[c.router] ?? c.router.toLowerCase())})` : ""}${c.phase ? ` · ${PHASE_WORD[c.phase] ?? c.phase.toLowerCase()}` : ""}${c.tick ? " · large-cap state changed" : ""}${c.today ? " · today, small and mid caps" : ""}`} />)}
            </div>
            <div className="mc-ticks" aria-hidden="true">{ribbon.map((c) => <i key={c.date} className={c.tick ? "is-on" : ""} />)}</div>
            <p className="dc-legend mc-mood-k"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span><i className="mc-k-none" />no record</span><span><i className="mc-k-tick" />state changed</span></p>
          </div>
        </header>

        <div className="dc-tiles" data-el="MC-TILES">
          <Tile el="MC-T-SMALL" tone={toneOfMood(effMood)} label="Small and mid caps" value={effMood ? cap1(effMood) : "–"} sub={eff ? `${STATE_WORD[eff] ?? eff.toLowerCase()} tonight` : "not read tonight"} />
          <Tile el="MC-T-LARGE" tone={toneOfMood(largeMood)} label="Large caps" value={largeMood ? cap1(largeMood) : "–"} sub={`${PHASE_WORD[phase] ?? "phase not read"}${days != null ? `, ${plural(days, "session", "sessions")} since the sharp fall` : ""}`} />
          <Tile el="MC-T-ROSE" tone={won10 >= 6 ? "teal" : won10 <= 4 ? "amber" : "ink"} label="Days more stocks rose" value={rdays.length ? <>{won10}<small> of {n10}</small></> : "–"} sub={`last ${n10} sessions, wider list`} />
          <Tile el="MC-T-A50" label="Above their 50-day average" value={lastA50 != null ? <>{lastA50.toFixed(1)}<small> of 100</small></> : "–"} sub={band ? `today · usually ${band.p10.toFixed(0)} to ${band.p90.toFixed(0)}` : "today, wider list"} />
          <Tile el="MC-T-NERVES" tone={vix?.word === "high" ? "amber" : vix?.word === "calm" ? "teal" : "ink"} label="Nerves (India VIX)" value={vix ? cap1(vix.word) : "–"} sub={vix?.pct != null ? `above ${Math.round(vix.pct)} of 100 sessions in the past year` : "not read today"} />
          <Tile el="MC-T-LEAD" label="Leading sector" value={top ? SHORT_SECTOR[top.sector] ?? top.sector : "–"} sub={top ? `${fmt(top.last)} of 100 stocks above their 50-day, today` : "sector history not read"} />
        </div>

        <div className="dc-grid">
          <Card el="MC-BREADTHC" span="is-7" title={rdays.length ? `1 · More stocks rose than fell on ${won10} of the last ${n10} sessions` : "1 · Rising and falling history not in tonight’s file"}
            sub={<>Each column is one session, last {rdays.length} · teal up = stocks that rose, amber down = stocks that fell · shading = that session’s large-cap mood · <Scope /></>}>
            {rdays.length ? <RiseFall days={rdays} specials={specials} /> : <p className="dc-empty" data-missing="1">Rising and falling history not in payload (monitor).</p>}
            <h3 className="dc-h3 tn-h3">Above the 50-day average, last 120 sessions</h3>
            <BreadthLine mon={mon as MonitorFile | null} moods={cal?.sessions as Record<string, { mood?: string | null }> | undefined} tonightMood={effMood ?? null} />
            <p className="dc-sub" data-el="MC-USUAL" data-p10={band?.p10 ?? ""} data-p90={band?.p90 ?? ""} data-today={lastA50 ?? ""}>
              {lastA50 != null ? <><b className="mc-ink">{lastA50.toFixed(1)} of 100 today</b> on a wider list{mon?.universe?.n ? ` of ${mon.universe.n.toLocaleString("en-IN")} stocks` : ""}</> : "Today not read"}
              {band ? ` · usually between ${band.p10.toFixed(0)} and ${band.p90.toFixed(0)} of 100 (the middle 80 of every 100 sessions since 2016)` : ""}</p>
          </Card>

          <Card el="MC-HOLDC" span="is-5" title={hs.kind === "dots" ? `2 · Will this mood hold? After 10 sessions: ${dots[1]?.word ?? "not computed"}` : hs.kind === "few" ? "2 · Will this mood hold? Not enough proof yet" : "2 · Will this mood hold? Not computed this session"}
            sub="Chance the large-cap mood is still the same after 5, 10 and 20 sessions, from its own past runs">
            <div data-el="MC-HOLD" data-hold={hs.kind} title={`market_state.transitions: state ${tr?.state ?? "null"}, past runs ${tr?.n_runs ?? "null"}, median ${med ?? "null"} sessions${tr?.not_covered ? `, reason "${tr.not_covered}"` : ""}. Measured on the large-cap state; small and mid (${eff ?? "not read"}) has no history of runs yet.`}>
              {hs.kind === "none" ? <p className="dc-empty mc-reason" data-el="MC-HOLD-REASON">Not computed: {hs.reason}.</p>
                : hs.kind === "few" ? <p className="dc-empty mc-reason" data-el="MC-HOLD-REASON">Not enough proof yet: {hs.runs} past runs of this state.</p>
                : <>{dots.map((d) => <div className="tn-bar mc-hold" key={d.h} data-h={d.h} data-p={d.p ?? ""}><span>after {d.h} sessions</span><span className="tn-bar-t"><i className="is-ink" style={{ width: `${Math.max(0, Math.min(100, (d.p ?? 0) * 100))}%` }} /></span><b>{d.word}</b></div>)}
                  <p className="dc-sub" data-el="MC-HOLD-MED">Usually lasts {med ?? "–"} sessions (large-cap state)</p></>}
            </div>
            <h3 className="dc-h3 tn-h3">Sessions since the last sharp fall</h3>
            <div className="mc-days" data-el="MC-DAYS" data-days={days ?? ""} role="img" aria-label={`${days ?? "not read"} sessions since the last sharp fall`}>
              <span className="mc-days-t">{Array.from({ length: 20 }, (_, i) => <i key={i} className={days != null && i < days ? "is-on" : ""} />)}</span>
              <b>{days == null ? "not read" : days > 20 ? "20+" : days}</b>
            </div>
            <p className="dc-sub">{PHASE_WORD[phase] ? `${cap1(PHASE_WORD[phase]!)}: ` : ""}{String(get(ms, "phase", "label") ?? "").replace(/^[A-Z_]+:\s*/, "").replace(/\bflush\b/g, "sharp fall") || "phase not read"}</p>
            <h3 className="dc-h3 tn-h3">Coming up</h3>
            <p className="mc-cal" data-el="MC-CAL" data-text={calendarShort(ms, fresh)} title={calendarLine(ms, fresh)}>{calendarShort(ms, fresh).replace(/^Calendar:\s*/, "").split(" · ").map((p) => <span key={p} className="mc-chip">{p}</span>)}</p>
            <p className="dc-sub" data-el="MC-CAL-FULL">{calendarLine(ms, fresh).replace(/^Calendar:\s*/, "").replace(/ \(special-session list not in payload yet; app stopgap\)/, "")}</p>
          </Card>

          <Card el="MC-READC" span="is-7" title={away.length ? `3 · Away from normal today: ${away.join(", ")}` : "3 · Every reading is normal today"}
            sub="Each dot sits on its own scale, low on the left, high on the right · nerves, spread and herd against their own past; the three average lines in thirds of 0–100 · today">
            <AvgScale gauges={gauges} />
            <div className="mc-gauges" data-el="MC-GAUGES">
              {gauges.map((c) => (
                <div key={c.k} className="mc-g" data-k={c.k} data-word={c.word} data-pct={c.pct == null ? "" : Math.round(c.pct)} title={c.title}>
                  <span className="mc-gl">{c.label}</span>
                  <span className="mc-gt">{c.pct != null && <i style={{ left: `${Math.max(0, Math.min(100, c.pct))}%` }} />}</span>
                  <b className="mc-gw">{c.word}</b>
                </div>
              ))}
              <p className="mc-gk" aria-hidden="true"><span /><span className="mc-gk-t"><em>low</em><em>normal</em><em>high</em></span><span /></p>
            </div>
            {missing.length > 0 && <p className="dc-sub" data-el="MC-HERD" title={`market_state.vol: ${String(get(ms, "vol", "not_covered") ?? "null")} · market_state.stop_trust: ${String(get(ms, "stop_trust", "not_covered") ?? "null")}`}>{missing.map((m, i) => (i === 0 ? cap1(m) : m)).join(", ")}: not built</p>}
          </Card>

          <Card el="MC-BACKC" span="is-5" title={`4 · Backdrop: ${help.length} of ${layers.length} layers help, ${hurt.length} ${hurt.length === 1 ? "hurts" : "hurt"}${hurt.length ? ` (${hurt.map((l) => l.name.toLowerCase()).join(", ")})` : ""}`}
            sub={<span title={String(get(ms, "backdrop_sentence") ?? "")}>Seven layers from the world down to the pattern, each in one word, today</span>}>
            <div className="mc-layers" data-el="MC-BACKDROP">
              {layers.map((l) => (
                <div key={l.id} className={`mc-layer is-${l.tone}`} data-layer={l.id} data-word={l.word ?? ""} data-tone={l.tone} data-band={l.band ?? ""} title={l.hover}>
                  <i /><b>{l.name}</b><span data-share={l.word ? undefined : "label"}>{l.word ?? "not built yet"}</span>
                  {l.band != null && <span className="mc-lband" title={`${l.band} of 100 sessions in the past year were calmer`}><em style={{ left: `${Math.max(0, Math.min(100, l.band))}%` }} /></span>}
                </div>
              ))}
            </div>
            <p className="dc-legend"><span><i className="is-teal" />helps</span><span><i className="is-amber" />hurts</span><span><i className="is-grey" />neutral or not built</span></p>
          </Card>

          <Card el="MC-SECC" span="is-7" title={top && bottom ? `5 · ${SHORT_SECTOR[top.sector] ?? top.sector} leads with ${fmt(top.last)} of 100 stocks above their 50-day today; ${SHORT_SECTOR[bottom.sector] ?? bottom.sector} trails at ${fmt(bottom.last)}` : "5 · Which sectors lead?"}
            sub={<>Share of each sector’s stocks above their 50-day average, last {mon?.secHeat?.d.length ?? 0} sessions · darker = more · ranked by today · wider list · <Scope /></>}>
            {secs.length ? <Sectors rows={secs} d={mon!.secHeat!.d} /> : <p className="dc-empty" data-missing="1">Sector history not in payload (monitor).</p>}
          </Card>

          <Card el="MC-INDC" span="is-5" title={indTop && indBot ? `6 · ${indTop.name} lead (${indTop.share.toFixed(0)} of 100 up over 20 sessions); ${indBot.name} lag (${indBot.share.toFixed(0)})` : "6 · Industries leading and lagging"}
            sub={<>Share of each industry’s stocks up over the last 20 sessions · bar starts at half · {uni ?? "?"}-name liquid list · <Scope /></>}>
            {inds.length ? <Industries rows={inds} /> : <p className="dc-empty" data-missing="1">Industry leaders not in payload.</p>}
          </Card>

          <Card el="MC-MONEYC" span="is-12" title={flow ? `7 · ${capSentence || "Who is buying?"}${fw ? `; foreign cash ${fw.word} today` : ""}` : "7 · Who is buying?"}
            sub={<span title={`${String(get(flow, "governance_banner") ?? "Context, not a trigger")}: these readings describe the weather; they never pick a stock or change size. ${String(get(flow, "holistic_read") ?? "")}`}>Context only: who is putting money in, never a buy or a size on its own · <Scope /></span>}>
            {flow ? <Money flow={flow} specials={specials} /> : <p className="dc-empty" data-missing="1">Money context not in payload (flow panel).</p>}
          </Card>

          <Card el="MC-MORE" span="is-12" title="Explain this screen" sub="What each word means, why this state, and every chart and value behind the page">
            <p className="dc-sub mc-explain" data-el="MC-EXPLAIN" data-explains="market">{explain}</p>
            <div className="sm-root mk-root mk-overhaul mk2-root mc-legacy">{drawers}{footer}</div>
            <p className="dc-legend"><span className="dc-link"><button type="button" onClick={() => onNav("lab")}>every study in LAB →</button></span></p>
          </Card>
        </div>
      </main>
    </TipProvider>
  );
}

/* ---- rise / fall columns: one session per column, risers up in teal, fallers down in amber, mood behind, short sessions in grey ---- */
function RiseFall({ days, specials }: { days: RiverDay[]; specials: Record<string, Special> }) {
  const n = days.length, CW = 10, W = n * CW, H = 200, mid = 100, half = 96;
  const max = Math.max(1, ...days.map((x) => Math.max(x.up ?? 0, x.dn ?? 0)));
  const months = days.map((x, i) => (i > 0 && x.d.slice(5, 7) !== days[i - 1]!.d.slice(5, 7) ? i : -1)).filter((i) => i >= 0);
  const sp = days.filter((x) => specials[x.d]).map((x) => specials[x.d]!);
  const spLast = sp.length ? sp[sp.length - 1]! : null;
  const k = Math.min(10, n);
  return (
    <div className="mc-river" data-el="MC-RIVER" data-n={n}>
      <div className="mc-rv-top"><span className="mc-rv-last" style={{ left: `${((n - k) / n) * 100}%`, width: `${(k / n) * 100}%` }}>last {k}</span></div>
      <div className="mc-rv-plot">
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="mc-rv-svg" role="img" aria-label={`Stocks that rose (up) and fell (down) in each of the last ${n} sessions`}>
          {days.map((x, i) => {
            const hu = ((x.up ?? 0) / max) * half, hd = ((x.dn ?? 0) / max) * half;
            return (
              <g key={x.d} className="mc-rv-day" data-d={x.d} data-up={x.up ?? ""} data-dn={x.dn ?? ""} data-mood={x.mood ?? ""} data-special={specials[x.d] ? x.d : undefined}>
                <title>{`${day(x.d)}: ${x.up ?? "–"} rose, ${x.dn ?? "–"} fell · ${x.a50 == null ? "–" : x.a50.toFixed(1)} of 100 above the 50-day · mood ${x.mood ?? "not recorded"}${specials[x.d] ? ` · ${spWord(specials[x.d]!)}: a short session, prices count, volume not compared` : ""}`}</title>
                {x.mood && <rect className={`mc-rv-m is-${x.mood}`} x={i * CW} y={0} width={CW + 0.3} height={H} />}
                {specials[x.d] && <rect className="mc-rv-sp" x={i * CW} y={0} width={CW} height={H} />}
                <rect className="mc-rv-up" x={i * CW + 1.5} y={mid - hu} width={CW - 3} height={hu} />
                <rect className="mc-rv-dn" x={i * CW + 1.5} y={mid} width={CW - 3} height={hd} />
                <rect x={i * CW} y={0} width={CW} height={H} fill="transparent" />
              </g>);
          })}
          <line x1={0} x2={W} y1={mid} y2={mid} className="mc-rv-zero" vectorEffect="non-scaling-stroke" />
        </svg>
        <span className="mc-rv-l is-up">rose</span><span className="mc-rv-l is-dn">fell</span>
      </div>
      <div className="mc-rv-months" aria-hidden="true">{months.map((i) => <span key={i} style={{ left: `${(i / n) * 100}%` }}>{MON[Number(days[i]!.d.slice(5, 7)) - 1]}</span>)}</div>
      {spLast && <p className="dc-sub" data-el="MC-RIVER-SPECIAL" data-special={spLast.date}><i className="mc-k-sp" /> grey column: {dayWord(spLast.date)} {spWord(spLast)}, a short session; prices count, volume not compared</p>}
    </div>
  );
}

/* ---- the three average lines on one scale ---- */
function AvgScale({ gauges }: { gauges: { k: string; value: string; pct: number | null }[] }) {
  const marks = [["breadth.pct_above_20d", "20-day"], ["breadth.pct_above_50d", "50-day"], ["breadth.pct_above_200d", "200-day"]].map(([k, l]) => { const c = gauges.find((x) => x.k === k); const v = c ? Number.parseFloat(c.value) : NaN; return { k: k!, l: l!, v: Number.isFinite(v) ? v : null }; });
  if (!marks.some((m) => m.v != null)) return null;
  /* labels of marks closer than 9 points drop to a second row so they never overlap */
  const shown = marks.filter((m) => m.v != null).sort((x, y) => x.v! - y.v!); const low = new Set<string>();
  shown.forEach((m, i) => { const p = shown[i - 1]; if (p && m.v! - p.v! < 9 && !low.has(p.k)) low.add(m.k); });
  return (
    <div className="mc-avg" data-el="MC-AVG" role="img" aria-label={marks.map((m) => `${m.l}: ${m.v == null ? "not read" : m.v.toFixed(1)} of 100`).join(", ")}>
      <p className="mc-avg-h">Stocks above their own average line, of 100, today</p>
      <div className="mc-avg-t"><i className="is-lo" /><i className="is-mid" /><i className="is-hi" />
        {shown.map((m) => <span key={m.k} className={`mc-avg-m${m.k === "breadth.pct_above_50d" ? " is-main" : ""}${low.has(m.k) ? " is-low" : ""}`} data-k={m.k} data-v={m.v!} style={{ left: `${Math.max(0, Math.min(100, m.v!))}%` }}><b>{m.v!.toFixed(0)}</b><i /><em>{m.l}</em></span>)}
      </div>
      <div className={`mc-avg-a${low.size ? " is-deep" : ""}`}><span style={{ left: "0%" }}>0</span><span style={{ left: "33%" }}>33</span><span style={{ left: "67%" }}>67</span><span style={{ left: "100%" }}>100</span></div>
    </div>
  );
}

/* ---- sectors: one row per sector, one cell per session, darker = more stocks above their 50-day ---- */
function Sectors({ rows, d }: { rows: { sector: string; n: number; v: (number | null)[]; last: number | null }[]; d: string[] }) {
  return (
    <div className="mc-heat" data-el="MC-SECTORS" role="img" aria-label="Sectors by session, darker = more stocks above their 50-day average">
      {rows.map((r) => (
        <div key={r.sector} className={`mc-hr${r.n < 5 ? " is-small" : ""}`} data-sector={r.sector} data-n={r.n} data-v={JSON.stringify(r.v)} data-last={r.last ?? ""}>
          <span className="mc-hl" title={`${r.sector}: ${r.n} stocks`}>{SHORT_SECTOR[r.sector] ?? r.sector}</span>
          <span className="mc-hc" style={{ gridTemplateColumns: `repeat(${r.v.length}, minmax(0, 1fr))` }}>
            {r.v.map((v, i) => <i key={i} style={{ background: r.n < 5 || v == null ? undefined : `color-mix(in srgb, var(--dc-teal) ${Math.round(8 + 82 * Math.max(0, Math.min(1, v / 70)))}%, var(--dc-page))` }} title={`${r.sector}, ${day(d[i])}: ${v ?? "–"} of 100 above the 50-day`} />)}
          </span>
          <b className="mc-hv">{fmt(r.last)}</b>
        </div>
      ))}
      <div className="mc-hr mc-hr-a" aria-hidden="true"><span /><span className="mc-ha"><em>{day(d[0])}</em><em>today</em></span><span /></div>
    </div>
  );
}

/* ---- industries: share up over 20 sessions as bars around "half up" ---- */
function Industries({ rows }: { rows: { name: string; share: number; n: number; side: "top" | "bottom"; small: boolean; d5: number | null }[] }) {
  const sorted = [...rows].sort((a, b) => Number(a.small) - Number(b.small) || b.share - a.share);
  return (
    <div className="mc-ind" data-el="MC-INDUSTRIES">
      {sorted.map((b) => (
        <div key={b.name} className={`mc-ib${b.small ? " is-small" : ""}`} data-name={b.name} data-share={b.share} data-n={b.n} data-side={b.side} data-small={b.small ? "1" : ""} data-d5={b.d5 ?? ""} title={`${b.name}: ${b.share.toFixed(1)} of 100 up over 20 sessions; ${b.d5 != null ? `${b.d5.toFixed(0)} of 100 over 5 sessions; ` : ""}${b.n} stocks`}>
          <span className="mc-il">{b.name}</span>
          <span className="mc-it"><i className="mc-it-0" />{!b.small && <i className={`mc-it-b ${b.share >= 50 ? "is-up" : "is-dn"}`} style={{ left: `${Math.min(50, b.share)}%`, width: `${Math.abs(b.share - 50)}%` }} />}</span>
          <b className="mc-iv">{b.small ? "under 5 stocks: not ranked" : b.share.toFixed(0)}</b>
        </div>
      ))}
      <div className="mc-ib mc-ib-a" aria-hidden="true"><span /><span className="mc-ia"><em>0</em><em>half up</em><em>100</em></span><span /></div>
    </div>
  );
}

/* ---- who is buying: foreign vs domestic cash by session, return by size, fund deals, foreign futures ---- */
function Money({ flow, specials }: { flow: unknown; specials: Record<string, Special> }) {
  const cash = cashBars(flow), tiers = tierBars(flow), blocks = blockBars(flow), bets = betsSeries(flow), bc = betsCover(flow);
  const cmax = Math.max(1, ...cash.flatMap((r) => [Math.abs(r.fii ?? 0), Math.abs(r.dii ?? 0)]));
  const tmax = Math.max(1, ...tiers.map((t) => Math.abs(t.v ?? 0))), bmax = Math.max(1, ...blocks.map((t) => Math.abs(t.v ?? 0)));
  const half = (v: number | null, max: number) => { const w = (Math.abs(v ?? 0) / max) * 50; return (v ?? 0) >= 0 ? { left: "50%", width: `${w}%` } : { left: `${50 - w}%`, width: `${w}%` }; };
  return (
    <div className="mc-money" data-el="MC-MONEY">
      <div className="mc-mp" data-el="MC-CASH" title={String(get(flow, "cash", "reason") ?? "")}>
        <h3 className="dc-h3 mc-mh">Foreign and domestic funds, cash bought minus sold, ₹ crore, last {plural(cash.length, "session", "sessions")}</h3>
        {cash.length ? <div className="mc-cash">
          <div className="mc-cr mc-cr-h" aria-hidden="true"><span /><span>foreign</span><span>domestic</span></div>
          {cash.map((r) => (
            <div key={r.d} className={`mc-cr${specials[r.d] ? " is-sp" : ""}`} data-d={r.d} data-fii={r.fii ?? ""} data-dii={r.dii ?? ""} data-special={specials[r.d] ? r.d : undefined}>
              <span className="mc-cd">{dayWord(r.d)}{specials[r.d] ? <em> · {specials[r.d]!.minutes === 60 ? "1 hour" : "special"}</em> : null}</span>
              {[r.fii, r.dii].map((v, j) => <span key={j} className="mc-ct" title={`${j ? "domestic" : "foreign"} funds ${day(r.d)}: ${sgn(v)} ₹ cr net${specials[r.d] ? ` (${spWord(specials[r.d]!)}: not a full session)` : ""}`}><i className="mc-ct-0" /><i className={`mc-ct-b ${(v ?? 0) >= 0 ? "is-up" : "is-dn"}`} style={half(v, cmax)} /><b className={(v ?? 0) >= 0 ? "is-r" : "is-l"}>{sgn(v)}</b></span>)}
            </div>))}
        </div> : <p className="dc-empty">No sessions on file.</p>}
      </div>
      <div className="mc-mp" data-el="MC-TIERS" title={String(get(flow, "cap_spread", "sentence") ?? "")}>
        <h3 className="dc-h3 mc-mh">Return by company size, last 20 sessions</h3>
        {tiers.length ? tiers.map((t) => <div className="mc-tb" key={t.label} data-label={t.label} data-v={t.v ?? ""}><span>{t.label}</span><span className="mc-ct"><i className="mc-ct-0" /><i className={`mc-ct-b ${(t.v ?? 0) >= 0 ? "is-up" : "is-dn"}`} style={half(t.v, tmax)} /></span><b>{sgn(t.v, 1)}%</b></div>) : <p className="dc-empty">Not in payload.</p>}
      </div>
      <div className="mc-mp" data-el="MC-BLOCKS" title={`net ₹ cr by the stock's daily traded value (not market cap). ${String(get(flow, "blocks", "classification_note") ?? "")}`}>
        <h3 className="dc-h3 mc-mh">Fund deals, net ₹ crore, last 20 sessions, by how much the stock trades a day</h3>
        {blocks.length ? blocks.map((t) => <div className="mc-tb" key={t.label} data-label={t.label} data-v={t.v ?? ""}><span>{t.label}</span><span className="mc-ct"><i className="mc-ct-0" /><i className={`mc-ct-b ${(t.v ?? 0) >= 0 ? "is-up" : "is-dn"}`} style={half(t.v, bmax)} /></span><b>{sgn(t.v)}</b></div>) : <p className="dc-empty">Not in payload.</p>}
      </div>
      <div className="mc-mp" data-el="MC-BETS">
        <h3 className="dc-h3 mc-mh">Foreign futures: share of their bets that are long</h3>
        {bc.covered ? <BetsLine pts={bets.pts.map((p) => p.v)} p10={bets.p10} last={bets.last} /> : <p className="dc-empty mc-reason" data-el="MC-BETS-REASON" title={`flow_panel.positioning: "${bc.raw ?? "not given"}"`}>Foreign futures: {bc.reason}</p>}
      </div>
    </div>
  );
}
function BetsLine({ pts, p10, last }: { pts: (number | null)[]; p10: number | null; last: number | null }) {
  const W = 300, H = 90, vals = pts.filter((v): v is number => v != null);
  if (!vals.length) return <p className="dc-empty">No sessions on file.</p>;
  const lo = Math.min(...vals, p10 ?? Infinity) - 2, hi = Math.max(...vals) + 2, y = (v: number) => H - 4 - ((v - lo) / (hi - lo)) * (H - 8), step = W / Math.max(1, pts.length - 1);
  return (
    <div data-el="MC-BETS-LINE" data-n={vals.length} data-last={last ?? ""} data-p10={p10 ?? ""}>
      <svg viewBox={`0 0 ${W} ${H}`} className="mc-bets" role="img" aria-label={`Foreign futures long share over ${vals.length} sessions`}>
        {p10 != null && <line x1={0} x2={W} y1={y(p10)} y2={y(p10)} className="mc-bets-ref" />}
        <polyline points={pts.map((v, i) => (v == null ? null : `${(i * step).toFixed(1)},${y(v).toFixed(1)}`)).filter(Boolean).join(" ")} className="mc-bets-l" />
      </svg>
      <p className="dc-sub">{last != null ? `${last.toFixed(0)} of 100 long today` : ""} · {vals.length} sessions · dashed = lowest tenth of its history</p>
    </div>
  );
}
