// Cache only the application shell. The encrypted episode is managed by the page.
const cacheName = 'asakaze-shell-v2';
const scope = new URL(self.registration.scope);
const shell = new URL('index.html', scope);
self.addEventListener('install', event => {
  event.waitUntil(caches.open(cacheName).then(cache => cache.add(shell)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.delete('asakaze-shell-v1').then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.mode !== 'navigate' || url.origin !== scope.origin ||
      (url.pathname !== scope.pathname && url.pathname !== shell.pathname)) return;
  event.respondWith(fetch(event.request).then(async response => {
    if (response.ok) {
      const cache = await caches.open(cacheName);
      await cache.put(shell, response.clone());
    }
    return response;
  }).catch(async () => (await caches.match(shell)) ?? Response.error()));
});
