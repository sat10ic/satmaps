#!/usr/bin/env python3
"""Checks web/public/data/findings.json against the study files it is built from (web/tools/build_findings.py).

For every finding: each value in `numbers` re-reads from its `source` (file and key path) to the same value; each number printed
in `headline` (and `note`) is one of `numbers` at the printed rounding, or a definitional term in `terms` whose key path exists and
holds the term in its name or text; the verdict is one of the three phrases or not_measured; the window and as_of are present;
the window's day count and dates re-read from their sources; the _meta md5s are the files' own.
Added 16 Nov 2026: every number in a finding's `correction` (the newly-liquid correction, also appended to its caveat), and in the whole caveat of
the findings listed in CAVEAT_FULL, is one of `numbers` or a term, like the headline's.

Run from SatMaps/:  python web/tools/test_build_findings.py   (exit 1 on any failure)
"""
import hashlib
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FJ = json.loads((ROOT / "web" / "public" / "data" / "findings.json").read_text())
CACHE = {}
fails = []
passes = 0


def doc(f):
    if f not in CACHE:
        CACHE[f] = json.loads((ROOT / f).read_text())
    return CACHE[f]


def resolve(d, path):
    x = d
    for seg in path:
        if isinstance(seg, str) and seg.startswith("[") and seg.endswith("]") and "=" in seg and isinstance(x, list):
            k, v = seg[1:-1].split("=", 1)
            hit = [e for e in x if isinstance(e, dict) and str(e.get(k)) == v]
            assert len(hit) == 1, f"{seg}: {len(hit)} matches"
            x = hit[0]
        else:
            x = x[seg]
    return x


def check(ok, name, info=""):
    global passes
    if ok:
        passes += 1
    else:
        fails.append(f"FAIL  {name}  {info}")


def tokens(text):
    out = []
    text = text.replace("per ₹1 risked", "per rupee risked")  # the unit, not a number
    for m in re.finditer(r"(?<![\w.])([+−-]?)(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)", text):
        raw = m.group(2)
        out.append((m.group(0), float(raw.replace(",", "")) * (-1 if m.group(1) in ("-", "−") else 1), len(raw.split(".")[1]) if "." in raw else 0))
    return out


def matches(tok, val, dec):
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    for v in (val, val * 100):
        r = round(v, dec)
        rh = float(Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP))  # half-up print of an exact tie (16 Nov corrections)
        if any(abs(x - tok) < 1e-9 or abs(abs(x) - abs(tok)) < 1e-9 for x in (r, rh)):
            return True
    return False


VERDICTS = set(FJ["_meta"]["verdicts"]) | {"not_measured"}
check(FJ["_meta"]["verdicts"] == ["shown to make money", "beats a random stock; not shown to make money", "no advantage shown"], "the three verdict phrases, exactly")
check(FJ["_meta"]["sentence"] == "replay evidence from NSE daily files; history ranks ideas, forward paper judges them", "_meta sentence")
for f, m in FJ["_meta"]["files"].items():
    check(hashlib.md5((ROOT / f).read_bytes()).hexdigest() == m["md5"], f"md5 of {f}")

NEED = ["zero_line", "average_stock", "tightness", "stalk_list", "stalk_fires", "rule_first_push", "rule_quiet_buying", "rule_tight_above_cost", "leaders", "in_motion_20",
        "random_picks", "buy_and_hold", "explosions_per_day", "explosion_reachable", "sign_results_filed", "sign_just_exploded", "sign_character", "sign_delivery",
        "sign_volume", "sign_group_sympathy", "sign_compression", "list_day_two", "list_tiers", "buy_stop_capture", "paper_forward",
        "combo_owner", "combo_big_moves", "combo_ladder", "combo_stage", "combo_adr", "combo_vcp", "combo_insider", "combo_foreign", "combo_account", "combo_pools", "combo_tonight", "descriptive_list", "fu_contraction_10high", "fu_stop_floor", "fu_who_history", "first_entry_trap"]
CAVEAT_FULL = ("combo_insider", "combo_big_moves", "first_entry_trap")
for k in ("combo_insider", "combo_big_moves", "combo_owner"):
    F_ = FJ["findings"].get(k, {})
    check(bool(F_.get("correction")) and F_.get("caveat", "").endswith(F_["correction"]), f"{k}: carries the 16 Nov newly-liquid correction, appended to its caveat")
