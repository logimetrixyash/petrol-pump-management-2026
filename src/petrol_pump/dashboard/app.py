import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import datetime
import os
import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle)
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import matplotlib

# Register TTF font supporting Unicode Rupee symbol (₹) for ReportLab PDF generation
_font_dir = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data",
                         "fonts", "ttf")
_dejavu_reg = os.path.join(_font_dir, "DejaVuSans.ttf")
_dejavu_bold = os.path.join(_font_dir, "DejaVuSans-Bold.ttf")

if os.path.exists(_dejavu_reg) and os.path.exists(_dejavu_bold):
    pdfmetrics.registerFont(TTFont("DejaVuSans", _dejavu_reg))
    pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", _dejavu_bold))
    # Register font family so ReportLab's <b> tag resolves to DejaVuSans-Bold (which has the ₹ glyph)
    from reportlab.pdfbase.pdfmetrics import registerFontFamily
    registerFontFamily("DejaVuSans",
                       normal="DejaVuSans",
                       bold="DejaVuSans-Bold",
                       italic="DejaVuSans",
                       boldItalic="DejaVuSans-Bold")
    PDF_FONT_REGULAR = "DejaVuSans"
    PDF_FONT_BOLD = "DejaVuSans-Bold"
else:
    PDF_FONT_REGULAR = "Helvetica"
    PDF_FONT_BOLD = "Helvetica-Bold"

# Set page configuration to wide layout
st.set_page_config(page_title="Petrol Pump Management System - Dashboard",
                   page_icon="⛽",
                   layout="wide",
                   initial_sidebar_state="expanded")

# Custom CSS for pixel-accurate replication of the dashboard UI
st.markdown("""


<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* =====================================
   GLOBAL
===================================== */

html, body, [class*="css"], .stApp {
    font-family: 'Inter', sans-serif !important;
    color: #000000 !important;
    background: #ffffff !important;
}

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stHeader"],
[data-testid="stMain"] {
    background: #ffffff !important;
}

.main .block-container {
    padding: 1rem 2rem 2rem 2rem;
    max-width: 100%;
    background: #ffffff !important;
}

/* =====================================
   NAVIGATION
===================================== */

.top-nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.75rem 1.25rem;
    margin-bottom: 1rem;
    background: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 10px !important;
}

.brand-container {
    display: flex;
    flex-direction: column;
}

.brand-title-row {
    display: flex;
    align-items: center;
    gap: 0.6rem;
}

.brand-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #000000 !important;
}

.live-badge {
    font-size: 0.72rem;
    font-weight: 600;
    color: #000000 !important;
    background: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 999px;
    padding: 0.15rem 0.6rem;
}

.live-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #000000;
}

.brand-subtitle {
    font-size: 0.78rem;
    color: #444444 !important;
    font-weight: 500;
    margin-top: 0.1rem;
}

.user-profile {
    display: flex;
    align-items: center;
    gap: 0.6rem;
}

.user-name {
    font-size: 0.82rem;
    font-weight: 600;
    color: #000000 !important;
}

.user-avatar {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: #000000;
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.85rem;
    font-weight: 600;
}

/* =====================================
   METRIC CARDS
===================================== */

.metric-card {
    background: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 10px !important;
    padding: 0.9rem 1rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 98px;
    box-shadow: none !important;
}

.metric-card:hover {
    border-color: #000000 !important;
    box-shadow: 0 3px 8px rgba(0,0,0,0.08) !important;
}

.card-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
}

.card-icon-title {
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.card-icon {
    width: 28px;
    height: 28px;
    border: 1px solid #000000;
    border-radius: 7px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.9rem;
    background: #ffffff;
}

.card-label {
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    color: #444444 !important;
    text-transform: uppercase;
}

.card-value {
    font-size: 1.25rem;
    font-weight: 700;
    color: #000000 !important;
    margin-top: 0.35rem;
    margin-bottom: 0.15rem;
    font-variant-numeric: tabular-nums;
}

.card-subtext {
    font-size: 0.72rem;
    font-weight: 500;
}

.sub-negative,
.sub-positive {
    color: #000000 !important;
}

.sub-neutral {
    color: #555555 !important;
}

/* =====================================
   DASHBOARD BOXES
===================================== */

.dashboard-box {
    background: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 10px !important;
    padding: 1rem 1.25rem;
    margin-bottom: 1.25rem;
    height: 100%;
    box-shadow: none !important;
}

.box-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.85rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid #000000 !important;
}

.box-title {
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #000000 !important;
    text-transform: uppercase;
}

.view-all-link {
    font-size: 0.72rem;
    font-weight: 600;
    color: #000000 !important;
    text-decoration: underline;
    cursor: pointer;
}

/* =====================================
   TANK PROGRESS
===================================== */

.tank-item {
    margin-bottom: 1rem;
}

.tank-info-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.8rem;
    margin-bottom: 0.3rem;
}

.tank-name {
    font-weight: 600;
    color: #000000 !important;
}

.tank-pct-badge {
    font-size: 0.72rem;
    font-weight: 700;
    padding: 0.1rem 0.45rem;
    border: 1px solid #000000;
    border-radius: 6px;
    background: #ffffff !important;
    color: #000000 !important;
}

.badge-low,
.badge-ok {
    background: #ffffff !important;
    color: #000000 !important;
}

.tank-sub-row {
    display: flex;
    justify-content: space-between;
    font-size: 0.72rem;
    color: #555555 !important;
    margin-bottom: 0.4rem;
}

.progress-track {
    width: 100%;
    height: 9px;
    background: #ffffff !important;
    border: 1px solid #000000;
    border-radius: 10px;
    overflow: hidden;
}

.progress-fill-petrol,
.progress-fill-diesel,
.progress-fill-cng {
    height: 100%;
    background: #000000 !important;
    border-radius: 10px;
}

/* =====================================
   QUICK ACTIONS
===================================== */

.quick-actions-row {
    display: flex;
    justify-content: space-around;
    align-items: center;
    padding: 0.5rem 0;
}

.action-btn-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.4rem;
    text-decoration: none;
    cursor: pointer;
}

.action-circle {
    width: 44px;
    height: 44px;
    border: 1px solid #000000 !important;
    border-radius: 50%;
    background: #ffffff !important;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.15rem;
}

.action-text {
    font-size: 0.75rem;
    font-weight: 500;
    color: #000000 !important;
}

/* =====================================
   LIVE STATUS
===================================== */

.live-status-container {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 0.75rem;
}

.status-card {
    background: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 10px;
    padding: 0.75rem 0.9rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
}

.status-icon-box {
    width: 34px;
    height: 34px;
    border: 1px solid #000000;
    border-radius: 7px;
    background: #ffffff !important;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
}

.status-meta-title {
    font-size: 0.65rem;
    font-weight: 700;
    color: #444444 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.status-meta-val {
    font-size: 0.95rem;
    font-weight: 700;
    color: #000000 !important;
}

.status-meta-sub {
    font-size: 0.7rem;
    color: #555555 !important;
}

/* =====================================
   PERIOD SUMMARY
===================================== */

.period-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1.25rem 0.75rem;
    padding: 0.5rem 0;
}

.period-cell {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
}

.period-cell-icon {
    font-size: 1.1rem;
    margin-bottom: 0.2rem;
}

.period-cell-title {
    font-size: 0.68rem;
    font-weight: 700;
    color: #444444 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.period-cell-val {
    font-size: 0.95rem;
    font-weight: 700;
    color: #000000 !important;
    margin-top: 0.15rem;
}

/* =====================================
   EMPTY STATE
===================================== */

.empty-state {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 120px;
    color: #555555 !important;
    font-size: 0.82rem;
    font-style: italic;
}

/* =====================================
   FILTER CONTAINERS
===================================== */

.filter-container,
.filter-box {
    background: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 10px !important;
    padding: 12px 15px !important;
}

/* =====================================
   STREAMLIT FILTER WIDGETS
===================================== */

.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"],
.stMultiSelect div[data-baseweb="select"] {
    background: #ffffff !important;
    color: #000000 !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
}

.stSelectbox label,
.stMultiSelect label,
.stDateInput label,
.stTextInput label,
.stNumberInput label,
.stSlider label,
.stRadio label {
    color: #000000 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
}

div[data-testid="stSelectbox"] {
    background: #ffffff !important;
}

div[data-testid="stSelectbox"] div[data-baseweb="select"] {
    background-color: #ffffff !important;
    color: #000000 !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
}

div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    background-color: #ffffff !important;
    color: #000000 !important;
}

div[data-testid="stSelectbox"] input {
    background-color: #ffffff !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}

div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
div[data-baseweb="menu"],
ul[role="listbox"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}

li[role="option"],
div[role="option"] {
    background-color: #ffffff !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}

li[role="option"]:hover,
div[role="option"]:hover {
    background-color: #f1f5f9 !important;
    color: #000000 !important;
}

li[aria-selected="true"],
div[aria-selected="true"] {
    background-color: #e5e7eb !important;
    color: #000000 !important;
}



/* =====================================
   CHART SECTION BACKGROUNDS
===================================== */

[data-testid="stPlotlyChart"],
[data-testid="stVegaLiteChart"],
[data-testid="stArrowVegaLiteChart"],
[data-testid="stAltairChart"],
[data-testid="stPyplotChart"],
[data-testid="stChart"] {
    background: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 10px !important;
    padding: 8px !important;
}

.js-plotly-plot,
.plot-container,
.svg-container,
.main-svg {
    background: #ffffff !important;
}

.js-plotly-plot text {
    fill: #000000 !important;
    font-family: 'Inter', sans-serif !important;
}

div[data-testid="stVegaLiteChart"],
div[data-testid="stArrowVegaLiteChart"],
div[data-testid="stElementContainer"]:has(
    [data-testid="stVegaLiteChart"]
) {
    background: #ffffff !important;
    color: #000000 !important;
    border-radius: 10px !important;
}

div[data-testid="stVegaLiteChart"] iframe {
    background: #ffffff !important;
    color-scheme: light !important;
}

div[data-testid="stVegaLiteChart"] > div {
    background: #ffffff !important;
}

div[data-testid="stVegaLiteChart"] canvas,
div[data-testid="stVegaLiteChart"] svg {
    background-color: #ffffff !important;
}

.dashboard-box .box-title {
    color: #000000 !important;
    background: #ffffff !important;
}

/* =====================================
   HEADINGS
===================================== */

h1, h2, h3, h4, h5, h6 {
    color: #000000 !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 700 !important;
}

/* =====================================
   BUTTONS - MAIN CONTENT
===================================== */

.stButton button,
.stDownloadButton button {
    background: #ffffff !important;
    color: #000000 !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    padding: 0.5rem 1rem !important;
    transition: all 0.2s ease !important;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background: #000000 !important;
    color: #ffffff !important;
    border: 1px solid #000000 !important;
}

/* =====================================
   TABLES
===================================== */

[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border: 1px solid #000000 !important;
    border-radius: 10px !important;
    overflow: hidden;
}

[data-testid="stDataFrame"] {
    background: #ffffff !important;
}

[data-testid="stDataFrame"] * {
    font-family: 'Inter', sans-serif !important;
}

/* =====================================
   EXPANDER
===================================== */

[data-testid="stExpander"] {
    background: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 10px !important;
    box-shadow: none !important;
    margin-top: 1rem !important;
    margin-bottom: 1.25rem !important;
}

[data-testid="stExpander"] summary {
    background: #ffffff !important;
    color: #000000 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.85rem !important;
    font-weight: 700 !important;
    padding: 0.85rem 1.1rem !important;
}

[data-testid="stExpander"] summary p {
    color: #000000 !important;
    font-weight: 700 !important;
}

[data-testid="stExpander"] details,
[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
    background: #ffffff !important;
}

[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
    padding: 1rem 1.1rem !important;
}

/* =====================================
   TABS
===================================== */

.stTabs [data-baseweb="tab-list"] {
    background: #ffffff !important;
    border-bottom: 1px solid #000000 !important;
    gap: 1rem !important;
}

.stTabs [data-baseweb="tab"] {
    background: #ffffff !important;
    color: #444444 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    padding: 0.65rem 0.85rem !important;
    border-radius: 7px 7px 0 0 !important;
}

.stTabs [data-baseweb="tab"]:hover {
    color: #000000 !important;
    background: #f5f5f5 !important;
}

.stTabs [aria-selected="true"] {
    color: #000000 !important;
    background: #ffffff !important;
    font-weight: 700 !important;
    border-bottom: 2px solid #000000 !important;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    background-color: #000000 !important;
}

/* =====================================
   DOWNLOAD BUTTON - MAIN CONTENT
===================================== */

.stDownloadButton button {
    background: #ffffff !important;
    color: #000000 !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    padding: 0.5rem 1rem !important;
    transition: all 0.2s ease !important;
}

.stDownloadButton button:hover {
    background: #000000 !important;
    color: #ffffff !important;
    border: 1px solid #000000 !important;
}

/* =====================================
   SIDEBAR - DARK BLUE
===================================== */

[data-testid="stSidebar"],
[data-testid="stSidebar"] > div {
    background: linear-gradient(
        180deg, #1e293b 0%, #0f172a 100%
    ) !important;
}

[data-testid="stSidebar"] * {
    color: #e7edf7;
}

/* =====================================
   SIDEBAR NAVIGATION BUTTONS
===================================== */

section[data-testid="stSidebar"] div.stButton > button {
    width: calc(100% - 12px) !important;
    min-height: 42px !important;

    background: #ffffff !important;
    color: #000000 !important;

    border: 1px solid #000000 !important;
    border-radius: 8px !important;

    font-family: 'Inter', sans-serif !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;

    text-align: left !important;
    justify-content: flex-start !important;

    padding: 0.5rem 1rem !important;
    margin-left: 8px !important;
    margin-bottom: 8px !important;

    transition: all 0.2s ease !important;
}

/* Navigation button text */
section[data-testid="stSidebar"] div.stButton > button p {
    color: #000000 !important;
    text-align: left !important;
    width: 100% !important;
}

/* Navigation hover */
section[data-testid="stSidebar"] div.stButton > button:hover {
    background: #000000 !important;
    color: #ffffff !important;
    border: 1px solid #000000 !important;
}

section[data-testid="stSidebar"] div.stButton > button:hover p {
    color: #ffffff !important;
}

/* Active navigation button */
section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {
    background: #000000 !important;
    color: #ffffff !important;
    border: 1px solid #ffffff !important;
}

section[data-testid="stSidebar"] div.stButton > button[kind="primary"] p {
    color: #ffffff !important;
}

/* =====================================
   SIDEBAR EXCEL DOWNLOAD BUTTON
===================================== */

section[data-testid="stSidebar"] div.stDownloadButton button {
    width: calc(100% - 12px) !important;
    min-height: 42px !important;
    margin-left: 8px !important;

    background: #ffffff !important;
    color: #000000 !important;

    border: 1px solid #000000 !important;
    border-radius: 8px !important;

    font-family: 'Inter', sans-serif !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;

    text-align: left !important;
    justify-content: flex-start !important;

    padding: 0.5rem 1rem !important;
    transition: all 0.2s ease !important;
}

section[data-testid="stSidebar"] div.stDownloadButton button p {
    color: #000000 !important;
    text-align: left !important;
    width: 100% !important;
}

section[data-testid="stSidebar"] div.stDownloadButton button:hover {
    background: #000000 !important;
    color: #ffffff !important;
    border: 1px solid #ffffff !important;
}

section[data-testid="stSidebar"] div.stDownloadButton button:hover p {
    color: #ffffff !important;
}

/* =====================================
   SIDEBAR COLLAPSE / EXPAND BUTTON
===================================== */

[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stHeader"] button,
button[kind="header"] {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
}

[data-testid="stSidebarCollapseButton"] svg,
[data-testid="stSidebarCollapsedControl"] svg,
[data-testid="stHeader"] button svg,
button[kind="header"] svg {
    color: #000000 !important;
    fill: none !important;
    stroke: #000000 !important;
}

[data-testid="stSidebarCollapseButton"]:hover,
[data-testid="stSidebarCollapsedControl"]:hover,
[data-testid="stHeader"] button:hover,
button[kind="header"]:hover {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

[data-testid="stHeader"] button:focus,
[data-testid="stHeader"] button:active {
    background: transparent !important;
    box-shadow: none !important;
}

/* =====================================
   STREAMLIT METRICS
===================================== */

div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    font-weight: 900 !important;
    font-size: 30px !important;
    color: #000000 !important;
}

div[data-testid="stMetric"] [data-testid="stMetricLabel"] {
    font-weight: 700 !important;
    color: #000000 !important;
}

/* =====================================
   FOOTER
===================================== */

.dashboard-footer {
    text-align: center;
    padding-top: 1.5rem;
    padding-bottom: 0.5rem;
    font-size: 0.75rem;
    color: #555555 !important;
    border-top: 1px solid #000000 !important;
    margin-top: 1.5rem;
    background: #ffffff !important;
}

/* =====================================
   RESPONSIVE
===================================== */

@media (max-width: 768px) {
    .main .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }

    .live-status-container {
        grid-template-columns: repeat(2, 1fr);
    }

    .period-grid {
        grid-template-columns: repeat(2, 1fr);
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.2rem !important;
    }

    .stTabs [data-baseweb="tab"] {
        font-size: 0.68rem !important;
        padding: 0.5rem !important;
    }
}

</style>

""",
            unsafe_allow_html=True)

