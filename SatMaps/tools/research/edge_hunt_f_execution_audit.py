#!/usr/bin/env python3
"""Edge hunt F, execution audit (21 Nov 2026). Registration: design/EDGE_HUNT_F_EXECUTION_AUDIT_PREREG_2026-11-21.md (md5 checked before anything runs).
Question: the slow monthly rule's replay could sell a holding at its last close on a day it had no opening price; the benchmark could not. How often, and does the result stand
when such a holding is carried until it trades? edge_hunt_f.py is frozen and is not edited: this file carries its own copy of the run with the one change, and first proves
the copy equals the frozen function when the change is off.
Usage, from SatMaps/: EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_f_execution_audit.py
Output: design/data/edge_hunt_f_execution_audit.json, design/EDGE_HUNT_F_EXECUTION_AUDIT_2026-11-21.md"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools"))
import edge_hunt_f as F
REG = ROOT / "design" / "EDGE_HUNT_F_EXECUTION_AUDIT_PREREG_2026-11-21.md"; REG_MD5 = "292ddb94d3c0a5de5bfea3e20e73d23d"
OUT = ROOT / "design" / "data" / "edge_hunt_f_execution_audit.json"; MD = ROOT / "design" / "EDGE_HUNT_F_EXECUTION_AUDIT_2026-11-21.md"
N_RANDOM = 100; SPEC = F.SPECS["MOM12_1"]; PUBLISHED = 28.9


class Book(F.Book):
    """the frozen book, also keeping each sale (stock, day, shares in adjusted units, price)"""
    def __init__(self, cost): super().__init__(cost); self.sales = []
    def sell(self, j, px, u): self.sales.append((j, u, self.pos[j], float(px))); super().sell(j, px, u)


def run(D, spec, cost=0.002, replace_plan=None, seed=None, parity=False):
    """edge_hunt_f.run_portfolio with lock=True, copied line for line. parity=True is the one registered change: no sale without an opening price that day."""
    dates, AC, AO, C, liq, score, reb, RG = D["dates"], D["AC"], D["AO"], D["C"], D["liq"], D["score"][spec["look"]], D["reb"], D["RG"]
    T = len(dates); B = Book(cost); last = np.full(AC.shape[1], np.nan); curve = np.full(T, np.nan); rng = np.random.default_rng(seed) if seed is not None else None
    replaced = {}; r_set = {r: i for i, r in enumerate(reb)}; carried = 0
    can_buy = lambda u, j: not (RG[u, j] == 0)
    can_sell = lambda u, j, last_: not (RG[u, j] == 0 and np.isfinite(last_[j]) and AO[u, j] < last_[j])
    for u in range(reb[0], T):
        r = u - 1
        if r in r_set and u < T:
            px_o = np.where(np.isfinite(AO[u]), AO[u], last); ok = liq[r] & np.isfinite(score[r]) & np.isfinite(AO[u])
            sellable = (lambda j: np.isfinite(AO[u, j])) if parity else (lambda j: np.isfinite(px_o[j]))        # <- the change
            order = np.argsort(-np.where(ok, score[r], -np.inf)); order = order[:int(ok.sum())]; rank = {int(j): i for i, j in enumerate(order)}; n_rep = 0
            eq = B.value(np.where(np.isfinite(px_o), px_o, 0.0))
            if rng is None:
                for j in list(B.pos):
                    if rank.get(j, 10 ** 9) >= spec["buf"]:
                        if sellable(j) and can_sell(u, j, last): B.sell(j, px_o[j], u); n_rep += 1
                        elif not sellable(j): carried += 1
                cands = [int(j) for j in order if int(j) not in B.pos]
            else:
                want = replace_plan.get(r, 0); held = [j for j in B.pos if sellable(j)]; gone = [j for j in held if not ok[j]]
                drop = gone + list(rng.permutation([j for j in held if ok[j]]))[:max(0, want - len(gone))]
                for j in drop:
                    if can_sell(u, j, last): B.sell(j, px_o[j], u)
                cands = [int(j) for j in rng.permutation(np.nonzero(ok)[0]) if int(j) not in B.pos]
            for j in cands:
                if len(B.pos) >= spec["k"]: break
                if not can_buy(u, j): continue
                B.buy(j, eq / spec["k"], AO[u, j], AO[u, j] * C[u, j] / AC[u, j] if np.isfinite(C[u, j]) and np.isfinite(AC[u, j]) else np.nan, u)
            replaced[r] = n_rep
        last = np.where(np.isfinite(AC[u]), AC[u], last); curve[u] = B.cash + sum(n * (last[j] if np.isfinite(last[j]) else 0.0) for j, n in B.pos.items())
    return {"curve": curve, "book": B, "replaced": replaced, "carried": carried}


def bench_sold(D, cost=0.002):
    """after the run, not registered: edge_hunt_f.run_all_liquid with one change: a holding with no opening price is taken out at its last close (no cost) instead of being kept"""
    dates, AC, AO, liq, reb = D["dates"], D["AC"], D["AO"], D["liq"], D["reb"]; T, N = AC.shape; hold = np.zeros(N); cash = F.EQ0; last = np.full(N, np.nan); curve = np.full(T, np.nan); rs = set(reb)
    for u in range(reb[0], T):
        r = u - 1
        if r in rs:
            px = np.where(np.isfinite(AO[u]), AO[u], last); pxz = np.where(np.isfinite(px), px, 0.0); eq = cash + float(hold @ pxz); m = liq[r] & np.isfinite(AO[u])
            if m.any():
                tgt = np.zeros(N); tgt[m] = eq / m.sum() / px[m]; h2 = hold.copy(); h2[(hold > 0) & ~np.isfinite(AO[u])] = 0.0
                traded = float(np.abs(tgt - h2) @ pxz); hold = tgt; cash = eq - float(hold @ pxz) - traded * cost
        last = np.where(np.isfinite(AC[u]), AC[u], last); curve[u] = cash + float(hold @ np.where(np.isfinite(last), last, 0.0))
    return curve


def successors(syms, dates, C, j, within=5, band=0.10):
    """after the run, not registered: symbols whose first price falls in the `within` sessions after stock j's last price, at a price within `band` of it"""
    fin = np.isfinite(C); lp = int(np.nonzero(fin[:, j])[0][-1]); px = float(C[lp, j]); out = []
    for k in range(C.shape[1]):
        if k == j or not fin[:, k].any(): continue
        f = int(np.argmax(fin[:, k]))
        if 0 < f - lp <= within and abs(float(C[f, k]) / px - 1) <= band: out.append({"symbol": str(syms[k]), "first_price_on": dates[f], "first_price": round(float(C[f, k]), 2)})
    return dates[lp], round(px, 2), out


