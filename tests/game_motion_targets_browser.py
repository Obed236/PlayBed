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
      base,samples,frames,label:target.getAttribute('aria-label')});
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

        def sudoku():
            c=page.locator(".sudoku-cell:not(.is-given)").first
            c.focus();page.keyboard.press("Enter")
            page.locator('[data-number="3"]').click()
            expect(c).to_contain_text("3")
            index=c.evaluate("(el)=>Array.from(el.parentElement.children).indexOf(el)")
            c.focus();page.keyboard.press("ArrowRight" if index%9!=8 else "ArrowLeft")
            expect(page.locator(".sudoku-cell").nth(index+(1 if index%9!=8 else -1))).to_be_focused()

        def nonogram():
            page.locator("#brain-level").select_option("7");page.wait_for_timeout(120)
            c=page.locator(".nono-cell").first
            c.focus();page.keyboard.press("Enter")
            expect(c).to_have_class("nono-cell is-filled")

        def pipes():
            page.locator("#plus-level").select_option("2");page.wait_for_timeout(120)
            c=page.locator(".pipe-cell").nth(1);before=c.get_attribute("aria-label")
            c.focus();page.keyboard.press("Enter")
            expect(c).not_to_have_attribute("aria-label",before)

        run("/arcade/casual/yams",yams,"yams-die")
        run("/arcade/classic-puzzle/sudoku",sudoku,"sudoku-cell")
        run("/arcade/brain/nonogramme",nonogram,"nono-cell")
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
