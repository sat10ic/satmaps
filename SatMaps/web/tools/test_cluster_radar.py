"""Cluster Radar tests (synthetic universes only; no network, no real toast, no real Telegram).

Covers: every state transition (unit + end-to-end), microCluster separation, liquidity split, ETF / fund-like exclusion,
alert append-only merge + notify dedupe, notify dry-run, notify channel gating (telegram OFF by default, secrets never printed),
emergent clustering (planted cluster found, noise calibration), fail-closed on missing fields.

Run: python -m pytest web/tools/test_cluster_radar.py web/tools/test_footprint.py -q   (from SatMaps)"""
import csv, datetime as dt, json, math, os, random, sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cluster_radar as CR
import notify as NT
from footprint import Bar

N_SESS = 130


def weekdays(n, start="2026-02-02"):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


class World:
    """Synthetic market. add(sym, sub, ...) registers a stock; per-day overrides come from `plan(day) -> dict`."""
    def __init__(self, n=N_SESS, seed=7):
        self.n, self.rng = n, random.Random(seed)
        self.stocks, self.tax, self.etfs = {}, {}, set()
        self.dates = weekdays(n)

    def add(self, sym, sub, base_qty=200_000, plan=None, noise=1.0, ind=None, avg_none=False, dq_none=False, flat=False, factor=None):
        self.stocks[sym] = dict(base_qty=base_qty, plan=plan or (lambda d: {}), noise=noise, avg_none=avg_none, dq_none=dq_none, flat=flat, factor=factor)
        self.tax[sym] = dict(sector="S", ind=ind or ("I_" + sub), sub=sub)

    def sessions(self):
        rng, prev = self.rng, {s: 100.0 for s in self.stocks}
        out = []
        for d in range(self.n):
            day = {}
            for s, st in self.stocks.items():
                p = st["plan"](d)
                if st["flat"]:
                    r = rng.uniform(-0.03, 0.03)
                elif "r" in p:
                    r = p["r"] + rng.gauss(0, p.get("rsd", 0.3))
                elif st["factor"] is not None:
                    r = st["factor"](d) + rng.gauss(0, 0.25)
                else:
                    r = rng.gauss(0, st["noise"])
                o = prev[s]
                c = o * (1 + r / 100.0)
                span = 0.0004 if st["flat"] else 0.004
                hi = max(o, c) * (1 + span * rng.random()); lo = min(o, c) * (1 - span * rng.random())
                vpos = p.get("vpos", 0.5)
                avg = lo + vpos * (hi - lo)
                qty = st["base_qty"] * p.get("qm", 1.0) * rng.uniform(0.9, 1.1)
                dq = qty * p.get("dqf", 0.5) * rng.uniform(0.95, 1.05)
                trades = qty / 50.0 * rng.uniform(0.95, 1.05)
                day[s] = Bar(o=o, h=hi, l=lo, c=c, prev=o, avg=None if st["avg_none"] else avg, qty=qty,
                             turn=qty * avg / 1e5, trades=trades, dq=None if st["dq_none"] else dq)
                prev[s] = c
            out.append((self.dates[d], day))
        return out

    def universe(self):
        return CR.build_universe(self.sessions(), self.tax, self.etfs)


def target_plan(d):
    if 100 <= d <= 106:
        return dict(r=2.2, rsd=0.3, qm=2.5, dqf=0.8, vpos=0.3)
    if 107 <= d <= 111:
        return dict(r=0.4, rsd=0.3, qm=1.5, dqf=0.65, vpos=0.4)
    if 112 <= d <= 114:
        return dict(r=-3.5, rsd=0.3, qm=2.0, dqf=0.7, vpos=0.8)
    return {}


def build_world():
    w = World()
    for g in range(14):
        for k in range(6):
            w.add(f"N{g:02d}{k}", f"Noise{g:02d}")
    for k in range(7):
        w.add(f"TGT{k}", "Target", plan=target_plan)
    # liquidity split: 6 liquid + 1 illiquid => ranked, illiquid listed and never scored
    for k in range(6):
        w.add(f"MIX{k}", "Mixed")
    w.add("ILLIQ1", "Mixed", base_qty=3_000)
    # micro cluster: 3 liquid + 2 illiquid => microClusters, never ranked
    for k in range(3):
        w.add(f"MIC{k}", "Micro")
    w.add("MICI0", "Micro", base_qty=2_000); w.add("MICI1", "Micro", base_qty=2_500)
    # ETF in the taxonomy and a fund-like stock (0.04% ranges) in the Mixed group
    w.add("FUNDETF", "Mixed", base_qty=900_000); w.etfs.add("FUNDETF")
    w.add("FUNDLIKE", "Mixed", base_qty=900_000, flat=True)
    # fail-closed groups: same rally as the target but without delivery / without VWAP
    for k in range(6):
        w.add(f"NODQ{k}", "NoDeliv", plan=target_plan, dq_none=True)
        w.add(f"NOVW{k}", "NoVwap", plan=target_plan, avg_none=True)
    return w


@pytest.fixture(scope="module")
def world():
    return build_world()


@pytest.fixture(scope="module")
def radar(world):
    r = CR.Radar(world.universe(), themes=[dict(id="mixtheme", name="Mix Theme", origin="proposed", subs=["Mixed", "Micro"], symbols=["TGT0"])])
    r.run(score_days=33, event_from=130 - 33)
    return r


@pytest.fixture(scope="module")
def out(radar):
    return CR.build_output(radar)


def states_of(radar, gid):
    mm = radar.mem[gid]
    return [mm["state"][j] for j in range(radar.N)]


# ---------------------------------------------------------------- universe: ETF / fund-like / liquidity
def test_etf_is_dropped_from_the_universe(world, radar):
    assert "FUNDETF" not in radar.u.bars and "FUNDETF" not in radar.S
    assert "FUNDETF" not in radar.groups["sub"]["sub:Mixed"]["members"]


def test_fundlike_median_range_below_0_4_pct_is_excluded_from_scoring_and_from_illiquid(radar):
    i = radar.N - 1
    ok, fund, mt = radar.S["FUNDLIKE"].liq(i)
    assert fund is True and ok is False
    m = radar.metrics(radar.groups["sub"]["sub:Mixed"]["members"], i)
    assert "FUNDLIKE" not in m["liquid"] and all(x["s"] != "FUNDLIKE" for x in m["illiquid"])


