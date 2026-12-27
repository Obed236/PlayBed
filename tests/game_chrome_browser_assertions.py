"""Shared browser assertions for the non-board presentation of classic games."""

def assert_target(locator):
    locator.wait_for(state="visible")
    rect=locator.bounding_box()
    assert rect and min(rect["width"],rect["height"]) >= 44-.01,rect


def assert_header(page,selector,reset=None,rules=None,modes=None):
    header=page.locator(selector)
    heading=header.locator("h1")
    assert heading.count()==1 and heading.inner_text().strip()
    back=header.get_by_role("link",name="Retour au catalogue")
    assert_target(back)
    assert back.get_attribute("href")=="/jeux"
    assert header.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    # Temporarily exercise the real focus indicator, restoring initial focus
    # so the existing keyboard/game tests keep exactly their own semantics.
    page.evaluate("window.__qaChromePrior=document.activeElement")
    try:
        back.focus()
        page.keyboard.press("Tab")
        page.keyboard.press("Shift+Tab")
        assert back.evaluate("""e=>{
          const style=getComputedStyle(e);
          return document.activeElement===e && style.outlineStyle!=='none' && parseFloat(style.outlineWidth)>=2;
        }""")
    finally:
        page.evaluate("""() => {
          const prior=window.__qaChromePrior;delete window.__qaChromePrior;
          if(prior && prior!==document.body)prior.focus();else document.activeElement.blur();
        }""")
    if reset:assert_target(page.locator(reset))
    if rules:assert_target(page.locator(rules))
    if modes:
        for control in page.locator(modes).all():assert_target(control)


def assert_keypad(page,selector):
    keys=page.locator(selector+" button:visible")
    assert keys.count()>0
    for key in keys.all():assert_target(key)
    # Check actual computed contrast under both palettes, not a guessed color.
    result=page.evaluate(r"""selector=>{
      const root=document.documentElement, previous=root.getAttribute('data-theme');
      const luminance=color=>{
        const values=color.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>x/255)
          .map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
        return .2126*values[0]+.7152*values[1]+.0722*values[2];
      };
      try {
        return ['dark','light'].map(theme=>{
          root.setAttribute('data-theme',theme);
          const key=[...document.querySelectorAll(selector+' button')].find(x=>x.getClientRects().length);
          const style=getComputedStyle(key), a=luminance(style.color),b=luminance(style.backgroundColor);
          return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
        });
      } finally { if(previous===null)root.removeAttribute('data-theme');else root.setAttribute('data-theme',previous); }
    }""",selector)
    assert all(ratio>=4.5 for ratio in result),result
