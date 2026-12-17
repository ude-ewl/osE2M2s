"""Supplementary Figure 4: monthly plug-in probabilities of the seasonal-availability case"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

DATA = Path(__file__).with_name("SourceData_SuppFig04_monthly_plug_in_profiles.xlsx")

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4

profiles = pd.read_excel(DATA, sheet_name="a-l_profiles", index_col=[0, 1])
means = pd.read_excel(DATA, sheet_name="a-l_monthly_mean", index_col="month")["mean_percent"]

fig, axes = plt.subplots(3, 4, figsize=(180 * MM, 120 * MM), sharex=True, sharey=True)
fig.subplots_adjust(left=0.07, right=0.98, top=0.954, bottom=0.126, wspace=0.12, hspace=0.243)
for ax, letter, (month, mean) in zip(axes.flat, "abcdefghijkl", means.items()):
    ax.plot(profiles.loc[month, "weekday"], "-o", color="#5B84B1", linewidth=1, markersize=2, label="Weekday")
    ax.plot(profiles.loc[month, "weekend"], "--x", color="#E18B6B", linewidth=1, markersize=2.5, label="Weekend")
    ax.set(xlim=(-0.5, 23.5), ylim=(0, 52), xticks=range(0, 24, 3), yticks=range(0, 51, 10))
    ax.set_title(f"{month} (Ø {mean:.0f}%)", fontsize=7, pad=3)
    ax.text(-0.08, 1, letter, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom")
for ax in axes[-1]:
    ax.set_xlabel("Hour of the day")
for ax in axes[:, 0]:
    ax.set_ylabel("Plug-in probability (%)")

fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.502, 0.005), ncol=2,
           frameon=False, fontsize=6.5)
plt.show()
