"""Private games with server-owned hidden information, turns and room codes."""
import secrets
import re
import hmac
import json
import time
from flask import abort, jsonify, render_template, request, session
import guest_identity
import native_room_identity
from core import clean_pseudo, current_pseudo
from database import db_connection
from strategy_games import identity, load, save, rate_limit, clean_name, LIFETIME

RNG = secrets.SystemRandom()
NAVAL_CARDS_GAMES = {
    "bataille-navale": dict(name="Bataille navale", emoji="26", tag="Stratégie", description="Déploie ta flotte et trouve les navires adverses. Contre le robot ou en duel privé."),
    "huit-americain": dict(name="8 américain", emoji="27", tag="Cartes", description="Débarrasse-toi de tes cartes avant les autres. Le 8 change la couleur. Solo, local ou en ligne jusqu’à quatre."),
}
NAVAL_CARDS_CONTENT = {
    "bataille-navale": dict(headline="À la recherche de la flotte ennemie.", objective="Coule les cinq navires adverses avant de perdre les tiens.", rules=["Dispose ta flotte au hasard ou déplace les navires avant de valider.", "Choisis une case ennemie à chaque tour. Touché, coulé ou à l'eau.", "Tous les navires coulés : la manche est gagnée."], scoring="Une victoire par manche. Aucun classement global.", tips=["Répartis les tirs pour couvrir le terrain.", "Après un impact, explore les cases voisines."], skills="Déduction et tactique."),
    "huit-americain": dict(headline="Une seule carte suffit pour changer la manche.", objective="Sois le premier à vider ta main.", rules=["Pose une carte de même couleur ou de même valeur que la carte visible.", "Un 8 peut être posé à tout moment. Choisis ensuite la couleur.", "Tu peux piocher une carte ; la pioche met fin à ton tour.", "Le premier sans carte gagne.", "Si la pioche et les cartes à recycler sont épuisées et que tous passent, la main la plus courte gagne. En cas d’égalité pour la main la plus courte, la manche est nulle."], scoring="Une victoire par manche, sans classement global.", tips=["Garde un 8 pour changer une couleur difficile.", "Observe le nombre de cartes des adversaires."], skills="Anticipation et gestion de main."),
}
SIZE=10
LENGTHS=(5,4,3,3,2)
SUITS=("Pique","Cœur","Carreau","Trèfle")
RANKS=("A","2","3","4","5","6","7","8","9","10","V","D","R")

def ship_cells(start,length,vertical):
    if type(start) is not int or not 0<=start<100: return []
    r,c=divmod(start,10)
    if (r if vertical else c)+length>10: return []
    return [start+i*(10 if vertical else 1) for i in range(length)]

def random_fleet():
    fleet=[]
    for length in LENGTHS:
        choices=[ship_cells(i,length,v) for i in range(100) for v in (False,True)]
        choices=[s for s in choices if s and not set(s)&{x for ship in fleet for x in ship}]
        fleet.append(RNG.choice(choices))
    return fleet

def naval_reset(room):
    room.update(fleets=[random_fleet() for _ in room["players"]], shots=[[] for _ in room["players"]], placed=[p.get("bot",False) for p in room["players"]], phase="placement", turn=0, winner=None, last=None)

def card_suit(card): return card//13
def card_rank(card): return card%13

def card_reset(room):
    deck=list(range(52)); RNG.shuffle(deck)
    hands=[[deck.pop() for _ in range(7)] for p in room["players"]]
    top=deck.pop()
    while card_rank(top)==7:
        deck.insert(0,top); top=deck.pop()
    room.update(hands=hands, deck=deck, discard=[top], suit=card_suit(top), phase="play", turn=0, winner=None, passes=0, last=None)
    card_bots(room)

def legal_card(room,card):
    return card_rank(card)==7 or card_suit(card)==room["suit"] or card_rank(card)==card_rank(room["discard"][-1])

