/* Offline Lab renderer. All displayed study values come from DATA.lab / DATA.rows.
   Conforms to newsprint_lab.html artboards (§6.4) and DEC-044/DEC-061. */
(function () {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";

  /* S-16 (2026-10-05): one plural helper for every counted noun in the Lab. The
     product text read found "Below daily band · 1 stocks" on the surface — a
     count of one printing the plural. */
  function nStocks(n) {
    return n === 1 ? "1 stock" : String(n) + " stocks";
  }
  const make = (tag, cls, ...content) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    content.forEach((part) => {
      if (part === undefined || part === null) return;
      if (part && typeof part === "object" && part.nodeType) node.appendChild(part);
      else node.appendChild(document.createTextNode(String(part)));
    });
    return node;
  };
  const ipoHeading = (title, subtitle) => {
    const heading = make("div", "lab-h", title);
    if (subtitle) heading.appendChild(make("small", "", subtitle));
    return heading;
  };
  function ipoSourceReason(reason) {
    const text = String(reason || "");
    const stale = text.match(/source is stale \(fileAgeDays (\d+), dateAgeDays (\d+)\)/i);
    return stale
      ? `The identity file is ${stale[1]} days old; its latest data is ${stale[2]} days old. Source status: stale.`
      : text;
  }
  const finite = (value) => value !== null && value !== undefined && value !== "" &&
    typeof value !== "boolean" && Number.isFinite(Number(value));
  const fmt = (value, digits) => finite(value) ? Number(value).toFixed(digits == null ? 2 : digits) : "—";
  const cell = (row, key) => row && row[key] !== undefined ? row[key] : null;
  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }
  function addKv(parent, term, defText) {
    const dt = document.createElement("dt");
    dt.textContent = term;
    const dd = document.createElement("dd");
    dd.textContent = defText;
    parent.appendChild(dt);
    parent.appendChild(dd);
  }

  /* ── S-68 · inline Explain disclosure slots (the SAME assistant service) ─────
     One entry button + one panel host, wired to window.SATMapsAssistant — the
     single module every disclosure surface uses (stock / theme / IPO / EP /
     Record / Lab). The panel resets to idle for the context; it never auto-opens.
     Optional by construction: a missing module leaves the section as it was. */
  function labExplainSlot(surface, label, ctx) {
    const slot = make("div", "lab-explain-slot");
    const btn = make("button", "sm-btn sm-btn--secondary lab-explain-open", label);
    btn.type = "button";
    btn.id = surface + "-explain-open";
    btn.setAttribute("aria-expanded", "false");
    btn.setAttribute("aria-controls", surface + "-explain-panel");
    btn.title = "Optional assistant. Nothing is sent until you press the button.";
    const panel = make("div", "exp-panel lab-explain-panel");
    panel.id = surface + "-explain-panel";
    panel.hidden = true;
    panel.setAttribute("aria-live", "polite");
    slot.appendChild(btn);
    slot.appendChild(panel);
    try {
      if (window.SATMapsAssistant && typeof window.SATMapsAssistant.mount === "function") {
        window.SATMapsAssistant.mount(surface, btn, panel);
        window.SATMapsAssistant.renderFor(surface, ctx || {});
      }
    } catch (_) { /* the explain disclosure is never fatal */ }
    return slot;
  }

  /* The recorded annotation review for an event (session-only; "unreviewed" until
     the user presses Accept / Reject / Unknown in the annotation block). The cause
     checklist reads this — NOT the suggestion — so nothing changes before review. */
  function epReviewState(row) {
    try {
      if (window.SATMapsAssistant && typeof window.SATMapsAssistant.annotationState === "function") {
        return window.SATMapsAssistant.annotationState(row && row.eventId);
      }
    } catch (_) { /* no module */ }
    return null;
  }

  function packedRows(partition) {
    if (!partition) return [];
    if (Array.isArray(partition)) return partition.filter((r) => r && typeof r === "object");
    const cols = partition.cols, data = partition.data;
    if (!Array.isArray(cols) || !Array.isArray(data)) return [];
    return data.map((values) => {
      const row = {};
      cols.forEach((key, index) => { row[key] = values[index]; });
      return row;
    });
  }

  function sourceFieldCoverage(rows, field) {
    const values = rows.map((row) => ({ row, value: cell(row, field) }))
      .filter((entry) => finite(entry.value));
    const nums = values.map((entry) => Number(entry.value)).sort((a, b) => a - b);
    if (!nums.length) return { n: 0, total: rows.length, min: null, max: null, p02: null, p98: null, lowOutliers: 0, highOutliers: 0, binMode: "empty", bins: [], top: [] };
    const min = nums[0], max = nums[nums.length - 1];
    const quantile = (p) => {
      const index = (nums.length - 1) * p, lower = Math.floor(index), upper = Math.ceil(index);
      return nums[lower] + (nums[upper] - nums[lower]) * (index - lower);
    };
    let p02 = quantile(0.02), p98 = quantile(0.98);
    let binMode = "p2-p98-linear", bins;
    if (min === max) {
      p02 = min; p98 = max; binMode = "constant";
      bins = [{ from: min, to: max, n: nums.length }];
    } else {
      if (p02 === p98) {
        p02 = min; p98 = max; binMode = "full-range-fallback";
      }
      const width = (p98 - p02) / 5;
      bins = Array.from({ length: 5 }, (_, i) => ({
        from: p02 + width * i, to: i === 4 ? p98 : p02 + width * (i + 1), n: 0,
      }));
      values.forEach(({ value }) => {
        const index = Number(value) <= p02 ? 0 : Number(value) >= p98 ? 4 : Math.min(4, Math.floor((Number(value) - p02) / width));
        bins[index].n += 1;
      });
    }
    const top = values.slice().sort((a, b) => Number(b.value) - Number(a.value) ||
      String(a.row.s || "").localeCompare(String(b.row.s || ""))).slice(0, 5)
      .map(({ row, value }) => ({ symbol: String(row.s || "—"), value: Number(value) }));
    return { n: nums.length, total: rows.length, min, max, p02, p98,
      lowOutliers: nums.filter(value => value < p02).length,
      highOutliers: nums.filter(value => value > p98).length, binMode, bins, top };
  }

  function buildIpoLabModel(radar, identity) {
    const sourceRows = radar && Array.isArray(radar.cohort) ? radar.cohort : radar && Array.isArray(radar.fresh) ? radar.fresh : [];
    const rows = sourceRows.filter((row) => row && typeof row === "object").slice();
    const mapAvailable = (row, period) => {
      const value = row && row.positionMap && row.positionMap[period] && row.positionMap[period].distanceAtr;
      return finite(value);
    };
    rows.sort((a, b) => {
      const mapDelta = Number(mapAvailable(b, "daily")) + Number(mapAvailable(b, "weekly")) -
        Number(mapAvailable(a, "daily")) - Number(mapAvailable(a, "weekly"));
      if (mapDelta) return mapDelta;
      const historyA = a.positionMap && Array.isArray(a.positionMap.history) ? a.positionMap.history.length : 0;
      const historyB = b.positionMap && Array.isArray(b.positionMap.history) ? b.positionMap.history.length : 0;
      if (historyA !== historyB) return historyB - historyA;
      const identityA = a.identityState === "verified" ? 1 : 0;
      const identityB = b.identityState === "verified" ? 1 : 0;
      if (identityA !== identityB) return identityB - identityA;
      return String(a.symbol || "").localeCompare(String(b.symbol || ""));
    });
    const counts = {
      total: rows.length,
      byOrigin: {
        mainboard: rows.filter((row) => row.origin === "mainboard").length,
        sme: rows.filter((row) => row.origin === "sme").length,
        unknown: rows.filter((row) => row.origin !== "mainboard" && row.origin !== "sme").length,
      },
      identityUnknown: rows.filter((row) => row.identityState !== "verified").length,
      dailyPositionAvailable: rows.filter((row) => mapAvailable(row, "daily")).length,
      weeklyPositionAvailable: rows.filter((row) => mapAvailable(row, "weekly")).length,
      lifecycleEpisodeEvaluated: rows.filter((row) => row.lifecycleDisposition === "episode_evaluated").length,
      lifecycleNoBaseObserved: rows.filter((row) => row.lifecycleDisposition === "no_base_observed").length,
      lifecycleUnavailable: rows.filter((row) => row.lifecycleDisposition !== "episode_evaluated" && row.lifecycleDisposition !== "no_base_observed").length,
      lifecycleAgeUnknown: rows.filter((row) => row.latestEpisode && row.latestEpisode.ageBucket === "unavailable").length,
      positionStateCounts: rows.reduce((out, row) => {
        const state = row.positionMap && row.positionMap.state || "unavailable";
        out[state] = (out[state] || 0) + 1;
        return out;
      }, {}),
    };
    const stageCounts = {};
    rows.forEach((row) => {
      const stage = String(row.stage || "Unavailable");
      stageCounts[stage] = (stageCounts[stage] || 0) + 1;
    });
    return {
      rows, counts, stageCounts,
      session: radar && radar.session || null,
      windowSessions: radar && finite(radar.windowSessions) ? Number(radar.windowSessions) : null,
      benchmark: radar && radar.benchmark || null,
      source: {
        sourceFile: identity && identity.sourceFile || null,
        sourceAsOf: identity && identity.sourceAsOf || null,
        ingestedAt: identity && identity.ingestedAt || null,
        stale: identity && identity.stale === true,
      },
      lifecycleDefinitions: radar && radar.lifecycleDefinition || { id: "ipo-descriptive-v1.0", status: "frozen research definition; row data may remain unavailable" },
      inspectionOrder: "Available position measures first, then more dated candles, then verified identity, then symbol. This is an inspection order, not a performance rank.",
    };
  }

  // S-49: the manual's DATA_SUFFICIENCY + CONTEXT questions as checklist rows.
  // Every item states value, source, as-of date and status; missing facts stay
  // unknown — no favorable default, no recommendation score. Status words are the
  // manual's own; EXCEPTION_APPLIES / ADVANCED_DISCRETION_REQUIRED stay in the
  // cohort legend and are never auto-applied to a name (the register marks the
  // advanced value as definition-needed).
  function ipoContextItems(model, row) {
    const ctx = (row && row.context) || {};
    const src = model.source || {};
    const srcNote = src.sourceFile
      ? `source: ${src.sourceFile} · as-of ${src.sourceAsOf || "unknown"} · snapshot added ${src.ingestedAt || "unknown"}${src.stale ? " · source status: stale" : ""}`
      : "source: the identity snapshot is not available in this build";
    const verifyNote = row && row.identityState === "verified"
      ? "identity verified"
      : `identity ${(row && row.identityState) || "unknown"}`;
    const priceOk = finite(ctx.issuePrice) && Number(ctx.issuePrice) > 0;
    const responseOk = finite(ctx.listingResponsePct);
    const responseText = responseOk
      ? `${Number(ctx.listingResponsePct) > 0 ? "+" : ""}${Number(ctx.listingResponsePct).toFixed(2)}% (listing-day close ₹${fmt(ctx.listingDayClose)})`
      : null;
    const bars = finite(ctx.priceHistoryBars) ? Number(ctx.priceHistoryBars) : 0;
    const items = [];
    items.push({
      id: "listing-date", label: "Listing date",
      status: row && row.listed ? (row.identityState === "verified" ? "SATISFIED" : "PARTIAL") : "UNKNOWN",
      evidence: row && row.listed
        ? `${row.listed} · ${verifyNote} · ${srcNote}`
        : "No listing date is in the admitted snapshot for this name.",
    });
    items.push({
      id: "price-history", label: "Price history from listing",
      status: !(row && row.listed) ? "UNKNOWN" : bars > 0 ? "SATISFIED" : "NOT_SATISFIED",
      evidence: !(row && row.listed)
        ? "No admitted listing date; dated history cannot start from listing."
        : bars > 0
          ? `${bars} dated session(s) observed, ${ctx.priceHistoryFirst} → ${ctx.priceHistoryLast} · source: dated bhavcopy sessions through ${model.session || "the saved session"}`
          : "No dated price rows for this name in this build's loaded universe.",
    });
    items.push({
      id: "issue-price", label: "Issue price",
      status: priceOk ? "SATISFIED" : "UNKNOWN",
      evidence: priceOk
        ? `₹${fmt(ctx.issuePrice)} · ${srcNote}`
        : `Issue price is missing for this name in the admitted snapshot (${verifyNote}).`,
    });
    items.push({
      id: "listing-response", label: "Listing response vs issue price",
      status: responseOk ? "SATISFIED" : "UNKNOWN",
      evidence: responseOk
        ? `${responseText} · ${srcNote}`
        : `Cannot be computed: ${priceOk ? "the listing-day close is missing" : "the issue price is missing"}.`,
    });
    items.push({
      id: "subscription", label: "Subscription data",
      status: "UNKNOWN",
      evidence: "Not admitted: the snapshot carries issue price, listing-day close and last price only; it has no subscription column.",
    });
    items.push({
      id: "result-dates", label: "Scheduled result dates",
      status: "UNKNOWN",
      evidence: "Not admitted: no results calendar is part of this build. Before a new trade or add, this date must come from another named source.",
    });
    const demandParts = [
      "Before listing: subscription data — not admitted",
      responseOk ? `At listing: ${responseText}` : "At listing: the response cannot be computed",
      bars > 0
        ? `After listing: ${bars} session(s), first close ₹${fmt(ctx.priceHistoryFirstClose)} → latest close ₹${fmt(ctx.priceHistoryLastClose)}`
        : "After listing: no dated price rows",
    ];
    items.push({
      id: "demand", label: "Demand evidence before, at, and after listing",
      status: bars > 0 ? "PARTIAL" : "UNKNOWN",
      evidence: `${demandParts.join(" · ")}. The manual asks whether the listing response and later behavior agree; this checklist shows the two observations and does not judge them.`,
    });
    const bench = model.benchmark || {};
    items.push({
      id: "market", label: "Broad market condition",
      status: "UNKNOWN",
      evidence: `No market read is wired into this checklist.${bench.reason ? ` Payload note: ${bench.reason}` : ""}`,
    });
    items.push({
      id: "theme-catalyst", label: "Theme, mispricing or catalyst",
      status: "UNKNOWN",
      evidence: "Not admitted: no theme, mispricing, demerger or episodic-catalyst classification exists for IPO cohort names in this build.",
    });
    items.push({
      id: "float-ownership", label: "Float and ownership",
      status: "UNKNOWN",
      evidence: "Not admitted: the snapshot has no float, shareholding or ownership column.",
    });
    items.push({
      id: "issue-size-ofs", label: "Issue size and offer for sale (OFS)",
      status: "UNKNOWN",
      evidence: "Not admitted: the snapshot has no issue-size or offer-for-sale column. Source note S1-SEC-19: the manual's stated preference is to avoid very large issues and offer-for-sale-dominated IPOs for IPO-base formations.",
    });
    items.push({
      id: "listing-type", label: "Listing type separation (new issue / demerger / BSE-to-NSE transfer)",
      status: "UNKNOWN",
      evidence: "Not admitted: the snapshot has no issue-type column, so these observation types cannot be separated in this build. The listing segment (mainboard or SME) is not the same as the issue type.",
    });
    return items;
  }

  // S-50: age/type/supply evidence items — observed facts vs source concepts.
  // Observed rows are measured from this name's dated candles with the canonical
  // helpers (same formulas, no new thresholds). Concepts without an admitted
  // classifier stay NOT_EVALUATED — the register explains them, nothing computes
  // them. A measurement the helper cannot make yet is UNAVAILABLE with its reason.
  function ipoAgeSupplyItems(row) {
    const as = (row && row.ageSupply) || {};
    const age = as.age || {};
    const depth = as.depth || {};
    const duration = as.duration || {};
    const supply = as.supply || {};
    const clf = as.classifier || {};
    const settings = clf.settings || {};
    const pattern = (row && row.pattern) || {};
    const no = (reason) => `The canonical helper cannot make this measurement yet: ${reason || "no reason recorded"}.`;
    const observed = [];
    const concepts = [];

    observed.push({
      id: "listing-age", label: "Listing age (sessions tonight)",
      status: finite(age.sessionsTonight) ? "OBSERVED" : "UNAVAILABLE",
      evidence: finite(age.sessionsTonight)
        ? `${Number(age.sessionsTonight)} session(s) from the admitted listing date ${age.listed} to the last priced session ${age.lastSession} · counted on the admitted exchange-session calendar · identity: ${(row && row.identityState) || "unknown"}.`
        : no(age.reason),
    });
    observed.push({
      id: "base-depth", label: "Base depth (canonical formula)",
      status: finite(depth.depthPct) ? "OBSERVED" : "UNAVAILABLE",
      evidence: finite(depth.depthPct)
        ? `${Number(depth.depthPct).toFixed(2)}% = (max high ₹${fmt(depth.high)} on ${depth.highDate} − min low ₹${fmt(depth.low)} on ${depth.lowDate}) / max high over the admitted series · the same formula the canonical base read uses · the source's stated preference (about 20–30% depth, S2-RULE-SETUP-03) is a source statement, not applied here.`
        : no(depth.reason),
    });
    const durParts = [];
    if (finite(duration.contractingRunBars)) durParts.push(`${Number(duration.contractingRunBars)} consecutive shrinking range(s) ending tonight`);
    if (finite(duration.tightRunBars)) durParts.push(`tight run over ${Number(duration.tightRunBars)} bar(s) ${duration.tightRunStart} → ${duration.tightRunEnd}`);
    if (finite(duration.episodeAgeSessions)) durParts.push(`latest frozen base episode formed at age ${Number(duration.episodeAgeSessions)} session(s)`);
    observed.push({
      id: "base-duration", label: "Base duration",
      status: durParts.length ? "OBSERVED" : "UNAVAILABLE",
      evidence: durParts.length
        ? `${durParts.join(" · ")} · contraction read needs ≥ ${settings.contractBars == null ? "—" : settings.contractBars} bar(s), a tight run needs ≥ ${settings.tightRunBars == null ? "—" : settings.tightRunBars} consecutive quiet bar(s), both from the frozen radar settings.`
        : no(duration.reason),
    });
    observed.push({
      id: "pattern-state", label: "Canonical radar pattern (J-Curve / Flag / base)",
      status: pattern.state ? "OBSERVED" : "UNAVAILABLE",
      evidence: pattern.state
        ? `${pattern.state}${pattern.failedClause ? ` — ${pattern.failedClause}` : ""} · classifier ${clf.formation || "ipo_radar_pattern"} · descriptive ${clf.descriptiveDefinition || "ipo-descriptive-v1.0"} / episode ${clf.episodeDefinition || "ipo-base-episode-v1.0"} · this is a descriptive state, not a type certification.`
        : "No canonical pattern read is present in this row.",
    });
    const supplyBits = [];
    if (Array.isArray(supply.recentRanges) && supply.recentRanges.length) {
      supplyBits.push(`last ${supply.recentRanges.length} ranges ${supply.recentRanges.map((item) => `${item.date} ${item.rangePct == null ? "unavailable" : Number(item.rangePct).toFixed(2) + "%"}`).join(" → ")}`);
    }
    if (finite(supply.insideCount)) supplyBits.push(`${Number(supply.insideCount)} inside bar(s)`);
    if (supply.higherLow === true || supply.higherLow === false) supplyBits.push(`higher low ${supply.higherLow ? "yes" : "no"}`);
    if (finite(supply.pullbackPct)) supplyBits.push(`pullback from the high ${Number(supply.pullbackPct).toFixed(2)}%`);
    observed.push({
      id: "supply-absorption", label: "Supply absorption (canonical rung)",
      status: supply.rangeSeq ? "OBSERVED" : "UNAVAILABLE",
      evidence: supply.rangeSeq
        ? `${supply.clause}${supplyBits.length ? " · " + supplyBits.join(" · ") : ""} · rung ${supply.pass ? "passes on its own terms" : "does not pass yet"}; a measured observation, not a recommendation.`
        : no(supply.clause || supply.reason),
    });
    const volBits = [];
    if (supply.rangeSeq) volBits.push(`last-3 ranges ${supply.rangeSeq}`);
    if (finite(supply.turnoverRatio)) volBits.push(`turnover through the pause ${Number(supply.turnoverRatio).toFixed(2)}× the name's own earlier bars (${supply.pauseBars} pause bar(s) vs ${supply.earlierBars} earlier bar(s))`);
    observed.push({
      id: "volume-by-age", label: "Volume by age (own-history comparison)",
      status: volBits.length ? "OBSERVED" : "UNAVAILABLE",
      evidence: volBits.length
        ? `${volBits.join(" · ")} · measured against the name's own earlier bars only, so a young name is never judged on a longer listing's volume base · the source's age weighting (pattern, volume and context matter more with age, NOL-BASEAGE-02) stays an explanation.`
        : no(supply.clause || supply.reason),
    });
    concepts.push({
      id: "type-taxonomy", label: "Five-type name and depth-duration category",
      status: "NOT_EVALUATED",
      evidence: "The manual's five broad types (J-Curve, IPO Flag, shallow base, deep base, bottom carving; S1-SEC-07) and the depth-duration matrix (S1-SEC-10/11) are source taxonomy. Only the canonical J-curve watch / IPO-flag watch / Base watch states above are admitted, with their frozen settings; the shallow / deep / bottom-carving assignment has no admitted classifier — Not evaluated. Measured depth and duration are shown for context and carry no type label.",
    });
    concepts.push({
      id: "advanced-concepts", label: "Advanced candle-reading concepts",
      status: "NOT_EVALUATED",
      evidence: "Right-side completion, time compression, defended lows, overlap, tails and springs, mini coils, crow bar / hook / fast flag and distorted outer bars are source explanations without an admitted detector (register references are in the card above). No threshold or detector is invented for them, and none of them is computed for this name.",
    });
    return { observed, concepts };
  }

  function appendIpoDistancePlot(parent, rows, period, title, referenceName) {
    const values = rows.map((row) => ({
      symbol: String(row.symbol || "Unknown"),
      value: row.positionMap && row.positionMap[period] ? row.positionMap[period].distanceAtr : null,
      reason: row.positionMap && row.positionMap[period] ? row.positionMap[period].reason : "Dated position data is not in this source row.",
    }));
    const available = values.filter((item) => finite(item.value));
    const panel = make("div", "lab-ipo-position-panel");
    panel.appendChild(make("div", "lab-h", title));
    panel.appendChild(make("p", "lab-cap", `Distance from ${referenceName}, measured in ATR units. The line is zero at the average.`));
    if (!available.length) {
      panel.appendChild(make("p", "lab-unk", values.length ? values[0].reason || "Position is unavailable." : "No names match these filters."));
      parent.appendChild(panel);
      return;
    }
    const width = 720, rowHeight = 24, top = 20, bottom = 28;
    const height = Math.max(70, top + values.length * rowHeight + bottom);
    const min = Math.min(0, ...available.map((item) => Number(item.value)));
    const max = Math.max(0, ...available.map((item) => Number(item.value)));
    const span = max - min || 1;
    const x0 = 150, x1 = width - 24;
    const xAt = (value) => x0 + ((Number(value) - min) / span) * (x1 - x0);
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "lab-ipo-distance-plot"); svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    const axis = document.createElementNS(NS, "line"); axis.setAttribute("x1", x0); axis.setAttribute("x2", x1);
    axis.setAttribute("y1", height - bottom); axis.setAttribute("y2", height - bottom); axis.setAttribute("class", "ax"); svg.appendChild(axis);
    const zero = document.createElementNS(NS, "line"); zero.setAttribute("x1", xAt(0)); zero.setAttribute("x2", xAt(0));
    zero.setAttribute("y1", top - 4); zero.setAttribute("y2", height - bottom); zero.setAttribute("class", "gr"); svg.appendChild(zero);
    const leftLabel = make("span", "lab-ipo-axis-label", `${min.toFixed(2)} ATR`);
    const rightLabel = make("span", "lab-ipo-axis-label", `${max.toFixed(2)} ATR`);
    values.forEach((item, index) => {
      const y = top + index * rowHeight;
      const label = document.createElementNS(NS, "text"); label.setAttribute("x", "8"); label.setAttribute("y", String(y + 4)); label.textContent = item.symbol; svg.appendChild(label);
      if (finite(item.value)) {
        const dot = document.createElementNS(NS, "circle"); dot.setAttribute("cx", String(xAt(item.value))); dot.setAttribute("cy", String(y)); dot.setAttribute("r", "5"); dot.setAttribute("class", "lab-ipo-dot");
        dot.setAttribute("aria-label", `${item.symbol}: ${Number(item.value).toFixed(3)} ATR from ${referenceName}`);
        const tip = document.createElementNS(NS, "title"); tip.textContent = `${item.symbol}: ${Number(item.value).toFixed(3)} ATR from ${referenceName}`; dot.appendChild(tip); svg.appendChild(dot);
        const val = document.createElementNS(NS, "text"); val.setAttribute("x", String(xAt(item.value) + 8)); val.setAttribute("y", String(y + 4)); val.textContent = `${Number(item.value).toFixed(3)} ATR`; svg.appendChild(val);
      } else {
        const missing = document.createElementNS(NS, "text"); missing.setAttribute("x", String(x0)); missing.setAttribute("y", String(y + 4)); missing.textContent = "unavailable"; svg.appendChild(missing);
      }
    });
    panel.append(svg, leftLabel, make("span", "lab-ipo-axis-zero", "0 = average"), rightLabel);
    parent.appendChild(panel);
  }

  // ── S-61: IPO Lab graphic parity ─────────────────────────────────────────
  // Source: design/previews/newsprint_ipo_lab.html (visual guide §8, screens
  // 22a–22d; owner: "UI must look like the previews"). This block REUSES the
  // existing IPO Lab model and the frozen ipo-descriptive-v1.0 classifier
  // (row.positionMap.state — build_theme_matrix.ipo_position_state): nothing
  // here re-classifies, re-ranks or moves a boundary. The display orientation
  // only is the preview's: weekly distance on X, daily distance on Y. Every
  // count, coordinate and label is computed from the rows on screen.

  const IPO_MAP_STATES = [
    { key: "below_weekly_average", short: "Below weekly avg", long: "Below weekly average", sub: "weekly < 0", tint: "var(--ramp-3)", opacity: 0.45, hatch: false, green: false },
    { key: "below_daily_within_weekly", short: "Below daily band", long: "Below daily band", sub: "daily < −0.5", tint: "var(--ramp-4)", opacity: 0.8, hatch: false, green: false },
    { key: "near_daily_within_weekly", short: "Near daily avg", long: "Near daily average", sub: "daily −0.5 to +1", tint: "var(--ramp-6)", opacity: 0.85, hatch: false, green: true },
    { key: "above_daily_within_weekly", short: "Above daily band", long: "Above daily band", sub: "daily > +1", tint: "var(--ramp-7)", opacity: 0.4, hatch: false, green: false },
    { key: "below_daily_above_weekly", short: "Below · stretched", long: "Below daily band · weekly stretched", sub: "daily < −0.5", tint: "var(--ramp-5)", opacity: 1, hatch: true, green: false },
    { key: "near_daily_above_weekly", short: "Near · stretched", long: "Near daily average · weekly stretched", sub: "daily −0.5 to +1", tint: "var(--ramp-5)", opacity: 1, hatch: true, green: false },
    { key: "above_daily_above_weekly", short: "Above both bands", long: "Above both bands", sub: "daily > +1", tint: "var(--ramp-5)", opacity: 1, hatch: true, green: false },
  ];
  const IPO_NEAR_STATE_KEY = "near_daily_within_weekly";

  function ipoSigned(value) {
    return (value >= 0 ? "+" : "−") + Math.abs(value).toFixed(3);
  }

  // One row's map point: the classifier's own state plus the two existing
  // distance fields. A point is plotted only when BOTH measures are finite and
  // the row carries one of the seven source states; nothing is inferred.
  function ipoMapPoint(row) {
    const position = row && row.positionMap ? row.positionMap : {};
    const daily = position.daily || {};
    const weekly = position.weekly || {};
    const dailyValue = finite(daily.distanceAtrExact) ? Number(daily.distanceAtrExact)
      : (finite(daily.distanceAtr) ? Number(daily.distanceAtr) : null);
    const weeklyValue = finite(weekly.distanceAtrExact) ? Number(weekly.distanceAtrExact)
      : (finite(weekly.distanceAtr) ? Number(weekly.distanceAtr) : null);
    const state = IPO_MAP_STATES.find((item) => item.key === position.state) || null;
    return {
      row,
      daily: dailyValue,
      weekly: weeklyValue,
      state,
      plotted: !!(state && dailyValue !== null && weeklyValue !== null),
    };
  }

  // The one count model every surface reads: ladder, regions, rail, tray,
  // board, list and screener all reconcile to these numbers by construction.
  function ipoMapModel(rows) {
    const points = rows.map(ipoMapPoint);
    const plottedPoints = points.filter((point) => point.plotted);
    const counts = {};
    IPO_MAP_STATES.forEach((state) => { counts[state.key] = 0; });
    plottedPoints.forEach((point) => { counts[point.state.key] += 1; });
    return {
      points,
      plottedPoints,
      counts,
      plotted: plottedPoints.length,
      notPlotted: rows.length - plottedPoints.length,
    };
  }

  // Preview geometry: weekly on X, daily on Y; the floors keep every stated
  // boundary (weekly 0 / +4, daily −0.5 / +1) inside the frame.
  function ipoScatterGeometry(plottedPoints) {
    const weeklyValues = plottedPoints.map((point) => point.weekly);
    const dailyValues = plottedPoints.map((point) => point.daily);
    const xMin = Math.min(-2, Math.floor(Math.min(...weeklyValues)));
    const xMax = Math.max(5, Math.ceil(Math.max(...weeklyValues)));
    const yMin = Math.min(-2, Math.floor(Math.min(...dailyValues)));
    const yMax = Math.max(4, Math.ceil(Math.max(...dailyValues)));
    const xAt = (value) => 64 + ((value - xMin) / (xMax - xMin || 1)) * 676;
    const yAt = (value) => 506 - ((value - yMin) / (yMax - yMin || 1)) * 470;
    return { xMin, xMax, yMin, yMax, xAt, yAt };
  }

  function ipoRegionRects(geometry) {
    return [
      [geometry.xMin, 0, geometry.yMin, geometry.yMax],
      [0, 4, geometry.yMin, -0.5],
      [0, 4, -0.5, 1],
      [0, 4, 1, geometry.yMax],
      [4, geometry.xMax, geometry.yMin, -0.5],
      [4, geometry.xMax, -0.5, 1],
      [4, geometry.xMax, 1, geometry.yMax],
    ];
  }

  function ipoHatchDefs(id) {
    const defs = document.createElementNS(NS, "defs");
    const pattern = document.createElementNS(NS, "pattern");
    pattern.setAttribute("id", id);
    pattern.setAttribute("width", "6");
    pattern.setAttribute("height", "6");
    pattern.setAttribute("patternUnits", "userSpaceOnUse");
    pattern.setAttribute("patternTransform", "rotate(45)");
    const line = document.createElementNS(NS, "line");
    line.setAttribute("x1", "0"); line.setAttribute("y1", "0");
    line.setAttribute("x2", "0"); line.setAttribute("y2", "6");
    line.setAttribute("stroke", "var(--ink-muted)");
    line.setAttribute("stroke-width", "1.3");
    pattern.appendChild(line);
    defs.appendChild(pattern);
    return defs;
  }

  function ipoAppendRegions(svg, geometry, counts, hatchId) {
    ipoRegionRects(geometry).forEach((region, index) => {
      const state = IPO_MAP_STATES[index];
      const x = geometry.xAt(region[0]);
      const y = geometry.yAt(region[3]);
      const w = Math.max(0, geometry.xAt(region[1]) - geometry.xAt(region[0]));
      const h = Math.max(0, geometry.yAt(region[2]) - geometry.yAt(region[3]));
      const group = document.createElementNS(NS, "g");
      const title = document.createElementNS(NS, "title");
      title.textContent = `${state.long} · ${nStocks(counts[state.key])}`;
      group.appendChild(title);
      const rect = document.createElementNS(NS, "rect");
      rect.setAttribute("x", String(x)); rect.setAttribute("y", String(y));
      rect.setAttribute("width", String(w)); rect.setAttribute("height", String(h));
      rect.setAttribute("class", "lab-ipo-region");
      rect.style.fill = state.tint;
      rect.style.fillOpacity = String(state.opacity);
      rect.style.stroke = state.green ? "var(--up)" : "var(--ink)";
      rect.style.strokeWidth = state.green ? "3" : "1.5";
      group.appendChild(rect);
      if (state.hatch) {
        const hatch = document.createElementNS(NS, "rect");
        hatch.setAttribute("x", String(x)); hatch.setAttribute("y", String(y));
        hatch.setAttribute("width", String(w)); hatch.setAttribute("height", String(h));
        hatch.style.fill = `url(#${hatchId})`;
        hatch.style.fillOpacity = "0.55";
        group.appendChild(hatch);
      }
      svg.appendChild(group);
    });
  }

  // The full position scatter: seven tinted source-state regions with their
  // computed counts, one keyboard-selectable dot per plotted name, a hover /
  // focus tooltip, arrow-key movement between dots and the pinned readout.
  function appendIpoScatter(host, mapData, handlers) {
    const points = mapData.plottedPoints;
    const geometry = ipoScatterGeometry(points);
    const hatchId = "lab-ipo-hatch-" + ((handlers && handlers.hatchId) || "full");
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "lab-ipo-scatter");
    svg.setAttribute("viewBox", "0 0 760 580");
    svg.setAttribute("role", "group");
    svg.setAttribute("aria-label", `Weekly and daily price position scatter, ${nStocks(points.length)}, seven state regions`);
    svg.appendChild(ipoHatchDefs(hatchId));
    ipoAppendRegions(svg, geometry, mapData.counts, hatchId);

    const tip = make("div", "lab-ipo-tip");
    tip.setAttribute("role", "tooltip");
    tip.hidden = true;

    const readout = make("p", "lab-ipo-point-readout", "Point to, focus, or select a name to read its coordinates.");
    readout.setAttribute("role", "status");
    readout.setAttribute("aria-live", "polite");
    readout.setAttribute("aria-atomic", "true");

    const describe = (point) => {
      readout.textContent = `${point.row.symbol}: daily ${point.daily.toFixed(3)} ATR from EMA21; weekly ${point.weekly.toFixed(3)} ATR from SMA10. ${point.state.long}.`;
    };
    const showTip = (point) => {
      tip.hidden = false;
      tip.replaceChildren();
      tip.appendChild(make("b", "", String(point.row.symbol || "")));
      tip.appendChild(document.createTextNode(`Weekly ${ipoSigned(point.weekly)} ATR`));
      tip.appendChild(document.createElement("br"));
      tip.appendChild(document.createTextNode(`Daily ${ipoSigned(point.daily)} ATR`));
      tip.appendChild(document.createElement("br"));
      tip.appendChild(document.createTextNode(point.state.short));
      const hostRect = host.getBoundingClientRect();
      const svgRect = svg.getBoundingClientRect();
      const scale = svgRect.width / 760 || 1;
      let left = geometry.xAt(point.weekly) * scale + 14;
      const top = geometry.yAt(point.daily) * scale - 22;
      if (left + tip.offsetWidth > hostRect.width) left = geometry.xAt(point.weekly) * scale - 14 - tip.offsetWidth;
      tip.style.left = Math.max(0, left) + "px";
      tip.style.top = (top < 0 ? 4 : top) + "px";
    };
    const hideTip = () => { tip.hidden = true; };

    const dotOf = new Map();
    const dotEntries = [];
    const select = (symbol) => {
      const point = points.find((item) => String(item.row.symbol) === String(symbol)) || null;
      dotEntries.forEach((entry) => {
        const on = entry.point === point;
        entry.dot.classList.toggle("is-selected", on);
        entry.dot.setAttribute("aria-pressed", on ? "true" : "false");
        entry.dot.setAttribute("tabindex", on ? "0" : "-1");
      });
      if (!point && dotEntries.length && !dotEntries.some((entry) => entry.dot.getAttribute("tabindex") === "0")) {
        dotEntries[0].dot.setAttribute("tabindex", "0");
      }
      if (point) {
        describe(point);
        if (handlers && handlers.onSelection) handlers.onSelection(point);
      }
      return point;
    };
    const nearest = (point, key) => {
      let best = null;
      let bestScore = Infinity;
      points.forEach((candidate) => {
        if (candidate === point) return;
        const dx = geometry.xAt(candidate.weekly) - geometry.xAt(point.weekly);
        const dy = geometry.yAt(candidate.daily) - geometry.yAt(point.daily);
        let along;
        let off;
        if (key === "ArrowRight") { along = dx; off = dy; }
        else if (key === "ArrowLeft") { along = -dx; off = dy; }
        else if (key === "ArrowDown") { along = dy; off = dx; }
        else { along = -dy; off = dx; }
        if (along <= 0.5) return;
        const score = along + 2.5 * Math.abs(off);
        if (score < bestScore) { bestScore = score; best = candidate; }
      });
      return best;
    };

    points.forEach((point) => {
      const row = point.row;
      const dot = document.createElementNS(NS, "circle");
      dot.setAttribute("class", "lab-ipo-dot");
      dot.setAttribute("cx", String(geometry.xAt(point.weekly)));
      dot.setAttribute("cy", String(geometry.yAt(point.daily)));
      dot.setAttribute("r", "5.5");
      dot.setAttribute("fill", "var(--ink)");
      dot.setAttribute("stroke", "var(--paper)");
      dot.setAttribute("stroke-width", "1.6");
      dot.setAttribute("tabindex", "-1");
      dot.setAttribute("role", "button");
      dot.setAttribute("aria-pressed", "false");
      dot.setAttribute("data-symbol", String(row.symbol || ""));
      dot.setAttribute("aria-label", `${row.symbol}: daily close minus EMA21 divided by daily ATR14 is ${point.daily.toFixed(3)} ATR; last completed-week close minus SMA10 divided by weekly ATR14 is ${point.weekly.toFixed(3)} ATR. Select for matching details. ${point.state.long}.`);
      const title = document.createElementNS(NS, "title");
      title.textContent = `${row.symbol} · daily ${point.daily.toFixed(3)} ATR · weekly ${point.weekly.toFixed(3)} ATR`;
      dot.appendChild(title);
      dot.addEventListener("pointerenter", () => showTip(point));
      dot.addEventListener("pointerleave", () => { if (document.activeElement !== dot) hideTip(); });
      dot.addEventListener("focus", () => { select(row.symbol); showTip(point); });
      dot.addEventListener("blur", () => hideTip());
      dot.addEventListener("click", () => {
        select(row.symbol);
        showTip(point);
        if (handlers && handlers.onActivate) handlers.onActivate(row);
      });
      dot.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          select(row.symbol);
          showTip(point);
          if (handlers && handlers.onActivate) handlers.onActivate(row);
          return;
        }
        if (event.key === "Escape") { hideTip(); return; }
        if (event.key.indexOf("Arrow") === 0) {
          event.preventDefault();
          const next = nearest(point, event.key);
          if (next) {
            const nextDot = dotOf.get(String(next.row.symbol));
            if (nextDot) nextDot.focus();
          }
        }
      });
      svg.appendChild(dot);
      dotOf.set(String(row.symbol), dot);
      dotEntries.push({ point, dot });
    });

    // Region labels draw after the dots so they stay readable (paper halo).
    const labels = document.createElementNS(NS, "g");
    labels.setAttribute("pointer-events", "none");
    ipoRegionRects(geometry).forEach((region, index) => {
      const state = IPO_MAP_STATES[index];
      const count = mapData.counts[state.key];
      const x = geometry.xAt(region[0]);
      const yTop = geometry.yAt(region[3]);
      const halo = (node) => {
        node.setAttribute("paint-order", "stroke");
        node.setAttribute("stroke", "var(--paper)");
        node.setAttribute("stroke-width", "4");
        labels.appendChild(node);
      };
      if (index < 4) {
        const lx = index === 0 ? x + 8 : geometry.xAt(4) - 8;
        const anchor = index === 0 ? "start" : "end";
        const label = document.createElementNS(NS, "text");
        label.setAttribute("x", String(lx)); label.setAttribute("y", String(yTop + 16));
        label.setAttribute("text-anchor", anchor); label.setAttribute("font-size", "12"); label.setAttribute("font-weight", "700");
        label.style.fill = "var(--ink)";
        label.textContent = state.short.toUpperCase();
        halo(label);
        const sub = document.createElementNS(NS, "text");
        sub.setAttribute("x", String(lx)); sub.setAttribute("y", String(yTop + 30));
        sub.setAttribute("text-anchor", anchor); sub.setAttribute("font-size", "11");
        sub.style.fill = "var(--ink-muted)";
        sub.textContent = state.sub;
        halo(sub);
        const big = document.createElementNS(NS, "text");
        big.setAttribute("x", String(lx)); big.setAttribute("y", String(yTop + 58));
        big.setAttribute("text-anchor", anchor); big.setAttribute("font-size", "24"); big.setAttribute("font-weight", "700");
        big.style.fill = "var(--ink)";
        big.textContent = String(count);
        halo(big);
      } else {
        const big = document.createElementNS(NS, "text");
        big.setAttribute("x", String((x + geometry.xAt(region[1])) / 2));
        big.setAttribute("y", String((yTop + geometry.yAt(region[2])) / 2 + 6));
        big.setAttribute("text-anchor", "middle"); big.setAttribute("font-size", "20"); big.setAttribute("font-weight", "700");
        big.style.fill = "var(--ink)";
        big.textContent = String(count);
        halo(big);
      }
    });
    svg.appendChild(labels);

    const addText = (x, y, text, anchor, klass) => {
      const node = document.createElementNS(NS, "text");
      node.setAttribute("x", String(x)); node.setAttribute("y", String(y));
      if (anchor) node.setAttribute("text-anchor", anchor);
      if (klass) node.setAttribute("class", klass);
      node.textContent = text;
      svg.appendChild(node);
    };
    for (let value = Math.ceil(geometry.xMin); value <= geometry.xMax; value++) {
      addText(geometry.xAt(value), 524, value > 0 ? "+" + value : String(value), "middle", "mu");
    }
    for (let value = Math.ceil(geometry.yMin); value <= geometry.yMax; value++) {
      addText(56, geometry.yAt(value) + 4, value > 0 ? "+" + value : String(value), "end", "mu");
    }
    addText(402, 550, "WEEKLY · distance from 10-week average, in ATR →", "middle", "b");
    const yTitle = document.createElementNS(NS, "text");
    yTitle.setAttribute("x", "18"); yTitle.setAttribute("y", "271");
    yTitle.setAttribute("transform", "rotate(-90 18 271)");
    yTitle.setAttribute("text-anchor", "middle"); yTitle.setAttribute("class", "b");
    yTitle.textContent = "DAILY · distance from 21-day average, in ATR →";
    svg.appendChild(yTitle);
    addText((geometry.xAt(geometry.xMin) + geometry.xAt(0)) / 2, 26, "weekly below 0", "middle", "mu");
    addText((geometry.xAt(0) + geometry.xAt(4)) / 2, 26, "weekly 0 to +4", "middle", "mu");
    addText((geometry.xAt(4) + geometry.xAt(geometry.xMax)) / 2, 26, "weekly > +4", "middle", "mu");

    host.appendChild(svg);
    host.appendChild(tip);
    host.appendChild(readout);
    return { select, dotOf, describe };
  }

  // Overview miniature: same regions, no labels, aria-hidden; opens the map.
  function buildIpoMiniScatter(mapData) {
    const points = mapData.plottedPoints;
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 150 110");
    svg.setAttribute("aria-hidden", "true");
    const geometry = points.length ? ipoScatterGeometry(points) : null;
    const toMini = (value, min, max, start, span) => start + ((value - min) / (max - min || 1)) * span;
    if (!geometry) {
      const frame = document.createElementNS(NS, "rect");
      frame.setAttribute("x", "3"); frame.setAttribute("y", "3");
      frame.setAttribute("width", "144"); frame.setAttribute("height", "104");
      frame.setAttribute("class", "lab-ipo-region");
      frame.style.fill = "var(--paper)";
      frame.style.stroke = "var(--ink)";
      svg.appendChild(frame);
      return svg;
    }
    const hatchId = "lab-ipo-hatch-mini";
    svg.appendChild(ipoHatchDefs(hatchId));
    const miniGeometry = {
      xMin: geometry.xMin, xMax: geometry.xMax, yMin: geometry.yMin, yMax: geometry.yMax,
      xAt: (value) => toMini(value, geometry.xMin, geometry.xMax, 3, 144),
      yAt: (value) => 107 - toMini(value, geometry.yMin, geometry.yMax, 0, 104),
    };
    ipoAppendRegions(svg, miniGeometry, mapData.counts, hatchId);
    points.forEach((point) => {
      const dot = document.createElementNS(NS, "circle");
      dot.setAttribute("cx", String(miniGeometry.xAt(point.weekly)));
      dot.setAttribute("cy", String(miniGeometry.yAt(point.daily)));
      dot.setAttribute("r", "2.4");
      dot.setAttribute("fill", "var(--ink)");
      dot.setAttribute("stroke", "var(--paper)");
      dot.setAttribute("stroke-width", "0.6");
      svg.appendChild(dot);
    });
    return svg;
  }

  // The hatched null tray: count only, never a position, never a zero claim.
  function renderIpoTray(container, mapData, total) {
    const missing = mapData.notPlotted;
    container.replaceChildren();
    if (total === 0) {
      container.appendChild(make("div", "lab-ipo-tray-tag", "Map coverage"));
      container.appendChild(make("div", "lab-ipo-tray-big", "none"));
      container.appendChild(make("p", "", "No names match the current filters."));
      return;
    }
    container.appendChild(make("div", "lab-ipo-tray-tag", missing > 0 ? "Data needed · not on map" : "Map coverage"));
    container.appendChild(make("div", "lab-ipo-tray-big", missing > 0 ? String(missing) : "all"));
    container.appendChild(make("p", "", missing > 0
      ? `${missing} ${missing === 1 ? "name has" : "names have"} no daily or weekly measure. They have no position, so no dot.`
      : "Every name on screen has both price measures."));
    const split = make("div", "lab-ipo-tray-split");
    const measured = make("i", "");
    measured.style.width = (total ? (mapData.plotted / total) * 100 : 0) + "%";
    measured.title = `${mapData.plotted} measured`;
    const rest = make("i", "");
    rest.title = `${missing} not measured`;
    split.append(measured, rest);
    container.appendChild(split);
    container.appendChild(make("div", "lab-ipo-tray-legend", `■ ${mapData.plotted} measured`));
    container.appendChild(make("div", "lab-ipo-tray-legend", `▨ ${missing} not measured`));
    container.appendChild(make("span", "sm-stamp sm-stamp--dashed", missing > 0 ? "NOT EVALUATED" : "ALL MEASURED"));
  }

  // Detail readouts (preview 22c): five-day persistence, identifier glyphs,
  // multi-clock momentum, ATR-extension gauge and the listing-age bar. Every
  // value comes from this row's saved closes / existing fields; a measure the
  // source cannot support states why instead of inventing history.
  function appendIpoDetailReadouts(body, row) {
    const position = row && row.positionMap ? row.positionMap : {};
    const daily = position.daily || {};
    const weekly = position.weekly || {};
    const history = Array.isArray(position.history) ? position.history : [];
    const readouts = make("div", "lab-ipo-readouts");

    // 1) five-day persistence
    const persistBox = make("div", "lab-ipo-ro");
    persistBox.appendChild(make("div", "lab-ipo-ro-h", "5-day persistence · saved closes"));
    const validCloses = history.filter((bar) => bar && finite(bar.c) && Number(bar.c) > 0);
    if (validCloses.length >= 6) {
      const strip = make("div", "lab-ipo-persist");
      const labels = make("div", "lab-ipo-persist-l");
      let up = 0, down = 0;
      for (let i = validCloses.length - 5; i < validCloses.length; i++) {
        const change = (Number(validCloses[i].c) - Number(validCloses[i - 1].c)) / Number(validCloses[i - 1].c);
        const size = Math.abs(change);
        const bucket = size < 0.0025 ? 0 : size < 0.01 ? 1 : size < 0.025 ? 2 : 3;
        const cell = make("span", "lab-ipo-persist-cell " + (bucket === 0 ? "flat" : (change > 0 ? "up" : "dn") + bucket));
        cell.title = `${validCloses[i].date} · ${change >= 0 ? "+" : "−"}${(size * 100).toFixed(2)}%`;
        strip.appendChild(cell);
        labels.appendChild(make("span", "", `${change >= 0 ? "+" : "−"}${(size * 100).toFixed(1)}`));
        if (bucket) { if (change > 0) up += 1; else down += 1; }
      }
      persistBox.append(strip, labels);
      persistBox.appendChild(make("div", "lab-ipo-ro-cap", `${up} up · ${down} down · ${5 - up - down} flat of 5 · close vs prior close (oldest → today)`));
    } else {
      persistBox.appendChild(make("p", "lab-unk", `The persistence strip needs 6 saved closes; this row holds ${validCloses.length}. No value is filled in.`));
    }

    // 2) identifiers
    persistBox.appendChild(make("div", "lab-ipo-ro-h", "Identifiers"));
    const ids = make("div", "lab-ipo-ids");
    const glyph = (text, need, line1, line2) => {
      const wrap = make("div", "lab-ipo-idg" + (need ? " need" : ""));
      wrap.appendChild(make("span", "lab-ipo-idg-g", text));
      wrap.appendChild(make("span", "", line1));
      wrap.appendChild(make("span", "lab-ipo-idg-u", line2));
      return wrap;
    };
    const earningsDate = row && (row.earningsDate || (row.earnings && row.earnings.date)) || null;
    const liquidityKnown = !!(row && row.liquidity && (finite(row.liquidity.tradedValue) || finite(row.liquidity.adtv)));
    ids.appendChild(glyph("IPO", false, "cohort member", `listed ${row && row.listed ? row.listed : "date unavailable"}`));
    ids.appendChild(earningsDate
      ? glyph("E", false, "earnings date recorded", String(earningsDate))
      : glyph("E ?", true, "earnings date unknown", "needs: dated primary filing"));
    ids.appendChild(liquidityKnown
      ? glyph("thin", false, "liquidity recorded", "from the saved row")
      : glyph("thin ?", true, "liquidity unknown", "needs: traded-value history"));
    persistBox.appendChild(ids);
    readouts.appendChild(persistBox);

    // 3) multi-clock momentum (saved closes only; missing clocks are named)
    const mclockBox = make("div", "lab-ipo-ro");
    mclockBox.appendChild(make("div", "lab-ipo-ro-h", "Multi-clock momentum · ATR moved"));
    const atrValue = finite(daily.atr14) && Number(daily.atr14) > 0 ? Number(daily.atr14) : null;
    const last = validCloses.length - 1;
    if (atrValue === null || last < 1) {
      mclockBox.appendChild(make("p", "lab-unk", `The momentum glyph needs saved closes and the daily ATR14; ${daily.reason || "they are not present in this row."} Nothing is filled in.`));
    } else {
      const clockDefs = [["c7", 7, 0, -1], ["c21", 21, 1, 0], ["c63", 63, 0, 1], ["c126", 126, -1, 0]];
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("class", "lab-ipo-mclock");
      svg.setAttribute("viewBox", "0 0 340 196");
      svg.setAttribute("role", "img");
      svg.setAttribute("aria-label", "Momentum over 7, 21, 63 and 126 saved sessions, in daily ATR units");
      const cx = 170, cy = 98, radius = 62, scale = 14;
      const ring = document.createElementNS(NS, "circle");
      ring.setAttribute("cx", String(cx)); ring.setAttribute("cy", String(cy)); ring.setAttribute("r", String(radius));
      ring.setAttribute("fill", "none"); ring.setAttribute("stroke", "var(--ink-muted)");
      ring.setAttribute("stroke-width", "2"); ring.setAttribute("stroke-dasharray", "5 4");
      svg.appendChild(ring);
      const missingClocks = [];
      const computed = [];
      clockDefs.forEach(([name, sessions, ux, uy]) => {
        const enough = last - sessions >= 0 && finite(validCloses[last].c) && finite(validCloses[last - sessions].c) && Number(validCloses[last - sessions].c) > 0;
        const lx = cx + ux * (radius + 10);
        const ly = cy + uy * (radius + 10) + (uy > 0 ? 10 : uy < 0 ? -4 : 4);
        const anchor = ux > 0 ? "start" : ux < 0 ? "end" : "middle";
        if (enough) {
          const value = (Number(validCloses[last].c) - Number(validCloses[last - sessions].c)) / atrValue;
          const length = Math.min(radius, Math.abs(value) * scale);
          const line = document.createElementNS(NS, "line");
          line.setAttribute("x1", String(cx)); line.setAttribute("y1", String(cy));
          line.setAttribute("x2", String(cx + ux * length)); line.setAttribute("y2", String(cy + uy * length));
          line.setAttribute("stroke", value >= 0 ? "var(--up)" : "var(--down)");
          line.setAttribute("stroke-width", "7");
          line.setAttribute("stroke-linecap", "butt");
          svg.appendChild(line);
          const label = document.createElementNS(NS, "text");
          label.setAttribute("x", String(lx)); label.setAttribute("y", String(ly));
          label.setAttribute("text-anchor", anchor); label.setAttribute("font-size", "12"); label.setAttribute("font-weight", "700");
          label.style.fill = "var(--ink)";
          label.textContent = `${name} ${value >= 0 ? "+" : "−"}${Math.abs(value).toFixed(1)}`;
          svg.appendChild(label);
          computed.push(name);
        } else {
          const stub = document.createElementNS(NS, "line");
          stub.setAttribute("x1", String(cx)); stub.setAttribute("y1", String(cy));
          stub.setAttribute("x2", String(cx + ux * radius)); stub.setAttribute("y2", String(cy + uy * radius));
          stub.setAttribute("stroke", "var(--ink-muted)");
          stub.setAttribute("stroke-width", "6"); stub.setAttribute("stroke-dasharray", "3 4");
          svg.appendChild(stub);
          const label = document.createElementNS(NS, "text");
          label.setAttribute("x", String(lx)); label.setAttribute("y", String(ly));
          label.setAttribute("text-anchor", anchor); label.setAttribute("font-size", "12");
          label.style.fill = "var(--ink-muted)";
          label.textContent = `${name} needed`;
          svg.appendChild(label);
          missingClocks.push(`${name} needs ${sessions + 1} saved closes`);
        }
      });
      const hub = document.createElementNS(NS, "circle");
      hub.setAttribute("cx", String(cx)); hub.setAttribute("cy", String(cy)); hub.setAttribute("r", "4");
      hub.setAttribute("fill", "var(--ink)");
      svg.appendChild(hub);
      mclockBox.appendChild(svg);
      mclockBox.appendChild(make("div", "lab-ipo-ro-cap", missingClocks.length
        ? `Tick = close change in daily ATR (up / down). ${missingClocks.join("; ")}; the chart window holds ${validCloses.length} saved closes. Nothing is filled in for a missing clock.`
        : `Tick = close change in daily ATR (up / down). All four clocks are computed from the ${validCloses.length} saved closes in the chart window.`));
    }
    readouts.appendChild(mclockBox);

    // 4) ATR-extension gauge (both distances are existing fields)
    const gaugeBox = make("div", "lab-ipo-ro");
    gaugeBox.appendChild(make("div", "lab-ipo-ro-h", "ATR extension · distance from average"));
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "lab-ipo-gauge");
    svg.setAttribute("viewBox", "0 0 420 170");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Daily and weekly distance from average, in ATR units");
    const gaugeLeft = 14, gaugeWidth = 392, gaugeMin = -1, gaugeMax = 4;
    const gaugeAt = (value) => gaugeLeft + ((Math.min(gaugeMax, Math.max(gaugeMin, value)) - gaugeMin) / (gaugeMax - gaugeMin)) * gaugeWidth;
    const rows = [
      ["DAILY · from 21-day average", finite(daily.distanceAtrExact) ? Number(daily.distanceAtrExact) : (finite(daily.distanceAtr) ? Number(daily.distanceAtr) : null), -0.5, 1, 22, daily.reason],
      ["WEEKLY · from 10-week average", finite(weekly.distanceAtrExact) ? Number(weekly.distanceAtrExact) : (finite(weekly.distanceAtr) ? Number(weekly.distanceAtr) : null), 0, 4, 84, weekly.reason],
    ];
    rows.forEach(([label, value, bandStart, bandEnd, y, reason]) => {
      const head = document.createElementNS(NS, "text");
      head.setAttribute("x", String(gaugeLeft)); head.setAttribute("y", String(y - 6));
      head.setAttribute("font-size", "12"); head.setAttribute("font-weight", "700");
      head.style.fill = "var(--ink)";
      head.textContent = label;
      svg.appendChild(head);
      const readoutText = document.createElementNS(NS, "text");
      readoutText.setAttribute("x", String(gaugeLeft + gaugeWidth)); readoutText.setAttribute("y", String(y - 6));
      readoutText.setAttribute("text-anchor", "end"); readoutText.setAttribute("font-size", "12"); readoutText.setAttribute("font-weight", "700");
      readoutText.style.fill = value === null ? "var(--ink-muted)" : "var(--ink)";
      readoutText.textContent = value === null ? "not available" : `${ipoSigned(value)} ATR`;
      svg.appendChild(readoutText);
      const track = document.createElementNS(NS, "rect");
      track.setAttribute("x", String(gaugeLeft)); track.setAttribute("y", String(y));
      track.setAttribute("width", String(gaugeWidth)); track.setAttribute("height", "26");
      track.style.fill = "var(--paper)"; track.style.stroke = "var(--ink)"; track.style.strokeWidth = "2";
      svg.appendChild(track);
      const band = document.createElementNS(NS, "rect");
      band.setAttribute("x", String(gaugeAt(bandStart))); band.setAttribute("y", String(y + 1));
      band.setAttribute("width", String(gaugeAt(bandEnd) - gaugeAt(bandStart))); band.setAttribute("height", "24");
      band.style.fill = "var(--ramp-6)";
      svg.appendChild(band);
      if (value !== null) {
        const fill = document.createElementNS(NS, "rect");
        fill.setAttribute("x", String(gaugeLeft + 1)); fill.setAttribute("y", String(y + 7));
        fill.setAttribute("width", String(Math.max(2, gaugeAt(value) - gaugeLeft - 1))); fill.setAttribute("height", "12");
        fill.style.fill = "var(--ink)"; fill.style.fillOpacity = "0.28";
        svg.appendChild(fill);
        const marker = document.createElementNS(NS, "rect");
        marker.setAttribute("x", String(gaugeAt(value) - 5)); marker.setAttribute("y", String(y - 4));
        marker.setAttribute("width", "10"); marker.setAttribute("height", "34");
        marker.style.fill = "var(--blue)"; marker.style.stroke = "var(--paper)"; marker.style.strokeWidth = "2";
        svg.appendChild(marker);
      } else {
        const note = document.createElementNS(NS, "text");
        note.setAttribute("x", String(gaugeLeft + 6)); note.setAttribute("y", String(y + 17));
        note.setAttribute("font-size", "12");
        note.style.fill = "var(--ink-muted)";
        note.textContent = reason || "The saved window does not carry this measure.";
        svg.appendChild(note);
      }
    });
    for (let value = gaugeMin; value <= gaugeMax; value++) {
      const tick = document.createElementNS(NS, "line");
      tick.setAttribute("x1", String(gaugeAt(value))); tick.setAttribute("y1", "138");
      tick.setAttribute("x2", String(gaugeAt(value))); tick.setAttribute("y2", "144");
      tick.setAttribute("stroke", "var(--ink)"); tick.setAttribute("stroke-width", "2");
      svg.appendChild(tick);
      const label = document.createElementNS(NS, "text");
      label.setAttribute("x", String(gaugeAt(value))); label.setAttribute("y", "162");
      label.setAttribute("text-anchor", "middle"); label.setAttribute("font-size", "11");
      label.style.fill = "var(--ink-muted)";
      label.textContent = value > 0 ? "+" + value : String(value);
      svg.appendChild(label);
    }
    gaugeBox.appendChild(svg);
    gaugeBox.appendChild(make("div", "lab-ipo-ro-cap", "Green band = the saved position range. Not a buy or sell mark."));
    readouts.appendChild(gaugeBox);

    // 5) listing age vs the 60-session window
    const ageBox = make("div", "lab-ipo-agebar");
    ageBox.appendChild(make("div", "lab-ipo-ro-h", "Listing age · saved sessions vs the 60-session window"));
    const totalBars = finite(daily.bars) ? Number(daily.bars) : (finite(position.historyTotalBars) ? Number(position.historyTotalBars) : null);
    if (totalBars === null || totalBars <= 0) {
      ageBox.appendChild(make("p", "lab-unk", `The listing-age bar needs the saved daily bar count; ${daily.reason || "it is not present in this row."} Nothing is filled in.`));
    } else {
      const scaleMax = Math.max(200, totalBars);
      const track = make("div", "lab-ipo-age-track");
      const windowCell = make("i", "lab-ipo-age-win");
      windowCell.style.width = (60 / scaleMax) * 100 + "%";
      windowCell.title = "first 60 sessions after listing";
      const pastCell = make("i", "lab-ipo-age-past");
      pastCell.style.width = (Math.max(0, totalBars - 60) / scaleMax) * 100 + "%";
      pastCell.title = `${Math.max(0, totalBars - 60)} sessions past the window`;
      track.append(windowCell, pastCell);
      const scale = make("div", "lab-ipo-age-scale");
      [[0, "0", false], [60, "60 · window ends", false], [totalBars, `${totalBars} saved`, true]].forEach(([value, text, end]) => {
        const mark = make("span", "", text);
        mark.style.left = (value / scaleMax) * 100 + "%";
        if (end) mark.style.transform = "translateX(-100%)";
        scale.appendChild(mark);
      });
      const past = Math.max(0, totalBars - 60);
      ageBox.append(track, scale, make("div", "lab-ipo-ro-cap", `${totalBars} saved daily bars since listing on ${row && row.listed ? row.listed : "an unavailable listing date"} · ${past > 0 ? past + " past the 60-session window" : "still inside the 60-session window"} · the chart shows the last ${history.length}. Observed sessions only; exchange-calendar continuity is not certified.`));
    }
    readouts.appendChild(ageBox);

    body.appendChild(readouts);

    // S-68 · the IPO detail's inline Explain disclosure — the SAME assistant
    // service (an evidence summary that separates source claims from measured
    // facts and lists conflicts + missing fields). Resets to idle for the selected
    // row; it never auto-opens. Optional by construction.
    body.appendChild(labExplainSlot("ipo", "Summarise evidence", {
      symbol: row && row.symbol ? row.symbol : null,
      listed: row && row.listed ? row.listed : null,
      stage: row && row.stage ? row.stage : null,
      session: (typeof DATA !== "undefined" && DATA && DATA.session) || null,
    }));
  }

  // Plan-unavailable graphic from the S-60 shared contract (window.SATMapsNeeded),
  // driven by THIS row's flags. Additive to the pinned plan prose; absent module
  // leaves the prior prose only. Nothing is fabricated for a missing plan.
  function appendIpoPlanNeeded(body, row) {
    const needed = window.SATMapsNeeded;
    if (!needed || typeof needed.planSpec !== "function" || typeof needed.dataNeeded !== "function") return;
    const plan = row && row.plan && typeof row.plan === "object" ? row.plan : null;
    const position = row && row.positionMap ? row.positionMap : {};
    const history = Array.isArray(position.history) ? position.history : [];
    const daily = position.daily || {};
    const pricesPresent = history.length > 0 || (finite(daily.bars) && Number(daily.bars) > 0);
    const planPresent = !!(plan && plan.status && plan.status !== "unavailable");
    const levelsPresent = planPresent && finite(plan.entry) && finite(plan.stop) && finite(plan.target);
    const sizingPresent = !!(plan && (plan.sizingPresent === true || finite(plan.sizing)));
    const graphic = needed.dataNeeded(needed.planSpec({ pricesPresent, planPresent, levelsPresent, sizingPresent }));
    if (graphic) body.appendChild(graphic);
  }

  // Weekly context block + setup-history graphic + back link (preview rail).
  function appendIpoWeeklyContext(rail, row, handlers) {
    const wrap = make("div", "lab-ipo-weekly");
    wrap.appendChild(make("h2", "", "Weekly context"));
    const weekly = row && row.positionMap && row.positionMap.weekly ? row.positionMap.weekly : {};
    if (finite(weekly.sma10)) {
      wrap.appendChild(make("p", "sub", "10-week simple average"));
      wrap.appendChild(make("p", "lab-ipo-weekly-value", `₹${fmt(weekly.sma10)}`));
    } else {
      wrap.appendChild(make("p", "lab-unk", `10-week simple average: ${weekly.reason || "the saved window does not carry this measure."}`));
    }
    if (finite(weekly.atr14)) {
      wrap.appendChild(make("p", "sub", "Weekly average true range · 14"));
      wrap.appendChild(make("p", "lab-ipo-weekly-value", `₹${fmt(weekly.atr14)}`));
    } else {
      wrap.appendChild(make("p", "lab-unk", `Weekly average true range · 14: ${weekly.reason || "the saved window does not carry this measure."}`));
    }
    wrap.appendChild(make("p", "sub", "The current partial week is not used in the weekly measure."));
    wrap.appendChild(make("p", "sub", "Exchange-calendar coverage and price adjustments are not certified."));
    const needed = window.SATMapsNeeded;
    if (needed && typeof needed.dataNeeded === "function" && row && row.lifecycleDisposition === "unavailable") {
      const setup = needed.dataNeeded({
        compact: true,
        title: "Setup history unknown",
        inputs: [{ name: "Prior base history", state: "missing", why: "Needed to name any base", unlock: "dated source checks" }],
        note: "Unknown does not mean no base.",
        footer: "NOT EVALUATED",
      });
      if (setup) wrap.appendChild(setup);
    }
    const back = make("button", "sm-btn sm-btn--secondary lab-ipo-back", "← Back to map");
    back.type = "button";
    back.addEventListener("click", () => { if (handlers && handlers.goMap) handlers.goMap(); });
    wrap.appendChild(back);
    rail.replaceChildren(wrap);
  }

  // The IPO screener (preview 22d): the SAME position bands as the map, applied
  // to the names with both measures. Unmeasured names stay explicit and are
  // never silently treated as non-matches.
  function renderIpoScreenerResults(shell, filtered, mapData, selectedSymbol, handlers) {
    const q = String(shell.symbol.value || "").trim().toUpperCase();
    const band = shell.band.value;
    const weeklyOn = shell.weekly.checked;
    const matches = mapData.plottedPoints
      .filter((point) => {
        const symbol = String(point.row.symbol || "");
        const passSymbol = !q || symbol.toUpperCase().indexOf(q) >= 0;
        const passBand = band === "all" || (band === "below" && point.daily < -0.5) ||
          (band === "near" && point.daily >= -0.5 && point.daily <= 1) ||
          (band === "above" && point.daily > 1);
        const passWeekly = !weeklyOn || (point.weekly >= 0 && point.weekly <= 4);
        return passSymbol && passBand && passWeekly;
      })
      .sort((a, b) => String(a.row.symbol || "").localeCompare(String(b.row.symbol || "")));
    shell.count.textContent = `${matches.length} ${matches.length === 1 ? "match" : "matches"}`;
    shell.mapped.textContent = `Matches in ${nStocks(mapData.plotted)} with both price measures.`;
    shell.notEvaluated.textContent = `${mapData.notPlotted} not evaluated`;
    shell.empty.hidden = matches.length !== 0;
    shell.rows.replaceChildren();
    matches.forEach((point) => {
      const row = point.row;
      const tr = document.createElement("tr");
      const nameCell = document.createElement("td");
      const name = make("button", "lab-ipo-screen-name", String(row.symbol || "Unknown symbol"));
      name.type = "button";
      name.addEventListener("click", () => { if (handlers && handlers.onOpen) handlers.onOpen(row); });
      nameCell.appendChild(name);
      tr.appendChild(nameCell);
      [point.daily.toFixed(3), point.weekly.toFixed(3),
        row.identityState === "verified" ? "Verified" : row.identityState === "provisional" ? "Provisional" : "Unknown",
        row.plan && row.plan.status && row.plan.status !== "unavailable" ? String(row.plan.status) : "Unavailable"].forEach((value) => {
        const td = document.createElement("td");
        td.textContent = String(value);
        tr.appendChild(td);
      });
      const readCell = document.createElement("td");
      const read = make("button", "lab-ipo-screen-map", "Map →");
      read.type = "button";
      read.setAttribute("aria-label", `Show ${row.symbol} on the position map`);
      read.addEventListener("click", () => { if (handlers && handlers.onMap) handlers.onMap(row); });
      readCell.appendChild(read);
      tr.appendChild(readCell);
      tr.classList.toggle("is-selected", String(row.symbol) === String(selectedSymbol));
      shell.rows.appendChild(tr);
    });
    const needed = window.SATMapsNeeded;
    shell.needed.replaceChildren();
    if (needed && typeof needed.dataNeeded === "function" && mapData.notPlotted > 0) {
      const dailyMissing = mapData.points.some((point) => point.daily === null);
      const weeklyMissing = mapData.points.some((point) => point.weekly === null);
      const graphic = needed.dataNeeded({
        title: `${mapData.notPlotted} ${mapData.notPlotted === 1 ? "name" : "names"} not evaluated`,
        inputs: [
          { name: "Cohort identity list", state: "present", why: `${filtered.length} names in the saved cohort` },
          { name: "Daily position measure", state: dailyMissing ? "missing" : "present", why: dailyMissing ? "Absent for one or more names" : "Present for every name", unlock: "saved daily bars" },
          { name: "Weekly position measure", state: weeklyMissing ? "missing" : "present", why: weeklyMissing ? "Absent for one or more names" : "Present for every name", unlock: "completed weekly bars" },
        ],
        ghost: "table",
        footer: `${mapData.notPlotted} not evaluated`,
        note: "Not evaluated is not a zero-match result.",
      });
      if (graphic) shell.needed.appendChild(graphic);
    }
  }

  function appendIpoCandleChart(parent, row) {
    const history = row && row.positionMap && Array.isArray(row.positionMap.history) ? row.positionMap.history : [];
    const chart = make("div", "lab-ipo-candle-chart");
    chart.appendChild(ipoHeading("Dated daily candles", "Source open, high, low, close; invalid bars are omitted, never filled."));
    if (!history.length) {
      chart.appendChild(make("p", "lab-unk", "No dated daily candles are available for this name."));
      parent.appendChild(chart);
      return;
    }
    const valid = [];
    history.forEach((bar, index) => {
      if (!bar || typeof bar !== "object") return;
      const values = [bar.o, bar.h, bar.l, bar.c];
      const validDate = /^\d{4}-\d{2}-\d{2}$/.test(String(bar.date || "")) && Number.isFinite(Date.parse(`${bar.date}T00:00:00Z`));
      const validValues = values.every(value => finite(value) && Number(value) > 0);
      const consistent = validValues && Number(bar.h) >= Math.max(Number(bar.o), Number(bar.c), Number(bar.l)) && Number(bar.l) <= Math.min(Number(bar.o), Number(bar.c), Number(bar.h));
      if (validDate && consistent) valid.push({ bar, index });
    });
    const omitted = history.length - valid.length;
    if (omitted) chart.appendChild(make("p", "lab-unk", `${omitted} source bar(s) omitted: date or positive OHLC values are missing or inconsistent. No candle is drawn for them.`));
    if (!valid.length) {
      chart.appendChild(make("p", "lab-unk", "Chart unavailable: no valid dated OHLC bar remains."));
      parent.appendChild(chart);
      return;
    }
    const width = 720, height = 220, pad = 26;
    const lows = valid.map(({ bar }) => Number(bar.l));
    const highs = valid.map(({ bar }) => Number(bar.h));
    const low = Math.min(...lows), high = Math.max(...highs), span = high - low || 1;
    const yAt = (price) => height - pad - ((Number(price) - low) / span) * (height - pad * 2);
    const step = (width - pad * 2) / history.length, candleWidth = Math.max(3, Math.min(12, step * 0.55));
    const svg = document.createElementNS(NS, "svg"); svg.setAttribute("class", "lab-ipo-candle-svg"); svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    valid.forEach(({ bar, index }) => {
      const x = pad + step * index + step / 2;
      const wick = document.createElementNS(NS, "line"); wick.setAttribute("x1", x); wick.setAttribute("x2", x); wick.setAttribute("y1", yAt(bar.h)); wick.setAttribute("y2", yAt(bar.l)); wick.setAttribute("class", "lab-ipo-wick"); svg.appendChild(wick);
      const open = Number(bar.o), close = Number(bar.c), top = Math.min(yAt(open), yAt(close));
      const body = document.createElementNS(NS, "rect"); body.setAttribute("x", x - candleWidth / 2); body.setAttribute("y", top); body.setAttribute("width", candleWidth);
      body.setAttribute("height", Math.max(1, Math.abs(yAt(open) - yAt(close)))); body.setAttribute("class", close >= open ? "lab-ipo-candle-up" : "lab-ipo-candle-down");
      body.setAttribute("aria-label", `${bar.date}: open ${open}, high ${bar.h}, low ${bar.l}, close ${close}`);
      const tip = document.createElementNS(NS, "title"); tip.textContent = `${bar.date}: O ${open} · H ${bar.h} · L ${bar.l} · C ${close}`; body.appendChild(tip); svg.appendChild(body);
    });
    chart.append(svg, make("p", "lab-cap", `${history[0].date} to ${history[history.length - 1].date} · ${valid.length} valid dated session(s) · ${omitted} omitted.`));
    parent.appendChild(chart);
  }

  function renderIpoResearch(page, radar, identity) {
    const model = buildIpoLabModel(radar, identity);
    const section = make("section", "lab-ipo");
    section.id = "lab-v1-artboard-ipo";
    section.dataset.labArtboard = "ipo";
    section.appendChild(make("div", "lab-cap", "IPO RESEARCH · DESCRIPTION ONLY"));
    section.appendChild(make("h2", "", "IPO listings and reported setup status"));
    section.appendChild(make("p", "lab-cap", `Saved radar session ${model.session || "unavailable"} · listing window ${model.windowSessions === null ? "unavailable" : model.windowSessions + " sessions"}. This is not a tested strategy or recommendation.`));

    // Computed source banner (preview 22a): the stale flag and the provisional
    // identity count come from the payload — never from constants.
    const banner = make("div", "lab-banner lab-ipo-banner");
    banner.appendChild(make("span", "arrow", "\u25bc"));
    const bannerText = make("span", "", "");
    banner.appendChild(bannerText);
    section.appendChild(banner);

    // View tabs (preview 22a–22d) + the IPO/EP family switch (preview sm-seg).
    const views = make("div", "lab-ipo-views");
    const tabList = make("div", "lab-ipo-tabs");
    tabList.setAttribute("role", "tablist");
    tabList.setAttribute("aria-label", "IPO Lab views");
    const tabDefs = [["overview", "01 · Overview"], ["map", "02 · Position map"], ["detail", "03 · Stock detail"], ["screener", "04 · Screener"]];
    const tabButtons = {};
    const panels = {};
    tabDefs.forEach(([name, label]) => {
      const button = make("button", "lab-ipo-tab", label);
      button.type = "button";
      button.id = `lab-ipo-tab-${name}`;
      button.setAttribute("role", "tab");
      button.setAttribute("aria-controls", `lab-ipo-${name}`);
      button.setAttribute("aria-selected", "false");
      button.tabIndex = -1;
      button.addEventListener("click", () => activateTab(name));
      tabList.appendChild(button);
      tabButtons[name] = button;
    });
    views.appendChild(tabList);
    views.appendChild(make("span", "lab-ipo-fam", "Lab family"));
    const family = make("nav", "lab-ipo-seg lab-ipo-family");
    family.setAttribute("aria-label", "Lab families");
    const ipoSeg = make("span", "lab-ipo-seg-item is-current", "IPO");
    ipoSeg.setAttribute("aria-current", "page");
    const epSeg = make("button", "lab-ipo-seg-item", "EP");
    epSeg.type = "button";
    epSeg.setAttribute("aria-label", "Open the EP Lab events section");
    epSeg.addEventListener("click", () => {
      const target = document.getElementById("lab-v1-artboard-ep");
      if (!target) return;
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      const focusable = target.querySelector("button, select, input, a");
      if (focusable) focusable.focus();
    });
    family.append(ipoSeg, epSeg);
    views.appendChild(family);
    section.appendChild(views);

    const controls = make("div", "lab-card lab-ipo-controls");
    const makeSelect = (id, label, values) => {
      const wrap = make("label", "", label + " ");
      const select = make("select", ""); select.id = id;
      values.forEach(([value, text]) => { const option = make("option", "", text); option.value = value; select.appendChild(option); });
      wrap.appendChild(select); controls.appendChild(wrap); return select;
    };
    const origin = makeSelect("lab-ipo-origin-filter", "Listing segment", [["all", "All"], ["mainboard", "Mainboard"], ["sme", "SME"], ["unknown", "Unavailable"]]);
    const identityFilter = makeSelect("lab-ipo-identity-filter", "Identity", [["all", "All"], ["verified", "Verified"], ["unknown", "Unknown / not verified"]]);
    const queryLabel = make("label", "", "Find a name ");
    const query = make("input", ""); query.id = "lab-ipo-query"; query.type = "search"; queryLabel.appendChild(query); controls.appendChild(queryLabel);
    const lifecycle = make("div", "lab-ipo-definitions");
    lifecycle.appendChild(ipoHeading("Setup lifecycle filters", "ipo-descriptive-v1.0 · research only"));
    const ageFilter = makeSelect("lab-ipo-age-filter", "Base age at formation", [["all", "All"], ["fresh_base", "Fresh base · 0–15 sessions"], ["later_base", "Later base · over 15 sessions"], ["unknown", "Unknown / unavailable"]]);
    const eventFilter = makeSelect("lab-ipo-event-filter", "Latest observed event", [["all", "All"], ["waiting_no_break", "Waiting · no break"], ["break_observed", "Break observed"], ["retest_observed", "Retest observed"], ["failed_break", "Failed break"], ["reclaim_observed", "Reclaim observed"], ["unavailable", "Unavailable"], ["no_base", "No base observed"]]);
    const contextFilter = makeSelect("lab-ipo-context-filter", "Issue price data", [["all", "All"], ["known", "Known"], ["unavailable", "Unavailable"]]);
    lifecycle.appendChild(make("p", "lab-cap", "A base candidate uses the existing IPO radar Base watch and freezes its pivot and stop at formation. Break, retest, failure, and reclaim are later close/low observations, not fills. Listing age needs verified session history; unknown ages stay unavailable. No outcome test was run."));
    controls.appendChild(lifecycle); section.appendChild(controls);
    // ── panel shells (one per preview screen) ────────────────────────────────
    const panelOverview = make("section", "lab-ipo-page lab-ipo-overview");
    panelOverview.id = "lab-ipo-overview";
    panelOverview.setAttribute("role", "tabpanel");
    panelOverview.setAttribute("aria-labelledby", "lab-ipo-tab-overview");
    const panelMap = make("section", "lab-ipo-page");
    panelMap.id = "lab-ipo-map";
    panelMap.setAttribute("role", "tabpanel");
    panelMap.setAttribute("aria-labelledby", "lab-ipo-tab-map");
    const panelDetail = make("section", "lab-ipo-page");
    panelDetail.id = "lab-ipo-detail";
    panelDetail.setAttribute("role", "tabpanel");
    panelDetail.setAttribute("aria-labelledby", "lab-ipo-tab-detail");
    const panelScreener = make("section", "lab-ipo-page");
    panelScreener.id = "lab-ipo-screener";
    panelScreener.setAttribute("role", "tabpanel");
    panelScreener.setAttribute("aria-labelledby", "lab-ipo-tab-screener");
    panels.overview = panelOverview;
    panels.map = panelMap;
    panels.detail = panelDetail;
    panels.screener = panelScreener;

    // Overview: ladder + state bars + the card board (the accessible list).
    const ovLadder = make("div", "lab-ladder");
    const board = make("div", "lab-board lab-ipo-board");
    board.setAttribute("aria-label", "Saved IPO stocks grouped by price position");
    const boardCaption = make("p", "lab-cap lab-ipo-board-caption", "");
    panelOverview.append(ovLadder, board, boardCaption);

    // Position map: rail (left, preview) + scatter results (right).
    const map = make("div", "lab-card lab-ipo-map");
    map.appendChild(ipoHeading("Daily and weekly position map", "Same names as the filters, map, cards, table, and detail."));
    map.appendChild(make("p", "lab-cap", "What you see: one dot for each name with both measures. Daily range: −0.5 to +1 ATR; weekly range: 0 to +4 ATR. Boundaries count. These ranges describe price position, not entry rules. What is missing: if either measure is unavailable, the name is not plotted. The source has observed sessions only. Exchange-calendar coverage and corporate-action adjustment are not confirmed."));
    const measurement = make("details", "lab-ipo-measurement");
    measurement.appendChild(make("summary", "", "How this is measured"));
    measurement.appendChild(make("p", "lab-cap", "Daily position: (latest daily close − 21-session exponential moving average (EMA21)) ÷ 14-session Wilder average true range (ATR14), seeded with the first source close. Weekly position: (last completed Monday–Sunday close − 10-completed-week simple moving average (SMA10)) ÷ weekly Wilder ATR14. Weekly bars use observed sessions only."));
    map.appendChild(measurement);
    const mapCounts = make("div", "lab-ipo-counts");
    map.appendChild(mapCounts);
    const mapGrid = make("div", "lab-ipo-map-grid");
    const mapRail = make("aside", "lab-ipo-rail");
    mapRail.appendChild(make("h2", "", "By price position"));
    const railStates = make("div", "lab-ipo-states");
    const railSelected = make("div", "lab-ipo-rail-selected");
    const railName = make("h3", "", "No name selected");
    const railDistances = make("p", "", "");
    const railHint = make("p", "sub", "Select another dot or table row to compare.");
    const railOpen = make("button", "sm-btn sm-btn--secondary lab-ipo-open-detail", "Open detail →");
    railOpen.type = "button";
    railSelected.append(railName, railDistances, railHint, railOpen);
    const railNote = make("div", "lab-ipo-rail-note");
    mapRail.append(railStates, railSelected, railNote);
    const mapRes = make("div", "lab-ipo-map-res");
    const mapTools = make("div", "lab-ipo-map-tools");
    const mapToolsHead = make("div", "");
    mapToolsHead.appendChild(make("h2", "", "Where is each stock?"));
    mapToolsHead.appendChild(make("p", "sub", "Select a dot, or use the arrow keys, to read its distances. Green region = the saved position range, not a buy signal."));
    const mapViewSeg = make("div", "lab-ipo-seg");
    mapViewSeg.setAttribute("role", "group");
    mapViewSeg.setAttribute("aria-label", "Map view");
    const viewScatter = make("button", "lab-ipo-seg-item is-selected", "Scatter");
    viewScatter.type = "button";
    viewScatter.id = "lab-ipo-view-scatter";
    viewScatter.setAttribute("aria-pressed", "true");
    const viewList = make("button", "lab-ipo-seg-item", "List");
    viewList.type = "button";
    viewList.id = "lab-ipo-view-list";
    viewList.setAttribute("aria-pressed", "false");
    mapViewSeg.append(viewScatter, viewList);
    mapTools.append(mapToolsHead, mapViewSeg);
    const scatterWrap = make("div", "lab-ipo-scatter-wrap");
    const plotHost = make("div", "lab-ipo-plot");
    const tray = make("aside", "lab-ipo-tray");
    tray.setAttribute("aria-label", "Stocks not on the map");
    scatterWrap.append(plotHost, tray);
    const mapList = make("div", "lab-board lab-ipo-map-list");
    mapList.hidden = true;
    mapList.setAttribute("aria-label", "Mapped stocks by state");
    const mapTableDetails = make("details", "lab-ipo-map-table");
    const mapTableSummary = make("summary", "", "Read all map values");
    mapTableDetails.appendChild(mapTableSummary);
    const table = document.createElement("table");
    table.className = "lab-ipo-name-table";
    table.innerHTML = "<thead><tr><th scope=\"col\">Name</th><th scope=\"col\">Segment</th><th scope=\"col\">Listed</th><th scope=\"col\">Identity</th><th scope=\"col\">Source status</th></tr></thead><tbody></tbody>";
    mapTableDetails.appendChild(table);
    mapRes.append(mapTools, scatterWrap, mapList, mapTableDetails);
    mapGrid.append(mapRail, mapRes);
    map.appendChild(mapGrid);
    panelMap.appendChild(map);

    // Stock detail: weekly-context rail (left) + the selected-name card.
    const detailGrid = make("div", "lab-ipo-detail-grid");
    const detailRail = make("aside", "lab-ipo-rail lab-ipo-detail-rail");
    const detail = make("div", "lab-card lab-ipo-detail");
    detail.setAttribute("aria-live", "polite");
    detail.appendChild(ipoHeading("Selected name", "Same cohort as filters, map, cards, and table."));
    detailGrid.append(detailRail, detail);
    panelDetail.appendChild(detailGrid);

    // Screener: filter rail (left) + results card (preview 22d).
    const screenGrid = make("div", "lab-ipo-screener-grid");
    const screenFilters = make("aside", "lab-ipo-rail lab-ipo-screener-filters");
    screenFilters.appendChild(make("h3", "", "Filters"));
    const screenSymbolLabel = make("label", "", "Stock symbol");
    screenSymbolLabel.setAttribute("for", "lab-ipo-screen-symbol");
    const screenSymbol = make("input", "");
    screenSymbol.id = "lab-ipo-screen-symbol";
    screenSymbol.type = "search";
    screenSymbol.setAttribute("placeholder", "Search saved symbols");
    screenSymbol.setAttribute("autocomplete", "off");
    screenFilters.append(screenSymbolLabel, screenSymbol);
    const screenBandLabel = make("label", "", "Daily price position · ATR");
    screenBandLabel.setAttribute("for", "lab-ipo-screen-band");
    const screenBand = make("select", "");
    screenBand.id = "lab-ipo-screen-band";
    [["all", "All positions"], ["below", "Below · under −0.5"], ["near", "Near · −0.5 to +1"], ["above", "Above · over +1"]].forEach(([value, text]) => {
      const option = make("option", "", text);
      option.value = value;
      screenBand.appendChild(option);
    });
    screenBand.value = "near";
    screenFilters.append(screenBandLabel, screenBand);
    const screenWeeklyLabel = make("label", "lab-ipo-screen-check", "");
    const screenWeekly = make("input", "");
    screenWeekly.id = "lab-ipo-screen-weekly";
    screenWeekly.type = "checkbox";
    screenWeekly.checked = true;
    screenWeeklyLabel.append(screenWeekly, document.createTextNode(" Weekly distance from 0 to +4 ATR"));
    screenFilters.appendChild(screenWeeklyLabel);
    const screenReset = make("button", "sm-btn sm-btn--secondary", "Reset filters");
    screenReset.type = "button";
    screenReset.id = "lab-ipo-screen-reset";
    screenFilters.appendChild(screenReset);
    screenFilters.appendChild(make("p", "sub", "All selected rules must pass. Boundaries use full-precision values. The table shows rounded values."));
    screenFilters.appendChild(make("p", "sub", "These are SatMaps position filters on the saved session — not an imported external rule set and not a buy signal."));
    const screenResults = make("div", "lab-card lab-ipo-screen-results");
    screenResults.appendChild(ipoHeading("Matching stocks", "All selected rules must pass"));
    const screenSummary = make("div", "lab-ipo-screen-summary");
    const screenCount = make("b", "", "");
    screenCount.setAttribute("aria-live", "polite");
    const screenMapped = make("p", "sub", "");
    const screenNotEvaluated = make("b", "", "");
    const screenNotEvaluatedNote = make("p", "sub", "One or both price measures are missing.");
    screenSummary.append(screenCount, screenMapped, screenNotEvaluated, screenNotEvaluatedNote);
    screenResults.appendChild(screenSummary);
    const screenTableWrap = make("div", "lab-ipo-screen-tablewrap");
    const screenTable = document.createElement("table");
    screenTable.className = "lab-ipo-name-table lab-ipo-screen-table";
    screenTable.innerHTML = "<thead><tr><th scope=\"col\">Stock</th><th scope=\"col\">Daily · ATR</th><th scope=\"col\">Weekly · ATR</th><th scope=\"col\">Identity</th><th scope=\"col\">Plan</th><th scope=\"col\">Read</th></tr></thead><tbody></tbody>";
    const screenRows = screenTable.querySelector("tbody");
    screenTableWrap.appendChild(screenTable);
    const screenEmpty = make("p", "lab-ipo-screen-empty", "No stocks match these filters. Change or reset the filters.");
    screenEmpty.hidden = true;
    const screenNeeded = make("div", "lab-ipo-screen-needed");
    screenResults.append(screenTableWrap, screenEmpty, screenNeeded);
    screenResults.appendChild(make("h3", "", "What does a match mean?"));
    screenResults.appendChild(make("p", "sub", "A match passes these price-position rules on the saved date. It does not prove a valid entry or a tested return. Listing identities remain provisional."));
    screenGrid.append(screenFilters, screenResults);
    panelScreener.appendChild(screenGrid);

    section.append(panelOverview, panelMap, panelDetail, panelScreener);

    const screenerShell = { symbol: screenSymbol, band: screenBand, weekly: screenWeekly, count: screenCount, mapped: screenMapped, notEvaluated: screenNotEvaluated, empty: screenEmpty, rows: screenRows, needed: screenNeeded };

    // ── tab switching (preview behavior: one panel at a time) ────────────────
    let activeTab = null;
    const activateTab = (name) => {
      if (!panels[name]) return;
      activeTab = name;
      tabDefs.forEach(([key]) => {
        const on = key === name;
        tabButtons[key].setAttribute("aria-selected", on ? "true" : "false");
        tabButtons[key].tabIndex = on ? 0 : -1;
        panels[key].hidden = !on;
      });
      section.dataset.ipoActiveTab = name;
    };
    tabList.addEventListener("keydown", (event) => {
      const keys = tabDefs.map(([key]) => key);
      let index = keys.indexOf(activeTab);
      if (event.key === "ArrowRight") index = (index + 1) % keys.length;
      else if (event.key === "ArrowLeft") index = (index + keys.length - 1) % keys.length;
      else if (event.key === "Home") index = 0;
      else if (event.key === "End") index = keys.length - 1;
      else return;
      event.preventDefault();
      activateTab(keys[index]);
      tabButtons[keys[index]].focus();
    });

    // Map view toggle (preview Scatter/List): Scatter is the default; List is
    // the accessible card alternative.
    let mapView = "scatter";
    const setMapView = (view) => {
      mapView = view;
      scatterWrap.hidden = view !== "scatter";
      mapList.hidden = view !== "list";
      [[viewScatter, view === "scatter"], [viewList, view === "list"]].forEach(([button, on]) => {
        button.classList.toggle("is-selected", on);
        button.setAttribute("aria-pressed", on ? "true" : "false");
      });
    };
    viewScatter.addEventListener("click", () => setMapView("scatter"));
    viewList.addEventListener("click", () => setMapView("list"));

    let selectedSymbol = null;
    let mapSelection = () => {};
    const updateRailSelected = (row, point) => {
      if (!row) {
        railName.textContent = "No name selected";
        railDistances.textContent = "No names match the current filters.";
        railOpen.textContent = "Open detail →";
        railOpen.disabled = true;
        return;
      }
      railName.textContent = String(row.symbol || "Unknown symbol");
      railDistances.textContent = point
        ? `Daily ${ipoSigned(point.daily)} ATR · Weekly ${ipoSigned(point.weekly)} ATR`
        : "Not on the map: one or both price measures are missing.";
      railOpen.textContent = `Open ${row.symbol} detail →`;
      railOpen.disabled = false;
    };
    railOpen.addEventListener("click", () => {
      const row = currentFiltered.find((item) => item.symbol === selectedSymbol) || null;
      if (row) showDetail(row, currentFiltered.length);
      activateTab("detail");
    });

    // ── per-panel renderers ─────────────────────────────────────────────────
    const renderOverview = (filtered, mapData) => {
      const total = filtered.length;
      const provisional = filtered.filter((row) => row.identityState !== "verified").length;
      const windowSessions = model.windowSessions;
      ovLadder.replaceChildren();
      const lad = (name, count, width, color, sub, empty) => {
        const cell = make("div", "lad");
        cell.appendChild(make("div", "nm", name));
        cell.appendChild(make("div", "ct" + (count === 0 ? " zero" : ""), String(count)));
        const fun = make("div", "fun" + (empty ? " is-empty" : ""));
        if (!empty) {
          const fill = make("i", "");
          fill.style.width = width + "%";
          fill.style.background = color;
          fun.appendChild(fill);
        }
        cell.appendChild(fun);
        cell.appendChild(make("div", "sub", sub));
        return cell;
      };
      ovLadder.appendChild(lad("Saved cohort", total, 100, "var(--warn)", `${provisional} ${provisional === 1 ? "identity is provisional" : "identities are provisional"}`, false));
      ovLadder.appendChild(lad("On the map", mapData.plotted, total ? (mapData.plotted / total) * 100 : 0, "var(--blue)", `${mapData.plotted} of ${total} · both measures`, false));
      ovLadder.appendChild(lad("Not on the map", mapData.notPlotted, total ? (mapData.notPlotted / total) * 100 : 0, "var(--ink-muted)", `${mapData.notPlotted} of ${total} · measure missing`, false));
      ovLadder.appendChild(lad("Discovery window", windowSessions === null ? 0 : windowSessions, 0, "var(--ink-muted)", windowSessions === null ? "source window unavailable · separate count" : `${windowSessions}-session window · separate count`, true));
      const statesCell = make("div", "lad-states");
      statesCell.appendChild(make("div", "lab-cap", `Saved stock states · ${nStocks(mapData.plotted)} measured · not trade verdicts`));
      const ovStates = make("div", "lab-ipo-ov-states");
      const mini = make("button", "lab-ipo-ov-mini");
      mini.type = "button";
      mini.setAttribute("aria-label", "Position map miniature; open the full position map");
      mini.appendChild(buildIpoMiniScatter(mapData));
      mini.addEventListener("click", () => activateTab("map"));
      const bars = make("div", "lab-ipo-ov-bars");
      bars.setAttribute("role", "list");
      bars.setAttribute("aria-label", "Stocks per saved state");
      const maxCount = Math.max(1, ...IPO_MAP_STATES.map((state) => mapData.counts[state.key]));
      IPO_MAP_STATES.forEach((state) => {
        const row = make("div", "lab-ipo-ov-row" + (mapData.counts[state.key] ? "" : " is-zero"));
        row.setAttribute("role", "listitem");
        const track = make("div", "lab-ipo-ov-track");
        const fill = make("i", "");
        fill.style.width = (mapData.counts[state.key] / maxCount) * 100 + "%";
        track.appendChild(fill);
        row.append(make("span", "", state.short), track, make("b", "", String(mapData.counts[state.key])));
        bars.appendChild(row);
      });
      ovStates.append(mini, bars);
      statesCell.appendChild(ovStates);
      ovLadder.appendChild(statesCell);

      board.replaceChildren();
      const cardFor = (point) => {
        const row = point.row;
        const status = row.pattern && row.pattern.state || (row.lifecycleDisposition === "no_base_observed" ? "No Base watch observed" : row.stage || "Status unavailable");
        const card = make("button", "qc lab-ipo-event-card" + (point.plotted && point.state.key === IPO_NEAR_STATE_KEY ? " st-keep" : " st-queued") + (String(row.symbol) === String(selectedSymbol) ? " is-sel" : ""));
        card.type = "button";
        card.setAttribute("title", `${row.symbol} · ${status} · ${row.listed || "listing date unavailable"}`);
        const top = make("div", "t");
        top.appendChild(make("b", "", String(row.symbol || "Unknown symbol")));
        card.appendChild(top);
        card.appendChild(make("div", "i", point.plotted ? `D ${point.daily.toFixed(3)} / W ${point.weekly.toFixed(3)} ATR` : "One or both measures are missing"));
        card.addEventListener("click", () => {
          showDetail(row, currentFiltered.length);
          if (point.plotted) {
            activateTab("map");
            setMapView("scatter");
            const dot = mapDotOf.get(String(row.symbol));
            if (dot) dot.focus();
          }
        });
        return card;
      };
      IPO_MAP_STATES.forEach((state) => {
        const count = mapData.counts[state.key];
        if (!count) return;
        const group = make("div", "qg");
        const heading = make("div", "qg-h");
        heading.append(make("span", "", state.long), make("span", "", String(count)));
        group.appendChild(heading);
        mapData.plottedPoints.filter((point) => point.state.key === state.key)
          .sort((a, b) => String(a.row.symbol || "").localeCompare(String(b.row.symbol || "")))
          .forEach((point) => group.appendChild(cardFor(point)));
        board.appendChild(group);
      });
      const missingPoints = mapData.points.filter((point) => !point.plotted);
      if (missingPoints.length) {
        const group = make("div", "qg");
        const heading = make("div", "qg-h");
        heading.append(make("span", "", "Not on this map"), make("span", "", String(missingPoints.length)));
        group.appendChild(heading);
        missingPoints.slice().sort((a, b) => String(a.row.symbol || "").localeCompare(String(b.row.symbol || "")))
          .forEach((point) => group.appendChild(cardFor(point)));
        board.appendChild(group);
      }
      /* This was ONE 51-word paragraph of method prose as the map's primary caption,
       sitting above the scatter the reader came for. Split by function: the counts
       stay as a scannable status line, the reading instruction stays one short
       sentence, and the three standing caveats move into a labelled disclosure.
       Nothing is dropped - "no accepted plan or outcome study", "unknown history is
       not the same as no base" and the unit note are all preserved verbatim. */
boardCaption.textContent = `${nStocks(mapData.plotted)} mapped · ${mapData.notPlotted} not evaluated (a measure is missing). Select a name to read it on the map.`;
boardCaption.appendChild((() => {
        const b = make("button", "lab-cap-how");
        b.type = "button";
        b.setAttribute("aria-expanded", "false");
        b.setAttribute("aria-controls", "ipo-map-caveats");
        b.textContent = "What this map does not show";
        const d = make("div", "lab-cap-detail");
        d.id = "ipo-map-caveats";
        d.hidden = true;
        d.textContent = "Card values: daily / weekly distance, in ATR. No accepted trade plan or outcome study is present. Unknown setup history does not mean \"no base\".";
        b.addEventListener("click", () => {
          const open = d.hidden;
          d.hidden = !open;
          b.setAttribute("aria-expanded", String(open));
          b.textContent = open ? "Hide what this map does not show" : "What this map does not show";
        });
        const wrap = make("div", "lab-cap-wrap");
        wrap.appendChild(b);
        wrap.appendChild(d);
        return wrap;
      })());
      if (windowSessions !== null) {
        boardCaption.appendChild(make("span", "lab-cap-sub", ` The ${windowSessions}-name discovery window is a separate count.`));
      }
    };

    const mapDotOf = new Map();
    let scatterApi = null;
    const renderMapPanel = (filtered, mapData) => {
      // rail state list + note (computed counts)
      railStates.replaceChildren();
      IPO_MAP_STATES.forEach((state) => {
        const row = make("div", "lab-ipo-state" + (state.key === IPO_NEAR_STATE_KEY ? " is-active" : ""));
        const left = make("span", "lab-ipo-state-l");
        const swatch = make("i", "lab-ipo-state-sw");
        swatch.style.background = state.tint;
        left.append(swatch, state.long);
        row.append(left, make("b", "", String(mapData.counts[state.key])));
        railStates.appendChild(row);
      });
      railNote.replaceChildren(
        make("h3", "", `Not on this map · ${mapData.notPlotted}`),
        make("p", "sub", "One or both measures are missing. They sit in the hatched tray, count only, and are not in the seven states."),
      );
      // scatter (rebuilt from the current cohort)
      plotHost.replaceChildren();
      mapDotOf.clear();
      scatterApi = null;
      if (mapData.plotted) {
        scatterApi = appendIpoScatter(plotHost, mapData, {
          hatchId: "full",
          onActivate: (row) => showDetail(row, filtered.length),
          onSelection: (point) => { if (point) updateRailSelected(point.row, point); },
        });
        scatterApi.dotOf.forEach((dot, symbol) => mapDotOf.set(symbol, dot));
      } else {
        plotHost.appendChild(make("p", "lab-unk", "No names have both daily and weekly measures available for the current filters."));
      }
      renderIpoTray(tray, mapData, filtered.length);
      // list view (mapped names by state, preview map List)
      mapList.replaceChildren();
      IPO_MAP_STATES.forEach((state) => {
        const count = mapData.counts[state.key];
        if (!count) return;
        const group = make("div", "qg");
        const heading = make("div", "qg-h");
        heading.append(make("span", "", state.long), make("span", "", String(count)));
        group.appendChild(heading);
        mapData.plottedPoints.filter((point) => point.state.key === state.key)
          .sort((a, b) => String(a.row.symbol || "").localeCompare(String(b.row.symbol || "")))
          .forEach((point) => {
            const card = make("button", "qc lab-ipo-list-card", "");
            card.type = "button";
            const top = make("div", "t");
            top.appendChild(make("b", "", String(point.row.symbol || "")));
            card.appendChild(top);
            card.appendChild(make("div", "i", `D ${point.daily.toFixed(3)} / W ${point.weekly.toFixed(3)} ATR`));
            card.addEventListener("click", () => {
              setMapView("scatter");
              showDetail(point.row, filtered.length);
              const dot = mapDotOf.get(String(point.row.symbol));
              if (dot) dot.focus();
            });
            group.appendChild(card);
          });
        mapList.appendChild(group);
      });
      mapTableSummary.textContent = `Read all ${mapData.plotted} map values`;
      const tbody = table.querySelector("tbody");
      tbody.replaceChildren();
      filtered.forEach((row) => {
        const symbol = String(row.symbol || "Unknown symbol");
        const status = row.pattern && row.pattern.state || (row.lifecycleDisposition === "no_base_observed" ? "No Base watch observed" : row.stage || "Status unavailable");
        const tr = document.createElement("tr");
        const nameCell = document.createElement("td");
        const select = make("button", "lab-ipo-select", symbol);
        select.type = "button";
        select.addEventListener("click", () => showDetail(row, filtered.length));
        nameCell.appendChild(select);
        tr.appendChild(nameCell);
        [row.origin || "Unavailable", row.listed || "Unavailable", row.identityState || "Unknown", status].forEach((value) => {
          const td = document.createElement("td");
          td.textContent = String(value);
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
      setMapView(mapView);
      return (symbol) => {
        const point = scatterApi ? scatterApi.select(symbol) : null;
        if (!point) {
          if (scatterApi) {
            mapDotOf.forEach((item) => { item.classList.remove("is-selected"); item.setAttribute("aria-pressed", "false"); item.setAttribute("tabindex", "-1"); });
            const anyDot = [...mapDotOf.values()][0] || null;
            if (anyDot && ![...mapDotOf.values()].some((item) => item.getAttribute("tabindex") === "0")) anyDot.setAttribute("tabindex", "0");
          }
          const readout = plotHost.querySelector(".lab-ipo-point-readout");
          if (readout) readout.textContent = `${symbol} is not on the map: one or both price measures are missing.`;
        }
        const row = filtered.find((item) => String(item.symbol) === String(symbol)) || null;
        updateRailSelected(row, point);
      };
    };

    const renderScreener = (filtered, mapData) => {
      renderIpoScreenerResults(screenerShell, filtered, mapData, selectedSymbol, {
        onOpen: (row) => { showDetail(row, filtered.length); activateTab("detail"); },
        onMap: (row) => {
          showDetail(row, filtered.length);
          activateTab("map");
          setMapView("scatter");
          const dot = mapDotOf.get(String(row.symbol));
          if (dot) dot.focus();
        },
      });
    };

    const renderBoardBanner = (filtered) => {
      const provisional = filtered.filter((row) => row.identityState !== "verified").length;
      const stale = model.source.stale === true;
      const identityPart = provisional === filtered.length
        ? `All ${filtered.length} stock ${filtered.length === 1 ? "identity is" : "identities are"} provisional.`
        : `${provisional} of ${filtered.length} stock identities are provisional.`;
      bannerText.textContent = `${stale ? "The saved listing source is stale." : "The saved listing source is not marked stale."} ${identityPart} This Lab shows price measures, not tested trade signals.`;
    };

    const showDetail = (row, cohortCount) => {
      detail.querySelectorAll(".lab-ipo-detail-body").forEach((node) => node.remove());
      const body = make("div", "lab-ipo-detail-body");
      body.appendChild(make("h3", "", row ? String(row.symbol || "Unknown symbol") : "No names match these filters"));
      body.appendChild(make("p", "lab-cap", `Names shown after filters: ${cohortCount}.`));
      if (row) {
        addKv(body, "Listing date", row.listed || "Unavailable");
        addKv(body, "Listing segment", row.origin || "Unavailable");
        addKv(body, "Identity", row.identityState || "Unknown; not verified");
        addKv(body, "Source status", row.pattern && row.pattern.state || row.stage || "Unavailable");
        const plan = row.plan && typeof row.plan === "object" ? row.plan : null;
        const planStatus = plan && plan.status ? String(plan.status) : "unavailable";
        addKv(body, "Trade plan", planStatus === "unavailable" ? "No approved IPO trade plan is available." : planStatus);
        const planSource = make("details", "lab-ipo-source-detail");
        planSource.appendChild(make("summary", "", "Source reason"));
        planSource.appendChild(make("p", "lab-cap", plan && plan.reason ? String(plan.reason) : "No source reason is recorded."));
        body.appendChild(planSource);
        const sourceReason = ipoSourceReason(row.lifecycleReason);
        if (sourceReason && sourceReason !== String(row.lifecycleReason || "")) addKv(body, "Source freshness", sourceReason);
        const position = row.positionMap || {};
        const daily = position.daily || {};
        const weekly = position.weekly || {};
        addKv(body, "Daily position", finite(daily.distanceAtr) ? `${Number(daily.distanceAtr).toFixed(3)} ATR from EMA21 (₹${fmt(daily.ema21)}; Wilder ATR14 ₹${fmt(daily.atr14)})` : daily.reason || "Unavailable; dated daily measures are not in this row.");
        addKv(body, "Weekly position", finite(weekly.distanceAtr) ? `${Number(weekly.distanceAtr).toFixed(3)} ATR from SMA10 (₹${fmt(weekly.sma10)}; Wilder ATR14 ₹${fmt(weekly.atr14)})` : weekly.reason || "Unavailable; enough dated weekly history is not in this row.");
        const pivot = row.pattern && finite(row.pattern.pivot) ? `Pivot ₹${fmt(row.pattern.pivot)}` : null;
        const stop = row.pattern && finite(row.pattern.stop) ? `stop ₹${fmt(row.pattern.stop)}` : null;
        addKv(body, "Existing radar levels", pivot || stop ? `${[pivot, stop].filter(Boolean).join(" · ")} · source: IPO radar pattern fields. These are observations, not a plan.` : "No pivot or stop level is present in this radar row.");
        addKv(body, "Target", "No IPO target level is present in this source. No target is added.");
        addKv(body, "Map definition", `${position.definitionVersion || "Definition unavailable"}. EMA21 is the 21-session exponential moving average, using the existing first-close seed. ATR14 is 14-session average true range using Wilder smoothing. Weekly SMA10 is the 10-week simple moving average. Weekly bars use observed sessions only; exchange-calendar completeness and corporate-action adjustment are not certified.`);
        const chartRows = Array.isArray(position.history) ? position.history.length : 0;
        const chartTotal = finite(position.historyTotalBars) ? Number(position.historyTotalBars) : chartRows;
        addKv(body, "Indicator history", `Daily EMA21 and ATR14 use ${finite(daily.bars) ? daily.bars : "unavailable"} dated daily source bars; the chart shows the last ${chartRows} of ${chartTotal} daily rows. Weekly SMA10 and ATR14 use ${finite(weekly.completedBars) ? weekly.completedBars : "unavailable"} completed Monday–Sunday bars. The chart window alone may not reproduce an indicator when its source-bar count is larger.`);
        const episodes = Array.isArray(row.episodes) ? row.episodes : [];
        addKv(body, "Lifecycle definition", `${model.lifecycleDefinitions.id || "ipo-descriptive-v1.0"} · ${model.lifecycleDefinitions.episodeDefinition || "ipo-base-episode-v1.0"} · descriptive research only; no fills or outcome test.`);
        const lifecycleStatus = episodes.length
          ? `${episodes.length} frozen base episode(s); latest: ${row.lifecycleState}`
          : row.lifecycleDisposition === "no_base_observed"
            ? "No canonical Base watch candidate observed."
            : sourceReason || row.lifecycleReason || "Unavailable";
        addKv(body, "Lifecycle status", lifecycleStatus);
        episodes.forEach((episode, index) => {
          addKv(body, `Base episode ${index + 1}`, `${episode.formedOn} · age ${episode.listingAgeSessionsAtFormation == null ? "unknown" : episode.listingAgeSessionsAtFormation + " sessions"} (${episode.ageBucket}) · frozen pivot ₹${fmt(episode.pivot)} · frozen stop ₹${fmt(episode.stop)} · ${episode.latestState.replaceAll("_", " ")}${episode.events.length ? " · events " + episode.events.map((event) => `${event.type} ${event.date}`).join(", ") : " · no later event observed"}`);
        });
        const ctxReview = make("div", "lab-ipo-ctx-review");
        ctxReview.appendChild(make("h4", "", "Context and data sufficiency (this name)"));
        ctxReview.appendChild(make("p", "lab-cap", "Every fact states its value, source, as-of date and status. A missing fact stays unknown; nothing is filled in."));
        const ctxList = make("ul", "lab-ipo-ctx-list");
        ipoContextItems(model, row).forEach((item) => {
          const li = make("li", "lab-ipo-ctx-item");
          li.dataset.ctxId = item.id;
          const chip = make("span", "lab-ipo-ctx-status", item.status);
          chip.dataset.status = item.status;
          li.appendChild(chip);
          li.appendChild(make("span", "lab-ipo-ctx-label", item.label));
          li.appendChild(make("span", "lab-ipo-ctx-evidence", item.evidence));
          ctxList.appendChild(li);
        });
        ctxReview.appendChild(ctxList);
        body.appendChild(ctxReview);
        const asReview = make("div", "lab-ipo-as-review");
        asReview.appendChild(make("h4", "", "Age and supply evidence (this name)"));
        asReview.appendChild(make("p", "lab-cap", "Observed facts are measured from this name's dated candles with the canonical helpers; source concepts without an admitted classifier stay Not evaluated."));
        const asData = ipoAgeSupplyItems(row);
        const appendAsGroup = (title, items) => {
          const group = make("div", "lab-ipo-as-group");
          group.appendChild(make("h5", "", title));
          const list = make("ul", "lab-ipo-as-list");
          items.forEach((item) => {
            const li = make("li", "lab-ipo-as-item");
            li.dataset.asId = item.id;
            const chip = make("span", "lab-ipo-as-status", item.status);
            chip.dataset.status = item.status;
            li.appendChild(chip);
            li.appendChild(make("span", "lab-ipo-as-label", item.label));
            li.appendChild(make("span", "lab-ipo-as-evidence", item.evidence));
            list.appendChild(li);
          });
          group.appendChild(list);
          return group;
        };
        asReview.appendChild(appendAsGroup("Observed facts (measured from dated candles)", asData.observed));
        asReview.appendChild(appendAsGroup("Interpretation and discretion — not evaluated", asData.concepts));
        body.appendChild(asReview);
        appendIpoCandleChart(body, row);
      }
      if (row) {
        appendIpoDetailReadouts(body, row);
        appendIpoPlanNeeded(body, row);
      }
      detail.appendChild(body);
      selectedSymbol = row && row.symbol || null;
      if (row) mapSelection(row.symbol);
      else updateRailSelected(null, null);
      appendIpoWeeklyContext(detailRail, row, { goMap: () => activateTab("map") });
    };

    const hasIssuePrice = (row) => finite(row.context && row.context.issuePrice) && Number(row.context.issuePrice) > 0;
    let currentFiltered = [];
    const render = () => {
      const q = query.value.trim().toUpperCase();
      const filtered = model.rows.filter((row) => {
        const originPass = origin.value === "all" || row.origin === origin.value || (origin.value === "unknown" && row.origin !== "mainboard" && row.origin !== "sme");
        const identityPass = identityFilter.value === "all" || (identityFilter.value === "verified" ? row.identityState === "verified" : row.identityState !== "verified");
        const episode = row.latestEpisode || null;
        const agePass = ageFilter.value === "all" || (ageFilter.value === "unknown" ? !episode || episode.ageBucket === "unavailable" || episode.ageBucket === "unknown" : episode && episode.ageBucket === ageFilter.value);
        const currentState = episode ? episode.latestState : (row.lifecycleState || "unavailable");
        const eventPass = eventFilter.value === "all" || (eventFilter.value === "no_base" ? row.lifecycleDisposition === "no_base_observed" : currentState === eventFilter.value);
        const contextPass = contextFilter.value === "all" || (contextFilter.value === "known" ? hasIssuePrice(row) : !hasIssuePrice(row));
        const text = `${row.symbol || ""} ${row.companyName || row.company_name || ""}`.toUpperCase();
        return originPass && identityPass && agePass && eventPass && contextPass && (!q || text.includes(q));
      });
      currentFiltered = filtered;
      const mapData = ipoMapModel(filtered);
      section.dataset.selectedCohortCount = String(filtered.length);
      section.dataset.mapCohortCount = String(filtered.length);
      section.dataset.cardCohortCount = String(filtered.length);
      section.dataset.tableCohortCount = String(filtered.length);
      section.dataset.detailCohortCount = String(filtered.length);
      section.dataset.ipoMapPlotted = String(mapData.plotted);
      section.dataset.ipoMapNotPlotted = String(mapData.notPlotted);
      section.dataset.ipoTrayCount = String(mapData.notPlotted);
      IPO_MAP_STATES.forEach((state) => {
        section.setAttribute("data-ipo-state-" + state.key.replace(/_/g, "-"), String(mapData.counts[state.key]));
      });
      const contextCountsData = {
        issuePrice: filtered.filter((row) => hasIssuePrice(row)).length,
        response: filtered.filter((row) => finite(row.context && row.context.listingResponsePct)).length,
        history: filtered.filter((row) => finite(row.context && row.context.priceHistoryBars) && Number(row.context.priceHistoryBars) > 0).length,
      };
      section.dataset.contextCohortTotal = String(filtered.length);
      section.dataset.contextIssuePriceKnown = String(contextCountsData.issuePrice);
      section.dataset.contextListingResponseKnown = String(contextCountsData.response);
      section.dataset.contextPriceHistoryAvailable = String(contextCountsData.history);
      contextCounts.replaceChildren(
        make("span", "", `Issue price known: ${contextCountsData.issuePrice} of ${filtered.length}`),
        make("span", "", `Listing response known: ${contextCountsData.response} of ${filtered.length}`),
        make("span", "", `Price history from listing: ${contextCountsData.history} of ${filtered.length}`),
        make("span", "", "Facts not admitted for any name: subscription, float and ownership, issue size and offer for sale, market/theme classification and scheduled result dates — each affected check stays UNKNOWN."),
      );
      const ageSupplyCountsData = {
        age: filtered.filter((row) => finite(row.ageSupply && row.ageSupply.age && row.ageSupply.age.sessionsTonight)).length,
        depth: filtered.filter((row) => finite(row.ageSupply && row.ageSupply.depth && row.ageSupply.depth.depthPct)).length,
        supply: filtered.filter((row) => row.ageSupply && row.ageSupply.supply && row.ageSupply.supply.rangeSeq).length,
      };
      section.dataset.ageSupplyCohortTotal = String(filtered.length);
      section.dataset.ageSupplyAgeMeasured = String(ageSupplyCountsData.age);
      section.dataset.ageSupplyDepthMeasured = String(ageSupplyCountsData.depth);
      section.dataset.ageSupplySupplyReadable = String(ageSupplyCountsData.supply);
      ageSupplyCounts.replaceChildren(
        make("span", "", `Listing age measured: ${ageSupplyCountsData.age} of ${filtered.length}`),
        make("span", "", `Base depth measured: ${ageSupplyCountsData.depth} of ${filtered.length}`),
        make("span", "", `Supply rung readable: ${ageSupplyCountsData.supply} of ${filtered.length}`),
        make("span", "", "Not evaluated for every name: the five-type assignment beyond the canonical states, right-side completion, time compression, defended lows, overlap, tails and springs, mini coils, crow bar / hook / fast flag and distorted outer bars."),
      );
      const lifecycleCounts = {
        episodes: filtered.filter((row) => row.lifecycleDisposition === "episode_evaluated").length,
        noBase: filtered.filter((row) => row.lifecycleDisposition === "no_base_observed").length,
        unavailable: filtered.filter((row) => row.lifecycleDisposition !== "episode_evaluated" && row.lifecycleDisposition !== "no_base_observed").length,
        ageUnknown: filtered.filter((row) => row.latestEpisode && row.latestEpisode.ageBucket === "unavailable").length,
      };
      if (lifecycleCounts.episodes + lifecycleCounts.noBase + lifecycleCounts.unavailable !== filtered.length) throw new Error("Lifecycle counts do not reconcile to the selected cohort.");
      section.dataset.lifecycleEpisodeCount = String(lifecycleCounts.episodes);
      section.dataset.lifecycleNoBaseCount = String(lifecycleCounts.noBase);
      section.dataset.lifecycleUnavailableCount = String(lifecycleCounts.unavailable);
      section.dataset.lifecycleDispositionTotal = String(lifecycleCounts.episodes + lifecycleCounts.noBase + lifecycleCounts.unavailable);
      mapCounts.replaceChildren(
        make("span", "", `Names shown after filters: ${filtered.length}`),
        make("span", "", `Names with a daily measure: ${filtered.filter((row) => finite(row.positionMap && row.positionMap.daily && row.positionMap.daily.distanceAtr)).length}`),
        make("span", "", `Names with a weekly measure: ${filtered.filter((row) => finite(row.positionMap && row.positionMap.weekly && row.positionMap.weekly.distanceAtr)).length}`),
        make("span", "", `Identity unknown or unverified: ${filtered.filter((row) => row.identityState !== "verified").length}`),
        make("span", "", `Lifecycle episodes evaluated: ${lifecycleCounts.episodes}`),
        make("span", "", `No Base watch observed: ${lifecycleCounts.noBase}`),
        make("span", "", `Lifecycle unavailable: ${lifecycleCounts.unavailable}`),
        make("span", "", `Episode listing age unknown: ${lifecycleCounts.ageUnknown}`),
      );
      mapCounts.appendChild(make("span", "", `Not on this map: ${mapData.notPlotted} (daily or weekly measure missing)`));
      IPO_MAP_STATES.forEach((state) => mapCounts.appendChild(make("span", "", `${state.long}: ${mapData.counts[state.key]}`)));
      renderBoardBanner(filtered);
      renderOverview(filtered, mapData);
      mapSelection = renderMapPanel(filtered, mapData);
      renderScreener(filtered, mapData);
      const selected = filtered.find((row) => row.symbol === selectedSymbol) || filtered[0] || null;
      showDetail(selected, filtered.length);
    };
    [origin, identityFilter, ageFilter, eventFilter, contextFilter].forEach((input) => input.addEventListener("change", render));
    query.addEventListener("input", render);
    [screenSymbol, screenBand, screenWeekly].forEach((input) => {
      input.addEventListener("input", () => renderScreener(currentFiltered, ipoMapModel(currentFiltered)));
      input.addEventListener("change", () => renderScreener(currentFiltered, ipoMapModel(currentFiltered)));
    });
    screenReset.addEventListener("click", () => {
      screenSymbol.value = "";
      screenBand.value = "near";
      screenWeekly.checked = true;
      renderScreener(currentFiltered, ipoMapModel(currentFiltered));
    });
    const contextCard = make("div", "lab-card lab-ipo-context");
    contextCard.appendChild(ipoHeading("Context and data sufficiency", "Manual questions (DATA_SUFFICIENCY and CONTEXT) · research only"));
    contextCard.appendChild(make("p", "lab-cap", "Each name is checked against the facts the manual needs before it reads a setup: issue price, listing response, subscription, float and ownership, issue size and offer for sale, demand, market/theme/catalyst and scheduled result dates. Every fact is either supplied with a dated source or marked unknown, and a missing fact never receives a favorable default. Counts follow the filters; every name stays in the denominator."));
    const contextCounts = make("div", "lab-ipo-context-counts"); contextCard.appendChild(contextCounts);
    const statusLegend = make("details", "lab-ipo-ctx-legend");
    statusLegend.appendChild(make("summary", "", "Status words (from the manual)"));
    const legendBox = make("ul", "lab-ipo-ctx-legend-list");
    [
      ["SATISFIED", "The fact is known and dated in an admitted source."],
      ["NOT_SATISFIED", "The fact is known to be absent: no data for it exists in the admitted sources."],
      ["PARTIAL", "Some parts are known; the missing parts are named in the row."],
      ["UNKNOWN", "The fact cannot be determined from the admitted sources. Manual rule: mark the affected check UNKNOWN; do not invent the missing fact."],
      ["EXCEPTION_APPLIES", "Source status value. A named exception applies to the case, for example the PSP discount-listing case. This checklist names exceptions as notes and never applies one to a name."],
      ["ADVANCED_DISCRETION_REQUIRED", "Source status value. The source flags advanced or discretionary techniques; the source register marks this value as definition-needed, so this checklist never applies it to a name."],
    ].forEach(([token, gloss]) => legendBox.appendChild(make("li", "", `${token} — ${gloss}`)));
    statusLegend.appendChild(legendBox);
    contextCard.appendChild(statusLegend);
    const notesBox = make("details", "lab-ipo-ctx-notes");
    notesBox.appendChild(make("summary", "", "Manual reference notes (exceptions and failures preserved)"));
    const notesList = make("ul", "lab-ipo-ctx-notes-list");
    [
      ["S2-RULE-SETUP-01", "Original rule: prefer clear demand for the IPO; the original rule prefers a premium listing and a few days of buying after listing."],
      ["S2-EVO-01 · NOL-CONFLICT-01", "The PSP case explicitly softens the original premium-listing rule by prioritizing actual post-listing demand. Resolution: treat premium listing as demand evidence, not an absolute requirement in the evolved framework. Source positions retained: S2 prefers a premium listing; PSP shows strong post-listing demand can override a discount listing; S1 says demand assessment is broader than the listing premium."],
      ["S1-SEC-18", "Excessive demand can fail: the source rejects the idea that extreme subscription, a large listing premium, and immediate post-listing gains guarantee success. Failure examples: LATENTVIEW and APOLLO."],
      ["S1-SEC-19", "Issue size and OFS: the source says very large issue sizes and IPOs dominated by offer for sale can face similar problems; the stated preference is to avoid these for IPO-base formations."],
      ["S1-SEC-20", "Mispriced listings: a weak or negative listing caused by adverse market conditions can create a distinct opportunity if later demand emerges. Example: AWL."],
      ["S1-SEC-05", "Demand assessment and value-price gap: subscription data is an early indication of willingness to buy at the issue price. It is not independent of market sentiment: euphoric markets can create excess demand for weak issues; bearish periods can suppress demand for strong issues."],
      ["S4-CON-07", "Context versus trigger: contraction, demand and ground-holding create context without an actionable entry; a reversal of a meaningful expansion bar creates the trigger."],
      ["NOL-STEP-01", "Data rule: if a required fact is missing, mark the affected rule UNKNOWN. Do not invent the missing fact."],
    ].forEach(([ref, text]) => notesList.appendChild(make("li", "", `${ref}: ${text}`)));
    notesBox.appendChild(notesList);
    contextCard.appendChild(notesBox);
    section.appendChild(contextCard);
    // S-50: age, type and supply evidence — measured radar facts over this name's
    // dated candles, with the manual's taxonomy explained. Nothing here assigns a
    // type or runs a new detector; unsupported concepts stay Not evaluated.
    const ageSupplyCard = make("div", "lab-card lab-ipo-agesupply");
    ageSupplyCard.appendChild(ipoHeading("Age, type and supply evidence", "Manual base taxonomy (S1–S5 register) · measured radar facts · research only"));
    ageSupplyCard.appendChild(make("p", "lab-cap", "Measured facts state their value, dated candles and classifier settings: listing age, base depth, contraction and tight-run duration, the supply-absorption rung and the volume-versus-own-history comparison. The manual's five broad types (J-Curve, IPO Flag, shallow base, deep base, bottom carving) are explained, not classified — only the canonical radar states are admitted. Right-side completion, time compression, defended lows, overlap, tails and springs, mini coils, crow bar / hook / fast flag and distorted outer bars have no admitted detector and stay Not evaluated. Source preferences (about 20–30% depth, about 2–5 weeks duration) are source statements, not applied filters, and the plan-side legacy bands in ui/js/levels.js stay separate and unchanged."));
    const ageSupplyCounts = make("div", "lab-ipo-agesupply-counts"); ageSupplyCard.appendChild(ageSupplyCounts);
    const asLegend = make("details", "lab-ipo-as-legend");
    asLegend.appendChild(make("summary", "", "Status words"));
    const asLegendBox = make("ul", "lab-ipo-as-legend-list");
    [
      ["OBSERVED", "Measured from this name's dated candles. The evidence line names the dates and the settings that produced the read."],
      ["NOT_EVALUATED", "A source concept with no admitted classifier in this build. It is explained from the register and never computed for a name."],
      ["UNAVAILABLE", "A measurement the canonical helper cannot make yet, followed by its reason. It is never shown as 0 and never guessed."],
    ].forEach(([token, text]) => { const li = make("li", ""); li.appendChild(make("span", "lab-ipo-as-status", token)); li.appendChild(make("span", "", ` ${text}`)); asLegendBox.appendChild(li); });
    asLegend.appendChild(asLegendBox); ageSupplyCard.appendChild(asLegend);
    const asConcepts = make("details", "lab-ipo-as-concepts");
    asConcepts.appendChild(make("summary", "", "Source taxonomy and advanced concepts (register references)"));
    const asConceptList = make("ul", "lab-ipo-as-concept-list");
    [
      ["S1-SEC-07", "Five broad IPO-base types: J-Curve and IPO Flag share similar characteristics and outcomes; shallow bases, deep bases and bottom-carving structures differ in depth, duration, overhead supply and behaviour. Only the canonical radar states are admitted; the type names beyond them are explanations."],
      ["S1-SEC-10 · S1-SEC-11", "Depth categories and the depth-duration matrix (source pages 12–21): the manual sorts bases by depth and duration. This build measures depth and duration and does not assign a matrix cell."],
      ["S2-RULE-SETUP-03", "Source statement: preferred depth in the original rule set is about 20%-30%. Shown as a source statement, not applied as a filter."],
      ["S2-RULE-SETUP-04", "Source statement: preferred duration is about 2-5 weeks, with exceptions when supportive action appears. Not applied as a filter."],
      ["NOL-CONFLICT-03", "Base-duration conflict: the original set prefers about 2-5 weeks; the broader IPO-base family can run for months, and beyond about two months a base starts to require general large-base filters. Resolution: separate conventional early IPO bases from extended IPO-family / large-base structures. The measured age above is what this build shows — not a family guess."],
      ["NOL-BASEAGE-02", "Roughly 2 weeks to 2 months: as a base ages, pattern, volume and broader context become more important and individual candle importance declines. That weighting is interpretation; the measured facts stay as shown."],
      ["NOL-STEP-04 · NOL-CHAIN-04", "Supply-absorption questions: are ranges contracting, are bars overlapping, are lows defended, is downside progress decreasing, are long tails / springs showing demand, is the right side complete enough for this age, is there dangerous time compression. Only the range / inside-bar / turnover measures are computed (supply rung above); the rest stay Not evaluated."],
      ["S4-CON-05 · S4-CON-03", "Contraction, overlap and loss of ground: shrinking successive bars, how far each new low extends below the prior low, increasing overlap and repeated lower wicks are the transcript's evidence that supply is reducing. Overlap and wick reads have no admitted measure — Not evaluated; the computed range and inside-bar counts are above."],
      ["S3-CON-16 · S3-CON-04", "Right-side completion: the transcript says a proper right side is trader-dependent and often wants a multi-day box or consolidation; inside bars and mini coils are the preferred compact triggers. No admitted detector — Not evaluated."],
      ["S1-SEC-12", "Time compression and failure: a deep base that returns to its left-side high too quickly is described as high-failure-rate (BLSE, UNIECOM, TRACXN). Explained; no classifier — Not evaluated."],
      ["S3-CON-01", "VCP / squeeze and defended lows: progressively smaller ranges, and defended or rising lows, are treated as evidence of strength. Explained; Not evaluated."],
      ["S3-CON-15", "Volume behaviour in larger bases: stronger volume on advances, lower volume on declines, and dry volume plus a compact right side as an entry cue. Explained; the computed turnover-through-pause measure is above, the rest Not evaluated."],
      ["S4-CON-10", "Distorted outer bars: a very large, highly volatile outer bar can distort the read; focus on the subsequent contraction. Explained; Not evaluated."],
      ["S3-CON-03", "Crow bar, hook, fast flag: named short upper structures. No admitted detector — Not evaluated."],
      ["S3-CON-18", "Summary by base age: very short upper structures use combinations of crow bar, fast flag, hook, VCP, inside bars and mini coils; at roughly two weeks to two months right-side completion matters more; beyond two months general large-base filters apply (the source does not fully teach them). Explained; Not evaluated."],
    ].forEach(([ref, text]) => { const li = make("li", ""); li.appendChild(make("span", "lab-ipo-as-ref", ref)); li.appendChild(document.createTextNode(text)); asConceptList.appendChild(li); });
    asConcepts.appendChild(asConceptList); ageSupplyCard.appendChild(asConcepts);
    section.appendChild(ageSupplyCard);
    const lineage = model.source;
    section.appendChild(make("p", "lab-cap", `Inspection order: ${model.inspectionOrder}`));
    section.appendChild(make("p", "lab-cap", `Scope: ${model.counts.total} names in the admitted IPO identity cohort, including older listings; the legacy fresh-radar discovery list is a separate subset of up to ${model.windowSessions || 15} sessions. Identity, price-history, and lifecycle exclusions remain visible with reasons.`));
    section.appendChild(make("p", "lab-cap", `Radar session: ${model.session || "unavailable"}. Identity source file: ${lineage.sourceFile || "unavailable"}. Latest listing date: ${lineage.sourceAsOf || "unknown"}.`));
    section.appendChild(make("p", "lab-cap", `Snapshot added: ${lineage.ingestedAt || "unknown"}. Source check time: unknown${lineage.stale ? " · source data is marked stale" : ""}. Listing date is not the source check date.`));
    activateTab("overview");
    render();
    page.appendChild(section);
  }

  // S-53: the IPO casebook, chart atlas and review template on the EXISTING IPO
  // Lab shell. Every outcome shown is SOURCE_REPORTED (quoted from the S1-S5
  // register, attributed per unit) and explicitly NOT corrected-engine evidence
  // (S-37 is a separate lane). Failed bases, skipped and difficult examples are
  // first-class - no survivor-only selection. The atlas shows the source's own
  // chart notes only: nothing is reproduced, downloaded or reconstructed, and no
  // illustration is presented as candles. Undefined items stay
  // Definition needed / Not evaluated.
  function buildIpoCasebookModel(casebook) {
    if (!casebook || typeof casebook !== "object") {
      return {
        status: "source_unavailable",
        reason: "The casebook register is not present in this build. No case, chart or template is inferred.",
      };
    }
    const asArray = (value) => Array.isArray(value) ? value : [];
    const cases = asArray(casebook.cases);
    const examples = asArray(casebook.examples);
    const visuals = asArray(casebook.visualNotes);
    const sections = asArray(casebook.sections);
    const conflicts = asArray(casebook.conflicts);
    const template = casebook.template && typeof casebook.template === "object" ? casebook.template : {};
    const fields = asArray(template.fields);
    const cautions = asArray(template.cautions);
    const categories = asArray(casebook.caseCategories);
    const counts = {
      cases: cases.length, examples: examples.length, visuals: visuals.length,
      sections: sections.length, conflicts: conflicts.length, fields: fields.length,
      cautions: cautions.reduce((total, group) => total + asArray(group.items).length, 0),
      units: casebook.meta && casebook.meta.counts && finite(casebook.meta.counts.units)
        ? Number(casebook.meta.counts.units) : null,
    };
    const categoriesById = {};
    categories.forEach((category) => { categoriesById[category.id] = category; });
    const casesInGroup = (groupId) => cases.filter((entry) =>
      asArray(entry.groups).some((group) => group.group === groupId));
    const categoryCounts = {};
    categories.forEach((category) => { categoryCounts[category.id] = casesInGroup(category.id).length; });
    return {
      status: "ok", meta: casebook.meta || {}, cases, examples, visuals, sections, conflicts,
      template, fields, cautions, categories, categoriesById, categoryCounts, counts,
      chartAtlas: casebook.chartAtlas && typeof casebook.chartAtlas === "object"
        ? casebook.chartAtlas : { standing: "", limits: [] },
    };
  }

  function renderIpoCasebook(page, casebook) {
    const model = buildIpoCasebookModel(casebook);
    const section = make("section", "lab-ipo lab-ipo-casebook");
    section.id = "lab-v1-artboard-ipo-casebook";
    section.dataset.labArtboard = "ipo-casebook";
    section.dataset.casebookStatus = model.status;
    section.appendChild(make("div", "lab-cap", "IPO CASEBOOK · SOURCE-REPORTED OUTCOMES ONLY · S1-S5 REGISTER INDEX"));
    section.appendChild(make("h2", "", "IPO casebook, chart atlas and review template"));
    if (model.status !== "ok") {
      section.appendChild(make("p", "lab-unk lab-ipo-casebook-unavailable", model.reason));
      page.appendChild(section);
      return;
    }
    const counts = model.counts;
    section.dataset.casebookCases = String(counts.cases);
    section.dataset.casebookExamples = String(counts.examples);
    section.dataset.casebookVisuals = String(counts.visuals);
    section.dataset.casebookSections = String(counts.sections);
    section.dataset.casebookConflicts = String(counts.conflicts);
    section.dataset.casebookFields = String(counts.fields);
    section.dataset.casebookCautions = String(counts.cautions);
    if (counts.units !== null) section.dataset.casebookUnits = String(counts.units);
    Object.entries(model.categoryCounts).forEach(([id, n]) => {
      section.setAttribute("data-casebook-count-" + id.replace(/_/g, "-"), String(n));
    });
    const register = (model.meta && model.meta.sourceRegister) || {};
    const provenanceText = (provenance) => {
      const p = provenance || {};
      const parts = [];
      if (p.source) parts.push(String(p.source));
      if (Array.isArray(p.pages) && p.pages.length) parts.push(`pages ${p.pages.join(", ")}`);
      if (Array.isArray(p.lines) && p.lines.length) parts.push(`lines ${p.lines.join("-")}`);
      if (p.anchor) parts.push(`anchor "${p.anchor}"`);
      return parts.length ? parts.join(" · ") : "provenance unavailable";
    };
    section.appendChild(make("p", "lab-cap",
      `Register: ${counts.cases} cases · ${counts.examples} examples · ${counts.visuals} visual notes · ` +
      `${counts.sections} context sections · ${counts.conflicts} conflict entry · ${counts.fields} template fields · ` +
      `${counts.cautions} cautions · ${counts.units === null ? "count unavailable" : counts.units} register units owned by this slice. ` +
      `Frozen register sha ${String(register.unitsSha256 || "unavailable").slice(0, 12)}… · owner JSON sha ${String(register.ownerJsonSha256 || "unavailable").slice(0, 12)}…`));

    const evidence = make("div", "lab-card lab-ipo-casebook-evidence");
    evidence.appendChild(make("p", "lab-cap", "Source-reported outcomes - not corrected-engine evidence."));
    evidence.appendChild(make("p", "lab-cap", model.meta.evidenceRule || "Evidence rule unavailable."));
    evidence.appendChild(make("p", "lab-cap", model.meta.selectionRule || "Selection rule unavailable."));
    evidence.appendChild(make("p", "lab-cap", model.meta.chartRule || "Chart rule unavailable."));
    section.appendChild(evidence);

    const controls = make("div", "lab-card lab-ipo-controls");
    const categoryLabel = make("label", "", "Case family ");
    const categorySelect = make("select", ""); categorySelect.id = "lab-ipo-casebook-category";
    const allOption = make("option", "", "All cases"); allOption.value = "all"; categorySelect.appendChild(allOption);
    model.categories.forEach((category) => {
      const option = make("option", "", `${category.label} (${model.categoryCounts[category.id]})`);
      option.value = category.id; categorySelect.appendChild(option);
    });
    categoryLabel.appendChild(categorySelect); controls.appendChild(categoryLabel);
    const queryLabel = make("label", "", "Find a case ");
    const query = make("input", ""); query.id = "lab-ipo-casebook-query"; query.type = "search";
    queryLabel.appendChild(query); controls.appendChild(queryLabel);
    section.appendChild(controls);
    section.appendChild(make("p", "lab-cap", "Case families group the register's own cases. The grouping is editorial, and every group shows the source sentence it was read from. A case can sit in more than one family - the DMART winner also carries a failed base and a reset."));

    const countsBox = make("div", "lab-ipo-casebook-counts"); section.appendChild(countsBox);
    const split = make("div", "lab-ipo-casebook-split");
    const listPanel = make("div", "lab-card lab-ipo-casebook-list-panel");
    listPanel.appendChild(ipoHeading("Cases", "S1-S5 register index · select one"));
    const list = make("div", "lab-ipo-casebook-list"); listPanel.appendChild(list);
    const notice = make("p", "lab-unk lab-ipo-casebook-not-evaluated", ""); notice.hidden = true;
    listPanel.appendChild(notice);
    split.appendChild(listPanel);
    const detailPanel = make("div", "lab-card lab-ipo-casebook-detail-panel");
    detailPanel.appendChild(ipoHeading("Selected case", "Same cohort as the family filter."));
    const detail = make("div", "lab-ipo-casebook-detail"); detail.setAttribute("aria-live", "polite");
    detailPanel.appendChild(detail); split.appendChild(detailPanel);
    section.appendChild(split);

    let selectedUid = null;
    const showCase = (entry, cohortCount) => {
      detail.replaceChildren();
      if (!entry) {
        detail.appendChild(make("p", "lab-unk", "No case matches these filters."));
        return;
      }
      selectedUid = entry.uid;
      detail.appendChild(make("h3", "", `${entry.title} · ${entry.uid}`));
      detail.appendChild(make("p", "lab-cap",
        `Layer ${entry.layer} · ${entry.fidelityClass} · evidence class ${entry.evidenceClass} · provenance ${provenanceText(entry.provenance)} · cases shown after filters: ${cohortCount}.`));
      const groups = Array.isArray(entry.groups) ? entry.groups : [];
      if (groups.length) {
        const groupBox = make("div", "lab-ipo-casebook-groups");
        groups.forEach((group) => {
          const category = model.categoriesById[group.group] || { label: group.group };
          groupBox.appendChild(make("p", "lab-ipo-casebook-basis", `${category.label}: "${group.basis}"`));
        });
        detail.appendChild(groupBox);
      } else {
        detail.appendChild(make("p", "lab-cap", "No family group is assigned to this case: the source cites no advance, failure, reset or demerger for it. It stays a structure/teaching case in the index."));
      }
      detail.appendChild(make("h4", "", "Source-reported facts (verbatim)"));
      const facts = make("ul", "lab-ipo-casebook-facts");
      (entry.facts || []).forEach((fact) => facts.appendChild(make("li", "", fact)));
      detail.appendChild(facts);
      const flagNotes = Array.isArray(entry.flagNotes) ? entry.flagNotes : [];
      if (flagNotes.length) {
        detail.appendChild(make("h4", "", "Register flags"));
        const flags = make("ul", "lab-ipo-casebook-flags");
        flagNotes.forEach((note) => flags.appendChild(make("li", "", `${note.flag} — ${note.note}`)));
        detail.appendChild(flags);
      }
      const crossRefs = Array.isArray(entry.crossRefs) ? entry.crossRefs : [];
      if (crossRefs.length) {
        detail.appendChild(make("h4", "", "Cross-references"));
        const refs = make("ul", "lab-ipo-casebook-flags");
        crossRefs.forEach((ref) => refs.appendChild(make("li", "", `${ref.ref}: ${ref.note}`)));
        detail.appendChild(refs);
      }
      detail.appendChild(make("p", "lab-cap", "These figures are the source's own report. They are not corrected-engine results, and they certify no edge."));
    };

    const render = () => {
      const category = categorySelect.value;
      const q = query.value.trim().toUpperCase();
      const filtered = model.cases.filter((entry) => {
        const groupPass = category === "all" || (Array.isArray(entry.groups) && entry.groups.some((group) => group.group === category));
        const text = `${entry.uid} ${entry.title} ${entry.layer} ${(entry.facts || []).join(" ")}`.toUpperCase();
        return groupPass && (!q || text.includes(q));
      });
      section.dataset.casebookCategory = category;
      section.dataset.selectedCohortCount = String(filtered.length);
      list.replaceChildren();
      filtered.forEach((entry) => {
        const card = make("button", "lab-ipo-casebook-card");
        card.type = "button";
        card.dataset.uid = entry.uid;
        const groups = Array.isArray(entry.groups) ? entry.groups : [];
        const groupText = groups.map((group) => (model.categoriesById[group.group] || {}).label || group.group).join(" · ");
        card.appendChild(make("span", "lab-ipo-casebook-card-title", `${entry.title} · ${entry.uid}`));
        card.appendChild(make("span", "lab-ipo-casebook-card-groups", groupText || "structure/teaching case"));
        if (entry.uid === selectedUid) card.classList.add("is-selected");
        card.addEventListener("click", () => showCase(entry, filtered.length));
        list.appendChild(card);
      });
      const empty = filtered.length === 0 && category !== "all";
      notice.hidden = !empty;
      section.dataset.casebookNotEvaluated = empty ? "true" : "false";
      if (empty) {
        const categoryInfo = model.categoriesById[category] || {};
        notice.textContent = categoryInfo.status === "cross_reference_only"
          ? `${categoryInfo.label}: ${categoryInfo.definition}`
          : `No case in the register matches "${category}". The filter states the empty set; no case is invented.`;
      }
      countsBox.replaceChildren(
        make("span", "", `Cases: ${counts.cases}`),
        make("span", "", `Winners (reported advance): ${model.categoryCounts.advance_reported || 0}`),
        make("span", "", `Failed bases / breakouts: ${model.categoryCounts.failed_base || 0}`),
        make("span", "", `Resets: ${model.categoryCounts.reset || 0}`),
        make("span", "", `Demerged: ${model.categoryCounts.demerged || 0}`),
        make("span", "", `Relisted (BSE-to-NSE): ${model.categoryCounts.relisted || 0} - cross-reference only`),
        make("span", "", `Examples: ${counts.examples}`),
        make("span", "", `Visual notes: ${counts.visuals}`),
      );
      const current = filtered.find((entry) => entry.uid === selectedUid) || filtered[0] || null;
      showCase(current, filtered.length);
    };
    categorySelect.addEventListener("change", render);
    query.addEventListener("input", render);
    render();

    const contextCard = make("div", "lab-card lab-ipo-casebook-context");
    contextCard.appendChild(ipoHeading("Context register", "Sections and conflict entry · context only"));
    const contextList = make("ul", "lab-ipo-casebook-context-list");
    model.sections.forEach((entry) => {
      const li = make("li", "");
      li.appendChild(make("b", "", `${entry.uid} ${entry.title}: `));
      li.appendChild(document.createTextNode((entry.claims || []).join(" ")));
      contextList.appendChild(li);
    });
    model.conflicts.forEach((entry) => {
      const li = make("li", "");
      li.appendChild(make("b", "", `${entry.uid} conflict: `));
      li.appendChild(document.createTextNode(entry.text));
      if (entry.note) li.appendChild(make("span", "lab-ipo-casebook-note", ` (${entry.note})`));
      contextList.appendChild(li);
    });
    contextCard.appendChild(contextList);
    section.appendChild(contextCard);

    const examplesCard = make("div", "lab-card lab-ipo-casebook-examples");
    examplesCard.appendChild(ipoHeading(`Worked examples (${counts.examples})`, "S3 transcript · names as transcribed"));
    const examplesList = make("ul", "lab-ipo-casebook-example-list");
    model.examples.forEach((entry) => {
      const li = make("li", "lab-ipo-casebook-example"); li.dataset.uid = entry.uid;
      li.appendChild(make("span", "lab-ipo-casebook-example-title", `${entry.title} · ${entry.uid}`));
      if (entry.difficulty && entry.difficulty.basis) {
        const chip = make("span", "lab-ipo-casebook-difficulty", "difficulty reported");
        chip.title = entry.difficulty.basis;
        li.appendChild(chip);
      }
      li.appendChild(make("span", "lab-ipo-casebook-example-lesson", entry.lesson));
      li.appendChild(make("span", "lab-ipo-casebook-note", entry.sourceNote));
      examplesList.appendChild(li);
    });
    examplesCard.appendChild(examplesList);
    section.appendChild(examplesCard);

    const atlas = model.chartAtlas;
    const atlasCard = make("div", "lab-card lab-ipo-casebook-atlas");
    atlasCard.appendChild(ipoHeading("Chart atlas · source notes only", "No chart is reproduced, downloaded or reconstructed"));
    atlasCard.appendChild(make("p", "lab-cap", atlas.standing || "Chart standing unavailable."));
    const limitsList = make("ul", "lab-ipo-casebook-limit-list");
    (atlas.limits || []).forEach((limit) => {
      const li = make("li", "lab-ipo-casebook-limit"); li.dataset.limitId = limit.id;
      li.appendChild(make("b", "", `${limit.scope}: `));
      li.appendChild(document.createTextNode(limit.limit));
      limitsList.appendChild(li);
    });
    atlasCard.appendChild(limitsList);
    const visualList = make("ul", "lab-ipo-casebook-visual-list");
    model.visuals.forEach((entry) => {
      const li = make("li", "lab-ipo-casebook-visual"); li.dataset.uid = entry.uid;
      li.appendChild(make("b", "", `${entry.title} · ${entry.uid}: `));
      li.appendChild(document.createTextNode((entry.visualNotes || []).join(" ")));
      li.appendChild(make("span", "lab-ipo-casebook-note", ` ${entry.chartLimit}`));
      visualList.appendChild(li);
    });
    atlasCard.appendChild(visualList);
    section.appendChild(atlasCard);

    const templateCard = make("div", "lab-card lab-ipo-casebook-template");
    templateCard.appendChild(ipoHeading("Stock-analysis and post-trade review template",
      `${model.template.version || "version unavailable"} · structure only`));
    templateCard.appendChild(make("p", "lab-cap", model.template.standing || "Template standing unavailable."));
    const chain = Array.isArray(model.template.chain) ? model.template.chain : [];
    if (chain.length) {
      templateCard.appendChild(make("h4", "", "The manual's own operating chain"));
      const chainList = make("ol", "lab-ipo-casebook-chain");
      chain.forEach((step) => {
        const li = make("li", "lab-ipo-casebook-chain-step");
        li.appendChild(make("span", "lab-ipo-casebook-chain-name", `${step.step}. ${step.name}`));
        li.appendChild(make("span", "lab-ipo-casebook-chain-owner",
          step.ownerNode === "S-53" ? "owner: S-53 (this casebook)" : `owner: ${step.ownerNode}`));
        chainList.appendChild(li);
      });
      templateCard.appendChild(chainList);
      templateCard.appendChild(make("p", "lab-cap", "Steps owned by other slices are extended and reused, not duplicated here. This casebook owns POST_TRADE_REVIEW."));
    }
    templateCard.appendChild(make("h4", "", `Output template fields (${counts.fields})`));
    templateCard.appendChild(make("p", "lab-cap", model.fields.length ? model.fields[0].standing : ""));
    const fieldsList = make("ul", "lab-ipo-casebook-field-list");
    model.fields.forEach((field) => {
      const li = make("li", "lab-ipo-casebook-field"); li.dataset.uid = field.uid;
      li.appendChild(make("span", "lab-ipo-casebook-field-name", field.name));
      li.appendChild(make("span", "lab-ipo-casebook-field-ref", field.uid));
      fieldsList.appendChild(li);
    });
    templateCard.appendChild(fieldsList);
    const ptr = model.template.postTradeReview || {};
    const ptrBox = make("div", "lab-ipo-casebook-ptr");
    ptrBox.appendChild(make("h4", "", `Post-trade review · ${ptr.name || "POST_TRADE_REVIEW"} (${ptr.uid || "NOL-CHAIN-10"})`));
    const ptrChip = make("span", "lab-ipo-casebook-status", ptr.status || "Definition needed");
    ptrChip.dataset.status = ptr.status || "Definition needed";
    ptrBox.appendChild(ptrChip);
    ptrBox.appendChild(make("p", "lab-cap", ptr.note || "No review procedure is defined in the register."));
    templateCard.appendChild(ptrBox);
    templateCard.appendChild(make("h4", "", "Review cautions: failures, exceptions, unknowns and hindsight"));
    templateCard.appendChild(make("p", "lab-cap", "Failures: the failed-base family above and template field NOL-OUT-12. Exceptions: template field NOL-OUT-13 and the conflict register. Unknowns: template field NOL-OUT-14 and NOL-PRIO-06/NOL-PRIO-07. Hindsight: NOL-AH-01 to NOL-AH-04."));
    model.cautions.forEach((group) => {
      const groupBox = make("div", "lab-ipo-casebook-caution-group");
      groupBox.dataset.cautionGroup = group.id;
      groupBox.appendChild(make("h5", "", `${group.label} (${(group.items || []).length})`));
      const cautionList = make("ul", "lab-ipo-casebook-caution-list");
      (group.items || []).forEach((item) => {
        const li = make("li", "lab-ipo-casebook-caution"); li.dataset.uid = item.uid;
        li.appendChild(make("span", "lab-ipo-casebook-caution-ref", item.uid));
        li.appendChild(make("span", "", ` ${item.text}`));
        cautionList.appendChild(li);
      });
      groupBox.appendChild(cautionList);
      templateCard.appendChild(groupBox);
    });
    section.appendChild(templateCard);
    page.appendChild(section);
  }

  // S-55: the EP Lab event board — the events view beside the IPO section. The board
  // reads payload.epBoard (the builder's register: one record per source event with
  // measured reaction facts, exclusions with reasons and source dates). When the
  // register is missing or its source is unavailable it renders the explicit
  // unavailable state; it never invents an event, a score or a current-time stamp.
  function buildEpBoardModel(epBoard) {
    if (!epBoard || typeof epBoard !== "object") {
      return { status: "source_unavailable",
        reason: "No EP board source block is present in this build.",
        events: [], excluded: [], counts: null, source: null, policy: null, session: null };
    }
    const events = Array.isArray(epBoard.events) ? epBoard.events.filter((e) => e && typeof e === "object") : [];
    const excluded = Array.isArray(epBoard.excluded) ? epBoard.excluded.filter((e) => e && typeof e === "object") : [];
    return {
      status: epBoard.status === "ok" ? "ok" : "source_unavailable",
      reason: epBoard.reason || null,
      events,
      excluded,
      counts: epBoard.counts && typeof epBoard.counts === "object" ? epBoard.counts : null,
      source: epBoard.source && typeof epBoard.source === "object" ? epBoard.source : null,
      policy: epBoard.policy && typeof epBoard.policy === "object" ? epBoard.policy : null,
      session: epBoard.session || null,
    };
  }

  // One filter predicate for the board: cause, price response, event class and the
  // free-text query all run on the SAME record set (cards, table and counts reconcile).
  // Order, policy and guidance news have no admitted detector in this build: they
  // never match a record. The renderer shows the Not evaluated notice for them
  // instead of an empty success.
  function epBoardMatches(row, filters) {
    if (!row || typeof row !== "object") return false;
    const cause = String((filters && filters.cause) || "all");
    const response = String((filters && filters.response) || "all");
    const klass = String((filters && filters.class) || "all");
    const query = String((filters && filters.query) || "").trim().toUpperCase();
    if (cause !== "all" && cause !== "earnings" && cause !== "non_earnings") return false;
    if (cause === "earnings" && row.cause !== "earnings") return false;
    if (cause === "non_earnings" && row.cause !== "non-earnings") return false;
    if (response !== "all" && row.state !== response) return false;
    const flags = row.flags || {};
    if (klass === "reverse" && flags.reverse !== true) return false;
    if (klass === "delayed" && flags.delayed !== true) return false;
    if (klass === "ipo_ep" && flags.ipo !== true) return false;
    if (query) {
      const hay = [row.eventId, row.symbol, row.name, row.cause,
        row.catalyst && row.catalyst.filingDay, row.catalyst && row.catalyst.quarterLabel,
        row.reaction && row.reaction.session].filter(Boolean).join(" ").toUpperCase();
      if (!hay.includes(query)) return false;
    }
    return true;
  }

  // S-56: the EP follow-through view - the chronological response register beside
  // the event board. It reads payload.epBoard.followThrough (the builder's
  // versioned register: the frozen rulebook, per-episode dated transition paths,
  // unmeasured records with reasons, and the distinct entry/episode label split).
  // A missing or unavailable block renders the explicit unavailable state; the
  // view never invents a state, a fill or a current-time stamp.
  const EP_FT_STATE_LABELS = {
    candidate: "Candidate",
    first_response: "First response",
    delayed_response: "Delayed response",
    follow_through: "Follow-through",
    pullback: "Pullback",
    constructive_reset: "Constructive reset",
    severe_failure: "Severe failure",
    repeated_episode: "Repeated episode",
  };
  const EP_FT_NEXT = {
    candidate: "Waiting for a measurable response",
    first_response: "Read the next dated session",
    delayed_response: "Read the next dated session",
    follow_through: "Read the later dated sessions",
    pullback: "Check whether the 70% line is reclaimed",
    constructive_reset: "Watch for a fresh setup",
    severe_failure: "Structure lost - review the dated path",
  };
  const ftStampClass = (state) => state === "severe_failure" ? "sm-stamp st-b"
    : state === "follow_through" || state === "constructive_reset" ? "sm-stamp sm-stamp--up"
    : state === "pullback" ? "sm-stamp sm-stamp--warn"
    : state === "delayed_response" ? "sm-stamp sm-stamp--blue"
    : "sm-stamp st-q";
  const ftStateText = (state) => EP_FT_STATE_LABELS[state] || String(state || "Unavailable");

  /* ---- S-62: EP Lab graphic parity — timeline strips, cause checklist, outcome
     separation, research-not-run (preview artboard design/previews/newsprint_ep_lab.html,
     screens 23a-23d; design/DATA_NEEDED_GRAPHIC_2026-10-04.md §3).

     Every element below is driven by the record's OWN fields. The preview's
     fictional cases (Case A-F), its illustrative curves and its fixture values are
     NEVER migrated into product data: where the record carries no value, the strip
     states the named reason and carries the explicit "SCHEMATIC · NOT PRICE
     HISTORY" stamp — no price curve and no column is drawn for it. */

  const EP_STATE_WORD = (state) => state === "price_confirmed" ? "Response measured" : "News candidate";
  const EP_STATE_STAMP_CLS = (state) => state === "price_confirmed" ? "sm-stamp sm-stamp--blue" : "sm-stamp st-q";

  /* Shape + word states: one shape per state word, defined once so shape and word
     can never drift. Strokes follow currentColor; .f fills. */
  const EP_ICONS = {
    "News candidate": '<circle cx="6" cy="6" r="4.5"/>',
    "Response measured": '<path class="f" d="M6 1 L11 11 H1 Z"/>',
    "Candidate": '<circle cx="6" cy="6" r="4.5"/>',
    "First response": '<path class="f" d="M6 1 L11 11 H1 Z"/>',
    "Delayed response": '<path class="f" d="M6 1 L11 11 H1 Z"/><path d="M6 1 L6 11"/>',
    "Follow-through": '<path d="M1 2 L6 6 L1 10 M6 2 L11 6 L6 10"/>',
    "Pullback": '<rect class="f" x="1.5" y="1" width="3" height="10"/><rect class="f" x="7.5" y="1" width="3" height="10"/>',
    "Constructive reset": '<path d="M6 10.5 L6 2 M2.5 5.5 L6 2 L9.5 5.5"/>',
    "Severe failure": '<path d="M1.5 1.5 L10.5 10.5 M10.5 1.5 L1.5 10.5"/>',
    "Repeated episode": '<path d="M1 2 L6 6 L1 10 M6 2 L11 6 L6 10"/>',
    "Known": '<path d="M1.5 6.5 L4.5 9.5 L10.5 2.5"/>',
    "Unknown": '<circle cx="6" cy="6" r="4.5"/><circle class="f" cx="6" cy="6" r="1"/>',
    "Needed": '<rect x="1.5" y="1.5" width="9" height="9" stroke-dasharray="2 2"/>',
    "Not evaluated": '<rect x="1.5" y="1.5" width="9" height="9" stroke-dasharray="2 2"/>',
  };
  function epStamp(word, cls) {
    const span = make("span", (cls ? cls + " " : "") + "sm-stamp ep-st");
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 12 12");
    svg.setAttribute("aria-hidden", "true");
    svg.innerHTML = EP_ICONS[word] || EP_ICONS["Not evaluated"];
    span.appendChild(svg);
    span.appendChild(document.createTextNode(String(word)));
    return span;
  }

  /* One hidden defs SVG per document: the hatch pattern the strip boxes use. */
  function epHatchDefs() {
    const existing = document.getElementById("lab-ep-hatch-defs");
    if (existing) return existing;
    const defs = document.createElementNS(NS, "svg");
    defs.setAttribute("id", "lab-ep-hatch-defs");
    defs.setAttribute("width", "0");
    defs.setAttribute("height", "0");
    defs.setAttribute("aria-hidden", "true");
    defs.setAttribute("focusable", "false");
    const pattern = document.createElementNS(NS, "pattern");
    pattern.setAttribute("id", "ep-hatch");
    pattern.setAttribute("width", "6");
    pattern.setAttribute("height", "6");
    pattern.setAttribute("patternUnits", "userSpaceOnUse");
    pattern.setAttribute("patternTransform", "rotate(45)");
    const bg = document.createElementNS(NS, "rect");
    bg.setAttribute("width", "6");
    bg.setAttribute("height", "6");
    bg.style.fill = "var(--paper)";
    const line = document.createElementNS(NS, "line");
    line.setAttribute("x1", "0"); line.setAttribute("y1", "0");
    line.setAttribute("x2", "0"); line.setAttribute("y2", "6");
    line.style.stroke = "var(--ink-muted)";
    line.setAttribute("stroke-width", "2");
    pattern.appendChild(bg);
    pattern.appendChild(line);
    defs.appendChild(pattern);
    (document.body || document.documentElement).appendChild(defs);
    return defs;
  }

  /* ---- timeline strip: publication mark and price-response mark, separate ---- */
  function epStripModel(row) {
    const rec = row && typeof row === "object" ? row : {};
    const cat = rec.catalyst && typeof rec.catalyst === "object" ? rec.catalyst : {};
    const reaction = rec.reaction && typeof rec.reaction === "object" ? rec.reaction : {};
    const nonEarnings = rec.cause === "non-earnings";
    const newsDate = cat.filingDay ? String(cat.filingDay) : null;
    const measured = reaction.measured === true;
    const responseDate = measured && reaction.session ? String(reaction.session) : null;
    return {
      newsDate,
      newsMissing: !newsDate,
      newsLabel: newsDate ? `NEWS RELEASED · ${newsDate}`
        : nonEarnings ? "NO FILING DATE · the surge is the observation"
          : "NEWS TIME MISSING · the record carries no filing date",
      responseDate,
      responseMissing: !measured,
      responseLabel: responseDate ? `PRICE RESPONSE · ${responseDate}` : "PRICE RESPONSE · not measured",
      responseReason: measured ? null : (reaction.reason || "no reason recorded on the record"),
      state: rec.state ? String(rec.state) : "unknown",
      stateWord: EP_STATE_WORD(rec.state),
      nonEarnings,
    };
  }

  function epTimelineStrip(row, opts) {
    const o = opts || {};
    const W = o.big ? 1000 : 560;
    const H = o.big ? 330 : 176;
    const model = epStripModel(row);
    const pad = 16;
    const base = H - (o.big ? 56 : 46);
    const top = o.big ? 84 : 62;
    const nx = pad + (W - pad * 2) * 0.34;
    const rx = pad + (W - pad * 2) * 0.62;
    const laneY = top + (o.big ? 64 : 46);
    epHatchDefs();
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("class", o.big ? "ep-chart" : "ep-strip");
    svg.setAttribute("role", "img");
    svg.setAttribute("data-strip", "timeline");
    svg.setAttribute("data-news-date", model.newsDate || "");
    svg.setAttribute("data-response-date", model.responseDate || "");
    svg.setAttribute("data-news-missing", String(model.newsMissing));
    svg.setAttribute("data-response-missing", String(model.responseMissing));
    svg.setAttribute("data-state", model.state);
    svg.setAttribute("data-schematic", "true");
    svg.setAttribute("aria-label",
      `Schematic only, not price history. Event ${(row && row.eventId) || "unknown"}: ${model.newsLabel}; ${model.responseLabel}${model.responseReason ? " — " + model.responseReason : ""}. State: ${model.stateWord}. The news time and the price-response time are two separate marks.`);
    const add = (tag, attrs, text) => {
      const el = document.createElementNS(NS, tag);
      Object.keys(attrs).forEach((key) => el.setAttribute(key, attrs[key]));
      if (text !== undefined) el.textContent = String(text);
      svg.appendChild(el);
      return el;
    };
    const label = (x, y, text, anchor) => {
      const w = String(text).length * 7.3 + 12;
      const lx = anchor === "end" ? x - w : x;
      add("rect", { x: lx - 4, y: y - 14, width: w, height: 20, class: "lbg" });
      const attrs = { x: anchor === "end" ? x - 6 : x, y };
      if (anchor) attrs["text-anchor"] = anchor;
      add("text", attrs, text);
    };
    add("line", { x1: pad, y1: base, x2: W - pad, y2: base, class: "base" });
    add("text", { x: pad, y: base + 22, class: "mu" }, "BEFORE");
        /* F-02: the axis must name what was actually observed. A surge with no
           filing timestamp is an observation-session chart, NOT a response to news,
           so "AFTER NEWS" asserted a time relationship that does not exist. */
        add("text", { x: nx + 10, y: base + 22, class: "mu" },
          model.newsMissing ? "AFTER THE SURGE" : "AFTER NEWS");
    if (model.responseMissing) {
      add("rect", { x: nx + 8, y: top, width: W - pad - nx - 8, height: base - top, class: "hatch-box" });
      add("text", { x: nx + 20, y: base - 14, class: "mu" }, "NOT YET · no measured response");
    }
    /* publication mark: its own line and square, at its own position */
    add("line", { x1: nx, y1: top - 16, x2: nx, y2: base, class: "news" + (model.newsMissing ? " is-missing" : "") });
    add("rect", { x: nx - 6, y: top - 22, width: 12, height: 12, class: "newsmark" });
    label(nx + 16, top - 8, model.newsLabel);
    /* price-response mark: its own lane and diamond, separate from the news mark.
       The label sits ABOVE the lane so its paper background can never cover the
       diamond (probe: tools/_s62_probe_diamond.cjs). */
    add("line", { x1: nx + 10, y1: laneY, x2: rx - 10, y2: laneY, class: "lane" });
    add("path", { d: `M${rx} ${laneY - 9} L${rx + 9} ${laneY} L${rx} ${laneY + 9} L${rx - 9} ${laneY} Z`, class: "resp" + (model.responseMissing ? " is-missing" : "") });
    label(W - pad, laneY - 20, model.responseLabel, "end");
    const sw = 224, sx = W - pad - sw;
    add("rect", { x: sx, y: H - 30, width: sw, height: 22, class: "stampbox" });
    add("text", { x: sx + 9, y: H - 15 }, "SCHEMATIC · NOT PRICE HISTORY");
    return svg;
  }

  /* ---- five-row cause checklist: Known / Unknown / Needed, per the record ---- */
  const epPct = (value) => finite(value) ? Number(value).toFixed(1).replace(/\.0$/, "") + "%" : null;
  function epCauseChecklistModel(row, review) {
    const rec = row && typeof row === "object" ? row : {};
    const src = rec.sourceStatus && typeof rec.sourceStatus === "object" ? rec.sourceStatus : {};
    const cat = rec.catalyst && typeof rec.catalyst === "object" ? rec.catalyst : {};
    const nonEarnings = rec.cause === "non-earnings";
    /* S-68: the recorded annotation review (session-only). Before any review this
       is {state:"unreviewed"} and the model is IDENTICAL to the S-62 model — the
       suggestion alone can never change a row; only your Accept can, and only
       with a dated primary source. */
    const revRec = review && typeof review === "object" ? review : { state: "unreviewed" };
    const revAccepted = revRec.state === "accepted";
    const revDate = revRec.sourceDate ? String(revRec.sourceDate) : null;
    const rows = [];
    /* 1 · Primary filing */
    if (cat.filingDay) {
      const bits = [`filing dated ${cat.filingDay}`];
      if (cat.timing) bits.push(`timing ${cat.timing}`);
      if (cat.quarterLabel) bits.push(String(cat.quarterLabel));
      rows.push({ key: "filing", label: "Primary filing", state: "Known",
        detail: `${bits.join(" · ")} (source record; the primary documents are not verified in this build)` +
          (revAccepted && revDate ? ` · your review is recorded (quoted source dated ${revDate})` : "") });
    } else if (revAccepted && revDate) {
      rows.push({ key: "filing", label: "Primary filing", state: "Known",
        detail: `reviewed by you · the quoted source is dated ${revDate} (a recorded review, not a measured fact)` });
    } else {
      rows.push({ key: "filing", label: "Primary filing", state: "Needed",
        detail: nonEarnings
          ? "no filing exists for this record — the measured price/volume surge is the observation"
          : "the record carries no filing date",
        unlock: "a dated primary filing" });
    }
    /* 2 · Sales / profit quality */
    const eps = epPct(src.epsYoy), rev = epPct(src.revYoy);
    if (eps !== null || rev !== null) {
      rows.push({ key: "sales", label: "Sales / profit quality", state: "Known",
        detail: `${eps !== null ? `EPS YoY ${eps}` : "EPS YoY not stated"} · ${rev !== null ? `revenue YoY ${rev}` : "revenue YoY not stated"} (source-computed; not independently verified)` });
    } else if (nonEarnings) {
      rows.push({ key: "sales", label: "Sales / profit quality", state: "Needed",
        detail: "no results filing to read for this record", unlock: "a dated results filing" });
    } else {
      rows.push({ key: "sales", label: "Sales / profit quality", state: "Unknown",
        detail: "the source record states no growth figures for this filing" });
    }
    /* 3 · One-offs / low base — no such input is admitted in this build */
    rows.push({ key: "oneoffs", label: "One-offs / low base", state: "Needed",
      detail: "no adjustment or low-base detail is admitted in this build", unlock: "admitted adjustments detail" });
    /* 4 · Earlier price rise — no pre-event history is measured for the record */
    rows.push({ key: "earlier", label: "Earlier price rise", state: "Needed",
      detail: "no pre-event price history is measured for this record", unlock: "admitted pre-event price history" });
    /* 5 · Liquidity / circuit room */
    const adtv = finite(src.adtvCr) ? String(src.adtvCr) : null;
    const adr = finite(src.adr20) ? String(src.adr20) : null;
    if (adtv !== null || adr !== null) {
      rows.push({ key: "liquidity", label: "Liquidity / circuit room", state: "Unknown",
        detail: `turnover context is source-computed (${adtv !== null ? `ADTV ₹${adtv} cr` : "ADTV not stated"}${adr !== null ? ` · 20-day ADR ${adr}%` : ""}), but no circuit-band data is admitted — the room cannot be read` });
    } else {
      rows.push({ key: "liquidity", label: "Liquidity / circuit room", state: "Needed",
        detail: "the record carries no turnover or circuit-band data", unlock: "admitted liquidity and circuit-band data" });
    }
    const known = rows.filter((entry) => entry.state === "Known").length;
    return { rows, known, total: rows.length };
  }

  const EP_CHK_STAMP_CLS = (state) => state === "Known" ? "sm-stamp sm-stamp--up"
    : state === "Unknown" ? "sm-stamp st-q" : "sm-stamp sm-stamp--warn";

  function epChecklistNode(row, model) {
    const m = model || epCauseChecklistModel(row);
    const wrap = make("div", "ep-chk-wrap");
    wrap.dataset.chkKnown = String(m.known);
    wrap.dataset.chkStates = m.rows.map((entry) => entry.state).join(",");
    const sum = make("div", "ep-chk-sum");
    const bar = make("div", "b");
    m.rows.forEach((entry) => bar.appendChild(make("i", "ep-seg is-" + entry.state.toLowerCase())));
    sum.appendChild(bar);
    sum.appendChild(make("span", "", m.known === 0 ? `none of ${m.total} known` : `${m.known} of ${m.total} known`));
    wrap.appendChild(sum);
    const ul = make("ul", "ep-chk");
    ul.setAttribute("aria-label", "Cause checklist for event " + ((row && row.eventId) || "unknown"));
    m.rows.forEach((entry) => {
      const li = make("li");
      li.dataset.state = entry.state;
      li.appendChild(make("i", "ep-seg is-" + entry.state.toLowerCase()));
      li.appendChild(make("span", "", entry.label));
      li.appendChild(epStamp(entry.state, EP_CHK_STAMP_CLS(entry.state)));
      const note = make("div", "ep-chk-note", entry.detail + (entry.unlock ? " — needs: " + entry.unlock : ""));
      li.appendChild(note);
      ul.appendChild(li);
    });
    wrap.appendChild(ul);
    wrap.appendChild(make("p", "lab-cap",
      "Known means the fact is on the record. Unknown means the record cannot answer it. Needed means the input is not admitted in this build — nothing is filled in. Only your Accept can mark a row Known, and only with a dated primary source."));
    return wrap;
  }

  /* ---- entry and episode outcomes: two rows, two questions ------------------- */
  function epBar(classes, captions) {
    const bar = make("div", "ep-bar");
    classes.forEach((cls, index) => {
      const cell = make("div", cls);
      cell.appendChild(make("div", "blk"));
      if (captions && captions[index]) {
        const cap = make("span", "cap");
        cap.appendChild(make("b", "", captions[index][0]));
        cap.appendChild(make("span", "mu", captions[index][1]));
        cell.appendChild(cap);
      }
      bar.appendChild(cell);
    });
    return bar;
  }
  function epOutcomeRow(labelText, subText, middle, rightStamp) {
    const row = make("div", "ep-seq-row");
    const lbl = make("div", "lbl", labelText);
    lbl.appendChild(make("small", "", subText));
    row.appendChild(lbl);
    row.appendChild(middle);
    const right = make("div", "ep-outcome-stamp");
    right.appendChild(rightStamp);
    row.appendChild(right);
    return row;
  }
  function epOutcomesNode(row, ftEpisode) {
    const wrap = make("div", "lab-ep-outcomes");
    wrap.dataset.entryOutcome = "not_evaluated";
    wrap.dataset.episodeOutcome = ftEpisode ? String(ftEpisode.state || "") : "";
    wrap.appendChild(ipoHeading("Outcomes kept separate", "Two rows, two questions. An entry can stop out while the episode goes on."));
    const entryNote = ftEpisode && ftEpisode.entryOutcome
      ? `Not evaluated — ${ftEpisode.entryOutcome.reason || "no admitted fill evidence"}`
      : "Not evaluated — no admitted fill evidence in this build";
    const episodeNote = ftEpisode
      ? `${ftStateText(ftEpisode.state)}${ftEpisode.episodeOutcome && ftEpisode.episodeOutcome.responseTiming ? ` · response timing: ${String(ftEpisode.episodeOutcome.responseTiming).replace(/_/g, " ")}` : ""}`
      : "Not evaluated — the follow-through register is not available in this build";
    wrap.appendChild(epOutcomeRow("Entry outcome", "Did the trigger fill, stop out, or never fire?",
      make("p", "ep-outcome-note", entryNote), epStamp("Not evaluated", "sm-stamp st-q sm-stamp--dashed")));
    wrap.appendChild(epOutcomeRow("Episode outcome", "Did the event response hold across the window?",
      make("p", "ep-outcome-note", episodeNote),
      epStamp(ftEpisode ? ftStateText(ftEpisode.state) : "Not evaluated",
        ftEpisode ? ftStampClass(ftEpisode.state) : "sm-stamp st-q sm-stamp--dashed")));
    wrap.appendChild(make("p", "lab-cap",
      "No fills or returns are calculated. The entry outcome stays separate from the episode outcome."));
    return wrap;
  }
  const EP_FT_BLOCK = { first_response: "is-rise", pullback: "is-pull", delayed_response: "is-later",
    follow_through: "is-later", constructive_reset: "is-reset", severe_failure: "is-fail" };
  function epFtSequenceNode(row) {
    const root = make("div", "ep-seq");
    const head = make("div", "ep-seq-h");
    head.appendChild(make("span", "", `Post-break sequence · ${row.eventId || "episode"}`));
    head.appendChild(make("span", "lab-illus", "Schematic · spacing not timed"));
    root.appendChild(head);
    root.appendChild(epOutcomeRow("Entry outcome", "Did the trigger fill, stop out, or never fire?",
      epBar(["is-hatch", "is-hatch", "is-hatch", "is-hatch"]),
      epStamp("Not evaluated", "sm-stamp st-q sm-stamp--dashed")));
    const path = Array.isArray(row.path) ? row.path : [];
    const kinds = path.map((step) => step && step.kind).filter(Boolean);
    const shown = kinds.slice(0, 6);
    const classes = shown.map((kind) => EP_FT_BLOCK[kind] || "is-none");
    if (!classes.length) classes.push("is-none");
    classes.push("is-end");
    const caps = shown.map((kind, index) => [`${index + 1} · ${ftStateText(kind)}`, (path[index] && path[index].session) || ""]);
    caps.push(["Window end", "the last loaded session"]);
    const mid = make("div");
    mid.appendChild(epBar(classes, caps));
    mid.appendChild(make("p", "ep-note", kinds.length > shown.length
      ? `${kinds.length} recorded transition(s); the first ${shown.length} are shown. One block per recorded transition, in session order — spacing is schematic.`
      : `${kinds.length} recorded transition(s), in session order — spacing is schematic.`));
    root.appendChild(epOutcomeRow("Episode outcome", "Did the event response hold across the window?",
      mid, epStamp(ftStateText(row.state), ftStampClass(row.state))));
    root.appendChild(make("p", "ep-note",
      "Two rows, two questions. An entry can stop out while the episode goes on. Hatched means not evaluated; no fills or returns are calculated."));
    return root;
  }

  /* ---- research: not run has no values (S-60 shared graphic) ----------------- */
  function epResearchModel(epBoard) {
    const board = epBoard && typeof epBoard === "object" ? epBoard : null;
    const ft = board && board.followThrough && typeof board.followThrough === "object" ? board.followThrough : null;
    const ftOk = !!(ft && ft.status === "ok" && ft.rulesVersion);
    const rights = board && board.source && board.source.rightsStatus ? String(board.source.rightsStatus) : null;
    const verified = rights === "verified";
    return {
      status: ftOk ? "ok" : "source_unavailable",
      rulesVersion: ftOk ? String(ft.rulesVersion) : null,
      rights,
      inputs: [
        { name: "Frozen transition rules", state: ftOk ? "present" : "missing",
          why: ftOk ? "The dated transition rules are on the register — they cover the observed states, not the outcome study"
            : "The dated transition rules are not on this build's register",
          unlock: "the frozen EP transition rules" },
        { name: "Frozen outcome protocol", state: "missing",
          why: "It fixes the horizon, entry and cost rules before any outcome is read",
          unlock: "owner-frozen outcome protocol" },
        { name: "Corrected-engine outcomes", state: "missing",
          why: "They give outcomes net of cost and gaps", unlock: "a corrected-engine run" },
        { name: "Verified event rows", state: verified ? "present" : "missing",
          why: verified ? "The event rows carry verified rights"
            : `The event rows are a reference capture; rights are ${rights || "not recorded"}`,
          unlock: "dated primary filings with verified rights" },
      ],
    };
  }

  function renderEpResearch(page, epBoard) {
    const model = epResearchModel(epBoard);
    const section = make("section", "lab-ep lab-ep-research");
    section.id = "lab-v1-artboard-ep-research";
    section.dataset.labArtboard = "epresearch";
    section.dataset.epResearchStatus = model.status;
    section.dataset.epResearchPresent = String(model.inputs.filter((entry) => entry.state === "present").length);
    section.dataset.epResearchMissing = String(model.inputs.filter((entry) => entry.state === "missing").length);
    section.dataset.epResearchValues = "none";
    section.appendChild(make("div", "lab-cap", "EP RESEARCH · OUTCOME STUDY NOT RUN · NO VALUES"));
    section.appendChild(make("h2", "", "EP research — the outcome study has not run"));
    section.appendChild(make("p", "lab-cap",
      "Test the idea. Do not assume the edge. An outcome study needs a frozen protocol, corrected-engine outcomes and verified event rows first. Until then this panel shows what is missing — never a count, a rate or a return."));
    const slots = make("div", "ep-slots");
    slots.setAttribute("aria-label", "Four readouts every histogram must show. No values available.");
    [["Denominator", "Events and stocks, counted apart"], ["Horizon", "Bars after the event"],
     ["Excluded / censored", "Untriggered, missing, unfinished"], ["Net-cost basis", "Costs, circuits, gaps"]]
      .forEach(([name, why]) => {
        const slot = make("div", "ep-slot");
        slot.appendChild(make("b", "", name));
        slot.appendChild(make("i")); /* no value is ever written into this slot */
        slot.appendChild(make("span", "", why));
        slots.appendChild(slot);
      });
    section.appendChild(slots);
    const neededHost = make("div", "lab-ep-research-needed");
    const needed = window.SATMapsNeeded && typeof window.SATMapsNeeded.dataNeeded === "function"
      ? window.SATMapsNeeded.dataNeeded({
        title: "Research not run",
        inputs: model.inputs,
        ghost: "table",
        footer: "NOT EVALUATED",
        note: "Not run is not a zero-result. No count, rate or return is shown.",
      })
      : null;
    if (needed) neededHost.appendChild(needed);
    else neededHost.appendChild(make("div", "lab-unk",
      "Data needed: Research not run. The shared data-needed component is not loaded in this build; the study still needs a frozen protocol, corrected-engine outcomes and verified event rows. No values are shown."));
    section.appendChild(neededHost);
    const rulesNote = make("p", "lab-cap",
      "The frozen transition rules cover the observed states only; they are not the outcome protocol.");
    if (model.rulesVersion) rulesNote.title = "Transition rules version: " + model.rulesVersion;
    section.appendChild(rulesNote);
    page.appendChild(section);
  }

  function buildEpFollowThroughModel(epBoard) {
    const ft = epBoard && typeof epBoard === "object" ? epBoard.followThrough : null;
    if (!ft || typeof ft !== "object") {
      return { status: "source_unavailable",
        reason: "No EP follow-through block is present in this build.",
        rulesVersion: null, rulebook: null, episodes: [], unmeasured: [], counts: null };
    }
    return {
      status: ft.status === "ok" ? "ok" : "source_unavailable",
      reason: ft.reason || null,
      rulesVersion: ft.rulesVersion || null,
      rulebook: ft.rules && typeof ft.rules === "object" ? ft.rules : null,
      episodes: Array.isArray(ft.episodes) ? ft.episodes.filter((e) => e && typeof e === "object") : [],
      unmeasured: Array.isArray(ft.unmeasured) ? ft.unmeasured.filter((e) => e && typeof e === "object") : [],
      counts: ft.counts && typeof ft.counts === "object" ? ft.counts : null,
      session: ft.session || null,
    };
  }

  // One filter predicate for the follow-through register: the state filter and the
  // free-text query run on the SAME record set (table, counts and detail reconcile).
  function epFollowThroughMatches(row, filters) {
    if (!row || typeof row !== "object") return false;
    const state = String((filters && filters.state) || "all");
    const query = String((filters && filters.query) || "").trim().toUpperCase();
    if (state !== "all" && row.state !== state) return false;
    if (query) {
      const release = row.release || {};
      const hay = [row.eventId, row.symbol, row.name, row.cause, release.filingDay,
        release.releaseSession, release.alignment].filter(Boolean).join(" ").toUpperCase();
      if (!hay.includes(query)) return false;
    }
    return true;
  }

  function ftEvidenceText(step) {
    const ev = step && step.evidence ? step.evidence : {};
    switch (step && step.kind) {
      case "first_response":
        return `close ${fmt(ev.close)} vs previous close ${ev.previousClose == null ? "unavailable" : fmt(ev.previousClose)}; ${ev.closeAtOrAboveHoldLine ? "close at or above the 70% line" : "close below the 70% line"}`;
      case "delayed_response":
        return `close ${fmt(ev.close)} above the previous close ${fmt(ev.previousClose)}`;
      case "follow_through":
        return `high ${fmt(ev.high)} strictly above the prior episode high ${fmt(ev.priorEpisodeHigh)}`;
      case "pullback":
        return `close ${fmt(ev.close)} below the 70% line ${fmt(ev.holdLine)}; earnings-day low ${fmt(ev.edLow)} still held`;
      case "constructive_reset":
        return `close ${fmt(ev.close)} back at or above the 70% line ${fmt(ev.holdLine)} after the pullback on ${ev.pullbackSession || "an earlier session"}`;
      case "severe_failure":
        return `close ${fmt(ev.close)} strictly below the earnings-day low ${fmt(ev.edLow)}`;
      default:
        return "observable facts recorded on the record";
    }
  }

  function renderEpFollowThrough(page, epBoard) {
    const model = buildEpFollowThroughModel(epBoard);
    const section = make("section", "lab-ep lab-ep-ft");
    section.id = "lab-v1-artboard-ep-ft";
    section.dataset.labArtboard = "epft";
    section.dataset.ftStatus = model.status;
    section.appendChild(make("div", "lab-cap", "EP FOLLOW-THROUGH - FROZEN RULES - ENTRY AND EPISODE KEPT SEPARATE"));
    section.appendChild(make("h2", "", "EP follow-through - keep the entry and the episode separate"));
    section.appendChild(make("p", "lab-cap",
      "Each episode is walked over the stock's own dated candles, in session order, under the frozen rules. The entry outcome and the episode outcome are never collapsed into one label: without admitted fill evidence the entry stays Not evaluated, and a stop-out alone would not be an episode failure. No fills, returns or success rates are calculated."));

    if (model.status !== "ok") {
      section.dataset.ftEpisodes = "0";
      section.dataset.ftRecords = "0";
      section.dataset.ftShown = "0";
      section.dataset.ftUnmeasured = "0";
      section.dataset.ftEntryNotEvaluated = "0";
      const state = make("div", "lab-unk lab-ep-ft-unavailable",
        `The EP follow-through register is not available in this build. ${model.reason || "No reason is recorded."} No state is inferred.`);
      section.appendChild(state);
      page.appendChild(section);
      return;
    }

    const counts = model.counts || {};
    const states = counts.states || {};
    section.dataset.ftRulesVersion = model.rulesVersion || "";
    section.dataset.ftEpisodes = String(model.episodes.length);
    section.dataset.ftRecords = String(counts.records == null ? "" : counts.records);
    section.dataset.ftUnmeasured = String(counts.unmeasured == null ? model.unmeasured.length : counts.unmeasured);
    section.dataset.ftRepeated = String(counts.repeated == null ? "" : counts.repeated);
    section.dataset.ftEntryNotEvaluated = String(counts.entryOutcomes ? counts.entryOutcomes.not_evaluated : "");
    section.dataset.ftPathEntries = String(counts.pathEntries == null ? "" : counts.pathEntries);
    ["candidate", "first_response", "delayed_response", "follow_through", "pullback",
     "constructive_reset", "severe_failure"].forEach((name) => {
      section.setAttribute(`data-ft-count-${name.replace(/_/g, "-")}`, String(states[name] == null ? "" : states[name]));
    });

    const controls = make("div", "lab-card lab-ep-controls");
    const stateLabel = make("label", "", "Episode state ");
    const stateSelect = make("select", "");
    stateSelect.id = "lab-ep-ft-state-filter";
    [["all", "All states"], ["candidate", "Candidate - waiting for a response"],
     ["first_response", "First response"], ["delayed_response", "Delayed response"],
     ["follow_through", "Follow-through"], ["pullback", "Pullback"],
     ["constructive_reset", "Constructive reset"], ["severe_failure", "Severe failure"]]
      .forEach(([value, text]) => { const option = make("option", "", text); option.value = value; stateSelect.appendChild(option); });
    stateLabel.appendChild(stateSelect);
    controls.appendChild(stateLabel);
    const queryLabel = make("label", "", "Find an episode ");
    const query = make("input", ""); query.id = "lab-ep-ft-query"; query.type = "search";
    queryLabel.appendChild(query); controls.appendChild(queryLabel);
    const reset = make("button", "sm-btn sm-btn--secondary lab-ep-ft-reset", "Reset filters");
    reset.id = "lab-ep-ft-reset"; reset.type = "button"; controls.appendChild(reset);
    const definitions = make("div", "lab-ep-definitions");
    definitions.appendChild(ipoHeading("Follow-through rules", "Observable transitions only - frozen before outcomes"));
    definitions.appendChild(make("p", "lab-cap",
      `Version ${model.rulesVersion || "unavailable"}. ${model.rulebook && model.rulebook.scope ? model.rulebook.scope : ""} ${model.rulebook && model.rulebook.levels ? model.rulebook.levels : ""} Undefined or discretionary transitions stay Not evaluated.`));
    controls.appendChild(definitions);
    section.appendChild(controls);

    const countsLine = make("div", "lab-ep-counts");
    countsLine.setAttribute("aria-live", "polite");
    section.appendChild(countsLine);

    const rulesBox = make("details", "lab-card lab-ep-ft-rules");
    rulesBox.appendChild(make("summary", "", `Frozen rules (${model.rulesVersion || "unavailable"})`));
    if (model.rulebook && Array.isArray(model.rulebook.states)) {
      model.rulebook.states.forEach((rule) => {
        rulesBox.appendChild(make("p", "lab-cap", `${ftStateText(rule.name)} (${rule.kind || "state"}) - ${rule.definition || ""}`));
      });
    }
    if (model.rulebook && model.rulebook.alignment) {
      const align = model.rulebook.alignment;
      Object.keys(align).forEach((key) => {
        rulesBox.appendChild(make("p", "lab-cap", `Alignment ${key.replace(/_/g, " ")}: ${align[key]}`));
      });
    }
    section.appendChild(rulesBox);

    const tablePanel = make("div", "lab-card lab-ep-table-panel");
    tablePanel.appendChild(ipoHeading("Episodes", "Same cohort as the filters, counts and the selected path."));
    const table = document.createElement("table");
    table.className = "lab-ep-table lab-ep-ft-table";
    table.innerHTML = "<thead><tr><th scope=\"col\">Event</th><th scope=\"col\">Stock</th><th scope=\"col\">Cause</th><th scope=\"col\">Release session</th><th scope=\"col\">Entry outcome</th><th scope=\"col\">Episode state</th><th scope=\"col\">Next inspection</th></tr></thead><tbody></tbody>";
    tablePanel.appendChild(table);
    section.appendChild(tablePanel);

    const empty = make("div", "lab-unk lab-ep-ft-empty", "No episode matches. Change or reset the filters.");
    empty.hidden = true;
    section.appendChild(empty);

    const detail = make("div", "lab-card lab-ep-ft-detail");
    detail.setAttribute("aria-live", "polite");
    section.appendChild(detail);

    const unmeasuredBox = make("div", "lab-card lab-ep-ft-unmeasured");
    unmeasuredBox.appendChild(ipoHeading("Unmeasured records", "Kept visible, with reasons - never a silent empty."));
    const unmeasuredList = make("ul", "lab-ep-exclusion-list");
    const byReason = {};
    model.unmeasured.forEach((entry) => {
      const reason = String(entry.reason || "no reason recorded");
      byReason[reason] = byReason[reason] || { count: 0, examples: [] };
      byReason[reason].count += 1;
      if (byReason[reason].examples.length < 6 && entry.symbol) byReason[reason].examples.push(entry.symbol);
    });
    Object.keys(byReason).forEach((reason) => {
      const entry = byReason[reason];
      unmeasuredList.appendChild(make("li", "",
        `${entry.count} record(s): ${reason}${entry.examples.length ? " - for example " + entry.examples.join(", ") : ""}`));
    });
    if (!model.unmeasured.length) unmeasuredList.appendChild(make("li", "", "No record was left unmeasured by this build."));
    unmeasuredBox.appendChild(unmeasuredList);
    unmeasuredBox.appendChild(make("p", "lab-cap",
      "Unmeasured records keep their source dates and the exact reason; no transition is inferred for them."));
    section.appendChild(unmeasuredBox);
    section.appendChild(make("p", "lab-cap",
      "No fills or returns are calculated. Every date shown is a source date or an admitted session date; the view prints no current-time stamp and no live badge."));

    let selectedEventId = null;
    const showDetail = (row, shownCount) => {
      detail.replaceChildren();
      detail.appendChild(ipoHeading("Selected episode path", "The dated transitions, in session order."));
      const body = make("div", "lab-ep-detail-body lab-ep-ft-detail-body");
      if (!row) {
        body.appendChild(make("p", "lab-cap", "No episode matches these filters."));
        detail.appendChild(body);
        section.dataset.ftSelected = "";
        section.dataset.ftPathSteps = "0";
        return;
      }
      body.appendChild(make("h3", "", `Episode ${row.eventId || "-"}`));
      body.appendChild(make("p", "lab-cap", `Episodes shown after filters: ${shownCount} of ${model.episodes.length}.`));
      const release = row.release || {};
      addKv(body, "Stock (shared record)", `${row.symbol || "-"}${row.name ? " - " + row.name : ""}`);
      addKv(body, "Cause", row.cause === "non-earnings" ? "Non-earnings" : "Earnings");
      addKv(body, "Release alignment", `${release.filingDay || "undated"}${release.timing ? " - timing " + release.timing : " - timing unavailable"} - release session ${release.releaseSession || "unavailable"} (${release.alignment || "alignment unavailable"})`);
      if (release.note) addKv(body, "Alignment note", release.note);
      addKv(body, "Event-board reaction session", release.boardReactionSession ? `${release.boardReactionSession} (the S-55 join's own reading; the follow-through walk uses the aligned release session above)` : "Not measured on the event board");
      const levels = row.levels || {};
      addKv(body, "Episode levels (own candles)", `earnings-day low ${fmt(levels.edLow)} - high ${fmt(levels.edHigh)} - 70% line ${fmt(levels.holdLine)}`);
      addKv(body, "Response timing", row.episodeOutcome && row.episodeOutcome.responseTiming ? row.episodeOutcome.responseTiming.replace(/_/g, " ") : "unavailable");
      addKv(body, "Episode outcome", `${ftStateText(row.state)} - observed: ${(row.episodeOutcome && Array.isArray(row.episodeOutcome.observedTransitions) && row.episodeOutcome.observedTransitions.length) ? row.episodeOutcome.observedTransitions.map(ftStateText).join(", ") : "the release session only"}`);
      addKv(body, "Entry outcome", row.entryOutcome && row.entryOutcome.label === "not_evaluated"
        ? `Not evaluated - ${row.entryOutcome.reason || "no admitted fill evidence"}`
        : "Not evaluated");
      if (row.repeatedEpisode) {
        addKv(body, "Repeated episode", `Links back to ${row.repeatedEpisode.priorEventId || "an earlier episode"} (filed ${row.repeatedEpisode.priorFilingDay || "undated"}, release ${row.repeatedEpisode.priorReleaseSession || "unavailable"}). Separate event IDs are kept.`);
      } else {
        addKv(body, "Repeated episode", "First episode for this stock in the register.");
      }
      if (row.untradedSessions) {
        addKv(body, "Untraded sessions inside the window", `${row.untradedSessions} session(s) the name did not trade${row.untradedDates && row.untradedDates.length ? ": " + row.untradedDates.slice(0, 8).join(", ") : ""}${row.untradedTruncated ? " (list truncated)" : ""} - exposed, never bridged`);
      }
      if (row.skippedCandles && row.skippedCandles.length) {
        addKv(body, "Skipped candles", `${row.skippedCandles.length} session(s) with unusable values: ${row.skippedCandles.slice(0, 6).join(", ")}`);
      }
      body.appendChild(epFtSequenceNode(row));
      const pathList = make("ol", "lab-ep-ft-path");
      (row.path || []).forEach((step) => {
        const li = make("li", "lab-ep-ft-step");
        const head = make("div", "t");
        head.appendChild(make("b", "", String(step.session || "undated")));
        head.appendChild(epStamp(ftStateText(step.kind), ftStampClass(step.kind)));
        head.appendChild(make("span", "lab-cap", `session ${step.sessionsSinceRelease == null ? "-" : step.sessionsSinceRelease} after the release`));
        li.appendChild(head);
        li.appendChild(make("div", "ev", ftEvidenceText(step)));
        pathList.appendChild(li);
      });
      if (!(row.path || []).length) pathList.appendChild(make("li", "lab-ep-ft-step", "No transition is recorded for this episode."));
      body.appendChild(pathList);
      if (Array.isArray(row.notEvaluated) && row.notEvaluated.length) {
        const box = make("details", "lab-ep-flags");
        box.appendChild(make("summary", "", `Not evaluated (${row.notEvaluated.length})`));
        const list = make("ul", "lab-ep-flag-list");
        row.notEvaluated.forEach((note) => list.appendChild(make("li", "", note)));
        box.appendChild(list);
        body.appendChild(box);
      }
      body.appendChild(make("p", "lab-cap",
        "Observation only. The path keeps every observed transition; later candles never rewrite an earlier decision. The entry outcome stays separate from the episode outcome."));
      detail.appendChild(body);
      section.dataset.ftSelected = row.eventId || "";
      section.dataset.ftPathSteps = String((row.path || []).length);
    };

    const render = () => {
      const filters = { state: stateSelect.value, query: query.value };
      const filtered = model.episodes.filter((row) => epFollowThroughMatches(row, filters));
      section.dataset.ftShown = String(filtered.length);
      section.dataset.ftTableCount = String(filtered.length);
      countsLine.replaceChildren(
        make("span", "", `Episodes shown: ${filtered.length} of ${model.episodes.length}`),
        make("span", "", `States: first response ${states.first_response == null ? "-" : states.first_response} - delayed response ${states.delayed_response == null ? "-" : states.delayed_response} - follow-through ${states.follow_through == null ? "-" : states.follow_through} - pullback ${states.pullback == null ? "-" : states.pullback} - constructive reset ${states.constructive_reset == null ? "-" : states.constructive_reset} - severe failure ${states.severe_failure == null ? "-" : states.severe_failure}`),
        make("span", "", `Candidates (unmeasured): ${states.candidate == null ? "-" : states.candidate} of ${counts.records == null ? "-" : counts.records} record(s)`),
        make("span", "", `Entry outcomes: Not evaluated ${counts.entryOutcomes ? counts.entryOutcomes.not_evaluated : "-"} - no admitted fill evidence`),
        make("span", "", `Repeated episodes: ${counts.repeated == null ? "-" : counts.repeated} - transitions recorded: ${counts.pathEntries == null ? "-" : counts.pathEntries}`),
      );
      const tbody = table.querySelector("tbody");
      tbody.replaceChildren();
      filtered.forEach((row) => {
        const tr = document.createElement("tr");
        tr.dataset.eventId = String(row.eventId || "");
        tr.dataset.state = String(row.state || "");
        const eventCell = document.createElement("td");
        const eventButton = make("button", "lab-ep-select", String(row.eventId || "-"));
        eventButton.type = "button";
        eventButton.addEventListener("click", () => { selectedEventId = row.eventId; showDetail(row, filtered.length); });
        eventCell.appendChild(eventButton);
        tr.appendChild(eventCell);
        const release = row.release || {};
        [row.symbol || "-", row.cause === "non-earnings" ? "Non-earnings" : "Earnings",
         release.releaseSession || "-",
         "Not evaluated",
         ftStateText(row.state),
         EP_FT_NEXT[row.state] || "Read the dated path"].forEach((value) => {
          const td = document.createElement("td");
          td.textContent = String(value);
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
      empty.hidden = filtered.length !== 0;
      const selected = filtered.find((row) => row.eventId === selectedEventId) || filtered[0] || null;
      showDetail(selected, filtered.length);
    };
    [stateSelect].forEach((input) => input.addEventListener("change", render));
    query.addEventListener("input", render);
    reset.addEventListener("click", () => { stateSelect.value = "all"; query.value = ""; render(); });
    render();
    page.appendChild(section);
  }

  function renderEpBoard(page, epBoard) {
    const model = buildEpBoardModel(epBoard);
    const ftModel = buildEpFollowThroughModel(epBoard);
    const epFollowThroughByEventId = new Map();
    ftModel.episodes.forEach((episode) => {
      if (episode && episode.eventId) epFollowThroughByEventId.set(String(episode.eventId), episode);
    });
    const section = make("section", "lab-ep");
    section.id = "lab-v1-artboard-ep";
    section.dataset.labArtboard = "ep";
    section.dataset.epStatus = model.status;
    section.appendChild(make("div", "lab-cap", "EP RESEARCH · OBSERVATION ONLY · NO SCORE"));
    section.appendChild(make("h2", "", "EP events — news and the measured price response"));
    section.appendChild(make("p", "lab-cap", "EP means episodic pivot: a price and volume event. Each record is one source event. The board separates the news candidate (the source names a catalyst) from the measured price response (this build read the reaction session in its own candles). Nothing here is a recommendation."));

    const sourceBlock = () => {
      const s = model.source || {};
      const short = (sha) => sha ? String(sha).slice(0, 12) + "…" : "unavailable";
      const line1 = `Feed: ${s.feedFile || "unavailable"} · ${s.feedRows == null ? "—" : s.feedRows} source row(s) · sha ${short(s.feedSha256)}. Filing window: ${s.sourceWindow || "unavailable"}. Source capture: ${s.sourceCapturedAt || "unavailable"}.`;
      const rawRef = s.rawReference ? `${s.rawReference.path} ${s.rawReference.matchesFrozen ? "(frozen hash verified)" : "(hash NOT verified)"}` : "unavailable";
      const rawExtract = s.rawExtract ? `${s.rawExtract.path} ${s.rawExtract.matchesFrozen ? "(frozen hash verified)" : "(hash NOT verified)"}` : "unavailable";
      const line2 = `Raw reference: ${rawRef}. Extraction: ${rawExtract}. Page dateModified (source): ${s.pageDateModifiedUtc || "unavailable"}. Rights: ${s.rightsStatus || "unverified"} — internal reference only, not a live feed.`;
      const line3 = "Every date on this board is a source date. The board prints no current-time stamp.";
      const wrap = make("div", "lab-ep-source");
      wrap.appendChild(make("p", "lab-cap", line1));
      wrap.appendChild(make("p", "lab-cap", line2));
      wrap.appendChild(make("p", "lab-cap", line3));
      return wrap;
    };

    if (model.status !== "ok") {
      section.dataset.selectedCohortCount = "0";
      section.dataset.epEventsTotal = "0";
      section.dataset.epNotEvaluated = "false";
      const state = make("div", "lab-unk lab-ep-unavailable",
        `The EP board source is not available in this build. ${model.reason || "No reason is recorded."} No events are shown and nothing is inferred. The board needs the frozen raw reference, its extraction and the earnings feed.`);
      section.appendChild(state);
      section.appendChild(sourceBlock());
      page.appendChild(section);
      return;
    }

    /* Preview 23a parity: a computed ladder over the register — one record is one
       source event; counts are computed from the records on this board, never
       constants. */
    const ladder = make("div", "lab-ladder");
    const ladderTotal = model.events.length;
    const ladderCandidates = model.events.filter((entry) => entry.state === "candidate").length;
    const ladderConfirmed = model.events.filter((entry) => entry.state === "price_confirmed").length;
    const ladderExcluded = model.counts && model.counts.excluded != null
      ? Number(model.counts.excluded)
      : model.excluded.reduce((sum, entry) => sum + (Number(entry.count) || 0), 0);
    const ladderCell = (name, count, sub, widthPct, color, empty) => {
      const cell = make("div", "lad");
      cell.appendChild(make("div", "nm", name));
      cell.appendChild(make("div", "ct" + (count === 0 ? " zero" : ""), String(count)));
      const fun = make("div", "fun" + (empty ? " is-empty" : ""));
      if (!empty && count > 0 && ladderTotal > 0) {
        const bar = make("i");
        bar.style.width = widthPct;
        bar.style.background = color;
        fun.appendChild(bar);
      }
      cell.appendChild(fun);
      cell.appendChild(make("div", "sub", sub));
      return cell;
    };
    const pct = (n) => ladderTotal > 0 ? (n / ladderTotal * 100).toFixed(2) + "%" : "0%";
    ladder.appendChild(ladderCell("Event records", ladderTotal, "One record is one source event", "100%", "var(--ink)", false));
    ladder.appendChild(ladderCell("Waiting for response", ladderCandidates, "Response not measured yet — not an entry signal", pct(ladderCandidates), "var(--blue)", false));
    ladder.appendChild(ladderCell("Response measured", ladderConfirmed, "Read in this build's own candles", pct(ladderConfirmed), "var(--ink-muted)", false));
    ladder.appendChild(ladderCell("Excluded with reasons", ladderExcluded, "Kept visible, with reasons — not failed events", "0%", "var(--ink-muted)", true));
    ladder.dataset.ladderEvents = String(ladderTotal);
    ladder.dataset.ladderCandidates = String(ladderCandidates);
    ladder.dataset.ladderConfirmed = String(ladderConfirmed);
    ladder.dataset.ladderExcluded = String(ladderExcluded);
    section.appendChild(ladder);

    const controls = make("div", "lab-card lab-ep-controls");
    const makeSelect = (id, label, values) => {
      const wrap = make("label", "", label + " ");
      const select = make("select", ""); select.id = id;
      values.forEach(([value, text]) => { const option = make("option", "", text); option.value = value; select.appendChild(option); });
      wrap.appendChild(select); controls.appendChild(wrap); return select;
    };
    const causeFilter = makeSelect("lab-ep-cause-filter", "Cause of the move", [
      ["all", "All causes"],
      ["earnings", "Earnings filing"],
      ["non_earnings", "Non-earnings price/volume event"],
      ["order", "Order news — not evaluated"],
      ["policy", "Policy news — not evaluated"],
      ["guidance", "Guidance news — not evaluated"],
    ]);
    const responseFilter = makeSelect("lab-ep-response-filter", "Price response", [
      ["all", "All states"],
      ["candidate", "News candidate — response not measured yet"],
      ["price_confirmed", "Price response measured"],
    ]);
    const classFilter = makeSelect("lab-ep-class-filter", "Event class", [
      ["all", "All classes"],
      ["reverse", "Reversed gap (source label)"],
      ["delayed", "Delayed EP"],
      ["ipo_ep", "IPO + EP"],
    ]);
    const queryLabel = make("label", "", "Find an event ");
    const query = make("input", ""); query.id = "lab-ep-query"; query.type = "search"; queryLabel.appendChild(query); controls.appendChild(queryLabel);
    const reset = make("button", "sm-btn sm-btn--secondary lab-ep-reset", "Reset filters"); reset.id = "lab-ep-reset"; reset.type = "button"; controls.appendChild(reset);
    const definitions = make("div", "lab-ep-definitions");
    definitions.appendChild(ipoHeading("Board rules", "Observation first · no success score"));
    definitions.appendChild(make("p", "lab-cap", "One record is one source event. The event ID is distinct per source row. A candidate means the source names a catalyst and this build has not measured a reaction session for it; price response measured means the reaction session exists in this build's own candles and the board read it. The source gap status (continued, faded, reversed, recovered) is a source label, kept beside the measured earnings-day low state. Source flags are preserved; duplicate-looking rows stay separate and are never merged."));
    controls.appendChild(definitions);
    section.appendChild(controls);

    const counts = make("div", "lab-ep-counts");
    counts.setAttribute("aria-live", "polite");
    section.appendChild(counts);
    const notEval = make("div", "lab-unk lab-ep-not-evaluated",
      "Order, policy and guidance news have no admitted detector in this build. These classes stay Not evaluated — no event is invented and the empty list is not a success.");
    notEval.hidden = true;
    section.appendChild(notEval);
    const board = make("div", "lab-ep-board");
    section.appendChild(board);
    section.appendChild(make("p", "lab-cap lab-ep-board-caption",
      "Counts cover the records on this board only. Strip positions are schematic, not prices. The news time and the price response are two separate marks. The source is a reference capture — no live event feed is admitted."));
    const empty = make("div", "lab-unk lab-ep-empty", "No event matches. Change or reset the filters.");
    empty.hidden = true;
    section.appendChild(empty);

    const tablePanel = make("div", "lab-card lab-ep-table-panel");
    tablePanel.appendChild(ipoHeading("Events", "Same cohort as the filters, cards, counts and detail."));
    const table = document.createElement("table");
    table.className = "lab-ep-table";
    table.innerHTML = "<thead><tr><th scope=\"col\">Event</th><th scope=\"col\">Stock</th><th scope=\"col\">Name</th><th scope=\"col\">Cause</th><th scope=\"col\">Catalyst date</th><th scope=\"col\">Response</th><th scope=\"col\">State</th><th scope=\"col\">Class</th></tr></thead><tbody></tbody>";
    tablePanel.appendChild(table);
    section.appendChild(tablePanel);

    const exclusions = make("div", "lab-card lab-ep-exclusions");
    exclusions.appendChild(ipoHeading("Exclusions", "Kept visible, with reasons."));
    if (model.excluded.length) {
      const ul = make("ul", "lab-ep-exclusion-list");
      model.excluded.forEach((entry) => {
        const li = make("li", "");
        li.dataset.reason = String(entry.reason || "");
        li.textContent = `${entry.count == null ? "—" : entry.count} record(s): ${entry.reason || "no reason recorded"}${entry.examples && entry.examples.length ? " — for example " + entry.examples.slice(0, 6).join(", ") : ""}`;
        ul.appendChild(li);
      });
      exclusions.appendChild(ul);
    } else {
      exclusions.appendChild(make("p", "lab-cap", "No source record was excluded by this build."));
    }
    if (model.counts) {
      exclusions.appendChild(make("p", "lab-cap", `Source window ${model.source && model.source.sourceWindow || "unavailable"}: ${model.counts.filingDays} filing day(s) carry records; ${model.counts.zeroRecordDays} calendar day(s) in the span carry no record (weekends included). Forward filing-window estimates tonight: ${model.counts.estimatedAhead} — counted, not shown as events.`));
    }
    section.appendChild(exclusions);

    const detail = make("div", "lab-card lab-ep-detail");
    detail.setAttribute("aria-live", "polite");
    detail.appendChild(ipoHeading("Selected event", "Same cohort as the filters, cards, counts and table."));
    section.appendChild(detail);
    section.appendChild(sourceBlock());

    const causeLabel = (value) => value === "non-earnings" ? "Non-earnings" : "Earnings";
    const stateLabel = (value) => value === "price_confirmed" ? "Response measured" : "News only";
    const classText = (row) => {
      const parts = [];
      if (row.flags && row.flags.reverse) parts.push("Reversed gap");
      if (row.flags && row.flags.delayed) parts.push("Delayed EP");
      if (row.flags && row.flags.ipo) parts.push("IPO + EP");
      return parts.length ? parts.join(" · ") : "None";
    };

    let selectedEventId = null;
    const showDetail = (row, cohortCount) => {
      detail.querySelectorAll(".lab-ep-detail-body").forEach((node) => node.remove());
      const body = make("div", "lab-ep-detail-body");
      body.appendChild(make("h3", "", row ? `Event ${row.eventId}` : "No events match these filters"));
      body.appendChild(make("p", "lab-cap", `Events shown after filters: ${cohortCount} of ${model.events.length}.`));
      if (row) {
        const ftEpisode = epFollowThroughByEventId.get(String(row.eventId || ""));
        const stripBig = make("div", "lab-ep-strip-big");
        stripBig.appendChild(epTimelineStrip(row, { big: true }));
        body.appendChild(stripBig);
        const illusRow = make("p", "lab-ep-illus-row");
        illusRow.appendChild(make("span", "lab-illus", "Schematic · not price history"));
        illusRow.appendChild(make("span", "lab-cap", "The strip draws two separate marks: the publication (news) mark and the price-response mark. Positions are schematic; every date is a source date."));
        body.appendChild(illusRow);
        addKv(body, "Stock (shared record)", `${row.symbol}${row.name ? " · " + row.name : " · no company name in the source"}`);
        addKv(body, "Cause", causeLabel(row.cause) + (row.catalyst && row.catalyst.note ? ` — ${row.catalyst.note}` : ""));
        addKv(body, "State", row.state === "price_confirmed" ? "Price response measured (this build's own candles)" : "News candidate — response not measured yet");
        addKv(body, "Catalyst date (source)", row.catalyst && row.catalyst.filingDay || "Not dated in the source");
        addKv(body, "Source event time", row.catalyst && row.catalyst.sourceEventTsMs
          ? `${row.catalyst.sourceEventTsMs} ms epoch · ${row.catalyst.sourceEventUtc} (UTC)`
          : "No source event time on this record");
        addKv(body, "Timing / quarter (source)", [row.catalyst && row.catalyst.timing, row.catalyst && row.catalyst.quarterLabel].filter(Boolean).join(" · ") || "Unavailable");
        if (row.reaction && row.reaction.measured) {
          addKv(body, "Reaction session (measured)", `${row.reaction.session} · ${row.reaction.sessionsSince} session(s) before the saved session`);
          addKv(body, "Relative volume at the reaction", finite(row.reaction.reactionRvol) ? `${Number(row.reaction.reactionRvol).toFixed(2)}× the 20-session mean volume` : "Unavailable");
          addKv(body, "Earnings-day high / low (join input)", `${fmt(row.reaction.edHigh)} / ${fmt(row.reaction.edLow)}`);
          addKv(body, "Earnings-day low state (measured)", row.reaction.edLowHeld === true
            ? "Held — no close below the earnings-day low since the filing"
            : row.reaction.edLowHeld === false
              ? "Broken — a close printed below the earnings-day low"
              : "Unavailable for this record");
          if (row.reaction.note) addKv(body, "Reaction note", row.reaction.note);
        } else if (row.reaction) {
          addKv(body, "Reaction session", `Not measured — ${row.reaction.reason || "no reason recorded"}`);
        }
        const src = row.sourceStatus || {};
        addKv(body, "Source gap status (label)", src.gapStatus || "Unavailable in the source record");
        addKv(body, "Source gap / first day %", `${finite(src.gapPct) ? Number(src.gapPct).toFixed(2) + "%" : "—"} / ${finite(src.firstDayPct) ? Number(src.firstDayPct).toFixed(2) + "%" : "—"} (source-computed)`);
        addKv(body, "Source earnings-day low broken", src.edLowBroken === true ? `Yes${src.edLowBrokenDate ? " · " + src.edLowBrokenDate : ""} (source claim)` : src.edLowBroken === false ? "No (source claim)" : "Unavailable in the source record");
        addKv(body, "Source D1 candle / quality", `${src.d1CandleLabel || "—"} / ${src.quality || "—"}${src.verdict ? " · " + src.verdict : ""}`);
        if (finite(src.epsYoy) || finite(src.revYoy)) addKv(body, "Source EPS / revenue YoY", `${finite(src.epsYoy) ? Number(src.epsYoy).toFixed(0) + "%" : "—"} / ${finite(src.revYoy) ? Number(src.revYoy).toFixed(0) + "%" : "—"}`);
        if (row.delayed) {
          addKv(body, "Delayed-EP join (measured)", `Age ${row.delayed.ageSessions} session(s) · close ${fmt(row.delayed.close)} vs the 70% hold line ${fmt(row.delayed.holdLevel)} and the 20-session average ${fmt(row.delayed.sma20)} · consolidation drift ${fmt(row.delayed.consolDriftPct)}%`);
          if (row.delayed.sourceUrl) addKv(body, "Delayed filing source", String(row.delayed.sourceUrl));
        }
        if (row.ipo) {
          addKv(body, "IPO cross-link", `${row.ipo.symbol} is in the IPO cohort — the same stock record, not a second record. Listed ${row.ipo.listed || "unavailable"}; segment ${row.ipo.origin || "unavailable"}; identity ${row.ipo.identityState || "unknown"}; stage ${row.ipo.stage || "unavailable"}.`);
          const jumpWrap = make("p", "lab-ep-jump-wrap");
          const jump = make("button", "sm-btn sm-btn--secondary lab-ep-jump", "Open the IPO cohort section"); jump.type = "button";
          jump.addEventListener("click", () => {
            const target = document.getElementById("lab-v1-artboard-ipo");
            if (target) {
              target.scrollIntoView({ behavior: "smooth", block: "start" });
              const focusable = target.querySelector("button, select, input, a");
              if (focusable) focusable.focus();
            }
          });
          jumpWrap.appendChild(jump);
          body.appendChild(jumpWrap);
        } else {
          addKv(body, "IPO cross-link", "This stock is not in the IPO cohort in this build.");
        }
        if (row.flagged && row.flagged.length) {
          const box = make("details", "lab-ep-flags");
          box.appendChild(make("summary", "", `Source flags (${row.flagged.length})`));
          const list = make("ul", "lab-ep-flag-list");
          row.flagged.forEach((flag) => list.appendChild(make("li", "", flag)));
          box.appendChild(list);
          body.appendChild(box);
        }
        const chkModel = epCauseChecklistModel(row, epReviewState(row));
        body.appendChild(ipoHeading("Check the cause", "Five questions; each keeps its own state — Known, Unknown or Needed."));
        body.appendChild(epChecklistNode(row, chkModel));
        body.appendChild(epOutcomesNode(row, ftEpisode));
        body.dataset.chkKnown = String(chkModel.known);
        body.dataset.chkStates = chkModel.rows.map((entry) => entry.state).join(",");
        body.dataset.entryOutcome = "not_evaluated";
        body.dataset.episodeOutcome = ftEpisode ? String(ftEpisode.state || "") : "";
        /* S-68 · candidate catalyst annotation (screen 25c): proposed through the
           SAME assistant service; quoted provenance; UNREVIEWED until you press
           Accept / Reject / Unknown. A review re-renders this detail so the
           checklist above reflects the RECORDED REVIEW — never the suggestion. */
        body.appendChild(ipoHeading("Candidate catalyst annotation", "Proposed by the assistant; nothing is used until you review it."));
        const annHost = make("div", "lab-ep-ann");
        annHost.id = "lab-ep-ann";
        body.appendChild(annHost);
        try {
          if (window.SATMapsAssistant && typeof window.SATMapsAssistant.renderAnnotation === "function") {
            window.SATMapsAssistant.renderAnnotation(annHost, {
              symbol: row.symbol, eventId: row.eventId,
              session: (typeof DATA !== "undefined" && DATA && DATA.session) || null,
            }, { onReview: () => { showDetail(row, cohortCount); } });
          } else {
            annHost.appendChild(make("p", "lab-cap", "The annotation component is not present in this build."));
          }
        } catch (_) { /* the annotation is never fatal */ }
        /* S-68 · the event's own inline Explain disclosure — the SAME service. */
        body.appendChild(labExplainSlot("ep", "Summarise evidence", {
          symbol: row.symbol, eventId: row.eventId,
          session: (typeof DATA !== "undefined" && DATA && DATA.session) || null,
        }));
        body.appendChild(make("p", "lab-cap", "Observation only. The board computes no score and shows no current-time stamp; every date above is a source date."));
      }
      detail.appendChild(body);
      selectedEventId = row && row.eventId || null;
    };

    const render = () => {
      const filters = { cause: causeFilter.value, response: responseFilter.value, class: classFilter.value, query: query.value };
      const filtered = model.events.filter((row) => epBoardMatches(row, filters));
      const unsupported = ["order", "policy", "guidance"].includes(filters.cause);
      const sum = (pred) => filtered.filter(pred).length;
      section.dataset.selectedCohortCount = String(filtered.length);
      section.dataset.epEventsTotal = String(model.events.length);
      section.dataset.epCandidateCount = String(sum((r) => r.state === "candidate"));
      section.dataset.epConfirmedCount = String(sum((r) => r.state === "price_confirmed"));
      section.dataset.epEarningsCount = String(sum((r) => r.cause === "earnings"));
      section.dataset.epNonEarningsCount = String(sum((r) => r.cause === "non-earnings"));
      section.dataset.epReverseCount = String(sum((r) => r.flags && r.flags.reverse));
      section.dataset.epDelayedCount = String(sum((r) => r.flags && r.flags.delayed));
      section.dataset.epIpoCount = String(sum((r) => r.flags && r.flags.ipo));
      section.dataset.epFlaggedCount = String(sum((r) => Array.isArray(r.flagged) && r.flagged.length));
      section.dataset.epExcludedCount = String(model.counts ? model.counts.excluded : 0);
      section.dataset.epNotEvaluated = String(unsupported);
      notEval.hidden = !unsupported;
      const countsBits = [
        `Events shown: ${filtered.length} of ${model.events.length}`,
        `News candidates: ${section.dataset.epCandidateCount} · Price response measured: ${section.dataset.epConfirmedCount}`,
        `Earnings: ${section.dataset.epEarningsCount} · Non-earnings: ${section.dataset.epNonEarningsCount}`,
        `Reversed gap: ${section.dataset.epReverseCount} · Delayed EP: ${section.dataset.epDelayedCount} · IPO + EP: ${section.dataset.epIpoCount}`,
        `Excluded from this board: ${section.dataset.epExcludedCount} — reasons below`,
        `Flagged records kept separate: ${section.dataset.epFlaggedCount}`,
      ];
      counts.replaceChildren(...countsBits.map((text) => make("span", "", text)));
      board.replaceChildren();
      const tbody = table.querySelector("tbody");
      tbody.replaceChildren();
      filtered.forEach((row) => {
        const card = make("button", "lab-ep-event-card");
        card.type = "button";
        card.dataset.eventId = String(row.eventId || "");
        card.dataset.cause = String(row.cause || "");
        card.dataset.state = String(row.state || "");
        const head = make("div", "t");
        head.appendChild(make("b", "", String(row.symbol || "—")));
        head.appendChild(make("span", "", causeLabel(row.cause)));
        head.appendChild(epStamp(EP_STATE_WORD(row.state), EP_STATE_STAMP_CLS(row.state)));
        card.appendChild(head);
        const stripWrap = make("div", "lab-ep-strip-wrap");
        stripWrap.appendChild(epTimelineStrip(row, {}));
        card.appendChild(stripWrap);
        const reactionText = row.reaction && row.reaction.measured
          ? `response ${row.reaction.session} · ${row.reaction.sessionsSince} session(s) before the saved session`
          : `response not measured yet — ${row.reaction ? row.reaction.reason : "no reason recorded"}`;
        card.appendChild(make("div", "i", `Catalyst ${(row.catalyst && row.catalyst.filingDay) || "undated"} · ${reactionText}`));
        card.appendChild(make("div", "lab-cap", `Class: ${classText(row)} · source: ${row.sourceStatus && row.sourceStatus.gapStatus || "status unavailable"} · the news mark and the response mark are separate.`));
        card.addEventListener("click", () => { selectedEventId = row.eventId; showDetail(row, filtered.length); });
        board.appendChild(card);

        const tr = document.createElement("tr");
        tr.dataset.eventId = String(row.eventId || "");
        const eventCell = document.createElement("td");
        const eventButton = make("button", "lab-ep-select", String(row.eventId || "—"));
        eventButton.type = "button";
        eventButton.addEventListener("click", () => { selectedEventId = row.eventId; showDetail(row, filtered.length); });
        eventCell.appendChild(eventButton);
        tr.appendChild(eventCell);
        [row.symbol || "—", row.name || "—", causeLabel(row.cause),
         (row.catalyst && row.catalyst.filingDay) || "—",
         row.reaction && row.reaction.measured ? `${row.reaction.session} (${row.reaction.sessionsSince})` : "not measured",
         stateLabel(row.state), classText(row)].forEach((value) => {
          const td = document.createElement("td");
          td.textContent = String(value);
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
      section.dataset.epCardCount = String(board.children.length);
      section.dataset.epStripCount = String(board.querySelectorAll("svg.ep-strip").length);
      section.dataset.epTableCount = String(tbody.children.length);
      empty.hidden = filtered.length !== 0;
      const selected = filtered.find((row) => row.eventId === selectedEventId) || filtered[0] || null;
      showDetail(selected, filtered.length);
    };
    [causeFilter, responseFilter, classFilter].forEach((input) => input.addEventListener("change", render));
    query.addEventListener("input", render);
    reset.addEventListener("click", () => {
      causeFilter.value = "all";
      responseFilter.value = "all";
      classFilter.value = "all";
      query.value = "";
      render();
    });
    render();
    page.appendChild(section);
  }

  function addArtboard(parent, id, flagTitleText) {
    const flag = make("div", "lab-flagtitle", flagTitleText);
    parent.appendChild(flag);
    const ab = make("section", "lab-ab");
    ab.dataset.labArtboard = id;
    ab.id = `lab-v1-artboard-${id}`;
    const banner = make("div", "lab-banner");
    const arr = make("span", "arrow", "\u25bc");
    banner.append(arr, "This research engine has not passed safety review. Lab results are unverified and must not guide decisions. Read the audit.");
    ab.appendChild(banner);
    const body = make("div", "lab-body");
    ab.appendChild(body);
    parent.appendChild(ab);
    return body;
  }

  // 18a — Lab Overview
  function renderQueue(root, lab) {
    const rows = (lab.queue && lab.queue.rows) || [];
    const ledger = (lab.ledger && lab.ledger.entries) || [];
    /* V1-C (2026-10-07, amateur-comprehension pass): the visible heading led with the
       mockup's own reference number, "18a", which means nothing to a reader, and then
       chained three facts with middle dots. The artboard id stays "18a" (selectors and
       evidence reference it); only the words on screen change. */
    const body = addArtboard(root, "18a", `Lab overview: ${rows.length} research items, ${ledger.length} recorded runs`);
    const explanation = make("p", "lab-source-note",
      "Research only: results do not change plans. Information-only items are not approvals. Owner decisions require owner action. Rejected items are counted separately. Counts below mean kept, not enough evidence, blocked, and waiting.");
    body.appendChild(explanation);
    const sources = make("details", "lab-source-details");
    sources.innerHTML = `<summary>Source file names</summary><div>queue.json = research items · ledger.jsonl = recorded runs. Original source titles and research questions remain on each row and in its details. Artboard layout follows the Newsprint Edition section 6.4 reference; each card keeps its own artboard id (18a to 18g) for evidence.</div>`;
    body.appendChild(sources);

    // Ladder
    const ladder = make("div", "lab-ladder");
    let k = 0, ins = 0, blk = 0, que = 0, definitionNeeded = 0;
    rows.forEach((r) => {
      if (r.status === "blocked" || r.blocked_by) blk++;
      else if (r.verdict === "KEEP") k++;
      else if (r.verdict === "INSUFFICIENT") ins++;
      else if (r.status === "definition_needed") definitionNeeded++;
      else que++;
    });
    const total = Math.max(1, rows.length);

    // 1 - Shadow
    const lad1 = make("div", "lad");
    lad1.append(make("div", "nm", "1 · Research only"), make("div", "ct", String(rows.length)));
    const fun1 = make("div", "fun");
    fun1.innerHTML = `<i style="width:${(k/total*100).toFixed(2)}%;background:var(--up)"></i>` +
      `<i style="width:${(ins/total*100).toFixed(2)}%;background:var(--warn)"></i>` +
      `<i style="width:${(blk/total*100).toFixed(2)}%;background:var(--down)"></i>` +
      `<i style="width:${(que/total*100).toFixed(2)}%;background:var(--ink-muted)"></i>`;
    /* V1-C (2026-10-07): five counts chained with middle dots, read as one long
       label. Same five numbers, now short sentences. */
    lad1.append(fun1, make("div", "sub",
      `${k} kept. ${ins} with not enough evidence. ${blk} blocked. ${que} waiting. ${definitionNeeded} with no definition yet.`),
      make("span", "arr", "\u25b6"));
    ladder.appendChild(lad1);

    // 2 - Advisory
    const lad2 = make("div", "lad");
    lad2.append(make("div", "nm", "2 · Information only"), make("div", "ct zero", "0"), make("div", "fun is-empty"), make("div", "sub", "none promoted · audit open"), make("span", "arr", "\u25b6"));
    ladder.appendChild(lad2);

    // 3 - Gate
    const lad3 = make("div", "lad");
    lad3.append(make("div", "nm", "3 · Owner decision"), make("div", "ct zero", "0"), make("div", "fun is-empty"), make("div", "sub", "owner decision only"), make("span", "arr", "\u25b6"));
    ladder.appendChild(lad3);

    // 4 - Retired
    const lad4 = make("div", "lad");
    lad4.append(make("div", "nm", "4 · Rejected"), make("div", "ct zero", "0"), make("div", "fun is-empty"), make("div", "sub", "no rejected items yet"));
    ladder.appendChild(lad4);

    // Card States frame
    const states = make("div", "lad-states");
    /* V1-C (2026-10-07): "Card states · drag is off; the owner promotes items outside
       this screen" was a middle-dot chain of three unrelated facts. Same facts, now
       sentences, and "promote" says who does it. */
    /* The three examples keep the tool's own short names (they are what a card
       really says) and carry the plain meaning in the title, so a reader is not
       left with R1 / POST_BREAKOUT_PULLBACK / E3 and no way in. */
    /* S-17 (2026-10-10, orch36): the "selected" example carried a bare green KEEP stamp and the
       title "A kept item with its own question and the evidence behind it." On this build that is
       false — design/lab/queue.json carries 85 rows, all `queued` (84) or `definition_needed` (1),
       zero verdicts — and the ladder's own count line already reads "0 kept", while the same row
       number on the queue board renders #01 WAITING. The reference render was a design dummy, so it
       could show a kept card; a product build must not assert a state its own payload does not
       contain. The strip keeps demonstrating the KEEP stamp shape (that is what a kept card looks
       like), but now says it is an example and carries the same unverified qualifier the result
       panels use, so nothing on screen claims a kept row that does not exist. */
    states.innerHTML = `<div class="lab-cap">Card states. These three cards show the shapes a card can take — they are examples, not this build's rows. Cards cannot be dragged. The owner moves an item to the next stage outside this screen.</div>` +
      `<div class="frames">` +
      `<div class="fr"><em>at rest</em><div class="qc st-queued" title="A card as it sits on the board: row number, status stamp, and the idea in a few words."><div class="t"><b>#02</b><span class="sm-stamp st-q">Waiting</span></div><div class="i" title="R1: the first recorded question in the research source.">RS for long bases (R1)</div></div></div>` +
      `<div class="fr"><em>on hover</em><div class="qc st-queued is-hover" title="The same card with the pointer over it, so the row under the cursor is obvious."><div class="t"><b>#03</b><span class="sm-stamp st-q">Waiting</span></div><div class="i" title="POST_BREAKOUT_PULLBACK: a setup name from the source — a breakout, then a pullback.">POST_BREAKOUT_PULLBACK</div></div></div>` +
      `<div class="fr"><em>selected</em><div class="qc st-keep is-sel" title="What a kept card looks like. This build has no kept row: every queued item is still waiting or has no definition yet."><div class="t"><b>#01</b><span class="sm-stamp sm-stamp--up">Kept</span><span class="lab-prov">Example</span></div><div class="i" title="E1, E2 and E3 are the tool's three entry styles: breakout, pullback and retest.">Entry styles E1/E2/E3</div></div></div>` +
      `</div>`;
    ladder.appendChild(states);
    body.appendChild(ladder);

    // 8-category Board
    /* V1-C (2026-10-07, BananaPatterns audit §3: "SatMaps receipt still records coded
       headers"): the group headings printed the internal type keys (policy, overlay,
       cell, feature, detector, regime, study, process) with no meaning attached. The
       keys still drive the grouping and stay in the heading's title for traceability;
       the visible words are what the group holds. */
    const CAT_WORDS = {
      policy: "Rules the tool follows",
      overlay: "Layers drawn on the chart",
      cell: "Breadth and heat cells",
      feature: "Measures computed from prices",
      detector: "Detectors that raise a flag",
      regime: "Market regime studies",
      study: "Studies and statistics",
      process: "Process and operations",
    };
    const board = make("div", "lab-board");
    const categories = ["policy", "overlay", "cell", "feature", "detector", "regime", "study", "process"];
    /* One key for the whole board, instead of the same sentence on all 85 cards
       (audit §3 Lab: "Show missing-input impact once"). */
    const boardKey = make("p", "lab-boardkey",
      "What we know and what is missing is listed on each card: the question, what a test needs first, what is still missing, and the source. The board keeps every item, including the ones still waiting for input.");
    body.appendChild(boardKey);
    const lockSvg = `<svg class="lk" width="12" height="13" viewBox="0 0 12 13" style="color:var(--down)"><rect x="1" y="6" width="10" height="7" fill="currentColor"/><path d="M3 6V4a3 3 0 0 1 6 0v2" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>`;

    categories.forEach((cat) => {
      const catRows = rows.filter((r) => String(r.type || "").toLowerCase() === cat);
      if (!catRows.length) return;
      const qg = make("div", "qg");
      const qgh = make("div", "qg-h");
      qgh.innerHTML = `<span>${escapeHtml(CAT_WORDS[cat] || cat)}</span><span>${catRows.length}</span>`;
      qgh.title = "Internal type: " + cat;
      qg.appendChild(qgh);

      catRows.forEach((r) => {
        const isBlocked = r.status === "blocked" || !!r.blocked_by;
        let stCls = "st-queued", stampCls = "st-q";
        const badge = queueStatusLabel(r);
        if (isBlocked) { stCls = "st-blocked"; stampCls = "st-b"; }
        else if (r.verdict === "KEEP") { stCls = "st-keep"; stampCls = "sm-stamp--up"; }
        else if (r.verdict === "INSUFFICIENT") { stCls = "st-insuff"; stampCls = "sm-stamp--warn"; }

        const qc = make("div", `qc ${stCls}`);
        qc.tabIndex = 0;
        qc.setAttribute("role", "article");
        qc.setAttribute("aria-label", `Research item ${r.row}, status: ${badge}. ${r.idea || ""}`);
        qc.title = `#${r.row} ${r.idea || ""} — ${r.hypothesis || ""}`;
        qc.innerHTML = `<div class="t"><b>#${String(r.row).padStart(2, "0")}</b><span class="sm-stamp ${stampCls}">${escapeHtml(badge)}</span>${isBlocked ? lockSvg : ""}</div>` +
          `<div class="i">${escapeHtml(r.idea || "Unnamed row")}</div>`;
        const details = make("details", "lab-item-details");
        details.innerHTML = `<summary>What is missing</summary>` +
          `<div><b>Question:</b> ${escapeHtml(r.hypothesis || "Not supplied")}</div>` +
          `<div><b>Before any test:</b> ${escapeHtml(r.test || "Not supplied")}</div>` +
          `<div><b>Still needed:</b> ${escapeHtml(r.depends || "Not supplied")}</div>` +
          `<div><b>Source details:</b> ${escapeHtml(r.annex || "Not supplied")}</div>`;
        qc.appendChild(details);
        qg.appendChild(qc);
      });
      board.appendChild(qg);
    });
    body.appendChild(board);
  }

  function queueStatusLabel(row) {
    if (row.status === "blocked" || row.blocked_by) return "Blocked";
    if (row.verdict === "KEEP") return "Kept";
    if (row.verdict === "INSUFFICIENT") return "Not enough evidence";
    if (row.status === "definition_needed") return "Definition needed / Not tested";
    return "Waiting";
  }

  // 18b — Self-check Cell Study
  function renderSelfCheck(root, lab) {
    const report = lab.selfCheck;
    const body = addArtboard(root, "18b", "18b · Row result · cell study");
    const two = make("div", "lab-two");

    // Rail with queue preview
    const rail = make("div", "lab-rail");
    rail.innerHTML = `<div class="lab-h">Queue <small>sample rows</small></div>`;
    const rows = (lab.queue && lab.queue.rows) || [];
    rows.slice(0, 10).forEach((r) => {
      const isSelected = !!(report && report.cells && report.cells.length && r.row === 1);
      const isBlocked = r.status === "blocked" || !!r.blocked_by;
      const rawEvidence = r.evidenceLabel || (isBlocked ? "BLOCKED" : r.verdict ? r.verdict : r.status ? String(r.status).toUpperCase() : "QUEUED");
      const visibleEvidence = String(rawEvidence).replace(/\bINSUFFICIENT\b/gi, "Not enough evidence")
        .replace(/\bBLOCKED\b/gi, "Blocked").replace(/\bQUEUED\b/gi, "Waiting").replace(/\bKEEP\b/gi, "Kept");
      let stCls = "st-queued", stampCls = "st-q";
      if (rawEvidence.includes("KEEP")) { stCls = "st-keep"; stampCls = "sm-stamp--up"; }
      else if (rawEvidence.includes("BLOCKED")) { stCls = "st-blocked"; stampCls = "st-b"; }
      else if (rawEvidence.includes("INSUFFICIENT")) { stCls = "st-insuff"; stampCls = "sm-stamp--warn"; }

      const qc = make("div", `qc ${stCls}${isSelected ? " is-sel" : ""}`);
      qc.tabIndex = 0;
      qc.setAttribute("role", "article");
      qc.setAttribute("aria-label", `Research item ${r.row}, status: ${visibleEvidence}. ${r.idea || ""}`);
      qc.title = `#${r.row} ${r.idea || ""} — ${r.hypothesis || ""}`;
      qc.innerHTML = `<div class="t"><b>#${String(r.row).padStart(2, "0")}</b><span class="sm-stamp ${stampCls}">${escapeHtml(visibleEvidence)}</span></div><div class="i">${escapeHtml(r.idea || "")}</div>`;
      const details = make("details", "lab-item-details");
      details.innerHTML = `<summary>Question and source details</summary>` +
        `<div><b>Research question:</b> ${escapeHtml(r.hypothesis || "Not supplied")}</div>` +
        `<div><b>Check:</b> ${escapeHtml(r.test || "Not supplied")}</div>` +
        `<div><b>Needs:</b> ${escapeHtml(r.depends || "Not supplied")}</div>` +
        `<div><b>Source:</b> ${escapeHtml(r.annex || "Not supplied")}</div>`;
      qc.appendChild(details);
      rail.appendChild(qc);
    });
    two.appendChild(rail);

    // Result panel
    const res = make("div", "lab-res");
    const cells = (report && Array.isArray(report.cells)) ? report.cells : [];
    if (cells.length > 0) {
      const c0 = cells[0];
      const title = `${c0.family || "—"} · ${c0.regime || "—"} · ${c0.style || "—"} · ${c0.policy || "—"}`;
      res.innerHTML = `<div class="lab-title"><h2>${escapeHtml(title)}</h2><span class="lab-real">source row · ${escapeHtml(report.source || "row 01")}</span><span class="lab-prov">Unverified · calculation review pending</span></div>`;
    } else {
      res.innerHTML = `<div class="lab-title"><h2>Self-check study unavailable</h2><span class="lab-prov">Not verified · no results attached</span></div>`;
    }

    const card = make("div", "lab-card");
    if (cells.length > 0) {
      const c0 = cells[0];
      const nStr = (c0.n != null && finite(c0.n)) ? Number(c0.n).toLocaleString("en-US") : "—";
      const meanStr = finite(c0.meanR) ? (Number(c0.meanR) >= 0 ? "+" : "") + Number(c0.meanR).toFixed(4) : "—";
      const ciStr = c0.ci ? escapeHtml(String(c0.ci)) : "unavailable";
      card.innerHTML = `<div class="lab-h">Reported trade outcomes <small>n=${nStr} trades · average return ${meanStr} R · 90% confidence interval ${ciStr}</small></div><div class="lab-cap">R measures return in risk units: 1R is one entry-to-stop risk unit. Costs have not been verified.</div>`;
    } else {
      card.innerHTML = `<div class="lab-h">Reported trade outcomes <small>report unavailable</small></div>`;
    }

    const pad = make("div", null);
    pad.style.padding = "10px 12px";

    if (cells.length > 0) {
      let minR = -0.2, maxR = 1.2;
      cells.forEach((c) => {
        if (finite(c.meanR)) {
          minR = Math.min(minR, Number(c.meanR));
          maxR = Math.max(maxR, Number(c.meanR));
        }
        const ciMatch = String(c.ci || "").match(/\[\s*([+\-\d.]+)\s*,\s*([+\-\d.]+)\s*\]/);
        if (ciMatch) {
          minR = Math.min(minR, Number(ciMatch[1]));
          maxR = Math.max(maxR, Number(ciMatch[2]));
        }
      });
      minR = Math.floor(minR * 2) / 2 - 0.2;
      maxR = Math.ceil(maxR * 2) / 2 + 0.2;
      if (maxR <= minR) { minR = -0.5; maxR = 1.5; }

      const plotL = 230, plotR = 670;
      const xOfR = (val) => plotL + ((val - minR) / (maxR - minR)) * (plotR - plotL);
      const svgH = Math.max(120, 48 + cells.length * 36);

      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("class", "lab-svg");
      svg.setAttribute("width", "100%");
      svg.setAttribute("height", String(svgH));
      svg.setAttribute("viewBox", `0 0 760 ${svgH}`);

      const topY = 18, botY = svgH - 20;
      const axLine = document.createElementNS(NS, "line");
      axLine.setAttribute("class", "ax");
      axLine.setAttribute("x1", String(plotL)); axLine.setAttribute("y1", String(topY));
      axLine.setAttribute("x2", String(plotR)); axLine.setAttribute("y2", String(topY));
      svg.appendChild(axLine);

      if (minR <= 0 && maxR >= 0) {
        const xZero = xOfR(0);
        const zLine = document.createElementNS(NS, "line");
        zLine.setAttribute("class", "zero");
        zLine.setAttribute("x1", String(xZero)); zLine.setAttribute("y1", String(topY));
        zLine.setAttribute("x2", String(xZero)); zLine.setAttribute("y2", String(botY));
        svg.appendChild(zLine);
        const zTxt = document.createElementNS(NS, "text");
        zTxt.setAttribute("class", "mu");
        zTxt.setAttribute("x", String(xZero)); zTxt.setAttribute("y", String(botY + 14));
        zTxt.setAttribute("text-anchor", "middle");
        zTxt.textContent = "0 R";
        svg.appendChild(zTxt);
      }

      if (minR <= 1 && maxR >= 1) {
        const xOne = xOfR(1);
        const oLine = document.createElementNS(NS, "line");
        oLine.setAttribute("class", "gr");
        oLine.setAttribute("x1", String(xOne)); oLine.setAttribute("y1", String(topY));
        oLine.setAttribute("x2", String(xOne)); oLine.setAttribute("y2", String(botY));
        svg.appendChild(oLine);
        const oTxt = document.createElementNS(NS, "text");
        oTxt.setAttribute("class", "mu");
        oTxt.setAttribute("x", String(xOne)); oTxt.setAttribute("y", String(botY + 14));
        oTxt.setAttribute("text-anchor", "middle");
        oTxt.textContent = "+1 R";
        svg.appendChild(oTxt);
      }

      cells.forEach((c, idx) => {
        const y = 42 + idx * 36;
        const rowG = document.createElementNS(NS, "g");
        rowG.setAttribute("class", "forest-row");
        rowG.style.cursor = "pointer";
        rowG.setAttribute("role", "button");
        rowG.setAttribute("tabindex", "0");
        rowG.setAttribute("aria-label", `${c.family || "—"} ${c.regime || "—"} ${c.style || "—"} n=${c.n || "—"} mean R ${finite(c.meanR) ? Number(c.meanR).toFixed(4) : "unavailable"}`);

        const lbl = document.createElementNS(NS, "text");
        lbl.setAttribute("class", "b");
        lbl.setAttribute("x", "10");
        lbl.setAttribute("y", String(y + 4));
        lbl.textContent = `${c.family || "—"} ${c.regime || "—"} ${c.style || "—"}`;
        rowG.appendChild(lbl);

        const ciMatch = String(c.ci || "").match(/\[\s*([+\-\d.]+)\s*,\s*([+\-\d.]+)\s*\]/);
        if (ciMatch) {
          const x1 = Math.max(plotL, Math.min(plotR, xOfR(Number(ciMatch[1]))));
          const x2 = Math.max(plotL, Math.min(plotR, xOfR(Number(ciMatch[2]))));
          const bar = document.createElementNS(NS, "line");
          bar.setAttribute("class", "ax");
          bar.setAttribute("x1", String(x1)); bar.setAttribute("y1", String(y));
          bar.setAttribute("x2", String(x2)); bar.setAttribute("y2", String(y));
          bar.setAttribute("stroke-width", "3");
          bar.setAttribute("stroke", "var(--blue)");
          rowG.appendChild(bar);
        } else {
          const noCi = document.createElementNS(NS, "text");
          noCi.setAttribute("class", "mu");
          noCi.setAttribute("x", String(plotL + 20));
          noCi.setAttribute("y", String(y + 4));
          noCi.textContent = "CI unavailable";
          rowG.appendChild(noCi);
        }

        if (finite(c.meanR)) {
          const xDot = Math.max(plotL, Math.min(plotR, xOfR(Number(c.meanR))));
          const dot = document.createElementNS(NS, "circle");
          dot.setAttribute("cx", String(xDot));
          dot.setAttribute("cy", String(y));
          dot.setAttribute("r", "5");
          dot.setAttribute("fill", "var(--ink)");
          rowG.appendChild(dot);
        }

        const nTxt = document.createElementNS(NS, "text");
        nTxt.setAttribute("class", "mu");
        nTxt.setAttribute("x", "725");
        nTxt.setAttribute("y", String(y + 4));
        nTxt.textContent = c.n != null ? `n=${Number(c.n).toLocaleString("en-US")}` : "n=—";
        rowG.appendChild(nTxt);

        const triggerSync = () => {
          if (typeof window._satmapsLabSelectHeatmap === "function") {
            window._satmapsLabSelectHeatmap(c.family, c.regime, c.style);
          }
        };
        rowG.addEventListener("click", triggerSync);
        rowG.addEventListener("pointerenter", triggerSync);
        rowG.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " " || e.key === "Spacebar") {
            e.preventDefault();
            triggerSync();
          }
        });

        svg.appendChild(rowG);
      });
      pad.appendChild(svg);
    } else {
      pad.appendChild(make("div", "lab-unk", "Self-check cell study unavailable. No rows reported."));
    }

    const firstFam = cells.length > 0 ? `${cells[0].family || ""} ${cells[0].regime || ""} ${cells[0].style || ""} ${cells[0].policy || ""}`.trim() : "harness self-check cell";
    const pooledTrades = (report && report.pooledTrades != null && finite(report.pooledTrades)) ? Number(report.pooledTrades).toLocaleString("en-US") : "unavailable";
    const captionText = `row 01 = ${firstFam}. Pooled validation trades (${pooledTrades}) are a separate scope.`;
    pad.appendChild(make("div", "lab-cap", captionText));
    card.appendChild(pad);
    res.appendChild(card);

    const eraCard = make("div", "lab-card");
    eraCard.innerHTML = `<div class="lab-h">Era comparison</div><div style="padding:10px 12px"><div class="lab-unk"><b>Era comparison: unavailable</b><br>The three-cell self-check is not split into era-specific estimates; no era curve is drawn.</div></div>`;
    res.appendChild(eraCard);

    // S-68 · the Lab result's inline Explain disclosure — the SAME assistant service
    // every other surface uses. The explanation summarises the frozen counts, the
    // interval and the cell list from the validator-approved document; it cannot
    // change the frozen verdict (the module renders only what the S-65 validator
    // validated — a withheld claim is never shown).
    res.appendChild(labExplainSlot("lab", "Explain this result", {
      ref: "self-check cell study row 01",
      session: (typeof DATA !== "undefined" && DATA && DATA.session) || null,
    }));

    two.appendChild(res);
    body.appendChild(two);
  }

  // 18c & 18d — Policy & Overlay Compare
  function renderNoRuns(root, lab) {
    const rows = (lab.queue && lab.queue.rows) || [];

    // 18c
    const bodyC = addArtboard(root, "18c", "18c · POLICY COMPARE (policy rows · ILLUSTRATIVE shapes)");
    const twoC = make("div", "lab-two");
    const railC = make("div", "lab-rail");
    railC.innerHTML = `<div class="lab-h">Queue <small>policy rows</small></div>`;
    rows.filter((r) => String(r.type || "").toLowerCase() === "policy").forEach((r) => {
      const qc = make("div", "qc st-blocked");
      qc.innerHTML = `<div class="t"><b>#${String(r.row).padStart(2, "0")}</b><span class="sm-stamp st-b">BLOCKED</span></div><div class="i">${escapeHtml(r.idea || "")}</div>`;
      railC.appendChild(qc);
    });
    twoC.appendChild(railC);

    const resC = make("div", "lab-res");
    resC.innerHTML = `<div class="lab-title"><h2>Policy comparison</h2><span class="lab-illus">Example shapes · values not calculated</span><span class="lab-prov">Unverified · calculation review pending</span></div>` +
      `<div class="lab-card" style="padding:14px">` +
      `<div class="lab-unk"><b>No completed study is recorded</b><br>The example curves are not measurements. The current run history (ledger.jsonl) has no completed policy comparison. No performance result is supplied.</div>` +
      `</div>`;
    twoC.appendChild(resC);
    bodyC.appendChild(twoC);

    // 18d
    const bodyD = addArtboard(root, "18d", "18d · Signal-overlay comparison (example shapes)");
    const twoD = make("div", "lab-two");
    const railD = make("div", "lab-rail");
    railD.innerHTML = `<div class="lab-h">Queue <small>overlay rows</small></div>`;
    rows.filter((r) => String(r.type || "").toLowerCase() === "overlay").forEach((r) => {
      const qc = make("div", "qc st-blocked");
      qc.innerHTML = `<div class="t"><b>#${String(r.row).padStart(2, "0")}</b><span class="sm-stamp st-b">BLOCKED</span></div><div class="i">${escapeHtml(r.idea || "")}</div>`;
      railD.appendChild(qc);
    });
    twoD.appendChild(railD);

    const resD = make("div", "lab-res");
    resD.innerHTML = `<div class="lab-title"><h2>Signal-overlay comparison</h2><span class="lab-illus">Example shapes · values not calculated</span><span class="lab-prov">Unverified · calculation review pending</span></div>` +
      `<div class="lab-card" style="padding:14px">` +
      `<div class="lab-unk"><b>No completed study is recorded</b><br>The example curves are not measurements. The current run history (ledger.jsonl) has no completed signal-overlay comparison. No performance result is supplied.</div>` +
      `</div>`;
    twoD.appendChild(resD);
    bodyD.appendChild(twoD);
  }

  // 18e — Edge-Table Heatmap
  function renderEdgeReport(root, lab) {
    const edge = lab.edgeV4;
    const body = addArtboard(root, "18e", "18e · Measured-results heatmap (V4 source values)");

    if (!edge || !edge.keepCells || !edge.keepCells.length) {
      body.appendChild(make("div", "lab-unk", "Historical edge report unavailable or unparsed."));
      return;
    }

    const vTitle = edge.internalTitle || edge.filenameVersion || "V4";
    const rep = edge.reported || {};
    const headlineKeep = rep.keep != null ? rep.keep : "—";
    const headlineReject = rep.reject != null ? rep.reject : "unrecorded";
    const headlineInsuff = rep.insufficient != null ? rep.insufficient : "unrecorded";
    const headlineTotal = rep.totalCells != null ? rep.totalCells : "unrecorded";

    const best = new Map();
    edge.keepCells.forEach((row) => {
      const key = [row.family, row.regime, row.style].join("\u0000");
      const prior = best.get(key);
      if (!prior || Number(row.meanR) > Number(prior.meanR)) best.set(key, row);
    });

    const parsedKeep = edge.parsedKeepRows != null ? edge.parsedKeepRows : edge.keepCells.length;
    const displayedCells = best.size;

    const subBanner = make("div", "lab-banner");
    subBanner.style.cssText = "margin:0 0 10px;border-color:var(--warn);color:var(--warn)";
    /* Four separate facts in one 42-word banner run. The STATUS is what a reader
       needs first; the provenance detail moves to its own line beneath it, so the
       warning is not buried in method text. Nothing removed. */
    subBanner.innerHTML = `<span class="arrow">&#9888;</span>${escapeHtml(vTitle)} \u00b7 review incomplete (engine not verified) <span class="lab-banner-sub">${parsedKeep} kept rows parsed \u00b7 ${displayedCells} distinct family \u00d7 market-state \u00d7 entry-style cells (source summary: ${headlineKeep} kept) \u00b7 reported average return in R risk units, where 1R is one entry-to-stop risk unit \u00b7 costs not verified</span>`;
    body.appendChild(subBanner);

    const grid = make("div", null);
    grid.style.cssText = "display:grid;grid-template-columns:1fr 340px;gap:14px";

    const families = Array.from(new Set(edge.keepCells.map((r) => r.family))).sort();
    const regimes = ["BEAR", "BULL", "CHOP"];
    const styles = ["E1", "E2", "E3"];

    // Left card: heatmap
    const srcDoc = edge.source ? String(edge.source) : "REPORT_EDGE_TABLE_V4_2026-09-26.md";
    const hmCard = make("div", "lab-card");
    hmCard.innerHTML = `<div class="lab-h">Edge table · family × regime × style <small>source: ${escapeHtml(srcDoc)}</small></div>`;
    const hmWrap = make("div", null);
    hmWrap.style.cssText = "padding:10px 12px;overflow-x:auto";

    const hm = make("div", "hm");
    hm.style.cssText = "grid-template-columns:170px repeat(9,1fr);gap:3px";

    // Headers
    hm.appendChild(make("div", null));
    regimes.forEach((reg) => {
      const ch = make("div", "ch reg", reg);
      ch.style.gridColumn = "span 3";
      hm.appendChild(ch);
    });
    hm.appendChild(make("div", "rh"));
    regimes.forEach(() => {
      styles.forEach((st) => hm.appendChild(make("div", "ch", st)));
    });

    // Inspector nodes (created here so cells can wire to them)
    const selName = make("span", null, "—");
    selName.id = "lab-hm-sel-name";
    const selKv = make("dl", "lab-kv");
    selKv.id = "lab-hm-sel-kv";
    selKv.style.cssText = "padding:10px 12px;margin:0";

    const updateInspector = (cellData, fam, reg, st) => {
      selName.textContent = `${fam} · ${reg} · ${st}`;
      selKv.replaceChildren();
      addKv(selKv, "family", String(fam));
      addKv(selKv, "regime", String(reg));
      addKv(selKv, "style", String(st));
      if (!cellData) {
        addKv(selKv, "status", "Unavailable (no kept result)");
        return;
      }
      addKv(selKv, "best policy", String(cellData.policy || "—"));
      addKv(selKv, "validation n", (cellData.n != null && finite(cellData.n)) ? Number(cellData.n).toLocaleString("en-US") : "—");
      const meanRVal = finite(cellData.meanR)
        ? (Number(cellData.meanR) >= 0 ? "+" : "") + Number(cellData.meanR).toFixed(4)
        : "—";
      addKv(selKv, "Reported average return (R)", `${meanRVal} (risk units; costs not verified)`);
      const ciStr = (finite(cellData.ciLo) && finite(cellData.ciHi))
        ? `[${Number(cellData.ciLo).toFixed(3)}, ${Number(cellData.ciHi).toFixed(3)}]`
        : "—";
      addKv(selKv, "90% confidence interval", ciStr);
      const hitStr = (cellData.hitRate !== null && cellData.hitRate !== undefined && cellData.hitRate !== "")
        ? String(cellData.hitRate) : "—";
      addKv(selKv, "hit rate", hitStr);
      addKv(selKv, "Source status", "Kept");
      addKv(selKv, "Benjamini–Hochberg multiple-test adjustment", "Unavailable — no harness result supplied");
    };

    // Determine initial cell selection:
    let initialFam = "EP", initialReg = "BEAR", initialSt = "E2";
    let initialCell = best.get(["EP", "BEAR", "E2"].join("\u0000"));
    if (!initialCell && best.size > 0) {
      const firstKey = best.keys().next().value;
      const parts = firstKey.split("\u0000");
      initialFam = parts[0]; initialReg = parts[1]; initialSt = parts[2];
      initialCell = best.get(firstKey);
    }

    const selectCell = (el, data, fam, reg, st) => {
      hm.querySelectorAll(".c.hh").forEach((c) => {
        c.classList.remove("hh");
        c.setAttribute("aria-selected", "false");
      });
      el.classList.add("hh");
      el.setAttribute("aria-selected", "true");
      updateInspector(data, fam, reg, st);
    };

    // Store global selector so 18b forest plot can select corresponding heatmap cell:
    window._satmapsLabSelectHeatmap = (f, r, s) => {
      const target = hm.querySelector(`.c[data-fam="${f}"][data-reg="${r}"][data-st="${s}"]`);
      if (target) {
        const d = best.get([f, r, s].join("\u0000"));
        selectCell(target, d, f, r, s);
        target.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "nearest" });
      }
    };

    // Rows
    families.forEach((fam) => {
      hm.appendChild(make("div", "rh", fam));
      regimes.forEach((reg) => {
        styles.forEach((st) => {
          const rowData = best.get([fam, reg, st].join("\u0000"));
          const isInitialSel = !!initialCell && fam === initialFam && reg === initialReg && st === initialSt;
          if (rowData) {
            const hasMean = finite(rowData.meanR);
            const mean = hasMean ? Number(rowData.meanR) : null;
            const kClass = mean === null ? "k6" : mean < 0 ? "k-neg" : mean >= 0.7 ? "k9" : mean >= 0.5 ? "k8" : mean >= 0.35 ? "k7" : "k6";
            const cEl = make("div", `c k ${kClass}${isInitialSel ? " hh" : ""}`);
            cEl.tabIndex = 0;
            cEl.setAttribute("role", "button");
            cEl.setAttribute("data-fam", fam);
            cEl.setAttribute("data-reg", reg);
            cEl.setAttribute("data-st", st);
            cEl.setAttribute("aria-selected", isInitialSel ? "true" : "false");
            const meanDisplay = hasMean ? (mean >= 0 ? "+" : "") + mean.toFixed(2) : "—";
            cEl.setAttribute("aria-label", `${fam} ${reg} ${st} kept ${rowData.policy || ""} n=${rowData.n || "—"} average return in R risk units ${meanDisplay}`);
            if (mean !== null && mean >= 0) {
              cEl.style.background = `var(--ramp-${kClass.slice(1)})`;
            } else if (mean !== null && mean < 0) {
              cEl.style.background = `var(--down)`;
              cEl.style.color = `#fff`;
            }
            cEl.title = `${fam} ${reg} ${st} ${rowData.policy || "—"} n=${rowData.n || "—"} CI[${fmt(rowData.ciLo, 3)},${fmt(rowData.ciHi, 3)}]`;
            const nDisplay = (rowData.n != null && finite(rowData.n)) ? Number(rowData.n).toLocaleString("en-US") : "—";
            cEl.innerHTML = `${meanDisplay}<small>${escapeHtml(rowData.policy || "—")} · n ${nDisplay}</small>`;
            cEl.addEventListener("click", () => selectCell(cEl, rowData, fam, reg, st));
            cEl.addEventListener("keydown", (e) => {
              if (e.key === "Enter" || e.key === " " || e.key === "Spacebar") {
                e.preventDefault();
                selectCell(cEl, rowData, fam, reg, st);
              }
            });
            hm.appendChild(cEl);
          } else {
            const uEl = make("div", `c u${isInitialSel ? " hh" : ""}`, "unknown");
            uEl.tabIndex = 0;
            uEl.setAttribute("role", "button");
            uEl.setAttribute("data-fam", fam);
            uEl.setAttribute("data-reg", reg);
            uEl.setAttribute("data-st", st);
            uEl.setAttribute("aria-selected", isInitialSel ? "true" : "false");
            uEl.setAttribute("aria-label", `${fam} ${reg} ${st} unavailable; no kept result`);
            uEl.title = `${fam} ${reg} ${st} — no kept result`;
            uEl.addEventListener("click", () => selectCell(uEl, null, fam, reg, st));
            uEl.addEventListener("keydown", (e) => {
              if (e.key === "Enter" || e.key === " " || e.key === "Spacebar") {
                e.preventDefault();
                selectCell(uEl, null, fam, reg, st);
              }
            });
            hm.appendChild(uEl);
          }
        });
      });
    });

    hmWrap.appendChild(hm);
    hmCard.appendChild(hmWrap);
    grid.appendChild(hmCard);

    // Right column: inspector & sync
    const side = make("div", null);
    side.style.cssText = "display:flex;flex-direction:column;gap:10px";

    const selCard = make("div", "lab-card");
    const selHead = make("div", "lab-h");
    selHead.append("Selected · ", selName);
    selCard.appendChild(selHead);
    selCard.appendChild(selKv);
    side.appendChild(selCard);

    // Initial inspector population
    if (initialCell) {
      updateInspector(initialCell, initialFam, initialReg, initialSt);
    } else {
      updateInspector(null, "None", "None", "None");
    }

    const readCard = make("div", "lab-card");
      readCard.innerHTML = `<div class="lab-h">How to read</div>` +
      `<div style="padding:8px 12px;font-size:13px;line-height:1.45">` +
      `Each filled cell shows the best kept policy for that family × market state × entry style. Most of the grid is unavailable here: the ${escapeHtml(vTitle)} summary counts ${headlineReject} rejected and ${headlineInsuff} with insufficient evidence (of ${headlineTotal} total), but this table lists only kept results. A rejected or insufficient-evidence cell will show its reported R result when the edge table is rebuilt. R is return in risk units; 1R equals one entry-to-stop risk unit. Costs have not been verified.` +
      `</div>`;
    side.appendChild(readCard);

    const syncCard = make("div", "lab-card");
    syncCard.innerHTML = `<div class="lab-h">Sync</div>` +
      `<div style="padding:8px 12px" class="lab-cap">Select any row in the 18b forest plot to highlight the matching cell and update the inspector here. Keyboard arrow and Enter/Space navigation supported.</div>`;
    side.appendChild(syncCard);

    grid.appendChild(side);
    body.appendChild(grid);
  }

  // 18f — Shadow Feature Gallery
  function renderCoverage(root, lab) {
    const rows = packedRows(window.DATA && window.DATA.rows);
    const body = addArtboard(root, "18f", `18f · Research-only feature gallery (${rows.length.toLocaleString("en-US")} source rows)`);
    body.appendChild(make("div", "lab-cap", `Four tiles use values in the current data rows: coverage counts available values, the chart shows their spread, and the list shows up to five names. The other tiles stay empty because their source values are not included.`));

    const gal = make("div", "gal");
    gal.style.marginTop = "8px";

    const fields = [
      ["burst", "Burst count", "Number of burst events per stock"],
      ["rmv", "RMV (quiet-base measure)", "Measures how tightly price moves during a quiet base"],
      ["ext10Adr", "10-day exponential moving average (EMA) extension", "Distance from the 10-day average, measured in 20-day average daily range (ADR20) units"],
      ["qScore", "Combined base-quality score (qScore)", "One score combining the source's base-quality measures"],
    ];

    fields.forEach(([f, label, sub]) => {
      const facts = sourceFieldCoverage(rows, f);
      const tile = make("div", "tile");
      const pct = facts.total > 0 ? (facts.n / facts.total * 100).toFixed(1) : "0.0";
      tile.innerHTML = `<div class="th"><span>${label}</span><span class="sm-stamp" style="margin-left:auto;background:var(--paper);color:var(--warn);border-color:var(--warn);border-style:dashed">research only · not validated</span></div>` +
        `<div style="padding:6px 10px 0" class="lab-cap">${sub} · <b style="color:var(--ink)">coverage ${facts.n} / ${facts.total} (${pct}%)</b></div>` +
        `<div style="padding:2px 10px 0"><div class="cov"><i style="width:${pct}%"></i></div></div>`;
      const tb = make("div", "tb");
      if (facts.n > 0) {
        const top5 = make("div", "top5");
        top5.innerHTML = facts.top.map((item) => `<div><span>${item.symbol}</span><b>${fmt(item.value, 1)}</b></div>`).join("");
        tb.appendChild(top5);
      } else {
        tb.appendChild(make("div", "lab-unk", "no observations"));
      }
      tile.appendChild(tb);
      gal.appendChild(tile);
    });

    // Unknown feature tiles per reference
    ["21-DMA state", "Ants Bullish", "CumSUV"].forEach((name) => {
      const tile = make("div", "tile");
      tile.innerHTML = `<div class="th"><span>${name}</span><span class="sm-stamp" style="margin-left:auto;background:var(--paper);color:var(--warn);border-color:var(--warn);border-style:dashed">research only · not validated</span></div>` +
        `<div style="padding:10px"><div class="lab-unk"><b>Source value unavailable</b><br>This field is not included in the current data.<br>Coverage and distribution appear only when the source provides the field.</div></div>`;
      gal.appendChild(tile);
    });

    body.appendChild(gal);
  }

  // 18g — Ledger Timeline
  function renderTimeline(root, lab) {
    const entries = (lab.ledger && lab.ledger.entries) || [];
    const body = addArtboard(root, "18g", `18g · Research run timeline (${entries.length} recorded runs)`);

    const titleRow = make("div", "lab-title");
    titleRow.innerHTML = `<h2>Research run timeline</h2><span class="lab-real">source file · design/lab/ledger.jsonl</span><span class="lab-prov">Unverified · calculation review pending</span>`;
    body.appendChild(titleRow);

    const card = make("div", "lab-card");
    body.appendChild(make("div", "lab-cap", "R is return in risk units: 1R equals one entry-to-stop risk unit. A 90% confidence interval describes uncertainty around the reported estimate; neither it nor the source status verifies this engine."));
    card.style.marginTop = "10px";
    card.innerHTML = `<div class="lab-h">Recorded runs over time <small>one square per recorded run · green = Kept · blue = Test OK · grey = Descriptive (not scored) · amber = Not enough evidence · red = Rejected · hollow = verdict not recognised</small></div>`;
    const svgWrap = make("div", null);
    svgWrap.style.padding = "6px 8px";

    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "lab-svg");
    svg.setAttribute("width", "100%");
    svg.setAttribute("height", "140");
    svg.setAttribute("viewBox", "0 0 1000 140");
    /* The previous timeline drew two FIXED dots ("item 01 - Kept", "item 29 -
       Not enough evidence") regardless of the ledger contents, while the
       artboard heading counted the real runs from the data. A vision read of the
       real render showed 2 plotted points against a 12-row table - a fabricated
       illustration sitting above the genuine record. Plot the actual entries:
       one dot per recorded run, in recorded order, labelled by its real verdict. */
    /* Verdict keys are the ones the LEDGER ACTUALLY EMITS, which are not the ones
       I first assumed: it writes "REJECT" and "TEST-OK" (hyphenated), not
       "REJECTED"/"TEST_OK". With the wrong keys, rejected runs fell through to grey
       and TEST-OK inherited the SAME grey - the single thing the legend claims
       colour distinguishes. Every verdict now gets its own tone, and anything
       unrecognised is drawn hollow rather than silently merged into a neighbour. */
    const VERDICT_TONE = {
      KEEP: "var(--up)",
      TEST_OK: "var(--blue)", TEST_OK_HYPHEN: "var(--blue)",
      DESCRIPTIVE: "var(--ink-muted)",
      INSUFFICIENT: "var(--warn)", BLOCKED: "var(--warn)",
      REJECT: "var(--down)", REJECTED: "var(--down)",
    };
    const normVerdict = (v) => String(v || "").toUpperCase().replace(/-/g, "_");
    const toneFor = (v) => {
      const n = normVerdict(v);
      return VERDICT_TONE[n] || null;   // null => unknown verdict, drawn hollow
    };
    const verdictWord = (v) => ({
      KEEP: "Kept", TEST_OK: "Test OK", DESCRIPTIVE: "Descriptive (not scored)",
      INSUFFICIENT: "Not enough evidence", BLOCKED: "Blocked",
      REJECT: "Rejected", REJECTED: "Rejected",
    }[normVerdict(v)] || String(v || "no verdict"));
    if (!entries.length) {
      svgWrap.appendChild(make("div", "lab-none", "No recorded runs. Nothing is inferred."));
    } else {
      // wrap labels so long verdicts stay inside the gutter
      const cols = entries.length;
      const step = 900 / Math.max(1, cols - 1 || 1);
      /* Height encodes mean R ONLY for runs that were actually scored. A
         DESCRIPTIVE run is a note-only panel with a meaningless meanR (7.08 in the
         live ledger), so plotting it on the R axis would read as the biggest
         winner on the chart while its own row says it was never scored. Those
         runs are pinned to the baseline and drawn hollow, and the axis is
         labelled so no reader has to guess what height means. */
      const scored = (e) => {
        const n = normVerdict(e.verdict);
        return e.meanR !== null && e.meanR !== undefined && isFinite(Number(e.meanR))
          && n !== "DESCRIPTIVE";
      };
      const RMAX = 1;
      const yFor = (e) => (scored(e)
        ? Math.max(20, Math.min(86, 90 - (Number(e.meanR) / RMAX) * 66))
        : 84);
      const parts = [
        `<line class="ax" x1="40" y1="90" x2="960" y2="90"/>`,
        // axis stated in words: height is scored average return in R, and an
        // unscored run is pinned to the baseline and drawn hollow.
        `<text class="mu" x="40" y="14">height = scored average return (R) · hollow square = not scored</text>`,
      ];
      entries.forEach((e, idx) => {
        const cx = 50 + step * idx;
        const tone = toneFor(e.verdict);
        const r = String(e.row || idx + 1).padStart(2, "0");
        const label = `item ${r} · ${verdictWord(e.verdict)}`;
        const anchor = idx === 0 ? "start" : (idx === cols - 1 ? "end" : "middle");
        const lx = idx === 0 ? Math.max(0, cx - 8) : (idx === cols - 1 ? Math.min(1000, cx + 8) : cx);
        parts.push(
          `<line class="gr" x1="${cx.toFixed(1)}" y1="20" x2="${cx.toFixed(1)}" y2="90"/>` +
          `<text class="mu" x="${cx.toFixed(1)}" y="108" text-anchor="middle">Run ${idx + 1}</text>` +
          (tone
            ? `<rect x="${(cx - 7).toFixed(1)}" y="${(yFor(e) - 7).toFixed(1)}" width="14" height="14" fill="${tone}" stroke="var(--ink)" stroke-width="2"/>`
            : `<rect x="${(cx - 7).toFixed(1)}" y="${(yFor(e) - 7).toFixed(1)}" width="14" height="14" fill="none" stroke="var(--ink)" stroke-width="2"/>`) +
          // only label the ends and every run when there is room, so text never collides
          ((cols <= 6 || idx === 0 || idx === cols - 1)
            ? `<text class="b" x="${lx.toFixed(1)}" y="${Math.max(14, yFor(e) - 12).toFixed(1)}" text-anchor="${anchor}">${label}</text>`
            : `<title>${label}</title>`)
        );
      });
      svg.innerHTML = parts.join("");
    }
    svgWrap.appendChild(svg);
    card.appendChild(svgWrap);
    body.appendChild(card);

    // Runs detail table
    const tblCard = make("div", "lab-card");
    tblCard.style.marginTop = "10px";
    tblCard.innerHTML = `<div class="lab-h">Recorded runs</div>`;
    const tblWrap = make("div", null);
    tblWrap.style.cssText = "padding:10px 12px;overflow-x:auto";
    const table = make("table", "sm-table");
    table.innerHTML = `<thead><tr><th>item</th><th>time</th><th title="Identifier for the saved settings">settings hash</th><th class="num" title="Number of validation observations">valid observations</th><th class="num" title="Average return in risk units; 1R = one entry-to-stop risk unit">average return (R)</th><th class="num" title="Lower end of the 90% confidence interval">90% interval low</th><th class="num" title="Upper end of the 90% confidence interval">90% interval high</th><th>result</th><th title="Benjamini–Hochberg multiple-test correction">BH correction</th><th>calculation review</th></tr></thead>` +
      `<tbody>` +
      entries.map((e) => `<tr class="${e.verdict === 'KEEP' ? 'is-selected' : ''}">` +
        `<td>${e.row}</td><td>${e.ts || '—'}</td><td>${e.hash || '—'}</td><td class="num">${e.n_val == null ? '—' : Number(e.n_val).toLocaleString('en-US')}</td>` +
        `<td class="num">${finite(e.mean_r) ? Number(e.mean_r).toFixed(4) : 'unknown'}</td><td class="num">${fmt(e.ci_lo, 3)}</td><td class="num">${fmt(e.ci_hi, 3)}</td>` +
        `<td><span class="sm-stamp ${e.verdict === 'KEEP' ? 'sm-stamp--up' : 'sm-stamp--warn'}">${e.verdict === 'KEEP' ? 'Kept' : e.verdict === 'INSUFFICIENT' ? 'Not enough evidence' : e.verdict === 'REJECT' ? 'Rejected' : e.verdict || '—'}</span></td>` +
        `<td title="Saved correction status: ${escapeHtml(e.bh_verdict || 'not recorded')}">${e.bh_verdict === 'KEEP' ? 'Kept after correction' : e.bh_verdict === 'INSUFFICIENT' ? 'Not enough evidence' : e.bh_verdict === 'REJECT' ? 'Rejected after correction' : e.bh_verdict || 'Not recorded'}</td>` +
        `<td title="Saved calculation-review status: ${escapeHtml(e.engine_audit || 'PENDING')}">${!e.engine_audit || e.engine_audit === 'PENDING' ? 'Review pending' : escapeHtml(e.engine_audit)}</td></tr>`
      ).join("") +
      `</tbody>`;
    tblWrap.appendChild(table);
    tblCard.appendChild(tblWrap);
    body.appendChild(tblCard);
  }

  function mount(host) {
    const root = host || document.getElementById("labwrap");
    if (!root) return false;
    const payload = window.DATA || {};
    const lab = payload.lab;
    root.replaceChildren();

    const page = make("div", "lab-page");
    page.id = "lab-screen";

    const sub = make("div", "lab-sub");
    [["18a", "Overview"], ["18b", "Self-check"], ["18c", "Policy"], ["18d", "Overlay"], ["18e", "Heatmap"], ["18f", "Features"], ["18g", "Ledger"], ["ipo", "IPO cohort"], ["ipo-casebook", "IPO casebook"], ["ep", "EP events"], ["ep-ft", "EP follow-through"], ["ep-research", "EP research"]].forEach(([id, name], idx) => {
      const a = make("a", idx === 0 ? "is-selected" : null, name);
      a.href = `#lab-v1-artboard-${id}`;
      a.addEventListener("click", () => {
        sub.querySelectorAll("a").forEach((el) => el.classList.remove("is-selected"));
        a.classList.add("is-selected");
      });
      sub.appendChild(a);
    });
    /* V1-C (2026-10-07, BananaPatterns audit §3 Lab: "put source tables, definitions
       and version strings in Evidence"): the strip used to end with the design-doc
       reference "Explore › Lab · Newsprint Edition §6.4", which means nothing to a
       reader. The edition string now lives in the 18a Evidence disclosure and this
       link names what it leads to. */
    const crumb = make("a", "lab-crumb", "Evidence and sources");
    crumb.href = "#lab-v1-artboard-18a";
    sub.appendChild(crumb);
    page.appendChild(sub);

    if (!lab) {
      page.appendChild(make("div", "lab-unk", "Lab source payload unavailable. No studies or values are inferred."));
      if (payload.ipoRadar) renderIpoResearch(page, payload.ipoRadar, payload.ipoIdentity);
      renderIpoCasebook(page, payload.ipoCasebook); // S-53: explicit unavailable state when absent
      renderEpBoard(page, payload.epBoard); // S-55: explicit unavailable state when absent
      renderEpFollowThrough(page, payload.epBoard); // S-56: explicit unavailable state when absent
      renderEpResearch(page, payload.epBoard); // S-62: research not run has no values
      root.appendChild(page);
      return false;
    }

    renderQueue(page, lab);
    renderSelfCheck(page, lab);
    renderNoRuns(page, lab);
    renderEdgeReport(page, lab);
    renderCoverage(page, lab);
    renderTimeline(page, lab);
    if (payload.ipoRadar) renderIpoResearch(page, payload.ipoRadar, payload.ipoIdentity);
    renderIpoCasebook(page, payload.ipoCasebook); // S-53: the casebook / chart atlas / review template
    renderEpBoard(page, payload.epBoard); // S-55: the EP event board beside IPO
    renderEpFollowThrough(page, payload.epBoard); // S-56: the EP follow-through view
    renderEpResearch(page, payload.epBoard); // S-62: the EP research view (no values until the study runs)

    root.appendChild(page);
    return true;
  }

  window.SATMAPS_LAB = { mount, packedRows, sourceFieldCoverage, buildIpoLabModel, queueStatusLabel, buildEpBoardModel, epBoardMatches, buildEpFollowThroughModel, epFollowThroughMatches, epStripModel, epCauseChecklistModel, epResearchModel, buildIpoCasebookModel, ipoMapPoint, ipoMapModel, ipoMapStates: IPO_MAP_STATES };
})();
