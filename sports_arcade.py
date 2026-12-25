"""Four offline-friendly arcade titles with local records only."""
from flask import abort, render_template

SPORTS_ARCADE_GAMES = {
    "basket": {
        "name": "Basket", "emoji": "26", "tag": "Arcade",
        "description": "Dix tirs au panier. Ajuste ta trajectoire et ta puissance pour battre ton record.",
    },
    "air-hockey": {
        "name": "Air hockey", "emoji": "27", "tag": "Arcade",
        "description": "Un duel de palets contre l'ordinateur ou un ami, sur le même écran.",
    },
    "runner": {
        "name": "Runner", "emoji": "28", "tag": "Arcade",
        "description": "Saute les obstacles dans une course sans fin qui accélère à mesure que tu avances.",
    },
    "mini-golf": {
        "name": "Mini-golf", "emoji": "29", "tag": "Arcade",
        "description": "Cinq parcours avec de vrais obstacles. Choisis l'angle et la force du coup.",
    },
}
SPORTS_ARCADE_CONTENT = {
    "basket": {
        "headline": "Dix tirs, un maximum de paniers.",
        "objective": "Vise l'arceau et fais passer le ballon à travers le panier en descente.",
        "rules": ["Glisse depuis le ballon pour viser, puis relâche pour tirer.",
                  "Les petits points montrent le début de la trajectoire.",
                  "Tu peux aussi régler l'angle et la force avant de lancer.",
                  "La série compte dix tentatives, avec plusieurs positions de tir."],
        "scoring": "Chaque panier vaut un point. Le meilleur résultat est enregistré sur ton appareil.",
        "tips": ["Cherche une trajectoire en cloche.", "Le tir doit descendre dans le panier."],
        "skills": "Adresse et anticipation.",
    },
    "air-hockey": {
        "headline": "Six points pour la victoire.",
        "objective": "Propulse le palet dans le but adverse tout en protégeant le tien.",
        "rules": ["Glisse ton maillet sur ta moitié du terrain.",
                  "En solo, tu joues en bas contre un ordinateur de difficulté réglable.",
                  "À deux, deux doigts peuvent contrôler les deux côtés simultanément.",
                  "Au clavier, les flèches contrôlent le joueur du bas, ZQSD ou WASD celui du haut."],
        "scoring": "Le premier à six buts remporte la partie locale.",
        "tips": ["Un mouvement rapide accélère le palet.", "Reste près du but quand l'adversaire attaque."],
        "skills": "Coordination et réflexes.",
    },
    "runner": {
        "headline": "Jusqu'où pourras-tu courir ?",
        "objective": "Saute au bon moment pour franchir les obstacles et courir le plus loin possible.",
        "rules": ["Touche le terrain, appuie sur Sauter, espace ou flèche haut pour sauter.",
                  "La vitesse augmente progressivement.",
                  "Un choc avec un obstacle termine la partie."],
        "scoring": "La distance et les obstacles franchis sont comptés pendant la course. Le record reste local.",
        "tips": ["Attends le bon moment avant le saut.", "Anticipe la vitesse croissante."],
        "skills": "Réflexes et rythme.",
    },
    "mini-golf": {
        "headline": "Cinq trous, le moins de coups possible.",
        "objective": "Fais rouler ta balle jusqu'au trou en évitant les murs et obstacles.",
        "rules": ["Touche la balle puis glisse dans la direction du tir. Plus le mouvement est long, plus le coup est fort.",
                  "Attends que la balle s'arrête pour rejouer.",
                  "Les murs et obstacles font rebondir la balle.",
                  "Le parcours se termine après cinq trous."],
        "scoring": "Le total de coups le plus faible est le meilleur score et reste sur cet appareil.",
        "tips": ["Vise les passages libres.", "Ralentis en approchant du trou."],
        "skills": "Précision et géométrie.",
    },
}


def register_sports_arcade(app):
    from core import current_pseudo

    @app.get("/arcade/sports/<game>")
    def sports_arcade_game(game):
        if game not in SPORTS_ARCADE_GAMES:
            abort(404)
        return render_template("sports_arcade.html", game=game,
                               meta=SPORTS_ARCADE_GAMES[game], pseudo=current_pseudo())
