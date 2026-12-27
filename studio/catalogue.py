"""Read-only catalogue projection for the private Studio console."""
from flask import render_template, request

from catalog_routes import ARCHIVED_DRILLS, fold, party_library
from database import db_connection
from identity_policy import guest_game_allowed
from party import GUEST_GAMES
from .originals import APPROVED, MANIFESTS

COLLECTIONS = (("all", "Toutes"), ("original", "Originals Studio"),
               ("autonomous", "Autonomes hors Studio"), ("party", "PlayBed Party"),
               ("archive", "Mini-défis archivés"))
MODES = (("all", "Tous"), ("solo", "Solo"), ("local", "Même écran"),
         ("online", "En ligne"), ("groupe", "Groupe"))
ACCESS = (("all", "Tous"), ("direct", "Invité après choix du pseudo"),
          ("invitation", "Invité sur invitation de l’hôte"), ("account", "Compte requis"))
STATES = (("all", "Tous"), ("enabled", "Activé"), ("disabled", "Désactivé"),
          ("unmanaged", "Pas de réglage individuel"))


def catalogue_rows(games):
    """Use only catalogue metadata, policy and the relevant administrative toggles."""
    with db_connection() as conn:
        settings = conn.execute("SELECT key,value FROM admin_settings WHERE substr(key,1,13)=?",
                                ("game_enabled:",)).fetchall()
    overrides = {row["key"].removeprefix("game_enabled:"): row["value"] for row in settings}
    party_entries = party_library()
    rows = []
    for slug, meta in games.items():
        archived = slug in ARCHIVED_DRILLS
        original = (slug in APPROVED and slug in MANIFESTS
                    and meta.get("arcade_endpoint") == "original_game")
        collection = "archive" if archived else "original" if original else "autonomous"
        rows.append(dict(slug=slug, title=meta["name"], category=meta["tag"],
                         modes=tuple(meta.get("modes", ())), collection=collection,
                         access="direct" if guest_game_allowed("start_game", slug) else "account",
                         state="disabled" if overrides.get(slug) == "0" else "enabled",
                         mode_label=meta.get("mode_label", "")))
    for slug, meta in party_entries.items():
        rows.append(dict(slug=slug, title=meta["name"], category=meta["tag"], modes=tuple(meta["modes"]),
                         collection="party", access="invitation" if slug.removeprefix("party-") in GUEST_GAMES else "account",
                         state="unmanaged", mode_label=meta["mode_label"]))
    return sorted(rows, key=lambda row: (row["collection"] == "archive", fold(row["title"]), row["slug"]))


def render_catalogue(games):
    rows = catalogue_rows(games)
    public = [row for row in rows if row["collection"] != "archive"]
    archived = [row for row in rows if row["collection"] == "archive"]
    categories = sorted({row["category"] for row in rows}, key=fold)
    options = dict(collection=COLLECTIONS, mode=MODES, access=ACCESS, state=STATES,
                   category=(("all", "Toutes"), *((c, c) for c in categories)))
    selected = {}
    for key, choices in options.items():
        value = request.args.get(key, "all")
        selected[key] = value if value in dict(choices) else "all"
    query = request.args.get("q", "").strip()[:80]
    filtered = [row for row in rows if
                (not query or fold(query) in fold(f'{row["title"]} {row["category"]} {row["slug"]} {row["slug"].replace("-", " ")}'))
                and (selected["mode"] == "all" or selected["mode"] in row["modes"])
                and all(selected[key] == "all" or row[key] == selected[key]
                        for key in ("collection", "category", "access", "state"))]
    summary = dict(public=len(public), archive=len(archived),
                   originals=sum(r["collection"] == "original" for r in public),
                   party=sum(r["collection"] == "party" for r in public),
                   direct=sum(r["access"] == "direct" for r in public),
                   invitation=sum(r["access"] == "invitation" for r in public),
                   account=sum(r["access"] == "account" for r in public),
                   disabled=sum(r["state"] == "disabled" for r in public),
                   archive_direct=sum(r["access"] == "direct" for r in archived))
    sections = (("public", "Catalogue public", [r for r in filtered if r["collection"] != "archive"]),
                ("archive", "Mini-défis archivés", [r for r in filtered if r["collection"] == "archive"]))
    return render_template("admin/studio_catalogue.html", sections=sections, summary=summary,
                           options=options, selected=selected, query=query, matches=len(filtered),
                           labels={key: dict(choices) for key, choices in options.items()})
