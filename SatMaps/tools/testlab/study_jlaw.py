"""J Law "multiple edge" dynamic study - BUILD ONLY (design/agent_briefs/jlaw_edges_task.md, Part B).

OWNER RULE (2026-10-26): tests run LAST, after the build. This script is written and pre-registered but its
real-data outcomes are NOT computed here unless an operator deliberately passes --final.

    --dry-run      count historical candidate events per cell. NO outcomes, no R, no status. Safe to run.
    --preregister  freeze the cell list + pass bars from the dry-run counts into a registration file.
    --final        (NOT RUN NOW) resolve outcomes with snipe_ledger.resolve_trade, run grid.run_grid, and write
                   results.json / REPORT.md / a promotion PROPOSAL. Requires the registration to match this file.

Event set (the same rules as production, replayed per session):
  * LEADER_PULLBACK  snipes.scan() on every session, candidates that carry a plan (ACT/STALK), fresh entries only
                     (the ledger's 5-session per-symbol cooldown; repeats are counted but not used).
  * UR_PULLBACK      archetypes.ur_signal() at every reclaim bar of a liquid name (the TRIGGER_READY day).

Entry = the trigger close, stop = the rule's own stop, outcome = snipe_ledger.resolve_trade (costs included),
reported for both the time3 and the hold5 rules. Conditioning, FDR, EB shrinkage, walk-forward and the holdout
are tools/testlab/grid.py's; this module only supplies events, axes and the delta-between-cells estimator.

Display-only shortcuts (documented, never selection):
  snipes.footprint() and snipes._bhav_day() are stubbed to None/{} - both feed display fields only (the reclaim
  trigger and the footprint strip), and each would re-read bhavcopy files for every candidate of every session.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))

import numpy as np

import archetypes as ARCH
import jlaw_edges as JE
import regime as RGM
import snipe_ledger as LEDGER
import snipes as SN
import theme_tells as TT
from tools.testlab import grid as GRID
from tools.testlab import promote as PROMOTE
from tools.testlab import prereg as PREREG

STUDY_DIR = ROOT / "design" / "data" / "jlaw_study"
REGISTRATION_PATH = STUDY_DIR / "jlaw_edges_study.json"
DRYRUN_PATH = STUDY_DIR / "dryrun.json"
RESULTS_PATH = STUDY_DIR / "results.json"
REPORT_PATH = STUDY_DIR / "REPORT.md"
PROPOSAL_PATH = STUDY_DIR / "jlaw_edges_PROPOSAL.json"

WINDOW_START = "2024-10-28"
SESSIONS = 800             # panel rows loaded; covers 2024-10-28..2026-10-26 with >= 260 warmup sessions
COOLDOWN = 5               # the ledger's fresh-entry cooldown (snipe_ledger.COOLDOWN)
MIN_N = 30                 # a cell must reach this many events to be declared at all
THREE_WAY_N = 30           # a 3-way cell is declared only when its parent pair reaches this many events
BOOTS = 1000
SEED = 0
EXIT_RULES = ("time3", "hold5")
ROUND_TRIP_REACH = 0.7     # "reached +0.7R ..."
ROUND_TRIP_LOSS = -1.0     # "... then -1R"
CATALYST_FEEDS = (ROOT / "design" / "data" / "feeds" / "ep_earnings_merged.jsonl",
                  ROOT / "design" / "data" / "feeds" / "announcements.jsonl")

# edge -> (axis name, present level, absent level). 'na' rows never enter that edge's cells.
EDGES = {
    "confluence": ("e_confluence", "ge3", "le1"),
    "weekly": ("e_weekly", "present", "absent"),
    "momentum": ("e_momentum", "present", "absent"),
    "momentum_catalyst": ("e_momentum_catalyst", "present", "absent"),
    "sympathy": ("e_sympathy", "present", "absent"),
}
CONDITIONING = ("archetype", "regime", "liquidity", "fno")


# ================================================================ axes (pure, module-level, no globals)
def ax_archetype(row):
    return row["archetype"]


def ax_regime(row):
    return row["regime"]


def ax_liquidity(row):
    return row["liquidity"]


def ax_fno(row):
    return row["fno"]


def ax_e_confluence(row):
    return row["e_confluence"]


def ax_e_weekly(row):
    return row["e_weekly"]


def ax_e_momentum(row):
    return row["e_momentum"]


def ax_e_momentum_catalyst(row):
    return row["e_momentum_catalyst"]


def ax_e_sympathy(row):
    return row["e_sympathy"]


AXES = {"archetype": ax_archetype, "regime": ax_regime, "liquidity": ax_liquidity, "fno": ax_fno,
        "e_confluence": ax_e_confluence, "e_weekly": ax_e_weekly, "e_momentum": ax_e_momentum,
        "e_momentum_catalyst": ax_e_momentum_catalyst, "e_sympathy": ax_e_sympathy}


# ================================================================ loading
def load_panel(upto: str):
    """(Panel, {date: regime row}, Market) over the last SESSIONS rows ending at `upto`."""
    frames = RGM.load_frames(upto=upto, sessions=SESSIONS, refresh=False)
    if str(frames["close"].index[-1])[:10] != upto:
        raise ValueError(f"no bars for {upto} (latest {str(frames['close'].index[-1])[:10]})")
    p = RGM.panel(frames, upto=upto, etf=RGM.etf_symbols(), max_rows=None)
    rows = {r["date"]: r for r in RGM.series_from_panel(p)}
    return p, rows, JE.Market.from_panel(p)


def _results_index(upto: str):
    """({date: set(symbols)}, (first, last)) of results filings, or ({}, None) when the feeds are absent."""
    return JE._results_index([str(x) for x in CATALYST_FEEDS], asof=upto)


def _theme_map(p):
    """({sym: theme name}, {sym: [peers]}) from theme_tells membership (the one definition)."""
    try:
        groups, _warn = TT.groups(__import__("cluster_radar").load_taxonomy(), __import__("cluster_radar").load_themes(),
                                  [str(s) for s in p.syms], set(RGM.etf_symbols() or ()))
    except Exception:  # noqa: BLE001  membership is context: a missing taxonomy must not stop a replay
        return {}, {}
    name, peers = {}, {}
    sub = {gid: g for gid, g in groups.items() if g["lens"] == "sub"}
    sup = {gid: g for gid, g in groups.items() if g["lens"] == "super"}
    for lens in (sub, sup):
        for g in lens.values():
            for s in g["members"]:
                name.setdefault(s, g["name"])
                peers.setdefault(s, set()).update(x for x in g["members"] if x != s)
    return name, {k: sorted(v) for k, v in peers.items()}


def liquidity_tier(turn_med_rs_lakh) -> str:
    """Rs Cr buckets from the 20-session median turnover (frame unit is Rs lakh)."""
    if turn_med_rs_lakh is None or not math.isfinite(turn_med_rs_lakh):
        return "unknown"
    cr = turn_med_rs_lakh / 100.0
    return "ge50cr" if cr >= 50.0 else ("10to50cr" if cr >= 10.0 else "lt10cr")


# ================================================================ event replay
def load_opens(p):
    """(sessions x symbols) real OPEN_PRICE aligned to panel `p`, from bhav_store's wide memmaps; None when absent.

    The regime panel carries no opens, so the UR replay used to build its bars with open = close. That made every
    open-based check read a bar that never existed: archetypes.scale_break tests BOTH the close and the open against
    the previous close, and the reclaim bar's own open is what tells a real up-bar from a flat print. Values come
    from bhav_store's `open` field (OPEN_PRICE / OpnPric); a missing store row is NaN, never a guess."""
    import bhav_store as BS
    meta = BS._read_meta()
    if not meta:
        return None
    path = os.path.join(BS.WIDE_DIR, "open.dat")
    if not os.path.exists(path):
        return None
    n, m = len(meta["dates"]), len(meta["symbols"])
    mm = np.memmap(path, dtype="float64", mode="r", shape=(n, m))
    di = {d: i for i, d in enumerate(meta["dates"])}
    si = {s: j for j, s in enumerate(meta["symbols"])}
    rows = np.array([di.get(d, -1) for d in p.dates])
    cols = np.array([si.get(str(s), -1) for s in p.syms])
    out = np.full((len(rows), len(cols)), np.nan)
    r_ok, c_ok = rows >= 0, cols >= 0
    if r_ok.any() and c_ok.any():
        out[np.ix_(r_ok, c_ok)] = np.asarray(mm[np.ix_(rows[r_ok], cols[c_ok])], dtype="float64")
    del mm
    return out


