#!/usr/bin/env python3
"""
Master Application Runner
=========================
Executes the end-to-end pipeline:
  1. petrol_pump_data_cleaning.py  (Cleans raw datasets, exports fixed CSVs & Excel workbook)
  2. petrol_pump_analysis.py       (Generates all 9 Matplotlib charts in charts/)
  3. forecast.py                   (Runs 5-model ensemble next-quarter forecast)
  4. prepare_data.py               (Prepares JSON data for the static dashboard)
  5. app_forecast.py & dashboard/  (Launches Streamlit & static dashboard server)
"""

import sys
import os
import subprocess


def run_step(step_name, command, cwd=None):
    """Run a command as a subprocess, streaming output, and fail fast if an error occurs."""
    print(f"\n{'='*70}")
    print(f"▶ {step_name}")
    print(f"{'='*70}")

    result = subprocess.run(command, cwd=cwd)
    if result.returncode != 0:
        print(
            f"\n❌ Error during: {step_name} (Exit code: {result.returncode})")
        sys.exit(result.returncode)


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    python_exe = sys.executable

    # Optional: pass CLI directory if provided to run.py, e.g. python run.py /path/to/raw_data
    raw_dir_arg = [sys.argv[1]] if len(sys.argv) > 1 else []

    # 1. Run Data Cleaning Pipeline
    cleaning_script = os.path.join(base_dir, "petrol_pump_data_cleaning.py")
    run_step("Step 1: Running Data Cleaning & Excel Generation Pipeline",
             [python_exe, cleaning_script] + raw_dir_arg,
             cwd=base_dir)

    # 2. Run Analytics & Matplotlib Charts Generator
    analysis_script = os.path.join(base_dir, "petrol_pump_analysis.py")
    run_step("Step 2: Generating Matplotlib Analytical Charts",
             [python_exe, analysis_script],
             cwd=base_dir)

    # 3. Run Next-Quarter Forecast
    forecast_script = os.path.join(base_dir, "forecast.py")
    run_step("Step 3: Running Next-Quarter Ensemble Forecast",
             [python_exe, forecast_script],
             cwd=base_dir)

    # 4. Prepare Static Dashboard Data
    prepare_script = os.path.join(base_dir, "prepare_data.py")
    run_step("Step 4: Preparing Static Dashboard Data",
             [python_exe, prepare_script],
             cwd=base_dir)

    # 5. Launch Static Dashboard Server & Streamlit Dashboard
    dashboard_dir = os.path.join(base_dir, "dashboard")
    dashboard_port = "8000"
    print(f"\n{'='*70}")
    print(f"▶ Step 5a: Starting Static Dashboard Server (http://localhost:{dashboard_port})")
    print(f"{'='*70}\n")
    dashboard_proc = subprocess.Popen(
        [python_exe, "-m", "http.server", dashboard_port],
        cwd=dashboard_dir,
    )

    app_script = os.path.join(base_dir, "app_forecast.py")
    print(f"\n{'='*70}")
    print(
        "▶ Step 5b: Launching Interactive Streamlit Dashboard (app_forecast.py)"
    )
    print(f"{'='*70}\n")

    # Run Streamlit using python -m streamlit run app_forecast.py
    streamlit_cmd = [python_exe, "-m", "streamlit", "run", app_script]
    try:
        subprocess.run(streamlit_cmd, cwd=base_dir)
    except KeyboardInterrupt:
        print("\n👋 Streamlit dashboard stopped by user.")
    finally:
        dashboard_proc.terminate()
        dashboard_proc.wait()
        print("👋 Static dashboard server stopped.")


if __name__ == "__main__":
    main()
