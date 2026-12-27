"""Measure exact WAAPI keyframe geometry on actual game controls and wrappers."""
import os
import tempfile
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from werkzeug.serving import make_server
from sandboxed_chromium import launch

INSTRUMENT = """(() => {
  window.targetMotion=[];
  const native=Element.prototype.animate;
  const rect=el=>{const r=el.getBoundingClientRect();return [r.x,r.y,r.width,r.height]};
  Element.prototype.animate=function(frames,options){
    if(!this.matches('.yams-die,.sudoku-cell,.nono-cell,.pipe-cell,.pipe-cell svg,.tt-card,.mah-tile,[data-motion-test]'))return native.call(this,frames,options);
    const target=this.matches('[data-motion-test]')?this.querySelector('button,[role=button]')||this:this;
    const base=rect(target),a=native.call(this,frames,options),now=a.effect.getTiming(),samples=[];
    // Seek the real browser animation at its initial, middle and final
    // rendered keyframes, rather than estimating from the transform string.
    a.pause();
    for(const fraction of [0,.5,1]){
      a.currentTime=now.delay+Math.min(now.duration-.01,now.duration*fraction);
      samples.push(rect(target));
    }
    a.currentTime=0;a.play();
    window.targetMotion.push({selector:this.className?.baseVal||this.className,
      test:this.dataset?.motionTest||'',tag:this.localName,disabled:!!target.disabled,
      base,samples,frames,sector:!!target.closest('#brain-sector-board'),label:target.getAttribute('aria-label')});
    return a;
  };
})()"""

