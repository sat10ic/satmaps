/* Retired IPO drawings (2026-11-08 overhaul): the CLASSIC jitter strip left the screen when the NEW/CLASSIC toggle went.
   Kept inspectable here, not mounted on the IPO screen (one rendering per panel). */
import { useState } from "react";
import { ChartCard } from "@/components/lieflat/core";
import { G15JitterStrip } from "@/components/lieflat/G15JitterStrip";
import type { IpoItem } from "./IpoScreen";
import { IPO_ROWS, IPO_VERDICT, IPO_AXIS, ipoState, ipoVerdict, nearBuy } from "./ipoPlain";
import { daysSince, lockWindow } from "./ipoLock";

export function RetiredIpoViews({ L, onOpen, session }: { L: IpoItem[]; onOpen: (s: string) => void; session?: string }) {
  const [open, setOpen] = useState(false);
  return <details className="cm-card lb-retired" onToggle={(e) => setOpen(e.currentTarget.open)}>
    <summary>Retired IPO drawings · moved 8 Nov 2026</summary>
    {open && <DotStripClassic L={L} onOpen={onOpen} session={session} />}
  </details>;
}

/* CLASSIC = the linear jitter strip (was IP1 CLASSIC in ipoPlain.tsx). */
export function DotStripClassic({ L, onOpen, session }: { L: IpoItem[]; onOpen: (s: string) => void; session?: string }) {
  const P = L.filter((x) => x.kind === "ipo" && x.retI != null);
  const above = P.filter((x) => x.retI! > 0).length, near = L.filter(nearBuy).length;
  const lockOf = (x: IpoItem) => (session ? lockWindow(daysSince(x.listed, session)) : null);
  const sg = (v: number) => `${v > 0 ? "▲ +" : v < 0 ? "▼ −" : ""}${Math.abs(v).toFixed(0)}%`;
  return (
    <ChartCard id="G15" flush className="ip-dotcard" title={`${above} of ${P.length} IPOs trade above their IPO price; ${near} ${near === 1 ? "is" : "are"} near a buy point`}
      sub="one dot = one IPO · rows = what it is doing now · across = gain or loss against the IPO price · ink ring = near a buy point · dashed ring = SEBI unlock watch (hover) · click a dot to open it" src="Jitter strip · NSE listings · latest session">
      <G15JitterStrip domain={[IPO_AXIS.lo, IPO_AXIS.hi]} ticks={[-50, 0, 50, 100, 150, 200]} tickFmt={(v) => (v === 0 ? "0" : `${v > 0 ? "+" : "−"}${Math.abs(v)}%`)} rule={{ x: 0, label: "IPO price" }} rowH={34} labelW={92} axisName="% ABOVE OR BELOW THE IPO PRICE"
        groups={IPO_ROWS.map(([k, label, why]) => ({ key: k, label, pts: P.filter((x) => ipoState(x) === k).map((x) => ({ key: x.s, x: x.retI!, ring: nearBuy(x), warn: lockOf(x)?.key === "anchor" || lockOf(x)?.key === "cliff", onClick: () => onOpen(x.s), title: `${x.s}: ${sg(x.retI!)} vs IPO price, ${IPO_VERDICT[ipoVerdict(x)].word} (${why})${lockOf(x) ? `. ${lockOf(x)!.word}: ${lockOf(x)!.tip}` : ""}` })) }))} />
    </ChartCard>
  );
}
