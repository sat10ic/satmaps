"""DATA_BY_MOOD 2026-11-08: generates design/data/evidence_cells.json. Nothing is typed by hand.

The cell definitions below (id, label, universe, match, action_if_promising, source doc) are configuration, copied from the
retired hand-typed file design/data/evidence_cells.manual_2026-11-08.json. Every verdict, number and n is read from:
  history  = design/data/diagnostics/selection_census_2026-11-04.json  byMood (per-event SELECTION_VS_RANDOM rows, D20 lift)
  live     = web/public/data/lane_ledgers.json  lanes[lane].byMood      (forward paper, resolved fills by entry-session mood)

Per cell and mood (sunny / bumpy / stormy):
  CONTRADICTED          live n >= 20 and live CI-high < 0                         (forward paper decides)
  PROMISING-IN-STATE    history n >= 20 and history CI-low > 0 (and not CONTRADICTED)
  UNTESTED              everything else; insufficient = true when n < 20 on every source
Every number string carries n and asof. verdict_by_state is derived from by_mood (CHOPPY -> bumpy, EXPANDING -> sunny) so
decision_strip's existing lane path keeps working.

Mapping assumptions (stated, not hidden): ipo:SHALLOW_NARROW and ep:8-12% census engines stand for the IPO_SHALLOW_NARROW and
EP_8_12_GAP cells. W5a washout (design/data/washout_w5a/results.json) has aggregate windows only, so WASHOUT has no history source.

CLI: python evidence_cells.py [--out PATH]    (idempotent: same inputs -> same bytes)
"""
from __future__ import annotations

import argparse
import json
import os
import sys

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
if H_ not in sys.path: sys.path.insert(0, H_)
from atomic_io import write_json_atomic  # noqa: E402
import mood_calendar as MC  # noqa: E402

OUT_PATH = os.path.join(SAT, 'design', 'data', 'evidence_cells.json')
CENSUS_PATH = os.path.join(SAT, 'design', 'data', 'diagnostics', 'selection_census_2026-11-04.json')
LANE_LEDGERS_PATH = os.path.join(WEB, 'public', 'data', 'lane_ledgers.json')
SCHEMA = 'satmaps-evidence-cells-2'
HISTORY_HORIZON = '20'
MOODS = MC.MOODS
VERDICT_STATE = {'CHOPPY': 'bumpy', 'EXPANDING': 'sunny'}
ACTION_RULES = {
    'PROMISING-IN-STATE': 'PILOT only when the cell sets action_if_promising=PILOT and the profile is ULTRA_HIGH (0.25x size); otherwise WATCH',
    'UNTESTED': 'WATCH',
    'CONTRADICTED': 'STAND ASIDE',
    'ATTENTION-ONLY': 'WATCH LIST',
    'PROVEN': 'ACT (blue); none today',
}

# Configuration only: no verdict, number or n lives here.
CELL_SPECS = [
    dict(id='IPO_SHALLOW_NARROW', label='IPO shallow-narrow base', universe='small_mid',
         match={'source': 'ipo.json', 'class': 'SHALLOW_NARROW', 'near_buy_point': True}, action_if_promising='PILOT',
         source='design/research/SELECTION_VS_RANDOM_2026-11-04.md', history_setup='ipo:SHALLOW_NARROW', live_lane=None),
    dict(id='EP_8_12_GAP', label='EP gap 8-12%', universe='small_mid',
         match={'source': 'ep.json', 'gap_pct_min': 8, 'gap_pct_max': 12, 'still_holding': True}, action_if_promising='WATCH',
         source='design/research/EP_IPO_STUDIES_ROUTER_JOIN_2026-11-04.md', history_setup='ep:8-12%', live_lane=None),
    dict(id='A1_PULLBACK_RECLAIM', label='Pullback reclaim (21/50 MA)', universe='mixed',
         match={'source': 'decisions', 'lane': ['F17_LEADER_N10']}, action_if_promising='WATCH',
         source='design/agent_briefs/DS_R3_CHOP_STUDIES_2026-11-04.md', history_setup=None, live_lane='F17_LEADER_N10'),
    dict(id='WASHOUT', label='Washout dip', universe='mixed',
         match={'source': 'decisions', 'lane': ['WASHOUT']}, action_if_promising='STAND ASIDE',
         source='design/WASHOUT_W5A_STUDY_2026-11.md', history_setup=None, live_lane='WASHOUT'),
    dict(id='PRESENCE', label='Presence / unusual buying', universe='mixed',
         match={'source': 'presence.json'}, action_if_promising='WATCH LIST',
         source='design/PRESENCE_ENGINE_SPEC_2026-10-28.md', history_setup=None, live_lane='PRESENCE'),
]


