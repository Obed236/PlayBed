"""International 10x10 draughts: mandatory maximum capture and flying kings."""
import math
import time

DIAG=((1,1),(1,-1),(-1,1),(-1,-1))

def inside(r,c): return 0<=r<10 and 0<=c<10

def owner(p): return 1 if p>0 else 2 if p<0 else 0

def new():
    board=[0]*100
    for r in range(10):
        for c in range(10):
            if (r+c)%2:
                if r<4: board[r*10+c]=-1
                elif r>5: board[r*10+c]=1
    st=dict(board=board,turn=1,history={},kingmoves=0,limit_count=0,limit_type=None,last=None)
    st['history'][key(st)]=1
    return st

def key(st):
    return ''.join(str(v+2) for v in st['board'])+str(st['turn'])


def capture_paths(board,src,piece):
    """Captured pieces remain as blocking squares until the entire sequence ends."""
    side=owner(piece)
    def steps(pos,captured):
        r,c=divmod(pos,10)
        for dr,dc in DIAG:
            rr,cc=r+dr,c+dc
            if abs(piece)==1:
                if not inside(rr,cc) or not inside(rr+dr,cc+dc): continue
                victim=rr*10+cc; dst=(rr+dr)*10+cc+dc
                if owner(board[victim])==3-side and victim not in captured and not board[dst]:
                    yield dst,victim
            else:
                while inside(rr,cc) and not board[rr*10+cc]: rr,cc=rr+dr,cc+dc
                if not inside(rr,cc): continue
                victim=rr*10+cc
                if owner(board[victim])!=3-side or victim in captured: continue
                rr,cc=rr+dr,cc+dc
                while inside(rr,cc) and not board[rr*10+cc]:
                    yield rr*10+cc,victim
                    rr,cc=rr+dr,cc+dc
    def visit(path,victims):
        choices=list(steps(path[-1],victims))
        if not choices:
            if victims: yield path,victims
            return
        for dst,victim in choices:
            origin=path[-1]; board[origin]=0; board[dst]=piece
            yield from visit(path+[dst],victims+[victim])
            board[dst]=0; board[origin]=piece
    yield from visit([src],[])


def options(st):
    b=st['board'][:]; turn=st['turn']; captures=[]
    for i,p in enumerate(b):
        if owner(p)==turn:
            captures.extend(capture_paths(b,i,p))
    if captures:
        greatest=max(len(v) for _,v in captures)
        return [(p,v) for p,v in captures if len(v)==greatest]
    quiet=[]
    for src,p in enumerate(b):
        if owner(p)!=turn: continue
        r,c=divmod(src,10)
        for dr,dc in DIAG:
            if abs(p)==1 and dr!=( -1 if turn==1 else 1): continue
            rr,cc=r+dr,c+dc
            while inside(rr,cc) and not b[rr*10+cc]:
                quiet.append(([src,rr*10+cc],[]))
                if abs(p)==1: break
                rr,cc=rr+dr,cc+dc
    return quiet


def legal(st): return [path for path,v in options(st)]


def valid_move(m):
    return isinstance(m,list) and 2<=len(m)<=21 and all(type(i) is int and 0<=i<100 for i in m)


def endgame_type(board):
    """FMJD standard small-material limits: 16 or 5 moves per player."""
    sides=[[abs(v) for v in board if owner(v)==s] for s in (1,2)]
    if not all(sides): return None
    for i,small in enumerate(sides):
        big=sides[1-i]
        if small==[2] and len(big)==3 and 2 in big: return 16
        if small==[2] and (big==[2] or (len(big)==2 and 2 in big)): return 5
    return None


def raw_apply(st,move,victims):
    b=st['board'][:]; src,dst=move[0],move[-1]; piece=b[src]
    b[src]=0
    for v in victims: b[v]=0
    promoted=piece
    if abs(piece)==1 and dst//10==(0 if piece>0 else 9): promoted=2*piece
    b[dst]=promoted
    # The 16-move limit continues even after a capture (FMJD 6.3).
    kind=16 if st['limit_type']==16 else endgame_type(b)
    count=(st['limit_count']+1 if kind==st['limit_type'] else 0) if kind else 0
    return dict(board=b,turn=3-st['turn'],kingmoves=st['kingmoves']+1 if abs(piece)==2 and not victims else 0,
                limit_count=count,limit_type=kind,last=move)


def play(st,move):
    if not valid_move(move): raise ValueError('Coup interdit.')
    match=next(((m,v) for m,v in options(st) if m==move),None)
    if match is None: raise ValueError('Respecte la prise obligatoire.')
    nxt=raw_apply(st,*match); nxt['history']=st['history'].copy()
    k=key(nxt); nxt['history'][k]=nxt['history'].get(k,0)+1
    return nxt


def result(st):
    if not legal(st): return 3-st['turn'],'Plus de coup légal'
    if st['history'].get(key(st),0)>=3: return 0,'Trois répétitions'
    if st['kingmoves']>=50: return 0,'25 coups de dames sans prise'
    if st['limit_type'] and st['limit_count']>=st['limit_type']*2: return 0,'Finale sans décision'
    return None,None


def evaluate(st,side):
    score=0
    for i,p in enumerate(st['board']):
        if p:
            s=owner(p); r,c=divmod(i,10)
            value=300 if abs(p)==2 else 100+4*(r if s==2 else 9-r)
            value+=3*(9-abs(r-4.5)-abs(c-4.5))
            score+=value if s==side else -value
    return score


def ai(st,level='normal'):
    side=st['turn']; moves=options(st)
    if not moves: return None
    deadline=time.monotonic()+.6; nodes=0
    def search(pos,d,a,b):
        nonlocal nodes
        nodes+=1
        if nodes>5000 or time.monotonic()>deadline: raise TimeoutError
        children=options(pos)
        if not children: return 100000+d if pos['turn']!=side else -100000-d
        if d==0: return evaluate(pos,side)
        maxi=pos['turn']==side; value=-math.inf if maxi else math.inf
        for m,v in children:
            n=search(raw_apply(pos,m,v),d-1,a,b)
            if maxi: value=max(value,n); a=max(a,value)
            else: value=min(value,n); b=min(b,value)
            if a>=b: break
        return value
    best=moves[0][0]
    for depth in range(1,{'facile':1,'normal':3,'difficile':5}.get(level,3)+1):
        value=-math.inf; choice=best
        try:
            for m,v in sorted(moves,key=lambda mv:mv[0]!=best):
                n=search(raw_apply(st,m,v),depth-1,value,math.inf)
                if n>value: choice,value=m,n
        except TimeoutError: break
        best=choice
    return best