alt.theme.enable("none")

CHART_CONFIG = {
    "background": "#ffffff",
    "font": "Inter",
    "axis": {
        "labelColor": "#000000",
        "titleColor": "#000000",
        "labelFont": "Inter",
        "titleFont": "Inter",
        "labelFontSize": 12,
        "titleFontSize": 13,
        "labelFontWeight": 500,
        "titleFontWeight": 700,
        "gridColor": "#e5e5e5",
        "domainColor": "#000000",
        "tickColor": "#000000"
    },
    "legend": {
        "labelColor": "#000000",
        "titleColor": "#000000",
        "labelFont": "Inter",
        "titleFont": "Inter",
        "labelFontSize": 13,
        "titleFontSize": 13,
        "labelFontWeight": 600,
        "titleFontWeight": 700
    },
    "title": {
        "color": "#000000",
        "font": "Inter"
    },
    "view": {
        "stroke": "#000000"
    }
}


# -------------------------------------------------------------
# Data Loading & Preparation
# -------------------------------------------------------------
@st.cache_data
def load_datasets():
    from petrol_pump.config import PROCESSED_DATA_DIR, REPORTS_DIR

    data_dir = str(PROCESSED_DATA_DIR)
    analytics_dir = str(REPORTS_DIR)

    def data_path(filename):
        candidates = [
            os.path.join(data_dir, filename),
            os.path.join(analytics_dir, filename),
        ]

        for candidate in candidates:
            if os.path.exists(candidate):
                return candidate

        raise FileNotFoundError(f"CSV file not found: {filename}")

    # ----------------------------------------
    # 1. ORIGINAL THREE DATASETS
    # ----------------------------------------

    sales_df = pd.read_csv(data_path("Day_Wise_Sales_Report_fixed.csv"),
                           parse_dates=["Date"])

    expenses_df = pd.read_csv(data_path("Expenses_fixed.csv"),
                              parse_dates=["Date"])

    purchase_df = pd.read_csv(data_path("Purchase_Report_fixed.csv"),
                              parse_dates=["Purchase Date"])

    # Sort original datasets
    sales_df = sales_df.sort_values(by="Date").reset_index(drop=True)

    expenses_df = expenses_df.sort_values(by="Date").reset_index(drop=True)

    purchase_df = purchase_df.sort_values(by="Purchase Date").reset_index(
        drop=True)

    # ----------------------------------------
    # 2. FIVE ANALYSIS DATASETS
    # ----------------------------------------

    expense_df = pd.read_csv(data_path("expense_analysis.csv"))

    purchases_df = pd.read_csv(data_path("fuel_purchases.csv"))

    fuel_sales_df = pd.read_csv(data_path("fuel_sales.csv"))

    metrics_df = pd.read_csv(data_path("metrics.csv"))

    profit_loss_df = pd.read_csv(data_path("profit_loss.csv"))

    return (sales_df, expenses_df, purchase_df, expense_df, purchases_df,
            fuel_sales_df, metrics_df, profit_loss_df)


# ----------------------------------------
# LOAD ALL EIGHT DATASETS
# ----------------------------------------

(sales_df, expenses_df, purchase_df, expense_df, purchases_df, fuel_sales_df,
 metrics_df, profit_loss_df) = load_datasets()


