"""Hourly driving and connection profiles of the EV clusters (EmobCluster1-12) for the weather year 2012.

Each cluster keeps its weekday/weekend pattern of the type-day version (value per hour block);
inside each block the TYNDP 2024 hourly profiles distribute the values to the single hours.

Input:  original files of the previous model version (type-day version, incl. 2023 which is dropped):
        Par iArriveEmob.inc, Par iLeaveEmob.inc, Par iLoadPossEmob.inc, Par iDemandEmob.inc, Par DemandClusterEMob.inc
        TYNDP 2024: EV_VEHICLES.xlsx, DRIVING_PROFILES.xlsx, AVAILABILITY_PROFILES.xlsx
"""
from collections import defaultdict
from pathlib import Path
import calendar

import numpy as np
import pandas as pd

STEP_DIR = Path(__file__).resolve().parent
IN_DIR = STEP_DIR / "Input"
OUT_DIR = STEP_DIR / "Output_Inc"
# cluster profiles of the type-day version (one value per time step, e.g. We01Aug = working day, hours 1-6, Aug-Oct)
TYPEDAY_FILES = {"arrive": "Par iArriveEmob.inc", "leave": "Par iLeaveEmob.inc",
                 "loadposs": "Par iLoadPossEmob.inc", "demand": "Par iDemandEmob.inc"}
DEMAND_FILE = IN_DIR / "Par DemandClusterEMob.inc"                    # annual demand per cluster and region [MWh]

SCENARIO = "Distributed Energy"                                       # TYNDP 2024 scenario
EV_TYPES = ["Passenger"]
YEARS = ["2030", "2035", "2040", "2045", "2050"]
CLIMATE_YEAR = 2012
CLUSTERS = [f"EmobCluster{i}" for i in range(1, 13)]
# stationary storages: always able to charge (iLoadPoss = 1)
OTHER_LOADPOSS = ["BATT_STO", "BATT_STO_f2030", "BATT_STO_f2035", "BATT_STO_f2040", "BATT_STO_f2045",
                  "BATT_STO_f2050", "HYDR_PS"]
# hour blocks of the type-day version (start of the hour)
BLOCKS = [range(0, 6), range(6, 11), range(11, 12), range(12, 15), range(15, 18), range(18, 21), range(21, 24)]

HEADER = """* E2M2s input data - 8760h format
* parameter: {par}
* missing entries = 0
* time: 'MM-DD hh:mm' = start of the hour, '01-01 00:00' = 1 January 00:00-01:00 ... '12-31 23:00' = 31 December 23:00-24:00 (8760 hours, no leap year, no daylight saving time)
* created by build_ev_profiles.py: {info}
"""
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
# time steps of the type-day version: old 3-month period of each month and old hour block of each hour
OLD_PERIOD = ["Nov", "Feb", "Feb", "Feb", "May", "May", "May", "Aug", "Aug", "Aug", "Nov", "Nov"]
OLD_BLOCK = ["01"] * 6 + ["07"] * 5 + ["12"] + ["13"] * 3 + ["16"] * 3 + ["19"] * 3 + ["22"] * 3


def model_calendar():
    """8760 time labels and day type (True = Saturday/Sunday) of the weather year"""
    labels, weekend = [], []
    for m, nd in enumerate(MONTH_DAYS, start=1):
        for d in range(1, nd + 1):
            we = calendar.weekday(CLIMATE_YEAR, m, d) >= 5
            for h in range(24):
                labels.append(f"'{m:02d}-{d:02d} {h:02d}:00'")
                weekend.append(we)
    return labels, np.array(weekend)


def old_time_steps():
    """time step of the type-day version for each of the 8760 hours (1 January = Monday, as in step 02)"""
    steps = []
    for day in range(365):
        month = np.searchsorted(np.cumsum(MONTH_DAYS), day, side="right")
        day_type = "Wo" if day % 7 >= 5 else "We"   # Wo = weekend, We = working day
        steps += [f"{day_type}{OLD_BLOCK[h]}{OLD_PERIOD[month]}" for h in range(24)]
    return steps


def typeday_profiles():
    """weekday and weekend profile (24 h) per parameter, cluster and year of the type-day version:
    the time steps are laid on the 365 days of the year; weekday = most frequent day profile,
    weekend = mean of all other day profiles weighted by their number of days"""
    steps = old_time_steps()
    profiles = {}
    for par, name in TYPEDAY_FILES.items():
        series = defaultdict(dict)
        for line in open(IN_DIR / name, encoding="latin-1"):
            if line.startswith("*") or "=" not in line:
                continue
            key, value = line.strip().rsplit("=", 1)
            step, cluster, year = key.split(".")
            if cluster in CLUSTERS and year in YEARS:   # 2023 is no base year of the hourly model
                series[(cluster, year)][step] = float(value)
        for (cluster, year), values in series.items():
            if not any(values.values()):                # cluster not used in this year
                continue
            days = np.array([values.get(s, 0.0) for s in steps]).reshape(365, 24)
            types = list(dict.fromkeys(tuple(d) for d in days))
            count = {t: sum(1 for d in days if tuple(d) == t) for t in types}
            weekday = max(types, key=count.get)
            others = [t for t in types if t != weekday]
            weekend = (np.average(np.array(others), axis=0, weights=[count[t] for t in others])
                       if others else np.array(weekday))
            profiles[(par, cluster, year, "weekday")] = np.array(weekday, dtype=float)
            profiles[(par, cluster, year, "weekend")] = weekend
    return profiles


