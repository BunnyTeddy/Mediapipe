/**
 * charts.js — Real-time Angle Chart (Chart.js)
 * ==============================================
 * Creates and manages the joint angle line chart.
 * Colors adapted to the bright teal/coral theme.
 */

let angleChart;
const MAX_CHART_POINTS = 50;
const chartData = {
    labels: [],
    datasets: [{
        label: 'Joint Angle (°)',
        data: [],
        borderColor: '#00BFA6',
        backgroundColor: 'rgba(0, 191, 166, 0.08)',
        borderWidth: 2.5,
        pointBackgroundColor: '#00BFA6',
        pointBorderColor: '#fff',
        pointBorderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 5,
        fill: true,
        tension: 0.4,
    }]
};

/**
 * Initialize the Chart.js angle chart.
 */
function initChart() {
    const ctx = document.getElementById('angleChart');
    if (!ctx) return;

    angleChart = new Chart(ctx, {
        type: 'line',
        data: chartData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                intersect: false,
                mode: 'index',
            },
            plugins: {
                legend: {
                    display: false,
                },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.9)',
                    titleColor: '#fff',
                    bodyColor: '#94a3b8',
                    borderColor: 'rgba(0, 191, 166, 0.3)',
                    borderWidth: 1,
                    padding: 12,
                    cornerRadius: 8,
                    titleFont: { weight: '700', size: 13 },
                    bodyFont: { size: 12 },
                    displayColors: false,
                    callbacks: {
                        title: (items) => `Time: ${items[0].label}`,
                        label: (item) => `Angle: ${item.parsed.y.toFixed(1)}°`
                    }
                }
            },
            scales: {
                x: {
                    display: true,
                    grid: {
                        display: false,
                    },
                    ticks: {
                        color: '#94a3b8',
                        font: { size: 10, weight: '500' },
                        maxTicksLimit: 8,
                        maxRotation: 0,
                    },
                    border: { display: false },
                },
                y: {
                    display: true,
                    min: 0,
                    max: 180,
                    grid: {
                        color: 'rgba(148, 163, 184, 0.1)',
                    },
                    ticks: {
                        color: '#94a3b8',
                        font: { size: 10, weight: '500' },
                        stepSize: 45,
                        callback: (v) => v + '°',
                    },
                    border: { display: false },
                }
            },
            animation: {
                duration: 300,
            }
        }
    });
}

/**
 * Add a new data point to the chart.
 * @param {string} label - The x-axis label (time string)
 * @param {number} angle - The angle value to plot
 */
function addChartPoint(label, angle) {
    if (!angleChart) return;

    chartData.labels.push(label);
    chartData.datasets[0].data.push(angle);

    // Keep chart data within limits
    if (chartData.labels.length > MAX_CHART_POINTS) {
        chartData.labels.shift();
        chartData.datasets[0].data.shift();
    }

    angleChart.update('none'); // fast update without animation
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', initChart);