# -------------------------------------------------------------
# PAGE NAVIGATION + DAY-WISE SALES REPORT
# -------------------------------------------------------------
def render_daywise_sales_report(sales_data):
    """Interactive day-wise report matching the supplied reference screen."""
    df = sales_data.copy()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"]).sort_values("Date")

    st.markdown("""
    <style>
    .stApp {background:#f5f7fb;}
    [data-testid="stSidebar"] {background:#172338;}
    [data-testid="stSidebar"] * {color:#e7edf7;}
    .report-header {background:#fff;border:1px solid #e5eaf2;border-radius:12px;
      padding:16px 20px;margin-bottom:14px; font-weight:400;}
    .report-header h2 {font-size:21px;margin:0;color:#172338;}
    .report-header p {font-size:12px;color:#718096;margin:5px 0 0;font-weight: 700;font-size:1.15rem;color: #000000 !important;}
    .kpi {background:#fff;border:1px solid ; solid;
      border-radius:10px;padding:13px 15px;min-height:108px;}
    .kpi-label {font-size:10px;letter-spacing:.08em;color:#7b8798;font-weight:700;}
    .kpi-value {font-size:21px;font-weight:800;color:#1e293b;margin-top:8px;}
    .kpi-sub {font-size:11px;color:#8792a2;margin-top:4px;}
    div[data-testid="stDataFrame"] {border:1px solid #e5eaf2;border-radius:8px;}
    </style>
    """,
                unsafe_allow_html=True)

    min_date, max_date = df["Date"].min().date(), df["Date"].max().date()
    st.markdown(f"""
    <div class="report-header">
      <p>Petrol Pump Management System &nbsp;·&nbsp; {min_date:%d %b %Y} to {max_date:%d %b %Y}
      &nbsp;·&nbsp; {len(df)} report days</p>
    </div>
    """,
                unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="report-panel">', unsafe_allow_html=True)
        st.caption("⚡ QUICK RANGE & FILTERS")
        q1, q2, q3, q4, q5 = st.columns([1.1, 1.2, 1.2, 1.3, 1.2])
        with q1:
            quick_range = st.selectbox("Quick range", [
                "All Data", "Today", "Yesterday", "Last 7 Days",
                "Last 30 Days", "This Month", "Custom Range"
            ],
                                       index=0)
        with q2:
            fuel_type = st.selectbox("Fuel type",
                                     ["All Fuels", "Petrol", "Diesel", "CNG"])
        with q3:
            sort_order = st.selectbox("Sort", ["Oldest First", "Newest First"])
        if quick_range == "Custom Range":
            with q4:
                date_start = st.date_input("From date",
                                           value=min_date,
                                           min_value=min_date,
                                           max_value=max_date)
            with q5:
                date_end = st.date_input("To date",
                                         value=max_date,
                                         min_value=min_date,
                                         max_value=max_date)
        else:
            today = max_date
            if quick_range == "Today":
                date_start = date_end = today
            elif quick_range == "Yesterday":
                date_start = date_end = today - datetime.timedelta(days=1)
            elif quick_range == "Last 7 Days":
                date_start, date_end = max(min_date, today -
                                           datetime.timedelta(days=6)), today
            elif quick_range == "Last 30 Days":
                date_start, date_end = max(min_date, today -
                                           datetime.timedelta(days=29)), today
            elif quick_range == "This Month":
                date_start, date_end = today.replace(day=1), today
            else:
                date_start, date_end = min_date, max_date
        if date_start > date_end:
            st.warning("From date must be on or before To date.")
            date_start, date_end = date_end, date_start
        st.markdown('</div>', unsafe_allow_html=True)

    filtered = df[(df["Date"].dt.date >= date_start)
                  & (df["Date"].dt.date <= date_end)].copy()
    if fuel_type == "Petrol":
        sales_col, qty_col = "Petrol Sale (₹)", "Petrol Qty (Ltr)"
        fuel_label = "Petrol"
    elif fuel_type == "Diesel":
        sales_col, qty_col = "Diesel Sale (₹)", "Diesel Qty (Ltr)"
        fuel_label = "Diesel"
    elif fuel_type == "CNG":
        sales_col, qty_col = "CNG Sale (₹)", "CNG Qty (Kg)"
        fuel_label = "CNG"
    else:
        sales_col, qty_col = "Total Sale Amount (₹)", "Total Volume (Ltr/Kg)"
        fuel_label = "All Fuels"

    total_sales = float(filtered[sales_col].sum()) if len(filtered) else 0
    total_volume = float(filtered[qty_col].sum()) if len(filtered) else 0
    total_collections = float(
        filtered["Total Collection (₹)"].sum()) if len(filtered) else 0
    avg_sales = total_sales / max(filtered["Date"].dt.date.nunique(), 1)
    peak_idx = filtered[sales_col].idxmax() if len(filtered) else None
    peak_value = float(filtered.loc[peak_idx,
                                    sales_col]) if peak_idx is not None else 0
    peak_date = filtered.loc[peak_idx, "Date"].strftime(
        "%d %b %Y") if peak_idx is not None else "—"
    active_days = int((filtered[sales_col] > 0).sum()) if len(filtered) else 0
    shifts = int(filtered["Shifts"].sum()) if len(filtered) else 0
    net_diff = float(filtered["Difference (₹)"].sum()) if len(filtered) else 0

    def kpi(label, value, sub):
        return f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-sub">{sub}</div></div>'

    kcols = st.columns(5)
    values = [
        ("TOTAL SALES AMOUNT", f"₹ {total_sales:,.2f}",
         f"{shifts:,} shifts · {active_days} active days"),
        ("TOTAL VOLUME SOLD", f"{total_volume:,.2f}", "Ltr / Kg"),
        ("DAILY AVG SALES", f"₹ {avg_sales:,.2f}", "Per active report day"),
        ("PEAK SALES DAY", f"₹ {peak_value:,.2f}", peak_date),
        ("TOTAL COLLECTIONS", f"₹ {total_collections:,.2f}",
         f"Difference: ₹ {net_diff:,.2f}"),
    ]
    for col, item in zip(kcols, values):
        with col:
            st.markdown(kpi(*item), unsafe_allow_html=True)

    st.markdown('<div class="report-panel">', unsafe_allow_html=True)
    st.markdown("**Daily Sales Trend**")
    if filtered.empty:
        st.info("No sales data for the selected filters.")
    else:
        trend = filtered[["Date", sales_col, qty_col]].copy()
        trend = trend.rename(columns={
            sales_col: "Sales (₹)",
            qty_col: "Volume"
        })
        bars = alt.Chart(trend).mark_bar(
            color="#2fc49a",
            cornerRadiusTopLeft=3,
            cornerRadiusTopRight=3,
            size=15).encode(x=alt.X("Date:T",
                                    title=None,
                                    axis=alt.Axis(format="%d %b",
                                                  labelAngle=0)),
                            y=alt.Y("Sales (₹):Q",
                                    title="Sales (₹)",
                                    axis=alt.Axis(format="~s")),
                            tooltip=[
                                alt.Tooltip("Date:T", title="Date"),
                                alt.Tooltip("Sales (₹):Q", format=",.2f")
                            ])
        line = alt.Chart(trend).mark_line(
            color="#3478f6",
            strokeWidth=2.5,
            point=alt.OverlayMarkDef(size=35)).encode(
                x=alt.X("Date:T"),
                y=alt.Y("Volume:Q",
                        title="Volume (Ltr/Kg)",
                        axis=alt.Axis(orient="right", format="~s")),
                tooltip=[
                    alt.Tooltip("Date:T", title="Date"),
                    alt.Tooltip("Volume:Q", format=",.2f")
                ])
        chart = alt.layer(bars, line).resolve_scale(
            y="independent").properties(height=300).configure_view(
                strokeOpacity=0).configure_axis(labelColor="#7b8798",
                                                titleColor="#64748b",
                                                gridColor="#edf1f6")
        st.altair_chart(chart, width="stretch")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="report-panel">', unsafe_allow_html=True)
    table_title, table_total = st.columns([3, 1])
    with table_title:
        st.markdown("**Day-by-Day Sales Breakdown**")
        st.caption(
            f"Showing {len(filtered)} days · {active_days} active selling days · {fuel_label}"
        )
    with table_total:
        st.metric("Filtered sales total", f"₹{total_sales:,.2f}")
    display = filtered.copy()

    if sort_order == "Newest First":
        display = display.sort_values("Date", ascending=False)

    display["Date"] = display["Date"].dt.strftime("%d %b %Y")

    display_cols = [
        "Date", "Day", "Shifts", "Total Volume (Ltr/Kg)", "Petrol Qty (Ltr)",
        "Petrol Sale (₹)", "Diesel Qty (Ltr)", "Diesel Sale (₹)",
        "CNG Qty (Kg)", "CNG Sale (₹)", "Total Sale Amount (₹)", "Cash (₹)",
        "UPI (₹)", "Card (₹)", "Mobi / IOCL (₹)", "Total Collection (₹)",
        "Difference (₹)"
    ]

    display = display[[c for c in display_cols if c in display.columns]]

    # Currency formatting
    currency_cols = [c for c in display.columns if "(₹)" in c]

    volume_cols = [c for c in display.columns if "Qty" in c or "Volume" in c]

    format_dict = {col: "₹{:,.2f}" for col in currency_cols}

    format_dict.update({col: "{:,.2f}" for col in volume_cols})

    # Table styling
    styled_display = (display.style.format(
        format_dict, na_rep="-").set_properties(
            **{
                "background-color": "#F1F5F9",
                "color": "#1E293B",
                "border-color": "#CBD5E1",
                "padding": "4px 5px",
                "text-align": "right",
                "font-size": "11px",
                "white-space": "nowrap"
            }).set_table_styles([{
                "selector": "th",
                "props": [("background-color", "#1E293B"),
                          ("color", "#FFFFFF"), ("font-weight", "600"),
                          ("text-align", "center"), ("padding", "6px 4px"),
                          ("font-size", "10px"), ("white-space", "normal"),
                          ("border-color", "#334155")]
            }, {
                "selector": "td",
                "props": [("border-bottom", "1px solid #CBD5E1"),
                          ("padding", "4px 5px"), ("font-size", "11px")]
            }, {
                "selector": "table",
                "props": [("width", "100%"), ("table-layout", "fixed"),
                          ("border-collapse", "collapse")]
            }]))

    st.dataframe(
        styled_display,
        width="stretch",
        hide_index=True,
        height=500,
        column_config={
            "Date": st.column_config.TextColumn("Date", width="small"),
            "Day": st.column_config.TextColumn("Day", width="small"),
            "Shifts": st.column_config.TextColumn("Shifts", width="small"),
            "Total Volume (Ltr/Kg)": st.column_config.NumberColumn(
                "Volume", width="small"),
            "Petrol Qty (Ltr)": st.column_config.NumberColumn("Petrol Qty",
                                                              width="small"),
            "Petrol Sale (₹)": st.column_config.NumberColumn("Petrol Sale",
                                                             width="small"),
            "Diesel Qty (Ltr)": st.column_config.NumberColumn("Diesel Qty",
                                                              width="small"),
            "Diesel Sale (₹)": st.column_config.NumberColumn("Diesel Sale",
                                                             width="small"),
            "CNG Qty (Kg)": st.column_config.NumberColumn("CNG Qty",
                                                          width="small"),
            "CNG Sale (₹)": st.column_config.NumberColumn("CNG Sale",
                                                          width="small"),
            "Total Sale Amount (₹)": st.column_config.NumberColumn(
                "Total Sale", width="small"),
            "Cash (₹)": st.column_config.NumberColumn("Cash", width="small"),
            "UPI (₹)": st.column_config.NumberColumn("UPI", width="small"),
            "Card (₹)": st.column_config.NumberColumn("Card", width="small"),
            "Mobi / IOCL (₹)": st.column_config.NumberColumn("Mobi / IOCL",
                                                             width="small"),
            "Total Collection (₹)": st.column_config.NumberColumn(
                "Collection", width="small"),
            "Difference (₹)": st.column_config.NumberColumn("Difference",
                                                            width="small")
        })
    csv_bytes = display.to_csv(index=False).encode("utf-8-sig")
    st.download_button("⬇ Download filtered report (CSV)",
                       csv_bytes,
                       file_name="day_wise_sales_report.csv",
                       mime="text/csv")
    st.markdown('</div>', unsafe_allow_html=True)


def render_mis_report():

    # ==================================================
    # 1. CSS
    # ==================================================

    st.markdown("""
    <style>
    .mis-header {
        font-size: 27px;
        font-weight: 800;
        color: var(--text-color);
        margin-bottom: 3px;
    }
    .mis-subtitle {
        color: gray;
        font-size: 14px;
        margin-bottom: 22px;
    }
    .mis-section {
        font-size: 19px;
        font-weight: 800;
        margin-top: 25px;
        margin-bottom: 12px;
        border-bottom: 2px solid #80808040;
        padding-bottom: 8px;
    }
    div[data-testid="stMetric"] {
        background: var(--secondary-background-color);
        border: 1px solid #80808035;
        padding: 16px;
        border-radius: 10px;
    }
    div[data-testid="stMetricValue"] {
        font-weight: 850 !important;
    }
    </style>
    """,
                unsafe_allow_html=True)

    # ==================================================
    # 2. CHECK ALL DATASETS
    # ==================================================

    required_datasets = {
        "Original Sales": sales_df,
        "Original Expenses": expenses_df,
        "Original Purchases": purchase_df,
        "Expense Analysis": expense_df,
        "Fuel Purchases": purchases_df,
        "Fuel Sales": fuel_sales_df,
        "Metrics": metrics_df,
        "Profit & Loss": profit_loss_df
    }

    missing = [
        name for name, df in required_datasets.items()
        if df is None or df.empty
    ]

    if missing:
        st.error("The following datasets are missing or empty: " +
                 ", ".join(missing))
        return

    # Keep all original DataFrames unchanged
    expense_data = expense_df.copy()
    purchase_data = purchases_df.copy()
    fuel_sales_data = fuel_sales_df.copy()
    metrics_data = metrics_df.copy()
    profit_data = profit_loss_df.copy()
    original_sales = sales_df.copy()

    # ==================================================
    # 3. HELPER FUNCTIONS
    # ==================================================

    def find_column(df, names):
        """Find a column using possible column-name variations."""

        columns = {str(c).strip().lower(): c for c in df.columns}

        for name in names:
            if name.lower() in columns:
                return columns[name.lower()]

        return None

    def to_num(value):
        """Convert currency/numeric values safely."""

        return pd.to_numeric(pd.Series([value]).astype(str).str.replace(
            ",", "",
            regex=False).str.replace("₹", "",
                                     regex=False).str.replace(" ",
                                                              "",
                                                              regex=False),
                             errors="coerce").fillna(0).iloc[0]

    def fmt_money(value):
        return f"₹{to_num(value):,.2f}"

    def get_metric(names, default=0):
        """Get a value from metrics.csv."""

        name_col = find_column(metrics_data, ["Metric", "Particulars", "Name"])

        value_col = find_column(metrics_data,
                                ["Value", "Amount", "Amount (₹)"])

        if name_col is None or value_col is None:
            return default

        for name in names:
            match = metrics_data[metrics_data[name_col].astype(
                str).str.strip().str.lower() == name.lower()]

            if not match.empty:
                return to_num(match.iloc[0][value_col])

        return default

    def total_from_df(df, column):
        """Use TOTAL row if available, otherwise sum rows."""

        if column is None:
            return 0

        total_rows = df[df.astype(str).apply(
            lambda row: row.str.strip().str.upper().eq("TOTAL").any(), axis=1)]

        if not total_rows.empty:
            return to_num(total_rows.iloc[0][column])

        return pd.to_numeric(df[column].astype(str).str.replace(
            ",", "", regex=False).str.replace("₹", "", regex=False),
                             errors="coerce").fillna(0).sum()

    def style_dataframe(df):
        return (df.style.set_properties(
            **{
                "background-color": "#F1F5F9",
                "color": "#1E293B",
                "border-color": "#CBD5E1",
                "padding": "8px"
            }).set_table_styles([{
                "selector": "th",
                "props": [("background-color", "#1E293B"),
                          ("color", "#FFFFFF"), ("font-weight", "600"),
                          ("text-align", "center"), ("padding", "10px"),
                          ("border-color", "#334155")]
            }, {
                "selector": "td",
                "props": [("border-bottom", "1px solid #CBD5E1")]
            }]))

    # ==================================================
    # 4. HEADER
    # ==================================================

    st.markdown(
        '<div class="mis-header">Jai Maa Bhagwati Filling Station</div>',
        unsafe_allow_html=True)

    st.markdown('<div class="mis-subtitle">Monthly MIS Report</div>',
                unsafe_allow_html=True)

    # These are aggregate analysis CSVs, so their totals
    # represent the complete exported analysis period.

    # ==================================================
    # 5. GET FINANCIAL TOTALS
    # ==================================================

    sales_amount_col = find_column(
        fuel_sales_data,
        ["Sales Amount (₹)", "Sale Amount (₹)", "Sales (₹)", "Amount (₹)"])

    purchase_amount_col = find_column(purchase_data, [
        "Total Purchase Amount (₹)", "Purchase Amount (₹)", "Total Amount (₹)"
    ])

    expense_amount_col = find_column(
        expense_data, ["Amount (₹)", "Total Amount (₹)", "Amount"])

    gross_profit_col = find_column(profit_data,
                                   ["Gross Profit (₹)", "Gross Profit"])

    net_profit_col = find_column(
        profit_data,
        ["Net Operating Profit (₹)", "Net Profit (₹)", "Net Profit"])

    # Prefer metrics.csv for overall totals.
    total_sales = get_metric(
        ["Total Sales Revenue", "Total Sales", "Sales Revenue"],
        total_from_df(fuel_sales_data, sales_amount_col))

    total_expenses = get_metric(["Total Expenses", "Total Expense"],
                                total_from_df(expense_data,
                                              expense_amount_col))

    gross_profit = total_from_df(profit_data, gross_profit_col)

    if gross_profit == 0:
        gross_profit = get_metric(["Gross Profit", "Total Gross Profit"], 0)

    net_profit = get_metric(
        ["Net Operating Profit", "Net Profit", "Net Profit / Loss"], 0)

    if net_profit == 0:
        net_profit = (total_from_df(profit_data, net_profit_col)
                      if net_profit_col else gross_profit - total_expenses)

    # ==================================================
    # A. FINANCIAL OVERVIEW
    # ==================================================

    st.markdown("### Financial Overview")

    k1, k2, k3, k4 = st.columns(4)

    k1.metric("TOTAL SALES REVENUE", fmt_money(total_sales))
    k2.metric("GROSS PROFIT", fmt_money(gross_profit))
    k3.metric("TOTAL EXPENSES", fmt_money(total_expenses))
    k4.metric("NET PROFIT / LOSS", fmt_money(net_profit))

    # ==================================================
    # B. FUEL RATES & MARGIN
    # ==================================================

    st.markdown('<div class="mis-section">A. Fuel Rates & Margin</div>',
                unsafe_allow_html=True)

    # Exact columns from fuel_sales.csv
    fs_fuel_col = find_column(fuel_sales_data, ["Fuel Type"])

    fs_rate_col = find_column(fuel_sales_data, ["Average Selling Rate (₹)"])

    # Exact columns from fuel_purchases.csv
    fp_fuel_col = find_column(purchase_data, ["Fuel Type"])

    fp_rate_col = find_column(purchase_data, ["Average Purchase Rate (₹)"])

    rate_rows = []

    for fuel in ["Petrol", "Diesel", "CNG"]:

        sale_rate = 0.0
        cost_rate = 0.0

        sale_row = fuel_sales_data[fuel_sales_data[fs_fuel_col].astype(
            str).str.strip().str.lower() == fuel.lower()]

        purchase_row = purchase_data[purchase_data[fp_fuel_col].astype(
            str).str.strip().str.lower() == fuel.lower()]

        if not sale_row.empty:
            sale_rate = to_num(sale_row.iloc[0][fs_rate_col])

        if not purchase_row.empty:
            cost_rate = to_num(purchase_row.iloc[0][fp_rate_col])

        rate_rows.append({
            "Fuel": fuel,
            "Cost Price (₹)": cost_rate,
            "Sale Price (₹)": sale_rate,
            "Margin (₹)": sale_rate - cost_rate
        })

    fuel_rates_df = pd.DataFrame(rate_rows)

    st.dataframe(fuel_rates_df.style.format({
        "Cost Price (₹)": "₹{:,.2f}",
        "Sale Price (₹)": "₹{:,.2f}",
        "Margin (₹)": "₹{:,.2f}"
    }).set_properties(
        **{
            "background-color": "#F1F5F9",
            "color": "#1E293B",
            "border-color": "#CBD5E1"
        }).set_table_styles([{
            "selector": "th",
            "props": [("background-color", "#1E293B"), ("color", "white"),
                      ("font-weight", "600"), ("text-align", "center")]
        }]),
                 width="stretch",
                 hide_index=True)

    # ============================================================
    # SECTION C — FUEL-WISE GROSS PROFIT CALCULATION
    # ============================================================

    st.markdown("###### Fuel-wise Gross Profit Analysis")

    # ------------------------------------------------------------
    # 1. Identify required columns
    # ------------------------------------------------------------

    fs_fuel_col = find_column(fuel_sales_data, ["Fuel Type"])

    fs_qty_col = find_column(fuel_sales_data, ["Quantity Sold"])

    fs_amount_col = find_column(fuel_sales_data, ["Sales Amount (₹)"])

    fs_rate_col = find_column(fuel_sales_data, ["Average Selling Rate (₹)"])

    fp_fuel_col = find_column(purchase_data, ["Fuel Type"])

    fp_qty_col = find_column(purchase_data, ["Quantity (L/Kg)"])

    fp_amount_col = find_column(purchase_data, ["Total Purchase Amount (₹)"])

    fp_rate_col = find_column(purchase_data, ["Average Purchase Rate (₹)"])

    # ------------------------------------------------------------
    # 2. Convert numeric columns safely
    # ------------------------------------------------------------

    for col in [fs_qty_col, fs_amount_col, fs_rate_col]:
        fuel_sales_data[col] = pd.to_numeric(fuel_sales_data[col],
                                             errors="coerce").fillna(0)

    for col in [fp_qty_col, fp_amount_col, fp_rate_col]:
        purchase_data[col] = pd.to_numeric(purchase_data[col],
                                           errors="coerce").fillna(0)

    # ------------------------------------------------------------
    # 3. Normalize fuel names
    # ------------------------------------------------------------

    fuel_sales_data["_fuel_key"] = (
        fuel_sales_data[fs_fuel_col].astype(str).str.strip().str.lower())

    purchase_data["_fuel_key"] = (
        purchase_data[fp_fuel_col].astype(str).str.strip().str.lower())

    # ------------------------------------------------------------
    # 4. Calculate fuel-wise sales, purchase cost and profit
    # ------------------------------------------------------------

    fuel_profit_rows = []

    fuel_types = ["Petrol", "Diesel", "CNG"]

    for fuel in fuel_types:

        fuel_key = fuel.lower()

        # Sales data for current fuel
        sales_row = fuel_sales_data[fuel_sales_data["_fuel_key"] == fuel_key]

        # Purchase data for current fuel
        purchase_row = purchase_data[purchase_data["_fuel_key"] == fuel_key]

        # Total quantity sold
        sold_qty = sales_row[fs_qty_col].sum()

        # Total sales amount
        sale_amount = sales_row[fs_amount_col].sum()

        # Average selling rate
        selling_rate = (sale_amount / sold_qty if sold_qty > 0 else 0)

        # Total purchased quantity and amount
        purchased_qty = purchase_row[fp_qty_col].sum()
        purchase_amount = purchase_row[fp_amount_col].sum()

        # Weighted average purchase rate
        purchase_rate = (purchase_amount /
                         purchased_qty if purchased_qty > 0 else 0)

        # Cost of goods sold based on quantity sold
        fuel_cogs = sold_qty * purchase_rate

        # Gross profit
        gross_profit = sale_amount - fuel_cogs

        # Gross profit percentage
        gross_profit_percent = ((gross_profit / sale_amount) *
                                100 if sale_amount > 0 else 0)

        fuel_profit_rows.append({
            "Fuel Type": fuel,
            "Quantity Sold": sold_qty,
            "Sales Amount (₹)": sale_amount,
            "Average Selling Rate (₹)": selling_rate,
            "Average Purchase Rate (₹)": purchase_rate,
            "Cost of Goods Sold (₹)": fuel_cogs,
            "Gross Profit (₹)": gross_profit,
            "Gross Profit (%)": gross_profit_percent
        })

    # ------------------------------------------------------------
    # 5. Create gross profit DataFrame
    # ------------------------------------------------------------

    fuel_profit_df = pd.DataFrame(fuel_profit_rows)

    # ------------------------------------------------------------
    # 6. Calculate total gross profit
    # ------------------------------------------------------------

    total_sold_qty = fuel_profit_df["Quantity Sold"].sum()

    total_sales = fuel_profit_df["Sales Amount (₹)"].sum()

    total_cogs = fuel_profit_df["Cost of Goods Sold (₹)"].sum()

    total_gross_profit = total_sales - total_cogs

    total_gross_profit_percent = ((total_gross_profit / total_sales) *
                                  100 if total_sales > 0 else 0)

    # ------------------------------------------------------------
    # 7. Display overall gross profit KPIs
    # ------------------------------------------------------------

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Fuel Sales", f"₹{total_sales:,.2f}")

    c2.metric("Total Fuel Cost", f"₹{total_cogs:,.2f}")

    c3.metric("Total Gross Profit",
              f"₹{total_gross_profit:,.2f}",
              delta=f"{total_gross_profit_percent:.2f}%")

    # ------------------------------------------------------------
    # 8. Display fuel-wise profit table
    # ------------------------------------------------------------

    display_profit_df = fuel_profit_df.copy()

    money_columns = [
        "Sales Amount (₹)", "Average Selling Rate (₹)",
        "Average Purchase Rate (₹)", "Cost of Goods Sold (₹)",
        "Gross Profit (₹)"
    ]

    format_dict = {
        col: "₹{:,.2f}"
        for col in money_columns if col in display_profit_df.columns
    }

    if "Quantity Sold" in display_profit_df.columns:
        format_dict["Quantity Sold"] = "{:,.2f}"

    if "Gross Profit (%)" in display_profit_df.columns:
        format_dict["Gross Profit (%)"] = "{:.2f}%"

    styled_profit_df = (display_profit_df.style.format(
        format_dict, na_rep="-").set_properties(
            **{
                "background-color": "#F1F5F9",
                "color": "#1E293B",
                "border-color": "#CBD5E1",
                "padding": "8px",
                "text-align": "right"
            }).set_table_styles([{
                "selector": "th",
                "props": [("background-color", "#1E293B"),
                          ("color", "#FFFFFF"), ("font-weight", "600"),
                          ("text-align", "center"), ("padding", "10px"),
                          ("border-color", "#334155")]
            }, {
                "selector": "td",
                "props": [("border-bottom", "1px solid #CBD5E1")]
            }]))

    st.dataframe(styled_profit_df, width="stretch", hide_index=True)

    # ------------------------------------------------------------
    # 9. Show calculation details for debugging
    # ------------------------------------------------------------

    with st.expander("View gross profit calculation details"):

        st.write("Fuel sales data:")
        st.write("Fuel sales data:")

        fuel_sales_display = fuel_sales_data.drop(columns=["_fuel_key"],
                                                  errors="ignore")

        st.dataframe(style_dataframe(fuel_sales_display),
                     width="stretch",
                     hide_index=True)

        st.write("Fuel purchase data:")

        purchase_display = purchase_data.drop(columns=["_fuel_key"],
                                              errors="ignore")

        st.dataframe(style_dataframe(purchase_display),
                     width="stretch",
                     hide_index=True)

        st.write("Purchase rates used:")

        purchase_rates_display = fuel_profit_df[[
            "Fuel Type", "Quantity Sold", "Average Purchase Rate (₹)",
            "Cost of Goods Sold (₹)", "Gross Profit (₹)"
        ]].copy()

        purchase_rates_styled = (
            style_dataframe(purchase_rates_display).format(
                {
                    "Quantity Sold": "{:,.2f}",
                    "Average Purchase Rate (₹)": "₹{:,.2f}",
                    "Cost of Goods Sold (₹)": "₹{:,.2f}",
                    "Gross Profit (₹)": "₹{:,.2f}"
                },
                na_rep="-"))

        st.dataframe(purchase_rates_styled, width="stretch", hide_index=True)

    # ==================================================
    # D. COLLECTION SUMMARY
    # ==================================================

    st.markdown('<div class="mis-section">C. Collection Summary</div>',
                unsafe_allow_html=True)

    # Collection values come from the ORIGINAL day-wise sales CSV.
    collection_columns = {
        "Cash Collection": "Cash (₹)",
        "UPI Collection": "UPI (₹)",
        "Card Collection": "Card (₹)",
        "Mobi / IOCL Collection": "Mobi / IOCL (₹)",
        "Total Collection": "Total Collection (₹)",
        "Collection Difference": "Difference (₹)"
    }

    collection_rows = []

    for label, column in collection_columns.items():

        if column in original_sales.columns:
            amount = pd.to_numeric(original_sales[column],
                                   errors="coerce").fillna(0).sum()

            collection_rows.append({
                "Particulars": label,
                "Amount (₹)": amount
            })

    if collection_rows:

        collection_df = pd.DataFrame(collection_rows)

        styled_collection_df = (collection_df.style.format(
            {
                "Amount (₹)": "₹{:,.2f}"
            }, na_rep="-").set_properties(
                **{
                    "background-color": "#F1F5F9",
                    "color": "#1E293B",
                    "border-color": "#CBD5E1",
                    "padding": "8px"
                }).set_table_styles([{
                    "selector": "th",
                    "props": [("background-color", "#1E293B"),
                              ("color", "#FFFFFF"), ("font-weight", "600"),
                              ("text-align", "center"), ("padding", "10px"),
                              ("border-color", "#334155")]
                }, {
                    "selector": "td",
                    "props": [("border-bottom", "1px solid #CBD5E1")]
                }]))

        st.dataframe(styled_collection_df, width="stretch", hide_index=True)

    else:
        st.info("Collection information is not available.")

    # ==================================================
    # E. EXPENSE ANALYSIS
    # ==================================================

    st.markdown('<div class="mis-section">D. Expenses (Category-wise)</div>',
                unsafe_allow_html=True)

    category_col = find_column(expense_data, ["Expense Category", "Category"])

    if category_col and expense_amount_col:

        expense_display = expense_data[[category_col,
                                        expense_amount_col]].copy()

        expense_display.columns = ["Expense Category", "Amount (₹)"]

        expense_display["Amount (₹)"] = pd.to_numeric(
            expense_display["Amount (₹)"], errors="coerce").fillna(0)

        # Remove existing TOTAL rows to avoid double counting.
        expense_display = expense_display[
            ~expense_display["Expense Category"].astype(str).str.
            contains("TOTAL", case=False, na=False)]

        expense_total = expense_display["Amount (₹)"].sum()

        expense_display = pd.concat([
            expense_display,
            pd.DataFrame([{
                "Expense Category": "TOTAL EXPENSES",
                "Amount (₹)": expense_total
            }])
        ],
                                    ignore_index=True)

        # Apply consistent styling and highlight total row.
        styled_expense_df = (
            expense_display.style.format(
                {
                    "Amount (₹)": "₹{:,.2f}"
                }, na_rep="-").set_properties(
                    **{
                        "background-color": "#F1F5F9",
                        "color": "#1E293B",
                        "border-color": "#CBD5E1",
                        "padding": "8px"
                    }).set_table_styles([{
                        "selector": "th",
                        "props": [("background-color", "#1E293B"),
                                  ("color", "#FFFFFF"), ("font-weight", "600"),
                                  ("text-align", "center"),
                                  ("padding", "10px"),
                                  ("border-color", "#334155")]
                    },
                                         {
                                             "selector": "td",
                                             "props": [("border-bottom",
                                                        "1px solid #CBD5E1")]
                                         }]).
            apply(lambda row: [
                "background-color: #DBEAFE; color: #1E3A8A; font-weight: 700;"
            ] * len(row) if row["Expense Category"] == "TOTAL EXPENSES" else
                  [""] * len(row),
                  axis=1))

        st.dataframe(styled_expense_df, width="stretch", hide_index=True)

    else:
        st.warning("Expense analysis CSV must contain Expense Category "
                   "and Amount (₹) columns.")

    # ==================================================
    # F. FINAL PROFIT CALCULATION
    # ==================================================

    st.markdown('<div class="mis-section">E. Final Profit Calculation</div>',
                unsafe_allow_html=True)

    profit_summary_df = pd.DataFrame({
        "Particulars": [
            "Total Sales Revenue", "Gross Profit (Sale - Cost of Sales)",
            "(-) Total Expenses", "Net Profit / Loss"
        ],
        "Amount (₹)": [total_sales, gross_profit, total_expenses, net_profit]
    })

    styled_profit_summary = (profit_summary_df.style.format(
        {
            "Amount (₹)": "₹{:,.2f}"
        }, na_rep="-").set_properties(
            **{
                "background-color": "#F1F5F9",
                "color": "#1E293B",
                "border-color": "#CBD5E1",
                "padding": "10px"
            }).set_table_styles([{
                "selector": "th",
                "props": [("background-color", "#1E293B"),
                          ("color", "#FFFFFF"), ("font-weight", "600"),
                          ("text-align", "center"), ("padding", "10px"),
                          ("border-color", "#334155")]
            }, {
                "selector": "td",
                "props": [("border-bottom", "1px solid #CBD5E1")]
            }]).apply(
                lambda row: [("background-color: #DBEAFE; "
                              "color: #1E3A8A; font-weight: 700;")] * len(row)
                if row["Particulars"] == "Net Profit / Loss" else [""] * len(
                    row),
                axis=1))

    st.dataframe(styled_profit_summary, width="stretch", hide_index=True)

    if net_profit >= 0:
        st.success(f"Net Operating Profit: {fmt_money(net_profit)}")
    else:
        st.error(f"Net Operating Loss: {fmt_money(abs(net_profit))}")
    # ==================================================
    # G. DOWNLOAD MIS REPORT
    # ==================================================

    def generate_mis_pdf():

        buffer = io.BytesIO()

        doc = SimpleDocTemplate(buffer,
                                pagesize=landscape(A4),
                                rightMargin=12 * mm,
                                leftMargin=12 * mm,
                                topMargin=15 * mm,
                                bottomMargin=15 * mm)

        styles = getSampleStyleSheet()

        # --------------------------------------------------
        # PDF STYLES
        # --------------------------------------------------

        title_style = ParagraphStyle("MISMainTitle",
                                     parent=styles["Title"],
                                     fontName=PDF_FONT_BOLD,
                                     fontSize=19,
                                     leading=23,
                                     textColor=colors.HexColor("#163A5F"),
                                     alignment=TA_CENTER,
                                     spaceAfter=5)

        subtitle_style = ParagraphStyle("MISSubtitle",
                                        parent=styles["Normal"],
                                        fontName=PDF_FONT_REGULAR,
                                        fontSize=10,
                                        leading=14,
                                        textColor=colors.HexColor("#555555"),
                                        alignment=TA_CENTER,
                                        spaceAfter=4)

        section_style = ParagraphStyle("MISSection",
                                       parent=styles["Heading2"],
                                       fontName=PDF_FONT_BOLD,
                                       fontSize=12,
                                       leading=15,
                                       textColor=colors.HexColor("#163A5F"),
                                       spaceBefore=10,
                                       spaceAfter=7)

        note_style = ParagraphStyle("MISNote",
                                    parent=styles["Normal"],
                                    fontName=PDF_FONT_REGULAR,
                                    fontSize=8,
                                    leading=11,
                                    textColor=colors.HexColor("#555555"))

        cell_style = ParagraphStyle("MISCell",
                                    parent=styles["Normal"],
                                    fontName=PDF_FONT_REGULAR,
                                    fontSize=7,
                                    leading=9,
                                    alignment=TA_LEFT)

        header_cell_style = ParagraphStyle("MISHeaderCell",
                                           parent=cell_style,
                                           textColor=colors.white,
                                           fontName=PDF_FONT_BOLD,
                                           alignment=TA_CENTER)

        # Style for total/summary rows — bold black text on light background
        total_cell_style = ParagraphStyle("MISTotalCell",
                                          parent=cell_style,
                                          textColor=colors.black,
                                          fontName=PDF_FONT_BOLD,
                                          alignment=TA_LEFT)

        elements = []

        navy = colors.HexColor("#163A5F")
        light_blue = colors.HexColor("#EAF1F8")
        border_color = colors.HexColor("#D5DDE5")

        # --------------------------------------------------
        # HELPER FUNCTIONS
        # --------------------------------------------------

        def money(value):
            return f"₹{to_num(value):,.2f}"

        def quantity(value):
            return f"{to_num(value):,.2f}"

        def make_pdf_table(data,
                           col_widths=None,
                           font_size=7,
                           total_last_row=False):
            """Create a consistently formatted PDF table."""

            formatted_data = []

            for row_index, row in enumerate(data):

                formatted_row = []

                for value in row:

                    if row_index == 0:
                        formatted_row.append(
                            Paragraph(str(value), header_cell_style))
                    else:
                        formatted_row.append(Paragraph(str(value), cell_style))

                formatted_data.append(formatted_row)

            table = Table(formatted_data,
                          colWidths=col_widths,
                          repeatRows=1,
                          hAlign="LEFT")

            table_style = [("BACKGROUND", (0, 0), (-1, 0), navy),
                           ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("FONTNAME", (0, 0), (-1, 0), PDF_FONT_BOLD),
                           ("FONTSIZE", (0, 0), (-1, -1), font_size),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                           ("GRID", (0, 0), (-1, -1), 0.4, border_color),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                            [colors.white,
                             colors.HexColor("#F3F6F9")]),
                           ("TOPPADDING", (0, 0), (-1, -1), 6),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                           ("LEFTPADDING", (0, 0), (-1, -1), 5),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 5)]

            if total_last_row and len(data) > 1:
                table_style.extend([
                    ("BACKGROUND", (0, -1), (-1, -1), light_blue),
                    ("FONTNAME", (0, -1), (-1, -1), PDF_FONT_BOLD)
                ])

            table.setStyle(TableStyle(table_style))

            return table

        def add_section(title):
            elements.append(Paragraph(title, section_style))

        def add_spacer():
            elements.append(Spacer(1, 4 * mm))

        # --------------------------------------------------
        # REPORT PERIOD
        # --------------------------------------------------

        report_dates = pd.to_datetime(
            original_sales["Date"], errors="coerce").dropna(
            ) if "Date" in original_sales.columns else pd.Series(
                dtype="datetime64[ns]")

        if not report_dates.empty:
            period_text = (f"{report_dates.min().strftime('%d %b %Y')} "
                           f"to {report_dates.max().strftime('%d %b %Y')}")
        else:
            period_text = "Period not available"

        # --------------------------------------------------
        # REPORT HEADER
        # --------------------------------------------------

        elements.append(
            Paragraph("JAI MAA BHAGWATI FILLING STATION", title_style))

        elements.append(
            Paragraph("MONTHLY MANAGEMENT INFORMATION SYSTEM (MIS) REPORT",
                      subtitle_style))

        elements.append(
            Paragraph(f"Reporting Period: <b>{period_text}</b>",
                      subtitle_style))

        elements.append(Spacer(1, 7 * mm))

        # --------------------------------------------------
        # FINANCIAL KPI SUMMARY
        # --------------------------------------------------

        # Use the fuel-wise calculation for gross profit.
        pdf_sales = total_sales
        pdf_gross_profit = total_gross_profit
        pdf_expenses = total_expenses

        # Calculate net profit consistently.
        pdf_net_profit = pdf_gross_profit - pdf_expenses

        summary_data = [[
            "TOTAL SALES REVENUE", "GROSS PROFIT", "TOTAL EXPENSES",
            "NET PROFIT / LOSS"
        ],
                        [
                            money(pdf_sales),
                            money(pdf_gross_profit),
                            money(pdf_expenses),
                            money(pdf_net_profit)
                        ]]

        summary_table = Table(summary_data,
                              colWidths=[66 * mm, 66 * mm, 66 * mm, 66 * mm])

        summary_table.setStyle(
            TableStyle([("BACKGROUND", (0, 0), (-1, 0), navy),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("BACKGROUND", (0, 1), (-1, 1), light_blue),
                        ("FONTNAME", (0, 0), (-1, 0), PDF_FONT_BOLD),
                        ("FONTNAME", (0, 1), (-1, 1), PDF_FONT_BOLD),
                        ("FONTSIZE", (0, 0), (-1, 0), 8),
                        ("FONTSIZE", (0, 1), (-1, 1), 11),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.white),
                        ("TOPPADDING", (0, 0), (-1, -1), 10),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))

        elements.append(summary_table)
        add_spacer()

        # ==================================================
        # A. FUEL RATES & MARGIN
        # ==================================================

        add_section("A. FUEL RATES & MARGIN")

        rate_table_data = [[
            "Fuel Type", "Cost Price (₹)", "Sale Price (₹)", "Margin (₹)"
        ]]

        for _, row in fuel_rates_df.iterrows():

            rate_table_data.append([
                row["Fuel"],
                money(row["Cost Price (₹)"]),
                money(row["Sale Price (₹)"]),
                money(row["Margin (₹)"])
            ])

        elements.append(
            make_pdf_table(rate_table_data,
                           col_widths=[65 * mm, 65 * mm, 65 * mm, 65 * mm]))

        elements.append(Spacer(1, 3 * mm))

        elements.append(
            Paragraph(
                "<b>Sale Price Change History:</b> "
                "Not available in the supplied CSV datasets.", note_style))

        # ==================================================
        # B. FUEL-WISE SALES & PURCHASE SUMMARY
        # ==================================================

        add_section("B. FUEL-WISE SALES & PURCHASE SUMMARY")

        pdf_fuel_summary = []

        for fuel in ["Petrol", "Diesel", "CNG"]:

            sales_row = fuel_profit_df[fuel_profit_df["Fuel Type"].astype(
                str).str.lower() == fuel.lower()]

            purchase_row = purchase_data[purchase_data["_fuel_key"] ==
                                         fuel.lower()]

            purchased_qty = (purchase_row[fp_qty_col].sum()
                             if not purchase_row.empty else 0)

            purchase_amount = (purchase_row[fp_amount_col].sum()
                               if not purchase_row.empty else 0)

            sold_qty = (sales_row["Quantity Sold"].sum()
                        if not sales_row.empty else 0)

            sale_amount = (sales_row["Sales Amount (₹)"].sum()
                           if not sales_row.empty else 0)

            fuel_gp = (sales_row["Gross Profit (₹)"].sum()
                       if not sales_row.empty else 0)

            pdf_fuel_summary.append([
                fuel,
                quantity(purchased_qty),
                quantity(sold_qty),
                money(purchase_amount),
                money(sale_amount),
                money(fuel_gp)
            ])

        total_purchase_qty = sum(to_num(row[1]) for row in pdf_fuel_summary)

        total_purchase_amount = purchase_data[fp_amount_col].sum()

        pdf_fuel_summary.append([
            "TOTAL",
            quantity(total_purchase_qty),
            quantity(total_sold_qty),
            money(total_purchase_amount),
            money(total_sales),
            money(total_gross_profit)
        ])

        fuel_summary_table = [[
            "Fuel Type", "Purchase Qty", "Sold Qty", "Purchase Amount",
            "Sales Amount", "Gross Profit"
        ]] + pdf_fuel_summary

        elements.append(
            make_pdf_table(fuel_summary_table,
                           col_widths=[
                               31 * mm, 38 * mm, 38 * mm, 47 * mm, 47 * mm,
                               47 * mm
                           ],
                           total_last_row=True))

        elements.append(Spacer(1, 3 * mm))

        elements.append(
            Paragraph(
                "<b>Note:</b> Gross profit is estimated using the "
                "weighted average purchase rate multiplied by the "
                "quantity sold. Actual inventory-based cost may differ "
                "depending on opening and closing stock.", note_style))

        # ==================================================
        # C. COLLECTION SUMMARY
        # ==================================================

        add_section("C. COLLECTION SUMMARY")

        collection_fields = [("Cash Collection", "Cash (₹)"),
                             ("UPI Collection", "UPI (₹)"),
                             ("Card Collection", "Card (₹)"),
                             ("Mobi / IOCL Collection", "Mobi / IOCL (₹)"),
                             ("Total Collection", "Total Collection (₹)"),
                             ("Collection Difference", "Difference (₹)")]

        collection_table_data = [["Collection Particulars", "Amount (₹)"]]

        for label, column in collection_fields:

            if column in original_sales.columns:

                amount = pd.to_numeric(
                    original_sales[column].astype(str).str.replace(
                        ",", "", regex=False).str.replace("₹", "",
                                                          regex=False),
                    errors="coerce").fillna(0).sum()

                collection_table_data.append([label, money(amount)])

        if len(collection_table_data) > 1:

            elements.append(
                make_pdf_table(collection_table_data,
                               col_widths=[130 * mm, 90 * mm]))

        else:

            elements.append(
                Paragraph("Collection information is not available.",
                          note_style))

        # ============================================================
        # D. EXPENSE SUMMARY & EMPLOYEE SALARY DEDUCTIONS
        # ============================================================

        elements.append(Paragraph("D. EXPENSE SUMMARY", section_style))
        elements.append(Spacer(1, 6))

        # ------------------------------------------------------------
        # 1. EXPENSE CATEGORY SUMMARY
        # ------------------------------------------------------------

        pdf_expense_details = expense_data.copy()

        category_col_pdf = find_column(
            pdf_expense_details,
            ["Expense Category", "Category", "Expense Type"])

        amount_col_pdf = find_column(
            pdf_expense_details, ["Amount (₹)", "Amount", "Expense Amount"])

        expense_table_data = [[
            Paragraph("Expense Category", header_cell_style),
            Paragraph("Amount (₹)", header_cell_style)
        ]]

        if category_col_pdf and amount_col_pdf and not pdf_expense_details.empty:

            pdf_expense_details[amount_col_pdf] = (
                pdf_expense_details[amount_col_pdf].apply(to_num))

            pdf_expense_details = pdf_expense_details[
                pdf_expense_details[amount_col_pdf] > 0]

            category_summary = (pdf_expense_details.groupby(
                category_col_pdf,
                dropna=False)[amount_col_pdf].sum().reset_index().sort_values(
                    amount_col_pdf, ascending=False))

            for _, row in category_summary.iterrows():
                category_name = str(row[category_col_pdf])

                expense_table_data.append([
                    Paragraph(category_name, cell_style),
                    Paragraph(money(row[amount_col_pdf]), cell_style)
                ])

            expense_table_data.append([
                Paragraph("<b>TOTAL EXPENSES</b>", total_cell_style),
                Paragraph(f"<b>{money(pdf_expenses)}</b>", total_cell_style)
            ])

        else:
            expense_table_data.append([
                Paragraph("No expense records found", cell_style),
                Paragraph(money(pdf_expenses), cell_style)
            ])

        expense_table = Table(expense_table_data,
                              colWidths=[350, 180],
                              repeatRows=1)

        expense_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163A5F")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E8EEF5")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))

        elements.append(expense_table)
        elements.append(Spacer(1, 14))

        # ------------------------------------------------------------
        # 2. EMPLOYEE SALARY DEDUCTIONS
        # ------------------------------------------------------------

        elements.append(Paragraph("Employee Salary Deductions", section_style))
        elements.append(Spacer(1, 6))

        salary_deduction_data = [[
            Paragraph("Employee", header_cell_style),
            Paragraph("Deduction Amount (₹)", header_cell_style)
        ]]

        # Use original expense records for employee-wise deductions.
        pdf_salary_data = expenses_df.copy()

        employee_col_pdf = find_column(
            pdf_salary_data, ["Employee", "Employee Name", "Staff Name"])

        salary_flag_col_pdf = find_column(
            pdf_salary_data,
            ["Salary Deduction?", "Salary Deduction", "Is Salary Deduction"])

        salary_amount_col_pdf = find_column(
            pdf_salary_data, ["Amount (₹)", "Amount", "Expense Amount"])

        if (employee_col_pdf and salary_flag_col_pdf and salary_amount_col_pdf
                and not pdf_salary_data.empty):

            # Normalize salary deduction flag.
            salary_flag = (pdf_salary_data[salary_flag_col_pdf].astype(
                str).str.strip().str.lower())

            pdf_salary_data = pdf_salary_data[salary_flag.isin(
                ["yes", "true", "1", "y"])].copy()

            pdf_salary_data[salary_amount_col_pdf] = (
                pdf_salary_data[salary_amount_col_pdf].apply(to_num))

            pdf_salary_data = pdf_salary_data[
                pdf_salary_data[salary_amount_col_pdf] > 0]

            employee_summary = (pdf_salary_data.groupby(
                employee_col_pdf, dropna=False)[salary_amount_col_pdf].sum(
                ).reset_index().sort_values(salary_amount_col_pdf,
                                            ascending=False))

            total_employee_deductions = 0

            for _, row in employee_summary.iterrows():

                employee_name = str(row[employee_col_pdf])
                deduction_amount = to_num(row[salary_amount_col_pdf])

                total_employee_deductions += deduction_amount

                salary_deduction_data.append([
                    Paragraph(employee_name, cell_style),
                    Paragraph(money(deduction_amount), cell_style)
                ])

            salary_deduction_data.append([
                Paragraph("<b>TOTAL EMPLOYEE DEDUCTIONS</b>",
                          total_cell_style),
                Paragraph(f"<b>{money(total_employee_deductions)}</b>",
                          total_cell_style)
            ])

        else:
            salary_deduction_data.append([
                Paragraph("No employee deductions found", cell_style),
                Paragraph(money(0), cell_style)
            ])

        salary_table = Table(salary_deduction_data,
                             colWidths=[350, 180],
                             repeatRows=1)

        salary_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163A5F")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E8EEF5")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))

        elements.append(salary_table)
        elements.append(Spacer(1, 6))

        elements.append(
            Paragraph(
                "Note: Employee deductions are displayed separately for reference. "
                "They are not added again to total expenses.", note_style))

        elements.append(Spacer(1, 12))

        # ==================================================
        # E. FINAL PROFIT CALCULATION
        # ==================================================

        add_section("E. FINAL PROFIT CALCULATION")

        final_profit_data = [
            ["Particulars", "Amount (₹)"],
            ["Total Sales Revenue", money(pdf_sales)],
            [
                "Gross Profit (Sale - Estimated Cost of Sales)",
                money(pdf_gross_profit)
            ], ["(-) Total Expenses",
                money(pdf_expenses)],
            ["NET PROFIT / LOSS", money(pdf_net_profit)]
        ]

        elements.append(
            make_pdf_table(final_profit_data,
                           col_widths=[150 * mm, 70 * mm],
                           total_last_row=True))

        add_spacer()

        if pdf_net_profit >= 0:
            result_text = (f"NET OPERATING PROFIT: {money(pdf_net_profit)}")
        else:
            result_text = (f"NET OPERATING LOSS: {money(abs(pdf_net_profit))}")

        elements.append(
            Paragraph(
                result_text,
                ParagraphStyle(
                    "FinalResult",
                    parent=styles["Normal"],
                    fontName=PDF_FONT_BOLD,
                    fontSize=12,
                    leading=16,
                    textColor=(colors.HexColor("#15803D") if pdf_net_profit
                               >= 0 else colors.HexColor("#DC2626")),
                    alignment=TA_CENTER,
                    spaceBefore=5,
                    spaceAfter=8)))

        # --------------------------------------------------
        # FOOTER
        # --------------------------------------------------

        elements.append(Spacer(1, 5 * mm))

        elements.append(
            Paragraph(
                "Generated by Petrol Pump Management System | "
                "Jai Maa Bhagwati Filling Station", subtitle_style))

        doc.build(elements)

        buffer.seek(0)

        return buffer.getvalue()

    # --------------------------------------------------
    # GENERATE AND DOWNLOAD PDF
    # --------------------------------------------------

    pdf_data = generate_mis_pdf()

    st.download_button(label="📄 Download Monthly MIS Report (PDF)",
                       data=pdf_data,
                       file_name="Jai_Maa_Bhagwati_Monthly_MIS_Report.pdf",
                       mime="application/pdf",
                       width="stretch")


