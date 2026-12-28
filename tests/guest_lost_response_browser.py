"""Sandboxed local Chromium: forward a mutation once, drop its response.

Run PYTHONPATH=. python tests/guest_lost_response_browser.py with Chromium
installed. No production service, real user, auth fixture or seeded game.
"""
import os
from pathlib import Path
import tempfile
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from guest_browser_onboarding import choose_guest_on_page
from sandboxed_chromium import launch


def guest(browser, base, path, alias, width, errors):
    context = browser.new_context(viewport={"width": width, "height": 844},
                                  is_mobile=True, has_touch=True,
                                  reduced_motion="reduce", service_workers="block")
    context.route("**/*", lambda route: route.continue_()
                  if route.request.url.startswith(base + "/") else route.abort())
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base + path)
    choose_guest_on_page(page, base, path, alias)
    page.wait_for_url(base + path)
    return page


def state(page, endpoint):
    r = page.request.get(endpoint, max_redirects=0)
    assert r.status == 200 and r.url == endpoint
    assert r.headers["content-type"].split(";")[0] == "application/json"
    return r.json()


class LostResponse:
    """Observe every POST, forward the armed POST exactly once then abort it."""
    def __init__(self, page, endpoint):
        self.page = page
        self.endpoint = endpoint
        self.posts = []
        self.acks = []
        self.armed = False
        self.fail_poll = False
        self.offline_after = False
        # The page-level route takes priority over the local-only context route.
        page.route(lambda url: url == endpoint or url.startswith(endpoint + "?code="),
                   self.handle)

    def arm(self, temporary_offline=False):
        assert not self.armed
        self.armed = True
        self.offline_after = temporary_offline

    def handle(self, route):
        request = route.request
        if request.method == "GET" and self.fail_poll:
            self.fail_poll = False
            route.abort("internetdisconnected")
            return
        if request.method != "POST":
            route.continue_()
            return
        self.posts.append(request.post_data_json)
        if not self.armed:
            route.continue_()
            return
        self.armed = False
        # The real Flask route is executed and its response consumed by the
        # harness only. Never route.fulfill it to the application.
        try:
            response = route.fetch(max_redirects=0)
            assert response.status == 200, response.status
            self.acks.append(response.json())
            self.fail_poll = self.offline_after
        finally:
            route.abort("failed")

    def ordinary_poll(self):
        # Wait for a normal successful browser GET (not APIRequestContext).
        self.page.wait_for_event("response", predicate=lambda r:
                                 r.url.startswith(self.endpoint)
                                 and r.request.method == "GET" and r.status == 200,
                                 timeout=12000)


def classic_ui(page, view):
    expect(page.locator(".classics-play")).to_be_visible()
    pieces = [str(p) if p else "" for p in view["board"]]
    enabled = sorted(set(m[0] for m in view["legal"]))
    page.wait_for_function("""({pieces,enabled})=>{
      const cells=[...document.querySelectorAll('.classics-square')];
      return cells.length===pieces.length && cells.every(c=>
        (c.querySelector('[data-motion-key]')?.dataset.motionKey||'')===
          pieces[Number(c.dataset.index)] &&
        c.disabled===!enabled.includes(Number(c.dataset.index)));
    }""", arg={"pieces": pieces, "enabled": enabled}, timeout=12000)
    expect(page.locator(".classics-score [data-player].active")).to_have_attribute(
        "data-player", str(view["turn"]))
    expect(page.locator(".classics-square.selected,.classics-square.target")).to_have_count(0)


def tap_move(page, move):
    for index in move:
        page.locator(f'.classics-square[data-index="{index}"]').tap()


def classics(browser, base, game, errors):
    path = "/arcade/classics/" + game
    api = base + "/api/classics/" + game
    a, b = [guest(browser, base, path, f"loss{game}{i}", width, errors)
            for i, width in enumerate((320, 390))]
    try:
        a.locator('[data-mode="online"]').tap()
        expect(a.locator(".classics-room-code")).to_be_visible()
        code = a.locator(".classics-room-code").inner_text()
        b.locator("#classics-code").fill(code)
        b.locator(".classics-join button").tap()
        expect(b.locator(".classics-board")).to_be_visible()
        reader = api + "?code=" + code
        before = state(a, reader)
        assert before["seat"] == 1 and state(b, reader)["seat"] == 2
        classic_ui(a, before)
        fault = LostResponse(a, api)
        move = before["legal"][0]
        fault.arm()
        # The browser must experience a failed response, not a 200.
        with a.expect_event("requestfailed", predicate=lambda r:
                            r.url == api and r.method == "POST"):
            tap_move(a, move)
        assert len(fault.acks) == len(fault.posts) == 1
        assert fault.posts[0] == {"action": "move", "code": code,
                                  "revision": before["revision"], "move": move}
        accepted = state(a, reader)
        assert accepted["revision"] == before["revision"] + 1
        assert accepted["board"] == fault.acks[0]["board"] != before["board"]
        assert accepted["turn"] == 2
        classic_ui(a, accepted)
        expect(a.locator(".classics-error")).to_be_hidden()
        expect(a.locator(".classics-error")).to_have_text("")
        other = state(b, reader)
        classic_ui(b, other)
        fault.ordinary_poll()
        assert len(fault.posts) == 1 and state(a, reader)["revision"] == accepted["revision"]
        # The correct guest can play the next turn; the first can play again
        # once that normal action is received, without the lost POST repeating.
        with b.expect_response(lambda r: r.url == api and r.request.method == "POST") as moved:
            tap_move(b, other["legal"][0])
        assert moved.value.status == 200
        final = state(a, reader)
        assert final["revision"] == accepted["revision"] + 1 and final["turn"] == 1
        classic_ui(a, final)
        classic_ui(b, state(b, reader))
        assert len(fault.posts) == 1
        print(game, "lost committed move: only one POST, state and turn recovered")
    finally:
        a.context.close()
        b.context.close()


