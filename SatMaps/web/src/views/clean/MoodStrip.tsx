/* Clean look kit (13 Nov 2026): the one mood strip every clean screen draws in its header (MARKET draws the larger version).
   Before this, thirteen builders each copied the strip and drifted: four headings, three legends, two rules for today's cell.
   Rule for today's cell: the large-cap mood (decision_strip tonight_mood.mood, else the router's mood), as nine of the eleven classic
   strips draw it. TODAY and MARKET keep the small and mid-cap mood in today's cell because their classic faces (and verifiers) do;
   the heading says so. Every other screen names today's small and mid-cap mood beside the legend, so no screen loses it.
   The cells come from each screen's own buildRibbon / ribbonWithGaps call (same inputs as its classic face), so no value changes. */
import type { ReactNode } from "react";
import "./kit.css";

export interface StripCell { date: string; mood: string | null; router?: string | null; phase?: string | null; tick?: boolean; today?: boolean }
export type TodayRule = "large" | "small";

const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };

export function MoodStrip({ el, wrapEl, cells, rule = "large", smallToday, smallEl, smallTitle, emptyEl, size = "small", gaps, ticks, detail, extra }: {
  el: string; wrapEl: string; cells: StripCell[]; rule?: TodayRule;
  smallToday?: string | null; smallEl?: string; smallTitle?: string; emptyEl?: string;
  size?: "small" | "large"; gaps?: boolean; ticks?: boolean; detail?: (c: StripCell) => string; extra?: ReactNode;
}) {
  const n = cells.length;
  const heading = rule === "large" ? `Large-cap mood, last ${n} sessions` : `Mood, last ${n} sessions · today = small and mid caps, earlier = large caps`;
  const who = (c: StripCell) => (c.today ? (rule === "small" ? "today, small and mid caps" : "today, large caps") : "large caps");
  return (
    <div className="cl-mood" data-kit="mood-strip" data-size={size} data-rule={rule} data-el={wrapEl}>
      <p className="cl-mood-h">{heading}</p>
      {n > 1 ? <>
        <div className="dc-ribbon cl-ribbon" data-el={el} data-n={n} role="img" aria-label={`${rule === "large" ? "Large-cap mood" : "Mood"} by session, last ${n} sessions, today outlined at the right`}>
          {cells.map((c) => <i key={c.date} className={`is-${c.mood ?? "none"}${c.today ? " is-today" : ""}`} data-date={c.date} data-mood={c.mood ?? ""} data-phase={c.phase ?? ""} data-tick={c.tick ? "1" : ""}
            {...(gaps ? { "data-gap": !c.today && c.mood == null ? "1" : "" } : {})}
            title={`${day(c.date)}: ${c.mood ?? (gaps ? "no record" : "not recorded")} (${who(c)})${detail ? detail(c) : `${c.phase ? ` · ${c.phase.toLowerCase()}` : ""}${c.tick ? " · large-cap state changed" : ""}`}`} />)}
        </div>
        {/* the tick row keeps MARKET's class: verify_market_clean.cjs counts .mc-ticks i.is-on */}
        {ticks && <div className="cl-ticks mc-ticks" aria-hidden="true">{cells.map((c) => <i key={c.date} className={c.tick ? "is-on" : ""} />)}</div>}
      </> : <p className="dc-empty" data-el={emptyEl}>Mood history not built yet.</p>}
      <p className="dc-legend cl-mood-k" data-kit-legend="1"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span><i className="cl-k-today" />today outlined</span></p>
      {((rule === "large" && smallToday && n > 1) || extra) && <p className="dc-legend cl-mood-x">
        {rule === "large" && smallToday && n > 1 && <span data-el={smallEl} title={smallTitle ?? "The strip is the large-cap mood (the history is kept for large caps only). Today's small and mid-cap mood is named here so it is not read off the large-cap cell."}><i className={`is-${smallToday}`} />today, small and mid: {smallToday}</span>}
        {extra}
      </p>}
    </div>
  );
}

/* the page header every clean screen shares: title column on the left (h1, answer sentence, meta line, verdict line), the strip on the right */
export function PageHead({ el, children, side }: { el?: string; children: ReactNode; side?: ReactNode }) {
  return <header className="dc-head cl-head" data-el={el}><div className="cl-headl">{children}</div>{side && <div className="cl-side">{side}</div>}</header>;
}
