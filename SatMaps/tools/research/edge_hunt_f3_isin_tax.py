#!/usr/bin/env python3
"""Edge hunt F3 (23 Nov 2026): the slow strength rule with symbol continuity inferred from prices, three delisting arms,
Indian tax (current law) and itemised small-account costs. Paper study on past prices; nothing is traded; not a recommendation.

Registration: design/EDGE_HUNT_F3_PREREG_2026-11-23.md (md5 checked first; nothing runs if it differs).
Adapted from: design/reviews/EDGE_HUNT_F3_ISIN_TAX_SPEC_SUPPLIED_2026-11-23.md (owner-supplied, saved unchanged).
edge_hunt_f.py is frozen and imported, never edited. This file carries its own copy of run_portfolio (lock rule) and
run_all_liquid with hooks for delisting arms, itemised costs and the tax ledger; continuity is applied to the store itself
before any portfolio runs. With every hook off, the copies must reproduce edge hunt F's published lock-rule run
(Rs 82,15,702) and the benchmark (Rs 7,67,101) to the rupee, or nothing is reported.

Usage, from SatMaps/: EDGE_LONG_CACHE=<cache> OMP_NUM_THREADS=2 python3 tools/research/edge_hunt_f3_isin_tax.py [--md-only]
Output: design/data/edge_hunt_f3_isin_tax.json, design/EDGE_HUNT_F3_2026-11-23.md

Choices made at build time (the registration is silent on each; fixed before any F3 number existed):
 C1  A symbol's L is its final priced session (finite raw close) in the store. A gap followed by more prices is not a
     vanishing; edge hunt F's carry-at-last-price treatment applies to it, as before.
 C2  "Its first 20 sessions" / "its last 20" are the symbol's first / last 20 priced sessions; the median is taken over those
     with a turnover figure. If the vanished symbol's median is missing or zero, it has no candidate.
 C3  A candidate must have at least one price after L (otherwise there is nothing to continue the holding into).
 C4  One-to-one matching is a single greedy pass over every candidate pair in the store, smallest price gap first (ties in
     store order).
 C5  Stitching: the old symbol's adjusted prices are rescaled so that one old share is one new share at the join (the
     registration's "carries its share count across"); raw closes, turnover and ranges are kept as printed. The entity is a
     fund if either symbol was. Chains (A to B to C) are stitched in order of L.
 C6  A symbol priced on the store's first session has that session as its "first priced session" (literal reading); any
     stitch to such a symbol is counted in the output.
 C7  Delisting arms: the arm's value applies from the session after L, before that session's trades. With the arms on, a
     true delisting held by the rule, a random portfolio or the benchmark is sold at the arm's value at the first rebalance
     after L, and the result is realised for tax (edge hunt F's benchmark kept such a holding frozen at its last close: the
     same money before tax). A sale at zero carries no charges.
 C8  Itemised costs: buy fill = open x 1.0015, sell fill = open x 0.9985; STT 0.10% and levies (0.02% buy, 0.005% sell) on
     the fill value; Rs 16 DP charge on each sale of a holding with a value above zero. Flat 0.20% / 0.50% models: no
     slippage, no DP charge; 0.10% of the flat figure is STT (not deductible), the rest is deductible.
 C9  Benchmark costs: the percentage items on every trade; the Rs 16 DP charge is NOT applied to its monthly trims in the
     comparison that the bars read (the benchmark is a fractional-share stand-in for a basket; the fixed charge on hundreds of
     trims of a few rupees each would sink it). This makes the benchmark stronger and the bar harder. The literal version with
     the charge on every trim is reported beside, with no verdict.
 C10 Tax day: the last session on or before 31 March; tax is deducted from cash after that session's close. A shortfall
     (negative cash) is met at the next rebalance: the rule's own sales come first; if cash is still negative, every sellable
     holding is trimmed by the same fraction (whole shares, rounded up) before any buy. The benchmark meets it through its
     next rebalance (its targets are set from equity net of the shortfall).
 C11 The open year FY2026-27: its realised gains are settled at the store's last session, so no realised gain escapes tax.
     Gains not yet realised are not taxed; the value after selling everything at the last close and paying the tax and
     charges is reported beside.
 C12 Random portfolios: seeds 1 to 100 (as the execution audit), the replace plan taken from the rule's own run in the same
     arm, cost model and tax setting.
 C13 CASH70: split once at the start (Rs 1,05,000 to the rule, Rs 45,000 to cash), never rebalanced; the 6% sleeve
     compounds by calendar day; its gain each financial year is taxed at 20.80% on the same tax days, apart from the equity
     ledger (no set-off).
 C14 The bars are compared on unrounded figures; the report shows one decimal.
 C15 Short-term share of gains: realised profit on winning lots held 365 days or less, as a share of realised profit on all
     winning lots.
 C16 Worst financial year: among the complete years FY2011-12 to FY2025-26.
 C17 A stitch or delisting "touched a portfolio" when the entity was held at the close of L by the rule, the benchmark or any
     of the 100 random portfolios in the primary arm's post-tax runs.
 C18 pnl_impact_inr (vanished log): for the rule's holding in the primary arm, the rupees gained or lost against edge hunt
     F's treatment (sold at the last close at L): shares x (exit price - last close at L).
 C19 Hand-check: the whole history is recomputed from the rule's trade list by separate code (rupee basis carried per
     position and split in proportion on a partial sale; its own set-off and carry-forward loop); every financial year is
     compared, the three registered years are shown.
"""
import argparse, copy, hashlib, json, os, sys, warnings
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
REG = ROOT / "design" / "EDGE_HUNT_F3_PREREG_2026-11-23.md"; REG_MD5 = "b85613f7b859cb8b5b3fbcdd6493aacc"
SPEC_DOC = ROOT / "design" / "reviews" / "EDGE_HUNT_F3_ISIN_TAX_SPEC_SUPPLIED_2026-11-23.md"; SPEC_MD5 = "69a3f088b5e9958a30d87ce7548dd163"
AUDIT = ROOT / "design" / "data" / "edge_hunt_f_execution_audit.json"
OUT = ROOT / "design" / "data" / "edge_hunt_f3_isin_tax.json"; MD = ROOT / "design" / "EDGE_HUNT_F3_2026-11-23.md"


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration changed (md5 {h} != {REG_MD5}); refusing to run")
    h = hashlib.md5(SPEC_DOC.read_bytes()).hexdigest()
    if h != SPEC_MD5: raise SystemExit(f"supplied specification changed (md5 {h} != {SPEC_MD5}); refusing to run")


import edge_hunt_f as F  # noqa: E402
from indian_tax_ledger import IndianEquityTaxLedger, STCG_EFF_RATE  # noqa: E402

EQ0 = F.EQ0; SPEC = F.SPECS["MOM12_1"]; N_RANDOM = 100
PUBLISHED_RULE, PUBLISHED_BENCH = 8215702, 767101
ARMS = {"DELIST_LAST_CLOSE": 1.0, "DELIST_HAIR_50": 0.5, "DELIST_ZERO": 0.0}; PRIMARY_ARM = "DELIST_HAIR_50"
VANISH_AFTER, WIN_BEFORE, WIN_AFTER, PX_BAND, TO_LO, TO_HI, TO_N = 10, 20, 10, 0.10, 1 / 3, 3.0, 20


@dataclass(frozen=True)
class Cost:
    name: str; slip: float; pb: float; ps: float; ded_b: float; ded_s: float; dp: float; stt: float


COSTS = {"ITEMISED": Cost("ITEMISED", 0.0015, 0.0012, 0.00105, 0.0002, 0.00005, 16.0, 0.001),
         "FLAT_020": Cost("FLAT_020", 0.0, 0.002, 0.002, 0.001, 0.001, 0.0, 0.001),
         "FLAT_050": Cost("FLAT_050", 0.0, 0.005, 0.005, 0.004, 0.004, 0.0, 0.001)}
PRIMARY_COST = "ITEMISED"


# ---------------------------------------------------------------- Part A: continuity inferred from prices
def _median_to(TO, rows, j):
    v = TO[rows, j]; v = v[np.isfinite(v)]; return float(np.median(v)) if v.size else np.nan