def _opens_source() -> str:
    """What the replay's bars got for an open column: the bhav wide store, or the close fallback."""
    import bhav_store as BS
    ok = bool(BS._read_meta()) and os.path.exists(os.path.join(BS.WIDE_DIR, "open.dat"))
    return "bhav_wide_open" if ok else "close_fallback"


def _scale_breaks(c, o=None):
    """brk[k] = 1 when bar k is an unadjusted split/bonus, exactly archetypes.scale_break's test (close AND open).

    `o` None keeps the old close-only reading for a panel whose store has no opens."""
    prev = c[:-1]
    ok = np.isfinite(prev) & (prev > 0)
    with np.errstate(all="ignore"):
        den = np.where(ok, prev, np.nan)
        rc = c[1:] / den
        ro = None if o is None else o[1:] / den
    bad = (rc <= ARCH.SPLIT_LO) | (rc >= ARCH.SPLIT_HI)
    if ro is not None:
        bad |= (ro <= ARCH.SPLIT_LO) | (ro >= ARCH.SPLIT_HI)
    return np.where(bad, 1, 0)


def _fresh_gate():
    """Per-symbol cooldown identical to snipe_ledger._Fresh: only a fresh entry updates the clock."""
    last = {}

    def check(i, sym):
        prev = last.get(sym)
        if prev is None or i - prev >= COOLDOWN:
            last[sym] = i
            return True
        return False
    return check


def lp_events(p, rows, since, upto, fno, themes):
    """LEADER_PULLBACK candidates from snipes.scan, one pass per session. Returns (one list of event dicts)."""
    SN.footprint = lambda *a, **k: None          # display-only (see module docstring)
    SN._bhav_day = lambda *a, **k: {}            # display-only (see module docstring)
    fresh = _fresh_gate()
    out = []
    pos = {d: i for i, d in enumerate(p.dates)}
    col = {str(s): j for j, s in enumerate(p.syms)}
    for t, d in enumerate(p.dates):
        if d < since or d > upto:
            continue
        reg = rows.get(d) or {}
        if reg.get("state") not in ("FLUSH", "STRIKE", "RECOVERY", "NORMAL"):
            continue
        res = SN.scan(p, t, reg, fno=fno, themes=themes, check_hazards=False)
        for c in res.get("candidates") or []:
            pl = c.get("plan")
            if not pl or c.get("status") not in ("ACT", "STALK"):
                continue
            sym = c["s"]
            j = col.get(sym)
            med = float(np.nanmedian(p.turn[max(0, t - 19):t + 1, j])) if j is not None else None
            out.append(dict(date=d, symbol=sym, archetype="LP", entry=float(pl["entry"]), stop=float(pl["stop"]),
                            regime=reg["state"], fresh=fresh(pos[d], sym), row=t,
                            liquidity=liquidity_tier(med),
                            fno="fno" if (fno and sym.upper() in fno) else "cash",
                            rank=c.get("rank"), adrPct=c.get("adrPct"), theme=c.get("theme")))
    return out


