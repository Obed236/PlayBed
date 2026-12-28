"""Real mobile Chromium regression for active guest rooms, isolated SQLite.

Run manually with PYTHONPATH=. python tests/guest_active_resume_browser.py.
No mock identity, no seeded board, no public server or real player.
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


def read(page, url):
    response = page.request.get(url, max_redirects=0)
    assert response.status == 200 and response.url == url
    assert response.headers["content-type"].split(";")[0] == "application/json"
    return response.json()


def retained(view):
    # Countdown is clock-dependent, and move animations are response-specific.
    return {k: v for k, v in view.items()
            if k not in ("start_remaining_ms", "motion_frames")}


def new_guest(browser, base, path, alias, width, errors):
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


def reopen(page, url, errors):
    # A new document in the original guest's browser context preserves cookies;
    # neither write a guest token nor join the room again.
    context = page.context
    page.close()
    fresh = context.new_page()
    fresh.on("pageerror", lambda error: errors.append(str(error)))
    fresh.goto(url)
    return fresh


def classic_ui(page, view):
    expect(page.locator(".classics-play")).to_be_visible()
    squares = page.locator(".classics-square")
    expect(squares).to_have_count(len(view["board"]))
    # The second guest sees the board reversed, not merely a visible grid.
    order = list(range(len(view["board"])))
    if view["seat"] == 2:
        order.reverse()
    assert squares.evaluate_all("cells => cells.map(c => Number(c.dataset.index))") == order
    expected = [str(piece) if piece else "" for piece in view["board"]]
    enabled = sorted(set(move[0] for move in view["legal"]))
    page.wait_for_function("""({pieces, enabled}) => {
        const cells = [...document.querySelectorAll('.classics-square')];
        return cells.length === pieces.length && cells.every(c =>
          (c.querySelector('[data-motion-key]')?.dataset.motionKey || '') ===
            pieces[Number(c.dataset.index)] &&
          c.disabled === !enabled.includes(Number(c.dataset.index)));
    }""", arg={"pieces": expected, "enabled": enabled})
    expect(page.locator(".classics-score [data-player].active")).to_have_attribute(
        "data-player", str(view["turn"]))
    expect(page.locator(".classics-status")).to_contain_text(view["players"][view["turn"] - 1])
    expect(page.locator(".classics-square.selected,.classics-square.target,"
                        ".classics-square.captured-preview")).to_have_count(0)


def classic_move(page, api, view, move):
    assert move in view["legal"], (move, view["legal"])
    with page.expect_response(lambda response: response.url == api
                              and response.request.method == "POST") as result:
        for index in move:
            page.locator(f'.classics-square[data-index="{index}"]').tap()
    response = result.value
    assert response.status == 200
    updated = response.json()
    assert updated["revision"] == view["revision"] + 1
    assert updated["board"] != view["board"]
    classic_ui(page, updated)
    return updated


def classics(browser, base, game, errors):
    path = "/arcade/classics/" + game
    api = base + "/api/classics/" + game
    pages = [new_guest(browser, base, path, f"qa{game}{i}", width, errors)
             for i, width in enumerate((320, 390))]
    try:
        a, b = pages
        a.locator('[data-mode="online"]').tap()
        expect(a.locator(".classics-room-code")).to_be_visible()
        code = a.locator(".classics-room-code").inner_text()
        b.locator("#classics-code").fill(code)
        b.locator(".classics-join button").tap()
        endpoint = api + "?code=" + code
        for page in pages:
            expect(page.locator(".classics-board")).to_be_visible()

        # This real three-ply opening creates a compulsory two-jump sequence
        # in Dames. No hidden state is written into the database.
        opening = [[65, 56], [36, 47], [63, 54]] if game == "dames" else None
        for i in range(2):
            view = read(pages[i], endpoint)
            classic_ui(pages[i], view)
            classic_move(pages[i], api, view, opening[i] if opening else view["legal"][0])
        before = [read(page, endpoint) for page in pages]
        assert [view["seat"] for view in before] == [1, 2]
        assert before[0]["players"] == [f"qa{game}{i} (invité)" for i in range(2)]
        for i in range(2):
            classic_ui(pages[i], before[i])
            pages[i] = reopen(pages[i], base + path + "?resume=1", errors)
            expect(pages[i].locator("[data-classics]")).to_have_attribute("data-resume", code)
            after = read(pages[i], endpoint)
            assert retained(after) == retained(before[i])
            classic_ui(pages[i], after)

        if game == "dames":
            a, b = pages
            classic_move(a, api, read(a, endpoint), opening[2])
            pending = read(b, endpoint)
            capture = [47, 65, 43]
            assert capture in pending["legal"]
            classic_ui(b, pending)
            for index in capture[:2]:
                b.locator(f'.classics-square[data-index="{index}"]').tap()
            expect(b.locator(".classics-status")).to_have_text("Poursuis la prise")
            expect(b.locator(".classics-square.captured-preview").first).to_be_visible()
            assert retained(read(b, endpoint)) == retained(pending)
            pages[1] = reopen(b, base + path + "?resume=1", errors)
            assert retained(read(pages[1], endpoint)) == retained(pending)
            classic_ui(pages[1], pending)
            # Complete only after the user deliberately selects the full path.
            classic_move(pages[1], api, pending, capture)
            assert read(pages[0], endpoint)["revision"] == pending["revision"] + 1
        print(game, "two active guest seats, exact board and revision after reopen")
    finally:
        for page in pages:
            page.context.close()


def ludo_ui(page, view):
    expect(page.locator(".ludo-table")).to_have_attribute("data-phase", "playing")
    expect(page.locator("#ludo-pieces button")).to_have_count(8)
    expect(page.locator("#ludo-roll")).to_be_disabled()
    expect(page.locator("#ludo-dice")).to_have_attribute("aria-label", "Dé : 6")
    expect(page.locator("#ludo-instruction")).to_have_text(
        "Choisis un pion" if view["can_play"] else "Tour adverse")
    for seat, pieces in enumerate(view["pieces"]):
        for index, progress in enumerate(pieces):
            button = page.locator(f'[data-piece="{seat}:{index}"]')
            expect(button).to_have_attribute("data-progress", str(progress))
            if view["can_play"] and view["turn"] == seat and index in view["legal"]:
                expect(button).to_be_enabled()
            else:
                expect(button).to_be_disabled()


def start_ludo(page, endpoint):
    # The roll button exists enabled in the hidden lobby. Its enabled state
    # alone cannot prove that the asynchronous start request has committed.
    start_button = page.locator("#ludo-start")
    expect(start_button).to_be_visible()
    expect(start_button).to_be_enabled()
    lobby = read(page, endpoint)
    assert lobby["host"] and not lobby["started"] and len(lobby["players"]) == 2, lobby
    with patch("ludo_routes.START_DELAY", 0):
        with page.expect_response(lambda response: response.url == endpoint
                                  and response.request.method == "POST"
                                  and response.request.post_data_json.get("action") == "start") as started:
            start_button.tap()
        response = started.value
        expected = {"action": "start", "revision": lobby["revision"]}
        assert response.request.post_data_json == expected, (response.request.post_data_json, expected)
        assert response.status == 200, response.status
        ack = response.json()
        assert ack["started"] and not ack["starting"] and ack["can_play"] and ack["die"] == 0, ack
        assert ack["revision"] == lobby["revision"] + 1, (ack["revision"], lobby["revision"])
        expect(page.locator(".ludo-table")).to_have_attribute("data-phase", "playing")
        expect(page.locator("#ludo-roll")).to_be_visible()
        expect(page.locator("#ludo-roll")).to_be_enabled()
    # No player action has occurred after start; with START_DELAY=0 the full
    # authoritative view, including revision and countdown, must be identical.
    initial = read(page, endpoint)
    assert initial == ack, (initial, ack)
    return initial


def ludo(browser, base, errors):
    pages = [new_guest(browser, base, "/ludo", f"qaludo{i}", width, errors)
             for i, width in enumerate((320, 390))]
    try:
        a, b = pages
        for page in pages:
            page.locator('label[for="ludo-choice-online"]').tap()
        create = a.locator('form[data-entry-panel="online"]')
        create.locator('[name="capacity"]').fill("2")
        create.get_by_role("button", name="Créer un salon").tap()
        expect(a.locator("#ludo-code")).to_be_visible()
        code = a.locator("#ludo-code").inner_text()
        room = base + "/ludo/" + code
        endpoint = room + "/state"
        b.locator('form.ludo-join [name="code"]').fill(code)
        b.locator("form.ludo-join button").tap()
        b.wait_for_url(room)
        start = start_ludo(a, endpoint)
        with patch("ludo_engine.randbelow", return_value=5):
            with a.expect_response(lambda response: response.url == endpoint
                                   and response.request.method == "POST") as rolled:
                a.locator("#ludo-roll").tap()
        assert rolled.value.status == 200
        expected_roll = {"action": "roll", "revision": start["revision"]}
        assert rolled.value.request.post_data_json == expected_roll, (rolled.value.request.post_data_json, expected_roll)
        pending = rolled.value.json()
        assert pending["revision"] == start["revision"] + 1
        assert pending["die"] == 6 and sorted(pending["legal"]) == [0, 1, 2, 3]
        before = [read(page, endpoint) for page in pages]
        assert [view["you"] for view in before] == [0, 1]
        assert before[0]["players"][0]["name"] == "qaludo0 (invité)"
        assert before[1]["players"][1]["name"] == "qaludo1 (invité)"
        for i in range(2):
            ludo_ui(pages[i], before[i])
            pages[i] = reopen(pages[i], base + "/ludo", errors)
            expect(pages[i].locator("[data-ludo-resume]")).to_be_visible()
            pages[i].locator("[data-ludo-resume]").tap()
            pages[i].wait_for_url(room)
            after = read(pages[i], endpoint)
            assert retained(after) == retained(before[i])
            ludo_ui(pages[i], after)

        a, b = pages
        # A deliberate move after restoring the pending die, exactly once.
        piece = pending["legal"][0]
        with a.expect_response(lambda response: response.url == endpoint
                               and response.request.method == "POST") as moved:
            a.locator(f'[data-piece="0:{piece}"]').tap()
        assert moved.value.status == 200
        expected_move = {"action": "move", "piece": piece, "revision": pending["revision"]}
        assert moved.value.request.post_data_json == expected_move, (moved.value.request.post_data_json, expected_move)
        after = moved.value.json()
        assert after["revision"] == pending["revision"] + 1
        expect(a.locator(f'[data-piece="0:{piece}"]')).to_have_attribute("data-progress", "0")
        expect(b.locator(f'[data-piece="0:{piece}"]')).to_have_attribute("data-progress", "0")
        assert read(b, endpoint)["pieces"] == after["pieces"]
        assert read(a, endpoint)["revision"] == after["revision"]
        print("Ludo: real guest online, pending six and legal controls retained")
    finally:
        for page in pages:
            page.context.close()


def main():
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(folder) / "resume.db"),
                          DATABASE_URL="", SECRET_KEY="guest-active-resume-tests",
                          SESSION_COOKIE_SECURE="0")
        from wsgi import app
        server = make_server("127.0.0.1", 0, app, threaded=True)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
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
            worker.join()
            server.server_close()


if __name__ == "__main__":
    main()
