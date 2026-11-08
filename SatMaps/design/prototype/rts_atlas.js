/* SatMaps RTS game layer - campaign map (SVG atlas)
   attribution-id: attr-satmaps-rts-atlas-20260919-056

   The map is an engraved continent. Each theme is a territory whose AREA is its cohort
   weight and whose HEIGHT and HATCH DENSITY are its relative strength.

   Two lenses, same data, same honesty rules:
     'iso'   - isometric toy-table: extruded platforms on an affine-projected plane.
               Terrain height = strength, so the strongest territory is the high ground.
     'plate' - the flat engraved plate.

   Two levels: 'industry' and the real sub-industry taxonomy one level below it.

   ANIMATION CONTRACT (VISUAL_AND_BIAS_DIRECTION_2026-09-19.md line 8: "make animation
   reveal relationships, preserve context and explain change"; line 17: "the map reorders
   with continuity ... motion interpolates layout only, never invents intermediate market
   observations"):
     - session replay TWEENS the layout: territory rects and platform heights interpolate
       between observed turns, so the continent genuinely reorders with continuity.
     - observation ENCODINGS - node radius (turnover) and node colour (RS percentile) -
       SNAP to the target turn. They are never shown mid-way between two observations.
     - structural changes (lens, level, drill) rebuild the DOM behind a short fade.
     - reduced motion snaps everything and preserves every analytical task.

   Layout is deterministic: the same payload always builds the same continent.
   Not one colour literal appears in this file. */
