"""PE_TEACHERS polymorphic dispatcher: runs only the setups whose intended state matches today's market, applies the stage / freshness
conviction weights, and writes web/public/data/teachers.json.

Per stock: fired setups (teacher, setup, mechanism, trigger / stop / exit, evidence rule ids, PROVISIONAL flags), vetoes (4th+ base
breakouts), and at the top level the per-setup counts (evaluated, fired, vetoed, missing inputs, state-suppressed, shadow would-fire).
Inputs are read defensively: market_state.json, structure.json, setups.json, archetypes.json, features.json; OHLCV and delivery come from
the local bhavcopy store (bhav_store.load_wide / rows), never from the network. Nothing here may ACT: the decision layer keeps every
teacher lane attention-only and EXPERIMENTAL.

Usage (from SatMaps):  python web/tools/teachers/dispatcher.py [--session YYYY-MM-DD] [--no-write] [--no-shadow]
"""
import argparse
import collections
import datetime as dt
import json
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(H)                       # web/tools
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import numpy as np  # noqa: E402

from teachers import chhirag, manas, sakata_dalton, shared, umang  # noqa: E402
from teachers.base import DOC_ONLY, MarketCtx, StockCtx, adr_pct, base_number, base_weight, sma, timing_from_clock  # noqa: E402
from teachers.market import mbi_em  # noqa: E402
from teachers import grade as G  # noqa: E402

SCHEMA = 'satmaps-teachers-1'
BUILDER = 'web/tools/teachers/dispatcher.py'
WEB = os.path.dirname(TOOLS)
SAT = os.path.dirname(WEB)
DATA = os.path.join(WEB, 'public', 'data')
OUT = os.path.join(DATA, 'teachers.json')
LEDGER_DIR = os.path.join(SAT, 'design', 'research', 'teachers')
LEDGERS = {  # ledger file -> (codability key, rule type key, id prefix)
    'manas_rules.json': ('code', 'type', 'MA-'),
    'umang_rules.json': ('cod', 'type', 'UM-'),
    'sakata_rules.json': ('cod', 'type', 'SK-'),
    'chhirag_rules.json': ('cod_raw', 'type', 'CK-'),
    'price_behaviour_rules.json': ('code', 'type', 'PB-'),
}
ANN_PATH = os.path.join(SAT, 'design', 'data', 'feeds', 'announcements.jsonl')
UNIVERSE_RULE = ('liquid universe (same rule as structure.json / w4c_common): median turnover over the 20 sessions BEFORE the session >= Rs 1 Cr '
                 '(100 lakh), at least 15 prints in that window, a close on the session, and not in the NSE ETF list (cluster_radar.load_etfs, '
                 'the list build_universe drops). Fund-like names beyond that list are not excluded (same as structure.py).')


def _etf_set() -> set:
    """The NSE ETF list the other builders drop (cluster_radar.load_etfs -> NSE_ETF_list.csv). Empty set if the list is unreadable."""
    try:
        import cluster_radar as CR
        return set(CR.load_etfs())
    except Exception:  # noqa: BLE001 - the universe then falls back to turnover alone, and the caller records it
        return set()
SETUP_TYPES = ('setup', 'entry', 'stop', 'exit', 'ipo_class')
ALL_SETUPS = manas.SETUPS + umang.SETUPS + sakata_dalton.SETUPS + chhirag.SETUPS + shared.SETUPS
FLAG_OVER_PCT = 10.0
STATUS = 'EXPERIMENTAL: no backtest; every setup is untested. Attention only; nothing here may ACT (PE plan section 0).'


