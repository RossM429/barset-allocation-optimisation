"""Week 2: does rebuilding the buffer with overtime pay off? Same 100 runs for every policy.
Run from the repo root:  python notebooks/plot_buffer_rule.py"""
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
names = {"no_overtime": "No overtime", "reactive": "Reactive", "buffer_rule": "Buffer rule"}
colours = ["#C44E52", "#4C78A8", "#59A14F"]
results = {k: run_many(p, reps, k) for k in names}
table = pd.DataFrame({names[k]: summarise(v) for k, v in results.items()}).T
print(table.round(2).to_string())

panels = [("days_with_no_spares_pct", "Days ending with no spares (%)", "{:.0f}%"),
          ("late_flights_per_week", "Late flights per week", "{:.2f}"),
          ("overtime_hours_per_week", "Overtime hours per week", "{:.0f} h"),
          ("callins_per_week", "Call-ins per week", "{:.2f}")]
fig, axes = plt.subplots(1, 4, figsize=(13, 4))
for ax, (col, title, fmt) in zip(axes, panels):
    vals = table[col]
    ax.bar(range(3), vals, color=colours)
    for i, v in enumerate(vals):
        ax.text(i, v, fmt.format(v), ha="center", va="bottom", fontsize=9)
    ax.set_xticks(range(3), table.index, rotation=20)
    ax.set_title(title, loc="left", fontsize=10)
    ax.set_ylim(0, vals.max() * 1.2 or 1)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_yticks([])
r, b = table.loc["Reactive"], table.loc["Buffer rule"]
fig.suptitle(f"Rebuilding spares cuts late flights from {r.late_flights_per_week:.1f} to "
             f"{b.late_flights_per_week:.2f} a week, for "
             f"{b.overtime_hours_per_week - r.overtime_hours_per_week:.1f} more hours of overtime",
             x=0.01, ha="left")
fig.tight_layout()
out = ROOT / "figures" / "04_buffer_rule.png"
fig.savefig(out, dpi=150)
print(f"Saved {out}")
