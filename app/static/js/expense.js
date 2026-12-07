document.addEventListener("DOMContentLoaded", () => {
  const splitSelect = document.getElementById("splitTypeSelect");
  const splitTabs = document.querySelectorAll("[data-split-tab]");
  const amountInput = document.getElementById("expenseAmountInput");
  const rateInput = document.getElementById("exchangeRateInput");
  const currencySelect = document.getElementById("currencySelect");
  const baseCurrencyEl = document.getElementById("groupBaseCurrency");
  const statusBanner = document.getElementById("splitValidationBanner");
  const groupSelect = document.getElementById("expenseGroupSelect");
  const paidBySelect = document.getElementById("paidBySelect");
  const categorySelect = document.getElementById("categorySelect");
  const participantsContainer = document.getElementById("splitParticipantsContainer");
  const recurringCheckbox = document.getElementById("isRecurringCheck");
  const recurringBox = document.getElementById("recurringIntervalWrap");
  const rateWrap = document.getElementById("exchangeRateWrap");

  const defaultRates = window.BILLBUDDY_DEFAULT_RATES || {};

  function getConvertedTotal() {
    const rawAmt = parseFloat(amountInput?.value || "0") || 0;
    const baseCur = baseCurrencyEl?.dataset.currency || "INR";
    const chosenCur = currencySelect?.value || baseCur;
    const rate = chosenCur === baseCur ? 1 : parseFloat(rateInput?.value || "1") || 1;
    return rawAmt * rate;
  }

  function updateCurrencyVisibility() {
    if (!currencySelect || !baseCurrencyEl || !rateWrap) return;
    const baseCur = baseCurrencyEl.dataset.currency || "INR";
    const chosenCur = currencySelect.value;
    if (chosenCur === baseCur) {
      rateWrap.classList.add("d-none");
      if (rateInput) rateInput.value = "1.0000";
    } else {
      rateWrap.classList.remove("d-none");
      if (rateInput && (!rateInput.value || parseFloat(rateInput.value) === 1) && baseCur === "INR" && defaultRates[chosenCur]) {
        rateInput.value = defaultRates[chosenCur];
      }
    }
    recalculateSplitPreview();
  }

  function updateRecurringVisibility() {
    if (!recurringCheckbox || !recurringBox) return;
    recurringBox.classList.toggle("d-none", !recurringCheckbox.checked);
  }

  function setSplitMode(mode) {
    if (splitSelect) splitSelect.value = mode;
    splitTabs.forEach((tab) => {
      tab.classList.toggle("active", tab.dataset.splitTab === mode);
    });
    document.querySelectorAll(".split-equal-col").forEach((el) => el.classList.toggle("d-none", mode !== "equal"));
    document.querySelectorAll(".split-custom-col").forEach((el) => el.classList.toggle("d-none", mode !== "custom"));
    document.querySelectorAll(".split-pct-col").forEach((el) => el.classList.toggle("d-none", mode !== "percentage"));
    recalculateSplitPreview();
  }

  function recalculateSplitPreview() {
    if (!statusBanner || !splitSelect) return;
    const mode = splitSelect.value || "equal";
    const total = getConvertedTotal();

    if (mode === "equal") {
      const checked = Array.from(document.querySelectorAll(".participant-check:checked"));
      const count = checked.length;
      const perPerson = count > 0 ? total / count : 0;
      document.querySelectorAll(".equal-share-preview").forEach((el) => {
        const uid = el.dataset.uid;
        const cb = document.querySelector(`.participant-check[value="${uid}"]`);
        el.textContent = cb && cb.checked ? perPerson.toFixed(2) : "0.00";
      });
      if (count === 0) {
        statusBanner.className = "bb-split-validation-banner invalid";
        statusBanner.textContent = "Select at least one member to split this expense.";
      } else {
        statusBanner.className = "bb-split-validation-banner valid";
        statusBanner.textContent = `Equal split across ${count} member(s): ${perPerson.toFixed(2)} each (Total ${total.toFixed(2)}).`;
      }
    } else if (mode === "custom") {
      let sum = 0;
      document.querySelectorAll(".custom-share-input").forEach((inp) => {
        sum += parseFloat(inp.value || "0") || 0;
      });
      const diff = total - sum;
      if (Math.abs(diff) <= 0.01 && total > 0) {
        statusBanner.className = "bb-split-validation-banner valid";
        statusBanner.textContent = `Custom shares match total (${sum.toFixed(2)} / ${total.toFixed(2)}).`;
      } else {
        statusBanner.className = "bb-split-validation-banner invalid";
        statusBanner.textContent = `Entered ${sum.toFixed(2)} of ${total.toFixed(2)} — remaining: ${diff.toFixed(2)}.`;
      }
    } else if (mode === "percentage") {
      let pctSum = 0;
      document.querySelectorAll(".pct-share-input").forEach((inp) => {
        const val = parseFloat(inp.value || "0") || 0;
        pctSum += val;
        const uid = inp.dataset.uid;
        const preview = document.querySelector(`.pct-amount-preview[data-uid="${uid}"]`);
        if (preview) preview.textContent = ((total * val) / 100).toFixed(2);
      });
      const rem = 100 - pctSum;
      if (Math.abs(rem) <= 0.01) {
        statusBanner.className = "bb-split-validation-banner valid";
        statusBanner.textContent = `Percentages total 100.00% (Total ${total.toFixed(2)}).`;
      } else {
        statusBanner.className = "bb-split-validation-banner invalid";
        statusBanner.textContent = `Percentages total ${pctSum.toFixed(2)}% — remaining: ${rem.toFixed(2)}%.`;
      }
    }
  }

  function renderMembersRows(members) {
    if (!participantsContainer) return;
    participantsContainer.innerHTML = members
      .map(
        (m) => `
      <div class="bb-split-row">
        <div class="d-flex align-items-center gap-2">
          <input class="form-check-input participant-check" type="checkbox" name="participants" value="${m.id}" id="part_${m.id}" checked>
          <label class="form-check-label fw-semibold" for="part_${m.id}">${m.name}</label>
        </div>
        <div class="split-equal-col text-end num-tabular">
          <span class="small text-muted">Share: </span>
          <strong class="equal-share-preview" data-uid="${m.id}">0.00</strong>
        </div>
        <div class="split-custom-col d-none" style="width: 140px;">
          <input type="number" step="0.01" min="0" class="form-control form-control-sm custom-share-input num-tabular" name="custom_amount_${m.id}" placeholder="0.00">
        </div>
        <div class="split-pct-col d-none d-flex align-items-center gap-2">
          <input type="number" step="0.01" min="0" max="100" class="form-control form-control-sm pct-share-input num-tabular" style="width: 90px;" data-uid="${m.id}" name="percentage_${m.id}" placeholder="0">
          <span class="small text-muted">% (<span class="pct-amount-preview num-tabular" data-uid="${m.id}">0.00</span>)</span>
        </div>
      </div>`
      )
      .join("");
    bindRowListeners();
    setSplitMode(splitSelect?.value || "equal");
  }

  function bindRowListeners() {
    document.querySelectorAll(".participant-check, .custom-share-input, .pct-share-input").forEach((el) => {
      el.addEventListener("input", recalculateSplitPreview);
      el.addEventListener("change", recalculateSplitPreview);
    });
  }

  if (groupSelect && groupSelect.tagName === "SELECT") {
    groupSelect.addEventListener("change", async () => {
      const gid = groupSelect.value;
      try {
        const res = await fetch(`/expenses/api/group/${gid}/members`);
        if (!res.ok) return;
        const data = await res.json();
        if (baseCurrencyEl) {
          baseCurrencyEl.dataset.currency = data.currency;
          baseCurrencyEl.textContent = data.currency;
        }
        if (currencySelect) currencySelect.value = data.currency;
        if (paidBySelect) {
          paidBySelect.innerHTML = data.members
            .map((m) => `<option value="${m.id}">${m.name}</option>`)
            .join("");
        }
        if (categorySelect) {
          categorySelect.innerHTML =
            `<option value="0">General / Uncategorized</option>` +
            data.categories.map((c) => `<option value="${c.id}">${c.name}</option>`).join("");
        }
        renderMembersRows(data.members);
        updateCurrencyVisibility();
      } catch (err) {
        console.error(err);
      }
    });
  }

  splitTabs.forEach((tab) => {
    tab.addEventListener("click", () => setSplitMode(tab.dataset.splitTab));
  });
  if (splitSelect) {
    splitSelect.addEventListener("change", () => setSplitMode(splitSelect.value));
  }
  if (amountInput) amountInput.addEventListener("input", recalculateSplitPreview);
  if (rateInput) rateInput.addEventListener("input", recalculateSplitPreview);
  if (currencySelect) currencySelect.addEventListener("change", updateCurrencyVisibility);
  if (recurringCheckbox) recurringCheckbox.addEventListener("change", updateRecurringVisibility);

  bindRowListeners();
  updateCurrencyVisibility();
  updateRecurringVisibility();
  if (splitSelect) setSplitMode(splitSelect.value || "equal");
});
