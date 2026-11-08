// WCAG 2.x contrast for the token pairs named in UX_SPEC_V2 §2.2 and finding F3.
// Reads tokens.css itself, so a changed token value is what gets tested.
import { describe, expect, it } from "vitest";

// Vitest disables CSS imports (?raw returns ""), so read tokens.css from disk. The module names are
// variables so TypeScript does not need @types/node, which this project does not install.
const nodeFs = "node:fs";
const nodeUrl = "node:url";
const { readFileSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (p: string, enc: "utf8") => string };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const tokensCss = readFileSync(fileURLToPath(new URL("./tokens.css", import.meta.url)), "utf8");

type Tokens = Record<string, string>;

function declarations(block: string): Tokens {
  const out: Tokens = {};
  for (const m of block.matchAll(/--([a-z0-9-]+)\s*:\s*([^;]+);/gi)) out[m[1]!] = m[2]!.trim();
  return out;
}

/** Body of the first rule whose selector text is `selector` followed by " {" (or "{"). */
function ruleBody(css: string, selector: string): string {
  const start = css.indexOf(selector);
  if (start < 0) throw new Error(`selector not found: ${selector}`);
  const open = css.indexOf("{", start);
  const close = css.indexOf("}", open);
  return css.slice(open + 1, close);
}

const light: Tokens = declarations(ruleBody(tokensCss, ":root {"));
const darkAttr: Tokens = { ...light, ...declarations(ruleBody(tokensCss, ':root[data-theme="dark"] {')) };
const darkMedia: Tokens = { ...light, ...declarations(ruleBody(tokensCss, ':root:not([data-theme="light"]) {')) };

function hex(v: string | undefined, name: string): string {
  if (!v || !/^#[0-9a-f]{6}$/i.test(v)) throw new Error(`token --${name} is not a 6-digit hex: ${v}`);
  return v;
}

function luminance(color: string): number {
  const channels = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16) / 255);
  const [r, g, b] = channels.map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const la = luminance(a);
  const lb = luminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

const ratio = (theme: Tokens, fg: string, bg: string) =>
  contrast(hex(theme[fg], fg), hex(theme[bg], bg));

