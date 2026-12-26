(() => {
    const body = document.body;
    if (!body) return;
    const nav = document.querySelector('.pb-mobile-nav');
    if (!nav) return;
    const links = Array.from(nav.querySelectorAll('.pb-mobile-link'));
    if (links.length < 2) return;

    // Swipe is a shortcut between top-level tabs, not a way to leave a game,
    // a private room, a detail page or an account form during interaction.
    const safePaths = new Set(['/', '/jeux', '/salles', '/classement', '/profil']);
    const coarsePointer = window.matchMedia('(pointer: coarse)');
    const mobileViewport = window.matchMedia('(max-width: 820px)');
    const safeSurface = () => safePaths.has(window.location.pathname) &&
        coarsePointer.matches && mobileViewport.matches && nav.getClientRects().length > 0 &&
        !nav.inert && !body.classList.contains('pb-immersive-page') &&
        !body.classList.contains('pb-drawer-open') &&
        !document.querySelector('dialog[open], [role="dialog"][aria-modal="true"]:not([aria-hidden="true"]):not([hidden])');

    const interactive = (target) => !target?.closest || Boolean(target.closest(
        'form, input, textarea, select, button, a, label, summary, canvas, iframe, table, .table-wrap, ' +
        '[contenteditable]:not([contenteditable="false"]), [role="button"], [role="link"], ' +
        '[role="tab"], [role="slider"], [role="dialog"], [data-no-swipe], [inert], .pb-mobile-drawer-backdrop'
    ));
    const activeIndex = () => {
        const marked = links.filter(link => link.classList.contains('is-active'));
        const current = links.filter(link => link.getAttribute('aria-current'));
        return marked.length === 1 && current.length === 1 && marked[0] === current[0] &&
            current[0].getAttribute('aria-current') === 'page' ? links.indexOf(current[0]) : -1;
    };
    let gesture = null;
    let pending = null;
    let animationClass = null;
    const cancel = () => {
        gesture = null;
        if (pending !== null) window.clearTimeout(pending);
        pending = null;
        if (animationClass) body.classList.remove(animationClass);
        animationClass = null;
    };

    document.addEventListener('touchstart', event => {
        cancel();
        if (event.touches.length !== 1 || !safeSurface() || interactive(event.target)) return;
        const index = activeIndex();
        if (index < 0) return;
        const touch = event.touches[0];
        gesture = {id: touch.identifier, x: touch.clientX, y: touch.clientY,
            url: window.location.href, index};
    }, { passive: true });

    document.addEventListener('touchcancel', cancel, { passive: true });
    window.addEventListener('pagehide', cancel);

    document.addEventListener('touchend', event => {
        const started = gesture;
        gesture = null;
        if (!started || event.touches.length !== 0 || event.changedTouches.length !== 1 ||
            !safeSurface() || interactive(event.target) || window.location.href !== started.url ||
            activeIndex() !== started.index) return;
        const touch = event.changedTouches[0];
        if (touch.identifier !== started.id) return;
        const dx = touch.clientX - started.x;
        const dy = touch.clientY - started.y;
        if (Math.abs(dx) < 70 || Math.abs(dx) <= Math.abs(dy) * 1.35) return;
        const next = started.index + (dx < 0 ? 1 : -1);
        if (next < 0 || next >= links.length || !links[next].href) return;
        const destination = links[next].href;
        animationClass = dx < 0 ? 'pb-swipe-left' : 'pb-swipe-right';
        body.classList.add(animationClass);
        pending = window.setTimeout(() => {
            pending = null;
            // A modal/route/viewport can still change in the short delay.
            if (safeSurface() && window.location.href === started.url && activeIndex() === started.index) {
                window.location.href = destination;
            }
            cancel();
        }, 90);
    }, { passive: true });
})();
