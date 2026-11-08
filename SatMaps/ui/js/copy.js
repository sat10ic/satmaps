/* ui/js/copy.js — A.1: the ONE hover micro-copy registry (owner-directed 2026-09-22).
 *
 * Two layers, one registry, so a tag and its read-instruction can never drift apart:
 *   what  — "what is this": one plain-language line for a tag / badge / pill / glyph
 *   how   — "how to read it": the decipher line, placed at the element's READ
 *           location (layer pill, layer note, strip label, card meter)
 *   source— where the definition comes from: ours, ported (and from what), or a
 *           builder-published field. Stated so a reader knows what is our formula.
 *
 * Access:
 *   window.SATMapsCopy.terms            the registry, keyed once per term
 *   window.SATMapsCopy.title(key,extra) -> "<what> · <extra>\n<how>" (or what\nhow)
 *   window.copyTitle(key, extra)        the same string, global helper
 *   window.copyAttrs(key, extra)        -> ` data-explain="key" title="…"` for HTML
 *
 * Rules the copy obeys (V1_MASTER §3, BUILD_GUIDE §3.2):
 *   · plain words, no jargon inside an explanation, no sentence the data did not write;
 *   · every number keeps its unit, its window and its n;
 *   · short: every field is ≤ 120 characters (tools/tooltip_audit.cjs asserts it);
 *   · ONE definition per term — every surface references the key, never re-words it.
 *
 * This file is inlined by build_theme_matrix.py FIRST in the scripts bundle (before
 * every consumer: chart_tv / heatmap / breadth_flow / breadth_command / card / app.js)
 * and defines nothing but the registry + the two helpers.
 */
