"""W6 positions source: the owner's open positions and trades, behind ONE interface.   load_positions() -> list[Position]

Design: design/EDGE_ENGINE_DESIGN_2026-10-26.md section 14 (copilot) and 15 (execution rules). Three adapters, merged in this order of authority:

  (a) MANUAL     design/data/positions/positions.json        the owner's curated file: entry date, planned stop, setup tag live HERE
  (b) ZERODHA    python web/tools/positions.py --import-zerodha <holdings.csv>
                 maps Instrument / Qty. / Avg. cost into positions.json (source "zerodha_csv"); entry date and stop stay None until the owner
                 adds them (a warning says so). An existing owner-entered date / stop / setup is NEVER overwritten by an import.
  (c) DHAN API   reads DHAN_CLIENT_ID / DHAN_ACCESS_TOKEN from the process env or koreanguy/.env (the same convention as
                 chartforge/tools/dhan_history.py: base https://api.dhan.co/v2, headers access-token + client-id). FAILS CLOSED: no credentials ->
                 status NOT_CONFIGURED and a plain message, no network call. Endpoints (holdings, positions, tradebook) are written from the Dhan v2
                 documentation as remembered and are UNVERIFIED: no live call has been made against them. `--dhan-probe` prints status and field
                 NAMES (never values) so the owner can verify them in one command.

Merge rule when Dhan answers OK: Dhan is the truth for qty and avg price; the manual file is the truth for entry date, stop and setup. A symbol
only in Dhan is added with source "dhan" (no entry date / stop, with warnings). A symbol only in the manual file is kept with a warning (it may
sit at Zerodha). Nothing is ever dropped silently.

Trades log: design/data/positions/trades.jsonl, one JSON object per line: date, symbol, side (BUY/SELL), qty, price, realised_pnl (optional), tag
(optional: stop / exit / trim / tp ...), source (manual / dhan), id (optional, for de-duplication). Append by hand, with --add-trade, or with
--sync-dhan-trades (UNVERIFIED endpoint).

Secrets: the access token is read into memory, sent in a header and never printed, logged, stored or placed in an exception message.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import w6_common as C  # noqa: E402

DHAN_BASE = 'https://api.dhan.co/v2'
DHAN_TIMEOUT = 20
DHAN_MAX_PAGES = 30
SERIES_SUFFIX = re.compile(r'-(BE|BZ|SM|ST)$')            # Kite shows series on some instruments; hyphens inside real symbols (M&M, BAJAJ-AUTO) are kept
UNVERIFIED = ('Unverified: Dhan v2 endpoint and field names are from the public documentation as remembered; no live call was made '
              '(run `python web/tools/positions.py --dhan-probe` once credentials are in .env to verify)')


# ---------------------------------------------------------------- data classes
@dataclass
class Position:
    symbol: str
    qty: float
    avg_price: float
    entry_date: Optional[str] = None
    planned_stop: Optional[float] = None
    setup: Optional[str] = None
    source: str = 'manual'
    notes: Optional[str] = None
    warnings: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return dict(symbol=self.symbol, qty=self.qty, avg_price=self.avg_price, entry_date=self.entry_date, planned_stop=self.planned_stop,
                    setup=self.setup, source=self.source, notes=self.notes)


@dataclass
class Trade:
    date: str
    symbol: str
    side: str                       # BUY / SELL
    qty: float
    price: float
    realised_pnl: Optional[float] = None
    tag: Optional[str] = None
    source: str = 'manual'
    id: Optional[str] = None

    def to_dict(self) -> dict:
        return dict(date=self.date, symbol=self.symbol, side=self.side, qty=self.qty, price=self.price, realised_pnl=self.realised_pnl,
                    tag=self.tag, source=self.source, id=self.id)


@dataclass
class AdapterResult:
    adapter: str
    status: str                     # OK / NOT_CONFIGURED / OFF / AUTH_FAILED / RATE_LIMITED / UNREACHABLE / ERROR / MISSING
    message: str
    items: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    unverified: bool = False

    def brief(self) -> dict:
        d = dict(adapter=self.adapter, status=self.status, message=self.message, n=len(self.items))
        if self.warnings:
            d['warnings'] = list(self.warnings)
        if self.unverified:
            d['unverified'] = UNVERIFIED
        return d


# ---------------------------------------------------------------- row validation
def clean_symbol(s) -> Optional[str]:
    if s is None:
        return None
    s = str(s).strip().upper()
    if not s:
        return None
    return SERIES_SUFFIX.sub('', s)


def position_from_row(row: dict, source: str):
    """(Position | None, [warnings]) from one dict. A row without a usable symbol / qty / avg price is rejected with a reason."""
    w = []
    sym = clean_symbol(row.get('symbol'))
    qty, avg = C.num(row.get('qty')), C.num(row.get('avg_price'))
    if not sym:
        return None, ['row has no symbol']
    if qty is None or qty <= 0:
        return None, [f'{sym}: qty missing or not positive - skipped']
    if avg is None or avg <= 0:
        return None, [f'{sym}: avg_price missing or not positive - skipped']
    ed = None
    if row.get('entry_date') not in (None, ''):
        ed = C.isodate(row.get('entry_date'))
        if ed is None:
            w.append(f'{sym}: entry_date {row.get("entry_date")!r} is not a date - set to None')
    stop = C.num(row.get('planned_stop'))
    if row.get('planned_stop') not in (None, '') and stop is None:
        w.append(f'{sym}: planned_stop {row.get("planned_stop")!r} is not a number - set to None')
    if stop is not None and stop <= 0:
        w.append(f'{sym}: planned_stop must be positive - set to None'); stop = None
    setup = row.get('setup') or None
    notes = row.get('notes') or None
    p = Position(symbol=sym, qty=qty, avg_price=avg, entry_date=ed, planned_stop=stop, setup=str(setup).upper() if setup else None,
                 source=str(row.get('source') or source), notes=notes)
    return p, w


def finish_warnings(p: Position) -> Position:
    """The missing-field warnings the owner must act on (entry date and stop drive every copilot number)."""
    if p.entry_date is None:
        p.warnings.append(f'{p.symbol}: no entry_date - days held, MAE / MFE and the shakeout time box cannot be measured; add it to positions.json')
    if p.planned_stop is None:
        p.warnings.append(f'{p.symbol}: no planned_stop - R, the catastrophic stop and the trading-stop rule fall back to a derived level; add the real stop')
    return p


# ---------------------------------------------------------------- (a) manual
def load_manual(path: Optional[str] = None) -> AdapterResult:
    path = path or C.POSITIONS_JSON
    if not os.path.exists(path):
        return AdapterResult('manual', 'MISSING', f'{os.path.basename(path)} does not exist (copy positions.example.json to positions.json and edit it)')
    try:
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
    except (OSError, ValueError) as e:
        return AdapterResult('manual', 'ERROR', f'{os.path.basename(path)} is not valid JSON ({type(e).__name__}); nothing loaded')
    rows = doc.get('positions') if isinstance(doc, dict) else doc
    if not isinstance(rows, list):
        return AdapterResult('manual', 'ERROR', f'{os.path.basename(path)} has no "positions" list; nothing loaded')
    items, warns, seen = [], [], set()
    for r in rows:
        if not isinstance(r, dict):
            warns.append('a non-object entry in positions was skipped'); continue
        p, w = position_from_row(r, 'manual')
        warns += w
        if p is None:
            continue
        if p.symbol in seen:
            warns.append(f'{p.symbol}: listed twice in positions.json - the second entry was skipped'); continue
        seen.add(p.symbol)
        items.append(finish_warnings(p))
    return AdapterResult('manual', 'OK', f'{len(items)} position(s) from {os.path.basename(path)}', items, warns)


# ---------------------------------------------------------------- (b) Zerodha holdings CSV
_ALIASES = {
    'symbol': ('instrument', 'symbol', 'tradingsymbol'),
    'qty': ('qty', 'quantity', 'quantityavailable', 'totalqty'),
    'avg_price': ('avgcost', 'averageprice', 'avgprice', 'averagecost', 'avgcostprice'),
}


def _norm(h: str) -> str:
    return re.sub(r'[^a-z]', '', h.lower())


def parse_zerodha_csv(source) -> tuple:
    """(positions, warnings) from a Zerodha holdings export: a path or the CSV text. Unknown fields stay None, with a warning."""
    if os.path.exists(str(source)):
        with open(source, encoding='utf-8-sig', errors='replace', newline='') as fh:
            text = fh.read()
    else:
        text = str(source)
    rdr = csv.reader(io.StringIO(text))
    header = None
    rows = []
    for rec in rdr:
        if header is None:
            norm = [_norm(x) for x in rec]
            if any(n in _ALIASES['symbol'] for n in norm) and any(n in _ALIASES['qty'] for n in norm):
                header = norm
            continue
        if rec and any(x.strip() for x in rec):
            rows.append(rec)
    if header is None:
        return [], ['no header row with Instrument and Qty. found - is this a Zerodha holdings export?']
    ix = {}
    for key, names in _ALIASES.items():
        for n in names:
            if n in header:
                ix[key] = header.index(n); break
    warns, out = [], []
    if 'avg_price' not in ix:
        return [], ['no "Avg. cost" column found - cannot import']
    for rec in rows:
        get = lambda k: rec[ix[k]] if k in ix and ix[k] < len(rec) else None   # noqa: E731
        row = dict(symbol=get('symbol'), qty=get('qty'), avg_price=get('avg_price'))
        p, w = position_from_row(row, 'zerodha_csv')
        warns += w
        if p is not None:
            out.append(p)
    return out, warns


def import_zerodha(csv_path: str, out: Optional[str] = None, prune: bool = False, dry_run: bool = False) -> dict:
    """Merge a Zerodha holdings CSV into positions.json. Owner-entered entry_date / planned_stop / setup / notes are kept; qty and avg_price come
    from the CSV; symbols in the file but not in the CSV are kept (warning) unless prune=True. Returns a summary dict (also printed by the CLI)."""
    out = out or C.POSITIONS_JSON
    imported, warns = parse_zerodha_csv(csv_path)
    existing = C.load_json(out, None)
    old_rows = (existing.get('positions') if isinstance(existing, dict) else existing) if existing is not None else []
    if not isinstance(old_rows, list):
        return dict(ok=False, message=f'{out} exists but has no positions list; not touching it', warnings=warns)
    old = {}
    for r in old_rows:
        if isinstance(r, dict) and clean_symbol(r.get('symbol')):
            old[clean_symbol(r['symbol'])] = r
    merged, added, updated, kept = [], [], [], []
    seen = set()
    for p in imported:
        seen.add(p.symbol)
        prev = old.get(p.symbol)
        row = p.to_dict()
        if prev:
            for k in ('entry_date', 'planned_stop', 'setup', 'notes'):
                if prev.get(k) not in (None, ''):
                    row[k] = prev[k]
            row['source'] = 'zerodha_csv' if prev.get('source') in (None, 'zerodha_csv') else f"{prev.get('source')}+zerodha_csv"
            updated.append(p.symbol)
        else:
            added.append(p.symbol)
        if not row.get('entry_date'):
            warns.append(f'{p.symbol}: entry_date unknown - the CSV does not carry it; add it to positions.json')
        if not row.get('planned_stop'):
            warns.append(f'{p.symbol}: planned_stop unknown - add your real stop to positions.json')
        merged.append(row)
    for sym, r in old.items():
        if sym in seen:
            continue
        if prune:
            warns.append(f'{sym}: not in the CSV - removed (--prune)')
        else:
            merged.append(r); kept.append(sym)
            warns.append(f'{sym}: in positions.json but not in the CSV - kept; remove it if you sold it (or re-run with --prune)')
    doc = dict(version=1, updated=C.now_iso(), positions=merged)
    if not dry_run and imported:
        C.write_json(out, doc)
    return dict(ok=bool(imported), path=out, written=bool(imported) and not dry_run, imported=len(imported), added=added, updated=updated,
                kept_not_in_csv=kept, warnings=warns)


# ---------------------------------------------------------------- (c) Dhan
_DH_CACHE: list = []


def _load_dhan_history():
    """chartforge/tools/dhan_history.py loaded by path (its load_env / ENV_PATH are the repo's one Dhan convention); None when absent."""
    if _DH_CACHE:
        return _DH_CACHE[0]
    p = os.path.join(C.KG, 'chartforge', 'tools', 'dhan_history.py')
    mod = None
    if os.path.exists(p):
        try:
            sp = importlib.util.spec_from_file_location('dhan_history_w6', p)
            mod = importlib.util.module_from_spec(sp)
            sp.loader.exec_module(mod)
        except Exception:       # noqa: BLE001  a broken sibling script must not take the positions source down
            mod = None
    _DH_CACHE.append(mod)
    return mod


def _read_env(path: str) -> dict:
    dh = _load_dhan_history()
    if dh is not None and hasattr(dh, 'load_env'):
        from pathlib import Path
        return dh.load_env(Path(path))
    out = {}
    try:
        for line in open(path, encoding='utf-8', errors='replace'):
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


class DhanAdapter:
    """Holdings + positions + tradebook from Dhan. Fails closed: no credentials -> NOT_CONFIGURED and no network call.
    `opener` (a urlopen look-alike) and `env_path` exist so tests never touch the network or the real .env."""

    def __init__(self, env_path: Optional[str] = None, opener=None, base_url: str = DHAN_BASE, environ: Optional[dict] = None):
        self.env_path = env_path or C.ENV_PATH
        self._open = opener or urllib.request.urlopen
        self.base = base_url.rstrip('/')
        self._environ = os.environ if environ is None else environ

    # -- credentials (never printed)
    def _creds(self):
        env = _read_env(self.env_path)
        cid = self._environ.get('DHAN_CLIENT_ID') or env.get('DHAN_CLIENT_ID') or ''
        tok = self._environ.get('DHAN_ACCESS_TOKEN') or env.get('DHAN_ACCESS_TOKEN') or ''
        return (cid, tok) if (cid and tok) else None

    def configured(self) -> bool:
        return self._creds() is not None

    def not_configured(self) -> AdapterResult:
        return AdapterResult('dhan', 'NOT_CONFIGURED',
                             'Dhan is not set up. Put DHAN_CLIENT_ID and DHAN_ACCESS_TOKEN in koreanguy/.env (one or both are empty or missing). '
                             'Until then positions come from positions.json only. Nothing was sent to Dhan.', unverified=True)

    # -- one GET
    def _get(self, path: str):
        """(status, json | None, message). status: OK / AUTH_FAILED / RATE_LIMITED / UNREACHABLE / ERROR. The token never enters a message."""
        cr = self._creds()
        if cr is None:
            return 'NOT_CONFIGURED', None, 'no credentials'
        cid, tok = cr
        req = urllib.request.Request(self.base + path, headers={'access-token': tok, 'client-id': cid, 'Accept': 'application/json',
                                                                 'Content-Type': 'application/json'}, method='GET')
        try:
            with self._open(req, timeout=DHAN_TIMEOUT) as res:
                body = res.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                return 'AUTH_FAILED', None, "Dhan rejected the credentials (HTTP %d). Double-click 'Dhan Login.cmd' (PIN + 6-digit authenticator code)." % e.code
            if e.code == 429:
                return 'RATE_LIMITED', None, 'Dhan rate limit (HTTP 429); try again in a minute.'
            return 'ERROR', None, f'Dhan returned HTTP {e.code} for {path.split("/")[1] if "/" in path else path}.'
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return 'UNREACHABLE', None, f'Dhan could not be reached ({type(e).__name__}).'
        try:
            return 'OK', json.loads(body), 'ok'
        except ValueError:
            return 'ERROR', None, 'Dhan answered with something that is not JSON.'

    @staticmethod
    def _rows(data) -> list:
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict):
            for k in ('data', 'holdings', 'positions', 'trades'):
                if isinstance(data.get(k), list):
                    return [x for x in data[k] if isinstance(x, dict)]
        return []

    # -- endpoints (Unverified)
    def holdings(self) -> AdapterResult:
        """GET /v2/holdings -> delivery holdings. UNVERIFIED field names: tradingSymbol, totalQty, avgCostPrice."""
        if not self.configured():
            return self.not_configured()
        st, data, msg = self._get('/holdings')
        if st != 'OK':
            return AdapterResult('dhan', st, msg, unverified=True)
        items = []
        for r in self._rows(data):
            sym = clean_symbol(r.get('tradingSymbol') or r.get('symbol'))
            qty = C.num(r.get('totalQty') if r.get('totalQty') is not None else r.get('quantity'))
            avg = C.num(r.get('avgCostPrice') if r.get('avgCostPrice') is not None else r.get('avgPrice'))
            if sym and qty and qty > 0 and avg and avg > 0:
                items.append(dict(symbol=sym, qty=qty, avg_price=avg, kind='holding'))
        return AdapterResult('dhan', 'OK', f'{len(items)} holding(s) from Dhan', items, unverified=True)

    def positions(self) -> AdapterResult:
        """GET /v2/positions -> open positions. Only CNC (delivery) longs count as swing positions. UNVERIFIED: netQty, productType, buyAvg / costPrice."""
        if not self.configured():
            return self.not_configured()
        st, data, msg = self._get('/positions')
        if st != 'OK':
            return AdapterResult('dhan', st, msg, unverified=True)
        items, warns, skipped = [], [], 0
        for r in self._rows(data):
            sym = clean_symbol(r.get('tradingSymbol') or r.get('symbol'))
            net = C.num(r.get('netQty'))
            prod = str(r.get('productType') or '').upper()
            if not sym or not net or net <= 0:
                continue
            if prod not in ('CNC', 'MTF', ''):
                skipped += 1; continue
            avg = C.num(r.get('buyAvg') if r.get('buyAvg') is not None else r.get('costPrice'))
            if avg and avg > 0:
                items.append(dict(symbol=sym, qty=net, avg_price=avg, kind='position'))
        if skipped:
            warns.append(f'{skipped} non-delivery position(s) (intraday / margin) ignored')
        return AdapterResult('dhan', 'OK', f'{len(items)} open delivery position(s) from Dhan', items, warns, unverified=True)

    def tradebook(self, from_date: str, to_date: str) -> AdapterResult:
        """GET /v2/trades/{from}/{to}/{page} -> executed trades (page 0, 1, ...). UNVERIFIED: transactionType, tradedQuantity, tradedPrice, exchangeTime."""
        if not self.configured():
            return self.not_configured()
        trades, page = [], 0
        while page < DHAN_MAX_PAGES:
            st, data, msg = self._get(f'/trades/{from_date}/{to_date}/{page}')
            if st != 'OK':
                return AdapterResult('dhan', st, msg, trades, unverified=True)
            rows = self._rows(data)
            if not rows:
                break
            for r in rows:
                sym = clean_symbol(r.get('tradingSymbol') or r.get('symbol'))
                side = str(r.get('transactionType') or r.get('side') or '').upper()
                qty, px = C.num(r.get('tradedQuantity')), C.num(r.get('tradedPrice'))
                day = C.isodate(r.get('exchangeTime') or r.get('createTime') or r.get('updateTime'))
                if not (sym and side in ('BUY', 'SELL') and qty and qty > 0 and px and px > 0 and day):
                    continue
                tid = r.get('exchangeTradeId') or r.get('orderId')
                trades.append(Trade(date=day, symbol=sym, side=side, qty=qty, price=px, source='dhan', id=f'dhan:{tid}' if tid else None))
            page += 1
        return AdapterResult('dhan', 'OK', f'{len(trades)} trade(s) from Dhan {from_date}..{to_date}', trades, unverified=True)

    def probe(self, from_date: str, to_date: str) -> dict:
        """Verification aid: for each endpoint, the outcome and the FIELD NAMES of the first record. Never prints a value."""
        if not self.configured():
            return dict(status='NOT_CONFIGURED', message=self.not_configured().message)
        out = {}
        for name, path in (('holdings', '/holdings'), ('positions', '/positions'), ('trades', f'/trades/{from_date}/{to_date}/0')):
            st, data, msg = self._get(path)
            rows = self._rows(data) if st == 'OK' else []
            out[name] = dict(status=st, message=None if st == 'OK' else msg, n=len(rows), fields=sorted(rows[0].keys()) if rows else [])
        return out


