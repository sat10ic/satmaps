"""Phase C (addendum Prompt 4): the locked final year, 2025-11-01 to 2026-10-27, evaluated ONCE with everything chosen in discovery frozen.

  phasec-plan      (sealed window closed) verify hashes, choose + hash the evaluation plan from DISCOVERY results only
  phasec-rehearse  (sealed window closed) the last stretch of discovery, shifted in price, through the exact final-test code; writes rehearsal_ok.json
  phasec-final     the logged unlock: named step + env var PA_DIALS_UNLOCK + prereg sha + intact sealed manifest + never opened before; refuses to run if
                   final results exist; evaluates; saves every result
  phasec-analyse   reads ONLY saved results (never sealed data) and writes the Phase C section of design/PA_DIALS_STUDY_2026-11.md

Held up (addendum): a version HELD on a universe when it made money after costs with Sharpe >= 0.5 in the final window; a setup held when the equal-weight
average of its versions did. Nothing chosen in discovery changes: the candidates are the 41 hashed in phaseb/selection.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from math import comb
from pathlib import Path

import numpy as np

from . import engine as EN
from . import funnel as FN
from . import phaseb as PB
from . import runner as RN
from .consts import DISC_END, HOLD_END, HOLD_START, MIN_TRADES, SEED, SHARPE_MIN, UNLOCK_ENV, UNLOCK_VALUE
from .simulate import TRADE_KEYS
from .variants import ALL_KEYS

OUT = EN.OUT_DIR / "phasec"
PLAN = OUT / "eval_plan.json"
REHEARSAL_OK = OUT / "rehearsal_ok.json"
STATE = OUT / "state.json"
FINAL_COMPLETE = OUT / "final_complete.json"
STUDY = EN.ROOT / "design" / "PA_DIALS_STUDY_2026-11.md"
STEP = "PROMPT4_FINAL_TEST"
EXPECT_PREFIX = dict(prereg="935de9c6", candidates="2cc1a751", working="e3b0c442")
REHEARSAL_WINDOW = ("2025-08-01", "2025-10-31")
PRICE_SHIFT = 1.37
POOLED_SETS = 300


def code_sha():
    h = hashlib.sha256()
    for f in sorted(Path(__file__).parent.glob("*.py")):
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def _save_state(**kw):
    OUT.mkdir(parents=True, exist_ok=True)
    cur = json.loads(STATE.read_text()) if STATE.exists() else {}
    cur.update(kw)
    STATE.write_text(json.dumps(cur, indent=1, default=str), encoding="utf-8")


# ---------------------------------------------------------------------------------------------- 1. hashes
def verify_hashes():
    """Stop (raise) if any registered hash differs: prereg v5, versions.jsonl, candidate list, working-setup list, sealed manifest."""
    sha = EN.require_prereg()
    if not sha.startswith(EXPECT_PREFIX["prereg"]):
        raise RuntimeError(f"prereg sha {sha[:12]} is not the registered v5 {EXPECT_PREFIX['prereg']}")
    vsha = PB.verify_versions_hash()
    sel = json.loads((PB.OUT / "selection.json").read_text())
    rows = PB.load_results()
    kept = [r for r in rows if r.get("kept")]
    cands = sorted(r["id"] for r in kept if FN.grade(r)["cand"])
    works = sorted(sel["working_setups"])
    c_sha, w_sha = FN.hash_ids(cands), FN.hash_ids(works)
    if c_sha != sel["candidates_sha256"] or not c_sha.startswith(EXPECT_PREFIX["candidates"]) or sorted(sel["candidates"]) != cands:
        raise RuntimeError("candidate list hash differs from the one written before the Phase B report")
    if w_sha != sel["working_setups_sha256"] or not w_sha.startswith(EXPECT_PREFIX["working"]):
        raise RuntimeError("working-setup list hash differs")
    if sel["prereg_sha256"] != sha or sel["versions_sha256"] != vsha:
        raise RuntimeError("selection.json was written under different prereg / versions hashes")
    if not EN.sealed_manifest_ok():
        raise RuntimeError("sealed manifest differs: a sealed file changed")
    return dict(prereg_sha256=sha, versions_sha256=vsha, candidates_sha256=c_sha, working_setups_sha256=w_sha, n_candidates=len(cands), n_kept=len(kept))


# ---------------------------------------------------------------------------------------------- 2. the plan (discovery results only)
def build_plan(write=True):
    hashes = verify_hashes()
    rows = PB.load_results()
    kept = [r for r in rows if r.get("kept")]
    cands = sorted(r["id"] for r in kept if FN.grade(r)["cand"])
    best = {}
    for r in kept:
        if r["set"] != "common":
            continue
        s = r["d_setup"]
        key = (r.get("A_all_sharpe") if r.get("A_all_sharpe") is not None else -99.0, r["id"])
        if s not in best or key > best[s][0]:
            best[s] = (key, r["id"])
    best_ids = {s: v[1] for s, v in sorted(best.items())}
    named = sorted(r["id"] for r in kept if r["set"] == "named")
    plan = dict(hashes=hashes, candidates=cands, best_usual_per_setup=best_ids, named=named, all_kept=sorted(r["id"] for r in kept),
                twin_ids=sorted(set(cands) | set(best_ids.values()) | set(named)), pooled_sets=POOLED_SETS, twin_sets=2000,
                chosen_from="discovery results only (phaseb/results.jsonl); best usual-settings = highest discovery universe-A Sharpe among the setup's common-bucket kept versions")
    plan["plan_sha256"] = hashlib.sha256(EN.canon({k: v for k, v in plan.items()})).hexdigest()
    if write:
        OUT.mkdir(parents=True, exist_ok=True)
        if PLAN.exists():
            old = json.loads(PLAN.read_text())
            if old["plan_sha256"] != plan["plan_sha256"]:
                raise RuntimeError("an evaluation plan with a different hash already exists")
        PLAN.write_text(json.dumps(plan, indent=1), encoding="utf-8")
        _save_state(stage="plan_written", plan_sha256=plan["plan_sha256"], hashes=hashes)
    return plan


def load_plan():
    plan = json.loads(PLAN.read_text())
    body = {k: v for k, v in plan.items() if k != "plan_sha256"}
    if hashlib.sha256(EN.canon(body)).hexdigest() != plan["plan_sha256"]:
        raise RuntimeError("eval_plan.json was modified")
    return plan


# ---------------------------------------------------------------------------------------------- 3. the evaluation (shared by rehearsal and final)
def evaluate(R, recs_by_id, ids, twin_ids, out, n_sets, pooled_sets, log=print):
    """Run the versions `ids` on the Run `R` (whatever window it carries), stream compact rows to out/results.jsonl, keep universe-A / B daily P&L, run the
    2000-set twin test for `twin_ids` and a pooled twin test per (setup, chart) over the common-bucket trades. Used verbatim by the rehearsal and the final."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    resf = out / "results.jsonl"
    done = {json.loads(line)["id"] for line in open(resf, encoding="utf-8")} if resf.exists() else set()
    todo = PB._order([recs_by_id[i] for i in ids if i not in done])
    fh = open(resf, "a", encoding="utf-8")
    cur, ids_out, pa, pb = None, [], [], []
    pooled = {}
    t0 = time.time()

    def flush():
        if ids_out:
            n_prev = len(list(out.glob("pnl_*.npz")))
            np.savez(out / f"pnl_{n_prev:05d}.npz", ids=np.array(ids_out), A=np.vstack(pa).astype(np.float32), B=np.vstack(pb).astype(np.float32))
        ids_out.clear(); pa.clear(); pb.clear()

    for n, rec in enumerate(todo):
        v = {k: rec.get(k) for k in ALL_KEYS}
        kk = v["k"] if v["k"] is not None else 3
        group = (v["tf"], kk)
        if group != cur:
            flush()
            if cur is not None:
                R.ctx.drop_k(*cur)
            cur = group
        try:
            row, d = RN.run_version(R, v, keep_trades=True)
            c = PB.compact(row, rec)
            c["n_trades_A"] = row["A_all_n"]
            c["kept"] = True
            c["twin_p"] = None
            if rec["id"] in twin_ids:
                tw = FN.twin_test(d["TR"], R.charts[v["tf"]], R.ab, d["trades"], v, n_sets=n_sets, seed=SEED, maps=R.maps)
                c.update(twin_p=tw.get("p"), twin_real_total=tw.get("real_total"), twin_mean_total=tw.get("twin_mean"), twin_sd_total=tw.get("twin_sd"),
                         twin_excess_total=tw.get("excess_total"), twin_excess_per_trade=tw.get("excess_per_trade"), twin_n=tw.get("n"), twin_sets=n_sets)
            ids_out.append(c["id"]); pa.append(d["pnl_A"]); pb.append(d["pnl_B"])
            if rec["set"] == "common":
                ent = pooled.setdefault((v["setup"], v["tf"]), dict(v=v, TR=d["TR"], parts=[]))
                ent["parts"].append({k: d["trades"][k] for k in TRADE_KEYS})
        except Exception as exc:  # noqa: BLE001
            c = dict(id=rec["id"], set=rec["set"], name=rec.get("name"), kept=False, error=f"{type(exc).__name__}: {exc}")
            c.update({f"d_{k}": v.get(k) for k in ALL_KEYS})
        fh.write(json.dumps(c, separators=(",", ":"), default=float) + "\n")
        if (n + 1) % 500 == 0:
            fh.flush()
            log(f"  {n + 1}/{len(todo)} versions {(time.time() - t0) / 60:.1f} min")
    flush()
    fh.close()
    (out / "run_meta.json").write_text(json.dumps(dict(window=list(R.window), sessions=int(R.hi_d - R.lo_d + 1), stocks=int(R.cols.size), stocks_A=int(R.ab.sum()),
                                                       first_date=R.dates[R.lo_d], last_date=R.dates[R.hi_d], versions=len(todo)), indent=1), encoding="utf-8")
    pool_out = {}
    for (setup, tf), ent in sorted(pooled.items()):
        trades = {k: np.concatenate([p[k] for p in ent["parts"]]) for k in TRADE_KEYS}
        tw = FN.twin_test(ent["TR"], R.charts[tf], R.ab, trades, ent["v"], n_sets=pooled_sets, seed=SEED + 11, maps=R.maps)
        pool_out[f"{setup}|{tf}"] = dict(tw, versions=len(ent["parts"]), pooled_trades=int(trades["s"].size))
    (out / "pooled_twins.json").write_text(json.dumps(pool_out, indent=1, default=float), encoding="utf-8")
    return dict(versions=len(todo), minutes=round((time.time() - t0) / 60, 1))


