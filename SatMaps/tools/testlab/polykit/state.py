"""Market-state vector per session (PE_TESTKIT state.py).

Source of truth: web/tools/market_state.py. state_at(session) costs about 80 s per call (it recomputes the whole series),
so the harness computes one causal pass with compute_series(inp, upto=last) and maps each row through market_state._public.
verify_against_state_at() proves the two routes agree for one session before any run trusts the cache.

Router-state source (2026-11-04): design/data/market_state_history_asof.jsonl, built by
web/tools/market_state_history.py. Persisted nightly rows are authoritative where they exist; every other session is a
canonical as-of recompute from data <= t. The legacy per-session vector cache (states_cache.json) is still read for fields
the history does not carry (reclaim_stage, first_rotation_5d, FII/DII, correlation); the history wins for
router / phase / days_since_flush / breadth / VIX.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
CACHE_PATH = ROOT / "design" / "data" / "polykit" / "states_cache.json"
HISTORY_PATH = ROOT / "design" / "data" / "market_state_history_asof.jsonl"
ROUTER_CODES = {"EXPANDING": 1.0, "CHOPPY": 0.0}
HISTORY_CORE_KEYS = ("router", "phase", "router_code", "days_since_flush", "pct_above_50d", "vix")
PHASES = ("FLUSH", "BOUNCE", "FAILED_RALLY", "TREND", "ROTATION")


def _ms():
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import market_state  # noqa: WPS433  (read-only use of the production state module)
    return market_state


def _val(node, *path):
    cur = node
    for p in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(p)
    if isinstance(cur, dict) and "value" in cur:
        return cur["value"]
    return cur


def vector(pub: dict) -> dict:
    """Numeric + categorical state for one session from the public market_state payload. Missing inputs are None, never 0."""
    router = _val(pub, "router", "state")
    phase = _val(pub, "phase")
    breadth50 = _val(pub, "breadth", "pct_above_50d")
    fii = _val(pub, "fii_dii", "fii_net_cr")
    dii = _val(pub, "fii_dii", "dii_net_cr")
    dsf = _val(pub, "days_since_flush")
    vix = _val(pub, "vix", "close")
    corr = _val(pub, "correlation", "mean_pairwise_20d")
    reclaim_stage = _val(pub, "reclaim_stage")
    post_flush = _val(pub, "post_flush_reclaim")
    first_rot = _val(pub, "groups", "first_rotation_5d")
    first_rot = [str(x) for x in first_rot] if isinstance(first_rot, list) else None
    return {
        "reclaim_stage": reclaim_stage,
        "post_flush_reclaim": post_flush,
        "first_rotation_5d": first_rot,
        "router": router,
        "phase": phase,
        "router_code": ROUTER_CODES.get(router),
        "days_since_flush": dsf,
        "pct_above_50d": breadth50,
        "fii_net_cr": fii,
        "dii_net_cr": dii,
        "vix": vix,
        "mean_corr_20d": corr,
    }


def compute_states(sessions, ms=None) -> dict:
    """{session: vector} for the given sessions from ONE causal pass (rows <= last session only)."""
    ms = ms or _ms()
    sessions = sorted(set(sessions))
    last = sessions[-1]
    inp = ms.load_inputs(last)
    rows = ms.compute_series(inp, upto=last)
    by = {r["date"]: r for r in rows}
    out = {}
    for s in sessions:
        if s not in by:
            out[s] = dict(vector({"router": {"state": "UNKNOWN"}}), router="UNKNOWN", phase="UNKNOWN", router_code=None)
            continue
        out[s] = vector(ms._public(by[s], inp, s))
    return out


def save_cache(states: dict, path: Path = CACHE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"schema": "polykit-states-1", "states": states}, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def load_history(path: Path = HISTORY_PATH) -> dict:
    """{session: vector} from the canonical JSONL history. Warm-up/missing labels resolve to router UNKNOWN."""
    p = Path(path)
    if not p.exists():
        return {}
    out = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        state = row.get("router")
        known = state if state in ("EXPANDING", "CHOPPY") else "UNKNOWN"
        inputs = row.get("inputs_asof") or {}
        out[str(row["session"])[:10]] = {
            "reclaim_stage": None,
            "post_flush_reclaim": None,
            "first_rotation_5d": None,
            "router": known,
            "phase": row.get("phase") or "UNKNOWN",
            "router_code": ROUTER_CODES.get(known),
            "days_since_flush": row.get("days_since_flush"),
            "pct_above_50d": inputs.get("breadth_last"),
            "fii_net_cr": None,
            "dii_net_cr": None,
            "vix": inputs.get("vix_last"),
            "mean_corr_20d": None,
            "router_provenance": row.get("provenance"),
            "router_label": state,
        }
    return out


def load_cache(path: Path = CACHE_PATH, history_path: Path = HISTORY_PATH) -> dict:
    """Legacy vector cache overlaid with the canonical as-of history (history wins for the router core keys)."""
    p = Path(path)
    legacy = json.loads(p.read_text(encoding="utf-8"))["states"] if p.exists() else {}
    history = load_history(history_path)
    if not history:
        return legacy
    merged = {str(d)[:10]: dict(v) for d, v in legacy.items()}
    for session, row in history.items():
        base = merged.setdefault(session, {})
        for key in ("reclaim_stage", "post_flush_reclaim", "first_rotation_5d", "fii_net_cr", "dii_net_cr", "mean_corr_20d"):
            base.setdefault(key, None)
        for key in HISTORY_CORE_KEYS:
            base[key] = row[key]
        base["router_provenance"] = row.get("router_provenance")
        base["router_label"] = row.get("router_label")
    return dict(sorted(merged.items()))


def verify_against_state_at(session: str, states: dict, ms=None) -> dict:
    """Runs market_state.state_at(session) (about 80 s) and compares the router, phase and days-since-flush with the cached pass."""
    ms = ms or _ms()
    pub = ms.state_at(session)
    direct = vector(pub)
    cached = states[session]
    keys = ("router", "phase", "days_since_flush")
    diffs = {k: (direct[k], cached[k]) for k in keys if direct[k] != cached[k]}
    return dict(session=session, match=not diffs, diffs=diffs)