def ur_events(p, since, upto):
    """UR_PULLBACK reclaim-bar triggers on the liquid universe, one symbol at a time (bars built once).

    Bars carry the REAL open from the bhav copy (load_opens): open = close would erase the reclaim bar's own
    open and hide every split/bonus the open ratio catches. `opens` is None only when the store has no open file."""
    pos = {d: i for i, d in enumerate(p.dates)}
    first = pos.get(next((d for d in p.dates if d >= since), p.dates[-1]), 0)
    last = pos.get(upto, len(p.dates) - 1)
    fresh = _fresh_gate()
    out = []
    fno = SN.load_fno()
    opens = load_opens(p)
    liq = np.zeros(p.close.shape, dtype=bool)
    for t in range(len(p.dates)):
        liq[t] = RGM.liquid_row(p, t)
    dates = p.dates
    for j, sym in enumerate(p.syms):
        c = p.close[:, j]
        if not np.isfinite(c).any():
            continue
        v = None if p.turn is None else np.where(np.isfinite(c) & (c > 0), p.turn[:, j] * 1e5 / c, np.nan)
        if v is None or not np.isfinite(v).any():
            continue
        o = c if opens is None else opens[:, j]
        try:
            b = ARCH.Bars(str(sym), dates, o, p.high[:, j], p.low[:, j], c, v, t=p.turn[:, j])
        except Exception:  # noqa: BLE001  a single unusable column must not stop the replay
            continue
        sma, lag = b.sma50, ARCH.UR_SMA_LAG
        uptrend = np.zeros(b.n, dtype=bool)
        if b.n > lag:
            # uptrend[i] = close above SMA50 and SMA50 above its own value `lag` sessions earlier
            uptrend[lag:] = (np.isfinite(sma[lag:]) & np.isfinite(sma[:-lag]) & np.isfinite(c[lag:])
                             & (c[lag:] > sma[lag:]) & (sma[lag:] > sma[:-lag]))
        # prefix count of scale breaks (archetypes.scale_break: close AND open vs the previous close): one pass,
        # not one scan per candidate. brk[k] = flag on bar k; cum[k] = flags among bars 0..k-1, so breaks in
        # [lo, t] = cum[t + 1] - cum[lo].
        brk = np.concatenate([[0], _scale_breaks(c, None if opens is None else opens[:, j])])
        cum = np.concatenate([[0], np.cumsum(brk)])
        for t in np.where(uptrend)[0]:
            if t < first or t > last or not liq[t, j]:
                continue
            if t < 60:
                continue
            lo = max(1, t - 260)
            if cum[int(t) + 1] - cum[lo] > 0:
                continue
            sig = ARCH.ur_signal(b, t)
            if not sig or not sig.get("ok"):
                continue
            is_fresh = fresh(int(t), str(sym))
            out.append(dict(date=dates[t], symbol=str(sym), archetype="UR", entry=float(sig["entry"]),
                            stop=float(sig["stop"]), regime=None, fresh=is_fresh, row=int(t),
                            liquidity=liquidity_tier(float(np.nanmedian(p.turn[max(0, t - 19):t + 1, j]))),
                            fno="fno" if (fno and str(sym).upper() in fno) else "cash",
                            rank=None, adrPct=None, theme=None))
    return out


def annotate(events, m: JE.Market, rows, results, coverage, theme_peers):
    """Attach the five edge readings (as-of the event date, no lookahead). Fills row['regime'] for UR too."""
    pos = {d: i for i, d in enumerate(m.dates)}
    for e in events:
        t = pos.get(e["date"])
        sym = e["symbol"]
        if t is None:
            e["_drop"] = "no panel row"
            continue
        if not e.get("regime"):
            e["regime"] = (rows.get(e["date"]) or {}).get("state") or "UNKNOWN"
        if e["regime"] not in ("FLUSH", "STRIKE", "RECOVERY", "NORMAL"):
            e["_drop"] = "regime unknown"
            continue
        conf = JE.confluence(m, sym, t)
        wk = JE.weekly_support(m, sym, t)
        mom = JE.momentum_first(m, sym, t, results=results, coverage=coverage)
        symp = JE.sympathy(m, sym, t, peers=theme_peers.get(sym, ()), catalysts=results)
        e["confluenceCount"] = conf.get("count")
        e["e_confluence"] = JE.confluence_band(conf.get("count"))
        # "could not be computed" is 'na', never 'absent': an untestable event must not fill the control group
        e["e_weekly"] = "present" if wk.get("present") else ("absent" if wk.get("available") else "na")
        e["e_momentum"] = "present" if mom.get("present") else ("absent" if mom.get("available") else "na")
        e["e_momentum_catalyst"] = ("present" if (mom.get("present") and mom.get("catalyst") is True)
                                    else "absent" if (mom.get("present") and mom.get("catalyst") is False)
                                    else "na")
        e["e_sympathy"] = "present" if symp.get("present") else ("absent" if symp.get("available") else "na")
        e["catalystKnown"] = mom.get("catalyst") is not None
        e["sympathyPeer"] = symp.get("peer")
    return events


def replay(upto, since=WINDOW_START):
    """Full event set for the window, annotated. Returns (events, context dict)."""
    p, rows, m = load_panel(upto)
    top = p.dates[-1]
    fno = SN.load_fno()
    _names, peers = _theme_map(p)
    results, coverage = _results_index(upto)
    lp = lp_events(p, rows, since, top, fno, {s: n for s, n in _names.items()})
    ur = ur_events(p, since, top)
    events = annotate(lp + ur, m, rows, results, coverage, peers)
    ctx = dict(upto=top, panelRows=len(p.dates), panelSyms=len(p.syms),
               resultsFrom=coverage[0] if coverage else None, resultsTo=coverage[1] if coverage else None,
               fno=bool(fno), themeMembers=len(peers), opens=_opens_source())
    return events, ctx


# ================================================================ cells
def _study_set(events):
    """The counted set: a classified event that is a FRESH entry (snipe_ledger's 5-session cooldown)."""
    return [e for e in events if not e.get("_drop") and e.get("fresh")]


