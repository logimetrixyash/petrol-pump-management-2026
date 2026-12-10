"""
Petrol Pump Forecasting Module — Reads trained artifacts from the notebook.

The notebook `c.ipynb` is the source of truth for training, validation,
ensembling, and winner selection. This module reads the saved outputs from
`Petrol_Pump_Analytics/Forecast_Results/` and returns them in the shape the
Streamlit dashboard (`app_forecast.py`) expects.

Run order:
  1. Run `c.ipynb` end-to-end (forecast notebook → comparison notebook)
  2. Ensure `Forecast_Results/run_<winner>/forecast.csv` exists
  3. Start `streamlit run app_forecast.py`

The deployed variant is read from `_comparison/best_overall.csv` if present
(deployment winner by holdout), otherwise falls back to the notebook's
`run_Prophet-RandomForest-Ridge/` Ensemble_A (the expanding-window WF winner).
"""

import os
import json
import numpy as np
import pandas as pd

# ── Configuration ──────────────────────────────────────────────────────
SEED = 42
HOLDOUT = 14
FORECAST_DAYS = 31
MODEL_COLS = ["Prophet", "SARIMA", "RandomForest", "Ridge", "LSTM"]

# Where the notebook writes its outputs (relative to this file)
_RESULTS_SUBDIR = os.path.join("Petrol_Pump_Analytics", "Forecast_Results")

# Preferred runs in order — first one found wins
_PREFERRED_RUNS = [
    "run_Prophet-RandomForest-Ridge",
    "run_Prophet",
]

# Variant to use when the run folder doesn't specify one
_DEFAULT_VARIANT = "A"


# ── Filesystem helpers ────────────────────────────────────────────────
def _results_root():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, _RESULTS_SUBDIR)


def _find_run_dir(root, preferred):
    for name in preferred:
        p = os.path.join(root, name)
        if os.path.exists(os.path.join(p, "forecast.csv")):
            return p, name
    if os.path.isdir(root):
        for entry in sorted(os.listdir(root)):
            if entry.startswith("run_"):
                p = os.path.join(root, entry)
                if os.path.exists(os.path.join(p, "forecast.csv")):
                    return p, entry
    raise FileNotFoundError(f"No forecast artifacts found under {root}. "
                            "Run the notebook end-to-end first.")


def _read_best_overall(root):
    path = os.path.join(root, "_comparison", "best_overall.csv")
    if not os.path.exists(path):
        return None
    try:
        df = pd.read_csv(path)
        if "selection" in df.columns:
            hold = df[df["selection"].astype(str).str.contains("holdout",
                                                               case=False,
                                                               na=False)]
            if len(hold):
                return hold.iloc[0].to_dict()
        return df.iloc[0].to_dict()
    except Exception:
        return None


def _read_shortlist(root):
    path = os.path.join(root, "_comparison", "shortlist_top3.csv")
    if not os.path.exists(path):
        return None
    try:
        return pd.read_csv(path)
    except Exception:
        return None


def _read_diebold_mariano(root):
    path = os.path.join(root, "_comparison", "diebold_mariano.csv")
    if not os.path.exists(path):
        return None
    try:
        return pd.read_csv(path)
    except Exception:
        return None


# ── Shape adapters ─────────────────────────────────────────────────────
def _build_daily_df(forecast_df, variant):
    fdf = forecast_df.copy()
    fdf.index = pd.to_datetime(fdf.index)
    fdf = fdf.sort_index()

    out = pd.DataFrame({"Date": fdf.index})
    for col in MODEL_COLS:
        src = f"{col}_yhat"
        out[col] = fdf[src].values if src in fdf.columns else np.nan

    ens_y = f"Ensemble_{variant}_yhat"
    ens_lo = f"Ensemble_{variant}_lower_80"
    ens_hi = f"Ensemble_{variant}_upper_80"

    if ens_y in fdf.columns:
        out["WeightedEnsemble"] = fdf[ens_y].values
        out["Lower_80"] = fdf[ens_lo].values
        out["Upper_80"] = fdf[ens_hi].values
    else:
        for v in ["A", "B", "C", "D"]:
            if f"Ensemble_{v}_yhat" in fdf.columns:
                out["WeightedEnsemble"] = fdf[f"Ensemble_{v}_yhat"].values
                out["Lower_80"] = fdf[f"Ensemble_{v}_lower_80"].values
                out["Upper_80"] = fdf[f"Ensemble_{v}_upper_80"].values
                break
        else:
            per_model = [
                c for c in MODEL_COLS
                if c in out.columns and out[c].notna().any()
            ]
            out["WeightedEnsemble"] = out[per_model].mean(axis=1)
            out["Lower_80"] = out["WeightedEnsemble"] * 0.85
            out["Upper_80"] = out["WeightedEnsemble"] * 1.15

    return out.reset_index(drop=True)


def _build_monthly_df(daily_df):
    d = daily_df.copy()
    d["Date"] = pd.to_datetime(d["Date"])
    d["MonthStart"] = d["Date"].dt.to_period("M").dt.to_timestamp()
    g = d.groupby("MonthStart").agg(
        Days=("Date", "count"),
        WeightedEnsemble=("WeightedEnsemble", "sum"),
        Lower_80=("Lower_80", "sum"),
        Upper_80=("Upper_80", "sum"),
    ).reset_index()
    g["MonthLabel"] = g["MonthStart"].dt.strftime("%b %Y")
    return g[[
        "MonthLabel", "Days", "WeightedEnsemble", "Lower_80", "Upper_80"
    ]]


def _build_fuel_df(monthly_df, sales_df):
    """
    Split monthly revenue into Petrol/Diesel/CNG using historical share.
    Returns (fuel_df, shares_dict) so the dashboard can disclose the exact percentages.
    """
    months = monthly_df["MonthLabel"].tolist()
    revenues = monthly_df["WeightedEnsemble"].tolist()

    petrol_share, diesel_share, cng_share = 1 / 3, 1 / 3, 1 / 3
    try:
        s = sales_df.copy()
        p = float(s["Petrol Sale (₹)"].sum())
        d = float(s["Diesel Sale (₹)"].sum())
        c = float(s["CNG Sale (₹)"].sum())
        total = p + d + c
        if total > 0:
            petrol_share, diesel_share, cng_share = p / total, d / total, c / total
    except Exception:
        pass

    df = pd.DataFrame({
        "Month": months,
        "Petrol Revenue": [r * petrol_share for r in revenues],
        "Diesel Revenue": [r * diesel_share for r in revenues],
        "CNG Revenue": [r * cng_share for r in revenues],
    })

    shares = {
        "petrol": petrol_share,
        "diesel": diesel_share,
        "cng": cng_share,
        "basis": "historical share of total sales",
    }
    return df, shares


def _build_scenario_df(monthly_df, expenses_df):
    """
    Build 3-scenario P&L using historical expense/COGS ratios.
    Returns (scenario_df, assumptions_dict) so the dashboard can disclose them.
    """
    total_revenue = float(monthly_df["WeightedEnsemble"].sum())

    try:
        s = expenses_df.copy()
        monthly_expenses = s.set_index("Date")["Amount (₹)"].resample(
            "MS").sum()
        avg_monthly_expense = float(
            monthly_expenses.mean()) if len(monthly_expenses) else 500000
    except Exception:
        avg_monthly_expense = 500000

    months = max(len(monthly_df), 1)
    cogs_ratio = 0.85

    def scenario(name, rev_mult):
        rev = total_revenue * rev_mult
        cogs = rev * cogs_ratio
        gross = rev - cogs
        exp = avg_monthly_expense * months
        net = gross - exp
        margin = (net / rev * 100) if rev > 0 else 0
        return {
            "Scenario": name,
            "Revenue": rev,
            "COGS": cogs,
            "Expenses": exp,
            "Gross Profit": gross,
            "Net Profit": net,
            "Net Margin %": margin,
        }

    df = pd.DataFrame([
        scenario("Optimistic (+10%)", 1.10),
        scenario("Base", 1.00),
        scenario("Pessimistic (-10%)", 0.90),
    ])

    assumptions = {
        "cogs_ratio": cogs_ratio,
        "avg_monthly_expense": avg_monthly_expense,
        "months": months,
        "revenue_multipliers": {
            "optimistic": 1.10,
            "base": 1.00,
            "pessimistic": 0.90
        },
        "expenses_scaled": False,
        "cogs_source": "gross-margin heuristic (not purchase records)",
    }
    return df, assumptions


def _build_holdout_df(run_dir, variant):
    path = os.path.join(run_dir, "holdout_metrics.csv")
    if not os.path.exists(path):
        return pd.DataFrame(
            columns=["Model", "Weight", "WAPE", "MAPE", "MAE", "RMSE"])

    hm = pd.read_csv(path, index_col="Model")

    weights_path = os.path.join(run_dir, "ensemble_weights.csv")
    wmap = {}
    if os.path.exists(weights_path):
        try:
            wdf = pd.read_csv(weights_path, index_col="Model")
            if variant in wdf.columns:
                wmap = wdf[variant].to_dict()
        except Exception:
            pass

    rows = []
    for model in hm.index:
        row = hm.loc[model]
        rows.append({
            "Model": model,
            "Weight": wmap.get(model, 1.0 if not wmap else 0.0),
            "WAPE": float(row.get("WAPE", np.nan)),
            "MAPE": float(row.get("MAPE", np.nan)),
            "MAE": float(row.get("MAE", np.nan)),
            "RMSE": float(row.get("RMSE", np.nan)),
        })
    df = pd.DataFrame(rows)
    df["_k"] = df["Model"].map(lambda m:
                               (1 if m.startswith("Ensemble_") else 0, m))
    return df.sort_values("_k").drop(columns="_k").reset_index(drop=True)


def _build_hist_df(sales_df):
    s = sales_df.copy()
    s["Date"] = pd.to_datetime(s["Date"])
    s = s.sort_values("Date").reset_index(drop=True)
    return s[["Date", "Total Sale Amount (₹)"]].copy()


def _build_model_metrics(run_dir, variant, shortlist_df, dm_df):
    ensemble_wape = np.nan
    hm_path = os.path.join(run_dir, "holdout_metrics.csv")
    if os.path.exists(hm_path):
        try:
            hm = pd.read_csv(hm_path, index_col="Model")
            row = f"Ensemble_{variant}"
            if row in hm.index:
                ensemble_wape = float(hm.loc[row, "WAPE"])
        except Exception:
            pass

    dm_stat = np.nan
    dm_p = np.nan
    if dm_df is not None and len(dm_df):
        hit = dm_df[(dm_df["candidate_a"] == f"Ensemble_{variant}")
                    & (dm_df["candidate_b"] == "Prophet")]
        if len(hit):
            dm_stat = float(hit.iloc[0]["DM_stat"]) if pd.notna(
                hit.iloc[0]["DM_stat"]) else np.nan
            dm_p = float(hit.iloc[0]["p_value"]) if pd.notna(
                hit.iloc[0]["p_value"]) else np.nan

    return {
        "ensemble_wape": ensemble_wape,
        "forecast_days": FORECAST_DAYS,
        "selected_variant": variant,
        "dm_stat_prophet_vs_ens": dm_stat,
        "dm_p_prophet_vs_ens": dm_p,
        "dm_significant_5pct": bool(dm_p < 0.05) if pd.notna(dm_p) else False,
    }


# ── Main entry point ───────────────────────────────────────────────────
def run_forecast(sales_df, expenses_df, purchase_df):
    """
    Read the notebook's saved artifacts and return the shape the dashboard
    expects. Does NOT re-fit models — the notebook is the source of truth.

    Returns
    -------
    dict with keys:
        daily_df, monthly_df, fuel_df, scenario_df, holdout_df, hist_df,
        model_metrics,
        fuel_shares, scenario_assumptions,     ← disclosure metadata
        best_overall, shortlist, dm_results,
        source_run, source_variant, artifacts_root
    """
    root = _results_root()
    run_dir, run_name = _find_run_dir(root, _PREFERRED_RUNS)

    # 1. Read forecast
    forecast_df = pd.read_csv(os.path.join(run_dir, "forecast.csv"),
                              parse_dates=["Date"],
                              index_col="Date")

    # 2. Determine deployed variant
    variant = _DEFAULT_VARIANT
    best = _read_best_overall(root)
    if best is not None:
        m = str(best.get("model", ""))
        if m.startswith("Ensemble_"):
            variant = m.replace("Ensemble_", "")

    # 3. Build shapes
    daily_df = _build_daily_df(forecast_df, variant)
    monthly_df = _build_monthly_df(daily_df)
    fuel_df, fuel_shares = _build_fuel_df(monthly_df, sales_df)
    scenario_df, scen_assumps = _build_scenario_df(monthly_df, expenses_df)
    holdout_df = _build_holdout_df(run_dir, variant)
    hist_df = _build_hist_df(sales_df)

    # 4. Comparison artifacts
    shortlist_df = _read_shortlist(root)
    dm_df = _read_diebold_mariano(root)
    model_metrics = _build_model_metrics(run_dir, variant, shortlist_df, dm_df)

    return {
        "daily_df": daily_df,
        "monthly_df": monthly_df,
        "fuel_df": fuel_df,
        "scenario_df": scenario_df,
        "holdout_df": holdout_df,
        "hist_df": hist_df,
        "model_metrics": model_metrics,
        "fuel_shares": fuel_shares,
        "scenario_assumptions": scen_assumps,
        "best_overall": best,
        "shortlist": shortlist_df,
        "dm_results": dm_df,
        "source_run": run_name,
        "source_variant": variant,
        "artifacts_root": root,
    }


