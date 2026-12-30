"""Authoritative chess and international draughts matches."""
import hmac
import json
import re
import secrets
import time

from flask import abort, jsonify, render_template, request, session
import guest_identity
import native_room_identity
from core import clean_pseudo, current_pseudo
from database import db_connection
from strategy_games import rate_limit
import classics_chess as chess
import classics_draughts as draughts

CLASSICS_GAMES={
    'echecs':dict(name='Échecs',emoji='20',tag='Stratégie',description='Le duel des rois, en solo contre le robot ou à deux, en local et en ligne.'),
    'dames':dict(name='Dames',emoji='21',tag='Stratégie',description='Les dames internationales sur 100 cases, avec prises multiples et dames volantes.')
}
CLASSICS_CONTENT={
    'echecs':dict(headline='Un roi à défendre, un roi à mater.',objective='Mettre le roi adverse échec et mat.',rules=['Les blancs commencent. Le roi ne peut pas rester en échec.','Roque, prise en passant et promotion sont autorisés selon les règles.','Pat, manque de matériel, répétitions et règles de 50/75 coups peuvent donner une partie nulle.'],scoring='Les victoires sont comptées dans la rencontre.',tips=['Développe tes pièces et protège ton roi.','Contrôle les cases centrales.'],skills='Calcul, anticipation et stratégie.'),
    'dames':dict(headline='20 pions, un damier de 100 cases.',objective='Bloquer ou capturer toutes les pièces adverses.',rules=['Les pions avancent en diagonale et capturent aussi en arrière.','Prise obligatoire : choisis un parcours capturant le maximum de pièces.','Un pion atteignant la dernière rangée à la fin de son coup devient dame. Les dames se déplacent et prennent à distance.','Trois répétitions, 25 coups de dames sans prise et certaines finales à petit matériel peuvent donner une partie nulle.'],scoring='Les victoires sont comptées dans la rencontre.',tips=['Attention aux prises en chaîne.','Prépare les promotions.'],skills='Tactique et anticipation.')
}
ENGINES={'echecs':chess,'dames':draughts}
LIFETIME=8*3600


def identity():
    return native_room_identity.identity("classics_identity")


def name(value):
    return clean_pseudo(value) if isinstance(value,str) else None


def member(room,key):
    index = native_room_identity.member_index(room, key, "classics_identity")
    return index + 1 if index is not None else None


def reset(room):
    room.update(state=ENGINES[room['game']].new(),winner=None,reason=None,offer=None,
                revision=room.get('revision',0)+1)


def apply(room,move):
    engine=ENGINES[room['game']]
    room['state']=engine.play(room['state'],move)
    room['revision']+=1
    if room.get('offer')==room['state']['turn']: room['offer']=None
    win,reason=engine.result(room['state'])
    room.update(winner=win,reason=reason)
    if win in (1,2): room['wins'][win-1]+=1


def public_state(room,key,code):
    seat=member(room,key)
    if seat is None: abort(404)
    st=room['state']; engine=ENGINES[room['game']]
    ready=len(room['players'])==2
    can_play=ready and room['winner'] is None and (room['mode']=='local' or st['turn']==seat)
    moves=engine.legal(st) if can_play else []
    claim=bool(can_play and room['game']=='echecs' and chess.claimable(st))
    claim_moves=[]
    if can_play and room['game']=='echecs' and not claim and (st['halfmove']>=99 or max(st['history'].values(),default=0)>=2):
        claim_moves=[m for m in moves if chess.claimable(chess.play(st,m))]
    return dict(game=room['game'],mode=room['mode'],winner=room['winner'],reason=room['reason'],
                revision=room['revision'],wins=room['wins'],turn=st['turn'],board=st['board'],
                last=st['last'],seat=seat,ready=ready,code=code,
                players=[native_room_identity.label(p,key,room['mode']) for p in room['players']],legal=moves,
                check=room['game']=='echecs' and chess.checked(st),
                claim=claim,claim_moves=claim_moves,offer=room.get('offer'))


def valid_code(code):
    return isinstance(code,str) and re.fullmatch(r'[0-9]{5}|[0-9a-f]{32}',code)


