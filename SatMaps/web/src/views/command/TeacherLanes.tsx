import { useMemo, type ReactNode } from "react";
import { usePeDoc } from "@/components/pe/PeEngine";
import { explainer, moodVerdictWord, teacherName } from "@/lib/plain";
import { MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { coachLanes, type TeachersDoc } from "./commandFace";
import { coachEvidence } from "./CoachLanes";

/* Four specialist coaches: every name each coach flagged tonight, sorted by grade (teachers.json fired[].grade.score × 100), highest first.
   9 Nov redesign: the verdict carries the small/mid (effective) mood, not the large-cap router; big-buyer names are bold; the face shows the graded lanes (CoachLanes.tsx).
   `bare` drops the v1 <details> wrapper so the v2 drawer is one click, not two. */
export function TeacherLanes({ onOpen, big, ready, mood, bare }: { onOpen: (s: string) => void; big?: Set<string>; ready?: Set<string>; mood?: Mood | null; bare?: boolean }) {
  const t = usePeDoc<TeachersDoc>("teachers.json"), ds = usePeDoc<{ state?: { effective_state?: string | null; small_mid_state?: string | null } }>("decision_strip.json");
  const eff = ds.doc?.state?.effective_state ?? ds.doc?.state?.small_mid_state ?? null;
  const m: Mood | null = mood ?? (eff ? MOOD_OF_STATE[eff] ?? null : null);
  const lanes = useMemo(() => coachLanes(t.doc, big ?? new Set(), ready ?? new Set()), [t.doc, big, ready]);
  const body: ReactNode = <>
    <p>{explainer("engines")}</p>
    {lanes.map((l) => (
      <section key={l.key} className="c2-tl" data-coach={l.key}>
        <h3>{l.name} · {moodVerdictWord(coachEvidence(t.doc), m, null)}</h3>
        <p>{l.edge} · sorted by grade, highest first · {l.fires.length} names today{l.held.length ? ` · ${l.held.length} setups off (the file reads the large-cap mood: ${l.held.map((h) => teacherName(h.id)).join(", ")})` : ""}</p>
        <p className="c2-tl-names">{l.fires.map((f) => <button type="button" key={f.s} className={f.big ? "is-big" : undefined} title={`${f.s}: grade ${f.g ?? "not graded"} · ${teacherName(f.setup)}${f.big ? " · big buyers tonight" : ""}${f.ready ? " · on the ready list" : ""}`} onClick={() => onOpen(f.s)}>{f.s} <small>{f.g ?? "–"}</small></button>)}{!l.fires.length && "No names published today."}</p>
      </section>
    ))}
  </>;
  return bare ? <div className="c2-tlanes">{body}</div> : <details className="cm-drawer"><summary>Four specialist coaches</summary>{body}</details>;
}
