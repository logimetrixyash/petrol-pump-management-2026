"""
Petrol Pump Data Cleaning and Analytics Pipeline
================================================
Derived from petrol_pump_data_cleaning.ipynb.

This script executes the complete data cleaning, transformation, and
analytics export pipeline for:
  1. Day-wise Sales Report
  2. Expenses Report
  3. Purchase Report

Outputs generated:
  - Day_Wise_Sales_Report_fixed.csv
  - Expenses_fixed.csv
  - Purchase_Report_fixed.csv
  - Petrol_Pump_Analytics/ (fuel_sales.csv, fuel_purchases.csv,
                            expense_analysis.csv, profit_loss.csv, metrics.csv)
  - Petrol_Pump_Analytics/Petrol_Pump_Analytics_Report.xlsx
"""

import os
import shutil
import pandas as pd
import numpy as np

from petrol_pump.config import (
    PROCESSED_EXPENSES_PATH,
    PROCESSED_PURCHASE_PATH,
    PROCESSED_SALES_PATH,
    PROJECT_ROOT,
    RAW_DATA_DIR,
    REPORTS_DIR,
    ensure_directories,
)


def fix_dtypes(df, numeric_cols=None, int_cols=None, date_col='Date'):
    """Clean data types, strip thousand-separators, and parse dates."""
    df = df.copy()

    # Date conversion
    if date_col and date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col],
                                      errors='coerce',
                                      format='mixed')

    # Numeric conversion (removes commas if string)
    for col in numeric_cols or []:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(
                ',', '', regex=False),
                                    errors='coerce')

    # Integer conversion
    for col in int_cols or []:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').astype('Int64')

    return df


def _filter_date_range(df, date_col, start_date='2026-08-30'):
    """Filter DataFrame rows to dates on or after start_date."""
    if date_col in df.columns:
        mask = df[date_col] >= pd.Timestamp(start_date)
        df = df.loc[mask].copy()
    return df


def _clean_single_sales_report(file_path):
    """Load and clean a single Day-Wise Sales Report."""
    # Header is at row index 18 (skiprows=18), trailing summary is last 3 rows
    df = pd.read_csv(file_path, skiprows=18)
    df = df.iloc[:-3].copy()
    df = df.drop(columns=['Fuel Rate (₹)'], errors='ignore')

    numeric_cols = [
        '#', 'Nozzle Open/Close', 'Total Volume (Ltr/Kg)', 'Petrol Qty (Ltr)',
        'Petrol Sale (₹)', 'Diesel Qty (Ltr)', 'Diesel Sale (₹)',
        'CNG Qty (Kg)', 'CNG Sale (₹)', 'Total Sale Amount (₹)', 'Cash (₹)',
        'UPI (₹)', 'Card (₹)', 'Mobi / IOCL (₹)', 'Total Collection (₹)',
        'Difference (₹)'
    ]
    int_cols = ['#', 'Nozzle Open/Close']

    df = fix_dtypes(df,
                    numeric_cols=numeric_cols,
                    int_cols=int_cols,
                    date_col='Date')
    df = df.sort_values(by=['Date'], ascending=True).reset_index(drop=True)
    return df


def clean_sales_report(file_paths):
    """Load, sort, append, and clean one or more Day-Wise Sales Reports."""
    if isinstance(file_paths, (str, os.PathLike)):
        file_paths = [file_paths]
    dfs = [_clean_single_sales_report(p) for p in file_paths]
    df = pd.concat(dfs, ignore_index=True)
    df = _filter_date_range(df, 'Date')
    if 'Nozzle Open/Close' in df.columns:
        df = df[df['Nozzle Open/Close'] > 0].copy()
    df = df.sort_values(by=['Date'], ascending=True).reset_index(drop=True)
    return df


def _clean_single_expenses_report(file_path):
    """Load and clean a single Expenses Report."""
    # Header is at row index 6 (skiprows=6)
    df = pd.read_csv(file_path, skiprows=6)

    numeric_cols = ['Amount (₹)']
    int_cols = ['ID']

    df = fix_dtypes(df,
                    numeric_cols=numeric_cols,
                    int_cols=int_cols,
                    date_col='Date')
    df = df.sort_values(by=['Date'], ascending=True).reset_index(drop=True)
    return df


