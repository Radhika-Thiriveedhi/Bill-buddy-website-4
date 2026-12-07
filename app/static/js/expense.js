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
