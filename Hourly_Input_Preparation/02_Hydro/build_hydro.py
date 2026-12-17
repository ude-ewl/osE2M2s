"""
Step 02 - Hydro

Input:  hydro data of the previous model version (typical-day model: 56 time steps per year, 96 scenario
        nodes with probabilities, 4 periods of 3 months each):
        run-of-river inflow, inflow of annual storage plants, monthly fill level limits of the storage plants;
        original files of the previous model version incl. 2023, which is dropped
Output: Par b_inflow_run_river.inc     hourly run-of-river inflow (8760 h, input of step 11)
        Par inflow_annual_storage.inc  hourly inflow of annual storage plants (8760 h)
        Par fl_Ratio_Max.inc / Par fl_Ratio_Min.inc   fill level limits for the 12 calendar months
"""

from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN_DIR = HERE / "Input"
OUT_DIR = HERE / "Output_Inc"

# weekday of the first day of the year (1 = Monday ... 7 = Sunday)
FIRST_WEEKDAY = 1

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# old periods: each label stands for 3 months
PERIOD = {"Nov": "Nov", "Dec": "Nov", "Jan": "Nov", "Feb": "Feb", "Mar": "Feb", "Apr": "Feb",
          "May": "May", "Jun": "May", "Jul": "May", "Aug": "Aug", "Sep": "Aug", "Oct": "Aug"}

# old blocks of hours, named by their first hour of the day (1 ... 24)
BLOCK = {h: start for start, hours in {"01": range(1, 7), "07": range(7, 12), "12": [12], "13": range(13, 16),
                                       "16": range(16, 19), "19": range(19, 22), "22": range(22, 25)}.items()
         for h in hours}

# fill level limits: old values hold at the end of a period (Nov -> end of Jan, Feb -> end of Apr, ...),
# months in between are interpolated linearly
FL_WEIGHT = {"Jan": {"Nov": 1}, "Feb": {"Nov": 2 / 3, "Feb": 1 / 3}, "Mar": {"Nov": 1 / 3, "Feb": 2 / 3},
             "Apr": {"Feb": 1}, "May": {"Feb": 2 / 3, "May": 1 / 3}, "Jun": {"Feb": 1 / 3, "May": 2 / 3},
             "Jul": {"May": 1}, "Aug": {"May": 2 / 3, "Aug": 1 / 3}, "Sep": {"May": 1 / 3, "Aug": 2 / 3},
             "Oct": {"Aug": 1}, "Nov": {"Aug": 2 / 3, "Nov": 1 / 3}, "Dec": {"Aug": 1 / 3, "Nov": 2 / 3}}

TIME_NOTE = ("* time: 'MM-DD hh:mm' = start of the hour, '01-01 00:00' = 1 January 00:00-01:00 ... "
             "'12-31 23:00' = 31 December 23:00-24:00 (8760 hours, no leap year, no daylight saving time)")

# (file name, GAMS declaration, position of node and old time step in the input key)
HOURLY_FILES = [
    ("Par b_inflow_run_river.inc", "b_inflow_run_river(byear, time, power_plant, bregio)", 1, 2),
    ("Par inflow_annual_storage.inc", "b_inflow_annual_storage(byear, time, power_plant, bregio)", 1, 2),
]
MONTH_FILES = [
    ("Par fl_Ratio_Max.inc", "fl_ratio_max(bregio, month)"),
    ("Par fl_Ratio_Min.inc", "fl_ratio_min(bregio, month)"),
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


def calendar():
    """(time label, old time step) for all 8760 hours, e.g. ("'01-01 00:00'", "We01Nov")"""
    result, day = [], 0
    for m, days in enumerate(MONTH_DAYS, start=1):
        for d in range(1, days + 1):
            weekday = (day + FIRST_WEEKDAY - 1) % 7 + 1
            day_type = "Wo" if weekday >= 6 else "We"   # Wo = weekend, We = working day
            for hour in range(1, 25):
                result.append((f"'{m:02d}-{d:02d} {hour - 1:02d}:00'", f"{day_type}{BLOCK[hour]}{PERIOD[MONTHS[m - 1]]}"))
            day += 1
    return result


def write(name, declaration, lines, hourly, method):
    head = ["* E2M2s input data - 8760h format", f"* parameter: {declaration}", "* missing entries = 0"]
    head += [TIME_NOTE] if hourly else []
    head += [f"* converted from the typical-day data of the previous model version - {method}"]
    (OUT_DIR / name).write_text("\n".join(head + lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{name:32s} {len(lines):8d} entries")


def convert_hourly(name, declaration, node_pos, time_pos, prob, cal):
    # 1) probability-weighted mean over the scenario nodes per old time step
    acc = defaultdict(float)
    for key, value in read_inc(IN_DIR / name):
        rest = tuple(k for i, k in enumerate(key) if i not in (node_pos, time_pos))   # (year, plant, region)
        acc[(rest, key[time_pos])] += prob[(key[0], key[node_pos])] * float(value)
    series = defaultdict(dict)
    for (rest, t_old), value in acc.items():
        series[rest][t_old] = f"{value:.6g}"

    # 2) step profile: every hour of the year gets the value of its old time step
    lines = []
    for rest in sorted(series):
        for t_new, t_old in cal:
            value = series[rest].get(t_old)
            if value is not None and float(value) != 0:
                lines.append(".".join((rest[0], t_new) + rest[1:]) + "=" + value)
    write(name, declaration, lines, True, "step profile of the probability-weighted mean over the scenario nodes")


def convert_monthly(name, declaration):
    series = defaultdict(dict)   # region -> {old period: value}
    for key, value in read_inc(IN_DIR / name):
        series[key[0]][key[1]] = value
    lines = []
    for region in sorted(series):
        for month in MONTHS:
            value = sum(w * float(series[region].get(p, 0)) for p, w in FL_WEIGHT[month].items())
            if value != 0:
                lines.append(f"{region}.{month}={value:.6g}")
    write(name, declaration, lines, False, "end-of-month value, linear between the old period-end values")


def main():
    OUT_DIR.mkdir(exist_ok=True)
    cal = calendar()
    prob = {(k[0], k[1]): float(v) for k, v in read_inc(IN_DIR / "Par prob_node.inc")}   # probability per node
    for name, declaration, node_pos, time_pos in HOURLY_FILES:
        convert_hourly(name, declaration, node_pos, time_pos, prob, cal)
    for name, declaration in MONTH_FILES:
        convert_monthly(name, declaration)


if __name__ == "__main__":
    main()
