/* The frame every step picture shares (design v3 revision 2, section 3): the takeaway title, pointers drawn on the picture,
   a "how to read this" line (at most 15 words), hover or tap for the exact figures, a "show as table" switch, and a draw-in
   motion that runs once in reading order and is skipped under prefers-reduced-motion (pictures.css).
   Chart craft (coordinator, 16 Nov): one axis per picture; one highlighted thing, the rest grey; text in ink colours only;
   labels on the few marks that matter; 2px gaps between fills; diverging = teal / grey / amber; no pie, no rainbow.
   The figure's text alternative (role="img" aria-label) is built by each picture from the same numbers it draws. */
import { useEffect, useLayoutEffect, useRef, useState, type ReactNode, type MouseEvent as RPE } from "react";
import "./pictures.css";

export interface TableSpec { cols: string[]; rows: (string | number)[][] }
/* hover / tap figures: a mark's handlers send a "pc-tip" DOM event up to its figure's drawing box, which draws the small box.
   (A DOM event, not React context: the picture components build their marks before the Figure that hosts them renders.) */
const send = (e: RPE<Element>, text: string | null) => e.currentTarget.dispatchEvent(new CustomEvent("pc-tip", { bubbles: true, detail: text == null ? null : { text, x: e.clientX, y: e.clientY } }));
/** hover and tap handlers for one mark (or a larger invisible hit target): the exact figure in a small box */
export function useHit() {
  return (text: string) => ({ "data-tip": text, onPointerEnter: (e: RPE<Element>) => send(e, text), onPointerMove: (e: RPE<Element>) => send(e, text), onPointerLeave: (e: RPE<Element>) => send(e, null), onClick: (e: RPE<Element>) => send(e, text), tabIndex: -1 as const });
}

const useIso = typeof window === "undefined" ? useEffect : useLayoutEffect;
/** the drawn width of a box, for pictures that lay their marks out in pixels (720 until measured; 720 in tests) */
export function useWidth(def = 720) {
  const ref = useRef<HTMLDivElement>(null); const [w, setW] = useState(def);
  useIso(() => { const el = ref.current; if (!el || typeof ResizeObserver === "undefined") return; const f = () => { const v = Math.round(el.clientWidth); if (v > 0) setW(v); }; f(); const ro = new ResizeObserver(f); ro.observe(el); return () => ro.disconnect(); }, []);
  return [ref, w] as const;
}

export interface FigureProps {
  pic: string; title: string; how: string; alt: string; table: TableSpec;
  /** the plain form this picture replaces (gallery only): drawn small and grey beside it */
  before?: ReactNode; beforeLabel?: string;
  /** note under the picture, e.g. "needs history data" or "sample data until the data file lands" */
  note?: string; sample?: boolean; children: ReactNode; values?: Record<string, string | number>; el?: string;
  /** extra controls beside the table switch (e.g. "all stocks" on the dot pile); howMore: hover text on the how-to-read line */
  extra?: ReactNode; howMore?: string; after?: ReactNode;
}
/** one picture: header (title + how), the drawing (role=img), table switch, tooltip */
export function Figure({ pic, title, how, alt, table, before, beforeLabel, note, sample, children, values, el, extra, howMore, after }: FigureProps) {
  const [tab, setTab] = useState(false); const [tip, setTip] = useState<{ x: number; y: number; text: string } | null>(null);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => { const el = box.current; if (!el) return; const f = (ev: Event) => { const d = (ev as CustomEvent<{ text: string; x: number; y: number } | null>).detail; if (!d) { setTip(null); return; } const r = el.getBoundingClientRect(); setTip({ x: Math.min(Math.max(d.x - r.left, 8), r.width - 8), y: d.y - r.top, text: d.text }); };
    el.addEventListener("pc-tip", f); return () => el.removeEventListener("pc-tip", f); }, []);
  const data = values ? Object.fromEntries(Object.entries(values).map(([k, v]) => [`data-${k}`, String(v)])) : {};
  return (
    <figure className={`pc-fig${before ? " has-before" : ""}`} data-pic={pic} data-el={el} data-sample={sample ? "1" : undefined} {...data}>
      <figcaption className="pc-cap">
        <h3 className="pc-title" data-pc="title">{title}</h3>
        <p className="pc-how" data-pc="how" title={howMore}><span className="pc-how-k">How to read this:</span> {how}{howMore ? <span className="pc-more" aria-label={howMore}> ⓘ</span> : null}</p>
      </figcaption>
      <div className="pc-body">
        {before ? <div className="pc-before" data-pc="before" aria-label="The plain form this replaces"><span className="pc-before-k">{beforeLabel ?? "Before"}</span>{before}</div> : null}
        <div className="pc-main">
          <div ref={box} className="pc-draw-box" hidden={tab} role="img" aria-label={alt} data-pc="img" onPointerLeave={() => setTip(null)}>
              {children}
              {tip ? <div className="pc-tip" role="presentation" style={{ left: tip.x, top: tip.y }}>{tip.text}</div> : null}
          </div>
          {after}
          {tab ? <div className="pc-table-wrap"><table className="pc-table" data-pc="table"><thead><tr>{table.cols.map((c) => <th key={c} scope="col">{c}</th>)}</tr></thead>
            <tbody>{table.rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody></table></div> : null}
          <div className="pc-foot">
            <button type="button" className="pc-switch" aria-pressed={tab} data-pc="switch" onClick={() => setTab((v) => !v)}>{tab ? "Show as picture" : "Show as table"}</button>
            {extra}
            {note ? <span className={`pc-note${sample ? " is-sample" : ""}`} data-pc="note">{note}</span> : null}
          </div>
        </div>
      </div>
    </figure>
  );
}

