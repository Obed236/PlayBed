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
from html import escape
import json
import os
import stat
from pathlib import Path
import re
import sys
import unicodedata

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
CATEGORIES = {"action", "aventure", "arcade", "cartes", "educatif", "logique",
              "reflexion", "simulation", "sport", "strategie", "party"}
RESERVED_DIRS = {"static", "templates", "migrations", "studio", "sdk", "tests", "data", ".git", ".github", ".codex", ".agents", ".aws", "mobile", "www", "public", "dist", "node_modules", ".venv", "__pycache__"}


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
    require(isinstance(category, str) and category in CATEGORIES, f"Catégorie inconnue : {category}")
    require(isinstance(design_id, str) and len(design_id) <= 64
            and SLUG.fullmatch(design_id) is not None,
            "design_id invalide : minuscules, chiffres et tirets uniquement")
    if author is not None:
        clean_text(author, "author", 2, 120)


def build_manifest(slug, title, category, design_id, author):
    return {
        "schema": 1,
        "slug": slug,
        "title": title,
        "category": category,
        "design_id": design_id,
        "objective": "",
        "rules": [],
        "controls": [],
        "origin": {
            "type": "original",
            "author": "" if author is None else author,
            "rights_note": "",
        },
        "files": {},
    }


INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
  <title>{title}</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <main class="pb-stage">
    <h1>{title}</h1>
    <p>Exemple technique non publié. Remplace ce contenu par les règles de ton jeu.</p>
    <div id="pb-track" class="pb-track" tabindex="0" role="group" aria-label="Piste de démonstration" aria-describedby="pb-help"><span id="pb-marker" class="pb-marker" aria-hidden="true"></span></div>
    <p class="pb-help" id="pb-help">Flèches gauche et droite sur la piste, boutons ou toucher la piste pour déplacer le repère.</p>
    <output id="pb-position" aria-live="off" aria-label="Position du repère">50 %</output>
    <div class="pb-actions"><button id="pb-left" type="button">Gauche</button><button id="pb-start" type="button" aria-pressed="false">Démarrer</button><button id="pb-right" type="button">Droite</button></div>
  </main>
  <script src="engine.js"></script>
  <script src="game.js"></script>
