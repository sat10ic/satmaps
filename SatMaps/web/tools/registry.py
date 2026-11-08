"""Feature registry reader (EDGE_ENGINE_DESIGN section 7; build graph node W4c).

design/data/feature_registry.json lists every analytic the engine or the UI shows, with its evidence status:
    PROVEN     tested on pooled history, positive net result that holds out of sample
    PROMISING  positive so far, not confirmed
    UNPROVEN   tested pooled: about zero or negative (a conditional edge may still exist)
    UNTESTED   built, not yet through the test battery

THE RULE (section 7): only a PROVEN feature may produce ACT. Everything else may rank, display or warn, never trigger.
`can_act(feature_id)` is that rule in one place; snipes.py calls it before it writes status ACT. An id that is not in the registry,
or a registry file that cannot be read, is NOT proven (fail closed): status() answers 'UNREGISTERED' and can_act() answers False.

    python web/tools/registry.py --sync-w4c     add the W4c analytics (all UNTESTED) that the file does not hold yet; never edits existing ids
    python web/tools/registry.py --sync-w3      add the EGE_W3 structure / microstructure / flow detectors (all UNTESTED)
    python web/tools/registry.py --show ID
"""
from __future__ import annotations

import json
import os
import sys
from typing import Optional

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
PATH = os.path.join(SAT, 'design', 'data', 'feature_registry.json')
STATUSES = ('PROVEN', 'PROMISING', 'UNPROVEN', 'UNTESTED', 'REJECTED')
UNREGISTERED = 'UNREGISTERED'
ACT_STATUS = 'PROVEN'            # section 7: the only status that may produce ACT
UPDATED = '2026-10-26'

_CACHE: dict = {}                # path -> ((mtime_ns, size), {id: entry})
LAST_ERROR: Optional[str] = None


def load(path: Optional[str] = None) -> dict:
    """{feature id: entry}. {} (and LAST_ERROR set) when the file is missing or unreadable. Cached per file version."""
    global LAST_ERROR
    p = path or PATH
    try:
        st = os.stat(p)
        key = (st.st_mtime_ns, st.st_size)
        hit = _CACHE.get(p)
        if hit and hit[0] == key: return hit[1]
        doc = json.load(open(p, encoding='utf-8'))
        feats = doc.get('features') if isinstance(doc, dict) else None
        if not isinstance(feats, list): raise ValueError('no "features" list')
        out = {str(f['id']): f for f in feats if isinstance(f, dict) and f.get('id')}
        _CACHE[p] = (key, out); LAST_ERROR = None
        return out
    except (OSError, ValueError, KeyError, TypeError) as e:
        LAST_ERROR = f'{type(e).__name__}: {e}'
        return {}


def entry(feature_id: str, path: Optional[str] = None) -> Optional[dict]:
    return load(path).get(feature_id)


def status(feature_id: str, path: Optional[str] = None) -> str:
    """The registry status of a feature, or 'UNREGISTERED' (not in the file, or the file is unreadable)."""
    e = entry(feature_id, path)
    s = str((e or {}).get('status') or '').upper()
    return s if s in STATUSES else UNREGISTERED


def _ledger_blocks(ledger_summary: dict, e: dict, cell: Optional[str], lane: Optional[str]) -> list:
    """The ledger-summary blocks that must ALL show a non-negative all-time mean net R. The original byState[entry state or STRIKE] block is always
    first: a lane / cell lookup can only ADD a requirement, it never replaces the old one, so passing a cell or lane can never flip False -> True.
    A cell or lane missing from the summary has no evidence (empty block -> fails); a cell never borrows its lane's evidence."""
    blocks = [ledger_summary.get('byState', {}).get(e.get('state') or 'STRIKE', {})]
    if cell: blocks.append((ledger_summary.get('byCell') or {}).get(cell) or {})
    elif lane: blocks.append((ledger_summary.get('byLane') or {}).get(lane) or {})
    return blocks