def test_liquidity_split_illiquid_is_listed_and_never_scored(radar):
    i = radar.N - 1
    m = radar.metrics(radar.groups["sub"]["sub:Mixed"]["members"], i)
    assert sorted(m["liquid"]) == [f"MIX{k}" for k in range(6)]
    assert [x["s"] for x in m["illiquid"]] == ["ILLIQ1"] and m["illiquid"][0]["medTurnCr"] < 1.0
    assert m["n"] == 6 and m["nTotal"] == 8                      # ILLIQ1 + FUNDLIKE are in the taxonomy, neither is scored


def test_liquid_threshold_is_20d_median_turnover_one_crore(radar):
    i = radar.N - 1
    assert radar.S["MIX0"].liq(i)[0] is True and radar.S["ILLIQ1"].liq(i)[0] is False
    assert 95 <= CR.LIQ_MIN_LACS <= 105                          # Rs 1 Cr = 100 lakh


def test_micro_cluster_is_separate_from_the_ranking(out):
    names = [g["name"] for L in out["lenses"].values() for g in L["groups"]]
    assert "Micro" not in names
    micro = [g for g in out["microClusters"] if g["name"] == "Micro"]
    assert micro and micro[0]["n"] == 3 and micro[0]["rank"] is None and micro[0]["state"] is None
    assert micro[0]["illiquid"]["count"] == 2 and "never ranked" in micro[0]["note"]
    assert all(g["rank"] is None for g in out["microClusters"])


def test_ranked_group_carries_its_illiquid_list_and_k_over_n(out):
    g = next(x for x in out["lenses"]["sub"]["groups"] if x["name"] == "Mixed")
    assert g["rank"] is not None and g["n"] == 6
    assert g["illiquid"]["top"][0]["s"] == "ILLIQ1" and "Not scored" in g["illiquid"]["warning"]
    a = g["metrics"]["accBreadth"]
    assert a["n"] == 6 and 0 <= a["k"] <= 6 and g["smallN"] is True      # n < 10 flagged, shown as k/n


def test_ranked_groups_need_five_liquid_members(radar, out):
    for lens in ("sub", "industry", "super"):
        for g in out["lenses"][lens]["groups"]:
            if g["rank"] is not None:
                assert g["n"] >= CR.MIN_LIQUID_RANKED


# ---------------------------------------------------------------- state machine: unit transitions
def mm_stub(n=12, topE=(), topC_out=(), acc=None):
    """Group memory for step(): topE flags, topC (in top-30-equivalent) flags, acc breadth per day."""
    mm = dict(acc=[None] * n, topE=[False] * n, topC=[True] * n)
    for j in topE:
        mm["topE"][j] = True
    for j in topC_out:
        mm["topC"][j] = False
    for j, v in (acc or {}).items():
        mm["acc"][j] = v
    return mm


def M(e3=1.0, e5=2.0, e10=3.0, dist3=0.0, medAdr=3.0, dd=0.2):
    return dict(exc={3: e3, 5: e5, 10: e10}, dist3=dist3, medAdr=medAdr, leaderDd=dd)


def step(prev, mm, m, i=10):
    return CR.Radar.step(None, prev, mm, m, i)[0]


def test_dormant_to_emerging_needs_all_three_conditions():
    ok = mm_stub(topE=(9, 10), acc={9: 0.4, 10: 0.1})
    assert step("DORMANT", ok, M()) == "EMERGING"
    assert step("DORMANT", mm_stub(topE=(10,), acc={10: 0.4}), M()) == "DORMANT"             # only 1 top day
    assert step("DORMANT", mm_stub(topE=(9, 10), acc={9: 0.2, 10: 0.2}), M()) == "DORMANT"    # accumulation breadth < 25%
    assert step("DORMANT", ok, M(e5=-0.1)) == "DORMANT"                                       # 5d excess not > 0
    assert step("DORMANT", mm_stub(topE=(2, 3), acc={2: 0.9, 3: 0.9}), M()) == "DORMANT"      # top days older than 5 sessions
    # accumulation must come on one of the TOP days, not just any day
    assert step("DORMANT", mm_stub(topE=(9, 10), acc={8: 0.9, 9: 0.0, 10: 0.0}), M()) == "DORMANT"


def test_emerging_to_active_and_active_stays_while_10d_excess_positive():
    mm = mm_stub(topE=(9, 10), acc={10: 0.4})
    assert step("EMERGING", mm, M()) == "ACTIVE"
    assert step("ACTIVE", mm, M()) == "ACTIVE"
    assert step("ACTIVE", mm, M(e10=-0.2)) == "DORMANT"


def test_active_to_cooling_by_3d_excess_or_by_leaving_the_top_30():
    assert step("ACTIVE", mm_stub(), M(e3=-0.3)) == "COOLING"
    out3 = mm_stub(topC_out=(8, 9, 10))
    assert step("ACTIVE", out3, M(e3=0.5)) == "COOLING"
    two = mm_stub(topC_out=(9, 10))
    assert step("ACTIVE", two, M(e3=0.5)) == "ACTIVE"                                         # only 2 straight sessions out


@pytest.mark.parametrize("m", [M(dist3=0.34), M(e3=-5.0, medAdr=3.0), M(dd=1.6)])
def test_exit_watch_each_trigger(m):
    assert step("ACTIVE", mm_stub(), m) == "EXIT_WATCH"
    assert step("EMERGING", mm_stub(), m) == "EXIT_WATCH"
    assert step("COOLING", mm_stub(), m) == "EXIT_WATCH"


def test_exit_watch_thresholds_are_exact():
    assert step("ACTIVE", mm_stub(), M(dist3=0.29)) != "EXIT_WATCH"
    assert step("ACTIVE", mm_stub(), M(e3=-4.4, medAdr=3.0)) != "EXIT_WATCH"      # -1.5 x 3.0 = -4.5
    assert step("ACTIVE", mm_stub(), M(e3=-4.5, medAdr=3.0)) == "EXIT_WATCH"
    assert step("ACTIVE", mm_stub(), M(dd=1.49)) != "EXIT_WATCH"


