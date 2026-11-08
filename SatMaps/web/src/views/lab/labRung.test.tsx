/* UX-P0: a FAILED rung says where the failure came from; paper n = 0 is not silently a live failure. */
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { RungChip } from "./LabScreen";

describe("LAB failed rung source", () => {
  it("prints the history-study source when the live paper has no fills", () => {
    expect(renderToStaticMarkup(<RungChip maturity="CONTRADICTED" source="history" />)).toContain("FAILED · history study");
  });
  it("prints the live source for a live contradiction", () => {
    expect(renderToStaticMarkup(<RungChip maturity="CONTRADICTED" source="live" />)).toContain("FAILED · live");
  });
  it("keeps the old word when no source is recorded", () => {
    const html = renderToStaticMarkup(<RungChip maturity="CONTRADICTED" />);
    expect(html).toContain("Failed");
    expect(html).not.toContain("FAILED ·");
  });
});
