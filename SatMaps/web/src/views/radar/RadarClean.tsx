/* RADAR in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (no classic block in a new card).
   Same documents and the same functions as the classic face: RadarScreen computes the lens groups, the state sections, the top rows,
   the treemap groups, traded value and the stocks-up series once and hands them to both looks; theme_tells.json comes through the same
   hook and helpers as ThemeTells (useThemeTells, badgesOf, leadSentence, SCORE), the groups-moving-together picture through the same
   adapter as the constellation (useConstellation, groupFrames, memberFrame). Each card answers one question:
   1 which themes lead and which are catching up (rotation quadrant, themes not sectors), 2 which themes carry a tell (buying before
   price first, exit signs, stocks up each session), 3 which industry groups move together (one dot per member stock, any session),
   4 where the unusual money is in the chosen lens (by state, day by day, by money), 5 the chosen group up close. */
import { useEffect, useMemo, useState, type KeyboardEvent } from "react";
import { deviation, median } from "d3";
import { buildRibbon, MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { loadJson } from "@/lib/fileMeta";
import { formatMaturityWord } from "@/lib/finetune";
import { radarLensTip, radarStatusWord, rrgQuadrantWord, themeLabelPlain } from "@/lib/plain";
import { stateWord, STATE_ORDER, type Radar, type RGroup } from "@/lib/radar";
import { plainName } from "@/lib/stories";
import { up20OnDates, type Up20 } from "@/lib/up20";
import { CON_WIN, firstDotFrame, groupFrames, memberFrame, useConstellation, type CGroup, type Constellation, type MemberFrame } from "@/lib/conceptConstellation";
import { dlabel, fx, sgn } from "@/lib/conceptLayout";
import { Card, Seg, Tile } from "@/views/desk/DeskClean";
import { useWidth } from "@/views/command/commandFace";
import { squarify } from "../map/MapScreen";
import { BADGE, badgesOf, EXIT, FIRST, leadSentence, ROLE, SCORE, SIGNS, STAGE, useThemeTells, type BadgeKey, type TTTheme } from "./ThemeTells";
import { MoodStrip, PageHead } from "@/views/clean/MoodStrip";
import { Finding } from "@/views/clean/Finding";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "@/views/command/command-clean.css";
import "./radar-clean.css";
import { FreshGroupsCard, FreshLead } from "@/views/clean/FreshCards";
import { SecHead } from "@/views/clean/dates";
import { useFreshPick } from "@/lib/freshData";

type Lens = "sub" | "super" | "emergent" | "industry" | "micro" | "illiquid";
type TT = TTTheme & { rrg?: { quadrant?: string; heading?: number; x?: number; y?: number } | null };
type Hist = Record<string, { score: (number | null)[]; rank?: (number | null)[] }>;
const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dmon = (d: string) => `${Number(d.slice(8, 10))} ${MON[Number(d.slice(5, 7)) - 1]}`; /* same as the classic face */
const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;
/* the four corners, plain words; the corner word itself comes from the shared rrgQuadrantWord */
const QUADS = ["LEADING", "IMPROVING", "WEAKENING", "LAGGING"] as const;
type Quad = (typeof QUADS)[number];
const QUAD_GLOSS: Record<Quad, string> = { LEADING: "stronger than the market and still gaining", IMPROVING: "weaker than the market but catching up", WEAKENING: "stronger than the market but slowing", LAGGING: "weaker than the market and slowing" };
const QUAD_TONE: Record<Quad, string> = { LEADING: "is-lead", IMPROVING: "is-impr", WEAKENING: "is-weak", LAGGING: "is-lag" };
/* exit style words for each stock, from the classic tips (the classic stamps FAST / TIGHTEN / LET RUN / STANDARD) */
const exitWord = (k: string | null) => (EXIT[k ?? "NORMAL"] ?? EXIT.NORMAL!).tip.replace(/\.$/, "").replace(/^The standard/, "Standard");
const BADGE_TONE: Record<BadgeKey, string> = { ROLLING: "is-amber", TRENDING: "is-teal", SILENT: "is-ink", EARLY: "is-teal is-soft", FADE: "is-amber is-soft" };
const SIGN_PLAIN = ["rotation turning down", "fewer stocks above their 20-day average", "breakouts not holding", "leader slipping"];

export interface RadarCleanProps {
  R: Radar | null; lens: Lens; setLens: (l: Lens) => void; lenses: [Lens, string, string][];
  groups: RGroup[]; cur: RGroup | null; onSel: (id: string) => void; onSym: (s: string) => void;
  byState: Record<string, RGroup[]>; seisRows: RGroup[]; showSeis: boolean; tmGroups: RGroup[]; tradedBy: Map<string, number>; up20Map: Map<string, Up20>;
  eng: { eng: string | null; pill: string | null; clear: () => void };
}

/* clean face words: the shared label says "RRG weakening"; the face says "rotation weakening" (data-why and hovers keep the classic words) */
const onFace = (s: string) => s.replace(/\bRRG\b/g, "rotation");
export function RadarClean(p: RadarCleanProps) {
  const { R } = p;
  const D = useThemeTells();
  const { model, err } = useConstellation();
  const [docs, setDocs] = useState<{ ds: { state?: { router?: string; effective_state?: string; phase?: string }; tonight_mood?: { effective_mood?: string; mood?: string } } | null; cal: { tonight_session?: string; sessions?: Record<string, { mood?: string | null; router?: string | null; phase?: string | null }> } | null }>({ ds: null, cal: null });
  useEffect(() => { let live = true; void Promise.all([loadJson<typeof docs.ds>("decision_strip.json"), loadJson<typeof docs.cal>("mood_calendar.json")]).then(([ds, cal]) => { if (live) setDocs({ ds, cal }); }); return () => { live = false; }; }, []);
  const [openTheme, setOpenTheme] = useState<string | null>(null);
  const [togOpen, setTogOpen] = useState<string | null>(null);

  /* theme tells: the classic's own selection (lens sub or super), rows with a tell sorted by SCORE, lead sentence */
  const useLens = p.lens === "super" ? "super" : "sub", note = p.lens === "sub" || p.lens === "super" ? null : "Theme tells are built for the Sub-industry and Theme lenses: showing Sub-industry.";
  const themes = useMemo(() => Object.entries(D?.themes ?? {}).filter(([, t]) => t.lens === useLens) as [string, TT][], [D, useLens]);
  const tellRows = useMemo(() => themes.map(([id, t]) => ({ id, t, b: badgesOf(t) })).filter((x) => x.b.some((k) => k !== "FADE")).sort((a, b) => Math.max(...b.b.map((k) => SCORE[k])) - Math.max(...a.b.map((k) => SCORE[k])) || b.t.exitPressure.on - a.t.exitPressure.on || b.t.n - a.t.n), [themes]);
  const lead = D ? leadSentence(themes.map(([, t]) => t)) : null;
  const silent = themes.filter(([, t]) => t.silentSurge.flag).length, early = themes.filter(([, t]) => t.preRotation).length, rolling = themes.filter(([, t]) => t.exitPressure.state === "ROLLING_OVER").length;
  const qn: Record<Quad, number> = { LEADING: 0, IMPROVING: 0, WEAKENING: 0, LAGGING: 0 };
  for (const [, t] of themes) { const q = t.rrg?.quadrant as Quad | undefined; if (q && q in qn) qn[q] += 1; }
  const rotN = QUADS.reduce((a, q) => a + qn[q], 0);
  const themeUnit = useLens === "super" ? "themes" : "sub-industry themes";

  /* groups moving together: the constellation's frames and readout, same expressions */
  const T = model?.dates.length ?? 0, LAST = T - 1;
  const [frame, setFrame] = useState<number | null>(null);
  const cur = frame ?? LAST;
  const frames = useMemo(() => (model ? model.groups.map((g) => ({ g, ...groupFrames(g, T) })) : []), [model, T]);
  const readout = useMemo(() => {
    const rt = frames.filter((f) => (f.x[cur] ?? 0) > 0 && (f.y[cur] ?? 0) > 50);
    const ft = frames.filter((f) => (f.x[cur] ?? 0) < 0 && (f.y[cur] ?? 0) < 50);
    const best = [...rt].sort((a, b) => ((b.y[cur] ?? 50) - 50 + (b.x[cur] ?? 0)) - ((a.y[cur] ?? 50) - 50 + (a.x[cur] ?? 0)))[0];
    return { rt: rt.length, ft: ft.length, mix: frames.length - rt.length - ft.length, best };
  }, [frames, cur]);

  /* lens groups: the classic lifecycle and seismograph numbers */
  const up = (p.byState.EMERGING?.length ?? 0) + (p.byState.ACTIVE?.length ?? 0), down = p.byState.EXIT_WATCH?.length ?? 0;
  const lensWord = p.lenses.find(([k]) => k === p.lens)?.[1] ?? p.lens;

  /* header strip: the shared kit rule (today = the large-cap mood, as the classic strips draw it); today's small and mid-cap mood is named beside it */
  const { ds, cal } = docs;
  const router = ds?.state?.router ?? null, eff = ds?.state?.effective_state ?? null;
  const tonight = String(cal?.tonight_session ?? R?.meta.session ?? "");
  const effMood: Mood | null = eff ? MOOD_OF_STATE[eff] ?? null : null;
  const tm: Mood | null = (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null);
  const smallMood: Mood | null = (ds?.tonight_mood?.effective_mood as Mood | undefined) ?? effMood;
  const ribbon = useMemo(() => buildRibbon(cal?.sessions ?? {}, tonight, 120, { mood: tm, router, phase: ds?.state?.phase ?? null }), [cal, tonight, tm, router, ds]);

  const best = readout.best;
  const hero = [
    frames.length ? `${readout.rt} of ${frames.length} industry groups rose together over the last 5 sessions` : null,
    rotN ? `${qn.LEADING} ${themeUnit} lead the market and ${qn.IMPROVING} are catching up` : null,
    D ? (silent ? `${plural(silent, "theme is", "themes are")} being bought quietly` : "no theme shows quiet buying before its price moved") : null,
  ].filter(Boolean).join("; ");
  const openT = (id: string) => { setOpenTheme(id); };
  /* PAYLOAD_FRESHNESS_CLOUD (16 Nov 2026): when the clean look reads the fresh cloud copy of cluster_radar.json (lib/freshData), the lens
     switch, the lens groups (card 4) and the group up close (card 5) move into the "Latest prices" section with their own date.
     The rotation (theme_tells.json), the tells and the constellation (today_slice.json group lines) stay nightly. */
  const fr = useFreshPick("cluster_radar.json")?.src === "fresh";
  const ctrl = (
      <div className="rc-ctrl" data-el="RC-CTRL">
        <div className="dc-seg" role="group" aria-label="Lens" data-el="RC-LENS">
          {p.lenses.map(([k, l, tip]) => <button key={k} type="button" aria-pressed={k === p.lens} className={k === p.lens ? "is-on" : ""} data-lens={k} data-share="label" title={k === "sub" ? radarLensTip(R?.lenses.sub.groups.length) : tip} onClick={() => { p.setLens(k); setOpenTheme(null); }}>{l}</button>)}
        </div>
        <span className="rc-scope">{fr ? "The lens picks the groups in cards 4 and 5 here and in cards 1 and 2 below; card 3 always shows industries." : "The lens picks the groups in cards 1, 2, 4 and 5; card 3 always shows industries."}</span>
        {p.eng.eng && <span className="rc-pill" role="status" data-el="RC-ENG">Showing: {p.eng.pill ?? p.eng.eng}<button type="button" aria-label="Clear the setup filter" onClick={p.eng.clear}>clear</button></span>}
      </div>);

  return (
    <main className="dc rc" data-el="RC" data-screen="radar-clean">
      <header className="fz-top" data-el="RC-TOP"><h1>Groups on the move</h1><FreshLead kind="groups" el="RC-LEAD" level="theme" /></header>
<section className="fz-sec" data-el="RC-SEC-FRESH" data-radar={fr ? "fresh" : "nightly"}><SecHead kind="fresh" /><div className="dc-grid"><FreshGroupsCard el="RC-FRESH" level="theme" /></div>
  {fr && <>{ctrl}<div className="dc-grid"><Activity {...p} /><Detail cur={p.cur} R={R} onSym={p.onSym} n={p.groups.length} lens={lensWord} /></div></>}</section>
<section className="fz-sec" data-el="RC-SEC-NIGHTLY"><SecHead kind="nightly" />
<PageHead side={<MoodStrip el="RC-RIBBON" wrapEl="RC-MOODSTRIP" cells={ribbon} smallToday={smallMood} />}>
          <p className="cl-hero" data-el="RC-HERO">{hero ? `${cap1(hero)}.` : "Loading the groups."}</p>
          <p className="dc-meta" data-el="RC-META">{day(R?.meta.session)} close · themes built on {D ? dmon(D.session) : "–"} data · <span data-el="RC-STATUS" title={R ? `Source status: ${formatMaturityWord(R.meta.status).face}. ${radarStatusWord().hover}` : radarStatusWord().hover}>{radarStatusWord().body}</span></p>
      </PageHead>

      <div className="dc-tiles" data-el="RC-TILES">
        <Tile el="RC-T-LEAD" tone="teal" label="Themes leading the market" value={rotN ? <>{qn.LEADING}<small> of {rotN}</small></> : "–"} sub="stronger than the market and still gaining, latest session" />
        <Tile el="RC-T-IMPR" tone="teal" label="Themes catching up" value={rotN ? <>{qn.IMPROVING}<small> of {rotN}</small></> : "–"} sub="weaker than the market but gaining, latest session" />
        <Tile el="RC-T-TOGETHER" tone={readout.rt >= readout.ft ? "teal" : "amber"} label="Industry groups rising together" value={frames.length ? <>{readout.rt}<small> of {frames.length}</small></> : "–"} sub={best ? <>over the last 5 sessions; led by <button type="button" className="rc-tbtn" data-share="label" data-group-btn={best.g.name} onClick={() => { setTogOpen(best.g.name); document.querySelector("[data-el=RC-TOGC]")?.scrollIntoView?.({ behavior: "smooth", block: "start" }); }}>{best.g.name}</button></> : "over the last 5 sessions"} />
        <Tile el="RC-T-QUIET" tone={silent ? "teal" : "ink"} label="Bought quietly before the price moved" value={D ? <>{silent}<small> of {themes.length}</small></> : "–"} sub={`themes, as of the ${D ? dmon(D.session) : "latest"} session · ${early} warming up early`} />
        <Tile el="RC-T-ROLL" tone={rolling ? "amber" : "ink"} label="Themes rolling over" value={D ? <>{rolling}<small> of {themes.length}</small></> : "–"} sub={`exit signs piling up, ${D ? dmon(D.session) : "latest"} session: take profits fast`} />
        <Tile el="RC-T-MOVING" tone={up ? "teal" : "ink"} label="Groups moving together in this lens" value={up} sub={`${lensWord} lens, on unusual money, ${fr && R ? dmon(R.meta.session) : "today"} · ${down} losing steam`} />
      </div>

      {!fr && ctrl}

      <div className="dc-grid">
        <Card el="RC-ROTC" span="is-7" title={rotN ? `1 · ${qn.LEADING} ${themeUnit} lead the market and ${qn.IMPROVING} are catching up; ${qn.WEAKENING} are slowing and ${qn.LAGGING} lag` : "1 · Which themes lead the market?"}
          sub={<span data-el="RC-ROT-SUB">One dot per {useLens === "super" ? "theme" : "sub-industry theme"} (MAP draws sectors) · right = stronger than the market · up = gaining on the market · arrow = the way it is heading · dot size = stocks in it · latest session</span>}>
          <Rotation themes={themes} tells={new Set(tellRows.map((r) => r.id))} open={openTheme} onOpen={openT} />
          {openTheme && themes.find(([id]) => id === openTheme) && <div className="rc-tpanel" data-el="RC-TPANEL">
            <div className="rc-tpanel-h"><b>Inside {plainName(themes.find(([id]) => id === openTheme)![1].name)}</b><button type="button" className="dc-ghost" onClick={() => setOpenTheme(null)}>close</button></div>
            <Members t={themes.find(([id]) => id === openTheme)![1]} onSym={p.onSym} /></div>}
          <RrgNote R={R} />
        </Card>

        <Card el="RC-TELLC" span="is-5" title={`2 · ${lead ? cap1(lead.text) : D === null ? "Theme tells are not built yet" : "Theme tells"}`}
          sub={<span data-el="RC-TELL-SUB">{lead ? lead.sub : D === null ? "Run the theme tells builder." : "Loading…"}{D ? ` · built on ${dmon(D.session)} data${R?.meta.session && D.session < R.meta.session ? ` (the radar is ${dmon(R.meta.session)})` : ""}` : ""}{note ? ` · ${note}` : ""} · bought quietly first, then warming up, rolling over, trending</span>}>
          <Tells rows={tellRows} up20Map={p.up20Map} onSym={p.onSym} loaded={!!D} />
        </Card>

        <Card el="RC-TOGC" title={model && frames.length ? `3 · ${readout.rt} of ${frames.length} industry groups rose together over the 5 sessions to ${dlabel(model.dates[cur])}${best ? `; ${best.g.name} led (${sgn(best.x[cur])}%, ${fx(best.y[cur], 0)}% of its stocks up on an average day)` : "; no group rose together"}` : "3 · Which industry groups move together?"}
          sub={<span data-el="RC-TOG-SUB">One row per industry group · each dot is one of its stocks, placed by its move over 5 sessions · dark tick = the group's middle move · bar = share of its stocks up on an average day of the 5 · click a name for every stock</span>}>
          <Finding id="sign_group_sympathy" />
          {err ? <p className="dc-empty">Industry groups did not load ({err}).</p> : !model ? <p className="dc-empty">Loading groups.</p> : <Together model={model} frames={frames} cur={cur} setFrame={setFrame} readout={readout} onSym={p.onSym} open={togOpen} setOpen={setTogOpen} />}
        </Card>

        {!fr && <Activity {...p} />}
        {!fr && <Detail cur={p.cur} R={R} onSym={p.onSym} n={p.groups.length} lens={lensWord} />}

        <Card el="RC-MORE" title="Explain this screen" sub="What each word means">
          <Explain lenses={p.lenses} subCount={R?.lenses.sub.groups.length} />
        </Card>
      </div>
      <p className="dc-foot" title="Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels and percentages shown are computed observations from end-of-day public data, not recommendations.">Analytics, not advice</p>
    </section>
</main>
  );
}

/* ---------- classic RRG drawer message, carried as a footnote (group-level rotation from the cluster radar) ---------- */
function RrgNote({ R }: { R: Radar | null }) {
  const rrg = (R?.rrg ?? R?.meta?.rrg ?? []) as { id: string; name: string; ratio: number; momentum: number }[];
  const sessions = R?.history?.dates?.length ?? null;
  return (
    <p className="rc-foot" data-el="RC-RRG" data-sessions={sessions ?? ""} data-n={rrg.length}>
      {rrg.length ? <>Group rotation from the cluster radar: {rrg.map((x) => `${x.name} ${x.ratio.toFixed(1)} / ${x.momentum.toFixed(1)}`).join(" · ")}</>
        : sessions != null && sessions >= 30 ? `Group-level rotation: ${sessions} sessions of group history are kept; the builder for it is not built yet, so this card shows themes.` : `Group-level rotation needs 30 sessions of group strength; it has ${sessions ?? "no count"}.`}
    </p>
  );
}

/* ---------- 1 · theme rotation: x = strength against the market, y = gaining or slowing, 100 = level with it ---------- */
type Box = { x: number; y: number; w: number; h: number };
const overlap = (a: Box, b: Box) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
function Rotation({ themes, tells, open, onOpen }: { themes: [string, TT][]; tells: Set<string>; open: string | null; onOpen: (id: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(700);
  const small = W < 560, H = small ? 330 : 400, LCH = 7, LH = 15;
  const pts = useMemo(() => themes.filter(([, t]) => t.rrg && typeof t.rrg.x === "number" && typeof t.rrg.y === "number").map(([id, t]) => ({ id, t, x: t.rrg!.x!, y: t.rrg!.y!, q: (t.rrg!.quadrant ?? "") as Quad, h: t.rrg!.heading ?? null })), [themes]);
  const geo = useMemo(() => {
    if (!W || !pts.length) return null;
    const P = { l: 12, r: 12, t: 26, b: 26 };
    const dx = Math.max(0.5, ...pts.map((d) => Math.abs(d.x - 100))) * 1.12, dy = Math.max(0.5, ...pts.map((d) => Math.abs(d.y - 100))) * 1.12;
    const X = (v: number) => P.l + ((v - (100 - dx)) / (2 * dx)) * (W - P.l - P.r), Y = (v: number) => P.t + (((100 + dy) - v) / (2 * dy)) * (H - P.t - P.b);
    const R = (n: number) => Math.min(11, 3 + Math.sqrt(n) * 0.9);
    const dots = pts.map((d) => ({ ...d, cx: X(d.x), cy: Y(d.y), rad: R(d.t.n) }));
    /* labels: every theme with a tell, every theme catching up, then the furthest from the middle, until no free place is left */
    const far = [...dots].sort((a, b) => Math.hypot(b.cx - X(100), b.cy - Y(100)) - Math.hypot(a.cx - X(100), a.cy - Y(100)));
    const want = [...dots.filter((d) => tells.has(d.id)), ...dots.filter((d) => d.q === "IMPROVING" && !tells.has(d.id)), ...far.filter((d) => !tells.has(d.id) && d.q !== "IMPROVING")].slice(0, small ? 9 : 18);
    const obst: Box[] = dots.map((d) => ({ x: d.cx - d.rad, y: d.cy - d.rad, w: d.rad * 2, h: d.rad * 2 }));
    const placed: Box[] = []; const labels = new Map<string, { x: number; y: number; anchor: "start" | "end" | "middle"; text: string }>();
    for (const d of want) {
      const full = plainName(d.t.name), t = full.length > 22 ? `${full.slice(0, 21)}…` : full, w = t.length * LCH + 2, g = d.rad + 3;
      const cand: { x: number; y: number; anchor: "start" | "end" | "middle"; bx: number }[] = [
        { x: d.cx + g, y: d.cy + 4, anchor: "start", bx: d.cx + g }, { x: d.cx - g, y: d.cy + 4, anchor: "end", bx: d.cx - g - w },
        { x: d.cx, y: d.cy - g - 2, anchor: "middle", bx: d.cx - w / 2 }, { x: d.cx, y: d.cy + g + 11, anchor: "middle", bx: d.cx - w / 2 },
        { x: d.cx + g - 2, y: d.cy - g + 1, anchor: "start", bx: d.cx + g - 2 }, { x: d.cx - g + 2, y: d.cy + g + 9, anchor: "end", bx: d.cx - g + 2 - w },
      ];
      let pick: (typeof cand)[number] | null = null;
      for (const c of cand) {
        const b: Box = { x: c.bx, y: c.y - 11, w, h: LH };
        if (b.x < 0 || b.x + b.w > W || b.y < 0 || b.y + b.h > H) continue;
        if ([...placed, ...obst].some((o) => !(o.x === d.cx - d.rad && o.y === d.cy - d.rad) && overlap(b, o) > 1)) continue;
        pick = c; break;
      }
      if (!pick) continue;
      placed.push({ x: pick.bx, y: pick.y - 11, w, h: LH }); labels.set(d.id, { x: pick.x, y: pick.y, anchor: pick.anchor, text: t });
    }
    return { X, Y, P, dots, labels };
  }, [W, H, pts, tells, small]);
  if (!pts.length) return <p className="dc-empty" data-el="RC-ROT">No theme has a rotation reading in the file yet.</p>;
  const key = (e: KeyboardEvent, id: string) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(id); } };
  return (
    <div className="rc-rot" data-el="RC-ROT" data-n={pts.length}>
      <div ref={ref} className="rc-rplot" style={{ height: H }}>
        {geo && (() => { const zx = geo.X(100), zy = geo.Y(100), L = geo.P.l, T = geo.P.t, Rr = W - geo.P.r, B = H - geo.P.b; return (
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Theme rotation: ${pts.length} themes`}>
            <rect className="rc-q is-impr" x={L} y={T} width={Math.max(0, zx - L)} height={Math.max(0, zy - T)} rx={6} /><rect className="rc-q is-lead" x={zx} y={T} width={Math.max(0, Rr - zx)} height={Math.max(0, zy - T)} rx={6} />
            <rect className="rc-q is-lag" x={L} y={zy} width={Math.max(0, zx - L)} height={Math.max(0, B - zy)} rx={6} /><rect className="rc-q is-weak" x={zx} y={zy} width={Math.max(0, Rr - zx)} height={Math.max(0, B - zy)} rx={6} />
            <line className="rc-axis" x1={L} x2={Rr} y1={zy} y2={zy} /><line className="rc-axis" x1={zx} x2={zx} y1={T} y2={B} />
            {([["IMPROVING", L, T - 8, "start"], ["LEADING", Rr, T - 8, "end"], ["LAGGING", L, H - 8, "start"], ["WEAKENING", Rr, H - 8, "end"]] as const).map(([q, x, y, a]) => <text key={q} className={`rc-qn ${QUAD_TONE[q]}`} x={x} y={y} textAnchor={a} data-quad-name={q}><title>{QUAD_GLOSS[q]}</title>{cap1(rrgQuadrantWord(q))}{!small ? `: ${q === "LEADING" ? "ahead, gaining" : q === "IMPROVING" ? "behind, catching up" : q === "WEAKENING" ? "ahead, slowing" : "behind, slowing"}` : ""}</text>)}
            {geo.dots.map((d) => d.h == null ? null : <line key={"h" + d.id} className={`rc-head ${QUAD_TONE[d.q] ?? ""}`} x1={d.cx} y1={d.cy} x2={d.cx + Math.cos((d.h * Math.PI) / 180) * (d.rad + 9)} y2={d.cy - Math.sin((d.h * Math.PI) / 180) * (d.rad + 9)} aria-hidden="true" />)}
            {geo.dots.map((d) => (
              <g key={d.id} className={`rc-rdot ${QUAD_TONE[d.q] ?? ""}${tells.has(d.id) ? " is-tell" : ""}${open === d.id ? " is-sel" : ""}`} data-theme={d.id} data-x={d.x} data-y={d.y} data-quad={d.q} data-heading={d.h ?? ""} data-n={d.t.n}
                role="button" tabIndex={0} onClick={() => onOpen(d.id)} onKeyDown={(e) => key(e, d.id)}>
                <title>{`${plainName(d.t.name)} (${d.t.n} stocks): ${rrgQuadrantWord(d.q)}, ${QUAD_GLOSS[d.q] ?? ""}. Strength against the market ${d.x.toFixed(2)}, gaining or slowing ${d.y.toFixed(2)} (100 = level with the market)${d.h != null ? `; heading ${Math.round(d.h)}°` : ""}. Click for its stocks.`}</title>
                <circle cx={d.cx} cy={d.cy} r={d.rad} />
              </g>))}
            {geo.dots.map((d) => { const lb = geo.labels.get(d.id); return lb ? <text key={"l" + d.id} x={lb.x} y={lb.y} textAnchor={lb.anchor} className={`rc-rlab${tells.has(d.id) ? " is-tell" : ""}`} data-share="label" role="button" tabIndex={0} data-label-for={d.id} data-theme-btn={d.t.name} onClick={() => onOpen(d.id)} onKeyDown={(e) => key(e, d.id)}>{lb.text}</text> : null; })}
          </svg>); })()}
      </div>
      <p className="dc-legend rc-key"><span><i className="is-teal" />ahead of the market</span><span><i className="rc-k-soft" />behind but catching up</span><span><i className="is-amber" />behind and slowing</span><span><i className="rc-k-ring" />has a tell (card 2)</span><span>click a dot or name for its stocks</span></p>
    </div>
  );
}

/* ---------- 2 · theme tells: badges, the four exit signs, why, and the share of stocks up each session ---------- */
function Tells({ rows, up20Map, onSym, loaded }: { rows: { id: string; t: TT; b: BadgeKey[] }[]; up20Map: Map<string, Up20>; onSym: (s: string) => void; loaded: boolean }) {
  const [open, setOpen] = useState<string | null>(null); const [all, setAll] = useState(false);
  if (!loaded) return <p className="dc-empty">Theme tells loading.</p>;
  if (!rows.length) return <p className="dc-empty" data-el="RC-TELLS">No theme carries a tell today.</p>;
  const shown = all ? rows : rows.slice(0, FIRST);
  return (
    <div className="rc-tells" data-el="RC-TELLS" data-n={rows.length}>
      {shown.map(({ id, t, b }) => {
        const ep = t.exitPressure, isOpen = open === id, up = up20Map.get(t.name) ?? null, cells = (up ?? []).slice(-20);
        const why = `${ep.state === "ROLLING_OVER" ? "Take profits fast" : ep.state === "EASING" ? "Tighten stops" : t.tag === "TRENDING" ? "Let it run" : "Standard exits"}${ep.labels[0] ? `: ${themeLabelPlain(ep.labels[0])}` : ""}`;
        return (
          <div key={id} className={`rc-tell${isOpen ? " is-open" : ""}`} data-theme={id} data-name={t.name} data-n={t.n} data-badges={b.join(" ")} data-on={ep.on} data-of={ep.of} data-signs={SIGNS.map(([k]) => (ep[k].on ? 1 : 0)).join("")} data-why={why}
            title={`${plainName(t.name)}: ${ep.on} of ${ep.of} exit signs on${ep.labels.length ? ` (${ep.labels.map(themeLabelPlain).join("; ")})` : ""}.`}>
            <div className="rc-tell-h">
              <button type="button" className="rc-name" data-share="label" aria-expanded={isOpen} data-theme-btn={t.name} onClick={() => setOpen(isOpen ? null : id)}>{plainName(t.name)}</button><em>{t.n} stocks</em>
              <span className="rc-chips">{b.map((k) => <span key={k} className={`rc-chip ${BADGE_TONE[k]}`} data-badge={k} data-share="label" title={BADGE[k].tip.replace(/\s*\(Tag [A-Z_]+\)/, "")}>{BADGE[k].glyph && BADGE[k].glyph !== "◉" ? `${BADGE[k].glyph} ` : ""}{BADGE[k].word}</span>)}</span>
            </div>
            <div className="rc-tell-b">
              <span className="rc-signs" role="img" aria-label={`${ep.on} of ${ep.of} exit signs on`}>{SIGNS.map(([k], j) => <i key={k} className={ep[k].on ? "is-on" : ""} data-sign={k} title={`${SIGN_PLAIN[j]}: ${ep[k].on ? `on${ep[k].label ? ` (${themeLabelPlain(ep[k].label!)})` : ""}` : "off"}`} />)}</span>
              <b className={ep.on >= 3 ? "is-dn" : ""}>{ep.on} of {ep.of}</b>
              <span className="rc-why">{onFace(why)}</span>
            </div>
            <div className="rc-tell-s" data-el="RC-TELL-STRIP" data-cells={cells.map((c) => c[1] ?? "").join(",")}>
              <span className="rc-cells" role="img" aria-label={`${plainName(t.name)}: share of its stocks up each session, last ${cells.length}`}>
                {cells.length ? cells.map((c) => { const v = c[1]; const k = v == null ? "is-na" : v >= 60 ? "is-up" : v <= 40 ? "is-dn" : "is-mid"; return <i key={c[0]} className={k} style={v == null || k === "is-mid" ? undefined : { opacity: 0.35 + 0.65 * Math.min(1, Math.abs(v - 50) / 50) }} title={`${dmon(c[0])}: ${v == null ? "no breadth recorded" : `${v}% of ${c[2] ?? "its"} stocks up`}`} />; }) : <em>no daily breadth for this theme</em>}
              </span>
              <span className="rc-cap" data-share="label">stocks up each session, last 20</span>
            </div>
            {isOpen && <Members t={t} onSym={onSym} />}
          </div>);
      })}
      {rows.length > FIRST && <button type="button" className="dc-ghost" onClick={() => setAll(!all)}>{all ? "show fewer" : `show ${rows.length - FIRST} more themes with a tell`}</button>}
      <p className="dc-legend rc-key"><span><i className="rc-k-sign" />exit sign on, of four: {SIGN_PLAIN.join(", ")}</span><span><i className="is-teal" />most stocks up that session</span><span><i className="is-amber" />most down</span><span>click a name for its stocks</span></p>
    </div>
  );
}

function Members({ t, onSym }: { t: TT; onSym: (s: string) => void }) {
  const [all, setAll] = useState(false);
  const M = all ? t.members : t.members.slice(0, 12);
  return (
    <div className="rc-mem" data-el="RC-MEM" data-theme={t.name}>
      <p className="rc-memh" title={t.exitWhy}>Exit style for {plainName(t.name)}: <b>{t.exitRule ?? t.exitWhy ?? "standard exit ladder"}</b>{t.exitPressure.labels.length ? ` · why: ${onFace(t.exitPressure.labels.map(themeLabelPlain).join("; "))}` : ""}</p>
      <div className="rc-mrows">
        {M.map((m) => (
          <div key={m.sym} className="rc-m" data-sym={m.sym} data-role={m.role ?? ""} data-stage={m.stage ?? ""} data-exit={m.exitMode ?? "NORMAL"} data-veto={m.laggardSpikeVeto ? "1" : ""}>
            <button type="button" className="tn-sym rc-sym" data-sym-btn={m.sym} onClick={() => onSym(m.sym)} title={m.note ?? `${m.sym}: open the stock`}>{m.sym}</button>
            <span title="Role inside the theme: leader = top 2 by strength and busy, challenger = rest of the stronger half, laggard = weaker half.">{m.role ? ROLE[m.role] ?? m.role.toLowerCase() : "–"}</span>
            <span>{m.stage ? STAGE[m.stage] ?? m.stage.toLowerCase() : "–"}</span>
            <span className={`rc-exit is-${(m.exitMode ?? "NORMAL").toLowerCase()}`} data-share="label" title={`${(EXIT[m.exitMode ?? "NORMAL"] ?? EXIT.NORMAL!).tip} ${m.exitWhy ?? ""}`}>{exitWord(m.exitMode)}</span>
            {m.laggardSpikeVeto && <span className="rc-veto" title="A laggard that jumped more than 1.5 daily ranges on a day the theme was up, with no news of its own: usually a liquidity trap, do not chase.">spike, no news</span>}
          </div>))}
      </div>
      {t.members.length > 12 && <button type="button" className="dc-ghost" onClick={() => setAll(!all)}>{all ? "show fewer" : `show all ${t.members.length} stocks (+${t.members.length - 12} more members in this theme)`}</button>}
    </div>
  );
}

/* ---------- 3 · industry groups moving together: one row per group, one dot per member stock, any of the sessions ---------- */
type Frame = { g: CGroup; x: (number | null)[]; y: (number | null)[] };
const toneOf = (r: number) => (r > 0.25 ? "is-up" : r < -0.25 ? "is-dn" : "is-flat");
function Together({ model, frames, cur, setFrame, readout, onSym, open, setOpen }: { model: Constellation; frames: Frame[]; cur: number; setFrame: (e: number | null) => void; readout: { rt: number; ft: number; mix: number; best?: Frame }; onSym: (s: string) => void; open: string | null; setOpen: (g: string | null) => void }) {
  const [ref, W0] = useWidth<HTMLDivElement>(1200);
  const [all, setAll] = useState(false); const [playing, setPlaying] = useState(false);
  const T = model.dates.length, LAST = T - 1, F0 = CON_WIN - 1, FM = firstDotFrame(model);
  const reduced = typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  useEffect(() => {
    if (!playing) return undefined;
    if (cur >= LAST) { setPlaying(false); return undefined; }
    const t = setTimeout(() => setFrame(Math.min(LAST, cur + 1)), reduced ? 60 : 620);
    return () => clearTimeout(t);
  }, [playing, cur, LAST, reduced, setFrame]);
  const score = (f: Frame) => (f.x[cur] == null || f.y[cur] == null ? -Infinity : (f.y[cur]! - 50) + f.x[cur]!);
  const ordered = useMemo(() => [...frames].sort((a, b) => score(b) - score(a)), [frames, cur]); // eslint-disable-line react-hooks/exhaustive-deps
  const shown = all ? ordered : ordered.slice(0, 10);
  const mfOf = useMemo(() => new Map(frames.map((f) => [f.g.name, cur >= FM ? memberFrame(model, f.g, cur) : []])), [frames, cur, FM, model]);
  const span = Math.min(15, Math.max(3, ...shown.flatMap((f) => [...(mfOf.get(f.g.name) ?? []).map((d) => Math.abs(d.ret)), Math.abs(f.x[cur] ?? 0)])));
  const narrow = W0 < 640, stripW = Math.max(160, narrow ? W0 - 8 : W0 - 230 - 250 - 40), SH = 26;
  const X = (v: number) => 6 + ((Math.max(-span, Math.min(span, v)) + span) / (2 * span)) * (stripW - 12);
  const date = model.dates[cur] ?? "";
  const vsMissing = frames.filter((f) => f.g.vsMkt1M == null).length;
  return (
    <div className="rc-tog" data-el="RC-TOG" ref={ref} data-frame={cur} data-date={date}>
      <div className="rc-play" data-el="RC-PLAY">
        <button type="button" className="rc-btn" onClick={() => { if (cur >= LAST) setFrame(F0); setPlaying((x) => !x); }} aria-label={playing ? "Pause" : "Play"}>{playing ? "Pause" : `▶ Play ${T} sessions`}</button>
        <input type="range" min={0} max={Math.max(0, LAST - F0)} value={cur - F0} aria-label="Session" onChange={(e) => { setPlaying(false); setFrame(+e.target.value + F0 === LAST ? null : +e.target.value + F0); }} />
        <span className="rc-pdate"><b>{dlabel(date)}</b> (session {cur - F0 + 1} of {T - F0})</span>
        <span className="rc-read" data-el="RC-READOUT" data-rt={readout.rt} data-ft={readout.ft} data-mix={readout.mix} data-best={readout.best?.g.name ?? ""} data-bx={readout.best ? sgn(readout.best.x[cur]) : ""} data-by={readout.best ? fx(readout.best.y[cur], 0) : ""}>
          <b className="is-up">{readout.rt} rising together</b> · <b className="is-dn">{readout.ft} falling together</b> · {readout.mix} mixed
        </span>
      </div>
      {cur < FM && <p className="rc-foot">Stock dots exist for the last {T - FM} sessions only; earlier sessions show the group's middle move.</p>}
      <div className="rc-trow rc-trow-h" aria-hidden="true"><span>group, stocks</span><svg className="rc-ax" width={stripW} height={14}><text x={X(-span)} y={11}>{`−${span.toFixed(0)}%`}</text><text x={X(0)} y={11} textAnchor="middle">0 · move over 5 sessions</text><text x={X(span)} y={11} textAnchor="end">{`+${span.toFixed(0)}%`}</text></svg><span>middle move · stocks up a day</span></div>
      {shown.map((f) => {
        const mf = mfOf.get(f.g.name) ?? [], x = f.x[cur], y = f.y[cur], isOpen = open === f.g.name;
        return (
          <div key={f.g.name} className={`rc-trow${isOpen ? " is-open" : ""}`} data-group={f.g.name} data-x={x == null ? "" : x.toFixed(4)} data-y={y == null ? "" : y.toFixed(4)} data-n={f.g.n} data-dots={mf.length} data-state={f.g.state ?? ""}>
            <span className="rc-tn"><button type="button" className="rc-gname" data-share="label" data-group-btn={f.g.name} aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : f.g.name)}>{f.g.name}</button><em data-share="label">{f.g.n} stocks{f.g.state ? ` · ${stateWord(f.g.state).word.toLowerCase()}` : ""}</em></span>
            <svg className="rc-strip" width={stripW} height={SH} viewBox={`0 0 ${stripW} ${SH}`} role="img" aria-label={`${f.g.name}: ${mf.length} stocks by their 5-session move`}>
              <line x1={X(0)} x2={X(0)} y1={1} y2={SH - 1} className="rc-zero" />
              {mf.map((d, i) => <circle key={d.s} cx={X(d.ret)} cy={SH / 2 + ((i % 3) - 1) * 6} r={3} className={`rc-mdot ${toneOf(d.ret)}`} data-s={d.s} onClick={() => onSym(d.s)}><title>{`${d.s}: ${sgn(d.ret)}% over the 5 sessions to ${dlabel(date)}`}</title></circle>)}
              {x != null && <line x1={X(x)} x2={X(x)} y1={2} y2={SH - 2} className={`rc-gtick ${x >= 0 ? "is-up" : "is-dn"}`}><title>{`${f.g.name}: middle move ${sgn(x)}% over 5 sessions`}</title></line>}
            </svg>
            <span className="rc-tv" data-share="label"><b className={(x ?? 0) >= 0 ? "is-up" : "is-dn"}>{x == null ? "–" : `${sgn(x)}% in 5 days`}</b><span className="rc-ubar"><i style={{ width: `${Math.max(0, Math.min(100, y ?? 0))}%` }} className={(y ?? 0) > 50 ? "is-up" : "is-dn"} /></span><em>{y == null ? "–" : `${fx(y, 0)}% up a day`}</em></span>
            {isOpen && <GroupOpen model={model} f={f} cur={cur} mf={mf} onSym={onSym} />}
          </div>);
      })}
      {frames.length > 10 && <button type="button" className="dc-ghost" onClick={() => setAll(!all)}>{all ? "show the top 10" : `show all ${frames.length} groups`}</button>}
      <p className="dc-legend rc-key"><span><i className="is-teal" />stock up over the 5 sessions</span><span><i className="is-amber" />down</span><span><i className="is-grey" />about flat</span><span>tight bunch of dots = the group moves as one · rows ranked by how strongly the group rose together</span></p>
      {(model.memberSessions < T || vsMissing > 0) && <p className="rc-foot" data-el="RC-TOG-MISSING" data-member-sessions={model.memberSessions} data-vs-missing={vsMissing}>
        {model.memberSessions < T ? `Daily stock history covers ${model.memberSessions} of ${T} sessions, so stock dots start ${dlabel(model.dates[FM])}. ` : ""}{vsMissing ? `${plural(vsMissing, "group has", "groups have")} no 1-month figure against the market.` : ""}</p>}
    </div>
  );
}

/* the classic hover card and zoom list of one group, at the chosen session */
function GroupOpen({ model, f, cur, mf, onSym }: { model: Constellation; f: Frame; cur: number; mf: MemberFrame[]; onSym: (s: string) => void }) {
  const g = f.g, mm = median(mf, (d) => d.ret) ?? 0;
  const same = mf.length ? (100 * mf.filter((d) => Math.sign(d.ret) === Math.sign(mm) || (Math.abs(d.ret) < 0.25 && Math.abs(mm) < 0.25)).length) / mf.length : null;
  const sd = mf.length >= 2 ? deviation(mf, (d) => d.ret) ?? null : null;
  const sorted = [...mf].sort((a, b) => b.ret - a.ret);
  const spark = g.up.map((u) => u[1]), sw = 220, sh = 34;
  const sx = (i: number) => 2 + (i * (sw - 4)) / Math.max(1, spark.length - 1), sy = (v: number) => sh - 2 - (v / 100) * (sh - 4);
  const pts = spark.map((v, i) => (v == null ? null : `${sx(i).toFixed(1)},${sy(v).toFixed(1)}`)).filter(Boolean).join(" ");
  const date = model.dates[cur] ?? "";
  return (
    <div className="rc-gopen" data-el="RC-GOPEN" data-group={g.name}>
      <dl className="rc-dl">
        <div><dt>Middle move, 5 sessions</dt><dd className={(f.x[cur] ?? 0) >= 0 ? "is-up" : "is-dn"} data-k="mom">{sgn(f.x[cur])}%</dd></div>
        <div><dt>Stocks up, average day of 5</dt><dd data-k="up">{fx(f.y[cur], 0)}%</dd></div>
        <div><dt>Stocks moving with the group, 5 sessions</dt><dd data-k="agree">{same == null ? "missing" : `${fx(same, 0)}%`}</dd></div>
        <div><dt>Spread between its stocks, 5 sessions</dt><dd data-k="sd">{sd == null ? "missing" : `${fx(sd)} pts`}</dd></div>
        <div><dt>Against the market, 1 month</dt><dd data-k="vs">{sgn(g.vsMkt1M)}%</dd></div>
        {([["1D", "1 day", g.w1D], ["5D", "5 days", g.w5D], ["1M", "1 month", g.w1M]] as const).map(([k, l, w]) => <div key={k}><dt>Middle stock, {l}</dt><dd data-k={k}>{sgn(w.median)}% · {fx(w.upPct, 0)}% up</dd></div>)}
      </dl>
      <div className="rc-gspark"><span className="rc-cap">Share of its stocks up, last {spark.length} sessions{g.sector ? ` · sector ${g.sector}` : ""}</span>
        <svg width={sw} height={sh} role="img" aria-label="Share of its stocks up, last sessions"><line x1={2} x2={sw - 2} y1={sy(50)} y2={sy(50)} className="rc-zero" /><polyline points={pts} className="rc-spk" />{spark[cur] != null && <circle cx={sx(cur)} cy={sy(spark[cur]!)} r={3} className="rc-spk-now" />}</svg></div>
      {sorted.length ? <div className="rc-glist" data-el="RC-GLIST">
        <span className="rc-cap">Every stock, 5 sessions to {dlabel(date)}, strongest first</span>
        <div className="rc-gl">{sorted.map((d) => <button key={d.s} type="button" className={`rc-gs ${toneOf(d.ret)}`} data-sym-btn={d.s} data-ret={d.ret.toFixed(4)} onClick={() => onSym(d.s)}
          title={`${d.s}: ${sgn(d.ret)}% over 5 sessions · 1 day ${sgn(d.m.r1)}% · 1 month ${sgn(d.m.r1m)}% · strength rank over 63 days ${fx(d.m.rs, 0)} of 100 · ${d.m.adtv == null ? "turnover missing" : `₹${fx(d.m.adtv)} Cr a day`} · up ${fx(d.up / 20, 0)} of 5 days`}>{d.s}<i>{sgn(d.ret)}%</i></button>)}</div>
      </div> : <p className="rc-foot">Stock history is missing for {dlabel(date)} (it covers {model.memberSessions} sessions).</p>}
    </div>
  );
}

/* ---------- 4 · the lens groups: by state now, day by day, by money today, or the micro / illiquid list ---------- */
type Tab = "state" | "days" | "money" | "list";
function Activity(p: RadarCleanProps) {
  const listLens = p.lens === "micro" || p.lens === "illiquid";
  const [tab, setTab] = useState<Tab>(listLens ? "list" : "state");
  useEffect(() => { setTab(listLens ? "list" : "state"); }, [listLens]);
  const hist = (p.R?.history.groups ?? {}) as Hist, dates = p.R?.history.dates ?? [];
  const opts: [Tab, string][] = [...(listLens ? [["list", p.lens === "micro" ? "Small groups" : "Not scored"] as [Tab, string]] : []), ["state", "By state now"], ...(p.showSeis ? [["days", "Day by day"] as [Tab, string]] : []), ["money", "By money today"]];
  const up = (p.byState.EMERGING?.length ?? 0) + (p.byState.ACTIVE?.length ?? 0), down = p.byState.EXIT_WATCH?.length ?? 0;
  /* the seismograph heat strip's title and the treemap's title, same expressions as the classic drawers */
  const N = 20, d0 = Math.max(0, dates.length - N), D = dates.slice(d0);
  let pk: { id: string; j: number; v: number } | null = null;
  p.seisRows.forEach((g) => (hist[g.id]?.score ?? []).slice(d0).forEach((v, j) => { if (v != null && (!pk || v > pk.v)) pk = { id: g.id, j, v }; }));
  const peak = pk as { id: string; j: number; v: number } | null;
  const movingTop = p.seisRows.filter((g) => g.state === "ACTIVE" || g.state === "EMERGING").length;
  const items = p.tmGroups.map((g) => ({ g, v: Math.max(0.5, g.members.reduce((a, s) => a + (p.tradedBy.get(s) ?? 0), 0) || g.n) })).filter((x) => x.v > 0);
  const hot = [...items].sort((a, b) => b.g.score - a.g.score)[0], big = [...items].sort((a, b) => b.v - a.v)[0];
  const title = tab === "days" ? (peak ? `4 · ${movingTop} of the top ${p.seisRows.length} groups are moving together; the biggest spike was ${plainName(p.seisRows.find((g) => g.id === peak.id)?.name ?? "")} on ${dmon(D[peak.j]!)}` : "4 · No unusual activity in the top groups")
    : tab === "money" ? (hot ? `4 · Most unusual today: ${plainName(hot.g.name)} (${hot.g.score.toFixed(1)}); biggest by money: ${big ? plainName(big.g.name) : "–"}` : "4 · No groups to show by money today")
    : tab === "list" ? (p.lens === "micro" ? `4 · ${p.groups.length} small groups (under 5 stocks): shown, never ranked` : `4 · ${p.groups.length} groups have big movers too thin to trade`)
    : `4 · ${up} ${up === 1 ? "group is" : "groups are"} starting to move or moving together, ${down} ${down === 1 ? "is" : "are"} losing steam`;
  const sub = tab === "days" ? "Top groups of the lens · cell = share of its stocks up that session, last 20 sessions · dot = unusual group activity (2 or more) · ring = the biggest spike"
    : tab === "money" ? "Box size = money traded a day (20-day average) · darker = more unusual today against the group's own normal · 40 biggest ranked sub-industries"
    : tab === "list" ? (p.lens === "micro" ? "Groups under 5 stocks · bar = group activity today, one step = 0.25 · a group this small is not a trend" : "Groups whose big movers trade under ₹1 Cr a day (20-day middle), so a big % move may not be tradable · not scored")
    : "Rank by unusual activity, 1 = most unusual that day, last 20 sessions · rows grouped by where the group is in its move now · up to 4 per state";
  return (
    <Card el="RC-ACTC" span="is-7" title={title} sub={<span data-el="RC-ACT-SUB">{sub} · lens: <span data-share="label">{p.lenses.find(([k]) => k === p.lens)?.[1]}</span></span>}
      side={<Seg label="Group view" value={tab} set={setTab} options={opts} />}>
      <div data-el="RC-ACT" data-tab={tab}>
        {tab === "state" && <ByState byState={p.byState} hist={hist} dates={dates} sel={p.cur?.id ?? null} onSel={p.onSel} />}
        {tab === "days" && <Days rows={p.seisRows} dates={dates} hist={hist} up20={p.up20Map} sel={p.cur?.id ?? null} onSel={p.onSel} peak={peak} />}
        {tab === "money" && <Money items={items} sel={p.cur?.id ?? null} onSel={p.onSel} />}
        {tab === "list" && <ListLens lens={p.lens} groups={p.groups} sel={p.cur?.id ?? null} onSel={p.onSel} onSym={p.onSym} />}
      </div>
    </Card>
  );
}

function RankLine({ cells, rankN }: { cells: (number | null)[]; rankN: number }) {
  const w = 160, h = 26, n = cells.length, M = Math.max(rankN, ...cells.map((c) => c ?? 0), 2);
  const x = (i: number) => 3 + (i * (w - 6)) / Math.max(1, n - 1), y = (r: number) => 3 + ((r - 1) / (M - 1)) * (h - 6);
  const pts = cells.map((c, i) => (c == null ? null : `${x(i).toFixed(1)},${y(c).toFixed(1)}`)).filter(Boolean).join(" ");
  const lastI = cells.length - 1 - [...cells].reverse().findIndex((c) => c != null);
  return <svg className="rc-rank" width={w} height={h} viewBox={`0 0 ${w} ${h}`} aria-hidden="true"><line x1={3} x2={w - 3} y1={3} y2={3} className="rc-zero" /><polyline points={pts} />{lastI >= 0 && lastI < cells.length && cells[lastI] != null && <circle cx={x(lastI)} cy={y(cells[lastI]!)} r={3} />}</svg>;
}
function ByState({ byState, hist, dates, sel, onSel }: { byState: Record<string, RGroup[]>; hist: Hist; dates: string[]; sel: string | null; onSel: (id: string) => void }) {
  const [quiet, setQuiet] = useState(false);
  const N = 20, off = Math.max(0, dates.length - N);
  const rankN = STATE_ORDER.reduce((a, s) => a + (byState[s]?.length ?? 0), 0);
  if (!rankN) return <p className="dc-empty" data-el="RC-STATE-NONE">No group in this lens has a state today: the latest session carries no group scores.</p>;
  return (
    <div className="rc-states" data-el="RC-STATES">
      {STATE_ORDER.map((s) => {
        const all = byState[s] ?? [], L = all.slice(0, 4), sw = stateWord(s);
        if (!L.length) return null;
        const head = <span className="rc-sh-l"><b className={`rc-st ${s === "EMERGING" || s === "ACTIVE" ? "is-up" : s === "DORMANT" ? "" : "is-dn"}`}>{sw.word}</b> {plural(all.length, "group", "groups")}</span>;
        const rows = L.map((g) => {
          const cells = Array.from({ length: N }, (_, k) => hist[g.id]?.rank?.[off + k] ?? null);
          const first = cells.find((c) => c != null) ?? null, last = [...cells].reverse().find((c) => c != null) ?? null;
          const delta = first != null && last != null ? first - last : 0;
          return (
            <div key={g.id} className={`rc-srow${sel === g.id ? " is-sel" : ""}`} data-gid={g.id} data-name={g.name} data-rank={last ?? ""} data-delta={delta} data-state={s} title={`${plainName(g.name)}: ${sw.word}. Rank by unusual activity: #${last ?? "–"} now.`}>
              <button type="button" className="rc-gname" data-share="label" onClick={() => onSel(g.id)}>{plainName(g.name)}</button>
              <RankLine cells={cells} rankN={rankN} />
              <b className={delta > 0 ? "is-up" : delta < 0 ? "is-dn" : ""}>#{last ?? "–"}<small>{delta > 0 ? ` ▲ ${delta} places` : delta < 0 ? ` ▼ ${-delta} places` : ""}</small></b>
            </div>);
        });
        return (
          <div key={s} className="rc-sec" data-state={s} data-count={all.length}>
            {s === "DORMANT" ? <button type="button" className="rc-sh is-btn" aria-expanded={quiet} onClick={() => setQuiet(!quiet)}>{head}<span>{quiet ? "hide" : "show"}</span></button> : <div className="rc-sh">{head}</div>}
            {(s !== "DORMANT" || quiet) && rows}
          </div>);
      })}
      <p className="dc-legend rc-key"><span>line = rank over the last 20 sessions, higher = more unusual</span><span><i className="is-teal" />climbed places</span><span><i className="is-amber" />fell</span></p>
    </div>
  );
}
function Days({ rows, dates, hist, up20, sel, onSel, peak }: { rows: RGroup[]; dates: string[]; hist: Hist; up20: Map<string, Up20>; sel: string | null; onSel: (id: string) => void; peak: { id: string; j: number; v: number } | null }) {
  const [sortBy, setSortBy] = useState<"together" | "rank">("together");
  if (!rows.length) return <p className="dc-empty" data-el="RC-DAYS-NONE">No ranked group in this lens today, so there is no day-by-day row.</p>;
  const N = 20, d0 = Math.max(0, dates.length - N), D = dates.slice(d0);
  const cellsOf = (g: RGroup) => up20OnDates(up20.get(g.name), D);
  const together5 = (g: RGroup) => { const c = (cellsOf(g) ?? []).slice(-5).filter((v): v is number => v != null); return c.length ? c.reduce((a, b) => a + b, 0) / c.length : -1; };
  const ordered = sortBy === "together" ? [...rows].sort((a, b) => together5(b) - together5(a)) : rows;
  return (
    <div className="rc-days" data-el="RC-DAYS">
      <Seg label="Sort groups" value={sortBy} set={setSortBy} options={[["together", "together in the last 5 sessions"], ["rank", "rank today"]]} />
      {ordered.map((g) => { const c = cellsOf(g); return (
        <div key={g.id} className={`rc-drow${sel === g.id ? " is-sel" : ""}`} data-gid={g.id}>
          <button type="button" className="rc-gname" data-share="label" onClick={() => onSel(g.id)}>{plainName(g.name)}</button>
          <span className="rc-cells is-wide">{D.map((d, i) => { const v = c?.[i] ?? null, sc = hist[g.id]?.score?.[d0 + i] ?? null, isPk = !!peak && peak.id === g.id && peak.j === i;
            return <i key={d} className={`${v == null ? "is-na" : v >= 60 ? "is-up" : v <= 40 ? "is-dn" : "is-mid"}${sc != null && sc >= 2 ? " is-act" : ""}${isPk ? " is-peak" : ""}`} title={`${dmon(d)}: ${v == null ? "no breadth recorded" : `${v}% of its stocks up`}${sc != null && sc >= 2 ? ` · group activity ${sc.toFixed(1)}` : ""}`} />; })}</span>
          <em>{stateWord(g.state).word}</em>
        </div>); })}
    </div>
  );
}
function Money({ items, sel, onSel }: { items: { g: RGroup; v: number }[]; sel: string | null; onSel: (id: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(700);
  if (!items.length) return <p className="dc-empty" data-el="RC-MONEY-NONE">No ranked sub-industry today, so there is nothing to size by money.</p>;
  const tiles = squarify(items, { x: 0, y: 0, w: W, h: 230 });
  return (
    <div ref={ref} className="rc-tm" style={{ height: 230 }} data-el="RC-MONEY">
      {tiles.map((t) => { const k = Math.max(0, Math.min(1, (t.g.score + 1) / 5)); return (
        <button key={t.g.id} type="button" className={`rc-tile${k > 0.55 ? " is-dark" : ""}${sel === t.g.id ? " is-sel" : ""}`} data-gid={t.g.id} style={{ left: t.x + 1, top: t.y + 1, width: Math.max(0, t.w - 2), height: Math.max(0, t.h - 2), background: `color-mix(in srgb, var(--dc-teal) ${Math.round(k * 85)}%, var(--dc-page))` }}
          aria-label={`${plainName(t.g.name)} group activity ${t.g.score}`} onClick={() => onSel(t.g.id)}>{t.w > 60 && t.h > 24 ? <><span>{plainName(t.g.name)}</span><small>{t.g.score.toFixed(1)}</small></> : null}</button>); })}
    </div>
  );
}
function ListLens({ lens, groups, sel, onSel, onSym }: { lens: Lens; groups: RGroup[]; sel: string | null; onSel: (id: string) => void; onSym: (s: string) => void }) {
  if (!groups.length) return <p className="dc-empty">{lens === "micro" ? "No small groups." : "No group has movers too thin to trade."}</p>;
  return (
    <div className="rc-list" data-el="RC-LIST" data-lens={lens}>
      {groups.slice(0, 12).map((g) => (
        <div key={g.id} className={`rc-lrow${sel === g.id ? " is-sel" : ""}`} data-gid={g.id} data-name={g.name} title={lens === "micro" ? `${g.name}: ${g.n} stocks. Not ranked: a group this small is not a trend.` : g.illiquid?.warning}>
          <button type="button" className="rc-gname" data-share="label" onClick={() => onSel(g.id)}>{plainName(g.name)}</button>
          {lens === "micro" ? <>
            <em>{g.n} stocks</em>
            {g.score == null ? <span className="rc-na" data-score="">activity not scored today</span> : <span className="rc-lbar" data-score={g.score}><i style={{ width: `${Math.min(100, (Math.max(0, g.score) / 4) * 100)}%` }} /><b>{g.score.toFixed(1)}</b></span>}
          </> : <>
            <em data-count={g.illiquid?.count ?? 0}>{g.illiquid?.count ?? 0} movers not scored</em>
            <span className="rc-ill">{(g.illiquid?.top ?? []).slice(0, 3).map((t) => <button key={t.s} type="button" className="tn-sym" data-sym-btn={t.s} onClick={() => onSym(t.s)}>{t.s}</button>)}</span>
          </>}
        </div>))}
    </div>
  );
}

/* ---------- 5 · the chosen group: buyers and sellers, lead over the market by window, leaders ---------- */
const EXK: [string, string][] = [["1d", "1 day"], ["3d", "3 sessions"], ["5d", "5 sessions"], ["10d", "10 sessions"], ["20d", "20 sessions"]];
function Detail({ cur, R, onSym, n, lens }: { cur: RGroup | null; R: Radar | null; onSym: (s: string) => void; n: number; lens: string }) {
  const a = cur?.metrics.accBreadth, dd = cur?.metrics.distBreadth, ex = cur?.metrics.excess;
  const sw = cur ? stateWord(cur.state) : null;
  const mx = Math.max(1, ...EXK.map(([k]) => Math.abs(ex?.[k] ?? 0)));
  return (
    <Card el="RC-DETC" span="is-5" title={cur ? `5 · ${plainName(cur.name)}: ${sw!.word.toLowerCase()}${a ? `, big buyers adding in ${a.k} of ${a.n} stocks today` : ""}` : `5 · No group to open: ${n} groups in the ${lens} lens today`}
      sub={cur ? <span data-el="RC-DET-SUB">{cur.n} stocks · pick a group in card 4 to see it here</span> : "Pick a group in card 4"}>
      {cur ? (
        <div className="rc-det" data-el="RC-DET" data-gid={cur.id} data-state={cur.state ?? ""}>
          <div className="rc-kv" data-el="RC-DET-BUY" data-k={a?.k ?? ""} data-n={a?.n ?? ""} title="Big buyers adding: delivery value z at or above 1 on an up day with late strength at or above 0"><span>Big buyers adding, today</span>{a ? <><span className="rc-kbar"><i className="is-up" style={{ width: `${a.n ? (100 * a.k) / a.n : 0}%` }} /></span><b>{a.k} of {a.n}</b></> : <b>–</b>}</div>
          <div className="rc-kv" data-el="RC-DET-SELL" data-k={dd?.k ?? ""} data-n={dd?.n ?? ""} title="Big sellers: unusual volume with weak closes"><span>Big sellers, today</span>{dd ? <><span className="rc-kbar"><i className="is-dn" style={{ width: `${dd.n ? (100 * dd.k) / dd.n : 0}%` }} /></span><b>{dd.k} of {dd.n}</b></> : <b>–</b>}</div>
          <p className="rc-cap">Middle stock against the middle of the market, points</p>
          <div className="rc-ex" data-el="RC-DET-EX">{EXK.map(([k, l]) => { const v = ex?.[k]; const w = v == null ? 0 : (Math.abs(v) / mx) * 48; return (
            <div key={k} className="rc-exr" data-k={k} data-v={v ?? ""}><span>{l}</span><span className="rc-ext"><i className="rc-ex0" />{v != null && v !== 0 && <i className={`rc-exb ${v > 0 ? "is-up" : "is-dn"}`} style={v > 0 ? { left: "50%", width: `${w}%` } : { right: "50%", width: `${w}%` }} />}</span><b className={v == null ? "" : v > 0 ? "is-up" : v < 0 ? "is-dn" : ""}>{v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}`}</b></div>); })}</div>
          <p className="rc-cap">Leaders</p>
          <div className="rc-lead" data-el="RC-DET-LEAD">{(cur.leaders ?? []).slice(0, 4).map((l) => <button type="button" key={l.s} className="rc-gs" data-sym-btn={l.s} data-chasing={l.chasing ? "1" : ""} title={l.hint} onClick={() => onSym(l.s)}>{l.s}{l.chasing ? <i>stretched</i> : null}</button>)}{!(cur.leaders ?? []).length && <span className="rc-na">no leaders listed</span>}</div>
        </div>
      ) : <p className="dc-empty" data-el="RC-DET-NONE">{R ? "No groups in this lens." : "Loading…"}</p>}
    </Card>
  );
}

/* ---------- explain card ---------- */
function Explain({ lenses, subCount }: { lenses: [Lens, string, string][]; subCount?: number }) {
  return (
    <div className="rc-explain" data-el="RC-EXPLAIN">
      <p className="coherence-explainer" data-explains="radar">RADAR shows which groups of stocks move together and who is behind the move. A theme is a sub-industry (or a hand-made super-theme); an industry group is one level up. Everything here is a watch signal for attention, never a buy signal: the group comes first, then its names.</p>
      <dl className="rc-defs">
        <div><dt>Corners of card 1</dt><dd>{QUADS.map((q) => `${cap1(rrgQuadrantWord(q))} = ${QUAD_GLOSS[q]}`).join(" · ")}.</dd></div>
        <div><dt>Tells in card 2</dt><dd>{(Object.keys(BADGE) as BadgeKey[]).map((k) => <span key={k}><b data-share="label">{BADGE[k].word}</b>: {BADGE[k].tip.replace(/\s*\(Tag [A-Z_]+\)/, "").replace("of recent breakouts held", "of breakouts in the last 60 sessions held")} </span>)}</dd></div>
        <div><dt>Exit signs</dt><dd>{SIGNS.map(([k, w, tip]) => <span key={k}><b>{w}</b>: {tip}. </span>)}</dd></div>
        <div><dt>States in card 4</dt><dd>{STATE_ORDER.map((s) => <span key={s}><b data-share="label">{stateWord(s).word}</b>: {stateWord(s).tip} </span>)}</dd></div>
        <div><dt>Lenses</dt><dd>{lenses.map(([k, l, tip]) => <span key={k}><b>{l}</b>: {k === "sub" ? radarLensTip(subCount) : tip.replace(/\s*\(config\/[^)]*\)/, "")}. </span>)}</dd></div>
      </dl>
      <p className="rc-foot" data-el="RC-OLDER">Older views (retired): LAB › Retired RADAR views</p>
    </div>
  );
}
