/* ui/js/explore.js — Step 5: the four Explore screens and their routing.
 *
 * Desk V2 §2/§5: Desk V2 is ONE screen. Everything else is a separate screen
 * reached from the Explore menu, and each carries ONE job with ONE sentence at the
 * top saying what that screen is for. No screen is reachable only by keyboard.
 *
 * This file does NOT rewrite the eight legacy renderers. It wraps them: each
 * EXPLORE screen names the host element it shows, the one-line purpose, and the
 * legacy view it puts behind that host. That keeps the risk of Step 5 in the
 * routing, not in a rewrite of working views, and it is why nothing is lost when
 * a legacy id changes.
 */
"use strict";
(function () {
  const el = (tag, cls, txt) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt !== undefined && txt !== null) e.textContent = String(txt);
    return e;
  };

  /* The screen table. `host` is the id in shell.html; `view` is the legacy
   * STATE.view value; `purpose` is the ONE sentence (Desk V2 §5).
   *
   * V1-C (2026-10-07, amateur-comprehension pass). The owner said, of the built
   * artifact: "I don't understand the things on almost all the screens, even after
   * redesign." That is a comprehension failure, not a layout failure, so this table
   * gained three fields that the header now renders:
   *   · `next`    — ONE imperative sentence: what to do first on this screen.
   *   · `unknown` — ONE sentence naming what this screen CANNOT tell you. The
   *                 whole-tool language gate in design/BANANAPATTERNS_COMPARATIVE_
   *                 AUDIT_2026-10-07.md §7 asks "What is unknown?" and no screen
   *                 answered it.
   *   · `words`   — the abbreviations and shorthands that actually appear on THIS
   *                 screen, each with its plain meaning. Written in ASD-STE100 style:
   *                 short sentences, active voice, one idea per sentence, no jargon
   *                 inside a definition, and no term defined with itself.
   * The `words` list is a decoder, not a glossary: it only carries terms a reader
   * meets on that screen, and tools/ux_comprehension_test.cjs fails if a screen
   * carries a term the list does not explain. */
  const SCREENS = {
    market: {
      host: "map", view: "map", label: "Market map",
      purpose: "This map shows every name. Larger tiles have more traded value. Use it to view activity, not to choose a trade.",
      next: "To start, pick a tile to open that stock. Use the search box when you already have a name in mind.",
      unknown: "Not on this screen: a bigger tile is not a better trade. Nothing here is ranked or scored.",
      words: [
        ["Traded value", "The rupees that changed hands today, added up."],
        ["Tile size", "Tile area follows traded value. It does not follow quality."],
        ["Session", "One trading day. The date in the masthead is the day the data covers."],
      ],
    },
    breadth: {
      host: "breadthwrap", view: "breadth", label: "Breadth",
      purpose: "This screen shows how many stocks rose or fell today. Use it to see if a move affected many stocks.",
      next: "To start, read the market state. Then check whether the moving-average lines agree with it.",
      unknown: "Not on this screen: which stocks moved. Breadth counts them and does not name them.",
      words: [
        ["50-day average", "The mean closing price over the last 50 trading days."],
        ["Net breadth", "Risers minus fallers, counted per 100 stocks."],
        ["MBI", "Market breadth index. The tool's single number for how wide a move is."],
        ["BEAR / BULL / SIDEWAYS", "The market state. BEAR means 40% or fewer eligible stocks are above their own 50-day average."],
        ["Eligible stock", "A stock that passes the tool's basic price, turnover and data checks."],
        ["n = 500", "The number of past cases behind that percentage. A larger n is stronger evidence."],
      ],
    },
    setups: {
      host: "radarwrap", view: "radar", label: "All setups",
      purpose: "This screen lists setups found today, in strength order. Select a name to open its plan.",
      next: "To start, open a name and read its plan. Nothing on this list is an instruction to buy.",
      unknown: "Not on this screen: whether the setup works. No setup here has been tested forward.",
      words: [
        ["Setup", "A shape in the price chart. It is not a forecast."],
        ["Trigger", "The price at which the setup becomes active."],
        ["Retest", "The price comes back down to the breakout level."],
        ["Stop", "The price at which the plan admits it is wrong."],
        ["E1 / E2 / E3", "The three entry styles. E1 buys the break, E2 buys a strong close, E3 waits for the price to come back."],
        ["EP", "Episodic pivot: a sudden large move after news or results."],
        ["Eligible", "This stock passed the tool's basic price, turnover and data checks."],
        /* The row stamp is a short code with the meaning in a hover title. A reader on
           a touch screen or reading quickly has no way to expand it, so the codes are
           decoded here. Renaming the stamp itself is a layout change in a 76px row
           that must be measured before it is made, not assumed — see the receipt. */
        ["PB / SQ / SX / VCP / BASE / ACT", "PB is a pullback, SQ a squeeze, SX a setup, VCP shrinking drops, BASE a structure, ACT busy trading."],
      ],
    },
    record: {
      host: "trackwrap", view: "track", label: "Track record",
      purpose: "This screen lists past calls and their results. Open a date to review each call and its return.",
      next: "To start, open a published date. Read the count before you read the percentage.",
      unknown: "Not on this screen: what happens next. Past results do not repeat themselves.",
      words: [
        ["Median", "The middle result. Half the calls did better, half did worse."],
        ["Breakout", "A price move above a level that had been holding."],
        ["n", "How many cases are in that row. Below about 30, read the number as noise."],
        ["EP", "Episodic pivot: a sudden large move after news or results."],
        ["IPO", "Initial public offering: the first day a company's shares trade."],
        ["Trigger", "The price at which a call becomes active."],
        ["Published day", "A session the tool recorded live, as it happened."],
        ["Reconstructed day", "A session the tool rebuilt afterwards from stored data. It is weaker evidence."],
        ["Snapshot", "A saved copy of one session's data, kept so the record can be checked."],
      ],
    },
    themes: {
      /* DEC-113 / S-14c (2026-10-10). Themes used to name the SAME host and the SAME
       * legacy view as Matrix, so the two routes rendered one screen and the two
       * screenshots were byte-identical (FEATURE_UX_AUDIT_2026-10-10, "Themes" row).
       * Matrix keeps #matrixwrap - it is the comparison table (grain/sort/direction/
       * filter/export). Themes is group DISCOVERY and now owns #themeswrap + view
       * "themes", which the existing `dataset.screen === "matrix"` branch in
       * renderMatrix leaves untouched. Deep Themes rebuild (ranked/top/emerging lists,
       * selected history, cohort restore) stays with S-41; this split only stops the
       * Matrix comparator from reaching Themes, and changes no top/emerging membership
       * and no ranking or financial math. */
      host: "themeswrap", view: "themes", label: "Themes",
      purpose: "This screen compares returns, momentum, and breadth by sector and theme.",
      next: "To start, sort by relative strength. Then open a leading group to see the stocks inside it.",
      unknown: "Not on this screen: how long a group stays strong. A leader today can lag tomorrow.",
      words: [
        ["Relative strength (RS)", "How a group performed compared with the whole market."],
        ["pp", "Percentage points. The plain gap between two percentages."],
        ["Breadth", "The share of stocks in the group that are taking part in the move."],
        ["Sector", "A broad industry group, for example energy or banks."],
      ],
    },
    flow: {
      host: "bubblewrap", view: "bubbles", label: "Flow",
      purpose: "This screen compares traded value and price changes across stocks. Use it to find unusual volume and turnover.",
      next: "To start, hover a dot to read that stock. Then click a sector name to look inside it.",
      unknown: "Not on this screen: a reason. Unusual volume is a fact about today, not a reason to buy.",
      words: [
        ["Dot", "One stock. Left and right is its return, and size is its traded value."],
        ["Trays", "Stocks held aside in their own strip so one extreme value cannot squash the rest."],
        ["Left out", "Stocks with no group name. The tool counts them and does not hide them."],
        ["Window", "The number of trading days the returns are measured over."],
        /* The theme ribbon sits above this screen and stamps its pills "+8.2pp RS" and
           "b 42%". Widening those pills is a layout change in a fixed-height ribbon
           that has to be measured before it is made, so the terms are decoded here in
           the meantime, next to the numbers they label. */
        ["RS", "Relative strength: how that group or stock performed compared with the whole market."],
        ["pp", "Percentage points. The plain gap between two percentages."],
        ["b 42%", "The share of stocks in that group that trade above their own 50-day average."],
      ],
    },
    rrg: {
      host: "rrgwrap", view: "rrg", label: "RRG",
      purpose: "RRG (Relative Rotation Graph) compares each sector's strength and change in strength with an equal-weight market series. The series uses bhavcopy, NSE's end-of-day price file.",
      next: "To start, follow one group across the four quadrants. Read which way it moves, not one single point.",
      unknown: "Not on this screen: when a group turns. The graph describes the past.",
      words: [
        ["RRG", "Relative rotation graph: one picture of how each group's strength changes over time."],
        ["Quadrant", "One of four positions: leading, weakening, lagging, improving."],
        ["Relative strength", "A group's performance compared with the market."],
        ["Momentum", "Whether that relative strength is rising or falling."],
        ["Bhavcopy", "The end-of-day price file published by the exchange. It is the source for these prices."],
      ],
    },
    matrix: {
      host: "matrixwrap", view: "matrix", label: "Matrix",
      purpose: "This table shows sector breadth and daily strength.",
      next: "To start, compare one row with another on the same column. Open a row to see the stocks behind it.",
      unknown: "Not on this screen: a decision. A high reading in one column is not a buy signal.",
      words: [
        ["RS", "Relative strength: performance compared with the market."],
        ["pp", "Percentage points. The plain gap between two percentages."],
        ["Breadth", "The share of stocks in the group that are taking part in the move."],
      ],
    },
    health: {
      host: "datahealthwrap", view: "health", label: "Data health",
      purpose: "This screen shows source status, build times, and data checks.",
      next: "To start, read the source dates. If a date is old, do not trust a number built from it.",
      unknown: "Not on this screen: what a missing source would have shown. The tool reports what it has.",
      words: [
        ["Source", "The file or feed the numbers came from."],
        ["Session date", "The trading day the data covers. It is usually not today's date."],
        ["Stale", "The data is older than the tool expects."],
        ["Build", "The run that turned the source files into this page."],
        ["Provenance", "The record of where a number came from and when."],
        ["MBI", "Market breadth index. The tool's single number for how wide a move is."],
        ["EP", "Episodic pivot: a sudden large move after news or results."],
        ["IPO", "Initial public offering: the first day a company's shares trade."],
        ["IPO identity", "How the tool decides that a new listing really is an IPO, and which day it started trading."],
      ],
    },
    watchlist: {
      host: "watchlistwrap", view: "watchlist", label: "Watchlist",
      purpose: "This screen shows the monitor's bounded shortlist — one gauge row per watched name, with how far the last recorded price sits from the frozen level. A watch is not a position.",
      next: "To start, set the level you care about. Then check the last recorded price against it.",
      unknown: "Not on this screen: a live quote. The price shown is the last one in the data.",
      words: [
        ["Watch", "A stock you asked the tool to keep an eye on. It is not a position."],
        ["Frozen level", "A price you set earlier. It does not move when the market moves."],
        ["Last recorded price", "The most recent price in the data. It is not a live quote."],
        ["RS", "Relative strength: how the stock performed compared with the whole market."],
        ["pp", "Percentage points. The plain gap between two percentages."],
        ["SEBI", "The Securities and Exchange Board of India. The market regulator."],
      ],
    },
    lab: {
      host: "labwrap", view: "lab", label: "Lab",
      purpose: "This screen shows research studies and their evidence. It does not show live signals.",
      next: "To start, pick one question and read its status. Stop when the status is not 'kept'.",
      unknown: "Not on this screen: finished answers. Almost every question here is still open.",
      words: [
        ["Research item", "One question someone wrote down. It is not a signal."],
        ["Kept", "The evidence was accepted. That question is answered."],
        ["Waiting", "The evidence has not been produced yet."],
        ["Blocked", "The evidence cannot be produced yet. The reason is named."],
        ["Definition needed", "The question is not precise enough to test."],
        ["n = 69", "The number of cases the result rests on."],
        ["Source label (for example TRH-04-006)", "A reference to the note or paper the idea came from. It is a filing label, not a ticker."],
        ["EP", "Episodic pivot: a sudden large move after news or results."],
        ["IPO", "Initial public offering: the first day a company's shares trade."],
        ["VWAP", "Volume-weighted average price: the average price, weighted by how much traded at each price."],
        ["ATR", "Average true range: how far a stock usually moves in one day."],
        ["EMA", "Exponential moving average: an average that leans on the most recent days."],
        ["Derived", "The tool adapted the original rule to end-of-day data. It is not the original test."],
        ["HV", "High volume: today's volume is above the stock's own 250-day maximum."],
        ["NSE", "The National Stock Exchange of India. The exchange the price data comes from."],
        ["P8", "The name of one exit rule in the tool. It sells when the close falls below a short moving average."],
        ["Source code (TRH, PIN, WRI)", "The filing label for where an idea came from. The letters name the source family, not a stock."],
      ],
    },
    screener: {
      host: "screenerwrap", view: "screener", label: "Screener",
      purpose: "This screen turns a rule you can read into a list of matching names. A match is not a trade instruction or tested result.",
      next: "To start, build the rule and accept it. Then read the matching names, open one, or add it to your shortlist.",
      unknown: "Not on this screen: proof of profit. A match means the rule was satisfied and nothing more.",
      words: [
        ["Rule", "One condition, for example 'price is above the 50-day average'."],
        ["Match", "A stock that satisfied every condition in the rule."],
        ["Check", "The tool's own test of your rule. It finds mistakes, not profit."],
        ["Catalogue", "The list of conditions the screener is allowed to use."],
        ["Shortlist", "Names you asked the tool to keep an eye on. A name on this list is not a position."],
      ],
    },
  };

  const ORDER = ["market", "breadth", "setups", "record"];
  const SECONDARY = ["themes", "flow", "rrg", "matrix", "watchlist", "health", "lab", "screener"];

  /* Every legacy container. Hidden by default so a screen can never show two
   * things at once — the bug the four-screen budget exists to prevent. */
  /* themeswrap is Themes' own host (DEC-113 / S-14c). It MUST be in this
   * list or hideAll() leaves the previous screen up underneath it. */
  const ALL_HOSTS = ["map", "breadthwrap", "matrixwrap", "themeswrap", "bubblewrap", "rrgwrap",
    "radarwrap", "trackwrap", "datahealthwrap", "watchlistwrap", "labwrap", "screenerwrap", "screen-s1", "screen-s2", "screen-s3", "screen-s4"];

  function hideAll() {
    for (const id of ALL_HOSTS) {
      const e = document.getElementById(id);
      if (e) e.style.display = "none";
    }
  }

  function currentScreen() {
    try { return localStorage.getItem("satmaps_screen") || "today"; } catch (e) { return "today"; }
  }

  function signalMotionOk() {
    return !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function wipe(node) {
    if (!node || !signalMotionOk()) return;
    node.classList.remove("sig-wipe");
    void node.offsetWidth;
    node.classList.add("sig-wipe");
    node.addEventListener("animationend", () => node.classList.remove("sig-wipe"), { once: true });
  }

  function focusScreen(node) {
    if (!node) return;
    if (!node.hasAttribute("tabindex")) node.setAttribute("tabindex", "-1");
    try { node.focus({ preventScroll: true }); } catch (e) { try { node.focus(); } catch (e2) {} }
  }

  /* Publish the active route on <html data-screen="…">. Wrapped, because the
     screen's own band-hiding rule in app.css keys off this attribute and a throw
     here would leave the previous screen visible under the new one. A missing
     documentElement is a stub harness, not a browser, and must not break routing. */
  function publishScreen(screen) {
    try {
      const root = document && document.documentElement;
      if (root && root.dataset) root.dataset.screen = screen;
    } catch (e) { /* routing never blanks the app */ }
  }

  function go(screen) {
    if (typeof window.xhSet === "function") window.xhSet(null);
    if (screen === "today") return goToday();
    const s = SCREENS[screen];
    if (!s) return goToday();
    /* The current screen is published on <html> so the work screens (Lab, IPO,
       EP, Screener, Health, Watchlist) can hide the unrelated market bands above
       their first result (BananaPatterns audit 2026-10-07, priority 1). Every
       hidden value stays on Today - nothing is deleted, only moved out of the
       reading path. Guarded because this file's contract is that routing never
       throws: tools/test_explore_early_route_intent.cjs runs go() against a bare
       DOM stub, and a routing call that dies before it hides the previous screen
       leaves two screens up at once. */
    publishScreen(screen);
    const layout = document.getElementById("today-hero-layout");
    if (layout) {
      layout.classList.remove("is-today");
      layout.classList.add("is-explore");
      layout.classList.toggle("is-explore-map", s.host === "map");
    }
    const cardsHero = document.getElementById("cards-hero");
    if (cardsHero) cardsHero.style.display = s.host === "map" ? "" : "none";
    hideAll();
    // TODAY must be hidden here, not just by hideAll's legacy list: the measured
    // result was every Explore screen showing `visibleSurfaces: ['today', <host>]`
    // (2026-09-26), i.e. two screens at once - exactly what the four-screen rule
    // exists to prevent. The purpose bar is rebuilt per screen by mountPurpose().
    const t = document.getElementById("today");
    if (t) t.style.display = "none";
    const host = document.getElementById(s.host);
    if (!host) {
      // The host is gone. Say so instead of rendering an empty page: this is the
      // failure the handoff's "no view may become unreachable" rule exists to
      // catch, and a stated miss is recoverable where a blank screen is not.
      showMissing(s);
      return;
    }
    host.style.display = "";
    mountPurpose(host, s);
    if (screen === "health") {
      renderDataHealth(host);
      /* S-64: the Live inputs section (provider capability / clocks / gaps /
         rate limits / redacted outbox) is appended to the same Health surface. */
      if (window.SatMapsFeedHealth && typeof window.SatMapsFeedHealth.renderHealth === "function") {
        window.SatMapsFeedHealth.renderHealth(host);
      }
    } else if (screen === "watchlist" && window.SatMapsFeedHealth && typeof window.SatMapsFeedHealth.renderWatchlist === "function") {
      window.SatMapsFeedHealth.renderWatchlist(host);
    } else if (screen === "lab" && window.SATMAPS_LAB && typeof window.SATMAPS_LAB.mount === "function") {
      window.SATMAPS_LAB.mount(host);
    } else if (screen === "screener" && window.SATMAPS_SCREENER && typeof window.SATMAPS_SCREENER.mount === "function") {
      window.SATMAPS_SCREENER.mount(host);
      /* S-68: the draft-rule surface (an editable controlled-catalogue tree whose
         Accept loads it into the deterministic evaluator) mounts after the preset
         card in the same host. Optional by construction. */
      if (window.SATMapsScreenerDraft && typeof window.SATMapsScreenerDraft.mount === "function") {
        window.SATMapsScreenerDraft.mount(host);
      }
    }
    try {
      if (typeof STATE !== "undefined") STATE.view = s.view;
      try { localStorage.setItem("satmaps_screen", screen); } catch (e) {}
      // app.js may not have initialized STATE yet if a user clicks a visible
      // primary tab during the shell's earliest parse/boot window. Persist the
      // matching view even in that case so its STATE initializer does not
      // re-enter Cards/Today after accepting the routed screen.
      try { localStorage.setItem("satmaps_view", s.view); } catch (e) {}
      // Data Health owns its complete surface. Calling the legacy renderer with
      // STATE.view="health" falls through to the classic cards path and re-opens
      // #map below it, producing two screens at once.
      if (screen !== "health" && screen !== "watchlist" && screen !== "lab" && screen !== "screener") {
        try { if (typeof render === "function") render(); } catch (e) {}
      }
    } catch (e) { /* routing never blanks the app */ }
    const focusNode = s.host === "map"
      ? (document.getElementById("cards-hero") || layout)
      : host;
    wipe(focusNode);
    focusScreen(focusNode);
    syncPrimaryNav(screen);
  }

  function goToday() {
    hideAll();
    publishScreen("today");
    const layout = document.getElementById("today-hero-layout");
    if (layout) {
      layout.classList.remove("is-explore", "is-explore-map");
      layout.classList.add("is-today");
    }
    const cardsHero = document.getElementById("cards-hero");
    if (cardsHero) cardsHero.style.display = "";
    // the purpose bar belongs to an Explore screen only; leaving it up on TONIGHT
    // showed the last-visited screen's sentence (measured 2026-09-26: TONIGHT still
    // carried the "Track record" purpose line)
    const bar = document.getElementById("explore-purpose");
    if (bar && bar.parentNode) bar.parentNode.removeChild(bar);
    const t = document.getElementById("today");
    if (t) {
      t.style.display = "";
    }
    try { localStorage.setItem("satmaps_screen", "today"); } catch (e) {}
    try {
      if (typeof STATE !== "undefined") {
        STATE.view = "cards";
        STATE.beginnerStep = "s1";
        try { localStorage.setItem("satmaps_view", "cards"); } catch (e) {}
      }
      if (typeof render === "function") render();
      else if (t && typeof window.renderToday === "function") window.renderToday(t);
      if (typeof renderPulseStrip === "function") renderPulseStrip();
    } catch (e) { if (t && typeof window.renderToday === "function") window.renderToday(t); }
    const focusNode = document.getElementById("cards-hero") || layout || t;
    wipe(focusNode);
    focusScreen(focusNode);
    syncPrimaryNav("today");
  }

  function syncPrimaryNav(screen) {
    const nav = document.getElementById("satmaps-primary-nav");
    if (!nav) return;
    const isSecondary = SECONDARY.includes(screen);
    const active = isSecondary ? document.getElementById("nav-more")
      : (screen === "today" ? document.getElementById("nav-today") :
        nav.querySelector('[data-screen="' + screen + '"]') || nav.querySelector('[data-view="' + ((SCREENS[screen] || {}).view || "") + '"]'));
    nav.querySelectorAll(".satmaps-nav-tab").forEach((b) => {
      const on = b === active;
      b.classList.toggle("is-active", on);
      if (on) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    });
    const pill = nav.querySelector(".nav-active-pill");
    if (active && pill) {
      const navRect = nav.getBoundingClientRect(), rect = active.getBoundingClientRect();
      pill.style.width = rect.width + "px";
      pill.style.transform = "translateX(" + (rect.left - navRect.left) + "px)";
    }
  }


  /* Tonight session column collapse (owner 2026-09-28). Visual layout only —
     keeps #today DOM intact, persists satmaps.todayRailCollapsed, default expanded.
     Attribution-ID: attr-satmaps-chip-rail-20260928-001 */
  const RAIL_LS_KEY = "satmaps.todayRailCollapsed";
  function ensureTodayRailToggle(rail) {
    if (!rail) return;
    const layout = document.getElementById("today-hero-layout");
    if (!layout) return;
    let btn = document.getElementById("today-rail-toggle");
    if (!btn) {
      btn = document.createElement("button");
      btn.type = "button";
      btn.id = "today-rail-toggle";
      btn.className = "today-rail-toggle";
      btn.setAttribute("aria-controls", "today-rail");
      rail.insertBefore(btn, rail.firstChild);
      btn.addEventListener("click", () => {
        const next = !layout.classList.contains("rail-collapsed");
        applyTodayRailCollapsed(next);
      });
    } else if (btn.parentNode !== rail) {
      rail.insertBefore(btn, rail.firstChild);
    }
    let collapsed = false;
    try { collapsed = localStorage.getItem(RAIL_LS_KEY) === "1"; } catch (e) { collapsed = false; }
    applyTodayRailCollapsed(collapsed);
  }
  function applyTodayRailCollapsed(collapsed) {
    const layout = document.getElementById("today-hero-layout");
    const btn = document.getElementById("today-rail-toggle");
    if (!layout) return;
    layout.classList.toggle("rail-collapsed", !!collapsed);
    try { localStorage.setItem(RAIL_LS_KEY, collapsed ? "1" : "0"); } catch (e) {}
    if (btn) {
      btn.setAttribute("aria-expanded", collapsed ? "false" : "true");
      btn.title = collapsed ? "Show session" : "Hide session";
      btn.setAttribute("aria-label", collapsed ? "Show session column" : "Hide session column");
      btn.textContent = collapsed ? "Session ◂" : "Hide session ▸";
    }
  }

  function mountHeader() {
    const nav = document.getElementById("satmaps-primary-nav");
    const viewNav = document.querySelector(".header-row-map .viewmodes");
    const slot = document.getElementById("satmaps-view-nav");
    const actions = document.getElementById("satmaps-actions");
    const toolbar = document.getElementById("cards-controls");
    const rail = document.getElementById("today-rail");
    const mapSlot = document.getElementById("cards-map-slot");
    const statSlot = document.getElementById("satmaps-stat-slot");
    if (!nav || !slot || !actions || !toolbar || !rail || !mapSlot || !statSlot) return false;
    if (viewNav && viewNav.parentNode !== slot) {
      const order = [["map", "Map"], ["bubbles", "Flow"], ["breadth", "Breadth"], ["radar", "Setups"], ["track", "Record"]];
      const keep = new Set(order.map((pair) => pair[0]));
      order.forEach(([key, label]) => {
        const b = viewNav.querySelector('button[data-view="' + key + '"]');
        if (!b) return;
        b.classList.add("satmaps-nav-tab");
        b.textContent = label;
        viewNav.appendChild(b);
      });
      [...viewNav.querySelectorAll("button[data-view]")].forEach((b) => {
        if (!keep.has(b.dataset.view)) b.remove();
      });
      viewNav.classList.add("satmaps-primary-tabs");
      viewNav.setAttribute("aria-label", "Primary navigation");
      slot.replaceWith(viewNav);
      viewNav.id = "satmaps-view-nav";
    }
    // The legacy view handler is registered by app.js on each button. The
    // relocated primary tabs must still own a reliable route when that handler
    // is missed by a cold/partially-mounted shell. Check after the button's own
    // handler has run; only repair a route that did not actually mount.
    if (viewNav && !viewNav.dataset.routeGuardWired) {
      viewNav.addEventListener("click", (ev) => {
        const button = ev.target && ev.target.closest && ev.target.closest("button[data-view]");
        if (!button || !viewNav.contains(button)) return;
        const screenByView = { map: "market", bubbles: "flow", breadth: "breadth", radar: "setups", track: "record" };
        const screen = screenByView[button.dataset.view];
        if (!screen) return;
        queueMicrotask(() => {
          const host = document.getElementById(SCREENS[screen].host);
          const visible = !!(host && host.getClientRects().length && getComputedStyle(host).display !== "none");
          const today = document.getElementById("today");
          const todayHidden = !today || getComputedStyle(today).display === "none";
          const mounted = screen !== "breadth" || !!(host && host.querySelector(".bc-blocks .bc-block"));
          if (currentScreen() !== screen || !visible || !todayHidden || !mounted) go(screen);
        });
      });
      viewNav.dataset.routeGuardWired = "1";
    }
    const settings = document.getElementById("btn-open-settings");
    const status = document.getElementById("live-status-pill");
    [settings, status].forEach((node) => { if (node && node.parentNode !== actions) actions.appendChild(node); });
    if (settings) { settings.className = "header-icon-button"; settings.textContent = "⚙"; settings.title = "Settings and gates"; settings.setAttribute("aria-label", "Settings and gates"); }
    if (status) { status.className = "satmaps-status offline"; status.title = "OFFLINE · EOD — end-of-day file, no live feed"; }
    const period = document.querySelector(".header-row-map > .modes[aria-label='Period']");
    const options = document.querySelector(".header-row-map .view-menu-wrap");
    const stateLabel = document.getElementById("modestatus");
    [period, options, stateLabel].forEach((node) => { if (node) toolbar.appendChild(node); });
    const sort = document.getElementById("sort-theme");
    if (sort) {
      const sortRow = sort.closest(".vp-row");
      if (sortRow && sortRow.parentNode !== toolbar) toolbar.appendChild(sortRow);
      sort.setAttribute("aria-label", "Theme sort");
    }
    const searchWrap = document.querySelector("#filterbar-details .fb-search-wrap");
    if (searchWrap && searchWrap.parentNode !== toolbar) toolbar.appendChild(searchWrap);
    const today = document.getElementById("today"), map = document.getElementById("map"), pulse = document.getElementById("pulse-strip");
    if (today && today.parentNode !== rail) rail.appendChild(today);
    try { ensureTodayRailToggle(rail); } catch (e) {}
    if (map && map.parentNode !== mapSlot) mapSlot.appendChild(map);
    if (pulse && pulse.parentNode !== statSlot) statSlot.appendChild(pulse);
    const session = document.getElementById("satmaps-session-chip");
    if (session && actions && session.parentNode !== actions) actions.insertBefore(session, actions.firstChild);
    if (session && typeof DATA !== "undefined" && DATA.session) {
      session.textContent = String(DATA.session) + " · EOD";
      // S-14e: the strip's SURV FEED cell replaced the old EOD data cell, so the
      // session's own explain (pulse-data: "the session the whole tool is showing")
      // moves onto this masthead stamp — the same value, the same copy entry.
      try {
        if (typeof applyExplainKey === "function") { applyExplainKey(session, "pulse-data"); }
        else if (window.SATMapsCopy && typeof window.SATMapsCopy.title === "function" && !session.getAttribute("title")) {
          session.setAttribute("data-explain", "pulse-data");
          session.setAttribute("title", window.SATMapsCopy.title("pulse-data"));
        }
      } catch (e) { /* copy is never fatal */ }
    }
    const todayBtn = document.getElementById("nav-today");
    const moreBtn = document.getElementById("nav-more"), menu = document.getElementById("nav-more-menu");
    if (menu && !menu.dataset.built) {
      SECONDARY.forEach((key) => {
        const item = SCREENS[key]; if (!item) return;
        const b = el("button", "satmaps-more-item", item.label);
        b.type = "button"; b.setAttribute("role", "menuitem"); b.dataset.screen = key;
        b.title = item.purpose; menu.appendChild(b);
      });
      menu.dataset.built = "1";
    }
    // The primary nav is a horizontal scroll container at desktop/laptop widths.
    // Keep the single More menu outside that clipping/scrolling ancestor.
    if (menu && menu.parentNode !== document.body) document.body.appendChild(menu);
    if (todayBtn && !todayBtn.dataset.wired) { todayBtn.addEventListener("click", goToday); todayBtn.dataset.wired = "1"; }
    if (moreBtn && menu && !moreBtn.dataset.wired) {
      const menuItems = () => [...menu.querySelectorAll(".satmaps-more-item:not([disabled])")];
      const placeMenu = () => {
        if (menu.hidden) return;
        const anchor = moreBtn.getBoundingClientRect();
        const box = menu.getBoundingClientRect();
        const margin = 8;
        const left = Math.max(margin, Math.min(anchor.right - box.width, window.innerWidth - box.width - margin));
        const below = anchor.bottom + margin;
        const top = below + box.height <= window.innerHeight - margin
          ? below
          : Math.max(margin, anchor.top - box.height - margin);
        menu.style.left = Math.round(left) + "px";
        menu.style.top = Math.round(top) + "px";
      };
      const closeMenu = (returnFocus) => {
        if (menu.hidden) return;
        menu.hidden = true;
        moreBtn.setAttribute("aria-expanded", "false");
        if (returnFocus) moreBtn.focus();
      };
      const openMenu = () => {
        menu.hidden = false;
        moreBtn.setAttribute("aria-expanded", "true");
        placeMenu();
        const first = menuItems()[0];
        if (first) first.focus();
      };
      moreBtn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        if (menu.hidden) openMenu(); else closeMenu(false);
      });
      menu.addEventListener("click", (ev) => {
        const b = ev.target.closest("[data-screen]");
        if (b && menu.contains(b)) { closeMenu(false); go(b.dataset.screen); }
      });
      menu.addEventListener("keydown", (ev) => {
        const items = menuItems();
        const index = items.indexOf(document.activeElement);
        if (ev.key === "Escape") { ev.preventDefault(); closeMenu(true); return; }
        if (ev.key === "Tab") { closeMenu(false); return; }
        if (!items.length) return;
        let next = null;
        if (ev.key === "ArrowDown") next = (index + 1 + items.length) % items.length;
        else if (ev.key === "ArrowUp") next = (index - 1 + items.length) % items.length;
        else if (ev.key === "Home") next = 0;
        else if (ev.key === "End") next = items.length - 1;
        if (next !== null) { ev.preventDefault(); items[next].focus(); }
      });
      document.addEventListener("click", (ev) => {
        if (!menu.hidden && !menu.contains(ev.target) && !moreBtn.contains(ev.target)) closeMenu(false);
      });
      document.addEventListener("focusin", (ev) => {
        if (!menu.hidden && !menu.contains(ev.target) && !moreBtn.contains(ev.target)) closeMenu(false);
      });
      document.addEventListener("keydown", (ev) => {
        if (ev.key === "Escape" && !menu.hidden) { ev.preventDefault(); closeMenu(true); }
      });
      window.addEventListener("resize", () => { if (!menu.hidden) placeMenu(); });
      window.addEventListener("scroll", () => { if (!menu.hidden) placeMenu(); }, true);
      moreBtn.dataset.wired = "1";
    }
    const search = document.getElementById("header-search-button"), input = document.getElementById("fb-search");
    if (search && input && !search.dataset.wired) { search.addEventListener("click", () => { openCommandPalette(); }); search.dataset.wired = "1"; }
    document.addEventListener("keydown", (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") { ev.preventDefault(); openCommandPalette(); }
    });
    window.addEventListener("resize", () => syncPrimaryNav(currentScreen()));
    syncPrimaryNav(currentScreen());
    return true;
  }

  /* the one-line purpose, inserted once per host */
  /* ── the screen header (V1-C, 2026-10-07) ───────────────────────────────────
     Before this change the header was one blue bar carrying the screen's label and
     its single purpose sentence. The owner's verdict on the built artifact was "I
     don't understand the things on almost all the screens, even after redesign",
     and the sweep in views/audit/ux_comprehension_after_20261007.json shows why:
     1222 visible strings carried 263 comprehension hazards — unexplained
     abbreviations, all-caps block labels and middle-dot meta chains.

     The header now answers four of the six questions the whole-tool language gate
     asks (design/BANANAPATTERNS_COMPARATIVE_AUDIT_2026-10-07.md §7), in this order —
     one focal point, then the reader's next question, then the honest limit:
       1. What does this page show?     → s.purpose (unchanged)
       2. What can I do here?           → s.next, one imperative sentence
       3. What does this measure mean?  → s.words, a decoder in a <details>
       4. What is unknown?              → s.unknown, on its own line
     "Can I return?" is the existing "← Tonight" button, moved under the text so it
     stops competing with the title for the first glance.

     `s.words` is a decoder, not a glossary: it carries only the terms a reader
     actually meets on that screen, and tools/ux_comprehension_test.cjs fails if a
     screen shows a term the list does not explain. The details element is CLOSED by
     default — the definition list is 200–400 words on Lab and must not become the
     new clutter above the working area. The summary names the count so the reader
     knows there is something to open. */
  function mountPurpose(host, s) {
    const id = "explore-purpose";
    let bar = document.getElementById(id);
    if (!bar) {
      bar = el("div", "explore-purpose");
      bar.id = id;
      host.parentNode.insertBefore(bar, host);
    }
    bar.innerHTML = "";

    const head = el("div", "xp-head");
    head.appendChild(el("b", "xp-title", s.label));
    head.appendChild(el("span", "purpose", s.purpose));
    bar.appendChild(head);

    const verbs = el("div", "xp-verbs");
    verbs.appendChild(el("span", "xp-next", s.next));
    verbs.appendChild(el("span", "xp-unknown", s.unknown));
    bar.appendChild(verbs);

    if (s.words && s.words.length) {
      const words = el("details", "xp-words");
      const sum = el("summary", null,
        "Words on this screen (" + s.words.length + ")");
      words.appendChild(sum);
      const dl = el("dl", "xp-wordlist");
      for (const pair of s.words) {
        dl.appendChild(el("dt", null, pair[0]));
        dl.appendChild(el("dd", null, pair[1]));
      }
      words.appendChild(dl);
      bar.appendChild(words);
    }

    const back = el("button", "ctrlbtn", "← Tonight");
    back.type = "button";
    back.addEventListener("click", goToday);
    const foot = el("div", "xp-foot");
    foot.appendChild(back);
    bar.appendChild(foot);

    if (s.host === "map") {
      const hero = document.getElementById("cards-hero");
      const slot = document.getElementById("cards-map-slot");
      if (hero && slot) hero.insertBefore(bar, slot);
    }
  }

  function showMissing(s) {
    const t = document.getElementById("today");
    if (!t) return;
    t.style.display = "";
    t.innerHTML = "";
    const box = el("div", "today-p-empty muted");
    box.textContent = `${s.label} is not available in this build. You can still use Tonight.`;
    t.appendChild(box);
    const back = el("button", "ctrlbtn", "Back to Tonight");
    back.type = "button";
    back.addEventListener("click", goToday);
    t.appendChild(back);
  }


  function dhSessionIndex(sessionDates, d) {
    if (!d || !sessionDates || !sessionDates.length) return -1;
    return sessionDates.indexOf(String(d));
  }

  function dhSessionIndexOrFloor(sessionDates, d) {
    // Exact session match, else latest session on or before d (display only).
    const exact = dhSessionIndex(sessionDates, d);
    if (exact >= 0) return { i: exact, exact: true };
    if (!d) return { i: -1, exact: false };
    const s = String(d);
    let best = -1;
    for (let i = 0; i < sessionDates.length; i++) {
      if (sessionDates[i] <= s) best = i;
      else break;
    }
    return { i: best, exact: false };
  }

  function dhFeedAsOf(D) {
    // Only feeds with an explicit as-of / session_end / sourceAsOf in the payload.
    // Never invent ages. Build session is the right edge of every bar.
    const session = D.session || null;
    const intelMeta = (D.intel && D.intel.meta) || D.meta || {};
    const tr = D.trackRecord || {};
    const ipo = D.ipoIdentity || {};
    const feeds = [];
    feeds.push({ id: "bhav", label: "Market / breadth session", asOf: session, note: "payload.session" });
    if (intelMeta.as_of) {
      feeds.push({ id: "surv", label: "Surveillance", asOf: String(intelMeta.as_of), note: "intel.meta.as_of" });
    }
    if (tr.session_end) {
      feeds.push({ id: "track", label: "Track record", asOf: String(tr.session_end), note: "trackRecord.session_end" });
    }
    if (ipo.sourceAsOf) {
      feeds.push({ id: "ipo", label: "IPO identity", asOf: String(ipo.sourceAsOf), note: "ipoIdentity.sourceAsOf" });
    }
    if (D.generated_at) {
      // date-only for the timeline axis (session calendar); keep full stamp in note
      const g = String(D.generated_at);
      const day = g.length >= 10 ? g.slice(0, 10) : g;
      feeds.push({ id: "gen", label: "Artifact generated", asOf: day, note: "generated_at " + g });
    }
    return { session: session, feeds: feeds };
  }

  function paintFreshnessTimeline(card, D) {
    const sessionDates = Array.isArray(D.sessionDates) ? D.sessionDates.map(String) : [];
    const info = dhFeedAsOf(D);
    const session = info.session;
    if (!session || !info.feeds.length) {
      card.appendChild(el("p", "dh-desc muted", "Source dates cannot be compared. The map session or a source date is missing."));
      return;
    }
    const sessionI = dhSessionIndex(sessionDates, session);
    // Window: last 15 sessions ending at build, or expand to include oldest feed as-of
    let startI = sessionI >= 0 ? Math.max(0, sessionI - 14) : 0;
    info.feeds.forEach((f) => {
      const i = dhSessionIndex(sessionDates, f.asOf);
      if (i >= 0 && i < startI) startI = i;
    });
    const endI = sessionI >= 0 ? sessionI : (sessionDates.length - 1);
    const win = (sessionDates.length && endI >= startI) ? sessionDates.slice(startI, endI + 1) : [session];
    const n = Math.max(1, win.length);

    const box = el("div", "dh-fresh");
    box.setAttribute("data-el", "feed-freshness-timeline");
    box.appendChild(el("h4", "dh-fresh-title", "Source dates compared with build session"));
    box.appendChild(el("p", "dh-fresh-cap",
      "Each bar shows data through its source date. Build session " + session +
      " is the right edge. Hatched area = sessions with no later source date in this build."));

    const axis = el("div", "dh-fresh-axis");
    axis.appendChild(el("span", null, win[0] || "—"));
    axis.appendChild(el("span", null, "build " + session));
    box.appendChild(axis);

    info.feeds.forEach((f) => {
      const row = el("div", "dh-fresh-row");
      row.setAttribute("data-feed", f.id);
      const lab = el("div", "dh-fresh-lab", f.label);
      const track = el("div", "dh-fresh-track");
      const placed = dhSessionIndexOrFloor(sessionDates, f.asOf);
      const fullAsOf = placed.i;
      // Map full-calendar index into the visible window
      let winI = -1;
      if (fullAsOf >= 0) {
        const asOfDate = sessionDates[fullAsOf];
        winI = win.indexOf(asOfDate);
      }
      const freshEnd = winI >= 0 ? winI + 1 : 0;
      const freshPct = (freshEnd / n) * 100;
      const stalePct = Math.max(0, 100 - freshPct);
      const fresh = el("i", "dh-fresh-bar");
      fresh.style.width = freshPct + "%";
      const stale = el("i", "dh-fresh-stale");
      stale.style.width = stalePct + "%";
      track.appendChild(fresh);
      if (stalePct > 0.5) track.appendChild(stale);
      const mark = el("i", "dh-fresh-end");
      mark.style.left = Math.min(100, Math.max(0, freshPct)) + "%";
      track.appendChild(mark);
      const gapSessions = (sessionI >= 0 && fullAsOf >= 0) ? (sessionI - fullAsOf) : null;
      let status = "as-of " + f.asOf;
      if (!placed.exact && fullAsOf >= 0) status += " (mapped to the nearest earlier session " + sessionDates[fullAsOf] + ")";
      if (gapSessions === 0) status += " · aligned";
      else if (gapSessions != null && gapSessions > 0) status += " · " + gapSessions + " session" + (gapSessions === 1 ? "" : "s") + " behind";
      else if (gapSessions != null && gapSessions < 0) status += " · " + Math.abs(gapSessions) + " ahead";
      else status += " · distance n/a";
      row.title = f.label + ": " + status + " (" + f.note + ")";
      const val = el("div", "dh-fresh-val", status);
      row.appendChild(lab);
      row.appendChild(track);
      row.appendChild(val);
      box.appendChild(row);
    });
    card.appendChild(box);
  }


  function renderDataHealth(host) {
    if (!host) host = document.getElementById("datahealthwrap");
    if (!host) return;
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const surv = (D.intel && D.intel.surveillance) || D.surveillance || {};
    const survMeta = (D.intel && D.intel.meta) || null;
    const survCount = Object.keys(surv).length;
    const session = D.session || "—";
    const survAsOf = survMeta && survMeta.as_of ? String(survMeta.as_of) : null;
    const sessionDates = Array.isArray(D.sessionDates) ? D.sessionDates.map(String) : [];
    const sourceI = survAsOf ? sessionDates.indexOf(survAsOf) : -1;
    const sessionI = session !== "—" ? sessionDates.indexOf(String(session)) : -1;
    const survGap = sourceI >= 0 && sessionI >= 0 ? sessionI - sourceI : null;
    const surveillanceAgeText = !survAsOf
      ? "Unavailable — source date not present"
      : survGap === 0
        ? "As of " + survAsOf + " · aligned with build session " + session
        : survGap > 0
          ? "As of " + survAsOf + " · " + survGap + (survGap === 1 ? " session" : " sessions") + " behind build " + session
          : survGap < 0
            ? "As of " + survAsOf + " · " + Math.abs(survGap) + (survGap === -1 ? " session" : " sessions") + " ahead of build " + session
            : "As of " + survAsOf + " · distance to build " + session + " unavailable";
    const mbiDays = D.mbiDays || (D.breadth && D.breadth.mbiDays) || [];
    const mbi = mbiDays.length ? mbiDays[mbiDays.length - 1] : null;
    const reg = (D.regime && (D.regime.regime || D.regime.label)) || "—";

    host.innerHTML = "";
    const card = el("div", "dh-card");
    card.appendChild(el("h3", null, "System Data Health & Feeds"));
    const grid = el("div", "dh-grid");
    const addItem = (k, v) => {
      const it = el("div", "dh-item");
      it.appendChild(el("span", "dh-k", k + ": "));
      it.appendChild(el("span", "dh-v", v));
      grid.appendChild(it);
    };
    addItem("Map session", session);
    addItem("Market state", reg);
    addItem("Rows in market map", String((D.rows || []).length));
    addItem("Symbols monitored", survCount + " symbols");
    addItem("Market breadth index (MBI)", mbi ? (mbi.dayColour + (mbi.warning ? " (warning)" : "")) : "Not present");
    addItem("Surveillance data date", surveillanceAgeText);
    card.appendChild(grid);
    paintFreshnessTimeline(card, D);
    host.appendChild(card);

    const warnCard = el("div", "dh-card");
    warnCard.appendChild(el("h3", null, "Active Warnings"));
    const warnings = [];
    if (mbi && mbi.warning) {
      warnings.push("Market health warning active: 3 or more breadth columns are red.");
    }
    if (!survAsOf) {
      warnings.push("Surveillance age is unknown — its source date is missing.");
    } else if (survGap > 0) {
      warnings.push("Surveillance data is " + survGap + (survGap === 1 ? " session" : " sessions") + " behind the map session " + session + " (source date " + survAsOf + ").");
    } else if (survGap < 0) {
      warnings.push("Surveillance source date " + survAsOf + " is " + Math.abs(survGap) + (survGap === -1 ? " session" : " sessions") + " ahead of the map session " + session + ".");
    } else if (survGap === null) {
      warnings.push("The gap from the map session " + session + " to surveillance source date " + survAsOf + " is unknown.");
    }
    if (!warnings.length) warnings.push("No active warning is reported by the available data checks.");
    for (const warning of warnings) warnCard.appendChild(el("p", "dh-desc", warning));
    host.appendChild(warnCard);
  }

  /* ── Ctrl-K command palette (reference frame 14). Minimal, inline, local:
     symbols + themes + navigation commands, keyboard-driven, no CDN. ─────────── */
  let PALETTE = null;
  function paletteRows(q) {
    const out = [];
    const query = (q || "").trim().toUpperCase();
    let rows = [];
    try { rows = (typeof window.allActiveRows === "function") ? window.allActiveRows() : (((window.DATA || {}).rows) || []); } catch (e) { rows = []; }
    const symSeen = new Set();
    let topSym = null;
    for (const r of rows) {
      if (out.length >= 6) break;
      const s = String(r.s || "").toUpperCase();
      if (!s || symSeen.has(s)) continue;
      const hay = s + " " + String(r.ind || "") + " " + String(r.sector || "");
      if (query && !hay.toUpperCase().includes(query)) continue;
      symSeen.add(s);
      if (!topSym) topSym = s;
      const move = (typeof r.c === "number" && isFinite(r.c)) ? ` · ${r.c >= 0 ? "+" : ""}${r.c.toFixed(1)}%` : "";
      out.push({
        kind: "sym", label: s, sub: (r.ind || r.sector || "stock") + move,
        run: () => { try { if (typeof window.openDrawer === "function") window.openDrawer(r.s); } catch (e) {} },
      });
    }
    /* S-68: the "Explain <symbol>" shortcut — the SAME disclosure as the stock
       drawer's own button (no free-form chat): it opens the drawer, then opens the
       inline assistant panel through window.SATMapsAssistant (the ONE explain
       service). It appears only when a symbol match exists. */
    if (topSym) {
      const explainRow = {
        kind: "explain", label: "Explain " + topSym,
        sub: "assistant · opens the drawer panel",
        run: () => {
          try { if (typeof window.openDrawer === "function") window.openDrawer(topSym); } catch (e) {}
          try {
            if (window.SATMapsAssistant && typeof window.SATMapsAssistant.open === "function") {
              window.SATMapsAssistant.open();
            }
          } catch (e) {}
        },
      };
      const symIdx = out.findIndex((x) => x.kind === "sym" && x.label === topSym);
      if (symIdx >= 0) out.splice(symIdx + 1, 0, explainRow);
      else out.unshift(explainRow);
    }
    let themes = [];
    try { themes = (window.DATA && Array.isArray(window.DATA.themes)) ? window.DATA.themes : []; } catch (e) { themes = []; }
    for (const t of themes) {
      if (out.length >= 10) break;
      const nm = String((t && t.name) || "");
      if (!nm) continue;
      if (query && !nm.toUpperCase().includes(query)) continue;
      out.push({
        kind: "theme", label: nm, sub: "theme · " + (t.sector || ""),
        run: () => {
          const card = document.getElementById("card-" + encodeURIComponent(nm));
          if (card && card.scrollIntoView) card.scrollIntoView({ block: "center" });
          else { try { if (typeof window.openThemeDrawer === "function") window.openThemeDrawer(nm); } catch (e) {} }
        },
      });
    }
    const cmds = [
      ["Go to Today", "today"], ["Go to Map", "market"], ["Go to Flow", "flow"],
      ["Go to Breadth", "breadth"], ["Go to Setups", "setups"], ["Go to Record", "record"],
      ["Go to RRG", "rrg"], ["Go to Matrix", "matrix"], ["Go to Health", "health"],
      ["Go to Watchlist", "watchlist"],
      ["Go to Lab", "lab"],
      ["Go to Screener", "screener"],
    ];
    for (const [label, key] of cmds) {
      if (query && !label.toUpperCase().includes(query) && !key.toUpperCase().includes(query)) continue;
      out.push({ kind: "nav", label, sub: "navigate", run: () => { if (key === "today") goToday(); else go(key); } });
    }
    return out.slice(0, 40);   // S-14d: 12-row cap lifted — .cmd-results scrolls (palette max-height 60vh)
  }

  function openCommandPalette() {
    if (PALETTE) { try { PALETTE.input.focus(); PALETTE.input.select(); } catch (e) {} return; }
    const wrap = el("div", "cmd-palette");
    wrap.id = "cmd-palette";
    const input = el("input", "cmd-input");
    input.type = "text";
    input.placeholder = "Search symbols, themes, commands…";
    input.setAttribute("aria-label", "Command palette");
    const list = el("div", "cmd-results");
    wrap.appendChild(input);
    wrap.appendChild(list);
    document.body.appendChild(wrap);
    const state = { items: [], sel: 0, input };
    const renderList = () => {
      list.innerHTML = "";
      state.items.forEach((it, i) => {
        const row = el("button", "cmd-row" + (i === state.sel ? " sel" : ""));
        row.type = "button";
        row.appendChild(el("span", "cmd-label", it.label));
        if (it.sub) row.appendChild(el("span", "cmd-sub", it.sub));
        row.addEventListener("click", () => { closePalette(); it.run(); });
        row.addEventListener("mousemove", () => { if (state.sel !== i) { state.sel = i; renderList(); } });
        list.appendChild(row);
      });
      if (!state.items.length) list.appendChild(el("div", "cmd-empty muted", "no matches"));
    };
    const refresh = () => { state.items = paletteRows(input.value); state.sel = 0; renderList(); };
    /* S-14d: with the 12-row cap lifted the list scrolls — keep the keyboard
       selection visible after ↑/↓ (mouse hover does not force a scroll). */
    const keepSelInView = () => { const s = list.querySelector(".cmd-row.sel"); if (s && s.scrollIntoView) s.scrollIntoView({ block: "nearest" }); };
    const closePalette = () => {
      try { wrap.remove(); } catch (e) {}
      document.removeEventListener("keydown", onKey, true);
      PALETTE = null;
    };
    const onKey = (ev) => {
      if (ev.key === "Escape") { ev.preventDefault(); closePalette(); }
      else if (ev.key === "ArrowDown") { ev.preventDefault(); state.sel = Math.min(state.items.length - 1, state.sel + 1); renderList(); keepSelInView(); }
      else if (ev.key === "ArrowUp") { ev.preventDefault(); state.sel = Math.max(0, state.sel - 1); renderList(); keepSelInView(); }
      else if (ev.key === "Enter") { ev.preventDefault(); const it = state.items[state.sel]; if (it) { closePalette(); it.run(); } }
    };
    input.addEventListener("input", refresh);
    document.addEventListener("keydown", onKey, true);
    wrap.addEventListener("click", (ev) => { if (ev.target === wrap) closePalette(); });
    PALETTE = state;
    refresh();
    input.focus();
  }

  // Kept as a no-op for older app.js builds that still call this hook. Navigation
  // now lives in the SatMaps masthead.
  function mountMenu() { return false; }

  window.SATMAPS_EXPLORE = { SCREENS, ORDER, go, goToday, mountMenu, currentScreen };
  mountHeader();
  // The HTML artifact inlines today.js after this module. Let it finish its
  // manifest render, then paint the default card canvas into the new hero shell.
  // DATA and render() are inlined after this module. A zero-delay call often
  // runs before they exist and leaves the hero as a caption only. Retry until
  // the card plane has painted, then stop.
  let cardPaintTries = 0;
  const paintCards = () => {
    cardPaintTries += 1;
    if (currentScreen() !== "today") return;
    try {
      if (typeof STATE !== "undefined") STATE.view = "cards";
      if (typeof render === "function") render();
    } catch (e) { console.error("SatMaps cards hero failed to render", e); }
    const n = document.querySelectorAll("#cards-map-slot .card").length;
    if (n < 1 && cardPaintTries < 40) setTimeout(paintCards, 250);
  };
  setTimeout(paintCards, 0);
})();
