// Filter by doctor from the URL, e.g. /appointments#Dr Mary Byrne
var doctor = decodeURIComponent(location.hash.slice(1));
if (doctor) {
  // FIX: textContent treats the URL text as plain text, never as HTML
  document.getElementById("filter").textContent = "Showing appointments with: " + doctor;
  document.querySelectorAll(".appt").forEach(function (p) {
    p.style.display = p.dataset.doctor === doctor ? "" : "none";
  });
}