def can_promote(feature_or_entry, path: Optional[str] = None, ledger_summary: Optional[dict] = None,
                cell: Optional[str] = None, lane: Optional[str] = None) -> bool:
    """Check machine evidence requirements:
    - n >= 300
    - ciLow > 0 (lower bound of 95% CI on mean net R)
    - last12mMeanR >= 0 (from entry and verified against live ledger summary)
    - source path that exists on disk and whose file contains the numbers
    """
    e = feature_or_entry if isinstance(feature_or_entry, dict) else entry(str(feature_or_entry), path)
    if not isinstance(e, dict):
        return False
    # 1. n >= 300
    n = e.get('n')
    if not (isinstance(n, (int, float)) and not isinstance(n, bool) and n >= 300):
        return False
    # 2. ciLow > 0
    ci_low = e.get('ciLow')
    if ci_low is None and isinstance(e.get('ci95'), (list, tuple)) and len(e['ci95']) >= 1:
        ci_low = e['ci95'][0]
    if ci_low is None and isinstance(e.get('ci'), (list, tuple)) and len(e['ci']) >= 1:
        ci_low = e['ci'][0]
    if not (isinstance(ci_low, (int, float)) and not isinstance(ci_low, bool) and ci_low > 0):
        return False
    # 3. last12mMeanR >= 0
    l12m = e.get('last12mMeanR')
    if l12m is not None:
        if not (isinstance(l12m, (int, float)) and not isinstance(l12m, bool) and l12m >= 0):
            return False
    else:
        if isinstance(ledger_summary, dict):
            for st_data in _ledger_blocks(ledger_summary, e, cell, lane):
                mean_r = st_data.get('all', {}).get('meanR')
                if mean_r is None or mean_r < 0:
                    return False
        else:
            return False

    # 4. source path exists on disk and file contains the numbers
    src_val = e.get('source')
    if not src_val or not isinstance(src_val, str):
        return False
    paths = [p.strip() for p in src_val.replace(';', ',').split(',') if p.strip()]
    found_valid_source = False
    for sp in paths:
        candidates = [sp, os.path.join(SAT, sp), os.path.join(os.path.dirname(SAT), sp)]
        for cand in candidates:
            if os.path.isfile(cand):
                try:
                    with open(cand, encoding='utf-8', errors='ignore') as sfh:
                        content = sfh.read()
                    n_val = int(n) if isinstance(n, int) or (isinstance(n, float) and n.is_integer()) else n
                    n_str = str(n_val)
                    n_commas = f"{n_val:,}" if isinstance(n_val, int) else ""
                    if n_str in content or (n_commas and n_commas in content):
                        found_valid_source = True
                        break
                except Exception:
                    pass
        if found_valid_source:
            break
    if not found_valid_source:
        return False

    return True


def can_act(feature_id: str, path: Optional[str] = None, ledger_summary: Optional[dict] = None,
            cell: Optional[str] = None, lane: Optional[str] = None) -> bool:
    """Section 7 + Wave 5: only PROVEN may produce ACT, and machine fields must be satisfied."""
    e = entry(feature_id, path)
    if not e or status(feature_id, path) != ACT_STATUS:
        return False
    return can_promote(e, path=path, ledger_summary=ledger_summary, cell=cell, lane=lane)


def evidence(feature_id: str, path: Optional[str] = None) -> dict:
    """Compact evidence block to attach to a candidate or catalyst: feature, status, role and the registry's own evidence line."""
    e = entry(feature_id, path) or {}
    out = dict(feature=feature_id, status=status(feature_id, path), role=e.get('role'), evidence=e.get('evidence'))
    for k in ('n', 'meanR', 'period', 'caveat'):
        if e.get(k) is not None: out[k] = e[k]
    return out


# ---------------------------------------------------------------- W4c entries (every new analytic is UNTESTED, display only)
def _f(fid, name, evidence_, source, role='display'):
    return dict(id=fid, name=name, status='UNTESTED', role=role, evidence=evidence_, source=source)