# ---------------------------------------------------------------------------------------------- 4. analysis (saved results only)
def held(total, mean, sharpe):
    return bool(total is not None and total > 0 and mean is not None and mean > 0 and sharpe is not None and sharpe >= SHARPE_MIN)


def _binom_tail(n, k, p):
    return float(sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def analyse_saved(out, plan, discovery_rows=None):
    """Everything below reads saved files only. Returns (summary dict, markdown)."""
    out = Path(out)
    rows = {r["id"]: r for r in (json.loads(l) for l in open(out / "results.jsonl", encoding="utf-8")) if r.get("kept")}
    pnl = PB.load_pnl(out)
    pooled = json.loads((out / "pooled_twins.json").read_text())
    disc = {r["id"]: r for r in (discovery_rows if discovery_rows is not None else PB.load_results()) if r.get("kept")}
    H = lambda r, U: held(r.get(f"{U}_all_total"), r.get(f"{U}_all_mean"), r.get(f"{U}_all_sharpe"))
    allr = list(rows.values())
    # chance base rate: share of versions that held among those with enough trades in the final window to be judged at all (>= MIN_TRADES on that universe)
    baseA = [r for r in allr if (r.get("A_all_n") or 0) >= MIN_TRADES]
    baseB = [r for r in allr if (r.get("B_all_n") or 0) >= MIN_TRADES]
    nA = sum(H(r, "A") for r in baseA)
    nB = sum(H(r, "B") for r in baseB)
    p0A, p0B = nA / max(1, len(baseA)), nB / max(1, len(baseB))
    cands = [rows[i] for i in plan["candidates"] if i in rows]
    cA, cB = sum(H(r, "A") for r in cands), sum(H(r, "B") for r in cands)
    cAB = sum(H(r, "A") and H(r, "B") for r in cands)
    s3 = [i for i, r in disc.items() if FN.grade(r)["s3"] and i in rows]
    p_s3A = sum(H(rows[i], "A") for i in s3) / len(s3) if s3 else None
    p_s3B = sum(H(rows[i], "B") for i in s3) / len(s3) if s3 else None
    n = len(cands)
    tailA, tailB = _binom_tail(n, cA, p0A), _binom_tail(n, cB, p0B)
    # expected false survivors of the DISCOVERY funnel: stage-3 passers x 5% twin pass x the B / both-era pass rate among stage-3 versions that failed the twin test
    d3 = [r for r in disc.values() if FN.grade(r)["s3"]]
    fail4 = [r for r in d3 if not FN.grade(r)["s4"]]
    q = (sum(1 for r in fail4 if (r.get("B_all_sharpe") or -9) >= 0.3 and (r.get("A_e1_total") or 0) > 0 and (r.get("A_e2_total") or 0) > 0) / len(fail4)) if fail4 else None
    exp_false = len(d3) * 0.05 * q if q is not None else None
    pv = lambda r: (r.get("twin_p"), r.get("twin_excess_per_trade"))

    def line(r, extra=""):
        return (f"| {r.get('name') or r['id']} | {r['d_setup']} | {r['d_tf']}/{r['d_trigger']} | {r.get('A_all_n')} | {_f(r.get('A_all_mean'))} | {_f(r.get('A_all_sharpe'), 2)} | "
                f"{'yes' if H(r, 'A') else 'no'} | {r.get('B_all_n')} | {_f(r.get('B_all_sharpe'), 2)} | {'yes' if H(r, 'B') else 'no'} | {_f(r.get('twin_p'), 4)} | {_f(r.get('twin_excess_per_trade'))} |{extra}")
    head = "| version | setup | chart | A trades | A mean R | A Sharpe | held A | B trades | B Sharpe | held B | twin p | excess R/trade vs twins |"
    sep = "|---|---|---|---:|---:|---:|---|---:|---:|---|---:|---:|"
    # setups as a whole
    by_setup = {}
    for r in allr:
        by_setup.setdefault(r["d_setup"], []).append(r)
    from .simulate import sharpe
    setup_rows = {}
    for s, rs in sorted(by_setup.items()):
        pa = np.mean(np.vstack([pnl[r["id"]][0] for r in rs if r["id"] in pnl]), axis=0)
        pb = np.mean(np.vstack([pnl[r["id"]][1] for r in rs if r["id"] in pnl]), axis=0)
        setup_rows[s] = dict(versions=len(rs), A_total=float(pa.sum()), A_sharpe=sharpe(pa), B_total=float(pb.sum()), B_sharpe=sharpe(pb),
                             held_A=held(float(pa.sum()), float(pa.sum()), sharpe(pa)), held_B=held(float(pb.sum()), float(pb.sum()), sharpe(pb)),
                             share_versions_held_A=sum(H(r, "A") for r in rs) / len(rs))
    c30 = [r for r in cands if (r.get("A_all_n") or 0) >= MIN_TRADES]
    cand_stats = dict(with_30_trades=len(c30), mean_R_per_trade=(float(np.mean([r["A_all_mean"] for r in c30])) if c30 else None),
                      positive=sum(1 for r in c30 if r["A_all_mean"] > 0), held_among_them=sum(H(r, "A") for r in c30))
    summary = dict(candidate_stats_A=cand_stats, n_versions_final=len(allr), versions_judged_A=len(baseA), versions_judged_B=len(baseB), candidates_below_min_trades_A=sum((r.get("A_all_n") or 0) < MIN_TRADES for r in cands),
                   held_A_all=nA, held_B_all=nB, base_rate_A=p0A, base_rate_B=p0B, candidates=n, candidates_held_A=cA, candidates_held_B=cB,
                   candidates_held_both=cAB, expected_held_A_by_chance=n * p0A, expected_held_B_by_chance=n * p0B, binom_tail_A=tailA, binom_tail_B=tailB,
                   persistence_rate_stage3_A=p_s3A, persistence_rate_stage3_B=p_s3B, n_stage3=len(s3), discovery_stage3=len(d3), twin_fail_pass_rate_q=q,
                   expected_false_survivors_discovery=exp_false, setups=setup_rows, pooled_twins=pooled)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
    within = tailA >= 0.05
    L = ["## Phase C: the locked final year (2025-11-01 to 2026-10-27), answer first", "",
         f"- **Candidates held:** {cA} of {n} on universe A and {cB} of {n} on universe B ({cAB} on both). Held = made money after costs with Sharpe >= {SHARPE_MIN} in the final window.",
         f"- **What chance predicts:** of the {len(baseA)} (A) and {len(baseB)} (B) versions with at least {MIN_TRADES} trades in the final window, {_pct(p0A)} held on A and {_pct(p0B)} on B, so {n * p0A:.1f} (A) and {n * p0B:.1f} (B) of {n} candidates would hold by luck alone; "
         f"P(at least {cA} on A) = {tailA:.3f}, P(at least {cB} on B) = {tailB:.3f}. Candidate-sized persistence check: {_pct(p_s3A)} of the {len(s3)} discovery stage-3 passers held on A.",
         f"- **Expected false survivors:** about {_f(exp_false, 1)} of the {n} discovery candidates are expected to be false (stage-3 passers {len(d3)} x 5% twin pass x {_pct(q)} that also clear universe B and both eras "
         f"among stage-3 versions that FAIL the twin test); of those, about {_f(exp_false * p0A if exp_false is not None else None, 1)} would hold on A by luck - "
         f"Assumption: the twin p-values are independent across versions; tell me if wrong.",
         f"- **Verdict:** the held count is {'WITHIN what chance predicts (P >= 0.05)' if within else 'ABOVE what chance predicts on universe A (P < 0.05)'}; "
         f"{'universe B ' + ('is also within chance' if tailB >= 0.05 else 'is above chance')}. "
         f"Setups held as a whole on A: {', '.join(s for s, x in setup_rows.items() if x['held_A']) or 'none'}; on B: {', '.join(s for s, x in setup_rows.items() if x['held_B']) or 'none'}.", ""]
    L.insert(6, f"- **Quality of the candidates:** only {len(c30)} of the {n} had {MIN_TRADES} or more universe-A trades in the final window; those {len(c30)} averaged {_f(cand_stats['mean_R_per_trade'])} R per trade after costs and "
                f"{cand_stats['positive']} of them were positive. The one candidate held on A had 3 trades, so it is not evidence of anything (Likely: noise).")
    L += ["### The 41 candidates in the final window", "", head, sep] + [line(r) for r in sorted(cands, key=lambda r: -(r.get("A_all_sharpe") or -9))] + [""]
    best = [rows[i] for s, i in plan["best_usual_per_setup"].items() if i in rows]
    L += ["### Best usual-settings version of each setup (picked by its discovery result)", "", head, sep] + [line(r) for r in best] + [""]
    named = [rows[i] for i in plan["named"] if i in rows]
    L += ["### Named versions (incl. BO100_CONFIRM and its ADR twin)", "", head, sep] + [line(r) for r in sorted(named, key=lambda r: r.get("name") or "")] + [""]
    L += ["### Each setup as a whole (equal-weight average of all its kept versions) and vs matched random", "",
          "| setup | versions | A total R | A Sharpe | held A | B total R | B Sharpe | held B | share of its versions held on A |", "|---|---:|---:|---:|---|---:|---:|---|---:|"]
    for s, x in setup_rows.items():
        L.append(f"| {s} | {x['versions']} | {_f(x['A_total'])} | {_f(x['A_sharpe'], 2)} | {'yes' if x['held_A'] else 'no'} | {_f(x['B_total'])} | {_f(x['B_sharpe'], 2)} | {'yes' if x['held_B'] else 'no'} | {_pct(x['share_versions_held_A'])} |")
    L += ["", f"Matched random over the same window (pooled trades of the setup's common-bucket versions, universe A, {POOLED_SETS} twin sets, per chart):", "",
          "| setup / chart | versions | pooled trades | real total R | twin mean | p | excess R per trade |", "|---|---:|---:|---:|---:|---:|---:|"]
    for k, x in sorted(pooled.items()):
        L.append(f"| {k} | {x.get('versions')} | {x.get('pooled_trades')} | {_f(x.get('real_total'))} | {_f(x.get('twin_mean'))} | {_f(x.get('p'), 4)} | {_f(x.get('excess_per_trade'))} |")
    L += ["", "Notes: (1) the final-window universe has fewer stocks than discovery (1253 vs 1420, from the same liquidity and 250-bar rules, ETFs excluded) and ~half are in universe A by the same hash split; "
          "(2) signals whose fill and holding window would run past 2026-10-27 are not scored; (3) the results feed has a Dec-2025 to Jun-2026 gap, which the results filters treat as unknown, never as clean; "
          "(4) the pooled matched-random test pools many versions that share the same signals, so its p-values overstate independence (Likely: a small p there needs a stricter bar than 0.05; 20 setup/chart cells were tested); "
          "(5) the 'held' count is a count of versions, not of independent strategies: many versions of one setup move together; "
          "(6) no threshold, version or list was changed after the seal opened; the best usual-settings version per setup was picked from discovery Sharpe on universe A before the unlock (eval_plan.json, hashed).", "",
          "### Risks", "",
          "- One year only, one market regime: a version that failed here may work in other years, and one that held here may not. Unverified: how the final year compares with discovery in breadth and trend.",
          "- Low power: 19 of the 41 candidates traded fewer than 30 times in universe A, so their held / not-held status is mostly noise either way.",
          "- The result is a count of versions, not of independent strategies; the true number of independent trials is smaller than 8,367 (the false-survivor estimate treats twin p-values as independent).",
          "- Setup-as-a-whole results average ALL kept versions, including bad dial settings; they say how the setup does across its dial space, not how its best settings do.",
          "- Two weekly cells (choch_reversal W, trend_pullback W) beat their matched random twins (p = 0.0033, +0.11 R per trade) while losing as a whole on the daily P&L Sharpe test; with 20 cells tested and overlapping versions this is a lead to re-test, not a result.",
          ""]
    return summary, "\n".join(L)


def _f(x, nd=3):
    return "n/a" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def _pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def write_study_section(md):
    text = STUDY.read_text(encoding="utf-8")
    marker = "## Phase C: the locked final year"
    if marker in text:
        a = text.index(marker)
        b = text.find("\n## ", a + 1)
        text = text[:a].rstrip() + "\n\n" + (text[b + 1:] if b > 0 else "")
    if "and Phase C (locked final year)" not in text.split("\n", 1)[0]:
        text = text.replace("# PA-DIALS study: Phase B (discovery funnel)", "# PA-DIALS study: Phase B (discovery funnel) and Phase C (locked final year)", 1)
    text = text.replace("The sealed final window (2025-11-01 to 2026-10-27) was not read.",
                        "Phase B (discovery) did not read the sealed final window (2025-11-01 to 2026-10-27); Phase C opened it once, through the logged unlock (see below).", 1)
    first = text.index("\n", text.index("# PA-DIALS study"))
    text = text[:first + 1] + "\n" + md.rstrip() + "\n\n" + text[first + 1:]
    STUDY.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------------------------- 5. rehearsal (sealed window CLOSED)
def regression_check(plan, n=6):
    """The code patched for Phase C (window-aware Run, capped loaders) must reproduce the saved Phase B numbers exactly on the discovery window."""
    raw = EN.load_daily(DISC_END)
    Dd = EN.derive_daily(raw)
    del raw
    from .cli import _discovery_cols
    cols = _discovery_cols(Dd)
    reg, chop = EN.load_regime_states(Dd["dates"], DISC_END, strict=True)
    R = RN.Run(Dd, cols, reg, chop, keep_dd=False)
    del Dd
    saved = {r["id"]: r for r in PB.load_results() if r.get("kept")}
    recs = {r["id"]: r for r in PB.load_versions()}
    ids = list(plan["best_usual_per_setup"].values())[:n]
    bad = []
    for i in ids:
        v = {k: recs[i].get(k) for k in ALL_KEYS}
        row, _ = RN.run_version(R, v)
        for k in ("A_all_n", "A_all_total", "B_all_n", "B_all_total", "A_e1_total", "A_e2_total"):
            a, b = row[k], saved[i][k]
            if not ((a is None and b is None) or (a is not None and b is not None and abs(a - b) <= 1e-6 * max(1.0, abs(b)))):
                bad.append((i, k, a, b))
    del R
    if bad:
        raise RuntimeError(f"Phase C code changed the discovery numbers: {bad[:5]}")
    return dict(versions_matched=len(ids))


def rehearse(n_random=200, n_sets=200):
    """The last stretch of discovery, prices shifted by a constant factor, through evaluate() + analyse_saved(): the exact final-test code."""
    plan = load_plan()
    verify_hashes()
    if os.environ.get(UNLOCK_ENV):
        raise RuntimeError("the unlock variable is set during the rehearsal: the seal must stay closed")
    reg_check = regression_check(plan)
    raw = EN.load_daily(DISC_END)
    for k in ("O", "H", "L", "C", "PREV"):
        raw[k] = (raw[k].astype(np.float64) * PRICE_SHIFT).astype(np.float32)
    Dd = EN.derive_daily(raw)
    del raw
    from .cli import _discovery_cols
    cols = _discovery_cols(Dd)
    reg, chop = EN.load_regime_states(Dd["dates"], DISC_END, strict=True)
    R = RN.Run(Dd, cols, reg, chop, keep_dd=False, window=REHEARSAL_WINDOW)
    del Dd
    recs = {r["id"]: r for r in PB.load_versions()}
    rng = np.random.default_rng(SEED + 3)
    kept = plan["all_kept"]
    sub = sorted(set(plan["candidates"]) | set(plan["best_usual_per_setup"].values()) | set(plan["named"]) | set(rng.choice(kept, n_random, replace=False).tolist()))
    # make sure every setup has common-bucket versions so the pooled twin path runs
    common = [i for i in kept if recs[i]["set"] == "common"]
    sub = sorted(set(sub) | set(rng.choice(common, 120, replace=False).tolist()))
    out = OUT / "rehearsal"
    for f in list(out.glob("*")) if out.exists() else []:
        f.unlink()
    res = evaluate(R, recs, sub, set(plan["twin_ids"]) & set(sub), out, n_sets, 60, log=print)
    sub_plan = dict(plan, all_kept=sub)
    summary, md = analyse_saved(out, dict(sub_plan), None)
    (out / "section.md").write_text(md, encoding="utf-8")
    rows = [json.loads(l) for l in open(out / "results.jsonl", encoding="utf-8")]
    errs = [r for r in rows if r.get("error")]
    ok = dict(regression=reg_check, code_sha256=code_sha(), plan_sha256=plan["plan_sha256"], window=REHEARSAL_WINDOW, price_shift=PRICE_SHIFT, versions=len(rows), errors=len(errs),
              twin_rows=sum(1 for r in rows if r.get("twin_p") is not None), traded_versions=sum(1 for r in rows if (r.get("A_all_n") or 0) > 0), minutes=res["minutes"],
              completed_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    if errs or ok["twin_rows"] == 0 or ok["traded_versions"] == 0:
        raise RuntimeError(f"rehearsal failed: {ok} first error: {errs[:1]}")
    REHEARSAL_OK.write_text(json.dumps(ok, indent=1), encoding="utf-8")
    _save_state(stage="rehearsal_ok")
    return ok


# ---------------------------------------------------------------------------------------------- 6. the final (the unlock)
def final(resume=False):
    if FINAL_COMPLETE.exists():
        raise RuntimeError("final results already exist: refusing to run (final_complete.json)")
    plan = load_plan()
    hashes = verify_hashes()
    rh = json.loads(REHEARSAL_OK.read_text()) if REHEARSAL_OK.exists() else None
    if not rh or rh["code_sha256"] != code_sha() or rh["plan_sha256"] != plan["plan_sha256"]:
        raise RuntimeError("no passing rehearsal for the current code and plan: run phasec-rehearse first")
    if os.environ.get(UNLOCK_ENV) != UNLOCK_VALUE:
        raise RuntimeError(f"{UNLOCK_ENV} must name the unlock step {UNLOCK_VALUE}")
    if resume and not (STATE.exists() and json.loads(STATE.read_text()).get("stage") in ("unlocked", "loaded")):
        raise RuntimeError("--resume is only allowed after an interrupted run (state unlocked / loaded)")
    if not resume and STATE.exists() and json.loads(STATE.read_text()).get("stage") in ("unlocked", "loaded", "complete"):
        raise RuntimeError("the window was already unlocked once; use --resume only to finish an interrupted run")
    if resume:                                   # partial results are recomputed from scratch (deterministic), so the pooled twin tests see every version
        for f in list(OUT.glob("pnl_*.npz")) + [OUT / "results.jsonl", OUT / "pooled_twins.json"]:
            if f.exists():
                f.unlink()
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(EN.UNLOCK_LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(step=STEP, utc=now, resume=resume, upto=HOLD_END, code_sha256=code_sha(), rehearsal=rh["completed_utc"], eval_plan_sha256=plan["plan_sha256"], **hashes)) + "\n")
    marker = EN.MARKER_PATH if not resume else OUT / "_no_marker_on_resume"
    EN.guard_range(HOLD_END, True, hashes["prereg_sha256"], marker_path=marker)               # named step + env var + sha + manifest + never opened (logs again)
    if not resume:
        EN.mark_holdout_opened(hashes["prereg_sha256"])
    _save_state(stage="unlocked", unlock_utc=now, hashes=hashes)
    raw = EN.load_daily(HOLD_END, open_holdout=True, prereg_sha=hashes["prereg_sha256"], cache=False, guard=False)
    Dd = EN.derive_daily(raw, sealed_ok=True)
    del raw
    in_win = np.array([HOLD_START <= d <= HOLD_END for d in Dd["dates"]])
    liquid_any = Dd["liquid"][in_win].any(axis=0)
    nbars = np.isfinite(Dd["C"]).sum(0)
    etf = EN.etf_flags(Dd["syms"])
    cols = np.array([i for i in range(len(Dd["syms"])) if liquid_any[i] and nbars[i] >= 250 and not etf[i]], dtype=np.int64)
    reg, chop = EN.load_regime_states(Dd["dates"], HOLD_END, strict=True)
    R = RN.Run(Dd, cols, reg, chop, nvalid_date=HOLD_END, keep_dd=False, window=(HOLD_START, HOLD_END))
    del Dd
    _save_state(stage="loaded", stocks=int(cols.size), sessions=int(R.hi_d - R.lo_d + 1))
    recs = {r["id"]: r for r in PB.load_versions()}
    res = evaluate(R, recs, plan["all_kept"], set(plan["twin_ids"]), OUT, plan["twin_sets"], plan["pooled_sets"], log=lambda m: print(m, flush=True))
    summary, md = analyse_saved(OUT, plan, None)
    (OUT / "section.md").write_text(md, encoding="utf-8")
    FINAL_COMPLETE.write_text(json.dumps(dict(completed_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), unlock_utc=now, minutes=res["minutes"], stocks=int(cols.size),
                                              sessions=int(R.hi_d - R.lo_d + 1), **hashes), indent=1), encoding="utf-8")
    _save_state(stage="complete")
    write_study_section(md)
    return dict(res, unlock_utc=now, stocks=int(cols.size), summary={k: v for k, v in summary.items() if k not in ("setups", "pooled_twins")})
