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
      title.textContent = `${state.long} · ${counts[state.key]} stocks`;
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
    svg.setAttribute("aria-label", `Weekly and daily price position scatter, ${points.length} stocks, seven state regions`);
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
    shell.mapped.textContent = `Matches in ${mapData.plotted} stocks with both price measures.`;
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