# ---------------------------------------------------------------------------------------------------------------- inputs
def _read(path):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def build_market(ms: dict, close=None, universe=None) -> MarketCtx:
    """Router state and phase from market_state.json (the owner's router, PE_STATE), plus the MBI-EM read from the closes."""
    ms = ms or {}
    router = ((ms.get('router') or {}).get('state') or {}).get('value') or 'UNKNOWN'
    phase = (ms.get('phase') or {}).get('value')
    dsf = (ms.get('days_since_flush') or {}).get('value')
    mbi = mbi_em(close, universe) if close is not None else dict(state=None, reason='no closes loaded')
    mkt_ret = {}
    if close is not None and universe:
        cols = [c for c in universe if c in close.columns]
        if cols:
            med = close[cols].pct_change().median(axis=1).dropna().tail(260)     # median universe daily return, fractional
            mkt_ret = {str(k)[:10]: float(v) for k, v in med.items()}
    raw = dict(router=router, phase=phase, days_since_flush=dsf, mbi=mbi, mkt_ret=mkt_ret)
    return MarketCtx(router=router if router in ('EXPANDING', 'CHOPPY') else 'UNKNOWN', phase=phase, days_since_flush=dsf,
                     mbi_state=mbi.get('state'), raw=raw)


def liquid_universe(wide: dict, session: str, look: int = 20, floor_lacs: float = 100.0, min_prints: int = 15):
    """The as-of liquid universe (UNIVERSE_RULE): trailing median turnover from the store's turnover_lacs, measured over the sessions
    BEFORE the session, so the rule never uses the session's own volume. Without turnover in the frames, every column with a close is used
    and the caller records that. Returns (symbols, rule_text_used)."""
    close = wide['close']
    if 'turnover_lacs' not in wide or session is None:
        return list(close.columns), 'all columns with frames (no turnover frame supplied)'
    turn = wide['turnover_lacs']
    days = [str(x)[:10] for x in close.index]          # the store indexes sessions as YYYY-MM-DD strings or Timestamps
    if session not in days:
        return [], 'session not in the close frame'
    i = days.index(session)
    win = turn.iloc[max(0, i - look):i]
    med = win.median(axis=0, skipna=True)
    prints = win.notna().sum(axis=0)
    ok = close.iloc[i].notna() & (med >= floor_lacs) & (prints >= min_prints)
    etfs = _etf_set()
    syms = [s for s in close.columns if bool(ok.get(s, False)) and s not in etfs]
    return syms, UNIVERSE_RULE + ('' if etfs else ' [ETF list unreadable: exclusion not applied]')


def load_results_filings(session: str, path: str = ANN_PATH, back_days: int = 14) -> dict:
    """Latest results filing per symbol with a timestamp in the window (announcements feed, is_results). ts is the NSE filing time as a
    naive IST clock (assumption; checked against results_backfill where event_ts and timing agree). Returns {sym: {date, ts, time, timing}}."""
    out = {}
    if not os.path.exists(path):
        return out
    end = session
    start = (dt.date.fromisoformat(session) - dt.timedelta(days=back_days)).isoformat()
    with open(path, encoding='utf-8', errors='ignore') as fh:
        for line in fh:
            if '"is_results":true' not in line.replace(' ', ''):
                continue
            try:
                a = json.loads(line)
            except ValueError:
                continue
            ts = a.get('ts') or ''
            day = ts[:10]
            if not a.get('is_results') or not day or not (start <= day <= end) or not a.get('symbol'):
                continue
            cur = out.get(a['symbol'])
            if cur is None or ts > cur['ts']:
                out[a['symbol']] = dict(date=day, ts=ts, time=ts[11:16], timing=timing_from_clock(ts[11:16]))
    return out


