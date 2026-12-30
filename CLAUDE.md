# Ministry Books Terminology

Trilingual (EN/DE/RU) vocabulary and phrases trainer. 1,278 terms, 100 phrases
in 4 categories, pre-generated audio (audio/manifest.json).

## Hard constraints
- Static site only: no Node at runtime, no build step, no backend.
- React 18.3.1 + Babel Standalone 7.25.6 served from our own site (vendor/, from the npm
  packages, with their MIT LICENSE files); js/babel-loader.js compiles .jsx in the browser.
- Nothing is loaded from other servers: no CDN, no Google Fonts, no analytics, no cookies.
  Fonts PT Sans/PT Serif (400, 700) and JetBrains Mono (500, 700), subsets latin,
  latin-ext and cyrillic, woff2, are in fonts/ (from @fontsource, SIL OFL licence files
  next to them) with @font-face rules at the top of css/style.css. A new script, font or
  image must be put in the repo too. The About page's privacy text depends on this.
- Run locally with: python3 -m http.server 8000 (opening index.html directly won't work).

## Structure
- Pages in js/pages/*.jsx, each wrapped by <Layout>, which provides language context.
- Language: LangContext / useI18n; translations in js/i18n-data.js.
- Default interface language is GERMAN (DEFAULT_LANG = "de" in js/hooks.js, also the
  missing-text fallback). A saved choice (localStorage "mbt_lang" = en/de/ru) always wins;
  no saved choice, an unknown value or blocked storage gives German. No browser-language
  detection. Every page has <html lang="de"> and an inline head script that sets the saved
  language. Practice and Phrases start from the interface language (de → en, en → de,
  ru → de); Word List and Today's set start in it too. Language buttons stay DE · ENG · RU;
  page <title> and meta description stay English.
- Practice answers are stored per question index so Back/Next never double-counts.
- Audio is in Word List and Practice only, not Phrases.
- Length-tier CSS classes (len-md/lg/xl) change size only, never font family.
- Flashcards grow with long text (the visible face sets the height, min 220px);
  nothing may be clipped, and a short front is never stretched by a long back.
- Word List: entries are sorted alphabetically within each letter; German Ä/Ö/Ü
  are filed under A/O/U (TextUtils.initialLetter).
- Word List text size: "A" / "A+" buttons above the list (A+ = about 25% larger term
  text and translations, Word List only), remembered in localStorage "mbt_wordlist_size".
  Every localStorage access is wrapped in try/catch, so pages work when storage is blocked.
- No automatic translation: every page has <html translate="no"> and
  <meta name="google" content="notranslate">; <html lang> follows the interface language
  (inline script in each page's head on load, useLangState on every switch). New pages too.
- Footer: "Install app" button (hidden when installed, see PWA); the list of links ends
  with About (about.html); the bottom line holds only "© year Terminology".
- Phones (under 720 px): the menu button is filled cream with navy text, icon and
  the word "Menu"/"Menü"/"Меню" (nav_menu), 44 px high, so it can't be mistaken for the
  outlined language switch. It must fit beside the brand at 320 px; header height unchanged.
- about.html (js/pages/AboutPage.jsx, js/entry-about.jsx): about_* keys in i18n-data.js;
  texts as given by the user (privacy, credits for the Piper voices and fonts). If voices,
  fonts or anything stored on the device change, the About texts must be checked.
- Home "Today's set": the term is in the interface language, the other two languages are
  its translations; the same four short entries in every language (one card height).

## Data rules (js/data.js, js/phrases-data.js)
- A term field holds the term only: no Bible references, example sentences, notes
  for translators, grammar labels (case, tense, gender, number) or stress notes.
- These stay: pronoun markers after verbs and prepositions, which show what the word
  governs (e.g. "(кого, что)", "(чему-л.)"); short clarifications of ministry usage,
  e.g. "(Gottes Berufung)", "(не путать с …)", "(body of priest)" / "(Amt)"; and the
  English "(adj.)" / "(n.)" labels.
- New entry: append it with the next free id. Never renumber: audio files are named by id.
  A language with no translation is null; the app skips it in that language.
- de_see (optional, only 483 and 774): display-only reference for twin entries without
  German; the Word List shows "(siehe …)" in the German place. Practice, audio, Phrases
  and Today's set ignore it.
- Texts removed in the December 2026 cleanup (before/after of every change) are kept
  outside the repo in ../terminology-notes/removed-notes.js.

## PWA
- manifest.webmanifest, sw.js (root), js/pwa.js, icons/. Keep all paths relative:
  GitHub Pages serves from /terminology/, Netlify from /.
- New page, script or .jsx file: add it to SITE_FILES in sw.js, or it won't work offline.
- install.html (js/pages/InstallPage.jsx, js/entry-install.jsx) explains installing and
  removing the app per browser; the footer's "Install app" link on every page points to it.
  The browser's install prompt is caught in js/pwa.js (window.installPrompt) and used
  by the page's "Install now" button. Install texts are the install_* keys in i18n-data.js.
- Installed state (isInstalledApp / useInstalledApp in js/pwa.js): display-mode standalone,
  navigator.standalone (iPhone), or the appinstalled event, remembered in localStorage
  "mbt_app_installed" (cleared again when the browser offers beforeinstallprompt, i.e.
  the app was removed). Then the footer hides "Install app" and install.html shows only
  "The app is installed. Open it from your home screen." (installed_already).
- Removed a file from SITE_FILES (or need old copies cleared): bump SITE_CACHE in sw.js.
- vendor/ and fonts/ are saved on install and served cache first (VENDOR_FILES, cache
  VENDOR_CACHE). Added or replaced such a file: list it and bump VENDOR_CACHE. A new
  library version goes in a new folder (vendor/<name>-<version>/) and all HTML pages.
- Old caches with the mbt- prefix that are not current are deleted on activate.
- Regenerated existing audio clips: bump the number in AUDIO_CACHE in sw.js.

## Audio
- Clips are made by scripts/generate-audio.py with the speech engine Piper (piper-tts
  1.9.3, neural voices): English en_US-kathleen-medium (CC0, female, American), German
  de_DE-kerstin-medium (CC0), Russian ru_RU-natasha-medium (CC BY 4.0). All three are
  fine-tuned from the base model hifi_tts_92, trained on NVIDIA's Hi-Fi Multi-Speaker
  English TTS Dataset (CC BY 4.0, openslr.org/109), so the About credits (about_credits)
  must keep the Hi-Fi TTS line as well as natasha's. The licence and source links are part
  of the credits: written in the i18n text as [text](https://address) and rendered as
  links by AboutParagraph (AboutPage.jsx); keep them when the text changes. natasha's
  dataset link goes to its MODEL_CARD on Hugging Face (rhasspy/piper-voices), because
  SOVA's own dataset page (dataset.sova.ai) refuses access (403). If a voice is
  ever replaced, read its MODEL_CARD again (own dataset licence AND the model it was
  fine-tuned from) and update the credits and links. Setup (temporary venv outside the repo) and download addresses are at the
  top of the script. The voice files (~63 MB each) are kept OUTSIDE the repo in
  ../terminology-notes/piper-voices/ and must never be committed.
- One run regenerates every clip and audio/manifest.json from js/data.js (3,814 clips,
  about 4 minutes with 4 workers). Run it after changing term texts, then bump AUDIO_CACHE.
- Same text = same file: noise 0, one thread per voice; a rerun only changes clips whose
  text changed. Every clip: silence trimmed, the same loudness (-20 LUFS, peaks below
  -1 dBFS), 0.39 s silence at the end, mono 22,050 Hz 48 kbps MP3.
- A clip reads only the first word or phrase of a field (rule in the script).
- Pronunciation fixes: SPOKEN_OVERRIDES (per id/lang) and WORD_FIXES (per word, wherever
  it occurs). German/English in Piper's phoneme notation [[IPA]]; Russian with a stress
  mark (U+0301) or ё. Piper uses espeak-ng for pronunciation, so German compounds
  (stress on the first part, break before -altar etc.) need fixes. Check a reading with
  --phonemes --only <id>. Listening page old/new: ../terminology-notes/audio-check/.

## Netlify credits and deploy rules
- Netlify Free plan: 300 credits a month, hard limit. When credits run out the site
  is paused until the next month. Unused credits do not roll over.
- Every push to master is a production deploy and costs 15 credits, including pushes
  made by Claude Code. Deploy previews, branch deploys and failed deploys are free.
- Rules:
  - Batch changes and push once per batch.
  - Test locally (python3 -m http.server 8000); never push to test something.
  - Commit and push only after the user says yes. Before each push, remind them of
    the cost: 15 of 300 credits.
  - Changes that don't affect the live site (CLAUDE.md, notes) must not trigger a
    deploy on their own: put `[skip netlify]` anywhere in the commit message (on the
    latest commit of the push, it covers every commit in that push). Netlify also
    accepts `[skip ci]`, but that can also skip GitHub Actions, which GitHub Pages may
    use, so prefer `[skip netlify]`. The skipped changes go live with the next normal push.
  - Don't use the Netlify CLI or the redeploy / "Trigger deploy" buttons unless asked.
  - After each deploy, remind the user to check the credits left under
    Team settings > Usage.

## Style and tone
- Professional but simple; easy for all ages.
- Text must be high contrast (aim for WCAG AAA on small text).
- Hosting: GitHub Pages and Netlify (site terminology-ministry).

## Plans
- Add PWA support, then possibly a mobile app (Expo/React Native) with the same
  look, same data, and Back/Forward navigation.