# SatMaps Dynamic Real-Time Architecture: HTML5 & WebSockets

## 1. Executive Summary

This specification defines the institutional-grade architecture to transform **SatMaps** from an End-of-Day (EOD) analytical matrix into a **live, high-frequency streaming tactical dashboard**.

The target system provides:
1. **Zero-Latency Ingestion**: Bridging live broker feeds (`orderflow/market_data/websocket_manager.py` or Fyers Live Transport) into an in-memory aggregation daemon.
2. **Real-Time Reactor & Thematic Engine**: Dynamic rolling computation of tick trade sizes, order flow pressure, cumulative sub-industry turnover, rVol, and Relative Strength (RS) against the live market benchmark.
3. **Hardware-Accelerated HTML5 Client**: 60 FPS FLIP (`First, Last, Invert, Play`) layout transitions where top thematic industries automatically glide to the top of the viewport in real time as money flows concentrate.
4. **Resilient Dual-Mode Design**: Retains full standalone offline capability (zero server dependency for EOD bhavcopy reviews) while seamlessly upgrading to live streaming when the local WebSocket daemon is active.

---

## 2. End-to-End System Architecture

```
                                  LIVE BROKER FEEDS
                             (Fyers / Zerodha / NSE L2)
                                         │
                                         ▼
                         ┌─────────────────────────────────┐
                         │   websocket_manager.py (Async)  │
                         │   - Tick Parser & Message Queue │
                         └───────────────┬─────────────────┘
                                         │  IPC / asyncio Queue
                                         ▼
                         ┌─────────────────────────────────┐
                         │   SatMaps Streaming Daemon      │
                         │   - In-memory Bhavcopy Baselines │
                         │   - Rolling Trade-Size Tracker  │
                         │   - Sub-Industry Flow Aggregator│
                         │   - Composite Rank Scorer       │
                         └───────────────┬─────────────────┘
                                         │  WebSocket (JSON / MessagePack)
                                         │  Port: 8765 (1 Hz / 250ms bursts)
                                         ▼
                     ┌─────────────────────────────────────────┐
                     │          Browser Client (HTML5)         │
                     │  ┌───────────────────────────────────┐  │
                     │  │ FLIP Reordering Animation Engine   │  │
                     │  │ (Smooth card auto-float to top)   │  │
                     │  ├───────────────────────────────────┤  │
                     │  │ Canvas 2D / WebGL 60 FPS Particle │  │
                     │  │ & Spring-Interpolated Scatter Plot │  │
                     │  ├───────────────────────────────────┤  │
                     │  │ Real-time Stock Dossier Drawer    │  │
                     │  └───────────────────────────────────┘  │
                     └─────────────────────────────────────────┘
```

---

## 3. Real-Time Quantitative Engine

### 3.1 Live Market Composite & Baseline Normalization
- At market open (09:15 IST), the daemon preloads the latest EOD baseline (126 trading sessions) for the 1,500+ NSE mapped universe from `data/bhavcopy`.
- The live broad-market benchmark $M_t$ is computed in-memory on every tick as the capital-weighted composite return across all liquid constituents:
  $$R_{M,t} = \frac{\sum_{i=1}^N \text{Turnover}_{i,t} \cdot \left(\frac{P_{i,t}}{C_{i,\text{prev}}} - 1\right)}{\sum_{i=1}^N \text{Turnover}_{i,t}}$$
- Eliminates any external index data lag or unmapped gap.

### 3.2 Real-Time Reactor Scale ($\text{Reactor}_t$)
During live trading, delivery percentage is unavailable on raw tick streams until the 30-minute NSE roll. To maintain quantitative integrity, the real-time Reactor score substitutes rolling trade-size skew:
$$q_t = \frac{\text{Mean Trade Quantity over last 5 minutes}}{\text{Median 20-day Trade Quantity}}$$
$$imb_t = \frac{\sum \text{Volume}_{\text{at ask}} - \sum \text{Volume}_{\text{at bid}}}{\sum \text{Total Volume}_{\text{last 5m}}}$$
$$\text{Reactor}_t = 1.0 + \ln(1 + \max(0, q_t - 1)) \times \left(1 + \max(0, imb_t)\right)$$
- $\text{Reactor}_t \ge 1.8$: Flags aggressive institutional block sweepers executing above average trade sizes into the ask.
- $\text{Reactor}_t < 1.0$: Represents pure retail churn.

### 3.3 Thematic Aggregation & Auto-Sorting Score
Every 1,000ms, the aggregator computes the dynamic thematic score for all 180+ sub-industries:
$$S_j(t) = w_1 \cdot z\left(\sum_{k \in j} \Delta \text{Turnover}_{k,t}\right) + w_2 \cdot z\left(\text{RS}_{j,t}\right) + w_3 \cdot z\left(\text{rVol}_{j,t}\right) + w_4 \cdot z\left(\overline{\text{Reactor}}_{j,t}\right)$$
*Weights: $w_1 = 0.35, w_2 = 0.30, w_3 = 0.20, w_4 = 0.15$*

When $S_j(t)$ shifts, sub-industries are re-ranked across the entire market and within their respective sectors.

