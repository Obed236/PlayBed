(() => {
    "use strict";
    const key = "playbed-theme";
    function applyTheme() {
        let saved;
        try { saved = window.localStorage.getItem(key); } catch (_) { /* storage unavailable */ }
        document.documentElement.dataset.theme = saved === "light" ? "light" : "dark";
    }
    applyTheme();
    // Another PlayBed tab may change its existing preference, or remove it.
    window.addEventListener("storage", event => {
        if (event.key !== key && event.key !== null) return;
        try {
            if (event.storageArea !== window.localStorage) return;
        } catch (_) { return; }
        applyTheme();
    });
    // A cached document can return after the preference changed elsewhere.
    window.addEventListener("pageshow", event => {
        if (event.persisted) applyTheme();
    });
})();
