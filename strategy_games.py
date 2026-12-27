"""Private, authoritative strategy games with replayable local and online matches."""
import hashlib
import hmac
import json
import re
import secrets
import time

from flask import abort, jsonify, render_template, request, session
import identity_policy
import guest_identity
from core import clean_pseudo, current_pseudo
from database import db_connection

STRATEGY_GAMES = {
    "puissance4": dict(name="Puissance 4", emoji="14", tag="Stratégie", description="Aligne quatre jetons avant ton adversaire. Contre le robot ou entre amis, sur le même écran ou en ligne."),
    "reversi": dict(name="Reversi", emoji="15", tag="Stratégie", description="Retourne les disques adverses et conquiers les coins. Un duel où chaque case compte."),
}
STRATEGY_CONTENT = {
    "puissance4": dict(headline="Quatre jetons, une victoire.", objective="Aligne quatre jetons sur un plateau de 7 colonnes par 6 lignes.", rules=["Choisis une colonne pour déposer un jeton.", "Aligne quatre jetons horizontalement, verticalement ou en diagonale.", "Si le plateau est plein sans alignement, la partie est nulle."], scoring="Le tableau de manches compte une victoire par partie gagnée.", tips=["Prends le centre.", "Crée deux menaces simultanées."], skills="Anticipation et tactique."),
    "reversi": dict(headline="Chaque disque peut changer de camp.", objective="Termine avec plus de disques que ton adversaire.", rules=["Place un disque en encadrant au moins un disque adverse.", "Les disques encadrés sont retournés.", "Un joueur sans coup légal passe son tour.", "La partie s’arrête quand aucun joueur ne peut jouer."], scoring="Le plus grand nombre de disques remporte une manche.", tips=["Convoite les coins.", "Ne donne pas de coin gratuit à ton adversaire."], skills="Stratégie, mobilité et anticipation."),
}
DIRECTIONS = [(a,b) for a in (-1,0,1) for b in (-1,0,1) if a or b]
FOUR_WINDOWS = tuple(tuple((r+i*dr,c+i*dc) for i in range(4))
    for r in range(6) for c in range(7) for dr,dc in ((0,1),(1,0),(1,1),(1,-1))
    if 0<=r+3*dr<6 and 0<=c+3*dc<7)
LIFETIME = 8*3600


def fresh_board(game):
    if game == "puissance4":
        return [[0]*7 for _ in range(6)]
    board = [[0]*8 for _ in range(8)]
    board[3][3] = board[4][4] = 2
    board[4][3] = board[3][4] = 1
    return board


def flips(board, move, turn):
    r,c = divmod(move,8)
    if not 0<=r<8 or board[r][c]:
        return []
    found = []
    for dr,dc in DIRECTIONS:
        rr,cc = r+dr,c+dc
        line = []
        while 0<=rr<8 and 0<=cc<8 and board[rr][cc] == 3-turn:
            line.append((rr,cc))
            rr,cc = rr+dr,cc+dc
        if line and 0<=rr<8 and 0<=cc<8 and board[rr][cc] == turn:
            found.extend(line)
    return found


def legal(game, board, turn):
    if game == "puissance4":
        return [c for c in (3,2,4,1,5,0,6) if not board[0][c]]
    return [i for i in range(64) if flips(board,i,turn)]


def place(game, board, turn, move):
    if type(move) is not int or move not in legal(game,board,turn):
        raise ValueError("Coup impossible.")
    result = [row[:] for row in board]
    if game == "puissance4":
        row = next(r for r in range(5,-1,-1) if not board[r][move])
        result[row][move] = turn
        return result, [row*7+move]
    r,c=divmod(move,8)
    result[r][c]=turn
    changed=[move]
    for rr,cc in flips(board,move,turn):
        result[rr][cc]=turn
        changed.append(rr*8+cc)
    return result,changed


