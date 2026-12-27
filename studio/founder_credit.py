"""An explicit, independently stored public founder credit; never the private profile."""
import os
import unicodedata

from database import db_connection


def read_credit():
    with db_connection() as conn:
        row = conn.execute("SELECT display_name,published FROM studio_founder_credit WHERE id=1").fetchone()
    if row is not None:
        return {"display_name": row["display_name"], "published": row["published"] == 1}
    name = initial_credit()
    return {"display_name": name, "published": bool(name)}


def public_credit():
    # Read only the single, expressly published display name. No profile, account,
    # actor, or unpublished value is passed to the public template.
    with db_connection() as conn:
        row = conn.execute("SELECT CASE WHEN published=1 THEN display_name ELSE '' END AS public_name "
                           "FROM studio_founder_credit WHERE id=1").fetchone()
    # Distinguish an explicitly unpublished row from an untouched installation.
    return row["public_name"] if row is not None else initial_credit()


def validated_credit(form):
    fields = {"csrf_token", "credit_display_name", "credit_visibility"}
    if set(form) != fields or any(len(form.getlist(key)) != 1 for key in fields):
        raise ValueError("Invalid fields")
    return checked_credit(form["credit_display_name"], form["credit_visibility"])


def checked_credit(raw, visibility):
    if len(raw) > 128 or visibility not in ("private", "public"):
        raise ValueError("Invalid credit")
    # Explicit name/pseudonym only, not a biography, URL, contact or markup.
    if any(not (unicodedata.category(char)[0] in "LMN" or char in " ._-'’") for char in raw):
        raise ValueError("Invalid name")
    name = unicodedata.normalize("NFC", raw).strip()
    if (len(name) > 64 or name.casefold().startswith("www.")
            or (name and not any(unicodedata.category(char)[0] in "LN" for char in name))
            or (visibility == "public" and not name)):
        raise ValueError("Invalid name")
    return {"display_name": name, "published": visibility == "public"}


def initial_credit():
    """Optional deployment consent, used only before the very first admin choice."""
    try:
        return checked_credit(os.getenv("PLAYBED_FOUNDER_DISPLAY_NAME", ""), "public")["display_name"]
    except ValueError:
        # Never log or display the original rejected deployment value.
        return ""


def write_credit(values):
    # Even an empty private name persists as a marker of withdrawn consent,
    # preventing a deployment setting from silently republishing the credit.
    with db_connection() as conn:
        conn.execute("INSERT INTO studio_founder_credit(id,display_name,published) VALUES (1,?,?) "
                     "ON CONFLICT(id) DO UPDATE SET display_name=excluded.display_name,published=excluded.published",
                     (values["display_name"], int(values["published"])))
