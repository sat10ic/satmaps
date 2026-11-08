# -*- coding: utf-8 -*-
"""Score yesterday's published plans against the next session's bhavcopy.

Usage: python tools/score_calls.py <prev_session> <session>
Reads market_map_<prev>.html and data/bhavcopy/sec_bhavdata_full_<DDMMYYYY>.csv.
Appends one JSON line to design/data/call_scores.jsonl and writes
design/REPORT_CALLS_<prev>_vs_<session>.md.

The 2026-09-22 → 2026-09-23 reference (handoff §3) is the check:
liquid n=443, median +0.56%, triggered 219, close-vs-fill median −0.05%, 48.4% above.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent
BHAV = REPO / "data" / "bhavcopy"
SERIES_KEEP = {"EQ", "BE", "BZ"}


def _median(vals: list[float]) -> float | None:
    xs = sorted(v for v in vals if v is not None)
    if not xs:
        return None
    n = len(xs)
    mid = n // 2
    return xs[mid] if n % 2 else (xs[mid - 1] + xs[mid]) / 2


def _pct_up(vals: list[float]) -> float | None:
    if not vals:
        return None
    return 100.0 * sum(1 for v in vals if v > 0) / len(vals)


def load_payload_rows(session: str) -> list[dict]:
    html = ROOT / f"market_map_{session}.html"
    if not html.exists():
        raise SystemExit(f"no payload page {html}")
    text = html.read_text(encoding="utf-8")
    marker = "const DATA = window.DATA = "
    i = text.find(marker)
    if i < 0:
        raise SystemExit(f"payload marker missing in {html.name}")
    raw = text[i + len(marker):]
    depth = ins = esc = 0
    end = -1
    ins_b = False
    for k, ch in enumerate(raw):
        if ins_b:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                ins_b = False
            continue
        if ch == '"':
            ins_b = True
            continue
        if ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
            if depth == 0:
                end = k + 1
                break
    data = json.loads(raw[:end])
    cols = data["rows"]["cols"]
    idx = {c: i for i, c in enumerate(cols)}
    rows = []
    for rec in data["rows"]["data"]:
        row = {c: rec[i] for c, i in idx.items()}
        if row.get("etf"):
            continue
        rows.append(row)
    return rows


def load_bhav(session: str) -> pd.DataFrame:
    y, m, d = session.split("-")
    name = f"sec_bhavdata_full_{d}{m}{y}.csv"
    path = BHAV / name
    if not path.exists():
        raise SystemExit(f"no bhavcopy {path}")
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    for col in ("SYMBOL", "SERIES", "CLOSE_PRICE", "PREV_CLOSE", "HIGH_PRICE", "LOW_PRICE", "OPEN_PRICE"):
        if col not in df.columns:
            raise SystemExit(f"{name} has no {col}")
    df["SERIES"] = df["SERIES"].astype(str).str.strip()
    df = df[df["SERIES"].isin(SERIES_KEEP)].copy()
    for col in ("CLOSE_PRICE", "PREV_CLOSE", "HIGH_PRICE", "LOW_PRICE", "OPEN_PRICE"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df[df["PREV_CLOSE"].notna() & (df["PREV_CLOSE"] > 0) & df["CLOSE_PRICE"].notna()]
    df["ret"] = df["CLOSE_PRICE"] / df["PREV_CLOSE"] - 1.0
    df["SYMBOL"] = df["SYMBOL"].astype(str).str.strip()
    return df.drop_duplicates("SYMBOL").set_index("SYMBOL")


def _num(v):
    return float(v) if isinstance(v, (int, float)) and v == v else None


STYLES = ("E1", "E2", "E3")


def style_fill(style: str, pivot: float, adr_pct: float | None,
                open_: float, high: float, low: float, close: float) -> tuple[bool, float | None]:
    """Whether this style's plan would have filled next session, and the fill price.

    E1 buy-stop: high >= pivot triggers; fill at the worse of open/pivot (a gap open
    above pivot fills at the open, not at the stale trigger).
    E2 strong close: only a close, so no intraday high/low test — needs close >= pivot,
    close in the top 30% of the day's range, and close <= pivot + 0.5 ADR (the
    entryPriceE2 ceiling, hero spec/build_theme_matrix.py stamp_entry_style); fills at
    the close itself (there is no earlier fill price for a close-only style).
    E3 retest limit: low <= pivot (the retest level) triggers; fill at the better of
    open/pivot (a gap open below pivot fills at the open, not at the stale limit)."""
    if style == "E1":
        filled = high >= pivot
        return filled, (max(open_, pivot) if filled else None)
    if style == "E2":
        rng = high - low
        top30 = (close >= low + 0.7 * rng) if rng > 0 else True
        cap = pivot * (1 + 0.5 * adr_pct / 100.0) if (adr_pct is not None and adr_pct > 0) else None
        filled = bool(top30 and close >= pivot and cap is not None and close <= cap)
        return filled, (close if filled else None)
    if style == "E3":
        filled = low <= pivot
        return filled, (min(open_, pivot) if filled else None)
    return False, None


def style_outcomes(plans: list[dict]) -> dict:
    """Per style (E1/E2/E3): fill this style's own rule against next-session OHLC,
    the R multiple / %-outcome at the session's close vs the plan's stop, and whether
    the stop was also touched that session (independent of the close-based outcome,
    same convention as the existing `stopped` flag above)."""
    out = {}
    for style in STYLES:
        rs, ns, filled_n, stopped_n = [], [], 0, 0
        for p in plans:
            if p.get("entryStyle") != style:
                continue
            ns.append(p)
            filled, fill = style_fill(style, p["pivot"], p["adr"], p["open"], p["high"], p["low"], p["close"])
            if not filled:
                continue
            filled_n += 1
            risk = fill - p["stop"]
            if p["low"] <= p["stop"]:
                stopped_n += 1
            if risk > 0:
                rs.append((p["close"] - fill) / risk)
        out[style] = {
            "n": len(ns),
            "filled": filled_n,
            "notFilled": len(ns) - filled_n,
            "stopped": stopped_n,
            "medianR": _median(rs),
        }
    return out


def review_line(style_out: dict, cum_filled: dict) -> str:
    """`Yesterday: N plans · F filled (styles) · median RR · U not triggered`
    (master §5.4 example). `cum_filled` is the running filled-count per style
    across all logged sessions (this one included) — a style stays
    `too early (n<200)` until its cumulative filled count clears 200 (master §5.4)."""
    n = sum(v["n"] for v in style_out.values())
    filled = sum(v["filled"] for v in style_out.values())
    not_filled = n - filled
    filled_styles = sorted(s for s, v in style_out.items() if v["filled"] > 0)
    all_rs = [v["medianR"] for v in style_out.values() if v["filled"] > 0 and v["medianR"] is not None]
    med = _median(all_rs)
    style_tag = f" ({'/'.join(filled_styles)})" if filled_styles else ""
    med_txt = f"{med:+.1f}R" if med is not None else "—"
    line = f"Yesterday: {n} plans · {filled} filled{style_tag} · median {med_txt} · {not_filled} not triggered"
    early = [s for s in STYLES if cum_filled.get(s, 0) < 200]
    if early:
        line += f" (too early (n<200): {', '.join(early)})"
    return line


def score(prev_rows: list[dict], bhav: pd.DataFrame) -> dict:
    # The universe baseline is the previous session's names that also traded
    # today (the handoff's "matched" count), not every series row in the bhavcopy.
    prev_syms = {str(r.get("s") or "") for r in prev_rows}
    uni = [float(bhav.at[s, "ret"]) for s in prev_syms if s in bhav.index]
    plans = []
    for r in prev_rows:
        pivot, stop = _num(r.get("planPivot")), _num(r.get("planStop"))
        adtv = _num(r.get("adtvCr"))
        if pivot is None or stop is None or adtv is None or adtv < 5:
            continue
        sym = str(r.get("s") or "")
        if sym not in bhav.index:
            continue
        bar = bhav.loc[sym]
        ret = float(bar["ret"])
        high, low, open_, close = float(bar["HIGH_PRICE"]), float(bar["LOW_PRICE"]), float(bar["OPEN_PRICE"]), float(bar["CLOSE_PRICE"])
        triggered = high >= pivot
        fill = max(pivot, open_)
        vs = (close / fill - 1.0) if triggered and fill > 0 else None
        plans.append({
            "s": sym, "ret": ret, "triggered": triggered, "stopped": low <= stop,
            "vs": vs, "rs": _num(r.get("rs63Pctile")), "family": r.get("planFamily"),
            # additive: style-aware scoring (master §5.4) needs the raw levels/OHLC
            # and the plan's own entry style, not just the E1 buy-stop numbers above.
            "pivot": pivot, "stop": stop, "adr": _num(r.get("adr20")),
            "open": open_, "high": high, "low": low, "close": close,
            "entryStyle": r.get("entryStyle"),
        })
    trig = [p for p in plans if p["triggered"]]
    vs = [p["vs"] for p in trig if p["vs"] is not None]
    worst = sorted(trig, key=lambda p: p["vs"] if p["vs"] is not None else 0)[:3]

    def band(pred):
        xs = [p["ret"] for p in plans if pred(p)]
        return {"n": len(xs), "median": _median(xs), "up": _pct_up(xs)}

    def fam(name):
        return band(lambda p: p["family"] == name)

    return {
        "universe": {"n": len(uni), "median": _median(uni), "up": _pct_up(uni)},
        "liquid": {
            "n": len(plans), "median": _median([p["ret"] for p in plans]), "up": _pct_up([p["ret"] for p in plans]),
            "triggered": sum(1 for p in plans if p["triggered"]),
            "stopped": sum(1 for p in plans if p["stopped"]),
        },
        "rs90": band(lambda p: p["rs"] is not None and p["rs"] >= 90),
        "rsUnder50": band(lambda p: p["rs"] is not None and p["rs"] < 50),
        "triggeredFill": {
            "n": len(vs), "median": _median(vs),
            "above": (100.0 * sum(1 for v in vs if v > 0) / len(vs)) if vs else None,
        },
        "worst": [{"s": p["s"], "vs": p["vs"]} for p in worst],
        "hvc": fam("HVC_RECLAIM"),
        "styleOutcomes": style_outcomes(plans),
    }


def _fmt(v, digits=2, signed=True):
    if v is None:
        return "—"
    pct = v * 100.0
    return f"{pct:+.{digits}f}%" if signed else f"{pct:.{digits}f}%"


def load_cum_filled(log: Path) -> dict:
    """Cumulative filled count per style across every session already logged, for
    the `too early (n<200)` gate (master §5.4). Missing/old records (no
    styleOutcomes) contribute 0 — never a guess."""
    cum = {s: 0 for s in STYLES}
    if not log.exists():
        return cum
    for line in log.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        for style, v in (rec.get("styleOutcomes") or {}).items():
            if style in cum and isinstance(v, dict):
                cum[style] += int(v.get("filled") or 0)
    return cum


def report_md(prev: str, session: str, s: dict, review: str | None = None) -> str:
    liq, uni, fill = s["liquid"], s["universe"], s["triggeredFill"]
    lines = [
        f"# Calls {prev} → {session}",
        "",
        f"Universe median {_fmt(uni['median'])} / {uni['up']:.1f}% up (n = {uni['n']}).",
        f"Liquid plans n = {liq['n']}, median {_fmt(liq['median'])}, {liq['up']:.1f}% up, triggered {liq['triggered']}, stopped {liq['stopped']}.",
        f"RS 90+ liquid n = {s['rs90']['n']}, median {_fmt(s['rs90']['median'])}, {s['rs90']['up']:.1f}% up.",
        f"RS < 50 liquid n = {s['rsUnder50']['n']}, median {_fmt(s['rsUnder50']['median'])}, {s['rsUnder50']['up']:.1f}% up.",
        f"Triggered close vs fill median {_fmt(fill['median'])}, {fill['above']:.1f}% closed above the fill (n = {fill['n']}).",
        "Worst triggered: " + ", ".join(f"{w['s']} {_fmt(w['vs'])}" for w in s["worst"]) + ".",
        f"HVC_RECLAIM liquid n = {s['hvc']['n']}, median {_fmt(s['hvc']['median'])}, {s['hvc']['up']:.1f}% up.",
        "",
        f"Track line: Yesterday's plans: {_fmt(liq['median'])} median vs market {_fmt(uni['median'])} · "
        f"breakouts bought at the trigger: {_fmt(fill['median'])} median ({fill['above']:.0f}% closed above entry).",
    ]
    # additive: style-aware outcomes (master §5.4 Review line) — appended after the
    # existing report, none of the lines above change.
    so = s.get("styleOutcomes") or {}
    if so:
        lines.append("")
        lines.append("## Style outcomes (E1/E2/E3)")
        for style in STYLES:
            v = so.get(style) or {}
            med = f"{v['medianR']:+.2f}R" if v.get("medianR") is not None else "—"
            lines.append(
                f"{style}: n = {v.get('n', 0)}, filled {v.get('filled', 0)}, "
                f"not filled {v.get('notFilled', 0)}, stopped {v.get('stopped', 0)}, median {med}."
            )
    if review:
        lines.append("")
        lines.append(f"Review: {review}")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    # additive: an optional 3rd positional arg redirects the log-append and report
    # write into a scratch dir instead of design/data + design/ (dry mode) — the
    # cumulative style history is still read from the REAL log (read-only), so the
    # too-early(n<200) gate is accurate even in a dry run.
    if len(argv) not in (3, 4):
        print("usage: python tools/score_calls.py <prev_session> <session> [dry_run_dir]", file=sys.stderr)
        return 2
    prev, session = argv[1], argv[2]
    dry_dir = Path(argv[3]) if len(argv) == 4 else None
    rows = load_payload_rows(prev)
    bhav = load_bhav(session)
    out = score(rows, bhav)
    real_log = ROOT / "design" / "data" / "call_scores.jsonl"
    cum = load_cum_filled(real_log)
    for style, v in out["styleOutcomes"].items():
        cum[style] = cum.get(style, 0) + v["filled"]
    review = review_line(out["styleOutcomes"], cum)
    record = {"prev": prev, "session": session, "scoredAt": datetime.now().astimezone().isoformat(timespec="seconds"),
              "reviewLine": review, **out}
    if dry_dir is not None:
        dry_dir.mkdir(parents=True, exist_ok=True)
        log = dry_dir / "call_scores.jsonl"
        report = dry_dir / f"REPORT_CALLS_{prev}_vs_{session}.md"
        print(f"[dry-run] not writing to {real_log} or design/REPORT_CALLS_*.md — output under {dry_dir}", file=sys.stderr)
    else:
        log = real_log
        report = ROOT / "design" / f"REPORT_CALLS_{prev}_vs_{session}.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    report.write_text(report_md(prev, session, out, review), encoding="utf-8")
    print(report_md(prev, session, out, review))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
