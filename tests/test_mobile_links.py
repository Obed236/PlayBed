import os
import unittest
from unittest.mock import patch
import test_playbed
from mobile_links import APP_ID, FAMILIES

app=test_playbed.app.app

class MobileLinkTests(unittest.TestCase):
    def test_gateway_only_redirects_to_existing_canonical_auth(self):
        client=app.test_client()
        targets={"ludo":"/ludo/01234","party":"/party/ABCD23","imposteur":"/imposteur/ABCD23","action-verite":"/action-verite/classe/rejoindre?code=0123",
                 **{g:f"/arcade/{family}/{g}?join=01234" for g,family in FAMILIES.items()}}
        for game,destination in targets.items():
            code="ABCD23" if game in {"party","imposteur"} else "0123" if game=="action-verite" else "01234"
            result=client.get(f"/mobile/invitation/{game}/{code}")
            self.assertEqual(result.status_code,302)
            self.assertEqual(result.location,destination)
            self.assertIn("no-store",result.headers["Cache-Control"])
            gated=client.get(destination)
            self.assertEqual(gated.status_code,302)
            self.assertIn("/compte",gated.location)
        with client.session_transaction() as state:
            self.assertNotIn("handle",state)

    def test_invalid_destinations_and_association_disabled(self):
        client=app.test_client()
        for path in ("/mobile/invitation/ludo/012345", "/mobile/invitation/ludo/"+32*"a",
                     "/mobile/invitation/party/000000", "/mobile/invitation/admin/01234",
                     "/mobile/invitation/ludo/01234?token=secret"):
            self.assertIn(client.get(path).status_code,(400,404),path)
        with patch.dict(os.environ,{"PLAYBED_APPLE_TEAM_ID":"","PLAYBED_ANDROID_APP_SIGNING_SHA256":""}):
            for file in ("apple-app-site-association","assetlinks.json"):
                self.assertEqual(client.get("/.well-known/"+file).status_code,404)

    def test_associations_require_exact_signing_metadata(self):
        client=app.test_client()
        fingerprint=":".join(["AB"]*32)
        with patch.dict(os.environ,{"PLAYBED_APPLE_TEAM_ID":"ABCD123456","PLAYBED_ANDROID_APP_SIGNING_SHA256":fingerprint}):
            apple=client.get("/.well-known/apple-app-site-association")
            self.assertEqual(apple.status_code,200)
            self.assertEqual(apple.json["applinks"]["details"][0],{"appIDs":["ABCD123456."+APP_ID],"components":[{"/":"/mobile/invitation/*"}]})
            android=client.get("/.well-known/assetlinks.json")
            self.assertEqual(android.status_code,200)
            self.assertEqual(android.json[0]["target"]["package_name"],APP_ID)
            self.assertEqual(android.json[0]["target"]["sha256_cert_fingerprints"],[fingerprint])

if __name__=="__main__":unittest.main()
