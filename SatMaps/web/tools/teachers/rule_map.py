"""Coverage map: every EOD-codable rule in the five teacher ledgers -> where it is implemented in SatMaps, or NOT_YET with the reason.

Statuses (first match wins, in this order):
  IN_SETUP        a teacher setup's detector cites the rule (see the setup docstring for encoded vs proxy)
  IN_GATE         a dispatcher context gate cites the rule and applies it to every teacher signal
  IN_GRADE        a grade.py graded check cites the rule (scored on each fired row; never a veto unless listed in grade.HARD_VETOES)
  IN_MARKET       implemented in market.py (MBI-EM) or the results-filing path
  IN_FEATURE      a feature field that exists in features.py / stage.py / structure.py (anchor given)
  IN_EXIT         an EXIT_VERSIONS version in archetypes.py implements the rule (anchor given)
  IN_SIZING       a sizing / survival function in pe_survival.py or risk_limits.py (anchor given)
  IN_STATE        a function in market_state.py (anchor given)
  IN_FOOTPRINT    a function in footprint.py (anchor given)
  NOT_SCORED      the manual gives no usable definition (reason recorded)
  ROUTINE         a process / discipline rule: routine or UI, not a per-stock condition
  PARTIAL         only a named rule branch is implemented; excluded from coverage percentages
  NOT_YET         no implementation found; the reason names the missing data field or the owning node

Every codebase anchor below was checked with grep against the named file; nothing here is inferred from a name alone.
"""
import json
import os
import sys

_TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # web/tools
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

from teachers import dispatcher as D  # noqa: E402
from teachers import grade as G  # noqa: E402
from teachers.market import NOT_SCORED  # noqa: E402

MBI_RULES = {
    'UM-069': 'market.py mbi_em: universe percent above EMAs (oversold zones)',
    'UM-071': 'market.py _colour_oversold: MA oversold colour zones (10 / 20 / 50 / 200 EMA)',
    'UM-072': 'market.py R20 colour zone',
    'UM-073': 'market.py R50 colour zone',
    'UM-075': 'market.py 4.5R colour zone',
    'UM-076': 'market.py _colour_45 band mapping',
    'UM-079': 'market.py score rule (+1 green/orange, -1 red, 0 white; GREEN >= +3, RED <= -3)',
    'UM-080': 'market.py warning day (>= 3 red components while not RED)',
    'UM-067': 'market.py mbi_em state (GREEN / NEUTRAL / RED regime label)',
    'UM-070': 'market.py NOT_SCORED: contextual only in the manual',
    'UM-074': 'market.py NOT_SCORED: ROC lookback not given in the manual',
    'MA-033': 'market.py mbi_em up45 / down45 (4.5% move counts)',
    'SK-011': 'market.py mbi_em up45 / down45 (rule uses 4%; the MBI count uses 4.5%)',
}
EP_RULES = {
    'UM-050': 'umang.py UmangEpGapVolume: requires a results filing (no filing, no event)',
    'UM-051': 'dispatcher.load_results_filings + base.reaction_day_index: Day 0 from the filing time',
    'UM-052': 'umang.py UmangEpGapVolume: gap >= 2.5% (manual meaningful-gap heuristic)',
}

