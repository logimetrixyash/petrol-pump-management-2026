import { toNum, formatCurrency, formatNumber, sumBy, createKpiCard, downloadCSV, escapeHtml } from '../utils.js';

export function render(container, datasets, createChart) {
    const { sales } = datasets;
    const minDate = sales[0]?.Date || '';
    const maxDate = sales[sales.length - 1]?.Date || '';

    let sortKey = 'Date';
    let sortAsc = false;
    let currentFiltered = [];

    const cols = [
        { key: 'Date', label: 'Date', numeric: false },
        { key: 'Day', label: 'Day', numeric: false },
        { key: 'Shifts', label: 'Shifts', numeric: true },
        { key: 'Total Volume (Ltr/Kg)', label: 'Volume', numeric: true },
        { key: 'Petrol Sale (₹)', label: 'Petrol (₹)', numeric: true },
        { key: 'Diesel Sale (₹)', label: 'Diesel (₹)', numeric: true },
        { key: 'CNG Sale (₹)', label: 'CNG (₹)', numeric: true },
        { key: 'Total Sale Amount (₹)', label: 'Total Sale (₹)', numeric: true },
        { key: 'Total Collection (₹)', label: 'Collection (₹)', numeric: true },
        { key: 'Difference (₹)', label: 'Diff (₹)', numeric: true }
    ];

    container.innerHTML = `
        <div class="filter-bar">
            <div class="filter-group">
                <label for="dwStartDate">From</label>
                <input type="date" id="dwStartDate" value="${minDate}" min="${minDate}" max="${maxDate}">
            </div>
            <div class="filter-group">
                <label for="dwEndDate">To</label>
                <input type="date" id="dwEndDate" value="${maxDate}" min="${minDate}" max="${maxDate}">
            </div>
            <div class="filter-group">
                <label for="dwDayFilter">Day of Week</label>
                <select id="dwDayFilter">
                    <option value="ALL">All Days</option>
                    <option value="Monday">Monday</option>
                    <option value="Tuesday">Tuesday</option>
                    <option value="Wednesday">Wednesday</option>
                    <option value="Thursday">Thursday</option>
                    <option value="Friday">Friday</option>
                    <option value="Saturday">Saturday</option>
                    <option value="Sunday">Sunday</option>
                </select>
            </div>
            <button class="btn-primary" id="dwDownloadBtn">📥 Download Filtered CSV</button>
        </div>

        <div class="kpi-grid" id="dwKpis"></div>

        <div class="panel">
            <div class="panel-header">
                <div>
                    <div class="panel-title">Daily Fuel Sales Comparison</div>
                    <div class="panel-subtitle">Stacked revenue by Petrol, Diesel, and CNG</div>
                </div>
            </div>
            <div class="chart-container tall">
                <canvas id="dwStackedChart" role="img" aria-label="Daily fuel sales comparison stacked bar chart"></canvas>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">
                <div>
                    <div class="panel-title">Day-wise Sales Ledger</div>
                    <div class="panel-subtitle">Click any column header to sort</div>
                </div>
            </div>
            <div class="table-wrapper">
                <table class="data-table" id="dwTable"></table>
            </div>
        </div>
    `;

    const startInput = document.getElementById('dwStartDate');
    const endInput = document.getElementById('dwEndDate');
    const daySelect = document.getElementById('dwDayFilter');

    function getFiltered() {
        const start = startInput.value;
        const end = endInput.value;
        const day = daySelect.value;
        return sales.filter(r =>
            (!start || r.Date >= start) &&
            (!end || r.Date <= end) &&
            (day === 'ALL' || r.Day === day)
        );
    }

    function update() {
        const filtered = getFiltered();
        currentFiltered = filtered;

        const totalSale = sumBy(filtered, 'Total Sale Amount (₹)');
        const totalCollection = sumBy(filtered, 'Total Collection (₹)');
        const totalDiff = sumBy(filtered, 'Difference (₹)');
        const totalShifts = sumBy(filtered, 'Shifts');

        document.getElementById('dwKpis').innerHTML = [
            createKpiCard({ icon: '📅', label: 'Days Shown', value: filtered.length, sub: `${totalShifts} total shifts` }),
            createKpiCard({ icon: '💰', label: 'Total Sale', value: formatCurrency(totalSale), sub: 'Gross fuel revenue' }),
            createKpiCard({ icon: '🏦', label: 'Total Collection', value: formatCurrency(totalCollection), sub: 'Cash + Digital' }),
            createKpiCard({ icon: '⚖️', label: 'Net Difference', value: formatCurrency(totalDiff, 2), sub: 'Collection - Sale' })
        ].join('');

        createChart('dwStackedChart', {
            type: 'bar',
            data: {
                labels: filtered.map(r => r.Date),
                datasets: [
                    { label: 'Petrol (₹)', data: filtered.map(r => toNum(r['Petrol Sale (₹)'])), backgroundColor: '#111827' },
                    { label: 'Diesel (₹)', data: filtered.map(r => toNum(r['Diesel Sale (₹)'])), backgroundColor: '#4b5563' },
                    { label: 'CNG (₹)', data: filtered.map(r => toNum(r['CNG Sale (₹)'])), backgroundColor: '#9ca3af' }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { stacked: true, ticks: { maxTicksLimit: 10 } },
                    y: { stacked: true, ticks: { callback: v => '₹' + (v / 1000).toFixed(0) + 'k' } }
                }
            }
        });

        const sortCol = cols.find(c => c.key === sortKey);
        const numericSort = !!sortCol?.numeric;

        const sorted = [...filtered].sort((a, b) => {
            if (numericSort) {
                const na = toNum(a[sortKey]);
                const nb = toNum(b[sortKey]);
                return sortAsc ? na - nb : nb - na;
            }
            const va = String(a[sortKey] ?? '');
            const vb = String(b[sortKey] ?? '');
            return sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
        });

        const table = document.getElementById('dwTable');
        table.innerHTML = `
            <thead>
                <tr>
                    ${cols.map(c => `
                        <th data-key="${c.key}" class="${c.numeric ? 'text-right' : ''}">
                            ${escapeHtml(c.label)} ${sortKey === c.key ? (sortAsc ? '▲' : '▼') : ''}
                        </th>
                    `).join('')}
                </tr>
            </thead>
            <tbody>
                ${sorted.map(r => {
                    const diff = toNum(r['Difference (₹)']);
                    const badgeClass = diff >= 0 ? 'badge-positive' : 'badge-negative';
                    return `
                    <tr>
                        <td>${escapeHtml(r.Date)}</td>
                        <td>${escapeHtml(r.Day)}</td>
                        <td class="text-right">${escapeHtml(r.Shifts)}</td>
                        <td class="text-right">${formatNumber(r['Total Volume (Ltr/Kg)'], 2)}</td>
                        <td class="text-right">${formatCurrency(r['Petrol Sale (₹)'])}</td>
                        <td class="text-right">${formatCurrency(r['Diesel Sale (₹)'])}</td>
                        <td class="text-right">${formatCurrency(r['CNG Sale (₹)'])}</td>
                        <td class="text-right"><strong>${formatCurrency(r['Total Sale Amount (₹)'])}</strong></td>
                        <td class="text-right">${formatCurrency(r['Total Collection (₹)'])}</td>
                        <td class="text-right"><span class="badge ${badgeClass}">${formatCurrency(r['Difference (₹)'], 2)}</span></td>
                    </tr>
                `;}).join('')}
            </tbody>
        `;

        table.querySelectorAll('th').forEach(th => {
            th.addEventListener('click', () => {
                const key = th.dataset.key;
                if (!key) return;
                if (sortKey === key) sortAsc = !sortAsc;
                else {
                    sortKey = key;
                    sortAsc = true;
                }
                update();
            });
        });
    }

    startInput.addEventListener('change', update);
    endInput.addEventListener('change', update);
    daySelect.addEventListener('change', update);
    document.getElementById('dwDownloadBtn').addEventListener('click', () => {
        downloadCSV(currentFiltered, 'daywise_sales_filtered.csv');
    });

    update();

    return {
        getExportData: () => ({
            rows: currentFiltered,
            filename: 'daywise_sales_report.csv'
        })
    };
}