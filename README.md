# Petrol Pump Excel Data Analysis & Business Reporting System

A Python-based business analytics, forecasting, and reporting system for Petrol Pump operations. It converts raw operational datasets into cleaned master files, validated business reports, Matplotlib analytics charts, a consolidated multi-sheet Excel workbook, a static web dashboard, and an interactive Streamlit executive dashboard.

---

## 1. Quick Start Guide (Step-by-Step)

```bash
git clone https://github.com/logimetrixyash/petrol-pump-management.git
cd petrol-pump-management
```

<<<<<<< HEAD
Follow these exact steps to set up the environment and launch the entire application from scratch:

### Step 1: Open Terminal and Navigate to Project
```bash
cd petrol-pump-management-2026/
```

### Step 2: Create a Virtual Environment
=======
### Step 1: Create & Activate a Virtual Environment
>>>>>>> 331e914 (refactor: reorganize application into modular package)
```bash
python3 -m venv .venv
```

- **Linux / macOS**:
  ```bash
  source .venv/bin/activate
  ```
- **Windows (Command Prompt)**:
  ```cmd
  .venv\Scripts\activate.bat
  ```
- **Windows (PowerShell)**:
  ```powershell
  .venv\Scripts\Activate.ps1
  ```

### Step 2: Install Dependencies & Package
```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install -e . --no-deps
```

### Step 3: Place Raw Data
Put your raw CSV files in `data/raw/`:
- `Day_Wise_Sales_Report_*.csv`
- `Expenses_*.csv`
- `Purchase_Report_*.csv`

### Step 4: Run the Complete System
Run the master pipeline script. It executes data cleaning, generates all 9 analytical charts, runs the next-quarter ensemble forecast, prepares the static dashboard data, and launches both the static dashboard (`http://localhost:8000`) and the Streamlit dashboard (`http://localhost:8501`):

```bash
python scripts/run_pipeline.py
```

*(You can also pass a custom raw data directory: `python scripts/run_pipeline.py /path/to/raw_data`.)*

---

## 2. Running Individual Modules (Optional)

If you installed the package with `pip install -e . --no-deps` (or set `PYTHONPATH=src`), you can run each stage independently:

1. **Clean Data & Generate Excel Workbook**:
   ```bash
   python -m petrol_pump.pipeline.cleaning
   ```
   *Reads from `data/raw/` (or a custom directory passed as an argument) and writes cleaned CSVs to `data/processed/` and `Petrol_Pump_Analytics_Report.xlsx` to `data/reports/`.*

2. **Generate All 9 Matplotlib Charts**:
   ```bash
   python -m petrol_pump.pipeline.analysis
   ```
   *Saves all charts into `data/reports/charts/`.*

3. **Run Next-Quarter Ensemble Forecast**:
   ```bash
   python -m petrol_pump.forecasting.forecasting
   ```
   *Runs the 5-model weighted ensemble (Prophet, SARIMA, RandomForest, Ridge, LSTM) and writes outputs to `data/reports/forecasts/`.*

4. **Prepare Static Dashboard Data**:
   ```bash
   python -m petrol_pump.dashboard.prepare_data
   ```
   *Populates `dashboard/data/` for the static web dashboard.*

5. **Start Streamlit Dashboard Only**:
   ```bash
   streamlit run src/petrol_pump/dashboard/app.py
   ```

---

## 3. Running Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```
*(Or `pytest` if installed.)*

---

## 4. Directory Structure

```text
petrol-pump-management-2026/
├── .github/
│   └── workflows/
│       └── tests.yml
├── .streamlit/
│   └── config.toml
├── data/
│   ├── raw/                  # Raw source CSVs (never overwritten)
│   ├── processed/            # Cleaned master CSVs
│   └── reports/              # Excel workbook, charts/, and forecasts/
├── src/
│   └── petrol_pump/
│       ├── config.py         # Centralized path configuration
│       ├── pipeline/         # cleaning.py, analysis.py, reporting.py
│       ├── forecasting/      # forecasting.py, models.py, evaluation.py
│       ├── dashboard/        # app.py, prepare_data.py
│       └── utils/            # paths.py
├── dashboard/                # Static frontend (index.html, css/, js/, layouts/, data/)
├── scripts/
│   └── run_pipeline.py       # Master end-to-end runner
├── tests/                    # Unit tests
├── docs/
│   └── architecture.md
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## 5. Key Business Calculations

- **Expected Closing Stock**:
  $$\text{Expected Closing Stock} = \text{Opening Stock} + \text{Purchases} - \text{Sales} + \text{Adjustments}$$
  *(A reasonable buffer opening stock of 20,000 Ltr/Kg per fuel is modeled for flow continuity).*
- **Weighted Average Purchase Rate**:
  $$\text{Purchase Rate}_{\text{fuel}} = \frac{\sum \text{Purchase Amount}_{\text{fuel}}}{\sum \text{Purchase Quantity}_{\text{fuel}}}$$
- **Cost of Goods Sold (COGS)**:
  $$\text{COGS} = \sum (\text{Sales Quantity}_{\text{fuel}} \times \text{Purchase Rate}_{\text{fuel}})$$
- **Gross Profit**:
  $$\text{Gross Profit} = \text{Total Sales Revenue} - \text{COGS}$$
- **Net Operating Profit**:
  $$\text{Net Operating Profit} = \text{Gross Profit} - \text{Total Operating Expenses}$$
