/* The Google CMP supplies consent; no fabricated consent or repeated ad requests. */
(() => {
    'use strict';
    const section = document.querySelector('[data-ad-placement]');
    if (!section) return;
    let requested = false;
    let listenerAttached = false;
    let consent = false;

    function requestDisplay() {
        if (requested || !consent || !navigator.onLine || document.visibilityState === 'hidden') return;
        // Don't request an ad on an invisible or too narrow surface.
        if (section.parentElement.clientWidth < 250) return;
        requested = true;
        const unit = document.createElement('ins');
        unit.className = 'adsbygoogle';
        unit.dataset.adClient = section.dataset.publisher;
        unit.dataset.adSlot = section.dataset.adSlot;
        unit.dataset.adFormat = 'horizontal';
        unit.dataset.fullWidthResponsive = 'true';
        section.querySelector('.pb-ad-content').append(unit);
        section.hidden = false;
        try {
            (window.adsbygoogle = window.adsbygoogle || []).push({});
        } catch (_) {
            section.hidden = true;
        }
    }

    function onConsent(data, success) {
        if (!success || !data || data.cmpStatus !== 'loaded') return;
        if (data.eventStatus !== 'tcloaded' && data.eventStatus !== 'useractioncomplete') return;
        // Google Advertising Products is vendor 755. Let the certified CMP/Google
        // enforce all further purpose, vendor, region and policy requirements.
        consent = data.gdprApplies === false || (
            data.gdprApplies === true &&
            data.purpose?.consents?.[1] === true &&
            data.vendor?.consents?.[755] === true
        );
        if (!consent && requested) {
            // Withdrawn consent: stop displaying the current ad and never issue
            // another display request on this page, even after re-consent.
            section.querySelector('.pb-ad-content').replaceChildren();
            section.hidden = true;
        }
        requestDisplay();
    }

    function waitForCMP(attempt = 0) {
        if (listenerAttached) return;
        if (typeof window.__tcfapi === 'function') {
            listenerAttached = true;
            window.__tcfapi('addEventListener', 2, onConsent);
        } else if (attempt < 120) {
            setTimeout(() => waitForCMP(attempt + 1), 250);
        }
    }
    waitForCMP();
    document.addEventListener('visibilitychange', requestDisplay);
    window.addEventListener('online', requestDisplay);

    function showPrivacy() {
        const fc = window.googlefc;
        if (fc && typeof fc.callbackQueue?.push === 'function' && typeof fc.showRevocationMessage === 'function') {
            fc.callbackQueue.push(fc.showRevocationMessage);
            return true;
        }
        return false;
    }
    function openPrivacy(event) {
        event.preventDefault();
        if (showPrivacy()) return;
        // If a blocker or slow network prevents the CMP from loading, explain it.
        const status = document.createElement('p');
        status.setAttribute('role', 'status');
        status.className = 'library-note';
        status.textContent = 'Les paramètres publicitaires ne sont pas disponibles pour le moment. Tu peux continuer à jouer.';
        if (!document.querySelector('[data-ad-privacy-status]')) {
            status.dataset.adPrivacyStatus = '';
            event.currentTarget.after(status);
        }
    }
    document.querySelectorAll('[data-ad-privacy-link]').forEach(link => link.addEventListener('click', openPrivacy));
    if (location.hash === '#publicite') {
        let retries = 0;
        function reopen() {
            if (!showPrivacy() && retries++ < 60) setTimeout(reopen, 250);
        }
        reopen();
    }
})();
