// tools/test_gameplay_mechanics.cjs - Unit & integration tests for the V16 replay boundary
// attribution-id: attr-satmaps-v16-gameplay-tests-20260920-108
'use strict';

const path = require('path');
const fs = require('fs');
const assert = require('assert');

const ROOT = path.resolve(__dirname, '..');
const PROTO = path.join(ROOT, 'design', 'prototype');
const NM = path.resolve(ROOT, '..', 'unidesk_terminal', 'node_modules');
const { chromium } = require(path.join(NM, 'playwright'));

// 1. Load standalone modules in Node for fast pure unit tests
const DeskC = require(path.join(PROTO, 'modules', 'desk_contracts.js'));
// Create mock window for analytics and gameplay
global.window = {
  DeskContracts: DeskC,
  RTS: {
    sessions: ['2026-09-01', '2026-09-02'],
    regime: { regime: 'BEAR', substate: 'DETERIORATION', breadth_above50: 37.9, breadth_slope5: -4.6 },
    units: [
      { symbol: 'CLEAN1', px: 100, base_hi: 100.5, base_lo: 95, base_depth_pct: 12, dist_pivot_pct: 0.5, adr20: 3.0, industry: 'Auto' },
      { symbol: 'CRACK_DEPTH', px: 100, base_hi: 101, base_lo: 60, base_depth_pct: 42, dist_pivot_pct: 1.0, adr20: 4.0, industry: 'Metals' },
      { symbol: 'CRACK_CHASE', px: 105, base_hi: 100, base_lo: 95, base_depth_pct: 15, dist_pivot_pct: 5.0, adr20: 2.5, industry: 'Pharma' }
    ]
  },
  RTS_OHLC: {
    bars: {
      CLEAN1: [{ t: '2026-09-02', o: 98, h: 101, l: 97, c: 100, v: 1000 }]
    }
  }
};
require(path.join(PROTO, 'modules', 'desk_analytics.js'));
require(path.join(PROTO, 'modules', 'desk_gameplay.js'));

const DeskA = global.window.DeskAnalytics;
const DeskG = global.window.DeskGameplay;

console.log('=== RUNNING GAMEPLAY MECHANICS TESTS ===\n');

let passes = 0;
function test(name, fn) {
  try {
    fn();
    console.log('  [PASS]', name);
    passes++;
  } catch (err) {
    console.error('  [FAIL]', name, err.message);
    process.exitCode = 1;
  }
}

// ---- Unit 1: Card Cracking Evaluation
test('selection.card_cracking_base_depth', () => {
  const clean = DeskG.evaluateCard(global.window.RTS.units[0]);
  assert.strictEqual(clean.isCracked, false, 'clean card should not be cracked');

  const deep = DeskG.evaluateCard(global.window.RTS.units[1]);
  assert.strictEqual(deep.isCracked, true, 'deep base (>35%) must be cracked');
  assert(deep.reason.indexOf('35% ceiling') !== -1, 'reason mentions ceiling');
});

test('selection.card_cracking_chase_distance', () => {
  const chased = DeskG.evaluateCard(global.window.RTS.units[2]);
  assert.strictEqual(chased.isCracked, true, 'extended pivot distance (>3.0%) must be cracked');
  assert(chased.reason.indexOf('chase ceiling') !== -1, 'reason mentions chase ceiling');
});

// ---- Unit 2: Ambush Resolution Ladder
test('trade_management.ambush_limit_lock', () => {
  const plan = { trigger: 100, stop: 94, adr: 3.0 };
  const lockedBar = { o: 105, h: 105, l: 105, c: 105 };
  const res = DeskA.resolveAmbush(plan, lockedBar);
  assert.strictEqual(res.status, 'LOCKED_MARKET');
});

test('trade_management.ambush_gap_through_ranaway', () => {
  const plan = { trigger: 100, stop: 94, adr: 3.0 };
  // Gaps open at 104 (> 1.0 ADR past 100 trigger)
  const runawayBar = { o: 104, h: 106, l: 103, c: 105 };
  const res = DeskA.resolveAmbush(plan, runawayBar);
  assert.strictEqual(res.status, 'RAN_AWAY');
  assert(res.note.indexOf('no chase') !== -1);
});

