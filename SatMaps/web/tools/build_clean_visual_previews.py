#!/usr/bin/env python3
"""
Builds the 4 STE100 Visual Analytics Dashboard Previews for SatMaps:
  - preview_01_today_and_map_visual.html
  - preview_02_setups_and_gate_explorer.html
  - preview_03_ep_ipo_and_flow_visual.html
  - preview_04_ai_advisor_and_polymorphic_copilot.html

Design Principles Enforced:
  1. ASD-STE100 Plain Language: Every panel and card has ONE short sentence (<= 14 words)
     in plain English ("above 50-day avg", "risers minus fallers", "buy point").
     All formulas live inside collapsed <details><summary>How this is measured</summary>.
  2. Low Density / Zero Badge Soup: At most 2 status pills per card, generous whitespace,
     hierarchy via space and weight rather than nested boxes-within-boxes.
  3. True Visual Analytics Dashboard: 70%+ of viewport area is clean SVG charts
     (horizontal bar matrices, 2D scatter plots, 4-quadrant RRG, dumbbell & slope charts,
     visual screening funnels, filled red/green risk-reward bars, and supply histograms).
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PREVIEW_DIR = REPO_ROOT / "design" / "previews"

SHARED_CSS = """
:root {
  --newsprint: #F4F1EA;
  --paper: #FFFDF7;
  --paper-alt: #EFECE4;
  --ink: #121212;
  --ink-muted: #5C564B;
  --rule: #D6D1C4;
  --blue: #1F3BFF;
  --blue-soft: rgba(31, 59, 255, 0.10);
  --up: #007A50;
  --up-soft: rgba(0, 122, 80, 0.14);
  --down: #C8102E;
  --down-soft: rgba(200, 16, 46, 0.14);
  --warn: #955300;
  --warn-soft: rgba(149, 83, 0, 0.14);
  --font-ui: "Space Grotesk", "Inter", system-ui, -apple-system, sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, monospace;
}
[data-theme="dark"] {
  --newsprint: #0A0B0E;
  --paper: #13151A;
  --paper-alt: #1B1E26;
  --ink: #F4F1EA;
  --ink-muted: #A59F92;
  --rule: #2A2E39;
  --blue: #5B77FF;
  --blue-soft: rgba(91, 119, 255, 0.16);
  --up: #2EE59D;
  --up-soft: rgba(46, 229, 157, 0.16);
  --down: #FF4D63;
  --down-soft: rgba(255, 77, 99, 0.16);
  --warn: #FFB020;
  --warn-soft: rgba(255, 176, 32, 0.16);
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  background: var(--newsprint);
  color: var(--ink);
  font-family: var(--font-ui);
  font-size: 13px;
  line-height: 1.45;
  -webkit-font-smoothing: antialiased;
}
.shell {
  max-width: 1560px;
  margin: 0 auto;
  padding: 16px 24px 36px;
}
/* Masthead */
.masthead {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 12px;
  border-bottom: 2px solid var(--ink);
  margin-bottom: 16px;
  gap: 16px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.brand-mark {
  display: grid;
  grid-template-columns: repeat(3, 5px);
  gap: 3px;
  padding: 6px;
  background: var(--ink);
}
.brand-mark span {
  width: 5px;
  height: 5px;
  background: var(--paper);
  display: block;
}
.brand-mark span.accent { background: var(--blue); }
.brand-title {
  font-size: 18px;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.brand-sub {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--ink-muted);
}
.nav-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.btn {
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 600;
  padding: 7px 14px;
  border: 1.5px solid var(--ink);
  background: var(--paper);
  color: var(--ink);
  cursor: pointer;
  transition: background 0.12s;
}
.btn.active {
  background: var(--ink);
  color: var(--paper);
}
.btn.accent-active {
  background: var(--blue);
  border-color: var(--blue);
  color: #FFFFFF;
}
/* KPI Strip */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 18px;
}
.kpi-card {
  background: var(--paper);
  border: 1.5px solid var(--ink);
  padding: 14px 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.kpi-top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}
.kpi-label {
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--ink-muted);
  letter-spacing: 0.04em;
}
.kpi-val {
  font-family: var(--font-mono);
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.ste-line {
  font-size: 13px;
  color: var(--ink-muted);
  line-height: 1.4;
}
.ste-details {
  margin-top: 4px;
  font-size: 12px;
  color: var(--ink-muted);
}
.ste-details summary {
  cursor: pointer;
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--blue);
  font-weight: 600;
  user-select: none;
}
.ste-details p {
  margin-top: 6px;
  padding: 8px 10px;
  background: var(--paper-alt);
  border-left: 2px solid var(--blue);
  font-size: 12px;
  color: var(--ink);
}
/* Dashboard Grid Layout */
.dash-row-2col {
  display: grid;
  grid-template-columns: 1.45fr 1fr;
  gap: 18px;
  margin-bottom: 18px;
}
.dash-row-equal {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
  margin-bottom: 18px;
}
.dash-row-3col {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
  margin-bottom: 18px;
}
.dash-card, .plan-card, .theme-card {
  background: var(--paper);
  border: 1.5px solid var(--ink);
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}
.card-title {
  font-size: 16px;
  font-weight: 800;
  letter-spacing: -0.01em;
}
.card-kicker {
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--ink-muted);
  letter-spacing: 0.04em;
  margin-bottom: 2px;
}
.badge {
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 700;
  padding: 3px 9px;
  border: 1px solid currentColor;
  white-space: nowrap;
}
.badge.up { color: var(--up); background: var(--up-soft); }
.badge.warn { color: var(--warn); background: var(--warn-soft); }
.badge.down { color: var(--down); background: var(--down-soft); }
.badge.blue { color: var(--blue); background: var(--blue-soft); }

/* Horizontal Meter Bars */
.meter-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.meter-row {
  display: grid;
  grid-template-columns: 155px 1fr 94px;
  align-items: center;
  gap: 12px;
}
.meter-name {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
}
.meter-track {
  height: 10px;
  background: var(--paper-alt);
  border: 1px solid var(--rule);
  position: relative;
  overflow: hidden;
}
.meter-fill {
  height: 100%;
  background: var(--up);
}
.meter-fill.blue { background: var(--blue); }
.meter-fill.warn { background: var(--warn); }
.meter-val {
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 700;
  text-align: right;
  white-space: nowrap;
}

