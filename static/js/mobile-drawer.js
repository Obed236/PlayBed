(() => {
    const drawer = document.getElementById('pbMobileDrawer');
    const backdrop = document.getElementById('pbMobileDrawerBackdrop');
    const openButton = document.getElementById('pbMobileMenuButton');
    const closeButton = document.getElementById('pbMobileDrawerClose');

    if (!drawer || !backdrop || !openButton || !closeButton) return;

    const background = [...document.body.children].filter(element =>
        element !== drawer && element !== backdrop && !element.inert && !element.contains(drawer));

    const openDrawer = () => {
        drawer.inert = false;
        const scroll = drawer.querySelector('.pb-drawer-sections');
        if (scroll) scroll.scrollTop = 0;
        background.forEach(element => { element.inert = true; });
        drawer.classList.add('is-open');
        backdrop.classList.add('is-open');
        drawer.setAttribute('aria-hidden', 'false');
        openButton.setAttribute('aria-expanded', 'true');
        document.body.classList.add('pb-drawer-open');
        closeButton.focus({ preventScroll: true });
    };

    const closeDrawer = () => {
        background.forEach(element => { element.inert = false; });
        drawer.inert = true;
        drawer.classList.remove('is-open');
        backdrop.classList.remove('is-open');
        drawer.setAttribute('aria-hidden', 'true');
        openButton.setAttribute('aria-expanded', 'false');
        document.body.classList.remove('pb-drawer-open');
        openButton.focus({ preventScroll: true });
    };

    openButton.addEventListener('click', openDrawer);
    closeButton.addEventListener('click', closeDrawer);
    backdrop.addEventListener('click', closeDrawer);

    drawer.addEventListener('click', (event) => {
        if (event.target.closest('a')) closeDrawer();
    });

    const focusable = () => [...drawer.querySelectorAll('a[href],button:not(:disabled),[tabindex="0"]')]
        .filter(item => item.getClientRects().length && !item.hidden);

    document.addEventListener('keydown', event => {
        if (drawer.inert) return;
        if (event.key === 'Escape') {
            closeDrawer();
        } else if (event.key === 'Tab') {
            const items = focusable();
            const first = items[0], last = items.at(-1);
            if (!drawer.contains(document.activeElement) ||
                document.activeElement === (event.shiftKey ? first : last)) {
                event.preventDefault();
                (event.shiftKey ? last : first)?.focus();
            }
        }
    });
    window.addEventListener('resize', () => {
        if (!drawer.inert && !openButton.getClientRects().length) closeDrawer();
    });
})();