def cell_counts(events):
    """{(edge, axis, level): {'present': n, 'absent': n}} over usable events, plus the 3-way pairs."""
    two, three = {}, {}
    live = _study_set(events)
    for edge, (axis, present, absent) in EDGES.items():
        for e in live:
            lv = e.get(axis)
            if lv not in (present, absent):
                continue
            for ax in CONDITIONING:
                key = (edge, ax, e[ax])
                blk = two.setdefault(key, {"present": 0, "absent": 0})
                blk["present" if lv == present else "absent"] += 1
            key = (edge, e["archetype"], e["regime"])
            blk = three.setdefault(key, {"present": 0, "absent": 0})
            blk["present" if lv == present else "absent"] += 1
    return two, three


def _cell_is_funded(present, absent, floor):
    """Declared only when EACH side carries MIN_N events and together they reach `floor`.

    A cell with 30 present and 4 absent cannot be compared, so it is not declared at all: the brief's minimum
    sample applies to the two groups the delta is computed from, not to their sum."""
    return present + absent >= floor and min(present, absent) >= MIN_N


def declared_cells(two, three):
    """Cells for grid.py: conditioning axes first, the edge axis LAST so the parent pools both sides.

    A 2-way cell is declared for every level whose two sides reach MIN_N events together; a 3-way cell only
    when the archetype x regime pair already holds >= THREE_WAY_N events for that edge. Sizing a cell from
    event COUNTS (never outcomes) is the one thing the dry run is allowed to inform."""
    cells = []
    for (edge, ax, level), blk in sorted(two.items()):
        axis, present, absent = EDGES[edge]
        if not _cell_is_funded(blk["present"], blk["absent"], MIN_N):
            continue
        cells.append(((ax, level), (axis, present)))
        cells.append(((ax, level), (axis, absent)))
    for (edge, arch, reg), blk in sorted(three.items()):
        axis, present, absent = EDGES[edge]
        if not _cell_is_funded(blk["present"], blk["absent"], THREE_WAY_N):
            continue
        cells.append((("archetype", arch), ("regime", reg), (axis, present)))
        cells.append((("archetype", arch), ("regime", reg), (axis, absent)))
    return [c for c in dict.fromkeys(cells)]


def _prereg_protocol(window_end):
    return dict(
        experiment="jlaw_edges", owner_rule="tests run last; outcomes only under --final",
        edges={k: dict(axis=v[0], present=v[1], absent=v[2]) for k, v in EDGES.items()},
        conditioning=list(CONDITIONING), three_way_min_n=THREE_WAY_N, min_n=MIN_N,
        holdout_months=4, holdout_start=GRID.holdout_start(window_end),
        exit_rules=list(EXIT_RULES), entry="trigger close", costs="snipe_ledger COST_BUY/COST_SELL",
        round_trip=dict(reach_r=ROUND_TRIP_REACH, loss_r=ROUND_TRIP_LOSS),
        catalyst_note="results feeds cover 2021-06-01..upto (NSE announcements + board-meeting backfill, Earnings Pulse from 2026); catalyst is 'na', never false, outside it",
        no_tuning="no threshold changes after outcomes are seen",
    )


def build_config(window_end, cells, boots=BOOTS):
    return GRID.GridConfig(window_start=WINDOW_START, window_end=window_end, cells=tuple(cells),
                           bars=GRID.PassBars(min_n=100, thin_n=MIN_N, fdr=.10, cvar_floor_r=None),
                           min_train_dates=60, test_dates=20, boots=boots, seed=SEED)


def registration_record(window_end, cells, boots=BOOTS):
    return GRID.registration_record(AXES, build_config(window_end, cells, boots))


def preregister(force=False):
    """Freeze the cells declared by the dry run. Refuses to touch a live registry or to overwrite."""
    if not DRYRUN_PATH.exists():
        raise SystemExit("run --dry-run first: the cell list is sized from event counts, never from outcomes")
    doc = json.loads(DRYRUN_PATH.read_text(encoding="utf-8"))
    # Re-derive the cell list from the recorded COUNTS so the funding rule is applied once, at freeze time.
    two = {tuple(k.split("|")): v for k, v in (doc.get("cellCounts") or {}).items()}
    three = {tuple(k.split("|")): v for k, v in (doc.get("threeWay") or {}).items()}
    cells = declared_cells(two, three) if two else [tuple(tuple(pair) for pair in c) for c in doc["cells"]]
    doc["cells"] = [list(map(list, c)) for c in cells]
    doc["declaredCells"] = len(cells)
    digests = _feature_digests()
    frozen = doc.get("codeDigests") or {}
    if frozen and frozen != digests:
        raise SystemExit("jlaw_edges.py changed since the dry run: re-run --dry-run before registering")
    if not frozen:
        # older dry run: freeze the digest at the moment the cells are frozen, which is the moment that matters
        doc["codeDigests"] = digests
    DRYRUN_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rec = registration_record(doc["window"]["end"], cells)
    if REGISTRATION_PATH.exists():
        if force:
            REGISTRATION_PATH.unlink()
        else:
            raise SystemExit(f"{REGISTRATION_PATH} already exists and is immutable; pass --force-prereg to replace it")
    wrote = PREREG.write_registration(rec, "jlaw_edges_study", directory=STUDY_DIR)
    return dict(path=str(wrote), hash=rec["hash"], cells=len(cells))


