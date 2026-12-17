"""Hourly capacity factors of PV, wind onshore and wind offshore per model region (weather year 2012).

Input:  PECD 2023.2 capacity factors and TYNDP 2024 capacities (hourly shape),
        original files of the previous model version incl. 2023, which is dropped (annual full load hours):
        Par PV.inc, Par wind_onshore.inc, Par wind_offshore.inc, Par prob_node.inc, Par Freq_Time.inc,
        Par hour_resolution.inc
"""
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np
import pandas as pd

STEP_DIR = Path(__file__).resolve().parent
IN_DIR = STEP_DIR / "Input"
OUT_DIR = STEP_DIR / "Output_Inc"
PECD_DIR = IN_DIR / "PECD"                                  # PECD 2023.2, only weather years 2011 and 2012
CAPACITY_FILE = IN_DIR / "20231103 - Final Supply Inputs for TYNDP 2024 Scenarios.xlsx"
# capacity factors of the previous model version (typical-day version, original files incl. 2023)
OLD_FILES = {"PV": "Par PV.inc", "Onshore": "Par wind_onshore.inc", "Offshore": "Par wind_offshore.inc"}

EDITION = "2023.2"
CLIMATE_YEAR = 2012
TARGET_YEARS = [2030, 2040, 2050]
# 2035 and 2045 = mean of the neighbouring PECD target years
BASE_YEARS = {2030: [2030], 2035: [2030, 2040], 2040: [2040], 2045: [2040, 2050], 2050: [2050]}
CAPACITY_SCENARIO = "best estimate"
ROOFTOP_SHARE = "(share rt)"
UTC_OFFSET = 1                                              # PECD is in UTC, model time is CET without DST
MIN_CF = 1e-3                                               # smaller capacity factors are set to 0 (solver scaling)

# technology -> (PECD file key, model parameter, output file, sheet of the capacity file)
TECHS = {
    "PV":       (["LFSolarPV"],     "b_PV(byear, bregio, time)",            "Par PV.inc",            "1.1."),
    "Onshore":  (["Wind_Onshore"],  "b_wind_onshore(byear, bregio, time)",  "Par wind_onshore.inc",  "1.2."),
    "Offshore": (["Wind_Offshore"], "b_wind_offshore(byear, bregio, time)", "Par wind_offshore.inc", "1.3."),
}
PV_ROOFTOP, PV_UTILITY = "LFSolarPVRooftop", "LFSolarPVUtility"   # Italy has only these two PV files

# model region -> PECD zones (several zones = capacity-weighted mean, national zone first)
REGIONS = {f"A_{c}_NoHeat": [f"{c}00"] for c in
           ["AL", "AT", "BA", "BG", "CH", "CZ", "ES", "FI", "FR", "HR", "HU", "IE",
            "LU", "LV", "ME", "MK", "PL", "PT", "RO", "RS", "SI", "SK", "UK"]}
REGIONS["A_EL_NoHeat"] = ["GR00"]
REGIONS["A_DE_NoHeat"] = ["DE00", "DEKF"]
REGIONS["A_DKE_NoHeat"] = ["DKE1", "DKKF", "DKBH"]
REGIONS["A_DKW_NoHeat"] = ["DKW1", "DKNS"]
REGIONS["A_BE_NoHeat"] = ["BE00", "BEOF"]
REGIONS["A_NL_NoHeat"] = ["NL00", "NL60", "NL6H", "NLLL", "NLA0", "NLBH"]
REGIONS["A_EE_NoHeat"] = ["EE00", "EEOF"]
REGIONS["A_LT_NoHeat"] = ["LT00", "LTOF"]
REGIONS["A_IT_NoHeat"] = ["ITN1", "ITCN", "ITCS", "ITS1", "ITCA", "ITSA", "ITSI"]
REGIONS["A_NO_NoHeat"] = ["NOS0", "NOM1", "NON1"]
REGIONS["A_SE_NoHeat"] = ["SE01", "SE02", "SE03", "SE04"]

MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def fail(msg):
    sys.exit("\nERROR: " + msg)


def read_inc(name):
    """'a.b.c=value' lines of an inc file of the previous model version -> list of (key tuple, value)"""
    data = []
    for line in (IN_DIR / name).read_text(encoding="latin-1").splitlines():
        line = line.strip()
        if not line or line.startswith("*") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = tuple(k.strip() for k in key.split("."))
        if "2023" in key:   # 2023 is no base year of the hourly model
            continue
        data.append((key, float(value)))
    return data


def old_full_load_hours():
    """full load hours per (tech, base year, region) of the previous model version:
    sum over time steps and scenario nodes of capacity factor x probability of the node
    x frequency of the time step (days) x hours of the time step"""
    freq = {k[0]: v for k, v in read_inc("Par Freq_Time.inc")}
    hres = {k[0]: v for k, v in read_inc("Par hour_resolution.inc")}
    prob = {(k[0], k[1]): v for k, v in read_inc("Par prob_node.inc")}
    flh = {}
    for tech, name in OLD_FILES.items():
        acc = defaultdict(float)
        for (year, region, node, time), v in read_inc(name):
            acc[(year, region)] += v * prob.get((year, node), 0.0) * freq[time] * hres[time]
        for (year, region), v in acc.items():
            if round(v, 3) != 0:   # regions without the technology keep no target
                flh[(tech, int(year), region)] = round(v, 3)
    return flh


def model_labels():
    return [f"'{m:02d}-{d:02d} {h:02d}:00'" for m, nd in enumerate(MONTH_DAYS, start=1)
            for d in range(1, nd + 1) for h in range(24)]


