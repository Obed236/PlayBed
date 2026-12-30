"""Ludo room text and real WebRTC signaling with local fake microphone devices."""
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server


def check_chat(browser, base, connected_audio=True):
    errors = []

    def screen(width):
        # Explicit contexts permit a second page sharing the host's session
        # while host and guest remain entirely separate browser identities.
        context = browser.new_context(viewport={"width": width, "height": 844}, has_touch=(width==320))
        page = context.new_page()
        page.set_default_timeout(15000)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
        page.on("pageerror", lambda error: errors.append(str(error)))
        # Test-only capture of the actual microphone stream: no fake stream or
        # test hooks are exposed by the production application.
        page.add_init_script("""
            window.testMicrophones = [];
            window.testPeers = [];
            const NativePeer = window.RTCPeerConnection;
            window.RTCPeerConnection = class extends NativePeer {
              constructor(...args) { super(...args); window.testPeers.push(this); }
            };
            const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
            navigator.mediaDevices.getUserMedia = async options => {
              // Test a mobile permission sheet that briefly hides the page
              // while capture is pending. No microphone may open prematurely.
              const permissionSheet = window.simulatePermissionSheet;
              if(permissionSheet){
                Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});
                document.dispatchEvent(new Event("visibilitychange"));
                await new Promise(resolve=>setTimeout(resolve,150));
              }
              const stream = await original(options);
              if(permissionSheet){
                delete document.hidden;
                document.dispatchEvent(new Event("visibilitychange"));
              }
              window.testMicrophones.push(stream);
              return stream;
            };
        """)
        return page

    host = screen(1280)
    guest = screen(320)
    try:
        host.goto(base + "/ludo")
        host.locator('label[for="ludo-choice-online"]').click()
        form = host.locator("form").filter(has=host.locator('input[value="online"]'))
        form.locator('[name="name"]').fill("Camille")
        form.locator('[name="capacity"]').fill("2")
        form.locator("button").click()
        guest.goto(host.url)
        guest.locator('[name="name"]').fill("Jules")
        guest.get_by_role("button", name="Rejoindre", exact=True).click()
        for page in (host, guest):
            expect(page.locator("#ludo-chat-panel")).to_be_hidden()
            assert page.evaluate("window.testMicrophones.length") == 0
            expect(page.locator("#ludo-board")).to_be_hidden()
            expect(page.locator("#ludo-chat-toast")).to_be_hidden()
            page.locator("#ludo-chat-toggle").click()
            expect(page.locator("#ludo-chat-panel")).to_be_visible()
            expect(page.locator("#ludo-board")).to_be_hidden()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("#ludo-chat-log").bounding_box()["height"] <= 170
        guest.locator("#ludo-chat-message").fill("<b>Salut Camille !</b>")
        guest.get_by_role("button", name="Envoyer", exact=True).click()
        expect(host.locator("#ludo-chat-log")).to_contain_text("<b>Salut Camille !</b>")
        assert host.locator("#ludo-chat-log b").count() == 0
        host.locator("#ludo-chat-toggle").click()
        guest.locator("#ludo-chat-message").fill("Nouveau message")
        guest.get_by_role("button", name="Envoyer", exact=True).click()
        expect(host.locator("#ludo-chat-badge")).to_be_visible()
        host.locator("#ludo-chat-toggle").click()
        expect(host.locator("#ludo-chat-log")).to_contain_text("Nouveau message")
        expect(host.locator("#ludo-chat-badge")).to_be_hidden()

        # Both listeners enter via an actual gesture on the playing board,
        # without obtaining a microphone. Only an explicit mic button captures.
        host.locator("#ludo-start").click()
        host.locator("#ludo-pieces button").first.wait_for()
        host.reload()
        expect(host.locator("#ludo-chat-anchor #ludo-chat")).to_be_visible()
        expect(host.locator("#ludo-chat-toast")).to_be_empty()
        for page in (host, guest):
            page.locator("#ludo-pieces button").first.wait_for()
            expect(page.locator("#ludo-chat-anchor #ludo-chat")).to_be_visible()
            expect(page.locator("#ludo-chat-toast")).to_be_visible()
            expect(page.locator("#ludo-chat-panel")).to_be_hidden()
            page.wait_for_timeout(400)  # wait for the deliberate board entrance animation
            board = page.locator("#ludo-board").bounding_box()
            page.locator("#ludo-chat-toggle").click()
            expect(page.locator("#ludo-chat-panel")).to_be_visible()
            assert abs(page.locator("#ludo-board").bounding_box()["width"] - board["width"]) < 2
            page.locator("#ludo-chat-toggle").click()
            if page is guest:
                page.locator("#ludo-grid").tap(position={"x":30,"y":30},force=True)
            else:
                page.locator("#ludo-grid").click(position={"x":30,"y":30},force=True)
            expect(page.locator("#ludo-chat-voice-mini")).to_have_text("Écoute active")
            expect(page.locator("#ludo-voice-toggle")).to_have_attribute("aria-pressed","false")
            assert page.evaluate("window.testMicrophones.length === 0")
        def toast_layout(page):
            # Measure the actual row, board and interactive controls, not CSS strings.
            page.evaluate("""() => {window.scrollTo(0,0);document.querySelector('.ludo-shell').scrollTop=0;}""")
            result=page.evaluate("""() => {
              const ids=['ludo-board','ludo-controls','ludo-chat-toast','ludo-roll','ludo-chat-toggle','ludo-voice-toggle'];
              const els=ids.map(id=>document.getElementById(id));
              const rect=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height];};
              const hit=e=>{const r=e.getBoundingClientRect(),at=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !!at&&e.contains(at);};
              const t=els[2],body=t.querySelector('span'),style=body&&getComputedStyle(body);
              return {rects:els.map(rect),hits:[els[0],els[3],els[4],els[5]].map(hit),
                row:t.parentElement===els[0].parentElement&&t.parentElement===els[1].parentElement&&t.previousElementSibling===els[0]&&t.nextElementSibling===els[1]&&!els[1].contains(t),pointer:getComputedStyle(t).pointerEvents,
                atomic:t.getAttribute('aria-atomic'),width:innerWidth,height:innerHeight,
                overflow:document.documentElement.scrollWidth>innerWidth,
                font:style&&parseFloat(style.fontSize),clamp:style&&style.webkitLineClamp,
                message:body?body.textContent:'',clipped:!!body&&body.scrollHeight>body.clientHeight};
            }""")
            board,controls,toast,die,chat,mic=result['rects']
            assert result['row'] and result['pointer']=='none' and result['atomic']=='true' and not result['overflow'],result
            assert min(result['hits']) and board[1]+board[3]<=toast[1]+.5, result
            assert toast[1]+toast[3]<=controls[1]+.5,result
            assert toast[1]+toast[3]<=min(die[1],chat[1],mic[1])+.5,result
            assert toast[2]>=controls[2]-22 and toast[3]>=58,result
            assert all(x>=-1 and x+w<=result['width']+1 and y>=-1 and y+h<=result['height']+2 for x,y,w,h in [toast,die,chat,mic]),result
            if result['font'] is not None:
                assert result['font']>=14 and result['clamp']=='2',result
            return result

        def same_layout(page, previous, message=None, replenish=None):
            current=toast_layout(page)
            if message is not None and current['message'] != message:
                # A slow viewport/fullscreen change may outlast the real 12 s
                # timer. Refill through the actual chat, not a DOM override.
                assert current['message']=='' and replenish is not None,current
                replenish(page,message)
                current=toast_layout(page)
            if message is not None:
                # The text and geometry come from the very same DOM snapshot.
                assert current['message']==message and current['clipped'],current
            assert all(abs(a-b)<=1 for before,after in zip(previous['rects'],current['rects']) for a,b in zip(before,after)),(previous,current)

        # Incoming messages appear on the game screen, without opening history
        # or moving the grid. The sender receives the same safe notification.
        empty_layout={page:toast_layout(page) for page in (host,guest)}
        board_y=host.locator("#ludo-board").evaluate("el=>el.getBoundingClientRect().top+scrollY")
        expect(host.locator("#ludo-chat-panel")).to_be_hidden()
        guest.locator("#ludo-chat-toggle").click()
        guest.locator("#ludo-chat-message").fill("<i>Bien joué Camille !</i>")
        guest.get_by_role("button",name="Envoyer",exact=True).click()
        expect(guest.locator("#ludo-chat-message")).to_have_value("")
        guest.locator("#ludo-chat-message").fill("Deuxième message")
        guest.get_by_role("button",name="Envoyer",exact=True).click()
        guest.locator("#ludo-chat-toggle").click()
        for page in (host, guest):
            expect(page.locator("#ludo-chat-toast")).to_contain_text("Jules")
            expect(page.locator("#ludo-chat-toast .ludo-chat-toast-item")).to_have_count(2,timeout=5000)
            expect(page.locator("#ludo-chat-toast .ludo-chat-toast-item").nth(0)).to_contain_text("<i>Bien joué Camille !</i>")
            expect(page.locator("#ludo-chat-toast .ludo-chat-toast-item").nth(1)).to_contain_text("Deuxième message")
            first,second=page.locator("#ludo-chat-toast .ludo-chat-toast-item").evaluate_all(
                "els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];})")
            assert first[3]<=second[1] and abs(first[0]-second[0])<1 and min(first[2]-first[0],second[2]-second[0])>200,(first,second)
            assert page.locator("#ludo-chat-toast i").count()==0
            expect(page.locator("#ludo-chat-panel")).to_be_hidden()
            same_layout(page,empty_layout[page])
        assert abs(host.locator("#ludo-board").evaluate("el=>el.getBoundingClientRect().top+scrollY")-board_y)<2
        for page in (host, guest):
            expect(page.locator("#ludo-chat-toast")).to_be_empty(timeout=15000)
            same_layout(page,empty_layout[page])
        # Reserve the same row at phone widths, landscape and focus mode.
        sizes=((320,844),(390,844),(430,844),(844,390))
        layouts={}
        def send_long(page, text):
            page.locator("#ludo-chat-toggle").click()
            page.locator("#ludo-chat-message").fill(text)
            page.get_by_role("button",name="Envoyer",exact=True).click()
            expect(page.locator("#ludo-chat-message")).to_have_value("")
            expect(page.locator("#ludo-chat-log")).to_contain_text(text)
            page.locator("#ludo-chat-toggle").click()
            expect(page.locator("#ludo-chat-toast span")).to_have_text(text)

        def visit_layouts(message=None):
            for width,height in sizes:
                guest.set_viewport_size({"width":width,"height":height})
                for full in (False,True):
                    if full:
                        guest.locator("#ludo-fullscreen").click()
                        expect(guest.locator("#ludo-fullscreen")).to_have_attribute("aria-pressed","true")
                    if message is not None:same_layout(guest,layouts[(width,height,full)],message,send_long)
                    else:
                        layouts[(width,height,full)]=toast_layout(guest)
                        assert layouts[(width,height,full)]['message']==''
                    if full:
                        guest.keyboard.press("Escape")
                        expect(guest.locator("#ludo-fullscreen")).to_have_attribute("aria-pressed","false")
            guest.set_viewport_size({"width":320,"height":844})
        visit_layouts()
        # Long message is clamped visually, retained in full text and chat log.
        long_text="Message long " + "A"*267
        assert len(long_text)==280
        send_long(guest,long_text)
        for page in (host,guest):
            expect(page.locator("#ludo-chat-toast span")).to_have_text(long_text)
            same_layout(page,empty_layout[page],long_text)
        assert guest.locator("#ludo-chat-toast span").evaluate("e=>e.scrollHeight>e.clientHeight")
        visit_layouts(long_text)
        for page in (host, guest):
            deadline=time.monotonic()+15
            while not page.evaluate("""() => window.testPeers.length===1 &&
                window.testPeers[0].localDescription !== null &&
                window.testPeers[0].remoteDescription !== null &&
                window.testPeers[0].signalingState==='stable'"""):
                assert time.monotonic()<deadline
                page.wait_for_timeout(100)
            if connected_audio:
                expect(page.locator("#ludo-chat")).to_have_attribute("data-voice-connected","1",timeout=25000)
                expect(page.locator("#ludo-voice-audio audio")).to_have_count(1)
        host.evaluate("window.simulatePermissionSheet=true")
        for speaker,listener in ((host,guest),(guest,host)):
            speaker.locator("#ludo-voice-toggle").click()
            expect(speaker.locator("#ludo-voice-toggle")).to_have_attribute("aria-pressed","true")
            assert speaker.evaluate("window.testMicrophones.length===1 && window.testMicrophones[0].getAudioTracks()[0].enabled")
            if connected_audio:
                deadline=time.monotonic()+12
                while not listener.evaluate("""async () => [...(await window.testPeers[0].getStats()).values()].some(
                    s=>s.type==='inbound-rtp' && (s.kind==='audio'||s.mediaType==='audio') && s.bytesReceived>0)"""):
                    assert time.monotonic()<deadline,"Pas de flux audio reçu"
                    listener.wait_for_timeout(200)
            expect(listener.locator("#ludo-voice-players")).to_contain_text("Micro ouvert")
            speaker.locator("#ludo-chat-toggle").click()
            expect(speaker.locator("#ludo-chat-voice-mini")).to_have_text("Micro actif")
            speaker.locator("#ludo-voice-toggle").click()
            expect(speaker.locator("#ludo-voice-toggle")).to_have_attribute("aria-pressed","false")
            assert speaker.evaluate("window.testMicrophones[0].getAudioTracks()[0].readyState")== "ended"
            deadline=time.monotonic()+5
            while not speaker.evaluate("window.testPeers[0].getSenders()[0].track===null"):
                assert time.monotonic()<deadline,"La piste d'envoi n'a pas été retirée."
                speaker.wait_for_timeout(100)
            expect(speaker.locator("#ludo-chat-voice-mini")).to_have_text("Écoute active")
            if connected_audio:expect(speaker.locator("#ludo-chat")).to_have_attribute("data-voice-connected","1")
            speaker.locator("#ludo-chat-toggle").click()
        # Simulate a failure notification from a real ICE transport.
        # Ordinary game gestures leave the voice epoch intact; explicit retry
        # rebuilds it with no microphone capture.
        host.evaluate("""() => {
            const peer=window.testPeers.at(-1);
            Object.defineProperty(peer,"connectionState",{configurable:true,get:()=>"failed"});
            peer.dispatchEvent(new Event("connectionstatechange"));
        }""")
        expect(host.locator("#ludo-voice-listen")).to_have_text("Réessayer la connexion vocale")
        expect(host.locator("#ludo-voice-status")).to_contain_text("coupe brièvement le vocal et le micro")
        host.locator("#ludo-grid").click(position={"x":30,"y":30},force=True)
        assert host.evaluate("window.testPeers.length===1 && window.testPeers[0].signalingState !== 'closed'")
        retry=host.locator("#ludo-voice-listen")
        for width in (320,390,1280):
            host.set_viewport_size({"width":width,"height":844})
            expect(retry).to_be_visible()
            status=host.locator("#ludo-voice-status")
            rect=retry.bounding_box();cue=status.bounding_box()
            assert rect and cue and rect['height']>=44 and rect['x']>=0 and rect['x']+rect['width']<=width+.25
            assert cue['y']+cue['height'] <= rect['y']+.25,(width,cue,rect)
        retry.focus();retry.press("Enter")
        deadline=time.monotonic()+15
        while not host.evaluate("window.testPeers.length >= 2"):
            assert time.monotonic()<deadline,"Le geste ne relance pas le vocal interrompu."
            host.wait_for_timeout(100)
        expect(host.locator("#ludo-voice-toggle")).to_have_attribute("aria-pressed","false")
        assert host.evaluate("window.testMicrophones.length===1 && window.testMicrophones[0].getAudioTracks()[0].readyState==='ended'")
        if connected_audio:
            expect(host.locator("#ludo-chat")).to_have_attribute("data-voice-connected","1",timeout=25000)
            expect(guest.locator("#ludo-chat")).to_have_attribute("data-voice-connected","1",timeout=25000)
        # A visible pause cue after backgrounding must lead to silent listening,
        # never a new capture, even if the microphone was previously enabled.
        host.evaluate("window.simulatePermissionSheet=false")
        host.locator("#ludo-voice-toggle").click()
        expect(host.locator("#ludo-voice-toggle")).to_have_attribute("aria-pressed","true")
        assert host.evaluate("window.testMicrophones.length===2 && window.testMicrophones[1].getAudioTracks()[0].enabled")
        host.evaluate("""() => {
            Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});
            document.dispatchEvent(new Event("visibilitychange"));
        }""")
        assert host.evaluate("window.testMicrophones[1].getAudioTracks()[0].readyState==='ended'")
        expect(host.locator("#ludo-voice-toggle")).to_have_attribute("aria-pressed","false")
        expect(host.locator("#ludo-chat-voice-mini")).to_have_text("Micro coupé")
        expect(guest.locator("#ludo-voice-count")).to_have_text("1 connecté", timeout=30000)
        host.evaluate("""() => {delete document.hidden;document.dispatchEvent(new Event("visibilitychange"));}""")
        expect(host.locator("#ludo-chat-panel")).to_be_hidden()
        expect(host.locator("#ludo-voice-status")).to_be_visible()
        expect(host.locator("#ludo-voice-status")).to_have_text("Vocal en pause. Touche le plateau pour écouter.")
        expect(host.locator("#ludo-voice-toggle")).to_have_count(1)
        assert host.evaluate("window.testMicrophones.length===2")
        host.locator("#ludo-grid").click(position={"x":30,"y":30},force=True)
        expect(host.locator("#ludo-chat-voice-mini")).to_have_text("Écoute active")
        expect(host.locator("#ludo-voice-toggle")).to_have_attribute("aria-pressed","false")
        assert host.evaluate("window.testMicrophones.length===2 && window.testMicrophones.every(s=>s.getTracks().every(t=>t.readyState==='ended'))")
        if connected_audio:
            expect(host.locator("#ludo-chat")).to_have_attribute("data-voice-connected","1",timeout=25000)
        host.goto(base+"/ludo")
        expect(guest.locator("#ludo-voice-count")).to_have_text("1 connecté", timeout=30000)
        # Browser restores two already-rendered resume pages after the game ends.
        # Dispatch a persisted PageTransitionEvent to exercise the real handler;
        # actual Safari BFCache behavior is not claimed from this Chromium test.
        import json
        from database import db_connection
        room_url=guest.url
        code=room_url.rsplit('/',1)[1]
        state_url=room_url+'/state'
        home=host.context.new_page()
        home.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        try:
            home.goto(base+'/')
            for stale in (home,host):
                expect(stale.locator('[data-ludo-resume]')).to_be_visible()
                stale.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:false}))")
                expect(stale.locator('[data-ludo-resume]')).to_be_visible()
            with db_connection() as conn:
                room=json.loads(conn.execute('SELECT state FROM ludo_rooms WHERE code=?',(code,)).fetchone()['state'])
                room['game'].update(pieces=[[56,56,56,55],[-1]*4],turn=0,die=1,winner=None,ranking=[])
                conn.execute('UPDATE ludo_rooms SET state=? WHERE code=?',(json.dumps(room),code))
            prior=host.request.get(state_url).json()
            token=host.locator('.ludo-shell').get_attribute('data-token')
            final=host.request.post(state_url,headers={'X-Ludo-Token':token},data={'action':'move','revision':prior['revision'],'piece':3})
            assert final.status==200 and final.json()['winner']==0
            for stale in (home,host):
                with stale.expect_navigation(wait_until='domcontentloaded'):
                    stale.evaluate("setTimeout(()=>window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true})),0)")
                expect(stale.locator('[data-ludo-resume]')).to_have_count(0)
                expect(stale.locator('script[src*="ludo-resume.js"]')).to_have_count(0)
            assert host.request.get(base+'/ludo/reprendre',max_redirects=0).headers['location']=='/ludo'
        finally:
            home.close()
        assert not errors, errors
    except Exception:
        for page in (host, guest):
            if not page.locator("#ludo-voice-status").count():
                continue
            print("Voice diagnostic:", page.locator("#ludo-voice-status").text_content(),
                  page.evaluate("""async () => Promise.all(window.testPeers.map(async p => ({
                    connection: p.connectionState, ice: p.iceConnectionState,
                    gathering: p.iceGatheringState, signal: p.signalingState,
                    descriptions: [p.localDescription?.type, p.remoteDescription?.type],
                    candidateLines: [p.localDescription?.sdp.match(/a=candidate:/g)?.length || 0,
                                     p.remoteDescription?.sdp.match(/a=candidate:/g)?.length || 0],
                    candidates: [...(await p.getStats()).values()].filter(s =>
                      s.type === 'local-candidate' || s.type === 'remote-candidate'
                    ).map(s => [s.type, s.candidateType, s.protocol])
                  })))"""))
        raise
    finally:
        for page in (host, guest):
            page.context.close()
    if connected_audio:
        print("Chat Ludo compact (320/1280 px), messages privés, écoute silencieuse, WebRTC audio dans les deux sens et micro coupé sans quitter OK")
    else:
        print("Chat Ludo compact, messages, SDP offre/réponse, écoute silencieuse et micro indépendant OK; ICE/audio non vérifié (mode local explicite)")


