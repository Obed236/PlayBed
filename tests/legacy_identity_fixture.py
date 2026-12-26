"""Explicit compatibility fixture for pre-existing game-engine regression tests.

This module is never imported by the application. It runs the existing guest
scenarios against their original rules, preserving movement, scoring, room,
permissions and voice regression coverage while production now requires login.
New account-policy tests and the production WSGI smoke never use this fixture.
"""
from contextlib import contextmanager
from unittest.mock import patch

from flask import redirect, request, session, url_for
import identity_policy
from core import clean_pseudo, GAMES


def _legacy_pseudo_form():
    if session.get("handle"):
        return redirect(url_for("platform_profile", _anchor="compte"))
    name = clean_pseudo(request.form.get("pseudo"))
    if not name:
        return redirect(url_for("home", pseudo_error=1))
    session["pseudo"] = name
    game = request.form.get("jeu")
    if game in GAMES:
        return redirect(url_for("start_game", game=game))
    return redirect(url_for("home"))


@contextmanager
def legacy_game_scenarios(application):
    with (
        patch.object(identity_policy, "enforce", lambda: None),
        patch.object(identity_policy, "may_resume_room", lambda: True),
        patch.object(identity_policy, "player_pseudo",
                     lambda: session.get("handle") or session.get("pseudo")),
        patch.dict(application.view_functions, {"set_pseudo": _legacy_pseudo_form}),
    ):
        yield