W4C_FEATURES = [
    _f('rs_fp', 'RS earned on accumulation days (RS_fp)', 'Share of 63-day excess return earned on ACCUMULATION / HEAVY_DELIVERY_UP / ABSORPTION days. Cut-offs are provisional. Tests T01-T10 pending.', 'web/tools/rs_quality.py'),
    _f('rs_cons', 'RS consistency (weeks ahead of the market, of the last 13)', 'Share of 13 five-session blocks with positive excess. Provisional. Tests pending.', 'web/tools/rs_quality.py'),
    _f('rs_stretch_pct', 'Stretch percentile vs own 250 days', '(Close - EMA21) / ADR ranked against the stock\'s own last 250 sessions. Top 20% counts as stretched (provisional). Tests pending.', 'web/tools/rs_quality.py'),
    _f('rs_capture', 'Up / down capture (beta plus, beta minus)', 'Mean stock return over mean market return on up days and on down days, 120 sessions. Provisional. Tests pending.', 'web/tools/rs_quality.py'),
    _f('rs_state', 'RS state (fresh-earned, spent, borrowed, laggard)', 'Rule-based label from RS63, RS_fp, stretch, capture and the last 5 footprint classes. All cut-offs provisional. Tests pending.', 'web/tools/rs_quality.py'),
    _f('avwap_pivot_52w', 'Anchored VWAP from the 52-week high / low pivot', 'Exact: sum of AVG_PRICE x quantity over quantity from the pivot day. Not yet tested as support or resistance.', 'web/tools/footprint_build.py'),
    _f('in_play_score', 'Stocks-in-play score', 'Catalyst weight x footprint multiplier x liquidity x regime multiplier. All weights provisional. Tests pending; never produces ACT.', 'web/tools/in_play.py'),
    _f('catalyst_results_after', 'Catalyst: results filed after the close', 'Results filed after the close (or on a holiday) are day-1 news for the next session. Weight provisional.', 'web/tools/in_play.py'),
    _f('catalyst_institution_buy', 'Catalyst: bulk / block buy by a fund, insurer or foreign investor', 'Net buy of at least one named institution class in the day\'s bulk and block deals. Weight provisional.', 'web/tools/in_play.py'),
    _f('catalyst_insider_buy', 'Catalyst: promoter / insider open-market buy or pledge release', 'SEBI PIT disclosures filed in the last 2 sessions. Weight and materiality floor provisional.', 'web/tools/in_play.py'),
    _f('catalyst_order_win', 'Catalyst: order win, capacity addition or production start', 'NSE announcement categories. Weight provisional.', 'web/tools/in_play.py'),
    _f('catalyst_fno_long_buildup', 'Catalyst: futures open interest spike with a price rise', 'Futures OI change z-score against the stock\'s own last 60 sessions, with a rising price. Weight provisional.', 'web/tools/in_play.py'),
    _f('catalyst_cluster_accum', 'Catalyst: member of an emerging cluster with its own accumulation day', 'Stand-in for the theme SILENT_SURGE member until theme lifecycle exists. Weight provisional.', 'web/tools/in_play.py'),
    _f('catalyst_52wh_accum', 'Catalyst: new 52-week high on an accumulation day', 'Adjusted high above the prior 250-session high, footprint class ACCUMULATION or HEAVY_DELIVERY_UP. Weight provisional.', 'web/tools/in_play.py'),
    _f('event_ahead_results', 'Event ahead: results board meeting in the next 1 to 3 sessions', 'Flag only. Not in play until the results are filed.', 'web/tools/in_play.py'),
    _f('edge_stats', 'Edge statistics from the snipe ledger', 'Win %, average win and loss, expectancy, max drawdown in R, longest losing streak and worst 20-trade window per regime and per year. Descriptive; no claim.', 'web/tools/edge_stats.py'),
]


