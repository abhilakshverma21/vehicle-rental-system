/* DriveEasy - light client-side helpers (no framework). */
(function () {
  "use strict";

  // --- confirm before destructive form submits -----------------------------
  document.addEventListener("submit", function (e) {
    var form = e.target;
    var msg = form.getAttribute("data-confirm");
    if (msg && !window.confirm(msg)) {
      e.preventDefault();
    }
  });

  // --- live rental cost estimate on the vehicle details page --------------
  var quoteForm = document.querySelector("[data-quote]");
  if (quoteForm) {
    var pickup = quoteForm.querySelector('[name="pickup_datetime"]');
    var ret = quoteForm.querySelector('[name="return_datetime"]');
    var rate = parseFloat(quoteForm.getAttribute("data-rate")) || 0;
    var deposit = parseFloat(quoteForm.getAttribute("data-deposit")) || 0;
    var taxRate = parseFloat(quoteForm.getAttribute("data-tax")) || 0.18;
    var longDays = parseInt(quoteForm.getAttribute("data-long-days"), 10) || 7;
    var longDisc = parseFloat(quoteForm.getAttribute("data-long-disc")) || 0.10;
    var out = document.querySelector("[data-quote-output]");

    function money(n) { return "Rs " + n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }

    function recalc() {
      if (!pickup.value || !ret.value || !out) return;
      var a = new Date(pickup.value), b = new Date(ret.value);
      if (isNaN(a) || isNaN(b) || b <= a) { out.innerHTML = '<p class="muted">Pick valid dates to see the estimate.</p>'; return; }
      var days = Math.max(1, Math.ceil((b - a) / 86400000));
      var charge = rate * days;
      var disc = days >= longDays ? charge * longDisc : 0;
      var tax = (charge - disc) * taxRate;
      var total = charge - disc + tax;
      out.innerHTML =
        '<table class="breakdown">' +
        '<tr><td>' + days + ' day(s) &times; ' + money(rate) + '</td><td>' + money(charge) + '</td></tr>' +
        (disc ? '<tr><td>Long-rental discount</td><td>-' + money(disc) + '</td></tr>' : '') +
        '<tr><td>Tax (' + Math.round(taxRate * 100) + '%)</td><td>' + money(tax) + '</td></tr>' +
        '<tr><td>Refundable deposit</td><td>' + money(deposit) + '</td></tr>' +
        '<tr class="total"><td>Pay now</td><td>' + money(total + deposit) + '</td></tr>' +
        '</table>';
    }
    pickup.addEventListener("change", recalc);
    ret.addEventListener("change", recalc);
    recalc();
  }
})();