/* number words */
export const MINUS = "−";
export const sgn = (v: number, d = 0) => { const s = Math.abs(v).toFixed(d); return `${v < 0 && Number(s) !== 0 ? MINUS : v > 0 && Number(s) !== 0 ? "+" : ""}${s}`; };
export const rupees = (v: number) => `${v < 0 ? MINUS : ""}₹${Math.round(Math.abs(v)).toLocaleString("en-IN")}`;
export const price = (v: number) => `₹${v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
export const pct = (v: number, d = 1) => `${sgn(v, d)}%`;
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const day = (iso: string) => (/^\d{4}-\d{2}-\d{2}/.test(iso) ? `${Number(iso.slice(8, 10))} ${MON[Number(iso.slice(5, 7)) - 1]}` : iso);
export const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
/** a linear scale */
export const lin = (d0: number, d1: number, r0: number, r1: number) => (v: number) => (d1 === d0 ? (r0 + r1) / 2 : r0 + ((v - d0) / (d1 - d0)) * (r1 - r0));

/** colours: tokens only (desk-clean.css defines --dc-* for light and dark) */
export const C = {
  teal: "var(--dc-teal)", amber: "var(--dc-amber)", grey: "var(--dc-grey)", greySoft: "var(--dc-grey-soft)", ink: "var(--dc-ink)", ink2: "var(--dc-ink2)", ink3: "var(--dc-ink3)",
  line: "var(--dc-line)", page: "var(--dc-page)", tealSoft: "var(--dc-teal-soft)", amberSoft: "var(--dc-amber-soft)", panel: "var(--dc-panel)",
};
/** diverging teal / grey / amber around a neutral grey midpoint; t in [-1, 1] (positive = teal) */
export function diverge(t: number): string {
  const a = Math.round(clamp(Math.abs(t), 0, 1) * 100);
  return a === 0 ? C.greySoft : `color-mix(in srgb, ${t > 0 ? C.teal : C.amber} ${a}%, ${C.greySoft})`;
}
/** sequential, one hue light to dark; t in [0, 1] */
export const seq = (t: number) => `color-mix(in srgb, ${C.teal} ${Math.round(15 + clamp(t, 0, 1) * 85)}%, ${C.page})`;

/** label placement: each label keeps its x; moved down in steps of h until it overlaps no label already placed (x span = its width w, anchored at x with anchor "start" | "end") */
export function place<T extends { x: number; y: number; w: number; end?: boolean }>(items: T[], h = 13): (T & { ly: number })[] {
  const out: (T & { ly: number })[] = [], span = (l: T): [number, number] => (l.end ? [l.x - l.w, l.x] : [l.x, l.x + l.w]);
  for (const l of [...items].sort((a, b) => a.y - b.y)) {
    let ly = l.y; const [a0, a1] = span(l);
    for (let k = 0; k < 40; k++) { const hit = out.some((p) => { const [b0, b1] = span(p); return Math.abs(p.ly - ly) < h && a0 < b1 && b0 < a1; }); if (!hit) break; ly += h; }
    out.push({ ...l, ly });
  }
  return out;
}
/** rough text width in px at 11-12px Space Grotesk */
export const tw = (s: string, px = 12) => s.length * px * 0.56;

/** "today" when a picture's file is from the price session, else "on <day>" (a file that lags the prices says so on its face) */
export const whenOf = (asOf?: string | null, prices?: string | null) => (!asOf || !prices || asOf === prices ? "today" : `on ${day(asOf)}`);
export const fileNote = (file: string, asOf?: string | null, prices?: string | null) => (asOf ? `${file}, ${day(asOf)}${prices && asOf !== prices ? ` (prices are ${day(prices)})` : ""}.` : undefined);

/** a picture whose data file is not on this copy (or holds nothing to draw): the frame, a plain sentence, nothing drawn, no crash */
export function NotBuilt({ pic, file, before }: { pic: string; file: string; before?: ReactNode }) {
  const why = `Not built yet: ${file} is not on file here.`;
  return <Figure pic={pic} title={why} how="This picture is drawn once its data file is built." alt={why} table={{ cols: ["File", "Note"], rows: [[file, "not built yet"]] }} before={before} values={{ empty: 1 }}><p className="pc-empty" data-pc="empty">{why}</p></Figure>;
}
