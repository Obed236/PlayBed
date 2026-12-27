(() => {
    const input = document.getElementById('guest-pseudo');
    const link = document.getElementById('guest-account-link');
    if (!input || !link) return;
    // The existing server-rendered, same-site account destination is fixed.
    // Carry only a syntactically valid typed pseudo, not a credential or proof.
    const destination = new URL(link.href, location.href);
    function update() {
        const alias = input.value.trim().toLowerCase();
        if (/^[a-z0-9_]{3,18}$/.test(alias)) destination.searchParams.set('pseudo', alias);
        else destination.searchParams.delete('pseudo');
        link.href = destination.href;
    }
    input.addEventListener('input', update);
    input.addEventListener('change', update);
})();
