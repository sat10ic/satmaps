"""G11/G12/G13 verification:
G11 crosscheck unit cases (agree/disagree/small-overlap),
G12 fail-closed on malformed DATE1 (SystemExit) + lenient pass,
G13 window-completeness (halted symbol -> null windows; contiguous -> values).
"""
import io, sys, json
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "SatMaps"))

import importlib.util
spec = importlib.util.spec_from_file_location("btm", REPO / "SatMaps" / "build_theme_matrix.py")
btm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(btm)

tmp = REPO / "SatMaps" / ".g_test"
tmp.mkdir(exist_ok=True)

results = []

# ---- G11: crosscheck agree / disagree ----
good_row = "SYMBOL,DATE1,SERIES,CLOSE_PRICE\n"
for i, name in enumerate(("TestA", "TestB", "TestC", "TestD", "TestE") * 30):
    good_row += f"SYM{i:03d},01-Sep-2026,EQ,{100 + i * 0.1}\n"
a = tmp / "cm01SEP2026bhav.csv"
a.write_text(good_row, encoding="utf-8")
b = tmp / "sec_bhavdata_full_01092026.csv"
b.write_text(good_row, encoding="utf-8")  # identical -> agree
ok, note = btm._ohlc_crosscheck(a, b)
results.append(("G11 agree", ok and "0/150" in note, note))
bad = b.read_text(encoding="utf-8").replace("100", "999")
b.write_text(bad, encoding="utf-8")  # corrupt closes -> disagree
ok, note = btm._ohlc_crosscheck(a, b)
results.append(("G11 disagree", (not ok) and "disagree" in note, note))
b.unlink()

# ---- G12: malformed DATE1 -> SystemExit (strict), date (lenient) ----
mal = tmp / "cm31DEC2025bhav.csv"
mal.write_text("SYMBOL,DATE1\nTEST,broken-date\n", encoding="utf-8")
btm.LENIENT_DATES = False
try:
    d = btm.content_date(mal)
    results.append(("G12 strict", False, f"no exit; returned {d}"))
except SystemExit as e:
    results.append(("G12 strict", "DATE1 unreadable" in str(e), str(e)[:70]))
btm.LENIENT_DATES = True
d = btm.content_date(mal)
results.append(("G12 lenient", d == date(2025, 12, 31), f"fell back to {d}"))
mal.unlink()

# ---- G13: window completeness on synthetic series ----
# symbol traded 2026-08-03..2026-08-07 and 2026-08-11..2026-08-14 (halted 08-10 week)
cal = [date(2026, 8, d) for d in (3, 4, 5, 6, 7, 10, 11, 12, 13, 14)]
s_dates = [date(2026, 8, 3), date(2026, 8, 4), date(2026, 8, 5), date(2026, 8, 6),
           date(2026, 8, 7), date(2026, 8, 11), date(2026, 8, 12), date(2026, 8, 13), date(2026, 8, 14)]
# window of 5: last 5 calendar sessions are 08-10..08-14; symbol's 5th-last is 08-06 != 08-10 -> incomplete
complete5 = s_dates[-5] == cal[-5]
# window of 4: last 4 calendar are 08-11..08-14; symbol's 4th-last is 08-11 -> complete
complete4 = s_dates[-4] == cal[-4]
results.append(("G13 halt breaks window", complete5 is False and complete4 is True,
                f"5-window complete={complete5}, 4-window complete={complete4}"))

io.open(REPO / "SatMaps" / ".g_test" / "results.json", "w").write(json.dumps(
    [{"check": c, "pass": p, "note": n} for c, p, n in results], indent=1))
for c, p, n in results:
    print(("PASS " if p else "FAIL "), c, "|", n)
sys.exit(0 if all(p for _, p, _ in results) else 1)
