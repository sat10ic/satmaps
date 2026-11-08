/* Evidence badge (PROVEN / PROMISING / UNPROVEN / UNTESTED), read from the feature registry. Ink and outline only: green and red belong to up and down.
   PROVEN carries its live qualifier: while the size brake is on, the badge says "weak lately" and the hover gives the numbers. No overclaiming. */
import { featureOf, provenGate, statusMeaning } from "@/lib/featureRegistry";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { brakeLine, fmtR } from "@/lib/regimeSay";
import { face } from "@/lib/glossary";
import "./evidence.css";

/* registry status -> maturity word (UX v2 section 2.8): the face never prints PROVEN / UNPROVEN / UNTESTED */
const MT: Record<string, string> = { PROVEN: "SUPPORTED", PROMISING: "FORWARD_OBSERVED", UNPROVEN: "EXPERIMENTAL", UNTESTED: "EXPERIMENTAL" };
const word = (status: string) => face(MT[status] ?? "EXPERIMENTAL");

const LIVE_IDS = new Set(["lp_post_flush", "regime_flush_strike"]);

export function EvidenceBadge({ id, label, short, className }: { id: string; label?: string; short?: boolean; className?: string }) {
  const { brake } = useRegimeEngine();
  const f = featureOf(id);
  if (!f) return null;
  const gate = provenGate(f);
  /* A registry PROVEN row that misses the gate is shown as not yet proven; only a gate pass earns the Proven face. */
  const proven = gate.pass;
  const shownStatus = f.status === "PROVEN" && !proven ? "UNPROVEN" : f.status;
  const weak = proven && LIVE_IDS.has(id) && !!brake?.active;
  const period = f.period ? f.period.replace("-", "–") : "";
  const text = label ?? (proven ? (short ? `${word("PROVEN")}${weak ? " · weak" : ""}` : `${word("PROVEN")}${period ? " " + period : ""}${weak ? " · weak lately" : ""}`) : word(shownStatus));
  const live = weak ? ` Live check: ${brake?.reason ?? "recent results are negative"} (${fmtR(brake?.meanR)} over ${brake?.n ?? "?"}). ${brakeLine(brake) ?? ""}.` : "";
  const gateNote = f.status === "PROVEN" && !proven ? ` Not shown as proven: ${gate.why}.` : "";
  const tip = `${f.name}: ${f.status}. ${f.evidence}${f.caveat ? ` (${f.caveat})` : ""}${gateNote}${live} ${statusMeaning(shownStatus)}`.replace(/\s+/g, " ").trim();
  return <span className={`evb is-${(proven ? "proven" : shownStatus.toLowerCase())}${proven ? "" : " tex-halftone"}${weak ? " is-weak" : ""}${className ? " " + className : ""}`} title={tip} aria-label={`Evidence: ${proven ? "PROVEN" : shownStatus}${weak ? ", weak lately" : ""}. ${f.name}`}>{text}</span>;
}
