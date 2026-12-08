# Ministry Books Terminology

Trilingual (EN/DE/RU) vocabulary and phrases trainer. 1,277 terms, 100 phrases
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

## PWA
- manifest.webmanifest, sw.js (root), js/pwa.js, icons/. Keep all paths relative:
  GitHub Pages serves from /terminology/, Netlify from /.
- New page, script or .jsx file: add it to SITE_FILES in sw.js, or it won't work offline.
- Changed CDN version: update CDN_FILES in sw.js as well as the HTML pages.
- Regenerated existing audio clips: bump the number in AUDIO_CACHE in sw.js.

## Style and tone
- Professional but simple; easy for all ages.
- Text must be high contrast (aim for WCAG AAA on small text).
- Hosting: GitHub Pages and Netlify (site terminology-ministry).

## Plans
- Add PWA support, then possibly a mobile app (Expo/React Native) with the same
  look, same data, and Back/Forward navigation.