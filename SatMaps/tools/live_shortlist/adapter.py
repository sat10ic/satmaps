#!/usr/bin/env python3
"""Isolated delayed-shortlist adapter (S-30). Stdlib only. Never wired into the EOD build.

Contract + rules: README.md in this directory. Decision: DEC-064 (research/replay only;
operational alerts disabled until a licensed provider is admitted).
"""
from __future__ import annotations

import json
import math
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit, urlunsplit

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "config.json")
IST = timezone(timedelta(hours=5, minutes=30))

ALLOWED_SERIES = ("EQ", "BE", "BZ")  # no derivatives
_SECRET_KEYS = ("token", "auth", "authorization", "apikey", "api_key", "password", "secret")
_OBS_FIELDS = ("ltp", "day_open", "day_high", "day_low", "day_close", "cum_volume",
               "cum_value", "prev_close", "cache_updated_at")


class SourceDisabled(RuntimeError):
    """Raised when an operational path is attempted while no source is admitted (DEC-064)."""


def load_config(path: str = CONFIG_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    cfg.setdefault("enabled", False)
    cfg.setdefault("source", {})
    cfg.setdefault("monitored", {})
    cfg["monitored"].setdefault("cap", 20)
    cfg.setdefault("poll", {"floor_seconds": 60, "cap_seconds": 900})
    return cfg


def source_suitability() -> dict:
    """DEC-064 verdict, encoded. Research/replay permitted; operational delivery disabled."""
    return {
        "research_replay": True,
        "operational_alerts": False,
        "reason": ("NSE MCP is informational/noncommercial only and not intended for real-time trading; "
                   "no licensed alternative/credentials are assumed available. Operational delivery "
                   "requires an explicitly admitted licensed provider (DEC-064)."),
    }


def parse_ts(s: str) -> datetime:
    dt = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("naive timestamp (timezone required): %r" % s)
    return dt.astimezone(IST)


def validate_series(series) -> str:
    if series not in ALLOWED_SERIES:
        raise ValueError("series must be one of %s (no derivatives), got %r" % (ALLOWED_SERIES, series))
    return series


def _canonical_pairs(universe) -> set[tuple[str, str]]:
    """Require exact symbol/series identities; symbol-only sets are ambiguous."""
    if isinstance(universe, (str, bytes, dict)):
        raise ValueError("canonical universe must contain (symbol, series) pairs")
    try:
        entries = list(universe)
    except TypeError as exc:
        raise ValueError("canonical universe must contain (symbol, series) pairs") from exc
    pairs = set()
    for entry in entries:
        if (not isinstance(entry, (tuple, list)) or len(entry) != 2
                or not isinstance(entry[0], str) or not entry[0].strip()
                or entry[0] != entry[0].strip()):
            raise ValueError("canonical universe must contain (symbol, series) pairs")
        pairs.add((entry[0], validate_series(entry[1])))
    return pairs


def _positive_finite(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


def normalize_observation(raw: dict, *, provider: str, received_at: str, session: str,
                          universe=None) -> dict:
    """Normalize one row; identity is certified only against exact canonical pairs."""
    missing = []
    symbol = raw.get("symbol")
    if not isinstance(symbol, str) or not symbol.strip() or symbol != symbol.strip():
        raise ValueError("observation missing symbol")
    series = validate_series(raw.get("series"))
    canonical_pairs = _canonical_pairs(universe) if universe is not None else None
    if canonical_pairs is not None and (symbol, series) not in canonical_pairs:
        raise ValueError("symbol/series pair %r not in canonical universe" % ((symbol, series),))

    obs = {"symbol": symbol, "series": series,
           "identity_status": "validated" if canonical_pairs is not None else "unverified"}
    for key in _OBS_FIELDS:
        obs[key] = raw.get(key)  # None stays None — never fabricated
    obs["value_unit"] = raw.get("value_unit")
    obs["volume_unit"] = raw.get("volume_unit")
    obs["price_unit"] = raw.get("price_unit")
    if obs["cum_value"] is not None and not obs["value_unit"]:
        obs["cum_value"] = None  # unit unknown -> value must not be reported
        missing.append("value_unit")
    if obs["cum_volume"] is not None and not obs["volume_unit"]:
        missing.append("volume_unit")  # retain observation; derived pulse remains unavailable

    ts_raw = raw.get("exchange_ts")
    if ts_raw:
        try:
            obs["exchange_ts"] = parse_ts(ts_raw).isoformat(timespec="seconds")
        except ValueError:
            obs["exchange_ts"] = None
            missing.append("exchange_ts")
    else:
        obs["exchange_ts"] = None
        missing.append("exchange_ts")

    obs["received_at"] = received_at
    obs["session"] = session
    obs["available"] = obs["exchange_ts"] is not None
    obs["missing"] = missing
    obs["provider"] = provider
    return obs


def normalize_nse_quote(raw: dict, *, provider: str, received_at: str, session: str,
                        universe=None) -> dict:
    """Map the observed NSE quote envelope into the neutral contract without guessing."""
    if not isinstance(raw, dict) or not isinstance(raw.get("stock"), dict):
        raise ValueError("NSE quote must contain a stock object")
    stock = raw["stock"]
    normalized = {
        "symbol": stock.get("symbol"),
        "series": stock.get("series"),
        "ltp": stock.get("lastTradedPrice"),
        "day_open": stock.get("openPrice"),
        "day_high": stock.get("highPrice"),
        "day_low": stock.get("lowPrice"),
        "cum_volume": stock.get("volume"),
        "cum_value": stock.get("value"),
        "prev_close": stock.get("preClosePrice"),
        "exchange_ts": stock.get("latestTimestamp"),
        "cache_updated_at": raw.get("updatedAt"),
        "value_unit": stock.get("valueUnit"),
        "volume_unit": stock.get("volumeUnit"),
        "price_unit": stock.get("priceUnit"),
    }
    return normalize_observation(normalized, provider=provider, received_at=received_at,
                                 session=session, universe=universe)


def freeze_shortlist(eod_rows, *, source_session: str) -> list:
    """Freeze the EOD shortlist snapshot. Missing plan levels => inspect_only, never fabricated."""
    frozen = []
    for row in eod_rows:
        symbol = row.get("symbol")
        if not symbol:
            continue
        trigger = row.get("trigger")
        invalidation = row.get("invalidation")
        levels_valid = (_positive_finite(trigger) and _positive_finite(invalidation)
                        and invalidation < trigger)
        if levels_valid:
            inspect_reason = None
        elif trigger is None or invalidation is None:
            inspect_reason = "missing frozen level"
        else:
            inspect_reason = "levels must be finite, positive, and invalidation below trigger"
        frozen.append({
            "symbol": symbol,
            "series": validate_series(row.get("series")),
            "setup_id": row.get("setup_id"),
            "setup_version": row.get("setup_version"),
            "source_session": source_session,
            "plan_version": row.get("plan_version"),
            "trigger": trigger,
            "invalidation": invalidation,
            "inspect_only": not levels_valid,
            "inspect_only_reason": inspect_reason,
        })
    return frozen


def select_monitored(cfg: dict) -> dict:
    """Pins + positions are NEVER truncated; cap applies to auto names only. Truncation reported."""
    mon = cfg.get("monitored", {})
    if not isinstance(mon, dict):
        raise ValueError("config.monitored must be an object")
    def names(key):
        value = mon.get(key, [])
        if not isinstance(value, list) or any(not isinstance(s, str) or not s.strip() for s in value):
            raise ValueError("monitored.%s must be a list of nonempty symbols" % key)
        if len(value) != len(set(value)):
            raise ValueError("monitored.%s contains duplicate symbols" % key)
        return list(value)
    pins = names("pins")
    positions = names("positions")
    auto = [s for s in names("auto") if s not in pins and s not in positions]
    cap = mon.get("cap", 20)
    if isinstance(cap, bool) or not isinstance(cap, int) or cap < 0:
        raise ValueError("monitored.cap must be a nonnegative integer")
    kept_auto = auto[:cap]
    truncated = auto[cap:]
    return {
        "pins": pins,
        "positions": positions,
        "auto": kept_auto,
        "truncated_report": ({"auto_kept": len(kept_auto), "truncated": truncated}
                             if truncated else None),
    }


def poll_delay(attempt: int, *, floor_seconds: int = 60, cap_seconds: int = 900) -> int:
    """Exponential backoff with a hard floor — polling never faster than the floor."""
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 0:
        raise ValueError("attempt must be a nonnegative integer")
    if isinstance(floor_seconds, bool) or not isinstance(floor_seconds, int):
        raise ValueError("floor_seconds must be an integer")
    if isinstance(cap_seconds, bool) or not isinstance(cap_seconds, int) or cap_seconds < 0:
        raise ValueError("cap_seconds must be a nonnegative integer")
    floor_seconds = max(floor_seconds, 60)
    cap_seconds = max(cap_seconds, floor_seconds)
    # Saturate before shifting so an untrusted retry count cannot create huge integers.
    if attempt >= (cap_seconds // floor_seconds).bit_length():
        return cap_seconds
    return min(cap_seconds, floor_seconds << attempt)


def operational_enabled(cfg: dict) -> bool:
    """Operational delivery requires BOTH config enabled AND an admitted licensed source."""
    if not isinstance(cfg, dict) or cfg.get("enabled") is not True:
        return False
    source = cfg.get("source")
    if not isinstance(source, dict) or source.get("admissibility") != "licensed":
        raise SourceDisabled("enabled=true but source.admissibility != 'licensed' (DEC-064)")
    return True


def redact_provenance(record: dict) -> dict:
    """Recursively remove secret keys and scrub URL credentials/query/fragment values."""
    def secret_key(key) -> bool:
        normalized = re.sub(r"[^a-z0-9]", "", str(key).casefold())
        return any(re.sub(r"[^a-z0-9]", "", item) in normalized for item in _SECRET_KEYS)

    def scrub_url(match) -> str:
        raw = match.group(0)
        suffix = ""
        while raw and raw[-1] in ").,;]}":
            suffix = raw[-1] + suffix
            raw = raw[:-1]
        try:
            parts = urlsplit(raw)
        except ValueError:
            # Malformed URLs are not useful provenance; dropping the whole value
            # prevents invalid authority parsing from leaking embedded userinfo.
            return "<redacted-url>" + suffix
        # Userinfo is removed even when no query is present. Query/fragment values are
        # replaced wholesale; provenance does not need them to identify a source.
        netloc = parts.netloc.rsplit("@", 1)[-1]
        cleaned = urlunsplit((parts.scheme, netloc, parts.path,
                              "<redacted>" if parts.query else "",
                              "<redacted>" if parts.fragment else ""))
        return cleaned + suffix

    def clean(value):
        if isinstance(value, dict):
            return {key: clean(item) for key, item in value.items() if not secret_key(key)}
        if isinstance(value, list):
            return [clean(item) for item in value]
        if isinstance(value, tuple):
            return tuple(clean(item) for item in value)
        if isinstance(value, str):
            return re.sub(r"https?://[^\s\"'<>]+", scrub_url, value, flags=re.IGNORECASE)
        return value

    return clean(record)


def build_document(cfg: dict, observations: list, eod_rows: list, *, generated_at: str) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    src = cfg.get("source", {})
    if not isinstance(src, dict):
        raise ValueError("config.source must be an object")
    poll = cfg.get("poll", {})
    if not isinstance(poll, dict):
        raise ValueError("config.poll must be an object")
    poll_floor = poll.get("floor_seconds", 60)
    poll_cap = poll.get("cap_seconds", 900)
    poll_delay(0, floor_seconds=poll_floor, cap_seconds=poll_cap)
    effective_floor = max(poll_floor, 60)
    effective_cap = max(poll_cap, effective_floor)
    public_source = redact_provenance({
        "provider": src.get("provider"),
        "session": src.get("session"),
        "transport": src.get("transport", "replay"),
        "delay_seconds": src.get("delay_seconds"),
        "admissibility": src.get("admissibility", "research_only"),
        "provenance": src.get("provenance", {}),
    })
    return {
        "schema": "satmaps.live_shortlist.v1",
        "generated_at": generated_at,
        "source": public_source,
        "frozen": freeze_shortlist(eod_rows, source_session=src.get("session") or ""),
        "observations": redact_provenance(observations),
        "monitored": select_monitored(cfg),
        "poll": {
            "floor_seconds": effective_floor,
            "backoff": "exponential",
            "cap_seconds": effective_cap,
            "exchange_age_budget_seconds": poll.get("exchange_age_budget_seconds", 180),
        },
    }
