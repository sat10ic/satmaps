/* SatMaps live shortlist facet (S-32).
 * Renders window.LIVE_SHORTLIST when present (contract doc: the delayed-shortlist adapters directory);
 * otherwise the honest DISABLED state (DEC-064). Sampled observations only — never tick-exact.
 * No animation anywhere: reduced-motion is trivially satisfied; numerical text never animates.
 * PC/laptop only (DEC-044): hidden below 1024px by the stylesheet.
 */
(function () {
  "use strict";

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = String(text);
    return n;
  }

  function isObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function shown(value) {
    return value == null || value === "unavailable" || value === "" ? "unavailable" : String(value);
  }

  function finite(value) {
    return typeof value === "number" && Number.isFinite(value);
  }

  function badge(text, kind) {
    return el("span", "lf-badge lf-badge-" + (kind || "delayed"), text);
  }

  function fmtAgo(seconds) {
    if (seconds == null || !Number.isFinite(seconds) || seconds < 0) return "age unavailable";
    if (seconds < 90) return Math.floor(seconds) + "s old";
    if (seconds < 5400) return Math.round(seconds / 60) + "m old";
    if (seconds < 172800) return Math.round(seconds / 3600) + "h old";
    return Math.round(seconds / 86400) + "d old";
  }

  function headRow(root, doc) {
    var head = el("div", "lf-head");
    var src = (doc && isObject(doc.source)) ? doc.source : {};
    var obs = (doc && Array.isArray(doc.observations)) ? doc.observations : [];
    var nowMs = Date.now();
    var futureSeen = false;
    var latest = obs.map(function (o) {
      if (!isObject(o) || o.available !== true || o.identity_status !== "validated"
          || typeof o.symbol !== "string" || !o.symbol
          || ["EQ", "BE", "BZ"].indexOf(o.series) < 0
          || typeof o.session !== "string" || !o.session
          || (typeof src.session === "string" && src.session && o.session !== src.session)
          || typeof o.exchange_ts !== "string"
          || !/T.*(?:Z|[+-]\d{2}:\d{2})$/i.test(o.exchange_ts)) return null;
      var ms = Date.parse(o.exchange_ts);
      if (!Number.isFinite(ms)) return null;
      if (ms > nowMs) { futureSeen = true; return null; }
      return { observation: o, ms: ms };
    }).filter(Boolean).sort(function (a, b) { return b.ms - a.ms; })[0];
    var mode = "DISABLED";
    var licensedMetadata = src.admissibility === "licensed"
      && typeof src.provider === "string" && !!src.provider.trim()
      && ["local-bridge", "replay"].indexOf(src.transport) >= 0
      && typeof src.session === "string" && !!src.session
      && finite(src.delay_seconds) && src.delay_seconds >= 0;
    if (src.admissibility === "licensed") {
      var ageBudget = doc && isObject(doc.poll) ? doc.poll.exchange_age_budget_seconds : null;
      if (!licensedMetadata || !latest || !finite(ageBudget) || ageBudget <= 0) {
        mode = "SOURCE STATUS UNAVAILABLE";
      } else {
        var age = (nowMs - latest.ms) / 1000;
        mode = age > ageBudget ? "STALE" : (age > 30 ? "DELAYED" : "NEAR-LIVE");
      }
    } else if (src.admissibility === "research_only") {
      mode = "RESEARCH ONLY";
    } else if (doc && isObject(doc.source)) {
      mode = "SOURCE STATUS UNAVAILABLE";
    }
    head.appendChild(badge(mode, mode === "DISABLED" ? "off" : "on"));
    head.appendChild(el("b", "lf-title", "Shortlist monitor"));
    head.appendChild(el("span", "lf-meta", "source: " + (typeof src.provider === "string" && src.provider ? src.provider : "unavailable")));
    head.appendChild(el("span", "lf-meta", "frozen session: " + (((doc && doc.frozen && doc.frozen[0] && doc.frozen[0].source_session) || src.session) || "not set")));
    head.appendChild(el("span", "lf-meta", "observed session: " + (typeof src.session === "string" && src.session ? src.session : "unavailable")));
    if (latest) {
      head.appendChild(el("span", "lf-meta", "last observation: " + latest.observation.exchange_ts));
      head.appendChild(el("span", "lf-meta", "exchange age: " + fmtAgo((Date.now() - latest.ms) / 1000)));
      var receivedAt = latest.observation.received_at;
      var receivedMs = (typeof receivedAt === "string" && /T.*(?:Z|[+-]\d{2}:\d{2})$/i.test(receivedAt))
        ? Date.parse(receivedAt) : NaN;
      head.appendChild(el("span", "lf-meta", "received age: " +
        fmtAgo(Number.isFinite(receivedMs) ? (Date.now() - receivedMs) / 1000 : null)));
    } else {
      head.appendChild(el("span", "lf-meta", "exchange age: age unavailable"));
      head.appendChild(el("span", "lf-meta", "received age: age unavailable"));
    }
    head.appendChild(el("span", "lf-meta", "declared source delay: " +
      (finite(src.delay_seconds) && src.delay_seconds >= 0 ? src.delay_seconds + "s" : "unavailable")));
    if (futureSeen) head.appendChild(el("span", "lf-meta lf-warn", "Future-dated observation excluded."));
    if (mode === "STALE") head.appendChild(el("span", "lf-meta lf-warn", "Latest observation is older than the exchange-age budget."));
    head.appendChild(el("span", "lf-meta", (doc && doc.generated_at) ? "sampled at " + doc.generated_at : ""));
    root.appendChild(head);
  }

  function renderDisabled(root) {
    headRow(root, null);
    var msg = el("p", "lf-line");
    msg.textContent = "Live source DISABLED (DEC-064): informational/delayed use only until a licensed " +
      "provider is admitted. End-of-day discovery, cards, and plans are unaffected. This optional panel adds information; it does not remove names or plans.";
    root.appendChild(msg);
  }

  function healthTable(root, doc) {
    var analytics = isObject(doc.analytics) ? doc.analytics : {};
    var health = isObject(analytics.health) ? analytics.health : {};
    var rows = Array.isArray(health.rows) ? health.rows.filter(isObject) : [];
    if (!rows.length) return;
    var t = el("table", "lf-table");
    var thead = el("thead"), tr = el("tr");
    ["Symbol", "Sampled state", "Distance from trigger (%)", "Distance in daily range units (ADR)", "Price rising?", "Exchange time"].forEach(function (h) {
      tr.appendChild(el("th", null, h));
    });
    thead.appendChild(tr);
    t.appendChild(thead);
    var tb = el("tbody");
    rows.forEach(function (r) {
      var row = el("tr");
      row.appendChild(el("td", "lf-sym", shown(r.symbol)));
      row.appendChild(el("td", null, shown(r.state)));
      row.appendChild(el("td", "lf-num", r.distance_pct != null ? (r.distance_pct > 0 ? "+" : "") + r.distance_pct + "%" : "—"));
      row.appendChild(el("td", "lf-num", r.adr_units != null && r.adr_units !== "unavailable" ? r.adr_units : "—"));
      row.appendChild(el("td", null, r.strengthening === true ? "yes" : r.strengthening === false ? "no" : "—"));
      row.appendChild(el("td", "lf-num", r.exchange_ts || "—"));
      tb.appendChild(row);
    });
    t.appendChild(tb);
    root.appendChild(t);
    root.appendChild(el("p", "lf-line", "Daily range units compare the sampled distance with the supplied average daily range (ADR)."));
  }

  function renderPayload(root, doc) {
    headRow(root, doc);
    var source = isObject(doc.source) ? doc.source : null;
    if (!source) {
      root.appendChild(el("p", "lf-line lf-warn",
        "Source status unavailable. This panel cannot confirm provider, timing or permission; operational alerts remain disabled."));
    } else if (source.admissibility !== "licensed") {
      root.appendChild(el("p", "lf-line lf-warn",
        "Source use restricted (DEC-064): research/replay rendering. Not valid for operational entry/exit alerts."));
    }
    healthTable(root, doc);
    var a = isObject(doc.analytics) ? doc.analytics : {};
    if (isObject(a.volume) && a.volume.state === "ok" && finite(a.volume.increment)
        && finite(a.volume.window_seconds) && a.volume.window_seconds > 0) {
      root.appendChild(el("p", "lf-line",
        "volume pulse: +" + a.volume.increment + " " + shown(a.volume.volume_unit) + " over " + a.volume.window_seconds + "s" +
        (finite(a.volume.rate_per_min) ? " (~" + a.volume.rate_per_min + " " + shown(a.volume.volume_unit) + " per minute sampled)" : "") +
        " · time-of-day rVol requires baselines — unavailable"));
    } else if (a.volume) {
      root.appendChild(el("p", "lf-line", "volume pulse unavailable: observation values or window are incomplete."));
    }
    if (isObject(a.giveback) && finite(a.giveback.giveback_pct)) {
      root.appendChild(el("p", "lf-line",
        "giveback since monitoring high: " + a.giveback.giveback_pct + "%" +
        (finite(a.giveback.daily_high_giveback) ? " · daily-high " + a.giveback.daily_high_giveback + "% (may include pre-monitoring)" : "")));
    } else if (a.giveback) {
      root.appendChild(el("p", "lf-line", "giveback unavailable: no valid observations in the admitted session."));
    }
    var det = el("details", "lf-details");
    var lfSummary = el("summary", null, "Review sampled observations");
    lfSummary.setAttribute("tabindex", "-1");
    det.appendChild(lfSummary);
    var body = el("div", "lf-details-body");
    if (isObject(a.lifecycle)) {
      var path = Array.isArray(a.lifecycle.path) ? a.lifecycle.path.join(" → ") : "unavailable";
      body.appendChild(el("p", "lf-line", "Observed states: " + path +
        ". Sampled observations do not establish the exact crossing time."));
      (Array.isArray(a.lifecycle.gaps) ? a.lifecycle.gaps : []).forEach(function (gap) {
        body.appendChild(el("p", "lf-line", "Sampled time gap: " + shown(gap.seconds) + " seconds between " +
          shown(gap.from) + " and " + shown(gap.to) + "."));
      });
    }
    if (isObject(a.peers)) {
      body.appendChild(el("p", "lf-line", "Peers: " + (finite(a.peers.covered) && finite(a.peers.cohort_size) ? a.peers.covered + "/" + a.peers.cohort_size + " covered" : "unavailable") +
        (finite(a.peers.mean_change) ? " · mean raw LTP change " + a.peers.mean_change + " " + shown(a.peers.change_unit) + " (not percent)" :
          " · change unavailable: " + shown(a.peers.change_reason)) +
        (a.peers.change_definition ? " · " + a.peers.change_definition : "") +
        " · shortlist breadth ≠ market breadth"));
    }
    if (isObject(a.alerts)) {
      body.appendChild(el("p", "lf-line", "Sampled alert review: n=" + shown(a.alerts.n) + " · failures " + shown(a.alerts.failures) +
        " · false-alert rate " + shown(a.alerts.false_alert_rate) + " · source delay " +
        (finite(a.alerts.source_delay_seconds) ? a.alerts.source_delay_seconds + "s" : "unavailable")));
      if (a.alerts.false_alert_state === "not_evaluated") {
        body.appendChild(el("p", "lf-line", "Call-rate review: Not evaluated. The recorded states do not define one alert per breakout."));
      }
      body.appendChild(el("p", "lf-line", "Prospective outcomes: " +
        (a.alerts.outcome_state === "evaluated" ? "Evaluated" : a.alerts.outcome_state === "partially_evaluated" ? "Partly evaluated" : "Not evaluated") +
        " · horizon " + shown(a.alerts.outcome_horizon_seconds) + " seconds · n=" + shown(a.alerts.outcome_n) +
        " · " + shown(a.alerts.outcome_reason || a.alerts.outcome_missingness)));
      body.appendChild(el("p", "lf-line", shown(a.alerts.disclaimer) === "unavailable" ? "" : a.alerts.disclaimer));
    }
    det.appendChild(body);
    root.appendChild(det);
    root.appendChild(el("p", "lf-foot",
      "sampled observations only — never continuous trading, fill or P&L claims; unknown values stay unavailable."));
  }

  function mount() {
    var root = document.getElementById("live-facet");
    if (!root) return;
    root.innerHTML = "";
    var doc = window.LIVE_SHORTLIST || null;
    if (isObject(doc)) renderPayload(root, doc); else renderDisabled(root);
    root.hidden = false;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }
  window.SatMapsLiveFacet = { mount: mount };
})();
