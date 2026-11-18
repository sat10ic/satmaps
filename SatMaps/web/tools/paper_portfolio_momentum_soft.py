#!/usr/bin/env python3
"""Two softer versions of the paper account MOMENTUM_15, tracked forward (18 Nov 2026). PAPER ONLY.

Registration: design/PAPER_PORTFOLIO_MOMENTUM_SOFT_PREREG_2026-11-18.md (written before any forward row; md5-guarded).
  MOMENTUM_15_BRAKE    all in the rule; half to cash at a month-end once MOMENTUM_15 is more than 20% under its high; back at within 10%
  MOMENTUM_15_CASH70   70% in the rule, 30% in cash, reset at each month-end (the brake's control)
Both are two pots (in the rule, in cash earning nothing) driven by MOMENTUM_15's own daily results, read from its file; no prices are loaded here.
Usage, from SatMaps/:
  python3 web/tools/paper_portfolio_momentum_soft.py                       (reads web/public/data/paper_portfolio_momentum.json; writes web/public/data + design/data)
  python3 web/tools/paper_portfolio_momentum_soft.py --src FILE --out FILE [--old FILE]
Test: python3 web/tools/test_paper_portfolio_momentum_soft.py
"""
# ============================================================================================================== FROZEN 18 Nov 2026
REG_REL = "design/PAPER_PORTFOLIO_MOMENTUM_SOFT_PREREG_2026-11-18.md"
REG_MD5 = "f3c59116737c6c922fdf341c90bcada5"
SRC_ID = "MOMENTUM_15"
EQ0 = 150000.0
COST = 0.002
BRAKE_ON, BRAKE_OFF, BRAKE_SHARE = -0.20, -0.10, 0.5
CASH_SHARE = 0.70
READ_FALL, READ_REGAIN, READ_MONTHS, READ_SHALLOWER = -20.0, 0.5, 36, 5.0
SPECS = {"MOMENTUM_15_BRAKE": "all of the account in the monthly strongest-15 rule; at a month-end half goes to cash once that rule is more than 20% under its highest value since the start; back to all of it when it is within 10% of that high",
         "MOMENTUM_15_CASH70": "70% in the monthly strongest-15 rule and 30% in cash, reset to 70/30 at each month-end"}
READ_RULE = ("Read once, at the first run after MOMENTUM_15 has fallen 20% or more from a high and regained half of that fall, or after 36 monthly changes: 'the brake did its job' if the brake account's worst fall is at least "
             "5.0 points shallower than MOMENTUM_15's and its return is at least the 70/30 account's; otherwise 'no better than a steady 70/30'. Until then 'recording'. Never called proven or a recommendation.")
# ==================================================================================================================================
import hashlib, inspect, json, sys
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
SRC, OUT, KEEP = PUB / "paper_portfolio_momentum.json", PUB / "paper_portfolio_momentum_soft.json", DATA / "paper_portfolio_momentum_soft.json"
REG = ROOT / REG_REL


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def check_registration():
    h = md5(REG)
    if h != REG_MD5: raise SystemExit(f"registration {REG_REL} changed (md5 {h} != {REG_MD5}); refusing to run")
    return h


# ---------------------------------------------------------------- rule functions
def month_starts(days):
    """indexes of the first session of a new calendar month: the month-end before it is when a share is reset"""
    return [i for i in range(1, len(days)) if days[i][:7] != days[i - 1][:7]]


def brake_targets(days, line):
    """the share in the rule to hold from each month's first session, from MOMENTUM_15's own line up to the month-end before it"""
    out = {}; half = False; hi = EQ0
    for i in range(1, len(days)):
        hi = max(hi, line[i - 1])
        if days[i][:7] != days[i - 1][:7]:
            under = line[i - 1] / hi - 1
            if under < BRAKE_ON: half = True
            elif under >= BRAKE_OFF: half = False
            out[i] = BRAKE_SHARE if half else 1.0
    return out


def two_pots(days, line, first_share, targets):
    """S in the rule, C in cash earning nothing; the share is reset to targets[i] before session i's result; 0.20% of the value moved.
    line = MOMENTUM_15's value on each session; its first-day result already carries the cost of the first buys"""
    S = first_share * EQ0; C = EQ0 - S; out = []; shares = []
    for i in range(len(days)):
        if i in targets:
            tot = S + C; want = targets[i] * tot; moved = abs(want - S); S = want; C = tot - want - moved * COST
        S *= line[i] / (line[i - 1] if i else EQ0); out.append(S + C); shares.append(S / (S + C) if S + C > 0 else 0.0)
    return out, shares


