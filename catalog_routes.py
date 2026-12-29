"""Presentation metadata for the curated game library (not game rules)."""
import math
import re
import unicodedata

from flask import jsonify, redirect, render_template, request, url_for

# The six short drills stay accessible via a secondary library without losing records.
ARCHIVED_DRILLS = frozenset({'melange','vof','pom','calcul','suite','pair'})
CATALOG_ORDER = (
    'ludo','courrier-des-iles','reflets-polaires','forge-des-marees','orbite-fugace','garde-des-caps','prismes-de-minuit','mots-en-cascade','col-azur','ligne-de-brume','jardins-en-terrasses','brume-et-boussole','passerelle-des-lettres','balancier-acier','engrenages-du-moulin','coffre-des-archivistes','fabrique-des-mots','brigade-des-braises','elan-de-corde','vents-de-cuivre','la-veine-bleue','provinces-en-couleurs','marche-aux-epices','quatre-familles','aiguillages-du-soir','curling-des-glaces','tempo-du-fleuret','ordre-du-defile','perles-des-abysses','motifs-de-mots','cuisine-en-cadence','skate-des-dunes','mosaiques-rivales','grand-plongeon','safari-des-cimes','signaux-du-port','duel-des-greniers','syllabes-en-file','tours-de-la-ville','tournee-du-cavalier','expressions-en-scene','solitaire-de-billes','duel-des-passages','atelier-des-plis','toits-du-soleil','depeches-codees','rosace-des-eclats','circuit-des-citernes','duel-des-derives','imprimerie-des-mots','ricochets-du-quai','le-poids-du-doute','les-encheres-du-phare','le-de-des-cimes','fils-de-minuit','encre-vagabonde','duel-des-deux-rives','sablier-de-brume','jardin-des-saisons','atelier-des-temperatures','atelier-des-aimants','cartographe-des-echos','duel-de-nim','points-et-carres','rectangles-a-chiffres','atelier-des-tamis','boucle-des-perles','grille-binaire','golf-des-cartes','tentes-et-arbres','archipel-des-lagunes','cribbage','cases-effacees','fuseaux-en-escale','poursuite-sur-piste','leviers-en-equilibre','duel-des-blasons','recto-verso-des-sommes','phares-en-veille','chemin-des-nombres','telegraphe-des-lucioles','passages-divisibles','pyramide-des-ecarts','quai-suspendu','point-de-fuite','dominos-du-registre','etoiles-des-secteurs','boucle-du-robot','tri-des-wagons','vitraux-fragmentes','tour-du-potier','reliefs-en-projection','galaxies-symetriques','lanternes-du-ravin','tissage-des-rubans','malles-du-depart','vigies-du-marche','eclat-repere','juste-instant','dalles-du-givre','monnaie-du-comptoir','echecs','bataille-navale','huit-americain','puissance4','dames','dominos','reversi','morpion','gomoku','awale','backgammon','moulin','go','hex','dames-chinoises','renard-poules','lignes-action','ataxx',
    'pong','air-hockey','basket','mini-golf','snake','blocs','casse-briques','runner','match3','bowling','flechettes','penalty','billard','course-auto','slalom','tir-arc','anneaux',
    'solitaire','freecell','spider','pyramide','rami','president','coeurs','whist','belote','yams','sudoku','2048','mahjong','demineur','sokoban','nonogramme','code-secret','taquin','mots-mystere','mots-meles','hanoi','labyrinthe','tangram','tuyaux','puzzle','futoshiki','kakuro','ponts','mots-croises','grille-mots','anagrammes','memoire-sequentielle',
    'imposteur','memory','quiz','pendu','chrono','action-verite','melange','vof','pom','calcul','suite','pair',
)
CATALOG_META = {
    'courrier-des-iles': ('solo', 'Solo', 'Livre trois colis à temps avec deux places à bord.'),
    'reflets-polaires': ('solo', 'Solo', 'Guide deux explorateurs vers leurs abris en miroir.'),
    'forge-des-marees': ('solo', 'Solo', 'Répartis les lingots entre deux forges sans débordement.'),
    'orbite-fugace': ('solo', 'Solo', 'Traverse des anneaux en mouvement pour piloter ta navette.'),
    'garde-des-caps': ('solo', 'Solo', 'Défends cinq caps face au robot avec quatre pièces.'),
    'prismes-de-minuit': ('solo', 'Solo', 'Oriente les miroirs pour éclairer trois cristaux.'),
    'mots-en-cascade': ('solo', 'Solo', 'Relie deux mots grâce à un fragment de lettres.'),
    'col-azur': ('solo', 'Solo', 'Gravis trois parcours cyclistes en dosant tes efforts.'),
    'ligne-de-brume': ('solo', 'Solo', 'Ramène trois poissons en maîtrisant la tension du fil.'),
    'jardins-en-terrasses': ('solo', 'Solo', 'Assortis les bords des parcelles et respecte la bordure.'),
    'brume-et-boussole': ('solo', 'Solo', 'Tiens voiles, vivres et moral en équilibre dix nuits.'),
    'balancier-acier': ('solo', 'Solo', 'Déplace le contrepoids et garde la poutre stable malgré les charges.'),
    'passerelle-des-lettres': ('solo', 'Solo', 'Change une lettre à la fois pour relier deux mots.'),
    'engrenages-du-moulin': ('solo', 'Solo', 'Pose les roues du stock sans dépasser la vitesse des axes.'),
    'coffre-des-archivistes': ('solo', 'Solo', 'Cinq déclarations, un menteur : retrouve la clé du coffre.'),
    'fabrique-des-mots': ('solo', 'Solo', 'Assemble début, racine et fin pour fabriquer le mot.'),
    'brigade-des-braises': ('solo', 'Solo', 'Anticipe le vent, maîtrise le feu et sauve les bâtiments.'),
    'elan-de-corde': ('solo', 'Solo', 'Prends de l’élan pour saisir les ancrages et atteindre l’arrivée.'),
    'vents-de-cuivre': ('solo', 'Solo', 'Planifie ton vol et livre les deux lettres.'),
    'la-veine-bleue': ('solo', 'Solo', 'Gère tes descentes et rapporte 30 points virtuels, sans pari ni achat.'),
    'provinces-en-couleurs': ('solo', 'Solo', 'Colorie chaque province en respectant ses voisines et les quotas.'),
    'marche-aux-epices': ('solo', 'Solo', 'Gère ton étal et une bourse virtuelle pendant six jours.'),
    'quatre-familles': ('solo', 'Solo', 'Réunis seize mots en quatre familles de quatre.'),
    'aiguillages-du-soir': ('solo', 'Solo', 'Guide les convois vers leurs gares en évitant les collisions.'),
    'curling-des-glaces': ('solo local groupe', 'Solo · Duo local', 'Dose la glisse et place tes pierres au centre.'),
    'tempo-du-fleuret': ('solo', 'Solo', 'Contrôle la distance et marque cinq touches contre le robot.'),
    'ordre-du-defile': ('solo', 'Solo', 'Place les participants dans l’ordre imposé par les indices.'),
    'perles-des-abysses': ('solo', 'Solo', 'Récolte des perles virtuelles et planifie ta remontée.'),
    'motifs-de-mots': ('solo', 'Solo', 'Trouve le mot qui respecte la définition et le motif.'),
    'cuisine-en-cadence': ('solo', 'Solo', 'Organise trois postes et sers les commandes à temps.'),
    'skate-des-dunes': ('solo', 'Solo', 'Traverse les dunes, maîtrise tes sauts et valide les réceptions.'),
    'mosaiques-rivales': ('solo local groupe', 'Solo · Duo local', 'Pose trois carreaux et complète des motifs sur une grille commune.'),
    'grand-plongeon': ('solo local groupe', 'Solo · Duo local', 'Trois rotations virtuelles à réussir, à ton rythme.'),
    'safari-des-cimes': ('solo', 'Solo', 'Cadre les oiseaux dessinés et compose ton album virtuel.'),
    'signaux-du-port': ('solo', 'Solo', 'Inverse lignes et colonnes pour allumer les seize lampes.'),
    'duel-des-greniers': ('solo local groupe', 'Solo · Duo local', 'Prends les meilleurs lots et forme des paires de récolte.'),
    'syllabes-en-file': ('solo', 'Solo', 'Remets les syllabes dans l’ordre et évite les leurres.'),
    'tours-de-la-ville': ('solo', 'Solo', 'Place les hauteurs selon les silhouettes visibles aux bords.'),
    'tournee-du-cavalier': ('solo', 'Solo', 'Visite chaque case une seule fois par des sauts en L.'),
    'expressions-en-scene': ('solo', 'Solo', 'Choisis le mot manquant dans huit expressions usuelles.'),
    'solitaire-de-billes': ('solo', 'Solo', 'Capture les billes par saut et termine au centre.'),
    'duel-des-passages': ('solo local groupe', 'Solo · Duo local', 'Atteins la sortie opposée en fermant des passages.'),
    'atelier-des-plis': ('solo', 'Solo', 'Plie et perfore une feuille pour reproduire exactement un motif.'),
    'toits-du-soleil': ('solo local groupe', 'Solo · Duo local', 'Place tes capteurs et profite de la lumière avant ton rival.'),
    'depeches-codees': ('solo', 'Solo', 'Déchiffre des messages liés grâce à un alphabet secret.'),
    'rosace-des-eclats': ('solo', 'Solo', 'Aligne les formes pour accueillir les éclats de chaque vague.'),
    'circuit-des-citernes': ('solo', 'Solo', 'Fais circuler l’eau entre les citernes en inversant les vannes pour atteindre exactement les volumes cibles.'),
    'duel-des-derives': ('solo local groupe', 'Solo · Duo local', 'Choisis les vents qui déplacent les deux flottilles.'),
    'imprimerie-des-mots': ('solo', 'Solo', 'Recompose les mots en faisant tourner deux colonnes à la fois.'),
    'ricochets-du-quai': ('solo local groupe', 'Solo · Duo local', 'Collecte les balises avec trois impulsions et leurs rebonds.'),
    'le-poids-du-doute': ('solo', 'Solo', 'Trouve la pièce la plus lourde en deux pesées.'),
    'les-encheres-du-phare': ('solo local groupe', 'Solo · Duo local', 'Oriente le faisceau du phare avec les deux mises.'),
    'le-de-des-cimes': ('solo', 'Solo', 'Fais rouler le dé pour franchir les portes et atteindre le sommet.'),
    'fils-de-minuit': ('solo', 'Solo', 'Échange les étoiles sans déplacer le pôle et démêle tous les fils.'),
    'encre-vagabonde': ('solo', 'Solo', 'Trace chaque ligne une seule fois pour terminer huit dessins.'),
    'duel-des-deux-rives': ('solo local groupe', 'Solo · Duo local', 'Prends un jeton à une extrémité et garde ton inversion pour le bon moment.'),
    'sablier-de-brume': ('solo', 'Solo', 'Remplis trois coupes en partageant le flux de sable entre les vannes.'),
    'jardin-des-saisons': ('solo', 'Solo', 'Planifie les floraisons sur le calendrier des saisons.'),
    'atelier-des-temperatures': ('solo', 'Solo', 'Équilibre une plaque en diffusant des impulsions de chaleur et de froid.'),
    'atelier-des-aimants': ('solo', 'Solo', 'Guide les pièces d’acier sur les cibles grâce aux impulsions des aimants.'),
    'cartographe-des-echos': ('solo', 'Solo', 'Déduis où sont les balises cachées à partir des distances des stations.'),
    'duel-de-nim': ('solo local groupe', 'Solo · Duo local', 'Retire des jetons d’un seul tas et prends le dernier pour gagner.'),
    'points-et-carres': ('solo local groupe', 'Solo · Duo local', 'Trace les côtés et remporte le plus de carrés.'),
    'rectangles-a-chiffres': ('solo', 'Solo', 'Couvre la grille de rectangles dont chaque indice indique l’aire.'),
    'atelier-des-tamis': ('solo', 'Solo', 'Filtre les particules et remplis les deux commandes sans surplus.'),
    'boucle-des-perles': ('solo', 'Solo', 'Trace une boucle unique en respectant les perles blanches et noires.'),
    'grille-binaire': ('solo', 'Solo', 'Équilibre les 0 et les 1 sans triples ni lignes ou colonnes identiques.'),
    'archipel-des-lagunes': ('solo', 'Solo', 'Sépare les îles numérotées et relie toute la mer.'),
    'tentes-et-arbres': ('solo', 'Solo', 'Installe une tente par arbre en respectant les quotas.'),
    'cribbage': ('solo local groupe', 'Solo · Duo local', 'Compose les combinaisons et atteins 121 points avant ton adversaire.'),
    'cases-effacees': ('solo', 'Solo', 'Masque les doublons en conservant toutes les cases claires reliées.'),
    'fuseaux-en-escale': ('solo', 'Solo', 'Règle les départs UTC et les escales pour respecter toutes les fenêtres locales.'),
    'poursuite-sur-piste': ('solo', 'Solo', 'Gère l’allure et les relais de quatre cyclistes pour terminer huit tours dans le délai.'),
    'leviers-en-equilibre': ('solo', 'Solo', 'Équilibre les charges et les moments de chaque levier.'),
    'duel-des-blasons': ('solo', 'Solo', 'Transfère les influences pour contrôler plus de blasons que le rival.'),
    'recto-verso-des-sommes': ('solo', 'Solo', 'Retourne les cartes pour atteindre toutes les sommes cibles.'),
    'phares-en-veille': ('solo', 'Solo', 'Éclaire toutes les cases d’eau sans que deux phares se voient.'),
    'chemin-des-nombres': ('solo', 'Solo', 'Complète la grille de 1 à N, chaque nombre touchant le suivant, même en diagonale.'),
    'telegraphe-des-lucioles': ('solo', 'Solo', 'Règle les interrupteurs et les relais pour allumer exactement les lampes cibles.'),
    'passages-divisibles': ('solo', 'Solo', 'Ordonne les chiffres pour franchir toutes les portes de divisibilité.'),
    'pyramide-des-ecarts': ('solo', 'Solo', 'Place les jetons à la base pour obtenir les écarts indiqués dans la pyramide.'),
    'quai-suspendu': ('solo', 'Solo', 'Pilote les deux treuils et maintiens les contacts avec les appuis mobiles pendant une seconde.'),
    'point-de-fuite': ('solo', 'Solo', 'Place le repère au point de convergence des segments interrompus.'),
    'dominos-du-registre': ('solo', 'Solo', 'Reconstitue chaque domino du registre en reliant deux cases voisines, sans réutiliser de paire.'),
    'etoiles-des-secteurs': ('solo', 'Solo', 'Place exactement une étoile dans chaque ligne, colonne et secteur sans que deux étoiles se touchent.'),
    'boucle-du-robot': ('solo', 'Solo', 'Compose un bloc de directions, répété deux fois pour visiter les balises dans l’ordre et atteindre l’arrivée sans collision.'),
    'tri-des-wagons': ('solo', 'Solo', 'Expédie les wagons dans le bon ordre et respecte le budget de mouvements.'),
    'vitraux-fragmentes': ('solo', 'Solo', 'Trouve le seul vitrail complet compatible avec les deux fenêtres complémentaires.'),
    'tour-du-potier': ('solo', 'Solo', 'Ajuste le rayon de la terre pendant la montée automatique de l’outil pour reproduire une silhouette visible.'),
    'reliefs-en-projection': ('solo', 'Solo', 'Reconstitue les hauteurs de colonnes de cubes grâce aux sommes et hauteurs maximales des projections.'),
    'galaxies-symetriques': ('solo', 'Solo', 'Répartis les cases entre les centres fixes : chaque galaxie doit être connexe et symétrique par demi-tour.'),
    'lanternes-du-ravin': ('solo', 'Solo', 'Fais traverser tous les voyageurs et leur lanterne unique dans le budget de temps.'),
    'tissage-des-rubans': ('solo', 'Solo', 'Relie les extrémités assorties et couvre toutes les cases sans croisement.'),
    'malles-du-depart': ('solo', 'Solo', 'Choisis les objets à emporter pour atteindre la valeur maximale possible sans dépasser la capacité de la malle.'),
    'vigies-du-marche': ('solo', 'Solo', 'Place le nombre minimum de vigies pour surveiller chaque étal du marché, directement ou par un voisin.'),
    'eclat-repere': ('solo', 'Solo', 'Une seule case brille un instant : retrouve-la de mémoire, trois fois par niveau.'),
    'juste-instant': ('solo', 'Solo', 'Arrête le curseur oscillant dans la zone dorée, trois fois par niveau.'),
    'dalles-du-givre': ('solo', 'Solo', 'Fais glisser le pion jusqu’à son arrivée exacte avec le moins de glissades possible.'),
    'monnaie-du-comptoir': ('solo', 'Solo', 'Rends exactement le montant en monnaie fictive avec le minimum de pièces malgré un stock limité.'),
    'golf-des-cartes': ('solo local groupe', 'Solo · Duo local', 'Échange six cartes et vise le score le plus bas.'),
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
    from party_guide import GUIDE_SLUG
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
            curated=True, play_url=url, rules_url=url_for('platform_guide_detail', slug=GUIDE_SLUG, _anchor='party-' + slug), rules_label='Règles')
    return entries