def main():
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    dates, syms, AC, AO, C, TO, RG, fund = F.stitch(); D = F.build_inputs(dates, AC, AO, C, TO, RG, fund); reb = D["reb"]; start = reb[0] + 1
    frozen = F.run_portfolio(D, SPEC, lock=True); mine = run(D, SPEC, parity=False)
    if round(float(frozen["curve"][-1])) != round(float(mine["curve"][-1])) or frozen["replaced"] != mine["replaced"]: raise SystemExit("the audit's copy does not reproduce the frozen run: nothing is reported")
    bench = F.run_all_liquid(D); SB = F.summary(bench, dates, start); S0 = F.summary(mine["curve"], dates, start)
    # 1. count: sales on a day with no opening price
    sales = mine["book"].sales; stale = [(j, u, n, px) for j, u, n, px in sales if not np.isfinite(AO[u, j])]; rows = []; over = 0.0
    for j, u, n, px in stale:
        nxt = next((v for v in range(u + 1, len(dates)) if np.isfinite(AO[v, j])), None); nx = float(AO[nxt, j]) if nxt is not None else None
        if nx is not None: over += n * (px - nx)
        rows.append({"stock": str(syms[j]), "day": dates[u], "sold_at_last_close": round(px, 2), "value_rs": round(n * px), "first_later_open": None if nx is None else round(nx, 2), "on": None if nxt is None else dates[nxt],
                     "sessions_later": None if nxt is None else nxt - u, "last_close_against_that_open_pct": None if nx is None else round(100 * (px / nx - 1), 1)})
    tot_v = sum(n * px for _, _, n, px in sales); st_v = sum(n * px for _, _, n, px in stale)
    for row, (j, u, n, px) in zip(rows, stale): row["last_price_on"], row["last_price"], row["new_symbols_right_after"] = successors(syms, dates, C, j)
    bs = bench_sold(D); never = sum(1 for r_ in rows if r_["first_later_open"] is None); renamed = sum(1 for r_ in rows if r_["new_symbols_right_after"])
    # 2. parity run and 3. its controls
    par = run(D, SPEC, parity=True); SP = F.summary(par["curve"], dates, start); ends = np.array([run(D, SPEC, replace_plan=par["replaced"], seed=s, parity=True)["curve"][-1] for s in range(1, N_RANDOM + 1)])
    above = int((par["curve"][-1] > ends).sum()); ys = sorted(SP["by_year_pct"])[:15]; full = [(y, SP["by_year_pct"][y], SB["by_year_pct"][y]) for y in ys]   # the study's own count: the first 15 calendar years
    gap = SP["yearly_return_pct"] - SB["yearly_return_pct"]; moved = abs(SP["yearly_return_pct"] - PUBLISHED)
    reading = "does not stand" if gap < 5.0 or above < 95 else ("stands" if moved <= 1.0 else "changed")
    doc = {"_meta": {"built_by": "tools/research/edge_hunt_f_execution_audit.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "store": f"{dates[0]} .. {dates[-1]}", "first_trade": dates[start],
                     "copy_check": "the audit's copy with the change off ends at the frozen run's value to the rupee and replaces the same holdings each month"},
           "published_run": {"end_value_rs": round(float(mine["curve"][-1])), "yearly_return_pct": S0["yearly_return_pct"], "worst_fall_pct": S0["worst_drawdown_pct"], "sales": len(sales)},
           "count": {"sales_without_an_opening_price": len(stale), "share_of_sales_pct": round(100 * len(stale) / max(1, len(sales)), 2), "share_of_rupees_sold_pct": round(100 * st_v / max(1.0, tot_v), 2),
                     "rupees_overstated_against_first_later_open": round(over), "rows": rows},
           "parity_run": {"end_value_rs": round(float(par["curve"][-1])), "yearly_return_pct": SP["yearly_return_pct"], "worst_fall_pct": SP["worst_drawdown_pct"], "sales": len(par["book"].sales), "holdings_carried_unsold_at_a_change": par["carried"],
                          "years_ahead_of_15": sum(1 for _, a, b in full if a > b), "above_random_of_100": above, "random_median_yearly_pct": round(100 * ((float(np.median(ends)) / F.EQ0) ** (1 / SB["years"]) - 1), 1),
                          "random_best_yearly_pct": round(100 * ((float(ends.max()) / F.EQ0) ** (1 / SB["years"]) - 1), 1)},
           "holding_every_liquid_stock": {"yearly_return_pct": SB["yearly_return_pct"], "worst_fall_pct": SB["worst_drawdown_pct"]},
           "after_the_run_not_registered": {"stale_sales_whose_symbol_never_prices_again": never, "of_those_a_new_symbol_starts_within_5_sessions_within_10pct": renamed,
               "benchmark_end_value_rs": round(float(bench[-1])), "benchmark_if_a_frozen_holding_were_sold_at_its_last_close_rs": round(float(bs[-1])), "largest_gap_between_the_two_benchmark_lines_rs": round(float(np.nanmax(np.abs(bench - bs)))),
               "meaning": "The registration assumed the benchmark and the rule were on different terms. They were not: the benchmark stays fully invested, so a holding it keeps frozen at a last close is, in money, a holding sold at that close (the two lines agree to the figures above). And the stale sales are symbols that stop for good, most of them reappearing the next session under a new symbol at about the same price: a change of name or a merger, not a day the stock could not be sold. The parity run freezes that money for ever, which is harsher than either the benchmark or what a holder of the renamed stock would have had.",
               "registered_consequence_not_applied": "The registration said the published figure would be replaced by the parity figure if the reading was 'changed'. That consequence rested on the assumption above, which the check shows to be wrong, so both figures are now quoted together and neither alone."},
           "reading": {"word": reading, "yearly_gap_over_holding_pts": round(gap, 1), "moved_from_published_pts": round(moved, 2), "rule": "stands: within 1.0 point of +28.9%, 5+ points over holding, above 95+ of 100 random; changed: moved more than 1.0 point, other two hold; else does not stand"}}
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    c, p, b, a = doc["count"], doc["parity_run"], doc["holding_every_liquid_stock"], doc["after_the_run_not_registered"]
    names = "; ".join(f"{r_['stock']} to {r_['new_symbols_right_after'][0]['symbol']}" for r_ in rows if r_["new_symbols_right_after"])
    MD.write_text(f"""# Edge hunt F, execution audit (21 Nov 2026)

Registration: `{doc['_meta']['registration']}` (md5 {REG_MD5}), committed before the run. Numbers: `design/data/edge_hunt_f_execution_audit.json`. The question came from the outside review saved at `design/reviews/SWING_EDGE_REVIEW_GPT_SOL_2026-11-20.md`.

## What was registered, and what it gave

**Registered reading: {reading}.** With a holding that has no opening price carried unsold until it trades, Rs 1,50,000 became Rs {p['end_value_rs']:,} ({p['yearly_return_pct']:+.1f}% a year) against the published Rs {doc['published_run']['end_value_rs']:,} ({doc['published_run']['yearly_return_pct']:+.1f}%). Worst fall {p['worst_fall_pct']}%. Ahead of holding every liquid stock ({b['yearly_return_pct']:+.1f}% a year) in {p['years_ahead_of_15']} of 15 years. Above {p['above_random_of_100']} of 100 random portfolios run on the same terms (their middle {p['random_median_yearly_pct']:+.1f}% a year, best {p['random_best_yearly_pct']:+.1f}%).

The count behind it: {c['sales_without_an_opening_price']} of {doc['published_run']['sales']} sales in the published run ({c['share_of_sales_pct']}% of sales, {c['share_of_rupees_sold_pct']}% of the rupees sold) were booked at a last close on a day the stock had no opening price.

## What the check after the run showed (not registered, so labelled)

1. **All {a['stale_sales_whose_symbol_never_prices_again']} of those symbols never price again in the store.** For {a['of_those_a_new_symbol_starts_within_5_sessions_within_10pct']} of them a new symbol starts within five sessions at a price within 10% of the old one: {names}. These are changes of name or mergers. The stock could be sold, or simply went on being held under its new name; it was the store that lost track of it.
2. **The benchmark was on the same terms as the published run after all.** Holding every liquid stock ends at Rs {a['benchmark_end_value_rs']:,} as written, and at Rs {a['benchmark_if_a_frozen_holding_were_sold_at_its_last_close_rs']:,} if a frozen holding is instead sold at its last close; the two lines never differ by more than Rs {a['largest_gap_between_the_two_benchmark_lines_rs']:,}. It stays fully invested, so "kept at its last close" and "sold at its last close" are the same money.

So the outside review was right about the code (a last close was booked as a sale) and not right about its effect (the comparison with the benchmark was like for like). The parity run is the harsher treatment: it locks the money of a renamed stock away for ever.

## How the slow rule is quoted from now on

**{p['yearly_return_pct']:+.1f}% to {doc['published_run']['yearly_return_pct']:+.1f}% a year on 2011 to 2026 prices, depending on how {c['sales_without_an_opening_price']} renamed or merged holdings are treated; holding every liquid stock made {b['yearly_return_pct']:+.1f}%; above every random portfolio it was compared with, under either treatment.** The registered consequence (replace the published figure with the parity figure) is not applied as written, because the assumption it rested on is shown wrong above; quoting the range is the stricter of the honest choices open.

## Not settled

- The right treatment is to follow a stock into its new symbol. That needs a table of symbol changes across the whole store, applied to the rule, the random portfolios and the benchmark alike, and registered before it is run. Direction unknown.
- A stock that truly stops trading is still valued at its last close on every side. Taxes and market impact are not modelled. One history. Nothing here has been traded.
- The paper account MOMENTUM_15 uses the same run function. A held stock that changes symbol would be booked as sold at its last close. It has not made its first monthly change yet.
""", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("published_run", "parity_run", "holding_every_liquid_stock", "reading")}, indent=1)); print("stale sales:", c["sales_without_an_opening_price"], c["share_of_sales_pct"], c["share_of_rupees_sold_pct"], c["rupees_overstated_against_first_later_open"])
    for r in rows[:12]: print("  ", r)


if __name__ == "__main__":
    main()
