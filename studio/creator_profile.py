"""Optional private text metadata; not part of player identity or public content."""
import hmac
import re
import unicodedata

from flask import abort, request, session
from database import db_connection

LIMITS = {"display_label": 64, "bio": 500}
LINK = re.compile(r"(?:https?://|www\.|mailto:)", re.IGNORECASE)


def verify_creator_csrf():
    supplied = request.form.getlist("csrf_token")
    expected = session.get("admin_csrf", "")
    if (len(supplied) != 1 or not supplied[0] or not isinstance(expected, str) or not expected
            or not hmac.compare_digest(supplied[0].encode(), expected.encode())):
        abort(400)


def read_profile():
    with db_connection() as conn:
        row = conn.execute("SELECT display_label,bio FROM studio_creator_profile WHERE id=1").fetchone()
    return {key: row[key] if row else "" for key in LIMITS}


def validated_profile(form):
    """Strict text fields only; validate both before any database write."""
    if set(form) != set(LIMITS) | {"csrf_token"} or request.files:
        raise ValueError("Invalid fields")
    result = {}
    for key, limit in LIMITS.items():
        values = form.getlist(key)
        if len(values) != 1 or len(values[0]) > limit * 2:
            raise ValueError("Invalid field")
        text = values[0].replace("\r\n", "\n").replace("\r", "\n").strip()
        if (len(text) > limit or LINK.search(text)
                or any(unicodedata.category(char).startswith("C") and not (key == "bio" and char == "\n")
                       for char in text)):
            raise ValueError("Invalid text")
        result[key] = text
    return result


def write_profile(values):
    with db_connection() as conn:
        if not any(values.values()):
            conn.execute("DELETE FROM studio_creator_profile WHERE id=1")
        else:
            conn.execute("INSERT INTO studio_creator_profile(id,display_label,bio) VALUES (1,?,?) "
                         "ON CONFLICT(id) DO UPDATE SET display_label=excluded.display_label,bio=excluded.bio",
                         (values["display_label"], values["bio"]))
