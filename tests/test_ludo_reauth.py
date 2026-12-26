"""Ludo reauthentication: real account policy, isolated fictitious database."""
import re
import subprocess
import unittest
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import test_account_policy as policy


class LudoReauthTests(unittest.TestCase):
    def test_dom_poll_and_mutation_401(self):
        subprocess.run(['node', str(Path(__file__).with_name('ludo_reauth_dom.cjs'))],
                       check=True, timeout=20)

    def test_expired_player_reauth_preserves_seat_and_revision(self):
        helper = policy.AccountPolicyTests()
        host, guest, outsider = [helper.player() for _ in range(3)]
        for client, name in ((host, 'reauth_host'), (guest, 'reauth_guest'), (outsider, 'reauth_outside')):
            self.assertEqual(helper.auth(client, name).status_code, 200)
            self.assertEqual(client.get('/salles').status_code, 200)

        def token(client):
            with client.session_transaction() as state:
                return state['ludo_token']

        room = host.post('/ludo/create', data=dict(token=token(host), mode='online', capacity=4)).location
        code = room.rsplit('/', 1)[1]
        self.assertRegex(code, r'^[0-9]{5}$')
        self.assertEqual(guest.post('/ludo/join', data=dict(token=token(guest), code=code)).status_code, 302)
        path = room + '/state'
        before = host.get(path).json
        action = dict(action='start', revision=before['revision'])
        self.assertEqual(host.post(path, json=action, headers={'X-Ludo-Token':token(host)}).status_code, 200)
        self.assertEqual(outsider.post('/ludo/join', data=dict(token=token(outsider), code=code)).status_code, 409)
        self.assertEqual(outsider.get(path).status_code, 403)
        page = guest.get(room)
        anchor = re.search(r'<a id="ludo-reauth"[^>]*href="([^"]+)" hidden>', page.text)
        self.assertIsNotNone(anchor)
        login_link = unescape(anchor.group(1))
        target = urlsplit(login_link)
        self.assertEqual((target.scheme, target.netloc, target.path), ('', '', '/compte'))
        self.assertEqual(parse_qs(target.query), {'next':[room]})
        stale = token(guest)
        current = host.get(path).json
        with policy.db_connection() as conn:
            conn.execute('UPDATE player_accounts SET auth_version=auth_version+1 WHERE handle=?', ('@reauth_guest',))
        self.assertEqual(guest.get(path).status_code, 401)
        mutation = dict(action='roll', revision=current['revision'])
        self.assertEqual(guest.post(path, json=mutation, headers={'X-Ludo-Token':stale}).status_code, 401)
        self.assertEqual(host.get(path).json['revision'], current['revision'])
        self.assertEqual(guest.get(login_link).status_code, 200)
        self.assertEqual(helper.auth(guest, 'reauth_guest', 'login', next=room).location, room)
        self.assertEqual(guest.get(room).status_code, 200)
        self.assertNotEqual(token(guest), stale)
        resumed = guest.get(path).json
        self.assertEqual(resumed['you'], 1)
        self.assertFalse(resumed['host'])
        self.assertEqual(resumed['revision'], current['revision'])
        self.assertEqual(resumed['pieces'], current['pieces'])
        self.assertEqual(resumed['players'], current['players'])
        self.assertEqual(guest.get('/ludo/reprendre').location, room)
        self.assertEqual(guest.post(path, json=mutation, headers={'X-Ludo-Token':stale}).status_code, 403)
        self.assertEqual(host.get(path).json['revision'], current['revision'])
        # If another tab already signed the player in, the same trusted link
        # goes straight back to the room with a fresh page and token.
        self.assertEqual(guest.get(login_link).location, room)
