"""Four reviewed Studio additions: isolated HTTP, exact assets and no score."""
from hashlib import sha256
from pathlib import Path
import re
import secrets
import subprocess
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from flask import render_template
from werkzeug.security import generate_password_hash

import test_playbed
from catalog_routes import ARCHIVED_DRILLS, PAGE_SIZE, party_library
from guest_discovery_fixture import enter_chosen_guest
from growth import NON_SCORED_GAMES
from sdk.verify_candidate import verify
from studio.originals import APPROVED, MANIFESTS, STUDIO_CREDIT

APP=test_playbed.app.app
GAMES=test_playbed.app.GAMES
DB=test_playbed.db_connection
ROOT=Path(__file__).resolve().parents[1]
CANDIDATES={'leviers-en-equilibre': ('Leviers en équilibre', 'Puzzle de leviers original', 'docs/originals-art/leviers-en-equilibre.svg', '0304ce2cb1c0dd4fb8c6a8a5e2b6f15fbd5507b0bfbe009a6323b3202ba4a20c', 'b21511116c670e9cc81671cbea641a18c4f59d950e080d2a7a1b9932483a3c88'), 'duel-des-blasons': ('Duel des blasons', 'Duel de cartes tactique original', 'docs/originals-art/duel-des-blasons.svg', 'e2a1e1172fa2b063e1591955a7108ed27c5e81bf3d537da4c72ad86588ee8d7e', '2a3936adf42e168691ee18e061b0054527186f3b17e86e3df5d25c3351d8f33f'), 'recto-verso-des-sommes': ('Recto-verso des sommes', 'Puzzle de cartes bifaces original', 'docs/originals-art/recto-verso-des-sommes.svg', 'b05e948e63a4176bf075b41ff5a7669c2ff7177453c10eaf865fe20fe110ebb2', '9a638d8bcbbae8c05ed28ee03a18aa90f14c407f38f38f8b36ecb13ead2672da'), 'phares-en-veille': ('Phares en veille', 'Adaptation du casse-tête classique Akari', 'docs/originals-art/phares-en-veille.svg', '2f9b775d1101ed54b64f145214406c293741efa23013d679c10007079d03332b', '02a2f50a347655cb19b00199a15b6db602c96409ca3a4dd3624603c3a511e50f')}
def xml_signature(node):
    return node.tag,dict(node.attrib),(node.text or "").strip(),tuple(xml_signature(x) for x in node)

