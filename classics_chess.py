"""Original chess move generation, adjudication and bounded tactical engine."""
from collections import Counter
import math
import time

ORTH=((1,0),(-1,0),(0,1),(0,-1))
DIAG=((1,1),(1,-1),(-1,1),(-1,-1))
KNIGHT=((1,2),(2,1),(-1,2),(-2,1),(1,-2),(2,-1),(-1,-2),(-2,-1))
VALUES={'p':100,'n':320,'b':335,'r':500,'q':950,'k':0}
PROMOTIONS='qrbn'


def owner(piece):
    return 1 if piece and piece.isupper() else 2 if piece else 0


def at(r,c): return r*8+c


def inside(r,c): return 0<=r<8 and 0<=c<8


def new():
    board=list('rnbqkbnr'+'p'*8)+['']*32+list('P'*8+'RNBQKBNR')
    state=dict(board=board,turn=1,rights='KQkq',ep=None,halfmove=0,history={},last=None)
    state['history'][position_key(state)]=1
    return state


def attacked(board,square,side):
    r,c=divmod(square,8)
    pawn_row=r+(1 if side==1 else -1)
    for dc in (-1,1):
        if inside(pawn_row,c+dc) and board[at(pawn_row,c+dc)]==('P' if side==1 else 'p'): return True
    for dr,dc in KNIGHT:
        rr,cc=r+dr,c+dc
        if inside(rr,cc) and board[at(rr,cc)]==('N' if side==1 else 'n'): return True
    for dr,dc in ORTH+DIAG:
        rr,cc=r+dr,c+dc
        distance=1
        while inside(rr,cc):
            p=board[at(rr,cc)]
            if p:
                if owner(p)==side and (p.lower()=='q' or p.lower()==('r' if (dr,dc) in ORTH else 'b') or (distance==1 and p.lower()=='k')): return True
                break
            rr,cc=rr+dr,cc+dc; distance+=1
    return False


def checked(state,side=None):
    side=side or state['turn']
    return attacked(state['board'],state['board'].index('K' if side==1 else 'k'),3-side)


def pseudo(state):
    board=state['board']; side=state['turn']
    for src,p in enumerate(board):
        if owner(p)!=side: continue
        r,c=divmod(src,8); kind=p.lower()
        if kind=='p':
            dr=-1 if side==1 else 1; rr=r+dr
            if inside(rr,c) and not board[at(rr,c)]:
                dest=at(rr,c)
                if rr in (0,7):
                    for promo in PROMOTIONS: yield [src,dest,promo]
                else:
                    yield [src,dest]
                    if r==(6 if side==1 else 1) and not board[at(r+2*dr,c)]: yield [src,at(r+2*dr,c)]
            for dc in (-1,1):
                cc=c+dc
                if not inside(rr,cc): continue
                dest=at(rr,cc)
                capture=board[dest]
                ep=dest==state['ep'] and not capture and board[at(r,cc)]==('p' if side==1 else 'P')
                if (capture and owner(capture)==3-side and capture.lower()!='k') or ep:
                    if rr in (0,7):
                        for promo in PROMOTIONS: yield [src,dest,promo]
                    else: yield [src,dest]
        elif kind in ('n','k'):
            for dr,dc in KNIGHT if kind=='n' else ORTH+DIAG:
                rr,cc=r+dr,c+dc
                if inside(rr,cc):
                    dest=at(rr,cc); target=board[dest]
                    if owner(target)!=side and target.lower()!='k': yield [src,dest]
            if kind=='k' and src==(60 if side==1 else 4) and not attacked(board,src,3-side):
                for right,rook_delta,path,transit in [('K',3,(1,2),(1,2)),('Q',-4,(-1,-2,-3),(-1,-2))]:
                    symbol=right if side==1 else right.lower()
                    if symbol not in state['rights'] or board[src+rook_delta]!=('R' if side==1 else 'r'): continue
                    if any(board[src+d] for d in path): continue
                    # Vacate the king's starting square when checking the transit square.
                    temp=board[:]; temp[src]=''; temp[src+transit[0]]=p
                    if attacked(temp,src+transit[0],3-side): continue
                    yield [src,src+transit[1]]
        else:
            for dr,dc in (ORTH if kind=='r' else DIAG if kind=='b' else ORTH+DIAG):
                rr,cc=r+dr,c+dc
                while inside(rr,cc):
                    dest=at(rr,cc); target=board[dest]
                    if owner(target)==side or target.lower()=='k': break
                    yield [src,dest]
                    if target: break
                    rr,cc=rr+dr,cc+dc


