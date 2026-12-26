"""Social games for players sharing a room or a group call.

Scores, card draws, answer validation and deadlines are owned by the server.
Player answers remain private until the review phase. A human host validates
language and spoken-game rules, which the server cannot adjudicate.
"""
from collections import Counter
import math
import re
import secrets
import unicodedata

RNG = secrets.SystemRandom()
GROUP = {
    "bingo": ("Bingo", 2, 35, "Chaque joueur reçoit une grille différente. Termine une ligne, colonne ou diagonale et annonce Bingo en premier."),
    "petitbac": ("Petit Bac", 2, 60, "Écris des mots commençant par la lettre imposée. Deux points par réponse unique, un point si elle est partagée. L'hôte valide les mots."),
    "mimes": ("Mimes", 2, 60, "En face du groupe (ou en appel vidéo), mime le mot secret sans parler. Les autres écrivent leurs propositions. La première bonne réponse et le mime gagnent des points."),
    "motinterdit": ("Mot interdit", 2, 60, "En présence du groupe ou en appel vocal, décris le mot secret sans prononcer les mots interdits. Les autres écrivent leurs propositions. L'hôte valide la manche."),
}
LETTERS = list("ABCDEFGHILMNOPRSTV")
CATEGORIES = ["Prénom", "Animal", "Pays ou ville", "Objet", "Fruit ou légume", "Métier", "Sport", "Aliment", "Célébrité", "Vêtement"]
MIMES = [
    "Faire du ski", "Jouer de la batterie", "Promener un chien", "Se brosser les dents",
    "Un pingouin", "Pêcher un poisson", "Un robot", "Une girafe", "Un photographe",
    "Faire du vélo", "Gonfler un ballon", "Un gorille", "Faire du karaté", "Un robot aspirateur",
    "Jouer au tennis", "Un chat qui dort", "Manger des spaghettis", "Une poule",
    "Un chef d'orchestre", "Un astronaute", "Une autruche", "Faire du patinage",
]
TABOO = [
    ("Cinéma", "film", "écran", "acteur", "salle"),
    ("Pizza", "fromage", "tomate", "pâte", "Italie"),
    ("Montagne", "sommet", "ski", "neige", "altitude"),
    ("Téléphone", "appeler", "message", "portable", "écran"),
    ("Football", "ballon", "but", "joueur", "stade"),
    ("Restaurant", "manger", "cuisine", "serveur", "menu"),
    ("Avion", "voler", "aéroport", "pilote", "aile"),
    ("Chocolat", "cacao", "sucre", "tablette", "noir"),
    ("Hôpital", "médecin", "malade", "soigner", "infirmier"),
    ("Internet", "web", "ordinateur", "connexion", "site"),
    ("Batterie", "musique", "baguette", "instrument", "tambour"),
    ("Parapluie", "pluie", "mouillé", "ouvrir", "eau"),
    ("Mariage", "marié", "amour", "robe", "couple"),
    ("Désert", "sable", "chaleur", "dune", "sec"),
    ("Pirate", "bateau", "trésor", "mer", "capitaine"),
    ("Bibliothèque", "livre", "lire", "étagère", "silence"),
    ("Soleil", "chaud", "étoile", "lumière", "ciel"),
    ("Éléphant", "trompe", "animal", "Afrique", "oreille"),
    ("Cadeau", "anniversaire", "surprise", "offrir", "paquet"),
    ("Ascenseur", "étage", "monter", "descendre", "bouton"),
]
LINES = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if c.isalnum())


def clean_text(value):
    if not isinstance(value, str) or len(value) > 60:
        return None
    if any(unicodedata.category(c).startswith("C") for c in value):
        return None
    return " ".join(value.split())


CLASS_REVIEW_SECONDS = 30


def class_group_rule(room, rule):
    """Classroom rules differ only in who adjudicates, never player powers."""
    if "classroom" not in room:
        return rule
    game = room["game"]
    count = len(room["players"])
    if game == "petitbac":
        base = "Écris un mot par catégorie qui commence par la lettre imposée. Deux points par réponse unique, un point si elle est partagée."
        if count < 3:
            return base + " La vérification automatique porte sur la lettre et les doublons, pas sur le sens des mots. À deux, pas de vote contestataire."
        return base + " La lettre est vérifiée automatiquement. Pendant 30 secondes, une réponse peut être refusée par la majorité stricte des autres joueurs (au moins deux votes). Personne ne vote sur sa propre réponse."
    if game in ("mimes", "motinterdit"):
        base = GROUP[game][3].replace(" L'hôte valide la manche.", "")
        if count < 4:
            return base + " En classe, seule la réponse exacte est validée automatiquement. Avec moins de deux joueurs neutres, aucun arbitrage des synonymes ou des règles orales n'est possible."
        return base + " Réponse exacte validée automatiquement. Pendant 30 secondes, une majorité stricte de joueurs neutres (au moins deux, hors joueur qui fait deviner et auteur de la réponse) peut valider une autre proposition si aucun mot exact n'a été trouvé, ou retirer les points si les règles ont été enfreintes. Si plusieurs propositions atteignent la majorité, la plus ancienne l'emporte."
    return rule


