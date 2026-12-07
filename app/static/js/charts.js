document.addEventListener("DOMContentLoaded", () => {
  if (typeof Chart === "undefined") return;

  // Warm organic palette (forest pine, terracotta, ochre gold, sage, warm taupe, plum-clay) - zero blue
  const WARM_PALETTE = [
    "#1B6B50",
    "#C9643B",
    "#D49A2A",
    "#4A7C59",
    "#8E6B3A",
    "#9E4B3B",
    "#6B705C",
    "#B07D4F",
  ];

  const monthlyEl = document.getElementById("monthlyExpenseChart");
  if (monthlyEl) {
    const labels = JSON.parse(monthlyEl.dataset.labels || "[]");
    const values = JSON.parse(monthlyEl.dataset.values || "[]");
    new Chart(monthlyEl, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Monthly Expenses",
            data: values,
            backgroundColor: "rgba(27, 107, 80, 0.85)",
            borderColor: "#1B6B50",
            borderWidth: 1,
            borderRadius: 8,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: "#EDE8DE" } },
        },
      },
    });
  }

  const categoryEl = document.getElementById("categorySpendingChart");
  if (categoryEl) {
    const labels = JSON.parse(categoryEl.dataset.labels || "[]");
    const values = JSON.parse(categoryEl.dataset.values || "[]");
    new Chart(categoryEl, {
      type: "doughnut",
      data: {
        labels,
        datasets: [
          {
            data: values,
            backgroundColor: WARM_PALETTE,
            borderColor: "#FFFFFF",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { boxWidth: 12, padding: 14 } },
        },
        cutout: "62%",
      },
    });
  }

  const groupEl = document.getElementById("groupSpendingChart");
  if (groupEl) {
    const labels = JSON.parse(groupEl.dataset.labels || "[]");
    const values = JSON.parse(groupEl.dataset.values || "[]");
    new Chart(groupEl, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Group Spending",
            data: values,
            backgroundColor: "rgba(201, 100, 59, 0.85)",
            borderColor: "#C9643B",
            borderWidth: 1,
            borderRadius: 8,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { beginAtZero: true, grid: { color: "#EDE8DE" } },
          y: { grid: { display: false } },
        },
      },
    });
  }
});