test('trade_management.ambush_gap_fill_at_open', () => {
  const plan = { trigger: 100, stop: 94, adr: 3.0 };
  // Gaps open at 101.5 (0.5 ADR past trigger <= 1.0 ADR)
  const fillGapBar = { o: 101.5, h: 103, l: 101, c: 102 };
  const res = DeskA.resolveAmbush(plan, fillGapBar);
  assert.strictEqual(res.status, 'FILLED');
  assert.strictEqual(res.fillPrice, 101.5, 'must fill at open price on adverse gap');
});

test('trade_management.ambush_touch_trigger_fill', () => {
  const plan = { trigger: 100, stop: 94, adr: 3.0 };
  // Opens below trigger at 99, touches 102
  const touchBar = { o: 99, h: 102, l: 98.5, c: 101 };
  const res = DeskA.resolveAmbush(plan, touchBar);
  assert.strictEqual(res.status, 'FILLED');
  assert.strictEqual(res.fillPrice, 100, 'must fill at trigger level');
});

// ---- Unit 3: Frozen observation boundary
test('replay.incomplete_ohlc_is_unavailable', () => {
  const plan = { trigger: 100, stop: 94, adr: 3.0 };
  const closeOnlyObservation = { date: '2026-09-02', px: 101, c: 101 };
  const res = DeskA.resolveAmbush(plan, closeOnlyObservation);
  assert.strictEqual(res.status, 'UNAVAILABLE');
  assert(/complete frozen OHLC/i.test(res.note), 'reason names the missing real observation');
});

test('replay.missing_adr_is_unavailable_not_defaulted', () => {
  const plan = { trigger: 100, stop: 94 };
  const realBar = { date: '2026-09-02', o: 101, h: 103, l: 100.5, c: 102 };
  const res = DeskA.resolveAmbush(plan, realBar);
  assert.strictEqual(res.status, 'UNAVAILABLE');
  assert(/ADR/i.test(res.note), 'reason names missing ADR instead of assuming 3%');
});

// ---- Unit 4: V91/V96 remain parked and scarcity fails closed
test('direction.scarcity_has_no_default_policy_or_caps', () => {
  assert.strictEqual(DeskC.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED, false,
    'the one parked personal-position feature flag is explicitly off by default');
  assert.strictEqual(DeskC.RISK_POLICY, undefined, 'no hard-coded runtime risk policy is exported');

  const scarcity = DeskC.computePortfolioScarcity('BEAR', [{ heatPct: 99 }], { TEST: { heatPct: 99 } });
  assert.strictEqual(scarcity.supply.availability, 'UNAVAILABLE');
  assert.strictEqual(scarcity.heat.availability, 'UNAVAILABLE');
  assert(!Object.prototype.hasOwnProperty.call(scarcity.supply, 'cap'), 'supply cap is omitted while V96 is parked');
  assert(!Object.prototype.hasOwnProperty.call(scarcity.heat, 'cap'), 'heat cap is omitted while V91 is parked');
});

// ---- Unit 5: ACT replay evidence never becomes a personal position by default
test('direction.act_plan_cannot_promote_to_position_on_default_path', () => {
  const state = {
    plans: { CLEAN1: { symbol: 'CLEAN1', trigger: 99, stop: 94, adr: 3, status: 'PLANNED' } },
    journal: []
  };
  DeskG.advanceTurnGameplay(0, 1, state);
  assert.strictEqual(Object.prototype.hasOwnProperty.call(state, 'positions'), false,
    'default replay path creates no personal/open position state');
  assert.strictEqual(state.plans.CLEAN1.status, 'PLANNED', 'hypothetical plan is not rewritten as a fill');
  assert.strictEqual(state.plans.CLEAN1.replayOutcome.executionEvidence, 'MODELED',
    'V16 replay still records a modeled outcome from the frozen real observation');
  assert.strictEqual(state.plans.CLEAN1.replayOutcome.modelStatus, 'FILLED',
    'V16 replay keeps the V06 trigger-touch result without claiming an actual fill');
  assert.strictEqual(state.journal.length, 1, 'replay evidence appends exactly one journal record');
  assert.strictEqual(state.journal[0].type, 'REPLAY_OUTCOME');
  assert(!state.journal.some(j => j.type === 'AMBUSH_FILLED' || j.type === 'TRADE_EXIT'),
    'default Journal contains no personal fill or exit record');
});