def outcome(game,board):
    """None means ongoing; 0 means draw; 1/2 is winner."""
    if game == "puissance4":
        for w in FOUR_WINDOWS:
            first=board[w[0][0]][w[0][1]]
            if first and all(board[r][c]==first for r,c in w):
                return first
        return 0 if all(board[0]) else None
    if legal(game,board,1) or legal(game,board,2):
        return None
    a,b=(sum(row.count(i) for row in board) for i in (1,2))
    return 1 if a>b else 2 if b>a else 0


def evaluate(game,board,side):
    other=3-side
    if game=="puissance4":
        weights=(0,2,12,100,10000)
        score=4*sum(row[3]==side for row in board)-4*sum(row[3]==other for row in board)
        for w in FOUR_WINDOWS:
            values=[board[r][c] for r,c in w]
            if other not in values:
                score+=weights[values.count(side)]
            elif side not in values:
                score-=weights[values.count(other)]
        return score
    corners=[0,7,56,63]
    score=0
    for i in corners:
        r,c=divmod(i,8)
        v=board[r][c]
        if v: score+=100 if v==side else -100
        else:
            for dr,dc in DIRECTIONS:
                rr,cc=r+dr,c+dc
                if 0<=rr<8 and 0<=cc<8:
                    score-=16 if board[rr][cc]==side else -16 if board[rr][cc]==other else 0
    score+=8*(len(legal(game,board,side))-len(legal(game,board,other)))
    return score+sum(row.count(side)-row.count(other) for row in board)


def ai_move(game,board,side):
    depth=4 if game=="puissance4" else 3
    def search(b,t,d,alpha,beta):
        win=outcome(game,b)
        if win is not None:
            return 0 if win==0 else (100000+d if win==side else -100000-d)
        if d==0: return evaluate(game,b,side)
        moves=legal(game,b,t)
        if not moves: return search(b,3-t,d-1,alpha,beta)
        value=-float("inf") if t==side else float("inf")
        for move in moves:
            nxt,_=place(game,b,t,move)
            s=search(nxt,3-t,d-1,alpha,beta)
            if t==side:
                value=max(value,s); alpha=max(alpha,value)
            else:
                value=min(value,s); beta=min(beta,value)
            if beta<=alpha: break
        return value
    moves=legal(game,board,side)
    if not moves: return None
    best=-float("inf")
    selected=moves[0]
    for move in moves:
        nxt,_=place(game,board,side,move)
        val=search(nxt,3-side,depth-1,best,float("inf"))
        if val>best: best,selected=val,move
    return selected


def reset(room):
    room.update(board=fresh_board(room["game"]),turn=1,winner=None,changed=[],passed=None,
                revision=room.get("revision",0)+1)


def apply_move(room,move):
    board,changed=place(room["game"],room["board"],room["turn"],move)
    room.update(board=board,changed=changed,passed=None,revision=room["revision"]+1)
    win=outcome(room["game"],board)
    room["winner"]=win
    if win in (1,2): room["wins"][win-1]+=1
    if win is None:
        nxt=3-room["turn"]
        if legal(room["game"],board,nxt):
            room["turn"]=nxt
        else:
            room["passed"]=nxt


def bot_response(room,motion_frames=None):
    while room["winner"] is None and room["turn"]==2:
        if motion_frames is not None and len(motion_frames)<8:
            motion_frames.append({**{k:room[k] for k in ("board","turn","revision","changed","passed","winner")}, "wins":list(room["wins"])})
        apply_move(room,ai_move(room["game"],room["board"],2))


def identity():
    if session.get("handle"):
        return "account:"+session["handle"]
    if "strategy_identity" not in session:
        session["strategy_identity"]=secrets.token_urlsafe(24)
    return "guest:"+session["strategy_identity"]


def member(room,key):
    return next((i+1 for i,p in enumerate(room["players"]) if p["id"]==key),None)


