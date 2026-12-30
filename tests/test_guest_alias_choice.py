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
        self.assertEqual(c.get("/salles").location,"/compte/invite?next=/salles")
        with c.session_transaction() as state:
            self.assertNotIn("guest_token",state);self.assertNotIn("current_game",state)
        self.assertEqual({t:self.count(t) for t in before},before)

    def test_fresh_guest_from_home_goes_to_catalogue_and_profile_edit_stays_local(self):
        c=self.client()
        home=c.get("/")
        self.assertIn('href="/compte/invite">Choisir mon pseudo',home.text)
        self.assertEqual(c.get("/compte/invite").status_code,200)
        alias="homeguest"+secrets.token_hex(4)
        picked=c.post("/compte/invite",data={"token":self.token(c),"pseudo":alias})
        self.assertEqual((picked.status_code,picked.location),(302,"/jeux"))
        self.assertEqual(c.get(picked.location).status_code,200)
        proof=self.proof(c)
        with c.session_transaction() as state:self.assertNotIn("handle",state)
        profile=c.get("/profil")
        self.assertEqual(profile.status_code,200)
        self.assertIn(alias,profile.text)
        renamed=c.post("/compte/invite",data={"token":self.token(c),"pseudo":"new"+secrets.token_hex(4),"next":"/profil"})
        self.assertEqual((renamed.status_code,renamed.location),(302,"/profil"))
        self.assertEqual(self.proof(c),proof)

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
        self.assertEqual(r.status_code,302);self.assertEqual(r.location,"/salles")
        restricted=self.client();r=self.choose(restricted,"guestrestrictedqa","/affronter")
        self.assertEqual(r.status_code,302);self.assertEqual(r.location,"/profil")

    def test_blocked_name_and_safe_account_return(self):
        from html.parser import HTMLParser
        class Link(HTMLParser):
            href=None
            def handle_starttag(self,tag,attrs):
                values=dict(attrs)
                if tag=='a' and values.get('id')=='guest-account-link':self.href=values['href']
        def account_link(response):
            parser=Link();parser.feed(response.text)
            self.assertIsNotNone(parser.href);return parser.href
        owner=self.client();owner.get('/compte')
        alias='linkedqa'+secrets.token_hex(3);blocked='blockedqa'+secrets.token_hex(3)
        password='fictitious-existing-password'
        self.assertEqual(owner.post('/compte/acces',data={'token':self.token(owner),'mode':'register','handle':alias,'password':password}).status_code,200)
        with db_connection() as conn:conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)',(blocked,'fixture','2026-01-01'))
        try:
            visitor=self.client();target='/arcade/strategy/puissance4?mode=solo'
            before={t:self.count(t) for t in ('guest_players','guest_scores','scores')}
            page=visitor.get('/compte/invite',query_string={'next':target})
            first=urlsplit(account_link(page));self.assertEqual((first.path,first.fragment),('/compte','connexion'))
            self.assertEqual(parse_qs(first.query),{'next':[target]})
            alerts=[]
            for name in (blocked.upper(),):
                refusal=self.choose(visitor,name,target,page=False);self.assertEqual(refusal.status_code,400)
                self.assertIn('no-store',refusal.headers['Cache-Control'])
                alert=refusal.text.split('<p role="alert">',1)[1].split('</p>',1)[0];alerts.append(alert)
                link=urlsplit(account_link(refusal));self.assertEqual((link.path,link.fragment),('/compte','connexion'))
                self.assertEqual(parse_qs(link.query),{'next':[target],'pseudo':[name.lower()]})
                with visitor.session_transaction() as state:
                    self.assertNotIn('guest_token',state);self.assertNotIn('handle',state)
            self.assertIn('pas disponible en mode invité',alerts[0])
            self.assertEqual({t:self.count(t) for t in before},before)
            # Invalid syntax must not become a login hint, and foreign return is discarded.
            invalid=self.choose(visitor,'x'*19,'https://example.invalid/',page=False)
            self.assertEqual(invalid.status_code,400);self.assertEqual(parse_qs(urlsplit(account_link(invalid)).query),{})
            same=self.client(); self.assertEqual(self.choose(same,alias,target).status_code,302)
            self.assertEqual(same.get(target).status_code,200)
            self.assertIn(alias+" (invité)",same.get("/profil").text)
            with same.session_transaction() as state:self.assertNotIn("handle",state)
            before["guest_players"]+=1
            login=visitor.get("/compte",query_string={"pseudo":alias,"next":target});self.assertEqual(login.status_code,200)
            self.assertIn('id="connexion"',login.text);self.assertIn(f'name="handle" value="{alias}"',login.text)
            self.assertIn('Mot de passe oublié ?',login.text);self.assertNotIn('name="code"',login.text)
            recovery=visitor.get('/compte',query_string={'oubli':1,'pseudo':alias,'next':target})
            self.assertEqual(recovery.status_code,200);self.assertIn('id="oubli"',recovery.text)
            self.assertIn('name="code"',recovery.text);self.assertNotIn('id="connexion"',recovery.text)
            self.assertIn(f'name="handle" value="{alias}"',recovery.text)
            self.assertIn('name="next" value="'+target+'"',recovery.text)
            self.assertIn('name="next" value="'+target+'"',login.text)
            attempt={'token':self.token(visitor),'mode':'login','handle':alias,'password':'wrong-password','next':target}
            incorrect=visitor.post('/compte/acces',data=attempt);self.assertEqual(incorrect.status_code,400)
            with visitor.session_transaction() as state:self.assertNotIn('handle',state)
            correct=visitor.post('/compte/acces',data={**attempt,'password':password});self.assertEqual(correct.status_code,302);self.assertEqual(correct.location,target)
            with visitor.session_transaction() as state:self.assertEqual(state.get('handle'),'@'+alias)
            self.assertEqual({t:self.count(t) for t in before},before)
            # The verified guest alias still takes precedence over external query hints.
            guest=self.client();chosen='newqa'+secrets.token_hex(3)
            self.assertEqual(self.choose(guest,chosen,target).status_code,302)
            own=guest.get('/compte',query_string={'pseudo':alias,'next':target})
            self.assertIn(f'name="handle" value="{chosen}"',own.text)
            self.assertNotIn(f'name="handle" value="{alias}"',own.text)
            self.assertIn('guest_login_confirm',own.text)
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',(blocked,))

    def test_guest_suggestion_is_voluntary_bounded_and_revalidated(self):
        from html.parser import HTMLParser
        class Suggestion(HTMLParser):
            active=False
            form=None
            def handle_starttag(self,tag,attrs):
                values=dict(attrs)
                if tag=='form':
                    self.active=values.get('id')=='guest-suggested-form'
                    if self.active:
                        self.form={};self.action=values.get('action');self.method=values.get('method')
                elif self.active and tag=='input':self.form[values['name']]=values.get('value','')
            def handle_endtag(self,tag):
                if tag=='form':self.active=False
        def suggestion(response,name=None,target=None,restart=False):
            parser=Suggestion();parser.feed(response.text)
            if name is None:self.assertIsNone(parser.form);return
            self.assertEqual((parser.action,parser.method),('/compte/invite','post'))
            self.assertEqual(parser.form['pseudo'],name);self.assertEqual(parser.form['next'],target)
            self.assertEqual(parser.form.get('restart_guest'),'1' if restart else None)
            self.assertIn('Jouer avec '+name,response.text)
            return parser.form
        owner=self.client();owner.get('/compte')
        self.assertEqual(owner.post('/compte/acces',data={'token':self.token(owner),'mode':'register','handle':'joueur_1111','password':'fictitious-suggest-password'}).status_code,200)
        blocks=['joueur_2222','joueur_3333','blockedmanualqa']
        with db_connection() as conn:
            for block in (blocks[0],blocks[2]):conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)',(block,'fixture','2026-01-01'))
        try:
            visitor=self.client();target='/arcade/strategy/puissance4?mode=solo'
            suggestion(visitor.get('/compte/invite',query_string={'next':target}))
            with visitor.session_transaction() as state:sid=state.sid
            before={t:self.count(t) for t in ('guest_players','guest_scores','scores','player_accounts')}
            # Both blocked names return the same generic message/status.
            # Generated alternatives skip existing accounts and blocked names.
            messages=[]
            for name,sequence in [('blockedmanualqa',[1111,2222,3333]),('joueur_2222',[2222,1111,3333])]:
                with patch.object(gi.secrets,'randbelow',side_effect=sequence) as random:
                    r=self.choose(visitor,name,target,page=False)
                self.assertEqual(r.status_code,400);self.assertEqual(random.call_count,3)
                f=suggestion(r,'joueur_3333',target);self.assertEqual(f['token'],self.token(visitor))
                messages.append(r.text.split('<p role="alert">',1)[1].split('</p>',1)[0])
                with visitor.session_transaction() as state:
                    self.assertEqual(state.sid,sid);self.assertNotIn('guest_token',state);self.assertNotIn('handle',state)
                self.assertEqual({t:self.count(t) for t in before},before)
            self.assertEqual(messages[0],messages[1])
            self.assertEqual(visitor.post('/compte/invite',data={**f,'token':'bad'}).status_code,403)
            # A suggestion is never reserved: if blocked between display and click,
            # the ordinary creation path rejects it and offers a new checked name.
            with db_connection() as conn:conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)',(blocks[1],'fixture','2026-01-01'))
            with patch.object(gi.secrets,'randbelow',side_effect=[3333,4444]):
                raced=visitor.post('/compte/invite',data=f)
            self.assertEqual(raced.status_code,400);next_form=suggestion(raced,'joueur_4444',target)
            self.assertEqual({t:self.count(t) for t in before},before)
            with patch.object(gi.secrets,'randbelow',return_value=2222) as random:
                exhausted=self.choose(visitor,'blockedmanualqa',target,page=False)
            self.assertEqual(exhausted.status_code,400);self.assertEqual(random.call_count,gi.SUGGESTION_ATTEMPTS);suggestion(exhausted)
            with patch.object(gi,'suggest_alias',side_effect=RuntimeError('synthetic unavailable')):
                failed=self.choose(visitor,'blockedmanualqa',target,page=False)
            self.assertEqual(failed.status_code,400);suggestion(failed)
            with patch.object(gi,'suggest_alias',side_effect=AssertionError('no suggestion on invalid syntax')):
                invalid=self.choose(visitor,'@bad',target,page=False);self.assertEqual(invalid.status_code,400);suggestion(invalid)
            self.assertEqual({t:self.count(t) for t in before},before)
            selected=visitor.post('/compte/invite',data=next_form)
            self.assertEqual(selected.status_code,302);self.assertEqual(selected.location,target)
            gid,_=self.proof(visitor)
            with db_connection() as conn:
                self.assertEqual(conn.execute('SELECT pseudo FROM guest_players WHERE id=?',(gid,)).fetchone()['pseudo'],'joueur_4444')
            self.assertEqual(visitor.get(target).status_code,200)
            self.assertEqual(self.count('guest_players'),before['guest_players']+1)
            for table in ('guest_scores','scores','player_accounts'):self.assertEqual(self.count(table),before[table])
            # An active blocked proof is never replaced by a suggested identity.
            with db_connection() as conn:conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)',('joueur_4444','fixture','2026-01-01'))
            blocks.append('joueur_4444')
            with patch.object(gi,'suggest_alias',side_effect=AssertionError('blocked proof cannot be replaced')):
                r=visitor.post('/compte/invite',data={'token':self.token(visitor),'pseudo':'joueur_1111','next':target,'restart_guest':'1'})
            self.assertEqual(r.status_code,409);suggestion(r);self.assertEqual(self.proof(visitor)[0],gid)
        finally:
            with db_connection() as conn:
                for name in blocks:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',(name,))

    def test_existing_guest_suggestion_renames_only_same_proof(self):
        c=self.client();target='/start/pom';alias='invite_'+secrets.token_hex(4)
        self.assertEqual(self.choose(c,alias,target).status_code,302)
        gid,proof=self.proof(c);self.assertEqual(c.get(target,follow_redirects=True).status_code,200)
        with c.session_transaction() as state:secret=state['current_game']['secret']
        self.assertEqual(c.post('/play/pom',data={'guess':secret}).status_code,200)
        with db_connection() as conn:
            conn.execute('UPDATE guest_players SET alias_chosen=NULL WHERE id=?',(gid,))
            conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)',('typedblockqa','fixture','2026-01-01'))
        try:
            with patch.object(gi.secrets,'randbelow',return_value=8181):r=self.choose(c,'typedblockqa',target)
            self.assertEqual(r.status_code,400);self.assertIn('Jouer avec joueur_8181',r.text)
            self.assertEqual(self.proof(c),(gid,proof))
            self.assertEqual(self.choose(c,'joueur_8181',target,page=False).status_code,302)
            self.assertEqual(self.proof(c),(gid,proof))
            with db_connection() as conn:
                self.assertEqual(conn.execute('SELECT pseudo FROM guest_players WHERE id=?',(gid,)).fetchone()['pseudo'],'joueur_8181')
                self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?',(gid,)).fetchone()['n'],1)
                self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM scores WHERE pseudo=?',('@joueur_8181',)).fetchone()['n'],0)
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',('typedblockqa',))

    def test_expired_guest_suggestion_keeps_restart_and_old_scores(self):
        c=self.client();target='/start/pom'
        self.assertEqual(self.choose(c,'stalesuggestqa',target).status_code,302)
        gid,_=self.proof(c);self.assertEqual(c.get(target,follow_redirects=True).status_code,200)
        with c.session_transaction() as state:secret=state['current_game']['secret']
        self.assertEqual(c.post('/play/pom',data={'guess':secret}).status_code,200)
        with db_connection() as conn:
            conn.execute('UPDATE guest_players SET expires_at=? WHERE id=?',(gi._now()-1,gid))
            conn.execute('INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)',('unavailableqa','fixture','2026-01-01'))
        try:
            c.get('/compte/invite',query_string={'next':target})
            token=self.token(c);data={'token':token,'next':target,'pseudo':'unavailableqa','restart_guest':'1'}
            with patch.object(gi.secrets,'randbelow',return_value=9191):r=c.post('/compte/invite',data=data)
            self.assertEqual(r.status_code,409);self.assertIn('id="guest-suggested-form"',r.text)
            form=r.text.split('id="guest-suggested-form"',1)[1].split('</form>',1)[0]
            self.assertIn('name="restart_guest" value="1"',form);self.assertIn('name="pseudo" value="joueur_9191"',form)
            self.assertEqual(self.proof(c)[0],gid)
            with db_connection() as conn:self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?',(gid,)).fetchone()['n'],1)
            selected=c.post('/compte/invite',data={**data,'pseudo':'joueur_9191'})
            self.assertEqual(selected.status_code,302);self.assertEqual(selected.location,target)
            new_gid,_=self.proof(c);self.assertNotEqual(new_gid,gid)
            with db_connection() as conn:
                self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?',(gid,)).fetchone()['n'],1)
                self.assertEqual(conn.execute('SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?',(new_gid,)).fetchone()['n'],0)
        finally:
            with db_connection() as conn:conn.execute('DELETE FROM admin_blocked_pseudos WHERE pseudo=?',('unavailableqa',))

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
