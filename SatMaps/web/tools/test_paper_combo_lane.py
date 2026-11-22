#!/usr/bin/env python3
"""Tests for paper_combo_lane.py, COMBO_FORWARD_LANE (22 Nov 2026). Run, from SatMaps/: python3 web/tools/test_paper_combo_lane.py   (BHAV=<nightly store> adds the store checks)
Always (files only): registration, model, core md5s and the rule fingerprint; the model's sidecar; the published ledger (both copies identical, its _meta,
no stock open twice in a list, finished rows' outcomes agree with their recorded closes); the outcome rule and follow() on hand-made paths (a day that
touches both levels, a gap through the lower level, a locked next bar, a split during the follow); blocking(); read() arithmetic.
With BHAV (outputs to a temp folder only):
  1. a dry run with evenings after 2026-06-01: every entry price = the store's next open; PLAIN_20 = an independent ranking written here; MODEL_20 = the model's
     scores sorted here; every finished outcome = an independent walk of the closes; no stock open twice in a list on any evening;
  2. grow the store (cut at 2026-09-30, then full): finished rows of the cut run unchanged, the grown ledger = a fresh full run, 0 replay conflicts;
  3. idempotence: the same evening run again with its own output as the old ledger is byte-identical;
  4. the real run (tonight) twice is byte-identical, and is 'not started' with a 20 + 20 preview while no session after 22 Nov 2026 is in the store."""
import json, os, subprocess, sys, tempfile, warnings
from pathlib import Path
from types import SimpleNamespace
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import paper_combo_lane as L, runner_model_core as R
ok = bad = 0
def check(c, msg, got=None):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print("FAIL", msg, "" if got is None else got)

# ---- fingerprints and the sidecar
check(L.md5(ROOT / L.REG_REL) == L.REG_MD5, "registration md5")
check(L.md5(ROOT / L.AMEND_REL) == L.AMEND_MD5, "read amendment md5")
check(L.md5(ROOT / L.MODEL_REL) == L.MODEL_MD5, "model file md5")
check(L.md5(ROOT / L.CORE_REL) == L.CORE_MD5, "core md5")
check(L.fingerprint() == L.FINGERPRINT, "rule fingerprint", L.fingerprint())
S = json.loads((ROOT / L.MODEL_REL).with_suffix(".json").read_text(encoding="utf-8"))
check((S["joblib_md5"], S["core_md5"], S["registration_md5"], S["features"], S["last_training_evening"], S["versions"]["sklearn"], S["params"]) ==
      (L.MODEL_MD5, L.CORE_MD5, L.REG_MD5, R.FEATS, L.MODEL_LAST_TRAINING_EVENING, L.SKLEARN, R.MODEL_PARAMS), "sidecar agrees with the frozen constants")
check(S["rows_equal_edge_hunt_o2"] and S["training_rows"] == json.loads((ROOT / "design/data/edge_hunt_o2.json").read_text())["_meta"]["rows"], "trained on exactly O2's rows")
check(len(R.FEATS) == 38 and (L.TOPN, L.READ_AT, L.EARLY_AT, L.START_AFTER) == (20, 283, 142, "2026-11-22"), "frozen constants")

# ---- the published ledger, file only
def ledger_checks(doc, tag):
    m = doc["_meta"]; rows = doc["rows"]
    check((m["fingerprint"], m["model_md5"], m["core_md5"], m["registration_md5"]) == (L.FINGERPRINT, L.MODEL_MD5, L.CORE_MD5, L.REG_MD5), f"{tag}: _meta carries the fingerprints")
    check(all(e["evening"] > m["start_after"] for e in doc["evenings"]), f"{tag}: every evening is after the start")
    check(m["status"].startswith("not started") == (not doc["evenings"]) and (doc["preview"] is None) == bool(doc["evenings"]), f"{tag}: 'not started' and the preview only before the first evening")
    for lst in L.LISTS:
        by = {}
        for r in sorted((r for r in rows if r["list"] == lst), key=lambda r: r["pick_evening"]): by.setdefault(r["sym"], []).append(r)
        overlap = [s for s, rr in by.items() for a, b in zip(rr, rr[1:]) if a["decided_session"] is None or b["pick_evening"] < a["decided_session"]]
        check(not overlap, f"{tag} {lst}: a stock is never picked again before its row finished", overlap[:3])
        live = [r["sym"] for r in rows if r["list"] == lst and r["status"] in ("open", "entry next open")]
        check(len(live) == len(set(live)), f"{tag} {lst}: no stock open twice")
    for r in rows:
        if r["status"] == "runner": check(r["decided_close_x"] >= r["runner_level_x"] - 1e-4, f"{tag}: runner close at or over its level", r)
        if r["status"] == "fell first": check(r["decided_close_x"] <= r["fall_level_x"] + 1e-4, f"{tag}: fell-first close at or under its level", r)
        if r["status"] in ("runner", "fell first", "neither", "open"): check(r["entry_open"] is not None and r["entry_session"] > r["pick_evening"], f"{tag}: entered at a later session's open", r)
        check(abs(r["runner_level_x"] - (1 + 6 * r["usual_pct"] / 100)) < 1e-4 and abs(r["fall_level_x"] - (1 - 3 * r["usual_pct"] / 100)) < 1e-4, f"{tag}: levels are +6 / -3 usual moves")
    for s in doc["summary"]:
        for lst in L.LISTS: check(s[lst]["new_rows"] + s[lst]["already_open"] == s[lst]["picked"] <= L.TOPN, f"{tag} {s['evening']} {lst}: picked = new rows + already open")


