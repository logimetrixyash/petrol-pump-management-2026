import {
    toNum, formatCurrency, createKpiCard, downloadCSV,
    escapeHtml, formatCellValue
} from '../utils.js';

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];

function toMonthKey(raw) {
    const s = String(raw || '').trim();
    if (!s) return '';
    const iso = s.match(/^(\d{4})-(\d{2})/);
    if (iso) return `${iso[1]}-${iso[2]}`;
    const m = s.match(/([A-Za-z]+)[\s-]*(\d{2,4})/);
    if (m) {
        const idx = MONTHS.indexOf(m[1].slice(0, 3).toLowerCase());
        if (idx >= 0) {
            let year = parseInt(m[2], 10);
            if (year < 100) year += 2000;
            return `${year}-${String(idx + 1).padStart(2, '0')}`;
        }
    }
    return '';
}

function parseNumOrNaN(v) {
    if (v === undefined || v === null || v === '') return NaN;
    const n = parseFloat(String(v).replace(/[₹,\s]/g, ''));
    return Number.isFinite(n) ? n : NaN;
}

export function render(container, datasets, createChart) {
    const {
        sales,
        financialForecast,
        monthlyForecast,
        fuelForecast,
        profitScenarios,
        holdoutMetrics,
        ensembleWeights,
        fuelShares,
        scenarioAssumptions,
        dieboldMariano,
        forecastMeta
    } = datasets;

    const meta          = (forecastMeta && forecastMeta[0]) || {};
    const sourceRun     = meta.source_run     || 'unknown';
    const sourceVariant = meta.source_variant || 'A';
    const sourceModel   = meta.source_model   || `Ensemble_${sourceVariant}`;
    const artifactsRoot = meta.artifacts_root || '—';

    const shareRow    = (fuelShares && fuelShares[0]) || {};
    const petrolShare = Number.isFinite(parseNumOrNaN(shareRow.petrol)) ? parseNumOrNaN(shareRow.petrol) : 1 / 3;
    const dieselShare = Number.isFinite(parseNumOrNaN(shareRow.diesel)) ? parseNumOrNaN(shareRow.diesel) : 1 / 3;
    const cngShare    = Number.isFinite(parseNumOrNaN(shareRow.cng))    ? parseNumOrNaN(shareRow.cng)    : 1 / 3;
    const hasFuelShares = shareRow.petrol !== undefined && shareRow.petrol !== '';

    const sa            = (scenarioAssumptions && scenarioAssumptions[0]) || {};
    const cogsRatio     = Number.isFinite(parseNumOrNaN(sa.cogs_ratio))          ? parseNumOrNaN(sa.cogs_ratio)          : NaN;
    const avgMonthlyExp = Number.isFinite(parseNumOrNaN(sa.avg_monthly_expense)) ? parseNumOrNaN(sa.avg_monthly_expense) : NaN;
    const monthsCount   = Number.isFinite(parseNumOrNaN(sa.months))              ? parseNumOrNaN(sa.months)              : NaN;
    const cogsSource    = sa.cogs_source || 'gross-margin heuristic';
    const hasScenAssum  = Number.isFinite(cogsRatio) && Number.isFinite(avgMonthlyExp);

    const ensName = `Ensemble_${sourceVariant}`;
    const focusDM = (dieboldMariano || []).find(r => {
        const a = String(r.candidate_a || '');
        const b = String(r.candidate_b || '');
        return (a === ensName && b === 'Prophet') || (a === 'Prophet' && b === ensName);
    });
    const dmStatRaw = focusDM ? parseNumOrNaN(focusDM.DM_stat) : NaN;
    const dmPRaw    = focusDM ? parseNumOrNaN(focusDM.p_value) : NaN;
    const hasDM     = Number.isFinite(dmStatRaw) && Number.isFinite(dmPRaw);

    const firstFcDate = financialForecast[0]?.Date || '';
    const lastFcDate  = financialForecast[financialForecast.length - 1]?.Date || '';

    const weightMap = {};
    (ensembleWeights || []).forEach(w => {
        if (w.Model) weightMap[String(w.Model)] = toNum(w.Weight);
        else if (w.Date) weightMap[String(w.Date)] = toNum(w.Weight);
    });

    const baseRow    = profitScenarios.find(r => (r.Scenario || '').includes('Base'))       || profitScenarios[0] || {};
    const optRow     = profitScenarios.find(r => (r.Scenario || '').includes('Optimistic')) || profitScenarios[1] || baseRow;

    const baseRev    = toNum(baseRow['Revenue (₹)']);
    const baseNet    = toNum(baseRow['Net Profit (₹)']);
    const baseMargin = baseRev > 0 ? (baseNet / baseRev) * 100 : 0;

    const optRev    = toNum(optRow['Revenue (₹)']);
    const optNet    = toNum(optRow['Net Profit (₹)']);
    const optMargin = optRev > 0 ? (optNet / optRev) * 100 : 0;

    const ensMetric = holdoutMetrics.find(r => (r.Model || '').toLowerCase().includes('ensemble')) || holdoutMetrics[0] || {};
    const ensWape   = toNum(ensMetric.WAPE);
    const ensRmse   = toNum(ensMetric.RMSE);
    const hasCI     = ensRmse > 0;

    const allModels = [
        { key: 'Prophet',      color: '#2563eb' },
        { key: 'SARIMA',       color: '#16a34a' },
        { key: 'RandomForest', color: '#d97706' },
        { key: 'Ridge',        color: '#9333ea' },
        { key: 'LSTM',         color: '#0891b2' }
    ];
    const availableModels = allModels.filter(m =>
        financialForecast.some(r => {
            const v = r[m.key];
            return v !== '' && v !== null && v !== undefined && Number.isFinite(parseNumOrNaN(v));
        })
    );
    const hasAnyModel = availableModels.length > 0;

    container.innerHTML = `
        <div class="panel" style="margin-bottom: 1rem;">
            <div class="panel-header" style="margin-bottom: 0;">
                <div>
                    <div class="panel-title">🔮 Next-Quarter Financial Forecast</div>
                    <div class="panel-subtitle">
                        Selected Ensemble (validated with expanding-window WF) &bull;
                        Horizon: <strong>${escapeHtml(firstFcDate)} to ${escapeHtml(lastFcDate)}</strong>
                    </div>
                </div>
                <button class="btn-primary" id="fcDownloadDailyBtn">📥 Download Daily Forecast (CSV)</button>
            </div>
            <div style="margin-top:0.6rem;font-size:0.78rem;color:#666;">
                Source: <code>${escapeHtml(sourceRun)}</code> ·
                Variant: <code>${escapeHtml(sourceModel)}</code> ·
                Artifacts: <code>${escapeHtml(artifactsRoot)}</code>
            </div>
        </div>

        <div class="kpi-grid">
            ${createKpiCard({ icon: '💰', label: 'Forecasted Revenue (Base)', value: formatCurrency(baseRev, 2), sub: `${financialForecast.length} days` })}
            ${createKpiCard({ icon: '🎯', label: 'Ensemble Holdout WAPE',   value: `${ensWape.toFixed(2)}%`,  sub: '14-day holdout' })}
            ${createKpiCard({ icon: '📊', label: 'Base Net Profit',          value: formatCurrency(baseNet, 2), sub: `${baseMargin.toFixed(2)}% margin` })}
            ${createKpiCard({ icon: '🚀', label: 'Optimistic Net Profit',    value: formatCurrency(optNet, 2),  sub: `${optMargin.toFixed(2)}% margin` })}
        </div>

        ${hasScenAssum ? `
        <div class="data-banner warn" style="margin-bottom:1rem;">
            ⚠️ Net profit KPIs are <strong>illustrative scenarios</strong>
            (COGS at ${(cogsRatio * 100).toFixed(0)}% of revenue, expenses held flat at historical average),
            not forecasts of actual costs. See the P&amp;L section below for full assumptions.
        </div>` : ''}

        <div class="panel">
            <div class="panel-header">
                <div>
                    <div class="panel-title">📅 Daily Sales Forecast (${escapeHtml(firstFcDate)} – ${escapeHtml(lastFcDate)})</div>
                    <div class="panel-subtitle">Actuals vs. Weighted Ensemble${hasCI ? ' with 80% Confidence Interval' : ''}</div>
                </div>
                ${hasAnyModel ? `
                <label style="display:flex;align-items:center;gap:0.45rem;font-size:0.84rem;font-weight:600;cursor:pointer;">
                    <input type="checkbox" id="fcShowModelsToggle">
                    Show individual model lines
                </label>` : ''}
            </div>
            <div class="chart-container tall">
                <canvas id="fcDailyChart" role="img" aria-label="Daily sales forecast with confidence interval"></canvas>
            </div>
            <details style="margin-top: 1rem;">
                <summary style="cursor:pointer;font-weight:600;font-size:0.86rem;padding:0.4rem 0;">📋 View Daily Forecast Table (${financialForecast.length} days)</summary>
                <div class="table-wrapper" style="margin-top: 0.6rem; max-height: 360px; overflow-y: auto;">
                    <table class="data-table" id="fcDailyTable"></table>
                </div>
            </details>
        </div>

        <div class="charts-grid-2">
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">📊 Monthly Revenue Forecast</div>
                        <div class="panel-subtitle">Weighted Ensemble monthly totals</div>
                    </div>
                </div>
                <div class="chart-container">
                    <canvas id="fcMonthlyChart" role="img" aria-label="Monthly revenue forecast bar chart"></canvas>
                </div>
            </div>
            <div class="panel">
                <div class="panel-header">
                    <div>
                        <div class="panel-title">⛽ Fuel-wise Revenue Forecast</div>
                        <div class="panel-subtitle">Projected Petrol, Diesel &amp; CNG revenue by month</div>
                    </div>
                </div>
                <div class="chart-container">
                    <canvas id="fcFuelChart" role="img" aria-label="Fuel-wise revenue forecast by month"></canvas>
                </div>
            </div>
        </div>

        ${hasFuelShares ? `
        <div class="panel" style="margin-top:-1rem;">
            <div style="font-size:0.82rem;line-height:1.55;color:#444;">
                <strong>Fuel split uses historical proportions:</strong>
                Petrol <strong>${(petrolShare * 100).toFixed(1)}%</strong> ·
                Diesel <strong>${(dieselShare * 100).toFixed(1)}%</strong> ·
                CNG <strong>${(cngShare * 100).toFixed(1)}%</strong>
                (computed from full sales history).
                This is a proportional split of the <strong>total</strong> revenue forecast,
                <strong>not</strong> a fuel-specific model.
                For per-fuel accuracy, run separate forecasts per fuel series in the notebook.
            </div>
        </div>` : ''}

        <div class="panel">
            <div class="panel-header">
                <div>
                    <div class="panel-title">💼 Next-Quarter Profit &amp; Loss Scenarios</div>
                    <div class="panel-subtitle">Base, Optimistic, and Pessimistic projections</div>
                </div>
            </div>
            <div class="table-wrapper">
                <table class="data-table" id="fcScenarioTable"></table>
            </div>
        </div>

        ${hasScenAssum ? `
        <div class="panel" style="margin-top:-1rem;">
            <div style="font-size:0.82rem;line-height:1.65;color:#444;">
                <strong>Scenario assumptions (illustrative — not a forecast of actual costs):</strong><br>
                • <strong>COGS</strong> is estimated at <strong>${(cogsRatio * 100).toFixed(0)}% of revenue</strong>
                  (${escapeHtml(cogsSource)}).<br>
                • <strong>Expenses</strong> are fixed at the historical average
                  (₹${Math.round(avgMonthlyExp).toLocaleString('en-IN')} / month × ${monthsCount} months)
                  and do <strong>not</strong> scale with revenue.<br>
                • <strong>Revenue</strong> for each scenario is the ensemble forecast × {0.90, 1.00, 1.10}.<br>
                • <strong>Net profit = Gross profit − Expenses</strong>, so scenarios differ only in revenue level.<br>
                For a true P&amp;L, plug in actual COGS from fuel purchase records and scaled expenses.
            </div>
        </div>` : ''}

        <div class="panel">
            <div class="panel-header">
                <div>
                    <div class="panel-title">🎯 Model Evaluation &amp; WAPE (14-Day Holdout)</div>
                    <div class="panel-subtitle">Ensemble weights and holdout accuracy metrics across all models</div>
                </div>
            </div>
            <div class="table-wrapper">
                <table class="data-table" id="fcHoldoutTable"></table>
            </div>
        </div>

        ${hasDM ? `
        <div class="panel">
            <div class="panel-header">
                <div>
                    <div class="panel-title">🔬 Diebold-Mariano Test — Prophet vs ${escapeHtml(ensName)}</div>
                    <div class="panel-subtitle">Statistical test of equal forecast accuracy on the walk-forward sample (MSE loss)</div>
                </div>
            </div>
            <div class="kpi-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));">
                ${createKpiCard({ icon: '📐', label: 'DM Statistic', value: dmStatRaw.toFixed(3), sub: 'HLN-corrected' })}
                ${createKpiCard({ icon: '📊', label: 'p-value',      value: dmPRaw.toFixed(4),    sub: 'two-sided' })}
                ${createKpiCard({ icon: '⚖️', label: 'Verdict',      value: dmPRaw < 0.05 ? 'Significant' : 'Not significant', sub: 'at 5% level' })}
            </div>
            <div class="data-banner ${dmPRaw < 0.05 ? 'warn' : ''}" style="background:${dmPRaw < 0.05 ? '#fff3cd' : '#f0f9ff'};border-color:${dmPRaw < 0.05 ? '#ffc107' : '#0ea5e9'};margin-top:0.8rem;">
                ${dmPRaw < 0.05 ? `
                <strong>Significant difference</strong> (p=${dmPRaw.toFixed(4)} &lt; 0.05).
                The two forecasts differ at the 5% level.` : `
                <strong>No statistical evidence of difference</strong>
                (DM stat ${dmStatRaw.toFixed(3)}, p=${dmPRaw.toFixed(4)}).
                Prophet-alone and ${escapeHtml(ensName)} have equal forecast accuracy
                on this walk-forward sample. Prophet-alone is the simpler equivalent —
                preferred for production.`}
            </div>
        </div>` : ''}
    `;

    // ── Daily chart ────────────────────────────────────────────
    const showModelsCheckbox = document.getElementById('fcShowModelsToggle');

    function renderDailyChart() {
        const showModels = !!(showModelsCheckbox && showModelsCheckbox.checked);
        const histLabels = sales.map(r => r.Date);
        const fcLabels   = financialForecast.map(r => r.Date);
        const allLabels  = [...histLabels, ...fcLabels];

        const histSeries = [
            ...sales.map(r => toNum(r['Total Sale Amount (₹)'])),
            ...Array(fcLabels.length).fill(null)
        ];
        const ensVals   = financialForecast.map(r => toNum(r.WeightedEnsemble));
        const ensSeries = [...Array(histLabels.length).fill(null), ...ensVals];

        const datasetsList = [
            {
                label: 'Actual Daily Sales',
                data: histSeries,
                borderColor: '#000000',
                borderWidth: 2,
                pointRadius: 1.5,
                tension: 0.2
            },
            {
                label: `Weighted Ensemble (${sourceVariant})`,
                data: ensSeries,
                borderColor: '#dc2626',
                borderWidth: 2.5,
                pointRadius: 0,
                tension: 0.2
            }
        ];

        if (hasCI) {
            const upper = [...Array(histLabels.length).fill(null), ...ensVals.map(v => v + 1.28 * ensRmse)];
            const lower = [...Array(histLabels.length).fill(null), ...ensVals.map(v => Math.max(0, v - 1.28 * ensRmse))];
            datasetsList.push(
                { label: '80% CI Upper', data: upper, borderColor: 'rgba(220,38,38,0.2)', backgroundColor: 'rgba(220,38,38,0.1)', borderWidth: 1, pointRadius: 0, fill: '+1' },
                { label: '80% CI Lower', data: lower, borderColor: 'rgba(220,38,38,0.2)', borderWidth: 1, pointRadius: 0, fill: false }
            );
        }

        if (showModels && hasAnyModel) {
            availableModels.forEach(m => {
                const series = financialForecast.map(r => {
                    const v = r[m.key];
                    return Number.isFinite(parseNumOrNaN(v)) ? toNum(v) : null;
                });
                datasetsList.push({
                    label: m.key,
                    data: [...Array(histLabels.length).fill(null), ...series],
                    borderColor: m.color,
                    borderWidth: 1.5,
                    borderDash: [4, 3],
                    pointRadius: 0,
                    tension: 0.2
                });
            });
        }

        createChart('fcDailyChart', {
            type: 'line',
            data: { labels: allLabels, datasets: datasetsList },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: 'index', intersect: false },
                plugins: {
                    tooltip: {
                        filter: (item) => item.parsed.y !== null && item.parsed.y !== undefined,
                        callbacks: {
                            label: (ctx) => `${ctx.dataset.label}: ${formatCurrency(ctx.parsed.y, 2)}`
                        }
                    }
                },
                scales: {
                    x: { ticks: { maxTicksLimit: 12 } },
                    y: { ticks: { callback: v => '₹' + (v / 1000).toFixed(0) + 'k' } }
                }
            }
        });
    }

    if (showModelsCheckbox) showModelsCheckbox.addEventListener('change', renderDailyChart);
    renderDailyChart();

    // ── Daily forecast table — uses shared formatCellValue ──────
    const modelCols = availableModels.map(m => m.key);
    document.getElementById('fcDailyTable').innerHTML = `
        <thead>
            <tr>
                <th>Date</th>
                ${modelCols.map(m => `<th class="text-right">${escapeHtml(m)}</th>`).join('')}
                <th class="text-right">Weighted Ensemble (${escapeHtml(sourceVariant)})</th>
            </tr>
        </thead>
        <tbody>
            ${financialForecast.map(r => {
                const modelCells = modelCols.map(m => {
                    const v = r[m];
                    const has = Number.isFinite(parseNumOrNaN(v));
                    return `<td class="text-right">${has ? escapeHtml(formatCurrency(v, 2)) : '—'}</td>`;
                }).join('');
                return `
                    <tr>
                        <td>${escapeHtml(r.Date)}</td>
                        ${modelCells}
                        <td class="text-right"><strong>${formatCellValue(r, 'WeightedEnsemble')}</strong></td>
                    </tr>
                `;
            }).join('')}
        </tbody>
    `;

    // ── Monthly chart ──────────────────────────────────────────
    createChart('fcMonthlyChart', {
        type: 'bar',
        data: {
            labels: monthlyForecast.map(r => r.MonthLabel),
            datasets: [{
                label: 'Forecast Revenue (₹)',
                data: monthlyForecast.map(r => toNum(r.WeightedEnsemble)),
                backgroundColor: '#f97316',
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: (ctx) => `Revenue: ${formatCurrency(ctx.parsed.y, 2)}`
                    }
                }
            },
            scales: { y: { ticks: { callback: v => '₹' + (v / 100000).toFixed(1) + 'L' } } }
        }
    });

    // ── Fuel chart ─────────────────────────────────────────────
    const fuelByMonth = {};
    fuelForecast.forEach(r => {
        const raw = r.Month || r.Date || '';
        const month = toMonthKey(raw);
        if (!month) return;
        if (!fuelByMonth[month]) fuelByMonth[month] = { petrol: 0, diesel: 0, cng: 0, label: raw };
        fuelByMonth[month].petrol += toNum(r['Petrol Revenue (₹)']);
        fuelByMonth[month].diesel += toNum(r['Diesel Revenue (₹)']);
        fuelByMonth[month].cng    += toNum(r['CNG Revenue (₹)']);
    });
    const fuelMonths = Object.keys(fuelByMonth).sort();

    createChart('fcFuelChart', {
        type: 'bar',
        data: {
            labels: fuelMonths.map(m => fuelByMonth[m].label),
            datasets: [
                { label: 'Petrol', data: fuelMonths.map(m => fuelByMonth[m].petrol), backgroundColor: '#2563eb', borderRadius: 4 },
                { label: 'Diesel', data: fuelMonths.map(m => fuelByMonth[m].diesel), backgroundColor: '#ea580c', borderRadius: 4 },
                { label: 'CNG',    data: fuelMonths.map(m => fuelByMonth[m].cng),    backgroundColor: '#059669', borderRadius: 4 }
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
            scales: { y: { ticks: { callback: v => '₹' + (v / 100000).toFixed(1) + 'L' } } }
        }
    });

    // ── Scenario table — uses shared formatCellValue ───────────
    const scenarioCols = ['Scenario', 'Revenue (₹)', 'COGS (₹)', 'Expenses (₹)', 'Gross Profit (₹)', 'Net Profit (₹)', 'Net Margin %'];
    document.getElementById('fcScenarioTable').innerHTML = `
        <thead>
            <tr>
                ${scenarioCols.map(c => `<th class="${c === 'Scenario' ? '' : 'text-right'}">${escapeHtml(c)}</th>`).join('')}
            </tr>
        </thead>
        <tbody>
            ${profitScenarios.map(r => `
                <tr>
                    ${scenarioCols.map(c => {
                        const isBold = c === 'Scenario' || c === 'Net Profit (₹)';
                        const inner = c === 'Scenario'
                            ? `<strong>${escapeHtml(r[c])}</strong>`
                            : formatCellValue(r, c);
                        return `<td class="${c === 'Scenario' ? '' : 'text-right'}">${isBold && c !== 'Scenario' ? `<strong>${inner}</strong>` : inner}</td>`;
                    }).join('')}
                </tr>
            `).join('')}
        </tbody>
    `;

    // ── Holdout table — uses shared formatCellValue ────────────
    const holdoutCols = ['Model', 'Weight', 'WAPE', 'MAPE', 'MAE', 'RMSE'];
    document.getElementById('fcHoldoutTable').innerHTML = `
        <thead>
            <tr>
                ${holdoutCols.map(c => `<th class="${c === 'Model' ? '' : 'text-right'}">${escapeHtml(c)}</th>`).join('')}
            </tr>
        </thead>
        <tbody>
            ${holdoutMetrics.map(r => {
                const w = weightMap[r.Model];
                return `
                    <tr>
                        <td><strong>${escapeHtml(r.Model)}</strong></td>
                        <td class="text-right">${w !== undefined ? w.toFixed(3) : '—'}</td>
                        <td class="text-right">${toNum(r.WAPE).toFixed(2)}%</td>
                        <td class="text-right">${toNum(r.MAPE).toFixed(2)}%</td>
                        <td class="text-right">${escapeHtml(formatCurrency(r.MAE, 2))}</td>
                        <td class="text-right">${escapeHtml(formatCurrency(r.RMSE, 2))}</td>
                    </tr>
                `;
            }).join('')}
        </tbody>
    `;

    document.getElementById('fcDownloadDailyBtn').addEventListener('click', () => {
        downloadCSV(financialForecast, 'forecast_daily.csv');
    });

    return {
        getExportData: () => ({
            rows: financialForecast,
            filename: 'forecast_daily.csv'
        })
    };
}