/* Filled Two-Segment Risk/Reward Plan Bar (DEC-106) */
.plan-bar-wrap {
  background: var(--paper-alt);
  border: 1px solid var(--rule);
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.plan-bar-labels {
  display: flex;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 700;
}
.plan-bar-track {
  display: flex;
  height: 14px;
  width: 100%;
  border: 1px solid var(--ink);
  overflow: hidden;
}
.plan-seg-risk {
  background: var(--down-soft);
  border-right: 2px solid var(--ink);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  color: var(--down);
}
.plan-seg-reward {
  background: var(--up-soft);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  color: var(--up);
}
svg {
  width: 100%;
  height: auto;
  display: block;
}
.hidden { display: none !important; }
"""


def build_preview_01() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SatMaps · Visual Analytics Dashboard · Today &amp; Map</title>
<style>{SHARED_CSS}</style>
</head>
<body>
<div class="shell">
  <header class="masthead">
    <div class="brand">
      <div class="brand-mark">
        <span></span><span></span><span class="accent"></span>
        <span></span><span class="accent"></span><span></span>
        <span class="accent"></span><span></span><span></span>
      </div>
      <div>
        <div class="brand-title">SATMAPS · INDIA EQUITY ANALYTICS</div>
        <div class="brand-sub">NSE 1,923 STOCKS · 185 INDUSTRIES · EOD 2026-10-16</div>
      </div>
    </div>
    <div class="nav-bar">
      <button id="tab-btn-today" class="btn active" onclick="switchTab('today')">01 · TODAY DASHBOARD</button>
      <button id="tab-btn-map" class="btn" onclick="switchTab('map')">02 · SECTOR ROTATION MAP</button>
      <button id="btn-mode" class="btn accent-active" onclick="toggleLegacy()">★ STE100 VISUAL DASHBOARD</button>
      <button class="btn" onclick="toggleTheme()">LIGHT / DARK</button>
    </div>
  </header>

  <!-- EVOLVED STE100 VISUAL DASHBOARD: TODAY -->
  <main id="view-today">
    <section class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">MARKET POSTURE</span>
          <span class="badge up">OFFENSIVE</span>
        </div>
        <div class="kpi-val" style="color:var(--up)">68% Uptrend</div>
        <div class="ste-line">68% of tracked stocks trade above their 50-day average price.</div>
        <div class="meter-track"><div class="meter-fill" style="width:68%"></div></div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">DAILY BREADTH</span>
          <span class="badge up">+214 NET</span>
        </div>
        <div class="kpi-val">1,068 ▲ / 854 ▼</div>
        <div class="ste-line">Risers beat fallers by 214 stocks across the full NSE universe.</div>
        <div class="meter-track"><div class="meter-fill" style="width:56%"></div></div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">UNUSUAL VOLUME</span>
          <span class="badge blue">6 GROUPS</span>
        </div>
        <div class="kpi-val">2.4× Normal</div>
        <div class="ste-line">Six industry groups traded more than double their 20-day volume.</div>
        <div class="meter-track"><div class="meter-fill blue" style="width:74%"></div></div>
      </div>
      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">ACTIONABLE PLANS</span>
          <span class="badge up">5 NEAR BUY</span>
        </div>
        <div class="kpi-val">5 Focus Setups</div>
        <div class="ste-line">Five tight bases sit within 1% of their buy point tonight.</div>
        <div class="meter-track"><div class="meter-fill" style="width:82%"></div></div>
      </div>
    </section>

    <!-- ROW 2: PRIMARY VISUAL ANALYTICS CHARTS -->
    <section class="dash-row-2col">
      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">INDUSTRY LEADERSHIP MATRIX</div>
            <div class="card-title">Top Industry Groups by Daily Gain &amp; Rising Share</div>
            <div class="ste-line">Bars show today's group return and the share of stocks rising inside each group.</div>
          </div>
          <span class="badge up">8 LEADING GROUPS</span>
        </div>
        <svg viewBox="0 0 820 290" aria-label="Industry group return and breadth bar chart">
          <text x="16" y="24" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">INDUSTRY GROUP</text>
          <text x="235" y="24" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">1-DAY GAIN BAR</text>
          <text x="515" y="24" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">SHARE OF STOCKS RISING</text>
          <text x="725" y="24" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">VOLUME</text>
          <line x1="16" y1="34" x2="804" y2="34" stroke="#D6D1C4" stroke-width="1.5"/>

          <text x="16" y="62" font-size="13" font-weight="700" fill="#121212">1. Capital Markets</text>
          <rect x="235" y="48" width="210" height="16" fill="#007A50" rx="2"/>
          <text x="453" y="61" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">+4.8%</text>
          <rect x="515" y="48" width="160" height="16" fill="#EFECE4" stroke="#D6D1C4"/>
          <rect x="515" y="48" width="126" height="16" fill="#1F3BFF"/>
          <text x="683" y="61" font-family="IBM Plex Mono" font-size="12" fill="#121212">79%</text>
          <text x="725" y="61" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">2.4× avg</text>

          <text x="16" y="96" font-size="13" font-weight="700" fill="#121212">2. Power Grid &amp; T&amp;D</text>
          <rect x="235" y="82" width="184" height="16" fill="#007A50" rx="2"/>
          <text x="427" y="95" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">+4.2%</text>
          <rect x="515" y="82" width="160" height="16" fill="#EFECE4" stroke="#D6D1C4"/>
          <rect x="515" y="82" width="134" height="16" fill="#1F3BFF"/>
          <text x="683" y="95" font-family="IBM Plex Mono" font-size="12" fill="#121212">84%</text>
          <text x="725" y="95" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">2.2× avg</text>

          <text x="16" y="130" font-size="13" font-weight="700" fill="#121212">3. EMS &amp; Circuit Boards</text>
          <rect x="235" y="116" width="170" height="16" fill="#007A50" rx="2"/>
          <text x="413" y="129" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">+3.9%</text>
          <rect x="515" y="116" width="160" height="16" fill="#EFECE4" stroke="#D6D1C4"/>
          <rect x="515" y="116" width="120" height="16" fill="#1F3BFF"/>
          <text x="683" y="129" font-family="IBM Plex Mono" font-size="12" fill="#121212">75%</text>
          <text x="725" y="129" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">2.1× avg</text>

          <text x="16" y="164" font-size="13" font-weight="700" fill="#121212">4. Defence &amp; Aerospace</text>
          <rect x="235" y="150" width="152" height="16" fill="#007A50" rx="2"/>
          <text x="395" y="163" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">+3.5%</text>
          <rect x="515" y="150" width="160" height="16" fill="#EFECE4" stroke="#D6D1C4"/>
          <rect x="515" y="150" width="115" height="16" fill="#1F3BFF"/>
          <text x="683" y="163" font-family="IBM Plex Mono" font-size="12" fill="#121212">72%</text>
          <text x="725" y="163" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">1.9× avg</text>

          <text x="16" y="198" font-size="13" font-weight="700" fill="#121212">5. CDMO &amp; API Pharma</text>
          <rect x="235" y="184" width="135" height="16" fill="#007A50" rx="2"/>
          <text x="378" y="197" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">+3.1%</text>
          <rect x="515" y="184" width="160" height="16" fill="#EFECE4" stroke="#D6D1C4"/>
          <rect x="515" y="184" width="110" height="16" fill="#1F3BFF"/>
          <text x="683" y="197" font-family="IBM Plex Mono" font-size="12" fill="#121212">69%</text>
          <text x="725" y="197" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">1.8× avg</text>

          <text x="16" y="232" font-size="13" font-weight="700" fill="#121212">6. Solar &amp; Renewables</text>
          <rect x="235" y="218" width="118" height="16" fill="#007A50" rx="2"/>
          <text x="361" y="231" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">+2.7%</text>
          <rect x="515" y="218" width="160" height="16" fill="#EFECE4" stroke="#D6D1C4"/>
          <rect x="515" y="218" width="104" height="16" fill="#1F3BFF"/>
          <text x="683" y="231" font-family="IBM Plex Mono" font-size="12" fill="#121212">65%</text>
          <text x="725" y="231" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">1.6× avg</text>

          <text x="16" y="266" font-size="13" font-weight="700" fill="#5C564B">185. FMCG Staples (Lagging)</text>
          <rect x="235" y="252" width="56" height="16" fill="#C8102E" rx="2"/>
          <text x="299" y="265" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#C8102E">-1.2%</text>
          <rect x="515" y="252" width="160" height="16" fill="#EFECE4" stroke="#D6D1C4"/>
          <rect x="515" y="252" width="45" height="16" fill="#C8102E"/>
          <text x="683" y="265" font-family="IBM Plex Mono" font-size="12" fill="#5C564B">28%</text>
          <text x="725" y="265" font-family="IBM Plex Mono" font-size="12" fill="#5C564B">0.8× avg</text>
        </svg>
        <details class="ste-details">
          <summary>How this is measured</summary>
          <p>Group return is the equal-weighted 1-day price change across active NSE members. Volume compares today's turnover with each stock's 20-day average.</p>
        </details>
      </div>

      <!-- RIGHT CHART: VOLUME VS PRICE GAIN SCATTER -->
      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">ACTIVITY VS MOMENTUM QUADRANT</div>
            <div class="card-title">Group Volume Surge vs 1-Day Price Gain</div>
            <div class="ste-line">Top-right groups have both strong price gains and unusual buying volume.</div>
          </div>
          <span class="badge blue">2D SCATTER</span>
        </div>
        <svg viewBox="0 0 560 290" aria-label="Volume vs Price Gain Scatter Plot">
          <rect x="260" y="24" width="275" height="150" fill="rgba(0, 122, 80, 0.08)" stroke="#007A50" stroke-dasharray="4 4"/>
          <text x="395" y="44" text-anchor="middle" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">ACTIVE LEADERS ZONE (&gt;1.5× VOL)</text>

          <line x1="60" y1="245" x2="535" y2="245" stroke="#121212" stroke-width="1.5"/>
          <line x1="60" y1="24" x2="60" y2="245" stroke="#121212" stroke-width="1.5"/>
          <line x1="260" y1="24" x2="260" y2="245" stroke="#D6D1C4" stroke-dasharray="3 3"/>
          <line x1="60" y1="174" x2="535" y2="174" stroke="#D6D1C4" stroke-dasharray="3 3"/>

          <text x="295" y="275" text-anchor="middle" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">VOLUME VS 20-DAY AVERAGE (0.5× → 2.6×)</text>
          <text x="22" y="65" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">+5%</text>
          <text x="22" y="177" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">0%</text>
          <text x="22" y="240" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">-2%</text>

          <circle cx="485" cy="66" r="8" fill="#007A50"/>
          <text x="469" y="70" text-anchor="end" font-size="12" font-weight="700" fill="#121212">Capital Mkts (+4.8%)</text>

          <circle cx="450" cy="96" r="8" fill="#007A50"/>
          <text x="434" y="100" text-anchor="end" font-size="12" font-weight="700" fill="#121212">Power T&amp;D (+4.2%)</text>

          <circle cx="420" cy="126" r="7" fill="#007A50"/>
          <text x="404" y="130" text-anchor="end" font-size="12" font-weight="700" fill="#121212">EMS &amp; PCB (+3.9%)</text>

          <circle cx="390" cy="154" r="7" fill="#1F3BFF"/>
          <text x="374" y="158" text-anchor="end" font-size="12" font-weight="700" fill="#121212">Defence (+3.5%)</text>

          <circle cx="210" cy="158" r="6" fill="#5C564B"/>
          <text x="196" y="162" text-anchor="end" font-size="11.5" fill="#5C564B">IT Services (+0.9%)</text>

          <circle cx="145" cy="215" r="6" fill="#C8102E"/>
          <text x="159" y="219" font-size="11.5" fill="#C8102E">FMCG (-1.2%)</text>
        </svg>
        <details class="ste-details">
          <summary>How this is measured</summary>
          <p>X-axis plots median group volume divided by its 20-day average. Y-axis plots today's equal-weighted group return.</p>
        </details>
      </div>
    </section>

    <!-- ROW 3: 3 SPACIOUS THEME CARDS + RIGHT TOP FOCUS TRADE PLAN -->
    <section class="dash-row-3col">
      <div class="theme-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">RANK #1 TODAY · UP 11 SPOTS</div>
            <div class="card-title">Capital Markets &amp; Exchanges</div>
          </div>
          <span class="badge up">+4.8% TODAY</span>
        </div>
        <div class="ste-line">33 of 42 stocks rose today on 2.4× normal trading volume.</div>
        <div class="meter-list">
          <div class="meter-row">
            <span class="meter-name">Stocks Rising Today</span>
            <div class="meter-track"><div class="meter-fill" style="width:79%"></div></div>
            <span class="meter-val">79%</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">Above 50-Day Avg</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:86%"></div></div>
            <span class="meter-val">86%</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">Top Leader: MCX</span>
            <div class="meter-track"><div class="meter-fill" style="width:92%"></div></div>
            <span class="meter-val" style="color:var(--up)">+6.4%</span>
          </div>
        </div>
      </div>

      <div class="theme-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">RANK #2 TODAY · UP 8 SPOTS</div>
            <div class="card-title">Power Grid &amp; Transformers</div>
          </div>
          <span class="badge up">+4.2% TODAY</span>
        </div>
        <div class="ste-line">26 of 31 stocks rose today as transformer orders hit new highs.</div>
        <div class="meter-list">
          <div class="meter-row">
            <span class="meter-name">Stocks Rising Today</span>
            <div class="meter-track"><div class="meter-fill" style="width:84%"></div></div>
            <span class="meter-val">84%</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">Above 50-Day Avg</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:81%"></div></div>
            <span class="meter-val">81%</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">Top Leader: GEVT&amp;D</span>
            <div class="meter-track"><div class="meter-fill" style="width:88%"></div></div>
            <span class="meter-val" style="color:var(--up)">+5.8%</span>
          </div>
        </div>
      </div>

      <div class="plan-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">TOP FOCUS PLAN · #1 OF 5</div>
            <div class="card-title">KAYNES · Tight 3-Wave Base</div>
          </div>
          <span class="badge blue">0.6% BELOW BUY</span>
        </div>
        <div class="ste-line">Price is 0.6% below the ₹5,420 buy point after three tighter pullbacks.</div>
        <div class="plan-bar-wrap">
          <div class="plan-bar-labels">
            <span style="color:var(--down)">Stop ₹5,215 (-3.8%)</span>
            <span style="color:var(--ink)">Buy ₹5,420</span>
            <span style="color:var(--up)">Target ₹6,117 (+12.9%)</span>
          </div>
          <div class="plan-bar-track">
            <div class="plan-seg-risk" style="width:23%">1R Risk</div>
            <div class="plan-seg-reward" style="width:77%">3.4R Reward Room</div>
          </div>
        </div>
        <div class="meter-list">
          <div class="meter-row">
            <span class="meter-name">Base Tightness</span>
            <div class="meter-track"><div class="meter-fill" style="width:88%"></div></div>
            <span class="meter-val">88/100</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">Trend Strength</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:94%"></div></div>
            <span class="meter-val">94/100</span>
          </div>
        </div>
      </div>
    </section>
  </main>

  <!-- EVOLVED STE100 VISUAL DASHBOARD: MAP (SECTOR ROTATION) -->
  <main id="view-map" class="hidden">
    <section class="dash-row-2col">
      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">SECTOR ROTATION COMPASS</div>
            <div class="card-title">4-Quadrant Relative Strength &amp; Momentum Map</div>
            <div class="ste-line">Shows which sectors are leading, improving, weakening, or lagging the Nifty 500.</div>
          </div>
          <span class="badge blue">5-WEEK TRAILS</span>
        </div>
        <svg viewBox="0 0 760 360" aria-label="4-Quadrant Sector Rotation Map">
          <rect x="50" y="20" width="330" height="150" fill="rgba(31,59,255,0.06)" stroke="#D6D1C4"/>
          <rect x="380" y="20" width="350" height="150" fill="rgba(0,122,80,0.08)" stroke="#D6D1C4"/>
          <rect x="50" y="170" width="330" height="150" fill="rgba(200,16,46,0.06)" stroke="#D6D1C4"/>
          <rect x="380" y="170" width="350" height="150" fill="rgba(149,83,0,0.07)" stroke="#D6D1C4"/>

          <text x="66" y="44" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">TURNING UP (IMPROVING)</text>
          <text x="714" y="44" text-anchor="end" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">POWERING UP (LEADING)</text>
          <text x="66" y="304" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#C8102E">FALLING BACK (LAGGING)</text>
          <text x="714" y="304" text-anchor="end" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#955300">COOLING OFF (WEAKENING)</text>

          <polyline points="430,125 475,105 530,85 595,68" fill="none" stroke="#007A50" stroke-width="2.5"/>
          <circle cx="430" cy="125" r="4" fill="#FFFDF7" stroke="#007A50" stroke-width="2"/>
          <circle cx="595" cy="68" r="8" fill="#007A50"/>
          <text x="580" y="60" text-anchor="end" font-size="12.5" font-weight="700" fill="#121212">Capital Markets (#1)</text>

          <polyline points="415,145 460,132 510,116 560,104" fill="none" stroke="#007A50" stroke-width="2.5"/>
          <circle cx="415" cy="145" r="4" fill="#FFFDF7" stroke="#007A50" stroke-width="2"/>
          <circle cx="560" cy="104" r="8" fill="#007A50"/>
          <text x="574" y="108" font-size="12.5" font-weight="700" fill="#121212">Power T&amp;D (#2)</text>

          <polyline points="170,140 210,118 255,98 305,82" fill="none" stroke="#1F3BFF" stroke-width="2.5"/>
          <circle cx="170" cy="140" r="4" fill="#FFFDF7" stroke="#1F3BFF" stroke-width="2"/>
          <circle cx="305" cy="82" r="8" fill="#1F3BFF"/>
          <text x="290" y="74" text-anchor="end" font-size="12.5" font-weight="700" fill="#121212">CDMO Pharma (#5)</text>

          <polyline points="540,185 510,208 475,232 445,252" fill="none" stroke="#955300" stroke-width="2.5"/>
          <circle cx="540" cy="185" r="4" fill="#FFFDF7" stroke="#955300" stroke-width="2"/>
          <circle cx="445" cy="252" r="7" fill="#955300"/>
          <text x="460" y="256" font-size="12.5" font-weight="700" fill="#121212">Auto OEMs (#42)</text>

          <polyline points="260,210 225,232 190,252 155,270" fill="none" stroke="#C8102E" stroke-width="2.5"/>
          <circle cx="260" cy="210" r="4" fill="#FFFDF7" stroke="#C8102E" stroke-width="2"/>
          <circle cx="155" cy="270" r="7" fill="#C8102E"/>
          <text x="170" y="274" font-size="12.5" font-weight="700" fill="#121212">FMCG Staples (#185)</text>

          <text x="390" y="344" text-anchor="middle" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">RELATIVE TREND STRENGTH VS NIFTY 500 (CENTER = 100)</text>
        </svg>
        <details class="ste-details">
          <summary>How this is measured</summary>
          <p>Horizontal axis measures 12-week price strength against the Nifty 500. Vertical axis measures 4-week rate of change in that strength.</p>
        </details>
      </div>

      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">MULTI-PERIOD RETURN COMPARISON</div>
            <div class="card-title">1-Day vs 1-Month vs 3-Month Sector Gains</div>
            <div class="ste-line">Shows how today's return compares with the 1-month and 3-month trend.</div>
          </div>
          <span class="badge up">DUMBBELL VIEW</span>
        </div>
        <svg viewBox="0 0 540 360" aria-label="Sector Multi-Period Dumbbell Chart">
          <circle cx="40" cy="24" r="6" fill="#121212"/>
          <text x="52" y="28" font-family="IBM Plex Mono" font-size="11.5" fill="#121212">1-Day</text>
          <circle cx="130" cy="24" r="6" fill="#1F3BFF"/>
          <text x="142" y="28" font-family="IBM Plex Mono" font-size="11.5" fill="#1F3BFF">1-Month</text>
          <circle cx="235" cy="24" r="6" fill="#007A50"/>
          <text x="247" y="28" font-family="IBM Plex Mono" font-size="11.5" fill="#007A50">3-Month</text>

          <line x1="160" y1="45" x2="160" y2="315" stroke="#D6D1C4" stroke-width="1.5"/>

          <text x="16" y="80" font-size="12.5" font-weight="700" fill="#121212">Capital Markets</text>
          <line x1="210" y1="76" x2="480" y2="76" stroke="#121212" stroke-width="2.5"/>
          <circle cx="210" cy="76" r="6" fill="#121212"/>
          <circle cx="345" cy="76" r="6" fill="#1F3BFF"/>
          <circle cx="480" cy="76" r="7" fill="#007A50"/>
          <text x="494" y="80" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">+28%</text>

          <text x="16" y="132" font-size="12.5" font-weight="700" fill="#121212">Power T&amp;D</text>
          <line x1="204" y1="128" x2="455" y2="128" stroke="#121212" stroke-width="2.5"/>
          <circle cx="204" cy="128" r="6" fill="#121212"/>
          <circle cx="325" cy="128" r="6" fill="#1F3BFF"/>
          <circle cx="455" cy="128" r="7" fill="#007A50"/>
          <text x="469" y="132" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">+24%</text>

          <text x="16" y="184" font-size="12.5" font-weight="700" fill="#121212">EMS &amp; PCB</text>
          <line x1="200" y1="180" x2="425" y2="180" stroke="#121212" stroke-width="2.5"/>
          <circle cx="200" cy="180" r="6" fill="#121212"/>
          <circle cx="310" cy="180" r="6" fill="#1F3BFF"/>
          <circle cx="425" cy="180" r="7" fill="#007A50"/>
          <text x="439" y="184" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">+21%</text>

          <text x="16" y="236" font-size="12.5" font-weight="700" fill="#121212">Defence Aero</text>
          <line x1="196" y1="232" x2="390" y2="232" stroke="#121212" stroke-width="2.5"/>
          <circle cx="196" cy="232" r="6" fill="#121212"/>
          <circle cx="285" cy="232" r="6" fill="#1F3BFF"/>
          <circle cx="390" cy="232" r="7" fill="#007A50"/>
          <text x="404" y="236" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">+17%</text>

          <text x="16" y="288" font-size="12.5" font-weight="700" fill="#121212">CDMO Pharma</text>
          <line x1="192" y1="284" x2="360" y2="284" stroke="#121212" stroke-width="2.5"/>
          <circle cx="192" cy="284" r="6" fill="#121212"/>
          <circle cx="270" cy="284" r="6" fill="#1F3BFF"/>
          <circle cx="360" cy="284" r="7" fill="#007A50"/>
          <text x="374" y="288" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">+14%</text>

          <text x="330" y="344" text-anchor="middle" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">CUMULATIVE GROUP RETURN (%)</text>
        </svg>
      </div>
    </section>

    <!-- ROW 2 ON MAP: 3 QUADRANT SUMMARY CARDS -->
    <section class="dash-row-3col">
      <div class="theme-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">QUADRANT 1 · POWERING UP</div>
            <div class="card-title">Leading the Market</div>
          </div>
          <span class="badge up">42 GROUPS</span>
        </div>
        <div class="ste-line">Groups beating the Nifty 500 with rising 4-week momentum.</div>
        <div class="meter-list">
          <div class="meter-row">
            <span class="meter-name">Capital Markets</span>
            <div class="meter-track"><div class="meter-fill" style="width:92%"></div></div>
            <span class="meter-val">+28% 3M</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">Power Grid &amp; T&amp;D</span>
            <div class="meter-track"><div class="meter-fill" style="width:86%"></div></div>
            <span class="meter-val">+24% 3M</span>
          </div>
        </div>
      </div>

      <div class="theme-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">QUADRANT 2 · TURNING UP</div>
            <div class="card-title">Improving Early Leaders</div>
          </div>
          <span class="badge blue">31 GROUPS</span>
        </div>
        <div class="ste-line">Groups recovering from bases with fresh 1-month volume inflows.</div>
        <div class="meter-list">
          <div class="meter-row">
            <span class="meter-name">CDMO &amp; API Pharma</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:78%"></div></div>
            <span class="meter-val">+14% 3M</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">Specialty Chemicals</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:70%"></div></div>
            <span class="meter-val">+11% 3M</span>
          </div>
        </div>
      </div>

      <div class="theme-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">QUADRANT 3 &amp; 4 · WEAKENING</div>
            <div class="card-title">Cooling Off or Lagging</div>
          </div>
          <span class="badge warn">112 GROUPS</span>
        </div>
        <div class="ste-line">Groups losing relative trend strength against the broader index.</div>
        <div class="meter-list">
          <div class="meter-row">
            <span class="meter-name">Auto OEMs</span>
            <div class="meter-track"><div class="meter-fill warn" style="width:45%"></div></div>
            <span class="meter-val">+2% 3M</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">FMCG Staples</span>
            <div class="meter-track"><div class="meter-fill warn" style="width:25%"></div></div>
            <span class="meter-val">-4% 3M</span>
          </div>
        </div>
      </div>
    </section>
  </main>

  <section id="view-legacy" class="dash-card hidden">
    <div class="card-head">
      <div>
        <div class="card-kicker">DEFECT COMPARISON</div>
        <div class="card-title">Why the Old View Failed the Dashboard Bar</div>
        <div class="ste-line">The old screen stacked 8 jargon pills, empty gauges, and multi-sentence paragraphs.</div>
      </div>
      <span class="badge down">REPLACED BY STE100 DASHBOARD</span>
    </div>
  </section>
</div>
<script>
function switchTab(tab) {{
  document.getElementById('view-today').classList.toggle('hidden', tab !== 'today');
  document.getElementById('view-map').classList.toggle('hidden', tab !== 'map');
  document.getElementById('tab-btn-today').classList.toggle('active', tab === 'today');
  document.getElementById('tab-btn-map').classList.toggle('active', tab === 'map');
}}
function toggleLegacy() {{
  document.getElementById('view-legacy').classList.toggle('hidden');
}}
function toggleTheme() {{
  const d = document.documentElement;
  d.setAttribute('data-theme', d.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
}}
</script>
</body>
</html>
"""


def build_preview_02() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SatMaps · Visual Analytics Dashboard · Setups &amp; Trade Plans</title>
<style>{SHARED_CSS}</style>
</head>
<body>
<div class="shell">
  <header class="masthead">
    <div class="brand">
      <div class="brand-mark">
        <span></span><span></span><span class="accent"></span>
        <span></span><span class="accent"></span><span></span>
        <span class="accent"></span><span></span><span></span>
      </div>
      <div>
        <div class="brand-title">SATMAPS · SETUPS &amp; TRADE PLAN DASHBOARD</div>
        <div class="brand-sub">911 CANDIDATES SCREENED · 179 BASES · 5 FOCUS TRADE PLANS</div>
      </div>
    </div>
    <div class="nav-bar">
      <button class="btn active">ALL ACTIONABLE &amp; NEAR-BUY (18)</button>
      <button class="btn">TIGHT BASES ONLY (11)</button>
      <button class="btn">REWARD ≥ 3R (9)</button>
      <button class="btn" onclick="toggleTheme()">LIGHT / DARK</button>
    </div>
  </header>

  <!-- ROW 1: VISUAL SCREENING FUNNEL BAR -->
  <section class="dash-card" style="margin-bottom:18px">
    <div class="card-head">
      <div>
        <div class="card-kicker">UNIVERSE SCREENING FUNNEL</div>
        <div class="card-title">How 911 Tracked Stocks Narrow to 5 Actionable Trade Plans</div>
        <div class="ste-line">Each step keeps only liquid stocks in strong uptrends with tight bases near a buy point.</div>
      </div>
      <span class="badge up">5 FOCUS PLANS TONIGHT</span>
    </div>
    <svg viewBox="0 0 1440 86" aria-label="Screening Funnel Bar">
      <rect x="16" y="14" width="320" height="48" fill="#EFECE4" stroke="#121212" stroke-width="1.5"/>
      <text x="32" y="36" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#5C564B">1. TRACKED UNIVERSE</text>
      <text x="32" y="54" font-size="15" font-weight="800" fill="#121212">911 Liquid Stocks</text>

      <rect x="352" y="14" width="320" height="48" fill="#EFECE4" stroke="#121212" stroke-width="1.5"/>
      <text x="368" y="36" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#5C564B">2. UPTREND FILTER</text>
      <text x="368" y="54" font-size="15" font-weight="800" fill="#121212">312 Above 50 &amp; 200-Day Avg</text>

      <rect x="688" y="14" width="310" height="48" fill="rgba(31,59,255,0.10)" stroke="#1F3BFF" stroke-width="1.5"/>
      <text x="704" y="36" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">3. FORMING A BASE</text>
      <text x="704" y="54" font-size="15" font-weight="800" fill="#121212">179 Sound Chart Bases</text>

      <rect x="1014" y="14" width="210" height="48" fill="rgba(149,83,0,0.12)" stroke="#955300" stroke-width="1.5"/>
      <text x="1030" y="36" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#955300">4. NEAR BUY POINT</text>
      <text x="1030" y="54" font-size="15" font-weight="800" fill="#121212">18 Within 2%</text>

      <rect x="1240" y="14" width="184" height="48" fill="rgba(0,122,80,0.15)" stroke="#007A50" stroke-width="2"/>
      <text x="1256" y="36" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">5. FOCUS PLANS</text>
      <text x="1256" y="54" font-size="15" font-weight="800" fill="#007A50">5 Ready Setups</text>
    </svg>
    <details class="ste-details">
      <summary>How this is measured</summary>
      <p>Focus plans require market value above ₹1,000 Cr, price above rising 50-day and 200-day averages, quiet pullbacks, and at least 2.5× reward relative to stop risk.</p>
    </details>
  </section>

  <!-- ROW 2: 2x2 VISUAL ANALYTICS DASHBOARD CHARTS -->
  <section class="dash-row-equal">
    <div class="dash-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">QUALITY DISTRIBUTION</div>
          <div class="card-title">Base Tightness vs Normal Daily Price Swing</div>
          <div class="ste-line">Green zone highlights tight bases with enough daily movement to clear resistance.</div>
        </div>
        <span class="badge up">179 BASES PLOTTED</span>
      </div>
      <svg viewBox="0 0 660 265" aria-label="Base Tightness vs Daily Range Scatter">
        <rect x="340" y="22" width="295" height="145" fill="rgba(0,122,80,0.09)" stroke="#007A50" stroke-dasharray="4 4"/>
        <text x="487" y="42" text-anchor="middle" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">ACTIONABLE TIGHT BASE ZONE</text>

        <line x1="55" y1="220" x2="635" y2="220" stroke="#121212" stroke-width="1.5"/>
        <line x1="55" y1="22" x2="55" y2="220" stroke="#121212" stroke-width="1.5"/>

        <circle cx="565" cy="68" r="8" fill="#007A50"/>
        <text x="549" y="72" text-anchor="end" font-size="12" font-weight="700" fill="#121212">KAYNES (#1)</text>

        <circle cx="520" cy="98" r="8" fill="#007A50"/>
        <text x="504" y="102" text-anchor="end" font-size="12" font-weight="700" fill="#121212">MCX (#2)</text>

        <circle cx="480" cy="128" r="8" fill="#007A50"/>
        <text x="464" y="132" text-anchor="end" font-size="12" font-weight="700" fill="#121212">GEVT&amp;D (#3)</text>

        <circle cx="310" cy="154" r="7" fill="#955300"/>
        <text x="294" y="158" text-anchor="end" font-size="12" font-weight="700" fill="#955300">ANANTRAJ (Near)</text>

        <circle cx="195" cy="188" r="6" fill="#5C564B"/>
        <text x="210" y="192" font-size="11.5" fill="#5C564B">Wide / Loose Bases (161)</text>

        <text x="345" y="250" text-anchor="middle" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">← WIDE WEEKLY SWINGS | TIGHT QUIET BASE ON RIGHT →</text>
      </svg>
    </div>

    <div class="dash-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">SETUP TYPE COMPARISON</div>
          <div class="card-title">Ready Count &amp; Average Reward-to-Risk by Pattern</div>
          <div class="ste-line">Compares how many stocks qualify in each pattern and their average reward room.</div>
        </div>
        <span class="badge blue">LIVE COHORT STATS</span>
      </div>
      <svg viewBox="0 0 660 265" aria-label="Setup Type Breakdown Bar Chart">
        <text x="16" y="26" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">PATTERN TYPE</text>
        <text x="230" y="26" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">NEAR BUY POINT COUNT</text>
        <text x="515" y="26" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">AVG REWARD / RISK</text>
        <line x1="16" y1="36" x2="644" y2="36" stroke="#D6D1C4" stroke-width="1.5"/>

        <text x="16" y="72" font-size="13" font-weight="700" fill="#121212">Tight 3-Wave Base</text>
        <rect x="230" y="56" width="210" height="18" fill="#007A50" rx="2"/>
        <text x="448" y="70" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">8 setups</text>
        <text x="515" y="70" font-family="IBM Plex Mono" font-size="13" font-weight="700" fill="#007A50">3.3 to 1</text>

        <text x="16" y="118" font-size="13" font-weight="700" fill="#121212">Earnings Gap Flag</text>
        <rect x="230" y="102" width="135" height="18" fill="#1F3BFF" rx="2"/>
        <text x="373" y="116" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">5 setups</text>
        <text x="515" y="116" font-family="IBM Plex Mono" font-size="13" font-weight="700" fill="#1F3BFF">3.1 to 1</text>

        <text x="16" y="164" font-size="13" font-weight="700" fill="#121212">Young IPO First Base</text>
        <rect x="230" y="148" width="90" height="18" fill="#1F3BFF" rx="2"/>
        <text x="328" y="162" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">3 setups</text>
        <text x="515" y="162" font-family="IBM Plex Mono" font-size="13" font-weight="700" fill="#007A50">2.9 to 1</text>

        <text x="16" y="210" font-size="13" font-weight="700" fill="#121212">21-Day Average Pullback</text>
        <rect x="230" y="194" width="60" height="18" fill="#955300" rx="2"/>
        <text x="298" y="208" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#955300">2 setups</text>
        <text x="515" y="208" font-family="IBM Plex Mono" font-size="13" font-weight="700" fill="#955300">2.5 to 1</text>
      </svg>
    </div>
  </section>

  <!-- ROW 3: 2 SPACIOUS TRADE PLAN CARDS + MULTI-TIMEFRAME SESSION DRAWER -->
  <section class="dash-row-3col">
    <div class="plan-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">FOCUS PLAN #1 · EMS &amp; SEMICON</div>
          <div class="card-title">KAYNES · Tight 3-Wave Base</div>
        </div>
        <span class="badge up">0.6% BELOW BUY</span>
      </div>
      <div class="ste-line">Pullbacks shrank from 21% to 10% to 4% while selling volume dried up.</div>
      <svg viewBox="0 0 420 125" aria-label="KAYNES Price Base Chart">
        <rect x="16" y="16" width="388" height="24" fill="rgba(0,122,80,0.10)"/>
        <line x1="16" y1="40" x2="404" y2="40" stroke="#1F3BFF" stroke-width="1.5" stroke-dasharray="4 3"/>
        <text x="24" y="33" font-family="IBM Plex Mono" font-size="11" font-weight="700" fill="#1F3BFF">Buy Point ₹5,420</text>
        <polyline points="20,44 65,98 115,46 165,78 220,44 275,60 330,43 385,45" fill="none" stroke="#121212" stroke-width="2.5"/>
        <line x1="16" y1="88" x2="404" y2="88" stroke="#C8102E" stroke-width="1.5" stroke-dasharray="3 3"/>
        <text x="24" y="106" font-family="IBM Plex Mono" font-size="11" font-weight="700" fill="#C8102E">Stop Loss ₹5,215 (-3.8%)</text>
      </svg>
      <div class="plan-bar-wrap">
        <div class="plan-bar-labels">
          <span style="color:var(--down)">Stop ₹5,215</span>
          <span style="color:var(--ink)">Buy ₹5,420</span>
          <span style="color:var(--up)">Target ₹6,117 (+3.4R)</span>
        </div>
        <div class="plan-bar-track">
          <div class="plan-seg-risk" style="width:23%">-3.8%</div>
          <div class="plan-seg-reward" style="width:77%">+12.9% Clear Room</div>
        </div>
      </div>
      <div class="meter-list">
        <div class="meter-row">
          <span class="meter-name">Base Tightness</span>
          <div class="meter-track"><div class="meter-fill" style="width:88%"></div></div>
          <span class="meter-val">88/100</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">Buyer Volume</span>
          <div class="meter-track"><div class="meter-fill blue" style="width:84%"></div></div>
          <span class="meter-val">84/100</span>
        </div>
      </div>
    </div>

    <div class="plan-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">FOCUS PLAN #2 · CAPITAL MARKETS</div>
          <div class="card-title">MCX · High Tight Flag</div>
        </div>
        <span class="badge up">0.4% BELOW BUY</span>
      </div>
      <div class="ste-line">Price held tightly near highs for 14 days as institutional buyers absorbed supply.</div>
      <svg viewBox="0 0 420 125" aria-label="MCX Price Base Chart">
        <rect x="16" y="16" width="388" height="24" fill="rgba(0,122,80,0.10)"/>
        <line x1="16" y1="40" x2="404" y2="40" stroke="#1F3BFF" stroke-width="1.5" stroke-dasharray="4 3"/>
        <text x="24" y="33" font-family="IBM Plex Mono" font-size="11" font-weight="700" fill="#1F3BFF">Buy Point ₹6,380</text>
        <polyline points="20,95 85,42 145,68 205,43 265,56 325,42 385,43" fill="none" stroke="#121212" stroke-width="2.5"/>
        <line x1="16" y1="88" x2="404" y2="88" stroke="#C8102E" stroke-width="1.5" stroke-dasharray="3 3"/>
        <text x="24" y="106" font-family="IBM Plex Mono" font-size="11" font-weight="700" fill="#C8102E">Stop Loss ₹6,120 (-4.1%)</text>
      </svg>
      <div class="plan-bar-wrap">
        <div class="plan-bar-labels">
          <span style="color:var(--down)">Stop ₹6,120</span>
          <span style="color:var(--ink)">Buy ₹6,380</span>
          <span style="color:var(--up)">Target ₹7,140 (+3.0R)</span>
        </div>
        <div class="plan-bar-track">
          <div class="plan-seg-risk" style="width:25%">-4.1%</div>
          <div class="plan-seg-reward" style="width:75%">+11.9% Clear Room</div>
        </div>
      </div>
      <div class="meter-list">
        <div class="meter-row">
          <span class="meter-name">Base Tightness</span>
          <div class="meter-track"><div class="meter-fill" style="width:91%"></div></div>
          <span class="meter-val">91/100</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">Buyer Volume</span>
          <div class="meter-track"><div class="meter-fill blue" style="width:89%"></div></div>
          <span class="meter-val">89/100</span>
        </div>
      </div>
    </div>

    <div class="dash-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">SELECTED STOCK DRAWER · KAYNES</div>
          <div class="card-title">15-Minute Session &amp; Timeframe Alignment</div>
        </div>
        <span class="badge blue">3 OF 3 ALIGNED</span>
      </div>
      <div class="ste-line">Price cleared the first 15-minute high and holds above today's average price.</div>
      <svg viewBox="0 0 420 125" aria-label="15-Minute Intraday Chart">
        <line x1="16" y1="48" x2="404" y2="48" stroke="#007A50" stroke-width="1.5" stroke-dasharray="4 3"/>
        <text x="24" y="40" font-family="IBM Plex Mono" font-size="11" font-weight="700" fill="#007A50">Opening 15m High ₹5,380</text>
        <polyline points="20,88 75,52 130,62 190,46 250,38 315,32 385,26" fill="none" stroke="#1F3BFF" stroke-width="2.5"/>
        <text x="24" y="106" font-family="IBM Plex Mono" font-size="11" fill="#5C564B">Session Volume: 2.3× normal opening pace</text>
      </svg>
      <div class="meter-list">
        <div class="meter-row">
          <span class="meter-name">Weekly Trend</span>
          <div class="meter-track"><div class="meter-fill" style="width:95%"></div></div>
          <span class="meter-val">Rising</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">Daily Base</span>
          <div class="meter-track"><div class="meter-fill" style="width:88%"></div></div>
          <span class="meter-val">Tight</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">15m Session</span>
          <div class="meter-track"><div class="meter-fill blue" style="width:90%"></div></div>
          <span class="meter-val">Strong</span>
        </div>
      </div>
    </div>
  </section>
</div>
<script>
function toggleTheme() {{
  const d = document.documentElement;
  d.setAttribute('data-theme', d.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
}}
</script>
</body>
</html>
"""


def build_preview_03() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SatMaps · Visual Analytics Dashboard · EP, IPO &amp; Flow</title>
<style>{SHARED_CSS}</style>
</head>
<body>
<div class="shell">
  <header class="masthead">
    <div class="brand">
      <div class="brand-mark">
        <span></span><span></span><span class="accent"></span>
        <span></span><span class="accent"></span><span></span>
        <span class="accent"></span><span></span><span></span>
      </div>
      <div>
        <div class="brand-title">SATMAPS · CATALYST GAPS, YOUNG IPOS &amp; VOLUME FLOW</div>
        <div class="brand-sub">VISUAL COHORT ANALYTICS · ZERO TEXT BLOAT</div>
      </div>
    </div>
    <div class="nav-bar">
      <button id="tab-btn-ep" class="btn active" onclick="switchView('ep')">01 · EARNINGS GAPS (EP)</button>
      <button id="tab-btn-ipo" class="btn" onclick="switchView('ipo')">02 · YOUNG IPOS</button>
      <button id="tab-btn-flow" class="btn" onclick="switchView('flow')">03 · BUYER FLOW MAP</button>
      <button class="btn" onclick="toggleTheme()">LIGHT / DARK</button>
    </div>
  </header>

  <!-- VIEW 1: EP (EARNINGS & CATALYST GAPS) -->
  <main id="view-ep">
    <section class="dash-row-2col">
      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">SELECTED CATALYST GAP · ZENTEC</div>
            <div class="card-title">Day-1 Earnings Gap &amp; 8-Day Tight Flag Above Average Price</div>
            <div class="ste-line">Price gapped up 14.2% on 5.4× volume and held above its post-gap average.</div>
          </div>
          <span class="badge up">HOLDING GAP AVERAGE</span>
        </div>
        <svg viewBox="0 0 780 260" aria-label="ZENTEC Catalyst Gap and Post-Gap Flag Chart">
          <rect x="360" y="42" width="380" height="54" fill="rgba(0,122,80,0.09)" stroke="#007A50" stroke-width="1.5" stroke-dasharray="4 3"/>
          <text x="374" y="34" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">8-Day Post-Gap Flag · Buy Point ₹1,890</text>

          <polyline points="30,190 110,185 190,188 270,184 330,68 410,78 490,62 570,70 650,54 720,48" fill="none" stroke="#121212" stroke-width="2.5"/>
          <polyline points="330,88 410,84 490,79 570,76 650,72 720,69" fill="none" stroke="#1F3BFF" stroke-width="2.5" stroke-dasharray="5 3"/>
          <text x="530" y="116" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#1F3BFF">Average Price Since Gap Day (₹1,825)</text>

          <circle cx="330" cy="68" r="6" fill="#007A50"/>
          <text x="314" y="64" text-anchor="end" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">Day 1: +14.2% (5.4× Vol)</text>

          <rect x="105" y="224" width="16" height="16" fill="#D6D1C4"/>
          <rect x="185" y="222" width="16" height="18" fill="#D6D1C4"/>
          <rect x="265" y="226" width="16" height="14" fill="#D6D1C4"/>
          <rect x="322" y="168" width="18" height="72" fill="#007A50"/>
          <rect x="402" y="214" width="16" height="26" fill="#1F3BFF"/>
          <rect x="482" y="220" width="16" height="20" fill="#1F3BFF"/>
          <rect x="562" y="224" width="16" height="16" fill="#1F3BFF"/>
          <rect x="642" y="212" width="16" height="28" fill="#007A50"/>
        </svg>
        <div class="plan-bar-wrap">
          <div class="plan-bar-labels">
            <span style="color:var(--down)">Stop ₹1,810 (Flag Low)</span>
            <span style="color:var(--ink)">Buy ₹1,890 (Flag High)</span>
            <span style="color:var(--up)">Target ₹2,140 (+3.1R)</span>
          </div>
          <div class="plan-bar-track">
            <div class="plan-seg-risk" style="width:24%">-4.2% Risk</div>
            <div class="plan-seg-reward" style="width:76%">+13.2% Clear Room</div>
          </div>
        </div>
      </div>

      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">CATALYST COHORT RANKING</div>
            <div class="card-title">Recent Catalyst Gaps Holding Above Gap-Day Average</div>
            <div class="ste-line">Compares gap size and volume multiple for the five strongest earnings flags.</div>
          </div>
          <span class="badge blue">5 HOLDING FLAGS</span>
        </div>
        <div class="meter-list" style="margin-top:8px">
          <div class="meter-row">
            <span class="meter-name">1. ZENTEC (+14.2%)</span>
            <div class="meter-track"><div class="meter-fill" style="width:92%"></div></div>
            <span class="meter-val">5.4× Vol</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">2. NETWEB (+11.8%)</span>
            <div class="meter-track"><div class="meter-fill" style="width:84%"></div></div>
            <span class="meter-val">4.6× Vol</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">3. NEULAND (+10.4%)</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:78%"></div></div>
            <span class="meter-val">4.1× Vol</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">4. MARKSANS (+9.1%)</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:70%"></div></div>
            <span class="meter-val">3.5× Vol</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">5. SHAKTI (+8.6%)</span>
            <div class="meter-track"><div class="meter-fill warn" style="width:64%"></div></div>
            <span class="meter-val">3.1× Vol</span>
          </div>
        </div>
        <details class="ste-details">
          <summary>How this is measured</summary>
          <p>Tracks stocks that gapped up at least 8% on 3× average volume after earnings and held above their gap-day volume-weighted average price.</p>
        </details>
      </div>
    </section>

    <section class="dash-row-3col">
      <div class="plan-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">EP PLAN #1 · DEFENCE DRONES</div>
            <div class="card-title">ZENTEC · 8-Day Post-Gap Flag</div>
          </div>
          <span class="badge up">0.5% BELOW BUY</span>
        </div>
        <div class="ste-line">Price consolidated for 8 days with volume dropping 62% below gap day.</div>
        <div class="plan-bar-wrap">
          <div class="plan-bar-labels">
            <span style="color:var(--down)">Stop ₹1,810</span>
            <span style="color:var(--ink)">Buy ₹1,890</span>
            <span style="color:var(--up)">Target ₹2,140 (+3.1R)</span>
          </div>
          <div class="plan-bar-track">
            <div class="plan-seg-risk" style="width:24%">-4.2%</div>
            <div class="plan-seg-reward" style="width:76%">+13.2% Room</div>
          </div>
        </div>
      </div>

      <div class="plan-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">EP PLAN #2 · AI SERVERS</div>
            <div class="card-title">NETWEB · 6-Day Earnings Flag</div>
          </div>
          <span class="badge up">0.8% BELOW BUY</span>
        </div>
        <div class="ste-line">Holding 2.1% above its earnings-day average price on quiet pullbacks.</div>
        <div class="plan-bar-wrap">
          <div class="plan-bar-labels">
            <span style="color:var(--down)">Stop ₹2,690</span>
            <span style="color:var(--ink)">Buy ₹2,795</span>
            <span style="color:var(--up)">Target ₹3,120 (+3.1R)</span>
          </div>
          <div class="plan-bar-track">
            <div class="plan-seg-risk" style="width:24%">-3.8%</div>
            <div class="plan-seg-reward" style="width:76%">+11.6% Room</div>
          </div>
        </div>
      </div>

      <div class="plan-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">EP PLAN #3 · CDMO PHARMA</div>
            <div class="card-title">NEULAND · 10-Day High Flag</div>
          </div>
          <span class="badge blue">1.1% BELOW BUY</span>
        </div>
        <div class="ste-line">Export margin beat sparked a 4.1× volume gap followed by tight closes.</div>
        <div class="plan-bar-wrap">
          <div class="plan-bar-labels">
            <span style="color:var(--down)">Stop ₹13,400</span>
            <span style="color:var(--ink)">Buy ₹13,950</span>
            <span style="color:var(--up)">Target ₹15,600 (+3.0R)</span>
          </div>
          <div class="plan-bar-track">
            <div class="plan-seg-risk" style="width:25%">-3.9%</div>
            <div class="plan-seg-reward" style="width:75%">+11.8% Room</div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <!-- VIEW 2: IPO (YOUNG LISTINGS) -->
  <main id="view-ipo" class="hidden">
    <section class="dash-row-2col">
      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">IPO BASE &amp; SHARE UNLOCK TIMELINE · PREMIERENE</div>
            <div class="card-title">First IPO Base &amp; Anchor Investor Unlock Calendar</div>
            <div class="ste-line">Price holds 3.4% above its listing average with 12 days until the 90-day unlock.</div>
          </div>
          <span class="badge warn">90D UNLOCK IN 12 DAYS</span>
        </div>
        <svg viewBox="0 0 780 260" aria-label="IPO Base and Lock-in Timeline">
          <rect x="330" y="36" width="410" height="58" fill="rgba(31,59,255,0.08)" stroke="#1F3BFF" stroke-dasharray="4 3"/>
          <text x="345" y="28" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#1F3BFF">Primary IPO Base · Buy Point ₹1,145</text>

          <polyline points="40,145 120,82 210,55 300,72 390,48 480,68 570,45 660,52 720,42" fill="none" stroke="#121212" stroke-width="2.5"/>
          <polyline points="40,150 210,98 390,85 570,78 720,74" fill="none" stroke="#007A50" stroke-width="2" stroke-dasharray="5 3"/>
          <text x="520" y="108" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">Average Price Since Listing (₹1,092)</text>

          <!-- Bottom Lock-In Timeline Bar (Cleanly Spaced) -->
          <rect x="40" y="185" width="700" height="32" fill="#EFECE4" stroke="#121212"/>
          <rect x="40" y="185" width="330" height="32" fill="rgba(0,122,80,0.16)"/>
          <rect x="370" y="185" width="220" height="32" fill="rgba(149,83,0,0.22)"/>
          <text x="56" y="206" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">Day 30 Unlock Passed</text>
          <text x="386" y="206" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#955300">Day 78 Now → Day 90 Unlock</text>
          <text x="610" y="206" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">Day 180 Unlock</text>
        </svg>
      </div>

      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">YOUNG IPO LEADERBOARD</div>
            <div class="card-title">Distance Above Listing-Day Average Price</div>
            <div class="ste-line">Shows which recent IPOs hold comfortably above their post-listing average price.</div>
          </div>
          <span class="badge up">5 TRACKED IPOS</span>
        </div>
        <div class="meter-list" style="margin-top:8px">
          <div class="meter-row">
            <span class="meter-name">1. PREMIERENE</span>
            <div class="meter-track"><div class="meter-fill" style="width:88%"></div></div>
            <span class="meter-val">+4.8%</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">2. WAAREEENER</span>
            <div class="meter-track"><div class="meter-fill" style="width:82%"></div></div>
            <span class="meter-val">+4.1%</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">3. BHARTIHEXA</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:76%"></div></div>
            <span class="meter-val">+3.5%</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">4. TBOTEK</span>
            <div class="meter-track"><div class="meter-fill blue" style="width:68%"></div></div>
            <span class="meter-val">+2.7%</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">5. BAJAJHFL</span>
            <div class="meter-track"><div class="meter-fill warn" style="width:45%"></div></div>
            <span class="meter-val">+0.9%</span>
          </div>
        </div>
      </div>
    </section>

    <section class="dash-row-3col">
      <div class="plan-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">IPO PLAN #1 · SOLAR CELLS</div>
            <div class="card-title">PREMIERENE · 3-Wave IPO Base</div>
          </div>
          <span class="badge warn">12D TO 90D UNLOCK</span>
        </div>
        <div class="ste-line">First base after listing shows three tighter pullbacks above ₹1,092.</div>
        <div class="plan-bar-wrap">
          <div class="plan-bar-labels">
            <span style="color:var(--down)">Stop ₹1,095</span>
            <span style="color:var(--ink)">Buy ₹1,145</span>
            <span style="color:var(--up)">Target ₹1,290 (+2.9R)</span>
          </div>
          <div class="plan-bar-track">
            <div class="plan-seg-risk" style="width:26%">-4.4%</div>
            <div class="plan-seg-reward" style="width:74%">+12.7% Room</div>
          </div>
        </div>
      </div>

      <div class="plan-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">IPO PLAN #2 · SOLAR MODULES</div>
            <div class="card-title">WAAREEENER · First Tight Flag</div>
          </div>
          <span class="badge up">UNLOCK CLEAR</span>
        </div>
        <div class="ste-line">Holding 4.1% above listing average with strong institutional delivery.</div>
        <div class="plan-bar-wrap">
          <div class="plan-bar-labels">
            <span style="color:var(--down)">Stop ₹2,840</span>
            <span style="color:var(--ink)">Buy ₹2,960</span>
            <span style="color:var(--up)">Target ₹3,320 (+3.0R)</span>
          </div>
          <div class="plan-bar-track">
            <div class="plan-seg-risk" style="width:25%">-4.1%</div>
            <div class="plan-seg-reward" style="width:75%">+12.2% Room</div>
          </div>
        </div>
      </div>

      <div class="plan-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">IPO PLAN #3 · TELECOM INFRA</div>
            <div class="card-title">BHARTIHEXA · Cup Without Handle</div>
          </div>
          <span class="badge up">UNLOCK CLEAR</span>
        </div>
        <div class="ste-line">Both 30-day and 90-day anchor lock-ins are already absorbed.</div>
        <div class="plan-bar-wrap">
          <div class="plan-bar-labels">
            <span style="color:var(--down)">Stop ₹1,390</span>
            <span style="color:var(--ink)">Buy ₹1,445</span>
            <span style="color:var(--up)">Target ₹1,610 (+3.0R)</span>
          </div>
          <div class="plan-bar-track">
            <div class="plan-seg-risk" style="width:25%">-3.8%</div>
            <div class="plan-seg-reward" style="width:75%">+11.4% Room</div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <!-- VIEW 3: FLOW (PRICE TIGHTNESS VS STRENGTH SCATTER) -->
  <main id="view-flow" class="hidden">
    <section class="dash-row-2col">
      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">COMPRESSION &amp; STRENGTH MAP</div>
            <div class="card-title">Price Tightness vs Relative Strength Across Top Candidates</div>
            <div class="ste-line">Top-right stocks have both strong relative trend and quiet, tight price swings.</div>
          </div>
          <span class="badge up">PROPER RIGHT-HAND COIL AXIS</span>
        </div>
        <svg viewBox="0 0 780 280" aria-label="Flow Tightness vs Strength Scatter">
          <rect x="430" y="20" width="320" height="145" fill="rgba(0,122,80,0.09)" stroke="#007A50" stroke-dasharray="4 4"/>
          <text x="590" y="42" text-anchor="middle" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#007A50">PRIME TIGHT BREAKOUT ZONE</text>

          <line x1="55" y1="230" x2="750" y2="230" stroke="#121212" stroke-width="1.5"/>
          <line x1="55" y1="20" x2="55" y2="230" stroke="#121212" stroke-width="1.5"/>

          <circle cx="670" cy="68" r="8" fill="#007A50"/>
          <text x="654" y="72" text-anchor="end" font-size="12" font-weight="700" fill="#121212">KAYNES (RS 94)</text>

          <circle cx="615" cy="96" r="8" fill="#007A50"/>
          <text x="599" y="100" text-anchor="end" font-size="12" font-weight="700" fill="#121212">MCX (RS 96)</text>

          <circle cx="550" cy="126" r="7" fill="#1F3BFF"/>
          <text x="534" y="130" text-anchor="end" font-size="12" font-weight="700" fill="#121212">ZENTEC (RS 91)</text>

          <circle cx="230" cy="180" r="6" fill="#5C564B"/>
          <text x="246" y="184" font-size="11.5" fill="#5C564B">Loose / Wide Swings</text>

          <text x="400" y="262" text-anchor="middle" font-family="IBM Plex Mono" font-size="11.5" fill="#5C564B">← WIDE VOLATILE SWINGS | QUIET TIGHT COIL ON RIGHT →</text>
        </svg>
      </div>

      <div class="dash-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">BUYER VS SELLER VOLUME</div>
            <div class="card-title">Up-Day Volume vs Down-Day Volume (Last 20 Days)</div>
            <div class="ste-line">Measures how many recent high-volume days were up days versus down days.</div>
          </div>
          <span class="badge blue">NET BUYING</span>
        </div>
        <div class="meter-list" style="margin-top:8px">
          <div class="meter-row">
            <span class="meter-name">MCX (6 Up / 1 Down)</span>
            <div class="meter-track"><div class="meter-fill" style="width:86%"></div></div>
            <span class="meter-val">86% Up</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">KAYNES (5 Up / 1 Down)</span>
            <div class="meter-track"><div class="meter-fill" style="width:83%"></div></div>
            <span class="meter-val">83% Up</span>
          </div>
          <div class="meter-row">
            <span class="meter-name">ZENTEC (4 Up / 0 Down)</span>
            <div class="meter-track"><div class="meter-fill" style="width:94%"></div></div>
            <span class="meter-val">100% Up</span>
          </div>
        </div>
      </div>
    </section>

    <section class="dash-row-3col">
      <div class="theme-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">TIGHTEST COIL #1</div>
            <div class="card-title">KAYNES · Weekly Range 3.8%</div>
          </div>
          <span class="badge up">QUIET DRY-UP</span>
        </div>
        <div class="ste-line">10-day volume dropped 42% below average as price held near ₹5,400.</div>
      </div>
      <div class="theme-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">TIGHTEST COIL #2</div>
            <div class="card-title">MCX · Weekly Range 4.1%</div>
          </div>
          <span class="badge up">6 UP SURGES</span>
        </div>
        <div class="ste-line">Six institutional volume bursts in 20 days with only one down day.</div>
      </div>
      <div class="theme-card">
        <div class="card-head">
          <div>
            <div class="card-kicker">TIGHTEST COIL #3</div>
            <div class="card-title">GEVT&amp;D · Weekly Range 4.4%</div>
          </div>
          <span class="badge blue">NEAR PIVOT</span>
        </div>
        <div class="ste-line">Trading within 0.7% of its buy point with zero distribution days.</div>
      </div>
    </section>
  </main>
</div>
<script>
function switchView(v) {{
  ['ep', 'ipo', 'flow'].forEach(k => {{
    document.getElementById('view-' + k).classList.toggle('hidden', k !== v);
    document.getElementById('tab-btn-' + k).classList.toggle('active', k === v);
  }});
}}
function toggleTheme() {{
  const d = document.documentElement;
  d.setAttribute('data-theme', d.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
}}
</script>
</body>
</html>
"""


def build_preview_04() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SatMaps · Visual Analytics Dashboard · AI Advisor Scorecard</title>
<style>{SHARED_CSS}</style>
</head>
<body>
<div class="shell">
  <header class="masthead">
    <div class="brand">
      <div class="brand-mark">
        <span></span><span></span><span class="accent"></span>
        <span></span><span class="accent"></span><span></span>
        <span class="accent"></span><span></span><span></span>
      </div>
      <div>
        <div class="brand-title">SATMAPS · AI TRADE PLAN SCORECARD · KAYNES</div>
        <div class="brand-sub">PLAIN-LANGUAGE STE100 DECISION DASHBOARD · EOD 2026-10-16</div>
      </div>
    </div>
    <div class="nav-bar">
      <button class="btn active">KAYNES (SCORE 90/100)</button>
      <button class="btn">MCX (SCORE 89/100)</button>
      <button class="btn">ZENTEC (SCORE 86/100)</button>
      <button class="btn" onclick="toggleTheme()">LIGHT / DARK</button>
    </div>
  </header>

  <!-- TOP VERDICT KPI STRIP -->
  <section class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-label">ACTION VERDICT</span>
        <span class="badge blue">WATCH NEAR BUY</span>
      </div>
      <div class="kpi-val">Buy @ ₹5,420</div>
      <div class="ste-line">Wait for price to cross ₹5,420 on 1.5× normal volume before buying.</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-label">STOP LOSS LEVEL</span>
        <span class="badge down">-3.8% RISK</span>
      </div>
      <div class="kpi-val">Stop @ ₹5,215</div>
      <div class="ste-line">Exit immediately if price closes below the last pullback low at ₹5,215.</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-label">REWARD VS RISK</span>
        <span class="badge up">3.4 TO 1</span>
      </div>
      <div class="kpi-val">Target ₹6,117</div>
      <div class="ste-line">First major overhead resistance sits 12.9% higher at ₹6,117.</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-label">POSITION SIZE</span>
        <span class="badge up">0.75% RISK</span>
      </div>
      <div class="kpi-val">365 Shares</div>
      <div class="ste-line">Risks ₹75,000 on a ₹1 Cr portfolio if stopped out at ₹5,215.</div>
    </div>
  </section>

  <!-- 2x2 VISUAL DECISION ANALYTICS GRID -->
  <section class="dash-row-equal">
    <div class="dash-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">PANEL A · SETUP QUALITY SCORECARD</div>
          <div class="card-title">Four-Factor Visual Readiness Score (90 / 100)</div>
          <div class="ste-line">Scores chart tightness, group strength, earnings quality, and clear upside room.</div>
        </div>
        <span class="badge up">4 OF 4 STRONG</span>
      </div>
      <div class="meter-list" style="margin-top:8px">
        <div class="meter-row">
          <span class="meter-name">1. Trend &amp; Group Rank</span>
          <div class="meter-track"><div class="meter-fill" style="width:94%"></div></div>
          <span class="meter-val">94 / 100</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">2. Base Tightness</span>
          <div class="meter-track"><div class="meter-fill" style="width:88%"></div></div>
          <span class="meter-val">88 / 100</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">3. Earnings Quality</span>
          <div class="meter-track"><div class="meter-fill blue" style="width:92%"></div></div>
          <span class="meter-val">92 / 100</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">4. Upside Room (3.4R)</span>
          <div class="meter-track"><div class="meter-fill" style="width:86%"></div></div>
          <span class="meter-val">86 / 100</span>
        </div>
      </div>
      <div class="plan-bar-wrap" style="margin-top:8px">
        <div class="plan-bar-labels">
          <span style="color:var(--down)">Stop ₹5,215 (-1R)</span>
          <span style="color:var(--ink)">Buy ₹5,420 (0R)</span>
          <span style="color:var(--up)">Target ₹6,117 (+3.4R)</span>
        </div>
        <div class="plan-bar-track">
          <div class="plan-seg-risk" style="width:23%">-3.8%</div>
          <div class="plan-seg-reward" style="width:77%">+12.9% Upside</div>
        </div>
      </div>
    </div>

    <div class="dash-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">PANEL B · SUPPLY &amp; RESISTANCE PROFILE</div>
          <div class="card-title">Trading Volume by Price Level</div>
          <div class="ste-line">Low volume above ₹5,420 means few trapped sellers block the path to ₹6,117.</div>
        </div>
        <span class="badge blue">LIGHT OVERHEAD SUPPLY</span>
      </div>
      <svg viewBox="0 0 660 220" aria-label="Volume by Price Supply Chart">
        <text x="16" y="24" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">PRICE ZONE</text>
        <text x="190" y="24" font-family="IBM Plex Mono" font-size="11.5" font-weight="700" fill="#5C564B">PAST VOLUME TRADED AT THIS PRICE</text>
        <line x1="16" y1="34" x2="644" y2="34" stroke="#D6D1C4" stroke-width="1.5"/>

        <text x="16" y="66" font-family="IBM Plex Mono" font-size="12" fill="#007A50">₹5,800 – ₹6,117</text>
        <rect x="190" y="52" width="75" height="18" fill="rgba(0,122,80,0.35)"/>
        <text x="275" y="66" font-size="12" font-weight="700" fill="#007A50">Very Light Supply (Clear Path)</text>

        <text x="16" y="106" font-family="IBM Plex Mono" font-size="12" fill="#007A50">₹5,420 – ₹5,800</text>
        <rect x="190" y="92" width="95" height="18" fill="rgba(0,122,80,0.35)"/>
        <text x="295" y="106" font-size="12" font-weight="700" fill="#007A50">Light Supply Above Buy Point</text>

        <text x="16" y="146" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">₹5,215 – ₹5,420</text>
        <rect x="190" y="132" width="290" height="18" fill="#1F3BFF"/>
        <text x="490" y="146" font-size="12" font-weight="700" fill="#1F3BFF">Current Tight Base Support</text>

        <text x="16" y="186" font-family="IBM Plex Mono" font-size="12" fill="#5C564B">₹4,900 – ₹5,215</text>
        <rect x="190" y="172" width="230" height="18" fill="#D6D1C4"/>
        <text x="430" y="186" font-size="12" fill="#5C564B">50-Day Average Support Floor</text>
      </svg>
    </div>
  </section>

  <section class="dash-row-equal">
    <div class="dash-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">PANEL C · EARNINGS &amp; SALES GROWTH</div>
          <div class="card-title">Quarterly Operating Profit Growth (₹ Cr)</div>
          <div class="ste-line">Operating profit rose 41% year-over-year, driven by core orders rather than one-off income.</div>
        </div>
        <span class="badge up">CORE PROFIT +41% YoY</span>
      </div>
      <svg viewBox="0 0 660 200" aria-label="Quarterly Operating Profit Bar Chart">
        <line x1="50" y1="160" x2="620" y2="160" stroke="#121212" stroke-width="1.5"/>

        <rect x="95" y="102" width="68" height="58" fill="#D6D1C4"/>
        <text x="129" y="94" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#5C564B">₹68 Cr</text>
        <text x="129" y="182" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" fill="#5C564B">Q2 FY25</text>

        <rect x="235" y="88" width="68" height="72" fill="#D6D1C4"/>
        <text x="269" y="80" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#5C564B">₹79 Cr</text>
        <text x="269" y="182" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" fill="#5C564B">Q3 FY25</text>

        <rect x="375" y="72" width="68" height="88" fill="#1F3BFF"/>
        <text x="409" y="64" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#1F3BFF">₹88 Cr</text>
        <text x="409" y="182" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" fill="#121212">Q1 FY26</text>

        <rect x="515" y="48" width="68" height="112" fill="#007A50"/>
        <text x="549" y="40" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">₹96 Cr</text>
        <text x="549" y="182" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" font-weight="700" fill="#007A50">Q2 FY26</text>
      </svg>
    </div>

    <div class="dash-card">
      <div class="card-head">
        <div>
          <div class="card-kicker">PANEL D · SESSION TIMING GUIDE</div>
          <div class="card-title">How to Execute This Plan Across the Trading Day</div>
          <div class="ste-line">Follow three simple volume and price rules during market hours.</div>
        </div>
        <span class="badge blue">3 SESSION RULES</span>
      </div>
      <div class="meter-list" style="margin-top:8px">
        <div class="meter-row">
          <span class="meter-name">09:15 – 09:45 Open</span>
          <div class="meter-track"><div class="meter-fill" style="width:90%"></div></div>
          <span class="meter-val">Buy &gt; ₹5,420</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">11:00 – 13:30 Midday</span>
          <div class="meter-track"><div class="meter-fill warn" style="width:45%"></div></div>
          <span class="meter-val">Skip Low Vol</span>
        </div>
        <div class="meter-row">
          <span class="meter-name">14:30 – 15:30 Close</span>
          <div class="meter-track"><div class="meter-fill blue" style="width:88%"></div></div>
          <span class="meter-val">Hold Top 25%</span>
        </div>
      </div>
      <details class="ste-details">
        <summary>How this is measured</summary>
        <p>Breakouts that occur in the first 30 minutes or final hour on 1.5× volume hold their gains twice as often as midday breakouts.</p>
      </details>
    </div>
  </section>
</div>
<script>
function toggleTheme() {{
  const d = document.documentElement;
  d.setAttribute('data-theme', d.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
}}
</script>
</body>
</html>
"""


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "preview_01_today_and_map_visual.html": build_preview_01(),
        "preview_02_setups_and_gate_explorer.html": build_preview_02(),
        "preview_03_ep_ipo_and_flow_visual.html": build_preview_03(),
        "preview_04_ai_advisor_and_polymorphic_copilot.html": build_preview_04(),
    }
    for name, html in files.items():
        out = PREVIEW_DIR / name
        out.write_text(html, encoding="utf-8")
        print(f"Wrote {out} ({len(html.splitlines())} lines)")


if __name__ == "__main__":
    main()
