/* Dotted-outline UNTESTED badge for analytics that have no feature_registry.json row yet (archetype candidates, theme tells, stock character).
   Same look as EvidenceBadge's UNTESTED state (evidence.css .evb.is-untested); the hover says what is and is not known. Nothing carrying this badge may look like a buy signal. */
import { face } from "@/lib/glossary";
import "./evidence.css";

export function UntestedBadge({ tip, label = face("EXPERIMENTAL"), className }: { tip: string; label?: string; className?: string }) {
  return <span className={`evb is-untested tex-halftone${className ? " " + className : ""}`} title={tip} aria-label={`Evidence: ${label}. ${tip}`}>{label}</span>;
}
