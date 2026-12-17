"""Figure 8: selection of the typical weeks for the hourly model resolution"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

DATA = Path(__file__).with_name("SourceData_Fig8_typical_weeks.xlsx")
BLUE, ORANGE = "#5B84B1", "#E8702A"
WEEKS = {   # label, text colour, fill, edge
    "typical": ("Typical week", ORANGE, "#FBE5D9", "#F5BF9F"),
    "extreme": ("Extreme week (weight 1)", "#C0392B", "#F4DBD9", "#E3A6A0"),
}
CURVES = {2: "#9C83B5", 3: "#78B43D", 4: BLUE, 6: ORANGE}   # number of typical weeks: colour
SELECTED = 6                                                # number of typical weeks used in the model
LEGEND = dict(loc="upper center", bbox_to_anchor=(0.5, -0.19), ncol=3, frameon=False, fontsize=6.3, columnspacing=1.6,
              labelspacing=0.45, borderaxespad=0)

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4

sheets = pd.read_excel(DATA, sheet_name=None, dtype={"first_day": str, "time": str})
fig, (axa, axb) = plt.subplots(2, 1, figsize=(180 * MM, 136 * MM))
fig.subplots_adjust(left=0.08, right=0.985, top=0.959, bottom=0.144, hspace=0.318)

# a: residual load with the selected weeks
load = sheets["a_residual_load"]
residual = load["residual_load_GW"]
axa.plot(residual, color=BLUE, linewidth=0.3)
for week in sheets["a_selected_weeks"].itertuples():
    _, color, fill, edge = WEEKS[week.type]
    start = load.index[load["time"] == f"{week.first_day} 00:00"][0]
    y = residual.max() + (0.085 if week.type == "extreme" else 0.02) * np.ptp(residual)
    axa.axvspan(start, start + 168, facecolor=fill, edgecolor=edge, linewidth=0.6, zorder=0)
    axa.text(start + 84, y, week.week, ha="center", va="bottom", fontsize=6, color=color)
months = pd.date_range("2030-01-01", periods=12, freq="MS")
axa.set_xticks((months.dayofyear - 1) * 24, months.strftime("%b"), ha="left")
axa.set(xlim=(0, 8760), ylim=(residual.min() - 0.04 * np.ptp(residual), residual.max() + 0.17 * np.ptp(residual)),
        xlabel="Month (weather year 2012)")
handles = [Line2D([], [], color=BLUE, linewidth=1, label="Residual load (hourly)")]
handles += [Patch(facecolor=fill, edgecolor=edge, label=label) for label, _, fill, edge in WEEKS.values()]
axa.legend(handles=handles, **LEGEND)

# b: residual load duration curves with zoom
curves = sheets["b_duration_curves"].set_index("hour")
deviation = sheets["b_deviation"].set_index("typical_weeks")["deviation_percent"]
zoom = axb.inset_axes([0.55, 0.64, 0.42, 0.33])
for ax in (axb, zoom):
    ax.plot(curves["full_year"], color="black", linewidth=1.4, label="Whole year (8,760 h)")
    for number, color in CURVES.items():
        selected = number == SELECTED
        ax.plot(curves[f"typical_weeks_{number}"], "-" if selected else "--", color=color,
                linewidth=1.1 if selected else 0.7,
                label=f"{number} typical weeks ({deviation[number]:.1f}%)" + ", selected" * selected)
    ax.xaxis.set_major_formatter("{x:,.0f}")
axb.set(xlim=(0, 8760), xticks=range(0, 8761, 1000), xlabel="Hours of the year (sorted)")
axb.legend(**LEGEND)
section = curves.loc[4001:7000, "full_year"]
zoom.set(xlim=(4000, 7000), xticks=range(4000, 7001, 1000),
         ylim=(section.min() - 0.12 * np.ptp(section), section.max() + 0.12 * np.ptp(section)))
zoom.tick_params(labelsize=6)
for line in axb.indicate_inset_zoom(zoom, edgecolor="dimgrey", linewidth=0.5).connectors:
    line.set_linestyle("--")

for ax, letter in ((axa, "a"), (axb, "b")):
    ax.axhline(0, color="black", linewidth=0.5, zorder=4)
    ax.set_ylabel("Residual load (GW)")
    ax.text(-0.075, 1, letter, transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")
plt.show()
