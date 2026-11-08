"""Preregistered conditional net-R edge maps. No market-data loader or CLI.

Rows: trade_id (or symbol+date), date (signal ISO day), resolved_date,
net_r (already net of ledger costs),
optional paired baseline_r, and point-in-time axis inputs. Axis functions must be
pure, predeclared and use only information available on the signal date. They
must be module-level functions with no closure/default state; their source files
are hashed. Caller owns the provenance of net_r and point-in-time features.

Hierarchy follows declared pair order (archetype -> regime -> third axis).
EB: tau²=max(0, sample_variance(sibling means)-mean(sampling variances));
posterior = parent + tau²/(tau²+sampling variance)*(raw-parent). Singletons
use parent sampling variance and singleton sibling groups fully pool.
Date clustering is used for sampling variance and production bootstrap CI.
P-values use a one-sided cluster-normal approximation; BH assumes independent
or positively dependent hypotheses (overlapping cells need that assumption).
"""
from __future__ import annotations

from calendar import monthrange
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
import inspect
import itertools
import math
from pathlib import Path
from statistics import mean, variance

from .portfolio_sim import ROOT, ledger
from .prereg import build_record, require_registration

Cell = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class PassBars:
    min_n: int = 100
    thin_n: int = 30
    fdr: float = .10
    cvar_floor_r: float | None = None  # no invented owner tail limit; required for PROVEN

    def __post_init__(self):
        if self.min_n < 100 or not 1 <= self.thin_n <= self.min_n or not 0 < self.fdr <= .10:
            raise ValueError("ACT N>=100, valid thin N, and FDR<=10% required")
        if self.cvar_floor_r is not None and not math.isfinite(self.cvar_floor_r):
            raise ValueError("CVaR floor must be finite")


@dataclass(frozen=True)
class GridConfig:
    window_start: str
    window_end: str
    cells: tuple[Cell, ...]
    bars: PassBars = field(default_factory=PassBars)
    min_train_dates: int = 60
    test_dates: int = 20
    boots: int = 2000
    seed: int = 0

    def __post_init__(self):
        if date.fromisoformat(self.window_start) >= date.fromisoformat(self.window_end):
            raise ValueError("window start must precede end")
        if self.min_train_dates < 2 or self.test_dates < 1 or self.boots < 100:
            raise ValueError("need train>=2 dates, test>=1 date, bootstrap>=100")
        if not isinstance(self.seed, int) or not 0 <= self.seed < 2**32:
            raise ValueError("seed must be a nonnegative 32-bit integer")
        if not self.cells or len(set(self.cells)) != len(self.cells):
            raise ValueError("predeclare unique nonempty cells")
        for cell in self.cells:
            if len(cell) not in (2, 3) or len({a for a, _ in cell}) != len(cell):
                raise ValueError("declare 2- or 3-way cells with unique axes")
            if any(not isinstance(x, str) or not x for pair in cell for x in pair):
                raise ValueError("axis names and levels must be nonempty strings")


def cell_keys(row, axes, *, orders=(2, 3)):
    """Produce deterministic interaction keys in axis insertion/hierarchy order."""
    levels = [(name, str(fn(row))) for name, fn in axes.items()]
    return tuple(cell for order in orders for cell in itertools.combinations(levels, order))


def holdout_start(window_end):
    """Last four calendar months ending at inclusive window_end, month-end safe.

    For Dec 31: holdout Sep 1..Dec 31. For Oct 26: Jun 27..Oct 26.
    The cutoff depends on the frozen window, never on available data's last row.
    """
    end = date.fromisoformat(window_end)
    month = end.year * 12 + end.month - 1 - 4
    year, zero_month = divmod(month, 12)
    earlier = date(year, zero_month+1, min(end.day, monthrange(year, zero_month+1)[1]))
    return (earlier + timedelta(days=1)).isoformat()


def walk_forward_splits(rows, *, window_end, min_train_dates=60, test_dates=20):
    """Expanding date folds, with outcome purging at every train/test boundary.

    Only date is read for holdout rows; their outcomes/features stay sealed.
    Index lists refer to original input rows. Train resolution is before test
    start; test resolution is before next fold boundary (or holdout cutoff).
    """
    if min_train_dates < 2 or test_dates < 1:
        raise ValueError("invalid walk-forward date counts")
    cutoff = holdout_start(window_end)
    dev = [(i, r) for i, r in enumerate(rows) if r["date"] < cutoff]
    dates = sorted({r["date"] for _, r in dev})
    splits = []
    for start in range(min_train_dates, len(dates), test_dates):
        test_start = dates[start]
        stop = min(start+test_dates, len(dates))
        test_end = dates[stop] if stop < len(dates) else cutoff
        train = [i for i, r in dev if r["date"] < test_start and r["resolved_date"] < test_start]
        test = [i for i, r in dev if test_start <= r["date"] < test_end and r["resolved_date"] < test_end]
        splits.append(dict(train=train, test=test, test_start=test_start, test_end=test_end))
    return splits


