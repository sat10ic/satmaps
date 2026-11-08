const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const sourcePath = path.resolve(__dirname, '../../ui/js/live_facet.js');
const source = fs.readFileSync(sourcePath, 'utf8');

class Node {
  constructor(tag) {
    this.tagName = tag;
    this.className = '';
    this.children = [];
    this._text = '';
    this.hidden = false;
  }
  appendChild(child) { this.children.push(child); return child; }
  set innerHTML(value) { this.children = []; this._text = ''; }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(''); }
}

function render(doc, now = Date.parse('2026-10-02T10:15:00+05:30')) {
  const root = new Node('section');
  const document = {
    readyState: 'complete',
    createElement: tag => new Node(tag),
    getElementById: id => id === 'live-facet' ? root : null,
    addEventListener: () => {}
  };
  const window = {};
  class FixedDate extends Date {
    constructor(...args) { super(...(args.length ? args : [now])); }
    static now() { return now; }
  }
  if (doc !== undefined) window.LIVE_SHORTLIST = doc;
  vm.runInNewContext(source, { document, window, isNaN, String, Date: FixedDate, Array, Math });
  return { root, text: () => root.textContent, window };
}

function test(name, fn) {
  fn();
  process.stdout.write(`PASS ${name}\n`);
}

test('no payload is disabled, never delayed', () => {
  const page = render();
  assert.match(page.text(), /DISABLED/);
  assert.doesNotMatch(page.text(), /DELAYED/);
});

test('missing source metadata stays explicitly unavailable', () => {
  const page = render({ observations: [], analytics: {} });
  assert.match(page.text(), /DISABLED/);
  assert.doesNotMatch(page.text(), /DELAYED/);
});

test('malformed document collections do not crash mount', () => {
  const page = render({ source: { admissibility: 'research_only' }, observations: {},
    frozen: {}, analytics: { health: { rows: {} } } });
  assert.match(page.text(), /research/i);
  assert.doesNotMatch(page.text(), /undefined|null/);
});

test('latest observation uses parsed instant, not lexical offset text', () => {
  const page = render({ source: { admissibility: 'licensed', delay_seconds: 900,
      provider: 'fixture', transport: 'replay', session: '2026-10-02' },
    poll: { exchange_age_budget_seconds: 180 },
    observations: [
      { exchange_ts: '2026-10-02T10:00:00+05:30', available: true, identity_status: 'validated', symbol: 'X', series: 'EQ', session: '2026-10-02' },
      { exchange_ts: '2026-10-02T05:00:00Z', available: true, identity_status: 'validated', symbol: 'X', series: 'EQ', session: '2026-10-02' }
    ], frozen: [], analytics: {} });
  assert.match(page.text(), /last observation: 2026-10-02T10:00:00\+05:30/);
  assert.match(page.text(), /Future-dated observation excluded/);
  assert.match(page.text(), /STALE/);
});

test('missing alert fields render unavailable without invented units or nulls', () => {
  const page = render({ source: { admissibility: 'research_only' }, observations: [],
    frozen: [], analytics: { alerts: {} } });
  assert.doesNotMatch(page.text(), /undefined|null/);
  assert.match(page.text(), /n=unavailable/);
  assert.match(page.text(), /false-alert rate unavailable/);
});

test('health labels explain exchange time, daily range units and direction plainly', () => {
  const page = render({ source: { admissibility: 'research_only' }, observations: [], frozen: [],
    analytics: { health: { rows: [{ symbol: 'X', state: 'above', distance_pct: 1.2,
      adr_units: 0.5, strengthening: true, exchange_ts: '2026-10-02T10:00:00+05:30' }] } } });
  assert.match(page.text(), /Distance in daily range units \(ADR\)/);
  assert.match(page.text(), /Daily range units compare the sampled distance with the supplied average daily range \(ADR\)/);
  assert.match(page.text(), /Price rising\?/);
  assert.match(page.text(), /Exchange time/);
  assert.match(page.text(), /Review sampled observations/);
});

