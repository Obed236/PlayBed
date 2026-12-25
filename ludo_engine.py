"""Ludo core: 2-4 seats, fair dice and strategic bots."""
from dataclasses import dataclass, field
from secrets import randbelow

SAFE = {0, 8, 13, 21, 26, 34, 39, 47}
FINISH = 57

@dataclass
class Ludo:
    seats: int
    pieces: list = field(init=False)
    turn: int = 0
    die: int = 0
    winner: int | None = None

    def __post_init__(self):
        if self.seats not in (2, 3, 4):
            raise ValueError("2 to 4 seats required")
        self.pieces = [[-1]*4 for _ in range(self.seats)]

    def square(self, seat, progress):
        return ((2 if self.seats == 2 and seat == 1 else seat)*13 + progress) % 52 if 0 <= progress < 52 else None

    def legal(self):
        if not self.die or self.winner is not None:
            return []
        return [i for i,p in enumerate(self.pieces[self.turn])
                if (p == -1 and self.die == 6) or
                (0 <= p < FINISH and p+self.die <= FINISH)]

    def roll(self):
        if self.die or self.winner is not None:
            raise ValueError("Cannot roll now")
        self.die = randbelow(6)+1
        result = self.die
        if not self.legal():
            self.advance(result == 6)
        return result

    def advance(self, extra=False):
        self.die = 0
        if not extra:
            self.turn = (self.turn+1)%self.seats

    def captures(self, seat, target):
        square = self.square(seat,target)
        if square is None or square in SAFE:
            return []
        return [(s,i) for s,row in enumerate(self.pieces) if s != seat
                for i,p in enumerate(row) if self.square(s,p)==square]

    def move(self, index):
        if index not in self.legal():
            raise ValueError("Illegal move")
        seat = self.turn
        p = self.pieces[seat][index]
        target = 0 if p == -1 else p+self.die
        captured = self.captures(seat,target)
        self.pieces[seat][index] = target
        for s,i in captured:
            self.pieces[s][i] = -1
        if all(p == FINISH for p in self.pieces[seat]):
            self.winner = seat
        self.advance(self.die == 6 or bool(captured))

    def bot_choice(self):
        """Score only legal moves, without controlling the dice."""
        seat = self.turn
        def score(i):
            p = self.pieces[seat][i]
            target = 0 if p == -1 else p+self.die
            square = self.square(seat,target)
            value = (target-max(0,p))*2 + 25*(p == -1)
            value += 100*(target == FINISH) + 60*len(self.captures(seat,target))
            if square is None or square in SAFE:
                return value+20
            for s,row in enumerate(self.pieces):
                if s == seat:
                    continue
                for q in row:
                    other = self.square(s,q)
                    if other is not None and 1 <= (square-other)%52 <= 6:
                        value -= 12
            return value
        return max(self.legal(),key=score,default=None)
