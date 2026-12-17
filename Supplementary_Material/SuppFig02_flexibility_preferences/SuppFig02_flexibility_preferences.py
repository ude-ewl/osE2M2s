"""Supplementary Figure 2: flexibility preferences of electric vehicle owners (kernel density estimates)"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

DATA = Path(__file__).with_name("SourceData_SuppFig02_flexibility_preferences.xlsx")
PANELS = {   # x label, line colour, fill colour
    "a_price_premium": ("Price premium (%)", "#E18B6B", "#F3D1C4"),
    "b_battery_sharing": ("Battery sharing (%)", "#5B84B1", "#BDCEE0"),
}

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4

fig, axes = plt.subplots(1, 2, figsize=(180 * MM, 60 * MM))
fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.17, wspace=0.25)
for ax, (sheet, (label, color, fill)) in zip(axes, PANELS.items()):
    density = pd.read_excel(DATA, sheet_name=sheet, index_col=0)["probability_density"]
    ax.fill_between(density.index, density, color=fill, linewidth=0)
    ax.plot(density, color=color, linewidth=1)
    ax.set(xlim=(density.index[0], density.index[-1]), ylim=(0, 0.0154), xlabel=label,
           ylabel="Probability density (%$^{-1}$)")
    ax.set_yticks([0, 0.004, 0.008, 0.012], ["0", "0.004", "0.008", "0.012"])
    ax.text(-0.069, 1, sheet[0], transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")
plt.show()
