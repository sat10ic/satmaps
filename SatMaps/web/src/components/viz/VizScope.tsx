/* Shared hover layer for every redesigned chart (VISUAL_REDESIGN_SPEC section 3.6, M1, M2, M4).
   Wrap the app once. Inside it:
   - M1 focus + context: hovering a [data-viz-mark] puts data-viz-focus on its chart ([data-viz-chart], else the scope) and data-viz-on on the
     hovered mark and on every mark of its group row ([data-viz-g]). CSS (viz-scope.css) dims every other mark of that chart to 30 % ink.
   - M4 floating card: a mark with data-hc-title (and data-hc-lines, one per line) shows a card. The card is docked where it covers no control,
     link, header, badge or row label: candidates are the area beside the whole chart, the band above or below the hovered row, then beside the
     mark. Every candidate is tested by exact rectangle intersection with the page's chrome (chromeRects). Text is React text nodes only.
     A click pins the card; Esc or a click outside unpins it.
   - M2 linked brushing: a row inside [data-viz-g="<group>"] publishes that group on the shared bus; every [data-viz-g] element of another group
     is dimmed (data-viz-gx). The bus clears after 120 ms.
   The scope renders with display: contents (no layout box). Reduced motion: no transitions, same state and card. */
import { useEffect, useRef, useState, type ReactNode, type FocusEvent, type PointerEvent, type MouseEvent } from "react";
import { useHoverGroup, useHoverPublisher } from "./HoverBus";

interface Rect { left: number; right: number; top: number; bottom: number }
interface Card { key: string; title: string; lines: string[]; rect: Rect; band: Rect; chart: Rect }
const CARD_W = 280, GAP = 12, PAD = 8;

/* controls, links, headers, badges and row-label columns a card must never cover */
const BLOCK = [
  "button", "a", "[role='button']", "[role='link']", "[role='columnheader']", "[role='tab']", ".viz-seg", "[data-viz-toggle]",
  ".cm-h", ".mk-head", ".mk-panel > h2", "h1", "h2", "h3", "h4", "header", "nav", "input", "select", "textarea", "label",
  ".viz-hs-sort", ".viz-rbl-sort", ".sm-flag-bar", ".viz-smf-head", ".rd-viz-bar", ".evb", ".ubadge", ".cm-lk",
  ".viz-hs-name", ".viz-rbl-name", ".cl-name", ".viz-wr-name", ".mp-smf-name", ".viz-su7-name", ".cm-gn", ".viz-os-lbl",
].join(", ");

/* viewport position for a card beside a mark: right when there is room, else left (the pure fallback, no DOM) */
export function floatPlacement(rect: Rect, vw: number, vh: number, cardH = 120): { left: number; top: number } {
  const midY = (rect.top + rect.bottom) / 2;
  const left = rect.right + GAP + CARD_W <= vw ? rect.right + GAP : Math.max(PAD, rect.left - GAP - CARD_W);
  const top = Math.max(PAD, Math.min(midY - cardH / 2, vh - cardH - PAD));
  return { left, top };
}

/* candidate positions in preference order: beside the chart, above or below the row band, then beside the mark.
   A side candidate is offered only when it fits inside the viewport, so it never sits on the mark itself. */
export function candidatesFor(rect: Rect, vw: number, vh: number, cardH: number, band: Rect = rect, chart: Rect = rect): { left: number; top: number }[] {
  const midY = (rect.top + rect.bottom) / 2, midX = (rect.left + rect.right) / 2;
  const clampL = (v: number) => Math.max(PAD, Math.min(v, vw - CARD_W - PAD));
  const clampT = (v: number) => Math.max(PAD, Math.min(v, vh - cardH - PAD));
  const side = (left: number, top: number) => (left >= PAD && left + CARD_W <= vw - PAD ? [{ left, top: clampT(top) }] : []);
  return [
    ...side(chart.right + GAP, band.top),
    ...side(chart.left - GAP - CARD_W, band.top),
    { left: clampL(midX - CARD_W / 2), top: clampT(band.bottom + GAP) },
    { left: clampL(midX - CARD_W / 2), top: clampT(band.top - GAP - cardH) },
    ...side(rect.right + GAP, midY - cardH / 2),
    ...side(rect.left - GAP - CARD_W, midY - cardH / 2),
  ];
}

/* the page's controls, links, headers and label columns as rectangles (visible ones only) */
export function chromeRects(root: ParentNode = document): Rect[] {
  return Array.from(root.querySelectorAll(BLOCK)).flatMap((el) => {
    if (el.closest(".viz-float")) return [];
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 ? [{ left: r.left, right: r.right, top: r.top, bottom: r.bottom }] : [];
  });
}
const overlaps = (a: Rect, b: { left: number; top: number; right: number; bottom: number }) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;

/* the card position actually used: the first candidate that covers no chrome rectangle, else the one covering the fewest */
export function placeCard(rect: Rect, vw: number, vh: number, cardH: number, chrome: Rect[], band: Rect = rect, chart: Rect = rect): { left: number; top: number } {
  const cands = candidatesFor(rect, vw, vh, cardH, band, chart);
  let best = cands[0]!, bestN = Infinity;
  for (const c of cands) {
    const box = { left: c.left, top: c.top, right: c.left + CARD_W, bottom: c.top + cardH };
    const n = chrome.filter((r) => overlaps(r, box)).length;
    if (n === 0) return c;
    if (n < bestN) { best = c; bestN = n; }
  }
  return best;
}

