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

  // --- Find the actual scroll container ---
  // Chainlit's message area: div.relative.flex.flex-col > div.flex.flex-col.flex-grow.overflow-y-auto
  function getScrollContainer() {
    var candidates = document.querySelectorAll(".overflow-y-auto.flex-grow");
    for (var i = 0; i < candidates.length; i++) {
      if (candidates[i].clientHeight > 100) return candidates[i];
    }
    return null;
  }

  // --- Auto-scroll to bottom ---
  function scrollToBottom() {
    var c = getScrollContainer();
    if (c) c.scrollTop = c.scrollHeight;
  }

  // --- Top gradient fade element ---
  var gradientAdded = false;
  function addGradient() {
    if (gradientAdded) return;
    var c = getScrollContainer();
    if (!c) return;
    var grad = document.createElement("div");
    grad.className = "scroll-gradient-top";
    c.prepend(grad);
    gradientAdded = true;
  }

  // --- Streaming state: detect via DOM changes ---
  var lastChildCount = 0;
  var stableCount = 0;
  var isStreaming = false;

  function detectStreaming() {
    var c = getScrollContainer();
    if (!c) return;

    // Count total elements in the message area — if growing, we're streaming
    var count = c.querySelectorAll(".step, .ai-message, [class*='step']").length;
    // Also check if scrollHeight is changing
    var sh = c.scrollHeight;

    if (count !== lastChildCount || sh !== (c._lastSH || 0)) {
      lastChildCount = count;
      c._lastSH = sh;
      stableCount = 0;
      if (!isStreaming) {
        isStreaming = true;
        document.body.classList.add("is-streaming");
      }
      scrollToBottom();
    } else {
      stableCount++;
      // After ~1.5s of no changes, mark as not streaming
      if (stableCount > 7 && isStreaming) {
        isStreaming = false;
        document.body.classList.remove("is-streaming");
      }
    }
  }

  // --- MutationObserver for immediate scroll on new content ---
  function startObserver() {
    var c = getScrollContainer();
    if (!c) { setTimeout(startObserver, 500); return; }

    var observer = new MutationObserver(function () {
      if (isStreaming) scrollToBottom();
      // Also re-detect streaming on mutations
      if (!isStreaming) {
        isStreaming = true;
        document.body.classList.add("is-streaming");
        stableCount = 0;
      }
    });

    observer.observe(c, { childList: true, subtree: true, characterData: true });
    addGradient();
  }

  // Poll for streaming detection (backup for mutation gaps)
  setInterval(detectStreaming, 200);

  // Start observer after React hydrates
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { setTimeout(startObserver, 1500); });
  } else {
    setTimeout(startObserver, 1500);
  }
})();
