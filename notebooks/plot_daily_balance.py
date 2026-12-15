"""Session 2 sanity chart: how many bars does each day gain or lose?
Run from the repo root:  python notebooks/plot_daily_balance.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from barset_opt.config import Params
from barset_opt.data_gen import make_replications, save_csvs

p = Params()
save_csvs(p, "2026-01-05", 84, out_dir=ROOT / "data")
reps = make_replications(p, "2026-01-05", 84, 100)
all_days = pd.concat(reps, ignore_index=True)
bal = all_days["daily_balance"]

print(f"Days simulated: {len(all_days):,}")
print(f"Mean daily balance: {bal.mean():+.2f} bars (capacity minus flights)")
print(f"Share of days losing at least 1 bar: {(bal <= -1).mean():.0%}")
print(f"Share of days gaining at least 1 bar: {(bal >= 1).mean():.0%}")

fig, ax = plt.subplots(figsize=(9, 4.5))
bins = np.arange(np.floor(bal.min()) - 0.5, np.ceil(bal.max()) + 1.5, 1)
counts, edges, patches = ax.hist(bal, bins=bins, color="#4C78A8", edgecolor="white")
for patch, left in zip(patches, edges[:-1]):
    if left + 0.5 < 0:
        patch.set_facecolor("#C44E52")
ax.axvline(bal.mean(), color="#1F3B5C", linewidth=2, label=f"Mean {bal.mean():+.1f} bars/day")
ax.set_xlabel("Bars packed minus bars flown that day")
ax.set_ylabel("Days (100 runs x 12 weeks)")
lose, gain = (bal <= -1).mean(), (bal >= 1).mean()
ax.set_title(f"{lose:.0%} of days lose bars, and only {gain:.0%} win any back", loc="left")
ax.legend(frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
out = ROOT / "figures" / "02_daily_balance.png"
fig.savefig(out, dpi=150)
print(f"Saved {out}")
