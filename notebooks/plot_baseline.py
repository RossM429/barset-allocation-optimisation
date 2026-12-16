"""Session 3 baseline: today's reactive way vs never using overtime, on the same days.
Run from the repo root:  python notebooks/plot_baseline.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib.pyplot as plt
import pandas as pd

from barset_opt.config import Params
from barset_opt.data_gen import make_replications
from barset_opt.simulate import run_many, summarise

p = Params()
reps = make_replications(p, "2026-01-05", 84, 100)
results = {name: run_many(p, reps, name) for name in ("no_overtime", "reactive")}
labels = {"no_overtime": "No overtime", "reactive": "Reactive (today)"}
colours = {"no_overtime": "#C44E52", "reactive": "#4C78A8"}

table = pd.DataFrame({labels[k]: summarise(v) for k, v in results.items()}).T
print(table.round(2).to_string())

fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.5), gridspec_kw={"width_ratios": [2, 1]})
for name, r in results.items():
    daily = r.groupby(r.groupby("rep").cumcount())["spares_end"].mean()
    a.plot(daily.index + 1, daily.values, color=colours[name], linewidth=2, label=labels[name])
a.axhline(p.buffer_target, color="grey", linestyle=":", linewidth=1)
a.set_xlabel("Day")
a.set_ylabel("Average spare bars at end of day")
a.set_ylim(min(0, a.get_ylim()[0]), a.get_ylim()[1])
a.legend(frameon=False)
a.axhline(0, color="black", linewidth=0.8)
a.set_title("Spares sit well below the 4-bar target either way", loc="left")

x = range(len(table))
b.bar(x, table["late_flights_per_week"], color=[colours[k] for k in results])
for i, (late, ot) in enumerate(zip(table["late_flights_per_week"], table["overtime_hours_per_week"])):
    b.text(i, late + 0.08, f"{late:.2f} late\n{ot:.0f} h overtime", ha="center", va="bottom", fontsize=9)
b.set_xticks(list(x), table.index)
b.set_ylabel("Late flights per week")
b.set_ylim(0, table["late_flights_per_week"].max() * 1.4)
b.set_title("Overtime buys on-time flights", loc="left")
for ax in (a, b):
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
out = ROOT / "figures" / "03_baseline.png"
fig.savefig(out, dpi=150)
print(f"Saved {out}")
