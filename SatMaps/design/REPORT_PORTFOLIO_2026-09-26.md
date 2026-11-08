# Portfolio study and ablation — Pillar E §11.5 (2026-09-26)

Attribution-ID: attr-satmaps-portfolio-v2-20260926-001

**PORTFOLIO_SELECTION_RULE_COMPLETE** — the selection block is resolved; the exact industry/theme/correlation cap is still absent.

Base arm: **391** selected trades from **102,506** unique candidates and **11** effective family × regime policies (60 admitted research cells), 3,941 sessions (2010-06-24 → 2026-09-18), ₹2,000 risk per trade.

> P&L day is INFERRED: exit day = session + hold_days in the artifact's own session calendar. The artifact stores no exit date.

## Selection rule

one policy_matrix cell per family x regime; one family per session x symbol by cell ciLo; then RS63 descending, cell ciLo, stable symbol/family; realised R and exit order are never read during selection.

## Arms

| arm | trades | Sharpe | Sortino | max DD | p90 max DD | CAGR | MAR | underwater | turnover/session |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A_open_risk_only | 391 | +0.117 | +0.117 | +96.32% | +97.33% | -4.27% | -0.04 | 3840 | 0.10 |
| B_cap2_per_symbol | 391 | +0.117 | +0.117 | +96.32% | +97.33% | -4.27% | -0.04 | 3840 | 0.10 |
| C_cap_plus_regime_scaler | 274 | +0.118 | +0.115 | +54.23% | +56.85% | +0.74% | +0.01 | 3574 | 0.07 |

## §11.5 promotion rule

> §11.5: promote only if validation Sharpe improves AND p90 max drawdown does not rise

- **B_cap2_per_symbol**: does not meet the §11.5 rule
- **C_cap_plus_regime_scaler**: PROMOTE

## Limits

- The 60-session correlation rule (>= 0.7 names count as one bet) is NOT IMPLEMENTED: the trade artifact carries no return history. It is reported as absent rather than approximated - an approximate correlation would cap the wrong pairs silently.
- Arm B applies a per-SYMBOL cap as a stand-in for the per-industry cap. It can only bind harder than the spec's rule; it is not the spec's rule.
- The regime exposure scaler uses admitted/all-evaluated cells by regime from the hash-pinned edge sidecar; the 0.25 floor is applied explicitly.
- Risk-free rate is 0, so Sharpe here is a pure-excess figure and is not comparable to a published Sharpe.
- P&L is assigned to the exit session inferred from hold_days. A wrong calendar would reshape the drawdown, which is what the ablation measures.
