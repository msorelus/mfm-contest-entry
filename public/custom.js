/* MFM Churn Risk Orchestrator — Runtime UI */
(function () {
  document.title = "Churn Risk Orchestrator";

  // Custom favicon
  var link = document.querySelector("link[rel~='icon']");
  if (link) { link.href = "/public/favicon.svg"; }
  else {
    link = document.createElement("link");
    link.rel = "icon"; link.type = "image/svg+xml";
    link.href = "/public/favicon.svg";
    document.head.appendChild(link);
  }

  // --- Find scroll container ---
  function getScrollContainer() {
    var candidates = document.querySelectorAll(".overflow-y-auto.flex-grow");
    for (var i = 0; i < candidates.length; i++) {
      if (candidates[i].clientHeight > 100) return candidates[i];
    }
    return null;
  }

  function scrollToBottom() {
    var c = getScrollContainer();
    if (c) {
      c.scrollTop = c.scrollHeight;
      // Also scroll the last step/message into view as a backup
      var steps = c.querySelectorAll(".step");
      if (steps.length > 0) {
        steps[steps.length - 1].scrollIntoView({ behavior: "smooth", block: "end" });
      }
    }
  }

  // --- Always scroll to bottom on ANY content change ---
  function startObserver() {
    var c = getScrollContainer();
    if (!c) { setTimeout(startObserver, 500); return; }

    new MutationObserver(function () {
      // Pause auto-scroll when action buttons are waiting for user input
      var hasActions = c.querySelectorAll("button").length > 0 &&
        (c.innerHTML.includes("Approve") || c.innerHTML.includes("Revise"));
      if (!hasActions) {
        scrollToBottom();
      }
    }).observe(c, { childList: true, subtree: true, characterData: true });
  }

  // Also poll as backup (skip when action buttons visible)
  var lastHeight = 0;
  setInterval(function () {
    var c = getScrollContainer();
    if (!c) return;
    var hasActions = c.innerHTML.includes("Approve") || c.innerHTML.includes("Revise");
    if (!hasActions && c.scrollHeight !== lastHeight) {
      lastHeight = c.scrollHeight;
      scrollToBottom();
    }
  }, 300);

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { setTimeout(startObserver, 1500); });
  } else {
    setTimeout(startObserver, 1500);
  }
})();
