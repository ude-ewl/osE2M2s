"""Share of the EV battery capacity that the model discharges per V2G day (seasonal availability)"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).with_name("SourceData_V2G_discharged_battery_share.xlsx")
THRESHOLD = 0.001   # V2G day: more than 0.1% of the connected battery capacity is discharged

# one row per typical day, EV cluster and region, days_represented: number of days of the year it stands for
data = pd.read_excel(DATA)
days = data["days_represented"]
data["connected"] = days * data["connected_capacity_MWh"]
data["discharged"] = days * data["discharge_MWh"]
v2g_days = data[data["discharge_MWh"] > THRESHOLD * data["connected_capacity_MWh"]]

total = data.drop_duplicates(["year", "cluster", "region"]).groupby("year")["battery_capacity_MWh"].sum()
connected = data.groupby("year")["connected"].sum() / 365
per_v2g_day = v2g_days.groupby("year")[["discharged", "connected"]].sum()
share = per_v2g_day["discharged"] / per_v2g_day["connected"]

print(pd.DataFrame({
    "Total battery capacity (TWh)": total / 1e6,
    "Connected battery capacity, annual mean (TWh)": connected / 1e6,
    "Discharged share of connected capacity (%)": 100 * share,
    "Discharged share of total capacity (%)": 100 * share * connected / total,
}).round(2).T.to_string())
