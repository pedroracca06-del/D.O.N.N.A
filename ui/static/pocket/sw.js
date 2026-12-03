/* NOVA Pocket service worker.
   Only touches Pocket's own shell (/pocket and /static/pocket/*, plus fonts).
   Every other request — the desktop dashboard and all live data — goes straight
   to the network untouched, so nothing NOVA shows can ever be stale from here. */
const VERSION = 'pocket-v1';
const SHELL = ['/pocket', '/static/pocket/pocket.css?v=1', '/static/pocket/pocket.js?v=1', '/static/pocket/icon-192.png', '/static/fonts/InterVariable.woff2'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== self.location.origin) return;
  const shell = url.pathname === '/pocket' || url.pathname.startsWith('/static/pocket/') || url.pathname.startsWith('/static/fonts/');
  if (!shell) return;
  // Network first, so updates land immediately; the cached copy is only an offline fallback.
  e.respondWith(fetch(e.request).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); }
    return res;
  }).catch(() => caches.match(e.request)));
});
