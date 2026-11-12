/* RADAR: the theme-tells strip (W2 UI). Answers: act / hold / exit and is something unusual. Which themes are rolling over (take profits fast), which are trending, which are being bought quietly,
   which are warming up early, and for the stocks inside: who leads, who lags, and how fast to sell.
   Data: public/data/theme_tells.json (web/tools/theme_tells.py). ALL UNTESTED except follow-through (PROMISING): every badge is outlined, none is a buy signal; an "up" badge carries a triangle and a word.
   ONE visual: lieflat F10 Dot Heat, one tiny row per theme, four dots = the four exit signs (a big ink dot = that sign is on, a tiny dot = off), so "2 of 4 signs" reads at a glance.
   Source skills: ~/.claude/skills/lieflat-charts (F10 Dot Heat: dot AREA is the value, a silent cell keeps a tiny dot; card anatomy: conclusion sentence first, legend in the sub line)
   and ~/.claude/skills/visualization-builder (one message per chart; direct labels; the finding is in the title, not the variable name). */
import { useEffect, useMemo, useState, type KeyboardEvent } from "react";
import { F10DotHeat } from "@/components/lieflat/F10DotHeat";
import { plainName } from "@/lib/stories";
import { themeBadgeWord, themeLabelPlain } from "@/lib/plain";

export interface TTMember { sym: string; role: string | null; stage: string | null; exitMode: string | null; exitWhy: string | null; rankDelta5?: number | null; laggardSpikeVeto?: boolean; retDayPct?: number | null; rsRank?: number | null; note?: string | null }
export interface Sign { on: boolean; label: string | null }
export interface TTTheme {
  lens: string; name: string; n: number; members: TTMember[]; tag: string; followThroughRate: number | null; ftN: number; preRotation: boolean;
  silentSurge: { flag: boolean; daysAgo?: number | null; breadthUpPct?: number | null };
  exitPressure: { state: string; on: number; of: number; labels: string[]; rrg: Sign; breadth: Sign; followThrough: Sign; leader: Sign & { sym?: string | null } };
  exitMode?: string; exitRule?: string; exitWhy?: string; breadthThrust?: { fired: boolean };
}
interface TTData { session: string; status?: string; themes: Record<string, TTTheme> }

let cache: Promise<TTData | null> | null = null;
export function useThemeTells(): TTData | null | undefined {
  const [d, setD] = useState<TTData | null | undefined>(undefined);
  useEffect(() => { cache ??= fetch("/data/theme_tells.json").then((r) => (r.ok ? (r.json() as Promise<TTData>) : null)).catch(() => null); let live = true; void cache.then((x) => live && setD(x)); return () => { live = false; }; }, []);
  return d;
}

const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dmon = (d: string) => `${Number(d.slice(8, 10))} ${MON[Number(d.slice(5, 7)) - 1]}`;

/* the five badges: a glyph and a word always travel with the colour */
export type BadgeKey = "ROLLING" | "TRENDING" | "SILENT" | "EARLY" | "FADE";
export const BADGE: Record<BadgeKey, { word: string; glyph: string; cls: string; tip: string }> = {
  ROLLING: { word: themeBadgeWord("ROLLING").body, glyph: "▼", cls: "is-down", tip: "Three or more of the four exit signs are on: the theme is turning down. If you hold stocks in it, take profits fast. (Tag ROLLING_OVER)" },
  TRENDING: { word: themeBadgeWord("TRENDING").body, glyph: "▲", cls: "is-up", tip: "Breakouts by this theme's stocks have mostly held over the last 60 sessions (over 60% still above the breakout close 5 sessions later)." },
  SILENT: { word: themeBadgeWord("SILENT").body, glyph: "◉", cls: "is-ink", tip: "On a flat or down market day the theme's typical stock rose a lot, most members were up and delivery was above normal: someone is buying it quietly. (Tag SILENT_SURGE)" },
  EARLY: { word: themeBadgeWord("EARLY").body, glyph: "▲", cls: "is-up-soft", tip: "The theme is turning up in the rotation chart while its stocks are coiling tight: money may be arriving before the move shows. Low evidence. (Tag EARLY_ROTATION)" },
  FADE: { word: themeBadgeWord("FADE").body, glyph: "", cls: "is-amber", tip: "Fewer than 35% of recent breakouts held: buy pullbacks in this theme, never breakout highs. (Tag FADE_PRONE)" },
};
export function badgesOf(t: TTTheme): BadgeKey[] {
  const b: BadgeKey[] = [];
  if (t.exitPressure.state === "ROLLING_OVER" && (t.exitPressure.labels?.length ?? 0) >= 3) b.push("ROLLING");
  if (t.tag === "TRENDING") b.push("TRENDING");
  if (t.silentSurge.flag) b.push("SILENT");
  if (t.preRotation) b.push("EARLY");
  if (t.tag === "FADE_PRONE") b.push("FADE");
  return b;
}
/* what to look at first: someone buying quietly, an early turn up, then the exit warnings (take profits), then what is trending */
export const SCORE: Record<BadgeKey, number> = { SILENT: 100, EARLY: 90, ROLLING: 70, TRENDING: 60, FADE: 8 };
export const FIRST = 5;
const COLLAPSED = 2;

