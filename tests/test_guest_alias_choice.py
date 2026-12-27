"""Production request contracts for a deliberate pseudo, with local fictitious data."""
import hashlib
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from urllib.parse import parse_qs,urlsplit

import test_playbed
from database import db_connection
import guest_identity as gi
import party

app=test_playbed.app.app


class GuestAliasChoiceTests(unittest.TestCase):
    serial=0
    def client(self):
        c=app.test_client();type(self).serial+=1
        c.environ_base["REMOTE_ADDR"]="198.19.12."+str(type(self).serial)
        return c

    def token(self,c,key="social_token"):
        with c.session_transaction() as state:return state[key]

    def count(self,table):
        with db_connection() as conn:return conn.execute("SELECT COUNT(*) AS n FROM "+table).fetchone()["n"]

    def choose(self,c,pseudo,target="/start/pom",page=True):
        if page:c.get("/compte/invite",query_string={"next":target})
        return c.post("/compte/invite",data={"token":self.token(c),"pseudo":pseudo,"next":target})

    def proof(self,c):
        token=self.token(c,"guest_token")
        return hashlib.sha256(token.encode()).hexdigest(),token

    def old_guest(self,c,pseudo):
        self.assertEqual(self.choose(c,pseudo).status_code,302)
        gid,_=self.proof(c)
        with db_connection() as conn:conn.execute("UPDATE guest_players SET alias_chosen=NULL WHERE id=?",(gid,))
        return gid

    def test_discovery_and_game_gate_before_any_guest_or_game_state(self):
        c=self.client();before={t:self.count(t) for t in ("guest_players","guest_scores","strategy_rooms","ludo_rooms")}
        for path in ("/","/jeux","/compte","/compte/invite","/jeux/pom","/classement"):
            self.assertEqual(c.get(path).status_code,200)
        for path in ("/start/pom","/play/pom","/restart/pom","/arcade/originals/imprimerie-des-mots/","/arcade/strategy/puissance4","/ludo","/arcade/calcul","/action-verite/local"):
            r=c.get(path);self.assertEqual(r.status_code,302,path)
            self.assertEqual(urlsplit(r.location).path,"/compte/invite")
            self.assertEqual(parse_qs(urlsplit(r.location).query)["next"],[path])
            form=c.get(r.location);self.assertEqual(form.status_code,200)
            self.assertIn('name="pseudo"',form.text);self.assertNotIn('name="password"',form.text)
            self.assertIn("no-store",form.headers["Cache-Control"])
            self.assertIn("Se connecter ou créer un compte",form.text)
        self.assertEqual(c.get("/arcade/originals/imprimerie-des-mots/game.js").status_code,302)
        self.assertEqual(c.post("/api/strategy/puissance4",json={"action":"create","mode":"solo"}).status_code,401)
        self.assertEqual(c.post("/play/pom",json={"guess":1}).status_code,401)
        self.assertEqual(c.get("/salles").location,"/compte?next=/salles")
        with c.session_transaction() as state:
            self.assertNotIn("guest_token",state);self.assertNotIn("current_game",state)
        self.assertEqual({t:self.count(t) for t in before},before)

    def test_require_valid_alias_and_csrf_and_preserve_exact_game_return(self):
        c=self.client();target="/arcade/strategy/puissance4?mode=solo"
        form=c.get("/compte/invite",query_string={"next":target});self.assertEqual(form.status_code,200)
        self.assertEqual(c.post("/compte/invite",data={"pseudo":"validname"}).status_code,403)
        token=self.token(c)
        self.assertEqual(c.post("/compte/invite",data={"token":token,"pseudo":"validname"},headers={"Origin":"https://example.invalid"}).status_code,403)
        for bad in ("","  ","xy","@someone","étoile","a b","a"*19):
            response=self.choose(c,bad,target,page=False)
            self.assertEqual(response.status_code,400,bad)
            self.assertIn('name="pseudo"',response.text)
            self.assertIn('name="next" value="'+target+'"',response.text)
            with c.session_transaction() as state:self.assertNotIn("guest_token",state)
        r=self.choose(c,"MyChosenName",target,page=False)
        self.assertEqual(r.status_code,302);self.assertEqual(r.location,target)
        gid,proof=self.proof(c)
        with db_connection() as conn:
            row=conn.execute("SELECT pseudo,alias_chosen FROM guest_players WHERE id=?",(gid,)).fetchone()
        self.assertEqual((row["pseudo"],row["alias_chosen"]),("mychosenname",1))
        self.assertEqual(c.get(r.location).status_code,200)
        self.assertEqual(c.get("/start/pom",follow_redirects=True).status_code,200)
        self.assertEqual(self.proof(c),(gid,proof))
        # Account-only destinations cannot bounce an invited user between form and login.
        other=self.client();r=self.choose(other,"guestonlyqa","/salles")
        self.assertEqual(r.status_code,302);self.assertEqual(r.location,"/profil")

    def test_old_auto_alias_keeps_match_and_scores_then_requires_explicit_choice(self):
        c=self.client();auto="invite_"+secrets.token_hex(4)
        self.assertEqual(self.choose(c,auto).status_code,302)
        self.assertEqual(c.get("/start/pom",follow_redirects=True).status_code,200)
        gid,proof=self.proof(c)
        with db_connection() as conn:conn.execute("UPDATE guest_players SET alias_chosen=NULL WHERE id=?",(gid,))
        with c.session_transaction() as state:secret=state["current_game"]["secret"];result=state["current_game"]["result_id"]
        # The existing match may be won without losing or reassigning its result.
        self.assertEqual(c.get("/play/pom").status_code,200)
        self.assertEqual(c.post("/play/pom",data={"guess":secret}).status_code,200)
        for path in ("/start/pom","/restart/pom","/arcade/strategy/puissance4"):
            r=c.get(path);self.assertEqual(urlsplit(r.location).path,"/compte/invite")
        with db_connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=? AND result_id=?",(gid,result)).fetchone()["n"],1)
        self.assertEqual(self.proof(c),(gid,proof))
        # A player may explicitly confirm even the old generated-looking alias.
        self.assertEqual(self.choose(c,auto).status_code,302)
        self.assertEqual(c.get("/start/pom",follow_redirects=True).status_code,200)
        self.assertEqual(self.proof(c),(gid,proof))
        with db_connection() as conn:
            self.assertEqual(conn.execute("SELECT alias_chosen FROM guest_players WHERE id=?",(gid,)).fetchone()["alias_chosen"],1)
            self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?",(gid,)).fetchone()["n"],1)
        c.get("/compte");token=self.token(c)
        r=c.post("/compte/acces",data={"mode":"register","handle":auto,"password":"fictitious-choice-password","token":token})
        self.assertEqual(r.status_code,200)
        with db_connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo=? AND game='pom'",("@"+auto,)).fetchone()["n"],1)
            self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?",(gid,)).fetchone()["n"],0)

    def test_legacy_chosen_alias_and_existing_native_game_preserved(self):
        c=self.client();self.old_guest(c,"chosenhistorical")
        self.assertEqual(c.get("/start/pom",follow_redirects=True).status_code,200)
        other=self.client();auto="invite_"+secrets.token_hex(4)
        self.assertEqual(self.choose(other,auto,"/arcade/strategy/puissance4").status_code,302)
        self.assertEqual(other.get("/arcade/strategy/puissance4").status_code,200)
        api="/api/strategy/puissance4";headers={"X-Strategy-Token":self.token(other,"strategy_token")}
        created=other.post(api,json={"action":"create","mode":"local"},headers=headers).json
        gid,proof=self.proof(other)
        with db_connection() as conn:conn.execute("UPDATE guest_players SET alias_chosen=NULL WHERE id=?",(gid,))
        self.assertEqual(other.get("/arcade/strategy/puissance4").status_code,200)
        self.assertEqual(other.get(api,query_string={"code":created["code"]}).status_code,200)
        moved=other.post(api,json={"action":"move","code":created["code"],"revision":created["revision"],"move":0},headers=headers)
        self.assertEqual(moved.status_code,200)
        denied=other.post(api,json={"action":"create","mode":"local"},headers=headers)
        self.assertEqual(denied.status_code,401);self.assertIn("/compte/invite",denied.json["login_url"])
        self.assertEqual(other.get(api,query_string={"code":created["code"]}).json["revision"],moved.json["revision"])
        self.assertEqual(self.proof(other),(gid,proof))

    def test_fresh_shared_form_creates_only_one_guest(self):
        a,b=self.client(),self.client();a.get("/compte/invite");token=self.token(a)
        name=app.config["SESSION_COOKIE_NAME"];b.set_cookie(name,a.get_cookie(name).value)
        before=self.count("guest_players");barrier=Barrier(2);original=gi.ensure_guest
        def combined(*args,**kwargs):
            barrier.wait(timeout=10);return original(*args,**kwargs)
        with patch.object(gi,"ensure_guest",combined):
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=[pool.submit(c.post,"/compte/invite",data={"token":token,"pseudo":"parallel"+str(i)}) for i,c in enumerate((a,b))]
                statuses=sorted(f.result(timeout=30).status_code for f in results)
        self.assertEqual(statuses,[302,400]);self.assertEqual(self.count("guest_players"),before+1)

    def test_party_invitation_requires_alias_and_old_member_can_resume(self):
        host=self.client();host.get("/compte")
        self.assertEqual(host.post("/compte/acces",data={"token":self.token(host),"mode":"register","handle":"host"+secrets.token_hex(4),"password":"fictitious-choice-password"}).status_code,200)
        host.get("/salles")
        room=host.post("/party/create",data={"game":"solo","guest_invites":"1","party_token":self.token(host,"party_csrf")})
        code=room.location.rsplit("/",1)[1];invite="/party/invite/"+code
        c=self.client();r=c.get(invite)
        self.assertIn('name="pseudo"',r.text)
        self.assertEqual(self.choose(c,"",invite,page=False).status_code,400)
        with c.session_transaction() as state:self.assertNotIn("guest_token",state)
        auto="invite_"+secrets.token_hex(4)
        self.assertEqual(self.choose(c,auto,invite,page=False).status_code,302)
        c.get(invite);csrf=self.token(c,"party_csrf")
        self.assertEqual(c.post("/party/invite/join",data={"code":code,"party_token":csrf}).status_code,302)
        gid,_=self.proof(c)
        with db_connection() as conn:conn.execute("UPDATE guest_players SET alias_chosen=NULL WHERE id=?",(gid,))
        # Existing seat remains valid despite the legacy alias.
        page=c.get(invite);self.assertIn("Reprendre ma place",page.text)
        self.assertEqual(c.post("/party/invite/join",data={"code":code,"party_token":csrf}).status_code,302)
        self.assertEqual(c.get("/party/"+code+"/state").status_code,200)
        second=host.post("/party/create",data={"game":"solo","guest_invites":"1","party_token":self.token(host,"party_csrf")})
        code2=second.location.rsplit("/",1)[1];invite2="/party/invite/"+code2
        c.get(invite2);csrf=self.token(c,"party_csrf")
        refusal=c.post("/party/invite/join",data={"code":code2,"party_token":csrf})
        self.assertEqual(refusal.status_code,409);self.assertIn("Choisis ton pseudo",refusal.text)
        with db_connection() as conn:
            import json
            room2=json.loads(conn.execute("SELECT state FROM party_rooms WHERE code=?",(code2,)).fetchone()["state"])
            self.assertEqual(room2["players"],{})
        response=self.choose(c,auto,invite2);self.assertEqual(response.location,invite2)
        c.get(invite2);self.assertEqual(c.post("/party/invite/join",data={"code":code2,"party_token":self.token(c,"party_csrf")}).status_code,302)
