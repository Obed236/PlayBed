"""Independent v4 Ludo invariants; no web framework required."""
import unittest
from unittest.mock import patch
from ludo_engine import Ludo, SAFE, RULES_VERSION


class LudoNoBlockadeTests(unittest.TestCase):
    def test_every_own_destination_and_die(self):
        self.assertEqual(RULES_VERSION,4)
        checks=0
        for seats in (2,3,4):
            for seat in range(seats):
                for target in range(1,57):
                    for die in range(1,min(6,target)+1):
                        game=Ludo(seats)
                        game.turn=seat
                        game.pieces[seat]=[target-die,target,-1,-1]
                        game.die=die
                        permitted=target==game.finish or game.square(seat,target) in SAFE
                        self.assertEqual(0 in game.legal(),permitted,(seats,seat,target,die))
                        if permitted:
                            event=game.move(0)
                            self.assertEqual(game.pieces[seat][:2],[target,target])
                            self.assertEqual(event["captured"],[])
                        else:
                            with self.assertRaises(ValueError):
                                game.move(0)
                        checks+=1
                # Every pile on its own protected start still accepts a released pawn.
                game=Ludo(seats);game.turn=seat;game.pieces[seat]=[0,-1,-1,-1];game.die=6
                self.assertIn(1,game.legal());game.move(1)
                self.assertEqual(game.pieces[seat][:2],[0,0])
        print("Own landing checks:",checks)

    def test_cross_every_protected_rival_stack_and_capture_normal(self):
        checks=0
        for seats in (2,3,4):
            for seat in range(seats):
                for rival in range(seats):
                    if rival==seat:continue
                    for p in range(51):
                        for die in range(1,7):
                            dest=p+die
                            if dest>56:continue
                            for square in SAFE:
                                q=(square-Ludo(seats).slot(rival)*13)%52
                                if q>=51:continue
                                game=Ludo(seats);game.turn=seat;game.die=die
                                game.pieces[seat][0]=p
                                game.pieces[rival][:2]=[q,q]
                                self.assertIn(0,game.legal(),(seats,seat,rival,p,die,square))
                                event=game.move(0)
                                self.assertEqual(event["captured"],[])
                                self.assertEqual(game.pieces[rival][:2],[q,q])
                                checks+=1
                    for target in range(1,51):
                        game=Ludo(seats);game.turn=seat;game.die=1
                        square=game.square(seat,target)
                        q=(square-game.slot(rival)*13)%52
                        if square in SAFE or q>=51:continue
                        game.pieces[seat][0]=target-1;game.pieces[rival][0]=q
                        self.assertEqual(len(game.move(0)["captured"]),1)
                        self.assertEqual(game.pieces[rival][0],-1)
                        checks+=1
        print("Rival protected pass/land and normal capture checks:",checks)

    def test_roll_is_unmodified_when_landing_is_unavailable(self):
        for seats in (2,3,4):
            for seat in range(seats):
                for die in range(1,7):
                    game=Ludo(seats);game.turn=seat
                    # Behind an allied pawn in the private lane; neither may
                    # move the full result beyond the finish.
                    game.pieces[seat]=[55-die,55,56,56]
                    with patch("ludo_engine.randbelow",return_value=die-1) as rng:
                        self.assertEqual(game.roll(),die)
                        rng.assert_called_once_with(6)
                    if die==1:
                        self.assertNotIn(0,game.legal());self.assertIn(1,game.legal())
                    else:
                        self.assertEqual(game.die,0)
                        self.assertEqual(game.turn,seat if die==6 else (seat+1)%seats)

    def test_legacy_blockade_remains_for_active_games(self):
        for version in (2,3):
            old=Ludo(4,rules_version=version);old.pieces[0][0]=3;old.pieces[1][:2]=[44,44];old.die=4
            self.assertNotIn(0,old.legal())
        new=Ludo(4);new.pieces[0][0]=3;new.pieces[1][:2]=[44,44];new.die=4
        self.assertIn(0,new.legal())


if __name__=="__main__":
    unittest.main()
