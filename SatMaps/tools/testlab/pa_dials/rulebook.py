"""The rulebook: every dial and value with a one-line meaning, the validity rules, exact version counts, and the frozen PROTOCOL that is hashed
into the pre-registration. `write_rulebook()` emits design/data/pa_dials/rulebook.md and rulebook_spec.json from the same objects."""
from __future__ import annotations

import json
from pathlib import Path

from . import consts as K
from . import variants as V
from .setups import CAP, FILL_WINDOW, LC_WIN, SETUPS, STRONG_REJ

OUT = Path(__file__).resolve().parents[3] / "design" / "data" / "pa_dials"
VERSIONS_MANIFEST = OUT / "versions_manifest.json"

CHARTS = {
    "now": "daily (D) and weekly (W) setup charts; trigger chart = the same chart or one step lower (a weekly setup may trigger on daily bars)",
    "later": "Dhan minute bars: 15m, 75m (5 per session) and daily; a daily setup would trigger on 75m. Not built: a chart is just another Bars object",
    "usable_after_close": "a higher-chart bar is used only after its close (weekly bars are matched to daily via the last session of the week; a daily bar sees the last COMPLETE weekly bar)",
    "atr": f"Wilder {K.ATR_N} of PRIOR bars only (the value at bar t averages true ranges through t-1; seed = mean of the first {K.ATR_N} true ranges), computed per chart",
    "adjustment": f"EQ series only; bars before a corporate action are scaled by PREV_CLOSE/previous close where that ratio differs from 1 by more than {K.ADJ_THRESH}",
    "universe": f"median 20-session turnover >= Rs {K.TURN_MIN_LAKH / 100:.0f} Cr and close >= Rs {K.MIN_CLOSE:.0f} as of the signal bar; tiers: large >= Rs {K.LARGE_CR:.0f} Cr, mid Rs {K.MID_CR:.0f}-{K.LARGE_CR:.0f} Cr, small below; MIN_CLOSE is tested on the RAW close; ETFs / index funds / liquid and gilt funds are EXCLUDED (NSE_ETF_list.csv, a name rule BEES|ETF|IETF suffix, LIQUID*/CASH* prefix, GILT anywhere, and a 120-session median daily range < 0.4% as of t) from the universe, the breadth / pocket / failure-rate series and the twin pool",
}

DETECTORS = {
    "swing": "pivot high at i with strength k: H[i] > max(H[i-k..i-1]) and H[i] >= max(H[i+1..i+k]); lows mirror; KNOWN only from bar i+k (the right-hand bars must have closed)",
    "trend": "up = last two swing highs rising AND last two swing lows rising; down = both falling; from confirmed swings only",
    "bos": "first CLOSE above the last confirmed swing high (state as of the previous bar) while the trend is up",
    "choch": "first CLOSE above the last confirmed swing high (state as of the previous bar) while the trend is down (a change of character after a down sequence); the bearish mirror (first close below the last confirmed swing low in an up trend) is the structure exit",
    "level": "a CLUSTER of same-side swings within tol x ATR of the cluster mean (sequential); active from the knowable bar of its m-th swing at the mean of its first m swings; line (zero width) or box (half-width tol x ATR)",
    "touch": "a bar whose range intersects the zone after activation; consecutive touching bars are one episode; a close through the zone bottom kills a support",
    "trend_line": "ascending line through the last two confirmed swing lows (slope > 0); touches = 2, or 3 when the third-last swing low also lies within tol x ATR of the line; dead after any close more than tol x ATR below it",
    "demand_zone": f"a run of 2-5 consecutive up-closing candles whose open-to-close move covers 1.5-3 ATR (ATR before the run); zone = high-low of the candle before the run; one zone per base candle (earliest completion); first return = first bar whose low enters the zone",
    "fvg": "bullish three-candle gap at bar a: low[a] > high[a-2] and size >= fvg_min x ATR; zone = [high[a-2], low[a]]; the middle candle is a-1",
    "sweep": "low pierces the last confirmed swing low (state as of the previous bar) by >= depth x ATR, then the first close back above that level within reclaim_bars bars (the pierce bar included)",
    "candles": f"rejection = lower wick >= {STRONG_REJ:.0%} of the bar range; engulfing = bullish body engulfing the prior bearish body; gap up = open above the prior high",
}

