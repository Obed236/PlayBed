"""Six classic abstract games, with original server-side rules."""
from collections import deque
import heapq
import copy
import hmac
import json
import re
import secrets
import time
from flask import abort, jsonify, render_template, request, session
from core import current_pseudo
from database import db_connection
from strategy_games import rate_limit

ABSTRACT_GAMES={
 'go':dict(name='Go',emoji='46',tag='Stratégie',description='Capture des groupes et construis ton territoire sur un goban de 9 × 9.'),
 'hex':dict(name='Hex',emoji='47',tag='Stratégie',description='Relie les deux côtés de ta couleur sur un plateau hexagonal.'),
 'dames-chinoises':dict(name='Dames chinoises',emoji='48',tag='Stratégie',description='Traverse l’étoile par bonds pour remplir le camp adverse.'),
 'renard-poules':dict(name='Renard et poules',emoji='49',tag='Stratégie',description='Treize poules tentent de piéger un renard qui bondit pour les capturer.'),
 'lignes-action':dict(name='Lignes d’action',emoji='50',tag='Stratégie',description='Rassemble toutes tes pièces en un seul groupe sur le damier.'),
 'ataxx':dict(name='Ataxx',emoji='51',tag='Stratégie',description='Clone tes pièces et retourne celles de ton adversaire pour dominer le plateau.')
}
RULES={
 'go':['Les noirs commencent. Pose une pierre sur une intersection libre.','Capture tout groupe adverse sans liberté. Le suicide et la répétition d’une position antérieure sont interdits (superko positionnel).','Deux passes consécutives terminent la partie. Le score d’aire compte les pierres présentes et les régions vides entourées par une seule couleur ; les blancs ont 6,5 points de komi. Capture les pierres mortes avant de passer (sans phase de retrait manuel).'],
 'hex':['Les joueurs posent une pierre à tour de rôle sur une case libre.','Les noirs relient le haut au bas, les blancs la gauche à la droite.','Une chaîne de voisins partageant un côté suffit. Pas de prise, pas d’échange de couleurs.'],
 'dames-chinoises':['Deux camps opposés de dix billes sur une étoile de 121 trous.','Déplace une bille vers un voisin libre ou enchaîne des sauts par-dessus des billes de n’importe quelle couleur.','Aucune capture. Tu peux interrompre un saut à toute case d’arrivée légale. Le premier à remplir le camp opposé gagne. Les camps inutilisés sont jouables.'],
 'renard-poules':['Variante orthogonale sur une croix de 33 cases : un renard noir contre treize poules blanches.','Le renard se déplace dans toutes les directions orthogonales et peut sauter une poule vers une case libre pour la capturer (une prise facultative par tour).','Les poules avancent vers le haut ou se déplacent latéralement, jamais en arrière.','Les poules gagnent en bloquant le renard ; le renard gagne en réduisant le troupeau à quatre poules ou en bloquant tout mouvement des poules.'],
 'lignes-action':['Les noirs commencent. Choisis une ligne horizontale, verticale ou diagonale.','Déplace-toi d’un nombre de cases égal au nombre total de pièces présentes sur cette ligne.','Tu peux franchir tes propres pièces, mais pas les adverses. À l’arrivée, capture une pièce adverse ou occupe une case libre.','Le premier à connecter toutes ses pièces par les côtés ou les coins gagne. Si les deux groupes sont connectés simultanément, le joueur qui vient de jouer gagne.'],
 'ataxx':['Les noirs commencent aux coins opposés.','Choisis une pièce puis une case libre : distance 1 pour cloner, distance 2 pour sauter.','Toutes les pièces adverses adjacentes à l’arrivée deviennent tiennes.','Un joueur sans coup passe automatiquement. Le plateau plein ou une absence de coups des deux côtés termine la partie, à la majorité.']
}
ABSTRACT_CONTENT={slug:dict(headline=meta['description'],objective=meta['description'],rules=RULES[slug],scoring='Les victoires sont comptées dans la rencontre.',tips=['Anticipe la réponse adverse.','Prépare plusieurs possibilités.'],skills='Raisonnement et stratégie.') for slug,meta in ABSTRACT_GAMES.items()}
ORTH=((1,0),(-1,0),(0,1),(0,-1))
EIGHT=ORTH+((1,1),(1,-1),(-1,1),(-1,-1))
HEX=((1,0),(-1,0),(0,1),(0,-1),(-1,1),(1,-1))
STAR_ROWS=(1,2,3,4,13,12,11,10,9,10,11,12,13,4,3,2,1)
STAR=tuple((r,12-(n-1)+2*i) for r,n in enumerate(STAR_ROWS) for i in range(n))
STAR_INDEX={p:i for i,p in enumerate(STAR)}
STAR_DIRS=((0,2),(0,-2),(1,1),(1,-1),(-1,1),(-1,-1))
STAR_CAMP={1:{i for i,(r,c) in enumerate(STAR) if r>=13},2:{i for i,(r,c) in enumerate(STAR) if r<=3}}
CROSS=tuple((r,c) for r in range(7) for c in range(7) if r in (2,3,4) or c in (2,3,4))
CROSS_INDEX={p:i for i,p in enumerate(CROSS)}
SIZE={'go':9,'hex':9,'lignes-action':8,'ataxx':7}

