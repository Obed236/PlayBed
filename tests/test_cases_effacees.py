"""Local candidate gate: no publication."""
from pathlib import Path
import subprocess
import unittest
from studio.pipeline import validate_package
from sdk.verify_candidate import verify
class CasesEffaceesTests(unittest.TestCase):
    def test_candidate_package_and_rules(self):
        root=Path(__file__).resolve().parents[1]
        folder=root/"studio/games/cases-effacees"
        package=validate_package(folder)
        self.assertEqual(package["slug"],"cases-effacees")
        self.assertFalse(package["publication_allowed"])
        checked=verify(folder)
        self.assertEqual(checked["package"],package)
        self.assertEqual(checked["checks"],{"pipeline":"passed","html-profile":"passed","raster-profile":"not-applicable"})
        self.assertFalse(checked["candidate_executed"])
        for script in ("cases_effacees_logic.cjs","cases_effacees_dom.cjs"):
            subprocess.run(["node",str(root/"tests"/script)],cwd=root,check=True,timeout=60)
