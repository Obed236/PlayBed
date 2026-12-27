# Diagnostic local du SDK : du refus à la prochaine vérification

Ce guide accompagne les modules présents dans le dépôt. Il ne propose ni un nouveau moteur ni une nouvelle version du SDK. À la révision examinée, `sdk.VERSION` vaut `0.2.0` et le format des descriptions de traces est `playbed.sdk.replay/1`. Ce constat local ne confirme pas une mise en ligne. Pour construire une première trace, suivre [le tutoriel](sdk-replay-tutoriel.md) ; pour le vocabulaire exhaustif, consulter [la référence](../sdk/REPLAY.md). Ici, on cherche surtout **pourquoi un contrôle échoue et à quelle étape reprendre**.

## 1. Choisir le bon contrôle

Exécuter les commandes depuis la racine d'une copie locale stable du dépôt, avec un interpréteur Python compatible, sans charger de journal réel ni de donnée joueur.

| Symptôme | Contrôle local | Interprétation et suite |
| --- | --- | --- |
| Un candidat est refusé ou un fichier a changé | `python -m sdk.verify_candidate studio/games/atelier-des-tamis` | Lire `checks.pipeline`, `findings` et les empreintes. Si la capture échoue ou une empreinte diffère, vérifier la copie et le manifeste ; ne pas resceller aveuglément un fichier inconnu. Repartir des octets relus. |
| Le paquet passe mais le profil HTML échoue | Même commande, `checks.html-profile` | Examiner le code et la ligne de la constatation lorsqu'ils sont fournis, notamment les ressources externes ou déclarations incompatibles. Corriger la cause et relancer, sans relâcher la CSP ni désactiver les vérifications. |
| Une image déclarée est refusée | Même commande, `checks.raster-profile` | Contrôler format et en-têtes, dimensions, budget de pixels ou animation interdite selon le code de refus. `not-applicable` signifie aucune image raster à examiner, pas un échec. |
| Plusieurs candidats doivent être contrôlés ensemble | `python -m sdk.verify_collection atelier-des-tamis` | Vérifier `collection_pipeline` et chaque statut de `candidates`, puis `totals`. La sélection ne garantit pas l'absence de doublons avec les candidats omis ; sans slug, la commande examine toute la collection locale. |
| Une description de test JSON est mal formée | `load_trace(texte)` | Lire le chemin de champ autorisé et le message de `TraceValidationError`. Corriger le fixture écrit à la main, non la règle de validation. |
| Deux descriptions valides diffèrent | `compare_json_traces(a, b)` | Lire d'abord le type de rapport ; une comparaison impossible n'est pas une différence entre deux traces valides. Une différence de longueur ne réaligne pas les événements. |
| La partie réelle ne se comporte pas comme prévu | Tests des règles avec oracle indépendant, puis navigateur isolé après revue | Une trace validée ou un manifeste conforme ne prouve ni le comportement visuel, ni les règles, ni l'absence de régression. Le test doit rester hors production ; sandbox Chromium activé et accès extérieur bloqué. |

Le contrôle d'auteur renvoie un rapport JSON sur stdout. Un code de sortie `0` ne signifie pas une publication autorisée. Un refus est `1` ; la commande de collection peut également retourner `2` pour une erreur de syntaxe ou de taille de rapport. Le rapport du candidat seul et celui de collection conservent `publication_allowed: false` et `candidate_executed: false`. Les empreintes SHA-256 du manifeste brut et du paquet vérifié sont deux informations distinctes. Les copies temporaires privées servent à vérifier les octets capturés ; elles ne certifient pas un dossier modifié ensuite. Pour les limites et précautions complètes, voir [le guide SDK](../sdk/README.md).

## 2. Petits exemples de diagnostic

Tous les fichiers de [sdk/examples/replay](../sdk/examples/replay/) ont été écrits synthétiquement pour ce guide. Aucune valeur n'a été récoltée sur un appareil, dans un compte ou pendant une partie. Les grandes valeurs sont des bornes du format, pas des données réalistes. Les fichiers `refus-*` sont volontairement invalides pour **le SDK**, même s'ils peuvent être acceptés par un parseur JSON ordinaire. Ne les corriger ni les normaliser avant le contrôle.

