document.addEventListener("DOMContentLoaded", () => {
  const calcRoot = document.getElementById("splitCalculatorApp");
  if (!calcRoot) return;

  const totalInput = document.getElementById("calcTotalAmount");
  const modeSelect = document.getElementById("calcSplitMode");
  const countInput = document.getElementById("calcPeopleCount");
  const rowsBody = document.getElementById("calcRowsBody");
  const summaryEl = document.getElementById("calcSummaryBanner");
  const applyLink = document.getElementById("calcApplyExpenseBtn");

  let people = [
    { name: "Person A", val: "" },
    { name: "Person B", val: "" },
    { name: "Person C", val: "" },
  ];

  function syncPeopleCount(n) {
    const target = Math.max(2, Math.min(20, parseInt(n, 10) || 2));
    while (people.length < target) {
      const letter = String.fromCharCode(65 + (people.length % 26));
      people.push({ name: `Person ${letter}`, val: "" });
    }
    if (people.length > target) {
      people = people.slice(0, target);
    }
  }

  function render() {
    const mode = modeSelect.value;
    const total = parseFloat(totalInput.value || "0") || 0;

    rowsBody.innerHTML = people
      .map((p, idx) => {
        let inputHtml = "";
        let shareText = "0.00";
        if (mode === "equal") {
          const share = people.length > 0 ? total / people.length : 0;
          shareText = share.toFixed(2);
          inputHtml = `<span class="text-muted small">Equal share (${(100 / people.length).toFixed(1)}%)</span>`;
        } else if (mode === "custom") {
          const v = parseFloat(p.val || "0") || 0;
          shareText = v.toFixed(2);
          inputHtml = `<input type="number" step="0.01" min="0" class="form-control form-control-sm calc-val-input num-tabular" data-idx="${idx}" value="${p.val}" placeholder="Amount">`;
        } else {
          const pct = parseFloat(p.val || "0") || 0;
          shareText = ((total * pct) / 100).toFixed(2);
          inputHtml = `<div class="input-group input-group-sm"><input type="number" step="0.01" min="0" max="100" class="form-control calc-val-input num-tabular" data-idx="${idx}" value="${p.val}" placeholder="0"><span class="input-group-text">%</span></div>`;
        }
        return `
          <tr>
            <td><input type="text" class="form-control form-control-sm calc-name-input" data-idx="${idx}" value="${p.name}"></td>
            <td>${inputHtml}</td>
            <td class="text-end fw-bold num-tabular">₹${shareText}</td>
          </tr>
        `;
      })
      .join("");

    if (mode === "equal") {
      summaryEl.className = "bb-split-validation-banner valid";
      summaryEl.textContent = `Each of ${people.length} people pays ₹${(total / people.length).toFixed(2)}.`;
    } else if (mode === "custom") {
      const sum = people.reduce((acc, p) => acc + (parseFloat(p.val || "0") || 0), 0);
      const diff = total - sum;