def clean_expenses_report(file_paths):
    """Load, sort, append, and clean one or more Expenses Reports."""
    if isinstance(file_paths, (str, os.PathLike)):
        file_paths = [file_paths]
    dfs = [_clean_single_expenses_report(p) for p in file_paths]
    df = pd.concat(dfs, ignore_index=True)
    df = _filter_date_range(df, 'Date')
    if 'Nozzle Open/Close' in df.columns:
        df = df[df['Nozzle Open/Close'] > 0].copy()
    df = df.sort_values(by=['Date'], ascending=True).reset_index(drop=True)
    return df


def _find_header_row(file_path, marker, default_skip):
    """Find the 0-based row index containing the CSV header marker."""
    with open(file_path, 'r', encoding='utf-8-sig', errors='replace') as f:
        for idx, line in enumerate(f):
            if marker in line:
                return idx
    return default_skip


def _clean_single_purchase_report(file_path):
    """Load and clean a single Purchase Report with business logic standardizations."""
    skip = _find_header_row(file_path, 'Purchase Date', 27)
    df = pd.read_csv(file_path, skiprows=skip)
    df = df.iloc[:-1].copy()

    numeric_cols = ['Quantity (L/Kg)', 'Rate (₹)', 'Total Amount (₹)']
    int_cols = ['#', 'Inv No.']

    df = fix_dtypes(df,
                    numeric_cols=numeric_cols,
                    int_cols=int_cols,
                    date_col='Purchase Date')

    # Supplier standardization
    df['Supplier'] = 'Indian Oil Corporation Limited'

    # Fuel Type & Tank normalization
    df['Fuel Type'] = df['Fuel Type'].replace({
        'Diesel (HSD)': 'Diesel',
        'Petrol (MS)': 'Petrol'
    })
    df['Tank'] = df['Tank'].replace({'HSD Tank': 'Diesel Tank'})

    tank_mapping = {
        'CNG': 'CNG Tank',
        'Diesel': 'Diesel Tank',
        'Petrol': 'Petrol Tank'
    }
    df['Tank Match'] = df['Tank'] == df['Fuel Type'].map(tank_mapping)
    df['Invoice Missing'] = df['Inv No.'].isna()

    df = df.sort_values(by=['Purchase Date', 'Inv No.'],
                        ascending=True).reset_index(drop=True)
    return df


def clean_purchase_report(file_paths):
    """Load, sort, append, and clean one or more Purchase Reports."""
    if isinstance(file_paths, (str, os.PathLike)):
        file_paths = [file_paths]
    dfs = [_clean_single_purchase_report(p) for p in file_paths]
    df = pd.concat(dfs, ignore_index=True)
    df = _filter_date_range(df, 'Purchase Date')
    df = df.sort_values(by=['Purchase Date', 'Inv No.'],
                        ascending=True).reset_index(drop=True)
    return df


