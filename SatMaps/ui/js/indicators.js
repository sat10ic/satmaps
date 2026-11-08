/**
 * SatMaps Indicators Suite — the series the chart actually plots.
 *
 * Implements: AVWAP (anchored VWAP, HLC3 typical price) and EMA (10/20/50) from
 * either a number array or a candle array.
 *
 * NOT implemented here (comment corrected 2026-09-22, V1_MASTER §4.1 — the old
 * header claimed both and neither was true):
 *  - the ADR band (+/−1.5×ADR20 envelope) is DELETED. It was dead code
 *    (FEATURE_MATRIX F11) and its ADR-band wording is banned from the UI
 *    (guide §2.3). The live "ADR MAX" figure on the card is the builder's
 *    THRUST_ADRMAX_V1 range-expansion ceiling, published per row as `adrmax` —
 *    it is never a plotted line and never computed here.
 *  - ChopScore is not computed here. The builder publishes `chopscore` per row
 *    (the word meters read that field), and the chart HUD shows RMV + Burst only
 *    (chart_tv.js header corrected the same day).
 */

(function (window) {
  "use strict";

  const SatMapsIndicators = {
    /**
     * Anchored VWAP (AVWAP)
     * AVWAP_t = sum(TypicalPrice_i * Volume_i) / sum(Volume_i)
     * TypicalPrice = (High + Low + Close) / 3
     * @param {Array} candles - Array of [o, h, l, c, v]
     * @param {number} anchorIdx - Starting index for anchor (e.g. 0 for IPO, filing date for EP)
     * @returns {Array<number|null>} Series aligned with candles
     */
    calculateAVWAP(candles, anchorIdx) {
      if (!candles || !candles.length) return [];
      const safeAnchor = Math.max(0, Math.min(anchorIdx ?? 0, candles.length - 1));
      let cumVol = 0;
      let cumTypVol = 0;
      const series = [];

      for (let i = 0; i < candles.length; i++) {
        if (i < safeAnchor) {
          series.push(null);
          continue;
        }
        const [, h, l, c, v] = candles[i];
        const typPrice = (h + l + c) / 3.0;
        const vol = Number(v) || 0;
        cumVol += vol;
        cumTypVol += typPrice * vol;
        const vwap = cumVol > 0 ? cumTypVol / cumVol : typPrice;
        series.push(Math.round(vwap * 100) / 100);
      }
      return series;
    },

    /**
     * Relative Measured Volatility (RMV)
     * Ported from SatMaps/indicators/30_volatility/rmv.txt (Triyambak, 2026)
     * Quantifies volatility contraction (VCP coiling):
     * <= 10: Ultra-tight base coil
     * <= 15: Tight actionable setup zone
     * > 20: Loose / volatile
     */

    /**
     * Burst Power Score
     * Ported from SatMaps/indicators/10_momentum_rs/Burst Power.txt
     * Counts institutional explosive days (+5%, +10%, +19%+) over lookback
     */

    /**
     * Exponential Moving Average series
     * Accepts either a number array or a candle array ([o, h, l, c, v]).
     *
     * A MISSING close is a missing observation: that bar returns null and does
     * not move the average. It is never coerced to 0 (the old
     * close-or-zero fallback fabricated a price of ₹0 and dragged the EMA to it).
     *
     * Known limit (V1_MASTER §4.1): seeded from the first bar in the buffer, so a
     * ~40-bar series has not fully converged at the left edge. The fix is to ship
     * the EMA series from Python; until then the right-hand values are the ones
     * to read, and the dossier's own 10-EMA uses the full history.
     */
    calculateEMA(data, period) {
      if (!data || !data.length) return [];
      const getVal = (item) => {
        if (item === null || item === undefined) return null;
        if (typeof item === "number") return isFinite(item) ? item : null;
        const raw = item[3];
        if (raw === null || raw === undefined) return null;
        const c = Number(raw);
        return isFinite(c) ? c : null;
      };
      const k = 2.0 / (period + 1.0);
      let ema = null;
      const series = [];
      for (let i = 0; i < data.length; i++) {
        const val = getVal(data[i]);
        if (val === null) {
          series.push(null);
          continue;
        }
        ema = (ema === null) ? val : (val * k + ema * (1.0 - k));
        series.push(Math.round(ema * 100) / 100);
      }
      return series;
    }
  };

  window.SatMapsIndicators = SatMapsIndicators;
})(window);
