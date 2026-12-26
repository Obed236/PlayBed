"""Only reviewed, hash-pinned first-party games may run on PlayBed's origin."""
import json
from hashlib import sha256
from pathlib import Path

from flask import Response, abort, url_for

from .pipeline import validate_package

SLUG = "courrier-des-iles"
FOLDER = Path(__file__).resolve().parent / "games" / SLUG
MANIFEST_HASH = "693fe3b6fad56ec02e06265ac2129a9ef8d7a7c3c5a3dfd8ed00070d8f1f72e1"
ASSETS = {"rules.js": "text/javascript", "game.js": "text/javascript", "style.css": "text/css"}


def reviewed_files():
    raw = (FOLDER / "manifest.json").read_bytes()
    if sha256(raw).hexdigest() != MANIFEST_HASH:
        raise ValueError("Manifeste Originals non validé")
    validate_package(FOLDER)
    manifest = json.loads(raw)
    files = {}
    for filename in [*ASSETS, "index.html"]:
        data = (FOLDER / filename).read_bytes()
        if sha256(data).hexdigest() != manifest["files"][filename]:
            raise ValueError("Fichier Originals non validé")
        files[filename] = data
    return manifest, files


MANIFEST, FILES = reviewed_files()
ORIGINALS = {SLUG: dict(name=MANIFEST["title"], tag="Stratégie", description=MANIFEST["objective"])}
ORIGINAL_CONTENT = {SLUG: dict(
    headline="Trois colis, deux places à bord.", objective=MANIFEST["objective"],
    rules=MANIFEST["rules"] + ["Une livraison le jour limite reste valable."],
    scoring="Termine les trois missions. Les résultats restent sur cet écran.",
    tips=["Vérifie les échéances avant chaque départ.", "Libère une place avant de prendre un troisième colis."],
    skills="Planification et gestion du temps.",
)}


def register_originals(app):
    @app.get("/arcade/originals/<game>/")
    def original_game(game):
        if game != SLUG:
            abort(404)
        html = FILES["index.html"].decode("utf-8")
        motion = url_for("static", filename="js/game-motion.js")
        html = html.replace("</head>", f'<script defer src="{motion}"></script></head>')
        html = html.replace("<header>", '<header><a href="/jeux" class="brand">Retour aux jeux</a>')
        return Response(html, headers={"Cache-Control": "private, no-store"}, mimetype="text/html")

    def asset(filename):
        return Response(FILES[filename], mimetype=ASSETS[filename],
                        headers={"Cache-Control": "private, no-cache"})

    for filename in ASSETS:
        app.add_url_rule(f"/arcade/originals/{SLUG}/{filename}",
                         endpoint="original_" + filename.replace(".", "_"),
                         view_func=asset, defaults={"filename": filename})