(function () {
  'use strict';

  var NS = 'http://www.w3.org/2000/svg';
  var W = 1000;
  var H = 620;
  var PAD = 10;
  var GAP = 8;

  var KX = Math.cos(Math.PI / 6);
  var KY = 0.5;
  var VIEW_W = 1000;
  var VIEW_H = 640;
  var S = VIEW_W / ((W + H) * KX);
  var ORIGIN_X = H * KX * S;
  var DEPTH_MIN = 10;
  var DEPTH_STEP = 11;

  function el(name, attrs) {
    var n = document.createElementNS(NS, name);
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k)) n.setAttribute(k, attrs[k]);
      }
    }
    return n;
  }

  function iso(x, y, lift) {
    return { x: ORIGIN_X + (x - y) * KX * S, y: (x + y) * KY * S - (lift || 0) };
  }

  function pts(list) {
    return list.map(function (p) { return p.x.toFixed(1) + ',' + p.y.toFixed(1); }).join(' ');
  }

  function lerp(a, b, t) { return a + (b - a) * t; }
  function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }

  function motionMs(token, fallback) {
    var raw = getComputedStyle(document.documentElement).getPropertyValue(token);
    var v = parseFloat(raw);
    return isNaN(v) ? fallback : v;
  }

  /* ---------------- treemap layout ----------------
     Delegated to the pinned vendored d3-hierarchy (ui/vendor/d3-hierarchy.min.js, v3.1.2,
     ISC). VISUAL_AND_BIAS_DIRECTION_2026-09-19.md selects D3 as the preferred building
     blocks for the atlas and says to use only the modules needed; d3.treemapSquarify is
     exactly that module. This file therefore carries no second treemap implementation. */
  function requireD3() {
    if (typeof d3 === "undefined" || typeof d3.treemap !== "function" || typeof d3.treemapSquarify !== "function") {
      throw new Error(
        "d3-hierarchy is not loaded. The atlas layout depends on the pinned vendored runtime " +
        "(SatMaps/ui/vendor/d3-hierarchy.min.js). Offline artifact: no CDN fallback by design."
      );
    }
    return d3;
  }

  function hash(str) {
    var h = 2166136261;
    for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = (h * 16777619) >>> 0; }
    return h / 4294967295;
  }

  function inset(rect, n) {
    return { x: rect.x + n, y: rect.y + n, w: Math.max(2, rect.w - 2 * n), h: Math.max(2, rect.h - 2 * n) };
  }

  function contourPath(rect, seed) {
    var steps = 7, out = [];
    var top = rect.y + rect.h * (0.46 + 0.16 * hash(seed + 'a'));
    for (var i = 0; i <= steps; i++) {
      var t = i / steps;
      var wob = Math.sin((t * 2.4 + hash(seed + i) * 1.6) * Math.PI) * rect.h * 0.045;
      out.push((rect.x + rect.w * t).toFixed(1) + ',' + (top + wob).toFixed(1));
    }
    return 'M' + out.join(' L');
  }

  function hatchGroup(rect, richness, seed) {
    var g = el('g', { 'class': 'hatch', 'aria-hidden': 'true' });
    if (richness <= 1) return g;
    var step = [0, 0, 16, 11, 7][richness];
    var slope = [0, 0, 1, 1.4, 1.8][richness];
    var cls = 'hatch-line r' + richness;
    for (var x = -rect.h; x < rect.w; x += step) {
      g.appendChild(el('line', {
        'class': cls,
        x1: (rect.x + x + (hash(seed + x) - 0.5) * 3).toFixed(1), y1: (rect.y + rect.h).toFixed(1),
        x2: (rect.x + x + rect.h * slope + (hash(seed + x) - 0.5) * 3).toFixed(1), y2: rect.y.toFixed(1)
      }));
    }
    return g;
  }

  function fitLabel(name, boxW, fontPx, ratio) {
    var per = fontPx * (ratio || 0.5);
    var max = Math.max(4, Math.floor((boxW - 18) / per));
    return name.length <= max ? name : name.slice(0, Math.max(1, max - 1)).replace(/\s+\S*$/, '') + '\u2026';
  }

  function labelBox(cx, cy, text, fontPx, ratio, anchor, measured) {
    /* `measured` is the REAL advance of the drawn glyphs (advanceOf below). The estimate
       text.length * fontPx * ratio stays as the fallback for callers that have no element. */
    var w = (measured !== undefined && measured > 0) ? measured : text.length * fontPx * ratio;
    var left = anchor === 'middle' ? cx - w / 2 : cx;
    return { left: left, top: cy - fontPx * 0.85, right: left + w, bottom: cy + fontPx * 0.3 };
  }

  /* ---------------- real text advance (V22 cutover, attr-satmaps-v22-20260920-189) ----------
     The culling below reserves space with a BOX per label. It used to reserve that space with an
     estimate - text.length * fontPx * ratio, i.e. 0.5 em per glyph for the display face and 0.64
     for the mono face - while the pixel face's real advance is 1 em per glyph (measured 384.4
     user units for the 24-glyph title "Industrial Manufacturing" at 16px). Every reserved title
     box was therefore about HALF the width its glyphs actually occupy, so a settlement label
     could be placed inside space a territory title really covers. Measured at 1440x900 before
     this fix: 3 real overlaps - Consumer Durables ^ MOREPENLAB, Auto Components ^ TFCILTD,
     Capital Markets ^ SSWL.

     Canvas measureText is used because it measures the same font stack at the same CSS px size
     and, unlike getComputedTextLength()/getBBox(), it does not depend on the surface being laid
     out at a sane scale: the desk realign ships this atlas inside an sr-only 1px wrapper
     (.map-wrap.atlas-keep), where Chrome's SVG text metrics are inflated and unusable (measured
     4356 x 2064.5 user units for the same 384.4 x 17.8 title). Cached per computed font + text. */
  var measureCtx = null, measureCache = {};
  function advanceOf(el, text) {
    var cs = getComputedStyle(el);
    var sig = cs.fontSize + " " + cs.fontFamily + " " + cs.letterSpacing;
    var key = sig + "|" + text;
    if (measureCache[key] !== undefined) return measureCache[key];
    if (!measureCtx) measureCtx = document.createElement("canvas").getContext("2d");
    measureCtx.font = cs.fontSize + " " + cs.fontFamily;
    var ls = parseFloat(cs.letterSpacing) || 0;
    var w = measureCtx.measureText(text).width + ls * text.length;
    measureCache[key] = w;
    return w;
  }

  function boxesOverlap(a, b, pad) {
    return !(a.right + pad < b.left || a.left - pad > b.right ||
             a.bottom + pad < b.top || a.top - pad > b.bottom);
  }

  function defs() {
    var d = el('defs');
    var spec = { 1: { step: 24, w: 0.6 }, 2: { step: 15, w: 0.8 }, 3: { step: 10, w: 1.0 }, 4: { step: 7, w: 1.2 } };
    Object.keys(spec).forEach(function (k) {
      var s = spec[k];
      var p = el('pattern', {
        id: 'hatch-r' + k, width: s.step, height: s.step, patternUnits: 'userSpaceOnUse',
        patternTransform: 'matrix(' + (KX * S).toFixed(4) + ',' + (KY * S).toFixed(4) + ',' +
          (-KX * S).toFixed(4) + ',' + (KY * S).toFixed(4) + ',0,0)'
      });
      p.appendChild(el('line', {
        'class': 'hatch-line r' + k, x1: 0, y1: 0, x2: 0, y2: s.step,
        'stroke-width': s.w, stroke: 'var(--hatch-' + k + ')'
      }));
      d.appendChild(p);
    });
    return d;
  }

  /* ---------------- view state ---------------- */
  var view = {
    key: '', lens: 'iso', level: 'industry', drill: null,
    territories: [], units: [],
    terr: {}, nodes: {},
    rects: {}, depths: {},
    svg: null, gTerr: null, gFog: null, gNodes: null, gLabels: null,
    raf: 0
  };
  var live = { focus: null, pinned: null, compare: [null, null] };

  function depthFor(t) { return DEPTH_MIN + Math.max(0, (t.richness || 1) - 1) * DEPTH_STEP; }

  function computeRects(territories) {
    var D = requireD3();
    var root = D.hierarchy({ children: territories.map(function (t) {
      return { weight: t.member_count || 1 };
    }) }).sum(function (d) { return d.weight || 1; });

    D.treemap()
      .tile(D.treemapSquarify)
      .size([W - 2 * PAD, H - 2 * PAD])
      .paddingInner(0)
      .round(false)(root);

    /* d3 owns the GEOMETRY; the ranking owns the POSITION.
       Reading the leaves back in geometric order and then handing those slots out in the
       caller's array order makes the reorder explicit and deterministic: the caller's array
       IS the turn's strength ranking, so the strongest territory always takes the first
       slot and a ranking change always moves rectangles. Relying on d3's leaf order to
       carry the ranking made the reorder depend on library internals. */
    var slots = root.leaves().map(function (n) {
      return { x: n.x0 + PAD, y: n.y0 + PAD, w: n.x1 - n.x0, h: n.y1 - n.y0 };
    });
    slots.sort(function (a, b) { return (a.y - b.y) || (a.x - b.x); });
    if (view.lens === 'iso') slots.sort(function (a, b) { return (a.x + a.y) - (b.x + b.y); });

    var rects = {}, order = [];
    territories.forEach(function (t, i) {
      var r = slots[i % slots.length];
      rects[t.id] = view.lens === 'iso'
        ? { x: r.x, y: r.y, w: Math.max(2, r.w - GAP), h: Math.max(2, r.h - GAP) }
        : inset({ x: r.x, y: r.y, w: r.w - GAP, h: r.h - GAP }, 2);
      order.push(t.id);
    });
    return { rects: rects, order: order };
  }

  function structKey(lens, level, drill, territories, units) {
    /* Identity SET, not order. A pure re-ranking between turns must NOT count as a
       structural change, or the map snaps instead of reordering with continuity
       (VISUAL_AND_BIAS_DIRECTION line 17). Only a different cast of territories, or a
       different unit-to-territory assignment, forces a rebuild. */
    var terrIds = territories.map(function (t) { return t.id; }).sort().join(',');
    var assign = units.map(function (u) { return u.symbol + '@' + u.territory; }).sort().join(',');
    return [lens, level, drill || '-', terrIds, assign].join('|');
  }

  /* ---------------- accessible text equivalents (one implementation, used twice) ----------------
     The territory and node labels ARE these components' text equivalents: they are what a
     reader who never sees the geometry gets. V00C's component exhibition renders the same
     strings, so the label is composed here once and exported rather than written again there. */
  function territoryLabel(t) {
    return t.name + ' territory. ' + t.member_count + ' settlements. median RS63 ' +
      (t.median_rs63_pp === null || t.median_rs63_pp === undefined
        ? 'unknown \u2014 no observation this turn'
        : t.median_rs63_pp + ' percentage points') +
      '. terrain richness ' + t.richness + ' of 4.';
  }

  function nodeLabel(u) {
    return u.symbol + ', ' + u.industry + '. ' +
      (u.rs63_pctile === null || u.rs63_pctile === undefined
        ? 'RS63 percentile unavailable, insufficient history'
        : 'RS63 percentile ' + u.rs63_pctile) +
      (u.adtv_cr === null || u.adtv_cr === undefined
        ? ', turnover unknown'
        : ', turnover ' + u.adtv_cr + ' crore') + '.';
  }

  /* ---------------- DOM build ---------------- */
  function buildDom(svg, rects, territories, units) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    svg.appendChild(defs());
    view.gTerr = el('g', { 'class': 'territories' });
    view.gFog = el('g', { 'class': 'fog-layer' });
    view.gNodes = el('g', { 'class': 'nodes' });
    view.gLabels = el('g', { 'class': 'plate-labels' });
    svg.appendChild(view.gTerr); svg.appendChild(view.gFog);
    svg.appendChild(view.gNodes); svg.appendChild(view.gLabels);

    view.terr = {};
    view.nodes = {};

    territories.forEach(function (t) {
      var g = el('g', { 'class': 'terr-g', 'data-terr': t.id, tabindex: '0', role: 'button' });
      g.setAttribute('aria-label', territoryLabel(t));
      var top = el('polygon', { 'class': 'terr terr-top', 'data-terr': t.id });
      var wallL = el('polygon', { 'class': 'wall wall-l', 'data-terr': t.id });
      var wallR = el('polygon', { 'class': 'wall wall-r', 'data-terr': t.id });
      var rect = el('rect', { 'class': 'terr terr-rect', 'data-terr': t.id, rx: 3 });
      var hatchP = el('polygon', { 'class': 'hatch', 'data-terr': t.id });
      var hatchG = el('g', { 'class': 'hatch', 'aria-hidden': 'true' });
      var contour = el('path', { 'class': 'contour', 'data-terr': t.id });
      var edge = el('polygon', { 'class': 'plateau-edge', 'data-terr': t.id });
      var plateEdge = el('rect', { 'class': 'plateau-edge', 'data-terr': t.id, rx: 3 });
      var lbl = el('text', { 'class': 'terr-label' });
      var ttl = el('title');
      ttl.textContent = t.name + ' \u2014 terrain ' + t.richness + ' of 4';
      lbl.appendChild(ttl);
      var sub = el('text', { 'class': 'terr-sub' });

      g.appendChild(rect); g.appendChild(wallL); g.appendChild(wallR);
      g.appendChild(top); g.appendChild(hatchP); g.appendChild(hatchG);
      g.appendChild(contour); g.appendChild(edge); g.appendChild(plateEdge);
      view.gTerr.appendChild(g);
      view.gLabels.appendChild(lbl); view.gLabels.appendChild(sub);
      view.terr[t.id] = { g: g, top: top, wallL: wallL, wallR: wallR, rect: rect,
                          hatchP: hatchP, hatchG: hatchG, contour: contour, edge: edge,
                          plateEdge: plateEdge, lbl: lbl, sub: sub, t: t };
    });

    units.forEach(function (u) {
      var g = el('g', {
        'class': 'node', 'data-unit': u.symbol, 'data-evidence': u.evidence,
        'data-terr': u.territory, tabindex: '0', role: 'button'
      });
      g.setAttribute('aria-label', nodeLabel(u));
      var hit = el('circle', { 'class': 'hit' });
      var ring = el('circle', { 'class': 'ring', fill: 'none' });
      var dot = el('circle', { 'class': 'dot' });
      g.appendChild(hit); g.appendChild(ring); g.appendChild(dot);
      view.gNodes.appendChild(g);
      var lab = el('text', { 'class': 'node-label', 'data-unit': u.symbol, 'text-anchor': 'middle' });
      view.gLabels.appendChild(lab);
      var fog = el(view.lens === 'iso' ? 'ellipse' : 'circle', { 'class': 'fog', 'data-unit': u.symbol });
      view.gFog.appendChild(fog);
      view.nodes[u.symbol] = { g: g, hit: hit, ring: ring, dot: dot, lab: lab, fog: fog, u: u };
    });
  }

  /* ---------------- geometry application (called every tween frame) ---------------- */
  function applyGeom(rects, territories, depths) {
    var placed = [];
    var terrOf = {};

    territories.forEach(function (t) {
      var box = rects[t.id];
      var v = view.terr[t.id];
      if (!box || !v) return;
      terrOf[t.id] = box;
      var d = (depths && depths[t.id] !== undefined) ? depths[t.id] : depthFor(t);
      var isIso = view.lens === 'iso';

      v.top.style.display = isIso ? '' : 'none';
      v.wallL.style.display = isIso ? '' : 'none';
      v.wallR.style.display = isIso ? '' : 'none';
      v.rect.style.display = isIso ? 'none' : '';
      v.hatchP.style.display = isIso ? '' : 'none';
      v.hatchG.style.display = isIso ? 'none' : '';
      v.edge.style.display = isIso ? '' : 'none';
      v.plateEdge.style.display = isIso ? 'none' : '';
      v.contour.style.display = isIso ? 'none' : '';

      var A = iso(box.x, box.y, d), B = iso(box.x + box.w, box.y, d);
      var C = iso(box.x + box.w, box.y + box.h, d), D = iso(box.x, box.y + box.h, d);
      var Cg = iso(box.x + box.w, box.y + box.h, 0);
      var Bg = iso(box.x + box.w, box.y, 0);
      var Dg = iso(box.x, box.y + box.h, 0);
      var topPts = pts([A, B, C, D]);

      v.top.setAttribute('points', topPts);
      v.wallL.setAttribute('points', pts([D, C, Cg, Dg]));
      v.wallR.setAttribute('points', pts([B, C, Cg, Bg]));
      v.hatchP.setAttribute('points', topPts);
      v.hatchP.setAttribute('fill', 'url(#hatch-r' + Math.max(1, t.richness) + ')');
      v.edge.setAttribute('points', topPts);
      v.rect.setAttribute('x', box.x.toFixed(1)); v.rect.setAttribute('y', box.y.toFixed(1));
      v.rect.setAttribute('width', box.w.toFixed(1)); v.rect.setAttribute('height', box.h.toFixed(1));
      v.plateEdge.setAttribute('x', box.x.toFixed(1)); v.plateEdge.setAttribute('y', box.y.toFixed(1));
      v.plateEdge.setAttribute('width', box.w.toFixed(1)); v.plateEdge.setAttribute('height', box.h.toFixed(1));

      // flat hatch and contour only need rebuilding when the plate lens is active
      if (!isIso) {
        while (v.hatchG.firstChild) v.hatchG.removeChild(v.hatchG.firstChild);
        var hg = hatchGroup(box, t.richness, t.id);
        while (hg.firstChild) v.hatchG.appendChild(hg.firstChild);
        v.contour.setAttribute('d', contourPath(box, t.id));
      }

      var wid = isIso ? (box.w + box.h) * KX * S - 26 : Math.min(box.w - 16, 320);
      var anchor = isIso ? 'middle' : 'start';
      var at = isIso
        ? { x: (A.x + B.x) / 2, y: (A.y + B.y) / 2 + 2 }
        : { x: box.x + 8, y: box.y + 21 };
      var name = fitLabel(t.name, wid, 16);
      var subTxt = fitLabel(
        (t.median_rs63_pp === null || t.median_rs63_pp === undefined
          ? 'unknown' : (t.median_rs63_pp > 0 ? '+' : '') + t.median_rs63_pp.toFixed(1) + 'pp') +
        ' \u00b7 terrain ' + t.richness + '/4', wid, 12, 0.64);
      v.lbl.setAttribute('x', at.x.toFixed(1)); v.lbl.setAttribute('y', at.y.toFixed(1));
      v.lbl.setAttribute('text-anchor', anchor);
      /* rebuild the label only when its TEXT changes: textContent includes the <title>
         child, so comparing against it would churn the DOM on every tween frame. */
      if (v.lbl.getAttribute('data-name') !== name) {
        v.lbl.setAttribute('data-name', name);
        while (v.lbl.firstChild) v.lbl.removeChild(v.lbl.firstChild);
        v.lbl.appendChild(document.createTextNode(name));
        var tt = el('title');
        tt.textContent = t.name + ' \u2014 terrain ' + t.richness + ' of 4';
        v.lbl.appendChild(tt);
      }
      v.sub.setAttribute('x', at.x.toFixed(1)); v.sub.setAttribute('y', (at.y + 16).toFixed(1));
      v.sub.setAttribute('text-anchor', anchor);
      if (v.sub.getAttribute('data-text') !== subTxt) {
        v.sub.setAttribute('data-text', subTxt);
        v.sub.textContent = subTxt;
      }

      /* reserve the space the DRAWN glyphs actually occupy (advanceOf), not a per-glyph estimate:
         the title box is what the settlement-label culling tests against. */
      placed.push(labelBox(at.x, at.y, name, 16, 0.5, anchor, advanceOf(v.lbl, name)));
      placed.push(labelBox(at.x, at.y + 16, subTxt, 12, 0.64, anchor, advanceOf(v.sub, subTxt)));
    });

    // settlements: layout (position) moves with the tween; encodings snap
    var byTerr = {};
    view.units.forEach(function (u) { (byTerr[u.territory] = byTerr[u.territory] || []).push(u); });

    var candidates = [];
    view.units.forEach(function (u) {
      var box = terrOf[u.territory];
      var n = view.nodes[u.symbol];
      if (!box || !n) return;
      var peers = byTerr[u.territory];
      var idx = peers.indexOf(u);
      var cols = Math.max(1, Math.floor(Math.sqrt(peers.length)));
      var rows = Math.max(1, Math.ceil(peers.length / cols));
      var inner = inset(box, 26);
      var col = idx % cols, row = Math.floor(idx / cols);
      var px = inner.x + (inner.w * (col + 0.5)) / cols;
      var py = inner.y + (inner.h * (row + 0.55)) / rows;
      var p = view.lens === 'iso'
        ? iso(px, py, (depths && depths[u.territory] !== undefined) ? depths[u.territory] : depthFor(view.terr[u.territory].t))
        : { x: px, y: py };

      /* the floor is a density ramp, declared in the token layer and read here - one
         implementation, and the beginner/pro switch actually moves geometry. */
      var floorR = motionMs('--node-min-r', 3.5);
      var rad = 3.5 + 5.5 * Math.sqrt(Math.max(0, u.adtv_cr || 0) / 60);
      if (u.adtv_cr === null || u.adtv_cr === undefined) rad = Math.max(4.5, floorR);
      rad = Math.min(Math.max(rad, floorR), 13);

      ['hit', 'ring', 'dot'].forEach(function (k) {
        n[k].setAttribute('cx', p.x.toFixed(1));
        n[k].setAttribute('cy', p.y.toFixed(1));
      });
      n.hit.setAttribute('r', Math.max(11, rad + 5).toFixed(1));
      n.ring.setAttribute('r', (rad + 4).toFixed(1));
      n.dot.setAttribute('r', rad.toFixed(1));
      var ramp = rampVar(u.rs63_pctile);
      n.dot.setAttribute('fill', ramp);
      n.dot.setAttribute('color', ramp);

      var fog = u.evidence === 'fogged' || u.evidence === 'thin';
      n.fog.style.display = fog ? '' : 'none';
      if (view.lens === 'iso') {
        n.fog.setAttribute('cx', p.x.toFixed(1));
        n.fog.setAttribute('cy', (p.y + 6).toFixed(1));
        n.fog.setAttribute('rx', '20'); n.fog.setAttribute('ry', '10');
      } else {
        n.fog.setAttribute('cx', p.x.toFixed(1));
        n.fog.setAttribute('cy', p.y.toFixed(1));
        n.fog.setAttribute('r', '17');
      }

      var showLabel = box.w * KX * S * 1.6 >= 120;
      if (!showLabel) { n.lab.style.display = 'none'; return; }
      var text = fitLabel(u.symbol, inner.w / cols * KX * S * 1.6, 12, 0.64);
      var yy = p.y + rad + 13;
      candidates.push({ n: n, text: text, x: p.x, y: yy, r: rad });
    });

    /* Settlement labels are culled, not hoped for: titles reserve their space first, then
       the remaining names are offered largest-settlement-first and a colliding name is
       dropped. The unit stays discoverable by hover, focus and accessible name. */
    candidates.sort(function (a, b) { return b.r - a.r; });
    candidates.forEach(function (c) {
      var lab = c.n.lab;
      if (lab.textContent !== c.text) lab.textContent = c.text;
      /* the settlement's own measured advance: the estimate (0.64 em per glyph) under-reserved
         the space and let a name sit inside a territory title's real width */
      var box = labelBox(c.x, c.y, c.text, 12, 0.64, 'middle', advanceOf(lab, c.text));
      if (placed.some(function (p) { return boxesOverlap(p, box, 3); })) {
        lab.style.display = 'none';
        return;
      }
      placed.push(box);
      lab.style.display = '';
      lab.setAttribute('x', c.x.toFixed(1));
      lab.setAttribute('y', c.y.toFixed(1));
    });

    applyState();
  }

  /* ---------------- render ---------------- */
  function render(svg, ctx) {
    view.svg = svg;
    view.lens = ctx.lens || 'iso';
    view.level = ctx.level || 'industry';
    view.drill = ctx.drill || null;
    view.territories = ctx.territories || [];
    view.units = ctx.units || [];

    svg.setAttribute('viewBox', view.lens === 'iso' ? '0 0 ' + VIEW_W + ' ' + VIEW_H : '0 0 ' + W + ' ' + H);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');

    var key = structKey(view.lens, view.level, view.drill, view.territories, view.units);
    var laid = computeRects(view.territories);
    var targetDepths = {};
    view.territories.forEach(function (t) { targetDepths[t.id] = depthFor(t); });
    var structural = key !== view.key;
    /* Any tween still in flight belongs to a layout that is about to be replaced. Without
       this cancel its remaining frames keep writing view.rects and applying geometry, so a
       finished structural render gets silently overwritten by the previous target. */
    if (view.raf) { cancelAnimationFrame(view.raf); view.raf = 0; }
    view.last = {
      structural: structural, animate: ctx.animate !== false,
      territories: view.territories.length,
      order: view.territories.map(function (t) { return t.id; }).join(','),
      turnKey: view.territories.map(function (t) { return (t.median_rs63_pp === null || t.median_rs63_pp === undefined ? 'x' : t.median_rs63_pp); }).join(',')
    };

    if (structural) {
      view.key = key;
      buildDom(svg, laid.rects, view.territories, view.units);
      view.rects = {};
      view.depths = targetDepths;
      view.territories.forEach(function (t) { view.rects[t.id] = laid.rects[t.id]; });
      applyGeom(view.rects, view.territories, view.depths);
      // a structural change fades in rather than pretending to interpolate
      if (ctx.animate !== false) {
        svg.style.opacity = '0';
        requestAnimationFrame(function () { svg.style.opacity = '1'; });
      }
      return;
    }

    if (ctx.animate === false) {
      view.rects = {};
      view.depths = targetDepths;
      view.territories.forEach(function (t) { view.rects[t.id] = laid.rects[t.id]; });
      applyGeom(view.rects, view.territories, view.depths);
      return;
    }

    tweenTo(laid.rects, targetDepths);
  }

  /* layout tween: rects and platform heights interpolate, encodings snap */
  function tweenTo(target, targetDepths) {
    var from = {}, fromDepth = {};
    view.territories.forEach(function (t) {
      from[t.id] = view.rects[t.id] || target[t.id];
      fromDepth[t.id] = view.depths[t.id] !== undefined ? view.depths[t.id] : targetDepths[t.id];
    });

    var dur = motionMs('--motion-medium', 420);
    if (dur <= 0) {
      view.rects = {};
      view.depths = targetDepths;
      view.territories.forEach(function (t) { view.rects[t.id] = target[t.id]; });
      applyGeom(view.rects, view.territories, view.depths);
      return;
    }

    if (view.raf) cancelAnimationFrame(view.raf);
    var t0 = performance.now();

    function frame(now) {
      var raw = Math.min(1, (now - t0) / dur);
      var e = easeOutCubic(raw);
      var cur = {}, curDepth = {};
      view.territories.forEach(function (t) {
        var a = from[t.id], b = target[t.id];
        cur[t.id] = a
          ? { x: lerp(a.x, b.x, e), y: lerp(a.y, b.y, e), w: lerp(a.w, b.w, e), h: lerp(a.h, b.h, e) }
          : b;
        curDepth[t.id] = lerp(fromDepth[t.id], targetDepths[t.id], e);
      });
      view.rects = cur;
      view.depths = curDepth;
      applyGeom(cur, view.territories, curDepth);
      if (raw < 1) view.raf = requestAnimationFrame(frame);
      else view.raf = 0;
    }
    view.raf = requestAnimationFrame(frame);
  }

  function terrRichness(id) {
    for (var i = 0; i < view.territories.length; i++) {
      if (view.territories[i].id === id) return view.territories[i].richness || 1;
    }
    return 1;
  }

  function rampVar(pct) {
    if (pct === null || pct === undefined) return 'var(--absent)';
    if (pct > 90) return 'var(--ramp-5)';
    if (pct > 65) return 'var(--ramp-4)';
    if (pct > 40) return 'var(--ramp-3)';
    if (pct > 15) return 'var(--ramp-2)';
    return 'var(--ramp-1)';
  }

  /* class-only update: focus / pin / compare / dim. Transitions are CSS-driven so the
     linked highlight animates instead of snapping. */
  function applyState() {
    var svg = view.svg;
    if (!svg) return;
    var focusMembers = null;
    if (live.focus) {
      for (var i = 0; i < view.territories.length; i++) {
        if (view.territories[i].id === live.focus) focusMembers = view.territories[i].members;
      }
    }
    Object.keys(view.terr).forEach(function (id) {
      var v = view.terr[id];
      var isFocus = live.focus === id;
      var dim = !!(live.focus && !isFocus);
      v.g.setAttribute('data-dim', dim ? 'true' : 'false');
      v.g.setAttribute('data-focus', isFocus ? 'true' : 'false');
    });
    Object.keys(view.nodes).forEach(function (sym) {
      var n = view.nodes[sym];
      var member = focusMembers ? focusMembers.indexOf(sym) !== -1 : false;
      n.g.setAttribute('data-dim', live.focus && !member ? 'true' : 'false');
      n.g.setAttribute('data-spark', member && !!live.focus ? 'true' : 'false');
      n.g.setAttribute('data-pinned', live.pinned === sym ? 'true' : 'false');
      if (live.compare[0] === sym) n.g.setAttribute('data-compare', 'a');
      else if (live.compare[1] === sym) n.g.setAttribute('data-compare', 'b');
      else n.g.removeAttribute('data-compare');
      n.lab.setAttribute('data-dim', live.focus && !member ? 'true' : 'false');
    });
  }

  function update(ctx) {
    live.focus = ctx.focus || null;
    live.pinned = ctx.pinned || null;
    live.compare = ctx.compare || [null, null];
    applyState();
  }

  function nodeXY(symbol) {
    var svg = document.getElementById('atlas');
    if (!svg) return null;
    var g = svg.querySelector('.node[data-unit="' + String(symbol).replace(/["\\]/g, '\\$&') + '"]');
    if (!g) return null;
    var hit = g.querySelector('.hit');
    var box = svg.getBoundingClientRect();
    var vb = svg.viewBox.baseVal;
    var s = Math.min(box.width / vb.width, box.height / vb.height);
    var offX = (box.width - vb.width * s) / 2;
    var offY = (box.height - vb.height * s) / 2;
    return {
      x: box.left + offX + parseFloat(hit.getAttribute('cx')) * s,
      y: box.top + offY + parseFloat(hit.getAttribute('cy')) * s
    };
  }

  /* the advance cache measures against the LIVE font. A @font-face resolves asynchronously, so
     the first structural render can measure the fallback face; once the real face is ready the
     cache is dropped and the label pass re-applied, or the culling would keep decisions taken
     against metrics the surface no longer draws with. */
  if (document.fonts && document.fonts.ready && document.fonts.ready.then) {
    document.fonts.ready.then(function () {
      measureCache = {};
      if (view.svg && view.territories.length) applyGeom(view.rects, view.territories, view.depths);
    });
  }

  window.RTSAtlas = { render: render, update: update, nodeXY: nodeXY, isTweening: function () { return !!view.raf; },
                      lastRender: function () { return view.last || null; },
                      territoryLabel: territoryLabel, nodeLabel: nodeLabel };
})();