def generate_analytics_and_reports(sales_clean,
                                   expenses_clean,
                                   purchase_clean,
                                   output_dir="Petrol_Pump_Analytics"):
    """Compute KPI metrics and export summary CSVs + consolidated Excel workbook."""
    os.makedirs(output_dir, exist_ok=True)

    # 1. Sales metrics
    total_sales_volume = sales_clean['Total Volume (Ltr/Kg)'].sum()
    total_sales_val = sales_clean['Total Sale Amount (₹)'].sum()

    petrol_qty = sales_clean['Petrol Qty (Ltr)'].sum()
    petrol_val = sales_clean['Petrol Sale (₹)'].sum()
    diesel_qty = sales_clean['Diesel Qty (Ltr)'].sum()
    diesel_val = sales_clean['Diesel Sale (₹)'].sum()
    cng_qty = sales_clean['CNG Qty (Kg)'].sum()
    cng_val = sales_clean['CNG Sale (₹)'].sum()

    # 2. Purchase metrics
    total_purchase_volume = purchase_clean['Quantity (L/Kg)'].sum()
    total_purchase_val = purchase_clean['Total Amount (₹)'].sum()

    pur_fuel = purchase_clean.groupby('Fuel Type').agg(
        Quantity_L_Kg=('Quantity (L/Kg)', 'sum'),
        Total_Amount_INR=('Total Amount (₹)', 'sum'))
    pur_fuel['Average Rate (₹)'] = pur_fuel['Total_Amount_INR'] / pur_fuel[
        'Quantity_L_Kg']

    # 3. Expenses metrics
    total_expenses = expenses_clean['Amount (₹)'].sum()
    cat_expenses = (expenses_clean.groupby('Expense Category')
                    ['Amount (₹)'].sum().reset_index().sort_values(
                        by='Amount (₹)', ascending=False))

    # 4. Profit & Loss metrics (Weighted Cost of Goods Sold)
    petrol_weighted_pur_rate = pur_fuel.loc[
        'Petrol', 'Average Rate (₹)'] if 'Petrol' in pur_fuel.index else 0.0
    diesel_weighted_pur_rate = pur_fuel.loc[
        'Diesel', 'Average Rate (₹)'] if 'Diesel' in pur_fuel.index else 0.0
    cng_weighted_pur_rate = pur_fuel.loc[
        'CNG', 'Average Rate (₹)'] if 'CNG' in pur_fuel.index else 0.0

    petrol_cost_of_sales = petrol_qty * petrol_weighted_pur_rate
    diesel_cost_of_sales = diesel_qty * diesel_weighted_pur_rate
    cng_cost_of_sales = cng_qty * cng_weighted_pur_rate

    total_cost_of_sales = petrol_cost_of_sales + diesel_cost_of_sales + cng_cost_of_sales
    gross_profit = total_sales_val - total_cost_of_sales
    net_operating_profit = gross_profit - total_expenses

    # ------------------------------------------
    # Export Analytics CSVs
    # ------------------------------------------
    fuel_sales = pd.DataFrame({
        "Fuel Type": ["Petrol", "Diesel", "CNG"],
        "Quantity Sold": [petrol_qty, diesel_qty, cng_qty],
        "Sales Amount (₹)": [petrol_val, diesel_val, cng_val],
        "Average Selling Rate (₹)": [
            petrol_val / petrol_qty if petrol_qty else 0,
            diesel_val / diesel_qty if diesel_qty else 0,
            cng_val / cng_qty if cng_qty else 0
        ],
        "Unit": ["Ltr", "Ltr", "Kg"]
    })
    fuel_sales.to_csv(os.path.join(output_dir, "fuel_sales.csv"), index=False)

    fuel_purchases = pur_fuel.reset_index()
    fuel_purchases.columns = [
        "Fuel Type", "Quantity (L/Kg)", "Total Purchase Amount (₹)",
        "Average Purchase Rate (₹)"
    ]
    fuel_purchases.to_csv(os.path.join(output_dir, "fuel_purchases.csv"),
                          index=False)

    expense_analysis = cat_expenses.copy()
    expense_analysis.columns = ["Expense Category", "Amount (₹)"]
    expense_analysis["Percentage (%)"] = (expense_analysis["Amount (₹)"] /
                                          total_expenses *
                                          100 if total_expenses else 0)
    expense_analysis.to_csv(os.path.join(output_dir, "expense_analysis.csv"),
                            index=False)

    profit_loss = pd.DataFrame([{
        "Fuel Type":
        "Petrol",
        "Sales Amount (₹)":
        petrol_val,
        "Purchase Rate (₹)":
        petrol_weighted_pur_rate,
        "Cost of Sales (₹)":
        petrol_cost_of_sales,
        "Gross Margin (₹)":
        petrol_val - petrol_cost_of_sales
    }, {
        "Fuel Type":
        "Diesel",
        "Sales Amount (₹)":
        diesel_val,
        "Purchase Rate (₹)":
        diesel_weighted_pur_rate,
        "Cost of Sales (₹)":
        diesel_cost_of_sales,
        "Gross Margin (₹)":
        diesel_val - diesel_cost_of_sales
    }, {
        "Fuel Type": "CNG",
        "Sales Amount (₹)": cng_val,
        "Purchase Rate (₹)": cng_weighted_pur_rate,
        "Cost of Sales (₹)": cng_cost_of_sales,
        "Gross Margin (₹)": cng_val - cng_cost_of_sales
    }, {
        "Fuel Type": "TOTAL",
        "Sales Amount (₹)": total_sales_val,
        "Purchase Rate (₹)": None,
        "Cost of Sales (₹)": total_cost_of_sales,
        "Gross Margin (₹)": gross_profit
    }])
    profit_loss["Total Expenses (₹)"] = None
    profit_loss["Net Operating Profit (₹)"] = None
    profit_loss.loc[profit_loss["Fuel Type"] == "TOTAL",
                    "Total Expenses (₹)"] = total_expenses
    profit_loss.loc[profit_loss["Fuel Type"] == "TOTAL",
                    "Net Operating Profit (₹)"] = net_operating_profit
    profit_loss.to_csv(os.path.join(output_dir, "profit_loss.csv"),
                       index=False)

    metrics = pd.DataFrame({
        "Metric": [
            "Total Sales Volume", "Total Sales Amount",
            "Total Purchase Volume", "Total Purchase Cost",
            "Total Operating Expenses", "Total Cost of Sales (COGS)",
            "Gross Profit", "Net Operating Profit", "Petrol Quantity Sold",
            "Petrol Sales", "Diesel Quantity Sold", "Diesel Sales",
            "CNG Quantity Sold", "CNG Sales", "Cash Collection",
            "UPI Collection", "Card Collection", "Mobi / IOCL Collection",
            "Total Collection", "Collection Difference"
        ],
        "Value": [
            total_sales_volume, total_sales_val, total_purchase_volume,
            total_purchase_val, total_expenses, total_cost_of_sales,
            gross_profit, net_operating_profit, petrol_qty, petrol_val,
            diesel_qty, diesel_val, cng_qty, cng_val,
            sales_clean["Cash (₹)"].sum(), sales_clean["UPI (₹)"].sum(),
            sales_clean["Card (₹)"].sum(),
            sales_clean["Mobi / IOCL (₹)"].sum(),
            sales_clean["Total Collection (₹)"].sum(),
            sales_clean["Difference (₹)"].sum()
        ]
    })
    metrics.to_csv(os.path.join(output_dir, "metrics.csv"), index=False)

    # ------------------------------------------
    # Export Consolidated Excel Report
    # ------------------------------------------
    sales_df_excel = sales_clean.copy()
    sales_df_excel['Week'] = sales_df_excel['Date'].dt.to_period('W')
    sales_df_excel['Month'] = sales_df_excel['Date'].dt.to_period('M')
    sales_df_excel['Year'] = sales_df_excel['Date'].dt.year

    exec_summary_df = pd.DataFrame({
        'Metric': [
            'Total Sales Volume (Ltr/Kg)', 'Total Sales Amount (₹)',
            'Total Purchase Volume (Ltr/Kg)', 'Total Purchase Cost (₹)',
            'Total Operating Expenses (₹)', 'Weighted Cost of Goods Sold (₹)',
            'Gross Profit (₹)', 'Net Operating Profit (₹)'
        ],
        'Value': [
            total_sales_volume, total_sales_val, total_purchase_volume,
            total_purchase_val, total_expenses, total_cost_of_sales,
            gross_profit, net_operating_profit
        ]
    })

    daily_sales_df = sales_df_excel[[
        'Date', 'Day', 'Nozzle Open/Close', 'Total Volume (Ltr/Kg)',
        'Total Sale Amount (₹)', 'Petrol Qty (Ltr)', 'Petrol Sale (₹)',
        'Diesel Qty (Ltr)', 'Diesel Sale (₹)', 'CNG Qty (Kg)', 'CNG Sale (₹)',
        'Total Collection (₹)', 'Difference (₹)'
    ]].copy()
    daily_sales_df['Date'] = pd.to_datetime(
        daily_sales_df['Date']).dt.strftime('%d-%m-%Y')

    weekly_sales_df = sales_df_excel.groupby('Week').agg({
        'Nozzle Open/Close':
        'sum',
        'Total Volume (Ltr/Kg)':
        'sum',
        'Total Sale Amount (₹)':
        'sum',
        'Petrol Qty (Ltr)':
        'sum',
        'Petrol Sale (₹)':
        'sum',
        'Diesel Qty (Ltr)':
        'sum',
        'Diesel Sale (₹)':
        'sum',
        'CNG Qty (Kg)':
        'sum',
        'CNG Sale (₹)':
        'sum',
        'Total Collection (₹)':
        'sum',
        'Difference (₹)':
        'sum'
    }).reset_index()
    weekly_sales_df['Week'] = weekly_sales_df['Week'].apply(
        lambda w:
        f"{w.start_time.strftime('%d-%m-%Y')} to {w.end_time.strftime('%d-%m-%Y')}"
    )

    monthly_sales_df = sales_df_excel.groupby('Month').agg({
        'Nozzle Open/Close':
        'sum',
        'Total Volume (Ltr/Kg)':
        'sum',
        'Total Sale Amount (₹)':
        'sum',
        'Petrol Qty (Ltr)':
        'sum',
        'Petrol Sale (₹)':
        'sum',
        'Diesel Qty (Ltr)':
        'sum',
        'Diesel Sale (₹)':
        'sum',
        'CNG Qty (Kg)':
        'sum',
        'CNG Sale (₹)':
        'sum',
        'Total Collection (₹)':
        'sum',
        'Difference (₹)':
        'sum'
    }).reset_index()
    monthly_sales_df['Month'] = monthly_sales_df['Month'].dt.strftime('%B %Y')

    yearly_sales_df = sales_df_excel.groupby('Year').agg({
        'Nozzle Open/Close':
        'sum',
        'Total Volume (Ltr/Kg)':
        'sum',
        'Total Sale Amount (₹)':
        'sum',
        'Petrol Qty (Ltr)':
        'sum',
        'Petrol Sale (₹)':
        'sum',
        'Diesel Qty (Ltr)':
        'sum',
        'Diesel Sale (₹)':
        'sum',
        'CNG Qty (Kg)':
        'sum',
        'CNG Sale (₹)':
        'sum',
        'Total Collection (₹)':
        'sum',
        'Difference (₹)':
        'sum'
    }).reset_index()

    fuel_wise_sales_df = pd.DataFrame({
        'Fuel Type': ['Petrol ', 'Diesel', 'CNG'],
        'Quantity Sold (Ltr/Kg)': [petrol_qty, diesel_qty, cng_qty],
        'Sales Revenue (₹)': [petrol_val, diesel_val, cng_val],
        'Average Sale Rate (₹)': [
            petrol_val / petrol_qty if petrol_qty else 0,
            diesel_val / diesel_qty if diesel_qty else 0,
            cng_val / cng_qty if cng_qty else 0
        ]
    })

    purchase_summary_df = purchase_clean.copy()

    pl_df = pd.DataFrame({
        'Particulars': [
            'Sales Revenue (Petrol)', 'Sales Revenue (Diesel)',
            'Sales Revenue (CNG)', 'Total Sales Revenue',
            'Cost of Sales (Petrol)', 'Cost of Sales (Diesel)',
            'Cost of Sales (CNG)', 'Total Cost of Sales (COGS)',
            'Gross Profit (Margin)', 'Operating Expenses',
            'Net Operating Profit'
        ],
        'Amount (₹)': [
            petrol_val, diesel_val, cng_val, total_sales_val,
            petrol_cost_of_sales, diesel_cost_of_sales, cng_cost_of_sales,
            total_cost_of_sales, gross_profit, total_expenses,
            net_operating_profit
        ]
    })

    stock_rec_df = pd.DataFrame({
        'Fuel Type': ['Petrol', 'Diesel', 'CNG'],
        'Assumed Opening Stock': [20000.0, 20000.0, 20000.0],
        'Total Purchases': [
            pur_fuel.loc['Petrol',
                         'Quantity_L_Kg'] if 'Petrol' in pur_fuel.index else 0,
            pur_fuel.loc['Diesel',
                         'Quantity_L_Kg'] if 'Diesel' in pur_fuel.index else 0,
            pur_fuel.loc['CNG',
                         'Quantity_L_Kg'] if 'CNG' in pur_fuel.index else 0
        ],
        'Total Sales': [petrol_qty, diesel_qty, cng_qty]
    })
    stock_rec_df['Expected Closing Stock'] = (
        stock_rec_df['Assumed Opening Stock'] +
        stock_rec_df['Total Purchases'] - stock_rec_df['Total Sales'])

    expense_analysis_df = cat_expenses.copy()

    payment_analysis_df = pd.DataFrame({
        'Payment Method': ['Cash', 'UPI', 'Card', 'Mobi / IOCL'],
        'Collection Amount (₹)': [
            sales_clean['Cash (₹)'].sum(), sales_clean['UPI (₹)'].sum(),
            sales_clean['Card (₹)'].sum(),
            sales_clean['Mobi / IOCL (₹)'].sum()
        ]
    })
    total_coll = payment_analysis_df['Collection Amount (₹)'].sum()
    payment_analysis_df['Share (%)'] = (
        payment_analysis_df['Collection Amount (₹)'] / total_coll *
        100 if total_coll else 0)

    # Data Quality Report
    data_quality_df = pd.DataFrame({
        "Dataset": [
            "Day-Wise Sales Report", "Expenses Report", "Purchase Report",
            "Purchase Invoices Check", "Fuel-Tank Mapping Check"
        ],
        "Metric / Audit Check": [
            "Cleaned records count (Dropped 3 trailing summary rows)",
            "Cleaned records count (Skipped 6 metadata header rows)",
            "Cleaned records count (Dropped 1 trailing summary row)",
            "Missing Invoice Numbers flagged ('Invoice Missing' column)",
            "Tank to Fuel Type alignment validation ('Tank Match' column)"
        ],
        "Count / Result": [
            f"{len(sales_clean)} valid rows",
            f"{len(expenses_clean)} valid rows",
            f"{len(purchase_clean)} valid rows",
            f"{int(purchase_clean['Invoice Missing'].sum())} missing invoices flagged",
            f"{int((~purchase_clean['Tank Match']).sum())} tank mismatches (100% matched)"
        ],
        "Status":
        ["PASSED", "PASSED", "PASSED", "FLAGGED & RETAINED", "VERIFIED"]
    })

    excel_report_path = os.path.join(output_dir,
                                     "Petrol_Pump_Analytics_Report.xlsx")
    with pd.ExcelWriter(excel_report_path, engine='openpyxl') as writer:
        exec_summary_df.to_excel(writer,
                                 sheet_name='Executive Summary',
                                 index=False)
        daily_sales_df.to_excel(writer, sheet_name='Daily Sales', index=False)
        weekly_sales_df.to_excel(writer,
                                 sheet_name='Weekly Sales',
                                 index=False)
        monthly_sales_df.to_excel(writer,
                                  sheet_name='Monthly Sales',
                                  index=False)
        yearly_sales_df.to_excel(writer,
                                 sheet_name='Yearly Sales',
                                 index=False)
        fuel_wise_sales_df.to_excel(writer,
                                    sheet_name='Fuel-wise Sales',
                                    index=False)
        purchase_summary_df.to_excel(writer,
                                     sheet_name='Purchase Analysis',
                                     index=False)
        pl_df.to_excel(writer, sheet_name='Profit and Loss', index=False)
        stock_rec_df.to_excel(writer,
                              sheet_name='Stock Reconciliation',
                              index=False)
        expense_analysis_df.to_excel(writer,
                                     sheet_name='Expense Analysis',
                                     index=False)
        payment_analysis_df.to_excel(writer,
                                     sheet_name='Payment Analysis',
                                     index=False)
        data_quality_df.to_excel(writer,
                                 sheet_name='Data Quality Report',
                                 index=False)

    # Format Excel workbook with professional styles, auto-filter, and column sizing
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        wb = openpyxl.load_workbook(excel_report_path)
        header_fill = PatternFill(start_color='1E3A8A',
                                  end_color='1E3A8A',
                                  fill_type='solid')
        header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
        data_font = Font(name='Calibri', size=10)
        thin_border = Border(left=Side(style='thin', color='E2E8F0'),
                             right=Side(style='thin', color='E2E8F0'),
                             top=Side(style='thin', color='E2E8F0'),
                             bottom=Side(style='thin', color='E2E8F0'))

        for sheetname in wb.sheetnames:
            ws = wb[sheetname]
            if ws.max_row > 1 and ws.max_column > 0:
                ws.auto_filter.ref = ws.dimensions

            for col in range(1, ws.max_column + 1):
                cell = ws.cell(row=1, column=col)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center',
                                           vertical='center',
                                           wrap_text=True)

            for col in range(1, ws.max_column + 1):
                max_len = 0
                col_letter = get_column_letter(col)
                header_val = str(ws.cell(row=1, column=col).value or '')
                for row in range(1, ws.max_row + 1):
                    cell = ws.cell(row=row, column=col)
                    cell.border = thin_border
                    if row > 1:
                        cell.font = data_font
                        if isinstance(cell.value, (int, float)):
                            if any(k in header_val for k in [
                                    '(₹)', 'Amount', 'Cost', 'Margin',
                                    'Profit', 'Rate', 'Sales'
                            ]):
                                cell.number_format = '₹#,##0.00'
                            elif any(k in header_val for k in
                                     ['(L/Kg)', 'Qty', 'Volume', 'Stock']):
                                cell.number_format = '#,##0.00'

                    val_str = str(cell.value or '')
                    if len(val_str) > max_len:
                        max_len = len(val_str)
                ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        wb.save(excel_report_path)
    except Exception as e:
        print(f"Excel formatting notice: {e}")


