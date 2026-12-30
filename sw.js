/* ==========================================================================
   Ministry Books Terminology — service worker (offline support)

   Site files     network first (always checked with the server), saved copy
                  when offline
   Vendor files   React, ReactDOM, Babel (vendor/) and the fonts (fonts/): saved
                  on install, then cache first (their versions do not change)
   Audio clips    cache first, saved when first played

   Everything comes from this site; the pages load nothing from other servers.

   When you add a page, script or .jsx file, add it to SITE_FILES.
   When you add or replace a file in vendor/ or fonts/, list it in VENDOR_FILES
   and bump the number in VENDOR_CACHE.
   When you regenerate existing audio clips, bump the number in AUDIO_CACHE.

   All paths are relative, so this works at a domain root (Netlify) and in a
   subfolder (GitHub Pages).
   ========================================================================== */

// Other sites can share this origin (username.github.io), so every cache name
// starts with our prefix and cleanup only touches caches that have it.
const PREFIX = "mbt-";
// Old caches (e.g. "mbt-cdn-v1" from when React and the fonts came from other
// servers) are removed when a new version of this file takes over.
const SITE_CACHE = PREFIX + "site-v3";
const VENDOR_CACHE = PREFIX + "vendor-v1";
const AUDIO_CACHE = PREFIX + "audio-v3";

const SITE_FILES = [
  "index.html",
  "glossary.html",
  "practice.html",
  "phrases.html",
  "install.html",
  "about.html",
  "manifest.webmanifest",
  "icons/icon-192.png",
  "css/style.css",
  "js/data.js",
  "js/phrases-data.js",
  "js/i18n-data.js",
  "js/audio-core.js",
  "js/text-utils.js",
  "js/hooks.js",
  "js/babel-loader.js",
  "js/pwa.js",
  "js/components/LangSwitch.jsx",
  "js/components/Header.jsx",
  "js/components/Footer.jsx",
  "js/components/Layout.jsx",
  "js/components/AudioButton.jsx",
  "js/pages/HomePage.jsx",
  "js/pages/GlossaryPage.jsx",
  "js/pages/PracticePage.jsx",
  "js/pages/PhrasesPage.jsx",
  "js/pages/InstallPage.jsx",
  "js/pages/AboutPage.jsx",
  "js/entry-home.jsx",
  "js/entry-glossary.jsx",
  "js/entry-practice.jsx",
  "js/entry-phrases.jsx",
  "js/entry-install.jsx",
  "js/entry-about.jsx",
  "audio/manifest.json",
];

const FONT_FILES = [];
for (const [font, weights] of [["pt-sans", [400, 700]], ["pt-serif", [400, 700]], ["jetbrains-mono", [500, 700]]]) {
  for (const weight of weights) {
    for (const subset of ["latin", "latin-ext", "cyrillic"]) {
      FONT_FILES.push(`fonts/${font}-${subset}-${weight}-normal.woff2`);
    }
  }
}

const VENDOR_FILES = [
  "vendor/react-18.3.1/react.production.min.js",
  "vendor/react-dom-18.3.1/react-dom.production.min.js",
  "vendor/babel-standalone-7.25.6/babel.min.js",
  ...FONT_FILES,
];

const SCOPE = new URL(self.registration.scope);

self.addEventListener("install", (event) => {
  event.waitUntil(
    Promise.all([saveSiteFiles(), saveVendorFiles()]).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(removeOldCaches().then(() => self.clients.claim()));
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== SCOPE.origin || !url.pathname.startsWith(SCOPE.pathname)) return;

  const path = url.pathname.slice(SCOPE.pathname.length);
  if (url.pathname.endsWith(".mp3")) {
    event.respondWith(audioClip(request));
  } else if (path.startsWith("vendor/") || path.startsWith("fonts/")) {
    event.respondWith(cacheFirst(VENDOR_CACHE, url.origin + url.pathname));
  } else {
    event.respondWith(siteFile(event, url));
  }
});

