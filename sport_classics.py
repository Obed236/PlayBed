"""Six locally played sports games with independent rules and records."""
from flask import abort, render_template

SPORT_CLASSICS_GAMES = {
    "bowling": {"name": "Bowling", "emoji": "30", "tag": "Arcade", "description": "Dix frames pour aligner strikes et spares. Trouve le bon angle et le bon rythme."},
    "flechettes": {"name": "Fléchettes 501", "emoji": "31", "tag": "Arcade", "description": "Descends de 501 à zéro en terminant sur un double, sans dépasser."},
    "penalty": {"name": "Penalty", "emoji": "32", "tag": "Arcade", "description": "Tire et plonge face à un gardien ou à un ami dans une séance de tirs au but."},
    "billard": {"name": "Billard", "emoji": "33", "tag": "Arcade", "description": "Place tes coups, empoches les billes et joue seul ou à deux sur la même table."},
    "course-auto": {"name": "Course auto", "emoji": "34", "tag": "Arcade", "description": "Trois tours, des voitures à dépasser et un chrono à améliorer. Garde le contrôle."},
    "slalom": {"name": "Slalom", "emoji": "35", "tag": "Arcade", "description": "Descends la piste et passe entre les portes. Chaque porte manquée coûte du temps."},
}
SPORT_CLASSICS_CONTENT = {
    "bowling": {"headline": "Dix frames, jusqu'à 300 points.", "objective": "Fais tomber le maximum de quilles et utilise les bonus des strikes et spares.", "rules": ["Règle l'angle et la force, puis lance au moment où le guide oscillant est bien dirigé.", "Un strike vaut dix plus les deux lancers suivants, un spare dix plus le lancer suivant.", "Au dixième frame, strike ou spare donne des lancers bonus."], "scoring": "Le score du bowling est calculé selon les dix frames. Ton record reste local.", "tips": ["Vise légèrement à côté de la quille de tête.", "Une force excessive peut réduire la précision."], "skills": "Adresse et anticipation."},
    "flechettes": {"headline": "Pars de 501 et termine à zéro.", "objective": "Vise les zones simples, doubles ou triples et termine sur un double.", "rules": ["Chaque volée contient trois fléchettes.", "Les anneaux extérieur et intérieur multiplient le score par deux et trois.", "Si tu dépasses zéro, arrives à un ou termines sans double, la volée est annulée."], "scoring": "Réussis le 501 avec le moins de fléchettes possible. Record local.", "tips": ["Vise les triples pour descendre vite.", "Prépare le double final."], "skills": "Précision et calcul."},
    "penalty": {"headline": "Cinq tirs chacun, puis mort subite.", "objective": "Marque plus de penalties que ton adversaire en tirant et en choisissant tes plongeons.", "rules": ["Choisis l'une des cinq zones du but.", "Alterne tireur et gardien. Le gardien arrête le tir en choisissant la même zone.", "En local, les choix sont masqués avant de révéler le résultat.", "Après cinq tirs chacun, les égalités continuent par paires."], "scoring": "Un but par tir réussi, le plus grand total gagne.", "tips": ["Varie tes zones.", "Observe les habitudes adverses."], "skills": "Anticipation et réflexes."},
    "billard": {"headline": "Empoche toutes les billes de couleur.", "objective": "Fais rouler la blanche en dosant l'angle et la puissance, et utilise les bandes.", "rules": ["Glisse depuis la blanche dans la direction du tir ou règle angle et force.", "En solo, empoche les huit billes.", "À deux, une bille empochée vaut un point et permet de rejouer ; sans bille ou faute, c'est à l'autre.", "La blanche empochée est replacée et la faute est comptée."], "scoring": "En solo, moins de coups et de fautes est préférable. En local, le score des deux joueurs décide du vainqueur.", "tips": ["Vise le point de contact derrière la bille.", "Dose la force près d'une poche."], "skills": "Géométrie et adresse."},
    "course-auto": {"headline": "Trois tours à toute vitesse.", "objective": "Déplace la voiture sur la piste, évite le trafic et termine le parcours.", "rules": ["Glisse la voiture ou utilise les flèches du clavier.", "Chaque collision ralentit la voiture et ajoute une pénalité.", "Termine les trois tours et améliore ton chrono."], "scoring": "Temps total, pénalités comprises. Le meilleur temps reste local.", "tips": ["Anticipe la voie libre.", "Reste sur la chaussée."], "skills": "Réflexes et direction."},
    "slalom": {"headline": "Franchis toutes les portes.", "objective": "Dirige le skieur entre les fanions et termine la descente.", "rules": ["Glisse à gauche ou à droite, ou utilise les flèches.", "Une porte franchie entre les fanions est validée.", "Une porte manquée ajoute deux secondes au chrono."], "scoring": "Temps de course et pénalités. Le meilleur temps reste local.", "tips": ["Observe plusieurs portes à l'avance.", "Anticipe le changement de direction."], "skills": "Coordination et rythme."},
}


def register_sport_classics(app):
    from core import current_pseudo

    @app.get("/arcade/sport-classic/<game>")
    def sport_classic_game(game):
        if game not in SPORT_CLASSICS_GAMES:
            abort(404)
        return render_template("sport_classic.html", game=game,
                               meta=SPORT_CLASSICS_GAMES[game], pseudo=current_pseudo())
