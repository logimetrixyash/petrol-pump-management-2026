# Petrol Pump Excel Data Analysis & Business Reporting System

A Python-based business analytics and reporting system for Petrol Pump operations, converting raw operational datasets into cleaned master files, validated business reports, Matplotlib analytics charts, a consolidated multi-sheet Excel workbook, and an interactive Streamlit executive dashboard.

---

## 1. Quick Start Guide (Step-by-Step)

```bash
git clone https://github.com/logimetrixyash/petrol-pump-management-2026
```

Follow these exact steps to set up the environment and launch the entire application from scratch:

### Step 1: Open Terminal and Navigate to Project
```bash
cd petrol-pump-management-2026/
```

### Step 2: Create a Virtual Environment
```bash
python3 -m venv .venv
```

### Step 3: Activate the Virtual Environment
- **On Linux / macOS**:
  ```bash
  source .venv/bin/activate
  ```
- **On Windows (Command Prompt)**:
  ```cmd
  .venv\Scripts\activate.bat
  ```
- **On Windows (PowerShell)**:
  ```powershell
  .venv\Scripts\Activate.ps1
  ```

### Step 4: Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 5: Run the Complete System
Run the all-in-one runner script. It prompts you for the directory containing the raw/unclean data (or defaults to the project root), executes data cleaning, generates all 9 analytical charts, runs the next-quarter ensemble forecast, and launches the Streamlit dashboard:
```bash
python run.py
```
*(You can also pass the raw data directory directly: `python run.py /path/to/raw_data`).*
*(Once started, open your browser at **`http://localhost:8501`**).*

---

## 2. Running Individual Modules (Optional)

If you prefer to run parts of the pipeline separately:

1. **Clean Data & Generate Excel Workbook**:
   ```bash
   python petrol_pump_data_cleaning.py
   ```
   *The script will ask: `Enter directory of raw/unclean data [default: '...']:`. Press Enter to use the default project directory, or type a custom path. You can also pass it as an argument: `python petrol_pump_data_cleaning.py /path/to/raw_data`.*
   *Generates `Day_Wise_Sales_Report_fixed.csv`, `Expenses_fixed.csv`, `Purchase_Report_fixed.csv`, and `Petrol_Pump_Analytics/Petrol_Pump_Analytics_Report.xlsx`.*

2. **Generate All 9 Matplotlib Charts**:
   ```bash
   python petrol_pump_analysis.py
   ```
   *Saves all charts directly into the `Petrol_Pump_Analytics/charts/` folder.*

3. **Run Next-Quarter Ensemble Forecast**:
   ```bash
   python forecast.py
   ```
   *Runs the 5-model weighted ensemble (Prophet, SARIMA, RandomForest, Ridge, LSTM) with walk-forward CV and 14-day holdout WAPE evaluation.*

4. **Start Streamlit Dashboard Only**:
   ```bash
   streamlit run app_forecast.py
   ```

---

## 3. Directory Structure

```text
logimetrix/
├── .streamlit/
│   └── config.toml                                     # Streamlit theme and server configuration
├── dashboard/
│   ├── css/
│   │   ├── components.css                              # Dashboard component styles
│   │   └── styles.css                                  # Dashboard global styles
│   ├── data/                                           # Dashboard data assets
│   ├── js/
│   │   ├── pages/
│   │   │   ├── dashboard.js                            # Main dashboard page
│   │   │   ├── daywiseSales.js                         # Day-wise sales page
│   │   │   ├── forecast.js                             # Forecast page
│   │   │   └── misReport.js                            # MIS report page
│   │   ├── app.js                                      # Dashboard application entry point
│   │   ├── dataLoader.js                               # Data loading utilities
│   │   └── utils.js                                    # Shared helper utilities
│   └── index.html                                      # Web dashboard HTML entry point
├── layouts/
│   └── dashboard.grid.json                             # Grid layout configuration
├── app_forecast.py                                     # Streamlit web dashboard (with Forecast section)
├── forecast.py                                         # Next-quarter 5-model ensemble forecasting module
├── petrol_pump_data_cleaning.py                        # Data cleaning and report generation pipeline
├── petrol_pump_analysis.py                             # Matplotlib analytical charts generator
├── prepare_data.py                                     # Data preparation script for the web dashboard
├── run.py                                              # Master runner script
├── requirements.txt                                    # Python dependencies
├── README.md                                           # Documentation and instructions
├── Day_Wise_Sales_Report_2026-08-30_to_2026-11-18.csv  # Raw sales dataset
├── Expenses_2026-08-30_to_2026-11-18.csv               # Raw expenses dataset
└── Purchase_Report_2026-08-30_to_2026-11-18.csv        # Raw purchase dataset
```
---

## 4. Key Business Calculations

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