def tyndp_shapes():
    """24-hour shapes per year and day type: driving profile and share of EVs not connected"""
    v = pd.read_excel(IN_DIR / "EV_VEHICLES.xlsx")
    v = v[(v["SCENARIO"] == SCENARIO) & v["EV TYPE"].isin(EV_TYPES)].copy()
    v["YEAR"] = v["YEAR"].astype(str)
    drv = pd.read_excel(IN_DIR / "DRIVING_PROFILES.xlsx").sort_values("Hour")
    av = pd.read_excel(IN_DIR / "AVAILABILITY_PROFILES.xlsx").sort_values("Hour")
    shapes = {}
    for year in YEARS:
        w = v[v["YEAR"] == year].groupby("EV TYPE")["ELECTRICITY DEMAND [TWh]"].sum()
        for dtype, col in (("weekday", "WEEKDAY"), ("weekend", "WEEKEND")):
            shapes[("driving", year, dtype)] = sum(
                w.get(t, 0.0) * drv[f"{t.upper()} {col} [%]"].to_numpy(float) for t in EV_TYPES)
            shapes[("absent", year, dtype)] = 1 - av[f"PROSUMER {col} [%]"].to_numpy(float)
    return shapes


def shape_blocks(old, shape):
    """keep the block sum of the type-day profile and distribute it inside the block with the TYNDP shape"""
    new = np.zeros(24)
    for b in BLOCKS:
        h = list(b)
        total = old[h].sum()
        s = shape[h]
        new[h] = total * s / s.sum() if s.sum() > 0 else total / len(h)
    return new


def write_inc(name, par, info, entries):
    with open(OUT_DIR / name, "w", encoding="utf-8", newline="\n") as f:
        f.write(HEADER.format(par=par, info=info))
        f.writelines(entries)
    print(f"written: {name}")


def main():
    OUT_DIR.mkdir(exist_ok=True)
    labels, weekend = model_calendar()
    typeday = typeday_profiles()
    shapes = tyndp_shapes()

    profiles = {"arrive": {}, "leave": {}, "loadposs": {}, "demand": {}}
    for cluster in CLUSTERS:
        for year in YEARS:
            for par in profiles:
                if (par, cluster, year, "weekday") not in typeday:
                    continue
                day = {}
                for dtype in ("weekday", "weekend"):
                    old = typeday[(par, cluster, year, dtype)]
                    if par == "loadposs":       # share of cars able to charge: shaped via the cars not connected
                        absent = shape_blocks(1 - old, shapes[("absent", year, dtype)])
                        day[dtype] = np.clip(1 - absent, 0, 1)
                    else:                       # arrivals, departures, driving demand: shaped via driving profile
                        day[dtype] = shape_blocks(old, shapes[("driving", year, dtype)])
                # calendar 2012: Monday-Friday weekday, Saturday/Sunday weekend
                a = np.where(weekend.reshape(365, 24), day["weekend"], day["weekday"]).ravel()
                if par == "demand" and a.sum() > 0:
                    a = a / a.sum()             # share of the annual driving demand
                profiles[par][(cluster, year)] = a

    files = [("arrive", "Par iArriveEmob.inc", "b_iArrive(time, power_plant, byear)"),
             ("leave", "Par iLeaveEmob.inc", "b_iLeave(time, power_plant, byear)"),
             ("loadposs", "Par iLoadPossEmob.inc", "b_iLoadPoss(time, power_plant, byear)"),
             ("demand", "Par iDemandEmob.inc", "b_idemand(time, power_plant, byear)")]
    info = (f"type day pattern of the EmobClusters, hourly shape TYNDP 2024 ({SCENARIO}), "
            f"calendar {CLIMATE_YEAR} (Mon-Fri weekday, Sat/Sun weekend)")
    for par, name, gams in files:
        entries = []
        for (cluster, year), a in sorted(profiles[par].items()):
            entries += [f"{lab}.{cluster}.{year}={v:.7g}\n" for lab, v in zip(labels, a) if v != 0]
        if par == "loadposs":
            entries += [f"{lab}.{p}.{year}=1\n" for p in OTHER_LOADPOSS for year in YEARS for lab in labels]
        write_inc(name, gams, info, entries)

    # annual driving demand per cluster and region: unchanged from the type-day version (without 2023)
    lines = [l for l in open(DEMAND_FILE, encoding="latin-1")
             if "=" in l and not l.startswith("*") and l.split(".", 1)[0] in YEARS]
    with open(OUT_DIR / "Par DemandClusterEmob.inc", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(lines)
    print("written: Par DemandClusterEmob.inc")


if __name__ == "__main__":
    main()