def start_local_turn(temp):
    """Optional real coturn relay on loopback. Used only in CI/browser tests."""
    executable = shutil.which("turnserver")
    if not executable:
        raise RuntimeError("Installer coturn pour PLAYBED_TEST_LOCAL_TURN=1")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    secret = "local-browser-fixture-not-a-production-secret"
    os.environ.update(PLAYBED_TURN_URLS=f"turn:127.0.0.1:{port}?transport=udp", PLAYBED_TURN_SECRET=secret)
    relay = subprocess.Popen([
        executable, "-n", "--listening-ip=127.0.0.1", "--relay-ip=127.0.0.1",
        f"--listening-port={port}", "--min-port=52000", "--max-port=52100",
        "--use-auth-secret", f"--static-auth-secret={secret}", "--realm=playbed-test",
        "--no-tls", "--no-dtls", "--allow-loopback-peers", "--no-cli", "--relay-threads=1",
        f"--pidfile={Path(temp) / 'turn.pid'}", f"--userdb={Path(temp) / 'turn.sqlite'}",
        "--log-file=stdout",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    time.sleep(1)
    if relay.poll() is not None:
        raise RuntimeError("Le relais TURN de test n'a pas démarré")
    return relay


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp) / "browser.db"), DATABASE_URL="",
                          SESSION_COOKIE_SECURE="0", SECRET_KEY="browser-tests-only",
                          PLAYBED_STUN_URLS="", PLAYBED_TURN_URLS="")
        relay = start_local_turn(temp) if os.getenv("PLAYBED_TEST_LOCAL_TURN") == "1" else None
        from wsgi import app
        from legacy_identity_fixture import legacy_game_scenarios
        _legacy_fixture = legacy_game_scenarios(app)
        _legacy_fixture.__enter__()
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            # Keep fake media devices in the test only and retain the sandbox.
            browser_options = ({"channel": "chrome"} if os.getenv("GITHUB_ACTIONS") == "true"
                               else {"executable_path": os.getenv("PLAYBED_CHROMIUM") or os.getenv("CHROMIUM_PATH")})
            browser = pw.chromium.launch(chromium_sandbox=True, **browser_options, args=[
                "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
                "--autoplay-policy=no-user-gesture-required", "--disable-features=WebRtcHideLocalIpsWithMdns",
                "--allow-loopback-in-peer-connection",
            ])
            check_chat(browser, f"http://127.0.0.1:{server.server_port}",
                       connected_audio=os.getenv("PLAYBED_CHAT_SIGNALING_ONLY") != "1")
            browser.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
            if relay:
                relay.terminate()
                relay.wait(timeout=5)
