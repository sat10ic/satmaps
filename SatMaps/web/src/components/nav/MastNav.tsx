/* Method-first mast (UX v2 section 3): every screen stays visible, grouped by the trading stage it serves, in the order scan -> entry -> size/manage/exit -> proof.
     routine: TONIGHT · 1 WEATHER: MARKET TODAY MAP RADAR · 2 UNUSUAL: COMMAND FLOW · 3 ENTRY: EP IPO SETUPS · 4 MANAGE: HOLDINGS · PROOF: LAB
   HOLDINGS opens TONIGHT step 4 (it is not a screen of its own). Record and Compare are doors inside LAB. G-DATE is the one date stamp of a screen: panels repeat no dates.
   Chrome blue is allowed here in exactly two places: the brand block and the 4 px underline of the active item (theme/chrome.css). */
import type { KeyboardEvent } from "react";
import { currentTheme, toggleTheme, useThemeVersion } from "@/theme/theme";
import { fmtDay, useFreshness } from "@/components/freshness/Freshness";
import { mastDate } from "@/lib/honesty";
import { useDecisions } from "@/lib/useDecisions";
import { hooks } from "@/lib/testhooks";
import "./nav.css";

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
