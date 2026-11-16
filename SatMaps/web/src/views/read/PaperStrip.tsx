/* Forward paper in one place (15 Nov 2026): every lane of the four paper ledgers as one strip of progress bars, closed trades
   against the count the lane's own read rule needs. Files: paper_ledger.json (web/tools/paper_ledger.py), paper_ledger_asym.json,
   paper_ledger_who.json, paper_ledger_wave.json. Any file missing or empty draws one plain line for that group; nothing else changes. */
import { useEffect, useState } from "react";
import { loadJson } from "@/lib/fileMeta";
import { dayShort } from "./polyRead";
import "./read.css";
import "./paper-cohort.css";

interface Lane { id: string; label: string; closed: number; need: number; note?: string; title: string; ledger?: string; lane?: string; window?: string }
interface Group { key: string; file: string; title: string; lanes: Lane[] | null; note?: string; session?: string }
type J = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

const FILES = ["paper_ledger.json", "paper_ledger_asym.json", "paper_ledger_who.json", "paper_ledger_wave.json"] as const;
/* plain names for the lane ids (the file's own rule text stays in the hover) */
const ASYM: Record<string, string> = { LEADER_95: "Strongest 5% over 3 months", MOTION_20: "Already running hard (20%+ in 5 sessions)", NEARHIGH_95: "Strongest 5%, resting near its high" };
const WAVE: Record<string, string> = { C3R_REF: "Three big days a year: usual exit (reference)", C3R_TRAIL: "Three big days a year: loose trail", C3R_TRAIL_NOTIME: "Three big days a year: loose trail, no time limit",
  COMBO_REF: "Owner's combination: usual exit (reference)", COMBO_CONFIRM_TRAIL: "Owner's combination: wait for a strong day, then trail", VOL_TRAIL: "Any very volatile stock: loose trail (control)" };
const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : null);

/** one group per file; lanes = the file's own summary rows, closed and needed counts as its read rule states them */
export function paperGroups(f: Record<string, J | null>): Group[] {
  const pl = f["paper_ledger.json"], pa = f["paper_ledger_asym.json"], pw = f["paper_ledger_who.json"], pv = f["paper_ledger_wave.json"];
  const gap = pl?._meta?.gap_from as string | undefined;
  const g1: Group = { key: "core", file: "paper_ledger.json", title: "Older engines", session: pl?._meta?.session,
    lanes: Array.isArray(pl?.summary) && pl!.summary.length ? (pl!.summary as J[]).map((s) => ({ ledger: "paper_ledger", lane: String(s.engine), window: String(s.window), id: `${s.engine}:${s.window}`, label: `${s.label}${s.window === "gap" ? `, catch-up from ${dayShort(gap)}` : ""}`, closed: num(s.closed) ?? 0, need: num(s.read_at) ?? 0,
      title: `${s.label} (${s.window}): ${s.signals} signals, ${s.open} open, ${s.closed} closed. ${pl!._meta.read_rule ?? ""}` })) : null };
  const g2: Group = { key: "asym", file: "paper_ledger_asym.json", title: "Leader lanes", session: pa?._meta?.session,
    lanes: Array.isArray(pa?.summary) && pa!.summary.length ? (pa!.summary as J[]).map((s) => ({ ledger: "paper_ledger_asym", lane: String(s.lane), id: String(s.lane), label: ASYM[String(s.lane)] ?? String(s.rule), closed: num(s.closed_picked) ?? 0, need: 60, note: `or ${num(s.closed) ?? 0} of 200 closed in all`,
      title: `${s.lane}: ${s.signals} signals, ${s.waiting} waiting, ${s.open} open, ${s.closed} closed, ${s.closed_picked} closed picked. ${pa!._meta.read_rule ?? ""}` })) : null };
  const fd = pw?._meta?.feeds as J | undefined;
  const g3: Group = { key: "who", file: "paper_ledger_who.json", title: "Who is buying", session: pw?._meta?.session,
    note: fd ? `Feeds stale: insider filings end ${dayShort(fd["insider.jsonl"]?.latest_filed_date)}, shareholding ${dayShort(fd["shareholding.jsonl"]?.latest_published)}; they refresh on the local machine only, so these lanes fill only after that.` : undefined,
    lanes: Array.isArray(pw?.summary) && pw!.summary.length ? (pw!.summary as J[]).map((s) => ({ ledger: "paper_ledger_who", lane: String(s.lane), id: String(s.lane), label: String(s.lane === "PI_under5" ? "Insider or promoter buying, stock up under 5% since" : s.lane === "PI" ? "Insider or promoter buying filed" : s.lane === "PS_FII" ? "Foreign holding up quarter on quarter" : s.lane), closed: num(s.read?.closed) ?? 0, need: num(s.read?.read_at) ?? 0,
      title: `${s.lane}: ${s.rule}. ${s.signals} signals, ${s.closed} closed. ${pw!._meta.read_rule ?? ""}` })) : null };
  const g4: Group = { key: "wave", file: "paper_ledger_wave.json", title: "Ride the wave (exploratory)", session: pv?._meta?.session,
    lanes: Array.isArray(pv?.summary) && pv!.summary.length ? (pv!.summary as J[]).map((s) => ({ ledger: "paper_ledger_wave", lane: String(s.lane), id: String(s.lane), label: WAVE[String(s.lane)] ?? `${s.lane} (${s.role})`, closed: num(s.read?.cohort_closed) ?? 0, need: num(s.read?.read_at) ?? 0,
      title: `${s.lane}: ${s.rule}. ${s.signals} signals, ${s.closed} closed. ${typeof pv!._meta.read_rule === "string" ? pv!._meta.read_rule : ""}` })) : null };
  return [g1, g2, g3, g4];
}

