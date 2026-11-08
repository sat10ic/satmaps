#!/usr/bin/env python3
"""SatMaps Live Streaming Daemon — bridges FYERS WebSocket to browser clients.

Provides:
  1. Real-time streaming for ~130 focal symbols (Sector proxies, Top 5 Sectors'
     constituents, Top 10 Themes' leaders, Tactical Radar setups).
  2. Rolling in-memory aggregations: sub-industry turnover, % change, rVol, and
     FLIP reordering scores (broadcast at 1 Hz).
  3. Real-time tick bursts (broadcast at 4 Hz / 250ms).
  4. On-demand dynamic subscription when user inspects any off-basket stock.
  5. REST /api/history endpoint for intraday 1-minute candle hydration in TV charts.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import os
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fyers_apiv3 import fyersModel
from fyers_apiv3.FyersWebsocket import data_ws

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("satmaps.live_server")

HERE = Path(__file__).resolve().parent
REPO = HERE.parent


def load_env() -> None:
    """Load repo root .env."""
    env_path = REPO / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()
CLIENT_ID = os.environ.get("FYERS_CLIENT_ID", "")
TOKEN = os.environ.get("FYERS_TOKEN", "")

# Verified FYERS index naming convention
SECTOR_PROXIES = [
    "NSE:NIFTY 50-INDEX",
    "NSE:NIFTY BANK-INDEX",
    "NSE:NIFTY IT-INDEX",
    "NSE:NIFTY AUTO-INDEX",
    "NSE:NIFTY PHARMA-INDEX",
    "NSE:NIFTY FMCG-INDEX",
    "NSE:NIFTY METAL-INDEX",
    "NSE:NIFTY ENERGY-INDEX",
    "NSE:NIFTY REALTY-INDEX",
    "NSE:NIFTY INFRASTRUCTURE-INDEX",
    "NSE:NIFTY MEDIA-INDEX",
    "NSE:NIFTY PSE-INDEX",
]


def to_fyers_symbol(sym: str, series: str = "EQ") -> str:
    if ":" in sym:
        return sym
    bare = sym.strip().upper()
    if bare.startswith("NIFTY") or bare in {"INDIA VIX", "INDIAVIX"}:
        return f"NSE:{bare}-INDEX"
    ser = series if series in ("BE", "SM", "BZ") else "EQ"
    return f"NSE:{bare}-{ser}"


def to_bare_symbol(fy_sym: str) -> str:
    s = fy_sym.split(":")[-1]
    for suf in ("-EQ", "-BE", "-SM", "-BZ", "-INDEX"):
        if s.endswith(suf):
            return s[:-len(suf)]
    return s


class LiveMarketHub:
    """Manages FYERS data socket, in-memory state, and browser WebSocket distribution."""

    def __init__(self):
        self.fyers_ws = None
        self.connected_fyers = False
        self.subscribed_symbols: Set[str] = set()
        self.invalid_symbols: Set[str] = set()
        self.client_websockets: Set[WebSocket] = set()

        # In-memory tick state: symbol -> dict
        self.ticks: Dict[str, Dict[str, Any]] = {}
        self.pending_tick_burst: Dict[str, Dict[str, Any]] = {}

        # Universe mapping & metadata
        self.symbol_meta: Dict[str, Dict[str, Any]] = {}
        self.theme_members: Dict[str, List[str]] = defaultdict(list)
        self.sector_members: Dict[str, List[str]] = defaultdict(list)
        self.theme_baselines: Dict[str, Dict[str, Any]] = {}
        self.sector_baselines: Dict[str, Dict[str, Any]] = {}

        # Fyers REST client for history
        self.fyers_rest = None
        if CLIENT_ID and TOKEN:
            self.fyers_rest = fyersModel.FyersModel(
                client_id=CLIENT_ID, token=TOKEN, is_async=False, log_path=""
            )

        self._load_universe_metadata()

    def _load_universe_metadata(self) -> None:
        """Loads latest HTML payload or snapshots to construct metadata and initial basket."""
        html_files = sorted(HERE.glob("market_map_*.html"), reverse=True)
        if not html_files:
            logger.warning("No market_map_*.html found; metadata empty")
            return

        latest_html = html_files[0]
        logger.info(f"Loading metadata from {latest_html.name}")
        try:
            content = latest_html.read_text(encoding="utf-8")
            marker = "const DATA = window.DATA = "
            idx = content.find(marker)
            if idx != -1:
                end_idx = content.find(";\nif (!DATA", idx)
                raw = json.loads(content[idx + len(marker):end_idx])
                
                # Unpack columnar rows
                cols = raw.get("rows", {}).get("cols", [])
                rows_data = raw.get("rows", {}).get("data", [])
                
                stocks_by_sec = defaultdict(list)
                stocks_by_theme = defaultdict(list)

                for r_arr in rows_data:
                    r_dict = dict(zip(cols, r_arr))
                    sym = r_dict.get("s")
                    if not sym:
                        continue
                    self.symbol_meta[sym] = r_dict
                    sec = r_dict.get("sector")
                    sub = r_dict.get("sub")
                    if sec:
                        self.sector_members[sec].append(sym)
                        stocks_by_sec[sec].append(r_dict)
                    if sub:
                        self.theme_members[sub].append(sym)
                        stocks_by_theme[sub].append(r_dict)

                # Store theme/sector baseline metadata
                for t in raw.get("themes", []):
                    self.theme_baselines[t["name"]] = t
                for s in raw.get("sectorThemes", []):
                    self.sector_baselines[s["name"]] = s

                # Compose initial ~125 basket:
                # 1. Sector Proxies
                basket = set(SECTOR_PROXIES)

                # 2. Top 5 Sectors: top 10 liquid stocks each
                sorted_secs = sorted(
                    [s for s in raw.get("sectorThemes", []) if not s["name"].startswith("(")],
                    key=lambda x: x.get("groupRs", 0),
                    reverse=True
                )
                for sec_info in sorted_secs[:5]:
                    sec_name = sec_info["name"]
                    top_sec_stocks = sorted(
                        stocks_by_sec[sec_name],
                        key=lambda x: x.get("turnoverCr", 0),
                        reverse=True
                    )[:10]
                    for st in top_sec_stocks:
                        basket.add(to_fyers_symbol(st["s"], st.get("series", "EQ")))

                # 3. Top 10 Themes: top 2 leaders each
                sorted_themes = sorted(
                    raw.get("themes", []),
                    key=lambda x: x.get("score", 0),
                    reverse=True
                )
                for t_info in sorted_themes[:10]:
                    t_name = t_info["name"]
                    top_t_stocks = sorted(
                        stocks_by_theme[t_name],
                        key=lambda x: x.get("turnoverCr", 0),
                        reverse=True
                    )[:2]
                    for st in top_t_stocks:
                        basket.add(to_fyers_symbol(st["s"], st.get("series", "EQ")))

                # 4. Active Setups in S1
                for setup_st in raw.get("s1", {}).get("newSetups", []):
                    meta = self.symbol_meta.get(setup_st["s"], {})
                    basket.add(to_fyers_symbol(setup_st["s"], meta.get("series", "EQ")))

                # 5. Core benchmark names
                basket.add("NSE:CSBBANK-EQ")
                basket.add("NSE:ABBOTINDIA-EQ")

                self.subscribed_symbols = basket
                logger.info(f"Initialized active streaming basket with {len(basket)} symbols")

        except Exception as e:
            logger.error(f"Failed to load universe metadata: {e}", exc_info=True)

    def start_fyers_socket(self) -> None:
        """Connect to FYERS WebSocket."""
        if not CLIENT_ID or not TOKEN:
            logger.error("FYERS_CLIENT_ID or FYERS_TOKEN missing from environment")
            return

        def on_message(msg):
            msg_type = msg.get("type")
            if msg_type in ("sf", "if"):
                sym = msg.get("symbol")
                if not sym:
                    return
                # Update tick state
                tick_entry = {
                    "s": to_bare_symbol(sym),
                    "fy_sym": sym,
                    "p": msg.get("ltp"),
                    "c": msg.get("chp"),
                    "ch": msg.get("ch"),
                    "vol": msg.get("vol_traded_today", 0),
                    "bid_p": msg.get("bid_price"),
                    "bid_s": msg.get("bid_size"),
                    "ask_p": msg.get("ask_price"),
                    "ask_s": msg.get("ask_size"),
                    "buy_q": msg.get("tot_buy_qty"),
                    "sell_q": msg.get("tot_sell_qty"),
                    "high": msg.get("high_price"),
                    "low": msg.get("low_price"),
                    "open": msg.get("open_price"),
                    "prev_c": msg.get("prev_close_price"),
                    "t": msg.get("exch_feed_time", int(time.time()))
                }
                bare = tick_entry["s"]
                self.ticks[bare] = tick_entry
                self.pending_tick_burst[bare] = tick_entry

        def on_error(err):
            if isinstance(err, dict):
                invalids = err.get("invalid_symbols", [])
                if invalids:
                    for inv in invalids:
                        self.invalid_symbols.add(inv)
                        self.subscribed_symbols.discard(inv)
                    logger.warning(f"Removed {len(invalids)} invalid symbols from subscription pool")
                    return
            logger.error(f"FYERS Socket Error: {err}")

        def on_connect():
            self.connected_fyers = True
            logger.info(f"FYERS Socket connected! Subscribing to {len(self.subscribed_symbols)} symbols...")
            sym_list = [s for s in self.subscribed_symbols if s not in self.invalid_symbols]
            for i in range(0, len(sym_list), 50):
                chunk = sym_list[i:i + 50]
                self.fyers_ws.subscribe(symbols=chunk, data_type="SymbolUpdate")

        def on_close(*args):
            self.connected_fyers = False
            logger.warning("FYERS Socket closed")

        self.fyers_ws = data_ws.FyersDataSocket(
            access_token=f"{CLIENT_ID}:{TOKEN}",
            write_to_file=False,
            log_path=tempfile.gettempdir(),
            litemode=False,
            reconnect=True,
            on_message=on_message,
            on_error=on_error,
            on_connect=on_connect,
            on_close=on_close
        )
        self.fyers_ws.connect()

    def subscribe_symbol(self, raw_sym: str) -> None:
        """Dynamically subscribe a newly requested symbol."""
        meta = self.symbol_meta.get(raw_sym, {})
        fy_sym = to_fyers_symbol(raw_sym, meta.get("series", "EQ"))
        if fy_sym not in self.subscribed_symbols and fy_sym not in self.invalid_symbols:
            self.subscribed_symbols.add(fy_sym)
            if self.fyers_ws and self.connected_fyers:
                logger.info(f"Dynamically subscribing to: {fy_sym}")
                self.fyers_ws.subscribe(symbols=[fy_sym], data_type="SymbolUpdate")

    def compute_thematic_delta(self) -> Dict[str, Any]:
        """Calculates live 1-second rolling theme and sector updates."""
        # 1. Market benchmark return (composite of liquid ticks)
        valid_ticks = [t for t in self.ticks.values() if t.get("c") is not None]
        mkt_ret = sum(t["c"] for t in valid_ticks) / len(valid_ticks) if valid_ticks else 0.0

        # 2. Sub-Industry Theme Aggregations
        theme_updates = []
        for t_name, members in self.theme_members.items():
            t_ticks = [self.ticks[m] for m in members if m in self.ticks and self.ticks[m].get("c") is not None]
            if not t_ticks:
                continue

            # Live median return of constituent stocks
            returns = [t["c"] for t in t_ticks]
            live_med_c = float(sorted(returns)[len(returns) // 2])
            group_rs = round(live_med_c - mkt_ret, 2)

            # Cumulative live volume & turnover
            tot_vol = sum(t.get("vol", 0) for t in t_ticks)
            
            # Estimate live turnover addition
            turnover_sum = sum(
                (t.get("p", 0) * t.get("vol", 0)) / 1e7 for t in t_ticks if t.get("p") and t.get("vol")
            )
            base_turn = self.theme_baselines.get(t_name, {}).get("turnoverCr", 0.0)
            live_to = max(base_turn, round(turnover_sum, 1))

            # Live breadth (% of stocks > 0)
            adv = sum(1 for r in returns if r > 0)
            breadth_pct = round(100.0 * adv / len(returns), 1)

            # Dynamic Flow Score
            flow_score = round(group_rs * 0.4 + (breadth_pct - 50.0) * 0.2, 2)

            theme_updates.append({
                "name": t_name,
                "score": flow_score,
                "groupRs": group_rs,
                "medianC": round(live_med_c, 2),
                "breadth": breadth_pct,
                "turnoverCr": live_to,
                "tickCount": len(t_ticks),
            })

        # Sort themes by live score
        theme_updates.sort(key=lambda x: x["score"], reverse=True)
        for rank, item in enumerate(theme_updates, 1):
            item["rank"] = rank

        # 3. Sector Aggregations
        sector_updates = []
        for s_name, members in self.sector_members.items():
            s_ticks = [self.ticks[m] for m in members if m in self.ticks and self.ticks[m].get("c") is not None]
            if not s_ticks:
                continue
            s_returns = [t["c"] for t in s_ticks]
            s_med_c = float(sorted(s_returns)[len(s_returns) // 2])
            s_rs = round(s_med_c - mkt_ret, 2)
            sector_updates.append({
                "name": s_name,
                "rs": s_rs,
                "medianC": round(s_med_c, 2),
                "count": len(members),
                "tickCount": len(s_ticks)
            })
        sector_updates.sort(key=lambda x: x["rs"], reverse=True)

        return {
            "type": "THEMATIC_DELTA",
            "timestamp": int(time.time()),
            "marketReturn": round(mkt_ret, 2),
            "themes": theme_updates[:40],       # Top 40 live themes
            "sectors": sector_updates
        }


hub = LiveMarketHub()
app = FastAPI(title="SatMaps Live Streaming Daemon")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    hub.start_fyers_socket()
    asyncio.create_task(broadcast_ticks_task())
    asyncio.create_task(broadcast_thematic_task())


async def broadcast_ticks_task():
    """Flushes pending tick burst every 250ms (4 Hz)."""
    while True:
        await asyncio.sleep(0.25)
        if not hub.pending_tick_burst or not hub.client_websockets:
            continue

        burst = list(hub.pending_tick_burst.values())
        hub.pending_tick_burst.clear()

        msg = json.dumps({"type": "TICK_BURST", "ticks": burst})
        dead = []
        for ws in hub.client_websockets:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            hub.client_websockets.discard(ws)


async def broadcast_thematic_task():
    """Computes and broadcasts thematic flow deltas every 1,000ms (1 Hz)."""
    while True:
        await asyncio.sleep(1.0)
        if not hub.client_websockets:
            continue
        try:
            delta = hub.compute_thematic_delta()
            msg = json.dumps(delta)
            dead = []
            for ws in hub.client_websockets:
                try:
                    await ws.send_text(msg)
                except Exception:
                    dead.append(ws)
            for ws in dead:
                hub.client_websockets.discard(ws)
        except Exception as e:
            logger.error(f"Error in broadcast_thematic_task: {e}")


@app.websocket("/ws/live")
async def websocket_live_endpoint(websocket: WebSocket):
    await websocket.accept()
    hub.client_websockets.add(websocket)
    logger.info(f"Browser client connected ({len(hub.client_websockets)} total)")

    # Send INIT_STATE handshake
    init_state = {
        "type": "INIT_STATE",
        "marketTime": dt.datetime.now().strftime("%H:%M:%S"),
        "activeUniverse": len(hub.symbol_meta),
        "subscribedSymbols": len(hub.subscribed_symbols),
        "fyersConnected": hub.connected_fyers,
    }
    await websocket.send_text(json.dumps(init_state))

    try:
        while True:
            data_str = await websocket.receive_text()
            try:
                msg = json.loads(data_str)
                if msg.get("action") == "subscribe" and msg.get("symbol"):
                    hub.subscribe_symbol(msg["symbol"])
            except Exception:
                pass
    except WebSocketDisconnect:
        hub.client_websockets.discard(websocket)
        logger.info(f"Browser client disconnected ({len(hub.client_websockets)} left)")


@app.get("/api/history")
def get_intraday_history(symbol: str, resolution: str = "1"):
    """Fetches intraday 1m/5m bars from FYERS for TradingView charts."""
    if not hub.fyers_rest:
        return {"s": "error", "message": "Fyers credentials unavailable"}

    meta = hub.symbol_meta.get(symbol, {})
    fy_sym = to_fyers_symbol(symbol, meta.get("series", "EQ"))
    today = dt.date.today().isoformat()
    req_data = {
        "symbol": fy_sym,
        "resolution": resolution,
        "date_format": "1",
        "range_from": today,
        "range_to": today,
        "cont_flag": "1"
    }
    try:
        res = hub.fyers_rest.history(data=req_data)
        return res
    except Exception as e:
        return {"s": "error", "message": str(e)}


@app.get("/api/status")
def get_status():
    return {
        "status": "ok",
        "fyers_connected": hub.connected_fyers,
        "subscribed_symbols": len(hub.subscribed_symbols),
        "active_clients": len(hub.client_websockets),
        "cached_ticks": len(hub.ticks),
    }


def main():
    port = 8765
    print(f"============================================================")
    print(f"  SatMaps Live Streaming Daemon (Port {port})")
    print(f"  WebSocket: ws://127.0.0.1:{port}/ws/live")
    print(f"  Subscribing {len(hub.subscribed_symbols)} initial focal symbols")
    print(f"============================================================")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
