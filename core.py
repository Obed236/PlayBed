from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory, make_response
from pathlib import Path
from random import choice, randint, sample
from database import db_connection, init_db, check_schema, USE_POSTGRES
from engagement import leaderboard_for
import identity_policy
import guest_identity
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone

from werkzeug.middleware.proxy_fix import ProxyFix

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
app = Flask(__name__)

_is_production = bool(
    os.environ.get("RENDER")
    or os.environ.get("PLAYBED_PRODUCTION", "").strip().lower() in {"1", "true", "yes"}
)
_secret_key = os.environ.get("SECRET_KEY")
if not _secret_key:
    if _is_production:
        raise RuntimeError("SECRET_KEY doit être configurée en production.")
    _secret_key = secrets.token_urlsafe(64)

_cookie_secure_default = "1" if _is_production else "0"
_cookie_secure = os.environ.get("SESSION_COOKIE_SECURE", _cookie_secure_default).strip().lower() not in {
    "0", "false", "no", "off"
}

app.secret_key = _secret_key
app.config.update(
    MAX_CONTENT_LENGTH=1024 * 1024,
    MAX_FORM_MEMORY_SIZE=128 * 1024,
    MAX_FORM_PARTS=200,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=_cookie_secure,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
)

# Render termine TLS devant Gunicorn. On ne fait confiance qu'au dernier proxy.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

GAMES = {
    "pendu": {
        "name": "Pendu",
        "emoji": "01",
        "description": "Retrouve un mot lettre par lettre avant d'épuiser tes 10 vies. Observe les lettres déjà proposées et essaie de terminer avec le plus de vies possible.",
        "tag": "Lettres",
    },
    "pom": {
        "name": "Plus ou Moins",
        "emoji": "02",
        "description": "Devine un nombre secret entre 0 et 100 grâce aux indices « plus » ou « moins ». Moins tu utilises d'essais, meilleur est ton score.",
        "tag": "Logique",
    },
    "vof": {
        "name": "Vrai ou Faux",
        "emoji": "03",
        "description": "Réponds à 10 affirmations de culture générale et découvre immédiatement si tu avais raison. Chaque bonne réponse rapporte des points.",
        "tag": "Culture",
    },
    "quiz": {
        "name": "Quiz Express",
        "emoji": "04",
        "description": "Teste ta culture avec 10 questions à choix multiples tirées aléatoirement. Essaie d'enchaîner les bonnes réponses et vise le sans-faute.",
        "tag": "Quiz",
    },
    "memory": {
        "name": "Memory",
        "emoji": "05",
        "description": "Retourne les cartes, mémorise leur position et retrouve les 8 paires. Ton nombre de coups et ton temps influencent ton score final.",
        "tag": "Mémoire",
    },
}


def load_words():
    path = DATA_DIR / "mots.txt"
    with path.open(encoding="utf-8") as file:
        return [line.strip().lower() for line in file if line.strip()]


def load_vof_questions():
    with (DATA_DIR / "vof.json").open(encoding="utf-8") as file:
        return json_load(file)


def load_quiz_questions():
    with (DATA_DIR / "quiz.json").open(encoding="utf-8") as file:
        return json_load(file)


def json_load(file):
    import json
    return json.load(file)


def clean_pseudo(value):
    value = (value or "").strip()
    if not 2 <= len(value) <= 20:
        return None
    if not re.fullmatch(r"[A-Za-zÀ-ÿ0-9 _-]+", value):
        return None
    return value


def current_pseudo():
    return identity_policy.player_pseudo()


def save_score(game, points, result_id=None):
    # New guest scores remain private until a proof-based account conversion.
    # A stale/claimed guest token must never fall back to old public guest rows.
    if guest_identity.TOKEN_KEY in session and not session.get("handle"):
        if game in GAMES:
            guest_identity.record_score(game, points, result_id)
        return
    pseudo = current_pseudo()
    if not pseudo or game not in GAMES:
        return
    points = max(0, min(int(points), 10000))
    guest_owner = None
    if not session.get("handle"):
        guest_owner = session.get("guest_progress")
        if not guest_owner:
            guest_owner = secrets.token_urlsafe(32)
            session["guest_progress"] = guest_owner
    with db_connection() as conn:
        conn.execute(
            "INSERT INTO scores (pseudo, game, points, created_at, guest_owner) VALUES (?, ?, ?, ?, ?)",
            (pseudo, game, points, datetime.now(timezone.utc).isoformat(), guest_owner),
        )
        conn.commit()


