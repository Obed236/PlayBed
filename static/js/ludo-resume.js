(() => {
    // Safari and other browsers may restore a previous document from the
    // back/forward cache despite a fresh game state on the server.
    if (location.pathname !== '/' && location.pathname !== '/ludo') return;
    window.addEventListener('pageshow', event => {
        if (!event.persisted) return;
        const link = document.querySelector('[data-ludo-resume]');
        if (!link) return;
        link.remove();
        location.reload();
    });
})();
