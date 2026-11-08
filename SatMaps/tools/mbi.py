"""tools/mbi.py — the market-health block, Desk V2 §4.1-§4.2, §4.4 (handoff Step 2).

EXTRACTED 2026-09-26 out of build_theme_matrix.py. Reason: tools/test_mbi.py and
tools/test_mode_parity.py import the engine, and importing the 9,000-line builder
to reach it costs a full module exec per test. One implementation, two consumers.

Everything below is the code that was measured and verified 30/30 by test_mbi.py
at extraction time; it is moved verbatim except for the two additions below.
"""
from __future__ import annotations

# ══════════════════════════════════════════════════════════════════════════
# Assumption (Desk V2 §4.1, marked as a fill-in by the spec author): the ratio10,
# ratio200 and NH-vs-NL thresholds are theirs, not measured. They live in ONE
# constants block so they can be changed in one place, and every fixture in
# tools/test_mbi.py states which side of each bound it is testing.
MBI_THRESHOLDS = {
    # ratio = above/below x 100
    "r10_green_above": 75.0,   # strictly greater
    "r10_red_below": 50.0,     # strictly less
    "r20_green_above": 75.0,
    "r20_red_below": 50.0,
    "r50_green_at_or_above": 85.0,
    "r50_red_below": 60.0,
    "r200_green_at_or_above": 85.0,
    "r200_red_below": 60.0,
    # new highs vs new lows
    "nhnl_green_ratio": 2.0,   # NH >= 2 x NL
    # r45 = up45/down45 x 100
    "r45_orange_above": 400.0, # strictly greater -> ORANGE, counts +1
    "r45_white_from": 200.0,   # 200-400 white
    "r45_red_below": 50.0,     # strictly less
    "green_at_or_above_sum": 3,
    "red_at_or_below_sum": -3,
    "warning_red_columns": 3,
    "movers_threshold_pct": 4.5,  # 4.5, NOT 4 (Desk V2 §4.2)
}


def _ratio_colour(value, green_bound, red_bound, green_inclusive):
    """One ratio column's colour + score. The two bounds use DIFFERENT inclusivity
    (r10/r20 are > 75 and < 50; r50/r200 are >= 85 and < 60) so the rule is explicit
    rather than assumed, and a fixture pins each side."""
    if value is None:
        return "WHITE", 0
    if green_inclusive:
        if value >= green_bound:
            return "GREEN", 1
    elif value > green_bound:
        return "GREEN", 1
    if value < red_bound:
        return "RED", -1
    return "WHITE", 0


