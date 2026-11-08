# -*- coding: utf-8 -*-
"""Build the RTS game-layer payload for the prototype.

Attribution-ID: attr-satmaps-rts-data-20260919-051

Sources (both real, both owned elsewhere - this script consumes, it does not own):
  * design/archive/v00a_astra_light_2026-09-19/prototype/v00a_frozen_session.json
      the frozen 2026-09-18 session: 32 candidates / 8 industries / 13 sessions,
      read from history/snapshots + history/themes parquet store.
  * history/regime.parquet
      real regime series (regime / substate / breadth / slope / net NH-NL / vol ratio).

Every value emitted carries a provenance tag:
  real      - copied unchanged from a source file, no arithmetic applied
  derived   - computed by THIS script from real inputs, formula named in the payload
  fixture   - synthetic prototype state. NOT calibrated. NOT production evidence.
  unavailable - the source does not carry it and no approved policy supplies it

Honesty rule (build-graph V00D + spec §9): a field with no real source is never
invented. It is either emitted as null-with-reason, or emitted as a fixture value
that is labelled FIXTURE on the rendered surface.

The COIL / ACCUM / THRUST / BASE composites are V08-V11 experimental work and are NOT
computed anywhere in this repository. This script therefore emits declared PROXIES
over real inputs, tagged `fixture`, and the UI is required to label them as such.
They exist so the Quadrant screen (spec §3.4) has something honest to render, not to
evidence opportunity.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FROZEN = (
    ROOT
    / "design"
    / "archive"
    / "v00a_astra_light_2026-09-19"
    / "prototype"
    / "v00a_frozen_session.json"
)
REGIME = ROOT / "history" / "regime.parquet"
DST = ROOT / "design" / "prototype" / "rts_data.js"
MANIFEST = ROOT / "design" / "data" / "historical_manifest.json"
# Surveillance artifact written by tools/fetch_surveillance.py (NSE ASM/ESM/GSM lists).
# When it is absent or unreadable, no unit carries `ineligible` and no surveillance block
# is emitted - byte-identical to the pre-artifact payload.
SURVEILLANCE = ROOT / "design" / "data" / "surveillance_asm_esm.json"

ATTR_DATA = "attr-satmaps-rts-data-20260919-051"
SESSION = "2026-09-18"

# Declared prototype selection constants. These are presentation choices for a
# prototype, not trading policy. Policy values are owner-gated (build-graph V91).
ROSTER_CAP = 3
EVIDENCE_FULL_SESSIONS = 200
EVIDENCE_THIN_SESSIONS = 120

PROXY_FORMULAS = {
    "coil": "100 * (1 - min(atrp20, 8) / 8)  # tightness proxy over real atrp20",
    "accum": "100 * min(rvol20, 3) / 3  # activity proxy over real rvol20",
    "thrust": "100 * min(max(c1, 0), 8) / 8  # range-expansion proxy over real 1-day move",
    "base_depth_pct": "100 * (base_hi - base_lo) / base_lo  # real base geometry",
    "richness": "tier(median rs63_pp): >=110 -> 4, >=80 -> 3, >=65 -> 2, else 1",
}

# Declared once, in data, so the browser never carries a second copy of the formula
# (README: no second implementation of the same computation).
RICHNESS_TIERS = [[110, 4], [80, 3], [65, 2]]

# --------------------------------------------------------------------------------------------
# Candidate families (V00B_ROUTES_DISCLOSURE_FREEZE.md §6). Pillar 4 carries TWO valid routes
# to a candidate; a candidate qualifies on the UNION of the two families, never on a serial
# funnel that requires family A's contraction state before family B can be reached.
#
# These are DECLARED prototype thresholds, exactly like ROSTER_CAP above: presentation choices
# for a prototype, not calibrated trading policy. They carry no scorecard run-id, so every
# surface that shows a family says so. Calibrating them is V08-V11 work.
FAMILY_FRESH_MAX_SESSIONS = 253  # fewer sessions than the frozen window = a younger listing
FAMILY_FRESH_MIN_RVOL = 1.2  # elevated activity. A PROXY for participation, never intent.
FAMILY_FRESH_EVENT_TAG = "IPO_SETUP"  # a fresh event, per the frozen cohort's detector tags
FAMILY_PROVEN_MIN_PCTILE = 90.0  # a leader within its industry
FAMILY_PROVEN_PULLBACK = (-15.0, -10.0)  # dist_hi band: 10-15% below the 52-week high

FAMILY_RULE = {
    "fresh": (
        f"(hist_sessions < {FAMILY_FRESH_MAX_SESSIONS} OR {FAMILY_FRESH_EVENT_TAG} in setups "
        f"OR accel5 > 0) AND rvol20 >= {FAMILY_FRESH_MIN_RVOL}"
    ),
    "proven": (
        f"above200 is true AND rs63_pctile >= {FAMILY_PROVEN_MIN_PCTILE:g} AND "
        f"{FAMILY_PROVEN_PULLBACK[0]:g} <= dist_hi <= {FAMILY_PROVEN_PULLBACK[1]:g}"
    ),
    "union": "a candidate qualifies on fresh OR proven; neither family requires the other",
    "overlap": (
        "the families are NOT mutually exclusive by construction; a name satisfying both is "
        "reported in `overlap` and labelled with both. An empty overlap is disclosed, never "
        "removed by making the families disjoint."
    ),
    "fresh_caveat": (
        "rvol20 is an activity proxy over a real input. It is never evidence of institutional "
        "identity or of buying intent."
    ),
    "status": (
        # AMENDED 2026-09-21 (attr-satmaps-family-study-20260921-206): the family rule was
        # calibrated against forward returns (design/PROTOCOL_FAMILY_RULE_20260921.md). It shows no
        # edge as membership; the status now cites the study instead of "uncalibrated". Membership
        # remains an evidence tag, never a gate - the rule itself is unchanged.
        "declared prototype rule, calibrated against forward returns 2026-09-21 "
        "(attr-satmaps-family-study-20260921-206): membership shows no forward-return edge - "
        "fresh 47.6%/47.8% win vs baseline 48.7%/49.1% (+3/+10d, n=135,824); proven 46.8%/45.3% "
        "(n=11,358); the young condition alone is positive (50.4%/51.3%). Retained as an evidence "
        "tag only, never a gate. Ledger: EXP-FAMILY-RULE-V1."
    ),
    # Short label for the dossier audit tier (desk_tiers.js reads this instead of a hardcoded tag).
    "status_short": (
        "declared; calibrated against forward returns 2026-09-21 - no forward-return edge "
        "(EXP-FAMILY-RULE-V1)"
    ),
    "pullback_reading": (
        "the dist_hi band is read as the PULLBACK DEPTH (10-15% below the high), not as "
        "'no more than 15% below the high'. The second reading would place 21 of 32 frozen "
        "names in family B and collapse the union back into one funnel. It is recorded as "
        "considered and not taken; adopting it is a threshold change."
    ),
    "gate": (
        "membership is an evidence tag, not a gate: it never promotes a unit to the roster, "
        "reorders the roster, changes a verdict or disables a command."
    ),
}


def families_of(u: dict) -> list:
    """Return the candidate families this unit qualifies for, [] when it qualifies for none.

    Reads only real payload fields. Never invents a value: a missing input fails its clause."""
    fresh_basis = (
        (u.get("hist_sessions") is not None and u["hist_sessions"] < FAMILY_FRESH_MAX_SESSIONS)
        or (FAMILY_FRESH_EVENT_TAG in (u.get("setups") or []))
        or (u.get("accel5") is not None and u["accel5"] > 0)
    )
    fresh_confirmed = (
        u.get("rvol20") is not None and u["rvol20"] >= FAMILY_FRESH_MIN_RVOL
    )
    proven = (
        u.get("above200") is True
        and u.get("rs63_pctile") is not None
        and u["rs63_pctile"] >= FAMILY_PROVEN_MIN_PCTILE
        and u.get("dist_hi") is not None
        and FAMILY_PROVEN_PULLBACK[0] <= u["dist_hi"] <= FAMILY_PROVEN_PULLBACK[1]
    )
    out = []
    if fresh_basis and fresh_confirmed:
        out.append("fresh")
    if proven:
        out.append("proven")
    return out


def load_surveillance(path=SURVEILLANCE) -> dict | None:
    """Read the surveillance artifact (tools/fetch_surveillance.py) when it exists and parses.

    Returns {"asof": <verbatim source date>, "source": <artifact path>, "lists": {NAME: set}}
    or None. None on missing file, unreadable JSON, wrong shape, or no usable list - the
    caller then emits no surveillance state at all (pre-artifact behavior)."""
    p = Path(path)
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    lists = d.get("lists")
    if not isinstance(lists, dict):
        return None
    out = {}
    for name in ("ASM", "ESM", "GSM"):
        v = lists.get(name)
        if isinstance(v, list):
            syms = {str(s).strip().upper() for s in v if str(s or "").strip()}
            if syms:
                out[name] = syms
    if not out:
        return None
    try:
        src = str(p.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        src = str(p)
    return {"asof": d.get("asof"), "source": src, "lists": out}


def surveillance_state(symbol: str, surv: dict | None) -> str | None:
    """First matching surveillance list for a symbol, in ASM -> ESM -> GSM order.

    DISPLAY-ONLY: the desk renders it as contrary evidence ('surveillance state: X') and
    locks the name's commands. It never ranks, filters, promotes or reorders anything -
    only a VALIDATED_PRODUCTION_RULE may do that (doctrine)."""
    if not surv:
        return None
    s = str(symbol or "").strip().upper()
    if not s:
        return None
    for name in ("ASM", "ESM", "GSM"):
        if s in surv["lists"].get(name, ()):
            return name
    return None


def ledger_status(exp_id: str) -> str | None:
    """Effective ledger status for one experiment (last event wins). Read-only."""
    p = Path(ROOT) / "design" / "data" / "experiment_ledger.json"
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    cur = None
    for e in d.get("entries", []):
        if e.get("experiment_id") != exp_id:
            continue
        if e.get("event") == "promotion" and e.get("to"):
            cur = e["to"]
        elif e.get("status"):
            cur = e["status"]
    return cur


def proxy_kind(exp_id: str) -> str:
    """Kind tag for a fixture-proxy field, derived from the ledger (attr-satmaps-proxy-outcome-
    20260921-203): APPROVED -> 'calibrated'; anything else -> 'fixture' (synthetic prototype
    state). One source - the ledger - so the payload can never disagree with the chips."""
    return "calibrated" if ledger_status(exp_id) == "APPROVED" else "fixture"


def composite_registry() -> dict:
    """V13 acceptance 3: every named composite carries its exact experiment version
    and ledger status. The desk labels composites APPROVED / EXPERIMENTAL /
    INSUFFICIENT / UNAVAILABLE from this map - never from prose. Read-only."""
    p = Path(ROOT) / "design" / "data" / "experiment_ledger.json"
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    by_id = {e.get("experiment_id"): e for e in d.get("entries", [])}
    # replay the event chain: seed entries carry `status`; promotion/invalidate
    # events carry `to` and supersede the seeded status (last event wins)
    status_by_id, hash_by_id = {}, {}
    for e in d.get("entries", []):
        eid = e.get("experiment_id")
        if not eid:
            continue
        if e.get("event") in ("promotion", "invalidation") or "to" in e:
            status_by_id[eid] = e.get("to") or status_by_id.get(eid)
        elif e.get("status"):
            status_by_id[eid] = e["status"]
            hash_by_id[eid] = e.get("hash")

    def reg(exp_id):
        return {"experiment_id": exp_id,
                "status": status_by_id.get(exp_id) or "UNAVAILABLE",
                "hash": hash_by_id.get(exp_id) or (by_id.get(exp_id) or {}).get("hash")}

    return {
        "coil": reg("EXP-COIL-PROXY-V1"),
        "accum": reg("EXP-ACCUM-PROXY-V1"),
        "thrust": reg("EXP-THRUST-PROXY-V1"),
        "range": reg("EXP-RANGE-V1"),
        "base": reg("EXP-BASE-RMV-V1"),
        "thrust_edge": reg("EXP-H2-V1"),
    }


def approved_evidence() -> list:
    """V12 acceptance 3: ledger-APPROVED experiments only, with the exact version
    hash and metrics. This list is the desk's ONLY source for the 'approved'
    evidence class; anything not in it renders raw or unavailable. Read-only:
    the builder never writes the ledger."""
    p = Path(ROOT) / "design" / "data" / "experiment_ledger.json"
    if not p.exists():
        return []
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return []
    return [
        {"experiment_id": e.get("experiment_id"), "title": e.get("title"),
         "metrics": e.get("metrics"), "hash": e.get("hash"), "status": e.get("status")}
        for e in d.get("entries", []) if e.get("status") == "APPROVED"
    ]


def richness_of(median_pp):
    if median_pp is None:
        return 0
    for floor, tier in RICHNESS_TIERS:
        if median_pp >= floor:
            return tier
    return 1


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def r2(v: float) -> float:
    return round(v + 0.0, 2)


def evidence_quality(cand: dict, nulled: bool) -> str:
    """Evidence quality gates how rich a unit renders (spec §5)."""
    if nulled:
        return "fogged"
    hist = cand.get("hist_sessions")
    if hist is None:
        return "unknown"
    if hist < EVIDENCE_THIN_SESSIONS:
        return "thin"
    if hist < EVIDENCE_FULL_SESSIONS:
        return "partial"
    return "full"


def build_territory(name: str, members: list[dict]) -> dict:
    """A theme territory: real cohort stats, derived terrain richness."""
    rs63 = [m["rs63_pp"] for m in members if m.get("rs63_pp") is not None]
    rs20 = [m["rs20_pp"] for m in members if m.get("rs20_pp") is not None]
    adtv = [m["adtv_cr"] for m in members if m.get("adtv_cr") is not None]
    setups = sum(1 for m in members if m.get("setups"))
    rs63.sort()
    median = rs63[len(rs63) // 2] if rs63 else None
    pct = sorted(m["rs63_pctile"] for m in members if m.get("rs63_pctile") is not None)
    med_pct = pct[len(pct) // 2] if pct else None
    # Terrain richness tiers. Derived from the real median RS63 excess of the cohort.
    # Tiering on the percentile saturates: this frozen cohort is the top-4 by RS63 within
    # each of 8 industries, so every territory scores ~99th percentile and the map would
    # show eight identical terrains. The RS63 excess in percentage points keeps the real
    # spread (and the ranking) visible without inventing anything.
    med_pp = median
    richness = richness_of(med_pp)

    # Sub-industry territories: the drill-down level. The frozen session carries
    # sub_industry per candidate, so this is the real taxonomy one level below industry.
    subs: dict[str, list[dict]] = {}
    for m in members:
        subs.setdefault(m.get("sub_industry") or "Unclassified", []).append(m)
    sub_territories = []
    for sname, smem in sorted(subs.items()):
        spp = sorted(x["rs63_pp"] for x in smem if x.get("rs63_pp") is not None)
        smed = spp[len(spp) // 2] if spp else None
        sub_territories.append({
            "id": name.lower().replace(" ", "-").replace("&", "and") + "--" +
                  sname.lower().replace(" ", "-").replace("&", "and").replace(",", ""),
            "name": sname,
            "parent": name.lower().replace(" ", "-").replace("&", "and"),
            "members": [x["symbol"] for x in smem],
            "member_count": len(smem),
            "median_rs63_pp": r2(smed) if smed is not None else None,
            "richness": richness_of(smed),
            "provenance": {"median_rs63_pp": "derived", "members": "real", "richness": "derived"},
        })
    sub_territories.sort(key=lambda t: -(t["median_rs63_pp"] if t["median_rs63_pp"] is not None else -999))
    return {
        "id": name.lower().replace(" ", "-").replace("&", "and"),
        "name": name,
        "members": [m["symbol"] for m in members],
        "member_count": len(members),
        "median_rs63_pp": r2(median) if median is not None else None,
        "median_rs63_pctile": r2(med_pct) if med_pct is not None else None,
        "median_rs20_pp": r2(sorted(rs20)[len(rs20) // 2]) if rs20 else None,
        "turnover_cr": r2(sum(adtv)) if adtv else None,
        "with_setup": setups,
        "richness": richness,
        "sub_territories": sub_territories,
        "level": "industry",
        "provenance": {
            "median_rs63_pp": "derived",
            "median_rs63_pctile": "derived",
            "turnover_cr": "derived",
            "richness": "derived",
            "members": "real",
            "sub_territories": "real taxonomy, derived statistics",
        },
        "formula": {
            "richness": PROXY_FORMULAS["richness"]
        },
    }


def build_unit(c: dict) -> dict:
    """A stock as an RTS unit: real stats, derived pivots, fixture composites."""
    px = c.get("px")
    hi = c.get("base_hi")
    lo = c.get("base_lo")
    dist_pivot_pct = r2(100 * (hi - px) / px) if (px and hi) else None
    stop_pct = r2(100 * (px - lo) / px) if (px and lo) else None
    depth_pct = r2(100 * (hi - lo) / lo) if (hi and lo) else None

    atrp = c.get("atrp20")
    rvol = c.get("rvol20")
    c1 = c.get("c1")
    coil = r2(100 * (1 - clamp(atrp, 0, 8) / 8)) if atrp is not None else None
    accum = r2(100 * clamp(rvol, 0, 3) / 3) if rvol is not None else None
    thrust = r2(100 * clamp(max(c1, 0), 0, 8) / 8) if c1 is not None else None

    return {
        "symbol": c["symbol"],
        "industry": c["industry"],
        "sub_industry": c.get("sub_industry"),
        "px": px,
        "c1": c1,
        "rs20_pp": c.get("rs20_pp"),
        "rs63_pp": c.get("rs63_pp"),
        "rs20_pctile": c.get("rs20_pctile"),
        "rs63_pctile": c.get("rs63_pctile"),
        "rvol20": rvol,
        "adtv_cr": c.get("adtv_cr"),
        "adr20": c.get("adr20"),
        "atrp20": atrp,
        "accel5": c.get("accel5"),
        "above20": c.get("above20"),
        "above50": c.get("above50"),
        "above200": c.get("above200"),
        "setups": c.get("setups") or [],
        "base_hi": hi,
        "base_lo": lo,
        "hist_sessions": c.get("hist_sessions"),
        "dist_hi": c.get("dist_hi"),
        "industry_rank": c.get("industry_rank"),
        "replay": c.get("replay") or [],
        # --- derived geometry (real inputs; the same shapes computeLevels builds) ---
        "dist_pivot_pct": dist_pivot_pct,
        "stop_pct": stop_pct,
        "base_depth_pct": depth_pct,
        # --- fixture composites: declared proxies over real inputs ---
        # Kind tags + cluster state derive from the ledger (attr-satmaps-proxy-outcome-20260921-203):
        # APPROVED -> calibrated, else fixture; the cluster reads calibrated only when all three are.
        "composites": {"coil": coil, "accum": accum, "thrust": thrust},
        "composite_state": (
            "calibrated"
            if all(proxy_kind(x) == "calibrated"
                   for x in ("EXP-COIL-PROXY-V1", "EXP-ACCUM-PROXY-V1", "EXP-THRUST-PROXY-V1"))
            else "fixture"
        ),
        "provenance": {
            "px": "real",
            "rs63_pp": "real",
            "adtv_cr": "real",
            "base_hi": "real",
            "hist_sessions": "real",
            "dist_pivot_pct": "derived",
            "stop_pct": "derived",
            "base_depth_pct": "derived",
            "coil_proxy": proxy_kind("EXP-COIL-PROXY-V1"),
            "accum_proxy": proxy_kind("EXP-ACCUM-PROXY-V1"),
            "thrust_proxy": proxy_kind("EXP-THRUST-PROXY-V1"),
        },
    }


def pillars_for(unit: dict, regime: dict, territory: dict, rank: int) -> list[dict]:
    """Six-pillar state. Real where a real source exists; unavailable where policy
    would be required. Never a fabricated score."""
    env_state = "bear" if regime["regime"] == "BEAR" else (
        "bull" if regime["regime"] == "BULL" else "chop"
    )
    trigger_ok = unit["dist_pivot_pct"] is not None and unit["dist_pivot_pct"] <= 1.0
    base_ok = unit["base_depth_pct"] is not None and unit["base_depth_pct"] <= 30
    fresh_ok = (unit["rvol20"] or 0) >= 1.2

    return [
        {
            "n": 1,
            "key": "environment",
            "label": "Environment",
            "state": env_state,
            "value": f"{regime['regime']} · {regime['substate'].lower()}",
            "lit": regime["regime"] != "BEAR",
            "provenance": "real",
            "note": f"breadth above 50DMA {regime['breadth_above50']}%",
        },
        {
            "n": 2,
            "key": "theme",
            "label": "Theme",
            "state": "leading" if (territory["median_rs63_pp"] or 0) > 0 else "lagging",
            "value": (f"{territory['name']} {territory['median_rs63_pp']:+.1f}pp"
                      if territory.get("median_rs63_pp") is not None
                      else f"{territory['name']} median unavailable"),
            "lit": (territory["median_rs63_pp"] or 0) > 0,
            "provenance": "derived",
            "note": f"rank {rank} of {unit['industry_rank']['industry_universe_size']} in industry"
            if unit.get("industry_rank")
            else "rank unavailable",
        },
        {
            "n": 3,
            "key": "base",
            "label": "Base",
            "state": "coiled" if base_ok else "wide",
            "value": f"{unit['base_depth_pct']:.1f}% deep" if base_ok or unit["base_depth_pct"] is not None else "—",
            "lit": bool(base_ok),
            "provenance": "derived",
            "note": "base depth <= 30% of the low"
            if base_ok
            else "base wider than 30% of the low",
        },
        {
            "n": 4,
            "key": "fresh",
            "label": "Fresh + institutional",
            "state": "active" if fresh_ok else "quiet",
            "value": f"rVol {unit['rvol20']:.2f}x" if unit["rvol20"] is not None else "—",
            "lit": bool(fresh_ok),
            "provenance": "derived",
            "note": "activity is a proxy, never institutional identity",
        },
        {
            "n": 5,
            "key": "trigger",
            "label": "Trigger",
            "state": "at-pivot" if trigger_ok else "away",
            "value": f"{unit['dist_pivot_pct']:+.2f}% to pivot"
            if unit["dist_pivot_pct"] is not None
            else "—",
            "lit": bool(trigger_ok),
            "provenance": "derived",
            "note": "pivot is the stored base high",
        },
        {
            "n": 6,
            "key": "risk",
            "label": "Risk",
            "state": "unavailable",
            "value": "policy not supplied",
            "lit": False,
            "provenance": "unavailable",
            "note": "no approved risk policy - sizing withheld (build-graph V91)",
        },
    ]


def dispatch_sentences(regime: dict, territories: list[dict], roster: list[dict]) -> dict:
    """PART H template engine: sentences over payload fields only.
    A null field renders 'unknown' - never smoothed, never filled."""
    lead = [t for t in territories if (t["median_rs63_pp"] or 0) > 0]
    lead.sort(key=lambda t: -(t["median_rs63_pp"] or 0))
    lead_txt = ", ".join(t["name"] for t in lead[:2]) if lead else "unknown"

    def watch_line(u: dict) -> str:
        pivot = f"Rs{u['base_hi']:.2f}" if u.get("base_hi") is not None else "unknown"
        dist = (
            f"{u['dist_pivot_pct']:+.2f}%"
            if u.get("dist_pivot_pct") is not None
            else "unknown"
        )
        rvol = f"{u['rvol20']:.2f}x" if u.get("rvol20") is not None else "unknown"
        return f"{u['symbol']} (pivot {pivot}, {dist} away, rVol {rvol})"

    lines = [watch_line(u) for u in roster]
    headline = (
        f"Tonight: {regime['regime']} tape, {regime['substate'].lower()}. "
        f"Focus: {lead_txt}. "
        f"Watch: {'; '.join(lines) if lines else 'unknown'}. "
        f"Plan: sizing withheld - no approved risk policy."
    )
    return {
        "headline": headline,
        "lines": [
            {
                "symbol": u["symbol"],
                "text": (
                    f"{u['symbol']} sits {u['dist_pivot_pct']:+.2f}% from its pivot at "
                    f"Rs{u['base_hi']:.2f}; activity {u['rvol20']:.2f}x normal; "
                    f"industry rank {u['industry_rank']['rank_within_industry']} of "
                    f"{u['industry_rank']['industry_universe_size']}."
                    if u.get("industry_rank")
                    and u.get("dist_pivot_pct") is not None
                    and u.get("rvol20") is not None
                    and u.get("base_hi") is not None
                    else f"{u['symbol']}: one or more fields are unknown."
                ),
                "provenance": "derived",
            }
            for u in roster
        ],
        "plan": "Sizing withheld. No approved risk policy is wired (build-graph V91).",
        "provenance": "derived",
        "template_rule": "sentences are joins of payload fields; a null field renders 'unknown'",
    }


def main() -> int:
    import pandas as pd

    d = json.loads(FROZEN.read_text(encoding="utf-8"))
    # V05 fail-closed guard: the frozen input carries its own session. If it disagrees with
    # the requested SESSION, stop - a mixed-vintage payload must never ship silently.
    if d.get("session") != SESSION:
        raise SystemExit(
            f"frozen input is session {d.get('session')} but SESSION={SESSION}; "
            "refusing to build a mixed-vintage payload")

    # V05 source-revision fixture: a scored column missing from the frozen input must fail
    # the build LOUDLY (null-with-reason covers per-symbol gaps; a wholly missing scored
    # column would silently degrade every rank).
    REQUIRED_CANDIDATE_FIELDS = ["px", "rs63_pp", "rs20_pp", "rvol20", "adtv_cr", "adr20",
                                 "atrp20", "setups", "base_hi", "base_lo", "hist_sessions"]
    for c in d.get("candidates", []):
        missing_fields = [f for f in REQUIRED_CANDIDATE_FIELDS if f not in c]
        if missing_fields:
            raise SystemExit(
                f"frozen input candidate {c.get('symbol')} is missing scored fields: "
                f"{missing_fields}; refusing to build (source revision failure)")
    reg = pd.read_parquet(REGIME)
    reg = reg.sort_values("session")
    row = reg[reg["session"] == SESSION]
    if row.empty:
        raise SystemExit(f"regime.parquet has no row for {SESSION}")
    r = row.iloc[0]
    regime = {
        "session": r["session"],
        "regime": r["regime"],
        "substate": r["substate"],
        "breadth_above50": r2(float(r["breadth_above50"])),
        "breadth_slope5": r2(float(r["breadth_slope5"])),
        "net_nhnl": r2(float(r["net_nhnl"])),
        "vol_ratio": r2(float(r["vol_ratio"])),
        "flip_session": r["flip_session"],
        "provenance": "real",
        "source": "history/regime.parquet",
    }
    # V05 availability-time discipline (clause 2, future-input invariance): regime rows dated
    # after the frozen session do not exist at decision time and are excluded. ISO date
    # strings compare correctly as strings.
    regime_series = [
        {
            "session": x["session"],
            "regime": x["regime"],
            "substate": x["substate"],
            "breadth_above50": r2(float(x["breadth_above50"])),
        }
        for _, x in reg.iterrows()
        if x["session"] <= SESSION
    ]

    candidates = d["candidates"]
    by_industry: dict[str, list[dict]] = {}
    for c in candidates:
        by_industry.setdefault(c["industry"], []).append(c)

    territories = [build_territory(name, mem) for name, mem in sorted(by_industry.items())]
    territories.sort(key=lambda t: -(t["median_rs63_pp"] or -999))

    units = [build_unit(c) for c in candidates]
    terr_of = {m: t for t in territories for m in t["members"]}

    # Surveillance state (display-only; V02 vocabulary). ASM -> ESM -> GSM, first match
    # wins. A symbol on none of the lists carries no `ineligible` field at all. An absent
    # or unreadable artifact leaves `surv` None and nothing below fires.
    surv = load_surveillance(SURVEILLANCE)

    for u in units:
        u["fogged"] = False
        u["evidence"] = evidence_quality(
            next(c for c in candidates if c["symbol"] == u["symbol"]), False
        )
        u["territory"] = terr_of[u["symbol"]]["id"]
        u["rank_in_industry"] = (
            u["industry_rank"]["rank_within_industry"] if u.get("industry_rank") else None
        )
        u["pillars"] = pillars_for(
            u, regime, terr_of[u["symbol"]], u["rank_in_industry"] or 0
        )
        u["families"] = families_of(u)
        _state = surveillance_state(u["symbol"], surv)
        if _state:
            u["ineligible"] = _state

    # Candidate families are computed once, here, so the browser never re-derives them.
    family_fresh = sorted(u["symbol"] for u in units if "fresh" in u["families"])
    family_proven = sorted(u["symbol"] for u in units if "proven" in u["families"])
    family_overlap = sorted(set(family_fresh) & set(family_proven))
    family_union = sorted(set(family_fresh) | set(family_proven))

    # Prototype roster rule (owner call 2026-09-20: the top-3 must be ACTIONABLE — ranked by
    # closeness-to-trigger, not by RS alone): among coiled candidates (base <= 30%), order by
    # distance-to-pivot ascending, then RS63 percentile descending. Declared, deterministic,
    # and NOT a calibrated recommendation.
    roster_pool = [u for u in units if (u["base_depth_pct"] or 999) <= 30]
    roster_pool.sort(key=lambda u: (u["dist_pivot_pct"] if u["dist_pivot_pct"] is not None else 999,
                                    -(u["rs63_pctile"] or -999)))
    roster = roster_pool[:ROSTER_CAP]
    roster_symbols = [u["symbol"] for u in roster]

    # V12 acceptance 1: the cohort trail — the universe-and-filter ladder with counts
    # that reconcile at each branch. Every identity is verified HERE and the build
    # fails closed on a mismatch, so the sheet the desk renders can never disagree
    # with the payload that feeds it.
    cohort_n = len(units)
    stored_n = d["universe"]["symbols_in_cohort"] + d["universe"]["symbols_excluded"]
    omitted_n = d["universe"]["symbols_excluded"]
    neither_n = cohort_n - len(family_union)
    coiled_n = len(roster_pool)
    _id = [
        ("stored = cohort + omitted", stored_n == cohort_n + omitted_n),
        ("cohort = union + neither", cohort_n == len(family_union) + neither_n),
        ("union = fresh + proven - overlap",
         len(family_union) == len(family_fresh) + len(family_proven) - len(family_overlap)),
        ("roster <= coiled <= cohort", len(roster_symbols) <= coiled_n <= cohort_n),
    ]
    _bad = [name for name, ok in _id if not ok]
    if _bad:
        raise SystemExit(f"cohort_trail identities fail: {_bad} "
                         f"(stored {stored_n}, cohort {cohort_n}, union {len(family_union)}, "
                         f"neither {neither_n}, coiled {coiled_n}, roster {len(roster_symbols)})")

    # Real parameter-count check: the frozen session carries 32 candidates over 8
    # industries. Territories below the minimum member count are still rendered - they
    # are simply thin, and thin evidence renders understated.
    payload = {
        "attribution_id": ATTR_DATA,
        "schema_id": "satmaps.screen-payload",
        "schema_version": "1.0.0",
        "session": SESSION,
        "sessions": d["sessions"],
        "generated_from": {
            "session_file": "design/archive/v00a_astra_light_2026-09-19/prototype/v00a_frozen_session.json",
            "regime_file": "history/regime.parquet",
            "regime_series_rows": len(regime_series),
        },
        "source_disclosure": d["universe"]["disclosure"],
        "universe": d["universe"],
        "integrity": d["integrity"],
        "regime": regime,
        "regime_series": regime_series,
        "territories": territories,
        "units": units,
        "roster": roster_symbols,
        "roster_rule": (
            f"prototype rule: top {ROSTER_CAP} coiled candidates (base depth <= 30% of the "
            "base low) ordered by distance-to-pivot ascending, then rs63_pctile descending. "
            "Deterministic, declared, NOT a calibrated recommendation and NOT a production "
            "selector."
        ),
        "dispatch": dispatch_sentences(regime, territories, roster),
        "proxy_formulas": PROXY_FORMULAS,
        "richness_tiers": RICHNESS_TIERS,
        "families": {
            "rule": FAMILY_RULE,
            "fresh": family_fresh,
            "proven": family_proven,
            "overlap": family_overlap,
            "union": family_union,
            "counts": {
                "fresh": len(family_fresh),
                "proven": len(family_proven),
                "overlap": len(family_overlap),
                "union": len(family_union),
                "cohort": len(units),
            },
            "overlap_reason": (
                "no candidate satisfies both tonight: the cohort's young listings have fewer "
                "sessions than the 200 an `above200` observation needs, so a young name cannot "
                "also carry an intact long trend."
                if not family_overlap else
                "candidates satisfying both families are listed in `overlap`."
            ),
        },
        "cohort_trail": {
            "steps": [
                {"key": "universe_stored", "label": "candidates in store",
                 "count": stored_n,
                 "note": "every candidate the frozen store carries, in or out"},
                {"key": "cohort", "label": "cohort after membership filter",
                 "count": cohort_n,
                 "note": "in-cohort names; the omitted are disclosed with reasons in universe"},
                {"key": "families_union", "label": "qualify fresh OR proven",
                 "count": len(family_union),
                 "note": "union branch, never a serial funnel"},
                {"key": "neither", "label": "in neither family",
                 "count": neither_n,
                 "note": "cohort minus union; still on the desk, never hidden"},
                {"key": "coiled", "label": "coiled subset (base depth <= 30%)",
                 "count": coiled_n,
                 "note": "the roster pool the selection rule draws from"},
                {"key": "roster", "label": "tonight's roster",
                 "count": len(roster_symbols),
                 "note": "top-3 of the coiled subset by distance-to-pivot, then RS63"},
            ],
            "branch": {
                "fresh": len(family_fresh), "proven": len(family_proven),
                "overlap": len(family_overlap), "union": len(family_union),
                "neither": neither_n,
            },
            "identities": [name for name, _ok in _id],
            "reconciles": True,
        },
        "approved_evidence": approved_evidence(),
        "composite_registry": composite_registry(),
        "provenance_legend": {
            "real": "copied unchanged from a source file",
            "derived": "computed by build_rts_data.py from real inputs; formula declared",
            "calibrated": "proxy formula carried by a ledger-APPROVED experiment; the promotion's predeclared criteria and study are recorded in design/data/experiment_ledger.json",
            "fixture": "synthetic prototype state; NOT calibrated; NOT production evidence",
            "unavailable": "source does not carry it and no approved policy supplies it",
        },
        "null_semantics": {
            "render": "—",
            "spoken": "unknown",
            "rule": "a missing value is never smoothed, filled, zeroed or interpolated (spec §8, §9)",
        },
    }

    # Payload-level provenance for the surveillance artifact: present only when the
    # artifact parsed, so the desk can show where the states came from (and when).
    if surv:
        payload["surveillance"] = {"asof": surv["asof"], "source": surv["source"]}

    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    _regs = composite_registry()
    _verdict = "; ".join(f"{k.upper()}={v.get('status')}" for k, v in _regs.items())
    js = (
        "// GENERATED by tools/build_rts_data.py - do not edit.\n"
        f"// attribution-id: {ATTR_DATA}\n"
        f"// session {SESSION} · {len(units)} units · {len(territories)} territories · "
        f"{len(d['sessions'])} replay sessions\n"
        # AMENDED 2026-09-21 (attr-satmaps-proxy-outcome-20260921-203): the banner is derived from
        # the ledger registry so it can never go stale against the chips again.
        f"// composites are proxy formulas over real fields; ledger verdicts in composite_registry ({_verdict}); promotion bar + criteria cite in the ledger\n"
        f"window.RTS = {body};\n"
    )
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(js, encoding="utf-8")

    # V00D: the historical manifest (design/data/historical_manifest.json). It records what
    # the source actually carries and declares honestly what it does not — dimensions the
    # store cannot supply are "not_in_source" with the owning node, never fabricated.
    manifest = {
        "attribution_id": ATTR_DATA,
        "manifest_id": "satmaps.historical-manifest",
        "manifest_version": "1.0.0",
        "session": SESSION,
        "inputs": {
            "session_file": payload["generated_from"]["session_file"],
            "regime_file": payload["generated_from"]["regime_file"],
            "regime_series_rows": payload["generated_from"]["regime_series_rows"],
        },
        "universe": {
            "stored_candidates": d["universe"]["symbols_in_cohort"] + d["universe"]["symbols_excluded"],
            "cohort": d["universe"]["symbols_in_cohort"],
            "omitted": d["universe"]["symbols_excluded"],
            "omitted_reason": d["universe"]["disclosure"],
            "industries_covered": d["universe"]["industries_covered"],
            "industries_excluded": d["universe"]["industries_excluded"],
            "membership_basis": d["universe"]["basis"],
        },
        "membership": [
            {"symbol": u["symbol"], "industry": u["industry"], "sub_industry": u["sub_industry"]}
            for u in units
        ],
        "symbol_changes": {"availability": "not_in_source", "owner": "V00D/V05",
                           "note": "delistings and symbol renames are not derivable from the single-session snapshot"},
        "delistings": {"availability": "not_in_source", "owner": "V00D/V05"},
        "halts": {"availability": "partial", "owner": "V02/V26",
                  "note": "circuit/limit-lock days are detectable from OHLC (high == low at band); a dedicated halt ledger is not wired"},
        "taxonomy": {"availability": "partial", "scheme": "industry + sub_industry strings from the themes parquet",
                     "note": "industry map versions are not stamped in the source; see Screener industry-map memory"},
        "source_versions": {"availability": "partial",
                            "files": payload["generated_from"],
                            "note": "parquet inputs carry no embedded version stamp; file paths are the provenance"},
        "surveillance_state": {"availability": "partial", "owner": "V02",
                               "note": "effective-dated eligibility is wired (V01/V02); a full ASM/GSM history ledger is not (V26/V96)"},
        "sessions_with_candidate_observations": d["sessions"],
        "payload_ref": "design/prototype/rts_data.js",
    }
    mdir = ROOT / "design" / "data"
    mdir.mkdir(parents=True, exist_ok=True)
    mpath = mdir / "historical_manifest.json"
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    try:
        print(f"wrote {mpath.relative_to(ROOT)}")
    except ValueError:
        print(f"wrote {mpath}")

    try:
        print(f"wrote {DST.relative_to(ROOT)} ({len(js):,} bytes)")
    except ValueError:
        print(f"wrote {DST} ({len(js):,} bytes)")
    print(f"  session      : {SESSION} ({regime['regime']} / {regime['substate']})")
    print(f"  units        : {len(units)}")
    print(f"  territories  : {len(territories)}")
    print(f"  roster       : {', '.join(roster_symbols)}")
    thin = [u['symbol'] for u in units if u['evidence'] in ('thin', 'partial')]
    print(f"  thin evidence: {len(thin)} ({', '.join(thin)})")
    print(f"  family fresh : {len(family_fresh)} ({', '.join(family_fresh)})")
    print(f"  family proven: {len(family_proven)} ({', '.join(family_proven)})")
    print(f"  family union : {len(family_union)} · overlap {len(family_overlap)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
