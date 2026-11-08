/* Routes: TONIGHT (default landing) plus every original screen as a first-class tab. The URL hash is the route; there are no redirects (the 12-to-5 merge was reverted on the owner's order, 2026-11-01).
   #tonight, #holdings (TONIGHT step 4), #market, #today, #map, #radar, #command, #flow, #ep, #ipo, #setups, #lab, and the LAB doors #record and #compare. */
export type TabKey = "desk" | "tonight" | "holdings" | "command" | "radar" | "lab" | "today" | "market" | "map" | "ipo" | "ep" | "flow" | "setups" | "record" | "matrix";

export const REDIRECT: Readonly<Record<string, string>> = {};
export const ROUTE: Readonly<Record<string, TabKey>> = {
  desk: "desk", tonight: "tonight", holdings: "holdings", command: "command", radar: "radar", lab: "lab", today: "today", market: "market", map: "map", ipo: "ipo", ep: "ep", flow: "flow", setups: "setups",
  record: "record", compare: "matrix", matrix: "matrix",
};
/* "#command" opens COMMAND; "#compare" opens the compare matrix; an unknown or empty hash lands on TONIGHT */
/* UX overhaul v2 step 2: an unknown or empty hash lands on DESK (the state-driven home). TONIGHT stays reachable at #tonight. */
export function resolveRoute(name: string): { to: string; tab: TabKey } { return ROUTE[name] ? { to: name === "matrix" ? "compare" : name, tab: ROUTE[name]! } : { to: "desk", tab: "desk" }; }
