/* The step-screen glossary (design v3 section 5) and the workshop-word check on what Steps 1-5 render from tonight's payloads. */
import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { GLOSSARY, plain, workshopIn, wordCount } from "./words";
import { heldFrom } from "./status";
import * as M from "./model";
import { Step1, Step2, Step3, Step4, Step5 } from "./StepsScreen";
import { paperGroups } from "@/views/read/PaperStrip";
import { paperFinished } from "./data";

const nodeFs = "node:fs", nodeUrl = "node:url";
const { readFileSync, existsSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (p: string, enc: "utf8") => string; existsSync: (p: string) => boolean };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const at = (f: string) => fileURLToPath(new URL(`../../../public/data/${f}`, import.meta.url));
const j = (f: string) => (existsSync(at(f)) ? JSON.parse(readFileSync(at(f), "utf8")) : null);

describe("glossary", () => {
  it("is exactly section 5 of the design", () => {
    expect(GLOSSARY.map(([w, s]) => `${w} => ${s}`)).toEqual([
      "playbook => kind of setup", "pooled, all markets => all market conditions together", "liquid stock => actively traded stock",
      "breadth, % above 50-day => stocks in an uptrend, out of 100", "normal day, ADR => its usual daily move", "per ₹1 risked, R => rupees made per Rs 100 risked",
      "footprint, accumulation => signs of steady buying", "surge (Reactor) => unusually busy today", "beats random only => better than picking at random, but has not made money",
      "stop => exit price if wrong", "trigger => buy-above price"]);
  });
  it("finds every workshop word and passes plain text", () => {
    for (const w of ["a playbook", "pooled", "liquid stocks", "breadth", "−0.27 per ₹1 risked", "a 2.5R move", "footprint", "a surge", "the trigger", "Beats random only"]) expect(workshopIn(w).length).toBeGreaterThan(0);
    expect(workshopIn("Risk ₹956 to aim for ₹2,870. Buy at the next open; exit price if wrong ₹154.54.")).toEqual([]);
    expect(plain("1.2 normal days under its 20-session high")).toBe("1.2 usual daily moves under its 20-day high");
    expect(wordCount("₹956 to aim 2,870 for")).toBe(3);
  });
});

/* render each step on the real payloads (no effects in this environment: the price lines stay empty, everything else is drawn) */
const P = j("poly_read.json");
const D = P ? { P, ax: j("stock_axes.json"), cm: j("cloud_market.json"), cg: j("cloud_groups.json"), mv: j("cloud_movers.json"), F: j("findings.json"), board: j("asym_board.json"), dd: j("data_dates.json"), os: j("outcome_shapes.json"), gh: j("group_history.json"), buyers: j("cloud_buyers.json"), tr: j("track_record.json"), mom: j("paper_portfolio_momentum.json"), audit: j("slow_rule_audit.json"), tax: j("slow_rule_after_tax.json"), held: heldFrom(j("positions_copilot.json")),
  paper: paperGroups(Object.fromEntries(["paper_ledger.json", "paper_ledger_asym.json", "paper_ledger_who.json", "paper_ledger_wave.json"].map((f) => [f, j(f)]))), paperFinished: paperFinished(Object.fromEntries(["paper_ledger.json", "paper_ledger_asym.json", "paper_ledger_who.json", "paper_ledger_wave.json"].map((f) => [f, j(f)]))) } : null;
const text = (html: string) => html.replace(/<details class="st-maths"[\s\S]*?<\/details>/g, " ").replace(/<(style|script)[\s\S]*?<\/\1>/g, " ").replace(/<[^>]+>/g, " ").replace(/&[a-z#0-9]+;/gi, " ").replace(/\s+/g, " ");
const altText = (html: string) => [...html.matchAll(/aria-label="([^"]*)"/g)].map((m) => m[1]).join(" ");

describe.skipIf(!D)("step screens on tonight's payloads", () => {
  const pages: [string, string][] = D ? [["1", renderToStaticMarkup(<Step1 D={D} />)], ["2", renderToStaticMarkup(<Step2 D={D} />)], ["3", renderToStaticMarkup(<Step3 D={D} />)], ["4", renderToStaticMarkup(<Step4 D={D} sym={null} />)], ["5", renderToStaticMarkup(<Step5 D={D} />)]] : [];
  it.each(pages)("step %s: no workshop word in the rendered text or the text alternatives (the maths expand excepted)", (_, html) => {
    expect(workshopIn(text(html))).toEqual([]); expect(workshopIn(altText(html))).toEqual([]);
  });
  it("step 3: one status per listed stock and the list order from the payload", () => {
    const html = pages[2]![1]; const C = M.candidates(D!.P, D!.held), S = M.eightOf(M.scoreFive(C.list, D!.ax, D!.buyers));
    const syms = [...html.matchAll(/<li[^>]*data-sym="([^"]+)" data-status="([^"]+)"/g)].map((m) => [m[1], m[2]]);
    expect(syms.map((s) => s[0])).toEqual(S.eight.map((c) => c.sym));
    expect(new Set(syms.map((s) => s[0])).size).toBe(syms.length);
    for (const c of C.list) expect(c.desc.split(/\s+/).length <= 5).toBe(true);
  });
});
