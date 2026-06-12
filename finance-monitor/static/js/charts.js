/**
 * Chart helper functions built on Chart.js (loaded via CDN in index.html).
 */

let _spendingChart = null;

function renderSpendingChart(canvasId, byCategoryData) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  const labels = Object.keys(byCategoryData);
  const values = Object.values(byCategoryData);

  const palette = [
    "#4f8cff", "#34c38f", "#f7b84b", "#f06548", "#7a6ff0",
    "#3eb8d6", "#d6736e", "#9fd674", "#c084fc", "#fb923c",
  ];

  const colors = labels.map((_, i) => palette[i % palette.length]);

  if (_spendingChart) {
    _spendingChart.destroy();
  }

  if (!labels.length) {
    return;
  }

  _spendingChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors,
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true,
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: "#e6e8eb", boxWidth: 12, font: { size: 11 } },
        },
      },
    },
  });
}
