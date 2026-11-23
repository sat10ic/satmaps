#!/usr/bin/env python3
"""The slow strength rule after Indian tax and costs: a small payload for the web app, copied from edge hunt F3.

Reads design/data/edge_hunt_f3_isin_tax.json (built by tools/research/edge_hunt_f3_isin_tax.py; report
design/EDGE_HUNT_F3_2026-11-23.md) and writes web/public/data/slow_rule_after_tax.json. No new computation: every value is
copied from the path recorded beside it in _meta.sources; the "more" sentence is those values put into words.
Usage (from SatMaps/): python3 tools/research/f3_payload.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC, REPORT = "design/data/edge_hunt_f3_isin_tax.json", "design/EDGE_HUNT_F3_2026-11-23.md"
OUT = ROOT / "web" / "public" / "data" / "slow_rule_after_tax.json"
ARM = ["rule", "DELIST_HAIR_50", "ITEMISED"]  # the registered primary: delisted at half its last close, itemised costs
PATHS = {
    "yearly_after_tax_pct": ARM + ["post_tax", "yearly_return_pct"],
    "yearly_before_tax_pct": ARM + ["pre_tax", "yearly_return_pct"],
    "end_value_after_tax_rs": ARM + ["post_tax", "end_value_rs"],
    "worst_fall_after_tax_pct": ARM + ["post_tax", "worst_drawdown_pct"],
    "tax_paid_rs": ARM + ["post_tax", "tax_paid_total_rs"],
    "short_term_share_of_gains_pct": ARM + ["post_tax", "short_term_share_of_gains_pct"],
    "costs_total_rs": ARM + ["post_tax", "costs_total_rs"],
    "every_stock_yearly_after_tax_pct": ["benchmark", "DELIST_HAIR_50", "ITEMISED", "post_tax", "yearly_return_pct"],
    "random_middle_yearly_after_tax_pct": ["random", "DELIST_HAIR_50", "post_tax", "median_yearly_pct"],
    "random_runs": ["random", "DELIST_HAIR_50", "post_tax", "runs"],
    "random_below_rule": ["random", "DELIST_HAIR_50", "post_tax", "rule_above"],
    "audit_holdings_joined": ["continuity", "audit_13_stitched"],
    "joined_to_another_name": ["continuity", "audit_13_check_after_the_run", "stitched_to_a_symbol_not_on_that_list"],
    "word": ["readings", "word"],
    "first_trade": ["_meta", "first_trade"],
    "tax_law": ["_meta", "tax_law"],
}


def get(d, path):
    for k in path:
        d = d[k]
    return d


def inr(v):  # Indian digit grouping, e.g. 3990269 -> 39,90,269
    s = str(int(round(v)))
    head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        tail, head = head[-2:] + "," + tail, head[:-2]
    return f"₹{head},{tail}" if head else f"₹{tail}"


def sg(v):
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.1f}%"


def main():
    d = json.loads((ROOT / SRC).read_text(encoding="utf-8"))
    report = (ROOT / REPORT).read_text(encoding="utf-8")
    # text copied from F3, asserted so a changed F3 fails here instead of drifting: start Rs 1,50,000 (report); costs (choice C8)
    c8 = next(c for c in d["_meta"]["choices_made_at_build_time"] if c.startswith("C8 "))
    assert "Rs 1,50,000 from 2011-02-01" in report and "1.0015" in c8 and "Rs 16 DP charge" in c8, "F3 text changed: recheck this payload"
    v = {k: get(d, p) for k, p in PATHS.items()}
    off = v["joined_to_another_name"]
    first = v["first_trade"]
    mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(first[5:7]) - 1]
    more = (f"Edge hunt F3, a replay on past prices from {int(first[8:10])} {mon} {first[:4]}; nothing was traded. "
            f"{inr(150000)} became {inr(v['end_value_after_tax_rs'])} after {inr(v['tax_paid_rs'])} of tax "
            f"({v['short_term_share_of_gains_pct']:.1f}% of the gains came from holdings kept a year or less) and {inr(v['costs_total_rs'])} of costs; "
            f"worst fall {sg(v['worst_fall_after_tax_pct'])}. The middle of {v['random_runs']} random portfolios: {sg(v['random_middle_yearly_after_tax_pct'])} a year after tax. "
            f"Tax: {v['tax_law']}. Costs: securities transaction tax, exchange charges, ₹16 a sale and a 0.15% worse price each way. "
            f"Caution: renamed stocks were matched from prices; by name {len(off)} of the {v['audit_holdings_joined']} matched audit holdings went to a "
            f"different company ({', '.join(f'{a} to {b}' for a, b, *_ in off)}); NSE's official symbol-change check is a local step, not yet run.")
    out = {
        "_meta": {"built_by": "tools/research/f3_payload.py", "built_from": SRC, "report": REPORT,
                  "registration": d["_meta"]["registration"], "registration_md5": d["_meta"]["registration_md5"],
                  "primary": d["_meta"]["primary"], "start_rs_source": f"{REPORT}: 'Rs 1,50,000 from 2011-02-01'",
                  "sources": {k: {"file": SRC, "path": p} for k, p in PATHS.items()},
                  "note": "Copied, not computed. A replay on past prices, not advice."},
        **v, "start_rs": 150000, "more": more,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {sg(v['yearly_after_tax_pct'])} a year against {sg(v['every_stock_yearly_after_tax_pct'])}")


if __name__ == "__main__":
    main()