def dry_run(upto=None):
    """Count candidate events per cell. NO outcomes are read or written."""
    end = upto or latest_session()
    events, ctx = replay(end)
    two, three = cell_counts(events)
    cells = declared_cells(two, three)
    live = [e for e in events if not e.get("_drop")]
    by_arch = {}
    for e in live:
        blk = by_arch.setdefault(e["archetype"], {"raw": 0, "fresh": 0, "catalystKnown": 0})
        blk["raw"] += 1
        blk["fresh"] += int(bool(e.get("fresh")))
        blk["catalystKnown"] += int(bool(e.get("catalystKnown")))
    doc = dict(
        generated=_now(), outcomeFree=True, window=dict(start=WINDOW_START, end=end,
                                                       holdoutStart=GRID.holdout_start(end)),
        context=ctx, events=dict(byArchetype=by_arch, total=len(live),
                                 dropped=sum(1 for e in events if e.get("_drop")),
                                 dropReasons=_reasons(events)),
        confluenceBands=_counter(live, "e_confluence"),
        cells=[list(map(list, c)) for c in cells],
        cellCounts={f"{e}|{ax}|{lv}": v for (e, ax, lv), v in sorted(two.items())},
        threeWay={f"{e}|{a}|{r}": v for (e, a, r), v in sorted(three.items())},
        declaredCells=len(cells),
        codeDigests=_feature_digests(),
        protocolDraft=_prereg_protocol(end),
        note=("counts only: no net_r, no status, no verdict. cellCounts and threeWay count FRESH entries "
              "(the ledger's cooldown); byArchetype also shows the raw totals."),
    )
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    DRYRUN_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return doc


def _reasons(events):
    out = {}
    for e in events:
        r = e.get("_drop")
        if r:
            out[r] = out.get(r, 0) + 1
    return out


def _counter(events, key):
    out = {}
    for e in events:
        v = str(e.get(key))
        out[v] = out.get(v, 0) + 1
    return out


def _now():
    import datetime as dt
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _digest(path) -> str:
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _feature_digests() -> dict:
    """jlaw_edges.py is NOT in grid's manifest (the axis functions only read row fields), so its digest is
    recorded here and re-checked before --final: an edited threshold cannot slip past the registration."""
    import jlaw_edges
    return {"web/tools/jlaw_edges.py": _digest(Path(jlaw_edges.__file__))}


def latest_session():
    meta = __import__("bhav_store")._read_meta()
    if not meta:
        raise SystemExit("bhav_store has no wide store")
    return meta["dates"][-1]


# ================================================================ outcomes (final only)
def resolve_events(p, events, fill_mode="E1"):
    """Attach resolved_date/net_r for both exit rules via snipe_ledger.resolve_trade. Final only.
    fill_mode 'E1' ('buy_stop'): next-session buy-stop above signal-day high with real opens & tiered costs.
    fill_mode 'E4' ('close'): signal-day close (reference only, requires live mode).
    """
    pos = {d: i for i, d in enumerate(p.dates)}
    ix = {str(s): j for j, s in enumerate(p.syms)}
    opens = load_opens(p)
    out, dropped = [], {}
    is_buy_stop = fill_mode in ("E1", "buy_stop")
    f_mode = "buy_stop" if is_buy_stop else "close"

    for e in _study_set(events):
        i, j = pos.get(e["date"]), ix.get(e["symbol"])
        if i is None or j is None:
            dropped["no panel column"] = dropped.get("no panel column", 0) + 1
            continue
        sl = slice(i + 1, i + 1 + LEDGER.MAX_HOLD)
        hi, lo, cl = p.high[sl, j], p.low[sl, j], p.close[sl, j]
        op = None if opens is None else opens[sl, j]
        liq_tier = e.get("liquidity")

        if is_buy_stop:
            h_sig = float(p.high[i, j]) if np.isfinite(p.high[i, j]) else float(p.close[i, j])
            entry_px = round(max(h_sig * 1.001, h_sig + 0.05), 2)
        else:
            entry_px = float(p.close[i, j])

        prim = LEDGER.resolve_trade(entry_px, e["stop"], hi, lo, cl, "time3", fill_mode=f_mode, op=op, liquidity_tier=liq_tier)
        alt = LEDGER.resolve_trade(entry_px, e["stop"], hi, lo, cl, "hold5", fill_mode=f_mode, op=op, liquidity_tier=liq_tier)
        if prim is None or alt is None:
            dropped["still open"] = dropped.get("still open", 0) + 1
            continue
        if "void" in prim or "void" in alt:
            reason = prim.get("void") or alt.get("void")
            dropped[reason] = dropped.get(reason, 0) + 1
            continue
        ev_copy = dict(e)
        ev_copy["fill_mode"] = fill_mode
        day = int(prim.get("day", 1))
        alt_day = int(alt.get("day", 1))
        ev_copy["resolved_date"] = p.dates[min(i + day, len(p.dates) - 1)]
        ev_copy["net_r"] = float(prim["netR"])
        ev_copy["hold5_net_r"] = float(alt["netR"])
        ev_copy["hold5_resolved"] = p.dates[min(i + alt_day, len(p.dates) - 1)]
        ev_copy["round_trip"] = _round_trip(hi, lo, entry_px, e["stop"])
        ev_copy["exit"] = prim["exit"]
        out.append(ev_copy)
    return out, dropped


def _round_trip(hi, lo, entry, stop) -> bool:
    """True when the path reached +ROUND_TRIP_REACH R on one bar and was stopped at -1R on a LATER bar."""
    risk = entry - stop
    if not risk > 0:
        return False
    loss_price = entry + ROUND_TRIP_LOSS * risk
    reached_at = None
    for k in range(len(lo)):
        if reached_at is None and math.isfinite(hi[k]) and hi[k] >= entry + ROUND_TRIP_REACH * risk:
            reached_at = k
        if math.isfinite(lo[k]) and lo[k] <= loss_price:
            return bool(reached_at is not None and reached_at < k)
    return False


def grid_rows(events, rule="time3"):
    rows = []
    for e in events:
        r = dict(trade_id=f"{e['archetype']}|{e['symbol']}|{e['date']}", date=e["date"], symbol=e["symbol"],
                 resolved_date=e["resolved_date"], net_r=e["net_r"] if rule == "time3" else e["hold5_net_r"])
        for ax in CONDITIONING:
            r[ax] = e[ax]
        for axis, _p, _a in EDGES.values():
            r[axis] = e[axis]
        rows.append(r)
    return rows


