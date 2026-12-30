"""Test actual bundled catalogue invitation entry (no production access)."""
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch
root=Path(__file__).resolve().parent/"www"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            page=browser.new_page(viewport={"width":320,"height":700})
            requests=[];errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            def route(r):
                if r.request.url.startswith(base+"/"):r.continue_()
                else:
                    requests.append(r.request.url)
                    r.fulfill(status=200,content_type="text/html",body="<p>Mock web surface, authentication remains on server.</p>")
            page.route("**/*",route)
            page.goto(base+"/index.html")
            expect(page.locator("#invite-url")).not_to_be_visible()
            page.locator("#invitation-entry > summary").click()
            expect(page.locator("#invite-url")).to_be_visible()
            for value in ("https://playbed.fr/mobile/liaison?c=secret","https://playbed.fr/mobile/invitation/ludo/01234?token=secret","https://evil.test/mobile/invitation/ludo/01234","https://playbed.fr/ludo/ABCI2345"):
                page.locator("#invite-url").fill(value)
                page.locator("#open-invitation button").click()
                expect(page.locator("#notice")).to_contain_text("invalide")
                assert not requests
            page.locator("#invite-url").fill("https://playbed.fr/mobile/invitation/ludo/01234")
            page.locator("#open-invitation button").click()
            expect(page.locator("#invitation-panel")).to_be_visible()
            expect(page.locator("#invitation-detail")).to_contain_text("Ludo")
            assert not requests
            page.evaluate("window.dispatchEvent(new Event('offline'))")
            page.locator("#invitation-panel .primary").click()
            expect(page.locator("#invitation-detail")).to_contain_text("Connecte-toi à Internet")
            assert not requests
            page.evaluate("window.dispatchEvent(new Event('online'))")
            page.locator("#invitation-panel").get_by_text("Plus tard").click()
            expect(page.locator("#invitation-panel")).not_to_be_visible()
            page.locator("#invite-url").fill("https://playbed.fr/party/invite/ABCD23")
            page.locator("#open-invitation button").click()
            expect(page.locator("#invitation-detail")).to_contain_text("Un pseudo web suffit")
            assert not requests
            page.locator("#invitation-panel .primary").click()
            page.wait_for_url("https://playbed.fr/party/invite/ABCD23")
            assert requests==["https://playbed.fr/party/invite/ABCD23"]
            page.goto(base+"/index.html")
            expect(page.locator("#invite-url")).not_to_be_visible()
            page.locator("#invitation-entry > summary").click()
            expect(page.locator("#invite-url")).to_be_visible()
            assert page.evaluate("!Object.values(localStorage).some(x=>x.includes('ABCD23'))")
            page.locator("#invite-url").fill("https://playbed.fr/arcade/classics/echecs?join=01234")
            page.locator("#open-invitation button").click()
            expect(page.locator("#invitation-detail")).to_contain_text("Échecs")
            assert page.evaluate("!Object.values(localStorage).some(x=>x.includes('01234'))")
            page.locator("#invitation-panel .primary").click()
            page.wait_for_url("https://playbed.fr/arcade/classics/echecs?join=01234")
            assert requests==["https://playbed.fr/party/invite/ABCD23","https://playbed.fr/arcade/classics/echecs?join=01234"],requests
            page.goto(base+"/index.html")
            expect(page.locator("#invite-url")).not_to_be_visible()
            page.locator("#invitation-entry > summary").click()
            expect(page.locator("#invite-url")).to_be_visible()
            page.locator("#invite-url").fill("https://playbed.fr/ludo/ABCD2345")
            page.locator("#open-invitation button").click()
            expect(page.locator("#invitation-detail")).to_contain_text("Un pseudo web suffit")
            page.locator("#invitation-panel .primary").click()
            page.wait_for_url("https://playbed.fr/ludo/ABCD2345")
            assert requests[-1]=="https://playbed.fr/ludo/ABCD2345" and len(requests)==3
            assert not errors,errors
            browser.close()
        print("Invitations: 320px, saisie réelle, rejet, confirmation, hors ligne, annulation et destination canonique vérifiés.")
    finally:server.shutdown()

if __name__=="__main__":main()