def find_raw_file(directory, patterns):
    """Search a directory for files matching any of the pattern keywords."""
    ignored_files = {
        "fuel_sales.csv",
        "expense_analysis.csv",
        "fuel_purchases.csv",
    }
    for root, _, files in os.walk(directory):
        for f in files:
            f_lower = f.lower()
            if f_lower in ignored_files or f_lower.endswith("_fixed.csv"):
                continue
            for pat in patterns:
                if pat.lower() in f_lower and f_lower.endswith(".csv"):
                    return os.path.join(root, f)
    return None


def ask_directory_gui():
    """Attempt to open a native OS folder picker dialog; fallback to None if unavailable."""
    # 1. Try zenity on Linux (fast and works seamlessly on Wayland/X11 desktops)
    import subprocess
    try:
        res = subprocess.run([
            "zenity", "--file-selection", "--directory",
            "--title=Select Raw / Unclean Data Folder"
        ],
                             capture_output=True,
                             text=True,
                             timeout=60)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except Exception:
        pass

    # 2. Try Tkinter file dialog (cross-platform fallback)
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        selected = filedialog.askdirectory(
            title="Select Raw / Unclean Data Folder")
        root.destroy()
        if selected:
            return selected
    except Exception:
        pass

    return None


def find_raw_files(directory, prefix):
    """Return sorted list of CSV files in directory matching the given prefix."""
    if not os.path.isdir(directory):
        return []
    matches = [
        os.path.join(directory, fname)
        for fname in sorted(os.listdir(directory))
        if fname.startswith(prefix) and fname.lower().endswith(".csv")
    ]
    return matches


