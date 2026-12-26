"""Verify the bundled app without a Flask server or Internet."""
import os
import hashlib
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parent/"www"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":390,"height":844})
            errors=[]; external=[]; failures=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.on("response", lambda r: failures.append(r.url) if r.status>=400 else None)
            def guard(route):
                if route.request.url.startswith(base+"/"): route.continue_()
                else:external.append(route.request.url);route.abort()
            page.route("**/*",guard)
            page.goto(base+"/index.html")
            expect(page.locator(".card")).to_have_count(100)
            expect(page.locator('.card[data-offline="true"]')).to_have_count(51)
            page.locator('.card[data-slug="2048"] .cover').click()
            expect(page.locator('#notice')).to_have_text('Associe ton compte pour jouer.')
            page.goto(base+'/games/2048.html')
            expect(page.locator('#account-heading')).to_be_visible()
            # The native transport is mocked only in this browser test; the real
            # Flask endpoints and account verification are tested separately.
            pairing={"challenge":"", "confirmed":False}
            headers={"Access-Control-Allow-Origin":base,"Access-Control-Allow-Methods":"POST, OPTIONS","Access-Control-Allow-Headers":"Content-Type"}
            def pair_api(route):
                if route.request.method=="OPTIONS":
                    route.fulfill(status=204,headers=headers);return
                data=route.request.post_data_json
                if route.request.url.endswith("/start"):
                    pairing["challenge"]=data["challenge"]
                    route.fulfill(status=201,headers=headers,json={"expires_in":600});return
                assert hashlib.sha256(data["verifier"].encode()).hexdigest()==pairing["challenge"]
                route.fulfill(status=200 if pairing["confirmed"] else 202,headers=headers,json={"handle":"@mobiletest","expires_in":604800,"local_only":True} if pairing["confirmed"] else {"status":"pending"})
            page.route("https://playbed.fr/api/mobile/pair/**",pair_api)
            page.locator('#pair-start').click()
            expect(page.locator('#pair-code')).to_contain_text('Code de vérification')
            assert pairing["challenge"][:6].upper() in page.locator('#pair-code').text_content()
            page.evaluate("window.open=(url)=>{window.testPairUrl=url;}")
            page.locator('#pair-open').click()
            assert page.evaluate('window.testPairUrl').endswith(pairing['challenge'])
            page.locator('#pair-check').click()
            expect(page.locator('#notice')).to_contain_text('Confirme d’abord')
            pairing['confirmed']=True
            page.locator('#pair-check').click()
            expect(page.locator('#account-status')).to_contain_text('@mobiletest')
            page.unroute("https://playbed.fr/api/mobile/pair/**",pair_api)
            page.reload()
            expect(page.locator('#account-status')).to_contain_text('@mobiletest')
            page.locator('.filters [data-filter="offline"]').click()
            expect(page.locator(".card:visible")).to_have_count(51)
            page.locator("#search").fill("2048")
            expect(page.locator(".card:visible")).to_have_count(1)
            page.locator('.card[data-slug="2048"] .favorite').click()
            page.locator('.filters [data-filter="favorite"]').click()
            expect(page.locator(".card:visible")).to_have_count(1)
            page.locator('.card[data-slug="2048"] .cover').click()
            expect(page.locator(".puzzle-tile")).to_have_count(16)
            for key in ["ArrowLeft","ArrowUp","ArrowRight"]:page.keyboard.press(key)
            assert page.locator('.puzzle-tile:not([data-value="0"])').count()>=2
            page.locator("#puzzle-new").click()
            expect(page.locator('#puzzle-score')).to_have_text('0')
            page.locator(".puzzle-exit").click()
            expect(page.locator("#recent-games a").first).to_have_text("2048")
            page.locator("#settings").click()
            expect(page.locator("#settings-panel")).to_be_visible()
            page.locator("#haptics").uncheck();page.locator("#close-settings").click()
            page.reload();page.locator("#settings").click()
            expect(page.locator("#haptics")).not_to_be_checked()
            page.locator("#close-settings").click()
            page.context.set_offline(False)
            for path in sorted((root/"games").glob("*.html")):
                before=len(errors)
                result=page.goto(base+"/games/"+path.name)
                assert result.status==200,path.name
                expect(page.locator("main")).to_be_visible()
                assert len(errors)==before,(path.name,errors[before:])
            page.goto(base+"/games/morpion.html")
            page.locator('[data-mode=local]').click()
            for i in [0,3,1,4,2]:page.locator(".casual-cell").nth(i).click()
            expect(page.locator("#casual-status")).to_have_text("X gagne la manche")
            page.goto(base+"/games/demineur.html")
            expect(page.locator(".puzzle-mine")).to_have_count(64)
            page.locator(".puzzle-mine").first.click()
            assert page.locator(".puzzle-mine.is-revealed").count()>=1
            page.goto(base+"/index.html")
            page.set_viewport_size({"width":320,"height":700})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator('#settings').click()
            page.locator('#local-forget').click()
            page.locator('#forget-yes').click()
            expect(page.locator('#account-status')).to_contain_text('Associe ton compte')
            assert page.evaluate("localStorage.getItem('pb-mobile:account')===null")
            assert not errors,errors
            assert not external,external
            assert not failures,failures
            browser.close()
        print("100 cartes, 51 jeux embarqués ouverts sans réseau externe ; recherche, favoris, retour, réglages, 2048, morpion et démineur testés.")
    finally:server.shutdown()

if __name__=="__main__":main()
