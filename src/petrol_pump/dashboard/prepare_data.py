"""
Bridge notebook artifacts → static dashboard data.

Reads from:
  Petrol_Pump_Analytics/Forecast_Results/run_<winner>/*.csv
  Petrol_Pump_Analytics/Forecast_Results/_comparison/*.csv
  Petrol_Pump_Analytics/*.csv           (expense_analysis, fuel_purchases, fuel_sales, metrics, profit_loss)
  Day_Wise_Sales_Report_fixed.csv
  Expenses_fixed.csv
  Purchase_Report_fixed.csv

Writes to:
  dashboard/data/*.csv (shaped for the static dashboard)

Run after each notebook refresh:
  python prepare_data.py
"""

import os
import shutil
import numpy as np
import pandas as pd
from datetime import datetime

from petrol_pump.config import (
    DASHBOARD_DATA_DIR,
    FORECASTS_DIR,
    PROCESSED_EXPENSES_PATH,
    PROCESSED_PURCHASE_PATH,
    PROCESSED_SALES_PATH,
    PROJECT_ROOT,
    REPORTS_DIR,
    ensure_directories,
)

BASE_DIR = str(PROJECT_ROOT)
ANALYTICS_DIR = str(REPORTS_DIR)
RESULTS_DIR = str(FORECASTS_DIR)
DASH_DATA = str(DASHBOARD_DATA_DIR)

SALES_PATH = str(PROCESSED_SALES_PATH)
EXPENSES_PATH = str(PROCESSED_EXPENSES_PATH)
PURCHASES_PATH = str(PROCESSED_PURCHASE_PATH)

ensure_directories()

MODEL_COLS = ["Prophet", "SARIMA", "RandomForest", "Ridge", "LSTM"]
DEFAULT_RUN = "run_Prophet-RandomForest-Ridge"
DEFAULT_VAR = "A"

# ============================================================
# 0. COPY BASE DATASETS INTO dashboard/data/
# ============================================================
# These are needed by the Dashboard / Day-wise Sales / MIS Report
# pages. If they're missing, the dashboard shows errors because
# dataLoader.js expects all 18 files to exist.
# ============================================================


def _copy_or_warn(src, dst_name):
    dst = os.path.join(DASH_DATA, dst_name)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f"  ✓ {dst_name}")
        return True
    print(f"  ✗ MISSING SOURCE: {src}")
    return False


print("Copying base datasets → dashboard/data/")

# Root-level files
_copy_or_warn(SALES_PATH, "Day_Wise_Sales_Report_fixed.csv")
_copy_or_warn(EXPENSES_PATH, "Expenses_fixed.csv")
_copy_or_warn(PURCHASES_PATH, "Purchase_Report_fixed.csv")

# Petrol_Pump_Analytics/ aggregate analysis files
for name in [
        "expense_analysis.csv",
        "fuel_purchases.csv",
        "fuel_sales.csv",
        "metrics.csv",
        "profit_loss.csv",
        "Petrol_Pump_Analytics_Report.xlsx",
]:
    _copy_or_warn(os.path.join(ANALYTICS_DIR, name), name)

# ============================================================
# 1. Find the winning run + variant
# ============================================================

winner_run = DEFAULT_RUN
winner_model = f"Ensemble_{DEFAULT_VAR}"
winner_variant = DEFAULT_VAR

best_path = os.path.join(RESULTS_DIR, "_comparison", "best_overall.csv")
if os.path.exists(best_path):
    try:
        best = pd.read_csv(best_path)
        if "selection" in best.columns:
            hold = best[best["selection"].astype(str).str.contains("holdout",
                                                                   case=False,
                                                                   na=False)]
            row = hold.iloc[0] if len(hold) else best.iloc[0]
        else:
            row = best.iloc[0]
        winner_run = str(row.get("run", winner_run))
        winner_model = str(row.get("model", winner_model))
        if winner_model.startswith("Ensemble_"):
            winner_variant = winner_model.replace("Ensemble_", "")
    except Exception as e:
        print(f"  ⚠️ best_overall.csv read failed: {e}")

