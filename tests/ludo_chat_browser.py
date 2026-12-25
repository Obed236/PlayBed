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
        page = browser.new_page(viewport={"width": width, "height": 844})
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
              const stream = await original(options);
              window.testMicrophones.push(stream);
              return stream;
            };
        """)
        return page

    host = screen(1280)
    guest = screen(320)
    try:
        host.goto(base + "/ludo")
        form = host.locator("form").filter(has=host.locator('input[value="online"]'))
        form.locator('[name="name"]').fill("Camille")
        form.locator('[name="capacity"]').select_option("2")
        form.locator("button").click()
        guest.goto(host.url)
        guest.locator('[name="name"]').fill("Jules")
        guest.get_by_role("button", name="Rejoindre", exact=True).click()
        for page in (host, guest):
            expect(page.locator("#ludo-chat-panel")).to_be_hidden()
            assert page.evaluate("window.testMicrophones.length") == 0
            board_width = page.locator("#ludo-board").bounding_box()["width"]
            page.locator("#ludo-chat-toggle").click()
            expect(page.locator("#ludo-chat-panel")).to_be_visible()
            assert page.locator("#ludo-board").bounding_box()["width"] == board_width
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

        # Same-machine, direct WebRTC mesh. Tests deliberately disable STUN
        # and TURN; external NAT traversal cannot be inferred from this.
        for page in (host, guest):
            page.locator("#ludo-voice-join").click()
            expect(page.locator("#ludo-voice-mute")).to_be_visible()
            expect(page.locator("#ludo-voice-mute")).to_have_attribute("aria-pressed", "false")
            assert page.evaluate("window.testMicrophones.length === 1 && !window.testMicrophones[0].getAudioTracks()[0].enabled")
        for page in (host, guest):
            deadline = time.monotonic() + 15
            while not page.evaluate("""() => window.testPeers.length === 1 &&
                window.testPeers[0].localDescription !== null &&
                window.testPeers[0].remoteDescription !== null &&
                window.testPeers[0].signalingState === 'stable'"""):
                assert time.monotonic() < deadline, "La négociation WebRTC ne s'est pas stabilisée"
                page.wait_for_timeout(100)
            if connected_audio:
                expect(page.locator("#ludo-chat")).to_have_attribute("data-voice-connected", "1", timeout=25000)
                expect(page.locator("#ludo-voice-audio audio")).to_have_count(1)
                assert page.locator("#ludo-voice-audio audio").evaluate("a => a.srcObject.getAudioTracks().length === 1")
        host.locator("#ludo-voice-mute").click()
        expect(host.locator("#ludo-voice-mute")).to_have_attribute("aria-pressed", "true")
        assert host.evaluate("window.testMicrophones[0].getAudioTracks()[0].enabled")
        host.locator("#ludo-chat-toggle").click()
        expect(host.locator("#ludo-chat-voice-mini")).to_have_text("Micro ouvert")
        host.locator("#ludo-chat-toggle").click()
        expect(guest.locator("#ludo-voice-players")).to_contain_text("Micro ouvert")
        host.locator("#ludo-voice-mute").click()
        expect(host.locator("#ludo-voice-mute")).to_have_attribute("aria-pressed", "false")
        assert not host.evaluate("window.testMicrophones[0].getAudioTracks()[0].enabled")
        host.locator("#ludo-voice-leave").click()
        expect(host.locator("#ludo-voice-join")).to_be_visible()
        assert host.evaluate("window.testMicrophones[0].getAudioTracks()[0].readyState") == "ended"
        expect(guest.locator("#ludo-voice-count")).to_have_text("1 connecté")
        expect(guest.locator("#ludo-chat")).to_have_attribute("data-voice-connected", "0")
        guest.locator("#ludo-voice-leave").click()
        assert guest.evaluate("window.testMicrophones[0].getAudioTracks()[0].readyState") == "ended"
        assert not errors, errors
    except Exception:
        for page in (host, guest):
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
        print("Chat Ludo compact (320/1280 px), messages privés, WebRTC audio connecté, micro coupé/activé et sortie OK")
    else:
        print("Chat Ludo compact, messages, SDP offre/réponse, micro et sortie OK; ICE/audio non vérifié (mode local explicite)")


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
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), args=[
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
