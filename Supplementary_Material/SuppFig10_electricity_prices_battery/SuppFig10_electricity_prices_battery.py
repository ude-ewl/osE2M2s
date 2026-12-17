"""Supplementary Figure 10: electricity prices with 70 GW and 120 GW of battery storage (slow, large data set)"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D

DATA = Path(__file__).with_name("SourceData_SuppFig10_electricity_prices_battery.xlsx")
YEARS = [2030, 2035, 2040, 2045, 2050]
SCENARIOS = {
    "full_avail_ref_100": ("Full Availability (Ø 100%)", "#5B84B1"),
    "avg_avail_57": ("Average Availability (Ø 57%)", "#E18B6B"),
    "low_avail_16": ("Low Availability (Ø 16%)", "#78B43D"),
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
    violin = ax.violinplot(prices, positions=[x], widths=0.78, showextrema=False, points=300, bw_method=0.35)
    violin["bodies"][0].set(facecolor=color, edgecolor=color, linewidth=0.35, alpha=1, zorder=0.5)
    thin = dict(color="black", linewidth=0.5)
    box = ax.boxplot(prices, positions=[x], widths=0.6, patch_artist=True, showmeans=True, showfliers=False,
                     boxprops=dict(facecolor=(*to_rgb(color), 0.35), linewidth=0.5), whiskerprops=thin, capprops=thin,
                     medianprops=dict(color="black", linewidth=0.8),
                     meanprops=dict(marker="x", markersize=3, markeredgecolor="black", markeredgewidth=0.6))
    low, high = (whisker.get_ydata()[1] for whisker in box["whiskers"])
    lower, upper = sorted((prices.mean(), np.median(prices)))
    points = ax.get_window_extent().height * 72 / ax.figure.dpi / np.ptp(ax.get_ylim())   # points per €/MWh

    def label(y, value, offset, ha="center", va="baseline"):
        ax.annotate(f"{value:.2f}", (x, y), xytext=offset, textcoords="offset points", ha=ha, va=va,
                    fontsize=4.6, zorder=6)

    label(upper, upper, (0, 1), va="bottom")
    label(lower, lower, (0, -1), va="top")
    label(low, low, (0, min(-1.5, (lower - low) * points - 5.4)), va="top")   # below the label of the mean or median
    label(high, high, (0, max(1.5, (upper - high) * points + 5.4)), va="bottom")


sheets = pd.read_excel(DATA, sheet_name=None, index_col=[0, 1, 2])
y_min = min(data.min().min() for data in sheets.values())
y_max = max(data.max().max() for data in sheets.values())
fig, axes = plt.subplots(2, 1, figsize=(180 * MM, 160 * MM))
fig.subplots_adjust(left=0.07, right=0.985, top=0.955, bottom=0.08, hspace=0.2)
for ax, (sheet, data) in zip(axes, sheets.items()):
    ax.set(xlim=(-0.45, 15.25), ylim=(y_min - 0.01 * (y_max - y_min), max(300, y_max) + 5),
           ylabel="Electricity price (€ MWh$^{-1}$)")
    data = data.sort_index()
    for i, year in enumerate(YEARS):
        for j, (scenario, (_, color)) in enumerate(SCENARIOS.items()):
            draw_violin(ax, 3.3 * i + 0.8 * j, data.loc[(scenario, year)].to_numpy().ravel(), color)
    ax.set_xticks([3.3 * i + 0.8 for i in range(5)], YEARS, fontsize=7.5, fontweight="bold")
    ax.tick_params(axis="x", length=0)
    ax.spines[:].set_linewidth(0.8)
    ax.set_title(f"Battery storage capacity in 2030: +{sheet[5:]} GW", fontsize=7, pad=4)
    ax.text(-0.06, 1.01, sheet[0], transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")

handles = [Line2D([], [], marker="s", linestyle="", markersize=6, markerfacecolor=color, markeredgecolor="black",
                  markeredgewidth=0.5, label=label) for label, color in SCENARIOS.values()]
handles += [Line2D([], [], color="black", linewidth=0.8, label="Median"),
            Line2D([], [], marker="x", linestyle="", color="black", markersize=3.5, markeredgewidth=0.6, label="Mean")]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.51, 0.052), ncol=6, frameon=False, fontsize=6.5,
           handletextpad=0.4, columnspacing=1, handlelength=1.4)
plt.show()