# ============================================================
# FORECAST PAGE
# ============================================================


@st.cache_data(show_spinner="Loading forecast from notebook artifacts...")
def _cached_forecast(_sales_df, _expenses_df, _purchase_df):
    from petrol_pump.forecasting.forecasting import run_forecast
    return run_forecast(_sales_df, _expenses_df, _purchase_df)


def render_forecast():
    st.markdown(
        '<h1 style="margin-bottom:0.2rem;">🔮 Next 31 days Financial Forecast</h1>'
        '<p style="color:#64748b;margin-top:0;">'
        'Selected Ensemble (validated with expanding-window WF) &bull; '
        'Forecast Horizon: <b>17 Nov 2026 – 28 Feb 2027</b></p>',
        unsafe_allow_html=True,
    )

    try:
        res = _cached_forecast(sales_df, expenses_df, purchase_df)
    except Exception as exc:
        st.error(f"Could not load forecast artifacts: {exc}")
        st.info(
            "Run `c.ipynb` end-to-end (forecast notebook → comparison notebook) first, "
            "then restart this dashboard.")
        return

    # ── Provenance caption (after res is guaranteed) ───────────────────
    st.caption(f"Source: `{res.get('source_run', 'unknown')}` · "
               f"Variant: `Ensemble_{res.get('source_variant', 'A')}` · "
               f"Artifacts: `{res.get('artifacts_root', '—')}`")

    daily_df = res["daily_df"].copy()
    monthly_df = res["monthly_df"].copy()
    fuel_df = res["fuel_df"].copy()
    scenario_df = res["scenario_df"].copy()
    holdout_df = res["holdout_df"].copy()
    hist_df = res["hist_df"].copy()
    m = res["model_metrics"]
    fuel_shares = res.get("fuel_shares", {})
    scen_assumps = res.get("scenario_assumptions", {})

    base_row = scenario_df[scenario_df["Scenario"].str.contains(
        "Base")].iloc[0]
    opt_row = scenario_df[scenario_df["Scenario"].str.contains(
        "Optimistic")].iloc[0]

    # ── Top KPI cards ─────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Forecasted Revenue (Base)", f"₹{base_row['Revenue']:,.2f}",
              f"{m['forecast_days']} days")
    k2.metric("Ensemble Holdout WAPE", f"{m['ensemble_wape']:.2f}%",
              "14-day holdout")
    k3.metric("Base Net Profit", f"₹{base_row['Net Profit']:,.2f}",
              f"{base_row['Net Margin %']:.2f}% margin")
    k4.metric("Optimistic Net Profit", f"₹{opt_row['Net Profit']:,.2f}",
              f"{opt_row['Net Margin %']:.2f}% margin")

    # ── KPI caveat (net profit is illustrative, not a real P&L) ──────
    st.caption(
        "⚠️ Net profit KPIs are **illustrative scenarios** "
        "(COGS at 85% of revenue, expenses held flat at historical average), "
        "not forecasts of actual costs. See the P&L section below for full assumptions."
    )

    st.markdown("---")

    # ── Daily Forecast ────────────────────────────────────────────────
    st.subheader("📅 Daily Sales Forecast (17 Nov 2026 – 28 Feb 2027)")
    show_models = st.checkbox("Show individual model lines", value=False)

    hist_plot = hist_df[["Date", "Total Sale Amount (₹)"]].copy()
    hist_plot["Series"] = "Actual Daily Sales"
    hist_plot = hist_plot.rename(columns={"Total Sale Amount (₹)": "Amount"})

    ens_plot = daily_df[["Date", "WeightedEnsemble"]].copy()
    ens_plot["Series"] = "Weighted Ensemble"
    ens_plot = ens_plot.rename(columns={"WeightedEnsemble": "Amount"})

    line_frames = [
        hist_plot[["Date", "Amount", "Series"]],
        ens_plot[["Date", "Amount", "Series"]]
    ]
    if show_models:
        for col in ["Prophet", "SARIMA", "RandomForest", "Ridge", "LSTM"]:
            if col in daily_df.columns and daily_df[col].notna().any():
                tmp = daily_df[["Date",
                                col]].copy().rename(columns={col: "Amount"})
                tmp["Series"] = col
                line_frames.append(tmp)

    combined_line = pd.concat(line_frames, ignore_index=True)

    ci_band = (alt.Chart(daily_df).mark_area(opacity=0.15,
                                             color="#dc2626").encode(
                                                 x=alt.X("Date:T",
                                                         title="Date"),
                                                 y=alt.Y("Lower_80:Q",
                                                         title="Sales (₹)"),
                                                 y2="Upper_80:Q",
                                             ))

    lines_chart = (alt.Chart(combined_line).mark_line(strokeWidth=2).encode(
        x=alt.X("Date:T", title="Date"),
        y=alt.Y("Amount:Q", title="Sales Amount (₹)"),
        color=alt.Color("Series:N", title="Series"),
    ))

    hover_df = daily_df[["Date", "WeightedEnsemble", "Lower_80",
                         "Upper_80"]].copy()
    hover_df = pd.merge(
        hover_df,
        hist_df[[
            "Date", "Total Sale Amount (₹)"
        ]].rename(columns={"Total Sale Amount (₹)": "Actual Daily Sales"}),
        on="Date",
        how="outer",
    ).sort_values("Date")

    hover_tooltips = [
        alt.Tooltip("Date:T", format="%d %b %Y", title="Date"),
        alt.Tooltip("Actual Daily Sales:Q", format=",.2f", title="Actual"),
        alt.Tooltip("WeightedEnsemble:Q", format=",.2f", title="Ensemble"),
        alt.Tooltip("Lower_80:Q", format=",.2f", title="80% CI Lower"),
        alt.Tooltip("Upper_80:Q", format=",.2f", title="80% CI Upper"),
    ]

    nearest = alt.selection_point(nearest=True,
                                  on="pointerover",
                                  fields=["Date"],
                                  empty=False)
    hover_rule = (alt.Chart(hover_df).mark_rule(
        color="#94a3b8", strokeWidth=1).encode(
            x=alt.X("Date:T"),
            opacity=alt.condition(nearest, alt.value(0.6), alt.value(0)),
            tooltip=hover_tooltips,
        ).add_params(nearest))

    st.altair_chart(
        (ci_band + lines_chart +
         hover_rule).properties(height=380).interactive(),
        width="stretch",
    )

    with st.expander("View Daily Forecast Table & Download CSV"):
        daily_cols = [
            c for c in ["Prophet", "SARIMA", "RandomForest", "Ridge", "LSTM"]
            if c in daily_df.columns
        ]
        daily_cols += ["WeightedEnsemble", "Lower_80", "Upper_80"]
        daily_csv = daily_df[["Date"] + daily_cols].copy()
        daily_csv["Date"] = pd.to_datetime(
            daily_csv["Date"]).dt.strftime("%Y-%m-%d")
        for c in daily_cols:
            daily_csv[c] = daily_csv[c].round(2)

        daily_display = daily_csv.copy()
        for c in daily_cols:
            daily_display[c] = daily_display[c].map(lambda v: f"₹{v:,.2f}"
                                                    if pd.notna(v) else "—")

        st.dataframe(daily_display, width="stretch", hide_index=True)
        st.download_button(
            "📥 Download Daily Forecast (CSV)",
            data=daily_csv.to_csv(index=False).encode("utf-8"),
            file_name="forecast_daily.csv",
            mime="text/csv",
        )

    st.markdown("---")

    # ── Monthly & Fuel-wise ──────────────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📊 Monthly Revenue Forecast")
        monthly_chart = (alt.Chart(monthly_df).mark_bar(
            color="#f97316", cornerRadiusTopLeft=4,
            cornerRadiusTopRight=4).encode(
                x=alt.X("MonthLabel:N", sort=None, title="Month"),
                y=alt.Y("WeightedEnsemble:Q", title="Projected Revenue (₹)"),
                tooltip=[
                    alt.Tooltip("MonthLabel:N", title="Month"),
                    alt.Tooltip("Days:Q", title="Days"),
                    alt.Tooltip("WeightedEnsemble:Q",
                                format=",.2f",
                                title="Ensemble"),
                    alt.Tooltip("Lower_80:Q",
                                format=",.2f",
                                title="80% CI Lower"),
                    alt.Tooltip("Upper_80:Q",
                                format=",.2f",
                                title="80% CI Upper"),
                ],
            ).properties(height=320))
        st.altair_chart(monthly_chart, width="stretch")

    with col_right:
        st.subheader("⛽ Fuel-wise Revenue Forecast")
        fuel_melt = fuel_df.melt(
            id_vars=["Month"],
            value_vars=["Petrol Revenue", "Diesel Revenue", "CNG Revenue"],
            var_name="Fuel",
            value_name="Revenue",
        )
        fuel_melt["Fuel"] = fuel_melt["Fuel"].str.replace(" Revenue",
                                                          "",
                                                          regex=False)
        fuel_chart = (alt.Chart(fuel_melt).mark_bar().encode(
            x=alt.X("Month:N", sort=None, title="Month"),
            y=alt.Y("Revenue:Q", title="Projected Revenue (₹)"),
            color=alt.Color(
                "Fuel:N",
                scale=alt.Scale(
                    domain=["Petrol", "Diesel", "CNG"],
                    range=["#2563eb", "#ea580c", "#059669"],
                ),
            ),
            tooltip=[
                alt.Tooltip("Month:N"),
                alt.Tooltip("Fuel:N"),
                alt.Tooltip("Revenue:Q", format=",.2f", title="Revenue"),
            ],
        ).properties(height=320))
        st.altair_chart(fuel_chart, width="stretch")

        if fuel_shares:
            st.caption(
                "**Fuel split uses historical proportions:** "
                f"Petrol **{fuel_shares['petrol']:.1%}** · "
                f"Diesel **{fuel_shares['diesel']:.1%}** · "
                f"CNG **{fuel_shares['cng']:.1%}** "
                "(computed from full sales history). "
                "This is a proportional split of the **total** revenue forecast, "
                "**not** a fuel-specific model. For per-fuel accuracy, run "
                "separate forecasts per fuel series in the notebook.")
        else:
            st.caption(
                "Fuel split applies historical fuel-share proportions to total "
                "projected revenue. Not a per-fuel forecast.")

    st.markdown("---")

    # ── Scenario P&L ──────────────────────────────────────────────────
    st.subheader("💼 Next 31 days Profit & Loss Scenarios")
    scen_display = scenario_df.copy()
    for c in ["Revenue", "COGS", "Expenses", "Gross Profit", "Net Profit"]:
        scen_display[c] = scen_display[c].map(lambda v: f"₹{v:,.2f}")
    scen_display["Net Margin %"] = scen_display["Net Margin %"].map(
        lambda v: f"{v:.2f}%")
    st.dataframe(scen_display, width="stretch", hide_index=True)

    if scen_assumps:
        st.caption(
            f"**Scenario assumptions (illustrative — not a forecast of actual costs):**  \n"
            f"- **COGS** is estimated at **{scen_assumps['cogs_ratio']:.0%} of revenue** "
            f"({scen_assumps['cogs_source']}).  \n"
            f"- **Expenses** are fixed at the historical average "
            f"(₹{scen_assumps['avg_monthly_expense']:,.0f} / month × "
            f"{scen_assumps['months']} months) and do **not** scale with revenue.  \n"
            f"- **Revenue** for each scenario is the ensemble forecast × "
            f"{{0.90, 1.00, 1.10}}.  \n"
            f"- **Net profit = Gross profit − Expenses**, so scenarios differ only "
            f"in revenue level.  \n"
            f"For a true P&L, plug in actual COGS from the fuel purchase records and "
            f"scaled expenses.")
    else:
        st.caption(
            "Scenario values use a COGS ratio and a historical expense average. "
            "They are illustrative and not a forecast of actual costs.")

    st.markdown("---")

    # ── Model Evaluation ─────────────────────────────────────────────
    st.subheader("🎯 Model Evaluation & WAPE (14-Day Holdout)")
    eval_display = holdout_df[[
        "Model", "Weight", "WAPE", "MAPE", "MAE", "RMSE"
    ]].copy()
    eval_display["Weight"] = eval_display["Weight"].map(lambda v: f"{v:.3f}")
    eval_display["WAPE"] = eval_display["WAPE"].map(lambda v: f"{v:.2f}%")
    eval_display["MAPE"] = eval_display["MAPE"].map(lambda v: f"{v:.2f}%")
    eval_display["MAE"] = eval_display["MAE"].map(lambda v: f"₹{v:,.2f}")
    eval_display["RMSE"] = eval_display["RMSE"].map(lambda v: f"₹{v:,.2f}")
    st.dataframe(eval_display, width="stretch", hide_index=True)

    # ── Diebold-Mariano (if available) ───────────────────────────────
    dm_df = res.get("dm_results")
    if dm_df is not None and len(dm_df):
        st.markdown("---")
        st.subheader("🔬 Diebold-Mariano Test — Prophet vs Ensemble")
        p = m.get("dm_p_prophet_vs_ens")
        dm = m.get("dm_stat_prophet_vs_ens")
        if p is not None and pd.notna(p):
            c1, c2, c3 = st.columns(3)
            c1.metric("DM Statistic", f"{dm:+.3f}" if pd.notna(dm) else "NaN")
            c2.metric("p-value", f"{p:.4f}")
            verdict = "Significant (p<0.05)" if p < 0.05 else "Not significant (p≥0.05)"
            c3.metric("Verdict", verdict)
            if p >= 0.05:
                st.info(
                    "Prophet-alone and the ensemble have **equal forecast accuracy** "
                    f"on the walk-forward sample (DM stat {dm:+.3f}, p={p:.3f}). "
                    "Prophet-alone is the simpler equivalent — preferred for production."
                )
            else:
                st.success(
                    f"Ensemble is significantly more accurate than Prophet (p={p:.4f})."
                )
        else:
            st.caption(
                "DM test result not available in the saved comparison package."
            )


