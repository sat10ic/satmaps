/* Method-first mast (UX v2 section 3): every screen stays visible, grouped by the trading stage it serves, in the order scan -> entry -> size/manage/exit -> proof.
     routine: TONIGHT · 1 WEATHER: MARKET TODAY MAP RADAR · 2 UNUSUAL: COMMAND FLOW · 3 ENTRY: EP IPO SETUPS · 4 MANAGE: HOLDINGS · PROOF: LAB
   HOLDINGS opens TONIGHT step 4 (it is not a screen of its own). Record and Compare are doors inside LAB. G-DATE is the one date stamp of a screen: panels repeat no dates.
   Chrome blue is allowed here in exactly two places: the brand block and the 4 px underline of the active item (theme/chrome.css). */
import { useEffect, useRef, type KeyboardEvent, type MouseEvent } from "react";
import { currentTheme, toggleTheme, useThemeVersion } from "@/theme/theme";
import { fmtDay, useFreshness } from "@/components/freshness/Freshness";
import { mastDate } from "@/lib/honesty";
import { useDecisions } from "@/lib/useDecisions";
import { hooks } from "@/lib/testhooks";
import { switchLook, useLook } from "./useLook";
import "./nav.css";
import "./nav-clean.css";

export interface NavGroup { stage: string; items: [label: string, key: string][] }
export const NAV_GROUPS: readonly NavGroup[] = [
  { stage: "routine", items: [["DESK", "desk"], ["TONIGHT", "tonight"]] },
  { stage: "1 WEATHER", items: [["MARKET", "market"], ["TODAY", "today"], ["MAP", "map"], ["RADAR", "radar"]] },
  { stage: "2 UNUSUAL", items: [["COMMAND", "command"], ["FLOW", "flow"]] },
  { stage: "3 ENTRY", items: [["EP", "ep"], ["IPO", "ipo"], ["SETUPS", "setups"]] },
  { stage: "4 MANAGE", items: [["HOLDINGS", "holdings"]] },
  { stage: "PROOF", items: [["LAB", "lab"]] },
];
/* Record and Compare are doors inside LAB, so they highlight LAB */
export const NAV_ALIAS: Record<string, string> = { record: "lab", compare: "lab" };
export const MAIN_NAV: [string, string][] = NAV_GROUPS.flatMap((g) => g.items);

const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });

export function MastNav({ current, onNav }: { current: string; onNav: (tab: string) => void }) {
  const cur = NAV_ALIAS[current] ?? current;
  return (
    <nav className="sm-nav sm-nav-grouped" aria-label="Screens" {...hooks("G-NAV")}>
      {NAV_GROUPS.map((g) => (
        <div className="sm-grp" key={g.stage}>
          <span className="sm-stage">{g.stage}</span>
          <div className="sm-grp-l">
            {g.items.map(([l, k]) => <a key={k} className={k === cur ? "is-selected" : ""} aria-current={k === cur ? "page" : undefined} data-nav={k} {...act(() => onNav(k))}>{l}</a>)}
          </div>
        </div>
      ))}
    </nav>
  );
}

/* The whole masthead: brand block, grouped nav, G-DATE, theme switch. Every screen renders this and nothing else at the top. */
export function Masthead({ current, onNav }: { current: string; onNav: (tab: string) => void }) {
  useThemeVersion(); const dark = currentTheme() === "dark"; const F = useFreshness(); const dr = useDecisions(); const md = mastDate(F, dr);
  const look = useLook();
  if (look === "clean") return <CleanMasthead current={current} onNav={onNav} dark={dark} day={md.date ? fmtDay(md.date) : null} dateTitle={`The one date on this screen: the session of the newest consistent run. Panels repeat no dates. ${md.note}`.trim()} />;
  return (
    <div className="sm-masthead">
      <div className="sm-brand"><div className="sm-mark">{Array.from({ length: 9 }, (_, i) => <span key={i} />)}</div><div className="sm-wordmark">SatMaps</div></div>
      <MastNav current={current} onNav={onNav} />
      <div className="sm-masthead-right">
        <div {...hooks("G-DATE")} title={`The one date on this screen: the session of the newest consistent run. Panels repeat no dates. ${md.note}`.trim()}>{md.date ? `${fmtDay(md.date)} · EOD` : "date unknown"}</div>
        <a className="sm-nav-theme" aria-pressed={dark} title={dark ? "Switch to the light theme" : "Switch to the dark theme"} {...act(toggleTheme)}>{dark ? "☀" : "◐"}</a>
      </div>
    </div>
  );
}

