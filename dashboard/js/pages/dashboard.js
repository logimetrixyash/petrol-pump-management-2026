import { toNum, formatCurrency, formatNumber, sumBy, createKpiCard, escapeHtml } from '../utils.js';

export function render(container, datasets, createChart) {
    const { sales, expenses, purchases } = datasets;
    const minDate = sales[0]?.Date || '';
    const maxDate = sales[sales.length - 1]?.Date || '';

    let exportRows = [];

    container.innerHTML = `
        <div class="filter-bar">
            <div class="filter-group">
                <label>Quick Range</label>
                <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
                    <button class="btn-secondary quick-range-btn" data-range="today">Today</button>
                    <button class="btn-secondary quick-range-btn" data-range="yesterday">Yesterday</button>
                    <button class="btn-secondary quick-range-btn" data-range="7d">Last 7 Days</button>
                    <button class="btn-secondary quick-range-btn" data-range="30d">Last 30 Days</button>
                    <button class="btn-secondary quick-range-btn" data-range="all">All Time</button>
                </div>
            </div>
            <div class="filter-group">
                <label for="dashStartDate">Start Date</label>
                <input type="date" id="dashStartDate" value="${minDate}" min="${minDate}" max="${maxDate}">
            </div>
            <div class="filter-group">
                <label for="dashEndDate">End Date</label>
                <input type="date" id="dashEndDate" value="${maxDate}" min="${minDate}" max="${maxDate}">
            </div>
            <div class="filter-group">
                <label for="dashFuelFilter">Fuel Focus</label>
                <select id="dashFuelFilter">
                    <option value="ALL">All Fuels (Petrol + Diesel + CNG)</option>
                    <option value="Petrol">Petrol</option>
                    <option value="Diesel">Diesel</option>
                    <option value="CNG">CNG</option>
                </select>
            </div>
            <button class="btn-secondary" id="dashResetBtn">Reset</button>
        </div>

        <div class="kpi-grid" id="dashKpis"></div>

        <div class="charts-grid-2">
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Daily Sales Revenue Trend</div>
                        <div class="panel-subtitle">Total sales vs. collections over time</div>
                    </div>
                </div>
                <div class="chart-container">
                    <canvas id="dashSalesTrendChart" role="img" aria-label="Daily sales revenue trend chart"></canvas>
                </div>
            </div>
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Fuel Mix Breakdown</div>
                        <div class="panel-subtitle">Revenue share by fuel type</div>
                    </div>
                </div>
                <div class="chart-container">
                    <canvas id="dashFuelMixChart" role="img" aria-label="Fuel mix breakdown by revenue"></canvas>
                </div>
            </div>
        </div>

        <div class="charts-grid-2">
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Payment Mode Distribution</div>
                        <div class="panel-subtitle">Cash, UPI, Card &amp; Mobi/IOCL</div>
                    </div>
                </div>
                <div class="chart-container">
                    <canvas id="dashPaymentMixChart" role="img" aria-label="Payment mode distribution bar chart"></canvas>
                </div>
            </div>
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">Recent Daily Sales</div>
                        <div class="panel-subtitle">Latest 8 days in selected range</div>
                    </div>
                </div>
                <div class="table-wrapper">
                    <table class="data-table" id="dashRecentTable"></table>
                </div>
            </div>
        </div>
    `;

    const startInput = document.getElementById('dashStartDate');
    const endInput = document.getElementById('dashEndDate');
    const fuelSelect = document.getElementById('dashFuelFilter');
    const resetBtn = document.getElementById('dashResetBtn');

    function update() {
        const start = startInput.value;
        const end = endInput.value;
        const fuel = fuelSelect.value;

        const filteredSales = sales.filter(r => (!start || r.Date >= start) && (!end || r.Date <= end));
        const filteredExpenses = expenses.filter(r => (!start || r.Date >= start) && (!end || r.Date <= end));
        const filteredPurchases = purchases.filter(r => (!start || r['Purchase Date'] >= start) && (!end || r['Purchase Date'] <= end));

        exportRows = filteredSales;

        const totalRevenue = fuel === 'ALL'
            ? sumBy(filteredSales, 'Total Sale Amount (₹)')
            : sumBy(filteredSales, `${fuel} Sale (₹)`);

        const totalVolume = fuel === 'ALL'
            ? sumBy(filteredSales, 'Total Volume (Ltr/Kg)')
            : sumBy(filteredSales, fuel === 'CNG' ? 'CNG Qty (Kg)' : `${fuel} Qty (Ltr)`);

        const totalExpenses = sumBy(filteredExpenses, 'Amount (₹)');
        const totalPurchases = sumBy(filteredPurchases, 'Total Amount (₹)');
        const avgDailySale = filteredSales.length ? totalRevenue / filteredSales.length : 0;

        document.getElementById('dashKpis').innerHTML = [
            createKpiCard({
                icon: '💰',
                label: 'Total Sales Revenue',
                value: formatCurrency(totalRevenue),
                sub: `${filteredSales.length} days • Avg ${formatCurrency(avgDailySale)}/day`
            }),
            createKpiCard({
                icon: '⛽',
                label: 'Total Fuel Volume',
                value: `${formatNumber(totalVolume, 0)} L/Kg`,
                sub: fuel === 'ALL' ? 'Petrol + Diesel + CNG' : `${fuel} only`
            }),
            createKpiCard({
                icon: '🧾',
                label: 'Total Purchases',
                value: formatCurrency(totalPurchases),
                sub: `${filteredPurchases.length} purchase invoices`
            }),
            createKpiCard({
                icon: '📉',
                label: 'Operating Expenses',
                value: formatCurrency(totalExpenses),
                sub: `${filteredExpenses.length} expense entries`
            })
        ].join('');

        // 1. Sales Trend Chart
        const labels = filteredSales.map(r => r.Date);
        const saleSeries = filteredSales.map(r => fuel === 'ALL'
            ? toNum(r['Total Sale Amount (₹)'])
            : toNum(r[`${fuel} Sale (₹)`]));
        const collectionSeries = filteredSales.map(r => toNum(r['Total Collection (₹)']));

        createChart('dashSalesTrendChart', {
            type: 'line',
            data: {
                labels,
                datasets: [
                    {
                        label: 'Sales (₹)',
                        data: saleSeries,
                        borderColor: '#000000',
                        backgroundColor: 'rgba(0,0,0,0.06)',
                        borderWidth: 2,
                        tension: 0.25,
                        fill: true,
                        pointRadius: 2
                    },
                    ...(fuel === 'ALL' ? [{
                        label: 'Collection (₹)',
                        data: collectionSeries,
                        borderColor: '#2563eb',
                        borderWidth: 1.5,
                        borderDash: [4, 4],
                        tension: 0.25,
                        fill: false,
                        pointRadius: 0
                    }] : [])
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'top' } },
                scales: {
                    y: { ticks: { callback: v => '₹' + (v / 1000).toFixed(0) + 'k' } },
                    x: { ticks: { maxTicksLimit: 8 } }
                }
            }
        });

        // 2. Fuel Mix Chart — responds to Fuel Focus filter
        const petrolRev = sumBy(filteredSales, 'Petrol Sale (₹)');
        const dieselRev = sumBy(filteredSales, 'Diesel Sale (₹)');
        const cngRev = sumBy(filteredSales, 'CNG Sale (₹)');

        let fuelLabels;
        let fuelData;
        let fuelColors;

        if (fuel === 'ALL') {
            fuelLabels = ['Petrol', 'Diesel', 'CNG'];
            fuelData = [petrolRev, dieselRev, cngRev];
            fuelColors = ['#111827', '#4b5563', '#9ca3af'];
        } else if (fuel === 'Petrol') {
            fuelLabels = ['Petrol'];
            fuelData = [petrolRev];
            fuelColors = ['#111827'];
        } else if (fuel === 'Diesel') {
            fuelLabels = ['Diesel'];
            fuelData = [dieselRev];
            fuelColors = ['#4b5563'];
        } else {
            fuelLabels = ['CNG'];
            fuelData = [cngRev];
            fuelColors = ['#9ca3af'];
        }

        createChart('dashFuelMixChart', {
            type: 'doughnut',
            data: {
                labels: fuelLabels,
                datasets: [{
                    data: fuelData,
                    backgroundColor: fuelColors,
                    borderColor: '#ffffff',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom' },
                    tooltip: {
                        callbacks: {
                            label: context =>
                                context.label + ': ₹' +
                                context.parsed.toLocaleString('en-IN')
                        }
                    }
                }
            }
        });


        // 3. Payment Mode Chart
        const cash = sumBy(filteredSales, 'Cash (₹)');
        const upi = sumBy(filteredSales, 'UPI (₹)');
        const card = sumBy(filteredSales, 'Card (₹)');
        const mobi = sumBy(filteredSales, 'Mobi / IOCL (₹)');

        createChart('dashPaymentMixChart', {
            type: 'bar',
            data: {
                labels: ['Cash', 'UPI', 'Card', 'Mobi / IOCL'],
                datasets: [{
                    label: 'Amount (₹)',
                    data: [cash, upi, card, mobi],
                    backgroundColor: ['#000000', '#2563eb', '#16a34a', '#d97706'],
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: { ticks: { callback: v => '₹' + (v / 100000).toFixed(1) + 'L' } }
                }
            }
        });

        // 4. Recent Table
        const recent = [...filteredSales].reverse().slice(0, 8);
        document.getElementById('dashRecentTable').innerHTML = `
            <thead>
                <tr>
                    <th>Date</th>
                    <th>Day</th>
                    <th class="text-right">Volume</th>
                    <th class="text-right">Total Sale</th>
                    <th class="text-right">Diff</th>
                </tr>
            </thead>
            <tbody>
                ${recent.map(r => {
                    const diff = toNum(r['Difference (₹)']);
                    const badgeClass = diff >= 0 ? 'badge-positive' : 'badge-negative';
                    return `
                        <tr>
                            <td>${escapeHtml(r.Date)}</td>
                            <td>${escapeHtml(r.Day)}</td>
                            <td class="text-right">${formatNumber(r['Total Volume (Ltr/Kg)'], 1)}</td>
                            <td class="text-right">${formatCurrency(r['Total Sale Amount (₹)'])}</td>
                            <td class="text-right"><span class="badge ${badgeClass}">${formatCurrency(diff, 2)}</span></td>
                        </tr>
                    `;
                }).join('')}
            </tbody>
        `;
    }

    startInput.addEventListener('change', update);
    endInput.addEventListener('change', update);
    fuelSelect.addEventListener('change', update);

    /**
     * UTC-safe day arithmetic — avoids the +5:30h shift that
     * `toISOString()` introduces in non-UTC timezones.
     */
    function shiftDate(dateStr, daysDelta) {
        if (!dateStr) return dateStr;
        const [y, m, d] = dateStr.split('-').map(Number);
        const dt = new Date(Date.UTC(y, m - 1, d + daysDelta));
        return dt.toISOString().slice(0, 10);
    }

    document.querySelectorAll('.quick-range-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const range = btn.dataset.range;
            if (range === 'today') {
                startInput.value = maxDate;
                endInput.value = maxDate;
            } else if (range === 'yesterday') {
                const yest = shiftDate(maxDate, -1);
                startInput.value = yest >= minDate ? yest : minDate;
                endInput.value = yest >= minDate ? yest : minDate;
            } else if (range === '7d') {
                const s = shiftDate(maxDate, -6);
                startInput.value = s >= minDate ? s : minDate;
                endInput.value = maxDate;
            } else if (range === '30d') {
                const s = shiftDate(maxDate, -29);
                startInput.value = s >= minDate ? s : minDate;
                endInput.value = maxDate;
            } else {
                startInput.value = minDate;
                endInput.value = maxDate;
            }
            update();
        });
    });

    resetBtn.addEventListener('click', () => {
        startInput.value = minDate;
        endInput.value = maxDate;
        fuelSelect.value = 'ALL';
        update();
    });

    update();

    return {
        getExportData: () => ({
            rows: exportRows,
            filename: 'dashboard_sales_summary.csv'
        })
    };
}