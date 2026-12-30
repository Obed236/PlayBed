"""Ludo core: 2-4 seats, fair dice and strategic bots."""
from dataclasses import dataclass, field
from secrets import randbelow

SAFE = {0, 8, 13, 21, 26, 34, 39, 47}
FINISH = 56
TRACK_STEPS = 51
RULES_VERSION = 4

@dataclass
class Ludo:
    seats: int
    rules_version: int = RULES_VERSION
    pieces: list = field(init=False)
    turn: int = 0
    die: int = 0
    winner: int | None = None
    ranking: list = field(default_factory=list)

    def __post_init__(self):
        if self.seats not in (2, 3, 4):
            raise ValueError("2 to 4 seats required")
        self.pieces = [[-1]*4 for _ in range(self.seats)]

    @property
    def track_steps(self):
        return 52 if self.rules_version == 1 else TRACK_STEPS

    @property
    def finish(self):
        return 57 if self.rules_version == 1 else FINISH

    def slot(self, seat):
        offset = 2 if self.seats == 2 and seat == 1 else seat
        return offset if self.rules_version == 1 else (offset + 3) % 4

    def square(self, seat, progress):
        # The private lane starts at the arrow, before passing the start tile again.
        return (self.slot(seat)*13 + progress) % 52 if 0 <= progress < self.track_steps else None

    def blocked(self, seat, origin, target):
        """Legacy blockades only; new games allow crossing any occupied square."""
        if self.rules_version >= 4:
            return False
        if self.rules_version == 1 or (self.rules_version >= 3 and origin == -1 and target == 0):
            return False
        from collections import Counter
        barriers = set()
        for other, row in enumerate(self.pieces):
            if other == seat:
                continue
            counts = Counter(self.square(other, p) for p in row)
            barriers.update(square for square, count in counts.items() if square is not None and count >= 2)
        return any(self.square(seat, step) in barriers
                   for step in range(0 if origin < 0 else origin + 1, target + 1))

    def legal(self):
        return self._legal_for(self.die)

    def _legal_for(self, die, *, ignore_own_collision=False):
        if not die or self.winner is not None or self.turn in self.ranking:
            return []
        legal = []
        for i,p in enumerate(self.pieces[self.turn]):
            if p == -1 and die == 6:
                target = 0
            elif 0 <= p < self.finish and p+die <= self.finish:
                target = p+die
            else:
                continue
            if self.rules_version >= 4 and not ignore_own_collision:
                # The shared track permits stacking only on safe stars/starts;
                # the private lane also requires distinct positions, except at
                # the finish where all four pawns must arrive.
                if (target != self.finish and self.square(self.turn,target) not in SAFE
                        and any(j != i and q == target for j,q in enumerate(self.pieces[self.turn]))):
                    continue
            if not self.blocked(self.turn,p,target):
                legal.append(i)
        return legal

    def dice_faces(self):
        """Exclude any face that would land a pawn on an ally outside a safe square."""
        faces = tuple(range(1,7))
        if self.rules_version < 4:
            return faces
        legal = {face:self._legal_for(face) for face in faces}
        permitted = tuple(face for face in faces if legal[face] ==
                          self._legal_for(face, ignore_own_collision=True))
        # Four pawns can rule out all six differences. If the strict filter
        # would prevent every possible move, relax it only enough to permit
        # a legal move, never an illegal stack. Natural passes otherwise remain.
        if not any(legal[face] for face in permitted) and any(legal.values()):
            return tuple(face for face in faces if legal[face])
        return permitted or faces

    def roll(self):
        if self.die or self.winner is not None or self.turn in self.ranking:
            raise ValueError("Cannot roll now")
        faces = self.dice_faces()
        self.die = faces[randbelow(len(faces))]
        result = self.die
        if not self.legal():
            self.advance(result == 6)
        return result

    def advance(self, extra=False):
        self.die = 0
        if self.winner is not None:
            return
        if not extra or self.turn in self.ranking:
            for _ in range(self.seats):
                self.turn = (self.turn+1)%self.seats
                if self.turn not in self.ranking:
                    return

    def captures(self, seat, target):
        square = self.square(seat,target)
        if square is None or square in SAFE:
            return []
        if self.rules_version >= 2 and self.blocked(seat,target-1,target):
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
        event = dict(kind="move", seat=seat, piece=index, origin=p, target=target,
                     captured=[dict(seat=s, piece=i, origin=self.pieces[s][i]) for s,i in captured])
        self.pieces[seat][index] = target
        for s,i in captured:
            self.pieces[s][i] = -1
        if all(p == self.finish for p in self.pieces[seat]):
            self.ranking.append(seat)
            event["rank"] = len(self.ranking)
            if self.rules_version == 1:
                self.winner = seat
            elif len(self.ranking) == self.seats - 1:
                # The last remaining seat is ranked by elimination. All earlier
                # positions reflect the actual order in which the four pawns arrived.
                self.ranking.extend(i for i in range(self.seats) if i not in self.ranking)
                self.winner = self.ranking[0]
        self.advance(self.die == 6 or bool(captured) or
                     (self.rules_version >= 3 and target == self.finish))
        return event

    def bot_choice(self):
        """Score only legal moves, without controlling the dice."""
        seat = self.turn
        def score(i):
            p = self.pieces[seat][i]
            target = 0 if p == -1 else p+self.die
            square = self.square(seat,target)
            value = (target-max(0,p))*2 + 25*(p == -1)
            value += 100*(target == self.finish) + 60*len(self.captures(seat,target))
            if square is not None and 2 <= self.rules_version < 4:
                value += 18*any(j != i and self.square(seat,q)==square for j,q in enumerate(self.pieces[seat]))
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
