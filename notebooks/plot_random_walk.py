"""Opening chart: paste into notebooks/01_random_walk.ipynb, or run as a script
from the repo root:  python notebooks/plot_random_walk.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib.pyplot as plt
import numpy as np

from barset_opt.config import Params
from barset_opt.random_walk import buffer_paths, expected_daily_loss, first_day_below_zero

p = Params()
paths = buffer_paths(p, n_paths=50, n_days=28)
many = buffer_paths(p, n_paths=5000, n_days=60)
first = first_day_below_zero(many)

print(f"Daily capacity {p.daily_capacity:.0f} bars vs demand {p.flights_per_day}: slack = {p.slack:.0f}")
print(f"Expected bars lost per day to absence: {expected_daily_loss(p):.2f}")
print(f"Median days until spares run out: {np.nanmedian(first):.0f}")

fig, ax = plt.subplots(figsize=(9, 4.5))
days = np.arange(paths.shape[1])
ax.step(days, paths.T, where="post", color="#4C78A8", alpha=0.25, linewidth=1)
ax.step(days, np.median(paths, axis=0), where="post", color="#1F3B5C", linewidth=2.5, label="Median path")
ax.axhline(0, color="#C44E52", linewidth=1.5, linestyle="--", label="No spares left")
ax.axhline(p.buffer_target, color="grey", linewidth=1, linestyle=":", label="Target: 4 spares")
ax.set_xlabel("Day")
ax.set_ylabel("Spare bars at 06:00 (below 0 = bars short)")
ax.set_title("With zero slack and no overtime, the 4-bar buffer only drains", loc="left")
ax.legend(frameon=False, loc="lower left")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
out = ROOT / "figures" / "01_buffer_random_walk.png"
fig.savefig(out, dpi=150)
print(f"Saved {out}")