def key(s):return ''.join(str(v) for v in s['board'])

def position_key(s):return key(s)+str(s['turn'])

def new(game):
    b=[0]*(SIZE[game]**2 if game in SIZE else len(STAR) if game=='dames-chinoises' else len(CROSS))
    s=dict(board=b,turn=1,last=None,winner=None,reason=None,history={},passes=0,score=None)
    if game=='go':s['history'][key(s)]=1
    elif game=='dames-chinoises':
        for side in (1,2):
            for i in STAR_CAMP[side]:b[i]=side
    elif game=='renard-poules':
        b[CROSS_INDEX[(3,3)]]=1
        for i,(r,c) in enumerate(CROSS):
            if r>=4:b[i]=2
    elif game=='lignes-action':
        for i in range(1,7):b[i]=b[56+i]=1;b[i*8]=b[i*8+7]=2
    elif game=='ataxx':b[0]=b[48]=1;b[6]=b[42]=2
    if game!='go':s['history'][position_key(s)]=1
    return s


def neighbors(pos,size,dirs=ORTH):
    r,c=divmod(pos,size)
    return [rr*size+cc for dr,dc in dirs if 0<=(rr:=r+dr)<size and 0<=(cc:=c+dc)<size]


def group(board,src,size,dirs=ORTH):
    side=board[src];seen={src};stack=[src]
    while stack:
        i=stack.pop()
        for j in neighbors(i,size,dirs):
            if board[j]==side and j not in seen:seen.add(j);stack.append(j)
    return seen


def liberties(board,stones,size=9):
    return {j for i in stones for j in neighbors(i,size) if not board[j]}


def go_place(s,i):
    b=s['board'][:];t=s['turn']
    if b[i]:return None
    b[i]=t
    for j in neighbors(i,9):
        if b[j]==3-t:
            stones=group(b,j,9)
            if not liberties(b,stones):
                for p in stones:b[p]=0
    if not liberties(b,group(b,i,9)):return None
    k=''.join(str(v) for v in b)
    if k in s['history']:return None
    return b


def go_score(b):
    scores=[float(b.count(1)),float(b.count(2))+6.5];seen=set()
    for i,p in enumerate(b):
        if p or i in seen:continue
        region=group(b,i,9);seen.update(region)
        borders={b[j] for pos in region for j in neighbors(pos,9) if b[j]}
        if len(borders)==1:scores[next(iter(borders))-1]+=len(region)
    return scores


