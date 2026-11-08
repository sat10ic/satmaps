#!/usr/bin/env python
"""tools/fz_zone_parity_check.py — the K4/K6 parity proof for Checkpoint FZ (P3-07).

Runs the BUILDER's own fz_zone() (build_theme_matrix.py) against the rows an
ARTIFACT already carries — the payload's columns plus its own 40-bar candles
re-dressed exactly the way the build's Focus Zone pass dresses them
(`_highs`/`_lows`/`_closes` from the candle window, `_entryState` via
fz_entry_state(), `_stopBand` via the stop-width reading) — and prints:

  · the zone the builder's functions produce on this payload: names AND the full
    member order (tools/fz_probe.cjs compares both, item for item, against the
    UI's fzZone() so the log and the screen cannot disagree);
  · the K6 same-session rule, proved through the builder's own
    append_focus_zone_log() on a TEMP copy of design/data/focus_zone_log.jsonl:
    a same-zone re-append adds 0 rows, a same-session rebuild with a DIFFERENT
    zone REPLACES that session's rows (the file never carries two zones for one
    date), and the real log's latest session matches the zone above;
  · the artifact's own `fzZone` stamp, for the record (an artifact built before
    a builder fix carries the pre-fix stamp until the next rebuild).

The artifact is only READ. Nothing in the repo is written.

Usage:
  python tools/fz_zone_parity_check.py [artifact.html] [--json]

--json prints one JSON object on the last line (tools/fz_probe.cjs parses it).
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUILDER = REPO / "build_theme_matrix.py"
LOG = REPO / "design" / "data" / "focus_zone_log.jsonl"


def load_builder(path: Path = BUILDER):
    spec = importlib.util.spec_from_file_location("fz_builder", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)          # module-level code only (no build runs)
    return mod


def extract_payload(artifact: Path) -> dict:
    s = artifact.read_text(encoding="utf-8", errors="replace")
    marker = "const DATA = window.DATA = "
    i = s.find(marker)
    if i < 0:
        raise SystemExit("payload marker not found in " + str(artifact))
    dec = json.JSONDecoder()
    obj, _end = dec.raw_decode(s[i + len(marker):])
    return obj


def decode_candles(payload: dict) -> dict:
    import array
    raw = gzip.decompress(base64.b64decode(payload["candleBuffer"]))
    arr = array.array("i")
    arr.frombytes(raw[: len(raw) - (len(raw) % 4)])
    idx = payload.get("candleIndex") or {}
    dates = payload.get("sessionDates") or []
    out = {}
    for sym, (start, count) in idx.items():
        off = max(0, len(dates) - count)
        bars = []
        for i in range(count):
            b = (start + i) * 5
            bars.append({"o": arr[b] / 100.0, "h": arr[b + 1] / 100.0, "l": arr[b + 2] / 100.0,
                         "c": arr[b + 3] / 100.0, "v": arr[b + 4],
                         "d": dates[off + i] if off + i < len(dates) else ""})
        out[sym] = bars
    return out


def builder_rows(payload: dict, candles: dict, btm, regime) -> list[dict]:
    """The payload's rows re-dressed with the Focus Zone pass's own inputs."""
    cols = payload["rows"]["cols"]
    rows = []
    for arr in payload["rows"]["data"]:
        r = {c: arr[j] for j, c in enumerate(cols)}
        bars = candles.get(r.get("s")) or []
        r["_highs"] = [b["h"] for b in bars]
        r["_lows"] = [b["l"] for b in bars]
        r["_closes"] = [b["c"] for b in bars]
        r["_entryState"] = btm.fz_entry_state(r.get("px"), r.get("planPivot"), r.get("adr20"),
                                              r.get("rvol20"), regime, r.get("planFamily"),
                                              r.get("listedSessions"), r.get("setupAge"))
        _p, _s2 = r.get("planPivot"), r.get("planStop")
        if isinstance(_p, (int, float)) and isinstance(_s2, (int, float)) and _p > 0:
            _entry_px = r.get("px") if (r["_entryState"] in ("extended", "chase")
                                        and isinstance(r.get("px"), (int, float))) else _p
            _stop_pct = ((_entry_px - _s2) / _entry_px) * 100.0 if _entry_px > 0 else None
            r["_stopBand"] = "refuse" if (_stop_pct is not None and _stop_pct > 25.0) else "normal"
        else:
            r["_stopBand"] = None
        rows.append(r)
    return rows


def read_log(path: Path) -> list[dict]:
    out = []
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:  # noqa: BLE001
            continue
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("artifact", nargs="?", default=str(REPO / "market_map_2026-09-22.html"))
    ap.add_argument("--builder", default=str(BUILDER))
    ap.add_argument("--log", default=str(LOG))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    btm = load_builder(Path(args.builder))
    artifact = Path(args.artifact)
    payload = extract_payload(artifact)
    candles = decode_candles(payload)
    regime = (payload.get("regime") or {}).get("regime")
    rows = builder_rows(payload, candles, btm, regime)
    zone = btm.fz_zone(rows, regime)
    zone_syms = [m["sym"] for m in zone["names"]]
    zone_members = [m["sym"] for m in zone["members"]]

    # ── the K6 same-session rule, through the builder's own function ─────────
    tmpdir = Path(tempfile.mkdtemp(prefix="fz_zone_parity_"))
    tmp = tmpdir / "focus_zone_log.jsonl"
    src = Path(args.log)
    if src.exists():
        shutil.copyfile(src, tmp)
    day = dt.date(2099, 1, 2)                 # a synthetic session: no real row is touched
    zone_a = {"names": [{"sym": "FZPARA_A", "cohort": "RS leader", "status": "VCP", "pivot": 1.0, "stop": 0.9, "target": 1.2},
                        {"sym": "FZPARA_B", "cohort": "RS leader", "status": "VCP", "pivot": 2.0, "stop": 1.9, "target": 2.2}]}
    zone_b = {"names": [{"sym": "FZPARA_C", "cohort": "Delayed EP", "status": "Coiling", "pivot": 3.0, "stop": 2.9, "target": 3.2},
                        {"sym": "FZPARA_D", "cohort": "Delayed EP", "status": "Coiling", "pivot": 4.0, "stop": 3.9, "target": 4.2},
                        {"sym": "FZPARA_E", "cohort": "Young IPO", "status": "Coiling", "pivot": 5.0, "stop": 4.9, "target": 5.2}]}
    h1 = btm.append_focus_zone_log(zone_a, day, tmp)          # a fresh session
    h2 = btm.append_focus_zone_log(zone_b, day, tmp)          # the same session, a DIFFERENT zone
    bytes_after_b = tmp.read_bytes()
    h3 = btm.append_focus_zone_log(zone_b, day, tmp)          # the same zone again
    bytes_after_b2 = tmp.read_bytes()
    tmp_rows = read_log(tmp)
    day_syms = [r["sym"] for r in tmp_rows if str(r.get("date"))[:10] == day.isoformat()]
    real_rows_kept = sum(1 for r in tmp_rows if str(r.get("date"))[:10] != day.isoformat())
    replace_ok = (day_syms == ["FZPARA_C", "FZPARA_D", "FZPARA_E"]
                  and h2.get("replaced") == 2 and h2.get("added") == 3
                  and h3.get("added") == 0 and bytes_after_b == bytes_after_b2
                  and h1.get("added") == 2)
    shutil.rmtree(tmpdir, ignore_errors=True)

    # ── the real log's latest session vs the zone above ──────────────────────
    real = read_log(src)
    latest_day = max([str(r.get("date"))[:10] for r in real], default=None)
    latest_rows = [r for r in real if str(r.get("date"))[:10] == latest_day] if latest_day else []
    latest_syms = [r.get("sym") for r in latest_rows]
    by_sym = {m["sym"]: m for m in zone["names"]}
    fields_ok = all(latest_syms[i] in by_sym
                    and by_sym[latest_syms[i]]["status"] == latest_rows[i].get("status")
                    and by_sym[latest_syms[i]]["cohort"] == latest_rows[i].get("cohort")
                    for i in range(len(latest_syms)))
    latest_match = (latest_syms == zone_syms) and fields_ok

    stamp = (payload.get("fzZone") or {}).get("names")
    out = {
        "artifact": artifact.name, "regime": regime, "cap": zone["cap"], "more": zone["more"],
        "names": zone_syms, "members": zone_members,
        "top": [{"sym": m["sym"], "cohort": m["cohort"], "status": m["status"], "rs": m["rs"],
                 "mods": m["mods"], "q": m["q"], "rmv": m["rmv"]} for m in zone["names"]],
        "stamp": stamp, "stamp_matches": (stamp == zone_syms) if stamp else None,
        "log_replace": {
            "ok": replace_ok, "first_added": h1.get("added"), "replaced": h2.get("replaced"),
            "second_added": h2.get("added"), "repeat_added": h3.get("added"),
            "day_syms_after": day_syms, "real_rows_kept": real_rows_kept,
            "bytes_stable_on_repeat": bytes_after_b == bytes_after_b2,
        },
        "log_latest": {"session": latest_day, "syms": latest_syms, "matches_zone": latest_match},
        "rows": len(rows),
    }
    if args.json:
        print(json.dumps(out))
    else:
        print(f"builder zone on {artifact.name}: {len(zone_syms)} names of {len(zone_members)} members "
              f"(cap {zone['cap']}, {zone['more']} behind)")
        print("  " + ", ".join(f"{m['sym']}[{m['status']}]" for m in zone["names"]))
        print(f"log replace rule: {'OK' if replace_ok else 'FAIL'} · latest session {latest_day} "
              f"matches the zone: {latest_match}")
        if stamp is not None and stamp != zone_syms:
            print(f"note: the artifact's own fzZone stamp {stamp} predates this zone (pre-fix build)")
    return 0 if (replace_ok and latest_match) else 1


if __name__ == "__main__":
    sys.exit(main())
