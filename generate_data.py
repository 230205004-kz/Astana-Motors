"""
generate_data.py
Simulates a shift-level production log for the Astana Motors Manufacturing
Kazakhstan (AMMKZ) plant in Almaty and writes data_raw.csv (deliberately dirty).

REAL BASE (public, accessed 2026-12-15)
  * AMMKZ output, Jan-Jun 2026 = 25,678 cars  (Forbes.kz, report on the 21 Jul 2026
    government meeting: https://forbes.kz/articles/premer-ministr-bektenov-poruchil-smagulovu-naladit-proizvodstvo-byd-4794f4)
  * Declared capacity = 120,000 cars/year (24.kz) ; 90,000 in an earlier plan (Inbusiness)
  * Plant launched Sept 2025 (Digital Business, 10 Dec 2025)
  * Three brands: Chery, Haval (GWM), Changan

ASSUMPTIONS (NOT real data; chosen before any test was run)
  * brand shares of plan 40/35/25 %, 300 working days a year, 2 planned shifts
  * second shift is staffed on a small share of days (ramping 3% -> 8%)
  * parts delay probability 22% of run shifts; delay lengths ~ 1 + Poisson(1.2) days
  * a delay of d days lowers output by 6% per day (capped at 5 days)
  * line-stop probability: 8% base, +22 pts if parts are late, brand add-on
    Chery 0, Haval +2 pts, Changan +5 pts
Because these effects are assumed, the later hypothesis tests show that the
method works on this simulated log. They are NOT findings about the real plant.

Run:  python generate_data.py      (random seed 2026 -> same file every time)
"""
import numpy as np
import pandas as pd

SEED = 2026
rng = np.random.default_rng(SEED)

START, END = "2025-09-16", "2026-06-30"
CAPACITY_YEAR, WORK_DAYS, SHIFTS = 120_000, 300, 2
H1_2026_REAL_TOTAL = 25_678

BRANDS = {"Chery": 0.40, "Haval": 0.35, "Changan": 0.25}
BODY = {"Chery": "crossover", "Haval": "SUV", "Changan": "sedan"}
STOP_BRAND_ADD = {"Chery": 0.00, "Haval": 0.02, "Changan": 0.05}

days = pd.date_range(START, END, freq="D")
days = days[days.dayofweek < 6]                      # Mon-Sat
# a few plant-wide shutdown days (holidays / maintenance), assumption
shutdown = set(rng.choice(days, size=9, replace=False))
days = [d for d in days if d not in shutdown]

per_shift_plan = CAPACITY_YEAR / WORK_DAYS / SHIFTS   # 200 cars per shift
rows = []
for d in days:
    month_idx = (d.year - 2025) * 12 + d.month - 9    # 0 = Sep 2025
    ramp = min(1.0, 0.45 + 0.07 * month_idx)          # production ramp-up
    p_shift2 = 0.03 + 0.05 * min(1.0, month_idx / 9)  # second shift rarely staffed
    shift2_today = rng.random() < p_shift2
    for shift in (1, 2):
        run = 1 if shift == 1 else int(shift2_today)
        for brand, share in BRANDS.items():
            planned = round(per_shift_plan * share)
            if run == 0:
                rows.append(dict(date=d, shift=shift, brand=brand, shift_run=0,
                                 planned_cars=planned, cars_assembled=0,
                                 parts_delay_days=np.nan, line_stop_min=np.nan,
                                 line_stop_flag=np.nan, workers_present=0,
                                 paint_defect_pct=np.nan))
                continue
            delayed = rng.random() < 0.22
            delay = int(1 + rng.poisson(1.2)) if delayed else 0
            p_stop = 0.08 + (0.22 if delayed else 0) + STOP_BRAND_ADD[brand]
            stop = rng.random() < p_stop
            stop_min = float(np.clip(rng.gamma(2.0, 28.0), 5, 240)) if stop else 0.0
            base = planned * ramp * 0.97 * rng.normal(1.0, 0.07)
            out = base * (1 - 0.06 * min(delay, 5)) * (1 - stop_min / 480.0)
            rows.append(dict(
                date=d, shift=shift, brand=brand, shift_run=1, planned_cars=planned,
                cars_assembled=max(0, out), parts_delay_days=delay,
                line_stop_min=round(stop_min, 0), line_stop_flag=int(stop),
                workers_present=int(rng.normal(210 if shift == 1 else 150, 12)),
                paint_defect_pct=round(float(np.clip(rng.normal(3.2, 0.9), 0.3, 9)), 2)))

