// Blue law (UX v2 section 2.3): data blue only inside [data-act="1"]; chrome blue only on the brand block, the active-nav underline and the TONIGHT current-step marker.
// This test greps every css / ts / tsx file under src for a blue token and fails for any use outside the allow-list.
import { describe, expect, it } from "vitest";

// node modules are imported through variables so TypeScript does not need @types/node (same trick as contrast.test.ts)
const nodeFs = "node:fs", nodeUrl = "node:url", nodePath = "node:path";
const { readdirSync, readFileSync, statSync } = (await import(/* @vite-ignore */ nodeFs)) as { readdirSync: (p: string) => string[]; readFileSync: (p: string, enc: "utf8") => string; statSync: (p: string) => { isDirectory(): boolean } };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const { join, relative, sep } = (await import(/* @vite-ignore */ nodePath)) as { join: (...a: string[]) => string; relative: (a: string, b: string) => string; sep: string };

const SRC = fileURLToPath(new URL("..", import.meta.url));
const BLUE_VAR = /var\(\s*--(?:signal|signal-hover|signal-tint|on-signal|sky-ink|sky-tint|blue|blue-fill|accent|accent-strong|accent-subtle|accent-foreground|shadow-signal)\b/g;
const BLUE_HEX = /#1f3bff|#5a78ff|#4d6bff|rgba?\(\s*31\s*[ ,]\s*59\s*[ ,]\s*255/gi;

/* The only files that may name a blue token. tokens.css defines them; chrome.css and act.css are the two sanctioned uses; the tests mention them in strings. */
const ALLOW = new Set(["theme/tokens.css", "theme/chrome.css", "theme/act.css", "theme/contrast.test.ts", "theme/bluelaw.test.ts"]);
const CHROME_SELECTORS = [".sm-root .sm-brand", ".satmaps-app .brand", ".sm-root .sm-brand .sm-wordmark", ".sm-root .sm-nav a.is-selected", ".sm-root .sm-nav a.is-selected:hover", ".tn-mark.is-current"];

function walk(dir: string, out: string[] = []): string[] {
  for (const n of readdirSync(dir)) { const p = join(dir, n); if (statSync(p).isDirectory()) walk(p, out); else if (/\.(css|ts|tsx)$/.test(n)) out.push(p); }
  return out;
}
const strip = (s: string) => s.replace(/\/\*[\s\S]*?\*\//g, "");
const rel = (p: string) => relative(SRC, p).split(sep).join("/");

describe("blue law", () => {
  const files = walk(SRC);

  it("no blue token is used outside the allow-list", () => {
    const bad: string[] = [];
    for (const f of files) {
      const r = rel(f); if (ALLOW.has(r)) continue;
      const text = strip(readFileSync(f, "utf8"));
      const hits = [...(text.match(BLUE_VAR) ?? []), ...(text.match(BLUE_HEX) ?? [])];
      if (hits.length) bad.push(`${r}: ${hits.length} (${[...new Set(hits)].join(", ")})`);
    }
    expect(bad).toEqual([]);
  }, 60_000);

  it("every blue rule in act.css sits under [data-act=\"1\"]", () => {
    const css = strip(readFileSync(join(SRC, "theme/act.css"), "utf8"));
    const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)];
    expect(rules.length).toBeGreaterThan(0);
    const bad = rules.filter(([, sel, body]) => /var\(\s*--(?:signal|on-signal|shadow-signal)/.test(body!) && !sel!.split(",").every((s) => s.includes('[data-act="1"]'))).map(([, sel]) => sel!.trim());
    expect(bad).toEqual([]);
  });

  it("chrome.css names blue only for the brand block, the active-nav underline and the TONIGHT current-step marker", () => {
    const css = strip(readFileSync(join(SRC, "theme/chrome.css"), "utf8"));
    const used = new Set<string>();
    for (const [, sel, body] of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) if (/var\(\s*--(?:signal|on-signal)/.test(body!)) sel!.split(",").forEach((s) => used.add(s.trim()));
    expect(used.size).toBeGreaterThan(0);
    expect([...used].filter((s) => !CHROME_SELECTORS.includes(s))).toEqual([]);
  });

  it("the focus ring is ink (tokens.css), not blue", () => {
    const tokens = readFileSync(join(SRC, "theme/tokens.css"), "utf8");
    const ring = tokens.match(/html:root :focus-visible\s*\{([^}]*)\}/)?.[1] ?? "";
    expect(ring).toMatch(/--focus-ring/);
    expect(tokens).toMatch(/--focus-ring:\s*var\(--text\)/);
    expect(readFileSync(join(SRC, "theme/skin.css"), "utf8")).not.toMatch(/:focus-visible\s*\{\s*outline:\s*3px solid var\(--(signal|blue)/);
  });
});
