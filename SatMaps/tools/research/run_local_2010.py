#!/usr/bin/env python3
"""LOCAL ONLY (owner decision 3, 14 Nov 2026): re-run studies 1, 2, 3 and the pre-registered follow-up tests on the store from 2010.
Cannot run in the cloud copy (no 2010 store, no histories). Section 6 of design/FOLLOWUP_TESTS_PREREG_2026-11-14.md.

Every input is required. The script checks all of them first and stops with a message naming each missing or unreadable one; it runs
nothing partly. Nothing in the repository's result files is overwritten: every output goes under --out.

  python tools/research/run_local_2010.py --store <bhav folder from 2010> --fund-list <NSE_ETF_list.csv> --board-meetings <board_meetings.jsonl>
      --deals <deals_all.jsonl> --insider <insider_all.jsonl> --shareholding <shareholding_all.jsonl> --intraday <intraday folder> --out <empty folder>

How the inputs are used (in this process; no study file is edited):
  --store           BHAV for every study (stalk_core.load_panel via bhav_store)
  --fund-list       asym_core.fund_symbol_mask is replaced in this process by exact membership of the official list (--fund-mode replace,
                    the default) or by the list OR the heuristic screen (--fund-mode union); the per-day range rule (clause a) stays
  --deals / --insider / --shareholding   staged as deals.jsonl / insider.jsonl / shareholding.jsonl in <out>/data/feeds, beside links to the
                    repository's other feed files; every study's DATA / FEEDS points there
  --intraday        <SYMBOL>_<YYYY-MM-DD>.csv bars (time,open,high,low,close); followup_tests resolves the fill-day order with them
  --board-meetings  checked and staged as feeds/board_meetings.<ext>; no study reads it yet (study 2's 'results due' bin needs a code change)
Order: asym_map -> asym_portfolio -> explosion_signs -> combo_factors -> followup_tests. Tests: tools/research/test_run_local_2010.py.
"""
import argparse, csv, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
FEEDS_REPO = ROOT / "design" / "data" / "feeds"
BHAV_NAME = re.compile(r"(sec_bhavdata_full_\d{8}|cm\d{2}[A-Z]{3}\d{4}bhav|BhavCopy_NSE_CM_0_0_0_\d{8}_F_0000)\.csv$", re.I)
NEED = {"deals": ("date", "symbol", "client", "side"), "insider": ("symbol", "filed_date", "acq_disp", "mode", "trade_to"),
        "shareholding": ("symbol", "published_at", "quarter_end", "d_fpi_pp")}
MIN_DEALS_BEFORE, MIN_QUARTERS = "2026-01-01", 8


def parse(argv):
    a = argparse.ArgumentParser(description="local 2010 re-run of studies 1-3 and the follow-up tests")
    for f in ("store", "fund-list", "board-meetings", "deals", "insider", "shareholding", "intraday", "out"): a.add_argument("--" + f)
    a.add_argument("--fund-mode", choices=("replace", "union"), default="replace")
    return a.parse_args(argv)


def _first_json(p):
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            if line.strip(): return json.loads(line)
    return None


def _year_of_bhav(name):
    m = re.search(r"(\d{8})", name)
    if m: return int(m.group(1)[4:])
    m = re.search(r"\d{2}[A-Z]{3}(\d{4})", name, re.I)
    return int(m.group(1)) if m else None


