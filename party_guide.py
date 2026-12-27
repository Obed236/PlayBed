"""Public editorial descriptions, separate from Party's private game engines."""

GUIDE_SLUG = 'jouer-a-playbed-party'
GUIDE_META = dict(
    title='Jouer à PlayBed Party : règles et astuces',
    description='Choisis une activité de groupe, comprends ses règles et ses points, puis rejoins tes amis dans un salon privé.',
    read_time='12 min', game=None,
)

# Names, minimum players and guest access are supplied by the actual game
# registry at render time. These descriptions do not contain question banks,
# answers, player data, or code for creating or joining a room.
GUIDE_GROUPS = (
    ('Observation et rapidité', ('prix', 'pop', 'indices', 'bingo', 'feu', 'flash')),
    ('Choix et stratégie', ('solo', 'majorite', 'saboteur', 'encheres', 'duel', 'coffre', 'double')),
    ('Expression et langage', ('dessin', 'petitbac', 'mimes', 'motinterdit', 'telephone', 'motcommun')),
    ('Enquêtes et déduction', ('alibi', 'qui', 'village')),
    ('Mieux se connaître', ('verites', 'amis', 'portrait', 'jamais')),
)

# Each entry has a distinct explanation of the real rules and a concrete tip.
GUIDE_RULES = {
    'prix': (
        'Choisis l’estimation la plus proche du prix de référence affiché après le vote. Les prix sont des exemples indicatifs du jeu, pas des tarifs en direct. Chaque estimation à la distance minimale rapporte trois points, même en cas d’égalité.',
        'Évalue d’abord un ordre de grandeur plausible plutôt que de supposer qu’une des options est exactement le prix.'),
    'pop': (
        'Réponds aux questions à choix multiples sur le cinéma, les jeux vidéo, le sport et la musique avant la fin de la manche. Une bonne réponse rapporte deux points ; une mauvaise réponse ou une abstention ne rapporte rien.',
        'Écarte d’abord les réponses dont tu es certain qu’elles sont fausses, puis choisis parmi les autres.'),
    'indices': (
        'Devine le même mot à partir d’indices qui apparaissent progressivement. Il faut choisir parmi les propositions. Une bonne réponse avec plus de 20 secondes restantes vaut trois points, avec plus de 10 secondes deux points, sinon un point.',
        'Avant de répondre au premier indice, vérifie que ton hypothèse est réellement plus probable que les autres. Si tu hésites, attendre un indice peut éviter de perdre tous les points.'),
    'bingo': (
        'Chaque joueur reçoit une grille de neuf numéros. Le serveur annonce les tirages pendant la manche. Dès qu’une ligne, une colonne ou une diagonale est complète, annonce Bingo. La première annonce valide vérifiée par le serveur rapporte trois points.',
        'Surveille plusieurs lignes à la fois, puis repère celles auxquelles il ne manque qu’un numéro. Le bouton d’annonce n’est utile que lorsqu’une ligne est vraiment complète.'),
    'feu': (
        'Attends le signal TOP, puis appuie une seule fois. Un appui avant le signal est un faux départ et ne rapporte rien. Les trois temps valides les plus courts enregistrés par le serveur valent trois, deux puis un point.',
        'Garde la main près du bouton sans anticiper le signal. Les temps passent par la connexion réseau et ne constituent pas une mesure de laboratoire de tes réflexes.'),
    'flash': (
        'Mémorise une suite de cartes pendant cinq secondes. Quand elle disparaît, le jeu demande quelle carte se trouvait à une position précise. La bonne réponse rapporte un point ; la suite s’allonge au fil des manches.',
        'Associe chaque carte à sa position ou groupe la suite par petites unités pour la retenir sans relire toute la liste.'),
    'solo': (
        'Choisis secrètement un nombre de 1 à 6, ou de 1 à 9 si vous êtes plus de six joueurs. Si personne d’autre ne choisit ton nombre, tu gagnes autant de points que sa valeur. Si plusieurs personnes choisissent le même nombre, elles ne gagnent rien pour ce choix.',
        'Le plus grand nombre attire souvent les autres. Un nombre moyen peu attendu peut rapporter davantage au total, surtout si les choix précédents se répètent.'),
    'majorite': (
        'Réponds à une question de choix collectif. Une seule réponse doit avoir strictement plus de votes que chacune des autres pour devenir majoritaire. Ceux qui l’ont choisie gagnent deux points. Si les premières réponses sont à égalité, aucun point n’est distribué.',
        'Ne réponds pas seulement selon tes goûts : imagine ce que l’ensemble du groupe est susceptible de choisir.'),
    'saboteur': (
        'Un joueur connaît secrètement le piège et essaie de convaincre le groupe de le choisir. Après la discussion, tout le monde vote. Le saboteur gagne trois points si le piège devient la majorité unique et s’il a voté. Les autres gagnent deux points s’ils votent pour un autre choix.',
        'Demande à chacun de justifier son choix. Pour le saboteur, une raison crédible et brève attire moins l’attention qu’une insistance répétée.'),
    'encheres': (
        'Tu disposes de douze jetons virtuels pour cinq lots. Chaque lot a une valeur en points. Les mises sont secrètes : seule la mise positive la plus élevée parmi les mises non partagées remporte le lot. Toutes les mises sont déduites, même celles qui ne gagnent rien. Aucun argent réel n’est engagé.',
        'Réserve des jetons pour les derniers lots et évite les montants que tout le monde risque de choisir. Une petite mise unique peut battre des mises plus élevées mais identiques.'),
    'duel': (
        'Affronte un rival en choisissant pierre, feuille ou ciseaux. Le gagnant du duel reçoit deux points, une égalité ne rapporte rien. Si ton adversaire ne répond pas, ton signe joué rapporte aussi deux points. Si le nombre de joueurs est impair, une personne est exemptée et peut recevoir un point en choisissant un signe. Les duels tournent à chaque manche.',
        'Observe les habitudes de tes adversaires sans supposer qu’ils répéteront toujours leur dernier signe.'),
    'coffre': (
        'Chaque manche indique combien de personnes peuvent tenter le coffre. Sortir rapporte un point garanti. Tenter le coffre rapporte quatre points si le nombre total de tentatives ne dépasse pas la capacité ; si trop de personnes le tentent, elles ne gagnent rien.',
        'Si le groupe dépasse souvent la limite, le point garanti peut être un meilleur choix. Anticipe les tentatives des autres plutôt que la seule valeur du coffre.'),
    'double': (
        'Deux joueurs reçoivent des missions opposées : chacun doit faire gagner un choix sans se dévoiler. Les autres cherchent à prévoir la majorité. Un joueur chargé d’une mission gagne un point si le choix qu’il défend l’emporte et s’il a voté. Les autres gagnent un point en choisissant la majorité. En cas d’égalité, personne ne marque.',
        'Défends un argument naturel et écoute les réactions. Si tu n’as pas de mission, distingue les préférences sincères des tentatives de persuasion.'),
    'dessin': (
        'Le dessinateur reçoit un mot secret et trace son image sur son téléphone, sans lettres ni chiffres. Les autres choisissent la bonne proposition après l’envoi du dessin. Une bonne réponse vaut deux points. Le dessinateur gagne aussi deux points si au moins une personne trouve le mot.',
        'Commence par la silhouette générale, puis ajoute un détail qui distingue l’objet des propositions proches.'),
    'petitbac': (
        'Écris un mot pour chacune des trois catégories avec la lettre imposée. Une réponse valide unique vaut deux points, une réponse partagée un point. Dans un salon Party classique, l’hôte peut refuser une réponse. Dans une classe, la lettre est vérifiée automatiquement et les autres joueurs peuvent contester une réponse pendant 30 secondes, à la majorité stricte avec au moins deux votes. À deux, il n’y a pas de vote contestataire.',
        'Remplis d’abord les catégories faciles, puis cherche des mots moins courants pour éviter les doublons.'),
    'mimes': (
        'Une personne reçoit une consigne secrète et la mime sans parler, en présence du groupe ou dans un appel vidéo que vous utilisez déjà. Les autres écrivent leurs propositions (huit au maximum chacun). La première proposition validée rapporte trois points et le mime deux points. Dans un salon classique, l’hôte arbitre ; les règles de validation collective en classe sont expliquées plus bas.',
        'Mime d’abord le geste principal, puis montre un détail caractéristique. Les devins peuvent proposer plusieurs mots précis au lieu de répéter la même idée.'),
    'motinterdit': (
        'Décris un mot secret sans prononcer les mots interdits. Le groupe doit pouvoir t’entendre en personne ou dans un appel vocal existant. Les autres saisissent leurs propositions (huit au maximum chacun). Un devin validé gagne trois points et la personne qui décrit deux points, sauf disqualification. L’hôte classique arbitre ; la classe suit la validation collective expliquée plus bas.',
        'Prépare une définition par l’usage ou un contexte, plutôt qu’un synonyme évident qui pourrait faire partie des mots interdits.'),
    'telephone': (
        'Une phrase circule pendant quatre étapes alternées : dessin, devinette écrite, dessin, devinette écrite. Chaque joueur ne voit que la contribution précédente. À la fin, les chaînes sont révélées. Si le dernier texte correspond exactement à la phrase initiale après normalisation, chaque contribution à cette chaîne rapporte un point.',
        'Garde les détails importants du dessin précédent ou de la phrase. Un objet ajouté par interprétation peut détourner toute la chaîne.'),
    'motcommun': (
        'Écris un mot associé au thème annoncé. Tu obtiens un point pour chaque autre personne ayant choisi le même mot après normalisation, dans la limite de quatre points. Il n’y a pas de réponse officielle à découvrir.',
        'Cherche une association immédiate que les autres peuvent aussi avoir. Les mots très originaux sont ici moins efficaces que les idées partagées.'),
    'alibi': (
        'Le groupe reçoit un lieu commun ; une personne reçoit un lieu voisin et tente de se fondre dans le récit. Racontez votre soirée sans nommer le lieu, puis votez pour le bluffeur sans voter pour vous-même. Une bonne identification vaut un point ; le bluffeur qui vote peut gagner un point si au plus la moitié des autres l’identifient.',
        'Décris des détails compatibles avec les indices des autres. Pose des questions ouvertes aux récits qui te semblent trop vagues ou contradictoires.'),
    'qui': (
        'Une personne doit deviner le personnage caché que les autres connaissent. Elle peut poser jusqu’à huit questions fermées auxquelles le groupe répond « Oui », « Non » ou « Incertain », et envoyer jusqu’à huit propositions. L’hôte peut terminer les questions et arbitrer la réponse. Une bonne réponse validée rapporte trois points à cette personne et un point aux autres joueurs.',
        'Commence par des questions qui séparent beaucoup de possibilités, par exemple si le personnage est réel ou fictif, avant de chercher un nom précis.'),
    'village': (
        'Les rôles sont distribués en secret. La nuit, les loups choisissent une cible, la voyante apprend si un joueur est un loup ou non et le protecteur choisit une personne à défendre. Le jour, les joueurs vivants discutent et votent pour éliminer un suspect. Les égalités n’éliminent personne. Le village gagne lorsqu’il n’y a plus de loups en vie ; les loups gagnent lorsqu’ils sont au moins aussi nombreux que les autres survivants. Les membres du camp gagnant reçoivent trois points.',
        'Fais attention aux contradictions et aux votes successifs, sans exiger d’informations personnelles. La voyante et le protecteur doivent choisir le moment de partager leurs indices avec prudence.'),
    'verites': (
        'Une personne saisit deux affirmations vraies et une fausse, puis désigne le mensonge. Les autres essaient de le trouver. Une bonne identification rapporte deux points ; l’auteur gagne deux points si plus de la moitié des autres joueurs sont trompés.',
        'Choisis des affirmations légères et sans information personnelle sensible. Un mensonge cohérent avec les deux vérités rend le jeu plus intéressant.'),
    'amis': (
        'À chaque tour, une personne répond à une question selon ses goûts. Les autres devinent son choix. Un joueur qui trouve la même réponse reçoit un point ; la personne interrogée ne marque pas sur son propre tour. Chacun a son tour.',
        'Pense aux goûts de la personne interrogée plutôt qu’à tes préférences, et ne lui mets pas la pression si elle ne veut pas répondre.'),
    'portrait': (
        'Vote pour une autre personne du groupe en réponse à une question légère. Les joueurs qui ont voté pour l’un des résultats les plus populaires gagnent un point, même si plusieurs choix sont à égalité en tête. Tu ne peux pas voter pour toi-même.',
        'Privilégie des réponses bienveillantes : le jeu récompense une intuition collective, pas une critique des personnes.'),
    'jamais': (
        'Réponds « Déjà », « Jamais » ou « Je passe » à une situation proposée. Seuls les totaux de chaque réponse sont affichés au groupe, jamais les réponses individuelles. Aucun point n’est attribué dans cette activité.',
        'Utilise librement « Je passe » et respecte le choix des autres. Ne demande pas à quelqu’un de révéler sa réponse.'),
}


def guide_duration(key, seconds):
    """Editorial display of engine limits, not a second gameplay clock."""
    if key == 'dessin':
        return f'{seconds} s pour dessiner, puis 25 s pour deviner après l’envoi'
    if key == 'verites':
        return f'{seconds} s pour écrire, puis 40 s pour voter après le dépôt'
    if key == 'village':
        return f'35 s la nuit, {seconds} s le jour'
    if key == 'telephone':
        return f'{seconds} s par étape'
    if key == 'feu':
        return f'{seconds} s par manche, signal après 3 à 8 s'
    return f'Jusqu’à {seconds} s par manche'