pub, keep = ROOT / "web/public/data/paper_combo_lane.json", ROOT / "design/data/paper_combo_lane.json"
check(pub.read_bytes() == keep.read_bytes(), "the two ledger copies are identical")
ledger_checks(json.loads(pub.read_text(encoding="utf-8")), "published")

# ---- outcome rule and follow() on hand-made paths (usual move 2%: runner level x1.12, fall level x0.94)
def fake(o, h, l, c, raw_o=None):
    a = lambda x: np.array(x, float)[:, None]
    return SimpleNamespace(T=len(c), dates=[f"d{k:02d}" for k in range(len(c))], AO=a(o), AH=a(h), AL=a(l), AC=a(c), O=a(raw_o if raw_o is not None else o))
row = lambda: {"pick_t": 0, "j": 0, "usual_pct": 2.0}
f = L.follow(fake([100, 100, 100], [100, 115, 101], [100, 90, 99], [100, 100, 100]), row())
check(f["status"] == "open" and f["finish_t"] is None and f["entry_open"] == 100.0, "a day whose high and low touch both levels but closes between: judged on closes, still open", f)
f = L.follow(fake([100, 100, 100, 100], [100, 101, 113, 101], [100, 99, 92, 99], [100, 100, 93.5, 113]), row())
check((f["status"], f["decided_session"], f["decided_close_x"]) == ("fell first", "d02", 0.935), "the fall close comes first even though the same day's high passed the runner level", f)
f = L.follow(fake([100, 100, 80, 80], [100, 101, 82, 82], [100, 99, 79, 79], [100, 100, 81, 130]), row())
check((f["status"], f["decided_session"]) == ("fell first", "d02"), "a gap through the lower level: fell first on that day's close", f)
check(R.own_outcome([1.0], 0.0) == ("fell first", 0), "a close reaching both levels (usual 0): the loss is taken first")
f = L.follow(fake([100, 50, 50], [100, 50, 50], [100, 50, 50], [100, 50, 50]), row())
check((f["status"], f["entry_open"], f["finish_t"]) == ("not entered", None, 1), "a locked next bar (high = low): not entered, finished that session", f)
f = L.follow(fake([100, 200, 220], [100, 205, 230], [100, 195, 210], [100, 200, 225], raw_o=[100, 400, 220]), row())
check((f["status"], f["entry_open"]) == ("runner", 400.0), "entry price is the raw open; levels use split-adjusted ratios (225 / 200 = +12.5%)", f)
f = L.follow(fake([100], [100], [100], [100]), row())
check(f["status"] == "entry next open" and f["entry_session"] is None, "no session after the pick yet: entry next open")
c = [100.0] * 61; f = L.follow(fake(c, [101] * 61, [99] * 61, c), row())
check((f["status"], f["sessions"], f["decided_session"]) == ("neither", 60, "d60"), "60 sessions from the entry day without a level: neither on the 60th", f)
c = [100.0] * 60; f = L.follow(fake(c, [101] * 60, [99] * 60, c), row())
check(f["status"] == "open" and f["sessions"] == 59 and f["finish_t"] is None, "59 sessions from the entry day: still open", f)
c = [100.0] * 61 + [200.0]; f = L.follow(fake(c, [101] * 62, [99] * 62, c), row())
check((f["status"], f["decided_session"]) == ("neither", "d60"), "a close after the 60th session cannot make a runner", f)