def _ok_ci(ci):
    return isinstance(ci, (list, tuple)) and len(ci) == 2 and all(isinstance(x, (int, float)) for x in ci)


def _history(census: dict, setup: str | None, mood: str):
    """(stats, asof) from the census byMood block, or (None, asof)."""
    bm = census.get('byMood') if isinstance(census, dict) else None
    if not setup or not isinstance(bm, dict): return None, None
    st = ((bm.get('cells') or {}).get(setup) or {}).get(mood, {}).get(HISTORY_HORIZON)
    return (st if isinstance(st, dict) else None), bm.get('asof')


def _live(ledgers: dict, lane: str | None, mood: str):
    """(stats, asof) from lane_ledgers.json lanes[lane].byMood, or (None, asof)."""
    if not lane: return None, ledgers.get('asof')
    blk = ((ledgers.get('lanes') or {}).get(lane) or {}).get('byMood')
    st = blk.get(mood) if isinstance(blk, dict) else None
    return (st if isinstance(st, dict) else None), ledgers.get('asof')


def _n(st):
    return int(st.get('n') or 0) if st else 0


def _fmt_ci(ci):
    return f"{ci[0]:+.2f} to {ci[1]:+.2f}" if _ok_ci(ci) else "no CI"


FDR_Q_MAX = 0.10                                   # round 2: PROMISING also needs the census multiple-testing q <= 0.10
STATE_FOR_MOOD = {'sunny': 'EXPANDING', 'bumpy': 'CHOPPY'}   # census FDR cells are router-state cells; stormy has none


def _census_q(census: dict, setup: str | None, mood: str):
    """The census FDR q for this setup in the state matching the mood (sunny -> EXPANDING, bumpy -> CHOPPY), or None."""
    state = STATE_FOR_MOOD.get(mood)
    cells = census.get('cells') if isinstance(census, dict) else None
    if not setup or not state or not isinstance(cells, dict): return None
    cell = cells.get(f"{setup}|{state}|{HISTORY_HORIZON}")
    q = cell.get('q_value') if isinstance(cell, dict) else None
    return float(q) if isinstance(q, (int, float)) else None


