"""Verify the bundled app without a Flask server or Internet."""
import os
import json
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
    catalogue=json.loads((root/"catalogue.json").read_text())
    assert len(set(catalogue["games"]))==len(catalogue["games"])
    assert set(catalogue["offline"])=={p.stem for p in (root/"games").glob("*.html")}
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
            page.add_init_script("""window.pushPermissionRequests = 0;
                if ('Notification' in window) Notification.requestPermission = () => {
                    window.pushPermissionRequests++; return Promise.resolve('denied');
                };""")
            page.goto(base+"/index.html")
            expect(page.locator(".card")).to_have_count(24)
            expect(page.locator("#results")).to_have_text(f"{len(catalogue['games'])} jeux · 1 à 24")
            # Compare the complete bundled metadata with the published inventory,
            # then sample page boundaries without rendering the entire catalogue.
            entries=[]
            for path in sorted((root/'catalogue').glob('chunk-*.js')):
                entries.extend(json.loads(path.read_text().split('.push(',1)[1][:-3]))
            assert [g['slug'] for g in entries] == catalogue['games']
            assert sorted(g['slug'] for g in entries if g['offline']) == catalogue['offline']
            assert {g['cover'] for g in entries} == {p.name for p in (root/'covers').glob('*.svg')}
            for path in (root/'covers').glob('*.svg'):
                assert hashlib.sha256(path.read_bytes()).hexdigest()[:24] == path.stem
            assert page.locator('.card').evaluate_all('(cards)=>cards.map(card=>card.dataset.slug)') == catalogue['games'][:24]
            page.locator('#page-next').click()
            assert page.locator('#catalogue-heading').evaluate('e=>e===document.activeElement')
            assert page.locator('.card').evaluate_all('(cards)=>cards.map(card=>card.dataset.slug)') == catalogue['games'][24:48]
            page.locator('#page-prev').click()
            expect(page.locator('#page-number')).to_contain_text('1 /')
            # All four released Originals remain online-only. Intercept the
            # exact canonical destination in the test browser, without traffic
            # to production or exposing a native bridge to remote game code.
            originals = [('courrier-des-iles', 'Courrier des îles'), ('reflets-polaires', 'Reflets polaires'),
                         ('forge-des-marees', 'Forge des marées'), ('orbite-fugace', 'Orbite fugace')]
            for slug, title in originals:
                assert slug in catalogue['games'] and slug not in catalogue['offline']
                page.locator('#search').fill(title)
                game=page.locator(f'.card[data-slug="{slug}"]')
                expect(game).to_have_attribute('data-offline','false')
                expect(game.locator('.badges')).to_contain_text('Connexion requise')
                target=f'https://playbed.fr/start/{slug}'
                expect(game.locator('.cover')).to_have_attribute('href',target)
                handled=[]
                def mock_online(route):
                    handled.append(route.request.url)
                    route.fulfill(status=200,content_type='text/html',body='<p>Web destination test</p>')
                page.route(target,mock_online)
                game.locator('.cover').click()
                page.wait_for_url(target)
                assert handled==[target]
                page.unroute(target,mock_online)
                page.goto(base+'/index.html')
            page.locator('#search').fill('2048')
            expect(page.locator('.card')).to_have_count(1)
            page.locator('#search').fill('')
            # Optional preferences need explicit local choices. Inactive push
            # never asks OS/browser permissions or registers with a provider.
            page.locator('#settings').click()
            expect(page.locator('#push-service-status')).to_have_text('Service non disponible dans cette version')
            for selector in ('#remember-recent','#notification-invites','#notification-turns'):
                expect(page.locator(selector)).not_to_be_checked()
            page.locator('#notification-invites').check()
            page.locator('#notification-turns').check()
            expect(page.locator('#privacy-save-status')).to_have_text('Préférence enregistrée sur cet appareil.')
            assert page.evaluate('window.pushPermissionRequests') == 0
            page.locator('#close-settings').click()
            page.reload()
            page.locator('#settings').click()
            expect(page.locator('#notification-invites')).to_be_checked()
            expect(page.locator('#notification-turns')).to_be_checked()
            page.locator('#notification-invites').uncheck()
            page.locator('#notification-turns').uncheck()
            assert page.evaluate('window.pushPermissionRequests') == 0
            page.locator('#close-settings-top').click()

            page.locator("#search").fill("2048")
            expect(page.locator('.card[data-offline="true"]')).to_have_count(1)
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
            expect(page.locator(".card:visible")).to_have_count(24)
            expect(page.locator("#results")).to_have_text(f"{len(catalogue['offline'])} jeux · 1 à 24")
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
            expect(page.locator('#recent')).to_be_hidden()
            assert page.evaluate("localStorage.getItem('pb-mobile:recent')===null")
            page.locator('#settings').click()
            page.locator('#remember-recent').check()
            page.locator('#close-settings').click()
            page.locator("#search").fill("2048")
            page.locator('.card[data-slug="2048"] .cover').click()
            page.locator(".puzzle-exit").click()
            expect(page.locator("#recent-games a").first).to_have_text("2048")
            page.locator("#settings").click()
            page.locator('#remember-recent').uncheck()
            assert page.evaluate("localStorage.getItem('pb-mobile:recent')===null")
            expect(page.locator('#recent')).to_be_hidden()
            assert page.evaluate("localStorage.getItem('pb-mobile:favorites')!==null")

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
            assert page.evaluate("localStorage.getItem('pb-mobile:privacy:v1')===null")
            page.locator('#settings').click()
            for selector in ('#remember-recent','#notification-invites','#notification-turns'):
                expect(page.locator(selector)).not_to_be_checked()
            assert page.evaluate('window.pushPermissionRequests') == 0
            page.locator('#close-settings').click()
            assert not errors,errors
            assert not external,external
            assert not failures,failures
            browser.close()
        print(f"{len(catalogue['games'])} cartes, {len(catalogue['offline'])} jeux embarqués ouverts sans réseau externe ; recherche, favoris, retour, réglages, consentement local, absence de push, 2048, morpion et démineur testés.")
    finally:server.shutdown()

if __name__=="__main__":main()
