// About page (about.html): what the site is, how to use it, privacy and credits.
// Texts: about_* keys in i18n-data.js. Each paragraph starts with a label
// ("Privacy:"), which is shown in bold. A text may hold links written as
// [visible text](https://address); they become ordinary links (same tab).

const ABOUT_LINK = /\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g;

function withLinks(text) {
  const parts = [];
  let last = 0;
  for (const m of text.matchAll(ABOUT_LINK)) {
    if (m.index > last) parts.push(text.slice(last, m.index));
    parts.push(
      <a key={m.index} className="about-link" href={m[2]} rel="noopener noreferrer">
        {m[1]}
      </a>
    );
    last = m.index + m[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

function AboutParagraph({ text }) {
  const colon = text.indexOf(":");
  if (colon < 0 || colon > 40) return <p>{withLinks(text)}</p>;
  return (
    <p>
      <strong>{text.slice(0, colon + 1)}</strong>
      {withLinks(text.slice(colon + 1))}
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
