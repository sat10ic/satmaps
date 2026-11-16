#!/usr/bin/env python3
"""Checks web/public/data/findings.json against the study files it is built from (web/tools/build_findings.py).

For every finding: each value in `numbers` re-reads from its `source` (file and key path) to the same value; each number printed
in `headline` (and `note`) is one of `numbers` at the printed rounding, or a definitional term in `terms` whose key path exists and
holds the term in its name or text; the verdict is one of the three phrases or not_measured; the window and as_of are present;
the window's day count and dates re-read from their sources; the _meta md5s are the files' own.
Added 16 Nov 2026 (LAB wave): numbers computed over a list or dict (`rule` in the source: sum, sum_len, top3_wide_trail, count_suffix) are re-computed
from the same key path; a window whose day count sits in a "(N)" string re-reads N; every LAB statistics stamp (`stats`) names a q that is one of
`numbers` (or none, with its note), a count that is one of `numbers`, n_eff null with its note (no per-evening series stored) and a too-few flag
that follows the count; n_eff() is checked against a hand-worked series; the loader fix's largest move is the largest under its stated rule.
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
WAVE = ["wave_path_order", "wave_pullback", "wave_patience", "wave_wide_trail", "wave_recipes", "wave_newly_liquid", "rs_like_for_like", "rs_placebo", "rs_persistence",
        "ts_mswing", "ts_mbi", "ts_mbi_red", "ts_reactor", "loader_fix", "regime_transitions", "first_entry_contamination"]
NEED += WAVE
CAVEAT_FULL = ("combo_insider", "combo_big_moves", "first_entry_trap") + tuple(WAVE)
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
        rule = src.get("rule")
        if rule and rule.startswith("sum:"):
            v = sum(e[rule[4:]] for e in v.values())
        elif rule and rule.startswith("sum_len:"):
            v = sum(len(e[rule[8:]]) for e in v.values())
        elif rule == "top3_wide_trail":
            v = sum(1 for e in v.values() if any(("X3" in c or "X4" in c) for c in e[:3]))
        elif rule and rule.startswith("count_suffix:"):
            v = sum(1 for k in v if k.endswith(rule[13:]))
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
            m = re.search(r"\((\d+)\)$", v) if isinstance(v, str) else None
            check((m.group(1) if m else str(v)) in F["window"], f"{fid}: window day count {v} from {wp}")
            if m:
                for iso in re.findall(r"\d{4}-\d{2}-\d{2}", v):
                    d = date.fromisoformat(iso)
                    check(f"{d.day} {d.strftime('%b')}" in F["window"], f"{fid}: window date {iso} from {wp}", F["window"])
        elif isinstance(v, str):
            isos = re.findall(r"\d{4}-\d{2}-\d{2}", v)
            for iso in isos[:1] if wk in ("first", "session") else isos[-1:] if wk == "last" else isos:
                d = date.fromisoformat(iso)
                check(f"{d.day} {d.strftime('%b')}" in F["window"], f"{fid}: window date {iso} from {wp}", F["window"])

# ---- LAB statistics stamps (STAT_BH_FDR_Q, STAT_NEFF_INSUFFICIENT_N)
SR = FJ["_meta"]["stat_rule"]
check(SR["q_line"] == 0.10 and SR["n_eff_min"] == 30, "stat rule: q line 0.10, too few under 30")
stamped = 0; neff_rows = 0
for fid, F in FJ["findings"].items():
    for sk, st in (F.get("stats") or {}).items():
        stamped += 1
        tag = f"{fid}.stats.{sk}"
        check(st["q"] is None or (st["q"] in F["numbers"] and isinstance(F["numbers"][st["q"]], (int, float)) and not isinstance(F["numbers"][st["q"]], bool)), f"{tag}: q is one of the numbers", st["q"])
        check(st["q"] is not None or st["q_note"].startswith("not corrected"), f"{tag}: no q means 'not corrected'", st["q_note"])
        check(st["q"] is None or str(F["source"][st["q"]]["path"][-1]).startswith("q"), f"{tag}: q read from the study's own q field", F["source"].get(st["q"] or "", {}))
        nv = F["numbers"].get(st["n"]) if st["n"] else None
        check(st["n"] is None or isinstance(nv, int), f"{tag}: count is one of the numbers", st["n"])
        check(st["n_eff"] is None and st["n_eff_note"] == SR["n_eff_note"], f"{tag}: n_eff null, not computable from the stored result (raw-count contract)")
        check(st["too_few"] == bool(nv is not None and nv < SR["n_eff_min"]), f"{tag}: too few follows the raw count", [nv, st["too_few"]])
        if st.get("effective"):
            E_ = st["effective"]
            # traced: the series read from the sidecar by its own key path, N_eff recomputed here by hand (lag-1 rho floored at 0)
            _sd = doc(E_["series"]["file"]); _ser = resolve(_sd, E_["series"]["path"]); _v = [float(x_["value"]) for x_ in _ser]
            _ci = {d_: i_ for i_, d_ in enumerate(_sd["_meta"]["calendar"])}; _p = [_ci[x_["date"]] for x_ in _ser]
            _m = sum(_v) / len(_v); _d = sum((x_ - _m) ** 2 for x_ in _v); _pr = [i for i in range(len(_v) - 1) if _p[i + 1] - _p[i] == 1]   # neighbouring evenings only
            _r = 0.0 if _d == 0 or not _pr else min(1.0, max(0.0, sum((_v[i] - _m) * (_v[i + 1] - _m) for i in _pr) / _d * (len(_v) - 1) / len(_pr)))
            _ne_ = len(_v) * (1 - _r) / (1 + _r)
            check(E_["n_eff"] == round(_ne_, 1) and E_["n_evenings"] == len(_v) and abs(E_["rho"] - _r) < 1e-5, f"{tag}: effective n_eff = N(1-rho)/(1+rho) over the {len(_v)} evenings of its series", [E_, _ne_])
            check(_sd["_meta"]["audited_md5"] == hashlib.md5((ROOT / _sd["_meta"]["audited_file"]).read_bytes()).hexdigest(), f"{tag}: the series names today's audited file")
            check(E_["too_few"] == bool(_ne_ < SR["n_eff_min"]), f"{tag}: effective too_few follows the effective sample", [_ne_, E_["too_few"]])
            neff_rows += 1
check(stamped >= 130, f"statistics stamps: {stamped}")
check(SR["n_eff_rows"] == neff_rows and SR["rows"] == stamped and f"computed for {neff_rows} of {stamped} rows" in SR["effective_explainer"], f"stat rule: effective sample on {neff_rows} of {stamped} stamps, said in the explainer")
for fid in WAVE + ["first_entry_trap"]:
    F = FJ["findings"][fid]
    check(F["verdict"] == "not_measured" and "made money" not in F["short"] + F["headline"], f"{fid}: exploratory, never 'made money'")
    check(fid == "loader_fix" or bool(F.get("stats")), f"{fid}: carries statistics stamps")
for fid in ("ts_mswing", "ts_mbi", "ts_reactor"):
    check("unproven in this window, not rejected" in FJ["findings"][fid]["short"], f"{fid}: worded 'unproven in this window, not rejected'")
check("too few to test" in FJ["findings"]["ts_mbi_red"]["short"], "ts_mbi_red: 'too few to test'")
# n_eff: the formula on a hand-worked series (rho = 0.25 by hand: mean 2.5; lag-1 products 0.75 - 0.25 - 0.25 ... )
sys.path.insert(0, str(ROOT / "web" / "tools"))
import importlib.util  # noqa: E402
_x = [1.0, 2.0, 3.0, 4.0]                                     # mean 2.5, sum sq 5, lag-1 sum (-1.5)(-0.5)+(-0.5)(0.5)+(0.5)(1.5) = 1.25 -> rho 0.25
_rho = 1.25 / 5.0
_ne = 4 * (1 - _rho) / (1 + _rho)
_src = (ROOT / "web" / "tools" / "build_findings.py").read_text()
_fn = _src[_src.index("def n_eff(series"):_src.index("def xnum(")]
_ns = {}
exec(_fn, _ns)  # the function alone, not the builder
check(abs(_ns["n_eff"](_x) - _ne) < 1e-12 and abs(_ns["n_eff"]([1, -1, 1, -1]) - 4) < 1e-12, "n_eff: N(1-rho)/(1+rho) on a hand-worked series; a negative rho never inflates N", [_ns["n_eff"](_x), _ne])
# with a gap: evenings 0, 1, 5, 6 -> pairs (1,2) and (3,4) only: (0.75 + 0.75) / 5 x (3 / 2) = 0.45 -> 4 x 0.55 / 1.45; no neighbours -> N
check(abs(_ns["n_eff"](_x, [0, 1, 5, 6]) - 4 * 0.55 / 1.45) < 1e-12 and _ns["n_eff"](_x, [0, 2, 4, 6]) == 4 and _ns["n_eff"](_x, [0, 1, 2, 3]) == _ns["n_eff"](_x),
      "n_eff: only neighbouring evenings are paired (a gap is never bridged); contiguous evenings = the plain formula", [_ns["n_eff"](_x, [0, 1, 5, 6])])
# the loader fix: its largest move is the largest under its stated rule
LF = FJ["findings"]["loader_fix"]
_cf = doc(LF["source"]["largest_old"]["file"])
_cand = [(s_, i_, e_) for s_, v_ in _cf["studies"].items() for i_, e_ in enumerate(v_["screen_numbers"])
         if "diff" in e_ and isinstance(e_.get("old"), float) and ("per_day" in e_["number"] or "per_trade" in e_["number"]) and not e_["number"].endswith(("_lo", "_hi"))]
_b = max(_cand, key=lambda t: abs(t[2]["diff"]))
check(LF["source"]["largest_old"]["path"] == ["studies", _b[0], "screen_numbers", _b[1], "old"], "loader_fix: the largest printed-rate move is the one named", [_b[0], _b[1]])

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
# the 16 Nov tier correction (design/data/tier_corrections.json): no setup is "shown to make money" any more; the phrase survives only in
# negations, in before-the-correction clauses and in the verdict legend (_meta.verdicts / verdict_rule)
TCF = doc("design/data/tier_corrections.json")
check(FJ["findings"]["in_motion_20"]["numbers"]["tier"] == TCF["corrections"][0]["corrected_tier"] == "LEAD"
      and FJ["findings"]["in_motion_20"]["numbers"]["tier_original"] == TCF["corrections"][0]["original_tier"] == "EDGE", "in_motion_20: tier from the correction, original kept")
check(all(F["verdict"] != "shown to make money" for F in FJ["findings"].values()), "no finding's verdict is 'shown to make money' after the correction")
check(FJ["_meta"]["lab_title_numbers"]["rows_edge"] == 0 and FJ["_meta"]["lab_title_numbers"]["rows_edge_before_correction"] == 1, "LAB title numbers: 0 pass after, 1 before")
NEG = re.compile(r"(\bnot\b|\bno\b|\bnone\b|\b0\b|cannot|read then as|before the|was ')[^.;:]{0,70}$", re.I)


def _strs(o, p=()):
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in ("source", "terms", "verdict"):
                yield from _strs(v, p + (k,))
    elif isinstance(o, list):
        for v in o:
            yield from _strs(v, p)
    elif isinstance(o, str):
        yield p, o


for p_, s_ in _strs(FJ["findings"]):
    for m_ in re.finditer(r"made money|shown to make money|makes money|MAKES MONEY", s_):
        check(bool(NEG.search(s_[:m_.start()])), f"'{m_.group(0)}' only in a negation or a before-the-correction clause: {'/'.join(map(str, p_))}", s_[max(0, m_.start() - 80):m_.end()])
check(not re.search(r"\b1 of 487\b", json.dumps(FJ, ensure_ascii=False)), "no '1 of 487' anywhere in findings.json")
# tonight's state by the study's own measure
ts = FJ["_meta"]["tonight_state"]
L = doc(ts["source"]["file"])
vals = sorted({r["market"] for r in L["rows"] if r.get("signal_date") == L["_meta"]["session"]})
check(len(vals) == 1 and ts["value"] == vals[0], "tonight's state re-reads from the leader ledger", vals)

for line in fails:
    print(line)
print(f"{passes} of {passes + len(fails)} PASS")
sys.exit(1 if fails else 0)
