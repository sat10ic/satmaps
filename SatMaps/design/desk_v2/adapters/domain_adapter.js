"use strict";
/**
 * adapters/domain_adapter.js - Desk v2 pure domain contracts (pass-through / mapping only).
 *
 * Hard rules this module obeys (SPEC section 2 + section 6, brief "Implementation invariants"):
 *   - NO formula is authored here. The only formulas the v2 presentation ever shows come from the
 *     payload's own `proxy_formulas` declaration (see adapters/payload_adapter.js).
 *   - NO group statistic, range, percentile, population or rank is computed. Where the payload
 *     declares no input for a declared descriptive reducer, the record reports
 *     `availability:'unavailable-policy'` (or 'build-degraded') with the exact absent input.
 *   - Colour-scale metadata is reported as declared-or-missing; a missing domain is NEVER replaced
 *     by a computed min/max - it renders "scale unavailable: metadata missing" (SPEC section 5).
 *
 * PORTED HELPERS: none. The v2 tree reimplements what it needs from the SPEC and consumes the
 * audited payload stores as data. `PORTED_HELPERS` is exported (and empty) so the port list is
 * machine-checkable rather than a claim in a comment.
 *
 * Loaded as a plain browser script by the v2 builder (single namespace root.DeskV2) and required
 * directly by the v2 tests; it never touches the DOM.
 */
