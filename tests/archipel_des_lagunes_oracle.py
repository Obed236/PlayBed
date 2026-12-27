"""Exhaustive independent island-shape oracle; never imports or runs the game JS."""
from itertools import product
from pathlib import Path
import re, json

SRC=Path(__file__).resolve().parents[1]/"studio/games/archipel-des-lagunes/rules.js"


def levels():
    pattern=r'\{name:"([^"]+)", n:(\d), clues:(\{[^}]+\}), land:(\[[^]]+\])\}'
    for name,n,clues,land in re.findall(pattern,SRC.read_text()):
        yield name,int(n),{int(k):v for k,v in json.loads(re.sub(r'(\d+):',r'"\1":',clues)).items()},set(json.loads(land))


def oracle(n,clues):
    # Every valid island is a connected shape containing its clue, of the
    # prescribed size. Enumerate these shapes, then their compatible
    # products. This search does not use game validation or solution hints.
    cells=set(product(range(n),repeat=2))
    numbers={(i//n,i%n):v for i,v in clues.items()}
    adjacent={cell:{(cell[0]+dy,cell[1]+dx) for dy,dx in ((1,0),(-1,0),(0,1),(0,-1))}&cells for cell in cells}

    def expand(shape):
        return set.union(*(adjacent[cell] for cell in shape))

    def shapes(clue,size):
        # Exclude other clues and all their orthogonal neighbours.
        foreign=set(numbers)-{clue}
        banned=foreign|set().union(*(adjacent[k] for k in foreign))
        current={frozenset({clue})}
        for _ in range(size-1):
            current={shape|{cell} for shape in current for cell in expand(shape)-shape-banned}
        return current

    options=sorted((shapes(clue,size) for clue,size in numbers.items()),key=len)
    square=[{(y,x),(y+1,x),(y,x+1),(y+1,x+1)} for y in range(n-1) for x in range(n-1)]
    checked=0; witnesses=[]

    def choose(i,land,blocked):
        nonlocal checked
        if i==len(options):
            checked+=1
            sea=cells-land
            if not sea or any(q<=sea for q in square):return
            reached={next(iter(sea))}
            while True:
                more=expand(reached)&sea
                if more<=reached:break
                reached|=more
            if reached==sea:witnesses.append({y*n+x for y,x in land})
            return
        for shape in options[i]:
            if not shape&blocked:
                choose(i+1,land|shape,blocked|shape|expand(shape))

    choose(0,set(),set())
    return witnesses,checked


def main():
    data=list(levels())
    assert len(data)==6
    fingerprints=set()
    for name,n,clues,expected in data:
        assert (n,tuple(sorted(clues.items()))) not in fingerprints
        fingerprints.add((n,tuple(sorted(clues.items()))))
        witnesses,tested=oracle(n,clues)
        assert witnesses==[expected],(name,witnesses)
        print(f"{name}: {tested} candidats, une solution unique.")
    print("Six grilles uniques.")
if __name__=="__main__":main()
