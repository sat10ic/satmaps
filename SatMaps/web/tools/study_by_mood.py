"""DATA_BY_MOOD 2026-11-08: byMood cells for studies that hold per-event rows.

Study with per-event rows today: SELECTION_VS_RANDOM (design/data/diagnostics/selection_census_events_2026-11-04.jsonl).
Each event carries its signal session, setup_id and selection[D].lift (call minus matched-random control, ADR units).
A study event's mood is the mood of its signal session (mood_calendar.json).

Writes a top-level `byMood` block into design/data/diagnostics/selection_census_2026-11-04.json. Every other key is kept.
Cell: n, mean (ADR lift), ci95 (date bootstrap, snipe_ledger._boot_ci), sessions, insufficient (n < 20).
W5a (washout_w5a/results.json) holds aggregate windows only, no per-event rows: by_mood is not available there.

CLI: python study_by_mood.py [--events PATH] [--census PATH] [--calendar PATH]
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
import snipe_ledger as SL  # noqa: E402

EVENTS_PATH = os.path.join(SAT, 'design', 'data', 'diagnostics', 'selection_census_events_2026-11-04.jsonl')
CENSUS_PATH = os.path.join(SAT, 'design', 'data', 'diagnostics', 'selection_census_2026-11-04.json')
HORIZONS = ('1', '3', '5', '10', '20')
CELL_MOODS = MC.MOODS + ('ALL', 'UNASSIGNED')


def _stats(vals: list, dates: list) -> dict:
    n = len(vals)
    if n == 0:
        return dict(n=0, sessions=0, mean=None, ci95=None, insufficient=True)
    m = sum(vals) / n
    return dict(n=n, sessions=len(set(dates)), mean=round(m, 4), ci95=SL._boot_ci(vals, dates), insufficient=n < MC.MIN_N)


def census_by_mood(events_path: str, calendar: dict) -> dict:
    """{setup_id: {mood: {horizon: stats}}} plus the asof (last signal session read) and row counts. Streams the jsonl."""
    acc: dict = {}                      # (setup, mood, h) -> ([lift], [session])
    rows = 0; last = None; no_mood = 0
    with open(events_path, encoding='utf-8') as fh:
        for line in fh:
            if not line.strip(): continue
            r = json.loads(line)
            rows += 1
            s = r.get('session'); setup = r.get('setup_id')
            if not s or not setup: continue
            last = s if (last is None or s > last) else last
            mood = MC.mood_for(calendar, s)
            if mood is None: no_mood += 1
            sel = r.get('selection') or {}
            for h in HORIZONS:
                cell = sel.get(h)
                lift = cell.get('lift') if isinstance(cell, dict) else None
                if not isinstance(lift, (int, float)): continue
                for m in (mood or 'UNASSIGNED', 'ALL'):
                    vals, dates = acc.setdefault((setup, m, h), ([], []))
                    vals.append(float(lift)); dates.append(s)
    cells: dict = {}
    for (setup, m, h), (vals, dates) in acc.items():
        cells.setdefault(setup, {}).setdefault(m, {})[h] = _stats(vals, dates)
    return dict(asof=last, rows=rows, rows_without_mood=no_mood, cells=cells)


def block(events_path: str = None, calendar: dict = None) -> dict:
    cal = MC.load() if calendar is None else calendar
    res = census_by_mood(events_path or EVENTS_PATH, cal)
    return dict(
        basis='mood of each event\'s signal session (mood_calendar.json); lift = selection[D].lift in ADR units (call minus matched-random control)',
        source=os.path.relpath(events_path or EVENTS_PATH, SAT).replace('\\', '/'),
        asof=res['asof'], rows=res['rows'], rows_without_mood=res['rows_without_mood'],
        min_n=MC.MIN_N, moods=list(CELL_MOODS), horizons=list(HORIZONS), cells=res['cells'],
        definition='n = events with a lift at that horizon; ci95 = date bootstrap (2000 draws, seed 0); insufficient = n < min_n')


def write_into_census(census_path: str, blk: dict) -> None:
    with open(census_path, encoding='utf-8') as fh:
        doc = json.load(fh)
    doc['byMood'] = blk
    write_json_atomic(census_path, doc, ensure_ascii=False, indent=1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--events'); ap.add_argument('--census'); ap.add_argument('--calendar')
    a = ap.parse_args(argv)
    cal = MC.load(a.calendar) if a.calendar else MC.load()
    blk = block(a.events, cal)
    write_into_census(a.census or CENSUS_PATH, blk)
    print(json.dumps(dict(asof=blk['asof'], rows=blk['rows'], without_mood=blk['rows_without_mood'], setups=len(blk['cells']))))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