def new_game(game):
    if game == "pom":
        return {
            "game": game,
            "result_id": secrets.token_hex(16),
            "secret": randint(0, 100),
            "attempts": 0,
            "finished": False,
            "saved": False,
            "message": "Trouve le nombre entre 0 et 100.",
        }

    if game == "pendu":
        word = choice(load_words())
        return {
            "game": game,
            "result_id": secrets.token_hex(16),
            "word": word,
            "guessed": [],
            "lives": 10,
            "finished": False,
            "won": False,
            "saved": False,
            "message": "À toi de jouer !",
        }

    if game == "vof":
        questions = sample(load_vof_questions(), k=min(10, len(load_vof_questions())))
        return {
            "game": game,
            "result_id": secrets.token_hex(16),
            "questions": questions,
            "index": 0,
            "score": 0,
            "finished": False,
            "saved": False,
            "message": "Vrai ou faux ?",
        }

    if game == "quiz":
        questions = sample(load_quiz_questions(), k=min(10, len(load_quiz_questions())))
        return {
            "game": game,
            "result_id": secrets.token_hex(16),
            "questions": questions,
            "index": 0,
            "score": 0,
            "finished": False,
            "saved": False,
            "message": "Choisis la bonne réponse.",
        }

    if game == "memory":
        icons = ["A", "B", "C", "D", "E", "F", "G", "H"]
        return {
            "game": game,
            "result_id": secrets.token_hex(16),
            "memory_board": sample(icons + icons, k=16),
            "memory_first": None,
            "memory_matched": [],
            "memory_moves": 0,
            "memory_started_at": None,
            "finished": False,
            "saved": False,
            "message": "Retrouve les 8 paires.",
        }

    return None


@app.route("/")
def home():
    resume_ludo = False
    if session.get("ludo_last_room") and identity_policy.may_resume_room():
        from ludo_routes import resumable_code
        try:
            resume_ludo = bool(resumable_code())
        except Exception:
            # Keep the home page usable and the room pointer intact if the
            # database is temporarily unreachable.
            app.logger.exception("Impossible de vérifier la partie Ludo à reprendre")
    return render_template("index.html", games=GAMES, pseudo=current_pseudo(), resume_ludo=resume_ludo)


@app.route("/a-propos")
def about_page():
    from studio.founder_credit import public_credit
    try:
        founder_credit = public_credit()
    except Exception:
        # The public page remains usable during a temporary database outage.
        # Never substitute private creator data or a stale public name.
        app.logger.warning("Crédit fondateur momentanément indisponible")
        founder_credit = ""
    response = make_response(render_template("about.html", pseudo=current_pseudo(), founder_credit=founder_credit))
    # Also for anonymous/empty variants: withdrawing the credit must take
    # effect on a fresh visit, with no stored HTTP representation.
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    return response


@app.route("/comment-jouer")
def how_to_play_page():
    return render_template("how_to_play.html", games=GAMES, pseudo=current_pseudo())


@app.route("/faq")
def faq_page():
    return render_template("faq.html", pseudo=current_pseudo())


@app.route("/politique-confidentialite")
def privacy_page():
    return render_template("privacy.html", pseudo=current_pseudo())


@app.route("/conditions-utilisation")
def terms_page():
    return render_template("terms.html", pseudo=current_pseudo())


@app.route("/pseudo", methods=["POST"])
def set_pseudo():
    # Compatibility for bookmarked or cached legacy forms. Picking a name
    # never authenticates the player or creates an independent guest identity.
    if session.get("handle"):
        return redirect(url_for("platform_profile", _anchor="compte"))
    name = request.form.get("pseudo", "").strip().lower().removeprefix("@")
    selected = request.form.get("jeu")
    return redirect(url_for("social.account",
        pseudo=name if re.fullmatch(r"[a-z0-9_]{3,18}", name) else None,
        jeu=selected if selected in GAMES else None))


@app.route("/logout")
def clear_pseudo():
    if session.get("handle"):
        return redirect(url_for("platform_profile", _anchor="compte"))
    session.clear()
    return redirect(url_for("home"))


@app.route("/start/<game>")
def start_game(game):
    if GAMES.get(game, {}).get("arcade_endpoint"):
        return redirect(url_for(GAMES[game]["arcade_endpoint"], game=game))
    if game == "ludo":
        return redirect(url_for("ludo.home"))
    if game not in GAMES:
        return redirect(url_for("home"))
    if not current_pseudo():
        return redirect(url_for("home", need_pseudo=1, jeu=game) + "#player")
    session["current_game"] = new_game(game)
    return redirect(url_for("play_game", game=game))


