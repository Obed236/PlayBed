import json
import unittest
from datetime import datetime, timezone

import test_playbed
from legacy_score_transfer import apply_score_transfer

db = test_playbed.db_connection


class LegacyScoreTransferTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc).isoformat()
        with db() as c:
            c.execute("INSERT INTO player_accounts(handle,password_hash,avatar) VALUES ('@transferonly','fixture',0) ON CONFLICT DO NOTHING")
            c.execute("DELETE FROM scores WHERE pseudo IN ('TransferOnly','transferonly','@transferonly')")
            c.execute("DELETE FROM legacy_score_transfers WHERE id='local-transfer-test'")
            for points, proof in [(100, "legacy-proof"), (300, None)]:
                c.execute("INSERT INTO scores(pseudo,game,points,created_at,guest_owner) VALUES (?,?,?,?,?)",
                          ("TransferOnly","pom",points,self.now,proof))
            c.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",
                      ("transferonly","pom",999,self.now))
            c.execute("INSERT INTO scores(pseudo,game,points,created_at) VALUES (?,?,?,?)",
                      ("@transferonly","pom",30,self.now))

    def command(self, count=2, points=400, target="@transferonly"):
        return json.dumps({"id":"local-transfer-test","source":"TransferOnly","target":target,
                           "count":count,"points":points})

    def test_exact_approved_transfer_is_idempotent(self):
        self.assertEqual(apply_score_transfer(db, command=self.command()),"applied")
        self.assertEqual(apply_score_transfer(db, command=self.command()),"already_applied")
        with db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo='TransferOnly'").fetchone()["n"],0)
            self.assertEqual(c.execute("SELECT SUM(points) AS n FROM scores WHERE pseudo='@transferonly'").fetchone()["n"],430)
            self.assertEqual(c.execute("SELECT SUM(points) AS n FROM scores WHERE pseudo='transferonly'").fetchone()["n"],999)
            self.assertEqual(c.execute("SELECT COUNT(*) AS n FROM scores WHERE legacy_transfer_id='local-transfer-test'").fetchone()["n"],2)
            row=c.execute("SELECT guest_owner,legacy_transfer_owner FROM scores WHERE legacy_transfer_id='local-transfer-test' AND points=100").fetchone()
            self.assertIsNone(row["guest_owner"])
            self.assertEqual(row["legacy_transfer_owner"],"legacy-proof")
        self.assertEqual(apply_score_transfer(db, command=self.command(count=1)), "rejected")

    def test_no_transfer_on_scope_mismatch(self):
        self.assertEqual(apply_score_transfer(db,command=self.command(count=3)), "rejected")
        self.assertEqual(apply_score_transfer(db,command=self.command(points=399)), "rejected")
        self.assertEqual(apply_score_transfer(db,command=self.command(target="@another")), "rejected")
        with db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) AS n FROM scores WHERE pseudo='TransferOnly'").fetchone()["n"],2)
            self.assertEqual(c.execute("SELECT SUM(points) AS n FROM scores WHERE pseudo='@transferonly'").fetchone()["n"],30)