SETUP_DOC = {
    "level_bounce": "long off a support level cluster: first touch episode bar whose close is not below the zone bottom (confirmation decides how strict)",
    "breakout": "first close above a resistance cluster's zone top (fresh = no earlier close-above since the swing); the BO100 dials add prior move, breakout-bar DCR and later-bar confirmation",
    "flip_zone": "broken resistance retested from above: a close above the zone top, then a touch within the retest window with no close below the zone bottom",
    "trend_pullback": "trend up, pullback from the last swing high of at least pb_depth ATR that holds above the last swing low, then the first up bar closing above the prior high",
    "trend_line": "first touch episode on the ascending trend line (price within tol x ATR above it) that does not close more than tol x ATR below it",
    "bos_continuation": "break of structure with the trend (see detectors)",
    "choch_reversal": "change of character after a down sequence (see detectors)",
    "sweep_reclaim": "liquidity sweep of the last swing low reclaimed within reclaim_bars bars",
    "demand_zone": "first return into a demand zone (close not below the zone bottom)",
    "fair_value_gap": "first return into a bullish FVG (close not below the gap bottom); stop reference may be the FVG middle candle",
}

DIAL_DOC = {
    "setup": "one of the ten setups",
    "tf": "setup chart: D daily, W weekly",
    "trigger": "same = orders on the setup chart's own next bar; lower = weekly setup, orders on the next DAILY bar after the weekly close",
    "confirm": {"none": "signal = the raw event bar", "close_back": "the signal bar closes above the zone top (level-type setups only)",
                "rejection": "signal bar is a rejection (long lower-wick) candle", "engulfing": "signal bar is a bullish engulfing candle",
                "either": "rejection or engulfing", "lower_bos": "weekly setup + daily trigger: a daily BOS up within 10 daily bars after the weekly close; entry after that bar",
                "hammer_after_bo": "BO100 (A2): breakout bar skipped; within confirm_window sessions a hammer closing back above the zone top, no close below the zone bottom meanwhile. LAB DEFAULT geometry (transcript gives none): lower wick >= 2 x body, DCR >= 0.65",
                "engulf_after_nr": "BO100 (A3): bullish engulfing bar right after a narrow-range (NR4) pause day",
                "gap_up_hold": "BO100 (A4): open above the breakout bar's high, low above the prior close, DCR >= 0.65 (LAB DEFAULT DCR); the as-taught 'skip if the stop is too wide' cap is not modelled",
                "ma_bounce_post_bo": "BO100 (A5): FIRST pullback touch (touch count 1) of a rising EMA10/20/50 from above that closes back above it, up bar",
                "ma_reclaim_after_failed_bo_at": "BO100 (A6), OWN detector (not ema50_break_retest_at, which is a break above EMA50 retested 2-8 sessions later): the breakout closes back below the pivot or the EMA20, then the first close back above that EMA20, all inside the 1-3 session window (MA = EMA20 is a lab choice: the transcript names none)",
                "any_after_bo": "BO100: the first bar matching any of the five"},
    "confirm_window": "BO100 later-bar confirmation: sessions after the breakout bar in which the confirmation may appear (1, 2, 3); None otherwise",
    "entry": {"next_open": "market fill at the next trigger bar's open (slippage cost)", "limit": "buy limit at the level zone top, live FILL_WINDOW bars, fills only on trade-through at the limit price (no slippage)"},
    "stop_ref": {"level": "zone bottom (pullback: pullback low; trend line: line minus tol x ATR)", "wick": "low of the confirmation/signal bar", "swing": "min(last confirmed swing low, signal-bar low)",
                 "fvg_mid": "low of the FVG middle candle (fair_value_gap only)", "pct4.5": "fixed 4.5% below entry ('as taught' in BO100; exempt from the 0.25-3 ATR risk band)",
                 "atr1.0": "1.0 ATR below entry (also the engine-check stop)",
                 "wick_cap": "BO100 ADR twin of the 4.5% stop (spec 6.9 item 2): low of the confirmation/signal bar - stop_buf x ATR, but never wider than 1.5 ATR below entry (ATR stands in for ADR)"},
    "stop_buf": "extra distance beyond the stop reference in ATR (0, 0.1, 0.25); 0 for the fixed stops",
    "stop_floor": {"0": "no floor", "1.25": "structural stop never tighter than 1.25 ATR (ADR) below entry: stop = min(structure stop, entry - 1.25 ATR)", "1.5": "... 1.5 ATR", "1.8": "... 1.8 ATR. EGE plan section M3: stops <= 1.0 ADR suffer a 65% intrabar stop-out rate on routine NSE noise vs 17% at 1.5-2.5 ADR; not used with pct4.5 / atr1.0 / wick_cap, which fix their own width"},
    "min_stop_pct": {"0": "no minimum stop width", "1.5": "void a trade whose entry-to-stop distance is under 1.5% of the entry price", "2.5": "void under 2.5%. Added in v3 after the random-entry check showed the MEAN cost in R is dominated by stops under ~1.5-2.5% of price (cost R = cost % / stop %)"},
    "stop_mode": {"hard": "intraday touch exits one tick worse than the stop (gap: one tick worse than the open)", "close": "the first CLOSE at/below the stop exits at that close"},
    "target": {"R1": "1R", "R1.5": "1.5R", "R2": "2R", "R3": "3R", "R4": "4R", "R5": "5R", "next_swing": "nearest of the last 6 confirmed swing highs above entry + 0.5R (void if none)",
               "pct12": "12% above entry (BO100)"},
    "exit_choch": {"hold": "no structure exit", "exit": "exit at the close of the first bearish CHoCH on the trigger chart"},
    "time_exit": {"15": "exit at the close of fill bar + 15 (EGE plan M4: 10-20 session swing holds; with 5, 10, 20)", "none": f"hold up to the cap ({CAP['D']} daily / {CAP['W']} weekly trigger bars) then exit at the close", "5": "exit at the close of fill bar + 5", "10": "+10", "20": "+20",
                  "np3": "BO100 (B4) time-only no-progress exit: no close above the signal/confirmation-bar high on days 1-3 -> out at the close of day 3 (as taught: 3-4 days, no number; this definition is a LAB DEFAULT); otherwise continue to the cap",
                  "np4": "the same with day 4"},
    "partial": {"off": "single exit", "3": "BO100 (B3): sell 1/3 at the close of day 3 - time-based only, no R trigger - then the stop moves to breakeven for the rest from day 4", "4": "same at day 4", "5": "same at day 5"},
    "trail": {"off": "none", "ema10": "exit at the close when the close is below the 10-bar EMA (from day 1; after the partial when one is set)", "ema20": "same with the 20-bar EMA", "ema21": "same with the 21-bar EMA (EGE plan M3)",
              "swing_low": "exit at the close when the close is below the last CONFIRMED swing low as of the previous bar (EGE plan M3). None of the trails ratchets to the prior bar's low, so there is no day-2 prior-low choke"},
    "f_trend": {"off": "no filter", "setup": "swing trend (k=3) up on the setup chart", "higher": "swing trend up on the last COMPLETE weekly bar (daily setups only)"},
    "f_chop": {"off": "no filter", "skip": "skip days when the market ER15 state is CHOP (regime engine)"},
    "f_run": {"off": "no filter", "3": "skip when the 3-bar run into the signal is up", "5": "skip when the 5-bar run is up"},
    "f_fresh": {"off": "no filter", "on": "breakout only: no earlier close-above since the swing (fresh)"},
    "f_results": {"trade": "ignore results dates", "skip": "skip signals on/after a results filing (flag 1) AND where the results date is unknown (flag 2: symbol absent from the feed, or a month with <40% of the usual filings - e.g. the feed gap)",
                  "half": "trade at half size (weight 0.5) in the same cases"},
    "f_pbdepth": {"off": "no filter", "1": "highest high of the prior 20 bars minus the signal low >= 1 ATR", "2": ">= 2 ATR"},
    "f_gap": {"off": "no filter", "on": "the level zone overlaps the latest bullish FVG (>= 0.25 ATR) formed within 30 bars"},
    "f_tier": {"off": "no filter", "ge50": "large tier only", "10to50": "mid tier only"},
    "f_regime": {"off": "no filter", "not_flush": "regime state not FLUSH (and known)", "normal_only": "regime state NORMAL"},
    "f_pocket": {"off": "no filter", "sma50": "pocket_on DEFAULT (spec 6.9 item 4): official Nifty 50 AND Nifty Midcap 150 close > SMA50 as of t", "ema21": "both close > EMA21",
                 "ema21_ema50r": "both close > EMA21 and EMA50 rising (5 bars)", "sma200r": "both close > a rising SMA200 (rising over 20 bars). Source: design/data/feeds/index_history.jsonl (official index history from 2023-11-01). FALLBACK: for dates where an indicator is not yet computable from that history (warm-up), an equal-weight panel index of the large tier (Nifty 50) and of the mid tier (Midcap 150) supplies the flag; audit.json reports how many discovery dates came from each source"},
    "f_bofail": {"off": "no filter", "w5": "recent_bo_failure_rate (share of universe 20-day-high breakouts that closed back below their pivot within 3 sessions, over resolved breakouts of the last 5 sessions) < 0.5", "w10": "same, window 10 (LAB DEFAULT window)", "w20": "same, window 20; the 0.5 threshold is a LAB DEFAULT (the transcript says 'stop when consecutive breakouts fail', no number)"},
    "k": "swing strength", "tol": "level cluster tolerance / trend-line touch tolerance in ATR", "touches": "minimum swings in the level cluster (trend line: 2 or 3)",
    "shape": "line (zero width) or box (half-width tol x ATR)", "age": "maximum bars since the level's activation (pullback: since the swing high; sweep: since the swept swing; zones: since completion)",
    "window": "flip zone: maximum bars from the break to the retest", "flip_mode": "first = the first zone-touching bar after the break only; any = every qualifying retest",
    "pb_depth": "trend pullback: minimum pullback depth in ATR", "sweep_depth": "sweep pierce depth in ATR", "reclaim_bars": "bars allowed for the close back above the swept level",
    "fvg_min": "minimum FVG size in ATR", "prior_move": "BO100 base context: off | pct30_63 (the best rise seen in the last 20 prior bars - close over the lowest close of the 63 bars ending at that same bar, so the low comes BEFORE the high - is >= 30%; approximation of 'a >= 30% move in <= 3 months') | atr3_63 (the same range >= 3 ATR)",
    "bo_candle": "BO100 (A8): breakout-bar DCR (close location) at least this value (as taught: 'clean body, no upper wick'; 0.7 from the spec)",
    "bo_volz": "BO100 setup precondition 'breakout on volume': turnover z-score of the breakout bar vs the prior 60 daily (12 weekly) bars >= this value. LAB DEFAULT 1.5 (the transcript gives no number), dial {1.0, 1.5, 2.0}",
}

