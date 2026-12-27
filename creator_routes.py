"""Private creator profile in the existing super-admin Studio console."""
from flask import Response, render_template
from studio.portal import require_studio_admin

def register_creator_routes(app, current_pseudo):
    @app.get("/studio")
    @app.get("/studio/createur")
    @app.get("/createur")
    def studio_retired():
        # Do not advertise the private destination or disclose old content.
        return Response("Page introuvable.", status=404, mimetype="text/plain", headers={
            "Cache-Control": "private, no-store",
            "X-Robots-Tag": "noindex, nofollow, noarchive",
        })

    @app.get("/admin/studio/createur")
    def admin_creator_page():
        denied = require_studio_admin()
        if denied is not None:
            return denied
        return render_template("admin/creator.html")
