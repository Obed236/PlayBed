import os

from flask import g

from admin_linking import register_admin_linking


def register_admin_badges(app, db_connection):
    """Expose active PlayBed admin identities to public/admin templates."""

    # Register the explicit admin <-> player pseudo association first.
    register_admin_linking(app, db_connection)

    def load_admin_identities():
        cached = getattr(g, "playbed_admin_identities", None)
        if cached is not None:
            return cached

        identities = {}
        primary_username = os.environ.get("PLAYBED_ADMIN_USERNAME", "").strip()

        try:
            with db_connection() as conn:
                links = conn.execute(
                    """SELECT l.admin_key, l.player_pseudo FROM admin_player_links l
                    JOIN player_accounts a ON a.handle = l.player_pseudo"""
                ).fetchall()
                link_map = {
                    row["admin_key"]: (row["player_pseudo"] or "").strip()
                    for row in links
                    if (row["player_pseudo"] or "").strip()
                }

                rows = conn.execute(
                    "SELECT id, username, role, active FROM admin_accounts WHERE active = 1"
                ).fetchall()
        except Exception:
            # Le site doit continuer à fonctionner même si les tables admin
            # ne sont pas encore disponibles pendant un déploiement.
            link_map = {}
            rows = []

        if primary_username and link_map.get("environment", "").startswith("@"):
            player_pseudo = link_map["environment"]
            identities[player_pseudo.casefold()] = {
                "username": primary_username,
                "player_pseudo": player_pseudo,
                "role": "super_admin",
                "label": "Super-admin",
                "icon": "PB",
            }

        for row in rows:
            username = (row["username"] or "").strip()
            if not username:
                continue
            role = row["role"] or "admin"
            player_pseudo = link_map.get(f"account:{row['id']}")
            if not player_pseudo or not player_pseudo.startswith("@"):
                continue
            identities[player_pseudo.casefold()] = {
                "username": username,
                "player_pseudo": player_pseudo,
                "role": role,
                "label": "Super-admin" if role == "super_admin" else "Admin",
                "icon": "PB" if role == "super_admin" else "A",
            }

        g.playbed_admin_identities = identities
        return identities

    def admin_identity(pseudo):
        value = (str(pseudo) if pseudo is not None else "").strip()
        if not value:
            return None
        return load_admin_identities().get(value.casefold())

    @app.context_processor
    def inject_admin_identity_helpers():
        return {"admin_identity": admin_identity}