async function saveSiteFiles() {
  const cache = await caches.open(SITE_CACHE);
  await Promise.all(
    SITE_FILES.map(async (path) => {
      const url = new URL(path, SCOPE).href;
      const res = await fetch(url, { cache: "reload" });
      if (!res.ok) throw new Error(`Could not save ${path}: ${res.status}`);
      // Browsers refuse to open a page from a redirected response, and a host
      // may redirect "practice.html" to "practice". A fresh copy avoids that.
      const copy = res.redirected
        ? new Response(await res.blob(), { headers: res.headers })
        : res;
      await cache.put(url, copy);
    })
  );
}

async function saveVendorFiles() {
  const cache = await caches.open(VENDOR_CACHE);
  await Promise.all(
    VENDOR_FILES.map(async (path) => {
      const url = new URL(path, SCOPE).href;
      if (await cache.match(url, { ignoreVary: true })) return;
      const res = await fetch(url, { cache: "reload" });
      if (!res.ok) throw new Error(`Could not save ${path}: ${res.status}`);
      await cache.put(url, res);
    })
  );
}

async function removeOldCaches() {
  const current = [SITE_CACHE, VENDOR_CACHE, AUDIO_CACHE];
  const names = await caches.keys();
  await Promise.all(
    names
      .filter((name) => name.startsWith(PREFIX) && !current.includes(name))
      .map((name) => caches.delete(name))
  );
}

async function siteFile(event, url) {
  const cache = await caches.open(SITE_CACHE);
  const key = savedName(url, event.request.mode === "navigate");
  try {
    // "no-cache": always ask the server whether the file has changed (a quick
    // "not modified" answer if not). Without it the browser's own HTTP cache
    // can hand back an older copy, so a new version would not show up after
    // one reload on hosts that send no caching headers.
    const res = await fetch(event.request, { cache: "no-cache" });
    if (res.status === 200 && !res.redirected) {
      event.waitUntil(cache.put(key, res.clone()).catch(() => {}));
    }
    return res;
  } catch (err) {
    const saved = await cache.match(key, { ignoreVary: true });
    if (saved) return saved;
    throw err;
  }
}

// "/" and "/practice" are the same pages as "/index.html" and "/practice.html".
function savedName(url, isPage) {
  let path = url.pathname;
  if (isPage) {
    if (path.endsWith("/")) path += "index.html";
    else if (!path.split("/").pop().includes(".")) path += ".html";
  }
  return url.origin + path;
}

async function cacheFirst(cacheName, url) {
  const cache = await caches.open(cacheName);
  const saved = await cache.match(url, { ignoreVary: true });
  if (saved) return saved;

  const res = await fetch(url);
  // Storage may be full; the file should still reach the page.
  if (res.status === 200) await cache.put(url, res.clone()).catch(() => {});
  return res;
}

// Browsers (Safari in particular) ask for audio in pieces with a Range header,
// but only complete files can be saved. So fetch and save the complete clip,
// then answer with the piece that was asked for. Clips are only a few KB.
async function audioClip(request) {
  const res = await cacheFirst(AUDIO_CACHE, request.url);
  const range = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("range") || "");
  if (res.status !== 200 || !range || (!range[1] && !range[2])) return res;

  const clip = await res.arrayBuffer();
  const size = clip.byteLength;
  const last = size - 1;
  // "bytes=-500" means the last 500 bytes.
  const start = range[1] ? Number(range[1]) : Math.max(0, size - Number(range[2]));
  const end = range[1] && range[2] ? Math.min(Number(range[2]), last) : last;

  if (start > end) {
    return new Response(null, {
      status: 416,
      headers: { "Content-Range": `bytes */${size}` },
    });
  }
  return new Response(clip.slice(start, end + 1), {
    status: 206,
    headers: {
      "Content-Type": res.headers.get("Content-Type") || "audio/mpeg",
      "Content-Range": `bytes ${start}-${end}/${size}`,
      "Content-Length": String(end - start + 1),
      "Accept-Ranges": "bytes",
    },
  });
}