if "main_app_page" not in st.session_state:
    st.session_state.main_app_page = "Dashboard"

# Sidebar navigation styling

st.sidebar.markdown(
    '<div class="sidebar-heading">⛽ PETROL PUMP MANAGEMENT</div>',
    unsafe_allow_html=True)

# Navigation buttons
pages = [("🏠  Dashboard", "Dashboard"),
         ("📊  Day-wise Sales Report", "Day-wise Sales Report"),
         ("📈  MIS Report", "MIS Report"), ("🔮  Forecast", "Forecast")]

for button_label, page_name in pages:

    is_active = (st.session_state.main_app_page == page_name)

    if st.sidebar.button(button_label,
                         key=f"nav_{page_name}",
                         width="stretch",
                         type="primary" if is_active else "secondary"):
        st.session_state.main_app_page = page_name
        st.rerun()

selected_page = st.session_state.main_app_page

# ============================================================
# EXCEL DOWNLOAD
# ============================================================

from petrol_pump.config import EXCEL_REPORT_PATH

excel_path = str(EXCEL_REPORT_PATH)

if os.path.exists(excel_path):
    with open(excel_path, 'rb') as f:
        st.sidebar.download_button(
            label="📥 Download Excel Report",
            data=f,
            file_name="Petrol_Pump_Analytics_Report.xlsx",
            mime=
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch")
else:
    st.sidebar.warning(
        "Excel report not found. Please generate the report first.")

# ============================================================
# PAGE ROUTING
# ============================================================

if selected_page == "Day-wise Sales Report":
    render_daywise_sales_report(sales_df)
    st.stop()

elif selected_page == "MIS Report":
    render_mis_report()
    st.stop()

elif selected_page == "Forecast":
    render_forecast()
    st.stop()

# -------------------------------------------------------------
# Header Navigation Bar
# -------------------------------------------------------------
st.markdown("""
<div class="top-nav">
    <div class="f-container">
        <div class="brand-title-row">
            <span class="brand-title">Dashboard &mdash; 16 Nov 2026</span>
        </div>
        <span class="brand-subtitle">Petrol Pump Management System</span>
    </div>
</div>
""",
            unsafe_allow_html=True)

# -------------------------------------------------------------
# Filters Toolbar
# -------------------------------------------------------------
# We create an interactive filter section that matches the visual toolbar in the screenshot
st.markdown("<div class='filter-bar'>", unsafe_allow_html=True)

filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(
    [3.6, 1.4, 2.2, 1.0])

with filter_col1:
    range_mode = st.segmented_control(
        "Filters",
        options=[
            "Today", "Yesterday", "Last 7 Days", "This Month", "Custom Range",
            "All Data"
        ],
        default="All Data",
        label_visibility="visible") or "All Data"

with filter_col2:
    fuel_filter = st.selectbox(
        "FUEL", options=["All Fuel Types", "Petrol", "Diesel", "CNG"], index=0)

# Date constraints based on real data
min_data_date = sales_df["Date"].min().date()
max_data_date = sales_df["Date"].max().date()
today_date = datetime.date(2026, 11, 16)

with filter_col3:
    if range_mode == "Custom Range":
        d_range = st.date_input("DATE RANGE",
                                value=(min_data_date, max_data_date),
                                min_value=datetime.date(2026, 1, 1),
                                max_value=datetime.date(2026, 12, 31))
        if isinstance(d_range, tuple) and len(d_range) == 2:
            start_date, end_date = d_range
        else:
            start_date, end_date = min_data_date, max_data_date
    elif range_mode == "Today":
        start_date, end_date = today_date, today_date
        st.write(
            f"<div style='padding-top:1.8rem; font-size:0.8rem; color:#64748b;'>Selected: <b>{today_date.strftime('%d / %m / %Y')}</b> (No active live sales)</div>",
            unsafe_allow_html=True)
    elif range_mode == "Yesterday":
        start_date, end_date = today_date - datetime.timedelta(
            days=1), today_date - datetime.timedelta(days=1)
        st.write(
            f"<div style='padding-top:1.8rem; font-size:0.8rem; color:#64748b;'>Selected: <b>{start_date.strftime('%d / %m / %Y')}</b></div>",
            unsafe_allow_html=True)
    elif range_mode == "Last 7 Days":
        start_date = today_date - datetime.timedelta(days=7)
        end_date = today_date
        st.write(
            f"<div style='padding-top:1.8rem; font-size:0.8rem; color:#64748b;'>Week of: <b>{start_date.strftime('%d/%m/%Y')} &ndash; {end_date.strftime('%d/%m/%Y')}</b></div>",
            unsafe_allow_html=True)
    elif range_mode == "This Month":
        start_date = datetime.date(2026, 11, 1)
        end_date = today_date
        st.write(
            f"<div style='padding-top:1.8rem; font-size:0.8rem; color:#64748b;'>Month: <b>Nov 2026</b> ({start_date.strftime('%d/%m')} &ndash; {end_date.strftime('%d/%m')})</div>",
            unsafe_allow_html=True)
    else:  # "All Data"
        start_date, end_date = min_data_date, max_data_date
        st.write(
            f"<div style='padding-top:1.8rem; font-size:0.8rem; color:#0f172a;'>Full Dataset: <b>{min_data_date.strftime('%d/%m/%Y')} &ndash; {max_data_date.strftime('%d/%m/%Y')}</b></div>",
            unsafe_allow_html=True)

with filter_col4:
    st.write(
        f"<div style='padding-top:1.8rem; font-size:0.75rem; color:#64748b; text-align:right;'>📅 Today: <b>{today_date.strftime('%d %b %Y')}</b></div>",
        unsafe_allow_html=True)

st.markdown("</div>", unsafe_allow_html=True)

# -------------------------------------------------------------
# Data Filtering
# -------------------------------------------------------------
# Filter sales dataframe by selected date range
mask_sales = (sales_df["Date"].dt.date
              >= start_date) & (sales_df["Date"].dt.date <= end_date)
f_sales = sales_df.loc[mask_sales].copy()

# Filter expenses and purchases
mask_exp = (expenses_df["Date"].dt.date
            >= start_date) & (expenses_df["Date"].dt.date <= end_date)
f_expenses = expenses_df.loc[mask_exp].copy()

mask_purch = (purchase_df["Purchase Date"].dt.date >= start_date) & (
    purchase_df["Purchase Date"].dt.date <= end_date)
f_purchase = purchase_df.loc[mask_purch].copy()

# Base totals
tot_cng_sales = f_sales["CNG Sale (₹)"].sum() if not f_sales.empty else 0.0
tot_cng_qty = f_sales["CNG Qty (Kg)"].sum() if not f_sales.empty else 0.0
tot_petrol_sales = f_sales["Petrol Sale (₹)"].sum(
) if not f_sales.empty else 0.0
tot_petrol_qty = f_sales["Petrol Qty (Ltr)"].sum(
) if not f_sales.empty else 0.0
tot_diesel_sales = f_sales["Diesel Sale (₹)"].sum(
) if not f_sales.empty else 0.0
tot_diesel_qty = f_sales["Diesel Qty (Ltr)"].sum(
) if not f_sales.empty else 0.0
tx_count = len(f_sales)

tot_cash = f_sales["Cash (₹)"].sum() if not f_sales.empty else 0.0
tot_upi = f_sales["UPI (₹)"].sum() if not f_sales.empty else 0.0
tot_card = f_sales["Card (₹)"].sum() if not f_sales.empty else 0.0
tot_iocl = f_sales["Mobi / IOCL (₹)"].sum() if not f_sales.empty else 0.0
tot_diff = f_sales["Difference (₹)"].sum() if not f_sales.empty else 0.0

# Apply Fuel Type Filter
if fuel_filter == "Petrol":
    tot_sales_val = tot_petrol_sales
    r2_label = "PETROL SALES"
    r2_val = f"₹{tot_petrol_sales:,.2f}"
    r2_sub = f"{tot_petrol_qty:,.2f} L sold"
    r2_bg = "#eff6ff"
    r2_color = "#3b82f6"
elif fuel_filter == "Diesel":
    tot_sales_val = tot_diesel_sales
    r2_label = "DIESEL SALES"
    r2_val = f"₹{tot_diesel_sales:,.2f}"
    r2_sub = f"{tot_diesel_qty:,.2f} L sold"
    r2_bg = "#fff7ed"
    r2_color = "#f97316"
elif fuel_filter == "CNG":
    tot_sales_val = tot_cng_sales
    r2_label = "CNG SALES"
    r2_val = f"₹{tot_cng_sales:,.2f}"
    r2_sub = f"{tot_cng_qty:,.3f} kg sold"
    r2_bg = "#ecfeff"
    r2_color = "#06b6d4"
else:
    tot_sales_val = f_sales["Total Sale Amount (₹)"].sum(
    ) if not f_sales.empty else 0.0
    r2_label = "CNG SALES"
    r2_val = f"₹{tot_cng_sales:,.2f}"
    r2_sub = f"{tot_cng_qty:,.3f} kg sold"
    r2_bg = "#ecfeff"
    r2_color = "#06b6d4"

# Comparison subtext logic
if range_mode == "Today":
    sales_subtext = '<span class="sub-negative">- 100% vs yesterday</span>'
    cash_subtext = '<span class="sub-negative">- 100% vs yesterday</span>'
    upi_subtext = '<span class="sub-negative">- 100% vs yesterday</span>'
    card_subtext = '<span class="sub-neutral">0% of total</span>'
    iocl_subtext = '<span class="sub-neutral">Fleet Payments</span>'
else:
    tot_coll = tot_cash + tot_upi + tot_card + tot_iocl
    card_pct = (tot_card / tot_coll * 100) if tot_coll > 0 else 0
    iocl_pct = (tot_iocl / tot_coll * 100) if tot_coll > 0 else 0
    sales_subtext = f'<span class="sub-positive">₹{tot_sales_val:,.2f}</span>'
    cash_subtext = f'<span class="sub-neutral">{(tot_cash/tot_coll*100 if tot_coll>0 else 0):.1f}% of total</span>'
    upi_subtext = f'<span class="sub-neutral">{(tot_upi/tot_coll*100 if tot_coll>0 else 0):.1f}% of total</span>'
    card_subtext = f'<span class="sub-neutral">{card_pct:.1f}% of total</span>'
    iocl_subtext = f'<span class="sub-neutral">{iocl_pct:.1f}% of total</span>'

# Sparkline SVGs
sparkline_blue = '<svg width="50" height="20" viewBox="0 0 50 20"><path d="M0,15 Q12,2 25,12 T50,4" fill="none" stroke="#60a5fa" stroke-width="2"/></svg>'
sparkline_green = '<svg width="50" height="20" viewBox="0 0 50 20"><path d="M0,16 Q15,4 30,14 T50,5" fill="none" stroke="#34d399" stroke-width="2"/></svg>'
sparkline_purple = '<svg width="50" height="20" viewBox="0 0 50 20"><path d="M0,14 Q10,18 25,6 T50,8" fill="none" stroke="#a78bfa" stroke-width="2"/></svg>'
sparkline_indigo = '<svg width="50" height="20" viewBox="0 0 50 20"><path d="M0,12 Q15,16 30,8 T50,11" fill="none" stroke="#818cf8" stroke-width="2"/></svg>'
sparkline_amber = '<svg width="50" height="20" viewBox="0 0 50 20"><path d="M0,10 Q15,6 30,12 T50,7" fill="none" stroke="#fbbf24" stroke-width="2"/></svg>'
sparkline_cyan = '<svg width="50" height="20" viewBox="0 0 50 20"><path d="M0,13 Q12,5 28,15 T50,6" fill="none" stroke="#22d3ee" stroke-width="2"/></svg>'

r2_sparkline = sparkline_blue if fuel_filter == "Petrol" else (
    sparkline_amber if fuel_filter == "Diesel" else sparkline_cyan)

# -------------------------------------------------------------
# Row 1: KPI Metric Cards (5 columns)
# -------------------------------------------------------------
c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="card-top">
            <div class="card-icon-title">
                <div class="card-icon" style="background:#eff6ff; color:#3b82f6;">₹</div>
                <span class="card-label">TOTAL SALES</span>
            </div>
        </div>
        <div class="card-value">₹{tot_sales_val:,.2f}</div>
        <div class="card-subtext">{sales_subtext}</div>
    </div>
    """,
                unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="card-top">
            <div class="card-icon-title">
                <div class="card-icon" style="background:#ecfdf5; color:#10b981;">💵</div>
                <span class="card-label">CASH COLLECTED</span>
            </div>
        </div>
        <div class="card-value">₹{tot_cash:,.2f}</div>
        <div class="card-subtext">{cash_subtext}</div>
    </div>
    """,
                unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="card-top">
            <div class="card-icon-title">
                <div class="card-icon" style="background:#f5f3ff; color:#8b5cf6;">📱</div>
                <span class="card-label">UPI COLLECTION</span>
            </div>
        </div>
        <div class="card-value">₹{tot_upi:,.2f}</div>
        <div class="card-subtext">{upi_subtext}</div>
    </div>
    """,
                unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="card-top">
            <div class="card-icon-title">
                <div class="card-icon" style="background:#eef2ff; color:#6366f1;">💳</div>
                <span class="card-label">CARD COLLECTION</span>
            </div>
        </div>
        <div class="card-value">₹{tot_card:,.2f}</div>
        <div class="card-subtext">{card_subtext}</div>
    </div>
    """,
                unsafe_allow_html=True)

