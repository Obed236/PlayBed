"""Public, narrow app-link gateway. Invitations are not authentication."""
import os
import re
from flask import abort, Blueprint, jsonify, redirect, request

mobile_links = Blueprint("mobile_links", __name__)
APP_ID = "fr.playbed.app"
PREFIX = "/mobile/invitation/"
FAMILIES = {
    "puissance4": "strategy", "reversi": "strategy",
    "echecs": "classics", "dames": "classics",
    "bataille-navale": "naval-cards", "huit-americain": "naval-cards",
}


@mobile_links.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


@mobile_links.get(PREFIX + "<game>/<code>")
def invitation(game, code):
    # No room lookup, no membership changes, no external redirect.
    if request.query_string:
        abort(400)
    if game in {"party", "imposteur"} and re.fullmatch(r"[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}", code):
        target = f"/{game}/{code}"
    elif game == "action-verite" and re.fullmatch(r"[0-9]{4}", code):
        target = f"/action-verite/classe/rejoindre?code={code}"
    elif re.fullmatch(r"[0-9]{5}", code):
        if game == "ludo":
            target = f"/ludo/{code}"
        elif game in FAMILIES:
            target = f"/arcade/{FAMILIES[game]}/{game}?join={code}"
        else:
            abort(404)
    else:
        abort(404)
    return redirect(target, code=302)


@mobile_links.get("/.well-known/apple-app-site-association")
def apple_association():
    team = os.getenv("PLAYBED_APPLE_TEAM_ID", "")
    if not re.fullmatch(r"[A-Z0-9]{10}", team):
        abort(404)
    return jsonify(applinks={"details": [{"appIDs": [f"{team}.{APP_ID}"], "components": [{"/": PREFIX+"*"}]}]})


@mobile_links.get("/.well-known/assetlinks.json")
def android_association():
    fingerprint = os.getenv("PLAYBED_ANDROID_APP_SIGNING_SHA256", "")
    if not re.fullmatch(r"(?:[A-F0-9]{2}:){31}[A-F0-9]{2}", fingerprint):
        abort(404)
    return jsonify([{"relation": ["delegate_permission/common.handle_all_urls"],
                     "target": {"namespace": "android_app", "package_name": APP_ID,
                                "sha256_cert_fingerprints": [fingerprint]}}])