def infer_continuity(dates, syms, AC, AO, C, TO, RG, fund):
    """returns stitched copies of the arrays, the entity names, the stitch list and the true-delisting list (registration Part A)"""
    T, N = C.shape; fin = np.isfinite(C); anyp = fin.any(0)
    first = np.where(anyp, np.argmax(fin, 0), -1); lastp = np.where(anyp, T - 1 - np.argmax(fin[::-1], 0), -1)
    vanished = [j for j in range(N) if anyp[j] and lastp[j] <= T - 1 - VANISH_AFTER]
    pairs = []; diag = {}
    for j in vanished:
        L = int(lastp[j]); lc = float(C[L, j]); rows = np.nonzero(fin[:, j])[0][-TO_N:]; mo = _median_to(TO, rows, j); near = []
        ks = np.nonzero(anyp & (first >= L - WIN_BEFORE) & (first <= L + WIN_AFTER))[0]
        for k in ks:
            if k == j: continue
            f = int(first[k]); fc = float(C[f, k]); gap = abs(fc / lc - 1); after = bool(lastp[k] > L)
            mn = _median_to(TO, np.nonzero(fin[:, k])[0][:TO_N], k); ratio = mn / mo if (np.isfinite(mo) and mo > 0 and np.isfinite(mn)) else np.nan
            ok = after and gap <= PX_BAND and np.isfinite(ratio) and TO_LO <= ratio <= TO_HI
            near.append({"symbol": str(syms[k]), "first_price_on": dates[f], "first_close": round(fc, 2), "price_gap_pct": round(100 * gap, 1), "turnover_ratio": None if not np.isfinite(ratio) else round(float(ratio), 2),
                         "priced_after_L": after, "candidate": bool(ok)})
            if ok: pairs.append((gap, j, int(k)))
        diag[j] = {"L": L, "last_close": round(lc, 2), "median_turnover_last20": None if not np.isfinite(mo) else round(mo, 2), "near": sorted(near, key=lambda x: x["price_gap_pct"])[:6]}
    pairs.sort(); used_old, used_new, links = set(), set(), []
    for gap, j, k in pairs:
        if j in used_old or k in used_new: continue
        used_old.add(j); used_new.add(k); links.append((j, k, gap))
    AC, AO, C, TO, RG, fund = AC.copy(), AO.copy(), C.copy(), TO.copy(), RG.copy(), fund.copy(); names = [str(s) for s in syms]
    stitches = []; fund_changed = 0
    for j, k, gap in sorted(links, key=lambda x: lastp[x[0]]):
        L = int(lastp[j]); f = int(first[k]); s0 = max(f, L + 1); s = s0 + int(np.argmax(np.isfinite(C[s0:, k])))
        kk = (AC[s, k] / C[s, k]) / (AC[L, j] / C[L, j]); fc = float(C[f, k]); lc = float(C[L, j]); old_name = names[j]
        for arr, sc in ((AC, kk), (AO, kk), (C, None), (TO, None), (RG, None)):
            col = arr[:, k].copy(); col[:L + 1] = arr[:L + 1, j] * (sc if sc is not None else 1); col[L + 1:s] = np.nan; arr[:, k] = col; arr[:, j] = np.nan
        if fund[j] != fund[k]: fund_changed += 1
        fund[k] = fund[k] | fund[j]; fund[j] = False; names[k] = old_name + ">" + names[k]; names[j] = old_name + "(stitched)"
        stitches.append({"old_col": j, "col": k, "old_symbol": str(syms[j]), "new_symbol": str(syms[k]), "entity": names[k], "last_trade_date": dates[L], "L": L, "new_first_price_on": dates[f], "joined_from": dates[s],
                         "last_close": round(lc, 2), "first_close_new": round(fc, 2), "share_scale": float(kk),
                         "price_gap_pct": round(100 * gap, 2), "gap_sessions": s - L - 1, "store_start_successor": f == 0})
    delists = [{"col": j, "symbol": str(syms[j]), "entity": names[j], "L": int(lastp[j]), "last_trade_date": dates[int(lastp[j])], "last_close": diag[j]["last_close"]} for j in vanished if j not in used_old]
    return (AC, AO, C, TO, RG, fund), names, stitches, delists, diag, {"vanished": len(vanished), "candidate_pairs": len(pairs), "fund_flag_changed": fund_changed}


# ---------------------------------------------------------------- the book and the two engines (copies of edge_hunt_f with hooks)
class Book:
    """edge_hunt_f.Book with a cost model, a tax ledger and a trade log; identical arithmetic under a flat model with no tax"""
    def __init__(self, cm, eq0, tax, dd):
        self.cash = eq0; self.pos = {}; self.cm = cm; self.cost_paid = 0.0; self.trades = 0; self.closed = []; self.buy_day = {}; self.buy_val = {}
        self.L = IndianEquityTaxLedger() if tax else None; self.dd = dd; self.sales = []; self.log = []; self.parts = {"stt": 0.0, "levies": 0.0, "dp": 0.0, "slippage": 0.0}; self.forced = 0; self.tax_rows = []
    def value(self, px): return self.cash + sum(n * px[j] for j, n in self.pos.items())
    def sell(self, j, px, u, n_part=None):
        cm = self.cm; part = n_part is not None and n_part < self.pos[j] * (1 - 1e-12)
        n = n_part if part else self.pos[j]; v = n * px
        if cm.slip: vf = v * (1 - cm.slip); self.parts["slippage"] += v - vf
        else: vf = v
        dp = cm.dp if (cm.dp and vf > 0) else 0.0; net = vf * (1 - cm.ps) - dp if dp else vf * (1 - cm.ps)
        self.cash += net; self.cost_paid += (v - net); self.trades += 1; self.parts["stt"] += vf * cm.stt; self.parts["levies"] += vf * (cm.ps - cm.stt); self.parts["dp"] += dp
        if part:
            bv = self.buy_val[j] * n / self.pos[j]; self.buy_val[j] -= bv; self.pos[j] -= n; self.closed.append((j, self.buy_day[j], u, net - bv))
        else:
            self.pos.pop(j); self.closed.append((j, self.buy_day.pop(j), u, net - self.buy_val.pop(j)))
        self.sales.append((j, u, n, float(px)))
        if self.L is not None:
            proceeds = vf * (1 - cm.ded_s) - dp; self.L.record_sell(j, self.dd[u], n, proceeds / n); self.log.append(("S", j, u, n, proceeds))
    def buy(self, j, budget, px_adj, px_raw, u):
        cm = self.cm; fr = px_raw * (1 + cm.slip); fa = px_adj * (1 + cm.slip)
        n_raw = int(np.floor(min(budget, self.cash / (1 + cm.pb)) / fr))
        if n_raw <= 0: return False
        v = n_raw * fr; self.cash -= v * (1 + cm.pb); self.cost_paid += v * cm.pb + n_raw * (fr - px_raw); self.trades += 1; self.pos[j] = v / fa; self.buy_day[j] = u; self.buy_val[j] = v * (1 + cm.pb)
        self.parts["stt"] += v * cm.stt; self.parts["levies"] += v * (cm.pb - cm.stt); self.parts["slippage"] += n_raw * (fr - px_raw)
        if self.L is not None:
            basis = v * (1 + cm.ded_b); self.L.record_buy(j, self.dd[u], self.pos[j], basis / self.pos[j]); self.log.append(("B", j, u, self.pos[j], basis))
        return True


def tax_days(dates, first_u):
    """{session index: financial year end} for each 31 March close inside the run, plus the store's last session for the open year (C11)"""
    T = len(dates); out = {}
    for y in range(int(dates[first_u][:4]), int(dates[-1][:4]) + 2):
        idx = [t for t in range(first_u, T) if dates[t] <= f"{y}-03-31"]
        if idx and dates[idx[-1]] >= f"{y - 1}-04-01": out[idx[-1]] = y
    if T - 1 not in out:
        d = dates[T - 1]; out[T - 1] = int(d[:4]) + 1 if d[5:7] >= "04" else int(d[:4])
    return out


def _liquidation(ledger, items, dd_u, cm, fy, settled_tax):
    """extra tax and charges if every holding were sold at the last close on the last session (C11)"""
    L2 = copy.deepcopy(ledger); charges = 0.0; gross = 0.0
    for j, n, px in items:
        if n <= 0: continue
        v = n * px; vf = v * (1 - cm.slip); dp = cm.dp if vf > 0 else 0.0; charges += v - (vf * (1 - cm.ps) - dp); gross += v
        L2.record_sell(j, dd_u, n, (vf * (1 - cm.ded_s) - dp) / n)
    t = L2.settle_fy(fy)["tax_total"]; return t - settled_tax, charges


def run_rule(D, cm, arm=None, delist_at=None, tax=False, eq0=EQ0, replace_plan=None, seed=None, watch=None, spec=SPEC, lock=True):
    """edge_hunt_f.run_portfolio (trend and exclude branches dropped: MOM12_1 uses neither), copied line for line, with hooks:
    arm (delisting value factor applied from L+1 to the columns in delist_at), cost model cm, tax ledger, starting equity."""
    dates, AC, AO, C, liq, score, reb = D["dates"], D["AC"], D["AO"], D["C"], D["liq"], D["score"][spec["look"]], D["reb"]
    T = len(dates); B = Book(cm, eq0, tax, D["dd"]); last = np.full(AC.shape[1], np.nan); curve = np.full(T, np.nan); rng = np.random.default_rng(seed) if seed is not None else None
    replaced = {}; r_set = {r: i for i, r in enumerate(reb)}; RG = D["RG"]; td = D["taxdays"] if tax else {}; touched = set(); stale = []
    can_buy = lambda u, j: not (lock and RG[u, j] == 0)
    can_sell = lambda u, j, last_: not (lock and RG[u, j] == 0 and np.isfinite(last_[j]) and AO[u, j] < last_[j])
    for u in range(reb[0], T):
        if arm is not None and u in delist_at:
            for j in delist_at[u]: last[j] = last[j] * arm                     # C7: valued at the arm from the session after L
        r = u - 1
        if r in r_set and u < T:
            px_o = np.where(np.isfinite(AO[u]), AO[u], last); ok = liq[r] & np.isfinite(score[r]) & np.isfinite(AO[u])
            order = np.argsort(-np.where(ok, score[r], -np.inf)); order = order[:int(ok.sum())]; rank = {int(j): i for i, j in enumerate(order)}; n_rep = 0
            eq = B.value(np.where(np.isfinite(px_o), px_o, 0.0)); n_sales0 = len(B.sales)
            if rng is None:
                for j in list(B.pos):
                    if rank.get(j, 10 ** 9) >= spec["buf"] and np.isfinite(px_o[j]) and can_sell(u, j, last): B.sell(j, px_o[j], u); n_rep += 1
                cands = [int(j) for j in order if int(j) not in B.pos]
            else:
                want = replace_plan.get(r, 0); held = [j for j in B.pos if np.isfinite(px_o[j])]; gone = [j for j in held if not ok[j]]
                drop = gone + list(rng.permutation([j for j in held if ok[j]]))[:max(0, want - len(gone))]
                for j in drop:
                    if can_sell(u, j, last): B.sell(j, px_o[j], u)
                cands = [int(j) for j in rng.permutation(np.nonzero(ok)[0]) if int(j) not in B.pos]
            stale += [(j, u_) for j, u_, _, _ in B.sales[n_sales0:] if not np.isfinite(AO[u_, j])]
            if tax and B.cash < 0: _forced_trim(B, u, AO, AC, C, last, can_sell)   # C10
            for j in cands:
                if len(B.pos) >= spec["k"]: break
                if not can_buy(u, j): continue
                B.buy(j, eq / spec["k"], AO[u, j], AO[u, j] * C[u, j] / AC[u, j] if np.isfinite(C[u, j]) and np.isfinite(AC[u, j]) else np.nan, u)
            replaced[r] = n_rep
        last = np.where(np.isfinite(AC[u]), AC[u], last)
        if u in td:
            fy = td[u]
            if u == T - 1:
                B.final_fy = fy; st = copy.deepcopy(B.L); s_tax = st.settle_fy(fy)["tax_total"]
                B.liq_extra_tax, B.liq_charges = _liquidation(B.L, [(j, n, last[j] if np.isfinite(last[j]) else 0.0) for j, n in B.pos.items()], D["dd"][u], cm, fy, s_tax)
            res = B.L.settle_fy(fy); B.cash -= res["tax_total"]; B.tax_rows.append(dict(res, paid_on=dates[u]))
        if watch is not None and u in watch:
            for key, j in watch[u]:
                if j in B.pos: touched.add(key)
        curve[u] = B.cash + sum(n * (last[j] if np.isfinite(last[j]) else 0.0) for j, n in B.pos.items())
    return {"curve": curve, "book": B, "replaced": replaced, "touched": touched, "stale": stale, "last": last}