export function usePaper(): Record<string, J | null> | null {
  const [v, setV] = useState<Record<string, J | null> | null>(null);
  useEffect(() => { let live = true; void Promise.all(FILES.map((f) => loadJson<J>(f).then((j) => [f, j && typeof j === "object" ? j : null] as const).catch(() => [f, null] as const))).then((r) => { if (live) setV(Object.fromEntries(r)); }); return () => { live = false; }; }, []);
  return v;
}

/* The seasoned-cohort read (16 Nov 2026, PROOF page only): paper_read_cohorts.json (web/tools/paper_read_cohorts.py, read-only) gives every
   ledger row its liquid age; a lane counts as supported only if its registered read AND the same read on its seasoned rows both pass
   (design/PAPER_READ_COHORTS_PREREG_2026-11-16.md). Per lane: seasoned rows closed (the thinner bar, against the same count needed) and
   newly-liquid rows still waiting or open. The file missing draws one plain line; the strip itself is unchanged. */
export interface CohortRead { seasonedClosed: number; newlyWaiting: number; verdict: string | null; rows: number; seasonedRows: number }
export function cohortOf(c: J | null | undefined, l: Lane): CohortRead | null {
  if (!c || !Array.isArray(c.rows) || !l.ledger) return null;
  const rows = (c.rows as J[]).filter((r) => r.ledger === l.ledger && r.lane === l.lane && (l.window == null || r.window === l.window));
  const lane = Array.isArray(c.lanes) ? (c.lanes as J[]).find((x) => x.ledger === l.ledger && x.lane === l.lane) : undefined;
  return { rows: rows.length, seasonedRows: rows.filter((r) => r.cohort === "seasoned").length, seasonedClosed: rows.filter((r) => r.cohort === "seasoned" && r.status === "closed").length,
    newlyWaiting: rows.filter((r) => r.cohort !== "seasoned" && r.status !== "closed" && r.status !== "no entry").length, verdict: lane ? String(lane.verdict) : null };
}
export function useCohorts(on: boolean): J | null | undefined {
  const [v, setV] = useState<J | null | undefined>(undefined);
  useEffect(() => { if (!on) return; let live = true; void loadJson<J>("paper_read_cohorts.json").then((j) => { if (live) setV(j && typeof j === "object" && Array.isArray((j as J).rows) ? j : null); }).catch(() => { if (live) setV(null); }); return () => { live = false; }; }, [on]);
  return v;
}

