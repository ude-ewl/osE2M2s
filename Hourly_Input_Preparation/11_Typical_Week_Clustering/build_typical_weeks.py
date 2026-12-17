"""Selection of typical weeks (tw) for the hourly E2M2s and scaling of the time series to these weeks.

Per base year: the 51 complete weeks of 2012 are grouped by their hourly residual load (Ward clustering),
each group is represented by one real week, and three extreme weeks (weight 1) are added. Inside the
selected weeks the time series are scaled so that weight x values = annual value of the 8760 h data.

Input:  time series and capacities of steps 02 to 08 (read from their Output_Inc folders),
        Set heatRegions_in_zone.inc (folder Input)
"""
from pathlib import Path
import datetime as dt
import sys

import numpy as np

STEP_DIR = Path(__file__).resolve().parent
IN_DIR = STEP_DIR / "Input"
OUT_DIR = STEP_DIR / "Output_Inc"
EVAL_DIR = STEP_DIR / "Output_Evaluation"

YEARS = ["2030", "2035", "2040", "2045", "2050"]
N_TW = 6                                   # number of typical weeks used in the model (+ extreme weeks)
N_COMPARE = [2, 3, 4, 6]                   # numbers of typical weeks compared in the evaluation (Figure 8)
HEAT_WEIGHT = 0.5                          # weight of the heat demand compared to the residual load
INCLUDE_ROR = True                         # run of river is subtracted in the residual load
START_ANY_DAY = True                       # a typical week may start on any weekday
EXTREMES = ["energy", "peak", "summer_peak"]
LEVEL_WEIGHT = 5.0                         # weight of similar weekly amounts when choosing the representative week
CLIMATE_YEAR = 2012

# preparation step that creates each input file (folder Output_Inc of the step)
SOURCE_STEP = {
    "Par b_inflow_run_river.inc": "02_Hydro",
    "Par PV.inc": "03_Wind_PV_Profiles",
    "Par wind_onshore.inc": "03_Wind_PV_Profiles",
    "Par wind_offshore.inc": "03_Wind_PV_Profiles",
    "Par demand_electricity.inc": "04_Electricity_Demand",
    "Par demand_heat.inc": "05_Heat_Demand",
    "Par demand_h2.inc": "06_Hydrogen_Demand",
    "Par iDemandEmob.inc": "07_EV_Profiles",
    "Par Cap_Ref Exist.inc": "08_EV_Charging_Power",
}

# scaled time series: output file, input files, order of the key
SCALED_FILES = [
    ("Par demand_tw.inc", ["Par demand_electricity.inc", "Par demand_heat.inc", "Par demand_h2.inc"],
     ["byear", "time", "x", "x"]),
    ("Par wind_onshore_tw.inc", ["Par wind_onshore.inc"], ["byear", "x", "time"]),
    ("Par wind_offshore_tw.inc", ["Par wind_offshore.inc"], ["byear", "x", "time"]),
    ("Par PV_tw.inc", ["Par PV.inc"], ["byear", "x", "time"]),
    ("Par b_inflow_run_river_tw.inc", ["Par b_inflow_run_river.inc"], ["byear", "time", "x", "x"]),
    ("Par iDemandEmob_tw.inc", ["Par iDemandEmob.inc"], ["time", "x", "byear"]),
]

MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
VRE = {"WIND_ON": ("Par wind_onshore.inc", "onshore"), "WIND_OFF": ("Par wind_offshore.inc", "offshore"),
       "SUN": ("Par PV.inc", "pv")}


def calendar():
    labels, days = [], []
    for m, nd in enumerate(MONTH_DAYS, start=1):
        for d in range(1, nd + 1):
            days.append(dt.date(CLIMATE_YEAR, m, d))
            labels += [f"'{m:02d}-{d:02d} {h:02d}:00'" for h in range(24)]
    return labels, days


LABELS, DAYS = calendar()
POS = {lab: i for i, lab in enumerate(LABELS)}


def lines(name):
    path = STEP_DIR.parent / SOURCE_STEP[name] / "Output_Inc" / name
    if not path.exists():
        sys.exit(f"ERROR: {name} not found, run step {SOURCE_STEP[name]} first")
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.startswith("*") or "=" not in line:
            continue
        key, value = line.rsplit("=", 1)
        yield key.strip(), float(value)


