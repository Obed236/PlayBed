import re
import secrets
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from random import choice, sample

from flask import abort, current_app, jsonify, redirect, render_template, request, session, url_for
import guest_identity
from party import guest_proof


IMPOSTEUR_GAME = {
    "imposteur": {
        "name": "L'Imposteur",
        "emoji": "12",
        "description": "Joue à plusieurs en ligne : découvre ton rôle en secret, donne un indice, discute puis vote pour démasquer l’imposteur. Salons publics ou privés.",
        "tag": "Groupe",
    }
}

IMPOSTEUR_GAME_CONTENT = {
    "imposteur": {
        "headline": "Observe les indices, bluffe et trouve l’imposteur.",
        "objective": "Chaque joueur reçoit un rôle secret. Les citoyens voient tous le même mot, tandis que l’imposteur doit le deviner grâce aux indices sans se faire repérer. Après les indices, tout le monde vote.",
        "rules": [
            "Une partie se joue de 3 à 12 joueurs.",
            "Le créateur choisit un salon public ou privé et le nombre d’imposteurs.",
            "Les citoyens voient le mot secret. Les imposteurs voient uniquement leur rôle.",
            "Chaque joueur encore en jeu donne un indice court sans écrire directement le mot secret.",
            "Quand tous les indices sont donnés, le vote s’ouvre automatiquement.",
            "Le joueur qui reçoit le plus de voix est éliminé. En cas d’égalité, personne n’est éliminé.",
            "Les citoyens gagnent quand tous les imposteurs sont éliminés.",
            "Les imposteurs gagnent lorsqu’ils sont aussi nombreux que les citoyens encore en jeu.",
        ],
        "scoring": "L’Imposteur est un jeu social multijoueur. Il n’ajoute pas de points au classement général PlayBed.",
        "tips": [
            "Si tu es citoyen, donne un indice assez précis pour aider les autres sans révéler le mot.",
            "Si tu es imposteur, écoute les indices avant de choisir un mot qui paraît crédible.",
            "Observe les indices trop vagues, trop précis ou qui semblent copiés sur ceux des autres.",
        ],
        "skills": "Déduction, bluff, observation et communication.",
    }
}

WORDS = [
    ("Animaux", "éléphant"), ("Animaux", "girafe"), ("Animaux", "dauphin"), ("Animaux", "tigre"),
    ("Animaux", "pingouin"), ("Animaux", "crocodile"), ("Animaux", "papillon"), ("Animaux", "requin"),
    ("Nourriture", "pizza"), ("Nourriture", "couscous"), ("Nourriture", "chocolat"), ("Nourriture", "burger"),
    ("Nourriture", "pastèque"), ("Nourriture", "croissant"), ("Nourriture", "spaghetti"), ("Nourriture", "fromage"),
    ("Objets", "parapluie"), ("Objets", "téléphone"), ("Objets", "valise"), ("Objets", "miroir"),
    ("Objets", "clavier"), ("Objets", "bougie"), ("Objets", "lunettes"), ("Objets", "montre"),
    ("Lieux", "aéroport"), ("Lieux", "cinéma"), ("Lieux", "plage"), ("Lieux", "école"),
    ("Lieux", "hôpital"), ("Lieux", "stade"), ("Lieux", "musée"), ("Lieux", "restaurant"),
    ("Métiers", "médecin"), ("Métiers", "pilote"), ("Métiers", "pompier"), ("Métiers", "professeur"),
    ("Métiers", "cuisinier"), ("Métiers", "avocat"), ("Métiers", "journaliste"), ("Métiers", "architecte"),
    ("Loisirs", "football"), ("Loisirs", "danse"), ("Loisirs", "lecture"), ("Loisirs", "cinéma"),
    ("Loisirs", "gaming"), ("Loisirs", "natation"), ("Loisirs", "voyage"), ("Loisirs", "musique"),
    ("Nature", "volcan"), ("Nature", "océan"), ("Nature", "forêt"), ("Nature", "désert"),
    ("Nature", "orage"), ("Nature", "montagne"), ("Nature", "rivière"), ("Nature", "neige"),
    ("Transport", "avion"), ("Transport", "métro"), ("Transport", "vélo"), ("Transport", "bateau"),
    ("Transport", "train"), ("Transport", "moto"), ("Transport", "hélicoptère"), ("Transport", "bus"),
]