# ---------------------------------------------------------------- Wave 4 Quant Features (all UNTESTED, display only)
W4_QUANT_FEATURES = [
    _f('sas10', '10-session Silent Accumulation Score (SAS10)', 'Count of 4 institutional footprint gates met: ticket size, delivery spread, closing lift, and pocket pivot / dry-up. Tests pending.', 'web/tools/footprint.py; web/tools/features.py'),
    _f('clenow_slope_r2', 'Clenow momentum (Slope x R2)', 'Annualized OLS slope of ln(adjusted close) over 63 sessions multiplied by R-squared. Rewards smooth compounders. Tests pending.', 'web/tools/features.py'),
    _f('fip63', 'Frog-in-the-Pan score (FIP63)', 'Gray & Vogel information discreteness over 63 sessions: sign(ret63) * (down days - up days) / valid days. Tests pending.', 'web/tools/features.py'),
    _f('smooth_up_share', 'Smooth up days share (63d)', 'Share of positive-return days over the last 63 sessions (up days / valid days). Steady accumulation measure. Tests pending.', 'web/tools/features.py'),
    _f('top3_concentration', 'Top-3 daily return concentration', 'Sum of top 3 daily returns divided by 63-session cumulative return when ret63 > 0. Lottery risk measure. Tests pending.', 'web/tools/features.py'),
    _f('max20_adr', 'MAX20 / ADR lottery spike metric', 'Maximum single-day return over prior 20 sessions divided by ADR percent. Lottery spike penalty. Tests pending.', 'web/tools/features.py'),
    _f('ivol20', 'Idiosyncratic volatility (IVOL20)', 'Standard deviation of residuals from OLS regression of stock return on market return over 20 sessions. Tests pending.', 'web/tools/features.py'),
    _f('connors_rsi2', 'Connors 2-period RSI', 'Larry Connors 2-period Wilder smoothed RSI on adjusted close (0 to 100). Extreme low (< 10) flags stretch. Tests pending.', 'web/tools/features.py'),
    _f('consec_down', 'Consecutive down closes', 'Count of consecutive down closes ending today (capped at 10). Mean-reversion stretch indicator. Tests pending.', 'web/tools/features.py'),
    _f('bandy_limit_price', 'Bandy mean-reversion limit price', 'Bandy absorption limit buy price: today close minus 0.80 times ADR20 in rupees. Tests pending.', 'web/tools/features.py'),
    _f('stock_er15', 'Stock Kaufman Efficiency Ratio (ER15)', 'Perry Kaufman 15-session Efficiency Ratio for individual stock: net price change over sum of absolute daily changes. Tests pending.', 'web/tools/features.py'),
    _f('market_er15', 'Market Kaufman Efficiency Ratio (ER15)', 'Perry Kaufman 15-session Efficiency Ratio for the market index: net index change over sum of absolute daily index changes. Tests pending.', 'web/tools/regime.py'),
    _f('fo_arb_discount', 'F&O cash-futures arbitrage discount', 'Discounts delivery value z-score when futures basis > +0.6% and OI spikes during expiry week. Tests pending.', 'web/tools/footprint.py'),
    _f('theme_ls_breadth', 'Theme afternoon VWAP lift breadth', 'Share of liquid theme members with DCR >= 0.65, late strength >= +0.15 ADR, and delivery z >= +0.5. Tests pending.', 'web/tools/theme_tells.py'),
    _f('basket_ignition', 'Theme basket ignition signal', 'Theme ignition flag: theme_ls_breadth >= 0.50 indicating institutional multi-member basket execution. Tests pending.', 'web/tools/theme_tells.py'),
    _f('leader_fired_peers_coiled', 'Leader fired peers coiled handshake', 'Leader-to-laggard coiled handshake: #1 liquid leader breaks out while >= 2 liquid peers remain coiled. Tests pending.', 'web/tools/theme_tells.py'),
    _f('top_movers_audit', 'Daily top movers audit', 'Audits top percentage movers against liquidity/operator filters, joins catalysts, and checks T-1 catch. Tests pending.', 'web/tools/top_movers_audit.py'),
]


# ---------------------------------------------------------------- RB_LANES / copilot gate ids (UNTESTED: they hold the gate closed, never produce ACT)
# `ep` is already in the file (UNPROVEN) and register() never edits an existing id, so it is not listed here.
LANE_GATE_FEATURES = [
    _f('f17_leader_n10', 'Lane F17_LEADER_N10 (theme leader catch-up)', 'Lane feature id for the F17 leader lane (shadow only). The round-2 audit found its historical study invalid (design/AUDIT_OTHER_SESSION_ROUND2_2026-11-01.md). Never ACT until PROVEN with machine checks.', 'web/tools/lanes.py'),
    _f('f11_insider', 'Lane F11_INSIDER (insider open-market buys)', 'Lane feature id for the F11 insider lane (shadow only). Not through the test battery. Never ACT until PROVEN with machine checks.', 'web/tools/lanes.py'),
    _f('f12_deals', 'Lane F12_DEALS (bulk / block deal follow-through)', 'Lane feature id for the F12 deals lane (shadow only). Not through the test battery. Never ACT until PROVEN with machine checks.', 'web/tools/lanes.py'),
    _f('washout', 'Lane WASHOUT (capitulation snapback)', 'Lane feature id for the washout lane (shadow only). Not through the test battery. Never ACT until PROVEN with machine checks.', 'web/tools/lanes.py'),
    _f('lp_reclaim_add_back', 'Copilot ADD_BACK / RE_ENTER on a LEADER_PULLBACK reclaim', 'Gate id for the copilot add-back of a trimmed LEADER_PULLBACK position on a reclaim. Not tested. Until PROVEN the copilot holds and does not re-enter.', 'web/tools/copilot.py'),
    _f('flush_stop_exemption', 'Flush stop exemption (copilot)', 'The copilot may hold through a broken trading stop only inside a FLUSH regime, for a BETA_FLUSH or RETAIL_SHAKEOUT decline, within the time box. Not tested. Until PROVEN with machine checks a broken stop is an EXIT; the exemption is note text only.', 'web/tools/copilot.py'),
    _f('pre_results_two_way', 'APOLLO pre-results rule (hold through a noise decline into results)', 'NOT PROVEN. Advisory text only in the copilot: no action or size change, and a stop hit is always an exit. Round-2 audit found no valid evidence. UNTESTED.', 'web/tools/copilot.py'),
]


