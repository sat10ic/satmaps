#!/usr/bin/env python3
"""Dated tier corrections (16 Nov 2026): design/data/tier_corrections.json, a traceable layer ON TOP of the audited study files.

The audited study result files (design/data/asym_map.json and the rest) stay byte-for-byte as audited. When a later audited check shows
that a row's tier no longer holds, the correction is written here, generated from that check's own JSON by key path (nothing typed),
and the NON-frozen builders (build_poly_read.py, build_asym_board.py, build_findings.py, asym_edge_report.py) apply it on top of what
the frozen cores produce. Today there is one correction:

  MOTION_20 (asym_map row D|IN_MOTION|ret5_pct|20..999|LOW3): EDGE -> LEAD. With stocks in their first 20 evenings on the liquid list
  removed from the row and from its benchmark, the row's own result a day is no longer clear of zero (first-entry check of studies 1
  and 2, design/data/first_entry_check_s12.json; independent audit commit 9596453, design/data/first_entry_check_s12_audit.json).

Rules the appliers share (load / check / words below):
  - file absent  -> no correction, every builder's output unchanged;
  - a correction whose row id is not in the study file it corrects -> hard error (SystemExit), never a silent skip;
  - a correction whose original_tier is not the study file's tier -> hard error (the study changed; the correction must be re-made).

Run from SatMaps/:  python web/tools/build_tier_corrections.py
Test:               python web/tools/test_build_tier_corrections.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # SatMaps/
OUT = ROOT / "design" / "data" / "tier_corrections.json"
F_S12 = "design/data/first_entry_check_s12.json"
F_AUD = "design/data/first_entry_check_s12_audit.json"
F_MAP = "design/data/asym_map.json"
AUDIT_COMMIT = "9596453"
DATE = "2026-11-16"
ROW = "D|IN_MOTION|ret5_pct|20..999|LOW3"
KEY = "MOTION_20"
LONG = {"EDGE": "shown to make money", "LEAD": "beats a random stock; not shown to make money", "NONE": "no advantage shown"}
SHORT = {"EDGE": "Made money", "LEAD": "Beats random only", "NONE": "No advantage"}
CLASS = {"EDGE": "money", "LEAD": "beats", "NONE": "none"}


def _md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def resolve(doc, path):
    x = doc
    for seg in path:
        if isinstance(seg, str) and seg.startswith("[") and seg.endswith("]") and "=" in seg and isinstance(x, list):
            k, v = seg[1:-1].split("=", 1)
            hit = [e for e in x if isinstance(e, dict) and str(e.get(k)) == v]
            if len(hit) != 1:
                raise KeyError(f"{seg}: {len(hit)} matches")
            x = hit[0]
        else:
            x = x[seg]
    return x


def build(root=ROOT):
    s12 = json.loads((root / F_S12).read_text(encoding="utf-8"))
    aud = json.loads((root / F_AUD).read_text(encoding="utf-8"))
    src, figs = {}, {}

    def g(name, f, path):
        v = resolve(s12 if f == F_S12 else aud, path)
        figs[name] = v; src[name] = {"file": f, "path": path}
        return v
    R = ["study1", "rows", f"[key={KEY}]"]
    otier = g("original.tier", F_S12, R + ["with", "tier"])
    ctier = g("corrected.tier", F_S12, R + ["without", "tier"])
    if resolve(s12, R + ["row"]) != ROW:
        raise SystemExit(f"{F_S12}: {KEY} is not row {ROW}")
    for side, vn in (("original", "with"), ("corrected", "without")):
        for k in ("trades", "stocks", "days", "net_r_per_trade", "q", "without_top5_per_trade", "without_top5_per_day", "lacks", "top5_stocks"):
            g(f"{side}.{k}", F_S12, R + [vn, k])
        for k in ("net_r_per_day", "excess_per_day"):
            for e in ("mean", "lo", "hi"):
                g(f"{side}.{k}.{e}", F_S12, R + [vn, k, e])
    g("newly_liquid_share_pct", F_S12, R + ["newly_liquid_share_pct"])
    g("rows_passing.with", F_S12, ["study1", "tiers_with", "EDGE"])
    g("rows_passing.without", F_S12, ["study1", "tiers_without", "EDGE"])
    # robustness of the definition (the independent audit's own code): first 10 / 20 / 40 liquid evenings, and row-only removal
    for nm, vn in (("k10", "without_K10"), ("k20", "without_K20"), ("k40", "without_K40"), ("row_only", "without_K20_row_only")):
        A = ["study1", KEY, vn]
        g(f"robust.{nm}.trades", F_AUD, A + ["trades"])
        g(f"robust.{nm}.tier", F_AUD, A + ["tier_rule", "asym_core.boot", "tier"])
        for k in ("own_per_day", "excess_per_day"):
            for e in ("mean", "lo", "hi"):
                g(f"robust.{nm}.{k}.{e}", F_AUD, A + [k, "asym_core_boot", e])
    g("newly_liquid_trades.trades", F_AUD, ["study1", KEY, "newly_liquid_trades", "trades"])
    g("newly_liquid_trades.net_r_per_trade", F_AUD, ["study1", KEY, "newly_liquid_trades", "net_r_per_trade"])
    g("newly_liquid_trades.share_of_row_gross_r_pct", F_AUD, ["study1", KEY, "newly_liquid_trades", "share_of_row_gross_r_pct"])
    g("top5_share_of_row_gross_pct", F_AUD, ["study1", KEY, "newly_liquid_trades", "top5_share_of_row_gross_pct"])
    # the three account lanes (Rs 1.5 lakh, 1% a trade, ten fixed starts): first start, median, best, worst, without the top 3 / 5 / 10 stocks
    for lane in ("LEADER_95", "MOTION_20", "NEARHIGH_95"):
        for side, vn in (("original", "with"), ("corrected", "without")):
            P = ["portfolios", "lanes", lane, vn]
            g(f"accounts.{lane}.{side}.return_pct", F_S12, P + ["return_pct"])
            g(f"accounts.{lane}.{side}.starts_median_pct", F_S12, P + ["starts_median_pct"])
            g(f"accounts.{lane}.{side}.starts_min_pct", F_S12, P + ["starts_min_pct"])
            g(f"accounts.{lane}.{side}.starts_max_pct", F_S12, P + ["starts_max_pct"])
            g(f"accounts.{lane}.{side}.trades", F_S12, P + ["trades"])
            g(f"accounts.{lane}.{side}.max_drawdown_pct", F_S12, P + ["max_drawdown_pct"])
            for k in (3, 5, 10):
                g(f"accounts.{lane}.{side}.without_top{k}_pct", F_AUD, ["accounts", lane, vn, "without", f"top{k}", "return_pct"])
    if otier != "EDGE" or ctier != "LEAD":
        raise SystemExit(f"{F_S12}: {KEY} reads {otier} -> {ctier}; this correction is EDGE -> LEAD and must be re-made")
    amap = json.loads((root / F_MAP).read_text(encoding="utf-8"))
    mrow = {r["id"]: r for r in amap["rows"]}.get(ROW)
    if mrow is None:
        raise SystemExit(f"{F_MAP}: row {ROW} not found")
    if mrow["tier"] != otier:
        raise SystemExit(f"{F_MAP}: row {ROW} is {mrow['tier']}, the check's original is {otier}")
    corr = {"row": ROW, "key": KEY, "study_file": F_MAP, "label": resolve(s12, R + ["label"]),
            "original_tier": otier, "corrected_tier": ctier, "date": DATE,
            "reason": ("With stocks in their first 20 evenings on the liquid list removed from the row and from its benchmark, the row's own "
                       "result a day is no longer clear of zero, so it beats a random stock but is not shown to make money."),
            "tier_words": {"long": f"{LONG[ctier]} (corrected 16 Nov: was '{LONG[otier]}' before stocks newly on the liquid list were removed)",
                           "short": SHORT[ctier], "class": CLASS[ctier],
                           "original_long": LONG[otier], "original_short": SHORT[otier], "original_class": CLASS[otier]},
            "audit_commit": AUDIT_COMMIT,
            "source": {"file": F_S12, "row_path": R, "audit_file": F_AUD, "audit_script": "tools/research/first_entry_check_s12_audit.py",
                       "check_script": "tools/research/first_entry_check_s12.py", "report": "design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md"},
            "figures": figs, "figure_sources": src}
    return {"_meta": {"built_by": "web/tools/build_tier_corrections.py", "kind": "dated correction layer on top of the audited study files (which stay as audited)",
                      "inputs": {f: {"md5": _md5(root / f)} for f in (F_S12, F_AUD, F_MAP)},
                      "rule": ("every figure is read by key path (figure_sources) from the check's JSON or its independent audit's JSON; appliers: file absent = no change, "
                               "unknown row id = hard error, original_tier not the study file's tier = hard error"),
                      "applied_by": ["web/tools/build_poly_read.py", "web/tools/build_asym_board.py", "web/tools/build_findings.py", "web/tools/asym_edge_report.py"],
                      "not_applied_to": "web/tools/paper_ledger_asym.py and its ledger (frozen): its MOTION_20 lane keeps recording, the forward test of the corrected row"},
            "corrections": [corr]}


# ---------------------------------------------------------------- shared by the appliers
def load(path=OUT, known_rows=None, tiers=None):
    """[] when the file is absent. known_rows: the row ids of the study file the appliers read; tiers: {row id: tier} there.
    Unknown row id or an original tier that is not the study file's -> SystemExit."""
    p = Path(path)
    if not p.exists():
        return []
    cs = json.loads(p.read_text(encoding="utf-8")).get("corrections") or []
    for c in cs:
        if known_rows is not None and c["row"] not in known_rows:
            raise SystemExit(f"tier correction for unknown row id {c['row']!r} ({p})")
        if tiers is not None and tiers.get(c["row"]) != c["original_tier"]:
            raise SystemExit(f"tier correction {c['row']}: study tier {tiers.get(c['row'])!r} is not the correction's original {c['original_tier']!r} ({p})")
    return cs


