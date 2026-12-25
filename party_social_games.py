"""Public Party games. Only server-owned answers and bounded drawing data persist."""
from collections import Counter
import secrets

RNG = secrets.SystemRandom()
SOCIAL = {
    "prix": ("Prix mystère", 2, 25, "Estime le prix indicatif de l'objet. Les estimations les plus proches gagnent trois points."),
    "pop": ("Culture pop", 2, 20, "Cinéma, jeux vidéo, sport et musique : une bonne réponse rapporte deux points."),
    "majorite": ("La majorité", 2, 25, "Prédit le choix du groupe. Seule la majorité unique gagne deux points."),
    "saboteur": ("Le Saboteur", 3, 45, "Un joueur connaît le piège et tente de convaincre les autres de le choisir. Discutez puis votez."),
    "dessin": ("Dessine et devine", 2, 55, "Un joueur dessine un mot secret sur son téléphone. Les autres devinent sur le leur."),
    "encheres": ("Enchères secrètes", 2, 25, "Douze jetons pour cinq lots. Mise en secret : la plus haute mise unique gagne le lot. Toutes les mises sont dépensées."),
    "duel": ("Duel de signes", 2, 18, "Affronte un autre joueur en pierre, feuille, ciseaux. Le rival change à chaque manche."),
    "indices": ("Trois indices", 2, 30, "Trouve le mot grâce aux indices progressifs. Plus tu réponds tôt, plus tu gagnes de points."),
}
# Illustrative estimates, not live market quotes.
PRICES = [
    ("Un croissant en boulangerie", 1.4),
    ("Une paire de baskets grand public", 75),
    ("Une place de cinéma adulte", 12),
    ("Un casque audio Bluetooth milieu de gamme", 95),
    ("Un jeu de société familial neuf", 30),
    ("Une nuit en hôtel standard", 85),
    ("Un vélo de ville neuf", 300),
    ("Une pizza margherita au restaurant", 11),
    ("Un clavier mécanique grand public", 80),
    ("Une journée dans un parc d'attractions", 55),
]
POP = [
    ("Quel studio a créé Mario ?", "Nintendo", "Sega", "Capcom", "Ubisoft"),
    ("Dans quel sport utilise-t-on un volant ?", "Badminton", "Tennis", "Squash", "Golf"),
    ("Quel acteur incarne Jack dans Titanic ?", "Leonardo DiCaprio", "Brad Pitt", "Tom Cruise", "Matt Damon"),
    ("Dans Minecraft, quelle matière sert à fabriquer un portail du Nether ?", "Obsidienne", "Diamant", "Quartz", "Basalte"),
    ("Quelle équipe nationale a remporté la Coupe du monde de football 2018 ?", "France", "Croatie", "Brésil", "Allemagne"),
    ("Quel animal accompagne Aladdin ?", "Un singe", "Un perroquet", "Un chien", "Un tigre"),
    ("Quel instrument possède généralement 88 touches ?", "Piano", "Guitare", "Accordéon", "Violon"),
    ("Dans Pokémon, de quel type est Pikachu ?", "Électrik", "Feu", "Eau", "Plante"),
    ("Quel réseau social utilisait un oiseau bleu comme logo ?", "Twitter", "Snapchat", "Instagram", "Reddit"),
    ("Quel groupe a sorti Bohemian Rhapsody ?", "Queen", "ABBA", "Nirvana", "Oasis"),
    ("Quel super-héros est aussi Peter Parker ?", "Spider-Man", "Batman", "Iron Man", "Superman"),
    ("Quel film d'animation met en scène un rat cuisinier ?", "Ratatouille", "Shrek", "Cars", "Madagascar"),
    ("Quelle couleur porte le maillot du leader du Tour de France ?", "Jaune", "Rouge", "Vert", "Bleu"),
    ("Quel objet est associé à la série Star Wars ?", "Sabre laser", "Anneau magique", "Baguette magique", "Coffre pirate"),
    ("Dans quel jeu construit-on et détruit-on des blocs ?", "Minecraft", "Tekken", "Mario Kart", "Rocket League"),
    ("Combien de joueurs par équipe sont sur le terrain au basket ?", "5", "6", "7", "11"),
    ("Quelle chanteuse a sorti l'album 21 ?", "Adele", "Rihanna", "Beyoncé", "Shakira"),
    ("Quel personnage de dessin animé habite un ananas ?", "Bob l'éponge", "Scooby-Doo", "Garfield", "Bugs Bunny"),
    ("Quel jeu vidéo oppose des voitures dans un match de football ?", "Rocket League", "Fortnite", "Fall Guys", "Valorant"),
    ("Quel pays a inventé le judo ?", "Japon", "Chine", "France", "Brésil"),
    ("Quel personnage possède le marteau Mjöllnir ?", "Thor", "Hulk", "Loki", "Captain America"),
    ("Dans quel film trouve-t-on la ville Wakanda ?", "Black Panther", "Avatar", "Indiana Jones", "Interstellar"),
    ("Quel instrument possède généralement six cordes ?", "Guitare", "Violon", "Flûte", "Trompette"),
    ("Quel objet faut-il protéger dans une partie classique d'échecs ?", "Le roi", "La dame", "La tour", "Le fou"),
]
MAJORITY = [
    ("Le meilleur début de soirée ?", "Karaoké", "Soirée jeux", "Restaurant", "Cinéma"),
    ("Un mois sans l'un de ces objets :", "Téléphone", "Télévision", "Écouteurs", "Ordinateur"),
    ("Un superpouvoir à garder toute sa vie :", "Invisibilité", "Téléportation", "Vol", "Arrêter le temps"),
    ("Le pire voisin :", "Trop bruyant", "Trop curieux", "Malpoli", "Toujours en travaux"),
    ("Le voyage idéal ?", "Plage", "Montagne", "Grande ville", "Road trip"),
    ("Si le groupe ouvre un commerce :", "Restaurant", "Studio photo", "Salle de jeux", "Café"),
    ("Quel aliment pourrait disparaître sans regret ?", "Brocoli", "Olives", "Ananas", "Champignons"),
    ("Ton équipe doit survivre à une apocalypse :", "Médecin", "Cuisinier", "Ingénieur", "Sportif"),
    ("Une journée de week-end parfaite :", "Dormir", "Sortir", "Jouer", "Voyager"),
    ("Tu gagnes un concours :", "Un voyage", "Une console", "Un festival", "Un ordinateur"),
    ("Le cauchemar au restaurant :", "Attendre une heure", "Plat froid", "Erreur de commande", "Table bruyante"),
    ("À minuit, tout le groupe préfère :", "Danser", "Manger", "Jouer", "Dormir"),
]
TRAPS = [
    ("Choisissez un coffre dans le temple.", "Rubis", "Émeraude", "Saphir", "Ambre"),
    ("Choisissez une porte pour sortir du manoir.", "Bibliothèque", "Jardin", "Grenier", "Cave"),
    ("Choisissez une navette pour quitter la planète.", "Orion", "Luna", "Nova", "Atlas"),
    ("Choisissez une potion pour gagner un pouvoir.", "Brume", "Flamme", "Tempête", "Lumière"),
    ("Choisissez une île pour trouver le trésor.", "Corail", "Bambou", "Volcan", "Étoile"),
    ("Choisissez un tunnel sous la ville.", "Métro", "Égout", "Carrière", "Abri"),
    ("Choisissez une valise au casino fictif.", "Rouge", "Bleue", "Verte", "Dorée"),
    ("Choisissez un véhicule pour traverser le désert.", "Jeep", "Moto", "Buggy", "Camion"),
]
DRAW = [
    ("Un cactus", "Un sapin", "Une fleur", "Un palmier"),
    ("Un bateau", "Un avion", "Un train", "Une voiture"),
    ("Un éléphant", "Un rhinocéros", "Un hippopotame", "Une girafe"),
    ("Une pizza", "Un gâteau", "Un hamburger", "Un sandwich"),
    ("Un château", "Une maison", "Un moulin", "Une tente"),
    ("Une fusée", "Un satellite", "Une soucoupe volante", "Une montgolfière"),
    ("Un parapluie", "Un chapeau", "Un éventail", "Une chaussure"),
    ("Un violon", "Une guitare", "Un piano", "Une trompette"),
    ("Un crocodile", "Un serpent", "Un lézard", "Une tortue"),
    ("Un bonhomme de neige", "Un robot", "Un clown", "Un épouvantail"),
    ("Un vélo", "Une trottinette", "Une moto", "Un skateboard"),
    ("Un fantôme", "Un vampire", "Une momie", "Un zombie"),
]
LOTS = [
    ("Une figurine rare", 3), ("Une couronne de cristal", 5), ("Un ticket d'or", 4),
    ("Une carte collector", 2), ("Une clé du coffre", 6), ("Une montre de collection", 4),
    ("Une coupe légendaire", 5), ("Un médaillon ancien", 3), ("Un diamant fictif", 6),
]
CLUES = [
    ("Boussole", "Montre", "Carte", "Lampe", "Elle aide l'explorateur.", "Elle peut tenir dans une poche.", "Son aiguille indique le nord."),
    ("Pop-corn", "Crêpe", "Glace", "Pizza", "Il accompagne souvent une sortie.", "Il peut être sucré ou salé.", "Ses grains éclatent à la chaleur."),
    ("Piano", "Violoncelle", "Accordéon", "Guitare", "Il permet de jouer des mélodies.", "Il possède des touches.", "Il cache des cordes frappées."),
    ("Girafe", "Éléphant", "Zèbre", "Lion", "Elle vit en Afrique.", "Elle mange des feuilles.", "Son cou est exceptionnellement long."),
    ("Volcan", "Montagne", "Geyser", "Dune", "Il peut rester silencieux très longtemps.", "Il attire les visiteurs.", "Il peut rejeter de la lave."),
    ("Parapluie", "Manteau", "Chapeau", "Sac", "On le prend quand on sort.", "Il peut se plier.", "Il protège de la pluie."),
    ("Télécommande", "Clavier", "Téléphone", "Manette", "On la cherche souvent dans le salon.", "Elle fonctionne avec des boutons.", "Elle change les chaînes."),
    ("Chocolat", "Café", "Vanille", "Cannelle", "Il vient d'une plante tropicale.", "Il est souvent transformé.", "Il est fabriqué avec du cacao."),
    ("Satellite", "Avion", "Fusée", "Drone", "Il se trouve au-dessus de nous.", "Il peut transmettre des informations.", "Il tourne autour d'une planète."),
    ("Glacier", "Nuage", "Neige", "Cascade", "Il est fait d'eau.", "Il évolue très lentement.", "C'est une immense masse de glace."),
    ("Kangourou", "Koala", "Panda", "Singe", "Il vit dans l'hémisphère sud.", "Il a des pattes puissantes.", "Il porte son petit dans une poche."),
    ("Échecs", "Dominos", "Dames", "Backgammon", "On joue à deux.", "Le plateau a des cases.", "Il faut protéger le roi."),
]
BANK = {"prix": PRICES, "pop": POP, "majorite": MAJORITY, "saboteur": TRAPS, "dessin": DRAW,
        "encheres": LOTS, "duel": [None]*5, "indices": CLUES}