test('exchange age and received age stay separate and use parsed timestamps', () => {
  const page = render({ source: { admissibility: 'research_only', delay_seconds: 900, provider: 'fixture', session: '2026-10-02' },
    generated_at: '2026-10-02T10:15:00+05:30',
    observations: [{ exchange_ts: '2026-10-02T10:00:00+05:30', received_at: '2026-10-02T10:05:00+05:30',
      available: true, identity_status: 'validated', symbol: 'X', series: 'EQ', session: '2026-10-02' }],
    frozen: [{ source_session: '2026-10-01' }], analytics: {} });
  assert.match(page.text(), /exchange age: 15m old/);
  assert.match(page.text(), /received age: 10m old/);
  assert.match(page.text(), /observed session: 2026-10-02/);
  assert.match(page.text(), /declared source delay: 900s/);
  const naiveReceive = render({ source: { admissibility: 'research_only' }, generated_at: '2026-10-02T10:15:00+05:30',
    observations: [{ exchange_ts: '2026-10-02T10:00:00+05:30', received_at: '2026-10-02T10:05:00',
      available: true, identity_status: 'validated', symbol: 'X', series: 'EQ', session: '2026-10-02' }],
    frozen: [], analytics: {} });
  assert.match(naiveReceive.text(), /exchange age: 15m old/);
  assert.match(naiveReceive.text(), /received age: age unavailable/);
});

test('licensed badge requires admitted source metadata and valid current observations', () => {
  const base = { source: { admissibility: 'licensed', delay_seconds: 0, transport: 'replay', session: '2026-10-02' },
    poll: { exchange_age_budget_seconds: 180 }, frozen: [], analytics: {},
    observations: [{ exchange_ts: '2026-10-02T10:10:00+05:30', received_at: '2026-10-02T10:10:00+05:30',
      available: true, identity_status: 'validated', symbol: 'X', series: 'EQ', session: '2026-10-02' }] };
  const missingProvider = render(base);
  assert.match(missingProvider.text(), /SOURCE STATUS UNAVAILABLE/);
  assert.doesNotMatch(missingProvider.text(), /NEAR-LIVE/);
  const futureOnly = render({ ...base, source: { ...base.source, provider: 'fixture' },
    observations: [{ ...base.observations[0], exchange_ts: '2026-10-02T10:16:00+05:30' }] });
  assert.match(futureOnly.text(), /SOURCE STATUS UNAVAILABLE/);
  assert.match(futureOnly.text(), /Future-dated observation excluded/);
  assert.match(futureOnly.text(), /exchange age: age unavailable/);
  const naiveOnly = render({ ...base, source: { ...base.source, provider: 'fixture' },
    observations: [{ ...base.observations[0], exchange_ts: '2026-10-02T10:10:00' }] });
  assert.match(naiveOnly.text(), /SOURCE STATUS UNAVAILABLE/);
  assert.match(naiveOnly.text(), /exchange age: age unavailable/);
});

test('sampled lifecycle gaps, volume units, peer basis and untested outcomes render', () => {
  const page = render({ source: { admissibility: 'research_only' }, observations: [], frozen: [],
    analytics: {
      lifecycle: { path: ['ABOVE_ON_FIRST_OBSERVATION', 'OBSERVED_HOLD', 'OBSERVED_FAILED'],
        dwells: [{ from: 'ABOVE_ON_FIRST_OBSERVATION', to: 'OBSERVED_HOLD', seconds: 60 }],
        gaps: [{ from: 'OBSERVED_HOLD', to: 'OBSERVED_FAILED', seconds: 600 }] },
      volume: { state: 'ok', increment: 600, volume_unit: 'shares', window_seconds: 300, rate_per_min: 120 },
      peers: { covered: 2, cohort_size: 3, mean_change: 1.5, change_unit: 'INR',
        change_definition: 'raw LTP change in source price units; not percent', coverage_note: 'same session only' },
      alerts: { n: 3, failures: 1, false_alert_rate: 'unavailable', source_delay_seconds: 900,
        false_alert_state: 'not_evaluated',
        outcome_state: 'not_evaluated', outcome_reason: 'no authorized outcome horizon supplied',
        outcome_horizon_seconds: 'unavailable', outcome_n: 0, outcome_missingness: 'no prospective outcomes counted',
        disclaimer: 'sampled only; not a fill' }
    } });
  assert.match(page.text(), /Observed states: ABOVE_ON_FIRST_OBSERVATION → OBSERVED_HOLD → OBSERVED_FAILED/);
  assert.match(page.text(), /600 shares/);
  assert.match(page.text(), /120 shares per minute/);
  assert.match(page.text(), /raw LTP change in source price units; not percent/);
  assert.match(page.text(), /Prospective outcomes: Not evaluated/);
  assert.match(page.text(), /Call-rate review: Not evaluated/);
  assert.match(page.text(), /no authorized outcome horizon supplied/);
  assert.match(page.text(), /Sampled time gap: 600 seconds/);
});

process.stdout.write('9/9 PASS\n');