def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def _delta_bootstrap(present, absent, boots=BOOTS, seed=SEED):
    """Date-clustered bootstrap of mean(present) - mean(absent); resamples SESSIONS, not trades."""
    if not present or not absent:
        return None
    dates = sorted({r["date"] for r in present} | {r["date"] for r in absent})
    nd = len(dates)
    if len(present) < 3 or len(absent) < 3 or nd < 3:
        return None
    ixd = {d: i for i, d in enumerate(dates)}

    def pack(rows):
        s, c = np.zeros(nd), np.zeros(nd)
        for r in rows:
            s[ixd[r["date"]]] += r["net_r"]
            c[ixd[r["date"]]] += 1
        return s, c
    sp, cp = pack(present)
    sa, ca = pack(absent)
    pick = np.random.default_rng(seed).integers(0, nd, size=(boots, nd))
    np_, na = cp[pick].sum(axis=1), ca[pick].sum(axis=1)
    with np.errstate(all="ignore"):
        mp, ma = sp[pick].sum(axis=1) / np_, sa[pick].sum(axis=1) / na
    good = (np_ > 0) & (na > 0) & np.isfinite(mp) & np.isfinite(ma)
    if good.sum() < 100:
        return None
    d = (mp - ma)[good]
    lo, hi = np.percentile(d, [2.5, 97.5])
    se = float(np.std(d, ddof=1))
    delta = _mean(r["net_r"] for r in present) - _mean(r["net_r"] for r in absent)
    p_two = 1.0 if se <= 0 else float(math.erfc(abs(delta) / (se * math.sqrt(2.0))))
    return dict(delta=round(float(delta), 4), ci=[round(float(lo), 4), round(float(hi), 4)], p_value=p_two,
                se=round(se, 4), draws=int(good.sum()))


def _conditioning(cell):
    return tuple(pair for pair in cell if pair[0] not in {v[0] for v in EDGES.values()})


def _edge_of(cell):
    for edge, (axis, _p, _a) in EDGES.items():
        if any(a == axis for a, _ in cell):
            return edge
    return None


def _status(delta, q, halves, oos, holdout, n_present, n_absent, final):
    """PROVEN / PROMISING / UNPROVEN / HARMFUL on the EDGE (delta vs absent), not on the cell's own mean.

    HARMFUL is the brief's rule: shrunk delta < 0 with q < 0.10. PROVEN additionally needs a positive clustered
    CI, both halves positive, positive out-of-sample and a positive holdout, and can only be granted in a final
    run - a development pass is at most PROMISING."""
    if delta is None:
        return "UNPROVEN"
    shrunk, ci = delta.get("shrunk"), delta.get("ci")
    if shrunk is not None and shrunk < 0 and q is not None and q < .10:
        return "HARMFUL"
    hi = (shrunk is not None and shrunk > 0 and ci is not None and ci[0] > 0
          and (q if q is not None else 1.0) <= .10 and halves[0] > 0 and halves[1] > 0
          and (oos is None or oos > 0) and min(n_present, n_absent) >= 100)
    if hi and final and holdout is not None and holdout > 0:
        return "PROVEN"
    if shrunk is not None and shrunk > 0 and min(n_present, n_absent) >= MIN_N \
            and halves[0] > 0 and halves[1] > 0:
        return "PROMISING"
    return "UNPROVEN"


def final_run(upto=None):
    """Outcomes, grid, report and proposal. NOT part of the build pass: run only when the owner says so."""
    if not REGISTRATION_PATH.exists():
        raise SystemExit("no preregistration: run --preregister first")
    dry = json.loads(DRYRUN_PATH.read_text(encoding="utf-8"))
    window_end = dry["window"]["end"]
    if upto and upto != window_end:
        raise SystemExit(f"the frozen window ends {window_end}; a different --session would break the registration")
    cells = [tuple(tuple(pair) for pair in cell) for cell in dry["cells"]]
    current = _feature_digests()
    frozen = dry.get("codeDigests") or {}
    changed = [k for k, v in frozen.items() if current.get(k) != v]
    if changed:
        raise SystemExit(f"feature code changed since the dry run: {', '.join(changed)}. Re-run the dry run "
                         f"and re-register: tuning features after seeing the cells is exactly what the freeze prevents.")
    events, ctx = replay(window_end)
    p, rows, _m = load_panel(window_end)
    cutoff = GRID.holdout_start(window_end)
    out = {"window": dict(start=WINDOW_START, end=window_end, holdoutStart=cutoff),
           "context": ctx, "modes": {}, "rules": {}, "preregistered_cells": len(cells)}
    for mode in ("E1", "E4"):
        resolved, dropped = resolve_events(p, events, fill_mode=mode)
        out["modes"][mode] = {"resolved": len(resolved), "dropped": dropped, "rules": {}}
        for rule in EXIT_RULES:
            rows_ = grid_rows(resolved, rule=rule)
            baseline = _baselines(rows_, cutoff)
            for r in rows_:
                r["baseline_r"] = baseline.get((r["archetype"], r["regime"], r["liquidity"], r["fno"]), 0.0)
            cfg = build_config(window_end, cells)
            edge_map = GRID.run_grid(rows_, AXES, cfg, prereg_path=REGISTRATION_PATH, final=True)
            report_block = _report(edge_map, resolved, cutoff, rule, final=True)
            out["modes"][mode]["rules"][rule] = report_block
            out["rules"][f"{mode}_{rule}"] = report_block
            if mode == "E1":
                out["rules"][rule] = report_block
    out["resolved"] = out["modes"]["E1"]["resolved"]
    out["dropped"] = out["modes"]["E1"]["dropped"]
    RESULTS_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    REPORT_PATH.write_text(_markdown(out), encoding="utf-8")
    block = out["rules"]["time3"]
    proposal = _proposal(block["edge_map"], block["table"])
    if proposal["updates"]:
        PROMOTE.write_proposal(proposal, PROPOSAL_PATH)
    return out


