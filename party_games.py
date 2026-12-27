"""Règles des jeux Party. Seule la vue du destinataire contient sa consigne."""
from collections import Counter
import secrets
from class_games import EXTRA, prepare, challenge
from party_social_games import SOCIAL, prepare_social, social_view
from party_group_games import GROUP, prepare_group, group_reveal, group_view, class_group_rule
from party_extra_games import EXTRA_PARTY, prepare_extra, extra_reveal, extra_view

GAMES = {
    "solo": ("Solo ou zéro", 2, 20, "Choisis un nombre. Tu gagnes sa valeur si personne d’autre ne le joue."),
    "alibi": ("Alibi", 3, 60, "Racontez votre soirée à tour de rôle sans nommer le lieu. Votez pour la personne dont le récit ne colle pas."),
    "double": ("Double Jeu", 3, 45, "Deux joueurs reçoivent des missions opposées. Discutez puis votez. La majorité donne un point à son équipe."),
    "mot": ("Dernier Mot", 2, 15, "Trouve le bon mot avant la fin. Une erreur t’élimine. Le temps diminue à chaque manche."),
    "amis": ("Qui me connaît ?", 2, 25, "Une personne répond pour elle-même. Les autres gagnent un point en devinant son choix."),
}
GAMES.update(EXTRA)
ALL_GAMES = {**GAMES, **SOCIAL, **GROUP, **EXTRA_PARTY}
# Legacy IDs remain available to persisted rooms and class mode.
PARTY_GAMES = {key: ALL_GAMES[key] for key in ("solo", *SOCIAL, *GROUP, *EXTRA_PARTY, "alibi", "amis", "coffre", "portrait", "feu", "flash", "double")}
PLACES = [
    ("une laverie", "un pressing"), ("une gare", "un aéroport"),
    ("une patinoire", "une piste de ski"), ("un cinéma", "un théâtre"),
    ("une boulangerie", "une crêperie"), ("une piscine", "une plage"),
    ("une bibliothèque", "une librairie"), ("une fête foraine", "un parc aquatique"),
]
DILEMMAS = [
    ("Le dernier train vient de partir.", "Marcher deux heures", "Dormir à la gare"),
    ("Le groupe gagne un voyage.", "Une île déserte", "Une ville immense"),
    ("Il ne reste qu’un billet.", "Tirer au sort", "Vendre le billet"),
    ("Vous ouvrez un restaurant.", "Un seul plat parfait", "Un menu différent chaque jour"),
    ("Une soirée sans téléphone.", "Un karaoké", "Un tournoi de cartes"),
    ("Un refuge pour la nuit.", "Un château hanté", "Une tente sous la pluie"),
]
QUESTIONS = [
    ("Mon animal préféré ?", "Chien", "Chat", "Dauphin", "Cheval"),
    ("Mon dessert ?", "Glace", "Tarte", "Crêpe", "Mousse au chocolat"),
    ("Mon premier choix au karaoké ?", "Rap", "Rock", "Pop", "Soul"),
    ("Ma saison préférée ?", "Printemps", "Été", "Automne", "Hiver"),
    ("Mon petit-déjeuner ?", "Tartines", "Céréales", "Omelette", "Rien"),
    ("Ma boisson ?", "Thé", "Café", "Jus", "Eau"),
    ("Ma matière préférée ?", "Sport", "Sciences", "Langues", "Arts"),
    ("Le lieu de mes vacances ?", "Montagne", "Mer", "Campagne", "Ville"),
    ("Mon moyen de transport ?", "Vélo", "Voiture", "Train", "Marche"),
    ("Mon jeu favori ?", "Cartes", "Stratégie", "Quiz", "Sport"),
    ("Mon jour préféré ?", "Vendredi", "Samedi", "Dimanche", "Lundi"),
    ("Mon rêve ?", "Explorer", "Créer", "Diriger", "Enseigner"),
    ("Je choisis un instrument", "Piano", "Guitare", "Batterie", "Violon"),
    ("Mon cadeau idéal ?", "Un livre", "Des places de concert", "Un voyage", "Une surprise"),
    ("Ma couleur ?", "Rouge", "Bleu", "Vert", "Noir"),
    ("Mon sport ?", "Football", "Natation", "Basket", "Tennis"),
    ("À minuit je suis…", "Au lit", "Sur un jeu", "En cuisine", "En soirée"),
    ("Mon samedi idéal ?", "Une grasse matinée", "Une randonnée", "Un match", "Un concert"),
    ("Je commande quoi ?", "Une pizza", "Un burger", "Des sushis", "Un plat maison"),
    ("Mon superpouvoir ?", "Voler", "Lire les pensées", "Arrêter le temps", "Me téléporter"),
    ("Mon pire réveil ?", "Un appel", "Des travaux", "Le soleil", "Une alarme"),
    ("Mon plus gros défaut ?", "En retard", "Trop bavard", "Têtu", "Impatient"),
    ("Je gagne un voyage. Je pars où ?", "Tokyo", "Dakar", "Rio", "Rome"),
    ("Mon genre de film ?", "Horreur", "Comédie", "Action", "Science-fiction"),
    ("Mon rôle en soirée ?", "DJ", "Photographe", "Danseur", "Cuistot"),
]
WORDS = [
    ("Contraire de « rare »", "Fréquent", "Discret", "Fragile", "Précieux"),
    ("Synonyme de « bref »", "Court", "Large", "Profond", "Calme"),
    ("Qui vit la nuit", "Nocturne", "Diurne", "Matinal", "Solaire"),
    ("Un mot pour la peur de l’eau", "Aquaphobie", "Acrophobie", "Agoraphobie", "Arachnophobie"),
    ("Lequel est un verbe ?", "Cueillir", "Cueilleur", "Cueillette", "Cuillère"),
    ("Qui mange de tout", "Omnivore", "Herbivore", "Carnivore", "Granivore"),
    ("Lequel est un palindrome ?", "Radar", "Radio", "Rideau", "Radeau"),
    ("Quelle orthographe est correcte ?", "Accueil", "Acceuil", "Accueuil", "Acueil"),
    ("Synonyme de « téméraire »", "Audacieux", "Timide", "Sage", "Distrait"),
    ("Qui parle plusieurs langues", "Polyglotte", "Polygone", "Polyphone", "Polychrome"),
    ("Quel mot désigne un petit ruisseau ?", "Ru", "Rue", "Roue", "Roux"),
    ("Quel mot ne change pas au pluriel ?", "Nez", "Feu", "Bail", "Bijou"),
]
BANKS = {"alibi": PLACES, "double": DILEMMAS, "amis": QUESTIONS, "mot": WORDS}
RNG = secrets.SystemRandom()