# ---------------------------------------------------------------- the one interface
def merge_sources(manual: AdapterResult, dhan_hold: Optional[AdapterResult], dhan_pos: Optional[AdapterResult]) -> tuple:
    """(positions, warnings). See the module doc for the authority split."""
    warns = list(manual.warnings)
    by = {p.symbol: p for p in manual.items}
    live = {}
    for res in (dhan_hold, dhan_pos):
        if res is None or res.status != 'OK':
            continue
        for it in res.items:
            if it['symbol'] in live:       # settled holding + today's unsettled CNC buy of the same name: combine qty, weighted average cost
                a = live[it['symbol']]
                q = a['qty'] + it['qty']
                a['avg_price'] = (a['qty'] * a['avg_price'] + it['qty'] * it['avg_price']) / q
                a['qty'] = q
            else:
                live[it['symbol']] = dict(it)
    if dhan_hold is None and dhan_pos is None:
        return list(manual.items), warns
    ok = any(r is not None and r.status == 'OK' for r in (dhan_hold, dhan_pos))
    if not ok:
        return list(manual.items), warns
    out = []
    for sym, it in live.items():
        m = by.get(sym)
        if m is None:
            p = Position(symbol=sym, qty=it['qty'], avg_price=round(it['avg_price'], 4), source='dhan')
            out.append(finish_warnings(p))
            continue
        if abs(m.qty - it['qty']) > 1e-9 or abs(m.avg_price - it['avg_price']) > 0.005 * m.avg_price:
            warns.append(f'{sym}: Dhan says {it["qty"]:g} @ {it["avg_price"]:.2f}, positions.json says {m.qty:g} @ {m.avg_price:.2f} - Dhan used for qty and price')
        out.append(Position(symbol=sym, qty=it['qty'], avg_price=round(it['avg_price'], 4), entry_date=m.entry_date, planned_stop=m.planned_stop,
                            setup=m.setup, source='manual+dhan', notes=m.notes, warnings=list(m.warnings)))
    for sym, m in by.items():
        if sym not in live:
            m = Position(**{**m.__dict__, 'warnings': list(m.warnings)})
            m.warnings.append(f'{sym}: not in Dhan holdings or positions - sold, or held at another broker; kept from positions.json')
            warns.append(m.warnings[-1])
            out.append(m)
    return out, warns