VALIDITY = [
    "trigger=lower only with tf=W", "confirm=lower_bos only with trigger=lower", "confirm=close_back only for level_bounce, flip_zone, trend_line, demand_zone, fair_value_gap",
    "BO100 later-bar confirmations (and confirm_window 1/2/3) only for breakout; confirm_window is None otherwise; bo_volz/bo_candle/prior_move only for breakout", "entry=limit not for trend_pullback (no level to rest at)",
    "stop_ref=fvg_mid only for fair_value_gap", "stop_ref pct4.5 / atr1.0 require stop_buf 0", "f_trend=higher only with tf=D", "f_fresh=on only for breakout",
    "setup-specific dials exist only for their setups (others are None)", "demand_zone and fair_value_gap have no swing strength k (structure exits / next-swing targets / trend filters use k=3)",
]

ENGINE_RULES = [
    "one position at a time per strategy per stock; 1R fixed risk per trade; the strategy's daily P&L = sum of w x net R over trades EXITING that day, zero on days without an exit; Sharpe = mean/sd of daily P&L x sqrt(252)",
    "fills on the trigger chart's next bars; a limit fills only when a bar trades one tick through it, at the limit price, never better on a gap; a target is a limit filled the same way",
    "hard stop exits one tick worse than the stop, or one tick worse than the open on a gap through it; a close-based stop exits at the first trigger-bar close beyond it",
    "stop and target in the same bar -> stop; entry-limit and stop in the same bar -> the stop counts; a locked bar (high == low) cannot be entered",
    f"tick = Rs {K.TICK} (Unverified for all NSE price bands)",
    f"costs (v3): snipe_ledger.tier_costs is the TOTAL cost per side (base {K.STAT_BUY:.2%} buy / {K.STAT_SELL:.2%} sell = the statutory base, charged on every fill; the mid and small tiers add slippage on top). The tier increment over the base is charged on market entries and on hard-stop, close-stop, structure and trail exits only; none on limit entries, targets, time exits, partials. Nothing is added to tier_costs (v2 double-counted 0.24%)",
    f"entry-stop distance must lie in {K.R_MIN_ATR}-{K.R_MAX_ATR} setup-chart ATR (fixed pct4.5 / atr1.0 stops exempt) else the trade is void",
    "a trade needs its whole fill window + holding window inside the allowed data; later signals are not scored (per version)",
    "every trade is recorded (entry, exit, reason, R after costs); every version's daily P&L is saved",
    "DISCLOSED SIMPLIFICATIONS: (a) the next-open risk-band / min_stop_pct void is decided on the fill-bar OPEN (implementable only through NSE's pre-open indicative price; a gap-through entry is voided, not booked as a stop); (b) a stop on a locked (circuit) bar rolls to the next unlocked bar; (c) twins always enter at the next open (a real limit trade fills at its limit) and have no partial; (d) censoring drops about the last 43 sessions of signals for capped versions, so era 2 scores a shorter window than era 1 (Sharpe uses the full session count, trade-free tail days count as zero); (e) a time exit of N exits at the close of fill bar + N, i.e. N+1 bars including the entry bar for next-open entries; (f) the ETF / index-fund exclusion uses the NSE ETF list, a name rule and a 120-session median range < 0.4% as of t",
]