def date_str(d):
    return f"{['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][DAYS[d].weekday()]} {DAYS[d].strftime('%d %b')}"


# ------------------------------------------------------------------------------------------------
# input data per zone
# ------------------------------------------------------------------------------------------------
def read_inputs():
    zone_of = {}
    for line in open(IN_DIR / "Set heatRegions_in_zone.inc", encoding="utf-8"):
        s = line.strip()
        if s and not s.startswith("*") and "." in s:
            hr, z = s.split(".")
            zone_of[hr] = z
    zones = sorted(set(zone_of.values()))
    zi = {z: i for i, z in enumerate(zones)}
    yi = {y: i for i, y in enumerate(YEARS)}
    shape = (len(YEARS), len(zones), 8760)

    demand = np.zeros(shape)
    for key, v in lines("Par demand_electricity.inc"):
        year, time, zone, _ = key.split(".")
        if year in yi and zone in zi:
            demand[yi[year], zi[zone], POS[time]] += v

    # wind and PV generation = capacity factor x installed capacity of the base year (bcap_ref)
    cap = {t: np.zeros((len(YEARS), len(zones))) for t in VRE}
    for key, v in lines("Par Cap_Ref Exist.inc"):
        plant, hr, year = key.split(".")
        t = next((t for t in VRE if plant == t or plant.startswith(t + "_f")), None)
        if t and year in yi and hr in zone_of:
            cap[t][yi[year], zi[zone_of[hr]]] += v
    gen = {}
    for t, (fn, name) in VRE.items():
        cf = np.zeros(shape)
        for key, v in lines(fn):
            year, hr, time = key.split(".")
            if year in yi and hr in zone_of:
                cf[yi[year], zi[zone_of[hr]], POS[time]] = v
        gen[name] = cf * cap[t][:, :, None]

    ror = np.zeros(shape)
    if INCLUDE_ROR:
        for key, v in lines("Par b_inflow_run_river.inc"):
            year, time, _, hr = key.split(".")
            if year in yi and hr in zone_of:
                ror[yi[year], zi[zone_of[hr]], POS[time]] += v

    heat = np.zeros(shape)
    for key, v in lines("Par demand_heat.inc"):
        year, time, hr, _ = key.split(".")
        if year in yi and hr in zone_of:
            heat[yi[year], zi[zone_of[hr]], POS[time]] += v

    return {"zones": zones, "demand": demand, "gen": gen, "ror": ror, "heat": heat}


def residual_load(d, yi):
    return d["demand"][yi] - d["gen"]["onshore"][yi] - d["gen"]["offshore"][yi] - d["gen"]["pv"][yi] - d["ror"][yi]


# ------------------------------------------------------------------------------------------------
# selection of the typical weeks
# ------------------------------------------------------------------------------------------------
def calendar_weeks():
    """first day of the 51 complete weeks Monday - Sunday"""
    return [d for d in range(len(DAYS) - 6) if DAYS[d].weekday() == 0 and (DAYS[d + 6] - DAYS[d]).days == 6]


def candidate_periods():
    """first day of all 7-day periods that may become a typical week"""
    return [d for d in range(len(DAYS) - 6) if (DAYS[d + 6] - DAYS[d]).days == 6
            and (START_ANY_DAY or DAYS[d].weekday() == 0)]


def week_profiles(d, yi):
    """hourly profile of every 7-day period used for the clustering: residual load per zone
    (relative to the mean demand, weighted with the demand share) and heat demand"""
    dem = d["demand"][yi]
    mean_d = dem.mean(axis=1)
    share = mean_d / mean_d.sum()
    parts = [residual_load(d, yi) / np.where(mean_d > 0, mean_d, 1)[:, None] * np.sqrt(share)[:, None]]
    if HEAT_WEIGHT > 0:
        h = d["heat"][yi]
        mean_h = h.mean(axis=1)
        if mean_h.sum() > 0:
            hs = mean_h / mean_h.sum()
            parts.append(HEAT_WEIGHT * h / np.where(mean_h > 0, mean_h, 1)[:, None] * np.sqrt(hs)[:, None])
    series = np.vstack(parts)
    return np.stack([series[:, s * 24:(s + 7) * 24].ravel() for s in range(len(DAYS) - 6)])


