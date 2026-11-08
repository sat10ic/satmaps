"""Markdown renderer for PA-DIALS results. Takes already-computed dicts only; computes no outcome and reads no data."""
from __future__ import annotations

FORBIDDEN = "PROVEN"


def _f(x, nd=3):
    return "n/a" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def funnel_table(counts):
    lines = ["| set | versions | 1 trades>=30 | 2 profitable | 3 Sharpe>=0.5 | 4 beats twins | 5 holds on B | candidate (both eras) |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name, c in counts.items():
        lines.append(f"| {name} | {c['total']} | {c['s1']} | {c['s2']} | {c['s3']} | {c['s4']} | {c['s5']} | {c['cand']} |")
    return "\n".join(lines)


def setup_table(judged):
    lines = ["| setup | versions | total R | era 1 R | era 2 R | Sharpe | works |", "|---|---:|---:|---:|---:|---:|---|"]
    for name, j in sorted(judged.items()):
        lines.append(f"| {name} | {j.get('versions', 0)} | {_f(j.get('total'))} | {_f(j.get('e1_total'))} | {_f(j.get('e2_total'))} | {_f(j.get('sharpe'))} | {'yes' if j.get('works') else 'no'} |")
    return "\n".join(lines)


def share_table(shares, title):
    lines = [f"**{title}**", "", "| value | versions | s1 | s2 | s3 | s4 | s5 | cand |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k, g in shares.items():
        lines.append(f"| {k} | {g['versions']} | {g['s1']} | {g['s2']} | {g['s3']} | {g['s4']} | {g['s5']} | {g['cand']} |")
    return "\n".join(lines)


def render(prereg_sha, funnel, judged, comparisons, notes, header="PA-DIALS results"):
    parts = [f"# {header}", "", f"Pre-registration sha256: `{prereg_sha}`", "", "## Funnel", "", funnel_table(funnel), ""]
    if judged:
        parts += ["## Setups judged as a whole", "", setup_table(judged), ""]
    for title, m in comparisons.items():
        if isinstance(m, dict) and m and all(isinstance(v, dict) and "versions" in v for v in m.values()):
            parts += [share_table(m, title), ""]
        else:
            parts += [f"**{title}**: {m}", ""]
    for n in notes:
        parts.append(f"- {n}")
    text = "\n".join(parts)
    assert FORBIDDEN not in text
    return text


# ---------------------------------------------------------------------------------------------- Phase B study report
def _dial_table(shares, dial):
    g = shares.get(dial) or {}
    lines = [f"| {dial} value | versions | 1 | 2 | 3 | 4 | 5 | cand |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k, x in g.items():
        lines.append(f"| {k} | {x['versions']} | {x['s1']} | {x['s2']} | {x['s3']} | {x['s4']} | {x['s5']} | {x['cand']} |")
    return "\n".join(lines)


def phase_b_report(meta, selection, funnel, setup_counts, judged, judged_common, shares, pairs, corr, cands, named, n_rows, n_kept):
    from .funnel import grade
    L = ["# PA-DIALS study: Phase B (discovery funnel)", "",
         "Exploratory research output; nothing here is a trading rule, and no result is claimed as proven. The sealed final window (2025-11-01 to 2026-10-27) was not read.", "",
         f"- Pre-registration sha256: `{meta['prereg_sha256']}`; versions file sha256 `{meta['versions_sha256']}` (re-checked against the prereg at run time).",
         f"- Universe: {meta['stocks']} liquid EQ stocks (ETFs / index funds excluded), universe A (gating) and universe B (replication) by symbol hash; discovery 2023-11-01 to 2025-10-31, eras split at 2024-11-01.",
         f"- Versions run: {n_rows}; kept with >= 40 universe-A signals: {n_kept}. Twin sets per test: {meta['n_sets']}.",
         f"- Candidate list sha256 `{selection['candidates_sha256']}` ({len(selection['candidates'])} candidates); working-setup list sha256 `{selection['working_setups_sha256']}` ({len(selection['working_setups'])} setups). Both hashes were written to phaseb/selection.json before this report.",
         "- Read every number as a result AFTER costs and, where a twin test exists, as EXCESS over matched random twins (twin sets are drawn only for versions that pass stages 1-3 and for the named versions; a version that fails an earlier stage has no twin number by design).", ""]
    L += ["## Funnel", "", funnel_table(funnel), "", "Stages: 1 >= 30 trades; 2 net profitable after costs; 3 Sharpe >= 0.5 (daily P&L, universe A); 4 beats matched random twins (< 5% of sets make as much); 5 Sharpe >= 0.3 on universe B. Candidate = 1-4 plus profitable in both eras and 5.", ""]
    L += ["## By setup", "", funnel_table(setup_counts), ""]
    L += ["## Setups judged as a whole (equal-weight average of the universe-A daily P&L of ALL the setup's kept versions)", "", setup_table(judged), "",
          "Same judgement restricted to the common-settings bucket:", "", setup_table(judged_common), "",
          f"Working setups (money in each era, Sharpe >= 0.5, positive overall): {', '.join(selection['working_setups']) or 'none'}.", ""]
    L += ["## Candidates (passed stages 1-5 and both eras)", ""]
    if cands:
        L += ["| id | setup | chart | A trades | A mean R | A Sharpe | twin p | excess R/trade vs twins | B Sharpe |", "|---|---|---|---:|---:|---:|---:|---:|---:|"]
        for r in cands[:60]:
            L.append(f"| {r['id']} | {r['d_setup']} | {r['d_tf']}/{r['d_trigger']} | {r['A_all_n']} | {_f(r['A_all_mean'])} | {_f(r['A_all_sharpe'], 2)} | {_f(r.get('twin_p'), 4)} | {_f(r.get('twin_excess_per_trade'))} | {_f(r['B_all_sharpe'], 2)} |")
        if len(cands) > 60:
            L.append(f"(first 60 of {len(cands)} by universe-A Sharpe)")
    else:
        L.append("None: no version passed every stage and both eras.")
    L += ["", "## Named versions (from our research)", "", "| name | kept | A trades | A mean R | A Sharpe | B Sharpe | twin p | excess R/trade vs twins | stage reached |", "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in sorted(named, key=lambda r: r.get("name") or ""):
        g = grade(r) if r.get("kept") else {}
        stage = "dropped (< 40 A signals)" if not r.get("kept") else ("cand" if g.get("cand") else next((s for s in ("s5", "s4", "s3", "s2", "s1") if g.get(s)), "none"))
        L.append(f"| {r.get('name')} | {r.get('kept')} | {r.get('A_all_n', '')} | {_f(r.get('A_all_mean'))} | {_f(r.get('A_all_sharpe'), 2)} | {_f(r.get('B_all_sharpe'), 2)} | {_f(r.get('twin_p'), 4)} | {_f(r.get('twin_excess_per_trade'))} | {stage} |")
    L += ["", "## Win rate vs profit", "", f"Correlation between win rate and mean net R across {corr['n']} graded versions: {_f(corr['corr'], 3)} (the source video reported 0.27).", ""]
    L += ["## The effect of each rule with everything else equal (matched pairs, universe-A mean net R per trade)", "", "| comparison | pairs | mean difference (second minus first) | share where the second is better |", "|---|---:|---:|---:|"]
    for k, p in pairs.items():
        L.append(f"| {k} | {p['pairs']} | {_f(p['mean_diff'])} | {_f(p['share_b_better'], 2)} |")
    L += ["", "## Share passing each stage, by dial and filter", ""]
    for d in shares:
        if shares[d]:
            L += [_dial_table(shares, d), ""]
    L += ["## Risks", "", "- Stage 4 twins exist only for stage-3 passers and the named versions. Costs: snipe_ledger.tier_costs is the whole cost; ETFs / index funds are out of the universe and the twin pool.",
          "- 43k versions were tested: expect a few stage-1-3 passes by chance. The twin stage, universe B, both eras and the sealed final window are the filters; a candidate here is a hypothesis for Phase C, nothing more.",
          "- Disclosed simplifications are listed in design/data/pa_dials/rulebook.md (pre-open risk band, locked-bar stops, twins enter at the open, censored tail, fund exclusion rule)."]
    text = "\n".join(L)
    assert FORBIDDEN not in text
    return text