def bh_qvalues(p_values):
    """Benjamini-Hochberg adjusted p-values in original order, including empty cells."""
    p_values = list(p_values)
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p in p_values):
        raise ValueError("p-values must be finite and in [0,1]")
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    result = [1.0] * len(order)
    running = 1.0
    for rank in range(len(order), 0, -1):
        i = order[rank-1]
        running = min(running, len(order)*p_values[i]/rank)
        result[i] = running
    return result


def shrink_means(means, sampling_variances, *, parent_mean):
    """Normal-normal MOM shrinkage for siblings sharing an already-shrunk parent."""
    means, noises = list(means), list(sampling_variances)
    if len(means) != len(noises) or not math.isfinite(parent_mean):
        raise ValueError("aligned means/variances and finite parent required")
    if any(not math.isfinite(x) for x in means+noises) or any(x < 0 for x in noises):
        raise ValueError("finite means and nonnegative sampling variances required")
    tau = max(0.0, variance(means)-mean(noises)) if len(means) > 1 else 0.0
    return [parent_mean + (tau/(tau+v) if tau+v else 0.0)*(m-parent_mean)
            for m, v in zip(means, noises)]


def bootstrap_ci(values, dates, *, boots=2000, seed=0):
    """Reuse the production date-cluster bootstrap (95%, three-date/five-trade minimum)."""
    values, dates = list(values), list(dates)
    if len(values) != len(dates) or any(not math.isfinite(x) for x in values):
        raise ValueError("aligned finite values and cluster dates required")
    if boots < 100:
        raise ValueError("at least 100 bootstrap replicates required")
    return ledger._boot_ci(values, dates, boots=boots, seed=seed)


def _sampling_variance(rows, key="net_r"):
    if not rows:
        return 0.0
    mu = mean(r[key] for r in rows)
    clusters = {}
    for r in rows:
        clusters[r["date"]] = clusters.get(r["date"], 0.0) + r[key]-mu
    g = len(clusters)
    if g < 2:
        return variance([r[key] for r in rows])/len(rows) if len(rows) > 1 else 0.0
    return g/(g-1)*sum(x*x for x in clusters.values())/len(rows)**2


def _pvalue(rows, key="net_r"):
    if len({r["date"] for r in rows}) < 3:
        return 1.0
    mu, v = mean(r[key] for r in rows), _sampling_variance(rows, key)
    return .5*math.erfc(mu/math.sqrt(2*v)) if v > 0 else (0.0 if mu > 0 else 1.0)


def _stats(rows, config):
    rs = [r["net_r"] for r in rows]
    ci = bootstrap_ci(rs, [r["date"] for r in rows], boots=config.boots, seed=config.seed)
    cvar = mean(sorted(rs)[:max(1, math.ceil(.05*len(rs)))]) if rs else None
    paired = [dict(r, delta=r["net_r"]-r["baseline_r"]) for r in rows if r.get("baseline_r") is not None]
    paired_ci = bootstrap_ci([r["delta"] for r in paired], [r["date"] for r in paired],
                             boots=config.boots, seed=config.seed)
    return dict(n=len(rs), mean=mean(rs) if rs else None, ci=ci, cvar05_r=cvar,
                p_value=max(_pvalue(rows), _pvalue(paired, "delta")) if len(paired) == len(rows) else 1.0,
                paired_ci=paired_ci, paired_complete=bool(rows) and len(paired) == len(rows))


