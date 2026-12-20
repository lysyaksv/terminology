function LangSwitch({ lang, setLang }) {
  // Display order and labels only; the stored values stay "en", "de", "ru".
  const langs = ["de", "en", "ru"];
  const labels = { de: "DE", en: "ENG", ru: "RU" };
  return (
    <div className="lang-switch" role="group" aria-label="Interface language">
      {langs.map((l) => (
        <button
          key={l}
          data-lang={l}
          className={l === lang ? "active" : ""}
          aria-pressed={l === lang ? "true" : "false"}
          onClick={() => setLang(l)}
        >
          {labels[l]}
        </button>
      ))}
    </div>
  );
}
