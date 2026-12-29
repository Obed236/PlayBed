"""Serve explicitly reviewed, hash-pinned first-party games; candidates are never public by default."""
import json
from hashlib import sha256
from pathlib import Path

from flask import Response, abort, session, url_for
from html import escape

from .pipeline import HASH, MAX_FILE, MAX_MANIFEST, read_limited, strict_object, validate_package

SLUG = "courrier-des-iles"
ROOT = Path(__file__).resolve().parent / "games"
FOLDER = ROOT / SLUG
MANIFEST_HASH = "372855621da4068687a0de5a0973f7ed7b5671788000bf8758af562f6fdb5b2d"
ASSETS = {"rules.js": "text/javascript", "game.js": "text/javascript", "style.css": "text/css"}
# Explicit review pins, never derived from candidate directories or inventory.
APPROVED = {
    SLUG: MANIFEST_HASH,
    "reflets-polaires": "83d2eb4948a27dd007175e86bd0c2ee069ecefa5cfa07409feadc36a4199591d",
    "forge-des-marees": "4b5ee565fd5febbfe327217062a7c21d8ab649d0282a079f39b9f08b5127428c",
    "orbite-fugace": "e13ee81adef10739ce407e9310d02fb0f2ee4ca6b895aeeb55a38892307d964b",
    "garde-des-caps": "b8f9e5374e3c0b1553ae9889201a508829748f6433813bc88e0840f1a99ad335",
    "prismes-de-minuit": "3de8a12cf94c58dd2be10610f97223c3a932c5714dcda650c6e5778925c4f413",
    "mots-en-cascade": "02345bbd734058fdbdc847ee5aa4eec8e5e1224818df6eec3586dfa9617d58c1",
    "col-azur": "e432b44bf401f14c3e028c58284fa4716295b37368421b7fa8884732738cbb2d",
    "ligne-de-brume": "4972239e7991d087df6ec50c134d06ac4a1aa3c9f7104004325702fba3b85e32",
    "jardins-en-terrasses": "86a814dab0cb65f6df7ed9f6892cb55d00f6828bb058ff74d6670ac17d617ff9",
    "brume-et-boussole": "02cb8f8c16cedc23143269b09fd8472368f41c8c1a57aee3dbacc0af2ec4eae9",
    "balancier-acier": "a00918ecd16275f0807595e304a7c647b6c25d11592cc93051739ae1676ac7d3",
    "passerelle-des-lettres": "b45c13c1c9c9db2f7afd7296fb0138aadaebce7b0fc397792357798ce0305c63",
    "engrenages-du-moulin": "cf8db30955ab1b5231bf2c75c87980d28ad5bf1579527d3fdf9d0ff269098459",
    "coffre-des-archivistes": "91d29efba062149fcacf61c7801c3214651d19a9f1b47b1464596769c9c24c3a",
    "fabrique-des-mots": "6014417357f58e7afe5f56d86fbbf1397b3aaf842653c1c69ca7bc08a1dcba22",
    "brigade-des-braises": "08ed662103e7317e318d49bca22344b543fa73c7315c3226c2eada98d06e5043",
    "elan-de-corde": "56009792041f54d672e336a06a2b4572d750827d05645cd31b05d18ce67406ff",
    "vents-de-cuivre": "690a4b470348d52da766ea5488b4497099896b7e94538e0b9c95031cca4103d8",
    "la-veine-bleue": "377e094687f459a40b806d48d5f04376e3158396d710968ba793e52a3074f593",
    "provinces-en-couleurs": "ca33e9f1317191291ede4159023bfda3d7e95b7434d242df6154557de841ec1c",
    "marche-aux-epices": "df099f3a94ef802bce1c508a4e968a601d9983c7677d9da8ac85b1651cffdffc",
    "quatre-familles": "875c7daefefd0ad51670e2f9e23fe6b0a29cc1b98cee41360158133a9bb3fd68",
    "aiguillages-du-soir": "c0348c0597a3ce995e25addd70b602e832003d384d8adc4c6d0aec4d1353052d",
    "curling-des-glaces": "5a3aaa433c1e818f6dea41a808e65e8887b96f9d74bbc41bbfb2ac2d321a4f05",
    "tempo-du-fleuret": "95aeb2bcdafcfd1e1bfa454056ec24b65a24a84a98c4bb121098cce702a17d6a",
    "ordre-du-defile": "7e5cd83462c6af5b79248fb51c775eca19cd160986bda83e23b4e6add33b4b3f",
    "perles-des-abysses": "0bb022da1a55b40abba0f79a43553ae690f4eacd39409a75bfed48c00bd23fba",
    "motifs-de-mots": "6b1fbd4a7aad0d155667995e446c15c8b9980a69a569074c23265241ec1a9fbc",
    "cuisine-en-cadence": "e5199169b200aa65d8be39f7a45199cda1bd6e30fbc2cbd4e3827a078b2358f7",
    "skate-des-dunes": "f126e98fd91e4b756a5df0e49393d11991e1b8ebb7e41bd49ec927d581211d38",
    "mosaiques-rivales": "45f60ecf34ae8d8a1c31dc982a095b156716d5ec3798ead17b2f58c08980c290",
    "grand-plongeon": "e50a2ddca2cde83ab5c57c7ce5c133f03584aadd37584e0e1b6d04cf29a1aec9",
    "safari-des-cimes": "87337567ae63f3f37c6b19ec4dc59a1538dcb7b63880dae839881c90ea6228b9",
    "signaux-du-port": "d10173b490ac455918d518ef3b8025d64922d92a0e085c47d77bb92b6ae98054",
    "duel-des-greniers": "0b4d946c81dbfc74bb60c8e14037cd751ed80a891efec0231ac8f7ec74e40c73",
    "syllabes-en-file": "4679fe13cbc44fda128440fc5b425829986fccf150dec1e30c3053e8fea7e981",
    "tours-de-la-ville": "435be5f2f428918f1520ec61ac4621d57e64519f207b09c39b214b959980b938",
    "tournee-du-cavalier": "12fa82a0b0383796021c382f4e9dd27713e5b5f5d029af5052c75354eb69296f",
    "expressions-en-scene": "5198af916e919864faa560d2553fadff15116b831872afd2b93dc55df4a90fdb",
    "solitaire-de-billes": "e6e466ab442e72d22b616433e46d3e78536b0f3012ba1e5a9e4506820b895ef9",
    "duel-des-passages": "d18af2d4bea5047f0d0e96824ef3d946c1d30ae4bab3d7b2e26dfef2ad2e2c44",
    "atelier-des-plis": "8e29fb5045e0cc9ad2b1627729afb60085494ddf9127e986536da0eb80301b93",
    "toits-du-soleil": "f7042234c7b00b5217ddf2a0e84bb09c29517a66dafbda4706d66ab2f9299e91",
    "depeches-codees": "39246eb373457cb5a1d37e6929a2534b5c3b07699849fee9e035151594fc8a42",
    "rosace-des-eclats": "ee31e3d8dc7140a54f7914182a39e0903ad1b6c9e16237f9c2b6429cbe39a8e1",
    "circuit-des-citernes": "56e03aa0eaa38147dd5c9661e574a3d2fc04827ab85ad3fc3587319141226543",
    "duel-des-derives": "9df30b5668417d0767e91f8c57b5f88a63cff6e7b8a3b9e3e2e145d9b898e39d",
    "imprimerie-des-mots": "b20a9389666d855916f73a82b8a45a7c895ba2dd07d914030fe22b263605126d",
    "ricochets-du-quai": "b3d87c1407d6f69dc894e36534d8d1e10e07efe79ffe7b9d8247f7b2970af95a",
    "le-poids-du-doute": "699e56c20682cc413c1f6b54b4de47fdd4a46c8954e1ed54be962bcc89f967c2",
    "les-encheres-du-phare": "fd302f56b162a07e960490694bc7e8e74fd92634c9a3cdf4b93c53d536d78dbe",
    "le-de-des-cimes": "1372f18242b831c659f8b87e0aee513ae3c1c67f9c606e721b80c543b068d7dc",
    "fils-de-minuit": "7753d1741cc2940cb8d5f9eec66a9c923d886c5586b812e2ca0da0899a210334",
    "encre-vagabonde": "3b4adf34c4cc889868748b8d24635fb46199543b30aafd1355716548626d50c2",
    "duel-des-deux-rives": "d460d0d7a076440831ffac923f0de3d4c0c11d0264d8d7c77d07f2bcc6898736",
    "sablier-de-brume": "4a6f834cd6a4b1f27aaced7350d37b024964cde30d677a4d54398068de4c70ad",
    "jardin-des-saisons": "163a2ed82d12f3129cd30bea63cd3b709db47de68110de798ea29d8c979984b4",
    "atelier-des-temperatures": "af93a84e81554b9293c565d395d15e98c543a79b62b2586cdedd70013759685d",
    "atelier-des-aimants": "ce447c25df308c607ecd95255086ababff939caff1e7a50c74f82a0fed74163f",
    "cartographe-des-echos": "c69e04e77f7468dd5c26f195dbf1294cbe09e2dc0d358cc1f8c7d9ca3a2a8d54",
    "duel-de-nim": "e7b68f710023ebab8c835cc7f671bdd65624db29211aab46e75fe713d06f8646",
    "points-et-carres": "a5d5b09c73abcf3065a6f5ba6a2b273f48908e8e044437c12e8f0e201cc0c071",
    "rectangles-a-chiffres": "596c3dd3fe2069e3a166d22a9cfec242debb9243cb44c22ab88b4288b6135581",
    "atelier-des-tamis": "17448e54c938b3ace1f245cb81d3df41c4c531201bbd09ee239dce14b843b41c",
    "boucle-des-perles": "c8301c9328f6c6efb7f0629cc7865367216ba39b85aae1a13987f1636de362e0",
    "grille-binaire": "ea646404aec013d8604c6f72ae8ffe612334e7a0be530359fbdc9641109dcca3",
    "golf-des-cartes": "99c2d257ef36cdbb2aea39824fbb7cca6a9fbd23768e479baf95477a396f8bea",
    "tentes-et-arbres": "9aff48980b478bd67abcc227e931e75025c155b8827e69534495736bfe6cb379",
    "archipel-des-lagunes": "5d2f15e95e4a34e6238bbce0b71232fa7b631ad4378daa253cdbab8e744ccf8e",
    "cribbage": "73a6131a0d02f2a3d7f2005a86b5c112472f202121c979558dedb281e295ec67",
    "cases-effacees": "ec3561b63226c93f3766d13ac91e79f9f4a8def66808bc58c551f3bb9fe9f5d7",
    "fuseaux-en-escale": "7e1b4743fb049a4c44d78e2d6fe86aecf6253e82b39e15874f1e06588eb5672a",
    "poursuite-sur-piste": "2f6cdff184750c4c01ea217926b5764f39c00253d6603262803fd0be9371c552",
    "leviers-en-equilibre": "0304ce2cb1c0dd4fb8c6a8a5e2b6f15fbd5507b0bfbe009a6323b3202ba4a20c",
    "duel-des-blasons": "e2a1e1172fa2b063e1591955a7108ed27c5e81bf3d537da4c72ad86588ee8d7e",
    "recto-verso-des-sommes": "b05e948e63a4176bf075b41ff5a7669c2ff7177453c10eaf865fe20fe110ebb2",
    "phares-en-veille": "2f9b775d1101ed54b64f145214406c293741efa23013d679c10007079d03332b",
    "chemin-des-nombres": "dd04932de29507b4234193bbfc9a5427b1346fac64fe9cd0b46f913444a17112",
    "telegraphe-des-lucioles": "86a832dc2691797bfde0d422dc761782fac8b9b62c5d1528c650d71ee667517d",
    "passages-divisibles": "1bdb6ca30fd9e6174bf08d58aaf69f2ec3cc796a4a9e1360d3b055c9b9aa9021",
    "pyramide-des-ecarts": "2722bc41cbb369f3575f58889088d29ba990a889e31184d9e7bb57fd3e50a0c7",
    "quai-suspendu": "ea7b3e8b7faaae9069244479e24e28ffd3361140ba45577ecd0b03136c8dc67e",
    "point-de-fuite": "4a8962f77d0759dd3db1a1af63c7f547d62fa1665868977edb165dd1dd202de0",
    "dominos-du-registre": "42b234b139c7333c56e41a80ecaa4d9a8e1845eeae9b967134769fb04c46c1a8",
    "etoiles-des-secteurs": "3908ec00987077d917b3ee8b4224e937e24629929e7a00c16b526f422f642b2d",
    "boucle-du-robot": "524854e2ac4174604a877efa818e81674cf6be0889c6f39b9a94c486ab27d23f",
    "tri-des-wagons": "e3ffd1085b4d1eeb5dae7380efb63625efcf85928325b4aff36c1c68742024f5",
    "vitraux-fragmentes": "cdfad8d51855564cd136ab3e1d4b8acda7ec1851ae5ad8af3c73423b8d09de2f",
    "tour-du-potier": "6d3ba736e8485cf1b903fa88892b104571e1917db9330ddb5c1558506a494b15",
    "reliefs-en-projection": "2d0f80aa989bb86970f7bf058db89c370d39daf9d0af249ee1f61ccee9f8947b",
    "galaxies-symetriques": "eee9ce1ca10b412e09c936d0a69dd8166f67b4ecb2fdac026051c06c49af5186",
    "lanternes-du-ravin": "c8e7da59b91c6a588959d1a0020719dc7150f784265cc0ecbbfdebf2a1638afb",
    "tissage-des-rubans": "8af5c338b855c5ae690feab37f0c50fc8d0d19cebe8b45ac0c39b05a9f93cfaf",
    "malles-du-depart": "67ff5f7e9d6c8ba912ecae3aa417ed7248fae7c2d20f432fe5e06806850e75b2",
    "vigies-du-marche": "85aedc099520fe3c2111b1a95829cf3ef9663d88e77336e2b8158c795595eb1e",
    "eclat-repere": "df3893af766d99cf898361051ee17710c8e2b1a09d53f9a2f1ceb06a2be2384a",
    "juste-instant": "16752d97702bf899b193ab370442a40ccf4f7253329423ba16eb52ba9b91b729",
    "dalles-du-givre": "a4ee36be8129e8edf8a13fe266def98965617ccf3acbb808a8494b7933892478",
    "monnaie-du-comptoir": "a3d9b2783c01f66c81f587ae5842f9f3cb0ee328904b69a863dd1e174bd6e196",
}
CATEGORY = {"strategie": "Stratégie", "logique": "Logique", "arcade": "Arcade", "reflexion": "Logique", "sport": "Arcade", "lettres": "Lettres", "cartes": "Cartes"}
EDITORIAL = {
    SLUG: dict(headline="Trois colis, deux places à bord.", extra_rules=["Une livraison le jour limite reste valable."],
               scoring="Termine les trois missions. Les résultats restent sur cet écran.",
               tips=["Vérifie les échéances avant chaque départ.", "Libère une place avant de prendre un troisième colis."],
               skills="Planification et gestion du temps."),
    "reflets-polaires": dict(headline="Deux explorateurs, un seul mouvement.", scoring="Rejoins les deux abris avec le budget de coups. Les résultats restent sur cet écran.", tips=["Utilise les blocs pour séparer les deux trajectoires.", "Anticipe la direction inversée de B."], skills="Logique spatiale et anticipation."),
    "forge-des-marees": dict(headline="Deux forges, chaque unité compte.", scoring="Remplis exactement chaque moule. Les résultats restent sur cet écran.", tips=["Observe la valeur du prochain lingot avec son bonus.", "Planifie la répartition des lingots avant de choisir."], skills="Planification et gestion de ressources."),
    "orbite-fugace": dict(headline="Une ouverture, le bon instant.", scoring="Traverse les anneaux des trois secteurs sans épuiser les boucliers. Les résultats restent sur cet écran.", tips=["Attends que le passage soit ouvert.", "Le mode pas à pas permet de choisir le moment sans contrainte de rapidité."], skills="Observation et précision."),
    "garde-des-caps": dict(headline="Cinq caps, quatre pièces pour tenir la côte.", scoring="Accumule la valeur des caps que tu contrôles après quatre tours. Les résultats restent sur cet écran.", tips=["Compare les forces envoyées vers les voisins.", "Garde une pièce polyvalente pour le dernier tour."], skills="Stratégie, influence et anticipation."),
    "prismes-de-minuit": dict(headline="Trois cristaux, une trajectoire lumineuse.", scoring="Résous les six chambres en guidant le rayon vers la sortie. Les résultats restent sur cet écran.", tips=["Pars de la sortie et imagine le trajet inverse.", "Vérifie que les trois cristaux restent éclairés."], skills="Logique spatiale et résolution de problèmes."),
    "mots-en-cascade": dict(headline="Deux mots, un fragment commun.", scoring="Réponds aux dix duos avant quatre erreurs. Les résultats restent sur cet écran.", tips=["Lis les deux définitions avant de choisir.", "Utilise un indice si tu hésites."], skills="Vocabulaire et association de mots."),
    "col-azur": dict(headline="Douze secteurs, une réserve d’énergie.", scoring="Termine seul en tête face aux deux grimpeurs. Les résultats restent sur cet écran.", tips=["Récupère dans les descentes.", "Attaque quand la pente et ta réserve le permettent."], skills="Gestion de l’effort et anticipation."),
    "ligne-de-brume": dict(headline="Une ligne tendue, trois prises à ramener.", scoring="Ramène trois poissons avant deux prises manquées. Les résultats restent sur cet écran.", tips=["Freine quand la tension approche des limites.", "Le pas à pas facilite le contrôle de chaque action."], skills="Observation, rythme et anticipation."),
    "jardins-en-terrasses": dict(headline="Chaque bord doit trouver son écho.", scoring="Complète la terrasse. Dix points par parcelle, quinze par bord assorti avec un voisin ou la bordure. Les résultats restent sur cet écran.", tips=["Commence par les coins : la bordure y impose deux symboles.", "Un point indique une pose immédiate, des tirets une pose possible après rotation."], skills="Logique spatiale et planification."),
    "brume-et-boussole": dict(headline="Dix nuits, trois jauges, un cap.", scoring="Arrive au port après dix nuits sans laisser une jauge sortir de ses limites. Les résultats restent sur cet écran.", tips=["Regarde la jauge la plus fragile avant chaque décision.", "Un choix excellent ce soir peut coûter la traversée demain."], skills="Réflexion et gestion d’équilibres."),
    "balancier-acier": dict(headline="Une poutre, des charges, un équilibre.", scoring="Franchis tous les contrôles sans basculer ni dépasser la limite de secousses. Les résultats restent sur cet écran.", tips=["Compare inclinaison et rotation prévues avant de choisir.", "Anticipe la prochaine charge et la position du contrepoids."], skills="Précision, anticipation et équilibre."),
    "passerelle-des-lettres": dict(headline="Un mot, une lettre, un pas.", scoring="Relie les deux mots dans la limite de pas. Les résultats restent sur cet écran.", tips=["Cherche les mots qui partagent déjà presque toutes leurs lettres.", "L’indice propose un mot qui garde un chemin vers l’arrivée dans le budget restant."], skills="Vocabulaire et déduction."),
    "engrenages-du-moulin": dict(headline="Six niveaux, un stock exact de roues.", scoring="Place les roues sans dépasser les limites des axes. Après trois lancements ratés, recommence le niveau. Les résultats restent sur cet écran.", tips=["Une petite roue tourne vite : réserve-la aux axes qui acceptent 36 tours/min.", "Commence par les axes à place ou vitesse limitée."], skills="Logique, rapports et planification."),
    "coffre-des-archivistes": dict(headline="Cinq voix, un seul mensonge.", scoring="Résous les six affaires en désignant le coupable et le menteur. Trois accusations incorrectes distinctes terminent une affaire. Les résultats restent sur cet écran.", tips=["Essaie chaque menteur possible et vérifie quelles déclarations deviennent fausses.", "Le coupable peut aussi être le menteur."], skills="Déduction et logique des propositions."),
    "fabrique-des-mots": dict(headline="Trois pièces, un mot juste.", scoring="Fabrique les huit mots des définitions. Trois mots faux distincts terminent la tentative. Les résultats restent sur cet écran.", tips=["Cherche d’abord la racine : elle porte le sens principal.", "L’indice pose une pièce juste sans retirer de tentative."], skills="Vocabulaire et morphologie."),
    "brigade-des-braises": dict(headline="Un front de feu, chaque tour compte.", scoring="Sauve tous les bâtiments et éteins le dernier foyer dans le temps imparti. Les résultats restent sur cet écran.", tips=["Observe les deux directions du vent avant d’arroser.", "Une case protégée reste humide pendant deux tours : utilise ta réserve avec soin."], skills="Anticipation, logique spatiale et gestion de ressources."),
    "elan-de-corde": dict(headline="Prends de l’élan et saisis le prochain ancrage.", scoring="Utilise tous les ancrages et atterris sur la plateforme avant de manquer de coups. Les résultats restent sur cet écran.", tips=["Observe le trajet prévu avant de lâcher la corde.", "Accroche-toi seulement lorsque le prochain ancrage est à portée."], skills="Précision, trajectoire et anticipation."),
    "vents-de-cuivre": dict(headline="Deux lettres, un ballon, des courants d’air.", scoring="Récupère les deux lettres et atteins exactement la piste en colonne 12, au niveau 1. Les résultats restent sur cet écran.", tips=["Observe le vent du niveau que tu vas atteindre.", "Économise le gaz et utilise l’annulation pour corriger une trajectoire."], skills="Planification, logique spatiale et anticipation."),
    "la-veine-bleue": dict(headline="Trois descentes pour rapporter trente points virtuels.", scoring="Rapporte 30 points virtuels en trois descentes maximum. Aucun pari, achat, argent ou récompense réelle. Les résultats restent sur cet écran.", tips=["Les minerais extraits disparaissent de la réserve ; observe les roches restantes.", "Remonte pour conserver tes points virtuels et utilise l’étai au bon moment."], skills="Probabilités, anticipation et gestion de ressources."),
    "provinces-en-couleurs": dict(headline="Une carte, quatre couleurs et des quotas exacts.", scoring="Colorie les six cartes sans partager de couleur entre voisines et en respectant les quotas. Trois validations fausses perdent une carte. Les résultats restent sur cet écran.", tips=["Commence par les provinces voisines d’indices verrouillés.", "Compare les quotas restants avant de valider."], skills="Logique spatiale et déduction."),
    "marche-aux-epices": dict(headline="Six jours pour gérer ton étal.", scoring="Atteins l’objectif de bourse virtuelle à la fermeture de chaque marché. Aucun achat ou profit réel. Les résultats restent sur cet écran.", tips=["Compare le prix du jour avec la prévision du lendemain.", "Envisage de vendre avant de réinvestir dans une autre épice."], skills="Planification, calcul et gestion de ressources."),
    "quatre-familles": dict(headline="Seize mots, quatre thèmes cachés.", scoring="Trouve les quatre familles de quatre mots. Quatre combinaisons fausses différentes terminent la grille. Les résultats restent sur cet écran.", tips=["Cherche des mots liés par un thème précis.", "Si le jeu indique « à un mot près », reviens sur une seule sélection."], skills="Vocabulaire, observation et associations d’idées."),
    "aiguillages-du-soir": dict(headline="Plusieurs trains, une seule horloge.", scoring="Conduis tous les convois vers leurs gares dans les trois scénarios. Une collision, une mauvaise gare ou l’épuisement des créneaux termine le scénario. Les résultats restent sur cet écran.", tips=["Observe les destinations avant de choisir une voie.", "Un détour prend un créneau de plus : anticipe les convergences."], skills="Planification, logique spatiale et anticipation."),
    "curling-des-glaces": dict(headline="Trois manches sur la glace.", scoring="Place tes pierres au plus près du centre. Le meilleur total après trois manches gagne ; une égalité donne un match nul. Contre le robot ou à deux sur le même appareil. Variante courte sans garde protégée. Les résultats restent sur cet écran.", tips=["Le balayage prolonge la glisse et réduit la courbe.", "Observe la trajectoire prévue et les pierres adverses."], skills="Précision, planification et anticipation."),
    "tempo-du-fleuret": dict(headline="Cinq touches, cinq choix, un adversaire.", scoring="Marque cinq touches avant le robot, ou mène au score après 24 échanges. Duel abstrait et simplifié, sans règlement sportif officiel. Les résultats restent sur cet écran.", tips=["Observe la distance et l’initiative avant chaque choix.", "Une fente manquée nécessite un échange de récupération."], skills="Anticipation, stratégie et rythme."),
    "ordre-du-defile": dict(headline="Un cortège, un seul ordre juste.", scoring="Place les participants selon les indices et valide leur ordre. Trois essais faux terminent le défilé. Les résultats restent sur cet écran.", tips=["Commence par les participants dont la position est imposée.", "Compare les indices d’antériorité et de voisinage avant de valider."], skills="Déduction, ordre et logique."),
    "perles-des-abysses": dict(headline="Six plongées fictives, une réserve à préserver.", scoring="Récolte les perles virtuelles puis refais surface avec l’objectif. La réserve fictive doit couvrir toute la remontée. Annuler permet de corriger un trajet. Aucun achat ni récompense réelle. Les résultats restent sur cet écran.", tips=["Calcule le coût de la remontée avant de choisir un palier.", "Observe les courants et la prochaine récolte."], skills="Planification, logique spatiale et gestion de ressources."),
    "motifs-de-mots": dict(headline="Un motif, une définition, six mots.", scoring="Trouve le mot juste parmi les six propositions. Trois essais distincts par manche. L’indice est gratuit ; annuler ne rend pas les essais dépensés. Les résultats restent sur cet écran.", tips=["Compare d’abord les répétitions de lettres.", "Vérifie que le mot répond aussi à la définition."], skills="Vocabulaire, observation et logique."),
    "cuisine-en-cadence": dict(headline="Trois postes, des commandes à servir à temps.", scoring="Planifie les étapes de chaque commande fictive et respecte les échéances des trois services. Une commande en retard termine le service. Les durées sont des unités abstraites de jeu, pas des recommandations alimentaires. Les résultats restent sur cet écran.", tips=["Fais travailler les postes libres en parallèle.", "Regarde l’échéance et les étapes restantes de chaque commande."], skills="Planification, logique et gestion du temps."),
    "skate-des-dunes": dict(headline="Trois pistes, des sauts à réceptionner.", scoring="Valide toutes les zones d’atterrissage et rejoins l’arrivée au sol avant la limite de coups. Le parcours et les trajectoires sont fictifs. Les résultats restent sur cet écran.", tips=["Observe la prévision du prochain coup.", "Adapte ta vitesse avant une réception sur une hauteur."], skills="Anticipation, trajectoire et précision."),
    "mosaiques-rivales": dict(headline="Trois carreaux, des motifs à compléter.", scoring="Place des pièces et marque des points virtuels avec les carrés nouvellement complétés. Le meilleur score après dix poses ou quand aucune pièce ne tient gagne. Duel local ou contre le robot ; égalité possible. Les résultats restent sur cet écran.", tips=["Observe les motifs qui rapporteront des points avant de poser.", "Anticipe les espaces disponibles pour les prochaines pièces communes."], skills="Stratégie, logique spatiale et anticipation."),
    "grand-plongeon": dict(headline="Trois sauts, trois rotations virtuelles.", scoring="Atteins 240 points virtuels en solo ou dépasse ton adversaire en duel local. Le deuxième objectif admet plus de séquences parfaites que les deux autres. Jeu sportif fictif, ni modèle physique ni conseil de pratique réelle. Les résultats restent sur cet écran.", tips=["Observe l’écart affiché et les pulsations restantes.", "Le mode pas à pas permet de choisir à ton rythme, dans le jeu."], skills="Calcul, anticipation et rythme."),
    "safari-des-cimes": dict(headline="Des oiseaux dessinés, neuf clichés virtuels.", scoring="Compose un album de six portraits virtuels. Quatre réussites suffisent pour gagner en neuf clichés. Aucun accès à la caméra, aucun enregistrement réel. Les résultats restent sur cet écran.", tips=["Vérifie le numéro du sujet et la présence d’autres oiseaux dans le cadre.", "En mouvement, un cadrage juste stabilise brièvement la scène avant le cliché."], skills="Observation, précision et anticipation."),
    "signaux-du-port": dict(headline="Seize lampes, six quais.", scoring="Allume toutes les lampes dans le budget de touches. Une annulation restaure le budget, même après une défaite. Les résultats restent sur cet écran.", tips=["Observe les lignes et colonnes qui contiennent le plus de lampes éteintes.", "Deux touches sur une même case annulent leur effet."], skills="Logique spatiale et déduction."),
    "duel-des-greniers": dict(headline="Douze lots, des paires à constituer.", scoring="Additionne les valeurs des lots et trois points virtuels par paire complète. Le meilleur total gagne contre le robot ou en duel local. Annuler restaure un tour en solo, un choix en duel, même après la fin. Les résultats restent sur cet écran.", tips=["Compare la valeur du lot et son éventuel bonus de paire.", "Observe les familles déjà prises par ton adversaire."], skills="Stratégie, calcul et anticipation."),
    "syllabes-en-file": dict(headline="Des syllabes en désordre, huit mots.", scoring="Assemble le mot correspondant à la définition. Trois erreurs terminent la manche. En Défi, un indice et annulation des choix corrects seulement ; en entraînement, indices et annulations libres. Les résultats restent sur cet écran.", tips=["Lis la définition avant de sélectionner la première syllabe.", "Repère les leurres qui ne font pas partie du mot."], skills="Vocabulaire, observation et logique."),
    "tours-de-la-ville": dict(headline="Une ville, six grilles et des silhouettes.", scoring="Place chaque hauteur une fois par ligne et colonne et respecte les indices des bords. Trois validations ratées terminent la grille ; indice gratuit et annulation possible. Les résultats restent sur cet écran.", tips=["Un indice de 1 impose l’immeuble le plus haut du côté observé.", "Commence par les lignes ou colonnes dont les contraintes sont les plus fortes."], skills="Déduction, logique spatiale et anticipation."),
    "tournee-du-cavalier": dict(headline="Un cavalier, toutes les cases.", scoring="Visite chaque case accessible une seule fois par un saut en L. Le blocage met fin à la tentative ; l’annulation permet de reprendre. La recherche d’indice est bornée et peut s’arrêter sans trancher. Les résultats restent sur cet écran.", tips=["Observe le nombre de sorties encore possibles après chaque saut.", "Garde les cases les plus isolées accessibles avant de poursuivre."], skills="Planification, logique spatiale et anticipation."),
    "expressions-en-scene": dict(headline="Une situation, le mot juste.", scoring="Retrouve le mot manquant dans huit expressions usuelles. Trois erreurs terminent une manche ; indice et annulation possibles. Les résultats restent sur cet écran.", tips=["Lis toute la situation avant de choisir.", "Utilise l’indice sur le sens de l’expression si tu hésites."], skills="Vocabulaire, observation et compréhension."),
    "solitaire-de-billes": dict(headline="Une seule bille au centre.", scoring="Saute par-dessus une bille pour la retirer. Termine avec une seule bille au centre ; tout blocage sans atteindre le but est une défaite. Deux plateaux courts et un classique de 33 trous ; annulation possible. Les résultats restent sur cet écran.", tips=["Réserve un chemin jusqu’au centre.", "Essaie les plateaux courts avant la croix classique."], skills="Logique spatiale et anticipation."),
    "duel-des-passages": dict(headline="Deux coureurs, une course de passages.", scoring="Atteins la ligne opposée ou ferme un passage sans supprimer le dernier trajet de ton rival. Les deux joueurs ont le même nombre de tours ; égalité si les deux arrivent, ou après 50 tours chacun sans arrivée. Solo contre le robot ou duel local. Les résultats restent sur cet écran.", tips=["Compare ton trajet à celui de ton rival.", "Garde tes barrières pour les passages les plus utiles."], skills="Stratégie, recherche de chemins et anticipation."),
    "atelier-des-plis": dict(headline="Une feuille, plusieurs couches, un motif.", scoring="Reproduis exactement le motif en huit modèles. Chaque perforation traverse toutes les couches de la case ; un trou en trop ou un budget épuisé termine la tentative. Annulation possible. Les résultats restent sur cet écran.", tips=["Observe le rabat hachuré avant chaque pli.", "Compare les épaisseurs au nombre de trous du modèle."], skills="Logique spatiale et anticipation."),
    "toits-du-soleil": dict(headline="Le soleil change, les ombres aussi.", scoring="Accumule le plus de lumière après huit manches. Chaque capteur bas éclairé rapporte un point, chaque haut éclairé deux, les capteurs derrière lui zéro. Solo contre le robot ou duel local. Les résultats restent sur cet écran.", tips=["Observe les prochaines directions du soleil.", "Anticipe l’ombre de tes propres capteurs hauts."], skills="Stratégie, placement et anticipation."),
    "depeches-codees": dict(headline="Plusieurs messages, un alphabet secret.", scoring="Déchiffre chaque lot grâce à la banque de mots. Trois compositions complètes différentes mais incorrectes terminent le lot. Un indice révèle un signe vide ; annuler ne rend pas les essais ni l’indice. Huit lots. Les résultats restent sur cet écran.", tips=["Compare les signes répétés dans les différents messages.", "Écarte les mots incompatibles avec les correspondances déjà trouvées."], skills="Déduction, vocabulaire et logique."),
    "rosace-des-eclats": dict(headline="Quatre formes, des éclats à anticiper.", scoring="Tourne la rosace au plus d’un quart de tour par vague. Une vague simple vaut un point, une double trois. Trois erreurs terminent le parcours. Trois parcours et un mode Pas à pas sans chronomètre ni record comparé. Les résultats restent sur cet écran.", tips=["Observe la forme et la direction des deux prochaines vagues.", "Prépare ta rotation avant l’impact."], skills="Observation, anticipation et coordination."),
    "circuit-des-citernes": dict(headline="L’eau circule, les vannes s’inversent.", scoring="Atteins exactement les volumes cibles dans le budget de coups. Chaque transfert utilise le débit maximal possible et inverse uniquement sa vanne. Les vannes bloquées ne coûtent aucun coup ; annule ou recommence si nécessaire. Huit circuits. Les résultats restent sur cet écran.", tips=["Observe la capacité restante avant chaque transfert.", "Anticipe le sens de la vanne après son utilisation."], skills="Logique, planification et conservation des volumes."),
    "duel-des-derives": dict(headline="Deux flottilles, un vent commun.", scoring="Fais sortir le plus de barques de ton camp après huit manches. Chaque vent déplace les deux flottilles d’une case ; réserves limitées, vent opposé au dernier interdit. Si toutes les barques sortent, égalité à la fin de la manche. Solo contre le robot ou duel local. Les résultats restent sur cet écran.", tips=["Vérifie les sorties prévues avant de choisir un vent.", "Garde des réserves pour les dernières manches."], skills="Stratégie, anticipation et gestion des réserves."),
    "imprimerie-des-mots": dict(headline="Deux rotatives, les mots à remettre en place.", scoring="Recompose tous les mots selon les indices et la banque, accents compris, dans le budget de coups. Chaque levier tourne deux colonnes adjacentes en sens opposés ; annuler rend un coup. Huit éditions. Les résultats restent sur cet écran.", tips=["Compare chaque ligne à son indice.", "Anticipe les deux colonnes déplacées par un levier."], skills="Logique, vocabulaire et planification."),
    "ricochets-du-quai": dict(headline="Trois impulsions, des balises à collecter.", scoring="Choisis une direction et une puissance de 3, 5 ou 7 cases. Chaque balise traversée rapporte sa valeur, plus un point après le premier rebond. Trois impulsions par joueur ; objectif solo ou meilleur score en duel local, égalité possible. Trois parcours. Les résultats restent sur cet écran.", tips=["Observe la trajectoire prévue et sa case d’arrivée.", "Prépare le rebond qui facilitera ton prochain lancer."], skills="Anticipation, précision et logique spatiale."),
    "le-poids-du-doute": dict(headline="Neuf pièces, deux pesées, un doute.", scoring="Identifie la pièce la plus lourde parmi neuf en deux pesées maximum. Un seul choix est possible. Les résultats restent sur cet écran.", tips=["Compare trois pièces à trois autres.", "Si les plateaux restent à la même hauteur, examine les trois pièces restantes."], skills="Déduction et logique."),
    "les-encheres-du-phare": dict(headline="Deux mises orientent le faisceau.", scoring="Neuf ventes à offres secrètes, 18 pièces virtuelles chacun. La somme des mises déplace le faisceau sur trois lots ; la plus forte mise gagne le lot éclairé et seul le gagnant paie. Chaque trio lentille, huile et mèche ajoute 5 points. Solo contre le gardien ou duel local, égalité possible. Aucun pari ni achat réel. Les résultats restent sur cet écran.", tips=["Même une offre perdante peut détourner le faisceau.", "Surveille les trios que ton rival peut compléter."], skills="Stratégie, anticipation et calcul."),
    "le-de-des-cimes": dict(headline="Un dé, six sommets à atteindre.", scoring="Fais basculer le dé vers F. Pour franchir une porte numérotée, la face du dessus doit correspondre au chiffre après le mouvement. Évite les trous ; annule ou recommence si nécessaire. Six parcours. Les résultats restent sur cet écran.", tips=["Observe les faces du dessus, du nord et de l’est pour prévoir le prochain résultat.", "Un détour peut donner la bonne orientation pour franchir une porte."], skills="Logique spatiale et anticipation."),
    "fils-de-minuit": dict(headline="Des étoiles à échanger, des fils à démêler.", scoring="Échange deux étoiles mobiles sans déplacer le pôle A. Les fils restent attachés aux mêmes étoiles. Supprime tous les croisements, signalés en pointillés. Six cartes. Les résultats restent sur cet écran.", tips=["Choisis d’abord les étoiles reliées à plusieurs voisins.", "Utilise la seconde sélection sur la même étoile pour annuler un choix."], skills="Réflexion et organisation spatiale."),
    "encre-vagabonde": dict(headline="Huit dessins, un trait continu.", scoring="Depuis le point plein, parcours chaque trait une seule fois et termine sur le carré. Tu peux revoir un point plusieurs fois. Annule une étape si tu es bloqué ; l’indice garde un chemin possible. Les résultats restent sur cet écran.", tips=["Observe les branches qui pourraient rester isolées.", "L’indice propose un prochain point permettant de terminer le dessin."], skills="Logique, observation et planification."),
    "duel-des-deux-rives": dict(headline="Douze jetons, deux extrémités, une inversion.", scoring="Prends un jeton à gauche ou à droite. Chaque joueur peut inverser une seule fois le signe de sa prise. Le meilleur total après douze prises gagne, égalité possible. La revanche reprend la même file avec l’autre joueur en premier ; Nouvelle file mélange les jetons. Solo contre le robot ou duo local. Les résultats restent sur cet écran.", tips=["Compare les deux bouts et les jetons qui deviendront accessibles.", "Garde ton inversion pour modifier une prise décisive."], skills="Stratégie, calcul et anticipation."),
    "sablier-de-brume": dict(headline="Trois coupes, un stock de sable commun.", scoring="Remplis trois coupes dans leur zone pendant cinq manches chronométrées. Deux vannes ouvertes au maximum : le débit total est plus rapide en relais. Évite le débordement et vise 4 500 points sur 5 000. La brume masque les niveaux, pas les commandes. Les résultats restent sur cet écran.", tips=["Ouvre deux vannes pour gagner du temps.", "Les mentions Trop bas, En zone et Trop haut indiquent l’appartenance exacte à la zone."], skills="Précision, gestion de ressources et anticipation."),
    "jardin-des-saisons": dict(headline="Des floraisons à préparer au fil des saisons.", scoring="Planifie six calendriers avec des graines, de l’eau et de la lumière limitées. Chaque demande précise combien de fleurs doivent être ouvertes pendant une semaine. Après trois validations ratées, une seule récupération peut rouvrir le niveau avec une validation restante. Les résultats restent sur cet écran.", tips=["Anticipe la lumière de chaque semaine de floraison.", "L’indice propose une plantation qui conserve une solution."], skills="Planification, logique et gestion de ressources."),
    "atelier-des-temperatures": dict(headline="Une plaque, des impulsions et des échanges simultanés.", scoring="Ajoute ou retire quatre points sur une case encadrée. Chaque voisine orthogonale plus froide d’au moins trois points reçoit un point lors de la diffusion simultanée. Atteins les cibles des six plaques avant d’épuiser les impulsions. Les résultats restent sur cet écran.", tips=["Chaque impulsion peut modifier plusieurs cases à la fois.", "Anticipe les écarts entre toutes les cases voisines."], skills="Logique, calcul et anticipation."),
    "atelier-des-aimants": dict(headline="Des aimants, des pièces d’acier et une cible.", scoring="Choisis un aimant puis attire ou repousse toutes les pièces alignées dans son champ. Les murs et les autres aimants arrêtent le champ ; une case occupée au début reste bloquée pendant l’impulsion. Recouvre toutes les cibles des six ateliers sans dépasser le budget. Les résultats restent sur cet écran.", tips=["Observe les pièces que l’impulsion déplacera ensemble.", "Utilise un indice ou annule un geste pour changer de piste."], skills="Logique spatiale et anticipation."),
    "cartographe-des-echos": dict(headline="Des stations, des échos et des balises cachées.", scoring="Chaque sonde révèle les distances orthogonales triées vers toutes les balises. Marque les positions, puis valide lorsque les indices isolent une seule combinaison. Six cartes à une, deux ou trois balises. Épuiser le budget sans solution unique ou valider une carte incorrecte fait perdre. Les résultats restent sur cet écran.", tips=["Les stations ouvertes peuvent être relues sans dépenser de sonde.", "Choisis une station qui permet d’éliminer les hypothèses restantes."], skills="Déduction, distances et planification."),
    "duel-de-nim": dict(headline="Adaptation du jeu classique de Nim", scoring="Retire un ou plusieurs jetons d’un seul tas à chaque tour. Le dernier jeton donne la victoire. Cinq tables, solo contre un robot stratégique ou duo sur le même écran. Les résultats restent sur cet écran.", tips=["Observe la répartition des jetons entre tous les tas avant de choisir.", "Essaie de laisser une position équilibrée à ton adversaire."], skills="Stratégie, calcul et anticipation."),
    "points-et-carres": dict(headline="Adaptation du jeu classique des points et carrés", scoring="Sur un plateau de 2 × 2 ou 3 × 3 carrés, trace un côté libre. Fermer un carré rapporte un point et permet de rejouer ; un même trait peut fermer deux carrés. Le plus grand total gagne, égalité possible. Solo contre le robot ou duo sur le même écran. Les résultats restent sur cet écran.", tips=["Évite de laisser trois côtés tracés autour d’un carré si tu ne peux pas le fermer.", "Cherche les chaînes de carrés qu’un même joueur peut terminer."], skills="Stratégie, observation et anticipation."),
    "rectangles-a-chiffres": dict(headline="Adaptation du jeu classique de partition rectangulaire", scoring="Choisis deux coins opposés pour tracer un rectangle contenant exactement un chiffre égal à son aire. Recouvre toute la grille sans chevauchement. Six grilles à solution unique, indices, annulation et reprise sans limite. Les résultats restent sur cet écran.", tips=["Un rectangle peut former une seule ligne ou colonne.", "Utilise un indice ou annule un rectangle incompatible avec la solution."], skills="Déduction, géométrie et observation."),
    "atelier-des-tamis": dict(headline="Des filtres croisés et deux commandes à remplir.", scoring="Choisis une forme ou une couleur pour extraire toutes les particules restantes correspondantes. Le lot entier va dans un seul bac : A décompte les formes, B les couleurs. Un surplus fait perdre la manche. Remplis exactement les besoins et vide le tamis dans le budget de passages. Les résultats restent sur cet écran.", tips=["Observe ce qui reste après chaque extraction.", "Vérifie les besoins du bac avant d’envoyer un lot."], skills="Logique, observation et anticipation."),
    "boucle-des-perles": dict(headline="Adaptation du jeu classique Masyu", scoring="Trace une seule boucle orthogonale fermée qui passe par toutes les perles, sans croisement. Traverse les perles blanches tout droit et tourne dans au moins une des deux cases voisines empruntées ; tourne sur les perles noires et continue tout droit dans les deux cases voisines. Six grilles à solution unique, traits modifiables, annulation et indice sans pénalité. Les résultats restent sur cet écran.", tips=["Commence par les perles noires proches du bord.", "Une boucle fermée incorrecte reste modifiable : retire un trait ou demande un indice."], skills="Déduction, observation et logique spatiale."),
    "grille-binaire": dict(headline="Adaptation du jeu classique Takuzu", scoring="Complète six grilles de 4 × 4 et 6 × 6 à solution unique. Chaque ligne et colonne contient autant de 0 que de 1, jamais trois chiffres identiques d’affilée ; les lignes et les colonnes doivent toutes être distinctes entre elles. Indices, annulation avant victoire et reprise. Les résultats restent sur cet écran.", tips=["Deux chiffres identiques côte à côte imposent le chiffre opposé aux cases voisines.", "Vérifie aussi l’équilibre et les lignes ou colonnes identiques."], skills="Déduction, observation et logique."),
    "archipel-des-lagunes": dict(headline="Adaptation du casse-tête classique Nurikabe", scoring="Six grilles de 4 × 4 à 6 × 6 à solution unique. Chaque île contient un seul nombre qui indique sa taille, case chiffrée comprise. Les îles sont reliées par les côtés sans se toucher entre elles par un côté. Toute la mer forme une zone connectée, sans carré de 2 × 2 entièrement marin. Termine toutes les cases pour gagner. Indice explicite sans modification et annulation avant victoire. Les résultats restent sur cet écran.", tips=["Une île chiffrée 1 est entourée de mer sur ses côtés.", "Vérifie que la mer peut toujours se rejoindre et ne forme aucun carré de quatre cases."], skills="Déduction, observation et logique spatiale."),
    "tentes-et-arbres": dict(headline="Adaptation du casse-tête classique Tentes et arbres", scoring="Six grilles de 5 × 5 et 6 × 6 à solution unique. Place une tente pour chaque arbre, avec une attribution différente par voisinage orthogonal. Les tentes ne se touchent jamais, même en diagonale, et les quotas de chaque ligne et colonne doivent être respectés. Herbe facultative, indices et annulation avant victoire. Les résultats restent sur cet écran.", tips=["Commence par les arbres qui n’ont qu’une case voisine disponible.", "Une ligne dont le quota est atteint ne peut accueillir aucune autre tente."], skills="Déduction, observation et logique spatiale."),
    "golf-des-cartes": dict(headline="Adaptation du jeu classique de golf de cartes", scoring="Dévoile ou échange six cartes pour obtenir le score le plus bas. Les paires verticales de même rang s’annulent. Après un premier jeu entièrement dévoilé, l’adversaire joue son dernier tour, dans la limite de 48 tours. La pioche vide sans finisseur termine la manche. Solo contre le robot ou duo sur le même écran, sans mise ni argent. Les résultats restent sur cet écran.", tips=["La défausse doit être échangée, pas défaussée de nouveau.", "Cherche les paires et les cartes de faible valeur."], skills="Observation, mémoire et anticipation."),
    "cribbage": dict(headline="Adaptation du jeu classique de cribbage", scoring="Deux joueurs reçoivent six cartes et en donnent deux au crib du donneur. Le non-donneur joue en premier ; avance les séries sans dépasser 31, puis compte les mains et le crib. Les combinaisons de 15, paires, suites, couleurs et valet de la coupe rapportent des points. Le donneur change à chaque manche et le premier à 121 points gagne immédiatement. Solo contre le robot ou duo sur le même écran, sans mise ni argent. Les résultats restent sur cet écran.", tips=["Observe les cartes qui peuvent former 15 et les suites avant la défausse.", "Au jeu des cartes, évite de laisser un total facile à compléter à 15 ou 31."], skills="Calcul mental, anticipation et stratégie."),
    "cases-effacees": dict(headline="Adaptation du casse-tête classique Hitori", scoring="Six grilles de 4 × 4 à 6 × 6 à solution unique. Masque les chiffres répétés : chaque ligne et chaque colonne ne contient que des chiffres clairs distincts. Deux cases noires ne se touchent jamais par un côté, et toutes les cases claires restent reliées par les côtés. Les repères clairs sont facultatifs. Indice explicite sans modification et annulation. Les résultats restent sur cet écran.", tips=["Observe les chiffres répétitifs et les cases noires voisines.", "Ne coupe pas les passages entre les cases claires."], skills="Déduction et logique spatiale."),
    "fuseaux-en-escale": dict(headline="Puzzle horaire original PlayBed Studio", scoring="Six itinéraires de trois à six étapes à solution unique. Règle le départ UTC et chaque escale de 1 à 3 ou 4 heures selon le niveau. Toutes les fenêtres locales doivent être respectées, début inclus et fin exclue, sans dépasser le budget. Les décalages et vols sont des données de jeu, sans heure d’été ni changement de date. Trois validations, indice qui règle une valeur et annulation. Les résultats restent sur cet écran.", tips=["Convertis chaque heure UTC avec le décalage affiché.", "Vérifie le budget total et les fenêtres avant de valider."], skills="Calcul mental, déduction et planification."),
    "poursuite-sur-piste": dict(headline="Poursuite cycliste originale PlayBed Studio", scoring="Trois épreuves de huit tours. Choisis l’allure et prépare un relais pour répartir l’effort entre quatre cyclistes. Un relais place le premier en dernière position avant le tour. À énergie négative, un cycliste décroche définitivement. Trois arrivants doivent terminer dans le délai. Les résultats restent sur cet écran.", tips=["Change de leader avant que son énergie ne s’épuise.", "Équilibre allure et aspiration pour préserver au moins trois cyclistes."], skills="Anticipation, stratégie et gestion de l’effort."),
    "leviers-en-equilibre": dict(headline="Puzzle de leviers original", scoring="Six ateliers à solution unique. Place chaque masse une fois pour atteindre la charge cible et égaliser les moments de part et d’autre du pivot. Indice explicite sans déplacement et annulation. Les résultats restent sur cet écran.", tips=["Commence par les masses fixes et les distances.", "Équilibre la charge et les moments simultanément."], skills="Calcul, déduction et logique."),
    "duel-des-blasons": dict(headline="Duel de cartes tactique original", scoring="Trois duels. Joue trois tours contre le rival déterministe ; contrôle les blasons en transférant l’influence sans dépasser les bornes. Le même trajet orienté est interdit au tour suivant. Égalité possible, sans mise ni argent. Les résultats restent sur cet écran.", tips=["Anticipe la réponse du rival.", "Vérifie le trajet précédent et la valeur de chaque transfert."], skills="Anticipation, stratégie et calcul."),
    "recto-verso-des-sommes": dict(headline="Puzzle de cartes bifaces original", scoring="Six grilles à solution unique. Retourne les cartes mobiles pour atteindre simultanément toutes les sommes des lignes et colonnes. Indice non mutant et annulation. Les résultats restent sur cet écran.", tips=["Compare les deux valeurs de chaque carte.", "Commence par les lignes ou colonnes dont les changements possibles sont limités."], skills="Calcul mental, déduction et logique."),
    "phares-en-veille": dict(headline="Adaptation du casse-tête classique Akari", scoring="Six baies de 4 × 4 à 6 × 6 à solution unique. Les phares éclairent lignes et colonnes jusqu’aux rochers, sans se voir ; les chiffres imposent le nombre de phares adjacents. Repères facultatifs, indice non mutant et annulation. Les résultats restent sur cet écran.", tips=["Un rocher 0 interdit les phares voisins.", "Observe les segments d’eau qui ne voient aucun phare possible."], skills="Déduction, observation et logique spatiale."),
    "chemin-des-nombres": dict(headline="Chemin numéroté original PlayBed Studio", scoring="Six grilles de 4 × 4 à 6 × 7 à solution unique. Place les nombres de 1 à N pour que chacun touche le précédent et le suivant, par un côté ou par un coin, autour d’indices dorés fixes. Conflits signalés en direct, validation libre et illimitée, indice et annulation. Les résultats restent sur cet écran.", tips=["Pars des indices dorés et de leurs voisins possibles.", "Un nombre qui ne touche ni son prédécesseur ni son successeur est en conflit."], skills="Déduction, logique spatiale et planification."),
    "telegraphe-des-lucioles": dict(headline="Puzzle de circuits booléens original PlayBed Studio", scoring="Six circuits à solution unique. Allume les entrées pour que chaque lampe atteigne sa cible ; validation libre et sans pénalité. Les résultats restent sur cet écran.", tips=["Remonte depuis les lampes cibles vers les relais qui les alimentent.", "Un XOR émet 1 exactement quand ses deux entrées diffèrent."], skills="Logique booléenne, déduction et planification."),
    "passages-divisibles": dict(headline='Énigmes numériques de divisibilité', scoring='Six défis à solution unique : franchis chaque porte en respectant la divisibilité du préfixe indiqué. Les résultats restent sur cet écran.', tips=['Observe les portes dont la contrainte limite le premier chiffre.', 'Vérifie les préfixes avant de valider.'], skills='Calcul, divisibilité et logique.'),
    "pyramide-des-ecarts": dict(headline='Pyramides de différences absolues', scoring='Six défis à solution unique : chaque case supérieure est la différence absolue des deux cases du dessous. Les résultats restent sur cet écran.', tips=['Commence par les écarts imposés.', 'Compare les deux valeurs voisines avant de modifier la base.'], skills='Calcul mental et déduction.'),
    "quai-suspendu": dict(headline='Coordination de deux treuils', scoring='Pilote les deux extrémités de la passerelle ; les deux contacts doivent être maintenus ensemble pendant une seconde. Les résultats restent sur cet écran.', tips=['Ajuste les extrémités séparément.', 'Anticipe la position des appuis mobiles.'], skills='Coordination et observation.'),
    "point-de-fuite": dict(headline='Observation de lignes convergentes', scoring='Place le repère au point de convergence ; les prolongements révèlent l’écart après validation. Les résultats restent sur cet écran.', tips=['Prolonge mentalement plusieurs segments.', 'Utilise leur intersection plutôt qu’un seul segment.'], skills='Perception spatiale et perspective.'),
    "dominos-du-registre": dict(headline='Appariement logique de dominos', scoring='Six grilles de chiffres à solution unique. Utilise chaque paire non ordonnée une fois, sans chevauchement. Les résultats restent sur cet écran.', tips=['Commence par une paire qui apparaît rarement parmi les voisins.', 'Un domino 1–2 est identique à 2–1.'], skills='Déduction, appariement et logique spatiale.'),
    "etoiles-des-secteurs": dict(headline='Placement d’étoiles sous contraintes', scoring='Six grilles originales : une étoile par ligne, colonne et secteur, aucun contact même diagonal. Les résultats restent sur cet écran.', tips=['Repère les secteurs dont peu de cases sont disponibles.', 'Après chaque étoile, observe sa ligne, sa colonne et ses diagonales proches.'], skills='Logique spatiale et déduction.'),
    "boucle-du-robot": dict(headline='Programmation d’un trajet répété', scoring='Compose un bloc de directions exécuté deux fois ; il faut visiter les balises dans l’ordre sans collision. Les résultats restent sur cet écran.', tips=['Observe les déplacements du premier passage.', 'Simule aussi le second avant de valider.'], skills='Algorithmique, anticipation et logique.'),
    "tri-des-wagons": dict(headline='Tri avec file et voie d’attente', scoring='Six défis : expédie tous les wagons dans l’ordre cible en respectant la capacité de la voie d’attente et le budget. Les résultats restent sur cet écran.', tips=['Identifie le prochain wagon attendu.', 'Prévois l’ordre de ressortie de la voie d’attente.'], skills='Planification et logique.'),
    "vitraux-fragmentes": dict(headline='Déduction par vues partielles', scoring='Deux fenêtres complémentaires restent visibles ; choisis le seul vitrail qui correspond aux deux. Les résultats restent sur cet écran.', tips=['Élimine les motifs incompatibles avec une première fenêtre.', 'Vérifie ensuite les symboles visibles dans la seconde.'], skills='Observation et logique visuelle.'),
    "tour-du-potier": dict(headline='Modelage et précision du profil', scoring='Ajuste le rayon pendant la montée de l’outil pour approcher toute la silhouette de référence. Les résultats restent sur cet écran.', tips=['Anticipe les changements de largeur.', 'Ajuste la vitesse si nécessaire.'], skills='Coordination et précision.'),
    "reliefs-en-projection": dict(headline='Reconstruction de volumes par projections', scoring='Six reliefs de hauteur 0 à 3 : chaque ligne et colonne doit respecter son total et son maximum. Les résultats restent sur cet écran.', tips=['Commence par les indices fixes et les petits maxima.', 'Une hauteur zéro est une case vide confirmée, pas une inconnue.'], skills='Logique spatiale et calcul.'),
    "galaxies-symetriques": dict(headline='Partition de régions par symétrie centrale', scoring='Six cartes à solution unique : attribue les cases et leurs jumelles à des régions connexes autour des centres fixes. Les résultats restent sur cet écran.', tips=['Observe la position des ancrages.', 'Vérifie que la jumelle reste à l’intérieur de la carte.'], skills='Symétrie, géométrie et déduction.'),
    "lanternes-du-ravin": dict(headline='Traversées et budget de temps', scoring='Six traversées originales : fais passer tous les voyageurs et la lanterne dans le temps autorisé. Les résultats restent sur cet écran.', tips=['Compare les temps des voyageurs.', 'Prévois qui rapporte la lanterne.'], skills='Planification et optimisation.'),
    "tissage-des-rubans": dict(headline='Traçage de chemins disjoints', scoring='Six grilles : relie les extrémités correspondantes et couvre le plateau sans croisement. Les résultats restent sur cet écran.', tips=['Observe les extrémités proches des bords.', 'Réserve de la place aux autres rubans.'], skills='Logique spatiale et anticipation.'),
    "malles-du-depart": dict(headline='Optimisation d’un chargement', scoring='Choisis les objets apportant la valeur maximale sans dépasser la capacité de la malle. Les résultats restent sur cet écran.', tips=['Compare plusieurs combinaisons plutôt que le seul objet le plus rentable.', 'Surveille ensemble le poids et la valeur.'], skills='Optimisation et calcul mental.'),
    "vigies-du-marche": dict(headline='Couverture minimale d’un marché', scoring='Place le nombre minimum de vigies pour couvrir chaque étal directement ou par un voisin immédiat. Les résultats restent sur cet écran.', tips=['Repère les étals aux nombreux voisins.', 'Vérifie tous les étals avant de valider.'], skills='Stratégie, couverture de graphe et déduction.'),
    "eclat-repere": dict(headline='Repérage visuel et mémoire', scoring='Retrouve trois fois par niveau l’unique case signalée ; durée réglable et alternative annoncée disponibles. Les résultats restent sur cet écran.', tips=['Repère la ligne et la colonne.', 'Ajuste la durée ou utilise l’alternative accessible.'], skills='Observation et mémoire spatiale.'),
    "juste-instant": dict(headline='Adresse et précision temporelle', scoring='Arrête le curseur oscillant dans la zone dorée trois fois par niveau. Les résultats restent sur cet écran.', tips=['Observe la direction et la vitesse du curseur.', 'Utilise la vitesse réglable pour t’entraîner.'], skills='Adresse, rythme et anticipation.'),
    "dalles-du-givre": dict(headline='Trajets par glissades rectilignes', scoring='Six labyrinthes : le pion glisse jusqu’à un obstacle ; il doit s’arrêter à l’arrivée en un minimum de glissades. Les résultats restent sur cet écran.', tips=['Prévois le point d’arrêt avant chaque glissade.', 'Utilise les obstacles pour changer de direction.'], skills='Logique spatiale et optimisation.'),
    "monnaie-du-comptoir": dict(headline='Rendu de monnaie à stock limité', scoring='Six commandes : compose exactement le montant demandé sans dépasser le stock et avec le minimum de pièces. Les résultats restent sur cet écran.', tips=['Vérifie chaque quantité disponible.', 'Compare les rendus possibles avant de valider.'], skills='Calcul mental et optimisation.'),
}


