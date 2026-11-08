/* Shared pure helpers for the four approved visual concepts (design/prototype/viz_concepts.html): greedy label placement with a hard cap,
   card docking beside an anchor, number and date words, and the motion class. No DOM, no React: the views and the tests both use these. */

export const LABEL_CAP = 12;

export const clamp = (v: number, a: number, b: number): number => Math.max(a, Math.min(b, v));
export const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

export function fx(v: number | null | undefined, n = 1): string {
  return isNum(v) ? v.toFixed(n) : "missing";
}
export function sgn(v: number | null | undefined, n = 1): string {
  return isNum(v) ? `${v > 0 ? "+" : ""}${v.toFixed(n)}` : "missing";
}
export function intf(v: number | null | undefined): string {
  return isNum(v) ? Math.round(v).toLocaleString("en-IN") : "missing";
}
/* compounded percent return of a list of daily percent returns: prod(1 + v/100) - 1, in percent. Null if any day is missing. */
export function comp(a: (number | null)[]): number | null {
  if (a.some((v) => !isNum(v))) return null;
  return ((a as number[]).reduce((p, v) => p * (1 + v / 100), 1) - 1) * 100;
}

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const WD = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
/* "2026-10-30" -> "30 Oct" */
export function dlabel(s: string | null | undefined): string {
  if (!s || s.length < 10) return "missing";
  return `${Number(s.slice(8, 10))} ${MON[Number(s.slice(5, 7)) - 1]}`;
}
/* "2026-10-30" -> "Fri 30 Oct 2026" */
export function dlong(s: string | null | undefined): string {
  if (!s || s.length < 10) return "missing";
  const wd = new Date(Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10))).getUTCDay();
  return `${WD[wd]} ${dlabel(s)} ${s.slice(0, 4)}`;
}

/* Motion: every effect is gated by the reader's prefers-reduced-motion. Reduced = the class is absent, so no transition runs. */
export function motionClass(reduced: boolean): string {
  return reduced ? "" : "cv-motion";
}

export interface LabelItem { id: string; x: number; y: number; r: number; w: number; h: number }
export interface PlacedLabel { id: string; x: number; y: number; anchor: "start" | "middle" | "end"; cx: number; cy: number }

const CANDS: [number, number][] = [[1, 0], [-1, 0], [0, -1], [0, 1], [0.8, -0.8], [-0.8, -0.8], [0.8, 0.8], [-0.8, 0.8]];
type Box = { x1: number; y1: number; x2: number; y2: number };

/* Greedy placement (port of the prototype): each label tries 8 positions around its mark, and a position is rejected when it overlaps an
   earlier label, covers any mark circle, or leaves the plot. At most `cap` labels are returned, in input order (most important first). */
export function placeLabels(items: LabelItem[], W: number, H: number, top = 2, cap = LABEL_CAP): PlacedLabel[] {
  const placed: Box[] = [];
  const out: PlacedLabel[] = [];
  const hit = (a: Box, b: Box) => !(a.x2 < b.x1 || a.x1 > b.x2 || a.y2 < b.y1 || a.y1 > b.y2);
  const circHit = (c: LabelItem, r: Box) => {
    const nx = clamp(c.x, r.x1, r.x2), ny = clamp(c.y, r.y1, r.y2);
    return Math.hypot(nx - c.x, ny - c.y) < c.r + 1;
  };
  for (const it of items) {
    if (out.length >= cap) break;
    for (const [cx, cy] of CANDS) {
      const gap = it.r + 3;
      const x1 = cx > 0.5 ? it.x + gap : cx < -0.5 ? it.x - gap - it.w : it.x - it.w / 2;
      const y1 = cy < -0.5 ? it.y - gap - it.h : cy > 0.5 ? it.y + gap : it.y - it.h / 2;
      const rc: Box = { x1, y1, x2: x1 + it.w, y2: y1 + it.h };
      if (x1 < 2 || rc.x2 > W - 2 || y1 < top || rc.y2 > H - 2) continue;
      if (placed.some((p) => hit(p, rc))) continue;
      if (items.some((o) => o !== it && circHit(o, rc))) continue;
      placed.push(rc);
      out.push({ id: it.id, x: x1, y: y1, anchor: cx < -0.5 ? "end" : cx > 0.5 ? "start" : "middle", cx, cy });
      break;
    }
  }
  return out;
}

/* Card docking: the card sits beside its anchor (right, else left), vertically centred on it, and never leaves the box. */
export function dockCard(ax: number, ay: number, cardW: number, cardH: number, boxW: number, boxH: number, gap = 16, rightLimit = boxW): { left: number; top: number } {
  let left = ax + gap;
  if (left + cardW > rightLimit - 6) left = ax - gap - cardW;
  left = clamp(left, 6, rightLimit - cardW - 6);
  const top = clamp(ay - cardH / 2, 6, boxH - cardH - 6);
  return { left, top };
}
