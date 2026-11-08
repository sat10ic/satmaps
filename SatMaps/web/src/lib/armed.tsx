/* One word for a legacy setup that meets its rules. The legacy setup tags are UNTESTED: only the proven leader-pullback engine
   (COMMAND) may say Buy. So a legacy "READY" is shown as ARMED · UNTESTED, drawn as an outline, never a filled signal colour. */
import type { CSSProperties, ReactNode } from "react";
import { useRegimeEngine } from "@/components/regime/RegimeClock";

export const ARMED_WORD = "ARMED · UNTESTED";
export const ARMED_TIP = "Rules met, but this setup type hasn't been proven yet; only the leader-pullback engine can say Buy.";
export const FLUSH_LINE = "Legacy dip-buy model: flush day. These setups are watch-only under that model.";

export const isArmed = (status: string | null | undefined) => status === "READY";
/* U11: ARMED and shares need every hard gate to pass (backend rule: shares only on READY that pass the gates). A missing gate list counts as not passed. */
export function gatesAllPass(sm: { gates?: { soft?: boolean; status?: string }[] } | null | undefined): boolean {
  const hard = (sm?.gates ?? []).filter((g) => !g.soft);
  return hard.length > 0 && hard.every((g) => g.status === "PASS");
}
/* The status a reader is shown: a READY whose hard gates do not all pass reads NEAR, never ARMED. */
export function shownStatus(status: string | null | undefined, sm: { gates?: { soft?: boolean; status?: string }[] } | null | undefined): string | null | undefined {
  return status === "READY" && !gatesAllPass(sm) ? "NEAR" : status;
}
/** Display word for a legacy READY / WATCH / BLOCKED / QUALIFIED status. Other statuses pass through. */
export const armedWord = (status: string | null | undefined, fallback = "UNKNOWN") => (isArmed(status) ? ARMED_WORD : (status ?? fallback));
/** Hover for a status chip; the armed explanation is prepended only for READY. */
export const armedTip = (status: string | null | undefined, rest = "") => (isArmed(status) ? ARMED_TIP + (rest ? " " + rest : "") : rest);

/** One plain line when the regime engine says FLUSH. Renders nothing otherwise (or before the engine loads). */
export function FlushLine({ className = "", style }: { className?: string; style?: CSSProperties }): ReactNode {
  const { regime } = useRegimeEngine();
  if (regime?.state !== "FLUSH") return null;
  return <p className={"flush-line " + className} role="note" style={style} title={regime.label ?? "FLUSH"}>{FLUSH_LINE}</p>;
}
