"""Private on-device tabletop games; no client-controlled global scores."""
from flask import abort, render_template
from core import current_pseudo

TABLETOP_GAMES={
 "dominos":dict(name="Dominos",emoji="28",tag="Stratégie",description="Relie les points identiques et vide ta main. Contre les robots ou sur le même écran."),
 "rami":dict(name="Rami",emoji="29",tag="Cartes",description="Pioche, défausse et rassemble des suites ou brelans. Affronte le robot."),
 "president":dict(name="Président",emoji="30",tag="Cartes",description="Joue des séries plus fortes, passe ou prends la main. Solo et local jusqu’à quatre."),
}
TABLETOP_CONTENT={
 "dominos":dict(headline="La chaîne de dominos",objective="Pose toutes tes pièces avant tes adversaires. En cas de blocage, le plus petit total de points gagne.",rules=["Pose un domino dont une extrémité correspond à une extrémité de la chaîne.", "Pioche ou passe si aucun coup n'est possible.", "Le premier à vider sa main gagne."],scoring="Résultat local.",tips=["Anticipe les extrémités.","Débarrasse-toi des gros dominos."],skills="Anticipation et logique."),
 "rami":dict(headline="Compose ta main gagnante",objective="Variante à sept cartes : rassemble toutes tes cartes en suites et groupes.",rules=["Pioche une carte du talon ou de la défausse.", "Défausse une carte pour revenir à sept.", "Gagne si tes sept cartes forment des suites ou groupes complets d’au moins trois."],scoring="Résultat local.",tips=["Garde les cartes qui peuvent former plusieurs motifs.","Observe les défausses."],skills="Mémoire et déduction."),
 "president":dict(headline="Premier à vider sa main",objective="Débarrasse-toi de tes cartes avant les autres.",rules=["Le 3 est la carte la plus faible et le 2 la plus forte.", "Joue une carte ou plusieurs cartes de même valeur, plus fortes que la combinaison précédente et du même nombre.", "Passe jusqu'au prochain pli. Le dernier à jouer choisit la combinaison suivante.", "Le classement suit l'ordre d'épuisement des mains."],scoring="Classement de manche local.",tips=["Garde tes paires.","Utilise les cartes fortes pour reprendre la main."],skills="Gestion de main."),
}
def register_tabletop_games(app):
 @app.get("/arcade/tabletop/<game>")
 def tabletop_game(game):
  if game not in TABLETOP_GAMES:abort(404)
  return render_template("tabletop_game.html",game=game,meta=TABLETOP_GAMES[game],rules=TABLETOP_CONTENT[game]["rules"],pseudo=current_pseudo())