/* Clean look (12 Nov 2026): the same groups, tabs, date, look switch and theme switch, drawn as one quiet bar on the page's
   content column. Styles: nav-clean.css (sn- prefix). The classic markup above is untouched. */
const ACRONYM = new Set(["EP", "IPO"]);
const sentence = (s: string) => s.split(" ").map((w) => (ACRONYM.has(w) ? w : w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())).join(" ");

function CleanMasthead({ current, onNav, dark, day, dateTitle }: { current: string; onNav: (tab: string) => void; dark: boolean; day: string | null; dateTitle: string }) {
  const cur = NAV_ALIAS[current] ?? current;
  const ref = useRef<HTMLElement>(null);
  /* the current tab scrolled into view inside whichever strip scrolls (the phone strip, or the tab row on a narrow desktop); the page never scrolls */
  useEffect(() => {
    const el = ref.current?.querySelector<HTMLElement>(".sn-tab[aria-current]"); if (!el) return;
    for (const sc of ref.current!.querySelectorAll<HTMLElement>(".sn-scroll, .sn-nav")) {
      if (sc.scrollWidth <= sc.clientWidth) continue;
      const a = el.getBoundingClientRect(), b = sc.getBoundingClientRect();
      sc.scrollLeft += a.left - b.left - (sc.clientWidth - a.width) / 2;
    }
  }, [cur]);
  const go = (k: string) => (e: MouseEvent) => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return; e.preventDefault(); onNav(k); };
  const look = useLook();
  return (
    <header className="sn-mast" ref={ref} data-look-shell="clean">
      <div className="sn-in">
        <div className="sn-brand"><i className="sn-mark brand" aria-hidden="true" /><span>SatMaps</span></div>
        <span className="sn-date" {...hooks("G-DATE")} title={dateTitle}>{day ? <>{day}<span className="sn-eod"> · end of day</span></> : "date unknown"}</span>
        <div className="sn-scroll">
          <nav className="sn-nav" aria-label="Screens" {...hooks("G-NAV")}>
            {NAV_GROUPS.map((g) => (
              <div className="sn-grp" key={g.stage} role="group" aria-label={sentence(g.stage)} data-stage={g.stage}>
                <span className="sn-stage" aria-hidden="true">{sentence(g.stage)}</span>
                <div className="sn-tabs">
                  {g.items.map(([l, k]) => <a key={k} href={`#${k}`} className={`sn-tab${k === cur ? " is-on" : ""}`} aria-current={k === cur ? "page" : undefined} data-nav={k} onClick={go(k)}>{sentence(l)}</a>)}
                </div>
              </div>
            ))}
          </nav>
          <div className="sn-tools">
            <div className="sn-look" role="group" aria-label="Look" {...hooks("G-LOOK")}>
              {(["clean", "classic"] as const).map((v) => <button key={v} type="button" aria-pressed={look === v} className={look === v ? "is-on" : ""} onClick={() => switchLook(v)}>{v === "clean" ? "Clean" : "Classic"}</button>)}
            </div>
            <button type="button" className="sn-theme" aria-pressed={dark} aria-label={dark ? "Switch to the light theme" : "Switch to the dark theme"} title={dark ? "Switch to the light theme" : "Switch to the dark theme"} onClick={toggleTheme}><svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><circle cx="8" cy="8" r="6.25" fill="none" stroke="currentColor" strokeWidth="1.5" /><path d={dark ? "M8 1.75a6.25 6.25 0 0 0 0 12.5z" : "M8 1.75a6.25 6.25 0 0 1 0 12.5z"} fill="currentColor" /></svg></button>
          </div>
        </div>
      </div>
    </header>
  );
}