(function (root) {
  "use strict";

  // Every entry: { what, how, source }. Keys are stable — elements reference them.
  var TERMS = {

    /* =====================================================================
       1. header, tape, switcher, chrome
       ===================================================================== */

    "hdr-period": {
      what: "the return window the whole map is measured over",
      how: "today · 3D · 5D · 7D · 14D · 1M (21 sessions) · 3M (63) · 6M (126) — changing it re-measures every tile, chip and rank.",
      source: "ours",
    },
    "hdr-view": {
      what: "the view switcher — which screen the tool shows",
      how: "Choose a screen: Breadth, Matrix, Cards, Flow, RRG, Radar, or Track record.",
      source: "ours",
    },
    "view-breadth": {
      what: "Breadth — the screen for market participation",
      how: "Move the date control to review a session. Every measure on this screen uses the selected date.",
      source: "ours",
    },
    "view-matrix": {
      what: "Matrix — sectors and industries in a sortable table",
      how: "Each row is one sector or industry. Choose a field to sort the rows. The median return sets the rank.",
      source: "ours",
    },
    "view-cards": {
      what: "cards — the stock cards, one per shortlist name",
      how: "Each card shows a name, chart, plan, measures, and available actions.",
      source: "ours",
    },
    "view-flow": {
      what: "Flow — stock returns and traded value by sector",
      how: "Each dot is a stock. Height shows return for this period; size shows traded value. Select a sector to list its stocks.",
      source: "ours",
    },
    "view-rrg": {
      what: "RRG — Relative Rotation Graph",
      how: "The graph compares each sector with the equal-weight market series. Its axes show relative strength and momentum.",
      source: "ported (standard RRG quadrant read)",
    },
    "view-radar": {
      what: "radar — the setup grid",
      how: "This screen lists names by setup family and strength. A name can have more than one setup.",
      source: "ours",
    },
    "view-track": {
      what: "Track record — past calls published by this tool",
      how: "Each date lists its names and returns. A return that is not ready reads Open, not 0.",
      source: "ours",
    },
    "view-datahealth": {
      what: "Data health — status of the files and checks used by this tool",
      how: "Read each source and check as reported. A missing or failed check is not a pass.",
      source: "ours",
    },
    "view-lab": {
      what: "Lab — research studies and their evidence",
      how: "Read the study scope and source dates. This screen does not provide live signals.",
      source: "ours",
    },
    "view-menu": {
      what: "View options — sort, color, card size, focus, and replay",
      how: "These options change the display. They do not change which names are in the data.",
      source: "ours",
    },
    "live-pill": {
      what: "Market data status",
      how: "Offline means this screen uses end-of-day data. No live price feed is active.",
      source: "ours",
    },
    "stepper": {
      what: "the four legacy navigation steps",
      how: "1 Tonight (brief and shortlist) · 2 Map (sectors) · 3 Stock story (one plan) · 4 Watchlist (pre-market list)",
      source: "ours",
    },
    "filterbar": {
      what: "map filters — which stocks the map is allowed to draw",
      how: "Choose a market group, traded-value floor, futures and options, ETFs, or a sector. The header shows the filtered count.",
      source: "ours",
    },
    "themeribbon": {
      what: "the theme ribbon — the leading themes tonight",
      how: "one pill per leading theme; click a pill to scroll to that theme's card on the map.",
      source: "ours",
    },
    "themepill": {
      what: "Theme summary — group relative strength and a volume ratio",
      how: "RS = relative strength. +N pp = N points above market over 20 sessions. N× Vol = median volume / its 20-session average.",
      source: "ours (reactor mark: builder activity score)",
    },
    "hudpill-rs": {
      what: "RS — relative strength compared with the index, in percentage points",
      how: "RS compares return with the index. +5 pp over 63 sessions = 5 percentage points above the index return.",
      source: "ours",
    },
    "hudpill-breadth": {
      what: "b — the share of this theme's names that closed up today, %",
      how: "today only; the three-month comparison sits in the RS pill beside it.",
      source: "ours",
    },
    "hudpill-turnover": {
      what: "Today's traded value in ₹ crore and the theme's volume ratio",
      how: "1.5× means median member volume was 1.5 times its 20-session average. ₹ crore is the theme's total traded value today.",
      source: "ours",
    },
    "hudpill-reactor": {
      what: "reactor — the theme's median member activity score",
      how: "1.0 = a normal day for the median member · higher = louder · it marks where size is working, it is not an entry",
      source: "builder-published activity score",
    },
    "hudpill-median": {
      what: "median move of this theme's names, %",
      how: "half its names moved more, half less; the window is the superscript.",
      source: "ours",
    },
    "sec-rank-pill": {
      what: "sector rank tonight — #1 is the strongest sector on this screen",
      how: "ranked by the median move of its names over the window, across the sectors shown — not the whole market.",
      source: "ours",
    },
    "sec-pills": {
      what: "sector jump rail — one button per leading sector",
      how: "each button scrolls to that sector's card; the rail is empty until the map render fills it — nothing is faked",
      source: "ours",
    },
    "setup-badge": {
      what: "setups — how many published setups this theme carries tonight",
      how: "recomputed every session; clicking filters the radar to this theme.",
      source: "ours",
    },
    "map-chip": {
      what: "map tile — one stock: colour = its move today, box size = traded value",
      how: "hover for price, swing Z, rVol and 20-day ADTV · click opens the stock story.",
      source: "ours",
    },
    "badge-legend": {
      what: "badge weight legend — outline = description, filled = a state",
      how: "outline: catalyst, delivery, tags, age · filled: NEW tonight, a hazard, cap-bound size, the rotation token",
      source: "ours",
    },
    "tl-lights": {
      what: "four lights, always in this order: L liquidity · T trend · B base · E event risk",
      how: "● pass · ◐ caution · ○ fail · ⊘ unknown — shape and letter both carry the state, so it reads without colour.",
      source: "ours",
    },
    "map-legend": {
      what: "map legend — how to read the tiles and the traffic lights",
      how: "tile colour is the move over the chosen window; L T B E = liquidity, trend, base, event risk, in that order",
      source: "ours",
    },
    "impact-pill": {
      what: "Liquidity impact count for names in this data",
      how: "The count compares planned position size with 1% of each stock's average daily traded value (ADTV).",
      source: "ours",
    },

    /* ---- the tape (header strip of market numbers) ---- */
    "tape-netbreadth": {
      what: "net breadth — advancers minus decliners as one number, scaled to the universe",
      how: "positive = more stocks rose than fell today; it is the raw material of every other breadth gauge on this strip.",
      source: "ours (adv% − dec% over the traded universe)",
    },
    "tape-advdec": {
      what: "the raw count: stocks that closed up vs closed down today",
      how: "the count, not a percentage — read it beside net breadth to see how one-sided the day really was.",
      source: "ours",
    },
    "tape-breadth50": {
      what: "share of all traded stocks above their 50-day (quarterly) average price",
      how: "above 50% the typical stock is in an uptrend; this is the series the regime word and its flip are keyed to.",
      source: "ours",
    },
    "tape-slope5d": {
      what: "how much the 50-day breadth reading moved in the last 5 sessions (pp)",
      how: "sharp drops matter more than the level: fast deterioration is when the tool turns defensive.",
      source: "ours",
    },
    "tape-above20200": {
      what: "share of stocks above their 20-day and 200-day average price",
      how: "20d = the swing line (new entries work best above about half) · 200d low = a damaged market, rallies are repairs",
      source: "ours",
    },
    "tape-nhnnl": {
      what: "net new highs minus new lows over six months, as a share of the stock universe",
      how: "A negative value while the index rises means fewer stocks lead the rise.",
      source: "ours",
    },
    "tape-volratio": {
      what: "universe turnover today vs its recent norm",
      how: "Compares today's traded value with its recent level. 1.0× is a normal session.",
      source: "ours",
    },
    "tape-medrvol": {
      what: "the median stock's volume today vs its own 20-day average volume",
      how: "1.0x is a normal day; 1.5x means the typical stock traded half again as much as usual.",
      source: "ours",
    },
    "tape-surge": {
      what: "number of stocks with volume at least 2× their normal level today",
      how: "This count shows high volume. A strong or weak close describes price; it does not identify who traded.",
      source: "ours",
    },
    "tape-actvsurge": {
      what: "abnormal-activity events today — order sizes and delivery both jumped",
      how: "A = closed strong; D = closed weak. These describe price action, not trader intent. The named industry has most events.",
      source: "builder-published activity roll",
    },
    "tape-atrp": {
      what: "median average true range (ATR) as a percent of price",
      how: "ATR includes gaps from the prior close. A higher value means a larger typical daily range; it does not set a stop.",
      source: "ours",
    },
    "tape-dispersion": {
      what: "how spread out today's stock returns are (percentage points)",
      how: "high dispersion = stock-picking conditions · near zero = everything moving together on macro flow.",
      source: "ours",
    },
    "tape-volstate": {
      what: "the tool's one-word summary of the volume regime",
      how: "quiet / normal / active / climax — it sets how today's action should be read, it is not a signal.",
      source: "ours",
    },
    "tape-spark": {
      what: "the 50-day breadth line over the last 60 sessions",
      how: "the dot at the right edge is today's reading; the shape shows whether participation is building or draining.",
      source: "ours",
    },
    "tape-flip": {
      what: "how long ago the market regime flipped, and on which session",
      how: "the regime word is re-derived every session; the flip date is the session the current word started.",
      source: "ours",
    },
    /* V1-C (2026-10-07, amateur-comprehension pass): these two entries were the only
       place "EP" and "n" were explained, and the reader had to open the explain panel
       to reach them. Both now spell the term out where it is used. Same measure, same
       method, same source — no number changes. */
    "tape-baserate": {
      what: "the baseline rate: how episodic pivot (EP) setups like tonight's resolved in this market state before",
      how: "measured across the snapshot history the tool holds. A small case count is printed as insufficient history and is never guessed.",
      source: "ours (measured over held history)",
    },
    "tape-method": {
      what: "the method behind the baseline rate",
      how: "An episodic pivot setup succeeds when the close three sessions after the pivot is still above the pivot trigger. Measured across the snapshots the tool holds.",
      source: "ours",
    },

    /* =====================================================================
       2. the card (ui/js/card.js) — tags, badges, meters, strip
       ===================================================================== */

    "badge-new": {
      what: "NEW · d1 — the first session this setup is on the shortlist",
      how: "the shortlist is rebuilt every session; d1 is the session it first appears, not a freshness claim about the news.",
      source: "ours",
    },
    "badge-age": {
      what: "d<n> — a carried-over setup, day n on the shortlist",
      how: "the plan's levels are re-derived every session; only the carry-over is old.",
      source: "ours",
    },
    "badge-thrust": {
      what: "institutional thrust — volume ≥2× its 20-day median and the day's range ≥1.5× its 20-day average",
      how: "a burst of size, not a trigger: the entry is still the plan's pivot.",
      source: "ported (Burst Power.txt) + ours",
    },
    "badge-coiled": {
      what: "coiled base — RMV ≤15, the tightest recent 20-session behaviour",
      how: "tight readings precede breakouts, they are not entries: wait for the pivot.",
      source: "ported (RMV, Triyambak rmv.txt)",
    },
    "badge-ss": {
      what: "Strong Start — opened up and never dipped meaningfully below yesterday's close",
      how: "one session's behaviour · a flag, not a trigger — the entry stays the plan's pivot.",
      source: "ours",
    },
    "badge-uc": {
      what: "!UC — upper-circuit risk: the move is pressing the exchange's circuit band",
      how: "on a lock you fill at the cap with no sellers left and the stop does not execute — size down or wait for the unlock.",
      source: "exchange rule",
    },
    "badge-reactor": {
      what: "reactor ≥1.8 — today's turnover is at least 1.8× this stock's 20-session median turnover",
      how: "a burst of real money: fuel for the plan, not an entry.",
      source: "builder-published activity score",
    },
    "badge-rvol": {
      what: "rVol — today's volume divided by its 20-day median volume",
      how: "The badge shows the ratio. ≥2× is unusually high volume; one high-volume day is not a trend.",
      source: "ours",
    },
    "badge-hazard-t2t": {
      what: "T2T — trade-to-trade, BE series: 100% of trades require delivery",
      how: "You cannot exit on the same day. Size for a hold of at least one session.",
      source: "exchange rule",
    },
    "badge-hazard-circuit": {
      what: "reported price-band tag — the payload does not verify an official exchange limit",
      how: "A band tag does not prove a lock. Wait for confirmed exchange status before you treat a stop as unfillable.",
      source: "builder/payload tag; exchange status unverified",
    },
    "badge-hazard-illiquid": {
      what: "ILLIQ / THIN — 20-day ADTV below this screen's floor",
      how: "impact cost works against you on entry and exit; the row is dimmed, not removed.",
      source: "ours",
    },
    "thin-tag": {
      what: "thin — 20-day traded value below the slice floor",
      how: "ADTV = average daily traded value over the last 20 sessions; the row is dimmed, not removed.",
      source: "ours",
    },
    "thin-tag-young": {
      what: "no ADTV yet — fewer than 21 sessions on the exchange",
      how: "a 20-day average needs 20 sessions of history; the row is not hidden for it.",
      source: "ours",
    },
    "ss": {
      what: "Strong Start (star) — opened up and never dipped meaningfully below yesterday's close",
      how: "one session's behaviour · a flag, not a trigger — the entry stays the plan's pivot.",
      source: "ours",
    },
    "rc-rank": {
      what: "rank — position in THIS list tonight",
      how: "not a universe rank: it orders only the names shown in this column.",
      source: "ours",
    },
    "rc-px": {
      what: "last traded price, ₹",
      how: "the close of the latest session in this file.",
      source: "ours",
    },
    "rc-chg": {
      what: "change on the day, % (close vs previous close)",
      how: "one session; the RS63 cell beside it carries the three-month comparison.",
      source: "ours",
    },
    "ctx-line": {
      what: "one line of context: industry · theme rank and rotation · the chart pattern the plan came from",
      how: "the theme rank is over 63-session RS; the arrow is the 5-day rotation, not a forecast.",
      source: "ours",
    },
    "sc-theme": {
      what: "theme rank and its 5-day rotation",
      how: "63-session RS rank; arrow = 5-session change. ACCEL = stronger; FADE = weaker; DETER = weakening.",
      source: "ours",
    },
    "sc-pattern": {
      what: "the chart pattern this plan came from",
      how: "the pattern name is published per row; it describes the base the trigger sits on, not a prediction.",
      source: "builder-published pattern name",
    },
    "sc-catalyst": {
      what: "catalyst — what caused the episode this plan comes from",
      how: "results Qn = the earnings print · +ND = a drift window after it · unverified = the exchange has not confirmed a filing.",
      source: "ours (exchange filings)",
    },
    "sc-delivery": {
      what: "delivery — the share of traded shares actually taken for delivery",
      how: "strong = above this stock's own 20-day average · weak = well below it; it tells you whether buyers held or flipped.",
      source: "ours (bhavcopy delivery data)",
    },
    "mini-candles": {
      what: "the last 40 real sessions of this stock, drawn to scale",
      how: "dashed blue = the trigger · dashed red = the stop · no bar is synthesised: with no stored history the block is left out",
      source: "ours",
    },
    "strip-g1": {
      what: "geometry strip — stop ◄ price ► trigger, each gap in ADR units",
      how: "ADR = one normal day's travel (20-session average range) · 1.0 ADR = a normal day · the trigger is the plan's pivot.",
      source: "ours (levels.js planStopAdr)",
    },
    "conseq": {
      what: "the only line on the card that shows money at stake",
      how: "risk = shares × (trigger − stop) at this app's capital and risk settings · 'if locked −5%' is the locked worst case",
      source: "ours (levels.js)",
    },
    "why-size": {
      what: "why this many shares",
      how: "the binding constraint is named — risk budget, exposure cap or stop width; change capital in Settings and it moves",
      source: "ours (levels.js)",
    },
    "size-pill": {
      what: "how this position's size was decided",
      how: "risk-bound = risk budget · cap-bound = exposure cap · refused = stop bands refused · YOUNG = under 50 sessions listed",
      source: "ours",
    },
    "tp-dist": {
      what: "a distance line — how far price is from the trigger, the stop's width in ADR, or the reward:risk",
      how: "ADR = one normal day's travel (20-session average range) · R:R below 1 means the stop is wider than the target.",
      source: "ours",
    },
    "meters": {
      what: "four meters: stop room · cleanliness · liquidity · quality (Q)",
      how: "each meter reads against named bands (ADR, chopscore, ₹) — hover one meter for its own numbers and bands.",
      source: "ours",
    },
    "meter-stop": {
      what: "stop room — how far your entry sits from the stop, in normal days' moves (ADR)",
      how: "≥1.5 roomy · 1.0–1.5 OK · 0.75–1.0 tight · <0.75 inside noise: a stop that close sits inside the day's own noise",
      source: "ours",
    },
    "meter-clean": {
      what: "cleanliness — this row's chopscore: how much of the last 20 sessions closed inside the previous bar's range",
      how: "<50 clean · 50–60 moderate · ≥60 choppy; a dash means the payload carries no chopscore, so it is unknown, not clean",
      source: "builder-published chopscore",
    },
    "meter-liq": {
      what: "liquidity — the position's value against 1% of the stock's 20-day ADTV",
      how: "≤25% of that line is deep · ≤100% OK · >100% thin: the position alone is more than a normal day's 1%.",
      source: "ours",
    },
    "meter-quality": {
      what: "Q — the confidence score 0–100 with how many of its 8 inputs exist (@n/8)",
      how: "70+ strong · 40–69 fair · <40 weak · @n/8 is coverage: a high Q on @4/8 rests on half the inputs.",
      source: "builder-published quality score",
    },
    "sc-stat-rs63": {
      what: "RS63 — this stock's return percentile over the last 63 sessions (about 3 months)",
      how: "top 5% = it beat 95 of every 100 traded names over the window; the same figure the drawer prints as Top n%.",
      source: "ours",
    },
    "sc-stat-rvol20": {
      what: "rVol — today's volume ÷ this stock's own 20-day median volume",
      how: "1x is a normal day · 2x is unusual participation · 5x is a burst; one loud day is not a trend.",
      source: "ours",
    },
    "sc-stat-adr20": {
      what: "ADR — the average daily range over the last 20 sessions, % of price",
      how: "one normal day's travel: it is the ruler the stop width and the stop-room meter are measured in.",
      source: "ours",
    },
    "sc-stat-adtv20": {
      what: "ADTV — average daily traded value over the last 20 sessions",
      how: "it sets the liquidity light and the fill-risk meter: the thin rows are the ones you cannot exit cleanly.",
      source: "ours",
    },
    "sc-plan-none": {
      what: "no plan for this row — nothing is invented",
      how: "the plan block carries the plan's own refusal reason instead of a bare dash; read that line, it is the reason.",
      source: "ours",
    },
    "sc-plan-wait": {
      what: "the plan is waiting: price ran past the trigger's chase band",
      how: "extended = price ran past the trigger · wait for a pullback or a new base; the plan re-arms above it",
      source: "ours (levels.js entryState)",
    },
    "sc-entry-flag": {
      what: "entry state — where price sits vs the plan's trigger",
      how: "at = at the pivot · extended / chase = past the chase band, so the plan is re-planned; the stop stays structural",
      source: "ours",
    },
    "sc-ladder": {
      what: "the R-ladder: 1R / 2R / 3R and the first overhead level",
      how: "1R = entry + one risk unit (entry − stop); 2R/3R double and triple it. First overhead = the first resistance, in R.",
      source: "ours (addendum §2.4; levels.js planLadderLine)",
    },
    "sc-btn-watch": {
      what: "Watch — add this symbol to the watchlist",
      how: "the watchlist is the same list the chart workspace and step 4 use; it is stored in this browser only.",
      source: "ours",
    },
    "sc-btn-act": {
      what: "Act — open the full trade plan and chart for this name",
      how: "opens the chart workspace: the plan levels, the sizing calculator and the catalyst card for this symbol.",
      source: "ours",
    },
    "sc-btn-skip": {
      what: "Skip — hide this card for the rest of the session",
      how: "nothing is deleted and nothing is written to the data; the card returns on the next page load.",
      source: "ours",
    },
    "sc-btn-expand": {
      what: "expand chart — grow the mini-chart into the full workspace",
      how: "the canvas grows, the candles do not change: the same stored bars are drawn at full size.",
      source: "ours",
    },
    "sc-chart-off": {
      what: "the chart row could not be drawn",
      how: "the reason is printed in full: withheld geometry, no stored candles for this symbol, or the store has not decoded yet.",
      source: "ours",
    },

    /* =====================================================================
       3. the chart workspace (ui/js/chart_tv.js) — layer pills and read sites
       ===================================================================== */

    "pill-ema": {
      what: "EMA 10/20 — exponential moving averages of closing prices",
      how: "Each average gives more weight to recent closes. Price above a rising 10-EMA means the short trend is up.",
      source: "ours (indicators.js calculateEMA)",
    },
    "pill-base": {
      what: "base box — the consolidation the plan's trigger comes from",
      how: "base start → pivot, with depth % and weeks, 60 sessions max · context, not a trigger: the pivot is the trigger.",
      source: "ours",
    },
    "pill-plan": {
      what: "risk/reward plan — trigger, stop and target drawn as dashed price lines",
      how: "Reward-to-risk compares target distance with stop distance. Below 1, the plan says skip. A refused plan draws no lines.",
      source: "ours (levels.js computeLevels)",
    },
    "pill-vol": {
      what: "volume bars plus pocket-pivot marks",
      how: "PP marks an up-day whose volume beat the recent down-days: quiet accumulation, never a trigger by itself.",
      source: "ported (pocket pivot, Morales-style) + ours",
    },
    "pill-grid": {
      what: "horizontal price grid — reference lines only",
      how: "purely visual spacing; it carries no levels of its own.",
      source: "ours",
    },
    "pill-tightzones": {
      what: "tight zones — the windows where RMV ran ≤15 (compression)",
      how: "drawn hatched, display-only · a tight zone is a setup condition, not an entry: the pivot is the trigger.",
      source: "ported (RMV, Triyambak rmv.txt)",
    },
    "pill-squeezedots": {
      what: "TTM Squeeze dots — sessions where the Bollinger bands sat inside the Keltner channel",
      how: "slate dot = squeezed · amber = the release day · direction unknown until it fires: feeds 'be ready', never an entry",
      source: "ported (TTM Squeeze, Carter)",
    },
    "pill-donchian20": {
      what: "Donchian 20 — the 20-day high/low channel",
      how: "a close outside marks a breakout · no lookahead under 20 bars · feeds 'the base is being left', not an entry",
      source: "standard indicator, computed here",
    },
    "pill-stagew": {
      what: "Weinstein stage (weekly) — where the stock sits in its own cycle",
      how: "1 basing · 2 advancing (above a rising 150-day MA) · 3 topping · 4 declining · stage 2 from a tight base is tradeable",
      source: "ported (Weinstein stage analysis) · NOT WIRED in this build",
    },
    "pill-wibwtc": {
      what: "WIB / 3WTC — weekly contraction markers",
      how: "WIB = this week's range inside last week's · 3WTC = three weekly closes within 1.5% · contraction, not a trigger.",
      source: "ported (weekly inside bar / three-weeks-tight) · NOT WIRED in this build",
    },
    "cw-layer-note": {
      what: "layer note — a layer is switched on but cannot draw",
      how: "the note names the missing input; it is the honest reason, and the layer stays on so the state is not silently lost.",
      source: "ours",
    },
    "cw-layer-label-squeezedots": {
      what: "squeeze rail label — which dot means what",
      how: "slate 3px dot = the squeeze was on that session · amber 4px dot = the release day · read left to right, oldest first",
      source: "ported (TTM Squeeze, Carter)",
    },
    "cw-hud": {
      what: "HUD — the bar under the crosshair: date · OHLC · volume · 10/20 EMA and AVWAP",
      how: "follows the pointer and keeps the last values on leave; ₹— means no value for that field, never a zero",
      source: "ours",
    },
    "cw-hud-ema": {
      what: "the 10-EMA, 20-EMA and AVWAP values at the crosshair",
      how: "AVWAP = the average price paid since the chart's anchor: price above it means the holders since then are in profit",
      source: "ours (indicators.js AVWAP, HLC3 typical price)",
    },
    "cw-hud-quant": {
      what: "the workspace's quantitative readout for this bar",
      how: "Swing Z = the close's distance from its own 20-session mean in standard deviations · ±2σ marks the stretched edge.",
      source: "ours",
    },
    "cw-sym": {
      what: "the symbol this workspace is open on",
      how: "price, day change and RS63 sit beside it · a star is Strong Start, filled chips after it are the hazards.",
      source: "ours",
    },
    "cw-px": {
      what: "last traded price, ₹",
      how: "the close of the latest session in this file.",
      source: "ours",
    },
    "cw-chg": {
      what: "change on the day, % (close vs previous close)",
      how: "one session; the RS63 line beside it carries the three-month comparison.",
      source: "ours",
    },
    "cw-sub": {
      what: "the workspace context line: sub-industry · RS63 · how long it has been listed · the gate verdict",
      how: "RS63 is relative strength in percentage points over the last 63 sessions (about 3 months); nothing here is a forecast.",
      source: "ours",
    },
    "cw-cat": {
      what: "catalyst class — what caused the episode this plan comes from",
      how: "RESULTS = the earnings print · +ND DRIFT = a drift window after it · UNVERIFIED = the date is not confirmed",
      source: "ours",
    },
    "cw-chart-hint": {
      what: "how to drive the chart",
      how: "hover = crosshair and HUD · scroll = zoom (15–40 bars) · drag = pan, or drag the handles for a visual stop and entry",
      source: "ours",
    },
    "cw-chart": {
      what: "the workspace chart — real stored candles plus the plan's levels",
      how: "right-axis chips name each level and a leader line ties the chip to its price; TIGHT tags mark RMV compression runs",
      source: "ours (Lightweight Charts library draws the candles)",
    },
    "cw-panel-head": {
      what: "a workspace panel: computed levels, position sizing, or catalyst and microstructure",
      how: "every number comes from the same plan helper the card uses; change capital or risk and the sizing panel moves with them.",
      source: "ours",
    },
    "gate-badge": {
      what: "gate — this app's pre-trade checklist verdict for the name",
      how: "PASS (tier) = it cleared the checklist · DISARMED (reason) = it did not, and the reason is named.",
      source: "ours",
    },
    "intel-line": {
      what: "intel — an exchange or market-structure fact about this name",
      how: "surveillance stage and bulk/block prints come from the bhavcopy: facts, not opinions.",
      source: "ours (exchange data)",
    },
    "rs63": {
      what: "RS63 — relative strength vs the index over the last 63 sessions, in percentage points",
      how: "+10pp = it beat the index by 10 points · negative = it lagged.",
      source: "ours",
    },

    /* ---- layer 2: the instruments, deciphered at their read site ---- */
    "rmv": {
      what: "RMV — Relative Measured Volatility, a 0–100 range tightness and expansion score",
      how: "≤10 very tight; ≤15 tight; ≤20 warm; ≈50 neutral; ≥75 expansion. It is not an entry; wait for the pivot.",
      source: "ported (RMV, Triyambak rmv.txt)",
    },
    "rmv-zones": {
      what: "RMV zones — the windows where the reading ran tight (≤15)",
      how: "each hatched zone is one compression run with its low; a run is a setup condition — it feeds 'watch, do not chase'",
      source: "ported (RMV, Triyambak rmv.txt)",
    },
    "squeeze": {
      what: "TTM Squeeze — Bollinger bands inside the Keltner channel = compression",
      how: "dot = squeezed that session · the release direction is unknown until it fires · it feeds 'be ready', not 'buy'",
      source: "ported (TTM Squeeze, Carter)",
    },
    "donchian20": {
      what: "Donchian 20 — the highest high and lowest low of the last 20 sessions",
      how: "a close outside the channel marks a breakout · no lookahead, nothing under 20 bars · feeds 'the base is being left'",
      source: "standard indicator, computed here",
    },
    "stagew": {
      what: "Weinstein stage (weekly) — the stock's own cycle position",
      how: "1 basing · 2 advancing · 3 topping · 4 declining · stage 2 with a tight base is tradeable; 3–4 feed 'stand aside'",
      source: "ported (Weinstein stage analysis) · layer lands with task a6",
    },
    "wibwtc": {
      what: "WIB / 3WTC — weekly contraction: inside week, or three tight closes",
      how: "WIB = this week's range inside last week's · 3WTC = three weekly closes within 1.5% · it feeds 'the base is tightening'.",
      source: "ported (weekly inside bar / three-weeks-tight) · layer lands with task a6",
    },
    "avwap": {
      what: "AVWAP — the average price paid since the chart's anchor",
      how: "one anchor per chart: EP day, else IPO day, else the 40-day low · above it = holders since the anchor are in profit",
      source: "ours (indicators.js, HLC3 typical price)",
    },
    "pocket-pivot": {
      what: "pocket pivot — an up-day whose volume beat the recent down-days",
      how: "a quiet accumulation tell read from volume, not price · it feeds 'size is being taken', never a trigger by itself.",
      source: "ported (pocket pivot, Morales-style) + ours",
    },
    "base-box": {
      what: "base box — the consolidation the plan's trigger comes from",
      how: "base start → pivot with depth % and weeks; tight zones are its RMV ≤15 runs · boxes are context, not triggers",
      source: "ours",
    },
    "adr-max": {
      what: "ADR MAX — the range-expansion ceiling the builder publishes per row",
      how: "A move above ADR MAX is an expansion day, not a base day. It is a card value, not a chart line. Do not chase.",
      source: "ported (THRUST_ADRMAX_V1, TV parity) · builder-published",
    },
    "rme70": {
      what: "RME — extension vs this stock's own 250-session history (0 = its normal level)",
      how: "+70 stretched / −70 washed out · beyond +70 is a take-profit zone · NOT WIRED: the rme250 loader (A7) has not shipped",
      source: "ported (TV RME) · readout not wired in this build",
    },
    "delivery": {
      what: "delivery — the share of traded shares taken for delivery, vs its own norm",
      how: "above the 20-day average = buyers held · well below = mostly intraday churn · it feeds 'is the buying real'",
      source: "ours (bhavcopy delivery data)",
    },
    "rvol20": {
      what: "rVol — today's volume against this stock's own 20-day median",
      how: "1x normal · 2x unusual participation · 5x a burst · it feeds 'is anyone there', and one loud day is not a trend.",
      source: "ours",
    },
    "rs-percentile": {
      what: "RS percentile — this stock's 63-session return ranked against every traded name",
      how: "top 5% = stronger than 95 of 100 names over three months · it feeds 'is this a leader', not 'buy now'.",
      source: "ours",
    },
    "ladder": {
      what: "circuit ladder — consecutive locked sessions on shrinking volume",
      how: "exit-only: a locked series is a queue you cannot leave at will, so the decision it feeds is 'do not add, plan the exit'.",
      source: "exchange rule",
    },
    "hazards": {
      what: "reported constraint chips — source tags that may affect trading conditions",
      how: "T2T blocks same-day exit. Liquidity can limit size. A band tag does not prove a lock; wait for exchange status.",
      source: "builder/payload tag; scope varies by constraint",
    },
    "circuit-2pct": {
      what: "inferred 2% band tag — not verified exchange metadata or proof of an active lock",
      how: "The rule refuses this inferred tag. Skip the plan; do not treat the tag as proof of an official limit or active lock.",
      source: "builder heuristic; authoritative band/lock status unverified",
    },
    "t2t": {
      what: "T2T — trade-to-trade, BE series: 100% of trades require delivery",
      how: "You cannot exit on the same day. Size for a hold of at least one session.",
      source: "exchange rule",
    },
    "chop": {
      what: "chopscore 0–100 — how much the last 20 sessions closed inside the previous bar's range",
      how: "<50 clean · 50–60 moderate · ≥60 choppy; a high score is why a plan can be withheld.",
      source: "builder-published chopscore",
    },
    "zext": {
      what: "Swing Z — the close's distance from its own 20-session mean, in standard deviations",
      how: "beyond +2σ the odds of a pause rise: take profit, do not initiate · beyond −2σ it is washed out.",
      source: "ours",
    },
    "burst": {
      what: "burst / reactor — today's turnover or volume against its own 20-session median",
      how: "≥1.8× marks high turnover or volume against its 20-session median. It is context, not an entry.",
      source: "ported (Burst Power.txt) + builder activity score",
    },
    "persistency": {
      what: "persistency — the share of the last 20 sessions that closed above the 10-day EMA",
      how: "≥80% = the trend keeps closing strong · a low reading means the uptrend is chopping.",
      source: "ours",
    },

    /* =====================================================================
       4. Tonight (step 1) — the brief, the heartbeat, the shortlist
       ===================================================================== */

    "brief-breadth": {
      what: "breadth tonight: the share of names that rose, plus the net and median",
      how: "adv ratio = share of names up today · net = adv minus dec · median name = the middle stock's move; today's n is printed",
      source: "ours",
    },
    "brief-participation": {
      what: "participation tonight: how many names printed large order sizes and high delivery",
      how: "the count is over the n printed beside it; a baseline needs the same count on prior sessions, which this payload lacks",
      source: "builder-published activity roll (no baseline in this payload)",
    },
    "brief-shortlist": {
      what: "the shortlist: how many names carry a published setup tonight, and how many quote a full plan",
      how: "share is of the traded universe (n printed) · 'quote a full plan' counts entry, stop and target together",
      source: "ours",
    },
    "s1-heartbeat": {
      what: "the breadth heartbeat — the share of names above their 50-day average",
      how: "the last 60 sessions to scale; the dot at the right edge is tonight's reading and the caption carries the exact value",
      source: "ours",
    },
    "s1-hero-word": {
      what: "tonight's market regime word",
      how: "re-derived every session from breadth, slope and volume state; read it as the weather, not as a buy or sell instruction",
      source: "ours",
    },

    /* =====================================================================
       5. breadth flow (ui/js/breadth_flow.js)
       ===================================================================== */

    "bf-bar": {
      what: "Flow controls: location, return range, row count, color key, Play, and shortlist",
      how: "From left to right: your location · selected return range · rows shown · color key · Play · shortlist.",
      source: "ours",
    },
    "bf-canvas": {
      what: "the flow field — one column per sector, one dot per stock",
      how: "Sector columns, stock dots. Height: return (2nd–98th percentiles); size: 20-day traded value; color: selected measure.",
      source: "ours",
    },
    "bf-window": {
      what: "the return window every dot is measured over",
      how: "1D → 6M; changing the window re-places every dot, and the values snap — the position may animate, the number never does.",
      source: "ours",
    },
    "bf-lens": {
      what: "Color key — choose what the dots' color represents",
      how: "Choose strength percentile, setup, new tonight, or stage. This changes color only; dot height and value stay the same.",
      source: "ours",
    },
    "bf-play": {
      what: "Play — step the window through 1D → 6M and back",
      how: "each window holds 1.2s after it settles; it is a replay of real values, never an interpolation.",
      source: "ours",
    },
    "bf-short": {
      what: "Shortlist — ring the radar's names and fade the rest",
      how: "the ring is tonight's shortlist; everything else drops to 15% opacity so the list reads at a glance",
      source: "ours",
    },
    "bf-crumb": {
      what: "Location — the sector or industry shown in Flow",
      how: "Select a column to move from sector to industry to sub-industry. Press Esc to move up one level.",
      source: "ours",
    },
    "bf-band": {
      what: "Selected return range — the range marked on the left axis",
      how: "Dots outside the range fade to 15%. The footer shows the number of names inside the range.",
      source: "ours",
    },
    "bf-total": {
      what: "the column totals: dots drawn and rows in the universe",
      how: "Dots in the columns plus names in the shortlist tray should equal all rows shown. The screen reports a mismatch.",
      source: "ours",
    },
    "bf-f1": {
      what: "column breadth — the share of this column's names that closed up",
      how: "green above 50%, red below; it is the column's own share, counted over the names in it that have data for the window",
      source: "ours",
    },
    "bf-f2": {
      what: "column median return for the active window",
      how: "half the column's names did better, half worse; the column order on screen is this number, ranked.",
      source: "ours",
    },
    "bf-f3": {
      what: "change in this column's median vs the previous window",
      how: "↑ +12pp = the sector's median is 12 points better than in the shorter window; a comparison, not a forecast",
      source: "ours",
    },
    "bf-f4": {
      what: "n in band — how many of this column's names sit inside the brushed return range",
      how: "counted over the names with data for the window; the tray count below is separate and named no <window> data.",
      source: "ours",
    },
    "bf-tray": {
      what: "tray — names with no return for this window",
      how: "a grey strip labelled no <window> data (n): those rows are never drawn at 0%, a number the data did not write",
      source: "ours",
    },
    "bf-violin": {
      what: "the column's density shape — where its names bunch up",
      how: "drawn at 8% opacity behind the dots: a tall bulge is many names sharing one return, a thin waist is a scattered column.",
      source: "ours",
    },
    "bf-edge": {
      what: "the ▲ / ▼ marker — a dot pinned to the plot edge",
      how: "the return sits outside the 2nd–98th percentile clamp, so the dot is drawn on the edge and marked — never dropped",
      source: "ours",
    },
    "bf-card": {
      what: "the hover mini-card — one stock, all eight windows",
      how: "each bar is that window's real return with the active one highlighted; RS, ADTV and setup sit in the footer",
      source: "ours",
    },
    "bf-strip": {
      what: "the window strip — this stock's return in every window, side by side",
      how: "the highlighted row is the window the field is currently drawn for; a dash means no data for that window, never zero.",
      source: "ours",
    },
    "bf-card-rs": {
      what: "RS — this stock's relative strength vs the index over 63 sessions (pp)",
      how: "positive = it beat the index over about three months; it is the same RS63 the card and drawer print.",
      source: "ours",
    },
    "bf-card-adtv": {
      what: "ADTV — this stock's average daily traded value over 20 sessions",
      how: "it sets the dot's size in the field and the liquidity light on the card; thin names cannot be exited cleanly.",
      source: "ours",
    },

    /* =====================================================================
       6. breadth command (ui/js/breadth_command.js)
       ===================================================================== */

    "bc-title": {
      what: "Breadth Command — the market heartbeat screen",
      how: "seven instruments on one date: drag the scrubber to replay any session, and every gauge below follows that date.",
      source: "ours",
    },
    "bc-sub": {
      what: "the line under the title: what this screen holds and where the data comes from",
      how: "the record is the session history held beside this build; a gauge that cannot draw says so instead of an empty frame",
      source: "ours",
    },
    "bc-state": {
      what: "whether the screen is showing today or a scrubbed past session",
      how: "scrubbed = you are replaying history · pin keeps the date you scrubbed to; unpinning returns the screen to today.",
      source: "ours",
    },
    "bc-date": {
      what: "the session the whole screen is reading",
      how: "every number, lamp and band on this screen belongs to this one date — read them together or not at all.",
      source: "ours",
    },
    "bc-pin": {
      what: "pin — keep the scrubbed date after you let go",
      how: "release returns the screen to today; the pin is a view state only, it changes no data.",
      source: "ours",
    },
    "bc-above10dma": {
      what: "share of stocks above their 10-day average — the fastest participation line",
      how: "it turns before the slower lines when a move starts or ends; read it against the 20-day beside it.",
      source: "ours",
    },
    "bc-nhl": {
      what: "new 6-month highs and lows — how many names closed at an extreme",
      how: "read them as a pair: highs expanding while lows fall is healthy; both rising is a churning market.",
      source: "ours",
    },
    "bc-dir": {
      what: "DIRECTION — the A/D river: advancers vs decliners across the session record",
      how: "the ribbon's height is the net count; above the line more stocks rose, below it more fell, and the shape shows the run",
      source: "ours",
    },
    "bc-part": {
      what: "PARTICIPATION — the ridgeline: share of stocks above their 10/20/50/200-day averages",
      how: "four stacked lines, fastest on top: the 10-day turns first, the 200-day marks the trend; above half is constructive",
      source: "ours",
    },
    "bc-thrust": {
      what: "THRUST — four explosive-move lamps with their counts",
      how: "a lamp lights when its count is at or above its own 90th percentile across the record held here; unusual, not a buy",
      source: "ported (Stockbee thrust counts) + ours",
    },
    "bc-lamp-up15in5": {
      what: "up 15% in 5 — stocks that gained 15% or more within five sessions",
      how: "the explosive-leadership count; lit at or above its own 90th percentile over the record, so it flags rare upside thrust",
      source: "ported (Stockbee) + ours",
    },
    "bc-lamp-down15in5": {
      what: "down 15% in 5 — stocks that lost 15% or more within five sessions",
      how: "spikes flag brutal unwinding — damage hiding under a fine-looking headline breadth; lit at its own 90th percentile.",
      source: "ported (Stockbee) + ours",
    },
    "bc-lamp-up25in20": {
      what: "up 25% in 20 — stocks that gained 25% or more within twenty sessions",
      how: "the sustained-big-winner count: the fuel base episodic moves feed on; lit at its own 90th percentile over the record.",
      source: "ported (Stockbee) + ours",
    },
    "bc-lamp-down25in20": {
      what: "down 25% in 20 — stocks that lost 25% or more within twenty sessions",
      how: "deep sustained drawdowns: long setups fail more often while it is elevated; lit at its own 90th percentile.",
      source: "ported (Stockbee) + ours",
    },
    "bc-window": {
      what: "the window this readout is measured over",
      how: "each instrument prints its own window and n beside the value; a blank means no value at this date, never zero",
      source: "ours",
    },
    "bc-heartbeat": {
      what: "the heartbeat — the 50-day breadth line across the whole record",
      how: "one line, every session held here; the regime bands paint only where the regime is known, so no pixel is invented",
      source: "ours",
    },
    "bc-gauge": {
      what: "the net-breadth gauge — advancers minus decliners as one dial",
      how: "the needle is the net count scaled to the universe; the centre is balance, and the extremes are one-sided sessions",
      source: "ours",
    },
    "bc-ridge": {
      what: "the participation ridgeline — four horizons stacked",
      how: "10 / 20 / 50 / 200-day: read the gap between the fast lines and the 200-day — a wide gap is a young, narrow advance.",
      source: "ours",
    },
    "bc-nhnl": {
      what: "NH−NL — new 6-month highs minus new lows across the record",
      how: "negative while the index rises is the classic narrowing divergence: leadership thinning underneath a fine headline.",
      source: "ours",
    },
    "bc-ratios": {
      what: "Stockbee ratios — 5-day and 10-day up-move vs down-move sums",
      how: "sum of 4%+ up-movers ÷ sum of 4%+ down-movers; above 1.0 the up-side bursts dominate, and the 10-day confirms the 5-day.",
      source: "ported (Stockbee ratios)",
    },
    "bc-xp": {
      what: "XP — the breadth-energy dial: one number for how much energy the market carries",
      how: "under 15 low · 15–40 building · 40–100 strong · above 100 extreme; replayed on this map's own universe — read the trend",
      source: "ported (manas_os, formula untouched)",
    },
    "bc-xp-band": {
      what: "the XP band word — which zone the dial is in tonight",
      how: "the bands are fixed (low / building / strong / extreme); the delta beside the number is the change over 20 sessions.",
      source: "ported (manas_os bands)",
    },
    "bc-mbi": {
      what: "MBI — the market-breadth index line under the dial",
      how: "a smoothed version of the same energy: rising = breadth is compounding, falling = it is being spent.",
      source: "ported (manas_os)",
    },
    "bc-regime-band": {
      what: "regime bands — the market's own weather, session by session",
      how: "each band is a run of sessions sharing one regime word; bands paint only where the regime is known, so gaps are real",
      source: "ours",
    },
    "bc-readout": {
      what: "a readout row — the value at the scrubbed date, with its key",
      how: "the number is the series value at this exact session; the key names the series, and the window is printed",
      source: "ours",
    },
    "bc-scrub": {
      what: "the session scrubber — walk the record date by date",
      how: "drag to replay any session held here; Play steps forward, Live returns to today, and every instrument follows one date",
      source: "ours",
    },

    /* =====================================================================
       7. heatmap (ui/js/heatmap.js)
       ===================================================================== */

    "hm-canvas": {
      what: "the heatmap — sectors as areas, industries inside them",
      how: "tile area = 20-day traded value · tile colour = the window's return · click a sector to zoom, a tile to open the stock",
      source: "ours",
    },
    "hm-scale": {
      what: "the colour scale — return bands from deep red to deep green",
      how: "each swatch is a return band for the active window; the middle swatch is 0%, so above it is a gain and below it a loss",
      source: "ours",
    },
    "hm-size-meta": {
      what: "what the tile size means, and which window the colours use",
      how: "size = market cap or 20-day turnover · the window is printed here, and it is the same window the cards use",
      source: "ours",
    },
    "hm-excl": {
      what: "excluded names — what was left out of the picture",
      how: "ETFs, unmapped names and tiles too small to draw, with the turnover share they hold: excluded is reported, never silent",
      source: "ours",
    },
    "hm-nodata": {
      what: "no turnover data — the names with no traded value to size a tile with",
      how: "they cannot be drawn to scale, so they are listed by symbol instead of being given an invented size.",
      source: "ours",
    },
    "hm-crumb": {
      what: "the breadcrumb back out of a zoomed sector",
      how: "click All to return to the whole market; the zoom is a view state, nothing about the data changes.",
      source: "ours",
    },
    "hm-tip": {
      what: "the tile tooltip — one stock and its return in every window",
      how: "each bar is that window's real return with its value printed; ADTV sizes the tile and the setup line names the family",
      source: "ours",
    },
    "hm-tip-setup": {
      what: "the setup family this name is on tonight's list for",
      how: "no setup means the name is in the map but carries no published plan tonight; it is not an error state.",
      source: "ours",
    },
    "hm-tile": {
      what: "one stock's tile inside its industry",
      how: "colour is the return, area is traded value; the tooltip carries the exact numbers, so a tile reads scale, not precision",
      source: "ours",
    },

    /* =====================================================================
       8. jargon (was JARGON_GLOSS) — the terms beginners meet in the brief
       ===================================================================== */

    "jargon-ep-setups": {
      what: "EP = episodic pivot: a stock that jumped on a big catalyst day",
      how: "usually an earnings print, on heavy volume; the plan is built on the pivot that day left behind.",
      source: "ported (episodic pivot, Morales-style) + ours",
    },
    "jargon-closed-above-pivot": {
      what: "three sessions after the signal, price was still above the level the tool flagged",
      how: "this is the success test the base rate counts, not a promise about any single name.",
      source: "ours",
    },
    "jargon-pp-rs": {
      what: "pp RS — percentage points of relative strength against the rest of the market",
      how: "+5pp means it beat the market by 5 points over the window named; it is a difference of two returns, never a ratio.",
      source: "ours",
    },
    "jargon-pocket-pivots": {
      what: "pocket pivots — up-days whose volume beat the recent down-days",
      how: "a quiet accumulation tell read from volume; it feeds 'size is being taken', it is not a trigger.",
      source: "ported (pocket pivot, Morales-style) + ours",
    },
    "jargon-tight-vcp": {
      what: "tight bases (RMV ≤ 15) — very tight sideways ranges",
      how: "measured by the RMV gauge; tight ranges often precede breakouts, and the entry is still the pivot when price leaves",
      source: "ported (RMV + VCP contraction)",
    },
    "jargon-volume-spikes": {
      what: "volume spikes — a session traded on far more shares than a normal day",
      how: "read against the stock's own 20-day median: 2× is unusual participation, 5× a burst; one loud day is not a trend.",
      source: "ours",
    },
    "jargon-breadth": {
      what: "breadth — the share of all stocks that are rising",
      how: "it is the market's width: a rising index on falling breadth is a narrowing advance — what the regime word watches",
      source: "ours",
    },
    /* ---- drawer / chrome / matrix terms ---- */
    "rc-legend": {
      what: "the card legend — every radar card and every Words-mode row is ONE component",
      how: "rank · symbol · price · change · L T B E lights · badges · context · catalyst · candles · geometry · meters · actions.",
      source: "ours",
    },
    "tp-levels": {
      what: "the plan's three levels: the pivot you enter above, the stop below, the structural target",
      how: "the same plan helper the card and the chart print, at your capital and risk settings — nothing invented here.",
      source: "ours (levels.js)",
    },
    "analogs": {
      what: "closest analogs — past sessions whose setup most resembles this one",
      how: "evidence from the held history, not a forecast: look at how those cases resolved before trusting the resemblance.",
      source: "ours (held snapshot history)",
    },
    "matrix-coverage": {
      what: "Coverage — names with data for this measure, out of all names in the group",
      how: "For example, 6/40 means only 6 of 40 names have data. The group's median uses those 6 names.",
      source: "ours",
    },
    "rrg-axes": {
      what: "RRG axes — RS-Ratio compares strength with the index; RS-Momentum shows how that comparison changes",
      how: "The four areas are improving (top left), leading (top right), weakening (bottom right), and lagging (bottom left).",
      source: "ported (standard RRG quadrant read)",
    },
    "ext10": {
      what: "extension from the 10-EMA, in ADR units — how far price has stretched from its 10-session average",
      how: "1 ADR = one normal day's travel; a large extension feeds 'do not chase'.",
      source: "ours",
    },
    "dma-state": {
      what: "whether price is above its 20, 50 and 200-day average",
      how: "three ticks in order: >20d >50d >200d · all three = a trend in every timeframe · a missing tick is a missing average.",
      source: "ours",
    },
    "range52w": {
      what: "distance to the 52-week high, and how far up from the 52-week low",
      how: "near the high means price is at its own ceiling; the low is where the damage was — both are context for the stop's room.",
      source: "ours",
    },
    "held-history": {
      what: "how many sessions of history this build holds for the name",
      how: "a short history makes every 20/63-session reading thinner; the count is printed as n/N.",
      source: "ours",
    },
    "eff20": {
      what: "efficiency — how directly price travelled over the last 20 sessions",
      how: "high = the move went one way without giving much back · low = churn; it feeds 'is this base clean'.",
      source: "ours",
    },
    "trades-vs-20d": {
      what: "how many trades this stock printed today vs its own 20-day average",
      how: "more trades at the same turnover means smaller orders: retail-heavy tape, not institutional size.",
      source: "ours",
    },
    "d-close": {
      what: "the last close, ₹",
      how: "the same value the card prints as its price; it is the latest session in this file, never a live tick.",
      source: "ours",
    },
    "d-chg": {
      what: "change on the day, % (close vs previous close)",
      how: "one session only — the 63-session comparison is the RS line below it.",
      source: "ours",
    },
    "d-turnover": {
      what: "rupee turnover today — the value actually traded",
      how: "it sizes the liquidity read: a big move on tiny turnover cannot be exited cleanly.",
      source: "ours",
    },
    "d-fno": {
      what: "F&O traded — whether the name is in the futures and options segment",
      how: "F&O names can be hedged and shorted; cash-only names cannot, which changes how a stop behaves.",
      source: "exchange rule",
    },
    "d-listed": {
      what: "the listing date and how long the name has traded",
      how: "under about 50 sessions the levels are provisional: there is not enough history for a 20/63-session read.",
      source: "ours",
    },
    "drawer-grid": {
      what: "More metrics — the dossier's full instrument grid",
      how: "every line is the payload's own value for this name; hover a label for what it means and how to read it.",
      source: "ours",
    },
    "cw-copy-plan": {
      what: "Copy Plan — put this name's levels on the clipboard",
      how: "the text is the same plan the card and the panels print; nothing is recalculated for the copy.",
      source: "ours",
    },
    "tape-median": {
      what: "the middle stock's return today — half the market did better, half worse",
      how: "unlike an index average it cannot be skewed by a few giants: it is what the typical stock did.",
      source: "ours",
    },
    "tape-session": {
      what: "the market session used for the direction figures",
      how: "the figures use this session only. A missing session is not inferred from the file name.",
      source: "ours",
    },
    "tape-direction-scope": {
      what: "which instruments the direction counts include",
      how: "the counts include exchange-traded funds. The displayed session comes from the payload; it is not guessed.",
      source: "ours",
    },
    "tape-more": {
      what: "more tape metrics — participation, conviction and liquidity",
      how: "the headline rows above are the summary; these read the same universe in more detail.",
      source: "ours",
    },
    "tape-blocks": {
      what: "the tape's four blocks: direction, participation, conviction and risk",
      how: "direction is what happened · participation is how wide · conviction is on what money · risk is how big the swings are.",
      source: "ours",
    },
    "cw-layer-label-basestart": {
      what: "base start label — where the base box begins",
      how: "the box runs from here to the pivot; the label sits on a clear lane beside the box, so it never covers a candle.",
      source: "ours",
    },
    "frozen-note": {
      what: "these tape numbers always show the current session",
      how: "they do not follow the timeframe buttons: the tape is the market's own state, not the window you are browsing.",
      source: "ours",
    },
    "flip-note": {
      what: "what the regime flip changes",
      how: "it changes the tape's words and the shortlist's defensive posture; a flip is a state change, not a trade signal.",
      source: "ours",
    },
    "group-stage": {
      what: "regroup the four columns by where each base sits in its life",
      how: "Break today → Running → Forming → Played (base failed); the same cards, re-sorted — nothing is filtered out.",
      source: "ours",
    },
    "show-played": {
      what: "include names whose base already failed (played out)",
      how: "hidden by default; showing them is evidence about the setup family, not a recommendation.",
      source: "ours",
    },
    "session-replay": {
      what: "walk past sessions from the history held beside this build",
      how: "replay changes what the page shows for that session; nothing is written and the payload is untouched.",
      source: "ours",
    },
    "rank-strip": {
      what: "static ranked strips — top industries and sub-industries by 20-day group RS",
      how: "no marquee: the list holds still so the target never moves under the pointer.",
      source: "ours",
    },

    /* ---- drawer / chrome / matrix terms ---- */

    /* ---- drawer / chrome / matrix terms ---- */

    "jargon-new-tonight": {
      what: "NEW TONIGHT — this setup appeared tonight and was absent yesterday",
      how: "the shortlist is rebuilt every session, so d1 is the first session it appears; not a claim that the news is new",
      source: "ours",
    },

    /* =====================================================================
       P1-09 … P1-12 — the Unidesk one-line row (.cand-row / .cr-*) and the
       family sections (.radar-section / .rs-*). The row carries one key per
       column, so every number on it can be decoded by hovering the thing that
       printed it; the section header carries its own four keys.
       ===================================================================== */

    "cr-id": {
      what: "who this row is — symbol, price, freshness, industry, theme, pattern",
      how: "four lines: price and days on the list · industry · theme state and its 5-session trail · the plan's pattern.",
      source: "ours (all four lines are payload fields; nothing is summarised)",
    },
    "cr-rank": {
      what: "this row's position in its own list (not a universe rank)",
      how: "rank 01 is the strongest name in this family tonight by the app's rank score — it says nothing about the whole market.",
      source: "ours",
    },
    "cr-grade": {
      what: "the setup's grade — a letter and the % of the account its plan risks",
      how: "A · 3% is the best grade; the letter comes from the aggressive-profile grading — until it ships, no chip shows.",
      source: "design/AGGRESSIVE_PROFILE_SPEC_2026-09-23.md (not built yet)",
    },
    "cr-spark": {
      what: "the last 40 real sessions as candles, with the plan's trigger dashed",
      how: "the window is set by the candles alone, so a far-away stop cannot flatten them; an off-window stop is the edge arrow.",
      source: "ours (payload candle store)",
    },
    "cr-strength": {
      what: "relative strength and volume — how strong, on how much trading",
      how: "RS is the 63-session return percentile (72 = stronger than 72% of the universe) · RV is volume vs its 20-day average.",
      source: "ours",
    },
    "cr-dist": {
      what: "how far price sits from the trigger, and on which side",
      how: "below the trigger (accent) the trade still comes to you · above it, price already passed the plan's level.",
      source: "ours (the plan's own trigger)",
    },
    "cr-adr": {
      what: "average daily range — how much this stock typically moves in a day",
      how: "it is the ruler for every distance on the plan: stop width and entry distance are both quoted in ADR units.",
      source: "ours (adr20)",
    },
    "cr-clean": {
      what: "cleanliness — how orderly the recent price action is",
      how: "four segments and one word: Clean (<50) · Fair (50–60) · Loose (≥60, the messiest); a dash means the score is missing.",
      source: "ours (chopscore)",
    },
    "cr-room": {
      what: "stop room — how far the stop sits from the planned entry, in ADR",
      how: "≥1.5 ADR roomy · 1.0–1.5 OK · 0.75–1.0 tight · <0.75 inside noise; it is the same number the stop band reads.",
      source: "ours (levels.js stopRoomAdr)",
    },
    "cr-rr": {
      what: "reward-to-risk — the target distance divided by the stop distance",
      how: "2.1R means the plan aims to make 2.1× what it risks; under 1R it prints red with a ! — target nearer than stop.",
      source: "ours (levels.js rr)",
    },
    "cr-q": {
      what: "quality score — 0–100 over the setup's eight inputs, with coverage",
      how: "@75% is how many of the eight quality inputs this row actually carried: a high score on low coverage is a thin reading.",
      source: "ours (qScore / qCoverage)",
    },
    "cr-status": {
      what: "plan status — one label for the current price and plan state",
      how: "ACT = valid plan at trigger. WATCH = trigger not reached. WAIT = past chase band. LOW LIQ = cap. REFUSE = blocked.",
      source: "ours (computeLevels entry state, stop band and binding cap)",
    },
    "radar-sec-head": {
      what: "one setup family — its name, how many names it holds tonight, and how many are actionable",
      how: "click the header to open or close the list; the count is the number of rows actually listed under it.",
      source: "ours",
    },
    "radar-sec-count": {
      what: "how many names this family lists tonight",
      how: "counted from the rows rendered in this section, so the header can never disagree with the list beneath it.",
      source: "ours",
    },
    "radar-sec-act": {
      what: "actionable — names whose price is at the trigger with a live, un-refused plan",
      how: "0 actionable is a valid answer: the family is watched, not traded, until a name reaches its trigger.",
      source: "ours (computeLevels entry state + stop band)",
    },
    "radar-sec-note": {
      what: "the gate note — what the family is waiting for tonight",
      how: "it names the closest name's distance to its trigger, or says every name is past its trigger and waiting for a pullback.",
      source: "ours (computed from the rows listed)",
    },
    "cr-more": {
      what: "show more — reveal the next batch of names in this family",
      how: "the list shows at most twelve rows before this control; nothing is hidden from the counts above it.",
      source: "ours",
    },
    "cr-theme": {
      what: "the industry theme this name belongs to, and where it is going",
      how: "the token is the theme state (ACCEL gaining · FADE losing · DETER deteriorating) and the trail is its 5-session move.",
      source: "ours (industryThemes / themes)",
    },

    /* =====================================================================
       Part K — the Focus Zone (uplift Part K; plan 3 P3-05). One key per row
       of the card, so the tag and its read-instruction can never drift.
       ===================================================================== */
    "fz-zone-head": {
      what: "the Focus Zone — at most eight names, the only three cohorts the plan trades",
      how: "RS leaders, young IPO bases and delayed earnings reactions; the cap is 8 in BULL, 5 in CHOP, 3 in BEAR.",
      source: "ours (Part K1/K4 of the uplift)",
    },
    "fz-zone-record": {
      what: "the Focus Zone record — how its past names moved",
      how: "Counts show names logged, triggered, above +1R, stopped, and average R at 10 sessions. Fewer than 30 names is too early.",
      source: "ours (design/data/focus_zone_log.jsonl, filled per build)",
    },
    "fz-strip": {
      what: "what could trigger tomorrow, and what is still tightening",
      how: "Tomorrow lists names within half a normal day of their trigger. This week lists names whose base still tightens.",
      source: "ours (the zone's own statuses and triggers)",
    },
    "fz-empty": {
      what: "the zone has nothing high-confidence tonight",
      how: "in a CHOP tape that is a normal answer — the line names the closest candidate and what it still needs.",
      source: "ours",
    },
    "fz-sym": {
      what: "the name, its rank in tonight's zone and today's close",
      how: "rank 1 is the highest-conviction plan tonight; the zone is re-ranked every build.",
      source: "ours",
    },
    "fz-status": {
      what: "one status per name — the first matching rule in the listed order",
      how: "Rule order: breakout, trigger, VCP, tightening, coiling, EP/IPO, pullback, extended. The first match sets the status.",
      source: "ours (Part K2 ladder)",
    },
    "fz-cohort": {
      what: "which of the three cohorts admitted this name",
      how: "RS leader · Young IPO · Delayed EP — with the name's 63-day relative-strength percentile.",
      source: "ours (Part K1)",
    },
    "fz-catalyst": {
      what: "why this name is in the zone — its event or price base",
      how: "EP shows results, year-over-year EPS, price reaction, and age. IPO shows listing age, first-day range, and its midpoint.",
      source: "ours (row.epEvent / row.ipoBase, both measured by the builder)",
    },
    "fz-5d": {
      what: "the last five sessions as bars — height is the size of the daily move",
      how: "green up, red down, then the 5-day return, today's volume vs its 20-day average, and today's RMV.",
      source: "ours (candle closes)",
    },
    "fz-bars": {
      what: "five bars, one per session — the shape of the last week",
      how: "bar height is |% change| scaled to the biggest of the five; the number after them is the 5-session return.",
      source: "ours (candle closes, to 0.01%)",
    },
    "fz-rmv": {
      what: "range-mean value — today's range against the recent average range",
      how: "≤10 is very tight; ≤15 is tight; ≤40 is normal; >40 is wide. Volatility contraction pattern (VCP) rules use it.",
      source: "ours (rmv / rmvS, the pine RMV port)",
    },
    "fz-watch": {
      what: "what to watch before the entry triggers",
      how: "two or three conditions built from this name's status — the range, the volume, the level that must hold, and the tape.",
      source: "ours (generated from the status and the plan)",
    },
    "fz-alerts": {
      what: "the three price alerts to set at the broker, in order",
      how: "trigger · warning level · stop; [Copy alerts] puts exactly these lines on the clipboard, one per alert.",
      source: "ours (the plan's pivot, the warning level and the stop)",
    },
    "fz-entry": {
      what: "the order for the next session — a buy-stop at the trigger",
      how: "skip if it opens above the trigger + 0.5 ADR; IPO entries use the inside-bar or base high.",
      source: "ours (computeLevels + Part K3 gap rule)",
    },
    "fz-stop": {
      what: "the stop the plan was sized to",
      how: "the level, its % of price, its ADR size and the band word; IPO stops above 5% are WATCH, never ACT.",
      source: "ours (computeLevels; IPO limits from the Kedia digest)",
    },
    "fz-size": {
      what: "the position size the risk budget buys",
      how: "shares · the money lost if the stop is hit · the money committed; the binding cap is named on the full card.",
      source: "ours (computeLevels shares / riskRupees)",
    },
    "fz-exit": {
      what: "how the trade is taken off, or the default when no validated policy exists",
      how: "an approved edge policy prints as-is; otherwise the regime default shows, labelled 'default, not validated'.",
      source: "ours (DATA.edge policy, else the regime default)",
    },
    "fz-exit-default": {
      what: "this exit is the regime default — it has NOT been validated on our data",
      how: "CHOP: a third at +1R, breakeven after +1R, trail the 10 EMA, day-3 stop. BULL: a third at +2R, trail the 10 EMA.",
      source: "ours (uplift Part K3; the label is the point)",
    },
    "fz-dropif": {
      what: "when this name leaves the zone without a trade",
      how: "a close under the stop · ten sessions in the zone without triggering · or three sessions as 'Extended — wait'.",
      source: "ours (Part K3 drop rules)",
    },
    "fz-inzone": {
      what: "how many sessions this name has been in the zone",
      how: "day 1 is its first night; the count comes from the zone log the builder writes each session.",
      source: "ours (design/data/focus_zone_log.jsonl)",
    },

    /* =====================================================================
       8b. PART A — the Setups screen (plan 3 P3-10 … P3-21; uplift Part A)
       ===================================================================== */

    "pa-summary": {
      what: "tonight in one line — how many names are ready, almost and hidden",
      how: "the three numbers are the three lists below, counted from the rows themselves; the regime clause comes from the payload.",
      source: "ours (uplift A3)",
    },
    "pa-summary-line": {
      what: "the counts and the tape's own instruction",
      how: "BULL = normal size · CHOP = be selective · BEAR = fewer, smaller trades. The second sentence is the regime's hit rate.",
      source: "ours (uplift A3 + A11, DATA.regime + DATA.outcomes.regimes)",
    },
    "pa-chip-new": {
      what: "how many names arrived on the shortlist tonight",
      how: "counts rows whose isNew flag is true. Click to filter the list to just those names; click again to clear.",
      source: "ours (uplift A12, row.isNew)",
    },
    "pa-chip-dropped": {
      what: "how many names left the shortlist since yesterday",
      how: "the payload's transitionsGone list. Zero is a real reading and the chip is never hidden. Click to filter to those names.",
      source: "ours (uplift A12, DATA.transitionsGone)",
    },
    "pa-ladder": {
      what: "the trigger ladder — who triggers tomorrow, on one axis",
      how: "each dot is one ready or almost name, placed by how far its price sits past its own trigger. Bands = tonight's bands.",
      source: "ours (uplift A9; band edges from ui/js/levels.js)",
    },
    "pa-ladder-canvas": {
      what: "the ladder itself",
      how: "x runs from three normal days below the trigger to four above; outside dots sit on the edge. Click a dot for its card.",
      source: "ours (uplift A9)",
    },
    "pa-heat": {
      what: "how much of your account you risk if you take every ready name",
      how: "the sum of each trade's rupee risk at your capital, against your profile's cap (8% standard, 12% aggressive).",
      source: "ours (uplift A10, ui/js/card.js portfolioHeat)",
    },
    "pa-heat-text": {
      what: "the heat in one sentence",
      how: "Take all N = every ready name up to your position cap. Over the cap the line names how many still fit in list order.",
      source: "ours (uplift A10)",
    },
    "pa-map": {
      what: "the strength map — the shortlist on one quadrant",
      how: "x is three-month strength (0-100 percentile); y is the one-month reading minus the three-month one, so up = speeding up.",
      source: "ours (uplift A13)",
    },
    "pa-map-title": {
      what: "the quadrant of strength against change in strength",
      how: "top-right strong and speeding up · bottom-right strong but slowing · left: weak, waking up (top) or fading (bottom).",
      source: "ours (uplift A13, row.rs63Pctile + row.rs20Pctile)",
    },
    "pa-map-canvas": {
      what: "the dots — ready and almost names",
      how: "same colours as the ladder (A green, B blue, C amber, none grey). A name whose label fits no lane shows it on hover.",
      source: "ours (uplift A13)",
    },
    "pa-sec-ready": {
      what: "names you can plan tonight",
      how: "price at or past the trigger, a stop inside the normal or wide band, and a size the liquidity cap does not zero out.",
      source: "ours (uplift A2)",
    },
    "pa-sec-almost": {
      what: "names that are one move away",
      how: "price still below the trigger, or past the chase band and waiting for a pullback. Sorted by how far price must travel.",
      source: "ours (uplift A2)",
    },
    "pa-sec-hidden": {
      what: "names that are not tradeable tonight, folded into one line",
      how: "too thin to exit, stop too wide, chasing or hard to sell. Nothing is greyed out — it is named here and opens with show.",
      source: "ours (uplift A2)",
    },
    "pa-empty": {
      what: "nothing is ready tonight",
      how: "an empty ready list is a valid answer, never a gap to fill. The closest name and the move it needs are named instead.",
      source: "ours (uplift A8)",
    },
    "pa-sentence": {
      what: "the whole trade in one plain sentence",
      how: "buy above the trigger, the stop, the shares, what you lose if stopped, and the target — all from one plan engine.",
      source: "ours (uplift A4, computeLevels)",
    },
    "pa-chip": {
      what: "how often this setup type has worked before",
      how: "share of past setups of this type that closed above the entry three days later without breaking the base low.",
      source: "ours (uplift A11, DATA.outcomes.families)",
    },
    "pa-chip-none": {
      what: "this setup type has too little history to judge",
      how: "under a hundred past cases the percentage would be noise, so only the count is shown. No number is invented.",
      source: "ours (uplift A11)",
    },
    "pa-tag-ipo-base": {
      what: "IPO base — a new listing breaking out of its first sideways range",
      how: "the base has to be shallow and young, and price has to be within a normal day's move of its high.",
      source: "ours (uplift A6)",
    },
    "pa-tag-ma-pullback": {
      what: "MA pullback — a strong stock dipping to its 10/20-day average",
      how: "the trend stays up and the dip is orderly: no wide down days and no close under the 20-day average.",
      source: "ours (uplift A6)",
    },
    "pa-tag-coiling-squeeze": {
      what: "Coiling squeeze — the range is tightening, the breakout is pending",
      how: "the squeeze is on and price holds above its short average, so the break, when it comes, starts from strength.",
      source: "ours (uplift A6)",
    },
    "pa-tag-earnings-episodic": {
      what: "Earnings / episodic — a big news gap, buying the first days after it",
      how: "the move is measured from the earnings-day range; the first days after the filing are the window that has paid.",
      source: "ours (uplift A6)",
    },
    "pa-tag-base-on-base": {
      what: "Base on base — a second base built on top of an earlier one",
      how: "the first base is already there; tonight's name is building a second, tighter range above it.",
      source: "ours (uplift A6)",
    },
    "pa-tag-reclaim": {
      what: "Reclaim — price is back above a level it lost",
      how: "a level that was lost (a big-volume day's price, the average buyer's price, the 20-day line) has been recovered.",
      source: "ours (uplift A6)",
    },

    /* =====================================================================
       8c. the Focus Zone card as a decision board (owner review 2026-09-23)
       ===================================================================== */

    "fz-lamp": {
      what: "the card's own verdict, with tonight's tape",
      how: "READY = trigger un-crossed, gates pass · WATCH = forming, or the trigger is behind price · BLOCKED = refused.",
      source: "ours (owner review 2026-09-23; decision logic before polish)",
    },
    "fz-sub": {
      what: "what this name is, and its K2 sub-state tonight",
      how: "the cohort and its relative-strength percentile, then the status ladder's own word — a measurement, not permission.",
      source: "ours (Part K2 + the earnings feed)",
    },
    "fz-stop-short": {
      what: "the stop in one line — how wide it is against normal movement",
      how: "the percentage from entry to stop, the band verdict (normal or wide), and the same distance in normal days' moves.",
      source: "ours (computeLevels stopPct / stopAdr / stopBand)",
    },
    "fz-next": {
      what: "the one thing that has to change before this is an order",
      how: "for a crossed trigger: a close back under it, or a re-arm above the un-crossed level.",
      source: "ours (owner review 2026-09-23)",
    },
    "fz-inspect": {
      what: "open the full plan for this name",
      how: "the exact alerts, sizing, exit policy and drop rules live here; the collapsed card carries only the verdict and chart.",
      source: "ours (owner review 2026-09-23)",
    },
    "fz-target": {
      what: "the plan's own target, and whether it is still ahead of price",
      how: "a target below the entry the plan would act from has been passed — the ratio is withheld, never printed as a positive.",
      source: "ours (owner review 2026-09-23; ui/js/levels.js planTargetState)",
    },
    "pill-annotall": {
      what: "show every chart callout, not just the two default kinds",
      how: "by default only tight-range and breakout callouts draw; this adds tight zones, pullback-tight, outside-bull and more.",
      source: "ours (owner instruction 2026-09-23 — the agreement test has not run yet)",
    },
    "safe-exec": {
      what: "Safe Execution Only — hide the names you cannot get out of",
      how: "hides names whose 20-day traded turnover is under ₹1Cr, and names that are trade-for-trade (no intraday exit).",
      source: "ours (uplift A5: the label reads in words, never `ADTV`/`T2T`)",
    },

    /* =====================================================================
       9. the fresh-IPO VISUAL scouting strip (P3-70 · `NEW LISTINGS`)
       ===================================================================== */

    "nl2-headline": {
      what: "the fresh-IPO scouting strip's headline",
      how: "a completed setup is a Watch row; with none, the strip says so and lists the newly listed names quietly below.",
      source: "ours (ipoRadar.audit.watch + audit.ready)",
    },
    "nl2-day": {
      what: "how long the name has traded since listing",
      how: "day N/15 = N completed post-listing sessions of the 15-session discovery window (listing day = 0).",
      source: "ours (row.ageSessions / ipoRadar.windowSessions)",
    },
    "nl2-chg": {
      what: "the move since the listing-day close",
      how: "last close ÷ the first close after listing − 1; measured from the listing-day close, never from the issue price.",
      source: "ours (row.sinceFirstClosePct)",
    },
    "nl2-chart": {
      what: "this name's own candles since listing",
      how: "one bar per session; dashed ₹ = pivot and stop; the underline marks contraction bars. Below the floor: a line.",
      source: "ours (row.microchart · row.pattern.pivot/stop · row.evidence.contractionBars)",
    },
    "nl2-reason": {
      what: "the one-line formation read",
      how: "✓ holds · ✗ tested and failing · ○ not measurable; the full trace, turnover and why-not-Ready are one click away.",
      source: "ours (row.evidence.rangeSeq / insideCount + row.pattern.pivot)",
    },
    "nl2-lamp": {
      what: "the scouting state of this name, in words",
      how: "forming / extended / unsafe / conflict; Ready stays disabled this round — no green lamp until the rule is approved.",
      source: "ours (row.stage + row.lamp; ipoRadar.readyEnabled false)",
    },
    "nl2-pending": {
      what: "the capacity rule's status for fresh names",
      how: "This IPO rule has not been tested. New listings cannot show Ready yet.",
      source: "ours (ipoRadar.readyEnabled + ipoRadar.capacityRule.status; rule ID IPO_CAPACITY_RULE)",
    },
    "nl2-cover": {
      what: "the data-coverage note for this section",
      how: "printed once per section, never per row; a row with a missing benchmark simply omits the vs-Nifty value.",
      source: "ours (ipoRadar.benchmark.nifty50 / benchmark.reason)",
    },
    "nl2-prov": {
      what: "where the listing identity comes from",
      how: "an NSE-format snapshot supplied by the owner (sha in the title); the file carries no download time, so none is claimed.",
      source: "owner-supplied (DATA.ipoIdentity.sourceFile / sourceUrl / sha256)",
    },
    "nl2-view": {
      what: "open this name's chart",
      how: "opens the chart workspace on this symbol; the strip never sends an order and never enters the plan cards.",
      source: "ours",
    },
    "nl2-sme": {
      what: "the SME lane of the fresh-IPO strip",
      how: "SME names are Watch-only: lot size and fill checks are not known, so no SME name can read Ready.",
      source: "owner call 2026-09-23 (separate lane, Watch-only)",
    },

    /* =====================================================================
       V LANE (plan 2 P1-14 … P1-17 + I1, 2026-09-23) — the pulse strip.
       One entry per item; each names the payload field the item prints, so a
       value on the strip and its source can never drift apart (R5).
       ===================================================================== */
    "pulse-regime": {
      what: "the market's regime, and how many sessions it has held",
      how: "BULL · CHOP · BEAR from the breadth record; the count is sessions since the state flipped.",
      source: "payload.regime.{regime,sessionsSinceFlip}",
    },
    "pulse-xp": {
      what: "XP — how hard the market is pushing (breadth energy)",
      how: "under 15 LOW · 15-40 BUILDING · 40-100 STRONG · 100+ EXTREME, from the MidSmallcap 400 inputs.",
      source: "payload.breadth.xp.{latest,band}",
    },
    "pulse-net": {
      what: "net breadth today — advances minus declines",
      how: "positive = more stocks rose than fell; the tape prints the same number as net brdth.",
      source: "payload.regime.netBreadth",
    },
    "pulse-above50": {
      what: "share of stocks above their 50-day average, plus its last 20 sessions",
      how: "above 50% = most names in an uptrend; the sparkline is that same series, 20 sessions.",
      source: "payload.regime.breadthAbove50dma + payload.breadth.series.above50dma",
    },
    "pulse-heat": {
      what: "how much of your account you risk if you take every ready name",
      how: "the sum of each trade's rupee risk at your capital, against your profile's cap (8% or 12%).",
      source: "ours (uplift A10, ui/js/card.js portfolioHeat)",
    },
    "pulse-data": {
      what: "the session the whole tool is showing",
      how: "End-of-day means closing-session data. The status above says if a live feed is active.",
      source: "payload.session",
    },
    "pulse-stale": {
      what: "ASM/ESM list age, which differs from the market date",
      how: "ASM/ESM use a separate schedule. “As of” is file date; “session” is market date. Gap counts sessions, not build age.",
      source: "payload.intel.meta.{status,as_of} · session from payload.session, age from payload.sessionDates",
    },
  };

  function esc(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/"/g, "&quot;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  // The hover title for one key: "what · extra" on the first line, "how" on the
  // second (a native tooltip renders the newline). `extra` is the element's own
  // value-bearing text — passed in by the call site, never stored here twice.
  function title(key, extra) {
    var t = TERMS[key];
    if (!t) return "";
    var head = t.what;
    if (extra !== undefined && extra !== null && String(extra).trim() !== "") {
      head = head + " · " + String(extra).trim();
    }
    return t.how ? (head + "\n" + t.how) : head;
  }

  var COPY = {
    version: 1,
    terms: TERMS,
    has: function (key) { return !!TERMS[key]; },
    keys: function () { return Object.keys(TERMS); },
    size: function () { return Object.keys(TERMS).length; },
    entry: function (key) { return TERMS[key] || null; },
    title: title,
    what: function (key) { return TERMS[key] ? TERMS[key].what : ""; },
    how: function (key) { return TERMS[key] ? TERMS[key].how : ""; },
    source: function (key) { return TERMS[key] ? TERMS[key].source : ""; },
    // ` data-explain="key" title="…"` — for HTML-string call sites, so the key and
    // its sentence can never drift apart in the markup.
    attrs: function (key, extra) {
      if (!TERMS[key]) return "";
      return ' data-explain="' + esc(key) + '" title="' + esc(title(key, extra)) + '"';
    },
  };

  root.SATMapsCopy = COPY;
  // The global helper named in the A.1 brief; identical to SATMapsCopy.title.
  root.copyTitle = function (key, extra) { return title(key, extra); };
  root.copyAttrs = function (key, extra) { return COPY.attrs(key, extra); };
})(typeof window !== "undefined" ? window : this);
