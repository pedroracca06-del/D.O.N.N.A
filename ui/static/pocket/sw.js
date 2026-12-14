/* NOVA Pocket service worker.
   Only touches Pocket's own shell (/pocket and /static/pocket/*, plus fonts).
   Every other request — the desktop dashboard and all live data — goes straight
   to the network untouched, so nothing NOVA shows can ever be stale from here.
   It also shows setup alerts (Web Push from NOVA when NOVA Companion calls a new setup). */
const VERSION = 'pocket-v9';
const SHELL = ['/pocket', '/static/pocket/pocket.css?v=10', '/static/pocket/pocket.js?v=10', '/static/pocket/icon-192.png', '/static/fonts/InterVariable.woff2'];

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

// ---------- setup alerts ----------
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (err) { d = { body: e.data ? e.data.text() : '' }; }
  const title = d.title || 'NOVA';
  e.waitUntil(self.registration.showNotification(title, {
    body: d.body || 'New setup on your chart', tag: d.tag || 'nova-setup', renotify: true,
    icon: '/static/pocket/icon-192.png', badge: '/static/pocket/icon-192.png', data: { url: d.url || '/pocket' },
  }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || '/pocket';
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
    for (const c of list) { if (new URL(c.url).pathname === '/pocket' && 'focus' in c) return c.focus(); }
    return self.clients.openWindow(url);
  }));
});