| Fichier | Attente exacte du SDK |
| --- | --- |
| [minimal.json](../sdk/examples/replay/minimal.json) | Valide : graine 0, aucun événement, dernier tick 0. Les champs facultatifs sont normalisés. |
| [bornes.json](../sdk/examples/replay/bornes.json) | Valide : graine 2147483647, 6 événements, dernier tick 1000000000000. Coordonnées et pointeurs aux bornes, plusieurs événements au même tick autorisés. |
| [bornes-variante.json](../sdk/examples/replay/bornes-variante.json) | Valide : 4 événements, graine et dernier tick identiques. Une coordonnée et le résultat attendu diffèrent de `bornes.json`. |
| [refus-champ.json](../sdk/examples/replay/refus-champ.json) | `metadata: champ non autorisé` |
| [refus-ticks.json](../sdk/examples/replay/refus-ticks.json) | `events[1].tick: tick non monotone` |
| [refus-tick-hors-borne.json](../sdk/examples/replay/refus-tick-hors-borne.json) | `JSON invalide : entier hors bornes` (limite contrôlée dès l'ingestion du texte) |
| [refus-cle-dupliquee.json](../sdk/examples/replay/refus-cle-dupliquee.json) | `JSON invalide : clé dupliquée` (ne pas passer d'abord par `json.loads`, qui pourrait écraser une clé) |
| [refus-entier-booleen.json](../sdk/examples/replay/refus-entier-booleen.json) | `seed: entier attendu (0..2147483647)` (`true` n'est pas un entier accepté) |

Les ticks sont des compteurs logiques ; deux événements au même tick restent distincts par leur ordre. Le score dans `expected` est une attente de test, jamais un score mesuré ou attribué. `trace_summary` renvoie un triplet `(seed, nombre d’événements, dernier tick)` ; le dernier tick vaut 0 pour une trace vide.

## 3. Reproduire les résultats

Le bloc suivant ouvre uniquement les huit exemples explicitement nommés ci-dessus. C'est l'appelant qui lit ces fichiers de test ; le SDK reçoit toujours du texte en mémoire et ne lit pas de trace sur le disque. Ne remplace pas ces noms par un chemin de fichier réel ou un journal de joueur.

```sh
python - <<'PY'
from pathlib import Path
from sdk.replay_trace import TraceValidationError, trace_summary
from sdk.trace_diff import load_trace, compare_json_traces, compare_traces

root = Path("sdk/examples/replay")
valides = {
    "minimal.json": (0, 0, 0),
    "bornes.json": (2147483647, 6, 1000000000000),
    "bornes-variante.json": (2147483647, 4, 1000000000000),
}
refus = {
    "refus-champ.json": "metadata: champ non autorisé",
    "refus-ticks.json": "events[1].tick: tick non monotone",
    "refus-tick-hors-borne.json": "JSON invalide : entier hors bornes",
    "refus-cle-dupliquee.json": "JSON invalide : clé dupliquée",
    "refus-entier-booleen.json": "seed: entier attendu (0..2147483647)",
}
textes = {nom: (root / nom).read_text(encoding="utf-8")
          for nom in (*valides, *refus)}
for nom, attendu in valides.items():
    assert trace_summary(load_trace(textes[nom])) == attendu, nom
    print(nom, "valide")
for nom, attendu in refus.items():
    try:
        load_trace(textes[nom])
    except TraceValidationError as exc:
        assert str(exc) == attendu, nom
        print(nom, "refus attendu :", exc)
    else:
        raise AssertionError(f"Refus attendu : {nom}")

base = textes["bornes.json"]
variante = textes["bornes-variante.json"]
identique = compare_json_traces(base, base)
different = compare_json_traces(base, variante)
invalide = compare_json_traces(base, textes["refus-ticks.json"])
normalise = compare_traces(
    load_trace(textes["minimal.json"]),
    {"events": [], "expected": {}, "seed": 0,
     "metadata": {}, "schema": "playbed.sdk.replay/1"},
)
assert identique["equal"] is True
assert normalise["equal"] is True
assert different["equal"] is False
assert different["report"].splitlines() == [
    "Traces différentes : 3 différence(s).",
    "- events : longueurs différentes",
    "- events[1].y : différent",
    "- expected['final_score'] : absent dans B",
]
assert invalide["equal"] is False
assert invalide["report"].startswith("Comparaison impossible : trace invalide.")
for rapport in (identique, different, invalide, normalise):
    assert rapport["publication_allowed"] is False
    assert rapport["candidate_executed"] is False
print(different["report"])
print(invalide["report"])
print("8 exemples conformes à leurs attentes ; 4 comparaisons vérifiées.")
PY
```

La variante est volontairement plus courte de deux événements et change une coordonnée. Le moteur de comparaison signale trois différences de structure : longueur, coordonnée et absence d'un champ attendu. Ce n'est pas un décompte des coups ou des erreurs de jeu ; les valeurs elles-mêmes ne figurent pas dans le rapport. Le test `normalise` vérifie que l'ordre des clés et les objets facultatifs vides n'introduisent pas de différence artificielle.

## 4. Quand s'arrêter

Les diagnostics portent uniquement sur les octets, la forme des données et les règles statiques documentées. Ils ne capturent ni ne rejouent d'événements, ne prouvent pas le déterminisme réel d'un moteur, ne valident pas la sémantique d'un résultat attendu et n'anonymisent pas les nombres que leur fournit l'appelant. Le profil raster ne décode pas les images. Il est donc normal qu'une copie conforme exige encore une revue de droits, de JavaScript et de CSS, des tests des règles et un navigateur isolé. Ne jamais utiliser un rapport d'auteur comme autorisation de publier, ni alimenter ces exemples avec des données d'activité utilisateur ou des identifiants.

Pour vérifier les suites existantes après modification d'un candidat :

```sh
python -m unittest discover -s tests -p 'test_sdk*.py' -v
```

Les huit exemples de ce guide et le bloc de reproduction ont été vérifiés avec les API actuelles du SDK. Ils n'ajoutent aucune fonctionnalité, aucun test de production, aucun changement de pipeline et aucun suivi des joueurs.
