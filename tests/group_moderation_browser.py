"""Mobile UI smoke through actual account, Party, Imposteur and class forms."""
import os
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server


def run():
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"moderation.db"),DATABASE_URL="",
                          SECRET_KEY="group-moderation-test",SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),args=["--no-sandbox"])
                pages=[browser.new_page(viewport={"width":390,"height":844},reduced_motion="reduce") for _ in range(3)]
                errors=[]
                for page,name in zip(pages,("partyhost","partyalex","partysacha")):
                    page.on("pageerror",lambda error:errors.append(str(error)))
                    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                    page.goto(base+"/compte")
                    form=page.locator("form").filter(has=page.locator('input[name=mode][value=register]'))
                    form.locator('input[name=handle]').fill(name)
                    form.locator('input[name=password]').fill("safe-test-password-2026")
                    form.get_by_role("button",name="Créer un compte",exact=True).click()
                    expect(page.locator("body")).to_contain_text(name)
                host,p1,p2=pages
                host.goto(base+"/party")
                host.locator('input[name=game][value=dessin]').check()
                host.get_by_role("button",name="Créer le salon").click()
                for player in (p1,p2):
                    player.goto(host.url)
                    player.get_by_role("button",name="Rejoindre",exact=True).click()
                expect(host.locator("#next")).to_be_enabled(timeout=8000)
                host.locator("#next").click()
                expect(host.locator("#party-drawing")).to_be_visible(timeout=8000)
                # Exactly one player has the drawing controls.
                expect(p1.locator('#party-drawing')).to_be_visible(timeout=8000)
                expect(p2.locator('#party-drawing')).to_be_visible(timeout=8000)
                artist,observer,artist_name=(p1,p2,"@partyalex") if p1.locator("#party-drawing-actions").is_visible() else (p2,p1,"@partysacha")
                canvas=artist.locator("#party-drawing-canvas")
                canvas.scroll_into_view_if_needed();box=canvas.bounding_box()
                artist.mouse.move(box["x"]+20,box["y"]+20);artist.mouse.down()
                artist.mouse.move(box["x"]+80,box["y"]+80,steps=6);artist.mouse.up()
                artist.locator("#party-drawing-submit").click()
                expect(host.locator("#party-drawing-canvas polyline")).to_have_count(1,timeout=8000)
                host.locator("#party-moderation summary").click()
                host.once("dialog",lambda dialog:dialog.accept())
                host.locator("#party-moderation-content").get_by_role("button",name="Signaler le contenu").click()
                expect(host.locator("#party-moderation-status")).to_have_text("Signalement envoyé.")
                row=host.locator("#party-moderation-players .room-moderation-item").filter(has_text=artist_name)
                host.once("dialog",lambda dialog:dialog.accept())
                row.get_by_role("button",name="Bloquer",exact=True).click()
                expect(host.locator("#party-drawing-canvas polyline")).to_have_count(0)
                expect(observer.locator("#party-drawing-canvas polyline")).to_have_count(1)
                row.get_by_role("button",name="Débloquer",exact=True).click()
                expect(host.locator("#party-drawing-canvas polyline")).to_have_count(1)
                expect(host.locator("main")).to_contain_text("Sécurité du salon")
                assert host.evaluate("document.documentElement.scrollWidth<=innerWidth")

                host.goto(base+"/imposteur/creer")
                host.locator("#visibility").select_option("private")
                host.get_by_role("button",name="Créer la salle").click()
                p1.goto(host.url)
                p1.locator("#privateCode").fill(host.url.rsplit("/",1)[1])
                p1.locator('form[action="/imposteur/rejoindre"]').get_by_role("button",name="Rejoindre").click()
                p1.locator('input[name=message]').fill("Un message du salon")
                p1.locator('form[action$="/chat"]').get_by_role("button",name="Envoyer").click()
                expect(host.locator(".im-chat")).to_contain_text("Un message du salon",timeout=9000)
                host.once("dialog",lambda dialog:dialog.accept())
                host.locator(".im-chat").get_by_role("button",name="Signaler ce message").click()
                expect(host.locator("main")).to_contain_text("Signalement envoyé.")
                host.get_by_text("Sécurité du salon",exact=True).click()
                host.once("dialog",lambda dialog:dialog.accept())
                host.get_by_role("button",name="Bloquer",exact=True).click()
                expect(host.locator(".im-chat")).not_to_contain_text("Un message du salon")
                host.get_by_text("Sécurité du salon",exact=True).click()
                host.get_by_role("button",name="Débloquer",exact=True).click()
                expect(host.locator(".im-chat")).to_contain_text("Un message du salon")

                host.goto(base+"/action-verite/classe/creer")
                host.locator("#creatorAge").fill("20")
                host.get_by_role("button",name="Créer ma classe").click()
                p1.goto(host.url)
                p1.locator("#joinAge").fill("20")
                p1.get_by_role("button",name="Rejoindre la classe").click()
                expect(host.get_by_role("button",name="Démarrer Action ou Vérité")).to_be_enabled(timeout=9000)
                host.get_by_role("button",name="Démarrer Action ou Vérité").click()
                host.get_by_role("button",name="Vérité",exact=True).click()
                host.locator("#avAnswer").fill("Une réponse en classe")
                host.get_by_role("button",name="Envoyer ma réponse").click()
                expect(p1.locator(".av-response-card")).to_contain_text("Une réponse en classe",timeout=9000)
                p1.once("dialog",lambda dialog:dialog.accept())
                p1.get_by_role("button",name="Signaler cette réponse").click()
                expect(p1.locator("main")).to_contain_text("Signalement envoyé.")
                p1.get_by_text("Sécurité de la classe",exact=True).click()
                p1.once("dialog",lambda dialog:dialog.accept())
                p1.get_by_role("button",name="Bloquer",exact=True).click()
                expect(p1.locator(".av-response-card")).to_contain_text("Contenu masqué")
                expect(p1.locator(".av-response-card")).not_to_contain_text("Une réponse en classe")
                expect(host.locator(".av-response-card")).to_contain_text("Une réponse en classe")
                assert p1.evaluate("document.documentElement.scrollWidth<=innerWidth")
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown();worker.join(timeout=3)
    print("Party dessin, Imposteur discussion, Action ou Vérité réponse : signaler, bloquer et reprendre, trois navigateurs mobiles OK")


if __name__=="__main__":
    run()
