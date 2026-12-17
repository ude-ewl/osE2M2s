"""Supplementary Figure 1: battery capacity, willingness to share and compensation expectations (survey, n = 260)"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA = Path(__file__).with_name("SourceData_SuppFig01_survey_responses.xlsx")
PANELS = {
    "a_battery_capacity": ("Battery capacity (kWh)", "#5B84B1"),
    "b_battery_sharing": ("Battery sharing (%)", "#3B5B7F"),
    "c_price_premium": ("Price premium (%)", "#E18B6B"),
}

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4

fig, axes = plt.subplots(1, 3, figsize=(166 * MM, 61 * MM))
fig.subplots_adjust(left=0.075, right=0.985, top=0.9, bottom=0.05, wspace=0.305)
for ax, (sheet, (label, color)) in zip(axes, PANELS.items()):
    values = pd.read_excel(DATA, sheet_name=sheet).iloc[:, 0]
    thin = dict(linewidth=0.5)
    box = ax.boxplot(values, widths=0.4, patch_artist=True, boxprops=dict(facecolor=color, linewidth=0.5),
                     medianprops=dict(color="black", linewidth=1), whiskerprops=thin, capprops=thin,
                     flierprops=dict(marker="o", markerfacecolor="white", markeredgecolor="0.5", markersize=2.5,
                                     markeredgewidth=0.5))
    q1, median, q3 = np.percentile(values, [25, 50, 75])
    low, high = (whisker.get_ydata()[1] for whisker in box["whiskers"])
    for x, value, ha in ((0.78, median, "right"), (1.22, q1, "left"), (1.22, q3, "left"),
                         (0.88, low, "right"), (0.88, high, "right")):
        if value > 0:
            ax.text(x, value, f"{round(value, 1):g}", va="center", ha=ha, fontsize=6)
    ax.set(xlim=(0.45, 1.55), xticks=[], ylabel=label)
    ax.text(-0.143, 1, sheet[0], transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")
plt.show()