def load_positions_with_status(manual_path: Optional[str] = None, dhan='auto', dhan_adapter: Optional[DhanAdapter] = None) -> tuple:
    """(positions, status dict). dhan: 'auto' (use Dhan when credentials exist), 'off' (never touch Dhan) or 'require' (NOT_CONFIGURED is reported
    but manual positions are still returned - the status says so)."""
    manual = load_manual(manual_path)
    status = dict(manual=manual.brief())
    hold = pos = None
    if dhan == 'off':
        status['dhan'] = dict(adapter='dhan', status='OFF', message='Dhan not queried (disabled for this run).', n=0)
    else:
        ad = dhan_adapter or DhanAdapter()
        if not ad.configured():
            status['dhan'] = ad.not_configured().brief()
        else:
            hold, pos = ad.holdings(), ad.positions()
            bad = [r for r in (hold, pos) if r.status != 'OK']
            if bad:
                status['dhan'] = bad[0].brief()
                hold = pos = None
            else:
                status['dhan'] = dict(adapter='dhan', status='OK', message=f'{len(hold.items)} holding(s), {len(pos.items)} open delivery position(s)',
                                      n=len(hold.items) + len(pos.items), unverified=UNVERIFIED, warnings=pos.warnings)
    positions, warns = merge_sources(manual, hold, pos)
    status['warnings'] = warns
    status['n_positions'] = len(positions)
    return positions, status