def worst_fall_pct(vals):
    hi = EQ0; w = 0.0
    for v in vals:
        hi = max(hi, v); w = min(w, 100 * (v / hi - 1))
    return round(w, 2)


def fell_and_regained(line):
    """MOMENTUM_15 has fallen READ_FALL or more from a high and then regained READ_REGAIN of that fall"""
    hi = EQ0; lo = EQ0
    for v in line:
        if v >= hi: hi = lo = v; continue
        lo = min(lo, v)
        if 100 * (lo / hi - 1) <= READ_FALL and v >= lo + READ_REGAIN * (hi - lo): return True
    return False


def first_read(line, brake, cash, months):
    if not (fell_and_regained(line) or months >= READ_MONTHS): return None
    fb, fm = worst_fall_pct(brake), worst_fall_pct(line); rb, rc = 100 * (brake[-1] / EQ0 - 1), 100 * (cash[-1] / EQ0 - 1); ok = (fb - fm) >= READ_SHALLOWER and rb >= rc
    return {"monthly_changes": months, "momentum_15_worst_fall_pct": fm, "brake_worst_fall_pct": fb, "cash70_worst_fall_pct": worst_fall_pct(cash), "brake_return_pct": round(rb, 2), "cash70_return_pct": round(rc, 2),
            "momentum_15_return_pct": round(100 * (line[-1] / EQ0 - 1), 2), "result": "the brake did its job" if ok else "no better than a steady 70/30"}


RULE_FUNCS = (month_starts, brake_targets, two_pots, worst_fall_pct, fell_and_regained, first_read)


def fingerprint():
    parts = (REG_REL, REG_MD5, SRC_ID, EQ0, COST, BRAKE_ON, BRAKE_OFF, BRAKE_SHARE, CASH_SHARE, READ_FALL, READ_REGAIN, READ_MONTHS, READ_SHALLOWER, SPECS, READ_RULE, *(inspect.getsource(f) for f in RULE_FUNCS))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


FINGERPRINT = "973858d758c28ca1"


