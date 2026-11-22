#!/usr/bin/env python3
"""Forward paper lane COMBO_FORWARD_LANE (22 Nov 2026). PAPER ONLY: nothing is ever placed with a broker.
Every evening the frozen combination model (edge hunt O2's classifier, trained once: web/tools/models/runner_model_o2_v1.joblib) scores the
evening's liquid stocks; the lane records the model's 20 highest-scored (MODEL_20) and, beside them, the 20 strongest over the year to a month
ago (PLAIN_20, the control), each as a paper entry at the next session's open, and follows each for 60 sessions: a runner (a close +6 usual
daily moves above the entry before a close -3 below it), fell first, or neither. It answers, on evenings nobody has seen, whether the model's
20 hold more runners than the plain list's 20. Registration: design/COMBO_FORWARD_LANE_PREREG_2026-11-22.md (md5-guarded; read at 283 evenings) with design/COMBO_FORWARD_LANE_READ_AMENDMENT_2026-11-22.md (block-bootstrap range).
Measures and the outcome rule: web/tools/runner_model_core.py (tested equal to tools/research/edge_hunt_o.py's block).
DEPENDENCY: scikit-learn and joblib (the evening chain now needs both; the step refuses to run on a scikit-learn version other than the
model's). Refuses to run if the model file's md5, the core's md5, the registration's md5 or the rule fingerprint differ from the frozen ones.
Prices: the nightly store through panel_ca.load_panel() (env BHAV; about 480 sessions, enough for the 252-session lead).
Usage, from SatMaps/:
  BHAV=<folder> python3 web/tools/paper_combo_lane.py                         (writes web/public/data + design/data)
  BHAV=<folder> python3 web/tools/paper_combo_lane.py --out FILE [--old FILE]
  BHAV=<folder> python3 web/tools/paper_combo_lane.py --dry-run 2026-06-01 FILE [--old FILE]   (check only: evenings after that date, FILE outside the repo)
Test: python3 web/tools/test_paper_combo_lane.py (BHAV=<folder> adds the store checks)
"""
# ============================================================================================================== FROZEN 22 Nov 2026
REG_REL = "design/COMBO_FORWARD_LANE_PREREG_2026-11-22.md"
REG_MD5 = "aceba3bd6225b4bd2241e2547a433ab3"
AMEND_REL = "design/COMBO_FORWARD_LANE_READ_AMENDMENT_2026-11-22.md"   # the read's range is a block bootstrap; written with the ledger at 0 rows
AMEND_MD5 = "4b2b6f7a67499bd1e076811a303bae5a"
MODEL_REL = "web/tools/models/runner_model_o2_v1.joblib"
MODEL_MD5 = "9b96af36d8d672dcf72f374f858bb3c9"
CORE_REL = "web/tools/runner_model_core.py"
CORE_MD5 = "31a34e650578aac5e54c12a1ec4671ca"
SKLEARN = "1.9.1"
MODEL_LAST_TRAINING_EVENING = "2026-08-19"
START_AFTER = "2026-11-22"          # forward evenings: sessions dated after the freeze; the 20 Nov 2026 session is before it and is never entered
LANE = "COMBO_FORWARD_LANE"
TOPN = 20
LISTS = {"MODEL_20": "the 20 stocks of the evening's universe with the highest score of the frozen model",
         "PLAIN_20": "the 20 stocks of the evening's universe with the highest rank of the rise over the year to a month ago (close 21 sessions ago against 252 ago): the control"}
READ_AT, EARLY_AT, BOOT_DRAWS, BOOT_SEED, BLOCK = 283, 142, 2000, 20261122, 20
READ_RULE = ("Read once, at the first 283 forward evenings, when every row picked on them has finished: runners in 100 entered rows, MODEL_20 minus PLAIN_20, "
             "90% range by a moving-block bootstrap over the evenings in date order (blocks of 20 consecutive evenings, 2,000 draws, seed 20261122, 5th to 95th percentile; amendment of 22 Nov 2026). 'The model's 20 hold more runners' if the range is clear "
             "above zero, otherwise 'not shown'. One early stop at 142 evenings: if the model's 20 are behind with the whole range below zero, the lane stops with "
             "'the model's 20 hold fewer runners'. Running counts before then are counts, not a verdict. Evenings share most of their result with their neighbours, so at a true lead of 2.76 the chance of a clear read is about 24 in 100, not 80: "
             "'not shown' will mean this lane could not tell.")