def finish(room,seat):
    room["winner"]=seat; room["phase"]="end"
    if seat is not None and seat>=0: room["wins"][seat]+=1

def naval_shot(room,seat,cell):
    if type(cell) is not int or not 0<=cell<100 or cell in room["shots"][seat]: raise ValueError("Case déjà jouée ou invalide.")
    target=1-seat; room["shots"][seat].append(cell)
    fleet=room["fleets"][target]; shot=set(room["shots"][seat])
    ship=next((x for x in fleet if cell in x),None)
    result="coulé" if ship and set(ship)<=shot else "touché" if ship else "à l'eau"
    room["last"]={"seat":seat,"cell":cell,"result":result}
    if all(set(s)<=shot for s in fleet): finish(room,seat)
    else: room["turn"]=target

def bot_target(room,seat):
    # Hunt from visible outcomes, never use unseen ship locations to select a shot.
    shot=set(room["shots"][seat]); fleet=room["fleets"][1-seat]
    hit={x for s in fleet for x in s if x in shot}
    sunk={x for s in fleet if set(s)<=shot for x in s}
    candidates=[]
    for x in hit-sunk:
        r,c=divmod(x,10)
        candidates += [rr*10+cc for rr,cc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)) if 0<=rr<10 and 0<=cc<10 and rr*10+cc not in shot]
    if candidates: return RNG.choice(candidates)
    free=[i for i in range(100) if i not in shot]
    return RNG.choice([x for x in free if sum(divmod(x,10))%2==0] or free)

def card_move(room,seat,card=None,suit=None,draw=False):
    if draw:
        if not room["deck"] and len(room["discard"])>1:
            room["deck"]=room["discard"][:-1]; RNG.shuffle(room["deck"]); room["discard"]=room["discard"][-1:]
        if room["deck"]:
            room["hands"][seat].append(room["deck"].pop()); room["passes"]=0
            room["last"]={"seat":seat,"result":"pioche"}
        else:
            room["passes"]+=1; room["last"]={"seat":seat,"result":"passe"}
            if room["passes"]>=len(room["players"]):
                counts=list(map(len,room["hands"])); best=min(counts)
                winners=[i for i,c in enumerate(counts) if c==best]
                finish(room,winners[0] if len(winners)==1 else -1); return
    else:
        if type(card) is not int or card not in room["hands"][seat] or not legal_card(room,card): raise ValueError("Carte interdite.")
        if card_rank(card)==7:
            if type(suit) is not int or not 0<=suit<4: raise ValueError("Choisis une couleur.")
        else: suit=card_suit(card)
        room["hands"][seat].remove(card); room["discard"].append(card)
        room["suit"]=suit; room["passes"]=0
        room["last"]={"seat":seat,"result":"joue"}
        if not room["hands"][seat]: finish(room,seat); return
    room["turn"]=(seat+1)%len(room["players"])

def card_bots(room):
    # A finite guard is defensive against corrupted state.
    for _ in range(100):
        if room["phase"]!="play" or not room["players"][room["turn"]].get("bot"): return
        seat=room["turn"]; hand=room["hands"][seat]
        legal=[c for c in hand if legal_card(room,c)]
        if not legal: card_move(room,seat,draw=True); continue
        card=RNG.choice([c for c in legal if card_rank(c)!=7] or legal)
        suit=max(range(4),key=lambda s:sum(card_suit(c)==s for c in hand if c!=card))
        card_move(room,seat,card,suit)

def member(room,key):
    return native_room_identity.member_index(room, key, "strategy_identity")

