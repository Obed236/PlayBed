// Le serveur injecte les ressources versionnées et le noyau commun.
const CACHE_NAME = 'playbed-static-' + self.playbedVersion;
const STATIC_ASSETS = new Set(self.playbedAssets);
const SHELL_ASSETS = self.playbedShell;
self.addEventListener('install', event => {
    event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(SHELL_ASSETS)));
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
    } else if (STATIC_ASSETS.has(url.pathname + url.search)) {
        event.respondWith((async () => {
            const cache = await caches.open(CACHE_NAME);
            const hit = await cache.match(request);
            if (hit) return hit;
            const response = await fetch(request);
            if (response.ok && response.type === 'basic') {
                try { await cache.put(request, response.clone()); } catch (_) { /* storage unavailable */ }
            }
            return response;
        })());
    }
});
