/* SEBI lock-in windows for a new listing, from the days since listing (calendar days, listing date vs the data session). Layman words, hover explains the rule.
   Anchor investors: half of their shares unlock after 30 days, the rest after 90 days. Pre-IPO holders (PE / VC / early investors): their lock-in ends around day 180.
   Clean window: days 15 to 75 and 95 to 150. Anchor unlock watch: days 25 to 35 and 85 to 95 (takes priority where it overlaps a clean window). Pre-IPO lock-in cliff: days 160 to 195. */
export type LockKey = "clean" | "anchor" | "cliff";
export interface LockInfo { key: LockKey; word: string; tip: string; days: number }
export const daysSince = (listed: string, session: string) => Math.round((Date.parse(session + "T00:00:00Z") - Date.parse(listed + "T00:00:00Z")) / 86400000);

export function lockWindow(days: number): LockInfo | null {
  const d = days;
  if (d >= 160 && d <= 195) return { key: "cliff", days: d, word: "Pre-IPO lock-in cliff", tip: `Day ${d} since listing. Shares held by pre-IPO investors (private equity, venture funds, early holders) come out of SEBI lock-in around day 180. A large block can reach the market, so heavy selling is possible in this window.` };
  if ((d >= 25 && d <= 35) || (d >= 85 && d <= 95)) return { key: "anchor", days: d, word: "Anchor unlock watch", tip: `Day ${d} since listing. SEBI frees half of the anchor investors' shares after 30 days and the rest after 90 days. Selling by anchors can add supply around those days: watch volume before buying.` };
  if ((d >= 15 && d <= 75) || (d >= 95 && d <= 150)) return { key: "clean", days: d, word: "Clean window", tip: `Day ${d} since listing. No SEBI lock-in expiry is due now (anchor unlocks are near day 30 and day 90, pre-IPO holders near day 180), so no known block of locked shares is about to come to market.` };
  return null;
}

export function LockChip({ listed, session, kind }: { listed: string; session: string; kind?: string }) {
  if (kind && kind !== "ipo") return null;
  const L = lockWindow(daysSince(listed, session)); if (!L || L.key === "clean") return null;
  return <span className={"ipl-chip is-" + L.key} title={L.tip}>{L.key === "anchor" ? "◷ " : "▼ "}{L.word}</span>;
}