def raw_apply(state,move):
    board=state['board'][:]; src,dest=move[:2]; p=board[src]; side=state['turn']; kind=p.lower()
    capture=board[dest]; rights=state['rights']; ep=None
    board[src]=''
    if kind=='p':
        if dest==state['ep'] and not capture and src%8!=dest%8:
            victim=dest+(8 if side==1 else -8); capture=board[victim]; board[victim]=''
        if abs(src-dest)==16: ep=(src+dest)//2
    if kind=='k':
        rights=''.join(x for x in rights if x not in ('KQ' if side==1 else 'kq'))
        if abs(dest-src)==2:
            rook_src=src+3 if dest>src else src-4; rook_dest=src+1 if dest>src else src-1
            board[rook_dest]=board[rook_src]; board[rook_src]=''
    for pos,right in [(0,'q'),(7,'k'),(56,'Q'),(63,'K')]:
        if src==pos or dest==pos: rights=rights.replace(right,'')
    board[dest]=(move[2].upper() if side==1 else move[2]) if len(move)==3 else p
    return dict(board=board,turn=3-side,rights=rights,ep=ep,
                halfmove=0 if kind=='p' or capture else state['halfmove']+1,last=move)


def legal(state):
    return [move for move in pseudo(state) if not checked(raw_apply(state,move),state['turn'])]


def position_key(state):
    ep=state['ep']
    if ep is not None:
        ep=ep if any(m[1]==ep and state['board'][m[0]].lower()=='p' and m[0]%8!=ep%8 for m in legal(state)) else None
    return ''.join(p or '.' for p in state['board'])+'|'+str(state['turn'])+'|'+state['rights']+'|'+str(ep)


def play(state,move):
    if not valid_move(move) or move not in legal(state): raise ValueError('Coup interdit.')
    nxt=raw_apply(state,move); key=position_key(nxt)
    nxt['history']=state['history'].copy()
    nxt['history'][key]=nxt['history'].get(key,0)+1
    return nxt


def valid_move(m):
    return isinstance(m,list) and len(m) in (2,3) and all(type(i) is int and 0<=i<64 for i in m[:2]) and (len(m)==2 or (isinstance(m[2],str) and len(m[2])==1 and m[2] in PROMOTIONS))


def insufficient(board):
    nonk=[(i,p.lower()) for i,p in enumerate(board) if p and p.lower()!='k']
    if not nonk: return True
    if len(nonk)==1 and nonk[0][1] in ('b','n'): return True
    return all(p=='b' for _,p in nonk) and len({(i//8+i%8)%2 for i,_ in nonk})==1


def result(state):
    moves=legal(state)
    if not moves: return (3-state['turn'],'Échec et mat') if checked(state) else (0,'Pat')
    if insufficient(state['board']): return 0,'Matériel insuffisant'
    if state['halfmove']>=150: return 0,'Règle des 75 coups'
    if state['history'].get(position_key(state),0)>=5: return 0,'Cinq répétitions'
    return None,None


def claimable(state):
    return state['halfmove']>=100 or state['history'].get(position_key(state),0)>=3


def evaluate(state,side):
    board=state['board']; score=0
    for i,p in enumerate(board):
        if not p: continue
        r,c=divmod(i,8); typ=p.lower(); own=owner(p)
        centre=7-abs(r-3.5)-abs(c-3.5)
        bonus=0
        if typ in ('n','b'): bonus=8*centre
        elif typ=='p': bonus=4*centre+5*(6-r if own==1 else r-1)
        elif typ=='r': bonus=2*centre
        elif typ=='k': bonus=-3*centre
        score+=(VALUES[typ]+bonus)*(1 if own==side else -1)
    return score


def ai(state,level='normal'):
    side=state['turn']; moves=legal(state)
    if not moves: return None
    max_depth={'facile':1,'normal':2,'difficile':3}.get(level,2)
    # Hard time and node budgets keep the free web server responsive.
    deadline=time.monotonic()+.65
    nodes=0
    def ordered(st,items):
        b=st['board']; return sorted(items,key=lambda m:(10*VALUES[b[m[1]].lower()] if b[m[1]] else 0)-VALUES[b[m[0]].lower()]+(800 if len(m)==3 else 0),reverse=True)
    def search(st,depth,alpha,beta):
        nonlocal nodes
        nodes+=1
        if nodes>=8000 or time.monotonic()>deadline: raise TimeoutError
        lm=legal(st)
        if not lm:
            return (100000+depth if st['turn']!=side else -100000-depth) if checked(st) else 0
        if insufficient(st['board']) or st['halfmove']>=150: return 0
        if depth==0: return evaluate(st,side)
        maximize=st['turn']==side
        value=-math.inf if maximize else math.inf
        for mv in ordered(st,lm):
            v=search(raw_apply(st,mv),depth-1,alpha,beta)
            if maximize: value=max(value,v); alpha=max(alpha,value)
            else: value=min(value,v); beta=min(beta,value)
            if alpha>=beta: break
        return value
    best=ordered(state,moves)[0]
    for depth in range(1,max_depth+1):
        choice=best; value=-math.inf
        try:
            for mv in [best]+[m for m in ordered(state,moves) if m!=best]:
                val=search(raw_apply(state,mv),depth-1,value,math.inf)
                if val>value: choice,value=mv,val
        except TimeoutError: break
        best=choice
    return best
