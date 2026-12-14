/* 一樽江月 service worker：預存網站外殼，離線可讀；網頁與數據先取網絡、失敗時用快取。 */
const VERSION = 'v0437-2026-12-14-about';
const SHELL = [
  './', 'index.html', 'style.css', 'js/app.js', 'favicon.svg', 'manifest.webmanifest',
  'icons/icon-192.png', 'icons/icon-512.png', 'img/bamboo-bg.jpg', 'img/bamboo-bg-portrait.jpg', 'img/title-jizi.png', 'img/title-jizi@2x.png', 'img/su-shi-zhao-mengfu.jpg',
  'data/ci.json', 'data/timeline.json', 'data/places.json', 'data/people.json', 'data/basemap.json'
];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  const sameOrigin = url.origin === self.location.origin;
  const isFont = /fonts\.(googleapis|gstatic)\.com$/.test(url.hostname);
  if (!sameOrigin && !isFont) return;
  e.respondWith(
    fetch(req).then((res) => {
      if (res && (res.ok || res.type === 'opaque')) {
        const copy = res.clone();
        caches.open(VERSION).then((c) => c.put(req, copy));
      }
      return res;
    }).catch(() => caches.match(req).then((r) => r || caches.match('index.html')))
  );
});