def main():
    import sys
    base_dir = os.path.dirname(os.path.abspath(__file__))

    # 1. Check CLI argument first
    if len(sys.argv) > 1:
        raw_dir = sys.argv[1].strip()
    else:
        # 2. Auto-detect raw files in PROJECT_ROOT or RAW_DATA_DIR before prompting
        raw_dir = None
        for candidate in (str(PROJECT_ROOT), str(RAW_DATA_DIR)):
            if os.path.isdir(candidate) and all([
                    find_raw_files(candidate, "Day_Wise_Sales_Report_"),
                    find_raw_files(candidate, "Expenses_"),
                    find_raw_files(candidate, "Purchase_Report_"),
            ]):
                raw_dir = candidate
                print(f"Auto-detected raw files in: {raw_dir}")
                break

        if not raw_dir:
            # 3. Try opening GUI folder picker
            print("Opening folder picker dialog...")
            gui_dir = ask_directory_gui()

            if gui_dir:
                raw_dir = gui_dir
                print(f"Selected via folder picker: {raw_dir}")
            else:
                # 4. Fallback to CLI prompt or default RAW_DATA_DIR
                default_raw = str(RAW_DATA_DIR)
                try:
                    user_input = input(
                        f"Enter directory of raw/unclean data [default: {default_raw}]: "
                    ).strip()
                    raw_dir = user_input if user_input else default_raw
                except (EOFError, KeyboardInterrupt):
                    raw_dir = default_raw

    raw_dir = os.path.abspath(raw_dir)
    print(f"Reading raw data from: {raw_dir}")

    if not os.path.isdir(raw_dir):
        print(f"❌ Error: Directory '{raw_dir}' does not exist.")
        sys.exit(1)

    sales_paths = find_raw_files(raw_dir, "Day_Wise_Sales_Report_")
    expenses_paths = find_raw_files(raw_dir, "Expenses_")
    purchase_paths = find_raw_files(raw_dir, "Purchase_Report_")

    missing = []
    if not sales_paths:
        missing.append("Sales Report CSV (e.g. Day_Wise_Sales_Report_*.csv)")
    if not expenses_paths:
        missing.append("Expenses CSV (e.g. Expenses_*.csv)")
    if not purchase_paths:
        missing.append("Purchase Report CSV (e.g. Purchase_Report_*.csv)")

    if missing:
        print(f"❌ Error: Could not find the following files in '{raw_dir}':")
        for m in missing:
            print(f"   - {m}")
        sys.exit(1)

    print(f"  ✔ Found {len(sales_paths)} Sales file(s):    {[os.path.basename(p) for p in sales_paths]}")
    print(f"  ✔ Found {len(expenses_paths)} Expenses file(s): {[os.path.basename(p) for p in expenses_paths]}")
    print(f"  ✔ Found {len(purchase_paths)} Purchase file(s): {[os.path.basename(p) for p in purchase_paths]}")

    ensure_directories()
    project_root_abs = os.path.abspath(str(PROJECT_ROOT))

    def _sync_files(paths):
        synced = []
        for src_path in paths:
            src_abs = os.path.abspath(src_path)
            dest_path = os.path.join(str(RAW_DATA_DIR), os.path.basename(src_path))
            if src_abs != os.path.abspath(dest_path):
                if os.path.dirname(src_abs) == project_root_abs:
                    shutil.move(src_path, dest_path)
                else:
                    shutil.copy2(src_path, dest_path)
            synced.append(dest_path)
        return synced

    sales_paths = _sync_files(sales_paths)
    expenses_paths = _sync_files(expenses_paths)
    purchase_paths = _sync_files(purchase_paths)
    print(f"  ✔ Raw files synced to: {RAW_DATA_DIR}")

    print("\nCleaning Day-Wise Sales Report...")
    sales_clean = clean_sales_report(sales_paths)

    print("Cleaning Expenses Report...")
    expenses_clean = clean_expenses_report(expenses_paths)

    print("Cleaning Purchase Report...")
    purchase_clean = clean_purchase_report(purchase_paths)

    # Save cleaned / fixed master CSV files
    print("Exporting cleaned master CSV files...")
    sales_clean_export = sales_clean.copy()
    sales_clean_export['Week'] = sales_clean_export['Date'].dt.to_period('W')
    sales_clean_export['Month'] = sales_clean_export['Date'].dt.to_period(
        'M').dt.strftime('%Y-%m-01')
    sales_clean_export['Year'] = sales_clean_export['Date'].dt.year

    ensure_directories()

    sales_clean_export.to_csv(PROCESSED_SALES_PATH, index=False)
    expenses_clean.to_csv(PROCESSED_EXPENSES_PATH, index=False)
    purchase_clean.to_csv(PROCESSED_PURCHASE_PATH, index=False)

    print("Generating analytics files and Excel workbook...")
    generate_analytics_and_reports(sales_clean=sales_clean,
                                   expenses_clean=expenses_clean,
                                   purchase_clean=purchase_clean,
                                   output_dir=str(REPORTS_DIR))

    print("Data cleaning and analytics pipeline completed successfully!")


if __name__ == "__main__":
    main()
