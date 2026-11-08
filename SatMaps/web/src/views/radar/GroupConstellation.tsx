/* NEW group constellation (concept 01, "Which industry groups are moving together?"). Across = median momentum of the group over 5 sessions (symlog),
   up = share of its members rising (5-session mean). Bubble size = members. Member dots orbit a bubble once member history covers the window.
   Hover: members spill out, neighbours step aside, the card docks beside the bubble. Click: zoom to a swarm of the members (Esc or the back button returns).
   Play / scrub: 20-session playback, trails on request. Source: today_slice.json (adapter: lib/conceptConstellation.ts). */
import { useEffect, useMemo, useState, type CSSProperties } from "react";
import { useReducedMotion } from "motion/react";
import { scaleLinear, scaleSqrt, scaleSymlog, extent, max, mean, median, deviation, forceSimulation, forceCollide, forceRadial, forceX, forceY, type SimulationNodeDatum } from "d3";
import { ConceptCard } from "@/components/viz/ConceptCard";
import { useStageWidth } from "@/components/viz/useStageWidth";
import { motionClass, placeLabels, dlabel, dlong, fx, sgn, LABEL_CAP, type LabelItem, clamp } from "@/lib/conceptLayout";
import { CON_WIN, firstDotFrame, groupFrames, memberFrame, useConstellation, type CGroup, type Constellation, type MemberFrame } from "@/lib/conceptConstellation";
import "@/components/viz/concepts.css";

const DOT_SCALE = 0.3, DOT_MAX = 56;
/* direct labels: the 8 groups furthest from the centre, plus the hovered group. Every other group is named on hover. */
const DIRECT_LABELS = 8;
const MG = { l: 64, r: 26, t: 22, b: 50 };
const fillFor = (x: number | null) => (x == null ? "rgba(140,134,119,.34)" : x > 0.25 ? "rgba(47,95,65,.42)" : x < -0.25 ? "rgba(179,67,31,.34)" : "rgba(140,134,119,.34)");
const colFor = (r: number) => (r > 0.25 ? "var(--cv-green)" : r < -0.25 ? "var(--cv-rust)" : "var(--cv-grey)");
const short = (s: string, n = 24) => (s.length > n ? `${s.slice(0, n - 1)}…` : s);

interface Frames { g: CGroup; x: (number | null)[]; y: (number | null)[] }

/* Entry point: loads the adapter and renders the view. The view itself takes the model, so tests can drive it with a fixture. */
export function GroupConstellationPanel({ compact = false, highlightMembers = null }: { compact?: boolean; highlightMembers?: readonly string[] | null }) {
  const { model, err } = useConstellation();
  if (err) return <div className="cv-root cv-miss" data-el="RD-CONST">Group constellation did not load ({err}).</div>;
  if (!model) return <div className="cv-root" data-el="RD-CONST" aria-busy="true">Loading groups.</div>;
  return <GroupConstellation model={model} compact={compact} highlightMembers={highlightMembers} />;
}

