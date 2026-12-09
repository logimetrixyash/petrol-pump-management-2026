import { loadAllDatasets } from './dataLoader.js';
import { downloadCSV } from './utils.js';
import * as dashboardPage from './pages/dashboard.js';
import * as daywiseSalesPage from './pages/daywiseSales.js';
import * as misReportPage from './pages/misReport.js';
import * as forecastPage from './pages/forecast.js';

const PAGES = {
    'dashboard': { title: 'Dashboard', module: dashboardPage },
    'daywise-sales': { title: 'Day-wise Sales Report', module: daywiseSalesPage },
    'mis-report': { title: 'MIS Report', module: misReportPage },
    'forecast': { title: 'Forecast', module: forecastPage }
};

let currentPageKey = 'dashboard';
let currentExport = { rows: [], filename: 'export.csv' };
let datasets = null;
const chartRegistry = new Map();

/**
 * Create (or replace) a Chart.js chart on the given canvas id.
 * Always destroys any existing chart bound to that canvas first, so callers
 * cannot hit the "Canvas is already in use" runtime error.
 */
function createChart(id, config) {
    const existing = chartRegistry.get(id);
    if (existing) {
        existing.destroy();
        chartRegistry.delete(id);
    }
    const canvas = document.getElementById(id);
    if (!canvas) return null;
    const chart = new Chart(canvas, config);
    chartRegistry.set(id, chart);
    return chart;
}

function clearAllCharts() {
    chartRegistry.forEach(chart => chart.destroy());
    chartRegistry.clear();
}

function showBanner(message, type = 'warn') {
    const el = document.getElementById('dataBanner');
    if (!el) return;
    el.textContent = message;
    el.className = 'data-banner ' + type;
    el.style.display = 'block';
}

function hideBanner() {
    const el = document.getElementById('dataBanner');
    if (el) el.style.display = 'none';
}

function renderPage(pageKey) {
    if (!datasets || !PAGES[pageKey]) return;
    currentPageKey = pageKey;

    clearAllCharts();

    document.getElementById('pageTitle').textContent = PAGES[pageKey].title;
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.page === pageKey);
    });

    if (location.hash.slice(1) !== pageKey) {
        location.hash = pageKey;
    }

    const container = document.getElementById('mainContent');
    const result = PAGES[pageKey].module.render(container, datasets, createChart);
    currentExport = (result && typeof result.getExportData === 'function')
        ? result.getExportData()
        : { rows: [], filename: pageKey + '.csv' };

    document.getElementById('sidebar').classList.remove('open');
}

async function init() {
    const sidebar = document.getElementById('sidebar');
    document.getElementById('mobileMenuBtn').addEventListener('click', () => sidebar.classList.add('open'));
    document.getElementById('sidebarCloseBtn').addEventListener('click', () => sidebar.classList.remove('open'));

    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', () => renderPage(btn.dataset.page));
    });

    document.getElementById('exportCurrentCsvBtn').addEventListener('click', () => {
        if (!datasets) return;
        const { rows, filename } = currentExport;
        if (!rows || !rows.length) {
            alert('No data available to export for the current view.');
            return;
        }
        downloadCSV(rows, filename);
    });

    window.addEventListener('hashchange', () => {
        const p = location.hash.slice(1) || 'dashboard';
        if (PAGES[p] && p !== currentPageKey) renderPage(p);
    });

    const initialHash = location.hash.slice(1);
    const startPage = PAGES[initialHash] ? initialHash : 'dashboard';

    try {
        datasets = await loadAllDatasets();

        if (datasets._failures && datasets._failures.length) {
            showBanner(
                `⚠️ Some datasets failed to load: ${datasets._failures.join(', ')}. Charts may be incomplete.`,
                'warn'
            );
        } else {
            hideBanner();
        }

        const statusEl = document.getElementById('datasetStatus');
        statusEl.textContent = `${datasets.sales.length} days loaded • ${datasets.expenses.length} expenses`;

        renderPage(startPage);
    } catch (err) {
        console.error(err);
        document.getElementById('mainContent').innerHTML = `
            <div class="panel">
                <div class="panel-title">Failed to load datasets</div>
                <p style="margin-top:0.5rem;color:#666;">${err.message}</p>
                <p style="margin-top:0.5rem;font-size:0.85rem;">Make sure you are serving this folder over HTTP (e.g., <code>python3 -m http.server 8080</code>).</p>
            </div>
        `;
    }
}

init();