def ludo_ui(page, view):
    expect(page.locator(".ludo-table")).to_have_attribute("data-phase", "playing")
    expect(page.locator("#ludo-pieces button")).to_have_count(8)
    expect(page.locator("#ludo-dice")).to_have_attribute("data-face", str(view["last_die"]))
    if view["can_play"] and not view["die"]:
        expect(page.locator("#ludo-roll")).to_be_enabled()
    else:
        expect(page.locator("#ludo-roll")).to_be_disabled()
    for seat, pieces in enumerate(view["pieces"]):
        for index, progress in enumerate(pieces):
            button = page.locator(f'[data-piece="{seat}:{index}"]')
            expect(button).to_have_attribute("data-progress", str(progress))
            if view["can_play"] and view["turn"] == seat and index in view["legal"]:
                expect(button).to_be_enabled()
            else:
                expect(button).to_be_disabled()


def ludo(browser, base, errors):
    a, b = [guest(browser, base, "/ludo", f"lossludo{i}", width, errors)
            for i, width in enumerate((320, 390))]
    try:
        for page in (a, b):
            page.locator('label[for="ludo-choice-online"]').tap()
        form = a.locator('form[data-entry-panel="online"]')
        form.locator('[name="capacity"]').fill("2")
        form.get_by_role("button", name="Créer un salon").tap()
        expect(a.locator("#ludo-code")).to_be_visible()
        code = a.locator("#ludo-code").inner_text()
        room = base + "/ludo/" + code
        endpoint = room + "/state"
        b.locator('form.ludo-join [name="code"]').fill(code)
        b.locator("form.ludo-join button").tap()
        b.wait_for_url(room)
        expect(a.locator("#ludo-start")).to_be_enabled()
        with patch("ludo_routes.START_DELAY", 0):
            a.locator("#ludo-start").tap()
            expect(a.locator("#ludo-roll")).to_be_enabled()
        initial = state(a, endpoint)
        assert (initial["you"], state(b, endpoint)["you"]) == (0, 1)
        fault = LostResponse(a, endpoint)
        fault.arm(temporary_offline=True)
        with patch("ludo_engine.randbelow", return_value=5):
            with a.expect_event("requestfailed", predicate=lambda r:
                                r.url == endpoint and r.method == "POST"):
                a.locator("#ludo-roll").tap()
        assert len(fault.posts) == len(fault.acks) == 1
        assert fault.posts[0] == {"action": "roll", "revision": initial["revision"]}
        pending = state(a, endpoint)
        assert pending["revision"] == initial["revision"] + 1
        assert pending["die"] == 6 and sorted(pending["legal"]) == [0, 1, 2, 3]
        fault.ordinary_poll()
        ludo_ui(a, pending)
        ludo_ui(b, state(b, endpoint))
        expect(a.locator("#ludo-status")).to_have_text("")
        assert len(fault.posts) == 1

        piece = pending["legal"][0]
        fault.arm()
        with a.expect_event("requestfailed", predicate=lambda r:
                            r.url == endpoint and r.method == "POST"):
            a.locator(f'[data-piece="0:{piece}"]').tap()
        assert len(fault.posts) == len(fault.acks) == 2
        assert fault.posts[1] == {"action": "move", "piece": piece, "revision": pending["revision"]}
        final = state(a, endpoint)
        assert final["revision"] == pending["revision"] + 1
        assert final["pieces"][0][piece] == 0
        ludo_ui(a, final)
        ludo_ui(b, state(b, endpoint))
        fault.ordinary_poll()
        assert len(fault.posts) == 2 and state(a, endpoint)["revision"] == final["revision"]
        print("Ludo: lost committed roll and move, controls and pending die recovered")
    finally:
        a.context.close()
        b.context.close()


def main():
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder) / "loss.db"),
                          DATABASE_URL="", SECRET_KEY="guest-loss-browser",
                          SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = launch(pw)
            try:
                base = f"http://127.0.0.1:{server.server_port}"
                errors = []
                for game in ("echecs", "dames"):
                    classics(browser, base, game, errors)
                ludo(browser, base, errors)
                assert not errors, errors
            finally:
                browser.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    main()