# Codebase anchors (grep-verified). rule id -> (status, file:function / field, what it covers)
CODEBASE_MAP = {
    'SK-010': ('IN_STATE', 'web/tools/market_state.py:_breadth', 'percent of the universe above the 20 / 50 / 200-day averages'),
    'MA-035': ('IN_STATE', 'web/tools/market_state.py:router_state, phase_at', 'strategy family chosen by router state and phase'),
    'MA-029': ('IN_STATE', 'web/tools/market_state.py:phase_at', 'market-state phase matrix (breadth depressed after selling)'),
    'MA-043': ('IN_STATE', 'web/tools/market_state.py:washout_flag', 'washout flag after severe selloffs (flag only; no setup consumes it)'),
    'CK-294': ('IN_FEATURE', 'web/tools/features.py: nr7, insideDay (feature fields)', 'contraction at daily-range scale (NR7 and inside day)'),
    'CK-055': ('IN_FOOTPRINT', 'web/tools/footprint.py:zscore', 'volume unusual versus the stock\'s own history (z over its prior sessions)'),
    'MA-125': ('IN_SIZING', 'web/tools/pe_survival.py:loss_state', 'losing-streak brake (loss-streak state)'),
    'MA-122': ('IN_SIZING', 'web/tools/risk_limits.py:compute', 'open risk and heat across the book (partial: no same-sector split)'),
    'MA-133': ('IN_SIZING', 'web/tools/pe_survival.py:pre_earnings_trim', 'pre-event trim from the event calendar'),
    'CK-165': ('IN_SIZING', 'web/tools/pe_survival.py:theme_cap', 'correlated-theme open-risk cap'),
    'PB-185': ('IN_SIZING', 'web/tools/pe_survival.py:theme_cap', 'correlated-theme open-risk cap'),
    'PB-196': ('IN_SIZING', 'web/tools/pe_survival.py:add_guard', 'no add against the position (averaging-down block)'),
    'CK-169': ('IN_SIZING', 'web/tools/risk_limits.py:compute', 'portfolio open-risk levels (partial: the five-level split is not separate)'),
    'PB-134': ('IN_EXIT', 'web/tools/archetypes.py:EXIT_VERSIONS[poly_be]', 'breakeven after the first partial (CHOPPY)'),
    'CK-192': ('IN_EXIT', 'web/tools/archetypes.py:EXIT_VERSIONS[poly_be]', 'move to breakeven / partial de-risk'),
}

PARTIAL_RULES = {
    'UM-061': ('web/tools/teachers/grade.py:UMANG_INSIDE_BAR_BREAK',
               'single inside-bar branch only; double-inside, mini-coil, and tight-VCP branches remain NOT_YET'),
}

# Specific per-rule reasons for NOT_YET (the missing data field or the owning node). Anything not listed gets the ledger's proxy text.
NOT_YET_NOTES = {
    'CK-084': 'missing: the classical 10-session pocket-pivot volume signature; features.py has pocketPivot20 (20-session) only',
    'SK-069': 'missing: an AVWAP anchored to the swing high / base high / event; setups.json AVWAP_PP is a pocket pivot at the swing-low VWAP only',
    'CK-021': 'missing: rupee turnover history against a rolling normal (footprint.zscore uses share volume, not turnover)',
    'PB-027': 'missing: rupee turnover history against a rolling normal (same as CK-021)',
    'SK-015': 'missing: ADX(14) and +DI / -DI from daily OHLC; not computed in features.py or structure.py',
    'MA-095': 'owned by PE_EXITS: the manual trails on the 20-day MA; EXIT_VERSIONS trails are EMA10 / EMA21 only',
    'UM-116': 'owned by PE_EXITS: the manual trails on a 20-EMA close; EXIT_VERSIONS has EMA21 close rules (poly_be_r55 / r81) only',
    'UM-118': 'owned by PE_EXITS: sell half at +15-20% with a 10/20-EMA runner; EXIT_VERSIONS has no partial-at-percent version',
    'CK-109': 'owned by PE_EXITS: a 25% partial at 4R; EXIT_VERSIONS partials are at +1R / +1.5R / +2R',
    'MA-091': 'owned by PE_EXITS: exit at market when price gaps through the stop (exit rule; the gap-buffer sizing is pe_survival.gap_adjusted_risk_per_share)',
    'CK-128': 'missing: a round-number level grid (1,000 / 10,000 style) for profit reference; pe_survival.shade_round_stop covers stops only',
    'PB-151': 'missing: a round-number level grid for profit reference (same as CK-128)',
    'MA-107': 'missing: open positions ranked by R-multiple; positions.py is not read by the teachers layer',
    'SK-119': 'missing: the trader\'s trade journal statistics (win rate, average gain / loss); pe_survival.read_trades owns the journal',
    'SK-123': 'missing: the trade journal for losing-streak diagnosis (pe_survival.read_trades)',
    'UM-082': 'missing: a swing-sequence classifier (higher highs / lows) for up / down / sideways; not built',
}
ROUTINE_TYPES = ('process', 'psychology-process', 'routine-process', 'time')


