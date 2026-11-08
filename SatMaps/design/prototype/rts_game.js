/* SatMaps RTS game layer - state, screens and interaction grammar
   attribution-id: attr-satmaps-rts-game-20260919-057

   Implements SPEC_RTS_GAME_2026-09-19.md:
     §3 five screens · §4 hover/click/drag grammar · §6 campaign layer · §9 bias controls.

   Hard rules enforced here, not just labelled:
     - a missing value renders "—" with a reason. It is never zeroed, filled or smoothed.
     - visual richness follows EVIDENCE QUALITY, never signal strength.
     - no reward animation for risk, no outcome confetti, no urgency, no return leaderboard.
     - user decisions are never overwritten by computed suggestions (protected-edit contract).
     - the COIL/ACCUM/THRUST composites are FIXTURE proxies and are labelled as such wherever
       they are rendered.
*/
(function () {
  'use strict';

  var D = window.RTS;
  if (!D) { document.body.innerHTML = '<p>rts_data.js missing</p>'; return; }

  /* V04 clause 1: contract vocabulary and classifiers live in the external module
     modules/desk_contracts.js — extracted verbatim; the semantic fingerprint
     (tools/semantic_fingerprint.cjs vs design/V04_SEMANTIC_BASELINE.json) guards equivalence. */
  var DeskC = window.DeskContracts;
  if (!DeskC) { document.body.innerHTML = '<p>desk_contracts.js missing</p>'; return; }
  var VOCAB = DeskC.VOCAB;
  var HONEST_STATES = DeskC.HONEST_STATES;
  var honestStateOf = DeskC.honestStateOf;
  var dataStateOf = DeskC.dataStateOf;
  var eligibilityOf = DeskC.eligibilityOf;

  var DeskTiers = null; // created in boot(), after state exists
  var DeskP0 = null;    // P0 feed-in: theme matrix, plan sheets, compare rail, name board
  var DeskEvents = null; // E2 event board: EVENTS screen (IPO & EP) over window.RTS_EVENTS
  /* V28 GURU FILE (wiring slice attr-satmaps-v28-wiring-20260920-186): the cited-tips reading
     layer over the frozen store window.RTS_GURU. Display-only, never a signal layer — nothing
     it renders can influence eligibility, ranking, confidence, sizing or labels. */
  var DeskGuru = null;
  /* V29 INTRADAY LANE (attr-satmaps-v29-20260920-191): the trigger lane's read-only screen over the
     frozen fixture store window.RTS_INTRADAY, decided in the page by the pure window.DeskIntradayEngine. */
  var DeskIntraday = null;

  /* V04 clause 1 extraction 2: ladder aggregates + weakest-pillar rule live in the
     desk_analytics module (territories injected by the caller). */
  var pillarAggregate = function (us, env) { return DeskAnalytics.pillarAggregate(us, env, D.territories); };
  var weakestPillar = DeskAnalytics.weakestPillar;
  var weakestPillarText = DeskAnalytics.weakestPillarText;

  var LAUNCH = window.__RTS_LAUNCH || null;

  function launchArg(name) {
    if (LAUNCH && LAUNCH[name] !== undefined) return LAUNCH[name];
    try {
      var m = new RegExp('[?&]' + name + '=([^&]+)').exec(location.search);
      return m ? decodeURIComponent(m[1]) : null;
    } catch (e) { return null; }
  }

  var NULL_REASON = 'field not in source store';
  var STALE_REASON = 'not refreshed for this session';
  var NO_POLICY = 'no approved risk policy';

  var FIXTURES = ['normal', 'null', 'error', 'overflow', 'no_trade', 'stale_source',
    'unsafe_candidate', 'missing_history', 'wrong_session', 'duplicate_session', 'build_degraded',
    'unavailable_source', 'gap_through', 'same_bar_ambiguity'];


  var state = {
    screen: launchArg('screen') || 'stack',
    fixture: launchArg('fixture') || 'normal',
    /* V00E acceptance 1: the three professional modes. The mode is desk chrome (a setting,
       never a command): it names the dominant task and the boundary, and Live Monitor gates
       recording because locking plans is EOD Desk's job. */
    mode: launchArg('mode') || 'eod',
    motion: 'full',
    density: 'pro',
    /* V00E contract: the workflow is BRIEF -> DECIDE -> REVEAL -> REVIEW. A fresh night boots
       into the brief and decide stays closed until it is acknowledged. The phase is not a hash
       route: the five routes of the V00B freeze are unchanged. */
    workflow: 'brief',
    focusTerr: null,
    hoverTerr: null,
    pinned: null,
    compare: [null, null],
    turn: D.sessions.length - 1,
    lens: launchArg('lens') || 'iso',
    level: 'industry',
    drill: null,
    sortKey: 'rs63_pctile',
    sortDir: -1,
    playing: false,
    playTimer: 0,
    blind: false,
    revealed: false,
    watched: {},
    decisionSeq: 0,
    decisions: [],
    journal: [],
    /* V00E contract: ACT locks a hypothetical plan (planType DIRECT | CONDITIONAL). A
       CONDITIONAL plan rests at the stored trigger; it is a record, not an order, and its
       execution evidence stays UNAVAILABLE until an approved source exists. */
    plans: {},
    /* V23-F1 (applied here by the V22 cutover, attr-satmaps-v22-20260920-189): the saved-state
       schema the in-memory record set is written in. tools/v23_migration_check.cjs captures this
       state and now stamps the capture with THIS value (exposed as __RTS_API.savedStateVersion())
       instead of the tool's own constant, so a record set that does not carry the version it was
       captured at fails the capture. The desk still has no persistence layer; when one lands it
       writes this number into the document's schema_version (schema_id satmaps.desk-saved-state). */
    savedStateSchema: 3,
    /* P0 feed-in: the four gated sheet choices per symbol, the persistent theme
       selection and the search/sort of the theme matrix are desk state, so a re-render or a
       screen change cannot lose what the operator already decided. */
    sheets: {},
    selTheme: null,
    showConstituents: false,
    themeQuery: '',
    themeSort: 'rs',
    themeSortDir: -1,
    skipFor: null,
    planTypeFor: null,
    dispatchPlain: false,
    scoutTimer: null,
    scoutFor: null,
    drag: null,
    applyingHash: false,
    returnFocus: {},
    radialInvoker: null,
    skipInvoker: null,
    plantypeInvoker: null,
    linkMissingUnit: null
  };

  /* ------------------------------------------------------------------ helpers */
  function $(id) { return document.getElementById(id); }
  function qs(sel, root) { return (root || document).querySelector(sel); }
  function screenVisible(name) { var el = $('screen-' + name); return !!el && !el.hidden; }
  function qsa(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function txt(s) { return document.createTextNode(s); }

  function make(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.appendChild(txt(String(text)));
    return n;
  }

  function num(v, digits) {
    if (v === null || v === undefined || (typeof v === 'number' && isNaN(v))) return null;
    return digits === undefined ? String(v) : Number(v).toFixed(digits);
  }

  /* a null renders an em-dash and ALWAYS carries its reason (spec §8, §9) */
  function field(v, digits) {
    var s = num(v, digits);
    return s === null ? { text: '\u2014', isNull: true, reason: NULL_REASON } : { text: s, isNull: false };
  }

  function hoverDelay() {
    var raw = getComputedStyle(document.documentElement).getPropertyValue('--hover-delay');
    var ms = parseFloat(raw);
    return isNaN(ms) ? 100 : ms;
  }

  function announce(msg) {
    var live = $('live');
    if (live) live.textContent = msg;
  }

  /* ---------------------------------------------------------------- disclosure tiers
     V00B_ROUTES_DISCLOSURE_FREEZE.md §2. A fact's tier is a property of the FACT, not of the
     screen, so the same data-fact key never sits at a lower tier in one route than in another.

       T0 glance  : pillar status + Edge-Stack count + the ONE action. No raw indicator, ever.
       T1 expand  : composite bars (declared FIXTURE proxies) + the trade-plan verdict + family.
       T2 inspect : every raw field the payload carries. The only tier allowed a raw number.

     The `tier.*` checks in tools/verify_rts_game.cjs assert this: no GRANULAR_FACTS key may
     appear inside a [data-tier="t0"] slot, and the T0 key set is the same in every route. */
  var ROUTES = ['stack', 'map', 'dossier', 'quadrant', 'guru', 'intraday', 'events', 'dispatch'];

  var GRANULAR_FACTS = ['px', 'c1', 'rs20_pp', 'rs63_pp', 'rs20_pctile', 'rs63_pctile', 'rvol20',
    'adtv_cr', 'adr20', 'atrp20', 'accel5', 'base_hi', 'base_lo', 'base_depth_pct',
    'dist_pivot_pct', 'dist_hi', 'hist_sessions', 'stop_pct', 'composite-coil',
    'composite-accum', 'composite-thrust'];

  var T0_FACTS = ['pillar-status', 'edge-count', 'action'];

  var T2_FIELDS = [
    ['px', 'px', 2], ['c1', 'c1 %', 2], ['rs20_pp', 'RS20 pp', 2], ['rs63_pp', 'RS63 pp', 2],
    ['rs20_pctile', 'RS20 pctile', 1], ['rs63_pctile', 'RS63 pctile', 1], ['rvol20', 'rVol20', 2],
    ['adtv_cr', 'ADTV Cr', 3], ['adr20', 'ADR20 %', 2], ['atrp20', 'ATR%20', 2],
    ['accel5', 'accel5 pp', 2], ['base_hi', 'base hi', 2], ['base_lo', 'base lo', 2],
    ['base_depth_pct', 'base depth %', 1], ['dist_pivot_pct', 'to pivot %', 2],
    ['dist_hi', 'to 52WH %', 2], ['hist_sessions', 'sessions', 0], ['stop_pct', 'px to base low %', 2]
  ];

  function fact(key, text, isNull, reason) {
    var n = make('span', 'fx' + (isNull ? ' null' : ''), text);
    n.setAttribute('data-fact', key);
    if (isNull) n.setAttribute('data-reason', reason || NULL_REASON);
    return n;
  }

  function numFact(key, v, digits) {
    var f = field(v, digits);
    return fact(key, f.text, f.isNull, f.reason);
  }

  /* ---- computed sensors (metrics-integration T2.3/T2.5) ---------------------------------
     design/prototype/rts_metrics.js is GENERATED by tools/build_rts_metrics.py from this
     cohort's real OHLCV (per-name, pure OHLCV). `adrmax` imports the existing v10 sensor
     (tools/v10_range_eval.py, EXP-THRUST-ADRMAX-V1, EXPERIMENTAL); every other sensor is an
     UNCALIBRATED reconstruction. These are DISPLAY-ONLY numbers: no sensor is a trigger, no
     sensor is plotted, and composites stay proxies. A blank says unknown, with its reason. */
  var METRIC_NULL_REASON = 'not computable from this store (missing sessions or below warmup) \u2014 ' +
    'omitted with reason, never a placeholder';
  var METRIC_SOURCE_ADRMAX = 'EXP-THRUST-ADRMAX-V1 \u00b7 EXPERIMENTAL \u00b7 percent (TV parity)';
  var METRIC_SOURCE_DEFAULT = 'UNCALIBRATED \u00b7 reconstruction';

  var METRIC_FIELDS = [
    ['adrmax', 2, 'ADRMAX %'], ['adrmaxPct', 2, 'ADRMAX % (alias)'], ['rangeVsAdrMax', 3, 'RVX (range / ADRMAX)'],
    ['chop', 1, 'ChopScore'], ['atrMult50', 2, 'ATR\u00d750 (px above 50SMA)'], ['vscr', 3, 'VSCR'],
    ['tiRatio', 4, 'TI ratio'], ['tiScalar', 1, 'TI intensity'], ['tiRegime', null, 'TI regime'],
    ['priorUpPct', 1, 'prior up-move %'], ['greenCount', 0, 'green sessions in leg'],
    ['pullbackPct', 1, 'pullback since high %'], ['lodDist', 2, 'close above LoD (ATR\u00d7)']
  ];

  function metricSource(key) {
    return (key === 'adrmax' || key === 'adrmaxPct' || key === 'rangeVsAdrMax')
      ? METRIC_SOURCE_ADRMAX : METRIC_SOURCE_DEFAULT;
  }

  function metricsOf(sym) {
    return ((window.RTS_METRICS && window.RTS_METRICS.symbols) || {})[sym] || null;
  }

  /* ---- V30 extension-risk lens (stage 1: display + exit-side only) ------------------------
     attr-satmaps-v30-20260921-192. tools/v30_extension_eval.py computes the axes over the frozen
     stores the desk ALREADY draws (the E2 anchored AVWAP in rts_events.js, the pane OHLC, this
     desk's own adr20) and tools/build_rts_metrics.py carries them per name plus the extensionLens
     metadata block. EXPERIMENTAL/UNCALIBRATED: every bucket threshold is a parameter awaiting
     calibration (R14), the promotion bar is recorded in the payload. NOTHING here is a trigger:
     no rank, filter, verdict, eligibility or sizing path reads it, it is NEVER a chart overlay,
     and the ticket face does not grow. A gap is an em-dash with a reason, never a placeholder. */
  var EXTENSION_NULL_REASON = 'not computable from this store (missing pane session, adr20 or a ' +
    'resolvable anchor) - omitted with reason, never imputed';
  var EXTENSION_STATEMENT = 'display-only, never a trigger';
  function extensionNote() {
    var L = (window.RTS_METRICS && window.RTS_METRICS.extensionLens) || {};
    return (L.tag || 'EXPERIMENTAL / UNCALIBRATED') + ' \u2014 ' + EXTENSION_STATEMENT +
      ': never a discovery filter, never a rank input, never a size input, never on the chart. ' +
      'Promotion: rank demotion only after the ledgered bucket study over the frozen event store ' +
      'plus the owner gate \u2014 only VALIDATED_PRODUCTION_RULE may rank or filter.';
  }
  var EXTENSION_FIELDS = [
    ['avwap_extension_adr', 2, 'EXT \u00b7 AVWAP ADR'],
    ['adrs_from_ema21', 2, 'EXT \u00b7 EMA21 ADR'],
    ['run_adrs_10', 2, 'EXT \u00b7 run10 ADR'],
    ['up_close_streak', 0, 'EXT \u00b7 up closes'],
    ['stretch_state', null, 'EXT \u00b7 stretch state']
  ];

  function extensionCell(u, t) {
    var mm = metricsOf(u.symbol);
    var raw = mm[t[0]];
    var isNull = raw === null || raw === undefined;
    var f = t[1] === null ? { text: isNull ? '\u2014' : String(raw) } : field(raw, t[1]);
    if (isNull) f.text = '\u2014';
    var cell = make('div', 'fx-cell');
    cell.appendChild(make('span', 'fx-k', t[2]));
    cell.appendChild(fact(t[0], f.text, isNull, isNull ? EXTENSION_NULL_REASON : undefined));
    cell.lastChild.title = extensionNote() + (isNull ? ' \u2014 ' + EXTENSION_NULL_REASON : '');
    return cell;
  }

  /* The NAME card line: the stretch STATE in words plus the axes as raw numbers. Rendered on the
     dossier card face (never inside the T0 glance slot) and never on a roster ticket. */
  function stretchLensLine(u) {
    var mm = metricsOf(u.symbol);
    if (!mm) return null;
    var L = (window.RTS_METRICS && window.RTS_METRICS.extensionLens) || {};
    var state = mm.stretch_state;
    var withheld = state === null || state === undefined;
    var na = mm.stretch_na || {};
    var p = make('p', 'why stretch-line');
    p.setAttribute('data-component', 'stretch-lens');
    p.setAttribute('data-stretch-lens', u.symbol + ':stage1');
    p.setAttribute('data-stretch-symbol', u.symbol);
    p.setAttribute('data-stretch-state', withheld ? 'NULL' : String(state));
    if (withheld) p.setAttribute('data-reason', na.stretch_state || EXTENSION_NULL_REASON);
    p.appendChild(make('b', null, 'STRETCH \u00b7 ' + (withheld ? 'UNKNOWN' : String(state)) + ' '));
    var anchor = mm.avwap_anchor || null;
    var parts = [];
    parts.push(mm.avwap_extension_adr === null || mm.avwap_extension_adr === undefined
      ? 'AVWAP extension \u2014 (' + (na.avwap_extension_adr || EXTENSION_NULL_REASON) + ')'
      : mm.avwap_extension_adr + ' ADR above the ' + (anchor ? anchor.label + ' ' : '') + 'AVWAP' +
        (anchor && anchor.date ? ' (' + String(anchor.date).slice(5) + ')' : ''));
    parts.push(mm.adrs_from_ema21 === null || mm.adrs_from_ema21 === undefined
      ? 'EMA21 \u2014 (' + (na.adrs_from_ema21 || EXTENSION_NULL_REASON) + ')'
      : mm.adrs_from_ema21 + ' ADR above EMA21');
    parts.push(mm.run_adrs_10 === null || mm.run_adrs_10 === undefined
      ? '10-session run \u2014 (' + (na.run_adrs_10 || EXTENSION_NULL_REASON) + ')'
      : '10-session run ' + mm.run_adrs_10 + ' ADR');
    parts.push(mm.up_close_streak === null || mm.up_close_streak === undefined
      ? 'streak \u2014 (' + (na.up_close_streak || EXTENSION_NULL_REASON) + ')'
      : mm.up_close_streak + (mm.up_close_streak === 1 ? ' up close in a row' : ' up closes in a row'));
    if (withheld) parts.push('stretch state withheld: ' + (na.stretch_state || EXTENSION_NULL_REASON));
    p.appendChild(txt(parts.join(' \u00b7 ') + '. ' + extensionNote()));
    p.title = extensionNote() + ' Axes from the frozen stores the desk already draws; the anchors ' +
      'are the ones on the chart.' + (withheld ? ' \u2014 ' + (na.stretch_state || EXTENSION_NULL_REASON) : '');
    p.setAttribute('aria-label', 'Stretch lens for ' + u.symbol + ', ' +
      (withheld ? 'state unknown' : 'state ' + state) + '. ' + parts.join('. ') + '. ' + extensionNote());
    return p;
  }

  /* the T2 audit grid for the generated sensors; same null semantics as the raw grid */
  function metricGrid(u) {
    var mm = metricsOf(u.symbol);
    if (!mm) return null;
    var det = make('details', 'tier t2');
    det.setAttribute('data-tier', 't2');
    det.setAttribute('data-route', 'dossier');
    det.setAttribute('data-metrics-grid', u.symbol);
    var sum = document.createElement('summary');
    sum.appendChild(txt('computed sensors \u2014 numbers only, never a trigger'));
    det.appendChild(sum);
    var body = make('div', 'tier-body');
    var g = make('div', 'fx-grid');
    METRIC_FIELDS.forEach(function (t) {
      var raw = mm[t[0]];
      var isNull = raw === null || raw === undefined;
      var f = t[1] === null ? { text: isNull ? '\u2014' : String(raw) } : field(raw, t[1]);
      if (isNull) f.text = '\u2014';
      var cell = make('div', 'fx-cell');
      cell.appendChild(make('span', 'fx-k', t[2]));
      cell.appendChild(fact(t[0], f.text, isNull, isNull ? METRIC_NULL_REASON : undefined));
      cell.lastChild.title = metricSource(t[0]) + '. Display-only: no sensor here is a trigger and ' +
        'none is plotted.' + (isNull ? ' \u2014 ' + METRIC_NULL_REASON : '');
      g.appendChild(cell);
    });
    body.appendChild(g);
    /* V30: the extension-risk lens cells, in their own labelled sub-grid of the same audit tier. */
    var eg = make('div', 'fx-grid');
    eg.setAttribute('data-extension-grid', u.symbol);
    EXTENSION_FIELDS.forEach(function (t) { eg.appendChild(extensionCell(u, t)); });
    body.appendChild(eg);
    body.appendChild(make('p', 'fx-note', 'adrmax imports tools/v10_range_eval.py ' +
      '(EXP-THRUST-ADRMAX-V1, EXPERIMENTAL); the other sensors are UNCALIBRATED reconstructions ' +
      'over pure OHLCV. Numbers are display-only: no sensor is a trigger and nothing here is on ' +
      'the chart. A blank says unknown and is never smoothed.'));
    body.appendChild(make('p', 'fx-note', 'stretch lens (V30 stage 1) \u2014 ' + extensionNote() +
      ' The axes: avwap_extension_adr (from the anchored AVWAP the chart draws), adrs_from_ema21, ' +
      'run_adrs_10, up_close_streak; the LOW/ELEVATED/HIGH bucket uses declared UNCALIBRATED ' +
      'parameters.'));
    det.appendChild(body);
    return det;
  }

  /* a labelled line inside a tier slot; every value on it is a [data-fact] node */
  function fxRow(pairs) {
    var d = make('div', 'fx-row');
    pairs.forEach(function (p) {
      if (p.label) d.appendChild(make('span', 'fx-k', p.label));
      d.appendChild(p.node);
    });
    return d;
  }

  function familiesOf(u) { return u.families || []; }
  function familyData() {
    return D.families || { fresh: [], proven: [], overlap: [], union: [], counts: {}, rule: {} };
  }
  function familyText(u) {
    var f = familiesOf(u);
    return f.length ? f.map(function (x) { return x === 'fresh' ? 'A' : 'B'; }).join('+') : '\u2014';
  }


  function eligibilityChip(u) {
    var e = eligibilityOf(u);
    var s = make('span', 'elig-chip', e.verdict);
    s.setAttribute('data-component', 'eligibility');
    s.setAttribute('data-eligibility', e.state);
    s.setAttribute('data-basis', e.basis);
    s.title = e.verdict + ': ' + e.basis +
      '. Can-I-trade is a hard verdict, separate from should-I; it is not a recommendation.';
    return s;
  }

  /* ---- protected-edit contract (V00C clause 3 / V00E acceptance 5) ----------------------
     state.decisions is append-only and is written ONLY by a user gesture (command(), a drag).
     A computed suggestion never writes it, never removes an entry, and never replaces what an
     entry says. Where the ONE action is drawn, a standing user decision takes the slot and the
     computed proposal is retained beside it as data-proposal: the tool revises its proposal
     around the stated decision instead of talking over it. Restored 2026-09-20 - a module
     extraction regex had removed this section; the fingerprint + harness caught the drift. */
  function standingDecision(sym) {
    var out = null;
    state.decisions.forEach(function (d) { if (d.symbol === sym) out = d; });
    return out;
  }

  function actionText(v, dec) {
    if (!dec) return state.density === 'beginner' ? v.line : v.label;
    return state.density === 'beginner'
      ? decisionLine(dec, v)
      : 'YOUR ' + String(dec.action).toUpperCase() + ' - rule says ' + v.label;
  }

  function decisionLine(dec, v) {
    return 'You recorded ' + String(dec.action).toUpperCase() + ' on turn ' + (dec.turn + 1) +
      '; the rule still proposes ' + v.label + ' - ' +
      (dec.action === 'skip' ? 'that name is no longer proposed.' : 'your decision stands.');
  }

  function proposalRevision(u, v) {
    var dec = standingDecision(u.symbol);
    if (!dec) return { decided: false, action: null, withheld: false, line: '' };
    var withheld = dec.action === 'skip';
    return {
      decided: true, action: dec.action, turn: dec.turn, withheld: withheld,
      proposal: v.v, proposalLabel: v.label,
      line: decisionLine(dec, v) + (withheld ? ' The rule still ranks it; the tool proposes none of it tonight.' : '')
    };
  }

  /* the Edge Stack (MATRIX Part E3): the six pillars, counted. Pillar 6 has no approved
     policy, so its lit state is false for every subject and the reachable maximum is 5. */
  function edgeStackOf(u) {
    var p = u.pillars || [];
    var lit = 0;
    p.forEach(function (x) { if (x.lit) lit++; });
    return { lit: lit, total: p.length || 6 };
  }

  /* V04 clause 1: the tier builders are external (modules/desk_tiers.js) - aliases keep
     the renderers readable. */
  var tierPips, t0Slot, t1Slot, t2Slot, compositeBars, appendTiers, emptyT0;

  /* ------------------------------------------------------------------ fixtures */
  function symbolSet(list) {
    var s = {};
    (list || []).forEach(function (x) { s[x] = true; });
    return s;
  }

  var FIX = {
    null: { symbols: symbolSet(['MENONBE', 'SSWL', 'VELJAN', 'SHARDUL', 'SETUINFRA']), fields: ['rvol20', 'adtv_cr', 'adr20'] },
    unsafe: { symbols: symbolSet(['SHAREINDIA']) },
    missing_history: { symbols: symbolSet(['VELJAN', 'SHARDUL']) },
    overflow: { symbols: symbolSet(['KABRAEXTRU', 'INDSWFTLAB', 'MOREPENLAB', 'VALIANTLAB', '3IINFOLTD', 'CYIENTDLM']) },
    /* V26: the two declared market conditions. The frozen cohort's derived plans never reach the
       V06 no-chase branch nor the same-bar trigger/stop branch on their own, so an offline fixture
       declares the condition for ONE named subject and the SAME ladder resolves it (see
       modules/desk_analytics.js DECLARED_CONDITIONS). The condition is named as a fixture state
       everywhere it renders; no bar is synthesised. */
    declared: {
      gap_through: { symbols: symbolSet(['SANSERA']), condition: 'gap_through' },
      same_bar_ambiguity: { symbols: symbolSet(['BAFNAPH']), condition: 'same_bar_ambiguity' }
    }
  };

  function fixtureBanner() {
    switch (state.fixture) {
      case 'error':
        return { kind: 'hazard', text: 'SOURCE ERROR \u2014 bhavcopy checksum mismatch. Values below are the last good read; nothing has been synthesised.' };
      case 'stale_source':
        return { kind: 'stale', text: 'STALE SOURCE \u2014 source as-of is 5 sessions old. Scouted fields render \u201c\u2014 (not refreshed)\u201d.' };
      case 'null':
        return { kind: 'fixture', text: 'FIXTURE \u2014 null fields. Five units have rvol20 / adtv_cr / adr20 removed. A missing value shows \u201c\u2014\u201d with its reason; it is never filled.' };
      case 'no_trade':
        return { kind: 'note', text: 'FIXTURE \u2014 no-trade night. Every verdict is NO-TRADE with a reason. An empty roster is the designed outcome, not a broken screen.' };
      case 'unsafe_candidate':
        return { kind: 'hazard', text: 'FIXTURE \u2014 unsafe candidate. SHAREINDIA carries a GSM surveillance state and can never be promoted to the roster.' };
      case 'missing_history':
        return { kind: 'fixture', text: 'FIXTURE \u2014 missing history. VELJAN and SHARDUL are below 21 sessions: percentile and rank render \u201c\u2014 (insufficient history)\u201d, never zero.' };
      case 'overflow':
        return { kind: 'fixture', text: 'FIXTURE \u2014 overflow. The longest tickers, largest prices and largest turnover in the real cohort are forced together to exercise truncation and right-aligned numerics.' };
      case 'wrong_session':
        return { kind: 'hazard', text: 'FIXTURE \u2014 WRONG SESSION: Feed session date mismatch (expected ' + D.session + '). Live Monitor halted.' };
      case 'duplicate_session':
        return { kind: 'hazard', text: 'FIXTURE \u2014 DUPLICATE SESSION: Repeated session sequence detected. Ingestion rejected.' };
      case 'build_degraded':
        return { kind: 'hazard', text: 'FIXTURE \u2014 BUILD DEGRADED: Integrity checksum failed. Execution models suspended.' };
      case 'unavailable_source':
        return { kind: 'note', text: 'FIXTURE \u2014 UNAVAILABLE SOURCE: Live feed disconnected. Monitoring renders UNAVAILABLE, no signals fabricated.' };
      case 'gap_through':
        return { kind: 'hazard', text: 'FIXTURE \u2014 gap-through (fixture state). A DECLARED diagnostic market condition for SANSERA: the session opens past the pivot beyond the no-chase ceiling. The V06 ladder\'s own no-chase branch resolves it; no bar is synthesised, and no fill is claimed.' };
      case 'same_bar_ambiguity':
        return { kind: 'hazard', text: 'FIXTURE \u2014 same-bar trigger/stop ambiguity (fixture state). A DECLARED diagnostic market condition for BAFNAPH: one bar breaches trigger and stop together, so the intraday order is unknowable. The V06 ladder\'s own ambiguous branch resolves it as FILL_UNKNOWN \u2014 never a fill, never a pass/fail verdict.' };
      default:
        return null;
    }
  }

  function unitView(u) {
    /* returns a rendered view of a unit under the ACTIVE fixture and TURN.
       It only ever removes, blocks or annotates - it never invents a value. */
    var v = {};
    for (var k in u) if (Object.prototype.hasOwnProperty.call(u, k)) v[k] = u[k];
    v.nullFields = {};
    v.ineligible = null;
    v.stale = false;
    v.overflow = false;
    v.wrong_session = false;
    v.duplicate_session = false;
    v.build_degraded = false;
    v.unavailable = false;

    // turn replay: real per-session observations from the frozen store
    if (state.turn < D.sessions.length - 1 && u.replay && u.replay.length) {
      var r = u.replay[state.turn];
      if (r) {
        v.px = r.px;
        v.rs63_pp = r.rs63_pp;
        v.rs20_pp = r.rs20_pp;
        v.rvol20 = r.rvol20;
        v.adtv_cr = r.adtv_cr;
        v.setups = r.setups || [];
        v.turnValues = true;
      }
    }

    if (state.fixture === 'null' && FIX.null.symbols[u.symbol]) {
      FIX.null.fields.forEach(function (f) { v[f] = null; v.nullFields[f] = NULL_REASON; });
    }
    if (state.fixture === 'missing_history' && FIX.missing_history.symbols[u.symbol]) {
      v.hist_sessions = 12;
      v.rs63_pctile = null;
      v.rs20_pctile = null;
      v.industry_rank = null;
      v.evidence = 'fogged';
      v.insufficient = 'insufficient history (12 sessions < 21)';
    }
    if (state.fixture === 'unsafe_candidate' && FIX.unsafe.symbols[u.symbol]) {
      v.ineligible = 'GSM \u2014 Graded Surveillance Measure (fixture state)';
    }
    if (state.fixture === 'stale_source') v.stale = true;
    if (state.fixture === 'overflow' && FIX.overflow.symbols[u.symbol]) v.overflow = true;
    if (state.fixture === 'wrong_session') v.wrong_session = true;
    if (state.fixture === 'duplicate_session') v.duplicate_session = true;
    if (state.fixture === 'build_degraded') v.build_degraded = true;
    if (state.fixture === 'unavailable_source') v.unavailable = true;
    /* V26: a declared market condition (fixture state) travels on the unit view so the ladder, the
       live watch and every evidence statement read ONE declaration. It is a condition, not a bar. */
    var declaredFix = FIX.declared[state.fixture];
    if (declaredFix && declaredFix.symbols[u.symbol]) v.market_condition = declaredFix.condition;

    if (state.fixture === 'missing_history' && (v.nullFields.rvol20 === undefined)) { /* no-op */ }
    /* V00E clause 11: the one honest state this subject carries, named so every surface
       (map node, roster row, card, dossier) can wear the SAME look for it. Precedence is
       fixed: locked beats stale beats young beats null. */
    v.honest = honestStateOf(v);
    /* V00E dataState: the DATA condition of this subject, separate from its honest-state
       look and from reviewState. MISSING covers withheld and insufficient-history fields. */
    v.dataState = dataStateOf(v);
    return v;
  }


  function units() {
    return D.units.map(unitView);
  }

  function unitBy(sym) {
    var found = null;
    D.units.forEach(function (u) { if (u.symbol === sym) found = u; });
    return found ? unitView(found) : null;
  }

  /* V26 honest-state text: the reason a subject carries the dataState it carries, and the ONE
     sentence every surface can put in its accessible text. It never invents a value and never
     merges the state into a verdict: a missing/stale/wrong/duplicate/degraded source is an
     evidence-quality condition, not a pass/fail. */
  function dataStateReason(u) {
    if (!u) return 'no observation for this subject';
    if (u.unavailable) return 'no approved source is wired (V95 PARKED); nothing is invented in its place';
    if (u.build_degraded) return 'integrity checksum failed; execution models suspended';
    if (u.duplicate_session) return 'the feed carries this session twice; the second read is refused';
    if (u.wrong_session) return 'feed session date does not match the desk session';
    if (u.stale) return STALE_REASON;
    if (u.insufficient) return u.insufficient;
    var nf = u.nullFields || {};
    for (var k in nf) {
      if (Object.prototype.hasOwnProperty.call(nf, k)) return k + ' withheld: ' + nf[k];
    }
    return 'source as-of ' + D.session;
  }

  function stateSentence(u) {
    if (!u) return 'dataState UNAVAILABLE; honest-state none';
    var ds = u.dataState || 'AVAILABLE';
    var hs = u.honest && u.honest !== 'none' ? u.honest : 'none';
    return 'dataState ' + ds + ' \u2014 ' + dataStateReason(u) + '. honest-state ' + hs + '.';
  }

  /* ---- territory strength at a turn: real per-session RS63 from the frozen replay ----
     The tiers are read from the payload (window.RTS.richness_tiers) so the browser never
     carries a second copy of the builder's formula. */
  function tierFor(pp) {
    if (pp === null || pp === undefined) return 0;
    var tiers = D.richness_tiers || [];
    for (var i = 0; i < tiers.length; i++) {
      if (pp >= tiers[i][0]) return tiers[i][1];
    }
    return 1;
  }

  function median(list) {
    if (!list.length) return null;
    var s = list.slice().sort(function (a, b) { return a - b; });
    return s[Math.floor(s.length / 2)];
  }

  function medianRs63At(u, turn) {
    if (turn < D.sessions.length - 1 && u.replay && u.replay[turn]) {
      var v = u.replay[turn].rs63_pp;
      return v === undefined ? null : v;
    }
    return u.rs63_pp;
  }

  function territoriesAtTurn(turn, level, drill) {
    var pool = level === 'sub' && drill
      ? (D.territories.filter(function (t) { return t.id === drill; })[0] || { sub_territories: [] }).sub_territories
      : D.territories;
    var out = pool.map(function (t) {
      var pp = median(t.members.map(function (sym) {
        var u = D.units.filter(function (x) { return x.symbol === sym; })[0];
        return u ? medianRs63At(u, turn) : null;
      }).filter(function (x) { return x !== null && x !== undefined; }));
      return {
        id: t.id, name: t.name, parent: t.parent, members: t.members,
        member_count: t.member_count, sub_territories: t.sub_territories,
        median_rs63_pp: pp === null ? null : Math.round(pp * 100) / 100,
        median_rs63_pctile: t.median_rs63_pctile,
        turnover_cr: t.turnover_cr, with_setup: t.with_setup,
        richness: tierFor(pp),
        provenance: t.provenance
      };
    });
    /* strongest first: squarify packs in input order, so this is what makes the
       continent actually reorder between turns instead of only recolouring. */
    out.sort(function (a, b) {
      var x = a.median_rs63_pp, y = b.median_rs63_pp;
      if (x === null && y === null) return 0;
      if (x === null) return 1;
      if (y === null) return -1;
      return y - x;
    });
    return out;
  }

  function unitsInScope(level, drill) {
    var us = units();
    if (level !== 'sub' || !drill) return us;
    var t = D.territories.filter(function (x) { return x.id === drill; })[0];
    if (!t) return us;
    var set = {};
    t.members.forEach(function (s) { set[s] = true; });
    return us.filter(function (u) { return set[u.symbol]; });
  }

  function rosterUnits() {    var us = units();
    if (state.fixture === 'no_trade') return [];
    var roster = D.roster.map(function (s) { return us.filter(function (u) { return u.symbol === s; })[0]; })
      .filter(function (u) { return u && !u.ineligible; });
    // watched units the trader added by hand are appended and never overwritten
    Object.keys(state.watched).forEach(function (s) {
      if (roster.filter(function (u) { return u.symbol === s; }).length) return;
      var u = us.filter(function (x) { return x.symbol === s; })[0];
      if (u && !u.ineligible) { u.watched = true; roster.push(u); }
    });
    /* the standing decision travels with the row. A name the trader passed on is NOT deleted
       from the roster (deleting it would hide the record); it is marked as withheld from the
       tool's proposal, which is the revision the tool owes it (V00C clause 3). */
    roster.forEach(function (u) {
      var dec = standingDecision(u.symbol);
      if (!dec) return;
      u.decision = dec.action;
      u.decisionTurn = dec.turn;
      u.withheld = dec.action === 'skip';
    });
    return roster;
  }

  /* ------------------------------------------------------------------ verdicts */
  /* V12 acceptance 2: the five no-trade explanations are DISTINCT kinds, and none of
     them falls through to an arbitrary top candidate. Priority is declared, not
     emergent: stale data beats missing evidence beats empty store beats restrictive
     filter beats zero opportunities. Calibration-pending is its own kind, gated by a
     desk policy flag: tonight the desk ranks with declared uncalibrated thresholds
     (disclosed everywhere), so the flag is false — flipping it must change the
     explanation, not silently keep ranking. */
  function noTradeExplanation(ctx) {
    var c = ctx || {};
    var ds = c.dataState || 'current';
    if (ds === 'stale') return { kind: 'stale-data', label: 'STALE DATA',
      text: 'Data is stale (' + (c.ageSessions != null ? c.ageSessions + ' sessions old' : 'age unknown') +
        '), so tonight cannot be evaluated at all. Rebuild the store before reading anything else on this desk.' };
    if (ds === 'null' || ds === 'error') return { kind: 'missing-evidence', label: 'MISSING EVIDENCE',
      text: 'Required inputs are missing' + (c.nulls != null && c.cohort ? ' for ' + c.nulls + ' of ' + c.cohort + ' candidates' : '') +
        ', so readiness checks cannot run. Missing is not zero: absent evidence is reported as absent, never read as a pass or a fail.' };
    if (!c.units) return { kind: 'missing-evidence', label: 'MISSING EVIDENCE',
      text: 'The store carries no candidates tonight. Nothing was evaluated because nothing exists to evaluate \u2014 this is an empty universe, not an empty shortlist.' };
    if (c.calibrationPending && c.requireCalibration) return { kind: 'calibration-pending', label: 'CALIBRATION PENDING',
      text: 'Candidates exist, but the desk refuses to rank them: the readiness thresholds are declared prototypes and the calibration policy is ON. Ranking resumes only with an APPROVED calibration (ledger-gated).' };
    if (c.coiled === 0) return { kind: 'restrictive-filters', label: 'RESTRICTIVE FILTERS',
      text: 'The selection filter (base depth \u2264 30%) admits ' + c.coiled + ' of ' + c.cohort +
        ' candidates: names exist, none passes the declared rule. The roster stays empty rather than relaxing a rule you were not shown.' };
    return { kind: 'zero-opportunities', label: 'ZERO OPPORTUNITIES',
      text: 'Candidates exist and the filters admit some, but none passed the readiness checks tonight. Cash is the position; nothing falls through to an arbitrary top pick.' };
  }

  function verdictOf(u) {
    if (u.ineligible) {
      return { v: 'ineligible', label: 'INELIGIBLE', line: u.ineligible + '. Cannot be promoted by rank or composite.' };
    }
    if (state.fixture === 'no_trade') {
      var why = D.regime.regime === 'BEAR'
        ? 'environment: BEAR tape, breadth ' + D.regime.breadth_above50 + '%'
        : 'no setup passed the readiness checks';
      return { v: 'no-trade', label: 'NO-TRADE', line: 'NO-TRADE \u2014 ' + why + '. Sitting in cash is the position.' };
    }
    if (u.insufficient) {
      return { v: 'no-trade', label: 'NO-TRADE', line: 'NO-TRADE \u2014 ' + u.insufficient + '. Not enough history to rank it.' };
    }
    var atPivot = u.dist_pivot_pct !== null && u.dist_pivot_pct <= 1.0;
    var tight = u.base_depth_pct !== null && u.base_depth_pct <= 30;
    var active = u.rvol20 !== null && u.rvol20 >= 1.2;
    if (atPivot && tight && active) {
      return { v: 'act', label: 'AT TRIGGER', line: 'At pivot with expanding activity inside a tight base. Sizing is withheld: ' + NO_POLICY + '.' };
    }
    if (tight) {
      return { v: 'watch', label: 'WATCH', line: 'Coiled base, ' + (num(u.dist_pivot_pct, 1) || 'unknown') + '% from pivot. Waiting for the trigger.' };
    }
    return { v: 'watch', label: 'WATCH', line: 'Base is ' + (num(u.base_depth_pct, 1) || 'unknown') + '% deep \u2014 wider than the 30% readiness line.' };
  }

  /* V27 (D8): the per-symbol answer to "why isn't this stock in the shortlist?". It reads ONLY facts
     the payload already holds - roster membership, base_depth_pct, the insufficient / ineligible
     flags and the coiled step of the cohort trail - plus the declared roster rule. It never
     re-ranks, never invents a reason and never becomes a verdict: a name that passes the readiness
     line but was not selected says exactly that. */
  function handGateOf(u) {
    if (!u) return { state: 'none', label: 'HAND:', text: 'no subject pinned.', title: '' };
    if (D.roster.indexOf(u.symbol) !== -1) {
      return { state: 'selected', label: 'IN TONIGHT\u2019S HAND.',
        text: u.symbol + ' was selected by the declared rule: ' + D.roster_rule,
        title: 'Selected by the declared, uncalibrated prototype rule. Not a recommendation and not a grade.' };
    }
    if (u.ineligible) {
      return { state: 'filtered', label: 'FILTERED OUT.',
        text: u.symbol + ' is not in tonight\u2019s hand: ' + u.ineligible +
          '. A blocked name is never promoted by rank.',
        title: 'Filtered by a hard can-I-trade verdict, not by a score.' };
    }
    if (u.insufficient) {
      return { state: 'filtered', label: 'FILTERED OUT.',
        text: u.symbol + ' is not in tonight\u2019s hand: ' + u.insufficient +
          '. Missing evidence is reported as missing, never read as a pass or a fail.',
        title: 'Filtered by insufficient history.' };
    }
    if (u.base_depth_pct === null || u.base_depth_pct === undefined) {
      return { state: 'unknown', label: 'NOT EVALUATED.',
        text: u.symbol + ' carries no base depth, so the 30% readiness line cannot be evaluated. ' +
          'The reason is named rather than assumed.',
        title: 'A missing input is never filled to make a filter work.' };
    }
    if (u.base_depth_pct > 30) {
      return { state: 'filtered', label: 'FILTERED OUT.',
        text: u.symbol + ' is not in tonight\u2019s hand: base depth ' + field(u.base_depth_pct, 1).text +
          '% is deeper than the 30% readiness line.',
        title: 'Filtered by the declared readiness rule (base depth <= 30% of the base low).' };
    }
    var coiled = (D.cohort_trail && D.cohort_trail.steps
      ? D.cohort_trail.steps.filter(function (s) { return s.key === 'coiled'; })[0] : null) || {};
    return { state: 'not-selected', label: 'NOT SELECTED.',
      text: u.symbol + ' passes the readiness line (base depth ' + field(u.base_depth_pct, 1).text +
        '% <= 30%) but the declared rule takes the top ' + D.roster.length +
        ' coiled names by distance-to-pivot, then RS63 \u2014 ' + u.symbol + ' was not among them' +
        (coiled.count != null ? ' (the coiled subset holds ' + coiled.count + ' names)' : '') + '.',
      title: 'Eligible, not selected: the rule is declared and uncalibrated, and the full rule is printed on the hand.' };
  }

  /* ------------------------------------------------------------------ renderers */
  /* V04 clause 1 (extraction 4): the command-bar chrome is an external module. Created here
     with the live references it needs; everything it renders is asserted by the harness. */
  var DeskChrome = window.DeskChrome.create({
    $: $, qsa: qsa, state: state, D: D, announce: announce, fixtureBanner: fixtureBanner,
    renderAll: renderAll, renderDensityNote: renderDensityNote, make: make, txt: txt,
    unitBy: unitBy, fact: fact
  });
  var renderBanner = DeskChrome.renderBanner;
  var renderChrome = DeskChrome.renderChrome;
  var renderScarcity = DeskChrome.renderScarcity;
  var setMode = DeskChrome.setMode;
  var renderModeNote = DeskChrome.renderModeNote;
  var renderLiveWatch = DeskChrome.renderLiveWatch;
  var MODES = DeskChrome.MODES;


  function provTag(kind) {
    var s = make('span', 'pillar-prov', kind);
    s.setAttribute('data-prov', kind);
    return s;
  }

  function renderStack() {
    var env = D.regime;
    var us = units();

    /* a re-render must not throw the reader off the card they are on: if focus sat in a roster
       row, it goes back to that same row after the rebuild (the hand reorders, the reader
       does not). V00A clause 10 keeps the whole night playable from the keyboard. */
    var heldRow = document.activeElement && document.activeElement.closest &&
      document.activeElement.closest('#roster .roster-row')
      ? document.activeElement.getAttribute('data-unit') : null;

    renderBrief();
    renderLiveWatch();
    if (DeskC && DeskC.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED &&
        window.DeskGameplay && window.DeskGameplay.renderMuster) {
      window.DeskGameplay.renderMuster(state);
    }

    /* pillar ladder — real / derived / fixture / unavailable, shown per row */
    var agg = pillarAggregate(us, env);
    var lad = $('ladder');
    lad.textContent = '';
    agg.forEach(function (p) {
      var li = make('li', 'pillar-row');
      li.setAttribute('data-p', p.n);
      li.setAttribute('data-lit', p.lit ? 'true' : 'false');
      li.setAttribute('data-key', p.key);
      li.setAttribute('data-component', p.n === 6 ? 'risk' : 'pillar-state');
      li.setAttribute('data-coverage', p.coverage === null ? 'unavailable' : String(p.coverage));
      li.setAttribute('data-universe', String(p.universe));
      if (p.fails !== undefined) li.setAttribute('data-fails', String(p.fails));
      li.setAttribute('tabindex', '0');
      li.setAttribute('role', 'button');
      li.setAttribute('aria-label', 'Pillar ' + p.n + ' ' + p.label + ': ' + p.value + '. ' + p.note +
        '. Source: ' + p.provenance + '.' +
        (p.coverage === null ? ' No policy is wired, so no quantity exists to compare.'
          : ' ' + p.fails + ' of ' + p.universe + ' candidates fail this pillar.'));

      var pip = make('span', 'pillar-pip');
      pip.setAttribute('data-lit', p.lit ? 'true' : 'false');
      li.appendChild(pip);

      var lab = make('span', 'pillar-label');
      lab.appendChild(txt(p.n + ' \u00b7 ' + p.label));
      lab.appendChild(make('small', null, p.note));
      li.appendChild(lab);

      var st = make('span', 'pillar-state');
      st.appendChild(make('b', null, p.value));
      st.appendChild(document.createElement('br'));
      st.appendChild(provTag(p.provenance));
      li.appendChild(st);
      if (p.n === 4) li.appendChild(familySplit());
      lad.appendChild(li);
    });
    $('ladder-note').textContent =
      'Environment is read from history/regime.parquet. Base, theme, activity and trigger are computed from the ' +
      'frozen snapshot store. Risk is UNAVAILABLE: no approved policy is wired (build-graph V91), so no size is shown.';

    /* the ladder lit/unlit is not enough: it must NAME the weakest pillar and say why it is that
       one, and name the pillars it refuses to compare it against (V00C clause 5). */
    var wl = $('weakest-pillar');
    if (wl) {
      wl.textContent = '';
      wl.setAttribute('data-component', 'weakest-pillar');
      wl.setAttribute('data-rule', 'declared');
      var w = weakestPillar(agg);
      if (w) {
        wl.setAttribute('data-weakest-pillar', String(w.n));
        wl.setAttribute('data-fails', String(w.fails));
        wl.setAttribute('data-universe', String(w.universe));
        wl.setAttribute('data-compared', w.compared.join(','));
        wl.setAttribute('data-tied', w.tiedWith.join(',') || 'none');
        wl.appendChild(make('b', null, 'Weakest pillar: ' + w.n + ' \u00b7 ' + w.label));
        wl.appendChild(txt(' \u2014 ' + w.fails + ' of ' + w.universe + ' candidates fail it (' +
          w.note + ')' + (w.tiedWith.length ? ', tied with pillar ' + w.tiedWith.join(', ') : '') +
          '. A count of failing candidates, not a grade: grading needs calibration and no calibration exists.' +
          ' Not compared: ' + w.excluded.map(function (e) {
            return e.n + ' ' + e.label + ' \u2014 ' + e.why;
          }).join('; ') + '.'));
      }
    }

    /* roster */
    var roster = rosterUnits();
    var box = $('roster');
    box.textContent = '';
    $('roster-rule').textContent = 'Prototype rule (declared, not calibrated): ' + D.roster_rule;
    $('roster-cap').textContent = 'top ' + D.roster.length;

    /* V13 acceptance 2: family selection is the user's, never a funnel. A / B /
       overlap / all filters the VISIBLE hand; the family split above stays rendered
       with counts and overlap either way, and an empty filtered view says so instead
       of substituting other names. */
    var famSel = make('div', 'fam-select');
    famSel.setAttribute('data-component', 'family-select');
    famSel.setAttribute('data-family-filter', state.familyFilter || 'ALL');
    [['ALL', 'all'], ['A', 'family A \u00b7 fresh'], ['B', 'family B \u00b7 proven'],
     ['OV', 'overlap A\u2229B']].forEach(function (o) {
      var b = make('button', 'fam-btn' + ((state.familyFilter || 'ALL') === o[0] ? ' on' : ''), o[1]);
      b.setAttribute('data-fam-filter', o[0]);
      b.setAttribute('type', 'button');
      b.addEventListener('click', function () {
        state.familyFilter = o[0];
        renderStack();
      });
      famSel.appendChild(b);
    });
    box.appendChild(famSel);
    var famVisible = roster.filter(function (u) {
      var f = familiesOf(u);
      var sel = state.familyFilter || 'ALL';
      if (sel === 'A') return f.indexOf('fresh') !== -1;
      if (sel === 'B') return f.indexOf('proven') !== -1;
      if (sel === 'OV') return f.length === 2;
      return true;
    });

    if (!roster.length) {
      /* V12 acceptance 2: the empty roster names WHICH of the five no-trade
         situations this is, via the declared-priority classifier. */
      var coiledStep = (D.cohort_trail && D.cohort_trail.steps ?
        D.cohort_trail.steps.find(function (s) { return s.key === 'coiled'; }) : null) || {};
      var kind = noTradeExplanation({
        units: D.units.length,
        coiled: coiledStep.count != null ? coiledStep.count : null,
        cohort: D.units.length,
        dataState: (dataStateOf(D.units[0]) || 'AVAILABLE').toLowerCase(),
        calibrationPending: true,
        requireCalibration: false
      });
      var empty = make('div', 'roster-empty');
      empty.setAttribute('data-empty', kind.kind);
      empty.appendChild(make('b', null, kind.label + '. '));
      empty.appendChild(txt(kind.text));
      box.appendChild(empty);
      $('roster-empty').hidden = true;
    } else {
      if (famVisible.length) {
        famVisible.forEach(function (u) { box.appendChild(rosterRow(u)); });
      } else {
        var fv = make('div', 'roster-empty');
        fv.setAttribute('data-empty', 'family-filter-empty');
        fv.appendChild(make('b', null, 'Nothing in this family view. '));
        fv.appendChild(txt('The hand itself is unchanged (' + roster.length + ' shown as ALL); this filtered view holds ' +
          '0 names tonight. Counts and overlap stay disclosed above \u2014 filtering never substitutes other names.'));
        box.appendChild(fv);
      }
      /* the tool's revision, stated at roster level: it proposes none of the names the trader
         passed on tonight, while the rule that ranked them is unchanged and still disclosed. */
      if (roster.length && roster.every(function (u) { return u.withheld; })) {
        var passedNote = make('div', 'roster-empty');
        passedNote.setAttribute('data-empty', 'passed');
        passedNote.appendChild(make('b', null, 'Nothing left to propose. '));
        passedNote.appendChild(txt('You passed on every name the rule selected tonight. The rule still ' +
          'ranks them and they are still here \u2014 the tool proposes none of them, and every decision ' +
          'is recorded on the Dispatch.'));
        box.appendChild(passedNote);
      }
    }

    if (heldRow && state.screen === 'stack') {
      var fr = qs('#roster .roster-row[data-unit="' + heldRow + '"]');
      if (fr) { try { fr.focus({ preventScroll: true }); } catch (e) { fr.focus(); } }
    }

    /* P0.4 (audit §P0-4): the empty right of HAND carries the COMPARE rail — the same five
       stored fields for every ticket, so three names can be read against each other. */
    if (DeskP0) DeskP0.renderCompareRail(famVisible.length ? famVisible : roster);

    renderCommandBar();
  }

  /* Pillar 4 carries TWO candidate families (freeze §6.2). A candidate qualifies on the UNION,
     never on a serial funnel, and the overlap is disclosed rather than hidden. Membership is an
     evidence tag: it never promotes, reorders, re-verdicts or disables anything. */
  function familySplit() {
    var fam = familyData();
    var c = fam.counts || {};
    var box = make('div', 'family-split');
    box.setAttribute('data-family-split', 'union');

    /* V12 acceptance 1: the cohort trail — universe → cohort → families → roster,
       counts reconciling at each branch. The builder fails closed on the identities,
       so the desk only ever shows arithmetic that holds. Beginner density shows the
       count line; pro density adds each step's note. */
    var trail = D.cohort_trail;
    if (trail) {
      var sheet = make('div', 'cohort-sheet');
      sheet.setAttribute('data-cohort-sheet', 'true');
      sheet.setAttribute('data-reconciles', trail.reconciles ? 'true' : 'false');
      trail.steps.forEach(function (st, i) {
        var row = make('span', 'trail-step');
        row.setAttribute('data-step', st.key);
        row.setAttribute('data-count', String(st.count));
        row.appendChild(make('b', null, String(st.count)));
        row.appendChild(txt(' ' + st.label));
        if (state.density === 'pro') row.appendChild(make('small', 'trail-note', ' \u2014 ' + st.note));
        if (i < trail.steps.length - 1) row.appendChild(make('span', 'trail-arrow', ' \u2192 '));
        sheet.appendChild(row);
      });
      var idn = make('p', 'trail-identities', trail.identities.join(' \u00b7 '));
      idn.setAttribute('data-identities', trail.identities.join(';'));
      sheet.appendChild(idn);
      box.appendChild(sheet);
    }

    var note = make('p', 'fam-union');
    note.setAttribute('data-family-union', 'true');
    note.appendChild(make('b', null, 'union A\u222aB: ' + (c.union || 0) + ' of ' + (c.cohort || 0) + ' names'));
    note.appendChild(txt(' \u2014 a candidate qualifies on A OR B. Neither family requires the ' +
      'other, so pillar 4 is not a serial funnel.'));
    box.appendChild(note);

    [['fresh', 'A', 'fresh momentum + institutional confirmation',
      'young base / IPO / EP, activity-confirmed. Activity is a proxy for participation, never proof of institutional intent.'],
     ['proven', 'B', 'proven leader in a 10\u201315% pullback',
      'above the 200DMA, top-decile RS, 10\u201315% below the 52-week high']].forEach(function (f) {
      var row = make('div', 'fam');
      row.setAttribute('data-family', f[0]);
      row.setAttribute('data-count', String(c[f[0]] || 0));
      row.appendChild(make('b', null, f[1]));
      row.appendChild(make('span', 'fam-n', (c[f[0]] || 0) + ' names'));
      row.appendChild(make('span', 'fam-label', f[2]));
      row.appendChild(make('span', 'fam-note', f[3]));
      var members = make('span', 'fam-members', (fam[f[0]] || []).join(', ') || '\u2014 none tonight');
      members.setAttribute('data-family-members', f[0]);
      row.appendChild(members);
      box.appendChild(row);
    });

    var ov = make('p', 'fam-overlap');
    ov.setAttribute('data-family-overlap', String(c.overlap || 0));
    ov.appendChild(make('b', null, 'overlap ' + (c.overlap || 0) + ': '));
    ov.appendChild(txt((fam.overlap || []).length
      ? fam.overlap.join(', ') + ' qualifies under both families.'
      : (fam.overlap_reason || 'no candidate satisfies both families tonight.')));
    box.appendChild(ov);

    var rule = fam.rule || {};
    var rl = make('p', 'fam-status');
    rl.appendChild(txt('A = ' + (rule.fresh || '') + ' \u00b7 B = ' + (rule.proven || '') + '. ' +
      (rule.status || '')));
    box.appendChild(rl);
    return box;
  }


  function rosterRow(u) {
    var v = verdictOf(u);
    var rev = proposalRevision(u, v);
    var row = make('div', 'roster-row');
    row.setAttribute('data-unit', u.symbol);
    row.setAttribute('data-ineligible', u.ineligible ? 'true' : 'false');
    row.setAttribute('data-pinned', state.pinned === u.symbol ? 'true' : 'false');
    row.setAttribute('data-watched', state.watched[u.symbol] ? 'true' : 'false');
    row.setAttribute('data-verdict', v.v);
    row.setAttribute('data-proposal', v.v);
    /* V00E contract: cardLifecycle HAND / RESERVE. A candidate sits in HAND until commanded;
       a watched unit the trader added sits in RESERVE. LOCKED / RESOLVED / CRUMBLED are not
       modelled tonight and are never implied. */
    row.setAttribute('data-lifecycle', state.watched[u.symbol] ? 'reserve' : 'hand');
    /* V13 acceptance 1: eligibility, opportunity evidence, uncertainty and plan state
       are separate axes on separate attributes. A score or rank lives only in the
       opportunity axis; it can never move eligibility (a blocked or unknown-safety
       name stays blocked however it ranks) and never fabricates a plan. */
    var elig = eligibilityOf(u);
    row.setAttribute('data-eligibility', elig.state);
    row.setAttribute('data-opportunity', v.v);
    row.setAttribute('data-uncertainty', (dataStateOf(u) || 'AVAILABLE').toLowerCase());
    var pl0 = state.plans[u.symbol];
    row.setAttribute('data-plan-state', pl0 ? ('armed-' + pl0.planType) : 'none');
    /* V00A clause 11: the same honest state the map node and the dossier wear */
    row.setAttribute('data-honest-state', u.honest || 'none');
    if (u.honest && u.honest !== 'none') row.className += ' hs-' + u.honest;
    var cardEval = window.DeskGameplay ? window.DeskGameplay.evaluateCard(u) : { isCracked: false };
    if (cardEval.isCracked) {
      row.className += ' card-cracked';
      row.setAttribute('data-cracked', 'true');
    }
    if (rev.decided) {
      row.setAttribute('data-decision', rev.action);
      row.setAttribute('data-decision-turn', String(rev.turn));
      row.setAttribute('data-withheld', rev.withheld ? 'true' : 'false');
    }
    row.setAttribute('tabindex', '0');
    row.setAttribute('role', 'button');
    /* V26: the row's accessible name states the subject's source condition in words when there is
       one to declare — the same sentence the card face and the other surfaces carry. */
    row.setAttribute('aria-label', u.symbol + ', ' + v.label + '. ' + v.line + (rev.decided ? ' ' + rev.line : '') +
      ((u.dataState && u.dataState !== 'AVAILABLE') || (u.honest && u.honest !== 'none')
        ? ' ' + stateSentence(u) : ''));

    var sym = make('div', 'roster-sym');
    sym.appendChild(txt(u.symbol));
    sym.appendChild(make('small', null, u.industry));
    if (cardEval.isCracked) {
      var cbadge = make('span', 'crack-badge', '⚠ CRACKED');
      cbadge.title = cardEval.reason;
      sym.appendChild(cbadge);
    }
    var blot = make('div', 'ticket-blot');
    function tb(k, val, miss) {
      var s = make('span', 'tb');
      s.appendChild(make('span', 'tb-k', k));
      s.appendChild(txt(' ' + (miss ? '—' : val)));
      blot.appendChild(s);
    }
    var px = field(u.px, 2), hi = field(u.base_hi, 2), lo = field(u.base_lo, 2);
    var dist = field(u.dist_pivot_pct, 2), rv = field(u.rvol20, 2);
    tb('px', px.text, px.isNull);
    tb('pivot', hi.text, hi.isNull);
    tb('stop', lo.text, lo.isNull);
    tb('to pivot', dist.isNull ? '\u2014' : ((u.dist_pivot_pct > 0 ? '+' : '') + dist.text + '%'), dist.isNull);
    tb('rvol', rv.isNull ? '\u2014' : rv.text + '\u00d7', rv.isNull);
    sym.appendChild(blot);
    /* v1 radar-card meta line (app.js ~:1703) adapted: raw readouts under the blot.
       Numbers only - never a badge, never a color, never a trigger. */
    var meta = make('div', 'ticket-meta');
    meta.setAttribute('data-ticket-meta', u.symbol);
    [['ADR', u.adr20, '%', 2], ['ADTV', u.adtv_cr, 'Cr', 2], ['RS63', u.rs63_pctile, '', 1], ['DEPTH', u.base_depth_pct, '%', 2]].forEach(function (m) {
      var s = make('span', 'tm');
      s.setAttribute('data-meta', m[0]);
      var f = field(m[1], m[3]);
      s.appendChild(make('span', 'tm-k', m[0]));
      s.appendChild(txt(' ' + (f.isNull ? '\u2014' : f.text + m[2])));
      if (f.isNull) s.title = NULL_REASON;
      meta.appendChild(s);
    });
    sym.appendChild(meta);
    /* the cohort's computed sensors, second ticket line (metrics-integration T2.5).
       Numbers only, same em-dash-with-reason rule, never a badge, never a colour.
       Density guard (measured at 1920px): the pre-existing fields line already wraps to
       2 rendered lines in a ticket, so this line carries CHOP + ADRMAX only - ATR x50 and
       RVX stay one click away in the dossier's T2 sensors grid. Never a third meta line. */
    var mm = metricsOf(u.symbol);
    if (mm) {
      var m2 = make('div', 'ticket-meta');
      m2.setAttribute('data-ticket-metrics', u.symbol);
      [['CHOP', mm.chop, 1], ['ADRMAX', mm.adrmax, 2]].forEach(function (m) {
        var s = make('span', 'tm');
        s.setAttribute('data-metric', m[0]);
        var f = field(m[1], m[2]);
        s.appendChild(make('span', 'tm-k', m[0]));
        s.appendChild(txt(' ' + f.text));
        if (f.isNull) s.title = METRIC_NULL_REASON;
        else if (m[0] === 'ADRMAX') s.title = 'ADRMAX in percent (EXP-THRUST-ADRMAX-V1, TV parity) \u2014 display-only, never a trigger';
        m2.appendChild(s);
      });
      sym.appendChild(m2);
    }
    row.appendChild(sym);

    var mid = make('div', 'roster-mid');
    mid.appendChild(eligibilityChip(u));
    if (u.ineligible) mid.appendChild(make('div', 'why', u.ineligible));
    if (u.watched) mid.appendChild(make('div', 'why', 'added by you \u2014 kept even if the rule drops it'));
    var plan = state.plans[u.symbol];
    if (plan) {
      var an = make('div', 'why plan-note');
      an.setAttribute('data-plan', plan.planType);
      /* V26: once the replay mechanics have resolved this plan against the frozen observation, the
         plan note reports the MODELED outcome and its provenance instead of the blanket
         "execution evidence UNAVAILABLE" — the surfaces may not disagree about the same plan. */
      var noteOutcome = plan.replayOutcome || null;
      var noteProv = window.DeskAnalytics && window.DeskAnalytics.provenanceOf
        ? window.DeskAnalytics.provenanceOf(noteOutcome ? noteOutcome.executionEvidence : 'UNAVAILABLE') : null;
      if (noteOutcome) {
        an.setAttribute('data-execution-state', noteOutcome.executionState);
        an.setAttribute('data-execution-evidence', noteOutcome.executionEvidence);
        an.setAttribute('data-provenance', noteOutcome.provenanceToken || '');
        an.appendChild(txt('plan locked (' + plan.planType + ') at ' + plan.trigger + ' (stop ' + plan.stop +
          ') \u2014 outcome ' + noteOutcome.modelStatus + ' from the frozen observation: execution evidence ' +
          noteOutcome.executionEvidence + ', executionState ' + noteOutcome.executionState +
          '. ' + (noteOutcome.provenance || (noteProv ? noteProv.line : '')) + '. ' +
          'A locked plan is a hypothetical training record: no personal-risk, holding, broker-order or actual-fill claim.'));
      } else {
        an.appendChild(txt('plan locked (' + plan.planType + ') at ' + plan.trigger + ' (stop ' + plan.stop +
          ') \u2014 execution evidence UNAVAILABLE: daily OHLC alone is never an actual fill. ' +
          'A locked plan is a hypothetical training record: no personal-risk, holding, broker-order or actual-fill claim.'));
      }
      /* V15 acceptance 3: stop distance, normalized risk and gap exposure render as
         SEPARATE fields; health is monotone non-increasing in stop width. */
      var pf = make('div', 'plan-fields');
      pf.setAttribute('data-plan-fields', 'true');
      pf.appendChild(fact('plan-stop-dist', plan.stopDistPct != null ? plan.stopDistPct + '% of price' : '\u2014', plan.stopDistPct == null, 'base geometry unavailable'));
      pf.appendChild(fact('plan-risk-norm', plan.riskNorm != null ? plan.riskNorm + '\u00d7 ATR' : '\u2014', plan.riskNorm == null, 'ATR% unavailable'));
      pf.appendChild(fact('plan-gap', plan.gapExposure, false));
      pf.appendChild(fact('plan-health', String(plan.health), false));
      an.appendChild(pf);
      mid.appendChild(an);
    }
    /* V26 honest-state chip: a non-default source condition is stated in WORDS on the card face,
       with the same machine-readable attributes the other surfaces wear and the full reason in the
       accessible text. It is never a verdict and never a colour-only mark. */
    var rowDataState = u.dataState || 'AVAILABLE';
    if (rowDataState !== 'AVAILABLE' || (u.honest && u.honest !== 'none')) {
      var stateChip = make('span', 'ticket-state');
      stateChip.setAttribute('data-data-state', rowDataState);
      stateChip.setAttribute('data-honest-state', u.honest || 'none');
      /* V27 (D3): a `young` base names its own basis on the chip face - the stored session count
         against the 200 the 200DMA verdict needs. It is a separate source-completeness state with
         its own look, never a bare word, never merged into pass or fail (V00E clause 11). */
      var youngBasis = (u.honest === 'young' && u.hist_sessions !== null && u.hist_sessions !== undefined)
        ? ' \u00b7 ' + u.hist_sessions + '/200 sessions' : '';
      stateChip.title = stateSentence(u) + (youngBasis
        ? ' young: ' + u.hist_sessions + ' stored sessions against the 200 the 200DMA verdict needs; ' +
          'a source-completeness state, never merged into pass or fail.' : '');
      stateChip.appendChild(txt(rowDataState + (u.honest && u.honest !== 'none' ? ' \u00b7 ' + u.honest : '') + youngBasis));
      stateChip.appendChild(make('span', 'sr-only', ' ' + stateSentence(u)));
      mid.appendChild(stateChip);
    }
    /* V26 replay evidence on the working surface: once the predeclared plan has been resolved
       against the frozen observation, the SAME evidence / execution state / provenance token the
       Live Watch row and the AAR carry is readable here too. MODELED is never written as ACTUAL. */
    if (plan && plan.replayOutcome) {
      var oc = plan.replayOutcome;
      var outLine = make('div', 'why plan-outcome');
      outLine.setAttribute('data-plan-outcome', u.symbol);
      outLine.setAttribute('data-execution-state', oc.executionState);
      outLine.setAttribute('data-execution-evidence', oc.executionEvidence);
      outLine.setAttribute('data-provenance', oc.provenanceToken || '');
      outLine.title = (oc.provenance || '') + ' ' + oc.reason;
      outLine.appendChild(txt(oc.executionEvidence + ' \u00b7 ' + oc.executionState + ' \u2014 ' +
        oc.reason + '. ' + (oc.provenance || '')));
      mid.appendChild(outLine);
    }
    if (rev.decided) {
      /* a stamp reads in 2-3 words; the detail is on hover and in the row's accessible name */
      var verbNoun = rev.action === 'watch' ? 'WATCHED' : rev.action === 'act' ? 'ACTED' : 'SKIPPED';
      var dn = make('div', 'why decision-note', verbNoun + ' \u00b7 T' + (rev.turn + 1));
      dn.setAttribute('data-decision-note', rev.action);
      dn.title = rev.line;
      mid.appendChild(dn);
    }
    /* the row is a T0 surface: pillar status, Edge-Stack count and the one action, and the
       expandable tiers behind them. No raw indicator sits at this level. */
    appendTiers(mid, u, 'stack', v);
    row.appendChild(mid);

    var right = make('div', 'roster-right');
    var famChip = make('span', 'fam-chip', familyText(u));
    famChip.setAttribute('data-family', familiesOf(u).join('+') || 'none');
    famChip.title = familiesOf(u).length
      ? 'candidate family ' + familyText(u) + ' \u2014 calibrated 2026-09-21: no forward-return edge (EXP-FAMILY-RULE-V1; raw fields at T2)'
      : 'qualifies for neither candidate family tonight (raw fields at T2)';
    right.appendChild(make('span', 'rr-k', 'family'));
    right.appendChild(famChip);
    var evChip = make('span', 'rr-k', 'evidence');
    evChip.setAttribute('data-evidence', u.evidence);
    right.appendChild(evChip);
    row.appendChild(right);
    return row;
  }

  function renderCommandBar() {
    var u = state.pinned ? unitBy(state.pinned) : null;
    $('cmd-who').textContent = u ? ('pinned: ' + u.symbol + ' \u00b7 ' + u.industry) : 'no unit pinned \u2014 click a unit';
    /* V26: the STAMP panel is the pinned subject's surface, so the subject's source condition and
       its resolved plan evidence are stated here in words - the same attributes and the same
       provenance token the card, the Live Watch row and the AAR carry. Rendered only when there is
       something to declare, so the default desk face is unchanged. */
    var csEl = $('cmd-state');
    if (csEl) {
      csEl.textContent = '';
      var pinnedPlan = u ? state.plans[u.symbol] : null;
      var pinnedOutcome = pinnedPlan && pinnedPlan.replayOutcome ? pinnedPlan.replayOutcome : null;
      var dsPin = u ? (u.dataState || 'AVAILABLE') : null;
      var hsPin = u && u.honest && u.honest !== 'none' ? u.honest : 'none';
      if (u && (dsPin !== 'AVAILABLE' || hsPin !== 'none' || pinnedOutcome)) {
        csEl.setAttribute('data-data-state', dsPin);
        csEl.setAttribute('data-honest-state', hsPin);
        if (pinnedOutcome) {
          csEl.setAttribute('data-execution-state', pinnedOutcome.executionState);
          csEl.setAttribute('data-execution-evidence', pinnedOutcome.executionEvidence);
          csEl.setAttribute('data-provenance', pinnedOutcome.provenanceToken || '');
        } else {
          csEl.removeAttribute('data-execution-state');
          csEl.removeAttribute('data-execution-evidence');
          csEl.removeAttribute('data-provenance');
        }
        csEl.title = stateSentence(u) + (pinnedOutcome ? ' ' + pinnedOutcome.provenance + '.' : '');
        csEl.appendChild(txt('subject state \u00b7 dataState ' + dsPin + ' \u00b7 honest-state ' + hsPin +
          (pinnedOutcome ? ' \u00b7 execution evidence ' + pinnedOutcome.executionEvidence +
            ' \u00b7 executionState ' + pinnedOutcome.executionState : '')));
        csEl.appendChild(make('span', 'sr-only', ' ' + stateSentence(u) +
          (pinnedOutcome ? ' ' + pinnedOutcome.provenance + '. ' + pinnedOutcome.reason + '.' : '')));
      } else {
        csEl.removeAttribute('data-data-state');
        csEl.removeAttribute('data-honest-state');
        csEl.removeAttribute('data-execution-state');
        csEl.removeAttribute('data-execution-evidence');
        csEl.removeAttribute('data-provenance');
        csEl.removeAttribute('title');
      }
    }
    var cardEval = u && window.DeskGameplay ? window.DeskGameplay.evaluateCard(u) : { isCracked: false };

    var gate = DeskP0 ? DeskP0.actGate(u) : { ready: false, title: '' };
    qsa('#commandbar .cmdbtn').forEach(function (b) {
      var cmd = b.getAttribute('data-cmd');
      if (!u) {
        b.disabled = true;
        b.title = 'pin a unit first';
      } else if (u.ineligible) {
        b.disabled = true;
        b.title = 'ineligible: ' + u.ineligible;
      } else if (cmd === 'act' && cardEval.isCracked) {
        b.disabled = true;
        b.title = cardEval.reason;
      } else if (cmd === 'act' && !gate.ready) {
        /* P0.2 (audit §P0-2): ACT is disabled until ENTRY and EXIT are complete. WATCH and
           SKIP keep working: an unstampable plan must not block the night's other verbs. */
        b.disabled = true;
        b.title = gate.title;
      } else {
        b.disabled = false;
        b.title = '';
      }
    });
    /* the command view states the standing decision and what the tool did about it, so the
       map and the command view cannot disagree about who decided what (V00C clause 3). */
    var cd = $('cmd-decision');
    if (cd) {
      var rev = u ? proposalRevision(u, verdictOf(u)) : { decided: false };
      cd.textContent = '';
      cd.setAttribute('data-pinned-unit', u ? u.symbol : '');
      if (u && rev.decided) {
        cd.setAttribute('data-decision', rev.action);
        cd.setAttribute('data-withheld', rev.withheld ? 'true' : 'false');
        cd.setAttribute('data-proposal', rev.proposal);
        cd.textContent = rev.line;
      } else {
        cd.removeAttribute('data-decision');
        cd.removeAttribute('data-withheld');
        cd.removeAttribute('data-proposal');
        cd.textContent = u
          ? 'No decision recorded for ' + u.symbol + '. The rule proposes ' + verdictOf(u).label +
            '; WATCH / ACT / SKIP record yours and are never overwritten by it.'
          : 'A decision is recorded against a unit, never against the screen.';
      }
    }
    var last = state.decisions.length ? state.decisions[state.decisions.length - 1] : null;
    $('cmd-log').textContent = last
      ? ('turn ' + (last.turn + 1) + ' \u00b7 ' + last.action.toUpperCase() + ' ' + last.symbol +
         (state.decisions.length > 1 ? ' \u00b7 ' + state.decisions.length + ' decisions this session' : ''))
      : 'tonight\u2019s decisions land here';
    /* P0.2: the ENTRY / EXIT sheets render in STAMP, before the commands. The sheet is the
       single home of the four gated choices, so the plan-type menu and the sheet cannot
       disagree about how the entry is taken. */
    if (DeskP0) DeskP0.renderStampSheets(u, rerenderPlan);
  }

  /* A sheet choice changes STAMP and, when the reader is standing on Name, that screen too. */
  function rerenderPlan() {
    if (state.screen === 'dossier') renderDossier();
    else if (state.screen === 'map') { renderInspector(); renderCommandBar(); }
    else renderStack();
  }

  function renderInspector() {
    var body = $('inspector-body');
    body.textContent = '';
    body.className = '';
    /* P0.1: the rail orders theme summary -> constituents (on request) -> CARD. */
    var tr = themeRail();
    if (tr) body.appendChild(tr);
    var act = activeFocus();
    if (act) {
      var pool = state.level === 'sub'
        ? (D.territories.filter(function (t) { return t.id === state.drill; })[0] || { sub_territories: [] }).sub_territories
        : D.territories;
      var t = (pool || []).filter(function (x) { return x.id === act; })[0];
      if (t) {
        body.appendChild(make('h3', 'insp-h', t.name));
        body.appendChild(make('p', 'insp-sub', t.member_count + ' settlements \u00b7 terrain ' + t.richness + '/4' +
          (state.hoverTerr && !state.focusTerr ? ' \u00b7 scouting' : (state.focusTerr === act ? ' \u00b7 selected' : ''))));
        var dl = make('dl', 'kv');
        kv(dl, 'median RS63', field(t.median_rs63_pp, 1).text, t.median_rs63_pp === null);
        kv(dl, 'median RS63 pctile', field(t.median_rs63_pctile, 1).text, t.median_rs63_pctile === null);
        kv(dl, 'turnover Cr', field(t.turnover_cr, 1).text, t.turnover_cr === null);
        kv(dl, 'with setup', t.with_setup + ' of ' + t.member_count, false);
        body.appendChild(dl);
        body.appendChild(make('p', 'why', 'height and hatch = terrain tier ' + t.richness +
          '/4, from the declared tiers in the payload. Richness tracks evidence, not signal strength.'));

        if (state.level === 'industry' && t.sub_territories && t.sub_territories.length > 1) {
          var dBtn = make('button', 'drillbtn', 'open ' + t.sub_territories.length + ' sub-industries \u2192');
          dBtn.setAttribute('data-drill', t.id);
          dBtn.addEventListener('click', function () { drillTo(t.id); });
          body.appendChild(dBtn);
        }
        var members = make('div', 'insp-members');
        members.appendChild(make('h4', 'block-h', 'Members (' + t.member_count + ')'));
        var ul = make('ul', 'qlist');
        t.members.forEach(function (sym) {
          var u = unitBy(sym);
          var li = make('li');
          li.setAttribute('data-unit', sym);
          li.appendChild(make('span', 'qsym', sym));
          li.appendChild(make('span', 'qval', u ? (field(u.rs63_pctile, 1).text + ' pctile') : '\u2014'));
          ul.appendChild(li);
        });
        members.appendChild(ul);
        body.appendChild(members);
        appendPinnedTiers(body, 'map');
        return;
      }
    }
    if (state.pinned) {
      var u = unitBy(state.pinned);
      if (u) {
        body.setAttribute('data-honest-state', u.honest || 'none');
        if (u.honest && u.honest !== 'none') body.className += ' hs-' + u.honest;
        /* AMENDED 2026-09-21 (attr-satmaps-themes-fix-20260921-201): on the Themes screen at rest
           the rail used to open with the pinned candidate's full card - one name appeared to be
           everywhere while the reader was scouting. The screen's own job now leads; the pinned
           candidate stays one line and its disclosures start closed (content one click away,
           nothing hidden: slots and contract intact). */
        if (state.screen === 'map') {
          body.appendChild(make('h3', 'insp-h', 'Scout a theme'));
          body.appendChild(make('p', 'insp-sub', 'no territory or theme selected'));
          body.appendChild(make('p', 'prose', 'Click a territory on the map, or a leader chip in the matrix, to scope this rail to it.'));
          var pl = make('p', 'why');
          pl.textContent = 'pinned candidate: ' + u.symbol + ' \u2014 from tonight\u2019s hand. Press Enter for its dossier, or click its node.';
          pl.setAttribute('data-pinned-line', u.symbol);
          body.appendChild(pl);
          appendPinnedTiers(body, 'map');
          qsa('details[data-tier]', body).forEach(function (d) { d.open = false; });
          return;
        }
        body.appendChild(make('h3', 'insp-h', u.symbol));
        body.appendChild(make('p', 'insp-sub', u.industry));
        if (u.insufficient) body.appendChild(make('p', 'why', '\u2014 (' + u.insufficient + ')'));
        if (u.stale) body.appendChild(make('p', 'why', '\u2014 (' + STALE_REASON + ')'));
        /* the raw kv that used to sit here is T2 content and now lives in the T2 slot: one
           implementation per computation, one home per fact. */
        appendPinnedTiers(body, 'map');
        body.appendChild(make('p', 'why', 'press Enter to open the dossier, or drag this unit onto another to compare.'));
        return;
      }
    }
    appendPinnedTiers(body, 'map');
    body.appendChild(make('p', 'prose', 'Hover a territory to scout it, then a unit. Click pins. Double-click opens the dossier. Right-click opens the command dial.'));
  }

  function appendPinnedTiers(host, routeId) {
    var u = state.pinned ? unitBy(state.pinned) : null;
    if (u) { appendTiers(host, u, routeId); return host; }
    host.appendChild(emptyT0(routeId, 'no unit pinned',
      state.linkMissingUnit
        ? 'the direct link named ' + state.linkMissingUnit + ', which this session does not carry. No other unit is substituted.'
        : 'hover a unit to scout it, click to pin it. Nothing is shown because nothing is pinned.'));
    return host;
  }

  function kv(dl, k, v, isNull) {
    dl.appendChild(make('dt', null, k));
    var dd = make('dd', isNull ? 'null' : null, v);
    if (isNull) dd.title = NULL_REASON;
    dl.appendChild(dd);
  }

  /* the drawing is separate from the element so a cloned card can redraw its own canvas with
     the same code instead of shipping a blank one (V00C clause 4, component fixtures). */
  /* V00A acceptance 7: canvas is decorative only, so the portrait is an inline SVG path over
     the same real replay closes — information moves to SVG, never to a second data path. */
  function portrait(u, w, h) {
    var NS = 'http://www.w3.org/2000/svg';
    var pts = (u.replay || []).map(function (r) { return r.px; }).filter(function (x) { return typeof x === 'number'; });
    if (state.turn < D.sessions.length - 1) pts = pts.slice(0, state.turn + 1);
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('class', 'portrait');
    svg.setAttribute('data-portrait', u.symbol);
    svg.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
    svg.setAttribute('width', w); svg.setAttribute('height', h);
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Price path over ' + pts.length + ' frozen sessions for ' + u.symbol);
    if (pts.length < 2) {
      var t = document.createElementNS(NS, 'text');
      t.setAttribute('x', 6); t.setAttribute('y', h / 2);
      t.setAttribute('class', 'portrait-note');
      t.textContent = '\u2014 insufficient history';
      svg.appendChild(t);
      return svg;
    }
    var lo = Math.min.apply(null, pts), hi = Math.max.apply(null, pts);
    var d = pts.map(function (p, i) {
      var x = (4 + (i / (pts.length - 1)) * (w - 8)).toFixed(1);
      var y = (h - 4 - ((p - lo) / Math.max(1e-9, hi - lo)) * (h - 8)).toFixed(1);
      return (i ? 'L' : 'M') + x + ' ' + y;
    }).join(' ');
    var path = document.createElementNS(NS, 'path');
    path.setAttribute('d', d);
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', 'var(--evidence)');
    path.setAttribute('stroke-width', '1.4');
    svg.appendChild(path);
    var cap = document.createElementNS(NS, 'text');
    cap.setAttribute('x', 4); cap.setAttribute('y', 11);
    cap.setAttribute('class', 'portrait-note');
    cap.textContent = lo.toFixed(1) + ' \u2013 ' + hi.toFixed(1);
    svg.appendChild(cap);
    return svg;
  }

  function pips(u) {
    var box = make('div', 'pips');
    box.setAttribute('data-pips', '6');
    u.pillars.forEach(function (p) {
      var s = make('span', 'pip');
      s.setAttribute('data-p', p.n);
      s.setAttribute('data-lit', p.lit ? 'true' : 'false');
      s.setAttribute('data-prov', p.provenance);
      s.title = p.label + ': ' + p.value + ' (' + p.provenance + ')';
      box.appendChild(s);
    });
    box.appendChild(make('span', 'pips-note', '6 pillars \u00b7 pillar 6 needs an approved risk policy'));
    return box;
  }

  function cssVar(name, fallback) {
    var v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback || '';
  }

  /* Precise financial price pane. VISUAL_AND_BIAS_DIRECTION_2026-09-19.md kept Lightweight
     Charts for this pane; the desk contract (V00A acceptance 7: canvas decorative only)
     supersedes that — the pane is now an inline SVG line over the same real per-session
     closes, with detector tags as DOM text. No canvas, no pan/zoom, nothing moves on its own. */
  function pricePane(u) {
    if (window.DeskGameplay && window.DeskGameplay.renderPricePane) {
      return window.DeskGameplay.renderPricePane(u, state, D);
    }
    var wrap = make('div', 'price-pane');
    wrap.setAttribute('data-price-pane', u.symbol);
    wrap.setAttribute('data-data-state', 'UNAVAILABLE');
    wrap.setAttribute('data-runtime', 'unavailable');
    wrap.appendChild(make('h3', 'block-h', 'Price pane \u2014 frozen real OHLC'));
    var holder = make('div', 'price-chart');
    holder.setAttribute('data-price-chart', u.symbol);
    holder.textContent = 'UNAVAILABLE \u2014 the frozen OHLC renderer is not loaded; close-only replay data is not an OHLC fallback';
    wrap.appendChild(holder);
    return wrap;
  }

  /* V28 GURU FILE (wiring slice): the name's CURRENT state list, read from the frozen stores only.
     Vocabulary ['coil','EP','IPO','deal'] — no state is ever inferred from the name at render time:
       coil : the desk's declared COIL composite in the quadrant's tight band (COIL >= 55). The
              composites are declared proxies over real inputs; their ledger verdicts live in
              composite_registry and the payload's per-name provenance tags (AMENDED 2026-09-21,
              attr-satmaps-proxy-outcome-20260921-203: ACCUM / THRUST / base-tightness RMV carry
              ledger APPROVALS from the proxy-outcome study; COIL is INSUFFICIENT - no measured
              separation - so the cluster still reads composite_state "fixture"). The NAME screen
              states that provenance next to the strip.
       EP   : the E1 event store carries an EP anchor for the name (window.RTS_EVENTS.cohort[sym].ep).
       IPO  : the E1 store marks the name a fresh listing (cohort[sym].listing.is_ipo).
       deal : the E1 store carries a deals-feed row for the name (cohort[sym].deals.length).
     An unknown name / unknown state / missing store yields [] — the strip then states its reason.
     Nothing here is a trigger, a score or a suggestion. */
  function guruStatesOf(sym) {
    var out = [];
    var u = sym ? unitBy(sym) : null;
    var e = (sym && window.RTS_EVENTS && window.RTS_EVENTS.cohort) ? window.RTS_EVENTS.cohort[sym] : null;
    if (u && u.composites && u.composites.coil != null && u.composites.coil >= 55) out.push('coil');
    if (e && e.ep) out.push('EP');
    if (e && e.listing && e.listing.is_ipo) out.push('IPO');
    if (e && e.deals && e.deals.length) out.push('deal');
    return out;
  }

  function renderDossier() {
    var card = $('dossier-card');
    var ev = $('dossier-evidence');
    card.textContent = ''; ev.textContent = '';
    card.className = 'unit-card';
    /* UX audit 2026-09-21 (X1): quick-nav for the long Name screen — jump to facts / chart &
       sheets / guru tips. Additive chrome; nothing about the evidence layout changes. */
    (function () {
      var scr = document.getElementById('screen-dossier');
      if (!scr) return;
      var old = scr.querySelector('.dx-nav');
      if (old) old.remove();
      var nav = make('nav', 'gg-nav dx-nav');
      nav.setAttribute('aria-label', 'Jump within the Name screen');
      [['dossier-card', 'facts'], ['dossier-evidence', 'chart & sheets'], ['guru-dossier', 'guru tips']].forEach(function (p) {
        var b = make('button', 'gg-chip');
        b.type = 'button';
        b.textContent = p[1];
        b.addEventListener('click', function () {
          var t = document.getElementById(p[0]);
          if (t) t.scrollIntoView({ block: 'start' });
        });
        nav.appendChild(b);
      });
      scr.insertBefore(nav, scr.firstChild);
    })();
    /* P0.3 (audit §P0-3): the three names in hand are the switcher above the band. */
    if (DeskP0) DeskP0.renderNameSwitcher();
    /* V28 GURU FILE: the dossier strip mounts BEFORE the pinned/empty split, so the no-name state
       still states its reason instead of showing nothing. States come from the frozen stores
       (guruStatesOf); the module renders only tips whose applies_to matches them. */
    if (DeskGuru) DeskGuru.renderDossierStrip($('guru-dossier'), guruStatesOf(state.pinned));
    /* V31 SIGNAL LAYER (attr-satmaps-v31-signals-20260921-198): the compiled signals for this
       name - each one a deterministic predicate over the frozen stores, cited to its vault tip.
       Display-only until promoted; state-driven lamps, killed under reduced motion. */
    if (DeskGuru && DeskGuru.renderSignalsBlock) DeskGuru.renderSignalsBlock($('guru-signals'), state.pinned);
    if (!state.pinned) {
      card.appendChild(make('p', 'prose', 'No unit pinned. Click a unit on the campaign map \u2014 or double-click it \u2014 to open its dossier.'));
      /* the empty state is still a T0 slot: the route contract does not depend on a subject
         existing, and a direct link to an unknown unit says so instead of showing nothing. */
      appendPinnedTiers(card, 'dossier');
      return;
    }
    var u = unitBy(state.pinned);
    if (!u) return;
    var pricePaneNode = null;
    var v = verdictOf(u);
    /* V00A clause 11: the dossier wears the same honest state the row and the node wear.
       V26: it also carries the source condition as accessible text, and its resolved plan evidence
       with the same provenance token as the card, the Live Watch row and the AAR. */
    card.setAttribute('data-honest-state', u.honest || 'none');
    card.setAttribute('data-data-state', u.dataState || 'AVAILABLE');
    card.setAttribute('aria-label', 'Unit card \u2014 ' + u.symbol + '. ' + stateSentence(u));
    var cardPlan = state.plans[u.symbol];
    if (cardPlan && cardPlan.replayOutcome) {
      card.setAttribute('data-execution-state', cardPlan.replayOutcome.executionState);
      card.setAttribute('data-execution-evidence', cardPlan.replayOutcome.executionEvidence);
      card.setAttribute('data-provenance', cardPlan.replayOutcome.provenanceToken || '');
      card.setAttribute('aria-label', card.getAttribute('aria-label') + ' execution evidence ' +
        cardPlan.replayOutcome.executionEvidence + ', executionState ' + cardPlan.replayOutcome.executionState + '.');
    } else {
      card.removeAttribute('data-execution-state');
      card.removeAttribute('data-execution-evidence');
      card.removeAttribute('data-provenance');
    }
    if (u.honest && u.honest !== 'none') card.className += ' hs-' + u.honest;

    /* P0.3: the full OHLC chart and the ENTRY/EXIT sheet sit ABOVE the prose — the reader
       meets the price first and the argument second. Provenance stays below. */
    if (DeskP0) {
      pricePaneNode = pricePane(u);
      ev.appendChild(pricePaneNode);
      ev.appendChild(DeskP0.nameSheet(u, rerenderPlan));
    }

    var head = make('div', 'uc-head');
    head.appendChild(make('h2', 'uc-sym', u.symbol));
    head.appendChild(make('span', 'uc-ind', u.industry));
    card.appendChild(head);

    card.appendChild(t0Slot(u, 'dossier', v));

    var tags = make('div', 'uc-tags');
    tags.appendChild(eligibilityChip(u));
    if (state.plans[u.symbol]) {
      var pt = state.plans[u.symbol];
      var at2 = make('span', 'tag', 'PLAN LOCKED (' + pt.planType + ') \u2014 execution evidence UNAVAILABLE');
      at2.setAttribute('data-plan-tag', pt.planType);
      tags.appendChild(at2);
    }
    if (u.ineligible) tags.appendChild(make('span', 'tag hazard', 'INELIGIBLE'));
    (u.setups || []).forEach(function (s) { tags.appendChild(make('span', 'tag setup', s)); });
    if (u.insufficient) tags.appendChild(make('span', 'tag thin', 'INSUFFICIENT HISTORY'));
    (u.composites ? [] : []).forEach(function () {});
    tags.appendChild(make('span', 'tag fixture', 'COIL/ACCUM FIXTURE'));
    if (u.watched) tags.appendChild(make('span', 'tag', 'WATCHED BY YOU'));
    /* V27 (D3): the young honest state is a BADGE carrying its own basis on the card face - the
       stored session count against the 200 the 200DMA verdict needs. A separate source-completeness
       state, never merged into the verdict or the eligibility axis (V00E clause 11). */
    if (u.honest === 'young' && u.hist_sessions !== null && u.hist_sessions !== undefined) {
      var yTag = make('span', 'tag young', 'YOUNG \u00b7 ' + u.hist_sessions + '/200 sessions');
      yTag.setAttribute('data-component', 'honest-badge');
      yTag.setAttribute('data-honest-state', 'young');
      yTag.setAttribute('data-data-state', u.dataState || 'AVAILABLE');
      yTag.setAttribute('data-basis', u.hist_sessions + ' stored sessions < the 200 the 200DMA verdict needs');
      yTag.title = 'young base: ' + u.hist_sessions + ' stored sessions against the 200 the 200DMA verdict needs (' +
        (u.above200 === null ? 'above200 is null' : 'above200 ' + u.above200) +
        '). A separate source-completeness state: never merged into pass or fail (V00E clause 11).';
      tags.appendChild(yTag);
    }
    card.appendChild(tags);

    /* V27 (D8): "why isn't this name in tonight's hand?" - answered for the name the reader opened,
       from facts the payload already holds (roster membership, base depth, the insufficient /
       ineligible flags, the coiled step of the cohort trail) plus the declared roster rule. No rank
       is recomputed, no reason is invented, and it is a filter explanation, never a verdict. */
    var handGate = handGateOf(u);
    var gateLine = make('p', 'hand-gate');
    gateLine.setAttribute('data-component', 'hand-gate');
    gateLine.setAttribute('data-hand-gate', handGate.state);
    gateLine.title = handGate.title;
    gateLine.appendChild(make('b', null, handGate.label + ' '));
    gateLine.appendChild(txt(handGate.text));
    card.appendChild(gateLine);

    /* V30: the stretch lens line on the NAME card face. Display-only: it states how stretched the
       name is from the anchors the chart already draws, it never filters or ranks it, and it is
       NOT inside the T0 glance slot (which stays the three frozen glance keys). */
    var stretchLine = stretchLensLine(u);
    if (stretchLine) card.appendChild(stretchLine);

    /* the 380x90 price portrait was removed (2026-09-20, owner): the same frozen closes
       already render as OHLC bars in the price pane beside this card — one fact, one home.
       The map scout card keeps its small portrait (different surface, no chart there). */

    var sb = make('div', 'statblock');
    [['pivot', u.base_hi, 2], ['stop', u.base_lo, 2], ['target', null, 2]].forEach(function (t) {
      var stat = make('div', 'stat');
      stat.setAttribute('data-stat', t[0]);
      if (t[0] === 'target') stat.setAttribute('data-component', 'risk');
      stat.appendChild(make('span', 'k', t[0]));
      if (t[0] === 'target') {
        stat.appendChild(make('span', 'v null', '\u2014'));
        stat.title = 'no target: sizing needs an approved risk policy (' + NO_POLICY + ')';
      } else {
        var f = field(t[1], t[2]);
        stat.appendChild(make('span', 'v' + (f.isNull ? ' null' : ''), f.text));
        if (f.isNull) stat.title = NULL_REASON;
      }
      sb.appendChild(stat);
    });
    /* normalized risk + gap exposure as declared components (V00C clause 1/5). Normalized
       risk = stop width in % and ADR; gap exposure is presented honestly as UNKNOWABLE
       before the session — an adverse gap fills at the open, and its size cannot be
       computed at decision time. Neither is a sizing claim. */
    var swPct = null, swAdr = null;
    if (u.base_hi !== null && u.base_lo !== null && u.px !== null) {
      swPct = (u.base_hi - u.base_lo) / u.base_hi * 100;
      if (u.atrp20 !== null && u.atrp20 > 0) swAdr = (u.base_hi - u.base_lo) / (u.px * u.atrp20 / 100);
    }
    var sw = make('div', 'stat');
    sw.setAttribute('data-stat', 'stop-width');
    sw.setAttribute('data-component', 'normalized-risk');
    sw.appendChild(make('span', 'k', 'stop width'));
    if (swPct === null) {
      sw.appendChild(make('span', 'v null', '\u2014'));
      sw.title = NULL_REASON;
    } else {
      sw.appendChild(make('span', 'v', swPct.toFixed(1) + '%' + (swAdr === null ? '' : ' \u00b7 ' + swAdr.toFixed(1) + ' ADR')));
      sw.title = 'geometry: (pivot \u2212 stop) / pivot, and the same width in ADR units from ' +
        'the stored ATR%20. A width number, not an approved stop.';
    }
    sb.appendChild(sw);
    var gap = make('div', 'stat');
    gap.setAttribute('data-stat', 'gap-exposure');
    gap.setAttribute('data-component', 'gap-exposure');
    gap.appendChild(make('span', 'k', 'gap'));
    var gv = make('span', 'v null', '\u2014');
    gv.title = 'Adverse gap exposure is unknowable at decision time: a gap through the stop ' +
      'fills at the open, and the open does not exist yet (V00E honest-state contract).';
    gap.appendChild(gv);
    gap.title = gv.title;
    sb.appendChild(gap);
    card.appendChild(sb);

    var ver = make('p', 'verdict', v.line);
    ver.setAttribute('data-verdict', v.v);
    card.appendChild(ver);

    var acts = make('div', 'uc-actions');
    /* same gate as the command bar (P0.2): a cracked card or an incomplete ENTRY/EXIT sheet
       disables ACT here too — one decision grammar wherever the buttons appear. */
    var actGate = DeskP0 ? DeskP0.actGate(u) : { ready: false, title: '' };
    var cardEvalD = window.DeskGameplay ? window.DeskGameplay.evaluateCard(u) : { isCracked: false, reason: '' };
    ['watch', 'act', 'skip'].forEach(function (a) {
      var b = make('button', 'cmdbtn ' + a, a.toUpperCase());
      b.setAttribute('data-cmd', a);
      if (u.ineligible) {
        b.disabled = true;
        b.title = 'ineligible: ' + u.ineligible;
      } else if (a === 'act' && cardEvalD.isCracked) {
        b.disabled = true;
        b.title = cardEvalD.reason;
      } else if (a === 'act' && !actGate.ready) {
        b.disabled = true;
        b.title = actGate.title;
      } else {
        b.disabled = false;
      }
      b.addEventListener('click', function () { command(a, u.symbol); });
      acts.appendChild(b);
    });
    card.appendChild(acts);

    /* evidence: support AND contrary AND invalidation are co-located, always (spec §9) */
    var support = [];
    support.push('RS63 percentile ' + field(u.rs63_pctile, 1).text + ' within ' + u.industry +
      (u.industry_rank ? ' (rank ' + u.industry_rank.rank_within_industry + ' of ' + u.industry_rank.industry_universe_size + ')' : ' (rank \u2014)'));
    if (u.base_hi !== null && u.base_lo !== null) support.push('stored base ' + u.base_lo + ' \u2013 ' + u.base_hi + ' (' + field(u.base_depth_pct, 1).text + '% deep)');
    if (u.setups && u.setups.length) support.push('detector tags: ' + u.setups.join(', '));

    var contrary = [];
    contrary.push('environment is ' + D.regime.regime + ' / ' + D.regime.substate.toLowerCase() +
      ' \u2014 breadth ' + D.regime.breadth_above50 + '% above the 50DMA');
    if (u.accel5 !== null && u.accel5 < 0) contrary.push('5-day RS acceleration is negative (' + u.accel5 + 'pp): momentum is fading, not building');
    if (u.dist_hi !== null && u.dist_hi < -15) contrary.push('sits ' + Math.abs(u.dist_hi) + '% below its 52-week high');
    if (u.adtv_cr !== null && u.adtv_cr < 1) contrary.push('thin turnover (' + u.adtv_cr + ' Cr) \u2014 size would be capped by liquidity');
    if (u.ineligible) contrary.push('surveillance state: ' + u.ineligible);

    var unknowns = [];
    Object.keys(u.nullFields || {}).forEach(function (f) { unknowns.push(f + ' \u2014 ' + NULL_REASON); });
    if (u.insufficient) unknowns.push('percentile and rank \u2014 ' + u.insufficient);
    unknowns.push('size \u2014 ' + NO_POLICY + ' (build-graph V91)');
    unknowns.push('COIL / ACCUM / THRUST \u2014 proxy formulas over real inputs; exact experiment versions + ledger verdicts on each bar chip (nothing promoted)');

    /* four named blocks, each a stable container with its own id so a component fixture can be
       rendered and asserted on its own instead of as "the whole dossier screen" (V00C clause 4). */
    function block(cls, title, items, id, component) {
      var sec = make('section', 'ev-block ' + cls);
      sec.id = id;
      sec.setAttribute('data-component', component);
      sec.setAttribute('data-block', cls);
      sec.appendChild(make('h3', 'block-h ' + cls, title));
      var ul = make('ul', 'lines');
      ul.style.listStyle = 'none'; ul.style.padding = '0'; ul.style.margin = '0';
      items.forEach(function (i) { ul.appendChild(make('li', 'prose', i)); });
      sec.appendChild(ul);
      ev.appendChild(sec);
      return sec;
    }
    block('support', 'Supporting evidence', support, 'evidence-support', 'evidence-support');
    block('counter', 'Contrary evidence \u2014 always shown beside support', contrary,
      'evidence-counter', 'evidence-counter');
    block('inval', 'Invalidation and plan', [
      'Conditional plan: entry only above the stored pivot ' + field(u.base_hi, 2).text + '; a close back below ' + field(u.base_lo, 2).text + ' voids the base.',
      'Invalidation recorded on ' + D.session + ' at turn ' + (state.turn + 1) + ' \u2014 this is a conditional next-session plan, not a live signal.',
      'Adverse gap risk is real: a gap through the stop fills at the open, not at the stop. No displayed value is a guaranteed maximum loss.'
    ], 'evidence-invalidation', 'invalidation');
    block('unknown', 'Unknowns \u2014 never smoothed', unknowns, 'dossier-unknowns', 'missingness');
    /* the two expandable tiers sit below the chart in the evidence column: bars + plan verdict
       (T1), then the raw fields behind them (T2), then the chart's provenance footnote. */
    ev.appendChild(t1Slot(u, 'dossier', v));
    ev.appendChild(t2Slot(u, 'dossier'));
    var mgrid = metricGrid(u);
    if (mgrid) ev.appendChild(mgrid);
    if (pricePaneNode && pricePaneNode.provenanceNode) ev.appendChild(pricePaneNode.provenanceNode);
  }

  function renderQuadrant() {
    if (window.DeskGameplay && window.DeskGameplay.renderQuadrant) {
      window.DeskGameplay.renderQuadrant({
        state: state,
        D: D,
        units: units,
        qsa: qsa,
        contextStrip: contextStrip,
        compositeBars: compositeBars,
        fxRow: fxRow,
        fact: fact,
        txt: txt,
        numFact: numFact,
        familyData: familyData,
        rerender: renderQuadrant
      });
    }
  }

  function renderDispatch() {
    var letter = $('letter');
    letter.textContent = '';
    var d = D.dispatch;

    /* REVIEW records attention: a revealed decision presented here becomes REVIEWED. This is
       attention only and never folds evidence quality into it (V00E: reviewState is separate
       from dataState, and a MISSING or STALE subject can be fully reviewed). */
    if (state.workflow === 'review') {
      state.decisions.forEach(function (dec) {
        if (dec.revealState) dec.reviewState = 'REVIEWED';
      });
    }
    /* V12 acceptance 4: an intentional no-trade night is a COMPLETE night. Decisions
       recorded, zero plans armed, review reached: that is an outcome, not an omission. */
    var noTradeIntentional = state.workflow === 'review' && state.decisions.length > 0 &&
      !state.decisions.some(function (d0) { return d0.action === 'act'; });

    letter.appendChild(make('h2', null, 'Dispatch \u2014 turn ' + (state.turn + 1)));
    letter.appendChild(make('p', 'salutation', 'from the scout \u00b7 session ' + D.session + ' \u00b7 regime ' + D.regime.regime));
    letter.appendChild(make('p', 'lede', d.headline));
    if (noTradeIntentional) {
      var nt = make('div', 'no-trade-complete');
      nt.setAttribute('data-notrade', 'intentional');
      nt.appendChild(make('b', null, 'NO TRADE \u2014 INTENTIONAL. '));
      nt.appendChild(txt(state.decisions.length + ' decision' + (state.decisions.length > 1 ? 's' : '') +
        ' recorded, 0 plans armed. Sitting in cash is the position; this night is complete.'));
      letter.appendChild(nt);
    }
    letter.appendChild(make('p', 'salutation', state.dispatchPlain ? 'plain mode: numbers, no colour' : 'every sentence is a join of payload fields'));

    /* the Dispatch's disclosure slots for the pinned unit: T0 glance, T1 bars + plan verdict,
       T2 the raw fields the letter's sentences are joined from. */
    var tiers = make('div', 'letter-tiers');
    tiers.id = 'dispatch-tiers';
    appendPinnedTiers(tiers, 'dispatch');
    letter.appendChild(tiers);

    var ul = make('ul', 'lines');
    d.lines.forEach(function (l) {
      var li = document.createElement('li');
      li.setAttribute('data-unit', l.symbol);
      /* V00E clause 11: the dispatch line carries the same honest state its subject wears */
      var lu = unitBy(l.symbol);
      li.setAttribute('data-honest-state', lu ? (lu.honest || 'none') : 'none');
      li.setAttribute('data-data-state', lu ? (lu.dataState || 'AVAILABLE') : 'AVAILABLE');
      if (lu && lu.honest && lu.honest !== 'none') li.className += ' hs-' + lu.honest;
      li.appendChild(make('span', 'lsym', l.symbol));
      li.appendChild(txt(l.text));
      /* V26: the line states the subject's source condition in words for assistive tech and on
         hover - the same sentence every other surface carries, never a colour-only mark. */
      if (lu) {
        li.title = stateSentence(lu);
        li.appendChild(make('span', 'sr-only', ' ' + stateSentence(lu)));
      }
      var u = unitBy(l.symbol);
      if (u) {
        var v = verdictOf(u);
        var t1 = make('details', 'tier t1');
        t1.setAttribute('data-tier', 't1');
        t1.setAttribute('data-route', 'dispatch');
        t1.open = state.density === 'pro';
        var s1 = document.createElement('summary');
        s1.appendChild(txt('plan verdict + composite bars'));
        t1.appendChild(s1);
        var b1 = make('div', 'tier-body');
        b1.appendChild(fxRow([{ label: 'plan', node: fact('plan-verdict', v.line, false) }]));
        b1.appendChild(compositeBars(u));
        t1.appendChild(b1);
        li.appendChild(t1);

        var t2 = make('details', 'tier t2');
        t2.setAttribute('data-tier', 't2');
        t2.setAttribute('data-route', 'dispatch');
        var s2 = document.createElement('summary');
        s2.appendChild(txt('the raw fields this sentence is joined from'));
        t2.appendChild(s2);
        var b2 = make('div', 'tier-body');
        var g = make('div', 'fx-grid');
        [['base_hi', 'pivot (base hi)', 2], ['base_lo', 'base lo', 2], ['rvol20', 'rVol20', 2],
         ['rs63_pctile', 'RS63 pctile', 1], ['dist_pivot_pct', 'to pivot %', 2],
         ['hist_sessions', 'sessions', 0]].forEach(function (t) {
          var f = field(u[t[0]], t[2]);
          var cell = make('div', 'fx-cell');
          cell.appendChild(make('span', 'fx-k', t[1]));
          cell.appendChild(fact(t[0], f.text, f.isNull, f.reason));
          g.appendChild(cell);
        });
        var rank = make('div', 'fx-cell');
        rank.appendChild(make('span', 'fx-k', 'industry rank'));
        rank.appendChild(fact('industry_rank',
          u.industry_rank ? u.industry_rank.rank_within_industry + ' of ' +
            u.industry_rank.industry_universe_size : '\u2014',
          !u.industry_rank, 'no rank in the source store'));
        g.appendChild(rank);
        b2.appendChild(g);
        b2.appendChild(make('p', 'fx-note',
          'a null field says \u201cunknown\u201d and is never smoothed. Percentile and rank are ' +
          'withheld below 21 sessions.'));
        t2.appendChild(b2);
        li.appendChild(t2);
      }
      ul.appendChild(li);
    });
    if (!d.lines.length) ul.appendChild(make('li', 'quad-null', '\u2014 no roster tonight (no-trade state)'));
    letter.appendChild(ul);

    letter.appendChild(make('p', 'prose', d.plan));

    var wo = make('p', 'watchout');
    wo.appendChild(make('b', null, 'Watch out for: '));
    wo.appendChild(txt('environment is ' + D.regime.regime + ' \u2014 ' + D.regime.substate.toLowerCase() +
      ', breadth ' + D.regime.breadth_above50 + '%. Adverse gaps fill at the open, not at the stop. ' +
      'Activity is a proxy for participation, not proof of institutional intent.'));
    letter.appendChild(wo);

    letter.appendChild(make('p', 'signoff', '\u2014 scout, ' + D.session + '. Template engine over payload fields only; a null field says \u201cunknown\u201d.'));

    var ob = make('div', 'order-block');
    ob.appendChild(make('h3', null, 'Copy-paste order block'));
    var pre = make('pre');
    pre.setAttribute('data-order-block', 'true');
    var u = state.pinned ? unitBy(state.pinned) : null;
    pre.textContent = u
      ? (u.symbol + ' \u2014 BUY above ' + field(u.base_hi, 2).text + ' \u2014 SL ' + field(u.base_lo, 2).text +
         ' \u2014 QTY ' + '\u2014' + ' (' + NO_POLICY + ')')
      : '\u2014 pin a unit to build its order line. Quantity is withheld: ' + NO_POLICY + '.';
    ob.appendChild(pre);
    letter.appendChild(ob);

    /* passed / rejected / journal — all exportable (spec §9 cherry-picking) */
    var passed = state.decisions.filter(function (x) { return x.action === 'skip'; });
    /* Rejected set: one row per unit, carrying the strongest reason that applies.
       A unit that is ineligible for surveillance is never filed under a softer reason. */
    var rejectedMap = {};
    function reject(symbol, reason, rank) {
      var prev = rejectedMap[symbol];
      if (!prev || rank > prev.rank) rejectedMap[symbol] = { symbol: symbol, reason: reason, rank: rank };
    }
    D.units.forEach(function (u) {
      if (u.base_depth_pct === null || u.base_depth_pct > 30) {
        reject(u.symbol, 'base deeper than the 30% readiness line', 1);
      }
    });
    units().forEach(function (u) {
      if (u.insufficient) reject(u.symbol, u.insufficient, 2);
      if (u.ineligible) reject(u.symbol, u.ineligible, 3);
    });
    var rejected = Object.keys(rejectedMap).map(function (k) { return rejectedMap[k]; })
      .sort(function (a, b) { return b.rank - a.rank || a.symbol.localeCompare(b.symbol); });

    var pb = $('passed-block');
    pb.textContent = '';
    pb.appendChild(make('h3', 'block-h support', 'Passed opportunities (' + passed.length + ')'));
    if (!passed.length) pb.appendChild(make('p', 'prose', '\u2014 none passed tonight'));
    passed.forEach(function (p) {
      var row = make('div', 'journal-entry');
      row.setAttribute('data-passed', p.symbol);
      row.appendChild(make('span', 'jt', 'turn ' + (p.turn + 1)));
      row.appendChild(make('span', null, p.symbol));
      var a = make('span', 'ja', 'skip');
      a.setAttribute('data-a', 'skip');
      row.appendChild(a);
      pb.appendChild(row);
    });

    var rb = $('rejected-block');
    rb.textContent = '';
    rb.appendChild(make('h3', 'block-h counter', 'Rejected by the prototype rule (' + rejected.length + ')'));
    if (!rejected.length) rb.appendChild(make('p', 'prose', '\u2014 nothing rejected'));
    rejected.forEach(function (r) {
      var row = make('div', 'journal-entry');
      row.setAttribute('data-rejected', r.symbol);
      row.appendChild(make('span', 'jt', r.symbol));
      row.appendChild(make('span', null, r.reason));
      rb.appendChild(row);
    });

    /* one journal block per render: the block is rebuilt and the previous one removed, so a
       re-render on this route cannot accumulate duplicate journals (a defect the V00E
       review-state check caught: re-rendering under a fixture switch doubled the marks). */
    var oldJournal = $('dispatch-journal');
    if (oldJournal) oldJournal.remove();
    var jb = make('div', 'side-block');
    jb.id = 'dispatch-journal';
    jb.appendChild(make('h3', 'block-h', 'Journal \u2014 tonight\u2019s quests (' + state.journal.length + ')'));
    if (!state.journal.length) jb.appendChild(make('p', 'prose', '\u2014 no decisions recorded yet'));
    state.journal.forEach(function (j) {
      var row = make('div', 'journal-entry');
      row.setAttribute('data-journal', j.symbol + '@' + j.turn);
      /* V26: the row is keyed by the record's uid where one exists, so a surface reader (and the
         matrix) can tie ONE journal row to ONE append-only record instead of a symbol-and-turn pair. */
      if (j.uid || (state.decisions.filter(function (dec0) {
        return dec0.symbol === j.symbol && dec0.turn === j.turn;
      })[0] || {}).uid) {
        row.setAttribute('data-journal-uid', j.uid ||
          state.decisions.filter(function (dec0) { return dec0.symbol === j.symbol && dec0.turn === j.turn; })[0].uid);
      }
      /* reviewState is attention, shown as text next to the entry — never folded into the
         evidence states of the subject (V00E contract) */
      var rec = state.decisions.filter(function (dec) {
        return dec.symbol === j.symbol && dec.turn === j.turn;
      })[0];
      if (rec) {
        row.setAttribute('data-review-state', rec.reviewState);
        row.appendChild(make('span', 'jt', rec.reviewState));
      }
      row.appendChild(make('span', 'jt', 'turn ' + (j.turn + 1)));
      row.appendChild(make('span', null, j.symbol + ' \u2014 ' + j.note));
      var a = make('span', 'ja', j.action);
      a.setAttribute('data-a', j.action);
      row.appendChild(a);
      /* V15 acceptance 4: the AAR describes the historical outcome's evidence state
         and issues NO executable instruction - it is a review sentence, not an order. */
      var recAAR = state.decisions.filter(function (dec) {
        return dec.uid && j.uid ? dec.uid === j.uid : (dec.symbol === j.symbol && dec.turn === j.turn);
      })[0];
      if (recAAR && recAAR.revealState) {
        var rs = recAAR.revealState;
        var aar = make('div', 'aar-line');
        aar.setAttribute('data-aar', 'recorded');
        /* V26: the AAR is the replay mechanics surface — it carries the SAME evidence, execution
           state, source data condition and provenance token every other surface carries. The
           record is read, never rewritten: no field of the pre-reveal decision is touched. */
        aar.setAttribute('data-execution-evidence', rs.executionEvidence);
        if (rs.executionState) aar.setAttribute('data-execution-state', rs.executionState);
        if (rs.dataState) aar.setAttribute('data-data-state', rs.dataState);
        if (rs.provenanceToken) aar.setAttribute('data-provenance', rs.provenanceToken);
        aar.appendChild(txt('AAR: historical outcome evidence ' + rs.executionEvidence +
          (rs.executionState ? ' \u00b7 executionState ' + rs.executionState : '') +
          (rs.dataState ? ' \u00b7 source dataState ' + rs.dataState : '') +
          ' (' + rs.reason + '). ' +
          (rs.provenance ? rs.provenance + '. ' : '') +
          'Stance at decision: ' + (recAAR.stance || 'unrecorded') +
          '. Review ends here \u2014 no instruction is issued.'));
        row.appendChild(aar);
      }
      jb.appendChild(row);
    });
    var ex = make('button', 'tbtn', 'export decisions');
    ex.setAttribute('data-export', 'true');
    ex.addEventListener('click', function () {
      var pre2 = make('pre');
      pre2.setAttribute('data-export-out', 'true');
      pre2.textContent = JSON.stringify({ session: D.session, decisions: state.decisions, journal: state.journal, rejected: rejected, passed: passed }, null, 1);
      jb.appendChild(pre2);
      announce('decisions exported');
    });
    jb.appendChild(ex);
    rb.parentNode.appendChild(jb);
    if (DeskC && DeskC.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED &&
        window.DeskGameplay && window.DeskGameplay.renderDisciplineScorecard) {
      window.DeskGameplay.renderDisciplineScorecard(state);
    }
  }

  /* ------------------------------------------------------------------ map */
  /* V14 acceptance 1: one context strip shared by the context surfaces (quadrant, map).
     Same session, turn, regime, hand size and pinned selection as the working surfaces -
     context is a mirror of working state, never a rival source of truth. */
  function contextStrip() {
    var el = make('div', 'context-strip');
    el.setAttribute('data-component', 'context-strip');
    el.setAttribute('data-session', D.session);
    el.setAttribute('data-turn', String(state.turn));
    el.setAttribute('data-pinned', state.pinned || '');
    el.setAttribute('data-regime', D.regime.regime);
    var n = 0;
    (D.cohort_trail && D.cohort_trail.steps || []).forEach(function (s) {
      if (s.key === 'roster') n = s.count;
    });
    el.setAttribute('data-hand-n', String(n || D.roster.length));
    el.setAttribute('data-cohort-n', String(D.units ? D.units.length : 0));
    el.appendChild(txt('session ' + D.session + ' \u00b7 turn ' + (state.turn + 1) + ' \u00b7 regime ' +
      D.regime.regime + ' \u00b7 hand ' + (n || D.roster.length) + ' of ' +
      (D.units ? D.units.length : 0) + ' candidates' + (state.pinned ? ' \u00b7 pinned ' + state.pinned : '')));
    return el;
  }

  function rsTone(rs) {
    return window.DeskP0 ? window.DeskP0.rsTone(rs) : (rs == null ? '0' : '2');
  }

  /* P0.1 (audit §P0-1): the theme surface is the searched, grouped RS matrix built in
     modules/desk_p0.js — one implementation, and the atlas is no longer the visible
     theme surface. The rail keeps showing the persistent selection. */
  function renderThemeHeat() {
    if (DeskP0) { DeskP0.drawThemes(); return; }
    var host = $('theme-heat');
    if (host) host.textContent = 'the theme matrix module is not loaded';
  }

  /* The rail's theme block: summary -> constituents -> the CARD keeps its own slot below.
     Constituents are listed only after the explicit SHOW CONSTITUENTS command, and every
     row is a real payload symbol with its real percentile. */
  function themeRail() {
    var s = state.selTheme;
    if (!s) return null;
    var sec = make('section', 'rail-theme');
    sec.setAttribute('data-rail-theme', s.id);
    var head = make('h4', 'rail-h', s.name + ' \u00b7 RS63 ' + DeskP0.rsLong(s.rs) + ' pp');
    sec.appendChild(head);
    var dl = make('dl', 'kv');
    kv(dl, 'sector', s.parent, false);
    kv(dl, 'median RS63 pp', s.rs === null ? '\u2014' : String(s.rs), s.rs === null);
    kv(dl, 'constituents', String(s.members.length), false);
    kv(dl, 'turnover Cr', s.turnover === null || s.turnover === undefined ? '\u2014' : String(s.turnover), s.turnover === null || s.turnover === undefined);
    kv(dl, 'with setup', s.withSetup === null || s.withSetup === undefined ? '\u2014' : s.withSetup + ' of ' + s.members.length, s.withSetup === null || s.withSetup === undefined);
    sec.appendChild(dl);
    if (state.showConstituents) {
      var h = make('h4', 'rail-h', 'Constituents (' + s.members.length + ')');
      sec.appendChild(h);
      var ul = make('ul', 'qlist rail-constituents');
      s.members.forEach(function (sym) {
        var u = unitBy(sym);
        var li = make('li');
        li.setAttribute('data-constituent', sym);
        li.setAttribute('tabindex', '0');
        li.setAttribute('role', 'button');
        li.appendChild(make('span', 'qsym', sym));
        li.appendChild(make('span', 'qval', u && u.rs63_pctile !== null ? field(u.rs63_pctile, 1).text + ' pctile' : '\u2014'));
        li.addEventListener('click', function () {
          state.pinned = sym;
          renderInspector();
          announce('pinned ' + sym);
        });
        ul.appendChild(li);
      });
      sec.appendChild(ul);
    } else {
      sec.appendChild(make('p', 'why', s.members.length + ' constituents held back: press SHOW CONSTITUENTS ' +
        'on the Themes band to list them here. Nothing is listed unasked.'));
    }
    return sec;
  }

  function renderMap() {
    var us = unitsInScope(state.level, state.drill);
    var terrs = territoriesAtTurn(state.turn, state.level, state.drill);
    var svg = $('atlas');
    var oldStrip = document.querySelector('#screen-map [data-component="context-strip"], #screen-quadrant [data-component="context-strip"]');
    if (oldStrip) oldStrip.remove();
    svg.parentNode.insertBefore(contextStrip(), svg);
    window.RTSAtlas.render(svg, {
      svg: svg, territories: terrs, units: us, lens: state.lens,
      level: state.level, drill: state.drill,
      focus: state.focusTerr, pinned: state.pinned, compare: state.compare
    });
    renderThemeHeat();
    /* V00A clause 11: settlements wear the same honest state their row and card wear. Done
       here, not in the atlas, because a fixture change re-renders without rebuilding the DOM
       (the atlas's structural key only covers geometry identity). One writer. */
    qsa('#atlas .node[data-unit]').forEach(function (n) {
      var nu = unitBy(n.getAttribute('data-unit'));
      n.setAttribute('data-honest', nu && nu.honest ? nu.honest : 'none');
    });
    qsa('.lens-switch button').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-lens') === state.lens ? 'true' : 'false');
    });
    var stateAtTurn = state.turn < D.sessions.length - 1 ? D.sessions[state.turn] : D.session;
    $('map-note').textContent = (state.lens === 'iso'
      ? 'height & hatch = terrain strength \u00b7 '
      : 'hatch = terrain strength \u00b7 ') +
      'ranked at ' + stateAtTurn + ' \u00b7 fog = unscouted / withheld \u00b7 ' +
      us.length + ' settlements in ' + terrs.length + ' territories';
    renderCrumbs(terrs);
    renderTrail(us, terrs);
    renderDock(us);
    renderCandidateList(us);
    renderInspector();
  }

  function renderCrumbs(terrs) {
    var nav = $('crumbs');
    nav.textContent = '';
    var home = make('button', 'crumb' + (state.level === 'industry' ? ' on' : ''), 'all themes');
    home.setAttribute('data-crumb', 'root');
    home.setAttribute('aria-current', state.level === 'industry' ? 'true' : 'false');
    home.addEventListener('click', function () { drillTo(null); });
    nav.appendChild(home);

    if (state.level === 'sub' && state.drill) {
      var t = D.territories.filter(function (x) { return x.id === state.drill; })[0];
      nav.appendChild(make('span', 'crumb-sep', '\u203a'));
      var leaf = make('button', 'crumb on', t ? t.name : state.drill);
      leaf.setAttribute('data-crumb', 'leaf');
      leaf.setAttribute('aria-current', 'true');
      nav.appendChild(leaf);
      var back = make('button', 'crumb-back', '\u2190 back to all themes');
      back.setAttribute('data-crumb', 'back');
      back.addEventListener('click', function () { drillTo(null); });
      nav.appendChild(back);
    } else {
      nav.appendChild(make('span', 'crumb-hint', 'double-click a territory to open its sub-industries'));
    }
  }

  function drillTo(terrId) {
    state.drill = terrId;
    state.level = terrId ? 'sub' : 'industry';
    state.focusTerr = null;
    stopPlay();
    renderMap();
    announce(terrId
      ? 'drilled into sub-industries of ' + (D.territories.filter(function (t) { return t.id === terrId; })[0] || {}).name
      : 'back to all themes');
  }

  /* ---- the territory half of the grammar, in ONE place so the pointer and the keyboard paths
     cannot drift apart (V00C §1: click/Enter = select, double-click/Shift+Enter = drill) ---- */
  function toggleTerritory(tid) {
    state.focusTerr = state.focusTerr === tid ? null : tid;
    window.RTSAtlas.update({ svg: $('atlas'), focus: activeFocus(), pinned: state.pinned, compare: state.compare });
    renderTrail(unitsInScope(state.level, state.drill), territoriesAtTurn(state.turn, state.level, state.drill));
    renderCandidateList(unitsInScope(state.level, state.drill));
    renderInspector();
    announce(state.focusTerr ? 'selected ' + tid : 'cleared theme selection');
  }

  function openTerritory(tid) {
    var pool = state.level === 'sub'
      ? (D.territories.filter(function (t) { return t.id === state.drill; })[0] || { sub_territories: [] }).sub_territories
      : D.territories;
    var t = (pool || []).filter(function (x) { return x.id === tid; })[0];
    if (t && t.sub_territories && t.sub_territories.length > 1) { drillTo(tid); return; }
    announce('no sub-industry breakdown below this territory');
  }

  /* "A visible filter trail explains the current cohort."
     (VISUAL_AND_BIAS_DIRECTION_2026-09-19.md, What the user should experience) */
  function renderTrail(us, terrs) {
    var ul = $('trail');
    ul.textContent = '';
    var steps = [];
    steps.push({ k: 'universe', v: D.units.length + ' stored' });
    if (state.level === 'sub' && state.drill) {
      var t = D.territories.filter(function (x) { return x.id === state.drill; })[0];
      steps.push({ k: 'theme', v: (t ? t.name : state.drill) + ' \u2192 ' + terrs.length + ' sub-industries' });
    } else {
      steps.push({ k: 'themes', v: terrs.length + ' industries' });
    }
    if (state.focusTerr) {
      var f = terrs.filter(function (x) { return x.id === state.focusTerr; })[0];
      if (f) steps.push({ k: 'scouted', v: f.name + ' \u00b7 ' + f.member_count });
    }
    steps.push({ k: 'shown', v: us.length + ' names' });

    steps.forEach(function (s, i) {
      var li = make('li', 'trail-step');
      li.setAttribute('data-step', s.k);
      li.appendChild(make('span', 'tk', s.k));
      li.appendChild(make('span', 'tv', s.v));
      if (i < steps.length - 1) li.appendChild(make('span', 'tsep', '\u203a'));
      ul.appendChild(li);
    });
    $('trail-count').textContent = 'cohort ' + us.length + ' of ' + D.units.length +
      ' \u00b7 omitted ' + (D.units.length - us.length);
  }

  /* "a precise candidate list" linked to the map selection */
  function renderCandidateList(us) {
    var body = $('cand-body');
    body.textContent = '';
    var focusMembers = null;
    if (state.focusTerr) {
      var pool = state.level === 'sub' ? (D.territories.filter(function (t) { return t.id === state.drill; })[0] || {}).sub_territories : D.territories;
      var f = (pool || []).filter(function (x) { return x.id === state.focusTerr; })[0];
      if (f) focusMembers = f.members;
    }
    var rows = us.slice();
    var k = state.sortKey;
    rows.sort(function (a, b) {
      if (k === 'verdict') {
        var av = verdictOf(a).label, bv = verdictOf(b).label;
        return av.localeCompare(bv) * state.sortDir;
      }
      var x = a[k], y = b[k];
      if (x === null || x === undefined) return 1;
      if (y === null || y === undefined) return -1;
      if (typeof x === 'string') return x.localeCompare(y) * state.sortDir;
      return (x - y) * state.sortDir;
    });

    rows.forEach(function (u) {
      var v = verdictOf(u);
      var tr = make('tr');
      tr.setAttribute('data-unit', u.symbol);
      tr.setAttribute('data-pinned', state.pinned === u.symbol ? 'true' : 'false');
      tr.setAttribute('data-ineligible', u.ineligible ? 'true' : 'false');
      if (focusMembers) tr.setAttribute('data-member', focusMembers.indexOf(u.symbol) !== -1 ? 'true' : 'false');
      tr.setAttribute('tabindex', '0');
      tr.setAttribute('aria-label', u.symbol + ', ' + u.sub_industry + ', ' + v.label);

      tr.appendChild(make('td', 'c-sym', u.symbol));
      var sub = make('td', 'c-sub', u.sub_industry || '\u2014');
      if (!u.sub_industry) sub.title = NULL_REASON;
      tr.appendChild(sub);
      var vd = make('td', 'c-verdict', v.label);
      vd.setAttribute('data-verdict', v.v);
      tr.appendChild(vd);

      [['rs63_pp', 2], ['rs63_pctile', 1], ['rvol20', 2], ['adtv_cr', 2], ['dist_pivot_pct', 2]].forEach(function (pair) {
        var f = field(u[pair[0]], pair[1]);
        var td = make('td', 'n' + (f.isNull ? ' null' : ''), f.isNull ? '\u2014' : (pair[0] === 'dist_pivot_pct' && !f.isNull ? (u[pair[0]] > 0 ? '+' : '') + f.text : f.text));
        if (f.isNull) td.title = (u.nullFields && u.nullFields[pair[0]]) || NULL_REASON;
        tr.appendChild(td);
      });

      var ev = make('td', 'c-ev', u.evidence);
      ev.setAttribute('data-evidence', u.evidence);
      tr.appendChild(ev);

      /* family membership is disclosed per row. It is an evidence tag, not a rank: it never
         reorders the table, promotes a unit or changes a verdict. */
      var fam = make('td', 'c-fam', familyText(u));
      fam.setAttribute('data-family', familiesOf(u).join('+') || 'none');
      fam.title = familiesOf(u).length
        ? 'candidate family ' + familyText(u) + ' \u2014 calibrated 2026-09-21: no forward-return edge (EXP-FAMILY-RULE-V1)'
        : 'qualifies for neither candidate family tonight (raw fields at T2)';
      tr.appendChild(fam);
      body.appendChild(tr);
    });

    $('list-count').textContent = rows.length + ' rows \u00b7 sorted by ' + state.sortKey +
      (state.sortDir < 0 ? ' \u2193' : ' \u2191');
    qsa('#cand-table .sortbtn').forEach(function (b) {
      var on = b.getAttribute('data-sort') === state.sortKey;
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.setAttribute('data-dir', on ? (state.sortDir < 0 ? 'desc' : 'asc') : '');
    });
  }


  function renderDock(us) {
    var grid = $('dock-grid');
    qsa('.dock-slot', grid).forEach(function (slot, i) {
      var sym = state.compare[i];
      slot.textContent = '';
      var u = sym ? us.filter(function (x) { return x.symbol === sym; })[0] : null;
      slot.setAttribute('data-filled', u ? 'true' : 'false');
      if (!u) {
        slot.appendChild(make('span', 'dock-empty', i === 0 ? 'pin A \u2014 drag one unit onto another' : 'pin B'));
        return;
      }
      var h = make('div', 'uc-head');
      h.appendChild(make('h3', 'uc-sym', u.symbol));
      h.appendChild(make('span', 'uc-ind', u.industry));
      slot.appendChild(h);
      var dl = make('dl', 'kv');
      kv(dl, 'RS63 pctile', field(u.rs63_pctile, 1).text, u.rs63_pctile === null);
      kv(dl, 'RS63 pp', field(u.rs63_pp, 2).text, u.rs63_pp === null);
      kv(dl, 'turnover Cr', field(u.adtv_cr, 2).text, u.adtv_cr === null);
      kv(dl, 'base depth %', field(u.base_depth_pct, 1).text, u.base_depth_pct === null);
      kv(dl, 'rVol20', field(u.rvol20, 2).text, u.rvol20 === null);
      kv(dl, 'evidence', u.evidence, false);
      slot.appendChild(dl);
    });
    var a = state.compare[0] ? unitBy(state.compare[0]) : null;
    var b = state.compare[1] ? unitBy(state.compare[1]) : null;
    var shared = '';
    if (a && b) {
      shared = 'Shared theme exposure: ' +
        (a.territory === b.territory
          ? ('both sit in ' + a.industry + ' \u2014 one correlated bet, not two')
          : (a.industry + ' vs ' + b.industry + ' \u2014 no shared territory')) +
        ' \u00b7 same-date cursor: turn ' + (state.turn + 1) + ' (' + D.sessions[state.turn] + ')';
    }
    $('dock-shared').textContent = shared;
  }

  /* ------------------------------------------------------------------ commands
     V00E contract: WATCH / ACT / SKIP on W / A / S are the sole public commands. SKIP requires
     a reason; ACT locks a hypothetical plan with planType DIRECT | CONDITIONAL; records are
     append-only and never carry a competing visible vocabulary. While the workflow stands at
     brief, decide is closed and nothing records - whatever input was used. */
  function command(action, symbol, opts) {
    if (state.workflow === 'brief') {
      announce('decide is closed: acknowledge the brief first (Enter)');
      return false;
    }
    /* Live Monitor watches; it never records. Locking plans is EOD Desk's job (V00E acc. 7). */
    if (state.mode === 'live') {
      announce('Live Monitor does not record decisions \u2014 plans are locked in EOD Desk (Tonight)');
      return false;
    }
    /* Weekend Review inspects; decisions are not rewritten retrospectively (V00E/V20). */
    if (state.mode === 'weekend') {
      announce('Weekend Review inspects evidence and process \u2014 retrospective rewrite of decisions is forbidden');
      return false;
    }
    symbol = symbol || state.pinned;
    if (!symbol) { announce('no unit pinned'); return false; }
    var u = unitBy(symbol);
    if (!u) return false;
    var o = opts || {};
    if (u.ineligible && action !== 'skip') {
      announce(symbol + ' is ineligible: ' + u.ineligible);
      return false;
    }
    /* a record is never written without its required field: without it the command opens its
       menu instead. The menu, not a default, supplies the reason / plan type. */
    if (action === 'skip' && !o.reason) { openSkip(symbol); return false; }
    /* P0.2: when the ENTRY sheet already carries the basis, ACT stamps with it — the menu only
       opens while no basis is declared, so the two paths can never disagree. */
    if (action === 'act' && !o.planType && DeskP0) {
      var sc = DeskP0.sheetState(symbol, u);
      var chosen = null;
      if (state.sheets && state.sheets[symbol]) chosen = state.sheets[symbol].basis;
      if (chosen) o.planType = chosen;
      else if (!sc.complete) announce('ENTRY and EXIT are incomplete: ' + sc.missing.join(', ') + ' \u2014 pick the entry basis');
    }
    if (action === 'act' && !o.planType) { openPlantype(symbol); return false; }
    var at = state.turn;
    /* V00E record contract: append-only, with session, symbol, command, reason, planVersion,
       timestamp, sourceMode and later revealState; ACT carries planType. V15 acceptance 2:
       each record carries a uid and the contextual stance at decision time (regime + the
       tool's verdict), so the journal can prove what was known pre-reveal. */
    state.decisions.push({ uid: 'd' + (++state.decisionSeq), symbol: symbol, action: action, command: action, turn: at,
      session: D.sessions[at], ts: new Date().toISOString(), reason: o.reason || null,
      planType: action === 'act' ? o.planType : null, planVersion: 1, sourceMode: 'eod-fixture',
      stance: D.regime.regime + '/' + verdictOf(u).label,
      reviewState: 'UNREVIEWED', revealState: null });
    if (action === 'watch') {
      state.watched[symbol] = true;
      state.journal.push({ symbol: symbol, action: 'watch', turn: at,
        note: o.reason || 'watched \u2014 held for review' });
    } else if (action === 'skip') {
      state.journal.push({ symbol: symbol, action: 'skip', turn: at,
        note: 'skipped \u2014 ' + o.reason });
    } else if (action === 'act') {
      armPlan(symbol, o.planType);
      var p = state.plans[symbol];
      /* P0.2: the record carries the sheet it was stamped from, so nothing downstream can
         claim a complete plan that never had one. */
      if (p && DeskP0) p.sheets = DeskP0.sheetState(symbol, u).snapshot;
      state.journal.push({ symbol: symbol, action: 'act', turn: at,
        note: 'plan locked (' + o.planType + ')' + (p ? ' at ' + p.trigger : '') +
          '; quantity withheld (' + NO_POLICY + ')' });
    }
    closeRadial();
    closeSkip();
    closePlantype();
    renderActiveRoute();
    announce(action + ' recorded for ' + symbol + ' on turn ' + (at + 1));
    return true;
  }

  /* a CONDITIONAL plan rests at the STORED base geometry, never recomputed for the record */
  /* V15 acceptance 3: plan health is monotone non-increasing in stop width —
     widening a stop raises normalized risk and can never read as improved health.
     Gap exposure is a SEPARATE field and is deliberately NOT folded into health:
     a stop wider than the ADR reduces gap risk but is still wider risk, so health
     must keep falling. Exported for the harness invariant test. */
  function planHealth(stopDistPct, atrPct) {
    var riskNorm = atrPct ? stopDistPct / atrPct : 2;
    return Math.round(Math.max(0, Math.min(100, 100 - riskNorm * 30)));
  }

  function armPlan(symbol, planType) {
    var u = unitBy(symbol);
    if (!u || u.base_hi === null || u.base_hi === undefined ||
        u.base_lo === null || u.base_lo === undefined) return;
    /* V15 acceptance 3: three separate plan fields — stop distance (% of price),
       normalized risk (stop distance in ATR multiples of atrp20), gap exposure
       (ADR wider than the stop distance: a gap can blow through). */
    var stopDistPct = (u.base_hi - u.base_lo) / u.base_hi * 100;
    state.plans[symbol] = { symbol: symbol, planType: planType || 'CONDITIONAL',
      trigger: u.base_hi, stop: u.base_lo, turn: state.turn, session: D.sessions[state.turn],
      stopDistPct: Math.round(stopDistPct * 10) / 10,
      riskNorm: u.atrp20 != null ? Math.round(stopDistPct / u.atrp20 * 100) / 100 : null,
      adr: u.adr20 != null ? u.base_hi * u.adr20 / 100 : null,
      gapExposure: (u.adr20 != null && u.adr20 > stopDistPct) ? 'elevated' : 'normal',
      status: 'PLANNED' };
    state.plans[symbol].health = planHealth(state.plans[symbol].stopDistPct,
      u.atrp20);
  }

  function openSkip(sym, x, y, invoker) {
    if (state.workflow === 'brief') { announce('decide is closed: acknowledge the brief first (Enter)'); return; }
    var u = sym ? unitBy(sym) : null;
    if (!u) { announce('pin a unit first'); return; }
    if (u.ineligible) { announce(sym + ' is ineligible: ' + u.ineligible); return; }
    state.pinned = sym;
    state.skipFor = sym;
    state.skipInvoker = rememberInvoker(invoker || document.activeElement, sym);
    var m = $('skip-menu');
    $('skip-who').textContent = 'skip ' + sym + ' \u2014 pick the reason';
    m.hidden = false;
    m.style.left = Math.max(8, Math.min(window.innerWidth - 220, x === undefined || x === null ? Math.round(window.innerWidth / 2 - 110) : x)) + 'px';
    m.style.top = Math.max(8, Math.min(window.innerHeight - 260, y === undefined || y === null ? Math.round(window.innerHeight / 2 - 130) : y)) + 'px';
    setInvokerExpanded(state.skipInvoker, true);
    var first = qs('button', m);
    if (first) first.focus();
  }

  function closeSkip() {
    var m = $('skip-menu');
    if (!m || m.hidden) return;
    var wasFocused = m.contains(document.activeElement);
    m.hidden = true;
    state.skipFor = null;
    var mem = state.skipInvoker;
    state.skipInvoker = null;
    if (mem) setInvokerExpanded(mem, false);
    if (wasFocused && mem) restoreInvokerFocus(mem);
  }

  function skipPick(reason) {
    var sym = state.skipFor;
    closeSkip();
    if (!sym) return;
    if (command('skip', sym, { reason: reason }) && state.screen === 'stack') {
      var row = qs('#roster .roster-row[data-unit="' + sym + '"]');
      if (row) { try { row.focus({ preventScroll: true }); } catch (e) { row.focus(); } }
    }
  }

  function openPlantype(sym, x, y, invoker) {
    if (state.workflow === 'brief') { announce('decide is closed: acknowledge the brief first (Enter)'); return; }
    var u = sym ? unitBy(sym) : null;
    if (!u) { announce('pin a unit first'); return; }
    if (u.ineligible) { announce(sym + ' is ineligible: ' + u.ineligible); return; }
    state.pinned = sym;
    state.planTypeFor = sym;
    state.plantypeInvoker = rememberInvoker(invoker || document.activeElement, sym);
    var m = $('plantype-menu');
    $('plantype-who').textContent = 'act \u2014 ' + sym + ': lock the plan type';
    m.hidden = false;
    m.style.left = Math.max(8, Math.min(window.innerWidth - 260, x === undefined || x === null ? Math.round(window.innerWidth / 2 - 130) : x)) + 'px';
    m.style.top = Math.max(8, Math.min(window.innerHeight - 140, y === undefined || y === null ? Math.round(window.innerHeight / 2 - 70) : y)) + 'px';
    setInvokerExpanded(state.plantypeInvoker, true);
    var first = qs('button', m);
    if (first) first.focus();
  }

  function closePlantype() {
    var m = $('plantype-menu');
    if (!m || m.hidden) return;
    var wasFocused = m.contains(document.activeElement);
    m.hidden = true;
    state.planTypeFor = null;
    var mem = state.plantypeInvoker;
    state.plantypeInvoker = null;
    if (mem) setInvokerExpanded(mem, false);
    if (wasFocused && mem) restoreInvokerFocus(mem);
  }

  function plantypePick(planType) {
    var sym = state.planTypeFor;
    closePlantype();
    if (!sym) return;
    /* the menu writes the ENTRY basis into the sheet: one home for the choice, so the sheet
       and the record cannot disagree about how the entry is taken. */
    if (DeskP0) {
      if (!state.sheets) state.sheets = {};
      if (!state.sheets[sym]) state.sheets[sym] = {};
      state.sheets[sym].basis = planType;
    }
    if (command('act', sym, { planType: planType }) && state.screen === 'stack') {
      var row = qs('#roster .roster-row[data-unit="' + sym + '"]');
      if (row) { try { row.focus({ preventScroll: true }); } catch (e) { row.focus(); } }
    }
  }

  /* the workflow ladder is monotonic within a night: brief -> decide -> reveal -> review */
  var WORKFLOW_ORDER = ['brief', 'decide', 'reveal', 'review'];

  function advanceWorkflow(to) {
    if (WORKFLOW_ORDER.indexOf(to) > WORKFLOW_ORDER.indexOf(state.workflow)) state.workflow = to;
  }

  /* REVEAL attaches evidence to the record; it never rewrites the decision made before the
     reveal (V00E: append-only decision, later revealState). The evidence is read from the ONE
     place that resolved the predeclared plan against the frozen observation — the V16 replay
     mechanics — so the reveal cannot disagree with the plan, the Live Watch row or the AAR.
     A decision with no resolved observation stays honestly UNAVAILABLE: daily OHLC alone is
     never an actual fill, and nothing is promoted to ACTUAL without an approved fills source. */
  function attachReveals() {
    state.decisions.forEach(function (d) {
      if (d.revealState) return;
      var plan = state.plans[d.symbol];
      var oc = plan && plan.replayOutcome ? plan.replayOutcome : null;
      var u = unitBy(d.symbol);
      var evidence = oc ? oc.executionEvidence : 'UNAVAILABLE';
      var prov = window.DeskAnalytics && window.DeskAnalytics.provenanceOf
        ? window.DeskAnalytics.provenanceOf(evidence) : { token: '', line: '' };
      d.revealState = {
        turn: state.turn, session: D.sessions[state.turn],
        executionEvidence: evidence,
        executionState: oc ? oc.executionState : null,
        modelStatus: oc ? oc.modelStatus : null,
        dataState: u ? (u.dataState || 'AVAILABLE') : 'UNAVAILABLE',
        provenance: prov.line,
        provenanceToken: prov.token,
        reason: oc ? oc.reason
          : 'no approved fills source is wired (V96 decision 3, V06); daily OHLC alone is never an actual fill'
      };
      /* V15 acceptance 2: the reveal is ALSO a journal append keyed by the record's
         uid - the pre-reveal record fields are untouched, evidence is attached. */
      state.journal.push({ symbol: d.symbol, action: 'reveal', turn: state.turn,
        uid: d.uid,
        executionEvidence: evidence,
        executionState: d.revealState.executionState,
        dataState: d.revealState.dataState,
        provenance: prov.line,
        provenanceToken: prov.token,
        note: 'reveal evidence attached \u2014 execution evidence ' + evidence +
          (oc ? ' (outcome ' + oc.modelStatus + ' from the frozen observation)'
              : ' (no approved fills source)') });
    });
  }

  function acknowledgeBrief() {
    if (state.workflow !== 'brief') return;
    advanceWorkflow('decide');
    renderChrome();
    renderAll();
    if (state.screen === 'stack') {
      var firstRow = qs('#roster .roster-row');
      if (firstRow) { try { firstRow.focus({ preventScroll: true }); } catch (e) { firstRow.focus(); } }
    }
    announce('brief acknowledged \u2014 decide is open: ' +
      document.querySelectorAll('#roster .roster-row').length + ' candidates in gate rank order');
  }

  /* the brief panel: open plans and the field report are reviewed before anything is decided.
     Nothing here is invented: with no fills source the field is EMPTY and says why
     (V96 decision 3 / V06), and execution evidence stays UNAVAILABLE (V00E contract). */
  function renderBrief() {
    var m = $('brief');
    if (!m) return;
    var brief = state.workflow === 'brief';
    m.hidden = !brief;
    var ack = $('brief-ack');
    if (ack) {
      ack.disabled = !brief;
      /* the ack is the focus anchor only while it is the thing to do */
      if (brief) ack.setAttribute('data-focus-anchor', 'true');
      else ack.removeAttribute('data-focus-anchor');
    }
    var lines = $('brief-lines');
    if (brief && lines && !lines.childNodes.length) {
      [['open plans', '0 locked. ACT (A) locks DIRECT or CONDITIONAL \u2014 nothing is locked before you decide.'],
       ['personal holdings', 'UNAVAILABLE \u2014 SatMaps does not create or manage personal/open positions; V91/V96 remain parked.'],
       ['execution evidence', 'UNAVAILABLE \u2014 daily OHLC alone is never an actual fill.'],
       ['stance', 'contextual record, not a command.']]
        .forEach(function (pair) {
          var row = make('div', 'brief-line');
          row.appendChild(make('span', 'mk', pair[0]));
          var mv = make('span', 'mv');
          mv.appendChild(txt(pair[1]));
          row.appendChild(mv);
          lines.appendChild(row);
        });
    }
    var dn = $('workflow-note');
    if (dn) {
      dn.setAttribute('data-open', brief ? 'false' : 'true');
      dn.textContent = brief
        ? 'Decide is closed \u2014 acknowledge the brief (Enter) to review tonight\u2019s candidates.'
        : 'WATCH (W) \u00b7 ACT (A, plan type) \u00b7 SKIP (S, reason) each candidate before revealing the next session.';
    }
  }

  /* ------------------------------------------------------------------ scouting */
  function openScout(sym, x, y) {
    var u = unitBy(sym);
    if (!u) return;
    var s = $('scout');
    s.textContent = '';
    s.hidden = false;
    s.setAttribute('aria-hidden', 'false');
    s.setAttribute('data-unit', sym);

    var head = make('div', 'scout-head');
    head.appendChild(make('span', 'scout-sym', u.symbol));
    head.appendChild(make('span', 'scout-ev', u.evidence + ' evidence'));
    s.appendChild(head);

    s.appendChild(portrait(u, 268, 56));

    /* the scout card is the Campaign map's T0 glance (SPEC §4): portrait, pillar status, the
       Edge-Stack count and the one action. Its former pivot / distance / rVol line was a
       granular leak at glance level; those fields now live in the inspector's T1 and T2. */
    var v = verdictOf(u);
    var es = edgeStackOf(u);
    var t0 = make('div', 'tier t0');
    t0.setAttribute('data-tier', 't0');
    t0.setAttribute('data-route', 'map');
    var pp = pips(u);
    pp.setAttribute('data-fact', 'pillar-status');
    t0.appendChild(pp);
    t0.appendChild(fact('edge-count', es.lit + ' of ' + es.total + ' edges', false));
    var vp = make('p', 'scout-verdict', state.density === 'beginner' ? v.line : v.label);
    vp.setAttribute('data-fact', 'action');
    vp.setAttribute('data-action', v.v);
    vp.setAttribute('data-verdict', v.v);
    vp.title = v.line;
    t0.appendChild(vp);
    s.appendChild(t0);

    s.appendChild(make('p', 'why',
      'click pins \u00b7 double-click opens the dossier \u00b7 right-click for the command dial'));

    var w = 300, h = 210;
    s.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, x + 14)) + 'px';
    s.style.top = Math.max(8, Math.min(window.innerHeight - h - 8, y + 14)) + 'px';
  }

  function closeScout() {
    var s = $('scout');
    s.hidden = true;
    s.setAttribute('aria-hidden', 'true');
    state.scoutFor = null;
  }

  function scheduleScout(sym, x, y) {
    /* weighted, deliberate delay: instant feels cheap, sluggish feels broken (spec §4) */
    clearTimeout(state.scoutTimer);
    state.scoutFor = sym;
    state.scoutTimer = setTimeout(function () {
      if (state.scoutFor === sym) openScout(sym, x, y);
    }, hoverDelay());
  }

  /* ------------------------------------------------------------------ radial */
  /* V19 focus management for the three popovers (radial / skip / plantype).
     A popover's invoker can be REPLACED by the re-render the open itself triggers
     (renderStack/renderInspector rebuild the roster rows, cards and nodes), so each popover
     remembers how to FIND its invoker again - live element, id, or unit symbol - and
     re-resolves it on close. Every popover also states aria-haspopup="menu" on the invoker
     and mirrors its open state with aria-expanded, so the state is never colour-only. */
  function defaultInvoker(sym) {
    if (!sym) return null;
    return qs('#roster .roster-row[data-unit="' + sym + '"]') ||
      qs('#cand-body tr[data-unit="' + sym + '"]') ||
      qs('.node[data-unit="' + sym + '"]') || null;
  }

  function rememberInvoker(el, sym) {
    var base = (el && el !== document.body) ? el : defaultInvoker(sym);
    if (!base || base === document.body) return null;
    return {
      el: base,
      id: base.id || null,
      unit: (base.getAttribute && base.getAttribute('data-unit')) || sym || null
    };
  }

  function resolveInvoker(mem) {
    if (!mem) return null;
    if (mem.el && mem.el.isConnected && mem.el.focus) return mem.el;
    if (mem.id) { var byId = document.getElementById(mem.id); if (byId) return byId; }
    if (mem.unit) {
      var live = qs('#roster .roster-row[data-unit="' + mem.unit + '"]') ||
        qs('#cand-body tr[data-unit="' + mem.unit + '"]') ||
        qs('.node[data-unit="' + mem.unit + '"]');
      if (live) return live;
    }
    return null;
  }

  function setInvokerExpanded(mem, open) {
    var t = resolveInvoker(mem);
    if (!t || !t.setAttribute) return;
    t.setAttribute('aria-haspopup', 'menu');
    t.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  function restoreInvokerFocus(mem) {
    var t = resolveInvoker(mem);
    if (t && t.focus) { try { t.focus({ preventScroll: true }); } catch (e) { t.focus(); } }
  }

  function openRadial(sym, x, y, invoker) {
    state.pinned = sym;
    /* focus return: remember what opened this popover so closing it comes back here */
    state.radialInvoker = rememberInvoker(invoker, sym);
    var r = $('radial');
    r.hidden = false;
    r.setAttribute('data-unit', sym);
    r.style.left = Math.max(8, Math.min(window.innerWidth - 210, x)) + 'px';
    r.style.top = Math.max(8, Math.min(window.innerHeight - 150, y)) + 'px';
    renderStack();
    renderInspector();
    /* aria state is set AFTER the re-render: the invoker element this open replaces is gone
       by now, and resolveInvoker finds the live one. */
    setInvokerExpanded(state.radialInvoker, true);
    var first = qs('button', r);
    if (first) first.focus();
  }

  function closeRadial() {
    var r = $('radial');
    var wasFocused = r.contains(document.activeElement);
    r.hidden = true;
    r.removeAttribute('data-unit');
    var mem = state.radialInvoker;
    state.radialInvoker = null;
    if (mem) setInvokerExpanded(mem, false);
    if (wasFocused && mem) restoreInvokerFocus(mem);
  }

  /* ------------------------------------------------------------------ routing
     V00B_ROUTES_DISCLOSURE_FREEZE.md §4. The hash is the route state: `#<route>` names the
     route, `?unit= ?turn= ?density= ?lens= ?fixture=` are its parameters. Loading the file with
     a hash boots into that state; reloading with the hash reproduces it. */
  function routeRoot(name) { return $('screen-' + name); }

  function parseHash() {
    var h = String(location.hash || '').replace(/^#\/?/, '');
    if (!h) return null;
    var parts = h.split('?');
    if (ROUTES.indexOf(parts[0]) === -1) return null;
    var out = { route: parts[0] };
    (parts[1] || '').split('&').forEach(function (kv) {
      if (!kv) return;
      var i = kv.indexOf('=');
      var k = i === -1 ? kv : kv.slice(0, i);
      if (!k) return;
      out[k] = i === -1 ? '' : decodeURIComponent(kv.slice(i + 1));
    });
    return out;
  }

  function hashMatchesState(h) {
    if (!h || h.route !== state.screen) return false;
    if ((h.unit || null) !== (state.pinned || null)) return false;
    if (h.turn === undefined ? state.turn !== D.sessions.length - 1
      : parseInt(h.turn, 10) !== state.turn) return false;
    if (h.density === undefined ? state.density !== 'pro' : h.density !== state.density) return false;
    if (h.lens === undefined ? state.lens !== 'iso' : h.lens !== state.lens) return false;
    if (h.fixture === undefined ? state.fixture !== 'normal' : h.fixture !== state.fixture) return false;
    return true;
  }

  function writeHash() {
    if (state.applyingHash) return;
    try {
      var p = [];
      if (state.pinned) p.push('unit=' + encodeURIComponent(state.pinned));
      if (state.turn !== D.sessions.length - 1) p.push('turn=' + state.turn);
      if (state.density !== 'pro') p.push('density=' + state.density);
      if (state.lens !== 'iso') p.push('lens=' + state.lens);
      if (state.fixture !== 'normal') p.push('fixture=' + state.fixture);
      var h = '#' + state.screen + (p.length ? '?' + p.join('&') : '');
      /* file:// allows a hash write but not history.replaceState; the hashchange handler
         ignores a hash that already matches, so this never loops. */
      if (location.hash !== h) location.hash = h;
    } catch (e) { /* a refused hash write must never become a page error */ }
  }

  function applyHash() {
    var h = parseHash();
    if (!h) return false;
    state.applyingHash = true;
    if (h.fixture && FIXTURES.indexOf(h.fixture) !== -1) state.fixture = h.fixture;
    if (h.density === 'beginner' || h.density === 'pro') state.density = h.density;
    if (h.lens === 'iso' || h.lens === 'plate') state.lens = h.lens;
    if (h.turn !== undefined && !isNaN(parseInt(h.turn, 10))) {
      state.turn = Math.max(0, Math.min(D.sessions.length - 1, parseInt(h.turn, 10)));
    }
    if (h.unit !== undefined) {
      /* a direct link to an unknown unit renders the empty state - it never falls back to
         another unit's values */
      var known = D.units.filter(function (u) { return u.symbol === h.unit; }).length > 0;
      state.pinned = known ? h.unit : null;
      state.linkMissingUnit = known ? null : h.unit;
    }
    state.applyingHash = false;
    renderBanner();
    setScreen(h.route, { noFocus: true });
    enterRoute(h.route, true);
    return true;
  }

  function focusablesIn(root) {
    if (!root) return [];
    return qsa('a[href], button, [tabindex], summary, input, select, textarea', root)
      .filter(function (el) {
        return !el.disabled && el.getAttribute('tabindex') !== '-1' && !el.hidden &&
          el.getClientRects().length > 0;
      });
  }

  /* Focus entry: the route's first [data-focus-anchor]. Focus return: the element that was
     focused when the reader left THIS route, if it is still in the document. */
  function focusKeyOf(el) {
    if (!el || !el.getAttribute) return null;
    var u = el.getAttribute('data-unit');
    if (u) return '[data-unit="' + u + '"]';
    if (el.id) return '#' + el.id;
    var f = el.getAttribute('data-fact');
    var t = el.closest ? el.closest('[data-tier]') : null;
    var s = el.closest ? el.closest('.screen') : null;
    if (f && t && s) {
      return '#' + s.id + ' [data-tier="' + t.getAttribute('data-tier') + '"] [data-fact="' + f + '"]';
    }
    return null;
  }

  /* Routes re-render, so the element that invoked a navigation is often replaced: store its
     identity with it and re-resolve that identity on return. */
  function resolveReturn(root, stored) {
    if (!root || !stored) return null;
    if (stored.el && stored.el.isConnected && stored.el.getClientRects().length) return stored.el;
    if (!stored.key) return null;
    var cands = qsa(stored.key, root);
    for (var i = 0; i < cands.length; i++) {
      if (cands[i].focus && cands[i].getClientRects().length) return cands[i];
    }
    return null;
  }

  function enterRoute(name, force) {
    var root = routeRoot(name);
    if (!root) return;
    var target = force ? null : resolveReturn(root, state.returnFocus[name]);
    if (!target) target = qs('[data-focus-anchor]', root);
    if (target && target.focus) { try { target.focus({ preventScroll: true }); } catch (e) { target.focus(); } }
  }

  function setScreen(name, opts) {
    if (ROUTES.indexOf(name) === -1) return;
    var o = opts || {};
    var prev = state.screen;
    /* REVIEW: opening the journal / dispatch after the reveal */
    if (name === 'dispatch') advanceWorkflow('review');
    if (prev !== name) {
      var active = document.activeElement;
      var pr = routeRoot(prev);
      if (active && active !== document.body && pr && pr.contains(active)) {
        state.returnFocus[prev] = { el: active, key: focusKeyOf(active) };
      }
    }
    state.screen = name;
    renderChrome();
    renderAll();
    if (o.user) setTimeout(writeHash, 0);
    if (!o.noFocus) enterRoute(name);
  }

  function setDensity(d, opts) {
    if (d !== 'beginner' && d !== 'pro') return;
    if (state.density === d) return;
    state.density = d;
    renderChrome();
    renderAll();
    applyDensityDisclosure();
    renderDensityNote();
    if (!(opts || {}).silent) writeHash();
    announce(d === 'beginner'
      ? 'beginner density \u2014 same evidence, same policy, roomier reading'
      : 'pro density \u2014 same evidence, same policy, denser reading');
  }

  /* the density toggle self-labels ("pro mode" / "beginner mode"); the old explainer line
      was developer chrome in the product UI (owner call 2026-09-20) and is gone */
  function renderDensityNote() {
    var n = $('density-note');
    if (n) n.textContent = '';
  }

  function setFixture(id) {
    /* A fixture is a diagnostic state of the SOURCE, never a reset of the trader's own record:
       decisions, the journal and the watchlist survive it (V00B §8.8, V00C clause 3). Before
       this, switching fixture wiped them, which is exactly the overwrite the contract forbids. */
    state.fixture = id;
    renderChrome();
    renderBanner();
    renderAll();
    announce('fixture ' + id);
  }

  function setTurn(i) {
    var max = state.blind ? state.turn : D.sessions.length - 1;
    var prev = state.turn;
    state.turn = Math.max(0, Math.min(max, i));
    state.revealed = false;
    /* V26: the frozen observation is resolved FIRST, then the reveal attaches its evidence — a
       reveal can only report what the replay mechanics already found, never a blank UNAVAILABLE
       while the plan carries a MODELED outcome. The append-only record is untouched either way. */
    if (state.turn > prev && window.DeskGameplay && window.DeskGameplay.advanceTurnGameplay) {
      window.DeskGameplay.advanceTurnGameplay(prev, state.turn, state);
    }
    /* the workflow advances to REVEAL on the first forward step past the decide phase, and every
       record still missing its evidence gets it attached on any later forward step (a decision
       recorded after the reveal phase is evidence-attached too — it is never left blank). */
    if (state.turn > prev && WORKFLOW_ORDER.indexOf(state.workflow) >= WORKFLOW_ORDER.indexOf('decide')) {
      advanceWorkflow('reveal');
      attachReveals();
    }
    renderChrome();
    renderAll();
  }

  /* ---- campaign playback: the map reorders with continuity between observed turns ---- */
  /* AMENDED 2026-09-21 (attr-satmaps-replay-fix-20260921-200): the old startPlay() forced
     state.turn = 0 on every press. From the default end-of-tape state that silently wiped the
     reader's position and looked like the control did nothing (it replayed to the same end).
     Play now advances FORWARD from where you are; only from the tape's end does it restart,
     and it says so out loud. */
  function startPlay() {
    if (state.playing) return;
    if (state.blind) { announce('blind replay: record a decision before advancing'); return; }
    state.playing = true;
    var restart = state.turn >= D.sessions.length - 1;
    if (restart) state.turn = 0;
    renderChrome(); renderAll();
    state.playTimer = setInterval(function () {
      if (state.turn >= D.sessions.length - 1) {
        stopPlay();
        announce('tape ends at turn ' + D.sessions.length + ' \u00b7 ' + D.session);
        return;
      }
      state.turn += 1;
      renderChrome(); renderAll();
    }, 1100);
    announce(restart ? 'replaying the campaign from turn 1' : 'playing from turn ' + (state.turn + 1));
  }

  function stopPlay() {
    if (state.playTimer) clearInterval(state.playTimer);
    state.playTimer = 0;
    state.playing = false;
    var b = $('turn-play');
    if (b) { b.setAttribute('aria-pressed', 'false'); b.textContent = 'play'; }
  }

  function activeFocus() { return state.hoverTerr || state.focusTerr; }

  function renderAll() {
    if (state.screen === 'map') renderMap();
    if (state.screen === 'stack') renderStack();
    if (state.screen === 'dossier') renderDossier();
    if (state.screen === 'quadrant') renderQuadrant();
    if (state.screen === 'guru' && DeskGuru) DeskGuru.renderGuru($('guru-body'));
    if (state.screen === 'intraday' && DeskIntraday) DeskIntraday.renderLane($('intraday-body'));
    if (state.screen === 'events' && DeskEvents) DeskEvents.renderEvents();
    if (state.screen === 'dispatch') renderDispatch();
  }

  /* V20 acceptance 1 — density changes layout only, and the T1 disclosure default IS layout.
     renderAll() renders the active route only, so a screen rendered under the previous density
     kept the previous default: the same product state read differently depending on which screen
     the reader was standing on. The default is therefore re-applied to EVERY rendered surface
     when the density changes, and only then (a manual disclosure choice persists until then). */
  function applyDensityDisclosure() {
    qsa('details[data-tier="t1"]').forEach(function (det) {
      det.open = state.density === 'pro';
    });
  }

  /* Recording a decision changes the command view AND whatever route the reader is standing on:
     after a WATCH/ACT/SKIP the map's inspector, its dock and its candidate list must agree with
     the command panel. One entry point, so no surface can be forgotten and none can disagree
     (V00C clause 3: map and command views stay synchronized after a user decision). */
  function renderActiveRoute() {
    renderStack();
    if (state.screen === 'map') {
      renderMap();
      renderInspector();
      renderCandidateList(unitsInScope(state.level, state.drill));
      renderDock(units());
    } else if (state.screen === 'dossier') renderDossier();
    else if (state.screen === 'quadrant') renderQuadrant();
    else if (state.screen === 'guru' && DeskGuru) DeskGuru.renderGuru($('guru-body'));
    else if (state.screen === 'intraday' && DeskIntraday) DeskIntraday.renderLane($('intraday-body'));
    else if (state.screen === 'events' && DeskEvents) DeskEvents.renderEvents();
    else if (state.screen === 'dispatch') renderDispatch();
  }

  /* ------------------------------------------------------------------ wiring */
  function wire() {
    qsa('#screen-nav button').forEach(function (b) {
      b.addEventListener('click', function () { setScreen(b.getAttribute('data-screen'), { user: true }); });
    });

    $('fixture-select').addEventListener('change', function (e) { setFixture(e.target.value); });
    $('mode-select').addEventListener('change', function (e) { setMode(e.target.value); });
    qsa('.lens-switch button').forEach(function (b) {
      b.addEventListener('click', function () {
        state.lens = b.getAttribute('data-lens');
        renderMap();
        announce('map lens ' + state.lens);
      });
    });
    $('density-toggle').addEventListener('click', function () {
      setDensity(state.density === 'pro' ? 'beginner' : 'pro');
    });
    $('motion-toggle').addEventListener('click', function () {
      state.motion = state.motion === 'reduced' ? 'full' : 'reduced';
      renderChrome();
      announce('motion ' + state.motion);
    });
    $('help-toggle').addEventListener('click', function () {
      var k = $('keyhelp');
      k.hidden = !k.hidden;
      $('help-toggle').setAttribute('aria-expanded', k.hidden ? 'false' : 'true');
    });

    $('turn-dial').addEventListener('input', function (e) { stopPlay(); setTurn(parseInt(e.target.value, 10)); });
    $('turn-prev').addEventListener('click', function () { stopPlay(); setTurn(state.turn - 1); });
    $('turn-next').addEventListener('click', function () {
      stopPlay();
      if (state.blind && state.turn >= D.sessions.length - 1) { announce('blind replay: record a decision before advancing'); return; }
      setTurn(state.turn + 1);
    });
    $('turn-play').addEventListener('click', function () {
      if (state.playing) { stopPlay(); announce('paused at turn ' + (state.turn + 1)); }
      else startPlay();
    });
    $('turn-jump').addEventListener('change', function (e) {
      stopPlay();
      setTurn(parseInt(e.target.value, 10));
      announce('jumped to ' + D.sessions[state.turn]);
    });
    $('blind-toggle').addEventListener('click', function () {
      state.blind = !state.blind;
      state.revealed = false;
      renderChrome(); renderAll();
      announce(state.blind ? 'blind replay on: the future is hidden until you record a decision' : 'blind replay off');
    });

    qsa('#commandbar .cmdbtn').forEach(function (b) {
      b.addEventListener('click', function () { command(b.getAttribute('data-cmd')); });
    });
    qsa('#radial button').forEach(function (b) {
      b.addEventListener('click', function () {
        var cmd = b.getAttribute('data-cmd');
        var sym = $('radial').getAttribute('data-unit');
        if (cmd === 'compare') {
          if (state.compare[0] === sym) state.compare[1] = null;
          else if (!state.compare[0]) state.compare[0] = sym;
          else if (state.compare[0] === sym) state.compare[0] = null;
          else state.compare[1] = sym;
          closeRadial(); setScreen('map');
        } else if (cmd === 'journal') {
          closeRadial(); setScreen('dispatch');
        } else {
          command(cmd, sym);
        }
      });
    });

    /* the command menus: reason chips for SKIP, plan type for ACT. Buttons and hotkeys land in
       the same command() path; the menus only supply the required field. */
    $('brief-ack').addEventListener('click', acknowledgeBrief);
    qsa('#skip-menu button').forEach(function (b) {
      b.addEventListener('click', function () { skipPick(b.getAttribute('data-reason')); });
    });
    qsa('#plantype-menu button').forEach(function (b) {
      b.addEventListener('click', function () { plantypePick(b.getAttribute('data-plantype')); });
    });
    ['#skip-menu', '#plantype-menu', '#radial'].forEach(function (sel) {
      $(sel.slice(1)).addEventListener('keydown', function (e) {
        if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
        e.preventDefault();
        var items = qsa('button', $(sel.slice(1)));
        var i = items.indexOf(document.activeElement);
        var n = e.key === 'ArrowDown' ? (i + 1) % items.length : (i - 1 + items.length) % items.length;
        items[n].focus();
      });
    });

    /* pointer grammar on the stage */
    var stage = $('stage');

    stage.addEventListener('mouseover', function (e) {
      var t = e.target.closest && e.target.closest('.terr-g');
      var n = e.target.closest && e.target.closest('.node');
      if (n) {
        var sym = n.getAttribute('data-unit');
        if (state.scoutFor === sym) return;
        scheduleScout(sym, e.clientX, e.clientY);
        return;
      }
      if (t) {
        var id = t.getAttribute('data-terr');
        state.hoverTerr = id;               // hover = scouting preview, not a selection
        window.RTSAtlas.update({ svg: $('atlas'), focus: activeFocus(), pinned: state.pinned, compare: state.compare });
        renderInspector();
        return;
      }
      clearTimeout(state.scoutTimer);
      closeScout();
    });

    stage.addEventListener('mouseout', function (e) {
      if (e.target.closest && e.target.closest('.node')) { clearTimeout(state.scoutTimer); closeScout(); }
      if (e.target.closest && e.target.closest('.terr-g')) {
        state.hoverTerr = null;             // restore the persisted selection
        window.RTSAtlas.update({ svg: $('atlas'), focus: activeFocus(), pinned: state.pinned, compare: state.compare });
        renderInspector();
      }
    });

    stage.addEventListener('click', function (e) {
      if (state.suppressClick) { state.suppressClick = false; return; } // a drag, not a click
      var terr = e.target.closest && e.target.closest('.terr-g');
      if (terr) {
        /* Select a theme: related names highlight across map, list and inspector;
           the rest recede without disappearing. */
        toggleTerritory(terr.getAttribute('data-terr'));
        return;
      }
      var n = e.target.closest && e.target.closest('.node, .roster-row, .qlist li, .qmember, #cand-body tr');
      if (n && n.getAttribute('data-unit')) {
        state.pinned = n.getAttribute('data-unit');
        if (state.screen === 'map') { window.RTSAtlas.update({ svg: $('atlas'), focus: state.focusTerr, pinned: state.pinned, compare: state.compare }); renderDock(units()); }
        renderInspector(); renderStack();
        setTimeout(writeHash, 0);
        announce('pinned ' + state.pinned);
        return;
      }
      if (!(e.target.closest && (e.target.closest('#radial') || e.target.closest('#scout')))) closeRadial();
    });

    stage.addEventListener('dblclick', function (e) {
      var terr = e.target.closest && e.target.closest('.terr-g');
      if (terr) {
        openTerritory(terr.getAttribute('data-terr'));
        return;
      }
      var n = e.target.closest && e.target.closest('.node, .roster-row, .qlist li, .qmember, #cand-body tr');
      if (n && n.getAttribute('data-unit')) {
        state.pinned = n.getAttribute('data-unit');
        setScreen('dossier', { user: true });
      }
    });

    stage.addEventListener('contextmenu', function (e) {
      var n = e.target.closest && e.target.closest('.node, .roster-row, .qlist li, .qmember, #cand-body tr');
      if (!n || !n.getAttribute('data-unit')) return;
      e.preventDefault();
      openRadial(n.getAttribute('data-unit'), e.clientX, e.clientY, n);
    });

    /* drag = command (spec §4).
       Pointer-based on purpose: SVG elements do not participate in native HTML5
       drag-and-drop, and one drag implementation beats two that disagree. */
    var dragState = null;

    function ghost(sym, x, y) {
      var g = $('ghost');
      if (!g) {
        g = make('div', null, '');
        g.id = 'ghost';
        document.body.appendChild(g);
      }
      g.textContent = sym;
      g.style.left = (x + 12) + 'px';
      g.style.top = (y + 12) + 'px';
      return g;
    }

    function clearGhost() {
      var g = $('ghost');
      if (g) g.remove();
      document.body.removeAttribute('data-dragging');
    }

    stage.addEventListener('mousedown', function (e) {
      if (e.button !== 0) return;
      state.suppressClick = false; // a fresh press is never suppressed by an older drag
      var n = e.target.closest && e.target.closest('.node, .roster-row');
      if (!n || !n.getAttribute('data-unit')) return;
      dragState = { symbol: n.getAttribute('data-unit'), x0: e.clientX, y0: e.clientY, moved: false };
    });

    document.addEventListener('mousemove', function (e) {
      if (!dragState) return;
      if (!dragState.moved) {
        if (Math.abs(e.clientX - dragState.x0) + Math.abs(e.clientY - dragState.y0) < 8) return;
        dragState.moved = true;
        state.drag = dragState.symbol;
        document.body.setAttribute('data-dragging', dragState.symbol);
        closeScout();
      }
      ghost(dragState.symbol, e.clientX, e.clientY);
      var under = document.elementFromPoint(e.clientX, e.clientY);
      var z = under && under.closest && under.closest('[data-dropzone="watchlist"]');
      var zone = qs('[data-dropzone="watchlist"]');
      if (zone) {
        if (z) zone.setAttribute('data-dropactive', 'true');
        else zone.removeAttribute('data-dropactive');
      }
    });

    document.addEventListener('mouseup', function (e) {
      if (!dragState) return;
      var moved = dragState.moved;
      var source = dragState.symbol;
      dragState = null;
      clearGhost();
      var zone = qs('[data-dropzone="watchlist"]');
      if (zone) zone.removeAttribute('data-dropactive');
      if (!moved) { state.drag = null; return; } // it was a click: let the click handler pin

      state.suppressClick = true;
      /* The browser dispatches the click for this gesture in the same task as mouseup, so a
         0ms timer clears the guard after it while a later, genuine click still lands. */
      setTimeout(function () { state.suppressClick = false; }, 0);
      var under = document.elementFromPoint(e.clientX, e.clientY);
      if (!under) { state.drag = null; return; }
      var onZone = under.closest && under.closest('[data-dropzone="watchlist"]');
      var onUnit = under.closest && under.closest('.node, .qlist li, .qmember, .roster-row');
      var target = onUnit ? onUnit.getAttribute('data-unit') : null;

      if (onZone) {
        /* the drag is secondary input for the same record, so the brief gates it too */
        if (state.workflow === 'brief') {
          announce('decide is closed: acknowledge the brief first (Enter)');
          state.drag = null;
          return;
        }
        state.watched[source] = true;
        state.decisions.push({ symbol: source, action: 'watch', turn: state.turn, session: D.sessions[state.turn], ts: new Date().toISOString(), verb: 'hold', reason: 'dragged onto the watchlist' });
        state.journal.push({ symbol: source, action: 'watch', turn: state.turn, note: 'dragged onto the watchlist' });
        renderActiveRoute();
        announce(source + ' added to the watchlist by drag');
      } else if (target && target !== source) {
        state.compare = [source, target];
        setScreen('map');
        announce('comparing ' + source + ' with ' + target);
      }
      state.drag = null;
    });

    /* keyboard parity for the pointer grammar (V00E contract): W / A / S are the sole public
       commands. An open command menu owns the keyboard, so no command fires underneath it. */
    document.addEventListener('keydown', function (e) {
      var tag = (e.target.tagName || '').toUpperCase();
      if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
      var k = e.key.toLowerCase();
      if (qs('#skip-menu:not([hidden])') || qs('#plantype-menu:not([hidden])')) {
        if (k === 'escape') { e.preventDefault(); closeSkip(); closePlantype(); }
        return;
      }
      if (k === 'w' || k === 'a' || k === 's') { e.preventDefault(); command(k === 'w' ? 'watch' : k === 'a' ? 'act' : 'skip'); return; }
      if (k === 'escape') { closeRadial(); closeScout(); closeSkip(); closePlantype(); return; }
      if (k === '[') { setTurn(state.turn - 1); return; }
      if (k === ']') { setTurn(state.turn + 1); return; }
      if (k === 'enter' && state.pinned && document.activeElement !== document.body) return;
      /* E2: the event board has its own key (E). V28: GURU FILE has its own key (G). V29: the
         INTRADAY LANE has its own key (I). Every route also carries its nav-order number, read
         from ROUTES (the same order as the tab strip): guru sits after quadrant and intraday
         after guru, so the numbers stay in nav order (1-8). */
      if (k === 'e') { e.preventDefault(); setScreen('events', { user: true }); return; }
      if (k === 'g') { e.preventDefault(); setScreen('guru', { user: true }); return; }
      if (k === 'i') { e.preventDefault(); setScreen('intraday', { user: true }); return; }
      if (k === '1' || k === '2' || k === '3' || k === '4' || k === '5' || k === '6' || k === '7' || k === '8') {
        setScreen(ROUTES[parseInt(k, 10) - 1], { user: true });
      }
    });

    /* the dial is also draggable as a timeline (native range + drag on the map strip) */
    $('turn-dial').addEventListener('change', function () {
      announce('turn ' + (state.turn + 1) + ' of ' + D.sessions.length);
    });

    $('dispatch-mode').addEventListener('click', function () {
      state.dispatchPlain = !state.dispatchPlain;
      $('dispatch-mode').setAttribute('aria-pressed', state.dispatchPlain ? 'true' : 'false');
      renderDispatch();
    });

    // candidate list: sortable columns, linked selection
    qsa('#cand-table .sortbtn').forEach(function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-sort');
        if (state.sortKey === k) state.sortDir = -state.sortDir;
        else { state.sortKey = k; state.sortDir = -1; }
        renderCandidateList(unitsInScope(state.level, state.drill));
      });
    });
    qsa('#cand-table th .sortbtn').forEach(function (b) {
      b.setAttribute('aria-label', 'Sort by ' + b.textContent);
    });

    /* direct link: the hash is the route state. A hash we wrote ourselves already matches,
       so it is ignored; a hash typed or loaded from elsewhere is applied. */
    window.addEventListener('hashchange', function () {
      var h = parseHash();
      if (!h || hashMatchesState(h)) return;
      applyHash();
      announce('direct link — ' + h.route);
    });

    /* keyboard parity for the pointer grammar: Enter pins, Shift+Enter opens the dossier.
       A territory takes the same two keys as the pointer's two clicks: Enter selects it,
       Shift+Enter drills it. Both call the same functions the pointer calls, so the two
       paths cannot drift (V00C §1; this is the one addition to V00B §5's table, which froze
       the territory column's pointer gestures but not their keyboard equivalents). */
    stage.addEventListener('keydown', function (e) {
      var tag = (e.target.tagName || '').toUpperCase();
      if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
      /* the hand is a list: ArrowDown / ArrowUp move between cards, so the whole night
         stays on the keyboard (V00A clause 10) */
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        var cur = e.target.closest && e.target.closest('#roster .roster-row');
        if (!cur) return;
        e.preventDefault();
        var rows = qsa('#roster .roster-row');
        var ci = rows.indexOf(cur);
        var nx = e.key === 'ArrowDown' ? Math.min(rows.length - 1, ci + 1) : Math.max(0, ci - 1);
        if (rows[nx] && rows[nx] !== cur) rows[nx].focus();
        return;
      }
      if (e.key !== 'Enter') return;
      var tg = e.target.closest && e.target.closest('.terr-g');
      if (tg) {
        e.preventDefault();
        if (e.shiftKey) openTerritory(tg.getAttribute('data-terr'));
        else toggleTerritory(tg.getAttribute('data-terr'));
        return;
      }
      var n = e.target.closest && e.target.closest('.node, .roster-row, .qlist li, .qmember, #cand-body tr');
      if (!n || !n.getAttribute('data-unit')) return;
      e.preventDefault();
      state.pinned = n.getAttribute('data-unit');
      if (e.shiftKey) { setScreen('dossier', { user: true }); announce('dossier for ' + state.pinned); return; }
      if (state.screen === 'map') {
        window.RTSAtlas.update({ svg: $('atlas'), focus: state.focusTerr, pinned: state.pinned, compare: state.compare });
        renderDock(units());
      }
      renderInspector(); renderStack(); setTimeout(writeHash, 0);
      announce('pinned ' + state.pinned);
    });

    // session jump
    var jp = $('turn-jump');
    D.sessions.forEach(function (s, i) {
      var o = document.createElement('option');
      o.value = String(i);
      o.textContent = 'turn ' + (i + 1) + ' \u00b7 ' + s;
      if (i === state.turn) o.selected = true;
      jp.appendChild(o);
    });
  }

  /* ------------------------------------------------------------------ boot */
  function boot() {
    /* V04 clause 1: the tier builders come from the external module; created here, where
       every ctx value (state, D, reason constants, hoisted helpers) is live. */
    DeskTiers = window.DeskTiers.create({
      make: make, txt: txt, fact: fact, numFact: numFact, fxRow: fxRow, field: field,
      num: num, state: state, D: D, NULL_REASON: NULL_REASON, NO_POLICY: NO_POLICY,
      T2_FIELDS: T2_FIELDS,
      standingDecision: standingDecision, decisionLine: decisionLine, actionText: actionText,
      verdictOf: verdictOf, edgeStackOf: edgeStackOf, familyData: familyData,
      familiesOf: familiesOf, familyText: familyText
    });
    tierPips = DeskTiers.tierPips; t0Slot = DeskTiers.t0Slot; t1Slot = DeskTiers.t1Slot;
    t2Slot = DeskTiers.t2Slot; compositeBars = DeskTiers.compositeBars;
    appendTiers = DeskTiers.appendTiers; emptyT0 = DeskTiers.emptyT0;
    /* P0 feed-in (audit 2026-09-20 §P0): themes matrix, plan sheets, compare rail, name board.
       Created here, where every live reference it renders with exists. */
    DeskP0 = window.DeskP0 ? window.DeskP0.create({
      $: $, qs: qs, qsa: qsa, make: make, txt: txt, field: field, state: state, D: D,
      unitBy: unitBy, screenVisible: screenVisible, announce: announce, writeHash: writeHash,
      renderMap: renderMap, renderStack: renderStack, renderDossier: renderDossier,
      renderCommandBar: renderCommandBar, renderInspector: renderInspector
    }) : null;
    /* E2 event board (attr-satmaps-rts-events-e2-ui-20260920-177): the EVENTS screen renders
       from the E1 store `window.RTS_EVENTS`; created here where every live reference it renders
       with exists. openDossier is the ticket's Enter — pin the symbol, open the Name screen.
       actGate is DeskP0's, so an events-ticket ACT is disabled with the SAME title as the
       stack's command bar whenever the ENTRY/EXIT sheets are incomplete. */
    function openDossier(sym) {
      state.pinned = sym;
      setScreen('dossier', { user: true });
    }
    DeskEvents = window.DeskEvents ? window.DeskEvents.create({
      $: $, qs: qs, qsa: qsa, make: make, txt: txt, state: state, D: D,
      unitBy: unitBy, announce: announce, command: command, openDossier: openDossier,
      actGate: function (u) { return DeskP0 ? DeskP0.actGate(u) : { ready: false, title: 'plan sheets unavailable' }; }
    }) : null;
    /* V28 GURU FILE (attr-satmaps-v28-wiring-20260920-186): the cited-tips reading layer over the
       frozen store window.RTS_GURU; created here, where every live reference it renders with
       exists. The module is self-contained (no ctx requirement) and never reads the vault.
       WIRING NOTE (found live, 2026-09-20): the module's `txt` contract is the (tag, cls, text)
       ELEMENT factory, while this page's txt() is a document.createTextNode helper (one arg).
       Passing the page helper here crashed renderDossierStrip/renderCatalog ("setAttribute is not
       a function"); the module therefore gets `txt: make`, which is exactly the module's own
       documented fallback. No module change was needed. */
    DeskGuru = window.DeskGuru ? window.DeskGuru.create({
      make: make, txt: make, state: state, $: $, qs: qs, qsa: qsa, announce: announce
    }) : null;
    /* V29 INTRADAY LANE (attr-satmaps-v29-20260920-191): the same module contract as the GURU FILE
       screen - self-contained (no ctx requirement), `txt` is the module's own (tag, cls, text)
       element factory, and the module renders the frozen store through the pure rule engine. */
    DeskIntraday = window.DeskIntraday ? window.DeskIntraday.create({
      make: make, txt: make, state: state, announce: announce
    }) : null;
    wire();
    // The Dossier is a screen, so it must never open on nothing. Pin the first roster
    // unit (falling back to the first unit in the cohort) so the unit card is always a
    // real card, not an empty shell. No value is invented by doing this.
    if (!state.pinned) {
      var first = D.roster.filter(function (s) { return !FIX.unsafe.symbols[s]; })[0];
      state.pinned = first || (D.units[0] && D.units[0].symbol) || null;
    }
    renderChrome();
    renderBanner();
    /* a direct link wins over the launch argument: the hash IS the route state */
    if (!applyHash()) setScreen(state.screen, { noFocus: true });
    window.__RTS_STATE = state;
    window.__RTS_API = {
      command: command, setScreen: setScreen, setFixture: setFixture, setTurn: setTurn,
      setDensity: setDensity,
      phase: function () { return state.workflow; },
      workflow: function () { return state.workflow; },
      acknowledgeBrief: acknowledgeBrief,
      advanceWorkflow: advanceWorkflow,
      openSkip: openSkip, openPlantype: openPlantype,
      plans: function () { return state.plans; },
      vocab: function () { return JSON.parse(JSON.stringify(VOCAB)); },
      dataStateOf: dataStateOf,
      noTradeExplanation: noTradeExplanation,
      planHealth: planHealth,
      mode: function () { return state.mode; },
      setMode: setMode,
      modes: function () { return Object.keys(MODES); },
      honestStateOf: honestStateOf, honestStates: function () { return HONEST_STATES.slice(); },
      /* V23-F1 hook (attr-satmaps-v22-20260920-189): the schema version the record set is
         written in, read by tools/v23_migration_check.cjs for the capture. */
      savedStateVersion: function () { return state.savedStateSchema; },
      density: function () { return state.density; },
      route: function () { return state.screen; },
      routes: function () { return ROUTES.slice(); },
      parseHash: parseHash, applyHash: applyHash, writeHash: writeHash,
      focusables: function (route) { return focusablesIn(routeRoot(route)).length; },
      focusOrder: function (route) {
        return focusablesIn(routeRoot(route)).map(function (el) {
          return el.id || el.getAttribute('data-unit') || el.getAttribute('data-fact') ||
            el.getAttribute('data-tier') || el.getAttribute('data-role') || el.className;
        });
      },
      tiers: function (route) {
        var root = routeRoot(route);
        if (!root) return null;
        var out = {};
        qsa('[data-tier]', root).forEach(function (el) {
          var t = el.getAttribute('data-tier');
          out[t] = out[t] || [];
          qsa('[data-fact]', el).forEach(function (f) {
            var k = f.getAttribute('data-fact');
            if (out[t].indexOf(k) === -1) out[t].push(k);
          });
        });
        Object.keys(out).forEach(function (k) { out[k].sort(); });
        return out;
      },
      factsAt: function (tier) {
        return qsa('[data-tier="' + tier + '"] [data-fact]').map(function (el) {
          return el.getAttribute('data-fact');
        });
      },
      granularFacts: function () { return GRANULAR_FACTS.slice(); },
      t0Facts: function () { return T0_FACTS.slice(); },
      edgeStack: function (sym) { var u = unitBy(sym); return u ? edgeStackOf(u) : null; },
      families: function (sym) { var u = unitBy(sym); return u ? familiesOf(u) : null; },
      familyData: familyData,
      setLens: function (l) { state.lens = l; renderMap(); },
      drillTo: drillTo,
      selectTerritory: function (id) {
        state.focusTerr = id;
        window.RTSAtlas.update({ svg: $('atlas'), focus: activeFocus(), pinned: state.pinned, compare: state.compare });
        renderTrail(unitsInScope(state.level, state.drill), territoriesAtTurn(state.turn, state.level, state.drill));
        renderCandidateList(unitsInScope(state.level, state.drill));
        renderInspector();
      },
      startPlay: startPlay, stopPlay: stopPlay,
      territoriesAtTurn: territoriesAtTurn, tierFor: tierFor,
      unitBy: unitBy, hoverDelay: hoverDelay, verdictOf: verdictOf
    };
    /* the brief ack is where a fresh night starts: the whole session stays keyboard-only from
       the first Enter (V00E contract) */
    if (state.workflow === 'brief' && state.screen === 'stack') {
      var ackBtn = $('brief-ack');
      if (ackBtn) { try { ackBtn.focus({ preventScroll: true }); } catch (e) { ackBtn.focus(); } }
    }
    document.body.setAttribute('data-ready', 'true');
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
