"""Read-only Studio catalogue and release snapshot; never execute candidate content."""
from hashlib import sha256
from pathlib import Path
import json
from flask import abort, redirect, render_template, request, session, url_for

from catalog_routes import ARCHIVED_DRILLS, fold, party_library
from sdk import VERSION as SDK_VERSION
from .originals import APPROVED, MANIFESTS, CATEGORY
from .pipeline import CATEGORIES, HASH, SLUG, MAX_BUNDLE, clean_text, read_limited, strict_object

INVENTORY_FILE = Path(__file__).with_name("inventory.json")
MAX_INVENTORY_BYTES = 4 * 1024 * 1024
MAX_INVENTORY_RECORDS = 4096
CATEGORY_LABELS = {**CATEGORY, "action":"Action", "aventure":"Aventure", "cartes":"Cartes",
                   "educatif":"Éducatif", "simulation":"Simulation", "party":"Party"}
MODES = (("all", "Tous"), ("solo", "Solo"), ("local", "Même écran"))
STATUSES = (("all", "Tous"), ("registered", "Registre et inventaire"),
            ("quarantine", "Quarantaine"), ("registry-only", "Registre seul"))
SDK = {"version": SDK_VERSION, "scope": "Outils locaux et moteur de démonstration"}
DOCS = (
    {"label":"Créer un prototype", "description":"Générer un squelette local dans builds, puis écrire une véritable mécanique originale et ses règles.", "command":'python -m sdk.scaffold mon-jeu "Mon Jeu" logique mecanique-unique --target builds/mon-jeu --author "Auteur"'},
    {"label":"Sceller les fichiers", "description":"Calculer les empreintes des fichiers du jeu local après chaque modification.", "command":"python -m studio.seal builds/mon-jeu"},
    {"label":"Prévalider le paquet", "description":"Vérifier la structure, les empreintes, les doublons déclarés et les informations de provenance. Le rapport n’autorise pas une publication.", "command":"python -m studio.pipeline --games builds"},
    {"label":"Contrôler le profil SDK", "description":"Examiner le manifeste, les documents et les dimensions raster déclarées sans exécuter le code ni décoder les images du candidat.", "command":"python -m sdk.verify_candidate builds/mon-jeu"},
    {"label":"Vérifier la collection", "description":"Rassembler les contrôles d’auteur des paquets scellés dans la quarantaine locale. Le JSON produit sur stdout ne modifie pas l’inventaire et ne prouve ni la qualité du jeu ni sa publication.", "command":"python -m sdk.verify_collection"},
    {"label":"Tester et revoir", "description":"Oracle de règles indépendant, clavier, tactile, petits écrans et navigateur isolé, uniquement après revue de confiance. La CI doit confirmer le commit exact.", "command":'python -m unittest discover -s tests -p "test_sdk_*" -v'},
    {"label":"Intégrer au catalogue", "description":"Revue humaine, registre épinglé, autorisation et validations de publication séparées ; aucune action de publication depuis cette page.", "command":None},
)


def require(condition):
    if not condition:
        raise ValueError("Inventaire hors profil")


def read_inventory():
    """Only a bounded packaged metadata file. Never open candidate paths."""
    try:
        raw = json.loads(read_limited(INVENTORY_FILE, MAX_INVENTORY_BYTES).decode("utf-8"), object_pairs_hook=strict_object)
        require(isinstance(raw, dict) and set(raw) == {"baseline_documented", "candidate_count", "new_published", "candidates"})
        rows = raw["candidates"]
        require(isinstance(rows, list) and len(rows) <= MAX_INVENTORY_RECORDS)
        require(type(raw["candidate_count"]) is int and raw["candidate_count"] == len(rows))
        require(type(raw["new_published"]) is int and raw["new_published"] == 0)
        require(type(raw["baseline_documented"]) is int and 0 <= raw["baseline_documented"] <= MAX_INVENTORY_RECORDS)
        result = {}
        for entry in rows:
            require(isinstance(entry, dict) and set(entry) == {"slug", "title", "category", "design_id", "origin", "bytes", "package_sha256", "status", "publication_allowed"})
            slug = entry["slug"]
            require(isinstance(slug, str) and len(slug) <= 64 and SLUG.fullmatch(slug) and slug not in result)
            title = clean_text(entry["title"], "title", 3, 80)
            require(isinstance(entry["category"], str) and entry["category"] in CATEGORIES)
            require(isinstance(entry["design_id"], str) and len(entry["design_id"]) <= 64 and SLUG.fullmatch(entry["design_id"]))
            require(entry["origin"] in ("original", "licensed"))
            require(type(entry["bytes"]) is int and 0 < entry["bytes"] <= MAX_BUNDLE)
            require(isinstance(entry["package_sha256"], str) and HASH.fullmatch(entry["package_sha256"]))
            require(entry["status"] == "preflight-only" and entry["publication_allowed"] is False)
            # Expose only selected metadata, not arbitrary fields or source code.
            result[slug] = dict(title=title, category=CATEGORY_LABELS.get(entry["category"], entry["category"]),
                                bytes=entry["bytes"], package_sha256=entry["package_sha256"])
        return result, raw["baseline_documented"]
    except (OSError, ValueError, UnicodeError, RecursionError, TypeError, KeyError):
        return None, None


