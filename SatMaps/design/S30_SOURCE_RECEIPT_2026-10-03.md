# S-30 source suitability and redacted provider receipt

Attribution-ID: attr-satmaps-s30-source-receipt-20261003-001

## Source-use decision

DEC-064 remains binding. NSE MCP is permitted here only for informational research and replay. Its data is not admitted for operational entry/exit alerts. The adapter remains disabled by default; no licensed provider, credentials, redistribution right, or owner permission for operational use is assumed. No alert was enabled or sent.

The official NSE MCP page identifies the `cm-market` endpoint and says MCP data is for informational purposes, not commercial use; it also says output is not intended for real-time trading. See [NSE MCP](https://www.nseindia.com/nse-mcp). The page advertises a 1–3 minute delay, but that is not treated as a service guarantee.

## Read-only receipt

Retrieved 2026-10-03 by read-only MCP `initialize`, `tools/list`, `cm_get_data_status`, and exact-symbol `cm_get_stock_quote` requests to the documented `https://mcp.nseindia.in/cmmkt/mcp` endpoint. No credentials were supplied. The transport session identifier is intentionally omitted.

Server metadata: `cm-market-mcp` version `1.0.0`; negotiated protocol `2025-03-26`.

The initialize response said the server crawls a live-analysis API every 5 minutes and that data is stale outside its stated 09:15–15:30 IST, Monday–Friday market hours. This is server text, not an independently verified service guarantee.

The actual `tools/list` schema for exact-symbol quotes was:

```json
{
  "name": "cm_get_stock_quote",
  "description": "Get latest live quote for a specific NSE CM stock by exact symbol. Works for any segment (equity, SME, bonds, call auction). Returns full price data: LTP, open, high, low, change, % change, volume, 52w range, series, latestTimestamp.",
  "inputSchema": {
    "type": "object",
    "properties": {"symbol": {"type": "string", "description": "Exact NSE symbol"}},
    "required": ["symbol"],
    "additionalProperties": false
  }
}
```

The actual `cm_get_data_status` schema had no arguments (`inputSchema: {"type":"object","properties":{},"required":[],"additionalProperties":false}`). The inspected tool list exposed no intraday-candle or order-book tool. Tool descriptions reported 1-minute refresh for stock-list tools and 5-minute refresh for mover/status data; these are cache/crawl intervals, not exchange-observation latency guarantees.

Redacted status response (no user or credential fields were present):

```json
{
  "indices": {
    "gainers": {"available": true, "lastCrawled": "2026-10-03T18:08:16.578805482Z"},
    "loosers": {"available": true, "lastCrawled": "2026-10-03T18:08:17.142795453Z"}
  },
  "crawlIntervalMinutes": 5,
  "redisTtlMinutes": 15
}
```

Redacted exact-symbol quote response for `WELCORP` (no credentials or private identifiers were present):

```json
{
  "updatedAt": "2026-10-03T18:08:26.896751609Z",
  "stock": {
    "type": "CM", "symbol": "WELCORP", "series": "EQ",
    "openPrice": 2708.0, "highPrice": 2731.3, "lowPrice": 2539.2,
    "preClosePrice": 2717.0, "lastTradedPrice": 2580.1,
    "indicativeClosePrice": 0.0, "change": -136.9, "perChange": -5.04,
    "volume": 2309126, "value": 603.157565956,
    "fiftyTwoWeekHigh": 2900.0, "fiftyTwoWeekLow": 710.0,
    "perChange30d": 0.0, "latestTimestamp": "2026-10-01 16:00:28"
  }
}
```

The server cache time is later than the source's `latestTimestamp`; cache refresh does not prove a fresh market observation. `latestTimestamp` has no timezone, so no timezone or age is inferred. The response does not state a unit for `value`; the adapter must leave that field unavailable unless a verified unit is supplied. This is a dated source receipt, not evidence of current or continuous market coverage.

The receipt was passed through `normalize_nse_quote()` with the exact canonical pair `("WELCORP", "EQ")` and caller session `"unknown"`. The result validates that pair, keeps LTP/open/volume, leaves `cum_value` null because its unit is absent, and returns `exchange_ts: null`, `available: false`, and `exchange_ts` in `missing` because the source timestamp has no timezone. The caller session was not inferred from the date string. Without a canonical pair set, the neutral normalizer labels identity `unverified`; it does not certify a symbol-only match.

## Limits

These receipts support source-use suitability and schema review only. They do not admit NSE MCP for operational monitoring, prove a service level, establish a complete universe, or supply intraday candles, depth, trade events, or a licensed feed. The local adapter remains isolated from the EOD builder and UI.