# ── Notebook Pipeline (from pred_next_financial_quarter.ipynb) ─────────
def run_pipeline():
    """Run the full training, validation, ensembling, and comparison pipeline."""
    import matplotlib
    matplotlib.use("Agg")
    display = print
    import plotly.graph_objects as _go
    _go.Figure.show = lambda *a, **kw: None

    # === CELL 1 ===
    # ── Cell 2 ─ Imports ────────────────────────────────────────────────────
    import os, json, random, logging, traceback, warnings
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    import plotly.graph_objects as go
    import tensorflow as tf

    from prophet import Prophet
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    from sklearn.model_selection import TimeSeriesSplit

    from scipy import stats
    from itertools import combinations
    from datetime import datetime

    warnings.filterwarnings("ignore")

    # === CELL 2 ===
    # ── Cell 3 ─ Configuration ──────────────────────────────────────────────
    SEED = 42
    np.random.seed(SEED)
    random.seed(SEED)
    tf.keras.utils.set_random_seed(SEED)

    # Paths
    BASE_DIR = os.getcwd()
    OUTPUT_DIR = os.path.join(BASE_DIR, "Petrol_Pump_Analytics",
                              "Forecast_Results")
    SALES_PATH = os.path.join(BASE_DIR, "Day_Wise_Sales_Report_fixed.csv")
    TARGET = "Total Sale Amount (₹)"

    # Forecast window — DYNAMIC: computed after data load (Cell 5)
    FORECAST_DAYS = 31
    FORECAST_START = None
    FORECAST_END = None

    # Validation
    HOLDOUT = 14  # holdout days
    N_SPLITS = 3  # walk-forward folds (bumped from 2 → enables expanding-window ensemble validation)
    WF_TEST_SIZE = 14  # walk-forward test size per fold
    # NOTE: With 79 days and HOLDOUT=14, WF pool = 65 days → folds of ~23/37/51.
    # RF/Ridge gates must be ≤ 9 effective rows (23 - 14 lag drop) to fit in fold 1.
    # Expanding-window ensemble validation requires ≥ 3 folds.

    # ── Model selection ─────────────────────────────────────────────────────
    ACTIVE_MODELS = None
    RUN_CONFIGS = [
        ["Prophet", "RandomForest", "Ridge"],
        ["Prophet"],
        ["RandomForest"],
        ["Ridge"],
    ]

    ALL_MODELS = [
        "Prophet", "RandomForest", "Ridge", "SARIMA_LogDamped",
        "SARIMA_LogStationaryDamped", "LSTM"
    ]

    SARIMA_PHI = 0.97
    LSTM_WINDOW = 14
    LSTM_EPOCHS = 40
    INTERVAL_WIDEN_POW = 0.5
    Z80 = 1.2816
    Z95 = 1.959964

    # Validate selection
    if (ACTIVE_MODELS is None) == (RUN_CONFIGS is None):
        raise ValueError("Set exactly one of ACTIVE_MODELS or RUN_CONFIGS.")
    for cfg in ([ACTIVE_MODELS] if ACTIVE_MODELS is not None else RUN_CONFIGS):
        if not cfg:
            raise ValueError(f"Empty config: {cfg}")
        if len(cfg) != len(set(cfg)):
            raise ValueError(f"Duplicate models in {cfg}")
        for m in cfg:
            if m not in ALL_MODELS:
                raise ValueError(
                    f"Unknown model '{m}'. Available: {ALL_MODELS}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("Configuration OK (forecast dates will be computed in Cell 5).")

    # === CELL 3 ===
    # ── Cell 4 ─ Logging + helpers ──────────────────────────────────────────
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    logger = logging.getLogger("forecast")
    for noisy in ["cmdstanpy", "absl", "tensorflow", "prophet"]:
        logging.getLogger(noisy).setLevel(logging.WARNING)

    def evaluate_model(actual, predicted):
        a, p = np.asarray(actual, float), np.asarray(predicted, float)
        err = a - p
        return {
            "MAE": mean_absolute_error(a, p),
            "RMSE": np.sqrt(mean_squared_error(a, p)),
            "MAPE": float(
                np.mean(np.abs(err) / np.maximum(np.abs(a), 1e-8)) * 100),
            "WAPE": float(
                np.abs(err).sum() / max(np.abs(a).sum(), 1e-8) * 100),
        }

    # ── Guards ──────────────────────────────────────────────────────────────
    def guard_g1_bounds(name, fc, history):
        """G1: forecast bounds/saturation."""
        out = []
        hmax, hstd = history.max(), history.std()
        if fc.max() > 1.5 * hmax:
            out.append(
                f"[G1] {name}: fc max {fc.max():.0f} > 1.5× hist max {hmax:.0f}"
            )
        if fc.min() < 0:
            out.append(f"[G1] {name}: negative fc min {fc.min():.0f}")
        if fc.std() < 0.02 * hstd:
            out.append(
                f"[G1] {name}: near-constant fc (std {fc.std():.2f} vs hist {hstd:.2f}) — saturation"
            )
        for m in out:
            logger.warning(m)
        return out

    def guard_g2_stability(name, fc, history):
        """G2: deviation from rolling mean."""
        hstd = history.std()
        rm = history.iloc[-7:].mean()
        dev = float((fc - rm).abs().max())
        if dev > 3 * hstd:
            m = f"[G2] {name}: max dev from rolling mean {dev:.0f} > 3σ ({3*hstd:.0f})"
            logger.warning(m)
            return [m]
        return []

    def guard_g3_finite(name, s):
        """G3: NaN/inf check."""
        if not np.isfinite(np.asarray(s, float)).all():
            m = f"[G3] {name}: NaN or inf detected"
            logger.warning(m)
            return [m]
        return []

    def guard_g7_split(train, test):
        """G7: holdout overlap."""
        out = []
        if set(train.index) & set(test.index):
            out.append(
                f"[G7] {len(set(train.index) & set(test.index))} overlapping dates"
            )
        if test.index[0] <= train.index[-1]:
            out.append(
                f"[G7] holdout start {test.index[0].date()} <= train end {train.index[-1].date()}"
            )
        for m in out:
            logger.warning(m)
        return out

    def guard_g8_window(future_dates, ts):
        """G8: forecast window integrity."""
        out = []
        if future_dates[0] != FORECAST_START:
            out.append(
                f"[G8] first date {future_dates[0].date()} != {FORECAST_START.date()}"
            )
        if future_dates[-1] != FORECAST_END:
            out.append(
                f"[G8] last date {future_dates[-1].date()} != {FORECAST_END.date()}"
            )
        if len(future_dates) != FORECAST_DAYS:
            out.append(f"[G8] length {len(future_dates)} != {FORECAST_DAYS}")
        if future_dates[0] <= ts.index.max():
            out.append(
                f"[G8] forecast start {future_dates[0].date()} overlaps history (ends {ts.index.max().date()})"
            )
        for m in out:
            logger.warning(m)
        return out

    # === CELL 4 ===
    # ── Cell 5 ─ Data ───────────────────────────────────────────────────────
    if not os.path.exists(SALES_PATH):
        raise FileNotFoundError(SALES_PATH)

    sales = pd.read_csv(SALES_PATH)
    sales["Date"] = pd.to_datetime(sales["Date"], errors="coerce")
    sales[TARGET] = pd.to_numeric(sales[TARGET], errors="coerce")
    sales = sales.dropna(subset=["Date", TARGET]).sort_values("Date")

    # G4
    if sales["Date"].duplicated().any():
        dups = sales.loc[sales["Date"].duplicated(),
                         "Date"].dt.date.unique().tolist()
        logger.warning(
            f"[G4] {len(dups)} duplicated dates detected (will be aggregated): {dups[:5]}..."
        )

    daily = sales.groupby("Date")[TARGET].sum().sort_index()
    ts = daily.asfreq("D")

    # G5
    if ts.isna().any():
        raise ValueError(f"[G5] Missing dates: {list(ts[ts.isna()].index)}")

    # G6
    if len(ts) <= HOLDOUT + 30:
        raise ValueError(
            f"[G6] Insufficient history ({len(ts)} <= {HOLDOUT+30})")

    # ── Dynamic forecast window: start the day after the latest actual ─────
    FORECAST_START = ts.index.max() + pd.Timedelta(days=1)
    FORECAST_END = FORECAST_START + pd.Timedelta(days=FORECAST_DAYS - 1)

    print(
        f"Dataset: {len(ts)} days | {ts.index.min().date()} → {ts.index.max().date()}"
    )
    print(
        f"Daily revenue: mean ₹{ts.mean():,.0f} | min ₹{ts.min():,.0f} | max ₹{ts.max():,.0f}"
    )
    print(
        f"Forecast window (dynamic): {FORECAST_START.date()} → {FORECAST_END.date()} "
        f"({FORECAST_DAYS} days)")

    # === CELL 5 ===
    # ── Cell 6 ─ Features & recursive forecast ──────────────────────────────
    FEATURE_COLS = [
        "lag1", "lag2", "lag3", "lag7", "lag14", "day", "weekend", "rolling7"
    ]

    def make_features(series):
        df = pd.DataFrame({"y": series})
        for lag in [1, 2, 3, 7, 14]:
            df[f"lag{lag}"] = df["y"].shift(lag)
        df["day"] = series.index.dayofweek
        df["weekend"] = (df["day"] >= 5).astype(int)
        df["rolling7"] = df["y"].shift(1).rolling(7).mean()
        return df.dropna()

    def next_features(history, date):
        v = history.values
        return pd.DataFrame([{
            "lag1": v[-1],
            "lag2": v[-2],
            "lag3": v[-3],
            "lag7": v[-7],
            "lag14": v[-14],
            "day": date.dayofweek,
            "weekend": int(date.dayofweek >= 5),
            "rolling7": float(np.mean(v[-7:])),
        }],
                            index=[date])

    def fit_rf(history):
        f = make_features(history)
        m = RandomForestRegressor(n_estimators=300,
                                  max_depth=5,
                                  min_samples_split=5,
                                  min_samples_leaf=2,
                                  random_state=SEED,
                                  n_jobs=-1)
        m.fit(f.drop(columns="y"), f["y"])
        return m

    def fit_ridge(history):
        f = make_features(history)
        m = make_pipeline(StandardScaler(), Ridge(alpha=10))
        m.fit(f.drop(columns="y"), f["y"])
        return m

    def recursive_forecast(model, history, future_dates, name="model"):
        if len(history) < 14:
            raise ValueError(
                f"Need ≥14 history rows for {name} (got {len(history)})")
        history = history.copy()
        preds = []
        for d in future_dates:
            p = float(model.predict(next_features(history, d))[0])
            p = max(0.0, p)
            preds.append(p)
            history.loc[d] = p
        return pd.Series(preds, index=future_dates)

    # === CELL 6 ===
    # ── Cell 7 ─ Prophet ────────────────────────────────────────────────────
    def prophet_forecast(history, future_dates):
        df = pd.DataFrame({"ds": history.index, "y": history.values})
        m = Prophet(
            yearly_seasonality=False,
            weekly_seasonality=True,
            daily_seasonality=False,
            changepoint_prior_scale=0.05,
            interval_width=0.95,
        )
        m.fit(df)
        fc = m.predict(pd.DataFrame({"ds": future_dates}))

        yhat = fc["yhat"].values
        upper_95 = fc["yhat_upper"].values
        lower_95 = fc["yhat_lower"].values
        sigma = (upper_95 - lower_95) / (2 * Z95)
        lower_80 = yhat - Z80 * sigma
        upper_80 = yhat + Z80 * sigma

        yhat = np.maximum(yhat, 0)
        lower_80 = np.maximum(lower_80, 0)
        upper_80 = np.maximum(upper_80, 0)
        lower_95 = np.maximum(lower_95, 0)
        upper_95 = np.maximum(upper_95, 0)

        return (
            pd.Series(yhat, index=future_dates),
            {
                "lower_80": pd.Series(lower_80, index=future_dates),
                "upper_80": pd.Series(upper_80, index=future_dates),
                "lower_95": pd.Series(lower_95, index=future_dates),
                "upper_95": pd.Series(upper_95, index=future_dates)
            },
        )

    # === CELL 7 ===
    # ── Cell 8 ─ SARIMA ─────────────────────────────────────────────────────
    def sarima_forecast(history, future_dates, variant="B+D"):
        offset = 1e-8
        log_h = np.log(history.clip(lower=offset))

        if variant == "B+D":
            orders = [(1, 1, 0), (1, 1, 1), (2, 1, 1)]
            seasonal = [(0, 0, 0, 0), (1, 0, 0, 7), (0, 1, 1, 7)]
            enf_s, enf_i = False, False
        elif variant == "C+D":
            orders = [(1, 0, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1)]
            seasonal = [(0, 0, 0, 0), (1, 0, 0, 7)]
            enf_s, enf_i = True, True
        else:
            raise ValueError(f"Unknown SARIMA variant: {variant}")

        best_aic, best_fit, best_order = np.inf, None, None
        for o in orders:
            for s in seasonal:
                try:
                    fit = SARIMAX(log_h,
                                  order=o,
                                  seasonal_order=s,
                                  enforce_stationarity=enf_s,
                                  enforce_invertibility=enf_i).fit(disp=False,
                                                                   maxiter=100)
                    if fit.mle_retvals.get("converged",
                                           False) and fit.aic < best_aic:
                        best_aic, best_fit, best_order = fit.aic, fit, (o, s)
                except Exception:
                    continue

        if best_fit is None:
            raise RuntimeError(f"SARIMA {variant}: no converged model found")

        fcst = best_fit.get_forecast(steps=len(future_dates))
        log_m = fcst.predicted_mean.values
        lo80 = fcst.conf_int(alpha=0.20).iloc[:, 0].values
        hi80 = fcst.conf_int(alpha=0.20).iloc[:, 1].values
        lo95 = fcst.conf_int(alpha=0.05).iloc[:, 0].values
        hi95 = fcst.conf_int(alpha=0.05).iloc[:, 1].values

        exp = lambda x: np.exp(x) - offset
        level = float(history.iloc[-14:].mean())
        damp = SARIMA_PHI**np.arange(1, len(future_dates) + 1)

        yhat = level + (exp(log_m) - level) * damp
        lower_80 = level + (exp(lo80) - level) * damp
        upper_80 = level + (exp(hi80) - level) * damp
        lower_95 = level + (exp(lo95) - level) * damp
        upper_95 = level + (exp(hi95) - level) * damp

        yhat = np.maximum(yhat, 0)
        lower_80 = np.maximum(lower_80, 0)
        upper_80 = np.maximum(upper_80, 0)
        lower_95 = np.maximum(lower_95, 0)
        upper_95 = np.maximum(upper_95, 0)

        return (
            pd.Series(yhat, index=future_dates),
            {
                "lower_80": pd.Series(lower_80, index=future_dates),
                "upper_80": pd.Series(upper_80, index=future_dates),
                "lower_95": pd.Series(lower_95, index=future_dates),
                "upper_95": pd.Series(upper_95, index=future_dates)
            },
            {
                "variant": variant,
                "order": best_order,
                "aic": best_aic
            },
        )

    # === CELL 8 ===
    # ── Cell 9 ─ LSTM ───────────────────────────────────────────────────────
    def lstm_forecast(history, future_dates):
        vals = history.values.astype(float)
        mu, sd = float(vals.mean()), float(vals.std() or 1.0)
        scaled = (vals - mu) / sd

        dow = history.index.dayofweek.values
        dow_sin, dow_cos = np.sin(2 * np.pi * dow / 7), np.cos(2 * np.pi *
                                                               dow / 7)

        W = LSTM_WINDOW
        if len(scaled) <= W:
            raise ValueError(f"LSTM: history ({len(scaled)}) <= window ({W})")

        X, y = [], []
        for i in range(W, len(scaled)):
            X.append(
                np.column_stack(
                    [scaled[i - W:i], dow_sin[i - W:i], dow_cos[i - W:i]]))
            y.append(scaled[i])
        X, y = np.array(X), np.array(y)

        m = tf.keras.Sequential([
            tf.keras.layers.Input(shape=(W, 3)),
            tf.keras.layers.LSTM(32, activation="tanh"),
            tf.keras.layers.Dense(16, activation="relu"),
            tf.keras.layers.Dense(1),
        ])
        m.compile(optimizer="adam", loss="mse")
        m.fit(X, y, epochs=LSTM_EPOCHS, batch_size=8, verbose=0, shuffle=False)

        cur_s = list(scaled[-W:])
        cur_sn = list(dow_sin[-W:])
        cur_cs = list(dow_cos[-W:])
        preds = []
        clip_threshold_scaled = -mu / sd if sd > 1e-8 else 0.0

        for d in future_dates:
            sn, cs = np.sin(2 * np.pi * d.dayofweek / 7), np.cos(
                2 * np.pi * d.dayofweek / 7)
            seq = np.column_stack([cur_s[-W:], cur_sn[-W:],
                                   cur_cs[-W:]]).reshape(1, W, 3)
            s_pred = float(m.predict(seq, verbose=0)[0, 0])
            orig = s_pred * sd + mu
            # Fix: clamp in original space, then rescale for feedback
            if orig < 0:
                orig = 0.0
                s_pred = clip_threshold_scaled
            preds.append(orig)
            cur_s.append(s_pred)
            cur_sn.append(sn)
            cur_cs.append(cs)

        preds = pd.Series(preds, index=future_dates)

        # Explicit saturation check
        if preds.std() < 0.02 * sd:
            logger.warning(
                f"[LSTM] saturation: fc std {preds.std():.2f} < 2% of hist std {sd:.2f}"
            )

        return preds, m

    # === CELL 9 ===
    # ── Cell 10 ─ Intervals & ensemble weights ──────────────────────────────
    def sigma_to_intervals(yhat, sigma, horizon):
        h = np.arange(1, len(yhat) + 1)
        sigma_h = sigma * (h / horizon)**INTERVAL_WIDEN_POW
        lo80 = np.maximum(yhat.values - Z80 * sigma_h, 0)
        hi80 = yhat.values + Z80 * sigma_h
        lo95 = np.maximum(yhat.values - Z95 * sigma_h, 0)
        hi95 = yhat.values + Z95 * sigma_h
        return {
            "lower_80": pd.Series(lo80, index=yhat.index),
            "upper_80": pd.Series(hi80, index=yhat.index),
            "lower_95": pd.Series(lo95, index=yhat.index),
            "upper_95": pd.Series(hi95, index=yhat.index)
        }

    def compute_ensemble_weights(wf_metrics_df, variant):
        models = wf_metrics_df.index.tolist()
        n = len(models)
        if variant == "A":
            inv = 1 / wf_metrics_df["MAE"].clip(lower=1e-8)
            w = inv / inv.sum()
        elif variant == "B":
            inv = 1 / wf_metrics_df["MAE"].clip(lower=1e-8)
            w_inv = inv / inv.sum()
            w = 0.7 * w_inv + 0.3 * (1.0 / n)
        elif variant == "C":
            w = pd.Series(1.0 / n, index=models)
        elif variant == "D":
            inv = 1 / wf_metrics_df["WAPE"].clip(lower=1e-8)
            w = inv / inv.sum()
        else:
            raise ValueError(variant)
        return w.reindex(models).to_dict()

    # === CELL 10 ===
    # ── Cell 11 ─ Dispatcher (with training-size gates + failure tracking) ──
    MIN_LSTM_TRAIN_ROWS = 50
    MIN_SEASONAL_ROWS = 40
    MIN_LAG14_EFF_ROWS = 5  # relaxed from 10 → allows RF/Ridge to fit in fold 1 (9 effective rows)

    def fit_and_forecast(name,
                         history,
                         future_dates,
                         residual_sigma=None,
                         horizon=HOLDOUT):
        n_rows = len(history)

        if name == "Prophet":
            return prophet_forecast(history, future_dates)

        if name == "SARIMA_LogDamped":
            if n_rows < MIN_SEASONAL_ROWS:
                raise RuntimeError(f"gate: insufficient data ({n_rows} rows)")
            p, i, _ = sarima_forecast(history, future_dates, "B+D")
            return p, i

        if name == "SARIMA_LogStationaryDamped":
            if n_rows < MIN_SEASONAL_ROWS:
                raise RuntimeError(f"gate: insufficient data ({n_rows} rows)")
            p, i, _ = sarima_forecast(history, future_dates, "C+D")
            return p, i

        if name == "RandomForest":
            eff = n_rows - 14
            if eff < MIN_LAG14_EFF_ROWS:
                raise RuntimeError(
                    f"gate: insufficient effective rows ({eff})")
            pred = recursive_forecast(fit_rf(history), history, future_dates,
                                      "RF")

        elif name == "Ridge":
            eff = n_rows - 14
            if eff < MIN_LAG14_EFF_ROWS:
                raise RuntimeError(
                    f"gate: insufficient effective rows ({eff})")
            pred = recursive_forecast(fit_ridge(history), history,
                                      future_dates, "Ridge")

        elif name == "LSTM":
            if n_rows < MIN_LSTM_TRAIN_ROWS:
                raise RuntimeError(f"gate: insufficient data ({n_rows} rows)")
            pred, _ = lstm_forecast(history, future_dates)

        else:
            raise ValueError(f"Unknown model: {name}")

        intervals = sigma_to_intervals(pred, residual_sigma,
                                       horizon) if residual_sigma else None
        return pred, intervals

    def safe_fit_and_forecast(name,
                              history,
                              future_dates,
                              residual_sigma=None,
                              horizon=HOLDOUT,
                              failures=None):
        try:
            pred, intervals = fit_and_forecast(name, history, future_dates,
                                               residual_sigma, horizon)
            return pred, intervals, False
        except Exception as e:
            msg = str(e)
            logger.warning(
                f"[FALLBACK] {name} skipped: {msg}. Using flat forecast.")
            if failures is not None:
                failures.append({"model": name, "error": msg, "failed": True})
            last = float(history.iloc[-1])
            pred = pd.Series([last] * len(future_dates), index=future_dates)
            sig = float(history.std()) or (abs(last) * 0.1 or 1.0)
            return pred, sigma_to_intervals(pred, sig, len(future_dates)), True

    # === CELL 11 ===
    # ── Cell 12 ─ Plots & summary ───────────────────────────────────────────
    def _hist_tail(ts):
        return ts.iloc[-30:]

    def plot_forecast_mpl(ts, fdf, ens, path):
        h = _hist_tail(ts)
        fig, ax = plt.subplots(figsize=(14, 6))
        ax.plot(h.index, h.values, "k-", label="History (30d)", lw=1.5)
        ax.plot(fdf.index, fdf[f"{ens}_yhat"], "b-", label=ens, lw=1.5)
        ax.fill_between(fdf.index,
                        fdf[f"{ens}_lower_80"],
                        fdf[f"{ens}_upper_80"],
                        alpha=0.30,
                        color="blue",
                        label="80%")
        ax.fill_between(fdf.index,
                        fdf[f"{ens}_lower_95"],
                        fdf[f"{ens}_upper_95"],
                        alpha=0.15,
                        color="blue",
                        label="95%")
        ax.set(title=f"Sales Forecast — {ens}",
               xlabel="Date",
               ylabel="Sales (₹)")
        ax.legend()
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)

    def plot_per_model(ts, fdf, models, path):
        h = _hist_tail(ts)
        fig, ax = plt.subplots(figsize=(14, 6))
        ax.plot(h.index, h.values, "k-", label="History (30d)", lw=1.5)
        for name, c in zip(models, plt.cm.tab10(np.linspace(0, 1,
                                                            len(models)))):
            if f"{name}_yhat" in fdf.columns:
                ax.plot(fdf.index,
                        fdf[f"{name}_yhat"],
                        label=name,
                        lw=1.2,
                        color=c)
        ax.set(title="Per-model forecasts", xlabel="Date", ylabel="Sales (₹)")
        ax.legend(loc="upper left", ncol=2, fontsize=9)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)

    def plot_walkforward(actual, stitched, models, path):
        fig, ax = plt.subplots(figsize=(14, 6))
        ax.plot(actual.index, actual.values, "k-", label="Actual", lw=1.5)
        for name, c in zip(models, plt.cm.tab10(np.linspace(0, 1,
                                                            len(models)))):
            ax.plot(stitched[name].index,
                    stitched[name].values,
                    label=name,
                    lw=1.2,
                    color=c,
                    alpha=0.85)
        ax.set(title="Walk-forward validation",
               xlabel="Date",
               ylabel="Sales (₹)")
        ax.legend(loc="upper left", ncol=2, fontsize=9)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)

    def plot_forecast_html(ts, fdf, ens, path):
        h = _hist_tail(ts)
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(x=h.index,
                       y=h.values,
                       name="History (30d)",
                       line=dict(color="black")))
        fig.add_trace(
            go.Scatter(x=fdf.index,
                       y=fdf[f"{ens}_upper_95"],
                       line=dict(width=0),
                       showlegend=False))
        fig.add_trace(
            go.Scatter(x=fdf.index,
                       y=fdf[f"{ens}_lower_95"],
                       fill="tonexty",
                       fillcolor="rgba(0,0,255,0.10)",
                       line=dict(width=0),
                       name="95%"))
        fig.add_trace(
            go.Scatter(x=fdf.index,
                       y=fdf[f"{ens}_upper_80"],
                       line=dict(width=0),
                       showlegend=False))
        fig.add_trace(
            go.Scatter(x=fdf.index,
                       y=fdf[f"{ens}_lower_80"],
                       fill="tonexty",
                       fillcolor="rgba(0,0,255,0.20)",
                       line=dict(width=0),
                       name="80%"))
        fig.add_trace(
            go.Scatter(x=fdf.index,
                       y=fdf[f"{ens}_yhat"],
                       name=ens,
                       line=dict(color="blue")))
        fig.update_layout(title=f"Sales Forecast — {ens}",
                          xaxis_title="Date",
                          yaxis_title="Sales (₹)")
        fig.write_html(path)

    def write_summary(path, label, active, ts, holdout_df, wf_df, weights, fdf,
                      failures, guard_msgs):
        lines = [
            f"=== {label} ===", f"Active models: {active}",
            f"Data: {len(ts)} days ({ts.index.min().date()} → {ts.index.max().date()})",
            f"Daily revenue: mean ₹{ts.mean():,.0f} | min ₹{ts.min():,.0f} | max ₹{ts.max():,.0f}",
            "", "── Holdout metrics (WAPE ↑ low = better) ──",
            holdout_df.round(2).to_string(), "", "── Walk-forward metrics ──",
            wf_df.round(2).to_string(), "", "── Ensemble weights ──",
            pd.DataFrame(weights).round(4).to_string(), "",
            "── Forecast summary (31-day) ──"
        ]
        for v in ["A", "B", "C", "D"]:
            col = f"Ensemble_{v}_yhat"
            if col in fdf.columns:
                lines.append(
                    f"Ensemble_{v}: sum ₹{fdf[col].sum():,.0f} | mean ₹{fdf[col].mean():,.0f} "
                    f"| min ₹{fdf[col].min():,.0f} | max ₹{fdf[col].max():,.0f}"
                )
        ens_cols = [
            f"Ensemble_{v}" for v in "ABCD"
            if f"Ensemble_{v}_yhat" in fdf.columns
        ]
        if ens_cols:
            best_ens = holdout_df.loc[holdout_df.index.isin(ens_cols)].index[0]
            lines += [
                "", f"Best ensemble by holdout WAPE: {best_ens}",
                f"Best overall by holdout WAPE: {holdout_df.index[0]}"
            ]
        if failures:
            lines += ["", "── Model failures (fallback used) ──"]
            for f in failures:
                lines.append(f"- {f['model']}: {f['error']}")
        if guard_msgs:
            lines += ["", "── Guard warnings ──"]
            lines += [f"- {m}" for m in guard_msgs]
        lines += [
            "", "Note: Ensemble intervals assume independent model errors "
            "and have not been empirically calibrated."
        ]
        with open(path, "w") as fh:
            fh.write("\n".join(lines))

    # === CELL 12 ===
    # ── Cell 13 ─ Orchestrator (failure-aware) ──────────────────────────────
    def run_config(active_models, label=None):
        if label is None:
            label = "run_" + "-".join(active_models)
        run_dir = os.path.join(OUTPUT_DIR, label)
        os.makedirs(run_dir, exist_ok=True)

        fh = logging.FileHandler(os.path.join(run_dir, "run.log"), mode="w")
        fh.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s"))
        logging.getLogger().addHandler(fh)

        guard_msgs, failures = [], []

        try:
            logger.info(f"=== {label} ===")
            logger.info(f"Active models: {active_models}")

            future_dates = pd.date_range(FORECAST_START,
                                         FORECAST_END,
                                         freq="D")
            guard_msgs += guard_g8_window(future_dates, ts)

            train = ts.iloc[:-HOLDOUT]
            test = ts.iloc[-HOLDOUT:]
            guard_msgs += guard_g7_split(train, test)

            # ── 1. Holdout predictions (track failures) ──────────────────────
            holdout_preds = {}
            holdout_failed = {}
            for name in active_models:
                logger.info(f"[Holdout] Fitting {name}…")
                pred, _, failed = safe_fit_and_forecast(name,
                                                        train,
                                                        test.index,
                                                        residual_sigma=None,
                                                        failures=failures)
                holdout_preds[name] = pred
                holdout_failed[name] = failed
                if failed:
                    logger.warning(
                        f"[Holdout] {name} FAILED — excluding from scoring")
                guard_msgs += guard_g1_bounds(f"{name}@holdout", pred, train)
                guard_msgs += guard_g3_finite(f"{name}@holdout", pred)

            # ── 2. Walk-forward (track failures per fold) ────────────────────
            wf_predictions = {n: [] for n in active_models}
            wf_fold_failed = {n: [] for n in active_models}
            wf_actual = []
            for fold, (tr_idx, te_idx) in enumerate(TimeSeriesSplit(
                    n_splits=N_SPLITS,
                    test_size=WF_TEST_SIZE).split(ts.iloc[:-HOLDOUT]),
                                                    start=1):
                train_fold = ts.iloc[tr_idx]
                test_fold = ts.iloc[te_idx]
                logger.info(
                    f"[WF fold {fold}] train={len(train_fold)} test={len(test_fold)}"
                )
                wf_actual.append(test_fold)
                for name in active_models:
                    pred, _, failed = safe_fit_and_forecast(
                        name,
                        train_fold,
                        test_fold.index,
                        residual_sigma=None,
                        failures=failures)
                    wf_predictions[name].append(pred)
                    wf_fold_failed[name].append(failed)

            wf_actual_all = pd.concat(wf_actual).sort_index()
            wf_stitched = {
                n: pd.concat(v).sort_index()
                for n, v in wf_predictions.items()
            }

            # A model is WF-valid ONLY if it fitted in every fold
            wf_valid_model = {
                n: not any(wf_fold_failed[n])
                for n in active_models
            }
            valid_models = [
                n for n in active_models
                if wf_valid_model[n] and not holdout_failed[n]
            ]
            logger.info(
                f"[Validity] valid={valid_models} "
                f"invalid={[n for n in active_models if n not in valid_models]}"
            )

            if not valid_models:
                raise RuntimeError(f"All models failed — nothing to score.")

            # ── 3. Residual sigma from WF residuals (valid models only) ─────
            residual_sigma = {}
            for name in valid_models:
                if name in ["RandomForest", "Ridge", "LSTM"]:
                    wf_resid = wf_actual_all.values - wf_stitched[name].values
                    residual_sigma[name] = float(np.std(wf_resid,
                                                        ddof=1)) or 1.0
            logger.info(
                f"[Intervals] σ from WF residuals: "
                f"{ {k: round(v) for k, v in residual_sigma.items()} }")

            # ── 4. WF metrics → ensemble weights (valid models only) ────────
            wf_rows = []
            for name in valid_models:
                m = evaluate_model(wf_actual_all.values,
                                   wf_stitched[name].values)
                m["Model"] = name
                wf_rows.append(m)
            wf_df = pd.DataFrame(wf_rows).set_index("Model").sort_values(
                "WAPE")
            wf_df.to_csv(os.path.join(run_dir, "walkforward_metrics.csv"))
            logger.info(f"WF metrics (valid models only):\n{wf_df.round(2)}")

            weights = {v: compute_ensemble_weights(wf_df, v) for v in "ABCD"}
            pd.DataFrame(weights).round(4).rename_axis("Model").to_csv(
                os.path.join(run_dir, "ensemble_weights.csv"))

            # ── V7 support ──────────────────────────────────────────────────
            pd.DataFrame({
                n: holdout_preds[n]
                for n in valid_models
            }).to_csv(os.path.join(run_dir, "holdout_predictions.csv"))
            _wf_export = pd.DataFrame(
                {n: wf_stitched[n]
                 for n in valid_models})
            _wf_export["actual"] = wf_actual_all
            _wf_export.index.name = "Date"
            _wf_export.to_csv(
                os.path.join(run_dir, "walkforward_predictions.csv"))
            logger.info(
                f"[V7] Saved walkforward_predictions.csv ({_wf_export.shape})")

            # ── 5. Holdout metrics + ensemble (valid models only) ───────────
            hold_rows = []
            for name in valid_models:
                m = evaluate_model(test.values, holdout_preds[name].values)
                m["Model"] = name
                hold_rows.append(m)
            for v in "ABCD":
                ens = sum(weights[v][n] * holdout_preds[n]
                          for n in valid_models)
                m = evaluate_model(test.values, ens.values)
                m["Model"] = f"Ensemble_{v}"
                hold_rows.append(m)
            holdout_df = pd.DataFrame(hold_rows).set_index(
                "Model").sort_values("WAPE")
            holdout_df.to_csv(os.path.join(run_dir, "holdout_metrics.csv"))
            logger.info(
                f"Holdout metrics (valid models only):\n{holdout_df.round(2)}")

            # ── 6. Final fit (valid models only) ───────────────────────────
            final_preds, final_intervals = {}, {}
            for name in valid_models:
                logger.info(f"[Final] Fitting {name} on full history…")
                pred, intervals, failed = safe_fit_and_forecast(
                    name,
                    ts,
                    future_dates,
                    residual_sigma=residual_sigma.get(name),
                    horizon=HOLDOUT,
                    failures=failures)
                if failed:
                    logger.warning(
                        f"[Final] {name} failed on full history — excluded from final forecast"
                    )
                    continue
                final_preds[name] = pred
                final_intervals[name] = intervals
                guard_msgs += guard_g1_bounds(name, pred, ts)
                guard_msgs += guard_g2_stability(name, pred, ts)
                guard_msgs += guard_g3_finite(name, pred)

            # Rebuild valid_models in case final fit removed any
            final_valid = [n for n in valid_models if n in final_preds]
            if not final_valid:
                raise RuntimeError("No models survived final fit.")

            # ── 7. Forecast DataFrame ───────────────────────────────────────
            fdf = pd.DataFrame(index=future_dates)
            for name in final_valid:
                fdf[f"{name}_yhat"] = final_preds[name]
                for k in ["lower_80", "upper_80", "lower_95", "upper_95"]:
                    fdf[f"{name}_{k}"] = final_intervals[name][k]

            # ── 8. Ensemble forecasts (final_valid only) ────────────────────
            for v in "ABCD":
                w = {n: weights[v].get(n, 0.0) for n in final_valid}
                wsum = sum(w.values())
                if wsum <= 0:
                    continue
                w = {n: w[n] / wsum for n in final_valid}  # renormalize
                yhat = sum(w[n] * final_preds[n] for n in final_valid)
                sigma_sq = sum((w[n]**2) * (((final_intervals[n]["upper_95"] -
                                              final_intervals[n]["lower_95"]) /
                                             (2 * Z95))**2)
                               for n in final_valid)
                sigma = np.sqrt(sigma_sq)
                fdf[f"Ensemble_{v}_yhat"] = yhat
                fdf[f"Ensemble_{v}_lower_80"] = np.maximum(
                    yhat - Z80 * sigma, 0)
                fdf[f"Ensemble_{v}_upper_80"] = yhat + Z80 * sigma
                fdf[f"Ensemble_{v}_lower_95"] = np.maximum(
                    yhat - Z95 * sigma, 0)
                fdf[f"Ensemble_{v}_upper_95"] = yhat + Z95 * sigma

            fdf.index.name = "Date"
            fdf.to_csv(os.path.join(run_dir, "forecast.csv"))

            # ── 9. Config JSON ──────────────────────────────────────────────
            cfg = {
                "label": label,
                "active_models": active_models,
                "seed": SEED,
                "valid_models": final_valid,
                "excluded_models": [
                    n for n in active_models if n not in final_valid
                ],
                "forecast_start": str(FORECAST_START.date()),
                "forecast_end": str(FORECAST_END.date()),
                "forecast_days": FORECAST_DAYS,
                "holdout": HOLDOUT,
                "n_splits": N_SPLITS,
                "wf_test_size": WF_TEST_SIZE,
                "sarima_phi": SARIMA_PHI,
                "lstm_window": LSTM_WINDOW,
                "lstm_epochs": LSTM_EPOCHS,
                "interval_widen_pow": INTERVAL_WIDEN_POW,
                "residual_sigma": residual_sigma,
                "ensemble_weights": weights,
            }
            with open(os.path.join(run_dir, "config.json"), "w") as f:
                json.dump(cfg, f, indent=2, default=str)

            # ── 10. Plots ───────────────────────────────────────────────────
            ens_cols = [
                c for c in holdout_df.index if c.startswith("Ensemble_")
            ]
            best_ens = ens_cols[0] if ens_cols else None
            if best_ens:
                plot_forecast_mpl(ts, fdf, best_ens,
                                  os.path.join(run_dir, "forecast.png"))
                plot_forecast_html(ts, fdf, best_ens,
                                   os.path.join(run_dir, "forecast.html"))
            plot_per_model(ts, fdf, final_valid,
                           os.path.join(run_dir, "per_model.png"))
            plot_walkforward(wf_actual_all,
                             {n: wf_stitched[n]
                              for n in final_valid}, final_valid,
                             os.path.join(run_dir, "walkforward.png"))

            # ── 11. Summary ─────────────────────────────────────────────────
            write_summary(os.path.join(run_dir, "summary.txt"), label,
                          final_valid, ts, holdout_df, wf_df, weights, fdf,
                          failures, guard_msgs)

            logger.info(
                f"✔ Run complete: {run_dir}  (valid models: {final_valid})")
            return {
                "label": label,
                "dir": run_dir,
                "holdout_df": holdout_df,
                "wf_df": wf_df,
                "weights": weights,
                "valid_models": final_valid
            }

        finally:
            logging.getLogger().removeHandler(fh)
            fh.close()

    # === CELL 13 ===
    # ── Cell 14 ─ Execute ───────────────────────────────────────────────────
    configs = [ACTIVE_MODELS] if ACTIVE_MODELS is not None else RUN_CONFIGS
    logger.info(f"Running {len(configs)} configuration(s)…")

    results = []
    for i, cfg in enumerate(configs, 1):
        logger.info(f"\n──── Config {i}/{len(configs)}: {cfg} ────")
        try:
            results.append(run_config(cfg))
        except Exception as e:
            logger.error(f"Config {cfg} FAILED: {e}")
            logger.error(traceback.format_exc())

    print("\n=== Batch complete ===")
    for r in results:
        if r is None: continue
        best_ens = [
            i for i in r["holdout_df"].index if i.startswith("Ensemble_")
        ][0]
        print(
            f"{r['label']:<55s} best overall={r['holdout_df'].index[0]:<18s} "
            f"best ensemble={best_ens} (holdout WAPE {r['holdout_df'].loc[best_ens,'WAPE']:.2f})"
        )

    # === CELL 15 ===
    # ── Cell 15 ─ Imports ────────────────────────────────────────────────────
    import os, json, re, warnings
    import numpy as np
    import pandas as pd
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    from datetime import datetime

    warnings.filterwarnings("ignore")

    # === CELL 16 ===
    # ── Cell 16 ─ Configuration ──────────────────────────────────────────────
    BASE_DIR = os.getcwd()
    RESULTS_DIR = os.path.join(BASE_DIR, "Petrol_Pump_Analytics",
                               "Forecast_Results")
    COMPARISON_DIR = os.path.join(RESULTS_DIR, "_comparison")
    SALES_PATH = os.path.join(BASE_DIR, "Day_Wise_Sales_Report_fixed.csv")
    TARGET = "Total Sale Amount (₹)"

    os.makedirs(COMPARISON_DIR, exist_ok=True)

    REQUIRED_FILES = [
        "config.json",
        "forecast.csv",
        "holdout_metrics.csv",
        "walkforward_metrics.csv",
        "summary.txt",
    ]
    EXCLUDE_DIRS = {"_comparison"
                    }  # Q12 ok — everything else is auto-discovered
    HISTORY_TAIL_DAYS = 30

    VARIANTS = ["A", "B", "C", "D"]
    DASH_MAP = {"A": "solid", "B": "dash", "C": "dot", "D": "dashdot"}
    RUN_COLORS = [
        "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b",
        "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"
    ]

    print("Results directory:", RESULTS_DIR)
    print("Comparison output:", COMPARISON_DIR)

    # === CELL 17 ===
    # ── Cell 17 ─ Parsing & discovery ────────────────────────────────────────
    def parse_section(path, header):
        """Extract bullet lines under a ── header ── section."""
        if not os.path.exists(path):
            return []
        out, active = [], False
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.strip().startswith(header):
                    active = True
                    continue
                if active:
                    if line.startswith("──") or line.startswith("=== "):
                        break
                    if line.strip().startswith("- "):
                        out.append(line.strip()[2:].strip())
        return out

    def parse_guard_warnings(path):
        return parse_section(path, "── Guard warnings")

    def parse_failures(path):
        return parse_section(path, "── Model failures")

    def get_best_ensemble(holdout_df):
        ens = holdout_df[holdout_df.index.astype(str).str.startswith(
            "Ensemble_")]
        if len(ens) == 0:
            return "A"
        return str(ens["WAPE"].idxmin()).replace("Ensemble_", "")

    def discover_runs(results_dir, required, exclude):
        runs, skipped = [], []
        for entry in sorted(os.listdir(results_dir)):
            full = os.path.join(results_dir, entry)
            if not os.path.isdir(full) or entry in exclude or entry.startswith(
                    ".") or entry.startswith("_"):
                continue
            missing = [
                f for f in required
                if not os.path.exists(os.path.join(full, f))
            ]
            if missing:
                skipped.append({"name": entry, "reason": f"missing {missing}"})
                continue
            runs.append(entry)
        return runs, skipped

    # === CELL 18 ===
    # ── Cell 18 ─ Load runs ──────────────────────────────────────────────────
    def evaluate_wape(actual, pred):
        actual, pred = np.asarray(actual, float), np.asarray(pred, float)
        return float(
            np.abs(actual - pred).sum() / max(np.abs(actual).sum(), 1e-8) *
            100)

    def evaluate_rmse(actual, pred):
        actual, pred = np.asarray(actual, float), np.asarray(pred, float)
        return float(np.sqrt(np.mean((actual - pred)**2)))

    class Run:

        def __init__(self, path):
            self.path = path
            self.label = os.path.basename(path)
            with open(os.path.join(path, "config.json"),
                      encoding="utf-8") as f:
                self.config = json.load(f)
            self.active_models = list(self.config.get("active_models", []))
            self.forecast = pd.read_csv(os.path.join(path, "forecast.csv"),
                                        parse_dates=["Date"],
                                        index_col="Date")
            self.holdout_df = pd.read_csv(os.path.join(path,
                                                       "holdout_metrics.csv"),
                                          index_col="Model")
            self.wf_df = pd.read_csv(os.path.join(path,
                                                  "walkforward_metrics.csv"),
                                     index_col="Model")
            self.weights = pd.read_csv(os.path.join(path,
                                                    "ensemble_weights.csv"),
                                       index_col="Model")
            self.guard_warnings = parse_guard_warnings(
                os.path.join(path, "summary.txt"))
            self.failures = parse_failures(os.path.join(path, "summary.txt"))

            # ── Walk-forward predictions (needed to compute ensemble WF WAPE) ─
            wf_path = os.path.join(path, "walkforward_predictions.csv")
            self.wf_predictions = (pd.read_csv(
                wf_path, parse_dates=["Date"], index_col="Date")
                                   if os.path.exists(wf_path) else None)

            # ── Compute WF WAPE for each ensemble variant ─────────────────────
            # WF WAPE for ensembles is not in wf_df — we compute it here by
            # combining stitched WF predictions with the run's saved weights.
            # This is the *selection metric*: the ensemble variant we'd actually deploy.
            self.wf_ensemble_metrics = {
            }  # {"A": {"WAPE":..., "RMSE":...}, ...}
            if self.wf_predictions is not None and "actual" in self.wf_predictions.columns:
                actual = self.wf_predictions["actual"].values
                for variant in ["A", "B", "C", "D"]:
                    if variant not in self.weights.columns:
                        continue
                    w = self.weights[variant].to_dict()
                    # Only combine models present in both weights and predictions
                    combo = None
                    for model in self.active_models:
                        if model not in self.wf_predictions.columns:
                            continue
                        if model not in w:
                            continue
                        contrib = w[model] * self.wf_predictions[model].values
                        combo = contrib if combo is None else combo + contrib
                    if combo is None:
                        continue
                    self.wf_ensemble_metrics[variant] = {
                        "WAPE": evaluate_wape(actual, combo),
                        "RMSE": evaluate_rmse(actual, combo),
                    }

            # ── Best variant by WF WAPE (fallback: best single-model WF) ─────
            if self.wf_ensemble_metrics:
                self.best_variant = min(
                    self.wf_ensemble_metrics,
                    key=lambda v: self.wf_ensemble_metrics[v]["WAPE"],
                )
                self.best_wf_wape = self.wf_ensemble_metrics[
                    self.best_variant]["WAPE"]
                self.selection_source = "ensemble"
            else:
                # Legacy runs without walkforward_predictions.csv → fallback
                self.best_variant = "A"
                self.best_wf_wape = float(self.wf_df["WAPE"].min())
                self.selection_source = "single-model (legacy)"

            # Holdout WAPE of the *selected* variant = honest performance estimate
            row_holdout = f"Ensemble_{self.best_variant}"
            if row_holdout in self.holdout_df.index:
                self.best_holdout_wape = float(self.holdout_df.loc[row_holdout,
                                                                   "WAPE"])
            else:
                self.best_holdout_wape = float(self.holdout_df["WAPE"].min())

            # Convenience: WF WAPE for the best single model (for reporting)
            self.best_single_wf_wape = float(self.wf_df["WAPE"].min()) if len(
                self.wf_df) else float("nan")

    run_names, skipped_runs = discover_runs(RESULTS_DIR, REQUIRED_FILES,
                                            EXCLUDE_DIRS)
    if not run_names:
        raise RuntimeError(f"No valid runs found in {RESULTS_DIR}")

    runs = [Run(os.path.join(RESULTS_DIR, n)) for n in run_names]
    runs.sort(key=lambda r: r.best_wf_wape)  # rank by ensemble WF WAPE
    COLOR_MAP = {
        r.label: RUN_COLORS[i % len(RUN_COLORS)]
        for i, r in enumerate(runs)
    }

    print(
        f"Loaded {len(runs)} run(s)  [ranked by ensemble WF WAPE — selection metric]"
    )
    print(
        f"{'#':<3} {'run':<60} {'sel':<10} {'WF':>7} {'hold':>7}  {'best-single-WF':>14}"
    )
    for i, r in enumerate(runs, 1):
        print(f"{i:<3} {r.label:<60} "
              f"Ens {r.best_variant:<6} "
              f"{r.best_wf_wape:>7.2f} {r.best_holdout_wape:>7.2f}  "
              f"{r.best_single_wf_wape:>14.2f}   "
              f"[{r.selection_source}]")
    if skipped_runs:
        print(f"\nSkipped {len(skipped_runs)} folder(s):")
        for s in skipped_runs:
            print(f"  ⚠️  {s['name']}: {s['reason']}")

    # === CELL 19 ===
    # ── Cell 19 ─ History context ────────────────────────────────────────────
    hist_tail = None
    if os.path.exists(SALES_PATH):
        s = pd.read_csv(SALES_PATH)
        s["Date"] = pd.to_datetime(s["Date"], errors="coerce")
        s[TARGET] = pd.to_numeric(s[TARGET], errors="coerce")
        s = s.dropna(subset=["Date", TARGET])
        ts = s.groupby("Date")[TARGET].sum().sort_index().asfreq("D")
        hist_tail = ts.iloc[-HISTORY_TAIL_DAYS:]
        print(
            f"History tail loaded: {len(hist_tail)} days ending {hist_tail.index.max().date()}"
        )
    else:
        print("⚠️ SALES_PATH not found — history overlay disabled in plots.")

    # === CELL 20 ===
    # ── Cell 20 ─ Master metrics table ───────────────────────────────────────
    long_rows, wide_rows = [], []

    for r in runs:
        for model in r.holdout_df.index:
            h = r.holdout_df.loc[model]
            w = r.wf_df.loc[model] if model in r.wf_df.index else None
            for split, m in [("holdout", h), ("wf", w)]:
                if m is None:
                    continue
                long_rows.append({
                    "run": r.label,
                    "model": model,
                    "split": split,
                    "MAE": m["MAE"],
                    "RMSE": m["RMSE"],
                    "MAPE": m["MAPE"],
                    "WAPE": m["WAPE"]
                })
            wide_rows.append({
                "run": r.label,
                "model": model,
                "holdout_MAE": h["MAE"],
                "holdout_RMSE": h["RMSE"],
                "holdout_MAPE": h["MAPE"],
                "holdout_WAPE": h["WAPE"],
                "wf_MAE": w["MAE"] if w is not None else np.nan,
                "wf_RMSE": w["RMSE"] if w is not None else np.nan,
                "wf_MAPE": w["MAPE"] if w is not None else np.nan,
                "wf_WAPE": w["WAPE"] if w is not None else np.nan,
            })

    master_long = pd.DataFrame(long_rows)
    master_wide = pd.DataFrame(wide_rows)
    master_wide["rank_holdout"] = master_wide.groupby(
        "run")["holdout_WAPE"].rank(method="min").astype(int)

    print(f"Master table: {len(master_wide)} (run × model) rows, "
          f"{master_wide['run'].nunique()} runs")
    display(
        master_wide.sort_values(["holdout_WAPE"
                                 ]).round(2).reset_index(drop=True))

    # === CELL 21 ===
    # ── Cell 21 ─ Ranking (by WF WAPE) + recommendation ────────────────────
    rank_rows = []
    for i, r in enumerate(runs, 1):
        rank_rows.append({
            "rank": i,
            "run": r.label,
            "best_variant": r.best_variant,
            "wf_WAPE": r.best_wf_wape,  # selection metric
            "holdout_WAPE": r.best_holdout_wape,  # performance estimate
            "gap_wf_holdout": r.best_holdout_wape - r.best_wf_wape,
            "forecast_total": r.forecast[f"Ensemble_{r.best_variant}_yhat"].
            sum(),
            "forecast_mean": r.forecast[f"Ensemble_{r.best_variant}_yhat"].
            mean(),
            "guard_warnings": len(r.guard_warnings),
            "model_failures": len(r.failures),
            "active_models": len(r.active_models),
        })
    ranking = pd.DataFrame(rank_rows)
    display(ranking.round(2).to_string(index=False))

    # ── 3-row shortlist (with caveat flag) ────────────────────────────────
    SHORTLIST_N = min(3, len(ranking))
    shortlist = ranking.head(SHORTLIST_N).copy()

    # Flag runs whose holdout vs WF gap exceeds 2 pp — sign of overfitting or luck
    shortlist["caveat"] = shortlist["gap_wf_holdout"].apply(
        lambda g: "⚠️ holdout–WF gap > 2 pp" if g > 2.0 else "")

    rec_lines = [
        "=" * 72,
        f"SHORTLIST — top {SHORTLIST_N} configs by WF WAPE (selection metric)",
        "=" * 72
    ]
    for _, row in shortlist.iterrows():
        rec_lines.append(f"  #{row['rank']}  {row['run']}")
        rec_lines.append(f"        Ensemble {row['best_variant']}  |  "
                         f"WF WAPE {row['wf_WAPE']:.2f}%  →  "
                         f"holdout WAPE {row['holdout_WAPE']:.2f}%")
        rec_lines.append(
            f"        31-day total: ₹{row['forecast_total']:,.0f}  "
            f"(daily mean ₹{row['forecast_mean']:,.0f})  "
            f"| guards: {row['guard_warnings']}, failures: {row['model_failures']}"
        )
        if row["caveat"]:
            rec_lines.append(f"        {row['caveat']}")
        rec_lines.append("")

    # Warn if top 3 are within noise (WF WAPE range < 0.5 pp)
    top_wf = shortlist["wf_WAPE"].values
    if len(top_wf) >= 2 and (top_wf.max() - top_wf.min()) < 0.5:
        rec_lines.append(
            f"⚠️  Top {SHORTLIST_N} are within {top_wf.max() - top_wf.min():.2f} pp "
            f"WF WAPE — statistically indistinguishable. Pick by simplicity/robustness."
        )
    else:
        rec_lines.append(
            f"✓  Top of shortlist leads by "
            f"{top_wf[1] - top_wf[0]:.2f} pp over #{2} on WF WAPE."
            if len(top_wf) >= 2 else "")

    recommendation_text = "\n".join(rec_lines)
    print("\n" + recommendation_text)

    # === CELL 22 ===
    # ── Cell 22 ─ Ranking + dual recommendation ────────────────────────────
    rank_rows = []
    for i, r in enumerate(runs, 1):
        rank_rows.append({
            "rank_by_wf": i,
            "run": r.label,
            "best_variant": r.best_variant,
            "wf_WAPE": r.best_wf_wape,
            "holdout_WAPE": r.best_holdout_wape,
            "gap_wf_holdout": r.best_holdout_wape - r.best_wf_wape,
            "forecast_total": r.forecast[f"Ensemble_{r.best_variant}_yhat"].
            sum(),
            "forecast_mean": r.forecast[f"Ensemble_{r.best_variant}_yhat"].
            mean(),
            "guard_warnings": len(r.guard_warnings),
            "model_failures": len(r.failures),
            "active_models": len(r.active_models),
        })
    ranking = pd.DataFrame(rank_rows)

    # Add holdout rank
    ranking["rank_by_holdout"] = ranking["holdout_WAPE"].rank(
        method="min").astype(int)
    ranking = ranking.sort_values("wf_WAPE").reset_index(drop=True)

    display(ranking.round(2).to_string(index=False))

    # ── Dual recommendation ───────────────────────────────────────────────
    best_wf = ranking.sort_values("wf_WAPE").iloc[0]
    best_holdout = ranking.sort_values("holdout_WAPE").iloc[0]

    rec_lines = [
        "=" * 72, "RECOMMENDATION — dual (selection vs deployment)", "=" * 72,
        "", "Best by WF WAPE (selection metric, per review):",
        f"  Run          : {best_wf['run']}",
        f"  Ensemble     : {best_wf['best_variant']}",
        f"  WF WAPE      : {best_wf['wf_WAPE']:.2f}%   (selection)",
        f"  Holdout WAPE : {best_wf['holdout_WAPE']:.2f}%   (estimate)",
        f"  Gap WF→hold  : {best_wf['gap_wf_holdout']:+.2f} pp",
        f"  31-day total: ₹{best_wf['forecast_total']:,.0f}", "",
        "Best by Holdout WAPE (honest estimate, deployment candidate):",
        f"  Run          : {best_holdout['run']}",
        f"  Ensemble     : {best_holdout['best_variant']}",
        f"  Holdout WAPE : {best_holdout['holdout_WAPE']:.2f}%   (honest)",
        f"  WF WAPE      : {best_holdout['wf_WAPE']:.2f}%   (selection — was optimistic)",
        f"  Gap WF→hold  : {best_holdout['gap_wf_holdout']:+.2f} pp",
        f"  31-day total: ₹{best_holdout['forecast_total']:,.0f}", ""
    ]

    if best_wf["run"] != best_holdout["run"]:
        rec_lines += [
            "⚠️  WF and holdout disagree on the winner.",
            f"   Deploy {best_holdout['run']} (holdout {best_holdout['holdout_WAPE']:.2f}% "
            f"vs {best_wf['holdout_WAPE']:.2f}% for the WF-winner).",
            f"   With a {HOLDOUT}-day holdout, differences below ~2–3 pp are "
            f"within sampling noise.",
        ]
    else:
        rec_lines.append(
            f"✓  Both metrics agree: {best_wf['run']} is the winner.")

    if best_wf["guard_warnings"] > 0 or best_wf["model_failures"] > 0:
        rec_lines.append("")
        rec_lines.append(
            f"Caveat: WF-winner has {best_wf['guard_warnings']} guard warning(s) "
            f"and {best_wf['model_failures']} failure(s).")

    recommendation_text = "\n".join(rec_lines)
    print("\n" + recommendation_text)

    # Save
    ranking.to_csv(os.path.join(COMPARISON_DIR, "ranking.csv"), index=False)
    with open(os.path.join(COMPARISON_DIR, "recommendation.txt"),
              "w",
              encoding="utf-8") as f:
        f.write(recommendation_text)
    print(f"\n✔ Saved: {COMPARISON_DIR}/ranking.csv")
    print(f"✔ Saved: {COMPARISON_DIR}/recommendation.txt")

    # === CELL 23 ===
    # ── Cell 23 ─ Plot helpers ───────────────────────────────────────────────
    def make_preset_menus(specs):
        """specs: list of dicts. Keys used:
             is_hist (bool)          — always visible
             is_best (bool)          — True on the ★ variant of each run
             is_starred (bool)       — user-flagged run (reserved; defaults to is_best)
        Returns Plotly updatemenus with preset views incl. '★ Best only'.
        """

        def vis(mode):
            out = []
            for s in specs:
                if s.get("is_hist"):
                    out.append(True)
                    continue
                if mode == "all":
                    out.append(True)
                elif mode == "none":
                    out.append(False)
                elif mode == "starred":
                    # starred = best variant per run (or explicit user flag if set)
                    out.append(
                        bool(s.get("is_starred", s.get("is_best", False))))
                elif mode == "best":
                    out.append(bool(s.get("is_best", False)))
                elif mode in ("A", "B", "C", "D"):
                    out.append(s.get("variant") == mode)
                else:
                    out.append(True)
            return out

        return [
            dict(
                type="dropdown",
                direction="down",
                x=1.02,
                y=1.0,
                xanchor="left",
                buttons=[
                    dict(label="All",
                         method="update",
                         args=[{
                             "visible": vis("all")
                         }]),
                    dict(label="★ Best only",
                         method="update",
                         args=[{
                             "visible": vis("starred")
                         }]),
                    dict(label="Best per run",
                         method="update",
                         args=[{
                             "visible": vis("best")
                         }]),
                    dict(label="Only A",
                         method="update",
                         args=[{
                             "visible": vis("A")
                         }]),
                    dict(label="Only B",
                         method="update",
                         args=[{
                             "visible": vis("B")
                         }]),
                    dict(label="Only C",
                         method="update",
                         args=[{
                             "visible": vis("C")
                         }]),
                    dict(label="Only D",
                         method="update",
                         args=[{
                             "visible": vis("D")
                         }]),
                    dict(label="Hide all",
                         method="update",
                         args=[{
                             "visible": vis("none")
                         }]),
                ],
            )
        ]

    def finalize(fig, title, xlab, ylab):
        fig.update_layout(
            title=title,
            xaxis_title=xlab,
            yaxis_title=ylab,
            legend=dict(groupclick="toggleitem", itemclick="toggle"),
            hovermode="x unified",
            height=620,
            margin=dict(r=140),
        )

    # === CELL 24 ===
    # ── Cell 24 ─ Best overall run + model (ranked by WF WAPE) ─────────────
    def best_overall(runs):
        """
        Ranks all (run, row) pairs by WF WAPE — the unbiased selection metric.
        Holdout WAPE is carried alongside as the honest performance estimate.
        Tie-breakers: holdout WAPE, then fewer guard warnings, then fewer failures.
        """
        best = None
        for r in runs:
            g, f_ = len(r.guard_warnings), len(r.failures)
            for row_name in r.wf_df.index:
                if row_name not in r.holdout_df.index:
                    continue
                w = r.wf_df.loc[row_name]
                h = r.holdout_df.loc[row_name]
                c = {
                    "run": r.label,
                    "model": row_name,
                    "wf_WAPE": float(w["WAPE"]),
                    "wf_RMSE": float(w["RMSE"]),
                    "wf_MAE": float(w["MAE"]),
                    "wf_MAPE": float(w["MAPE"]),
                    "holdout_WAPE": float(h["WAPE"]),
                    "holdout_RMSE": float(h["RMSE"]),
                    "holdout_MAE": float(h["MAE"]),
                    "holdout_MAPE": float(h["MAPE"]),
                    "gap_wf_holdout": float(h["WAPE"] - w["WAPE"]),
                    "guard_warnings": g,
                    "model_failures": f_,
                    "is_ensemble": str(row_name).startswith("Ensemble_"),
                }
                if best is None:
                    best = c
                    continue
                key_new = (c["wf_WAPE"], c["holdout_WAPE"],
                           c["guard_warnings"], c["model_failures"])
                key_old = (best["wf_WAPE"], best["holdout_WAPE"],
                           best["guard_warnings"], best["model_failures"])
                if key_new < key_old:
                    best = c
        return best

    best = best_overall(runs)

    line = "─" * 78
    print(line)
    print(
        "  BEST OVERALL  (ranked by WF WAPE — holdout WAPE shown as honest estimate)"
    )
    print(line)
    print(f"  Run           : {best['run']}")
    print(f"  Model         : {best['model']}" +
          ("   (ensemble)" if best["is_ensemble"] else ""))
    print(f"  WF WAPE       : {best['wf_WAPE']:.2f}%   (selection metric)")
    print(
        f"  Holdout WAPE  : {best['holdout_WAPE']:.2f}%   (unbiased performance estimate)"
    )
    print(f"  Gap WF→holdout: {best['gap_wf_holdout']:+.2f} pp")
    print(
        f"  Holdout RMSE  : ₹{best['holdout_RMSE']:,.0f}  |  MAE ₹{best['holdout_MAE']:,.0f}  "
        f"|  MAPE {best['holdout_MAPE']:.2f}%")
    print(
        f"  Warnings      : {best['guard_warnings']} guard · {best['model_failures']} failure"
    )
    print(line)

    if best["gap_wf_holdout"] > 2.0:
        print(
            f"  ⚠️  Holdout is {best['gap_wf_holdout']:.2f} pp worse than WF — "
            f"consider the second-best as a hedge.")

    best_df = pd.DataFrame([{
        "rank": 1,
        **best,
    }])
    print("\nStructured result:")
    display(best_df.round(2))

    best_csv = os.path.join(COMPARISON_DIR, "best_overall.csv")
    best_df.to_csv(best_csv, index=False)
    print(f"✔ Saved: {best_csv}")

    # Also save the 3-row shortlist
    shortlist_csv = os.path.join(COMPARISON_DIR, "shortlist_top3.csv")
    shortlist.to_csv(shortlist_csv, index=False)
    print(f"✔ Saved: {shortlist_csv}")

    # === CELL 25 ===
    # ── Cell 25 ─ V1 metrics bar ────────────────────────────────────────────
    fig_v1 = go.Figure()

    for r in runs:
        ens_rows = r.holdout_df[r.holdout_df.index.astype(str).str.startswith(
            "Ensemble_")]
        fig_v1.add_trace(
            go.Bar(
                x=[r.label],
                y=[ens_rows["WAPE"].min()],
                name=f"{r.label} | WAPE",
                marker_color=COLOR_MAP[r.label],
                hovertemplate=f"{r.label}<br>WAPE: %{{y:.2f}}%<extra></extra>",
                showlegend=True,
            ))
        fig_v1.add_trace(
            go.Bar(
                x=[r.label],
                y=[ens_rows["RMSE"].min()],
                name=f"{r.label} | RMSE",
                marker_color=COLOR_MAP[r.label],
                marker_pattern_shape="/",
                opacity=0.7,
                hovertemplate=f"{r.label}<br>RMSE: ₹%{{y:,.0f}}<extra></extra>",
                showlegend=False,
                yaxis="y2",
            ))

    fig_v1.update_layout(
        barmode="group",
        yaxis=dict(title="Holdout WAPE (%)", side="left"),
        yaxis2=dict(title="Holdout RMSE (₹)",
                    overlaying="y",
                    side="right",
                    showgrid=False),
    )
    finalize(fig_v1, "V1 — Master metrics (best ensemble per run)", "Run",
             "WAPE (%)")
    fig_v1.show()

    # === CELL 26 ===
    # ── Cell 26 ─ V2 forecast overlay ──────────────────────────────────────
    fig_v2 = go.Figure()
    specs_v2 = []

    if hist_tail is not None:
        fig_v2.add_trace(
            go.Scatter(
                x=hist_tail.index,
                y=hist_tail.values,
                name="History (30d)",
                line=dict(color="black", width=2),
                hovertemplate=
                "History<br>%{x|%Y-%m-%d}: ₹%{y:,.0f}<extra></extra>",
            ))
        specs_v2.append({"is_hist": True})

    for r in runs:
        for v in VARIANTS:
            col = f"Ensemble_{v}_yhat"
            if col not in r.forecast.columns:
                continue
            is_best = (v == r.best_variant)
            fig_v2.add_trace(
                go.Scatter(
                    x=r.forecast.index,
                    y=r.forecast[col],
                    name=f"{r.label} | Ens {v}" + (" ★" if is_best else ""),
                    legendgroup=r.label,
                    line=dict(color=COLOR_MAP[r.label],
                              dash=DASH_MAP[v],
                              width=1.5),
                    visible=True,
                    hovertemplate=
                    f"{r.label} | Ens {v}<br>%{{x|%Y-%m-%d}}: ₹%{{y:,.0f}}<extra></extra>",
                ))
            specs_v2.append({"run": r.label, "variant": v, "is_best": is_best})

    fig_v2.update_layout(updatemenus=make_preset_menus(specs_v2))
    finalize(
        fig_v2,
        "V2 — Forecast overlay (all runs, all variants — click legend to toggle)",
        "Date", "Sales (₹)")
    fig_v2.show()

    # === CELL 27 ===
    # ── Cell 27 ─ V3 variant comparison ────────────────────────────────────
    fig_v3 = go.Figure()
    for v in VARIANTS:
        x, y, txt = [], [], []
        for r in runs:
            row = f"Ensemble_{v}"
            if row in r.holdout_df.index:
                x.append(r.label)
                y.append(r.holdout_df.loc[row, "WAPE"])
                txt.append(f"{r.label}<br>Ens {v}<br>WAPE {y[-1]:.2f}%<br>"
                           f"RMSE ₹{r.holdout_df.loc[row,'RMSE']:,.0f}")
        fig_v3.add_trace(
            go.Bar(
                x=x,
                y=y,
                name=f"Ensemble {v}",
                marker_color=[COLOR_MAP[l] for l in x],
                marker_pattern_shape={
                    "A": "",
                    "B": "/",
                    "C": ".",
                    "D": "x"
                }[v],
                text=txt,
                hovertemplate="%{text}<extra></extra>",
            ))
    fig_v3.update_layout(barmode="group")
    finalize(fig_v3, "V3 — Holdout WAPE by ensemble variant per run", "Run",
             "Holdout WAPE (%)")
    fig_v3.show()

    # === CELL 28 ===
    # ── Cell 28 ─ V4 heatmap ──────────────────────────────────────────────
    all_models_v4 = sorted({m for r in runs for m in r.holdout_df.index})
    z_v4, text_v4 = [], []
    for r in runs:
        row, trow = [], []
        for m in all_models_v4:
            val = r.holdout_df.loc[
                m, "WAPE"] if m in r.holdout_df.index else np.nan
            row.append(val)
            trow.append(f"{r.label}<br>{m}<br>WAPE {val:.2f}%"
                        if not np.isnan(val) else "")
        z_v4.append(row)
        text_v4.append(trow)

    fig_v4 = go.Figure(
        go.Heatmap(
            z=z_v4,
            x=all_models_v4,
            y=[r.label for r in runs],
            text=text_v4,
            hovertemplate="%{text}<extra></extra>",
            colorscale="RdYlGn_r",
            zmid=np.nanmedian(z_v4),
            colorbar=dict(title="Holdout WAPE (%)"),
        ))
    finalize(fig_v4, "V4 — Holdout WAPE: all runs × all models/ensembles",
             "Model / Ensemble", "Run")
    fig_v4.show()

    # === CELL 29 ===
    # ── Cell 29 ─ V5 uncertainty bands ────────────────────────────────────
    fig_v5 = go.Figure()
    specs_v5 = []
    for r in runs:
        for v in VARIANTS:
            lo, hi = f"Ensemble_{v}_lower_95", f"Ensemble_{v}_upper_95"
            if lo not in r.forecast.columns:
                continue
            width = r.forecast[hi] - r.forecast[lo]
            fig_v5.add_trace(
                go.Scatter(
                    x=r.forecast.index,
                    y=width.values,
                    name=f"{r.label} | Ens {v}" +
                    (" ★" if v == r.best_variant else ""),
                    legendgroup=r.label,
                    line=dict(color=COLOR_MAP[r.label],
                              dash=DASH_MAP[v],
                              width=1.5),
                    visible=True,
                    hovertemplate=(f"{r.label} | Ens {v}<br>%{{x|%Y-%m-%d}}: "
                                   f"95% band ₹%{{y:,.0f}}<extra></extra>"),
                ))
            specs_v5.append({
                "run": r.label,
                "variant": v,
                "is_best": v == r.best_variant
            })
    fig_v5.update_layout(updatemenus=make_preset_menus(specs_v5))
    finalize(fig_v5, "V5 — 95% band width over the 31-day forecast", "Date",
             "Band width (₹)")
    fig_v5.show()

    # === CELL 30 ===
    # ── Cell 30 ─ V6 scatter ──────────────────────────────────────────────
    fig_v6 = go.Figure()
    for r in runs:
        total = r.forecast[f"Ensemble_{r.best_variant}_yhat"].sum()
        fig_v6.add_trace(
            go.Scatter(
                x=[total],
                y=[r.best_holdout_wape],
                mode="markers+text",
                text=[r.label],
                textposition="top center",
                name=r.label,
                marker=dict(size=14,
                            color=COLOR_MAP[r.label],
                            line=dict(width=1, color="black")),
                hovertemplate=
                (f"{r.label}<br>31-day total: ₹%{{x:,.0f}}"
                 f"<br>Holdout WAPE: %{{y:.2f}}%"
                 f"<br>Guard warnings: {len(r.guard_warnings)}<extra></extra>"
                 ),
            ))
    finalize(fig_v6, "V6 — 31-day total forecast vs. holdout WAPE",
             "Total forecast (₹)", "Holdout WAPE (%)")
    fig_v6.update_layout(showlegend=False)
    fig_v6.show()

    # === CELL 31 ===
    #  Cell 31 ─ V7 WF time series ───────────────────────────────────────
    wf_runs = [r for r in runs if r.wf_predictions is not None]

    if not wf_runs:
        print("⚠️ V7 skipped — no run has walkforward_predictions.csv.")
        print(
            "   Apply the Cell 13 patch and re-run the forecast notebook to enable V7."
        )
        fig_v7 = None
    else:
        fig_v7 = go.Figure()
        specs_v7 = []
        actual = wf_runs[0].wf_predictions["actual"]
        fig_v7.add_trace(
            go.Scatter(
                x=actual.index,
                y=actual.values,
                name="Actual (stitched)",
                line=dict(color="black", width=2),
                hovertemplate=
                "Actual<br>%{x|%Y-%m-%d}: ₹%{y:,.0f}<extra></extra>",
            ))
        specs_v7.append({"is_hist": True})

        for r in wf_runs:
            w = r.weights[r.best_variant].to_dict()
            yhat = sum(w[m] * r.wf_predictions[m] for m in r.active_models
                       if m in r.wf_predictions.columns)
            fig_v7.add_trace(
                go.Scatter(
                    x=r.wf_predictions.index,
                    y=yhat.values,
                    name=f"{r.label} | Ens {r.best_variant}",
                    line=dict(color=COLOR_MAP[r.label], width=1.5),
                    hovertemplate=(
                        f"{r.label} | Ens {r.best_variant}<br>"
                        f"%{{x|%Y-%m-%d}}: ₹%{{y:,.0f}}<extra></extra>"),
                ))
            specs_v7.append({
                "run": r.label,
                "variant": r.best_variant,
                "is_best": True
            })

        fig_v7.update_layout(updatemenus=make_preset_menus(specs_v7))
        finalize(fig_v7, "V7 — Walk-forward: stitched forecasts vs actual",
                 "Date", "Sales (₹)")
        fig_v7.show()

    # === CELL 32 ===
    # C── Cell 32 ─ Aggregations ────────────────────────────────────────────
    def _agg(r, freq, method):
        cols = [
            f"Ensemble_{v}_yhat" for v in VARIANTS
            if f"Ensemble_{v}_yhat" in r.forecast.columns
        ]
        cols += [
            c for c in r.forecast.columns
            if c.endswith("_yhat") and not c.startswith("Ensemble_")
        ]
        if method == "sum":
            return r.forecast[cols].resample(freq).sum()
        return r.forecast[cols].resample(freq).mean()

    # Daily mean (one row per run × variant)
    daily_rows = []
    for r in runs:
        for v in VARIANTS:
            col = f"Ensemble_{v}_yhat"
            if col not in r.forecast.columns:
                continue
            daily_rows.append({
                "run": r.label,
                "variant": v,
                "yhat_mean": r.forecast[col].mean(),
                "yhat_sum": r.forecast[col].sum(),
            })
    daily_df = pd.DataFrame(daily_rows)

    # Weekly sums
    weekly_df = pd.concat(
        [(_agg(r, "W-SUN", "sum").assign(run=r.label).reset_index().melt(
            id_vars=["Date", "run"], var_name="column", value_name="value"))
         for r in runs],
        ignore_index=True,
    )

    # Monthly sums
    monthly_df = pd.concat(
        [(_agg(r, "MS", "sum").assign(run=r.label).reset_index().melt(
            id_vars=["Date", "run"], var_name="column", value_name="value"))
         for r in runs],
        ignore_index=True,
    )

    print("── Daily mean / 31-day total (per run × variant) ──")
    display(daily_df.round(0))

    print("\n── Monthly sums ──")
    monthly_pivot = monthly_df.pivot_table(index=["run", "column"],
                                           columns="Date",
                                           values="value")
    display(monthly_pivot.round(0))

    print("\n── Weekly sums (head) ──")
    weekly_pivot = weekly_df.pivot_table(index=["run", "column"],
                                         columns="Date",
                                         values="value")
    display(weekly_pivot.round(0))

    # === CELL 33 ===
    # ── Cell 33 ─ Best overall (models AND ensembles, dual ranking) ────────
    from datetime import datetime

    def compute_all_candidates(runs):
        """
        Returns DataFrame of every (run, model-or-ensemble) pair with
        WF WAPE and holdout WAPE. Used by the HTML best-overall banner
        and the audit table.
        """
        rows = []
        for r in runs:
            g, f_ = len(r.guard_warnings), len(r.failures)
            # Individual models (from wf_df)
            for name in r.wf_df.index:
                if name not in r.holdout_df.index:
                    continue
                w = r.wf_df.loc[name]
                h = r.holdout_df.loc[name]
                rows.append({
                    "run": r.label,
                    "candidate": name,
                    "kind": "model",
                    "is_ensemble": False,
                    "wf_WAPE": float(w["WAPE"]),
                    "holdout_WAPE": float(h["WAPE"]),
                    "gap": float(h["WAPE"] - w["WAPE"]),
                    "guard_warnings": g,
                    "model_failures": f_,
                })
            # Ensembles (from wf_ensemble_metrics, computed in Cell 18)
            for variant, wm in getattr(r, "wf_ensemble_metrics", {}).items():
                hr = f"Ensemble_{variant}"
                if hr not in r.holdout_df.index:
                    continue
                h = r.holdout_df.loc[hr]
                rows.append({
                    "run": r.label,
                    "candidate": hr,
                    "kind": "ensemble",
                    "is_ensemble": True,
                    "wf_WAPE": wm["WAPE"],
                    "holdout_WAPE": float(h["WAPE"]),
                    "gap": float(h["WAPE"] - wm["WAPE"]),
                    "guard_warnings": g,
                    "model_failures": f_,
                })
        return pd.DataFrame(rows)

    candidates = compute_all_candidates(runs)
    if len(candidates) == 0:
        raise RuntimeError("No candidates found.")

    best_by_wf = candidates.sort_values(["wf_WAPE", "holdout_WAPE"]).iloc[0]
    best_by_holdout = candidates.sort_values(["holdout_WAPE",
                                              "wf_WAPE"]).iloc[0]

    line = "─" * 78
    print(line)
    print("  BEST OVERALL — dual ranking (models + ensembles)")
    print(line)
    print(f"  Best by WF WAPE (selection):")
    print(f"    Run        : {best_by_wf['run']}")
    print(
        f"    Candidate  : {best_by_wf['candidate']}  ({best_by_wf['kind']})")
    print(f"    WF WAPE    : {best_by_wf['wf_WAPE']:.2f}%   |  "
          f"Holdout WAPE: {best_by_wf['holdout_WAPE']:.2f}%")
    print(f"    Gap        : {best_by_wf['gap']:+.2f} pp")
    print()
    print(f"  Best by Holdout WAPE (honest estimate):")
    print(f"    Run        : {best_by_holdout['run']}")
    print(
        f"    Candidate  : {best_by_holdout['candidate']}  ({best_by_holdout['kind']})"
    )
    print(f"    Holdout    : {best_by_holdout['holdout_WAPE']:.2f}%  |  "
          f"WF WAPE: {best_by_holdout['wf_WAPE']:.2f}%")
    print(f"    Gap        : {best_by_holdout['gap']:+.2f} pp")
    print(line)

    # Audit table
    print("\nAll candidates (sorted by WF WAPE):")
    display(
        candidates.sort_values("wf_WAPE").head(10)[[
            "run", "candidate", "kind", "wf_WAPE", "holdout_WAPE", "gap",
            "guard_warnings", "model_failures"
        ]].round(2).reset_index(drop=True))

    # Save both bests + full candidate table
    best_both = pd.DataFrame([
        {
            "rank": 1,
            "selection": "WF WAPE",
            **best_by_wf.to_dict()
        },
        {
            "rank": 1,
            "selection": "holdout WAPE",
            **best_by_holdout.to_dict()
        },
    ])
    best_both.to_csv(os.path.join(COMPARISON_DIR, "best_overall.csv"),
                     index=False)
    candidates.to_csv(os.path.join(COMPARISON_DIR, "candidates_full.csv"),
                      index=False)
    print(f"✔ Saved: {COMPARISON_DIR}/best_overall.csv")
    print(f"✔ Saved: {COMPARISON_DIR}/candidates_full.csv")

    # === CELL 34 ===
    # ── Cell 34 ─ Save everything ─────────────────────────────────────────
    import plotly.io as pio
    from datetime import datetime

    ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")

    # ── Tables ────────────────────────────────────────────────────────────
    master_long.to_csv(os.path.join(COMPARISON_DIR, "master_metrics_long.csv"),
                       index=False)
    master_wide.to_csv(os.path.join(COMPARISON_DIR, "master_metrics_wide.csv"),
                       index=False)
    ranking.to_csv(os.path.join(COMPARISON_DIR, "ranking.csv"), index=False)
    daily_df.to_csv(os.path.join(COMPARISON_DIR, "agg_daily_mean.csv"),
                    index=False)
    weekly_pivot.to_csv(os.path.join(COMPARISON_DIR, "agg_weekly_sum.csv"))
    monthly_pivot.to_csv(os.path.join(COMPARISON_DIR, "agg_monthly_sum.csv"))

    # ── Recommendation ────────────────────────────────────────────────────
    with open(os.path.join(COMPARISON_DIR, "recommendation.txt"),
              "w",
              encoding="utf-8") as f:
        f.write(recommendation_text)

    # ── Metadata ──────────────────────────────────────────────────────────
    meta = {
        "generated_at": ts_str,
        "runs_compared": [r.label for r in runs],
        "skipped_runs": skipped_runs,
        "history_available": hist_tail is not None,
        "wf_available_for": [
            r.label for r in runs if r.wf_predictions is not None
        ],
        "ranking_top": ranking.head(5).to_dict(orient="records"),
    }
    with open(os.path.join(COMPARISON_DIR, "comparison_metadata.json"),
              "w") as f:
        json.dump(meta, f, indent=2, default=str)

    # ── Figures: save every one as interactive HTML + PNG ─────────────────
    def save_fig(fig, name):
        if fig is None:
            print(f"  ⏭️  {name}: skipped (None)")
            return None, None
        html_path = os.path.join(COMPARISON_DIR, f"{name}.html")
        fig.write_html(html_path, include_plotlyjs="cdn")
        png_path = None
        try:
            _png = os.path.join(COMPARISON_DIR, f"{name}.png")
            fig.write_image(_png, width=1400, height=700, scale=1.5)
            png_path = _png
        except Exception as e:
            print(
                f"  ⚠️  {name}: PNG skipped ({type(e).__name__}) — install kaleido for PNG export"
            )
        print(f"  ✔  {name}  →  {os.path.basename(html_path)}" +
              (f" + {os.path.basename(png_path)}" if png_path else ""))
        return html_path, png_path

    figures_to_save = [
        ("v1_metrics_bar", fig_v1),
        ("v2_forecast_overlay", fig_v2),
        ("v3_variant_compare", fig_v3),
        ("v4_heatmap", fig_v4),
        ("v5_uncertainty", fig_v5),
        ("v6_scatter", fig_v6),
        ("v7_walkforward", fig_v7),
    ]

    print("Saving figures:")
    for name, fig in figures_to_save:
        save_fig(fig, name)

    # ── Best-overall summary for index.html ──────────────────────────────
    def _best_overall(runs):
        b = None
        for r in runs:
            for name in r.wf_df.index:
                if name not in r.holdout_df.index:
                    continue
                w = r.wf_df.loc[name]
                h = r.holdout_df.loc[name]
                c = {
                    "run": r.label,
                    "model": name,
                    "wf_WAPE": float(w["WAPE"]),
                    "holdout_WAPE": float(h["WAPE"]),
                    "is_ensemble": str(name).startswith("Ensemble_")
                }
                if b is None or (c["wf_WAPE"],
                                 c["holdout_WAPE"]) < (b["wf_WAPE"],
                                                       b["holdout_WAPE"]):
                    b = c
        return b

    _best = _best_overall(runs) if runs else None
    if _best is not None:
        pd.DataFrame([_best]).to_csv(os.path.join(COMPARISON_DIR,
                                                  "best_overall.csv"),
                                     index=False)

    # ── Index HTML linking all interactive plots + best-overall banner ────
    index_html = os.path.join(COMPARISON_DIR, "index.html")
    with open(index_html, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html>
    <html><head><meta charset="utf-8"><title>Forecast Comparison</title>
    <style>
      body {{ font-family: -apple-system, sans-serif; max-width: 900px; margin: 40px auto; padding: 0 20px; }}
      h1   {{ border-bottom: 2px solid #333; padding-bottom: 8px; }}
      .meta {{ color: #666; margin-bottom: 30px; }}
      ul   {{ line-height: 2; font-size: 1.1em; }}
      a    {{ color: #1f77b4; text-decoration: none; }}
      a:hover {{ text-decoration: underline; }}
      .winner {{ background: #e8f5e9; padding: 15px; border-left: 4px solid #2ca02c; margin: 20px 0; }}
      .winner h3 {{ margin: 0 0 8px; }}
      .winner .metric {{ font-family: monospace; }}
      .caveat {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 10px 15px; margin: 10px 0; font-size: 0.95em; }}
      pre  {{ background: #f5f5f5; padding: 15px; overflow-x: auto; }}
    </style></head>
    <body>
    <h1>Forecast Run Comparison</h1>
    <div class="meta">Generated {ts_str} · {len(runs)} runs compared · ranked by WF WAPE</div>

    <!-- ⭐ BEST OVERALL banner -->
    {('<div class="winner"><h3>🏆 Best Overall (by WF WAPE)</h3>'
      f"<div><strong>Run:</strong> {_best['run']}</div>"
      f"<div><strong>Model:</strong> {_best['model']}"
      f"{' (ensemble)' if _best['is_ensemble'] else ''}</div>"
      f'<div class="metric">WF WAPE {_best["wf_WAPE"]:.2f}% '
      f'→ holdout WAPE {_best["holdout_WAPE"]:.2f}%</div>'
      f'<div style="margin-top:8px"><a href="best_overall.csv">Download best_overall.csv</a> · '
      f'<a href="shortlist_top3.csv">Download top-3 shortlist</a></div>'
      '</div>') if _best else '<div class="winner">No best-overall computed</div>'}

    <div class="caveat"><strong>Note on methodology:</strong> the winner is selected by
    <strong>walk-forward WAPE</strong> (unbiased, uses only past data). Holdout WAPE is
    reported as the <strong>performance estimate</strong> — it was never used for selection.
    If holdout WAPE is more than 2 pp worse than WF WAPE, the config may be overfit to the
    WF folds; the shortlist shows how close the top 3 are.</div>

    <h2>Interactive Charts</h2>
    <ul>
      <li><a href="v1_metrics_bar.html">V1 — Master metrics bar</a></li>
      <li><a href="v2_forecast_overlay.html">V2 — Forecast overlay (all runs × variants)</a></li>
      <li><a href="v3_variant_compare.html">V3 — Ensemble variant comparison</a></li>
      <li><a href="v4_heatmap.html">V4 — WAPE heatmap (runs × models)</a></li>
      <li><a href="v5_uncertainty.html">V5 — 95% band width</a></li>
      <li><a href="v6_scatter.html">V6 — Total forecast vs. WAPE</a></li>
      {'<li><a href="v7_walkforward.html">V7 — Walk-forward vs actual</a></li>' if fig_v7 is not None else ''}
    </ul>

    <h2>Data Files</h2>
    <ul>
      <li><a href="best_overall.csv"><strong>best_overall.csv</strong></a></li>
      <li><a href="shortlist_top3.csv"><strong>shortlist_top3.csv</strong></a></li>
      <li><a href="master_metrics_long.csv">master_metrics_long.csv</a></li>
      <li><a href="master_metrics_wide.csv">master_metrics_wide.csv</a></li>
      <li><a href="ranking.csv">ranking.csv</a></li>
      <li><a href="agg_daily_mean.csv">agg_daily_mean.csv</a></li>
      <li><a href="agg_weekly_sum.csv">agg_weekly_sum.csv</a></li>
      <li><a href="agg_monthly_sum.csv">agg_monthly_sum.csv</a></li>
      <li><a href="recommendation.txt">recommendation.txt</a></li>
      <li><a href="comparison_metadata.json">comparison_metadata.json</a></li>
    </ul>
    </body></html>""")

    # ── Final listing ─────────────────────────────────────────────────────
    print(f"\n✔ Comparison package written to: {COMPARISON_DIR}")
    print("Files:")
    for fn in sorted(os.listdir(COMPARISON_DIR)):
        size = os.path.getsize(os.path.join(COMPARISON_DIR, fn))
        print(f"  {fn:<45s}  {size:>12,d} B")

    print(f"\nOpen in browser: {index_html}")

    # === CELL 35 ===
    # ── Cell 35 ─ Shortlist with expanding-window ensemble validation ──────
    from datetime import datetime

    def _display_model_name(run, variant):
        return run.active_models[0] if len(
            run.active_models) == 1 else f"Ensemble_{variant}"

    def compute_ensemble_wf_wape_expanding_window(run):
        """
        Expanding-window ensemble validation (time-safe).

        Folds are ordered chronologically. For fold k:
          - weights are computed from folds 1..k-1 (earlier folds only)
          - those weights are applied to fold k (current fold)
          - fold k's predictions are scored against fold k's actuals

        Fold 1 cannot be evaluated (no prior folds to estimate weights).
        Requires N_SPLITS >= 2 to produce at least one evaluated fold.
        Requires N_SPLITS >= 3 for meaningful multi-stage evaluation.
        """
        wf_preds = run.wf_predictions
        if wf_preds is None or "actual" not in wf_preds.columns:
            return {}

        model_cols = [
            c for c in wf_preds.columns
            if c != "actual" and c in run.active_models
        ]
        if not model_cols:
            return {}

        n_splits = run.config.get("n_splits", 2)
        wf_test_size = run.config.get("wf_test_size", 14)
        if n_splits < 2:
            return {}

        fold_size = wf_test_size
        n_total = len(wf_preds)
        fold_ids = np.minimum(np.arange(n_total) // fold_size, n_splits - 1)

        out = {}
        for variant in ["A", "B", "C", "D"]:
            fold_preds = []
            fold_actuals = []
            # Evaluate from fold 2 onward; fold 1 is training-only
            for k in range(1, n_splits):
                train_mask = fold_ids < k  # strictly earlier folds
                eval_mask = fold_ids == k
                if train_mask.sum() < 3 or eval_mask.sum() < 3:
                    continue
                train_actual = wf_preds.loc[train_mask, "actual"].values
                train_rows = []
                for m in model_cols:
                    tr_pred = wf_preds.loc[train_mask, m].values
                    train_rows.append({
                        "Model": m,
                        "MAE": float(np.mean(np.abs(train_actual - tr_pred))),
                        "WAPE": float(
                            np.abs(train_actual - tr_pred).sum() /
                            max(np.abs(train_actual).sum(), 1e-8) * 100),
                    })
                train_df = pd.DataFrame(train_rows).set_index("Model")
                w = compute_ensemble_weights(train_df, variant)

                combo = None
                for m in model_cols:
                    contrib = w.get(m, 0.0) * wf_preds.loc[eval_mask, m].values
                    combo = contrib if combo is None else combo + contrib
                if combo is None:
                    continue
                fold_preds.append(combo)
                fold_actuals.append(wf_preds.loc[eval_mask, "actual"].values)

            if not fold_preds:
                continue
            all_pred = np.concatenate(fold_preds)
            all_actual = np.concatenate(fold_actuals)
            out[variant] = {
                "WAPE": evaluate_wape(all_actual, all_pred),
                "RMSE": evaluate_rmse(all_actual, all_pred),
                "n_evaluated_folds": len(fold_preds),
                "method": "expanding-window",
            }
        return out

    def build_run_shortlist(runs):
        rows = []
        for r in runs:
            wf_metrics = compute_ensemble_wf_wape_expanding_window(r)
            if wf_metrics:
                source = "expanding-window ensemble"
            else:
                wf_metrics = getattr(r, "wf_ensemble_metrics", {})
                source = "in-sample weights (fallback — no expanding-window possible)"

            if not wf_metrics:
                print(f"  ⏭️  {r.label}: no WF metrics — excluded")
                continue

            best_var = min(wf_metrics, key=lambda v: wf_metrics[v]["WAPE"])
            hr = f"Ensemble_{best_var}"
            if hr not in r.holdout_df.index:
                continue
            h = r.holdout_df.loc[hr]

            rows.append({
                "run": r.label,
                "display_model": _display_model_name(r, best_var),
                "variant": best_var,
                "is_single_model": len(r.active_models) == 1,
                "wf_WAPE": wf_metrics[best_var]["WAPE"],
                "wf_RMSE": wf_metrics[best_var]["RMSE"],
                "n_eval_folds": wf_metrics[best_var].get(
                    "n_evaluated_folds", "—"),
                "holdout_WAPE": float(h["WAPE"]),
                "holdout_RMSE": float(h["RMSE"]),
                "holdout_MAE": float(h["MAE"]),
                "holdout_MAPE": float(h["MAPE"]),
                "gap_wf_holdout": float(h["WAPE"]) -
                wf_metrics[best_var]["WAPE"],
                "guard_warnings": len(r.guard_warnings),
                "model_failures": len(r.failures),
                "selection_source": source,
            })
        return pd.DataFrame(rows)

    shortlist_full = build_run_shortlist(runs)
    if len(shortlist_full) == 0:
        raise RuntimeError("No runs with WF metrics.")

    # ── PRIMARY ranking: by WF WAPE (selection metric) ────────────────────
    by_wf = shortlist_full.sort_values(["wf_WAPE"]).reset_index(drop=True)
    by_wf.insert(0, "rank_wf", np.arange(1, len(by_wf) + 1))
    by_wf["caveat"] = by_wf.apply(
        lambda r: "⚠️ holdout–WF gap > 2 pp"
        if abs(r["gap_wf_holdout"]) > 2.0 else "",
        axis=1,
    )

    # ── DIAGNOSTIC table: holdout WAPE (reporting only, NOT selection) ────
    by_holdout = shortlist_full.sort_values(["holdout_WAPE"
                                             ]).reset_index(drop=True)
    by_holdout.insert(0, "rank_holdout", np.arange(1, len(by_holdout) + 1))
    by_holdout["caveat"] = by_holdout.apply(
        lambda r: "⚠️ holdout–WF gap > 2 pp"
        if abs(r["gap_wf_holdout"]) > 2.0 else "",
        axis=1,
    )

    line = "─" * 78

    # ── PRIMARY selection ranking ─────────────────────────────────────────
    print(line)
    print("  SELECTION RANKING  —  by expanding-window WF WAPE")
    print(line)
    for _, r in by_wf.head(3).iterrows():
        tag = "single model" if r[
            "is_single_model"] else f"variant {r['variant']}"
        print(f"  #{r['rank_wf']}  {r['run']}")
        print(f"        Selected      : {r['display_model']}  ({tag})")
        print(
            f"        WF WAPE       : {r['wf_WAPE']:.2f}%   (expanding-window)"
        )
        print(f"        WF folds eval : {r['n_eval_folds']}")
        print(
            f"        Holdout WAPE  : {r['holdout_WAPE']:.2f}%   (final estimate)"
        )
        print(f"        Gap WF→hold  : {r['gap_wf_holdout']:+.2f} pp")
        print(f"        Weight source : {r['selection_source']}")
        print()

    # ── DIAGNOSTIC holdout ranking ────────────────────────────────────────
    print(line)
    print("  FINAL HOLDOUT PERFORMANCE  —  diagnostic only (NOT selection)")
    print(line)
    for _, r in by_holdout.head(3).iterrows():
        tag = "single model" if r[
            "is_single_model"] else f"variant {r['variant']}"
        print(f"  #{r['rank_holdout']}  {r['run']}")
        print(f"        Selected      : {r['display_model']}  ({tag})")
        print(f"        Holdout WAPE  : {r['holdout_WAPE']:.2f}%")
        print(f"        WF WAPE       : {r['wf_WAPE']:.2f}%")
        print(f"        Gap WF→hold  : {r['gap_wf_holdout']:+.2f} pp")
        print()

    # ── Consistency check ─────────────────────────────────────────────────
    wf_top = by_wf.iloc[0]["run"]
    holdout_top = by_holdout.iloc[0]["run"]
    print(line)
    if wf_top == holdout_top:
        print(f"  ✓ Selection (WF) and diagnostic (holdout) agree: {wf_top}")
    else:
        print(f"  ⚠️  Selection (WF): {wf_top}")
        print(f"      Diagnostic (holdout): {holdout_top}")
        print(
            f"      → Deploy the WF selection ({wf_top}), report holdout as estimate."
        )
    print(line)

    # ── Structured views ──────────────────────────────────────────────────
    print("\nSelection ranking (expanding-window WF WAPE):")
    display(
        by_wf.head(3)[[
            "rank_wf",
            "run",
            "display_model",
            "is_single_model",
            "wf_WAPE",
            "n_eval_folds",
            "holdout_WAPE",
            "gap_wf_holdout",
            "holdout_RMSE",
            "holdout_MAE",
            "selection_source",
            "caveat",
        ]].round(2))

    print("\nFinal holdout performance (diagnostic — NOT selection):")
    display(
        by_holdout.head(3)[[
            "rank_holdout",
            "run",
            "display_model",
            "is_single_model",
            "holdout_WAPE",
            "wf_WAPE",
            "gap_wf_holdout",
            "holdout_RMSE",
            "holdout_MAE",
            "caveat",
        ]].round(2))

    # ── Save ──────────────────────────────────────────────────────────────
    by_wf.head(3).to_csv(os.path.join(COMPARISON_DIR, "shortlist_top3.csv"),
                         index=False)
    by_holdout.head(3).to_csv(os.path.join(COMPARISON_DIR,
                                           "holdout_diagnostic.csv"),
                              index=False)
    shortlist_full.to_csv(os.path.join(COMPARISON_DIR, "shortlist_full.csv"),
                          index=False)
    print(
        f"\n✔ Saved: shortlist_top3.csv, holdout_diagnostic.csv, shortlist_full.csv"
    )

    # ── Append to recommendation.txt ──────────────────────────────────────
    rec_path = os.path.join(COMPARISON_DIR, "recommendation.txt")
    with open(rec_path, "a", encoding="utf-8") as f:
        f.write("\n\n" + "=" * 68 + "\n")
        f.write(
            "SHORTLIST — EXPANDING-WINDOW SELECTION + HOLDOUT DIAGNOSTIC\n")
        f.write("=" * 68 + "\n\n")
        f.write("Selection by expanding-window WF WAPE (time-safe):\n")
        for _, r in by_wf.head(3).iterrows():
            f.write(f"  #{r['rank_wf']}  {r['run']}  →  {r['display_model']}  "
                    f"WF {r['wf_WAPE']:.2f}% ({r['n_eval_folds']} folds), "
                    f"holdout {r['holdout_WAPE']:.2f}%\n")
        f.write("\nFinal holdout performance (diagnostic — NOT selection):\n")
        for _, r in by_holdout.head(3).iterrows():
            f.write(
                f"  #{r['rank_holdout']}  {r['run']}  →  {r['display_model']}  "
                f"holdout {r['holdout_WAPE']:.2f}%, WF {r['wf_WAPE']:.2f}%\n")
        if wf_top != holdout_top:
            f.write(
                f"\n⚠️  Selection and diagnostic disagree. Deploy {wf_top} "
                f"(WF winner), report holdout as estimate.\n")
        else:
            f.write(f"\n✓ Selection and diagnostic agree: {wf_top}.\n")
        f.write(
            f"\nGenerated    : {datetime.now().isoformat(timespec='seconds')}\n"
        )
    print(f"✔ Appended to: {rec_path}")

    # === CELL 36 ===
    # ── Cell 36 ─ Diebold-Mariano test on walk-forward residuals ───────────

    def _align_wf_series(run):
        """
        Return a dict {candidate_name: pd.Series(pred)}
        of *aligned* walk-forward predictions plus the actual Series.
        All series share the same Date index.
        """
        wf = run.wf_predictions
        if wf is None or "actual" not in wf.columns:
            return None, None

        actual = wf["actual"].astype(float)

        preds = {}
        # Individual models
        for m in run.active_models:
            if m in wf.columns:
                preds[m] = wf[m].astype(float)

        # Ensemble variants — reconstruct from saved weights
        for variant in ["A", "B", "C", "D"]:
            if variant not in run.weights.columns:
                continue
            w = run.weights[variant].to_dict()
            combo = None
            for m in run.active_models:
                if m not in wf.columns or m not in w:
                    continue
                contrib = w[m] * wf[m].astype(float)
                combo = contrib if combo is None else combo + contrib
            if combo is not None:
                preds[f"Ensemble_{variant}"] = combo

        return actual, preds

    def diebold_mariano(loss_a, loss_b, h=1, power=2):
        """
        Diebold-Mariano test. Returns (DM statistic, two-sided p-value, N).

        loss_a, loss_b : 1-D arrays of per-period loss values (same length)
        h              : forecast horizon (Newey-West lag truncation = h-1)
        power          : 1 for MAE, 2 for MSE (squared)

        Uses the Harvey-Leybourne-Newbold (HLN) small-sample correction.
        """
        la = np.asarray(loss_a, float)
        lb = np.asarray(loss_b, float)
        d = la - lb
        N = len(d)
        if N < 2:
            return np.nan, np.nan, N

        mean_d = d.mean()
        # Newey-West long-run variance
        gamma0 = np.mean((d - mean_d)**2)
        if h > 1:
            lrv = gamma0
            for lag in range(1, h):
                w = 1.0 - lag / h
                gamma_k = np.mean((d[lag:] - mean_d) * (d[:-lag] - mean_d))
                lrv += 2 * w * gamma_k
        else:
            lrv = gamma0

        if lrv <= 0:
            return np.nan, np.nan, N

        dm_stat = mean_d / np.sqrt(lrv / N)
        # HLN correction: multiply by sqrt((N + 1 - 2h + h(h-1)/N) / N)
        hln_factor = np.sqrt((N + 1 - 2 * h + h * (h - 1) / N) / N)
        dm_stat_corrected = dm_stat * hln_factor
        # Two-sided p from Student-t with N-1 df
        p_value = 2 * (1 - stats.t.cdf(abs(dm_stat_corrected), df=N - 1))
        return dm_stat_corrected, p_value, N

    def compute_dm_pairs(runs, loss_power=2):
        """
        Compute pairwise DM tests across all candidates in each run.
        Returns a DataFrame with one row per (run, candidate_a, candidate_b, test).

        loss_power: 1 for MAE, 2 for MSE
        """
        label = "MSE" if loss_power == 2 else "MAE"
        rows = []
        for r in runs:
            actual, preds = _align_wf_series(r)
            if preds is None:
                continue
            candidates = sorted(preds.keys())
            for a, b in combinations(candidates, 2):
                if not (actual.index.equals(preds[a].index)
                        and actual.index.equals(preds[b].index)):
                    continue
                loss_a = np.abs(actual.values - preds[a].values)**loss_power
                loss_b = np.abs(actual.values - preds[b].values)**loss_power
                h = r.config.get("wf_test_size", 14)
                dm, p, n = diebold_mariano(loss_a,
                                           loss_b,
                                           h=h,
                                           power=loss_power)
                mean_diff = float(np.mean(loss_a - loss_b))
                rows.append({
                    "run": r.label,
                    "candidate_a": a,
                    "candidate_b": b,
                    "loss": label,
                    "n_obs": n,
                    "h": h,
                    "mean_loss_a": float(np.mean(loss_a)),
                    "mean_loss_b": float(np.mean(loss_b)),
                    "mean_diff_a_b": mean_diff,  # positive means a is worse
                    "DM_stat": dm,
                    "p_value": p,
                    "a_better": mean_diff < 0,  # negative diff => a better
                    "significant_5pct": bool(
                        p < 0.05) if not np.isnan(p) else False,
                })
        return pd.DataFrame(rows)

    # ── Run DM test with squared loss (MSE) — the standard for DM ──────────
    dm_df = compute_dm_pairs(runs, loss_power=2)

    if dm_df.empty:
        print("⚠️  No walk-forward predictions available to run DM test.")
    else:
        line = "─" * 78
        print(line)
        print(
            "  DIEBOLD-MARIANO TEST  —  H0: equal forecast accuracy (MSE loss)"
        )
        print("  Uses HLN small-sample correction; HAC variance with lag h-1")
        print(line)

        # ── Focus: Prophet-alone vs Ensemble_A in run_Prophet-RandomForest-Ridge ──
        focus_run = "run_Prophet-RandomForest-Ridge"
        focus = dm_df[(dm_df["run"] == focus_run)
                      & (((dm_df["candidate_a"] == "Prophet") &
                          (dm_df["candidate_b"] == "Ensemble_A")) | (
                              (dm_df["candidate_a"] == "Ensemble_A") &
                              (dm_df["candidate_b"] == "Prophet")))]

        if len(focus):
            row = focus.iloc[0]
            print(
                f"  Focus pair  : {row['candidate_a']}  vs  {row['candidate_b']}"
            )
            print(f"  Run         : {row['run']}")
            print(f"  N obs       : {row['n_obs']}   (h = {row['h']})")
            print(
                f"  Mean loss A : {row['mean_loss_a']:,.0f}  ({row['loss']})")
            print(
                f"  Mean loss B : {row['mean_loss_b']:,.0f}  ({row['loss']})")
            print(f"  DM stat     : {row['DM_stat']:+.3f}")
            print(f"  p-value     : {row['p_value']:.4f}")
            verdict = "significantly different" if row[
                "significant_5pct"] else "NOT significantly different"
            print(f"  Verdict     : {verdict} at 5% level")
            if not row["significant_5pct"]:
                print(
                    f"  → Cannot reject H0: Prophet-alone and Ensemble_A have equal"
                )
                print(f"    forecast accuracy on this walk-forward sample.")
                print(f"    Prefer the simpler model: Prophet-alone.")
            else:
                winner = row["candidate_a"] if row["a_better"] else row[
                    "candidate_b"]
                print(
                    f"  → Reject H0: {winner} is significantly more accurate.")
            print(line)

        # ── Full pairwise table for this run ──────────────────────────────
        print(f"\nAll pairs in {focus_run}:")
        focus_all = dm_df[dm_df["run"] == focus_run].copy()
        if len(focus_all):
            display(focus_all[[
                "candidate_a",
                "candidate_b",
                "loss",
                "n_obs",
                "mean_loss_a",
                "mean_loss_b",
                "mean_diff_a_b",
                "DM_stat",
                "p_value",
                "a_better",
                "significant_5pct",
            ]].round(3).reset_index(drop=True))

        # ── Cross-run focus pairs: Prophet-alone vs best ensemble per run ─
        print("\nProphet-alone vs each run's best ensemble:")
        cross = []
        for r in runs:
            variant = getattr(r, "best_variant", "A")
            ens_name = f"Ensemble_{variant}"
            if "Prophet" not in r.active_models:
                continue
            row = dm_df[(dm_df["run"] == r.label)
                        & (((dm_df["candidate_a"] == "Prophet") &
                            (dm_df["candidate_b"] == ens_name)) | (
                                (dm_df["candidate_a"] == ens_name) &
                                (dm_df["candidate_b"] == "Prophet")))]
            if len(row):
                rr = row.iloc[0]
                cross.append({
                    "run": rr["run"],
                    "pair": f"Prophet vs {ens_name}",
                    "DM_stat": rr["DM_stat"],
                    "p_value": rr["p_value"],
                    "significant_5pct": rr["significant_5pct"],
                    "better": rr["candidate_a"]
                    if rr["a_better"] else rr["candidate_b"],
                })
        if cross:
            display(pd.DataFrame(cross).round(3).reset_index(drop=True))
        else:
            print("  (no runs contain both Prophet and an ensemble)")

        # ── Interpretation helper ─────────────────────────────────────────
        print(line)
        print("  HOW TO READ THIS")
        print(line)
        print("  p < 0.05   : reject H0 → forecasts differ significantly")
        print(
            "  p ≥ 0.05   : fail to reject H0 → no statistical evidence of difference"
        )
        print(
            "               (this is the common case at N=28; the test has low power)"
        )
        print("  DM > 0     : candidate_a has higher loss (b is better)")
        print("  DM < 0     : candidate_a has lower loss (a is better)")
        print(
            "  The test does NOT prove equality — it just fails to find difference."
        )
        print(
            "  With only ~28 walk-forward points, differences below ~2–3 pp WAPE"
        )
        print(
            "  are unlikely to be detected regardless of which model is truly better."
        )
        print(line)

        # Preserve focus result for the recommendation.txt section
        focus_row = focus.iloc[0] if len(focus) else None

        # ── Save ──────────────────────────────────────────────────────────
        dm_path = os.path.join(COMPARISON_DIR, "diebold_mariano.csv")
        dm_df.to_csv(dm_path, index=False)
        print(f"✔ Saved: {dm_path}")

        # ── Append to recommendation.txt ──────────────────────────────────
        rec_path = os.path.join(COMPARISON_DIR, "recommendation.txt")
        with open(rec_path, "a", encoding="utf-8") as f:
            f.write("\n\n" + "=" * 68 + "\n")
            f.write("DIEBOLD-MARIANO TEST (MSE loss, HLN correction)\n")
            f.write("=" * 68 + "\n")
            if len(focus):
                f.write(f"\nFocus: Prophet vs Ensemble_A  ({focus_run})\n")
                f.write(f"  DM stat     : {focus_row['DM_stat']:+.3f}\n")
                f.write(
                    f"  p-value     : {focus_row['p_value']:.4f}   (N={focus_row['n_obs']})\n"
                )
                f.write(
                    f"  Significant : {'YES' if focus_row['significant_5pct'] else 'NO'} at 5% level\n"
                )
                if not focus_row["significant_5pct"]:
                    f.write(
                        "  → No statistical evidence of difference. Prefer simpler model.\n"
                    )
            f.write(
                f"\nGenerated    : {datetime.now().isoformat(timespec='seconds')}\n"
            )
        print(f"✔ Appended to: {rec_path}")


if __name__ == "__main__":
    run_pipeline()
