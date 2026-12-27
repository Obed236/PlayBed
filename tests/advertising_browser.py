"""Use a mock CMP/ad provider: do not generate real publisher traffic."""
import os
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch

TEMP = tempfile.TemporaryDirectory()
os.environ.update(PLAYBED_SQLITE_PATH=str(Path(TEMP.name) / "ads.db"),
                  SECRET_KEY="ads-test", SESSION_COOKIE_SECURE="0", DATABASE_URL="")
from app import app

MOCK = """
window.defaultConsentAtProvider = window.dataLayer.some(x => x[0] === 'consent' && x[1] === 'default' && x[2].ad_storage === 'denied');
window.adRequests = 0;
window.revocationRequests = 0;
window.__tcfapi = (command, version, callback) => {
    if(command === 'addEventListener') window.deliverConsent = callback;
};
window.adsbygoogle = { push() {
    window.adRequests++;
    const unit = document.querySelector('ins.adsbygoogle');
    unit.style.height = '90px';
    unit.dataset.adStatus = 'filled';
}};
window.googlefc = { callbackQueue: { push(fn) { fn(); }}, showRevocationMessage() { window.revocationRequests++; }};
"""
def consent(page, allowed, status="useractioncomplete"):
    page.evaluate("""([allowed,status]) => deliverConsent({gdprApplies: true, cmpStatus:'loaded',
      eventStatus: status, purpose:{consents:{1:allowed}}, vendor:{consents:{755:allowed}}}, true)""",
                  [allowed,status])

def main():
    app.config.update(PLAYBED_ADSENSE_ENABLED=True, PLAYBED_ADSENSE_HOME_SLOT="1234567890",
                      PLAYBED_ADSENSE_CATALOG_SLOT="1234567891")
    server = make_server("127.0.0.1", 0, app, threaded=True)
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as p:
            browser = launch(p)
            for width in (320, 390, 1440):
                page = browser.new_page(viewport={"width":width,"height":844}, reduced_motion="reduce")
                def handle(route):
                    url=route.request.url
                    if url.startswith(base+"/"):
                        route.continue_()
                    elif url.startswith("https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?"):
                        route.fulfill(status=200, content_type="application/javascript",body=MOCK)
                    else:
                        route.abort()
                page.route("**/*",handle)
                for path in ("/","/jeux"):
                    page.goto(base+path)
                    for _ in range(100):
                        if page.evaluate("typeof deliverConsent === 'function'"):
                            break
                        page.wait_for_timeout(50)
                    else:
                        raise AssertionError("CMP callback not registered")
                    assert page.evaluate("defaultConsentAtProvider")
                    placement=page.locator("[data-ad-placement]")
                    expect(placement).to_be_hidden()
                    consent(page,True,"cmpuishown")
                    assert page.evaluate("adRequests") == 0
                    consent(page,False)
                    assert page.evaluate("adRequests") == 0
                    expect(placement).to_be_hidden()
                    consent(page, True)
                    expect(placement).to_be_visible()
                    expect(placement.locator("ins.adsbygoogle")).to_have_count(1)
                    assert page.evaluate("adRequests") == 1
                    box=placement.bounding_box()
                    assert box['x']>=0 and box['x']+box['width']<=width+1
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
                    consent(page,True)
                    assert page.evaluate("adRequests") == 1
                    page.evaluate("document.querySelector('ins.adsbygoogle').dataset.adStatus='unfilled'")
                    expect(placement).to_be_hidden()
                    # A user's withdrawal removes any previously requested ad.
                    consent(page,False)
                    expect(placement.locator("ins")).to_have_count(0)
                    consent(page,True)
                    assert page.evaluate("adRequests") == 1
                    if width < 800:
                        page.locator("#pbMobileMenuButton").click()
                        page.locator("#pbMobileDrawer [data-ad-privacy-link]").click()
                    else:
                        page.locator("footer [data-ad-privacy-link]").click()
                    assert page.evaluate("revocationRequests") == 1
                page.goto(base+"/compte")
                page.locator("[data-account-view=register]").click()
                form=page.locator("form").filter(has=page.locator('input[value="register"]'))
                form.locator("[name=handle]").fill(f"ads_test_{width}")
                form.locator("[name=password]").fill("ads-test-only-password")
                form.get_by_role("button",name="Créer un compte").click()
                expect(page.locator("#recovery-code")).to_be_visible()
                page.goto(base+"/ludo")
                assert page.url.endswith("/ludo")
                assert not page.locator("[data-ad-placement]").count()
                assert not page.locator("[data-playbed-adsense]").count()
                page.close()
            browser.close()
    finally:
        server.shutdown()
    print("Consent, one request, withdrawal, no-fill, mobile/desktop, and ad-free play passed.")

if __name__ == "__main__":
    main()
