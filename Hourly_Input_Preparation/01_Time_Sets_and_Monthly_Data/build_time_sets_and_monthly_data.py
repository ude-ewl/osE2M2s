"""
Step 01 - Time sets and monthly data

Input:  monthly data of the previous model version (typical-day model with 4 periods of 3 months each):
        power plant availability and transmission capacities (electricity, hydrogen);
        original files of the previous model version incl. 2023, which is dropped
Output: Set Time.inc   8760 hours 'MM-DD hh:00' (start of the hour, CET without daylight saving time, no 29 Feb)
        Set Month.inc  12 calendar months
        monthly files with 12 months: every month gets the value of its old 3-month period
"""

from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN_DIR = HERE / "Input"
OUT_DIR = HERE / "Output_Inc"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# old periods: each label stands for 3 months
PERIOD = {"Nov": "Nov", "Dec": "Nov", "Jan": "Nov", "Feb": "Feb", "Mar": "Feb", "Apr": "Feb",
          "May": "May", "Jun": "May", "Jul": "May", "Aug": "Aug", "Sep": "Aug", "Oct": "Aug"}

# (file name, GAMS declaration, position of the month in the key)
MONTH_FILES = [
    ("Par Availability Exist.inc", "availability(power_plant, month)", 1),
    ("Par Availability New.inc", "availability(power_plant, month)", 1),
    ("Par Trans_Cap_m.inc", "btrans_cap(zone, zzone, byear, month)", 3),
    ("Par Trans_Cap_m H2.inc", "btrans_cap_h2(zone, zzone, byear, month)", 3),
]


def read_inc(path):
    """'a.b.c=value' lines -> list of (key tuple, value string)"""
    data = []
    for line in path.read_text(encoding="latin-1").splitlines():
        line = line.strip()
        if not line or line.startswith("*") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = tuple(k.strip() for k in key.split("."))
        if "2023" in key:   # 2023 is no base year of the hourly model
            continue
        data.append((key, value.strip()))
    return data


def write_time_sets():
    # 8760 time labels in chronological order (the order defines ord(time) in GAMS)
    labels = [f"'{m:02d}-{d:02d} {h:02d}:00'"
              for m, days in enumerate(MONTH_DAYS, start=1) for d in range(1, days + 1) for h in range(24)]
    (OUT_DIR / "Set Time.inc").write_text("\n".join(labels) + "\n", encoding="utf-8", newline="\n")
    (OUT_DIR / "Set Month.inc").write_text("\n".join(MONTHS), encoding="utf-8", newline="\n")
    print(f"Set Time.inc  {len(labels)} hours | Set Month.inc  {len(MONTHS)} months")


def convert_monthly(name, declaration, month_pos):
    series = defaultdict(dict)   # key without month -> {old period: value}
    for key, value in read_inc(IN_DIR / name):
        series[key[:month_pos] + key[month_pos + 1:]][key[month_pos]] = value

    lines = ["* E2M2s input data - 8760h format",
             f"* parameter: {declaration}",
             "* missing entries = 0",
             "* converted from the typical-day data of the previous model version - value of the old 3-month period"]
    for rest in sorted(series):
        for month in MONTHS:
            # every month takes the value of its old 3-month period
            value = series[rest].get(PERIOD[month])
            if value is None or float(value) == 0:
                continue
            lines.append(".".join(rest[:month_pos] + (month,) + rest[month_pos:]) + "=" + value)
    (OUT_DIR / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{name:30s} {len(lines) - 4:6d} entries")


def main():
    OUT_DIR.mkdir(exist_ok=True)
    write_time_sets()
    for name, declaration, month_pos in MONTH_FILES:
        convert_monthly(name, declaration, month_pos)


if __name__ == "__main__":
    main()
