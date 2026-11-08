/* SatMaps disclosure-tier module - V04 clause 1 (external modules, extraction 3).
   attribution-id: attr-satmaps-v04-tiers-20260920-103
   The T0/T1/T2 tier builders: injected with the desk helpers (make/fact/fxRow/...),
   they render the approved containers identically on every route. Code motion only -
   guarded by the semantic fingerprint baseline. */
(function () {
  'use strict';

  function create(ctx) {
    var make = ctx.make, txt = ctx.txt, fact = ctx.fact, numFact = ctx.numFact,
        fxRow = ctx.fxRow, field = ctx.field, num = ctx.num,
        state = ctx.state, D = ctx.D,
        NULL_REASON = ctx.NULL_REASON, NO_POLICY = ctx.NO_POLICY,
        T2_FIELDS = ctx.T2_FIELDS,
        standingDecision = ctx.standingDecision, decisionLine = ctx.decisionLine,
        actionText = ctx.actionText, verdictOf = ctx.verdictOf,
        edgeStackOf = ctx.edgeStackOf, familyData = ctx.familyData,
        familiesOf = ctx.familiesOf, familyText = ctx.familyText;

  function tierPips(u) {
    var w = make('span', 'tier-pips');
    (u.pillars || []).forEach(function (x) {
      var i = make('i', 'tpip');
      i.setAttribute('data-p', x.n);
      i.setAttribute('data-lit', x.lit ? 'true' : 'false');
      i.setAttribute('data-prov', x.provenance);
      i.setAttribute('title', 'Pillar ' + x.n + ' ' + x.label + ': ' + x.state + ' \u2014 ' +
        x.value + ' (' + x.provenance + ')');
      i.appendChild(make('span', 'sr-only', ' pillar ' + x.n + ' ' + x.label + ' ' +
        (x.lit ? 'lit' : 'unlit')));
      w.appendChild(i);
    });
    return w;
  }

  /* ---- protected-edit contract (V00C clause 3, V00B §8.8) --------------------------------
     state.decisions is append-only and is written ONLY by a user gesture (command(), a drag).
     A computed suggestion never writes it, never removes an entry, and never replaces what an
     entry says. Where the ONE action is drawn, a standing user decision takes the slot and the
     computed proposal is retained beside it as `data-proposal`, marked `data-revised`: the tool
     revises its proposal around the stated decision instead of talking over it. Nothing is
     deleted to make room for it. */
  function standingDecision(sym) {
    var out = null;
    state.decisions.forEach(function (d) { if (d.symbol === sym) out = d; });
    return out;
  }

  /* density changes the FORM of the action text, never its value (V00B §3.1) */
  function actionText(v, dec) {
    if (!dec) return state.density === 'beginner' ? v.line : v.label;
    return state.density === 'beginner'
      ? decisionLine(dec, v)
      : 'YOUR ' + String(dec.action).toUpperCase() + ' \u00b7 rule says ' + v.label;
  }

  /* the revision is stated, not implied: the decision, its turn, and what the rule still says */
  function decisionLine(dec, v) {
    return 'You recorded ' + String(dec.action).toUpperCase() + ' on turn ' + (dec.turn + 1) +
      '; the rule still proposes ' + v.label + ' \u2014 ' +
      (dec.action === 'skip' ? 'that name is no longer proposed.' : 'your decision stands.');
  }

  /* the tool's revision of its own proposal, per subject: what it stops proposing, and why */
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

  /* ---- T0: the glance. Pillar status + Edge-Stack count + the one action. Nothing else. ---- */
  function t0Slot(u, routeId, verdict) {
    var v = verdict || verdictOf(u);
    var es = edgeStackOf(u);
    var dec = standingDecision(u.symbol);
    var d = make('div', 'tier t0');
    d.setAttribute('data-tier', 't0');
    d.setAttribute('data-route', routeId);
    d.setAttribute('data-focus-anchor', 'true');
    d.setAttribute('tabindex', '0');
    d.setAttribute('role', 'group');
    d.setAttribute('data-action', v.v);
    d.setAttribute('data-proposal', v.v);
    if (dec) {
      d.setAttribute('data-decision', dec.action);
      d.setAttribute('data-decision-turn', String(dec.turn));
      d.setAttribute('data-revised', 'true');
    }
    d.setAttribute('aria-label', u.symbol + ' \u2014 ' + es.lit + ' of ' + es.total +
      ' edges \u2014 ' + v.label + '. ' + v.line + (dec ? ' ' + decisionLine(dec, v) : ''));

    var pips = tierPips(u);
    pips.setAttribute('data-fact', 'pillar-status');
    d.appendChild(pips);

    var e = fact('edge-count', es.lit + ' of ' + es.total + ' edges', false);
    e.title = 'Edge Stack: the six pillars, counted. Pillar 6 (risk) is UNAVAILABLE \u2014 no ' +
      'approved policy is wired (build-graph V91) \u2014 so the reachable maximum is ' +
      (es.total - 1) + ' of ' + es.total + '.';
    d.appendChild(e);

    /* density changes the FORM of the one action, never its value: the same sentence is the
       T1 plan verdict in both densities, so no evidence is density-gated. A standing user
       decision takes the slot and the computed proposal is retained beside it, never deleted. */
    var a = fact('action', actionText(v, dec), false);
    a.setAttribute('data-action', dec ? dec.action : v.v);
    a.setAttribute('data-proposal', v.v);
    if (dec) {
      a.setAttribute('data-decision', dec.action);
      a.setAttribute('data-revised', 'true');
    }
    a.title = dec ? decisionLine(dec, v) : v.line;
    d.appendChild(a);
    return d;
  }

  /* the three declared FIXTURE proxy bars, built once and reused by every T1 surface.
     Per-card FIXTURE tags and proxy notes were removed (owner call 2026-09-20: the honesty
     lives once per screen in #honesty-badge and once per card in the T2 audit slot) — the
     bars themselves stay, and the formulas live at T2. */
  function compositeBars(u) {
    var wrap = make('div', 'bars');
    wrap.setAttribute('data-component', 'composite-bars');
    ['coil', 'accum', 'thrust'].forEach(function (k) {
      var val = u.composites ? u.composites[k] : null;
      var line = make('div', 'fx-row');
      line.setAttribute('data-composite', k);
      line.appendChild(make('span', 'fx-k', k.toUpperCase()));
      /* V13 acceptance 3: every composite carries a status chip with its exact
         experiment version — APPROVED / EXPERIMENTAL / INSUFFICIENT / UNAVAILABLE,
         taken from the ledger-derived registry, never from prose. */
      var reg = (D.composite_registry || {})[k];
      var chip = make('span', 'ev-chip',
        (reg ? reg.status : 'UNAVAILABLE') + ' \u00b7 ' + (reg ? reg.experiment_id : 'no experiment'));
      chip.setAttribute('data-composite-status', reg ? reg.status : 'UNAVAILABLE');
      chip.title = reg
        ? ('experiment ' + reg.experiment_id + ' (version ' + String(reg.hash || '').slice(0, 12) +
           '), ledger status ' + reg.status + '. Exact version only.')
        : 'No experiment backs this composite; it cannot be cited as evidence.';
      line.appendChild(chip);
      var track = make('div', 'bar-track');
      if (val === null || val === undefined) {
        var nb = make('span', 'bar-null', '\u2014');
        nb.title = NULL_REASON;
        track.appendChild(nb);
      } else {
        var fill = make('div', 'bar-fill');
        fill.style.width = Math.max(0, Math.min(100, Number(val))).toFixed(1) + '%';
        track.appendChild(fill);
      }
      line.appendChild(track);
      line.appendChild(numFact('composite-' + k, val, 1));
      /* directive §4 rule 4: a composite cites its input inline (numbers, not prose). */
      var srcVal = k === 'coil' ? ('atrp20 ' + (u.atrp20 == null ? '\u2014' : u.atrp20 + '%'))
                 : k === 'accum' ? ('rvol20 ' + (u.rvol20 == null ? '\u2014' : u.rvol20 + '\u00d7'))
                 : ('1d ' + (u.c1 == null ? '\u2014' : (u.c1 > 0 ? '+' : '') + u.c1 + '%'));
      var src = make('span', 'fx-src', srcVal);
      src.setAttribute('data-composite-src', k);
      line.appendChild(src);
      wrap.appendChild(line);
    });
    return wrap;
  }

  /* ---- T1: composite bars + the trade-plan verdict + family membership ---- */
  /* ---- V12 acceptance 3: evidence classes + contrary fact at T1 ------------------------
     approved / raw / unavailable are visually distinct and labelled; the strongest
     contrary fact and the invalidation level sit here at T1, BEFORE any drill-down;
     raw per-field provenance stays at T2. Approved evidence comes ONLY from the
     payload's ledger-derived approved_evidence list (exact version + hash). */
  function evidenceStrip(u) {
    var row = make('div', 'ev-strip');
    row.setAttribute('data-component', 'evidence-strip');
    var appr = (D.approved_evidence || []);
    if (appr.length) {
      var a = make('span', 'ev-chip', 'approved \u00b7 ' + appr[0].experiment_id);
      a.setAttribute('data-evidence-class', 'approved');
      a.title = 'APPROVED experiment ' + appr[0].experiment_id + ' (version ' +
        String(appr[0].hash || '').slice(0, 12) + '): ' + (appr[0].title || '') +
        ' \u2014 ' + JSON.stringify(appr[0].metrics || {}) +
        '. The only evidence on this desk allowed to be called calibrated.';
      row.appendChild(a);
    } else {
      var none = make('span', 'ev-chip', 'approved \u00b7 none yet');
      none.setAttribute('data-evidence-class', 'approved');
      none.setAttribute('data-approved', 'none');
      none.title = 'No APPROVED experiment exists yet; nothing on this desk is calibrated.';
      row.appendChild(none);
    }
    var raw = make('span', 'ev-chip', 'raw \u00b7 declared formulas');
    raw.setAttribute('data-evidence-class', 'raw');
    raw.title = 'Computed by declared formulas over the payload (reactor, COIL, range, families). Uncalibrated by construction.';
    row.appendChild(raw);
    var un = make('span', 'ev-chip', 'unavailable \u00b7 supply & heat');
    un.setAttribute('data-evidence-class', 'unavailable');
    un.title = 'No source and no policy: supply and heat cannot be measured and no size is derived. ' + NO_POLICY + '.';
    row.appendChild(un);
    return row;
  }

  function contraryRow(u) {
    var row = make('div', 'contrary-row');
    row.setAttribute('data-component', 'contrary');
    var c = null;
    (u.pillars || []).forEach(function (p) {
      if (!c && p.lit === false && p.provenance !== 'unavailable') c = p;
    });
    row.setAttribute('data-contrary', c ? ('pillar-' + c.n + '-unlit') : 'none');
    var lo = u.base_lo != null ? u.base_lo : null;
    row.setAttribute('data-invalidates', lo != null ? ('below-' + lo) : 'none');
    row.appendChild(make('b', null, c ? ('CONTRARY: ' + c.label + ' unlit') : 'CONTRARY: none unlit'));
    row.appendChild(txt(c ? (' \u2014 ' + c.value + '. ') : ' \u2014 every pillar reads lit or unavailable tonight. '));
    row.appendChild(make('span', 'inv', lo != null
      ? ('INVALIDATES below ' + lo + ' (stored base low)')
      : 'invalidation level unavailable (no stored base low)'));
    return row;
  }

  function t1Slot(u, routeId, verdict) {
    var v = verdict || verdictOf(u);
    var det = make('details', 'tier t1');
    det.setAttribute('data-tier', 't1');
    det.setAttribute('data-route', routeId);
    det.open = state.density === 'pro';
    var sum = document.createElement('summary');
    sum.appendChild(txt('composite bars + plan verdict'));
    det.appendChild(sum);
    var body = make('div', 'tier-body');
    det.appendChild(body);

    /* the plan leads (owner: it was buried under disclaimers); bars follow; the audit prose
       (proxy formulas, family rule) moved to the T2 audit slot */
    var planRow = fxRow([{ label: 'plan', node: fact('plan-verdict', v.line, false) }]);
    planRow.setAttribute('data-component', 'plan');
    body.appendChild(planRow);
    body.appendChild(evidenceStrip(u));
    body.appendChild(contraryRow(u));
    body.appendChild(compositeBars(u));

    var has = familiesOf(u);
    body.appendChild(fxRow([
      { label: 'family A', node: fact('family-fresh',
        has.indexOf('fresh') !== -1 ? 'fresh momentum + institutional confirmation' : '\u2014',
        has.indexOf('fresh') === -1, 'does not meet family A tonight') },
      { label: 'family B', node: fact('family-proven',
        has.indexOf('proven') !== -1 ? 'proven leader, 10\u201315% pullback' : '\u2014',
        has.indexOf('proven') === -1, 'does not meet family B tonight') }
    ]));
    return det;
  }

  /* ---- T2: every raw field the payload carries. The audit tier. ---- */
  function t2Slot(u, routeId) {
    var det = make('details', 'tier t2');
    det.setAttribute('data-tier', 't2');
    det.setAttribute('data-route', routeId);
    var sum = document.createElement('summary');
    sum.appendChild(txt('raw fields \u2014 the inputs behind the composites'));
    det.appendChild(sum);
    var body = make('div', 'tier-body');
    det.appendChild(body);

    var dl = make('div', 'fx-grid');
    T2_FIELDS.forEach(function (t) {
      var f = field(u[t[0]], t[2]);
      var cell = make('div', 'fx-cell');
      cell.appendChild(make('span', 'fx-k', t[2]));
      var node = fact(t[0], f.text, f.isNull, f.reason);
      if (t[0] === 'stop_pct') {
        node.title = 'base geometry: (price \u2212 stored base low) / price. Not a risk policy ' +
          '\u2014 ' + NO_POLICY + '.';
      }
      cell.appendChild(node);
      dl.appendChild(cell);
    });
    body.appendChild(dl);

    body.appendChild(fxRow([
      { label: 'setups', node: fact('setups', (u.setups || []).length ? u.setups.join(', ') : '\u2014',
        !(u.setups || []).length, 'no detector tag fired for this session') },
      { label: 'evidence', node: fact('evidence', u.evidence, false) },
      { label: 'family', node: fact('family', familyText(u), false) }
    ]));
    /* V00B §2.3 / owner call: the audit prose (family rule, proxy formulas) lives HERE, in
       the collapsed audit tier — never on the card face above the plan. */
    var fam = familyData();
    var rule = fam.rule || {};
    body.appendChild(make('p', 'fx-note',
      'family rule (' + (rule.status_short || 'declared, uncalibrated') + '): A qualifies on ' +
      (rule.fresh || '\u2014') + '; B qualifies on ' + (rule.proven || '\u2014') + '. ' + (rule.gate || '')));
    if (D.proxy_formulas) {
      // AMENDED 2026-09-21 (attr-satmaps-family-study-20260921-206): the proxy label derives from
      // the ledger registry instead of the stale "FIXTURE, not calibrated; V08-V11 pending" text.
      var reg = D.composite_registry || {};
      var pv = [];
      ["coil", "accum", "thrust"].forEach(function (k) { if (reg[k]) pv.push(k + ' ' + reg[k].status); });
      body.appendChild(make('p', 'fx-note',
        'proxy formulas (ledger: ' + (pv.join(' \u00b7 ') || 'uncalibrated') + '): ' +
        D.proxy_formulas.coil + ' \u00b7 ' + D.proxy_formulas.accum +
        (D.proxy_formulas.thrust ? ' \u00b7 ' + D.proxy_formulas.thrust : '')));
    }
    var prov = make('div', 'fx-prov');
    prov.setAttribute('data-component', 'provenance');
    Object.keys(u.provenance || {}).forEach(function (k) {
      var tag = make('span', 'pillar-prov', u.provenance[k]);
      tag.setAttribute('data-prov', u.provenance[k]);
      tag.appendChild(txt(k));
      prov.appendChild(tag);
    });
    prov.setAttribute('data-fact', 'provenance');
    body.appendChild(prov);

    /* V18: Render accessible RMV and activity histories (legacy G75) */
    if (window.DeskGameplay && window.DeskGameplay.renderRMVHistoryView) {
      body.appendChild(window.DeskGameplay.renderRMVHistoryView(u, state, D));
    }
    if (window.DeskGameplay && window.DeskGameplay.renderActivityHistoryView) {
      body.appendChild(window.DeskGameplay.renderActivityHistoryView(u, state, D));
    }

    return det;
  }

  function appendTiers(host, u, routeId, verdict) {
    var v = verdict || verdictOf(u);
    host.appendChild(t0Slot(u, routeId, v));
    host.appendChild(t1Slot(u, routeId, v));
    host.appendChild(t2Slot(u, routeId));
    return host;
  }

  function emptyT0(routeId, message, why) {
    var d = make('div', 'tier t0 empty');
    d.setAttribute('data-tier', 't0');
    d.setAttribute('data-route', routeId);
    d.setAttribute('data-focus-anchor', 'true');
    d.setAttribute('tabindex', '0');
    d.setAttribute('data-empty', 'true');
    d.appendChild(make('b', null, message));
    if (why) d.appendChild(make('span', 'fx-why', ' ' + why));
    return d;
  }

    return {
      tierPips: tierPips, t0Slot: t0Slot, t1Slot: t1Slot, t2Slot: t2Slot,
      compositeBars: compositeBars, appendTiers: appendTiers, emptyT0: emptyT0
    };
  }

  window.DeskTiers = { create: create };
})();