def prepare_social(room):
    game, turn = room["game"], room["turn"]
    if turn == 1:
        room["social_deck"] = RNG.sample(range(len(BANK[game])), 5)
    card = BANK[game][room["social_deck"][turn - 1]]
    data = room["social"] = {}
    if game == "prix":
        data.update(prompt=card[0] + " (prix indicatif de référence)", price=card[1])
        # The reference stays fixed; plausible choices vary without revealing
        # which slot contains it, or even whether an exact match is offered.
        offsets = RNG.sample([-.65,-.48,-.35,-.24,-.12,0,.12,.25,.40,.65,.90], 7)
        estimates = sorted({round(card[1]*(1+factor), 2 if card[1]<5 else 0) for factor in offsets})
        data.update(estimates=estimates, options=[f"{v:g} €" for v in estimates])
    elif game == "encheres":
        if turn == 1: room["social_budgets"] = {key:12 for key in room["players"]}
        data.update(prompt=card[0]+f" · {card[1]} points", reward=card[1], options=[str(v)+" jetons" for v in range(13)])
    elif game == "duel":
        order=room["order"]
        if len(order)%2: order=order+[-1]
        rotation=turn-1
        tail=order[1:]
        rotated=[order[0]]+tail[rotation%len(tail):]+tail[:rotation%len(tail)]
        data.update(prompt="Pierre, feuille ou ciseaux ?", options=["Pierre","Feuille","Ciseaux"], pairs=[rotated[i:i+2] for i in range(0,len(rotated),2)])
    elif game == "indices":
        options=list(card[:4]); RNG.shuffle(options)
        data.update(prompt="Trouve le mot", options=options, answer=options.index(card[0])+1, clues=card[4:], times={})
    elif game == "dessin":
        options = list(card); RNG.shuffle(options)
        data.update(prompt="Que représente le dessin ?", options=options, answer=RNG.randrange(1,5), strokes=None,
                    artist=room["order"][(turn-1)%len(room["players"])])
    else:
        options = list(card[1:]); RNG.shuffle(options)
        data.update(prompt=card[0], options=options)
        if game == "pop": data["answer"] = options.index(card[1])+1
        if game == "saboteur":
            data.update(answer=RNG.randrange(1,5), saboteur=room["order"][(turn-1)%len(room["players"])])