def _forced_trim(B, u, AO, AC, C, last, can_sell):
    """C10: trim every sellable holding by the same fraction (whole shares, rounded up) until cash is not negative"""
    for _ in range(4):
        if B.cash >= 0: return
        items = [(j, n) for j, n in B.pos.items() if np.isfinite(AO[u, j]) and np.isfinite(C[u, j]) and np.isfinite(AC[u, j]) and AO[u, j] > 0 and can_sell(u, j, last)]
        V = sum(n * AO[u, j] for j, n in items)
        if V <= 0: return
        f = min(1.0, (-B.cash + B.cm.dp * len(items)) / (V * (1 - B.cm.slip) * (1 - B.cm.ps)) * 1.002)
        for j, n in items:
            ratio = C[u, j] / AC[u, j]; raw = int(round(n * ratio)); k = min(raw, int(np.ceil(f * raw - 1e-9)))
            if k <= 0: continue
            B.sell(j, AO[u, j], u, n_part=None if k >= raw else k / ratio); B.forced += 1


def run_bench(D, cm, arm=None, dead_from=None, tax=False, dp_on_trims=False, watch=None, eq0=EQ0):
    """edge_hunt_f.run_all_liquid copied line for line, with hooks: delisting arm, cost model, tax ledger (FIFO lots in adjusted units)"""
    dates, AC, AO, liq, reb = D["dates"], D["AC"], D["AO"], D["liq"], D["reb"]; T, N = AC.shape; hold = np.zeros(N); cash = eq0; last = np.full(N, np.nan); curve = np.full(T, np.nan); rs = set(reb)
    flat = cm.slip == 0 and cm.pb == cm.ps and cm.dp == 0; Lg = IndianEquityTaxLedger() if tax else None; dd = D["dd"]; td = D["taxdays"] if tax else {}; touched = set(); out = {"tax_rows": [], "charges": 0.0, "dp": 0.0}
    for u in range(reb[0], T):
        if arm is not None and u in D["delist_at"]:
            for j in D["delist_at"][u]: last[j] = last[j] * arm
        r = u - 1
        if r in rs:
            px = np.where(np.isfinite(AO[u]), AO[u], last); pxz = np.where(np.isfinite(px), px, 0.0); eq = cash + float(hold @ pxz); m = liq[r] & np.isfinite(AO[u])
            if eq <= 0 and not flat:                       # the account is wiped out (only the literal Rs 16-per-trim variant does this): stop
                out["ruined_on"] = dates[u]; break
            if m.any():
                tgt = np.zeros(N); tgt[m] = eq / m.sum() / px[m]; frozen = (hold > 0) & ~np.isfinite(AO[u])
                if arm is not None: frozen &= ~(u >= dead_from)                          # C7: a true delisting is sold at the arm's value
                tgt[frozen] = hold[frozen]
                if flat:
                    traded = float(np.abs(tgt - hold) @ pxz); chg = traded * cm.pb
                    d = tgt - hold
                else:
                    d = tgt - hold; bv = np.where(d > 0, d, 0.0) * pxz; sv = np.where(d < 0, -d, 0.0) * pxz
                    nd = int(((sv > 0.005)).sum()) if dp_on_trims else 0
                    chg = float(bv.sum()) * (cm.slip + cm.pb) + float(sv.sum()) * (cm.slip + cm.ps) + cm.dp * nd; out["dp"] += cm.dp * nd
                out["charges"] += chg
                if Lg is not None:
                    for j in np.nonzero(d < 0)[0]:
                        q = -d[j]
                        if q <= 1e-12 * max(1.0, hold[j]): continue
                        vf = q * pxz[j] * (1 - cm.slip); dpj = cm.dp if (dp_on_trims and vf > 0.005) else 0.0
                        Lg.record_sell(int(j), dd[u], q, (vf * (1 - cm.ded_s) - dpj) / q)
                    for j in np.nonzero(d > 0)[0]:
                        q = d[j]
                        if q <= 1e-12 * max(1.0, tgt[j]): continue
                        Lg.record_buy(int(j), dd[u], q, px[j] * (1 + cm.slip) * (1 + cm.ded_b))
                hold = tgt; cash = eq - float(hold @ pxz) - chg
        last = np.where(np.isfinite(AC[u]), AC[u], last)
        if u in td:
            fy = td[u]
            if u == T - 1:
                st = copy.deepcopy(Lg); s_tax = st.settle_fy(fy)["tax_total"]
                out["liq_extra_tax"], out["liq_charges"] = _liquidation(Lg, [(int(j), float(hold[j]), float(last[j]) if np.isfinite(last[j]) else 0.0) for j in np.nonzero(hold > 0)[0]], dd[u], cm, fy, s_tax)
            res = Lg.settle_fy(fy); cash -= res["tax_total"]; out["tax_rows"].append(dict(res, paid_on=dates[u]))
        if watch is not None and u in watch:
            for key, j in watch[u]:
                if hold[j] > 0: touched.add(key)
        curve[u] = cash + float(hold @ np.where(np.isfinite(last), last, 0.0))
    out.update(curve=curve, ledger=Lg, touched=touched); return out


# ---------------------------------------------------------------- summaries
def fy_returns(curve, dates, start, eq0=EQ0):
    out = {}; prev = eq0; T = len(dates)
    for y in range(int(dates[start][:4]), int(dates[-1][:4]) + 2):
        idx = [t for t in range(start, T) if f"{y - 1}-04-01" <= dates[t] <= f"{y}-03-31" and np.isfinite(curve[t])]
        if not idx: continue
        v = curve[idx[-1]]; out[f"FY{y - 1}-{str(y)[2:]}"] = round(100 * (float(v) / prev - 1), 1); prev = float(v)
    return out


def cagr_exact(curve, dates, start):
    v = curve[start:]; d = dates[start:]; ok = np.isfinite(v); v = v[ok]; d = [x for x, o in zip(d, ok) if o]
    years = (np.datetime64(d[-1]) - np.datetime64(d[0])).astype(int) / 365.25; return 100 * ((float(v[-1]) / EQ0) ** (1 / years) - 1)


def describe(res_curve, dates, start, tax_rows=None, ledger=None, book=None, bench=None):
    s = F.summary(res_curve, dates, start); fy = fy_returns(res_curve, dates, start); full = {k: v for k, v in fy.items() if "FY2011-12" <= k <= "FY2025-26"}
    o = {"end_value_rs": s["end_value_rs"], "yearly_return_pct": s["yearly_return_pct"], "yearly_return_pct_unrounded": round(cagr_exact(res_curve, dates, start), 4), "worst_drawdown_pct": s["worst_drawdown_pct"],
         "drawdown_from": s["drawdown_from"], "drawdown_low": s["drawdown_low"], "worst_calendar_year_pct": s["worst_year_pct"], "by_fy_pct": fy, "worst_fy": min(full, key=full.get), "worst_fy_pct": min(full.values())}
    if tax_rows:
        o["tax_paid_total_rs"] = round(sum(r["tax_total"] for r in tax_rows)); o["tax_by_fy"] = [{"fy": f"FY{r['fy_end'] - 1}-{str(r['fy_end'])[2:]}", "paid_on": r["paid_on"], "stcg_net_rs": round(r["stcg_net"]), "ltcg_net_rs": round(r["ltcg_net"]),
                                                                                                    "taxable_st_rs": round(r["taxable_st"]), "taxable_lt_rs": round(r["taxable_lt"]), "tax_rs": round(r["tax_total"]),
                                                                                                    "short_term_loss_carried_rs": round(r["cf_stcl_after"]), "long_term_loss_carried_rs": round(r["cf_ltcl_after"])} for r in tax_rows]
    if ledger is not None:
        g = ledger.gross_st_profit + ledger.gross_lt_profit; o["short_term_share_of_gains_pct"] = round(100 * ledger.gross_st_profit / g, 1) if g > 0 else None; o["lots_sold_short_term"] = ledger.n_st; o["lots_sold_long_term"] = ledger.n_lt
    if book is not None:
        o.update(trades_a_year=round(book.trades / s["years"], 1), costs_total_rs=round(book.cost_paid), costs_a_year_rs=round(book.cost_paid / s["years"]), cost_parts_rs={k: round(v) for k, v in book.parts.items()}, forced_tax_trims=book.forced)
        if hasattr(book, "liq_extra_tax"): o["value_if_all_sold_at_last_close_after_tax_rs"] = round(float(res_curve[-1]) - book.liq_extra_tax - book.liq_charges); o["tax_on_open_gains_if_sold_rs"] = round(book.liq_extra_tax)
    if bench is not None:
        o["costs_total_rs"] = round(bench["charges"])
        if "liq_extra_tax" in bench: o["value_if_all_sold_at_last_close_after_tax_rs"] = round(float(res_curve[-1]) - bench["liq_extra_tax"] - bench["liq_charges"]); o["tax_on_open_gains_if_sold_rs"] = round(bench["liq_extra_tax"])
    return o