def state_for(room,key,code):
    seat=member(room,key)
    if seat is None: abort(404)
    view={k:room[k] for k in ("game","mode","phase","turn","winner","wins","revision","last","capacity")}
    view.update(code=code,seat=seat,players=[native_room_identity.label(p,key,room["mode"]) for p in room["players"]])
    if room["phase"]=="lobby": return view
    if room["game"]=="bataille-navale":
        view.update(fleet=room["fleets"][seat], ready=room["placed"], incoming=room["shots"][1-seat], shots=room["shots"][seat])
        enemy=room["fleets"][1-seat]; shots=set(room["shots"][seat])
        # Canonical public ordering must not expose the secret ship list.
        view["hits"]=sorted(x for s in enemy for x in s if x in shots)
        view["sunk"]=[s for s in enemy if set(s)<=shots]
        if room["phase"]=="end": view["enemy_fleet"]=enemy
    else:
        visible=room["turn"] if room["mode"]=="local" else seat
        view.update(hand=room["hands"][visible], hand_seat=visible, counts=list(map(len,room["hands"])), top=room["discard"][-1], suit=room["suit"], deck_count=len(room["deck"]))
        view["legal"]=[c for c in room["hands"][visible] if legal_card(room,c)] if room["phase"]=="play" and room["turn"]==visible else []
    return view

def launch(room):
    if room["game"]=="bataille-navale": naval_reset(room)
    else: card_reset(room)
    room["last"]=None

