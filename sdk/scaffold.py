"""PlayBed SDK — générateur de squelette de jeu candidat (v0.1).

Crée un dossier de jeu conforme au manifeste v1 utilisé par le pipeline de
prévalidation (studio/pipeline.py). L'outil n'exécute jamais le code d'un jeu,
n'écrit jamais dans static/ et ne publie rien.

Usage :
    python -m sdk.scaffold mon-jeu "Mon Jeu" logique mecanique-unique \
        --target builds/mon-jeu --author "Prénom Nom"

Le manifeste est généré avec un inventaire vide : remplir les empreintes et
l'objectif avant la prévalidation avec :
    python -m studio.seal <dossier>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
CATEGORIES = {"action", "aventure", "arcade", "cartes", "educatif", "logique",
              "reflexion", "simulation", "sport", "strategie", "party"}
RESERVED_DIRS = {"static", "templates", "migrations", "studio", "sdk", "tests", "data"}


class ScaffoldError(ValueError):
    """Squelette refusé."""


def require(condition, message):
    if not condition:
        raise ScaffoldError(message)


def normalized_name(value):
    decomposition = unicodedata.normalize("NFKD", value.casefold())
    return "".join(c for c in decomposition if c.isalnum())


def clean_text(value, label, min_length, max_length):
    require(isinstance(value, str)
            and min_length <= len(value) <= max_length
            and value == value.strip()
            and all(not unicodedata.category(c).startswith("C") for c in value),
            f"Texte invalide : {label}")
    return value


def check_inputs(slug, title, category, design_id, author):
    require(isinstance(slug, str) and len(slug) <= 64 and SLUG.fullmatch(slug) is not None,
            "Slug invalide : minuscules, chiffres et tirets uniquement")
    require(bool(normalized_name(slug)), "Slug vide après normalisation")
    clean_text(title, "title", 3, 80)
    require(bool(normalized_name(title)), "Titre vide après normalisation")
    require(category in CATEGORIES, f"Catégorie inconnue : {category}")
    require(isinstance(design_id, str) and len(design_id) <= 64
            and SLUG.fullmatch(design_id) is not None,
            "design_id invalide : minuscules, chiffres et tirets uniquement")
    clean_text(author, "author", 2, 120)


def build_manifest(slug, title, category, design_id, author):
    return {
        "schema": 1,
        "slug": slug,
        "title": title,
        "category": category,
        "design_id": design_id,
        "objective": "TODO: décrire l'objectif du jeu en une phrase (12 à 300 caractères).",
        "rules": ["TODO: décrire une règle (5 à 200 caractères)."],
        "controls": ["TODO: décrire un contrôle (5 à 200 caractères)."],
        "origin": {
            "type": "original",
            "author": author,
            "rights_note": "Création originale PlayBed, aucune ressource tierce utilisée.",
        },
        "files": {},
    }


INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <main class="pb-stage">
    <h1>{title}</h1>
    <p>Squelette généré par le SDK PlayBed. Remplacez ce contenu par votre jeu.</p>
    <div class="pb-track" aria-hidden="true"><span id="pb-marker" class="pb-marker"></span></div>
    <p class="pb-help">Flèches gauche et droite, ou toucher, pour déplacer le repère.</p>
    <button id="pb-start" type="button">Démarrer</button>
  </main>
  <script src="engine.js"></script>
  <script src="game.js"></script>
</body>
</html>
"""