def test_exit_watch_cools_then_dies_or_re_emerges():
    assert step("EXIT_WATCH", mm_stub(), M(e3=0.1, e10=1.0)) == "COOLING"
    assert step("EXIT_WATCH", mm_stub(), M(e3=0.1, e10=-1.0)) == "DORMANT"
    assert step("COOLING", mm_stub(), M(e3=-0.5, e10=1.0)) == "COOLING"
    assert step("COOLING", mm_stub(), M(e3=-0.5, e10=-1.0)) == "DORMANT"
    assert step("COOLING", mm_stub(), M(e3=0.5, e10=1.0)) == "COOLING"            # never straight back to ACTIVE
    assert step("COOLING", mm_stub(topE=(9, 10), acc={10: 0.5}), M(e3=0.5)) == "EMERGING"
    assert step("COOLING", mm_stub(topE=(9, 10), acc={10: 0.5}), M(e3=-0.5)) == "COOLING"          # not while 3d excess is negative


def test_a_group_that_was_never_live_cannot_be_cooling_or_exit_watch():
    for m in (M(dist3=0.5), M(e3=-9.0), M(dd=3.0)):
        assert step("DORMANT", mm_stub(), m) == "DORMANT"


# ---------------------------------------------------------------- state machine: end to end on the synthetic world
def test_target_group_emerges_then_exits_and_alerts_say_why(radar):
    st = states_of(radar, "sub:Target")
    first_em = next(j for j, s in enumerate(st) if s == "EMERGING" and j >= 100)      # random noise may emerge earlier; the rally starts at 100
    assert 100 <= first_em <= 106, st[95:120]
    seq = [s for s in st[first_em:] if s]
    assert "ACTIVE" in seq
    assert any(s in ("COOLING", "EXIT_WATCH") for s in seq[seq.index("ACTIVE"):])
    ev = [e for e in radar.events if e["group"] == "sub:Target" and e["session"] >= radar.u.dates[100]]
    kinds = [e["state"] for e in ev]
    assert kinds[0] == "EMERGING" and ("EXIT_WATCH" in kinds or "COOLING" in kinds)
    em = ev[0]
    assert em["lens"] == "sub" and em["reason"] and "accumulation breadth" in em["reason"]
    assert em["leaders"] and em["leaders"][0]["s"].startswith("TGT")
    assert len(em["leaders"]) == CR.N_LEADERS


def test_cooling_and_exit_only_follow_a_live_state(radar):
    for e in radar.events:
        if e["state"] in ("COOLING", "EXIT_WATCH"):
            assert e["prevState"] in CR.LIVE


def test_alert_cooldown_same_group_state_not_repeated_within_5_sessions(radar):
    idx = {d: i for i, d in enumerate(radar.u.dates)}
    last = {}
    for e in sorted(radar.events, key=lambda e: idx[e["session"]]):
        k = (e["group"], e["state"])
        if k in last:
            assert idx[e["session"]] - last[k] >= CR.ALERT_COOLDOWN
        last[k] = idx[e["session"]]


def test_rank_thresholds_scale_with_lens_size(radar):
    # ~17 ranked sub-industry groups -> top 10 of 88 becomes top 2
    for j in range(100, 125):
        ranked = [mm["rank"][j] for mm in radar.mem.values() if mm["lens"] == "sub" and mm["rank"][j]]
        flagged = sum(1 for mm in radar.mem.values() if mm["lens"] == "sub" and mm["topE"][j])
        assert flagged == min(CR.EM_TOP, max(1, math.ceil(CR.EM_TOP * len(ranked) / CR.RANK_BASE_N)))


def test_missing_delivery_never_creates_accumulation_or_emerging(radar):
    st = states_of(radar, "sub:NoDeliv")
    assert "EMERGING" not in st
    i = radar.N - 1
    m = radar.metrics(radar.groups["sub"]["sub:NoDeliv"]["members"], 106)
    assert m["acc_k"] == 0 and m["dvz"] is None


def test_missing_vwap_group_is_unscored_not_defaulted(radar, out):
    m = radar.metrics(radar.groups["sub"]["sub:NoVwap"]["members"], 106)
    assert m["ls"] is None and m["score"] is None
    assert all(g["name"] != "NoVwap" for L in out["lenses"].values() for g in L["groups"] if g["rank"] is not None)


def test_super_theme_lens_unions_taxonomy_buckets_and_symbols(radar):
    g = radar.groups["super"]["super:mixtheme"]
    assert "MIX0" in g["members"] and "MIC1" in g["members"] and "TGT0" in g["members"] and "FUNDETF" not in g["members"]
    assert g["origin"] == "proposed"


# ---------------------------------------------------------------- outputs
def test_output_schema_and_history(out):
    assert set(out) >= {"meta", "lenses", "microClusters", "emergentClusters", "history"}
    assert set(out["lenses"]) == {"sub", "industry", "super", "emergent"}
    assert "canonical taxonomy" in out["meta"]["taxonomyNote"] and "PROVISIONAL" in out["meta"]["status"]
    h = out["history"]
    assert len(h["dates"]) == CR.HISTORY_SESSIONS == 60
    t = h["groups"]["sub:Target"]
    assert len(t["score"]) == len(t["rank"]) == len(t["state"]) == 60 and set(t["state"]) <= set("DEACX.")
    assert "E" in t["state"]
    g = next(x for x in out["lenses"]["sub"]["groups"] if x["name"] == "Target")
    for key in ("meanRet", "dispersion", "coordination", "pctUp", "turnoverShareZ", "deliveryValueZ", "ticketSizeZ", "lateStrength",
                "accBreadth", "distBreadth", "excess", "medianAdr"):
        assert key in g["metrics"]
    assert set(g["metrics"]["excess"]) == {"1d", "3d", "5d", "10d", "20d"}
    json.dumps(out)                                              # serialisable


def test_leaders_have_pullback_hint_stop_and_chasing_flag(out, radar):
    # after the +2.2%/day rally the leaders sit far above EMA21 -> chasing
    mm = radar.mem["sub:Target"]
    r = radar.metrics(radar.groups["sub"]["sub:Target"]["members"], 108)
    lead = r["leaders"]
    assert len(lead) == 3 and all(x["s"].startswith("TGT") for x in lead)
    for x in lead:
        assert x["stop5d"] is not None and x["stop5d"] < x["close"] and x["ema21"] is not None
        assert x["stretchAdr"] > CR.CHASING_ADR and x["chasing"] is True and x["hint"].startswith("CHASING")
    seen = set()
    for d in range(100, 130):                                      # the flag is exactly 'stretch above EMA21 > 2 ADR' on every day
        for x in radar.metrics(radar.groups["sub"]["sub:Target"]["members"], d)["leaders"]:
            assert x["chasing"] == (x["stretchAdr"] > CR.CHASING_ADR)
            seen.add(x["chasing"])
    assert seen == {True, False}                                   # chasing during the run-up, not after it unwinds