def _baselines(rows, cutoff):
    """grid's paired baseline: the E-absent mean of the same conditioning bucket, from dev rows only.

    Every row carries a baseline so grid can report `paired_complete`; where the bucket has no absent rows the
    fallback is 0.0 (the null: no edge, no gain). The study's own delta CI is the direct two-group estimate."""
    dev = [r for r in rows if r["date"] < cutoff]
    acc = {}
    for r in dev:
        for axis, _p, _a in EDGES.values():
            if r[axis] == "absent":
                acc.setdefault((r["archetype"], r["regime"], r["liquidity"], r["fno"]), []).append(r["net_r"])
    return {k: round(_mean(v), 6) for k, v in acc.items() if v}


def _report(edge_map, resolved, cutoff, rule, final):
    """Per edge x cell: N, means, delta + clustered CI + q, shrunk delta, halves, round-trip, holdout, status."""
    pairs = {}
    for row in edge_map["rows"]:
        cell = tuple(tuple(x) for x in row["cell"])
        edge = _edge_of(cell)
        level = dict(cell)[EDGES[edge][0]]
        slot = "present" if level == EDGES[edge][1] else "absent"
        pairs.setdefault((edge, _conditioning(cell)), {})[slot] = row
    dev_dates = sorted({e["date"] for e in resolved if e["date"] < cutoff})
    middle = dev_dates[len(dev_dates) // 2] if dev_dates else cutoff

    def group(cond, axis, level):
        return [e for e in resolved if all(e[a] == v for a, v in cond) and e[axis] == level]

    def dhalf(cond, axis, pv, av, lo, hi):
        a = _mean(e["net_r"] for e in resolved
                  if all(e[k] == v for k, v in cond) and e[axis] == pv and lo <= e["date"] < hi)
        b = _mean(e["net_r"] for e in resolved
                  if all(e[k] == v for k, v in cond) and e[axis] == av and lo <= e["date"] < hi)
        return None if a is None or b is None else a - b

    tests = []
    for (edge, cond), both in sorted(pairs.items()):
        axis, pv, av = EDGES[edge]
        ip, ia = group(cond, axis, pv), group(cond, axis, av)
        d = _delta_bootstrap(ip, ia)
        shrunk = None
        sp, sa = (both.get("present") or {}), (both.get("absent") or {})
        if sp.get("shrunk_mean_r") is not None and sa.get("shrunk_mean_r") is not None:
            shrunk = sp["shrunk_mean_r"] - sa["shrunk_mean_r"]
        oos = None
        if (sp.get("oos") or {}).get("mean") is not None and (sa.get("oos") or {}).get("mean") is not None:
            oos = sp["oos"]["mean"] - sa["oos"]["mean"]
        hold = None
        if (sp.get("holdout") or {}).get("mean") is not None and (sa.get("holdout") or {}).get("mean") is not None:
            hold = sp["holdout"]["mean"] - sa["holdout"]["mean"]
        view = None if d is None else dict(d, shrunk=shrunk)
        tests.append(dict(
            edge=edge, cell=[list(x) for x in cond], rule=rule,
            N_present=len(ip), N_absent=len(ia),
            mean_present=None if not ip else round(_mean(e["net_r"] for e in ip), 4),
            mean_absent=None if not ia else round(_mean(e["net_r"] for e in ia), 4),
            cell_raw_mean_r=sp.get("raw_mean_r"), cell_shrunk_mean_r=sp.get("shrunk_mean_r"),
            cell_ci=sp.get("ci"), cell_q=sp.get("q_value"), cell_status=sp.get("status"),
            win_present=_win(ip), win_absent=_win(ia),
            delta=None if d is None else d["delta"],
            delta_ci=None if d is None else d["ci"],
            shrunk_delta=None if shrunk is None else round(shrunk, 4),
            p_value=None if d is None else d["p_value"],
            half1=dhalf(cond, axis, pv, av, "", middle),
            half2=dhalf(cond, axis, pv, av, middle, cutoff),
            oos_delta=oos, holdout_delta=hold,
            round_trip_present=_rate(ip), round_trip_absent=_rate(ia),
            status=_status(view, None, (dhalf(cond, axis, pv, av, "", middle) or 0.0,
                                        dhalf(cond, axis, pv, av, middle, cutoff) or 0.0),
                           oos, hold, len(ip), len(ia), final)))
    qs = GRID.bh_qvalues([t["p_value"] if t["p_value"] is not None else 1.0 for t in tests])
    for t, q in zip(tests, qs):
        t["q_value"] = q
        view = None if t["delta"] is None else dict(delta=t["delta"], ci=t["delta_ci"], shrunk=t["shrunk_delta"])
        t["status"] = _status(view, q, (t["half1"] or 0.0, t["half2"] or 0.0), t["oos_delta"], t["holdout_delta"],
                              t["N_present"], t["N_absent"], final)
    return dict(rule=rule, edge_map=edge_map, table=tests, tests=len(tests),
                tests_attempted=sum(edge_map.get("tests_by_phase", {}).values()))


def _rate(rows):
    xs = [r for r in rows if "round_trip" in r]
    return None if not xs else round(sum(1 for r in xs if r["round_trip"]) / len(xs), 4)


def _win(rows):
    xs = [r for r in rows if r.get("net_r") is not None]
    return None if not xs else round(sum(1 for r in xs if r["net_r"] > 0) / len(xs), 4)


def _proposal(edge_map, table, preregistration_id="jlaw_edges_study"):
    """promote.py proposal for the PROVEN edge cells only. Never touches the live feature registry."""
    rows = {(tuple(tuple(x) for x in r["cell"])): r for r in edge_map.get("rows") or []}
    updates = []
    for t in table:
        if t["status"] != "PROVEN":
            continue
        cell = ((*((a, v) for a, v in t["cell"]), (EDGES[t["edge"]][0], EDGES[t["edge"]][1])))
        src = rows.get(tuple(cell))
        if src is None or not all(src.get(k) is not None for k in ("N", "raw_mean_r", "shrunk_mean_r", "ci", "q_value")):
            continue
        if src["N"] < 100 or src["raw_mean_r"] <= 0 or src["shrunk_mean_r"] <= 0 or src["ci"][0] <= 0:
            continue
        updates.append(dict(cell=[list(x) for x in cell], N=src["N"], raw_mean_r=src["raw_mean_r"],
                            shrunk_mean_r=src["shrunk_mean_r"], ci=list(src["ci"]),
                            q_value=min(src["q_value"], t["q_value"]), status="PROVEN"))
    return dict(schema=PROMOTE.SCHEMA, preregistration_id=preregistration_id, final=True,
                scope="exact_cells_only", requires_review=True, updates=updates)


def _markdown(out):
    """Layman English first, then the technical tables."""
    lines = ["# J Law edges - dynamic study", "",
             f"Window {out['window']['start']} to {out['window']['end']}; holdout from {out['window']['holdoutStart']}. "
             f"{out['resolved']} resolved events.", ""]
    for rule, block in out["rules"].items():
        lines += [f"## Rule {rule}", "", "### In plain English", ""]
        for edge in EDGES:
            rows = [t for t in block["table"] if t["edge"] == edge and t["delta"] is not None]
            if not rows:
                lines += [f"**{_edge_title(edge)}.** No cell had enough trades on both sides to compare, so this "
                          f"one is still unknown. Nothing to act on.", ""]
                continue
            best = max(rows, key=lambda t: (t["status"] == "PROVEN", t["delta"]))
            verdict = "helped" if best["delta"] > 0 else "hurt"
            lines += [f"**{_edge_title(edge)} {verdict}.** In {_plain_cell(best['cell'])} it "
                      f"{'won' if (best['win_present'] or 0) >= (best['win_absent'] or 0) else 'won less often, but'}"
                      f" won {_pct(best['win_present'])} of trades vs {_pct(best['win_absent'])} without it, "
                      f"for {best['delta']:+.2f}R per trade (95% CI {_num(best['delta_ci'][0])} to "
                      f"{_num(best['delta_ci'][1])}). Status: **{best['status']}**"
                      + (", proven in both halves and in the last 4 months." if best["status"] == "PROVEN"
                         else ", not yet proven."), ""]
        lines += ["", "### Technical", "",
                  "| edge | cell | N+ | N- | win+ | win- | mean R+ | mean R- | shrunk R+ | delta R | 95% CI | shrunk delta | q | halves | OOS | holdout | round-trip + / - | status |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for t in block["table"]:
            ci = t["delta_ci"] or [None, None]
            lines.append(f"| {t['edge']} | {_cell_text(t['cell'])} | {t['N_present']} | {t['N_absent']} | "
                         f"{_pct(t['win_present'])} | {_pct(t['win_absent'])} | {_num(t['mean_present'])} | "
                         f"{_num(t['mean_absent'])} | {_num(t['cell_shrunk_mean_r'])} | {_num(t['delta'])} | "
                         f"{_num(ci[0])}..{_num(ci[1])} | {_num(t['shrunk_delta'])} | {_num(t['q_value'])} | "
                         f"{_num(t['half1'])} / {_num(t['half2'])} | {_num(t['oos_delta'])} | {_num(t['holdout_delta'])} | "
                         f"{_pct(t['round_trip_present'])} / {_pct(t['round_trip_absent'])} | {t['status']} |")
        lines.append("")
    lines += ["## How to read this", "",
              "A negative delta with q < 0.10 is HARMFUL: that edge loses money where it appears. PROVEN needs positive",
              "delta, a positive clustered CI, q <= 0.10, the same sign in both halves, positive out-of-sample and a",
              "positive holdout. Nothing here changes a live threshold: the proposal file lists only PROVEN cells.", ""]
    return "\n".join(lines)


def _edge_title(edge):
    return {"confluence": "Support stack", "weekly": "Weekly support", "momentum": "Burst first",
            "momentum_catalyst": "Burst on results first", "sympathy": "Moving with a leader"}.get(edge, edge)


def _plain_cell(cell):
    names = {"regime": "regime", "archetype": "setup", "liquidity": "liquidity", "fno": "F&O/cash"}
    return ", ".join(f"{names.get(a, a)} {v}" for a, v in cell) or "the whole book"


def _cell_text(cell):
    return " x ".join(f"{a}={v}" for a, v in cell)


def _num(x):
    return "-" if x is None else f"{x:+.2f}" if isinstance(x, float) else str(x)


def _pct(x):
    return "-" if x is None else f"{100 * x:.0f}%"


# ================================================================ cli
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="J Law edges dynamic study (build first, tests last)")
    ap.add_argument("--dry-run", action="store_true", help="count candidate events per cell; no outcomes")
    ap.add_argument("--preregister", action="store_true", help="freeze cells + pass bars from the dry run")
    ap.add_argument("--force-prereg", action="store_true", help="replace an existing registration")
    ap.add_argument("--final", action="store_true", help="OWNER-GATED: compute outcomes and the report")
    ap.add_argument("--upto", help="YYYY-MM-DD (default: the latest bhav session)")
    a = ap.parse_args(argv)
    if a.final:
        out = final_run(a.upto)
        print(json.dumps(dict(final=True, resolved=out["resolved"], rules=list(out["rules"]))))
        return 0
    if a.preregister:
        print(json.dumps(preregister(force=a.force_prereg)))
        return 0
    if a.dry_run:
        doc = dry_run(a.upto)
        print(json.dumps(dict(dryRun=True, window=doc["window"], events=doc["events"]["byArchetype"],
                              declaredCells=doc["declaredCells"], outcomeFree=True)))
        return 0
    ap.error("pass --dry-run, --preregister or --final")


if __name__ == "__main__":
    # Run through the imported module so axis functions keep the same qualified name ("tools.testlab.study_jlaw")
    # whether they are hashed from the CLI or from a test. Frozen under "__main__" the registration would not
    # verify from any other entry point.
    from tools.testlab import study_jlaw as _self
    sys.exit(_self.main())
