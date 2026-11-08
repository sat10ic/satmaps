#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
tools/verify_practice_pit_bundle.py

Independent verifier for the declared point-in-time (PIT) practice bundle
(design/data/practice_pit_bundle.json + design/data/practice_bundle_manifest.json).

This file deliberately does NOT import the builder: it re-loads the frozen stores with
its own readers and re-derives every claim from them, so a bug in the builder cannot
hide behind a shared code path.

CHECKS
  1. NO LEAK - every value inside a candidate's visible / bars_visible / events_visible /
     histories_visible block is provably dated <= asof:
       * visible keys are exactly the seven contract fields and each value equals the
         symbol's replay row for that exact session (rts_data.js) AND the session
         snapshot row (history/snapshots/<asof>.parquet, including its own session field)
       * every bar date <= asof, unique, ordered, and present verbatim in rts_ohlc.js
       * every event row's date <= asof (deal rows also need available_at <= asof) and
         every row is traceable to a row in rts_events.js
       * every histories date <= asof and every series value equals the rts_histories.js
         array element for that date; avwap entries only with a date-provable anchor
       * the metrics rmvByDate cross-check is reproduced independently
  2. NO AS-OF-FINAL FIELD in any non-final bundle's visible-carrying blocks
     (base_hi, base_lo, composites, dist_hi, industry_rank, families, cumulative
     percentiles, metric cards, histories summary, EP status block, detectorHits,
     deals5d, band, golden, ipoGeometry, ...). They may appear only inside the
     final-session bundle's candidate.asof_final_fields, labelled 'as-of-final-session'.
  3. REVEAL exists only where the frozen tape carries the forward rows: every forward
     session dated after asof, every forward px equal to that session's snapshot row,
     ret_1s/3s/5s recomputed; where no forward row exists the reveal must be absent
     WITH a reason.
  4. Bundle count / membership / per-session candidate counts printed.
  5. DETERMINISM - the file on disk is canonical, the manifest sha256 matches, and
     `build_practice_pit_bundle.py --check` recomputes it byte-identically.

EXIT CODE: 0 = every check PASSed (0 leaks); 1 = at least one FAIL.

USAGE
  <venv python> tools/verify_practice_pit_bundle.py
