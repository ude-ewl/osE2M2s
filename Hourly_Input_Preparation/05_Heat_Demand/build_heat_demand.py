"""Hourly district heating demand per heat region: When2Heat profile 2012 x annual heat demand.

Input:  When2Heat (shape); original files of the previous model version incl. 2023, which is dropped
        (annual demand): Par demand.inc, Par Freq_Time.inc, Par hour_resolution.inc
"""
from collections import defaultdict
from pathlib import Path

import pandas as pd

STEP_DIR = Path(__file__).resolve().parent
IN_DIR = STEP_DIR / "Input"
OUT_DIR = STEP_DIR / "Output_Inc"
W2H_FILE = IN_DIR / "when2heat_2012_utc.csv"            # When2Heat (OPSD 2023-07-27), used columns of 2012, UTC
DEMAND_FILE = IN_DIR / "Par demand.inc"                  # previous model version: MW per time step
OUT_FILE = OUT_DIR / "Par demand_heat.inc"
CLIMATE_YEAR = 2012
UTC_OFFSET = 1                                           # model time = CET without daylight saving time

# Switzerland has only normalised profiles per component -> weighted with the annual amounts of Austria
COMPONENTS = ["space_SFH", "space_MFH", "space_COM", "water_SFH", "water_MFH", "water_COM"]
CH_WEIGHTS_FROM = "AT"

# model heat region -> When2Heat country
REGION_COUNTRY = {
    "A_DE_1": "DE", "DH_DE_Heatpump_All": "DE",
    "DH_AT_Graz": "AT", "DH_AT_Linz": "AT", "DH_AT_Remaining": "AT", "DH_AT_Wien": "AT",
    "DH_BE_All": "BE", "DH_CH_All": "CH", "DH_DKE_All": "DK", "DH_DKW_All": "DK",
    "DH_FR_All": "FR", "DH_LU_All": "LU",
    "DH_NL_Geleen": "NL", "DH_NL_Remaining": "NL", "DH_NL_Rotterdam": "NL",
    "DH_PL_All": "PL",
}
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def model_labels():
    return [f"'{m:02d}-{d:02d} {h:02d}:00'" for m, nd in enumerate(MONTH_DAYS, start=1)
            for d in range(1, nd + 1) for h in range(24)]


def read_when2heat():
    """heat demand columns in CET, 8760 hours (29 February removed)"""
    df = pd.read_csv(W2H_FILE, header=[0, 1, 2], index_col=0, float_precision="round_trip")
    # UTC -> CET
    df.index = pd.to_datetime(df.index, format="%Y-%m-%dT%H:%M:%SZ") + pd.to_timedelta(UTC_OFFSET, unit="h")
    # When2Heat misses the hour at the end of daylight saving time -> linear interpolation
    full = pd.date_range(f"{CLIMATE_YEAR}-01-01 00:00", periods=8784, freq="h")
    df = df.reindex(full).interpolate(limit=3)
    return df[~((df.index.month == 2) & (df.index.day == 29))]


def country_profiles(df):
    profiles = {}
    for country in sorted(set(REGION_COUNTRY.values())):
        if (country, "heat_demand", "total") in df.columns:
            part = df[[(country, "heat_demand", "total")]]
        else:
            w = {c: df[(CH_WEIGHTS_FROM, "heat_demand", c)].sum() / 1e6 for c in COMPONENTS}
            part = pd.concat([df[(country, "heat_profile", c)] * w[c] for c in COMPONENTS], axis=1)
        profiles[country] = part.sum(axis=1).values
    return profiles


def annual_demand(commodity):
    """annual demand [MWh] per (base year, heat region) of the previous model version (Par demand.inc):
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
    for (year, time, region, com), v in read(DEMAND_FILE.name):   # byear.time step.heat region.commodity
        if com == commodity and year != "2023":                    # 2023 is no base year of the hourly model
            annual[(year, region)] += v * freq[time] * hres[time]
    return {k: v for k, v in annual.items() if v != 0}


def main():
    OUT_DIR.mkdir(exist_ok=True)
    labels = model_labels()
    profiles = country_profiles(read_when2heat())
    annual = annual_demand("heat")

    n = 0
    with open(OUT_FILE, "w", encoding="utf-8", newline="\n") as f:
        for (year, region), total in sorted(annual.items()):
            p = profiles[REGION_COUNTRY[region]]
            values = p / p.sum() * total                 # hourly shape x annual amount
            lines = [f"{year}.{lab}.{region}.heat={v:.6g}" for lab, v in zip(labels, values) if v > 0]
            f.write("\n".join(lines) + "\n")
            n += len(lines)
    print(f"written: {OUT_FILE.name} ({n} entries)")


if __name__ == "__main__":
    main()
