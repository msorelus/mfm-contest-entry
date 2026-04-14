/* MFM Churn Risk Orchestrator — Runtime UI (Presentation Grade) */
(function () {
  "use strict";

  document.title = "Churn Risk Orchestrator";

  // --- Custom favicon ---
  var link = document.querySelector("link[rel~='icon']");
  if (link) { link.href = "/public/favicon.svg"; }
  else {
    link = document.createElement("link");
    link.rel = "icon"; link.type = "image/svg+xml";
    link.href = "/public/favicon.svg";
    document.head.appendChild(link);
  }

  // --- Smooth scroll helper ---
  function getScrollContainer() {
    var el = document.querySelector(".relative.flex.flex-col.flex-grow.overflow-y-auto");
    if (el && el.clientHeight > 100) return el;
    var all = document.querySelectorAll(".overflow-y-auto.flex-grow");
    for (var i = 0; i < all.length; i++) {
      if (all[i].clientHeight > 100) return all[i];
    }
    return null;
  }

  var scrollTimer = null;
  function scrollToBottom() {
    if (scrollTimer) return;
    scrollTimer = setTimeout(function () {
      scrollTimer = null;
      var c = getScrollContainer();
      if (c) {
        c.scrollTo({
          top: c.scrollHeight,
          behavior: "smooth"
        });
      }
    }, 80);
  }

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

  // --- Intersection Observer for staggered entrance ---
  var entranceObserver = null;
  function setupEntranceObserver() {
    if (!("IntersectionObserver" in window)) return;
    entranceObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("cl-visible");
          entranceObserver.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1 });
  }

  function observeNewElements(root) {
    if (!entranceObserver) return;
    var steps = root.querySelectorAll(".step:not(.cl-observed)");
    steps.forEach(function (el) {
      el.classList.add("cl-observed");
      entranceObserver.observe(el);
    });
  }

  // --- MutationObserver: auto-scroll + entrance ---
  function startObserver() {
    var c = getScrollContainer();
    if (!c) { setTimeout(startObserver, 500); return; }

    setupEntranceObserver();

    new MutationObserver(function () {
      if (!hasActionButtons()) scrollToBottom();
      observeNewElements(c);
    }).observe(c, { childList: true, subtree: true, characterData: true });

    // Initial observation
    observeNewElements(c);
  }

  // --- Polling backup ---
  var lastHeight = 0;
  setInterval(function () {
    var c = getScrollContainer();
    if (!c) return;
    if (!hasActionButtons() && c.scrollHeight !== lastHeight) {
      lastHeight = c.scrollHeight;
      scrollToBottom();
    }
  }, 400);

  // --- Init ---
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { setTimeout(startObserver, 1200); });
  } else {
    setTimeout(startObserver, 1200);
  }
})();
