/* One status per stock (design v3, section 2): Nothing to do / Watch / Ready to buy tomorrow / Holding / Exit, decided by the
   engine's read (poly_read.json). The reason is always plain and at most 12 words.
   - Holding / Exit: only when the stock is in the holdings payload (positions_copilot.json positions[]); none on file today.
   - Ready to buy tomorrow: the row has a plan AND its kind of setup's record is "shown to make money" (tier class "money").
   - Watch: the record is "better than picking at random, but has not made money" (tier class "beats") and the row has a plan
     within the tested exit-price limit (plan.status "plan"; the engine writes "stop too wide: no plan" otherwise).
   - Nothing to do: everything else. */
export type Status = "Nothing to do" | "Watch" | "Ready to buy tomorrow" | "Holding" | "Exit";
export const STATUSES: readonly Status[] = ["Nothing to do", "Watch", "Ready to buy tomorrow", "Holding", "Exit"];
export interface StatusRow { sym: string; evidence: { tier_class: string }; plan: { status: string } }
export interface Held { sym: string; exit: boolean }
export interface StatusRead { status: Status; reason: string; tone: "teal" | "amber" | "grey" | "ink" }

/** holdings payload -> held stocks (any position row with a symbol; an exit decision when its action or state says exit / sell) */
export function heldFrom(j: unknown): Map<string, Held> {
  const m = new Map<string, Held>(); const ps = (j as { positions?: unknown[] } | null)?.positions;
  if (!Array.isArray(ps)) return m;
  for (const p of ps as Record<string, unknown>[]) {
    const sym = String(p.sym ?? p.symbol ?? p.s ?? "").toUpperCase(); if (!sym) continue;
    const d = (p.decision ?? {}) as Record<string, unknown>, act = `${d.action ?? ""} ${d.state ?? ""} ${p.action ?? ""}`;
    m.set(sym, { sym, exit: /\b(exit|sell)\b/i.test(act) });
  }
  return m;
}

/** anyMoney: whether any kind of setup in the engine's board is "made money" (poly_read board.matrix); when false, no row can be
    "Ready to buy tomorrow" whatever its own tier says (audit 16 Nov: the status can never claim more than the board) */
export function statusOf(r: StatusRow, held?: Map<string, Held>, anyMoney = true): StatusRead {
  const h = held?.get(r.sym);
  if (h) return h.exit ? { status: "Exit", reason: "You hold it and its exit rule says sell.", tone: "amber" } : { status: "Holding", reason: "You hold it; keep its exit price in place.", tone: "ink" };
  const t = r.evidence?.tier_class, plan = r.plan?.status === "plan";
  if (t === "money" && plan && anyMoney) return { status: "Ready to buy tomorrow", reason: "Its kind of setup has made money, and the plan fits.", tone: "teal" };
  if ((t === "beats" || t === "money") && plan) return { status: "Watch", reason: "Better than picking at random, but has not made money.", tone: "amber" };
  if ((t === "beats" || t === "money") && !plan) return { status: "Nothing to do", reason: "Exit price too far away; never tested that wide.", tone: "grey" };
  if (t === "not_tested") return { status: "Nothing to do", reason: "This kind of setup was never tested as a trade.", tone: "grey" };
  return { status: "Nothing to do", reason: "This kind of setup showed no advantage.", tone: "grey" };
}
