// Shared behaviour: animate score rings and progress bars once the page is ready.
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("[data-ring]").forEach(function (el) {
    el.style.setProperty("--p", el.dataset.ring);
  });
  document.querySelectorAll(".progress-bar[data-width]").forEach(function (bar) {
    requestAnimationFrame(function () { bar.style.width = bar.dataset.width + "%"; });
  });
});