# ---------------------------------------------------------------- EGE_W3 structure / microstructure / flow detectors (all UNTESTED, display only)
W3_STRUCTURE_FEATURES = [
    _f('struct_flag', 'Bull flag', 'A strong pole (3+ ADR in at most 8 sessions on above-normal delivery) followed by a 3-12 session flag at most half as deep as the pole on quiet volume. Trigger: above the flag high.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_pennant', 'Pennant', 'The same pole followed by 5-12 sessions of lower highs and higher lows whose span shrinks by 40% or more.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_cup_handle', 'Cup with handle', 'A 30-150 session cup 12-35% deep, then a 5-15 session handle whose low sits in the upper third of the cup on handle volume no heavier than normal. Trigger: above the rim. v2 (default, 2026-11-01): spec gates only, VDU <= 1.00; U-shape, rim-80 and handle-high are flags. v1: those three were filters and VDU <= 0.65.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_inside_cluster', 'Inside-day cluster with NR7', 'Two inside days in a row (or three of the last five) with today the narrowest range of seven.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_ma50_pullback', 'Pullback to a rising 50 EMA (determination zone)', 'Pullback to a rising 50 EMA in its determination zone (slope 0.08 ADR/day or more, at most one cross in 20 sessions), weekly trend up, close within 2 ADR above the EMA50 after a 3 ADR pullback, pullback volume at most 0.9 of normal, reclaim candle closing in its top 60%. v2 (default, 2026-11-01). v1: within 0.5 ADR, VDU 0.65, reclaim DCR 0.60.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_three_weeks_tight', 'Three weeks tight', 'Three weekly closes within 1.5% of each other.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_gap_go_eod', 'Gap-and-go (end-of-day read)', 'Opened half an ADR or more above the prior high, never filled the gap, closed in the top 30% of the range on volume 2 z-scores above normal.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_breakout_confirmed', 'Breakout confirmed (BO100 confirmation bar)', 'BO100: skip the breakout bar; fire on the first confirmation bar 1-3 sessions later (hammer, engulfing after a narrow day, held gap-up, first bounce off a rising 10/20/50 EMA) that holds the breakout level.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_ma_reclaim_after_failed_bo', 'MA reclaim after a failed breakout (BO100 A6)', 'BO100 A6: a breakout bar failed (closed back under the breakout level or the 20 EMA) and today is the first close back above both, inside 3 sessions of the breakout bar.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_bos', 'Break of structure (BOS)', 'Break of structure: first close above the last confirmed swing high while highs and lows were both rising (a breakout; harmful in chop).' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_choch', 'Change of character (CHoCH)', 'Change of character: first close above the last LOWER high after lower highs and lower lows - the trend may be turning (the one new hypothesis).' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_choch_down', 'Bearish CHoCH (long structure exit)', 'Bearish character change: first close under the last confirmed swing low during an uptrend - a long position structure exit.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_order_block', 'Order block, first touch', 'Last down candle before a 2+ ADR impulse that broke structure; fires on the FIRST return into the candle zone (touched 3+ times = depleted support, no fire).' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_fvg', 'Fair-value gap, first touch', 'Bullish fair-value gap of 0.3+ ADR; fires on the first return into the gap that holds above its bottom.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_ema50_break_retest', 'EMA50 break-and-retest trend shift', 'Three-step trend shift: a displacement bar closing above the daily 50 EMA from below with at least half its body above it on delivery z 0.5+, the EMA stops falling (flat allowed), then the FIRST retest from above within 0.8 ADR of the EMA50 on volume at most 0.8 of normal, 2-8 sessions later. v2 (default, 2026-11-01). v1: bend >= 0, retest within 0.4 ADR, DCR 0.60, VDU 0.65, body 75%, delivery z 1.0.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_ema50_overhead_ceiling', 'EMA50 overhead ceiling (washout take-profit)', 'After a washout, the untapped flat/falling daily 50 EMA overhead is the take-profit ceiling for the bounce.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_ema50_extension_veto', 'EMA50 extension veto (> 3.5 ADR)', 'Close more than 3.5 ADR above the daily 50 EMA: do not chase a breakout from here.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_volume_profile', 'Estimated volume profile (POC / value area)', 'ESTIMATED 60-session volume profile (point of control, value area): fires when price is accepted above the value area after sitting inside it, or pulls back to the point of control in an uptrend.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_t1_late_lift_deliv', 'T1 late lift on delivery', 'T1: close 1+ ADR above the day VWAP on delivery z 1+ and a close in the top 30% - the last half hour lifted price. Not available for F&O stocks after 3 Aug 2026.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_t1b_nav_fix_post_rms_sweep', 'T1b NAV-fix window lift then sweep', 'T1b: close 0.35+ ADR over the day VWAP and the last print 0.15+ ADR over the close (NAV-fixing window lift, then a sweep after MIS square-off). Cash-only stocks.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_t2_washout_absorb', 'T2 washout absorbed', 'T2: a down day in a washout on heavy delivery (z 1.5+) and big tickets (z 1.2+) that closed above the day VWAP - selling absorbed.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_t3_coil_tickets', 'T3 coil with big tickets', 'T3: narrow-range or inside day inside a 2.0 ADR three-day span with ticket z 1.2+ and delivery z 1.5+, and a move under half an ADR. v2 (default, 2026-11-01). v1: span 1.1 ADR, ticket z 1.5.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_t3_kyle_inverse', 'T3 Kyle-inverse absorption', 'T3 (Kyle inverse): delivery z 1.5+, tickets z 1.2+, range 0.45 ADR or less, sitting on a rising 21 or 50 EMA - volume absorbed with almost no price impact.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_t4_deal_day', 'T4 institutional deal day', "T4: mutual funds, insurers or FPIs net bought in today's bulk/block deals and the close is at or above the deal VWAP in the top 40% of the range." + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_t5_short_cover', 'T5b short cover (F&O)', 'T5b (F&O): up 1+ ADR while futures open interest fell 1.5+ z, basis compressed, after a week of above-normal cash delivery; not banned.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_t5a_short_build', 'T5a short build into delivery (F&O)', 'T5a (F&O, measure only): futures open interest jumped 1.5+ z with the basis compressing against its own history and cash delivery z 1+.' + ' UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_mtf_ladder', 'MTF 5x ladder (weekly / daily legs)', 'MTF 5x ladder: weekly close above a rising 20 EMA and daily close above a rising 50 EMA. The 75-minute and 15-minute legs are not evaluated (no intraday bars yet). UNTESTED: pre-registered, never backtested; display only.', 'web/tools/structure.py'),
    _f('struct_ema50_zone', 'EMA50 determination zone (slope in ADR, crosses in 20 sessions)', 'TREND when (EMA50[t]-EMA50[t-10])/(10 ADR) >= 0.08 and at most one close across the EMA50 in 20 sessions; CHOP when the slope is under 0.05 ADR or there are 2+ crosses. State, not a signal. UNTESTED: display only.', 'web/tools/structure.py'),
    _f('stretch_ema10_adr', 'Bandy stretch (close minus EMA10, in ADR)', '(Adjusted close - EMA10) / ADR in rupees: how far below its 10-day average a washout closed, in typical-day units. UNTESTED: display only.', 'web/tools/features.py'),
    _f('flow_fund_footprint', 'Disclosed fund adds', "DISCLOSED fund adds: quarterly change in mutual-fund + insurer + FPI holding as % of the free float (cross-sectional z), plus the last 20 sessions of net bulk/block buying by those classes as a multiple of the stock's median daily traded value, plus how long delivery has been above normal (INFERRED, own z over 10 sessions). AMC scheme-adder counts are not available yet (no AMC feed). UNTESTED: not a validated edge.", 'web/tools/flow.py'),
    _f('flow_promoter_conviction', 'Promoter open-market buys', 'DISCLOSED promoter open-market buys: promoter market purchases in SEBI PIT filings and open-market SAST acquisitions (the larger of the two - the same trade can sit in both) minus any rise in pledged shares, over 60 sessions, as a multiple of median daily traded value. ESOP, gifts, inter-se transfers and preferential offers are not purchases. UNTESTED: not a validated edge.', 'web/tools/flow.py'),
    _f('flow_fpi_rotation', 'FPI sector rotation (NSDL)', 'DISCLOSED FPI sector rotation from the NSDL FPI holding feed. NOT COMPUTED: the feed is absent, so the score is None with the reason. UNTESTED: not a validated edge.', 'web/tools/flow.py'),
    _f('flow_slb_squeeze', 'SLB squeeze (long side)', 'INFERRED SLB squeeze: fee percent at or above the 90th pct, lending OI rising, at a 20-session high. NOT COMPUTED: the SLB feed is absent, so the score is None with the reason. UNTESTED: not a validated edge.', 'web/tools/flow.py'),
    _f('flow_short_covering', 'Short covering (F&O)', "INFERRED short covering (F&O): the T5b tell today (up 1+ ADR while futures open interest fell) AND a short-sale quantity spike (z >= 2 against the stock's own 60 sessions) in one of the prior 5 sessions. UNTESTED: not a validated edge.", 'web/tools/flow.py'),
]


def register(entries: list, path: Optional[str] = None) -> list:
    """Append the entries whose id is not in the file yet (never edits or reorders an existing one). Atomic write. Returns the ids added."""
    p = path or PATH
    doc = json.load(open(p, encoding='utf-8'))
    have = {f.get('id') for f in doc.get('features', [])}
    new = [dict(e) for e in entries if e['id'] not in have]
    if not new: return []
    doc['features'] = list(doc.get('features', [])) + new
    doc['updated'] = UPDATED
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, p)
    _CACHE.pop(p, None)
    return [e['id'] for e in new]