def check_inputs(a):
    """list of problems, each naming the input; empty when every input is present and readable"""
    bad = []
    def need(flag, val):
        if not val: bad.append(f"--{flag}: not given"); return False
        if not Path(val).exists(): bad.append(f"--{flag}: {val} does not exist"); return False
        return True
    if need("store", a.store):
        if not Path(a.store).is_dir(): bad.append(f"--store: {a.store} is not a folder")
        else:
            yrs = [y for y in (_year_of_bhav(p.name) for p in Path(a.store).iterdir() if BHAV_NAME.search(p.name)) if y]
            if not yrs: bad.append(f"--store: no NSE daily files (sec_bhavdata_full_DDMMYYYY.csv / cmDDMONYYYYbhav.csv) in {a.store}")
            elif min(yrs) > 2010: bad.append(f"--store: earliest daily file is from {min(yrs)}, not 2010")
    if need("fund-list", a.fund_list):
        try:
            with open(a.fund_list, encoding="utf-8-sig") as fh: hdr = [h.strip().upper() for h in next(csv.reader(fh))]
            if "SYMBOL" not in hdr: bad.append(f"--fund-list: {a.fund_list} has no SYMBOL column (header {hdr[:6]})")
            elif len(load_fund_list(a.fund_list)) < 50: bad.append(f"--fund-list: {a.fund_list} lists under 50 funds; not the official list")
        except Exception as e: bad.append(f"--fund-list: {a.fund_list} unreadable ({e})")
    if need("board-meetings", a.board_meetings):
        try:
            p = Path(a.board_meetings)
            if p.suffix == ".jsonl":
                r = _first_json(p); keys = set(r or {})
            else:
                with open(p, encoding="utf-8-sig") as fh: keys = {h.strip().lower() for h in next(csv.reader(fh))}
            if "symbol" not in keys or not any("date" in k for k in keys): bad.append(f"--board-meetings: {p} needs a symbol column and a date column (has {sorted(keys)[:8]})")
        except Exception as e: bad.append(f"--board-meetings: {a.board_meetings} unreadable ({e})")
    for flag in ("deals", "insider", "shareholding"):
        val = getattr(a, flag)
        if not need(flag, val): continue
        try:
            r = _first_json(val)
            miss = [k for k in NEED[flag] if r is None or k not in r]
            if miss: bad.append(f"--{flag}: {val} rows lack {miss}"); continue
            dk = {"deals": "date", "insider": "filed_date"}.get(flag)
            if dk:
                first = min((json.loads(l)[dk] or "9999") for l in open(val, encoding="utf-8") if l.strip())
                if first >= MIN_DEALS_BEFORE: bad.append(f"--{flag}: {val} starts {first}; the history before 2026 is the point of the re-run")
            else:
                qs = {json.loads(l).get("quarter_end") for l in open(val, encoding="utf-8") if l.strip()}
                if len(qs) < MIN_QUARTERS: bad.append(f"--shareholding: {val} holds {len(qs)} quarters; at least {MIN_QUARTERS} are needed")
        except Exception as e: bad.append(f"--{flag}: {val} unreadable ({e})")
    if need("intraday", a.intraday):
        if not Path(a.intraday).is_dir(): bad.append(f"--intraday: {a.intraday} is not a folder")
        elif not any(re.match(r".+_\d{4}-\d{2}-\d{2}\.csv$", p.name) for p in Path(a.intraday).iterdir()): bad.append(f"--intraday: no <SYMBOL>_<YYYY-MM-DD>.csv files in {a.intraday}")
    if not a.out: bad.append("--out: not given")
    elif Path(a.out).exists() and any(Path(a.out).iterdir()): bad.append(f"--out: {a.out} is not empty")
    elif Path(a.out).resolve() in (ROOT.resolve(), (ROOT / "design" / "data").resolve(), (ROOT / "web" / "public" / "data").resolve()): bad.append("--out: must not be a repository result folder")
    return bad


def load_fund_list(p):
    with open(p, encoding="utf-8-sig") as fh:
        rd = csv.DictReader(fh); key = next(k for k in rd.fieldnames if k.strip().upper() == "SYMBOL")
        return {r[key].strip().upper() for r in rd if r.get(key) and r[key].strip()}


def stage(a):
    out = Path(a.out).resolve(); feeds = out / "data" / "feeds"; pub = out / "public"; feeds.mkdir(parents=True); pub.mkdir(parents=True)
    supplied = {"deals.jsonl": a.deals, "insider.jsonl": a.insider, "shareholding.jsonl": a.shareholding, "board_meetings" + Path(a.board_meetings).suffix: a.board_meetings}
    for name, src in supplied.items(): (feeds / name).symlink_to(Path(src).resolve())
    for p in FEEDS_REPO.iterdir():
        if not (feeds / p.name).exists(): (feeds / p.name).symlink_to(p.resolve())
    return out, feeds, pub


def run_all(a):
    os.environ["BHAV"] = str(Path(a.store).resolve()); os.environ["FOLLOWUP_INTRADAY"] = str(Path(a.intraday).resolve()); os.environ["FOLLOWUP_SKIP_REPRO"] = "1"
    out, feeds, pub = stage(a)
    sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
    import numpy as np
    import stalk_core, asym_core as A
    funds = load_fund_list(a.fund_list); heur = A.fund_symbol_mask
    def mask(P):
        if getattr(P, "_FUNDSYM_OFFICIAL", None) is None:
            off = np.array([s.upper() in funds for s in P.syms]); P._FUNDSYM_OFFICIAL = off | heur(P) if a.fund_mode == "union" else off
        return P._FUNDSYM_OFFICIAL
    A.fund_symbol_mask = mask
    stalk_core.DATA = out / "data"
    import asym_map, asym_portfolio, explosion_signs, combo_factors, followup_tests
    for m in (asym_map, explosion_signs, combo_factors): m.DATA = out / "data"
    combo_factors.FEEDS = feeds; combo_factors.PUB = pub; followup_tests.OUT_DIR = out / "data"; followup_tests.INTRADAY = os.environ["FOLLOWUP_INTRADAY"]
    (out / "data" / "run_local_2010.json").write_text(json.dumps({"inputs": {k: str(v) for k, v in vars(a).items()}, "fund_list_symbols": len(funds)}, indent=1), encoding="utf-8")
    for name, m in (("asym_map", asym_map), ("asym_portfolio", asym_portfolio), ("explosion_signs", explosion_signs), ("combo_factors", combo_factors), ("followup_tests", followup_tests)):
        print(f"=== {name}"); m.main()
    print(f"done: results in {out / 'data'}")


def main(argv=None):
    a = parse(sys.argv[1:] if argv is None else argv)
    bad = check_inputs(a)
    if bad: raise SystemExit("run_local_2010: not run. Missing or unreadable inputs:\n  - " + "\n  - ".join(bad))
    run_all(a)


if __name__ == "__main__":
    main()