def week_levels(d, yi):
    """weekly amounts of demand, wind, PV and heat per zone (1 = average week)"""
    parts = []
    for series in (d["demand"][yi], d["gen"]["onshore"][yi], d["gen"]["offshore"][yi], d["gen"]["pv"][yi],
                   d["heat"][yi]):
        total = series.sum(axis=1)
        if total.sum() <= 0:
            continue
        csum = np.concatenate([np.zeros((series.shape[0], 1)), np.cumsum(series, axis=1)], axis=1)
        starts = np.arange(len(DAYS) - 6) * 24
        week = csum[:, starts + 168] - csum[:, starts]
        avg_week = np.where(total > 0, total * 168 / 8760, 1)
        parts.append((week / avg_week[:, None]) * np.sqrt(total / total.sum())[:, None])
    return np.vstack(parts).T


def group_weeks(x, n):
    """Ward clustering: always join the two groups whose joining increases the within-group variance least"""
    groups = {i: [i] for i in range(len(x))}
    mean = {i: x[i].copy() for i in range(len(x))}
    while len(groups) > n:
        keys = list(groups)
        best = None
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                na, nb = len(groups[a]), len(groups[b])
                cost = na * nb / (na + nb) * np.sum((mean[a] - mean[b]) ** 2)
                if best is None or cost < best[0]:
                    best = (cost, a, b)
        _, a, b = best
        na, nb = len(groups[a]), len(groups[b])
        mean[a] = (mean[a] * na + mean[b] * nb) / (na + nb)
        groups[a] += groups.pop(b)
        mean.pop(b)
    return list(groups.values())