FUNNEL = [
    f"1 at least {K.MIN_TRADES} trades in universe-A discovery", "2 net profitable after all costs (A)", f"3 Sharpe >= {K.SHARPE_MIN} (A, daily P&L)",
    f"4 beats matched random twins: every real trade gets a twin (same entry bar, random liquid NON-FUND universe-A stock of the same tier, same stop/target distance in SETUP-CHART ATR - weekly ATR for weekly setups with a daily trigger - same holding bars, same cost type); {K.TWIN_SETS} twin sets (10,000 if runtime allows); pass when < {K.TWIN_P:.0%} of the sets make as much total R. Twin sets are drawn for every version that passes stages 1-3 and for the named versions",
    "the Phase B driver (cli funnel) re-checks sha256(versions.jsonl) against the prereg and refuses to run on a mismatch, aborts if the regime / chop states do not load, streams every row to disk, keeps universe-A / B daily P&L per kept version, judges each setup on the equal-weight universe-A daily P&L of ALL its kept versions, and hashes the candidate and working-setup lists (phaseb/selection.json) before the report is written",
    f"5 holds on universe B (Sharpe >= {K.SHARPE_B_MIN}). Candidate = passes 1-4, profitable in BOTH eras (Nov-23..Oct-24, Nov-24..Oct-25), and holds on B",
    f"setup judged as a whole: equal-weight average of the daily P&L of all its versions; works if it made money per year, Sharpe >= {K.SHARPE_MIN}, and made money in each era",
    f"versions kept only if >= {K.MIN_SIGNALS_A} signals in universe-A discovery (signal counts, not outcomes)",
]

