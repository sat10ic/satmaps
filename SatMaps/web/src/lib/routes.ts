/* Routes: TONIGHT (default landing) plus every original screen as a first-class tab. The URL hash is the route; there are no redirects (the 12-to-5 merge was reverted on the owner's order, 2026-11-01).
   #tonight, #holdings (TONIGHT step 4), #market, #today, #map, #radar, #command, #flow, #ep, #ipo, #setups, #lab, and the LAB doors #record and #compare. */
export type TabKey = "desk" | "tonight" | "holdings" | "command" | "radar" | "lab" | "today" | "market" | "map" | "ipo" | "ep" | "flow" | "setups" | "record" | "matrix" | "read" | "stock" | "paper" | "step" | "viz" | "journal";

export const REDIRECT: Readonly<Record<string, string>> = {};
export const ROUTE: Readonly<Record<string, TabKey>> = {
  desk: "desk", tonight: "tonight", holdings: "holdings", command: "command", radar: "radar", lab: "lab", today: "today", market: "market", map: "map", ipo: "ipo", ep: "ep", flow: "flow", setups: "setups",
  record: "record", compare: "matrix", matrix: "matrix",
  read: "read", stock: "stock", paper: "paper",   // clean look only (five-page shell, 15 Nov 2026): Tonight's read, the stock workbench, forward paper
  step: "step", viz: "viz",   // clean look only (design v3, 16 Nov 2026): the five steps (#step/1..5, #step/4/<SYM>; a preview, not the landing) and the picture gallery
  journal: "journal",   // clean look only (23 Nov 2026): Trade › Your trades, your trades against your plan (#journal, #journal/sample)
};
/** the clean look's own screens; the classic look has no door to them and lands on DESK instead (App.tsx) */
export const CLEAN_ONLY: ReadonlySet<TabKey> = new Set<TabKey>(["read", "stock", "paper", "step", "viz", "journal"]);
/* "#command" opens COMMAND; "#compare" opens the compare matrix; an unknown or empty hash lands on TONIGHT */
/* UX overhaul v2 step 2: an unknown or empty hash lands on DESK (the state-driven home). TONIGHT stays reachable at #tonight. */
export function resolveRoute(name: string): { to: string; tab: TabKey } { return ROUTE[name] ? { to: name === "matrix" ? "compare" : name, tab: ROUTE[name]! } : { to: "desk", tab: "desk" }; }
