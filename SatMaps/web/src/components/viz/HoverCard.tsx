/* Floating hover card (3.5): 280px, card ground, 2px ink frame, overlay shadow, placed 12px beside the mark.
   Value first, then the plain words, then a 20-session sparkline. Click pins it; Esc or a click outside unpins.
   Text is rendered as React text nodes only (labels are untrusted data). */
import { useEffect, useRef, type ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";
import { motionMs, sparkPath, VIZ_MS } from "./vizCore";

export interface CardData { key: string; x: number; y: number; title: string; lines?: string[]; spark?: number[]; ready?: boolean; foot?: ReactNode }

export function cardPlacement(x: number, y: number, boxW: number, boxH: number, cardW = 280, cardH = 180, gap = 12): { left: number; top: number } {
  const right = x + gap + cardW <= boxW;
  const left = right ? x + gap : Math.max(0, x - gap - cardW);
  const top = Math.max(0, Math.min(y - cardH / 2, boxH - cardH));
  return { left, top };
}

export function HoverCard({ card, pinned, boxW, boxH, onClose }: { card: CardData | null; pinned: boolean; boxW: number; boxH: number; onClose: () => void }) {
  const reduced = useReducedMotion() ?? false;
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!pinned) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    const away = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) onClose(); };
    window.addEventListener("keydown", esc);
    window.addEventListener("mousedown", away);
    return () => { window.removeEventListener("keydown", esc); window.removeEventListener("mousedown", away); };
  }, [pinned, onClose]);
  if (!card) return null;
  const pos = cardPlacement(card.x, card.y, boxW, boxH);
  const d = sparkPath(card.spark ?? [], 248, 36);
  return (
    <motion.div ref={ref} className={"viz-hc" + (pinned ? " is-pinned" : "")} role="dialog" aria-label={card.title} data-hc={card.key}
      style={{ left: pos.left, top: pos.top }}
      initial={reduced ? false : { opacity: 0, x: -4 }} animate={{ opacity: 1, x: 0 }}
      transition={{ duration: motionMs(VIZ_MS.card, reduced) / 1000 }}>
      <div className="viz-hc-title">{card.title}</div>
      {(card.lines ?? []).map((l, i) => <div key={i} className="viz-hc-line">{l}</div>)}
      {card.spark && card.spark.length > 1 && (
        <svg className="viz-hc-spark" width="248" height="36" viewBox="0 0 248 36" role="img" aria-label="Last 20 sessions">
          <path d={d} fill="none" stroke="var(--text)" strokeWidth="2" />
          <circle cx="246" cy={36 - 2 - ((card.spark[card.spark.length - 1]! - Math.min(...card.spark)) / (Math.max(...card.spark) - Math.min(...card.spark) || 1)) * 32} r="3" fill="var(--text)" />
        </svg>
      )}
      {card.foot && <div className="viz-hc-foot">{card.foot}</div>}
    </motion.div>
  );
}