def public_state(room,key,code):
    seat=member(room,key)
    if seat is None: abort(404)
    ready=len(room["players"])==2
    can_play=ready and room["winner"] is None and (room["mode"]=="local" or room["turn"]==seat)
    state={k:room[k] for k in ("game","mode","board","turn","winner","wins","revision","changed","passed")}
    state.update(code=code,seat=seat,ready=ready,players=[guest_identity.local_player_label(p,key,room["mode"]) for p in room["players"]],
                 legal=legal(room["game"],room["board"],room["turn"]) if can_play else [])
    return state


def load(conn,code,write=False):
    if not isinstance(code,str) or not re.fullmatch(r"[0-9]{5}|[0-9a-f]{32}",code):
        return None
    if write and not conn.postgres: conn.execute("BEGIN IMMEDIATE")
    lock=" FOR UPDATE" if write and conn.postgres else ""
    record=conn.execute("SELECT state, expires_at FROM strategy_rooms WHERE code=?"+lock,(code,)).fetchone()
    if record and record["expires_at"]>time.time():
        return json.loads(record["state"])


def save(conn,room,code):
    conn.execute("UPDATE strategy_rooms SET state=?,expires_at=? WHERE code=?",
                 (json.dumps(room),int(time.time())+LIFETIME,code))


def rate_limit(conn, key, limit):
    """DB-backed atomic rate limit (including across multiple web workers)."""
    now=int(time.time())
    bucket=hashlib.sha256(key.encode()).hexdigest()
    row=conn.execute("""INSERT INTO strategy_limits(bucket,window_start,hits) VALUES(?,?,1)
        ON CONFLICT(bucket) DO UPDATE SET
          hits=CASE WHEN strategy_limits.window_start<=? THEN 1 ELSE strategy_limits.hits+1 END,
          window_start=CASE WHEN strategy_limits.window_start<=? THEN excluded.window_start ELSE strategy_limits.window_start END
        RETURNING hits""",(bucket,now,now-60,now-60)).fetchone()
    if secrets.randbelow(32)==0:
        conn.execute("DELETE FROM strategy_limits WHERE window_start<?",(now-3600,))
    return row["hits"]>limit


def limited_join(conn):
    return rate_limit(conn,"strategy-create-join|"+str(request.remote_addr),20)


def clean_name(value):
    return clean_pseudo(value) if isinstance(value,str) else None


