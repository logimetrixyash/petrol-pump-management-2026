#!/usr/bin/env python3
"""
Master Application Runner
=========================
Executes the end-to-end pipeline:
  1. petrol_pump.pipeline.cleaning     (Cleans raw datasets, exports fixed CSVs & Excel workbook)
  2. petrol_pump.pipeline.analysis     (Generates all 9 Matplotlib charts in data/reports/charts/)
  3. petrol_pump.forecasting.forecasting (Runs 5-model ensemble next-quarter forecast)
  4. petrol_pump.dashboard.prepare_data  (Prepares JSON/CSV data for the static dashboard)
  5. petrol_pump.dashboard.app & dashboard/ (Launches Streamlit & static dashboard server)
"""

import os
import subprocess
import sys
from pathlib import Path


def run_step(step_name, command, cwd=None, env=None):
    """Run a command as a subprocess, streaming output, and fail fast if an error occurs."""
    print(f"\n{'='*70}")
    print(f"▶ {step_name}")
    print(f"{'='*70}")

    result = subprocess.run(command, cwd=cwd, env=env)
    if result.returncode != 0:
        print(f"\n❌ Error during: {step_name} (Exit code: {result.returncode})")
        sys.exit(result.returncode)


def main():
    project_root = Path(__file__).resolve().parents[1]
    src_dir = project_root / "src"
    python_exe = sys.executable

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{existing_pp}" if existing_pp else str(src_dir)

    raw_dir_arg = [sys.argv[1]] if len(sys.argv) > 1 else []

    run_step(
        "Step 1: Running Data Cleaning & Excel Generation Pipeline",
        [python_exe, "-m", "petrol_pump.pipeline.cleaning", *raw_dir_arg],
        cwd=str(project_root),
        env=env,
    )

    run_step(
        "Step 2: Generating Matplotlib Analytical Charts",
        [python_exe, "-m", "petrol_pump.pipeline.analysis"],
        cwd=str(project_root),
        env=env,
    )

    run_step(
        "Step 3: Running Next-Quarter Ensemble Forecast",
        [python_exe, "-m", "petrol_pump.forecasting.forecasting"],
        cwd=str(project_root),
        env=env,
    )

    run_step(
        "Step 4: Preparing Static Dashboard Data",
        [python_exe, "-m", "petrol_pump.dashboard.prepare_data"],
        cwd=str(project_root),
        env=env,
    )

    dashboard_dir = project_root / "dashboard"
    dashboard_port = "8000"
    print(f"\n{'='*70}")
    print(f"▶ Step 5a: Starting Static Dashboard Server (http://localhost:{dashboard_port})")
    print(f"{'='*70}\n")
    dashboard_proc = subprocess.Popen(
        [python_exe, "-m", "http.server", dashboard_port],
        cwd=str(dashboard_dir),
    )

    app_script = src_dir / "petrol_pump" / "dashboard" / "app.py"
    print(f"\n{'='*70}")
    print("▶ Step 5b: Launching Interactive Streamlit Dashboard")
    print(f"{'='*70}\n")

    streamlit_cmd = [python_exe, "-m", "streamlit", "run", str(app_script)]
    try:
        subprocess.run(streamlit_cmd, cwd=str(project_root), env=env)
    except KeyboardInterrupt:
        print("\n👋 Streamlit dashboard stopped by user.")
    finally:
        dashboard_proc.terminate()
        dashboard_proc.wait()
        print("👋 Static dashboard server stopped.")


if __name__ == "__main__":
    main()
