"""PE_TESTKIT round 5: markdown tables for PE_SPRINTS_S1_S5 generated from the run summaries (no hand-typed numbers).

Writes design/research/PE_SPRINTS_S1_S5_2026-11-01.md: one table per sprint (rows = setup x configuration x router state, phase rows
where n allows), the S5 table, and the count sanity block. The headline prose is written separately after reading these tables.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import sprints, sprintcore as S

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "design" / "research" / "PE_SPRINTS_S1_S5_2026-11-01.md"


def _f(x, nd=3):
    return "-" if x is None else f"{x:.{nd}f}"


def _ci(ci, nd=3):
    if not ci or ci[0] is None:
        return "-"
    return f"[{ci[0]:.{nd}f}, {ci[1]:.{nd}f}]"


def _cell(x):
    return "-" if x is None else f"{x:.3g}"


def sprint_table(summ: dict, sprint: str) -> list:
    lines = ["| setup | configuration | state | n | N_eff | lift R | lift 95% CI | net R | net R 95% CI | recent 12m net R (n) | FDR q | verdict |",
             "|---|---|---|---:|---:|---:|---|---:|---|---:|---:|---|"]
    for s in sorted(summ):
        for c in summ[s]["configs"]:
            if c["sprint"] != sprint:
                continue
            for r in c["rows"]:
                recent = "-" if r["recent_net_R_mean"] is None else f"{r['recent_net_R_mean']:.3f} ({r['recent_n']})"
                lines.append(f"| {s} | {c['cfg_name']} | {r['group']} | {r['n_lift']} | {_f(r['n_eff'], 1)} | {_f(r['lift_mean'])} | "
                             f"{_ci(r['lift_ci95'])} | {_f(r['net_R_mean'])} | {_ci(r['net_R_ci95'])} | {recent} | {_f(r['q_fdr'], 3)} | {r['verdict']} |")
    return lines


def s5_table(s5: dict) -> list:
    lines = ["| arm | trades taken | max drawdown % | longest losing streak | halving hits (3-loss) | mean size multiplier | ruin proxy (50% DD, 2,000 resamples) |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for arm, key, ruin in (("halving OFF (flat 2%)", "off", s5["ruin_proxy_off"]), ("halving ON", "on", s5["ruin_proxy_on"])):
        a = s5[key]
        lines.append(f"| {arm} | {a['trades_taken']} | {a['max_drawdown_pct']} | {a['longest_losing_streak']} | {a['halving_hits_3_loss']} | "
                     f"{_f(a['mean_size_multiplier'])} | {_f(ruin, 4)} |")
    return lines


def sanity_block(summ: dict) -> list:
    lines = ["| setup | signals (ungated) | candidates (BASELINE) | BASELINE events | trigger events | filled | trigger refused | event entry missing | events censored | controls drawn | controls filled | control entry missing | controls censored | events by year |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for s in sorted(summ):
        d = summ[s]
        base = next(c for c in d["configs"] if c["cfg_name"] == "BASELINE")
        diag = d["signal_diag"]
        yrs = ", ".join(f"{k}:{v}" for k, v in sorted(base["events_by_year"].items()))
        lines.append(f"| {s} | {diag.get('fired')} | {d['candidates']} | {base['events']} | {base['events_trigger']} | {base['events_filled']} | "
                     f"{base['trigger_unfillable_refused']} | {base['events_entry_missing']} | {base['events_censored']} | {base['controls_drawn']} | {base['controls_filled']} | {base['controls_entry_missing']} | {base['controls_censored']} | {yrs} |")
    return lines


def write(summ: dict, s5: dict, cands: list) -> Path:
    lines = ["# PE_SPRINTS S1-S5 (PE_TESTKIT round 5)", "",
             "Attribution-ID: attr-satmaps-pe-testkit-r5-20261101-002", "",
             "Window: signals and controls 2023-11-01..2026-10-30; indicators warm from 2022-08-01. Recent column = 2025-11-01..2026-10-30, "
             "labelled recent (not a holdout): the locked year 2025-11-01..2026-10-27 is spent (design/data/LOCKED_YEAR_LOG.jsonl).", "",
             "Headline column is lift vs same-state matched controls (same date, router state, phase, liquidity tier, ADR stop distance, "
             "exit version; controls enter at the open). Net R is second. Verdicts are PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN; "
             "PROVEN and REJECTED are never produced. FDR q is BH across all trials in design/data/polykit/trials.jsonl. "
             "A missing bar before exit censors the trade; no last-close liquidation is invented. Delisted and suspended outcomes can therefore be missing and results are not established as survivor-free.", ""]
    for sp, title in (("S1", "S1 exit versions vs legacy_be1r"), ("S2", "S2 reward floor 5R and pivot distance 1.5%"),
                      ("S3", "S3 two-state gate ON vs ungated"), ("S4", "S4 footprint presence and IPO depth veto"),
                      ("S5", "S5 halving sensitivity only (full survival layer unavailable)")):
        lines += [f"## {title}", ""]
        if sp == "S5":
            lines += [s5.get('note', 'Halving sensitivity only; full survival layer not tested.'), ""] + s5_table(s5) + [""]
        else:
            lines += sprint_table(summ, sp) + [""]
    lines += ["## Count sanity (BASELINE, real data)", ""] + sanity_block(summ) + [""]
    lines += ["## Forward-paper candidates", "", f"{len(cands)} PROMISING-IN-STATE triples written to design/data/pe_forward_candidates.json.", ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return OUT


def load_and_write() -> Path:
    d = json.loads(S.SUM_DIR.parent.joinpath("r5_sprints_summary.json").read_text(encoding="utf-8"))
    return write(d["summaries"], d["s5"], json.loads(
        (ROOT / "design" / "data" / "pe_forward_candidates.json").read_text(encoding="utf-8"))["candidates"])


__all__ = ["write", "load_and_write", "sprints"]
