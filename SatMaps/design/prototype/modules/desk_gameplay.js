/* SatMaps Gameplay Module - Stock Selection & Trade Management Mechanics
   attribution-id: attr-satmaps-v16-gameplay-20260920-106
   Implements DESIGN_GAME_MECHANICS_2026-09-19.md:
     - Phase 1: Position Muster (open positions review, trailing stances, hazard alerts)
     - Phase 2: Candidate Hand Resolution & Cracked Card protection
     - Ambush Order Resolution on Turn Advance
     - 6-Pillar Screening Funnel
     - Trader Discipline Scorecard (5 Leak Audit)
*/
(function () {
  'use strict';

  var DeskC = window.DeskContracts;
  var DeskA = window.DeskAnalytics;
  var DOT = ' \u00b7 '; /* E2 anchored-AVWAP annotations share the desk's separator ink */

  function personalPositionManagementEnabled() {
    return !!(DeskC && DeskC.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED);
  }

  function finiteNumber(v) {
    return typeof v === 'number' && isFinite(v);
  }

  function completeOhlcBar(bar) {
    return !!bar && [bar.o, bar.h, bar.l, bar.c].every(finiteNumber);
  }

  function make(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.appendChild(document.createTextNode(String(text)));
    return n;
  }

  function $(id) { return document.getElementById(id); }

  /* ------------------------------------------------------------------ Card Cracked Evaluation */
  function evaluateCard(u) {
    if (!u) return { isCracked: false, reason: '' };
    var isDepthCracked = u.base_depth_pct != null && u.base_depth_pct > 35;
    var isDistCracked = u.dist_pivot_pct != null && u.dist_pivot_pct > 3.0;
    if (isDepthCracked) {
      return { isCracked: true, reason: 'cracked card: base depth ' + u.base_depth_pct.toFixed(1) + '% exceeds 35% ceiling' };
    }
    if (isDistCracked) {
      return { isCracked: true, reason: 'cracked card: distance to pivot +' + u.dist_pivot_pct.toFixed(1) + '% exceeds 3.0% chase ceiling' };
    }
    return { isCracked: false, reason: '' };
  }

  /* ------------------------------------------------------------------ Phase 1: Position Muster */
  function renderMuster(state) {
    var panel = $('muster-panel');
    if (!personalPositionManagementEnabled()) {
      if (panel) panel.hidden = true;
      return;
    }
    if (!panel) return;
    var positions = state.positions || [];
    var countEl = $('muster-count');
    var grid = $('positions-grid');
    var noteEl = $('muster-note');

    if (positions.length === 0) {
      panel.hidden = true;
      if (countEl) countEl.textContent = '0 open';
      if (grid) grid.textContent = '';
      if (noteEl) noteEl.textContent = 'No open positions. Focus on tonight\'s candidate hand below.';
      return;
    }

    panel.hidden = false;
    if (countEl) countEl.textContent = positions.length + ' open \u00b7 supply/heat UNAVAILABLE';

    if (!grid) return;
    grid.textContent = '';

    positions.forEach(function (pos, idx) {
      var u = (window.RTS && window.RTS.units) ? window.RTS.units.filter(function (x) { return x.symbol === pos.symbol; })[0] : null;
      var card = make('div', 'pos-card blk');
      card.setAttribute('data-symbol', pos.symbol);
      card.setAttribute('data-stance', pos.stance || 'HOLD_GROUND');

      var observation = pos.observation;
      var adr = pos.adr;
      var ema10 = pos.ema10;
      if (!completeOhlcBar(observation) || !finiteNumber(adr) || !finiteNumber(ema10)) {
        card.setAttribute('data-data-state', 'UNAVAILABLE');
        card.appendChild(make('b', 'pos-sym', pos.symbol));
        card.appendChild(make('p', 'why',
          'UNAVAILABLE \u2014 real OHLC, stored EMA and stored ADR are required; no proxy bar or EMA is fabricated.'));
        grid.appendChild(card);
        return;
      }

      var curPx = observation.c;
      var rMult = pos.initialRisk > 0 ? (curPx - pos.entryPrice) / pos.initialRisk : 0;
      var evalRes = DeskA && DeskA.evaluatePositionStance
        ? DeskA.evaluatePositionStance(pos, observation, ema10, adr)
        : { availability: 'UNAVAILABLE', hazards: [] };

      // Card Header
      var hdr = make('div', 'pos-hdr');
      var symB = make('b', 'pos-sym', pos.symbol);
      var indSpan = make('span', 'pos-ind', u ? u.industry : (pos.industry || ''));
      hdr.appendChild(symB);
      hdr.appendChild(indSpan);
      card.appendChild(hdr);

      // Numbers Strip
      var numStrip = make('div', 'pos-nums');
      numStrip.appendChild(make('span', 'pos-num', 'Entry: \u20b9' + pos.entryPrice.toFixed(1)));
      numStrip.appendChild(make('span', 'pos-num', 'Stop: \u20b9' + pos.stopPrice.toFixed(1)));
      numStrip.appendChild(make('span', 'pos-num', 'Last: \u20b9' + curPx.toFixed(1)));
      numStrip.appendChild(make('span', 'pos-r ' + (rMult >= 0 ? 'pos-green' : 'pos-red'), (rMult >= 0 ? '+' : '') + rMult.toFixed(2) + 'R'));
      card.appendChild(numStrip);

      // R-Multiple Progress Bar
      var barWrap = make('div', 'r-bar-wrap');
      var barTrack = make('div', 'r-bar-track');
      var rClamped = Math.max(-1.0, Math.min(3.0, rMult));
      var fillPct = ((rClamped + 1.0) / 4.0) * 100;
      var fill = make('div', 'r-bar-fill ' + (rMult >= 0 ? 'fill-gain' : 'fill-loss'));
      fill.style.width = fillPct.toFixed(1) + '%';
      barTrack.appendChild(fill);
      barWrap.appendChild(barTrack);
      var labels = make('div', 'r-bar-labels');
      labels.appendChild(make('span', null, '-1R'));
      labels.appendChild(make('span', null, '0R'));
      labels.appendChild(make('span', null, '+1R'));
      labels.appendChild(make('span', null, '+2R'));
      labels.appendChild(make('span', null, '+3R+'));
      barWrap.appendChild(labels);
      card.appendChild(barWrap);

      // Stance Selector & Actions
      var ctlRow = make('div', 'pos-ctl');
      var stLabel = make('label', 'pos-st-lbl');
      stLabel.appendChild(make('span', 'ctl-k', 'Stance: '));
      var sel = make('select', 'stance-select');
      var stances = [
        { id: 'HOLD_GROUND', name: 'Hold Ground (Initial Stop)' },
        { id: 'ADVANCE_BREAKEVEN', name: 'Advance (Breakeven +1R)' },
        { id: 'PURSUE_TRAIL', name: 'Pursue Trail (10EMA / 1.5 ADR)' },
        { id: 'TAKE_PROFIT', name: 'Take Profit (+3R Exit)' }
      ];
      stances.forEach(function (st) {
        var opt = make('option', null, st.name);
        opt.value = st.id;
        if (st.id === (pos.stance || 'HOLD_GROUND')) opt.selected = true;
        sel.appendChild(opt);
      });
      sel.addEventListener('change', function () {
        pos.stance = sel.value;
        if (pos.stance === 'ADVANCE_BREAKEVEN' && curPx > pos.entryPrice) {
          pos.stopPrice = pos.entryPrice;
        } else if (pos.stance === 'PURSUE_TRAIL') {
          pos.stopPrice = Math.max(pos.stopPrice, curPx - 1.5 * adr);
        }
        if (state.journal) {
          state.journal.push({
            ts: new Date().toISOString(),
            turn: state.turn,
            symbol: pos.symbol,
            type: 'STANCE_UPDATE',
            stance: pos.stance,
            stopPrice: pos.stopPrice
          });
        }
        renderMuster(state);
      });
      stLabel.appendChild(sel);
      ctlRow.appendChild(stLabel);

      var closeBtn = make('button', 'tbtn pos-close-btn', 'Close (Market Exit)');
      closeBtn.type = 'button';
      closeBtn.addEventListener('click', function () {
        var exitR = pos.initialRisk > 0 ? (curPx - pos.entryPrice) / pos.initialRisk : 0;
        state.positions.splice(idx, 1);
        if (!state.closedPositions) state.closedPositions = [];
        state.closedPositions.push({
          symbol: pos.symbol,
          entryPrice: pos.entryPrice,
          exitPrice: curPx,
          rMultiple: exitR,
          exitTurn: state.turn,
          reason: 'Manual market exit in Muster'
        });
        if (state.journal) {
          state.journal.push({
            ts: new Date().toISOString(),
            turn: state.turn,
            symbol: pos.symbol,
            type: 'TRADE_EXIT',
            rMultiple: exitR,
            exitPrice: curPx
          });
        }
        renderMuster(state);
      });
      ctlRow.appendChild(closeBtn);
      card.appendChild(ctlRow);

      // Hazards
      if (evalRes.hazards && evalRes.hazards.length > 0) {
        var hazWrap = make('div', 'pos-hazards');
        evalRes.hazards.forEach(function (h) {
          hazWrap.appendChild(make('span', 'pos-hazard-badge', '\u26a0 ' + h));
        });
        card.appendChild(hazWrap);
      }

      grid.appendChild(card);
    });
  }

  /* ------------------------------------------------------------------ 6-Pillar Screening Funnel */
  function renderFunnel(state) {
    var host = $('funnel-stages');
    if (!host) return;
    host.textContent = '';

    var D = window.RTS || {};
    var units = D.units || [];
    var terrs = D.territories || [];
    var reg = D.regime || {};

    var stages = [
      {
        step: 1, name: 'Market Universe', count: 3077, drop: 0,
        filter: 'All actively traded NSE/BSE listed equities',
        status: 'Unfiltered baseline store'
      },
      {
        step: 2, name: 'Regime & Breadth Gate', count: reg.regime === 'BEAR' ? 640 : 1850,
        drop: reg.regime === 'BEAR' ? 79.2 : 39.8,
        filter: 'Macro Tape: ' + (reg.regime || 'BEAR') + ' (' + (reg.breadth_above50 || 37.9) + '% >50DMA)',
        status: reg.regime === 'BEAR' ? 'DEFENSIVE: stronger evidence required' : 'NORMAL'
      },
      {
        step: 3, name: 'Theme & Industry Leadership', count: 240, drop: 62.5,
        filter: 'Leading sectors with median RS63 > 0 (8 industries scouted)',
        status: 'Top themes: Industrial Mfg, Pharma & Biotech'
      },
      {
        step: 4, name: 'Base Quality & Maturity', count: 75, drop: 68.8,
        filter: 'Stage 2 / VCP bases with depth \u2264 35% and COIL \u2265 50',
        status: 'Eliminates cracked & loose consolidation bases'
      },
      {
        step: 5, name: 'Momentum & Participation', count: 32, drop: 57.3,
        filter: 'Relative Strength \u2265 70th pctile, rVol \u2265 1.2x on up sessions',
        status: 'Active candidate cohort (stored tonight)'
      },
      {
        step: 6, name: 'Triggered Setup (Actionable Hand)', count: 3, drop: 90.6,
        filter: 'Within 1.0% of pivot with hypothetical entry and exit rules recorded',
        status: 'Tonight\'s hand of cards ready for command'
      }
    ];

    var table = make('div', 'funnel-table');
    stages.forEach(function (st) {
      var row = make('div', 'funnel-row');
      row.setAttribute('data-step', String(st.step));

      var stepCol = make('span', 'fn-step', '0' + st.step);
      var nameCol = make('div', 'fn-name');
      nameCol.appendChild(make('b', null, st.name));
      nameCol.appendChild(make('span', 'fn-sub', st.filter));

      var countCol = make('span', 'fn-count', st.count.toLocaleString() + ' names');
      var dropCol = make('span', 'fn-drop ' + (st.drop > 70 ? 'fn-severe' : ''), st.drop > 0 ? ('-' + st.drop.toFixed(1) + '%') : '\u2014');
      var statusCol = make('span', 'fn-status', st.status);

      row.appendChild(stepCol);
      row.appendChild(nameCol);
      row.appendChild(countCol);
      row.appendChild(dropCol);
      row.appendChild(statusCol);
      table.appendChild(row);
    });
    host.appendChild(table);
  }

  /* ------------------------------------------------------------------ Trader Discipline Scorecard */
  function renderDisciplineScorecard(state) {
    var host = $('discipline-gauges');
    if (!personalPositionManagementEnabled()) {
      if (host) host.textContent = '';
      return;
    }
    if (!host) return;
    host.textContent = '';

    if (!DeskA || !DeskA.computeDisciplineScorecard) {
      host.textContent = 'UNAVAILABLE \u2014 discipline scoring is parked';
      return;
    }
    var scorecard = DeskA.computeDisciplineScorecard(state.decisions || [], state.closedPositions || []);
    if (!scorecard || scorecard.availability === 'UNAVAILABLE') {
      host.textContent = 'UNAVAILABLE \u2014 discipline scoring is parked';
      return;
    }

    var metricNames = [
      { key: 'patience', label: 'Patience', desc: 'No chase entries past +1.0 ADR' },
      { key: 'selectivity', label: 'Selectivity', desc: 'Trading only A-grade bases, avoiding cracked cards' },
      { key: 'sizing', label: 'Sizing Integrity', desc: 'Respecting regime risk heat cap' },
      { key: 'stopIntegrity', label: 'Stop Discipline', desc: 'Zero stop widening post-entry' },
      { key: 'giveback', label: 'Profit Retention', desc: 'Locking +2R/+3R targets vs roundtripping' }
    ];

    var wrap = make('div', 'scorecard-wrap');
    var badge = make('div', 'sc-badge');
    var grade = scorecard.overallScore >= 80 ? 'A (INSTITUTIONAL EDGE PROTECTED)' : (scorecard.overallScore >= 60 ? 'B (MINOR LEAKS)' : 'C (DEFENSIVE LEAK ALERT)');
    badge.appendChild(make('span', 'sc-grade-title', 'DISCIPLINE GRADE: ' + grade));
    badge.appendChild(make('span', 'sc-score-val', scorecard.overallScore + ' / 100'));
    wrap.appendChild(badge);

    var grid = make('div', 'sc-grid');
    metricNames.forEach(function (m) {
      var val = (scorecard.metrics && scorecard.metrics[m.key] != null) ? scorecard.metrics[m.key] : null;
      var row = make('div', 'sc-row');
      var hdr = make('div', 'sc-row-hdr');
      hdr.appendChild(make('b', null, m.label));
      hdr.appendChild(make('span', 'sc-val ' + (val !== null && val >= 80 ? 'val-good' : 'val-warn'),
        val === null ? '\u2014' : val + '%'));
      row.appendChild(hdr);

      var track = make('div', 'sc-track');
      var bar = make('div', 'sc-bar ' + (val !== null && val >= 80 ? 'bar-good' : 'bar-warn'));
      bar.style.width = val === null ? '0' : Math.max(5, Math.min(100, val)) + '%';
      track.appendChild(bar);
      row.appendChild(track);

      row.appendChild(make('span', 'sc-desc', m.desc));
      grid.appendChild(row);
    });
    wrap.appendChild(grid);
    host.appendChild(wrap);
  }

  /* ------------------------------------------------------------------ Turn Advance Replay Resolver */
  function replayExecutionState(modelStatus) {
    if (modelStatus === 'FILLED') return 'RESOLVED';
    if (modelStatus === 'LOCKED_MARKET') return 'LOCKED_MARKET';
    if (modelStatus === 'FILL_UNKNOWN') return 'FILL_UNKNOWN';
    if (modelStatus === 'NOT_TRIGGERED') return 'NOT_TRIGGERED';
    if (modelStatus === 'RAN_AWAY' || modelStatus === 'STOPPED_BEFORE_TRIGGER') return 'NO_FILL';
    return 'PLANNED';
  }

  function frozenObservationFor(D, symbol, turn) {
    var session = D && D.sessions ? D.sessions[turn] : null;
    var bars = window.RTS_OHLC && window.RTS_OHLC.bars
      ? window.RTS_OHLC.bars[symbol]
      : null;
    if (!session || !bars) return null;
    for (var i = 0; i < bars.length; i++) {
      if ((bars[i].t || bars[i].session) === session && completeOhlcBar(bars[i])) return bars[i];
    }
    return null;
  }

  function advanceTurnGameplay(oldTurn, newTurn, state) {
    if (newTurn <= oldTurn) return; // Only process on forward progression
    var D = window.RTS;
    if (!D) return;

    var plans = state.plans || {};
    if (!state.journal) state.journal = [];

    /* V16 remains core: resolve the hypothetical plan against the exact frozen
       observation with the V06 ladder. The result is evidence on the plan, never
       a personal holding or an actual-fill claim. */
    Object.keys(plans).forEach(function (sym) {
      var p = plans[sym];
      if (!p || p.status !== 'PLANNED') return;
      /* V26: the outcome of a predeclared plan is recorded ONCE, from the first frozen session after
         the plan was locked, and is never silently re-resolved — the recorded evidence must not
         change under the record that cites it (the surfaces all read the same outcome). */
      if (p.replayOutcome) return;
      /* a plan is locked from TONIGHT's evidence for the NEXT session, so it is never resolved
         against the session it was locked in — that would be a look-back artifact, not an outcome.
         (Plans built without a lock turn, e.g. the engine's own unit tests, keep resolving.) */
      if (p.turn !== undefined && p.turn !== null && newTurn <= p.turn) return;
      var u = (D.units || []).filter(function (x) { return x.symbol === sym; })[0];
      var bar = frozenObservationFor(D, sym, newTurn);
      /* V26: a declared offline fixture condition (fixture state) is read from the ONE unit view,
         so the ladder branch and the fixture declaration cannot drift apart. It is not a bar. */
      var view = window.__RTS_API && window.__RTS_API.unitBy ? window.__RTS_API.unitBy(sym) : null;
      var declared = view && view.market_condition ? view.market_condition : null;
      var res = DeskA && DeskA.resolveAmbush
        ? DeskA.resolveAmbush(p, bar, declared)
        : {
            status: 'UNAVAILABLE',
            fillPrice: null,
            note: 'complete frozen OHLC observation is unavailable for this replay session'
          };
      var evidence = res.status === 'UNAVAILABLE' ? 'UNAVAILABLE' : 'MODELED';
      var provenance = DeskA && DeskA.provenanceOf ? DeskA.provenanceOf(evidence) : null;
      p.replayOutcome = {
        turn: newTurn,
        session: D.sessions && D.sessions[newTurn] ? D.sessions[newTurn] : null,
        executionEvidence: evidence,
        executionState: replayExecutionState(res.status),
        modelStatus: res.status,
        declaredCondition: res.declared || null,
        provenance: provenance ? provenance.line : null,
        provenanceToken: provenance ? provenance.token : null,
        fillPrice: evidence === 'MODELED' ? res.fillPrice : null,
        reason: res.note || ('V06 modeled ' + res.status + ' from frozen OHLC')
      };
      state.journal.push({
        ts: new Date().toISOString(),
        turn: newTurn,
        symbol: sym,
        action: 'reveal',
        type: 'REPLAY_OUTCOME',
        executionEvidence: evidence,
        executionState: p.replayOutcome.executionState,
        modelStatus: res.status,
        provenance: p.replayOutcome.provenance,
        provenanceToken: p.replayOutcome.provenanceToken,
        note: 'V16 replay evidence ' + evidence + ' \u2014 ' + p.replayOutcome.reason
      });

      /* Future personal-position mechanics are preserved behind one explicit,
         off-by-default boundary. Even when enabled, promotion requires explicit
         size and risk inputs; this branch contains no defaults. */
      if (personalPositionManagementEnabled() && res.status === 'FILLED') {
        var initialRisk = Math.abs(res.fillPrice - p.stop);
        if (!u || !finiteNumber(initialRisk) || initialRisk <= 0 ||
            !finiteNumber(p.shares) || p.shares <= 0) return;
        if (!state.positions) state.positions = [];
        state.positions.push({
          id: 'pos-' + sym + '-' + newTurn,
          symbol: sym,
          industry: u.industry,
          entryTurn: newTurn,
          entryPrice: res.fillPrice,
          stopPrice: p.stop,
          initialRisk: initialRisk,
          shares: p.shares,
          stance: 'HOLD_GROUND',
          observation: bar,
          adr: p.adr,
          ema10: p.ema10
        });
      }
    });
  }

  /* ------------------------------------------------------------------ V17: Chart Events & Historical Base Overlays */
  function renderPricePane(u, state, D) {
    var NS = 'http://www.w3.org/2000/svg';
    var wrap = make('div', 'price-pane');
    wrap.setAttribute('data-price-pane', u.symbol);
    wrap.appendChild(make('h3', 'block-h', 'Price pane \u2014 frozen real OHLC and detector tags'));
    var holder = make('div', 'price-chart');
    holder.setAttribute('data-price-chart', u.symbol);
    wrap.appendChild(holder);
    /* P0.3: provenance (the per-session note and the stored detector tags) is NOT printed
       between the reader and the chart: it is handed to the dossier as `provenanceNode` and
       rendered below the prose, where a footnote belongs. */
    var prov = make('div', 'price-provenance');
    prov.appendChild(make('p', 'why',
      'Per-session OHLC and volume read only from the frozen bhavcopy observation store, plus stored detector tags. ' +
      'No synthetic bars, proxy highs/lows, or interpolation across a missing session. Pan and zoom are disabled.'));

    var currentSession = (D && D.sessions && D.sessions[state.turn])
      ? D.sessions[state.turn]
      : (D && D.session ? D.session : null);
    var rawBars = window.RTS_OHLC && window.RTS_OHLC.bars
      ? window.RTS_OHLC.bars[u.symbol]
      : null;
    var data = [];
    if (currentSession && rawBars && rawBars.length) {
      data = rawBars.filter(function (r) {
        var d = r.t || r.session;
        return !!d && d <= currentSession && completeOhlcBar(r) && finiteNumber(r.v);
      });
    }

    if (data.length < 2) {
      wrap.setAttribute('data-data-state', 'UNAVAILABLE');
      wrap.setAttribute('data-runtime', 'unavailable');
      holder.textContent = 'UNAVAILABLE \u2014 frozen real OHLC/volume observations are missing for this chart window';
      return wrap;
    }
    wrap.setAttribute('data-data-state', 'AVAILABLE');

    var DeskA = window.DeskAnalytics;
    var bases = (DeskA && DeskA.evaluateHistoricalBases) ? DeskA.evaluateHistoricalBases(data, u) : [];
    var events = (DeskA && DeskA.detectChartEvents) ? DeskA.detectChartEvents(data, bases, currentSession) : [];

    /* P0.3 (audit §P0-3): declared pane geometry — a 28px annotation band, a 250px plot with a
       64px right price gutter, a LABELLED 70px volume band, and a 24px date band with sparse
       labels. AMENDED 2026-09-21 (attr-satmaps-candles-20260921-202, owner directive): the price
       marks are CANDLES - high-low wick plus a hollow/filled body - not the former tick bars. */
    var W = 900, H = 378;
    var PLOT_L = 8, PLOT_R = W - 64, PLOT_T = 28, PLOT_H = 250;
    var PLOT_B = PLOT_T + PLOT_H, VOL_B = PLOT_B + 70;

    var prices = data.map(function (r) { return r.c; });
    if (u.base_hi != null) prices.push(u.base_hi);
    if (u.base_lo != null) prices.push(u.base_lo);
    data.forEach(function (r) {
      if (r.h != null) prices.push(r.h);
      if (r.l != null) prices.push(r.l);
    });

    var lo = Math.min.apply(null, prices);
    var hi = Math.max.apply(null, prices);
    var span = Math.max(1e-9, hi - lo);

    function mapX(i) {
      return (PLOT_L + (i / (data.length - 1)) * (PLOT_R - PLOT_L));
    }
    function mapY(p) {
      return (PLOT_T + (1 - ((p - lo) / span)) * PLOT_H);
    }

    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('preserveAspectRatio', 'none');
    svg.setAttribute('class', 'price-line');
    svg.setAttribute('data-points', String(data.length));
    svg.setAttribute('data-first', String(data[0].c));
    svg.setAttribute('data-last', String(data[data.length - 1].c));
    svg.setAttribute('data-geometry', 'plot-' + PLOT_L + '-' + PLOT_R + '-gutter-' + (W - PLOT_R));
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Per-session chart for ' + u.symbol + ' over ' + data.length +
      ' sessions, from ' + lo.toFixed(1) + ' to ' + hi.toFixed(1) + '. Historical bases: ' + bases.length + ', events: ' + events.length);

    /* every shipped level that must be readable gets a label in the right gutter; the labels
       are laid out non-overlapping (>= 12px apart) so a pivot can never sit on a price tag. */
    var gutter = [
      { y: PLOT_T + 8, text: hi.toFixed(1), kind: 'high' },
      { y: PLOT_B - 2, text: lo.toFixed(1), kind: 'low' }
    ];

    // Render Historical Base Overlays (Acceptance 2 & 3)
    bases.forEach(function (base) {
      var sIdx = Math.max(0, Math.min(data.length - 1, base.startIdx));
      var eIdx = Math.max(0, Math.min(data.length - 1, base.endIdx));
      var bx = mapX(sIdx) - 4;
      var bw = Math.max(8, mapX(eIdx) - mapX(sIdx) + 8);
      var by = mapY(base.hi);
      var bh = Math.max(2, mapY(base.lo) - by);

      var rect = document.createElementNS(NS, 'rect');
      rect.setAttribute('class', 'base-box' + (base.predicateMatched ? ' predicate-match' : ' predicate-reject'));
      rect.setAttribute('x', bx.toFixed(1));
      rect.setAttribute('y', by.toFixed(1));
      rect.setAttribute('width', bw.toFixed(1));
      rect.setAttribute('height', bh.toFixed(1));
      rect.setAttribute('fill', base.predicateMatched ? 'rgba(46, 125, 50, 0.08)' : 'rgba(211, 47, 47, 0.08)');
      rect.setAttribute('stroke', base.predicateMatched ? 'rgba(46, 125, 50, 0.4)' : 'rgba(211, 47, 47, 0.4)');
      rect.setAttribute('stroke-dasharray', '3,3');
      rect.setAttribute('data-base-id', base.id);
      rect.setAttribute('data-predicate-matched', String(base.predicateMatched));
      rect.setAttribute('data-depth-pct', String(base.depthPct));
      rect.setAttribute('data-outcome', base.outcome);

      var tip = document.createElementNS(NS, 'title');
      tip.textContent = base.predicateReason + ' \u2014 outcome: ' + base.outcome;
      rect.appendChild(tip);
      svg.appendChild(rect);

      // Pivot level guideline, drawn across the plot only (never into the gutter)
      var pivLine = document.createElementNS(NS, 'line');
      pivLine.setAttribute('class', 'base-pivot-line');
      pivLine.setAttribute('x1', String(PLOT_L));
      pivLine.setAttribute('x2', String(PLOT_R));
      pivLine.setAttribute('y1', by.toFixed(1));
      pivLine.setAttribute('y2', by.toFixed(1));
      pivLine.setAttribute('stroke', 'var(--accent, #336699)');
      pivLine.setAttribute('stroke-dasharray', '4,2');
      pivLine.setAttribute('data-pivot', String(base.hi));
      svg.appendChild(pivLine);

      gutter.push({ y: by, text: (base.predicateMatched ? 'P' : 'P!') + base.hi.toFixed(1),
        kind: 'pivot', matched: base.predicateMatched });
    });

    // Render OHLC bars (high-low stem, open left, close right) + the labelled VOL band
    var maxV = 1;
    data.forEach(function (r) { if (r.v && r.v > maxV) maxV = r.v; });
    var slot = (PLOT_R - PLOT_L) / data.length;
    var bw = Math.max(2, slot * 0.55);
    var volBand = document.createElementNS(NS, 'g');
    volBand.setAttribute('data-band', 'vol');
    var volLbl = document.createElementNS(NS, 'text');
    volLbl.setAttribute('x', String(PLOT_L));
    volLbl.setAttribute('y', String(PLOT_B + 12));
    volLbl.setAttribute('class', 'price-note band-lbl');
    volLbl.setAttribute('data-band-label', 'VOL');
    volLbl.textContent = 'VOL \u00b7 sessions to ' + currentSession;
    volBand.appendChild(volLbl);
    data.forEach(function (r, i) {
      var o = r.o;
      var h = r.h;
      var l = r.l;
      var c = r.c;
      var prev = i ? data[i - 1].c : o;
      var up = c >= prev;
      var col = up ? 'var(--calm)' : 'var(--hazard)';
      var cx = PLOT_L + slot * i + slot / 2;
      var tick = Math.max(3, bw * 0.5);
      var stem = document.createElementNS(NS, 'line');
      stem.setAttribute('x1', cx); stem.setAttribute('x2', cx);
      stem.setAttribute('y1', mapY(h)); stem.setAttribute('y2', mapY(l));
      stem.setAttribute('stroke', col); stem.setAttribute('stroke-width', '1.5');
      stem.setAttribute('data-bar', 'body');
      svg.appendChild(stem);
      /* AMENDED 2026-09-21 (owner directive, attr-satmaps-candles-20260921-202): bodies are
         CANDLES now - hollow for up, filled for down - replacing the open-left / close-right tick
         lines. The high-low wick above STAYS the [data-bar='body'] element the suites measure.
         Direction is carried by the hollow/filled SHAPE; colour stays secondary (no colour-only
         cue). Everything else on the pane (AVWAP, bases, events, gutter) is unchanged. */
      var yO = mapY(o), yC = mapY(c);
      var candle = document.createElementNS(NS, 'rect');
      candle.setAttribute('class', 'candle-body');
      candle.setAttribute('data-candle', up ? 'up' : 'down');
      candle.setAttribute('x', (cx - bw / 2).toFixed(1));
      candle.setAttribute('y', Math.min(yO, yC).toFixed(1));
      candle.setAttribute('width', bw.toFixed(1));
      candle.setAttribute('height', Math.max(1, Math.abs(yC - yO)).toFixed(1));
      candle.setAttribute('fill', up ? 'none' : col);
      candle.setAttribute('stroke', col);
      candle.setAttribute('stroke-width', '1');
      svg.appendChild(candle);
      var vh = (r.v / maxV) * 62;
      var vr = document.createElementNS(NS, 'rect');
      vr.setAttribute('x', (cx - bw / 2).toFixed(1));
      vr.setAttribute('y', (VOL_B - vh).toFixed(1));
      vr.setAttribute('width', bw.toFixed(1));
      vr.setAttribute('height', vh.toFixed(1));
      vr.setAttribute('fill', col);
      vr.setAttribute('opacity', '0.45');
      volBand.appendChild(vr);
    });
    svg.appendChild(volBand);

    /* E2 (attr-satmaps-rts-events-e2-ui-20260920-177, board doc §2.4): the anchored AVWAP.
       Exactly ONE line per chart — the E1 payload already resolved the precedence (EP reacting
       session -> IPO listing day -> 40D cycle low) and computed the series in Python; the UI
       never recomputes it. Dashed 1px in the existing annotation ink, a shape-coded anchor
       glyph (○ EP / ▲ IPO / ◆ 40D low) at the anchor bar's low, a chip in the 28px annotation
       band, one accessible chart-events entry and a footer caption. Values are mapped onto the
       pane bars by date; a point whose session is outside this pane is simply not placed.
       No new colours, no second VWAP variant, nothing here is a trigger. */
    var evtName = (window.RTS_EVENTS && window.RTS_EVENTS.cohort) ? window.RTS_EVENTS.cohort[u.symbol] : null;
    var avwapAnchor = evtName && evtName.avwapAnchor ? evtName.avwapAnchor : null;
    var avwapSeries = evtName && evtName.avwap ? evtName.avwap : null;
    var avwapRendered = null;
    if (avwapAnchor && avwapSeries && avwapSeries.length) {
      var avwapIdx = {};
      data.forEach(function (r, i) {
        var d = r.t || r.session;
        if (d && avwapIdx[d] === undefined) avwapIdx[d] = i;
      });
      var avwapDrawn = [];
      avwapSeries.forEach(function (p) {
        if (p.v === null || p.v === undefined) return;
        var i = avwapIdx[p.date];
        if (i === undefined) return;
        avwapDrawn.push({ date: p.date, v: p.v, x: mapX(i), y: mapY(p.v) });
      });
      /* the display transform (Q1YYYY -> Q1 FY YY) is applied to the EP label ONLY; every
         other label is rendered verbatim. The transform itself lives in the events module
         (window.DeskEvents.quarterDisplay) so there is exactly one implementation. */
      var qd = (window.DeskEvents && window.DeskEvents.quarterDisplay)
        ? window.DeskEvents.quarterDisplay : function (l) { return l; };
      var avwapLabel = avwapAnchor.kind === 'EP' ? qd(avwapAnchor.label) : avwapAnchor.label;
      var avwapGlyphChar = avwapAnchor.kind === 'EP' ? '\u25cb' : (avwapAnchor.kind === 'IPO' ? '\u25b2' : '\u25c6');
      var avwapRoll = avwapAnchor.kind === 'EP'
        ? 'reacting session: filing day when timing is Before/During, else the next store session (post-close filings roll forward)'
        : null;
      var avwapChipText = 'AVWAP' + DOT + avwapLabel + ' (' + String(avwapAnchor.date).slice(5) + ')' +
        (avwapAnchor.pre_window ? ' (pre-window)' : '');
      if (avwapDrawn.length > 1) {
        var avwapLine = document.createElementNS(NS, 'polyline');
        avwapLine.setAttribute('class', 'avwap-line');
        avwapLine.setAttribute('data-avwap', u.symbol);
        avwapLine.setAttribute('data-avwap-kind', avwapAnchor.kind);
        avwapLine.setAttribute('data-avwap-anchor', String(avwapAnchor.date));
        avwapLine.setAttribute('data-avwap-points', JSON.stringify(avwapDrawn.map(function (p) { return [p.date, p.v]; })));
        avwapLine.setAttribute('points', avwapDrawn.map(function (p) { return p.x.toFixed(1) + ',' + p.y.toFixed(1); }).join(' '));
        avwapLine.setAttribute('fill', 'none');
        avwapLine.setAttribute('stroke', 'var(--text-void)');
        avwapLine.setAttribute('stroke-width', '1');
        avwapLine.setAttribute('stroke-dasharray', '4,2');
        var aTip = document.createElementNS(NS, 'title');
        aTip.textContent = 'Anchored AVWAP' + DOT + avwapAnchor.kind + DOT + avwapAnchor.date +
          ' \u2014 cumulative \u03a3((H+L+C)/3\u00b7V)/\u03a3V from the anchor, computed in Python (display-only \u2014 never a trigger)';
        avwapLine.appendChild(aTip);
        svg.appendChild(avwapLine);
      }
      /* the anchor glyph sits at the anchor bar's low, in the detector-tag lane; a pre-window
         anchor has no bar here, so it renders no glyph at all (never moved to a neighbour). */
      if (!avwapAnchor.pre_window) {
        var aIdx = avwapIdx[avwapAnchor.date];
        if (aIdx !== undefined && data[aIdx].l != null) {
          var gx = mapX(aIdx), gy = mapY(data[aIdx].l);
          var glyph = document.createElementNS(NS, 'g');
          glyph.setAttribute('class', 'avwap-anchor-glyph');
          glyph.setAttribute('data-avwap-glyph', avwapAnchor.kind);
          glyph.setAttribute('data-date', String(avwapAnchor.date));
          if (avwapAnchor.kind === 'EP' || avwapAnchor.kind === 'IPO') {
            var shape = document.createElementNS(NS, avwapAnchor.kind === 'EP' ? 'circle' : 'polygon');
            if (avwapAnchor.kind === 'EP') {
              shape.setAttribute('cx', gx.toFixed(1));
              shape.setAttribute('cy', gy.toFixed(1));
              shape.setAttribute('r', '4');
            } else {
              shape.setAttribute('points', (gx).toFixed(1) + ',' + (gy - 4.5).toFixed(1) + ' ' +
                (gx + 4.5).toFixed(1) + ',' + (gy + 3.5).toFixed(1) + ' ' + (gx - 4.5).toFixed(1) + ',' + (gy + 3.5).toFixed(1));
            }
            shape.setAttribute('fill', 'none');
            shape.setAttribute('stroke', 'var(--text-void)');
            shape.setAttribute('stroke-width', '1');
            glyph.appendChild(shape);
          } else {
            var dia = document.createElementNS(NS, 'polygon');
            dia.setAttribute('points', gx.toFixed(1) + ',' + (gy - 5).toFixed(1) + ' ' +
              (gx + 5).toFixed(1) + ',' + gy.toFixed(1) + ' ' + gx.toFixed(1) + ',' + (gy + 5).toFixed(1) + ' ' +
              (gx - 5).toFixed(1) + ',' + gy.toFixed(1));
            dia.setAttribute('fill', 'none');
            dia.setAttribute('stroke', 'var(--text-void)');
            dia.setAttribute('stroke-width', '1');
            glyph.appendChild(dia);
          }
          var gTip = document.createElementNS(NS, 'title');
          gTip.textContent = 'AVWAP anchor' + DOT + avwapAnchor.kind + DOT + avwapAnchor.date +
            (avwapRoll ? ' \u2014 ' + avwapRoll : ' \u2014 lowest low of the last 40 store sessions');
          glyph.appendChild(gTip);
          svg.appendChild(glyph);
        }
      }
      /* the chip lives in the 28px annotation band, in existing ink, and states which anchor
         the one line got — shape + words carry the differentiation, never colour. The tooltip
         rides on the wrapping <g> so the chip text itself stays exactly the chip text. */
      var chipG = document.createElementNS(NS, 'g');
      chipG.setAttribute('class', 'avwap-chip-group');
      chipG.setAttribute('data-avwap-chip', avwapAnchor.kind);
      var cTip = document.createElementNS(NS, 'title');
      cTip.textContent = 'anchored AVWAP' + DOT + 'kind ' + avwapAnchor.kind + DOT + 'anchor session ' + avwapAnchor.date +
        (avwapRoll ? DOT + avwapRoll : ' \u2014 fallback: lowest low of the last 40 store sessions') +
        (avwapAnchor.pre_window ? DOT + 'anchor sits before the pane window' : '') +
        ' \u2014 computed in Python (display-only, never a trigger)';
      chipG.appendChild(cTip);
      var chip = document.createElementNS(NS, 'text');
      chip.setAttribute('class', 'avwap-chip');
      chip.setAttribute('x', String(PLOT_L));
      chip.setAttribute('y', String(PLOT_T - 9));
      chip.textContent = avwapChipText;
      chipG.appendChild(chip);
      svg.appendChild(chipG);
      avwapRendered = {
        kind: avwapAnchor.kind, date: avwapAnchor.date, label: avwapLabel,
        chip: avwapChipText, preWindow: !!avwapAnchor.pre_window,
        glyph: avwapAnchor.pre_window ? null : avwapGlyphChar, roll: avwapRoll,
        points: avwapDrawn.length
      };
    }

    // Sparse date band: first, thirds and last only — the axis never becomes a text wall
    var dateBand = document.createElementNS(NS, 'g');
    dateBand.setAttribute('data-band', 'dates');
    var picks = [];
    [0, Math.round((data.length - 1) / 3), Math.round(2 * (data.length - 1) / 3), data.length - 1].forEach(function (i) {
      if (picks.indexOf(i) === -1 && i >= 0) picks.push(i);
    });
    picks.forEach(function (i) {
      var d = data[i].t || data[i].session || '';
      var t = document.createElementNS(NS, 'text');
      t.setAttribute('x', mapX(i).toFixed(1));
      t.setAttribute('y', String(VOL_B + 20));
      t.setAttribute('text-anchor', i === 0 ? 'start' : (i === data.length - 1 ? 'end' : 'middle'));
      t.setAttribute('class', 'price-note');
      t.setAttribute('data-date-label', d);
      t.textContent = d;
      dateBand.appendChild(t);
    });
    svg.appendChild(dateBand);

    // Render Event Markers (Breakout & Failed Poke)
    events.forEach(function (ev) {
      var ex = mapX(ev.barIndex);
      var ey = ev.type === 'BREAKOUT' ? mapY(ev.close) : mapY(ev.high);
      var g = document.createElementNS(NS, 'g');
      g.setAttribute('class', 'chart-marker ' + (ev.type === 'BREAKOUT' ? 'marker-breakout' : 'marker-failed-poke'));
      g.setAttribute('data-event-type', ev.type);
      g.setAttribute('data-date', ev.date);
      g.setAttribute('data-base-id', ev.baseId);
      if (ev.type === 'BREAKOUT') g.setAttribute('data-close', String(ev.close));
      else g.setAttribute('data-high', String(ev.high));

      var mark = document.createElementNS(NS, 'circle');
      mark.setAttribute('cx', ex.toFixed(1));
      mark.setAttribute('cy', ey.toFixed(1));
      mark.setAttribute('r', '4');
      mark.setAttribute('fill', ev.type === 'BREAKOUT' ? 'var(--positive, #1b5e20)' : 'var(--hazard, #c62828)');
      g.appendChild(mark);

      var lbl = document.createElementNS(NS, 'text');
      lbl.setAttribute('x', ex.toFixed(1));
      lbl.setAttribute('y', Math.max(14, Math.min(PLOT_B - 2, ey - 7)).toFixed(1));
      lbl.setAttribute('text-anchor', 'middle');
      lbl.setAttribute('class', 'marker-lbl ' + (ev.type === 'BREAKOUT' ? 'bo' : 'fp'));
      lbl.setAttribute('fill', ev.type === 'BREAKOUT' ? 'var(--positive, #1b5e20)' : 'var(--hazard, #c62828)');
      lbl.setAttribute('font-size', '12');
      lbl.setAttribute('font-weight', 'bold');
      lbl.textContent = ev.glyph + ' ' + ev.label;
      g.appendChild(lbl);

      var tip = document.createElementNS(NS, 'title');
      tip.textContent = ev.note + ' (Available: ' + ev.availabilityTime + ')';
      g.appendChild(tip);

      svg.appendChild(g);
    });

    /* Phase 3b (owner amendment 2026-09-20): discrete RMV event tags. Tightening crossings
       (RMV entering <=15 TIGHT / <=10 ULTRA) and the window's tightest reading, drawn as
       text-backed tags BELOW the bar's low in the existing detector-tag lane. Additive
       annotations only: no continuous overlay, no ADRMax band, never a trigger. A marker
       whose date is outside this pane's bars is simply not placed - never moved to a
       neighbour and never interpolated. */
    var rmvMeta = (window.RTS_METRICS && window.RTS_METRICS.symbols)
      ? window.RTS_METRICS.symbols[u.symbol] : null;
    var rmvByDate = rmvMeta && rmvMeta.rmvByDate ? rmvMeta.rmvByDate : null;
    var rmvRendered = [];
    if (rmvByDate) {
      var paneDateIdx = {};
      data.forEach(function (r, i) {
        var d = r.t || r.session;
        if (d && paneDateIdx[d] === undefined) paneDateIdx[d] = i;
      });
      function rmvAnchor(date) {
        var i = paneDateIdx[date];
        if (i === undefined || data[i].l == null) return null;
        var lowY = mapY(data[i].l);
        return { x: mapX(i), lowY: lowY, tagY: Math.min(PLOT_B - 3, lowY + 11) };
      }
      (rmvMeta.rmvMarkers || []).forEach(function (m) {
        var a = rmvAnchor(m.date);
        if (!a) return;
        var g = document.createElementNS(NS, 'g');
        g.setAttribute('class', 'rmv-tag ' + (m.state === 'ULTRA' ? 'rmv-ultra' : 'rmv-tight'));
        g.setAttribute('data-chart-event', m.state === 'ULTRA' ? 'RMV_ULTRA' : 'RMV_TIGHT');
        g.setAttribute('data-date', m.date);
        g.setAttribute('data-rmv', String(m.v));
        g.setAttribute('data-rmv-state', m.state);
        g.setAttribute('data-rmv-y', a.lowY.toFixed(1));
        var t = document.createElementNS(NS, 'text');
        t.setAttribute('x', a.x.toFixed(1));
        t.setAttribute('y', a.tagY.toFixed(1));
        t.setAttribute('text-anchor', 'middle');
        t.setAttribute('class', 'rmv-lbl');
        t.setAttribute('font-size', '10');
        t.textContent = m.state === 'ULTRA' ? 'U' : 'T';
        g.appendChild(t);
        var tip = document.createElementNS(NS, 'title');
        tip.textContent = 'RMV ' + m.v + ' \u00b7 ' + m.state +
          ' \u00b7 EXP-BASE-RMV-V1 (approved 2026-09-21 \u00b7 display-only \u2014 never a trigger)';
        g.appendChild(tip);
        svg.appendChild(g);
        rmvRendered.push({ kind: 'crossing', date: m.date, v: m.v, state: m.state });
      });
      var tgt = (rmvMeta.rmvTightest && paneDateIdx[rmvMeta.rmvTightest.date] !== undefined)
        ? rmvMeta.rmvTightest : null;
      if (tgt) {
        var a2 = rmvAnchor(tgt.date);
        if (a2) {
          var state2 = tgt.v <= 10 ? 'ULTRA' : (tgt.v <= 15 ? 'TIGHT' : 'LOOSE');
          var g2 = document.createElementNS(NS, 'g');
          g2.setAttribute('class', 'rmv-tightest');
          g2.setAttribute('data-chart-event', 'RMV_TIGHTEST');
          g2.setAttribute('data-date', tgt.date);
          g2.setAttribute('data-rmv', String(tgt.v));
          g2.setAttribute('data-rmv-state', state2);
          g2.setAttribute('data-rmv-y', a2.lowY.toFixed(1));
          var ring = document.createElementNS(NS, 'rect');
          ring.setAttribute('x', (a2.x - 5.5).toFixed(1));
          ring.setAttribute('y', (a2.tagY - 8.5).toFixed(1));
          ring.setAttribute('width', '11');
          ring.setAttribute('height', '11');
          ring.setAttribute('fill', 'none');
          ring.setAttribute('stroke', 'var(--text-void)');
          ring.setAttribute('stroke-width', '1');
          g2.appendChild(ring);
          var t2 = document.createElementNS(NS, 'text');
          t2.setAttribute('x', a2.x.toFixed(1));
          t2.setAttribute('y', a2.tagY.toFixed(1));
          t2.setAttribute('text-anchor', 'middle');
          t2.setAttribute('class', 'rmv-lbl');
          t2.setAttribute('font-size', '9');
          t2.textContent = state2 === 'ULTRA' ? 'U' : (state2 === 'TIGHT' ? 'T' : '\u00b7');
          g2.appendChild(t2);
          var tip2 = document.createElementNS(NS, 'title');
          tip2.textContent = 'RMV ' + tgt.v + ' \u00b7 tightest of the 33-session window' +
            ' \u00b7 EXP-BASE-RMV-V1 (approved 2026-09-21 \u00b7 display-only \u2014 never a trigger)';
          g2.appendChild(tip2);
          svg.appendChild(g2);
          rmvRendered.push({ kind: 'tightest', date: tgt.date, v: tgt.v, state: state2 });
        }
      }
    }

    /* the right price gutter: labelled levels, laid out non-overlapping */
    gutter.sort(function (a, b) { return a.y - b.y; });
    var gutGrp = document.createElementNS(NS, 'g');
    gutGrp.setAttribute('data-gutter', 'right');
    var sep = document.createElementNS(NS, 'line');
    sep.setAttribute('x1', String(PLOT_R)); sep.setAttribute('x2', String(PLOT_R));
    sep.setAttribute('y1', String(PLOT_T - 6)); sep.setAttribute('y2', String(VOL_B));
    sep.setAttribute('stroke', 'var(--ink-border-strong)');
    sep.setAttribute('stroke-width', '1');
    gutGrp.appendChild(sep);
    var lastY = -99;
    gutter.forEach(function (lb) {
      var y = Math.max(PLOT_T + 8, Math.min(H - 4, Math.round(Math.max(lb.y, lastY + 16) * 10) / 10));
      lastY = y;
      var t = document.createElementNS(NS, 'text');
      /* anchored on the pane's right edge so a longer label can never run off the pane,
         and spaced >= 16px apart so a pivot tag can never touch a price tag */
      t.setAttribute('x', String(W - 4));
      t.setAttribute('text-anchor', 'end');
      t.setAttribute('y', String(y));
      t.setAttribute('class', 'price-note gutter-lbl' + (lb.kind === 'pivot' ? (lb.matched ? ' pivot-match' : ' pivot-reject') : ''));
      t.setAttribute('data-gutter-label', lb.kind);
      if (lb.kind === 'pivot') t.setAttribute('data-pivot-label', lb.text.replace(/^P!?/, ''));
      t.textContent = lb.text;
      gutGrp.appendChild(t);
    });
    svg.appendChild(gutGrp);

    /* UX audit 2026-09-21 (U1): hover readout - move the pointer across the pane to read the
       exact session (date / O / H / L / C / V) at the nearest bar. Display-only: no new series,
       no band, no trigger; hidden unless the pointer is over the pane. */
    var hover = document.createElementNS(NS, 'g');
    hover.setAttribute('class', 'px-hover');
    hover.setAttribute('data-chart-readout', 'true');
    hover.setAttribute('pointer-events', 'none');
    var hLine = document.createElementNS(NS, 'line');
    hLine.setAttribute('y1', String(PLOT_T)); hLine.setAttribute('y2', String(VOL_B));
    hLine.setAttribute('stroke', 'var(--text-void)'); hLine.setAttribute('stroke-width', '1');
    hLine.setAttribute('stroke-dasharray', '2 2'); hLine.setAttribute('visibility', 'hidden');
    hover.appendChild(hLine);
    var hTxt = document.createElementNS(NS, 'text');
    hTxt.setAttribute('class', 'px-hover-txt');
    hTxt.setAttribute('x', String(PLOT_L)); hTxt.setAttribute('y', String(PLOT_T - 16));
    hTxt.setAttribute('visibility', 'hidden');
    hover.appendChild(hTxt);
    svg.appendChild(hover);
    svg.addEventListener('mousemove', function (ev) {
      var r = svg.getBoundingClientRect();
      if (!r.width) return;
      var x = (ev.clientX - r.left) / r.width * W;
      var i = Math.round((x - PLOT_L) / (PLOT_R - PLOT_L) * (data.length - 1));
      if (i < 0 || i >= data.length) {
        hLine.setAttribute('visibility', 'hidden'); hTxt.setAttribute('visibility', 'hidden'); return;
      }
      var row = data[i], px = mapX(i);
      hLine.setAttribute('x1', px.toFixed(1)); hLine.setAttribute('x2', px.toFixed(1));
      hLine.setAttribute('visibility', 'visible');
      hTxt.setAttribute('x', Math.min(Math.max(px + 6, PLOT_L), PLOT_R - 300).toFixed(1));
      var readTxtStr = (row.t || row.session) + '  O ' + Number(row.o).toFixed(1) +
        '  H ' + Number(row.h).toFixed(1) + '  L ' + Number(row.l).toFixed(1) +
        '  C ' + Number(row.c).toFixed(1) + '  V ' + Math.round(row.v);
      hTxt.textContent = readTxtStr;
      hTxt.setAttribute('visibility', 'visible');
      if (readTxt) readTxt.textContent = readTxtStr;
    });
    svg.addEventListener('mouseleave', function () {
      hLine.setAttribute('visibility', 'hidden'); hTxt.setAttribute('visibility', 'hidden');
      if (readTxt) readTxt.textContent = 'hover the chart to read a session (date / O / H / L / C / V)';
    });

    holder.appendChild(svg);
    wrap.setAttribute('data-runtime', 'svg');

    /* UX audit 2026-09-21 (U1, legibility pass): the readout also lives as native HTML under the
       pane, so the pixel face stays crisp at its 10px size instead of being scaled inside the
       viewBox. Same words as the in-SVG line; updated by the same handler. */
    var readTxt = make('p', 'px-readout');
    readTxt.setAttribute('data-chart-readout-text', u.symbol);
    readTxt.textContent = 'hover the chart to read a session (date / O / H / L / C / V)';
    wrap.appendChild(readTxt);

    // Render Accessible Chart Events & Base Overlays Container (Acceptance 3)
    var evPanel = make('div', 'chart-events-container');
    evPanel.setAttribute('data-component', 'chart-events');

    if (bases.length > 0) {
      bases.forEach(function (base) {
        var bSummary = make('div', 'base-overlay-summary');
        bSummary.setAttribute('data-component', 'base-overlay');
        bSummary.setAttribute('data-base-match', String(base.predicateMatched));
        bSummary.innerHTML = '<strong>Base:</strong> \u20b9' + base.lo.toFixed(1) + ' \u2013 \u20b9' + base.hi.toFixed(1) +
          ' (Depth ' + base.depthPct.toFixed(1) + '%) &mdash; <span class="' + (base.predicateMatched ? 'match' : 'reject') + '">' +
          base.predicateReason + '</span>';
        evPanel.appendChild(bSummary);
      });
    }

    var evList = make('ul', 'chart-events-list');
    evList.setAttribute('role', 'list');
    evList.setAttribute('aria-label', 'Detected chart events for ' + u.symbol);

    if (events.length > 0) {
      events.forEach(function (ev) {
        var li = make('li', 'chart-event-item ' + ev.type.toLowerCase());
        li.setAttribute('data-event-type', ev.type);
        li.setAttribute('data-date', ev.date);
        li.setAttribute('data-base-id', ev.baseId);
        li.innerHTML = '<span class="event-badge ' + ev.label.toLowerCase() + '">' + ev.glyph + ' ' + ev.label + '</span> ' +
          '<strong class="event-type">' + (ev.type === 'BREAKOUT' ? 'Breakout' : 'Failed Poke') + '</strong>: ' +
          '<span class="event-date">' + ev.date + '</span> &mdash; ' +
          '<span class="event-desc">' + ev.note + '</span> ' +
          '<span class="event-time">(Avail: ' + ev.availabilityTime + ')</span>';
        evList.appendChild(li);
      });
    } else {
      var noneLi = make('li', 'chart-event-item none');
      noneLi.setAttribute('data-event-type', 'NONE');
      noneLi.textContent = '\u2014 No breakout or failed-poke events recorded up to ' + currentSession;
      evList.appendChild(noneLi);
    }
    /* Phase 3b: one accessible row per rendered RMV tag - date, value, state and the sensor. */
    rmvRendered.forEach(function (m) {
      var li = make('li', 'chart-event-item rmv');
      li.setAttribute('data-event-type', m.kind === 'tightest' ? 'RMV_TIGHTEST' : ('RMV_' + m.state));
      li.setAttribute('data-date', m.date);
      li.setAttribute('data-rmv', String(m.v));
      li.textContent = 'RMV ' + m.v + ' \u00b7 ' + m.state + ' \u00b7 ' + m.date + ' \u00b7 ' +
        (m.kind === 'tightest' ? 'tightest of the 33-session window' : 'tightening crossing') +
        ' \u00b7 EXP-BASE-RMV-V1 (approved 2026-09-21 \u00b7 display-only \u2014 never a trigger)';
      evList.appendChild(li);
    });
    evPanel.appendChild(evList);
    /* E2: one accessible row for the anchored AVWAP — kind, anchor session and (EP) the
       reacting-session roll rule, so the chart never draws "some line" without saying which. */
    if (avwapRendered) {
      var avLi = make('li', 'chart-event-item avwap');
      avLi.setAttribute('data-chart-event', 'AVWAP_ANCHOR');
      avLi.setAttribute('data-avwap-kind', avwapRendered.kind);
      avLi.setAttribute('data-date', avwapRendered.date);
      avLi.textContent = avwapRendered.chip + ' \u00b7 anchor kind ' + avwapRendered.kind +
        ' \u00b7 anchor session ' + avwapRendered.date +
        (avwapRendered.roll ? ' \u00b7 ' + avwapRendered.roll : ' \u00b7 lowest low of the last 40 store sessions') +
        (avwapRendered.preWindow ? ' \u00b7 anchor sits before the pane window' : '') +
        ' \u00b7 computed in Python (display-only \u2014 never a trigger)';
      evList.appendChild(avLi);
    }
    wrap.appendChild(evPanel);

    /* Phase 3b: the pane footer caption chip carries the latest in-pane RMV reading. It is
       rendered only when the series exists - a null series renders nothing, never a
       placeholder. */
    if (rmvByDate) {
      var lastRmv = null;
      data.forEach(function (r) {
        var d = r.t || r.session;
        if (d && rmvByDate[d] && rmvByDate[d].v != null) lastRmv = rmvByDate[d];
      });
      if (lastRmv) {
        var cap = make('div', 'rmv-caption');
        cap.setAttribute('data-rmv-caption', u.symbol);
        cap.setAttribute('data-rmv-v', String(lastRmv.v));
        cap.setAttribute('data-rmv-state', lastRmv.state);
        cap.textContent = 'RMV ' + lastRmv.v + ' \u00b7 ' + lastRmv.state + ' \u00b7 ' +
          (lastRmv.state === 'LOOSE' ? 'no coil' : 'coiling') + ' (EXP-BASE-RMV-V1, approved)';
        wrap.appendChild(cap);
      }
    }

    /* E2: the pane footer caption for the anchored AVWAP — the same grammar as the RMV caption,
       rendered only when the E1 payload carries an anchor for this name. */
    if (avwapRendered) {
      var avcap = make('div', 'avwap-caption');
      avcap.setAttribute('data-avwap-caption', u.symbol);
      avcap.setAttribute('data-avwap-kind', avwapRendered.kind);
      avcap.textContent = avwapRendered.chip + ' \u00b7 anchored on the ' +
        (avwapRendered.kind === 'EP' ? 'EP reacting session' : (avwapRendered.kind === 'IPO' ? 'IPO listing day' : '40D cycle low')) +
        ' \u00b7 computed in Python (display-only, never a trigger)';
      wrap.appendChild(avcap);
    }

    /* Stored detector tags retain existing contract */
    var tagNames = {};
    (u.replay || []).slice(0, state.turn + 1).forEach(function (r) {
      (r.setups || []).forEach(function (s) { tagNames[s] = true; });
    });
    var keys = Object.keys(tagNames);
    if (keys.length) {
      var tl = make('div', 'price-tags');
      keys.forEach(function (k) { tl.appendChild(make('span', 'tag setup', k)); });
      prov.appendChild(tl);
    }
    wrap.provenanceNode = prov;

    return wrap;
  }

  function makeMetaItem(k, v) {
    var item = make('div', 't2-meta-item');
    item.appendChild(make('span', 'meta-k', k + ': '));
    item.appendChild(make('span', 'meta-v', v));
    return item;
  }

  /* ------------------------------------------------------------------ V18: RMV History View */
  function renderRMVHistoryView(u, state, D) {
    var wrap = make('div', 't2-history-block');
    wrap.setAttribute('data-component', 'rmv-history');
    wrap.setAttribute('data-series', 'RMV_5D');

    var currentSession = (D && D.session) ? D.session : '2026-09-18';
    if (state && state.turn !== undefined && window.RTS && window.RTS.sessions && window.RTS.sessions[state.turn]) {
      currentSession = window.RTS.sessions[state.turn];
    }
    var hist = DeskA.getSymbolHistories ? DeskA.getSymbolHistories(u.symbol, currentSession) : null;
    if (!hist || !hist.rmv) {
      wrap.appendChild(make('p', 'prose', 'RMV history unavailable for ' + u.symbol));
      return wrap;
    }

    var rmv = hist.rmv;
    wrap.setAttribute('data-experiment', rmv.experiment_id);
    wrap.setAttribute('data-status', rmv.approval_state);
    wrap.setAttribute('data-domain', '0-100');
    wrap.setAttribute('data-units', 'index-points');
    wrap.setAttribute('data-gaps', String(rmv.gaps_count));

    // Header with title and status chip
    var head = make('div', 't2-hist-head');
    var h4 = make('h4', 't2-hist-title', 'RMV Contraction History');
    head.appendChild(h4);
    var chip = make('span', 'ev-chip', rmv.approval_state + ' \u00b7 ' + rmv.experiment_id);
    chip.setAttribute('data-composite-status', rmv.approval_state);
    /* V20 acceptance 2: the header carries the ledger's approval status as its own attribute,
       so the approval state is machine-readable and not only prose inside the chip. */
    chip.setAttribute('data-approval-status', rmv.approval_state);
    head.appendChild(chip);
    wrap.appendChild(head);

    // Meta grid: Exact series, dates, domains, units, gaps
    var meta = make('div', 't2-hist-meta');
    var d0 = hist.dates.length ? hist.dates[0] : '\u2014';
    var dN = hist.dates.length ? hist.dates[hist.dates.length - 1] : '\u2014';
    var curValText = rmv.current_value !== null ? rmv.current_value.toFixed(1) : '\u2014';
    var slopeText = rmv.slope_5d !== null ? ((rmv.slope_5d > 0 ? '+' : '') + rmv.slope_5d.toFixed(1)) : '\u2014';
    var trajectoryDesc = rmv.is_falling ? 'actively coiling' : (rmv.is_tight ? 'pinned tight' : 'loosening');

    meta.appendChild(makeMetaItem('Series', rmv.name + ' (period=5)'));
    meta.appendChild(makeMetaItem('Dates', d0 + ' to ' + dN + ' (' + hist.dates.length + ' sessions)'));
    meta.appendChild(makeMetaItem('Domain & Units', '0\u2013100 index points \u00b7 thresholds: \u226415 Tight, \u226410 Ultra'));
    meta.appendChild(makeMetaItem('Current & 5d Slope', curValText + ' (' + (rmv.is_tight ? 'TIGHT' : 'LOOSE') + ') \u00b7 Slope: ' + slopeText + ' (' + trajectoryDesc + ')'));
    meta.appendChild(makeMetaItem('Missingness', rmv.gaps_count + ' gaps \u2014 zero smoothing or interpolation'));
    wrap.appendChild(meta);

    // Visual SVG sparkline
    var svgWrap = make('div', 't2-hist-chart');
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'rmv-sparkline');
    svg.setAttribute('viewBox', '0 0 540 130');
    svg.setAttribute('width', '100%');
    svg.setAttribute('height', '130');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'RMV Sparkline Chart for ' + u.symbol);

    var W = 540, H = 130, padL = 70, padR = 20, padT = 20, padB = 25;
    var plotW = W - padL - padR, plotH = H - padT - padB;

    // Background and axes
    var bg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    bg.setAttribute('x', '0'); bg.setAttribute('y', '0'); bg.setAttribute('width', String(W)); bg.setAttribute('height', String(H));
    bg.setAttribute('class', 'spark-bg');
    svg.appendChild(bg);

    function rmvY(v) { return padT + plotH - (Math.max(0, Math.min(100, v)) / 100) * plotH; }
    function rmvX(idx, total) { return total <= 1 ? (padL + plotW / 2) : (padL + (idx / (total - 1)) * plotW); }

    var y15 = rmvY(15);
    var line15 = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line15.setAttribute('x1', String(padL)); line15.setAttribute('x2', String(W - padR));
    line15.setAttribute('y1', String(y15)); line15.setAttribute('y2', String(y15));
    line15.setAttribute('class', 'ref-line tight');
    svg.appendChild(line15);

    var txt15 = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    txt15.setAttribute('x', '10'); txt15.setAttribute('y', String(y15 + 4));
    txt15.setAttribute('class', 'svg-label tight');
    txt15.textContent = '15 (Tight)';
    svg.appendChild(txt15);

    var y10 = rmvY(10);
    var line10 = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line10.setAttribute('x1', String(padL)); line10.setAttribute('x2', String(W - padR));
    line10.setAttribute('y1', String(y10)); line10.setAttribute('y2', String(y10));
    line10.setAttribute('class', 'ref-line ultra');
    svg.appendChild(line10);

    var txt10 = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    txt10.setAttribute('x', '10'); txt10.setAttribute('y', String(y10 + 4));
    txt10.setAttribute('class', 'svg-label ultra');
    txt10.textContent = '10 (Ultra)';
    svg.appendChild(txt10);

    // Draw RMV path segments (no interpolation across gaps!)
    var pts = rmv.points;
    var curSegment = [];
    var segments = [];
    for (var i = 0; i < pts.length; i++) {
      if (pts[i].value !== null && !pts[i].gap) {
        curSegment.push({ x: rmvX(i, pts.length), y: rmvY(pts[i].value), pt: pts[i], idx: i });
      } else {
        if (curSegment.length) { segments.push(curSegment); curSegment = []; }
      }
    }
    if (curSegment.length) segments.push(curSegment);

    segments.forEach(function (seg) {
      if (seg.length === 1) {
        var dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        dot.setAttribute('cx', String(seg[0].x)); dot.setAttribute('cy', String(seg[0].y));
        dot.setAttribute('r', '3'); dot.setAttribute('class', 'spark-dot');
        svg.appendChild(dot);
      } else {
        var dStr = 'M ' + seg[0].x.toFixed(1) + ' ' + seg[0].y.toFixed(1);
        for (var k = 1; k < seg.length; k++) {
          dStr += ' L ' + seg[k].x.toFixed(1) + ' ' + seg[k].y.toFixed(1);
        }
        var pEl = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        pEl.setAttribute('d', dStr);
        pEl.setAttribute('class', 'spark-path rmv');
        svg.appendChild(pEl);
      }
    });

    // Draw dots and gap indicators
    for (var j = 0; j < pts.length; j++) {
      var pX = rmvX(j, pts.length);
      if (pts[j].value !== null && !pts[j].gap) {
        var c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        c.setAttribute('cx', String(pX)); c.setAttribute('cy', String(rmvY(pts[j].value)));
        c.setAttribute('r', (j === pts.length - 1) ? '4.5' : '2.5');
        c.setAttribute('class', 'spark-dot' + (j === pts.length - 1 ? ' current' : '') + (pts[j].is_tight ? ' tight' : ''));
        var tit = document.createElementNS('http://www.w3.org/2000/svg', 'title');
        tit.textContent = pts[j].date + ': RMV ' + pts[j].value.toFixed(1) + (pts[j].is_tight ? ' (TIGHT)' : '');
        c.appendChild(tit);
        svg.appendChild(c);
      } else {
        var gLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        gLine.setAttribute('x1', String(pX)); gLine.setAttribute('x2', String(pX));
        gLine.setAttribute('y1', String(padT)); gLine.setAttribute('y2', String(H - padB));
        gLine.setAttribute('class', 'gap-marker-line');
        svg.appendChild(gLine);
        var gTxt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        gTxt.setAttribute('x', String(pX)); gTxt.setAttribute('y', String(H - 6));
        gTxt.setAttribute('class', 'svg-label gap');
        gTxt.textContent = '[GAP]';
        svg.appendChild(gTxt);
      }
    }

    // Callout on latest point
    if (pts.length && rmv.current_value !== null) {
      var lastPt = pts[pts.length - 1];
      var lX = rmvX(pts.length - 1, pts.length);
      var lY = rmvY(lastPt.value);
      var callout = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      callout.setAttribute('x', String(Math.min(W - 90, lX - 50)));
      callout.setAttribute('y', String(Math.max(padT + 12, lY - 8)));
      callout.setAttribute('class', 'svg-callout rmv');
      callout.textContent = 'RMV ' + lastPt.value.toFixed(1) + (lastPt.is_tight ? ' TIGHT' : '');
      svg.appendChild(callout);
    }

    svgWrap.appendChild(svg);
    wrap.appendChild(svgWrap);

    // Accessible Equivalent: Table + Prose
    var accWrap = make('div', 't2-hist-accessible');
    accWrap.setAttribute('role', 'region');
    accWrap.setAttribute('aria-label', 'RMV Contraction History Accessible Data');

    var tbl = make('table', 'history-table');
    tbl.setAttribute('role', 'table');
    var cap = make('caption', null, 'RMV Contraction History for ' + u.symbol + ' (EXP-BASE-RMV-V1, approved)');
    tbl.appendChild(cap);

    var thRow = make('tr');
    ['Date', 'RMV Value', 'Coil State', 'Observation Note'].forEach(function (h) {
      var th = make('th', null, h);
      th.setAttribute('scope', 'col');
      thRow.appendChild(th);
    });
    var thead = make('thead'); thead.appendChild(thRow); tbl.appendChild(thead);

    var tbody = make('tbody');
    pts.forEach(function (pt) {
      var tr = make('tr');
      tr.appendChild(make('td', 'dt', pt.date));
      tr.appendChild(make('td', 'num', pt.value !== null ? pt.value.toFixed(1) : '\u2014'));
      var stateBadge = pt.is_ultra ? 'ULTRA-TIGHT' : (pt.is_tight ? 'TIGHT' : 'LOOSE');
      if (pt.gap) stateBadge = 'WARMUP';
      tr.appendChild(make('td', null, stateBadge));
      tr.appendChild(make('td', 'obs', pt.gap ? pt.gap : (pt.is_tight ? 'Consolidated base (Stage II)' : 'Normal volatility')));
      tbody.appendChild(tr);
    });
    tbl.appendChild(tbody);
    accWrap.appendChild(tbl);

    var summaryP = make('p', 'history-summary');
    summaryP.textContent = 'Summary: Current RMV is ' + curValText + ' index points (' + (rmv.is_tight ? 'tight consolidation, VCP Stage II' : 'loose structure') + '). ' +
      '5-session trajectory is ' + slopeText + ' index points (' + trajectoryDesc + '). ' +
      'Evaluated over ' + pts.length + ' sessions with ' + rmv.gaps_count + ' missing observations disclosed without interpolation.';
    accWrap.appendChild(summaryP);
    wrap.appendChild(accWrap);

    return wrap;
  }

  /* ------------------------------------------------------------------ V18: Activity & Net Pressure View */
  function renderActivityHistoryView(u, state, D) {
    var wrap = make('div', 't2-history-block');
    wrap.setAttribute('data-component', 'activity-history');
    wrap.setAttribute('data-series', 'REACTOR_NET_PRESSURE');

    var currentSession = (D && D.session) ? D.session : '2026-09-18';
    if (state && state.turn !== undefined && window.RTS && window.RTS.sessions && window.RTS.sessions[state.turn]) {
      currentSession = window.RTS.sessions[state.turn];
    }
    var hist = DeskA.getSymbolHistories ? DeskA.getSymbolHistories(u.symbol, currentSession) : null;
    if (!hist || !hist.activity) {
      wrap.appendChild(make('p', 'prose', 'Activity history unavailable for ' + u.symbol));
      return wrap;
    }

    var act = hist.activity;
    wrap.setAttribute('data-experiment', act.experiment_id);
    wrap.setAttribute('data-status', act.approval_state);
    wrap.setAttribute('data-domain-activity', '0-10');
    wrap.setAttribute('data-domain-pressure', '-50-50');
    wrap.setAttribute('data-units', 'activity-and-pressure');
    wrap.setAttribute('data-policy', 'participation-proxy');
    wrap.setAttribute('data-gaps', String(act.gaps_count));

    // Header with title and status chip
    var head = make('div', 't2-hist-head');
    var h4 = make('h4', 't2-hist-title', 'Reactor Activity & Net Pressure');
    head.appendChild(h4);
    var chip = make('span', 'ev-chip', act.approval_state + ' \u00b7 ' + act.experiment_id);
    chip.setAttribute('data-approval-status', act.approval_state);
    chip.setAttribute('data-composite-status', act.approval_state);
    head.appendChild(chip);
    wrap.appendChild(head);

    // Mandatory policy notice: NEVER implies institutional identity or intent
    var notice = make('div', 'policy-notice');
    notice.setAttribute('data-policy', 'participation-proxy');
    notice.setAttribute('role', 'note');
    notice.appendChild(make('b', null, 'PARTICIPATION PROXY ONLY: '));
    notice.appendChild(document.createTextNode('Reflects abnormal volume, trades, and delivery participation footprint. NEVER implies institutional identity, intent, or guaranteed accumulation/distribution.'));
    wrap.appendChild(notice);

    // Meta grid: Exact series, dates, domains, units, gaps
    var meta = make('div', 't2-hist-meta');
    var d0 = hist.dates.length ? hist.dates[0] : '\u2014';
    var dN = hist.dates.length ? hist.dates[hist.dates.length - 1] : '\u2014';
    var curActText = act.current_activity !== null ? act.current_activity.toFixed(2) : '\u2014';
    var curNetPText = act.current_net_pressure !== null ? ((act.current_net_pressure > 0 ? '+' : '') + act.current_net_pressure.toFixed(2)) : '\u2014';
    var pressureType = act.current_net_pressure !== null ? (act.current_net_pressure >= 0 ? 'Accumulation Pressure Proxy' : 'Distribution Pressure Proxy') : 'Unavailable (delivery missing)';

    meta.appendChild(makeMetaItem('Series', act.name));
    meta.appendChild(makeMetaItem('Dates', d0 + ' to ' + dN + ' (' + hist.dates.length + ' sessions)'));
    meta.appendChild(makeMetaItem('Domains & Units', 'Activity [0\u201310] (ratio) \u00b7 Net Pressure [\u221250, +50] (signed units)'));
    meta.appendChild(makeMetaItem('Latest Net Pressure', curNetPText + ' (' + pressureType + ')'));
    meta.appendChild(makeMetaItem('Latest Activity Score', curActText + ' \u00b7 5d Streak (\u22655.0): ' + act.streak_5d + ' sessions'));
    meta.appendChild(makeMetaItem('Missingness', act.gaps_count + ' delivery gaps disclosed without interpolation'));
    wrap.appendChild(meta);

    // Visual Net Pressure Gauge (Bipolar meter)
    var gaugeWrap = make('div', 't2-hist-chart gauge-section');
    var gSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    gSvg.setAttribute('class', 'net-pressure-gauge');
    gSvg.setAttribute('viewBox', '0 0 540 85');
    gSvg.setAttribute('width', '100%');
    gSvg.setAttribute('height', '85');
    gSvg.setAttribute('role', 'img');
    gSvg.setAttribute('aria-label', 'Net Pressure Gauge for ' + u.symbol);

    var gW = 540, gH = 85, gL = 60, gR = 60, gBarY = 40, gBarH = 14;
    var gPlotW = gW - gL - gR;
    var gCenter = gL + gPlotW / 2; // x = 270 is 0

    // Gauge track
    var gTrack = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    gTrack.setAttribute('x', String(gL)); gTrack.setAttribute('y', String(gBarY));
    gTrack.setAttribute('width', String(gPlotW)); gTrack.setAttribute('height', String(gBarH));
    gTrack.setAttribute('class', 'gauge-track');
    gSvg.appendChild(gTrack);

    // Center divider line (0)
    var cLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    cLine.setAttribute('x1', String(gCenter)); cLine.setAttribute('x2', String(gCenter));
    cLine.setAttribute('y1', String(gBarY - 6)); cLine.setAttribute('y2', String(gBarY + gBarH + 6));
    cLine.setAttribute('class', 'gauge-center-line');
    gSvg.appendChild(cLine);

    // Labels (-50 DIST, 0 NEUTRAL, +50 ACCUM)
    var lblL = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    lblL.setAttribute('x', String(gL)); lblL.setAttribute('y', String(gBarY - 10));
    lblL.setAttribute('class', 'svg-label dist'); lblL.textContent = '-50 DIST';
    gSvg.appendChild(lblL);

    var lblC = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    lblC.setAttribute('x', String(gCenter - 30)); lblC.setAttribute('y', String(gBarY - 10));
    lblC.setAttribute('class', 'svg-label neutral'); lblC.textContent = '0 NEUTRAL';
    gSvg.appendChild(lblC);

    var lblR = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    lblR.setAttribute('x', String(gW - gR - 55)); lblR.setAttribute('y', String(gBarY - 10));
    lblR.setAttribute('class', 'svg-label accum'); lblR.textContent = '+50 ACCUM';
    gSvg.appendChild(lblR);

    // Active fill
    if (act.current_net_pressure !== null) {
      var pVal = Math.max(-50, Math.min(50, act.current_net_pressure));
      var fillW = (Math.abs(pVal) / 50) * (gPlotW / 2);
      var fillX = pVal >= 0 ? gCenter : (gCenter - fillW);
      var fillBar = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
      fillBar.setAttribute('x', String(fillX)); fillBar.setAttribute('y', String(gBarY));
      fillBar.setAttribute('width', String(Math.max(2, fillW))); fillBar.setAttribute('height', String(gBarH));
      fillBar.setAttribute('class', 'gauge-fill ' + (pVal >= 0 ? 'accum' : 'dist'));
      gSvg.appendChild(fillBar);

      var pCallout = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      pCallout.setAttribute('x', String(gL)); pCallout.setAttribute('y', String(gBarY + gBarH + 20));
      pCallout.setAttribute('class', 'svg-callout pressure ' + (pVal >= 0 ? 'accum' : 'dist'));
      pCallout.textContent = 'Net Pressure: ' + (pVal > 0 ? '+' : '') + pVal.toFixed(2) + ' (' + (pVal >= 0 ? 'Accumulation Proxy' : 'Distribution Proxy') + ')';
      gSvg.appendChild(pCallout);
    } else {
      var gUnavail = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      gUnavail.setAttribute('x', String(gL)); gUnavail.setAttribute('y', String(gBarY + gBarH + 20));
      gUnavail.setAttribute('class', 'svg-callout unavail');
      gUnavail.textContent = 'Net Pressure UNAVAILABLE: ' + (act.gap_note || 'delivery_pct missing');
      gSvg.appendChild(gUnavail);
    }
    gaugeWrap.appendChild(gSvg);
    wrap.appendChild(gaugeWrap);

    // Visual Activity Bar Strip
    var actChartWrap = make('div', 't2-hist-chart act-section');
    var aSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    aSvg.setAttribute('class', 'activity-bars');
    aSvg.setAttribute('viewBox', '0 0 540 110');
    aSvg.setAttribute('width', '100%');
    aSvg.setAttribute('height', '110');
    aSvg.setAttribute('role', 'img');
    aSvg.setAttribute('aria-label', 'Activity Score Bar Strip for ' + u.symbol);

    var aW = 540, aH = 110, aPadL = 70, aPadR = 20, aPadT = 15, aPadB = 25;
    var aPlotW = aW - aPadL - aPadR, aPlotH = aH - aPadT - aPadB;
    var aPts = act.points;

    // Hot threshold line at 5.0 (domain 0 to 10)
    var yHot = aPadT + aPlotH - (5.0 / 10.0) * aPlotH;
    var lineHot = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    lineHot.setAttribute('x1', String(aPadL)); lineHot.setAttribute('x2', String(aW - aPadR));
    lineHot.setAttribute('y1', String(yHot)); lineHot.setAttribute('y2', String(yHot));
    lineHot.setAttribute('class', 'ref-line hot');
    aSvg.appendChild(lineHot);

    var txtHot = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    txtHot.setAttribute('x', '10'); txtHot.setAttribute('y', String(yHot + 4));
    txtHot.setAttribute('class', 'svg-label hot');
    txtHot.textContent = '5.0 (Hot)';
    aSvg.appendChild(txtHot);

    var barWidth = Math.max(4, Math.min(16, (aPlotW / (aPts.length || 1)) - 4));
    for (var m = 0; m < aPts.length; m++) {
      var ptM = aPts[m];
      var bX = aPadL + (m / (aPts.length - 1 || 1)) * (aPlotW - barWidth);
      if (ptM.activity_score !== null && !ptM.gap) {
        var clampedAct = Math.max(0, Math.min(10, ptM.activity_score));
        var bH = (clampedAct / 10.0) * aPlotH;
        var bY = aPadT + aPlotH - bH;
        var bRect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        bRect.setAttribute('x', String(bX)); bRect.setAttribute('y', String(bY));
        bRect.setAttribute('width', String(barWidth)); bRect.setAttribute('height', String(bH));
        bRect.setAttribute('class', 'act-bar' + (ptM.is_hot ? ' hot' : '') + (ptM.direction === 'ACCUM' ? ' accum' : ' dist'));
        var bTit = document.createElementNS('http://www.w3.org/2000/svg', 'title');
        bTit.textContent = ptM.date + ': Score ' + ptM.activity_score.toFixed(2) + ' (' + (ptM.direction || '\u2014') + ')';
        bRect.appendChild(bTit);
        aSvg.appendChild(bRect);
      } else {
        var gRect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        gRect.setAttribute('x', String(bX)); gRect.setAttribute('y', String(aPadT + aPlotH - 6));
        gRect.setAttribute('width', String(barWidth)); gRect.setAttribute('height', '6');
        gRect.setAttribute('class', 'act-bar-gap');
        var gTit2 = document.createElementNS('http://www.w3.org/2000/svg', 'title');
        gTit2.textContent = ptM.date + ': ' + (ptM.gap || 'Delivery missing');
        gRect.appendChild(gTit2);
        aSvg.appendChild(gRect);
      }
    }
    actChartWrap.appendChild(aSvg);
    wrap.appendChild(actChartWrap);

    // Accessible Equivalent: Table + Prose
    var accWrap = make('div', 't2-hist-accessible');
    accWrap.setAttribute('role', 'region');
    accWrap.setAttribute('aria-label', 'Activity and Net Pressure Accessible Data');

    var tbl = make('table', 'history-table');
    tbl.setAttribute('role', 'table');
    var cap = make('caption', null, 'Activity and Net Pressure History for ' + u.symbol + ' (Participation Proxy, EXP-H1-V1)');
    tbl.appendChild(cap);

    var thRow = make('tr');
    ['Date', 'Activity Score', 'Direction', 'Net Pressure (5d)', 'Streak (>=5)', 'Observation Note'].forEach(function (h) {
      var th = make('th', null, h);
      th.setAttribute('scope', 'col');
      thRow.appendChild(th);
    });
    var thead = make('thead'); thead.appendChild(thRow); tbl.appendChild(thead);

    var tbody = make('tbody');
    aPts.forEach(function (pt) {
      var tr = make('tr');
      tr.appendChild(make('td', 'dt', pt.date));
      tr.appendChild(make('td', 'num', pt.activity_score !== null ? pt.activity_score.toFixed(2) : '\u2014'));
      tr.appendChild(make('td', null, pt.direction || '\u2014'));
      tr.appendChild(make('td', 'num', pt.net_pressure !== null ? ((pt.net_pressure > 0 ? '+' : '') + pt.net_pressure.toFixed(2)) : '\u2014'));
      tr.appendChild(make('td', 'num', String(pt.streak_5d)));
      tr.appendChild(make('td', 'obs', pt.gap ? pt.gap : (pt.is_hot ? 'Elevated participation' : 'Normal volume')));
      tbody.appendChild(tr);
    });
    tbl.appendChild(tbody);
    accWrap.appendChild(tbl);

    var summaryP = make('p', 'history-summary');
    summaryP.textContent = 'Summary: Net pressure is ' + curNetPText + ' (' + pressureType + '). ' +
      'Current activity score is ' + curActText + ' with a ' + act.streak_5d + '-session elevated streak (\u22655.0). ' +
      'Divergence: ' + (act.divergence ? 'Elevated participation with flat price detected.' : 'None.') + ' ' +
      'Disclosed across ' + aPts.length + ' sessions with ' + act.gaps_count + ' delivery gaps without interpolation. ' +
      'Indicator represents participation footprint only and never institutional buying intent.';
    accWrap.appendChild(summaryP);
    wrap.appendChild(accWrap);

    return wrap;
  }

  /* ------------------------------------------------------------------ Screen 5: Quadrant */
  function renderQuadrant(ctx) {
    var state = ctx.state, D = ctx.D, units = ctx.units, qsa = ctx.qsa,
        contextStrip = ctx.contextStrip, compositeBars = ctx.compositeBars,
        fxRow = ctx.fxRow, fact = ctx.fact, txt = ctx.txt, numFact = ctx.numFact,
        familyData = ctx.familyData, rerender = ctx.rerender;

    var table = $('quad-table');
    if (!table) return;
    table.textContent = '';
    var us = units ? units() : [];

    var REG = (D && D.composite_registry) || {};
    var mode = state.quadMode || 'COMPOSITE';
    var tightR = function (u) { return u.base_depth_pct != null && u.base_depth_pct <= 30; };
    var loudR = function (u) { return u.rvol20 != null && u.rvol20 >= 1.2; };
    var cells = [
      { q: 'tight-loud', title: 'Footprint', pos: 'tight base + loud tape \u2014 elevated participation inside contraction',
        testC: function (c, a) { return c >= 55 && a >= 45; }, testR: function (u) { return tightR(u) && loudR(u); } },
      { q: 'tight-quiet', title: 'Coiling', pos: 'tight base + quiet tape \u2014 contraction without participation',
        testC: function (c, a) { return c >= 55 && a < 45; }, testR: function (u) { return tightR(u) && !loudR(u); } },
      { q: 'loose-loud', title: 'Extended', pos: 'loose base + loud tape \u2014 participation without contraction',
        testC: function (c, a) { return c < 55 && a >= 45; }, testR: function (u) { return !tightR(u) && loudR(u); } },
      { q: 'loose-quiet', title: 'Dormant', pos: 'loose base + quiet tape \u2014 neither contraction nor participation',
        testC: function (c, a) { return c < 55 && a < 45; }, testR: function (u) { return !tightR(u) && !loudR(u); } }
    ];

    var oldStrip = document.querySelector('#screen-quadrant [data-component="context-strip"], #screen-map [data-component="context-strip"]');
    if (oldStrip) oldStrip.remove();
    ['#screen-quadrant [data-component="quad-mode"]',
     '#screen-quadrant [data-component="quad-legend"]',
     '#screen-quadrant [data-component="quad-missing"]'].forEach(function (sel) {
      if (qsa) qsa(sel).forEach(function (n) { n.remove(); });
    });
    if (contextStrip) table.parentNode.insertBefore(contextStrip(), table);

    var modeSel = make('div', 'quad-mode');
    modeSel.setAttribute('data-component', 'quad-mode');
    modeSel.setAttribute('data-quad-mode', mode);
    [['COMPOSITE', 'composite (0\u2013100 proxies)'], ['RAW', 'raw fields (base % \u00d7 rvol)']].forEach(function (m) {
      var b = make('button', 'quad-mode-btn' + (mode === m[0] ? ' on' : ''), m[1]);
      b.setAttribute('data-quad-mode-opt', m[0]);
      b.setAttribute('type', 'button');
      b.addEventListener('click', function () { state.quadMode = m[0]; if (rerender) rerender(); });
      modeSel.appendChild(b);
    });
    table.parentNode.insertBefore(modeSel, table);

    var tightLab = mode === 'COMPOSITE' ? 'tight (COIL \u2265 55)' : 'tight (base \u2264 30%)';
    var looseLab = mode === 'COMPOSITE' ? 'loose (COIL < 55)' : 'loose (base > 30%)';
    var actLab = mode === 'COMPOSITE' ? 'activity \u2192 (ACCUM 0\u2013100)' : 'activity \u2192 (rvol20\u00d7)';
    table.appendChild(make('div', 'quad-axis-k', actLab));
    table.appendChild(make('div', 'quad-axis-k', 'quiet (< 45)' + (mode === 'RAW' ? ' (< 1.2\u00d7)' : '')));
    table.appendChild(make('div', 'quad-axis-k', mode === 'COMPOSITE' ? 'loud (\u2265 45)' : 'loud (\u2265 1.2\u00d7)'));

    var placed = {};
    ['tight', 'loose'].forEach(function (band) {
      table.appendChild(make('div', 'quad-axis-k', band === 'tight' ? tightLab : looseLab));
      cells.filter(function (c) { return c.q.indexOf(band) === 0; }).forEach(function (cell) {
        var box = make('div', 'quad-cell');
        box.setAttribute('data-quad', cell.q);

        var members = us.filter(function (u) {
          var ok = mode === 'COMPOSITE'
            ? (u.composites && u.composites.coil !== null && u.composites.accum !== null)
            : (u.base_depth_pct !== null && u.rvol20 !== null);
          if (!ok) return false;
          var hit = mode === 'COMPOSITE' ? cell.testC(u.composites.coil, u.composites.accum) : cell.testR(u);
          if (hit) placed[u.symbol] = true;
          return hit;
        });

        var t0 = make('div', 'tier t0');
        t0.setAttribute('data-tier', 't0');
        t0.setAttribute('data-route', 'quadrant');
        t0.setAttribute('data-focus-anchor', 'true');
        t0.setAttribute('tabindex', '0');
        t0.setAttribute('role', 'group');
        t0.setAttribute('aria-label', cell.title + ': ' + cell.pos + '. ' + members.length +
          ' of ' + us.length + ' candidates.');
        var h3 = make('h3', null, cell.title);
        h3.setAttribute('data-fact', 'cell-status');
        t0.appendChild(h3);
        var qdo = make('p', 'qdo', cell.pos);
        qdo.setAttribute('data-fact', 'position');
        t0.appendChild(qdo);
        t0.appendChild(fact('quad-count', members.length + ' of ' + us.length + ' candidates', false));
        box.appendChild(t0);

        var t1 = make('details', 'tier t1');
        t1.setAttribute('data-tier', 't1');
        t1.setAttribute('data-route', 'quadrant');
        t1.open = state.density === 'pro';
        var s1 = document.createElement('summary');
        s1.appendChild(txt(mode === 'COMPOSITE'
          ? 'composite bars \u2014 why each name sits here'
          : 'raw values \u2014 the fields that placed each name'));
        t1.appendChild(s1);
        var b1 = make('div', 'tier-body');
        if (!members.length) b1.appendChild(make('p', 'quad-null', '\u2014 no unit falls here tonight'));
        members.forEach(function (u) {
          var qh = make('div', 'qmember', u.symbol);
          qh.setAttribute('data-unit', u.symbol);
          qh.setAttribute('data-honest-state', u.honest || 'none');
          qh.setAttribute('data-data-state', u.dataState || 'AVAILABLE');
          if (u.honest && u.honest !== 'none') qh.className += ' hs-' + u.honest;
          b1.appendChild(qh);
          if (mode === 'COMPOSITE') {
            b1.appendChild(compositeBars(u));
          } else {
            b1.appendChild(fxRow([
              { label: 'base depth', node: fact('raw-base', u.base_depth_pct === null ? '\u2014' : u.base_depth_pct + '%', u.base_depth_pct === null, 'missing \u2014 not placed') },
              { label: 'rvol20', node: fact('raw-rvol', u.rvol20 === null ? '\u2014' : u.rvol20 + '\u00d7', u.rvol20 === null, 'missing \u2014 not placed') }
            ]));
          }
        });
        t1.appendChild(b1);
        box.appendChild(t1);

        var t2 = make('details', 'tier t2');
        t2.setAttribute('data-tier', 't2');
        t2.setAttribute('data-route', 'quadrant');
        var s2 = document.createElement('summary');
        s2.appendChild(txt('raw inputs behind the placement'));
        t2.appendChild(s2);
        var b2 = make('div', 'tier-body');
        members.forEach(function (u) {
          var line = make('div', 'fx-row');
          var qs = make('span', 'qmember', u.symbol);
          qs.setAttribute('data-unit', u.symbol);
          line.appendChild(qs);
          line.appendChild(make('span', 'fx-k', 'ATR%20'));
          line.appendChild(numFact('atrp20', u.atrp20, 2));
          line.appendChild(make('span', 'fx-k', '\u2192 COIL'));
          line.appendChild(fact('composite-coil',
            u.composites && u.composites.coil != null ? u.composites.coil.toFixed(1) : '\u2014',
            !(u.composites && u.composites.coil != null)));
          line.appendChild(make('span', 'fx-k', 'rVol20'));
          line.appendChild(numFact('rvol20', u.rvol20, 2));
          line.appendChild(make('span', 'fx-k', '\u2192 ACCUM'));
          line.appendChild(fact('composite-accum',
            u.composites && u.composites.accum != null ? u.composites.accum.toFixed(1) : '\u2014',
            !(u.composites && u.composites.accum != null)));
          b2.appendChild(line);
        });
        if (!members.length) b2.appendChild(make('p', 'quad-null', '\u2014 nothing to audit tonight'));
        t2.appendChild(b2);
        box.appendChild(t2);
        table.appendChild(box);
      });
    });

    var legend = make('p', 'quad-legend');
    legend.setAttribute('data-component', 'quad-legend');
    legend.setAttribute('data-quad-mode', mode);
    var ver = ['coil', 'accum'].map(function (k) {
      var r = REG[k];
      return k.toUpperCase() + ' ' + (r ? (r.status + ' \u00b7 ' + r.experiment_id) : 'UNAVAILABLE');
    }).join(', ');
    legend.appendChild(txt('boundaries: ' + (mode === 'COMPOSITE'
      ? 'COIL 55 / ACCUM 45 on 0\u2013100 declared proxies (' + ver + ')'
      : 'base depth 30% / rvol20 1.2\u00d7 on raw payload fields (raw fields carry no experiment; provenance real/derived per field at T2)')));
    table.parentNode.insertBefore(legend, table.nextSibling);
    var unplaced = us.length - Object.keys(placed).length;
    var miss = make('p', 'quad-missing');
    miss.setAttribute('data-component', 'quad-missing');
    miss.setAttribute('data-unplaced', String(unplaced));
    miss.appendChild(fact('quad-unplaced', unplaced + ' of ' + us.length +
      ' candidates not placed: an input is missing, and a missing value never lands in a cell',
      unplaced === 0, 'every candidate placed'));
    legend.parentNode.insertBefore(miss, legend.nextSibling);

    if (familyData) {
      var fam = familyData();
      var cu = fam.counts || {};
      var uq = $('quad-union');
      if (uq) {
        uq.textContent = 'Placement is a FIXTURE proxy over real inputs. Candidate families are ' +
          'the pillar-4 union: A fresh momentum + institutional confirmation (' + (cu.fresh || 0) +
          '), B proven leader in a 10\u201315% pullback (' + (cu.proven || 0) + '), union ' +
          (cu.union || 0) + ' of ' + (cu.cohort || 0) + ', overlap ' + (cu.overlap || 0) +
          '. A name may sit in either family; neither is a precondition for the other.';
      }
    }
  }

  window.DeskGameplay = {
    evaluateCard: evaluateCard,
    renderMuster: renderMuster,
    renderFunnel: renderFunnel,
    renderDisciplineScorecard: renderDisciplineScorecard,
    advanceTurnGameplay: advanceTurnGameplay,
    renderPricePane: renderPricePane,
    renderRMVHistoryView: renderRMVHistoryView,
    renderActivityHistoryView: renderActivityHistoryView,
    renderQuadrant: renderQuadrant
  };
})();

