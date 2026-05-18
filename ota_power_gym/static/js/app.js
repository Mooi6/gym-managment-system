(function () {
  function parseDate(value) {
    if (!value) return null;
    const parts = value.split('-').map(Number);
    if (parts.length !== 3) return null;
    return new Date(parts[0], parts[1] - 1, parts[2]);
  }

  function formatDate(date) {
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, '0');
    const d = String(date.getDate()).padStart(2, '0');
    return y + '-' + m + '-' + d;
  }

  function setupPlanAutofill() {
    const planSelect = document.getElementById('id_plan');
    const priceInput = document.getElementById('id_price');
    const startInput = document.getElementById('id_start_date');
    const endInput = document.getElementById('id_end_date');

    if (!planSelect || !priceInput || !startInput || !endInput) return;

    function refreshFromPlan() {
      const planId = planSelect.value;
      if (!planId) return;

      fetch('/api/plans/' + planId + '/')
        .then(function (r) { return r.json(); })
        .then(function (data) {
          priceInput.value = data.price;
          const startDate = parseDate(startInput.value);
          if (!startDate) return;
          const endDate = new Date(startDate);
          endDate.setDate(endDate.getDate() + Number(data.duration_days) - 1);
          endInput.value = formatDate(endDate);
        })
        .catch(function () {
          console.log('Could not auto-load plan details.');
        });
    }

    planSelect.addEventListener('change', refreshFromPlan);
    startInput.addEventListener('change', refreshFromPlan);
  }

  setupPlanAutofill();
})();