ROOM_TTL_HOURS = 18
_TABLE_READY = False
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _now():
    return datetime.now(timezone.utc).isoformat()


def _valid_code(value):
    value = (value or "").strip().upper()
    return value if re.fullmatch(r"[A-Z2-9]{6}", value) else None


def _clean_text(value, min_length=1, max_length=240):
    value = " ".join((value or "").strip().split())
    if not min_length <= len(value) <= max_length:
        return None
    return value


def build_role_safe_order(players, rng=None):
    """Shuffle speakers independently of secret roles.

    Every permutation is possible, including an impostor in the first or
    last position. Revealing the speaking order never reveals a role.
    """
    alive=[p for p in players if bool(p["alive"])]
    (rng if rng is not None else secrets.SystemRandom()).shuffle(alive)
    return alive


def form_marker(room,member,action):
    """An opaque, per-seat and per-action form generation, not a credential."""
    # Existing rooms keep their TTL and state. Until their next start or
    # rematch, creation time is an immutable generation for the legacy match.
    generation=room["match_nonce"] or ("legacy:"+room["created_at"])
    payload=json.dumps(["im-form-v1",room["code"],generation,int(room["round_no"]),
                        room["status"],member["player_token"],action],separators=(",",":")).encode()
    secret=current_app.secret_key
    if isinstance(secret,str):
        secret=secret.encode()
    return hmac.new(secret,payload,hashlib.sha256).hexdigest()


def fresh_form(room,member,action):
    if not session.get("handle") and guest_identity.TOKEN_KEY not in session:
        # Standalone historical engine fixture, never a production identity.
        return True
    supplied=request.form.get("im_turn","")
    return len(supplied)==64 and hmac.compare_digest(supplied.encode(),form_marker(room,member,action).encode())


