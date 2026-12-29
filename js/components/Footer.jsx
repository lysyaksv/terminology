function DownloadIcon() {
  return (
    <svg className="footer-install-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3v12M7 10l5 5 5-5M5 20h14" />
    </svg>
  );
}

function Footer({ page }) {
  const { lang, setLang, t } = useI18n();
  const year = useFooterYear();
  // No "Install app" button inside the installed app, or once the browser has
  // reported the install (pwa.js); install.html itself stays reachable.
  const installed = useInstalledApp();

  const navLinks = [
    { key: "home", href: "index.html", i18n: "nav_home" },
    { key: "glossary", href: "glossary.html", i18n: "nav_glossary" },
    { key: "practice", href: "practice.html", i18n: "nav_practice" },
    { key: "phrases", href: "phrases.html", i18n: "nav_phrases" },
  ];

  return (
    <footer className="site-footer">
      <div className="container">
        {!installed && (
          <div className="footer-install-row">
            <a
              className="footer-install"
              href="install.html"
              aria-current={page === "install" ? "page" : undefined}
            >
              <DownloadIcon />
              {t("nav_install")}
            </a>
          </div>
        )}
        <div className="footer-grid">
          <div>
            <h4>{t("footer_about_title")}</h4>
            <p className="footer-about">
              {t("footer_about_body")}
            </p>
          </div>
          <div>
            <h4>{t("footer_nav_title")}</h4>
            <ul>
              {navLinks.map((link) => (
                <li key={link.key}>
                  <a href={link.href}>{t(link.i18n)}</a>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h4>{t("footer_lang_title")}</h4>
            <LangSwitch lang={lang} setLang={setLang} />
          </div>
        </div>
        <div className="footer-bottom">
          <span>{t("footer_rights")}</span>
          <span>
            &copy; {year} Terminology ·{" "}
            <a
              className="footer-about-link"
              href="about.html"
              aria-current={page === "about" ? "page" : undefined}
            >
              {t("nav_about")}
            </a>
          </span>
        </div>
      </div>
    </footer>
  );
}