function markOf(target: EventTarget | null): HTMLElement | null {
  return target instanceof Element ? (target.closest("[data-viz-mark]") as HTMLElement | null) : null;
}
function groupRowOf(el: Element | null): HTMLElement | null {
  return (el?.closest("[data-viz-g]") as HTMLElement | null) ?? null;
}
function cardOf(m: HTMLElement): { key: string; title: string; lines: string[] } | null {
  const title = m.getAttribute("data-hc-title");
  if (!title) return null;
  const lines = (m.getAttribute("data-hc-lines") ?? "").split("\n").filter((l) => l.length > 0);
  return { key: title + "|" + (m.getAttribute("data-viz-mark") ?? ""), title, lines };
}
const toRect = (r: DOMRect): Rect => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });

export function VizScope({ children }: { children: ReactNode }) {
  const publish = useHoverPublisher();
  const { groupId } = useHoverGroup();
  const [card, setCard] = useState<Card | null>(null);
  const [pinned, setPinned] = useState(false);
  const [cardH, setCardH] = useState(120);
  const scopeRef = useRef<HTMLDivElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);
  const touched = useRef<Element[]>([]);

  /* M2: dim every grouped element that is not the hovered group (idempotent attribute, no re-render of the charts) */
  useEffect(() => {
    document.querySelectorAll<HTMLElement>("[data-viz-g]").forEach((el) => {
      if (groupId != null && el.getAttribute("data-viz-g") !== groupId) el.setAttribute("data-viz-gx", "");
      else el.removeAttribute("data-viz-gx");
    });
  });

  /* M1: clear the previous focus, then focus the mark's chart and its group row */
  const clearFocus = () => {
    for (const el of touched.current) { el.removeAttribute("data-viz-on"); el.removeAttribute("data-viz-focus"); }
    touched.current = [];
  };
  const focusOn = (m: HTMLElement) => {
    clearFocus();
    const chart = (m.closest("[data-viz-chart]") as HTMLElement | null) ?? scopeRef.current;
    if (chart) { chart.setAttribute("data-viz-focus", ""); touched.current.push(chart); }
    m.setAttribute("data-viz-on", ""); touched.current.push(m);
    const row = groupRowOf(m);
    if (row) {
      row.setAttribute("data-viz-on", ""); touched.current.push(row);
      row.querySelectorAll("[data-viz-mark]").forEach((x) => { x.setAttribute("data-viz-on", ""); touched.current.push(x); });
    }
  };

  const showFor = (m: HTMLElement) => {
    const c = cardOf(m);
    if (!c) { setCard(null); return; }
    const row = (m.closest("[data-viz-g], [data-viz-row]") as HTMLElement | null) ?? m;
    const chart = (m.closest("[data-viz-chart]") as HTMLElement | null) ?? scopeRef.current ?? m;
    setCard({ ...c, rect: toRect(m.getBoundingClientRect()), band: toRect(row.getBoundingClientRect()), chart: toRect(chart.getBoundingClientRect()) });
  };

  const onOver = (e: PointerEvent<HTMLDivElement>) => {
    if (pinned) return;
    const m = markOf(e.target);
    if (m) {
      focusOn(m);
      showFor(m);
      publish(groupRowOf(m)?.getAttribute("data-viz-g") ?? null, []);
    } else {
      clearFocus();
      setCard(null);
      // Member-aware controls publish their own group; delegated clearing must not erase it.
      if (!(e.target instanceof Element && e.target.closest("[data-viz-bus-owner]"))) publish(null);
    }
  };
  const onLeave = () => {
    if (!pinned) { clearFocus(); setCard(null); }
    const focusedBusOwner = document.activeElement instanceof Element && document.activeElement.closest("[data-viz-bus-owner]");
    if (!focusedBusOwner) publish(null);
  };
  const onFocus = (e: FocusEvent<HTMLDivElement>) => {
    if (pinned) return;
    const m = markOf(e.target);
    if (m) { focusOn(m); showFor(m); }
  };
  const onClick = (e: MouseEvent<HTMLDivElement>) => {
    const m = markOf(e.target);
    if (!m) { if (pinned) { setPinned(false); setCard(null); clearFocus(); } return; }
    if (cardOf(m)) { focusOn(m); showFor(m); setPinned(true); }
  };

  /* the card's real height once rendered, so the placement uses it */
  useEffect(() => { if (cardRef.current) setCardH(cardRef.current.getBoundingClientRect().height || 120); }, [card]);

  useEffect(() => {
    if (!pinned) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") { setPinned(false); setCard(null); clearFocus(); } };
    const away = (e: globalThis.MouseEvent) => { if (!markOf(e.target)) { setPinned(false); setCard(null); clearFocus(); } };
    window.addEventListener("keydown", esc);
    window.addEventListener("mousedown", away);
    return () => { window.removeEventListener("keydown", esc); window.removeEventListener("mousedown", away); };
  }, [pinned]);

  const pos = card ? placeCard(card.rect, window.innerWidth, window.innerHeight, cardH, chromeRects(), card.band, card.chart) : null;
  return (
    <div ref={scopeRef} className="viz-scope" data-viz-scope onPointerOver={onOver} onPointerLeave={onLeave} onFocus={onFocus} onClick={onClick}>
      {children}
      {card && pos && (
        <div ref={cardRef} className={"viz-float" + (pinned ? " is-pinned" : "")} role="tooltip" data-hc={card.key} style={{ left: pos.left, top: pos.top }}>
          <div className="viz-hc-title">{card.title}</div>
          {card.lines.map((l, i) => <div key={i} className="viz-hc-line">{l}</div>)}
        </div>
      )}
    </div>
  );
}