def registration_record(axes, config):
    """Freshly hash harness, resolver, ledger helper and axis source files plus plan.

    Declare all axis constants in module source. Hidden runtime state, partials,
    closures and default arguments cannot be frozen safely and are refused.
    """
    paths = [Path(__file__), Path(__file__).with_name("portfolio_sim.py"),
             Path(__file__).with_name("prereg.py"), Path(__file__).with_name("promote.py"),
             ROOT / "web/tools/snipe_ledger.py", ROOT / "tools/experiment_ledger.py"]
    descriptions, constants = {}, {}
    for name, fn in axes.items():
        if (not inspect.isfunction(fn) or fn.__closure__ or fn.__defaults__ or fn.__kwdefaults__
                or fn.__name__ == "<lambda>"):
            raise ValueError("axes must be pure module-level source functions without closure/default state")
        source = inspect.getsourcefile(fn)
        if source is None:
            raise ValueError("axis source file is required for preregistration")
        paths.append(Path(source))
        descriptions[name] = f"{fn.__module__}.{fn.__qualname__}"
        def immutable(value):
            if value is None or isinstance(value, (str, bool, int)):
                return value
            if isinstance(value, float) and math.isfinite(value):
                return value
            if isinstance(value, tuple):
                return [immutable(v) for v in value]
            raise ValueError("axis globals must be immutable JSON constants; pass point-in-time values in rows")
        constants[name] = {key: immutable(value) for key, value in inspect.getclosurevars(fn).globals.items()}
    if any(a not in axes for cell in config.cells for a, _ in cell):
        raise ValueError("cell references an undeclared axis")
    protocol = dict(axis_functions=descriptions, axis_constants=constants, min_train_dates=config.min_train_dates,
                    test_dates=config.test_dates, boots=config.boots, seed=config.seed,
                    holdout_months=4, inference="date_cluster_normal_and_paired_baseline",
                    hierarchy="ordered_cell_prefixes", r_basis="ledger_net_r")
    return build_record(cells=config.cells, pass_bars=asdict(config.bars), code_paths=paths,
                        data_window=dict(start=config.window_start, end=config.window_end), protocol=protocol)


def _matches(levels, cell):
    return all(levels.get(a) == v for a, v in cell)


def _hierarchy(rows, levels, cells):
    keys = {()} | {cell[:depth] for cell in cells for depth in range(1, len(cell)+1)}
    groups = {cell: [r for r, lv in zip(rows, levels) if _matches(lv, cell)] for cell in keys}
    raw = {cell: mean(r["net_r"] for r in members) if members else None for cell, members in groups.items()}
    shrunk = {(): raw[()]}
    for depth in range(1, 4):
        parents = sorted({(cell[:-1], cell[-1][0]) for cell in keys if len(cell) == depth})
        for parent, axis in parents:
            siblings = sorted(cell for cell in keys if len(cell) == depth and cell[:-1] == parent
                              and cell[-1][0] == axis and groups[cell])
            if not siblings or shrunk.get(parent) is None:
                continue
            noise = []
            for cell in siblings:
                sample = groups[cell]
                if len({r["date"] for r in sample}) >= 2:
                    noise.append(_sampling_variance(sample))
                else:
                    parent_values = [r["net_r"] for r in groups[parent]]
                    noise.append(variance(parent_values)/len(sample) if len(parent_values) > 1 else 0.0)
            values = shrink_means([raw[c] for c in siblings], noise, parent_mean=shrunk[parent])
            shrunk.update(zip(siblings, values))
    return groups, shrunk


