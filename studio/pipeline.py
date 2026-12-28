"""Offline preflight for proposed PlayBed games.

A valid package is a candidate, not an approved or published game.
No files are executed, extracted, downloaded or copied to the public static tree.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
FILE = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}\.(?:html|css|js|json|txt|png|jpg|webp)\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
CATEGORIES = {"action", "aventure", "arcade", "cartes", "educatif", "lettres", "logique",
              "reflexion", "simulation", "sport", "strategie", "party"}
MAX_MANIFEST = 32_768
MAX_FILE = 2 * 1024 * 1024
MAX_BUNDLE = 8 * 1024 * 1024
MAX_FILES = 32
MAX_PACKAGES = 50_000
BASELINE_ARCHIVE = {
    "melange": "Mot Mélangé", "vof": "Vrai ou Faux", "pom": "Plus ou Moins",
    "calcul": "Calcul Mental", "suite": "Suite Logique", "pair": "Pair ou Impair",
}
LINK = re.compile(r"^\d+\. \[([^\]]+)\]\(https://playbed\.fr/(?:jeux/([a-z0-9-]+)|salles\?jeu=party&party_game=([a-z0-9-]+))\)", re.M)


class PackageError(ValueError):
    """Invalid or ambiguous candidate."""


def require(condition, message):
    if not condition:
        raise PackageError(message)


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Clé JSON dupliquée : {key}")
        result[key] = value
    return result


def normalized_name(value):
    decomposition = unicodedata.normalize("NFKD", value.casefold())
    return "".join(c for c in decomposition if c.isalnum())


def clean_text(value, label, min_length=1, max_length=500):
    require(isinstance(value, str) and min_length <= len(value) <= max_length
            and value == value.strip()
            and all(not unicodedata.category(c).startswith("C") for c in value),
            f"Texte invalide : {label}")
    return value


def exact_keys(obj, keys, label):
    require(isinstance(obj, dict) and set(obj) == set(keys),
            f"Champs inattendus ou manquants : {label}")


def https_url(value, label):
    clean_text(value, label, 8, 500)
    try:
        parts = urlsplit(value)
        valid = parts.scheme == "https" and parts.hostname and not parts.username and not parts.password
    except ValueError:
        valid = False
    require(valid, f"URL HTTPS requise : {label}")


def read_limited(path, limit):
    require(not path.is_symlink() and path.is_file(), f"Fichier absent ou lien : {path.name}")
    require(path.stat().st_size <= limit, f"Fichier trop volumineux : {path.name}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, f"Fichier trop volumineux : {path.name}")
    return data


def package_files(folder):
    require(not folder.is_symlink() and folder.is_dir(), "Dossier de jeu invalide")
    names = sorted(p.name for p in folder.iterdir())
    require(len(names) <= MAX_FILES + 1, "Trop de fichiers")
    files = {}
    total = 0
    for name in names:
        if name == "manifest.json":
            continue
        require(FILE.fullmatch(name) is not None, f"Nom ou format interdit : {name}")
        data = read_limited(folder / name, MAX_FILE)
        total += len(data)
        require(total <= MAX_BUNDLE, "Taille maximale du jeu dépassée")
        files[name] = sha256(data).hexdigest()
    require("index.html" in files and len(files) >= 2, "index.html et au moins un autre fichier requis")
    return files, total


def validate_package(folder):
    folder = Path(folder)
    require(not folder.is_symlink() and folder.is_dir(), "Dossier de jeu invalide")
    try:
        manifest = json.loads(read_limited(folder / "manifest.json", MAX_MANIFEST).decode("utf-8"),
                              object_pairs_hook=strict_object)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise PackageError("Manifeste JSON invalide") from error
    exact_keys(manifest, {"schema", "slug", "title", "category", "design_id", "objective",
                          "rules", "controls", "origin", "files"}, "manifest")
    require(type(manifest["schema"]) is int and manifest["schema"] == 1, "Version de schéma inconnue")
    for key in ("slug", "design_id"):
        value = manifest[key]
        require(isinstance(value, str) and len(value) <= 64 and SLUG.fullmatch(value),
                f"Identifiant invalide : {key}")
    require(manifest["slug"] == folder.name, "Le slug doit correspondre au dossier")
    clean_text(manifest["title"], "title", 3, 80)
    require(bool(normalized_name(manifest["title"])), "Titre vide après normalisation")
    require(isinstance(manifest["category"], str) and manifest["category"] in CATEGORIES,
            "Catégorie inconnue")
    clean_text(manifest["objective"], "objective", 12, 300)
    for field in ("rules", "controls"):
        values = manifest[field]
        require(isinstance(values, list) and 1 <= len(values) <= 12, f"Liste requise : {field}")
        for value in values:
            clean_text(value, field, 5, 200)
    origin = manifest["origin"]
    require(isinstance(origin, dict), "Origine requise")
    if origin.get("type") == "original":
        exact_keys(origin, {"type", "author", "rights_note"}, "origin")
        clean_text(origin["rights_note"], "rights_note", 12, 500)
    elif origin.get("type") == "licensed":
        exact_keys(origin, {"type", "author", "license", "source_url", "license_url", "attribution"}, "origin")
        clean_text(origin["license"], "license", 2, 80)
        clean_text(origin["attribution"], "attribution", 5, 500)
        https_url(origin["source_url"], "source_url")
        https_url(origin["license_url"], "license_url")
    else:
        raise PackageError("Origine originale ou sous licence requise")
    clean_text(origin["author"], "author", 2, 120)
    declared_files = manifest["files"]
    require(isinstance(declared_files, dict)
            and all(FILE.fullmatch(name) and isinstance(digest, str) and HASH.fullmatch(digest)
                    for name, digest in declared_files.items()), "Inventaire des fichiers invalide")
    actual_files, total = package_files(folder)
    require(declared_files == actual_files, "Inventaire ou empreinte SHA-256 incorrecte")
    return {
        "slug": manifest["slug"], "title": manifest["title"], "category": manifest["category"],
        "design_id": manifest["design_id"], "origin": origin["type"], "bytes": total,
        "package_sha256": sha256("\n".join(sorted(actual_files.values())).encode()).hexdigest(),
        "status": "preflight-only", "publication_allowed": False,
    }


def baseline_catalog(path):
    content = Path(path).read_text(encoding="utf-8")
    entries = {}
    names = set()
    for title, solo_slug, party_slug in LINK.findall(content):
        slug = solo_slug or "party-" + party_slug
        name = normalized_name(title)
        require(slug not in entries and name not in names, "Doublon dans le catalogue de référence")
        entries[slug] = title
        names.add(name)
    require(bool(entries), "Catalogue de référence vide")
    return entries


def _scan_collection(games_dir, seen):
    games_dir = Path(games_dir)
    require(not games_dir.is_symlink() and games_dir.is_dir(), "Répertoire de quarantaine invalide")
    candidates = []
    for count, folder in enumerate(sorted(games_dir.iterdir(), key=lambda p: p.name), 1):
        require(count <= MAX_PACKAGES, "Trop de candidats")
        candidate = validate_package(folder)
        for key, values in seen.items():
            value = normalized_name(candidate[key]) if key == "title" else candidate[key]
            require(value not in values, f"Doublon {key} : {candidate['slug']}")
            values.add(value)
        candidates.append(candidate)
    return candidates


def inventory(games_dir, baseline, *, existing_games_dir=None, require_candidate=False):
    """Validate the selection; optionally compare against another full collection.

    Reference packages are validated, never executed, and seed duplicate checks.
    Only selected candidates are returned; neither collection is modified.
    """
    games_dir = Path(games_dir)
    require(not games_dir.is_symlink() and games_dir.is_dir(), "Répertoire de quarantaine invalide")
    entries = baseline_catalog(baseline)
    seen = {
        "slug": set(entries) | set(BASELINE_ARCHIVE),
        "title": {normalized_name(name) for name in (*entries.values(), *BASELINE_ARCHIVE.values())},
        "design_id": set(),
        "package_sha256": set(),
    }
    if existing_games_dir is not None:
        existing = _scan_collection(existing_games_dir, seen)
        require(bool(existing), "Collection Studio de référence vide")
    candidates = _scan_collection(games_dir, seen)
    if require_candidate:
        require(bool(candidates), "Aucun candidat trouvé dans la sélection")
    report = {
        "baseline_documented": len(entries),
        "candidate_count": len(candidates),
        "new_published": 0,
        "candidates": candidates,
    }
    if existing_games_dir is not None:
        report["compared_existing_count"] = len(existing)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=Path, default=ROOT / "studio" / "games")
    parser.add_argument("--baseline", type=Path, default=ROOT / "docs" / "catalogue-100.md")
    parser.add_argument("--compare-existing", action="store_true",
                        help="Comparer de nouveaux candidats aux paquets de studio/games (lecture seule)")
    parser.add_argument("--require-candidate", action="store_true",
                        help="Refuser une sélection vide")
    args = parser.parse_args(argv)
    try:
        report = inventory(args.games, args.baseline,
                           existing_games_dir=ROOT / "studio" / "games" if args.compare_existing else None,
                           require_candidate=args.require_candidate)
    except (OSError, PackageError, RecursionError) as error:
        print(f"Preflight refusé : {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