# ---------------------------------------------------------------- emergent clusters
def test_avg_link_finds_a_planted_cluster_and_calibration_rejects_noise():
    rng = np.random.default_rng(3)
    X = rng.standard_normal((120, 20))
    f = rng.standard_normal(20)
    for k in range(8):
        X[k] = f + 0.35 * rng.standard_normal(20)
    rho = CR.null_calibrated_rho(120, 20)
    assert rho >= 0.6
    groups, _ = CR.avg_link_clusters(X, rho, 4)
    assert any(set(range(8)) <= set(g) for g in groups)
    noise = rng.standard_normal((460, 20))
    r2_ = CR.null_calibrated_rho(460, 20)
    assert len(CR.avg_link_clusters(noise, r2_, 4)[0]) <= 1
    # the brief's literal 10-obs / rho 0.6 setting is mostly noise: documents why the window was changed
    assert len(CR.avg_link_clusters(rng.standard_normal((460, 10)), 0.6, 4)[0]) >= 10


def test_detect_clusters_finds_planted_cross_taxonomy_cluster():
    w = World(n=100, seed=11)
    fr = random.Random(5)
    fac = [fr.gauss(1.2, 1.4) for _ in range(100)]
    for g in range(10):
        for k in range(8):
            w.add(f"B{g}{k}", f"Bg{g}")
    for k in range(6):
        w.add(f"EM{k}", f"Other{k}", factor=lambda d: fac[d])      # six different sub-industries, one shared factor
    r = CR.Radar(w.universe())
    got = r.detect_clusters(99)
    mem = [c for c in got if len(set(c["members"]) & {f"EM{k}" for k in range(6)}) >= 4]
    assert mem, got
    assert len({r.u.tax[s]["sub"] for s in mem[0]["members"] if s.startswith("EM")}) >= 4       # crosses taxonomy buckets
    assert mem[0]["rhoUsed"] >= 0.6 and mem[0]["label"]


def test_emergent_clusters_are_tracked_across_days_by_overlap():
    w = World(n=110, seed=13)
    fr = random.Random(9)
    fac = [fr.gauss(0.0, 1.3) if d < 90 else fr.gauss(1.4, 1.3) for d in range(110)]
    for g in range(10):
        for k in range(8):
            w.add(f"B{g}{k}", f"Bg{g}")
    for k in range(6):
        w.add(f"EM{k}", f"Other{k}", factor=lambda d: fac[d])
    r = CR.Radar(w.universe())
    r.run(score_days=20, event_from=90)
    em = [gid for gid, mm in r.mem.items() if mm["lens"] == "emergent" and set(mm["members"] or []) & {f"EM{k}" for k in range(6)}]
    assert em
    best = max(em, key=lambda g: sum(1 for x in r.mem[g]["rank"] if x))
    assert sum(1 for x in r.mem[best]["rank"] if x) >= 3          # one identity followed over several days, not a new id each day


# ---------------------------------------------------------------- fail-closed on data fields
def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(header); w.writerows(rows)


FULL_HDR = ["SYMBOL", " SERIES", " DATE1", " PREV_CLOSE", " OPEN_PRICE", " HIGH_PRICE", " LOW_PRICE", " LAST_PRICE", " CLOSE_PRICE",
            " AVG_PRICE", " TTL_TRD_QNTY", " TURNOVER_LACS", " NO_OF_TRADES", " DELIV_QTY", " DELIV_PER"]


def test_parse_session_reads_participation_fields_and_dashes_become_none(tmp_path):
    p = tmp_path / "a.csv"
    write_csv(p, FULL_HDR, [["AAA", " EQ", "23-Oct-2026", "100", "101", "105", "99", "104", "104", "102.5", "1000", "10.25", "50", "400", "40"],
                            ["BBB", " BE", "23-Oct-2026", "10", "10", "11", "9", "10", "10", "10", "100", "0.1", "5", "-", "-"],
                            ["CCC", " SM", "23-Oct-2026", "10", "10", "11", "9", "10", "10", "10", "100", "0.1", "5", "50", "50"]])
    d = CR.parse_session(str(p))
    assert set(d) == {"AAA", "BBB"}                                    # SM series is not EQ/BE
    a = d["AAA"]
    assert (a.avg, a.trades, a.dq, a.turn, a.prev) == (102.5, 50, 400, 10.25, 100)
    assert d["BBB"].dq is None                                         # '-' is missing, never 0


def test_missing_required_column_fails_closed_and_session_is_skipped(tmp_path, monkeypatch):
    good, bad = tmp_path / "good.csv", tmp_path / "bad.csv"
    row = ["AAA", " EQ", "23-Oct-2026", "100", "101", "105", "99", "104", "104", "102.5", "1000", "10.25", "50", "400", "40"]
    write_csv(good, FULL_HDR, [row])
    hdr_bad = [h for h in FULL_HDR if h.strip() != "DELIV_QTY"]
    write_csv(bad, hdr_bad, [[v for h, v in zip(FULL_HDR, row) if h.strip() != "DELIV_QTY"]])
    with pytest.raises(KeyError, match="DELIV_QTY"):
        CR.parse_session(str(bad))
    import bhav_store
    monkeypatch.setattr(bhav_store, "sessions", lambda upto=None, since=None: [("2026-10-22", str(bad)), ("2026-10-23", str(good))])
    sess, warn = CR.load_sessions(5)
    assert [d for d, _ in sess] == ["2026-10-23"] and len(warn) == 1 and "2026-10-22" in warn[0] and "DELIV_QTY" in warn[0]


def test_missing_prev_close_or_scale_break_gives_no_return_not_zero():
    from footprint import ret_pct
    assert ret_pct(Bar(c=100, prev=None)) is None
    assert ret_pct(Bar(c=40, prev=100)) is None                       # 0.4 ratio: scale break
    assert ret_pct(Bar(c=105, prev=100)) == pytest.approx(5.0)