def mbi_columns(s: dict) -> dict:
    """The six MBI columns for one session, with scores, colours and reasons.

    `s` is one session's counts: above10/below10, above20/below20, above50/below50,
    above200/below200, up45, down45, newHighs52w, newLows52w.

    A ZERO DENOMINATOR is null with a stated reason and scores 0 — it is never a
    fabricated 0% ratio and never a silent drop (Desk V2: nothing "not computed")."""
    T = MBI_THRESHOLDS
    out = {}
    pairs = (("r10", "above10", "below10", "r10_green_above", "r10_red_below", False),
             ("r20", "above20", "below20", "r20_green_above", "r20_red_below", False),
             ("r50", "above50", "below50", "r50_green_at_or_above", "r50_red_below", True),
             ("r200", "above200", "below200", "r200_green_at_or_above", "r200_red_below", True))
    for key, up_k, dn_k, gk, rk, inclusive in pairs:
        up, dn = s.get(up_k), s.get(dn_k)
        if not isinstance(up, (int, float)) or not isinstance(dn, (int, float)) or dn <= 0:
            out[key] = 0
            out[key + "Value"] = None
            out[key + "Reason"] = f"no stocks below the average ({dn_k} = {dn})"
            out[key + "Colour"] = "WHITE"
            continue
        val = round(float(up) / float(dn) * 100.0, 2)
        colour, score = _ratio_colour(val, T[gk], T[rk], inclusive)
        out[key] = score
        out[key + "Value"] = val
        out[key + "Colour"] = colour
    # new highs vs new lows
    # Owner-gate defect 3 (2026-09-27): the GREEN/RED/WHITE branches below never
    # set `nhnlValue` (only the "no lows" branch did, and only to None) — so the
    # UI's NH-vs-NL cell showed a bare "—" on every session regardless of its
    # colour (confirmed against the owner's screenshot: RED with "—" for a day
    # that scored -1 here). Fixed: every branch now sets `nhnlValue` (nh - nl,
    # matching the OTHER five columns' one-number-per-cell shape) plus the raw
    # `nhnlNh`/`nhnlNl` counts a caller can show instead ("95 / 83") — nothing
    # here changes the score/colour rule itself.
    nh, nl = s.get("newHighs52w"), s.get("newLows52w")
    if not isinstance(nh, (int, float)) or not isinstance(nl, (int, float)):
        out["nhnl"] = 0
        out["nhnlValue"] = None
        out["nhnlReason"] = "52-week high/low counts not reported by the payload"
        out["nhnlColour"] = "WHITE"
    elif nl <= 0:
        out["nhnl"] = 1 if nh > 0 else 0
        out["nhnlValue"] = None
        out["nhnlNh"], out["nhnlNl"] = nh, nl
        out["nhnlReason"] = f"no 52-week lows in the session ({nl}); {nh} new highs"
        out["nhnlColour"] = "GREEN" if out["nhnl"] == 1 else "WHITE"
    elif nh >= T["nhnl_green_ratio"] * nl:
        out["nhnl"] = 1
        out["nhnlValue"] = nh - nl
        out["nhnlNh"], out["nhnlNl"] = nh, nl
        out["nhnlColour"] = "GREEN"
    elif nl > nh:
        out["nhnl"] = -1
        out["nhnlValue"] = nh - nl
        out["nhnlNh"], out["nhnlNl"] = nh, nl
        out["nhnlColour"] = "RED"
    else:
        out["nhnl"] = 0
        out["nhnlValue"] = nh - nl
        out["nhnlNh"], out["nhnlNl"] = nh, nl
        out["nhnlColour"] = "WHITE"
    # r45 — the +4.5% / -4.5% mover ratio
    u, d = s.get("up45"), s.get("down45")
    if not isinstance(u, (int, float)) or not isinstance(d, (int, float)) or d <= 0:
        out["r45"] = 0
        out["r45Value"] = None
        out["r45Reason"] = f"no 45% movers down (down45 = {d})"
        out["r45Colour"] = "WHITE"
    else:
        val = round(float(u) / float(d) * 100.0, 2)
        out["r45Value"] = val
        if val > T["r45_orange_above"]:
            out["r45"], out["r45Colour"] = 1, "ORANGE"   # ORANGE COUNTS +1
        elif val < T["r45_red_below"]:
            out["r45"], out["r45Colour"] = -1, "RED"
        else:
            out["r45"], out["r45Colour"] = 0, "WHITE"
    return out


def mbi_day(s: dict, prev_colour=None, prev_score=0) -> dict:
    """One MBI day: the six columns, the score, the day colour, the warning and the flip.

    sum >= +3 GREEN, <= -3 RED, otherwise the previous day's colour CARRIES and is
    marked carried. warning = three or more red columns. flip = the day colour changed
    against the previous day (absent on the first day)."""
    T = MBI_THRESHOLDS
    cols = mbi_columns(s)
    six = {k: cols.get(k, 0) for k in ("r10", "r20", "r50", "r200", "nhnl", "r45")}
    score = sum(six.values())
    n_red = sum(1 for v in six.values() if v == -1)
    if score >= T["green_at_or_above_sum"]:
        colour, carried = "GREEN", False
    elif score <= T["red_at_or_below_sum"]:
        colour, carried = "RED", False
    else:
        colour, carried = (prev_colour or "WHITE"), True
    day = {
        # nhnlNh/nhnlNl ride along so the table can show "95 / 83" (display only).
        "cols": {**{k: cols.get(k + "Value") for k in six},
                 "nhnlNh": cols.get("nhnlNh"), "nhnlNl": cols.get("nhnlNl")},
        "colours": {k: cols.get(k + "Colour") for k in six},
        "scores": six,
        "reasons": {k: cols.get(k + "Reason") for k in six if cols.get(k + "Reason")},
        "score": score,
        "dayColour": colour,
        "carried": carried,
        "warning": n_red >= T["warning_red_columns"],
        "redColumns": n_red,
    }
    day["flip"] = bool(prev_colour) and colour != prev_colour
    return day


