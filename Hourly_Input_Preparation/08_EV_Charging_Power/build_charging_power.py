"""
Step 08 - EV charging power

Input:  installed capacities of the previous model version (original files Par Cap_Ref Exist.inc and the variants
        with 50 GW / 100 GW extra batteries, incl. 2023 which is dropped), where every EV cluster
        (EmobCluster1-12) has 19 kW per car
        home_charging_power_kW.csv: home charging power per market area and year (Supplementary Table)
Output: the same capacity files with the charging power of each market area:
        new EV capacity = old EV capacity x charging power [kW] / 19 kW (all other capacities unchanged)
"""

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN_DIR = HERE / "Input"
OUT_DIR = HERE / "Output_Inc"
FILES = ["Par Cap_Ref Exist.inc", "Par Cap_Ref Exist_50GWBAT.inc", "Par Cap_Ref Exist_100GWBAT.inc"]
OLD_KW = 19.0       # charging power per car in the previous model version


def read_charging_power():
    """(zone, year) -> charging power in kW"""
    with open(IN_DIR / "home_charging_power_kW.csv", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    years = rows[0][1:]
    return {(r[0], y): float(v) for r in rows[1:] for y, v in zip(years, r[1:])}


def main():
    kw = read_charging_power()
    OUT_DIR.mkdir(exist_ok=True)
    for name in FILES:
        out, ev_old, ev_new = [], 0.0, 0.0
        for line in (IN_DIR / name).read_text(encoding="latin-1").splitlines():
            key, value = line.split("=", 1)
            plant, region, year = key.split(".")
            if year == "2023":   # 2023 is no base year of the hourly model
                continue
            if plant.startswith("EmobCluster"):
                # EV cluster: region A_<country>_NoHeat belongs to market area R_<country>
                new = float(value) * kw[("R_" + region.split("_")[1], year)] / OLD_KW
                ev_old += float(value)
                ev_new += new
                line = f"{key}={new:.4f}"
            out.append(line)
        (OUT_DIR / name).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
        print(f"{name:32s} EV capacity 2030-2050 (sum of all years): {ev_old / 1e3:8.0f} GW -> {ev_new / 1e3:8.0f} GW")


if __name__ == "__main__":
    main()
