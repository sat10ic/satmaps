/* One status chip per list row + a collapsed "details" disclosure (W7-A). Replaces the per-row "REJECTED - This stock is rejected"
   block and the empty EP / CHART / MONEY bands. The reason moves to the chip's title; the prose moves into the disclosure. */
import type { KeyboardEvent, MouseEvent, ReactNode } from "react";
import type { SelectionDecision } from "./focus";
import { armedTip, armedWord } from "@/lib/armed";
import "./rowchips.css";

export function SelectionChip({ selection, className }: { selection?: SelectionDecision | null; className?: string }) {
  const status = (selection?.status ?? "UNKNOWN").toString();
  const why = selection?.reasons?.length ? selection.reasons.slice(0, 4).join(" · ") : status === "UNKNOWN" ? "No shared stock-selection read for this stock yet." : "No reason recorded.";
  return <span className={`sel-chip is-${status.toLowerCase()}${className ? " " + className : ""}`} title={`${armedTip(status)} Shared stock selection: ${armedWord(status)}. ${why}`.trim()} aria-label={`Shared stock selection: ${armedWord(status)}`}>{armedWord(status)}</span>;
}

export function RowDetails({ children, label = "details" }: { children: ReactNode; label?: string }) {
  const stop = (e: MouseEvent | KeyboardEvent) => e.stopPropagation();
  return (
    <details className="row-details" onClick={stop} onKeyDown={stop}>
      <summary>{label}</summary>
      <div className="row-details-body">{children}</div>
    </details>
  );
}
