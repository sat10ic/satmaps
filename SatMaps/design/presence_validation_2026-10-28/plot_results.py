"""Static research figure generated from the saved summary, without recomputing policy."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
s = json.loads((HERE / "SUMMARY.json").read_text())
names = ["pre_results_presence", "general_presence_top20", "post_results_presence", "volume_top20", "liquid_universe"]
labels = ["Before results + presence", "Top 20 presence / day", "After results + presence", "Volume-only top 20", "Eligible market baseline"]
values = [s["cohorts"][n]["horizons"]["5"] for n in names]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
fig, (a, b) = plt.subplots(1, 2, figsize=(13.5, 5.7), gridspec_kw={"width_ratios": [1.1, 1]})
fig.suptitle("Presence signals did not produce positive next-open returns", fontsize=17, fontweight="bold", x=.05, ha="left")
fig.text(.05, .89, "NSE local data · July–October 2026 · five-session hold · assumed 0.30 percentage-point round-trip friction", fontsize=10, color="#4b5563")
y = np.arange(len(values))
bars = a.barh(y, [v["mean_net_pct"] for v in values], color=["#2563eb"] * 3 + ["#9ca3af"] * 2, height=.58)
a.set_yticks(y, labels)
a.invert_yaxis()
a.axvline(0, color="#111827", linewidth=1)
a.set_xlim(-4.8, .25)
a.set_xlabel("Mean five-session net return per observation (%)")
a.set_title("Full-period observations", loc="left", fontsize=12)
for bar, v in zip(bars, values):
    a.text(v["mean_net_pct"] - .06, bar.get_y() + bar.get_height() / 2,
           f"{v['mean_net_pct']:.2f}%  (n={v['trades']:,})", va="center", ha="right", fontsize=10)
a.grid(axis="x", alpha=.15)
a.set_axisbelow(True)
months = ["2026-07", "2026-08", "2026-09", "2026-10"]
x = np.arange(4)
for offset, name, label, color in [(-.18, names[0], "Before results + presence", "#2563eb"),
                                    (.18, names[1], "Top 20 presence / day", "#0891b2")]:
    cells = s["cohorts"][name]["horizons"]["5"]["monthly"]
    v = [cells[m].get("mean_net_pct", float("nan")) for m in months]
    b.bar(x + offset, v, width=.32, label=label, color=color)
b.axhline(0, color="#111827", linewidth=1)
b.set_xticks(x, ["Jul", "Aug", "Sep", "Oct*"])
b.set_ylim(-11, 1.7)
b.set_ylabel("Mean five-session net return (%)")
b.set_title("Monthly results", loc="left", fontsize=12)
b.text(2 - .18, .45, "No pre-results\nsignals", ha="center", fontsize=9, color="#4b5563")
b.grid(axis="y", alpha=.15)
b.set_axisbelow(True)
b.legend(loc="lower left", fontsize=9, frameon=False)
fig.text(.05, .035, "*Five-session signals mature only through 19 October; exits through 27 October. Retrospective signal observations, not portfolio returns.\nDaily OHLCV test: no intraday VWAP/conditional-entry or LLM performance claim.", fontsize=9, color="#4b5563")
fig.subplots_adjust(left=.235, right=.98, top=.79, bottom=.22, wspace=.62)
fig.savefig(HERE / "RESULTS.png", dpi=160, facecolor="white")
print(HERE / "RESULTS.png")
