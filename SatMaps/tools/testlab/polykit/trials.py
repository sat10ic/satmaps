"""Append-only, hash-chained trial ledger (design/data/polykit/trials.jsonl).

Every completed run appends one record. There is no rewrite API: files are only opened in append mode. Each record stores the
hash of the previous record, so an edited, deleted or reordered line breaks verify_chain(). BH-FDR is computed across ALL
records (every trial ever run), never across one run.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

from . import stats

ROOT = Path(__file__).resolve().parents[3]
TRIALS_PATH = ROOT / "design" / "data" / "polykit" / "trials.jsonl"
GENESIS = "0" * 64


def _canon(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _sha(obj: dict) -> str:
    return hashlib.sha256(_canon(obj).encode("utf-8")).hexdigest()


def read_trials(path=None) -> list:
    p = Path(path or TRIALS_PATH)
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def append_trial(rec: dict, path=None) -> dict:
    """Appends one trial. rec must be JSON-finite. Returns the stored record (with seq, prev_hash, hash, trial_id)."""
    p = Path(path or TRIALS_PATH)
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = read_trials(p)
    prev = rows[-1]["hash"] if rows else GENESIS
    seq = len(rows) + 1
    body = dict(rec)
    body.update(seq=seq, trial_id=f"{rec.get('spec', 'trial')}-{seq:05d}",
                created=dt.datetime.now().astimezone().isoformat(timespec="seconds"), prev_hash=prev)
    body["hash"] = _sha({k: v for k, v in body.items() if k != "hash"})
    line = _canon(body) + "\n"
    with open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(line)
    return body


def verify_chain(path=None) -> bool:
    prev = GENESIS
    for i, r in enumerate(read_trials(path), start=1):
        if r.get("seq") != i or r.get("prev_hash") != prev:
            return False
        if _sha({k: v for k, v in r.items() if k != "hash"}) != r.get("hash"):
            return False
        prev = r["hash"]
    return True


def bh_q_all(path=None) -> dict:
    """{trial_id: BH q} across every trial in the ledger. A trial with no p-value (no fills) counts toward m with p = 1."""
    rows = read_trials(path)
    if not rows:
        return {}
    ps = [1.0 if r.get("p_two_sided") is None else float(r["p_two_sided"]) for r in rows]
    qs = stats.bh_q(ps)
    return {r["trial_id"]: q for r, q in zip(rows, qs)}