GAME_TEMPLATE = """/* Squelette PlayBed généré par sdk.scaffold. À adapter librement. */
(function () {
  'use strict';
  if (typeof PB === 'undefined') { return; }
  var a11y = PB.createA11y();
  var storage = PB.createStorage();
  var input = PB.createInput({
    left: ['ArrowLeft', 'KeyA'],
    right: ['ArrowRight', 'KeyD']
  }, { pointer: ['pointer'] });
  var state = { x: 0.5, best: storage.get('best-x', null) };
  var loop = PB.createLoop({
    update: function (dt) {
      var speed = 0.6 * dt;
      if (input.isDown('left')) { state.x -= speed; }
      if (input.isDown('right')) { state.x += speed; }
      state.x = Math.max(0, Math.min(1, state.x));
    },
    render: function () {
      var marker = document.getElementById('pb-marker');
      if (marker) { marker.style.left = (state.x * 100).toFixed(2) + '%'; }
    }
  });
  input.attach(window);
  var startButton = document.getElementById('pb-start');
  if (startButton) {
    startButton.addEventListener('click', function () {
      loop.start();
      a11y.announce('Jeu démarré.');
    });
  }
})();
"""

STYLE_TEMPLATE = """/* Squelette PlayBed généré par sdk.scaffold. */
:root { color-scheme: light dark; }
body { margin: 0; font-family: system-ui, sans-serif; min-height: 100vh; display: grid; place-items: center; background: #101418; color: #f2f5f7; }
.pb-stage { text-align: center; padding: 2rem; max-width: 40rem; }
.pb-track { position: relative; height: 0.75rem; margin: 1.5rem 0; background: #26313a; border-radius: 999px; }
.pb-marker { position: absolute; top: -0.375rem; left: 50%; width: 1.5rem; height: 1.5rem; margin-left: -0.75rem; border-radius: 50%; background: #ff7a45; }
.pb-help { color: #9db0bd; font-size: 0.9rem; }
button { font: inherit; padding: 0.5rem 1.25rem; border-radius: 999px; border: 0; background: #2f81f7; color: #fff; cursor: pointer; }
"""


def engine_source(engine_path=None):
    """Read the bundled engine so the scaffold ships the same PB version."""
    if engine_path is None:
        engine_path = Path(__file__).resolve().parent / "engine.js"
    require(engine_path.is_file(), "Moteur sdk/engine.js introuvable")
    return engine_path.read_text(encoding="utf-8")


def create_scaffold(slug, title, category, design_id, target, author,
                    engine_path=None):
    check_inputs(slug, title, category, design_id, author)
    target = Path(target)
    require(target.name == slug, "Le dossier cible doit porter le slug du jeu")
    require(not any(part in RESERVED_DIRS for part in target.parts),
            "Cible interdite : répertoire réservé du dépôt")
    require(not target.is_symlink(), "Cible interdite : lien symbolique")
    require(not target.exists(), f"Cible déjà existante : {target}")
    require(target.parent.exists(), f"Dossier parent absent : {target.parent}")
    source = engine_source(engine_path)
    target.mkdir()
    files = {
        "index.html": INDEX_TEMPLATE.format(title=title),
        "game.js": GAME_TEMPLATE,
        "style.css": STYLE_TEMPLATE,
        "engine.js": source,
        "manifest.json": json.dumps(
            build_manifest(slug, title, category, design_id, author),
            ensure_ascii=False, indent=2) + "\n",
    }
    for name, content in files.items():
        (target / name).write_text(content, encoding="utf-8")
    return sorted(files)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("slug")
    parser.add_argument("title")
    parser.add_argument("category", choices=sorted(CATEGORIES))
    parser.add_argument("design_id")
    parser.add_argument("--target", required=True,
                        help="Dossier de sortie (doit porter le slug)")
    parser.add_argument("--author", default="PlayBed Studio")
    parser.add_argument("--engine", type=Path, default=None,
                        help="Chemin alternatif du moteur PB")
    args = parser.parse_args(argv)
    try:
        created = create_scaffold(args.slug, args.title, args.category,
                                  args.design_id, args.target, args.author,
                                  args.engine)
    except (OSError, ScaffoldError) as error:
        print(f"Squelette refusé : {error}", file=sys.stderr)
        return 1
    print("Squelette créé : " + ", ".join(created))
    print("Étape suivante : compléter objectif, règles et contrôles, puis "
          "remplir les empreintes avec python -m studio.seal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
