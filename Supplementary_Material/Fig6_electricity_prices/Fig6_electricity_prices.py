"""Figure 6: distribution of wholesale electricity prices across cases and years (slow, large data set)"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D

DATA = Path(__file__).with_name("SourceData_Fig6_electricity_prices.xlsx")
YEARS = [2030, 2035, 2040, 2045, 2050]
SCENARIOS = {
    "full_avail_ref_100": ("Full Availability (Ø 100%)", "#5B84B1"),
    "avg_avail_57": ("Average Availability (Ø 57%)", "#E18B6B"),
    "low_avail_16": ("Low Availability (Ø 16%)", "#78B43D"),
    "season_avail_24": ("Seasonal Availability (Ø 24%)", "#9C83B5"),
}

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4


def draw_violin(ax, x, prices, color):
    """Violin and box (whiskers 1.5 x IQR) with the values of median, mean and whiskers"""
    violin = ax.violinplot(prices, positions=[x], widths=0.95, showextrema=False, points=300, bw_method=0.35)
    violin["bodies"][0].set(facecolor=color, edgecolor=color, linewidth=0.35, alpha=1, zorder=0.5)
    thin = dict(color="black", linewidth=0.5)
    box = ax.boxplot(prices, positions=[x], widths=0.8, patch_artist=True, showmeans=True, showfliers=False,
                     boxprops=dict(facecolor=(*to_rgb(color), 0.35), linewidth=0.5), whiskerprops=thin, capprops=thin,
                     medianprops=dict(color="black", linewidth=0.8),
                     meanprops=dict(marker="x", markersize=3, markeredgecolor="black", markeredgewidth=0.6))
    low, high = (whisker.get_ydata()[1] for whisker in box["whiskers"])
    lower, upper = sorted((prices.mean(), np.median(prices)))
    q1, q3 = np.percentile(prices, [25, 75])

    def label(y, value, offset, ha="center", va="baseline"):
        ax.annotate(f"{value:.2f}", (x, y), xytext=offset, textcoords="offset points", ha=ha, va=va,
                    fontsize=4.6, zorder=6)

    label(q3, upper, (0.6, 0.8), ha="left")
    label(q1, lower, (-1.8 if prices.mean() < q1 + 2 else -0.6, -4.1), ha="right")
    label(low, low, (0, -1.5), va="top")
    label(high, high, (0, 1.5), va="bottom")


data = pd.read_excel(DATA, index_col=[0, 1, 2]).sort_index()
y_min, y_max = data.min().min(), data.max().max()
fig, ax = plt.subplots(figsize=(180 * MM, 78 * MM))
fig.subplots_adjust(left=0.07, right=0.985, top=0.98, bottom=0.155)
ax.set(xlim=(-0.68, 21.68), ylim=(y_min - 0.01 * (y_max - y_min), max(300, y_max) + 5),
       ylabel="Electricity price (€ MWh$^{-1}$)")
for i, year in enumerate(YEARS):
    for j, (scenario, (_, color)) in enumerate(SCENARIOS.items()):
        draw_violin(ax, 4.5 * i + j, data.loc[(scenario, year)].to_numpy().ravel(), color)
ax.set_xticks([4.5 * i + 1.5 for i in range(5)], YEARS, fontsize=7.5, fontweight="bold")
ax.tick_params(axis="x", length=0)
ax.spines[:].set_linewidth(0.8)

handles = [Line2D([], [], marker="s", linestyle="", markersize=6, markerfacecolor=color, markeredgecolor="black",
                  markeredgewidth=0.5, label=label) for label, color in SCENARIOS.values()]
handles += [Line2D([], [], color="black", linewidth=0.8, label="Median"),
            Line2D([], [], marker="x", linestyle="", color="black", markersize=3.5, markeredgewidth=0.6, label="Mean")]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.51, 0.1), ncol=6, frameon=False, fontsize=6.5,
           handletextpad=0.4, columnspacing=1, handlelength=1.4)
plt.show()
