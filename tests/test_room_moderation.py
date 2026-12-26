"""Authenticated UGC moderation tests via real HTTP game entry points."""
import json
import secrets
import unittest

import test_playbed
from room_moderation import allowed_text, drawing_evidence, DRAWING_PREFIX
from party_games import begin,snapshot
from party_moderation import moderated_view

app=test_playbed.app.app
db=test_playbed.db_connection


class RoomModerationTests(unittest.TestCase):
    counter=0

    def player(self):
        type(self).counter+=1
        client=app.test_client()
        client.environ_base["REMOTE_ADDR"]="203.0.113."+str(type(self).counter)
        name="moder"+secrets.token_hex(5)
        client.get("/compte")
        with client.session_transaction() as state:
            csrf=state["social_token"]
        self.assertEqual(client.post("/compte/acces",data={"handle":name,"password":"test-room-password","mode":"register","token":csrf}).status_code,200)
        return client,"@"+name

    def csrf(self,client,path):
        self.assertEqual(client.get(path).status_code,200)
        with client.session_transaction() as state:
            return state["room_moderation_csrf"]

    def social_csrf(self,client,path="/profil"):
        self.assertEqual(client.get(path).status_code,200)
        with client.session_transaction() as state:
            return state["social_token"]

    def reports(self,owner):
        with db() as conn:
            return conn.execute("SELECT target_value,reason FROM admin_reports WHERE owner_key=? AND target_type='player'",
                                ("account:"+owner,)).fetchall()

    def action(self,client,path,action,**fields):
        view=client.get(path+"/state").json
        return client.post(path+"/state",json={"action":action,"turn":view["turn"],"match":view["match"],**fields})

    def test_party_drawing_report_block_and_room_entry(self):
        host,owner=self.player(); p1,n1=self.player();p2,n2=self.player();outsider,oname=self.player()
        path=host.post("/party/create",data={"game":"dessin"}).location
        code=path.rsplit("/",1)[1]
        for client in (p1,p2):
            self.assertEqual(client.post("/party/join",data={"code":code}).status_code,302)
            self.csrf(client,path)
        token=self.csrf(host,path)
        self.assertEqual(self.action(host,path,"next").status_code,200)
        artist,name,viewer= (p1,n1,p2) if p1.get(path+"/state").json["can_draw"] else (p2,n2,p1)
        strokes=[[[4,7],[901,444]]]
        self.assertEqual(self.action(artist,path,"draw",strokes=strokes).status_code,200)
        visible=host.get(path+"/state").json
        self.assertEqual(visible["strokes"],strokes)
        descriptor=visible["moderation_content"][0]
        self.assertEqual(descriptor["name"],name); self.assertNotIn("reason",descriptor)
        self.assertEqual(self.action(host,path,"moderate",operation="report",target=name,content_id=descriptor["id"],csrf="bad").status_code,403)
        payload=dict(operation="report",target=name,content_id=descriptor["id"],csrf=token)
        outsider.get("/party")
        self.assertEqual(outsider.post(path+"/state",json={"action":"moderate",**payload}).status_code,403)
        self.assertEqual(self.action(host,path,"moderate",**dict(payload,target=oname)).status_code,400)
        for _ in range(2):
            self.assertEqual(self.action(host,path,"moderate",**payload).status_code,200)
        report=self.reports(owner)
        self.assertEqual(len(report),1)
        self.assertEqual(report[0]["target_value"],name)
        self.assertEqual(drawing_evidence(report[0]["reason"]),["4,7 901,444"])
        self.assertNotIn(DRAWING_PREFIX,host.get("/contact").text)
        self.assertEqual(self.action(host,path,"moderate",operation="block",target=name,csrf=token).status_code,200)
        filtered=host.get(path+"/state").json
        self.assertEqual(filtered["strokes"],[])
        self.assertEqual(filtered["moderation_content"],[])
        self.assertEqual(viewer.get(path+"/state").json["strokes"],strokes)
        self.assertEqual(self.action(host,path,"moderate",**payload).status_code,400)
        self.assertIn(name,host.get("/profil").text)
        self.assertEqual(artist.post("/compte/amis",data={"handle":owner,"action":"add","token":self.social_csrf(artist)}).status_code,403)
        newpath=host.post("/party/create",data={"game":"dessin"}).location
        self.assertEqual(artist.post("/party/join",data={"code":newpath.rsplit("/",1)[1]}).status_code,409)
        # Re-enable the previous room communication through the profile.
        self.assertEqual(host.post("/compte/debloquer",data={"handle":name,"token":self.social_csrf(host)}).status_code,302)
        self.assertEqual(host.get(path+"/state").json["strokes"],strokes)
        self.assertEqual(artist.post("/party/join",data={"code":newpath.rsplit("/",1)[1]}).status_code,302)

    def test_party_text_is_filtered_and_projection_does_not_change_scores(self):
        host,_=self.player(); p1,n1=self.player();p2,n2=self.player()
        path=host.post("/party/create",data={"game":"motcommun"}).location
        code=path.rsplit("/",1)[1]
        for client in (p1,p2):
            self.assertEqual(client.post("/party/join",data={"code":code}).status_code,302)
        token=self.csrf(p1,path)
        self.assertEqual(self.action(host,path,"next").status_code,200)
        self.assertEqual(self.action(p1,path,"common",guess="https://example.test/").status_code,400)
        self.assertEqual(self.action(p1,path,"common",guess="Jardin").status_code,200)
        self.assertEqual(self.action(p2,path,"common",guess="Jardin").status_code,200)
        before=p1.get(path+"/state").json
        self.assertEqual([p["score"] for p in before["players"]],[1,1])
        self.assertEqual(self.action(p1,path,"moderate",operation="block",target=n2,csrf=token).status_code,200)
        after=p1.get(path+"/state").json
        self.assertEqual([p["score"] for p in after["players"]],[1,1])
        self.assertEqual([p["detail"] for p in after["players"] if p["name"]==n2],["Contenu masqué"])
        self.assertEqual([p["detail"] for p in host.get(path+"/state").json["players"]],["Jardin","Jardin"])

    def test_imposteur_reports_actual_message_and_hides_both_directions(self):
        a,na=self.player();b,nb=self.player();outsider,no=self.player()
        path=a.post("/imposteur/creer",data={"visibility":"private","max_players":"5","impostor_count":"1"}).location
        code=path.rsplit("/",1)[1]
        self.assertEqual(b.post("/imposteur/rejoindre",data={"code":code}).location,path)
        token=self.csrf(a,path)
        btoken=self.csrf(b,path)
        self.assertEqual(b.post(path+"/chat",data={"message":"Bonjour au groupe","safety_token":btoken}).status_code,302)
        invalid=b.post(path+"/chat",data={"message":"https://example.test","safety_token":btoken})
        self.assertIn("safety=invalid",invalid.location)
        with db() as conn:
            row=conn.execute("SELECT message_token FROM im_messages WHERE room_code=? AND name=?",(code,nb)).fetchone()
        data={"target":nb,"operation":"report","content_kind":"message","content_id":row["message_token"],"token":token}
        self.assertIn("Bonjour au groupe",a.get(path).text)
        self.assertEqual(outsider.post(path+"/moderation",data=data).status_code,403)
        self.assertEqual(a.post(path+"/moderation",data=dict(data,target=no)).status_code,400)
        self.assertEqual(a.post(path+"/moderation",data=dict(data,content_id="fabricated")).status_code,400)
        self.assertEqual(a.post(path+"/moderation",data=dict(data,token="bad")).status_code,403)
        self.assertEqual(a.post(path+"/moderation",data=data).status_code,302)
        self.assertEqual(len(self.reports(na)),1)
        self.assertIn("Bonjour au groupe",self.reports(na)[0]["reason"])
        self.assertEqual(a.post(path+"/moderation",data={"target":nb,"operation":"block","token":token}).status_code,302)
        self.assertNotIn("Bonjour au groupe",a.get(path).text)
        self.assertEqual(a.post(path+"/chat",data={"message":"Réponse masquée pour B","safety_token":token}).status_code,302)
        self.assertNotIn("Réponse masquée pour B",b.get(path).text)
        self.assertEqual(a.get(path).headers["Cache-Control"],"private, no-store")
        self.assertEqual(outsider.get(path).status_code,302)

    def test_action_verite_written_answer_safety_and_next_turn(self):
        a,na=self.player();b,nb=self.player();other,no=self.player()
        path=a.post("/action-verite/classe/creer",data={"age":20}).location
        code=path.rsplit("/",1)[1]
        result=b.post("/action-verite/classe/rejoindre",data={"age":20,"code":code})
        self.assertEqual(result.location,path)
        token=self.csrf(b,path)
        atoken=self.csrf(a,path)
        self.assertEqual(a.post(path+"/demarrer",data={"game":"av"}).status_code,302)
        self.assertEqual(a.post(path+"/choisir",data={"kind":"verite"}).status_code,302)
        invalid=a.post(path+"/repondre",data={"mode":"answer","answer_text":"test@example.test","safety_token":atoken})
        self.assertIn("safety=invalid",invalid.location)
        self.assertEqual(a.post(path+"/repondre",data={"mode":"answer","answer_text":"Une réponse de test","safety_token":atoken}).status_code,302)
        self.assertIn("Une réponse de test",b.get(path).text)
        # Recovery redirects must not give an outsider the ability to erase
        # a response or invalidate its evidence.
        for endpoint in ("choisir","suivant","fermer"):
            self.assertEqual(other.post(path+"/"+endpoint,data={"kind":"verite"}).status_code,302)
            self.assertIn("Une réponse de test",b.get(path).text,endpoint)
        self.assertEqual(a.post(path+"/choisir",data={"kind":"action"}).status_code,409)
        self.assertIn("Une réponse de test",b.get(path).text)
        with db() as conn:
            timestamp=conn.execute("SELECT created_at FROM av_answers WHERE room_code=?",(code,)).fetchone()["created_at"]
        data={"target":na,"operation":"report","content_id":timestamp,"token":token}
        self.assertEqual(other.post(path+"/moderation",data=data).status_code,403)
        self.assertEqual(b.post(path+"/moderation",data=dict(data,content_id="forged")).status_code,400)
        self.assertEqual(b.post(path+"/moderation",data=data).status_code,302)
        self.assertIn("Une réponse de test",self.reports(nb)[0]["reason"])
        self.assertEqual(b.post(path+"/moderation",data={"target":na,"operation":"block","token":token}).status_code,302)
        masked=b.get(path)
        self.assertNotIn("Une réponse de test",masked.text)
        self.assertIn("Contenu masqué",masked.text)
        self.assertIn("Une réponse de test",a.get(path).text)
        self.assertEqual(a.post(path+"/suivant").status_code,302)
        self.assertNotIn("Une réponse de test",b.get(path).text)
        self.assertEqual(b.get(path).headers["Cache-Control"],"private, no-store")

    def test_all_party_ugc_projections_are_viewer_specific(self):
        host,me=self.player(); p1,n1=self.player(); p2,n2=self.player();p3,n3=self.player()
        names=[n1,n2,n3]
        with db() as conn:
            for name in names:
                conn.execute("INSERT INTO player_blocks(blocker,blocked,created_at) VALUES (?,?,?)",(me,name,1))
        secret="TexteFixtureInédit"
        def game(slug):
            room=dict(game=slug,match=1,turn=1,votes={},deadline=0,host_name=me,
                      players={str(i):dict(name=n,score=0) for i,n in enumerate(names)})
            begin(room,100)
            return room
        for slug in ("petitbac","mimes","motinterdit","verites","qui","motcommun"):
            room=game(slug)
            group=room.get("group",{})
            extra=room.get("extra_party",{})
            if slug=="petitbac":
                group["answers"]={key:[secret,"Jardin","Maison"] for key in room["players"]}
            elif slug in ("mimes","motinterdit"):
                group["guesses"]=[dict(key=next(iter(room["players"])),text=secret)]
            elif slug=="verites":
                extra["statements"]=[secret,"Deux","Trois"];extra["lie"]=1
            elif slug=="qui":
                extra["questions"]=[dict(text=secret,answer="Oui")];extra["guesses"]=[secret]
            else:
                extra["entries"]={key:secret for key in room["players"]}
            raw=snapshot(room,1000,"host")
            self.assertIn(secret,json.dumps(raw,ensure_ascii=False),slug)
            before=json.dumps(room,sort_keys=True,ensure_ascii=False)
            with db() as conn:
                redacted,items=moderated_view(conn,room,raw,"host",me)
            self.assertNotIn(secret,json.dumps(redacted,ensure_ascii=False),slug)
            self.assertFalse(items,slug)
            self.assertEqual([p["score"] for p in raw["players"]],[p["score"] for p in redacted["players"]],slug)
            self.assertEqual(before,json.dumps(room,sort_keys=True,ensure_ascii=False),slug)

        # The telephone chain also exposes the immediately preceding player's
        # contribution during the live game; it must not bypass block masking.
        room=game("telephone");d=room["extra_party"];key="0";viewer=names[0]
        other_key=d["ordered"][(d["ordered"].index(key)-1)%len(names)]
        other=room["players"][other_key]["name"]
        with db() as conn:
            conn.execute("INSERT INTO player_blocks(blocker,blocked,created_at) VALUES (?,?,?)",(viewer,other,1))
        d["stage"]=1;d["history"]=[{other_key:[[[2,3],[999,888]]]}]
        raw=snapshot(room,101,key)
        self.assertEqual(raw["strokes"],[[[2,3],[999,888]]])
        with db() as conn:
            view,_=moderated_view(conn,room,raw,key,viewer)
        self.assertEqual(view["strokes"],[])
        d["stage"]=2;d["history"].append({other_key:secret})
        raw=snapshot(room,101,key)
        self.assertIn(secret,raw["secret"])
        with db() as conn:
            view,_=moderated_view(conn,room,raw,key,viewer)
        self.assertNotIn(secret,json.dumps(view,ensure_ascii=False))

    def test_profile_block_and_report_only_real_target(self):
        a,na=self.player(); b,nb=self.player()
        profile="/joueur/"+nb
        response=a.get(profile)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.headers["Cache-Control"],"private, no-store")
        with a.session_transaction() as state:
            csrf=state["social_token"]; report_token=state["public_report_csrf"]
        self.assertEqual(a.post("/compte/bloquer",data={"handle":nb,"operation":"block","token":"bad"}).status_code,403)
        self.assertEqual(a.post("/compte/bloquer",data={"handle":nb,"operation":"block","token":csrf}).status_code,303)
        self.assertIn("Débloquer",a.get(profile).text)
        self.assertEqual(b.post("/compte/amis",data={"handle":na,"action":"add","token":self.social_csrf(b)}).status_code,403)
        report={"target_type":"player","reason":"Comportement problématique de test","csrf_token":report_token}
        self.assertEqual(a.post("/signaler",data=dict(report,target_value="@no-such-player")).status_code,404)
        self.assertEqual(a.post("/signaler",data=dict(report,target_value=nb)).status_code,302)
        self.assertEqual(len(self.reports(na)),1)
        self.assertEqual(a.post("/compte/bloquer",data={"handle":nb,"operation":"unblock","token":csrf}).status_code,303)
        self.assertEqual(b.post("/compte/amis",data={"handle":na,"action":"add","token":self.social_csrf(b)}).status_code,302)

    def test_minimal_filter_and_drawings(self):
        for raw in ("https://example.test","test@example.test","+33 1 23 45 67 89","va te tuer","abc\u202e"):
            self.assertIsNone(allowed_text(raw))
        self.assertEqual(allowed_text("Un  éléphant"),"Un éléphant")
        self.assertIsNone(drawing_evidence(DRAWING_PREFIX+"[[[0,0],[true,1]]]"))