</body>
</html>
"""

GAME_TEMPLATE = """/* Squelette PlayBed : exemple local, pas un jeu publié. */
(function () {
  'use strict';
  if (typeof PB === 'undefined') { return; }
  var a11y = PB.createA11y();
  var input = PB.createInput({left: ['ArrowLeft', 'KeyA'], right: ['ArrowRight', 'KeyD']}, {pointer: ['pointer']});
  var track = document.getElementById('pb-track');
  var marker = document.getElementById('pb-marker');
  var position = document.getElementById('pb-position');
  var startButton = document.getElementById('pb-start');
  var state = {x: 0.5};
  function move(delta) { state.x = Math.max(0, Math.min(1, state.x + delta)); }
  function render() {
    marker.style.left = (state.x * 100).toFixed(2) + '%';
    // Avoid announcing continuous motion on each frame.
    position.textContent = Math.round(state.x * 100) + ' %';
  }
  function announcePosition() { a11y.announce('Position : ' + position.textContent); }
  var loop = PB.createLoop({
    update: function (dt) {
      var reduced = a11y.prefersReducedMotion();
      var speed = reduced ? 0.1 : 0.6 * dt;
      if (reduced ? input.wasPressed('left') : input.isDown('left')) { move(-speed); }
      if (reduced ? input.wasPressed('right') : input.isDown('right')) { move(speed); }
      input.endFrame();
    }, render: render
  });
  input.attach(track);
  function start() {
    if (!loop.isRunning()) { loop.start(); startButton.textContent = 'Pause'; startButton.setAttribute('aria-pressed','true'); a11y.announce('Démonstration démarrée.'); }
  }
  function pause() { loop.stop(); input.releaseAll(); startButton.textContent = 'Démarrer'; startButton.setAttribute('aria-pressed','false'); }
  startButton.addEventListener('click', function () { if (loop.isRunning()) { pause(); a11y.announce('Démonstration en pause.'); } else { start(); track.focus(); } });
  track.addEventListener('keydown', function(e) { if (['ArrowLeft','ArrowRight','KeyA','KeyD'].indexOf(e.code) !== -1 && !e.ctrlKey && !e.metaKey && !e.altKey) { start(); } });
  track.addEventListener('keyup', function(e) { if (['ArrowLeft','ArrowRight','KeyA','KeyD'].indexOf(e.code) !== -1) { announcePosition(); } });
  track.addEventListener('pointerdown', function(e) {
    if (!input.isDown('pointer')) { return; }
    var rect = track.getBoundingClientRect();
    state.x = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width)); render(); announcePosition();
  });
  document.getElementById('pb-left').addEventListener('click', function () { move(-0.1); render(); announcePosition(); });
  document.getElementById('pb-right').addEventListener('click', function () { move(0.1); render(); announcePosition(); });
  document.addEventListener('visibilitychange', function () { if (document.hidden) { pause(); } });
  window.addEventListener('pagehide', pause);
  render();
})();
"""

STYLE_TEMPLATE = """/* Squelette PlayBed, ressources locales uniquement. */
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; min-height: 100vh; display: grid; place-items: center; background: #101013; color: #f5f4ed; }
.pb-stage { text-align: center; padding: 1.25rem; width: min(100%, 40rem); overflow-wrap: anywhere; }
.pb-track { position: relative; height: 44px; margin: 1rem 12px; background: #29292f; border: 2px solid #6b6b72; border-radius: 999px; touch-action: none; cursor: pointer; }
.pb-marker { position: absolute; top: 50%; left: 50%; width: 1.5rem; height: 1.5rem; transform: translate(-50%, -50%); border-radius: 50%; background: #ffcf39; pointer-events: none; }
.pb-help { color: #c4c4ca; font-size: 0.9rem; }
.pb-actions { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 16px; }
button { font: inherit; padding: 0.5rem 1rem; min-height: 44px; border-radius: 10px; border: 1px solid #ffcf39; background: #ffcf39; color: #171717; cursor: pointer; font-weight: 700; }
button:focus-visible, .pb-track:focus-visible { outline: 3px solid #fff; outline-offset: 3px; }
.pb-visually-hidden { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); clip-path: inset(50%); white-space: nowrap; border: 0; }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }
"""

def checked_path(path):
    """Reject traversal and symlinks in every existing component."""
    path = Path(path)
    require(".." not in path.parts, "Traversée de répertoire interdite")
    path = path.absolute()
    for component in (*reversed(path.parents), path):
        require(not component.is_symlink(), "Lien symbolique interdit : composant de cible")
    return path


def engine_source(engine_path=None):
    """Only the exact reviewed SDK engine may be bundled."""
    bundled = Path(__file__).resolve().parent / "engine.js"
    require(bundled.is_file() and not bundled.is_symlink(), "Moteur sdk/engine.js introuvable")
    original = bundled.read_bytes()
    if engine_path is not None:
        candidate = checked_path(engine_path)
        require(candidate.is_file() and candidate.stat().st_size == len(original), "Copie du moteur non conforme")
        require(candidate.read_bytes() == original, "Copie du moteur non conforme")
    return original.decode("utf-8")


def write_exclusive(target, files):
    # Walk the parent using directory descriptors and O_NOFOLLOW, not a
    # check-then-write through a path that could have become a symlink.
    require(hasattr(os, "O_NOFOLLOW") and os.open in os.supports_dir_fd and os.mkdir in os.supports_dir_fd,
            "Génération locale requise sur un système POSIX compatible")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(target.anchor, flags)
    created = []
    child = None
    try:
        for part in target.parent.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd, child = child, None
        try:
            os.mkdir(target.name, mode=0o755, dir_fd=fd)
        except FileExistsError as error:
            raise ScaffoldError("Cible déjà existante") from error
        child = os.open(target.name, flags, dir_fd=fd)
        try:
            for name, content in files.items():
                file_fd = os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                                  0o644, dir_fd=child)
                created.append(name)
                with os.fdopen(file_fd, "w", encoding="utf-8") as stream:
                    stream.write(content)
        except BaseException:
            for name in created:
                os.unlink(name, dir_fd=child)
            # Never remove an existing or substituted directory.
            live = os.stat(target.name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(live.st_mode) and (live.st_dev, live.st_ino) == (os.fstat(child).st_dev, os.fstat(child).st_ino):
                os.rmdir(target.name, dir_fd=fd)
            raise
    finally:
        if child is not None:
            os.close(child)
        os.close(fd)


def create_scaffold(slug, title, category, design_id, target, author,
                    engine_path=None):
    check_inputs(slug, title, category, design_id, author)
    target = checked_path(target)
    require(target.name == slug, "Le dossier cible doit porter le slug du jeu")
    repository = Path(__file__).resolve().parents[1]
    if target.is_relative_to(repository):
        require(target.is_relative_to(repository / "builds"), "Dans le dépôt, utiliser uniquement builds/ pour les squelettes")
    require(not any(part.casefold() in RESERVED_DIRS for part in target.parts),
            "Cible interdite : répertoire réservé du dépôt")
    require(not target.exists(), f"Cible déjà existante : {target}")
    require(target.parent.is_dir(), f"Dossier parent absent : {target.parent}")
    source = engine_source(engine_path)
    files = {
        "index.html": INDEX_TEMPLATE.format(title=escape(title)),
        "game.js": GAME_TEMPLATE,
        "style.css": STYLE_TEMPLATE,
        "engine.js": source,
        "manifest.json": json.dumps(build_manifest(slug, title, category, design_id, author), ensure_ascii=False, indent=2) + "\n",
    }
    write_exclusive(target, files)
    return sorted(files)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("slug")
    parser.add_argument("title")
    parser.add_argument("category", choices=sorted(CATEGORIES))
    parser.add_argument("design_id")
    parser.add_argument("--target", required=True,
                        help="Dossier de sortie (doit porter le slug)")
    parser.add_argument("--author", default=None,
                        help="Auteur réel (si omis, à renseigner dans le manifeste)")
    parser.add_argument("--engine", type=Path, default=None,
                        help="Copie strictement identique du moteur PB embarqué")
    args = parser.parse_args(argv)
    try:
        created = create_scaffold(args.slug, args.title, args.category,
                                  args.design_id, args.target, args.author,
                                  args.engine)
    except (OSError, ScaffoldError) as error:
        print(f"Squelette refusé : {error}", file=sys.stderr)
        return 1
    print("Squelette créé : " + ", ".join(created))
    print("Étape suivante : compléter objectif, règles, contrôles, auteur et note de droits, puis "
          "remplir les empreintes avec python -m studio.seal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