export function GroupConstellation({ model, compact = false, width = 1100, highlightMembers = null }: { model: Constellation; compact?: boolean; width?: number; highlightMembers?: readonly string[] | null }) {
  const reduced = useReducedMotion() ?? false;
  const [ref, W0] = useStageWidth<HTMLDivElement>(width);
  const W = Math.max(480, W0);
  const H = compact ? 380 : 620;
  const T = model.dates.length, LAST = T - 1, F0 = CON_WIN - 1, FM = firstDotFrame(model);
  const [cur, setCur] = useState(LAST);
  const [hov, setHov] = useState<string | null>(null);
  const [zoom, setZoom] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [trails, setTrails] = useState(false);
  const [zHov, setZHov] = useState<string | null>(null);
  const mc = motionClass(reduced);

  const frames: Frames[] = useMemo(() => model.groups.map((g) => ({ g, ...groupFrames(g, T) })), [model, T]);
  const xe = extent(frames.flatMap((f) => f.x.filter((v): v is number => v != null))) as [number, number];
  const ye = extent(frames.flatMap((f) => f.y.filter((v): v is number => v != null))) as [number, number];
  const xLo = Math.min(xe[0] ?? -1, -1) - 0.5, xHi = Math.max(xe[1] ?? 1, 1) + 0.5;
  const xs = useMemo(() => scaleSymlog().constant(1).domain([xLo, xHi]).range([MG.l, W - MG.r]), [xLo, xHi, W]);
  const ys = useMemo(() => scaleLinear().domain([Math.max(ye[1] ?? 55, 55) + 4, Math.min(ye[0] ?? 45, 45) - 4]).range([MG.t, H - MG.b]), [ye, H]);
  const rad = useMemo(() => scaleSqrt().domain([2, max(model.groups, (g) => g.n) ?? 2]).range([4, 24]), [model]);
  const ky = Math.abs(ys(1) - ys(0));
  const xTicks = [-20, -15, -10, -7, -5, -3, -2, -1, 0, 1, 2, 3, 5, 7, 10].filter((v) => v >= xs.domain()[0]! && v <= xs.domain()[1]!);
  const yTicks = ys.ticks(8);
  const date = (e: number) => model.dates[e] ?? "";
  const at = (f: Frames, e: number) => (f.x[e] == null || f.y[e] == null ? null : { px: xs(f.x[e]!), py: ys(f.y[e]!) });

  /* member dots of one group at frame e, offset from its bubble; null when the group has no member history at e */
  const dotsOf = (f: Frames, e: number): { d: MemberFrame; dx: number; dy: number }[] => {
    const gx = f.x[e];
    if (gx == null) return [];
    const mf = memberFrame(model, f.g, e);
    if (!mf.length) return [];
    const mm = median(mf, (d) => d.ret) ?? 0, mu = mean(mf, (d) => d.up) ?? 0;
    return mf.map((d) => {
      let dx = (xs(gx + (d.ret - mm)) - xs(gx)) * DOT_SCALE, dy = -(d.up - mu) * ky * DOT_SCALE;
      const dd = Math.hypot(dx, dy);
      if (dd > DOT_MAX) { dx *= DOT_MAX / dd; dy *= DOT_MAX / dd; }
      return { d, dx, dy };
    });
  };

  const hoverF = frames.find((f) => f.g.name === hov) ?? null;
  const hoverE = cur >= FM ? cur : LAST;
  /* hover spill: members of the hovered group at the newest frame that has member history, packed in a ring just outside the bubble */
  const spill = useMemo(() => {
    if (!hoverF) return null;
    const pts = dotsOf(hoverF, hoverE);
    if (!pts.length) return { nodes: [] as (SimulationNodeDatum & { s: string; ret: number; r: number; x0: number; y0: number })[], R: 0, mf: [] as MemberFrame[], mm: 0, mu: 0 };
    const mf = pts.map((p) => p.d);
    const mm = median(mf, (d) => d.ret) ?? 0, mu = mean(mf, (d) => d.up) ?? 0;
    const R0 = rad(hoverF.g.n) + 9 + 2.4 * Math.sqrt(mf.length);
    const nodes = pts.map((p) => ({ s: p.d.s, ret: p.d.ret, r: 3.3, x: p.dx, y: p.dy, x0: p.dx, y0: p.dy }));
    const sim = forceSimulation(nodes).force("c", forceCollide<SimulationNodeDatum & { r: number }>((d) => (d as unknown as { r: number }).r + 1)).force("r", forceRadial(R0, 0, 0).strength(0.22)).stop();
    sim.tick(160);
    const R = (max(nodes, (d) => Math.hypot(d.x ?? 0, d.y ?? 0)) ?? 0) + 7;
    return { nodes, R, mf, mm, mu };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hov, hoverE, model, W, H]);

  /* labels: the groups furthest from the centre, plus the ones rising together with at least 4 members; capped */
  const labelItems = useMemo<LabelItem[]>(() => {
    const cx = xs(0), cy = ys(50);
    const scored = frames.map((f) => { const p = at(f, cur); return p ? { f, p, s: Math.abs(p.px - cx) / (W / 2) + Math.abs(p.py - cy) / (H / 2) } : null; }).filter((v): v is { f: Frames; p: { px: number; py: number }; s: number } => v != null);
    const sel = new Map<string, { f: Frames; p: { px: number; py: number } }>();
    [...scored].sort((a, b) => b.s - a.s).slice(0, DIRECT_LABELS).forEach((o) => sel.set(o.f.g.name, o));
    const hovered = hov ? scored.find((o) => o.f.g.name === hov) : undefined;
    if (hovered) sel.set(hovered.f.g.name, hovered);
    return [...sel.values()].map(({ f, p }) => ({ id: f.g.name, x: p.px, y: p.py, r: rad(f.g.n), w: short(f.g.name).length * 6.3 + 4, h: 13 }))
      .sort((a, b) => (Number(b.id === hov) - Number(a.id === hov)) || (b.r - a.r));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [frames, cur, hov, W, H, model]);
  const labels = useMemo(() => placeLabels(labelItems, W, H, MG.t - 8, DIRECT_LABELS + 1), [labelItems, W, H]);

  /* playback: finite, started by the button, stops at the newest session */
  useEffect(() => {
    if (!playing) return undefined;
    if (cur >= LAST) { setPlaying(false); return undefined; }
    const t = setTimeout(() => setCur((c) => Math.min(LAST, c + 1)), reduced ? 60 : 620);
    return () => clearTimeout(t);
  }, [playing, cur, LAST, reduced]);
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") { if (zoom) setZoom(null); else setHov(null); } };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [zoom]);

  const readout = useMemo(() => {
    const rt = frames.filter((f) => (f.x[cur] ?? 0) > 0 && (f.y[cur] ?? 0) > 50);
    const ft = frames.filter((f) => (f.x[cur] ?? 0) < 0 && (f.y[cur] ?? 0) < 50);
    const best = [...rt].sort((a, b) => ((b.y[cur] ?? 50) - 50 + (b.x[cur] ?? 0)) - ((a.y[cur] ?? 50) - 50 + (a.x[cur] ?? 0)))[0];
    return { rt: rt.length, ft: ft.length, mix: frames.length - rt.length - ft.length, best };
  }, [frames, cur]);

  const playLabel = playing ? "❚❚ Pause" : `▶ Play ${T} sessions`;
  const zoomGroup = zoom ? frames.find((f) => f.g.name === zoom) ?? null : null;
  const trailOf = (f: Frames) => {
    const pts: [number, number][] = [];
    for (let e = Math.max(F0, cur - 3); e <= cur; e++) { const p = at(f, e); if (p) pts.push([p.px, p.py]); }
    return pts.length > 1 ? `M${pts.map((p) => p.join(",")).join("L")}` : "";
  };
  const showTrails = (trails || cur < LAST || playing) && !zoom;

  return (
    <div className="cv-root" data-el="RD-CONST" data-compact={compact ? "1" : "0"} data-highlight-members={highlightMembers == null ? "none" : highlightMembers.length} data-highlight-matches={highlightMembers == null ? "all" : frames.filter((f) => f.g.members.some((s) => highlightMembers.includes(s))).length}>
      <div className="cv-stage" ref={ref}>
        <div className="cv-ctrl">
          {!zoom && <button type="button" className="cv-btn" onClick={() => { setHov(null); setPlaying((p) => !p); if (cur >= LAST) setCur(F0); }} aria-label={playing ? "Pause" : "Play"}>{playLabel}</button>}
          {!zoom && <input type="range" min={0} max={Math.max(0, LAST - F0)} value={cur - F0} aria-label="Session" onChange={(e) => { setPlaying(false); setCur(+e.target.value + F0); }} />}
          <span className="cv-date">{dlabel(date(cur))} <span style={{ color: "var(--cv-mute)", fontWeight: 500 }}>({cur - F0 + 1}/{T - F0})</span></span>
          {!zoom && !compact && <button type="button" className="cv-btn" aria-pressed={trails} onClick={() => setTrails((t) => !t)} title="Trails appear automatically while you scrub or play">Always show trails</button>}
          <span className="cv-sp" />
          {!compact && <span className="cv-legend"><span><i style={{ background: "var(--cv-green)", opacity: 0.5 }} />rising</span><span><i style={{ background: "var(--cv-rust)", opacity: 0.5 }} />falling</span><span>bubble size = members</span></span>}
        </div>
        <div className="cv-reading">
          {zoom ? <span><b>{zoom}</b> · member 5-session returns, {dlong(date(LAST))}</span> : <span>
            <b>{dlong(date(cur))}</b>: <span className="cv-hl">{readout.rt}</span> groups rising together, <b>{readout.ft}</b> falling together, {readout.mix} mixed.
            {readout.best ? <> Strongest riser: <b>{readout.best.g.name}</b> ({sgn(readout.best.x[cur])}% with {fx(readout.best.y[cur], 0)}% of members up).</> : " No group is rising together."}
            {cur < FM && <span style={{ color: "var(--cv-mute)" }}> Member dots exist for the last {T - FM} sessions only.</span>}
          </span>}
        </div>
        <div className="cv-canvas" style={{ height: H } as CSSProperties}>
          {!zoom && (
            <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Industry groups: momentum against breadth">
              <line x1={xs(0)} x2={xs(0)} y1={MG.t} y2={H - MG.b} stroke="var(--cv-ink)" strokeWidth={1.2} />
              <line x1={MG.l} x2={W - MG.r} y1={ys(50)} y2={ys(50)} stroke="var(--cv-ink)" strokeWidth={1.2} />
              {xTicks.map((v) => <g key={"x" + v}><line x1={xs(v)} x2={xs(v)} y1={MG.t} y2={H - MG.b} stroke="var(--cv-hair)" /><text x={xs(v)} y={H - MG.b + 14} textAnchor="middle" fontSize={10} fill="var(--cv-mute)">{v > 0 ? "+" : ""}{v}%</text></g>)}
              {yTicks.map((v) => <g key={"y" + v}><line x1={MG.l} x2={W - MG.r} y1={ys(v)} y2={ys(v)} stroke="var(--cv-hair)" /><text x={MG.l - 6} y={ys(v) + 3} textAnchor="end" fontSize={10} fill="var(--cv-mute)">{v}%</text></g>)}
              <text className="cv-ttl" x={W - MG.r - 8} y={MG.t + 16} textAnchor="end" style={{ fontSize: 12, fontWeight: 700, fill: "rgba(18,17,16,.35)" }}>RISING TOGETHER</text>
              <text className="cv-ttl" x={MG.l + 8} y={MG.t + 16} style={{ fontSize: 12, fontWeight: 700, fill: "rgba(18,17,16,.35)" }}>MOSTLY UP DAYS, NET DOWN</text>
              <text className="cv-ttl" x={MG.l + 8} y={H - MG.b - 10} style={{ fontSize: 12, fontWeight: 700, fill: "rgba(18,17,16,.35)" }}>FALLING TOGETHER</text>
              <text className="cv-ttl" x={W - MG.r - 8} y={H - MG.b - 10} textAnchor="end" style={{ fontSize: 12, fontWeight: 700, fill: "rgba(18,17,16,.35)" }}>FEW UP DAYS, NET UP</text>
              <text className="cv-ttl" x={(MG.l + W - MG.r) / 2} y={H - 10} textAnchor="middle">MOMENTUM: median move of the group over 5 sessions, compounded</text>
              <text className="cv-ttl" transform={`translate(14,${(MG.t + H - MG.b) / 2}) rotate(-90)`} textAnchor="middle">BREADTH: share of members rising, 5-session average</text>
              {frames.map((f) => showTrails && f.g.name !== hov && cur > F0 && trailOf(f) ? (
                <path key={"t" + f.g.name} d={trailOf(f)} fill="none" stroke="rgba(18,17,16,.5)" strokeWidth={1} strokeLinecap="round" opacity={0.55} />
              ) : null)}
              {hoverF && trailOf(hoverF) && <path d={trailOf(hoverF)} fill="none" stroke="var(--cv-ink)" strokeWidth={2} strokeLinecap="round" />}
              {frames.map((f) => {
                const p = at(f, cur);
                if (!p) return null;
                const isHov = hov === f.g.name;
                const dx: [number, number] = hov && hov !== f.g.name && spill && hoverF ? nudge(p.px, p.py, at(hoverF, cur), spill.R, rad(f.g.n)) : [0, 0];
                const matchesBrush = highlightMembers == null || f.g.members.some((s) => highlightMembers.includes(s));
                const dim = highlightMembers != null ? !matchesBrush : hov != null && !isHov;
                return (
                  <g key={f.g.name} data-cv-move className={"cv-bub" + (dim ? " is-dim" : "")} data-name={f.g.name} transform={`translate(${p.px + dx[0]},${p.py + dx[1]})`} opacity={dim ? 0.13 : 1}
                    style={{ cursor: "pointer" }} onMouseEnter={() => setHov(f.g.name)} onMouseLeave={() => setHov((h) => (h === f.g.name ? null : h))} onClick={() => { setHov(null); setZoom(f.g.name); setZHov(null); }}>
                    <circle r={rad(f.g.n)} fill={fillFor(f.x[cur] ?? null)} stroke="var(--cv-ink)" strokeWidth={f.g.n < 5 ? 1 : 1.4} strokeDasharray={f.g.n < 5 ? "2 2" : undefined} data-cv-fade />
                    {!isHov && cur >= FM && dotsOf(f, cur).map(({ d, dx: ox, dy: oy }) => (
                      <circle key={d.s} cx={ox} cy={oy} r={1.35} fill="var(--cv-ink)" opacity={0.5} />
                    ))}
                  </g>
                );
              })}
              {hoverF && spill && spill.nodes.length > 0 && (() => {
                const p = at(hoverF, cur) ?? at(hoverF, hoverE);
                if (!p) return null;
                const pick = [...spill.nodes].sort((a, b) => b.ret - a.ret);
                const named = new Set([...pick.slice(0, 3), ...pick.slice(-2)].map((n) => n.s));
                return (
                  <g transform={`translate(${p.px},${p.py})`} style={{ pointerEvents: "none" }}>
                    {spill.nodes.map((n) => <circle key={n.s} cx={n.x} cy={n.y} r={3.3} fill={colFor(n.ret)} stroke="var(--cv-paper)" strokeWidth={1} />)}
                    {spill.nodes.filter((n) => named.has(n.s)).map((n) => (
                      <text key={"n" + n.s} className="cv-halo" x={(n.x ?? 0) + ((n.x ?? 0) >= 0 ? 7 : -7)} y={(n.y ?? 0) + 3} textAnchor={(n.x ?? 0) >= 0 ? "start" : "end"} fontSize={10} fontWeight={500}>{n.s}</text>
                    ))}
                  </g>
                );
              })()}
              {labels.map((l) => {
                const it = labelItems.find((i) => i.id === l.id)!;
                return <text key={"l" + l.id} className="cv-halo" x={l.x} y={l.y + 10} fontSize={10.5} fontWeight={500} opacity={hov && hov !== l.id ? 0.25 : 1} style={{ pointerEvents: "none" }}>{short(it.id)}</text>;
              })}
            </svg>
          )}
          {!zoom && hoverF && (
            (() => {
              const p = at(hoverF, cur) ?? at(hoverF, hoverE);
              if (!p) return null;
              const g = hoverF.g;
              const mf = spill?.mf ?? [];
              const same = mf.length ? (100 * mf.filter((d) => Math.sign(d.ret) === Math.sign(spill?.mm ?? 0) || (Math.abs(d.ret) < 0.25 && Math.abs(spill?.mm ?? 0) < 0.25)).length) / mf.length : null;
              const sd = mf.length >= 2 ? deviation(mf, (d) => d.ret) ?? null : null;
              const lead = [...mf].sort((a, b) => b.ret - a.ret);
              const spark = g.up.map((u) => u[1]);
              return (
                <ConceptCard ax={p.px} ay={p.py} boxW={W} boxH={H} w={262} h={300} gap={spill ? spill.R + 14 : 16} testId={g.name}>
                  <h4>{g.name}<span className={"cv-tag" + (g.state === "EMERGING" ? " dark" : "")}>{g.state ?? "no state"}</span></h4>
                  <div className="cv-sub">{g.n} members{g.sector ? ` · ${g.sector}` : ""}</div>
                  <dl className="cv-dl">
                    <dt>Momentum (5s)</dt><dd className={(hoverF.x[cur] ?? 0) >= 0 ? "cv-up" : "cv-dn"}>{sgn(hoverF.x[cur])}%</dd>
                    <dt>Members rising</dt><dd>{fx(hoverF.y[cur], 0)}%</dd>
                    <dt>Agree with group</dt><dd>{same == null ? "missing" : `${fx(same, 0)}%`}</dd>
                    <dt>Spread (sd, 5s)</dt><dd>{sd == null ? "missing" : `${fx(sd)} pts`}</dd>
                    <dt>vs market, 1M</dt><dd>{sgn(g.vsMkt1M)}%</dd>
                    {([["1D", "1 day", g.w1D], ["5D", "5 days", g.w5D], ["1M", "1 month", g.w1M]] as const).map(([k, l, w]) => (
                      <span key={k} style={{ display: "contents" }}><dt>{l}</dt><dd>{sgn(w.median)}% · {fx(w.upPct, 0)}% up</dd></span>
                    ))}
                  </dl>
                  <div className="cv-note">Share up, last {spark.length} sessions
                    <Spark values={spark} cur={cur} />
                  </div>
                  {lead.length ? (
                    <div className="cv-lst"><div className="cv-h">Leaders / laggards, 5 sessions to {dlabel(date(hoverE))}</div>
                      <div className="cv-r"><span className="cv-up">{lead[0]!.s}</span><span>{sgn(lead[0]!.ret)}%</span></div>
                      <div className="cv-r"><span className="cv-dn">{lead[lead.length - 1]!.s}</span><span>{sgn(lead[lead.length - 1]!.ret)}%</span></div>
                    </div>
                  ) : <div className="cv-note cv-dn">member history: missing for {dlabel(date(hoverE))} (member_history.json covers {model.memberSessions} sessions)</div>}
                  <div className="cv-note" style={{ color: "var(--cv-mute)" }}>Click to zoom in</div>
                </ConceptCard>
              );
            })()
          )}
          {zoomGroup && <ZoomSwarm model={model} f={zoomGroup} W={W} H={H} reduced={reduced} hovSym={zHov} onHover={setZHov} onBack={() => { setZoom(null); setZHov(null); }} lastDate={date(LAST)} />}
        </div>
      </div>
      {!compact && <div className="cv-howto"><b>How to read</b>Top right = rising together, bottom left = falling together. The dots around a bubble are its members at 30% of true scale: a tight puff means they moved as one. Hover to spill the members, click to zoom in, press Play to watch the groups drift.</div>}
      {model.missing.length > 0 && <p className="cv-miss">Missing: {model.missing.join("; ")}.</p>}
    </div>
  );
}

/* the bubble step-aside used while another group is hovered: moved away from the hovered bubble, at most 52 px */
function nudge(px: number, py: number, hp: { px: number; py: number } | null, R: number, r: number): [number, number] {
  if (!hp) return [0, 0];
  const dx = px - hp.px, dy = py - hp.py, dist = Math.hypot(dx, dy) || 1;
  const mag = clamp(R + r + 10 - dist, 0, 52);
  return [(dx / dist) * mag, (dy / dist) * mag];
}

function Spark({ values, cur }: { values: (number | null)[]; cur: number }) {
  const w = 232, h = 32;
  const x = scaleLinear().domain([0, Math.max(1, values.length - 1)]).range([2, w - 2]);
  const y = scaleLinear().domain([0, 100]).range([h - 2, 2]);
  const pts = values.map((v, i) => (v == null ? null : `${x(i).toFixed(1)},${y(v).toFixed(1)}`)).filter(Boolean).join(" ");
  const mk = values[cur] != null ? { cx: x(cur), cy: y(values[cur]!) } : null;
  return (
    <svg className="cv-spark" width={w} height={h} role="img" aria-label="Share of members up, last sessions">
      <line x1={2} x2={w - 2} y1={y(50)} y2={y(50)} stroke="var(--cv-hair)" />
      <polyline points={pts} fill="none" stroke="var(--cv-ink)" strokeWidth={1.4} />
      {mk && <circle cx={mk.cx} cy={mk.cy} r={3} fill="var(--cv-rust)" />}
    </svg>
  );
}

/* zoom: every member of the group at the newest session, placed on a 5-session return axis, with a side list that links to the dots */
function ZoomSwarm({ model, f, W, H, reduced, hovSym, onHover, onBack, lastDate }: {
  model: Constellation; f: Frames; W: number; H: number; reduced: boolean; hovSym: string | null; onHover: (s: string | null) => void; onBack: () => void; lastDate: string;
}) {
  const e = model.dates.length - 1;
  const mf = memberFrame(model, f.g, e);
  const sideW = 330, plotW = W - sideW;
  const mm = median(mf, (d) => d.ret) ?? 0;
  const sorted = [...mf].sort((a, b) => b.ret - a.ret);
  const ext = extent(mf, (d) => d.ret) as [number, number] | [undefined, undefined];
  const lo = Math.min(ext[0] ?? 0, 0), hi = Math.max(ext[1] ?? 0, 0);
  const pad = Math.max(1, ((ext[1] ?? 0) - (ext[0] ?? 0)) * 0.08);
  const sx = scaleLinear().domain([lo - pad, hi + pad]).range([50, plotW - 50]);
  const cyy = H / 2 + 20;
  const rz = f.g.n <= 15 ? 9 : f.g.n <= 45 ? 7.5 : f.g.n <= 110 ? 6 : 5;
  const nodes = useMemoNodes(mf, sx, cyy, rz, plotW, H);
  const labelSet = f.g.n <= 16 ? sorted : [...sorted.slice(0, 7), ...sorted.slice(-7)];
  const labelItems: LabelItem[] = labelSet.flatMap((d) => {
    const n = nodes.find((q) => q.s === d.s);
    return n ? [{ id: d.s, x: n.x ?? 0, y: n.y ?? 0, r: n.r, w: d.s.length * 6.3 + 4, h: 13 }] : [];
  });
  const labels = placeLabels(labelItems, plotW - 4, H - 40, 74, LABEL_CAP);
  const hovered = nodes.find((n) => n.s === hovSym) ?? null;
  return (
    <div className={"cv-zoom " + motionClass(reduced)} style={{ display: "flex", position: "absolute", inset: 0, background: "var(--cv-paper)" }}>
      <svg width={plotW} height={H} viewBox={`0 0 ${plotW} ${H}`} role="img" aria-label={`${f.g.name}: 5-session return of each member`}>
        <text x={22} y={40} style={{ font: "700 26px var(--cv-sans)", letterSpacing: "-0.02em" }}>{f.g.name}</text>
        <text className="cv-ttl" x={22} y={60}>{f.g.n} members · {mf.length} with a 5-session return · 5 sessions to {dlabel(lastDate)} · {f.g.state ?? "no state"}</text>
        <g style={{ cursor: "pointer" }} onClick={onBack}><rect x={plotW - 170} y={16} width={150} height={28} fill="var(--cv-ink)" /><text x={plotW - 95} y={34} textAnchor="middle" fill="var(--cv-paper)" fontSize={11.5}>← ALL GROUPS (ESC)</text></g>
        {!mf.length && <text className="cv-ttl" x={22} y={120} fill="var(--cv-rust)">member 5-session returns: missing for this group (member_history.json covers {model.memberSessions} sessions)</text>}
        {mf.length > 0 && (
          <>
            <line x1={sx(0)} x2={sx(0)} y1={80} y2={H - 60} stroke="var(--cv-ink)" strokeWidth={1.2} />
            <line x1={sx(mm)} x2={sx(mm)} y1={80} y2={H - 60} stroke="var(--cv-rust)" strokeDasharray="4 3" strokeWidth={1.4} />
            <text className="cv-halo" x={sx(mm) + 5} y={92} fontSize={10} fill="var(--cv-rust)">group median {sgn(mm)}%</text>
            <text className="cv-ttl" x={plotW / 2} y={H - 12} textAnchor="middle">EACH DOT IS A STOCK: 5-session return. A tight swarm = the group moves as one.</text>
            {sx.ticks(8).map((v) => <g key={v}><line x1={sx(v)} x2={sx(v)} y1={80} y2={H - 60} stroke="var(--cv-hair)" /><text x={sx(v)} y={H - 44} textAnchor="middle" fontSize={10} fill="var(--cv-mute)">{v > 0 ? "+" : ""}{v}%</text></g>)}
            {nodes.map((n) => (
              <circle key={n.s} cx={n.x} cy={n.y} r={hovSym === n.s ? n.r * 1.5 : n.r} fill={colFor(n.ret)} stroke={hovSym === n.s ? "var(--cv-ink)" : "var(--cv-paper)"} strokeWidth={1}
                opacity={hovered && hovSym !== n.s ? 0.25 : 1} data-cv-move onMouseEnter={() => onHover(n.s)} onMouseLeave={() => onHover(null)} />
            ))}
            {labels.map((l) => <text key={"zl" + l.id} className="cv-halo" x={l.x} y={l.y + 10} fontSize={10.5} fontWeight={500}>{l.id}</text>)}
          </>
        )}
        {hovered && (
          <ConceptCard ax={hovered.x ?? 0} ay={hovered.y ?? 0} boxW={plotW} boxH={H} w={262} h={200} gap={hovered.r + 14} testId={hovered.s}>
            <h4>{hovered.s}<span className={"cv-tag" + (hovered.ret < 0 ? " rust" : "")}>{sgn(hovered.ret)}%</span></h4>
            <dl className="cv-dl">
              <dt>5-session return</dt><dd>{sgn(hovered.ret)}%</dd>
              <dt>1-day</dt><dd>{sgn(hovered.m.r1)}%</dd>
              <dt>1-month</dt><dd>{sgn(hovered.m.r1m)}%</dd>
              <dt>63-day RS</dt><dd>{fx(hovered.m.rs, 0)}</dd>
              <dt>Turnover</dt><dd>{hovered.m.adtv == null ? "missing" : `${fx(hovered.m.adtv)} Cr/day`}</dd>
              <dt>Up days of 5</dt><dd>{fx(hovered.up / 20, 0)}</dd>
            </dl>
          </ConceptCard>
        )}
      </svg>
      <aside className="cv-list" style={{ width: sideW, height: H }} aria-label={`${f.g.name} members`}>
        <h3>{f.g.name}</h3>
        <div className="cv-sub">{f.g.n} members{f.g.sector ? ` · ${f.g.sector}` : ""} · state {f.g.state ?? "none"}</div>
        <div className="cv-sub">Median 1D / 5D / 1M: {sgn(f.g.w1D.median)} / {sgn(f.g.w5D.median)} / {sgn(f.g.w1M.median)}%</div>
        {sorted.map((d) => (
          <button type="button" key={d.s} className={"cv-row" + (hovSym === d.s ? " is-on" : "")} onMouseEnter={() => onHover(d.s)} onMouseLeave={() => onHover(null)} onFocus={() => onHover(d.s)} onBlur={() => onHover(null)}>
            <span className="cv-n">{d.s}</span> <span className="cv-t">RS {fx(d.m.rs, 0)}</span> <span className={d.ret >= 0 ? "cv-up" : "cv-dn"} style={{ float: "right", font: "500 11px var(--cv-mono)" }}>{sgn(d.ret)}%</span>
          </button>
        ))}
        {!mf.length && <div className="cv-sub">member history: missing</div>}
      </aside>
    </div>
  );
}

/* swarm layout: x pinned to each member's return, y pulled to a common line, no overlaps (d3 collision) */
type SwarmNode = SimulationNodeDatum & { s: string; ret: number; m: MemberFrame["m"]; up: number; r: number; tx: number };
function useMemoNodes(mf: MemberFrame[], sx: (v: number) => number, cyy: number, rz: number, plotW: number, H: number) {
  return useMemo(() => {
    const base: SwarmNode[] = mf.map((d) => ({ s: d.s, ret: d.ret, m: d.m, up: d.up, r: rz, tx: sx(d.ret), x: sx(d.ret), y: cyy }));
    const sim = forceSimulation(base).force("x", forceX<SwarmNode>((d) => d.tx).strength(1)).force("y", forceY<SwarmNode>(cyy).strength(0.05))
      .force("c", forceCollide<SwarmNode>((d) => d.r + 1.4)).stop();
    sim.tick(260);
    return base.map((n) => ({ s: n.s, ret: n.ret, m: n.m, up: n.up, r: n.r, x: clamp(n.x ?? 0, 30, plotW - 30), y: clamp(n.y ?? cyy, 80, H - 70) }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mf, sx, cyy, rz, plotW, H]);
}
