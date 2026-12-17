"""Figure 3: generation mix in the summer and winter peak hour, 2030 and 2040"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

DATA = Path(__file__).with_name("SourceData_Fig3_peak_hour_generation.xlsx")
PANELS = {
    "a_summer_2030": "Summer peak 2030",
    "b_winter_2030": "Winter peak 2030",
    "c_summer_2040": "Summer peak 2040",
    "d_winter_2040": "Winter peak 2040",
}
SCENARIOS = {
    "full_avail_ref_100": "Full\n(Ø 100%)",
    "avg_avail_57": "Average\n(Ø 57%)",
    "low_avail_16": "Low\n(Ø 16%)",
    "season_avail_24": "Seasonal\n(Ø 24%)",
}
PRODUCTION = {
    "EV discharging": "#E8702A",
    "Solar power (PV)": "#FDE38A",
    "Onshore wind power": "#3EC9A0",
    "Offshore wind power": "#72B2CC",
    "Biomass": "#F4B3C2",
    "Battery storage": "#4CB84F",
    "Hydrogen": "#D45FE0",
    "Pumped hydro storage": "#8E92F7",
    "Hydropower": "#C2E7F5",
    "Conventional": "#F7768E",
    "Other": "#C9C9C9",
}
CHARGING = {
    "Battery charging": "#4CB84F",
    "Electrolysis": "#7E3F98",
    "Pumped hydro pumping": "#8E92F7",
    "EV charging": "#E8702A",
}
COLORS = PRODUCTION | CHARGING
BAR_WIDTH, FONT_SIZE = 0.62, 4.4
MIN_HEIGHT = 0.5   # smallest drawn segment (pt)
MIN_LABEL = 2      # smaller values (GW) are not labelled

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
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
            thin = 1.6 * (size < 0.8 * h)   # rather next to the bar
            positions = [(thin + 2 * abs(d), (x - w / 2, x + w / 2, y + d * h - h / 2, y + d * h + h / 2), 0, y)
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


fig, axes = plt.subplots(2, 2, figsize=(180 * MM, 150 * MM), gridspec_kw=dict(
    hspace=0.28, wspace=0.3, left=0.085, right=0.8, top=0.955, bottom=0.07))
for ax, (sheet, title) in zip(axes.flat, PANELS.items()):
    data = pd.read_excel(DATA, sheet_name=sheet, index_col="scenario")
    ax.set(xlim=(-0.6, 3.6), ylim=(-300, 1070), yticks=range(-200, 1001, 200))
    labels = []
    for x, scenario in enumerate(SCENARIOS):
        labels += stacked_bar(ax, x, data.loc[scenario, list(COLORS)].astype(float))
    place_labels(ax, labels)
    ax.axhline(0, color="#444444", linewidth=0.5, zorder=4)
    ax.set_xticks(range(4), SCENARIOS.values())
    ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.set_ylabel("Charging/pumping and production (GW)")
    ax.yaxis.set_label_coords(-0.13, 0.5)
    ax.set_title(f"{title} ({data['hour'].iloc[0].replace(' ', ', ')})", fontsize=7, pad=4)
    ax.text(-0.2, 1.02, sheet[0], transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")

handles = [Patch(color=c, label=t) for t, c in [*reversed(PRODUCTION.items()), *CHARGING.items()]]
fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.814, 0.505), frameon=False, fontsize=6.3,
           handlelength=1.1, handleheight=1, labelspacing=0.5, borderaxespad=0)
plt.show()
