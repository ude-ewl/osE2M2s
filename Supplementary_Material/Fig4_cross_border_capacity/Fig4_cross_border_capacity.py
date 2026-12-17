"""Figure 4: benefits of additional cross-border capacity in 2040 relative to full availability"""
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

DATA = Path(__file__).with_name("SourceData_Fig4_cross_border_capacity.xlsx")
BORDERS = DATA.parent / "world-administrative-boundaries" / "world-administrative-boundaries.shp"
SCENARIOS = {
    "a_average": "Average availability (Ø 57%)",
    "b_low": "Low availability (Ø 16%)",
    "c_seasonal": "Seasonal availability (Ø 24%)",
}
MODEL_COUNTRIES = ["AL", "AT", "BA", "BE", "BG", "CH", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GB", "GR", "HR", "HU",
                   "IE", "IT", "LT", "LU", "LV", "ME", "MK", "NL", "NO", "PL", "PT", "RO", "RS", "SE", "SI", "SK"]
BLUE, GREY = "#243B6B", "#A9B1BD"   # connections with and without additional benefit

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.linewidth": 0.5, "axes.unicode_minus": False,
    "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "figure.dpi": 150,
})
MM = 1 / 25.4

world = gpd.read_file(BORDERS).cx[-12:33, 34:73]
colors = np.where(world["iso_3166_1_"].isin(MODEL_COUNTRIES), "#BDBDBD", "#EDEDED")
sheets = pd.read_excel(DATA, sheet_name=None, keep_default_na=False)
countries = sheets["countries"].set_index("country")

benefits = {}
for sheet in SCENARIOS:   # direction with the higher benefit of every connection
    connection = sheets[sheet][["from", "to"]].apply(lambda row: "-".join(sorted(row)), axis=1)
    benefits[sheet] = sheets[sheet].groupby(connection)["benefit_kEUR_per_MW_yr"].max().sort_values()
largest = max(b.max() for b in benefits.values())


def line_width(benefit):
    return 0.4 + 3.35 * benefit / largest if benefit > 0.05 else 0.4


fig = plt.figure(figsize=(183 * MM, 98 * MM))
for i, (sheet, title) in enumerate(SCENARIOS.items()):
    ax = fig.add_axes((0.077 + 0.328 * i, 0.235, 0.251, 0.666))
    world.plot(ax=ax, color=colors, edgecolor="white", linewidth=0.4)
    for connection, benefit in benefits[sheet].items():
        higher = benefit > 0.05
        ax.plot(*countries.loc[connection.split("-")].to_numpy().T, color=BLUE if higher else GREY,
                linewidth=line_width(benefit), solid_capstyle="round", zorder=3 if higher else 2)
    ax.scatter(*countries.to_numpy().T, s=34, color="#2DBE6C", edgecolor="#8C8C8C", linewidth=0.8, zorder=5)
    for country, (longitude, latitude) in countries.iterrows():
        ax.text(longitude, latitude, country, ha="center", va="center_baseline", fontsize=3.6, fontweight="bold",
                color="white", zorder=6)
    ax.set(xlim=(-10.6, 31.8), ylim=(35.6, 71.4), aspect=1 / np.cos(np.radians(53.5)))
    ax.set_xticks([0, 10, 20], ["0°", "10° E", "20° E"])
    ax.set_yticks(range(40, 71, 5), [f"{d}° N" for d in range(40, 71, 5)])
    ax.set_xlabel("Longitude", labelpad=2)
    ax.set_ylabel("Latitude", labelpad=2)
    ax.set_title(title, fontsize=7, pad=4)
    ax.text(-0.1, 1.02, sheet[0], transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")

handles = [Line2D([], [], color=BLUE, linewidth=line_width(b), solid_capstyle="round", label=b) for b in (5, 10, 20, 30)]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.12), ncol=4, frameon=False, fontsize=6.5,
           handlelength=3, handletextpad=0.5, columnspacing=2.2, borderaxespad=0)
fig.text(0.5, 0.07, "Benefit of additional cross-border capacity (k€ MW$^{-1}$ yr$^{-1}$)", ha="center", va="top")
plt.show()
