from flask import redirect, render_template, url_for

def register_creator_routes(app, current_pseudo):
    @app.get("/studio/createur")
    def creator_page():
        return render_template("creator.html", pseudo=current_pseudo())

    @app.get("/createur")
    def creator_legacy():
        return redirect(url_for("creator_page"), code=301)
