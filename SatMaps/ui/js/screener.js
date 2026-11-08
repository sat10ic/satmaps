/* S-38: versioned preset shell + result mechanics surface.
   The preset stays unavailable until an ADMITTED result payload exists: either passed as
   opts.result (own property; null forces the disabled state) or embedded by the builder
   as <script id="screener-quant-result" type="application/json"> (staging artifact) or
   window.SATMAPS_SCREENER_RESULT. The payload carries versioned provenance (version /
   source / universe / timeframe / required fields / data-through), an honest freshness
   class (unverified until an in-session observation) and ONE result population that
   feeds the compact cards, the sortable table and the detail panel. Detail shows the
   ACTUAL dated candles and separates rule match, shape description and tested
   performance (tested performance is NOT EVALUATED). A row opens the existing stock
   detail; only explicit Watch selection touches the existing shortlist (shared identity
   contract window.SATMAPS_WATCH -> STATE.watchlist -> localStorage); no second store. */
"use strict";
(function () {
  const PRESETS = Object.freeze([Object.freeze({
    id: "quant-chartink-v1",
    version: "1.0",
    name: "Quant",
    source: "https://chartink.com/screener/quant",
    sourceChecked: "2026-10-02",
    universe: "Futures (source label; membership not admitted)",
    timeframe: "15-minute candles",
    fields: Object.freeze(["O1", "H1", "L1", "C1", "C2"]),
    dataThrough: null,
    status: "unavailable",
    reason: "Intraday candle data needed. No dated futures universe or complete 15-minute candle source is admitted.",
  })]);

  const selected = { presetId: PRESETS[0].id }; // preset round-trip: selection survives re-mount

  const REASON_TEXT = {
    no_candles_for_session: "No 15-minute candles were returned for this symbol in this session.",
    provider_error: "The provider returned an error for this symbol in this session.",
    insufficient_candles: "Fewer than two candles of the session are available.",
    incomplete_candle: "A needed candle had not closed by the data-through time.",
    session_mismatch: "The returned candles belong to a different session.",
    zero_denominator: "The signed denominator (close − open) is zero, so the rule is undefined for this row.",
    missing_field: "A required field (O1/H1/L1/C1/C2) is missing for this row.",
  };
  const reasonText = (r) => REASON_TEXT[r] || (r ? String(r).replace(/_/g, " ") : "not evaluated");

  function make(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = String(text);
    return node;
  }

  function watchApi() {
    const W = window.SATMAPS_WATCH;
    if (W && typeof W.has === "function" && typeof W.add === "function" && typeof W.remove === "function") {
      return W;
    }
    return null; // absent sandbox: buttons render disabled, never a fake store
  }

  function openResult(symbol) {
    try { if (typeof window.openDrawer === "function") window.openDrawer(symbol); } catch (_) { /* no drawer here */ }
  }

  /* The existing stock detail and shortlist are keyed by EQUITY symbols; a futures row
     hands off through its underlying (labeled in the UI), falling back to the row symbol
     when no underlying is present (fixtures). */
  function handoffSymbol(row) {
    return String((row && (row.underlying || row.symbol)) || "");
  }
  function openRowDetail(row) {
    const target = handoffSymbol(row);
    if (target) openResult(target);
  }

  function payloadFor(opts) {
    if (opts && Object.prototype.hasOwnProperty.call(opts, "result")) return opts.result;
    try {
      const node = document.getElementById("screener-quant-result");
      if (node && node.textContent) return JSON.parse(node.textContent);
    } catch (_) { /* malformed embedded payload -> honest disabled state */ }
    return window.SATMAPS_SCREENER_RESULT || null;
  }

  const fmt = (v) => (v === null || v === undefined ? "—" : String(v));
  const hm = (iso) => (typeof iso === "string" && iso.length >= 16 ? iso.slice(11, 16) : "?");
  const hhmm = (epoch) => { // IST arithmetic; no Date (keeps stub sandboxes working)
    const s = ((Number(epoch) + 19800) % 86400 + 86400) % 86400;
    return String(Math.floor(s / 3600)).padStart(2, "0") + ":" + String(Math.floor((s % 3600) / 60)).padStart(2, "0");
  };

  /* ---- detail panel: ACTUAL dated candles; rule match vs shape vs tested performance ---- */

  function renderDetail(detail, result, row, repaint) {
    const preset = result.preset || {};
    const session = String(result.session || row.session || "unknown");
    detail.replaceChildren();
    detail.hidden = false;

    const head = make("div", "sc-detail-head");
    head.appendChild(make("h4", "sc-detail-sym", String(row.symbol)));
    head.appendChild(make("span", "sc-detail-state st-" + String(row.outcome || "unavailable"),
      "Rule state: " + fmt(row.state)));
    head.appendChild(make("p", "sc-detail-meta",
      "Underlying " + fmt(row.underlying) + " · expiry " + fmt(row.expiry) + " · session " + session +
      " · source " + (preset.source || "") + " v" + (preset.version || "")));
    detail.appendChild(head);

    // Actual dated candles used by the rule (day-ordinal first two bars).
    const candles = make("section", "sc-detail-block");
    candles.appendChild(make("h5", null, "Actual dated candles — session " + session));
    if (row.bar1) {
      const t = make("table", "sc-detail-table");
      const hr = make("tr");
      ["Bar (IST)", "O", "H", "L", "C", "V"].forEach((h) => hr.appendChild(make("th", null, h)));
      t.appendChild(hr);
      [row.bar1, row.bar2].forEach((b) => {
        if (!b) return;
        const tr = make("tr");
        tr.appendChild(make("td", "sc-detail-time", (b.bounds ? hm(b.bounds[0]) + "–" + hm(b.bounds[1]) : "?")));
        tr.appendChild(make("td", "sc-num", fmt(b.open)));
        tr.appendChild(make("td", "sc-num", fmt(b.high)));
        tr.appendChild(make("td", "sc-num", fmt(b.low)));
        tr.appendChild(make("td", "sc-num", fmt(b.close)));
        tr.appendChild(make("td", "sc-num", fmt(b.volume)));
        t.appendChild(tr);
      });
      candles.appendChild(t);
      candles.appendChild(make("p", "sc-detail-note",
        "Bars are start-timestamped on the provider's 09:15 IST grid; =1/=2 are the first and second candles of the day."));
    } else {
      candles.appendChild(make("p", "sc-detail-note", "No candles available for this symbol — " + reasonText(row.reason)));
    }
    if (Array.isArray(row.candles) && row.candles.length) {
      const all = make("details", "sc-detail-all");
      all.appendChild(make("summary", null, "All session candles (" + row.candles.length + " bars)"));
      const t = make("table", "sc-detail-table");
      const hr = make("tr");
      ["Time (IST)", "O", "H", "L", "C", "V"].forEach((h) => hr.appendChild(make("th", null, h)));
      t.appendChild(hr);
      row.candles.forEach((c) => {
        const tr = make("tr");
        tr.appendChild(make("td", "sc-detail-time", hhmm(c[0])));
        for (let i = 1; i <= 5; i++) tr.appendChild(make("td", "sc-num", fmt(c[i])));
        t.appendChild(tr);
      });
      all.appendChild(t);
      candles.appendChild(all);
    }
    detail.appendChild(candles);

    // Rule match — leg-by-leg from the exact source tree.
    const rule = make("section", "sc-detail-block");
    rule.appendChild(make("h5", null, "Rule match"));
    rule.appendChild(make("p", "sc-detail-verdict", "Overall: " + fmt(row.state) +
      (row.outcome === "unavailable" || row.outcome === "error" ? " — " + reasonText(row.reason) : "")));
    if (row.legs) {
      const ul = make("ul", "sc-detail-legs");
      const li = (txt) => ul.appendChild(make("li", null, txt));
      li("1. " + row.legs.leg1.expr + " → " + fmt(row.legs.leg1.lhs) + " ≤ " + fmt(row.legs.leg1.rhs) +
        " → " + row.legs.leg1.result);
      li("2. " + row.legs.leg2.expr + " → (" + fmt(row.legs.leg2.numerator) + ") ÷ (" +
        fmt(row.legs.leg2.denominator) + ") = " + fmt(row.legs.leg2.ratio) + " → " + row.legs.leg2.result);
      li("3. " + row.legs.leg3.expr + " → C2 > H1: " + row.legs.leg3.above.result +
        "; C2 < L1: " + row.legs.leg3.below.result + " → " + row.legs.leg3.result);
      rule.appendChild(ul);
    }
    detail.appendChild(rule);

    // Shape description — a plain description, never a score.
    const shape = make("section", "sc-detail-block");
    shape.appendChild(make("h5", null, "Shape description (plain description, not a score)"));
    shape.appendChild(make("p", "sc-detail-shape", row.shape || ("No shape — " + reasonText(row.reason))));
    detail.appendChild(shape);

    // Tested performance — deliberately NOT evaluated.
    const perf = make("section", "sc-detail-block sc-detail-perf");
    perf.appendChild(make("h5", null, "Tested performance"));
    perf.appendChild(make("p", null,
      "NOT EVALUATED — no return, win rate, ranking or edge is measured or claimed for this rule. " +
      "A rule match is not a trade instruction."));
    detail.appendChild(perf);

    const actions = make("div", "sc-detail-actions");
    const open = make("button", "sc-detail-open",
      row.underlying ? "Open stock detail — underlying " + String(row.underlying) : "Open stock detail");
    open.setAttribute("type", "button");
    open.setAttribute("data-symbol", String(row.symbol));
    open.setAttribute("data-handoff", handoffSymbol(row));
    open.addEventListener("click", () => openRowDetail(row));
    actions.appendChild(open);
    const W = watchApi();
    const wsym = handoffSymbol(row);
    const btn = make("button", "sc-watch", W && W.has(wsym) ? "Watching ✓" : "Watch");
    btn.setAttribute("type", "button");
    btn.setAttribute("data-symbol", String(row.symbol));
    btn.setAttribute("data-watch-symbol", wsym);
    if (W) {
      btn.setAttribute("data-source", String(preset.id || ""));
      btn.setAttribute("data-session", session);
      btn.setAttribute("title", "Add " + (row.underlying ? "underlying " + wsym : wsym) +
        " to the same shortlist as every other screen — " + String(preset.name || "preset") + " · session " + session);
      btn.addEventListener("click", () => {
        if (W.has(wsym)) W.remove(wsym);
        else W.add(wsym);
        renderDetail(detail, result, row, repaint);
        if (typeof repaint === "function") repaint();
      });
    } else {
      btn.disabled = true;
      btn.setAttribute("title", "Watchlist unavailable in this build");
    }
    actions.appendChild(btn);
    const close = make("button", "sc-detail-close", "Close");
    close.setAttribute("type", "button");
    close.addEventListener("click", () => { detail.hidden = true; detail.replaceChildren(); });
    actions.appendChild(close);
    detail.appendChild(actions);
  }

  /* ---- results: ONE population -> compact cards + sortable table + detail ---- */

  function renderResults(section, result, view) {
    const E = window.SATMAPS_SCREENER_EVAL;
    const columns = Array.isArray(result.columns) && result.columns.length
      ? result.columns.slice()
      : [{ key: "symbol", label: "Symbol" }, { key: "series", label: "Series" }];
    let sort = { key: columns[0].key, dir: "asc" };

    const block = make("section", "sc-results");
    block.setAttribute("aria-label", "Screener results");
    const head = make("div", "sc-results-head");
    head.appendChild(make("h3", null, "Results — session " + String(result.session || "unknown")));
    const c = result.counts || {};
    head.appendChild(make("p", "sc-results-counts",
      "matched " + (c.matched | 0) + " · not matched " + (c.notMatched | 0) +
      " · unavailable " + (c.unavailable | 0) + " · error " + (c.error | 0) +
      " · evaluated " + (c.evaluated | 0) + " of " + (c.total | 0)));
    const fresh = make("p", "sc-freshness", "Freshness: " + String((result.freshness && result.freshness.class) || "unverified"));
    if (result.freshness && result.freshness.note) fresh.setAttribute("title", String(result.freshness.note));
    head.appendChild(fresh);
    head.appendChild(make("p", "sc-legend",
      "Legend — unavailable (unknown): missing or incomplete data, no verdict. " +
      "error (failed): the rule could not be computed (e.g. a zero denominator). " +
      "Counts cover this scan's universe only; a match is not tested performance."));
    block.appendChild(head);

    const cards = make("div", "sc-cards");
    block.appendChild(cards);
    const table = make("table", "sc-table");
    const thead = make("thead"), hrow = make("tr");
    const sortBtns = [];
    columns.forEach((col) => {
      const th = make("th");
      const btn = make("button", "sc-sort", col.label);
      btn.setAttribute("type", "button");
      btn.setAttribute("data-key", col.key);
      btn.addEventListener("click", () => {
        sort = { key: col.key, dir: sort.key === col.key && sort.dir === "asc" ? "desc" : "asc" };
        paint();
      });
      sortBtns.push(btn);
      th.appendChild(btn);
      hrow.appendChild(th);
    });
    hrow.appendChild(make("th", null, "Shortlist"));
    thead.appendChild(hrow);
    table.appendChild(thead);
    const tbody = make("tbody");
    table.appendChild(tbody);
    block.appendChild(table);
    const detail = make("section", "sc-detail");
    detail.setAttribute("aria-label", "Result detail");
    detail.hidden = true;
    block.appendChild(detail);
    block.appendChild(make("p", "sc-results-note",
      "A match is not a trade instruction or tested performance. Open a name to review its detail; " +
      "adding it uses the same shortlist as every other screen (selections carry this source and session identity)."));
    section.appendChild(block);

    const session = String(result.session || "unknown");
    const findRow = (symbol) => (result.rows || []).filter((r) => String(r.symbol) === String(symbol))[0];

    function paint() {
      const sorted = E && typeof E.sortRows === "function"
        ? E.sortRows(result.rows, sort.key, sort.dir)
        : result.rows.slice(); // fallback: declare order, never invent
      cards.replaceChildren.apply(cards, sorted.map((r) => {
        const card = make("button", "sc-card", String(r[columns[0].key]));
        card.setAttribute("type", "button");
        card.setAttribute("data-symbol", String(r.symbol));
        card.setAttribute("title", "Open detail — " + fmt(r.state));
        card.addEventListener("click", () => {
          const row = findRow(r.symbol);
          if (row) renderDetail(detail, result, row, paint);
        });
        return card;
      }));
      const W = watchApi();
      const rows = sorted.map((r) => {
        const tr = make("tr");
        tr.setAttribute("data-symbol", String(r.symbol));
        if (r.outcome) tr.setAttribute("data-outcome", String(r.outcome));
        columns.forEach((col) => {
          const val = r[col.key];
          const cls = col.key === "symbol" ? "sc-sym" : (typeof val === "number" ? "sc-num" : null);
          if (col.key === "state" && typeof r.state === "string") {
            const td = make("td", "sc-state-cell");
            const sbtn = make("button", "sc-state st-" + String(r.outcome || ""), String(r.state));
            sbtn.setAttribute("type", "button");
            sbtn.setAttribute("data-symbol", String(r.symbol));
            sbtn.addEventListener("click", () => {
              const row = findRow(r.symbol);
              if (row) renderDetail(detail, result, row, paint);
            });
            td.appendChild(sbtn);
            tr.appendChild(td);
            return;
          }
          const td = make("td", cls, val === null || val === undefined ? "—" : String(val));
          if (col.key === "symbol") {
            td.setAttribute("role", "link");
            td.setAttribute("tabindex", "0");
            td.setAttribute("data-handoff", handoffSymbol(r));
            const open = () => openRowDetail(r);
            td.addEventListener("click", open);
            td.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); open(); } });
          }
          tr.appendChild(td);
        });
        const wcell = make("td", "sc-watch-cell");
        const wsym = handoffSymbol(r);
        const btn = make("button", "sc-watch", W && W.has(wsym) ? "Watching ✓" : "Watch");
        btn.setAttribute("type", "button");
        btn.setAttribute("data-symbol", String(r.symbol));
        btn.setAttribute("data-watch-symbol", wsym);
        if (!W) {
          btn.disabled = true;
          btn.setAttribute("title", "Watchlist unavailable in this build");
        } else {
          btn.setAttribute("data-source", String((result.preset && result.preset.id) || ""));
          btn.setAttribute("data-session", session);
          btn.setAttribute("title", "Add " + (r.underlying ? "underlying " + wsym : wsym) +
            " to the same shortlist as every other screen — " +
            String((result.preset && result.preset.name) || "preset") + " · session " + session);
          btn.addEventListener("click", () => {
            if (W.has(wsym)) W.remove(wsym);
            else W.add(wsym); // contract: duplicate identity -> no second entry
            paint();
          });
        }
        wcell.appendChild(btn);
        tr.appendChild(wcell);
        return tr;
      });
      tbody.replaceChildren.apply(tbody, rows);
      sortBtns.forEach((b) => {
        if (b.getAttribute("data-key") === sort.key) b.setAttribute("aria-sort", sort.dir === "asc" ? "ascending" : "descending");
        else b.removeAttribute("aria-sort");
      });
    }
    paint();
  }

  function admittedView(preset, result) {
    const u = result.universe || {};
    const expiries = u.expiries && typeof u.expiries === "object" ? Object.keys(u.expiries) : [];
    const scan = result.scan || {};
    return {
      status: "admitted",
      dataThrough: result.session || result.dataThrough || null,
      universe: (u.kind || "Futures") +
        (u.memberCount ? " · " + u.memberCount + " members" : "") +
        (expiries.length ? " · expiry " + expiries.join(", ") : "") +
        (u.asOf ? " (as of " + u.asOf + ")" : ""),
      freshness: String((result.freshness && result.freshness.class) || "unverified"),
      freshnessNote: String((result.freshness && result.freshness.note) || "Freshness class not established; no SLA is implied."),
      admission: String(scan.gate || "admitted source"),
      scanLine: (scan.requested || 0) + " universe members · " + (scan.withCandles || 0) +
        " with candles · " + (scan.candlesFetched || 0) + " candles fetched",
    };
  }

  function mount(host, opts) {
    if (!host) return;
    host.replaceChildren();
    const page = make("section", "sc-page");
    page.setAttribute("aria-label", "Screener presets");
    const head = make("div", "sc-head");
    head.appendChild(make("h2", "sc-title", "Screener"));
    head.appendChild(make("p", "sc-intro", "Choose a saved rule set to review matching names. A match is not a trade instruction or tested performance."));
    page.appendChild(head);

    const preset = PRESETS.filter((p) => p.id === selected.presetId)[0] || PRESETS[0];
    const result = payloadFor(opts);
    const hasResults = !!(result && result.status === "admitted" && Array.isArray(result.rows) && result.rows.length);
    const view = hasResults ? admittedView(preset, result) : null;

    const card = make("article", "sc-preset");
    card.dataset.presetId = preset.id;
    const title = make("div", "sc-preset-heading");
    title.appendChild(make("h3", null, preset.name));
    title.appendChild(make("span", "sc-version", "Version " + preset.version));
    if (view) {
      const admitted = make("span", "sc-version sc-admitted", "Admitted");
      admitted.title = "Rule set admitted under the recorded admission decision (DEC-085). A match is not a trade instruction or tested result.";
      title.appendChild(admitted);
    }
    card.appendChild(title);
    card.appendChild(make("p", "sc-summary", "First candle range check, signed low-to-close check, then either second-candle breakout direction."));

    const status = make("div", "sc-status", view
      ? "Scan complete — session " + view.dataThrough + ". Results below are rule matches from the dated universe; a match is not a trade instruction or tested performance."
      : preset.reason);
    status.setAttribute("role", "status");
    card.appendChild(status);
    const facts = make("dl", "sc-facts");
    const rows = view
      ? [
          ["Source", preset.source + " · checked " + preset.sourceChecked],
          ["Universe", view.universe],
          ["Timeframe", preset.timeframe],
          ["Required fields", preset.fields.join(", ")],
          ["Data through", view.dataThrough],
          ["Freshness", view.freshness + " — " + view.freshnessNote],
          ["Scan", view.scanLine],
          ["Admission", view.admission],
        ]
      : [
          ["Source", preset.source + " · checked " + preset.sourceChecked],
          ["Universe", preset.universe],
          ["Timeframe", preset.timeframe],
          ["Required fields", preset.fields.join(", ")],
          ["Data through", "Unavailable"],
          ["Scan counts", "Not run — eligible, evaluated, matched and insufficient counts are unavailable."],
        ];
    rows.forEach(([label, value]) => {
      facts.appendChild(make("dt", null, label));
      facts.appendChild(make("dd", null, value));
    });
    card.appendChild(facts);

    // S-60 (design/DATA_NEEDED_GRAPHIC_2026-10-04.md §1): the unavailable preset renders
    // the shared Data needed graphic from the preset's OWN flags — requirement bar, the
    // named missing inputs with why/unlock, the ghost table and the 'Scan not run' stamp.
    // Additive to the honest prose above (the pinned S-38/S-39 sentences stay); absent
    // module => unchanged card, never a broken page.
    const NEEDED = window.SATMapsNeeded;
    if (!hasResults && NEEDED && typeof NEEDED.dataNeeded === "function") {
      const neededSpec = (typeof NEEDED.screenerSpec === "function") ? NEEDED.screenerSpec(preset) : null;
      const neededNode = neededSpec ? NEEDED.dataNeeded(neededSpec) : null;
      if (neededNode) card.appendChild(neededNode);
    }

    const rules = make("details", "sc-rule-details");
    rules.appendChild(make("summary", null, "View the source rule"));
    rules.appendChild(make("p", null, "All of these checks must pass: first 15-minute close ≤ open × 1.5; (open − low) ÷ (close − open) ≥ 2 using the signed denominator."));
    rules.appendChild(make("p", null, "Then either check may pass: second 15-minute close > first candle high, or second close < first candle low."));
    rules.appendChild(make("p", "sc-source-note", "The source labels =1 and =2 as the first and second candles of the day. Zero-denominator, session alignment, rounding and futures membership still need source verification."));
    card.appendChild(rules);

    if (!hasResults) {
      const empty = make("p", "sc-no-results", "No results are shown because this scan was not run. This is not a zero-match result.");
      card.appendChild(empty);
      const shortlist = make("p", "sc-shortlist-note", "Nothing can be added from this unavailable scan. For an admitted result, open its stock detail and use the existing Watch control to add or remove it from your shortlist.");
      card.appendChild(shortlist);
    }
    page.appendChild(card);
    if (hasResults) {
      renderResults(page, result, view);
    }
    host.appendChild(page);
  }

  window.SATMAPS_SCREENER = Object.freeze({ PRESETS, mount, _selected: selected });
})();
