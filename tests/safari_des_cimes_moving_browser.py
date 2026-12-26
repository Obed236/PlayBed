from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import re
from playwright.sync_api import expect
from sandboxed_chromium import launch
GAME=Path(__file__).resolve().parents[1]/"studio/games/safari-des-cimes"
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*_): pass
 def do_GET(self):
  if self.path=="/favicon.ico":self.send_response(204);self.end_headers();return
  super().do_GET()
def run(browser,origin,width,delay,run_id):
 page=browser.new_page(viewport={"width":width,"height":680 if width==320 else 844},is_mobile=True,has_touch=True,reduced_motion="no-preference")
 errors=[];blocked=[]
 page.on("pageerror",lambda e:errors.append(str(e)))
 page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
 def guard(route):
  if urlsplit(route.request.url).netloc==urlsplit(origin).netloc:route.continue_()
  else:blocked.append(route.request.url);route.abort()
 page.route("**/*",guard)
 page.goto(origin)
 assert not page.locator("#step").is_checked()
 page.locator("#go").tap()
 if run_id:page.wait_for_timeout(175+run_id*110)
 cursor=[420,180]; successes=0; shots=0; aims=0; retained=0
 while not page.locator("#b0").is_disabled():
  b=page.locator("#view").bounding_box()
  for _ in range(80):
   m=re.search(r"(-?\d+) horizontal, (-?\d+) vertical",page.locator("#legende").inner_text())
   if not m:break
   tx=max(80,min(760,cursor[0]+int(m[1])));ty=max(56,min(304,cursor[1]+int(m[2])))
   px=b["x"]+b["width"]*tx/840;py=b["y"]+b["height"]*ty/360
   page.touchscreen.tap(px,py);cursor=[round(tx),round(ty)];aims+=1
   if "Cadrage prêt" in page.locator("#legende").inner_text():break
   page.wait_for_timeout(30)
  else:raise RuntimeError("could not aim")
  # Real delay, no mocked clock.
  page.wait_for_timeout(delay)
  retained += "Cadrage prêt" in page.locator("#legende").inner_text()
  b0=page.locator("#b0").bounding_box()
  page.touchscreen.tap(b0["x"]+b0["width"]/2,b0["y"]+b0["height"]/2)
  shots+=1
  successes=int(page.locator("#val0").inner_text().split()[0])
  if shots>9:raise RuntimeError("shots failed")
 assert successes>=4 and shots<=9,(width,delay,run_id,successes,shots)
 assert not errors,errors
 assert not blocked,blocked
 print(width,delay,"route",run_id,"shots",shots,"successes",successes,"ready after delay",retained,"aims",aims,flush=True)
 page.close()
def hold_limit(browser,origin,width):
 page=browser.new_page(viewport={"width":width,"height":680 if width==320 else 844},is_mobile=True,has_touch=True,reduced_motion="no-preference")
 page.route("**/*",lambda route:route.continue_() if urlsplit(route.request.url).netloc==urlsplit(origin).netloc else route.abort())
 page.goto(origin);page.locator("#go").tap()
 cursor=[420,180];b=page.locator("#view").bounding_box()
 for _ in range(80):
  m=re.search(r"(-?\d+) horizontal, (-?\d+) vertical",page.locator("#legende").inner_text())
  assert m
  cursor=[max(80,min(760,cursor[0]+int(m[1]))),max(56,min(304,cursor[1]+int(m[2])))]
  px=b["x"]+b["width"]*cursor[0]/840;py=b["y"]+b["height"]*cursor[1]/360
  page.touchscreen.tap(px,py)
  if page.locator("#view").get_attribute("data-stable")=="yes":break
  page.wait_for_timeout(30)
 else:raise AssertionError("no valid focus lock")
 frozen=page.locator("#legende").inner_text()
 page.wait_for_timeout(260);page.touchscreen.tap(px,py)
 expect(page.locator("#view")).to_have_attribute("data-stable","yes")
 expect(page.locator("#legende")).to_have_text(frozen)
 # Total elapsed >650ms since original lock, even with a retap.
 page.wait_for_timeout(430)
 expect(page.locator("#view")).to_have_attribute("data-stable","no",timeout=350)
 assert page.locator("#legende").inner_text()!=frozen
 # A tap on an invalid frame never starts a lock.
 page.touchscreen.tap(b["x"]+b["width"]*80/840,b["y"]+b["height"]*304/360)
 expect(page.locator("#view")).to_have_attribute("data-stable","no")
 expect(page.locator("#val1")).to_have_text("9 / 9")
 page.close();print(width,"lock non extensible, aucun déclenchement automatique",flush=True)
if __name__=="__main__":
 server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(GAME)))
 Thread(target=server.serve_forever,daemon=True).start()
 try:
  with sync_playwright() as p:
   browser=launch(p)
   for width in [320,390]:
    hold_limit(browser,f"http://127.0.0.1:{server.server_port}/",width)
    for delay in [200,325,450]:
     for run_id in [0,1,2]:run(browser,f"http://127.0.0.1:{server.server_port}/",width,delay,run_id)
   browser.close()
 finally:server.shutdown()
