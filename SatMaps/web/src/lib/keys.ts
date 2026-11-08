/* Keyboard map (UX v2 section 2.5): one map, shown by ?. Pure resolution lives here so tests can pin it; the listener is in components/foundation/GlobalKeys.tsx. */

/* g + letter goes to a screen: t m d a r c w e i s l = TONIGHT MARKET TODAY MAP RADAR COMMAND FLOW EP IPO SETUPS LAB. h (HOLDINGS) is an addition: the mast has that door too. */
export const GO_KEYS: Readonly<Record<string, string>> = {
  t: "tonight", m: "market", d: "today", a: "map", r: "radar", c: "command", w: "flow", e: "ep", i: "ipo", s: "setups", l: "lab", h: "holdings",
};
export const resolveGo = (letter: string): string | null => (Object.hasOwn(GO_KEYS, letter.toLowerCase()) ? GO_KEYS[letter.toLowerCase()]! : null);

export const KEYMAP: readonly (readonly [string, string])[] = [
  ["j / k", "next / previous row"],
  ["Enter / Esc", "open / close the stock card or drawer"],
  ["p", "pin the row under the cursor (max 5, toast \"4 of 5\")"],
  ["n / N", "TONIGHT: next / previous step"],
  ["f", "focus: dim everything outside the current panel"],
  ["g then a letter", "go to a screen: t TONIGHT, m MARKET, d TODAY, a MAP, r RADAR, c COMMAND, w FLOW, e EP, i IPO, s SETUPS, l LAB, h HOLDINGS"],
  ["/", "find a name"],
  ["[ / ]", "earlier / later period"],
  ["1 to 7", "tab inside the card or hero"],
  ["?", "this map"],
];

/* True when a key press belongs to a text field or carries a modifier (the browser's own shortcuts must keep working). */
export function ignoreKey(e: { key: string; ctrlKey?: boolean; metaKey?: boolean; altKey?: boolean; target?: unknown }): boolean {
  if (e.ctrlKey || e.metaKey || e.altKey) return true;
  const t = e.target as { tagName?: string; isContentEditable?: boolean } | null | undefined;
  const tag = t?.tagName?.toUpperCase();
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || t?.isContentEditable === true;
}

/* g-prefix state machine: returns the next state and, when a screen was chosen, its route. The prefix expires after 1500 ms. */
export function stepGo(prefixAt: number | null, key: string, now: number): { prefixAt: number | null; go: string | null; consumed: boolean } {
  const live = prefixAt !== null && now - prefixAt <= 1500;
  if (live) { const to = resolveGo(key); return { prefixAt: null, go: to, consumed: to !== null || key === "Escape" }; }
  if (key === "g") return { prefixAt: now, go: null, consumed: true };
  return { prefixAt: null, go: null, consumed: false };
}
