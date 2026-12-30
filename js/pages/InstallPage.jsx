// Install page (install.html), modelled on the Wortschatz install page:
// a large box for the visitor's own browser ("You're using Chrome", big
// numbered steps, and "Install now" when the browser offers its prompt),
// then the steps for every other browser, then short notes for reference.

// Browsers with numbered steps. Texts: install_<id>_using / _name / _1.._3,
// and install_<id>_hint for those listed in INSTALL_HINTS.
const INSTALL_BROWSERS = ["chrome", "edge", "mac", "ios", "android"];
const INSTALL_HINTS = ["chrome", "mac", "ios"];
const INSTALL_STEP_COUNT = 3;

// Which steps to show first. iPads report themselves as Macs, but Macs have
// no touch screen. On iPhone/iPad every browser adds apps through Share.
function detectBrowser(ua = navigator.userAgent, touchPoints = navigator.maxTouchPoints) {
  if (/iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && touchPoints > 1)) return "ios";
  if (/Android/.test(ua)) return "android";
  if (/Firefox\//.test(ua)) return "firefox";
  if (/Edg\//.test(ua)) return "edge";
  if (/Chrome\/|Chromium\//.test(ua)) return "chrome"; // also Brave, Opera, Vivaldi
  if (/Safari\//.test(ua) && /Macintosh/.test(ua)) return "mac";
  return "other";
}

// The browser's install prompt (caught in pwa.js) and whether the app is
// already installed; both can change while the page is open.
function useInstallState() {
  const installed = useInstalledApp();
  const [prompt, setPrompt] = React.useState(() => window.installPrompt);

  React.useEffect(() => {
    const update = () => setPrompt(window.installPrompt);
    window.addEventListener("mbt-install-change", update);
    return () => window.removeEventListener("mbt-install-change", update);
  }, []);

  return { prompt, installed };
}

function installKey(browser, part) {
  return `install_${browser}_${part}`;
}

function InstallSteps({ browser }) {
  const { t } = useI18n();
  const steps = [];
  for (let n = 1; n <= INSTALL_STEP_COUNT; n++) steps.push(n);
  return (
    <ol className="install-steps">
      {steps.map((n) => (
        <li key={n}>
          <span className="install-step-num" aria-hidden="true">{n}</span>
          <span>{t(installKey(browser, n))}</span>
        </li>
      ))}
    </ol>
  );
}

function InstallPage() {
  const { t } = useI18n();
  const { prompt, installed } = useInstallState();
  const [notInstalled, setNotInstalled] = React.useState(false);
  const browser = detectBrowser();
  const hasSteps = INSTALL_BROWSERS.includes(browser);

  const installNow = async () => {
    if (!prompt) return;
    setInstallPrompt(null); // each prompt can only be used once
    try {
      await prompt.prompt();
      const choice = await prompt.userChoice;
      if (choice.outcome !== "accepted") setNotInstalled(true);
    } catch (err) {
      setNotInstalled(true);
    }
  };

  return (
    <section className="section">
      <div className="container install-page">
        <div className="section-head">
          <span className="kicker">{t("install_kicker")}</span>
          <h1>{t("install_title")}</h1>
          {!installed && <p>{t("install_lede")}</p>}
        </div>

        {/* Installed: one short line, no steps and no removal notes. */}
        {installed ? (
          <div className="install-panel">
            <p className="install-done">
              <span aria-hidden="true">✓</span> {t("installed_already")}
            </p>
          </div>
        ) : (
          <>
            <div className="install-panel">
              <h2 className="install-using">{t(installKey(browser, "using"))}</h2>
              {prompt && (
                <button type="button" className="btn btn-primary install-now" onClick={installNow}>
                  {t("install_now")}
                </button>
              )}
              {notInstalled && (
                <p className="install-fallback" role="status">{t("install_fallback")}</p>
              )}
              {hasSteps && <InstallSteps browser={browser} />}
              {hasSteps && INSTALL_HINTS.includes(browser) && (
                <p className="install-hint">{t(installKey(browser, "hint"))}</p>
              )}
              {browser === "firefox" && <p className="install-big-text">{t("install_firefox")}</p>}
              {browser === "other" && <p className="install-big-text">{t("install_choose")}</p>}
            </div>

            <div className="install-panel">
              <h2 className="install-using">{t("install_other_title")}</h2>
              <div className="install-others">
                {INSTALL_BROWSERS.filter((b) => b !== browser).map((b) => (
                  <div className="install-other" key={b}>
                    <h3>{t(installKey(b, "name"))}</h3>
                    <ol>
                      {Array.from({ length: INSTALL_STEP_COUNT }, (_, i) => i + 1).map((n) => (
                        <li key={n}>{t(installKey(b, n))}</li>
                      ))}
                    </ol>
                  </div>
                ))}
              </div>
              {browser !== "firefox" && <p className="install-firefox">{t("install_firefox")}</p>}
            </div>

            <div className="install-notes">
              <div className="install-note">
                <h3>{t("install_remove_title")}</h3>
                <ul>
                  <li>{t("install_remove_mac")}</li>
                  <li>{t("install_remove_ios")}</li>
                  <li>{t("install_remove_android")}</li>
                  <li>{t("install_remove_desktop")}</li>
                </ul>
                <p>{t("install_old_address")}</p>
              </div>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