# ---------------------------------------------------------------- display (not rules)
def run(src, out_paths, old_path):
    check_registration()
    if fingerprint() != FINGERPRINT: raise SystemExit(f"frozen rules changed (fingerprint {fingerprint()} != {FINGERPRINT}): start a new ledger file instead")
    sdoc = json.loads(Path(src).read_text(encoding="utf-8")); mom = next(p for p in sdoc["portfolios"] if p["id"] == SRC_ID); eq = mom["equity"]; days = [r[0] for r in eq]; line = [float(r[1]) for r in eq]; started = bool(days)
    old = {}
    if old_path is not None and Path(old_path).exists(): old = {p["id"]: p for p in json.loads(Path(old_path).read_text(encoding="utf-8"))["portfolios"]}
    ms = month_starts(days); bt = brake_targets(days, line); curves = {}; shares = {}; conflicts = {k: [] for k in SPECS}
    if started:
        curves["MOMENTUM_15_BRAKE"], shares["MOMENTUM_15_BRAKE"] = two_pots(days, line, 1.0, bt)
        curves["MOMENTUM_15_CASH70"], shares["MOMENTUM_15_CASH70"] = two_pots(days, line, CASH_SHARE, {i: CASH_SHARE for i in ms})
    fr = None
    if started: fr = (old.get("MOMENTUM_15_BRAKE") or {}).get("first_read") or first_read(line, curves["MOMENTUM_15_BRAKE"], curves["MOMENTUM_15_CASH70"], len(ms))
    if fr is not None and "read_on" not in fr: fr = dict(fr, read_on=days[-1])
    pfs = []
    for pid, words in SPECS.items():
        if started:
            cv = curves[pid]; rows = [[d, round(v, 2), round(m, 2)] for d, v, m in zip(days, cv, line)]; o = (old.get(pid) or {}).get("equity", []); om = {r[0]: r for r in o if r[0] < days[-1]}; kept = []
            for r in rows[:-1]:
                if r[0] in om:
                    if om[r[0]] != r: conflicts[pid].append(r[0])
                    kept.append(om[r[0]])
                else: kept.append(r)
            for d in om:
                if d not in set(days): conflicts[pid].append(d + " (kept, not replayed)")
            rows = kept + rows[-1:]; end = rows[-1][1]; share_now = shares[pid][-1]; want = (bt.get(ms[-1], 1.0) if ms else 1.0) if pid == "MOMENTUM_15_BRAKE" else CASH_SHARE
            changes = []; prev = 1.0
            for i in (sorted(bt) if pid == "MOMENTUM_15_BRAKE" else []):
                if bt[i] != prev: changes.append([days[i], bt[i]]); prev = bt[i]
            counters = {"monthly_changes": len(ms), "end_equity_rs": end, "return_pct": round(100 * (end / EQ0 - 1), 2), "momentum_15_return_pct": round(100 * (line[-1] / EQ0 - 1), 2), "max_drawdown_pct": worst_fall_pct([r[1] for r in rows]),
                        "momentum_15_max_drawdown_pct": worst_fall_pct(line), "share_in_rule_now_pct": round(100 * share_now, 1), "target_share_pct": round(100 * want, 1)}
            tonight = {"signal_evening": days[-1], "share_in_rule_now_pct": round(100 * share_now, 1), "target_share_pct": round(100 * want, 1), "brake_on": bool(want < 1.0) if pid == "MOMENTUM_15_BRAKE" else None,
                       "momentum_15_under_its_high_pct": round(100 * (line[-1] / max([EQ0] + line) - 1), 2)}
            status = fr["result"] if fr else "recording"
        else:
            rows, changes = [], []; counters = {"monthly_changes": 0, "end_equity_rs": EQ0, "return_pct": 0.0, "momentum_15_return_pct": 0.0, "max_drawdown_pct": 0.0, "momentum_15_max_drawdown_pct": 0.0, "share_in_rule_now_pct": None,
                                                 "target_share_pct": 100.0 if pid == "MOMENTUM_15_BRAKE" else round(100 * CASH_SHARE, 1)}
            tonight = {"signal_evening": sdoc["_meta"]["session"], "share_in_rule_now_pct": None, "target_share_pct": counters["target_share_pct"], "brake_on": False if pid == "MOMENTUM_15_BRAKE" else None, "momentum_15_under_its_high_pct": None}
            status = "not started: starts with MOMENTUM_15's first monthly change"
        pfs.append({"id": pid, "rule": words, "status": status, "first_entry_session": days[0] if started else None, "counters": counters, "first_read": fr, "tonight": tonight, "share_changes": changes, "equity": rows,
                    "equity_columns": ["session", "account_rs", "momentum_15_rs"]})
    meta = {"built_by": "web/tools/paper_portfolio_momentum_soft.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "paper_only": True, "session": sdoc["_meta"]["session"], "source": "web/public/data/paper_portfolio_momentum.json",
            "source_fingerprint": sdoc["_meta"].get("fingerprint"), "registration": REG_REL, "registration_md5": REG_MD5, "fingerprint": fingerprint(),
            "status": "Edge hunt H: the fall brake passed its pre-set tests narrowly (1 of 10 nearby settings pass); not shown to beat a steady share in cash. Paper accounts only; never called proven or a recommendation",
            "history": {"source": "design/data/edge_hunt_h.json, 2011-2026, cash earning nothing", "momentum_15": {"yearly_return_pct": 28.9, "worst_fall_pct": -54.9}, "brake": {"yearly_return_pct": 22.5, "worst_fall_pct": -39.5},
                        "cash70": {"yearly_return_pct": 20.7, "worst_fall_pct": -40.9}, "brake_nearby_settings_useful": 1, "brake_nearby_settings": 10},
            "read_rule": READ_RULE, "limit": "whole shares are not modelled: at half size a Rs 1,50,000 account cannot buy every share MOMENTUM_15 holds",
            "finality": "equity points before the latest session are kept as first written", "replay_conflicts": {k: len(v) for k, v in conflicts.items()}, "replay_conflict_examples": {k: v[:5] for k, v in conflicts.items() if v}}
    txt = json.dumps({"_meta": meta, "portfolios": pfs}, indent=1, ensure_ascii=False) + "\n"
    for p in out_paths: Path(p).write_text(txt, encoding="utf-8")
    print(f"paper momentum, softer versions {meta['session']}: " + "; ".join(f"{p['id']} {p['status']}, value {p['counters']['end_equity_rs']}, share in the rule {p['counters']['share_in_rule_now_pct']}" for p in pfs) + f"; replay conflicts {sum(meta['replay_conflicts'].values())}")
    return {"_meta": meta, "portfolios": pfs}


def main(argv):
    arg = lambda k: Path(argv[argv.index(k) + 1]) if k in argv else None
    if "--out" in argv: return run(arg("--src") or SRC, [arg("--out")], arg("--old"))
    return run(SRC, [OUT, KEEP], KEEP)


if __name__ == "__main__":
    main(sys.argv[1:])