# ---------------------------------------------------------------- C19: the hand-check by separate code
def hand_check(log, dd):
    """recompute every financial year's tax from the trade list alone: rupee basis per position, split in proportion on a partial sale"""
    open_pos = {}; per_fy = {}
    for kind, j, u, q, rs in log:
        d = dd[u]
        if kind == "B": open_pos[j] = [q, rs, d]; continue
        qty, basis, bd = open_pos[j]; part = basis * min(1.0, q / qty); gain = rs - part
        if q >= qty * (1 - 1e-9): del open_pos[j]
        else: open_pos[j] = [qty - q, basis - part, bd]
        fy = d.year + 1 if d.month >= 4 else d.year; row = per_fy.setdefault(fy, {"st": 0.0, "lt": 0.0})
        row["lt" if (d - bd).days > 365 else "st"] += gain
    losses = []; out = {}                       # each: [origin fy, kind 'st'|'lt', amount]
    for fy in range(min(per_fy) if per_fy else 2011, max(per_fy) + 1 if per_fy else 2011):
        st = per_fy.get(fy, {}).get("st", 0.0); lt = per_fy.get(fy, {}).get("lt", 0.0)
        losses = [x for x in losses if fy - x[0] <= 8]
        if st < 0 < lt: m = min(-st, lt); st += m; lt -= m
        for kind_gain in ("lt_by_lt", "st_by_st", "lt_by_st"):
            for x in losses:
                if kind_gain == "lt_by_lt" and x[1] == "lt" and lt > 0: m = min(lt, x[2]); lt -= m; x[2] -= m
                if kind_gain == "st_by_st" and x[1] == "st" and st > 0: m = min(st, x[2]); st -= m; x[2] -= m
                if kind_gain == "lt_by_st" and x[1] == "st" and lt > 0: m = min(lt, x[2]); lt -= m; x[2] -= m
            losses = [x for x in losses if x[2] > 1e-6]
        if st < 0: losses.append([fy, "st", -st]); st = 0.0
        if lt < 0: losses.append([fy, "lt", -lt]); lt = 0.0
        out[fy] = {"stcg_net": per_fy.get(fy, {}).get("st", 0.0), "ltcg_net": per_fy.get(fy, {}).get("lt", 0.0), "tax": 0.208 * st + 0.13 * max(0.0, lt - 125000.0),
                   "st_loss_carried": sum(x[2] for x in losses if x[1] == "st"), "lt_loss_carried": sum(x[2] for x in losses if x[1] == "lt")}
    return out


def lcs(a, b):
    a = "".join(ch for ch in a.upper() if ch.isalnum()); b = "".join(ch for ch in b.upper() if ch.isalnum()); best = 0
    for i in range(len(a)):
        for j in range(len(b)):
            k = 0
            while i + k < len(a) and j + k < len(b) and a[i + k] == b[j + k]: k += 1
            best = max(best, k)
    return best


