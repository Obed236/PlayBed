"""Dix jeux courts, jouables sur chaque téléphone avec ou sans écran commun."""
from collections import Counter
import secrets

RNG = secrets.SystemRandom()
EXTRA = {
    "feu": ("Feu vert", 2, 13, "Attends le signal puis touche le bouton. Un faux départ vaut zéro. Les trois plus rapides gagnent 3, 2 et 1 points."),
    "pile": ("Pile à temps", 2, 16, "Au top, compte dans ta tête et arrête le chrono au temps demandé. À moins de 250 ms, tu gagnes 3 points."),
    "flash": ("Flash mémoire", 2, 17, "Mémorise la suite pendant cinq secondes. Quelle carte occupait la place demandée ?"),
    "coffre": ("Casse du siècle", 2, 18, "Sors avec un point ou tente le coffre pour quatre. Si trop de joueurs le tentent, l’alarme se déclenche."),
    "minorite": ("À contre-courant", 3, 20, "Choisis le camp le moins populaire. La minorité gagne deux points. Une égalité ou un vote unanime ne rapporte rien."),
    "portrait": ("Qui serait capable ?", 3, 23, "Vote pour un autre joueur. Si tu trouves le choix le plus populaire de la classe, tu gagnes un point."),
    "equilibre": ("Sur le fil", 2, 22, "Visez ensemble le total annoncé. Pile dessus, tout le monde gagne trois points. À un près, un point."),
    "encre": ("Encre folle", 2, 10, "Lis la consigne. Faut-il choisir le mot ou la couleur de son encre ?"),
    "foule": ("Coup d’œil", 2, 13, "Compte les disques jaunes parmi les carrés. La grille disparaît après cinq secondes."),
    "melimelo": ("Méli-mélo", 2, 15, "Les lettres ont changé de place. Retrouve le seul mot qui les utilise toutes."),
}
DILEMMAS = [
    ("Un seul pouvoir", "Respirer sous l’eau", "Marcher sur les murs"),
    ("Tu te réveilles demain…", "Invisible", "Minuscule"),
    ("Ton repas pour un mois", "Crêpes", "Pizzas"),
    ("Une semaine sans…", "Musique", "Vidéos"),
    ("Ta maison roule ou flotte ?", "Un bus aménagé", "Un voilier"),
    ("Voyage dans le temps", "Cent ans en arrière", "Cent ans plus tard"),
    ("Ton coéquipier idéal", "Un génie distrait", "Un débutant chanceux"),
    ("Toute la classe doit…", "Parler en rimes", "Marcher à reculons"),
]
PORTRAITS = [
    "Qui pourrait faire rire toute la classe sans parler ?", "Qui survivrait le plus longtemps sur une île ?",
    "Qui pourrait improviser une émission de télé ?", "Qui ouvrirait un restaurant demain ?",
    "Qui gagnerait un concours de danse ?", "Qui serait le meilleur détective ?",
    "Qui inventerait un sport improbable ?", "Qui pourrait faire le tour du monde à vélo ?",
    "Qui organiserait une fête surprise sans se faire repérer ?", "Qui écrirait un roman en une nuit ?",
]
WORDS = [
    "poulet louper pelote poteau", "orange orangeade orage dragon", "pirate partir parole partirons",
    "savane valise salade sable", "nuage bague vague plage", "tomate motard moteur tortue",
    "citron carton miroir crayon", "planche peluche panache manche", "guitare garage guirlande bagarre",
    "puzzle pizza plume puits", "cloche couche poche touche", "lapin sapin tapis patin",
]
COLORS = ["Rouge", "Bleu", "Vert", "Violet"]
BANKS = {"minorite": DILEMMAS, "portrait": PORTRAITS, "melimelo": WORDS}


