"""Four original classic board games. Local and solo matches, server-validated moves."""
import copy
import hmac
import json
import re
import secrets
import time
from functools import lru_cache

from flask import abort, jsonify, render_template, request, session
from core import clean_pseudo, current_pseudo
from database import db_connection
from strategy_games import rate_limit

BOARD_PLUS_GAMES={
    'gomoku':dict(name='Gomoku',emoji='42',tag='Stratégie',description='Aligne cinq pierres sur un grand goban avant ton adversaire.'),
    'awale':dict(name='Awalé',emoji='43',tag='Stratégie',description='Sème et capture les graines sur un plateau traditionnel de douze cases.'),
    'backgammon':dict(name='Backgammon',emoji='44',tag='Stratégie',description='Fais traverser tes quinze pions au rythme des dés et sors-les avant ton adversaire.'),
    'moulin':dict(name='Moulin',emoji='45',tag='Stratégie',description='Aligne trois pions, capture ceux de ton adversaire et bloque ses mouvements.')
}
BOARD_PLUS_CONTENT={
    'gomoku':dict(headline='Cinq pierres pour gagner.',objective='Aligner au moins cinq pierres sur un goban de 15 × 15 cases.',rules=['Les noirs commencent.','Pose une pierre sur une intersection libre.','Cinq pierres consécutives ou plus gagnent. Un plateau plein sans alignement donne un nul.'],scoring='Les victoires sont comptées dans la rencontre.',tips=['Bloque une ligne ouverte de quatre pierres.','Crée plusieurs menaces.'],skills='Anticipation.'),
    'awale':dict(headline='Chaque graine compte.',objective='Capturer la majorité des 48 graines (variante Oware Abapa).',rules=['Sème une graine à la fois dans les cases suivantes, en sautant le trou de départ après un tour complet.','Si la dernière graine arrive chez l’adversaire avec deux ou trois graines, capture les cases successives en reculant tant qu’elles contiennent deux ou trois.','Il faut nourrir l’adversaire sans graines si possible. Une capture vidant tout son camp est annulée.','25 graines gagnent ; 24 partout donne un nul. Si aucun nourrissage est possible ou si la position se répète trois fois, les graines restantes sont attribuées à leur camp.'],scoring='Captures et victoires de la rencontre.',tips=['Anticipe la case où tombe la dernière graine.','Évite de laisser les cases adverses à une seule graine.'],skills='Calcul et stratégie.'),
    'backgammon':dict(headline='Deux dés, quinze pions.',objective='Sortir tous tes pions du plateau.',rules=['Les dés déterminent les déplacements. Un double donne quatre déplacements.','Un point occupé par au moins deux pions adverses est bloqué ; un pion seul peut être frappé et envoyé sur la barre.','Rentre d’abord tous tes pions de la barre. Utilise le maximum de dés possible, et le plus grand si un seul peut être utilisé.','Sors tes pions quand ils sont tous dans ton jan intérieur. Cette version joue les manches sans videau.'],scoring='Une victoire par manche.',tips=['Protège tes pions isolés.','Construis des points fermés.'],skills='Gestion du risque et tactique.'),
    'moulin':dict(headline='Trois pions créent un moulin.',objective='Réduire l’adversaire à deux pions ou le bloquer.',rules=['Place neuf pions à tour de rôle sur les intersections libres.','Ensuite, déplace un pion le long d’une ligne vers un point voisin libre. Avec trois pions restants, tu peux voler vers tout point libre.','Chaque nouveau moulin permet de prendre un pion adverse hors moulin, sauf si tous sont protégés.','Une répétition trois fois ou 50 coups sans prise après la phase de placement donnent un nul.'],scoring='Une victoire par manche.',tips=['Crée un double moulin.','Empêche l’adversaire de relier ses pions.'],skills='Anticipation et contrôle.')
}
DIRECTIONS=((1,0),(0,1),(1,1),(1,-1))
# 3 nested square rings: 0 NW,1 N,2 NE,3 E,4 SE,5 S,6 SW,7 W per ring.
MILLS=[tuple(r*8+i for i in triple) for r in range(3) for triple in ((0,1,2),(2,3,4),(4,5,6),(6,7,0))]+[(i,i+8,i+16) for i in (1,3,5,7)]
ADJ={i:{(i//8)*8+(i%8+1)%8,(i//8)*8+(i%8-1)%8} for i in range(24)}
for i in (1,3,5,7):
    ADJ[i].add(i+8);ADJ[i+8].update((i,i+16));ADJ[i+16].add(i+8)

def new(game):
    s=dict(turn=1,history={},last=None,reason=None,winner=None)
    if game=='gomoku': s['board']=[0]*225
    elif game=='awale': s.update(board=[4]*12,captures=[0,0])
    elif game=='moulin': s.update(board=[0]*24,reserve=[9,9],quiet=0)
    else:
        board=[0]*24
        for i,v in ((23,2),(12,5),(7,3),(5,5),(0,-2),(11,-5),(16,-3),(18,-5)):board[i]=v
        s.update(board=board,bar=[0,0],off=[0,0],dice=[],opening=True,phase='roll')
    s['history'][position_key(s)]=1
    return s


def position_key(s):
    return json.dumps([s['board'],s['turn'],s.get('reserve'),s.get('captures')],separators=(',',':'))


def gomoku_wins(board,pos,side):
    r,c=divmod(pos,15)
    for dr,dc in DIRECTIONS:
        length=1
        for k in (-1,1):
            rr,cc=r+dr*k,c+dc*k
            while 0<=rr<15 and 0<=cc<15 and board[rr*15+cc]==side:
                length+=1;rr+=dr*k;cc+=dc*k
        if length>=5:return True
    return False


def awale_side(side):
    return range(6) if side==1 else range(6,12)


def sow(board,src,side):
    b=board[:];seeds=b[src];b[src]=0;dst=src
    while seeds:
        dst=(dst+1)%12
        if dst==src:continue
        b[dst]+=1;seeds-=1
    opp=awale_side(3-side);captured=[];p=dst
    while p in opp and b[p] in (2,3):
        captured.append(p);p=(p-1)%12
    amount=sum(b[p] for p in captured)
    if amount==sum(b[p] for p in opp):
        captured=[];amount=0
    for p in captured:b[p]=0
    return b,amount


def awale_legal(s):
    side=s['turn']; b=s['board'];opp=awale_side(3-side)
    return [[i] for i in awale_side(side) if b[i] and (any(b[p] for p in opp) or any(sow(b,i,side)[0][p] for p in opp))]


def in_mill(board,i,side): return any(i in mill and all(board[p]==side for p in mill) for mill in MILLS)


def morris_legal(s):
    b=s['board'];t=s['turn'];ours=[i for i,p in enumerate(b) if p==t];empty=[i for i,p in enumerate(b) if not p]
    if s['reserve'][t-1]>0: base=[[-1,j] for j in empty]
    elif len(ours)<3:return []
    else:base=[[i,j] for i in ours for j in empty if len(ours)==3 or j in ADJ[i]]
    moves=[]
    for src,dst in base:
        b2=b[:]
        if src>=0:b2[src]=0
        b2[dst]=t
        if in_mill(b2,dst,t):
            enemies=[i for i,p in enumerate(b2) if p==3-t]
            removable=[i for i in enemies if not in_mill(b2,i,3-t)] or enemies
            if removable:
                moves.extend([src,dst,i] for i in removable);continue
        moves.append([src,dst])
    return moves


def sign(side): return 1 if side==1 else -1


def bg_single(board,bar,off,side,die):
    sg=sign(side); moves=[]
    if bar[side-1]:
        dst=24-die if side==1 else die-1
        if board[dst]*sg>=-1:return [(-1,dst,die)]
        return []
    home=range(6) if side==1 else range(18,24)
    can_bear=all(not (p*sg>0 and i not in home) for i,p in enumerate(board))
    for src,p in enumerate(board):
        if p*sg<=0:continue
        dst=src-sg*die
        if 0<=dst<24:
            if board[dst]*sg>=-1:moves.append((src,dst,die))
        elif can_bear:
            exact=(dst==-1 if side==1 else dst==24)
            farther=any(board[i]*sg>0 for i in (range(src+1,6) if side==1 else range(18,src)))
            if exact or not farther:moves.append((src,24,die))
    return moves


def bg_apply(board,bar,off,side,move):
    board=list(board);bar=list(bar);off=list(off);sg=sign(side);src,dst,die=move
    if src==-1:bar[side-1]-=1
    else:board[src]-=sg
    if dst==24:off[side-1]+=1
    else:
        if board[dst]==-sg:
            board[dst]=0;bar[2-side]+=1
        board[dst]+=sg
    return tuple(board),tuple(bar),tuple(off)


def bg_legal(s):
    if s['phase']!='move':return []
    side=s['turn']; board=tuple(s['board']);bar=tuple(s['bar']);off=tuple(s['off']);dice=tuple(sorted(s['dice']))
    @lru_cache(maxsize=30000)
    def count(b,br,of,ds):
        best=0
        for d in set(ds):
            rem=list(ds);rem.remove(d)
            for m in bg_single(b,br,of,side,d):
                nb,nbr,nof=bg_apply(b,br,of,side,m)
                best=max(best,1+count(nb,nbr,nof,tuple(rem)))
        return best
    choices=[]
    max_count=count(board,bar,off,dice)
    for d in set(dice):
        rem=list(dice);rem.remove(d)
        for m in bg_single(board,bar,off,side,d):
            nb,nbr,nof=bg_apply(board,bar,off,side,m)
            if 1+count(nb,nbr,nof,tuple(rem))==max_count:choices.append(m)
    if max_count==1 and choices:
        high=max(m[2] for m in choices);choices=[m for m in choices if m[2]==high]
    return [list(m) for m in choices]


def bg_roll(s):
    if s['phase']!='roll' or s['winner'] is not None:raise ValueError('Attends ton prochain tour.')
    a,b=secrets.randbelow(6)+1,secrets.randbelow(6)+1
    if s['opening']:
        while a==b:b=secrets.randbelow(6)+1
        s['turn']=1 if a>b else 2;s['opening']=False
    s['dice']=[a]*4 if a==b else [a,b]
    s['phase']='move';s['last']=None
    if not bg_legal(s):
        s.update(turn=3-s['turn'],phase='roll',dice=[],notice='Aucun déplacement possible')


def legal(game,s):
    if s['winner'] is not None:return []
    if game=='gomoku':return [[i] for i,p in enumerate(s['board']) if not p]
    if game=='awale':return awale_legal(s)
    if game=='moulin':return morris_legal(s)
    return bg_legal(s)


def end(s,winner,reason):s.update(winner=winner,reason=reason)


def awale_finish(s):
    for side in (1,2):
        s['captures'][side-1]+=sum(s['board'][i] for i in awale_side(side))
    s['board']=[0]*12
    a,b=s['captures'];end(s,1 if a>b else 2 if b>a else 0,'Récolte finale')


def apply(game,s,move):
    if not isinstance(move,list) or not 1<=len(move)<=3 or any(type(i) is not int for i in move) or move not in legal(game,s):
        raise ValueError('Coup interdit.')
    t=s['turn']; b=s['board'];s['last']=move;s.pop('notice',None)
    if game=='gomoku':
        b[move[0]]=t
        if gomoku_wins(b,move[0],t):end(s,t,'Cinq pierres alignées')
        elif all(b):end(s,0,'Plateau complet')
    elif game=='awale':
        s['board'],amount=sow(b,move[0],t);s['captures'][t-1]+=amount
        if s['captures'][t-1]>=25:end(s,t,'Majorité de graines')
        elif s['captures']==[24,24]:end(s,0,'24 graines chacun')
    elif game=='moulin':
        src,dst=move[:2]
        if src==-1:s['reserve'][t-1]-=1
        else:b[src]=0
        b[dst]=t
        if len(move)==3:b[move[2]]=0;s['quiet']=0
        elif not any(s['reserve']):s['quiet']+=1
    else:
        nb,br,of=bg_apply(b,s['bar'],s['off'],t,move)
        s.update(board=list(nb),bar=list(br),off=list(of))
        s['dice'].remove(move[2])
        if s['off'][t-1]==15:end(s,t,'Tous les pions sortis')
        elif not s['dice'] or not bg_legal(s):
            s.update(turn=3-t,phase='roll',dice=[])
        return
    if s['winner'] is not None:return
    s['turn']=3-t
    if game=='awale' and not legal(game,s):awale_finish(s);return
    if game=='moulin' and not legal(game,s):end(s,t,'Adversaire bloqué ou réduit à deux pions');return
    if game in ('awale','moulin'):
        k=position_key(s);s['history'][k]=s['history'].get(k,0)+1
        if s['history'][k]>=3:
            if game=='awale':awale_finish(s)
            else:end(s,0,'Trois répétitions')
        elif game=='moulin' and s['quiet']>=50:end(s,0,'50 coups sans prise')


def gomoku_score(board,pos,side):
    r,c=divmod(pos,15); score=0
    for dr,dc in DIRECTIONS:
        n=1;open_ends=0
        for k in (-1,1):
            rr,cc=r+dr*k,c+dc*k
            while 0<=rr<15 and 0<=cc<15 and board[rr*15+cc]==side:
                n+=1;rr+=dr*k;cc+=dc*k
            if 0<=rr<15 and 0<=cc<15 and not board[rr*15+cc]:open_ends+=1
        score+=(100000 if n>=5 else (1,3,12,100,1500)[n]*(1 if open_ends==1 else 4 if open_ends==2 else 0))
    return score


def bot(game,s):
    t=s['turn'];b=s['board'];moves=legal(game,s)
    if not moves:return None
    if game=='gomoku':
        return max(moves,key=lambda m:1.15*gomoku_score(b,m[0],t)+gomoku_score(b,m[0],3-t)-.1*(abs(m[0]//15-7)+abs(m[0]%15-7)))
    if game=='awale':
        def score(m):
            nb,gain=sow(b,m[0],t)
            opp=3-t; nxt=dict(board=nb,turn=opp)
            threat=max((sow(nb,mv[0],opp)[1] for mv in awale_legal(nxt)),default=0)
            return 5*gain-4*threat+.03*nb[m[0]]
        return max(moves,key=score)
    if game=='moulin':
        def score(m):
            nb=b[:]
            if m[0]>=0:nb[m[0]]=0
            nb[m[1]]=t
            if len(m)==3:nb[m[2]]=0
            own=sum(1 for mill in MILLS if sum(nb[i]==t for i in mill)==2 and any(nb[i]==0 for i in mill))
            opp=sum(1 for mill in MILLS if sum(nb[i]==3-t for i in mill)==2 and any(nb[i]==0 for i in mill))
            return (20 if len(m)==3 else 0)+3*own-4*opp+.5*len(ADJ[m[1]])
        return max(moves,key=score)
    sg=sign(t)
    def score(m):
        nb,br,of=bg_apply(b,s['bar'],s['off'],t,m)
        return 12*(of[t-1]-s['off'][t-1])+10*(br[2-t]-s['bar'][2-t])+2*sum(v*sg>=2 for v in nb)-sum(v*sg==1 for v in nb)+m[2]*.2
    return max(moves,key=score)


def auto_bot(game,s,motion_frames=None):
    # At most four dice moves plus new turn; no bot can monopolize a worker.
    for _ in range(8):
        if s['winner'] is not None or s['turn']!=2:return
        if game=='backgammon' and s['phase']=='roll':
            if motion_frames is not None: motion_frames.append(copy.deepcopy({k:v for k,v in s.items() if k!='history'}))
            bg_roll(s)
        else:
            mv=bot(game,s)
            if mv is None:return
            if motion_frames is not None: motion_frames.append(copy.deepcopy({k:v for k,v in s.items() if k!='history'}))
            apply(game,s,mv)


def identity():
    if session.get('handle'):return 'account:'+session['handle']
    if 'board_plus_identity' not in session:session['board_plus_identity']=secrets.token_urlsafe(24)
    return 'guest:'+session['board_plus_identity']


def register_board_plus(app):
    @app.get('/arcade/board-plus/<game>')
    def board_plus_game(game):
        if game not in BOARD_PLUS_GAMES:abort(404)
        if 'board_plus_token' not in session:session['board_plus_token']=secrets.token_urlsafe(24)
        identity()
        return render_template('board_games_plus.html',game=game,meta=BOARD_PLUS_GAMES[game],rules=BOARD_PLUS_CONTENT[game]['rules'],pseudo=current_pseudo(),token=session['board_plus_token'],resume=session.get('board_plus_'+game,''))

    @app.route('/api/board-plus/<game>',methods=['GET','POST'])
    def board_plus_api(game):
        if game not in BOARD_PLUS_GAMES:abort(404)
        def output(room,code,motion_frames=None):
            s=room['state']
            return jsonify(motion_frames=motion_frames or [],state={k:v for k,v in s.items() if k!='history'},legal=legal(game,s),mode=room['mode'],wins=room['wins'],revision=room['revision'],code=code)
        if request.method=='GET':
            if not session.get('handle') and not session.get('board_plus_identity'):abort(404)
            key=identity();code=request.args.get('code','')
            if not re.fullmatch(r'[0-9a-f]{32}',code):abort(404)
            with db_connection() as conn:
                row=conn.execute('SELECT state,expires_at FROM strategy_rooms WHERE code=?',(code,)).fetchone()
                room=json.loads(row['state']) if row and row['expires_at']>time.time() else None
                if not room or room.get('owner')!=key or room.get('game')!=game:abort(404)
                return output(room,code)
        expected=session.get('board_plus_token','');token=request.headers.get('X-Board-Plus-Token','')
        if not expected or not hmac.compare_digest(expected.encode(),token.encode()):abort(403)
        key=identity();data=request.get_json(silent=True)
        if not isinstance(data,dict):abort(400)
        action=data.get('action')
        if not isinstance(action,str):abort(400)
        with db_connection() as conn:
            limited_ip=rate_limit(conn,'boardplus-ip|'+str(request.remote_addr),180)
            limited_id=rate_limit(conn,'boardplus-id|'+key,90)
            if limited_ip or limited_id:return jsonify(error='Trop de tentatives. Réessaie bientôt.'),429
        if action=='create':
            mode=data.get('mode')
            if mode not in ('solo','local'):abort(400)
            room=dict(owner=key,game=game,mode=mode,state=new(game),wins=[0,0],revision=1)
            code=secrets.token_hex(16)
            with db_connection() as conn:
                conn.execute('DELETE FROM strategy_rooms WHERE expires_at<=?',(int(time.time()),))
                conn.execute('INSERT INTO strategy_rooms(code,state,expires_at) VALUES(?,?,?)',(code,json.dumps(room),int(time.time())+28800))
            session['board_plus_'+game]=code
            return output(room,code)
        if action not in ('move','roll','rematch'):abort(400)
        code=data.get('code')
        if not isinstance(code,str) or not re.fullmatch(r'[0-9a-f]{32}',code):abort(400)
        with db_connection() as conn:
            if not conn.postgres:conn.execute('BEGIN IMMEDIATE')
            row=conn.execute('SELECT state,expires_at FROM strategy_rooms WHERE code=?'+(' FOR UPDATE' if conn.postgres else ''),(code,)).fetchone()
            room=json.loads(row['state']) if row and row['expires_at']>time.time() else None
            if not room or room.get('owner')!=key or room.get('game')!=game:abort(404)
            if type(data.get('revision')) is not int or data['revision']!=room['revision']:return jsonify(error='Partie actualisée.'),409
            s=room['state'];motion_frames=[]
            if action=='rematch':
                if s['winner'] is None:abort(409)
                room['state']=new(game)
            else:
                if s['winner'] is not None or (room['mode']=='solo' and s['turn']!=1):abort(409)
                try:
                    if action=='roll':
                        if game!='backgammon':abort(400)
                        bg_roll(s)
                    else:apply(game,s,data.get('move'))
                except ValueError as ex:return jsonify(error=str(ex)),400
                if room['mode']=='solo':auto_bot(game,s,motion_frames)
                if s['winner'] in (1,2):room['wins'][s['winner']-1]+=1
            room['revision']+=1
            conn.execute('UPDATE strategy_rooms SET state=?,expires_at=? WHERE code=?',(json.dumps(room),int(time.time())+28800,code))
            return output(room,code,motion_frames)

    @app.after_request
    def boardplus_private(response):
        if request.endpoint in ('board_plus_game','board_plus_api'):
            response.headers['Cache-Control']='private,no-store';response.headers['X-Robots-Tag']='noindex,nofollow'
        return response