def note(c):
    """one plain sentence for any payload that carries the corrected tier"""
    return (f"Corrected {c['date']} ({c['original_tier']} -> {c['corrected_tier']}): {c['reason']} Source: {c['source']['file']} "
            f"{'/'.join(c['source']['row_path'])}; audit commit {c['audit_commit']}.")


def corrected_record(c):
    """the corrected pooled record in poly_core's cell field names, every value from the correction's figures"""
    F = c["figures"]
    return {"trades": F["corrected.trades"], "stocks": F["corrected.stocks"], "days": F["corrected.days"], "net_r_per_trade": F["corrected.net_r_per_trade"],
            "net_r_per_day": {"mean": F["corrected.net_r_per_day.mean"], "lo": F["corrected.net_r_per_day.lo"], "hi": F["corrected.net_r_per_day.hi"], "days": F["corrected.days"]},
            "excess_over_random_per_day": {"mean": F["corrected.excess_per_day.mean"], "lo": F["corrected.excess_per_day.lo"], "hi": F["corrected.excess_per_day.hi"], "days": F["corrected.days"]},
            "q": F["corrected.q"], "lacks_for_edge": F["corrected.lacks"]}


def main():
    doc = build()
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    c = doc["corrections"][0]
    print(f"tier corrections: {len(doc['corrections'])} ({c['key']} {c['original_tier']} -> {c['corrected_tier']}, {len(c['figures'])} figures by key) -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
