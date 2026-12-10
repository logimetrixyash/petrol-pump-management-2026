import {
    toNum, formatCurrency, sumBy, createKpiCard,
    escapeHtml, formatCellValue
} from '../utils.js';

function renderGenericTable(tableId, rows) {
    const el = document.getElementById(tableId);
    if (!el) return;
    if (!rows || !rows.length) {
        el.innerHTML = '<tbody><tr><td>No data available.</td></tr></tbody>';
        return;
    }

    const headers = Object.keys(rows[0]);

    el.innerHTML = `
        <thead>
            <tr>${headers.map(h => `<th>${escapeHtml(h)}</th>`).join('')}</tr>
        </thead>
        <tbody>
            ${rows.map(r => `<tr>${headers.map(h => `<td>${formatCellValue(r, h)}</td>`).join('')}</tr>`).join('')}
        </tbody>
    `;
}

export function render(container, datasets, createChart) {
    const {
        sales, expenses, purchases,
        expenseAnalysis, fuelPurchases, fuelSales,
        metrics, profitLoss
    } = datasets;

    const totalRevenue   = sumBy(sales, 'Total Sale Amount (₹)');
    const totalPurchases = sumBy(purchases, 'Total Amount (₹)');
    const totalExpenses  = sumBy(expenses, 'Amount (₹)');
    const plTotal        = (profitLoss || []).find(r => String(r.Month || r.Category || '').toUpperCase() === 'TOTAL');
    const netProfitMetric = (metrics || []).find(r => String(r.Metric || '').trim() === 'Net Operating Profit');
    const grossProfit    = plTotal && plTotal['Gross Profit (₹)'] != null
        ? toNum(plTotal['Gross Profit (₹)'])
        : (totalRevenue - totalPurchases);
    const netProfit      = netProfitMetric && netProfitMetric.Value != null
        ? toNum(netProfitMetric.Value)
        : (plTotal && plTotal['Net Profit (₹)'] != null ? toNum(plTotal['Net Profit (₹)']) : (grossProfit - totalExpenses));
    const netMargin      = totalRevenue > 0 ? (netProfit / totalRevenue) * 100 : 0;

    console.log(grossProfit);

    container.innerHTML = `
        <div class="panel" style="margin-bottom: 1rem;">
            <div class="panel-header" style="margin-bottom: 0;">
                <div>
                    <div class="panel-title">📈 Management Information System (MIS) Report</div>
                    <div class="panel-subtitle">Comprehensive Financial, Fuel Sales, Procurement &amp; Expense Analysis</div>
                </div>
                <button class="btn-primary" id="misPrintBtn">🖨️ Print / Save PDF</button>
            </div>
        </div>

        <div class="kpi-grid">
            ${createKpiCard({ icon: '💵', label: 'Gross Revenue', value: formatCurrency(totalRevenue, 2), sub: `${sales.length} operating days` })}
            ${createKpiCard({ icon: '📦', label: 'Cost of Goods (Purchases)', value: formatCurrency(totalPurchases, 2), sub: `${purchases.length} invoices` })}
            ${createKpiCard({ icon: '💸', label: 'Operating Expenses', value: formatCurrency(totalExpenses, 2), sub: `${expenses.length} entries` })}
            ${createKpiCard({ icon: '📈', label: 'Estimated Net Profit', value: formatCurrency(netProfit, 2), sub: `Net margin: ${netMargin.toFixed(2)}%` })}
        </div>

        <div class="charts-grid-2">
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Expense Breakdown by Category</div>
                        <div class="panel-subtitle">Operating cost distribution</div>
                    </div>
                </div>
                <div class="chart-container">
                    <canvas id="misExpenseChart" role="img" aria-label="Expense breakdown by category bar chart"></canvas>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Sales vs. Purchases by Fuel</div>
                        <div class="panel-subtitle">Revenue vs. procurement cost</div>
                    </div>
                </div>
                <div class="chart-container">
                    <canvas id="misFuelCompareChart" role="img" aria-label="Sales vs purchases by fuel type bar chart"></canvas>
                </div>
            </div>
        </div>

        <div class="charts-grid-2">
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Fuel Sales Summary</div>
                        <div class="panel-subtitle">From fuel_sales.csv</div>
                    </div>
                </div>
                <div class="table-wrapper">
                    <table class="data-table" id="misFuelSalesTable"></table>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Fuel Purchases Summary</div>
                        <div class="panel-subtitle">From fuel_purchases.csv</div>
                    </div>
                </div>
                <div class="table-wrapper">
                    <table class="data-table" id="misFuelPurchasesTable"></table>
                </div>
            </div>
        </div>

        <div class="charts-grid-2">
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Expense Analysis</div>
                        <div class="panel-subtitle">From expense_analysis.csv</div>
                    </div>
                </div>
                <div class="table-wrapper">
                    <table class="data-table" id="misExpenseAnalysisTable"></table>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Key Performance Metrics</div>
                        <div class="panel-subtitle">From metrics.csv</div>
                    </div>
                </div>
                <div class="table-wrapper">
                    <table class="data-table" id="misMetricsTable"></table>
                </div>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">
                <div>
                    <div class="panel-title">Profit &amp; Loss Statement</div>
                    <div class="panel-subtitle">From profit_loss.csv</div>
                </div>
            </div>
            <div class="table-wrapper">
                <table class="data-table" id="misPlTable"></table>
            </div>
        </div>
    `;

    document.getElementById('misPrintBtn').addEventListener('click', () => window.print());

    // ── Expense breakdown chart ─────────────────────────────────
    const expByCat = {};
    expenses.forEach(e => {
        const cat = e['Expense Category'] || 'Other';
        expByCat[cat] = (expByCat[cat] || 0) + toNum(e['Amount (₹)']);
    });
    const expLabels = Object.keys(expByCat).sort((a, b) => expByCat[b] - expByCat[a]);
    const expValues = expLabels.map(k => Number(expByCat[k].toFixed(2)));

    createChart('misExpenseChart', {
        type: 'bar',
        data: {
            labels: expLabels,
            datasets: [{
                label: 'Amount (₹)',
                data: expValues,
                backgroundColor: '#111827',
                borderRadius: 6
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: (ctx) => `Amount: ${formatCurrency(ctx.parsed.x, 2)}`
                    }
                }
            },
            scales: {
                x: { ticks: { callback: v => '₹' + (v / 1000).toFixed(0) + 'k' } }
            }
        }
    });

    // ── Sales vs Purchases by fuel chart ────────────────────────
    const fuels = ['Petrol', 'Diesel', 'CNG'];
    const fuelSalesVals = fuels.map(f => Number(sumBy(sales, `${f} Sale (₹)`).toFixed(2)));
    const fuelPurchVals = fuels.map(f =>
        Number(
            purchases
                .filter(p => (p['Fuel Type'] || '').toLowerCase() === f.toLowerCase())
                .reduce((acc, p) => acc + toNum(p['Total Amount (₹)']), 0)
                .toFixed(2)
        )
    );

    createChart('misFuelCompareChart', {
        type: 'bar',
        data: {
            labels: fuels,
            datasets: [
                { label: 'Sales (₹)',     data: fuelSalesVals, backgroundColor: '#000000', borderRadius: 6 },
                { label: 'Purchases (₹)', data: fuelPurchVals, backgroundColor: '#9ca3af', borderRadius: 6 }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                tooltip: {
                    callbacks: {
                        label: (ctx) => `${ctx.dataset.label}: ${formatCurrency(ctx.parsed.y, 2)}`
                    }
                }
            },
            scales: {
                y: { ticks: { callback: v => '₹' + (v / 100000).toFixed(1) + 'L' } }
            }
        }
    });

    // ── Tables — single shared formatter ────────────────────────
    renderGenericTable('misFuelSalesTable', fuelSales);
    renderGenericTable('misFuelPurchasesTable', fuelPurchases);
    renderGenericTable('misExpenseAnalysisTable', expenseAnalysis);
    renderGenericTable('misMetricsTable', metrics);
    renderGenericTable('misPlTable', profitLoss);

    return {
        getExportData: () => ({
            rows: profitLoss,
            filename: 'mis_profit_loss.csv'
        })
    };
}