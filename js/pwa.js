/* Registers the service worker (sw.js), which makes the site work offline.
   If this is unsupported or fails, the site works as an ordinary website. */
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker
      .register("sw.js")
      .catch((err) => console.warn("Offline support unavailable:", err));
  });
}

/* Keeps the browser's install prompt for the Install page (InstallPage.jsx).
   The browser can offer it before React has started, so it has to be caught
   here. "mbt-install-change" tells the page that something has changed. */
window.installPrompt = null;
window.appJustInstalled = false;

function setInstallPrompt(prompt) {
  window.installPrompt = prompt;
  window.dispatchEvent(new Event("mbt-install-change"));
}

window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault(); // we show our own "Install now" button instead
  setInstallPrompt(event);
});

window.addEventListener("appinstalled", () => {
  window.appJustInstalled = true;
  setInstallPrompt(null);
});

/* True when the site runs as the installed app (its own window or a home
   screen icon), or was installed from this page a moment ago. */
function isInstalledApp() {
  return (
    window.appJustInstalled ||
    window.matchMedia("(display-mode: standalone)").matches ||
    navigator.standalone === true
  );
}
