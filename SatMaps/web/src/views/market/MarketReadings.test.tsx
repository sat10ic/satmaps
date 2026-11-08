import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { sensor, StockBehaviour, MarketGauges } from "./MarketReadings";

describe("MARKET behaviour readings", () => {
  it("does not infer parked sensors from correlation or Hurst", () => {
    const docs = [{ correlation: { mean_pairwise_20d: { value: .21 } }, trend_tests: { hurst_H: { value: .499 } } }];
    const html = renderToStaticMarkup(<StockBehaviour docs={docs} />);
    expect(html.match(/not computed nightly yet/g)).toHaveLength(3);
    expect(html).not.toContain('role="img"');
  });
  it("keeps zero and false while skipping null wrapped readings", () => {
    expect(sensor([{ pc1_share: { value: null } }, { nested: { pc1_share: { value: 0 } } }], ["pc1_share"])).toBe(0);
    expect(sensor([{ stop_trust: { value: false } }], ["stop_trust"])).toBe(false);
    const html = renderToStaticMarkup(<StockBehaviour docs={[{ pc1_share: .314, cond_vol: 1.42, cond_vol_pctile_1y: 48, stop_trust: true }]} />);
    expect(html).toContain("Stops are reliable today");
    expect(html).toContain("68.6%");
    expect(html).toContain("48%");
    expect(html).not.toContain("not computed nightly yet");
  });
  it("keeps all nine gauges and labels the single cash observation", () => {
    const ms = { router: { state: { value: "EXPANDING" } }, vix: { close: { value: 17.47 }, pctile_1y: { value: 81 } }, trend_tests: { hurst_H: { value: .499 } } };
    const html = renderToStaticMarkup(<MarketGauges ms={ms} />);
    expect(html.match(/class="mk-band"/g)).toHaveLength(9);
    expect(html).toContain("today only (1 session)");
    expect(html).toContain("17.5");
    expect(html).toContain("near random");
  });
});
