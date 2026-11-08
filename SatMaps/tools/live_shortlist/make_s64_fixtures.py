#!/usr/bin/env python3
"""S-64 fixture generator: builds labeled multi-name observation-store documents
(satmaps.live_shortlist.v1) for the Watchlist / FEED / Health fixtures, REUSING the
existing store code — tools/live_shortlist adapter.py (normalization / freeze /
monitored selection incl. the pins+positions-never-truncated cap rule) and states.py
(S-31 deterministic events). No new feed, no network.

Outputs tools/live_shortlist/fixtures/s64_fixture_docs.json:
  { generated_by, artifact, payload_session, now_iso, names, rows, levels,
    scenarios: [ {id, now_iso, doc, expect: {...}} ] }

The expectations are computed independently in Python:
  - distances: (last ltp − frozen trigger) / (atrp20 % of px) — the row's own ATR unit;
  - ages: timestamp subtraction against now_iso;
  - sort orders: rank (fresh 0 / stale 1 / gap 2 / paused 3 / other 4), then key
    (|distance| or age; missing -> Infinity), then symbol — the spec's ordering;
  - overflow: rows − cap, truncated = auto names beyond the cap (pins/positions never);
  - outbox mapping: the spec's state -> word / receipt rules (sent requires a receipt);
  - health: capabilities, rate limits, last good sample + clocks, gaps — from the doc.

Usage: py -3.14 tools/live_shortlist/make_s64_fixtures.py <artifact.html> <out.json>
Staging evidence only — never touches canonical files.
Attribution-ID: attr-satmaps-s64-watchlist-feed-health-20261005-sub01
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import adapter  # noqa: E402
import states  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
BS = chr(92)
OBS_SESSION = "2026-10-02"
FROZEN_SESSION = "2026-10-01"
NOW = "2026-10-02T10:47:30+05:30"
RECEIVED = NOW


def payload(path):
    text = open(path, encoding="utf-8").read()
    marker = text.find("const DATA = window.DATA = ")
    start = text.find("{", marker if marker >= 0 else text.find("window.DATA = "))
    depth = 0
    instr = False
    esc = False
    end = -1
    for i in range(start, len(text)):
        ch = text[i]
        if instr:
            if esc:
                esc = False
            elif ch == BS:
                esc = True
            elif ch == '"':
                instr = False
        else:
            if ch == '"':
                instr = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
    return json.loads(text[start:end])


def pick_rows(data, count=26):
    cols = data["rows"]["cols"]
    rows = [dict(zip(cols, r)) for r in data["rows"]["data"]]
    ok = [r for r in rows
          if isinstance(r.get("planPivot"), (int, float)) and isinstance(r.get("planStop"), (int, float))
          and r["planStop"] < r["planPivot"] and isinstance(r.get("atrp20"), (int, float))
          and isinstance(r.get("px"), (int, float)) and r["px"] > 0
          and r.get("series") in adapter.ALLOWED_SERIES]
    ok.sort(key=lambda r: r["s"])
    if len(ok) < count:
        raise SystemExit("payload carries only %d usable rows; need %d" % (len(ok), count))
    return ok[:count]


def mk_obs(symbol, series, rows, universe):
    out = []
    for raw in rows:
        row = dict(raw)
        row.setdefault("symbol", symbol)
        row.setdefault("series", series)
        ts0 = row.get("exchange_ts")
        received = RECEIVED
        if isinstance(ts0, str) and "+05:30" in ts0:
            base = dt.datetime.fromisoformat(ts0)
            received = (base + dt.timedelta(seconds=20)).isoformat(timespec="seconds")
            row.setdefault("cache_updated_at", (base + dt.timedelta(seconds=46)).isoformat(timespec="seconds"))
        out.append(adapter.normalize_observation(row, provider="fixture-replay",
                                                 received_at=received, session=OBS_SESSION,
                                                 universe=universe))
    return out


def ts(hhmm, sec=0):
    return "2026-10-02T%s:%02d+05:30" % (hhmm, sec)


def clock_of(hhmm_minutes):
    hh, mm = divmod(hhmm_minutes, 60)
    return "%02d:%02d" % (hh, mm)


def stream(ltps, start_min):
    """slot index -> (hh:mm, ltp); None ltp = missing slot (no observation emitted)."""
    rows = []
    for slot, ltp in enumerate(ltps):
        if ltp is None:
            continue
        total = start_min + slot
        rows.append({"ltp": ltp, "exchange_ts": ts(clock_of(total)),
                     "day_open": ltp, "day_high": ltp + 0.4, "day_low": ltp - 0.4,
                     "cum_volume": 100000 + slot * 1000, "value_unit": "INR",
                     "volume_unit": "shares", "price_unit": "INR"})
    return rows


def slot_gap_expect(obs_list, floor=60):
    stamps = sorted(dt.datetime.fromisoformat(o["exchange_ts"]).timestamp() for o in obs_list)
    if not stamps:
        return {"total": 0, "filled": 0, "missing": 0, "longest": 0, "from": None, "to": None}
    first, last = stamps[0], stamps[-1]
    total = int(round((last - first) / floor)) + 1
    cells = []
    for i in range(total):
        start, end = first + i * floor, first + (i + 1) * floor
        cells.append(any(start - 1 <= s < end for s in stamps))
    filled = sum(1 for c in cells if c)
    best = run = 0
    best_start = best_end = None
    for i, c in enumerate(cells):
        run = 0 if c else run + 1
        if run > best:
            best, best_start, best_end = run, i - run + 1, i
    fmt = lambda ms: dt.datetime.fromtimestamp(ms, tz=dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%H:%M")
    return {"total": total, "filled": filled, "missing": total - filled, "longest": best,
            "from": fmt(first + best_start * floor) if best_start is not None else None,
            "to": fmt(first + best_end * floor) if best_end is not None else None}


def eval_state(symbol, frozen_rec, obs):
    try:
        return states.evaluate([dict(o, symbol=symbol) for o in obs], frozen_rec,
                               observation_session=OBS_SESSION, session_status="open",
                               max_age_seconds=86400, replay_clock=RECEIVED).get("state")
    except Exception as exc:  # recorded, never invented
        return "eval-error: %s" % exc


def doc_for(metas, obs, *, monitored, transport="local-bridge", admissibility="research_only",
            delay=900, status=None, error=None, session_status="open", outbox=None,
            generated_at=RECEIVED):
    eod_rows = [{"symbol": m["symbol"], "series": m["series"], "setup_id": "TREND",
                 "setup_version": "v1", "plan_version": "v1", "trigger": m["trigger"],
                 "invalidation": m["invalidation"]} for m in metas]
    cfg = adapter.load_config()
    cfg["source"] = {"provider": "fixture-replay", "transport": transport, "delay_seconds": delay,
                     "admissibility": admissibility, "session": OBS_SESSION,
                     "provenance": {"label": "s64-fixture", "token": "REDACT-ME"}}
    if status:
        cfg["source"]["status"] = status
    if error:
        cfg["source"]["error"] = error
    if session_status:
        cfg["source"]["session_status"] = session_status
    cfg["monitored"] = monitored
    doc = adapter.build_document(cfg, obs, eod_rows, generated_at=generated_at)
    doc["frozen"] = adapter.freeze_shortlist(eod_rows, source_session=FROZEN_SESSION)
    if status:
        doc["source"]["status"] = status
    if error:
        doc["source"]["error"] = error
    if session_status:
        doc["source"]["session_status"] = session_status
    if outbox is not None:
        doc["outbox"] = outbox
    return doc


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    artifact, out_path = sys.argv[1], sys.argv[2]
    data = payload(artifact)
    rows = pick_rows(data, 26)
    meta = {}
    for r in rows:
        sym = r["s"]
        atr = float(r["atrp20"]) / 100.0 * float(r["px"])
        meta[sym] = {
            "symbol": sym, "series": r.get("series") or "EQ",
            "trigger": float(r["planPivot"]), "stop": float(r["planStop"]),
            "px": float(r["px"]), "atrp20": float(r["atrp20"]), "adr20": r.get("adr20"),
            "atr": atr, "dstop": (float(r["planStop"]) - float(r["planPivot"])) / atr,
        }
    syms = [r["s"] for r in rows]
    pin, posn = syms[0], syms[1]
    auto_all = syms[2:26]            # 24 auto names, cap 20 -> 4 truncated
    rendered_auto = auto_all[:20]
    truncated = auto_all[20:]
    universe = {(m["symbol"], m["series"]) for m in meta.values()}

    def below(sym, k):
        m = meta[sym]
        return round(m["trigger"] - k * m["atr"], 2)

    def above(sym, k):
        m = meta[sym]
        return round(m["trigger"] + k * m["atr"], 2)

    def sfrac(sym, f):
        """Cap a below-trigger fraction so the whole stream stays above the frozen stop."""
        cap = max(0.04, 0.7 * abs(meta[sym]["dstop"]) - 0.05)
        return min(f, cap)

    def base_ltps(sym, last_frac, n=24):
        f = last_frac
        vals = [below(sym, f + 0.05 - 0.02 * (i % 4)) for i in range(n - 1)]
        vals.append(below(sym, f))
        return vals

    # roles for the rendered auto names
    roles = {}
    roles[pin] = "fresh"
    roles[posn] = "first-above"
    special = ["break", "invalidation", "stale", "gap", "waiting", "no-frozen", "inspect", "unitless"]
    for i, role in enumerate(special):
        roles[rendered_auto[i]] = role
    fresh_auto = rendered_auto[8:20]
    for i, s in enumerate(fresh_auto):
        roles[s] = "fresh"

    # ── observations per role (all times at 1-minute slots; now = 10:47:30) ──
    obs_by_sym = {}
    last_clock = {}

    def put(sym, obs_rows, last_min):
        obs_by_sym[sym] = mk_obs(sym, meta[sym]["series"], obs_rows, universe)
        last_clock[sym] = last_min

    put(pin, stream(base_ltps(pin, sfrac(pin, 0.42)), 10 * 60 + 23), 10 * 60 + 46)
    fa = [0.10, 0.20, 0.28, 0.16, 0.08, 0.22, 0.30, 0.18]
    put(posn, stream([above(posn, k) for k in fa], 10 * 60 + 39), 10 * 60 + 46)
    brk_sym = rendered_auto[0]
    brk = [below(brk_sym, f * abs(meta[brk_sym]["dstop"])) for f in (0.55, 0.35, 0.15)] + \
          [above(brk_sym, k) for k in (0.10, 0.25, 0.15, 0.30, 0.20)]
    put(brk_sym, stream(brk, 10 * 60 + 39), 10 * 60 + 46)
    inv_sym = rendered_auto[1]
    dfr = [0.30, 0.45, 0.60, 0.75, 0.90, 1.00, 1.10, 1.20]
    put(inv_sym, stream([below(inv_sym, f * abs(meta[inv_sym]["dstop"])) for f in dfr],
                        10 * 60 + 39), 10 * 60 + 46)
    stale_sym = rendered_auto[2]
    put(stale_sym, stream(base_ltps(stale_sym, sfrac(stale_sym, 0.38)), 10 * 60 + 15), 10 * 60 + 38)
    gap_sym = rendered_auto[3]
    gl = base_ltps(gap_sym, sfrac(gap_sym, 0.40))
    gl[6] = gl[7] = gl[8] = None
    put(gap_sym, stream(gl, 10 * 60 + 23), 10 * 60 + 46)
    # waiting (rendered_auto[4]) / no-frozen (rendered_auto[5]) / inspect (rendered_auto[6]): no obs
    unitless = rendered_auto[7]
    put(unitless, stream(base_ltps(unitless, sfrac(unitless, 0.35)), 10 * 60 + 23), 10 * 60 + 45)
    for i, s in enumerate(fresh_auto):
        last_min = (10 * 60 + 46) if i % 2 == 0 else (10 * 60 + 45)
        put(s, stream(base_ltps(s, sfrac(s, 0.10 + 0.04 * i)), last_min - 23), last_min)

    # ── eod metas: everyone except no-frozen; inspect carries None levels ──
    no_frozen = rendered_auto[5]
    inspect_sym = rendered_auto[6]
    eod_metas = []
    for s in syms:
        if s == no_frozen:
            continue
        if s == inspect_sym:
            eod_metas.append({"symbol": s, "series": meta[s]["series"], "trigger": None, "invalidation": None})
        else:
            eod_metas.append({"symbol": s, "series": meta[s]["series"],
                              "trigger": meta[s]["trigger"], "invalidation": meta[s]["stop"]})

    # ── the watchlist scenario doc ──
    obs_all = []
    for s in syms:
        obs_all.extend(obs_by_sym.get(s, []))
    monitored = {"pins": [pin], "positions": [posn], "auto": auto_all, "cap": 20}
    doc = doc_for(eod_metas, obs_all, monitored=monitored)

    # ── independent expectations (Python) ──
    now_ts = dt.datetime.fromisoformat(NOW)
    STAMP = {"fresh": ("Below level", "below"), "first-above": ("First seen above", "above"),
             "break": ("Observed break", "brk"), "invalidation": ("Below invalidation", "inv"),
             "stale": ("Stale", "stale"), "gap": ("Gap in samples", "gap"),
             "waiting": ("No sample yet", "none"), "no-frozen": ("No frozen plan", "none"),
             "inspect": ("Inspect only", "none"), "unitless": ("Below level", "below")}
    RANK = {"below": 0, "above": 0, "brk": 0, "inv": 0, "stale": 1, "gap": 2, "none": 4}

    rendered = [pin, posn] + rendered_auto
    states_exp, stamps_exp, ranks_exp, dists_exp, ages_exp, classes_exp = {}, {}, {}, {}, {}, {}
    python_states = {}
    for s in rendered:
        role = roles[s]
        states_exp[s] = "fresh" if role == "unitless" else role
        stamps_exp[s] = list(STAMP[role])
        classes_exp[s] = "fresh" if role in ("fresh", "first-above", "break", "invalidation", "unitless") \
            else ("stale" if role == "stale" else ("gap" if role == "gap" else "other"))
        ranks_exp[s] = RANK[STAMP[role][1]]
        m = meta[s]
        lst = obs_by_sym.get(s, [])
        if lst and role != "unitless":
            ltp = lst[-1]["ltp"]
            dists_exp[s] = (ltp - m["trigger"]) / (m["atrp20"] / 100.0 * m["px"])
        else:
            dists_exp[s] = None
        if lst:
            last = dt.datetime.fromisoformat(lst[-1]["exchange_ts"])
            ages_exp[s] = (now_ts - last).total_seconds()
        else:
            ages_exp[s] = None
        fr = next((f for f in doc["frozen"] if f["symbol"] == s), None)
        if lst and fr:
            python_states[s] = eval_state(s, fr, lst)

    # module-state semantics: these two rows carry NO samples, so the underlying state
    # is "waiting"; the designed words live in their stamps (No frozen plan / Inspect only)
    states_exp[no_frozen] = "waiting"
    states_exp[inspect_sym] = "waiting"

    def sort_order(mode, paused_sym=None):
        def key(s):
            r = 3 if s == paused_sym else ranks_exp[s]
            if mode == "age":
                k = ages_exp[s] if ages_exp[s] is not None else float("inf")
            else:
                if s == unitless:
                    k = float("inf")  # no usable unit -> no distance on the row
                else:
                    k = abs(dists_exp[s]) if dists_exp[s] is not None else float("inf")
            return (r, k, s)
        return sorted(rendered, key=key)

    counts = {"total": len(rendered), "fresh": 0, "stale": 0, "gap": 0, "paused": 0, "other": 0}
    for s in rendered:
        counts[classes_exp[s]] += 1
    trunc_names = [s for s in auto_all[20:]]
    overflow = {"cap": 20, "rows": len(rendered), "beyondCap": max(0, len(rendered) - 20),
                "pins": 1, "positions": 1, "autoKept": 20,
                "truncatedCount": len(trunc_names), "truncatedNames": trunc_names}
    feed = {"chip_word": "DELAYED", "chip_detail": "fixture-replay (not admitted) · 15 min",
            "status": ("no fresh rows" if counts["fresh"] == 0 else
                       "%d of %d fresh" % (counts["fresh"], counts["total"]))}
    expect_watchlist = {
        "states": states_exp, "stamps": stamps_exp, "ranks": ranks_exp,
        "distances": dists_exp, "ages": ages_exp, "classes": classes_exp,
        "counts": counts, "sort_proximity": sort_order("proximity"), "sort_age": sort_order("age"),
        "pause": {"sym": rendered_auto[0],
                  "order_after_proximity": sort_order("proximity", rendered_auto[0]),
                  "order_after_age": sort_order("age", rendered_auto[0])},
        "overflow": overflow, "feed": feed, "python_states": python_states,
        "unitless": unitless, "pin": pin, "position": posn,
        "noFrozen": no_frozen, "inspect": inspect_sym, "waiting": rendered_auto[4],
        "truncated": trunc_names, "roles": roles,
    }
    scenarios = [{"id": "watchlist", "now_iso": NOW, "doc": doc, "expect": expect_watchlist}]

    # ── the health scenario doc ──
    h_obs = []
    h_meta_syms = [pin, posn, rendered_auto[0], rendered_auto[1], rendered_auto[2], rendered_auto[3]]
    h_put = {}

    def hstream(sym, ltps, start_min):
        return mk_obs(sym, meta[sym]["series"], stream(ltps, start_min), universe)

    h_put[pin] = (hstream(pin, base_ltps(pin, sfrac(pin, 0.42)), 10 * 60 + 23), 10 * 60 + 46)
    h_put[posn] = (hstream(posn, [above(posn, k) for k in fa], 10 * 60 + 36), 10 * 60 + 43)
    gap2 = base_ltps(rendered_auto[0], sfrac(rendered_auto[0], 0.40))
    gap2[6] = gap2[7] = gap2[8] = None
    h_put[rendered_auto[0]] = (hstream(rendered_auto[0], gap2, 10 * 60 + 22), 10 * 60 + 45)
    h_put[rendered_auto[2]] = (hstream(rendered_auto[2], base_ltps(rendered_auto[2], sfrac(rendered_auto[2], 0.30)), 10 * 60 + 21), 10 * 60 + 44)
    for s, (o, _) in h_put.items():
        h_obs.extend(o)
    h_monitored = {"pins": [pin], "positions": [posn],
                   "auto": [rendered_auto[0], rendered_auto[1], rendered_auto[2], rendered_auto[3]], "cap": 20}
    outbox = {"state": "dry_run", "rows": [
        {"event_id": "EVT-A01", "state": "dry_run", "destination": "telegram:ops-redacted-0001", "receipt": None},
        {"event_id": "EVT-A02", "state": "blocked", "reason": "delivery disabled — no admitted provider",
         "destination": "telegram:ops-redacted-0002"},
        {"event_id": "EVT-A03", "state": "sent", "receipt": "RCPT-2026-10-02-0007",
         "destination": "telegram:ops-redacted-0003"},
        {"event_id": "EVT-A04", "state": "sent", "destination": "telegram:ops-redacted-0004"},
        {"event_id": "EVT-A05", "state": "failed", "reason": "provider 502",
         "destination": "telegram:ops-redacted-0005"},
        {"event_id": "EVT-A06", "state": "timeout", "reason": "no ack within 10 s",
         "destination": "telegram:ops-redacted-0006"},
    ]}
    h_doc = doc_for([{"symbol": s, "series": meta[s]["series"], "trigger": meta[s]["trigger"],
                      "invalidation": meta[s]["stop"]} for s in h_meta_syms],
                    h_obs, monitored=h_monitored, outbox=outbox)

    # independent health expectations
    all_obs = sorted([o for o in h_obs], key=lambda o: o["exchange_ts"])
    last_good = all_obs[-1]
    last_good_sym = last_good["symbol"]
    gaps = {"withSamples": 0, "withGap": [], "noSample": [], "longest": None}
    for s in h_meta_syms:
        lst = [o for o in h_obs if o["symbol"] == s]
        if not lst:
            gaps["noSample"].append(s)
            continue
        gaps["withSamples"] += 1
        sg = slot_gap_expect(lst)
        if sg["missing"] > 0:
            gaps["withGap"].append({"symbol": s, "missing": sg["missing"], "total": sg["total"],
                                    "longest": sg["longest"], "from": sg["from"], "to": sg["to"]})
            if sg["longest"] and (gaps["longest"] is None or sg["longest"] > gaps["longest"]["count"]):
                gaps["longest"] = {"symbol": s, "count": sg["longest"], "from": sg["from"], "to": sg["to"]}
    ex_ts = dt.datetime.fromisoformat(last_good["exchange_ts"])
    rc_ts = dt.datetime.fromisoformat(last_good["received_at"])
    cc_ts = dt.datetime.fromisoformat(last_good["cached_at"] if "cached_at" in last_good else last_good["cache_updated_at"])
    outbox_exp = [
        ["Dry-run", "no receipt — not sent"],
        ["Blocked", "not sent — delivery disabled — no admitted provider"],
        ["Sent", "receipt RCPT-2026-10-02-0007"],
        ["Unconfirmed", "no receipt recorded — not claimed as sent"],
        ["Failed", "provider 502"],
        ["Unconfirmed", "no receipt — no ack within 10 s"],
    ]
    expect_health = {
        "capabilities": [
            ["Provider", "fixture-replay", None], ["Transport", "local-bridge", None],
            ["Declared delay", "15 min", None],
            ["Admission", "research only — not admitted for operational alerts", None],
            ["Quotes", "delayed last traded price with the exchange timestamp", True],
            ["Series identity", "exact symbol + series match; unverified quotes are rejected", True],
            ["Intraday candles", "not provided", False], ["Order-flow depth", "not provided", False],
        ],
        "rateLimits": {"floor": 60, "backoff": "exponential", "cap": 900, "budget": 180, "measured": False},
        "lastGood": {"symbol": last_good_sym, "ltp": last_good["ltp"],
                     "clock": ex_ts.strftime("%H:%M")},
        "clocks": {"exchange": ex_ts.strftime("%H:%M:%S"), "received": rc_ts.strftime("%H:%M:%S"),
                   "cached": cc_ts.strftime("%H:%M:%S"), "recvOff": 20, "cacheOff": 46,
                   "ageSeconds": (now_ts - ex_ts).total_seconds(), "budget": 180, "stale": False},
        "gaps": gaps,
        "outbox": outbox_exp,
        "outboxState": "dry_run",
        "redaction": ["telegram:ops-redacted-0001", "telegram:ops-redacted-0003"],
    }
    scenarios.append({"id": "health", "now_iso": NOW, "doc": h_doc, "expect": expect_health})

    # ── health error scenario: same doc + explicit source error ──
    h_err_doc = doc_for([{"symbol": s, "series": meta[s]["series"], "trigger": meta[s]["trigger"],
                          "invalidation": meta[s]["stop"]} for s in h_meta_syms],
                        h_obs, monitored=h_monitored, outbox=outbox, status="error",
                        error={"code": "ERR_RATE_LIMITED", "retry_in_seconds": 40})
    expect_err = dict(expect_health)
    expect_err["capabilities"] = expect_health["capabilities"] + [["Last source error", "ERR_RATE_LIMITED · retry in 40 s", False]]
    expect_err["chip"] = {"word": "DELAYED", "detail": "fixture-replay · error", "kind": "err"}
    scenarios.append({"id": "health-error", "now_iso": NOW, "doc": h_err_doc, "expect": expect_err})

    # ── disabled scenario (no store at all) ──
    scenarios.append({"id": "disabled", "now_iso": NOW, "doc": None, "expect": {
        "watchlist": {"chip_word": "OFF", "chip_detail": "monitor disabled"},
        "feed": {"state": "off", "chip_word": "OFF", "chip_detail": "monitor off", "status": "monitor off"},
        "health": {"chip_word": "OFF", "chip_detail": "monitor disabled"},
    }})

    # ── rows map for rowFor() in the DOM fixtures ──
    rows_out = {}
    for s, m in meta.items():
        r = next(r for r in rows if r["s"] == s)
        rows_out[s] = {"s": s, "px": m["px"], "atrp20": m["atrp20"], "adr20": m["adr20"],
                       "setups": r.get("setups"), "planFamily": r.get("planFamily")}
    rows_out[unitless]["atrp20"] = None
    rows_out[unitless]["adr20"] = None

    out = {
        "generated_by": "tools/live_shortlist/make_s64_fixtures.py",
        "artifact": os.path.basename(artifact),
        "payload_session": data.get("session"),
        "now_iso": NOW,
        "names": {"pin": pin, "position": posn, "auto": auto_all, "renderedAuto": rendered_auto,
                  "truncated": truncated, "roles": roles},
        "levels": {s: {"trigger": meta[s]["trigger"], "stop": meta[s]["stop"], "atrRupees": meta[s]["atr"]}
                   for s in syms},
        "rows": rows_out,
        "scenarios": scenarios,
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", out_path, "| names", len(syms), "| scenarios", len(scenarios))
    print(" pin", pin, "| position", posn, "| truncated", truncated)
    print(" counts", counts, "| overflow", overflow["truncatedCount"], "truncated")
    print(" sort_proximity", expect_watchlist["sort_proximity"])
    print(" sort_age", expect_watchlist["sort_age"])
    print(" pause after:", expect_watchlist["pause"]["order_after_proximity"])
    print(" health lastGood", expect_health["lastGood"], "| gaps", gaps)
    for s, st in python_states.items():
        print("  python", s, roles[s], "->", st)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
