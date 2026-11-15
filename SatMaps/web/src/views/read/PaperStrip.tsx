/* Forward paper in one place (15 Nov 2026): every lane of the four paper ledgers as one strip of progress bars, closed trades
   against the count the lane's own read rule needs. Files: paper_ledger.json (web/tools/paper_ledger.py), paper_ledger_asym.json,
   paper_ledger_who.json, paper_ledger_wave.json. Any file missing or empty draws one plain line for that group; nothing else changes. */
import { useEffect, useState } from "react";
import { loadJson } from "@/lib/fileMeta";
import { dayShort } from "./polyRead";
import "./read.css";

interface Lane { id: string; label: string; closed: number; need: number; note?: string; title: string }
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
    lanes: Array.isArray(pl?.summary) && pl!.summary.length ? (pl!.summary as J[]).map((s) => ({ id: `${s.engine}:${s.window}`, label: `${s.label}${s.window === "gap" ? `, catch-up from ${dayShort(gap)}` : ""}`, closed: num(s.closed) ?? 0, need: num(s.read_at) ?? 0,
      title: `${s.label} (${s.window}): ${s.signals} signals, ${s.open} open, ${s.closed} closed. ${pl!._meta.read_rule ?? ""}` })) : null };
  const g2: Group = { key: "asym", file: "paper_ledger_asym.json", title: "Leader lanes", session: pa?._meta?.session,
    lanes: Array.isArray(pa?.summary) && pa!.summary.length ? (pa!.summary as J[]).map((s) => ({ id: String(s.lane), label: ASYM[String(s.lane)] ?? String(s.rule), closed: num(s.closed_picked) ?? 0, need: 60, note: `or ${num(s.closed) ?? 0} of 200 closed in all`,
      title: `${s.lane}: ${s.signals} signals, ${s.waiting} waiting, ${s.open} open, ${s.closed} closed, ${s.closed_picked} closed picked. ${pa!._meta.read_rule ?? ""}` })) : null };
  const fd = pw?._meta?.feeds as J | undefined;
  const g3: Group = { key: "who", file: "paper_ledger_who.json", title: "Who is buying", session: pw?._meta?.session,
    note: fd ? `Feeds stale: insider filings end ${dayShort(fd["insider.jsonl"]?.latest_filed_date)}, shareholding ${dayShort(fd["shareholding.jsonl"]?.latest_published)}; they refresh on the local machine only, so these lanes fill only after that.` : undefined,
    lanes: Array.isArray(pw?.summary) && pw!.summary.length ? (pw!.summary as J[]).map((s) => ({ id: String(s.lane), label: String(s.lane === "PI_under5" ? "Insider or promoter buying, stock up under 5% since" : s.lane === "PI" ? "Insider or promoter buying filed" : s.lane === "PS_FII" ? "Foreign holding up quarter on quarter" : s.lane), closed: num(s.read?.closed) ?? 0, need: num(s.read?.read_at) ?? 0,
      title: `${s.lane}: ${s.rule}. ${s.signals} signals, ${s.closed} closed. ${pw!._meta.read_rule ?? ""}` })) : null };
  const g4: Group = { key: "wave", file: "paper_ledger_wave.json", title: "Ride the wave (exploratory)", session: pv?._meta?.session,
    lanes: Array.isArray(pv?.summary) && pv!.summary.length ? (pv!.summary as J[]).map((s) => ({ id: String(s.lane), label: WAVE[String(s.lane)] ?? `${s.lane} (${s.role})`, closed: num(s.read?.cohort_closed) ?? 0, need: num(s.read?.read_at) ?? 0,
      title: `${s.lane}: ${s.rule}. ${s.signals} signals, ${s.closed} closed. ${typeof pv!._meta.read_rule === "string" ? pv!._meta.read_rule : ""}` })) : null };
  return [g1, g2, g3, g4];
}

export function usePaper(): Record<string, J | null> | null {
  const [v, setV] = useState<Record<string, J | null> | null>(null);
  useEffect(() => { let live = true; void Promise.all(FILES.map((f) => loadJson<J>(f).then((j) => [f, j && typeof j === "object" ? j : null] as const).catch(() => [f, null] as const))).then((r) => { if (live) setV(Object.fromEntries(r)); }); return () => { live = false; }; }, []);
  return v;
}

export function PaperStrip({ el = "RD-PAPER" }: { el?: string }) {
  const f = usePaper();
  if (!f) return <p className="dc-empty" data-el={el} data-kind="loading">Paper ledgers loading…</p>;
  const G = paperGroups(f), lanes = G.flatMap((g) => g.lanes ?? []), closed = lanes.reduce((a, l) => a + l.closed, 0);
  return (
    <div className="rd-paper" data-el={el} data-lanes={lanes.length} data-closed={closed}>
      <p className="rd-paper-say" data-el={`${el}-SAY`}><b>{closed === 0 ? "No forward trade has closed yet" : `${closed} forward trades closed`}</b> across {lanes.length} lanes; each lane is judged only when its bar fills.</p>
      <div className="rd-paper-g">
        {G.map((g) => (
          <div key={g.key} className="rd-pg" data-group={g.key} data-file={g.file} data-missing={g.lanes ? undefined : "1"}>
            <p className="rd-pg-h">{g.title}{g.session ? <span className="rd-pg-d"> · to {dayShort(g.session)}</span> : null}</p>
            {g.lanes ? g.lanes.map((l) => (
              <div key={l.id} className="rd-lane" data-lane={l.id} data-closed={l.closed} data-need={l.need} title={l.title}>
                <span className="rd-lane-n">{l.label}</span>
                <span className="rd-lane-b" role="img" aria-label={`${l.closed} of ${l.need} closed`}><i style={{ width: `${l.need ? Math.min(100, (l.closed / l.need) * 100) : 0}%` }} /></span>
                <span className="rd-lane-v">{l.closed} of {l.need}</span>
              </div>)) : <p className="dc-empty" data-missing="1">Ledger not built ({g.file}).</p>}
            {g.note && <p className="rd-pg-note" data-el={`${el}-STALE`}>{g.note}</p>}
          </div>))}
      </div>
    </div>);
}