def register_naval_cards(app):
    @app.get("/arcade/naval-cards/<game>")
    def naval_cards_game(game):
        if game not in NAVAL_CARDS_GAMES: abort(404)
        if "naval_token" not in session: session["naval_token"]=secrets.token_urlsafe(24)
        identity()
        return render_template("naval_cards.html",game=game,meta=NAVAL_CARDS_GAMES[game],token=session["naval_token"],resume=session.get("naval_"+game,""),pseudo=current_pseudo())
    @app.route("/api/naval-cards/<game>",methods=["GET","POST"])
    def naval_cards_api(game):
        if game not in NAVAL_CARDS_GAMES: abort(404)
        if request.method=="GET" and not session.get("handle") and not guest_identity.current_guest() and not session.get("strategy_identity"):
            abort(404)
        if request.method=="GET":
            key=identity()
            code=request.args.get("code","")

            with db_connection() as conn:
                room=load(conn,code)
                if not room or room["game"]!=game: abort(404)
                return jsonify(state_for(room,key,request.args["code"]))
        token=session.get("naval_token","")
        if not token or not hmac.compare_digest(token.encode(),request.headers.get("X-Naval-Token","").encode()): abort(403)
        key=identity()
        data=request.get_json(silent=True)
        if not isinstance(data,dict): abort(400)
        action=data.get("action"); code=data.get("code","")

        name=native_room_identity.playable_name(clean_pseudo(current_pseudo()) or clean_name(data.get("name")) or "Joueur")
        if action=="create":
            mode=data.get("mode"); naval=game=="bataille-navale"
            if mode not in (("online","solo") if naval else ("online","solo","local")): abort(400)
            cap=2 if naval else data.get("capacity",3)
            if type(cap) is not int or not 2<=cap<=4: abort(400)
            room=dict(game=game,mode=mode,capacity=cap,players=[dict(id=key,name=name)],phase="lobby",turn=0,winner=None,wins=[0],revision=1,last=None)
            if mode!="online":
                for i in range(1,cap):
                    room["players"].append(dict(id="bot"+str(i) if mode=="solo" else "local"+str(i),name=("Robot " if mode=="solo" else "Joueur ")+str(i+1),bot=mode=="solo"))
                    room["wins"].append(0)
                launch(room)
            with db_connection() as conn:
                native_room_identity.fence_write(conn,key)
                if rate_limit(conn,"naval-create|"+str(request.remote_addr),20): return jsonify(error="Trop de tentatives."),429
                conn.execute("DELETE FROM strategy_rooms WHERE expires_at<=?",(int(time.time()),))
                for _ in range(24):
                    code=str(secrets.randbelow(100000)).zfill(5) if mode=="online" else secrets.token_hex(16)
                    row=conn.execute("INSERT INTO strategy_rooms(code,state,expires_at) VALUES(?,?,?) ON CONFLICT(code) DO NOTHING RETURNING code",(code,json.dumps(room),int(time.time())+LIFETIME)).fetchone()
                    if row: break
                else: abort(503)
            session["naval_"+game]=code
            return jsonify(state_for(room,key,code))
        if not isinstance(code,str) or not re.fullmatch(r"[0-9]{5}|[0-9a-f]{32}",code): abort(400)
        if action=="join" and not re.fullmatch(r"[0-9]{5}",code): abort(400)
        with db_connection() as conn:
            bucket="naval-join" if action=="join" else "naval-action"
            per_identity=20 if action=="join" else 120
            per_ip=20 if action=="join" else 240
            limited_id=rate_limit(conn,bucket+"-id|"+key,per_identity)
            limited_ip=rate_limit(conn,bucket+"-ip|"+str(request.remote_addr),per_ip)
            if limited_id or limited_ip: return jsonify(error="Trop de tentatives."),429
        with db_connection() as conn:
            native_room_identity.fence_write(conn,key)
            room=load(conn,code,True)
            if not room or room["game"]!=game: abort(404)
            seat=member(room,key)
            if action=="join":
                if room["mode"]!="online": abort(404)
                if seat is not None:
                    session["naval_"+game]=code
                    return jsonify(state_for(room,key,code))
                if room["phase"]!="lobby" or len(room["players"])>=room["capacity"]: abort(404)
                if native_room_identity.duplicate_guest_alias(room,name,key):
                    return jsonify(error="Ce pseudo invité est déjà utilisé dans le salon."),409
                room["players"].append(dict(id=key,name=name)); room["wins"].append(0)
                if game=="bataille-navale": launch(room)
                session["naval_"+game]=code
            else:
                if seat is None: abort(404)
                if type(data.get("revision")) is not int or data["revision"]!=room["revision"]: return jsonify(error="Partie actualisée.",state=state_for(room,key,code)),409
                try:
                    if action=="start" and seat==0 and room["phase"]=="lobby" and len(room["players"])>=2: launch(room)
                    elif action=="rematch" and seat==0 and room["phase"]=="end": launch(room)
                    elif game=="bataille-navale" and room["phase"]=="placement" and not room["placed"][seat]:
                        if action=="shuffle": room["fleets"][seat]=random_fleet()
                        elif action=="place":
                            idx=data.get("ship"); vertical=data.get("vertical"); start=data.get("cell")
                            if type(idx) is not int or not 0<=idx<5 or type(vertical) is not bool: raise ValueError("Navire invalide.")
                            cells=ship_cells(start,LENGTHS[idx],vertical)
                            if not cells or set(cells)&{x for i,s in enumerate(room["fleets"][seat]) if i!=idx for x in s}: raise ValueError("Placement impossible.")
                            room["fleets"][seat][idx]=cells
                        elif action=="ready":
                            room["placed"][seat]=True
                            if all(room["placed"]): room["phase"]="play"
                        else: raise ValueError("Action invalide.")
                    elif room["phase"]=="play" and (room["turn"]==seat or room["mode"]=="local"):
                        if game=="bataille-navale" and action=="shot":
                            naval_shot(room,seat,data.get("cell"))
                            if room["phase"]=="play" and room["mode"]=="solo": naval_shot(room,1,bot_target(room,1))
                        elif game=="huit-americain" and action in ("card","draw"):
                            card_move(room,room["turn"],data.get("card"),data.get("suit"),action=="draw")
                            card_bots(room)
                        else: raise ValueError("Action invalide.")
                    else: raise ValueError("Ce n’est pas à toi de jouer.")
                except ValueError as ex: return jsonify(error=str(ex)),400
            room["revision"]+=1
            save(conn,room,code)
            return jsonify(state_for(room,key,code))
    @app.after_request
    def naval_private(response):
        if request.endpoint in ("naval_cards_game","naval_cards_api"):
            response.headers["Cache-Control"]="private, no-store"
            response.headers["X-Robots-Tag"]="noindex, nofollow"
        return response
