import { RetiredMarketViews } from "@/views/market/RetiredMarketViews";
import { RetiredCommandViews } from "@/views/command/RetiredCommandViews";
import { RetiredTodayViews } from "@/views/today/RetiredTodayViews";
import { RetiredMapViews } from "@/views/map/RetiredMapViews";
import { RetiredRadarViews } from "@/views/radar/RetiredRadarViews";
import { RetiredTonightViews } from "@/views/tonight/RetiredTonightViews";
import { RetiredCardViews } from "@/views/today/edge/RetiredCardViews";
import { RetiredIpoViews } from "@/views/ipo/RetiredIpoViews";
import { EdgeTable, EdgePointer } from "./EdgeTable";
/* LAB v2 (overhaul v2 grammar pass, 9 Nov 2026). Brief: design/ux_overhaul/briefs/V2_LAB_2026-11.md.
   One question: is the edge working, and how sure are we? Face = band + hero + four pictures (LabV2Face.tsx). Depth = the v1 sections, unchanged,
   in drawers that mount on open (every lane, every study, ledger detail, engine, feeds, pullback map, feature registry, doors) and LAB › Retired.
   Sources: lab_provenance.json, snipe_ledger_summary.json, decision_strip.json, mood_calendar.json, lane_ledgers.json, market_state.json, structure.json,
   design/data/feature_registry.json. No numbers live in this file. */