def build_stock_ctxs(wide: dict, deliv=None, structure=None, setups=None, archetypes=None, features=None, universe=None,
                     lookback: int = 260, filings=None) -> dict:
    """sym -> StockCtx from wide OHLCV frames (dates x symbols). Stocks with fewer than 60 clean bars are left out and counted by the caller."""
    close = wide['close']
    cols = [s for s in (list(close.columns) if universe is None else universe) if s in close.columns]
    st_stocks = (structure or {}).get('stocks') or {}
    su_stocks = (setups or {}).get('stocks') or {}
    ft_stocks = (features or {}).get('stocks') or {}
    arch_by = collections.defaultdict(list)
    for cand in (archetypes or {}).get('candidates') or []:
        if isinstance(cand, dict) and cand.get('s'):
            arch_by[cand['s']].append(cand)
    out = {}
    for sym in cols:
        cs = close[sym].dropna()
        if len(cs) < 60:
            continue
        idx = cs.index[-lookback:]
        o = wide['open'][sym].reindex(idx).to_numpy(float)
        h = wide['high'][sym].reindex(idx).to_numpy(float)
        l = wide['low'][sym].reindex(idx).to_numpy(float)
        c = cs.reindex(idx).to_numpy(float)
        v = wide['volume'][sym].reindex(idx).to_numpy(float)
        ok = ~(np.isnan(o) | np.isnan(h) | np.isnan(l) | np.isnan(c) | np.isnan(v))
        if ok.sum() < 60:
            continue
        dl = None
        if deliv is not None:
            dl = deliv[sym].reindex(idx).to_numpy(float)[ok] if sym in deliv.columns else np.full(int(ok.sum()), np.nan)
        su = su_stocks.get(sym) or {}
        ft = ft_stocks.get(sym) or {}
        out[sym] = StockCtx(sym=sym, dates=[str(d)[:10] for d in idx[ok]], o=o[ok], h=h[ok], l=l[ok], c=c[ok], v=v[ok], deliv=dl,
                            adtv_cr=ft.get('adtvCr'), fired=None if structure is None else ((st_stocks.get(sym) or {}).get('fired') or {}),
                            tags=(su.get('plans') or {}) if setups is not None else None,
                            arch=arch_by.get(sym, []) if archetypes is not None else None, filing=(filings or {}).get(sym))
    return out


def load_delivery(session: str, since: str, last: int = 25):
    """Delivery % per session per symbol (EQ preferred) from the bhavcopy store. Returns a DataFrame (dates x symbols) or None."""
    import pandas as pd
    import bhav_store as B
    sess = [(d, p) for d, p in B.sessions(upto=session, since=since)][-last:]
    frames = {}
    for d, p in sess:
        dp = {}
        for r in B.rows(p):
            if r.get('dp') is None or not r.get('sym'):
                continue
            if r.get('ser') == 'EQ' or r['sym'] not in dp:
                dp[r['sym']] = r['dp']
        frames[d] = dp
    if not frames:
        return None
    return pd.DataFrame.from_dict(frames, orient='index').sort_index()


def load_wide(session: str, days: int = 420):
    import bhav_store as B
    since = (dt.date.fromisoformat(session) - dt.timedelta(days=days)).isoformat()
    return B.load_wide(since, session, series=('EQ', 'BE')), since


# ---------------------------------------------------------------------------------------------------------------- dispatch
def _suppress_reason(setup, mkt: MarketCtx) -> str:
    if setup.disabled_reason:
        return f'disabled: {setup.disabled_reason}'
    return f'intended {setup.gate_label()}; router is {mkt.router}' + (f', phase {mkt.phase}' if setup.intended_phases else '')


def dispatch(stocks: dict, mkt: MarketCtx, setups=None, shadow: bool = False) -> dict:
    """Run each setup on each stock only when its intended state matches the market. shadow=True also evaluates the non-matching setups and
    counts what they would have fired (for the test harness and the suppression report); those are never returned as fired."""
    setups = ALL_SETUPS if setups is None else setups
    diag = {}
    fired, vetoes = collections.defaultdict(list), collections.defaultdict(list)
    base_cache = {}
    for setup in setups:
        applies = setup.intended(mkt)
        d = dict(teacher=setup.teacher, intended_today=applies, evaluated=0, fired=0, vetoed=0, missing_input=0, errors=0,
                 shadow_would_fire=0, graded_down=0, graded_down_by=collections.Counter(), suppressed_reason=None if applies else _suppress_reason(setup, mkt),
                 error_sample=None)
        diag[setup.setup_id] = d
        if not applies and not shadow:
            continue
        for sym, s in stocks.items():
            if any(getattr(s, k, None) is None for k in setup.needs):
                d['missing_input'] += 1
                continue
            try:
                sig = setup.detect(s, mkt)
            except Exception as exc:  # noqa: BLE001 - counted and sampled, never silently dropped
                d['errors'] += 1
                d['error_sample'] = d['error_sample'] or f'{sym}: {type(exc).__name__}: {exc}'
                continue
            if not applies:
                if sig is not None:
                    d['shadow_would_fire'] += 1
                continue
            d['evaluated'] += 1
            if sig is None:
                continue
            sig.grade = G.grade(setup.teacher, s, mkt, sig)
            for name in sig.grade['failed']:
                if name in G.UNIVERSAL_CHECKS:
                    d['graded_down'] += 1
                    d['graded_down_by'][name] += 1
            unproven = set(sig.grade['rules_failed']) | set(sig.grade['rules_missing'])
            sig.evidence = list(dict.fromkeys([r for r in sig.evidence if r not in unproven] + sig.grade['rules_passed']))
            if sym not in base_cache:
                base_cache[sym] = base_number(s)
            w, veto, label = base_weight(base_cache[sym], sig.breakout)
            if veto:
                # The fourth-base warning is context, not a manual-quoted "never".
                sig.grade['failed'].append('LATE_BASE_BREAKOUT')
                graded = len(sig.grade['passed']) + len(sig.grade['failed'])
                sig.grade['score'] = round(len(sig.grade['passed']) / graded, 2)
                sig.grade['notes'] += '; late-base breakout graded down'
                d['graded_down'] += 1
                d['graded_down_by']['LATE_BASE_BREAKOUT'] += 1
                w = 1.0
                label = 'fourth-or-later breakout base: graded down; conviction weight 1.0'
            sig.conviction = w
            row = sig.as_dict()
            row.update(base_no=base_cache[sym], base_weight_note=label, router=mkt.router, phase=mkt.phase, gate=setup.gate_label(),
                       adtv_cr=s.adtv_cr)
            fired[sym].append(row)
            d['fired'] += 1
    return dict(diag=diag, fired=dict(fired), vetoes=dict(vetoes))


