/* SatMaps command-bar chrome module - V04 clause 1 (external modules, extraction 4).
   attribution-id: attr-satmaps-v04-chrome-20260920-104
   The banner, command-bar chrome, scarcity HUD, mode switch and Live Watch renderer:
   moved verbatim from rts_game.js; helpers and live references arrive via ctx. */
(function () {
  'use strict';

  function create(ctx) {
    var $ = ctx.$, qsa = ctx.qsa, state = ctx.state, D = ctx.D,
        announce = ctx.announce, renderAll = ctx.renderAll,
        renderDensityNote = ctx.renderDensityNote, make = ctx.make, txt = ctx.txt,
        unitBy = ctx.unitBy, fact = ctx.fact,
        fixtureBanner = ctx.fixtureBanner;

  function renderBanner() {
    var b = $('banner');
    var fb = fixtureBanner();
    if (!fb) { b.hidden = true; b.removeAttribute('data-kind'); return; }
    b.hidden = false;
    b.setAttribute('data-kind', fb.kind);
    b.textContent = fb.text;
  }

  function renderChrome() {
    var reg = D.regime;
    var weather = reg.regime === 'BEAR' ? 'overcast' : (reg.regime === 'BULL' ? 'clear' : 'haze');
    document.body.setAttribute('data-weather', weather);
    $('weather').setAttribute('data-weather', weather);
    $('weather-text').textContent = (weather === 'overcast' ? 'overcast ' : weather === 'clear' ? 'clear ' : 'haze ') + reg.regime;

    var src = $('src-chip');
    var asof = $('src-asof');
    if (state.fixture === 'error') { src.setAttribute('data-state', 'error'); asof.textContent = 'STALE \u2014 source error'; }
    else if (state.fixture === 'stale_source') { src.setAttribute('data-state', 'stale'); asof.textContent = D.sessions[Math.max(0, D.sessions.length - 6)] + ' (5 turns old)'; }
    else { src.setAttribute('data-state', 'ok'); asof.textContent = D.session; }

    document.body.setAttribute('data-screen', state.screen);
    document.body.setAttribute('data-fixture', state.fixture);
    document.body.setAttribute('data-motion', state.motion);
    document.body.setAttribute('data-density', state.density);
    document.body.setAttribute('data-blind', state.blind ? 'true' : 'false');
    /* V00E contract: the workflow phase is global chrome, mirrored on <html>; blind replay is
       the visibility contract (CONCEALED | REVEALED) */
    document.body.setAttribute('data-workflow', state.workflow);
    document.documentElement.setAttribute('data-workflow', state.workflow);
    document.body.setAttribute('data-visibility', state.blind && !state.revealed ? 'concealed' : 'revealed');
    document.body.setAttribute('data-mode', state.mode);
    document.documentElement.setAttribute('data-mode', state.mode);
    renderModeNote();
    /* mirrored on <html> so the token overrides actually reach :root consumers */
    document.documentElement.setAttribute('data-motion', state.motion);
    document.documentElement.setAttribute('data-density', state.density);

    qsa('#screen-nav button').forEach(function (b) {
      b.setAttribute('aria-selected', b.getAttribute('data-screen') === state.screen ? 'true' : 'false');
    });
    qsa('.screen').forEach(function (s) {
      s.hidden = s.getAttribute('data-screen') !== state.screen;
    });

    $('fixture-select').value = state.fixture;
    /* UX audit 2026-09-21: pressed state now matches the label's semantics (the named state is
       the ON state) and the motion toggle says its state in words. */
    var mt = $('motion-toggle');
    mt.setAttribute('aria-pressed', state.motion === 'reduced' ? 'true' : 'false');
    mt.textContent = state.motion === 'reduced' ? 'reduced motion: ON' : 'reduced motion: OFF';
    var dt = $('density-toggle');
    if (dt) {
      dt.setAttribute('aria-pressed', state.density === 'pro' ? 'true' : 'false');
      dt.setAttribute('data-density', state.density);
      dt.textContent = state.density === 'beginner' ? 'beginner mode' : 'pro mode';
      dt.title = 'Density: ' + state.density + ' \u2014 beginner and pro share the same evidence, policy and route semantics. Presentation only.';
    }
    renderDensityNote();

    var dial = $('turn-dial');
    dial.max = state.blind ? String(state.turn) : String(D.sessions.length - 1);
    dial.value = String(state.turn);
    /* the dial's text equivalent: a screen reader gets the turn, the session date and whether
       the future is hidden, not just a bare integer (V00C clause 4). */
    dial.setAttribute('aria-valuetext', 'turn ' + (state.turn + 1) + ' of ' + D.sessions.length +
      ', session ' + D.sessions[state.turn] + (state.blind && !state.revealed ? ', future hidden' : ''));
    $('turn-label').textContent = 'turn ' + (state.turn + 1) + ' / ' + (state.blind ? state.turn + 1 : D.sessions.length) +
      (state.blind ? ' \u00b7 future hidden' : '');
    $('turnbar').setAttribute('data-turn', String(state.turn));
    $('turnbar').setAttribute('data-session', D.sessions[state.turn]);
    $('turnbar').setAttribute('data-blind', state.blind ? 'true' : 'false');
    $('turnbar').setAttribute('data-future-hidden', state.blind && !state.revealed ? 'true' : 'false');
    $('blind-toggle').setAttribute('aria-pressed', state.blind ? 'true' : 'false');
    $('blind-toggle').textContent = state.blind ? 'blind replay: ON' : 'blind replay';
    var pb = $('turn-play');
    if (pb) { pb.setAttribute('aria-pressed', state.playing ? 'true' : 'false'); pb.textContent = state.playing ? 'pause' : 'play'; }
    var jp = $('turn-jump');
    if (jp && jp.options.length === D.sessions.length) jp.value = String(state.turn);
    /* UX audit 2026-09-21: the tagline no longer repeats the turn/date the turnbar already owns */
    $('tagline').textContent = 'frozen tape \u00b7 ' + D.session;
    renderScarcity();
    renderDeskBoard();
    if (state.mode === 'live') {
      renderLiveWatch();
    }
  }

  /* V91/V96 are parked: scarcity is always visible and always fails closed.
     No state toggle can inject portfolio slots, heat caps or a risk default. */
  function renderScarcity() {
    var sc = $('scarcity');
    if (!sc) return;
    var DC = window.DeskContracts;
    var unavailable = DC && DC.computePortfolioScarcity
      ? DC.computePortfolioScarcity()
      : {
          supply: { availability: 'UNAVAILABLE', reason: 'V91/V96 PARKED' },
          heat: { availability: 'UNAVAILABLE', reason: 'V91/V96 PARKED' }
        };
    var s0 = sc.querySelector('[data-scarcity="supply"]');
    var sc0 = sc.querySelector('[data-scarcity="supply-cap"]');
    var h0 = sc.querySelector('[data-scarcity="heat"]');
    var hc0 = sc.querySelector('[data-scarcity="heat-cap"]');
    var n0 = $('scarcity-note');

    sc.setAttribute('data-supply-state', 'unavailable');
    sc.setAttribute('data-heat-state', 'unavailable');
    sc.setAttribute('data-availability', 'UNAVAILABLE');
    if (s0) s0.textContent = '\u2014';
    if (sc0) sc0.textContent = '\u2014';
    if (h0) h0.textContent = '\u2014';
    if (hc0) hc0.textContent = '\u2014';
    if (n0) n0.textContent = 'UNAVAILABLE \u2014 ' + unavailable.supply.reason + '; fail closed';
  }

  function led(kind, on, label) {
    var el = make('span', 'led');
    el.setAttribute('data-led', kind);
    el.setAttribute('data-on', on ? 'true' : 'false');
    el.setAttribute('title', label);
    el.appendChild(make('i', 'led-lamp', ''));
    el.appendChild(make('span', 'led-lab', label));
    return el;
  }

  /* Phase 4 (T4.2): TAPE density guard — the medians live in the row tooltip only, never as
     visible new numbers. A member unit absent from the frozen cohort is never imputed: the
     median is taken over the units that exist and the tooltip states its denominator. */
  function medOf(rows, key) {
    var v = rows.map(function (r) { return r[key]; })
      .filter(function (x) { return typeof x === 'number' && isFinite(x); })
      .sort(function (a, b) { return a - b; });
    return v.length ? v[Math.floor(v.length / 2)] : null;
  }

  function rankTitle(t, units) {
    var rows = (units || []).filter(function (u) { return (t.members || []).indexOf(u.symbol) !== -1; });
    var adr = medOf(rows, 'adr20');
    var rvol = medOf(rows, 'rvol20');
    return 'med ADR ' + (adr === null ? '\u2014' : adr + '%') +
      ' \u00b7 med rVol ' + (rvol === null ? '\u2014' : rvol + '\u00d7') +
      ' \u00b7 ' + rows.length + ' of ' + (t.member_count || (t.members || []).length) +
      ' member units in the frozen cohort \u00b7 medians only, no verdict';
  }

  function renderDeskBoard() {
    var bank = $('led-bank');
    var meter = $('breadth-meter');
    var ranks = $('rank-board');
    if (!bank || !meter || !ranks) return;
    var reg = D.regime || {};
    var regime = String(reg.regime || '—');
    var sub = String(reg.substate || '').toLowerCase();
    var br = reg.breadth_above50;
    var slope = reg.breadth_slope5;
    var nhnl = reg.net_nhnl;

    bank.textContent = '';
    bank.setAttribute('data-regime', regime);
    var bear = regime === 'BEAR';
    var bull = regime === 'BULL';
    bank.appendChild(led(bear ? 'bad' : (bull ? 'ok' : 'warn'), true,
      regime + (sub ? ' · ' + sub : '')));
    bank.appendChild(led(br != null && br >= 50 ? 'ok' : 'bad', br != null,
      br == null ? 'BREADTH —' : ('BREADTH ' + br + '% >50DMA')));
    bank.appendChild(led(slope != null && slope < 0 ? 'bad' : 'ok', slope != null,
      slope == null ? 'SLOPE —' : ('SLOPE ' + (slope > 0 ? '+' : '') + slope)));
    bank.appendChild(led(nhnl != null && nhnl < 0 ? 'bad' : 'ok', nhnl != null,
      nhnl == null ? 'NH-NL —' : ('NH-NL ' + nhnl)));

    meter.textContent = '';
    meter.setAttribute('data-breadth', br == null ? 'missing' : String(br));
    var mk = make('span', 'br-k', 'BREADTH');
    meter.appendChild(mk);
    var track = make('div', 'br-track');
    var fill = make('div', 'br-fill');
    var pct = br == null ? 0 : Math.max(0, Math.min(100, Number(br)));
    fill.style.width = pct.toFixed(1) + '%';
    fill.setAttribute('data-side', br != null && br >= 50 ? 'ok' : 'bad');
    track.appendChild(fill);
    meter.appendChild(track);
    meter.appendChild(make('span', 'br-v', br == null ? '—' : (br + '% above 50DMA')));

    ranks.textContent = '';
    var terrs = (D.territories || []).slice().sort(function (a, b) {
      return (b.median_rs63_pp || -999) - (a.median_rs63_pp || -999);
    });
    terrs.slice(0, 8).forEach(function (t, i) {
      var li = make('li', 'rank-row');
      li.setAttribute('data-rank', String(i + 1));
      li.setAttribute('data-richness', String(t.richness || 0));
      /* Phase 4 (T4.2): medians in the tooltip only — TAPE gains no visible new numbers. */
      li.title = rankTitle(t, D.units);
      var rs = t.median_rs63_pp;
      li.appendChild(make('span', 'rk', (i + 1 < 10 ? '0' : '') + (i + 1)));
      var name = String(t.name || t.id || '—');
      if (name.length > 18) name = name.slice(0, 16) + '…';
      li.appendChild(make('span', 'rn', name));
      var bar = make('span', 'rb');
      var cells = Math.max(0, Math.min(4, Number(t.richness) || 0));
      var c = 0;
      for (c = 0; c < 4; c++) {
        var cell = make('i', 'rb-cell');
        cell.setAttribute('data-on', c < cells ? 'true' : 'false');
        bar.appendChild(cell);
      }
      li.appendChild(bar);
      li.appendChild(make('span', 'rv', rs == null ? '\u2014' : ((rs > 0 ? '+' : '') + Number(rs).toFixed(1))));
      ranks.appendChild(li);
    });

    var telex = $('telex-line');
    if (telex) {
      var head = (D.dispatch && D.dispatch.headline) ? D.dispatch.headline : '';
      telex.textContent = head ? ('TELEX \u00b7 ' + head) : 'TELEX \u00b7 \u2014';
    }

    var trays = $('desk-trays');
    if (trays) {
      trays.textContent = '';
      var rosterN = (D.roster || []).length;
      var decided = {};
      (state.decisions || []).forEach(function (d) { decided[d.symbol] = d.action; });
      var nW = 0, nA = 0, nS = 0, nIn = 0;
      (D.roster || []).forEach(function (sym) {
        var a = decided[sym];
        if (a === 'watch') nW++;
        else if (a === 'act') nA++;
        else if (a === 'skip') nS++;
        else nIn++;
      });
      function tray(id, label, n, kind) {
        var t = make('div', 'tray');
        t.setAttribute('data-tray', id);
        t.setAttribute('data-n', String(n));
        t.appendChild(make('span', 'tray-lamp led-lamp'));
        t.appendChild(make('b', null, String(n)));
        t.appendChild(make('span', 'tray-k', label));
        trays.appendChild(t);
      }
      tray('in', 'IN TRAY', nIn, 'warn');
      tray('watch', 'WATCH', nW, 'ok');
      tray('act', 'ACT', nA, 'warn');
      tray('skip', 'SKIP', nS, 'skip');
      trays.setAttribute('data-hand', String(rosterN));
    }
  }

  /* V00E acceptance 1: the three professional modes, their primary job and their boundary,
     stated next to the switch so no screen is ever mode-ambiguous. */
  var MODES = {
    eod: {
      name: 'EOD Desk (Tonight)',
      job: 'inspect candidates and record tomorrow\u2019s plan',
      boundary: 'historical or EOD evidence only'
    },
    live: {
      name: 'Live Monitor (Live Watch)',
      job: 'monitor predeclared EOD plans for trigger, gap-through, invalidation, safety and data state',
      boundary: 'never sends orders; without an approved source the watch is UNAVAILABLE'
    },
    weekend: {
      name: 'Weekend Research / Investment Committee (Weekend Review)',
      job: 'inspect evidence, decisions, calibration and process',
      boundary: 'no retrospective rewrite of a decision'
    }
  };

  function setMode(m) {
    if (!MODES[m] || state.mode === m) return;
    state.mode = m;
    if (m === 'live') {
      state.screen = 'stack';
    }
    renderChrome();
    renderAll();
    announce('mode: ' + MODES[m].name);
  }

  function renderModeNote() {
    var n = $('mode-note');
    if (!n) return;
    var m = MODES[state.mode];
    n.setAttribute('data-mode', state.mode);
    n.textContent = m.name + ' \u2014 job: ' + m.job + '. Boundary: ' + m.boundary + '.';
    var sel = $('mode-select');
    if (sel && sel.value !== state.mode) sel.value = state.mode;
  }

  /* Live Watch (V00E acc. 7 / V25 acc. 1-4): watches ONLY predeclared EOD ACT plans.
     It reports trigger, gap-through/no-chase, invalidation, safety, and data state.
     It has strictly no order action, broker integration, personal-fill record or implied execution.
     Offline fixtures cover AVAILABLE and explicit UNAVAILABLE, MISSING, STALE, WRONG_SESSION,
     DUPLICATE_SESSION, BUILD_DEGRADED. Live-source activation is PARKED in V95. */
  function renderLiveWatch() {
    var lw = $('live-watch');
    if (!lw) return;
    var live = state.mode === 'live';
    lw.hidden = !live;
    if (!live) return;
    var lines = $('live-lines');
    lines.textContent = '';

    // If fixture is degraded/offline, display top diagnostic banner
    var activeFixture = state.fixture || 'normal';
    if (activeFixture !== 'normal') {
      var fixNotice = make('div', 'policy-notice live-fixture-banner');
      fixNotice.setAttribute('data-component', 'live-fixture-notice');
      fixNotice.setAttribute('data-fixture', activeFixture);
      var sampleUnit = unitBy && window.RTS && window.RTS.units && window.RTS.units[0] ? unitBy(window.RTS.units[0].symbol) : null;
      var curDataState = sampleUnit ? (sampleUnit.dataState || 'AVAILABLE') : 'AVAILABLE';
      fixNotice.setAttribute('data-data-state', curDataState);
      fixNotice.appendChild(make('b', null, 'OFFLINE FIXTURE ACTIVE: ' + activeFixture.replace(/_/g, ' ').toUpperCase() + ' (dataState: ' + curDataState + '). '));
      fixNotice.appendChild(document.createTextNode('Monitoring reflects declared diagnostic conditions. An absent or unapproved source never fabricates a signal.'));
      lines.appendChild(fixNotice);
    }

    var syms = Object.keys(state.plans);
    // V25 acceptance 1: Live Monitor accepts only predeclared EOD ACT plans
    var validSyms = syms.filter(function (sym) {
      var p = state.plans[sym];
      return p && (p.planType === 'DIRECT' || p.planType === 'CONDITIONAL');
    });

    if (!validSyms.length) {
      var none = make('p', 'quad-null',
        '\u2014 no predeclared ACT plans are locked. Plans are locked in EOD Desk (Tonight) with ACT (A): DIRECT or CONDITIONAL.');
      none.setAttribute('data-live-empty', 'true');
      lines.appendChild(none);
    }

    validSyms.forEach(function (sym) {
      var p = state.plans[sym];
      var row = make('div', 'brief-line live-plan-item');
      row.setAttribute('data-live-plan', sym);
      row.setAttribute('data-plan-type', p.planType);
      /* V26: once the replay mechanics have resolved this predeclared plan against the frozen
         observation, Live Watch reports the RESOLVED execution state and its evidence instead of
         the plan's opening lifecycle status. Until then it stays PLANNED - a predeclared plan is
         never a fill. */
      var outcome = p.replayOutcome || null;
      var execState = outcome ? outcome.executionState : (p.status || 'PLANNED');
      var execEvidence = outcome ? outcome.executionEvidence : 'MODELED';
      var prov = window.DeskAnalytics && window.DeskAnalytics.provenanceOf
        ? window.DeskAnalytics.provenanceOf(execEvidence) : null;
      row.setAttribute('data-execution-state', execState);
      row.setAttribute('data-execution-evidence', execEvidence);
      row.setAttribute('data-provenance', outcome && outcome.provenanceToken ? outcome.provenanceToken : (prov ? prov.token : ''));
      row.setAttribute('data-order-action', 'none');
      row.setAttribute('data-broker-integration', 'none');
      row.setAttribute('data-implied-execution', 'false');

      /* V15/V25: evaluate predeclared EOD plan against 5 declared fields:
         trigger, gap-through/no-chase, invalidation, safety, data state. */
      var u = unitBy ? unitBy(sym) : null;
      var dataState = u ? (u.dataState || 'AVAILABLE') : 'UNAVAILABLE';
      var px = u ? u.px : null;

      var triggerHit = px != null && p.trigger != null && px >= p.trigger;
      var gapNoChase = px != null && p.trigger != null && px > p.trigger &&
        u && u.atrp20 != null && ((px - p.trigger) / px * 100) > 0.5 * u.atrp20;
      var invalidated = px != null && p.stop != null && px < p.stop;
      var safety = u && u.ineligible ? 'blocked: ' + u.ineligible : 'clear';

      row.setAttribute('data-watch-trigger', triggerHit ? 'hit' : 'pending');
      row.setAttribute('data-watch-gap', gapNoChase ? 'gap-through-no-chase' : 'none');
      row.setAttribute('data-watch-invalidation', invalidated ? 'invalidated' : 'intact');
      row.setAttribute('data-watch-safety', safety);
      row.setAttribute('data-watch-data', dataState);

      // Header with symbol and plan type
      var mk = make('span', 'mk');
      mk.appendChild(document.createTextNode(sym + ' \u00b7 '));
      var planChip = make('span', 'tag', p.planType);
      planChip.setAttribute('data-plan-tag', p.planType);
      mk.appendChild(planChip);
      var stateChip = make('span', 'tag ' + (dataState === 'AVAILABLE' ? 'calm' : 'hazard'), 'DATA: ' + dataState);
      stateChip.setAttribute('data-data-state-tag', dataState);
      mk.appendChild(document.createTextNode(' '));
      mk.appendChild(stateChip);
      row.appendChild(mk);

      // Detail line with 5 declared fields and boundary declarations
      var mv = make('span', 'mv');
      var triggerDesc = 'trigger ' + (p.trigger != null ? p.trigger : '\u2014') + (triggerHit ? ' HIT' : ' pending');
      var stopDesc = 'stop ' + (p.stop != null ? p.stop : '\u2014') + (invalidated ? ' INVALIDATED' : ' intact');
      var gapDesc = gapNoChase ? 'gapped through: NO-CHASE' : 'gap normal';
      var safetyDesc = 'safety ' + safety;
      var dataDesc = 'data ' + dataState;
      var execDesc = 'executionState ' + execState + ' \u00b7 execution evidence ' + execEvidence +
        (outcome ? ' (outcome ' + outcome.modelStatus + ' on ' + (outcome.session || 'the frozen session') + ')' : '');
      var noteDesc = dataState === 'AVAILABLE'
        ? 'monitoring UNAVAILABLE: no approved source (V95). Live Watch never sends orders.'
        : 'source ' + dataState + ': monitoring degraded. An unapproved source never fabricates a signal.';

      mv.appendChild(txt(triggerDesc + ' \u00b7 ' + stopDesc + ' \u00b7 ' + gapDesc + ' \u00b7 ' +
        safetyDesc + ' \u00b7 ' + dataDesc + ' \u00b7 ' + execDesc + ' \u00b7 ' + noteDesc));
      if (outcome && outcome.provenance) {
        var pv = make('span', 'live-provenance');
        pv.setAttribute('data-provenance-line', outcome.provenanceToken || '');
        pv.appendChild(txt(outcome.provenance + '. ' + outcome.reason + '.'));
        row.appendChild(pv);
      }
      row.appendChild(mv);
      lines.appendChild(row);
    });

    // V25 acceptance 4: named live-source activation remains PARKED in V95
    var src = make('div', 'quad-null live-source-notice');
    src.setAttribute('data-component', 'live-source');
    src.setAttribute('data-live-source', 'unavailable');
    src.setAttribute('data-live-source-parked', 'v95');
    src.setAttribute('data-execution-evidence', 'modeled');
    src.setAttribute('data-broker-integration', 'none');
    src.appendChild(make('b', null, 'source: UNAVAILABLE \u2014 '));
    src.appendChild(document.createTextNode(
      'Live-source feed activation is PARKED in V95 and nonblocking for release. Daily OHLC observations provide MODELED outcomes, never ACTUAL fill evidence. An absent or unapproved source never fabricates a signal.'
    ));
    lines.appendChild(src);
  }


    return {
      renderBanner: renderBanner,
      renderChrome: renderChrome,
      renderScarcity: renderScarcity,
      setMode: setMode,
      renderModeNote: renderModeNote,
      renderLiveWatch: renderLiveWatch,
      MODES: MODES
    };
  }

  window.DeskChrome = { create: create };
})();
