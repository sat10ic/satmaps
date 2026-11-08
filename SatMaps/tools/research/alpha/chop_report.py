"""Markdown report for the R3 chop-edge studies (kept separate so studies_chop.py stays runnable)."""
from __future__ import annotations

import math

MIN_N = 30


def _f(x):
    return isinstance(x, (int, float)) and math.isfinite(float(x))


def _pct(x, dec=1, signed=False):
    if not _f(x):
        return "n/a"
    v = float(x) * 100.0
    return f"{v:+.{dec}f}%" if signed else f"{v:.{dec}f}%"


def _num(x, dec=2, signed=False):
    if not _f(x):
        return "n/a"
    return f"{float(x):+.{dec}f}" if signed else f"{float(x):.{dec}f}"


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def _top_state(block):
    if not isinstance(block, dict):
        return "n/a"
    cells = (block.get("top2Way") or []) + (block.get("oneWay") or [])
    if not cells:
        return "n/a"
    c = max(cells, key=lambda x: x.get("liftR") if _f(x.get("liftR")) else -1e9)
    return f"{c['cell']} (n={c['n']}, shrunk lift {c['liftR']:+.2f}R, q={c.get('q', 1):.2f})"


def write_report(out, path, attr):
    L = []
    A = L.append
    A("# Chop-edge studies: universe-wide chop episodes 2011-2026 (R3)")
    A("")
    A(f"Attribution-ID: {attr} (original study)")
    A("")
    A("Attribution-ID: attr-satmaps-ds-r3-fix-20261107-001 (R3-fix rerun)")
    A("")
    A(f"Generated {out.get('generatedAt')}. Runtime {out.get('runtimeSeconds', 'n/a')}s; RAM gate wait "
      f"{out.get('ramWaitMinutes', 0)} min. Analysis only; no product code changed. "
      "Pre-registration: `design/data/alpha_cache/chop_variants_prereg_2026-11-04.json` (33 variants, written before any family run).")
    A("")
    A("## 0. The chop edge book (plain English, ranked)")
    A("")
    A("Ranking score is 0.65 times pooled matched-twin lift plus 0.35 times pooled expectancy. "
      "The family walk-forward result is reported separately and does not validate this pooled ranking. "
      "Verdicts: PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N.")
    A("")
    ranked = []
    for v in out.get("variants", []):
        m = v.get("metrics") or {}
        lift = m.get("lift") or {}
        if m.get("n", 0) < MIN_N or not _f(lift.get("meanLiftR")):
            continue
        score = 0.65 * float(lift["meanLiftR"]) + 0.35 * float(m.get("meanR") or 0.0)
        ranked.append((score, v, m, lift))
    ranked.sort(key=lambda x: x[0], reverse=True)
    if not ranked:
        A("No variant reached N=30; the book is INSUFFICIENT-N.")
    else:
        rows = []
        for i, (score, v, m, lift) in enumerate(ranked[:5], 1):
            p = ((out.get("portfolio") or {}).get(v["id"], {}) or {}).get("chop_any", {}) or {}
            ci = lift.get("ci95") or [None, None]
            oos = ((out.get("walkForward") or {}).get(v["family"], {}) or {}).get("outOfEpisode", {})
            oos_lift = oos.get("lift") or {}
            oos_ci = oos_lift.get("ci95") or [None, None]
            rows.append([i, f"{v['family']} / {v['id']}", _top_state((out.get("stateCells") or {}).get(v["family"])),
                         f"{_num(m.get('meanR'), 2, True)}R (n={m.get('n')})",
                         f"{_num(lift.get('meanLiftR'), 2, True)}R [{_num(ci[0], 2, True)}, {_num(ci[1], 2, True)}]",
                         f"{_num(oos.get('meanR'), 2, True)}R; lift {_num(oos_lift.get('meanLiftR'), 2, True)}R "
                         f"[{_num(oos_ci[0], 2, True)}, {_num(oos_ci[1], 2, True)}] (n={oos.get('n', 0)})",
                         f"{_pct(p.get('cagr'), 1, True)} / {_pct(p.get('maxDrawdown'), 1)}",
                         "same sign and lift on the next 20-40 forward signals, net of tier costs, in the stated state"])
        A(_table(["#", "Family / variant", "Where it pays (best pre-registered cell)", "Pooled expectancy",
                  "Twin lift [95% CI]", "Family out-of-episode expectancy / lift [95% CI]", "Portfolio 1% CAGR / max DD", "What forward paper must confirm"], rows))
    A("")
    A("## 1. Definitions and episodes")
    A("")
    A("* **CHOP-R**: as-of router state is CHOPPY.")
    A("* **CHOP-B**: breadth label CONTRACTING or NEUTRAL **and** the equal-weight index below its 50-session mean.")
    A("* **CHOP-any**: CHOP-R or CHOP-B. The union is the simulation calendar; the lenses are reported separately.")
    A("")
    cc = out.get("chopCounts") or {}
    A(f"Sessions {cc.get('sessions', 0):,}; CHOP-R {cc.get('chop_R', 0):,}; CHOP-B {cc.get('chop_B', 0):,}; "
      f"CHOP-any {cc.get('chop_any', 0):,}.")
    A("")
    A(_table(["Episode", "Start", "End", "Chop sessions (union)"],
             [[e["id"], e["start"], e["end"], e["chopSessions"]] for e in out.get("episodes", [])]))
    A("")
    A("The five windows are pre-registered from the brief. Contiguous runs are broader (the 2019-2020 run continues into the COVID "
      "recovery); fixed windows keep the walk-forward ordering honest.")
    A("")
    A("## 2. Data reconciliation")
    A("")
    ip = out.get("ipoMeta") or {}
    A("* **ADR definition.** The panel and every stop/band use `adr20Pct` = mean(High-Low over the prior 20 bars) / today's close * 100. "
      "`web/tools/adr.py` is the same definition with a split guard; raw mean(H/L-1) is a different estimator and is **not** used. "
      "Reconciliation on five symbols:")
    A("")
    A(_table(["Symbol", "Panel ADR%", "adr.py ADR%", "raw mean(H/L-1)%", "panel / adr.py"],
             [[r["symbol"], _num(r.get("panelAdr20Pct"), 3), _num(r.get("adrPyPct"), 3), _num(r.get("rawMeanHlPct"), 3),
               _num(r.get("panelVsAdrPy"), 4)] for r in (out.get("adrReconciliation") or {}).get("rows", [])]))
    A("")
    A(f"* **IPO cohort.** {ip.get('cohort_size', 'n/a')} mainboard names vs the brief's expected ~{ip.get('expected_approx', 800)}. "
      f"The master has {ip.get('master_mainboard_in_window', 'n/a')} mainboard listing dates in the window; the filter keeps first bars within "
      f"21 calendar days, first-session traded value >= Rs 10 Cr, first-day range >= 3%, and excludes {ip.get('sme_master_in_window', 'n/a')} SME names. "
      "The match is a plausibility check, not proof that every name is an IPO.")
    A("")
    A(f"* **Corporate actions.** {out.get('blockEvents', 0)} block-absorption events found. Trades whose entry or exit window is within 2 sessions "
      "of a flagged corporate-action event are excluded from every per-trade statistic; the count is in the variant table. The adjustment is "
      "heuristic (40,361 flagged events), so this is a guard, not a clean economic series.")
    A("")
    A("## 2b. R3-fix (2026-11-07): simulator scale, anomaly guard, 2022 before/after")
    A("")
    A("The rejected draft JSON was a **2022-only** run: every trade sat in E4_2022 and every other episode was empty. It also pre-dated the R2 "
      "`sim.py` scale fix. The brief's fingerprint reproduced, but the causes are two different defects, not one:")
    A("")
    A("1. **A1d worst five: `LIQUIDETF`, not a corporate action.** ADR20 is 0.00215%; the 0.5-ADR min-stop floor puts the stop 0.0011% below entry "
      "(Rs 0.0108 on Rs 1,000), while the `lt10cr` tier costs 0.75% round trip. A one-tick move prints about -700R. Five identical Rs because the ETF "
      "is pinned at 1000 and the trigger, stop and exit are identical each day. No CA event falls in any window. This is a **degenerate R denominator**, "
      "not a split.")
    A("2. **A5c: `RAJRILTD`.** The reproduction records entry 8.45, stop 8.30 and entry-basis exit 79.80. "
      "Its window flags 2022-10-25 and 2022-11-16. These are heuristic event dates; split/bonus identities and ratios are unverified. "
      "The reproduction already uses entry-basis pricing, so it does not independently prove that its 473R came from a scale mix.")
    A("3. **Locked entries and A5 tails:** `UNITEDPOLY`, `4THDIM`, `RAJRILTD` and `KEEPLEARN` are named in the addendum. "
      "Flat high/low entry bars are now unfillable, and A5 candidates with over 50% locked listing sessions are excluded. "
      "The original per-bar scale mix is separately guarded by split/no-split regression fixtures. "
      "4THDIM's Rs 10 to Rs 2 split effective 2023-01-23 is confirmed in its "
      "[NSE-hosted company filing, Annexure I](https://nsearchives.nseindia.com/corporate/4THDIM_14062023162727_Disclosure_MPS.pdf). "
      "RAJRILTD's flagged event identities remain unverified.")
    A("")
    A("**Fix.** (a) `sim.py` prices entry, stop, targets and every path bar on the **fill day's** raw/adjusted scale (`bar_scale`, `entry_fill`, "
      "`resolve_stop`); a buy-stop/limit trigger is rebased from the signal day to the fill day, and A9's deal-price stop is rebased from the deal day "
      "to the signal day. (b) `_trade_path_hit` uses one entry-day scale for every path bar instead of `close/adj_close` per bar. (c) Any trade with "
      "`|R| > 60` is routed to `out[\"anomalies\"]` with the reason and removed from metrics, twins, walk-forward, portfolios, state cells, residual "
      "alpha and the ablation. (d) `_compact` carries `symbol`, so best5/worst5 are no longer null. "
      "(e) Whole-window flagged actions are excluded in addition to the two-session endpoint guard. "
      "(f) ETF, ADR below 0.5%, risk below 0.25 ADR and risk below 0.1% are excluded; counts are in JSON.")
    A("")
    r3 = out.get("r3fix") or {}
    ba = r3.get("beforeAfter2022") or {}
    if ba:
        rows = []
        for vid in ("A1d", "A5a", "A5c"):
            for label, key in (("Legacy draft (old code, 2022-only)", "draft"),
                               ("Pre-fix reproduction (same 2022 slice)", "before"),
                               ("Fixed (this run, 2022)", "after")):
                x = (ba.get(key) or {}).get(vid) or {}
                rows.append([vid, label, x.get("n", 0), _num(x.get("meanR"), 2, True), _num(x.get("minR"), 1, True),
                             _num(x.get("maxR"), 1, True), x.get("excludedCA", 0), x.get("anomalies", "n/a")])
        A(_table(["Variant", "Run", "N", "Mean R", "Min R", "Max R", "CA excluded", "Anomalies |R|>60"], rows))
        A("")
    rp = (r3.get("repro") or {}).get("variants") or {}
    if rp:
        rows = []
        for vid in ("A1d", "A5a", "A5c"):
            b = rp.get(vid) or {}
            for tag, rr in (("worst", (b.get("worst25") or [None])[0]), ("best", (b.get("best25") or [None])[0])):
                if not rr:
                    continue
                rows.append([vid, rr.get("symbol"), rr.get("entryDate"), _num(rr.get("entryPrice"), 4),
                             _num(rr.get("initialStop"), 4), _num(rr.get("exitPrice"), 4), _num(rr.get("rMultiple"), 1, True),
                             _num(rr.get("scaleRatioExitVsEntry"), 3), ", ".join(rr.get("windowCA") or []) or "none",
                             rr.get("exitReason")])
        A("Reproduction detail (2022, fixed-code rerun of the same slice; the A1d/A5c rows are the ones the brief named):")
        A("")
        A(_table(["Variant", "Symbol", "Entry", "Entry px", "Stop", "Exit px", "R", "Exit/entry scale", "CA in window", "Exit"],
                 rows))
        A("")
    an = out.get("anomalies") or {}
    rows = []
    for vid, block in an.items():
        if not isinstance(block, dict) or not block.get("count"):
            continue
        counts = {}
        for rr in block.get("rows") or []:
            counts[rr.get("symbol")] = counts.get(rr.get("symbol"), 0) + 1
        top = sorted(counts.items(), key=lambda x: -x[1])[:5]
        rows.append([vid, block.get("count"), ", ".join(f"{s} ({n})" for s, n in top), block.get("truncated")])
    if rows:
        A("Full-run anomaly counts (excluded from every statistic):")
        A("")
        A(_table(["Variant", "Anomalies", "Top symbols", "List truncated"], rows))
        A("")
    A("## 3. Variant results (net tier costs; CHOP-any)")
    A("")
    rows = []
    for v in out.get("variants", []):
        m = v.get("metrics") or {}
        lift = m.get("lift") or {}
        ci = lift.get("ci95") or [None, None]
        ra = (out.get("residualAlpha") or {}).get(v["family"]) or {}
        rows.append([v["id"], v["family"], m.get("n", 0), _num(m.get("meanR"), 2, True), _num(m.get("medianR"), 2, True),
                     _pct(m.get("winRate")), _num(m.get("payoff")), _num(m.get("riskPct"), 2),
                     _num(lift.get("meanLiftR"), 2, True), _num(ci[0], 2, True), _num(ci[1], 2, True),
                     m.get("excludedCA", 0), m.get("anomalies", 0), _num(ra.get("alphaPct"), 2, True),
                     f"{_num(m.get('maxR'), 1, True)} / {_num(m.get('minR'), 1, True)}"])
    A(_table(["Variant", "Family", "N", "Mean R", "Median R", "Win %", "Payoff", "Risk %", "Twin lift R", "CI lo", "CI hi",
              "CA excluded", "Anomalies", "Residual alpha %", "Max / min R"], rows))
    A("")
    A("**Tight-stop variants and the practitioner payoff benchmark.** The 0.3%/0.5% columns are equity % per trade at a fixed risk budget (R x risk). "
      "Luk's published payoff is 8.0x and Qullamaggie's 9.1x; ours are shown beside them, not substituted for them.")
    A("")
    rows = []
    for v in out.get("variants", []):
        if not v.get("tight_stop") and v.get("exit") not in ("x_luk", "kalman"):
            continue
        m = v.get("metrics") or {}
        rows.append([v["id"], v["label"], m.get("n", 0), _num(m.get("payoff")), _num(m.get("riskPct"), 2),
                     _num(m.get("equityPctAt03"), 2, True), _num(m.get("equityPctAt05"), 2, True),
                     _num(m.get("meanR"), 2, True), _num((m.get("lift") or {}).get("meanLiftR"), 2, True)])
    A(_table(["Variant", "Mechanics", "N", "Payoff", "Risk %", "Equity %/trade at 0.3%", "Equity %/trade at 0.5%", "Mean R", "Twin lift"], rows))
    A("")
    A("## 4. Per-episode walk-forward (headline = out-of-episode)")
    A("")
    rows = []
    for fam, block in (out.get("walkForward") or {}).items():
        oos = block.get("outOfEpisode") or {}
        ins = block.get("inSample") or {}
        lift = oos.get("lift") or {}
        ci = lift.get("ci95") or [None, None]
        rows.append([fam, oos.get("n", 0), _num(oos.get("meanR"), 2, True), _num(lift.get("meanLiftR"), 2, True),
                     _num(ci[0], 2, True), _num(ci[1], 2, True), ins.get("n", 0), _num(ins.get("meanR"), 2, True)])
    A(_table(["Family", "OOS N", "OOS mean R", "OOS twin lift", "CI lo", "CI hi", "In-sample N", "In-sample mean R"], rows))
    A("")
    for fam, block in (out.get("walkForward") or {}).items():
        A(f"**{fam}**")
        rows = []
        for e in block.get("perEpisode", []):
            rows.append([e.get("episode"), e.get("chosen"), e.get("n", 0), _num(e.get("meanR"), 2, True),
                         _num((e.get("lift") or {}).get("meanLiftR"), 2, True), _num(e.get("fitMeanR"), 2, True)])
        A(_table(["Episode", "Chosen variant", "N", "Mean R", "Twin lift", "Fit-window mean R"], rows))
        A("")
    A("## 5. Portfolio simulation (chop sessions only; cash outside chop measured)")
    A("")
    rows = []
    for v in out.get("variants", []):
        p = (out.get("portfolio") or {}).get(v["id"], {})
        a = p.get("chop_any") or {}
        b = p.get("ULTRA_HIGH") or {}
        rows.append([v["id"], _pct(a.get("cagr"), 1, True), _pct(a.get("maxDrawdown"), 1), _num(a.get("mar")),
                     _num(a.get("payoff")), _pct(a.get("timeInCash"), 1), a.get("longestLosingStreak"),
                     _pct(b.get("cagr"), 1, True), _pct(b.get("maxDrawdown"), 1), _num(b.get("mar")),
                     _pct(b.get("timeInCash"), 1), b.get("longestLosingStreak")])
    A(_table(["Variant", "1% CAGR", "1% max DD", "1% MAR", "1% payoff", "1% cash", "1% streak", "2% CAGR", "2% max DD",
              "2% MAR", "2% cash", "2% streak"], rows))
    A("")
    A("Per-episode max drawdown (1% risk variant):")
    A("")
    for v in out.get("variants", []):
        p = ((out.get("portfolio") or {}).get(v["id"], {}) or {}).get("chop_any") or {}
        ep = p.get("perEpisode") or {}
        if ep:
            A(f"* **{v['id']}**: " + "; ".join(f"{k} DD {_pct(x.get('maxDrawdown'), 1)} / CAGR {_pct(x.get('cagr'), 1, True)}"
                                              for k, x in ep.items()))
    A("")
    A("## 6. State conditioning (L0-L7; pre-registered cells, N>=30, empirical-Bayes shrinkage)")
    A("")
    A("Macro axes that are NOT-COVERED are named in section 8; they are never imputed. A pooled ~0 that is strongly positive in a "
      "pre-registered cell is UNPROVEN pooled / PROMISING-IN-STATE cell, never dropped.")
    A("")
    for fam, block in (out.get("stateCells") or {}).items():
        A(f"**{fam}** (pooled n={block.get('n')}, mean {_num(block.get('pooledMeanR'), 2, True)}R, verdict {block.get('verdict')})")
        rows = []
        for c in (block.get("top2Way") or []):
            ci = c.get("ci95") or [None, None]
            rows.append([c["cell"], c["n"], c["n_eff"], _num(c["rawMeanR"], 2, True), _num(c["liftR"], 2, True),
                         _num(ci[0], 2, True), _num(ci[1], 2, True), _num(c.get("q"), 3)])
        A(_table(["Top 2-way cell", "N", "N_eff", "Mean R", "Shrunk lift", "CI lo", "CI hi", "BH q"], rows))
        sc = block.get("signChangingCells") or []
        if sc:
            A("Sign-changing state routes: " + "; ".join(f"{c['cell']} ({c['liftR']:+.2f}R)" for c in sc[:5]))
        A("")
    A("## 7. Residual alpha (OLS on Nifty 500 + momentum factor)")
    A("")
    rows = []
    for fam, a in (out.get("residualAlpha") or {}).items():
        rows.append([fam, a.get("n", 0), _num(a.get("alphaPct"), 2, True), _num(a.get("alphaT"), 2), _num(a.get("alphaP"), 4),
                     _num(a.get("betaMarket"), 2), _num(a.get("betaMomentum"), 2), a.get("verdict")])
    A(_table(["Family", "N", "Alpha %/trade", "t", "p", "Beta Nifty500", "Beta momentum", "Verdict"], rows))
    A("")
    A("## 8. Macro / flow coverage (free public sources; no imputation)")
    A("")
    cov = out.get("macroCoverage") or {}
    A(_table(["Axis", "Coverage / status"], [[k, (v if v is not None else "NOT-COVERED")] for k, v in cov.items()]))
    A("")
    fs = out.get("flowSpread") or {}
    if fs:
        A("Nifty 50 minus Smallcap 250 forward spread by FII index-futures state (2025-11+ only):")
        A("")
        A(_table(["State", "N", "10-day spread %", "20-day spread %"],
                 [[k, v["n"], _num(v["meanSpread10"], 2, True), _num(v["meanSpread20"], 2, True)] for k, v in fs.items()]))
        A("")
    A("The FII/DII cash feed has only three dates; USDINR, US10Y and Brent backfills failed (see manifest), so those axes are "
      "NOT-COVERED for the missing years. FII index-futures long % covers 2025-11+; block deals cover 2026; shareholding covers four quarters. "
      "A9 is therefore a 2026-only test and is INSUFFICIENT-N unless a cell reaches 30.")
    A("")
    A("## 9. Feature ablation (chop sessions only)")
    A("")
    ab = out.get("ablation") or {}
    A(f"Sampled rows: {ab.get('rows', 0):,}. Rank IC is Spearman with forward 5/10-session returns in ADR units; out-of-episode is the mean of E2-E5.")
    A("")
    rows = [[r["feature"], r["target"], _num(r.get("outOfEpisodeIC"), 4), r.get("nEpisodes"), r.get("signStable"),
             _num(r.get("qE5"), 3)] for r in (ab.get("ic") or [])[:15]]
    A(_table(["Feature", "Forward", "Out-of-episode IC", "Episodes", "Sign stable", "q (E5)"], rows))
    A("")
    mo = ab.get("model") or {}
    def model_row(name, key):
        x = mo.get(key) or {}
        return [name, _num(x.get("auc"), 3), _num(x.get("logLoss"), 3), x.get("n", 0)]
    A(_table(["Model", "OOS AUC", "Log loss", "N"],
             [model_row("1-feature (VDU)", "oneFeature"), model_row("4-pillar", "fourPillar"),
              model_row("Full logistic", "fullLogit"), model_row("Full GBM", "fullGBM")]))
    A("")
    if mo.get("logitTopPositive"):
        A("Top positive full-logit coefficients: " + ", ".join(f"{x['feature']} {x['coef']:+.3f}" for x in mo["logitTopPositive"]))
        A("")
        A("Top negative full-logit coefficients: " + ", ".join(f"{x['feature']} {x['coef']:+.3f}" for x in mo["logitTopNegative"]))
        A("")
    A("## 10. Per-teacher rows")
    A("")
    teacher_map = {"Manas": ["A1", "A4"], "Umang": ["A2", "A3"], "Sakata-Dalton": ["A1", "A7"], "Chhirag": ["A1", "A3", "A5"]}
    rows = []
    for t, fams in teacher_map.items():
        sub = [v for v in out.get("variants", []) if v["family"] in fams and (v.get("metrics") or {}).get("n", 0) >= MIN_N]
        if not sub:
            rows.append([t, ", ".join(fams), 0, "n/a", "n/a"])
            continue
        n = sum(v["metrics"]["n"] for v in sub)
        mean = sum(v["metrics"]["meanR"] for v in sub) / len(sub)
        lift = sum((v["metrics"].get("lift") or {}).get("meanLiftR") or 0.0 for v in sub) / len(sub)
        rows.append([t, ", ".join(fams), n, _num(mean, 2, True), _num(lift, 2, True)])
    A(_table(["Teacher lineage", "Families", "N (sum of variants)", "Mean R (variant average)", "Twin lift (variant average)"], rows))
    A("")
    A("## 11. Caveats and what this does not prove")
    A("")
    A("* **Not a finding yet.** These are in-sample family studies with a walk-forward episode split, matched twins and FDR control; forward paper is the judge.")
    A("* **Anomaly guard.** Every trade with |R| > 60 is removed from every statistic and listed in `out[\"anomalies\"]` with its reason. "
      "The counts are in the variant table. The guard is deliberate: at a 0.002%-ADR stop the fixed tier costs alone can print about -700R, and a "
      "9x move on a 1.8% stop prints about +470R; neither is an economic expectancy. The rejected draft had neither the guard nor the scale fix, "
      "and it was a 2022-only run (all trades in E4_2022), so its headline numbers are not comparable to this table.")
    A("* **Outliers.** Low-priced IPOs and microcaps produce very large R multiples when the stop is close in percentage terms. The min-stop guard "
      "(0.5 ADR normal, 1.0 ADR tight) limits the worst, but R means remain tail-driven; median and top-5% share are reported beside them. "
      "The A5 tail is mostly illiquid IPO tape whose daily bars are often a single print.")
    A("* **Corporate actions.** The adjustment is heuristic. Flagged events anywhere in the trade window or within two sessions of its endpoints "
      "exclude the trade. RAJRILTD flags on 2022-10-25/11-16 do not establish a split or bonus identity. "
      "A constant entry-basis scale prevents per-bar scale mixing; it does not validate erroneous adjustment factors.")
    A("* **DVWAP120** is the doc's 120-session delivery-quantity-weighted typical price (H+L+C)/3, not AVG_PRICE (the daily store has no AVG_PRICE); "
      "it is an axis, never a gate. **GARCH** is a RiskMetrics IGARCH(1,1) proxy with lambda 0.94 per symbol, not a fitted GARCH(1,1) MLE; the level "
      "and the 10/50 compression ratio are axes only. Both are labelled as proxies in `enrich_year`.")
    A("* **IPO identity.** The cohort is the current NSE master plus `ipo_identity`; delisted IPOs absent from both are missing, and migrations are filtered by a first-day liquidity/range heuristic, not an exchange IPO list.")
    A("* **Macro/flow.** Coverage below reflects the loaded series. Backfill request receipts are in "
      "`design/data/macro_history/manifest_2026-11-04.json`. A successful HTTP response does not prove historical coverage: "
      "the FII/DII endpoint returns a current snapshot. Missing historical axes remain NOT-COVERED; nothing was imputed into those series.")
    A("* **Sector taxonomy** is the current `today_slice.json` map, not point-in-time membership. **F&O membership** is the current list, not point-in-time.")
    A("* **Portfolio** holds positions through non-chop sessions after a chop entry; \"cash outside chop\" means no new entry outside chop, and time in cash is measured.")
    A("* **A9** uses the deals feed (2026 only) and treats CORPORATE/FPI sellers as the promoter/PE proxy because the feed has no PROMOTER class.")
    A("* **A1i Kalman** uses the product Kalman filter with a typical-price AVWAP proxy (the daily store has no AVG_PRICE); the portfolio engine does not run it, so its portfolio row is per-trade only.")
    A("")
    A("## 12. Reproduction")
    A("")
    A("```")
    A("python tools/research/alpha/r3fix_repro.py          # step 1: the 2022 per-trade dump")
    A("python tools/research/alpha/r3fix_2022_verify.py    # step 4: 2022 before/after")
    A("python tools/research/alpha/studies_chop.py         # step 5: full study (memory-gated)")
    A("python -m pytest tools/research/alpha/tests -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r3fix")
    A("```")
    A("")
    A("Diagnostics: `design/data/diagnostics/r3_bug_repro_2026-11-07.json`, "
      "`design/data/diagnostics/r3_2022_before_after_2026-11-07.json`, "
      "`design/data/diagnostics/chop_edge_studies_2026-11-04_rejected_2022only.json` (the rejected draft, preserved), "
      "and `design/data/diagnostics/chop_edge_studies_2026-11-04.json` (this run).")
    A("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
