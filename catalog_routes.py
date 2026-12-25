"""Presentation metadata for the curated game library (not game rules)."""
from flask import render_template

CATALOG_ORDER = ('ludo', 'puissance4', 'snake', '2048', 'reversi', 'casse-briques', 'demineur',
                 'imposteur', 'memory', 'quiz', 'pendu', 'chrono', 'action-verite', 'melange',
                 'vof', 'pom', 'calcul', 'suite', 'pair')
CATALOG_META = {
    'ludo': ('solo local online groupe', 'Solo · 2 à 4', 'Ramène tes quatre pions avant tes adversaires.'),
    'puissance4': ('solo local online groupe', 'Solo · Duo · En ligne', 'Quatre jetons alignés et la manche est à toi.'),
    'reversi': ('solo local online groupe', 'Solo · Duo · En ligne', 'Retourne les disques et contrôle les coins.'),
    '2048': ('solo', 'Solo', 'Fusionne les tuiles et bats ton record.'),
    'demineur': ('solo', 'Solo', 'Dévoile le terrain, évite les mines.'),
    'snake': ('solo local groupe', 'Solo · Duel local', 'Grandis sans te mordre la queue.'),
    'casse-briques': ('solo local groupe', 'Solo · Duel local', 'Trois vies pour démolir tous les murs.'),
    'imposteur': ('online groupe', '3 à 12 joueurs', 'Un intrus, des indices et un vote.'),
    'action-verite': ('local online groupe', 'À plusieurs', 'Des défis et des questions entre amis.'),
    'memory': ('solo', 'Solo', 'Retourne les cartes et retrouve les paires.'),
    'quiz': ('solo', 'Solo', 'Dix questions pour viser le sans-faute.'),
    'pendu': ('solo', 'Solo', 'Retrouve le mot avant de perdre tes vies.'),
    'chrono': ('solo', 'Solo', 'Arrête le chronomètre sans le voir.'),
    'melange': ('solo', 'Solo', 'Remets les lettres dans le bon ordre.'),
    'vof': ('solo', 'Solo', 'À toi de démêler le vrai du faux.'),
    'pom': ('solo', 'Solo', 'Devine le nombre avec le moins d’essais.'),
    'calcul': ('solo', 'Solo', 'Dix opérations, le plus vite possible.'),
    'suite': ('solo', 'Solo', 'Trouve le prochain nombre de la série.'),
    'pair': ('solo', 'Solo', 'Classe les nombres sans perdre le rythme.'),
}


def decorate_catalog(games):
    for slug, game in games.items():
        modes, label, short = CATALOG_META.get(slug, ('solo', 'Solo', game['description']))
        game.update(modes=modes.split(), mode_label=label, short=short)


def register_catalog_routes(app, games, current_pseudo):
    @app.route('/jeux')
    def games_catalog():
        order = [slug for slug in CATALOG_ORDER if slug in games]
        order.extend(slug for slug in games if slug not in order)
        return render_template('games.html', games=games, catalog_order=order, pseudo=current_pseudo())

    @app.route('/salles')
    def rooms_catalog():
        return render_template('rooms.html', games=games, pseudo=current_pseudo())
