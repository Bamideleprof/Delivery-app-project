// // Basic Service Worker for PWA installability
// self.addEventListener('install', (event) => {
//   self.skipWaiting();
// });

// self.addEventListener('activate', (event) => {
//   event.waitUntil(clients.claim());
// });

// self.addEventListener('fetch', (event) => {
//   // Let the browser handle the network request normally
//   // This is required to make the app "installable" on Chrome
// });


// public/sw.js
const CACHE_NAME = 'app-shell-v1';
const SHELL = ['/', '/index.html'];

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  const { request } = event;

  // Only same-origin GETs
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Never touch API or WS
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/ws')) return;

  // Only intercept top-level navigations — serve cached shell when offline
  if (request.mode === 'navigate') {
    event.respondWith(fetch(request).catch(() => caches.match('/index.html')));
  }
});