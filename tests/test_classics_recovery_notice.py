"""Real engine positions drive production UI message regression in a modeled DOM."""
import json
from pathlib import Path
import subprocess
import unittest

import classics_chess as chess
import classics_draughts as draughts


class ClassicsRecoveryNotice(unittest.TestCase):
    def test_notice_recovery_and_live_errors_both_games(self):
        fixtures = {}
        for game, engine in (("echecs", chess), ("dames", draughts)):
            initial = engine.new()
            first = engine.legal(initial)[0]
            accepted = engine.play(initial, first)
            after_opponent = engine.play(accepted, engine.legal(accepted)[0])

            def view(position, revision):
                return {
                    "game": game, "code": "12345", "mode": "online", "ready": True,
                    "players": ["qa1 (invité)", "qa2 (invité)"], "wins": [0, 0],
                    "seat": 1, "turn": position["turn"], "board": position["board"],
                    "revision": revision, "last": position["last"], "winner": None,
                    "offer": None, "check": False, "claim": False, "claim_moves": [],
                    "legal": engine.legal(position) if position["turn"] == 1 else [],
                }

            fixtures[game] = {
                "initial": view(initial, 10), "accepted": view(accepted, 11),
                "afterOpponent": view(after_opponent, 12), "move": first,
            }
        subprocess.run(["node", str(Path(__file__).with_name("classics_recovery_notice_dom.cjs"))],
                       input=json.dumps(fixtures), text=True, check=True, timeout=20)
