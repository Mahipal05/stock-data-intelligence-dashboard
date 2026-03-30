const state = {
    companies: [],
    activeSymbol: null,
    comparisonSymbol: "",
    days: 30,
    showForecast: false,
};

const colors = {
    primary: "#d96c3f",
    primaryArea: "rgba(217, 108, 63, 0.12)",
    secondary: "#1f8a70",
    secondaryArea: "rgba(31, 138, 112, 0.12)",
    tertiary: "#405c6d",
    tertiaryArea: "rgba(64, 92, 109, 0.10)",
};

async function fetchJson(url) {
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
    }
    return response.json();
}

function formatCurrency(value) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2,
    }).format(value);
}

function formatPercent(value) {
    const sign = value > 0 ? "+" : "";
    return `${sign}${value.toFixed(2)}%`;
}

function valueClass(value) {
    return value >= 0 ? "delta-positive" : "delta-negative";
}

function companyTemplate(company) {
    return `
        <button type="button" class="company-button ${company.symbol === state.activeSymbol ? "is-selected" : ""}" data-symbol="${company.symbol}">
            <div class="company-row">
                <span class="company-symbol">${company.symbol}</span>
                <span class="${valueClass(company.latest_daily_return)}">${formatPercent(company.latest_daily_return)}</span>
            </div>
            <div class="company-row">
                <span class="company-name">${company.name}</span>
                <span>${formatCurrency(company.latest_close)}</span>
            </div>
        </button>
    `;
}

function renderCompanyList() {
    const container = document.getElementById("companyList");
    container.innerHTML = state.companies.map(companyTemplate).join("");

    container.querySelectorAll(".company-button").forEach((button) => {
        button.addEventListener("click", () => {
            state.activeSymbol = button.dataset.symbol;
            if (state.comparisonSymbol === state.activeSymbol) {
                state.comparisonSymbol = "";
            }
            renderCompanyList();
            loadActiveView();
        });
    });
}

function renderComparisonSelector() {
    const select = document.getElementById("comparisonSymbol");
    const options = ['<option value="">No comparison</option>']
        .concat(
            state.companies
                .filter((company) => company.symbol !== state.activeSymbol)
                .map((company) => `<option value="${company.symbol}" ${company.symbol === state.comparisonSymbol ? "selected" : ""}>${company.symbol} - ${company.name}</option>`)
        )
        .join("");

    select.innerHTML = options;
}

function renderSummary(summary) {
    document.getElementById("heroTitle").textContent = `${summary.company_name} (${summary.symbol})`;
    document.getElementById("heroSubtitle").textContent = `${summary.sector} - Updated ${summary.last_updated} - Custom metrics include volatility score and sentiment index.`;

    const cards = [
        ["Latest Close", formatCurrency(summary.latest_close)],
        ["Daily Return", formatPercent(summary.latest_daily_return)],
        ["52-Week Range", `${formatCurrency(summary.low_52_week)} - ${formatCurrency(summary.high_52_week)}`],
        ["Volatility Score", `${summary.volatility_score.toFixed(2)}`],
        ["Trend Score", `${formatPercent(summary.trend_score)}`],
        ["Sentiment Index", `${summary.sentiment_index.toFixed(1)} / 100`],
    ];

    document.getElementById("summaryCards").innerHTML = cards
        .map(
            ([label, value]) => `
                <div class="stat-card">
                    <span>${label}</span>
                    <strong>${value}</strong>
                </div>
            `
        )
        .join("");
}

