// Le serveur injecte les ressources versionnées et le noyau commun.
const CACHE_NAME = 'playbed-static-' + self.playbedVersion;
const STATIC_ASSETS = new Set(self.playbedAssets);
const SHELL_ASSETS = self.playbedShell;
const OFFLINE_PAGE = '/static/offline.html';
self.addEventListener('install', event => {
    event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(SHELL_ASSETS)));
});
self.addEventListener('activate', event => {
    event.waitUntil(caches.keys().then(keys => Promise.all(keys
        .filter(key => key.startsWith('playbed-static-') && key !== CACHE_NAME)
        .map(key => caches.delete(key)))).catch(() => { /* storage unavailable */ }).then(() => self.clients.claim()));
});
async function offlineNavigation() {
    try {
        const cache = await caches.open(CACHE_NAME);
        const offline = await cache.match(OFFLINE_PAGE);
        if (offline) return offline;
    } catch (_) { /* storage unavailable */ }
    // Never attempt another cached page or retain a personalized response.
    // This fallback works even if CacheStorage was denied or evicted.
    return new Response(
        '<!doctype html><html lang="fr"><head><meta charset="utf-8">' +
        '<meta name="viewport" content="width=device-width, initial-scale=1">' +
        '<title>PlayBed hors connexion</title></head><body><main>' +
        '<h1>Tu es hors connexion</h1><p>Reconnecte-toi pour retrouver PlayBed.</p>' +
        '<a href="/">Réessayer</a></main></body></html>',
        {status: 503, headers: {
            'Content-Type': 'text/html; charset=utf-8',
            'Cache-Control': 'no-store',
            'Content-Security-Policy': "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
            'X-Content-Type-Options': 'nosniff'
        }}
    );
}
async function staticResponse(request) {
    let cache;
    try {
        cache = await caches.open(CACHE_NAME);
        const hit = await cache.match(request);
        if (hit) return hit;
    } catch (_) { /* storage unavailable: use the network */ }
    const response = await fetch(request);
    if (cache && response.ok && response.type === 'basic' && !response.redirected) {
        try { await cache.put(request, response.clone()); } catch (_) { /* storage unavailable */ }
    }
    return response;
}
self.addEventListener('fetch', event => {
    const request = event.request;
    const url = new URL(request.url);
    if (request.method !== 'GET' || url.origin !== self.location.origin) return;
    if (request.mode === 'navigate') {
        event.respondWith(fetch(request).catch(offlineNavigation));
    } else if (STATIC_ASSETS.has(url.pathname + url.search)) {
        event.respondWith(staticResponse(request));
    }
});