def _neutral_keys(room, *excluded):
    return [k for k in room["players"] if k not in excluded]


def _quorum(neutral):
    needed = max(2, len(neutral) // 2 + 1)
    return needed if needed <= len(neutral) else None


def _voters(data, ballot, neutral):
    return set(data.get("class_votes", {}).get(ballot, ())).intersection(neutral)


def _has_quorum(data, ballot, neutral):
    needed = _quorum(neutral)
    return needed is not None and len(_voters(data, ballot, neutral)) >= needed


def _peer_vote_view(data, ballot, neutral, key, open_review):
    voters = _voters(data, ballot, neutral)
    needed = _quorum(neutral)
    return dict(can_vote=bool(open_review and key in neutral and needed is not None),
                mine=key in voters, count=len(voters), needed=needed)


def _set_class_vote(data, ballot, key, value):
    """Explicit booleans make retransmitted or double-clicked votes idempotent."""
    ballots = data.setdefault("class_votes", {})
    voters = set(ballots.get(ballot, ()))
    if value:
        voters.add(key)
    else:
        voters.discard(key)
    if voters:
        ballots[ballot] = sorted(voters)
    else:
        ballots.pop(ballot, None)


def group_review_remaining(room, now):
    """The captain cannot close an eligible class review before its window."""
    if "classroom" not in room or not room.get("turn"):
        return 0
    game = room.get("game")
    count = len(room["players"])
    if not ((game == "petitbac" and count >= 3) or
            (game in ("mimes", "motinterdit") and count >= 4)):
        return 0
    if not group_reveal(room, now):
        return 0
    # Older in-progress rooms lack the timestamp: use the existing deadline,
    # which keeps the opportunity bounded without sliding on each GET.
    start = min(room["group"].get("review_started", room["deadline"]), room["deadline"])
    return max(0, math.ceil(start + CLASS_REVIEW_SECONDS - now))


def _effective_guess(room):
    data = room["group"]
    if "classroom" not in room or data["approved"] is not None:
        return data["approved"]
    # Deterministic: when more than one alternative reaches a peer quorum,
    # the earliest submitted proposal wins. An exact match always takes priority.
    for i, guess in enumerate(data["guesses"]):
        neutral = _neutral_keys(room, data["actor"], guess["key"])
        if _has_quorum(data, "guess:" + str(i), neutral):
            return i
    return None


def _effective_disqualified(room, approved):
    data = room["group"]
    if "classroom" not in room:
        return data["disqualified"]
    if approved is None:
        return False
    neutral = _neutral_keys(room, data["actor"], data["guesses"][approved]["key"])
    return _has_quorum(data, "disqualify:" + str(approved), neutral)


def prepare_group(room, now):
    game, turn = room["game"], room["turn"]
    keys = list(room["players"])
    if turn == 1:
        if game == "petitbac": room["group_deck"] = RNG.sample(LETTERS, 5)
        elif game in ("mimes","motinterdit"):
            bank = MIMES if game == "mimes" else TABOO
            room["group_deck"] = RNG.sample(range(len(bank)), 5)
    data = room["group"] = dict(start=now)
    if game == "bingo":
        data.update(cards={key: RNG.sample(range(1,31),9) for key in keys}, draws=RNG.sample(range(1,31),30),winner=None)
    elif game == "petitbac":
        data.update(letter=room["group_deck"][turn-1], categories=RNG.sample(CATEGORIES,3), answers={}, rejected={})
    else:
        card=(MIMES if game=="mimes" else TABOO)[room["group_deck"][turn-1]]
        data.update(actor=keys[room["order"][(turn-1)%len(keys)]],
                    word=card if game=="mimes" else card[0], taboo=[] if game=="mimes" else list(card[1:]),
                    guesses=[], approved=None, disqualified=False)


def drawn_numbers(data, now):
    return data["draws"][:max(0,min(30,int(now-data["start"])))+1]


def has_line(card, draws):
    known=set(draws)
    return any(all(card[i] in known for i in line) for line in LINES)


def group_reveal(room, now):
    data=room["group"]
    if room["game"]=="bingo": return bool(data["winner"]) or now>=room["deadline"]
    if room["game"]=="petitbac": return len(data["answers"])==len(room["players"]) or now>=room["deadline"]
    return data["approved"] is not None or now>=room["deadline"]


def group_view(room, view, key, now, reveal):
    game,data=room["game"],room["group"]
    keys=list(room["players"])
    rows=view["players"]
    classroom = "classroom" in room
    review_remaining = group_review_remaining(room, now) if reveal else 0
    view.update(group_game=game,can_vote=False, mine=None,
                group_review_remaining=review_remaining)
    if game=="bingo":
        draws=drawn_numbers(data,min(now,room["deadline"]))
        # Reveal stays frozen at the successful claim, not later wall clock.
        if data.get("win_time") is not None: draws=drawn_numbers(data,data["win_time"])
        card=data["cards"].get(key)
        view.update(prompt="Dernier numéro : "+str(draws[-1]) if draws else "Premier tirage imminent",
                    bingo_draws=draws,bingo_card=card,bingo_claim=not reveal and card is not None and has_line(card,draws))
        if reveal:
            winner=data["winner"]
            view["prompt"]="Bingo de "+room["players"][winner]["name"] if winner else "Personne n'a annoncé Bingo"
            for k,row in zip(keys,rows):
                gain=3 if k==winner else 0
                row.update(gain=gain,detail="Bingo !" if gain else "Pas de bingo",score=row["score"]+gain)
        return
    if game=="petitbac":
        view.update(prompt="La lettre : "+data["letter"], letter=data["letter"], categories=data["categories"],
                    group_can_write=key in keys and key not in data["answers"] and not reveal)
        if not reveal: return
        review=[]
        for i,category in enumerate(data["categories"]):
            entries=[]
            for j,k in enumerate(keys):
                answer=data["answers"].get(k,[""]*3)[i]
                eligible=bool(normalize(answer)) and normalize(answer).startswith(normalize(data["letter"]))
                ballot = f"bac:{j}:{i}"
                neutral = _neutral_keys(room, k)
                rejected = (_has_quorum(data, ballot, neutral) if classroom else i in data["rejected"].get(k, []))
                entry = dict(seat=j,name=rows[j]["name"],text=answer,valid=eligible and not rejected,eligible=eligible,rejected=rejected)
                if classroom and eligible:
                    entry["peer"] = _peer_vote_view(data, ballot, neutral, key, review_remaining > 0)
                entries.append(entry)
            counts=Counter(normalize(e["text"]) for e in entries if e["valid"])
            for entry in entries:
                gain=(2 if counts[normalize(entry["text"])]==1 else 1) if entry["valid"] else 0
                entry["gain"]=gain
                row=rows[entry["seat"]]
                row["gain"]=row.get("gain",0)+gain
                row["score"]+=gain
                row["detail"]="Réponses"
            review.append(dict(category=category,entries=entries))
        view.update(review=review,group_judge=not classroom and key not in keys)
        return
    # Spoken games use the in-person group or an existing group call.
    actor=data["actor"]
    view.update(prompt=room["players"][actor]["name"]+(" mime !" if game=="mimes" else " décrit le mot."),
                group_can_write=key in keys and key!=actor and not reveal and sum(g["key"]==key for g in data["guesses"])<8,
                group_actor=key==actor)
    if not reveal:
        if key==actor:
            view["secret"]=("À mimer sans parler : " if game=="mimes" else "À faire deviner : ")+data["word"]
            if data["taboo"]: view["secret"]+=". Interdits : "+", ".join(data["taboo"])
        elif key in keys:
            mine=[g["text"] for g in data["guesses"] if g["key"]==key]
            view["group_guesses"]=mine
        return
    view["prompt"]="Mot secret : "+data["word"]
    if data["taboo"]: view["prompt"]+=". Interdits : "+", ".join(data["taboo"])
    approved = _effective_guess(room)
    disqualified = _effective_disqualified(room, approved)
    winner = data["guesses"][approved]["key"] if approved is not None and not disqualified else None
    guesses = []
    for i, g in enumerate(data["guesses"]):
        entry = dict(index=i,name=room["players"][g["key"]]["name"],text=g["text"],approved=i==approved)
        if classroom and data["approved"] is None:
            entry["peer"] = _peer_vote_view(data, "guess:" + str(i), _neutral_keys(room, actor, g["key"]), key, review_remaining > 0)
        guesses.append(entry)
    view.update(group_judge=not classroom and key not in keys, group_disqualified=disqualified,
                guess_review=guesses)
    if classroom and approved is not None:
        neutral = _neutral_keys(room, actor, data["guesses"][approved]["key"])
        view["group_peer_disqualify"] = dict(index=approved, **_peer_vote_view(data, "disqualify:" + str(approved), neutral, key, review_remaining > 0))
    for k,row in zip(keys,rows):
        gain=3 if k==winner else 2 if winner and k==actor else 0
        row.update(gain=gain,detail="Mime / description" if k==actor else "Proposition",score=row["score"]+gain)


def group_action(room, view, key, role, action, payload, now):
    """Return HTTP status, or None for an unrelated action."""
    if action not in ("bingo","bac","guess","judge_bac","judge_guess","disqualify","finish_group"):
        return None
    game=room["game"]
    if game not in GROUP or not room["turn"]:
        return 409
    data=room["group"]
    classroom = "classroom" in room
    participant = key in room["players"] and (role == "player" or
                    (role == "captain" and classroom and key == room.get("host")))
    classic_host = not classroom and role == "host" and key == room.get("host") and key not in room["players"]
    if action=="bingo":
        if game!="bingo" or not participant or not view.get("bingo_claim"): return 409
        data.update(winner=key,win_time=now)
        room["votes"][key]=1
    elif action=="bac":
        if game!="petitbac" or not participant or not view.get("group_can_write"): return 409
        answers=payload.get("answers")
        if not isinstance(answers,list) or len(answers)!=3: return 400
        clean=[clean_text(answer) for answer in answers]
        if any(a is None for a in clean): return 400
        data["answers"][key]=clean
        room["votes"][key]=1
        if classroom and len(data["answers"]) == len(room["players"]):
            data["review_started"] = now
    elif action=="guess":
        if game not in ("mimes","motinterdit") or not participant or not view.get("group_can_write"): return 409
        guess=clean_text(payload.get("guess"))
        if guess is None or not normalize(guess): return 400
        previous=[g for g in data["guesses"] if g["key"]==key]
        if any(normalize(g["text"])==normalize(guess) for g in previous): return 409
        data["guesses"].append(dict(key=key,text=guess))
        if normalize(guess)==normalize(data["word"]):
            data["approved"]=len(data["guesses"])-1
            if classroom:
                data["review_started"] = now
    elif action=="finish_group":
        if game not in ("mimes","motinterdit") or not classic_host or view["phase"]!="vote": return 409
        room["deadline"]=now
    elif action=="judge_bac":
        if game!="petitbac" or view["phase"] not in ("reveal","end") or not (classic_host or classroom and participant): return 409
        seat,category=payload.get("seat"),payload.get("category")
        if type(seat) is not int or type(category) is not int or not 0<=seat<len(room["players"]) or not 0<=category<3: return 400
        player=list(room["players"])[seat]
        if classroom:
            neutral = _neutral_keys(room, player)
            if key not in neutral or _quorum(neutral) is None or group_review_remaining(room, now) <= 0: return 409
            if type(payload.get("reject")) is not bool: return 400
            answer = data["answers"].get(player, [""]*3)[category]
            if not normalize(answer) or not normalize(answer).startswith(normalize(data["letter"])): return 409
            _set_class_vote(data, f"bac:{seat}:{category}", key, payload["reject"])
        else:
            rejected=data["rejected"].setdefault(player,[])
            if category in rejected: rejected.remove(category)
            else: rejected.append(category)
    elif action=="judge_guess":
        if game not in ("mimes","motinterdit") or view["phase"] not in ("reveal","end") or not (classic_host or classroom and participant): return 409
        index=payload.get("index")
        if type(index) is not int or not 0<=index<len(data["guesses"]): return 400
        if classroom:
            neutral = _neutral_keys(room, data["actor"], data["guesses"][index]["key"])
            if data["approved"] is not None or key not in neutral or _quorum(neutral) is None or group_review_remaining(room, now) <= 0: return 409
            if type(payload.get("approve")) is not bool: return 400
            _set_class_vote(data, "guess:" + str(index), key, payload["approve"])
        else:
            data["approved"]=None if data["approved"]==index else index
            # The review stays open even when the automatic exact match is revoked.
            room["deadline"]=min(room["deadline"],now)
    elif action=="disqualify":
        if game not in ("mimes","motinterdit") or view["phase"] not in ("reveal","end") or not (classic_host or classroom and participant): return 409
        if classroom:
            index = payload.get("index")
            if type(index) is not int or type(payload.get("disqualify")) is not bool: return 400
            if index != _effective_guess(room) or group_review_remaining(room, now) <= 0: return 409
            neutral = _neutral_keys(room, data["actor"], data["guesses"][index]["key"])
            if key not in neutral or _quorum(neutral) is None: return 409
            _set_class_vote(data, "disqualify:" + str(index), key, payload["disqualify"])
        else:
            data["disqualified"]=not data["disqualified"]
    return 200