(function (root, factory) {
  if (typeof module === "object" && module && module.exports) {
    module.exports = factory(require("./payload_adapter.js"));
  } else {
    root.DeskV2 = root.DeskV2 || {};
    root.DeskV2.DomainAdapter = factory(root.DeskV2.PayloadAdapter);
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function (Payload) {
  "use strict";

  var PORTED_HELPERS = [];

  /* Canonical command vocabulary (SPEC section 2 "Commands"): unchanged names and semantics. */
  var COMMANDS = [
    { id: "WATCH", label: "WATCH", hint: "keep under observation" },
    { id: "ACT", label: "ACT", hint: "record hypothetical plan" },
    { id: "SKIP", label: "SKIP", hint: "record why" }
  ];
  var PLAN_TYPES = ["DIRECT", "CONDITIONAL"];
  var EVIDENCE_SECTIONS = ["for", "against", "unknown"];

  /* Colour-scale decline: the exact SPEC string, never a silent rescale. */
  var SCALE_MISSING_REASON = "scale unavailable: metadata missing";

  /* Declared heatmap lenses (SPEC section 5 element spec). Each declares the metric key it would
     drive the colour with and the availability of that metric's declared input. Display-only. */
  var LENS_REGISTRY = [
    { id: "strength", label: "Strength", metricKey: "rs63_pp", scope: "member", availability: "available",
      reason: "per-member rs63_pp is payload-declared with declared provenance" },
    { id: "change", label: "Change", metricKey: "delta5_median_rs63_pp", scope: "group", availability: "unavailable-policy",
      reason: "no payload source declares a matched-member 5-session delta; the declared reducer renders unavailable" },
    { id: "breadth", label: "Breadth", metricKey: "breadth_above20", scope: "group", availability: "unavailable-policy",
      reason: "the group denominator is not payload-declared; coverage stays null and is never zero-filled" },
    { id: "participation", label: "Participation", metricKey: "rvol20", scope: "member", availability: "build-degraded",
      reason: "per-member rvol20 is declared but the payload declares no provenance token for it; no group median is declared" },
    { id: "tightness", label: "Tightness", metricKey: "rmv", scope: "member", availability: "build-degraded",
      reason: "raw RMV is declared by the raw-RMV stores over a declared window; no group distribution is declared" },
    { id: "catalysts", label: "Catalysts", metricKey: "event_count", scope: "group", availability: "unavailable-policy",
      reason: "stable event id -> member/theme linkage is not declared by the payload; the count renders unavailable" },
    { id: "coverage", label: "Coverage", metricKey: "coverage", scope: "group", availability: "unavailable-policy",
      reason: "per-metric denominators are not payload-declared; coverage renders as an em dash, never 0" }
  ];

  function isPlain(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function copy(v) { return v === undefined ? null : JSON.parse(JSON.stringify(v)); }
  function copyOrNull(v) { return v === undefined || v === null ? null : copy(v); }

  /* ---------------------------------------------------------------- themes / industries */
  function themeRecord(snapshot, themeId) {
    var raw = Payload.territoryOf(snapshot, themeId);
    var rts = Payload.rawOf(snapshot, "RTS");
    if (!raw) {
      return { themeId: themeId, parentId: null, name: null, level: null, members: [], membersDeclared: null,
        provenance: null, formula: null, subThemes: [], metrics: {},
        cohort: { eligible: null, total: null, coverage: null, basis: "source-default" },
        colourScale: colourScale(snapshot, "rs63_pp"),
        availability: rts ? "empty" : "unavailable-policy",
        reason: rts ? "no declared territory for " + themeId + " in rts_data.territories[]"
          : "payload store RTS is not present in this bundle" };
    }
    var sub = Array.isArray(raw.sub_territories) ? raw.sub_territories : [];
    return {
      themeId: raw.id,
      parentId: raw.parent || null,
      name: raw.name,
      level: raw.level || null,
      /* members and the declared member count are passed through exactly as the payload wrote them */
      members: Array.isArray(raw.members) ? raw.members.slice() : [],
      membersDeclared: raw.member_count === undefined ? null : raw.member_count,
      provenance: copyOrNull(raw.provenance),
      formula: copyOrNull(raw.formula),
      subThemes: sub.map(function (s) {
        return { themeId: s.id, parentId: s.parent || null, name: s.name,
          members: Array.isArray(s.members) ? s.members.slice() : [],
          membersDeclared: s.member_count === undefined ? null : s.member_count,
          provenance: copyOrNull(s.provenance), formula: copyOrNull(s.formula) };
      }),
      metrics: {},
      /* a group denominator the payload does not declare stays null - never a computed count */
      cohort: { eligible: null, total: null, coverage: null, basis: "source-default" },
      colourScale: colourScale(snapshot, "rs63_pp"),
      availability: "available",
      reason: null
    };
  }

  /* The colour scale is metadata about the payload's declarations, and the payload declares no
     domain, no palette version and no validity window here. It is therefore reported as missing
     (neutral tiles), never computed from the values on screen. */
  function colourScale(snapshot, metricKey) {
    var declaredMetric = metricKey === undefined || metricKey === null ? "rs63_pp" : metricKey;
    return {
      metricKey: declaredMetric,
      metricVersion: Payload.recordOf(snapshot, "RTS") ? Payload.recordOf(snapshot, "RTS").version : null,
      domain: [null, null],
      transform: "linear",
      paletteVersion: null,
      cohortBasis: "source-default",
      validFrom: null,
      validTo: null,
      availability: "unavailable-policy",
      reason: SCALE_MISSING_REASON
    };
  }

  /* ---------------------------------------------------------------- constituent records */
  function unitRecord(snapshot, symbol) {
    var raw = Payload.unitOf(snapshot, symbol);
    var rts = Payload.rawOf(snapshot, "RTS");
    if (!raw) {
      return { symbol: symbol, industry: null, subIndustry: null, territory: null, pillars: [],
        fogged: null, provenance: null, availability: rts ? "empty" : "unavailable-policy",
        reason: rts ? "no declared record for " + symbol + " in rts_data.units[]"
          : "payload store RTS is not present in this bundle" };
    }
    return {
      symbol: raw.symbol,
      industry: raw.industry,
      subIndustry: raw.sub_industry === undefined ? null : raw.sub_industry,
      territory: raw.territory === undefined ? null : raw.territory,
      pillars: copy(Array.isArray(raw.pillars) ? raw.pillars : []),
      fogged: raw.fogged === true,
      provenance: copyOrNull(raw.provenance),
      availability: "available",
      reason: null
    };
  }

  /* Evidence rail: three equal sections (SPEC section 5 "Evidence rail"). Classification is a pure
     mapping of payload-declared fields: a pillar the payload declares `unavailable` (state or
     provenance) is an unknown; a lit pillar is evidence for; everything else is evidence against.
     Conflicting evidence is never hidden, and no score is produced. */
  function evidenceRail(unitRecordOrSnapshot, symbol) {
    var unit = symbol === undefined ? unitRecordOrSnapshot : unitRecord(unitRecordOrSnapshot, symbol);
    var rail = { for: [], against: [], unknown: [], sections: EVIDENCE_SECTIONS.slice(), score: null };
    (unit.pillars || []).forEach(function (p) {
      var item = {
        key: p.key === undefined ? null : p.key,
        label: p.label === undefined ? null : p.label,
        state: p.state === undefined ? null : p.state,
        value: p.value === undefined ? null : p.value,
        provenance: p.provenance === undefined ? null : p.provenance,
        note: p.note === undefined ? null : p.note,
        lit: p.lit === true,
        source: "rts_data:units[]." + unit.symbol + ".pillars"
      };
      if (item.state === "unavailable" || item.provenance === "unavailable") { rail.unknown.push(item); return; }
      if (item.lit) { rail.for.push(item); return; }
      rail.against.push(item);
    });
    return rail;
  }

  /* ---------------------------------------------------------------- source strip */
  function sourceStrip(snapshot) {
    var rts = Payload.rawOf(snapshot, "RTS");
    var rec = Payload.recordOf(snapshot, "RTS");
    if (!rts) {
      return { sourceMode: null, session: null, basis: null, metricVersion: null, provenance: null,
        disclosure: null, cohortDisclosure: null, notPointInTime: null,
        availability: "unavailable-policy", reason: "payload store RTS is not present in this bundle",
        declaredBy: "design/prototype/rts_data.js" };
    }
    var regime = isPlain(rts.regime) ? rts.regime : {};
    var universe = isPlain(rts.universe) ? rts.universe : {};
    return {
      sourceMode: rts.schema_id === undefined ? null : rts.schema_id,
      session: rec ? rec.asof : null,
      basis: universe.basis === undefined ? null : universe.basis,
      metricVersion: rec ? rec.version : null,
      provenance: regime.provenance === undefined ? null : regime.provenance,
      disclosure: rts.source_disclosure === undefined ? null : rts.source_disclosure,
      cohortDisclosure: universe.disclosure === undefined ? null : universe.disclosure,
      notPointInTime: typeof rts.source_disclosure === "string"
        ? rts.source_disclosure.indexOf("NOT A POINT-IN-TIME UNIVERSE") !== -1 : null,
      availability: "available",
      reason: null,
      declaredBy: "design/prototype/rts_data.js"
    };
  }

  function declaredLenses(snapshot) {
    return LENS_REGISTRY.map(function (l) {
      var out = {};
      Object.keys(l).forEach(function (k) { out[k] = l[k]; });
      out.payloadDeclared = Payload.METRICS.concat(Payload.STORE_METRICS).some(function (m) { return m.key === l.metricKey; });
      return out;
    });
  }

  /* The declared descriptor of a metric key: the payload's own label and unit for that key, or
     null when no source declares the key. The chrome shows the declared label, never the raw key
     (design review F5: internal ids leave user copy); an undeclared key renders the blank token. */
  function metricDescriptor(key) {
    var all = Payload.METRICS.concat(Payload.STORE_METRICS);
    var i = 0;
    for (i = 0; i < all.length; i++) {
      if (all[i].key === key) {
        return {
          key: all[i].key,
          label: all[i].label === undefined ? null : all[i].label,
          unit: all[i].unit === undefined ? null : all[i].unit
        };
      }
    }
    return null;
  }

  return {
    PORTED_HELPERS: PORTED_HELPERS,
    COMMANDS: COMMANDS,
    PLAN_TYPES: PLAN_TYPES,
    EVIDENCE_SECTIONS: EVIDENCE_SECTIONS,
    SCALE_MISSING_REASON: SCALE_MISSING_REASON,
    LENS_REGISTRY: LENS_REGISTRY,
    themeRecord: themeRecord,
    colourScale: colourScale,
    unitRecord: unitRecord,
    evidenceRail: evidenceRail,
    sourceStrip: sourceStrip,
    declaredLenses: declaredLenses,
    metricDescriptor: metricDescriptor
  };
});