def prepare(room, now):
    game, turn = room["game"], room["turn"]
    n = len(room["players"])
    if game in BANKS and turn == 1:
        room["deck"] = RNG.sample(range(len(BANKS[game])), 5)
    card = BANKS[game][room["deck"][turn - 1]] if game in BANKS else None
    data = room["challenge"] = dict(start=now, prompt="", options=[], times={})
    if game == "feu":
        data.update(signal=RNG.uniform(3, 8), options=["Appuyer"])
    elif game == "pile":
        data.update(signal=3, target=RNG.randint(30, 95) / 10, options=["Stop"])
    elif game == "flash":
        options = list("ABCDEFGH")
        data.update(options=options, sequence=RNG.sample(options, 3 + turn), index=RNG.randrange(3 + turn))
    elif game == "coffre":
        limit = RNG.randint(1, max(1, n // 2))
        data.update(limit=limit, prompt="Une seule place dans le coffre." if limit == 1 else f"{limit} places dans le coffre.", options=["Sortir", "Tenter le coffre"])
    elif game == "minorite":
        data.update(prompt=card[0], options=card[1:])
    elif game == "portrait":
        data.update(prompt=card, options=[p["name"] for p in room["players"].values()])
    elif game == "equilibre":
        target = RNG.randint(n, n * 3)
        data.update(prompt=f"Objectif collectif : {target}", target=target, options=["0", "1", "2", "3", "4"])
    elif game == "encre":
        word, ink = RNG.sample(range(4), 2)
        read = RNG.choice([True, False])
        data.update(options=COLORS, prompt="Choisis le mot" if read else "Choisis la couleur de l’encre",
                    word=COLORS[word], ink=ink, answer=1 + (word if read else ink))
    elif game == "foule":
        count = RNG.randint(6, 21)
        cells = [1] * count + [0] * (36 - count)
        RNG.shuffle(cells)
        options = sorted(RNG.sample([x for x in range(count-4, count+5) if x != count], 3) + [count])
        data.update(grid=cells, options=list(map(str, options)), answer=options.index(count)+1)
    elif game == "melimelo":
        words = card.split()
        word = RNG.choice(words)
        RNG.shuffle(words)
        letters = word
        while letters == word:
            letters = "".join(RNG.sample(word, len(word)))
        data.update(prompt=" ".join(letters.upper()), options=words, answer=words.index(word)+1)


def challenge(room, view, now, me, reveal):
    game, data = room["game"], room["challenge"]
    elapsed = now - data["start"]
    view.update(prompt=data["prompt"], options=data["options"])
    if game == "portrait" and me is not None:
        view["banned"] = me + 1
    if game == "encre":
        view.update(word=data["word"], ink=data["ink"])
    if game in ("feu", "pile"):
        ready = elapsed >= data["signal"]
        view["signal"] = ready
        view["until_signal"] = max(0, data["signal"]-elapsed)
        view["prompt"] = "TOP !" if ready else "Attends le signal…"
        if game == "pile":
            view["prompt"] += f" Objectif {data['target']:.1f} s"
            view["hide_clock"] = True
    if game in ("flash", "foule"):
        if elapsed < 5 and not reveal:
            view.update(can_vote=False, preview=True, prompt="Mémorise la suite" if game == "flash" else "Compte les disques")
            if game == "flash":
                view["sequence"] = data["sequence"]
            else:
                view["grid"] = data["grid"]
        elif game == "flash":
            view["prompt"] = f"Carte numéro {data['index'] + 1} ?"
        else:
            view["prompt"] = "Combien de disques jaunes ?"
    if not reveal:
        return
    votes, times = room["votes"], data["times"]
    counts = Counter(votes.values())
    answer = data.get("answer")
    if game == "flash":
        answer = data["options"].index(data["sequence"][data["index"]])+1
    if answer:
        view["prompt"] = "Réponse : " + data["options"][answer-1]
    if game == "equilibre":
        total = sum(v-1 for v in votes.values())
        diff = abs(total-data["target"])
        view["prompt"] += f" · Total : {total}"
    if game == "coffre":
        view["prompt"] = ("Alarme !" if counts[2] > data["limit"] else "Coffre ouvert !") + f" {counts[2]} sur {data['limit']}."
    if game == "minorite":
        view["prompt"] = f"{counts[1]} contre {counts[2]}"
    if game == "portrait" and counts:
        view["prompt"] = "En tête : " + ", ".join(data["options"][i-1] for i in counts if counts[i] == max(counts.values()))
    if game == "feu":
        order = sorted(k for k in times if times[k] >= 0)
        order.sort(key=times.get)
        view["prompt"] = "Départs et temps de réaction"
    for (key, player), row in zip(room["players"].items(), view["players"]):
        value = votes.get(key)
        gain = 0
        if value:
            if game in ("feu", "pile"):
                t = times[key]
                row["detail"] = f"{t:.2f} s" if t >= 0 else "Faux départ"
                if game == "feu":
                    gain = max(0, 3-order.index(key)) if key in order else 0
                else:
                    error = abs(t-data["target"])
                    gain = 3 if error < .25 else 2 if error < .5 else int(error < 1)
            elif game == "equilibre":
                gain = 3 if diff == 0 else int(diff == 1)
            elif game == "portrait":
                gain = int(counts[value] == max(counts.values()))
            elif game == "minorite":
                gain = 2 if counts[value] < counts[3-value] else 0
            elif game == "coffre":
                gain = 1 if value == 1 else 4 * int(counts[2] <= data["limit"])
            else:
                gain = int(value == answer)
        row.update(number=value, gain=gain, score=player["score"] + gain)
