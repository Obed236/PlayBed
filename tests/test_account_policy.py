"""Production entry points: never enable the historical guest mechanics fixture."""
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit
import unittest

import test_playbed
from identity_policy import API_ENDPOINTS, PUBLIC_ENDPOINTS, admin_endpoint

application = test_playbed.app.app
db_connection = test_playbed.db_connection


class AccountPolicyTests(unittest.TestCase):
    clients_created = 0

    def player(self):
        client = application.test_client()
        type(self).clients_created += 1
        client.environ_base["REMOTE_ADDR"] = f"203.0.113.{30+type(self).clients_created}"
        return client

    def auth(self, client, name, mode="register", **fields):
        response = client.get("/compte")
        self.assertEqual(response.status_code, 200)
        with client.session_transaction() as state:
            token = state["social_token"]
        return client.post("/compte/acces", data={
            "handle": name, "password": "secure-test-password", "mode": mode,
            "token": token, **fields,
        })

    def test_public_discovery_support_and_account_pages_remain_open(self):
        client = self.player()
        for path in ("/", "/jeux", "/jeux/ludo", "/classement", "/classement/periode/jour",
                     "/contact", "/faq", "/comment-jouer", "/politique-confidentialite",
                     "/conditions-utilisation", "/mentions-legales", "/ready", "/health",
                     "/compte"):
            self.assertEqual(client.get(path).status_code, 200, path)
        with client.session_transaction() as state:
            self.assertNotIn("guest_token", state)
            self.assertNotIn("handle", state)
        login=client.get("/compte")
        self.assertIn('id="connexion"',login.text)
        self.assertNotIn('id="inscription"',login.text)
        self.assertNotIn('id="oubli"',login.text)
        self.assertNotIn("Ton profil PlayBed",login.text)
        signup=client.get("/compte?vue=inscription")
        self.assertEqual(signup.status_code,200)
        self.assertIn("Un compte gratuit",signup.text)
        self.assertIn('id="inscription"',signup.text)
        self.assertNotIn('id="connexion"',signup.text)
        self.assertNotIn('id="oubli"',signup.text)
        # The public support page still works in a browser with no login.
        self.assertIn("Type de demande", client.get("/contact").text)
        self.assertIn("/admin/login", client.get("/admin").location)

    def test_separate_account_views_keep_destination_and_failed_form(self):
        import html
        import re
        import secrets

        client=self.player()
        name='viewqa'+secrets.token_hex(4)
        password='fictitious-separate-form-password'
        target='/salles?jeu=party&party_game=bingo'
        def link(response,view):
            href=re.search(r'data-account-view="'+view+r'" href="([^"]+)"',response.text).group(1)
            result=html.unescape(href)
            self.assertEqual(parse_qs(urlsplit(result).query).get('next'),[target])
            return result
        def checked(response,view,status=200):
            self.assertEqual(response.status_code,status)
            self.assertIn('no-store',response.headers['Cache-Control'])
            self.assertIn('noindex',response.headers['X-Robots-Tag'])
            for marker in ('connexion','inscription','oubli'):
                self.assertEqual(f'id="{marker}"' in response.text,marker==view)
            self.assertIn('name="next" value="/salles?jeu=party&amp;party_game=bingo"',response.text)
            decorative=status==200 and view!='oubli' and 'id="recovery-code"' not in response.text
            self.assertEqual('class="guest-choice-decoration" aria-hidden="true"></div>' in response.text,decorative)
        def token():
            with client.session_transaction() as state:return state['social_token']

        login=client.get('/compte',query_string={'next':target,'pseudo':name})
        checked(login,'connexion')
        signup=client.get(link(login,'register'));checked(signup,'inscription')
        self.assertIn('conditions d’utilisation',signup.text)
        self.assertIn('Confidentialité',signup.text)
        self.assertIn(f'name="handle" value="{name}"',signup.text)
        data={'token':token(),'handle':name,'password':password,'mode':'register','next':target}
        checked(client.post('/compte/acces',data={**data,'password':'x'}),'inscription',400)
        self.assertEqual(client.post('/compte/acces',data={**data,'token':'wrong'}).status_code,403)
        made=client.post('/compte/acces',data=data)
        self.assertEqual(made.status_code,200)
        old_code=re.search(r'id="recovery-code">([^<]+)',made.text).group(1)
        self.assertIn('Continuer vers mon jeu',made.text)
        self.assertEqual(client.get('/compte?vue=inscription').status_code,302)
        self.assertNotIn(old_code,client.get('/profil').text)
        self.assertEqual(client.post('/compte/sortir',data={'token':token()}).status_code,302)
        login=client.get('/compte',query_string={'next':target,'pseudo':name})
        checked(login,'connexion')
        checked(client.post('/compte/acces',data={**data,'mode':'login','token':token(),'password':'fictitious-wrong-pass'}),'connexion',400)
        recovery=client.get(link(login,'recover'));checked(recovery,'oubli')
        self.assertIn(f'name="handle" value="{name}"',recovery.text)
        recover_data={'token':token(),'handle':name,'code':old_code,'password':'fictitious-new-password','confirm':'fictitious-new-password','next':target}
        checked(client.post('/compte/recuperer',data={**recover_data,'code':'bad-code'}),'oubli',400)
        reset=client.post('/compte/recuperer',data=recover_data)
        checked(reset,'connexion')
        new_code=re.search(r'id="recovery-code">([^<]+)',reset.text).group(1)
        self.assertNotEqual(old_code,new_code)
        self.assertNotIn(new_code,client.get('/compte',query_string={'next':target}).text)
        self.assertEqual(client.post('/compte/recuperer',data={**recover_data,'token':token()}).status_code,400)
        signed=client.post('/compte/acces',data={**data,'mode':'login','token':token(),'password':recover_data['password']})
        self.assertEqual(signed.status_code,302);self.assertEqual(signed.location,target)

    def test_all_registered_player_routes_guard_default(self):
        client = self.player()
        # Simulate an invalid, stale proof with old names and game tokens.
        # No guard may authenticate it or silently mint a replacement guest.
        with client.session_transaction() as state:
            state.update(pseudo="@madeup", guest_progress="old-proof", guest_token="invalid-fixture-proof",
                         strategy_token="old", naval_token="old", ludo_token="old")
        before = None
        with db_connection() as conn:
            before = conn.execute("SELECT COUNT(*) AS n FROM ludo_rooms").fetchone()["n"]
        # Explicitly enumerate every live route from the production Flask map:
        # new games cannot silently fall outside this test or the policy.
        for rule in application.url_map.iter_rules():
            if rule.endpoint in PUBLIC_ENDPOINTS or admin_endpoint(rule.endpoint):
                continue
            path = rule.rule
            if "<any(" in path:
                choices = path.split("<any(", 1)[1].split("):game>", 1)[0]
                path = path.replace("<any(" + choices + "):game>", choices.split(",")[0].strip(chr(39)+chr(34)))
            if rule.endpoint.startswith("original_"):
                path = path.replace("<game>", "courrier-des-iles").replace("<filename>", "game.js")
            for key, value in {"game":"pom", "code":"12345", "match_id":"0"*32, "token":"abc"}.items():
                path = path.replace("<"+key+">", value)
            self.assertNotIn("<", path, rule)
            with self.subTest(path=path, endpoint=rule.endpoint):
                if rule.endpoint == "party.invite":
                    # Generic invitation GET is intentionally public: no lookup, no proof minted.
                    resp = client.get("/party/invite/ABCDEF")
                    self.assertEqual(resp.status_code, 200)
                    self.assertIn("Invitation PlayBed Party", resp.text)
                    self.assertIn("no-store", resp.headers.get("Cache-Control", ""))
                    continue
                if "GET" in rule.methods:
                    resp = client.get(path)
                    self.assertIn(resp.status_code, {302,401}, rule)
                    if resp.status_code == 302:
                        self.assertTrue(resp.location.startswith("/compte"), resp.location)
                    else:
                        self.assertIn("login_url", resp.json)
                if "POST" in rule.methods:
                    response = client.post(path, json={"name":"@fake","action":"create","mode":"online"})
                    self.assertEqual(response.status_code, 401, rule)
        with db_connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM ludo_rooms").fetchone()["n"], before)
        self.assertEqual(client.get("/profil").status_code, 302)
        with client.session_transaction() as state:
            self.assertEqual(state.get("guest_token"), "invalid-fixture-proof")
            self.assertNotIn("handle", state)

    def test_leaderboard_highlight_requires_authenticated_linked_account(self):
        import re
        import secrets
        alias='rankqa'+secrets.token_hex(4)
        account,guest,anonymous=self.player(),self.player(),self.player()
        self.assertEqual(self.auth(account,alias).status_code,200)
        guest.get('/compte/invite')
        with guest.session_transaction() as state:token=state['social_token']
        self.assertEqual(guest.post('/compte/invite',data={'token':token,'pseudo':alias}).status_code,302)
        now=datetime.now(timezone.utc).isoformat()
        with db_connection() as conn:
            for name in (alias,'@'+alias):
                conn.execute('INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)',(name,'pom',9999,now))
        def rows(page):
            table=page.text.split('<tbody>',1)[1].split('</tbody>',1)[0]
            return {name:next((markup for markup in re.findall(r'<tr\b[^>]*>.*?</tr>',table,re.S) if '<strong>'+name+'</strong>' in markup),None)
                    for name in (alias,'@'+alias)}
        try:
            for path in ('/classement','/classement/periode/jour','/classement/periode/semaine','/classement/periode/mois'):
                for c in (guest,anonymous,account):
                    page=c.get(path);self.assertEqual(page.status_code,200)
                    data=rows(page);self.assertTrue(all(data.values()),(path,data))
                    self.assertIn('Historique',data[alias]);self.assertNotIn('class="me"',data[alias])
                    self.assertNotIn('Historique',data['@'+alias])
                    self.assertEqual('class="me"' in data['@'+alias],c is account)
                    self.assertEqual('class="my-rank-strip"' in page.text,c is account)
            with db_connection() as conn:
                self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM scores WHERE pseudo IN (?,?)',(alias,'@'+alias)).fetchone()['n'],2)
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM scores WHERE pseudo IN (?,?)',(alias,'@'+alias))

    def test_old_pseudo_form_never_creates_active_guest_identity(self):
        owner = self.player()
        self.assertEqual(self.auth(owner,"strictowner").status_code,200)
        for value in ("StrictOwner", "NotRegistered", "@strictowner"):
            other = self.player()
            response = other.post("/pseudo",data={"pseudo":value,"jeu":"ludo"})
            self.assertEqual(response.status_code,302)
            self.assertIn("/compte?",response.location)
            self.assertEqual(other.get(response.location).status_code,200)
            with other.session_transaction() as state:
                self.assertNotIn("handle",state)
                self.assertNotIn("pseudo",state)
                self.assertNotIn("guest_token",state)
            # Old forms and deliberate GET never choose a pseudo for the player.
            choice=other.get("/start/ludo",follow_redirects=True)
            self.assertEqual(choice.request.path,"/compte/invite")
            with other.session_transaction() as state:
                self.assertNotIn("guest_token",state);token=state["social_token"]
            name="chosen"+str(len(value))+str(self._testMethodName.count("form"))
            r=other.post("/compte/invite",data={"token":token,"pseudo":name,"next":"/start/ludo"})
            self.assertEqual(r.status_code,302);self.assertEqual(r.location,"/start/ludo")
            with other:
                self.assertEqual(other.get(r.location,follow_redirects=True).status_code,200)
                from guest_identity import current_guest
                guest=current_guest()
                self.assertEqual(guest["pseudo"],name)
                self.assertNotEqual(guest["pseudo"].casefold().removeprefix("@"),value.casefold().removeprefix("@"))
            with other.session_transaction() as state:
                self.assertNotIn("handle",state)
                self.assertIn("guest_token",state)
        self.assertEqual(self.auth(other,"strictowner","login").status_code,400)
        self.assertEqual(self.auth(other,"strictowner","login",guest_login_confirm="1").status_code,302)
        self.assertEqual(other.get("/profil").status_code,200)

    def test_authentication_returns_to_game_and_real_room_invitation(self):
        host, entrant = self.player(), self.player()
        self.assertEqual(self.auth(host,"stricthost").status_code,200)
        host.get("/ludo")
        with host.session_transaction() as state:
            token=state["ludo_token"]
        created=host.post("/ludo/create",data={"token":token,"mode":"online","capacity":2,"name":"Usurper"})
        self.assertEqual(created.status_code,302)
        room=created.location
        self.assertTrue(room.startswith("/ludo/"))
        redirect=entrant.get(room)
        self.assertEqual(parse_qs(urlsplit(redirect.location).query)["next"],[room])
        login_page=entrant.get(redirect.location)
        self.assertIn(f'name="next" value="{room}"',login_page.text)
        self.assertEqual(self.auth(entrant,"strictentrant",next=room).status_code,200)
        # Registration shows one-time recovery material and the saved room link.
        joined_page=entrant.get(room)
        self.assertEqual(joined_page.status_code,200)
        with entrant.session_transaction() as state:
            token=state["ludo_token"]
        joined=entrant.post("/ludo/join",data={"token":token,"code":room.rsplit("/",1)[1],"name":"Usurper"})
        self.assertEqual(joined.status_code,302)
        self.assertEqual([p["name"] for p in host.get(room+"/state").json["players"]],["@stricthost","@strictentrant"])
        extra=self.player()
        destination="/salles?jeu=party&party_game=bingo"
        redirected=extra.get(destination)
        self.assertEqual(parse_qs(urlsplit(redirected.location).query)["next"],[destination])
        login=self.auth(extra,"strictentrant","login",next=destination)
        self.assertEqual(login.location,destination)
        self.assertEqual(extra.get(destination).status_code,200)
        playing=extra.get("/start/pom",follow_redirects=True)
        self.assertEqual(playing.request.path,"/play/pom")
        with extra.session_transaction() as state:
            secret=state["current_game"]["secret"]
        self.assertEqual(extra.post("/play/pom",data={"guess":secret}).status_code,200)
        with db_connection() as conn:
            self.assertGreater(conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo='@strictentrant'").fetchone()["n"],0)
        # Same account may authenticate on a new browser and return to existing room.
        newcomer=self.player()
        self.assertEqual(self.auth(newcomer,"strictentrant","login",next=room).location,room)
        self.assertEqual(newcomer.get(room+"/state").status_code,200)

    def test_login_never_redirects_to_external_or_unrelated_privileged_paths(self):
        owner=self.player()
        self.assertEqual(self.auth(owner,"strictreturn").status_code,200)
        for target in ("https://evil.test/", "//evil.test/", "/%2f%2fevil.test/",
                       "/\\evil.test/", "/admin", "/api/strategy/echecs", "/compte", "/ludo/12345/chat"):
            with self.subTest(target=target):
                client=self.player()
                response=self.auth(client,"strictreturn","login",next=target)
                self.assertEqual(response.location,"/profil#compte")
        client=self.player()
        valid="/start/pom"
        self.assertEqual(self.auth(client,"strictreturn","login",next=valid).location,valid)

    def test_legacy_scores_ranked_but_unassigned(self):
        client=self.player()
        self.assertEqual(self.auth(client,"publicaccountonly").status_code,200)
        now=datetime.now(timezone.utc).isoformat()
        with db_connection() as conn:
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",("LegacyHidden123","pom",9999,now))
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",("@publicaccountonly","pom",9998,now))
        board=client.get("/classement").text
        self.assertIn("@publicaccountonly",board)
        self.assertIn("LegacyHidden123",board)
        self.assertIn("Historique",board)
        self.assertNotIn("/joueur/LegacyHidden123",board)
        self.assertEqual(client.get("/joueur/LegacyHidden123").status_code,404)
        self.assertEqual(client.get("/joueur/@publicaccountonly").status_code,200)
        with db_connection() as conn:
            self.assertEqual(conn.execute("SELECT points FROM scores WHERE pseudo='LegacyHidden123'").fetchone()["points"],9999)


if __name__ == "__main__":
    unittest.main()
