#!/usr/bin/env python3
"""Study files: audited (old loader, stalk_core.load_panel) vs re-run on the corrected loader (web/tools/panel_fixed.py), 15 Nov 2026.

Reads the audited files in design/data (never written) and the re-run copies that chain_fix_rerun.py wrote into RERUN_DIR, and writes
design/data/chain_fix_comparison.json:
  per study: numeric values compared (lists matched by their id / bin / name field, else by position), how many moved beyond the third
  decimal (round(old, 3) != round(new, 3)), the largest absolute move, every changed word (tier / verdict / label fields and any other
  text), and every number the screens print from that study (web/public/data/findings.json sources) side by side.
Usage: python3 tools/research/chain_fix_compare.py RERUN_DIR      (RERUN_DIR from: chain_fix_rerun.py RERUN_DIR asym_map asym_portfolio explosion_signs combo_factors)
"""
import hashlib, json, math, re, sys
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
STUDIES = {"asym_map": "study 1, asymmetry map", "asym_portfolio": "study 1, account simulation of the leader lanes",
           "explosion_signs": "study 2, explosion signs", "combo_factors": "study 3, combined factors"}
SKIP_KEYS = {"built_at", "runtime_seconds", "runtime_s", "generated_at", "run_started_utc", "built_utc"}
WORD_KEYS = {"tier", "verdict", "label", "words", "tier_words", "status"}
SEL = re.compile(r"^\[(\w+)=(.*)\]$")


def key_of(e, k_used):
    for k in ("id", "bin", "name", "sym", "lane"):
        if isinstance(e, dict) and isinstance(e.get(k), (str, int)) and not isinstance(e.get(k), bool): return f"[{k}={e[k]}]"
    return None


def flat(o, p=(), out=None):
    if out is None: out = {}
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in SKIP_KEYS: flat(v, p + (str(k),), out)
    elif isinstance(o, list):
        keys = [key_of(e, None) for e in o]
        use = all(keys) and len(set(keys)) == len(keys)
        for i, v in enumerate(o): flat(v, p + (keys[i] if use else f"[{i}]",), out)
    else: out[p] = o
    return out


def num(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def resolve(doc, path):
    cur = doc
    for s in path:
        if isinstance(cur, list):
            m = SEL.match(s) if isinstance(s, str) else None
            if m: cur = next((e for e in cur if str(e.get(m.group(1))) == m.group(2)), None)
            else: cur = cur[int(s)] if int(s) < len(cur) else None
        elif isinstance(cur, dict): cur = cur.get(s)
        else: return None
        if cur is None: return None
    return cur


def md5(p): return hashlib.md5(p.read_bytes()).hexdigest()


def compare(name, old_p, new_p, findings):
    old, new = json.loads(old_p.read_text(encoding="utf-8")), json.loads(new_p.read_text(encoding="utf-8"))
    fo, fn = flat(old), flat(new)
    both = [k for k in fo if k in fn]
    nums = [k for k in both if num(fo[k]) and num(fn[k])]
    moved = [k for k in nums if round(fo[k], 3) != round(fn[k], 3)]
    big = max(nums, key=lambda k: abs(fn[k] - fo[k]), default=None)
    words = [{"path": "/".join(k), "old": fo[k], "new": fn[k]} for k in both if isinstance(fo[k], str) and fo[k] != fn[k]]
    flips = [{"path": "/".join(k), "old": fo[k], "new": fn[k]} for k in both if isinstance(fo[k], bool) and fo[k] != fn[k]]
    rate = [k for k in nums if not (isinstance(fo[k], int) and isinstance(fn[k], int))]
    big_r = max(rate, key=lambda k: abs(fn[k] - fo[k]), default=None)
    groups = sorted({"/".join(k[:2]) for k in moved if len(k) > 2})
    tier_words = [w for w in words if w["path"].split("/")[-1] in WORD_KEYS]
    shown = []
    rel = f"design/data/{name}.json"
    for fid, f in findings.items():
        for k, s in (f.get("source") or {}).items():
            fl, path = (s.get("file"), s.get("path")) if isinstance(s, dict) else (s[0], s[1])
            if fl != rel or not path or (isinstance(s, dict) and (s.get("len") or "*" in path)): continue
            a, b = resolve(old, path), resolve(new, path)
            if a is None and b is None: continue
            row = {"finding": fid, "number": k, "old": a, "new": b}
            if num(a) and num(b): row["diff"] = round(b - a, 6)
            shown.append(row)
    return {"study": STUDIES[name], "audited_file": rel, "audited_md5": md5(old_p), "rerun_md5": md5(new_p),
            "values_compared": len(nums), "values_only_in_one": len(set(fo) ^ set(fn)),
            "moved_beyond_3rd_decimal": len(moved), "entries_with_a_moved_value": len(groups), "entries_with_a_moved_value_rule": "distinct first two path levels (e.g. rows/[id=...], pools/OWNER_COMBO)",
            "largest_move_non_count": None if big_r is None else {"path": "/".join(big_r), "old": fo[big_r], "new": fn[big_r], "diff": round(fn[big_r] - fo[big_r], 6)},
            "condition_flips": flips,
            "largest_move": None if big is None else {"path": "/".join(big), "old": fo[big], "new": fn[big], "diff": round(fn[big] - fo[big], 6)},
            "tier_or_verdict_changes": tier_words, "other_text_changes": [w for w in words if w not in tier_words][:50],
            "other_text_changes_n": len(words) - len(tier_words),
            "screen_numbers": shown, "screen_numbers_moved_beyond_3rd_decimal": sum(1 for r in shown if num(r["old"]) and num(r["new"]) and round(r["old"], 3) != round(r["new"], 3)),
            "screen_words_changed": [r for r in shown if isinstance(r["old"], str) and r["old"] != r["new"]]}


def main():
    rr = Path(sys.argv[1]).resolve()
    findings = json.loads((ROOT / "web" / "public" / "data" / "findings.json").read_text(encoding="utf-8"))["findings"]
    out = {"_meta": {"built_by": "tools/research/chain_fix_compare.py", "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                     "what": "each study file as audited (old loader, stalk_core.load_panel) vs the same study script re-run on the corrected loader (web/tools/panel_fixed.py) "
                             "by tools/research/chain_fix_rerun.py; the audited files stay the ones the screens print",
                     "moved_rule": "a value moved when round(old, 3) != round(new, 3); lists are matched by their id / bin / name field when every element has a unique one, else by position",
                     "skipped_keys": sorted(SKIP_KEYS), "word_keys": sorted(WORD_KEYS),
                     "store": None},
           "studies": {}}
    for name in STUDIES:
        out["studies"][name] = compare(name, ROOT / "design" / "data" / f"{name}.json", rr / name / "data" / f"{name}.json", findings)
    w = json.loads((rr / "asym_map" / "data" / "asym_map.json").read_text(encoding="utf-8"))["_meta"]
    out["_meta"]["store"] = {"asym_map_window": w.get("window"), "generated_on_session": w.get("generated_on_session")}
    out["summary"] = {n: {k: s[k] for k in ("values_compared", "moved_beyond_3rd_decimal", "entries_with_a_moved_value", "largest_move", "largest_move_non_count", "screen_numbers_moved_beyond_3rd_decimal")}
                         | {"tier_or_verdict_changes": len(s["tier_or_verdict_changes"]), "condition_flips": len(s["condition_flips"])}
                      for n, s in out["studies"].items()}
    p = ROOT / "design" / "data" / "chain_fix_comparison.json"; p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out["summary"], indent=1))


if __name__ == "__main__":
    main()