def load(conn,code,write=False):
    if not valid_code(code): return None
    if write: native_room_identity.begin_sqlite_write(conn)
    row=conn.execute('SELECT state,expires_at FROM classics_rooms WHERE code=?'+(' FOR UPDATE' if write and conn.postgres else ''),(code,)).fetchone()
    return json.loads(row['state']) if row and row['expires_at']>time.time() else None


def save(conn,room,code):
    conn.execute('UPDATE classics_rooms SET state=?,expires_at=? WHERE code=?',(json.dumps(room),int(time.time())+LIFETIME,code))


def limited(key,action):
    with db_connection() as conn:
        ip=rate_limit(conn,'classics-'+action+'-ip|'+str(request.remote_addr),20 if action=='join' else 120)
        member_limited=rate_limit(conn,'classics-'+action+'-identity|'+key,20 if action=='join' else 50)
        return ip or member_limited


def register_classics_games(app):
    @app.get('/arcade/classics/<game>')
    def classics_game(game):
        if game not in ENGINES: abort(404)
        if 'classics_token' not in session: session['classics_token']=secrets.token_urlsafe(24)
        identity()
        return render_template('classics_game.html',game=game,meta=CLASSICS_GAMES[game],rules=CLASSICS_CONTENT[game]['rules'],pseudo=current_pseudo(),token=session['classics_token'],resume=session.get('classics_'+game,''))

    @app.route('/api/classics/<game>',methods=['GET','POST'])
    def classics_api(game):
        if game not in ENGINES: abort(404)
        if request.method=='GET':
            # Don't allocate a session for unknown pollers.
            if not session.get('handle') and not guest_identity.current_guest() and not session.get('classics_identity'): abort(404)
            key=identity(); code=request.args.get('code','')

            with db_connection() as conn:
                room=load(conn,code)
                if not room or room['game']!=game: abort(404)
                return jsonify(public_state(room,key,code))
        expected=session.get('classics_token',''); supplied=request.headers.get('X-Classics-Token','')
        if not expected or not hmac.compare_digest(expected.encode(),supplied.encode()): abort(403)
        key=identity()
        data=request.get_json(silent=True)
        if not isinstance(data,dict): abort(400)
        action=data.get('action'); code=data.get('code','')
        if not isinstance(action,str): abort(400)

        player=native_room_identity.playable_name(name(current_pseudo()) or name(data.get('name')) or 'Joueur')
        if action in ('create','join'):
            if limited(key,'join'): return jsonify(error='Trop de tentatives. Réessaie dans une minute.'),429
        if action=='create':
            mode=data.get('mode'); level=data.get('level','normal')
            if mode not in ('solo','local','online') or level not in ('facile','normal','difficile'): abort(400)
            room=dict(game=game,mode=mode,level=level,players=[dict(id=key,name=player)],wins=[0,0])
            if mode!='online': room['players'].append(dict(id='robot' if mode=='solo' else 'local',name='Robot' if mode=='solo' else 'Joueur 2'))
            reset(room)
            with db_connection() as conn:
                native_room_identity.fence_write(conn,key)
                conn.execute('DELETE FROM classics_rooms WHERE expires_at<=?',(int(time.time()),))
                for _ in range(24):
                    code=str(secrets.randbelow(100000)).zfill(5) if mode=='online' else secrets.token_hex(16)
                    row=conn.execute('INSERT INTO classics_rooms(code,state,expires_at) VALUES(?,?,?) ON CONFLICT(code) DO NOTHING RETURNING code',(code,json.dumps(room),int(time.time())+LIFETIME)).fetchone()
                    if row: break
                else: abort(503)
            session['classics_'+game]=code
            return jsonify(public_state(room,key,code))
        if action=='join':
            if not isinstance(code,str) or not re.fullmatch(r'[0-9]{5}',code): abort(400)
            with db_connection() as conn:
                native_room_identity.fence_write(conn,key)
                room=load(conn,code,True)
                if not room or room['game']!=game or room['mode']!='online': return jsonify(error='Salon indisponible.'),404
                if member(room,key) is None:
                    if len(room['players'])!=1: return jsonify(error='Salon indisponible.'),404
                    if native_room_identity.duplicate_guest_alias(room,player,key):
                        return jsonify(error='Ce pseudo invité est déjà utilisé dans le salon.'),409
                    room['players'].append(dict(id=key,name=player if player!=room['players'][0]['name'] else player+' (2)'))
                    room['revision']+=1; save(conn,room,code)
            session['classics_'+game]=code
            return jsonify(public_state(room,key,code))
        if action not in ('move','rematch','claim','resign','offer_draw','accept_draw','decline_draw') or not valid_code(code): abort(400)
        if limited(key,'move'): return jsonify(error='Trop de coups. Réessaie dans une minute.'),429
        with db_connection() as conn:
            native_room_identity.fence_write(conn,key)
            room=load(conn,code,True)
            if not room or room['game']!=game: abort(404)
            seat=member(room,key)
            if seat is None: abort(404)
            if type(data.get('revision')) is not int or data['revision']!=room['revision']:
                return jsonify(error='Partie actualisée.',state=public_state(room,key,code)),409
            if len(room['players'])!=2: abort(409)
            motion_frames=[]
            if action=='rematch':
                if room['winner'] is None or seat!=1: abort(409)
                reset(room)
            elif room['winner'] is not None: abort(409)
            elif action in ('offer_draw','accept_draw','decline_draw'):
                if room['mode']=='solo': abort(409)
                if room['mode']=='local':
                    if action!='offer_draw': abort(409)
                    room.update(winner=0,reason='Nulle par accord',revision=room['revision']+1)
                elif action=='offer_draw':
                    if room.get('offer') is not None: abort(409)
                    room.update(offer=seat,revision=room['revision']+1)
                else:
                    if room.get('offer')!=3-seat: abort(409)
                    room.update(offer=None,revision=room['revision']+1)
                    if action=='accept_draw': room.update(winner=0,reason='Nulle par accord')
            elif action=='resign':
                loser=room['state']['turn'] if room['mode']=='local' else seat
                winner=3-loser
                # FIDE 5.1.2: resignation is a draw when the opponent
                # cannot possibly mate. A bare king is a certain case;
                # do not guess at other, potentially mating positions.
                bare_king=(game=='echecs' and [
                    piece for piece in room['state']['board'] if chess.owner(piece)==winner
                ]==['K' if winner==1 else 'k'])
                if bare_king:
                    room.update(winner=0,reason='Le roi seul ne peut pas mater',revision=room['revision']+1)
                else:
                    room.update(winner=winner,reason='Abandon',revision=room['revision']+1)
                    room['wins'][winner-1]+=1
            else:
                if room['mode']!='local' and seat!=room['state']['turn']: abort(409)
                if action=='claim':
                    if game!='echecs': abort(400)
                    can_claim=chess.claimable(room['state'])
                    if not can_claim and chess.valid_move(data.get('move')):
                        try: can_claim=chess.claimable(chess.play(room['state'],data['move']))
                        except ValueError: pass
                    if not can_claim: abort(409)
                    room.update(winner=0,reason='Nulle réclamée',revision=room['revision']+1)
                else:
                    try: apply(room,data.get('move'))
                    except ValueError: return jsonify(error='Coup interdit.'),400
                    if room['mode']=='solo' and room['winner'] is None and room['state']['turn']==2:
                        if game=='echecs' and chess.claimable(room['state']):
                            room.update(winner=0,reason='Nulle réclamée',revision=room['revision']+1)
                        else:
                            st=room['state']
                            motion_frames.append(dict(board=list(st['board']),last=list(st['last']),turn=st['turn'],revision=room['revision'],wins=list(room['wins'])))
                            apply(room,ENGINES[game].ai(room['state'],room['level']))
            save(conn,room,code)
            result=public_state(room,key,code)
            if motion_frames: result['motion_frames']=motion_frames
            return jsonify(result)

    @app.after_request
    def classics_private(response):
        if request.endpoint in ('classics_game','classics_api'):
            response.headers['Cache-Control']='private,no-store'
            response.headers['X-Robots-Tag']='noindex,nofollow'
        return response