def public_originals(games):
    result = []
    # The approved registry is the sole source of public Studio games. The
    # inventory (including quarantine) is never loaded for this route.
    for slug in APPROVED:
        manifest, game = MANIFESTS.get(slug), games.get(slug)
        if not manifest or not game or game.get("arcade_endpoint") != "original_game":
            continue
        result.append(dict(slug=slug, title=manifest["title"], category=CATEGORY_LABELS.get(manifest["category"], manifest["category"]),
                           modes=list(game.get("modes", [])), mode_label=game.get("mode_label", "Solo"),
                           description=manifest["objective"], play_url=url_for("start_game", game=slug),
                           detail_url=url_for("platform_game_detail", game=slug)))
    return sorted(result, key=lambda row: fold(row["title"]))


def public_total(games):
    return len((set(games) - set(ARCHIVED_DRILLS)) | set(party_library()))


def filter_categories(rows):
    return sorted({row["category"] for row in rows}, key=fold)


def query_filter():
    return request.args.get("q", "").strip()[:80]


def category_filter(categories):
    value = request.args.get("category", "all")[:80]
    return value if value in categories else "all"


def matches_query(row, query):
    return not query or fold(query) in fold(f'{row["slug"].replace("-", " ")} {row["slug"]} {row["title"]} {row["category"]}')


def register_studio_portal(app, games, current_pseudo):
    @app.get("/studio")
    def studio_public():
        rows = public_originals(games)
        categories = filter_categories(rows)
        query, selected_category = query_filter(), category_filter(categories)
        selected_mode = request.args.get("mode", "all")
        if selected_mode not in dict(MODES):
            selected_mode = "all"
        filtered = [row for row in rows if matches_query(row, query)
                    and (selected_category == "all" or selected_category == row["category"])
                    and (selected_mode == "all" or selected_mode in row["modes"])]
        summary = dict(published=len(rows), solo=sum("solo" in r["modes"] for r in rows),
                       local=sum("local" in r["modes"] for r in rows), categories=len(categories), total_public=public_total(games))
        return render_template("studio_public.html", originals=filtered, summary=summary, sdk=SDK,
                               docs=[dict(label=d["label"], description=d["description"], command=None) for d in DOCS],
                               query=query, selected_category=selected_category, selected_mode=selected_mode,
                               categories=categories, modes=MODES, matches=len(filtered),
                               filtered=bool(query or selected_category != "all" or selected_mode != "all"),
                               pseudo=current_pseudo())

    @app.get("/admin/studio")
    def admin_studio():
        # admin_accounts.enforce_admin_permissions already refreshes the
        # administrator and restricts unclassified paths to super-admin.
        # Keep an explicit fail-closed check before any inventory read.
        if not session.get("playbed_admin"):
            return redirect(url_for("admin_login", next=request.path))
        if session.get("admin_role") != "super_admin":
            abort(403)
        published = {row["slug"]: row for row in public_originals(games)}
        snapshot, baseline = read_inventory()
        inventory_ok = snapshot is not None
        snapshot = snapshot or {}
        rows = []
        disagreements = 0
        for slug in set(published) | set(snapshot):
            approved, preflight = published.get(slug), snapshot.get(slug)
            if approved and preflight:
                release, label = "registered", "Registre et inventaire"
            elif approved:
                release, label = "registry-only", "Registre seul" if inventory_ok else "Registre (inventaire indisponible)"
            else:
                release, label = "quarantine", "Quarantaine, non publié"
            preflight_status = "Rapport de prévalidation présent" if preflight else "Rapport non disponible"
            if approved and preflight:
                expected = sha256("\n".join(sorted(MANIFESTS[slug]["files"].values())).encode()).hexdigest()
                if preflight["package_sha256"] == expected and preflight["title"] == approved["title"] and preflight["category"] == approved["category"]:
                    preflight_status = "Empreinte concordante avec le manifeste épinglé"
                else:
                    preflight_status = "Rapport divergent du manifeste épinglé"
                    disagreements += 1
            meta = approved or preflight
            rows.append(dict(slug=slug, title=meta["title"], category=meta["category"], release=release,
                             release_label=label, pin_status="Manifeste épinglé au démarrage" if approved else "Non épinglé",
                             preflight_status=preflight_status,
                             bytes=preflight["bytes"] if preflight else None,
                             package_sha256=preflight["package_sha256"] if preflight else None,
                             manifest_sha256=APPROVED[slug] if approved else None,
                             detail_url=approved["detail_url"] if approved else None))
        rows.sort(key=lambda row: fold(row["title"]))
        categories = filter_categories(rows)
        query, selected_category = query_filter(), category_filter(categories)
        selected_status = request.args.get("status", "all")
        if selected_status not in dict(STATUSES):
            selected_status = "all"
        filtered = [row for row in rows if matches_query(row, query)
                    and (selected_category == "all" or selected_category == row["category"])
                    and (selected_status == "all" or selected_status == row["release"])]
        registered = set(published)
        summary = dict(published=len(registered), total_public=public_total(games),
                       inventory_count=len(snapshot) if inventory_ok else None,
                       quarantine=len(set(snapshot)-registered) if inventory_ok else None,
                       registered_in_inventory=len(set(snapshot)&registered) if inventory_ok else None,
                       registered_missing=len(registered-set(snapshot)) if inventory_ok else None,
                       baseline_documented=baseline, inventory_disagreements=disagreements if inventory_ok else None)
        return render_template("admin/studio.html", inventory=filtered, inventory_ok=inventory_ok, summary=summary,
                               query=query, selected_category=selected_category, selected_status=selected_status,
                               categories=categories, statuses=STATUSES, matches=len(filtered), sdk=SDK, docs=DOCS)
