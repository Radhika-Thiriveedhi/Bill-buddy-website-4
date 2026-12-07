document.addEventListener("DOMContentLoaded", () => {
  const filterInput = document.getElementById("balanceSearchInput");
  if (!filterInput) return;

  filterInput.addEventListener("input", () => {
    const q = filterInput.value.trim().toLowerCase();
