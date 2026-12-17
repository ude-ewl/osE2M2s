"""Figure 5: impact of vehicle availability on system costs and per-vehicle added value"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA = Path(__file__).with_name("SourceData_Fig5_system_costs.xlsx")
PANELS = {   # sheet: title, comparisons (label, colour)
    "a_low": ("Low availability (Ø 16%)", {
        "16_vs_100": (r"$\mathit{low}$ relative to $\mathit{full}$", "#5B84B1"),
        "16_vs_57": (r"$\mathit{low}$ relative to $\mathit{average}$", "#E18B6B"),
    }),
    "b_seasonal": ("Seasonal availability (Ø 24%)", {
        "24_vs_100": (r"$\mathit{seasonal}$ relative to $\mathit{full}$", "#8E5EA2"),
        "24_vs_57": (r"$\mathit{seasonal}$ relative to $\mathit{average}$", "#2A9D8F"),
    }),
}
FONT_SIZE = 5
OFFSETS = [(0, 3.5), (0, -3.5), (4, 0), (-4, 0), (3, 3), (3, -3), (-3, 3), (-3, -3), (0, 9), (0, -9), (5, 7), (5, -7),
           (-5, 7), (-5, -7), (0, 15), (0, -15)]   # possible label positions (pt)

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4


def label_points(ax, right, data, comparisons):
    """Write the value of every point at the nearest position without overlaps"""
    scale = 72 / ax.figure.dpi
    lines = [(axis, data[f"{name}_{key}"], color) for key, (_, color) in comparisons.items()
             for axis, name in ((ax, "value_per_ev"), (right, "syscost"))]
    taken = [(x - 5, x + 5, 0, y + 7) for x, y in ax.transData.transform([(year, 0) for year in data.index]) * scale]
    for axis, values, _ in lines:   # points and lines stay visible
        points = axis.transData.transform(list(values.items())) * scale
        taken += [(x - 2, x + 2, y - 2, y + 2) for x, y in points]
        for start, end in zip(points[:-1], points[1:]):
            taken += [(x - 0.8, x + 0.8, y - 0.8, y + 0.8) for x, y in np.linspace(start, end, 25)]

    for axis, values, color in lines:
        for year, value in values.items():
            x, y = axis.transData.transform((year, value)) * scale
            width, height = 0.56 * FONT_SIZE * len(f"{value:.1f}") + 0.8, 0.75 * FONT_SIZE + 0.8
            lower = any(a is axis and 0 < v[year] - value < 0.06 * axis.get_ylim()[1] for a, v, _ in lines)
            for dx, dy in OFFSETS:
                dy = -dy if lower else dy   # the lower one of two close values is written below
                left = x + dx - width * (1 - np.sign(dx)) / 2
                bottom = y + dy - height * (1 - np.sign(dy)) / 2
                box = (left, left + width, bottom, bottom + height)
                if not any(box[0] < t[1] and t[0] < box[1] and box[2] < t[3] and t[2] < box[3] for t in taken):
                    taken.append(box)
                    axis.annotate(f"{value:.1f}", (year, value), xytext=(dx, dy), textcoords="offset points",
                                  ha="left" if dx > 0 else "right" if dx < 0 else "center",
                                  va="bottom" if dy > 0 else "top" if dy < 0 else "center",
                                  fontsize=FONT_SIZE, color=color)
                    break


def draw_panel(ax, sheet, comparisons, y_max):
    """EV stock (bars), added value per EV (dashed, left axis) and additional system costs (solid, right axis)"""
    data = pd.read_excel(DATA, sheet_name=sheet, index_col="year")
    right = ax.twinx()
    stock = ax.bar(data.index, data["ev_stock_million"], width=2.6, color="#D9D9D9", label="EV stock")
    for year, value in data["ev_stock_million"].items():
        ax.annotate(f"{value:.0f}", (year, 0), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=FONT_SIZE)
    handles = []
    for key, (name, color) in comparisons.items():
        handles += ax.plot(data[f"value_per_ev_{key}"], "--o", color=color, linewidth=1.1, markersize=3,
                           label=f"Added value per EV: {name}")
        handles += right.plot(data[f"syscost_{key}"], "-s", color=color, linewidth=1.1, markersize=3,
                              label=f"Additional system costs: {name}")
    ax.set(xlim=(2027.5, 2052.5), ylim=(0, y_max), xticks=data.index, yticks=range(50, y_max, 50),
           ylabel="EV stock (million) and added value\nper EV (€ yr$^{-1}$)")
    ax.set_xlabel("Year", labelpad=1)
    right.set(ylim=(0, y_max / 10), yticks=range(5, y_max // 10 + 1, 5))
    right.set_ylabel("Additional system costs (bn€ yr$^{-1}$)", rotation=-90, labelpad=9)
    label_points(ax, right, data, comparisons)
    return handles + [stock]


fig, axes = plt.subplots(1, 2, figsize=(170 * MM, 76 * MM))
fig.subplots_adjust(left=0.105, right=0.925, top=0.9, bottom=0.35, wspace=0.62)
for ax, (sheet, (title, comparisons)), x in zip(axes, PANELS.items(), (0.245, 0.752)):
    handles = draw_panel(ax, sheet, comparisons, 222)
    ax.set_title(title, fontsize=7, pad=6)
    ax.text(-0.22, 1.02, sheet[0], transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(x, 0.245), frameon=False, fontsize=5.8,
               handlelength=3.5, labelspacing=0.35, borderaxespad=0)
plt.show()