"""

from __future__ import annotations

import collections
import hashlib
import json
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
BUNDLE_PATH = ROOT / "design" / "data" / "practice_pit_bundle.json"
MANIFEST_PATH = ROOT / "design" / "data" / "practice_bundle_manifest.json"
BUILDER = ROOT / "tools" / "build_practice_pit_bundle.py"

VISIBLE_FIELDS = ["px", "rs63_pp", "rs20_pp", "rvol20", "adtv_cr", "above50", "setups"]

# As-of-final-session names that must never appear as keys in a visible-carrying block.
FORBIDDEN_KEYS = [
    "base_hi", "base_lo", "c1", "adr20", "atrp20", "accel5", "above20", "above200",
    "dist_hi", "hist_sessions", "industry_rank", "rank_in_industry", "composites",
    "composite_state", "stop_pct", "base_depth_pct", "dist_pivot_pct", "fogged",
    "evidence", "pillars", "provenance", "territory", "families", "rs20_pctile",
    "rs63_pctile", "detectorHits", "deals5d", "band", "golden", "ipoGeometry",
    "rStrip", "cohortLabels", "changesSince", "feedAge", "rmvWindow", "summary",
    "rmvMarkers", "rmvTightest", "adrmax", "adrmaxPct", "rangeVsAdrMax", "chop",
    "vscr", "tiRatio", "tiScalar", "tiRegime", "priorUpPct", "greenCount",
    "pullbackPct", "lodDist", "stretch_state", "up_close_streak", "run_adrs_10",
    "adrs_from_ema21", "avwap_extension_adr", "extensionLens",
    "ed_status", "ed_low_broken", "ed_low_broken_date", "age_sessions",
    "gap_status_label", "d1_candle_label", "post_earnings_pct",
    "post_earnings_gap_pct", "post_earnings_first_day_pct",
]

EP_FILING_FIELDS = ["quarter_label", "period_end", "company_name", "timing", "quality",
                    "market_cap", "cap_type", "eps_yoy", "revenue_yoy", "reacting_session",
                    "reacting_basis", "source"]
EP_DAY_FIELDS = ["ed_low", "ed_high", "day0_pct"]
CATALYST_KIND_MAP = {"orderWins": "ORDER_WIN", "epListed": "EP_LISTED", "gapUp": "GAP_UP",
                     "earningsGapUp": "EARNINGS_GAP_UP", "ipoSetups": "IPO_SETUP",
                     "pastIpoListings": "PAST_IPO_LISTING"}

passes: list = []
failures: list = []


def emit(ok: bool, label: str, detail: str = "") -> bool:
    print("%s %s%s" % ("PASS" if ok else "FAIL", label, (" - " + detail) if (detail and not ok) else ""))
    (passes if ok else failures).append(label if ok else label + (": " + detail if detail else ""))
    return ok


# ----------------------------------------------------------------------- helpers
def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def js_store(rel: str, prefix: str) -> dict:
    txt = (ROOT / rel).read_text(encoding="utf-8")
    i = txt.index(prefix)
    return json.loads(txt[txt.index("{", i):txt.rindex("}") + 1])


def canon(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def as_list(v):
    """Parquet object columns come back as numpy arrays; normalise to a plain list."""
    if v is None:
        return []
    if hasattr(v, "tolist") and not isinstance(v, (str, bytes)):
        try:
            v = v.tolist()
        except Exception:
            pass
    if isinstance(v, (list, tuple)):
        return list(v)
    return [v]


def num_eq(a, b) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    try:
        return abs(float(a) - float(b)) <= 1e-9
    except (TypeError, ValueError):
        return a == b


def str_eq(a, b) -> bool:
    if a is None or b is None:
        return a == b
    return str(a) == str(b)


def walk_keys(node, path, out):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in FORBIDDEN_KEYS:
                out.append(".".join(path + (k,)))
            walk_keys(v, path + (k,), out)
    elif isinstance(node, list):
        for v in node:
            walk_keys(v, path, out)


# -------------------------------------------------------------------------- main
def main() -> int:
    print("PIT practice bundle verification (independent)")
    if not BUNDLE_PATH.exists():
        print("FAIL bundle missing: %s" % BUNDLE_PATH)
        return 1
    raw = BUNDLE_PATH.read_bytes()
    bundle = json.loads(raw.decode("utf-8"))
    print("  bundle : %s (%d bytes)" % (BUNDLE_PATH, len(raw)))
    print("  stores : design/prototype/{rts_data,rts_ohlc,rts_events,rts_histories,rts_metrics}.js, "
          "design/data/{replay_manifest,replay_outcomes}.json, history/snapshots/")

    rts = js_store("design/prototype/rts_data.js", "window.RTS")
    ohlc = js_store("design/prototype/rts_ohlc.js", "window.RTS_OHLC")
    ev = js_store("design/prototype/rts_events.js", "window.RTS_EVENTS")
    hist = js_store("design/prototype/rts_histories.js", "window.RTS_HISTORIES")
    metrics = js_store("design/prototype/rts_metrics.js", "window.RTS_METRICS")
    replay_manifest = json.loads((ROOT / "design/data/replay_manifest.json").read_text(encoding="utf-8"))
    replay_outcomes = json.loads((ROOT / "design/data/replay_outcomes.json").read_text(encoding="utf-8"))

    units = {u["symbol"]: u for u in rts["units"]}
    replay_sessions = list(rts["sessions"])
    final_session = str(rts["session"])
    cohort = ev.get("cohort") or {}

    snapshot_dir = None
    for cand in (ROOT / "history/snapshots", ROOT.parent / "history/snapshots"):
        if cand.is_dir():
            snapshot_dir = cand
            break
    if snapshot_dir is None:
        print("FAIL snapshot store not found")
        return 1
    snapshot_dates = sorted(p.stem for p in snapshot_dir.glob("*.parquet"))

    try:
        import pandas as pd
    except ImportError:
        print("FAIL pandas unavailable - cannot verify the parquet store")
        return 1
    needed = set(replay_sessions)
    for d in replay_sessions:
        needed |= set([x for x in snapshot_dates if x > d][:5])
    snap_cache: dict = {}
    for d in sorted(needed):
        df = pd.read_parquet(snapshot_dir / (d + ".parquet"),
                             columns=["symbol", "session", "px", "rs63_pp", "rs20_pp",
                                      "rvol20", "adtv_cr", "above50", "setups"])
        snap_cache[d] = {str(r["symbol"]): r for r in df.to_dict("records")}
    print("  loaded : %d session snapshots (%s .. %s)" % (len(snap_cache), min(needed), max(needed)))

    # ------------------------------------------------------------- structure
    bundles = bundle.get("bundles") or []
    emit(bundle.get("bundle_count") == len(bundles) and len(bundles) > 0,
         "structure: bundle_count == len(bundles) == %d" % len(bundles),
         "declared %r" % bundle.get("bundle_count"))
    emit([b.get("asof") for b in bundles] == replay_sessions,
         "structure: bundle asof list equals the replay session list (membership)",
         "%r vs %r" % ([b.get("asof") for b in bundles], replay_sessions))
    emit(all(b.get("bundle_id") == "practice-pit-" + str(b.get("asof")) for b in bundles),
         "structure: bundle_id == practice-pit-<asof> for every bundle")
    emit(all(b.get("is_final_session") == (b.get("asof") == final_session) for b in bundles),
         "structure: is_final_session flag correct for every bundle")
    emit(bundle.get("excluded_sessions_count") == len(bundle.get("excluded_sessions") or []) ==
         len(set(snapshot_dates) - set(replay_sessions)),
         "structure: excluded sessions declared == snapshot sessions outside the replay set (%d)"
         % len(set(snapshot_dates) - set(replay_sessions)))
    emit(all(len(e.get("reason") or "") > 20 for e in bundle.get("excluded_sessions") or []),
         "structure: every excluded session carries a reason")

    total_cands = 0
    total_with_reveal = 0
    total_without_reveal = 0
    leaks = 0

    # ---------------------------------------------------------------- bundles
    for b in bundles:
        asof = b["asof"]
        is_final = bool(b["is_final_session"])
        cands = b.get("candidates") or []
        total_cands += len(cands)
        snap_rows = snap_cache.get(asof) or {}
        counts = collections.Counter()
        bad = collections.defaultdict(list)
        n_with = 0

        emit(b.get("candidate_count") == len(cands) and sorted(c["symbol"] for c in cands) == sorted(units)
             and len({c["symbol"] for c in cands}) == len(cands),
             "bundle %s: %d candidates, no duplicates, symbol set == frozen cohort" % (asof, len(cands)),
             "declared %r vs %d" % (b.get("candidate_count"), len(cands)))
        if not is_final:
            off = [c["symbol"] for c in cands if "asof_final_fields" in c]
            emit(not off, "bundle %s: no asof_final_fields block outside the final session" % asof, repr(off[:5]))

        for c in cands:
            sym = c["symbol"]
            tag = "%s/%s" % (asof, sym)

            # visible block -------------------------------------------------
            counts["visible"] += 1
            vis = c.get("visible") or {}
            if sorted(vis) != sorted(VISIBLE_FIELDS):
                bad["visible"].append("%s keys=%r" % (tag, sorted(vis)))
                continue
            row = next((r for r in (units[sym].get("replay") or []) if r.get("session") == asof), None)
            if row is None:
                bad["visible"].append("%s no replay row for this session" % tag)
                continue
            diffs = [f for f in VISIBLE_FIELDS
                     if not num_eq(vis.get(f), row.get(f))
                     or (isinstance(vis.get(f), list) != isinstance(row.get(f), list))
                     or (isinstance(vis.get(f), list) and sorted(vis[f]) != sorted(row.get(f) or []))]
            if diffs:
                bad["visible"].append("%s replay-row fields differ: %r" % (tag, diffs))
            srow = snap_rows.get(sym)
            if srow is None:
                bad["visible"].append("%s absent from the session snapshot" % tag)
            else:
                sdiffs = [f for f in ("px", "rs63_pp", "rs20_pp", "rvol20", "adtv_cr", "above50")
                          if not num_eq(vis.get(f), srow.get(f))]
                if sorted(as_list(vis.get("setups"))) != sorted(as_list(srow.get("setups"))):
                    sdiffs.append("setups")
                if str(srow.get("session")) != asof or sdiffs:
                    bad["visible"].append("%s snapshot row session=%r differs: %r"
                                          % (tag, srow.get("session"), sdiffs))

            # as-of-final block --------------------------------------------
            if "asof_final_fields" in c:
                counts["asof_final"] += 1
                aff = c["asof_final_fields"]
                if not is_final:
                    bad["asof_final"].append("%s carries asof_final_fields in a non-final bundle" % tag)
                if aff.get("label") != "as-of-final-session":
                    bad["asof_final"].append("%s label=%r" % (tag, aff.get("label")))
                for sub in ("metrics_cards", "histories_summary"):
                    if sub in aff and aff[sub].get("label") != "as-of-final-session":
                        bad["asof_final"].append("%s %s label=%r" % (tag, sub, aff[sub].get("label")))

            # bars ---------------------------------------------------------
            counts["bars"] += 1
            store_bars = {canon(x) for x in (ohlc.get("bars") or {}).get(sym, [])}
            bars = c.get("bars_visible") or []
            ts = [x.get("t") for x in bars]
            problems = []
            if not bars:
                problems.append("empty")
            if [t for t in ts if (t or "") > asof]:
                problems.append("after-asof=%r" % [t for t in ts if (t or "") > asof])
            if len(ts) != len(set(ts)):
                problems.append("duplicate-dates")
            if ts != sorted(ts):
                problems.append("unordered")
            notin = [t for t, x in zip(ts, bars) if canon(x) not in store_bars]
            if notin:
                problems.append("not-in-store=%r" % notin[:3])
            if problems:
                bad["bars"].append("%s %s" % (tag, ";".join(problems)))

            # events -------------------------------------------------------
            counts["events"] += 1
            src = cohort.get(sym) or {}
            late, untraceable = [], []
            for r in c.get("events_visible") or []:
                d, kind, fields = r.get("date"), r.get("kind"), r.get("fields") or {}
                av = r.get("available_at")
                if not d or d > asof or (av is not None and str(av)[:10] > asof):
                    late.append(r)
                    continue
                src = cohort.get(sym) or {}
                ok_row = False
                if kind == "EP_FILING":
                    ep = src.get("ep") or {}
                    ok_row = (ep.get("filing_day") == d
                              and set(fields) <= set(EP_FILING_FIELDS + EP_DAY_FIELDS)
                              and all(str_eq(fields[f], ep.get(f)) for f in fields)
                              and (not (set(fields) & set(EP_DAY_FIELDS))
                                   or str(ep.get("reacting_session") or "9999") <= asof))
                elif kind == "LISTING":
                    ok_row = (src.get("listing") or {}).get("listed") == d and not fields
                elif kind == "AVWAP_ANCHOR":
                    anc = src.get("avwapAnchor") or {}
                    ok_row = (anc.get("date") == d and anc.get("pre_window") is False
                              and all(str_eq(fields[k], anc.get(k)) for k in fields))
                elif kind in CATALYST_KIND_MAP.values():
                    for src_key, mapped in CATALYST_KIND_MAP.items():
                        if mapped != kind:
                            continue
                        for sr in (src.get("catalysts") or {}).get(src_key) or []:
                            if isinstance(sr, dict) and sr.get("date") == d and \
                                    all(str_eq(fields[f], sr.get(f)) for f in fields):
                                ok_row = True
                else:
                    for dr in src.get("deals") or []:
                        if dr.get("date") == d and dr.get("kind") == kind and \
                                str_eq(str(dr.get("available_at"))[:10], str(av)[:10]) and \
                                all(str_eq(fields[f], dr.get(f)) for f in fields):
                            ok_row = True
                if not ok_row:
                    untraceable.append({"kind": kind, "date": d})
            if late or untraceable:
                bad["events"].append("%s after-asof=%d untraceable=%r" % (tag, len(late), untraceable[:2]))

            # histories ----------------------------------------------------
            counts["histories"] += 1
            hv = c.get("histories_visible") or {}
            h_dates = hv.get("dates") or []
            src_dates = list(hist.get("dates") or [])
            symhist = (hist.get("symbols") or {}).get(sym) or {}
            idx = {d: i for i, d in enumerate(src_dates)}
            hprobs = []
            if [d for d in h_dates if d > asof]:
                hprobs.append("after-asof=%r" % [d for d in h_dates if d > asof][:3])
            if h_dates != sorted(h_dates) or not h_dates:
                hprobs.append("dates-not-ordered")
            for key, vals in (hv.get("series") or {}).items():
                s = symhist.get(key)
                if not isinstance(s, list) or not isinstance(vals, list) or len(vals) != len(h_dates):
                    hprobs.append("%s:shape" % key)
                    continue
                if any(not num_eq(a, s[idx[d]]) for d, a in zip(h_dates, vals) if d in idx) or \
                        any(d not in idx for d in h_dates):
                    hprobs.append("%s:value" % key)
            avs = hv.get("avwap_series")
            if avs:
                src_av = {p.get("date"): p.get("v") for p in (src.get("avwap") or [])}
                anc = src.get("avwapAnchor") or {}
                if [p for p in avs.get("entries") or [] if (p.get("date") or "") > asof] or \
                        any(not num_eq(p.get("v"), src_av.get(p.get("date"), "missing")) for p in avs.get("entries") or []) or \
                        anc.get("pre_window") is not False:
                    hprobs.append("avwap")
            if hprobs:
                bad["histories"].append("%s %s" % (tag, ",".join(hprobs[:4])))

            # metrics cross-check ------------------------------------------
            mxc = hv.get("metrics_rmv_crosscheck")
            if mxc:
                counts["metrics"] += 1
                rmv = symhist.get("rmv") or []
                rbd = ((metrics.get("symbols") or {}).get(sym) or {}).get("rmvByDate") or {}
                shared = [d for d in rbd if d <= asof and d in idx and rmv[idx[d]] is not None
                          and isinstance(rbd[d], dict) and rbd[d].get("v") is not None]
                mism = [d for d in shared if abs(float(rmv[idx[d]]) - float(rbd[d]["v"])) > 1e-9]
                if mxc.get("shared_dates_compared") != len(shared) or mism or mxc.get("mismatches"):
                    bad["metrics"].append("%s declared %r/%r recomputed %d/%d"
                                          % (tag, mxc.get("shared_dates_compared"), len(mxc.get("mismatches") or []),
                                             len(shared), len(mism)))

            # reveal -------------------------------------------------------
            counts["reveal"] += 1
            rev = c.get("reveal") or {}
            fwd_dates = [d for d in snapshot_dates if d > asof][:5]
            have_fwd = [d for d in fwd_dates if (snap_cache.get(d) or {}).get(sym) is not None
                        and (snap_cache[d][sym]).get("px") is not None]
            if rev.get("available"):
                n_with += 1
                out = rev.get("outcome") or {}
                rprobs = []
                if not have_fwd:
                    rprobs.append("available but the store has no forward row")
                if not rev.get("evidence_labels"):
                    rprobs.append("no evidence_labels")
                if rev.get("absent_reason") is not None:
                    rprobs.append("absent_reason set on an available reveal")
                for f in out.get("forward") or []:
                    if (f.get("session") or "") <= asof:
                        rprobs.append("forward session %r <= asof" % f.get("session"))
                    exp = (snap_cache.get(f.get("session")) or {}).get(sym)
                    if exp is None or not num_eq(f.get("px"), exp.get("px")):
                        rprobs.append("forward px %r != store" % f.get("session"))
                px0 = out.get("asof_px")
                fwd = out.get("forward") or []
                for k in (1, 3, 5):
                    key = "ret_%ds_pct" % k
                    if len(fwd) >= k and fwd[k - 1].get("px") is not None and px0:
                        exp = round((float(fwd[k - 1]["px"]) / float(px0) - 1.0) * 100.0, 2)
                        if out.get(key) is None or abs(float(out[key]) - exp) > 0.005:
                            rprobs.append("%s declared %r != recomputed %r" % (key, out.get(key), exp))
                    elif out.get(key) is not None:
                        rprobs.append("%s present without enough forward rows" % key)
                if rprobs:
                    bad["reveal"].append("%s %s" % (tag, ";".join(rprobs[:4])))
            else:
                aprobs = []
                if have_fwd:
                    aprobs.append("absent though the store carries %d forward row(s)" % len(have_fwd))
                if not isinstance(rev.get("absent_reason"), str) or len(rev.get("absent_reason") or "") < 10:
                    aprobs.append("no absent_reason")
                if aprobs:
                    bad["reveal"].append("%s %s" % (tag, ";".join(aprobs)))

            # forbidden keys -----------------------------------------------
            counts["forbidden"] += 1
            hits: list = []
            walk_keys({k: v for k, v in c.items() if k != "asof_final_fields"}, (), hits)
            if hits:
                bad["forbidden"].append("%s %r" % (tag, hits[:5]))

        # per-bundle aggregated PASS/FAIL lines
        for key, label in [
            ("visible", "visible: 7 contract fields, replay-row values, snapshot agreement (<= %s)" % asof),
            ("bars", "bars: <= %s, unique/ordered, verbatim from rts_ohlc.js" % asof),
            ("events", "events: dated <= %s (deals published by %s), traceable to rts_events.js" % (asof, asof)),
            ("histories", "histories: dates <= %s, series values identical to rts_histories.js" % asof),
            ("forbidden", "as-of-final keys absent from every visible-carrying block"),
        ]:
            ok = counts[key] > 0 and not bad[key]
            leaks += len(bad[key])
            emit(ok, "bundle %s %s [%d checked]" % (asof, label, counts[key]),
                 "%d issue(s): %s" % (len(bad[key]), " | ".join(bad[key][:3])))
        for key, label in [("asof_final", "asof_final_fields: final-session bundle only, labelled as-of-final-session"),
                           ("metrics", "histories metrics_rmv_crosscheck reproduced independently"),
                           ("reveal", "reveal: available iff the frozen tape carries forward rows; rets recomputed")]:
            if counts[key]:
                ok = not bad[key]
                leaks += len(bad[key])
                emit(ok, "bundle %s %s [%d checked]" % (asof, label, counts[key]),
                     "%d issue(s): %s" % (len(bad[key]), " | ".join(bad[key][:3])))

        declared = b.get("candidates_with_reveal")
        total_with_reveal += n_with
        total_without_reveal += len(cands) - n_with
        emit(declared == n_with and b.get("candidates_without_reveal") == len(cands) - n_with,
             "bundle %s: declared reveal counts match recomputation (%d with / %d without)"
             % (asof, n_with, len(cands) - n_with),
             "declared %r/%r" % (declared, b.get("candidates_without_reveal")))
        emit(b.get("availability") == ("available" if n_with else "visible_only_no_reveal"),
             "bundle %s: availability declared from bundle state (%s)"
             % (asof, "available" if n_with else "visible_only_no_reveal"),
             "found %r" % b.get("availability"))

    # -------------------------------------------------------------- manifest
    if MANIFEST_PATH.exists():
        man = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        emit(man.get("bundle_sha256") == sha256_bytes(raw) and man.get("bundle_bytes") == len(raw),
             "manifest: bundle_sha256 and bundle_bytes match the file on disk (%s)" % sha256_bytes(raw)[:16])
        emit(man.get("bundle_count") == len(bundles)
             and man.get("per_session_candidate_counts") == {b["asof"]: len(b["candidates"]) for b in bundles},
             "manifest: bundle_count and per-session candidate counts match")
        emit(man.get("candidates_with_reveal") == total_with_reveal
             and man.get("candidates_without_reveal") == total_without_reveal,
             "manifest: candidate reveal counts match (%d with / %d without)"
             % (total_with_reveal, total_without_reveal))
        emit(man.get("excluded_sessions_count") == len(man.get("excluded_sessions") or []) and
             all(len(e.get("reason") or "") > 20 for e in man.get("excluded_sessions") or []),
             "manifest: excluded sessions + reasons present (%d)" % len(man.get("excluded_sessions") or []))
        src_ok, src_detail = True, []
        for s in man.get("sources") or []:
            p = ROOT / s["path"]
            if p.is_file():
                if sha256_bytes(p.read_bytes()) != s["sha256"]:
                    src_ok = False
                    src_detail.append("%s sha256 changed" % s["path"])
            elif p.is_dir():
                n = len(list(p.glob("*.parquet")))
                if (s.get("files") is not None and n != s["files"]) or \
                        not (p / (str(s.get("last")) + ".parquet")).is_file():
                    src_ok = False
                    src_detail.append("%s dir mismatch (%d files)" % (s["path"], n))
            else:
                src_ok = False
                src_detail.append("%s missing" % s["path"])
        emit(src_ok, "manifest: every named source still matches its recorded sha256 / file count (%d sources)"
             % len(man.get("sources") or []), "; ".join(src_detail))
    else:
        emit(False, "manifest exists: %s" % MANIFEST_PATH)

    # ----------------------------------------------------------- determinism
    canon_bytes = (json.dumps(bundle, indent=1, ensure_ascii=False, allow_nan=False,
                              sort_keys=True) + "\n").encode("utf-8")
    emit(canon_bytes == raw, "determinism: the file on disk is canonical (sorted keys, indent=1, LF)")
    try:
        proc = subprocess.run([sys.executable, str(BUILDER), "--check"],
                              capture_output=True, text=True, cwd=str(ROOT), timeout=1800)
        out = (proc.stdout or "") + (proc.stderr or "")
        emit(proc.returncode == 0 and "CHECK PASS" in out and "CHECK FAIL" not in out,
             "determinism: build_practice_pit_bundle.py --check recomputes byte-identically",
             "exit=%d %r" % (proc.returncode, out.strip().splitlines()[-1:]))
    except Exception as exc:  # pragma: no cover
        emit(False, "determinism: builder --check could run", repr(exc))

    # --------------------------------------------------------------- summary
    print("")
    print("summary")
    print("  bundles                  : %d (asof %s .. %s)" % (len(bundles), bundles[0]["asof"], bundles[-1]["asof"]))
    print("  candidates               : %d total" % total_cands)
    print("  candidates with reveal   : %d" % total_with_reveal)
    print("  candidates without reveal: %d" % total_without_reveal)
    print("  excluded sessions        : %d (each with a reason)" % len(bundle.get("excluded_sessions") or []))
    print("  per-session candidates   : %s" % json.dumps({b["asof"]: len(b["candidates"]) for b in bundles}, sort_keys=True))
    print("  per-session reveal       : %s" % json.dumps({b["asof"]: b["candidates_with_reveal"] for b in bundles}, sort_keys=True))
    print("  per-session availability : %s" % json.dumps({b["asof"]: b["availability"] for b in bundles}, sort_keys=True))
    print("  leak assertions failed   : %d" % leaks)
    print("  checks passed            : %d" % len(passes))
    print("  checks failed            : %d" % len(failures))
    if failures:
        print("")
        print("FAILURES")
        for f in failures:
            print("  - %s" % f)
        print("")
        print("RESULT: FAIL - %d failure(s), %d leak assertion(s)" % (len(failures), leaks))
        return 1
    print("")
    print("RESULT: PASS - 0 leaks (%d checks, 0 failures) across %d bundles / %d candidates"
          % (len(passes), len(bundles), total_cands))
    return 0


if __name__ == "__main__":
    sys.exit(main())
