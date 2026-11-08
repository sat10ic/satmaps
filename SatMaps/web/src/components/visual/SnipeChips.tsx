import { plain } from "@/lib/plain";
/* Snipe flag chips (layman words). Each chip renders only when its field exists in the snipes payload, so an older setups.json degrades silently.
   supplyWall -> "Supply < 1R overhead", timeStopAboveSupply -> "Day-3 target sits above supply", gaveItBack -> "Gave back a recent jump",
   trigger.status RECLAIMED -> "Buy now: reclaim bar" / WAIT_RECLAIM -> "Wait: buy above ₹X". Shape and word carry the meaning, not hue. */
import type { SnipeFlags } from "@/lib/snipes";
import "./snipechips.css";

const px = (v: number | null | undefined) => (v == null ? "" : v >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : v.toFixed(1));
export function snipeChips(f: SnipeFlags, status?: string): { key: string; text: string; tip: string; tone: "go" | "wait" | "warn" }[] {
  const out: { key: string; text: string; tip: string; tone: "go" | "wait" | "warn" }[] = [];
  const t = f.trigger;
  /* "Buy now" exists only when the engine says ACT (a flush day with 0 buyable names must never show it): any other status, or none given, drops the chip */
  if (t?.status === "RECLAIMED") { if (status === "ACT") out.push({ key: "trg", text: plain("RECLAIMED").body, tip: t.why ?? "Today's bar reclaimed the level: the buy condition is met.", tone: "go" }); }
  else if (t?.status === "WAIT_RECLAIM") out.push({ key: "trg", text: plain("WAIT_RECLAIM").body, tip: t.why ?? (t.price != null ? `Trigger set above ₹${px(t.price)}: ${t.why ?? ""}` : "No reclaim bar yet: wait for a close above the trigger."), tone: "wait" });
  if (f.supplyWall) out.push({ key: "sw", text: "Little room before sellers", tip: "The first supply zone is less than one R above entry: there is little room before sellers show up.", tone: "warn" });
  if (f.timeStopAboveSupply) out.push({ key: "ts", text: plain("timeStopAboveSupply").body, tip: "The day-3 +0.5R hurdle is above the first supply level, so the trade must punch through supply to pass its time stop.", tone: "warn" });
  if (f.gaveItBack) out.push({ key: "gb", text: "Gave back a recent jump", tip: "This stock jumped on news in the last 40 sessions and gave all of it back (see the EP screen).", tone: "warn" });
  return out;
}
export function SnipeChips({ f, compact, status }: { f: SnipeFlags; compact?: boolean; status?: string }) {
  const L = snipeChips(f, status); if (!L.length) return null;
  /* compact (COMMAND action cell): one chip on the face, the rest only in its hover, so the cell never wraps to a second line */
  if (compact) {
    const [first, ...rest] = L; const c = first!;
    const tip = [c.tip, ...rest.map((r) => `${r.text}: ${r.tip}`)].join(" · ");
    return <span className="sn-chips is-compact"><span className={"sn-chip is-" + c.tone} title={tip}>{c.tone === "go" ? "▶ " : c.tone === "wait" ? "◷ " : "⚠ "}{c.text}</span></span>;
  }
  return <span className={"sn-chips" + (compact ? " is-compact" : "")}>{L.map((c) => <span key={c.key} className={"sn-chip is-" + c.tone} title={c.tip}>{c.tone === "go" ? "▶ " : c.tone === "wait" ? "◷ " : "⚠ "}{c.text}</span>)}</span>;
}