# ==================================================================================================================================
import hashlib, inspect, json, os, sys, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1")   # scoring is per-row tree traversal: the same scores on any thread count; one thread avoids stalls on a shared machine
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); warnings.simplefilter("ignore")
import runner_model_core as R
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
OUT, KEEP = PUB / "paper_combo_lane.json", DATA / "paper_combo_lane.json"
FINISHED = ("runner", "fell first", "neither", "not entered")


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------- rule functions (in the fingerprint)
def picks(P, t, model):
    """evening t: the universe's stocks in each list's order (best first; ties keep the store's column order) with the value each list ranks by"""
    M, u = R.measures(P, t); idx = np.nonzero(u)[0]
    sc = model.predict_proba(M[idx])[:, 1] if idx.size else np.zeros(0); rk = M[idx, R.FEATS.index("rkyear")].astype(float)
    om = np.argsort(-sc, kind="stable"); op = np.argsort(-np.nan_to_num(rk, nan=-1e9), kind="stable")
    return {"MODEL_20": [(int(idx[i]), float(sc[i])) for i in om], "PLAIN_20": [(int(idx[i]), float(rk[i])) for i in op]}, M


def blocking(row, t):
    """a row blocks its stock in its list on evening t while it was picked before t and has not finished by t's close"""
    return row["pick_t"] < t and (row["finish_t"] is None or row["finish_t"] > t)


def follow(P, row):
    """the row's state from the store: entry at the open after the pick evening, then own_outcome on closes / entry open (split-adjusted ratios)"""
    t, j = row["pick_t"], row["j"]; e = t + 1
    if e >= P.T: return dict(status="entry next open", entry_session=None, entry_open=None, sessions=0, finish_t=None, decided_session=None, decided_close_x=None, best_close_x=None, worst_close_x=None)
    if not (np.isfinite(P.AO[e, j]) and P.AH[e, j] != P.AL[e, j]):
        return dict(status="not entered", entry_session=str(P.dates[e]), entry_open=None, sessions=0, finish_t=e, decided_session=str(P.dates[e]), decided_close_x=None, best_close_x=None, worst_close_x=None)
    ratios = P.AC[e:e + R.LONG, j] / P.AO[e, j]; word, k = R.own_outcome(ratios, row["usual_pct"])
    seen = ratios if k is None else ratios[:k + 1]; fin = np.isfinite(seen)
    rx = lambda x: round(float(x), 4)
    return dict(status=word or "open", entry_session=str(P.dates[e]), entry_open=round(float(P.O[e, j]), 2), sessions=int(seen.size), finish_t=None if k is None else e + k,
                decided_session=None if k is None else str(P.dates[e + k]), decided_close_x=None if k is None or not np.isfinite(ratios[k]) else rx(ratios[k]),
                best_close_x=rx(np.max(seen[fin])) if fin.any() else None, worst_close_x=rx(np.min(seen[fin])) if fin.any() else None)


def pooled(evs, lst):
    e = sum(v[lst]["entries"] for v in evs); r = sum(v[lst]["runners"] for v in evs); f = sum(v[lst]["fell_first"] for v in evs)
    return e, r, f


