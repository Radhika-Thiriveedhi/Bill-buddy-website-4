document.addEventListener("DOMContentLoaded", () => {
  const filterInput = document.getElementById("balanceSearchInput");
  if (!filterInput) return;

  filterInput.addEventListener("input", () => {
    const q = filterInput.value.trim().toLowerCase();
    document.querySelectorAll("[data-balance-row]").forEach((row) => {
      const text = row.textContent.toLowerCase();
      row.classList.toggle("d-none", q && !text.includes(q));
    });
  });
});