def select_weeks(d, yi, n, prof, levels):
    weeks = calendar_weeks()
    cand = candidate_periods()
    system = residual_load(d, yi).sum(axis=0)                     # residual load of all zones [MW]
    energy = {s: system[s * 24:(s + 7) * 24].sum() for s in cand}

    extremes = []

    def add_week_around(kind, hour, score):
        """7-day period containing the hour (best score, no overlap with other extreme weeks)"""
        day = hour // 24
        if any(s <= day <= s + 6 for _, s in extremes):
            return
        with_day = [s for s in cand if s <= day <= s + 6
                    and not any(set(range(s, s + 7)) & set(range(e, e + 7)) for _, e in extremes)]
        if with_day:
            extremes.append((kind, max(with_day, key=score.get)))

    # extreme weeks: largest residual load in total, highest residual load hour, highest summer demand hour
    if "energy" in EXTREMES:
        extremes.append(("extreme week energy", max(energy, key=energy.get)))
    if "peak" in EXTREMES:
        add_week_around("extreme week peak", int(system.argmax()), energy)
    if "summer_peak" in EXTREMES:
        load = d["demand"][yi].sum(axis=0)
        summer = np.array([DAYS[h // 24].month in (6, 7, 8) for h in range(8760)])
        load_week = {s: load[s * 24:(s + 7) * 24].sum() for s in cand}
        add_week_around("extreme week summer peak", int(np.argmax(np.where(summer, load, -np.inf))), load_week)

    groups = [{"members": [weeks[i] for i in m], "n": float(len(m))} for m in group_weeks(prof[weeks], n)]
    for _, ext in extremes:                                       # an extreme week replaces one week of its group
        best = max(groups, key=lambda g: max(len(set(range(w, w + 7)) & set(range(ext, ext + 7)))
                                             for w in g["members"]))
        best["n"] -= 1

    chosen = [{"start": s, "n": 1.0, "members": [], "kind": kind} for kind, s in extremes]
    used = set(h for _, s in extremes for h in range(s, s + 7))
    for g in sorted(groups, key=lambda g: -g["n"]):
        if g["n"] <= 0:
            continue
        # representative week: closest to the group mean (hourly profile and weekly amounts)
        mean = prof[g["members"]].mean(axis=0)
        free = [s for s in cand if not (set(range(s, s + 7)) & used)]
        d_prof = np.array([np.sum((prof[s] - mean) ** 2) for s in free])
        score = d_prof / np.median(d_prof)
        if levels is not None and LEVEL_WEIGHT > 0:
            lmean = levels[g["members"]].mean(axis=0)
            d_lev = np.array([np.sum((levels[s] - lmean) ** 2) for s in free])
            score = score + LEVEL_WEIGHT * d_lev / np.median(d_lev)
        s = free[int(np.argmin(score))]
        used |= set(range(s, s + 7))
        chosen.append({"start": s, "n": g["n"], "members": g["members"], "kind": "typical week"})

    # weights: number of represented weeks, scaled so that all weights x 168 h = 8760 h
    scale = 365 / 7 / sum(c["n"] for c in chosen)
    chosen.sort(key=lambda c: c["start"])
    n_tw = n_ex = 0
    for c in chosen:
        c["weight"] = c["n"] * scale
        if c["kind"].startswith("extreme"):
            n_ex += 1
            c["name"] = f"ex{n_ex}"
        else:
            n_tw += 1
            c["name"] = f"tw{n_tw}"
    return chosen


def hour_map(chosen, prof):
    """model hour for every hour of the year (same weekday and hour of the week that represents the day)"""
    rep = [None] * len(DAYS)
    for c in chosen:
        for k in range(7):
            rep[c["start"] + k] = c
    for c in chosen:
        for m in c["members"]:
            for k in range(7):
                if rep[m + k] is None:
                    rep[m + k] = c
    for w in calendar_weeks():
        if any(rep[w + k] is None for k in range(7)):
            best = min(chosen, key=lambda c: np.sum((prof[w] - prof[c["start"]]) ** 2))
            for k in range(7):
                if rep[w + k] is None:
                    rep[w + k] = best
    assigned = [x for x in range(len(DAYS)) if rep[x] is not None]
    for day in range(len(DAYS)):
        if rep[day] is None:
            rep[day] = rep[min(assigned, key=lambda x: abs(x - day))]
    pairs = []
    for day, c in enumerate(rep):
        k = next(k for k in range(7) if DAYS[c["start"] + k].weekday() == DAYS[day].weekday())
        pairs += [(day * 24 + h, (c["start"] + k) * 24 + h) for h in range(24)]
    return pairs


def hour_weights(chosen):
    w = np.zeros(8760)
    for c in chosen:
        w[c["start"] * 24:(c["start"] + 7) * 24] = c["weight"]
    return w


# ------------------------------------------------------------------------------------------------
# scaling
# ------------------------------------------------------------------------------------------------
def scale_factor(values, w, annual, cap):
    """factor so that sum(w * min(values * f, cap)) = annual"""
    current = (w * values).sum()
    if current <= 0 or annual <= 0:
        return 1.0
    f = annual / current
    for _ in range(200):
        x = np.minimum(values * f, cap)
        s = (w * x).sum()
        if abs(s - annual) <= 1e-9 * annual:
            break
        f *= annual / s
        if np.all((values <= 0) | (values * f >= cap)):
            break
    return f


def scale_zone(series, w):
    out = series.copy()
    for z in range(series.shape[0]):
        limit = series[z].max()
        out[z] = np.minimum(series[z] * scale_factor(series[z], w, series[z].sum(), limit), limit)
    return out


def write_scaled_files(selection):
    """time series of the typical-week hours, scaled to the annual values (limit: annual peak of the series)"""
    weights = {y: hour_weights(c) for y, c in selection.items()}
    stats = []
    for out_name, in_names, order in SCALED_FILES:
        iy, it = order.index("byear"), order.index("time")
        series = {}
        for name in in_names:
            for key, v in lines(name):
                parts = key.split(".")
                year = parts[iy]
                if year not in weights:
                    continue
                group = tuple(p for i, p in enumerate(parts) if i not in (iy, it))
                series.setdefault((year, group), np.zeros(8760))[POS[parts[it]]] = v
        per_year = {}
        with open(OUT_DIR / out_name, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"* {', '.join(in_names)} scaled to the typical weeks (build_typical_weeks.py): only the hours of the\n")
            f.write("* typical weeks; weight (freq_time) x value summed over these hours = annual value of the 8760 h data\n")
            for (year, group), a in sorted(series.items()):
                w = weights[year]
                limit = a.max()
                fac = scale_factor(a, w, a.sum(), limit)
                x = np.minimum(a * fac, limit)
                st = per_year.setdefault(year, {"fmin": np.inf, "fmax": -np.inf, "annual": 0.0, "before": 0.0})
                if a.sum() > 0:
                    st["fmin"], st["fmax"] = min(st["fmin"], fac), max(st["fmax"], fac)
                st["annual"] += a.sum()
                st["before"] += (w * a).sum()
                for h in np.where((w > 0) & (x != 0))[0]:
                    parts, rest = [], iter(group)
                    for i in range(len(order)):
                        parts.append(year if i == iy else LABELS[h] if i == it else next(rest))
                    f.write(f"{'.'.join(parts)}={x[h]:.7g}\n")
        stats += [{"file": out_name, "year": y, **st} for y, st in per_year.items()]
        print(f"written: {out_name}")
    return stats


# ------------------------------------------------------------------------------------------------
# evaluation
# ------------------------------------------------------------------------------------------------
def duration_curve(values, weights, n=8760):
    order = np.argsort(-values)
    v, w = values[order], weights[order]
    edges = np.cumsum(w) / w.sum() * n
    return v[np.searchsorted(edges, np.arange(n) + 0.5).clip(max=len(v) - 1)]


def evaluate(d, yi, chosen):
    """duration curve error of the residual load in % of the mean demand (before and after scaling)"""
    w = hour_weights(chosen)
    idx = np.where(w > 0)[0]
    res = {"weeks in total": len(chosen), "model hours": len(idx)}
    mean_d = d["demand"][yi].sum(axis=0).mean()
    full = np.sort(residual_load(d, yi).sum(axis=0))[::-1]
    names = ("onshore", "offshore", "pv")
    before = {"demand": d["demand"][yi], "ror": d["ror"][yi], **{n: d["gen"][n][yi] for n in names}}
    after = {k: scale_zone(v, w) for k, v in before.items()}
    curves = {}
    for label, s in (("before scaling", before), ("after scaling", after)):
        resid = (s["demand"] - s["onshore"] - s["offshore"] - s["pv"] - s["ror"]).sum(axis=0)
        curves[label] = duration_curve(resid[idx], w[idx])
        res[f"duration curve error {label} [% of mean load]"] = (
            np.sqrt(np.mean((full - curves[label]) ** 2)) / mean_d * 100)
    system = residual_load(d, yi).sum(axis=0)
    res["max residual load year [GW]"] = system.max() / 1e3
    res["max residual load tw [GW]"] = system[idx].max() / 1e3
    res["min residual load year [GW]"] = system.min() / 1e3
    res["min residual load tw [GW]"] = system[idx].min() / 1e3
    return res, full, curves


# ------------------------------------------------------------------------------------------------
# output
# ------------------------------------------------------------------------------------------------
def write_inc(selection, maps):
    with open(OUT_DIR / "Par freq_time.inc", "w", encoding="utf-8", newline="\n") as f:
        f.write("* b_freq_time(byear, time): weight of every hour of the typical weeks (hours outside = 0)\n")
        f.write(f"* build_typical_weeks.py: {N_TW} typical weeks + extreme weeks {EXTREMES}; "
                "sum of weights x 168 h = 8760 h\n")
        for year, chosen in selection.items():
            for c in chosen:
                for h in range(c["start"] * 24, (c["start"] + 7) * 24):
                    f.write(f"{year}.{LABELS[h]}={c['weight']:.10g}\n")
    # weight per month (monthly hydro balance): the weight of a week is split to the months of the days it
    # represents and scaled so that the represented hours of every month = real hours of the month
    with open(OUT_DIR / "Par freq_month.inc", "w", encoding="utf-8", newline="\n") as f:
        f.write("* b_freq_month(byear, time, month): weight of an hour of a typical week for the month\n")
        f.write("* (sum over the hours of the typical weeks per month = hours of the month, e.g. 744 for January)\n")
        for year, chosen in selection.items():
            part = []
            for c in chosen:
                days = [m + k for m in c["members"] for k in range(7)] if c["members"] else \
                    [c["start"] + k for k in range(7)]
                count = np.bincount([DAYS[x].month - 1 for x in days], minlength=12)
                for mi in np.where(count > 0)[0]:
                    part.append((c, mi, c["weight"] * count[mi] / count.sum()))
            hours = np.zeros(12)
            for c, mi, w in part:
                hours[mi] += w * 168
            for c, mi, w in part:
                wm = w * MONTH_DAYS[mi] * 24 / hours[mi]
                for h in range(c["start"] * 24, (c["start"] + 7) * 24):
                    f.write(f"{year}.{LABELS[h]}.{MONTHS[mi]}={wm:.10g}\n")
    with open(OUT_DIR / "Set tw_time.inc", "w", encoding="utf-8", newline="\n") as f:
        f.write("* tw_time(byear, tw, time): hours of each typical week (tw1, tw2, ... typical weeks, ex1, ex2, ... extreme weeks)\n")
        for year, chosen in selection.items():
            for c in chosen:
                for h in range(c["start"] * 24, (c["start"] + 7) * 24):
                    f.write(f"{year}.{c['name']}.{LABELS[h]}\n")
    with open(OUT_DIR / "Set tw_map.inc", "w", encoding="utf-8", newline="\n") as f:
        f.write("* tw_map(byear, time, time1): hour of the year (time, 8760 h) -> hour of the typical week that\n")
        f.write("* represents it (time1, same weekday and hour); used to write 8760 h time series (e.g. prices)\n")
        for year, pairs in maps.items():
            for h, m in pairs:
                f.write(f"{year}.{LABELS[h]}.{LABELS[m]}\n")
    print("written: Par freq_time.inc, Par freq_month.inc, Set tw_time.inc, Set tw_map.inc")


def write_excel(summary, selection, stats, curves):
    from openpyxl import Workbook
    from openpyxl.chart import LineChart, Reference

    wb = Workbook()
    ws = wb.active
    ws.title = "Comparison number"
    keys = list(next(iter(summary.values())).keys())
    ws.append(["Base year", "Number of typical weeks"] + keys)
    for (year, n), res in summary.items():
        ws.append([year, n] + [round(float(res[k]), 3) for k in keys])

    ws = wb.create_sheet("Selection")
    ws.append(["Base year", "Name", "Type", "Start", "End", "Weight (freq_time)", "Represented weeks (Monday)"])
    for year, chosen in selection.items():
        for c in chosen:
            ws.append([year, c["name"], c["kind"], date_str(c["start"]), date_str(c["start"] + 6),
                       round(c["weight"], 4), ", ".join(DAYS[m].strftime("%d %b") for m in c["members"])])

    ws = wb.create_sheet("Scaling")
    ws.append(["File", "Base year", "Smallest factor", "Largest factor",
               "Deviation annual energy before scaling [%]"])
    for st in stats:
        ws.append([st["file"], st["year"], round(st["fmin"], 4), round(st["fmax"], 4),
                   round((st["before"] / st["annual"] - 1) * 100, 3) if st["annual"] else None])

    for year, (full, cv) in curves.items():
        ws = wb.create_sheet(f"Duration curve {year}")
        ws.append(["Hour", "Whole year [GW]", "tw before scaling [GW]", "tw after scaling [GW]"])
        for h in range(8760):
            ws.append([h + 1, round(full[h] / 1e3, 2), round(cv["before scaling"][h] / 1e3, 2),
                       round(cv["after scaling"][h] / 1e3, 2)])
        ch = LineChart()
        ch.title = f"Duration curve residual load, all zones, {year}"
        ch.add_data(Reference(ws, min_col=2, max_col=4, min_row=1, max_row=8761), titles_from_data=True)
        ch.width, ch.height = 24, 12
        ws.add_chart(ch, "F2")

    wb.save(EVAL_DIR / "tw_evaluation.xlsx")
    print("written: tw_evaluation.xlsx")


def main():
    OUT_DIR.mkdir(exist_ok=True)
    EVAL_DIR.mkdir(exist_ok=True)
    d = read_inputs()
    summary, selection, curves, maps = {}, {}, {}, {}
    for yi, year in enumerate(YEARS):
        prof = week_profiles(d, yi)
        levels = week_levels(d, yi)
        for n in sorted(set(N_COMPARE) | {N_TW}):
            chosen = select_weeks(d, yi, n, prof, levels)
            res, full, cv = evaluate(d, yi, chosen)
            summary[(year, n)] = res
            if n == N_TW:
                selection[year] = chosen
                curves[year] = (full, cv)
        maps[year] = hour_map(selection[year], prof)
        print(f"{year}: " + " | ".join(f"{c['name']} {date_str(c['start'])} x{c['weight']:.2f}" for c in selection[year]))
    write_inc(selection, maps)
    stats = write_scaled_files(selection)
    write_excel(summary, selection, stats, curves)


if __name__ == "__main__":
    main()
