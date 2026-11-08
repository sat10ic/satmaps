/* FL1 Coil ladder (NEW view of the FLOW scatter). One row per group with enough strong, tight names; members are ticks on a true-RMV track
   (tight on the right); a co-movement block (coiling share, up today, a 10-session strip). Spec: VISUAL_REDESIGN_SPEC_2026-11-01.md, FL1 and M1-M5.
   The 10-session strip stays hatched until groups.*.up20 exists: no stand-in is drawn. */
import { useEffect, useMemo, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { clamp } from "@/components/lieflat/core";
import { CalmState } from "@/components/foundation/CalmState";
import { COIL_WORD, fisheye, HeatCells, HoverCard, isTightState, nudgeTicks, placeLabels, RankedBarList, useHoverGroup, useHoverPublisher, useJsonOnce, type CardData, type BarRow } from "@/components/viz";
import type { Up20 } from "@/lib/up20";
import { directLabelOrder, tightestRail, type Ladder, type LadderMember, type LadderOpts, type LadderRow } from "@/lib/coilLadder";
import "./coilLadder.css";

const NAME_W = 180, TRACK_W = 420, CO_W = 220, ROW_H = 46;
const xOf = (rmv: number) => ((50 - clamp(rmv, 0, 50)) / 50) * TRACK_W;
const TICK_CLS = (m: LadderMember) => (m.ready ? "is-ready" : isTightState(m.state) ? "is-tight" : "is-loose");

interface Props {
  ladder: Ladder; opts: LadderOpts; onOpts: (p: Partial<LadderOpts>) => void; checked: number; total: number;
  shape: (s: string) => string | null; dist: (s: string) => number | null; onOpenSymbol: (s: string) => void;
  /* industry name -> groups.industry up20 (per-session stocks-up share), from today_slice */
  up20: Map<string, Up20>;
  /* an empty population reads as a calm quiet state, never "no opportunities" */
}

export function CoilLadder({ ladder, opts, onOpts, checked, total, shape, dist, onOpenSymbol, up20 }: Props) {
  /* 20-session scrub: back = sessions before today (0 = today). Replay steps from the oldest back to today at 80 ms, then stops.
     Reduced motion jumps straight to today. */
  const [back, setBack] = useState(0);
  const [playing, setPlaying] = useState(false);
  const reducedNow = useReducedMotion() ?? false;
  const maxBack = useMemo(() => Math.min(19, Math.max(0, ...[...up20.values()].map((u) => u.length - 1))), [up20]);
  useEffect(() => {
    if (!playing) return;
    if (back <= 0) { setPlaying(false); return; }
    const t = setTimeout(() => setBack((b) => b - 1), 80);
    return () => clearTimeout(t);
  }, [playing, back]);
  const replay = () => { if (reducedNow) { setBack(0); setPlaying(false); return; } setBack(maxBack); setPlaying(true); };
  /* only an industry row has a breadth series; sub-industry rows and the OWN row stay calm */
  const winOf = (r: LadderRow): Up20 | null => (r.own || opts.groupBy !== "ind" ? null : up20.get(r.key) ?? null);
  const stripOf = (r: LadderRow): { cells: (number | null)[] | null; up: number | null } => {
    const w = winOf(r);
    if (!w || w.length === 0) return { cells: null, up: r.upToday };
    const idx = Math.max(0, w.length - 1 - back);
    const shown = w.slice(Math.max(0, idx - 9), idx + 1).map((e) => e[1] ?? null);
    const cells = [...Array.from({ length: Math.max(0, 10 - shown.length) }, () => null as number | null), ...shown];
    return { cells, up: back === 0 ? r.upToday : w[idx]?.[1] ?? null };
  };
  const reduced = useReducedMotion() ?? false;
  const bus = useHoverGroup();
  const publish = useHoverPublisher();
  const [lens, setLens] = useState<{ row: string; cx: number } | null>(null);
  const [card, setCard] = useState<CardData | null>(null);
  const [pinned, setPinned] = useState(false);
  const [sel, setSel] = useState<string | null>(null);

  /* the rows as drawn: the group rows, then "On their own" (tight names whose group is not a row) */
  const allRows: LadderRow[] = useMemo(() => {
    const ownTight = ladder.own.filter((m) => isTightState(m.state)).length;
    /* the own row's coiling count is the names inside the ULTRA/TIGHT band (RMV 15 or less), out of the names alone in their group */
    const own: LadderRow = { key: "__own", name: "On their own", rank: null, n: ladder.own.length, strong: ladder.own.length, tight: ladder.own.length, coiling: ownTight, members: ladder.own, upToday: null, tightest: ladder.own[0] ?? null, own: true };
    return ladder.own.length ? [...ladder.rows, own] : ladder.rows;
  }, [ladder]);
  const rowTop = (i: number) => i * ROW_H;
  const AXIS = 24; /* the axis caption sits above the rows */
  const coiledTogether = (r: LadderRow) => r.strong >= 5 && r.coiling / r.strong >= 0.5 && (r.upToday ?? 0) >= 50;

  /* tick positions for a row, with the hovered row's lens applied (M3) and deterministic nudges */
  const tickXs = (r: LadderRow): number[] => {
    const xs = r.members.map((m) => { let x = xOf(m.rmv); if (lens && lens.row === r.key) x = fisheye(x, lens.cx, 3, 60); return clamp(x, 0, TRACK_W); });
    return nudgeTicks(xs, 3, 3);
  };

  /* direct labels: at most 10 (rule L order) plus the tightest name of each row */
  const labels = useMemo(() => {
    const cands: { key: string; x: number; y: number; priority: number }[] = [];
    const seen = new Set<string>();
    const direct = directLabelOrder(ladder, opts.rsMin);
    const memberRow = new Map<string, { r: LadderRow; i: number; m: LadderMember }>();
    allRows.forEach((r, i) => r.members.forEach((m) => memberRow.set(m.s, { r, i, m })));
    const posFor = (r: LadderRow, i: number, m: LadderMember) => {
      let x = xOf(m.rmv);
      if (lens && lens.row === r.key) x = fisheye(x, lens.cx, 3, 60);
      return { x: NAME_W + clamp(x, 0, TRACK_W), y: rowTop(i) + 7 };
    };
    for (const d of direct) {
      const hit = memberRow.get(d.key); if (!hit) continue;
      const p = posFor(hit.r, hit.i, hit.m); cands.push({ key: d.key, ...p, priority: 100 + d.priority }); seen.add(d.key);
    }
    allRows.forEach((r, i) => {
      const t = r.tightest; if (!t || seen.has(t.s)) return;
      const p = posFor(r, i, t); cands.push({ key: t.s, ...p, priority: 1 }); seen.add(t.s);
    });
    return placeLabels(cands, { cap: 10 + allRows.length, gap: 12, maxNudge: 24, w: 52 });
  }, [ladder, opts.rsMin, allRows, lens]);
  const labelText = new Map<string, string>();
  allRows.forEach((r) => r.members.forEach((m) => labelText.set(m.s, m.s)));

  const rail: BarRow[] = tightestRail(ladder, opts.rsMin, 12).map((m) => ({
    key: m.s, label: m.s, value: m.rmv, display: `score ${m.rmv.toFixed(1)}`, end: `stronger than ${Math.round(m.rs)} · ${m.group}`,
    ready: m.ready, highlight: bus.members.includes(m.s), title: `${m.s}: tightness score ${m.rmv.toFixed(1)} (0 to 100; tight is 15 or less), stronger than ${Math.round(m.rs)} of 100 stocks, ${m.group}. ${COIL_WORD[m.state]}.`,
    onOpen: () => onOpenSymbol(m.s),
  }));

  /* the card's 20-session sparkline: the symbol's own candle file, fetched when the card opens (the hook resets when the symbol changes) */
  const url = card ? `/data/candles/${card.key}.json` : null;
  const candles = useJsonOnce<[number, number, number, number, number, string][]>(url);
  const closes = (candles.data ?? []).slice(-20).map((b) => b[3]);
  const cardView: CardData | null = card ? { ...card, spark: closes.length > 1 ? closes : undefined } : null;
  const cardFor = (r: LadderRow, i: number, m: LadderMember, x: number): CardData => {
    const rank = [...r.members].sort((a, b) => a.rmv - b.rmv).findIndex((q) => q.s === m.s) + 1;
    const sentence = !r.own && r.coiling / Math.max(1, r.strong) >= 0.5 ? "Tight base in a group that is also coiling" : "Tight, but alone in its group";
    const d = dist(m.s), sh = shape(m.s);
    const ord = rank === 1 ? "tightest" : rank === 2 ? "2nd-tightest" : rank === 3 ? "3rd-tightest" : `${rank}th-tightest`;
    return {
      key: m.s, x: NAME_W + clamp(x, 0, TRACK_W), y: AXIS + rowTop(i) + ROW_H / 2,
      title: `${m.s} · ${r.own ? "on its own" : r.name}`,
      lines: [
        `Stronger than ${Math.round(m.rs)} of 100 · tightness score ${m.rmv.toFixed(1)} (0 to 100, tight at 15 or less) · ${COIL_WORD[m.state]}${r.own ? "" : `, ${ord} in ${r.name}`}`,
        ...(sh ? [`Shape: ${sh}`] : []),
        ...(d != null ? [`Distance to pivot ${d > 0 ? "+" : ""}${d.toFixed(1)}%`] : []),
        sentence + ".",
      ],
      ready: m.ready,
      foot: m.ready ? "Ready: all four hard gates passed." : undefined,
    };
  };

  const bodyH = Math.max(1, allRows.length) * ROW_H;
  const empty = allRows.length === 0;

  return (
    <div className="cl-root" data-coil-ladder data-viz-chart="">
      <div className="cl-toolbar" role="group" aria-label="Ladder options">
        <span className="viz-seg" role="group" aria-label="Group by">
          {(["ind", "sub"] as const).map((g) => <span key={g} className={"viz-seg-opt" + (opts.groupBy === g ? " is-selected" : "")} role="button" tabIndex={0} aria-pressed={opts.groupBy === g} onClick={() => onOpts({ groupBy: g })}>{g === "ind" ? "Industry" : "Sub-industry"}</span>)}
        </span>
        <span className="viz-seg" role="group" aria-label="Liquidity floor">
          {[3, 5].map((c) => <span key={c} className={"viz-seg-opt" + (opts.liqCr === c ? " is-selected" : "")} role="button" tabIndex={0} aria-pressed={opts.liqCr === c} onClick={() => onOpts({ liqCr: c })}>₹{c} Cr</span>)}
        </span>
        <span className="viz-seg" role="group" aria-label="Strength cutoff">
          {[75, 85].map((c) => <span key={c} className={"viz-seg-opt" + (opts.rsMin === c ? " is-selected" : "")} role="button" tabIndex={0} aria-pressed={opts.rsMin === c} onClick={() => onOpts({ rsMin: c })}>stronger than {c} of 100 over 3 months</span>)}
        </span>
        <span className="viz-seg" role="group" aria-label="Tight names needed per row">
          {[2, 3].map((c) => <span key={c} className={"viz-seg-opt" + (opts.minTight === c ? " is-selected" : "")} role="button" tabIndex={0} aria-pressed={opts.minTight === c} onClick={() => onOpts({ minTight: c })}>{c}+ tight</span>)}
        </span>
      </div>
      <div className="cl-sub" data-rank-header>{allRows.length - (ladder.own.length ? 1 : 0)} {opts.groupBy === "ind" ? "industries" : "sub-industries"} with {opts.minTight}+ strong names trading in a tight range · ranked by published group rank today · each tick is one stock · tighter is further right · hover a tick for its tightness score</div>

      <div className="cl-scrub" role="group" aria-label="Replay the last 20 sessions">
        <button type="button" className="viz-seg-opt cl-play" onClick={replay} disabled={maxBack === 0 || playing}>▶ replay 20 sessions</button>
        <input type="range" aria-label="Session the ladder shows" min={0} max={maxBack} value={maxBack - back} disabled={maxBack === 0}
          onChange={(e) => { setPlaying(false); setBack(maxBack - Number(e.target.value)); }} />
        <span className="cl-scrub-word">{back === 0 ? "today" : `${back} ${back === 1 ? "session" : "sessions"} ago`}</span>
      </div>
      {empty ? (
        <CalmState code="E3" checked={checked} total={total} />
      ) : (
        <div className="cl-grid">
          <div className="cl-body" style={{ width: NAME_W + TRACK_W + CO_W, height: bodyH + 24 }}>
            <div className="cl-axis" style={{ marginLeft: NAME_W, width: TRACK_W }}>
              <span style={{ left: 0 }}>← wider range</span><span style={{ right: 0 }}>tighter range →</span>
            </div>
            {allRows.map((r, i) => {
              const lit = bus.groupId === r.key;
              const hullL = r.members.filter((m) => isTightState(m.state)).map((m) => xOf(m.rmv));
              const xs = tickXs(r);
              const sd = stripOf(r);
              return (
                <motion.div key={r.key} layout={reduced ? false : "position"} className={"cl-row" + (lit ? " is-lit" : "") + (sel === r.key ? " is-sel" : "")} data-viz-g={r.key}
                  style={{ top: AXIS + rowTop(i), height: ROW_H, width: NAME_W + TRACK_W + CO_W, gridTemplateColumns: `${NAME_W}px ${TRACK_W}px ${CO_W}px` }}
                  transition={{ duration: reduced ? 0 : 0.32, ease: [0.16, 1, 0.3, 1] }} data-viz-row={r.key}>
                  <div className="cl-name" role="button" tabIndex={0} title={`${r.name}: ${r.strong} strong, ${r.n} stocks`}
                    onMouseEnter={() => publish(r.key, r.members.map((m) => m.s))} onMouseLeave={() => publish(null)}
                    onClick={() => setSel(sel === r.key ? null : r.key)}>
                    <b>{r.name}</b><span>{r.own ? `${r.strong} names, each alone in its group` : `${r.strong} strong · ${r.n} stocks`}</span>
                  </div>
                  <div className="cl-track" style={{ width: TRACK_W, height: ROW_H }}
                    onMouseMove={(e) => { const b = e.currentTarget.getBoundingClientRect(); setLens({ row: r.key, cx: e.clientX - b.left }); }}
                    onMouseLeave={() => setLens(null)}>
                    <i className="cl-wash cl-wash--tight" style={{ left: xOf(15), width: TRACK_W - xOf(15) }} />
                    <i className="cl-wash cl-wash--ultra" style={{ left: xOf(10), width: TRACK_W - xOf(10) }} />
                    {lit && hullL.length > 0 && <i className="cl-hull" style={{ left: Math.min(...hullL), width: Math.max(2, Math.max(...hullL) - Math.min(...hullL)) }} />}
                    {r.members.map((m, k) => {
                      const x = xs[k] ?? xOf(m.rmv);
                      return (
                        <span key={m.s} role="button" tabIndex={0} data-viz-mark={m.s} className={"cl-tick " + TICK_CLS(m) + (lit ? " is-thick" : "")}
                          style={{ left: x - (lit ? 1.5 : 1), width: lit ? 3 : 2 }}
                          onMouseEnter={() => { if (!pinned) setCard(cardFor(r, i, m, x)); }}
                          onMouseLeave={() => { if (!pinned) setCard(null); }}
                          onFocus={() => { if (!pinned) setCard(cardFor(r, i, m, x)); }}
                          onClick={() => { setPinned(true); setCard(cardFor(r, i, m, x)); }}
                          onKeyDown={(e) => { if (e.key === "Enter") { setPinned(true); setCard(cardFor(r, i, m, x)); } }} />
                      );
                    })}
                  </div>
                  <div className="cl-co">
                    <div className="cl-bar" data-share={r.coiling/Math.max(1,r.strong)} data-n={r.strong} data-unranked={r.strong<5 || undefined}><span>coiled today</span><i><u className={r.strong<5 ? "tex-hatch" : ""} style={{ width: r.strong<5 ? "100%" : `${(100 * r.coiling) / Math.max(1, r.strong)}%` }} /></i><b>{r.strong<5 ? "n too small" : `${r.coiling}/${r.strong}`}</b></div>
                    <div className="cl-bar"><span>{back === 0 ? "up today" : `up ${back}d ago`}</span><i>{sd.up == null ? <u className="tex-hatch" style={{ width: "100%" }} /> : <u style={{ width: `${sd.up}% ${back === 0 ? "today" : `in session ${back} ago`}` }} />}</i><b>{sd.up == null ? "–" : `${sd.up}% ${back === 0 ? "today" : `in session ${back} ago`}`}</b></div>
                    <div className="cl-strip"><HeatCells cells={sd.cells} count={r.n} cellW={12} cellH={8} gap={2} label="stocks up, last 10 sessions" /></div>
                    {coiledTogether(r) && <span className="cl-glyph" title="The group is coiling together">coiling together</span>}
                  </div>
                </motion.div>
              );
            })}
            <svg className="cl-labels" width={NAME_W + TRACK_W + CO_W} height={bodyH + 24} aria-hidden="true">
              {labels.map((l) => (
                <g key={l.key}>
                  <text x={l.x} y={l.y + AXIS} textAnchor="middle" fontSize="12" fontWeight={700} fill="var(--text)">{labelText.get(l.key) ?? l.key}</text>
                </g>
              ))}
            </svg>
            <HoverCard card={cardView} pinned={pinned} boxW={NAME_W + TRACK_W + CO_W} boxH={bodyH + AXIS}
              onClose={() => { setPinned(false); setCard(null); }} />
          </div>
          <aside className="cl-rail" aria-label="Tightest strong names">
            <RankedBarList rows={rail} domain={[0, 50]} reversed sortLabel="Tightest strong names · tighter is longer" ariaLabel="Tightest strong names" labelW={92} track={120}
              empty="No strong name is tight today." />
          </aside>
        </div>
      )}
      {allRows.length > 0 && up20.size === 0 && <div className="cl-note">The 10-session strip is hatched: the stocks-up counts for these groups are not loaded. Up today and tight-now counts are live.</div>}
    </div>
  );
}