NEED += [f"type_{t}_{s}" for t in ("YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET") for s in ("rising", "choppy", "falling")]
for k in NEED:
    check(k in FJ["findings"], f"finding {k} present")

for fid, F in FJ["findings"].items():
    check(F["id"] == fid, f"{fid}: id matches its key")
    check(F["verdict"] in VERDICTS, f"{fid}: verdict is one of the three phrases or not_measured", F["verdict"])
    check(bool(F.get("window")) and bool(F.get("as_of")) and re.match(r"\d{4}-\d{2}-\d{2}$", F["as_of"] or ""), f"{fid}: window and as_of present")
    check(set(F["numbers"]) == set(F["source"]), f"{fid}: every number has a source")
    for key, src in F["source"].items():
        v = resolve(doc(src["file"]), src["path"])
        if src.get("len"):
            v = len(v)
        if src.get("count"):
            v = sum(1 for x in v.values() if x.get("tier") == src["count"])
        check(v == F["numbers"][key], f"{fid}.{key} re-reads from {src['file']} {src['path']}", [v, F["numbers"][key]])
    for tok, src in F.get("terms", {}).items():
        v = resolve(doc(src["file"]), src["path"])
        holder = "/".join(str(p) for p in src["path"]) + ("|" + v if isinstance(v, str) else "")
        check(tok in holder, f"{fid}: term {tok} held by its key path", holder)
    check(bool(F.get("short")) and len(F["short"]) <= 110, f"{fid}: short form present, one sentence of at most 110 characters", len(F.get("short") or ""))
    for field in ("headline", "note", "short", "correction") + (("caveat",) if fid in CAVEAT_FULL else ()):
        if not F.get(field):
            continue
        txt = F[field] if field not in ("correction", "caveat") else re.sub(r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}\b", "(date)", F[field])  # a written date is not a result
        for raw, val, dec in tokens(txt):
            ok = any(matches(val, x, dec) for x in F["numbers"].values()) or raw.lstrip("+−-") in F.get("terms", {})
            check(ok, f"{fid}: {field} number {raw} is in numbers or terms", F[field][:140])
    # the window's own numbers and dates re-read from their sources
    for wk, (wf, wp) in F["window_source"].items():
        v = resolve(doc(wf), wp)
        if wk == "days":
            check(str(v) in F["window"], f"{fid}: window day count {v} from {wp}")
        elif isinstance(v, str):
            isos = re.findall(r"\d{4}-\d{2}-\d{2}", v)
            for iso in isos[:1] if wk in ("first", "session") else isos[-1:] if wk == "last" else isos:
                d = date.fromisoformat(iso)
                check(f"{d.day} {d.strftime('%b')}" in F["window"], f"{fid}: window date {iso} from {wp}", F["window"])

# the market-state cells cover the 18 type x state cells, each from its own row
for t in ("YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"):
    for s in ("rising", "choppy", "falling"):
        F = FJ["findings"][f"type_{t}_{s}"]
        check(F["source"]["tier"]["path"][1] == f"[id=B|{t}|{s}|LOW3]", f"type_{t}_{s} reads its own row")
# verdict follows the tier rule
TV = {"EDGE": "shown to make money", "LEAD": "beats a random stock; not shown to make money", "NONE": "no advantage shown",
      "MAKES MONEY": "shown to make money", "BEATS RANDOM ONLY": "beats a random stock; not shown to make money", "NOTHING": "no advantage shown"}
for fid, F in FJ["findings"].items():
    if "tier" in F["numbers"]:
        check(F["verdict"] == TV[F["numbers"]["tier"]], f"{fid}: verdict follows its tier", [F["numbers"]["tier"], F["verdict"]])
# tonight's state by the study's own measure
ts = FJ["_meta"]["tonight_state"]
L = doc(ts["source"]["file"])
vals = sorted({r["market"] for r in L["rows"] if r.get("signal_date") == L["_meta"]["session"]})
check(len(vals) == 1 and ts["value"] == vals[0], "tonight's state re-reads from the leader ledger", vals)

for line in fails:
    print(line)
print(f"{passes} of {passes + len(fails)} PASS")
sys.exit(1 if fails else 0)
