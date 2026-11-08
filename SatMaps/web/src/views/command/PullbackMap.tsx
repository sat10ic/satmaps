/* Leader-pullback map (lieflat F8 plumb scatter). Moved off COMMAND in W2 UI: it answers "what does the pool of leaders look like", a research view, so it lives on LAB.
   Source skill: ~/.claude/skills/lieflat-charts (F8 Plumb Scatter). onOpen is optional: on LAB the dots are hover-only. */
import { useEffect, useState } from "react";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { ChartCard } from "@/components/lieflat/core";
import { F8PlumbScatter } from "@/components/lieflat/F8PlumbScatter";
import type { Snipes } from "@/lib/snipes";

type Bar = [number, number, number, number, number, string];
interface Pt { s: string; depth: number; rs: number; cand: boolean; why: string }
async function depthOf(sym: string, adrPct?: number): Promise<number | null> {
  try {
    const r = await fetch(`/data/candles/${encodeURIComponent(sym)}.json`); if (!r.ok) return null;
    const b = (await r.json()) as Bar[]; if (b.length < 30) return null;
    const k = 2 / 22; let e = b.slice(0, 21).reduce((a, x) => a + x[3], 0) / 21; for (let i = 21; i < b.length; i++) e = b[i]![3] * k + e * (1 - k);
    const last = b[b.length - 1]![3]; const adr = adrPct ?? (b.slice(-20).reduce((a, x) => a + (x[1] - x[2]) / x[3], 0) / 20) * 100;
    return adr > 0 ? (e - last) / (last * (adr / 100)) : null;
  } catch { return null; }
}
export function PullbackMap({ sn, onOpen }: { sn: Snipes | null; onOpen?: (s: string) => void }) {
  const [pts, setPts] = useState<Pt[] | null>(null);
  useEffect(() => {
    if (!sn) return; let live = true;
    const C = sn.candidates.slice(0, 8), B = sn.blocked.slice(0, 12);
    // pullback depth below the 21-day average, in daily ranges, from the symbol's own candles (computed here; the engine payload does not carry it yet)
    Promise.all([...C.map(async (c) => ({ s: c.s, rs: c.rs63, cand: true, why: `${c.status}`, d: await depthOf(c.s, c.adrPct) })), ...B.map(async (b) => ({ s: b.s, rs: b.rs63, cand: false, why: `blocked: ${b.reasons.join("; ")}`, d: await depthOf(b.s) }))])
      .then((L) => { if (live) setPts(L.filter((x) => x.d != null).map((x) => ({ s: x.s, depth: x.d!, rs: x.rs, cand: x.cand, why: x.why }))); });
    return () => { live = false; };
  }, [sn]);
  const xs = (pts ?? []).map((p) => p.depth); const x0 = Math.floor(Math.min(...xs, 0)), x1 = Math.max(2, Math.ceil(Math.max(...xs, 0)));
  const ticks = Array.from({ length: x1 - x0 + 1 }, (_, i) => x0 + i).filter((v) => (x1 - x0 <= 8 ? true : v % 2 === 0));
  const nList = (pts ?? []).filter((p) => p.cand).length, nElig = (pts ?? []).filter((p) => p.cand && p.depth >= 0 && p.rs >= 70).length;
  const title = pts == null ? "Strong stocks that dipped" : !pts.length ? "No stock has price history loaded" : `${nElig} of ${nList} listed leaders sit in the dipped-and-strong zone`;
  return (
    <section className="cm-card cm-map" aria-label="Leader pullback map">
      <div className="cm-h"><h2>Strong stocks that dipped</h2><EvidenceBadge id="lp_post_flush" /></div>
      <ChartCard id="F8" title={title} sub="one dot = one stock · across = daily ranges below its 21-day average · up = strength vs all stocks (0–100) · ink = listed, grey = blocked" src="Plumb scatter · snipe engine · stock candles">
        <F8PlumbScatter height={214} xDomain={[x0, x1]} yDomain={[60, 100]} xTicks={ticks} yTicks={[70, 85, 100]} xLo="CLOSER TO AVERAGE" xHi="DEEPER DIP" yCaption="STRONGER ↑" vline={{ x: 0, label: "21-day average" }}
          band={{ x0: 0, x1, y0: 70, y1: 100, label: "eligible: strong and dipped" }} empty={pts == null ? "Loading…" : "No stock has price history loaded."}
          pts={(pts ?? []).map((p) => ({ key: p.s, label: p.s, x: p.depth, y: p.rs, hero: p.cand, onClick: onOpen ? () => onOpen(p.s) : undefined, title: `${p.s}: ${p.depth.toFixed(1)} daily ranges below its 21-day average, strength ${Math.round(p.rs)} of 100. ${p.why}` }))} />
      </ChartCard>
    </section>
  );
}