BEHAVIOUR = [
    "scope: discovery only; universe A with replication on universe B; daily and weekly, each alone and pooled; swing strength 3; 0.25 ATR level tolerance",
    "touch scoring: holds if price moves 1 ATR away before any close more than 0.25 ATR through the level; breaks if that close comes first (same bar -> break); unresolved after 50 bars",
    "random lines: each real level moved up or down by 1-3 ATR, at least 0.5 ATR from any real level of that stock, same lifetime; same for trend lines, demand zones and FVGs; the control's own touches are scored with the same rule and the touch counts are reported",
    "NULL-ADJUSTED VERDICT (v3): every real-minus-random-line hold-rate gap is reported as EXCESS over the random-walk null run through the same harness: excess = observed gap - mean null gap. The null re-simulates every stock-chart as a SIGN-FLIP random walk (each of its own bars keeps its shape relative to the previous close in its own position, so the |return| / volatility path is the stock's, but is independently reflected with probability 1/2; chained from its first close; same dates / presence / turnover; trend and sign dependence destroyed) and runs levels, controls and scoring unchanged. Real lines and controls both die by the same rule (first close more than 0.25 ATR through), and 'away' is scored from the bar after the touch. The null gap distribution aggregates the universe's stocks, each drawing one of its re-simulations independently; the excess CI pairs a stock-bootstrap of the observed gap with a null draw. PASS = the excess CI lies above 0. The raw gap is shown but is not a verdict: on a random walk the shifted-line control is NOT neutral (levels, demand zones and FVGs show non-zero gaps by construction of where real lines sit)",
    "random moments: breaks, sweeps and candles vs 20 random bars of the same stock-chart AND vs the same date on 20 random stocks of the same liquidity tier; outcome = long forward return over the next 5 bars from the next open, in ATR units",
    "engine checks: unit tests on made-up paths; 20,000 random market entries (1 ATR stop, 2R target) must lose a little after costs; a deliberate 1-session look-ahead cheat must make a lot (run, reported, deleted)",
    "no look-ahead proof: every detector and setup signal on data cut at a random bar equals the full run up to the cut (property test over many random cuts)",
]