run_dir = os.path.join(RESULTS_DIR, winner_run)
if not os.path.exists(os.path.join(run_dir, "forecast.csv")):
    for entry in sorted(os.listdir(RESULTS_DIR)):
        p = os.path.join(RESULTS_DIR, entry)
        if entry.startswith("run_") and os.path.isfile(
                os.path.join(p, "forecast.csv")):
            run_dir = p
            winner_run = entry
            winner_model = f"Ensemble_{winner_variant}"
            break

print(f"\n→ Source run    : {winner_run}")
print(f"→ Source variant: {winner_variant}")
print(f"→ Run dir       : {run_dir}")

# ============================================================
# 2. Read notebook forecast.csv → financial_forecast.csv
# ============================================================

fdf = pd.read_csv(os.path.join(run_dir, "forecast.csv"), parse_dates=["Date"])
fdf = fdf.sort_values("Date").reset_index(drop=True)

out = pd.DataFrame({"Date": fdf["Date"].dt.strftime("%Y-%m-%d")})
for col in MODEL_COLS:
    src = f"{col}_yhat"
    out[col] = fdf[src].values if src in fdf.columns else np.nan

picked_variant = None
for v in [winner_variant, "A", "B", "C", "D"]:
    if f"Ensemble_{v}_yhat" in fdf.columns:
        picked_variant = v
        break

if picked_variant:
    out["WeightedEnsemble"] = fdf[f"Ensemble_{picked_variant}_yhat"].values
    out["Lower_80"] = fdf[f"Ensemble_{picked_variant}_lower_80"].values
    out["Upper_80"] = fdf[f"Ensemble_{picked_variant}_upper_80"].values
else:
    present = [c for c in MODEL_COLS if out[c].notna().any()]
    out["WeightedEnsemble"] = out[present].mean(axis=1)
    out["Lower_80"] = out["WeightedEnsemble"] * 0.85
    out["Upper_80"] = out["WeightedEnsemble"] * 1.15

out.to_csv(os.path.join(DASH_DATA, "financial_forecast.csv"), index=False)

# ============================================================
# 3. Monthly aggregate → monthly_revenue_forecast.csv
# ============================================================

m = out.copy()
m["Date"] = pd.to_datetime(m["Date"])
m["MonthStart"] = m["Date"].dt.to_period("M").dt.to_timestamp()
monthly = (m.groupby("MonthStart").agg(
    Days=("Date", "count"),
    WeightedEnsemble=("WeightedEnsemble", "sum"),
    Lower_80=("Lower_80", "sum"),
    Upper_80=("Upper_80", "sum"),
).reset_index())
monthly["MonthLabel"] = monthly["MonthStart"].dt.strftime("%b %Y")
monthly_out = monthly[[
    "MonthLabel", "WeightedEnsemble", "Lower_80", "Upper_80", "Days"
]]
monthly_out.to_csv(os.path.join(DASH_DATA, "monthly_revenue_forecast.csv"),
                   index=False)

# ============================================================
# 4. Fuel shares → fuel_shares.csv
# ============================================================

petrol_share = diesel_share = cng_share = 1.0 / 3.0
try:
    sales = pd.read_csv(SALES_PATH)
    p = float(sales["Petrol Sale (₹)"].sum())
    d = float(sales["Diesel Sale (₹)"].sum())
    c = float(sales["CNG Sale (₹)"].sum())
    tot = p + d + c
    if tot > 0:
        petrol_share, diesel_share, cng_share = p / tot, d / tot, c / tot
except Exception as e:
    print(f"  ⚠️ fuel-share calc failed: {e}")

pd.DataFrame([{
    "petrol": round(petrol_share, 6),
    "diesel": round(diesel_share, 6),
    "cng": round(cng_share, 6),
    "basis": "historical share of total sales",
}]).to_csv(os.path.join(DASH_DATA, "fuel_shares.csv"), index=False)

# ============================================================
# 5. Fuel forecast → fuel_forecast.csv
# ============================================================

fuel_out = pd.DataFrame({
    "Month": monthly["MonthLabel"],
    "Petrol Revenue (₹)": monthly["WeightedEnsemble"] * petrol_share,
    "Diesel Revenue (₹)": monthly["WeightedEnsemble"] * diesel_share,
    "CNG Revenue (₹)": monthly["WeightedEnsemble"] * cng_share,
})
fuel_out.to_csv(os.path.join(DASH_DATA, "fuel_forecast.csv"), index=False)

