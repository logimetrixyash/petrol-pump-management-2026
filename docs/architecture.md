# Architecture

## Overview

The repository separates source code, data stages, generated reports, and dashboard assets:

- `src/petrol_pump/config.py`: Centralized path configuration (`RAW_DATA_DIR`, `PROCESSED_DATA_DIR`, `REPORTS_DIR`, `CHARTS_DIR`, `FORECASTS_DIR`, `DASHBOARD_DATA_DIR`).
- `src/petrol_pump/pipeline/`: Data cleaning (`cleaning.py`), chart generation (`analysis.py`), and Excel/CSV reporting (`reporting.py`).
- `src/petrol_pump/forecasting/`: Multi-model forecasting pipeline (`forecasting.py`), model constants (`models.py`), and evaluation helpers (`evaluation.py`).
- `src/petrol_pump/dashboard/`: Streamlit app (`app.py`) and static dashboard data preparation (`prepare_data.py`).
- `dashboard/`: Static HTML/CSS/JS frontend (`dashboard/layouts/` for grid layouts, `dashboard/data/` for generated CSV/JSON).
- `scripts/run_pipeline.py`: End-to-end orchestrator.

## Data Flow

1. Raw CSVs in `data/raw/` (never overwritten) -> `cleaning.py` -> `data/processed/` + `data/reports/Petrol_Pump_Analytics_Report.xlsx`.
2. `data/processed/` -> `analysis.py` -> `data/reports/charts/`.
3. `data/processed/` -> `forecasting.py` -> `data/reports/forecasts/`.
4. `data/processed/` + `data/reports/` -> `prepare_data.py` -> `dashboard/data/`.
