/* Watch strip (11 Nov 2026): the top names of tonight's conviction list as small cards, for screens that point at the DESK's
   watch list instead of keeping their own ranking. Each card: confidence ring, symbol, buy zone, stop. Click opens the stock.
   Data: conviction.json (web/tools/build_conviction.py). Display only. */
import { useTile } from "./ScreenTiles";
import { useEffect, useState } from "react";
import { ConfidenceRing } from "@/views/desk/dash";
import type { ConvictionFile } from "@/views/desk/Conviction";
import "./watch-strip.css";

const num = (v: number) => v.toLocaleString("en-IN", { maximumFractionDigits: v >= 1000 ? 0 : 2 });

export function WatchStrip({ n = 3, onOpen, onNav, el = "WATCH-STRIP" }: { n?: number; onOpen: (s: string) => void; onNav?: (t: string) => void; el?: string }) {
  const [f, setF] = useState<ConvictionFile | null | undefined>(undefined);
  useEffect(() => { let live = true; fetch("/data/conviction.json").then((r) => (r.ok ? r.json() : null)).then((j) => { if (live) setF(j); }).catch(() => { if (live) setF(null); }); return () => { live = false; }; }, []);
  const top = f?.focus?.[0];
  useTile("watch", top ? { label: "Top watch name", short: "Top watch", value: top.s, sub: `confidence ${top.score} of 100 · ${(f?.focus ?? []).length} on the list` } : null);
  if (f === undefined) return <p className="t2-grey" data-el={el}>Watch list loading.</p>;
  const rows = (f?.focus ?? []).slice(0, n);
  if (!f || rows.length === 0) return <p className="t2-grey" data-el={el} data-missing="1">{f ? "No name earns a place on the watch list tonight." : "Watch list not built tonight."}</p>;
  return (
    <div className="dkw" data-el={el} data-n={rows.length}>
      {rows.map((r) => (
        <button key={r.s} type="button" className="dkw-card" data-sym={r.s} data-score={r.score} onClick={() => onOpen(r.s)}
          title={`${r.s} · confidence ${r.score} of 100 (${r.confidence})\n${r.setup}${r.theme ? ` · ${r.theme}` : ""}\n${r.watch}\n${r.wrong}`}>
          <ConfidenceRing score={r.score} parts={r.parts} size={46} />
          <span className="dkw-id"><b data-chart-label="1">{r.s}</b>
            <span data-chart-label="1">buy in {num(r.trigger)}–{num(r.max_buy)}</span>
            <span className="dkw-stop" data-chart-label="1">out below {num(r.stop)}</span></span>
        </button>
      ))}
      {onNav && <button type="button" className="dkw-more" onClick={() => onNav("desk")} data-open="desk">all {f.counts?.high ?? rows.length} on the DESK →</button>}
    </div>
  );
}
