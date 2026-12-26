"""Actual candidate on isolated loopback with sandboxed Chromium only."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from sandboxed_chromium import launch

GAME=Path(__file__).resolve().parents[1]/"studio/games/depeches-codees"
PLAINTEXT=(
    ("LE SAC","LE SEL"),
    ("LE CHAT DORT","LE CHAT SORT"),
    ("UN RAT COURT","LE RAT SE CACHE"),
    ("LE TRAIN PART","LA PORTE GRINCE","LE TRAIN ROULE"),
    ("UN CHAT NOIR DORT","UN CHIEN BRUN JOUE","LE CHAT SUIT LE CHIEN"),
    ("LE VENT SOUFFLE","LA MER MONTE","LE PHARE BRILLE"),
    ("LA PLUIE TOMBE","LE CIEL RESTE GRIS","LE CHEMIN BRILLE"),
    ("LE FACTEUR SONNE","UN VOISIN OUVRE","LA LETTRE ARRIVE","LE GRAND JOURNAL GLISSE"),
)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path=="/favicon.ico":
            self.send_response(204);self.end_headers();return
        super().do_GET()


def exercise(browser,origin,width,height,levels):
    touch=width<700
    page=browser.new_page(viewport={"width":width,"height":height},is_mobile=touch,
                          has_touch=touch,reduced_motion="reduce" if width==320 else "no-preference")
    errors,external=[],[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    def guard(route):
        if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
        else:external.append(route.request.url);route.abort()
    page.route("**/*",guard)
    page.goto(origin)
    expect(page.get_by_role("heading",name="Les Dépêches codées")).to_be_visible()
    sym=lambda s:page.locator(f'button[data-symbol="{s}"]')
    letter=lambda l:page.locator(f'button[data-letter="{l}"]')
    def press(locator):
        if touch:locator.tap()
        else:locator.focus();page.keyboard.press("Enter")
    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
        for button in page.locator("button:visible,select:visible,summary:visible").all():
            rect=button.bounding_box()
            assert rect and min(rect["width"],rect["height"])>=44,(width,button.inner_text(),rect)
        for group in ("symbols","letters"):
            assert page.locator(f"#{group} button[tabindex='0']").count()==1
            assert page.locator(f"#{group}").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==6
    def positions(locators):
        return [loc.evaluate("(e)=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height]}") for loc in locators]
    def stable(locators,before):
        after=positions(locators)
        assert all(abs(a-b)<=.5 for aa,bb in zip(before,after) for a,b in zip(aa,bb)),(width,before,after)
    def witness(index):
        # Derive the mapping from the displayed ciphertext and independently
        # fixed plaintext fixtures. No game state/solution injection.
        codes=[" ".join(row.locator('.dispatch-line[data-kind="code"] .word').all_text_contents())
               for row in page.locator(".dispatch-row").all()]
        mapping={}
        for code,plain in zip(codes,PLAINTEXT[index],strict=True):
            assert len(code)==len(plain)
            for c,l in zip(code,plain):
                if c==" ":assert l==" ";continue
                assert c not in mapping or mapping[c]==l
                mapping[c]=l
        assert len(set(mapping.values()))==len(mapping)
        return mapping
    def select(index):
        page.locator("#scenario").select_option(str(index))
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        layout()
        return witness(index)
    def choose(s,l):
        press(sym(s));press(letter(l))
        expect(sym(s).locator("span")).to_have_text(l)
    def clear(s):
        press(sym(s));press(page.locator("#clear"))
        expect(sym(s).locator("span")).to_have_text("?")
    def solve(index,mapping,keyboard=False):
        if keyboard:
            page.locator('#symbols button[aria-pressed="true"]').focus()
            while page.locator("#validate").get_attribute("aria-disabled")=="true":
                s=page.evaluate("document.activeElement.dataset.symbol")
                assert s in mapping
                page.keyboard.press("Enter")
                assert page.evaluate("Boolean(document.activeElement.dataset.letter)")
                page.keyboard.press(mapping[s].lower())
                expect(sym(s).locator("span")).to_have_text(mapping[s])
        else:
            for s,l in mapping.items():
                if sym(s).get_attribute("data-locked")=="yes":continue
                if sym(s).locator("span").inner_text()==l:continue
                choose(s,l)
        readings=[" ".join(row.locator('.dispatch-line[data-kind="reading"] .word').all_text_contents())
                  for row in page.locator(".dispatch-row").all()]
        assert tuple(readings)==PLAINTEXT[index]
        expect(page.locator("#validate")).to_have_attribute("aria-disabled","false")
        expect(page.locator("#hint")).to_have_attribute("aria-disabled","true")
        stable_targets=[page.locator("#validate"),page.locator("#undo"),page.locator("#reset")]
        before=positions(stable_targets)
        if keyboard:
            assert page.evaluate("document.activeElement.id")== "validate"
            page.keyboard.press("Enter")
        else:press(page.locator("#validate"))
        expect(page.locator("#result")).to_have_attribute("data-state","won")
        stable(stable_targets,before);page.wait_for_timeout(280);stable(stable_targets,before)
        if index<7:expect(page.locator("#next")).to_be_visible()
        layout()
    if width==320:
        m=select(0)
        editable=[s for s in m if sym(s).get_attribute("data-locked")=="no"]
        given=next(s for s in m if s not in editable)
        press(sym(editable[0]))
        page.keyboard.press(m[given].lower())
        expect(page.locator("#info")).to_contain_text("déjà prise")
        expect(sym(editable[0]).locator("span")).to_have_text("?")
        choose(editable[1],m[editable[0]])
        press(sym(editable[0]));press(page.locator("#hint"))
        expect(sym(editable[0])).to_have_attribute("data-locked","yes")
        expect(sym(editable[1]).locator("span")).to_have_text("?")
        expect(page.locator("#info")).to_contain_text("libéré")
        press(page.locator("#undo"))
        expect(sym(editable[1]).locator("span")).to_have_text(m[editable[0]])
        expect(page.locator("#hint")).to_have_text("Indice (0)")
        press(page.locator("#reset"))
        for s in editable:choose(s,m[s])
        def swap(a,b,wrong):
            clear(a);clear(b);choose(a,m[b if wrong else a]);choose(b,m[a if wrong else b])
        for number,(a,b) in enumerate(((editable[0],editable[1]),(editable[0],editable[2]),(editable[1],editable[2])),1):
            swap(a,b,True);press(page.locator("#validate"))
            expect(page.locator("#attempts")).to_have_text(f"{3-number} / 3")
            if number<3:
                press(page.locator("#validate"))
                expect(page.locator("#attempts")).to_have_text(f"{3-number} / 3")
                expect(page.locator("#info")).to_contain_text("déjà été essayée")
                swap(a,b,False)
        expect(page.locator("#result")).to_have_attribute("data-state","lost")
        expect(page.locator("#undo")).to_have_attribute("aria-disabled","true")
        press(page.locator("#reset"))
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
    if not touch:
        m=select(0);first=page.locator('#symbols button[aria-pressed="true"]').get_attribute("data-symbol")
        press(sym(first));target=letter(m[first]);target.scroll_into_view_if_needed()
        before=positions([target])
        rect=target.bounding_box()
        page.mouse.move(rect["x"]+rect["width"]/2,rect["y"]+rect["height"]/2)
        page.mouse.down();page.wait_for_timeout(145)
        assert target.evaluate("(e)=>getComputedStyle(e).transform")=="none"
        stable([target],before)
        page.mouse.up()
        expect(sym(first).locator("span")).to_have_text(m[first])
        stable([target],before)
    for index in levels:
        m=select(index);solve(index,m,keyboard=not touch)
        press(page.locator("#reset"))
        expect(page.locator("#result")).to_have_attribute("data-state","playing")
        layout()
    assert not errors,errors
    assert not external,external
    page.close()
    print(f"Dépêches {width}px : messages, banque, focus, cibles et fins réelles OK")


def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        origin=f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser=launch(pw)
            try:
                for width,height,levels in ((320,720,(0,3)),(390,844,(1,5,7)),(430,932,(2,4,6)),(1280,900,(0,3,7))):
                    exercise(browser,origin,width,height,levels)
            finally:browser.close()
    finally:server.shutdown();server.server_close();worker.join()


if __name__=="__main__":
    main()
