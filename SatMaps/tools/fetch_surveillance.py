# -*- coding: utf-8 -*-
"""Ingest the NSE surveillance lists (ASM / ESM / GSM) into one declared data artifact.

Attribution-ID: attr-satmaps-surveillance-ingest-20260921-301

Sources (all verified live with curl on 2026-09-21; see the header note below):

  ASM  https://www.nseindia.com/api/reportASM?index=all
       JSON: {"longterm": {"data": [rows]}, "shortterm": {"data": [rows]}}
       rows carry: symbol, asmTime, asmSurvIndicator, survCode, survDesc, companyName, isin
  ESM  https://www.nseindia.com/api/reportESM?index=all
       JSON list; rows carry: symbol, esmTime, esmSurvIndicator, survCode, survDesc
  GSM  https://www.nseindia.com/api/reportGSM?index=all
       JSON list; rows carry: symbol, gsmTime, gsmStage, survCode, survDesc

REQUEST HEADERS (exact, verified 2026-09-21):
  * A browser User-Agent is REQUIRED. A bare curl (default UA `curl/x.y`) times out with 0
    bytes; `-A "Mozilla/5.0"` alone returns 200. No cookies, referer or session are needed.
  * Accept: application/json is sent and accepted (the endpoint answers application/json).
  The nsearchives.nseindia.com CSV fallbacks probed on 2026-09-21 all returned 404
  (content/fo/asm_stocks.csv, content/fo/gsm_stocks.csv, content/equities/esm-latest.csv,
  content/equities/asm_stocks.csv, content/equities/gsm_stocks.csv, LTASM.csv). The
  /api/report* endpoints above are the live source.

OUTPUT ARTIFACT (design/data/surveillance_asm_esm.json), exact shape:
  {"asof": <statement date verbatim from the source>,
   "fetched_at": <ISO-8601 UTC>,
   "sources": [{"name": "ASM", "url": "...", "http_status": 200}, ...],
   "lists": {"ASM": ["SYM", ...], "ESM": [...], "GSM": [...]},
   "stages": {"ASM": {"SYM": "<asmSurvIndicator verbatim>"}, "GSM": {"SYM": "<gsmStage verbatim>"}},
   "stageNum": {"ASM": {"SYM": 2}, "GSM": {"SYM": 4}},      # normalised integer; omitted when ambiguous
   "survCode": {"ASM": {"SYM": "<survCode verbatim>"}, "GSM": {...}},
   "refresh_note": "..."}
  `lists` is unchanged (back-compat for build_theme_matrix.py / build_rts_data.py). `stages` (W2/F5) carries
  the raw stage strings; `stageNum` the integer where it is unambiguous. GSM caveat: for the combined NSE
  categories (survCode 'ESM I & GSM 0 (36)', 'IBC I & GSM 0 (58)', ...) the raw gsmStage is the Roman
  numeral of the category CODE (36 -> 'XXXVI', 58 -> 'LVIII'), NOT a GSM stage. gsm_stage_num() therefore reads
  the stage from survDesc/survCode and never from such a raw value.

HONESTY RULES:
  * symbols: trimmed, uppercased, deduped, sorted. Nothing else is applied.
  * dates: VERBATIM from the source (NSE writes '21-Sep-2026'; GSM carries
    '21-Sep-2026 08:04:02'). The artifact's `asof` is the latest statement DATE present
    across the fetched lists, kept as the source string (never re-formatted to ISO).
  * a list that cannot be fetched or parsed is NOT written into `lists`; its `sources`
    entry keeps the real http_status and `refresh_note` names the failure. A partial
    fetch writes the artifact and exits 2; a total failure writes nothing and exits 1.
  * no value is invented. An endpoint that answers a bot wall / empty list is a FAILURE
    for that list, never an empty list.

--from-dir <dir> reads fixtures instead of the network (used by
tools/test_surveillance_ingest.cjs). It looks for <dir>/asm.json|asm.csv, esm.*, gsm.*,
applies the same parsers and the same normalization, and records url='file:<path>' with
http_status=None so a fixture source can never be mistaken for a live fetch.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACT = ROOT / "design" / "data" / "surveillance_asm_esm.json"

NSE_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
HEADERS = {"User-Agent": NSE_UA, "Accept": "application/json"}

ENDPOINTS = {
    "ASM": "https://www.nseindia.com/api/reportASM?index=all",
    "ESM": "https://www.nseindia.com/api/reportESM?index=all",
    "GSM": "https://www.nseindia.com/api/reportGSM?index=all",
}
LIST_ORDER = ("ASM", "ESM", "GSM")

# Date grammar NSE uses in these payloads. Used ONLY to order statement dates; the date
# that lands in the artifact is the verbatim source string.
_SRC_DATE_FORMATS = ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y", "%Y-%m-%d")

REFRESH_NOTE = (
    "regenerate: python tools/fetch_surveillance.py (NSE api/report{ASM,ESM,GSM} endpoints; "
    "browser User-Agent header required, no cookies). Statement dates are verbatim from the "
    "source, never re-formatted; symbols are trimmed/uppercased/deduped/sorted at ingest. "
    "Display-only: the desk renders a listed symbol as 'surveillance state: X'; it never "
    "ranks, filters or scores."
)


def normalize_symbols(values) -> list:
    """Trim, uppercase, drop empties, dedupe, sort. The only transformation applied."""
    out = set()
    for v in values:
        if v is None:
            continue
        s = str(v).strip().upper()
        if s:
            out.add(s)
    return sorted(out)


def parse_source_date(s: str):
    """Parse a source date string for ORDERING only. Returns datetime or None."""
    t = str(s).strip()
    for fmt in _SRC_DATE_FORMATS:
        try:
            return datetime.strptime(t, fmt)
        except ValueError:
            continue
    return None


def date_token(s: str) -> str:
    """The date part of a source date/time string, kept verbatim ('21-Sep-2026 08:04:02'
    -> '21-Sep-2026'; '20-Sep-2026' -> '20-Sep-2026')."""
    return str(s).strip().split(" ")[0]


def statement_date(rows, key: str):
    """Latest statement date present in the rows, verbatim. None when the rows carry none."""
    seen = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        v = r.get(key)
        if v is None or not str(v).strip():
            continue
        seen.append(str(v).strip())
    if not seen:
        return None
    parsed = [(parse_source_date(v), v) for v in seen]
    dated = [(p, v) for p, v in parsed if p is not None]
    if dated:
        dated.sort(key=lambda pv: pv[0])
        return date_token(dated[-1][1])
    return date_token(seen[0])


def _rows_of(obj):
    """Tolerant row extraction: NSE ASM answers a dict of sections, the others answer a
    plain list. Anything else carries no rows."""
    if isinstance(obj, list):
        return [r for r in obj if isinstance(r, dict)]
    if isinstance(obj, dict):
        out = []
        for v in obj.values():
            if isinstance(v, dict) and isinstance(v.get("data"), list):
                out.extend(r for r in v["data"] if isinstance(r, dict))
            elif isinstance(v, list):
                out.extend(r for r in v if isinstance(r, dict))
        return out
    return []


def parse_json_payload(name: str, obj):
    """(symbols_raw, date_verbatim) from one /api/report* payload. Raises ValueError when
    the payload carries no symbol rows - a zero-symbol surveillance list is a failure."""
    rows = _rows_of(obj)
    date_key = {"ASM": "asmTime", "ESM": "esmTime", "GSM": "gsmTime"}[name]
    syms = [r.get("symbol") for r in rows]
    if not any(str(s).strip() for s in syms if s is not None):
        raise ValueError(f"{name}: payload carries no symbol rows")
    return syms, statement_date(rows, date_key)


_ROMAN = re.compile(r"^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$")
_ROMAN_VAL = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def _numeral(tok):
    """'IV' -> 4, '2' -> 2, '0' -> 0; None when the token is neither a valid Roman numeral nor digits."""
    tok = str(tok).strip().upper()
    if tok.isdigit():
        return int(tok)
    if not tok or not _ROMAN.match(tok):
        return None
    total = 0
    for i, ch in enumerate(tok):
        v = _ROMAN_VAL[ch]
        total += -v if i + 1 < len(tok) and _ROMAN_VAL[tok[i + 1]] > v else v
    return total


def asm_stage_num(raw):
    """Integer ASM stage from the verbatim asmSurvIndicator ('Stage II', 'LT-ASM Stage 2', 'Stage IV') or None."""
    if raw is None:
        return None
    s = str(raw).strip()
    m = re.search(r"stage\s*[-:]?\s*([IVXLC]+|\d+)\b", s, re.I) or re.fullmatch(r"\s*([IVXLC]+|\d+)\s*", s, re.I)
    return _numeral(m.group(1)) if m else None


_GSM_DESC = (
    re.compile(r"Graded Surveillance Measure\s*-\s*Stage\s+([IVXLC]+|\d+)\b", re.I),
    re.compile(r"\bGSM\s+stage\s+([IVXLC]+|\d+)\b", re.I),      # 'GSM stage IV and IBC ...', 'ESM Stage I and GSM Stage 0'
)


def gsm_stage_num(raw, surv_code=None, surv_desc=None):
    """Integer GSM stage (0 = shortlisted, no stage yet) or None when it cannot be read unambiguously.
    survDesc/survCode decide; the raw gsmStage is trusted only for a plain 'GSM - N (n)' row."""
    desc, code = str(surv_desc or ""), str(surv_code or "")
    for rx in _GSM_DESC:
        m = rx.search(desc)
        if m:
            return _numeral(m.group(1))
    if re.search(r"Shortlisted under Graded Surveillance Measure", desc, re.I):
        return 0
    m = re.match(r"\s*GSM\s*-\s*([IVXLC]+|\d+)\s*\(", code, re.I)
    if m:
        return _numeral(m.group(1))
    if re.match(r"\s*GSM\b", code, re.I) and raw is not None:   # plain GSM row with no parseable code: raw is the stage
        return _numeral(raw)
    return None


def extract_stages(name: str, obj) -> dict:
    """{SYMBOL: {'raw': <verbatim stage string>, 'num': int|None, 'survCode': str|None}} for ASM / GSM payloads.
    Other lists carry no stage map. A symbol present twice (ASM long-term + short-term) keeps the higher stage."""
    if name not in ("ASM", "GSM"):
        return {}
    key = "asmSurvIndicator" if name == "ASM" else "gsmStage"
    out = {}
    for r in _rows_of(obj):
        sym = str(r.get("symbol") or "").strip().upper()
        raw = r.get(key)
        if not sym or raw is None or not str(raw).strip():
            continue
        num = (asm_stage_num(raw) if name == "ASM"
               else gsm_stage_num(raw, r.get("survCode"), r.get("survDesc")))
        rec = {"raw": str(raw).strip(), "num": num, "survCode": (str(r["survCode"]).strip() if r.get("survCode") else None)}
        prev = out.get(sym)
        if prev is None or (num is not None and (prev["num"] is None or num > prev["num"])):
            out[sym] = rec
    return out


def surveillance_hazards(doc, sym):
    """(hazard tokens, reason strings) for one symbol from the artifact. Tokens use build_setups' vocabulary:
    'ASM<n>' (n >= 2 blocks, 1 flags) and 'GSM' (any GSM list membership blocks, as before). ASM stage 1 is a flag only.
    A name on the ASM list whose stage is unknown yields a reason but no token (it cannot be blocked on a guess)."""
    sym = str(sym).strip().upper()
    lists, stages, nums = (doc.get("lists") or {}), (doc.get("stages") or {}), (doc.get("stageNum") or {})
    tokens, reasons = [], []
    if sym in (lists.get("ASM") or []):
        raw, n = (stages.get("ASM") or {}).get(sym), (nums.get("ASM") or {}).get(sym)
        if isinstance(n, int) and n >= 1:
            tokens.append(f"ASM{n}")
            reasons.append(f"ASM stage {n} ({raw}){' - blocked' if n >= 2 else ' - flag only'}")
        else:
            reasons.append("on the ASM list, stage not in the feed")
    if sym in (lists.get("GSM") or []):
        raw, n = (stages.get("GSM") or {}).get(sym), (nums.get("GSM") or {}).get(sym)
        tokens.append("GSM")
        reasons.append(f"GSM stage {n} - blocked" if isinstance(n, int) else f"GSM list (stage unreadable, raw {raw!r}) - blocked")
    return tokens, reasons


def parse_csv_payload(name: str, text: str):
    """(symbols_raw, date_verbatim) from a CSV with a symbol column and optionally a
    date/time column (fixture path; also tolerates any future NSE CSV archive)."""
    reader = csv.reader(io.StringIO(text))
    rows = [r for r in reader if any(str(c).strip() for c in r)]
    if not rows:
        raise ValueError(f"{name}: CSV carries no rows")
    header = [str(c).strip().lower() for c in rows[0]]
    sym_col = next((i for i, h in enumerate(header) if "symbol" in h), None)
    if sym_col is None:
        raise ValueError(f"{name}: CSV has no symbol column (header: {rows[0]})")
    date_col = next((i for i, h in enumerate(header) if "date" in h or "time" in h), None)
    syms = [r[sym_col] for r in rows[1:] if sym_col < len(r)]
    date = None
    if date_col is not None:
        for r in rows[1:]:
            if date_col < len(r) and str(r[date_col]).strip():
                date = date_token(r[date_col])
                break
    if not any(str(s).strip() for s in syms if s is not None):
        raise ValueError(f"{name}: CSV carries no symbol rows")
    return syms, date


def _load_one(name: str, url: str, timeout: int, retries: int):
    """HTTP GET, decoded as JSON. Returns (status, body_bytes_or_None, error_or_None)."""
    last_err = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read(), None
        except urllib.error.HTTPError as e:
            return e.code, (e.read() if hasattr(e, "read") else None), f"HTTP {e.code}"
        except Exception as e:  # URLError, timeout, reset, ...
            last_err = f"{type(e).__name__}: {e}"
            if attempt < retries:
                time.sleep(2)
    return 0, None, last_err


def collect(name: str, *, from_dir: Path | None, timeout: int, retries: int) -> dict:
    """Fetch + parse one list. Never raises: failures come back as entry['error']."""
    entry = {"name": name, "url": ENDPOINTS[name], "http_status": None,
             "symbols": None, "date": None, "error": None}

    if from_dir is not None:
        src = None
        for ext in ("json", "csv"):
            p = Path(from_dir) / f"{name.lower()}.{ext}"
            if p.exists():
                src = p
                break
        if src is None:
            entry["url"] = f"file:{from_dir}/{name.lower()}.json|.csv"
            entry["error"] = "no fixture file"
            return entry
        entry["url"] = f"file:{src}"
        try:
            text = src.read_text(encoding="utf-8")
            if src.suffix.lower() == ".json":
                payload = json.loads(text)
                syms, date = parse_json_payload(name, payload)
                entry["stages"] = extract_stages(name, payload)
            else:
                syms, date = parse_csv_payload(name, text)
            entry["symbols"] = syms
            entry["date"] = date
        except Exception as e:
            entry["error"] = f"{type(e).__name__}: {e}"
        return entry

    status, body, err = _load_one(name, entry["url"], timeout, retries)
    entry["http_status"] = status
    if err and not body:
        entry["error"] = err
        return entry
    try:
        payload = json.loads(body.decode("utf-8", "replace"))
        syms, date = parse_json_payload(name, payload)
        entry["stages"] = extract_stages(name, payload)
        entry["symbols"] = syms
        entry["date"] = date
    except Exception as e:
        entry["error"] = f"{type(e).__name__}: {e}"
    return entry


def build_artifact(entries: list, failed_note: str = "") -> dict:
    """Assemble the artifact from fetch entries. Entries that failed carry no symbols and
    are excluded from `lists` (honest: a failed list is absent, never empty)."""
    ok = [e for e in entries if e["symbols"] is not None]
    lists = {e["name"]: normalize_symbols(e["symbols"]) for e in ok}
    dated = [(parse_source_date(e["date"]), e["date"]) for e in ok if e["date"]]
    dated = [(p, v) for p, v in dated if p is not None]
    asof = date_token(max(dated)[1]) if dated else (ok[0]["date"] if ok and ok[0]["date"] else None)
    sources = [{"name": e["name"], "url": e["url"], "http_status": e["http_status"]} for e in entries]
    note = REFRESH_NOTE + (f" {failed_note}" if failed_note else "")
    stages, stage_num, surv_code = {}, {}, {}
    for e in ok:
        if e["name"] in ("ASM", "GSM"):
            st = e.get("stages") or {}
            stages[e["name"]] = {k: v["raw"] for k, v in sorted(st.items())}
            stage_num[e["name"]] = {k: v["num"] for k, v in sorted(st.items()) if v["num"] is not None}
            surv_code[e["name"]] = {k: v["survCode"] for k, v in sorted(st.items()) if v["survCode"]}
    return {
        "asof": asof,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": sources,
        "lists": lists,
        "stages": stages,
        "stageNum": stage_num,
        "survCode": surv_code,
        "refresh_note": note,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Ingest NSE ASM/ESM/GSM surveillance lists.")
    ap.add_argument("--out", default=str(ARTIFACT), help="artifact path")
    ap.add_argument("--from-dir", default=None,
                    help="read fixtures instead of the network (test path)")
    ap.add_argument("--lists", default="ASM,ESM,GSM", help="comma list, subset of ASM,ESM,GSM")
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--retries", type=int, default=2, help="extra attempts after a transport error")
    args = ap.parse_args(argv)

    names = [n.strip().upper() for n in args.lists.split(",") if n.strip()]
    unknown = [n for n in names if n not in LIST_ORDER]
    if unknown:
        print(f"unknown list(s): {unknown}", file=sys.stderr)
        return 1
    from_dir = Path(args.from_dir) if args.from_dir else None

    entries = []
    for name in names:
        e = collect(name, from_dir=from_dir, timeout=args.timeout, retries=args.retries)
        if e["error"]:
            print(f"FAIL {e['name']:3s} {e['url']} -> status={e['http_status']} {e['error']}",
                  file=sys.stderr)
        else:
            print(f"ok   {e['name']:3s} http={e['http_status']} rows={len(e['symbols'])} "
                  f"asof={e['date']} {e['url']}")
        entries.append(e)

    ok = [e for e in entries if e["symbols"] is not None]
    if not ok:
        print("no list could be fetched/parsed - writing nothing", file=sys.stderr)
        return 1

    failed = [e for e in entries if e["symbols"] is None]
    note = ""
    if failed:
        note = ("NOT FETCHED: " + "; ".join(
            f"{e['name']} ({e['url']}, status={e['http_status']}, {e['error']})" for e in failed)
            + " - no key written for those lists.")

    artifact = build_artifact(entries, note)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(artifact, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    print("lists: " + ", ".join(f"{k}={len(v)}" for k, v in artifact["lists"].items())
          + f" · asof={artifact['asof']} · sources={len(artifact['sources'])}")
    if failed:
        print("PARTIAL fetch - artifact carries only the lists that parsed", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
