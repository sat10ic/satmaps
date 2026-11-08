/* SatMaps desk — GURU FILE: the cited-tips layer (vault concepts + ingested transcripts)
   attribution-id: attr-satmaps-v28-data-20260920-185
   Design: design/DESIGN_GURU_FILE_20260920.md (V28; build order steps 1-2 done, step 3 = this
   module + its test; the tab wiring is the follow-up slice below).

   What it is: a READ-ONLY surface carrying the trading-brain vault's concepts and the ingested
   Traderlion/Umang transcripts as *cited tips*. It never overlaps the default engine — reading
   layer, never signal layer. Store: `window.RTS_GURU`, emitted by tools/build_guru_tips.py into
   design/prototype/rts_guru.js (frozen artifact; universe-wide audit stays in
   design/data/guru_tips.json and is never inlined). No runtime dependency on the vault.

   Grammar kept: ivory pixel paperwork, tokens only (no hex, no inline styles at all), radius 0,
   no color-only cues — every state/tier/horizon/flag is a WORD in the row text AND in the row's
   accessible name. Absent -> omitted WITH its reason (named absences are rendered, never hidden).
   Nothing on this screen is a trigger; no scores; no AI-generated conviction prose — every tip
   text is a verbatim slice of a vault file (numbers verbatim, ASR garbles flagged, never fixed);
   contradictions are kept side by side.

   WIRING (LANDED 2026-09-20, attr-satmaps-v28-wiring-20260920-186 — the edit list below was
   executed by the follow-up slice; this module is now a real page script, not only an injected
   one. The closing-tag literal is deliberately NOT spelled out in this comment: build_desk.cjs
   inlines this file verbatim into desk.html, and a literal closing script tag inside an inlined
   file terminates the inline script early — caught live in the build smoke ("Invalid or unexpected
   token", window.DeskGuru undefined), fixed by rewording this comment only; no code changed):
     1. design/prototype/rts_game.html: a script tag for rts_guru.js sits directly after the
        rts_metrics.js tag, and a script tag for modules/desk_guru.js directly after the
        modules/desk_events.js tag (each carrying its own closing tag).
     2. design/prototype/rts_game.html screens block: #nav-guru (label GURU FILE) sits between the
        Quadrant and Events tabs, and #screen-guru holds the #guru-body region (tabindex 0, the
        route's focus anchor) next to the other screen sections; the NAME screen carries the
        #guru-dossier mount host plus a one-line statement of where the strip's states come from.
     3. design/prototype/rts_game.js: DeskGuru is created in boot() after the DeskEvents module,
        mounted in renderDossier() (before the pinned/empty split), dispatched from renderAll() /
        renderActiveRoute(), and 'guru' sits after 'quadrant' in ROUTES (key 5; letter key G).
        CTX CONTRACT: this module's `txt` is the (tag, cls, text) ELEMENT factory — the page's own
        txt() is a document.createTextNode helper, so the page passes `txt: make` (this module's
        own documented fallback). Passing the page helper crashed renderDossierStrip/renderCatalog.
     4. design/prototype/rts_app.css: the gg-* block (existing tokens only, 2px frames, 8px mono
        data text, radius 0, no colour-only cues).
     5. tools/build_desk.cjs: no change — it inlines every script tag in file order.
     6. tools/test_guru_file.cjs: the suite asserts the WIRED page (script tags, the tab and its
        label, the route by key and by number, the grouped catalog, contradiction sides, the
        NAME-screen dossier strip with state-matched tips only) and keeps the addScriptTag
        injection as the module-only proof.
*/
(function () {
  'use strict';

  var EM = '\u2014';
  var DOT = ' \u00b7 ';
  var SUBTITLE = 'cited tips from the vault \u2014 reading layer, never a signal layer.';
  var STATEMENT = 'display-only, never a trigger.';
  var CONTRA_HEAD = 'sources disagree \u2014 both kept';
  var UNAVAILABLE = 'tips store unavailable \u2014 nothing invented';
  var STATES = ['coil', 'EP', 'IPO', 'deal'];
  var TIERS = ['SPINE', 'SECONDARY', 'SUPPORTING', 'PRACTICE', 'OUTSIDE'];
  var HORIZONS = ['SWING', 'INTRADAY'];
  var CONTRAST_TOKEN = 'contrast only';

  function create(ctx) {
    ctx = ctx || {};
    var state = ctx.state || {};
    var announce = ctx.announce || function () {};
    var make = ctx.make || function (tag, cls, text) {
      var el = document.createElement(tag);
      if (cls) el.className = cls;
      if (text !== undefined && text !== null) el.textContent = String(text);
      return el;
    };
    var txt = ctx.txt || function (tag, cls, text) { return make(tag, cls, text); };

    function store() { return window.RTS_GURU || null; }

    function allTips() {
      var s = store();
      if (!s) return [];
      return (s.tips || []).concat(s.contradictions || []);
    }

    function tipCounts() {
      var s = store();
      if (!s) return null;
      return s.counts || null;
    }

    function groupBySource() {
      var s = store();
      if (!s) return [];
      var order = (s.sources || []).map(function (g) { return g.label; });
      var groups = {};
      (s.tips || []).forEach(function (t) {
        (groups[t.source] = groups[t.source] || []).push(t);
      });
      return order.filter(function (label) { return groups[label]; }).map(function (label) {
        return { label: label, tips: groups[label] };
      });
    }

    function statesOf(tip) {
      return (tip && tip.applies_to) ? tip.applies_to.slice() : [];
    }

    /* state matching for the dossier strip: a tip with no applies_to never shows in the strip
       (it stays in the catalog). No state is ever inferred from the name at render time. */
    function matchesState(tip, states) {
      var want = (states || []).map(function (s) { return String(s).toLowerCase(); });
      if (!want.length) return false;
      return statesOf(tip).some(function (s) { return want.indexOf(String(s).toLowerCase()) !== -1; });
    }

    function tierOf(tip) { return tip.source_tier || 'OUTSIDE'; }

    function rowText(tip) {
      var bits = [tip.label || '', tip.text || ''];
      bits.push('source: ' + tip.source + ' ' + EM + ' tier: ' + tierOf(tip) + ' ' + EM +
        ' horizon: ' + (tip.horizon || 'SWING'));
      if (tip.horizon === 'INTRADAY') bits.push(CONTRAST_TOKEN + ' (the desk defaults to swing)');
      bits.push('applies to: ' + (statesOf(tip).length ? statesOf(tip).join(', ') : 'no state \u2014 catalog only'));
      bits.push('provenance: ' + (tip.provenance || 'MANAS_CORE'));
      (tip.flags || []).forEach(function (f) { bits.push(f); });
      bits.push('raw: ' + tip.raw_path);
      bits.push(STATEMENT);
      return bits.join(DOT);
    }

    /* one accessible row: visible words for every cue + the same words in the accessible name.
       No style attribute, no color-only cue, no numeric ranking anywhere. */
    function rowAttrs(el, tip) {
      el.setAttribute('data-guru-tip', tip.id);
      el.setAttribute('data-guru-kind', tip.kind || 'tip');
      el.setAttribute('data-guru-source', tip.source);
      el.setAttribute('data-guru-tier', tierOf(tip));
      el.setAttribute('data-guru-horizon', tip.horizon || 'SWING');
      el.setAttribute('data-guru-provenance', tip.provenance || 'MANAS_CORE');
      el.setAttribute('data-guru-applies-to', statesOf(tip).join(','));
      el.setAttribute('data-guru-flags', String((tip.flags || []).length));
      el.setAttribute('data-guru-raw-path', tip.raw_path);
      el.setAttribute('data-guru-contrast', tip.horizon === 'INTRADAY' ? 'true' : 'false');
      el.setAttribute('aria-label', rowText(tip));
      return el;
    }

    function rowHead(tip) {
      var head = make('div', 'gg-head');
      head.appendChild(txt('span', 'gg-label', tip.label || ''));
      head.appendChild(txt('span', 'gg-src', tip.source + ' ' + EM + ' ' + tierOf(tip)));
      head.appendChild(txt('span', 'gg-horizon', (tip.horizon || 'SWING')));
      if (tip.horizon === 'INTRADAY') {
        head.appendChild(txt('span', 'gg-contrast', CONTRAST_TOKEN));
      }
      return head;
    }

    function rowMeta(tip) {
      var meta = make('div', 'gg-meta');
      meta.appendChild(txt('span', 'gg-state',
        'applies to: ' + (statesOf(tip).length ? statesOf(tip).join(', ') : 'no state \u2014 catalog only')));
      meta.appendChild(txt('span', 'gg-prov', 'provenance: ' + (tip.provenance || 'MANAS_CORE')));
      (tip.flags || []).forEach(function (f) {
        meta.appendChild(txt('span', 'gg-flag', f));
      });
      meta.appendChild(txt('span', 'gg-raw', 'raw: ' + tip.raw_path));
      return meta;
    }

    function tipRow(tip) {
      var li = rowAttrs(make('li', 'gg-row'), tip);
      li.appendChild(rowHead(tip));
      var body = make('p', 'gg-text');
      body.textContent = tip.text || '';
      li.appendChild(body);
      li.appendChild(rowMeta(tip));
      li.appendChild(txt('span', 'gg-statement', STATEMENT));
      return li;
    }

    function sectionHead(title, note) {
      var head = make('div', 'gg-sechead');
      head.appendChild(txt('h3', 'gg-sectitle', title));
      if (note) head.appendChild(txt('p', 'gg-secnote', note));
      return head;
    }

    function listOf(tips) {
      var ul = make('ul', 'gg-list');
      ul.setAttribute('role', 'list');
      ul.setAttribute('data-guru-list', '1');
      tips.forEach(function (t) { ul.appendChild(tipRow(t)); });
      return ul;
    }

    function renderCatalog(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_GURU is not loaded');
      host.appendChild(sectionHead('GURU FILE ' + EM + ' cited tips, grouped by source',
        SUBTITLE + ' ' + STATEMENT + ' Source counts are live from the frozen store.'));
      var counts = tipCounts() || {};
      var total = make('p', 'gg-counts',
        'tips: ' + (counts.tips || 0) + DOT + 'contradiction entries: ' + (counts.contradiction_entries || 0) +
        DOT + 'by tier: ' + Object.keys(counts.tips_by_tier || {}).map(function (k) {
          return k + ' ' + counts.tips_by_tier[k];
        }).join(', '));
      total.setAttribute('data-guru-total', String(counts.tips || 0));
      host.appendChild(total);
      /* UX audit 2026-09-21 (X1): navigator for the 173-tip catalog - source chips jump to the
         group; collapse-all folds every tip list (heads stay visible). Shipped fully expanded;
         nothing about the honest contract changes. */
      var groups = groupBySource();
      var nav = make('div', 'gg-nav');
      nav.setAttribute('data-guru-nav', 'true');
      var chips = make('div', 'gg-nav-chips');
      chips.setAttribute('role', 'group');
      chips.setAttribute('aria-label', 'Jump to a source group');
      groups.forEach(function (g, i) {
        var c = make('button', 'gg-chip');
        c.type = 'button';
        c.setAttribute('data-guru-jump', String(i));
        c.textContent = g.label + ' ' + g.tips.length;
        c.addEventListener('click', function () {
          var b = document.getElementById('guru-g-' + c.getAttribute('data-guru-jump'));
          if (b) b.scrollIntoView({ block: 'start' });
        });
        chips.appendChild(c);
      });
      var fold = make('button', 'gg-chip gg-fold');
      fold.type = 'button';
      fold.setAttribute('data-guru-fold', 'all');
      fold.setAttribute('aria-expanded', 'true');
      fold.textContent = 'collapse all';
      fold.addEventListener('click', function () {
        var on = host.getAttribute('data-guru-collapsed') === 'true';
        host.setAttribute('data-guru-collapsed', on ? 'false' : 'true');
        fold.setAttribute('aria-expanded', on ? 'true' : 'false');
        fold.textContent = on ? 'collapse all' : 'expand all';
      });
      nav.appendChild(chips);
      nav.appendChild(fold);
      host.appendChild(nav);
      groups.forEach(function (g, i) {
        var block = make('section', 'gg-group');
        block.setAttribute('data-guru-group', g.label);
        block.setAttribute('id', 'guru-g-' + i);
        var gh = make('div', 'gg-grouphead');
        gh.appendChild(txt('h4', 'gg-grouptitle', g.label + ' ' + EM + ' ' + g.tips[0].source_tier));
        var n = txt('span', 'gg-groupcount', String(g.tips.length));
        n.setAttribute('data-guru-group-count', String(g.tips.length));
        n.setAttribute('title', 'tips from this source, in view');
        gh.appendChild(n);
        gh.appendChild(txt('span', 'gg-groupunit', ' tips'));
        block.appendChild(gh);
        block.appendChild(listOf(g.tips));
        host.appendChild(block);
      });
      return host;
    }

    function renderContradictions(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_GURU is not loaded');
      var items = s.contradictions || [];
      host.appendChild(sectionHead('CONTRADICTIONS ' + EM + ' ' + CONTRA_HEAD,
        'Both sides stay visible; this layer never resolves a disagreement and never rewrites a ' +
        'source. ' + STATEMENT));
      if (!items.length) {
        host.appendChild(txt('p', 'gg-empty', 'no contradiction entry in the store ' + EM + ' nothing invented'));
        return host;
      }
      var ul = make('ul', 'gg-list gg-contra-list');
      ul.setAttribute('role', 'list');
      items.forEach(function (x) {
        var li = rowAttrs(make('li', 'gg-row gg-contra'), x);
        li.appendChild(rowHead(x));
        var full = make('p', 'gg-text gg-fulltext');
        full.textContent = x.text || '';
        li.appendChild(full);
        var pair = make('div', 'gg-pair');
        if (x.side_a && x.side_b) {
          var a = make('div', 'gg-side');
          a.setAttribute('data-guru-side', 'a');
          a.appendChild(txt('span', 'gg-sidename', 'claim A'));
          a.appendChild(txt('p', 'gg-sidetext', x.side_a));
          var b = make('div', 'gg-side');
          b.setAttribute('data-guru-side', 'b');
          b.appendChild(txt('span', 'gg-sidename', 'claim B ' + EM + ' kept too'));
          b.appendChild(txt('p', 'gg-sidetext', x.side_b));
          pair.appendChild(a);
          pair.appendChild(b);
        } else {
          pair.appendChild(txt('p', 'gg-sidenote', 'single recorded disagreement ' + EM +
            ' shown whole, never split into sides'));
        }
        li.appendChild(pair);
        li.appendChild(rowMeta(x));
        li.appendChild(txt('span', 'gg-statement', STATEMENT));
        ul.appendChild(li);
      });
      host.appendChild(ul);
      return host;
    }

    function renderNamedAbsences(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_GURU is not loaded');
      host.appendChild(sectionHead('NAMED ABSENCES ' + EM + ' what is NOT here, and why',
        'Absent data is stated with its reason; nothing is filled in. ' + STATEMENT));
      var ul = make('ul', 'gg-list gg-na-list');
      ul.setAttribute('role', 'list');
      (s.named_absences || []).forEach(function (a) {
        var li = make('li', 'gg-row gg-na');
        li.setAttribute('data-guru-na', a.id);
        li.setAttribute('aria-label', a.id + DOT + a.what + DOT + a.why + DOT + a.evidence + DOT + STATEMENT);
        li.appendChild(txt('span', 'gg-naid', a.id));
        li.appendChild(txt('span', 'gg-nawhat', a.what));
        li.appendChild(txt('p', 'gg-nawhy', a.why));
        li.appendChild(txt('p', 'gg-naev', 'evidence: ' + a.evidence));
        ul.appendChild(li);
      });
      host.appendChild(ul);
      return host;
    }

    /* dossier strip: only tips whose applies_to matches the name's current state. Both sides of a
       disagreement show side by side. Empty -> the reason, never a filled-in tip. */
    function renderDossierStrip(host, states) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_GURU is not loaded');
      var want = (states || []).filter(function (x) { return STATES.indexOf(x) !== -1; });
      host.appendChild(sectionHead('GURU FILE ' + EM + ' dossier strip',
        'Tips matching this name\u2019s current state only. ' + STATEMENT));
      var strip = txt('p', 'gg-stripstate', 'states in play: ' + (want.length ? want.join(', ') : 'none'));
      strip.setAttribute('data-guru-strip-states', want.join(','));
      host.appendChild(strip);
      if (!want.length) {
        host.appendChild(txt('p', 'gg-empty',
          'no state matched on this name ' + EM + ' the strip stays empty rather than inventing a tip'));
        return host;
      }
      var hits = allTips().filter(function (t) { return matchesState(t, want); });
      if (!hits.length) {
        host.appendChild(txt('p', 'gg-empty',
          'no tip in the catalog carries ' + want.join('/') + ' ' + EM + ' nothing invented'));
        return host;
      }
      var ul = make('ul', 'gg-list gg-strip-list');
      ul.setAttribute('role', 'list');
      hits.forEach(function (t) { ul.appendChild(tipRow(t)); });
      host.appendChild(ul);
      var contra = (s.contradictions || []).filter(function (t) { return matchesState(t, want); });
      if (contra.length) {
        host.appendChild(txt('p', 'gg-secnote', CONTRA_HEAD + ' (both sides kept)'));
        var ul2 = make('ul', 'gg-list gg-contra-list');
        ul2.setAttribute('role', 'list');
        contra.forEach(function (x) { ul2.appendChild(tipRow(x)); });
        host.appendChild(ul2);
      }
      return host;
    }

    /* V31 SIGNAL LAYER (attr-satmaps-v31-signals-20260921-198, owner directive): the compiled
       signals for one name. Each row: a state lamp (state-driven pixel motion, killed under
       reduced motion), the tip's label, the state WORD, the numbers in words, and the citation.
       Display-only until an evidence study promotes a signal; never silent, never fabricated. */
    function renderSignalsBlock(host, sym) {
      if (!host) return null;
      host.textContent = '';
      var payload = window.RTS_GURU_SIGNALS;
      if (!payload) return renderUnavailable(host, 'window.RTS_GURU_SIGNALS is not loaded');
      host.appendChild(sectionHead('GURU SIGNALS ' + EM + ' compiled from the cited tips',
        'Each signal is a deterministic predicate over the frozen stores; every threshold is literal from its tip. ' + STATEMENT));
      if (!sym) {
        host.appendChild(txt('p', 'gg-empty', 'no name pinned ' + EM + ' signals are evaluated per name, nothing is invented here'));
        return host;
      }
      var row = (payload.symbols || {})[sym];
      if (!row) {
        host.appendChild(txt('p', 'gg-empty', sym + ' has no compiled signals in the frozen payload ' + EM + ' nothing is substituted'));
        return host;
      }
      var tips = allTips();
      var ul = make('ul', 'gg-list sg-list');
      ul.setAttribute('role', 'list');
      (payload.signals || []).forEach(function (sig) {
        var st = row[sig.id] || (payload.global_rules || {})[sig.id];
        if (!st) return;
        var tip = null;
        for (var i = 0; i < tips.length; i++) { if (tips[i].id === sig.tip_id) { tip = tips[i]; break; } }
        var firing = st.state === 'FIRE' || st.state === 'TRAIL_READY' || st.state === 'RECLAIMED';
        var lit = firing || st.state === 'CLEAN';
        var li = make('li', 'sg-row');
        li.setAttribute('data-sg', sig.id);
        li.setAttribute('data-sg-state', st.state);
        var lamp = make('span', 'sig-lamp');
        lamp.setAttribute('aria-hidden', 'true');
        lamp.setAttribute('data-on', lit ? 'true' : 'false');
        lamp.setAttribute('data-firing', (st.state === 'FIRE' || st.state === 'TRAIL_READY') ? 'true' : 'false');
        li.appendChild(lamp);
        li.appendChild(txt('span', 'sg-label', (tip && tip.label) ? tip.label : sig.id));
        li.appendChild(txt('span', 'sg-state', st.state.split('_').join(' ')));
        li.appendChild(txt('span', 'sg-words', st.words || ''));
        if (tip) {
          var c = txt('span', 'sg-cite', 'source: ' + String(tip.raw_path).split('/').pop());
          c.title = tip.raw_path;
          li.appendChild(c);
        }
        li.setAttribute('aria-label', ((tip && tip.label) ? tip.label : sig.id) + ', ' +
          st.state.split('_').join(' ').toLowerCase() + '. ' + (st.words || '') + '. cite ' +
          (tip ? tip.raw_path : 'unknown'));
        ul.appendChild(li);
      });
      host.appendChild(ul);
      host.appendChild(txt('p', 'gg-stripnote', 'display-only, never a trigger. Thresholds are literal from each tip; all states ride the evidence ladder.'));
      return host;
    }

    function renderUnavailable(host, reason) {
      if (!host) return null;
      host.textContent = '';
      var p = txt('p', 'gg-unavailable', UNAVAILABLE + ' ' + EM + ' ' + reason);
      p.setAttribute('data-guru-unavailable', 'true');
      host.appendChild(p);
      host.appendChild(txt('span', 'gg-statement', STATEMENT));
      return host;
    }

    function renderGuru(host) {
      if (!host) return null;
      host.textContent = '';
      var s = store();
      if (!s) return renderUnavailable(host, 'window.RTS_GURU is not loaded');
      var catalog = make('div', 'gg-catalog');
      var contra = make('div', 'gg-contra-block');
      var na = make('div', 'gg-na-block');
      host.appendChild(catalog);
      host.appendChild(contra);
      host.appendChild(na);
      renderCatalog(catalog);
      renderContradictions(contra);
      renderNamedAbsences(na);
      if (announce) announce('GURU FILE ' + EM + ' ' + ((tipCounts() || {}).tips || 0) + ' cited tips');
      return host;
    }

    return {
      renderGuru: renderGuru,
      renderCatalog: renderCatalog,
      renderContradictions: renderContradictions,
      renderNamedAbsences: renderNamedAbsences,
      renderDossierStrip: renderDossierStrip,
      renderSignalsBlock: renderSignalsBlock,
      renderUnavailable: renderUnavailable,
      tipCounts: tipCounts,
      groupBySource: groupBySource,
      matchesState: matchesState,
      statesOf: statesOf,
      rowText: rowText,
      store: store,
      STATEMENT: STATEMENT,
      SUBTITLE: SUBTITLE,
      CONTRA_HEAD: CONTRA_HEAD
    };
  }

  window.DeskGuru = {
    create: create,
    STATES: STATES,
    TIERS: TIERS,
    HORIZONS: HORIZONS,
    STATEMENT: STATEMENT,
    SUBTITLE: SUBTITLE,
    CONTRA_HEAD: CONTRA_HEAD,
    CONTRAST_TOKEN: CONTRAST_TOKEN
  };
})();
