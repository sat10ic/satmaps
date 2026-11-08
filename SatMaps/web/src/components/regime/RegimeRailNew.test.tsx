import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { RegimeRail } from "./RegimeRailNew";

describe("market and legacy dip-buy states", () => {
  it("labels an unavailable router separately from the W3 rail", () => {
    const html = renderToStaticMarkup(<RegimeRail />);
    expect(html).toContain("Market state not read");
    expect(html).toContain("Legacy W3 dip-buy");
  });
});
