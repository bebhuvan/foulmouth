// Installs the offline worker (dist/sw.js). The only script on entry pages; see DECISIONS.md.
if ("serviceWorker" in navigator)
  addEventListener("load", () => navigator.serviceWorker.register("/sw.js"));
