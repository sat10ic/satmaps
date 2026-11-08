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

/*__SEG_CONTROLS__*/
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
      statesCell.appendChild(make("div", "lab-cap", `Saved stock states · ${mapData.plotted} measured stocks · not trade verdicts`));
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
      boardCaption.textContent = `${mapData.plotted} stocks mapped; ${mapData.notPlotted} not evaluated because one or both measures are missing. Card values: daily / weekly distance, in ATR. Select a stock to read it on the map. No accepted trade plan or outcome study is present. Unknown setup history does not mean "no base".${windowSessions === null ? "" : ` The ${windowSessions}-name discovery window is a separate count.`}`;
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
/*__SEG_BODY_IF__*/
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
/*__SEG_CONTEXT__*/
/*__SEG_AGESUPPLY__*/
    const lineage = model.source;
    section.appendChild(make("p", "lab-cap", `Inspection order: ${model.inspectionOrder}`));
    section.appendChild(make("p", "lab-cap", `Scope: ${model.counts.total} names in the admitted IPO identity cohort, including older listings; the legacy fresh-radar discovery list is a separate subset of up to ${model.windowSessions || 15} sessions. Identity, price-history, and lifecycle exclusions remain visible with reasons.`));
    section.appendChild(make("p", "lab-cap", `Radar session: ${model.session || "unavailable"}. Identity source file: ${lineage.sourceFile || "unavailable"}. Latest listing date: ${lineage.sourceAsOf || "unknown"}.`));
    section.appendChild(make("p", "lab-cap", `Snapshot added: ${lineage.ingestedAt || "unknown"}. Source check time: unknown${lineage.stale ? " · source data is marked stale" : ""}. Listing date is not the source check date.`));
    activateTab("overview");
    render();
    page.appendChild(section);
  }
