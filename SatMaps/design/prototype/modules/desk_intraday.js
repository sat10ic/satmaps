/* SatMaps desk — V29 INTRADAY LANE screen module (the trigger lane's read-only surface).
   attribution-id: attr-satmaps-v29-20260920-191
   Canonical pair: design/SPEC_INTRADAY_LIVE_20260920.md (host spec, acceptance 1-7) +
   design/Manas_Strong_Start_Busted_Deterministic_LLM_Spec_v2.md (rule framework).

   What it is: a READ-ONLY screen over the frozen fixture store `window.RTS_INTRADAY`
   (emitted from design/data/intraday_fixtures.json) and the pure rule engine
   `window.DeskIntradayEngine`. It renders what the engine DECIDED; it never decides, never
   ranks, never scores, never sends an order. Nothing on this screen is a control: there is no
   button, no input, no select and no order path — the row text says so on every row.

   Grammar kept: ivory pixel paperwork, tokens only (no hex, no inline styles at all), radius 0,
   no colour-only cues — every state / family / reason / flag / permission is a WORD in the row
   text AND in the row's accessible name. Absent data -> stated with its reason (named absences
   are rendered, never hidden).

   LIVE MODE UNAVAILABLE (V95 PARKED): the banner says so in words, on the screen and in the
   banner's accessible name; the store is fixtures-only and the screen never implies otherwise.

   OFF-BASKET HONESTY: a name outside the declared fixture basket renders NOT_TRACKED_LIVE with
   the store's own words ("not tracked live") — never a blank, never an invented row.

   No ctx requirement: create() works with no arguments (state/announce/make/txt are all
   optional). No styles, no vault access, no fetch, no storage, no DOM globals beyond the host
   element it is handed.
*/
(function () {
  'use strict';

  var EM = '\u2014';
  var DOT = ' \u00b7 ';
  var BANNER = 'LIVE MODE UNAVAILABLE (V95 PARKED)';
  var BANNER_NOTE = 'fixtures-only: the declared synthetic fixture store, re-decided in the page. ' +
    'No socket, no token, no REST poll, no scheduler.';
  var STATEMENT = 'display-only, never an order path.';
  var UNAVAILABLE = 'intraday store unavailable \u2014 nothing invented';
  var NO_ORDER = 'no order sent \u2014 levels are computed for display only';
  var NO_REASON = 'reason: none \u2014 every gate passed';
  var NO_FLAGS = 'no flags';
  var NO_LEVELS = 'no entry/stop level \u2014 the state carries none';
  var OFF_BASKET_DEFAULT = 'not tracked live';

  function create(ctx) {
    ctx = ctx || {};
    var announce = ctx.announce || function () {};
    var make = ctx.make || function (tag, cls, text) {
      var el = document.createElement(tag);
      if (cls) el.className = cls;
      if (text !== undefined && text !== null) el.textContent = String(text);
      return el;
    };
    var txt = ctx.txt || function (tag, cls, text) { return make(tag, cls, text); };

    function store() { return window.RTS_INTRADAY || null; }
    function engine() { return window.DeskIntradayEngine || null; }

    function fmt(x, d) {
      if (x === null || x === undefined) return '\u2014';
      if (typeof x === 'number') return isFinite(x) ? String(Number(x.toFixed(d === undefined ? 6 : d))) : String(x);
      return String(x);
    }
    function words(list) { return (list && list.length) ? list.join(', ') : ''; }

    /* every decision comes from the pure engine, re-run over the frozen store: the screen never
       hard-codes a state and never re-implements a rule. */
    function decisions() {
      var s = store(), e = engine();
      if (!s || !e) return null;
      return e.decideAll(s, {});
    }
    function gates() {
      var s = store(), e = engine();
      if (!s || !e) return null;
      return e.gateAll(s, {});
    }

    function rowText(d) {
      var bits = [d.symbol + ' ' + EM + ' ' + d.fixture_id, 'state: ' + d.state,
        'family: ' + d.family + ' ' + EM + ' ' + (d.family === 'MANAS_CORE' ? 'Manas core rules' : 'Umang context rules')];
      bits.push('rule: ' + (d.reason_rule || NO_REASON));
      bits.push('flags: ' + ((d.flags && d.flags.length) ? d.flags.join(', ') : NO_FLAGS));
      bits.push((d.entry === null || d.entry === undefined)
        ? NO_LEVELS
        : ('entry ' + fmt(d.entry, 2) + ' ' + EM + ' stop ' + fmt(d.stop, 2) + ' ' + EM +
           ' stop_pct ' + fmt(d.stop_pct, 6) + ' ' + EM + ' stop_ok ' + String(d.stop_ok)));
      if (d.state === 'NOT_TRACKED_LIVE') {
        bits.push((d.features && d.features.off_basket_label) || OFF_BASKET_DEFAULT);
        bits.push('basket of ' + ((d.features && d.features.basket_size) || 0) + ' declared names');
      }
      bits.push('as_of ' + (d.as_of || '\u2014') + ' ' + EM + ' bars read: ' + (d.inputs_used || []).length);
      bits.push('thresholds read: ' + (d.thresholds_used || []).length);
      bits.push('declared: ' + d.declared);
      bits.push(NO_ORDER);
      bits.push(STATEMENT);
      return bits.join(DOT);
    }

    /* one accessible row: visible words for every cue + the same words in the accessible name.
       No style attribute, no colour-only cue, no numeric ranking anywhere. */
    function rowAttrs(el, d) {
      el.setAttribute('data-si-fixture', d.fixture_id);
      el.setAttribute('data-si-symbol', d.symbol);
      el.setAttribute('data-si-state', d.state);
      el.setAttribute('data-si-family', d.family || '');
      el.setAttribute('data-si-reason', d.reason_rule || '');
      el.setAttribute('data-si-flags', String((d.flags || []).length));
      el.setAttribute('data-si-as-of', d.as_of || '');
      el.setAttribute('data-si-inputs', String((d.inputs_used || []).length));
      el.setAttribute('data-si-thresholds', String((d.thresholds_used || []).length));
      el.setAttribute('data-si-no-order', 'true');
      el.setAttribute('aria-label', rowText(d));
      return el;
    }

    function rowHead(d) {
      var head = make('div', 'si-head');
      head.appendChild(txt('span', 'si-symbol', d.symbol + ' ' + EM + ' ' + d.fixture_id));
      head.appendChild(txt('span', 'si-state', 'state: ' + d.state));
      head.appendChild(txt('span', 'si-family', 'family: ' + d.family));
      if (d.state === 'NOT_TRACKED_LIVE') {
        head.appendChild(txt('span', 'si-offbasket', (d.features && d.features.off_basket_label) || OFF_BASKET_DEFAULT));
      }
      return head;
    }

    function rowMeta(d) {
      var meta = make('div', 'si-meta');
      meta.appendChild(txt('span', 'si-rule', 'rule: ' + (d.reason_rule || NO_REASON)));
      var flags = make('span', 'si-flags', 'flags: ' + ((d.flags && d.flags.length) ? d.flags.join(', ') : NO_FLAGS));
      (d.flags || []).forEach(function (f) { meta.appendChild(txt('span', 'si-flag', f)); });
      meta.appendChild(flags);
      if (d.entry !== null && d.entry !== undefined) {
        meta.appendChild(txt('span', 'si-levels',
          'entry ' + fmt(d.entry, 2) + ' ' + EM + ' stop ' + fmt(d.stop, 2) + ' ' + EM +
          ' stop_pct ' + fmt(d.stop_pct, 6) + ' ' + EM + ' stop_ok ' + String(d.stop_ok)));
      }
      meta.appendChild(txt('span', 'si-window', 'as_of ' + (d.as_of || '\u2014') +
        ' ' + EM + ' bars read: ' + (d.inputs_used || []).length +
        ' ' + EM + ' thresholds read: ' + (d.thresholds_used || []).length));
      meta.appendChild(txt('span', 'si-declared', 'declared: ' + d.declared));
      return meta;
    }

    function decisionRow(d) {
      var li = rowAttrs(make('li', 'si-row'), d);
      li.appendChild(rowHead(d));
      li.appendChild(rowMeta(d));
      /* UX audit 2026-09-21: the STATEMENT furniture is hoisted to the banner (kept in every
         row's accessible name); the no-order contract stays a word in every row, as asserted. */
      li.appendChild(txt('span', 'si-noorder', NO_ORDER));
      return li;
    }

    function sectionHead(title, note) {
      var head = make('div', 'si-sechead');
      head.appendChild(txt('h3', 'si-sectitle', title));
      if (note) head.appendChild(txt('p', 'si-secnote', note));
      return head;
    }

    function renderBanner(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      var box = make('div', 'si-banner');
      box.setAttribute('data-si-banner', 'true');
      box.setAttribute('aria-label', BANNER + DOT + BANNER_NOTE + DOT + STATEMENT);
      box.appendChild(txt('h3', 'si-bannertitle', BANNER));
      box.appendChild(txt('p', 'si-bannernote', BANNER_NOTE));
      /* UX audit 2026-09-21: the no-order statement is stated ONCE here for the whole lane */
      box.appendChild(txt('span', 'si-noorder', NO_ORDER));
      box.appendChild(txt('span', 'si-statement', STATEMENT));
      if (s) {
        box.appendChild(txt('span', 'si-asof', 'as of ' + (s.asof || '\u2014') +
          ' ' + EM + ' attribution-id ' + (s.attribution_id || '\u2014')));
      }
      host.appendChild(box);
      return host;
    }

    function renderRows(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_INTRADAY is not loaded');
      var ds = decisions();
      if (!ds) return renderUnavailable(host, 'window.DeskIntradayEngine is not loaded');
      host.appendChild(sectionHead('V29 INTRADAY LANE ' + EM + ' what the rule engine decided',
        'One row per declared fixture series, re-decided in the page by the pure engine. ' +
        'Every state, family, reason and flag is a word in the row and in the row\u2019s accessible name. ' +
        STATEMENT));
      var ul = make('ul', 'si-list');
      ul.setAttribute('role', 'list');
      ds.forEach(function (d) { ul.appendChild(decisionRow(d)); });
      host.appendChild(ul);
      return host;
    }

    function gateRow(g) {
      var li = make('li', 'si-row si-gate');
      li.setAttribute('data-si-gate', g.case_id);
      li.setAttribute('data-si-gate-permission', g.permission);
      li.setAttribute('data-si-gate-upgraded', String(g.upgraded === true));
      var bits = [g.case_id, 'trigger: ' + g.trigger_state, 'permission: ' + g.permission,
        'upgraded: ' + String(g.upgraded === true),
        'downgrades: ' + ((g.downgrades && g.downgrades.length) ? g.downgrades.join(', ') : 'none')];
      li.setAttribute('aria-label', bits.join(DOT) + DOT + STATEMENT);
      li.appendChild(txt('span', 'si-gateid', g.case_id));
      li.appendChild(txt('span', 'si-gatetrigger', 'trigger: ' + g.trigger_state));
      li.appendChild(txt('span', 'si-gateperm', 'permission: ' + g.permission));
      li.appendChild(txt('span', 'si-gateup', 'upgraded: ' + String(g.upgraded === true)));
      li.appendChild(txt('span', 'si-gatedown',
        'downgrades: ' + ((g.downgrades && g.downgrades.length) ? g.downgrades.join(', ') : 'none')));
      /* UX audit 2026-09-21: statement hoisted to the lane banner (kept in the aria at left). */
      return li;
    }

    function renderGates(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_INTRADAY is not loaded');
      var gs = gates();
      if (!gs) return renderUnavailable(host, 'window.DeskIntradayEngine is not loaded');
      host.appendChild(sectionHead('CONTEXT GATES ' + EM + ' downgrade-only, never an upgrade',
        'Every declared context-gate case, re-run by the engine. The ladder only ever takes the ' +
        'WORSE permission, so `upgraded` is false on every row. ' + STATEMENT));
      var ul = make('ul', 'si-list si-gate-list');
      ul.setAttribute('role', 'list');
      gs.forEach(function (g) { ul.appendChild(gateRow(g)); });
      host.appendChild(ul);
      return host;
    }

    function renderConfig(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store(), e = engine();
      if (!s) return renderUnavailable(host, 'window.RTS_INTRADAY is not loaded');
      if (!e) return renderUnavailable(host, 'window.DeskIntradayEngine is not loaded');
      var audit = e.configAudit(s.config);
      var numeric = audit.filter(function (t) { return t.numeric; });
      var uncal = numeric.filter(function (t) { return t.tag === 'UNCALIBRATED'; });
      host.appendChild(sectionHead('CONFIG AUDIT ' + EM + ' every threshold, its provenance, its tag',
        'Every numeric threshold on this screen is a config read, tagged until the P-F ' +
        'falsification pass. Nothing here is calibrated. ' + STATEMENT));
      var head = make('p', 'si-counts', 'thresholds: ' + audit.length + DOT + 'numeric: ' + numeric.length +
        DOT + 'UNCALIBRATED numeric: ' + uncal.length + DOT +
        'calibration status: ' + (s.config.calibration_status || '\u2014'));
      head.setAttribute('data-si-config-total', String(audit.length));
      head.setAttribute('data-si-config-numeric', String(numeric.length));
      head.setAttribute('data-si-config-uncalibrated', String(uncal.length));
      host.appendChild(head);
      var ul = make('ul', 'si-list si-config-list');
      ul.setAttribute('role', 'list');
      audit.forEach(function (t) {
        var li = make('li', 'si-row si-config');
        li.setAttribute('data-si-config-key', t.key);
        li.setAttribute('data-si-config-tag', t.tag);
        li.setAttribute('data-si-config-provenance', t.provenance);
        li.setAttribute('aria-label', 'threshold ' + t.key + DOT + 'value ' + fmt(t.value) + DOT +
          'tag ' + t.tag + DOT + 'provenance ' + t.provenance + DOT + STATEMENT);
        li.appendChild(txt('span', 'si-cfgkey', t.key));
        li.appendChild(txt('span', 'si-cfgval', 'value: ' + fmt(t.value)));
        li.appendChild(txt('span', 'si-cfgtag', 'tag: ' + t.tag));
        li.appendChild(txt('span', 'si-cfgprov', 'provenance: ' + t.provenance));
        ul.appendChild(li);
      });
      host.appendChild(ul);
      return host;
    }

    function renderNamedAbsences(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_INTRADAY is not loaded');
      host.appendChild(sectionHead('NAMED ABSENCES ' + EM + ' what is NOT here, and why',
        'Absent data is stated with its reason; nothing is filled in. ' + STATEMENT));
      var ul = make('ul', 'si-list si-na-list');
      ul.setAttribute('role', 'list');
      (s.named_absences || []).forEach(function (a) {
        var li = make('li', 'si-row si-na');
        li.setAttribute('data-si-na', a.id);
        li.setAttribute('aria-label', a.id + DOT + a.what + DOT + a.why + DOT + 'evidence: ' + a.evidence + DOT + STATEMENT);
        li.appendChild(txt('span', 'si-naid', a.id));
        li.appendChild(txt('span', 'si-nawhat', a.what));
        li.appendChild(txt('p', 'si-nawhy', a.why));
        li.appendChild(txt('p', 'si-naev', 'evidence: ' + a.evidence));
        ul.appendChild(li);
      });
      host.appendChild(ul);
      return host;
    }

    function renderUnavailable(host, reason) {
      if (!host) return null;
      host.textContent = '';
      var p = txt('p', 'si-unavailable', UNAVAILABLE + ' ' + EM + ' ' + reason);
      p.setAttribute('data-si-unavailable', 'true');
      host.appendChild(p);
      host.appendChild(txt('span', 'si-statement', STATEMENT));
      return host;
    }

    /* the whole lane, in reading order: parked-live banner, decisions, gates, config, absences. */
    function renderLane(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_INTRADAY is not loaded');
      var banner = make('div', 'si-banner-block');
      var rows = make('div', 'si-rows-block');
      var gateBox = make('div', 'si-gates-block');
      var cfg = make('div', 'si-config-block');
      var na = make('div', 'si-na-block');
      host.appendChild(banner);
      host.appendChild(rows);
      host.appendChild(gateBox);
      host.appendChild(cfg);
      host.appendChild(na);
      renderBanner(banner);
      renderRows(rows);
      renderGates(gateBox);
      renderConfig(cfg);
      renderNamedAbsences(na);
      var ds = decisions() || [];
      var triggered = ds.filter(function (d) { return String(d.state).indexOf('TRIGGERED') !== -1; }).length;
      announce('INTRADAY LANE ' + EM + ' ' + ds.length + ' series, ' + triggered + ' triggered ' +
        EM + ' ' + BANNER);
      return host;
    }

    return {
      renderLane: renderLane,
      renderBanner: renderBanner,
      renderRows: renderRows,
      renderGates: renderGates,
      renderConfig: renderConfig,
      renderNamedAbsences: renderNamedAbsences,
      renderUnavailable: renderUnavailable,
      decisions: decisions,
      gates: gates,
      rowText: rowText,
      store: store,
      engine: engine,
      STATEMENT: STATEMENT,
      BANNER: BANNER,
      BANNER_NOTE: BANNER_NOTE,
      UNAVAILABLE: UNAVAILABLE,
      NO_ORDER: NO_ORDER
    };
  }

  window.DeskIntraday = {
    create: create,
    STATEMENT: STATEMENT,
    BANNER: BANNER,
    BANNER_NOTE: BANNER_NOTE,
    UNAVAILABLE: UNAVAILABLE,
    NO_ORDER: NO_ORDER,
    OFF_BASKET_DEFAULT: OFF_BASKET_DEFAULT
  };
})();