def test_stock_with_broken_bar_inside_window_has_no_nday_return(radar):
    sd = radar.S["MIX0"]
    i = radar.N - 1
    assert sd.retn(i, 5) is not None
    saved = sd.bad[:]
    try:
        for j in range(i - 2, len(sd.bad)):                           # pretend one bar inside the window was unusable (prefix count)
            sd.bad[j] += 1
        assert sd.retn(i, 5) is None
    finally:
        sd.bad[:] = saved


# ---------------------------------------------------------------- alerts: append-only + notify policy
def ev(session, group="sub:A", state="EMERGING", lens="sub", name="A", reason="r", leaders=None, score=1.0, nullPassed=None, members=None, **facts):
    return dict(session=session, lens=lens, group=group, name=name, state=state, prevState="DORMANT", reason=reason,
                leaders=leaders if leaders is not None else [dict(s="XYZ", ret10=12.0, chasing=False, hint="h")], n=6, score=score, rank=2,
                nullPassed=nullPassed, members=members, **facts)


def test_merge_alerts_is_append_only_and_idempotent():
    old = [ev("2026-10-20"), ev("2026-10-21", state="COOLING")]
    new = [ev("2026-10-20"), ev("2026-10-21", state="COOLING"), ev("2026-10-22", state="EXIT_WATCH"), ev("2026-10-22", state="EXIT_WATCH")]
    m = CR.merge_alerts(old, new)
    assert [(e["session"], e["state"]) for e in m] == [("2026-10-20", "EMERGING"), ("2026-10-21", "COOLING"), ("2026-10-22", "EXIT_WATCH")]
    assert CR.merge_alerts(m, new) == m
    back = CR.merge_alerts(old, [ev("2026-10-10", group="sub:Z")])        # older than the newest stored session: not backfilled
    assert back == sorted(old, key=lambda e: (e["session"], e["lens"], e["group"], e["state"]))
    seed = CR.merge_alerts([], new)
    assert len(seed) == 3
    assert len(CR.merge_alerts(old, new, rebuild=True)) == 3


S = "2026-10-23"


@pytest.fixture
def nenv(tmp_path):
    """notify.json clone pointing at tmp files; senders are replaced by recorders so nothing real is ever sent."""
    alerts = tmp_path / "alerts.json"
    events = [ev(S, "sub:Sugar", "EMERGING", name="Sugar", score=2.0), ev(S, "super:agri", "COOLING", lens="super", name="Agri"),
              ev(S, "sub:X", "EXIT_WATCH", name="X", score=-1.0), ev("2026-10-22", "sub:Old", "EMERGING", name="Old"),
              ev(S, "sub:Act", "ACTIVE", name="Act"), ev(S, "ind:I", "EMERGING", lens="industry", name="Ind")]
    alerts.write_text(json.dumps(dict(latestSession=S, events=events)), encoding="utf-8")
    env = tmp_path / ".env"
    env.write_text("OTHER_SECRET=do-not-read\nTELEGRAM_BOT_TOKEN=FAKE_TEST_TOKEN_123\nTELEGRAM_CHAT_ID=42\n", encoding="utf-8")

    def cfg(telegram=False, toast=True, **policy):
        c = json.load(open(NT.CONFIG, encoding="utf-8"))
        c["channels"]["telegram"]["enabled"] = telegram
        c["channels"]["toast"]["enabled"] = toast
        c["policy"].update(policy)
        c.update(alerts_file=str(alerts), position_alerts_file=str(tmp_path / "position_alerts.json"),
                 log_file=str(tmp_path / "alerts.log"), sent_file=str(tmp_path / "sent.json"), env_file=str(env))
        p = tmp_path / "notify.json"
        p.write_text(json.dumps(c), encoding="utf-8")
        return str(p)
    return dict(cfg=cfg, tmp=tmp_path, env=env, alerts=alerts)


@pytest.fixture
def senders(monkeypatch):
    calls = dict(toast=[], telegram=[])
    monkeypatch.setattr(NT, "send_toast", lambda title, lines, app_id=None: calls["toast"].append((title, list(lines))) or (True, "mock"))
    monkeypatch.setattr(NT, "send_telegram", lambda title, lines, creds: calls["telegram"].append((title, list(lines))) or (True, "mock"))
    return calls


def test_shipped_notify_config_defaults():
    c = json.load(open(NT.CONFIG, encoding="utf-8"))
    ch, pol = c["channels"], c["policy"]
    assert ch["log"]["enabled"] is True and ch["toast"]["enabled"] is True
    assert isinstance(ch["telegram"]["enabled"], bool)             # the owner decides; the safety properties are tested below
    assert pol["notify_states"] == ["EMERGING", "EXIT_WATCH"] and "COOLING" not in pol["notify_states"]
    assert pol["notify_lenses"] == ["sub", "super", "emergent"] and pol["max_per_session"] == 5
    assert pol["lens_priority"] == ["super", "sub", "emergent", "industry"] and pol["cooldown_days"] >= 5 and pol["emergent_requires_null_pass"] is True
    assert c["digest"]["enabled"] is True
    assert NT.load_config(NT.CONFIG)["channels"]["log"]["enabled"] is True


def test_pending_is_latest_session_only_and_deduped():
    events = [ev(S), ev(S), ev("2026-10-22", group="sub:O"), ev(S, group="sub:B", state="ACTIVE")]
    assert [e["group"] for e in NT.pending(events, S, [])] == ["sub:A", "sub:B"]
    assert [e["group"] for e in NT.pending(events, S, [NT.event_key(events[0])])] == ["sub:B"]


POL = NT.DEFAULT_POLICY


def test_policy_never_notifies_cooling_active_or_industry_and_gates_emergent_on_null_pass():
    evs = [ev(S, "a", "COOLING"), ev(S, "b", "ACTIVE"), ev(S, "c", "EMERGING", lens="industry"), ev(S, "d", "EMERGING", lens="emergent", nullPassed=False),
           ev(S, "e", "EMERGING", lens="emergent", nullPassed=None), ev(S, "f", "EMERGING", lens="emergent", nullPassed=True), ev(S, "g", "EMERGING")]
    keep, dropped = NT.select_notifications(evs, POL, {})
    assert sorted(e["group"] for e in keep) == ["f", "g"]
    why = {e["group"]: w for e, w in dropped}
    assert "state" in why["a"] and "state" in why["b"] and "lens" in why["c"] and "null" in why["d"] and "null" in why["e"]