with c5:
    st.markdown(f"""
    <div class="metric-card">
        <div class="card-top">
            <div class="card-icon-title">
                <div class="card-icon" style="background:#fffbeb; color:#f59e0b;">⭐</div>
                <span class="card-label">IOCL COLLECTION</span>
            </div>
        </div>
        <div class="card-value">₹{tot_iocl:,.2f}</div>
        <div class="card-subtext">{iocl_subtext}</div>
    </div>
    """,
                unsafe_allow_html=True)

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

# -------------------------------------------------------------
# Row 2: Secondary KPI Cards (4 columns)
# -------------------------------------------------------------
r2_c1, r2_c2, r2_c3, r2_c4 = st.columns(4)

with r2_c1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="card-top">
            <div class="card-icon-title">
                <div class="card-icon" style="background:{r2_bg}; color:{r2_color};">⛽</div>
                <span class="card-label">{r2_label}</span>
            </div>
        </div>
        <div class="card-value">{r2_val}</div>
        <div class="card-subtext sub-neutral">{r2_sub}</div>
    </div>
    """,
                unsafe_allow_html=True)

with r2_c3:
    accounts_label = f"{tx_count} records" if tx_count > 0 else "0 accounts"
    st.markdown(f"""
    <div class="metric-card">
        <div class="card-top">
            <div class="card-icon-title">
                <div class="card-icon" style="background:#fff1f2; color:#f43f5e;">📋</div>
                <span class="card-label">TOTAL TRANSACTIONS</span>
            </div>
        </div>
        <div class="card-value">{tx_count}</div>
        <div class="card-subtext sub-neutral">{accounts_label}</div>
    </div>
    """,
                unsafe_allow_html=True)

with r2_c4:
    diff_sign = "+" if tot_diff >= 0 else "-"
    diff_class = "sub-positive" if tot_diff >= 0 else "sub-negative"
    st.markdown(f"""
    <div class="metric-card">
        <div class="card-top">
            <div class="card-icon-title">
                <div class="card-icon" style="background:#ecfdf5; color:#10b981;">📈</div>
                <span class="card-label">CASH SHORTAGE/EXCESS</span>
            </div>
        </div>
        <div class="card-value {diff_class}">{diff_sign}₹{abs(tot_diff):,.2f}</div>
        <div class="card-subtext {diff_class}">Net +/- ₹{tot_diff:,.2f}</div>
    </div>
    """,
                unsafe_allow_html=True)

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# -------------------------------------------------------------
# Row 3: Middle Section - Charts Row 1
# -------------------------------------------------------------
chart_col_left, chart_col_right = st.columns([6.2, 3.8])

with chart_col_left:
    st.markdown("""
    <div class="dashboard-box">
        <div class="box-header">
            <span class="box-title">SALES ANALYTICS</span>
        </div>
    """,
                unsafe_allow_html=True)

    if f_sales.empty:
        # Replicate baseline flat chart as shown in image when Today is empty
        zero_dates = pd.date_range("2026-11-16", periods=1, freq="D")
        empty_df = pd.DataFrame({"Date": zero_dates, "Sales": [0]})
        base_chart = alt.Chart(empty_df).mark_line(
            color="#cbd5e1", point=True).encode(
                x=alt.X("Date:T", title=""),
                y=alt.Y("Sales:Q",
                        title="Sales (₹)",
                        scale=alt.Scale(domain=[0, 100000]))).properties(
                            height=240).configure(**CHART_CONFIG)
        st.altair_chart(base_chart, width="stretch")
    else:
        # Interactive Sales Analytics Chart
        if fuel_filter == "Petrol":
            sales_melted = f_sales.melt(id_vars=["Date"],
                                        value_vars=["Petrol Sale (₹)"],
                                        var_name="Fuel",
                                        value_name="Revenue")
            sales_melted["Fuel"] = "Petrol"
            scale_domain = ["Petrol"]
            scale_range = ["#3b82f6"]
        elif fuel_filter == "Diesel":
            sales_melted = f_sales.melt(id_vars=["Date"],
                                        value_vars=["Diesel Sale (₹)"],
                                        var_name="Fuel",
                                        value_name="Revenue")
            sales_melted["Fuel"] = "Diesel"
            scale_domain = ["Diesel"]
            scale_range = ["#f97316"]
        elif fuel_filter == "CNG":
            sales_melted = f_sales.melt(id_vars=["Date"],
                                        value_vars=["CNG Sale (₹)"],
                                        var_name="Fuel",
                                        value_name="Revenue")
            sales_melted["Fuel"] = "CNG"
            scale_domain = ["CNG"]
            scale_range = ["#0d9488"]
        else:
            sales_melted = f_sales.melt(id_vars=["Date"],
                                        value_vars=[
                                            "Petrol Sale (₹)",
                                            "Diesel Sale (₹)", "CNG Sale (₹)"
                                        ],
                                        var_name="Fuel",
                                        value_name="Revenue")
            sales_melted["Fuel"] = sales_melted["Fuel"].str.replace(
                " Sale (₹)", "")
            scale_domain = ["Petrol", "Diesel", "CNG"]
            scale_range = ["#3b82f6", "#f97316", "#0d9488"]

        line_chart = alt.Chart(sales_melted).mark_line(point=True).encode(
            x=alt.X("Date:T", title="", axis=alt.Axis(format="%d %b")),
            y=alt.Y("Revenue:Q", title="Revenue (₹)"),
            color=alt.Color("Fuel:N",
                            scale=alt.Scale(domain=scale_domain,
                                            range=scale_range)),
            tooltip=[
                "Date:T", "Fuel:N",
                alt.Tooltip("Revenue:Q", format=",.2f")
            ]).properties(height=240).configure(**CHART_CONFIG).interactive()
        st.altair_chart(line_chart, width="stretch")

    st.markdown("</div>", unsafe_allow_html=True)

with chart_col_right:
    st.markdown("""
    <div class="dashboard-box">
        <div class="box-header">
            <span class="box-title">PAYMENT MODE BREAKDOWN</span>
        </div>
    """,
                unsafe_allow_html=True)

    tot_collected = tot_cash + tot_upi + tot_card + tot_iocl

    if tot_collected == 0:
        # Replicate empty donut with legend showing 0%
        st.markdown("""
        <div style="display:flex; align-items:center; justify-content:space-between; height:240px; padding: 0 1rem;">
            <div style="width:160px; height:160px; border-radius:50%; border:16px solid #f1f5f9; display:flex; align-items:center; justify-content:center; color:#94a3b8; font-size:0.75rem; font-weight:600;">
                No Data
            </div>
            <div style="display:flex; flex-direction:column; gap:0.6rem; font-size:0.78rem;">
                <div style="display:flex; align-items:center; gap:0.5rem;"><span style="width:10px; height:10px; border-radius:50%; background:#3b82f6;"></span><span style="color:#64748b;">Cash:</span> <b>₹0.00 (0%)</b></div>
                <div style="display:flex; align-items:center; gap:0.5rem;"><span style="width:10px; height:10px; border-radius:50%; background:#10b981;"></span><span style="color:#64748b;">UPI:</span> <b>₹0.00 (0%)</b></div>
                <div style="display:flex; align-items:center; gap:0.5rem;"><span style="width:10px; height:10px; border-radius:50%; background:#8b5cf6;"></span><span style="color:#64748b;">Card:</span> <b>₹0.00 (0%)</b></div>
                <div style="display:flex; align-items:center; gap:0.5rem;"><span style="width:10px; height:10px; border-radius:50%; background:#f59e0b;"></span><span style="color:#64748b;">IOCL:</span> <b>₹0.00 (0%)</b></div>
            </div>
        </div>
        """,
                    unsafe_allow_html=True)
    else:
        donut_data = pd.DataFrame({
            "Payment Mode": ["Cash", "UPI", "Card", "IOCL"],
            "Amount": [tot_cash, tot_upi, tot_card, tot_iocl]
        })
        donut_data["Percentage"] = (donut_data["Amount"] / tot_collected *
                                    100).round(1)

        donut_chart = alt.Chart(donut_data).mark_arc(innerRadius=55).encode(
            theta=alt.Theta("Amount:Q"),
            color=alt.Color(
                "Payment Mode:N",
                scale=alt.Scale(
                    domain=["Cash", "UPI", "Card", "IOCL"],
                    range=["#3b82f6", "#10b981", "#8b5cf6", "#f59e0b"]),
                legend=alt.Legend(title="Payment Modes", orient="right")),
            tooltip=[
                "Payment Mode:N",
                alt.Tooltip("Amount:Q", format=",.2f"),
                alt.Tooltip("Percentage:Q", format=".1f")
            ]).properties(height=240).configure(**CHART_CONFIG)
        st.altair_chart(donut_chart, width="stretch")

    st.markdown("</div>", unsafe_allow_html=True)

# -------------------------------------------------------------
# Row 4: Fuel Wise Sales
# -------------------------------------------------------------
st.markdown("""
<div class="dashboard-box">
    <div class="box-header">
        <span class="box-title">FUEL WISE SALES</span>
    </div>