# ---------------------------------------------------------------------------------------------------------------- coverage
def ledger_coverage(referenced: set, ledger_dir: str = LEDGER_DIR) -> dict:
    """For each ledger: EOD-codable setup-type rules and how many a setup cites as evidence. Unreferenced ids are listed so the gap is visible."""
    out = {}
    for fname, (codekey, typekey, prefix) in LEDGERS.items():
        doc = _read(os.path.join(ledger_dir, fname))
        if not doc:
            out[fname] = dict(status='MISSING')
            continue
        rules = doc.get('rules') or []
        eod = [r for r in rules if str(r.get(codekey, '')).startswith('EOD') and r.get(typekey) in SETUP_TYPES]
        ids = [r['id'] for r in eod if 'id' in r]
        refd = [i for i in ids if i in referenced]
        out[fname] = dict(rules_total=len(rules), eod_setup_rules=len(ids), cited_by_a_setup=len(refd),
                          unreferenced=[i for i in ids if i not in referenced])
    return out


def referenced_ids(setups=None) -> set:
    setups = ALL_SETUPS if setups is None else setups
    return {e for s in setups for e in s.evidence}


# ---------------------------------------------------------------------------------------------------------------- document
def build_doc(session: str, mkt: MarketCtx, stocks: dict, res: dict, setups=None, coverage=None, generated: str = None, inputs=None) -> dict:
    setups = ALL_SETUPS if setups is None else setups
    fired, vetoes, diag = res['fired'], res['vetoes'], res['diag']
    by_teacher = collections.Counter(r['teacher'] for rows in fired.values() for r in rows)
    by_setup = collections.Counter(r['setup_id'] for rows in fired.values() for r in rows)
    n_eval = len(stocks)
    fire_rates = {}
    flags = []
    for sid, d in diag.items():
        base = d['evaluated'] if d['intended_today'] else len(stocks) - d['missing_input']
        pct = round(100.0 * d['fired'] / base, 2) if base > 0 and d['intended_today'] else None
        fire_rates[sid] = dict(fired=d['fired'], evaluated=d['evaluated'], pct=pct, over_10pct=bool(pct is not None and pct > FLAG_OVER_PCT))
        if pct is not None and pct > FLAG_OVER_PCT:
            flags.append(f"{sid} fires on {pct:.1f}% of evaluated stocks ({d['fired']} of {d['evaluated']})")
    by_state = collections.defaultdict(lambda: collections.Counter())
    for rows in fired.values():
        for r in rows:
            by_state[r['router']][r['teacher']] += 1
    setup_meta = []
    for s in setups:
        desc = s.describe()
        desc['intended_today'] = diag.get(s.setup_id, {}).get('intended_today')
        desc['gate'] = s.gate_label()
        setup_meta.append(desc)
    stocks_out = {}
    for sym in sorted(set(fired) | set(vetoes)):
        stocks_out[sym] = dict(fired=fired.get(sym, []), vetoed=vetoes.get(sym, []))
    prov = sum(1 for m in setup_meta if m['provisional'])
    doc_only = sum(1 for m in setup_meta if m['source'] == DOC_ONLY)
    setups_by_teacher = collections.Counter(m['teacher'] for m in setup_meta)
    manual_precedence = [dict(setup_id=m['setup_id'], note=m['precedence']) for m in setup_meta if m['precedence']]
    return dict(
        schema=SCHEMA, builder=BUILDER, session=session, generated=generated, status=STATUS,
        market=dict(router=mkt.router, phase=mkt.phase, days_since_flush=mkt.days_since_flush, mbi=mkt.raw.get('mbi')),
        inputs=inputs or {},
        counts=dict(stocks_evaluated=n_eval, stocks_with_fires=len(fired), fired_rows=sum(by_teacher.values()), by_teacher=dict(by_teacher),
                    by_setup=dict(by_setup), by_state={k: dict(v) for k, v in by_state.items()}, setups_registered=len(setup_meta),
                    setups_by_teacher=dict(setups_by_teacher), setups_intended_today=sum(1 for m in setup_meta if m['intended_today']),
                    setups_provisional=prov, setups_doc_only=doc_only, vetoed_rows=sum(len(v) for v in vetoes.values())),
        fire_rates=fire_rates, flags_over_10pct=flags,
        diagnostics={sid: dict({k: d[k] for k in ('intended_today', 'evaluated', 'fired', 'vetoed', 'missing_input', 'errors', 'error_sample', 'graded_down')},
                               graded_down_by=dict(d['graded_down_by'])) for sid, d in diag.items()},
        grade_checks=[dict(name=n, rules=list(G.CHECKS[n][0]), note=G.UNIVERSAL_NOTES[n], role='graded: lowers the score, never drops the row')
                      for n in G.UNIVERSAL_CHECKS],
        overlaps=_overlaps(fired),
        suppressed_by_state={sid: d['suppressed_reason'] for sid, d in diag.items() if not d['intended_today']},
        shadow_would_fire={sid: d['shadow_would_fire'] for sid, d in diag.items() if not d['intended_today']},
        setups=setup_meta, precedence_notes=manual_precedence,
        coverage=coverage or {}, stocks=stocks_out,
        notes=['Stage weights (doc): base 1-2 = 1.25, base 3 = 0.75, base 4+ vetoes breakouts. Base count = PROVISIONAL definition (base.py).',
               'Umang MBI-EM is a gate on the swing setups (UM-136); its sixth component set is PROVISIONAL (market.py).',
               'Delivery-gated setups (SAKATA_SAN_PO_DELIVERY, CHHIRAG_WIB_MOTHER_CHILD) run only where delivery history was loaded.'],
    )


