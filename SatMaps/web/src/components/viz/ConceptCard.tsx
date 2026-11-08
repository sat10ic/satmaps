/* Hover card of a concept view. It sits inside the chart stage, beside its mark (dockCard), so it never covers the control bar above the stage.
   pointer-events are off: the card explains the mark under the pointer and never takes the pointer away from it. */
import type { ReactNode } from "react";
import { dockCard } from "@/lib/conceptLayout";

export function ConceptCard({ ax, ay, boxW, boxH, w = 262, h = 180, gap = 16, rightLimit, children, testId }: {
  ax: number; ay: number; boxW: number; boxH: number; w?: number; h?: number; gap?: number; rightLimit?: number; children: ReactNode; testId?: string;
}) {
  const p = dockCard(ax, ay, w, h, boxW, boxH, gap, rightLimit ?? boxW);
  return (
    <div className="cv-card" style={{ left: p.left, top: p.top, width: w }} data-cv-card={testId ?? ""}>
      {children}
    </div>
  );
}
