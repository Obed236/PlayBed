"""Erasure via the real account form, using only the isolated test database."""
import hashlib
import json
import secrets
from datetime import datetime, timezone
import unittest
from threading import Thread
from flask import g, session
from werkzeug.exceptions import Forbidden
from unittest.mock import patch

import test_playbed
from legacy_score_transfer import apply_score_transfer

application = test_playbed.app.app
db = test_playbed.db_connection


class AccountDeletionTests(unittest.TestCase):
    clients = 0

    def browser(self):
        client = application.test_client()
        type(self).clients += 1
        client.environ_base["REMOTE_ADDR"] = f"198.51.100.{180 + type(self).clients}"
        return client

    def auth(self, client, name, mode="register"):
        client.get("/compte")
        with client.session_transaction() as state:
            token = state["social_token"]
        return client.post("/compte/acces", data={"token":token, "mode":mode, "handle":name, "password":"test-erasure-password"})

    def token(self, client, key, path):
        client.get(path)
        with client.session_transaction() as state:
            return state[key]

    def count(self, conn, table, column, value):
        return conn.execute(f"SELECT COUNT(*) AS n FROM {table} WHERE {column}=?", (value,)).fetchone()["n"]

    def test_password_confirmed_erasure_preserves_other_players(self):
        owner, second, peer, native, outsider = [self.browser() for _ in range(5)]
        handle, friend = "@erasureuser", "@erasurefriend"
        registration = self.auth(owner,handle)
        self.assertEqual(registration.status_code,200)
        recovery = registration.text.split('id="recovery-code">')[1].split("<")[0]
        self.assertEqual(self.auth(second,handle,"login").status_code,302)
        self.assertEqual(self.auth(peer,friend).status_code,200)
        owner.get("/affronter")
        peer.get("/affronter")

        # A real in-progress challenge. The survivor should recover exactly its
        # own stake, and a finished peer history must not expose the erased ID.
        invite = owner.post("/affronter",data={"game":"pom","stake":100}).location
        self.assertEqual(peer.post(invite+"/accepter").status_code,302)
        match_id=invite.rsplit("/",1)[1]
        ludo_token=self.token(owner,"ludo_token","/ludo")
        room=owner.post("/ludo/create",data={"token":ludo_token,"mode":"online","capacity":2}).location
        peer_ludo=self.token(peer,"ludo_token","/ludo")
        self.assertEqual(peer.post("/ludo/join",data={"token":peer_ludo,"code":room.rsplit("/",1)[1]}).status_code,302)
        unrelated=peer.post("/ludo/create",data={"token":peer_ludo,"mode":"solo","capacity":2}).location
        party=owner.post("/party/create",data={"game":"solo"}).location
        av=owner.post("/action-verite/classe/creer",data={"age":20}).location
        im=owner.post("/imposteur/creer",data={"visibility":"private","max_players":4,"impostor_count":1}).location

        verifier=secrets.token_hex(32)
        challenge=hashlib.sha256(verifier.encode("ascii")).hexdigest()
        self.assertEqual(native.post("/api/mobile/pair/start",json={"challenge":challenge}).status_code,201)
        token=self.token(second,"mobile_pair_csrf","/mobile/liaison?c="+challenge)
        self.assertEqual(second.post("/mobile/liaison",data={"token":token,"challenge":challenge}).status_code,200)

        now=datetime.now(timezone.utc).isoformat()
        with db() as conn:
            wallets={row["handle"]:row["player_token"] for row in conn.execute(
                "SELECT handle,player_token FROM account_wallets WHERE handle IN (?,?)",(handle,friend)).fetchall()}
            peer_balance=conn.execute("SELECT balance FROM versus_wallets WHERE player_token=?",(wallets[friend],)).fetchone()["balance"]
            self.assertEqual(peer_balance,900)
            conn.execute("""INSERT INTO versus_matches(id,game,creator_token,creator_name,opponent_token,
                opponent_name,stake,status,creator_score,opponent_score,winner_name,created_at,updated_at,finished_at)
                VALUES ('erasurefinished','pom',?,?,?,?,100,'finished',80,70,?,?,?,?)""",
                (wallets[handle],handle,wallets[friend],friend,handle,now,now,now))
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",(handle,"pom",150,now))
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at,guest_owner) VALUES (?,?,?,?,?)",
                         ("ErasureUser","pom",55,now,"historical-proof"))
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",("erasureuser","pom",999,now))
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",(friend,"pom",120,now))
            conn.execute("INSERT INTO friendships(first_handle,second_handle,sender,accepted) VALUES (?,?,?,1)",(friend,handle,friend))
            for blocker,blocked in ((handle,friend),(friend,handle)):
                conn.execute("INSERT INTO player_blocks(blocker,blocked,created_at) VALUES (?,?,1)",(blocker,blocked))
            conn.execute("INSERT INTO party_invites(recipient,sender,code) VALUES (?,?,?)",(friend,handle,party.rsplit("/",1)[1]))
            conn.execute("INSERT INTO mobile_pairings(challenge,expires_at,handle,auth_version) VALUES (?,?,?,?)",
                         ("e"*64,9999999999,handle,1))
            for report_id,reporter,target_type,target_value,reason,owner_key in (
                ("erase-own-report",handle,"content","Question","private-own-message", "account:"+handle),
                ("erase-pending",handle,"account-deletion","Données personnelles - suppression de compte","old-request", "account:"+handle),
                ("erase-peer-report",friend,"player",handle,"private-other-report-about-"+handle,"account:"+friend),
            ):
                conn.execute("""INSERT INTO admin_reports(id,reporter_pseudo,target_type,target_value,reason,status,created_at,owner_key)
                    VALUES (?,?,?,?,?,'open',?,?)""",(report_id,reporter,target_type,target_value,reason,now,owner_key))
                conn.execute("INSERT INTO admin_report_decisions(report_id,admin_message,updated_at) VALUES (?,?,?)",(report_id,"private-reply",now))
            conn.execute("INSERT INTO admin_player_notes(pseudo,note,updated_at) VALUES (?,?,?)",(handle,"private-note",now))
            # Blocking a player after verification does not create the right
            # to delete another identity with the same bare spelling.
            conn.execute("INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)",("erasureuser","legacy-other",now))
            conn.execute("""INSERT INTO admin_accounts(id,username,email,password_hash,permissions_json,created_at,updated_at)
                VALUES ('erase-admin','erasureadmin','test:erase-admin','fixture','[]',?,?)""",(now,now))
            conn.execute("INSERT INTO admin_player_links(admin_key,player_pseudo,updated_at) VALUES (?,?,?)",("account:erase-admin",handle,now))
            conn.execute("INSERT INTO admin_logs(id,actor,action,details,created_at) VALUES (?,?,?,?,?)",
                         ("erase-audit","erasureadmin","player_link",f"Compte {handle}; tiers @erasureuser2",now))
            conn.execute("INSERT INTO ludo_chat(code,state,expires_at) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                         (room.rsplit("/",1)[1],json.dumps({"messages":[{"name":handle,"message":"private"}]}),9999999999))
        # Historical explicit transfer is consumed by this authenticated
        # account only; the similarly spelled unclaimed score must survive.
        # Temporarily omit the unrelated moderation block so the operator
        # transfer can succeed, then restore it before erasure.
        with db() as conn:
            conn.execute("DELETE FROM admin_blocked_pseudos WHERE pseudo='erasureuser'")
        command=json.dumps({"id":"erasure-transfer-test","source":"ErasureUser","target":handle,"count":1,"points":55})
        self.assertEqual(apply_score_transfer(db,command=command),"applied")
        with db() as conn:
            conn.execute("INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)",("erasureuser","legacy-other",now))
            # The account-specific admin block would normally stop play;
            # verify it is purged by erasure without forbidding the right.
            conn.execute("INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)",(handle,"account-block",now))
        # Right-to-delete is still available to the authenticated holder even
        # if a moderator has blocked game access.
        page=owner.get("/compte/supprimer")
        self.assertEqual(page.status_code,200)
        self.assertIn("ancienne demande",page.text)
        with owner.session_transaction() as state:
            csrf=state["social_token"]
            old_sid=state.sid
        with second.session_transaction() as state:
            second_sid=state.sid
        self.assertEqual(owner.post("/compte/supprimer",data={"token":"bad","password":"test-erasure-password","confirm_delete":"yes"}).status_code,403)
        self.assertEqual(owner.post("/compte/supprimer",data={"token":csrf,"password":"bad-password","confirm_delete":"yes"}).status_code,400)
        self.assertEqual(owner.post("/compte/supprimer",data={"token":csrf,"password":"test-erasure-password"}).status_code,400)
        result=owner.post("/compte/supprimer",data={"token":csrf,"password":"test-erasure-password","confirm_delete":"yes","handle":friend})
        self.assertEqual(result.status_code,303)
        self.assertEqual(result.location,"/compte/supprime")
        self.assertIn("Ton compte a été supprimé",owner.get(result.location).text)
        with db() as conn:
            for table,column,value in (
                ("player_accounts","handle",handle),("scores","pseudo",handle),
                ("legacy_score_transfers","target_handle",handle),
                ("friendships","second_handle",handle),("player_blocks","blocker",handle),
                ("player_blocks","blocked",handle),("party_invites","sender",handle),
                ("mobile_pairings","handle",handle),("admin_player_notes","pseudo",handle),
                ("admin_player_links","player_pseudo",handle),("admin_blocked_pseudos","pseudo",handle),
                ("web_sessions","sid",old_sid),("web_sessions","sid",second_sid),
                ("ludo_rooms","code",room.rsplit("/",1)[1]),("ludo_chat","code",room.rsplit("/",1)[1]),
                ("party_rooms","code",party.rsplit("/",1)[1]),("av_rooms","code",av.rsplit("/",1)[1]),
                ("im_rooms","code",im.rsplit("/",1)[1]),("admin_reports","id","erase-own-report"),
                ("admin_report_decisions","report_id","erase-own-report"),
                ("account_wallets","handle",handle),("versus_wallets","pseudo",handle),
            ):
                self.assertEqual(self.count(conn,table,column,value),0,(table,column))
            self.assertEqual(self.count(conn,"player_accounts","handle",friend),1)
            self.assertEqual(self.count(conn,"admin_accounts","id","erase-admin"),1)
            self.assertEqual(self.count(conn,"admin_blocked_pseudos","pseudo","erasureuser"),1)
            self.assertEqual(self.count(conn,"scores","pseudo","erasureuser"),1)
            self.assertEqual(self.count(conn,"scores","pseudo",friend),1)
            self.assertEqual(self.count(conn,"ludo_rooms","code",unrelated.rsplit("/",1)[1]),1)
            self.assertEqual(conn.execute("SELECT balance FROM versus_wallets WHERE player_token=?",(wallets[friend],)).fetchone()["balance"],1000)
            for mid in (match_id,"erasurefinished"):
                row=conn.execute("SELECT * FROM versus_matches WHERE id=?",(mid,)).fetchone()
                self.assertEqual(row["creator_name"],"Compte supprimé")
                self.assertNotEqual(row["creator_token"],wallets[handle])
                self.assertEqual(row["opponent_name"],friend)
                self.assertEqual(row["status"],"cancelled" if mid==match_id else "finished")
            report=conn.execute("SELECT * FROM admin_reports WHERE id='erase-pending'").fetchone()
            self.assertEqual(report["status"],"resolved")
            self.assertIsNone(report["owner_key"])
            report=conn.execute("SELECT * FROM admin_reports WHERE id='erase-peer-report'").fetchone()
            self.assertEqual(report["reporter_pseudo"],friend)
            self.assertEqual(report["target_value"],"Compte supprimé")
            audit=conn.execute("SELECT details FROM admin_logs WHERE id='erase-audit'").fetchone()["details"]
            self.assertNotIn(handle+";",audit)
            self.assertIn("@erasureuser2",audit)
            totals=conn.execute("SELECT * FROM deleted_game_totals WHERE game='pom'").fetchone()
            self.assertGreaterEqual(totals["total_points"],205)
        self.assertEqual(second.get("/profil").status_code,302)
        self.assertEqual(native.post("/api/mobile/pair/redeem",json={"verifier":verifier}).status_code,410)
        self.assertEqual(peer.get("/profil").status_code,200)
        self.assertEqual(peer.get("/joueur/"+handle).status_code,404)
        self.assertEqual(self.auth(outsider,handle).status_code,400)
        from account_deletion import retired_handle
        with db() as conn, patch.dict(application.config, SECRET_KEY="rotated-test-signing-key"):
            self.assertTrue(retired_handle(conn,handle))
        self.assertEqual(apply_score_transfer(db,command=command),"rejected")
        self.assertIn(self.auth(outsider,handle,"login").status_code,{400,403})
        token=self.token(outsider,"social_token","/compte")
        self.assertEqual(outsider.post("/compte/recuperer",data={"token":token,"handle":handle,"code":recovery,"password":"new-password-123","confirm":"new-password-123"}).status_code,400)

    def test_blocked_holder_can_reauthenticate_only_to_erase(self):
        owner,relogin=self.browser(),self.browser()
        name="@blockederasure"
        self.assertEqual(self.auth(owner,name).status_code,200)
        with db() as conn:
            conn.execute("INSERT INTO admin_blocked_pseudos(pseudo,reason,created_at) VALUES (?,?,?)",
                         (name,"test block",datetime.now(timezone.utc).isoformat()))
        self.assertEqual(self.auth(relogin,name,"login").location,"/compte/supprimer")
        self.assertEqual(relogin.get("/start/pom").status_code,302)
        self.assertEqual(self.auth(relogin,name,"login").location,"/compte/supprimer")
        token=self.token(relogin,"social_token","/compte/supprimer")
        self.assertEqual(relogin.post("/compte/supprimer",data={"token":token,"password":"test-erasure-password","confirm_delete":"yes"}).status_code,303)
        with db() as conn:
            self.assertEqual(self.count(conn,"player_accounts","handle",name),0)

    def test_stale_authenticated_transaction_cannot_restore_account_data(self):
        client=self.browser()
        name="@staleerase"
        self.assertEqual(self.auth(client,name).status_code,200)
        with client.session_transaction() as state:
            version=state["auth_version"]
        with application.test_request_context("/start/pom"):
            session.update(handle=name,auth_version=version)
            g.playbed_player_auth=(name,version)
            # Simulate another worker's removal before this in-flight write.
            def remove_test_account():
                with db() as conn:
                    conn.execute("DELETE FROM player_accounts WHERE handle=?", (name,))
            worker=Thread(target=remove_test_account)
            worker.start();worker.join()
            with self.assertRaises(Forbidden):
                with db() as conn:
                    conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",
                                 (name,"pom",1,datetime.now(timezone.utc).isoformat()))
        with db() as conn:
            self.assertEqual(self.count(conn,"scores","pseudo",name),0)

    def test_transaction_rolls_back_on_cleanup_failure(self):
        user=self.browser()
        name="@rollbackerase"
        self.assertEqual(self.auth(user,name).status_code,200)
        token=self.token(user,"social_token","/compte/supprimer")
        with db() as conn:
            conn.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",(name,"pom",12,datetime.now(timezone.utc).isoformat()))
        with patch("account_deletion._erase_reports",side_effect=RuntimeError("test-only failure")):
            with self.assertRaises(RuntimeError):
                user.post("/compte/supprimer",data={"token":token,"password":"test-erasure-password","confirm_delete":"yes"})
        with db() as conn:
            self.assertEqual(self.count(conn,"player_accounts","handle",name),1)
            self.assertEqual(self.count(conn,"scores","pseudo",name),1)
        self.assertEqual(user.get("/profil").status_code,200)


if __name__ == "__main__":
    unittest.main()