PE_FOOTPRINT_FEATURES = [   # PE_FOOTPRINT (2026-11-01): all UNTESTED; cut-offs PROVISIONAL (footprint.py / stage.py module docstrings)
    _f('struct_pe_hv1', 'HV1: volume above the 250-session max', "Split-adjusted volume above the highest prior 250-session volume (doc s3, R23). Tests pending.", 'web/tools/footprint.py:hv1_at'),
    _f('struct_pe_hve', 'HVE: volume above the all-time max', 'Raw volume above every raw bhav-store volume before today; None across a corporate action in the window. Tests pending.', 'web/tools/footprint.py:hve_at'),
    _f('struct_pe_hvipo', 'HVIPO: volume above the listing-week max', 'Raw volume above the first five sessions after listing, once that week has closed. Tests pending.', 'web/tools/footprint.py:hvipo_at'),
    _f('struct_pe_volstep50', '50-day volume step-up (R14)', 'SMA50 of volume today over SMA50 sixty sessions ago, at 1.5 or more. Tests pending.', 'web/tools/footprint.py:volstep50_at'),
    _f('struct_pe_accdist', 'Accumulation day today (20-session delta in output)', 'Volume above its 30-session SMA, up close, delivery 50 % or more, DCR above 0.5. Output carries the net delta over 20 sessions. Tests pending.', 'web/tools/footprint.py:accdist_at'),
    _f('struct_pe_vdu_red', 'DOC VARIANT: red-candle VDU inside a base (Chhirag manual contradicts the colour trigger)', 'Down-day volume over 10 sessions under 0.75 x SMA20, inside a 20-session range of 20 %, ATR10/ATR50 at or under 0.65. Tests pending.', 'web/tools/footprint.py:vdu_red_at'),
    _f('struct_pe_absorb', 'Institutional absorption (delivery, tickets, DCR, VWAP)', 'Delivery z 2+, delivery 50 % or more, ticket z 1.5+, DCR 0.70+, close above AVG_PRICE; F&O auction close keyed auction_close; small caps need a clean bulk / block check. Tests pending.', 'web/tools/footprint.py:absorb_at'),
    _f('struct_pe_spike_day', 'Delivery spike day (never an entry)', 'Delivery z 2+ and delivery 50 % or more. Shown as a warning only; the entry is the next session. Tests pending.', 'web/tools/footprint.py:spike_state_at'),
    _f('struct_pe_spike_confirm', 'Day-2 confirmation after a delivery spike', 'The session after a spike closes above the spike-day high. Intraday abort rule not built. Tests pending.', 'web/tools/footprint.py:spike_state_at'),
    _f('struct_pe_iw_friday', 'Inside-week Friday on low volume (s8.3 row 6)', 'Friday close inside the prior week on volume under 0.7 x the 5-session mean. Tests pending.', 'web/tools/footprint.py:inside_week_friday_at'),
    _f('struct_stage_stage2', 'Stage-2 alignment', 'Weekly close above a rising 30-week SMA, daily EMA50 above EMA200, within 15 % of the 52-week high, after a Stage-1 base. Tests pending.', 'web/tools/stage.py:stage2_at'),
    _f('struct_stage_base', 'Fresh Stage-2 base (1 or 2)', 'Stage-2 alignment with base 1 or 2 since ignition (weight 1.25); base 4 and later vetoed. Tests pending.', 'web/tools/stage.py:stage_base_at'),
    _f('struct_stage_ma50_touch', 'First 50-SMA touch after a breakout', 'First touch of the daily 50-SMA after the last 20-session closing-high breakout; later touches decay. Tests pending.', 'web/tools/stage.py:ma50_touch_at'),
    _f('struct_stage_beach_ball', 'Beach ball under water', 'Beats NIFTY 500 on 60 % of its down sessions, holds its 21 EMA on index-undercut days, index drawdown 10 % or more. Tests pending.', 'web/tools/stage.py:beach_ball_at'),
    _f('struct_stage_rs_high', 'RS new high before price', 'RS line (stock / NIFTY 500) at a 126-session high while price is under its 40-session pivot. Tests pending.', 'web/tools/stage.py:rs_high_at'),
    _f('struct_pe_absorb_doc', 'Institutional absorption on the doc 20-session z', 'Doc thresholds (Deliv_Z 2+, DELIV_PER 50+, Ticket_Z 1.5+, DCR 0.70+, close above AVG_PRICE) on the 20-session quantity z-scores. Tests pending.', 'web/tools/footprint.py:absorb_doc_at'),
    _f('struct_pe_vdu_chhirag', 'Chhirag VDU (manual definition)', 'Five tight sessions, volume dried up against the 50-session median, closes in the upper half, no heavy poor-close bar in 10 sessions. Colour not an input (CK-055 / CK-083 / CK-085 / CK-087). Tests pending.', 'web/tools/footprint.py:vdu_chhirag_at'),
    _f('struct_pe_volstep50_pct', 'Volume step-up in the top 10 % of the universe', 'Raw step-up ratio 1.5 or more AND cross-sectional percentile >= 90 among the liquid universe that session (strict ranking). Tests pending.', 'web/tools/footprint.py:volstep_pct + structure build pass'),

]


