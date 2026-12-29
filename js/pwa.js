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
   here. "mbt-install-change" tells the page and the footer that something has
   changed. */
window.installPrompt = null;
window.appJustInstalled = false;

// "The app was installed from this browser", remembered so the footer's
// "Install app" button stays hidden on later visits in the browser tab.
const INSTALLED_KEY = "mbt_app_installed";

function rememberInstalled(installed) {
  try {
    if (installed) localStorage.setItem(INSTALLED_KEY, "1");
    else localStorage.removeItem(INSTALLED_KEY);
  } catch (e) {
    /* storage blocked: not remembered */
  }
}

function wasInstalled() {
  try {
    return localStorage.getItem(INSTALLED_KEY) === "1";
  } catch (e) {
    return false;
  }
}

function setInstallPrompt(prompt) {
  window.installPrompt = prompt;
  window.dispatchEvent(new Event("mbt-install-change"));
}

window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault(); // we show our own "Install now" button instead
  // Browsers offer this only while the app is not installed, so an earlier
  // install has been removed: show the footer button again.
  rememberInstalled(false);
  setInstallPrompt(event);
});

window.addEventListener("appinstalled", () => {
  window.appJustInstalled = true;
  rememberInstalled(true);
  setInstallPrompt(null);
});

/* True when the site runs as the installed app (its own window or a home
   screen icon), or the app was installed from this browser (now or on an
   earlier visit). */
function isInstalledApp() {
  return (
    window.appJustInstalled ||
    window.matchMedia("(display-mode: standalone)").matches ||
    navigator.standalone === true ||
    wasInstalled()
  );
}

/* React hook: isInstalledApp(), kept up to date while the page is open. */
function useInstalledApp() {
  const [installed, setInstalled] = React.useState(isInstalledApp);
  React.useEffect(() => {
    const update = () => setInstalled(isInstalledApp());
    const standalone = window.matchMedia("(display-mode: standalone)");
    update();
    window.addEventListener("mbt-install-change", update);
    standalone.addEventListener("change", update);
    return () => {
      window.removeEventListener("mbt-install-change", update);
      standalone.removeEventListener("change", update);
    };
  }, []);
  return installed;
}