def begin(room, now):
    game, turn = room["game"], room["turn"]
    count = len(room["players"])
    if turn == 1:
        room["order"] = RNG.sample(range(count), count)
        room["deck"] = RNG.sample(range(len(BANKS[game])), 5) if game in BANKS else []
        if game == "amis":
            room["deck"] = RNG.sample(range(len(QUESTIONS)), len(QUESTIONS))
    if game in EXTRA:
        prepare(room, now)
    if game in SOCIAL:
        prepare_social(room)
    if game in GROUP:
        prepare_group(room, now)
    if game in EXTRA_PARTY:
        prepare_extra(room, now)
    seconds = ALL_GAMES[game][2]
    if game=="village": seconds=35
    if game == "mot":
        seconds -= 2 * (turn - 1)
        room["options"] = RNG.sample(range(1, 5), 4)
    elif game == "double":
        room["agents"] = RNG.sample(range(count), 2)
    room["deadline"] = now + seconds


def snapshot(room, now, key):
    # Presentation-only shallow projection. All game actions, membership,
    # moderation and stored names use the original room and opaque keys.
    if isinstance(room.get("guest_nonce"), str) and len(room["guest_nonce"]) == 43:
        from guest_identity import display_alias
        room = dict(room, players={k: dict(p, name=display_alias(p["name"])) if k.startswith("guest:") else p
                                   for k,p in room["players"].items()})
    game = room.get("game", "solo")
    title, minimum, _, rule = ALL_GAMES[game]
    if game in GROUP:
        rule = class_group_rule(room, rule)
    votes, turn = room["votes"], room["turn"]
    keys = list(room["players"])
    rows = [dict(p, me=k == key, ready=k in votes) for k, p in room["players"].items()]
    active = [i for i, p in enumerate(rows) if not p.get("out")]
    me = keys.index(key) if key in keys else None
    rounds = len(rows) if game == "amis" else 1 if game in ("telephone", "village") else 5
    view = dict(game=game, title=title, rule=rule, minimum=minimum, phase="lobby",
                turn=turn, rounds=rounds, match=room["match"], players=rows, left=0,
                mine=votes.get(key), can_vote=me in active, prompt="", secret="", options=[],
                banned=None, maximum=9 if len(rows) > 6 else 6)
    if not turn:
        return view
    reveal = now >= room["deadline"] or len(votes) == len(active)
    if game in GROUP:
        reveal = group_reveal(room, now)
    if game in EXTRA_PARTY:
        reveal = extra_reveal(room, now)
    view.update(phase=("end" if turn == rounds else "reveal") if reveal else "vote",
                left=max(0, room["deadline"] - now))
    if game in EXTRA_PARTY:
        extra_view(room, view, key, now, reveal)
        return view
    if game in GROUP:
        group_view(room, view, key, now, reveal)
        return view
    if game in SOCIAL:
        social_view(room, view, me, reveal)
        return view
    if game in EXTRA:
        challenge(room, view, now, me, reveal)
        return view
    target = room.get("order", [0])[(turn - 1) % len(rows)] if game != "solo" else None
    card = BANKS[game][room["deck"][turn - 1]] if game in BANKS else None
    counts = Counter(votes.values())
    answer = None
    if game == "solo":
        view["options"] = [str(i + 1) for i in range(view["maximum"])]
    elif game == "alibi":
        view.update(prompt="Qui invente son alibi ?", options=[p["name"] for p in rows])
        if me is not None:
            view["banned"] = me + 1
            view["secret"] = ("Tu bluffes. Fais croire que tu étais à " + card[1] + "."
                              if me == target else "Tu étais à " + card[0] + ".")
        if reveal:
            answer = target + 1
            view["prompt"] = rows[target]["name"] + " bluffait. Le groupe était à " + card[0] + "."
    elif game == "double":
        view.update(prompt=card[0], options=card[1:])
        if me in room["agents"]:
            view["secret"] = "Fais gagner ce choix sans te dévoiler : " + card[1 + room["agents"].index(me)]
        elif me is not None:
            view["secret"] = "Essaie de prévoir le choix majoritaire."
        if reveal:
            answer = 1 if counts[1] > counts[2] else 2 if counts[2] > counts[1] else None
            view["prompt"] = ("Majorité pour " + card[answer] if answer else "Égalité, aucun point") + ". " + " · ".join(
                rows[i]["name"] + " défendait « " + card[j + 1] + " »" for j, i in enumerate(room["agents"]))
    elif game == "amis":
        view.update(prompt=rows[target]["name"] + " · " + card[0], options=card[1:])
        if me == target:
            view["secret"] = "À toi de répondre pour toi-même."
        if reveal:
            answer = votes.get(keys[target])
            view["prompt"] = rows[target]["name"] + (" a choisi « " + card[answer] + " »." if answer else " n’a pas répondu.")
    elif game == "mot":
        view.update(prompt=card[0], options=[card[i] for i in room["options"]])
        if reveal:
            answer = room["options"].index(1) + 1
            view["prompt"] = "Bonne réponse : " + card[1]
    if not reveal:
        return view
    for i, row in enumerate(rows):
        value = votes.get(keys[i])
        gain = int(bool(value) and value == answer)
        if game == "solo":
            gain = value if value and counts[value] == 1 else 0
        elif game == "amis" and i == target:
            gain = 0
        elif game == "double" and i in room["agents"]:
            gain = int(bool(value) and answer == room["agents"].index(i) + 1)
        elif game == "alibi" and i == target:
            gain = int(bool(value) and counts[answer] * 2 <= len(rows) - 1)
        elif game == "mot":
            row["out"] = not gain
        row.update(number=value, gain=gain, score=row["score"] + gain)
    if game == "mot" and sum(not p["out"] for p in rows) <= 1:
        view["phase"] = "end"
    return view