def register_imposteur(app, games, game_content, db_connection, current_pseudo):
    global _TABLE_READY

    def ensure_tables():
        global _TABLE_READY
        if _TABLE_READY:
            return
        with db_connection() as conn:
            cutoff = (datetime.now(timezone.utc) - timedelta(hours=ROOM_TTL_HOURS)).isoformat()
            stale = conn.execute("SELECT code FROM im_rooms WHERE created_at < ?", (cutoff,)).fetchall()
            for row in stale:
                code = row["code"]
                conn.execute("DELETE FROM im_clues WHERE room_code = ?", (code,))
                conn.execute("DELETE FROM im_votes WHERE room_code = ?", (code,))
                conn.execute("DELETE FROM im_messages WHERE room_code = ?", (code,))
                conn.execute("DELETE FROM im_players WHERE room_code = ?", (code,))
                conn.execute("DELETE FROM im_rooms WHERE code = ?", (code,))
            conn.commit()
        _TABLE_READY = True

    def memberships():
        value = session.get("im_memberships")
        return value if isinstance(value, dict) else {}

    def remember_membership(code, token):
        value = memberships()
        value[code] = token
        session["im_memberships"] = value

    def forget_membership(code):
        value = memberships()
        value.pop(code, None)
        session["im_memberships"] = value

    def room_for(code):
        ensure_tables()
        code = _valid_code(code)
        if not code:
            return None
        with db_connection() as conn:
            row = conn.execute("SELECT * FROM im_rooms WHERE code = ?", (code,)).fetchone()
        return dict(row) if row else None

    def players_for(code):
        ensure_tables()
        with db_connection() as conn:
            rows = conn.execute(
                "SELECT player_token, name, role, alive, player_order, joined_at "
                "FROM im_players WHERE room_code = ? ORDER BY player_order ASC",
                (code,),
            ).fetchall()
        return [dict(row) for row in rows]

    def member_for(code):
        token = memberships().get(code)
        if not token:
            return None
        with db_connection() as conn:
            row = conn.execute(
                "SELECT player_token, name, role, alive, player_order "
                "FROM im_players WHERE room_code = ? AND player_token = ?",
                (code, token),
            ).fetchone()
        return dict(row) if row else None

    def locked_member(conn,code):
        """One transaction for guest proof, server SID, room and actor."""
        if not conn.postgres:
            conn.execute("BEGIN IMMEDIATE")
        is_guest=guest_identity.TOKEN_KEY in session and not session.get("handle")
        if is_guest and not guest_proof(conn):
            abort(403)
        suffix=" FOR UPDATE" if conn.postgres else ""
        room=conn.execute("SELECT * FROM im_rooms WHERE code=?"+suffix,(code,)).fetchone()
        players=[dict(p) for p in conn.execute(
            "SELECT player_token,name,role,alive,player_order FROM im_players WHERE room_code=? ORDER BY player_order ASC",(code,)
        ).fetchall()] if room else []
        member=next((p for p in players if p["player_token"]==memberships().get(code)),None)
        if is_guest and member and guest_identity._blocked(conn,member["name"].casefold().removeprefix("@").removesuffix(" (invité)")):
            abort(403)
        return room,players,member

    def update_room(conn,code,**changes):
        # Caller holds the room lock for the entire logical mutation.
        fields=("status","round_no","secret_word","category","winner","result_message","match_nonce")
        values={key:changes[key] for key in fields if key in changes}
        values["updated_at"]=_now()
        assignments=", ".join(key+"=?" for key in values)
        conn.execute("UPDATE im_rooms SET "+assignments+" WHERE code=?",(*values.values(),code))

    def delete_room(conn,code):
        for table in ("im_clues","im_votes","im_messages","im_players","im_rooms"):
            key="code" if table=="im_rooms" else "room_code"
            conn.execute("DELETE FROM "+table+" WHERE "+key+"=?",(code,))

    def next_speaker(players,already_played=()):
        return next((p for p in players if p["alive"] and p["player_token"] not in already_played),None)

    def announce_message(player,prefix=None):
        message=f"C’est au tour de {player['name']} de donner sa description."
        return f"{prefix} {message}" if prefix else message

    def reorder(conn,code,players):
        ordered=build_role_safe_order(players)
        for position,p in enumerate(ordered+[p for p in players if not p["alive"]]):
            conn.execute("UPDATE im_players SET player_order=? WHERE room_code=? AND player_token=?",(position,code,p["player_token"]))
        return ordered

    def public_rooms():
        ensure_tables()
        with db_connection() as conn:
            rooms = conn.execute(
                "SELECT * FROM im_rooms WHERE visibility = ? AND status = ? "
                "ORDER BY updated_at DESC LIMIT 30",
                ("public", "waiting"),
            ).fetchall()
            result = []
            for raw in rooms:
                room = dict(raw)
                count = conn.execute(
                    "SELECT COUNT(*) AS n FROM im_players WHERE room_code = ?",
                    (room["code"],),
                ).fetchone()["n"]
                room["player_count"] = int(count)
                if int(count) < int(room["max_players"]):
                    result.append(room)
        return result

    def generate_code(conn):
        for _ in range(200):
            code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
            if not conn.execute("SELECT code FROM im_rooms WHERE code = ?", (code,)).fetchone():
                return code
        return None

    def join_room(code):
        ensure_tables()
        guest=guest_identity.current_guest()
        pseudo=guest_identity.display_alias(guest["pseudo"]) if guest else current_pseudo()
        if not pseudo:
            return None,"Choisis d’abord un pseudo PlayBed."
        with db_connection() as conn:
            if not conn.postgres:conn.execute("BEGIN IMMEDIATE")
            if guest_identity.TOKEN_KEY in session and not session.get("handle"):
                guest=guest_proof(conn)
                if not guest or guest_identity.alias_required(guest):abort(403)
                pseudo=guest_identity.display_alias(guest["pseudo"])
            suffix=" FOR UPDATE" if conn.postgres else ""
            room=conn.execute("SELECT * FROM im_rooms WHERE code=?"+suffix,(code,)).fetchone()
            if not room:return None,"Cette salle n’existe plus."
            if room["status"]!="waiting":return None,"La partie a déjà commencé."
            players=conn.execute("SELECT * FROM im_players WHERE room_code=?",(code,)).fetchall()
            existing=next((p for p in players if p["player_token"]==memberships().get(code)),None)
            if existing:return dict(existing),None
            if len(players)>=int(room["max_players"]):return None,"Cette salle est pleine."
            norm=lambda name:name.casefold().removeprefix("@").removesuffix(" (invité)")
            if any(norm(p["name"])==norm(pseudo) for p in players):return None,"Ce pseudo est déjà présent dans cette salle."
            token=secrets.token_urlsafe(24)
            conn.execute("INSERT INTO im_players (player_token,room_code,name,role,alive,player_order,joined_at) VALUES (?,?,?,?,?,?,?)",
                         (token,code,pseudo,None,1,len(players),_now()))
            conn.execute("UPDATE im_rooms SET updated_at=? WHERE code=?",(_now(),code))
        remember_membership(code,token)
        return member_for(code),None

    def clues_for(code, round_no):
        with db_connection() as conn:
            rows = conn.execute(
                "SELECT c.player_token, c.clue, c.created_at, p.name "
                "FROM im_clues c JOIN im_players p ON p.player_token = c.player_token "
                "WHERE c.room_code = ? AND c.round_no = ? ORDER BY p.player_order ASC",
                (code, round_no),
            ).fetchall()
        return [dict(row) for row in rows]

    def votes_for(code, round_no):
        with db_connection() as conn:
            rows = conn.execute(
                "SELECT voter_token, target_token FROM im_votes "
                "WHERE room_code = ? AND round_no = ?",
                (code, round_no),
            ).fetchall()
        return [dict(row) for row in rows]

    def messages_for(code):
        with db_connection() as conn:
            rows = conn.execute(
                "SELECT name, message, created_at FROM im_messages "
                "WHERE room_code = ? ORDER BY created_at DESC LIMIT 40",
                (code,),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def check_win(conn,code,players,result_message=None):
        alive=[p for p in players if p["alive"]]
        impostors=[p for p in alive if p["role"]=="impostor"]
        citizens=[p for p in alive if p["role"]=="citizen"]
        if not impostors:
            update_room(conn,code,status="finished",winner="citizens",
                        result_message=result_message or "Tous les imposteurs ont été éliminés.")
            return True
        if len(impostors)>=len(citizens):
            update_room(conn,code,status="finished",winner="impostors",
                        result_message=result_message or "Les imposteurs sont désormais aussi nombreux que les citoyens.")
            return True
        return False

    def resolve_vote(conn,code,room,players,votes):
        alive=[p for p in players if p["alive"]]
        if len(votes)<len(alive):
            update_room(conn,code)
            return
        counts={}
        for vote in votes:
            target=vote["target_token"]
            if target!="skip":counts[target]=counts.get(target,0)+1
        message="Aucun joueur n’a été éliminé."
        if counts:
            highest=max(counts.values())
            leaders=[target for target,total in counts.items() if total==highest]
            if len(leaders)==1:
                eliminated=next((p for p in alive if p["player_token"]==leaders[0]),None)
                if eliminated:
                    conn.execute("UPDATE im_players SET alive=0 WHERE room_code=? AND player_token=?",(code,leaders[0]))
                    eliminated["alive"]=0
                    role="un imposteur" if eliminated["role"]=="impostor" else "un citoyen"
                    message=f"{eliminated['name']} a été éliminé : c’était {role}."
            else:
                message="Égalité au vote : personne n’est éliminé."
        if check_win(conn,code,players,message):
            return
        ordered=reorder(conn,code,players)
        update_room(conn,code,status="playing",round_no=int(room["round_no"])+1,
                    result_message=announce_message(ordered[0],message+" Nouveau tour."))

    original_start = app.view_functions["start_game"]

    def start_dispatch(game):
        if game == "imposteur":
            return redirect(url_for("im_home"))
        return original_start(game)

    app.view_functions["start_game"] = start_dispatch

    @app.route("/imposteur")
    def im_home():
        return render_template(
            "imposteur_home.html",
            pseudo=current_pseudo(),
            public_rooms=public_rooms(),
            error=request.args.get("error"),
            info=request.args.get("info"),
            code_value=(request.args.get("code") or "").upper(),
        )

    @app.route("/imposteur/creer", methods=["GET", "POST"])
    def im_create():
        if not current_pseudo():
            return redirect(url_for("home", need_pseudo=1) + "#player")
        error = None
        if request.method == "POST":
            visibility = request.form.get("visibility")
            try:
                max_players = int(request.form.get("max_players", "6"))
                impostor_count = int(request.form.get("impostor_count", "1"))
            except ValueError:
                max_players = 0
                impostor_count = 0

            if visibility not in {"public", "private"}:
                error = "Choisis une salle publique ou privée."
            elif not 3 <= max_players <= 12:
                error = "Choisis entre 3 et 12 joueurs."
            else:
                max_impostors = max(1, min(3, (max_players - 1) // 3))
                if not 1 <= impostor_count <= max_impostors:
                    error = f"Pour {max_players} joueurs, choisis entre 1 et {max_impostors} imposteur(s)."

            if not error:
                creator_token = secrets.token_urlsafe(24)
                now = _now()
                guest=guest_identity.current_guest()
                with db_connection() as conn:
                    if guest_identity.TOKEN_KEY in session and not session.get("handle"):
                        guest_identity._begin_write(conn)
                        guest=guest_proof(conn)
                        if not guest or guest_identity.alias_required(guest):abort(403)
                    code = generate_code(conn)
                    if not code:
                        error = "Impossible de créer une salle pour le moment."
                    else:
                        conn.execute(
                            "INSERT INTO im_rooms "
                            "(code, creator_token, visibility, status, max_players, impostor_count, "
                            "round_no, secret_word, category, winner, result_message, created_at, updated_at, match_nonce) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (
                                code, creator_token, visibility, "waiting", max_players,
                                impostor_count, 0, None, None, None, None, now, now, secrets.token_urlsafe(24),
                            ),
                        )
                        conn.execute(
                            "INSERT INTO im_players "
                            "(player_token, room_code, name, role, alive, player_order, joined_at) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (creator_token, code, guest_identity.display_alias(guest["pseudo"]) if guest else current_pseudo(), None, 1, 0, now),
                        )
                        conn.commit()
                        remember_membership(code, creator_token)
                        return redirect(url_for("im_room", code=code))

        return render_template("imposteur_create.html", pseudo=current_pseudo(), error=error)

    @app.route("/imposteur/rejoindre", methods=["POST"])
    def im_join_private():
        if not current_pseudo():
            return redirect(url_for("home", need_pseudo=1) + "#player")
        code = _valid_code(request.form.get("code"))
        if not code:
            return redirect(url_for("im_home", error="Entre un code de salle valide."))
        _, error = join_room(code)
        if error:
            return redirect(url_for("im_home", error=error, code=code))
        return redirect(url_for("im_room", code=code))

    @app.route("/imposteur/public/<code>/rejoindre", methods=["POST"])
    def im_join_public(code):
        room = room_for(code)
        if not room or room["visibility"] != "public":
            abort(404)
        if not current_pseudo():
            return redirect(url_for("home", need_pseudo=1) + "#player")
        _, error = join_room(code)
        if error:
            return redirect(url_for("im_home", error=error))
        return redirect(url_for("im_room", code=code))

    @app.route("/imposteur/<code>")
    def im_room(code):
        code = _valid_code(code)
        if not code:
            abort(404)
        room = room_for(code)
        if not room:
            abort(404)
        member = member_for(code)
        if not member:
            if room["visibility"] == "public" and room["status"] == "waiting":
                return redirect(url_for("im_home", info="Rejoins la salle publique depuis la liste."))
            return redirect(url_for("im_home", code=code, info="Entre le code pour rejoindre cette salle."))

        players = players_for(code)
        round_no = int(room["round_no"])
        clues = clues_for(code, round_no) if round_no > 0 else []
        votes = votes_for(code, round_no) if round_no > 0 else []
        member_clue = next((item for item in clues if item["player_token"] == member["player_token"]), None)
        member_voted = any(item["voter_token"] == member["player_token"] for item in votes)
        is_creator = member["player_token"] == room["creator_token"]
        alive_players = [player for player in players if bool(player["alive"])]
        return render_template(
            "imposteur_room.html",
            pseudo=current_pseudo(),
            room=room,
            players=players,
            alive_players=alive_players,
            member=member,
            is_creator=is_creator,
            clues=clues,
            votes_cast=len(votes),
            member_clue=member_clue,
            member_voted=member_voted,
            messages=messages_for(code),
            reveal_word=room["secret_word"] if member["role"] == "citizen" else None,
            im_form_markers={action:form_marker(room,member,action) for action in ("start","clue","vote","replay")},
        )

    @app.route("/imposteur/<code>/demarrer", methods=["POST"])
    def im_start(code):
        # Admit or launch under the same room-row lock as join_room. A
        # committed playing room must have roles and speech order for every
        # admitted member. Repeat clicks are a true no-op.
        ensure_tables()
        with db_connection() as conn:
            room,players,creator=locked_member(conn,code)
            if not room or not creator or creator["player_token"]!=room["creator_token"]:
                abort(403)
            if room["status"]!="waiting" or len(players)<3 or not fresh_form(room,creator,"start"):
                return redirect(url_for("im_room",code=code))
            impostor_count=min(int(room["impostor_count"]),max(1,(len(players)-1)//2))
            impostor_tokens=set(sample([p["player_token"] for p in players],k=impostor_count))
            category,word=choice(WORDS)
            for p in players:
                p.update(role="impostor" if p["player_token"] in impostor_tokens else "citizen",alive=1)
            ordered=build_role_safe_order(players)
            for position,p in enumerate(ordered):
                conn.execute("UPDATE im_players SET role=?,alive=1,player_order=? WHERE room_code=? AND player_token=?",
                             (p["role"],position,code,p["player_token"]))
            conn.execute("DELETE FROM im_clues WHERE room_code=?",(code,))
            conn.execute("DELETE FROM im_votes WHERE room_code=?",(code,))
            message=announce_message(ordered[0],"La partie commence.")
            conn.execute("""UPDATE im_rooms SET status='playing',round_no=1,secret_word=?,category=?,
                            winner=NULL,result_message=?,updated_at=?,match_nonce=? WHERE code=?""",
                         (word,category,message,_now(),secrets.token_urlsafe(24),code))
        return redirect(url_for("im_room", code=code))

    @app.route("/imposteur/<code>/indice", methods=["POST"])
    def im_clue(code):
        clue=_clean_text(request.form.get("clue"),2,40)
        with db_connection() as conn:
            room,players,member=locked_member(conn,code)
            if not room or not member or room["status"]!="playing" or not member["alive"]:
                abort(403)
            if not fresh_form(room,member,"clue"):
                return redirect(url_for("im_room",code=code))
            if not clue or clue.casefold()==str(room["secret_word"]).casefold():
                return redirect(url_for("im_room",code=code))
            round_no=int(room["round_no"])
            already={r["player_token"] for r in conn.execute("SELECT player_token FROM im_clues WHERE room_code=? AND round_no=?",(code,round_no)).fetchall()}
            turn=next_speaker(players,already)
            if not turn or turn["player_token"]!=member["player_token"]:
                return redirect(url_for("im_room",code=code))
            conn.execute("INSERT INTO im_clues (clue_token,room_code,round_no,player_token,clue,created_at) VALUES (?,?,?,?,?,?)",
                         (secrets.token_urlsafe(18),code,round_no,member["player_token"],clue,_now()))
            already.add(member["player_token"])
            following=next_speaker(players,already)
            if following:
                update_room(conn,code,result_message=announce_message(following))
            else:
                update_room(conn,code,status="voting",result_message="Tous les indices sont donnés. À vous de voter.")
        return redirect(url_for("im_room",code=code))

    @app.route("/imposteur/<code>/vote", methods=["POST"])
    def im_vote(code):
        target=request.form.get("target") or ""
        with db_connection() as conn:
            room,players,member=locked_member(conn,code)
            if not room or not member or room["status"]!="voting" or not member["alive"]:
                abort(403)
            if not fresh_form(room,member,"vote"):
                return redirect(url_for("im_room",code=code))
            if target!="skip" and target not in {p["player_token"] for p in players if p["alive"]}:
                abort(400)
            round_no=int(room["round_no"])
            votes=[dict(r) for r in conn.execute("SELECT voter_token,target_token FROM im_votes WHERE room_code=? AND round_no=?",(code,round_no)).fetchall()]
            if any(v["voter_token"]==member["player_token"] for v in votes):
                return redirect(url_for("im_room",code=code))
            conn.execute("INSERT INTO im_votes (vote_token,room_code,round_no,voter_token,target_token,created_at) VALUES (?,?,?,?,?,?)",
                         (secrets.token_urlsafe(18),code,round_no,member["player_token"],target,_now()))
            votes.append(dict(voter_token=member["player_token"],target_token=target))
            resolve_vote(conn,code,room,players,votes)
        return redirect(url_for("im_room",code=code))

    @app.route("/imposteur/<code>/chat", methods=["POST"])
    def im_chat(code):
        message=_clean_text(request.form.get("message"),1,240)
        with db_connection() as conn:
            room,players,member=locked_member(conn,code)
            if not room or not member or room["status"]=="finished":
                abort(403)
            if room["status"] in {"playing","voting"} and not member["alive"]:
                abort(403)
            if message:
                conn.execute("INSERT INTO im_messages (message_token,room_code,player_token,name,message,created_at) VALUES (?,?,?,?,?,?)",
                             (secrets.token_urlsafe(18),code,member["player_token"],member["name"],message,_now()))
                update_room(conn,code)
        return redirect(url_for("im_room",code=code))

    @app.route("/imposteur/<code>/rejouer", methods=["POST"])
    def im_replay(code):
        with db_connection() as conn:
            room,players,member=locked_member(conn,code)
            if not room or not member or member["player_token"]!=room["creator_token"]:
                abort(403)
            if room["status"]!="finished" or not fresh_form(room,member,"replay"):
                return redirect(url_for("im_room",code=code))
            conn.execute("UPDATE im_players SET role=NULL,alive=1 WHERE room_code=?",(code,))
            conn.execute("DELETE FROM im_clues WHERE room_code=?",(code,))
            conn.execute("DELETE FROM im_votes WHERE room_code=?",(code,))
            update_room(conn,code,status="waiting",round_no=0,secret_word=None,category=None,winner=None,result_message="Nouvelle partie prête.",match_nonce=secrets.token_urlsafe(24))
        return redirect(url_for("im_room",code=code))

    @app.route("/imposteur/<code>/quitter", methods=["POST"])
    def im_leave(code):
        closed=False
        with db_connection() as conn:
            room,players,member=locked_member(conn,code)
            if not room or not member:
                return redirect(url_for("im_home"))
            if member["player_token"]==room["creator_token"]:
                delete_room(conn,code)
                closed=True
            elif room["status"]=="waiting":
                conn.execute("DELETE FROM im_players WHERE room_code=? AND player_token=?",(code,member["player_token"]))
                # Preserve a contiguous admission order for the next join.
                remaining=[p for p in players if p["player_token"]!=member["player_token"]]
                for position,p in enumerate(remaining):
                    conn.execute("UPDATE im_players SET player_order=? WHERE room_code=? AND player_token=?",(position,code,p["player_token"]))
                update_room(conn,code)
            elif room["status"] in {"playing","voting"} and member["alive"]:
                conn.execute("UPDATE im_players SET alive=0 WHERE room_code=? AND player_token=?",(code,member["player_token"]))
                member["alive"]=0
                message=f"{member['name']} a quitté la partie."
                if not check_win(conn,code,players,message):
                    ordered=reorder(conn,code,players)
                    update_room(conn,code,status="playing",round_no=int(room["round_no"])+1,
                                result_message=announce_message(ordered[0],message+" Nouveau tour."))
        forget_membership(code)
        return redirect(url_for("im_home",info="La salle a été fermée.")) if closed else redirect(url_for("im_home"))

    @app.route("/imposteur/<code>/fermer", methods=["POST"])
    def im_close(code):
        with db_connection() as conn:
            room,players,member=locked_member(conn,code)
            if not room or not member or member["player_token"]!=room["creator_token"]:
                abort(403)
            delete_room(conn,code)
        forget_membership(code)
        return redirect(url_for("im_home",info="La salle a été fermée."))

    @app.route("/imposteur/<code>/etat")
    def im_state(code):
        room = room_for(code)
        member = member_for(code)
        if not room or not member:
            return jsonify({"available": False}), 404
        round_no = int(room["round_no"])
        players = players_for(code)
        alive = [player for player in players if bool(player["alive"])]
        return jsonify({
            "available": True,
            "status": room["status"],
            "round": round_no,
            "updated_at": room["updated_at"],
            "players": len(players),
            "alive": len(alive),
            "clues": len(clues_for(code, round_no)) if round_no > 0 else 0,
            "votes": len(votes_for(code, round_no)) if round_no > 0 else 0,
        })
