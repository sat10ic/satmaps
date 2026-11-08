"""Wave 2b regressions: the legacy selection path (prior impulse ER, pullback-only VDU, relative ADR, owner plan,
RAYMOND's card light) and the bake-off collection clash.

build_setups.py is a run-on-import script, so its pure helpers are pulled out with ast (no execution), the same way
test_w2_wiring.py does it.
"""
import ast
import os
from pathlib import Path

H = os.path.dirname(os.path.abspath(__file__))
SETUPS = os.path.join(H, "build_setups.py")


def _funcs_from_script(path, names, **globals_):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in keep} == set(names), sorted(n.name for n in keep)
    ns = dict(globals_)
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), ns)
    return ns


PRIORITY = ["EP_EVENT", "EP_DELAYED", "IPO_BREAKOUT", "IPO_SETUP", "HTF", "HVC_RECLAIM", "MA_RECLAIM", "BASE_ON_BASE",
            "MA_PULLBACK", "SQUEEZE", "FLAT_BASE_CHEAT", "AVWAP_PP", "D2_CONTINUATION", "UNDERCUT_RALLY", "EP_AHEAD", "UNVERIFIED"]
PLAIN = {}
for node in ast.parse(Path(SETUPS).read_text(encoding="utf-8")).body:
    if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "PLAIN_REASONS" for t in node.targets):
        PLAIN = ast.literal_eval(node.value)
assert PLAIN, "PLAIN_REASONS table not found in build_setups.py"

SETUPS_FUNCS = _funcs_from_script(
    SETUPS, ["pick_owner", "plain_reason", "blocking_reason", "card_light", "hz_flag"],
    PRIORITY=PRIORITY, PLAIN_REASONS=PLAIN)


# ---------------------------------------------------------------- item 1: prior impulse ER
def _plan(state="at", band="normal", rr=3.0):
    return dict(state=state, band=band, rr=rr)


def test_prior_impulse_er_measures_the_leg_into_the_peak_not_the_pullback():
    """A clean 40% leg then a jagged pullback: the old measure (last 20 closes of the pullback) would read ~0."""
    from snipes import prior_impulse_er
    leg = [100 + i for i in range(41)]                       # 100 -> 140 in a straight line
    pullback = [139, 133, 137, 130, 136, 129, 135, 128, 134, 127, 133, 126, 132, 125]
    er = prior_impulse_er(leg + pullback)
    assert er is not None and er >= 0.5, er
    jagged = [100, 130, 104, 134, 108, 138, 112, 142, 116, 146, 120, 150]
    assert prior_impulse_er(jagged) < 0.33


def test_prior_impulse_er_needs_ten_bars():
    from snipes import prior_impulse_er
    assert prior_impulse_er([100 + i for i in range(9)]) is None
    assert prior_impulse_er([100 + i for i in range(10)]) is not None


def test_build_setups_imports_the_prior_impulse_and_pullback_vdu_implementations():
    src = Path(SETUPS).read_text(encoding="utf-8")
    assert "SNP.prior_impulse_er(closes)" in src
    assert "FEAT.pullback_vdu(" in src
    assert "ADR.adr20_pct(" in src
    assert "vduRatioBlind" in src          # the old direction-blind value is kept, under its own name
    assert "path_linearity(closes[-21:]).get('ratio')" not in src   # the pullback-is-the-impulse bug is gone


# ---------------------------------------------------------------- item 6: owner plan
def test_owner_is_the_highest_ready_plan_not_the_first_by_priority():
    plans = {"EP_EVENT": _plan(state="below", rr=9.0), "UNDERCUT_RALLY": _plan(state="at", rr=2.0)}
    assert SETUPS_FUNCS["pick_owner"](plans) == "UNDERCUT_RALLY"


def test_owner_ready_beats_a_wider_band_and_ties_fall_back_to_priority():
    plans = {"EP_EVENT": _plan(state="at", rr=4.0, band="normal"), "MA_PULLBACK": _plan(state="at", rr=2.0)}
    assert SETUPS_FUNCS["pick_owner"](plans) == "EP_EVENT"
    tied = {"MA_PULLBACK": _plan(state="at", rr=3.0), "EP_DELAYED": _plan(state="at", rr=3.0)}
    assert SETUPS_FUNCS["pick_owner"](tied) == "EP_DELAYED"      # EP_DELAYED is earlier in PRIORITY
    wide = {"EP_EVENT": _plan(state="at", rr=8.0, band="too wide"), "MA_PULLBACK": _plan(state="at", rr=1.5)}
    assert SETUPS_FUNCS["pick_owner"](wide) == "MA_PULLBACK"


def test_owner_falls_back_to_priority_when_nothing_is_ready():
    plans = {"MA_PULLBACK": _plan(state="below", rr=4.0), "EP_EVENT": _plan(state="below", rr=1.2)}
    assert SETUPS_FUNCS["pick_owner"](plans) == "EP_EVENT"
    assert SETUPS_FUNCS["pick_owner"]({}) is None


