// About page (about.html): what the site is, how to use it, privacy and credits.
// Texts: about_* keys in i18n-data.js. Each paragraph starts with a label
// ("Privacy:"), which is shown in bold.

function AboutParagraph({ text }) {
  const colon = text.indexOf(":");
  if (colon < 0 || colon > 40) return <p>{text}</p>;
  return (
    <p>
      <strong>{text.slice(0, colon + 1)}</strong>
      {text.slice(colon + 1)}
    </p>
  );
}

function AboutPage() {
  const { t } = useI18n();
  return (
    <section className="section">
      <div className="container about-page">
        <div className="section-head">
          <h1>{t("about_title")}</h1>
          <p>{t("about_intro")}</p>
        </div>
        <div className="about-panel">
          <AboutParagraph text={t("about_use")} />
          <AboutParagraph text={t("about_privacy")} />
          <AboutParagraph text={t("about_credits")} />
        </div>
      </div>
    </section>
  );
}