def _overlaps(fired: dict) -> dict:
    """Stocks where two fired setups share a teacher and a trigger family: counts are not independent evidence (e.g. the archetype and the
    builder undercut-and-rally both fire on one name). Reported, never merged."""
    pairs = collections.Counter()
    for sym, rows in fired.items():
        ids = sorted({r['setup_id'] for r in rows})
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                pairs[f'{ids[i]} + {ids[j]}'] += 1
    return dict(pairs.most_common(15))


def _write_atomic(path: str, doc: dict) -> int:
    """Write teachers.json via atomic_io (tmp file + replace_with_retry, as decisions.py does): Windows sharing violations are retried,
    then the verified copy fallback runs. Nothing is written to a shared path directly."""
    from atomic_io import write_text_atomic
    os.makedirs(os.path.dirname(path), exist_ok=True)
    text = json.dumps(doc, ensure_ascii=False, separators=(',', ':'), default=_jsonable)
    write_text_atomic(path, text)
    return len(text)


def _jsonable(o):
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def run(session: str = None, data_dir: str = DATA, out: str = OUT, write: bool = True, shadow: bool = True, wide=None, deliv=None,
        now: str = None, with_delivery: bool = True, filings=None) -> dict:
    """Build teachers.json for session. wide / deliv may be injected (tests); otherwise the bhavcopy store is read."""
    ms = _read(os.path.join(data_dir, 'market_state.json')) or {}
    session = session or ms.get('session')
    if not session:
        raise SystemExit('no session: market_state.json is missing and --session was not given')
    structure = _read(os.path.join(data_dir, 'structure.json'))
    setups_doc = _read(os.path.join(data_dir, 'setups.json'))
    archetypes = _read(os.path.join(data_dir, 'archetypes.json'))
    features = _read(os.path.join(data_dir, 'features.json'))
    mismatches = {}
    for name, artifact in (('market_state', ms), ('structure', structure), ('setups', setups_doc),
                           ('archetypes', archetypes), ('features', features)):
        if artifact and artifact.get('session') != session:
            mismatches[name] = artifact.get('session')
    if 'market_state' in mismatches:
        ms = {}
    if 'structure' in mismatches:
        structure = None
    if 'setups' in mismatches:
        setups_doc = None
    if 'archetypes' in mismatches:
        archetypes = None
    if 'features' in mismatches:
        features = None
    if wide is None:
        wide, since = load_wide(session)
    else:
        since = None
    # Injected frames must obey the same as-of boundary as the store loader.
    wide = {name: frame.loc[[str(day)[:10] <= session for day in frame.index]] for name, frame in wide.items()}
    if deliv is not None:
        deliv = deliv.loc[[str(day)[:10] <= session for day in deliv.index]]
    universe, universe_rule = liquid_universe(wide, session)
    if filings is None:
        filings = load_results_filings(session)
    if deliv is None and with_delivery and since is not None:
        try:
            deliv = load_delivery(session, since)
        except Exception as exc:  # noqa: BLE001 - recorded in inputs, never guessed
            deliv = None
            delivery_error = f'{type(exc).__name__}: {exc}'
        else:
            delivery_error = None
    else:
        delivery_error = None
    close = wide['close']
    mkt = build_market(ms, close, universe)
    stocks = build_stock_ctxs(wide, deliv, structure, setups_doc, archetypes, features, universe, filings=filings)
    res = dispatch(stocks, mkt, shadow=shadow)
    refs = referenced_ids()
    coverage = ledger_coverage(refs)
    inputs = dict(inputs_mismatch=mismatches, market_state_session=ms.get('session'), structure_session=(structure or {}).get('session'),
                  setups_session=(setups_doc or {}).get('session'), archetypes_session=(archetypes or {}).get('session'),
                  bars_loaded=len(stocks), universe_n=len(universe), universe_rule=universe_rule,
                  structure_stocks_n=len((structure or {}).get('stocks') or {}), filings_in_window=len(filings),
                  filings_with_timing=sum(1 for f in filings.values() if f.get('timing')), delivery_loaded=deliv is not None,
                  delivery_sessions=(len(deliv.index) if deliv is not None else 0), delivery_error=delivery_error,
                  ohlc_source='bhavcopy store (bhav_store.load_wide)' if since else 'injected frames')
    generated = now or dt.datetime.now().astimezone().isoformat(timespec='seconds')
    doc = build_doc(session, mkt, stocks, res, ALL_SETUPS, coverage, generated, inputs)
    if write:
        _write_atomic(out, doc)
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='PE_TEACHERS: teacher setups + polymorphic dispatcher')
    ap.add_argument('--session', help='YYYY-MM-DD (default: market_state.json session)')
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--data-dir', default=DATA)
    ap.add_argument('--no-write', action='store_true')
    ap.add_argument('--no-shadow', action='store_true')
    a = ap.parse_args(argv)
    doc = run(a.session, a.data_dir, a.out, write=not a.no_write, shadow=not a.no_shadow)
    c = doc['counts']
    print(f"teachers {doc['session']}: router {doc['market']['router']} / {doc['market']['phase']}; stocks {c['stocks_evaluated']}, "
          f"fired rows {c['fired_rows']}, by teacher {c['by_teacher']}")
    for f in doc['flags_over_10pct']:
        print('  FLAG', f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
