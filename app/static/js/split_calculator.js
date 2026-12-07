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
      if (Math.abs(diff) <= 0.01 && total > 0) {
        summaryEl.className = "bb-split-validation-banner valid";
        summaryEl.textContent = `Custom amounts match total ₹${total.toFixed(2)}.`;
      } else {
        summaryEl.className = "bb-split-validation-banner invalid";
        summaryEl.textContent = `Entered ₹${sum.toFixed(2)} of ₹${total.toFixed(2)} (Remaining: ₹${diff.toFixed(2)})`;
      }
    } else {
      const pctSum = people.reduce((acc, p) => acc + (parseFloat(p.val || "0") || 0), 0);
      const rem = 100 - pctSum;
      if (Math.abs(rem) <= 0.01) {
        summaryEl.className = "bb-split-validation-banner valid";
        summaryEl.textContent = `Percentages add up to 100.00% (₹${total.toFixed(2)}).`;
      } else {
        summaryEl.className = "bb-split-validation-banner invalid";
        summaryEl.textContent = `Percentages total ${pctSum.toFixed(2)}% (Remaining: ${rem.toFixed(2)}%)`;
      }
    }

    if (applyLink) {
      applyLink.href = `/expenses/add?amount=${encodeURIComponent(total.toFixed(2))}&split_type=${encodeURIComponent(mode)}`;
    }

    rowsBody.querySelectorAll(".calc-name-input").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        people[parseInt(e.target.dataset.idx, 10)].name = e.target.value;
      });
    });
    rowsBody.querySelectorAll(".calc-val-input").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        people[parseInt(e.target.dataset.idx, 10)].val = e.target.value;
        // Update totals without losing focus
        const modeNow = modeSelect.value;
        const totNow = parseFloat(totalInput.value || "0") || 0;
        const tr = e.target.closest("tr");
        const val = parseFloat(e.target.value || "0") || 0;
        const share = modeNow === "custom" ? val : (totNow * val) / 100;
        tr.lastElementChild.textContent = `₹${share.toFixed(2)}`;
        if (modeNow === "custom") {
          const sum = people.reduce((acc, p) => acc + (parseFloat(p.val || "0") || 0), 0);
          const diff = totNow - sum;
          summaryEl.className = `bb-split-validation-banner ${Math.abs(diff) <= 0.01 && totNow > 0 ? "valid" : "invalid"}`;
          summaryEl.textContent = Math.abs(diff) <= 0.01 && totNow > 0
            ? `Custom amounts match total ₹${totNow.toFixed(2)}.`
            : `Entered ₹${sum.toFixed(2)} of ₹${totNow.toFixed(2)} (Remaining: ₹${diff.toFixed(2)})`;
        } else {
          const pctSum = people.reduce((acc, p) => acc + (parseFloat(p.val || "0") || 0), 0);
          const rem = 100 - pctSum;
          summaryEl.className = `bb-split-validation-banner ${Math.abs(rem) <= 0.01 ? "valid" : "invalid"}`;
          summaryEl.textContent = Math.abs(rem) <= 0.01
            ? `Percentages add up to 100.00% (₹${totNow.toFixed(2)}).`
            : `Percentages total ${pctSum.toFixed(2)}% (Remaining: ${rem.toFixed(2)}%)`;
        }
      });
    });
  }

  totalInput.addEventListener("input", render);
  modeSelect.addEventListener("change", render);
  countInput.addEventListener("change", () => {
    syncPeopleCount(countInput.value);
    render();
  });

  render();
});
