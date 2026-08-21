document.addEventListener("DOMContentLoaded", function () {
  // Auto-dismiss flash messages after a few seconds
  document.querySelectorAll(".flash").forEach(function (el) {
    setTimeout(function () {
      el.style.transition = "opacity 0.4s ease";
      el.style.opacity = "0";
      setTimeout(function () { el.remove(); }, 400);
    }, 5000);
  });

  // Booking form: keep check-out date after check-in, and no past dates
  var checkIn = document.getElementById("check-in-date");
  var checkOut = document.getElementById("check-out-date");

  if (checkIn && checkOut) {
    var today = new Date().toISOString().split("T")[0];
    checkIn.min = today;

    checkIn.addEventListener("change", function () {
      checkOut.min = checkIn.value;
      if (checkOut.value && checkOut.value <= checkIn.value) {
        checkOut.value = "";
      }
    });
  }
});