def read_zone(key, year, zone):
    path = PECD_DIR / str(year) / f"PECD_{key}_{year}_{zone}_edition {EDITION}.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path, skiprows=10)
    df.columns = [str(c).replace(".0", "") for c in df.columns]
    if len(df) != 8760:
        fail(f"{path.name}: {len(df)} hours instead of 8760")
    # UTC -> CET: shift by one hour, the first hour comes from the end of the previous year
    prev_vals = df[str(CLIMATE_YEAR - 1)].to_numpy(dtype=float)
    cy_vals = df[str(CLIMATE_YEAR)].to_numpy(dtype=float)
    return np.concatenate((prev_vals[-UTC_OFFSET:], cy_vals[:-UTC_OFFSET]))


def read_tech_zone(keys, year, zone, rooftop):
    for key in keys:
        v = read_zone(key, year, zone)
        if v is not None:
            return v
    if keys == ["LFSolarPV"]:
        # Italian PV = rooftop and utility-scale profile mixed with the rooftop share of the zone
        rt, ut = read_zone(PV_ROOFTOP, year, zone), read_zone(PV_UTILITY, year, zone)
        if rt is not None and ut is not None:
            share = cap_value(rooftop, zone, year)
            return share * rt + (1 - share) * ut
    return None


def zone_profile(keys, year, zone, rooftop):
    # missing target year -> nearest target year with data
    for y in sorted(TARGET_YEARS, key=lambda t: (abs(t - year), -t)):
        v = read_tech_zone(keys, y, zone, rooftop)
        if v is not None:
            return v
    return None


def to_number(x):
    if isinstance(x, (int, float)):
        return None if pd.isna(x) else float(x)
    try:
        return float(str(x).replace("\xa0", "").replace(",", "").strip())
    except ValueError:
        return None


def read_block(sheet, label):
    """{zone: {year: value}} of the column block whose header starts with label"""
    raw = pd.read_excel(CAPACITY_FILE, sheet_name=sheet, header=None)
    head, years = raw.iloc[2], raw.iloc[3]
    start = [i for i, h in enumerate(head) if isinstance(h, str) and h.strip().lower().startswith(label)][0]
    cols = []
    for i in range(start, len(head)):
        if i > start and isinstance(head[i], str):
            break
        if to_number(years[i]) is not None:
            cols.append((i, int(years[i])))
    out = {}
    for _, row in raw.iloc[4:].iterrows():
        zone = row[1]
        if not isinstance(zone, str) or "TOTAL" in zone:
            continue
        out[zone.strip()] = {y: to_number(row[i]) for i, y in cols if to_number(row[i]) is not None}
    return out


def cap_value(table, zone, year):
    values = table.get(zone, {})
    years = [y for y in values if y <= year] or list(values)
    return values[max(years)] if years else 0.0


def clean(values):
    return np.where(values < MIN_CF, 0.0, values)


def calibrate(values, target):
    """scale the profile (capacity factors <= 1) so that its full load hours equal the target"""
    if values.sum() <= 0 or target <= 0:
        return clean(values)
    f = target / values.sum()
    for _ in range(200):
        x = clean(np.minimum(values * f, 1.0))
        if abs(x.sum() - target) <= 1e-9 * target:
            break
        f *= target / x.sum()
    return clean(np.minimum(values * f, 1.0))


def build_region(keys, year, table, rooftop, zones):
    """capacity-weighted profile of a model region for one PECD target year"""
    mw = pd.Series({z: cap_value(table, z, year) for z in zones})
    national = zones[0]
    if len(zones) > 1:
        zones = [z for z in zones if mw[z] > 0] or zones[:1]
        if not any(zone_profile(keys, year, z, rooftop) is not None for z in zones):
            zones = [national]
    profiles = {z: v for z in zones if (v := zone_profile(keys, year, z, rooftop)) is not None}
    if not profiles:
        return None
    if len(profiles) == 1:
        return next(iter(profiles.values()))
    share = mw[list(profiles)] / mw[list(profiles)].sum()
    return sum(share[z] * v for z, v in profiles.items())


def main():
    OUT_DIR.mkdir(exist_ok=True)
    labels = model_labels()
    caps = {sheet: read_block(sheet, CAPACITY_SCENARIO) for _, _, _, sheet in TECHS.values()}
    rooftop = read_block("1.1.", ROOFTOP_SHARE)
    # targets: full load hours of the previous model version (same annual yield, new hourly pattern)
    flh = old_full_load_hours()

    for tech, (keys, _, outfile, sheet) in TECHS.items():
        target = {}
        for year in TARGET_YEARS:
            for region in sorted(REGIONS):
                v = build_region(keys, year, caps[sheet], rooftop, REGIONS[region])
                if v is not None:
                    target[(year, region)] = v
        series = {}
        for region in sorted(REGIONS):
            if all((t, region) in target for t in TARGET_YEARS):
                series[region] = {b: clean(np.mean([target[(t, region)] for t in ts], axis=0))
                                  for b, ts in BASE_YEARS.items()}
        for region in series:
            for year in BASE_YEARS:
                t = flh.get((tech, year, region))
                if t is not None:
                    series[region][year] = calibrate(series[region][year], t)

        n = 0
        with open(OUT_DIR / outfile, "w", encoding="utf-8", newline="\n") as f:
            for year in BASE_YEARS:
                for region in sorted(series):
                    lines = [f"{year}.{region}.{lab}={v:.6g}" for lab, v in zip(labels, series[region][year]) if v > 0]
                    f.write("\n".join(lines) + ("\n" if lines else ""))
                    n += len(lines)
        print(f"written: {outfile} ({n} entries)")


if __name__ == "__main__":
    main()
