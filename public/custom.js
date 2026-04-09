/* MFM Churn Risk Orchestrator — Runtime UI enhancements */
(function () {
  document.title = "Churn Risk Orchestrator";

  // Custom favicon
  var link = document.querySelector("link[rel~='icon']");
  if (link) {
    link.href = "/public/favicon.svg";
  } else {
    link = document.createElement("link");
    link.rel = "icon";
    link.type = "image/svg+xml";
    link.href = "/public/favicon.svg";
    document.head.appendChild(link);
  }

  // --- Auto-scroll: keep viewport pinned to bottom during streaming ---
  var scrollInterval = null;

  function findScrollContainer() {
    // Chainlit renders messages inside a scrollable div
    var candidates = document.querySelectorAll('[class*="messages"], [class*="thread"]');
    for (var i = 0; i < candidates.length; i++) {
      if (candidates[i].scrollHeight > candidates[i].clientHeight) {
        return candidates[i];
      }
    }
    // Fallback: find the tallest scrollable element
    var all = document.querySelectorAll("div");
    var best = null;
    var bestH = 0;
    for (var j = 0; j < all.length; j++) {
      var el = all[j];
      var style = window.getComputedStyle(el);
      if (
        (style.overflowY === "auto" || style.overflowY === "scroll") &&
        el.scrollHeight > el.clientHeight &&
        el.scrollHeight > bestH
      ) {
        best = el;
        bestH = el.scrollHeight;
      }
    }
    return best;
  }

  function scrollToBottom() {
    var container = findScrollContainer();
    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }

  // --- Gradient top-fade: add class to the scroll container ---
  function applyGradient() {
    var container = findScrollContainer();
    if (container && !container.classList.contains("gradient-top-fade")) {
      container.classList.add("gradient-top-fade");
    }
  }

  // --- Streaming state detection ---
  // Watch for Chainlit's loading/streaming indicators in the DOM
  var isStreaming = false;

  function checkStreamingState() {
    // Chainlit shows a loading indicator or "stop" button while streaming
    var loading =
      document.querySelector('[class*="loading"]') ||
      document.querySelector('[class*="stopButton"]') ||
      document.querySelector('[class*="stop-button"]') ||
      document.querySelector('button[aria-label="Stop"]') ||
      document.querySelector('[class*="StopCircle"]');

    var nowStreaming = !!loading;

    if (nowStreaming !== isStreaming) {
      isStreaming = nowStreaming;
      if (isStreaming) {
        document.body.classList.add("is-streaming");
      } else {
        document.body.classList.remove("is-streaming");
      }
    }

    // Auto-scroll while streaming
    if (isStreaming) {
      scrollToBottom();
    }
  }

  // Poll for state changes and apply enhancements
  setInterval(function () {
    checkStreamingState();
    applyGradient();
  }, 200);

  // Also scroll on any DOM mutation in the message area (catches new steps/messages)
  var observer = new MutationObserver(function () {
    if (isStreaming || document.body.classList.contains("is-streaming")) {
      scrollToBottom();
    }
  });

  // Start observing once the app mounts
  function startObserving() {
    var container = findScrollContainer();
    if (container) {
      observer.observe(container, { childList: true, subtree: true });
    } else {
      setTimeout(startObserving, 500);
    }
  }

  // Kick off after DOM is ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      setTimeout(startObserving, 1000);
    });
  } else {
    setTimeout(startObserving, 1000);
  }
})();