def spec():
    """Machine-readable rulebook (also hashed into the prereg)."""
    counts = V.count_table()
    dials = {}
    for st, sd in V.SETUP_DIALS.items():
        dials[st] = {k: list(v) for k, v in sd.items()}
    return dict(charts=CHARTS, detectors=DETECTORS, setups=SETUP_DOC, shared_dials={k: list(v) for k, v in V.SHARED.items()},
                confirm_windows=list(V.CONFIRM_WINDOWS), setup_dials=dials, filters=list(V.FILTERS), validity=VALIDITY,
                version_counts={k: int(v) for k, v in counts.items()}, version_counts_total=int(sum(counts.values())), engine_rules=ENGINE_RULES,
                funnel=FUNNEL, behaviour=BEHAVIOUR, dial_docs=DIAL_DOC,
                trigger_constants=dict(fill_window=FILL_WINDOW, hold_cap=CAP, lower_bos_window=LC_WIN),
                windows=dict(discovery=[K.DISC_START, K.DISC_END], era_split=K.ERA_SPLIT, sealed=[K.HOLD_START, K.HOLD_END], load_from=K.LOAD_FROM),
                constants={k: getattr(K, k) for k in dir(K) if k.isupper() and not k.startswith("_")},
                named=[dict(name=n["name"], source=n["source"], mapped=n["mapped"], unmapped=n["unmapped"], id=n["id"], version=n["version"])
                       for n in V.named_versions()])


