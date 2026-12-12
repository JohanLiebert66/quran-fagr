/* sw.js — Service Worker لتشغيل «قرآن فجر» وبنك الأدعية دون اتصال (Offline PWA) */
const CACHE_NAME = "qf-cache-v1";

const PRECACHE_PATHS = [
  "./",
  "./manifest.webmanifest",
  "./stylesheets/extra.css",
  "./javascripts/reading-mode.js",
  "./javascripts/surah-nav.js",
  "./javascripts/surah-picker.js",
  "./javascripts/qf-enhancements.js",
  "./fajr/%D8%A3%D8%AF%D8%B9%D9%8A%D8%A9/",
  "./fajr/%D8%A3%D8%AF%D8%B9%D9%8A%D8%A9/01-%D8%AF%D8%B9%D8%A7%D8%A1-%D8%AE%D8%AA%D9%85-%D8%A7%D9%84%D9%82%D8%B1%D8%A2%D9%86/",
  "./fajr/%D8%A3%D8%AF%D8%B9%D9%8A%D8%A9/02-%D8%AC%D9%88%D8%A7%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D9%8A%D8%B1-%D9%88%D8%A7%D9%84%D9%87%D8%AF%D8%A7%D9%8A%D8%A9/",
  "./fajr/%D8%A3%D8%AF%D8%B9%D9%8A%D8%A9/03-%D8%A7%D9%84%D9%85%D8%BA%D9%81%D8%B1%D8%A9-%D9%88%D8%B5%D9%84%D8%A7%D8%AD-%D8%A7%D9%84%D9%82%D9%84%D8%A8/",
  "./fajr/%D8%A3%D8%AF%D8%B9%D9%8A%D8%A9/04-%D8%A7%D9%84%D8%B9%D8%A7%D9%81%D9%8A%D8%A9-%D9%88%D8%A7%D9%84%D8%B1%D8%B2%D9%82-%D9%88%D8%A7%D9%84%D8%A3%D9%87%D9%84/",
  "./fajr/%D8%A3%D8%AF%D8%B9%D9%8A%D8%A9/05-%D8%AA%D9%81%D8%B1%D9%8A%D8%AC-%D8%A7%D9%84%D9%83%D8%B1%D9%88%D8%A8-%D9%88%D8%A7%D9%84%D9%87%D9%85%D9%88%D9%85/"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) =>
      Promise.allSettled(
        PRECACHE_PATHS.map((p) => cache.add(new Request(p, { cache: "reload" })).catch(() => null))
      )
    ).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  const isNav = req.mode === "navigate" || (req.headers.get("accept") || "").includes("text/html");

  if (isNav) {
    event.respondWith(
      fetch(req)
        .then((resp) => {
          if (resp && resp.ok) {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then((c) => c.put(req, copy)).catch(() => {});
          }
          return resp;
        })
        .catch(() => caches.match(req).then((hit) => hit || caches.match("./")))
    );
    return;
  }

  event.respondWith(
    caches.match(req).then((cached) => {
      const netFetch = fetch(req)
        .then((resp) => {
          if (resp && resp.ok) {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then((c) => c.put(req, copy)).catch(() => {});
          }
          return resp;
        })
        .catch(() => cached);
      return cached || netFetch;
    })
  );
});
