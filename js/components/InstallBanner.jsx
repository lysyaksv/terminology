const INSTALL_DISMISSED_KEY = "mbt_install_dismissed";

function isInstalledApp() {
  return window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
}

// Safari on iPhone/iPad has no install prompt, only Share → Add to Home Screen.
// iPads identify themselves as Macs, but Macs have no touch screen. Other iOS
// browsers add their own name (CriOS = Chrome, FxiOS = Firefox, ...).
function isIosSafari() {
  const ua = navigator.userAgent;
  const isIos = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  return isIos && /Version\/.*Safari\//.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS|OPT\/|DuckDuckGo|GSA\//.test(ua);
}

function ShareIcon() {
  return (
    <svg className="install-share-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 15V3M8 7l4-4 4 4M8 10H5v11h14V10h-3" />
    </svg>
  );
}

// Offers to install the site as an app. Renders nothing when it is already
// installed, was dismissed, or the browser has no way to install it.
function InstallBanner() {
  const { t } = useI18n();
  const [prompt, setPrompt] = React.useState(window.installPrompt);
  const [dismissed, setDismissed] = React.useState(
    () => localStorage.getItem(INSTALL_DISMISSED_KEY) === "1"
  );

  React.useEffect(() => {
    const update = () => setPrompt(window.installPrompt);
    update();
    window.addEventListener("mbt-install-change", update);
    return () => window.removeEventListener("mbt-install-change", update);
  }, []);

  const showIosHint = !prompt && isIosSafari();
  if (dismissed || isInstalledApp() || (!prompt && !showIosHint)) return null;

  const install = () => {
    prompt.prompt();
    setInstallPrompt(null); // each prompt can only be used once
  };

  const dismiss = () => {
    localStorage.setItem(INSTALL_DISMISSED_KEY, "1");
    setDismissed(true);
  };

  return (
    <aside className="install-banner" aria-label={t("install_button")}>
      <div className="container">
        <div className="install-text">
          <p>{t("install_message")}</p>
          {showIosHint && (
            <React.Fragment>
              <p>
                <ShareIcon /> <strong>{t("install_ios_hint")}</strong>
              </p>
              <p>{t("install_ios_more")}</p>
            </React.Fragment>
          )}
        </div>
        {prompt && (
          <button type="button" className="btn install-btn" onClick={install}>
            {t("install_button")}
          </button>
        )}
        <button type="button" className="install-close" aria-label={t("install_dismiss")} onClick={dismiss}>
          ×
        </button>
      </div>
    </aside>
  );
}