def approved_manifest(slug, pin):
    folder = ROOT / slug
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Dossier Originals non validé")
    raw = read_limited(folder / "manifest.json", MAX_MANIFEST)
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Manifeste Originals non validé")
    manifest = json.loads(raw, object_pairs_hook=strict_object)
    files = manifest.get("files", {})
    if (manifest.get("schema") != 1 or manifest.get("slug") != slug
            or manifest.get("origin", {}).get("type") != "original"
            or not {"index.html", "style.css", "game.js"} <= set(files)
            or not set(files) <= {"index.html", *ASSETS}
            or any(not isinstance(v, str) or not HASH.fullmatch(v) for v in files.values())):
        raise ValueError("Manifeste Originals non validé")
    return manifest


def verified_asset(slug, manifest, filename):
    if filename not in manifest["files"] or filename not in {"index.html", *ASSETS}:
        raise ValueError("Ressource Originals non validée")
    folder = ROOT / slug
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Dossier Originals non validé")
    data = read_limited(folder / filename, MAX_FILE)
    if sha256(data).hexdigest() != manifest["files"][filename]:
        raise ValueError("Fichier Originals non validé")
    return data


def reviewed_files():
    """Full validation for the legacy pilot and tests; runtime uses lazy assets."""
    manifest = approved_manifest(SLUG, MANIFEST_HASH)
    validate_package(FOLDER)
    return manifest, {n: verified_asset(SLUG, manifest, n) for n in manifest["files"]}


