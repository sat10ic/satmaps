"""PE_TESTKIT run engine.

Fills (index 0 of every forward array = entry bar = signal session + 1):
  E2  buy at the next open; filled when that open is above the stop.
  E1  buy-stop at the signal reference; filled when the high trades through ref + 1 tick; fill at max(ref, open).
  E3  limit at the reference; filled when the low (or the open) trades through ref - 1 tick; fill at min(ref, open).
  Same-bar stop-first: the stop is tested before the target, the trail and the breakeven arming on every bar.
  Gap at the open from day 2 (index >= 1): an open at or through the stop fills at the open. On the entry bar the stop fills at
  the stop price (no gap rule on day 1). An E2 entry that opens at or below its stop is refused and counted.
  Breakeven arms on the bar whose high reaches +R; the stop moves to entry from the NEXT bar.
  EMA21 trails: two closes below EMA21 (R55), or R81 (the second close is also below the prior low): exit at the next open.
Costs: snipe_ledger.tier_costs(tier) is the TOTAL cost (buy rate x entry + sell rate x exit), expressed in R.
Controls: matched random draws from the SAME (router, phase) cell, the same date window (+-CTRL_WINDOW sessions), the same
liquidity tier and the same stop distance in ADR units. Controls use the same entry, exit, breakeven and target rules.
Statistics: date- and stock-clustered bootstrap (wider interval, larger p), N_eff on the win/loss sequence, and BH-FDR across
every trial in the append-only trial ledger.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from . import design as D
from . import ops, stats, trials, universe, verdict
from .design import LIQ_TIERS, Spec

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
TICK = 0.05
EPS = 1e-9
COOLDOWN = 5
K_CTRL = 10
CTRL_WINDOW = 20
SURVIVORSHIP = ("Survivorship: the panel is every stock the bhav_store holds bars for inside the window, including names that stopped "
                "trading (delisted or suspended) before the last session. Stocks absent from the store are not counted anywhere. "
                "The universe is as-of trailing turnover, so no name is admitted from its later history.")


def _ledger():
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import snipe_ledger  # noqa: WPS433  (read-only: tier_costs, liquidity_tier_cr)
    return snipe_ledger


def tier_codes(m20_lakh) -> np.ndarray:
    """Index into LIQ_TIERS from trailing median turnover in lakh. Mirrors snipe_ledger.liquidity_tier_cr (unknown -> lt10cr)."""
    cr = np.asarray(m20_lakh, dtype=float) / 100.0
    with np.errstate(invalid="ignore"):
        code = np.where(cr >= 50.0, 0, np.where(cr >= 10.0, 1, 2))
    return np.where(np.isfinite(cr), code, 2).astype(np.int8)


def cost_tables():
    L = _ledger()
    cb = np.array([L.tier_costs(t)[0] for t in LIQ_TIERS], dtype=float)
    cs = np.array([L.tier_costs(t)[1] for t in LIQ_TIERS], dtype=float)
    return cb, cs


def _num(x):
    try:
        return float(x) if x is not None else np.nan
    except (TypeError, ValueError):
        return np.nan


def prepare(P: dict, states: dict, etf=None, window=None, results_path=None, industry_map=None) -> dict:
    """Causal context: liquid universe, tier codes, EMA21 and the (router, phase) cell of every session.
    window=(first, last) restricts SIGNAL and CONTROL dates; indicators still use the full warm-up history."""
    dates = list(P["dates"])
    in_window = np.ones(len(dates), dtype=bool)
    if window is not None:
        in_window = np.array([window[0] <= d <= window[1] for d in dates], dtype=bool)
    router = np.array([(states.get(d) or {}).get("router") or "UNKNOWN" for d in dates], dtype=object)
    phase = np.array([(states.get(d) or {}).get("phase") or "UNKNOWN" for d in dates], dtype=object)
    liq, m20 = universe.liquid_universe(P["turn"], P["c"], P["prev"], etf)
    ema21 = ops.ema(P["c"], 21)
    cells: dict = {}
    cellcode = np.full(len(dates), -1, dtype=np.int32)
    for t, (r, p) in enumerate(zip(router, phase)):
        if r == "UNKNOWN" or p == "UNKNOWN":
            continue
        cellcode[t] = cells.setdefault((r, p), len(cells))
    from . import joints  # noqa: WPS433  (round 2: anchors and joint inputs, all as-of)
    T, N = P["c"].shape
    dsf = np.array([_num((states.get(d) or {}).get("days_since_flush")) for d in dates], dtype=float)
    reclaim = np.array([_num((states.get(d) or {}).get("reclaim_stage")) for d in dates], dtype=float)
    first_rot = [((states.get(d) or {}).get("first_rotation_5d") or []) for d in dates]
    filings = joints.results_filings(dates, P["syms"], path=results_path)
    extras = dict(dsf=dsf, reclaim_stage=reclaim, first_rotation=first_rot,
                  industry_of=joints.load_industry(P["syms"], industry_map), listing=joints.listing_index(P),
                  results_5d=joints.results_5d_mask(T, N, filings), results_day0=joints.results_day0_mask(T, N, filings))
    return dict(P=P, dates=dates, router=router, phase=phase, liq=liq, m20=m20, ema21=ema21, **extras,
                tier=tier_codes(m20), cellcode=cellcode, cells={v: k for k, v in cells.items()}, in_window=in_window)


def simulate(mode, ref, stop, adr, cb, cs, O, H, L, C, E21, exit_rule, hard_k, be=None, tp=None):
    """Vectorised trade simulator. O, H, L, C, E21: (M, K) forward bars with column 0 = entry bar."""
    ref, stop, adr, cb, cs = (np.asarray(x, dtype=float) for x in (ref, stop, adr, cb, cs))
    O, H, L, C, E21 = (np.asarray(x, dtype=float) for x in (O, H, L, C, E21))
    M, K = O.shape
    risk = ref - stop
    finite_bars = np.isfinite(O).all(1) & np.isfinite(H).all(1) & np.isfinite(L).all(1) & np.isfinite(C).all(1)
    base = np.isfinite(ref) & np.isfinite(stop) & np.isfinite(adr) & (adr > 0) & (risk > 0) & finite_bars
    o0, h0, l0 = O[:, 0], H[:, 0], L[:, 0]
    if mode == "E2":
        entry = o0.copy()
        fill = base & (o0 > stop)
    elif mode == "E1":
        entry = np.maximum(ref, o0)
        fill = base & (h0 >= ref + TICK - EPS)
    elif mode == "E3":
        entry = np.minimum(ref, o0)
        fill = base & ((o0 <= ref - TICK + EPS) | (l0 <= ref - TICK + EPS))
    else:
        raise ValueError(f"entry mode {mode!r}")
    fill = fill & (entry > stop)
    alive = fill.copy()
    sp = stop.copy()
    xp = np.full(M, np.nan)
    xd = np.zeros(M, dtype=np.int16)
    xk = np.zeros(M, dtype=np.int8)
    pend = np.zeros(M, dtype=bool)
    tgt = None
    if tp is not None:
        tgt_ok = np.isfinite(tp)
        tgt = entry + np.where(tgt_ok, tp, 0.0) * risk
    else:
        tgt_ok = np.zeros(M, dtype=bool)
    be_v = None
    be_ok = np.zeros(M, dtype=bool)
    if be is not None:
        be_ok = np.isfinite(be)
        be_v = np.where(be_ok, be, 0.0)

    def _close(m, px, k, kind):
        xp[m] = np.broadcast_to(px, (M,))[m]
        xd[m] = k + 1
        xk[m] = kind
        return m

    for k in range(K):
        o, h, l, c = O[:, k], H[:, k], L[:, k], C[:, k]
        if k >= 1 and exit_rule != "HOLD":
            alive &= ~_close(alive & pend, o, k, 4)
        if k >= 1:
            alive &= ~_close(alive & (o <= sp + EPS), o, k, 2)
        alive &= ~_close(alive & (l <= sp + EPS), sp, k, 1)
        if tgt is not None:
            alive &= ~_close(alive & tgt_ok & (h >= tgt - EPS), np.maximum(tgt, o), k, 3)
        if exit_rule == "HOLD" and k == hard_k - 1:
            alive &= ~_close(alive, c, k, 6)
        if be_v is not None:
            arm = alive & be_ok & (h >= entry + be_v * risk - EPS)
            sp = np.where(arm, np.maximum(sp, entry), sp)
        if exit_rule != "HOLD" and k < K - 1:
            if k >= 1:
                below = c < E21[:, k]
                pb = C[:, k - 1] < E21[:, k - 1]
                if exit_rule == "EMA21_R55":
                    pend = alive & below & pb
                else:
                    pend = alive & below & pb & (c < L[:, k - 1])
            else:
                pend = np.zeros(M, dtype=bool)
    rem = alive.copy()
    xp[rem] = C[rem, K - 1]
    xd[rem] = K
    xk[rem] = 6
    good = fill & np.isfinite(xp)
    with np.errstate(all="ignore"):
        gross = (xp - entry) / risk
        cost = (cb * entry + cs * xp) / risk
        net = gross - cost
        netadr = ((xp - entry) - (cb * entry + cs * xp)) / adr
    nan = np.full(M, np.nan)
    return dict(filled=good, entry=np.where(good, entry, nan), exitp=np.where(good, xp, nan), risk=np.where(good, risk, nan),
                grossR=np.where(good, gross, nan), netR=np.where(good, net, nan), netADR=np.where(good, netadr, nan),
                cost_R=np.where(good, cost, nan), day=np.where(good, xd, 0), kind=np.where(good, xk, 0),
                refused_entry_below_stop=int((base & ~fill).sum()))


def _forward(ctx: dict, t: np.ndarray, j: np.ndarray, K: int) -> dict:
    P = ctx["P"]
    rows = t[:, None] + 1 + np.arange(K)[None, :]
    cols = np.broadcast_to(j[:, None], rows.shape)
    return dict(O=P["o"][rows, cols], H=P["h"][rows, cols], L=P["l"][rows, cols], C=P["c"][rows, cols],
                E21=ctx["ema21"][rows, cols], rows=rows)


def _be_array(spec: Spec, routers) -> np.ndarray | None:
    if not spec.be_R:
        return None
    out = np.full(len(routers), np.nan)
    for i, r in enumerate(routers):
        v = spec.be_for(r)
        if v is not None:
            out[i] = v
    return out


def _simulate_set(spec: Spec, ctx: dict, t, j, ref, stop, adr, tier, cb_tab, cs_tab):
    rule, hard = spec.exit[0], spec.horizon()
    fw = _forward(ctx, t, j, hard)
    routers = [ctx["router"][x] for x in t]
    be = _be_array(spec, routers)
    tp = None if spec.tp_R is None else np.full(len(t), float(spec.tp_R))
    sim = simulate(spec.entry_mode, ref, stop, adr, cb_tab[tier], cs_tab[tier], fw["O"], fw["H"], fw["L"], fw["C"], fw["E21"],
                   rule, hard, be=be, tp=tp)
    return sim, fw


def signal_events(spec: Spec, ctx: dict, sig) -> dict:
    """Events: intended-state cell x mechanism x joint filters x ADR stop band, with a per-stock cooldown."""
    ok, ref, stop, adr = sig
    P = ctx["P"]
    T, N = ok.shape
    H = spec.horizon()
    allowed = np.array([spec.allows(r, p) for r, p in zip(ctx["router"], ctx["phase"])], dtype=bool)
    within = np.arange(T) <= (T - 1 - H)
    with np.errstate(invalid="ignore", divide="ignore"):
        d_adr = (ref - stop) / adr
    band = (d_adr >= D.ADR_BAND[0]) & (d_adr <= D.ADR_BAND[1])
    base = (ok & ctx["liq"] & allowed[:, None] & within[:, None] & band & ctx["in_window"][:, None]
            & np.isfinite(ref) & np.isfinite(stop) & np.isfinite(adr) & (adr > 0))
    if spec.mechanism is not None:
        base &= D.mechanism_mask(spec.mechanism, P)
    from . import joints  # noqa: WPS433
    if spec.anchor != "SIGNAL_DAY":
        base &= joints.anchor_mask(spec.anchor, spec.anchor_n, ctx)
    for dim, vals in spec.joint:
        if dim == "liquidity":
            base &= np.isin(ctx["tier"], [LIQ_TIERS.index(v) for v in vals])
        elif dim == "catalyst":
            if "RESULTS_5D" in vals:
                base &= ctx["results_5d"]
        elif dim == "stage":
            from . import stageview  # noqa: WPS433  (round 4: stage.stage2_at on bars <= t)
            keep = np.zeros_like(base)
            for t, j in np.argwhere(base):
                if "STAGE2" in vals and stageview.stage2_fired(P, int(j), int(t)):
                    keep[t, j] = True
            base = keep
        elif dim == "footprint":
            keep = np.zeros_like(base)
            for t, j in np.argwhere(base):
                if joints.footprint_class(P, int(j), int(t)) in vals:
                    keep[t, j] = True
            base = keep
    et, ej = [], []
    for j in range(N):
        last = -10 ** 9
        for t in np.flatnonzero(base[:, j]):
            if t - last >= COOLDOWN:
                et.append(int(t))
                ej.append(j)
                last = t
    t_arr = np.asarray(et, dtype=np.int64)
    j_arr = np.asarray(ej, dtype=np.int64)
    return dict(t=t_arr, j=j_arr, ref=ref[t_arr, j_arr], stop=stop[t_arr, j_arr], adr=adr[t_arr, j_arr],
                d_adr=d_adr[t_arr, j_arr], tier=ctx["tier"][t_arr, j_arr], cell=ctx["cellcode"][t_arr], n_base=int(base.sum()))


def draw_controls(spec: Spec, ctx: dict, ev: dict, adr_all: np.ndarray, rng, k_ctrl: int = K_CTRL, window: int = CTRL_WINDOW) -> dict:
    """Matched controls: same (router, phase) cell, same date window, same liquidity tier, same stop distance in ADR units."""
    P = ctx["P"]
    T, _ = P["c"].shape
    H = spec.horizon()
    cc = ctx["cellcode"]
    pool = (ctx["liq"] & np.isfinite(P["c"]) & np.isfinite(adr_all) & (adr_all > 0) & ctx["in_window"][:, None])
    c_t, c_j, c_ref, c_stop, c_adr, c_ev = [], [], [], [], [], []
    n_nocand = 0
    for e in range(len(ev["t"])):
        t0 = int(ev["t"][e])
        lo, hi = max(0, t0 - window), min(T - 1 - H, t0 + window)
        seg = slice(lo, hi + 1)
        mask = (cc[seg] == ev["cell"][e])[:, None] & pool[seg] & (ctx["tier"][seg] == ev["tier"][e])
        mask[:, int(ev["j"][e])] = False
        cand = np.argwhere(mask)
        if len(cand) < 3:
            n_nocand += 1
            continue
        pick = cand[rng.choice(len(cand), size=min(k_ctrl, len(cand)), replace=False)]
        for dt_i, j in pick:
            tt = lo + int(dt_i)
            ref_c = float(P["c"][tt, j])
            adr_c = float(adr_all[tt, j])
            c_t.append(tt)
            c_j.append(int(j))
            c_ref.append(ref_c)
            c_stop.append(ref_c - float(ev["d_adr"][e]) * adr_c)
            c_adr.append(adr_c)
            c_ev.append(e)
    t_a = np.asarray(c_t, dtype=np.int64)
    j_a = np.asarray(c_j, dtype=np.int64)
    e_a = np.asarray(c_ev, dtype=np.int64)
    return dict(t=t_a, j=j_a, ref=np.asarray(c_ref, dtype=float), stop=np.asarray(c_stop, dtype=float),
                adr=np.asarray(c_adr, dtype=float), tier=ctx["tier"][t_a, j_a] if t_a.size else np.zeros(0, np.int8),
                ev=e_a, n_nocand=n_nocand)


def _daily_strategy(ctx: dict, sim: dict, fw: dict, cb_t, cs_t):
    """Equal-weight average daily return of open positions, net of entry and exit cost rates (fraction of price).
    Returns (daily_return per calendar index, count of open positions per index)."""
    T = len(ctx["dates"])
    tot = np.zeros(T)
    cnt = np.zeros(T)
    for m in np.flatnonzero(sim["filled"]):
        xd = int(sim["day"][m])
        prev = float(sim["entry"][m])
        for k in range(xd):
            row = int(fw["rows"][m, k])
            px = float(sim["exitp"][m]) if k == xd - 1 else float(fw["C"][m, k])
            r = px / prev - 1.0
            if k == 0:
                r -= float(cb_t[m])
            if k == xd - 1:
                r -= float(cs_t[m])
            tot[row] += r
            cnt[row] += 1.0
            prev = px
    out = np.where(cnt > 0, tot / np.maximum(cnt, 1.0), 0.0)
    return out, cnt


def run_spec(spec: Spec, ctx: dict, sig, *, seed: int = stats.SEED, register: bool = True, trials_path=None,
             pipeline_check: bool = False, extra: dict | None = None) -> dict:
    """Runs one spec inside its intended states, registers the trial (append-only) and returns the graded result."""
    spec.validate()
    ok, ref_a, stop_a, adr_a = sig
    if ok.shape != ctx["P"]["c"].shape:
        raise ValueError("signal arrays do not match the panel")
    cb_tab, cs_tab = cost_tables()
    ev = signal_events(spec, ctx, sig)
    sim, fw = _simulate_set(spec, ctx, ev["t"], ev["j"], ev["ref"], ev["stop"], ev["adr"], ev["tier"], cb_tab, cs_tab)
    rng = np.random.default_rng(seed)
    ctl = draw_controls(spec, ctx, ev, adr_a, rng)
    csim = None
    if ctl["t"].size:
        csim, _ = _simulate_set(spec, ctx, ctl["t"], ctl["j"], ctl["ref"], ctl["stop"], ctl["adr"], ctl["tier"], cb_tab, cs_tab)

    f = sim["filled"]
    idx_f = np.flatnonzero(f)
    netR = sim["netR"][idx_f]
    dates_f = ev["t"][idx_f]
    stocks_f = ev["j"][idx_f]
    order = np.argsort(dates_f, kind="stable")
    wl = (netR[order] > 0).astype(float)
    neff = stats.n_eff(wl) if wl.size else 0.0
    two = stats.two_way(netR, dates_f, stocks_f, seed=seed) if netR.size else None
    split = int(np.median(dates_f)) if dates_f.size else 0
    first = netR[dates_f <= split]
    second = netR[dates_f > split]

    lift = np.full(len(ev["t"]), np.nan)
    n_ctrl_f = 0
    if csim is not None:
        cf = csim["filled"]
        n_ctrl_f = int(cf.sum())
        sum_c = np.zeros(len(ev["t"]))
        n_c = np.zeros(len(ev["t"]))
        np.add.at(sum_c, ctl["ev"][cf], csim["netR"][cf])
        np.add.at(n_c, ctl["ev"][cf], 1.0)
        ok_l = (n_c >= 3) & f
        lift[ok_l] = sim["netR"][ok_l] - sum_c[ok_l] / n_c[ok_l]
    fin = np.isfinite(lift)
    lf = lift[fin]
    lift_two = stats.two_way(lf, ev["t"][fin], ev["j"][fin], seed=seed + 3) if lf.size else None

    daily, daily_n = _daily_strategy(ctx, sim, fw, cb_tab[ev["tier"]], cs_tab[ev["tier"]])
    res = dict(
        spec=spec.name, spec_sha256=spec.sha(), setup=spec.setup, intended_states=[list(x) for x in spec.intended_states],
        entry_mode=spec.entry_mode, exit=list(spec.exit), be_R=[list(x) for x in spec.be_R], tp_R=spec.tp_R,
        mechanism=spec.mechanism, joint=[[d, list(v)] for d, v in spec.joint], window=[ctx["dates"][0], ctx["dates"][-1]],
        n_base_signals=ev["n_base"], n_events=int(len(ev["t"])), n_filled=int(f.sum()),
        n_refused_entry_below_stop=int(sim["refused_entry_below_stop"]),
        sessions_filled=int(np.unique(dates_f).size), stocks_filled=int(np.unique(stocks_f).size),
        netR_mean=float(netR.mean()) if netR.size else None,
        netR_ci95=[two[1], two[2]] if two and two[1] is not None else None,
        p_two_sided=two[3] if two else None,
        win_rate=float((netR > 0).mean()) if netR.size else None,
        netADR_mean=float(sim["netADR"][idx_f].mean()) if idx_f.size else None,
        halves_netR_mean=[float(first.mean()) if first.size else None, float(second.mean()) if second.size else None],
        half_split_session=ctx["dates"][split] if dates_f.size else None,
        n_eff=float(neff), n_eff_ratio=(float(neff) / wl.size) if wl.size else None,
        controls_drawn=int(ctl["t"].size), controls_filled=n_ctrl_f, controls_no_candidate_events=int(ctl["n_nocand"]),
        lift_mean=float(lf.mean()) if lf.size else None,
        lift_ci95=[lift_two[1], lift_two[2]] if lift_two and lift_two[1] is not None else None,
        lift_p_two_sided=lift_two[3] if lift_two else None, lift_events=int(lf.size),
        exit_kind_counts={int(k): int((sim["kind"][idx_f] == k).sum()) for k in np.unique(sim["kind"][idx_f])} if idx_f.size else {},
        daily_positions_days=int((daily_n > 0).sum()),
        survivorship=SURVIVORSHIP, pipeline_check=bool(pipeline_check), extra=extra or {},
    )
    if register:
        rec = trials.append_trial(dict(spec=spec.name, spec_sha256=spec.sha(), n_filled=res["n_filled"], netR_mean=res["netR_mean"],
                                       netR_ci95=res["netR_ci95"], p_two_sided=res["p_two_sided"], seed=seed,
                                       pipeline_check=bool(pipeline_check), window=res["window"]), trials_path)
        qs = trials.bh_q_all(trials_path)
        res["trial_id"] = rec["trial_id"]
        res["q_fdr_all_trials"] = qs.get(rec["trial_id"])
        res["n_trials_in_ledger"] = len(qs)
    else:
        res["trial_id"] = None
        res["q_fdr_all_trials"] = None
        res["n_trials_in_ledger"] = None
    ci = res["netR_ci95"] or [None, None]
    res["verdict"] = verdict.state_verdict(n=res["n_filled"], sessions=res["sessions_filled"], ci_lo=ci[0], ci_hi=ci[1],
                                           mean=res["netR_mean"], half_means=res["halves_netR_mean"], q_fdr=res["q_fdr_all_trials"])
    res["_daily_returns"] = daily
    return res
