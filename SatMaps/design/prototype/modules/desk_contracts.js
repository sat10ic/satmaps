/* SatMaps desk contracts module - V04 clause 1 (external modules, first extraction).
   attribution-id: attr-satmaps-v04-modules-20260920-099
   Pure contract vocabulary and classifiers: no DOM access, no state, deterministic.
   Loaded before rts_game.js, which aliases these as locals. Extracted verbatim from
   rts_game.js (semantic fingerprint baseline: design/V04_SEMANTIC_BASELINE.json). */
(function () {
  'use strict';

  /* V00E contract vocabularies, frozen VERBATIM from V00E_HONEST_STATE_CONTRACT_2026-09-19.md. */
  var VOCAB = {
    commands: ['WATCH', 'ACT', 'SKIP'],
    workflowPhase: ['BRIEF', 'DECIDE', 'REVEAL', 'REVIEW'],
    cardLifecycle: ['HAND', 'RESERVE', 'LOCKED', 'RESOLVED', 'CRUMBLED'],
    visibility: ['CONCEALED', 'REVEALED'],
    executionEvidence: ['UNAVAILABLE', 'MODELED', 'ACTUAL'],
    executionState: ['PLANNED', 'NOT_TRIGGERED', 'NO_FILL', 'FILL_UNKNOWN', 'LOCKED_MARKET', 'RESOLVED'],
    dataState: ['AVAILABLE', 'MISSING', 'STALE', 'WRONG_SESSION', 'DUPLICATE_SESSION', 'BUILD_DEGRADED'],
    reviewState: ['UNREVIEWED', 'REVIEWED']
  };

  /* V00E clause 11: the honest-state names, one defined look each (CSS hs-*). */
  var HONEST_STATES = ['null', 'stale', 'young', 'locked', 'ranaway', 'noqualifying',
    'exitblocked', 'degraded', 'wrongsession'];

  function honestStateOf(u) {
    if (!u) return 'none';
    if (u.ineligible) return 'locked';
    if (u.stale) return 'stale';
    if (u.hist_sessions !== null && u.hist_sessions !== undefined && u.hist_sessions < 200) {
      return 'young';
    }
    var nf = u.nullFields || {};
    for (var k in nf) if (Object.prototype.hasOwnProperty.call(nf, k)) return 'null';
    return 'none';
  }

  /* V00E/V25 dataState: the source-data condition.
     Vocabulary: AVAILABLE, UNAVAILABLE, MISSING, STALE, WRONG_SESSION, DUPLICATE_SESSION, BUILD_DEGRADED */
  function dataStateOf(u) {
    if (!u) return 'UNAVAILABLE';
    if (u.unavailable) return 'UNAVAILABLE';
    if (u.build_degraded) return 'BUILD_DEGRADED';
    if (u.duplicate_session) return 'DUPLICATE_SESSION';
    if (u.wrong_session) return 'WRONG_SESSION';
    if (u.stale) return 'STALE';
    if (u.insufficient) return 'MISSING';
    var nf = u.nullFields || {};
    for (var k in nf) if (Object.prototype.hasOwnProperty.call(nf, k)) return 'MISSING';
    return 'AVAILABLE';
  }

  /* V00C: the hard can-I-trade classification, separate from opportunity. */
  function eligibilityOf(u) {
    if (u.ineligible) return { state: 'blocked', verdict: 'INELIGIBLE', basis: u.ineligible };
    if (u.insufficient) return { state: 'unknown', verdict: 'UNKNOWN', basis: u.insufficient };
    return {
      state: 'eligible', verdict: 'ELIGIBLE',
      basis: 'no surveillance flag in the store and no field withheld for this session'
    };
  }

  /* V91/V96 remain PARKED. This is the single feature boundary for the preserved
     personal-position subsystem; changing it requires an owner decision and graph amendment. */
  var PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED = false;
  var PARKED_PERSONAL_POSITION_MANAGEMENT_REASON =
    'V91/V96 PARKED — no approved portfolio policy or mechanics constants';

  /* V00E scarcity contract: unavailable supply and heat omit cap rather than
     inferring bankroll, slots, heat or risk from a runtime default. */
  function computePortfolioScarcity() {
    return {
      supply: {
        availability: 'UNAVAILABLE',
        reason: PARKED_PERSONAL_POSITION_MANAGEMENT_REASON
      },
      heat: {
        availability: 'UNAVAILABLE',
        reason: PARKED_PERSONAL_POSITION_MANAGEMENT_REASON
      }
    };
  }

  var exp = {
    VOCAB: VOCAB,
    HONEST_STATES: HONEST_STATES,
    honestStateOf: honestStateOf,
    dataStateOf: dataStateOf,
    eligibilityOf: eligibilityOf,
    PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED: PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED,
    PARKED_PERSONAL_POSITION_MANAGEMENT_REASON: PARKED_PERSONAL_POSITION_MANAGEMENT_REASON,
    computePortfolioScarcity: computePortfolioScarcity
  };

  if (typeof window !== 'undefined') {
    window.DeskContracts = exp;
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = exp;
  }
})();
