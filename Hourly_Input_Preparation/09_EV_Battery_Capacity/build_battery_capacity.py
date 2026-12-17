"""
Step 09 - EV battery capacity

Input:  storage capacities of the previous model version (original file Par fill_level_max Exist.inc, incl. 2023
        which is dropped). There, the battery capacity per car of the EV clusters (EmobCluster1-12) rises from
        87.3 kWh (2023) to 120 kWh (2050)
Output: the same file with 87.3 kWh per car in all years:
        new EV storage capacity = old EV storage capacity x 87.27 kWh / old kWh per car of the year
        (number of cars and driving demand unchanged, all other storage capacities unchanged)
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
IN_DIR = HERE / "Input"
OUT_DIR = HERE / "Output_Inc"
NAME = "Par fill_level_max Exist.inc"

# battery capacity per car [kWh] in the previous model version (storage capacity / number of cars)
KWH_OLD = {"2030": 95.75782739, "2035": 101.8177733, "2040": 107.8787419, "2045": 113.9393546, "2050": 120.0000594}
KWH_NEW = 87.27272939   # value of the first year of the previous model version, kept for all years


def main():
    OUT_DIR.mkdir(exist_ok=True)
    out, old_sum, new_sum = [], {}, {}
    for line in (IN_DIR / NAME).read_text(encoding="latin-1").splitlines():
        key, value = line.split("=", 1)
        year, plant = key.split(".")[:2]
        if year == "2023":   # 2023 is no base year of the hourly model
            continue
        if plant.startswith("EmobCluster"):
            new = float(value) * KWH_NEW / KWH_OLD[year]
            old_sum[year] = old_sum.get(year, 0.0) + float(value)
            new_sum[year] = new_sum.get(year, 0.0) + new
            line = f"{key}={new:.4f}"
        out.append(line)
    (OUT_DIR / NAME).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print("EV storage capacity Europe [GWh]:   old    new")
    for year in sorted(old_sum):
        print(f"  {year}: {old_sum[year] / 1e3:10.0f} {new_sum[year] / 1e3:6.0f}")


if __name__ == "__main__":
    main()
