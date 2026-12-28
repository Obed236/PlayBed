"""Card classics, played on-device with no public score submission."""
from flask import abort, render_template
from core import current_pseudo
CARD_CLASSICS_GAMES={
 "freecell":dict(name="FreeCell",emoji="31",tag="Cartes",description="Libère les cartes et construit quatre fondations, avec quatre cellules libres."),
 "spider":dict(name="Spider",emoji="32",tag="Cartes",description="Compose huit suites complètes du roi à l’as. Une ou deux couleurs."),
 "pyramide":dict(name="Pyramide",emoji="33",tag="Cartes",description="Associe les cartes dont la somme est treize et démantèle la pyramide."),
 "coeurs":dict(name="La Dame de pique",emoji="34",tag="Cartes",description="Évite les cœurs et la dame de pique. Quatre joueurs, trois robots."),
 "whist":dict(name="Whist",emoji="35",tag="Cartes",description="Treize plis, un atout et deux équipes. Joue avec un partenaire robot."),
 "belote":dict(name="Belote",emoji="36",tag="Cartes",description="Belote simplifiée en une donne avec atout désigné, quatre joueurs et deux équipes."),
}
CARD_CLASSICS_CONTENT={
 "freecell":dict(headline="Quatre cellules pour organiser le jeu",objective="Place les 52 cartes dans quatre fondations, de l’as au roi.",rules=["Les colonnes descendent en alternant les couleurs.", "Une cellule libre contient au plus une carte.", "Un groupe peut être déplacé si le nombre de cellules et colonnes libres le permet."],scoring="Résultat sur cet appareil.",tips=["Libère des colonnes.", "Garde les cellules disponibles."],skills="Organisation."),
 "spider":dict(headline="Huit suites à reconstituer",objective="Complète huit suites de la même couleur, du roi à l’as.",rules=["Descends les cartes d’une valeur ; seules les suites de même couleur se déplacent ensemble.", "Distribue une rangée si toutes les colonnes contiennent une carte.", "Une suite complète disparaît automatiquement."],scoring="Résultat sur cet appareil.",tips=["Garde ensemble les cartes de même couleur.","Utilise les colonnes libres pour déplacer tes suites, puis remplis-les avant de distribuer."],skills="Anticipation."),
 "pyramide":dict(headline="Treize pour effacer une paire",objective="Retire les 28 cartes de la pyramide.",rules=["Sélectionne deux cartes libres dont les valeurs totalisent treize.", "Un roi vaut treize et se retire seul.", "Tire une carte à la fois du talon ; un seul passage."],scoring="Résultat sur cet appareil.",tips=["Libère d’abord les cartes qui bloquent deux autres.","Surveille les rois."],skills="Déduction."),
 "coeurs":dict(headline="Évite les points",objective="Avoir le score le plus faible à la fin de chaque donne.",rules=["Variante sans échange initial : le deux de trèfle entame.", "Fournis la couleur demandée si possible. Au premier pli, si tu n’as pas de trèfle, évite les cœurs et la dame de pique si tu le peux. N’entame à cœur que si un cœur a déjà été joué ou s’il ne te reste que des cœurs.", "Chaque cœur vaut un point, la dame de pique treize. Prendre les 26 points donne 26 points aux trois autres."],scoring="Minimum de points par donne.",tips=["Défausse les cartes dangereuses.","Évite les plis chargés."],skills="Gestion du risque."),
 "whist":dict(headline="Treize plis, deux équipes",objective="Remporte plus de six plis avec ton partenaire.",rules=["La dernière carte distribuée détermine l’atout.", "Fournis la couleur demandée si possible.", "Le plus fort atout ou la plus forte carte de la couleur demandée remporte le pli."],scoring="L’équipe gagnante marque ses plis au-delà de six.",tips=["Compte les atouts.","Protège les cartes fortes de ton partenaire."],skills="Stratégie d’équipe."),
 "belote":dict(headline="Belote simplifiée, une donne",objective="Marque plus de points que l’autre équipe.",rules=["32 cartes, l’atout est désigné au hasard (pas d’enchères ni annonces).", "Fournis la couleur demandée, coupe si nécessaire sauf si ton partenaire est maître. Surcoupe ou monte à l’atout si possible.", "Points usuels des cartes, dix de der, bonus belote-rebelote de 20 si tu joues roi et dame d’atout."],scoring="Total des points des plis ; la plus forte équipe gagne. Sans contrat ni annonces.",tips=["Conserve les atouts maîtres.","Suis le partenaire."],skills="Mémoire et stratégie."),
}
def register_card_classics(app):
 @app.get("/arcade/card-classic/<game>")
 def card_classic_game(game):
  if game not in CARD_CLASSICS_GAMES:abort(404)
  return render_template("card_classic.html",game=game,meta=CARD_CLASSICS_GAMES[game],rules=CARD_CLASSICS_CONTENT[game]["rules"],pseudo=current_pseudo())