def _cell_mood(spec: dict, mood: str, census: dict, ledgers: dict) -> dict:
    hist, h_asof = _history(census, spec.get('history_setup'), mood)
    live, l_asof = _live(ledgers, spec.get('live_lane'), mood)
    h_n, l_n = _n(hist), _n(live)
    fdr_q = _census_q(census, spec.get('history_setup'), mood)
    if live and l_n >= MC.MIN_N and _ok_ci(live.get('ci95')) and live['ci95'][1] < 0:
        word, src, st, asof = 'CONTRADICTED', 'live', live, l_asof
        number = f"live paper net R {live['mean_r']:+.2f} (n {l_n}, CI {_fmt_ci(live['ci95'])}, asof {asof}, lane {spec['live_lane']}, mood {mood})"
    elif hist and h_n >= MC.MIN_N and _ok_ci(hist.get('ci95')) and hist['ci95'][0] > 0 and (fdr_q is None or fdr_q <= FDR_Q_MAX):
        word, src, st, asof = 'PROMISING-IN-STATE', 'history', hist, h_asof
        number = f"ADR lift vs random at D20 {hist['mean']:+.2f} (n {h_n}, CI {_fmt_ci(hist['ci95'])}, asof {asof}, mood {mood})"
        if fdr_q is not None: number += f", FDR q={fdr_q:.2f}"
    elif hist and h_n >= MC.MIN_N and _ok_ci(hist.get('ci95')) and hist['ci95'][0] > 0:
        # CI-low > 0 but the census multiple-testing q fails: UNTESTED (round 2 rule)
        word, src, st, asof = 'UNTESTED', 'history', hist, h_asof
        number = (f"lift {hist['mean']:+.2f} (n {h_n}, CI {_fmt_ci(hist['ci95'])}) - not past the multiple-testing check "
                  f"(q={fdr_q:.2f}); asof {asof}, mood {mood}")
    else:
        word = 'UNTESTED'
        src, st, asof = ('history', hist, h_asof) if h_n >= l_n and hist else ('live', live, l_asof) if live else ('history', hist, h_asof)
        asof = asof or h_asof or l_asof
        n_best = max(h_n, l_n)
        if n_best < MC.MIN_N:
            number = f"insufficient: n {n_best} (need {MC.MIN_N}), asof {asof or 'none'}, mood {mood}"
            if spec.get('live_lane') and not hist:
                number += (f", lane {spec['live_lane']} resolved fills {l_n}" if live
                           else f", lane {spec['live_lane']} has no lane ledger block yet")
        else:
            m_key = 'mean' if src == 'history' else 'mean_r'
            ci = (st or {}).get('ci95')
            number = f"{'ADR lift vs random at D20' if src == 'history' else 'live paper net R'} {(st or {}).get(m_key):+.2f} (n {n_best}, CI {_fmt_ci(ci)}, asof {asof}, mood {mood}; CI crosses 0 or fails the rule)"
    insufficient = max(h_n, l_n) < MC.MIN_N
    return dict(word=word, number=number, n=max(h_n, l_n), asof=asof, insufficient=insufficient, source=src, fdr_q=fdr_q,
                history_n=h_n if spec.get('history_setup') else None, live_n=l_n if spec.get('live_lane') else None)


def build(census: dict, ledgers: dict) -> dict:
    cells = []
    asofs = []
    for spec in CELL_SPECS:
        by_mood = {m: _cell_mood(spec, m, census, ledgers) for m in MOODS}
        for c in by_mood.values():
            if c.get('asof'): asofs.append(c['asof'])
        verdict_by_state = {state: dict(word=by_mood[mood]['word'], number=by_mood[mood]['number'])
                            for state, mood in VERDICT_STATE.items()}
        cells.append(dict(id=spec['id'], label=spec['label'], universe=spec['universe'], match=spec['match'],
                          action_if_promising=spec['action_if_promising'], source=spec['source'],
                          history_source=(f"design/data/diagnostics/selection_census_2026-11-04.json byMood.cells[{spec['history_setup']}].D20"
                                          if spec.get('history_setup') else None),
                          live_source=(f"web/public/data/lane_ledgers.json lanes.{spec['live_lane']}.byMood" if spec.get('live_lane') else None),
                          by_mood=by_mood, verdict_by_state=verdict_by_state))
    return dict(
        schema=SCHEMA,
        asof=max(asofs) if asofs else None,
        note=('GENERATED by web/tools/evidence_cells.py from the byMood blocks. Do not hand-edit. The retired hand-typed file is '
              'design/data/evidence_cells.manual_2026-11-08.json and is not read. Each number carries n and asof; insufficient = n < 20.'),
        min_n=MC.MIN_N,
        moods=list(MOODS),
        cells=cells,
        action_rules=ACTION_RULES,
    )


def run(out_path: str | None = None, census_path: str | None = None, ledgers_path: str | None = None, write: bool = True) -> dict:
    with open(census_path or CENSUS_PATH, encoding='utf-8') as fh: census = json.load(fh)
    with open(ledgers_path or LANE_LEDGERS_PATH, encoding='utf-8') as fh: ledgers = json.load(fh)
    doc = build(census, ledgers)
    if write:
        write_json_atomic(out_path or OUT_PATH, doc, ensure_ascii=False, indent=2)
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    a = ap.parse_args(argv)
    doc = run(a.out)
    summary = {c['id']: {m: c['by_mood'][m]['word'] for m in MOODS} for c in doc['cells']}
    print(json.dumps(dict(asof=doc['asof'], words=summary)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
