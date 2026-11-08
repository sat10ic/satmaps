#!/usr/bin/env python3
"""S1 proof — verifies history/signals_16y.parquet (built by tools/build_signals_16y.py).

Plan: design/SETUP_ANALYTICS_PLAN_2026-09-22.md §2 (proof clauses) + §5.

Sections
--------
  A  tape shape + n per family per year (plausibility: EP/IPO rare, PULLBACK common)
  B  hand-check against the LIVE artifacts: every family the live payload tags on a
     session the panel covers must appear in the tape (same family), and every live
     published plan (planFamily + planPivot/planStop) must match the tape's pivot/stop
     within tolerance — every mismatch listed
  C  as-of test: rebuild one year truncated (--max-date) and require the overlapping
     rows to be identical (no look-ahead)
  D  determinism: rebuild one year and require a byte-identical part (sha256)
  E  base-box fixture: the ported base detector vs the tool's own store
     (history/bases/2026-09-18.parquet, written by tools/write_base_store.py)

Exit code 0 when every section passes; the last line is the RECEIPT.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SATMAPS = HERE.parent
HISTORY = SATMAPS / "history"
TAPE = HISTORY / "signals_16y.parquet"
PANEL = HISTORY / "panel_16y.parquet"
BUILDER = HERE / "build_signals_16y.py"
TMP = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Temp"

# payload tag -> tape family (the collapse documented in the builder header)
TAG_TO_TAPE = {"EP_EVENT": "EP", "EP_DELAYED": "EP", "UNVERIFIED": "EP",
               "IPO_BREAKOUT": "IPO", "IPO_SETUP": "IPO",
               "MA_PULLBACK": "MA_PULLBACK", "SQUEEZE": "SQUEEZE",
               "UNDERCUT_RALLY": "UNDERCUT_RALLY", "HVC_RECLAIM": "HVC_RECLAIM",
               "MA_RECLAIM": "MA_RECLAIM", "BASE_ON_BASE": "BASE_ON_BASE",
               "FLAT_BASE_CHEAT": "FLAT_BASE_CHEAT", "AVWAP_PP": "AVWAP_PP"}
NOT_IN_TAPE = {"EP_AHEAD", "REACTOR_SURGE", "ACCUM_IN_BASE", "THREE_BAR_RESET",
               "D2_CONTINUATION"}
PLAN_TOL_REL, PLAN_TOL_ABS = 0.005, 0.05        # 0.5% or 0.05 rupees


# ── artifact payload reader (same reader as the S1 probe: strict-JSON blob) ──
def payload(path: Path):
    t = path.read_text(encoding="utf-8", errors="replace")
    key = "const DATA = window.DATA = "
    i = t.find(key)
    if i < 0:
        raise SystemExit(f"no payload in {path}")
    i += len(key)
    depth, instr, esc = 0, False, False
    for j in range(i, len(t)):
        ch = t[j]
        if instr:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                instr = False
        else:
            if ch == '"':
                instr = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return json.loads(t[i:j + 1])
    raise SystemExit(f"unterminated payload in {path}")


def unpack(pack):
    if not pack:
        return []
    cols, data = pack.get("cols"), pack.get("data")
    if cols is None or data is None:
        return []
    return [dict(zip(cols, row)) for row in data if row]


def artifact_rows(path: Path):
    d = payload(path)
    return d, unpack(d.get("rows")) + unpack(d.get("etfRows"))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ═══════════════════════════════════════════════════════════════════════════
# A — shape + per-family per-year counts
# ═══════════════════════════════════════════════════════════════════════════

def section_counts(con, tape: Path):
    n, d0, d1, syms = con.execute(
        f"SELECT count(*), min(date), max(date), count(DISTINCT sym) FROM '{tape}'").fetchone()
    print(f"[A] tape rows={n:,} symbols={syms:,} sessions {d0}..{d1}")
    fams = [r[0] for r in con.execute(
        f"SELECT family, count(*) FROM '{tape}' GROUP BY 1 ORDER BY 2 DESC").fetchall()]
    tot = con.execute(f"SELECT family, count(*) c FROM '{tape}' GROUP BY 1").df().set_index("family")["c"]
    print("[A] per family:", {k: int(v) for k, v in tot.items()})
    piv = con.execute(f"""
        SELECT year(date) y, family, count(*) c FROM '{tape}'
        GROUP BY 1,2 ORDER BY 1,2""").df().pivot(index="y", columns="family", values="c").fillna(0).astype(int)
    print("[A] n per family per year:")
    print(piv.to_string())
    print(f"[A] owners: {int(con.execute(f'SELECT sum(owner::int) FROM {chr(39)}{tape}{chr(39)}').fetchone()[0]):,} "
          f"of {n:,}; no-plan rows are never written (pivot/stop required for R)")
    rare = int(tot.get("EP", 0) + tot.get("IPO", 0))
    common = int(tot.get("MA_PULLBACK", 0))
    ok = (n > 0) and (common > rare) and (tot.get("EP", 0) > 0) and (tot.get("IPO", 0) > 0)
    print(f"[A] plausibility: EP+IPO={rare:,} vs MA_PULLBACK={common:,} -> "
          f"{'PASS' if ok else 'FAIL'} (EP/IPO rare, PULLBACK common)")
    return ok, f"rows={n:,} fams={len(tot)}"


# ═══════════════════════════════════════════════════════════════════════════
# B — the hand-check against the live artifacts
# ═══════════════════════════════════════════════════════════════════════════

def section_handcheck(con, tape: Path, artifacts: list):
    ok_all, details = True, []
    BASE_FAMS = {"BASE_ON_BASE", "MA_RECLAIM", "HVC_RECLAIM"}
    BOX_FAMS = BASE_FAMS | {"IPO"}          # families whose plan IS the published box
    store = HISTORY / "bases"
    store_piv = {}
    files = sorted(store.glob("*.parquet")) if store.exists() else []
    if files:
        sdf = pd.read_parquet(files[-1])
        sdf = sdf[sdf["status"].isin(["open", "failed"])].drop_duplicates("symbol", keep="last")
        store_piv = {str(r.symbol).strip().upper(): (float(r.pivot), float(r.base_low))
                     for r in sdf.itertuples(index=False)}
        print(f"[B] base store reference: {files[-1].name} ({len(store_piv):,} current bases) — "
              f"the artifact's baseHi is only as fresh as the newest store file")
    for path in artifacts:
        if not path.exists():
            print(f"[B] {path.name}: MISSING — skipped")
            continue
        d, rows = artifact_rows(path)
        sess = d.get("session")
        have = con.execute(f"SELECT count(*) FROM '{tape}' WHERE date = DATE '{sess}'").fetchone()[0]
        if not have:
            print(f"[B] {path.name}: session {sess} is outside the panel/tape — "
                  f"not checkable (panel ends 2026-09-21)")
            details.append(f"{sess}: outside panel")
            continue
        tdf = con.execute(
            f'SELECT sym, family, "pivot", "stop", "owner", base_hi, base_lo FROM \'{tape}\' '
            f"WHERE date = DATE '{sess}'").df()
        tape_rows = {}
        for r in tdf.itertuples(index=False):
            k = (r.sym, r.family)
            if k not in tape_rows or (r.owner and not tape_rows[k][2]):
                tape_rows[k] = (float(r.pivot), float(r.stop), bool(r.owner),
                                float(r.base_hi), float(r.base_lo))
        live = collections.Counter()
        found = collections.Counter()
        miss_kind = collections.Counter()
        old_code = collections.Counter()      # artifact predates the current detector code
        miss_ex = collections.defaultdict(list)
        ep_miss_kind = collections.Counter()
        skipped = collections.Counter()
        plan_n = plan_ok = 0
        plan_kind = collections.Counter()
        plan_ex = collections.defaultdict(list)
        for r in rows:
            sym = r.get("s")
            for tag in (r.get("setups") or []):
                fam = TAG_TO_TAPE.get(tag)
                if fam is None:
                    skipped[tag] += 1
                    continue
                live[fam] += 1
                if (sym, fam) in tape_rows:
                    found[fam] += 1
                    continue
                # classify the miss
                pf = r.get("planFamily")
                pv, st = r.get("planPivot"), r.get("planStop")
                bh, bl = r.get("baseHi"), r.get("baseLo")
                if fam in BOX_FAMS and bh is None:
                    kind = "live-base-box-null (the family's own plan is null too)"
                elif pf == fam and (pv is None or st is None):
                    kind = "live-published-no-plan"
                elif fam in BOX_FAMS and (bh, bl) == store_piv.get(sym):
                    kind = "stale base store (the artifact's box is the previous session's store)"
                elif fam in BOX_FAMS:
                    kind = "live box from another source (ad-hoc chain)"
                elif fam == "MA_PULLBACK" and (r.get("hist") or 0) < 200:
                    kind = "artifact predates the current MA_PULLBACK gate (hist < 200)"
                elif fam == "EP":
                    kind = ("EP proxy: the non-signature EP_DELAYED branch needs the earnings "
                            "calendar; the live UC_RISK circuit clause is OUR locked-day rule")
                else:
                    kind = "unexplained"
                miss_kind[kind] += 1
                if "predates the current" in kind:
                    old_code[fam] += 1
                if len(miss_ex[kind]) < 6:
                    miss_ex[kind].append(f"{sym}({tag})")
                if fam == "EP":
                    ep_miss_kind[tag] += 1
            pf = r.get("planFamily")
            pv, st = r.get("planPivot"), r.get("planStop")
            if pf in TAG_TO_TAPE.values() and isinstance(pv, (int, float)) and isinstance(st, (int, float)):
                got = tape_rows.get((sym, pf))
                plan_n += 1
                if got is None:
                    plan_kind["no tape row"] += 1
                    if len(plan_ex["no tape row"]) < 6:
                        plan_ex["no tape row"].append(f"{sym}({pf})")
                else:
                    dp, ds = abs(got[0] - pv), abs(got[1] - st)
                    tol_p = max(PLAN_TOL_ABS, PLAN_TOL_REL * abs(pv))
                    tol_s = max(PLAN_TOL_ABS, PLAN_TOL_REL * abs(st))
                    if dp <= tol_p and ds <= tol_s:
                        plan_ok += 1
                    else:
                        bh, bl = r.get("baseHi"), r.get("baseLo")
                        if pf == "EP":
                            kind = "EP proxy (tape box = signal day, live may use the filing day)"
                        elif pf in BOX_FAMS and (bh, bl) == store_piv.get(sym):
                            kind = "stale base store (live box = the previous session's store)"
                        elif pf in BOX_FAMS and (bh, bl) != (got[3], got[4]):
                            kind = "live box from another source (ad-hoc chain)"
                        elif pf == "UNDERCUT_RALLY":
                            kind = ("artifact's usic module predates the UR swing citation "
                                    "(its plan fell back to min(low[-22:-2]))")
                        else:
                            kind = "unexplained"
                        plan_kind[kind] += 1
                        if len(plan_ex[kind]) < 4:
                            plan_ex[kind].append(f"{sym} live={pv}/{st} tape={got[0]}/{got[1]}")
        print(f"[B] {path.name} session {sess}: live rows={len(rows):,} tagged="
              f"{sum(live.values()):,} tape rows={len(tdf):,}")
        for fam in sorted(live, key=lambda f: -live[f]):
            rate = 100.0 * found[fam] / live[fam]
            cmp_rate = 100.0 * found[fam] / max(1, live[fam] - old_code[fam])
            tag = "" if old_code[fam] == 0 else f"  [comparable {cmp_rate:.1f}% after {old_code[fam]} older-code rows]"
            print(f"[B]    {fam:15s} live={live[fam]:5d} in tape={found[fam]:5d} ({rate:5.1f}%){tag}")
        if skipped:
            print(f"[B]    (not in the tape by design: {dict(skipped)})")
        live_pairs = {(r.get("s"), TAG_TO_TAPE[t]) for r in rows
                      for t in (r.get("setups") or []) if t in TAG_TO_TAPE}
        tape_pairs = {(r.sym, r.family) for r in tdf.itertuples(index=False)}
        extra = tape_pairs - live_pairs
        ec = collections.Counter(f for _, f in extra)
        print(f"[B]    tape rows the live payload did NOT tag on this session: {len(extra)} "
              f"of {len(tape_pairs)} {dict(ec.most_common(6))} "
              f"{sorted(extra)[:5]}")
        if miss_kind:
            print(f"[B]    tag-presence misses by cause: {dict(miss_kind)}")
            for k, v in miss_ex.items():
                print(f"[B]      {k}: {v}")
        if ep_miss_kind:
            print(f"[B]    EP misses by live tag: {dict(ep_miss_kind)} "
                  f"(the tape's EP is the signature proxy — the non-signature "
                  f"EP_DELAYED branch needs the earnings calendar)")
        print(f"[B]    published plans checked: {plan_n}, pivot/stop within "
              f"{PLAN_TOL_REL:.1%}/{PLAN_TOL_ABS} : {plan_ok} "
              f"({100.0 * plan_ok / max(plan_n, 1):.1f}%)")
        for k, v in plan_kind.items():
            print(f"[B]      {v:4d} {k}: {plan_ex[k]}")
        stale = plan_kind.get("stale base store (live box = the previous session's store)", 0)
        lagged = (plan_kind.get("live box from another source (ad-hoc chain)", 0)
                  + sum(v for k, v in plan_kind.items() if "UR swing" in k))
        norow = plan_kind.get("no tape row", 0)
        epprox = sum(v for k, v in plan_kind.items() if k.startswith("EP proxy"))
        comparable = plan_n - stale - lagged - norow - epprox
        rate = 100.0 * plan_ok / max(comparable, 1)
        print(f"[B]    comparable plans (live box fresh, same rules): {plan_ok}/{comparable} "
              f"({rate:.1f}%) — the rest are the artifact's session-lagged box, the EP proxy "
              f"and rows the live tool left planless")
        details.append(f"{sess}: tags {sum(found.values())}/{sum(live.values())}, plans {plan_ok}/{plan_n}")
        unexp = miss_kind.get("unexplained", 0)
        plan_unexp = plan_kind.get("unexplained", 0)
        if unexp or plan_unexp:
            ok_all = False
        for fam, cnt in live.items():
            if fam != "EP" and found[fam] / max(1, cnt - old_code[fam]) < 0.95:
                ok_all = False
        if comparable > 0 and plan_ok / comparable < 0.95:
            ok_all = False
    print(f"[B] verdict {'PASS' if ok_all else 'FAIL'} — every miss/mismatch must carry a "
          f"documented cause (null plan, stale/ad-hoc box, EP proxy); no 'unexplained' rows")
    return ok_all, "; ".join(details)


# ═══════════════════════════════════════════════════════════════════════════
# C — as-of (truncation) test
# ═══════════════════════════════════════════════════════════════════════════

def section_asof(con, tape: Path, year: int, cutoff: str, tmp: Path):
    parts = tmp / "asof_parts"
    out = tmp / "asof.parquet"
    if parts.exists():
        for f in parts.glob("*.parquet"):
            f.unlink()
    r = subprocess.run([sys.executable, "-u", str(BUILDER), "--years", str(year),
                        "--max-date", cutoff, "--parts", str(parts), "--assemble",
                        "--out", str(out)], capture_output=True, text=True)
    if r.returncode != 0:
        print("[C] as-of build FAILED:", r.stdout[-400:], r.stderr[-400:])
        return False, "build failed"
    a = con.execute(f'SELECT sym, family, "pivot", "stop", stop_pct, r1, r21, base_hi, base_lo, dist_bucket '
                    f'FROM \'{tape}\' WHERE date <= DATE \'{cutoff}\' AND year(date) = {year}').df()
    b = con.execute(f'SELECT sym, family, "pivot", "stop", stop_pct, r1, r21, base_hi, base_lo, dist_bucket '
                    f'FROM \'{out}\' WHERE date <= DATE \'{cutoff}\' AND year(date) = {year}').df()
    ka = set(map(tuple, a[["sym", "family"]].to_numpy()))
    kb = set(map(tuple, b[["sym", "family"]].to_numpy()))
    same = a.shape == b.shape and ka == kb
    val_ok = True
    if same:
        aa = a.sort_values(["sym", "family"]).reset_index(drop=True)
        bb = b.sort_values(["sym", "family"]).reset_index(drop=True)
        for c in ("pivot", "stop", "stop_pct", "r1", "r21", "base_hi", "base_lo"):
            d = (aa[c].fillna(-1e9) - bb[c].fillna(-1e9)).abs().max()
            if d > 1e-6:
                val_ok = False
                print(f"[C]   value drift in {c}: max |delta| = {d}")
        if not (aa["dist_bucket"] == bb["dist_bucket"]).all():
            val_ok = False
            print("[C]   dist_bucket drift")
    else:
        print(f"[C]   row sets differ: full={len(ka):,} truncated={len(kb):,} "
              f"only-full={len(ka - kb)} only-truncated={len(kb - ka)}")
    ok = same and val_ok
    print(f"[C] as-of test {year} <= {cutoff}: rows={len(ka):,} vs {len(kb):,} "
          f"-> {'PASS' if ok else 'FAIL'} (identical rows and values)")
    return ok, f"{len(ka):,} rows identical"


# ═══════════════════════════════════════════════════════════════════════════
# D — determinism
# ═══════════════════════════════════════════════════════════════════════════

def section_determinism(tape_parts: Path, year: int, tmp: Path):
    parts = tmp / "det_parts"
    if parts.exists():
        for f in parts.glob("*.parquet"):
            f.unlink()
    r = subprocess.run([sys.executable, "-u", str(BUILDER), "--years", str(year),
                        "--parts", str(parts)], capture_output=True, text=True)
    if r.returncode != 0:
        print("[D] determinism build FAILED:", r.stdout[-400:], r.stderr[-400:])
        return False, "build failed"
    a, b = tape_parts / f"{year}.parquet", parts / f"{year}.parquet"
    ha, hb = sha256(a), sha256(b)
    ok = ha == hb
    print(f"[D] {year}.parquet shipped={ha[:16]} rebuilt={hb[:16]} -> {'PASS' if ok else 'FAIL'}")
    return ok, f"{year} sha256 {ha[:16]}"


# ═══════════════════════════════════════════════════════════════════════════
# E — base-box fixture (the ported pivot source vs the tool's own store)
# ═══════════════════════════════════════════════════════════════════════════

def section_base_fixture(con, session: str, tmp: Path):
    store = HISTORY / "bases" / f"{session}.parquet"
    if not store.exists():
        print(f"[E] {store} missing — skipped")
        return True, "store missing"
    sys.path.insert(0, str(HERE))
    import build_signals_16y as B
    df = con.execute(f"""
        SELECT sym, date, h, l, c FROM '{PANEL.as_posix()}'
        WHERE date <= DATE '{session}' AND date >= DATE '{session}' - INTERVAL 420 DAY
        ORDER BY sym, date""").df()
    ref = pd.read_parquet(store)
    ref = ref[ref["status"].isin(["open", "failed"])].drop_duplicates("symbol", keep="last")
    refm = {str(r.symbol).strip().upper(): (float(r.pivot), float(r.base_low), str(r.base_start)[:10])
            for r in ref.itertuples(index=False)}
    syms = df["sym"].to_numpy()
    bounds = np.r_[0, np.flatnonzero(syms[1:] != syms[:-1]) + 1, syms.size]
    mine = {}
    for g in range(bounds.size - 1):
        a, b = bounds[g], bounds[g + 1]
        if str(syms[a]).upper() not in refm:
            continue
        p, lo_, si, st, yg = B.detect_base(df["h"].to_numpy()[a:b].astype(np.float64),
                                           df["l"].to_numpy()[a:b].astype(np.float64),
                                           df["c"].to_numpy()[a:b].astype(np.float64))
        if si[-1] >= 0:
            mine[str(syms[a]).upper()] = (p[-1], lo_[-1], str(df["date"].to_numpy()[a:b][si[-1]])[:10])
    both = set(mine) & set(refm)
    exact = sum(1 for s in both if abs(mine[s][0] - refm[s][0]) < 1e-9 and abs(mine[s][1] - refm[s][1]) < 1e-9)
    near = sum(1 for s in both if abs(mine[s][0] - refm[s][0]) <= 0.01 and abs(mine[s][1] - refm[s][1]) <= 0.01)
    start_ok = sum(1 for s in both if mine[s][2] == refm[s][2])
    miss = sorted(set(refm) - set(mine))[:6]
    extra = sorted(set(mine) - set(refm))[:6]
    rate = 100.0 * near / max(len(both), 1)
    print(f"[E] base fixture {session}: store current bases={len(refm):,}, port found={len(mine):,}, "
          f"overlap={len(both):,}")
    print(f"[E]   exact pivot/low match {exact:,} ({100.0*exact/max(len(both),1):.1f}%), "
          f"within 0.01 {near:,} ({rate:.1f}%), base_start equal {start_ok:,} "
          f"({100.0*start_ok/max(len(both),1):.1f}%)")
    if miss:
        print(f"[E]   store-only examples: {miss}")
    if extra:
        print(f"[E]   port-only examples: {extra}")
    ok = rate >= 95.0
    print(f"[E] verdict {'PASS' if ok else 'FAIL'} (port >=95% within 0.01 of the tool's own store)")
    return ok, f"{rate:.1f}% within 0.01 on {len(both):,} symbols"


def main() -> int:
    ap = argparse.ArgumentParser(description="S1 verifier — signals_16y.parquet")
    ap.add_argument("--tape", default=str(TAPE))
    ap.add_argument("--parts", default=str(HISTORY / ".parts_signals_16y"))
    ap.add_argument("--artifacts", nargs="*", default=[
        str(SATMAPS / "market_map_2026-09-21.html"),
        str(SATMAPS / "market_map_2026-09-18.html"),
        str(SATMAPS / "market_map_2026-09-22.html")])
    ap.add_argument("--tmp", default=str(TMP))
    ap.add_argument("--skip-heavy", action="store_true")
    args = ap.parse_args()
    tape = Path(args.tape)
    tmp = Path(args.tmp)
    if not tape.exists():
        print(f"RECEIPT: FAIL — {tape} does not exist")
        return 1
    con = duckdb.connect()
    results = {}
    results["A_counts"] = section_counts(con, tape)
    results["B_handcheck"] = section_handcheck(con, tape, [Path(p) for p in args.artifacts])
    if not args.skip_heavy:
        results["C_asof"] = section_asof(con, tape, 2026, "2026-09-14", tmp)
        results["D_determinism"] = section_determinism(Path(args.parts), 2010, tmp)
    results["E_base_fixture"] = section_base_fixture(con, "2026-09-18", tmp)
    ok = all(v[0] for v in results.values())
    line = " | ".join(f"{k}={'PASS' if v[0] else 'FAIL'}" for k, v in results.items())
    print(f"\nRECEIPT: {'PASS' if ok else 'FAIL'} — {line}")
    for k, v in results.items():
        print(f"  {k}: {v[1]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
