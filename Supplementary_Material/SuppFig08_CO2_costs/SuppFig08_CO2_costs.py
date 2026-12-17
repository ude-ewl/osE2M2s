"""Supplementary Figure 8: annual CO2 costs by fuel and CO2 price under varying vehicle availability"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

DATA = Path(__file__).with_name("SourceData_SuppFig08_CO2_costs.xlsx")
YEARS = [2030, 2035, 2040]
SCENARIOS = {
    "full_avail_ref_100": "Full availability (Ø 100%)",
    "avg_avail_57": "Average availability (Ø 57%)",
    "low_avail_16": "Low availability (Ø 16%)",
    "season_avail_24": "Seasonal availability (Ø 24%)",
}
COLORS = {"Coal": "#8A8A8A", "Lignite": "#A07A55", "Gas": "#F0A35E", "Other": "#C9C9C9"}
PRICE_COLOR = "#444444"
BAR_WIDTH, FONT_SIZE = 0.55, 5
MIN_HEIGHT = 0.5   # smallest drawn segment (pt)
MIN_LABEL = 0.05   # smaller values (bn€) are not labelled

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
            thin = 1.6 * (size < digit)   # rather next to the bar
            positions = [(thin + 2 * abs(d), (x - w / 2, x + w / 2, y + d * h - h / 2, y + d * h + h / 2), 0, y)
                         for d in (0, 0.15, -0.15, 0.3, -0.3, 0.45, -0.45, 0.6, -0.6)]
            for d in np.linspace(-1, 1, 9) * (size / 2 + 0.6 * h):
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


costs = pd.read_excel(DATA, sheet_name="a_co2_costs", index_col=[0, 1])
prices = pd.read_excel(DATA, sheet_name="b_co2_price", index_col=[0, 1])["co2_price_EUR_per_t"]

fig, (axa, axb) = plt.subplots(2, 1, figsize=(180 * MM, 118 * MM), gridspec_kw=dict(
    height_ratios=[3, 1.1], hspace=0.07, left=0.085, right=0.865, top=0.93, bottom=0.1))
axa.set(xlim=(-0.7, 14.1), ylim=(0, 25))
axb.set(xlim=(-0.7, 14.1), ylim=(0, 1.35 * prices.max()))

labels = []
for i, (scenario, title) in enumerate(SCENARIOS.items()):
    x = 3.8 * i + np.arange(3)
    for xi, year in zip(x, YEARS):
        labels += stacked_bar(axa, xi, costs.loc[(scenario, year), list(COLORS)], "{:.1f}")
        axb.annotate(f"{prices[scenario, year]:.2f}", (xi, prices[scenario, year]), xytext=(0, 3),
                     textcoords="offset points", ha="center", fontsize=FONT_SIZE)
    axb.plot(x, prices[scenario][YEARS], "-o", color=PRICE_COLOR, linewidth=0.9, markersize=3.5)
    axa.text(x[1], 1.015, title, transform=axa.get_xaxis_transform(), ha="center", va="bottom")
place_labels(axa, labels)

axa.set_ylabel("Annual CO$_2$ costs (bn€ yr$^{-1}$)")
axb.set(xlabel="Year", ylabel="CO$_2$ price (€ t$^{-1}$)")
for ax, letter in ((axa, "a"), (axb, "b")):
    ax.set_xticks([3.8 * s + y for s in range(4) for y in range(3)], YEARS * 4, fontsize=6)
    ax.tick_params(axis="x", pad=1.5, labelbottom=ax is axb)
    ax.yaxis.set_label_coords(-0.04, 0.5)
    ax.text(-0.085, 1, letter, transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")

handles = [Patch(color=c, label=f) for f, c in reversed(COLORS.items())]
handles.append(Line2D([], [], color=PRICE_COLOR, linewidth=0.9, marker="o", markersize=3.5, label="CO$_2$ price"))
fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.873, 0.501), frameon=False, fontsize=6.3,
           handlelength=1.1, handleheight=1, labelspacing=0.55)
plt.show()
