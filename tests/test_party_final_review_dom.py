"""Exercise Party final review rendering in Node without requiring a browser."""
from pathlib import Path
import subprocess
import unittest


class PartyFinalReviewDomTests(unittest.TestCase):
    def test_final_review_rendering(self):
        subprocess.run(["node", str(Path(__file__).with_name("party_final_review_dom.cjs"))], check=True, timeout=15)