# ---------------------------------------------------------------- item 7: RAYMOND 2026-10-23
def raymond_selection():
    """RAYMOND on 2026-10-23: quality passed, the execution gate did not (stop closer than half a normal day), ASM stage 1."""
    return dict(status="WATCH", eligible=False,
                reasons=["room to stop is below 0.5 normal days or unknown"],
                quality=dict(status="QUALIFIED", eligible=True, reasons=["ADRMAX 9.9% meets the expansion test"]),
                execution=dict(status="WATCH", reasons=["room to stop is below 0.5 normal days or unknown"]))


def test_raymond_card_light_follows_the_selection_verdict():
    light = SETUPS_FUNCS["card_light"]
    assert light("Trigger tomorrow", raymond_selection()) == "WATCH"
    eligible = dict(status="READY", eligible=True, quality=dict(status="QUALIFIED", reasons=[]), execution=dict(reasons=[]))
    assert light("Trigger tomorrow", eligible) == "READY"
    assert light("Blocked", eligible) == "BLOCKED"
    assert light(None, eligible) is None


def test_raymond_note_is_the_first_blocking_reason_in_plain_words():
    assert SETUPS_FUNCS["blocking_reason"](raymond_selection()) == "the stop sits closer than half a normal day"


def test_raymond_asm_stage_is_a_chip():
    flags = SETUPS_FUNCS["hz_flag"](["ASM1"], 12.0)
    assert "ASM stage 1" in flags and "under Rs 5 Cr a day" not in flags
    assert "ASM stage 2" in SETUPS_FUNCS["hz_flag"](["ASM2"], 12.0)
    assert "GSM listed" in SETUPS_FUNCS["hz_flag"](["GSM"], 12.0)


def test_quality_blocker_outranks_the_execution_reason():
    decision = dict(status="REJECTED", eligible=False,
                    quality=dict(status="REJECTED", reasons=["no bullish pocket pivot, rolling 252-session high, or rolling 63-session high in the last 60 sessions"]),
                    execution=dict(status="WATCH", reasons=["reward:risk is unavailable"]))
    assert SETUPS_FUNCS["blocking_reason"](decision) == "no heavy buying has shown up in the last 60 sessions"


def test_every_plain_reason_mapping_is_used_by_a_real_diagnostic():
    assert "the stop sits closer than half a normal day" in PLAIN.values()
    assert "the price is not at the trigger" in PLAIN.values()


# ---------------------------------------------------------------- item 2: bake-off collection clash
def test_the_archived_bakeoff_tests_are_excluded_by_the_conftest():
    bakeoff = Path(H) / "bakeoff"
    conftest = bakeoff / "conftest.py"
    assert conftest.exists()
    ns = {}
    exec(compile(conftest.read_text(encoding="utf-8"), str(conftest), "exec"), ns)
    assert ns["collect_ignore_glob"] == ["*/test_*.py"]
    clashing = [p for p in bakeoff.glob("*/test_*.py")]
    assert {p.parent.name for p in clashing} >= {"dsclaude", "grok"}
    assert all(Path(*p.parts[-2:]).match(ns["collect_ignore_glob"][0]) for p in clashing)


# ---------------------------------------------------------------- items 3.2: pullback-only VDU
def test_pullback_vdu_reads_red_days_where_the_10_over_50_mean_is_blind():
    """A quiet pullback inside a heavy tape: red days trade 50, the green bounce days 300. The old 10-day mean
    over the 50-day mean reads 1.5x (busy, not dry); the red-day median over the 50-day median reads 0.5 (dry)."""
    import features as FEAT
    closes = [100 + 0.1 * i for i in range(50)]                     # slow rise to a 20-session high at index 49
    vols = [100.0] * 50
    for cl, v in [(104.5, 50), (104.6, 300), (104.0, 50), (104.1, 300), (103.5, 50),
                  (103.6, 300), (103.0, 50), (103.1, 300), (102.5, 50), (102.6, 300)]:
        closes.append(cl); vols.append(v)
    rets = [None] + [(closes[i] / closes[i - 1] - 1) * 100 for i in range(1, len(closes))]
    hist = FEAT.Hist(closes, closes, closes, closes, vols, rets)
    ratio, ok, reds, days = FEAT.pullback_vdu(hist, len(closes) - 1)
    blind = (sum(vols[-10:]) / 10) / (sum(vols[-50:]) / 50)
    assert days == 10 and reds == 5          # the pullback is capped at 10 sessions and holds five red days
    assert ratio == 0.5 and ok is True       # 50 / the 50-session median (100)
    assert blind > 1.4                       # the direction-blind ratio would have called this heavy volume