""",
            unsafe_allow_html=True)

if f_sales.empty:
    st.markdown('<div class="empty-state">No data</div>',
                unsafe_allow_html=True)
else:
    if fuel_filter == "Petrol":
        fuel_summary = pd.DataFrame({
            "Fuel": ["Petrol"],
            "Volume (L/Kg)": [tot_petrol_qty],
            "Revenue (₹)": [tot_petrol_sales]
        })
        chart_domain = ["Petrol"]
        chart_range = ["#3b82f6"]
    elif fuel_filter == "Diesel":
        fuel_summary = pd.DataFrame({
            "Fuel": ["Diesel"],
            "Volume (L/Kg)": [tot_diesel_qty],
            "Revenue (₹)": [tot_diesel_sales]
        })
        chart_domain = ["Diesel"]
        chart_range = ["#f97316"]
    elif fuel_filter == "CNG":
        fuel_summary = pd.DataFrame({
            "Fuel": ["CNG"],
            "Volume (L/Kg)": [tot_cng_qty],
            "Revenue (₹)": [tot_cng_sales]
        })
        chart_domain = ["CNG"]
        chart_range = ["#0d9488"]
    else:
        fuel_summary = pd.DataFrame({
            "Fuel": ["Petrol", "Diesel", "CNG"],
            "Volume (L/Kg)": [tot_petrol_qty, tot_diesel_qty, tot_cng_qty],
            "Revenue (₹)": [tot_petrol_sales, tot_diesel_sales, tot_cng_sales]
        })
        chart_domain = ["Petrol", "Diesel", "CNG"]
        chart_range = ["#3b82f6", "#f97316", "#0d9488"]

    fuel_bar = alt.Chart(fuel_summary).mark_bar(
        cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("Fuel:N", title=""),
            y=alt.Y("Revenue (₹):Q", title="Revenue (₹)"),
            color=alt.Color("Fuel:N",
                            scale=alt.Scale(domain=chart_domain,
                                            range=chart_range),
                            legend=None),
            tooltip=[
                "Fuel:N",
                alt.Tooltip("Volume (L/Kg):Q", format=",.2f"),
                alt.Tooltip("Revenue (₹):Q", format=",.2f")
            ]).properties(width=500, height=400).configure(**CHART_CONFIG)
    st.altair_chart(fuel_bar, width="content")

st.markdown("</div>", unsafe_allow_html=True)
