"""Prepare/import structured, session-bound SatMaps stock and theme analysis.

The local engine remains authoritative for selection. This file only prepares
evidence for an optional model review and validates its structured response.
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone

H = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.dirname(H)
DATA = os.path.join(WEB, "public", "data")
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))) if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path else None  # fable: safe_path interpreters skip the script dir
from atomic_io import write_text_atomic
REQUEST_PATH = os.path.join(DATA, "advisor_analysis_request.json")
OUT_PATH = os.path.join(DATA, "advisor_analysis.json")
MODEL_DEFAULT = os.environ.get("SATMAPS_PI_MODEL") or "xai/grok-4.7"
PI_DEFAULT = os.environ.get("SATMAPS_PI") or (r"C:\Users\satta\AppData\Roaming\npm\pi.cmd" if os.name == "nt" else "pi")
TIMEFRAMES = {"1W", "1D", "4H", "1H", "15M"}
REVIEW_EXAMPLES = {"PETRONET", "SYRMA"}


def _safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(k): _safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(v) for v in value]
    return value


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _stock_eligible(row):
    decision = row.get("selection") or {}
    quality = decision.get("quality") or {}
    return ((decision.get("status") == "READY" and decision.get("eligible") is True)
            or (decision.get("status") == "WATCH" and quality.get("eligible") is True))


def _stock_record(sym, row, readings, today, ep, ipo, *, review_only=False, chart_rows=(), refs=()):
    decision = row.get("selection") or {}
    reading = (readings.get("stocks") or {}).get(sym)
    # today_slice.json rows are keyed by "s" (no "kind"/"sym"); the old lookup never matched.
    daily = next((x for x in (today.get("rows") or []) if x.get("s") == sym), None)
    ep_rows = [x for x in (ep.get("recent") or []) if x.get("sym") == sym or x.get("s") == sym]
    ipo_rows = [x for x in (ipo.get("items") or []) if x.get("s") == sym]
    chart_tfs = sorted({x["timeframe"] for x in chart_rows})
    own_refs = list(refs) + [x["id"] for x in chart_rows]
    chart_evidence = [{k: row[k] for k in ("id", "timeframe", "session", "capturedAt", "providerLabel", "coverageNote", "sha256") if k in row}
                      for row in chart_rows]
    return _safe({
        "symbol": sym, "reviewOnly": review_only,
        "selectionStatus": decision.get("status", "UNKNOWN"),
        "selectionEligible": decision.get("eligible") is True,
        "qualityEligible": ((decision.get("quality") or {}).get("eligible") is True),
        "selectionReasons": decision.get("reasons") or [],
        "specialist": {k: row.get(k) for k in ("light", "status", "th", "ind", "owner", "tags", "why", "adr", "adtv", "rs", "tp", "leader", "plan", "plans", "bucket") if k in row},
        "sharedSelection": decision,
        "readings": reading,
        "todayMetrics": daily,
        "epEvents": ep_rows,
        "ipoEvents": ipo_rows,
        "inputMode": "chart-reviewed" if chart_tfs else "metric-only",
        "chartTimeframes": chart_tfs,
        "chartEvidence": chart_evidence,
        "evidenceRefs": own_refs,
    })


def _missing_theme_inputs(row):
    win = row.get("win") or {}
    return [f"{k}.{field}" for k in ("1D", "1M") for field in ("tw", "lead", "upPct")
            if not _finite((win.get(k) or {}).get(field))]


def _rank_themes(rows, n=5):
    """Top n themes and the basis used. Prefer win.1M.tw (cap/turnover-weighted); use the 1M median only
    when no theme carries a finite tw (a snapshot that group_weights.enrich never touched). The two are
    never mixed inside one ranking."""
    def one_m(r, field):
        v = ((r.get("win") or {}).get("1M") or {}).get(field)
        return float(v) if _finite(v) else None
    weighted = [(r, one_m(r, "tw")) for r in rows if one_m(r, "tw") is not None]
    if weighted:
        field, basis, missing, ranked = "tw", "turnover-weighted 1M return (win.1M.tw)", False, weighted
    else:
        field, basis, missing = "median", "available 1M median; not weighted ranking", True
        ranked = [(r, one_m(r, "median")) for r in rows if one_m(r, "median") is not None]
    ranked.sort(key=lambda p: (-p[1], str(p[0].get("name", ""))))
    return [r for r, _ in ranked[:n]], dict(field=field, basis=basis, missingWeighted=missing)


def _theme_record(kind, row, basis, refs):
    # win[k].tw/lead/upPct come from group_weights.enrich() (build_today.py base). Report only what is truly absent.
    metrics = {k: row.get(k) for k in (
        "sector", "ind", "count", "state", "turnoverCr", "volumeX", "vsMarket1M", "rel",
        "win", "concentration", "reactor", "reactorN", "reactorMax", "surgeN", "surgeAccum", "surgeDist", "surge5N", "members"
    ) if k in row}
    return _safe({"key": f"{kind}:{row['name']}", "name": row["name"], "kind": kind,
                  "selectionBasis": basis, "metrics": metrics,
                  "missingInputs": _missing_theme_inputs(row),
                  "inputMode": "metric-only", "chartTimeframes": [], "evidenceRefs": list(refs)})


def build_request(sources, charts=()):
    """Build deterministic request data; no network/LLM calls occur here."""
    S = sources.get("setups") or {}
    session = S.get("session")
    source_sessions = {name: (doc or {}).get("session") for name, doc in sources.items() if name in {"setups", "readings", "today_slice", "ep", "ipo"}}
    mismatches = {k: v for k, v in source_sessions.items() if not v or v != session}
    if not session or mismatches:
        return {"schemaVersion": "satmaps-advisor-request-1", "status": "stale", "session": session,
                "sourceSessions": source_sessions, "mismatches": mismatches, "inputId": None, "request": None}

    refs = [f"{name}:{source_sessions[name]}" for name in ("setups", "readings", "today_slice", "ep", "ipo")]
    chart_map = {}
    valid_charts = []
    for chart in charts or ():
        if not isinstance(chart, dict):
            raise ValueError("chart manifest rows must be objects")
        sym, tf, cid, path = chart.get("symbol"), chart.get("timeframe"), chart.get("id"), chart.get("path")
        if not all(isinstance(v, str) and v.strip() for v in (sym, tf, cid, path)) or tf not in TIMEFRAMES:
            raise ValueError("chart manifest needs id, symbol, supported timeframe, and path")
        if chart.get("session") != session or not isinstance(chart.get("capturedAt"), str):
            raise ValueError(f"chart {cid} must declare the current session and capture timestamp")
        try:
            captured = datetime.fromisoformat(chart["capturedAt"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"chart {cid} has an invalid capturedAt timestamp") from exc
        if captured.tzinfo is None:
            raise ValueError(f"chart {cid} capturedAt must include a timezone")
        image = Path(path).expanduser().resolve()
        if not image.is_file():
            raise ValueError(f"chart image does not exist: {image}")
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        if chart.get("sha256") and chart["sha256"] != digest:
            raise ValueError(f"chart {cid} sha256 does not match image bytes")
        row = {**chart, "path": str(image), "sha256": digest}
        valid_charts.append(row)
        chart_map.setdefault(sym, []).append(row)

    all_stocks = S.get("stocks") or {}
    included = sorted(sym for sym, row in all_stocks.items() if _stock_eligible(row))
    included.extend(sorted((sym for sym in REVIEW_EXAMPLES if sym in all_stocks and sym not in included)))
    stock_records = {}
    for sym in included:
        review_only = not _stock_eligible(all_stocks[sym])
        stock_records[sym] = _stock_record(sym, all_stocks[sym], sources["readings"], sources["today_slice"],
                                           sources["ep"], sources["ipo"], review_only=review_only,
                                           chart_rows=chart_map.get(sym, ()), refs=refs)

    theme_groups = sources["today_slice"].get("groups") or {}
    themes = {k: list(v or []) for k, v in theme_groups.items() if k in {"theme", "industry"}}
    top_theme_rows, rank = _rank_themes(themes.get("theme", []))
    eligible_symbols = {s for s in included if not stock_records[s]["reviewOnly"]}
    focus_names = set()
    for sym in eligible_symbols | (REVIEW_EXAMPLES & set(included)):
        row = all_stocks[sym]
        focus_names.update(x for x in (row.get("th"), row.get("ind")) if isinstance(x, str) and x)
    review_names = {x for sym in (REVIEW_EXAMPLES & set(included)) for x in (all_stocks[sym].get("th"), all_stocks[sym].get("ind")) if isinstance(x, str) and x}
    requested_groups = {}
    for r in top_theme_rows:
        requested_groups["theme:" + r["name"]] = _theme_record("theme", r, "top 5 by " + rank["basis"], refs)
    for kind, rows in themes.items():
        for r in rows:
            name = r.get("name")
            owner_example = name in {"Industrial Products", "LPG/CNG/PNG/LNG Supplier"}
            if name in focus_names or owner_example:
                basis = "eligible focus member" if name in focus_names and name not in review_names else "owner-requested review example" if name in review_names else "owner-requested context example"
                requested_groups[f"{kind}:{name}"] = _theme_record(kind, r, basis, refs)

    source_meta = {"sessions": source_sessions, "refs": refs, "chartCount": len(valid_charts),
                   "missingWeightedThemeInputs": rank["missingWeighted"], "themeRankField": rank["field"]}
    request_body = {"session": session, "sourceMeta": source_meta, "stocks": stock_records,
                    "themes": {"topByOneMonthReturn": {"basis": rank["basis"], "rankField": rank["field"],
                                                       "groups": [r["name"] for r in top_theme_rows]},
                               "selected": requested_groups},
                    "charts": valid_charts,
                    "instructions": [
                        "Use only supplied metrics and attached chart images; cite evidenceRefs.",
                        "Do not claim visual review for metric-only entities or unseen timeframes.",
                        "Keep specialist and shared selection states separate. Never promote a non-READY shared decision or issue an order.",
                        "State conflicts, missing confirmations, and next checks. No win probabilities or invented price levels.",
                        "For themes, state the ranking basis in themes.topByOneMonthReturn and disclose any weighted inputs listed in missingInputs."
                    ]}
    canonical = json.dumps(request_body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    input_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
    request_body["inputId"] = input_id
    return {"schemaVersion": "satmaps-advisor-request-1", "status": "ready", "session": session,
            "sourceSessions": source_sessions, "mismatches": {}, "inputId": input_id, "request": request_body}


def validate_response(response, request):
    if not isinstance(response, dict) or response.get("inputId") != request.get("inputId"):
        raise ValueError("response inputId does not match current request")
    requested_stocks = request.get("stocks", {})
    requested_themes = request.get("themes", {}).get("selected", {})
    allowed = {"stocks": requested_stocks, "themes": requested_themes}
    out = {"stocks": {}, "themes": {}}
    for section, candidates in allowed.items():
        received = response.get(section, {})
        if not isinstance(received, dict) or set(received) - set(candidates):
            raise ValueError(f"response contains invalid {section} keys")
        for key, rec in received.items():
            if not isinstance(rec, dict):
                raise ValueError(f"{section}.{key} must be an object")
            for field in ("summary", "thesis"):
                if not isinstance(rec.get(field), str) or not rec[field].strip():
                    raise ValueError(f"{section}.{key}.{field} is required")
            for field in ("supportingEvidence", "conflicts", "missingConfirmations", "nextChecks"):
                vals = rec.get(field)
                if not isinstance(vals, list) or any(not isinstance(x, str) for x in vals):
                    raise ValueError(f"{section}.{key}.{field} must be a string list")
            refs = rec.get("evidenceRefs")
            entity_refs = set(candidates[key].get("evidenceRefs", []))
            if not isinstance(refs, list) or not refs or any(x not in entity_refs for x in refs):
                raise ValueError(f"{section}.{key} has unknown evidence references")
            times = rec.get("timeframes")
            if not isinstance(times, dict) or set(times) - set(candidates[key].get("chartTimeframes", [])) or any(not isinstance(v, str) for v in times.values()):
                raise ValueError(f"{section}.{key} claims a timeframe without an attached chart")
            chart_ids = {x["timeframe"]: x["id"] for x in candidates[key].get("chartEvidence", [])}
            if any(chart_ids.get(tf) not in refs for tf in times):
                raise ValueError(f"{section}.{key} timeframe analysis must cite its chart evidence")
            if any(ref in {x["id"] for x in candidates[key].get("chartEvidence", [])} and ref not in {chart_ids[tf] for tf in times}
                   for ref in refs):
                raise ValueError(f"{section}.{key} cites a chart without a matching timeframe observation")
            limits = {"summary": 360, "thesis": 700, "supportingEvidence": 8, "conflicts": 8,
                      "missingConfirmations": 8, "nextChecks": 8}
            for field, limit in limits.items():
                value = rec[field]
                items = value if isinstance(value, list) else [value]
                if len(items) > limit if isinstance(value, list) else len(value) > limit:
                    raise ValueError(f"{section}.{key}.{field} exceeds its length limit")
            if any(len(text) > 360 for field in ("supportingEvidence", "conflicts", "missingConfirmations", "nextChecks") for text in rec[field]):
                raise ValueError(f"{section}.{key} detail text exceeds its length limit")
            if any(len(value) > 360 for value in times.values()):
                raise ValueError(f"{section}.{key} timeframe text exceeds its length limit")
            out[section][key] = _safe({k: rec.get(k) for k in ("summary", "thesis", "supportingEvidence", "conflicts", "missingConfirmations", "nextChecks", "timeframes", "evidenceRefs")})
        if set(received) != set(candidates):
            raise ValueError(f"response is missing requested {section} analyses")
    return out


def build_output(response, request, *, runner, model, generated_at):
    clean = validate_response(response, request)
    def enrich(rows, candidates):
        return {key: {**value, "provenance": {"inputMode": "chart-reviewed" if value["timeframes"] else "metric-only",
                                               "chartEvidence": [{**x, "reviewed": x["timeframe"] in value["timeframes"]} for x in candidates[key].get("chartEvidence", [])],
                                               "evidenceRefs": value["evidenceRefs"],
                                               "timeframes": sorted(value["timeframes"]),
                                               "model": model, "runner": runner,
                                               "session": request["session"], "generatedAt": generated_at,
                                               "inputId": request["inputId"]}}
                for key, value in rows.items()}
    stocks = enrich(clean["stocks"], request["stocks"])
    themes = enrich(clean["themes"], request["themes"]["selected"])
    modes = {x["provenance"]["inputMode"] for x in [*stocks.values(), *themes.values()]}
    return {"schemaVersion": "satmaps-advisor-analysis-1", "status": "ready", "session": request["session"],
            "generatedAt": generated_at, "model": model, "runner": runner, "inputId": request["inputId"],
            "inputMode": "mixed" if len(modes) > 1 else next(iter(modes), "metric-only"),
            "stocks": stocks, "themes": themes,
            "uncalibrated": True, "notAnOrder": True}


def revalidate_request(stored, sources):
    charts = (stored.get("request") or {}).get("charts") or []
    try:
        current = build_request(sources, charts=charts)
    except ValueError as exc:
        raise ValueError("prepared request is stale; run --prepare again before run/import") from exc
    if current.get("status") != "ready" or current.get("inputId") != stored.get("inputId"):
        raise ValueError("prepared request is stale; run --prepare again before run/import")
    return current


def _read_sources():
    names = ("setups", "readings", "today_slice", "ep", "ipo")
    return {name: json.load(open(os.path.join(DATA, name + ".json"), encoding="utf-8")) for name in names}


def _write(path, value):
    write_text_atomic(path, json.dumps(_safe(value), ensure_ascii=False, indent=1, allow_nan=False) + "\n")


def _pending(request):
    if request["status"] != "ready":
        return {"schemaVersion": "satmaps-advisor-analysis-1", "status": request["status"], "session": request.get("session"),
                "generatedAt": None, "model": None, "runner": None, "inputId": None, "stocks": {}, "themes": {},
                "reason": "Input data sessions do not match; analysis not generated."}
    modes = {x["inputMode"] for x in [*request["request"]["stocks"].values(), *request["request"]["themes"]["selected"].values()]}
    available = "mixed" if len(modes) > 1 else next(iter(modes), "metric-only")
    return {"schemaVersion": "satmaps-advisor-analysis-1", "status": "pending", "session": request["session"],
            "generatedAt": None, "model": None, "runner": None, "inputId": request["inputId"],
            "inputMode": "pending", "availableEvidenceMode": available, "stocks": {}, "themes": {},
            "reason": "No structured model response imported for this input yet."}


PROMPT = """Analyze the JSON request on stdin. Return JSON only with inputId copied exactly and `stocks` and `themes` maps keyed only by request keys. Each returned entity must contain nonempty `summary`, `thesis`, arrays `supportingEvidence`, `conflicts`, `missingConfirmations`, `nextChecks`, a `timeframes` object using only attached chart timeframes, and `evidenceRefs` copied from that entity's allowed refs. Do not make up price levels, win probabilities, claims of chart review, or orders. Keep the shared selection decision independent and never promote a non-READY decision. Use the supplied theme ranking basis. When a theme lists missingInputs or sourceMeta.missingWeightedThemeInputs is true, state that limitation and do not infer the missing weighted fields. Keep text concise and specific. This is uncalibrated analysis, not a trading instruction."""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prepare", action="store_true", help="write a current request and pending output; never calls a model")
    ap.add_argument("--charts", help="JSON chart-attachment manifest")
    ap.add_argument("--import", dest="import_path", help="validate and import a structured JSON response")
    ap.add_argument("--runner", default="manual")
    ap.add_argument("--model", default="unknown")
    ap.add_argument("--run", action="store_true", help="invoke Pi once using the prepared request")
    args = ap.parse_args(argv)
    if args.prepare:
        charts = json.load(open(args.charts, encoding="utf-8-sig")) if args.charts else []
        req = build_request(_read_sources(), charts)
        _write(REQUEST_PATH, req)
        _write(OUT_PATH, _pending(req))
        print("request", req["status"], req.get("inputId"), len((req.get("request") or {}).get("stocks", {})), "stocks")
        return 0 if req["status"] == "ready" else 2
    if args.import_path:
        req = json.load(open(REQUEST_PATH, encoding="utf-8"))
        if req.get("status") != "ready":
            raise ValueError("no current ready request to import")
        revalidate_request(req, _read_sources())
        response = json.load(open(args.import_path, encoding="utf-8"))
        result = build_output(response, req["request"], runner=args.runner, model=args.model,
                              generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        _write(OUT_PATH, result)
        print("imported", len(result["stocks"]), "stocks and", len(result["themes"]), "themes")
        return 0
    if args.run:
        req = json.load(open(REQUEST_PATH, encoding="utf-8"))
        if req.get("status") != "ready":
            raise ValueError("no current ready request to run")
        revalidate_request(req, _read_sources())
        image_paths = [os.path.abspath(x["path"]) for x in req["request"].get("charts", [])]
        same_dir = bool(image_paths) and len({os.path.dirname(x) for x in image_paths}) == 1
        image_args = ["@" + (os.path.basename(x) if same_dir else x.replace("\\", "/")) for x in image_paths]
        run_cwd = os.path.dirname(image_paths[0]) if same_dir else WEB
        proc = subprocess.run([PI_DEFAULT, "--print", "--no-session", "--no-extensions", "--no-mcp", "--no-skills",
                               "--no-prompt-templates", "--no-tools", "--model", MODEL_DEFAULT,
                               "--exclude-tools", "*", *image_args, PROMPT],
                              input=json.dumps({"inputId": req["inputId"], **req["request"]}, ensure_ascii=False),
                              cwd=run_cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        text = proc.stdout.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
        i, j = text.find("{"), text.rfind("}")
        if proc.returncode or i < 0 or j < i:
            raise RuntimeError("Pi did not return a structured response")
        response = json.loads(text[i:j + 1])
        result = build_output(response, req["request"], runner="pi", model=MODEL_DEFAULT,
                              generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        _write(OUT_PATH, result)
        print("generated", len(result["stocks"]), "stocks and", len(result["themes"]), "themes")
        return 0
    ap.error("choose --prepare, --import RESPONSE.json, or --run")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
