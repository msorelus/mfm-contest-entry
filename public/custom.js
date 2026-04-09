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
    // Target the outer scrollable: div.relative.flex.flex-col...overflow-y-auto
    var el = document.querySelector(".relative.flex.flex-col.flex-grow.overflow-y-auto");
    if (el && el.clientHeight > 100) return el;
    // Fallback
    var all = document.querySelectorAll(".overflow-y-auto.flex-grow");
    for (var i = 0; i < all.length; i++) {
      if (all[i].clientHeight > 100) return all[i];
    }
    return null;
  }

  // --- Debounced scroll to bottom ---
  var scrollTimer = null;
  function scrollToBottom() {
    if (scrollTimer) return; // Already scheduled
    scrollTimer = setTimeout(function () {
      scrollTimer = null;
      var c = getScrollContainer();
      if (c) c.scrollTop = c.scrollHeight;
    }, 50);
  }

  // --- Check if action buttons are waiting for user ---
  function hasActionButtons() {
    var btns = document.querySelectorAll("button");
    for (var i = 0; i < btns.length; i++) {
      var t = btns[i].textContent;
      if (t && (t.indexOf("Approve") !== -1 || t.indexOf("Revise") !== -1)) {
        return true;
      }
    }
    return false;
  }

  // --- MutationObserver auto-scroll ---
  function startObserver() {
    var c = getScrollContainer();
    if (!c) { setTimeout(startObserver, 500); return; }

    new MutationObserver(function () {
      if (!hasActionButtons()) scrollToBottom();
    }).observe(c, { childList: true, subtree: true, characterData: true });
  }

  // Polling backup
  var lastHeight = 0;
  setInterval(function () {
    var c = getScrollContainer();
    if (!c) return;
    if (!hasActionButtons() && c.scrollHeight !== lastHeight) {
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