def test_policy_cap_ranking_exit_first_then_score_then_lens_priority():
    evs = [ev(S, f"s{k}", "EMERGING", name=f"S{k}", score=float(k)) for k in range(6)]                   # scores 0..5, all sub
    evs += [ev(S, "x", "EXIT_WATCH", name="X", score=-3.0), ev(S, "sup", "EMERGING", lens="super", name="Sup", score=5.0),
            ev(S, "emg", "EMERGING", lens="emergent", name="Emg", score=5.0, nullPassed=True)]
    keep, dropped = NT.select_notifications(evs, POL, {})
    assert len(keep) == 5
    assert [e["group"] for e in keep] == ["x", "sup", "s5", "emg", "s4"]            # exit first; score 5.0 tie: super > sub > emergent; then 4.0
    assert len(dropped) == 4 and all("cap of 5" in w for _, w in dropped)
    lit, _ = NT.select_notifications(evs, dict(POL, states_first=[]), {})                  # literal 'score, then lens' order is one knob away
    assert [e["group"] for e in lit][:3] == ["sup", "s5", "emg"] and "x" not in [e["group"] for e in lit]
    assert len(NT.select_notifications(evs, dict(POL, max_per_session=2), {})[0]) == 2


def test_policy_cooldown_per_group_and_state():
    e1 = ev(S, "g1", "EMERGING")
    assert NT.select_notifications([e1], POL, {"g1|EMERGING": "2026-10-20"})[0] == []                 # 3 days ago < 7
    assert len(NT.select_notifications([e1], POL, {"g1|EMERGING": "2026-10-10"})[0]) == 1             # 13 days ago
    assert len(NT.select_notifications([e1], POL, {"g1|EXIT_WATCH": "2026-10-22"})[0]) == 1           # other state: independent
    assert len(NT.select_notifications([e1], POL, {"g2|EMERGING": "2026-10-22"})[0]) == 1             # other group: independent


def test_policy_over_sessions_counts_before_and_after():
    evs = []
    for k, d in enumerate(("2026-10-19", "2026-10-20", "2026-10-21")):
        evs += [ev(d, f"s{k}{j}", "EMERGING", name=f"S{k}{j}", score=float(j)) for j in range(8)] + [ev(d, "c", "COOLING")]
    stat = NT.policy_over_sessions(evs, POL)
    assert [v["before"] for v in stat.values()] == [9, 9, 9] and [v["after"] for v in stat.values()] == [5, 5, 5]


IT32 = [f"IT{k:02d}" for k in range(32)]
PSU12 = [f"PSU{k:02d}" for k in range(12)]


def test_overlap_rule_jaccard_or_nested():
    assert NT.overlaps(IT32[:6], IT32) is True                         # nested: 6 inside 32 (Jaccard only 0.19)
    assert NT.overlaps(PSU12, PSU12 + ["X1", "X2"]) is True            # nested the other way
    assert NT.overlaps(IT32[:10], IT32[5:15]) is False                 # 5 shared of 15 (Jaccard 0.33), neither nested
    assert NT.overlaps(IT32[:10], IT32[2:12]) is True                  # 8 shared of 12 (Jaccard 0.67)
    assert NT.overlaps(IT32, PSU12) is False and NT.overlaps(None, IT32) is False and NT.overlaps([], []) is False


def _story_events():
    return [ev(S, "emg:1", "EXIT_WATCH", lens="emergent", name="Computers - Software & Consulting + IT Enabled Services", score=3.0, nullPassed=True, members=IT32[:6]),
            ev(S, "sub:IT", "EXIT_WATCH", lens="sub", name="Computers - Software & Consulting", score=0.5, members=IT32),
            ev(S, "ind:IT", "EXIT_WATCH", lens="industry", name="IT - Software", score=0.7, members=IT32 + ["EXTRA"]),
            ev(S, "sub:PSU", "EXIT_WATCH", lens="sub", name="Public Sector Bank", score=1.0, members=PSU12),
            ev(S, "super:PSU", "EXIT_WATCH", lens="super", name="PSU Banks & PSU Lenders", score=-0.2, members=PSU12 + ["PFC", "RECLTD"]),
            ev(S, "emg:2", "EXIT_WATCH", lens="emergent", name="Public Sector Bank", score=2.0, nullPassed=True, members=PSU12[:7])]


def test_cross_lens_dedupe_merges_stories_headline_by_lens_priority_and_counts_stories_for_the_cap():
    keep, dropped = NT.select_notifications(_story_events(), POL, {})
    assert len(keep) == 2 and not dropped
    heads = {st["group"]: st for st in keep}
    assert set(heads) == {"sub:IT", "super:PSU"}                        # sub beats emergent/industry; super beats sub/emergent
    assert sorted(x["lens"] for x in heads["sub:IT"]["also"]) == ["emergent", "industry"]
    assert sorted(x["lens"] for x in heads["super:PSU"]["also"]) == ["emergent", "sub"]
    assert heads["sub:IT"]["storyScore"] == 3.0 and len(heads["sub:IT"]["storyKeys"]) == 3
    # 6 lens rows, 2 stories: a cap of 2 loses nothing
    assert len(NT.select_notifications(_story_events(), dict(POL, max_per_session=2), {})[0]) == 2


def test_dedupe_is_per_state_and_per_session_and_needs_members():
    evs = _story_events()[:2] + [ev(S, "sub:IT", "EMERGING", name="IT again", members=IT32)]          # same members, other state: separate story
    assert len(NT.merge_stories(evs, POL["lens_priority"])) == 2
    other_day = [ev("2026-10-22", "sub:IT", "EXIT_WATCH", members=IT32), ev(S, "sub:IT2", "EXIT_WATCH", members=IT32)]
    assert len(NT.merge_stories(other_day, POL["lens_priority"])) == 2
    nomem = [ev(S, "a", "EXIT_WATCH"), ev(S, "b", "EXIT_WATCH")]                                    # older alerts without members never merge
    assert len(NT.merge_stories(nomem, POL["lens_priority"])) == 2