PAGE_SIZE = 36
MODES = ("all", "solo", "local", "online", "groupe")
ORDERED_SLUGS = frozenset(CATALOG_ORDER)
MAX_LOOKUP = 26  # 20 browser favorites and six recently played titles.


def fold(value):
    """Accent-insensitive search, including French ligatures."""
    return "".join(char for char in unicodedata.normalize("NFKD", value.casefold())
                   if not unicodedata.combining(char)).replace("œ", "oe").replace("æ", "ae")


def catalogue_items(games, party_entries, archive):
    # The historic curated order is independent of the number of additions.
    # A set prevents quadratic membership checks as the catalogue grows.
    for slug in CATALOG_ORDER:
        if slug in games and (slug in ARCHIVED_DRILLS) == archive:
            yield slug, games[slug]
    for slug, meta in games.items():
        if slug not in ORDERED_SLUGS and (slug in ARCHIVED_DRILLS) == archive:
            yield slug, meta
    if not archive:
        yield from party_entries.items()


def catalogue_page(games, party_entries, archive, query="", category="all",
                   mode="all", page=1):
    """Scan once and retain only the requested page, not all matching records."""
    query = fold(query)
    first = (page - 1) * PAGE_SIZE
    matches, total = 0, 0
    categories, entries = set(), []
    for slug, meta in catalogue_items(games, party_entries, archive):
        total += 1
        tag = meta["tag"]
        categories.add(tag)
        if category != "all" and category != tag:
            continue
        if mode != "all" and mode not in meta.get("modes", ()):
            continue
        if query and query not in fold(f"{meta['name']} {tag} {slug.replace('-', ' ')}"):
            continue
        if first <= matches < first + PAGE_SIZE:
            entries.append((slug, meta))
        matches += 1
    return entries, matches, total, sorted(categories, key=fold)


