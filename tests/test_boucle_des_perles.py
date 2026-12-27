"""Local candidate gate; no publication and no unreviewed execution."""
from pathlib import Path
import subprocess
import unittest
from studio.pipeline import validate_package
from sdk.verify_candidate import verify


class BoucleDesPerlesTests(unittest.TestCase):
    def test_candidate_package_and_rules(self):
        root=Path(__file__).resolve().parents[1]
        folder=root/"studio/games/boucle-des-perles"
        package=validate_package(folder)
        self.assertEqual(package["slug"],"boucle-des-perles")
        self.assertFalse(package["publication_allowed"])
        checked=verify(folder)
        self.assertEqual(checked["package"],package)
        self.assertEqual(checked["checks"],{"pipeline":"passed","html-profile":"passed","raster-profile":"not-applicable"})
        self.assertFalse(checked["candidate_executed"])
        for script in ("boucle_des_perles_logic.cjs","boucle_des_perles_dom.cjs"):
            subprocess.run(["node",str(root/"tests"/script)],cwd=root,check=True,timeout=60)
