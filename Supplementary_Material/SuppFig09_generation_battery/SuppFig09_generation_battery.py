"""Supplementary Figure 9: electricity generation, storage and charging with 70 GW and 120 GW of battery storage"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

DATA = Path(__file__).with_name("SourceData_SuppFig09_generation_battery.xlsx")
YEARS = [2030, 2035, 2040, 2045, 2050]
SCENARIOS = {
    "full_avail_ref_100": "Full availability (Ø 100%)",
    "avg_avail_57": "Average availability (Ø 57%)",
    "low_avail_16": "Low availability (Ø 16%)",
    "season_avail_24": "Seasonal availability (Ø 24%)",
}
PRODUCTION = {
    "EV discharging": "#E8702A",
    "Solar power (PV)": "#FDE38A",
    "Onshore wind power": "#3EC9A0",
    "Offshore wind power": "#72B2CC",
    "Biomass": "#F4B3C2",
    "Battery storage": "#4CB84F",
    "Hydrogen": "#D45FE0",
    "Hydropower": "#C2E7F5",
    "Pumped hydro storage": "#8E92F7",
    "Conventional": "#F7768E",
    "Other": "#C9C9C9",
}
CHARGING = {
    "EV charging": "#E8702A",
    "Battery charging": "#4CB84F",
    "Electrolysis": "#7E3F98",
    "Pumped hydro pumping": "#8E92F7",
}
COLORS = PRODUCTION | CHARGING
BAR_WIDTH, FONT_SIZE = 0.58, 4.4
MIN_HEIGHT = 0.5   # smallest drawn segment (pt)
MIN_LABEL = 3.5    # smaller values (TWh) are not labelled

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 95,
})
MM = 1 / 25.4


def points_per_unit(ax):
    width, height = ax.get_window_extent().size * 72 / ax.figure.dpi
    return width / np.ptp(ax.get_xlim()), height / np.ptp(ax.get_ylim())


def stacked_bar(ax, x, values, number="{:.0f}"):
    """Draw one bar (positive values up, negative down) and return its labels: x, centre, height, text, outer end"""
    labels = []
    for sign in (1, -1):
        part = values[values * sign >= 0.05].abs()
        if part.empty:
            continue
        minimum = MIN_HEIGHT / points_per_unit(ax)[1]   # tiny segments stay visible
        height = part.clip(lower=minimum)
        height[height.idxmax()] = max(minimum, height.max() - (height.sum() - part.sum()))
        bottom = height.cumsum() - height
        ax.bar(x, sign * height, bottom=sign * bottom, width=BAR_WIDTH, color=[COLORS[t] for t in part.index])
        for t in part.index[part >= MIN_LABEL]:
            end = sign if t == part.index[-1] else 0
            labels.append((x, sign * (bottom[t] + height[t] / 2), height[t], number.format(values[t]), end))
    return labels


def overlap(a, b):
    return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]


def cheapest_positions(options):
    """Best combination of label positions of one bar without overlaps"""
    rest = [sum(o[0][0] for o in options[i:]) for i in range(len(options) + 1)]
    best = [np.inf, []]

    def search(i, cost, chosen):
        if i == len(options):
            best[:] = cost, chosen
            return
        for option in options[i]:
            if cost + option[0] + rest[i + 1] >= best[0] - 1e-9:
                break
            if not any(overlap(option[1], c[1]) for c in chosen):
                search(i + 1, cost + option[0], chosen + [option])

    search(0, 0, [])
    return best[1]


def place_labels(ax, labels):
    """Write the values into the segments or, if there is no room, next to the bar with a short line"""
    px, py = points_per_unit(ax)
    digit = 0.72 * FONT_SIZE / py
    h = digit + 0.3 / py
    gap = BAR_WIDTH / 2 + 2.3 / px
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    bars = [(b.xmin, b.xmax, b.ymin, b.ymax) for b in (p.get_bbox() for p in ax.patches)]
    taken, inner = [], {}

    def text_width(text):
        return FONT_SIZE * sum({"-": 0.333, "+": 0.584, ".": 0.278}.get(c, 0.556) for c in text) / px

    def free(box):
        inside = box[0] >= x0 and box[1] <= x1 and box[2] >= y0 and box[3] <= y1
        return inside and not any(overlap(box, t) for t in taken)

    def write(x, y, text, ha="center"):
        ax.text(x, y - digit / 2, text, ha=ha, va="baseline", fontsize=FONT_SIZE, zorder=6)

    for x, y, size, text, end in labels:
        if end and size < digit + 1 / py:   # thin outer segment: value at the bar end
            w, y = text_width(text), y - end * size / 2 + end * (digit / 2 + 0.4 / py)
            taken.append((x - w / 2, x + w / 2, y - h / 2, y + h / 2))
            write(x, y, text)
        else:
            inner.setdefault(x, []).append((y, size, text))

    for x, bar_labels in inner.items():
        options = []
        for y, size, text in sorted(bar_labels):
            w = text_width(text)
            positions = [(2 * abs(d), (x - w / 2, x + w / 2, y + d * h - h / 2, y + d * h + h / 2), 0, y)
                         for d in (0, 0.15, -0.15, 0.3, -0.3, 0.45, -0.45, 0.6, -0.6)]
            for d in np.linspace(-1, 1, 9) * (size / 2 + 0.3 * h):
                line = y + np.clip(d, -0.45 * size, 0.45 * size)
                for side, left in ((1, x + gap), (-1, x - gap - w)):
                    box = (left, left + w, y + d - h / 2, y + d + h / 2)
                    cost = 1 + 0.5 * abs(d) / h + 0.05 * (side < 0)
                    cost += 3 * any(overlap(box, b) for b in bars) + 3 * (box[2] < 0 < box[3])
                    positions.append((cost, box, side, line))
            options.append(sorted((p for p in positions if free(p[1])), key=lambda p: p[0]))
        for (_, _, text), (_, box, side, line) in zip(sorted(bar_labels), cheapest_positions(options)):
            taken.append(box)
            if side:
                ax.plot([x + side * (BAR_WIDTH / 2 - 1.6 / px), x + side * (BAR_WIDTH / 2 + 0.8 / px)], [line, line],
                        color="black", linewidth=0.3, solid_capstyle="butt", zorder=6)
            write([x, box[0], box[1]][side], (box[2] + box[3]) / 2, text, ["center", "left", "right"][side])


def draw_panel(ax, letter, sheet, ylabel, ylim, ticks):
    ax.set(xlim=(-0.8, 21.75), ylim=ylim, yticks=ticks)
    labels = []
    for (scenario, year), values in pd.read_excel(DATA, sheet_name=sheet, index_col=[0, 1]).iterrows():
        x = 5.65 * list(SCENARIOS).index(scenario) + YEARS.index(year)
        labels += stacked_bar(ax, x, values, "{:+.0f}" if "diff" in sheet else "{:.0f}")
    place_labels(ax, labels)
    ax.axhline(0, color="#444444", linewidth=0.5, linestyle=(0, (4, 3)) if "diff" in sheet else "-", zorder=4)
    ax.set_xticks([5.65 * s + y for s in range(4) for y in range(5)], YEARS * 4, fontsize=5.5)
    ax.tick_params(axis="x", pad=1.5, labelbottom=sheet.endswith("charge_diff"))
    ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.set_ylabel(ylabel)
    ax.yaxis.set_label_coords(-0.062 if sheet.endswith("prod_charge") else -0.047, 0.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(-0.117, 1, letter, transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")


PANELS = {   # sheet: y label, y limits, y ticks
    "prod_charge": ("Charging, pumping and production (TWh yr$^{-1}$)", (-2200, 7600), range(-2000, 7001, 1000)),
    "prod_diff": ("Production difference\nrelative to reference\n(TWh yr$^{-1}$)", (-440, 250), range(-400, 201, 200)),
    "charge_diff": ("Charging and pumping\ndifference relative to\nreference (TWh yr$^{-1}$)", (-390, 130),
                    range(-300, 101, 100)),
}
fig = plt.figure(figsize=(205 * MM, 262 * MM))
outer = fig.add_gridspec(2, 1, hspace=0.155, left=0.093, right=0.84, top=0.955, bottom=0.04)
for block, letters, battery in zip(outer, ("abc", "def"), (50, 100)):
    axes = block.subgridspec(3, 1, height_ratios=[3.35, 1.6, 1.6], hspace=0.13).subplots()
    for ax, letter, (sheet, settings) in zip(axes, letters, PANELS.items()):
        draw_panel(ax, letter, f"{letter}_BAT{battery}_{sheet}", *settings)
    axes[0].set_title(f"Battery storage capacity in 2030: +{battery} GW", fontsize=7.5, pad=15)
    axes[-1].set_xlabel("Year")
    for i, title in enumerate(SCENARIOS.values()):
        axes[0].text(5.65 * i + 2, 1.01, title, transform=axes[0].get_xaxis_transform(), ha="center", va="bottom")

handles = [Patch(color=c, label=t) for t, c in [*reversed(PRODUCTION.items()), *CHARGING.items()]]
fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.844, 0.498), frameon=False, fontsize=6.3,
           handlelength=1.1, handleheight=1, labelspacing=0.55, borderaxespad=0)
plt.show()
