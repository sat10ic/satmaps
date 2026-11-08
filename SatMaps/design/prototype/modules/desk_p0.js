/* SatMaps desk — P0 visual feed-in
   attribution-id: attr-satmaps-p0-feedin-20260920-151

   Implements design/REPORT_VISUAL_AUDIT_20260920.md §P0:
     1. Themes   — searched, grouped RS matrix; 6-8 named leaders; persistent selection;
                   explicit SHOW CONSTITUENTS; five-swatch legend; no hundreds of chips.
     2. STAMP    — ENTRY + EXIT sheets; ACT disabled until both are complete; WATCH/SKIP always
                   live; equal W/A/S; `TARGET —` / `GAP —` read INCOMPLETE or UNAVAILABLE and are
                   never a choice.
     3. Name     — three-name switcher, facts, ENTRY/EXIT sheet; the chart lives above the prose.
     4. Tonight  — HAND > FILE; the empty right of HAND carries the COMPARE rail.

   Boundaries kept from the audit's "do not change" list: ivory pixel paperwork, hard 4px frames,
   8px data text, honest UNAVAILABLE, no fabricated numbers, no P&L / heat / XP / newspaper /
   dark terminal / RTS kingdom. Every number rendered here is either read from the frozen
   payload, derived from it by a declared rule, declared by the operator, or an em dash.
*/
(function () {
  'use strict';

  var EM = '\u2014';
  var NO_POLICY = 'no approved risk policy (build-graph V91)';

  /* RS63 terrain ramp, one implementation. Tone 5 (top) .. 1 (bottom); a null RS is tone 0. */
  var RS_BANDS = [
    { tone: 5, min: 80, label: '80+ pp' },
    { tone: 4, min: 40, label: '40\u201379 pp' },
    { tone: 3, min: 10, label: '10\u201339 pp' },
    { tone: 2, min: 0, label: '0\u20139 pp' },
    { tone: 1, min: -Infinity, label: 'below 0 pp' }
  ];

  function rsTone(rs) {
    if (rs === null || rs === undefined || isNaN(Number(rs))) return '0';
    var v = Number(rs);
    for (var i = 0; i < RS_BANDS.length; i++) if (v >= RS_BANDS[i].min) return String(RS_BANDS[i].tone);
    return '1';
  }

  /* The four fields that are a real operator decision. Nothing here needs an approved constant:
     each option is a declared discipline, so choosing one invents no number. */
  var GATES = [
    { sheet: 'entry', key: 'basis', label: 'entry basis', opts: ['DIRECT', 'CONDITIONAL'] },
    { sheet: 'exit', key: 'invalidation', label: 'invalidation mode', opts: ['MECHANICAL', 'CLOSE-ONLY'] },
    { sheet: 'exit', key: 'failed-breakout', label: 'failed breakout', opts: ['EXIT', 'HOLD'] },
    { sheet: 'exit', key: 'target-mode', label: 'exit mode', opts: ['TARGET', 'PARTIALS', 'TRAIL', 'NO-FIXED-TARGET'] }
  ];

  function create(ctx) {
    var make = ctx.make, txt = ctx.txt, state = ctx.state, D = ctx.D, field = ctx.field;
    var unitBy = ctx.unitBy;

    /* ================================================================== 1. THEMES */

    /* Sector -> sub-industry -> constituents. Groups and rows come from the payload only:
       no row is ever synthesised to fill the grid. */
    function groups() {
      return (D.territories || []).map(function (t) {
        var subs = (t.sub_territories && t.sub_territories.length)
          ? t.sub_territories
          : [{ id: t.id, name: t.name, members: t.members, median_rs63_pp: t.median_rs63_pp,
              turnover_cr: t.turnover_cr, with_setup: t.with_setup }];
        return {
          id: t.id, name: t.name, rs: t.median_rs63_pp, turnover: t.turnover_cr,
          rows: subs.map(function (s) {
            return {
              id: s.id, name: s.name, parentId: t.id, parent: t.name,
              rs: s.median_rs63_pp !== null && s.median_rs63_pp !== undefined ? s.median_rs63_pp : t.median_rs63_pp,
              members: (s.members || []).slice(),
              turnover: s.turnover_cr !== null && s.turnover_cr !== undefined ? s.turnover_cr : t.turnover_cr,
              withSetup: s.with_setup !== null && s.with_setup !== undefined ? s.with_setup : t.with_setup
            };
          })
        };
      });
    }

    function matches(t, q) {
      if (!q) return true;
      if (String(t.name).toLowerCase().indexOf(q) !== -1) return true;
      if (String(t.parentId).toLowerCase().indexOf(q) !== -1) return true;
      if (String(t.parent).toLowerCase().indexOf(q) !== -1) return true;
      return t.members.some(function (m) { return String(m).toLowerCase().indexOf(q) !== -1; });
    }

    function rsText(rs) {
      if (rs === null || rs === undefined) return EM;
      return (rs > 0 ? '+' : '') + Number(rs).toFixed(0);
    }

    /* Phase 4 (T4.1): theme readouts — medians over the theme's member UNITS (numbers, mono).
       A member unit absent from the frozen cohort is never imputed: the median is taken over
       the units that exist and the ADRMAX count states its denominator. ADRMAX reads
       RTS_METRICS.thrustRange (EXP-THRUST-ADRMAX-V1, EXPERIMENTAL) — never a trigger. */
    function themeStrip(sel, units) {
      var members = (sel && sel.members) || [];
      var rows = (units || []).filter(function (u) { return members.indexOf(u.symbol) !== -1; });
      function med(key) {
        var v = rows.map(function (r) { return r[key]; })
          .filter(function (x) { return typeof x === 'number' && isFinite(x); })
          .sort(function (a, b) { return a - b; });
        return v.length ? v[Math.floor(v.length / 2)] : null;
      }
      var mm = (window.RTS_METRICS && window.RTS_METRICS.symbols) || {};
      var exceed = rows.filter(function (r) { return mm[r.symbol] && mm[r.symbol].thrustRange === true; }).length;
      var adr = med('adr20');
      var rvol = med('rvol20');
      var el = make('div', 'theme-strip');
      el.setAttribute('data-theme-strip', sel.id);
      [['names', 'names', rows.length],
       ['med ADR', 'medADR', adr === null ? EM : adr + '%'],
       ['med rVol', 'medRVol', rvol === null ? EM : rvol + '\u00d7'],
       ['ADRMAX exceed', 'exceed', exceed + ' of ' + rows.length]].forEach(function (m) {
        var sp = make('span', 'ts');
        sp.setAttribute('data-ts', m[1]);
        sp.appendChild(make('span', 'ts-k', m[0]));
        sp.appendChild(txt(' ' + m[2]));
        if (m[1] === 'exceed') sp.title = 'ADRMAX range expansion (EXP-THRUST-ADRMAX-V1, EXPERIMENTAL) ' +
          'among this theme\u2019s ' + rows.length + ' member units in the frozen cohort \u2014 numbers only, never a trigger';
        el.appendChild(sp);
      });
      return el;
    }
    function plural(n) { return n === 1 ? ' constituent' : ' constituents'; }
    function rsLong(rs) {
      if (rs === null || rs === undefined) return EM;
      return (rs > 0 ? '+' : '') + Number(rs).toFixed(1);
    }

    function selectTheme(t) {
      state.selTheme = {
        id: t.id, name: t.name, parentId: t.parentId, parent: t.parent,
        rs: t.rs, members: t.members.slice(), turnover: t.turnover, withSetup: t.withSetup
      };
      state.showConstituents = false;
      drawThemes();
      if (ctx.renderInspector) ctx.renderInspector();
      if (ctx.announce) ctx.announce('selected ' + t.name + ' \u00b7 RS63 ' + rsLong(t.rs));
    }

    function drawThemes() {
      var host = ctx.$('theme-heat');
      if (!host || !ctx.screenVisible('map')) return;
      var q = String(state.themeQuery || '').trim().toLowerCase();
      var sortKey = state.themeSort || 'rs';
      var dir = state.themeSortDir === undefined ? -1 : state.themeSortDir;
      var gs = groups();

      /* leaders: the strongest real sub-industries/industries, capped at 8, never padded */
      var leaves = [];
      gs.forEach(function (g) { g.rows.forEach(function (r) { leaves.push(r); }); });
      var leaders = leaves.filter(function (l) { return l.rs !== null && l.rs !== undefined; })
        .sort(function (a, b) { return b.rs - a.rs; }).slice(0, 8);

      var shown = gs.map(function (g) {
        return { id: g.id, name: g.name, rs: g.rs, rows: g.rows.filter(function (r) { return matches(r, q); }) };
      }).filter(function (g) { return g.rows.length; });

      var cellCount = 0;
      var rowCount = 0;
      shown.forEach(function (g) {
        g.rows.sort(function (a, b) {
          if (sortKey === 'name') return a.name.localeCompare(b.name) * dir;
          if (sortKey === 'members') return (a.members.length - b.members.length) * dir;
          if (sortKey === 'turnover') {
            if (a.turnover === null) return 1; if (b.turnover === null) return -1;
            return (a.turnover - b.turnover) * dir;
          }
          if (a.rs === null) return 1; if (b.rs === null) return -1;
          return (a.rs - b.rs) * dir;
        });
        rowCount += g.rows.length;
        g.rows.forEach(function (r) { cellCount += r.members.length; });
      });

      host.textContent = '';

      /* --- tools: 52px search / sort / count ------------------------------------- */
      var tools = make('div', 'th-tools');
      var inp = make('input', 'th-search');
      inp.setAttribute('type', 'search');
      inp.setAttribute('data-theme-search', 'true');
      inp.setAttribute('aria-label', 'Search themes and constituents');
      inp.setAttribute('placeholder', 'search theme / symbol');
      inp.value = state.themeQuery || '';
      inp.addEventListener('input', function () {
        state.themeQuery = inp.value;
        drawThemes();
        var again = ctx.$('theme-heat').querySelector('[data-theme-search]');
        if (again) { again.focus(); again.setSelectionRange(inp.value.length, inp.value.length); }
      });
      tools.appendChild(inp);

      var sort = make('select', 'th-sort');
      sort.setAttribute('data-theme-sort', 'true');
      sort.setAttribute('aria-label', 'Sort matrix rows by a real field');
      [['rs', 'RS63 pp'], ['name', 'name'], ['members', 'constituents'], ['turnover', 'turnover Cr']].forEach(function (o) {
        var op = make('option', null, o[1]);
        op.value = o[0];
        if (o[0] === sortKey) op.selected = true;
        sort.appendChild(op);
      });
      sort.addEventListener('change', function () { state.themeSort = sort.value; drawThemes(); });
      tools.appendChild(sort);

      var count = make('span', 'th-count', rowCount + ' rows \u00b7 ' + cellCount + ' cells \u00b7 ' + shown.length + ' groups' +
        (q ? ' \u00b7 filter "' + state.themeQuery + '"' : ' \u00b7 all themes'));
      count.setAttribute('data-matrix-count', 'true');
      tools.appendChild(count);
      host.appendChild(tools);

      /* --- 6-8 named leaders ------------------------------------------------------ */
      var lead = make('div', 'th-leaders');
      lead.setAttribute('data-leaders', String(leaders.length));
      leaders.forEach(function (l) {
        var b = make('button', 'th-leader');
        b.setAttribute('type', 'button');
        b.setAttribute('data-leader', l.name);
        b.setAttribute('data-rs', String(l.rs));
        b.setAttribute('data-tone', rsTone(l.rs));
        b.setAttribute('data-selected', state.selTheme && state.selTheme.id === l.id ? 'true' : 'false');
        b.appendChild(txt((l.name.length > 15 ? l.name.slice(0, 13) + '\u2026' : l.name) + ' ' + rsText(l.rs)));
        b.title = l.name + ' \u00b7 median RS63 ' + rsLong(l.rs) + ' pp \u00b7 ' + l.members.length +
          ' constituents \u00b7 strongest of ' + leaves.length + ' sub-industries tonight';
        b.addEventListener('click', function () { selectTheme(l); });
        lead.appendChild(b);
      });
      if (!leaders.length) lead.appendChild(make('span', 'th-count', 'no ranked sub-industry tonight \u2014 nothing is ranked on a missing value'));
      host.appendChild(lead);

      /* --- grouped matrix: 180px sticky labels, 14x14 cells + 2px ------------------ */
      var matrix = make('div', 'th-matrix');
      matrix.setAttribute('data-matrix', 'true');
      matrix.setAttribute('role', 'table');
      matrix.setAttribute('aria-label', 'Sector grouped RS matrix: rows are sub-industries, one cell per constituent');
      shown.forEach(function (g) {
        var grp = make('div', 'th-grp');
        grp.setAttribute('data-group', g.id);
        grp.setAttribute('data-group-name', g.name);
        var gl = make('span', 'th-grp-label', g.name + ' ' + rsText(g.rs));
        gl.setAttribute('data-sticky', 'group');
        grp.appendChild(gl);
        grp.appendChild(make('span', 'th-count', g.rows.length + ' sub-industries'));
        matrix.appendChild(grp);
        g.rows.forEach(function (r) {
          var row = make('div', 'th-mrow');
          row.setAttribute('data-matrix-row', r.id);
          row.setAttribute('data-name', r.name);
          row.setAttribute('data-row-group', g.id);
          row.setAttribute('data-rs', r.rs === null ? '' : String(r.rs));
          row.setAttribute('data-selected', state.selTheme && state.selTheme.id === r.id ? 'true' : 'false');
          row.setAttribute('role', 'row');
          row.setAttribute('tabindex', '0');
          row.setAttribute('aria-label', r.name + ' in ' + r.parent + ', median RS63 ' + rsLong(r.rs) +
            ' pp, ' + r.members.length + ' constituents. Click to select.');
          var lab = make('span', 'th-row-label', r.name);
          lab.setAttribute('data-sticky', 'row');
          lab.title = r.name + ' \u00b7 ' + r.parent;
          row.appendChild(lab);
          var rsCell = make('span', 'th-rs', rsText(r.rs));
          rsCell.setAttribute('data-rs-cell', 'true');
          rsCell.setAttribute('data-tone', rsTone(r.rs));
          row.appendChild(rsCell);
          var cells = make('span', 'th-cells');
          r.members.forEach(function (sym) {
            var u = unitBy(sym);
            var c = make('span', 'th-cell');
            c.setAttribute('data-cell', sym);
            c.setAttribute('data-tone', rsTone(u ? u.rs63_pctile : null));
            c.title = sym + ' \u00b7 RS63 percentile ' + (u && u.rs63_pctile !== null ? field(u.rs63_pctile, 1).text : EM) +
              ' \u00b7 ' + (u ? u.industry : EM);
            cells.appendChild(c);
          });
          if (!r.members.length) cells.appendChild(make('span', 'th-count', EM + ' no constituent in the frozen cohort'));
          row.appendChild(cells);
          row.addEventListener('click', function () { selectTheme(r); });
          row.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectTheme(r); }
          });
          matrix.appendChild(row);
        });
      });
      if (!shown.length) {
        matrix.appendChild(make('p', 'th-count', 'No theme matches "' + state.themeQuery +
          '". Nothing is substituted: the matrix shows only names that exist in the payload.'));
      }
      host.appendChild(matrix);

      /* --- selection band + explicit SHOW CONSTITUENTS ---------------------------- */
      var band = make('div', 'th-band');
      band.setAttribute('data-component', 'theme-selection');
      var s = state.selTheme;
      var sel = make('span', 'th-sel', s
        ? s.name + ' \u00b7 RS63 ' + rsLong(s.rs) + ' pp \u00b7 ' + s.parent + ' \u00b7 ' + s.members.length + plural(s.members.length)
        : 'no theme selected \u2014 click a row or a leader');
      sel.setAttribute('data-selection', 'true');
      band.appendChild(sel);
      if (s) {
        var bs = make('button', 'th-show');
        bs.setAttribute('type', 'button');
        bs.setAttribute('data-show-constituents', 'true');
        bs.setAttribute('aria-pressed', state.showConstituents ? 'true' : 'false');
        bs.appendChild(txt(state.showConstituents ? 'HIDE CONSTITUENTS' : 'SHOW CONSTITUENTS'));
        bs.title = 'Constituents are listed in the right rail, in rank order, with their RS63 ' +
          'percentile. They are never listed unasked.';
        bs.addEventListener('click', function () {
          state.showConstituents = !state.showConstituents;
          drawThemes();
          if (ctx.renderInspector) ctx.renderInspector();
        });
        band.appendChild(bs);
        band.appendChild(make('span', 'th-count', state.showConstituents
          ? 'constituents listed in the right rail \u2192'
          : s.members.length + plural(s.members.length) + ' held back until you ask (SHOW CONSTITUENTS)'));
        /* Phase 4 (T4.1): the theme readout strip — numbers over this theme's member units. */
        band.appendChild(themeStrip(s, D.units));
      }
      host.appendChild(band);

      /* --- five-swatch legend ------------------------------------------------------ */
      var leg = make('div', 'th-legend');
      leg.setAttribute('data-component', 'theme-legend');
      leg.appendChild(make('span', 'th-count', 'RS63 pp'));
      RS_BANDS.slice().reverse().forEach(function (b) {
        var sw = make('span', 'th-sw');
        sw.setAttribute('data-swatch', String(b.tone));
        sw.setAttribute('data-tone', String(b.tone));
        sw.title = 'RS63 ' + b.label + ' vs the frozen cohort';
        leg.appendChild(sw);
        leg.appendChild(make('span', 'th-count', b.label));
      });
      var note = make('span', 'th-count', 'unlabeled cells \u00b7 one cell per constituent \u00b7 ' + cellCount +
        ' of ' + D.units.length + ' cohort names in view \u00b7 no invented breadth or rank');
      note.setAttribute('data-legend-note', 'true');
      leg.appendChild(note);
      host.appendChild(leg);
    }

    /* ================================================================== 2. STAMP SHEETS */

    function choices(sym) {
      if (!state.sheets) state.sheets = {};
      if (!state.sheets[sym]) {
        var o = {};
        GATES.forEach(function (g) { o[g.key] = null; });
        state.sheets[sym] = o;
      }
      return state.sheets[sym];
    }

    function em(host, k, label, value, st, note) {
      var row = make('div', 'plan-row');
      row.setAttribute('data-field', k);
      row.setAttribute('data-state', st);
      row.setAttribute('data-value', value === null || value === undefined ? EM : String(value));
      row.appendChild(make('span', 'plan-k', label));
      var v = make('span', 'plan-v', value === null || value === undefined ? EM : String(value));
      if (note) v.title = note;
      row.appendChild(v);
      var chip = make('span', 'plan-state', st);
      chip.title = note || st;
      row.appendChild(chip);
      if (note) row.title = note;
      host.appendChild(row);
      return row;
    }

    function choice(host, gate, sym, rerender) {
      var row = make('div', 'plan-row plan-choice');
      row.setAttribute('data-field', gate.key);
      var picked = choices(sym)[gate.key];
      row.setAttribute('data-state', picked ? 'CHOSEN' : 'INCOMPLETE');
      row.setAttribute('data-value', picked || EM);
      row.appendChild(make('span', 'plan-k', gate.label));
      var wrap = make('span', 'plan-opts');
      gate.opts.forEach(function (o) {
        var b = make('button', 'plan-opt', o);
        b.setAttribute('type', 'button');
        b.setAttribute('data-opt', o);
        b.setAttribute('aria-pressed', picked === o ? 'true' : 'false');
        b.addEventListener('click', function () {
          choices(sym)[gate.key] = picked === o ? null : o;
          rerender();
        });
        wrap.appendChild(b);
      });
      row.appendChild(wrap);
      row.appendChild(make('span', 'plan-state', picked ? 'CHOSEN' : 'INCOMPLETE'));
      host.appendChild(row);
      return row;
    }

    /* The sheet: which fields exist, where their values come from, and whether the plan can
       honestly be stamped. Nothing here is a default and nothing is filled in. */
    function sheetState(symArg, uArg) {
      var sym = symArg, u = uArg || (sym ? unitBy(sym) : null);
      if (!u) return { complete: false, missing: ['no unit selected'], entry: [], exit: [], snapshot: null };
      var c = choices(u.symbol);
      var missing = [];
      GATES.forEach(function (g) { if (!c[g.key]) missing.push((g.sheet === 'entry' ? 'ENTRY ' : 'EXIT ') + g.label); });

      var hi = (u.base_hi === null || u.base_hi === undefined) ? null : u.base_hi;
      var lo = (u.base_lo === null || u.base_lo === undefined) ? null : u.base_lo;
      var adr = u.adr20;
      var noChase = (hi !== null && adr !== null && adr !== undefined) ? Math.round(hi * (1 + adr / 100) * 100) / 100 : null;
      var liq = u.adtv_cr === null || u.adtv_cr === undefined ? null : u.adtv_cr;

      var targetMode = c['target-mode'];
      var target, targetState, targetNote;
      if (!targetMode) { target = null; targetState = 'INCOMPLETE'; targetNote = 'no exit mode chosen yet, and no target level exists in the store (' + NO_POLICY + ')'; }
      else if (targetMode === 'TARGET') { target = null; targetState = 'INCOMPLETE'; targetNote = 'TARGET needs a stored target level. The frozen store carries none and no approved rule supplies one (' + NO_POLICY + '), so this sheet cannot be completed in TARGET mode.'; }
      else { target = null; targetState = 'DECLARED'; targetNote = targetMode + ': no printed target level is required, and none is invented.'; }
      if (targetState === 'INCOMPLETE') missing.push('EXIT target level (no approved source)');

      var entry = [
        { gate: GATES[0] },
        { k: 'trigger', label: 'trigger', v: hi, st: hi === null ? 'UNAVAILABLE' : 'REAL',
          note: hi === null ? NULL_OR_REASON(u, 'base_hi') : 'stored base high from the frozen snapshot store' },
        { k: 'buffer', label: 'buffer', v: null, st: 'UNAVAILABLE',
          note: 'no approved buffer constant exists (' + NO_POLICY + '), so no buffer is assumed' },
        { k: 'no-chase', label: 'no-chase', v: noChase === null ? null : '\u20b9' + noChase.toFixed(2) + ' (1.0 ADR)', st: noChase === null ? 'UNAVAILABLE' : 'DERIVED',
          note: noChase === null ? 'ADR%20 missing, so the declared 1.0-ADR ceiling cannot be computed' : 'declared prototype rule: never chase more than 1.0 ADR past the stored pivot' },
        { k: 'expiry', label: 'expiry', v: 'next session', st: 'DECLARED',
          note: 'the plan is a next-session plan (recorded invalidation); no approved multi-session horizon exists' },
        { k: 'gap', label: 'gap', v: null, st: 'UNAVAILABLE',
          note: 'adverse gap exposure is unknowable at decision time: a gap through the stop fills at the open' },
        { k: 'liquidity', label: 'liquidity', v: liq === null ? null : '\u20b9' + liq.toFixed(2) + ' Cr ADTV', st: liq === null ? 'UNAVAILABLE' : 'REAL',
          note: liq === null ? 'turnover missing from the store' : 'recorded turnover, not a pass/fail: no approved minimum exists' }
      ];
      var exit = [
        { k: 'level', label: 'structural level', v: lo, st: lo === null ? 'UNAVAILABLE' : 'REAL',
          note: lo === null ? NULL_OR_REASON(u, 'base_lo') : 'stored base low: the level the thesis is void below' },
        { gate: GATES[1] },
        { k: 'gap-stop', label: 'gap stop', v: 'fills at the open', st: 'DECLARED',
          note: 'a gap through the stop fills at the open, not at the stop: no displayed value is a guaranteed maximum loss' },
        { gate: GATES[2] },
        { k: 'time-stop', label: 'time stop', v: null, st: 'UNAVAILABLE',
          note: 'no approved time horizon exists, so no session count is assumed' },
        { gate: GATES[3] },
        { k: 'target', label: 'target', v: target, st: targetState, extra: targetNote },
        stretchReadout(u)
      ];
      return {
        entry: entry, exit: exit, missing: missing,
        complete: missing.length === 0,
        snapshot: { choices: JSON.parse(JSON.stringify(c)), complete: missing.length === 0, missing: missing.slice() }
      };
    }

    function NULL_OR_REASON(u, k) {
      return (u.nullFields && u.nullFields[k]) ? String(u.nullFields[k]) : 'field not in source store';
    }

    /* V30 (attr-satmaps-v30-20260921-192): the extension-risk lens read-out on the EXIT sheet -
       the exit/ride half the concepts review named. It reuses the axes the metrics pipeline
       already computes over the frozen stores (the anchored AVWAP the chart draws, EMA21, the
       10-session run, the up-close streak) and adds NO gate, NO default and NO level: it is not a
       picker, it never enters the review sentence and it never changes sheet completeness, the
       verdict or the ordering. EXPERIMENTAL/UNCALIBRATED, display-only, never a trigger. */
    function stretchReadout(u) {
      var M = (window.RTS_METRICS && window.RTS_METRICS.symbols) || {};
      var L = (window.RTS_METRICS && window.RTS_METRICS.extensionLens) || {};
      var mm = u ? M[u.symbol] : null;
      var statement = (L.tag || 'EXPERIMENTAL / UNCALIBRATED') + ' \u2014 display-only, never a ' +
        'trigger: no rank, filter, verdict, eligibility or sizing path reads it, and it is never ' +
        'on the chart. Promotion: rank demotion only after the ledgered bucket study over the ' +
        'frozen event store plus the owner gate.';
      if (!mm) {
        return { k: 'stretch', label: 'extension (display-only)', v: null, st: 'UNAVAILABLE',
                 note: 'no extension axes for this name in the frozen metrics store. ' + statement };
      }
      var na = mm.stretch_na || {};
      var withheld = mm.stretch_state === null || mm.stretch_state === undefined;
      var parts = [];
      parts.push(mm.avwap_extension_adr === null || mm.avwap_extension_adr === undefined
        ? EM + ' AVWAP ADR (' + (na.avwap_extension_adr || 'not computable') + ')'
        : mm.avwap_extension_adr + ' ADR from the AVWAP');
      parts.push(mm.adrs_from_ema21 === null || mm.adrs_from_ema21 === undefined
        ? EM + ' EMA21 ADR (' + (na.adrs_from_ema21 || 'not computable') + ')'
        : mm.adrs_from_ema21 + ' ADR from EMA21');
      parts.push(mm.run_adrs_10 === null || mm.run_adrs_10 === undefined
        ? 'run ' + EM
        : 'run ' + mm.run_adrs_10 + ' ADR / 10s');
      parts.push(mm.up_close_streak === null || mm.up_close_streak === undefined
        ? EM + ' up closes'
        : mm.up_close_streak + ' up closes in a row');
      var v = (withheld ? 'STATE WITHHELD' : String(mm.stretch_state)) + ' \u00b7 ' + parts.join(' \u00b7 ');
      var anchor = mm.avwap_anchor
        ? (mm.avwap_anchor.label || mm.avwap_anchor.kind) + ' ' + mm.avwap_anchor.date
        : 'anchor not resolvable';
      return { k: 'stretch', label: 'extension (display-only)', v: v, st: 'EXPERIMENTAL',
               note: 'Extension lens (V30 stage 1) over the anchors the desk already draws; AVWAP ' +
                 'anchor ' + anchor + '. ' + statement +
                 (withheld ? ' \u2014 ' + (na.stretch_state || 'no axis computable') : '') };
    }

    function actGate(u) {
      if (!u) return { ready: false, missing: [], title: 'pin a unit first' };
      var s = sheetState(u.symbol, u);
      if (s.complete) return { ready: true, missing: [], title: 'stamp the hypothetical plan (no order is sent)' };
      return {
        ready: false, missing: s.missing,
        title: 'ACT is disabled: ' + s.missing.join(', ') +
          '. WATCH and SKIP stay live. Nothing is stamped from an incomplete plan.'
      };
    }

    function sheetHost() {
      var body = ctx.qs('#commandbar .blk-body');
      if (!body) return null;
      var host = ctx.qs('#commandbar [data-sheet-host]');
      if (!host) {
        host = make('div', 'plan-sheets');
        host.setAttribute('data-sheet-host', 'true');
        body.insertBefore(host, ctx.qs('#commandbar .cmd-btns'));
      }
      return host;
    }

    function renderStampSheets(u, rerender) {
      var host = sheetHost();
      if (!host) return null;
      host.textContent = '';
      if (!u) {
        host.appendChild(make('p', 'plan-note', 'Pin a unit: the ENTRY and EXIT sheets exist against a named candidate, never against the screen.'));
        return null;
      }
      var s = sheetState(u.symbol, u);
      [['entry', 'ENTRY', s.entry], ['exit', 'EXIT', s.exit]].forEach(function (pair) {
        var sheet = make('section', 'plan-sheet');
        sheet.setAttribute('data-sheet', pair[0]);
        sheet.setAttribute('data-sheet-state', s.complete ? 'COMPLETE' : 'INCOMPLETE');
        sheet.setAttribute('aria-label', pair[1] + ' sheet for ' + u.symbol);
        var h = make('h4', 'plan-h', pair[1] + ' \u00b7 ' + u.symbol + ' \u00b7 ' + (s.complete ? 'COMPLETE' : 'INCOMPLETE'));
        sheet.appendChild(h);
        pair[2].forEach(function (f) {
          if (f.gate) { choice(sheet, f.gate, u.symbol, rerender); return; }
          em(sheet, f.k, f.label, f.v, f.st, f.note || f.extra);
        });
        host.appendChild(sheet);
      });

      /* review sentence + completeness, before the command row (audit: review sentence before ACT) */
      var foot = make('div', 'plan-foot');
      foot.setAttribute('data-plan-complete', s.complete ? 'true' : 'false');
      var rev = make('p', 'plan-review');
      rev.setAttribute('data-review-sentence', 'true');
      rev.textContent = s.complete
        ? 'Review \u00b7 ENTRY ' + choices(u.symbol).basis + ' at ' + (u.base_hi === null ? EM : '\u20b9' + u.base_hi.toFixed(2)) +
          ', no-chase ' + (u.adr20 === null || u.adr20 === undefined || u.base_hi === null ? EM : '\u20b9' + (Math.round(u.base_hi * (1 + u.adr20 / 100) * 100) / 100).toFixed(2)) +
          ' \u00b7 EXIT ' + choices(u.symbol).invalidation + ' on ' + choices(u.symbol)['failed-breakout'] +
          ' at a failed breakout, ' + choices(u.symbol)['target-mode'] + ' \u00b7 both sheets complete \u2014 ACT stamps a hypothetical plan, never an order.'
        : 'Review \u00b7 ' + s.missing.length + ' field' + (s.missing.length > 1 ? 's' : '') + ' missing \u2014 ' +
          s.missing.join(', ') + '. ACT is disabled until ENTRY and EXIT are complete: WATCH and SKIP stay live.';
      foot.appendChild(rev);
      var stamp = ctx.state.plans[u.symbol];
      if (stamp) {
        var sr = make('p', 'plan-stamp');
        sr.setAttribute('data-stamp-rule', stamp.planType);
        sr.textContent = 'STAMPED \u00b7 ' + u.symbol + ' \u00b7 ' + stamp.planType + ' \u00b7 ENTRY limit ' +
          stamp.trigger + ' (stop ' + stamp.stop + ') \u00b7 EXIT below ' + stamp.stop + ' \u00b7 sheet ' +
          ((stamp.sheets && stamp.sheets.complete) ? 'COMPLETE' : 'INCOMPLETE') +
          ' \u00b7 hypothetical training record: no order, no fill, no position.';
        foot.appendChild(sr);
      }
      host.appendChild(foot);
      return s;
    }

    /* ================================================================== 3. COMPARE RAIL */

    function renderCompareRail(roster) {
      var body = ctx.qs('.roster-col .blk-body');
      if (!body) return;
      var old = ctx.qs('.hand-compare');
      var rail = make('div', 'hand-compare');
      rail.setAttribute('data-compare-rail', 'true');
      rail.setAttribute('aria-label', 'Compare rail: the hand side by side');
      rail.appendChild(make('h3', 'rail-h', 'COMPARE \u00b7 ' + roster.length + ' in hand'));
      var rows = [['px', 'px', function (u) { return u.px; }, 2, ''],
        ['pivot', 'pivot', function (u) { return u.base_hi; }, 2, ''],
        ['stop', 'stop', function (u) { return u.base_lo; }, 2, ''],
        ['to-pivot', 'to pivot', function (u) { return u.dist_pivot_pct; }, 2, '%'],
        ['rvol', 'rvol', function (u) { return u.rvol20; }, 2, '\u00d7']];
      roster.forEach(function (u) {
        var r = make('div', 'rail-row');
        r.setAttribute('data-rail-row', u.symbol);
        r.appendChild(make('span', 'rail-sym', u.symbol));
        rows.forEach(function (f) {
          var fv = field(f[2](u), f[3]);
          var cell = make('span', 'rail-f');
          cell.setAttribute('data-rail-field', f[0]);
          cell.setAttribute('data-state', fv.isNull ? 'UNAVAILABLE' : 'REAL');
          cell.appendChild(make('span', 'rail-k', f[1]));
          cell.appendChild(txt(' ' + (fv.isNull ? EM : (f[0] === 'to-pivot' && f[2](u) > 0 ? '+' : '') + fv.text + f[4])));
          if (fv.isNull) cell.title = 'field not in source store \u2014 no substitute is computed';
          r.appendChild(cell);
        });
        rail.appendChild(r);
      });
      if (old) old.remove();
      body.appendChild(rail);
    }

    /* ================================================================== 4. NAME BOARD */

    function renderNameSwitcher() {
      var screen = ctx.$('screen-dossier');
      if (!screen) return;
      var grid = ctx.qs('.dossier-grid', screen);
      if (!grid) return;
      var old = ctx.qs('.name-switch', screen);
      var bar = make('div', 'name-switch');
      bar.setAttribute('data-name-switcher', 'true');
      bar.setAttribute('role', 'group');
      bar.setAttribute('aria-label', 'The three names in hand');
      bar.appendChild(make('span', 'name-switch-k', 'NAME \u00b7 HAND'));
      var trio = (D.roster || []).slice(0, 3);
      if (state.pinned && trio.indexOf(state.pinned) === -1) trio = trio.concat([state.pinned]);
      trio.forEach(function (sym) {
        var u = unitBy(sym);
        var b = make('button', 'name-btn', sym + (u ? ' \u00b7 ' + rsText(u.rs63_pp) + ' pp' : ''));
        b.setAttribute('type', 'button');
        b.setAttribute('data-name-switch', sym);
        b.setAttribute('aria-pressed', state.pinned === sym ? 'true' : 'false');
        b.addEventListener('click', function () {
          state.pinned = sym;
          if (ctx.renderDossier) ctx.renderDossier();
          if (ctx.writeHash) ctx.writeHash();
          if (ctx.announce) ctx.announce('pinned ' + sym);
        });
        bar.appendChild(b);
      });
      bar.appendChild(make('span', 'name-switch-k', trio.length + ' of ' + D.units.length + ' cohort names \u00b7 the rest stay reachable from Themes'));
      if (old) old.replaceWith(bar); else screen.insertBefore(bar, grid);
    }

    function nameSheet(u, rerender) {
      var wrap = make('div', 'name-sheet');
      wrap.setAttribute('data-name-sheet', u.symbol);
      var s = sheetState(u.symbol, u);
      [['entry', 'ENTRY'], ['exit', 'EXIT']].forEach(function (pair) {
        var sheet = make('section', 'plan-sheet');
        sheet.setAttribute('data-sheet', pair[0]);
        sheet.setAttribute('data-sheet-state', s.complete ? 'COMPLETE' : 'INCOMPLETE');
        sheet.appendChild(make('h4', 'plan-h', pair[1] + ' \u00b7 ' + (s.complete ? 'COMPLETE' : 'INCOMPLETE')));
        (pair[0] === 'entry' ? s.entry : s.exit).forEach(function (f) {
          if (f.gate) { choice(sheet, f.gate, u.symbol, rerender); return; }
          em(sheet, f.k, f.label, f.v, f.st, f.note || f.extra);
        });
        wrap.appendChild(sheet);
      });
      wrap.setAttribute('data-plan-complete', s.complete ? 'true' : 'false');
      return wrap;
    }

    return {
      rsTone: rsTone,
      drawThemes: drawThemes,
      selectTheme: selectTheme,
      sheetState: sheetState,
      actGate: actGate,
      renderStampSheets: renderStampSheets,
      renderCompareRail: renderCompareRail,
      renderNameSwitcher: renderNameSwitcher,
      nameSheet: nameSheet,
      rsText: rsText,
      rsLong: rsLong,
      RS_BANDS: RS_BANDS
    };
  }

  window.DeskP0 = { create: create, rsTone: rsTone, RS_BANDS: RS_BANDS };
})();