---

## 4. HTML5 Client Dynamics & Motion Design

### 4.1 FLIP Layout Reordering (Auto-Float to Top)
Rather than abrupt CSS re-renders that disorient the trader, the DOM uses the **FLIP** technique (`First, Last, Invert, Play`) via the Web Animations API:
```javascript
// FLIP Smooth Reordering Engine
function reorderThemes(container, newOrderSubNames) {
  const cards = Array.from(container.children);
  const firstRects = new Map(cards.map(c => [c.id, c.getBoundingClientRect()]));

  // Re-sort DOM nodes according to live score rank
  newOrderSubNames.forEach(id => {
    const el = document.getElementById(id);
    if (el) container.appendChild(el);
  });

  // Calculate inversion and animate
  cards.forEach(card => {
    const first = firstRects.get(card.id);
    const last = card.getBoundingClientRect();
    const dx = first.left - last.left;
    const dy = first.top - last.top;

    if (dx !== 0 || dy !== 0) {
      card.animate([
        { transform: `translate(${dx}px, ${dy}px)` },
        { transform: 'none' }
      ], {
        duration: 450,
        easing: 'cubic-bezier(0.2, 0, 1, 1)'
      });
    }
  });
}
```
**User Experience:**
- As institutional accumulation hits a sub-industry (e.g. *Ship Building* or *Fertilizers*), its card smoothly lifts and floats upward into the top row.
- A golden particle pulse (`box-shadow: 0 0 15px rgba(245, 158, 11, 0.7)`) flashes when an industry enters the Top 5 Leaderboard.

### 4.2 4-Quadrant Strategic Scatter with Spring Physics
- Bubble coordinates $(X = \text{RS}_{63}, Y = \text{Acceleration}_5)$ are updated smoothly via linear interpolation (LERP / Euler integration) at 60 FPS on HTML5 Canvas.
- Eliminates "jumping" or "jitter" caused by individual tick volatility:
  $$x_{\text{render}} \leftarrow x_{\text{render}} + (x_{\text{target}} - x_{\text{render}}) \times 0.12$$
- Top momentum breakouts leave glowing velocity vectors pointing in the direction of their intraday trajectory.

### 4.3 Interactive Particle Flow Ribbon
- The top header ticker displays an active particle flow canvas:
  - Higher cumulative sub-industry volume generates higher particle stream velocity.
  - Green streams indicate positive institutional net buying; red streams indicate distribution.

---

## 5. WebSocket Communication Protocol

### 5.1 Connection Lifecycle
- **Endpoint**: `ws://127.0.0.1:8765/ws/live`
- **Fallback**: If socket is unavailable, the UI gracefully renders the static EOD matrix and displays `● OFFLINE (EOD)` in the status pill.

### 5.2 Message Schemas

#### 1. Connection Handshake (`HELLO / INIT_STATE`)
```json
{
  "type": "INIT_STATE",
  "session": "2026-09-16",
  "marketTime": "10:14:22",
  "activeUniverse": 1542,
  "marketBreadth": { "advances": 1042, "declines": 420, "net": 622 }
}
```

#### 2. Thematic Delta Broadcast (Every 1,000ms)
```json
{
  "type": "THEMATIC_DELTA",
  "timestamp": 1726461862,
  "topThemes": [
    { "name": "Ship Building & Allied Services", "rank": 1, "score": 8.42, "rs": 4.8, "rvol": 2.45, "turnoverCr": 412.5, "deltaRank": 2 },
    { "name": "Heavy Electrical Equipment", "rank": 2, "score": 7.89, "rs": 3.9, "rvol": 1.95, "turnoverCr": 820.1, "deltaRank": 0 }
  ],
  "rankUpdates": {
    "Ship Building & Allied Services": 1,
    "Heavy Electrical Equipment": 2,
    "Fertilizers": 3
  }
}
```

#### 3. High-Velocity Stock Tick Batch (Every 250ms)
Emitted only for stocks currently in the viewport or inspected in the Dossier Drawer:
```json
{
  "type": "TICK_BURST",
  "ticks": [
    { "s": "COCHINSHIP", "p": 1742.5, "c": 5.4, "tCr": 248.2, "reactor": 2.4, "qRatio": 2.1, "accel": 1.4 }
  ]
}
```

---

## 6. Implementation Roadmap

| Phase | Milestone | Deliverable |
|---|---|---|
| **Phase 1** | **Backend Daemon** | Create `SatMaps/streaming_server.py` using FastAPI + websockets, interfacing with `orderflow/market_data/websocket_manager.py`. |
| **Phase 2** | **Client WebSocket Adapter** | Inject auto-reconnecting WebSocket client into `market_map_<date>.html` with fallback to EOD state. |
| **Phase 3** | **FLIP Motion Engine** | Add layout animation transitions for sub-industry cards and sector groupings. |
| **Phase 4** | **Canvas Dynamic Physics** | Implement 60 FPS LERP position dampening on Scatter View and fading comet tails. |

---
*Attribution-ID: attr-satmaps-websocket-html5-architecture-20260916-003*
