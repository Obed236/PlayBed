"""Private chat and voice signaling authorization via real Flask routes."""
import os
import hmac
import base64
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_playbed
from legacy_identity_fixture import legacy_game_scenarios

application = test_playbed.app.app


class LudoChatTests(unittest.TestCase):
    fixture_serial = 0

    def setUp(self):
        fixture = legacy_game_scenarios(application)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)
        self.host, self.guest, self.outsider = [application.test_client() for _ in range(3)]
        # Distinct fictitious clients per test; rate limits remain live and
        # should not depend on unrelated scenarios sharing the loopback IP.
        type(self).fixture_serial += 1
        for index, client in enumerate((self.host, self.guest, self.outsider)):
            client.environ_base['REMOTE_ADDR'] = f'198.18.35.{3 * type(self).fixture_serial + index}'
        self.path = self.form(self.host, "create", mode="online", capacity=4, name="Camille").location
        self.code = self.path.rsplit("/", 1)[-1]
        self.assertEqual(self.form(self.guest, "join", code=self.code, name="Jules").status_code, 302)
        self.api = self.path + "/chat"
        self.host_voice = "a" * 24
        self.guest_voice = "b" * 24
        self.sdp = "v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"

    def token(self, client):
        client.get("/ludo")
        with client.session_transaction() as state:
            return state["ludo_token"]

    def form(self, client, endpoint, **fields):
        return client.post("/ludo/" + endpoint, data=dict(token=self.token(client), **fields))

    def post(self, client, **data):
        return client.post(self.api, json=data, headers={"X-Ludo-Token": self.token(client)})

    def test_text_permissions_and_limits(self):
        self.assertIn("microphone=(self)", self.host.get(self.path).headers["Permissions-Policy"])
        self.assertIn("microphone=()", self.outsider.get(self.path).headers["Permissions-Policy"])
        self.assertIn("microphone=()", self.host.get("/").headers["Permissions-Policy"])
        self.assertEqual(self.outsider.get(self.api).status_code, 403)
        self.assertEqual(self.post(self.outsider, action="message", text="intrusion").status_code, 403)
        self.assertEqual(self.host.post(self.api, json={"action": "message", "text": "csrf"}).status_code, 403)
        self.assertEqual(self.host.post(self.api, json={"action": "message", "text": "csrf"},
                         headers={"X-Ludo-Token": self.token(self.host), "Origin": "https://evil.test"}).status_code, 403)
        self.assertEqual(self.post(self.host, action="message", text="a"*281).status_code, 400)
        self.assertEqual(self.post(self.host, action="message", text="\u0000").status_code, 400)
        result = self.post(self.host, action="message", text="<img onerror=alert(1)>\u202e",
                           name="Spoofed", sender=1)
        self.assertEqual(result.status_code, 200)
        saved = self.guest.get(self.api).json["messages"][0]
        self.assertEqual(saved["name"], "Camille")
        self.assertEqual(saved["sender"], 0)
        self.assertEqual(saved["text"], "<img onerror=alert(1)>")
        self.assertNotIn("voice", saved)
        for n in range(5):
            self.assertEqual(self.post(self.host, action="message", text=f"Message {n}").status_code, 200)
        self.assertEqual(self.post(self.host, action="message", text="Flood").status_code, 429)
        self.assertEqual(self.post(self.guest, action="message", text="Réponse").status_code, 200)
        self.assertIn("no-store", self.host.get(self.api).headers["Cache-Control"])

    def test_voice_signals_only_active_recipient_and_epoch(self):
        with patch.dict(os.environ, {"PLAYBED_STUN_URLS": "", "PLAYBED_TURN_URLS": ""}):
            join_host = self.post(self.host, action="join", voice=self.host_voice)
        self.assertEqual(join_host.status_code, 200)
        self.assertTrue(join_host.json["voices"][0]["muted"])
        self.assertEqual(join_host.json["ice_servers"], [])
        self.assertEqual(self.post(self.host, action="join", voice="c"*24).status_code, 409)
        self.assertEqual(self.post(self.guest, action="join", voice=self.guest_voice).status_code, 200)
        self.assertNotIn("id", self.host.get(self.api).json["voices"][0])
        self.assertEqual(self.post(self.host, action="signal", voice=self.host_voice, target=1,
                        target_id=self.guest_voice, kind="offer", payload={"sdp": self.sdp + "m=video 9 RTP\r\n"}).status_code, 400)
        self.assertEqual(self.post(self.host, action="signal", voice="x"*24, target=1,
                        target_id=self.guest_voice, kind="offer", payload={"sdp": self.sdp}).status_code, 409)
        self.assertEqual(self.post(self.host, action="signal", voice=self.host_voice, target=1,
                        target_id=self.guest_voice, kind="offer", payload={"sdp": self.sdp}).status_code, 200)
        candidate = {"candidate": "candidate:1 1 UDP 123 127.0.0.1 55555 typ host", "sdpMid": "0", "sdpMLineIndex": 0}
        self.assertEqual(self.post(self.host, action="signal", voice=self.host_voice, target=1,
                        target_id=self.guest_voice, kind="candidate", payload=candidate).status_code, 200)
        self.assertNotIn("signals", self.guest.get(self.api).json)
        self.assertEqual(self.post(self.host, action="poll", voice=self.host_voice, after=0).json["signals"], [])
        self.assertEqual(self.post(self.outsider, action="poll", voice=self.guest_voice, after=0).status_code, 403)
        data = self.post(self.guest, action="poll", voice=self.guest_voice, after=0).json
        self.assertEqual([s["kind"] for s in data["signals"]], ["offer", "candidate"])
        self.assertEqual(data["signals"][0]["sender"], 0)
        signal_id = data["signals"][-1]["id"]
        self.assertEqual(self.post(self.guest, action="poll", voice=self.guest_voice, after=signal_id).json["signals"], [])
        self.assertEqual(self.post(self.guest, action="mute", voice=self.guest_voice, muted=False).status_code, 200)
        self.assertFalse(self.host.get(self.api).json["voices"][1]["muted"])
        self.assertEqual(self.post(self.guest, action="leave", voice=self.guest_voice).status_code, 200)
        self.assertEqual(self.post(self.host, action="signal", voice=self.host_voice, target=1,
                        target_id=self.guest_voice, kind="offer", payload={"sdp": self.sdp}).status_code, 409)
        self.assertEqual(self.post(self.guest, action="join", voice="d"*24).status_code, 200)
        self.assertEqual(self.post(self.guest, action="poll", voice="d"*24, after=0).json["signals"], [])

    def test_voice_timeout_text_retention_and_non_online_rooms(self):
        t = 1893456000
        with patch("ludo_chat.time.time", return_value=t), patch("ludo_routes.time.time", return_value=t):
            # Existing room expires at the normal wall time, so use real
            # timestamps relative to a new room created under the test clock.
            path = self.form(self.host, "create", mode="online", capacity=2, name="Camille").location
            self.api = path + "/chat"
            self.assertEqual(self.post(self.host, action="join", voice=self.host_voice).status_code, 200)
            self.assertEqual(self.post(self.host, action="message", text="Éphémère").status_code, 200)
        with patch("ludo_chat.time.time", return_value=t+25), patch("ludo_routes.time.time", return_value=t+25):
            self.assertEqual(self.host.get(self.api).json["voices"], [])
            self.assertEqual(self.post(self.host, action="poll", voice=self.host_voice, after=0).status_code, 409)
        with patch("ludo_chat.time.time", return_value=t+1801), patch("ludo_routes.time.time", return_value=t+1801):
            self.assertEqual(self.host.get(self.api).json["messages"], [])
        solo = self.form(self.host, "create", mode="solo", capacity=2, name="Solo").location
        self.assertNotIn('id="ludo-chat"', self.host.get(solo).text)
        self.assertEqual(self.host.get(solo+"/chat").status_code, 404)
        self.assertIn("microphone=()", self.host.get(solo).headers["Permissions-Policy"])

    def test_turn_rest_credentials_are_short_lived(self):
        from ludo_chat import ice_servers
        with patch.dict(os.environ, {"PLAYBED_STUN_URLS": "",
                                     "PLAYBED_TURN_URLS": "turn:127.0.0.1:3478",
                                     "PLAYBED_TURN_SECRET": "fixture-secret"}):
            result = ice_servers(1000)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["username"].split(":")[0], "4600")
        expected = base64.b64encode(hmac.digest(b"fixture-secret", result[0]["username"].encode(), "sha1")).decode()
        self.assertEqual(result[0]["credential"], expected)
        self.assertNotEqual(result[0]["credential"], "fixture-secret")


    def test_expired_chat_rows_are_cleaned_after_authenticated_write(self):
        stale = self.form(self.host, "create", mode="online", capacity=2, name="Camille").location.rsplit("/", 1)[-1]
        with test_playbed.db_connection() as conn:
            conn.execute("INSERT INTO ludo_chat(code,state,expires_at) VALUES (?,?,?)", (stale, "{}", 1))
        self.assertEqual(self.post(self.host, action="message", text="Nettoyage").status_code, 200)
        with test_playbed.db_connection() as conn:
            row = conn.execute("SELECT code FROM ludo_chat WHERE code=?", (stale,)).fetchone()
        self.assertIsNone(row)


    def test_listener_join_default_and_explicit_microphone_state(self):
        default=self.post(self.host,action="join",voice=self.host_voice)
        self.assertTrue(default.json["voices"][0]["muted"])
        self.assertEqual(self.post(self.guest,action="join",voice=self.guest_voice,muted="false").status_code,400)
        joined=self.post(self.guest,action="join",voice=self.guest_voice,muted=False)
        self.assertFalse(joined.json["voices"][1]["muted"])
        self.assertEqual(self.post(self.guest,action="mute",voice=self.guest_voice,muted=True).status_code,200)
        result=self.post(self.guest,action="poll",voice=self.guest_voice,after=0)
        self.assertTrue(result.json["voice_active"])
        self.assertTrue(result.json["voices"][1]["muted"])


    def test_toast_is_online_only_between_board_and_controls(self):
        page = self.host.get(self.path)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.text.count('id="ludo-chat-toast"'), 1)
        self.assertRegex(page.text, r'id="ludo-chat-toast"[^>]*role="status"[^>]*aria-live="polite"[^>]*aria-atomic="true"[^>]*></div>\s*<div id="ludo-controls" hidden>')
        self.assertLess(page.text.index('id="ludo-board"'), page.text.index('id="ludo-chat-toast"'))
        self.assertLess(page.text.index('id="ludo-chat-toast"'), page.text.index('id="ludo-controls"'))
        self.assertLess(page.text.index('id="ludo-controls"'), page.text.index('id="ludo-roll"'))
        local = self.form(self.host, "create", mode="local", capacity=2, name="Camille")
        self.assertNotIn('id="ludo-chat-toast"', self.host.get(local.location).text)



class LudoVoiceResumeCueTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node required for DOM model")
    def test_chat_toast_duration_queue_safety_and_resume(self):
        subprocess.run(["node", str(Path(__file__).with_name("ludo_chat_toast_dom.cjs"))],
                       check=True, timeout=30)

    @unittest.skipUnless(shutil.which("node"), "Node required for DOM model")
    def test_partial_voice_recovery(self):
        subprocess.run(["node", str(Path(__file__).with_name("ludo_voice_partial_dom.cjs"))],
                       check=True, timeout=15)

    @unittest.skipUnless(shutil.which("node"), "Node required for DOM model")
    def test_background_cue_and_muted_resume(self):
        subprocess.run(["node", str(Path(__file__).with_name("ludo_voice_resume_dom.cjs"))],
                       check=True, timeout=15)