def run_grid(rows, axes, config, *, prereg_path, final=False):
    """Run only preregistered cells. Holdout features/outcomes are read iff final=True.

    Fold selection fits training cells only. Aggregate validation R contains only
    OOS rows from folds where that cell passed all development criteria. Selection
    for the final holdout is frozen using development data only. PROVEN requires
    net-positive halves, clustered CI, paired baseline, FDR, an explicit CVaR bar,
    passing OOS results and positive holdout; pre-final status is at most PROMISING.
    The returned N/CI/q columns always describe development, not pooled holdout.
    """
    if not isinstance(final, bool):
        raise ValueError("final must be an explicit bool")
    record = require_registration(prereg_path, registration_record(axes, config))
    rows = list(rows)
    cutoff = holdout_start(config.window_end)
    dev, hold, seen = [], [], set()
    for r in rows:
        d = r["date"]  # ONLY field accessed on sealed rows
        date.fromisoformat(d)
        if not config.window_start <= d <= config.window_end:
            continue
        if d >= cutoff and not final:
            continue
        if r.get("trade_id") is not None:
            identity = r["trade_id"]
            if not isinstance(identity, str) or not identity:
                raise ValueError("trade_id must be a nonempty string")
            identity = ("id", identity)
        else:
            symbol = r.get("symbol")
            if not isinstance(symbol, str) or not symbol:
                raise ValueError("unique trade_id or (symbol, date) required")
            identity = ("symbol_date", symbol, d)
        if identity in seen:
            raise ValueError("duplicate trade identity")
        seen.add(identity)
        resolved = r["resolved_date"]
        date.fromisoformat(resolved)
        if resolved < d or not math.isfinite(r["net_r"]):
            raise ValueError("finite net R and resolved_date >= date required")
        if r.get("baseline_r") is not None and not math.isfinite(r["baseline_r"]):
            raise ValueError("baseline R must be finite when supplied")
        if d < cutoff and resolved < cutoff:
            dev.append(r)
        elif final and d >= cutoff and resolved <= config.window_end:
            hold.append(r)
    dev.sort(key=lambda r: (r["date"], r["resolved_date"]))
    hold.sort(key=lambda r: (r["date"], r["resolved_date"]))
    levels = [{a: str(fn(r)) for a, fn in axes.items()} for r in dev]
    groups, shrunk = _hierarchy(dev, levels, config.cells)
    hold_levels = [{a: str(fn(r)) for a, fn in axes.items()} for r in hold]
    dates = sorted({r["date"] for r in dev})
    middle = dates[len(dates)//2] if dates else cutoff

    def summaries(sample, sample_levels):
        return [_stats([r for r, lv in zip(sample, sample_levels) if _matches(lv, c)], config) for c in config.cells]

    def passes(stats, q, *, require_n=True):
        return (stats["n"] >= (config.bars.min_n if require_n else config.bars.thin_n)
                and stats["mean"] is not None and stats["mean"] > 0
                and stats["ci"] is not None and stats["ci"][0] > 0
                and stats["paired_complete"] and stats["paired_ci"] is not None and stats["paired_ci"][0] > 0
                and q <= config.bars.fdr and config.bars.cvar_floor_r is not None
                and stats["cvar05_r"] >= config.bars.cvar_floor_r)

    out_of_sample = {c: [] for c in config.cells}
    folds = walk_forward_splits(dev, window_end=config.window_end,
                               min_train_dates=config.min_train_dates, test_dates=config.test_dates)
    fold_report = []
    for fold in folds:
        train = [dev[i] for i in fold["train"]]
        train_lv = [levels[i] for i in fold["train"]]
        stats = summaries(train, train_lv)
        qs = bh_qvalues([s["p_value"] for s in stats])
        _, train_shrunk = _hierarchy(train, train_lv, config.cells)
        selected = [c for c, st, q in zip(config.cells, stats, qs)
                    if passes(st, q) and train_shrunk.get(c) is not None and train_shrunk[c] > 0]
        for c in selected:
            out_of_sample[c].extend(dev[i] for i in fold["test"] if _matches(levels[i], c))
        fold_report.append(dict(test_start=fold["test_start"], test_end=fold["test_end"],
                                train_n=len(train), selected=[list(map(list, c)) for c in selected]))
    stats = summaries(dev, levels)
    qs = bh_qvalues([s["p_value"] for s in stats])
    oos = [_stats(out_of_sample[c], config) for c in config.cells]
    oos_qs = bh_qvalues([s["p_value"] for s in oos])
    development_passes = []
    halves = []
    for cell, st, q, os, oq in zip(config.cells, stats, qs, oos, oos_qs):
        members = groups[cell]
        first = [r["net_r"] for r in members if r["date"] < middle]
        second = [r["net_r"] for r in members if r["date"] >= middle]
        stable_halves = bool(first and second and mean(first) > 0 and mean(second) > 0)
        halves.append(stable_halves)
        development_passes.append(passes(st, q) and stable_halves and passes(os, oq, require_n=False)
                                  and shrunk.get(cell) is not None and shrunk[cell] > 0)
    hold_stats = []
    for cell, dev_pass in zip(config.cells, development_passes):
        # A rejected development cell never interrogates holdout outcomes for selection.
        hold_stats.append(_stats([r for r, lv in zip(hold, hold_levels) if _matches(lv, cell)], config)
                          if final and dev_pass else None)
    hold_qs = bh_qvalues([hs["p_value"] if hs is not None else 1.0 for hs in hold_stats])
    table = []
    for cell, st, q, os, dev_pass, stable_halves, hs, hq in zip(
            config.cells, stats, qs, oos, development_passes, halves, hold_stats, hold_qs):
        hold_pass = hs is not None and passes(hs, hq, require_n=False)
        status = "PROVEN" if dev_pass and hold_pass else (
            "PROMISING" if st["n"] >= config.bars.thin_n and st["mean"] > 0 and stable_halves else "UNPROVEN")
        table.append(dict(cell=list(map(list, cell)), N=st["n"], raw_mean_r=st["mean"],
                          shrunk_mean_r=shrunk.get(cell), ci=st["ci"], q_value=q, status=status,
                          thin=config.bars.thin_n <= st["n"] < config.bars.min_n,
                          cvar05_r=st["cvar05_r"], paired_ci=st["paired_ci"], stable_halves=stable_halves,
                          oos=os, holdout=hs, holdout_q_value=hq if hs is not None else None,
                          development_pass=dev_pass))
    test_counts = dict(training=len(folds)*len(config.cells), development=len(config.cells),
                       out_of_sample=len(config.cells), holdout=len(config.cells) if final else 0)
    return dict(rows=table, final=final, preregistration_id=Path(prereg_path).stem,
                preregistration_hash=record["hash"], cells_tried=len(config.cells),
                tests_attempted=sum(test_counts.values()), tests_by_phase=test_counts,
                holdout_start=cutoff, holdout_touched=final, walk_forward=fold_report)