def protocol():
    """The frozen protocol hashed into the prereg: the spec plus the saved version-set manifest (if it exists)."""
    p = dict(study="pa_dials", spec=spec())
    if VERSIONS_MANIFEST.exists():
        p["versions_manifest"] = json.loads(VERSIONS_MANIFEST.read_text(encoding="utf-8"))
    return p


def render_md(sp=None):
    sp = sp or spec()
    L = ["# PA-DIALS rulebook (v2)", "", "Generated from the code (`pa_dials.rulebook`); every dial and value below is what the engine implements. "
         "Exploratory research instrument; nothing here is a trading rule or an edge claim.", ""]
    L += ["## Charts and data", ""] + [f"- **{k}**: {v}" for k, v in sp["charts"].items()] + [""]
    L += ["## Detectors", ""] + [f"- **{k}**: {v}" for k, v in sp["detectors"].items()] + [""]
    L += ["## The ten setups (long side)", ""] + [f"- **{k}**: {v}" for k, v in sp["setups"].items()] + [""]
    L += ["## Dials", ""]
    L += ["### Setup-specific dials", ""]
    for st, d in sp["setup_dials"].items():
        L.append(f"- **{st}**: " + "; ".join(f"`{k}` {v}" for k, v in d.items()))
    L += ["", "### Every dial and value", ""]
    seen = set()
    for key in list(sp["shared_dials"]) + ["confirm_window"] + list(V.SETUP_KEYS):
        if key in seen:
            continue
        seen.add(key)
        doc = sp["dial_docs"].get(key)
        if isinstance(doc, dict):
            L.append(f"- `{key}`")
            for val, text in doc.items():
                L.append(f"  - `{val}`: {text}")
        else:
            vals = sp["shared_dials"].get(key) or sorted({str(x) for d in sp["setup_dials"].values() for x in d.get(key, [])}, key=str)
            L.append(f"- `{key}` {tuple(vals) if key != 'confirm_window' else tuple(sp['confirm_windows'])}: {doc}")
    L += ["", "## Validity rules (nonsense combinations removed)", ""] + [f"- {r}" for r in sp["validity"]] + [""]
    L += ["## Valid versions", "", "| setup | valid versions |", "|---|---:|"]
    for k, v in sp["version_counts"].items():
        L.append(f"| {k} | {v:,} |")
    L += [f"| **total** | **{sp['version_counts_total']:,}** |", "",
          "The count includes the BO100 dial values (later-bar confirmations x confirm window, fixed-% and ATR stops, no-progress time exits, partial-then-breakeven, EMA trail, 12% target, pocket_on, prior move, breakout-bar DCR) as valid values of the shared dials.", ""]
    L += ["## Engine rules", ""] + [f"- {r}" for r in sp["engine_rules"]] + [""]
    L += ["## Funnel", ""] + [f"- {r}" for r in sp["funnel"]] + [""]
    L += ["## Behaviour tests and checks", ""] + [f"- {r}" for r in sp["behaviour"]] + [""]
    L += ["## Named versions (from our research)", ""]
    for n in sp["named"]:
        L += [f"### {n['name']} (`{n['id']}`)", f"- Source: {n['source']}", f"- Built as: {n['mapped']}", f"- NOT built / lab choices: {n['unmapped']}", ""]
    L += ["## Windows", "", f"- discovery {sp['windows']['discovery'][0]} to {sp['windows']['discovery'][1]}; eras split at {sp['windows']['era_split']}; "
          f"sealed {sp['windows']['sealed'][0]} to {sp['windows']['sealed'][1]} (never read: sha256 manifest + logged unlock guard); warm-up load from {sp['windows']['load_from']}", ""]
    return "\n".join(L)


def write_rulebook(out=OUT):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    sp = spec()
    (out / "rulebook_spec.json").write_text(json.dumps(sp, indent=1, sort_keys=True, default=str), encoding="utf-8")
    (out / "rulebook.md").write_text(render_md(sp), encoding="utf-8")
    return sp["version_counts_total"]
