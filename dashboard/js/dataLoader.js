function parseCSV(text) {
    const rows = [];
    let currentRow = [];
    let currentVal = '';
    let inQuotes = false;
    let fieldWasQuoted = false;

    function endField() {
        currentRow.push(fieldWasQuoted ? currentVal : currentVal.trim());
        currentVal = '';
        fieldWasQuoted = false;
    }
    function endRow() {
        endField();
        if (currentRow.some(c => c !== '')) rows.push(currentRow);
        currentRow = [];
    }

    for (let i = 0; i < text.length; i++) {
        const char = text[i];
        const nextChar = text[i + 1];

        if (inQuotes) {
            if (char === '"' && nextChar === '"') {
                currentVal += '"';
                i++;
            } else if (char === '"') {
                inQuotes = false;
            } else {
                currentVal += char;
            }
        } else {
            if (char === '"' && currentVal === '' && !fieldWasQuoted) {
                inQuotes = true;
                fieldWasQuoted = true;
            } else if (char === ',') {
                endField();
            } else if (char === '\r' && nextChar === '\n') {
                endRow();
                i++;
            } else if (char === '\n' || char === '\r') {
                endRow();
            } else {
                currentVal += char;
            }
        }
    }

    if (currentVal !== '' || currentRow.length > 0) endRow();

    if (rows.length < 2) return [];
    const headers = rows[0].map((h, idx) => (idx === 0 && h === '' ? 'Date' : h));

    // Warn when the first column had a blank header (silently renamed to "Date").
    // This is the exact class of bug that causes "Fuel" → ₹0.00 mis-renders
    // downstream: a column with the wrong name gets picked up as the value
    // column instead of the label column.
    if (rows[0][0] === '') {
        console.warn(
            '[parseCSV] First column had an empty header and was renamed to "Date".',
            'Headers:', headers
        );
    }

    return rows.slice(1).map(row => {
        const obj = {};
        headers.forEach((h, idx) => {
            obj[h] = row[idx] !== undefined ? row[idx] : '';
        });
        return obj;
    });
}

async function fetchCSV(path) {
    const res = await fetch(path, { cache: 'no-store' });
    if (!res.ok) throw new Error(`Failed to load ${path}: ${res.status}`);
    const text = await res.text();
    return parseCSV(text);
}

export async function loadAllDatasets() {
    const files = {
        sales: 'data/Day_Wise_Sales_Report_fixed.csv',
        expenses: 'data/Expenses_fixed.csv',
        purchases: 'data/Purchase_Report_fixed.csv',
        expenseAnalysis: 'data/expense_analysis.csv',
        fuelPurchases: 'data/fuel_purchases.csv',
        fuelSales: 'data/fuel_sales.csv',
        metrics: 'data/metrics.csv',
        profitLoss: 'data/profit_loss.csv',
        financialForecast: 'data/financial_forecast.csv',
        monthlyForecast: 'data/monthly_revenue_forecast.csv',
        fuelForecast: 'data/fuel_forecast.csv',
        profitScenarios: 'data/profit_scenarios.csv',
        holdoutMetrics: 'data/holdout_metrics.csv',
        ensembleWeights: 'data/ensemble_weights.csv',

        fuelShares:          'data/fuel_shares.csv',
        scenarioAssumptions: 'data/scenario_assumptions.csv',
        dieboldMariano:      'data/diebold_mariano.csv',
        forecastMeta:        'data/forecast_meta.csv'
    };

    const keys = Object.keys(files);
    const results = await Promise.allSettled(keys.map(k => fetchCSV(files[k])));

    const datasets = {};
    const failures = [];

    results.forEach((res, idx) => {
        const key = keys[idx];
        if (res.status === 'fulfilled') {
            datasets[key] = res.value;
        } else {
            console.warn(`[dataLoader] ${files[key]} failed:`, res.reason);
            failures.push(key);
            datasets[key] = [];
        }
    });

    if (datasets.sales.length) {
        datasets.sales.sort((a, b) => (a.Date || '').localeCompare(b.Date || ''));
    }
    if (datasets.expenses.length) {
        datasets.expenses.sort((a, b) => (a.Date || '').localeCompare(b.Date || ''));
    }
    if (datasets.purchases.length) {
        datasets.purchases.sort((a, b) => (a['Purchase Date'] || '').localeCompare(b['Purchase Date'] || ''));
    }

    Object.defineProperty(datasets, '_failures', {
        value: failures,
        enumerable: false,
        configurable: true,
        writable: true
    });

    return datasets;
}