def load_positions(manual_path: Optional[str] = None, dhan='auto', dhan_adapter: Optional[DhanAdapter] = None) -> list:
    """THE interface: the owner's open positions. See load_positions_with_status for the adapter outcomes."""
    return load_positions_with_status(manual_path, dhan, dhan_adapter)[0]


# ---------------------------------------------------------------- trades log
def _trade_from_row(r: dict):
    sym = clean_symbol(r.get('symbol'))
    side = str(r.get('side') or '').upper()
    day = C.isodate(r.get('date'))
    qty, px = C.num(r.get('qty')), C.num(r.get('price'))
    if not (sym and side in ('BUY', 'SELL') and day and qty and qty > 0 and px and px > 0):
        return None
    return Trade(date=day, symbol=sym, side=side, qty=qty, price=px, realised_pnl=C.num(r.get('realised_pnl')), tag=(str(r['tag']).lower() if r.get('tag') else None),
                 source=str(r.get('source') or 'manual'), id=r.get('id'))


def load_trades(path: Optional[str] = None) -> tuple:
    """(trades sorted by date, warnings). A bad line is skipped with a warning, never fatal."""
    path = path or C.TRADES_JSONL
    out, warns, bad = [], [], 0
    for r in C.read_jsonl(path):
        t = _trade_from_row(r)
        if t is None:
            bad += 1
        else:
            out.append(t)
    bad += C.READ_ERRORS.get(path, 0)
    if bad:
        warns.append(f'{bad} unreadable line(s) in {os.path.basename(path)} were skipped')
    out.sort(key=lambda t: t.date)
    return out, warns


