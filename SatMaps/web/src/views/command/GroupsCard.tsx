import { CommandVerdict } from "./CommandVerdict";
/* GROUPS (COMMAND, C6 of design/UI_ATTENTION_REVAMP_2026-10-28.md): the cluster card and the exit card are ONE list now. Row = group name · state word · k/n ticks (one tick = one stock) ·
   ● members that are lit in Presence (4+ flags) · the leader. The 10-session score sparkline moved to the hover. Sources: cluster_radar.json (moving / cooling / quiet), alerts.json EXIT_WATCH
   stories merged exactly like the notifications (lib/stories.ts), positions_copilot.json (the owner's positions, under the list). Ink only: no blue outside an ACT row. */
import { useLayoutEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { hooks } from "@/lib/testhooks";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { TickInline } from "@/components/lieflat/F5TickRows";
import { HeatCells, ShareBar, ViewToggle, useJsonOnce, useViewMode } from "@/components/viz";
import { up20Cells, type Up20 } from "@/lib/up20";
import "./groups-u8.css";
import { useFitRows } from "@/lib/fitRows";
import { mergeStories, exitFacts, alsoSeen, plainName, type AlertEv } from "@/lib/stories";
import { stateWord } from "@/lib/radar";

const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dmon = (d: string | null | undefined) => (d ? `${Number(d.slice(8, 10))} ${MON[Number(d.slice(5, 7)) - 1]}` : "–");

export interface RGroup { id: string; name: string; rank: number; score: number; state: string; n: number; smallN?: boolean; members?: string[]; metrics: { accBreadth?: { k: number; n: number; pct: number }; turnoverShareZ?: number }; leaders?: { s: string; chasing?: boolean; hint?: string }[] }
export interface Radar { meta: { session: string }; lenses: { sub: { groups: RGroup[] } }; history: { dates: string[]; groups: Record<string, { score: (number | null)[] }> } }

/* the owner's positions (positions_copilot.json, web/tools/copilot.py) */
interface PosRec { symbol?: string; s?: string; decision?: { state?: string | null; action?: string | null; headline?: string; add_back?: { text?: string } | null }; damage?: { label?: string | null; idio_adr?: number | null }; levels?: { catastrophic?: { level?: number } | null; trading_stop?: number | null }; trade?: { close?: number } }
export interface PosCopilot { status?: string; asof?: string; positions?: PosRec[]; summary?: { n?: number; message?: string } }
const ACT_WORD: Record<string, [string, string]> = { EXIT: ["▼ Exit", "is-exit"], TRIM_HALF_RECLAIM_WATCH: ["Trim half, watch the reclaim", "is-amber"], HOLD: ["■ Hold", "is-quiet"], TAKE_PROFIT: ["▲ Take profit", "is-ink"], RE_ENTER: ["▶ Re-enter", "is-ink"], HOLD_THROUGH: ["■ Hold through", "is-quiet"] };
const DMG_WORD: Record<string, string> = { BETA_FLUSH: "fell with the market", RETAIL_SHAKEOUT: "small holders shaken out", DISTRIBUTION: "big players selling", MIXED: "mixed cause" };
const px0 = (v: number | null | undefined) => (v == null ? "–" : v >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : v.toFixed(1));
export function Positions({ P }: { P: PosCopilot | null }) {
  if (!P) return <div className="cm-pos" {...hooks("C-HD")}><span className="cm-na">Loading positions…</span></div>;
  const L = P.positions ?? [];
  if (!L.length) { const m = P.summary?.message ?? "none on file. Add them to design/data/positions/positions.json, import a Zerodha holdings CSV, or put Dhan credentials in .env."; return <div {...hooks("C-HD")} className="cm-pos cm-howto" title={`${m} (positions_copilot.json status ${P.status ?? "unknown"}, as of ${P.asof ?? "?"})`}><b>Positions:</b> {/none on file|no open positions/i.test(m) ? "none on file" : m}</div>; }
  return (
    <div className="cm-pos cm-poslist" aria-label="Your open positions" {...hooks("C-HD")}>
      <div className="cm-posh"><b>Your positions</b> <span className="cm-sub">{L.length} open · as of {P.asof ? dmon(P.asof) : "?"}</span></div>
      {L.map((p) => { const sym = p.symbol ?? p.s ?? "?", st = p.decision?.state ?? p.decision?.action ?? "HOLD", [word, cls] = ACT_WORD[st] ?? [st, "is-quiet"], dl = p.damage?.label ?? "", hard = p.levels?.catastrophic?.level, rec = p.levels?.trading_stop;
        return (
          <div key={sym} className="cm-ps2" title={`${sym}: ${p.decision?.headline ?? ""}${p.decision?.add_back?.text ? " " + p.decision.add_back.text : ""}`}>
            <b className="cm-ps">{sym}</b><span className={"cm-chip " + cls}>{word}</span>
            <span className="cm-pk">{dl ? DMG_WORD[dl] ?? dl.toLowerCase().replace(/_/g, " ") : "no fall to explain"}</span>
            <span className="cm-pk">hard stop <b>₹{px0(hard)}</b> · reclaim <b>₹{px0(rec)}</b></span>
          </div>);
      })}
    </div>
  );
}

interface GRow { key: string; name: string; exit?: boolean; word: string; cls: string; k: number; n: number; unit: number; of: number; end: string; lit: number; lead?: string; tip: string; cells: (number | null)[] | null }
/* U8: the 10-session breadth of each group, looked up by name (every sub-industry name matches a today_slice group) */
interface SliceGroups { groups?: Partial<Record<"theme" | "industry", { name: string; up20?: Up20 }[]>> }
export function GroupsCard({ R, A, pos, lit, onOpen, retired = false }: { retired?: boolean; R: Radar | null; A: { latestSession: string; events: AlertEv[] } | null; pos: PosCopilot | null; lit: Set<string>; onOpen: (s: string) => void }) {
  const gmode = retired ? "classic" : "new";
  const slice = useJsonOnce<SliceGroups>("/data/today_slice.json");
  const up = useMemo(() => {
    const m = new Map<string, Up20>();
    for (const k of ["theme", "industry"] as const) for (const x of slice.data?.groups?.[k] ?? []) if (x.up20 && !m.has(x.name)) m.set(x.name, x.up20);
    return m;
  }, [slice.data]);
  const stories = useMemo(() => mergeStories((A?.events ?? []).filter((x) => x.session === A?.latestSession && x.state === "EXIT_WATCH")).sort((a, b) => (b.leaderDdAdr ?? 0) - (a.leaderDdAdr ?? 0)), [A]);
  const rows = useMemo<{ rows: GRow[]; unconfirmed: string[] }>(() => {
    const G = (R?.lenses.sub.groups ?? []).filter((g) => !g.smallN), byId = new Map(G.map((g) => [g.id, g])), hist = R?.history.groups ?? {};
    const litOf = (g: RGroup | undefined) => (g?.members ?? []).filter((s) => lit.has(s)).length;
    const gRow = (g: RGroup): GRow => { const { word, cls, tip } = stateWord(g.state), a = g.metrics.accBreadth, sc = (hist[g.id]?.score ?? []).slice(-10).filter((v): v is number => v != null);
      return { key: g.id, name: plainName(g.name), word, cls, k: a?.k ?? 0, n: a?.n ?? 0, unit: 1, of: a?.n ?? 0, end: a ? `${a.k}/${a.n}` : "–", lit: litOf(g), lead: g.leaders?.[0]?.s, cells: up20Cells(up.get(g.name), 10), tip: `${g.name}: ${tip} Big buyers adding in ${a?.k ?? "–"} of ${a?.n ?? "–"} stocks${a ? ` (${a.pct}%)` : ""}. Group score ${g.score}${sc.length > 1 ? `, last ${sc.length} sessions: ${sc.map((v) => v.toFixed(0)).join(" → ")}` : ""}. Other leaders: ${(g.leaders ?? []).slice(1, 4).map((x) => x.s).join(", ") || "none"}.` }; };
    const moving = G.filter((g) => g.state === "ACTIVE" || g.state === "EMERGING").sort((a, b) => a.rank - b.rank).map(gRow);
    const exits: GRow[] = stories.map((e) => { const g = byId.get(e.group); return { key: "x" + e.group, name: plainName(e.name), exit: true, word: "Losing steam", cls: "is-down", k: 0, n: 0, unit: 0.25, of: 3, end: `${(e.leaderDdAdr ?? 0).toFixed(1)}`, lit: litOf(g), lead: e.leaders?.[0]?.s, cells: up20Cells(up.get(g?.name ?? e.name), 10),
      tip: `${plainName(e.name)}: ${exitFacts(e).join("; ")}. Leaders slipped ${e.leaderDdAdr ?? "?"} average daily ranges from their 10-day high${e.leaderDdPct != null ? ` (${Math.round(Math.abs(e.leaderDdPct))}% off the high)` : ""}. Leaders: ${(e.leaders ?? []).map((l) => l.s).join(", ")}. ${alsoSeen(e)}` }; });
    /* one source for "losing steam": the alert stories. A radar group the radar itself marks EXIT_WATCH but the alert engine did not confirm is not drawn as an exit (the two old cards disagreed about exactly this); it is named in the header hover. */
    const seen = new Set([...moving, ...exits].map((r) => r.key)), storyIds = new Set(stories.flatMap((e) => [e.group, ...(e.also ?? []).map((x) => x.group)]));
    const rest = G.filter((g) => !seen.has(g.id) && !storyIds.has(g.id) && g.state !== "EXIT_WATCH").sort((a, b) => (a.state === "COOLING" ? 0 : 1) - (b.state === "COOLING" ? 0 : 1) || a.rank - b.rank).map(gRow);
    return { rows: [...moving, ...exits, ...rest], unconfirmed: G.filter((g) => g.state === "EXIT_WATCH" && !storyIds.has(g.id)).map((g) => plainName(g.name)) };
  }, [R, stories, lit, up]);
  const nMove = rows.rows.filter((r) => r.word === "Moving together" || r.word === "Starting to move").length, nExit = rows.rows.filter((r) => r.exit).length;
  /* the fit reserve is the measured height of the positions block (it grows with the positions list), plus the card padding */
  const posRef = useRef<HTMLDivElement>(null); const [posH, setPosH] = useState(40);
  useLayoutEffect(() => { const el = posRef.current; if (!el) return; const m = () => setPosH(Math.ceil(el.getBoundingClientRect().height) + 6); m(); const ro = new ResizeObserver(m); ro.observe(el); return () => ro.disconnect(); }, [pos]);
  const { cardRef, listRef, shown } = useFitRows<HTMLElement, HTMLDivElement>(rows.rows.length, "cm-rr", 2, [R, A, posH], posH + 14, !retired);
  const head = R || A ? `Groups: ${nMove} moving together or starting to move, ${nExit} losing steam` : "Groups";
  return (
    <section className="cm-card cm-groups" data-viz-chart="" aria-label="Groups" ref={cardRef} {...hooks("C-GR")}>
      <div className="cm-h"><h2>{head}</h2><CommandVerdict id="cluster_radar_states" /><span className="cm-sub cm-right" title={`One tick = one stock where big buyers were adding. ● = members of the group that are lit in Presence today (4 or more flags). Exit-watch groups are merged into one story each, as in the alert notifications.${rows.unconfirmed.length ? ` The radar also marks ${rows.unconfirmed.join(", ")} as slipping, but the alert engine did not confirm it, so they are not drawn as exits.` : ""}`}>{rows.rows.length - shown > 0 ? `+${rows.rows.length - shown} quiet` : ""}</span></div>
      <p data-rank-header>Sorted by published group rank; losing-steam groups by leader drawdown.</p>
      <div className="cm-rows" ref={listRef}>
        {rows.rows.map((g) => (
          <div key={g.key} className="cm-rr cm-gr" data-viz-g={g.key} title={g.tip}>
            <span className="cm-gn">{g.name}</span>
            <span className={"cm-state " + g.cls}>{g.word}</span>
            <span className="cm-gshare">{gmode === "new" && !g.exit && g.n ? <ShareBar k={g.k} n={g.n} w={88} /> : g.exit ? <TickInline value={Number(g.end)} unit={g.unit} of={g.of} end={g.end} w={88} title={g.tip} /> : g.n ? <TickInline value={g.k} unit={1} of={g.n} end={g.end} w={88} title={`Big buyers adding in ${g.k} of ${g.n} stocks (one tick = one stock)`} /> : <span className="cm-na">–</span>}{gmode === "new" && <HeatCells cells={g.cells} count={g.n} cellW={8} cellH={7} gap={1} label={`${g.name}, stocks up`} />}</span>
            <span className="cm-lit" title={g.lit ? `${g.lit} member${g.lit === 1 ? " is" : "s are"} lit in Presence today` : "no member is lit in Presence today"}>{g.lit > 0 ? `${g.lit} with 4+ signs on today` : ""}</span>
            <span className="cm-ld">{g.lead && <button type="button" className="cm-lk" {...act(() => onOpen(g.lead!))}>{g.lead}</button>}</span>
          </div>
        ))}
        {!rows.rows.length && <div className="cm-empty">{R ? "No group is ranked yet." : "Loading…"}</div>}
      </div>
      <div ref={posRef}><Positions P={pos} /></div>
    </section>
  );
}