W3_STRUCTURE_FEATURES = W3_STRUCTURE_FEATURES + PE_FOOTPRINT_FEATURES   # every structure detector needs an entry here (test_structure); PE ids are add-only via --sync-pe


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description='Feature registry')
    ap.add_argument('--sync-pe', action='store_true')
    ap.add_argument('--sync-w4c', action='store_true')
    ap.add_argument('--sync-w4', action='store_true')
    ap.add_argument('--sync-w3', action='store_true')
    ap.add_argument('--sync-lanes', action='store_true')
    ap.add_argument('--show')
    ap.add_argument('--path', default=None)
    a = ap.parse_args(argv)
    if a.sync_pe:
        added = register(PE_FOOTPRINT_FEATURES, a.path)
        print(json.dumps(dict(added=added, total=len(load(a.path)))))
        return 0
    if a.sync_lanes:
        added = register(LANE_GATE_FEATURES, a.path)
        print(json.dumps(dict(added=added, total=len(load(a.path)))))
        return 0
    if a.sync_w4c:
        added = register(W4C_FEATURES, a.path)
        print(json.dumps(dict(added=added, total=len(load(a.path)))))
        return 0
    if a.sync_w4:
        added = register(W4_QUANT_FEATURES, a.path)
        print(json.dumps(dict(added=added, total=len(load(a.path)))))
        return 0
    if a.sync_w3:
        added = register(W3_STRUCTURE_FEATURES, a.path)
        print(json.dumps(dict(added=added, total=len(load(a.path)))))
        return 0
    if a.show:
        print(json.dumps(evidence(a.show, a.path), indent=1)); return 0
    ap.error('give --sync-w4c, --sync-w4, --sync-w3, --sync-lanes or --show ID')


if __name__ == '__main__':
    sys.exit(main())