@app.route("/play/<game>", methods=["GET", "POST"])
def play_game(game):
    if GAMES.get(game, {}).get("arcade_endpoint"):
        return redirect(url_for(GAMES[game]["arcade_endpoint"], game=game))
    if game == "ludo":
        return redirect(url_for("ludo.home"))
    if game not in GAMES:
        return redirect(url_for("home"))
    if not current_pseudo():
        return redirect(url_for("home", need_pseudo=1, jeu=game) + "#player")

    state = session.get("current_game")
    if not state or state.get("game") != game:
        state = new_game(game)

    if request.method == "POST" and not state.get("finished"):
        if game == "pom":
            handle_pom(state)
        elif game == "pendu":
            handle_pendu(state)
        elif game == "vof":
            handle_vof(state)
        elif game == "quiz":
            handle_quiz(state)

    if state.get("finished") and not state.get("saved") and game != "memory":
        points = calculate_points(game, state)
        guest_identity.submit_result(save_score, game, points, state)
        state["saved"] = True
        state["points"] = points

    session["current_game"] = state

    visible_word = None
    current_question = None

    if game == "pendu":
        visible_word = " ".join(
            c if (not c.isalpha() or c in state["guessed"]) else "_"
            for c in state["word"]
        )
    elif game in {"vof", "quiz"} and not state["finished"]:
        current_question = state["questions"][state["index"]]

    return render_template(
        "game.html",
        game=game,
        meta=GAMES[game],
        state=state,
        visible_word=visible_word,
        current_question=current_question,
        pseudo=current_pseudo(),
    )


def handle_pom(state):
    try:
        guess = int(request.form.get("guess", ""))
    except ValueError:
        state["message"] = "Entre un nombre valide."
        return

    if not 0 <= guess <= 100:
        state["message"] = "Le nombre doit être compris entre 0 et 100."
        return

    state["attempts"] += 1
    if guess < state["secret"]:
        state["message"] = "C'est plus !"
    elif guess > state["secret"]:
        state["message"] = "C'est moins !"
    else:
        state["finished"] = True
        state["message"] = f"Bravo ! Trouvé en {state['attempts']} essai(s)."


def handle_pendu(state):
    letter = request.form.get("letter", "").strip().lower()
    if len(letter) != 1 or not letter.isalpha():
        state["message"] = "Entre une seule lettre."
        return
    if letter in state["guessed"]:
        state["message"] = "Tu as déjà essayé cette lettre."
        return

    state["guessed"].append(letter)
    if letter not in state["word"]:
        state["lives"] -= 1
        state["message"] = "Raté !"
    else:
        state["message"] = "Bien joué !"

    hidden_left = any(
        c.isalpha() and c not in state["guessed"]
        for c in state["word"]
    )
    if not hidden_left:
        state["finished"] = True
        state["won"] = True
        state["message"] = "Bravo, tu as trouvé le mot !"
    elif state["lives"] <= 0:
        state["finished"] = True
        state["won"] = False
        state["message"] = f"Perdu. Le mot était : {state['word']}."


def handle_vof(state):
    answer = request.form.get("answer", "").lower()
    if answer not in {"vrai", "faux"}:
        return

    current = state["questions"][state["index"]]
    if answer == current["answer"]:
        state["score"] += 1
        state["message"] = "Bonne réponse !"
    else:
        state["message"] = f"Raté : la bonne réponse était {current['answer']}."

    state["index"] += 1
    if state["index"] >= len(state["questions"]):
        state["finished"] = True
        state["message"] += f" Score final : {state['score']}/{len(state['questions'])}."


def handle_quiz(state):
    answer = request.form.get("answer", "")
    current = state["questions"][state["index"]]
    if answer == current["answer"]:
        state["score"] += 1
        state["message"] = "Bonne réponse !"
    else:
        state["message"] = f"Raté : la bonne réponse était « {current['answer']} »."

    state["index"] += 1
    if state["index"] >= len(state["questions"]):
        state["finished"] = True
        state["message"] += f" Score final : {state['score']}/{len(state['questions'])}."


def calculate_points(game, state):
    if game == "pom":
        return max(100, 1200 - state["attempts"] * 70)
    if game == "pendu":
        return 0 if not state.get("won") else 500 + state["lives"] * 70
    if game in {"vof", "quiz"}:
        return state["score"] * 100
    return 0