def register_catalog_routes(app, games, current_pseudo):
    @app.get('/jeux')
    def games_catalog():
        archive = request.args.get('collection') == 'mini-defis'
        query = request.args.get('q', '')[:80].strip()
        mode = request.args.get('mode', 'all')
        if mode not in MODES:
            mode = 'all'
        category = request.args.get('category', 'all')[:80]
        raw_page = request.args.get('page', '')
        # A bounded, positive decimal page number; never parse unbounded digits.
        page = int(raw_page) if re.fullmatch(r"[1-9][0-9]{0,8}", raw_page) else 1
        party_entries = {} if archive else party_library()
        entries, matches, total, categories = catalogue_page(
            games, party_entries, archive, query, category, mode, page)
        pages = max(1, math.ceil(matches / PAGE_SIZE))
        filters = dict(collection='mini-defis' if archive else None,
                       q=query or None, mode=mode if mode != 'all' else None,
                       category=category if category != 'all' else None)
        def page_url(number):
            return url_for('games_catalog', page=number if number > 1 else None, **filters)
        if page > pages:
            return redirect(page_url(pages))
        filtered = bool(archive or query or mode != "all" or category != "all")
        canonical = url_for('games_catalog', page=page if page > 1 and not filtered else None)
        # Pages of unfiltered games are unique, crawlable and link to their
        # own canonical URL. Search/facet combinations and mini-drills stay
        # accessible but aren't independently indexed.
        return render_template('games.html', games=dict(entries),
                               catalog_order=[slug for slug, _ in entries],
                               archive=archive, pseudo=current_pseudo(),
                               categories=categories, total=total, matches=matches,
                               mode=mode, query=query, category=category, page=page,
                               pages=pages, page_size=PAGE_SIZE, page_url=page_url,
                               catalog_canonical=canonical, catalog_noindex=filtered)

    @app.post('/api/catalogue/jeux')
    def catalogue_metadata():
        # A bounded lookup of public game metadata; no user data is persisted.
        # Preferences stay in localStorage, not a server-side account record.
        if request.content_length is None or request.content_length > 4096:
            return jsonify(error="Liste trop grande."), 400
        payload = request.get_json(silent=True)
        slugs = payload.get('slugs') if isinstance(payload, dict) else None
        if not isinstance(slugs, list) or len(slugs) > MAX_LOOKUP or any(
                not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,95}", slug)
                for slug in slugs):
            return jsonify(error="Liste invalide."), 400
        party_entries = party_library()
        items = {}
        for slug in dict.fromkeys(slugs):
            meta = games.get(slug) or party_entries.get(slug)
            if meta:
                items[slug] = dict(name=meta['name'], emoji=meta.get('emoji', 'PB'),
                                   url=meta.get('play_url') or url_for('start_game', game=slug))
        response = jsonify(items)
        response.headers['Cache-Control'] = 'private, no-store'
        return response
