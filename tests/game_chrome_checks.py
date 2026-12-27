"""Visual contracts for ordinary controls, separately from dense game cells."""


def check_game_chrome(page, shell, targets, compact_keys=""):
    original=page.viewport_size
    for width in (original['width'],430):
        page.set_viewport_size({'width':width,'height':original['height']})
        for theme in ('dark','light'):
            page.evaluate("theme => document.documentElement.dataset.theme = theme",theme)
            result=page.locator(shell).evaluate(r"""(root, [targets,keys]) => {
                const visible=el=>el.getClientRects().length>0;
                const controls=[...root.querySelectorAll(targets)].filter(visible);
                const letters=keys?[...root.querySelectorAll(keys)].filter(visible):[];
                const lum=color=>color.match(/[\d.]+/g).slice(0,3).map(Number)
                    .map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4})
                    .reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
                // Opaque CTA and panel colors can be checked directly; cards,
                // colored pieces, and transparent links are not normal buttons.
                const ctas=controls.filter(el=>el.matches('.wl-primary,.gg-primary,.casual-actions .primary,#cc-new,#cc-again,#tt-reveal,#tt-restart,[data-mode=solo]')&&!el.disabled&&getComputedStyle(el).backgroundColor!=='rgba(0, 0, 0, 0)');
                return {fits:document.documentElement.scrollWidth<=innerWidth,
                    targetCount:controls.length>0,
                    sizes:controls.every(el=>{const r=el.getBoundingClientRect();return r.height>=44&&r.width>=44&&r.left>=-.5&&r.right<=innerWidth+.5}),
                    keyHeight:letters.every(el=>el.getBoundingClientRect().height>=44),
                    contrast:ctas.every(el=>{const s=getComputedStyle(el),f=lum(s.color),b=lum(s.backgroundColor);return (Math.max(f,b)+.05)/(Math.min(f,b)+.05)>=4.5})};
            }""",[targets,compact_keys])
            assert all(result.values()),(shell,width,theme,result)
    page.set_viewport_size(original)
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
