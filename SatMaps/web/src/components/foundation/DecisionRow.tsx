/* DecisionRow (UX v2 section 2.11): the one list row. At most 6 parts, call always second-to-last, everything else behind the L1 hover.
   rule · NAME · one plain reason (6 words or fewer) · visual · CALL word · one risk word, then a chevron drawn by CSS (it is an affordance, not a part).
   Attention: data-att 3 = FLASH-3 (3 px ink rule + inverted ink name flag + 700), 2 = FLASH-2 (2 px rule, 600), 1 / 0 = CONTEXT (ink 400 / muted). Never blue: data-act="1" is the only blue switch. */
import type { KeyboardEvent, ReactNode } from "react";
import type { AttLevel } from "@/lib/attention";
import { rowHooks } from "@/lib/testhooks";

export const ROW_PART_ORDER = ["rule", "name", "reason", "visual", "call", "risk"] as const;
export const MAX_ROW_PARTS = 6;
export type CallKind = "watch" | "ready" | "avoid" | "hold" | "trim" | "exit" | "muted";

export interface DecisionRowProps {
  el: string;                 /* manifest id, e.g. "T-U-ROWS": the row renders data-el="T-U-ROWS.row" */
  name: string;
  reason: string;             /* 6 words or fewer */
  visual?: ReactNode;         /* exception bar, spark or ruler */
  call: string;               /* a call word from the glossary (Watch, Avoid for now, Ready to buy, Hold, Trim, Exit) */
  callKind?: CallKind;
  risk?: string;              /* one risk word: thin, far, wide ... */
  att: AttLevel;
  act?: boolean;
  mt?: string;
  hover?: string;             /* L1 text: raw value, own-normal, threshold, n, code name. May contain codes. */
  sym?: string;               /* data-sym: lets p pin the row */
  onOpen?: () => void;
  selected?: boolean;
  pinned?: boolean;
  muted?: boolean;
  anim?: boolean;             /* first paint of a new session only */
  index?: number;
  action?: ReactNode;         /* replaces the chevron (e.g. an unpin button); an affordance slot, not a part */
}

const key = (f: () => void) => (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } };

export function DecisionRow(p: DecisionRowProps) {
  const lvl = p.att;
  const motion = p.anim && lvl >= 2 ? (lvl === 3 ? "lf-pop-row" : "lf-fade") : "";
  const cls = ["dr", lvl === 3 ? "flash-3" : lvl === 2 ? "flash-2" : "", p.muted ? "is-muted" : "", p.selected ? "is-sel" : "", p.pinned ? "is-pinned" : "", motion].filter(Boolean).join(" ");
  return (
    <div
      className={cls} {...rowHooks(p.el, { att: lvl, act: p.act, mt: p.mt })} data-sym={p.sym ?? p.name} data-hover={p.hover}
      style={motion ? { animationDelay: `${Math.min(p.index ?? 0, 4) * 0.04}s` } : undefined}
      role="button" tabIndex={0} onClick={p.onOpen} onKeyDown={p.onOpen ? key(p.onOpen) : undefined}
    >
      <i className="dr-rule" data-part="rule" aria-hidden="true" />
      <b className={"dr-name" + (lvl === 3 ? " flash-name" : "")} data-part="name">{p.name}</b>
      <span className="dr-reason" data-part="reason">{p.reason}</span>
      <span className="dr-vis" data-part="visual">{p.visual}</span>
      <span className={"dr-call is-" + (p.callKind ?? "watch")} data-part="call">{p.call}</span>
      <span className="dr-risk" data-part="risk">{p.risk ?? ""}</span>
      <span className="dr-go">{p.action ?? "›"}</span>
    </div>
  );
}

/* Counts the data-part children of a rendered row (tests use it on markup). */
export function partsOf(markup: string): string[] { return [...markup.matchAll(/data-part="([a-z]+)"/g)].map((m) => m[1]!); }
