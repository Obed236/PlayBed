"""Serve explicitly reviewed, hash-pinned first-party games; candidates are never public by default."""
import json
from hashlib import sha256
from pathlib import Path

from flask import Response, abort, url_for

from .pipeline import HASH, MAX_FILE, MAX_MANIFEST, read_limited, strict_object, validate_package

SLUG = "courrier-des-iles"
ROOT = Path(__file__).resolve().parent / "games"
FOLDER = ROOT / SLUG
MANIFEST_HASH = "94c63fcd0de1360a921201093f5166566434e42dd5c86d95523b83854a90644f"
ASSETS = {"rules.js": "text/javascript", "game.js": "text/javascript", "style.css": "text/css"}
# Explicit review pins, never derived from candidate directories or inventory.
APPROVED = {
    SLUG: MANIFEST_HASH,
    "reflets-polaires": "42bbe878802f9e1ee37ce45dc9314c41e0f451acd9e16b1a95600208699504b4",
    "forge-des-marees": "4cb79044b3ecb70920b9932c541b6e202d7aa4418b3ac6aa5d3f98373928a16d",
    "orbite-fugace": "dfbfec8495243814dcbf21ea4e4d3263731918060753c73be439215b35590afe",
    "garde-des-caps": "a2911628773e0b200cc4a36b4f6fd876283b93b7bc3e4bfa3d730b2f3fe8c7b6",
    "prismes-de-minuit": "3de8a12cf94c58dd2be10610f97223c3a932c5714dcda650c6e5778925c4f413",
    "mots-en-cascade": "02345bbd734058fdbdc847ee5aa4eec8e5e1224818df6eec3586dfa9617d58c1",
    "jardins-en-terrasses": "fb7620dad334a2baa3897c20c5a5acc0d458bd70ba81bdbb00b60c796c38e6a0",
    "brume-et-boussole": "b5d3be1f220f49788d58e771974572bef9354c93d7ad8a4c194d94fc4aa49fc6",
    "passerelle-des-lettres": "bf1d4f9cd76f463857d3141b17fd40ba971690758ea09a6c817502051aab3ff7",
}
CATEGORY = {"strategie": "Stratégie", "logique": "Logique", "arcade": "Arcade", "reflexion": "Réflexion", "lettres": "Lettres"}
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
    "jardins-en-terrasses": dict(headline="Chaque bord doit trouver son écho.", scoring="Complète la terrasse. Dix points par parcelle, quinze par bord assorti. Les résultats restent sur cet écran.", tips=["Commence par les coins : la bordure y impose deux symboles.", "Une case en pointillés accepte la parcelle dans au moins une orientation."], skills="Logique spatiale et planification."),
    "brume-et-boussole": dict(headline="Dix nuits, trois jauges, un cap.", scoring="Arrive au port après dix nuits sans laisser une jauge sortir de ses limites. Les résultats restent sur cet écran.", tips=["Regarde la jauge la plus fragile avant chaque décision.", "Un choix excellent ce soir peut coûter la traversée demain."], skills="Réflexion et gestion d’équilibres."),
    "passerelle-des-lettres": dict(headline="Un mot, une lettre, un pas.", scoring="Relie les deux mots dans la limite de pas. Les résultats restent sur cet écran.", tips=["Cherche les mots qui partagent déjà presque toutes leurs lettres.", "L’indice surligne un mot qui garde un chemin vers l’arrivée."], skills="Vocabulaire et déduction."),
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
for slug, manifest in MANIFESTS.items():
    edit = EDITORIAL[slug]
    ORIGINALS[slug] = dict(name=manifest["title"], tag=CATEGORY[manifest["category"]], description=manifest["objective"])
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
        motion = url_for("static", filename="js/game-motion.js")
        html = html.replace("</head>", f'<script defer src="{motion}"></script></head>')
        html = html.replace("<header>", '<header><a href="/jeux" class="brand">Retour aux jeux</a>')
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
