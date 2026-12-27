/* A decorative signature, never a gameplay gate or a clock. */
(() => {
    'use strict';
    const settings = document.currentScript?.dataset || {};
    const navigation = performance.getEntriesByType?.('navigation')?.[0]?.type;
    const restored = navigation === 'reload' || navigation === 'back_forward';
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)');
    let card = null, expiry = null, previous = null, initialInput = false;
    const hide = () => {
        if (expiry !== null) clearTimeout(expiry);
        expiry = null;
        if (card) card.remove();
        card = null;
    };
    function show() {
        if (document.hidden || reduced?.matches || card) return;
        card = document.createElement('div');
        card.className = 'pb-game-launch';
        card.setAttribute('aria-hidden', 'true');
        card.setAttribute('inert', '');
        const mark = document.createElement('span');
        mark.className = 'pb-game-launch-mark';
        mark.textContent = 'P';
        const words = document.createElement('span');
        words.className = 'pb-game-launch-words';
        const name = document.createElement('strong');
        name.textContent = 'PLAYBED';
        const studio = document.createElement('small');
        studio.textContent = 'STUDIO';
        words.append(name, studio);
        card.append(mark, words);
        card.addEventListener('animationend', hide, {once:true});
        (document.fullscreenElement || document.body).append(card);
        expiry = setTimeout(hide, 1150);
    }
    // Never swallow an input, alter focus, wait for a timer or pause a game.
    for (const event of ['pointerdown', 'keydown', 'focusin', 'pagehide']) {
        window.addEventListener(event, () => {
            if (event === 'pointerdown' || event === 'keydown') initialInput = true;
            hide();
        }, {capture:true, passive:true});
    }
    document.addEventListener('visibilitychange', () => { if (document.hidden) hide(); });
    reduced?.addEventListener?.('change', event => { if (event.matches) hide(); });

    // Real room transitions only. A first online snapshot can be reconnecting,
    // a score/revision can change without a new match, and each poll is silent.
    function phase(value, freshLocal = false, explicit = false) {
        if (!['waiting', 'playing', 'finished'].includes(value)) return;
        const old = previous;
        previous = value;
        if (value === 'playing' &&
            (old === 'waiting' || old === 'finished' || (old === null && (explicit || freshLocal && !restored)))) show();
    }
    window.PlayBedLaunch = Object.freeze({phase, reset() { previous = null; hide(); }});

    if (settings.launchMode === 'entry' && !restored) {
        // Defer only the decorative draw until all the game's own deferred
        // scripts have initialized. A first input before then wins priority.
        const entry = () => { if (!initialInput) show(); };
        if (document.readyState === 'complete') entry();
        else document.addEventListener('DOMContentLoaded', entry, {once:true});
    }
    if (settings.launchMode === 'server-room') {
        // Only a transient phase word, never a room code, alias, proof or score.
        // PRG rounds render a new document, so their phase must survive them.
        const kind = settings.launchKind;
        const value = settings.launchPhase;
        if (['av-local','av-room','imposteur'].includes(kind) &&
            ['waiting','playing','finished'].includes(value)) {
            let old = null;
            try {
                const key = 'pb-launch-phase-' + kind;
                old = sessionStorage.getItem(key);
                sessionStorage.setItem(key, value);
            } catch (_) { /* Private/denied storage never affects gameplay. */ }
            // The other players' real lobby→match transition can arrive via
            // an automatic reload. Ordinary reloads of an already active
            // match stay silent; a different room/tab is not a transition.
            let sameRoute = navigation === 'reload';
            try {
                const prior = new URL(document.referrer);
                sameRoute ||= prior.origin === location.origin && prior.pathname === location.pathname;
            } catch (_) { /* A missing referrer is not proof of a launch. */ }
            if (navigation !== 'back_forward' && sameRoute && value === 'playing' &&
                (old === 'waiting' || old === 'finished')) show();
        }
    }
})();