function buildPath(points) {
    return points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x.toFixed(2)} ${point.y.toFixed(2)}`).join(" ");
}

function scaleSeries(values, width, height, padding, totalPoints) {
    const allValues = values.flatMap((series) => series.values);
    const min = Math.min(...allValues);
    const max = Math.max(...allValues);
    const range = Math.max(max - min, 1);
    const usableWidth = width - padding.left - padding.right;
    const usableHeight = height - padding.top - padding.bottom;

    return values.map((series) => ({
        ...series,
        points: series.values.map((value, index) => {
            const pointIndex = series.indices ? series.indices[index] : index;
            const x = padding.left + (usableWidth * pointIndex) / Math.max(totalPoints - 1, 1);
            const y = padding.top + usableHeight - ((value - min) / range) * usableHeight;
            return { x, y, value };
        }),
    }));
}

function renderLegend(entries) {
    const legend = document.getElementById("chartLegend");
    legend.innerHTML = entries
        .map(
            (entry) => `
                <span class="legend-item">
                    <span class="legend-swatch" style="background:${entry.color}"></span>
                    ${entry.label}
                </span>
            `
        )
        .join("");
}

function renderChart(series, labels, footnotes) {
    const svg = document.getElementById("priceChart");
    const width = 960;
    const height = 420;
    const padding = { top: 20, right: 32, bottom: 42, left: 54 };
    const scaledSeries = scaleSeries(series, width, height, padding, labels.length);
    const allValues = scaledSeries.flatMap((item) => item.values);
    const min = Math.min(...allValues);
    const max = Math.max(...allValues);

    const gridLines = Array.from({ length: 5 }, (_, index) => {
        const y = padding.top + ((height - padding.top - padding.bottom) / 4) * index;
        const value = (max - ((max - min) / 4) * index).toFixed(0);
        return `
            <line class="chart-grid-line" x1="${padding.left}" y1="${y}" x2="${width - padding.right}" y2="${y}" />
            <text class="chart-axis-text" x="10" y="${y + 4}">${value}</text>
        `;
    }).join("");

    const xLabels = [0, Math.floor(labels.length / 2), labels.length - 1]
        .filter((value, index, array) => array.indexOf(value) === index && value >= 0)
        .map((index) => {
            const x = padding.left + ((width - padding.left - padding.right) * index) / Math.max(labels.length - 1, 1);
            return `<text class="chart-axis-text" x="${x - 20}" y="${height - 10}">${labels[index]}</text>`;
        })
        .join("");

    const seriesMarkup = scaledSeries
        .map((entry) => {
            const path = buildPath(entry.points);
            const areaPath = `${path} L ${entry.points.at(-1).x.toFixed(2)} ${height - padding.bottom} L ${entry.points[0].x.toFixed(2)} ${height - padding.bottom} Z`;
            const lastPoint = entry.points.at(-1);
            return `
                <path class="chart-area" d="${areaPath}" fill="${entry.areaColor}" />
                <path class="chart-line" d="${path}" stroke="${entry.color}" />
                <circle class="chart-point" cx="${lastPoint.x.toFixed(2)}" cy="${lastPoint.y.toFixed(2)}" r="5" stroke="${entry.color}" />
            `;
        })
        .join("");

    svg.innerHTML = `
        ${gridLines}
        ${seriesMarkup}
        ${xLabels}
    `;
    renderLegend(series);
    document.getElementById("chartFootnotes").innerHTML = footnotes.map((note) => `<span class="chip">${note}</span>`).join("");
}

function renderComparisonSummary(comparePayload) {
    const container = document.getElementById("comparisonSummary");
    if (!comparePayload) {
        container.textContent = "Select a second stock to compare normalized performance and correlation.";
        return;
    }

    container.innerHTML = `
        <div class="stat-card">
            <span>Outperformer</span>
            <strong>${comparePayload.outperformer}</strong>
        </div>
        <div class="stat-card">
            <span>Correlation</span>
            <strong>${comparePayload.correlation.toFixed(2)}</strong>
        </div>
        <div class="stat-card">
            <span>${comparePayload.symbol1}</span>
            <strong class="${valueClass(comparePayload.performance[comparePayload.symbol1])}">${formatPercent(comparePayload.performance[comparePayload.symbol1])}</strong>
        </div>
        <div class="stat-card">
            <span>${comparePayload.symbol2}</span>
            <strong class="${valueClass(comparePayload.performance[comparePayload.symbol2])}">${formatPercent(comparePayload.performance[comparePayload.symbol2])}</strong>
        </div>
    `;
}

function renderMarketList(containerId, rows) {
    const container = document.getElementById(containerId);
    container.innerHTML = rows
        .map(
            (row) => `
                <div class="market-row">
                    <div>
                        <strong>${row.symbol}</strong>
                        <div>${row.company_name}</div>
                    </div>
                    <div class="${valueClass(row.total_return)}">${formatPercent(row.total_return)}</div>
                </div>
            `
        )
        .join("");
}

async function loadInsights() {
    const insights = await fetchJson(`/insights?days=${state.days}`);
    renderMarketList("topGainers", insights.top_gainers);
    renderMarketList("topLosers", insights.top_losers);
}

function buildStandardSeries(stockData, baseIndices, symbol) {
    return [
        {
            label: `${symbol} Close`,
            color: colors.primary,
            areaColor: colors.primaryArea,
            values: stockData.data.map((item) => item.close),
            indices: baseIndices,
        },
        {
            label: `${symbol} 7D MA`,
            color: colors.secondary,
            areaColor: colors.secondaryArea,
            values: stockData.data.map((item) => item.moving_average_7d),
            indices: baseIndices,
        },
    ];
}

function buildComparisonSeries(comparePayload, baseIndices) {
    return [
        {
            label: `${comparePayload.symbol1} Indexed`,
            color: colors.primary,
            areaColor: colors.primaryArea,
            values: comparePayload.series.map((item) => item[`${comparePayload.symbol1}_indexed`]),
            indices: baseIndices,
        },
        {
            label: `${comparePayload.symbol2} Indexed`,
            color: colors.tertiary,
            areaColor: colors.tertiaryArea,
            values: comparePayload.series.map((item) => item[`${comparePayload.symbol2}_indexed`]),
            indices: baseIndices,
        },
    ];
}

async function loadActiveView() {
    if (!state.activeSymbol) {
        return;
    }

    renderComparisonSelector();

    const [stockData, summary] = await Promise.all([
        fetchJson(`/data/${state.activeSymbol}?days=${state.days}`),
        fetchJson(`/summary/${state.activeSymbol}`),
    ]);

    renderSummary(summary);

    let labels = stockData.data.map((item) => item.date.slice(5));
    const baseIndices = stockData.data.map((_, index) => index);
    const footnotes = [
        `Return 30D: ${formatPercent(summary.total_return_30d)}`,
        `Volatility: ${summary.volatility_score.toFixed(2)}`,
        `Sentiment: ${summary.sentiment_index.toFixed(1)}`,
        `Avg Volume: ${Math.round(summary.average_volume_30d).toLocaleString("en-IN")}`,
    ];

    let comparePayload = null;
    let series = buildStandardSeries(stockData, baseIndices, state.activeSymbol);
    document.getElementById("chartTitle").textContent = `${state.activeSymbol} closing price trend`;

    if (state.comparisonSymbol) {
        comparePayload = await fetchJson(`/compare?symbol1=${state.activeSymbol}&symbol2=${state.comparisonSymbol}&days=${state.days}`);
        series = buildComparisonSeries(comparePayload, baseIndices);
        document.getElementById("chartTitle").textContent = `${state.activeSymbol} vs ${state.comparisonSymbol} normalized performance`;
        footnotes.push(`Correlation: ${comparePayload.correlation.toFixed(2)}`);
        footnotes.push(`Outperformer: ${comparePayload.outperformer}`);
        footnotes.push("Compare mode rebases both stocks to a shared 100-point baseline.");
    } else if (state.showForecast) {
        const forecast = await fetchJson(`/forecast/${state.activeSymbol}?history_days=${Math.max(state.days, 60)}&horizon=7`);
        labels = labels.concat(forecast.series.map((item) => item.date.slice(5)));
        series.push({
            label: `${state.activeSymbol} Forecast`,
            color: colors.tertiary,
            areaColor: "rgba(64, 92, 109, 0.08)",
            values: [stockData.data.at(-1).close].concat(forecast.series.map((item) => item.predicted_close)),
            indices: Array.from({ length: forecast.series.length + 1 }, (_, index) => (stockData.data.length - 1) + index),
        });
        footnotes.push("Forecast: linear trend projection");
    }

    renderChart(series, labels, footnotes);
    renderComparisonSummary(comparePayload);
    await loadInsights();
}

async function initialize() {
    const companyPayload = await fetchJson("/companies");
    state.companies = companyPayload.companies;
    state.activeSymbol = state.companies[0]?.symbol ?? null;
    renderCompanyList();
    renderComparisonSelector();

    document.getElementById("comparisonSymbol").addEventListener("change", (event) => {
        state.comparisonSymbol = event.target.value;
        loadActiveView();
    });

    document.getElementById("forecastToggle").addEventListener("change", (event) => {
        state.showForecast = event.target.checked;
        loadActiveView();
    });

    document.querySelectorAll("#rangeButtons .pill").forEach((button) => {
        button.addEventListener("click", () => {
            state.days = Number(button.dataset.days);
            document.querySelectorAll("#rangeButtons .pill").forEach((pill) => pill.classList.remove("is-active"));
            button.classList.add("is-active");
            loadActiveView();
        });
    });

    await loadActiveView();
}

initialize().catch((error) => {
    document.getElementById("heroTitle").textContent = "Dashboard failed to load";
    document.getElementById("heroSubtitle").textContent = error.message;
});
