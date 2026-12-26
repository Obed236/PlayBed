# PlayBed Originals, lot Muse 03

Trois jeux originaux de logique, de réflexion et de lettres soumis dans la
PR #77 (source bfba541ae17665255006b64a5d705c4e96b5e615), intégrés localement
pour PlayBed 5.5.18. Le catalogue contient 123 titres distincts
(100 de base et 23 Originals). Les niveaux et grilles ne sont pas
comptés séparément.

## Jeux

- **Provinces en couleurs** : six cartes, quatre couleurs, quotas exacts,
  voisines de couleurs différentes et indices verrouillés. Chaque carte a
  une seule coloration valide. Une carte complète s’évalue ; trois
  validations fausses terminent la tentative. L’annulation ne rouvre pas
  une carte terminée.
- **Le marché aux épices** : six marchés simulés de six jours. Gère un étal
  de capacité limitée (quatre caisses au plus par épice), anticipe les
  prix exacts du lendemain et liquide le stock au dernier jour pour
  atteindre l’objectif. Les pièces sont fictives ; aucun argent ni
  achat réel. L’annulation restaure l’état précédent sans inventer
  de bénéfice ni de ressource.
- **Quatre familles** : six grilles de seize mots, quatre familles de
  quatre mots par thème caché. Une combinaison déjà essayée ne consomme
  pas une nouvelle erreur. Quatre combinaisons fausses différentes
  terminent la grille, qui peut alors révéler les solutions sans les
  compter comme familles trouvées. L’annulation ne rend pas les erreurs.

Les jeux et leurs illustrations sont originaux, autonomes, jouables en
solo, sans ressource tierce. Aucun stockage persistant ni score distant ;
les pièces et scores virtuels restent sur l’écran du jeu, sans classement.
Le compte PlayBed permet l’accès aux routes authentifiées.

## Provenance et intégration

Révisions de QA et manifestes scellés :

- Provinces : e8c76b665c3cc0409a10f64546b8d04dab7a9126 ;
  ca33e9f1317191291ede4159023bfda3d7e95b7434d242df6154557de841ec1c.
- Marché : 5f874cf60abf3cb258a009ce49dab3c69f0a4c54 ;
  df099f3a94ef802bce1c508a4e968a601d9983c7677d9da8ac85b1651cffdffc.
- Familles : 54e768115ae78e31945b2ddcaf16b146ed8e3051 ;
  875c7daefefd0ad51670e2f9e23fe6b0a29cc1b98cee41360158133a9bb3fd68.

Le registre épingle explicitement ces manifestes ; l’inventaire contient
23 candidats et n’accorde aucune publication automatique. Les métadonnées,
illustrations originales et entrées éditoriales sont ajoutées sans supprimer
ni réordonner les 120 titres précédents entre eux. Le SDK de quarantaine
reste inchangé. Le document décrit une préparation locale, pas une mise
en ligne.

## Vérification

Les vérifications de règles d'origine sont conservées et renforcées par les
oracles de QA. Les six cartes, six marchés et six grilles sont solubles.

- `node tests/provinces_en_couleurs_logic.cjs`
- `node tests/provinces_en_couleurs_independent.cjs`
- `node tests/marche_aux_epices_logic.cjs`
- `node tests/marche_aux_epices_qa.cjs`
- `node tests/quatre_familles_logic.cjs`
- `python tests/provinces_en_couleurs_browser.py`
- `python tests/marche_aux_epices_qa_browser.py`
- `python tests/quatre_familles_browser.py`
- `PYTHONPATH=. python tests/muse_lot03_integration_browser.py`

Les trois suites autonomes couvrent clavier et tactile, 320, 390, 430 et 1280
pixels, victoire, défaite, annulation et états terminaux. Le test d’intégration
vérifie toutes les pages du catalogue, le sitemap canonique, les routes
publiques, puis les trois victoires avec un véritable compte de test local.
Il confirme qu’aucun résultat de ces jeux n’est écrit dans le classement.
