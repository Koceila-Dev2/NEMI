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

  // Confirmation dialogs: [data-dialog-open="<id>"] opens one, [data-dialog-close] closes it.
  document.addEventListener("click", function (event) {
    var opener = event.target.closest("[data-dialog-open]");
    if (opener) {
      var dialog = document.getElementById(opener.getAttribute("data-dialog-open"));
      if (dialog && typeof dialog.showModal === "function") dialog.showModal();
      return;
    }
    var closer = event.target.closest("[data-dialog-close]");
    if (closer && closer.closest("dialog")) closer.closest("dialog").close();
  });

  // Dashboard: a request that was not on the board before the last refresh glows once.
  var seenRequests = null;
  function requestIds(root) {
    var ids = new Set();
    root.querySelectorAll("[data-request-id]").forEach(function (row) {
      ids.add(row.getAttribute("data-request-id"));
    });
    return ids;
  }
  function markNewRequests(board) {
    var ids = requestIds(board);
    if (seenRequests) {
      board.querySelectorAll("[data-request-id]").forEach(function (row) {
        if (!seenRequests.has(row.getAttribute("data-request-id"))) row.classList.add("row-new");
      });
    }
    seenRequests = ids;
  }
  document.addEventListener("DOMContentLoaded", function () {
    var board = document.getElementById("board");
    if (board) markNewRequests(board);
  });
  document.addEventListener("htmx:afterSettle", function (event) {
    var board = document.getElementById("board");
    if (!board) {
      seenRequests = null;
      return;
    }
    // A boosted page change brings a fresh board: remember it without highlighting.
    if (event.detail.boosted) seenRequests = null;
    if (event.detail.elt === board || event.detail.boosted) markNewRequests(board);
  });
})();
