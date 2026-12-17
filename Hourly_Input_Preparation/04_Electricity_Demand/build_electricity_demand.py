"""Hourly electricity demand per zone: shape of the ENTSO-E load 2012 x annual demand per zone and base year.

Input:  ENTSO-E hourly load (shape); original files of the previous model version incl. 2023, which is dropped
        (annual demand): Par demand.inc, Par Freq_Time.inc, Par hour_resolution.inc
"""
from pathlib import Path
from collections import defaultdict

import openpyxl
import pandas as pd

STEP_DIR = Path(__file__).resolve().parent
IN_DIR = STEP_DIR / "Input"
OUT_DIR = STEP_DIR / "Output_Inc"
ENTSOE_FILE = IN_DIR / "Monthly-hourly-load-values_2006-2015.xlsx"   # ENTSO-E, MW per country, day and hour
DEMAND_FILE = IN_DIR / "Par demand.inc"                              # previous model version: MW per time step
OUT_FILE = OUT_DIR / "Par demand_electricity.inc"
CLIMATE_YEAR = 2012

# model zone -> ENTSO-E countries (summed); other zones use their own code (R_AT -> AT)
ZONE_COUNTRIES = {
    "R_UK": ["GB", "NI"],
    "R_EL": ["GR"],
    "R_DKW": ["DK"],          # Denmark is not split in the ENTSO-E data
    "R_DKE": ["DK"],
    "R_AL": ["ME"],           # Albania is missing -> profile of Montenegro
}


def model_index():
    """8760 hours of 2012 without 29 February and their model labels 'MM-DD hh:mm'"""
    idx = pd.date_range(f"{CLIMATE_YEAR}-01-01 00:00", f"{CLIMATE_YEAR}-12-31 23:00", freq="h")
    idx = idx[~((idx.month == 2) & (idx.day == 29))]
    return idx, [t.strftime("%m-%d %H:%M") for t in idx]


def read_entsoe():
    """hourly load per country in CET without daylight saving time, scaled to 100 % coverage"""
    ws = openpyxl.load_workbook(ENTSOE_FILE, read_only=True).worksheets[0]
    data = defaultdict(dict)
    header_found = False
    for r in ws.iter_rows(values_only=True):
        if not header_found:
            header_found = r[0] == "Country"
            continue
        if r[1] != CLIMATE_YEAR:
            continue
        country, month, day, cov = r[0], r[2], r[3], r[4] or 100
        for hour, v in enumerate(r[5:29]):
            if v is None:
                continue
            # ENTSO-E reports local clock time with daylight saving time -> shift summer hours by -1 h
            local = pd.Timestamp(CLIMATE_YEAR, month, day, hour).tz_localize(
                "Europe/Berlin", ambiguous=True, nonexistent="NaT")
            if local is pd.NaT:
                continue
            cet = local.tz_convert("Etc/GMT-1").tz_localize(None)
            data[country][cet] = v * 100.0 / cov

    idx_full = pd.date_range(f"{CLIMATE_YEAR}-01-01 00:00", f"{CLIMATE_YEAR}-12-31 23:00", freq="h")
    idx, labels = model_index()
    df = pd.DataFrame(index=idx_full)
    for country, values in sorted(data.items()):
        s = pd.Series(values).reindex(idx_full)
        if s.isna().sum() > 48:                 # countries with large gaps are not used
            continue
        df[country] = s.interpolate(limit_direction="both")   # fills the hour lost at the end of DST
    df = df.loc[idx]
    df.index = labels
    return df


def annual_demand(commodity):
    """annual demand [MWh] per (base year, zone) of the previous model version (Par demand.inc):
    sum over the time steps of demand [MW] x frequency of the time step (days) x hours of the time step"""
    def read(name):
        for line in (IN_DIR / name).read_text(encoding="latin-1").splitlines():
            line = line.strip()
            if line and not line.startswith("*") and "=" in line:
                key, value = line.split("=", 1)
                yield tuple(k.strip() for k in key.split(".")), float(value)
    freq = {k[0]: v for k, v in read("Par Freq_Time.inc")}
    hres = {k[0]: v for k, v in read("Par hour_resolution.inc")}
    annual = defaultdict(float)
    for (year, time, region, com), v in read(DEMAND_FILE.name):   # byear.time step.zone.commodity
        if com == commodity and year != "2023":                    # 2023 is no base year of the hourly model
            annual[(year, region)] += v * freq[time] * hres[time]
    return {k: v for k, v in annual.items()}


def main():
    OUT_DIR.mkdir(exist_ok=True)
    load = read_entsoe()
    annual = annual_demand("electricity")

    # normalised hourly shape per zone (sum = 1)
    shape = {}
    for zone in sorted({z for _, z in annual}):
        s = load[ZONE_COUNTRIES.get(zone, [zone[2:]])].sum(axis=1)
        shape[zone] = (s / s.sum()).to_dict()

    n = 0
    with open(OUT_FILE, "w", newline="\n") as f:
        for byear in sorted({y for y, _ in annual}):
            for time in load.index:
                for zone in sorted(shape):
                    f.write(f"{byear}.'{time}'.{zone}.electricity={annual[(byear, zone)] * shape[zone][time]:.4f}\n")
                    n += 1
    print(f"written: {OUT_FILE.name} ({n} entries)")


if __name__ == "__main__":
    main()
