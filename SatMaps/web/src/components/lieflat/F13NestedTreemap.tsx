/* PORT of lieflat catalogue F13 "Nested Treemap" (painter; the layout stays the app's squarified layout, already shared by MAP and RADAR).
   Source: ~/.claude/skills/lieflat-charts/templates/basics-gallery.html, card "Where the work went", block `// ════ C9 · nested treemap ════`,
   plus the "F13 Nested Treemap hard rules" in SKILL.md section 4.
   Visual grammar kept from the template: AREA is the value and nothing else is scaled by it; a PARENT BAND carries the group title (paper ground, bold small caps, no heavy bar),
   groups are separated by paper-coloured gaps (itemStyle borderColor = paper, gapWidth 2-3), leaves are flat solid fills with a top-left label (name bold 12 / value below), hover emphasis is an
   ink outline (ancestor focus = the band lights up), no gradients, no shadows, deterministic. The template is ECharts; this painter draws the same structure in plain
   absolutely-positioned elements so the screens keep their drill-down, tooltip and keyboard behaviour.
   Hard rules honoured: the hierarchy is read from bands + gaps (not from random leaf shades); colour is a SECOND variable and the host must say so in the subtitle
   ("area = ..., colour = ..."); labels that do not fit are hidden, never shrunk below 11 px; every tile is a real record (title + click). Up / down colours always travel with a
   glyph and a sign in the label (colour-blind rule). At most two pre-attentive attributes on a tile: area and fill. */
import type { CSSProperties, KeyboardEvent, MouseEvent, ReactNode } from "react";
import "./lf.css";

export interface TmRect { x: number; y: number; w: number; h: number }
export interface TmBlock { key: string; title: string; sub?: string; value?: ReactNode; rect: TmRect; thin?: boolean; onHead?: () => void; headTitle?: string; extra?: ReactNode }
export interface TmTile { key: string; x: number; y: number; w: number; h: number; more?: boolean }
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: (e: MouseEvent) => { e.stopPropagation(); f(); }, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });

export function F13NestedTreemap<T extends TmTile>({ width, height, blocks, tiles, fill, dark, name, value, dim, aria, onTile, onHover, children, style }: {
  width: number; height: number; blocks: TmBlock[]; tiles: T[]; fill: (t: T) => string; dark: (t: T) => boolean; name: (t: T) => string; value: (t: T) => ReactNode;
  dim?: (t: T) => boolean; aria: (t: T) => string; onTile: (t: T) => void; onHover?: (t: T | null, e?: MouseEvent) => void; children?: ReactNode; style?: CSSProperties;
}) {
  return (
    <div className="lf-tm" style={{ width, height, ...style }} onMouseLeave={() => onHover?.(null)}>
      {blocks.map((b) => (
        <div key={b.key} className="lf-tm-block" style={{ left: b.rect.x, top: b.rect.y, width: b.rect.w, height: b.rect.h }}>
          <div className={"lf-tm-band" + (b.thin ? " is-thin" : "") + (b.onHead ? " is-click" : "")} title={b.headTitle} {...(b.onHead ? act(b.onHead) : {})}>
            <span>{b.title}</span>{b.sub && <em>{b.sub}</em>}{b.extra}{b.value != null && <b>{b.value}</b>}
          </div>
        </div>
      ))}
      {tiles.map((t) => {
        const big = t.w >= 110 && t.h >= 50, mid = t.w >= 60 && t.h >= 40, f = fill(t);
        return (
          <div key={t.key} className={"lf-tm-tile" + (dark(t) ? " is-dark" : "") + (t.more ? " is-more" : "") + (dim?.(t) ? " is-dim" : "")} style={{ left: t.x, top: t.y, width: t.w, height: t.h, background: t.more ? undefined : f }}
            {...act(() => onTile(t))} aria-label={aria(t)} onMouseMove={(e) => onHover?.(t, e)}>
            {(() => { const nm = String(name(t)), fit = nm.length * (big ? 8.4 : 7.2) + 10 <= t.w && t.h >= 24; return fit ? <span className="lf-tm-name" style={{ fontSize: big ? 13 : 11 }}>{nm}</span> : null; })()}
            {mid && !t.more && <span className="lf-tm-val">{value(t)}</span>}
          </div>
        );
      })}
      {children}
    </div>
  );
}