# ---------------------------------------------------------------- the study
def study():
    log = lambda *a: print(*a, file=sys.stderr, flush=True)
    dates, syms, AC0, AO0, C0, TO0, RG0, fund0 = F.stitch(); T, N = AC0.shape; dd = [date.fromisoformat(x) for x in dates]
    # 1. reproduction check: copies with every hook off against the frozen functions on the unstitched store
    D0 = F.build_inputs(dates, AC0, AO0, C0, TO0, RG0, fund0); reb = D0["reb"]; start = reb[0] + 1; D0.update(dd=dd, taxdays={}, delist_at={})
    fr = F.run_portfolio(D0, SPEC, lock=True); mr = run_rule(D0, COSTS["FLAT_020"]); fb = F.run_all_liquid(D0); mb = run_bench(D0, COSTS["FLAT_020"])
    fr1 = F.run_portfolio(D0, SPEC, lock=True, replace_plan=fr["replaced"], seed=1); mr1 = run_rule(D0, COSTS["FLAT_020"], replace_plan=mr["replaced"], seed=1)
    rep = {"frozen_rule_end_rs": round(float(fr["curve"][-1])), "copy_rule_end_rs": round(float(mr["curve"][-1])), "frozen_benchmark_end_rs": round(float(fb[-1])), "copy_benchmark_end_rs": round(float(mb["curve"][-1])),
           "frozen_random_seed1_end_rs": round(float(fr1["curve"][-1])), "copy_random_seed1_end_rs": round(float(mr1["curve"][-1])), "published_rule_rs": PUBLISHED_RULE, "published_benchmark_rs": PUBLISHED_BENCH,
           "same_monthly_replacements": fr["replaced"] == mr["replaced"], "rule_curves_identical": bool(np.array_equal(fr["curve"], mr["curve"], equal_nan=True)), "benchmark_curves_identical": bool(np.array_equal(fb, mb["curve"], equal_nan=True))}
    rep["passed"] = (rep["frozen_rule_end_rs"] == rep["copy_rule_end_rs"] == PUBLISHED_RULE and rep["frozen_benchmark_end_rs"] == rep["copy_benchmark_end_rs"] == PUBLISHED_BENCH and rep["same_monthly_replacements"]
                     and rep["frozen_random_seed1_end_rs"] == rep["copy_random_seed1_end_rs"])
    log("reproduction", rep)
    if not rep["passed"]: raise SystemExit("the F3 copies do not reproduce edge hunt F with every hook off: nothing is reported")
    stale_f = [(str(syms[j]), dates[u]) for j, u in mr["stale"]]
    del D0, fr, mr, fb, mb, fr1, mr1
    # 2. continuity on the whole store
    arrs, names, stitches, delists, diag, cstats = infer_continuity(dates, syms, AC0, AO0, C0, TO0, RG0, fund0); AC, AO, C, TO, RG, fund = arrs
    del AC0, AO0, TO0, RG0
    log("continuity", cstats, len(stitches), len(delists))
    D = F.build_inputs(dates, AC, AO, C, TO, RG, fund); assert D["reb"] == reb
    delist_at = {}; dead_from = np.full(N, 10 ** 9)
    for x in delists: delist_at.setdefault(x["L"] + 1, []).append(x["col"]); dead_from[x["col"]] = x["L"] + 1
    D.update(dd=dd, taxdays=tax_days(dates, reb[0]), delist_at=delist_at)
    watch = {}
    for i, s in enumerate(stitches): watch.setdefault(s["L"], []).append((("S", i), s["col"]))
    for i, x in enumerate(delists): watch.setdefault(x["L"], []).append((("D", i), x["col"]))
    # 3. the grid: rule and benchmark, 3 arms x 3 cost models x pre / post tax
    rule, bench, rand = {}, {}, {}; touched = {}; prim = {}
    for arm, fac in ARMS.items():
        for cn, cm in COSTS.items():
            for tx in (False, True):
                key = "post_tax" if tx else "pre_tax"; w = watch if (arm == PRIMARY_ARM and cn == PRIMARY_COST and tx) else None
                r = run_rule(D, cm, arm=fac, delist_at=delist_at, tax=tx, watch=w); b = run_bench(D, cm, arm=fac, dead_from=dead_from, tax=tx, watch=w)
                rule.setdefault(arm, {}).setdefault(cn, {})[key] = dict(describe(r["curve"], dates, start, r["book"].tax_rows, r["book"].L, book=r["book"]), sales_without_an_opening_price=len(r["stale"]))
                bench.setdefault(arm, {}).setdefault(cn, {})[key] = describe(b["curve"], dates, start, b["tax_rows"], b["ledger"], bench=b)
                if w is not None: touched["rule"] = r["touched"]; touched["benchmark"] = b["touched"]
                if cn == PRIMARY_COST: prim[(arm, tx)] = r
                if cn == PRIMARY_COST:     # random portfolios (C12)
                    ends = []; tr = set()
                    for sd in range(1, N_RANDOM + 1):
                        q = run_rule(D, cm, arm=fac, delist_at=delist_at, tax=tx, replace_plan=r["replaced"], seed=sd, watch=w); ends.append(float(q["curve"][-1])); tr |= q["touched"]
                    if w is not None: touched["random"] = tr
                    ends = np.array(ends); yrs = F.summary(r["curve"], dates, start)["years"]; g = lambda v: round(100 * ((float(v) / EQ0) ** (1 / yrs) - 1), 1)
                    rand.setdefault(arm, {})[key] = {"runs": N_RANDOM, "rule_above": int((ends < float(r["curve"][-1])).sum()), "median_end_rs": round(float(np.median(ends))), "median_yearly_pct": g(np.median(ends)),
                                                     "p95_yearly_pct": g(np.percentile(ends, 95)), "best_yearly_pct": g(ends.max()), "worst_yearly_pct": g(ends.min()), "best_end_rs": round(float(ends.max()))}
                log(arm, cn, key, rule[arm][cn][key]["yearly_return_pct"], bench[arm][cn][key]["yearly_return_pct"], rand.get(arm, {}).get(key, {}).get("rule_above"))
    bdp = {}
    for tx in (False, True):
        b = run_bench(D, COSTS[PRIMARY_COST], arm=ARMS[PRIMARY_ARM], dead_from=dead_from, tax=tx, dp_on_trims=True)
        if "ruined_on" in b:
            cv = b["curve"]; yrs = [d for d, v in zip(dates, cv) if np.isfinite(v)]
            bdp["post_tax" if tx else "pre_tax"] = {"wiped_out_on": b["ruined_on"], "dp_charges_rs": round(b["dp"]), "value_mid_2011_rs": round(float(cv[max(t for t in range(T) if dates[t][:7] == "2011-06")]))}
        else: bdp["post_tax" if tx else "pre_tax"] = dict(describe(b["curve"], dates, start, b["tax_rows"], b["ledger"], bench=b), dp_charges_rs=round(b["dp"]))
    # 4. CASH70 (C13)
    cash70 = {}; cm = COSTS[PRIMARY_COST]
    for tx in (False, True):
        r = run_rule(D, cm, arm=ARMS[PRIMARY_ARM], delist_at=delist_at, tax=tx, eq0=0.7 * EQ0)
        for rate in (0.0, 0.06):
            sl = np.full(T, np.nan); v = 0.3 * EQ0; base = v; sl[reb[0]] = v; slt = []
            for u in range(reb[0] + 1, T):
                v *= (1 + rate) ** ((dd[u] - dd[u - 1]).days / 365.0)
                if tx and u in D["taxdays"]:
                    t = max(0.0, v - base) * STCG_EFF_RATE; v -= t; base = v; slt.append(round(t))
                sl[u] = v
            tot = r["curve"] + sl; cash70.setdefault(f"cash_at_{int(rate * 100)}pct", {})["post_tax" if tx else "pre_tax"] = dict(describe(tot, dates, start), cash_sleeve_tax_rs=sum(slt), equity_sleeve_tax_rs=round(sum(x["tax_total"] for x in r["book"].tax_rows)))
    # 5. Rs 20 crore and Rs 50 crore pools
    liqv = {}
    for fl, nm in ((2000.0, "rs_20_crore"), (5000.0, "rs_50_crore")):
        Dx = F.build_inputs(dates, AC, AO, C, TO, RG, fund, liq_floor=fl); Dx.update(dd=dd, taxdays=D["taxdays"], delist_at=delist_at); liqv[nm] = {"liquid_stocks_now": int(Dx["liq"][reb[-1]].sum())}
        for tx in (False, True):
            r = run_rule(Dx, cm, arm=ARMS[PRIMARY_ARM], delist_at=delist_at, tax=tx); b = run_bench(Dx, cm, arm=ARMS[PRIMARY_ARM], dead_from=dead_from, tax=tx); k = "post_tax" if tx else "pre_tax"
            liqv[nm][k] = {"rule": describe(r["curve"], dates, start, r["book"].tax_rows, r["book"].L, book=r["book"]), "same_pool_benchmark": describe(b["curve"], dates, start, b["tax_rows"], b["ledger"], bench=b)}
        del Dx
    # 6. hand-check (C19) on the primary arm's post-tax rule run
    pr = prim[(PRIMARY_ARM, True)]; B = pr["book"]; hc = hand_check(B.log, dd); led = {r["fy_end"]: r for r in B.tax_rows}; rows = []; worst = 0.0
    for fy in sorted(led):
        h = hc.get(fy, {"tax": 0.0, "stcg_net": 0.0, "ltcg_net": 0.0, "st_loss_carried": 0.0, "lt_loss_carried": 0.0}); diff = h["tax"] - led[fy]["tax_total"]; worst = max(worst, abs(diff))
        rows.append({"fy": f"FY{fy - 1}-{str(fy)[2:]}", "ledger_tax_rs": round(led[fy]["tax_total"], 2), "separate_code_tax_rs": round(h["tax"], 2), "difference_rs": round(diff, 2), "stcg_net_rs": round(h["stcg_net"]), "ltcg_net_rs": round(h["ltcg_net"]),
                     "ledger_stcg_net_rs": round(led[fy]["stcg_net"]), "ledger_ltcg_net_rs": round(led[fy]["ltcg_net"]), "st_loss_carried_rs": round(h["st_loss_carried"]), "ledger_st_loss_carried_rs": round(led[fy]["cf_stcl_after"]), "lt_loss_carried_rs": round(h["lt_loss_carried"])})
    named = [x for x in rows if x["fy"] in ("FY2017-18", "FY2018-19", "FY2019-20")]
    hcheck = {"registered_years": named, "every_year": rows, "largest_difference_rs": round(worst, 2), "agree_to_the_rupee": worst < 1.0}
    # 7. continuity outputs
    audit = json.loads(AUDIT.read_text())["count"]["rows"]; col_of = {str(syms[j]): j for j in range(N)}; by_old = {s["old_symbol"]: s for s in stitches}; by_del = {x["symbol"]: x for x in delists}
    a13 = []
    for row in audit:
        sy = row["stock"]; j = col_of[sy]
        aud = [x["symbol"] for x in row["new_symbols_right_after"]]; near = diag.get(j, {}).get("near", [])
        if sy in by_old: s = by_old[sy]; a13.append({"stock": sy, "resolution_type": "INFERRED_RENAME", "stitched_to": s["new_symbol"], "last_trade_date": s["last_trade_date"], "joined_from": s["joined_from"], "price_gap_pct": s["price_gap_pct"],
                                                    "audit_list_new_symbols": aud, "agrees_with_audit_list": s["new_symbol"] in aud, "nearest_new_symbols": near})
        else: a13.append({"stock": sy, "resolution_type": "TRUE_DELIST" if sy in by_del else "NOT_VANISHED", "last_trade_date": diag.get(j, {}).get("L") and dates[diag[j]["L"]], "audit_list_new_symbols": aud,
                          "agrees_with_audit_list": not aud, "nearest_new_symbols": near})
    n13 = sum(1 for x in a13 if x["resolution_type"] == "INFERRED_RENAME")
    tk = set().union(*touched.values())
    lastp = prim[(PRIMARY_ARM, True)]["last"]

    def impact(col, L):          # C18; B.closed and B.sales are appended together, one entry per sale
        tot = 0.0; found = False; bd0 = None
        for (jj, bd, sd, _), (j2, u, n, px) in zip(B.closed, B.sales):
            if jj == col and bd <= L < u and (bd0 is None or bd == bd0): bd0 = bd; tot += n * (px - AC[L, col]); found = True
        if col in B.pos and B.buy_day[col] <= L and (bd0 is None or B.buy_day[col] == bd0):
            tot += B.pos[col] * ((lastp[col] if np.isfinite(lastp[col]) else 0.0) - AC[L, col]); found = True
        return round(tot) if found else None
    vlog = []
    for i, s in enumerate(stitches):
        key = ("S", i)
        if key in tk:
            vlog.append({"old_symbol": s["old_symbol"], "resolved_symbol": s["new_symbol"], "entity": s["entity"], "resolution_type": "INFERRED_RENAME", "last_trade_date": s["last_trade_date"], "joined_from": s["joined_from"], "price_gap_pct": s["price_gap_pct"],
                         "held_by": {"rule": key in touched["rule"], "benchmark": key in touched["benchmark"], "random": key in touched["random"]}, "pnl_impact_inr": impact(s["col"], s["L"]) if key in touched["rule"] else None,
                         "names_look_unrelated": lcs(s["old_symbol"], s["new_symbol"]) < 3})
    for i, x in enumerate(delists):
        key = ("D", i)
        if key in tk:
            vlog.append({"old_symbol": x["symbol"], "resolved_symbol": None, "entity": x["entity"], "resolution_type": "TRUE_DELIST", "last_trade_date": x["last_trade_date"], "last_close": x["last_close"],
                         "held_by": {"rule": key in touched["rule"], "benchmark": key in touched["benchmark"], "random": key in touched["random"]}, "pnl_impact_inr": impact(x["col"], x["L"]) if key in touched["rule"] else None})
    unrelated = [{"old_symbol": s["old_symbol"], "new_symbol": s["new_symbol"], "last_trade_date": s["last_trade_date"], "price_gap_pct": s["price_gap_pct"], "touched_a_portfolio": ("S", i) in tk} for i, s in enumerate(stitches) if lcs(s["old_symbol"], s["new_symbol"]) < 3]
    cont = dict(cstats, stitches_total=len(stitches), true_delistings_total=len(delists), stitches_touching_a_portfolio=sum(1 for v in vlog if v["resolution_type"] == "INFERRED_RENAME"),
                true_delistings_touching_a_portfolio=sum(1 for v in vlog if v["resolution_type"] == "TRUE_DELIST"), stitches_to_a_symbol_priced_on_the_store_first_day=sum(1 for s in stitches if s["store_start_successor"]),
                chains=sum(1 for s in stitches if s["entity"].count(">") >= 2), audit_13=a13, audit_13_stitched=n13,
                audit_13_check_after_the_run={"labelled": "a check, not a bar: the execution audit's own list of new symbols starting within 5 sessions at a price within 10% (design/data/edge_hunt_f_execution_audit.json)",
                                              "stitched_to_a_symbol_on_that_list": sum(1 for x in a13 if x["resolution_type"] == "INFERRED_RENAME" and x["agrees_with_audit_list"]),
                                              "stitched_to_a_symbol_not_on_that_list": [[x["stock"], x["stitched_to"], x["audit_list_new_symbols"]] for x in a13 if x["resolution_type"] == "INFERRED_RENAME" and not x["agrees_with_audit_list"]],
                                              "on_that_list_but_not_stitched": [[x["stock"], x["audit_list_new_symbols"]] for x in a13 if x["resolution_type"] != "INFERRED_RENAME" and x["audit_list_new_symbols"]]}, stitches_names_look_unrelated_check=unrelated,
                stale_sales_before_continuity_rule_flat=len(stale_f), stale_sales_after_continuity_primary_arm=[(names[j], dates[u]) for j, u in prim[(PRIMARY_ARM, True)]["stale"]],
                all_stitches=[{k: s[k] for k in ("old_symbol", "new_symbol", "last_trade_date", "joined_from", "price_gap_pct", "gap_sessions")} for s in stitches])
    # 8. readings
    P = rule[PRIMARY_ARM][PRIMARY_COST]["post_tax"]; BQ = bench[PRIMARY_ARM][PRIMARY_COST]["post_tax"]; RQ = rand[PRIMARY_ARM]["post_tax"]
    gap = P["yearly_return_pct_unrounded"] - BQ["yearly_return_pct_unrounded"]
    bars = {"1_continuity": {"value": n13, "needed": "at least 10 of 13", "met": n13 >= 10},
            "2_post_tax_growth": {"rule_yearly_pct": P["yearly_return_pct_unrounded"], "benchmark_yearly_pct": BQ["yearly_return_pct_unrounded"], "ahead_by_points": round(gap, 4), "needed": "at least +16.0% a year and at least 5.0 points ahead",
                                  "met": P["yearly_return_pct_unrounded"] >= 16.0 and gap >= 5.0},
            "3_against_chance_after_tax": {"above": RQ["rule_above"], "of": N_RANDOM, "needed": "above at least 98", "met": RQ["rule_above"] >= 98},
            "4_hand_check": {"largest_difference_rs": hcheck["largest_difference_rs"], "met": hcheck["agree_to_the_rupee"]}}
    if not (bars["2_post_tax_growth"]["met"] and bars["3_against_chance_after_tax"]["met"]): word = "does not hold after tax and costs"
    elif not bars["1_continuity"]["met"]: word = "holds, continuity unsettled"
    else: word = "holds after tax and costs"
    return {"_meta": {"built_by": "tools/research/edge_hunt_f3_isin_tax.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "supplied_spec_md5": SPEC_MD5, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions, {N} symbols)",
                      "first_trade": dates[start], "rebalances": len(reb), "primary": "MOMENTUM_15 (top 15 by 12-1 month strength, buffer 30, lock rule), DELIST_HAIR_50, itemised costs, post-tax",
                      "tax_law": "current law (FY2026-27) applied to every year; no surcharge, basic exemption or other income modelled", "choices_made_at_build_time": ["C" + " ".join(x.split()) for x in __doc__.split("Choices made at build time")[1].split("\n C")[1:]]},
            "reproduction_check": rep, "readings": {"word": word, "bars": bars}, "continuity": cont, "vanished_audit_log": vlog, "rule": rule, "benchmark": bench, "benchmark_with_dp_charge_on_every_trim": bdp, "random": rand,
            "cash70": cash70, "liquidity_versions": liqv, "hand_check": hcheck}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--md-only", action="store_true"); a = ap.parse_args(argv)
    check_registration()
    if not a.md_only: OUT.write_text(json.dumps(study(), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8")
    doc = json.loads(OUT.read_text(encoding="utf-8")); print(json.dumps(doc["readings"]))
    MD.write_text(render(doc), encoding="utf-8")


def _p(x): return "n/a" if x is None else f"{x:+.1f}%"
def _rs(x): return "n/a" if x is None else ("-" if x < 0 else "") + "Rs " + _inr(abs(int(round(x))))
def _inr(n):
    s = str(n)
    if len(s) <= 3: return s
    head, tail = s[:-3], s[-3:]; parts = []
    while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
    if head: parts.insert(0, head)
    return ",".join(parts) + "," + tail


ARM_WORDS = {"DELIST_LAST_CLOSE": "at its last close (as edge hunt F)", "DELIST_HAIR_50": "at half its last close", "DELIST_ZERO": "at zero"}
COST_WORDS = {"ITEMISED": "itemised (STT, levies, Rs 16 per sale, 0.15% slippage)", "FLAT_020": "flat 0.20% a side (edge hunt F)", "FLAT_050": "flat 0.50% a side (stress)"}


def render(doc):
    m = doc["_meta"]; rd = doc["readings"]; b = rd["bars"]; rep = doc["reproduction_check"]; c = doc["continuity"]; A, Pa, Ca = doc["rule"], PRIMARY_ARM, PRIMARY_COST
    P = A[Pa][Ca]; Q = doc["benchmark"][Pa][Ca]; R = doc["random"][Pa]; hc = doc["hand_check"]
    L = ["# Edge hunt F3: the slow strength rule after symbol continuity, delistings, Indian tax and small-account costs (23 Nov 2026)", "",
         f"Registration: `{m['registration']}` (md5 {m['registration_md5']}), committed before any run; it adapts the owner's specification saved at `design/reviews/EDGE_HUNT_F3_ISIN_TAX_SPEC_SUPPLIED_2026-11-23.md`. "
         f"Every number below comes from `design/data/edge_hunt_f3_isin_tax.json`, built by `tools/research/edge_hunt_f3_isin_tax.py`. One continuous paper run from {m['first_trade']} to the store's last day, {m['rebalances']} month-ends, Rs 1,50,000, whole shares, no trading on locked days. "
         "Nothing here was traded. This is a description of past prices, not advice to buy, sell or put money into anything.", "",
         f"Tax: {m['tax_law']}.", "",
         f"## The registered word: **{rd['word']}**", "",
         "The rule: hold the 15 liquid stocks that rose most from 12 months to 1 month ago, in equal parts; sell one only when it falls out of the top 30 at a month-end; trade at the next open (edge hunt F's primary, the paper account MOMENTUM_15). "
         "The primary version for the bars: a stock that truly stops trading is valued at half its last price, itemised costs, after tax.", "",
         "| The specification's bar | Needed | Result | Met |", "|---|---|---|---|",
         f"| 1. Continuity: vanished holdings from the execution audit followed into a new symbol | at least 10 of 13 | {b['1_continuity']['value']} of 13 | {'yes' if b['1_continuity']['met'] else 'no'} |",
         f"| 2. Growth after tax | at least +16.0% a year, and 5.0 points a year ahead of the benchmark after tax | {_p(b['2_post_tax_growth']['rule_yearly_pct'])} a year against {_p(b['2_post_tax_growth']['benchmark_yearly_pct'])}: {b['2_post_tax_growth']['ahead_by_points']:+.1f} points | {'yes' if b['2_post_tax_growth']['met'] else 'no'} |",
         f"| 3. Against chance after tax | above at least 98 of 100 random portfolios | above {b['3_against_chance_after_tax']['above']} of 100 | {'yes' if b['3_against_chance_after_tax']['met'] else 'no'} |",
         f"| 4. Hand-check of the tax (separate code) | agree to the rupee | largest difference Rs {b['4_hand_check']['largest_difference_rs']:.2f} | {'yes' if b['4_hand_check']['met'] else 'no'} |", "",
         "{BAR1_NOTE}", "",
         "The word follows the registration: \"holds after tax and costs\" only if bars 1, 2 and 3 are all met; \"does not hold after tax and costs\" if bar 2 or 3 fails; \"holds, continuity unsettled\" if only bar 1 fails. "
         "The benchmark is every liquid stock in equal parts, rebalanced each month; it is not an index fund (the daily files carry no index), and because it sells a little of every stock each month it pays more tax than a held index fund would.", "",
         "## First: the engine is edge hunt F's engine", "",
         f"With continuity, delisting arms, itemised costs and tax all switched off, this study's copy of the engine ends at {_rs(rep['copy_rule_end_rs'])} (edge hunt F's frozen code: {_rs(rep['frozen_rule_end_rs'])}; published {_rs(rep['published_rule_rs'])}) "
         f"and the benchmark at {_rs(rep['copy_benchmark_end_rs'])} (frozen {_rs(rep['frozen_benchmark_end_rs'])}; published {_rs(rep['published_benchmark_rs'])}). The month-by-month replacements are the same, and random portfolio no. 1 ends at the same rupee ({_rs(rep['copy_random_seed1_end_rs'])}). "
         f"Check passed: {'yes' if rep['passed'] else 'NO'}.", "",
         "## The primary version: before and after tax", "",
         "| Rs 1,50,000 from " + m["first_trade"] + " | Became | A year | Worst fall | Worst financial year | Tax paid in all |", "|---|---|---|---|---|---|"]
    ck = c["audit_13_check_after_the_run"]; vl = doc["vanished_audit_log"]; imp = {v["old_symbol"]: v["pnl_impact_inr"] for v in vl if v["held_by"]["rule"]}
    wrong = ck["stitched_to_a_symbol_not_on_that_list"]; missed = ck["on_that_list_but_not_stitched"]; right = ck["stitched_to_a_symbol_on_that_list"]
    doubt = [x[0] for x in wrong] + [x[0] for x in missed]; dsum = sum(imp.get(x) or 0 for x in doubt)
    note = (f"**Bar 1 is met as written, by the smallest margin, and it rests on joins that look wrong.** A check made after the run (not a bar): the execution audit listed, for each of the 13, the new symbols that started within 5 sessions at a price within 10%. "
            f"{right} of the {b['1_continuity']['value']} joins go to a symbol on that list. "
            + ("; ".join(f"{a} was joined to {n_}" + (f" (the list has {', '.join(l_)})" if l_ else " (the list has none)") for a, n_, l_ in wrong)) + ". "
            + ("; ".join(f"{a} was not joined to {', '.join(l_)}" for a, l_ in missed)) + (" (in each, money traded in the new symbol's first 20 sessions was below a third of the old symbol's last 20). " if missed else ". ")
            + f"By the names, {right} of 13 holdings are followed to the right company, under the bar's 10: on that reading the word would be \"holds, continuity unsettled\". The registered word is not changed. "
            f"Against edge hunt F's treatment, these {len(doubt)} doubtful holdings changed the rule's account by {_rs(dsum)} in all at the time ({'; '.join(f'{x} {_rs(imp.get(x))}' for x in doubt if imp.get(x) is not None)}); bars 2 and 3 were passed with these joins in place.")
    L = [x.replace("{BAR1_NOTE}", note) for x in L]
    for nm, x in (("The rule, before tax", P["pre_tax"]), ("The rule, after tax", P["post_tax"]), ("Benchmark, before tax", Q["pre_tax"]), ("Benchmark, after tax", Q["post_tax"])):
        L.append(f"| {nm} | {_rs(x['end_value_rs'])} | {_p(x['yearly_return_pct'])} | {_p(x['worst_drawdown_pct'])} | {x['worst_fy']} {_p(x['worst_fy_pct'])} | {_rs(x.get('tax_paid_total_rs')) if 'tax_paid_total_rs' in x else '-'} |")
    for k, nm in (("pre_tax", "before tax"), ("post_tax", "after tax")):
        L.append(f"| 100 random portfolios, {nm} (middle one) | {_rs(R[k]['median_end_rs'])} | {_p(R[k]['median_yearly_pct'])} (best {_p(R[k]['best_yearly_pct'])}) | | | |")
    pt = P["post_tax"]
    L += ["", f"After tax the rule is above {R['post_tax']['rule_above']} of the 100 random portfolios (before tax: {R['pre_tax']['rule_above']}). "
          f"If every holding had been sold on the last day and the tax on it paid, the rule would end at {_rs(pt.get('value_if_all_sold_at_last_close_after_tax_rs'))} and the benchmark at {_rs(Q['post_tax'].get('value_if_all_sold_at_last_close_after_tax_rs'))}. "
          f"The rule trades about {pt['trades_a_year']:.0f} times a year; costs over the whole run {_rs(pt['costs_total_rs'])} (STT {_rs(pt['cost_parts_rs']['stt'])}, levies {_rs(pt['cost_parts_rs']['levies'])}, DP charges {_rs(pt['cost_parts_rs']['dp'])}, slippage {_rs(pt['cost_parts_rs']['slippage'])}). "
          f"Tax bills larger than the cash in hand were met {pt['forced_tax_trims']} times by trimming holdings at the next month-end.", "",
          "## Tax paid by financial year (the rule, primary version)", "",
          f"{pt['short_term_share_of_gains_pct']}% of the rupees made on winning sales came from holdings kept a year or less, taxed at 20.80% ({pt['lots_sold_short_term']} sales short-term, {pt['lots_sold_long_term']} long-term). "
          f"The benchmark: {Q['post_tax']['short_term_share_of_gains_pct']}% short-term, tax paid in all {_rs(Q['post_tax']['tax_paid_total_rs'])}.", "",
          "| Financial year | Account return | Short-term gains, net | Long-term gains, net | Tax paid | Short-term loss carried forward |", "|---|---|---|---|---|---|"]
    for r in pt["tax_by_fy"]:
        L.append(f"| {r['fy']} | {_p(pt['by_fy_pct'].get(r['fy']))} | {_rs(r['stcg_net_rs'])} | {_rs(r['ltcg_net_rs'])} | {_rs(r['tax_rs'])} | {_rs(r['short_term_loss_carried_rs'])} |")
    L += [f"| All years | | | | {_rs(pt['tax_paid_total_rs'])} | |", "", "FY2026-27 is not over: its gains realised so far are taxed on the store's last day (a build-time choice, so that no realised gain escapes tax).", "",
          "## The hand-check (separate code, from the trade list alone)", "",
          "The tax for every year was recomputed from the list of buys and sales by code that does not use the ledger (it carries each position's rupee cost and splits it in proportion on a part sale, and runs its own set-off and carry-forward). The registered years:", "",
          "| Financial year | Short-term net | Long-term net | Tax, ledger | Tax, separate code | Difference | Short-term loss carried forward |", "|---|---|---|---|---|---|---|"]
    for r in hc["registered_years"]:
        L.append(f"| {r['fy']} | {_rs(r['stcg_net_rs'])} | {_rs(r['ltcg_net_rs'])} | Rs {r['ledger_tax_rs']:,.2f} | Rs {r['separate_code_tax_rs']:,.2f} | Rs {abs(r['difference_rs']):.2f} | {_rs(r['st_loss_carried_rs'])} |")
    y19 = next((r for r in hc["registered_years"] if r["fy"] == "FY2018-19"), None); cfy = [r["fy"] for r in hc["every_year"] if r["st_loss_carried_rs"] > 0]
    if y19 and y19["stcg_net_rs"] < 0 and y19["st_loss_carried_rs"] == 0:
        L += ["", f"FY2018-19 was a losing year for short-term trades ({_rs(y19['stcg_net_rs'])} net), but that loss was set off inside the year against {_rs(y19['ltcg_net_rs'])} of long-term gains, so nothing was carried into FY2019-20. "
              f"The registered years therefore do not exercise the carry-forward; it is exercised in {', '.join(cfy)} (a short-term loss carried into the next year), and those years agree too."]
    L += ["", f"Across all {len(hc['every_year'])} years the largest difference is Rs {hc['largest_difference_rs']:.2f}.", "",
          "## The three delisting arms (itemised costs)", "", f"A stock that stops trading with no successor found is valued, from the day after its last price, {', '.join(ARM_WORDS.values())}; the same for the rule, the benchmark and the random portfolios.", "",
          "| A delisted holding is valued | Rule before tax | Rule after tax | Benchmark before tax | Benchmark after tax | Random middle after tax | Rule above random, after tax |", "|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        x = A[arm][Ca]; y = doc["benchmark"][arm][Ca]; z = doc["random"][arm]
        L.append(f"| {ARM_WORDS[arm]} | {_p(x['pre_tax']['yearly_return_pct'])} | {_p(x['post_tax']['yearly_return_pct'])} | {_p(y['pre_tax']['yearly_return_pct'])} | {_p(y['post_tax']['yearly_return_pct'])} | {_p(z['post_tax']['median_yearly_pct'])} | {z['post_tax']['rule_above']} of 100 |")
    lc = A["DELIST_LAST_CLOSE"]; f0 = lc["FLAT_020"]["pre_tax"]; b0 = doc["benchmark"]["DELIST_LAST_CLOSE"]["FLAT_020"]["pre_tax"]
    g_lc = lc[Ca]["post_tax"]["yearly_return_pct_unrounded"] - doc["benchmark"]["DELIST_LAST_CLOSE"][Ca]["post_tax"]["yearly_return_pct_unrounded"]
    g_z = A["DELIST_ZERO"][Ca]["post_tax"]["yearly_return_pct_unrounded"] - doc["benchmark"]["DELIST_ZERO"][Ca]["post_tax"]["yearly_return_pct_unrounded"]
    L += ["", f"Continuity alone (delisted holdings at their last close, edge hunt F's 0.20% a side, before tax): the rule makes {_p(f0['yearly_return_pct'])} a year ({_rs(f0['end_value_rs'])}), against edge hunt F's +28.9% and the execution audit's range of +20.9% to +28.9%; the benchmark {_p(b0['yearly_return_pct'])}.", "",
          "Several of the \"true delistings\" listed further down are mergers paid in the buyer's shares at a ratio other than one for one (for example HDFC into HDFCBANK, MINDTREE into LTIM, GSKCONS into HINDUNILVR). The price rule cannot follow those, so the half and zero arms overstate what a holder lost; this weighs more on the benchmark and the random portfolios, which hold more of them. "
          f"After tax with itemised costs, the rule is {g_lc:+.1f} points a year ahead of the benchmark when delisted holdings keep their last close, {b['2_post_tax_growth']['ahead_by_points']:+.1f} at half, {g_z:+.1f} at zero."]
    L += ["", "## Every arm and cost model, a year", "", "| Delisted valued | Costs | Rule before tax | Rule after tax | Benchmark before tax | Benchmark after tax | Rule worst fall after tax |", "|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        for cn in COSTS:
            x = A[arm][cn]; y = doc["benchmark"][arm][cn]
            L.append(f"| {ARM_WORDS[arm]} | {COST_WORDS[cn]} | {_p(x['pre_tax']['yearly_return_pct'])} | {_p(x['post_tax']['yearly_return_pct'])} | {_p(y['pre_tax']['yearly_return_pct'])} | {_p(y['post_tax']['yearly_return_pct'])} | {_p(x['post_tax']['worst_drawdown_pct'])} |")
    bd = doc["benchmark_with_dp_charge_on_every_trim"]
    lit = lambda x: f"is wiped out by {x['wiped_out_on']} (DP charges {_rs(x['dp_charges_rs'])} by then)" if "wiped_out_on" in x else f"makes {_p(x['yearly_return_pct'])} a year (DP charges {_rs(x['dp_charges_rs'])})"
    both = lit(bd['pre_tax']) == lit(bd['post_tax']); litx = f"{lit(bd['pre_tax'])}, before and after tax" if both else f"{lit(bd['pre_tax'])} before tax, and {lit(bd['post_tax'])} after tax"
    L += ["", f"The benchmark above pays the percentage costs on every trade but not the Rs 16 DP charge on its monthly trims (a build-time choice that makes it stronger). Read literally, with Rs 16 on every trim, it {litx}: "
          "a basket of hundreds of stocks trimmed every month cannot be held this way by a Rs 1.5 lakh account. Reported, not read.", "",
          "## Reported beside, with no verdict", ""]
    c7 = doc["cash70"]
    for k, nm in (("cash_at_0pct", "30% kept in cash earning nothing"), ("cash_at_6pct", "30% in cash earning 6% a year (taxed each year at 20.80%)")):
        L.append(f"- **CASH70, {nm}:** {_p(c7[k]['pre_tax']['yearly_return_pct'])} a year before tax, {_p(c7[k]['post_tax']['yearly_return_pct'])} after (Rs 1,50,000 became {_rs(c7[k]['post_tax']['end_value_rs'])}); worst fall after tax {_p(c7[k]['post_tax']['worst_drawdown_pct'])}. Split once at the start, never rebalanced.")
    for k, nm in (("rs_20_crore", "Rs 20 crore"), ("rs_50_crore", "Rs 50 crore")):
        v = doc["liquidity_versions"][k]
        L.append(f"- **Only stocks trading {nm}+ a day** ({v['liquid_stocks_now']} now): the rule {_p(v['pre_tax']['rule']['yearly_return_pct'])} before tax, {_p(v['post_tax']['rule']['yearly_return_pct'])} after; every stock of the same pool {_p(v['pre_tax']['same_pool_benchmark']['yearly_return_pct'])} before, {_p(v['post_tax']['same_pool_benchmark']['yearly_return_pct'])} after.")
    L += [f"- **Worst fall** of the rule after tax: {_p(pt['worst_drawdown_pct'])} ({pt['drawdown_from']} to {pt['drawdown_low']}); worst complete financial year {pt['worst_fy']} {_p(pt['worst_fy_pct'])}.", "",
          "## Symbol continuity, inferred from prices", "",
          "The daily files carry no ISIN, so a change of name or a merger is inferred: a symbol that stops for good is joined to a new symbol that starts within 20 sessions before to 10 sessions after, at a first price within 10% of the old last price and with similar money traded; pairs are matched one to one, closest price first. "
          "The join is made on the whole store before any portfolio runs, so the rule, the benchmark and the random portfolios see the same companies. A holding carries its share count across, with no sale.", "",
          f"- Symbols that stop for good: {c['vanished']}. Joined to a successor: **{c['stitches_total']}**. Left as true delistings: {c['true_delistings_total']}. Joins that touched a portfolio (held on the last day of the old symbol by the rule, the benchmark or a random portfolio): {c['stitches_touching_a_portfolio']}; true delistings that touched one: {c['true_delistings_touching_a_portfolio']}.",
          f"- Joins where one side was flagged as a fund and the other not: {c['fund_flag_changed']} (they are kept out of the stock list, as funds). Joins to a symbol priced on the store's first day: {c['stitches_to_a_symbol_priced_on_the_store_first_day']}. Chains of three or more symbols: {c['chains']}.",
          f"- Sales booked on a day with no opening price: {c['stale_sales_before_continuity_rule_flat']} in edge hunt F's run; {len(c['stale_sales_after_continuity_primary_arm'])} in the primary version here" + (f" ({'; '.join(f'{a} on {d}' for a, d in c['stale_sales_after_continuity_primary_arm'])})." if c['stale_sales_after_continuity_primary_arm'] else "."), "",
          "### The 13 vanished holdings of the execution audit (bar 1)", "", "| Stock | Last price | Result | The audit's list of new symbols |", "|---|---|---|---|"]
    for x in c["audit_13"]:
        if x["resolution_type"] == "INFERRED_RENAME": res = f"joined to **{x['stitched_to']}** from {x['joined_from']} (first price {x['price_gap_pct']:.1f}% from the last)"
        else:
            nr = x.get("nearest_new_symbols") or []
            why = "; ".join(f"{n['symbol']} (from {n['first_price_on']}, price {n['price_gap_pct']:.1f}% away, money traded x{n['turnover_ratio']})" for n in nr[:3]) or "no new symbol started in the window"
            res = f"true delisting. Nearest new symbols: {why}"
        L.append(f"| {x['stock']} | {x['last_trade_date']} | {res} | {', '.join(x['audit_list_new_symbols']) or 'none'}{'' if x['agrees_with_audit_list'] else ' (differs)'} |")
    vl = doc["vanished_audit_log"]; sl = [v for v in vl if v["resolution_type"] == "INFERRED_RENAME"]; dl = [v for v in vl if v["resolution_type"] == "TRUE_DELIST"]
    L += ["", f"### Every join that touched a portfolio ({len(sl)})", "", "\"Rule impact\" is what the rule's holding gained or lost by being carried into the new symbol instead of being sold at the old last close (edge hunt F's treatment), in the primary version. "
          "Names that share no three letters in a row are marked \"names unrelated?\": a labelled check only; nothing was changed because of it.", "",
          "| Old symbol | New symbol | Old symbol's last day | Held by | Rule impact | Check |", "|---|---|---|---|---|---|"]
    for v in sorted(sl, key=lambda v: v["last_trade_date"]):
        hb = ", ".join(k for k in ("rule", "benchmark", "random") if v["held_by"][k])
        L.append(f"| {v['old_symbol']} | {v['resolved_symbol']} | {v['last_trade_date']} | {hb} | {_rs(v['pnl_impact_inr']) if v['pnl_impact_inr'] is not None else ''} | {'names unrelated?' if v['names_look_unrelated'] else ''} |")
    L += ["", f"### Every true delisting that touched a portfolio ({len(dl)})", "", "\"Rule impact\" here is the rupees lost against edge hunt F by valuing the rule's holding at half its last close.", "",
          "| Symbol | Last day | Last close | Held by | Rule impact |", "|---|---|---|---|---|"]
    for v in sorted(dl, key=lambda v: v["last_trade_date"]):
        hb = ", ".join(k for k in ("rule", "benchmark", "random") if v["held_by"][k])
        L.append(f"| {v['old_symbol']} | {v['last_trade_date']} | {v['last_close']:,.2f} | {hb} | {_rs(v['pnl_impact_inr']) if v['pnl_impact_inr'] is not None else ''} |")
    un = c["stitches_names_look_unrelated_check"]
    L += ["", f"All joins whose names share no three letters in a row: {len(un)} of {c['stitches_total']} ({sum(1 for x in un if x['touched_a_portfolio'])} of them touched a portfolio). Some are real changes of name (for example MERCK to PGHL); others look like two different companies that happened to start and stop at a similar price. "
          "The registration's price rule cannot tell them apart; NSE's official list of symbol changes (a local-machine step) can.", "",
          "## Choices made at build time (the registration is silent on each; fixed before any F3 number existed)", ""]
    L += [f"- {x}" for x in m["choices_made_at_build_time"]]
    L += ["", "## Changes to the reference tax ledger", "", "Three clear bugs were fixed in `tools/research/indian_tax_ledger.py`; the tax rules themselves are as supplied:", "",
          "1. A sale of more shares than the ledger held was silently ignored for the excess, so a gain or loss could go missing. It now stops with an error.",
          "2. A lot was removed only when exactly zero shares were left; with fractions of a share (the benchmark) a rounding residue left a phantom lot. A tolerance is used.",
          "3. A financial year could be settled twice or out of order. It now must go forward one year at a time.", "",
          "Unit tests (`tools/research/test_indian_tax_ledger.py`): a short-term gain; 365 against 366 days; a long-term gain under and over Rs 1,25,000; a short-term loss offsetting a long-term gain; a long-term loss not offsetting a short-term gain (this year or carried forward); carry-forward used, and expiring after 8 years; FIFO with fractions; overselling; settling twice.", "",
          "## Checked by a second route, and not", "",
          "- Checked: the engine copy against edge hunt F's frozen code (to the rupee, above); the tax ledger by unit tests and by the separate recomputation of every financial year; the continuity result on the 13 audit holdings against the execution audit's own list of new symbols.",
          "- Not checked: the joins against NSE's official symbol-change list (not fetched in the cloud; a local-machine step); the tax rules against a chartered accountant; the costs against a broker's contract notes. The random portfolios and the benchmark use the same code as the rule, so a shared error would not show.", "",
          "## Limits", "", f"- {m['tax_law'][0].upper() + m['tax_law'][1:]}; grandfathering and the owner's other income not modelled. Short-term gains are taxed at 20.80%, long-term gains above Rs 1,25,000 a year at 13.00%, losses set off and carried forward 8 years.",
          "- Itemised costs assume zero brokerage. Slippage 0.15% each side is an assumption, not a measurement.",
          "- Continuity is inferred from prices; some joins are wrong (see the check above) and a few real renames may be missed. A true delisting at half or zero is an assumption about what a holder recovers.",
          "- One history, daily prices, bonus and split ratios estimated. No independent auditor. Nothing here has been traded.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
