/* sw.js — Service Worker لتشغيل «قرآن فجر» وبنك الأدعية دون اتصال (Offline PWA) */
const CACHE_NAME = "qf-cache-v2";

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

function offlineFallbackResponse() {
  const scope = (self.registration && self.registration.scope) || "./";
  const homeUrl = scope;
  const duasUrl = new URL("fajr/%D8%A3%D8%AF%D8%B9%D9%8A%D8%A9/", scope).href;
  const html = `<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>وضع عدم الاتصال — تدبر القرآن — مشروع فجر</title>
  <style>
    body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:#f8faf9;color:#1b2a26;margin:0;padding:32px 16px;display:flex;justify-content:center;align-items:center;min-height:85vh;text-align:center}
    .card{max-width:480px;background:#fff;border:1px solid #d5e3df;border-radius:16px;padding:28px 22px;box-shadow:0 8px 24px rgba(0,0,0,.06)}
    h1{margin:0 0 12px;font-size:1.3rem;color:#00695c}
    p{margin:0 0 18px;line-height:1.8;color:#4a5e59}
    .links{display:flex;flex-wrap:wrap;gap:10px;justify-content:center}
    a{display:inline-block;padding:9px 16px;border-radius:999px;text-decoration:none;font-weight:700;font-size:.92rem}
    .primary{background:#00897b;color:#fff}
    .secondary{border:1px solid #00897b;color:#00695c}
  </style>
</head>
<body>
  <div class="card">
    <h1>لا يتوفر اتصال بالإنترنت حالياً</h1>
    <p>هذه الصفحة لم تُخزَّن للعرض دون اتصال بعد، لكن يمكنك العودة للرئيسية أو فتح بنك الأدعية المأثورة المخزّن مسبقاً:</p>
    <div class="links">
      <a class="primary" href="${duasUrl}">🤲 فتح بنك الأدعية</a>
      <a class="secondary" href="${homeUrl}">🏠 الصفحة الرئيسية</a>
    </div>
  </div>
</body>
</html>`;
  return new Response(html, {
    status: 503,
    statusText: "Offline",
    headers: { "Content-Type": "text/html; charset=utf-8" }
  });
}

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
  if (/^(localhost|127\.0\.0\.1|\[::1\])$/.test(url.hostname)) return;
  if (url.pathname.includes("/livereload")) return;

  const accept = req.headers.get("accept") || "";
  const isHtml =
    req.mode === "navigate" ||
    accept.includes("text/html") ||
    url.pathname.endsWith("/") ||
    url.pathname.endsWith(".html");

  if (isHtml) {
    event.respondWith(
      fetch(req)
        .then((resp) => {
          if (resp && resp.ok && resp.type === "basic") {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then((c) => c.put(req, copy)).catch(() => {});
          }
          return resp;
        })
        .catch(() =>
          caches.match(req).then((hit) => hit || offlineFallbackResponse())
        )
    );
    return;
  }

  event.respondWith(
    caches.match(req).then((cached) => {
      const netFetch = fetch(req)
        .then((resp) => {
          if (resp && resp.ok && resp.type === "basic") {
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
