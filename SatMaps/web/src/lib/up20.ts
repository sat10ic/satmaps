/* groups.*.up20 (today_slice.json, nightly 2026-10-30): per session [date, stocksUpPct | null, n]. Pure helpers, no React.
   A null entry stays null (hatched in the view); a missing array returns null (calm state). Never invents a value. */
export type Up20 = [string, number | null, number | null][];

/* last n sessions as percentages, oldest first; null when the group has no breadth series at all */
export function up20Cells(up: Up20 | null | undefined, n: number): (number | null)[] | null {
  if (!up || up.length === 0) return null;
  return up.slice(-n).map((e) => (e[1] == null ? null : e[1]));
}

/* the session dates of the last n entries, aligned with up20Cells */
export function up20Dates(up: Up20 | null | undefined, n: number): string[] {
  return (up ?? []).slice(-n).map((e) => e[0]);
}

/* share of members up on one session, or null when that session is absent */
export function up20At(up: Up20 | null | undefined, date: string): number | null {
  const e = (up ?? []).find((x) => x[0] === date);
  return e ? e[1] ?? null : null;
}

/* cells aligned to a fixed list of dates (e.g. the radar history), null where the group has no entry for that date */
export function up20OnDates(up: Up20 | null | undefined, dates: string[]): (number | null)[] | null {
  if (!up || up.length === 0) return null;
  const m = new Map(up.map((e) => [e[0], e[1] ?? null] as const));
  return dates.map((d) => (m.has(d) ? m.get(d)! : null));
}
