// Small behaviours shared by every page. htmx itself is configured in base.html.
(function () {
  "use strict";

  // After htmx swaps a new page in, move keyboard and screen-reader focus to its content,
  // as a full page load would.
  document.addEventListener("htmx:afterSettle", function (event) {
    if (!event.detail.boosted) return;
    var main = document.getElementById("main");
    if (main) main.focus({ preventScroll: true });
  });

  // Messages ("Request approved", ...) leave on their own after a few seconds.
  function scheduleMessages(root) {
    root.querySelectorAll("[data-autodismiss]").forEach(function (message) {
      window.setTimeout(function () {
        message.classList.add("opacity-0", "-translate-y-1");
        window.setTimeout(function () {
          message.remove();
        }, 200);
      }, 5000);
    });
  }
  document.addEventListener("DOMContentLoaded", function () {
    scheduleMessages(document);
  });
  document.addEventListener("htmx:afterSettle", function (event) {
    scheduleMessages(event.detail.elt);
  });
})();
