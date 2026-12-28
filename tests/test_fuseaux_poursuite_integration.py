"""Both reviewed Studio additions: isolated HTTP, exact assets and no score."""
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
CANDIDATES={
    "fuseaux-en-escale":("Fuseaux en escale","Puzzle horaire original","docs/fuseaux-en-escale-couverture.svg",
      "7e1b4743fb049a4c44d78e2d6fe86aecf6253e82b39e15874f1e06588eb5672a",
      "b9b469a52c322384c9292b4714af10241d3cc4911eac591657b67fda837fc264"),
    "poursuite-sur-piste":("Poursuite sur piste","Poursuite cycliste originale","docs/originals-art/poursuite-sur-piste.svg",
      "2f6cdff184750c4c01ea217926b5764f39c00253d6603262803fd0be9371c552",
      "69b97bc1b14bf7466b25f96bc76e69b8230c5a765bd5dafc8adb2bba79f62253")
}
def xml_signature(node):
    return node.tag,dict(node.attrib),(node.text or "").strip(),tuple(xml_signature(x) for x in node)

class FuseauxPoursuiteIntegration(unittest.TestCase):
    def test_pins_and_independent_local_oracles(self):
        for slug,(_,_,_,manifest,package) in CANDIDATES.items():
            with self.subTest(slug=slug):
                self.assertEqual(APPROVED[slug],manifest)
                folder=ROOT/"studio/games"/slug
                self.assertEqual(sha256((folder/"manifest.json").read_bytes()).hexdigest(),manifest)
                report=verify(folder)
                self.assertEqual(report["package"]["package_sha256"],package)
                self.assertEqual(report["manifest_sha256"],manifest)
                self.assertEqual(report["checks"],{"pipeline":"passed","html-profile":"warnings","raster-profile":"not-applicable"})
                self.assertEqual([x["code"] for x in report["findings"]],["complex-markup"])
                self.assertFalse(report["candidate_executed"])
                self.assertFalse(report["publication_allowed"])
        for script in ("poursuite_sur_piste.cjs","fuseaux_poursuite_oracle.cjs"):
            subprocess.run(["node",str(ROOT/"tests"/script)],cwd=ROOT,check=True,timeout=60)

    def test_public_catalogue_credit_cover_and_private_studio(self):
        c=APP.test_client();total=100+len(APPROVED)
        self.assertGreaterEqual(total,174);self.assertGreaterEqual(len(APPROVED),74)
        self.assertEqual(len(ARCHIVED_DRILLS),6)
        with APP.test_request_context("/jeux"):
            entries={**{slug:meta for slug,meta in GAMES.items() if slug not in ARCHIVED_DRILLS},**party_library()}
            self.assertEqual(len(entries),total)
            self.assertEqual(sum(bool({"solo","local"}.intersection(m.get("modes",()))) for m in entries.values()),total-27)
            for slug,(_,_,path,_,_) in CANDIDATES.items():
                root=ET.fromstring(render_template("game_cover.html",slug=slug))
                approved=ET.fromstring((ROOT/path).read_text());wrapper=list(root)[0]
                self.assertEqual(wrapper.attrib["data-cover-design"],slug+"-cover")
                if slug=="fuseaux-en-escale":
                    nested=list(wrapper)[1]
                    self.assertEqual(nested.attrib["viewBox"],"0 0 640 220")
                    self.assertEqual(nested.attrib["overflow"],"hidden")
                    actual=list(nested)
                else:
                    self.assertEqual(wrapper.attrib["transform"],"scale(.5)");actual=list(wrapper)
                self.assertEqual(tuple(xml_signature(e) for e in actual),tuple(xml_signature(e) for e in approved))
        cards=[]
        for page in range(1,(total+PAGE_SIZE-1)//PAGE_SIZE+1):
            response=c.get("/jeux",query_string={"page":page});self.assertEqual(response.status_code,200)
            cards.extend(re.findall(r'data-game-slug="([^"]+)"',response.text))
        self.assertEqual(len(cards),total);self.assertEqual(len(set(cards)),total)
        sitemap=[e.text for e in ET.fromstring(c.get("/sitemap.xml").data).findall(".//{*}loc")]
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
        handle="fusionqa"+secrets.token_hex(4);password="fictitious-fusion-studio-password"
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
        self.assertEqual(response.text.count('data-launch-mode="entry"'),1);self.assertIn("js/game-launch.js",response.text)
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
                pseudo="fusionguest"+str(i)
                with guest:
                    response=enter_chosen_guest(self,guest,base,pseudo);self.assert_play(guest,response,slug)
                    from guest_identity import current_guest
                    proof=current_guest();self.assertEqual(proof["pseudo"],pseudo);self.assertNotIn(proof["id"],response.text)
                with guest.session_transaction() as state:self.assertNotIn("handle",state);self.assertNotIn(state["guest_token"],response.text)
                self.assertEqual(guest.get("/defi/creer/"+slug).status_code,302)
                account=APP.test_client();account.environ_base["REMOTE_ADDR"]=f"198.51.100.{241+i}";account.get("/compte")
                handle="fusionqa"+secrets.token_hex(3)
                with account.session_transaction() as state:token=state["social_token"]
                self.assertEqual(account.post("/compte/acces",data={"mode":"register","handle":handle,"password":"fictitious-fusion-account-password","token":token}).status_code,200)
                self.assert_play(account,account.get("/start/"+slug,follow_redirects=True),slug)
                self.assertEqual(account.get("/defi/creer/"+slug).status_code,404)
                with DB() as conn:
                    self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM scores WHERE game=?",(slug,)).fetchone()["n"],0)
                    self.assertEqual(conn.execute("SELECT COUNT(*) AS n FROM guest_scores WHERE guest_id=?",(proof["id"],)).fetchone()["n"],0)