/** notes: one extra plain line under a group, keyed by group key (the PROOF page passes the 16 Nov correction line for the leader lanes) */
export function PaperStrip({ el = "RD-PAPER", cohorts = false, notes }: { el?: string; cohorts?: boolean; notes?: Partial<Record<string, string>> }) {
  const f = usePaper(), C = useCohorts(cohorts);
  if (!f) return <p className="dc-empty" data-el={el} data-kind="loading">Paper ledgers loading…</p>;
  const G = paperGroups(f), lanes = G.flatMap((g) => g.lanes ?? []), closed = lanes.reduce((a, l) => a + l.closed, 0);
  return (
    <div className={`rd-paper${cohorts ? " pc-on" : ""}`} data-el={el} data-lanes={lanes.length} data-closed={closed} data-cohorts={cohorts ? (C === undefined ? "loading" : C ? "1" : "missing") : undefined}>
      <p className="rd-paper-say" data-el={`${el}-SAY`}><b>{closed === 0 ? "No forward trade has closed yet" : `${closed} forward trades closed`}</b> across {lanes.length} lanes; each lane is judged only when its bar fills.</p>
      {cohorts && (C ? <p className="pc-rule" data-el={`${el}-RULE`} title={String(C._meta?.rule ?? "")}><b>The rule:</b> a lane counts only if it passes on all its trades and on seasoned stocks alone (on the liquid list {String(C._meta?.seasoned_at ?? 20)} evenings or more when signalled).</p>
        : C === null ? <p className="dc-empty pc-rule" data-el={`${el}-RULE`} data-missing="1">Seasoned-cohort read not built tonight (paper_read_cohorts.json); the bars below are each lane's registered read only.</p> : null)}
      {cohorts && C && <p className="dc-legend pc-leg"><span><i className="pc-k is-all" />closed, all trades</span><span><i className="pc-k is-sea" />closed, seasoned stocks only</span><span>new = newly-liquid rows still waiting or open</span></p>}
      <div className="rd-paper-g">
        {G.map((g) => (
          <div key={g.key} className="rd-pg" data-group={g.key} data-file={g.file} data-missing={g.lanes ? undefined : "1"}>
            <p className="rd-pg-h">{g.title}{g.session ? <span className="rd-pg-d"> · to {dayShort(g.session)}</span> : null}</p>
            {g.lanes ? g.lanes.map((l) => { const co = cohorts && C ? cohortOf(C, l) : null; return (
              <div key={l.id} className={`rd-lane${co ? " pc-lane" : ""}`} data-lane={l.id} data-closed={l.closed} data-need={l.need} data-seasoned-closed={co?.seasonedClosed ?? ""} data-newly-waiting={co?.newlyWaiting ?? ""} data-cohort-rows={co?.rows ?? ""}
                title={co ? `${l.title} Seasoned-cohort read: ${co.seasonedRows} of ${co.rows} rows seasoned, ${co.seasonedClosed} closed; ${co.newlyWaiting} newly-liquid rows waiting or open.${co.verdict ? ` Read: ${co.verdict}.` : ""}` : l.title}>
                <span className="rd-lane-n">{l.label}</span>
                <span className="rd-lane-b" role="img" aria-label={`${l.closed} of ${l.need} closed`}><i style={{ width: `${l.need ? Math.min(100, (l.closed / l.need) * 100) : 0}%` }} /></span>
                <span className="rd-lane-v">{l.closed} of {l.need}</span>
                {co && <><span className="pc-sea-n" data-share="label">seasoned only</span>
                  <span className="pc-sea-b" role="img" aria-label={`${co.seasonedClosed} of ${l.need} seasoned closed`}><i style={{ width: `${l.need ? Math.min(100, (co.seasonedClosed / l.need) * 100) : 0}%` }} /></span>
                  <span className="pc-sea-v">{co.seasonedClosed} of {l.need}{co.newlyWaiting > 0 ? <em className="pc-new"> · {co.newlyWaiting} new</em> : null}</span></>}
              </div>); }) : <p className="dc-empty" data-missing="1">Ledger not built ({g.file}).</p>}
            {g.note && <p className="rd-pg-note" data-el={`${el}-STALE`}>{g.note}</p>}
            {notes?.[g.key] && <p className="rd-pg-note" data-el={`${el}-CORR`} data-group={g.key}>{notes[g.key]}</p>}
          </div>))}
      </div>
    </div>);
}
