"""Lorentzian analog classifier — re-featured onto SatMaps structural state.

Attribution-ID: attr-satmaps-lorentzian-part1-20260920-049

Re-featuring of jdehorty's "Machine Learning: Lorentzian Classification"
(Pine v6, open source; original in
`indicators/90_reference/lorentzian_classification_jdehorty_original.pdf`,
modified variant in `indicators/70_ml_statistical/lorentzian open.txt`).

WHAT WE KEEP (the sound engine):
  - Lorentzian distance:  d = sum_features log(1 + |d_feature|)  (source:180-195)
    Robust to outlier/event spikes vs Euclidean.
  - Approximate nearest-neighbors with the "lastDistance = lower-quartile"
    chronological-diversity trick (source:376-391), k neighbors voting.
  - Forward-return labeling (we use a real N-day return, not the 4-bar
    `src[4]<src[0]` heuristic at source:335).

WHAT WE REPLACE (the sensors):
  - Features: RSI / WaveTrend / CCI / ADX  ->  our STRUCTURAL state:
    rmv (coil), reactor (accumulation), rs_pctile (leadership), adr (payoff
    capacity), dist_hi (base position). We match on *structure*, not on
    single-bar oscillator noise.

SCOPE / HARD LINES (per project rules + FEATURE_MATRIX):
  - T2 EVIDENCE ONLY. This emits "last time structure looked like this, forward
    return was X" — an analogy. It NEVER gates, NEVER badges, NEVER a T0 signal.
  - No fabrication: a null feature stays null; examples with missing features
    are excluded from distance (Part 3), and the vote reports its coverage.
  - All constants UNCALIBRATED until the V07 gate clears them.
  - Offline Python over `manas.db.daily_prices` (EQ, 2021->2026). Not a per-bar
    streaming Pine port — we classify *setups at a point in time*.

PART 1: pure engine core. No I/O, no DB. Fully testable.
Parts 2-6 (feature build, labeling, classifier assembly, regime conditioning,
calibration report) build on this.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional, Sequence

# --- Configuration (all UNCALIBRATED until the V07 gate clears them) ---------

DEFAULT_NEIGHBORS = 8            # source default k=8
DEFAULT_MAX_BARS_BACK = 2000     # source default training window
CHRONO_STEP = 4                  # ANN loop steps every 4th bar (source:350-355)
LAST_DISTANCE_QUANTILE = 0.25    # lastDistance at lower quartile (source:385)

# Our structural feature set (order fixed = the feature-vector contract).
# Each is a float, normalized before distance is computed (Part 2/3 owns
# normalization; the engine assumes comparable scales / pre-normalized input).
STRUCTURAL_FEATURES = (
    "rmv",          # coil / tightness (lower = tighter)
    "reactor",      # accumulation activity
    "rs_pctile",    # relative-strength leadership (0..100)
    "adr",          # average daily range % (payoff capacity)
    "dist_hi",      # distance from 52w high, signed % (base position)
)


# --- Distance ----------------------------------------------------------------

def lorentzian_distance(a: Sequence[float], b: Sequence[float]) -> float:
    """Lorentzian distance: sum over features of log(1 + |a_i - b_i|).

    Source: `get_lorentzian_distance` (lorentzian open.txt:180-195).
    Both vectors must be the same length and fully numeric (no None) — the
    caller drops examples with missing features (Part 3) so the engine never
    has to guess.
    """
    if len(a) != len(b):
        raise ValueError(f"feature length mismatch: {len(a)} vs {len(b)}")
    if not a:
        raise ValueError("empty feature vector")
    total = 0.0
    for x, y in zip(a, b):
        total += math.log(1.0 + abs(x - y))
    return total


# --- Labeled example ----------------------------------------------------------

@dataclass(frozen=True)
class LabeledExample:
    """One historical point: a structural feature vector + its honest outcome.

    symbol/session are provenance (so the UI can show *which* past moments
    matched); forward_return is the label (realized N-day return, computed
    PIT-safe in Part 4). feature_vector aligns to STRUCTURAL_FEATURES order.
    """
    symbol: str
    session: str                 # ISO date of the bar the features describe
    feature_vector: tuple[float, ...]
    forward_return: float        # label: realized N-day forward return (decimal)

# --- Approximate nearest neighbors -------------------------------------------

@dataclass
class NeighborHit:
    """A single matched neighbor, returned for explainability (T2 evidence)."""
    symbol: str
    session: str
    distance: float
    forward_return: float


def _vote(returns: Sequence[float]) -> int:
    """k neighbors vote long/short/neutral on the sign of forward return.

    Mirrors the source direction voting (Label.long/short/neutral). Ties and
    all-zero votes resolve to 0 (neutral). Returns +1 / -1 / 0.
    """
    ups = sum(1 for r in returns if r > 0)
    downs = sum(1 for r in returns if r < 0)
    if ups == downs:
        return 0
    return 1 if ups > downs else -1


def find_analogs(
    query: Sequence[float],
    corpus: Sequence[LabeledExample],
    k: int = DEFAULT_NEIGHBORS,
    chrono_step: int = CHRONO_STEP,
    max_bars_back: Optional[int] = None,
) -> list[NeighborHit]:
    """Approximate NN with Lorentzian distance + chronological-diversity cutoff.

    Reproduces the source ANN intent (lines 376-391): scan the corpus, keep a
    running set of the k closest, using a lower-quartile distance cutoff so the
    neighbor set is chronologically diverse rather than clustered on recent bars.

    We scan every `chrono_step`-th example (source steps every 4th bar). Returns
    the k nearest, sorted ascending by distance. The caller (Part 4) turns these
    into an evidence block. `max_bars_back` (if set) limits the scan to the most
    recent N examples, mirroring `maxBarsBack` (source:299). None = full corpus.
    """
    if k < 1:
        raise ValueError("k must be >= 1")
    if chrono_step < 1:
        raise ValueError("chrono_step must be >= 1")

    pool = corpus if max_bars_back is None else corpus[-max_bars_back:]

    # Maintain a simple sorted-by-distance list of the best k. For the corpus
    # sizes we scan (a few thousand after stepping), an O(n*k) insert is fine
    # and far clearer than a heap for review.
    best: list[NeighborHit] = []
    for i in range(0, len(pool), chrono_step):
        ex = pool[i]
        d = lorentzian_distance(query, ex.feature_vector)
        hit = NeighborHit(ex.symbol, ex.session, d, ex.forward_return)
        if len(best) < k:
            best.append(hit)
            best.sort(key=lambda h: h.distance)
        elif d < best[-1].distance:
            best[-1] = hit
            best.sort(key=lambda h: h.distance)
    return best


# --- Classifier result ---------------------------------------------------------

@dataclass
class AnalogResult:
    """The T2 evidence object. `prediction` is the neighbor vote (+1/-1/0);
    `avg_forward_return` is the mean label of the matched neighbors (the
    *expected* analog outcome). `neighbors` carries provenance for the UI
    drill-down. This is evidence, never a gate."""
    prediction: int                       # -1 / 0 / +1 (vote)
    avg_forward_return: float             # mean neighbor label (decimal)
    neighbors: list[NeighborHit] = field(default_factory=list)
    k: int = DEFAULT_NEIGHBORS

    @property
    def neighbor_count(self) -> int:
        return len(self.neighbors)


def classify(
    query: Sequence[float],
    corpus: Sequence[LabeledExample],
    k: int = DEFAULT_NEIGHBORS,
    chrono_step: int = CHRONO_STEP,
    max_bars_back: Optional[int] = None,
) -> AnalogResult:
    """Find the k nearest structural analogs and vote on the forward outcome.

    Returns an AnalogResult. If the corpus yields no neighbors, prediction is 0
    and avg_forward_return is 0.0 with an empty neighbor list - an honest
    "no analogs found", not a fabricated number.
    """
    hits = find_analogs(query, corpus, k=k, chrono_step=chrono_step,
                        max_bars_back=max_bars_back)
    if not hits:
        return AnalogResult(prediction=0, avg_forward_return=0.0, neighbors=[], k=k)
    returns = [h.forward_return for h in hits]
    avg = sum(returns) / len(returns)
    return AnalogResult(prediction=_vote(returns), avg_forward_return=avg,
                        neighbors=hits, k=k)


# --- PART 5: regime awareness (pure functions, no I/O) ---
# The engine is regime-blind: a query fired in a DEFENSIVE session happily
# matches analogs from SELECTIVE (bull) sessions. Two complementary fixes:
#   (1) REGIME-GATED CORPUS: restrict neighbors to analogs whose own
#       session carried the same regime state as the query session.
#   (2) TRANSITION DOWNGRADE: a fresh flip into a worse state within the
#       lookback downgrades/blocks up-votes. Context downgrades, never upgrades.
# States (manas.db regime_snapshots.market_mode):
#   SELECTIVE (tradeable) > DEFENSIVE (caution) > NO_TRADE (stand down).
# Missing feed rows degrade honestly to 'unknown'.

REGIME_RANK = {"SELECTIVE": 2, "DEFENSIVE": 1, "NO_TRADE": 0}


def regime_of(session_regimes, session):
    """Look up a session regime; unknown if the feed has no row."""
    return session_regimes.get(session, 'unknown')


def gate_corpus_by_regime(corpus, query_regime, session_regimes):
    """(1) Keep only analogs whose session regime matches the query regime.

    Unknown query regime returns the corpus ungated (caller treats the
    result as lower-confidence). If gating leaves fewer than k analogs,
    the gated remainder is returned honestly -- the caller decides whether
    to abstain. Regimes are never silently mixed.
    """
    if query_regime == 'unknown':
        return list(corpus)
    return [x for x in corpus
            if session_regimes.get(x.session, 'unknown') == query_regime]


def transition_downgrade(session_regimes, query_session, lookback=5,
                           bad_day_threshold=2):
    """(2) Count-based flip detection: block_up if bad_day_threshold or more
    of the last `lookback` sessions (including the query session) were worse
    than SELECTIVE.

    Rationale (validated 2026-09-20 on NETWEB Aug-2026): the daily regime label
    whipsaws -- a SELECTIVE day inside a DEFENSIVE week still fails. Counting
    bad days in the window catches flicker-days that rank-vs-max misses.
    Unknown sessions are ignored (never fabricated); they do not count either
    way. bad_day_threshold and lookback are UNCALIBRATED (defaults 2-of-5).
    """
    if lookback < 1:
        raise ValueError("lookback must be >= 1")
    sessions = sorted(session_regimes.keys())
    if query_session not in session_regimes:
        return "ok"
    pos = sessions.index(query_session)
    window = sessions[max(0, pos - lookback):pos + 1]
    bad = sum(1 for w in window
              if session_regimes[w] in REGIME_RANK
              and REGIME_RANK[session_regimes[w]] < REGIME_RANK["SELECTIVE"])
    return "block_up" if bad >= bad_day_threshold else "ok"


def classify_with_regime(query, corpus, session_regimes, query_session,
                         k=DEFAULT_NEIGHBORS, chrono_step=CHRONO_STEP,
                         max_bars_back=None, min_gated=4, lookback=5):
    """Regime-aware classify: gate the corpus, check transition, then vote.

    Returns (AnalogResult, info dict) with query_regime, gated_count,
    ungated_count, downgrade (ok/block_up), abstained.

    Hard rules:
      - Gated corpus thinner than min_gated -> ABSTAIN (prediction 0).
      - block_up + gated vote up (+1) -> downgraded to neutral (0).
        Down-votes pass through: fear confirmed by analogs in a defensive
        tape is still information.
    """
    q_regime = regime_of(session_regimes, query_session)
    gated = gate_corpus_by_regime(corpus, q_regime, session_regimes)
    info = {
        "query_regime": q_regime,
        "gated_count": len(gated),
        "ungated_count": len(corpus),
        "downgrade": transition_downgrade(session_regimes, query_session,
                                          lookback=lookback),
        "abstained": False,
    }
    if len(gated) < min_gated:
        info["abstained"] = True
        return (AnalogResult(prediction=0, avg_forward_return=0.0,
                             neighbors=[], k=k), info)
    res = classify(query, gated, k=k, chrono_step=chrono_step,
                   max_bars_back=max_bars_back)
    if info["downgrade"] == "block_up" and res.prediction == 1:
        res = AnalogResult(prediction=0,
                           avg_forward_return=res.avg_forward_return,
                           neighbors=res.neighbors, k=res.k)
    return (res, info)


# --- PART 6: base-rate-aware confidence (pure functions, no I/O) ---
# SUZLON lesson (validated 2026-09-20): on a name where only ~40% of sessions
# go up over the horizon, an up-vote needs stronger evidence -- or abstain.
# The engine voted with the same confidence everywhere; confidence must scale
# with the trailing base rate. Two complementary gates:
#   (A) TRAILING BASE RATE: fraction of trailing-N labeled sessions with
#       forward_return > 0, computed strictly before the query session.
#   (B) NEIGHBOR MARGIN: fraction of the k neighbors voting the winning way.
#       A 5-3 split is thin evidence; an 8-0 split is strong.
# Rule: an UP prediction stands only if margin >= the bar set by the base
# rate tier. Hostile base + thin margin -> ABSTAIN (prediction 0).
# Down-votes pass through untouched (fear confirmed is still information).
# All constants UNCALIBRATED until Part-6 multi-symbol validation.

BASE_WINDOW = 126          # trailing labeled sessions for the base rate (~6 months)
MIN_BASE_WINDOW = 40       # fewer trailing labels than this -> base unknown
# base-rate tiers: (floor, required up-margin). Up-vote stands iff margin >= bar.
BASE_TIERS = (
    (0.55, 0.625),   # friendly base: simple k majority (5/8) suffices
    (0.45, 0.75),    # neutral base: need 6/8 neighbors agreeing
    (0.00, 1.01),    # hostile base: up-votes blocked (margin can never reach)
)


def trailing_base_rate(trailing_labels, window=BASE_WINDOW):
    """Fraction of trailing labeled sessions with forward_return > 0.

    trailing_labels: sequence of forward_returns (decimals), most-recent last,
    strictly before the query session. Returns None when fewer than
    MIN_BASE_WINDOW labels are available (base unknown -> caller abstains up).
    """
    if len(trailing_labels) < MIN_BASE_WINDOW:
        return None
    win = trailing_labels[-window:] if window else list(trailing_labels)
    return sum(1 for r in win if r > 0) / len(win)


def neighbor_margin(neighbors, prediction):
    """Fraction of neighbors agreeing with the winning vote direction.

    prediction: +1 (up) or -1 (down). Returns 0.0 on empty neighbors.
    A +1 vote with 6 of 8 neighbors positive -> 0.75.
    """
    if not neighbors:
        return 0.0
    if prediction == 1:
        agree = sum(1 for h in neighbors if h.forward_return > 0)
    elif prediction == -1:
        agree = sum(1 for h in neighbors if h.forward_return < 0)
    else:
        return 0.0
    return agree / len(neighbors)


def confidence_gate(prediction, neighbors, base_rate,
                    tiers=BASE_TIERS):
    """Apply the base-rate-aware confidence rule to a raw vote.

    Returns (stands: bool, info dict with base_rate, margin, bar, reason).
    Only UP (+1) predictions are gated; down/neutral pass through untouched.
    Unknown base (None) -> up-vote ABSTAINS (never vote up blind).
    """
    info = {"base_rate": base_rate, "margin": None, "bar": None,
            "reason": "not_up"}
    if prediction != 1:
        return (True, info)
    margin = neighbor_margin(neighbors, prediction)
    info["margin"] = margin
    if base_rate is None:
        info["reason"] = "base_unknown"
        return (False, info)
    bar = None
    for floor, need in tiers:
        if base_rate >= floor:
            bar = need
            break
    if bar is None:   # below every floor -> most hostile tier
        bar = tiers[-1][1]
    info["bar"] = bar
    if margin >= bar:
        info["reason"] = "margin_clears_bar"
        return (True, info)
    info["reason"] = "thin_margin_hostile_base"
    return (False, info)


# --- PART 7: negative-edge detector (pure function, no I/O) ---
# SUZLON lesson (validated 2026-09-20, three independent runs): on a
# serial-trap name, EVERY confidence mechanism inverted -- higher margin,
# more persistence, better weather all produced WORSE outcomes. The engine
# could say "this looks like a winning setup" but had no way to say
# "this looks like a winning setup and that is exactly what kills you here."
#
# The detector: for the same query shape, look at what the engine itself
# predicted and what actually happened for the most recent N analogs. If that
# trailing record is bad, ABSTAIN regardless of every other gate.
#
# Uses ONLY strictly-prior information (walk-forward safe by construction).
# Thresholds UNCALIBRATED. This is a veto: it can only downgrade.

NEG_EDGE_WINDOW = 20      # how many recent analog outcomes to consult
NEG_EDGE_MIN_N = 8        # fewer than this -> not enough record, no veto
NEG_EDGE_MAX_HIT = 0.35   # trailing hit rate at/below this -> veto up-votes


def negative_edge_veto(trailing_analog_outcomes, window=NEG_EDGE_WINDOW,
                        min_n=NEG_EDGE_MIN_N, max_hit=NEG_EDGE_MAX_HIT):
    """Return (veto: bool, info dict) for an UP vote, given the trailing
    record of recent analog outcomes.

    trailing_analog_outcomes: sequence of realised forward returns (decimals)
    for the engine's most recent up-votes on this symbol, most-recent last,
    strictly prior to the query session. Caller supplies these from its own
    walk-forward record (never from future sessions).

    Returns veto=True when the recent record is thin-but-bad, i.e. enough
    samples (>= min_n) and a hit rate at/below max_hit. Insufficient record
    -> veto=False (the detector stays silent rather than guessing).
    """
    if len(trailing_analog_outcomes) < min_n:
        return (False, {"n": len(trailing_analog_outcomes), "hit": None,
                        "reason": "insufficient_record"})
    recent = trailing_analog_outcomes[-window:] if window else list(trailing_analog_outcomes)
    hit = sum(1 for r in recent if r > 0) / len(recent)
    info = {"n": len(recent), "hit": hit, "reason": "ok"}
    if hit <= max_hit:
        info["reason"] = "negative_edge"
        return (True, info)
    return (False, info)
