/* SatMaps desk — EVENTS screen: the EVENT BOARD (IPO & EP focus)
   attribution-id: attr-satmaps-rts-events-e2-ui-20260920-177

   Implements design/DESIGN_EVENT_BOARD_IPO_EP_20260920.md §2 (+ §5 pick-ups) over the E1
   store `window.RTS_EVENTS` (attr-satmaps-rts-events-e1-20260920-169). Event-anchored names
   (IPO bases, EPs) are the two families the main desk's ≥61-session / ADR20 / RS-percentile
   frame mishandles, so they get their own screen — a filter on Tonight would lie about them.

   Grammar kept: ivory pixel paperwork, 4px frames, 8px mono data text, radius 0, tokens only
   (no hex), no color-only cues, absent → omitted WITH its reason, zero shown as 0 (never
   hidden), counts live from the store. Nothing on this screen is a trigger.

   Wings:  CATALYST WATCH (EP tickets, three bands + the named unplaced group)
           NEW BLOOD      (IPO listing clock; off-cohort rows are flagged, never silently
                           dropped and never ranked)
   Tabs:   ALL / EP / IPO BASE / EP×IPO / ORDER — stamped paper filters, counts from the store.
   Facts:  per-ticket `N of M detectors` confluence chip (auditable list, never a score) with a
           sort cycle; ACT stays behind the ENTRY+EXIT sheet gate (same title as the stack).
   Footer: cohort strip (§47 vocabulary, version echoed), R-multiple strip with the LOW_SAMPLE
           gate, the changes-since-last-session clause, and the verbatim subtitle.
*/
(function () {
  'use strict';

  var EM = '\u2014';
  var DOT = ' \u00b7 ';
  var SUBTITLE = 'ideas to research, not recommendations.';

  /* Display transform for EP quarter labels (E2 decision, plan STATUS 2026-09-20 18:30):
     the payload keeps the feed string verbatim (`Q12027`, or `EP Q12027` as the anchor label);
     the screen renders `Q1 FY27` / `EP Q1 FY27`. Total-with-fallback: a label that carries no
     Q<d><YYYY> token (a 40D-low label, `IPO Listing`, an already-transformed `EP Q1 FY27`) is
     returned verbatim, never guessed at. */
  function quarterDisplay(label) {
    if (label === null || label === undefined) return label;
    return String(label).replace(/\bQ([1-4])(\d{4})\b/g, function (m, q, y) {
      return 'Q' + q + ' FY' + y.slice(2);
    });
  }

  var TABS = [
    { id: 'ALL', label: 'ALL' },
    { id: 'EP', label: 'EP' },
    { id: 'IPO_BASE', label: 'IPO BASE' },
    { id: 'EPXIPO', label: 'EP\u00d7IPO' },
    { id: 'ORDER', label: 'ORDER' }
  ];

  var BAND_ORDER = ['REACTING', 'DELAYED', 'PULLBACK', 'UNPLACED'];
  var BAND_LABEL = {
    REACTING: 'reacting now (day 0/1)',
    DELAYED: 'delayed / circuit-stalled',
    PULLBACK: 'pullback / reset \u2014 retesting the AVWAP',
    UNPLACED: 'band not computable'
  };

  /* the listing clock: fresh listings (<= 10 sessions) join the cohort IPO names. The cutoff is
     a stated display rule, not a detector; the unidesk carve-out vocabulary ("not scanned, not
     ranked") is kept for the off-cohort rows. */
  var IPO_CLOCK_SESSIONS = 10;

  function create(ctx) {
    var make = ctx.make, txt = ctx.txt, state = ctx.state, D = ctx.D;
    var unitBy = ctx.unitBy, announce = ctx.announce, command = ctx.command;
    var openDossier = ctx.openDossier, actGate = ctx.actGate;
    var $ = ctx.$, qs = ctx.qs, qsa = ctx.qsa;

    var tab = 'ALL';
    var sortMode = 'default';   /* default -> confluence-desc -> confluence-asc -> default */
    var SORT_CYCLE = ['default', 'confluence-desc', 'confluence-asc'];
    var SORT_TEXT = {
      'default': 'order: store order (symbol)',
      'confluence-desc': 'order: confluence, most detectors first',
      'confluence-asc': 'order: confluence, fewest detectors first'
    };

    function store() { return window.RTS_EVENTS || null; }
    function cohort() { return (store() && store().cohort) || {}; }
    function cohortOf(sym) { return cohort()[sym] || null; }
    function detectorTotal() {
      var s = store();
      return (s && s.detectorFrequency) ? Object.keys(s.detectorFrequency).length : 0;
    }

    function naIndex() {
      var idx = {};
      ((store() && store().unavailable) || []).forEach(function (e) {
        idx[e.symbol + '\u0000' + e.field] = e.reason;
      });
      return idx;
    }

    function mmdd(d) { return d ? String(d).slice(5) : EM; }

    function numText(v, digits) {
      if (v === null || v === undefined || (typeof v === 'number' && isNaN(v))) return null;
      return (typeof v === 'number' && digits !== undefined) ? v.toFixed(digits) : String(v);
    }

    /* ---- store-side sets (single source for both the tabs and the wings) ----------------- */
    function sets() {
      var c = cohort();
      var ep = [], ipo = [], both = [], order = [], all = [];
      Object.keys(c).forEach(function (s) {
        var r = c[s];
        var hasEp = !!r.ep;
        var hasIpo = !!(r.listing && r.listing.is_ipo);
        var hasOrder = !!((r.catalysts || {}).orderWins && (r.catalysts || {}).orderWins.length);
        if (hasEp) ep.push(s);
        if (hasIpo) ipo.push(s);
        if (hasEp && hasIpo) both.push(s);
        if (hasOrder) order.push(s);
        if (hasEp || hasIpo || hasOrder) all.push(s);
      });
      [ep, ipo, both, order, all].forEach(function (a) { a.sort(); });
      return { EP: ep, IPO_BASE: ipo, EPXIPO: both, ORDER: order, ALL: all };
    }

    function tabCounts() {
      var s = sets();
      return { ALL: s.ALL.length, EP: s.EP.length, IPO_BASE: s.IPO_BASE.length, EPXIPO: s.EPXIPO.length, ORDER: s.ORDER.length };
    }

    /* the tabs are stamped paper FILTERS: the current tab's store set decides which rows each
       wing renders. A name the filter counts but neither wing can render (an order-catalyst
       name with no EP filing and no listing row) is stated in the filter note — counted, never
       dropped silently. */
    function tabSet() {
      var s = sets();
      return tab === 'ALL' ? s.ALL : s[tab];
    }
    /* cohort symbols follow the tab's store set. Off-cohort listing rows are not in any
       cohort set, so they follow the listing families: ALL and IPO BASE. */
    function inTab(sym) {
      if (!cohortOf(sym)) return tab === 'ALL' || tab === 'IPO_BASE';
      return tabSet().indexOf(sym) !== -1;
    }

    /* ---- confluence (a fact, sortable; never a score) ------------------------------------ */
    function confluence(sym) {
      var r = cohortOf(sym);
      var n = (r && r.detectorHits && r.detectorHits.n) || 0;
      var list = (r && r.detectorHits && r.detectorHits.list) || [];
      return { n: n, list: list, m: detectorTotal() };
    }

    function byConfluence(names, dir) {
      return names.slice().sort(function (a, b) {
        var ca = confluence(a).n, cb = confluence(b).n;
        if (ca !== cb) return dir * (ca - cb);
        return a < b ? -1 : (a > b ? 1 : 0);
      });
    }

    function sortedNames(names) {
      if (sortMode === 'confluence-desc') return byConfluence(names, -1);
      if (sortMode === 'confluence-asc') return byConfluence(names, 1);
      return names.slice().sort();
    }

    /* ---- EP wing rows -------------------------------------------------------------------- */
    function epRows() {
      var c = cohort();
      return sets().EP.map(function (sym) {
        var r = c[sym];
        return { symbol: sym, ep: r.ep, band: r.band || { band: null, rule: 'band not computable' }, unit: unitBy(sym) };
      });
    }

    function bandOf(row) {
      var b = row.band && row.band.band;
      return (b === 'REACTING' || b === 'DELAYED' || b === 'PULLBACK') ? b : 'UNPLACED';
    }

    /* ---- IPO wing rows ------------------------------------------------------------------- */
    /* cohort IPO names + fresh off-cohort listings (the listing clock). Off-cohort rows are
       flagged; their geometry/px absence is named, never filled. */
    function ipoRows() {
      var s = store(), c = cohort();
      var rows = [];
      sets().IPO_BASE.forEach(function (sym) {
        rows.push({ symbol: sym, source: 'cohort', in_cohort: true, listing: c[sym].listing, geom: c[sym].ipoGeometry, ctx: null });
      });
      ((s && s.listings) || []).forEach(function (l) {
        if (l.in_cohort) return;
        if (l.sessions_since_listing === null || l.sessions_since_listing === undefined) return;
        if (l.sessions_since_listing > IPO_CLOCK_SESSIONS) return;
        rows.push({ symbol: l.symbol, source: l.source, in_cohort: false, listing: { listed: l.listing_date, age_sessions: l.sessions_since_listing, is_ipo: null }, geom: null, ctx: l.ipo_context || null });
      });
      rows.sort(function (a, b) {
        if (a.in_cohort !== b.in_cohort) return a.in_cohort ? -1 : 1;
        var aa = a.listing && a.listing.age_sessions, bb = b.listing && b.listing.age_sessions;
        aa = (aa === null || aa === undefined) ? 1e9 : aa;
        bb = (bb === null || bb === undefined) ? 1e9 : bb;
        if (aa !== bb) return aa - bb;
        return a.symbol < b.symbol ? -1 : (a.symbol > b.symbol ? 1 : 0);
      });
      return rows;
    }

    /* ---- ticket DOM ---------------------------------------------------------------------- */
    function fact(k, cls) {
      var el = make('span', 'et-f ' + (cls || ''));
      el.setAttribute('data-et', k);
      return el;
    }

    function pxText(u) {
      if (!u || u.px === null || u.px === undefined) return null;
      return '\u20b9' + Number(u.px).toFixed(2);
    }

    /* ACT stays behind the ENTRY+EXIT sheet gate: the same gate object the stack's command bar
       reads, so an events-ticket ACT is disabled with the same title and nothing is stamped
       from an incomplete plan (one decision grammar, no exceptions). */
    function actState(u) {
      if (!u) return { disabled: true, title: 'off-cohort: not in the frozen 32-name roster \u2014 no unit to command' };
      var cardEval = (window.DeskGameplay && window.DeskGameplay.evaluateCard)
        ? window.DeskGameplay.evaluateCard(u) : { isCracked: false };
      if (u.ineligible) return { disabled: true, title: 'ineligible: ' + u.ineligible };
      if (cardEval.isCracked) return { disabled: true, title: cardEval.reason };
      var gate = actGate ? actGate(u) : { ready: false, title: 'plan sheets unavailable' };
      if (!gate.ready) return { disabled: true, title: gate.title };
      return { disabled: false, title: 'stamp the hypothetical plan (no order is sent)' };
    }

    function actsRow(sym, u) {
      var row = make('div', 'et-acts');
      var st = actState(u);
      [['watch', 'W'], ['act', 'A'], ['skip', 'S']].forEach(function (pair) {
        var b = make('button', 'et-btn cmdbtn', pair[1]);
        b.type = 'button';
        b.setAttribute('data-cmd', pair[0]);
        b.setAttribute('data-symbol', sym);
        b.setAttribute('aria-label', pair[0] + ' ' + sym);
        if (pair[0] === 'act') {
          b.disabled = st.disabled;
          b.title = st.title;
          b.setAttribute('data-act-gated', st.disabled ? 'true' : 'false');
        } else {
          b.title = pair[0] + ' \u2014 records against ' + sym + ' (same grammar as the desk)';
        }
        b.addEventListener('click', function () {
          if (pair[0] === 'act' && st.disabled) return;
          command(pair[0], sym);
        });
        row.appendChild(b);
      });
      return row;
    }

    function openBtn(sym, cls) {
      var b = make('button', cls, sym);
      b.type = 'button';
      b.setAttribute('data-open-dossier', sym);
      b.title = 'open the dossier for ' + sym + ' (chart + T2 as-is)';
      b.addEventListener('click', function () { openDossier(sym); });
      return b;
    }

    function epTicket(row) {
      var sym = row.symbol, ep = row.ep, u = row.unit;
      var na = naIndex();
      var c = cohortOf(sym) || {};
      var by = (store().cohortLabels && store().cohortLabels.by_symbol && store().cohortLabels.by_symbol[sym]) || {};
      var t = make('article', 'event-ticket');
      t.setAttribute('data-symbol', sym);
      t.setAttribute('data-wing', 'ep');

      var head = make('div', 'et-head');
      head.appendChild(openBtn(sym, 'et-sym'));
      head.appendChild(make('span', 'et-px', pxText(u) || (EM + ' (no unit in the frozen cohort)')));
      var kind = make('span', 'et-cat', 'EARN');
      kind.title = 'catalyst kind: the EP feed is the earnings family (Earnings Pulse)';
      head.appendChild(kind);
      t.appendChild(head);

      var facts = make('div', 'et-facts');
      var day0 = fact('day0');
      day0.textContent = 'day0 ' + ep.filing_day + ' (filed)';
      day0.title = 'catalyst day 0 = filing day from the EP feed; reacting session ' +
        (ep.reacting_session || EM) + ' \u00b7 basis ' + (ep.reacting_basis || EM);
      facts.appendChild(day0);

      var age = fact('age');
      age.textContent = '+' + numText(ep.age_sessions, 0) + ' sess';
      age.setAttribute('data-age', String(ep.age_sessions));
      age.title = 'event age in sessions to ' + ((store() && store().asof) || EM) + ' \u2014 a fact, not a deadline';
      facts.appendChild(age);

      var react = fact('reacting');
      react.textContent = 'reacting ' + (ep.reacting_session || (EM + ' (filing not covered by the store)'));
      react.title = ep.reacting_basis === 'next_session'
        ? 'post-close filing rolls forward: reacting session = the next store session (SETTINGS_TIERS \u00a7C)'
        : 'reacting session = filing day (timing Before/During)';
      facts.appendChild(react);

      var gap = fact('gap');
      if (ep.post_earnings_gap_pct === null || ep.post_earnings_gap_pct === undefined) {
        gap.textContent = 'gap ' + EM + ' (' + (na[sym + '\u0000ep.post_earnings_gap_pct'] || 'reason not recorded') + ')';
      } else {
        gap.textContent = 'gap ' + (ep.post_earnings_gap_pct > 0 ? '+' : '') + numText(ep.post_earnings_gap_pct, 2) + '%';
      }
      facts.appendChild(gap);

      var ed = fact('ed');
      ed.textContent = (ep.ed_status || EM) + ' ED lo ' + numText(ep.ed_low, 2) + ' / hi ' + numText(ep.ed_high, 2);
      ed.setAttribute('data-ed-status', String(ep.ed_status));
      ed.title = 'EP-day low/high from the EP feed; HELD/BROKE is a fact from the feed, never a trigger';
      facts.appendChild(ed);

      var follow = fact('follow');
      follow.textContent = 'follow-through ' + (ep.gap_status_label || (EM + ' (not recorded)'));
      facts.appendChild(follow);

      var d1 = fact('d1');
      d1.textContent = 'd1 ' + (ep.d1_candle_label || (EM + ' (not recorded)'));
      facts.appendChild(d1);

      var ev = fact('evidence');
      ev.textContent = 'EARN ' + (ep.company_name || sym) + ' ' + quarterDisplay(ep.quarter_label) + DOT +
        'eps ' + (numText(ep.eps_yoy, 0) === null ? EM : numText(ep.eps_yoy, 0) + '%') + DOT +
        'rev ' + (numText(ep.revenue_yoy, 0) === null ? EM : numText(ep.revenue_yoy, 0) + '%');
      ev.title = 'evidence line traced to the EP feed row (filing ' + ep.filing_day + ', ' + ep.source + ')';
      facts.appendChild(ev);
      t.appendChild(facts);

      var chips = make('div', 'et-chips');
      var band = make('span', 'ev-chip et-band');
      band.setAttribute('data-et', 'band');
      band.setAttribute('data-band', bandOf(row));
      band.textContent = row.band.band || 'band not computable';
      band.title = 'band rule (CONFIG): ' + (row.band.rule || EM) + ' \u2014 computed from this payload, not the unidesk engine set';
      chips.appendChild(band);

      var coh = make('span', 'ev-chip et-cohort');
      coh.setAttribute('data-et', 'cohort');
      coh.setAttribute('data-cohort', by.cohort || 'outside');
      coh.textContent = by.cohort || 'outside IPO-EP domain';
      coh.title = by.cohort
        ? 'section-47 cohort from unidesk/research/ipo_ep.py (version ' + (store().cohortLabels.version) + '); depth ' +
          (numText(by.depth_pct, 1) === null ? EM : numText(by.depth_pct, 1) + '%') + ' ' + (by.depth_class || '')
        : ((by.notes && by.notes[0]) || 'outside the section-47 IPO-EP labeler domain');
      chips.appendChild(coh);

      var theme = make('span', 'ev-chip et-theme');
      theme.setAttribute('data-et', 'theme');
      var themeWord = by.theme_state || by.theme;
      theme.textContent = themeWord ? ('theme ' + themeWord) : ('theme ' + EM + ' (no confirmed theme state at the export session)');
      chips.appendChild(theme);

      var conf = confluence(sym);
      var confChip = make('span', 'ev-chip et-conf');
      confChip.setAttribute('data-et', 'detectors');
      confChip.setAttribute('data-detectors', String(conf.n));
      confChip.setAttribute('data-detector-total', String(conf.m));
      confChip.textContent = conf.n + ' of ' + conf.m + ' detectors';
      confChip.title = conf.list.length
        ? 'auditable detector families fired for ' + sym + ': ' + conf.list.join(', ') + ' \u2014 a fact list, never a score'
        : 'no detector family fired for ' + sym + ' in the v1 payload';
      chips.appendChild(confChip);

      if (c.golden) {
        var g = make('span', 'ev-chip et-golden', 'GOLDEN (ipo && epCatalyst)');
        g.setAttribute('data-et', 'golden');
        g.title = 'golden marker: ipo && epCatalyst in the v1 payload rows (display-only)';
        chips.appendChild(g);
      }
      t.appendChild(chips);
      t.appendChild(actsRow(sym, u));
      return t;
    }

    function ipoTicket(row) {
      var sym = row.symbol, u = row.in_cohort ? unitBy(sym) : null;
      var na = naIndex();
      var t = make('article', 'event-ticket');
      t.setAttribute('data-symbol', sym);
      t.setAttribute('data-wing', 'ipo');

      var head = make('div', 'et-head');
      head.appendChild(openBtn(sym, 'et-sym'));
      head.appendChild(make('span', 'et-px', pxText(u) || (EM + ' (off-cohort \u2014 no unit in the frozen roster)')));
      var kind = make('span', 'et-cat', row.in_cohort ? 'IPO' : 'IPO \u00b7 off-cohort');
      head.appendChild(kind);
      t.appendChild(head);

      var facts = make('div', 'et-facts');
      var listed = fact('listing');
      var ld = row.listing && row.listing.listed;
      var age = row.listing && row.listing.age_sessions;
      listed.textContent = 'listed ' + (ld || EM) + DOT + '+' + (numText(age, 0) === null ? EM : numText(age, 0)) + ' sess';
      listed.setAttribute('data-listed', String(ld));
      listed.setAttribute('data-age', String(age));
      listed.title = row.in_cohort
        ? 'listing date from listing_calendar.parquet; age in sessions to ' + ((store() && store().asof) || EM)
        : 'listing date from ' + (row.source || 'the listing clock set') + ' (off-cohort, not scanned, not ranked)';
      facts.appendChild(listed);

      var prem = fact('premium');
      var ctxr = row.ctx || (row.in_cohort && store() && store().listings ? null : null);
      var premium = ctxr && ctxr.listing_premium_pct !== null && ctxr.listing_premium_pct !== undefined
        ? ctxr.listing_premium_pct : null;
      prem.textContent = premium === null
        ? 'listing premium ' + EM + ' (no ipo_context row for this name)'
        : 'listing premium ' + (premium > 0 ? '+' : '') + numText(premium, 2) + '%';
      facts.appendChild(prem);

      var geo = fact('geometry');
      var g = row.geom;
      if (g) {
        geo.textContent = 'base ' + numText(g.durationSessions, 0) + ' sess' + DOT + 'depth ' + numText(g.depthPct, 1) + '% ' + (g.baseType || '') +
          ' (geometry ' + (g.geometry_version || EM) + ')';
        geo.setAttribute('data-geometry-version', String(g.geometry_version));
      } else {
        geo.textContent = 'base geometry ' + EM + ' (' + (na[sym + '\u0000ipoGeometry'] || 'no ipo_geometry row for this name') + ')';
      }
      geo.title = 'IPO geometry echoed as-is from unidesk ipo_geometry.json (never recomputed here)';
      facts.appendChild(geo);

      if (!row.in_cohort) {
        var off = fact('offcohort');
        off.textContent = 'off-cohort \u2014 not scanned, not ranked';
        t.appendChild(facts);
        facts.appendChild(off);
      }
      t.appendChild(facts);

      var chips = make('div', 'et-chips');
      var st = make('span', 'ev-chip et-status');
      st.setAttribute('data-et', 'status');
      st.textContent = row.in_cohort
        ? (row.listing && row.listing.is_ipo ? 'IPO base \u2014 within the 365-day rule' : 'listed name')
        : 'new listing \u2014 listing clock (\u2264 ' + IPO_CLOCK_SESSIONS + ' sessions)';
      chips.appendChild(st);
      t.appendChild(chips);
      t.appendChild(actsRow(sym, u));
      return t;
    }

    /* ---- chrome -------------------------------------------------------------------------- */
    function renderTabs() {
      var host = $('events-tabs');
      if (!host) return;
      host.textContent = '';
      var counts = tabCounts();
      TABS.forEach(function (tb) {
        var b = make('button', 'tab ev-tab');
        b.type = 'button';
        b.setAttribute('data-tab', tb.id);
        b.setAttribute('aria-pressed', tab === tb.id ? 'true' : 'false');
        b.appendChild(txt(tb.label + ' '));
        var c = make('span', 'tab-count', String(counts[tb.id]));
        c.setAttribute('data-count', String(counts[tb.id]));
        b.appendChild(c);
        b.title = 'stamped paper filter \u2014 counts are live from the store (zero is shown as 0, never hidden)';
        b.addEventListener('click', function () {
          tab = tb.id;
          renderEvents();
          announce('events filter ' + tb.label);
        });
        host.appendChild(b);
      });
      var wire = make('span', 'ev-wire');
      wire.setAttribute('data-component', 'events-wire');
      var s = store() || {};
      var fa = s.feedAge || {};
      wire.textContent = 'wire ' + DOT + (s.asof || EM) + DOT + 'catalyst feed ' + (numText(fa.days_old, 0) === null ? EM : numText(fa.days_old, 0)) + ' days old';
      wire.title = 'announcements partitions last ' + (fa.announcements_last || EM) + ' (' + (fa.partitions || EM) + ' partitions) \u00b7 asof ' + (s.asof || EM);
      host.appendChild(wire);
    }

    function sortBar(host) {
      var bar = make('div', 'ev-sort');
      bar.setAttribute('data-component', 'events-sort');
      var b = make('button', 'tbtn ev-sortbtn');
      b.type = 'button';
      b.id = 'events-sort';
      b.setAttribute('data-sort', 'confluence');
      b.textContent = 'sort: confluence';
      b.title = 'confluence is a fact (N of M detectors), sortable like any other column \u2014 never a score';
      var st = make('span', 'ev-sort-state', SORT_TEXT[sortMode]);
      st.setAttribute('data-sort-state', sortMode);
      b.addEventListener('click', function () {
        var i = SORT_CYCLE.indexOf(sortMode);
        sortMode = SORT_CYCLE[(i + 1) % SORT_CYCLE.length];
        renderEvents();
        announce('events ' + SORT_TEXT[sortMode]);
      });
      bar.appendChild(b);
      bar.appendChild(st);
      host.appendChild(bar);
    }

    function wingHeader(label, hint) {
      var h = make('h3', 'ev-wing-h');
      h.appendChild(make('span', 'ev-wing-name', label));
      h.appendChild(make('span', 'ev-wing-hint', ' ' + hint));
      return h;
    }

    function renderEpWing() {
      var host = $('events-wing-ep');
      if (!host) return;
      host.textContent = '';
      var allRows = epRows();
      var rows = allRows.filter(function (r) { return inTab(r.symbol); });
      host.appendChild(wingHeader('CATALYST WATCH', 'EP tickets \u00b7 ' + rows.length + ' of ' + allRows.length + ' EP names in this filter (cohort carries an EP filing for ' + allRows.length + ')'));
      var groups = { REACTING: [], DELAYED: [], PULLBACK: [], UNPLACED: [] };
      rows.forEach(function (r) { groups[bandOf(r)].push(r); });
      BAND_ORDER.forEach(function (band) {
        var list = groups[band];
        var sec = make('section', 'ep-band');
        sec.setAttribute('data-band', band);
        var h = make('h4', 'ep-band-h');
        h.appendChild(make('span', 'ep-band-name', BAND_LABEL[band]));
        var cnt = make('span', 'ep-band-count', ' ' + list.length);
        cnt.setAttribute('data-count', String(list.length));
        h.appendChild(cnt);
        sec.appendChild(h);
        var ordered = sortedNames(list.map(function (r) { return r.symbol; }));
        var bySym = {};
        list.forEach(function (r) { bySym[r.symbol] = r; });
        if (!ordered.length) {
          var none = make('p', 'ep-band-none', EM + ' 0 tickets in this band (shown as 0, never hidden)');
          sec.appendChild(none);
        } else {
          ordered.forEach(function (sym) { sec.appendChild(epTicket(bySym[sym])); });
        }
        host.appendChild(sec);
      });
    }

    function renderIpoWing() {
      var host = $('events-wing-ipo');
      if (!host) return;
      host.textContent = '';
      var allRows = ipoRows();
      var rows = allRows.filter(function (r) { return inTab(r.symbol); });
      var off = rows.filter(function (r) { return !r.in_cohort; }).length;
      host.appendChild(wingHeader('NEW BLOOD', 'IPO listing clock \u00b7 ' + rows.length + ' of ' + allRows.length + ' rows in this filter (' + off + ' off-cohort)'));
      if (!rows.length) {
        host.appendChild(make('p', 'ep-band-none', EM + ' 0 rows under this filter (shown as 0, never hidden)'));
        return;
      }
      rows.forEach(function (r) { host.appendChild(ipoTicket(r)); });
    }

    /* the filter note names what the current tab counts and what the wings can render — the
       difference is a named absence, not a silent drop. */
    function renderFilterNote() {
      var host = $('events-filter-note');
      if (!host) return;
      host.textContent = '';
      var set = tabSet();
      var epShown = epRows().filter(function (r) { return inTab(r.symbol); }).length;
      var ipoShown = ipoRows().filter(function (r) { return inTab(r.symbol); }).length;
      var renderable = {};
      epRows().forEach(function (r) { renderable[r.symbol] = true; });
      ipoRows().forEach(function (r) { renderable[r.symbol] = true; });
      var unrendered = set.filter(function (s) { return !renderable[s]; });
      host.setAttribute('data-filter', tab);
      host.textContent = 'filter ' + tab + ': ' + epShown + ' EP tickets + ' + ipoShown + ' listing rows shown' +
        (unrendered.length
          ? DOT + unrendered.length + ' name' + (unrendered.length === 1 ? '' : 's') + ' counted without a ticket (' +
            unrendered.join(', ') + ' \u2014 order-catalyst names with no EP filing and no listing row; counted, never dropped silently)'
          : DOT + 'every counted name is rendered');
    }

    function renderFoot() {
      var host = $('events-foot');
      if (!host) return;
      host.textContent = '';
      var s = store() || {};
      var cl = s.cohortLabels || {};
      var rs = s.rStrip || {};
      var cs = s.changesSince || {};

      var cohortLine = make('p', 'ev-cohorts');
      cohortLine.setAttribute('data-component', 'events-cohorts');
      var counts = cl.counts || {};
      var parts = Object.keys(counts).sort().map(function (k) { return k + ' ' + counts[k]; });
      cohortLine.textContent = 'COHORTS: ' + parts.join(DOT) + DOT + 'outside domain ' + (cl.outside_domain === undefined ? EM : cl.outside_domain) +
        DOT + 'version ' + (cl.version || EM) + DOT + 'theme session ' + (cl.theme_session || EM);
      cohortLine.title = cl.method || '';
      host.appendChild(cohortLine);

      var rsLine = make('p', 'ev-rstrip');
      rsLine.setAttribute('data-component', 'events-rstrip');
      var lowSample = rs.low_sample ? ' \u2014 [LOW SAMPLE below MIN_N ' + (rs.min_n === undefined ? EM : rs.min_n) + ']' : '';
      rsLine.textContent = 'R-MULTIPLE STRIP: median ' +
        (rs.pops ? '+' + numText(rs.pops.median_R, 2) + 'R pops (n=' + rs.pops.n + ')' : EM) + DOT +
        (rs.weak ? numText(rs.weak.median_R, 2) + 'R weak (n=' + rs.weak.n + ')' : EM) + DOT +
        'graded ' + (rs.graded_total === undefined ? EM : rs.graded_total) + DOT +
        'voids ' + (rs.voids === undefined ? EM : rs.voids) + DOT + 'no-entry ' + (rs.no_entry === undefined ? EM : rs.no_entry) +
        lowSample;
      rsLine.title = (rs.rule || '') + ' \u2014 source ' + (rs.source || EM) + ' (' + (rs.attribution_id || EM) + '). ' + (rs.caveat || '');
      host.appendChild(rsLine);

      var chLine = make('p', 'ev-changes');
      chLine.setAttribute('data-component', 'changes-since');
      var deals = (cs.new_cohort_deals && cs.new_cohort_deals.length) ? cs.new_cohort_deals.join(', ') : 'none';
      chLine.textContent = 'SINCE ' + (cs.prev_session || EM) + ' \u2192 ' + (cs.asof || EM) + ': ' +
        'new EP reacting ' + ((cs.new_ep_reacting || []).length ? cs.new_ep_reacting.join(', ') : '0') + DOT +
        'new listings ' + ((cs.new_listings || []).length ? cs.new_listings.join(', ') : '0') + DOT +
        'new cohort deals ' + deals + ' (deals feed last ' + (cs.deals_last_session || EM) + ')';
      chLine.title = cs.hand_note || '';
      host.appendChild(chLine);

      var hand = make('p', 'ev-hand', 'HAND: ' + (cs.hand_note || EM));
      hand.setAttribute('data-component', 'events-hand');
      host.appendChild(hand);

      var foot = make('p', 'ev-subtitle', SUBTITLE);
      foot.setAttribute('data-component', 'events-subtitle');
      host.appendChild(foot);
    }

    function renderEvents() {
      var root = $('screen-events');
      if (!root) return;
      var s = store();
      if (!s) {
        var none = qs('#events-board .blk-body', root);
        if (none) none.textContent = 'UNAVAILABLE \u2014 the E1 events store (window.RTS_EVENTS) is not loaded; nothing is invented.';
        return;
      }
      renderTabs();
      sortBar($('events-tabs'));
      renderFilterNote();
      renderEpWing();
      renderIpoWing();
      renderFoot();
    }

    return {
      renderEvents: renderEvents,
      tabCounts: tabCounts,
      sets: sets,
      ipoRows: ipoRows,
      epRows: epRows,
      confluence: confluence,
      sortedNames: sortedNames,
      sortMode: function () { return sortMode; },
      bandOf: bandOf,
      actState: actState,
      IPO_CLOCK_SESSIONS: IPO_CLOCK_SESSIONS
    };
  }

  window.DeskEvents = {
    create: create,
    quarterDisplay: quarterDisplay,
    TABS: TABS,
    BAND_ORDER: BAND_ORDER,
    IPO_CLOCK_SESSIONS: IPO_CLOCK_SESSIONS,
    SUBTITLE: SUBTITLE
  };
})();