export const ROLE: Record<string, string> = { ALPHA_LEADER: "leader", CHALLENGER: "challenger", SYMPATHY_LAGGARD: "laggard" };
export const STAGE: Record<string, string> = { BROKE_OUT: "broke out", COILING: "coiling tight", PULLING_BACK: "pulling back", BROKEN: "under its 50-day" };
export const EXIT: Record<string, { word: string; glyph: string; cls: string; tip: string }> = {
  FAST: { word: "FAST", glyph: "▼", cls: "is-down", tip: "Take profits fast." }, TIGHTEN: { word: "TIGHTEN", glyph: "", cls: "is-amber", tip: "Tighten the stop." },
  LET_RUN: { word: "LET RUN", glyph: "▲", cls: "is-up", tip: "Let it run." }, NORMAL: { word: "STANDARD", glyph: "■", cls: "is-quiet", tip: "The standard exit ladder." },
};
export const SIGNS: [keyof Pick<TTTheme["exitPressure"], "rrg" | "breadth" | "followThrough" | "leader">, string, string][] = [
  ["rrg", "Rotation turning down", "the relative-rotation chart moved from leading to weakening, or its heading points down-left"],
  ["breadth", "Fewer stocks above their 20-day", "the share of members above their 20-day average fell sharply from its recent peak"],
  ["followThrough", "Breakouts not holding", "recent breakouts in this theme are failing to hold"],
  ["leader", "Leader slipping", "the theme's top stock closed under its 21-day average on above-median volume"],
];

export function leadSentence(L: TTTheme[]): { text: string; sub: string } {
  const rolling = L.filter((t) => t.exitPressure.state === "ROLLING_OVER"), silent = L.filter((t) => t.silentSurge.flag), early = L.filter((t) => t.preRotation), trending = L.filter((t) => t.tag === "TRENDING"), fade = L.filter((t) => t.tag === "FADE_PRONE");
  const names = (x: TTTheme[]) => (x.length > 0 && x.length <= 2 ? ` (${x.map((t) => plainName(t.name)).join(", ")})` : "");
  const p: string[] = [];
  p.push(rolling.length ? `${rolling.length} ${rolling.length === 1 ? "theme is" : "themes are"} rolling over${names(rolling)}` : "No theme is rolling over");
  if (silent.length) p.push(`${silent.length} ${silent.length === 1 ? "is" : "are"} being bought quietly${names(silent)}`);
  p.push(early.length ? `${early.length} ${early.length === 1 ? "is" : "are"} warming up early${names(early)}` : "none is warming up early");
  const both = trending.filter((t) => t.exitPressure.state === "ROLLING_OVER").length;
  const sub = [`Trending: ${trending.length}${trending.length && both ? `, ${both === trending.length ? "all" : both} also rolling over` : ""}`, `Fade-prone: ${fade.length} (buy dips, not breakouts)`, `${L.length} themes scored`].join(" · ");
  return { text: p.join(", "), sub };
}

function Members({ t, onSym }: { t: TTTheme; onSym: (s: string) => void }) {
  const M = t.members.slice(0, 12);
  return (
    <div className="rt-mem">
      <div className="rt-memh" title={t.exitWhy}>Exit style for {plainName(t.name)}: <b>{t.exitRule ?? t.exitWhy ?? "standard exit ladder"}</b>{t.exitPressure.labels.length ? ` · why: ${t.exitPressure.labels.join("; ")}` : ""}</div>
      {M.map((m) => {
        const ex = EXIT[m.exitMode ?? "NORMAL"] ?? EXIT.NORMAL!;
        return (
          <div key={m.sym} className="rt-m">
            <button type="button" className="cm-lk rt-sym" {...act(() => onSym(m.sym))} title={m.note ?? `${m.sym}: open the stock`}>{m.sym}</button>
            <span className="rt-role" title="Role inside the theme: leader = top 2 by strength and busy, challenger = rest of the stronger half, laggard = weaker half.">{m.role ? ROLE[m.role] ?? m.role.toLowerCase() : "–"}</span>
            <span className="rt-stage">{m.stage ? STAGE[m.stage] ?? m.stage.toLowerCase() : "–"}</span>
            <span className={"rt-exit rt-b " + ex.cls} title={`${ex.tip} ${m.exitWhy ?? ""}`}>{ex.glyph} {ex.word}</span>
            {m.laggardSpikeVeto && <span className="rt-veto" title="A laggard that jumped more than 1.5 daily ranges on a day the theme was up, with no news of its own: usually a liquidity trap, do not chase.">⚠ spike, no news</span>}
          </div>
        );
      })}
      {t.members.length > M.length && <div className="cm-more">+{t.members.length - M.length} more members in this theme</div>}
    </div>
  );
}

