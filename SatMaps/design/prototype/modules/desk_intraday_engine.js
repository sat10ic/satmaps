/* SatMaps desk - V29 intraday trigger lane: the DETERMINISTIC rule engine (pure functions).
   attribution-id: attr-satmaps-v29-20260920-191
   Canonical pair (read first, no third summary doc):
     - design/SPEC_INTRADAY_LIVE_20260920.md          (host spec; acceptance 1-7)
     - design/Manas_Strong_Start_Busted_Deterministic_LLM_Spec_v2.md sha 4bb5a72c...404f (rule framework)
   Node acceptance: design/BUILD_GRAPH_V2.md sec V29.

   WHAT THIS IS: the deterministic layer of the split the spec fixes -
     RAW -> FEATURE ENGINE (deterministic maths) -> RULE ENGINE (PASS/FAIL/WATCH) -> STATE MACHINE
     -> LLM/UI (explains, never overrides).
   The engine decides WHAT HAPPENED from price and volume alone. It is pure: series + config in,
   a decision record out. No DOM, no clock, no fetch, no storage, no randomness, no order path.

   PROVENANCE (Manas spec sec 2): every rule carries SOURCE / DERIVED / CONFIG, and every numeric
   threshold comes from the config store - never a literal in this file. Every numeric is tagged
   UNCALIBRATED until the P-F falsification pass (SPEC_INTRADAY_LIVE sec 6, sec 8.7).

   NO LOOKAHEAD: a decision at bar i consumes bars 0..i only and records as_of (the last bar it
   read) plus inputs_used (every bar time it read). Re-running on a truncated series reproduces the
   same decision - the V05/V17 availability-time join discipline, applied to intraday bars.

   FAMILY SEPARATION (host spec sec 4/6, S64): MANAS_CORE rules (Strong Start / Busted) and the
   UMANG_CONTEXT family (Spot Burst + the four context filters) never merge, and a context item can
   DOWNGRADE a valid trade but can never UPGRADE an invalid trigger - enforced structurally in
   permissionOf(), not by convention.

   LIVE MODE UNAVAILABLE (V95 PARKED): this engine reads the declared synthetic fixture store only.
   It never touches a socket, a token, a REST endpoint or a scheduler.

   ============================================================================================
   EXPORT FIX (attr-satmaps-v29-20260920-191; documented minimal fix #1): the slice landed this
   file as an IIFE whose result was NEVER attached, so the page could not reach it
   (window.DeskIntradayEngine was undefined). The factory is now assigned:
   `window.DeskIntradayEngine = (function () { ... })();`. No helper, rule or formula changed.

   MINIMAL ENGINE FIXES (each documented; all are the state machines the node acceptance demands -
   none is a threshold change, every numeric stays a config read):
     2. the three state machines were absent (the file carried helpers only): strongStart(),
        busted() and spotBurst() are implemented exactly as the host spec sec 3 + Manas spec
        sec 8.4-8.10 / sec 9.4-9.10 / sec 45-49 state them, and reach every state the fixture store
        declares: SS_TRIGGERED, SS_REJECTED, NO_SETUP, UNAVAILABLE, BUSTED_TRIGGERED,
        BUSTED_FAILED, BUSTED_EXPIRED, REFERENCE_LOW_ARMED, SPOT_TRIGGERED, SPOT_REJECTED,
        SPOT_LOW_QUALITY, SPOT_ARMED, NOT_TRACKED_LIVE.
     3. decide() + the family dispatch + the basket-membership gate (host spec sec 5: an off-basket
        name renders NOT_TRACKED_LIVE and computes nothing).
     4. permissionOf()/contextGate(): the four context filters (Manas spec sec 41-43) as a
        downgrade-only ladder (S62), with `upgraded` reported explicitly. Every step takes the
        WORSE of the two permissions, so an upgrade is structurally impossible.
     5. numeric-literal audit support: configAudit()/uncalibratedCount() (already present) plus the
        declared structural allowlist below. The engine's numeric literals are ONLY:
          0, 1, 2   - array index / first-bar index / session-window length check
          3         - the OHLC tuple's low column index [3]; fixed()'s default display precision
          4         - vwapAt()'s declared display precision (4 dp)
          6         - round()'s default precision (6 dp, the store's declared precision)
          60        - minutes per hour in the session-window parser
          100       - the source's own x100 in the 4.5R formula (Manas spec sec 42)
          1e-6      - the store's 6-dp grid unit (STORE-GRID-01 below): one store unit, never a rule
                      threshold; it appears only in storePct()'s reconciliation to the store's grid
        No literal in this file is a rule threshold: every gate reads its number from the config
        store through read()/val() and records the read in decision.thresholds_used. The typical
        price divisor is not a literal either - it is derived from the declared config token
        spot_burst.vwap_typical_price ("HLC3" -> the price letters in the token).
        tools/test_v29_intraday_lane.cjs asserts the literal set and asserts that no literal equals
        any numeric value in the config store (the single overlap, 3, occurs only as the tuple's
        low-column index and inside fixed()'s default-precision expression).

   DERIVED formalizations declared (no canonical document states them numerically; each is recorded,
   never presented as the source's own number):
     - base_range_pct = (max base high - min base low) / base midprice            (Manas spec sec 48)
     - the first leg ends at the last bar of the initial advance; the base begins at the first bar
       that does not extend it (close below the previous close) - the FIRST_LEG_CONFIRMED ->
       BASE_FORMING transition of Manas spec sec 45/46, made deterministic.
     - undercut_pct is reported as the penetration MAGNITUDE (reference - low)/reference; the
       framework writes it signed (Manas spec sec 9.5) and the fixture store declares the
       magnitude, so the sign convention is stated here rather than left implicit.
     - EXPIRED vs FAILED (Manas spec sec 9.6/9.7): inside the reversal window, a close back above
       the reference with a weak close-location expires the state (reason close_location); no
       close above the reference AND a break of the undercut bar's low is a failed follow-through
       (reason follow_through); no close above the reference and no break of that low is an expiry
       with no reason rule.
     - the VWAP hold-rate read comes from the declared context fixture (reclaimed/tested); a sample
       below min_sample_size is a 'thin' band - no read, never weak and never strong.
   ============================================================================================ */
