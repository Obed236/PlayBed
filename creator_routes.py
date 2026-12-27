"""Private creator profile in the existing super-admin Studio console."""
from flask import Response, redirect, render_template, request, session, url_for
from studio.portal import require_studio_admin
from studio.creator_profile import read_profile, validated_profile, verify_creator_csrf, write_profile
from studio.founder_credit import read_credit, validated_credit, write_credit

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

    @app.route("/admin/studio/createur", methods=["GET", "POST"])
    def admin_creator_page():
        denied = require_studio_admin()
        if denied is not None:
            return denied
        if request.method == "POST":
            verify_creator_csrf()
            try:
                values = validated_profile(request.form)
            except ValueError:
                return render_template("admin/creator.html", profile=read_profile(), credit=read_credit(), invalid=True), 400
            write_profile(values)
            session["studio_creator_saved"] = True
            return redirect(url_for("admin_creator_page"), code=303)
        return render_template("admin/creator.html", profile=read_profile(), credit=read_credit(),
                               saved=session.pop("studio_creator_saved", False),
                               credit_saved=session.pop("studio_founder_credit_saved", False))

    @app.post("/admin/studio/createur/credit")
    def admin_founder_credit():
        denied = require_studio_admin()
        if denied is not None:
            return denied
        verify_creator_csrf()
        try:
            if request.files:
                raise ValueError("Invalid fields")
            values = validated_credit(request.form)
        except ValueError:
            return render_template("admin/creator.html", profile=read_profile(), credit=read_credit(), credit_invalid=True), 400
        write_credit(values)
        session["studio_founder_credit_saved"] = True
        return redirect(url_for("admin_creator_page"), code=303)