# ============================================================
# 6. Scenario P&L → profit_scenarios.csv + scenario_assumptions.csv
# ============================================================

total_revenue = float(monthly["WeightedEnsemble"].sum())
avg_monthly_expense = 500000.0
try:
    exp = pd.read_csv(EXPENSES_PATH, parse_dates=["Date"])
    monthly_exp = exp.set_index("Date")["Amount (₹)"].resample("MS").sum()
    if len(monthly_exp):
        avg_monthly_expense = float(monthly_exp.mean())
except Exception as e:
    print(f"  ⚠️ expense baseline failed: {e}")

months = max(len(monthly), 1)
cogs_ratio = 0.85

scenarios = []
for name, mult in [("Optimistic (+10%)", 1.10), ("Base", 1.00),
                   ("Pessimistic (-10%)", 0.90)]:
    rev = total_revenue * mult
    cogs = rev * cogs_ratio
    gross = rev - cogs
    exp_t = avg_monthly_expense * months
    net = gross - exp_t
    margin = (net / rev * 100) if rev > 0 else 0
    scenarios.append({
        "Scenario": name,
        "Revenue (₹)": rev,
        "COGS (₹)": cogs,
        "Expenses (₹)": exp_t,
        "Gross Profit (₹)": gross,
        "Net Profit (₹)": net,
        "Net Margin %": margin,
    })
pd.DataFrame(scenarios).to_csv(os.path.join(DASH_DATA, "profit_scenarios.csv"),
                               index=False)

pd.DataFrame([{
    "cogs_ratio": cogs_ratio,
    "avg_monthly_expense": avg_monthly_expense,
    "months": months,
    "expenses_scaled": False,
    "cogs_source": "gross-margin heuristic (not purchase records)",
}]).to_csv(os.path.join(DASH_DATA, "scenario_assumptions.csv"), index=False)

# ============================================================
# 7. Holdout metrics → holdout_metrics.csv
# ============================================================

hm_path = os.path.join(run_dir, "holdout_metrics.csv")
if os.path.exists(hm_path):
    pd.read_csv(hm_path).to_csv(os.path.join(DASH_DATA, "holdout_metrics.csv"),
                                index=False)

# ============================================================
# 8. Ensemble weights (wide → long for chosen variant)
# ============================================================

ew_path = os.path.join(run_dir, "ensemble_weights.csv")
if os.path.exists(ew_path):
    ew = pd.read_csv(ew_path)
    if picked_variant and picked_variant in ew.columns:
        ew_long = ew[["Model", picked_variant
                      ]].rename(columns={picked_variant: "Weight"})
    else:
        alt = [c for c in ew.columns if c != "Model"]
        ew_long = ew[["Model", alt[0]]].rename(
            columns={alt[0]: "Weight"}) if alt else ew[["Model"]]
    ew_long.to_csv(os.path.join(DASH_DATA, "ensemble_weights.csv"),
                   index=False)

# ============================================================
# 9. Diebold-Mariano → diebold_mariano.csv
# ============================================================

dm_path = os.path.join(RESULTS_DIR, "_comparison", "diebold_mariano.csv")
if os.path.exists(dm_path):
    pd.read_csv(dm_path).to_csv(os.path.join(DASH_DATA, "diebold_mariano.csv"),
                                index=False)

# ============================================================
# 10. Metadata → forecast_meta.csv
# ============================================================

pd.DataFrame([{
    "source_run": winner_run,
    "source_variant": picked_variant or winner_variant,
    "source_model": winner_model,
    "artifacts_root": os.path.relpath(RESULTS_DIR, BASE_DIR),
    "generated_at": datetime.now().isoformat(timespec="seconds"),
}]).to_csv(os.path.join(DASH_DATA, "forecast_meta.csv"), index=False)

# ============================================================
# Final listing
# ============================================================

print(f"\n✔ Wrote dashboard data → {DASH_DATA}")
print("Files:")
for f in sorted(os.listdir(DASH_DATA)):
    print(f"  {f}")
