"""Centralized path and project configuration for Petrol Pump Management."""

from pathlib import Path

# Repository root: <repo>/src/petrol_pump/config.py -> parents[2]
PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]

# Data stages
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
REPORTS_DIR: Path = DATA_DIR / "reports"
CHARTS_DIR: Path = REPORTS_DIR / "charts"
FORECASTS_DIR: Path = REPORTS_DIR / "forecasts"

# Processed dataset paths
PROCESSED_SALES_PATH: Path = PROCESSED_DATA_DIR / "Day_Wise_Sales_Report_fixed.csv"
PROCESSED_EXPENSES_PATH: Path = PROCESSED_DATA_DIR / "Expenses_fixed.csv"
PROCESSED_PURCHASE_PATH: Path = PROCESSED_DATA_DIR / "Purchase_Report_fixed.csv"

# Report & analytical outputs
EXCEL_REPORT_PATH: Path = REPORTS_DIR / "Petrol_Pump_Analytics_Report.xlsx"

# Static dashboard paths
DASHBOARD_DIR: Path = PROJECT_ROOT / "dashboard"
DASHBOARD_DATA_DIR: Path = DASHBOARD_DIR / "data"
DASHBOARD_LAYOUTS_DIR: Path = DASHBOARD_DIR / "layouts"


def ensure_directories() -> None:
    """Create all required data, report, and dashboard output directories."""
    for directory in (
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        REPORTS_DIR,
        CHARTS_DIR,
        FORECASTS_DIR,
        DASHBOARD_DATA_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
