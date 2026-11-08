"""Minute and intraday bar collector for SatMaps (Dhan, NSE cash).

  python tools/intraday/collect.py --since 2026-08-01 --tf 5 --symbols top50
  python tools/intraday/collect.py --plan --since 2026-08-01 --tf 1,5,15,75 --symbols inplay

Gate: dhan_token.status() runs first. Anything but VALID prints
"Dhan token expired: run SatMaps\\Dhan Login.cmd", exits 2, and makes no data call.
Data calls reuse chartforge/tools/dhan_history.py (chunks, one_chunk, creds, security_id).
Output: design/data/intraday/<tf>/<SYMBOL>/<YYYY-MM>.csv (tf 1m, 5m, 15m, 75m).
75m has no Dhan interval, so it is resampled from 5m bars anchored at 09:15.
Resumable: design/data/intraday/manifest.json records each finished month job. Re-run skips done jobs.
The current month is always refetched.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_TOOLS = _HERE.parent
CHARTFORGE_TOOLS = r"C:/Users/satta/Downloads/koreanguy/chartforge/tools"
sys.path.insert(0, str(_TOOLS))
sys.path.insert(0, CHARTFORGE_TOOLS)

import dhan_token  # noqa: E402  (status() only; never prints secrets with quiet=True)
import dhan_history as DH  # noqa: E402  (chunks, one_chunk, creds, security_id, MASTER)
from intraday import bars as B  # noqa: E402

TOKEN_MESSAGE = r"Dhan token expired: run SatMaps\Dhan Login.cmd"
EXIT_TOKEN = 2
DEFAULT_SINCE = "2026-08-03"        # first session of the closing-auction regime
DEFAULT_RATE_S = 1.5                # Assumption: polite spacing; Dhan's published limit is Unverified here
MAX_ATTEMPTS = 3
BACKOFF_S = 5.0
INDEX_SEGMENT = "IDX_I"
INDEX_NAMES = {"NIFTY": ("NIFTY", "NIFTY 50"), "MIDCAP": ("NIFTY MIDCAP SELECT", "NIFTY MIDCAP 100")}
TF_LABEL = {"1": "1m", "5": "5m", "15": "15m", "75": "75m"}
API_TF = {"1": "1m", "5": "5m", "15": "15m"}     # keys of dhan_history.RESOLUTIONS
PRESENCE = B.REPO / "web" / "public" / "data" / "presence.json"
INPLAY = B.REPO / "web" / "public" / "data" / "in_play.json"


class TokenExpired(Exception):
    pass


@dataclass(frozen=True)
class Job:
    kind: str                 # 'stock' or 'index'
    symbol: str
    api: str                  # '1', '5' or '15'
    year: int
    month: int
    start: date
    end: date
    derive75: bool

    @property
    def key(self) -> str:
        return f"{self.api}|{self.symbol}|{self.year:04d}-{self.month:02d}"

    def refetch(self, today: date) -> bool:
        return self.end >= today      # month still open: always refetch


def month_bounds(year: int, month: int):
    first = date(year, month, 1)
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    return first, nxt - timedelta(days=1)


def resolve_symbols(spec: str):
    """'top50' (presence rank), 'inplay' (in_play.json IN PLAY), a .json/.txt file, or a comma list."""
    spec = spec.strip()
    low = spec.lower()
    if low.startswith("top"):
        n = int(low[3:] or 50)
        rows = json.loads(PRESENCE.read_text(encoding="utf-8")).get("rows") or []
        ranked = sorted((r for r in rows if r.get("s")), key=lambda r: int(float(r.get("rank") or 10 ** 9)))
        return _dedupe(r["s"] for r in ranked[:n])
    if low == "inplay":
        rows = json.loads(INPLAY.read_text(encoding="utf-8")).get("rows") or []
        return _dedupe(r["s"] for r in rows if r.get("verdict") == "IN PLAY" and r.get("s"))
    path = Path(spec)
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".json":
            data = json.loads(text)
            items = data if isinstance(data, list) else data.get("symbols", [])
        else:
            items = [x for line in text.splitlines() if not line.strip().startswith("#") for x in re.split(r"[,\s]+", line)]
        return _dedupe(items)
    return _dedupe(re.split(r"[,\s]+", spec))


def _dedupe(items):
    out, seen = [], set()
    for x in items:
        s = str(x).strip().upper()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def plan_jobs(stocks, indices, tfs, since: date, until: date):
    apis = sorted({"5" if t == "75" else t for t in tfs}, key=int)
    want75 = "75" in tfs
    jobs = []
    for y, m in B.months(since, until):
        first, last = month_bounds(y, m)
        start, end = max(first, since), min(last, until)
        if start > end:
            continue
        for kind, names in (("stock", stocks), ("index", indices)):
            for sym in names:
                for api in apis:
                    jobs.append(Job(kind, sym, api, y, m, start, end, derive75=want75 and api == "5"))
    return jobs


def parse_payload(data: dict):
    """Dhan columnar payload -> session Bars. Timestamps may be seconds or milliseconds."""
    opens, highs = data.get("open") or [], data.get("high") or []
    lows, closes = data.get("low") or [], data.get("close") or []
    vols, times = data.get("volume") or [], data.get("timestamp") or []
    rows = {}
    for i in range(min(len(opens), len(highs), len(lows), len(closes), len(times))):
        epoch = int(times[i])
        if epoch > 10_000_000_000:
            epoch //= 1000
        bar = B.Bar(epoch, opens[i], highs[i], lows[i], closes[i], vols[i] if i < len(vols) else 0)
        if B.OPEN_M <= bar.minute < B.CLOSE_M:
            rows[bar.ts] = bar
    return [rows[k] for k in sorted(rows)]


def index_chunk(client: str, token: str, sid: str, tf: str, start: str, end: str) -> dict:
    """Same endpoint and headers as dhan_history.one_chunk, for the IDX_I segment (stocks only exist in NSE_EQ there)."""
    body = json.dumps({
        "securityId": sid, "exchangeSegment": INDEX_SEGMENT, "instrument": "INDEX",
        "interval": DH.RESOLUTIONS[tf], "fromDate": f"{start} 09:15:00", "toDate": f"{end} 15:30:00",
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.dhan.co/v2/charts/intraday", data=body,
        headers={"access-token": token, "client-id": client, "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Dhan {exc.code}: {exc.read().decode('utf-8', 'replace')[:160]}") from exc


def index_security_id(name: str, master: Path = DH.MASTER):
    """Look the index up in the Dhan scrip master (segment I). Unverified column names: returns None when absent."""
    if not master.exists():
        return None
    cands = {c.upper() for c in INDEX_NAMES[name]}
    with master.open(encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.DictReader(fh):
            seg = (row.get("SEM_SEGMENT") or "").strip().upper()
            sym = (row.get("SEM_TRADING_SYMBOL") or row.get("SYMBOL_NAME") or "").strip().upper()
            if seg == "I" and sym in cands:
                return (row.get("SEM_SMST_SECURITY_ID") or row.get("SECURITY_ID") or "").strip() or None
    return None


def _ensure_master():
    DH.CACHE.mkdir(parents=True, exist_ok=True)
    if not DH.MASTER.exists() or DH.MASTER.stat().st_size < 1000:
        import urllib.request as _u
        _u.urlretrieve(DH.MASTER_URL, DH.MASTER)


def resolve_sid(job: Job, cache: dict):
    key = (job.kind, job.symbol)
    if key not in cache:
        if job.kind == "stock":
            cache[key] = DH.security_id(job.symbol)
        else:
            _ensure_master()
            cache[key] = index_security_id(job.symbol)
    return cache[key]


def _call_with_retry(call, sleep, *args):
    for attempt in range(MAX_ATTEMPTS):
        try:
            return call(*args)
        except RuntimeError as exc:
            m = re.match(r"Dhan (\d{3})", str(exc))
            code = int(m.group(1)) if m else 0
            if code == 401:
                raise TokenExpired(str(exc)[:80])
            if code == 429 and attempt < MAX_ATTEMPTS - 1:
                sleep(BACKOFF_S * (2 ** attempt))
                continue
            raise
    raise RuntimeError("retries exhausted")


def run_job(job: Job, pair, sid: str, out_root: Path, sleep=time.sleep) -> dict:
    client, token = pair
    if job.kind == "stock":
        call = DH.one_chunk
        args = (client, token, sid)
    else:
        call = index_chunk
        args = (client, token, sid)
    rows = {}
    for a, b in DH.chunks(job.start.isoformat(), job.end.isoformat()):
        data = _call_with_retry(call, sleep, *args, API_TF[job.api], a, b)
        for bar in parse_payload(data):
            rows[bar.ts] = bar
    bars = [rows[k] for k in sorted(rows)]
    if not bars:
        return {"status": "empty", "rows": 0}
    tf = TF_LABEL[job.api]
    path = B.month_path(tf, job.symbol, job.year, job.month, out_root)
    B.write_csv(path, bars)
    written = [str(path.relative_to(out_root))]
    if job.derive75:
        p75 = B.month_path("75m", job.symbol, job.year, job.month, out_root)
        derived = B.resample(bars, 75)
        B.write_csv(p75, derived)
        written.append(str(p75.relative_to(out_root)))
    return {"status": "done", "rows": len(bars), "files": written}


class Throttle:
    def __init__(self, gap_s: float, clock=time.monotonic, sleep=time.sleep):
        self.gap = gap_s
        self.clock = clock
        self.sleep = sleep
        self.last = None

    def wait(self):
        now = self.clock()
        if self.last is not None and now - self.last < self.gap:
            self.sleep(self.gap - (now - self.last))
        self.last = self.clock()


def load_manifest(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"jobs": {}}


def save_manifest(path: Path, manifest: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def _today_ist() -> date:
    return datetime.now(B.IST).date()


def build_parser():
    p = argparse.ArgumentParser(description="Collect Dhan intraday bars for SatMaps research (resumable).")
    p.add_argument("--since", default=DEFAULT_SINCE, help="YYYY-MM-DD (default 2026-08-03, the CAS regime start)")
    p.add_argument("--until", default=None, help="YYYY-MM-DD (default today IST)")
    p.add_argument("--tf", default="5", help="comma list of 1, 5, 15, 75 (minutes)")
    p.add_argument("--symbols", default="top50", help="top<N> | inplay | file (.txt/.json) | comma list")
    p.add_argument("--no-index", action="store_true", help="skip NIFTY and MIDCAP")
    p.add_argument("--rate", type=float, default=DEFAULT_RATE_S, help="seconds between Dhan calls")
    p.add_argument("--out", default=str(B.DATA_ROOT))
    p.add_argument("--plan", action="store_true", help="print the job list only: no token check, no API call")
    return p


def main(argv=None, *, status_fn=None, sleep=time.sleep, today=None) -> int:
    args = build_parser().parse_args(argv)
    tfs = [t.strip() for t in args.tf.split(",") if t.strip()]
    bad = [t for t in tfs if t not in TF_LABEL]
    if bad:
        print(f"unsupported --tf {bad}; use 1,5,15,75")
        return 2
    today = today or _today_ist()
    since = date.fromisoformat(args.since)
    until = date.fromisoformat(args.until) if args.until else today
    if until < since:
        print("--until is before --since")
        return 2
    out_root = Path(args.out)
    stocks = resolve_symbols(args.symbols)
    indices = [] if args.no_index else list(INDEX_NAMES)
    jobs = plan_jobs(stocks, indices, tfs, since, until)
    if args.plan:
        print(f"{len(jobs)} month jobs ({len(stocks)} stocks, {len(indices)} index). No token check, no API call in --plan.")
        for j in jobs[:15]:
            print(" ", j.key)
        return 0

    status = (status_fn or dhan_token.status)(quiet=True)
    if not isinstance(status, dict) or status.get("status") != "VALID":
        print(TOKEN_MESSAGE)
        return EXIT_TOKEN
    pair = DH.creds()
    if not pair:
        print(TOKEN_MESSAGE)
        return EXIT_TOKEN

    manifest_path = out_root / "manifest.json"
    manifest = load_manifest(manifest_path)
    state = manifest.setdefault("jobs", {})
    throttle = Throttle(args.rate, sleep=sleep)
    sids = {}
    counts = {"done": 0, "empty": 0, "error": 0, "skipped": 0}
    try:
        for job in jobs:
            prior = state.get(job.key)
            if not job.refetch(today) and prior and prior.get("status") in ("done", "empty"):
                counts["skipped"] += 1
                continue
            try:
                sid = resolve_sid(job, sids)
            except Exception as exc:
                sid = None
                err = f"security id lookup failed: {str(exc)[:120]}"
            else:
                err = "no security id found"
            if sid is None:
                res = {"status": "error", "message": err}
            else:
                throttle.wait()
                try:
                    res = run_job(job, pair, sid, out_root)
                except TokenExpired:
                    print(TOKEN_MESSAGE)
                    save_manifest(manifest_path, manifest)
                    return EXIT_TOKEN
                except Exception as exc:
                    res = {"status": "error", "message": str(exc)[:160]}
            res["at"] = datetime.now(B.IST).isoformat(timespec="seconds")
            state[job.key] = res
            counts[res["status"]] += 1
            save_manifest(manifest_path, manifest)
    finally:
        save_manifest(manifest_path, manifest)
    print(f"done {counts['done']}, empty {counts['empty']}, error {counts['error']}, skipped {counts['skipped']} -> {out_root}")
    return 0 if counts["error"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
