/* Registers the service worker (sw.js), which makes the site work offline.
   If this is unsupported or fails, the site works as an ordinary website. */
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker
      .register("sw.js")
      .catch((err) => console.warn("Offline support unavailable:", err));
  });
}

/* Keeps the browser's install prompt for InstallBanner.jsx. The browser can
   offer it before React has started, so it has to be caught here.
   "mbt-install-change" tells the banner that installPrompt has changed. */
window.installPrompt = null;

function setInstallPrompt(prompt) {
  window.installPrompt = prompt;
  window.dispatchEvent(new Event("mbt-install-change"));
}

window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault(); // we show our own button instead
  setInstallPrompt(event);
});

window.addEventListener("appinstalled", () => setInstallPrompt(null));