# Small metadata only at startup. No candidate or asset is loaded wholesale.
MANIFESTS = {slug: approved_manifest(slug, pin) for slug, pin in APPROVED.items()}
ORIGINALS = {}
ORIGINAL_CONTENT = {}
STUDIO_CREDIT = "Développé par PlayBed Studio"
# Two exact historical first-party labels; only APPROVED pinned originals are in MANIFESTS.
STUDIO_AUTHORS = frozenset({"PlayBed Originals", "PlayBed Studio"})
for slug, manifest in MANIFESTS.items():
    edit = EDITORIAL[slug]
    ORIGINALS[slug] = dict(name=manifest["title"], tag=CATEGORY[manifest["category"]], description=manifest["objective"])
    if manifest["origin"].get("author") in STUDIO_AUTHORS:
        ORIGINALS[slug]["studio_credit"] = STUDIO_CREDIT
    ORIGINAL_CONTENT[slug] = dict(headline=edit["headline"], objective=manifest["objective"],
                                  rules=manifest["rules"] + edit.get("extra_rules", []),
                                  scoring=edit["scoring"], tips=edit["tips"], skills=edit["skills"])


def register_originals(app):
    @app.get("/arcade/originals/<game>/")
    def original_game(game):
        if game not in MANIFESTS:
            abort(404)
        try:
            html = verified_asset(game, MANIFESTS[game], "index.html").decode("utf-8")
        except (ValueError, OSError, UnicodeError):
            abort(404)
        theme = url_for("static", filename="js/studio-theme.js")
        motion = url_for("static", filename="js/game-motion.js")
        launch_css = url_for("static", filename="css/game-launch.css")
        launch_js = url_for("static", filename="js/game-launch.js")
        # Apply the platform preference before deferred gameplay scripts. The
        # sealed game's own CSS remains authoritative; no styles are injected.
        scripts = (f'<script src="{theme}"></script>'
                   f'<script defer src="{motion}"></script>'
                   f'<link rel="stylesheet" href="{launch_css}">'
                   f'<script defer src="{launch_js}" data-launch-mode="entry"></script>')
        from guest_identity import guest_pseudo
        if session.get("handle") or guest_pseudo():
            recents = url_for("static", filename="js/recent-games.js")
            scripts += f'<script defer src="{recents}" data-recent-game="{escape(game, quote=True)}"></script>'
        html = html.replace("</head>", scripts + "</head>")
        # Place the navigation outside the game main: some desktop boards use
        # named grid areas and six approved games have no header at all.
        back = escape(url_for("games_catalog"), quote=True)
        nav = ('<nav class="pb-studio-game-nav" aria-label="Navigation PlayBed">'
               '<span class="pb-studio-game-brand"><svg viewBox="0 0 36 36" width="32" height="32" '
               'aria-hidden="true" focusable="false"><rect width="36" height="36" rx="9" fill="#ffcf39"/>'
               '<path d="M8 28V8h13a7 7 0 0 1 0 14h-6v6zm7-16v7l7-3.5Z" fill="#191919" fill-rule="evenodd"/>'
               '</svg><span>PlayBed</span></span>'
               f'<a class="pb-studio-game-back" href="{back}">Retour aux jeux</a></nav>')
        html = html.replace("<main>", nav + "<main>", 1)
        if ORIGINALS[game].get("studio_credit"):
            credit = escape(ORIGINALS[game]["studio_credit"])
            html = html.replace("</main>", f'<p class="studio-game-credit"><small>{credit}</small></p></main>', 1)
        return Response(html, headers={"Cache-Control": "private, no-store"}, mimetype="text/html")

    @app.get("/arcade/originals/<game>/<filename>")
    def original_asset(game, filename):
        if game not in MANIFESTS or filename not in ASSETS:
            abort(404)
        try:
            data = verified_asset(game, MANIFESTS[game], filename)
        except (ValueError, OSError):
            abort(404)
        return Response(data, mimetype=ASSETS[filename], headers={"Cache-Control":"private, no-cache"})
