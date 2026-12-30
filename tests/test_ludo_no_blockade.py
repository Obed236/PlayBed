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

    def test_roll_filters_every_face_that_can_hit_an_ally(self):
        for seats in (2,3,4):
            for seat in range(seats):
                for avoided in range(2,7):
                    game=Ludo(seats);game.turn=seat
                    game.pieces[seat]=[55-avoided,55,56,56]
                    expected=tuple(face for face in range(1,7) if face!=avoided)
                    self.assertEqual(game.dice_faces(),expected)
                    for index,face in enumerate(expected):
                        game=Ludo(seats);game.turn=seat
                        game.pieces[seat]=[55-avoided,55,56,56]
                        with patch("ludo_engine.randbelow",return_value=index) as rng:
                            self.assertEqual(game.roll(),face)
                            rng.assert_called_once_with(5)
                # Even when another pawn can move on one, one is excluded.
                game=Ludo(seats);game.turn=seat;game.pieces[seat]=[3,4,-1,-1]
                self.assertEqual(game.dice_faces(),(2,3,4,5,6))
                self.assertIn(1,game._legal_for(1))
                # Obed's example: distances 3, 5 and 2, none protected.
                game=Ludo(seats);game.turn=seat;game.pieces[seat]=[1,4,6,-1]
                self.assertEqual(game.dice_faces(),(1,4,6))
                for i,face in enumerate((1,4,6)):
                    with patch("ludo_engine.randbelow",return_value=i) as rng:
                        self.assertEqual(game.roll(),face)
                        rng.assert_called_once_with(3)
                    game.die=0;game.turn=seat
                # An exact landing on a protected star never excludes a face.
                game=Ludo(seats);game.turn=seat;game.pieces[seat]=[3,8,-1,-1]
                self.assertIn(5,game.dice_faces())
                # Four pawns with all six pairwise differences cannot freeze
                # the game, and illegal final stacks remain impossible.
                game=Ludo(seats);game.turn=seat;game.pieces[seat]=[1,2,5,7]
                self.assertEqual(game.dice_faces(),tuple(range(1,7)))
                for face in game.dice_faces():
                    self.assertTrue(game._legal_for(face))
                    self.assertNotEqual(len(game._legal_for(face)),len(game._legal_for(face,ignore_own_collision=True)))
                # Protected destinations never restrict the die, including a pile.
                game=Ludo(seats);game.turn=seat;game.pieces[seat]=[0,0,0,-1]
                self.assertEqual(game.dice_faces(),tuple(range(1,7)))
                game.die=6;self.assertIn(3,game.legal());game.move(3)
                self.assertEqual(game.pieces[seat],[0,0,0,0])
                # Empty board still needs a six to start: no guaranteed six.
                game=Ludo(seats);game.turn=seat
                self.assertEqual(game.dice_faces(),tuple(range(1,7)))

    def test_twelve_rival_pawns_can_share_safe_start(self):
        game=Ludo(4)
        safe=game.square(0,0)
        for rival in (1,2,3):
            q=(safe-game.slot(rival)*13)%52
            game.pieces[rival]=[q]*4
        before=[row.copy() for row in game.pieces[1:]]
        self.assertEqual(game.dice_faces(),tuple(range(1,7)))
        with patch("ludo_engine.randbelow",return_value=5) as rng:
            self.assertEqual(game.roll(),6)
            rng.assert_called_once_with(6)
        self.assertEqual(game.move(0)["captured"],[])
        self.assertEqual(game.pieces[1:],before)
        self.assertEqual(game.pieces[0][0],0)
        game.die=1;self.assertIn(0,game.legal());game.move(0)
        self.assertEqual(game.pieces[0][0],1)

    def test_legacy_blockade_remains_for_active_games(self):
        for version in (2,3):
            old=Ludo(4,rules_version=version);old.pieces[0][0]=3;old.pieces[1][:2]=[44,44];old.die=4
            self.assertNotIn(0,old.legal())
        new=Ludo(4);new.pieces[0][0]=3;new.pieces[1][:2]=[44,44];new.die=4
        self.assertIn(0,new.legal())


if __name__=="__main__":
    unittest.main()