def check_targets(browser,base):
    for width,height in [(320,680),(390,844),(430,932),(1280,900)]:
        context=browser.new_context(viewport={"width":width,"height":height},is_mobile=width<700,
                                    has_touch=width<700,reduced_motion="no-preference")
        page=context.new_page();page.set_default_timeout(12000)
        page.route("**/*",lambda route:route.continue_() if urlsplit(route.request.url).netloc==urlsplit(base).netloc else route.abort())
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.add_init_script(INSTRUMENT)
        page.add_init_script("let qaSeed=123;Math.random=()=>((qaSeed=Math.imul(qaSeed,1664525)+1013904223>>>0)/4294967296)")
        page.goto(base+"/compte")
        page.locator("[data-account-view=register]").click()
        f=page.locator("form").filter(has=page.locator('input[value="register"]'))
        f.locator("[name=handle]").fill(f"QAMotion{width}")
        f.locator("[name=password]").fill("motion-targets-only")
        f.get_by_role("button",name="Créer un compte").click()
        expect(page.locator("#recovery-code")).to_be_visible()

        def run(path,action,selector):
            page.goto(base+path);page.wait_for_timeout(120)
            action()
            # This observes actual actions and uses the test-side instrumentation,
            # not a direct invocation of an internal game state transition.
            page.wait_for_timeout(750)
            records=page.evaluate("window.targetMotion")
            enabled=[r for r in records if r["tag"]=="button" and selector in r["selector"] and not r["disabled"]]
            assert enabled,(width,path,records)
            if selector=="yams-die":assert len({r["label"] for r in enabled})==5,(width,path,records)
            controls=[r for r in records if r["tag"]=="button" and selector in r["selector"]]
            for record in controls:
                for sample in record["samples"]:
                    assert all(abs(a-b)<.12 for a,b in zip(sample,record["base"])),(width,path,record)
                assert any("opacity" in frame or "filter" in frame for frame in record["frames"]),record
            target_min={(320,"yams-die"):50,(430,"sudoku-cell"):44,(320,"pipe-cell"):44,(1280,"nono-cell"):44}.get((width,selector))
            if target_min:
                assert all(min(sample[2:])>=target_min-.01 for record in enabled for sample in record["samples"]),(width,path,records)
            print(f"{width} {selector}: {len(enabled)} active / {len(controls)-len(enabled)} disabled animations, "
                  f"stable {enabled[0]['base'][2:]}, frames {[r[2:] for r in enabled[0]['samples']]}",flush=True)
            return records

        def yams():
            # Distinct consecutive roll frames, so all five dice visibly
            # change at the final transition to the active hold state.
            page.evaluate("window.qaRoll=0;Math.random=()=>Math.floor(window.qaRoll++/5)%2?.2:.8")
            page.get_by_role("button",name="Lancer les dés").click()
            expect(page.locator(".yams-die:enabled")).to_have_count(5)
            page.wait_for_timeout(350)
            d=page.locator(".yams-die:enabled").first;d.focus()
            page.keyboard.press("Enter")
            expect(page.locator(".yams-die").first).to_have_attribute("aria-pressed","true")
            total=sum(int(v) for v in page.locator(".yams-die").all_inner_texts())
            chance=page.get_by_role("button",name=f"Marquer Chance, {total} points")
            chance.focus();page.keyboard.press("Enter")
            expect(page.locator(".yams-sheet tbody tr").filter(has_text="Chance").locator(".score-cell").first).to_have_text(str(total))

        def tap_or_click(control):
            if width<700:
                control.tap()
            else:
                control.click()

        def assert_grid_fits(selector):
            # All the playable cells remain within the full board and within
            # the horizontal viewport; no hidden/cropped 44px oversized grid.
            result=page.locator(selector).evaluate("""(el)=>{
              const r=el.getBoundingClientRect();
              const cells=[...el.querySelectorAll('button')].map(b=>b.getBoundingClientRect());
              return r.x>=-1 && r.right<=innerWidth+1 && cells.every(c=>
                c.left>=r.left-1 && c.right<=r.right+1 && c.top>=r.top-1 && c.bottom<=r.bottom+1);
            }""")
            assert result,(width,selector)

        def sudoku():
            cells=page.locator(".sudoku-cell")
            expect(cells).to_have_count(81)
            expect(page.locator('.sudoku-cell[tabindex="0"]')).to_have_count(1)
            c=page.locator(".sudoku-cell:not(.is-given)").first
            index=c.evaluate("(el)=>Array.from(el.parentElement.children).indexOf(el)")
            c.focus()
            expect(c).to_have_attribute("tabindex","0")
            expect(c).to_have_attribute("aria-pressed","true")
            expect(page.locator("#classic-cell-coordinate")).to_have_text(f"Ligne {index//9+1}, colonne {index%9+1}")
            page.locator("#classic-notes").click()
            c.focus(); page.keyboard.press("3"); page.keyboard.press("4")
            expect(c).to_have_attribute("aria-label",f"Ligne {index//9+1}, colonne {index%9+1}, notes : 3, 4")
            expect(page.locator("#classic-cell-notes")).to_have_text("Notes : 3, 4")
            if width<=452:
                expect(page.locator(".sudoku-cell-detail")).to_be_visible()
            else:
                expect(page.locator(".sudoku-cell-detail")).not_to_be_visible()
            page.locator("#classic-undo").click()
            expect(page.locator("#classic-cell-notes")).to_have_text("Notes : 3")
            page.locator("#classic-undo").click()
            expect(page.locator("#classic-cell-notes")).to_have_text("Case vide")
            page.locator("#classic-notes").click()
            keypad=page.locator("#classic-keypad button")
            def assert_keypad_size(view_width):
                assert keypad.count()==9
                for b in keypad.all():
                    rect=b.bounding_box()
                    assert min(rect["width"],rect["height"])>=44-.01,(view_width,rect)
                columns=page.locator("#classic-keypad").evaluate("(el)=>getComputedStyle(el).gridTemplateColumns.split(' ').length")
                assert columns==(5 if view_width<=452 else 9),(view_width,columns)
            assert_keypad_size(width)
            if width==390:
                # The two immediate neighbours of the responsive breakpoint
                # must both fit nine buttons with real 44px touch targets.
                for boundary in (452,453):
                    page.set_viewport_size({"width":boundary,"height":height})
                    assert_keypad_size(boundary)
                page.set_viewport_size({"width":width,"height":height})
                assert_keypad_size(width)
            tap_or_click(page.locator('[data-number="3"]'))
            expect(c).to_have_text("3")
            expect(page.locator("#classic-cell-notes")).to_have_text("Chiffre : 3")
            c.focus();page.keyboard.press("ArrowRight" if index%9!=8 else "ArrowLeft")
            next_cell=cells.nth(index+(1 if index%9!=8 else -1))
            expect(next_cell).to_be_focused()
            expect(next_cell).to_have_attribute("aria-pressed","true")
            expect(next_cell).to_have_attribute("tabindex","0")
            expect(c).to_have_attribute("tabindex","-1")
            expect(page.locator('.sudoku-cell[tabindex="0"]')).to_have_count(1)
            cells.nth(8).focus(); page.keyboard.press("ArrowRight")
            expect(cells.nth(8)).to_be_focused()
            page.keyboard.press("Tab")
            expect(keypad.first).to_be_focused()
            page.keyboard.press("Shift+Tab")
            expect(cells.nth(8)).to_be_focused()
            assert_grid_fits("#classic-board")

        def nonogram():
            page.locator("#brain-level").select_option("7");page.wait_for_timeout(120)
            cells=page.locator(".nono-cell")
            expect(cells).to_have_count(100)
            expect(page.locator('.nono-cell[tabindex="0"]')).to_have_count(1)
            c=cells.first
            expect(c).to_have_attribute("aria-describedby","nono-clue-row-0 nono-clue-col-0")
            expect(page.locator("#nono-clue-row-0")).to_have_text("Indices ligne 1 : 10")
            expect(page.locator("#nono-clue-col-0")).to_have_text("Indices colonne 1 : 10")
            c.focus();page.keyboard.press("Enter")
            expect(c).to_have_class("nono-cell is-filled")
            expect(c).to_be_focused()
            page.keyboard.press("ArrowRight")
            second=cells.nth(1)
            expect(second).to_be_focused()
            expect(second).to_have_attribute("tabindex","0")
            expect(c).to_have_attribute("tabindex","-1")
            page.keyboard.press("x")
            expect(second).to_have_class("nono-cell is-cross")
            expect(second).to_have_attribute("aria-describedby","nono-clue-row-0 nono-clue-col-1")
            assert second.evaluate("(el)=>getComputedStyle(el).outlineColor")=="rgb(20, 46, 39)"
            page.keyboard.press("x")
            expect(second).to_have_class("nono-cell")
            expect(second).to_be_focused()
            tap_or_click(second)
            expect(second).to_have_class("nono-cell is-filled")
            expect(page.locator('.nono-cell[tabindex="0"]')).to_have_count(1)
            cells.nth(9).focus();page.keyboard.press("ArrowRight")
            expect(cells.nth(9)).to_be_focused()
            page.keyboard.press("ArrowDown")
            expect(cells.nth(19)).to_be_focused()
            page.keyboard.press("Tab")
            assert not page.locator("#brain-board").evaluate("(el)=>el.contains(document.activeElement)")
            assert_grid_fits("#brain-board")

        def pipes():
            page.locator("#plus-level").select_option("2");page.wait_for_timeout(120)
            cells=page.locator(".pipe-cell")
            expect(cells).to_have_count(36)
            expect(page.locator('.pipe-cell[tabindex="0"]')).to_have_count(1)
            c=cells.nth(1);before=c.get_attribute("aria-label")
            assert "ligne 1, colonne 2" in before and "fuite" in before
            c.focus();page.keyboard.press("Enter")
            expect(c).not_to_have_attribute("aria-label",before)
            expect(c).to_be_focused()
            expect(c).to_have_attribute("tabindex","0")
            page.keyboard.press("ArrowRight")
            expect(cells.nth(2)).to_be_focused()
            page.keyboard.press("ArrowDown")
            expect(cells.nth(8)).to_be_focused()
            expect(cells.nth(8)).to_have_attribute("tabindex","0")
            expect(c).to_have_attribute("tabindex","-1")
            tap_or_click(c)
            expect(c).to_have_attribute("tabindex","0")
            expect(page.locator('.pipe-cell[tabindex="0"]')).to_have_count(1)
            cells.nth(5).focus();page.keyboard.press("ArrowRight")
            expect(cells.nth(5)).to_be_focused()
            page.keyboard.press("Tab")
            assert not page.locator("#plus-board").evaluate("(el)=>el.contains(document.activeElement)")
            assert_grid_fits("#plus-board")

        run("/arcade/casual/yams",yams,"yams-die")
        run("/arcade/classic-puzzle/sudoku",sudoku,"sudoku-cell")
        if width<=452:
            page.locator("#classic-new").click()
            overview=page.locator("#classic-board")
            toggle=page.locator("#classic-block-toggle")
            panel=page.locator("#classic-block-panel")
            block=page.locator("#classic-block-grid")
            block_cells=block.locator(".sudoku-cell")
            overview_width=overview.bounding_box()["width"]
            c=overview.locator(".sudoku-cell:not(.is-given)").first
            index=int(c.get_attribute("data-cell"))
            c.focus()
            tap_or_click(toggle)
            expect(panel).to_be_visible()
            expect(toggle).to_have_attribute("aria-expanded","true")
            expect(overview).to_have_attribute("inert","")
            expect(overview.locator(".sudoku-cell")).to_have_count(81)
            expect(block.locator(f'[data-cell="{index}"]')).to_be_focused()
            def verify_block():
                assert abs(overview.bounding_box()["width"]-overview_width)<.01
                expect(block_cells).to_have_count(9)
                expect(block.locator('.sudoku-cell[tabindex="0"]')).to_have_count(1)
                expect(overview.locator('.sudoku-cell[tabindex="0"]')).to_have_count(0)
                for cell in block_cells.all():
                    r=cell.bounding_box()
                    assert min(r["width"],r["height"])>=44-.01,(width,r)
                    i=int(cell.get_attribute("data-cell"))
                    assert cell.get_attribute("aria-label")==overview.locator(f'[data-cell="{i}"]').get_attribute("aria-label")
                assert_grid_fits("#classic-block-grid")
            verify_block()
            tap_or_click(page.locator("#classic-block-notes"))
            expect(page.locator("#classic-notes")).to_have_attribute("aria-pressed","true")
            block.locator(f'[data-cell="{index}"]').focus()
            page.wait_for_timeout(350)
            page.evaluate("window.targetMotion=[]")
            page.keyboard.press("3")
            page.wait_for_timeout(350)
            records=[r for r in page.evaluate("window.targetMotion") if "sudoku-cell" in r["selector"] and min(r["base"][2:])>70]
            assert records,(width,"no enlarged block feedback")
            assert all(all(all(abs(a-b)<.12 for a,b in zip(sample,r["base"])) for sample in r["samples"]) for r in records),(width,records)
            tap_or_click(page.locator('#classic-keypad [data-number="4"]'))
            expect(c).to_have_attribute("aria-label",f"Ligne {index//9+1}, colonne {index%9+1}, notes : 3, 4")
            b=block.locator(f'[data-cell="{index}"]')
            expect(b).to_have_attribute("aria-label",c.get_attribute("aria-label"))
            assert b.locator(".sudoku-notegrid").evaluate("""el=>{
                const r=el.getBoundingClientRect();
                return parseFloat(getComputedStyle(el).fontSize)>=14&&[...el.children].every(n=>{
                    const t=n.getBoundingClientRect();return t.left>=r.left-.1&&t.right<=r.right+.1&&t.top>=r.top-.1&&t.bottom<=r.bottom+.1;
                });
            }""")
            tap_or_click(page.locator("#classic-block-undo"))
            expect(b).to_have_attribute("aria-label",f"Ligne {index//9+1}, colonne {index%9+1}, notes : 3")
            tap_or_click(page.locator("#classic-block-undo"))
            expect(b).to_have_attribute("aria-label",f"Ligne {index//9+1}, colonne {index%9+1}, vide")
            tap_or_click(page.locator("#classic-block-notes"))
            before=overview.locator(".sudoku-cell").evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")
            for sid in range(9):
                tap_or_click(page.locator(f'[data-sudoku-block="{sid}"]'))
                start=sid//3*27+(sid%3)*3
                expect(block.locator(f'[data-cell="{start}"]')).to_be_focused()
                expect(page.locator("#classic-block-range")).to_have_text(f"Lignes {sid//3*3+1} à {sid//3*3+3} · Colonnes {sid%3*3+1} à {sid%3*3+3}")
                assert [int(e.get_attribute("data-cell")) for e in block_cells.all()]==[start+y*9+x for y in range(3) for x in range(3)]
                verify_block()
            tap_or_click(page.locator('[data-sudoku-block="0"]'))
            block.locator('[data-cell="2"]').focus()
            page.keyboard.press("ArrowRight")
            expect(block.locator('[data-cell="3"]')).to_be_focused()
            assert overview.locator(".sudoku-cell").evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")==before
            expect(page.locator("#classic-block-undo")).to_be_disabled()
            tap_or_click(page.locator(f'[data-sudoku-block="{index//27*3+(index%9)//3}"]'))
            tap_or_click(block.locator(f'[data-cell="{index}"]'))
            count=int(page.locator("#classic-count").inner_text())
            tap_or_click(page.locator('#classic-keypad [data-number="3"]'))
            expect(c).to_have_text("3")
            expect(page.locator("#classic-count")).to_have_text(str(count-1))
            tap_or_click(page.locator(f'[data-sudoku-block="{(index//27*3+(index%9)//3+1)%9}"]'))
            tap_or_click(page.locator("#classic-block-undo"))
            expect(block.locator(f'[data-cell="{index}"]')).to_have_attribute("tabindex","0")
            expect(c).to_have_text("")
            expect(page.locator("#classic-count")).to_have_text(str(count))
            page.keyboard.press("Escape")
            expect(panel).not_to_be_visible()
            expect(toggle).to_be_focused()
            expect(c).to_have_attribute("tabindex","0")
            expect(overview).not_to_have_attribute("inert","")
            assert abs(overview.bounding_box()["width"]-overview_width)<.01
            # Reopen at the restored selection. Closing explicitly works too.
            tap_or_click(toggle)
            expect(block.locator(f'[data-cell="{index}"]')).to_be_focused()
            tap_or_click(page.locator("#classic-block-close"))
            expect(panel).not_to_be_visible()
            expect(toggle).to_be_focused()
        else:
            expect(page.locator("#classic-block-toggle")).not_to_be_visible()
            expect(page.locator("#classic-block-panel")).not_to_be_visible()
            expect(page.locator("#classic-board")).not_to_have_attribute("inert","")
        run("/arcade/brain/nonogramme",nonogram,"nono-cell")
        if width in (320,390):
            # Real touch targets, whole-board clue semantics, shared marks and
            # keyboard navigation across the four sectors.
            page.locator("#brain-level").select_option("0")
            expect(page.locator("#brain-sector-toggle")).not_to_be_visible()
            page.locator("#brain-level").select_option("7")
            overview=page.locator("#brain-board")
            toggle=page.locator("#brain-sector-toggle")
            panel=page.locator("#brain-sector-panel")
            sector=page.locator("#brain-sector-board")
            sector_cells=sector.locator(".nono-cell")
            overview_width=overview.bounding_box()["width"]
            overview.locator('[data-cell="4"]').focus()
            tap_or_click(toggle)
            expect(panel).to_be_visible()
            expect(toggle).to_have_attribute("aria-expanded","true")
            expect(overview).to_have_attribute("inert","")
            expect(overview.locator(".nono-cell")).to_have_count(100)
            expect(sector_cells).to_have_count(25)
            expect(sector.locator('[data-cell="4"]')).to_be_focused()
            expect(sector.locator('[data-cell="4"]')).to_have_attribute("aria-describedby","nono-sector-clue-row-0 nono-sector-clue-col-4")
            expect(page.locator("#nono-sector-clue-row-0")).to_have_text("Indices ligne 1 : 10")
            def verify_sector():
                assert abs(overview.bounding_box()["width"]-overview_width)<.01
                for cell in sector_cells.all():
                    r=cell.bounding_box()
                    assert min(r["width"],r["height"])>=44-.01,(width,r)
                assert_grid_fits("#brain-sector-board")
                assert sector.evaluate("""el=>[...el.querySelectorAll('.nono-clue-row,.nono-clue-col')].every(c=>{
                    const r=c.getBoundingClientRect();
                    return [...c.querySelectorAll('[aria-hidden=true]')].every(n=>{
                        const nr=n.getBoundingClientRect();
                        return nr.left>=r.left-.1&&nr.right<=r.right+.1&&nr.top>=r.top-.1&&nr.bottom<=r.bottom+.1&&parseFloat(getComputedStyle(n).fontSize)>=13;
                    });
                })"""),width
                assert sector.evaluate("""el=>[...el.querySelectorAll('.nono-clue-row,.nono-clue-col')].every(c=>{
                    const description=c.querySelector('.sr-only');
                    const full=document.getElementById(description.id.replace('nono-sector-clue-','nono-clue-'));
                    return full&&description.textContent===full.textContent&&
                      [...c.querySelectorAll('[aria-hidden=true]')].map(n=>n.textContent).join(',')===
                      [...full.parentElement.querySelectorAll('[aria-hidden=true]')].map(n=>n.textContent).join(',');
                })"""),width
                expect(sector.locator('.nono-cell[tabindex="0"]')).to_have_count(1)
                expect(overview.locator('.nono-cell[tabindex="0"]')).to_have_count(0)
            verify_sector()
            page.keyboard.press("Enter")
            page.wait_for_timeout(350)
            sector_motion=[r for r in page.evaluate("window.targetMotion") if r["sector"]]
            assert sector_motion,(width,"no sector feedback")
            for record in sector_motion:
                assert min(record["base"][2:])>=44-.01,(width,record)
                assert all(all(abs(a-b)<.12 for a,b in zip(sample,record["base"])) for sample in record["samples"]),(width,record)
            expect(overview.locator('[data-cell="4"]')).to_have_class("nono-cell is-group-right is-filled")
            page.keyboard.press("ArrowRight")
            expect(sector.locator('[data-cell="5"]')).to_be_focused()
            expect(page.locator("#brain-sector-range")).to_have_text("Lignes 1 à 5 · Colonnes 6 à 10")
            verify_sector()
            expect(overview.locator('[data-cell="5"]')).to_have_class("nono-cell")
            expect(overview.locator('[data-cell="4"]')).to_have_class("nono-cell is-group-right is-filled")
            page.keyboard.press("x")
            expect(overview.locator('[data-cell="5"]')).to_have_class("nono-cell is-cross")
            tap_or_click(page.locator("#brain-sector-undo"))
            expect(overview.locator('[data-cell="5"]')).to_have_class("nono-cell")
            tap_or_click(page.locator("[data-nono-sector='2']"))
            expect(sector.locator('[data-cell="50"]')).to_be_focused()
            verify_sector()
            tap_or_click(page.locator("[data-nono-sector='3']"))
            expect(sector.locator('[data-cell="55"]')).to_be_focused()
            verify_sector()
            tap_or_click(page.locator("#brain-sector-mark"))
            tap_or_click(sector.locator('[data-cell="55"]'))
            expect(overview.locator('[data-cell="55"]')).to_have_class("nono-cell is-cross")
            page.keyboard.press("Escape")
            expect(panel).not_to_be_visible()
            expect(toggle).to_be_focused()
            expect(overview.locator('[data-cell="55"]')).to_have_attribute("tabindex","0")
            expect(overview).not_to_have_attribute("inert","")
            expect(page.locator("#brain-mark")).to_have_attribute("aria-pressed","true")
            tap_or_click(page.locator("#brain-undo"))
            expect(overview.locator('[data-cell="55"]')).to_have_class("nono-cell")
            # Completing the same puzzle from both representations still uses
            # the original victory condition and produces one normal result.
            page.locator("#brain-level").select_option("6")
            tap_or_click(toggle)
            if width==320:
                rows=["0000100000","0001110000","0011111000","0111111100","1111111110","0000100000","0000100000","0000100000","0001110000","0011111000"]
                for sid in range(4):
                    tap_or_click(page.locator(f"[data-nono-sector='{sid}']"))
                    verify_sector()
                    for y in range(sid//2*5,sid//2*5+5):
                        for x in range(sid%2*5,sid%2*5+5):
                            if rows[y][x]=="1":
                                tap_or_click(sector.locator(f'[data-cell="{y*10+x}"]'))
                expect(page.locator("#brain-overlay")).to_be_visible()
                expect(panel).not_to_be_visible()
                expect(page.locator("#brain-next")).to_be_focused()
            else:
                for sid in range(4):
                    tap_or_click(page.locator(f"[data-nono-sector='{sid}']"))
                    verify_sector()
                page.locator("#brain-sector-close").click()
                expect(panel).not_to_be_visible()
                expect(toggle).to_be_focused()
        records=run("/arcade/puzzle-plus/tuyaux",pipes,"pipe-cell")
        assert any(r["tag"]=="svg" and any("rotate" in f for f in r["frames"]) for r in records),records

        if width==390:
            def mahjong():
                page.locator("#brain-hint").click()
                hints=page.locator(".mah-tile.is-hinted").evaluate_all("(els)=>els.map(e=>e.dataset.tile)")
                assert len(hints)==2
                for tile in hints:page.locator(f'[data-tile="{tile}"]').click()
                expect(page.locator(".mah-tile")).to_have_count(60)
                page.wait_for_timeout(350)
                page.locator("#brain-undo").click()
                expect(page.locator(".mah-tile")).to_have_count(62)
            run("/arcade/brain/mahjong",mahjong,"mah-tile")
            def cards():
                page.locator("[data-mode=solo]").click()
                expect(page.locator("#tt-hand button").first).to_be_visible()
                page.wait_for_timeout(350)
                page.get_by_role("button",name="Piocher au talon").click()
                page.wait_for_timeout(350)
            run("/arcade/tabletop/rami",cards,"tt-card")

        # Public shared API: wrapper, disabled target, role button, roving
        # tabindex/interactive SVG, and a genuinely decorative child.
        output=page.evaluate("""() => {
          const A=PlayBedMotion,root=document.createElement('section');
          root.dataset.motionTest='wrapper';const btn=document.createElement('button');
          btn.textContent='Test';btn.disabled=true;btn.style.cssText='width:44px;height:44px';
          root.append(btn);document.body.append(root);
          const size=e=>{const r=e.getBoundingClientRect();return [r.width,r.height]};
          const dimensions=e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]};
          const guarded=(node,animation,target=node)=>{
            const before=dimensions(target),d=animation.effect.getTiming().duration;
            animation.pause();animation.currentTime=0;const start=dimensions(target);
            btn.disabled=false;animation.currentTime=d/2;const mid=dimensions(target);
            animation.currentTime=d-.01;const end=dimensions(target);animation.cancel();
            return [before,start,mid,end];
          };
          const wrapper=guarded(root,A.pop(root),btn);
          btn.dataset.motionTest='disabled';btn.disabled=true;
          const disabled=guarded(btn,A.flip(btn),btn);
          const role=document.createElement('div');role.setAttribute('role','button presentation');
          role.dataset.motionTest='role';role.style.cssText='width:44px;height:44px';root.append(role);
          const indexed=guarded(role,A.effect(role,{transform:['scale(.5)','scale(1)'],marginLeft:['-20px','0px'],width:['12px','44px'],'clip-path':['inset(40%)','inset(0)'],pointerEvents:['none','auto'],offsetDistance:['50%','0%']},{duration:200}),role);
          const roving=document.createElement('div');roving.tabIndex=-1;roving.style.cssText='width:44px;height:44px';root.append(roving);
          const rovingRects=guarded(roving,A.effect(roving,[{translate:'25px 0',opacity:.8},{translate:'0 0',opacity:1}]),roving);
          // A filter or transform on an ancestor can move a fixed-position
          // descendant even if its width and height are unchanged.
          const fixed=document.createElement('button');fixed.style.cssText='position:fixed;left:8px;top:8px;width:44px;height:44px';
          root.append(fixed);
          const beforeFixed=dimensions(fixed),af=A.effect(root,[{filter:'brightness(.5)',transform:'translateX(20px)'},{filter:'none',transform:'none'}],{duration:200});
          af.pause();af.currentTime=0;const startFixed=dimensions(fixed);af.currentTime=100;const midFixed=dimensions(fixed);af.cancel();
          const fixedRects=[beforeFixed,startFixed,midFixed];
          btn.textContent='';const span=document.createElement('span');span.dataset.motionTest='decorative';
          span.style.cssText='display:block;width:24px;height:24px';btn.append(span);
          const a=A.pop(span),d=a.effect.getTiming().duration;
          a.pause();a.currentTime=0;
          const decorative=[size(btn),size(span),a.effect.getKeyframes().some(f=>f.scale==='.84'||f.scale==='0.84')];
          a.currentTime=d/2;decorative.push(size(btn));a.cancel();
          root.remove();return {wrapper,disabled,indexed,decorative,fixedRects,rovingRects};
        }""")
        for key in ("wrapper","disabled","indexed","fixedRects","rovingRects"):
            assert all(all(abs(a-b)<.12 for a,b in zip(output[key][0],z)) for z in output[key][1:]),output
        assert output["decorative"][2],output
        assert output["decorative"][1][0]<24 and output["decorative"][0]==output["decorative"][3],output
        assert not errors,errors

        # The same entrypoint remains playable with motion explicitly reduced.
        page.evaluate("""() => {let b=document.createElement('button');b.id='motion-pref-check';b.textContent='Préférence';document.body.append(b);window.prefAnimation=PlayBedMotion.effect(b,[{opacity:.6},{opacity:1}],{duration:4000});}""")
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function("() => window.prefAnimation.playState==='idle' && !PlayBedMotion.enabled()")
        page.goto(base+"/arcade/puzzle-plus/tuyaux")
        c=page.locator(".pipe-cell").nth(1);label=c.get_attribute("aria-label")
        c.focus();page.keyboard.press("Enter")
        expect(c).not_to_have_attribute("aria-label",label)
        page.wait_for_timeout(300)
        assert page.evaluate("!PlayBedMotion.enabled()&&window.targetMotion.length===0")
        context.close()

def main():
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"motion.db"), SECRET_KEY="motion-targets-test",
                          SESSION_COOKIE_SECURE="0",DATABASE_URL="")
        from app import app
        server=make_server("127.0.0.1",0,app,threaded=True)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as pw:
                browser=launch(pw)
                check_targets(browser,f"http://127.0.0.1:{server.server_port}")
                browser.close()
        finally:server.shutdown();thread.join()

if __name__=="__main__":main()
