"""Hourly hydrogen demand per zone: constant power of the type-day version written to all 8760 hours.

Input:  Par demand.inc of the previous model version (original file incl. 2023, all commodities);
        only the h2 entries of the base years 2030-2050 are used
"""
from pathlib import Path
import sys

STEP_DIR = Path(__file__).resolve().parent
IN_FILE = STEP_DIR / "Input" / "Par demand.inc"   # byear.segment.zone.commodity = MW
OUT_DIR = STEP_DIR / "Output_Inc"
OUT_FILE = OUT_DIR / "Par demand_h2.inc"
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def model_labels():
    return [f"'{m:02d}-{d:02d} {h:02d}:00'" for m, nd in enumerate(MONTH_DAYS, start=1)
            for d in range(1, nd + 1) for h in range(24)]


def main():
    OUT_DIR.mkdir(exist_ok=True)
    data = {}
    for line in open(IN_FILE, encoding="latin-1"):
        if line.startswith("*") or "=" not in line:
            continue
        key, value = line.strip().rsplit("=", 1)
        year, segment, zone, commodity = key.split(".")
        if commodity != "h2" or year == "2023":   # only hydrogen, 2023 is no base year of the hourly model
            continue
        data.setdefault((year, zone), {})[segment] = value.strip()

    labels = model_labels()
    n = 0
    with open(OUT_FILE, "w", encoding="utf-8", newline="\n") as f:
        for (year, zone), values in sorted(data.items()):
            # the type-day value is the same in all segments -> the same value in every hour
            if len({float(v) for v in values.values()}) != 1:
                sys.exit(f"ERROR: {year} {zone}: h2 demand differs between the type-day segments")
            value = next(iter(values.values()))
            if float(value) == 0:
                continue
            f.write("".join(f"{year}.{lab}.{zone}.h2={value}\n" for lab in labels))
            n += len(labels)
    print(f"written: {OUT_FILE.name} ({n} entries)")


if __name__ == "__main__":
    main()
