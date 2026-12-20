# Ministry Books Terminology

Trilingual (EN/DE/RU) vocabulary and phrases trainer. 1,278 terms, 100 phrases
in 4 categories, pre-generated audio (audio/manifest.json).

## Hard constraints
- Static site only: no Node at runtime, no build step, no backend.
- React 18 + Babel Standalone from CDN; js/babel-loader.js compiles .jsx in the browser.
- Run locally with: python3 -m http.server 8000 (opening index.html directly won't work).

## Structure
- Pages in js/pages/*.jsx, each wrapped by <Layout>, which provides language context.
- Language: LangContext / useI18n; translations in js/i18n-data.js.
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
- Removed a file from SITE_FILES (or need old copies cleared): bump SITE_CACHE in sw.js.
- Changed CDN version: update CDN_FILES in sw.js as well as the HTML pages.
- Regenerated existing audio clips: bump the number in AUDIO_CACHE in sw.js.

## Audio
- Clips are made by scripts/generate-audio.py (espeak-ng + ffmpeg from Python packages
  in a temporary venv outside the repo; setup and usage are at the top of the script).
  It regenerates every clip and audio/manifest.json from js/data.js in one run, so all
  clips sound the same. Run it after changing term texts, then bump AUDIO_CACHE.
- A clip reads only the first word or phrase of a field (rule in the script). Words
  espeak-ng says wrongly get a fixed reading in SPOKEN_OVERRIDES (phoneme notation [[...]]).
- Each clip is made in its own process, so the same text always gives the same file and a
  rerun only changes clips whose text changed.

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