describe("token source", () => {
  it("dark signal is #5a78ff in both dark blocks (attribute and media query)", () => {
    expect(darkAttr["signal"]).toBe("#5a78ff");
    expect(darkMedia["signal"]).toBe("#5a78ff");
  });
  it("the two dark blocks agree on every colour token they both define", () => {
    for (const name of Object.keys(darkAttr)) {
      if (!/^#/.test(darkAttr[name]!) || !/^#/.test(darkMedia[name] ?? "")) continue;
      expect(darkMedia[name], name).toBe(darkAttr[name]);
    }
  });
  it("ink-dim is #8e887c light and #6b6558 dark", () => {
    expect(light["ink-dim"]).toBe("#8e887c");
    expect(darkAttr["ink-dim"]).toBe("#6b6558");
    expect(darkMedia["ink-dim"]).toBe("#6b6558");
  });
  it("answer size token is 20px with 1.3 line height and weight 600", () => {
    expect(light["fs-answer"]).toBe("20px");
    expect(light["lh-answer"]).toBe("1.3");
    expect(light["fw-answer"]).toBe("600");
  });
  it("existing type scale is untouched", () => {
    expect(light["fs-display"]).toBe("28px");
    expect(light["fs-head"]).toBe("18px");
    expect(light["fs-body"]).toBe("14px");
    expect(light["fs-meta"]).toBe("12px");
    expect(light["fs-floor"]).toBe("11px");
  });
  it("halftone is a 4 px tile and hatch is a 45 deg, 1 px at 5 px pattern", () => {
    expect(light["tex-halftone-size"]).toBe("4px 4px");
    expect(light["tex-hatch"]).toContain("45deg");
    expect(light["tex-hatch"]).toContain("1px 5px");
  });
  it("the overlay shadow token still exists", () => {
    expect(light["shadow-overlay"]).toBe("6px 6px 0 var(--text)");
  });
});

describe("§2.2 light theme", () => {
  it("body text AA: ink on page and card", () => {
    expect(ratio(light, "text", "page")).toBeGreaterThanOrEqual(4.5);
    expect(ratio(light, "text", "card")).toBeGreaterThanOrEqual(4.5);
  });
  it("secondary and muted text AA on card and sunken", () => {
    expect(ratio(light, "text-2", "card")).toBeGreaterThanOrEqual(4.5);
    expect(ratio(light, "text-muted", "card")).toBeGreaterThanOrEqual(4.5);
    expect(ratio(light, "text-muted", "sunken")).toBeGreaterThanOrEqual(4.5);
  });
  it("card text on the ink flag is AA", () => {
    expect(ratio(light, "card", "text")).toBeGreaterThanOrEqual(4.5);
  });
  it("signal on card is AA for links and selected text", () => {
    expect(ratio(light, "signal", "card")).toBeGreaterThanOrEqual(4.5);
  });
  it("ink-dim focus-dimmed text is 3.46:1 on card, at least 3:1 (and the F4 bar of 3.3:1)", () => {
    const r = ratio(light, "ink-dim", "card");
    expect(r).toBeCloseTo(3.46, 1);
    expect(r).toBeGreaterThanOrEqual(3);
    expect(r).toBeGreaterThanOrEqual(3.3);
  });
  it("grey-4 is 2.44:1 on card, so it is never text (documents §2.2)", () => {
    expect(ratio(light, "grey-4", "card")).toBeCloseTo(2.44, 1);
    expect(ratio(light, "grey-4", "card")).toBeLessThan(4.5);
  });
});

describe("§2.2 and F3 dark theme", () => {
  for (const [label, theme] of [["attribute block", darkAttr], ["media query block", darkMedia]] as const) {
    describe(label, () => {
      it("body text AA: ink on card and page", () => {
        expect(ratio(theme, "text", "card")).toBeGreaterThanOrEqual(4.5);
        expect(ratio(theme, "text", "page")).toBeGreaterThanOrEqual(4.5);
      });
      it("muted text on card is AA, and text-2 is 7.22:1 on the lit/ACT row tint (F3 fix)", () => {
        expect(ratio(theme, "text-muted", "card")).toBeGreaterThanOrEqual(4.5);
        expect(ratio(theme, "text-2", "signal-tint")).toBeCloseTo(7.22, 1);
        expect(ratio(theme, "text-2", "signal-tint")).toBeGreaterThanOrEqual(4.5);
      });
      it("muted text on the signal tint fails AA at 3.98:1, which is why lit rows use text-2 (F3)", () => {
        expect(ratio(theme, "text-muted", "signal-tint")).toBeCloseTo(3.98, 1);
        expect(ratio(theme, "text-muted", "signal-tint")).toBeLessThan(4.5);
      });
      it("signal is 5.12:1 on card, and ink on signal is 4.96:1 (F3 fix)", () => {
        expect(ratio(theme, "signal", "card")).toBeCloseTo(5.12, 1);
        expect(ratio(theme, "signal", "card")).toBeGreaterThanOrEqual(4.5);
        expect(ratio(theme, "on-signal", "signal")).toBeCloseTo(4.96, 1);
        expect(ratio(theme, "on-signal", "signal")).toBeGreaterThanOrEqual(4.5);
      });
      it("ink-dim focus-dimmed text is 3.33:1 on card, at least 3:1 (and the F4 bar of 3.3:1)", () => {
        const r = ratio(theme, "ink-dim", "card");
        expect(r).toBeCloseTo(3.33, 1);
        expect(r).toBeGreaterThanOrEqual(3);
        expect(r).toBeGreaterThanOrEqual(3.3);
      });
    });
  }
});
