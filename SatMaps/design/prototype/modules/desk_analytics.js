/* SatMaps desk analytics module - V04 clause 1 (external modules, extraction 2).
   attribution-id: attr-satmaps-v04-analytics-20260920-102
   The pillar ladder aggregates and the weakest-pillar rule: pure functions over the frozen
   payload, no DOM access. Extracted verbatim from rts_game.js; territories are injected by
   the caller so the module never reaches into game state. */
(function () {
  'use strict';

  function personalPositionManagementEnabled() {
    var contracts = typeof window !== 'undefined' ? window.DeskContracts : null;
    if (!contracts && typeof require !== 'undefined') {
      try { contracts = require('./desk_contracts.js'); } catch (e) {}
    }
    return !!(contracts && contracts.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED);
  }

  function parkedFeatureUnavailable() {
    return {
      availability: 'UNAVAILABLE',
      reason: 'V91/V96 PARKED — personal-position management is disabled by default'
    };
  }

  function finiteNumber(v) {
    return typeof v === 'number' && isFinite(v);
  }

  function pillarAggregate(us, env, territories) {
    var coil = us.filter(function (u) { return u.base_depth_pct !== null && u.base_depth_pct <= 30; }).length;
    var active = us.filter(function (u) { return u.rvol20 !== null && u.rvol20 >= 1.2; }).length;
    var atPivot = us.filter(function (u) { return u.dist_pivot_pct !== null && u.dist_pivot_pct <= 1.0; }).length;
    var lead = territories.filter(function (t) { return (t.median_rs63_pp || 0) > 0; });
    var leadTop = lead.slice(0, 2).map(function (t) { return t.name; }).join(', ') || 'none';
    var n = us.length;

    return [
      { n: 1, key: 'environment', label: 'Environment', lit: env.regime !== 'BEAR',
        value: env.regime + ' \u00b7 ' + env.substate.toLowerCase(), provenance: 'real',
        note: 'breadth ' + env.breadth_above50 + '% above 50DMA \u00b7 slope ' + env.breadth_slope5,
        coverage: env.regime !== 'BEAR' ? 1 : 0, universe: 1,
        whyNotComparable: 'one global regime state, not a per-candidate count' },
      { n: 2, key: 'theme', label: 'Theme', lit: lead.length > 0,
        value: lead.length + ' of ' + territories.length + ' leading', provenance: 'derived',
        note: 'leading: ' + leadTop,
        coverage: lead.length, universe: territories.length,
        whyNotComparable: 'counted per territory, not per candidate' },
      { n: 3, key: 'base', label: 'Base', lit: coil > 0,
        value: coil + ' of ' + n + ' coiled', provenance: 'derived',
        note: 'base depth <= 30% of the base low',
        coverage: coil, universe: n },
      { n: 4, key: 'fresh', label: 'Fresh + institutional', lit: active > 0,
        value: active + ' of ' + n + ' active', provenance: 'derived',
        note: 'rVol >= 1.2x \u2014 activity is a proxy, never institutional identity',
        coverage: active, universe: n },
      { n: 5, key: 'trigger', label: 'Trigger', lit: atPivot > 0,
        value: atPivot + ' at pivot', provenance: 'derived',
        note: 'within 1% of the stored base high',
        coverage: atPivot, universe: n },
      { n: 6, key: 'risk', label: 'Risk', lit: false,
        value: 'policy not supplied', provenance: 'unavailable',
        note: 'no approved risk policy \u2014 sizing withheld (build-graph V91)',
        coverage: null, universe: n,
        whyNotComparable: 'UNAVAILABLE \u2014 no approved policy, so it cannot be named weakest by measurement' }
    ].map(function (p) {
      if (p.coverage !== null) p.fails = p.universe - p.coverage;
      return p;
    });
  }

  /* Declared rule (V00C clause 5): the weakest pillar is the one the most candidates fail,
     compared only across pillars computed per candidate (3 Base, 4 Fresh, 5 Trigger). */
  var WEAKEST_ELIGIBLE = [3, 4, 5];

  function weakestPillar(agg) {
    var pool = agg.filter(function (p) { return WEAKEST_ELIGIBLE.indexOf(p.n) !== -1; });
    var best = null;
    pool.forEach(function (p) { if (!best || p.fails > best.fails) best = p; });
    if (!best) return null;
    return {
      n: best.n, key: best.key, label: best.label, note: best.note,
      fails: best.fails, universe: best.universe, coverage: best.coverage,
      tiedWith: pool.filter(function (p) { return p.fails === best.fails && p.n !== best.n; })
        .map(function (p) { return p.n; }),
      compared: pool.map(function (p) { return p.n; }),
      excluded: agg.filter(function (p) { return WEAKEST_ELIGIBLE.indexOf(p.n) === -1; })
        .map(function (p) { return { n: p.n, label: p.label, why: p.whyNotComparable }; })
    };
  }

  function weakestPillarText(w) {
    if (!w) return '';
    return 'Weakest pillar tonight: ' + w.n + ' \u00b7 ' + w.label + ' \u2014 ' + w.fails + ' of ' +
      w.universe + ' candidates fail it (' + w.note + ').' +
      (w.tiedWith.length ? ' Tied with pillar ' + w.tiedWith.join(', ') + '.' : '') +
      ' Counted per candidate, not a grade.' +
      ' Not compared: ' + w.excluded.map(function (e) { return e.n + ' ' + e.label + ' \u2014 ' + e.why; }).join('; ') + '.';
  }

  /* V16 Ambush Resolution Engine (reusing V06 execution ladder) */
  var MAX_CHASE_ADR = 1.0;

  /* V26: declared offline fixture conditions. The frozen cohort's derived plans (trigger = stored
     pivot, stop = stored base low) reach FILLED / NOT_TRIGGERED / STOPPED_BEFORE_TRIGGER /
     LOCKED_MARKET on their own, but never the no-chase branch (no session opens more than 1.0 ADR
     past a locked pivot) nor the same-bar trigger/stop branch (no single frozen bar spans trigger
     and stop). Those two states are declared by an offline fixture and routed through THIS ladder -
     one fill ladder, no second implementation. No bar is synthesised and no value is invented: the
     condition is named in the outcome note as a fixture state. */
  var DECLARED_CONDITIONS = {
    gap_through: {
      status: 'RAN_AWAY',
      note: 'declared offline fixture condition (fixture state): opening gap past the pivot beyond the ' +
        'no-chase ceiling \u2014 no chase'
    },
    same_bar_ambiguity: {
      status: 'FILL_UNKNOWN',
      note: 'declared offline fixture condition (fixture state): same-bar trigger and stop breach \u2014 ' +
        'intraday order unknowable (X1)'
    }
  };

  /* V00E executionEvidence -> the ONE provenance statement every surface must carry verbatim.
     Daily OHLC supports MODELED; it can never be presented as ACTUAL fill evidence. */
  var PROVENANCE = {
    MODELED: {
      token: 'MODELED-frozen-ohlc-v06',
      line: 'MODELED from the frozen OHLC observation (V06 ladder) \u2014 never an actual fill'
    },
    UNAVAILABLE: {
      token: 'UNAVAILABLE-no-approved-source',
      line: 'UNAVAILABLE \u2014 no approved fills source and no complete frozen observation; ' +
        'daily OHLC alone is never an actual fill'
    },
    ACTUAL: {
      token: 'ACTUAL-approved-fills-source',
      line: 'ACTUAL \u2014 approved fills source (no such source is wired; V95 PARKED)'
    }
  };

  function provenanceOf(evidence) {
    return PROVENANCE[evidence] || PROVENANCE.UNAVAILABLE;
  }

  function declaredConditionOf(name) { return DECLARED_CONDITIONS[name] || null; }

  function resolveAmbush(plan, bar, declaredCondition) {
    if (!plan) return { status: 'PENDING', fillPrice: null, rMultiple: 0 };
    var dec = declaredCondition ? DECLARED_CONDITIONS[declaredCondition] : null;
    if (dec) {
      return { status: dec.status, fillPrice: null, declared: declaredCondition, note: dec.note };
    }
    if (!bar) return { status: 'PENDING', fillPrice: null, rMultiple: 0 };
    var trigger = finiteNumber(plan.trigger) ? plan.trigger : plan.pivot;
    var stop = plan.stop;
    var high = finiteNumber(bar.h) ? bar.h : bar.high;
    var low = finiteNumber(bar.l) ? bar.l : bar.low;
    var open = finiteNumber(bar.o) ? bar.o : bar.open;
    var close = finiteNumber(bar.c) ? bar.c : bar.close;
    var adr = plan.adr;

    if (![trigger, stop, open, high, low, close].every(finiteNumber)) {
      return {
        status: 'UNAVAILABLE',
        fillPrice: null,
        note: 'complete frozen OHLC observation is required; no close/high/low proxy is permitted'
      };
    }
    if (!finiteNumber(adr) || adr <= 0) {
      return {
        status: 'UNAVAILABLE',
        fillPrice: null,
        note: 'stored ADR is required; no default ADR is permitted'
      };
    }

    // 1. Limit Lock
    if (high === low && high >= trigger) {
      return { status: 'LOCKED_MARKET', fillPrice: null, note: 'circuit locked \u2014 no fill possible' };
    }
    // 2. Gap-Through past trigger
    if (open >= trigger) {
      var gapPastAdr = (open - trigger) / adr;
      if (gapPastAdr > MAX_CHASE_ADR) {
        return { status: 'RAN_AWAY', fillPrice: null, note: 'gapped ' + gapPastAdr.toFixed(2) + ' ADR past pivot \u2014 no chase' };
      }
      return { status: 'FILLED', fillPrice: open, fillType: 'GAP_OPEN', date: bar.date };
    }
    // 3. Normal Trigger Touch
    if (high >= trigger) {
      if (low <= stop) {
        return { status: 'FILL_UNKNOWN', fillPrice: null, note: 'same-bar trigger and stop breach: intraday order unknowable (X1)' };
      }
      return { status: 'FILLED', fillPrice: trigger, fillType: 'TRIGGER_TOUCH', date: bar.date };
    }
    // 4. Stopped before trigger
    if (low <= stop) {
      return { status: 'STOPPED_BEFORE_TRIGGER', fillPrice: null, note: 'low undercut stop before trigger touched' };
    }
    // 5. Not Triggered
    return { status: 'NOT_TRIGGERED', fillPrice: null, note: 'high ' + high + ' < trigger ' + trigger };
  }

  /* Trade Management M1-M3: Position Stance Evaluator */
  function evaluatePositionStance(pos, bar, ema10, adr) {
    if (!personalPositionManagementEnabled()) return parkedFeatureUnavailable();
    if (!pos || !bar) return parkedFeatureUnavailable();
    var close = finiteNumber(bar.c) ? bar.c : bar.close;
    var low = finiteNumber(bar.l) ? bar.l : bar.low;
    var initRisk = pos.initialRisk;
    if (!finiteNumber(initRisk) && finiteNumber(pos.entryPrice) && finiteNumber(pos.stopPrice)) {
      initRisk = Math.abs(pos.entryPrice - pos.stopPrice);
    }
    if (![close, low, ema10, adr, initRisk].every(finiteNumber) || adr <= 0 || initRisk <= 0) {
      return {
        availability: 'UNAVAILABLE',
        reason: 'real OHLC, stored EMA, stored ADR and explicit initial risk are required'
      };
    }
    var r = (close - pos.entryPrice) / initRisk;
    pos.currentR = Number(r.toFixed(2));
    if (r > (pos.peakR || 0)) pos.peakR = pos.currentR;

    // Check stop exit
    if (low <= pos.stopPrice) {
      pos.status = 'STOPPED';
      pos.exitPrice = pos.stopPrice;
      pos.realizedR = Number(((pos.stopPrice - pos.entryPrice) / initRisk).toFixed(2));
      return pos;
    }

    var proposed = 'HOLD_GROUND';
    var hazards = [];

    if (r >= 3.0) proposed = 'TAKE_PROFIT';
    else if (r >= 2.0) proposed = 'PURSUE_TRAIL';
    else if (r >= 1.0) proposed = 'ADVANCE_BREAKEVEN';

    if (ema10 && adr && (close - ema10 > 2.2 * adr)) hazards.push('OVEREXTENDED');
    if (ema10 && close < ema10) hazards.push('WOUNDED');
    if ((pos.turnsHeld || 0) >= 5 && r < 0.5) hazards.push('STALLED');

    pos.proposedStance = proposed;
    pos.hazards = hazards;
    return pos;
  }

  /* 4 Composites Calculator */
  function calculateComposites(u) {
    if (!u) return { coil: 0, accum: 0, thrust: 0, baseGrade: 'C' };
    var depth = u.base_depth_pct != null ? u.base_depth_pct : 30;
    var rvol = u.rvol20 != null ? u.rvol20 : 1.0;
    var dist = u.dist_pivot_pct != null ? u.dist_pivot_pct : 2.0;

    var coilScore = Math.max(0, Math.min(100, Math.round(100 - (depth * 2.2))));
    var accumScore = Math.max(0, Math.min(100, Math.round(rvol * 50)));
    var thrustScore = Math.max(0, Math.min(100, Math.round(100 - (dist * 15))));

    var baseGrade = 'C';
    if (depth <= 20 && coilScore >= 65) baseGrade = 'A';
    else if (depth <= 32 && coilScore >= 50) baseGrade = 'B';

    return {
      coil: coilScore,
      accum: accumScore,
      thrust: thrustScore,
      baseGrade: baseGrade
    };
  }

  /* Leak Audit & Trader Discipline Scorecard */
  function computeDisciplineScorecard(decisions, closedTrades) {
    if (!personalPositionManagementEnabled()) return parkedFeatureUnavailable();
    var decList = decisions || [];
    var tradeList = closedTrades || [];

    var skippedBadBases = 0;
    var totalBadBases = 0;
    var chasedEntries = 0;
    var totalActs = 0;

    decList.forEach(function (d) {
      if (d.action === 'act') {
        totalActs++;
        if (d.reason === 'late') chasedEntries++;
      } else if (d.action === 'skip') {
        if (d.reason === 'wide stop' || d.reason === 'late') skippedBadBases++;
      }
    });

    var selectivityPct = (totalActs + skippedBadBases) > 0 ? Math.round((skippedBadBases / (totalActs + skippedBadBases)) * 100) : 95;
    var patiencePct = totalActs > 0 ? Math.max(0, 100 - Math.round((chasedEntries / totalActs) * 100)) : 100;

    var stopsHonored = 0;
    var totalStops = 0;
    var givebackSum = 0;
    tradeList.forEach(function (t) {
      if (t.rMultiple != null && t.rMultiple <= -1.0) {
        totalStops++;
        if (t.rMultiple >= -1.15) stopsHonored++;
      }
      var pk = t.peakR || 0;
      var rz = t.rMultiple != null ? t.rMultiple : (t.realizedR || 0);
      givebackSum += Math.max(0, pk - rz);
    });

    var stopIntegrityPct = totalStops > 0 ? Math.round((stopsHonored / totalStops) * 100) : 100;
    var avgGiveback = tradeList.length > 0 ? Number((givebackSum / tradeList.length).toFixed(2)) : 0.4;
    var givebackPct = Math.max(0, Math.min(100, Math.round(100 - avgGiveback * 25)));

    var overall = Math.round((patiencePct + selectivityPct + 100 + stopIntegrityPct + givebackPct) / 5);

    return {
      overallScore: overall,
      metrics: {
        patience: patiencePct,
        selectivity: selectivityPct,
        sizing: 100,
        stopIntegrity: stopIntegrityPct,
        giveback: givebackPct
      },
      patience: patiencePct,
      selectivity: selectivityPct,
      sizing: 100,
      discipline: stopIntegrityPct,
      avgGivebackR: avgGiveback
    };
  }

  /**
   * V17: Historical base overlays reading canonical price history.
   * Evaluates base geometry and tests whether the then-current predicate matched.
   * Shared implementation for analog finder, inspector, and chart overlay.
   */
  function evaluateHistoricalBases(bars, unit, options) {
    if (!bars || bars.length < 2 || !unit) return [];
    var opts = options || {};
    var maxDepth = opts.maxDepthPct != null ? opts.maxDepthPct : 30.0;
    var bases = [];

    var hi = unit.base_hi;
    var lo = unit.base_lo;
    if (hi != null && lo != null && hi > 0 && lo > 0) {
      var depthPct = Number(((hi - lo) / hi * 100).toFixed(1));
      var predicateMatched = depthPct <= maxDepth;
      var predicateReason = predicateMatched
        ? ('Tight base depth ' + depthPct + '% <= ' + maxDepth + '% (PREDICATE MATCH)')
        : ('Wide base depth ' + depthPct + '% > ' + maxDepth + '% (PREDICATE REJECTED)');

      // Determine span of the active base in the provided bars
      var startIdx = 0;
      var endIdx = bars.length - 1;
      // Look back for consolidation start where prices stay generally within base bounds
      for (var i = bars.length - 1; i >= 0; i--) {
        var b = bars[i];
        var c = b.c != null ? b.c : (b.px != null ? b.px : b.close);
        if (c != null && (c < lo * 0.94 || c > hi * 1.06)) {
          startIdx = Math.min(bars.length - 1, i + 1);
          break;
        }
      }
      if (endIdx - startIdx < 3) {
        startIdx = Math.max(0, endIdx - 8);
      }

      var startBar = bars[startIdx] || bars[0];
      var endBar = bars[endIdx] || bars[bars.length - 1];

      // Determine outcome across the visible span
      var outcome = 'ACTIVE';
      for (var j = startIdx; j <= endIdx; j++) {
        var bj = bars[j];
        var cj = bj.c != null ? bj.c : (bj.px != null ? bj.px : bj.close);
        if (cj != null && cj > hi) outcome = 'BREAKOUT';
        else if (cj != null && cj < lo) outcome = 'FAILED';
      }

      bases.push({
        id: unit.symbol + '-base-active',
        symbol: unit.symbol,
        hi: hi,
        lo: lo,
        depthPct: depthPct,
        startIdx: startIdx,
        endIdx: endIdx,
        startDate: startBar.t || startBar.session || '',
        endDate: endBar.t || endBar.session || '',
        predicateMatched: predicateMatched,
        predicateReason: predicateReason,
        outcome: outcome
      });
    }

    return bases;
  }

  /**
   * V17: Chart event detection (Breakout and Failed Poke).
   * Strict no future leakage: only evaluates bars up to asOfDate.
   * Breakout: close > pivot
   * Failed Poke: high > pivot and close <= pivot
   */
  function detectChartEvents(bars, bases, asOfDate) {
    if (!bars || !bars.length || !bases || !bases.length) return [];
    var events = [];

    // Strict no future leakage: filter bars up to asOfDate
    var visibleBars = bars;
    if (asOfDate) {
      visibleBars = bars.filter(function (b) {
        var d = b.t || b.session;
        return !d || d <= asOfDate;
      });
    }

    bases.forEach(function (base) {
      var P = base.hi;
      if (P == null || P <= 0) return;

      for (var i = 0; i < visibleBars.length; i++) {
        var b = visibleBars[i];
        var d = b.t || b.session;
        var h = finiteNumber(b.h) ? b.h : b.high;
        var c = finiteNumber(b.c) ? b.c : b.close;

        if (!finiteNumber(h) || !finiteNumber(c)) continue;

        // Breakout: close holds above pivot
        if (h > P && c > P) {
          events.push({
            type: 'BREAKOUT',
            label: 'BO',
            glyph: '\u25b2',
            date: d,
            availabilityTime: (d ? d + 'T15:30:00+05:30' : 'EOD'),
            baseId: base.id,
            high: Number(h.toFixed(2)),
            close: Number(c.toFixed(2)),
            pivot: Number(P.toFixed(2)),
            barIndex: i,
            note: 'Breakout: Close \u20b9' + c.toFixed(2) + ' > Pivot \u20b9' + P.toFixed(2) + ' (High \u20b9' + h.toFixed(2) + ')'
          });
        }
        // Failed Poke: high breached pivot but close failed below pivot
        else if (h > P && c <= P) {
          events.push({
            type: 'FAILED_POKE',
            label: 'FP',
            glyph: '\u25bc',
            date: d,
            availabilityTime: (d ? d + 'T15:30:00+05:30' : 'EOD'),
            baseId: base.id,
            high: Number(h.toFixed(2)),
            close: Number(c.toFixed(2)),
            pivot: Number(P.toFixed(2)),
            barIndex: i,
            note: 'Failed Poke: High \u20b9' + h.toFixed(2) + ' > Pivot \u20b9' + P.toFixed(2) + ', Close \u20b9' + c.toFixed(2) + ' rejected below pivot'
          });
        }
      }
    });

    return events;
  }

  /* ---- V18: RMV and Activity Histories (legacy G75) ----------------------------
     Acceptance 1: T2 sparkline/gauge views declare exact series, dates, domains, units,
     gaps and experimental/approval state.
     Acceptance 2: Accessible tables/text provide equivalent values and missingness;
     charts do not imply institutional intent or interpolate missing observations. */
  function getSymbolHistories(symbol, asOfDate) {
    var rawHist = null;
    if (typeof window !== 'undefined' && window.RTS_HISTORIES) {
      rawHist = window.RTS_HISTORIES;
    } else if (typeof require !== 'undefined') {
      try {
        var p = require('path').join(__dirname, '..', '..', 'data', 'rts_histories.json');
        rawHist = JSON.parse(require('fs').readFileSync(p, 'utf8'));
      } catch (e) {}
    }
    if (!rawHist || !rawHist.symbols || !rawHist.symbols[symbol]) {
      return null;
    }
    var dates = rawHist.dates || [];
    var symData = rawHist.symbols[symbol];
    
    // Strict zero future leakage: filter up to asOfDate if provided
    var limitIndex = dates.length;
    if (asOfDate) {
      limitIndex = 0;
      for (var i = 0; i < dates.length; i++) {
        if (dates[i] <= asOfDate) limitIndex = i + 1;
        else break;
      }
    }
    
    var subDates = dates.slice(0, limitIndex);
    var rmvPoints = [];
    var actPoints = [];
    var rmvGaps = 0;
    var actGaps = 0;

    for (var j = 0; j < subDates.length; j++) {
      var d = subDates[j];
      var rVal = symData.rmv ? symData.rmv[j] : null;
      var rGap = symData.rmv_gap ? symData.rmv_gap[j] : null;
      if (rVal === null || rGap) rmvGaps++;
      rmvPoints.push({
        date: d,
        value: rVal,
        is_tight: symData.rmv_tight ? symData.rmv_tight[j] : (rVal !== null && rVal <= 15.0),
        is_ultra: symData.rmv_ultra ? symData.rmv_ultra[j] : (rVal !== null && rVal <= 10.0),
        gap: rGap,
        is_gap: (rVal === null || !!rGap)
      });

      var aVal = symData.activity ? symData.activity[j] : null;
      var aGap = symData.activity_gap ? symData.activity_gap[j] : null;
      var netP = symData.net_pressure ? symData.net_pressure[j] : null;
      var dir = symData.direction ? symData.direction[j] : null;
      var streak = symData.streak_5d ? symData.streak_5d[j] : 0;
      var div = symData.divergence ? symData.divergence[j] : false;
      if (aVal === null || aGap) actGaps++;
      actPoints.push({
        date: d,
        activity_score: aVal,
        direction: dir,
        net_pressure: netP,
        streak_5d: streak,
        divergence: div,
        is_hot: (aVal !== null && aVal >= 5.0),
        gap: aGap,
        is_gap: (aVal === null || !!aGap)
      });
    }

    var lastRmv = rmvPoints.length ? rmvPoints[rmvPoints.length - 1].value : null;
    var rmv5Ago = rmvPoints.length >= 5 ? rmvPoints[rmvPoints.length - 5].value : null;
    var slope = (lastRmv !== null && rmv5Ago !== null) ? Number((lastRmv - rmv5Ago).toFixed(2)) : null;

    var lastAct = actPoints.length ? actPoints[actPoints.length - 1] : null;

    return {
      symbol: symbol,
      asOfDate: asOfDate || rawHist.asof || (subDates.length ? subDates[subDates.length - 1] : null),
      dates: subDates,
      rmv: {
        series_id: 'RMV_5D',
        name: 'Relative Measured Volatility (RMV)',
        formula: 'smoothed(bar_range / peak_atr3_last3) * 50, capped 100; slope = 5d change',
        domain: [0, 100],
        units: 'volatility index points (0-100)',
        dates: subDates,
        thresholds: [
          { level: 15.0, label: 'Tight (Stage II)', id: 'tight' },
          { level: 10.0, label: 'Ultra-tight (Stage I)', id: 'ultra' }
        ],
        experiment_id: 'EXP-BASE-RMV-V1',
        // AMENDED 2026-09-21 (attr-satmaps-proxy-outcome-20260921-203): the state derives from the
        // payload's ledger registry (window.RTS.composite_registry.base) - never a hardcoded tag.
        // With no registry in scope the desk's null rule applies: render UNAVAILABLE, never guess.
        approval_state: (typeof window !== 'undefined' && window.RTS && window.RTS.composite_registry
          && window.RTS.composite_registry.base && window.RTS.composite_registry.base.status) || 'UNAVAILABLE',
        points: rmvPoints,
        current_value: lastRmv,
        slope_5d: slope,
        is_tight: lastRmv !== null && lastRmv <= 15.0,
        is_ultra: lastRmv !== null && lastRmv <= 10.0,
        is_falling: slope !== null && slope < 0,
        gaps_count: rmvGaps
      },
      activity: {
        series_id: 'REACTOR_NET_PRESSURE',
        name: 'Reactor Participation Proxy & Net Pressure',
        formula: 'activity_score(volume, num_trades, delivery_pct) · net_pressure = 5d sum(sign(close - vwap) * reactor)',
        domain_activity: [0, 10],
        domain_pressure: [-50, 50],
        threshold_hot: 5.0,
        units_activity: 'activity score',
        units_pressure: 'signed pressure units',
        dates: subDates,
        experiment_id: 'EXP-H1-V1',
        approval_state: 'INSUFFICIENT',
        policy_notice: 'Participation footprint proxy only (abnormal volume, trades, delivery) — NEVER implies institutional identity or buying intent.',
        points: actPoints,
        current_activity: lastAct ? lastAct.activity_score : null,
        current_direction: lastAct ? lastAct.direction : null,
        current_net_pressure: lastAct ? lastAct.net_pressure : null,
        streak_5d: lastAct ? lastAct.streak_5d : 0,
        divergence: lastAct ? lastAct.divergence : false,
        gaps_count: actGaps,
        available: lastAct ? !lastAct.is_gap : false,
        gap_note: lastAct ? lastAct.gap : 'unavailable'
      }
    };
  }

  var exp = {
    pillarAggregate: pillarAggregate,
    weakestPillar: weakestPillar,
    weakestPillarText: weakestPillarText,
    resolveAmbush: resolveAmbush,
    declaredConditionOf: declaredConditionOf,
    provenanceOf: provenanceOf,
    evaluatePositionStance: evaluatePositionStance,
    calculateComposites: calculateComposites,
    computeDisciplineScorecard: computeDisciplineScorecard,
    evaluateHistoricalBases: evaluateHistoricalBases,
    detectChartEvents: detectChartEvents,
    getSymbolHistories: getSymbolHistories
  };

  if (typeof window !== 'undefined') {
    window.DeskAnalytics = exp;
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = exp;
  }
})();