df = pd.DataFrame(rows)

# calibrate so Jan-Jun 2026 total equals the real reported figure
h1 = (df.date >= "2026-01-01")
scale = H1_2026_REAL_TOTAL / df.loc[h1, "cars_assembled"].sum()
df["cars_assembled"] = (df["cars_assembled"] * scale).round().astype(int)
gap = H1_2026_REAL_TOTAL - df.loc[h1, "cars_assembled"].sum()
idx = df[h1 & (df.shift_run == 1)].sample(abs(int(gap)), random_state=SEED).index
df.loc[idx, "cars_assembled"] += int(np.sign(gap))
assert df.loc[h1, "cars_assembled"].sum() == H1_2026_REAL_TOTAL

df["day_of_week"] = df.date.dt.day_name()
df["body_type"] = df.brand.map(BODY)
df = df.reset_index(drop=True)
df.insert(0, "record_id", [f"AMM-{i+1:06d}" for i in range(len(df))])
clean_truth = df.copy()

# --------------------------------------------------------------------------
# MAKE IT DIRTY (the raw file must look like a real export)
# --------------------------------------------------------------------------
raw = df.copy()
raw["date"] = raw["date"].dt.strftime("%Y-%m-%d")
n = len(raw)
pick = lambda k: rng.choice(n, size=k, replace=False)

# make columns that receive text codes able to hold text
for c in ["cars_assembled", "parts_delay_days", "workers_present", "paint_defect_pct", "line_stop_flag"]:
    raw[c] = raw[c].astype(object)

# 1. mixed date formats (disjoint row sets, always built from the true date)
date_rows = rng.choice(n, size=220, replace=False)
for i in date_rows[:160]:
    raw.loc[i, "date"] = df.loc[i, "date"].strftime("%d.%m.%Y")
for i in date_rows[160:]:
    raw.loc[i, "date"] = df.loc[i, "date"].strftime("%d %b %Y")

# 2. brand spelling chaos
variants = {"Chery": ["chery", "CHERY ", "Cherry"], "Haval": ["haval", "HAVAL", "Haval "],
            "Changan": ["changan", "Chagan", "CHANGAN"]}
for i in pick(140):
    raw.loc[i, "brand"] = rng.choice(variants[raw.loc[i, "brand"]])

# 3. numbers stored as text / mixed units (hours instead of minutes)
raw["line_stop_min"] = raw["line_stop_min"].astype(object)
stoppers = raw.index[(raw.line_stop_min.notna()) & (raw.line_stop_min.astype(float) > 0)]
for i in rng.choice(stoppers, size=40, replace=False):
    raw.loc[i, "line_stop_min"] = f"{float(raw.loc[i, 'line_stop_min'])/60:.1f} h"

# 4. missing values coded in different ways
runs = raw.index[raw.shift_run == 1]
for i in rng.choice(runs, size=35, replace=False):
    raw.loc[i, "parts_delay_days"] = -999
for i in rng.choice(runs, size=25, replace=False):
    raw.loc[i, "workers_present"] = "n/a"
for i in rng.choice(runs, size=30, replace=False):
    raw.loc[i, "paint_defect_pct"] = ""

# 5. impossible values
for i in rng.choice(runs, size=6, replace=False):
    raw.loc[i, "cars_assembled"] = -int(rng.integers(1, 20))
for i in rng.choice(runs, size=6, replace=False):
    raw.loc[i, "cars_assembled"] = int(raw.loc[i, "cars_assembled"]) * 10
for i in rng.choice(runs, size=5, replace=False):
    raw.loc[i, "paint_defect_pct"] = float(rng.choice([140, 250, -3]))
for i in rng.choice(runs, size=4, replace=False):
    raw.loc[i, "workers_present"] = int(rng.choice([0, 2500]))

# 6. exact duplicate rows
dups = raw.sample(18, random_state=SEED)
raw = pd.concat([raw, dups], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)

raw = raw[["record_id", "date", "day_of_week", "shift", "brand", "body_type", "shift_run",
           "planned_cars", "cars_assembled", "parts_delay_days", "line_stop_min",
           "line_stop_flag", "workers_present", "paint_defect_pct"]]
raw.to_csv("data_raw.csv", index=False)
print("rows written:", len(raw), "| H1-2026 real total reproduced:", H1_2026_REAL_TOTAL,
      "| scale applied:", round(scale, 3))