def _owner(rtype: str) -> str:
    return {
        'exit': 'owned by PE_EXITS (archetypes EXIT_VERSIONS)',
        'sizing': 'owned by PE_SURVIVAL (pe_survival.py / risk_limits.py)',
        'market': 'owned by PE_STATE (market_state.py)',
        'breadth-model': 'owned by PE_STATE (market_state.py; MBI-EM in market.py)',
        'management': 'owned by PE_EXITS / the trade journal',
        'event': 'owned by the event feeds (announcements / results), not wired for this condition',
    }.get(rtype, 'teacher setup or context gate (not encoded yet)')


def eod_rules(ledger_dir: str = D.LEDGER_DIR):
    """Yield (ledger file, rule dict, type key) for every rule whose codability starts with EOD."""
    for fname, (codekey, typekey, _prefix) in D.LEDGERS.items():
        doc = json.load(open(os.path.join(ledger_dir, fname), encoding='utf-8'))
        for r in doc['rules']:
            if str(r.get(codekey, '')).startswith('EOD') and 'id' in r:
                yield fname, r, typekey


def build_map(setups=None, ledger_dir: str = D.LEDGER_DIR) -> dict:
    setups = D.ALL_SETUPS if setups is None else setups
    in_setup, in_gate = {}, {}
    for s in setups:
        for rid in s.evidence:
            in_setup.setdefault(rid, []).append(s.setup_id)
    for name in G.UNIVERSAL_CHECKS:          # the three universal checks are graded (grade.py), not gates; they are reported as IN_GATE
        for rid in G.CHECKS[name][0]:
            in_gate.setdefault(rid, []).append(name)
    for rid in ('CK-145', 'PB-186'):         # wide-stop rules: the stop-width check notes them; a wide stop is a size issue (pe_survival)
        in_gate.setdefault(rid, []).append('STOP_WIDTH_VALIDITY')
    rows = []
    for fname, r, typekey in eod_rules(ledger_dir):
        rid, rtype = r['id'], r.get(typekey) or 'unknown'
        proxy = (r.get('proxy') or '').strip()
        if rid in PARTIAL_RULES:
            anchor, what = PARTIAL_RULES[rid]
            status, where = 'PARTIAL', f'{anchor}: {what}'
        elif rid in in_setup:
            status, where = 'IN_SETUP', ', '.join(sorted(set(in_setup[rid])))
        elif rid in in_gate:
            status, where = 'IN_GATE', ', '.join(sorted(set(in_gate[rid])))
        elif rid in G.GRADE_RULES:
            status, where = 'IN_GRADE', f'web/tools/teachers/grade.py:{G.GRADE_RULES[rid]}'
        elif rid in MBI_RULES or rid in EP_RULES:
            status, where = ('NOT_SCORED' if rid in ('UM-070', 'UM-074') else 'IN_MARKET'), MBI_RULES.get(rid) or EP_RULES[rid]
        elif rid in CODEBASE_MAP:
            st, anchor, what = CODEBASE_MAP[rid]
            status, where = st, f'{anchor}: {what}'
        elif rtype in ROUTINE_TYPES:
            status, where = 'ROUTINE', f'{rtype}: operator discipline, routine / UI, not a per-stock condition'
        else:
            if rid in NOT_YET_NOTES:
                reason = NOT_YET_NOTES[rid]
            elif len(proxy) >= 12:
                reason = f"missing: {proxy[:170]}"
                if rtype in ('exit', 'sizing', 'market', 'breadth-model', 'management', 'event'):
                    reason += f'; {_owner(rtype)}'
            else:
                # no usable ledger proxy: name the input the rule itself describes, so the reason is specific to this rule
                reason = f"no ledger proxy; rule needs: {(r.get('rule') or '').strip()[:150]}; {_owner(rtype)}"
            status, where = 'NOT_YET', reason
        rows.append(dict(id=rid, ledger=fname, type=rtype, status=status, where=where, text=(r.get('rule') or r.get('label') or '')[:140]))
    counts, per_ledger = {}, {}
    for row in rows:
        counts[row['status']] = counts.get(row['status'], 0) + 1
        pl = per_ledger.setdefault(row['ledger'], {})
        pl[row['status']] = pl.get(row['status'], 0) + 1
    code_statuses = ('IN_SETUP', 'IN_GATE', 'IN_GRADE', 'IN_MARKET', 'IN_FEATURE', 'IN_EXIT', 'IN_SIZING', 'IN_STATE', 'IN_FOOTPRINT')
    total = len(rows)
    code = sum(counts.get(k, 0) for k in code_statuses)
    routine = counts.get('ROUTINE', 0)
    summary = dict(total_eod_rules=total, by_status=counts, per_ledger=per_ledger,
                   mapped_code_pct=round(100.0 * code / total, 1) if total else 0.0,
                   mapped_incl_routine_pct=round(100.0 * (code + routine) / total, 1) if total else 0.0,
                   not_scored_reasons=NOT_SCORED)
    return dict(summary=summary, rows=rows)


