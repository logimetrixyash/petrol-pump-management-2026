export function toNum(val) {
    if (val === null || val === undefined || val === '') return 0;
    if (typeof val === 'number') return Number.isFinite(val) ? val : 0;
    const cleaned = String(val).replace(/[₹,\s]/g, '');
    const num = Number(cleaned);
    return Number.isFinite(num) ? num : 0;
}

export function formatCurrency(val, decimals = 0) {
    const num = toNum(val);
    return '₹' + num.toLocaleString('en-IN', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    });
}

export function formatNumber(val, decimals = 2) {
    const num = toNum(val);
    return num.toLocaleString('en-IN', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    });
}

export function sumBy(arr, key) {
    return arr.reduce((acc, row) => acc + toNum(row[key]), 0);
}

export function escapeHtml(str) {
    return String(str ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

export function isCurrencyHeader(h) {
    const s = String(h);
    return s.includes('₹') || /(amount|revenue|profit|cost|price)/i.test(s);
}

export function createKpiCard({ icon, label, value, sub = '' }) {
    return `
        <div class="metric-card">
            <div class="card-top">
                <div class="card-icon-title">
                    <div class="card-icon">${icon}</div>
                    <span class="card-label">${escapeHtml(label)}</span>
                </div>
            </div>
            <div class="card-value">${value}</div>
            ${sub ? `<div class="card-sub">${escapeHtml(sub)}</div>` : ''}
        </div>
    `;
}

export function downloadCSV(rows, filename = 'export.csv') {
    if (!rows || !rows.length) return;
    const headers = Object.keys(rows[0]);
    const escapeCell = (v) => {
        const s = String(v ?? '');
        return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
    };
    const csv = [
        headers.map(escapeCell).join(','),
        ...rows.map(r => headers.map(h => escapeCell(r[h])).join(','))
    ].join('\n');

    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
}

/* ---------------------------------------------------------------
 * Shared cell-formatting helpers (used by all table renderers)
 * ------------------------------------------------------------- */

// Text-only columns — never formatted as currency or numbers.
// Covers the identifiers and labels that appear in the CSVs.
export const TEXT_COLUMN_RE = /(^|_|\s)(date|day|category|name|type|particulars|metric|description|id|fuel|label|item|scenario|model|status|mode|run|variant|selection)(\s|_|$)/i;

const CURRENCY_HEADER_RE = /(₹|amount|revenue|profit|cost|price|sales|expense|purchase|balance|collection|wage|salary)/i;

const CURRENCY_METRIC_RE = /(revenue|profit(?!\s*margin)|cost(?!\s*of\s*sales\s*volume)|expense(?!.*\bper\b)|purchase\s*cost|sales\s*amount|amount|price|wage|salary|balance|collection|difference|sales)/i;

const NON_CURRENCY_METRIC_RE = /(quantity|volume|litre|liter|litres|liters|\bkg\b|kilogram|count|number|days|hours|\brate\b|per\s*unit|per\s*litre|per\s*kg|%|percent|margin)/i;

const PERCENT_RE = /(%|percent|pct|margin\s*%|percentage)/i;

/**
 * Decide whether a (row, header) cell should render as currency.
 * Percent wins over everything; then text columns; then non-currency
 * metric labels; then header-based and label-based positive matches.
 */
export function shouldFormatAsCurrency(row, header) {
    const h = String(header ?? '');

    if (TEXT_COLUMN_RE.test(h)) return false;

    const label = String(
        row?.Metric || row?.Particulars || row?.Name || row?.Category || row?.Description || ''
    );

    if (PERCENT_RE.test(h) || PERCENT_RE.test(label)) return false;
    if (NON_CURRENCY_METRIC_RE.test(label)) return false;

    if (isCurrencyHeader(h) || CURRENCY_HEADER_RE.test(h)) return true;

    const generic = /^(value|amount|total|result|number)$/i.test(h);
    if (generic && label && CURRENCY_METRIC_RE.test(label)) return true;

    return false;
}

/**
 * Render a single cell's value with the appropriate format.
 * Returns an HTML-escaped string — safe for direct interpolation.
 *
 * Rules (in order):
 *   1. Text columns → plain text
 *   2. Percent columns → "12.34%"
 *   3. Currency columns → "₹1,234.56"
 *   4. Numeric cells → "1,234.56"
 *   5. Everything else → plain text
 */
export function formatCellValue(row, header) {
    const h = String(header ?? '');
    const v = row[h];

    if (v === '' || v === null || v === undefined) return '';

    // 1. Text columns — pass through untouched
    if (TEXT_COLUMN_RE.test(h)) {
        return escapeHtml(String(v));
    }

    const label = String(
        row.Metric || row.Particulars || row.Name || row.Category || row.Description || ''
    );

    // 2. Percent
    if (PERCENT_RE.test(h) || PERCENT_RE.test(label)) {
        const n = toNum(v);
        if (Number.isFinite(n)) {
            return escapeHtml(n.toFixed(2) + '%');
        }
    }

    // 3. Currency
    if (shouldFormatAsCurrency(row, h)) {
        const n = toNum(v);
        if (Number.isFinite(n)) {
            return escapeHtml(formatCurrency(n, 2));
        }
    }

    // 4. Numeric but not currency
    const raw = String(v).replace(/[₹,\s]/g, '');
    if (raw !== '' && !isNaN(Number(raw))) {
        return escapeHtml(Number(raw).toFixed(2));
    }

    // 5. Everything else
    return escapeHtml(String(v));
}