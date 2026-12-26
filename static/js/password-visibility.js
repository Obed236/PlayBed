(() => {
    const controls = [];
    document.querySelectorAll('button[data-toggle-password]').forEach(button => {
        const input = document.getElementById(button.dataset.togglePassword);
        if (!input || input.tagName !== 'INPUT' || input.type !== 'password' ||
            button.closest('form') !== input.closest('form')) return;
        const label = input.labels && input.labels[0];
        const description = label ? label.textContent.trim().toLowerCase() : 'le mot de passe';
        const setVisible = visible => {
            input.type = visible ? 'text' : 'password';
            button.textContent = visible ? 'Masquer' : 'Afficher';
            button.setAttribute('aria-label', (visible ? 'Masquer ' : 'Afficher ') + description);
        };
        button.hidden = false;
        setVisible(false);
        button.addEventListener('click', () => setVisible(input.type === 'password'));
        input.form?.addEventListener('submit', () => setVisible(false));
        controls.push(setVisible);
    });
    function hideAll() { controls.forEach(setVisible => setVisible(false)); }
    window.addEventListener('pagehide', hideAll);
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) hideAll();
    });
})();
