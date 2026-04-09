/* Replace favicon and page title */
(function () {
  document.title = "Churn Risk Orchestrator";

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
})();