# ---- blocking and the read
r0 = {"pick_t": 5, "finish_t": 9}
check(not L.blocking(r0, 5) and L.blocking(r0, 6) and L.blocking(r0, 8) and not L.blocking(r0, 9) and L.blocking({"pick_t": 5, "finish_t": None}, 40), "a row blocks from the evening after its pick until the evening it finishes")
evs = [{"MODEL_20": {"entries": 10, "runners": 4, "fell_first": 3}, "PLAIN_20": {"entries": 10, "runners": 2, "fell_first": 5}}] * 30
r = L.read(evs, 30)
check(r["difference_per_100"] == 20.0 and r["range90"] == [20.0, 20.0] and L.verdict(r, False) == "the model's 20 hold more runners" and L.verdict(r, True) is None, "read arithmetic and verdicts", r)
evs2 = [{"MODEL_20": {"entries": 10, "runners": k % 3, "fell_first": 0}, "PLAIN_20": {"entries": 10, "runners": 3 + k % 2, "fell_first": 0}} for k in range(40)]
r = L.read(evs2, 40)
check(r["range90"][1] < 0 and L.verdict(r, True) == "stopped: the model's 20 hold fewer runners" and L.verdict(r, False).startswith("not shown"), "behind with the range below zero: the early stop", r)

# the range respects neighbouring evenings: the same 200 evening counts in long runs give a wider range than the same counts alternating
run = [{"MODEL_20": {"entries": 10, "runners": 6 if (k // 25) % 2 else 1, "fell_first": 0}, "PLAIN_20": {"entries": 10, "runners": 3, "fell_first": 0}} for k in range(200)]
alt = [{"MODEL_20": {"entries": 10, "runners": 6 if k % 2 else 1, "fell_first": 0}, "PLAIN_20": {"entries": 10, "runners": 3, "fell_first": 0}} for k in range(200)]
ra, rb = L.read(run, 200), L.read(alt, 200)
check(ra["difference_per_100"] == rb["difference_per_100"] == 5.0 and (ra["range90"][1] - ra["range90"][0]) > 3 * (rb["range90"][1] - rb["range90"][0]) and ra["range90"][0] < 5.0 < ra["range90"][1],
      "block bootstrap: runs of like evenings widen the range, alternating evenings do not", (ra, rb))
check(L.read(run, 7)["range90"] is not None, "read on fewer evenings than one block still returns a range")

# ---- store checks
if os.environ.get("BHAV"):
    import joblib, panel_ca
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; col = {str(s): j for j, s in enumerate(P.syms)}; model = joblib.load(ROOT / L.MODEL_REL)
    tmp = Path(tempfile.mkdtemp(prefix="combo_lane_")); step = [sys.executable, "-W", "ignore", str(HERE / "paper_combo_lane.py")]
    def go(args, env_extra=None):
        r = subprocess.run(step + args, capture_output=True, text=True, env={**os.environ, **(env_extra or {})}, cwd=ROOT)
        if r.returncode: print(r.stdout, r.stderr)
        return r.returncode == 0
    A, B, C, B2 = tmp / "A.json", tmp / "B.json", tmp / "C.json", tmp / "B2.json"
    check(go(["--dry-run", "2026-06-01", str(A)], {"STALK_UNTIL": "2026-09-30"}), "dry run on the store cut at 2026-09-30")
    check(go(["--dry-run", "2026-06-01", str(B), "--old", str(A)]), "dry run on the full store, grown from the cut")
    check(go(["--dry-run", "2026-06-01", str(C)]), "fresh dry run on the full store")
    check(go(["--dry-run", "2026-06-01", str(B2), "--old", str(B)]), "the full store again, its own output as the old ledger")
    a, b, cc = (json.loads(p.read_text(encoding="utf-8")) for p in (A, B, C))
    ledger_checks(b, "dry run")
    fin_a = {(r["list"], r["sym"], r["pick_evening"]): r for r in a["rows"] if r["status"] in L.FINISHED}; rows_b = {(r["list"], r["sym"], r["pick_evening"]): r for r in b["rows"]}
    check(fin_a and all(rows_b.get(k) == r for k, r in fin_a.items()), f"growing the store leaves every finished row unchanged ({len(fin_a)} rows)")
    # the cut store's split adjustment can differ from the full store's in the last float digit (rows keep the usual move as first written), so usual_pct is compared to 1e-12
    same = len(b["rows"]) == len(cc["rows"]) and all(set(x) == set(y) and all(x[k] == y[k] for k in x if k != "usual_pct") and abs(x["usual_pct"] / y["usual_pct"] - 1) < 1e-12 for x, y in zip(b["rows"], cc["rows"]))
    check(same and b["evenings"] == cc["evenings"] and b["summary"] == cc["summary"] and b["_meta"]["replay_conflicts"] == 0, "grown ledger = a fresh full run (usual move to 1e-12), 0 replay conflicts")
    check(B.read_bytes() == B2.read_bytes(), "idempotent: the same evening again changes nothing (byte-identical)")
    check(len(b["evenings"]) > 60 and sum(s["finished"] for s in b["summary"]) > 0, "the dry run has evenings and finished ones", len(b["evenings"]))
    # every entry = the next open; outcomes by an independent walk; the picks by an independent ranking
    n_e = n_w = 0
    for r in b["rows"]:
        j = col[r["sym"]]; t = dates.index(r["pick_evening"]); e = t + 1
        if r["entry_open"] is not None:
            check(r["entry_session"] == dates[e] and abs(r["entry_open"] - round(float(P.O[e, j]), 2)) < 1e-9, "entry price = the store's next open", r); n_e += 1
            cl = P.AC[e:e + 60, j] / P.AO[e, j]; up, dn = 1 + 0.06 * r["usual_pct"], 1 - 0.03 * r["usual_pct"]; w = None
            for k, x in enumerate(cl):
                if np.isfinite(x) and x <= dn: w = ("fell first", dates[e + k]); break
                if np.isfinite(x) and x >= up: w = ("runner", dates[e + k]); break
            if w is None and len(cl) == 60: w = ("neither", dates[e + 59])
            check((r["status"], r["decided_session"]) == (w or ("open", None)), "outcome = an independent walk of the closes", (r, w)); n_w += 1
    print(f"entries checked against the next open: {n_e}; outcomes re-walked: {n_w}")
    import patterns_core as PC, asym_core as As
    fund = As.fund_symbol_mask(P)
    for ev in b["evenings"][::25][:4]:
        t = dates.index(ev["evening"]); u = PC.universe(P, t, fund); idx = np.nonzero(u)[0]
        with np.errstate(all="ignore"): ry = P.AC[t - 21, idx] / P.AC[t - 252, idx] - 1
        ordr = sorted(range(idx.size), key=lambda i: (-(ry[i] if np.isfinite(ry[i]) else -1e9), i))[:20]; want = [str(P.syms[idx[i]]) for i in ordr]
        got = [r["sym"] for r in b["rows"] if r["list"] == "PLAIN_20" and r["pick_evening"] == ev["evening"]] + ev["PLAIN_20"]["already_open"]
        check(sorted(got) == sorted(want), f"{ev['evening']}: PLAIN_20 = the 20 strongest over the year to a month ago, ranked here", (sorted(set(want) - set(got)), sorted(set(got) - set(want))))
        M, _ = R.measures(P, t); sc = model.predict_proba(M[idx])[:, 1]; want = [str(P.syms[idx[i]]) for i in np.argsort(-sc, kind="stable")[:20]]
        got = [r["sym"] for r in b["rows"] if r["list"] == "MODEL_20" and r["pick_evening"] == ev["evening"]] + ev["MODEL_20"]["already_open"]
        check(sorted(got) == sorted(want), f"{ev['evening']}: MODEL_20 = the model's 20 highest scores")
    # the real run: tonight
    T1, T2 = tmp / "t1.json", tmp / "t2.json"
    check(go(["--out", str(T1), "--old", str(tmp / "none.json")]) and go(["--out", str(T2), "--old", str(T1)]), "the real run twice")
    check(T1.read_bytes() == T2.read_bytes(), "the real run twice is byte-identical")
    t1 = json.loads(T1.read_text(encoding="utf-8")); ledger_checks(t1, "tonight")
    if dates[-1] <= L.START_AFTER:
        check(t1["_meta"]["status"].startswith("not started") and not t1["rows"] and all(len(t1["preview"][k]) == 20 for k in L.LISTS), "before the first forward evening: not started, no rows, a 20 + 20 preview")
else:
    print("BHAV not set: the store checks skipped")
print(f"{ok} passed, {bad} failed"); sys.exit(1 if bad else 0)
