"""Figure 1: hourly plug-in probabilities of the EV availability cases"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

DATA = Path(__file__).with_name("SourceData_Fig1_plug_in_profiles.xlsx")
SCENARIOS = {   # column: label, colour, line style, marker
    "Full": ("Full availability (Ø 100%)", "#5B84B1", ":", "^"),
    "Average": ("Average availability (Ø 57%)", "#E18B6B", "-", "o"),
    "Low": ("Low availability (Ø 16%)", "#78B43D", "--", "x"),
    "Seasonal": ("Seasonal availability (Ø 24%)", "#9C83B5", "-.", "s"),
}

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4

fig, axes = plt.subplots(1, 2, figsize=(180 * MM, 75 * MM))
fig.subplots_adjust(left=0.08, right=0.98, top=0.91, bottom=0.3, wspace=0.2)
for ax, sheet, title in zip(axes, ("a_weekday", "b_weekend"), ("Weekday", "Weekend")):
    data = pd.read_excel(DATA, sheet_name=sheet, index_col="hour")
    for column, (label, color, line, marker) in SCENARIOS.items():
        ax.plot(data[column], color=color, linestyle=line, marker=marker, markersize=2.5, markevery=10, linewidth=1,
                clip_on=False, label=label)
    ax.fill_between(data.index, data["Seasonal_monthly_min"], data["Seasonal_monthly_max"], color="#E6E0EC",
                    linewidth=0, clip_on=False, label="Seasonal: range of the monthly profiles")
    ax.set(xlim=(-0.5, 23.5), ylim=(0, 105), xticks=range(24), yticks=range(0, 101, 20),
           xlabel="Hour of the day", ylabel="Plug-in probability (%)")
    ax.set_title(title, fontsize=7, pad=4)
    ax.text(-0.067, 1, sheet[0], transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")

fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.503, 0.065), ncol=3,
           frameon=False, fontsize=6.5)
plt.show()
