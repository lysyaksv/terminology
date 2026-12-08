/* Registers the service worker (sw.js), which makes the site work offline.
   If this is unsupported or fails, the site works as an ordinary website. */
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker
      .register("sw.js")
      .catch((err) => console.warn("Offline support unavailable:", err));
  });
}
