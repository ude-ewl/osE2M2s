"""Supplementary Figure 3: validation of the Markov-chain availability model"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

DATA = Path(__file__).with_name("SourceData_SuppFig03_MCMC_validation.xlsx")

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4

fig, axes = plt.subplots(1, 2, figsize=(180 * MM, 70 * MM))
fig.subplots_adjust(left=0.08, right=0.98, top=0.91, bottom=0.27, wspace=0.2)
for ax, sheet, title in zip(axes, ("a_weekday", "b_weekend"), ("Weekday", "Weekend")):
    data = pd.read_excel(DATA, sheet_name=sheet, index_col="hour")
    ax.plot(data["empirical"], "-o", color="#5B84B1", linewidth=1, markersize=2.5,
            label="Empirical profile (survey, n = 260)")
    ax.plot(data["simulated"], "--x", color="#E18B6B", linewidth=1, markersize=3,
            label="Simulated profile (Markov chain, 101.3 million EVs)")
    ax.set(xlim=(-0.5, 23.5), ylim=(0, 29.2), xticks=range(24), xlabel="Hour of the day",
           ylabel="Plug-in probability (%)")
    ax.set_title(title, fontsize=7, pad=4)
    ax.text(-0.067, 1, sheet[0], transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")

fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.508, 0.06), ncol=2,
           frameon=False, fontsize=6.5)
plt.show()