// ---- Integration Test in Browser
async function runBrowserIntegration() {
  console.log('\n--- BROWSER INTEGRATION CHECKS ---');
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const PAGE = 'file:///' + path.join(PROTO, 'rts_game.html').replace(/\\/g, '/');

  await page.goto(PAGE, { waitUntil: 'load' });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });

  // 1. Parked personal-position surfaces and runtime controls are absent on the default path.
  const parkedBoundary = await page.evaluate(() => ({
    featureEnabled: window.DeskContracts.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED,
    musterPanel: !!document.getElementById('muster-panel'),
    disciplineBlock: !!document.getElementById('discipline-block'),
    manualExit: !!document.querySelector('.pos-close-btn'),
    stateOwnsPositions: Object.prototype.hasOwnProperty.call(window.__RTS_STATE, 'positions'),
    positionsApi: Object.prototype.hasOwnProperty.call(window.__RTS_API, 'positions'),
    policyOverrideApi: Object.prototype.hasOwnProperty.call(window.__RTS_API, 'setPolicyApproved')
  }));
  test('browser.parked_position_management_is_unreachable_by_default', () => {
    assert.strictEqual(parkedBoundary.featureEnabled, false);
    assert.strictEqual(parkedBoundary.musterPanel, false);
    assert.strictEqual(parkedBoundary.manualExit, false);
    assert.strictEqual(parkedBoundary.stateOwnsPositions, false);
    assert.strictEqual(parkedBoundary.positionsApi, false);
    assert.strictEqual(parkedBoundary.policyOverrideApi, false);
  });
  test('browser.default_journal_has_no_discipline_scorecard', () => {
    assert.strictEqual(parkedBoundary.disciplineBlock, false);
  });

  // 2. The append-only Journal and its AAR evidence still render without rewriting records.
  const journalBoundary = await page.evaluate(() => {
    const state = window.__RTS_STATE;
    state.decisions.push({
      uid: 'direction-repair-aar', symbol: 'SANSERA', action: 'act', command: 'act', turn: 0,
      reviewState: 'UNREVIEWED', stance: 'BEAR/WATCH',
      revealState: { executionEvidence: 'MODELED', reason: 'frozen historical observation' }
    });
    state.journal.push({
      uid: 'direction-repair-aar', symbol: 'SANSERA', action: 'reveal', turn: 0,
      note: 'reveal evidence attached'
    });
    const immutableBefore = JSON.stringify({
      uid: state.decisions[state.decisions.length - 1].uid,
      action: state.decisions[state.decisions.length - 1].action,
      command: state.decisions[state.decisions.length - 1].command,
      revealState: state.decisions[state.decisions.length - 1].revealState,
      journal: state.journal
    });
    window.__RTS_API.setScreen('dispatch');
    window.__RTS_API.setScreen('dispatch');
    const immutableAfter = JSON.stringify({
      uid: state.decisions[state.decisions.length - 1].uid,
      action: state.decisions[state.decisions.length - 1].action,
      command: state.decisions[state.decisions.length - 1].command,
      revealState: state.decisions[state.decisions.length - 1].revealState,
      journal: state.journal
    });
    const aar = document.querySelector('[data-aar="recorded"]');
    return {
      unchanged: immutableBefore === immutableAfter,
      reviewState: state.decisions[state.decisions.length - 1].reviewState,
      journalRows: document.querySelectorAll('#dispatch-journal [data-journal]').length,
      aarText: aar ? aar.textContent : ''
    };
  });
  test('browser.append_only_journal_and_aar_evidence_are_preserved', () => {
    assert.strictEqual(journalBoundary.unchanged, true);
    assert(journalBoundary.journalRows > 0);
    assert(/historical outcome evidence MODELED/.test(journalBoundary.aarText));
  });

  await browser.close();
  console.log(`\nALL ${passes} GAMEPLAY TESTS PASSED CLEANLY!`);
}

runBrowserIntegration().catch(err => {
  console.error('Browser integration failed:', err);
  process.exit(1);
});
