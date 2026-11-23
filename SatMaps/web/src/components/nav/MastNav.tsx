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
import { mastPill, useDataDates } from "@/views/clean/dates";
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
export function Masthead({ current, onNav, date }: { current: string; onNav: (tab: string) => void; date?: { text: string; title: string } }) {
  useThemeVersion(); const dark = currentTheme() === "dark"; const F = useFreshness(); const dr = useDecisions(); const md = mastDate(F, dr);
  const look = useLook();
  /* `date` (clean look only): a screen whose data date is its own engine's (Tonight's read: "prices 13 Nov") passes it; every other screen keeps the shared date */
  if (look === "clean") return <CleanMasthead current={current} onNav={onNav} dark={dark} day={date ? date.text : md.date ? fmtDay(md.date) : null} own={!!date} dateTitle={date ? date.title : `The one date on this screen: the session of the newest consistent run. Panels repeat no dates. ${md.note}`.trim()} />;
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

/* Clean look: five pages (owner decision 2, 14 Nov 2026: "Collapse the top-level UI navigation into the 5 Master Pages from our
   specification (Macro Context, Funnel/Screener, Single-Stock Workbench, Execution Sentinel, and Research Lab/Audit) while preserving
   all 13 existing sub-screens inside them so nothing is lost"). Spec section 14 screens 1-5, in plain words. Every one of the 13
   screens is one click away as a sub-tab of its page and keeps its own hash route; the classic look keeps NAV_GROUPS above.
   Styles: nav-clean.css (sn- prefix). */
export interface NavPage { key: string; label: string; means: string; subs: [label: string, key: string][] }
export const PAGES: readonly NavPage[] = [
  { key: "market", label: "Market", means: "Macro and flow context: where the market is and where money is moving (spec screen 1)", subs: [["Market", "market"], ["Today", "today"], ["Map", "map"], ["Radar", "radar"], ["Flow", "flow"]] },
  { key: "funnel", label: "Funnel", means: "Tonight's read, the graded funnel and the screeners (spec screen 2)", subs: [["Tonight’s read", "read"], ["Desk", "desk"], ["Tonight", "tonight"], ["Command", "command"], ["Setups", "setups"], ["EP", "ep"], ["IPO", "ipo"]] },
  { key: "stock", label: "Stock", means: "The single-stock workbench and the pre-open check (spec screen 3)", subs: [["Workbench", "stock"]] },
  { key: "trade", label: "Trade", means: "Live execution and what you hold (spec screen 4)", subs: [["Holdings", "holdings"], ["Your trades", "journal"]] },
  { key: "proof", label: "Proof", means: "The research lab and the forward-paper judge (spec screen 5)", subs: [["Lab", "lab"], ["Forward paper", "paper"]] },
];
/** the page a route belongs to (Record and Compare are doors inside LAB) */
const cleanAlias = (route: string) => NAV_ALIAS[route] ?? (route === "matrix" ? "lab" : route);   // #compare renders tab "matrix": a LAB door, like #record
export const pageOf = (route: string): NavPage => { const r = cleanAlias(route); return PAGES.find((p) => p.subs.some(([, k]) => k === r)) ?? PAGES[1]!; };

/* design v3 preview (16 Nov 2026): the five steps (#step/1..5) and the picture gallery (#viz) are a preview, not the default. The masthead
   keeps its five pages in their order and adds one last item, "Preview: new design" (#step/1). On a step screen or the gallery no page is
   current, the preview link is, and the sub-tab row is not drawn (the step bar takes its place). */
export const STEP_ROUTES: ReadonlySet<string> = new Set(["step", "viz"]);
function CleanMasthead({ current, onNav, dark, day, own, dateTitle }: { current: string; onNav: (tab: string) => void; dark: boolean; day: string | null; own: boolean; dateTitle: string }) {
  const cur = cleanAlias(current), onSteps = STEP_ROUTES.has(cur), page = pageOf(cur);
  const ref = useRef<HTMLElement>(null);
  /* the current sub-tab scrolled into view inside its strip when the strip scrolls; the page never scrolls sideways */
  useEffect(() => {
    const el = ref.current?.querySelector<HTMLElement>(".sn-tab[aria-current]"), sc = ref.current?.querySelector<HTMLElement>(".sn-subnav"); if (!el || !sc || sc.scrollWidth <= sc.clientWidth) return;
    const a = el.getBoundingClientRect(), b = sc.getBoundingClientRect();
    sc.scrollLeft += a.left - b.left - (sc.clientWidth - a.width) / 2;
  }, [cur]);
  const go = (k: string) => (e: MouseEvent) => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return; e.preventDefault(); onNav(k); };
  const look = useLook();
  /* 15 Nov 2026: the pill names both dates, prices and the nightly run, from data_dates.json; the old single date only while it loads or is missing */
  const dd = useDataDates(), pill = dd ? mastPill(dd) : null;
  return (
    <header className="sn-mast" ref={ref} data-look-shell="clean" data-page={onSteps ? "steps" : page.key}>
      <div className="sn-in">
        <div className="sn-brand"><i className="sn-mark brand" aria-hidden="true" /><span>SatMaps</span></div>
        <nav className="sn-nav sn-pages" aria-label="Pages" {...hooks("G-NAV")}>
          {PAGES.map((p, i) => <a key={p.key} href={`#${p.subs[0]![1]}`} className={`sn-page${!onSteps && p.key === page.key ? " is-on" : ""}`} aria-current={!onSteps && p.key === page.key ? "true" : undefined} data-page={p.key} title={p.means} onClick={go(p.subs[0]![1])}><span className="sn-pn" aria-hidden="true">{i + 1}</span>{p.label}</a>)}
        </nav>
        <a href="#step/1" className={`sn-preview${onSteps ? " is-on" : ""}`} aria-current={onSteps ? "true" : undefined} data-page="steps" data-el="G-PREVIEW" title="A preview of the new design: the evening in five steps. Not the default yet.">Preview: new design</a>
        {pill ? <span className="sn-date" {...hooks("G-DATE")} data-prices={dd!.prices} data-nightly={dd!.nightly ?? ""} title={pill.title}>{pill.text.split(" · ").map((t, i) => <span key={t}>{i > 0 && <span className="sn-dsep"> · </span>}<span className="sn-dp">{t}</span></span>)}</span>
          : <span className="sn-date" {...hooks("G-DATE")} data-own={own ? "1" : undefined} title={dateTitle}>{day ? <>{day}{own ? null : <span className="sn-eod"> · end of day</span>}</> : "date unknown"}</span>}
        <div className="sn-tools">
          <div className="sn-look" role="group" aria-label="Look" {...hooks("G-LOOK")}>
            {(["clean", "classic"] as const).map((v) => <button key={v} type="button" aria-pressed={look === v} className={look === v ? "is-on" : ""} onClick={() => switchLook(v)}>{v === "clean" ? "Clean" : "Classic"}</button>)}
          </div>
          <button type="button" className="sn-theme" aria-pressed={dark} aria-label={dark ? "Switch to the light theme" : "Switch to the dark theme"} title={dark ? "Switch to the light theme" : "Switch to the dark theme"} onClick={toggleTheme}><svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><circle cx="8" cy="8" r="6.25" fill="none" stroke="currentColor" strokeWidth="1.5" /><path d={dark ? "M8 1.75a6.25 6.25 0 0 0 0 12.5z" : "M8 1.75a6.25 6.25 0 0 1 0 12.5z"} fill="currentColor" /></svg></button>
        </div>
      </div>
      {onSteps ? null : <div className="sn-sub">
        <nav className="sn-subnav" aria-label={`${page.label} screens`} data-page={page.key}>
          {page.subs.map(([l, k]) => <a key={k} href={`#${k}`} className={`sn-tab${k === cur ? " is-on" : ""}`} aria-current={k === cur ? "page" : undefined} data-nav={k} onClick={go(k)}>{l}</a>)}
        </nav>
      </div>}
    </header>
  );
}
