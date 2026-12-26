"""Presentation metadata for the curated game library (not game rules)."""
from flask import render_template, request, url_for

# The six short drills stay accessible via a secondary library without losing records.
ARCHIVED_DRILLS = frozenset({'melange','vof','pom','calcul','suite','pair'})
CATALOG_ORDER = (
    'ludo','courrier-des-iles','echecs','bataille-navale','huit-americain','puissance4','dames','dominos','reversi','morpion','gomoku','awale','backgammon','moulin','go','hex','dames-chinoises','renard-poules','lignes-action','ataxx',
    'pong','air-hockey','basket','mini-golf','snake','blocs','casse-briques','runner','match3','bowling','flechettes','penalty','billard','course-auto','slalom','tir-arc','anneaux',
    'solitaire','freecell','spider','pyramide','rami','president','coeurs','whist','belote','yams','sudoku','2048','mahjong','demineur','sokoban','nonogramme','code-secret','taquin','mots-mystere','mots-meles','hanoi','labyrinthe','tangram','tuyaux','puzzle','futoshiki','kakuro','ponts','mots-croises','grille-mots','anagrammes','memoire-sequentielle',
    'imposteur','memory','quiz','pendu','chrono','action-verite','melange','vof','pom','calcul','suite','pair',
)
CATALOG_META = {
    'courrier-des-iles': ('solo', 'Solo', 'Livre trois colis à temps avec deux places à bord.'),
    'echecs': ('solo local online groupe', 'Solo · Duo · En ligne', 'Domine l’échiquier et mets le roi adverse mat.'),
    'dames': ('solo local online groupe', 'Solo · Duo · En ligne', 'Prises en chaîne et dames volantes sur 100 cases.'),
    'bataille-navale': ('solo online groupe', 'Solo · Duel en ligne', 'Cache ta flotte et découvre celle de ton rival.'),
    'huit-americain': ('solo local online groupe', 'Solo · 2 à 4', 'Débarrasse-toi de tes cartes avant les autres.'),
    'sudoku': ('solo', 'Solo', 'Neuf chiffres. Une seule solution.'),
    'solitaire': ('solo', 'Solo', 'Remonte les quatre familles de cartes.'),
    'pong': ('solo local groupe', 'Solo · Duel local', 'Renvoie la balle et marque sept points.'),
    'blocs': ('solo', 'Solo', 'Empile les blocs, complète les lignes.'),
    'go': ('solo local groupe', 'Solo · Duo local', 'Entoure le territoire et capture les groupes.'),
    'hex': ('solo local groupe', 'Solo · Duo local', 'Relie les deux côtés de ta couleur.'),
    'dames-chinoises': ('solo local groupe', 'Solo · Duo local', 'Traverse l’étoile par bonds.'),
    'renard-poules': ('solo local groupe', 'Solo · Duo local', 'Piège le renard ou capture les poules.'),
    'lignes-action': ('solo local groupe', 'Solo · Duo local', 'Rassemble toutes tes pièces.'),
    'ataxx': ('solo local groupe', 'Solo · Duo local', 'Clone les pièces et domine les cases.'),
    'tangram': ('solo', 'Solo', 'Assemble sept pièces dans une silhouette.'),
    'tuyaux': ('solo', 'Solo', 'Tourne les tuyaux et reconnecte les branches.'),
    'puzzle': ('solo', 'Solo', 'Recompose une illustration pièce par pièce.'),
    'futoshiki': ('solo', 'Solo', 'Respecte les inégalités entre chiffres.'),
    'kakuro': ('solo', 'Solo', 'Complète les sommes croisées.'),
    'ponts': ('solo', 'Solo', 'Relie les îles sans croiser les ponts.'),
    'mots-croises': ('solo', 'Solo', 'Résous les définitions de la grille.'),
    'grille-mots': ('solo', 'Solo', 'Relie les lettres voisines pour former des mots.'),
    'anagrammes': ('solo', 'Solo', 'Compose plusieurs mots avec les mêmes lettres.'),
    'memoire-sequentielle': ('solo', 'Solo', 'Répète des suites de couleurs de plus en plus longues.'),
    'tir-arc': ('solo', 'Solo', 'Vise le centre de la cible.'),
    'anneaux': ('solo', 'Solo', 'Dose ton lancer et attrape les piquets.'),
    'morpion': ('solo local groupe', 'Solo · Duo local', 'Trois symboles alignés pour gagner.'),
    'code-secret': ('solo', 'Solo', 'Déduis quatre couleurs en dix essais.'),
    'taquin': ('solo', 'Solo', 'Reconstitue la grille en glissant les tuiles.'),
    'match3': ('solo', 'Solo', 'Crée des cascades de gemmes et passe les niveaux.'),
    'yams': ('solo local groupe', 'Solo · Duo local', 'Cinq dés et treize combinaisons à marquer.'),
    'bowling': ('solo', 'Solo', 'Dix frames pour réaliser strikes et spares.'),
    'flechettes': ('solo', 'Solo', 'Pars de 501 et termine par un double.'),
    'penalty': ('solo local groupe', 'Solo · Duo local', 'Alterne tirs et arrêts dans une séance.'),
    'billard': ('solo local groupe', 'Solo · Duo local', 'Vise les poches et maîtrise la bille blanche.'),
    'course-auto': ('solo', 'Solo', 'Termine trois tours en évitant les voitures.'),
    'slalom': ('solo', 'Solo', 'Franchis les portes sans pénalité.'),
    'basket': ('solo', 'Solo', 'Vise le panier et enchaîne les tirs.'),
    'air-hockey': ('solo local groupe', 'Solo · Duo local', 'Frappe le palet et marque dans le but adverse.'),
    'runner': ('solo', 'Solo', 'Saute les obstacles et cours le plus loin possible.'),
    'mini-golf': ('solo', 'Solo', 'Maîtrise tes coups et termine les parcours.'),
    'sokoban': ('solo', 'Solo', 'Pousse les caisses jusqu’aux bons emplacements.'),
    'nonogramme': ('solo', 'Solo', 'Déduis l’image en suivant les indices de lignes.'),
    'mahjong': ('solo', 'Solo', 'Associe les tuiles libres et vide le plateau.'),
    'gomoku': ('solo local groupe', 'Solo · Duo local', 'Aligne cinq pions sur le plateau.'),
    'awale': ('solo local groupe', 'Solo · Duo local', 'Sème tes graines et capture celles de ton rival.'),
    'backgammon': ('solo local groupe', 'Solo · Duo local', 'Fais sortir tes pions avant ton adversaire.'),
    'moulin': ('solo local groupe', 'Solo · Duo local', 'Forme des moulins et capture des pions.'),
    'mots-mystere': ('solo', 'Solo', 'Déduis le mot en six essais.'),
    'mots-meles': ('solo', 'Solo', 'Retrouve les mots cachés dans la grille.'),
    'hanoi': ('solo', 'Solo', 'Déplace la tour sans poser un disque lourd sur un petit.'),
    'labyrinthe': ('solo', 'Solo', 'Cherche la sortie du labyrinthe.'),
    'dominos': ('solo local groupe', 'Solo · Local', 'Pose tes dominos et bloque tes rivaux.'),
    'freecell': ('solo', 'Solo', 'Libère quatre cellules et empile les familles.'),
    'spider': ('solo', 'Solo', 'Complète les suites du roi à l’as.'),
    'pyramide': ('solo', 'Solo', 'Retire les cartes dont la somme vaut treize.'),
    'coeurs': ('solo', 'Solo contre robots', 'Évite les cœurs et la dame de pique.'),
    'whist': ('solo', 'Solo contre robots', 'Remporte le plus de plis avec ton partenaire.'),
    'belote': ('solo', 'Solo contre robots', 'Joue les atouts et gagne les plis en équipe.'),
    'rami': ('solo', 'Solo', 'Organise les cartes en séries et suites.'),
    'president': ('solo local groupe', 'Solo · Local', 'Joue tes cartes et termine le premier.'),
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
        game.update(modes=modes.split(), mode_label=label, short=short, curated=slug not in ARCHIVED_DRILLS)


def party_library():
    from party_games import PARTY_GAMES
    from party_social_games import SOCIAL
    from party_extra_games import EXTRA_PARTY
    try:
        from party_group_games import GROUP as GROUP_GAMES
    except ImportError:
        GROUP_GAMES = {}
    entries = {}
    for i, (slug, info) in enumerate(PARTY_GAMES.items(), 1):
        url = url_for('rooms_catalog', jeu='party', party_game=slug)
        entries['party-' + slug] = dict(name=info[0], emoji=f'P{i:02d}', tag='Soirée',
            description=info[3], short=info[3], modes=['online','groupe'],
            mode_label=f'{info[1]} à 25 joueurs', new_release=slug in SOCIAL or slug in GROUP_GAMES or slug in EXTRA_PARTY,
            curated=True, play_url=url, rules_url=url, rules_label='Salon')
    return entries


def register_catalog_routes(app, games, current_pseudo):
    @app.route('/jeux')
    def games_catalog():
        archive = request.args.get('collection') == 'mini-defis'
        order = [slug for slug in CATALOG_ORDER if slug in games]
        order.extend(slug for slug in games if slug not in order)
        order = [slug for slug in order if (slug in ARCHIVED_DRILLS) == archive]
        library = dict(games)
        if not archive:
            party_entries = party_library()
            library.update(party_entries)
            order.extend(party_entries)
        return render_template('games.html', games=library, catalog_order=order,
                               archive=archive, pseudo=current_pseudo())
