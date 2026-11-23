import { it } from "vitest";
import { analyse, readWindow } from "./model";
import { sampleJournal } from "./sample";
const fs = await import("node:fs" as string) as any;
it("dbg", () => { for (const fx of ["leaking","late","onplan"] as const) {
  const j = sampleJournal(fx); const prices: any = {};
  for (const s of new Set(j.fills.map((f) => f.symbol))) { const p = `public/data/bars/${s}.json`; if (!fs.existsSync(p)) continue; const b = JSON.parse(fs.readFileSync(p, "utf8")); prices[s] = b.d.map((t: string, i: number) => ({ t, o: b.o[i], h: b.h[i], l: b.l[i], c: b.c[i] })); }
  const a = analyse(j, prices); const w = readWindow(a, "4w");
  console.log(fx, a.asOf, w.word, w.say, JSON.stringify(w.hero.map(h=>[h.kind,Math.round(h.rs)])), w.result);
  for (const t of a.trades) console.log(' ', t.symbol, t.firstDate, t.lastDate, t.open?'open':'', Math.round(t.result ?? t.mark ?? 0), t.how, 'gap', t.entry?.gap.toFixed(2), t.entry?.rs.toFixed(0), 'exit', t.exit?.d0, t.exit?.k, t.exit?.rs.toFixed(0), t.exit?.pending.toFixed(0), 'size', t.size?.vsPlan.toFixed(2), t.size?.vsRule.toFixed(2), t.size?.rs.toFixed(0), t.offPlan);
}});