class FourStudioIntegration(unittest.TestCase):
    def test_pins_and_independent_local_oracles(self):
        for slug,(_,_,_,manifest,package) in CANDIDATES.items():
            with self.subTest(slug=slug):
                self.assertEqual(APPROVED[slug],manifest)
                folder=ROOT/"studio/games"/slug
                self.assertEqual(sha256((folder/"manifest.json").read_bytes()).hexdigest(),manifest)
                report=verify(folder)
                self.assertEqual(report["package"]["package_sha256"],package)
                self.assertEqual(report["manifest_sha256"],manifest)
                self.assertEqual(report["checks"],{"pipeline":"passed","html-profile":"passed","raster-profile":"not-applicable"})
                self.assertEqual(report["findings"],[])
                self.assertFalse(report["candidate_executed"])
                self.assertFalse(report["publication_allowed"])
        for script in tuple(slug.replace("-","_")+"_"+kind+".cjs" for slug in CANDIDATES for kind in ("logic","dom")):
            subprocess.run(["node",str(ROOT/"tests"/script)],cwd=ROOT,check=True,timeout=60)

    def test_public_catalogue_credit_cover_and_private_studio(self):
        c=APP.test_client();total=100+len(APPROVED)
        self.assertGreaterEqual(total,178);self.assertGreaterEqual(len(APPROVED),78)
        self.assertEqual(len(ARCHIVED_DRILLS),6)
        with APP.test_request_context("/jeux"):
            entries={**{slug:meta for slug,meta in GAMES.items() if slug not in ARCHIVED_DRILLS},**party_library()}
            self.assertEqual(len(entries),total)
            self.assertEqual(sum(bool({"solo","local"}.intersection(m.get("modes",()))) for m in entries.values()),total-27)
            for slug,(_,_,path,_,_) in CANDIDATES.items():
                root=ET.fromstring(render_template("game_cover.html",slug=slug))
                approved=ET.fromstring((ROOT/path).read_text());wrapper=list(root)[0]
                self.assertEqual(wrapper.attrib["data-cover-design"],slug+"-cover")
                self.assertEqual(wrapper.attrib["transform"],"scale(.5)")
                ids={e.attrib["id"] for e in approved.iter() if "id" in e.attrib}
                mapping={old:old if old.startswith(slug+"-") else slug+"-"+old for old in ids}
                for element in approved.iter():
                    for name,value in list(element.attrib.items()):
                        if name=="id": element.attrib[name]=mapping[value]
                        else:
                            for old,new in mapping.items():
                                value=value.replace("url(#"+old+")","url(#"+new+")")
                                if value=="#"+old: value="#"+new
                            element.attrib[name]=value
                self.assertEqual(tuple(xml_signature(e) for e in wrapper),tuple(xml_signature(e) for e in approved))
                embedded_ids=[e.attrib["id"] for e in wrapper.iter() if "id" in e.attrib]
                self.assertEqual(len(set(embedded_ids)),len(embedded_ids))
                self.assertTrue(all(i.startswith(slug+"-") for i in embedded_ids))
        cards=[]
        for page in range(1,(total+PAGE_SIZE-1)//PAGE_SIZE+1):
            response=c.get("/jeux",query_string={"page":page});self.assertEqual(response.status_code,200)
            cards.extend(re.findall(r'data-game-slug="([^"]+)"',response.text))
        self.assertEqual(len(cards),total);self.assertEqual(len(set(cards)),total)
        sitemap=[e.text for e in ET.fromstring(c.get("/sitemap.xml").data).findall(".//{*}loc")]
        self.assertEqual(len(sitemap),total+1)
        self.assertFalse(any("/studio" in u or "/admin" in u or "/arcade/originals/" in u for u in sitemap))
        for slug,(title,headline,_,_,_) in CANDIDATES.items():
            with self.subTest(slug=slug):
                self.assertEqual(cards.count(slug),1);self.assertEqual(sitemap.count("https://playbed.fr/jeux/"+slug),1)
                detail=c.get("/jeux/"+slug);self.assertEqual(detail.status_code,200)
                self.assertIn(headline,detail.text);self.assertIn(STUDIO_CREDIT,detail.text)
                self.assertIn(f'href="https://playbed.fr/jeux/{slug}"',detail.text)
                self.assertNotIn(APPROVED[slug],detail.text)
                card=f'data-game-slug="{slug}"'
                solo=c.get("/jeux",query_string={"q":title,"mode":"solo"})
                self.assertIn(card,solo.text);self.assertIn(slug+"-cover",solo.text);self.assertIn(STUDIO_CREDIT,solo.text)
                for mode in ("online","local","groupe"):self.assertNotIn(card,c.get("/jeux",query_string={"q":title,"mode":mode}).text)
                self.assertEqual(set(GAMES[slug]["modes"]),{"solo"})
                self.assertFalse(GAMES[slug]["score_enabled"]);self.assertIn(slug,NON_SCORED_GAMES)
        for path in ("/studio","/studio/createur","/createur"):
            hidden=c.get(path);self.assertEqual(hidden.status_code,404);self.assertIn("no-store",hidden.headers["Cache-Control"])
        self.assertEqual(c.get("/admin/studio").status_code,302)
        admin=APP.test_client();admin.environ_base["REMOTE_ADDR"]="198.51.100.238"
        handle="fourqa"+secrets.token_hex(4);password="fictitious-four-studio-password"
        with patch.dict("os.environ",PLAYBED_ADMIN_USERNAME=handle,PLAYBED_ADMIN_PASSWORD_HASH=generate_password_hash(password),PLAYBED_ADMIN_PASSWORD=""):
            admin.get("/admin/login")
            with admin.session_transaction() as state:token=state["admin_login_token"]
            self.assertEqual(admin.post("/admin/login",data={"username":handle,"password":password,"login_token":token}).status_code,302)
            inv=admin.get("/admin/studio");catalogue=admin.get("/admin/studio?tab=catalogue")
            self.assertEqual(inv.status_code,200);self.assertEqual(catalogue.status_code,200)
            for slug in CANDIDATES:
                self.assertIn(APPROVED[slug],inv.text);self.assertRegex(catalogue.text,rf'data-studio-catalogue="{slug}"[^>]+data-access="direct"')
            self.assertEqual(len(re.findall(r'data-studio-catalogue="([^"]+)"',catalogue.text)),total+len(ARCHIVED_DRILLS))
            for r in (inv,catalogue):self.assertIn("no-store",r.headers["Cache-Control"])

    def assert_play(self,player,response,slug):
        base="/arcade/originals/"+slug+"/"
        self.assertEqual(response.status_code,200);self.assertEqual(response.request.path,base)
        self.assertIn(GAMES[slug]["name"],response.text);self.assertEqual(response.text.count(STUDIO_CREDIT),1)
        self.assertEqual(response.text.count('data-launch-mode="entry"'),1);self.assertIn("js/game-launch.js",response.text);self.assertIn("js/studio-theme.js",response.text)
        self.assertIn(f'data-recent-game="{slug}"',response.text);self.assertIn("no-store",response.headers["Cache-Control"])
        self.assertIn("nonce-",response.headers["Content-Security-Policy"])
        for name in ("game.js","rules.js","style.css"):
            asset=player.get(base+name);self.assertEqual(asset.status_code,200)
            self.assertEqual(sha256(asset.data).hexdigest(),MANIFESTS[slug]["files"][name])
        for name in ("manifest.json","index.html","unknown.js"):self.assertEqual(player.get(base+name).status_code,404)

    def test_real_guest_and_account_entries(self):
        for i,slug in enumerate(CANDIDATES):
            with self.subTest(slug=slug):
                base="/arcade/originals/"+slug+"/"
                guest=APP.test_client();guest.environ_base["REMOTE_ADDR"]=f"198.51.100.{239+i}"
                for name in ("rules.js","game.js","style.css"):
                    asset=guest.get(base+name);self.assertEqual(asset.status_code,302);self.assertTrue(asset.location.startswith("/compte"))
                with guest.session_transaction() as state:self.assertNotIn("guest_token",state)
                pseudo="fourguest"+str(i)
                with guest:
                    response=enter_chosen_guest(self,guest,base,pseudo);self.assert_play(guest,response,slug)
                    from guest_identity import current_guest
                    proof=current_guest();self.assertEqual(proof["pseudo"],pseudo);self.assertNotIn(proof["id"],response.text)
                with guest.session_transaction() as state:self.assertNotIn("handle",state);self.assertNotIn(state["guest_token"],response.text)
                self.assertEqual(guest.get("/defi/creer/"+slug).status_code,302)
                account=APP.test_client();account.environ_base["REMOTE_ADDR"]=f"198.51.100.{241+i}";account.get("/compte")
                handle="fourqa"+secrets.token_hex(3)
                with account.session_transaction() as state:token=state["social_token"]
                self.assertEqual(account.post("/compte/acces",data={"mode":"register","handle":handle,"password":"fictitious-four-account-password","token":token}).status_code,200)
                self.assert_play(account,account.get("/start/"+slug,follow_redirects=True),slug)
                self.assertEqual(account.get("/defi/creer/"+slug).status_code,404)
                with DB() as conn:
                    self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM scores WHERE game=?",(slug,)).fetchone()["n"],0)
                    self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?",(proof["id"],)).fetchone()["n"],0)
