document.addEventListener("DOMContentLoaded", () => {
  const canvas = document.getElementById("dashboardTrendChart");
  if (!canvas || typeof Chart === "undefined") return;

  const labels = JSON.parse(canvas.dataset.labels || "[]");
  const values = JSON.parse(canvas.dataset.values || "[]");

  if (!labels.length) return;

  new Chart(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Group Spending",
          data: values,
          backgroundColor: "rgba(27, 107, 80, 0.85)",
          borderColor: "#1B6B50",
          borderWidth: 1,
          borderRadius: 8,
          maxBarThickness: 42,