def hex_connected(b,t):
    n=9
    start=[i for i in range(n) if b[i]==t] if t==1 else [i*n for i in range(n) if b[i*n]==t]
    seen=set(start);stack=start[:]
    while stack:
        i=stack.pop()
        if (i//n==n-1 if t==1 else i%n==n-1):return True
        for j in neighbors(i,n,HEX):
            if b[j]==t and j not in seen:seen.add(j);stack.append(j)
    return False


def hex_distance(b,t):
    n=9;dist={};pq=[]
    for i in (range(n) if t==1 else [i*n for i in range(n)]):
        if b[i]!=3-t:
            cost=int(not b[i]);dist[i]=cost;heapq.heappush(pq,(cost,i))
    while pq:
        cost,i=heapq.heappop(pq)
        if dist[i]!=cost:continue
        if (i//n==n-1 if t==1 else i%n==n-1):return cost
        for j in neighbors(i,n,HEX):
            if b[j]==3-t:continue
            val=cost+int(not b[j])
            if val<dist.get(j,100):dist[j]=val;heapq.heappush(pq,(val,j))
    return 100


def chinese_moves(s):
    b=s['board'];t=s['turn'];moves=set()
    for src,p in enumerate(b):
        if p!=t:continue
        r,c=STAR[src]
        for dr,dc in STAR_DIRS:
            dst=STAR_INDEX.get((r+dr,c+dc))
            if dst is not None and not b[dst]:moves.add((src,dst))
        seen={src};stack=[src]
        while stack:
            i=stack.pop();rr,cc=STAR[i]
            for dr,dc in STAR_DIRS:
                over=STAR_INDEX.get((rr+dr,cc+dc));dst=STAR_INDEX.get((rr+2*dr,cc+2*dc))
                if over is None or dst is None or dst in seen:continue
                if b[over] and over!=src and not b[dst]:
                    seen.add(dst);stack.append(dst);moves.add((src,dst))
    return [list(m) for m in sorted(moves)]


def fox_moves(s):
    b=s['board'];t=s['turn'];moves=[]
    for src,p in enumerate(b):
        if p!=t:continue
        r,c=CROSS[src]
        for dr,dc in ORTH:
            if t==2 and dr>0:continue
            dst=CROSS_INDEX.get((r+dr,c+dc))
            if dst is None:continue
            if not b[dst]:moves.append([src,dst])
            elif t==1 and b[dst]==2:
                end=CROSS_INDEX.get((r+2*dr,c+2*dc))
                if end is not None and not b[end]:moves.append([src,end])
    return moves


def loa_moves(s):
    b=s['board'];t=s['turn'];moves=[]
    for src,p in enumerate(b):
        if p!=t:continue
        r,c=divmod(src,8)
        for dr,dc in EIGHT:
            count=1
            for sign in (-1,1):
                rr,cc=r+dr*sign,c+dc*sign
                while 0<=rr<8 and 0<=cc<8:
                    count+=bool(b[rr*8+cc]);rr+=dr*sign;cc+=dc*sign
            rr,cc=r+count*dr,c+count*dc
            if not 0<=rr<8 or not 0<=cc<8:continue
            dest=rr*8+cc
            if b[dest]==t:continue
            if any(b[(r+k*dr)*8+c+k*dc]==3-t for k in range(1,count)):continue
            moves.append([src,dest])
    return moves


def connected(b,t):
    own=[i for i,p in enumerate(b) if p==t]
    return bool(own) and len(group(b,own[0],8,EIGHT))==len(own)


def ataxx_moves(s):
    b=s['board'];t=s['turn'];moves=[]
    for src,p in enumerate(b):
        if p!=t:continue
        r,c=divmod(src,7)
        for rr in range(max(0,r-2),min(7,r+3)):
            for cc in range(max(0,c-2),min(7,c+3)):
                dst=rr*7+cc
                if not b[dst]:moves.append([src,dst])
    return moves


def legal(game,s):
    if s['winner'] is not None:return []
    b=s['board']
    if game=='go':return [[i] for i,p in enumerate(b) if not p and go_place(s,i) is not None]+[[-1]]
    if game=='hex':return [[i] for i,p in enumerate(b) if not p]
    if game=='dames-chinoises':return chinese_moves(s)
    if game=='renard-poules':return fox_moves(s)
    if game=='lignes-action':return loa_moves(s)
    return ataxx_moves(s)


def end(s,winner,reason):s.update(winner=winner,reason=reason)


def majority(s,reason):
    a,b=s['board'].count(1),s['board'].count(2);s['score']=[a,b];end(s,1 if a>b else 2 if b>a else 0,reason)


def move_board(game,b,t,m):
    b=b[:];src,dst=m
    if game=='ataxx':
        r,c=divmod(src,7);rr,cc=divmod(dst,7)
        if max(abs(r-rr),abs(c-cc))==2:b[src]=0
        b[dst]=t
        for i in neighbors(dst,7,EIGHT):
            if b[i]==3-t:b[i]=t
    else:
        b[src]=0;b[dst]=t
        if game=='renard-poules' and t==1:
            r,c=CROSS[src];rr,cc=CROSS[dst]
            if abs(r-rr)+abs(c-cc)==2:b[CROSS_INDEX[((r+rr)//2,(c+cc)//2)]]=0
    return b


def apply(game,s,m):
    if not isinstance(m,list) or not 1<=len(m)<=2 or any(type(i) is not int for i in m) or m not in legal(game,s):raise ValueError('Coup interdit.')
    t=s['turn'];b=s['board'];s['last']=m;s.pop('notice',None)
    if game=='go':
        if m==[-1]:
            s['passes']+=1
            if s['passes']==2:
                points=go_score(b);s['score']=points;end(s,1 if points[0]>points[1] else 2,'Deux passes, score d’aire')
        else:
            s['board']=go_place(s,m[0]);s['history'][key(s)]=1;s['passes']=0
    elif game=='hex':
        b[m[0]]=t
        if hex_connected(b,t):end(s,t,'Chaîne entre les deux bords')
    else:
        b=move_board(game,b,t,m);s['board']=b
        if game=='dames-chinoises' and all(b[i]==t for i in STAR_CAMP[3-t]):end(s,t,'Camp opposé rempli')
        elif game=='renard-poules' and b.count(2)<=4:end(s,1,'Troupeau réduit à quatre poules')
        elif game=='lignes-action':
            if connected(b,t):end(s,t,'Toutes les pièces connectées')
            elif connected(b,3-t):end(s,3-t,'Toutes les pièces connectées')
            elif not b.count(3-t):end(s,t,'Adversaire sans pièce')
        elif game=='ataxx' and (not b.count(3-t) or all(b)):majority(s,'Majorité de pièces')
    if s['winner'] is not None:return
    s['turn']=3-t
    if game in ('renard-poules','dames-chinoises','ataxx','lignes-action') and not legal(game,s):
        if game=='renard-poules':end(s,t,'Adversaire bloqué');return
        s['turn']=t;s['notice']='L’adversaire passe son tour'
        if not legal(game,s):
            if game=='ataxx':majority(s,'Plus de déplacement')
            else:end(s,0,'Aucun déplacement')
            return
    if game!='go' and game!='hex':
        k=position_key(s);s['history'][k]=s['history'].get(k,0)+1
        if s['history'][k]>=3:end(s,0,'Trois répétitions')


def bot(game,s):
    moves=legal(game,s);b=s['board'];t=s['turn']
    if not moves:return None
    if game=='go':
        placements=[m for m in moves if m!=[-1]]
        if not placements:return [-1]
        def score(m):
            i=m[0];nb=go_place(s,i);g=group(nb,i,9)
            captured=b.count(3-t)-nb.count(3-t)
            adjacent=neighbors(i,9);own=sum(b[j]==t for j in adjacent);enemy=sum(b[j]==3-t for j in adjacent)
            # Avoid filling an eye unless it captures and favour open, connected space.
            if not captured and own==len(adjacent):return -50
            r,c=divmod(i,9)
            return captured*14+min(5,len(liberties(nb,g)))*1.5+enemy*2+own*.5-.4*(abs(r-4)+abs(c-4))
        best=max(placements,key=score)
        if score(best)<0 or (sum(bool(p) for p in b)>=62 and not any(b[j]==3-t for j in neighbors(best[0],9))):return [-1]
        return best
    if game=='hex':
        def score(m):
            b2=b[:];b2[m[0]]=t
            if hex_connected(b2,t):return 1000
            return 5*hex_distance(b2,3-t)-6*hex_distance(b2,t)-.1*(abs(m[0]//9-4)+abs(m[0]%9-4))
        return max(moves,key=score)
    if game=='dames-chinoises':
        direction=-1 if t==1 else 1
        def score(m):
            src,dst=m;r,c=STAR[src];rr,cc=STAR[dst]
            target=STAR_CAMP[3-t]
            return direction*(rr-r)*3+(15 if dst in target and src not in target else -12 if src in target and dst not in target else 0)-.14*abs(cc-12)+.15*abs(rr-r)
        return max(moves,key=score)
    if game=='renard-poules':
        def score(m):
            nb=move_board(game,b,t,m)
            fox=nb.index(1);r,c=CROSS[fox];enemy=fox_moves(dict(board=nb,turn=1))
            if t==1:
                return 30*(b.count(2)-nb.count(2))+len(enemy)-.2*sum(abs(r-CROSS[i][0])+abs(c-CROSS[i][1]) for i,p in enumerate(nb) if p==2)
            if not enemy:return 10000
            captures=sum(abs(CROSS[mv[0]][0]-CROSS[mv[1]][0])+abs(CROSS[mv[0]][1]-CROSS[mv[1]][1])==2 for mv in enemy)
            return -5*captures-len(enemy)-.3*sum(abs(r-CROSS[i][0])+abs(c-CROSS[i][1]) for i,p in enumerate(nb) if p==2)
        return max(moves,key=score)
    if game=='lignes-action':
        def score(m):
            nb=move_board(game,b,t,m)
            if connected(nb,t):return 10000
            if connected(nb,3-t):return -10000
            ours=[i for i,p in enumerate(nb) if p==t]
            largest=max(len(group(nb,i,8,EIGHT)) for i in ours)
            avg_r=sum(i//8 for i in ours)/len(ours);avg_c=sum(i%8 for i in ours)/len(ours)
            spread=sum(abs(i//8-avg_r)+abs(i%8-avg_c) for i in ours)
            return 8*largest-spread
        return max(moves,key=score)
    def score(m):
        nb=move_board(game,b,t,m)
        return 3*(nb.count(t)-b.count(t))+2*(b.count(3-t)-nb.count(3-t))-.3*len(ataxx_moves(dict(board=nb,turn=3-t)))
    return max(moves,key=score)


def auto_bot(game,s,motion_frames=None):
    # A pass may allow another robot turn. Bound work; rare long sequences
    # are continued via an explicit next-step action.
    for _ in range(6):
        if s['winner'] is not None or s['turn']!=2:return
        m=bot(game,s)
        if m is None:return
        if motion_frames is not None: motion_frames.append(copy.deepcopy({k:v for k,v in s.items() if k!='history'}))
        apply(game,s,m)


def identity():
    if session.get('handle'):return 'account:'+session['handle']
    if 'abstract_identity' not in session:session['abstract_identity']=secrets.token_urlsafe(24)
    return 'guest:'+session['abstract_identity']


def register_abstract_games(app):
    @app.get('/arcade/abstract/<game>')
    def abstract_game(game):
        if game not in ABSTRACT_GAMES:abort(404)
        if 'abstract_token' not in session:session['abstract_token']=secrets.token_urlsafe(24)
        identity()
        points=STAR if game=='dames-chinoises' else CROSS if game=='renard-poules' else []
        return render_template('abstract_game.html',game=game,meta=ABSTRACT_GAMES[game],rules=RULES[game],points=points,pseudo=current_pseudo(),token=session['abstract_token'],resume=session.get('abstract_'+game,''))

    @app.route('/api/abstract/<game>',methods=['GET','POST'])
    def abstract_api(game):
        if game not in ABSTRACT_GAMES:abort(404)
        def output(room,code,motion_frames=None):
            s=room['state']
            return jsonify(motion_frames=motion_frames or [],state={k:v for k,v in s.items() if k!='history'},legal=legal(game,s) if room['mode']=='local' or s['turn']==1 else [],mode=room['mode'],wins=room['wins'],revision=room['revision'],code=code)
        if request.method=='GET':
            if not session.get('handle') and not session.get('abstract_identity'):abort(404)
            key=identity();code=request.args.get('code','')
            if not re.fullmatch(r'[0-9a-f]{32}',code):abort(404)
            with db_connection() as conn:
                row=conn.execute('SELECT state,expires_at FROM strategy_rooms WHERE code=?',(code,)).fetchone()
                room=json.loads(row['state']) if row and row['expires_at']>time.time() else None
                if not room or room.get('owner')!=key or room.get('game')!=game:abort(404)
                return output(room,code)
        tok=session.get('abstract_token','');provided=request.headers.get('X-Abstract-Token','')
        if not tok or not hmac.compare_digest(tok.encode(),provided.encode()):abort(403)
        key=identity();data=request.get_json(silent=True)
        if not isinstance(data,dict):abort(400)
        action=data.get('action')
        if not isinstance(action,str):abort(400)
        with db_connection() as conn:
            limited1=rate_limit(conn,'abstract-ip|'+str(request.remote_addr),180);limited2=rate_limit(conn,'abstract-id|'+key,90)
            if limited1 or limited2:return jsonify(error='Trop de tentatives. Réessaie bientôt.'),429
        if action=='create':
            mode=data.get('mode')
            if mode not in ('solo','local'):abort(400)
            room=dict(owner=key,game=game,mode=mode,state=new(game),wins=[0,0],revision=1)
            code=secrets.token_hex(16)
            with db_connection() as conn:
                conn.execute('DELETE FROM strategy_rooms WHERE expires_at<=?',(int(time.time()),))
                conn.execute('INSERT INTO strategy_rooms(code,state,expires_at) VALUES(?,?,?)',(code,json.dumps(room),int(time.time())+28800))
            session['abstract_'+game]=code
            return output(room,code)
        if action not in ('move','rematch','bot'):abort(400)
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
                if s['winner'] is not None:abort(409)
                if action=='bot':
                    if room['mode']!='solo' or s['turn']!=2:abort(409)
                    auto_bot(game,s,motion_frames)
                else:
                    if room['mode']=='solo' and s['turn']!=1:abort(409)
                    try:apply(game,s,data.get('move'))
                    except ValueError as ex:return jsonify(error=str(ex)),400
                    if room['mode']=='solo':auto_bot(game,s,motion_frames)
                if s['winner'] in (1,2):room['wins'][s['winner']-1]+=1
            room['revision']+=1
            conn.execute('UPDATE strategy_rooms SET state=?,expires_at=? WHERE code=?',(json.dumps(room),int(time.time())+28800,code))
            return output(room,code,motion_frames)
    @app.after_request
    def abstract_private(response):
        if request.endpoint in ('abstract_game','abstract_api'):
            response.headers['Cache-Control']='private,no-store';response.headers['X-Robots-Tag']='noindex,nofollow'
        return response