export function ThemeTells({ lens, radarSession, onSym }: { lens: string; radarSession?: string; onSym: (s: string) => void }) {
  const D = useThemeTells(); const [open, setOpen] = useState<string | null>(null); const [all, setAll] = useState(false); const [expanded, setExpanded] = useState(false);
  const useLens = lens === "super" ? "super" : "sub", note = lens === "sub" || lens === "super" ? null : "Theme tells are built for the Sub-industry and Theme lenses: showing Sub-industry.";
  const themes = useMemo(() => Object.entries(D?.themes ?? {}).filter(([, t]) => t.lens === useLens), [D, useLens]);
  const rows = useMemo(() => themes.map(([id, t]) => ({ id, t, b: badgesOf(t) })).filter((x) => x.b.some((k) => k !== "FADE")).sort((a, b) => Math.max(...b.b.map((k) => SCORE[k])) - Math.max(...a.b.map((k) => SCORE[k])) || b.t.exitPressure.on - a.t.exitPressure.on || b.t.n - a.t.n), [themes]);
  const shownRows = !expanded ? rows.slice(0, COLLAPSED) : all ? rows : rows.slice(0, FIRST);
  const lead = D ? leadSentence(themes.map(([, t]) => t)) : null;
  const behind = D && radarSession && D.session < radarSession;
  return (
    <section className="cm-card rt-card" aria-label="Theme tells">
      <div className="cm-h"><h2 className="rt-lead" title={`${D?.status ?? "Provisional."} Only the follow-through rate has evidence (being tested). Every badge is a watch signal, never a buy signal.`}>{lead ? lead.text : D === null ? "Theme tells are not built yet" : "Theme tells"}</h2></div>
      <div className="rt-sub">{lead ? lead.sub : D === null ? "Run web/tools/theme_tells.py." : "Loading…"}{D ? ` · built on ${dmon(D.session)} data${behind ? ` (the radar below is ${dmon(radarSession!)})` : ""}` : ""}{note ? ` · ${note}` : ""}</div>
      {D && (
        <>
          <div className="rt-legend" title="Four dots per theme, one for each exit sign. A big ink dot means that sign is on, a tiny dot means it is off.">
            <span className="rt-lg">exit signs:</span>{SIGNS.map(([k, w, tip]) => <span key={k} title={`${w}: ${tip}`}>{w}</span>)}
          </div>
          <div className="rt-rows">
            <div className="rt-row rt-head" aria-hidden="true"><span /><span /><span className="rt-hn"><i>1</i><i>2</i><i>3</i><i>4</i></span><span /></div>
            {shownRows.map(({ id, t, b }) => {
              const ep = t.exitPressure, vals = SIGNS.map(([k]) => (ep[k].on ? 1 : 0)), isOpen = open === id;
              return (
                <div key={id} className={"rt-wrap" + (isOpen ? " is-open" : "")}>
                  <div className="rt-row" aria-expanded={isOpen} {...act(() => setOpen(isOpen ? null : id))} title={`${plainName(t.name)}: ${ep.on} of ${ep.of} exit signs on${ep.labels.length ? ` (${ep.labels.join("; ")})` : ""}. Click to ${isOpen ? "close" : "see the stocks"}.`}>
                    <span className="rt-name"><i>{isOpen ? "▾" : "▸"}</i>{plainName(t.name)}<em>{t.n} stocks</em></span>
                    <span className="rt-badges">{b.map((k) => <span key={k} className={"rt-b " + BADGE[k].cls} title={BADGE[k].tip}>{BADGE[k].glyph} {BADGE[k].word}</span>)}</span>
                    <span className="rt-heat">
                      <F10DotHeat rows={[{ key: id, values: vals }]} colLabels={{}} rowH={24} colW={24} maxV={1} ring={false} rowLines={false}
                        title={(_r, j, v) => `${SIGNS[j]![1]}: ${v ? `on${ep[SIGNS[j]![0]].label ? " (" + ep[SIGNS[j]![0]].label + ")" : ""}` : "off"}`} />
                      <b>{ep.on}/{ep.of}</b>
                    </span>
                    <span className="rt-why">{ep.state === "ROLLING_OVER" ? "Take profits fast" : ep.state === "EASING" ? "Tighten stops" : t.tag === "TRENDING" ? "Let it run" : "Standard exits"}{ep.labels[0] ? `: ${themeLabelPlain(ep.labels[0])}` : ""}</span>
                  </div>
                  {isOpen && <Members t={t} onSym={onSym} />}
                </div>
              );
            })}
            {!rows.length && <div className="cm-empty">No theme carries a tell today.</div>}
          </div>
          {!expanded && rows.length > COLLAPSED && <button type="button" className="rt-more" onClick={() => setExpanded(true)}>Show all theme tells ({rows.length})</button>}
          {expanded && rows.length > FIRST && <button type="button" className="rt-more" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show ${rows.length - FIRST} more themes with a tell`}</button>}
          {expanded && <button type="button" className="rt-more" onClick={() => { setExpanded(false); setAll(false); }}>Collapse theme tells</button>}
        </>
      )}
    </section>
  );
}