def append_trade(date: str, symbol: str, side: str, qty, price, realised_pnl=None, tag=None, source: str = 'manual', path: Optional[str] = None,
                 trade_id: Optional[str] = None) -> Trade:
    t = _trade_from_row(dict(date=date, symbol=symbol, side=side, qty=qty, price=price, realised_pnl=realised_pnl, tag=tag, source=source, id=trade_id))
    if t is None:
        raise ValueError('trade needs a date, a symbol, side BUY/SELL, a positive qty and a positive price')
    C.append_jsonl(path or C.TRADES_JSONL, t.to_dict())
    return t


def sync_dhan_trades(adapter: DhanAdapter, from_date: str, to_date: str, path: Optional[str] = None) -> dict:
    """Append Dhan tradebook rows not already in trades.jsonl (de-duplicated on id). UNVERIFIED endpoint."""
    path = path or C.TRADES_JSONL
    res = adapter.tradebook(from_date, to_date)
    if res.status != 'OK':
        return dict(ok=False, status=res.status, message=res.message, added=0)
    have = {t.id for t in load_trades(path)[0] if t.id}
    added = 0
    for t in res.items:
        if t.id and t.id in have:
            continue
        C.append_jsonl(path, t.to_dict()); added += 1
        if t.id:
            have.add(t.id)
    return dict(ok=True, status='OK', message=res.message, added=added, skipped_duplicates=len(res.items) - added, unverified=UNVERIFIED)


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='W6 positions source (manual file, Zerodha CSV import, Dhan API)')
    ap.add_argument('--list', action='store_true', help='print the merged positions and each adapter status')
    ap.add_argument('--import-zerodha', metavar='CSV', help='merge a Zerodha holdings CSV into positions.json')
    ap.add_argument('--out', help='positions.json path for --import-zerodha (default: design/data/positions/positions.json)')
    ap.add_argument('--prune', action='store_true', help='with --import-zerodha: drop positions not in the CSV')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--positions', help='manual positions.json path for --list')
    ap.add_argument('--dhan', choices=('auto', 'off'), default='auto')
    ap.add_argument('--env-file', help='.env path (default koreanguy/.env)')
    ap.add_argument('--dhan-status', action='store_true', help='are Dhan credentials present? (no network call)')
    ap.add_argument('--dhan-probe', action='store_true', help='call the three Dhan endpoints once; print status and field NAMES only')
    ap.add_argument('--sync-dhan-trades', action='store_true', help='append Dhan tradebook rows to trades.jsonl (Unverified)')
    ap.add_argument('--from', dest='from_date'); ap.add_argument('--to', dest='to_date')
    ap.add_argument('--trades', help='trades.jsonl path')
    ap.add_argument('--add-trade', nargs=5, metavar=('DATE', 'SYMBOL', 'SIDE', 'QTY', 'PRICE'))
    ap.add_argument('--pnl', type=float); ap.add_argument('--tag')
    a = ap.parse_args(argv)
    adapter = DhanAdapter(env_path=a.env_file)
    if a.dhan_status:
        print(json.dumps(dict(configured=adapter.configured(), env_file=adapter.env_path, note='credential values are never printed'), indent=1))
        return 0
    if a.dhan_probe:
        today = dt.date.today()
        print(json.dumps(adapter.probe(a.from_date or (today - dt.timedelta(days=30)).isoformat(), a.to_date or today.isoformat()), indent=1))
        return 0
    if a.import_zerodha:
        res = import_zerodha(a.import_zerodha, out=a.out, prune=a.prune, dry_run=a.dry_run)
        print(json.dumps(res, indent=1))
        return 0 if res.get('ok') else 1
    if a.add_trade:
        d, s, side, q, p = a.add_trade
        t = append_trade(d, s, side, q, p, realised_pnl=a.pnl, tag=a.tag, path=a.trades)
        print('appended', json.dumps(t.to_dict()))
        return 0
    if a.sync_dhan_trades:
        today = dt.date.today()
        print(json.dumps(sync_dhan_trades(adapter, a.from_date or (today - dt.timedelta(days=30)).isoformat(), a.to_date or today.isoformat(), a.trades), indent=1))
        return 0
    pos, st = load_positions_with_status(a.positions, a.dhan, adapter)
    print(json.dumps(dict(positions=[p.to_dict() for p in pos], status=st), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