def compute_mbi(days: list[dict]) -> dict:
    """Roll MBI over a list of per-session dicts (newest LAST), returning the last
    60 days with the carry/flip chain resolved in order. `days` must already contain
    the eight counts plus up45/down45/newHighs52w/newLows52w per session."""
    out = []
    prev_colour, prev_score = None, 0
    for rec in days:
        d = mbi_day(rec, prev_colour=prev_colour, prev_score=prev_score)
        d["date"] = rec.get("date")
        out.append(d)
        prev_colour, prev_score = d["dayColour"], d["score"]
    return out[-60:]


_FIXED_SENTENCES = {
    "GREEN|BULL": "Broad participation and rising price. Trend names are working; size normally.",
    "GREEN|CHOP": "Broad participation but choppy tape. Trend names work with wider stops and less size.",
    "GREEN|BEAR": "Broad participation inside a bear tape. Treat rallies as distribution until proven otherwise.",
    "RED|BULL": "Narrow participation in an uptrend. Only the strongest names hold; be selective.",
    "RED|CHOP": "Narrow participation and chop. There is no edge in the middle of the range — stand aside.",
    "RED|BEAR": "Narrow participation in a falling market. Most names are falling; protect capital.",
    "WHITE|BULL": "Mixed internals in an uptrend. The index is up on few names — size down.",
    "WHITE|CHOP": "Mixed internals and chop. No measurable edge tonight; wait for a clean day.",
    "WHITE|BEAR": "Mixed internals in a falling market. Expect continuation of the weak names.",
}


def t2_sentence(day_colour, regime, words=True):
    """Desk V2 §4.4: the ONE fixed sentence for day colour x regime.

    The table is the spec's. A missing key returns a sentence that STATES the miss
    — it never falls back to another cell's sentence, because that would show a
    confident read the data does not support."""
    key = f"{day_colour or 'WHITE'}|{regime or 'CHOP'}"
    s = _FIXED_SENTENCES.get(key)
    if s is None:
        return (f"No fixed sentence for day {day_colour or '—'} in {regime or '—'}: "
                "no matching row in Desk V2 §4.4.")
    return s


def describe_mbi_day(day):
    """The one-line human description of an MBI day, for the drawer and the empty
    state. `day` may be None, which states the reason rather than returning ''."""
    if not day:
        return "Market health is not computed in this build (no MBI days in the payload)."
    bits = []
    for k, label in (("r10", "10-day"), ("r20", "20-day"), ("r50", "50-day"),
                     ("r200", "200-day"), ("nhnl", "52-week"), ("r45", "movers")):
        c = (day.get("colours") or {}).get(k)
        if c and c != "WHITE":
            bits.append(f"{label} {c.lower()}")
    if not bits:
        bits.append("every column neutral")
    tail = " (carried)" if day.get("carried") else ""
    warn = " · warning" if day.get("warning") else ""
    return f"market health {day.get('dayColour', '?')}{tail}: " + ", ".join(bits) + warn


def to_js() -> str:
    """The same sentence table, for the browser. Emitted as JSON so the Python and
    the JavaScript read ONE literal. The T2 sentence table is deliberately the
    only part exported: the rest of the engine runs at BUILD time (the browser never
    recomputes market health from prices, so a client cannot disagree with the
    payload)."""
    import json as _json
    tbl = _json.dumps(_FIXED_SENTENCES, ensure_ascii=False, sort_keys=True)
    return (
        "window.MBI = (function () {\n"
        f"  var T = {tbl};\n"
        "  return {\n"
        "    _FIXED_SENTENCES: T,\n"
        "    // `words` is accepted and ignored: the fixed sentence is the SAME text in\n"
        "    // both modes (Desk V2 §4.4 gives one sentence, not a per-mode pair). Wording\n"
        "    // differences live in the P rows, which tools/test_mode_parity.py proves.\n"
        "    t2_sentence: function (dayColour, regime, words) {\n"
        "      var key = (dayColour || 'WHITE') + '|' + (regime || 'CHOP');\n"
        "      var s = T[key];\n"
        "      if (s !== undefined) return s;\n"
        "      return 'No fixed sentence for day ' + (dayColour || '—') + ' in ' +\n"
        "             (regime || '—') + ': no matching row in Desk V2 §4.4.';\n"
        "    },\n"
        "  };\n"
        "})();\n"
    )