def read(evs, k):
    """the registered read on the first k evenings (each a per-list count of entered rows and runners): difference in runners per 100 and its block-bootstrap 90% range"""
    ev = evs[:k]; em, rm, _ = pooled(ev, "MODEL_20"); ep, rp, _ = pooled(ev, "PLAIN_20")
    d = 100 * (rm / em - rp / ep) if em and ep else float("nan")
    a = np.array([[v["MODEL_20"]["entries"], v["MODEL_20"]["runners"], v["PLAIN_20"]["entries"], v["PLAIN_20"]["runners"]] for v in ev], float)
    n = len(ev); L = max(1, min(BLOCK, n)); nb = -(-n // L)   # moving blocks of L consecutive evenings, joined and cut to n: neighbouring evenings stay together
    starts = np.random.default_rng(BOOT_SEED).integers(0, n - L + 1, (BOOT_DRAWS, nb)); idx = (starts[:, :, None] + np.arange(L)).reshape(BOOT_DRAWS, -1)[:, :n]; s = a[idx].sum(axis=1)
    with np.errstate(all="ignore"): bd = 100 * (s[:, 1] / s[:, 0] - s[:, 3] / s[:, 2])
    lo, hi = (float(np.nanpercentile(bd, 5)), float(np.nanpercentile(bd, 95))) if np.isfinite(bd).any() else (float("nan"), float("nan"))
    return {"evenings": len(ev), "model_runners_per_100": round(100 * rm / em, 2) if em else None, "plain_runners_per_100": round(100 * rp / ep, 2) if ep else None,
            "difference_per_100": round(d, 2) if np.isfinite(d) else None, "range90": [round(lo, 2), round(hi, 2)] if np.isfinite(lo) else None, "entries": {"MODEL_20": em, "PLAIN_20": ep}}


def verdict(r, early):
    if r["range90"] is None: return None
    if early: return "stopped: the model's 20 hold fewer runners" if r["difference_per_100"] < 0 and r["range90"][1] < 0 else None
    return "the model's 20 hold more runners" if r["range90"][0] > 0 else "not shown that the model's 20 hold more runners"


RULE_FUNCS = (picks, blocking, follow, pooled, read, verdict)


def fingerprint():
    parts = (REG_REL, REG_MD5, AMEND_REL, AMEND_MD5, BLOCK, MODEL_REL, MODEL_MD5, CORE_REL, CORE_MD5, SKLEARN, MODEL_LAST_TRAINING_EVENING, START_AFTER, LANE, TOPN, LISTS, READ_AT, EARLY_AT, BOOT_DRAWS, BOOT_SEED, READ_RULE,
             *(inspect.getsource(f) for f in RULE_FUNCS))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


FINGERPRINT = "906827614ae565a7"


def check_frozen():
    import sklearn
    for rel, want in ((REG_REL, REG_MD5), (AMEND_REL, AMEND_MD5), (MODEL_REL, MODEL_MD5), (CORE_REL, CORE_MD5)):
        got = md5(ROOT / rel)
        if got != want: raise SystemExit(f"{rel} changed (md5 {got} != {want}); refusing to run: a changed model, core or registration is a new lane")
    if sklearn.__version__ != SKLEARN: raise SystemExit(f"scikit-learn {sklearn.__version__} is not the model's {SKLEARN}; refusing to run")
    if fingerprint() != FINGERPRINT: raise SystemExit(f"frozen rules changed (fingerprint {fingerprint()} != {FINGERPRINT}); refusing to run: start a new ledger file instead")


# ---------------------------------------------------------------- the run (bookkeeping, not rules)
def public(row):
    return {k: row[k] for k in ("list", "sym", "pick_evening", "rank", "score", "usual_pct", "runner_level_x", "fall_level_x", "status", "entry_session", "entry_open", "sessions",
                                "decided_session", "decided_close_x", "best_close_x", "worst_close_x")}


def run(start_after, out_paths, old_path):
    check_frozen()
    import joblib, panel_ca
    model = joblib.load(ROOT / MODEL_REL); P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T = len(dates); col = {str(s): j for j, s in enumerate(P.syms)}; syms = [str(s) for s in P.syms]
    old = json.loads(Path(old_path).read_text(encoding="utf-8")) if old_path is not None and Path(old_path).exists() else None
    if old and old["_meta"].get("start_after") != start_after: raise SystemExit(f"the old ledger starts after {old['_meta'].get('start_after')}, not {start_after}")
    rows, evenings, conflicts = [], [], []
    for r in (old or {}).get("rows", []):                              # every old row is kept; a finished row exactly as first written
        j = col.get(r["sym"]); t = dates.index(r["pick_evening"]) if r["pick_evening"] in dates else None
        if j is None or t is None: conflicts.append(["row not in the store, kept as written", r["sym"], r["pick_evening"]]); rows.append({**r, "j": None, "pick_t": None, "finish_t": None, "frozen": True}); continue
        fin_t = dates.index(r["decided_session"]) if r["status"] in FINISHED and r["decided_session"] in dates else None
        rows.append({**r, "j": j, "pick_t": t, "finish_t": fin_t, "frozen": r["status"] in FINISHED})
    for row in rows:
        if not row["frozen"] and row["j"] is not None: row.update(follow(P, row))
    done = {e["evening"] for e in (old or {}).get("evenings", [])}; evenings = list((old or {}).get("evenings", []))
    new_t = [t for t in range(T) if dates[t] > start_after and dates[t] not in done]
    if new_t and new_t[0] < 252 + 60: raise SystemExit(f"the store is too short: evening {dates[new_t[0]]} has fewer than 312 sessions before it")
    for t in new_t:
        order, _ = picks(P, t, model); ev = {"evening": dates[t]}
        for lst, cand in order.items():
            top = cand[:TOPN]; blocked = {row["j"] for row in rows if row["list"] == lst and row["pick_t"] is not None and blocking(row, t)}; skipped = []
            usual = np.nanmean(P.rng[t - 19:t + 1], axis=0)
            for rank, (j, v) in enumerate(top, 1):
                if j in blocked: skipped.append(syms[j]); continue
                u = float(usual[j]); row = {"list": lst, "sym": syms[j], "j": j, "pick_t": t, "pick_evening": dates[t], "rank": rank, "score": round(v, 6), "usual_pct": u,
                                            "runner_level_x": round(1 + R.UP_USUAL * u / 100, 4), "fall_level_x": round(1 + R.DN_USUAL * u / 100, 4), "frozen": False}
                row.update(follow(P, row)); rows.append(row)
            ev[lst] = {"picked": len(top), "already_open": skipped}
        evenings.append(ev)
    evenings.sort(key=lambda e: e["evening"]); by_ev = {}
    for row in rows: by_ev.setdefault((row["pick_evening"], row["list"]), []).append(row)
    summary = []; leading_done = 0; still = True
    for ev in evenings:
        s = {"evening": ev["evening"]}
        for lst in LISTS:
            rr = by_ev.get((ev["evening"], lst), []); st = [r["status"] for r in rr]
            s[lst] = {"picked": ev[lst]["picked"], "already_open": len(ev[lst]["already_open"]), "new_rows": len(rr), "entries": sum(x not in ("not entered", "entry next open") for x in st),
                      "not_entered": st.count("not entered"), "waiting": st.count("entry next open"), "open": st.count("open"), "runners": st.count("runner"), "fell_first": st.count("fell first"), "neither": st.count("neither")}
        s["finished"] = all(s[l]["open"] == 0 and s[l]["waiting"] == 0 for l in LISTS); still = still and s["finished"]; leading_done += still; summary.append(s)
    om = (old or {}).get("_meta", {}); early = om.get("early_check"); first_read = om.get("read")
    if early is None and leading_done >= EARLY_AT:
        r = read(summary, EARLY_AT); early = {**r, "on": dates[-1], "result": verdict(r, True) or "no early stop: keep running"}
    if first_read is None and leading_done >= READ_AT and not (early or {}).get("result", "").startswith("stopped"):
        r = read(summary, READ_AT); first_read = {**r, "on": dates[-1], "result": verdict(r, False)}
    tot = {lst: {k: sum(s[lst][k] for s in summary) for k in ("new_rows", "entries", "not_entered", "waiting", "open", "runners", "fell_first", "neither")} for lst in LISTS}
    started = bool(evenings)
    if (early or {}).get("result", "").startswith("stopped"): status = early["result"]
    elif first_read: status = f"read: {first_read['result']}"
    elif started: status = f"running: {len(evenings)} forward evenings, {leading_done} finished toward the read at {READ_AT}"
    else: status = "not started: first evening is the next session (the first after 22 Nov 2026)"
    preview = None
    if not started:                                                       # shown before the first evening only; never entered, never counted
        order, _ = picks(P, T - 1, model)
        preview = {"evening": dates[-1], "note": "a preview of what the lists would be on the store's last evening, before the first forward evening: not entries, never counted",
                   **{lst: [{"rank": k + 1, "sym": syms[j], "score": round(v, 6)} for k, (j, v) in enumerate(order[lst][:TOPN])] for lst in LISTS}}
    out_rows = sorted((public(r) for r in rows), key=lambda r: (r["pick_evening"], r["list"], r["rank"]))
    meta = {"built_by": "web/tools/paper_combo_lane.py", "lane": LANE, "paper_only": True, "session": dates[-1], "store": f"{dates[0]}..{dates[-1]} ({T} sessions)", "loader": "web/tools/panel_ca.load_panel",
            "registration": REG_REL, "registration_md5": REG_MD5, "read_amendment": AMEND_REL, "read_amendment_md5": AMEND_MD5, "model": MODEL_REL, "model_md5": MODEL_MD5, "model_last_training_evening": MODEL_LAST_TRAINING_EVENING, "core": CORE_REL, "core_md5": CORE_MD5,
            "sklearn": SKLEARN, "fingerprint": fingerprint(), "fund_mask": R.context(P)["fund_source"], "start_after": start_after, "status": status, "lists": LISTS, "read_rule": READ_RULE,
            "what_this_is": "Every evening the frozen combination model's 20 top stocks and the 20 strongest over the year to a month ago are each taken as a paper entry at the next open and followed for 60 sessions: runner (+6 usual daily moves on a close before -3), fell first, or neither.",
            "what_it_is_not": "Not orders, not advice, not a verdict before the read: nothing is placed with a broker, no costs or sizing are modelled, and the counts before 283 finished evenings decide nothing.",
            "outcome_rule": "on closes, as ratios to the entry open (split-adjusted); a close at or under the lower level ends the row as fell first, also when a gap opens through it; a close reaching both levels (usual move 0) counts as fell first; 60 store sessions from the entry day",
            "counts_toward_read": {"forward_evenings": len(evenings), "finished_in_order": leading_done, "read_at": READ_AT, "early_check_at": EARLY_AT},
            "totals": tot, "early_check": early, "read": first_read, "finality": "rows are never dropped; a finished row is kept exactly as first written; an evening's picks are written once",
            "replay_conflicts": len(conflicts), "replay_conflict_examples": conflicts[:5]}
    doc = {"_meta": meta, "preview": preview, "evenings": evenings, "summary": summary, "rows": out_rows}
    txt = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    for p in out_paths: Path(p).write_text(txt, encoding="utf-8")
    print(f"combo lane {dates[-1]}: {status}; rows {len(out_rows)}; MODEL_20 runners {tot['MODEL_20']['runners']} fell {tot['MODEL_20']['fell_first']}; PLAIN_20 runners {tot['PLAIN_20']['runners']} fell {tot['PLAIN_20']['fell_first']}")
    return doc


def main(argv):
    old = Path(argv[argv.index("--old") + 1]) if "--old" in argv else None
    if "--dry-run" in argv:
        i = argv.index("--dry-run"); start, dst = argv[i + 1], Path(argv[i + 2]).resolve()
        if str(dst).startswith(str(ROOT.parent.resolve())): raise SystemExit(f"dry run writes outside the repo only: {dst}")
        return run(start, [dst], old)
    if "--out" in argv: return run(START_AFTER, [Path(argv[argv.index("--out") + 1])], old if old is not None else KEEP)
    return run(START_AFTER, [OUT, KEEP], KEEP)


if __name__ == "__main__":
    main(sys.argv[1:])