def test_cooldown_applies_to_every_group_of_a_story():
    st_events = _story_events()
    keep, _ = NT.select_notifications(st_events, POL, {"emg:1|EXIT_WATCH": "2026-10-21"})      # only the merged emergent row was notified before
    assert [s["group"] for s in keep] == ["super:PSU"]
    stat = NT.policy_over_sessions(st_events, POL)
    assert stat[S] == dict(before=6, after=2)


def test_exit_wording_snapshot_plain_percent_no_adr_no_chasing():
    e = ev(S, "sub:Sugar", "EXIT_WATCH", name="Sugar", leaders=[dict(s="DCMSRIND", ret10=30.0, chasing=True, hint="x"), dict(s="UTTAMSUGAR", ret10=21.0, chasing=False, hint="y")],
           leaderDdAdr=1.8, leaderDdPct=5.9, medAdr=3.5, exc3=-2.0, dist3=10)
    title, lines, detail = NT.notification_message(e)
    assert title == "Sugar is losing steam"
    assert lines[0] == "Its top stocks are down about 6% from their recent high. If you hold any: tighten stops or take some profit."
    assert lines[1] == "Leaders: DCMSRIND, UTTAMSUGAR."
    text = " ".join([title] + lines).lower()
    assert "chasing" not in text and "adr" not in text and "(" not in text
    assert "ADR" in detail[0] and "1.8" in detail[0]                                       # ADR units live only in the log detail
    e2 = dict(e, leaderDdAdr=0.4, leaderDdPct=1.0, exc3=-6.0, medAdr=3.5, dist3=40)         # no drawdown trigger: other plain reasons, max two
    assert NT.notification_message(e2)[1][0] == "The group is about 6% behind the market over 3 days; an unusual share of its stocks are closing weak. If you hold any: tighten stops or take some profit."
    e3 = dict(e, leaderDdAdr=None, leaderDdPct=None, exc3=None, dist3=None)
    assert NT.notification_message(e3)[1][0].startswith("Its momentum is fading.")


def test_emerging_wording_snapshot_names_non_chasing_leaders_only():
    lead = [dict(s="TCS", ret10=22.0, chasing=True, hint=""), dict(s="WIPRO", ret10=20.0, chasing=False, hint=""), dict(s="INFY", ret10=16.0, chasing=False, hint="")]
    e = ev(S, "sub:IT", "EMERGING", name="Computers - Software & Consulting", leaders=lead, accK=9, upK=20, members=IT32)
    e["n"] = 32
    title, lines, _ = NT.notification_message(e)
    assert title == "IT is moving together"
    assert lines[0] == "9 of 32 stocks rising with strong closes. Watch the leaders for a first pullback: WIPRO, INFY."
    stretched = dict(e, leaders=[dict(x, chasing=True) for x in lead])
    assert NT.notification_message(stretched)[1][0] == "9 of 32 stocks rising with strong closes. Leaders already stretched, wait for a pullback."
    assert NT.notification_message(dict(e, accK=0, upK=20))[1][0].startswith("20 of 32 stocks rising. ")
    al = dict(e, also=[dict(lens="emergent", name="Computers - Software & Consulting + Cement", group="emg:1")])
    assert NT.notification_message(al)[1][-1] == "Also seen as: IT + Cement (data-found cluster)."


def test_cooling_wording_and_plain_name_mapping():
    e = ev(S, "sub:Dairy", "COOLING", name="Dairy Products")
    assert NT.notification_message(e)[0] == "Dairy is cooling off"
    cfg = NT.load_config(NT.CONFIG)
    assert NT.plain_name("Public Sector Bank", cfg) == "PSU banks" and NT.plain_name("Mystery Group", cfg) == "Mystery Group"
    assert NT.plain_name("Sugar + Aerospace & Defense", cfg) == "Sugar + Defence"


def test_digest_headline_snapshot_plain_and_merged():
    cfg = NT.load_config(NT.CONFIG)
    evs = _story_events() + [ev(S, "sub:Dairy", "COOLING", name="Dairy Products", members=["D1", "D2", "D3"])]
    title, lines, detail = NT.digest_message(evs, cfg)
    assert title == "Tonight: 2 groups losing steam (PSU banks and lenders, IT), 0 new groups moving, 1 cooling off (Dairy)."
    assert len(lines) == 3 and lines[-1].startswith("Dairy is cooling off")
    assert "(also seen as: " in lines[0] and len(detail) == 7                              # 6 exit rows + 1 cooling row, every one in the log detail
    t2, l2, _ = NT.digest_message([ev(S, "sub:Sugar", "EMERGING", name="Sugar", members=["A"] * 1)], cfg)
    assert t2 == "Tonight: 0 groups losing steam, 1 new group moving (Sugar)."


def test_digest_lists_every_transition_including_cooling_and_dropped(nenv, senders, capsys):
    NT.run(dry_run=True, config_path=nenv["cfg"]())
    out = capsys.readouterr().out
    assert "digest: Tonight: 1 group losing steam (X), 2 new groups moving (Sugar, Ind), 1 cooling off (Agri)." in out
    assert "Agri is cooling off" in out and "Ind is moving together" in out and "ACTIVE" not in out.split("digest:")[1].split("digest only")[0]
    assert "digest only: COOLING Agri [super] - state not notified" in out
    assert "digest only: EMERGING Ind [industry] - lens not notified" in out


def test_dry_run_prints_and_touches_nothing(nenv, senders, capsys):
    rep = NT.run(dry_run=True, config_path=nenv["cfg"]())
    out = capsys.readouterr().out
    assert "[dry-run] notification: X is losing steam  -> log, toast" in out and "notification: Sugar is moving together" in out
    assert "cooling" not in out.split("digest:")[0] and "Old" not in out
    assert "telegram" not in out.split("(nothing sent")[0].replace("digest only", "")
    assert senders["toast"] == [] and senders["telegram"] == []
    assert not (nenv["tmp"] / "alerts.log").exists() and not (nenv["tmp"] / "sent.json").exists()
    assert rep["pending"] == 5 and len(rep["notified"]) == 2 and rep["dry_run"] is True and rep["digest"] is True