def social_view(room, view, me, reveal):
    game, data, votes = room["game"], room["social"], room["votes"]
    keys = list(room["players"])
    rows = view["players"]
    options = data["options"]
    view.update(prompt=data["prompt"], options=options)
    answer = data.get("answer")
    counts = Counter(votes.values())
    if game == "encheres" and me is not None and not reveal:
        budget=room["social_budgets"][keys[me]]
        view.update(secret=f"Il te reste {budget} jetons.",options=options[:budget+1])
    if game == "duel" and me is not None and not reveal:
        pair=next(pair for pair in data["pairs"] if me in pair)
        rival=pair[1] if pair[0]==me else pair[0]
        view["secret"]="Ton adversaire : "+rows[rival]["name"] if rival>=0 else "Tu es exempté de duel. Joue un signe pour obtenir un point."
    if game == "indices" and not reveal:
        revealed=1 if view["left"]>20 else 2 if view["left"]>10 else 3
        view["prompt"]=" · ".join(data["clues"][:revealed])
    if game == "dessin":
        artist = data["artist"]
        view.update(drawing=True, strokes=data["strokes"], can_draw=me==artist and data["strokes"] is None and not reveal)
        view["can_vote"] = me is not None and me != artist and data["strokes"] is not None
        if not reveal and data["strokes"] is None:
            view.update(prompt=rows[artist]["name"]+" dessine…", options=[])
        if me == artist and not reveal:
            view["secret"]="Dessine : "+options[answer-1]+". Ne trace ni lettres ni chiffres."
    if game == "saboteur" and me is not None and not reveal:
        view["secret"] = "Tu es le saboteur. Fais choisir "+options[answer-1]+" sans te trahir." if me == data["saboteur"] else "Évite le piège. Discutez ensemble avant de voter."
    if not reveal: return
    if game == "encheres":
        uniques=[v for v,n in counts.items() if v>1 and n==1]
        winner=max(uniques,default=None)
        view["prompt"]="Meilleure mise unique : "+options[winner-1] if winner else "Aucun lot remporté"
    elif game == "duel":
        view["prompt"]="Les duels sont terminés"
    elif game == "prix":
        distance = min((abs(data["estimates"][v-1]-data["price"]) for v in votes.values()), default=None)
        view["prompt"] = f"Prix de référence : {data['price']:g} €"
    elif game in ("majorite","saboteur"):
        leaders=[v for v,n in counts.items() if n==max(counts.values(),default=0)]
        majority=leaders[0] if len(leaders)==1 else None
        if game == "majorite":
            answer=majority
            view["prompt"]="Majorité : "+options[answer-1] if answer else "Égalité : aucun point"
        else:
            view["prompt"]="Le piège : "+options[answer-1]+". Saboteur : "+rows[data["saboteur"]]["name"]
    elif game == "dessin":
        view["prompt"]="Mot secret : "+options[answer-1]
    else:
        view["prompt"]="Bonne réponse : "+options[answer-1]
    for i,row in enumerate(rows):
        value=votes.get(keys[i]); gain=0
        if game == "encheres":
            gain=data["reward"] if value and value==winner else 0
            remaining=room["social_budgets"][keys[i]]-(value-1 if value else 0)
            row["detail"]=(options[value-1] if value else "Pas de mise")+f" · {remaining} restants"
        elif game == "duel" and value:
            pair=next(pair for pair in data["pairs"] if i in pair)
            rival=pair[1] if pair[0]==i else pair[0]
            rival_vote=votes.get(keys[rival]) if rival>=0 else None
            gain=1 if rival<0 else 2 if not rival_vote or (value-rival_vote)%3==1 else 0
            if rival>=0: row["detail"]=options[value-1]+" contre "+rows[rival]["name"]
        elif game == "indices":
            remaining=data["times"].get(keys[i],0)
            gain=(3 if remaining>20 else 2 if remaining>10 else 1) if value==answer else 0
        elif game == "prix" and value:
            gain=3 if abs(data["estimates"][value-1]-data["price"])==distance else 0
        elif game in ("pop","majorite"): gain=2 if value and value==answer else 0
        elif game == "saboteur":
            if i==data["saboteur"]:
                gain=3 if value and majority==answer else 0
            else:
                gain=2 if value and value!=answer else 0
        elif game=="dessin":
            if i==data["artist"]:
                gain=2 if data["strokes"] and counts[answer] else 0
                row["detail"]="Dessin"
            else: gain=2 if value==answer else 0
        row.update(number=value,gain=gain,score=row["score"]+gain)


def valid_strokes(value):
    return (isinstance(value,list) and 1 <= len(value) <= 25 and
            all(isinstance(stroke,list) and 2 <= len(stroke) <= 100 and
                all(isinstance(point,list) and len(point)==2 and
                    all(type(coordinate) is int and 0<=coordinate<=1000 for coordinate in point)
                    for point in stroke) for stroke in value))

def settle_social(room):
    if room["game"] == "encheres":
        for key, value in room["votes"].items():
            room["social_budgets"][key] -= value - 1