@app.route("/api/memory-flip", methods=["POST"])
def memory_flip():
    if not current_pseudo():
        return jsonify({"ok": False, "error": "pseudo_required"}), 401

    state = session.get("current_game")
    if not isinstance(state, dict) or state.get("game") != "memory":
        return jsonify({"ok": False, "error": "memory_game_required"}), 409

    data = request.get_json(silent=True) or {}
    try:
        index = int(data.get("index"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "invalid_index"}), 400

    board = state.get("memory_board")
    matched = list(state.get("memory_matched") or [])
    if not isinstance(board, list) or len(board) != 16 or not 0 <= index < 16:
        return jsonify({"ok": False, "error": "invalid_state"}), 400
    if state.get("finished"):
        return jsonify({
            "ok": True,
            "finished": True,
            "moves": int(state.get("memory_moves", 0)),
            "seconds": int(state.get("memory_seconds", 0)),
            "points": int(state.get("points", 0)),
        })

    first_index = state.get("memory_first")
    if index in matched or index == first_index:
        return jsonify({"ok": False, "error": "card_unavailable"}), 400

    now = time.time()
    if state.get("memory_started_at") is None:
        state["memory_started_at"] = now

    # Les parties commencées avant la mise à jour gardent leurs paires.
    icon = board[index]
    if icon not in "ABCDEFGH":
        icon = "ABCDEFGH"[list(dict.fromkeys(board)).index(icon)]
    elapsed = max(0, int(now - float(state["memory_started_at"])))

    if first_index is None:
        state["memory_first"] = index
        session["current_game"] = state
        return jsonify({
            "ok": True,
            "status": "first",
            "index": index,
            "icon": icon,
            "moves": int(state.get("memory_moves", 0)),
            "seconds": elapsed,
            "finished": False,
        })

    state["memory_moves"] = int(state.get("memory_moves", 0)) + 1
    is_match = board[first_index] == icon
    state["memory_first"] = None

    if is_match:
        matched.extend([first_index, index])
        state["memory_matched"] = sorted(set(matched))
        status = "match"
    else:
        status = "mismatch"

    finished = len(state.get("memory_matched") or []) == 16
    points = None
    if finished:
        elapsed = max(1, int(now - float(state["memory_started_at"])))
        state["finished"] = True
        state["memory_seconds"] = elapsed
        if not state.get("saved"):
            points = max(100, 1800 - state["memory_moves"] * 45 - elapsed * 4)
            guest_identity.submit_result(save_score, "memory", points, state)
            state["saved"] = True
            state["points"] = points
        else:
            points = int(state.get("points", 0))

    session["current_game"] = state
    return jsonify({
        "ok": True,
        "status": status,
        "index": index,
        "icon": icon,
        "first_index": first_index,
        "matched": bool(is_match),
        "moves": int(state.get("memory_moves", 0)),
        "seconds": elapsed,
        "finished": finished,
        "points": points,
    })


@app.route("/api/memory-score", methods=["POST"])
def memory_score():
    # Ancien endpoint conservé pour les clients mis en cache, mais il ne peut plus
    # enregistrer un score fourni par le navigateur.
    return jsonify({"ok": False, "error": "server_authoritative_memory"}), 410


@app.route("/restart/<game>")
def restart_game(game):
    if GAMES.get(game, {}).get("arcade_endpoint"):
        return redirect(url_for(GAMES[game]["arcade_endpoint"], game=game))
    if game in GAMES:
        session["current_game"] = new_game(game)
        return redirect(url_for("play_game", game=game))
    return redirect(url_for("home"))


@app.route("/classement")
def leaderboard():
    overall, best_by_game = leaderboard_for(db_connection, GAMES)
    return render_template(
        "leaderboard.html",
        overall=overall,
        best_by_game=best_by_game,
        games=GAMES,
        pseudo=current_pseudo(),
    )


@app.get("/favicon.ico")
def favicon():
    return send_from_directory(BASE_DIR / "static" / "icons", "favicon.ico",
                               mimetype="image/x-icon", max_age=3600)


@app.route("/ads.txt")
def ads_txt():
    return send_from_directory(BASE_DIR, "ads.txt", mimetype="text/plain")


@app.route("/robots.txt")
def robots_txt():
    return send_from_directory(BASE_DIR, "robots.txt", mimetype="text/plain")


@app.route("/health")
def health():
    return {
        "status": "ok",
        "version": "5.5.67",
        "database": "postgresql" if USE_POSTGRES else "sqlite",
    }


@app.get("/ready")
def readiness():
    try:
        with db_connection() as conn:
            check_schema(conn)
    except Exception:
        app.logger.exception("Base PlayBed indisponible")
        return {"status": "unavailable"}, 503
    return {"status": "ok"}


if __name__ == "__main__":
    init_db()
    app.run(host=os.getenv("PLAYBED_HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 10000)), debug=False)