def test_real_run_with_mocked_senders_notifies_digests_and_dedupes(nenv, senders, capsys):
    rep = NT.run(config_path=nenv["cfg"]())
    assert rep["channels"] == {"log": "ok", "toast": "ok", "telegram": "off"}
    assert len(senders["toast"]) == 3 and senders["telegram"] == []        # 2 notifications + 1 digest; telegram OFF by default
    assert senders["toast"][0][0] == "X is losing steam"                    # the exit goes first
    assert senders["toast"][-1][0].startswith("Tonight:")
    st = json.load(open(nenv["tmp"] / "sent.json"))
    assert len(st["sent"]) == 4 and st["last"] == {"sub:X|EXIT_WATCH": S, "sub:Sugar|EMERGING": S}
    assert NT.event_key(ev(S, "sub:Act", "ACTIVE")) not in st['sent']  # never delivered by notification or digest
    log = (nenv["tmp"] / "alerts.log").read_text(encoding="utf-8")
    assert "[notification] X is losing steam" in log and "[digest] Tonight:" in log and "Agri is cooling off" in log
    assert "detail: EXIT_WATCH X [sub] score -1.0" in log                   # technical rule text only in the log detail
    again = NT.run(config_path=nenv["cfg"]())
    assert again["pending"] == 1 and not again['digest'] and len(senders["toast"]) == 3  # ACTIVE stays unsent; no empty digest
    assert log == (nenv["tmp"] / "alerts.log").read_text(encoding="utf-8")


def test_digest_can_be_routed_to_the_log_only(nenv, senders):
    c = json.load(open(nenv["cfg"](), encoding="utf-8"))
    c["digest"] = dict(enabled=True, channels=["log"], max_lines=40)
    p = nenv["tmp"] / "n2.json"
    p.write_text(json.dumps(c), encoding="utf-8")
    NT.run(config_path=str(p))
    assert len(senders["toast"]) == 2                                      # digest went to the log only
    assert "[digest]" in (nenv["tmp"] / "alerts.log").read_text(encoding="utf-8")


def test_telegram_needs_config_on_and_both_env_keys_and_never_prints_secrets(nenv, senders, capsys):
    NT.run(dry_run=True, config_path=nenv["cfg"](telegram=True))
    out = capsys.readouterr().out
    assert "-> log, toast, telegram" in out
    assert "FAKE_TEST_TOKEN_123" not in out and "do-not-read" not in out
    nenv["env"].write_text("TELEGRAM_BOT_TOKEN=FAKE_TEST_TOKEN_123\n", encoding="utf-8")            # chat id missing
    NT.run(dry_run=True, config_path=nenv["cfg"](telegram=True))
    out = capsys.readouterr().out
    assert "missing in .env" in out and "-> log, toast" in out and "-> log, toast, telegram" not in out
    assert "FAKE_TEST_TOKEN_123" not in out
    nenv["env"].write_text("TELEGRAM_BOT_TOKEN=FAKE_TEST_TOKEN_123\nTELEGRAM_CHAT_ID=42\n", encoding="utf-8")
    rep = NT.run(config_path=nenv["cfg"](telegram=True))
    assert rep["channels"]["telegram"] == "ok" and len(senders["telegram"]) == 3
    assert "FAKE_TEST_TOKEN_123" not in capsys.readouterr().out


@pytest.mark.parametrize("env_text", [None, "", "TELEGRAM_BOT_TOKEN=\nTELEGRAM_CHAT_ID=\n", "TELEGRAM_BOT_TOKEN=FAKE_TEST_TOKEN_123\nTELEGRAM_CHAT_ID=\n",
                                      "TELEGRAM_CHAT_ID=42\n"])
def test_telegram_enabled_with_empty_or_missing_credentials_skips_with_a_reason(nenv, senders, capsys, env_text):
    if env_text is None:
        nenv["env"].unlink()
    else:
        nenv["env"].write_text(env_text, encoding="utf-8")
    for dry in (True, False):
        rep = NT.run(dry_run=dry, config_path=nenv["cfg"](telegram=True))                 # must never raise
        out = capsys.readouterr().out
        assert "telegram enabled but TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing in .env - skipped" in out
        assert "FAKE_TEST_TOKEN_123" not in out
        assert senders["telegram"] == []
        if not dry:
            assert rep["channels"]["telegram"] == "off" and rep["channels"]["log"] == "ok"
            assert NT.run(config_path=nenv["cfg"](telegram=True))["pending"] == 1           # only the undelivered ACTIVE row remains


def test_load_env_reads_only_the_two_telegram_keys(nenv):
    assert NT.load_env(str(nenv["env"])) == {"TELEGRAM_BOT_TOKEN": "FAKE_TEST_TOKEN_123", "TELEGRAM_CHAT_ID": "42"}
    assert NT.load_env(str(nenv["tmp"] / "nope.env")) == {}


def test_toast_script_escapes_xml_and_quotes_and_targets_winrt():
    s = NT.toast_script("A & B <x>", "it's \"ok\" & done")
    assert "Windows.UI.Notifications.ToastNotificationManager" in s and "CreateToastNotifier" in s
    assert "&amp;" in s and "&lt;x&gt;" in s and "it''s" in s


def test_toast_failure_does_not_block_dedupe_and_does_not_raise(nenv, monkeypatch):
    monkeypatch.setattr(NT, "send_toast", lambda *a, **k: (False, "boom"))
    rep = NT.run(config_path=nenv["cfg"]())
    assert rep["channels"]["toast"].startswith("failed") and rep["channels"]["log"] == "ok"
    assert NT.run(config_path=nenv["cfg"]())["pending"] == 1


def test_emergent_events_and_output_carry_the_null_calibration_flag(radar, out):
    emg = [e for e in radar.events if e["lens"] == "emergent"]
    assert all("nullPassed" in e for e in radar.events) and all(isinstance(e["nullPassed"], bool) for e in emg)
    assert all(e["nullPassed"] is None for e in radar.events if e["lens"] != "emergent")
    for g in out["emergentClusters"]:
        assert set(g["emergent"]) == {"meanRho", "rhoUsed", "nullPassed", "nullClusters"} and g["emergent"]["rhoUsed"] >= 0.6
    rho, passed, cnt = CR.null_calibration(100, 20)
    assert rho >= 0.6 and isinstance(passed, bool) and CR.null_calibrated_rho(100, 20) == rho