import { Fragment, useEffect, useMemo, useState, type KeyboardEvent, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { CalmState } from "@/components/foundation/CalmState";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { formatStudyVerdict } from "@/lib/finetune";
import { featureOf, allFeatures, provenGate, statusMeaning } from "@/lib/featureRegistry";
import { setLabIntent } from "@/lib/labIntent";
import { brakeLine, type BrakeLike, type LedgerCutLike } from "@/lib/regimeSay";
import { ChartCard } from "@/components/lieflat/core";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { usePeDoc } from "@/components/pe/PeEngine";
import type { Snipes } from "@/lib/snipes";
import { PullbackMap } from "../command/PullbackMap";
import { F12DumbbellQueue } from "@/components/lieflat/F12DumbbellQueue";
import { F2HairlineLine } from "@/components/lieflat/F2HairlineLine";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "../command/command.css";
import "./lab.css";
import { LabEngineBlock } from "@/components/pe/PeLinks";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import type { IpoData } from "@/views/ipo/IpoScreen";
import { Block, LabBand, LabHero, Ladder, MoodStrip, Forest, LedgerFace, LAB_V2_EXPLAIN, type LabStrip, type LabCal, type LabLedger } from "./LabV2Face";
import type { LedgerLaneLike } from "./labV2";
import { LabClean } from "./LabClean";

const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
interface Cut extends LedgerCutLike { from?: string; to?: string }
interface StateRow { last20?: Cut; last40?: Cut; all?: Cut; pending?: number; exits?: Record<string, number> }
interface Ledger { asof: string; records: number; counted: number; pending: number; voided: number; firstSession: string; byState: Record<string, StateRow>; curve: Record<string, [string, number, number][]>; brake?: BrakeLike; definition?: string }
const STATES: [string, string, string][] = [["STRIKE", "Strike window (days 1-2 after a flush)", "The tested buy window"], ["FLUSH", "Flush day", "Entries are never taken today"], ["RECOVERY", "Recovery (days 3-10)", "Rebound phase"], ["NORMAL", "Normal days", "No flush in the last 10 sessions"], ["ALL", "All days", "Every resolved snipe"]];

const SHORT: Record<string, string> = { STRIKE: "STRIKE", FLUSH: "FLUSH DAY", RECOVERY: "RECOVERY", NORMAL: "NORMAL", ALL: "ALL DAYS" };
const rr = (v: number | null | undefined, d = 2) => (v == null ? "–" : `${v < 0 ? "−" : "+"}${Math.abs(v).toFixed(d)}R`);

function LedgerDumbbells({ L }: { L: Ledger }) {
  const rows = STATES.filter(([k]) => L.byState[k]?.all?.n).map(([k, name, tip]) => { const r = L.byState[k]!, all = r.all!, l40 = r.last40;
    return { key: k, label: `${SHORT[k]} · ${all.n}`, from: all.meanR ?? 0, to: l40?.n ? l40.meanR ?? all.meanR ?? 0 : all.meanR ?? 0, whisker: l40?.ci95 ?? null, hero: k === "STRIKE",
      title: `${name} (${tip}). All history: ${all.n} trades, mean ${rr(all.meanR, 3)}${all.ci95 ? `, 95% interval ${all.ci95[0]} to ${all.ci95[1]}R` : ""}. Last 40: ${l40?.n ? `${l40.n} trades, mean ${rr(l40.meanR, 3)}, ${l40.winPct ?? "–"}% won${l40.ci95 ? `, 95% interval ${l40.ci95[0]} to ${l40.ci95[1]}R` : ", interval needs more trades"}` : "no resolved trades"}${r.pending ? ` · ${r.pending} still open` : ""}` }; });
  const s0 = L.byState.STRIKE, a = s0?.all?.meanR, b = s0?.last40?.meanR;
  const title = s0?.last40?.n ? `Strike-window buys average ${rr(b)} over the last 40 trades, against ${rr(a)} over all history` : "Net R by regime, after costs";
  return (
    <ChartCard id="F12" flush title={title} sub="hollow dot = all history · solid dot = last 40 trades · line = 95 % interval of the last 40 · one bead = 0.05 R · dashed = zero · ▲ better lately, ▼ worse lately" src={`Dumbbell queue · live snipe ledger · ${L.asof}`}>
      <F12DumbbellQueue rows={rows} domain={[-1.5, 1]} ticks={[-1, -0.5, 0, 0.5, 1]} unit={0.05} zero={0} fmt={(v) => `${v < 0 ? "−" : v > 0 ? "+" : ""}${Math.abs(v).toFixed(2).replace(/0$/, "")}`} delta={(r) => `${Math.abs(r.to - r.from).toFixed(2)}R`} labelW={128} rowH={40} deltaW={70} />
    </ChartCard>
  );
}

function BrakeHistory({ L }: { L: Ledger }) {
  const d = L.curve.STRIKE ?? [], v = d.map((p) => p[1]);
  if (v.length < 2) return <div className="cm-empty">No strike history yet.</div>;
  const last = v[v.length - 1]!;
  return (
    <ChartCard id="F2" flush title={`The strike-window average is ${rr(last)}: the brake is ${L.brake?.active ? "on" : "off"}`} sub="one line = the rolling average net R of resolved strike buys · dashed = zero · under the dashed line the brake halves new size · values from snipe_ledger_summary.json" src={`Hairline line · live snipe ledger · ${d[0]?.[0]} to ${d[d.length - 1]?.[0]}`}>
      <F2HairlineLine domain={[-1.1, 0.1]} dates={d.map((p) => p[0])} height={170} dots="events" peaks={0} zero={0} yTicks={3} fmt={(x) => `${x < 0 ? "−" : x > 0 ? "+" : ""}${Math.abs(x).toFixed(2)}`} series={[{ key: "r", label: "net R", values: v, hero: true }]} label="Rolling net R of the last strike buys" />
    </ChartCard>
  );
}

const DOORS: { k: string; to: string; title: string; body: string; badge?: string; frozen?: string }[] = [
  { k: "market-breadth", to: "market", title: "Breadth details", body: "Six breadth numbers and five breadth charts.", badge: "regime_flush_strike" },
  { k: "market-move", to: "market", title: "Where the move is", body: "Sector breadth heat and the 4% movers by theme." },
  { k: "ep-table", to: "ep", title: "EP research", body: "The full table: what happened after each kind of jump.", badge: "ep" },
  { k: "ipo-research", to: "ipo", title: "IPO research", body: "IPOs whose RS line led their price.", badge: "ipo_near_buy_point" },
  { k: "setups", to: "setups", title: "Setup diagnostics", body: "Type by theme matrix, funnels, skip reasons, after-trigger paths." },
  { k: "legacy-v1", to: "today", title: "Legacy (v1)", body: "Focus zone, Advisor list and the leaders-by-RS plot.", badge: "generic_pullback" },
  { k: "record", to: "record", title: "Record", body: "The older record screen.", frozen: "18 Sep" },
  { k: "compare", to: "compare", title: "Compare", body: "The older compare matrix.", frozen: "18 Sep" },
];

interface LaneProvenance {
  id: string;
  name: string;
  maturity: string;
  paper_n: number | null;
  maturitySource?: "history" | "live" | null;
  mean_r: number | null;
  ci95: [number, number] | null;
  note: string;
  source_file?: string | null;
  key_path?: string | null;
  ledger_n_frozen?: number | null;
  ledger_n_filled?: number | null;
  ledger_n_open?: number | null;
  lift_r?: number | null;
  lift_ci95?: [number, number] | null;
  sizing?: { pilot?: number; attention_only?: number } | null;
}

interface StudyFamily { family?: string; cells?: number | null; cell_id?: string; n?: number; mean_net_r?: number | null; net_r_ci95?: [number, number] | null; lift_ci95?: [number, number] | null; verdict?: string; promising_cells?: number }

interface StudyProvenance {
  id: string;
  name: string;
  question?: string;
  verdict_label: string;
  verdict: string;
  display: string;
  source_file: string;
  prereg_file?: string;
  prereg_sha256?: string;
  metrics?: Record<string, unknown>;
  families?: StudyFamily[];
  headline_cell?: string;
}

interface FeedProvenance { id: string; status: string; source_file?: string; reason?: string | null }

interface StructureLike { fireRates: Record<string, number>; tooLoose: string[]; session: string | null }

// No numbers live in this file. Everything comes from public/data/lab_provenance.json (second-reader tested by lab_provenance.test.ts).
// If it does not load, the page says so instead of showing old figures.
const DEFAULT_LANES: LaneProvenance[] = [];
const DEFAULT_STUDIES: StudyProvenance[] = [];

const HEADLINE_KEYS = ["headline_mean_net_r", "pooled_mean_net_r", "model_k5_mean", "skill_total_mean", "confirm_mean_net_r", "f10_best_mean_net_r"];
const CI_KEYS = ["confirm_net_r_ci95", "pooled_ci95", "model_k5_ci95", "skill_total_ci95"];
function headlineStamp(s: StudyProvenance) {
  const mean = HEADLINE_KEYS.map((k) => s.metrics?.[k]).find((v) => typeof v === "number") as number | undefined;
  const ci = CI_KEYS.map((k) => s.metrics?.[k]).find((v) => Array.isArray(v)) as [number, number] | undefined;
  return formatStudyVerdict(s.verdict_label, mean ?? null, ci ?? null);
}
const ciTxt = (ci: [number, number] | null | undefined) => (ci ? `[${ci[0]}, ${ci[1]}]` : "");

export function RungChip({ maturity, source }: { maturity: string; source?: "history" | "live" | null }) {
  const norm = maturity.toUpperCase();
  if (norm === "SUPPORTED" || norm === "PROVEN") {
    return <span className="cm-chip is-entry" style={{ fontWeight: 700 }}>Proven</span>;
  }
  if (norm === "CONTRADICTED") {
    /* UX-P0: paper n = 0 with a bare "Failed" hides that the failure came from a history study, not live paper. */
    const where = source === "live" ? "FAILED · live" : source === "history" ? "FAILED · history study" : "Failed";
    return <span className="cm-chip is-exit" style={{ fontWeight: 700 }} title={source === "history" ? "Contradicted by a history study; the live paper ledger has no resolved fills" : source === "live" ? "Contradicted by live forward-paper results" : "Contradicted"}>{where}</span>;
  }
  if (norm === "HISTORICALLY_STUDIED") {
    return <span className="cm-chip" style={{ fontWeight: 600 }}>Studied, not live</span>;
  }
  if (norm === "FORWARD_OBSERVED") {
    return <span className="cm-chip" style={{ fontWeight: 600 }}>Watching live</span>;
  }
  return <span className="cm-chip is-quiet" style={{ fontWeight: 600 }}>Not yet proven</span>;
}

/* A closed drawer whose body mounts only when opened (no fetches, no charts until asked). */
function Drawer({ k, title, children }: { k: string; title: string; children: () => ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <details className="lb2-drawer" data-drawer={k} onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary>{title}</summary>
      {open && <div className="cm-root lb2-dbody">{children()}</div>}
    </details>
  );
}

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
const FEED_TONE: Record<string, string> = { OK: "ok", PARTIAL: "partial", BLOCKED: "bad", FAILED: "bad" };

export function LabScreen({ onNav }: { onNav: (tab: string) => void }) {
  const [L, setL] = useState<Ledger | null>(null);
  const [ledgerFailed, setLedgerFailed] = useState(false);
  const [lanes, setLanes] = useState<LaneProvenance[]>(DEFAULT_LANES);
  const [studies, setStudies] = useState<StudyProvenance[]>(DEFAULT_STUDIES);
  const { snipes } = useRegimeEngine();
  const ds = usePeDoc<LabStrip>("decision_strip.json"), cal = usePeDoc<LabCal>("mood_calendar.json");
  const ms = usePeDoc<{ phase?: { value?: string } }>("market_state.json"), led = usePeDoc<{ lanes?: Record<string, LedgerLaneLike> }>("lane_ledgers.json");
  const small = useSmall();
  /* LAB › Retired IPO drawings need ipo.json; it is fetched only once the Retired drawer is first opened (mount on open). */
  const [retiredOpen, setRetiredOpen] = useState(false);
  const [ipo, setIpo] = useState<IpoData | null>(null);
  const [overlay, setOverlay] = useState<string | null>(null);
  useEffect(() => { if (!retiredOpen || ipo) return; fetch("/data/ipo.json").then((r) => (r.ok ? r.json() : null)).then((d) => d && setIpo(d)).catch(() => undefined); }, [retiredOpen, ipo]);

  useEffect(() => { fetch("/data/snipe_ledger_summary.json").then((r) => (r.ok ? r.json() : null)).then((d) => { setL(d); if (!d) setLedgerFailed(true); }).catch(() => setLedgerFailed(true)); }, []);
  const [feeds, setFeeds] = useState<FeedProvenance[]>([]);
  const [structure, setStructure] = useState<StructureLike | null>(null);
  useEffect(() => {
    fetch("/data/lab_provenance.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data?.lanes) setLanes(data.lanes);
        if (data?.studies) setStudies(data.studies);
        if (data?.feeds) setFeeds(data.feeds);
      })
      .catch(() => undefined);
  }, []);
  useEffect(() => {
    fetch("/data/structure.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => setStructure(d && d.fireRates ? { fireRates: d.fireRates, tooLoose: d.tooLoose ?? [], session: d.session ?? null } : null))
      .catch(() => undefined);
  }, []);

  const feats = useMemo(() => allFeatures(), []);
  const ORDER: Record<string, number> = { PROVEN: 0, PROMISING: 1, UNPROVEN: 2, UNTESTED: 3 };
  const go = (d: (typeof DOORS)[number]) => { setLabIntent(d.k); onNav(d.to); };

  /* Drawers and LAB › Retired are held here so both looks render the very same elements. */
  const drawersEl = (
        <div className="lb2-drow" data-el="LB2-DRAWERS">
          <Drawer k="edge" title="Edge table (16 years)">{() => <EdgeTable />}</Drawer>
          <Drawer k="lanes" title="Every lane">{() => (
        <section className="cm-card lb-ladder" aria-label="Maturity ladder">
          <div className="cm-h">
            <h2>Maturity ladder: {lanes.length} decision lanes</h2>
            <span className="cm-sub">Rungs: Proven · Studied, not live · Watching live · Not yet proven · Failed</span>
          </div>
          <div className="lb-ladder-th">
            <span>Lane</span>
            <span>Rung</span>
            <span>Paper n</span>
            <span>Net R (95% CI)</span>
            <span>Note</span>
          </div>
          {lanes.length === 0 && <div className="cm-empty">No lane rows loaded.</div>}
          {lanes.map((lane) => (
            <div key={lane.id} className="lb-ladder-tr" title={`${lane.name}: ${lane.maturity} · paper n ${lane.paper_n ?? "none"}${lane.ledger_n_frozen != null ? ` · ${lane.ledger_n_frozen} frozen` : ""}${lane.lift_r != null ? ` · lift ${rr(lane.lift_r)} vs controls` : ""} · ${lane.note}${lane.source_file ? ` · ${lane.source_file} ${lane.key_path ?? ""}` : ""}`}>
              <span className="lb-name" style={{ fontWeight: 700 }}>{lane.name}</span>
              <span><RungChip maturity={lane.maturity} source={lane.maturitySource} /></span>
              <span className="cm-mono" style={{ fontSize: 11 }}>{lane.paper_n != null ? lane.paper_n : lane.ledger_n_frozen != null ? `${lane.ledger_n_frozen} frozen` : "no ledger"}</span>
              <span className="cm-mono" style={{ fontSize: 11 }}>
                {lane.mean_r != null ? `${rr(lane.mean_r)} ${lane.ci95 ? ciTxt(lane.ci95) + "R" : "CI not computed"}` : lane.ledger_n_frozen != null ? `${lane.ledger_n_open ?? 0} open · no resolved fills` : "no lane ledger yet"}
              </span>
              <span className="cm-na" style={{ fontSize: 11 }}>{lane.note}</span>
            </div>
          ))}
        </section>
          )}</Drawer>
          <Drawer k="studies" title="Every study">{() => (
        <section className="cm-card lb-studies" aria-label="Studies: what we tested">
          <div className="cm-h">
            <h2>Studies: what we tested</h2>
            <span className="cm-sub">{studies.length} study files · prereg hash where the file carries one · second-reader provenance</span>
          </div>
          <div className="lb-rth" style={{ display: "grid", gridTemplateColumns: "180px 1.4fr 1.6fr 100px 220px", gap: 8, padding: "4px 8px", background: "var(--sunken)", font: "700 11px var(--font-ui)", borderBottom: "1px solid var(--ink)" }}>
            <span>Study</span>
            <span>Verdict</span>
            <span>Numbers</span>
            <span>Prereg</span>
            <span>File</span>
          </div>
          {studies.length === 0 && <div className="cm-empty">No study rows loaded.</div>}
          {studies.map((s) => {
            const st = headlineStamp(s);
            return (
              <Fragment key={s.id}>
                <div className="lb-rr" style={{ display: "grid", gridTemplateColumns: "180px 1.4fr 1.6fr 100px 220px", gap: 8, padding: "5px 8px", borderBottom: "1px solid var(--hair)" }} title={`${s.name}: ${st.hover} · ${s.display}`}>
                  <span className="lb-name" style={{ fontWeight: 700 }}>{s.name}</span>
                  <span className="lb-ev"><span className="cm-chip" title={st.hover} style={{ fontWeight: 700 }}>{st.face}</span> {s.verdict}</span>
                  <span className="cm-mono" style={{ fontSize: 11 }}>{s.display}</span>
                  <span className="cm-mono" style={{ fontSize: 10 }} title={s.prereg_sha256 ? `Prereg SHA256: ${s.prereg_sha256}` : "No prereg hash in this file"}>
                    {s.prereg_sha256 ? `${s.prereg_sha256.slice(0, 8)}…` : "–"}
                  </span>
                  <span className="cm-na" style={{ fontSize: 11, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={s.source_file}>{s.source_file}</span>
                </div>
                {(s.families ?? []).map((f) => {
                  const fv = formatStudyVerdict(f.verdict, f.mean_net_r ?? null, f.net_r_ci95 ?? null);
                  return (
                    <div key={`${s.id}-${f.cell_id ?? f.family}`} className="lb-rr" style={{ display: "grid", gridTemplateColumns: "180px 1.4fr 1.6fr 100px 220px", gap: 8, padding: "3px 8px 3px 24px", borderBottom: "1px solid var(--hair)", fontSize: 11 }} title={fv.hover}>
                      <span className="cm-na">{f.family}{f.cells != null ? ` · ${f.cells} cells` : ""}</span>
                      <span><span className="cm-chip" title={fv.hover}>{fv.face}</span></span>
                      <span className="cm-mono">{f.cell_id} · n {f.n ?? "–"} · net R {rr(f.mean_net_r ?? null)} {ciTxt(f.net_r_ci95 ?? null)}</span>
                      <span />
                      <span />
                    </div>
                  );
                })}
              </Fragment>
            );
          })}
        </section>
          )}</Drawer>
          <Drawer k="ledger" title="Ledger detail">{() => (<>
        <section className="cm-card lb-ledger" aria-label="Live ledger">
          <div className="cm-h"><h2>Live ledger: net R by regime</h2><EvidenceBadge id="lp_post_flush" /><span className="cm-sub" title={L?.definition}>after costs</span></div>
          {L && <LedgerDumbbells L={L} />}
          {!L && <div className="cm-empty">Loading the ledger…</div>}
          {L && <div className="lb-foot">{L.counted} counted of {L.records} records since {L.firstSession} · {L.voided} voided · repeats inside 4 sessions are not counted</div>}
        </section>
        <section className="cm-card lb-brake" aria-label="Size brake">
          <div className="cm-h"><h2>Size brake (current ledger)</h2><span className={"cm-chip " + (L?.brake?.active ? "is-exit" : "is-quiet")}>{L?.brake?.active ? "ON" : "OFF"}</span></div>
          <p className="lb-say">{brakeLine(L?.brake) ?? "No brake read yet."}</p>
          <p className="lb-sub" title={L?.brake?.reason}>Rule: when the last {L?.brake?.window ?? 40} resolved strike buys average below zero, new size in the strike window is cut to ×{L?.brake?.strikeMultiplier ?? 0.5}. It needs at least {L?.brake?.minTrades ?? 20} trades to speak.</p>
          {L && <BrakeHistory L={L} />}
        </section>
          </>)}</Drawer>
          <Drawer k="engine" title="Engine">{() => <LabEngineBlock />}</Drawer>
          <Drawer k="feeds" title="Feeds and detectors">{() => (
        <section className="cm-card lb-feeds" aria-label="Feeds health & Detectors">
          <div className="cm-h">
            <h2>Feeds health & Detectors</h2>
            <span className="cm-sub">source integrity · structure detector status</span>
          </div>
          <div className="lb2-feedstrip" data-el="LB2-FEEDS" aria-label="One square per feed: ink = working, grey = partial, rust = blocked or failed">
            {feeds.map((f) => <i key={f.id} className={`f-${FEED_TONE[f.status] ?? "partial"}`} title={`${f.id}: ${f.status}${f.reason ? ` · ${f.reason}` : ""}`} />)}
            <span data-chart-label>{feeds.filter((f) => f.status === "OK").length} of {feeds.length} feeds working · ink = working, grey = partial, rust = blocked or failed</span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1.2fr 1fr", gap: 16, padding: "8px 0" }}>
            <div>
              <div style={{ fontWeight: 700, fontSize: 12, marginBottom: 6 }}>Feeds Health (design/data/feeds/feed_registry.json)</div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, fontSize: 11 }}>
                {feeds.length === 0 && <span className="cm-na">feed registry not loaded</span>}
                {feeds.map((f) => (
                  <span key={f.id} className={"cm-chip" + (f.status === "OK" ? "" : " is-quiet")} title={f.reason ?? f.source_file ?? ""}>{f.id}: {f.status}</span>
                ))}
              </div>
            </div>
            <div>
              <div style={{ fontWeight: 700, fontSize: 12, marginBottom: 6 }}>Detectors (structure.json)</div>
              <div style={{ fontSize: 12, color: "var(--text-2)" }}>
                {structure
                  ? `${Object.keys(structure.fireRates).length} detectors, all untested; ${structure.tooLoose.length} fire too often (fireRates, tooLoose${structure.session ? `, session ${structure.session}` : ""}).`
                  : "structure.json not loaded: detector status unknown."}
              </div>
            </div>
          </div>
        </section>
          )}</Drawer>
          <Drawer k="pullback" title="Pullback map">{() => <div className="lb-map" aria-label="Leader pullback map (moved here from COMMAND)"><PullbackMap sn={snipes as Snipes | null} /></div>}</Drawer>
          <Drawer k="registry" title="Feature registry">{() => (
        <section className="cm-card lb-reg" aria-label="Feature registry">
          <div className="cm-h"><h2>Feature registry: what is proven</h2><span className="cm-sub">{feats.length} analytics · source design/data/feature_registry.json</span></div>
          <div className="lb-rth"><span>Analytic</span><span>Maturity</span><span>Role</span><span>What we know</span></div>
          {[...feats].sort((a, b) => (ORDER[a.status] ?? 9) - (ORDER[b.status] ?? 9)).map((f) => {
            const isSourceMissing = (f.name && f.name.includes("replay N 2,017")) || (f.evidence && f.evidence.includes("no study file contains it"));
            const isProvenFace = provenGate(f).pass;
            const matLabel = isProvenFace ? "Proven" : f.status === "PROMISING" ? "Watching live" : "Not yet proven";
            return (
              <div key={f.id} className="lb-rr" title={`${f.id}: ${statusMeaning(f.status)}`}>
                <span className="lb-name">{f.name}</span>
                <span>
                  {isSourceMissing ? (
                    <span className="cm-chip is-amber" style={{ color: "#d97706", borderColor: "#d97706", fontSize: 10, fontWeight: 700 }}>source missing</span>
                  ) : (
                    <span className="cm-mono" style={{ fontSize: 11, color: isProvenFace ? "var(--ink)" : "var(--text-2)", fontWeight: isProvenFace ? 700 : 400 }}>{matLabel}</span>
                  )}
                </span>
                <span className="cm-na">{f.role ?? "display"}</span>
                <span className="lb-ev">{f.evidence}{f.caveat ? ` (${f.caveat})` : ""}</span>
              </div>
            );
          })}
          {!featureOf("lp_post_flush") && <div className="cm-empty">The registry file did not load.</div>}
        </section>
          )}</Drawer>
          <Drawer k="doors" title="More research">{() => (
        <section className="cm-card lb-doors" aria-label="More research">
          <div className="cm-h"><h2>More research and older screens</h2><span className="cm-sub">kept, not deleted · each opens its screen with the section already open</span></div>
          <div className="lb-grid">
            {DOORS.map((d) => (
              <button type="button" key={d.k} className="lb-door" {...act(() => go(d))}>
                <b>{d.title}</b><span>{d.body}</span>{d.badge && <EvidenceBadge id={d.badge} />}{d.frozen && <CalmState code="E5" since={d.frozen} />}
              </button>))}
          </div>
        </section>
          )}</Drawer>
        </div>
  );
  const retiredEl = (<>
      {/* LAB › Retired: every screen's retired v1 views mount here, one line each, unchanged API (each is its own <details className="cm-card lb-retired">). */}
      <details className="lb2-drawer lb2-retired" data-el="LB2-RETIRED" onToggle={(e) => { if (e.currentTarget.open) setRetiredOpen(true); }}>
      <summary>LAB › Retired views</summary>
      <p className="lb2-rnote">Older drawings, kept whole. Each opens in place; nothing here feeds the screens above.</p>
        <RetiredMarketViews />
        <RetiredCommandViews />
        <RetiredTodayViews />
        <RetiredMapViews />
        <RetiredRadarViews />
        <RetiredTonightViews />
        <RetiredCardViews />
        <RetiredIpoViews L={ipo?.items ?? []} onOpen={setOverlay} session={ipo?.session} />
      </details>
  </>);
  const overlayEl = overlay && <StockOverlay sym={overlay} onClose={() => setOverlay(null)} />;

  /* clean look (12 Nov 2026): the same documents and lib functions drawn natively in the DESK's language (LabClean); this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="lab-clean" data-look="clean">
      <div className="sm-root"><Masthead current="lab" onNav={onNav} /></div>
      <HonestyLine screen="lab" el="LB-HON" what="proof: what is tested and what is not" doText="read this before trusting a signal" />
      <LabClean lanes={lanes} studies={studies} L={L as LabLedger | null} ledgerFailed={ledgerFailed} ds={ds.doc} cal={cal.doc} phase={ms.doc?.phase?.value ?? ds.doc?.state?.phase ?? null}
        ledgers={led.doc?.lanes ?? null} explain={LAB_V2_EXPLAIN} drawers={drawersEl} retired={retiredEl} onNav={onNav} />
      {overlayEl}
    </div>);

  return (
    <div className="satmaps-app lb2-root" data-screen="lab-v2">
      <div className="sm-root"><Masthead current="lab" onNav={onNav} /></div>
      <HonestyLine screen="lab" el="LB-HON" what="proof: what is tested and what is not" doText="read this before trusting a signal" />
      <main className="lb2">
        <LabBand ds={ds.doc} cal={cal.doc} phase={ms.doc?.phase?.value ?? ds.doc?.state?.phase ?? null} small={small} />
        <LabHero lanes={lanes} />
        <EdgePointer />
        <div className="lb2-grid">
          <Block n={1} q="Where does each idea stand?"><Ladder lanes={lanes} ledgers={led.doc?.lanes ?? null} /></Block>
          <Block n={2} q="Does it work in this mood?"><MoodStrip ds={ds.doc} ledger={L as LabLedger | null} /></Block>
          <Block n={3} q="What did the studies find?"><Forest studies={studies} /></Block>
          <Block n={4} q="Is buying the dip in leaders making money?"><LedgerFace L={L as LabLedger | null} failed={ledgerFailed} /></Block>
        </div>
        <p className="coherence-explainer lb2-explain" data-explains="lab">{LAB_V2_EXPLAIN}</p>
        {drawersEl}
      {retiredEl}
      </main>
      {overlayEl}
    </div>
  );
}
