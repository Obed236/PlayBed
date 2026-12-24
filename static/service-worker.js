// Le serveur injecte la liste des ressources versionnées.
const CACHE_NAME = 'playbed-static-' + self.playbedVersion;
const STATIC_ASSETS = self.playbedAssets;
self.addEventListener('install', event => {
    event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(STATIC_ASSETS)));
});
self.addEventListener('activate', event => {
    event.waitUntil(caches.keys().then(keys => Promise.all(keys
        .filter(key => key.startsWith('playbed-static-') && key !== CACHE_NAME)
        .map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
    const request = event.request;
    const url = new URL(request.url);
    if (request.method !== 'GET' || url.origin !== self.location.origin) return;
    if (request.mode === 'navigate') {
        event.respondWith(fetch(request).catch(() => caches.match('/static/offline.html')));
    } else if (STATIC_ASSETS.includes(url.pathname + url.search)) {
        event.respondWith(caches.match(request).then(hit => hit || fetch(request)));
    }
});