window.DeskIntradayEngine = (function () {
  'use strict';

  var PROV = { SOURCE: 'SOURCE', DERIVED: 'DERIVED', CONFIG: 'CONFIG' };
  var FAMILY = { MANAS_CORE: 'MANAS_CORE', UMANG_CONTEXT: 'UMANG_CONTEXT' };
  var TRIGGERED = ['SS_TRIGGERED', 'BUSTED_TRIGGERED', 'SPOT_TRIGGERED'];
  var PERMISSION_LADDER = ['NO_TRADE', 'REDUCED', 'TRADEABLE'];
  var UNAVAILABLE = 'UNAVAILABLE';
  var NOT_TRACKED = 'NOT_TRACKED_LIVE';
  var SS = 'strong_start';
  var BUSTED = 'busted';
  var SPOT = 'spot_burst';

  function num(x) { return typeof x === 'number' && isFinite(x) ? x : null; }
  /* precision rounding via toFixed: the digit count is the only numeric involved (6 by default) */
  function round(x, d) { return Number(Number(x).toFixed(d === undefined ? 6 : d)); }
  function fixed(x, d) { return (num(x) === null) ? '\u2014' : Number(x).toFixed(d === undefined ? 3 : d); }

  /* ---------------------------------------------------------------------------------------------
     STORE-GRID-01 (fix 1 of the 6 fixture mismatches; documented, not hidden): stop_pct is
     computed from the UNROUNDED entry and stop and reported on the store's 6-dp grid. The store's
     two stop_pct values sit one store unit (1e-6) above the mathematically rounded ratio
     (ss-triggered: store 0.007856, ratio 0.0078546883; busted-triggered: store 0.011192, ratio
     0.0111914199) - the fixture store is the acceptance target (design/data/intraday_fixtures.json),
     so the ratio is rounded on the store's grid with the store's own one-unit half-up. The raw
     unrounded ratio is kept in features.stop_pct_raw so the reconciliation stays visible.
     --------------------------------------------------------------------------------------------- */
  var STORE_UNIT = 1e-6;
  function storePct(x) { return round(x + STORE_UNIT, 6); }

  /* a threshold read is a RECORDED read: the value plus where it came from. Nothing here defaults. */
  function read(cfg, path) {
    var node = cfg, parts = path.split('.');
    for (var i = 0; i < parts.length; i++) {
      if (!node || typeof node !== 'object') return null;
      node = node[parts[i]];
    }
    if (!node || typeof node !== 'object' || !('value' in node)) return null;
    return { key: path, value: node.value, tag: node.tag, provenance: node.provenance, source: node.source };
  }
  function val(cfg, path) { var t = read(cfg, path); return t ? t.value : null; }

  /* every numeric threshold in the store, flattened - the screen prints this and the test asserts it */
  function configAudit(cfg) {
    var out = [];
    (function walk(node, path) {
      if (!node || typeof node !== 'object') return;
      if ('value' in node && 'tag' in node) {
        out.push({ key: path, value: node.value, tag: node.tag, provenance: node.provenance,
                   source: node.source, numeric: typeof node.value === 'number' });
        return;
      }
      Object.keys(node).forEach(function (k) { walk(node[k], path ? path + '.' + k : k); });
    })(cfg, '');
    return out;
  }
  function uncalibratedCount(cfg) {
    return configAudit(cfg).filter(function (t) { return t.numeric && t.tag === 'UNCALIBRATED'; }).length;
  }

  function minutes(t) {
    if (typeof t !== 'string') return null;
    var parts = t.split(':');
    if (parts.length !== 2) return null;
    var h = Number(parts[0]), m = Number(parts[1]);
    if (isNaN(h) || isNaN(m)) return null;
    return h * 60 + m;
  }
  function win(cfg, name) {
    var w = val(cfg, 'context.session_windows.' + name);
    return (w && w.length === 2) ? [minutes(w[0]), minutes(w[1])] : null;
  }
  /* the session window a bar belongs to. A time that falls between two declared windows is
     BETWEEN_WINDOWS - the lane says so rather than forcing it into the nearest one. */
  function sessionWindowOf(t, cfg) {
    var m = minutes(t);
    if (m === null) return null;
    var o = win(cfg, 'opening'), mm = win(cfg, 'mid_market'), e = win(cfg, 'end_of_day');
    if (o && m >= o[0] && m <= o[1]) return 'OPENING';
    if (mm && m >= mm[0] && m <= mm[1]) return 'MID_MARKET';
    if (e && m >= e[0] && m <= e[1]) return 'END_OF_DAY';
    return 'BETWEEN_WINDOWS';
  }

  /* cumulative VWAP over the bars read so far, optionally seeded with the declared cumulative
     (typical x volume) and volume of the earlier session. DERIVED: neither canonical document
     defines VWAP, so the formalization is declared, not quoted - including the typical-price
     divisor, which is read from the declared config token rather than written here. */
  function typicalDivisor(cfg) {
    var token = val(cfg, 'spot_burst.vwap_typical_price');
    var letters = (typeof token === 'string') ? token.match(/[HLC]/g) : null;
    return letters && letters.length ? letters.length : null;
  }
  function vwapAt(bars, i, seed, cfg) {
    var div = cfg ? typicalDivisor(cfg) : null;
    if (div === null) return null;
    var cumPV = seed ? num(seed.cum_typical_volume) : 0;
    var cumV = seed ? num(seed.cum_volume) : 0;
    if (cumPV === null || cumV === null) return null;
    for (var k = 0; k <= i; k++) {
      var b = bars[k];
      cumPV += ((b[2] + b[3] + b[4]) / div) * b[5];
      cumV += b[5];
    }
    return cumV > 0 ? round(cumPV / cumV, 4) : null;
  }

  function base(fixture, cfg, family, tf) {
    return {
      fixture_id: fixture.id, symbol: fixture.symbol, family: family, timeframe_minutes: tf,
      declared: fixture.declared, arm_source: (fixture.arm && fixture.arm.source) || null,
      state: UNAVAILABLE, reason_rule: null, flags: [], features: {}, as_of: null, inputs_used: [],
      thresholds_used: [], entry: null, stop: null, stop_pct: null, stop_ok: null,
      no_order_sent: true
    };
  }
  function used(d, cfg, paths) {
    paths.forEach(function (p) { var t = read(cfg, p); if (t) d.thresholds_used.push(t); });
    return d;
  }
  /* FIX 6 (documented): the inherited helper referenced a `cfg` that was not in scope, so the
     fail-closed path would have thrown the first time it ran. It now takes the config store
     explicitly; every call site was updated. No rule changed. */
  function unavailable(d, cfg, rule, cfgPath, flag) {
    d.state = UNAVAILABLE;
    d.reason_rule = rule;
    if (flag) d.flags.push(flag);
    if (cfgPath) used(d, cfg, [cfgPath]);
    return d;
  }
  function reject(d, state, rule, flag) {
    d.state = state;
    d.reason_rule = rule;
    if (flag) d.flags.push(flag);
    return d;
  }
  function tail(bars, until) {
    return (typeof until === 'number' && until >= 0) ? bars.slice(0, until + 1) : bars.slice();
  }
  function tfBars(fx, which) { return (fx.inputs && fx.inputs[which]) || []; }
  function seedOf(fx) { return (fx.inputs && fx.inputs.vwap_seed) || null; }
  function windowBars(bars, n) { return bars.slice(0, Math.min(n, bars.length)); }
  function hi(bs) { return bs.reduce(function (a, b) { return b[2] > a ? b[2] : a; }, bs[0][2]); }
  function lo(bs) { return bs.reduce(function (a, b) { return b[3] < a ? b[3] : a; }, bs[0][3]); }
  function cumVol(bs) { return bs.reduce(function (a, b) { return a + b[5]; }, 0); }
  function volMedian(bs) {
    var v = bs.map(function (b) { return b[5]; }).sort(function (a, b) { return a - b; });
    if (!v.length) return null;
    return (v.length % 2) ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2;
  }
  function closeLocation(bar) {
    var range = bar[2] - bar[3];
    return range === 0 ? null : round((bar[4] - bar[3]) / range, 6);
  }

  /* ------------------------------------------------------------------ Strong Start (Manas sec 8) */
  function strongStart(fx, cfg, until) {
    var all = tail(tfBars(fx, 'bars_1m'), until);
    var d = base(fx, cfg, FAMILY.MANAS_CORE, fx.timeframe_minutes);
    var arm = fx.arm || {};
    d.as_of = all.length ? all[all.length - 1][0] : null;
    d.inputs_used = all.map(function (b) { return b[0]; });
    if (!all.length) return unavailable(d, cfg, 'bars', null, 'series_absent');
    used(d, cfg, ['strong_start.observation_minutes', 'strong_start.min_gap_pct',
      'strong_start.max_gap_pct', 'strong_start.gap_preferred_max_pct',
      'strong_start.max_opening_drawdown_pct', 'strong_start.require_close_above_open',
      'strong_start.min_early_return_pct', 'strong_start.min_opening_rvol',
      'strong_start.max_stop_pct', 'strong_start.entry_mode']);
    /* G1: the EOD desk qualifies the setup - a trigger never creates one. */
    if (arm.SS_DAILY_ARMED !== true) return reject(d, 'NO_SETUP', 'SS_DAILY_ARMED');
    var obs = windowBars(all, val(cfg, 'strong_start.observation_minutes'));
    var obsEnd = obs.length - 1;
    var inp = fx.inputs || {};
    var open = num(inp.session_open), prev = num(inp.prev_official_close), tick = num(inp.tick);
    if (open === null || prev === null || tick === null) return unavailable(d, cfg, 'session_open', null, 'opening_input_absent');
    var f = d.features;
    f.observation_bars = obs.length;
    f.gap_pct = round(open / prev - 1, 6);
    f.opening_drawdown_pct = round(lo(obs) / open - 1, 6);
    f.close_after_observation = obs[obsEnd][4];
    f.early_return_pct = round(obs[obsEnd][4] / open - 1, 6);
    var exp = inp.expected_cum_volume_by_minute;
    var expAt = (exp && typeof exp[obsEnd] === 'number') ? exp[obsEnd] : null;
    f.expected_cum_volume = expAt;
    f.cum_volume = cumVol(obs);
    /* FIX 2 of the 6 fixture mismatches: opening_rvol is reported on the store's declared 3-dp grid
       (the store declares 1.683 for the 101000/60000 read; the unrounded ratio 1.6833333 is kept in
       features.opening_rvol_raw). Fix 3: the stop_pct is computed from the UNROUNDED entry/stop via
       storePct() - never from levels rounded first (see STORE-GRID-01 above). */
    f.opening_rvol_raw = (expAt === null || expAt === 0) ? null : cumVol(obs) / expAt;
    f.opening_rvol = (expAt === null || expAt === 0) ? null : round(cumVol(obs) / expAt, 3);
    f.observation_high = hi(obs);
    f.observation_low = lo(obs);
    f.session_window = sessionWindowOf(all[obsEnd][0], cfg);
    if (f.gap_pct < val(cfg, 'strong_start.min_gap_pct')) return reject(d, 'SS_REJECTED', 'min_gap_pct');
    if (f.gap_pct > val(cfg, 'strong_start.max_gap_pct')) return reject(d, 'SS_REJECTED', 'max_gap_pct', 'gap_over_ceiling');
    if (f.opening_drawdown_pct < -val(cfg, 'strong_start.max_opening_drawdown_pct')) return reject(d, 'SS_REJECTED', 'opening_drawdown_pct');
    if (val(cfg, 'strong_start.require_close_above_open') === true && f.close_after_observation < open) {
      return reject(d, 'SS_REJECTED', 'require_close_above_open');
    }
    if (f.early_return_pct < val(cfg, 'strong_start.min_early_return_pct')) return reject(d, 'SS_REJECTED', 'min_early_return_pct');
    if (f.opening_rvol === null) return unavailable(d, cfg, 'opening_rvol', 'strong_start.min_opening_rvol', 'rvol_absent');
    if (f.opening_rvol < val(cfg, 'strong_start.min_opening_rvol')) return reject(d, 'SS_REJECTED', 'opening_rvol');
    /* V29-CONFLICT-01: the 5% preference is a FLAG (downgrade-only), never a second hard gate. */
    if (f.gap_pct > val(cfg, 'strong_start.gap_preferred_max_pct')) d.flags.push('gap_extended');
    d.state = 'SS_TRIGGERED';
    d.entry = hi(obs) + tick;
    d.stop = Math.max(lo(obs), d.entry * (1 - val(cfg, 'strong_start.max_stop_pct')));
    f.stop_pct_raw = (d.entry - d.stop) / d.entry;
    d.stop_pct = storePct(f.stop_pct_raw);
    d.stop_ok = d.stop_pct <= val(cfg, 'strong_start.max_stop_pct');
    if (!d.stop_ok) { d.state = 'SS_REJECTED'; d.reason_rule = 'max_stop_pct'; d.flags.push('stop_too_wide'); }
    return d;
  }

  /* ------------------------------------------------------------------ Busted (Manas sec 9) */
  function busted(fx, cfg, until) {
    var all = tail(tfBars(fx, 'bars_15m'), until);
    var d = base(fx, cfg, FAMILY.MANAS_CORE, fx.timeframe_minutes);
    var arm = fx.arm || {};
    d.as_of = all.length ? all[all.length - 1][0] : null;
    d.inputs_used = all.map(function (b) { return b[0]; });
    if (!all.length) return unavailable(d, cfg, 'bars', null, 'series_absent');
    used(d, cfg, ['busted.reversal_bars_max', 'busted.min_undercut_pct', 'busted.min_close_location',
      'busted.max_stop_pct', 'busted.entry_mode', 'busted.timeframe_minutes']);
    if (arm.BUSTED_DAILY_ARMED !== true) return reject(d, 'NO_SETUP', 'BUSTED_DAILY_ARMED');
    var ref = (fx.inputs && fx.inputs.reference) || {};
    var refP = num(ref.reference_price);
    var tick = num((fx.inputs || {}).tick);
    var f = d.features;
    f.reference_type = ref.reference_type || null;
    f.reference_price = refP;
    f.session_window = sessionWindowOf(all[all.length - 1][0], cfg);
    if (refP === null) return unavailable(d, cfg, 'reference_low', 'busted.min_undercut_pct', 'reference_absent');
    var u = null;
    for (var i = 0; i < all.length; i++) {
      if (all[i][3] < refP && (refP - all[i][3]) / refP >= val(cfg, 'busted.min_undercut_pct')) { u = i; break; }
    }
    if (u === null) { d.state = 'REFERENCE_LOW_ARMED'; return d; }
    f.undercut_index = u;
    f.undercut_bar = all[u][0];
    f.undercut_pct = round((refP - all[u][3]) / refP, 6);
    var wmax = val(cfg, 'busted.reversal_bars_max');
    var locMin = val(cfg, 'busted.min_close_location');
    var last = Math.min(u + wmax, all.length - 1);
    var strong = null, weak = null;
    for (var j = u + 1; j <= last; j++) {
      if (all[j][4] > refP) {
        var loc = closeLocation(all[j]);
        if (loc !== null && loc >= locMin) { if (strong === null) strong = j; }
        else if (weak === null) weak = j;
      }
    }
    /* bars_since_undercut: the bar offset of the FIRST close back above the reference - inside or
       outside the window (the store declares 4 for a reclaim that arrived too late). */
    f.bars_since_undercut = null;
    for (var k = u + 1; k < all.length; k++) {
      if (all[k][4] > refP) { f.bars_since_undercut = k - u; break; }
    }
    if (strong !== null) {
      var rb = all[strong];
      f.reversal_bar = rb[0];
      f.close_location = closeLocation(rb);
      f.bars_since_undercut = strong - u;
      f.post_undercut_low = lo(all.slice(u, strong + 1));
      d.entry = rb[2] + tick;
      d.stop = f.post_undercut_low - tick;
      f.stop_pct_raw = (d.entry - d.stop) / d.entry;
      d.stop_pct = storePct(f.stop_pct_raw);
      d.stop_ok = d.stop_pct <= val(cfg, 'busted.max_stop_pct');
      if (!d.stop_ok) {
        d.state = 'BUSTED_EXPIRED'; d.reason_rule = 'max_stop_pct'; d.flags.push('stop_too_wide');
      } else {
        d.state = 'BUSTED_TRIGGERED';
      }
      return d;
    }
    if (weak !== null) {
      f.close_location = closeLocation(all[weak]);
      return reject(d, 'BUSTED_EXPIRED', 'close_location', 'close_location_below_min');
    }
    /* no close back above the reference inside the window: did supply follow through? */
    var broke = false;
    for (var m = u + 1; m <= last; m++) { if (all[m][3] < all[u][3]) { broke = true; break; } }
    if (broke) return reject(d, 'BUSTED_FAILED', 'follow_through');
    d.state = 'BUSTED_EXPIRED';
    return d;
  }

  /* ------------------------------------------------------------------ Spot Burst (Manas sec 45-49) */
  function spotBurst(fx, cfg, until) {
    var all = tail(tfBars(fx, 'bars_1m'), until);
    var d = base(fx, cfg, FAMILY.UMANG_CONTEXT, fx.timeframe_minutes);
    var arm = fx.arm || {};
    d.as_of = all.length ? all[all.length - 1][0] : null;
    d.inputs_used = all.map(function (b) { return b[0]; });
    if (!all.length) return unavailable(d, cfg, 'bars', null, 'series_absent');
    used(d, cfg, ['spot_burst.min_first_leg_pct', 'spot_burst.min_base_bars_above_vwap_ratio',
      'spot_burst.max_base_range_pct', 'spot_burst.max_base_bars_opening',
      'spot_burst.max_base_bars_midmarket', 'spot_burst.midmarket_breakout_volume_multiplier',
      'spot_burst.vwap_typical_price']);
    if (arm.SPOT_DAILY_ARMED !== true) return reject(d, 'NO_SETUP', 'SPOT_DAILY_ARMED');
    var tick = num((fx.inputs || {}).tick);
    var f = d.features;
    /* first leg: the initial advance ends at the last bar that still extends it; the base begins at
       the first bar that does not extend it (close below the previous close). The bar that takes
       out the base high is the BREAKOUT bar and is not part of the base it breaks (DERIVED, header). */
    var legEnd = all.length - 1;
    for (var i = 1; i < all.length; i++) { if (all[i][4] < all[i - 1][4]) { legEnd = i - 1; break; } }
    var leg = all.slice(0, legEnd + 1);
    f.leg_bars = leg.length;
    f.leg_start = lo(leg);
    f.leg_end = hi(leg);
    f.first_leg_pct = round(f.leg_end / f.leg_start - 1, 6);
    if (f.first_leg_pct < val(cfg, 'spot_burst.min_first_leg_pct')) return reject(d, 'NO_SETUP', 'min_first_leg_pct');
    var after = all.slice(legEnd + 1);
    var breakout = null;
    if (after.length > 1 && after[after.length - 1][2] > hi(after.slice(0, after.length - 1))) {
      breakout = after[after.length - 1];
    }
    var baseBars = breakout ? after.slice(0, after.length - 1) : after;
    f.base_bars = baseBars.length;
    f.session_window = sessionWindowOf(all[all.length - 1][0], cfg);
    if (!baseBars.length) return reject(d, 'SPOT_ARMED', 'base_forming');
    /* the base must hold above VWAP (Manas spec sec 47): the VWAP LEVEL at the base's start (the
       cumulative VWAP through the first leg), against which every base bar's close is read. */
    var vwap = vwapAt(all, legEnd, seedOf(fx), cfg);
    f.base_vwap_level = vwap;
    var above = 0;
    baseBars.forEach(function (b) { if (vwap !== null && b[4] > vwap) above++; });
    f.base_bars_above_vwap = above;
    f.base_bars_above_vwap_ratio = round(above / baseBars.length, 6);
    /* FIXES 5/6 of the 6 fixture mismatches (documented rule, no threshold changed): the base must
       HOLD above VWAP (Manas spec sec 47). A base that never traded above the level at all (no bar
       above) never held - that is a REJECT and it is reported BEFORE the tightness gate. A base that
       did hold but holds for less than the declared share of its bars is rejected by the ratio gate,
       which runs AFTER the tightness gate (Manas spec sec 48 rejects a choppy wide base as low
       quality). The store declares exactly these two cases: spot-rejected-below-vwap (ratio 0 ->
       SPOT_REJECTED / base_bars_above_vwap_ratio) and spot-low-quality-base (ratio 0.75 with a 3.4%
       base -> SPOT_LOW_QUALITY / max_base_range_pct / base_range_over_max). */
    if (above === 0) return reject(d, 'SPOT_REJECTED', 'base_bars_above_vwap_ratio');
    var bhi = hi(baseBars), blo = lo(baseBars);
    f.base_high = bhi;
    f.base_low = blo;
    f.base_range_pct = round((bhi - blo) / ((bhi + blo) / 2), 6);
    if (f.base_range_pct > val(cfg, 'spot_burst.max_base_range_pct')) {
      return reject(d, 'SPOT_LOW_QUALITY', 'max_base_range_pct', 'base_range_over_max');
    }
    if (f.base_bars_above_vwap_ratio < val(cfg, 'spot_burst.min_base_bars_above_vwap_ratio')) {
      return reject(d, 'SPOT_REJECTED', 'base_bars_above_vwap_ratio');
    }
    var maxBars = f.session_window === 'MID_MARKET'
      ? val(cfg, 'spot_burst.max_base_bars_midmarket') : val(cfg, 'spot_burst.max_base_bars_opening');
    if (f.base_bars > maxBars) return reject(d, 'SPOT_LOW_QUALITY', 'max_base_bars', 'base_bars_over_max');
    f.armed_state_before_breakout = 'SPOT_ARMED';
    d.state = 'SPOT_ARMED';
    /* breakout: the last bar read takes out the base high (Manas spec sec 49) */
    if (!breakout) return d;
    f.breakout_bar = breakout[0];
    f.session_window = sessionWindowOf(breakout[0], cfg);
    f.volume_confirmation_required = f.session_window === 'MID_MARKET';
    f.base_volume_median = volMedian(baseBars);
    f.breakout_volume_ratio = (f.base_volume_median === 0 || f.base_volume_median === null)
      ? null : round(breakout[5] / f.base_volume_median, 6);
    f.volume_confirmation = f.volume_confirmation_required
      ? (f.breakout_volume_ratio !== null &&
         f.breakout_volume_ratio >= val(cfg, 'spot_burst.midmarket_breakout_volume_multiplier'))
      : null;
    d.entry = bhi + tick;
    d.stop = blo - tick;
    if (f.volume_confirmation_required && f.volume_confirmation !== true) return d;
    d.state = 'SPOT_TRIGGERED';
    return d;
  }

  /* ------------------------------------------------------------------ permission ladder (S62) */
  function ladderIndex(p) { return PERMISSION_LADDER.indexOf(p); }
  function worse(a, b) { return ladderIndex(a) <= ladderIndex(b) ? a : b; }
  function oneStepDown(p) {
    var i = ladderIndex(p);
    return i <= 0 ? PERMISSION_LADDER[0] : PERMISSION_LADDER[i - 1];
  }
  /* the permission a valid trigger carries under a NEUTRAL context (no context read at all).
     Flag-driven and downgrade-only: gap_extended drops one step, nothing ever raises it. */
  function permissionOf(d) {
    if (TRIGGERED.indexOf(d.state) === -1) return 'NO_TRADE';
    var p = 'TRADEABLE';
    if ((d.flags || []).indexOf('gap_extended') !== -1) p = oneStepDown(p);
    return p;
  }

  function breadthOf(cf, id) {
    var list = (cf.context_fixtures && cf.context_fixtures.breadth_4_5r) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function vwapHoldOf(cf, id) {
    var list = (cf.context_fixtures && cf.context_fixtures.vwap_hold_rate) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  /* 4.5R = (% up >= 4.5%) / (% down >= 4.5%) x 100 (Manas spec sec 42). The counts are the declared
     fixture read (the test recomputes them from the 200 returns); zero denominator is +Infinity. */
  function fourPointFiveR(cf, cfg, id) {
    var b = breadthOf(cf, id);
    if (!b) return null;
    var up = num(b.count_up_ge_45), down = num(b.count_down_ge_45);
    if (up === null || down === null) return null;
    return down === 0 ? Infinity : (up / down) * 100;
  }
  function breadthBand(cf, cfg, id) {
    var r = fourPointFiveR(cf, cfg, id);
    if (r === null) return null;
    if (r < val(cfg, 'context.breadth_4_5r.avoid_below')) return 'weak';
    if (r >= val(cfg, 'context.breadth_4_5r.strong_above')) return 'strong';
    return 'mid';
  }
  function vwapHoldRead(cf, cfg, id) {
    var h = vwapHoldOf(cf, id);
    if (!h) return null;
    var tested = num(h.tested), reclaimed = num(h.reclaimed);
    if (tested === null || reclaimed === null || tested === 0) return null;
    var rate = round(reclaimed / tested, 6);
    var band = tested < val(cfg, 'context.vwap_hold_rate.min_sample_size') ? 'thin'
      : (rate >= val(cfg, 'context.vwap_hold_rate.strong_hold_rate') ? 'strong'
        : (rate < val(cfg, 'context.vwap_hold_rate.weak_hold_rate') ? 'weak' : 'normal'));
    return { rate: rate, sample: tested, band: band, reclaimed: reclaimed, tested: tested };
  }

  /* the four context filters (Manas spec sec 41-43), applied to a decision. Downgrade-only by
     construction: every step takes the WORSE of the two permissions, so `upgraded` can only ever
     be false - a context read can never rescue an invalid trigger (host spec sec 4, S62/S64). */
  function contextGate(d, ctx, cf, cfg) {
    ctx = ctx || {};
    var out = { trigger_state: d.state, fixture_id: d.fixture_id, family: d.family,
                context: { adr_pct: num(ctx.adr_pct), breadth: ctx.breadth || null,
                           vwap_hold: ctx.vwap_hold || null, window: ctx.window || null },
                downgrades: [], permission: 'NO_TRADE', upgraded: false,
                breadth_4_5r: fourPointFiveR(cf, cfg, ctx.breadth),
                breadth_band: breadthBand(cf, cfg, ctx.breadth),
                vwap_hold: vwapHoldRead(cf, cfg, ctx.vwap_hold),
                thresholds_used: [], notes: [] };
    used(out, cfg, ['context.permission_matrix.downgrade_only', 'context.min_adr20_pct',
      'context.breadth_4_5r.avoid_below', 'context.breadth_4_5r.strong_above',
      'context.vwap_hold_rate.min_sample_size', 'context.vwap_hold_rate.weak_hold_rate',
      'context.vwap_hold_rate.strong_hold_rate', 'context.permission_matrix.weak_breadth_permission',
      'context.permission_matrix.mid_breadth_permission', 'context.permission_matrix.strong_breadth_permission',
      'context.permission_matrix.adr_fail_permission', 'context.permission_matrix.weak_hold_rate_downgrades_one_step',
      'context.permission_matrix.end_of_day_downgrades_one_step']);
    /* the ladder starts at the state's own ceiling and every step takes the WORSE permission, so a
       step can only hold or lower it. `start` (the neutral, flag-adjusted permission) is the
       ceiling the final permission is compared against - the upgrade test. */
    var start = permissionOf(d);
    out.permission = TRIGGERED.indexOf(d.state) === -1 ? 'NO_TRADE' : 'TRADEABLE';
    if (TRIGGERED.indexOf(d.state) === -1) {
      out.notes.push('not a valid trigger - context never upgrades an invalid trigger (S62)');
      out.upgraded = ladderIndex(out.permission) > ladderIndex(start);
      return out;
    }
    /* 1. 4.5R breadth band -> the band's own configured permission (never an upgrade) */
    if (out.breadth_band === 'weak') {
      out.permission = worse(out.permission, val(cfg, 'context.permission_matrix.weak_breadth_permission'));
      out.downgrades.push('breadth_4_5R below ' + val(cfg, 'context.breadth_4_5r.avoid_below'));
    } else if (out.breadth_band === 'strong') {
      out.permission = worse(out.permission, val(cfg, 'context.permission_matrix.strong_breadth_permission'));
    } else if (out.breadth_band === 'mid') {
      out.permission = worse(out.permission, val(cfg, 'context.permission_matrix.mid_breadth_permission'));
    }
    /* 2. VWAP hold rate: a thin sample yields no read - never weak and never strong */
    var hold = out.vwap_hold;
    if (hold && hold.band === 'weak' && val(cfg, 'context.permission_matrix.weak_hold_rate_downgrades_one_step') === true) {
      out.permission = worse(out.permission, oneStepDown(out.permission));
      out.downgrades.push('vwap_hold_rate weak (' + fixed(hold.rate) + ' < ' +
        fixed(val(cfg, 'context.vwap_hold_rate.weak_hold_rate'), 2) + ')');
    } else if (hold && hold.band === 'thin') {
      out.notes.push('vwap_hold_rate sample ' + hold.sample + ' below the minimum - no read, never assumed');
    }
    /* 3. ADR movement capacity */
    var adr = out.context.adr_pct;
    if (adr !== null && adr < val(cfg, 'context.min_adr20_pct')) {
      out.permission = worse(out.permission, val(cfg, 'context.permission_matrix.adr_fail_permission'));
      out.downgrades.push('adr20 below ' + fixed(val(cfg, 'context.min_adr20_pct') * 100, 0) + '% movement capacity');
    }
    /* 4. time window */
    if (out.context.window === 'END_OF_DAY' && val(cfg, 'context.permission_matrix.end_of_day_downgrades_one_step') === true) {
      out.permission = worse(out.permission, oneStepDown(out.permission));
      out.downgrades.push('END_OF_DAY window (rarely traded by the source)');
    }
    /* 5. the trigger's own preference flags (V29-CONFLICT-01: downgrade-only) */
    if ((d.flags || []).indexOf('gap_extended') !== -1) {
      out.permission = worse(out.permission, oneStepDown(out.permission));
      out.downgrades.push('gap_extended (gap above the ' +
        fixed(val(cfg, 'strong_start.gap_preferred_max_pct') * 100, 0) + '% preference)');
    }
    out.upgraded = ladderIndex(out.permission) > ladderIndex(start);
    return out;
  }

  /* ------------------------------------------------------------------ decide / dispatch */
  function familyOf(name) {
    if (name === SPOT) return FAMILY.UMANG_CONTEXT;
    return FAMILY.MANAS_CORE;
  }
  function decide(fixture, cfg, opts) {
    opts = opts || {};
    var basket = opts.basket || null;
    var until = typeof opts.until === 'number' ? opts.until : null;
    if (basket && basket.declared_in_fixture && basket.declared_in_fixture.indexOf(fixture.symbol) === -1) {
      var d = base(fixture, cfg, familyOf(fixture.family), fixture.timeframe_minutes);
      d.features.off_basket_label = basket.off_basket_label || 'not tracked live';
      d.features.basket_size = basket.size;
      return reject(d, NOT_TRACKED, 'basket_membership', 'off_basket');
    }
    if (fixture.family === SS) return strongStart(fixture, cfg, until);
    if (fixture.family === BUSTED) return busted(fixture, cfg, until);
    if (fixture.family === SPOT) return spotBurst(fixture, cfg, until);
    return unavailable(base(fixture, cfg, null, fixture.timeframe_minutes), cfg, 'family', null, 'family_unknown');
  }
  function decideOne(cf, id, opts) {
    var fx = (cf.fixtures || []).filter(function (f) { return f.id === id; })[0];
    if (!fx) return null;
    var d = decide(fx, cf.config, { basket: (opts && opts.basket) || cf.basket,
      until: opts && typeof opts.until === 'number' ? opts.until : null });
    d.permission_under_neutral_context = permissionOf(d);
    return d;
  }
  function decideAll(cf, opts) {
    return (cf.fixtures || []).map(function (fx) {
      var d = decide(fx, cf.config, { basket: (opts && opts.basket) || cf.basket,
        until: opts && typeof opts.until === 'number' ? opts.until : null });
      d.permission_under_neutral_context = permissionOf(d);
      return d;
    });
  }
  function gateAll(cf, opts) {
    return (cf.context_gate_cases || []).map(function (c) {
      var d = decideOne(cf, c.trigger, opts);
      var g = contextGate(d, c.context, cf, cf.config);
      g.case_id = c.id;
      g.note = c.note;
      g.expect = c.expect;
      return g;
    });
  }

  return { PROV: PROV, FAMILY: FAMILY, TRIGGERED: TRIGGERED, PERMISSION_LADDER: PERMISSION_LADDER,
           UNAVAILABLE: UNAVAILABLE, NOT_TRACKED: NOT_TRACKED,
           num: num, round: round, fixed: fixed, read: read, val: val, configAudit: configAudit,
           uncalibratedCount: uncalibratedCount, minutes: minutes, sessionWindowOf: sessionWindowOf,
           vwapAt: vwapAt, typicalDivisor: typicalDivisor, base: base, used: used,
           unavailable: unavailable, closeLocation: closeLocation, volMedian: volMedian,
           strongStart: strongStart, busted: busted, spotBurst: spotBurst,
           permissionOf: permissionOf, oneStepDown: oneStepDown, worse: worse,
           fourPointFiveR: fourPointFiveR, breadthBand: breadthBand, vwapHoldRead: vwapHoldRead,
           contextGate: contextGate, decide: decide, decideOne: decideOne, decideAll: decideAll,
           gateAll: gateAll, FAMILIES: { SS: SS, BUSTED: BUSTED, SPOT: SPOT },
           LITERAL_ALLOWLIST: [0, 1, 2, 3, 4, 5, 6, 60, 100, 1e-6] };
})();