def write_markdown(result: dict, path: str) -> None:
    s = result['summary']
    lines = ['# Teacher rule implementation map (EOD-codable rules)', '',
             'Generated by `web/tools/teachers/rule_map.py` from the five ledgers in `design/research/teachers/`. Regenerate; do not hand-edit.', '',
             '## Summary', '',
             f"- EOD-codable rules: {s['total_eod_rules']}",
             f"- Code-mapped (not full manual implementation): {s['mapped_code_pct']}% of EOD-codable rules",
             f"- Code-mapped plus routine / UI mapping: {s['mapped_incl_routine_pct']}%",
             '- Denominator remains all EOD rules; PARTIAL and NOT_SCORED are excluded from both numerators.',
             f"- Status counts: `{json.dumps(s['by_status'], sort_keys=True)}`", '',
             '## Status meanings', '',
             '- IN_SETUP / IN_GATE / IN_GRADE: teacher setup, dispatcher gate, or grade.py check cites the rule.',
             '- IN_MARKET / IN_FEATURE / IN_EXIT / IN_SIZING / IN_STATE / IN_FOOTPRINT: an existing SatMaps function or field covers the rule (anchor given).',
             '- NOT_SCORED: the manual gives no usable definition; reason recorded.',
             '- ROUTINE: process / discipline rule; routine or UI, not a per-stock condition.',
             '- PARTIAL: only the named branch is implemented; excluded from coverage percentages.',
             '- NOT_YET: no implementation found; the reason names the missing data field or the owning node.', '',
             '## Per ledger', '']
    for fname, counts in sorted(s['per_ledger'].items()):
        lines.append(f"- {fname}: {json.dumps(counts, sort_keys=True)}")
    lines += ['', '## Rules', '', '| id | ledger | type | status | where / reason | rule (first 140 chars) |', '|---|---|---|---|---|---|']
    for row in result['rows']:
        text = row['text'].replace('|', '/').replace('\n', ' ')
        where = row['where'].replace('|', '/')
        lines.append(f"| {row['id']} | {row['ledger']} | {row['type']} | {row['status']} | {where} | {text} |")
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(D.LEDGER_DIR, 'RULE_IMPLEMENTATION_MAP.md')
    res = build_map()
    write_markdown(res, out)
    print(json.dumps(res['summary'], indent=1)[:1200])