def register_strategy_games(app):
    @app.get("/arcade/strategy/<game>")
    def strategy_game(game):
        if game not in STRATEGY_GAMES: abort(404)
        if "strategy_token" not in session: session["strategy_token"]=secrets.token_urlsafe(24)
        identity()
        return render_template("strategy_game.html",game=game,meta=STRATEGY_GAMES[game],
                               rules=STRATEGY_CONTENT[game]["rules"],pseudo=current_pseudo(),
                               token=session["strategy_token"],resume=session.get("strategy_"+game,""))

    @app.route("/api/strategy/<game>",methods=["GET","POST"])
    def strategy_api(game):
        if game not in STRATEGY_GAMES: abort(404)
        if request.method=="GET" and not session.get("handle") and not session.get("strategy_identity"):
            abort(404)
        if request.method=="GET":
            key=identity()
            # Never enumerate available codes; only a member may fetch state.
            code=request.args.get("code","")
            if identity_policy.guest_online_request(code=code):
                return identity_policy.account_required()
            with db_connection() as conn:
                room=load(conn,code)
                if not room or room["game"]!=game or not identity_policy.guest_room_allowed(room): abort(404)
                return jsonify(public_state(room,key,code))
        expected=session.get("strategy_token","")
        supplied=request.headers.get("X-Strategy-Token","")
        if not expected or not hmac.compare_digest(expected.encode(),supplied.encode()): abort(403)
        key=identity()
        data=request.get_json(silent=True)
        if not isinstance(data,dict): abort(400)
        action=data.get("action")
        code=data.get("code","")
        if identity_policy.guest_online_request(action,data.get("mode"),code):
            return identity_policy.account_required()
        name=session.get("handle") or clean_pseudo(current_pseudo()) or clean_name(data.get("name")) or "Joueur"
        if action=="create":
            mode=data.get("mode")
            if mode not in ("solo","local","online"): abort(400)
            room=dict(game=game,mode=mode,players=[dict(id=key,name=name)],wins=[0,0])
            if mode!="online":
                room["players"].append(dict(id="bot" if mode=="solo" else "local",
                    name="Robot" if mode=="solo" else (clean_name(data.get("opponent")) or "Joueur 2")))
            reset(room)
            with db_connection() as conn:
                if limited_join(conn): return jsonify(error="Trop de tentatives. Réessaie dans une minute."),429
                conn.execute("DELETE FROM strategy_rooms WHERE expires_at<=?",(int(time.time()),))
                for _ in range(24):
                    code=str(secrets.randbelow(100000)).zfill(5) if mode=="online" else secrets.token_hex(16)
                    row=conn.execute("INSERT INTO strategy_rooms(code,state,expires_at) VALUES(?,?,?) ON CONFLICT(code) DO NOTHING RETURNING code",
                        (code,json.dumps(room),int(time.time())+LIFETIME)).fetchone()
                    if row: break
                else: abort(503)
            session["strategy_"+game]=code
            return jsonify(public_state(room,key,code))
        if action=="join":
            if not isinstance(code,str) or not re.fullmatch("[0-9]{5}",code): abort(400)
            with db_connection() as conn:
                if not conn.postgres: conn.execute("BEGIN IMMEDIATE")
                if limited_join(conn): return jsonify(error="Trop de tentatives. Réessaie dans une minute."),429
                # transaction already acquired on SQLite, row lock on PostgreSQL
                lock=" FOR UPDATE" if conn.postgres else ""
                record=conn.execute("SELECT state,expires_at FROM strategy_rooms WHERE code=?"+lock,(code,)).fetchone()
                room=json.loads(record["state"]) if record and record["expires_at"]>time.time() else None
                if not room or room["game"]!=game or room["mode"]!="online":
                    return jsonify(error="Salon indisponible."),404
                if member(room,key) is None:
                    if len(room["players"])!=1: return jsonify(error="Salon indisponible."),404
                    room["players"].append(dict(id=key,name=name))
                    room["revision"]+=1
                    save(conn,room,code)
            session["strategy_"+game]=code
            return jsonify(public_state(room,key,code))
        if action not in ("move","rematch"): abort(400)
        if not isinstance(code,str) or not re.fullmatch(r"[0-9]{5}|[0-9a-f]{32}",code): abort(400)
        # Commit the attempt before touching the board, including rejected moves.
        with db_connection() as limits:
            limited_ip=rate_limit(limits,"strategy-move-ip|"+str(request.remote_addr),120)
            limited_member=rate_limit(limits,"strategy-move-member|"+key,45)
            if limited_ip or limited_member:
                return jsonify(error="Trop de coups. Réessaie dans une minute."),429
        with db_connection() as conn:
            room=load(conn,code,True)
            if not room or room["game"]!=game or not identity_policy.guest_room_allowed(room): abort(404)
            seat=member(room,key)
            if seat is None: abort(404)
            if type(data.get("revision")) is not int or data["revision"]!=room["revision"]:
                return jsonify(error="Partie actualisée.",state=public_state(room,key,code)),409
            if len(room["players"])!=2: abort(409)
            motion_frames=[]
            if action=="rematch":
                if room["winner"] is None or seat!=1: abort(409)
                reset(room)
            else:
                if room["winner"] is not None or (room["mode"]!="local" and room["turn"]!=seat): abort(409)
                try: apply_move(room,data.get("move"))
                except ValueError: return jsonify(error="Coup impossible."),400
                if room["mode"]=="solo": bot_response(room,motion_frames)
            save(conn,room,code)
            result=public_state(room,key,code)
            if motion_frames: result["motion_frames"]=motion_frames
            return jsonify(result)

    @app.after_request
    def strategy_private(response):
        if request.endpoint in ("strategy_game","strategy_api"):
            response.headers["Cache-Control"]="private, no-store"
            response.headers["X-Robots-Tag"]="noindex, nofollow"
        return response
