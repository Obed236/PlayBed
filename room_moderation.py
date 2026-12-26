"""Authenticated reporting, communication blocks and minimal UGC safeguards.

The room engines prove membership and choose evidence themselves. No report
accepts arbitrary content from a client. A block never changes scores.
"""
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import json
import re
import secrets
import unicodedata

from flask import abort, request, session

ACCOUNT = re.compile(r"@[a-z0-9_]{3,18}\Z")
DRAWING_PREFIX = "DESSIN_PARTY_V1\n"
HIDDEN_TEXT = "Contenu masqué"
# A deliberately narrow first-pass filter for explicit targeted insults,
# threats and contact solicitation. Reporting and human review remain necessary.
SEVERE = re.compile(r"(?<!\w)(?:[nñ][i1][qk]ue\s+(?:ta|ton)\s+(?:mere|pere)|"
                    r"va\s+te\s+tuer|je\s+vais\s+te\s+tuer|kill\s+yourself|"
                    r"n[i1]gg(?:er|a)s?|faggots?|sales?\s+(?:arabes?|noirs?|juifs?|p[o0]u[ft]es?)|"
                    r"ferme\s+ta\s+gueule|suce\s+ma\s+bite)(?!\w)", re.IGNORECASE)
CONTACT = re.compile(r"(?:https?://|www\.|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|"
                     r"(?<!\d)\+?\d(?:[ .()\-]*\d){8,14}(?!\d))", re.IGNORECASE)


def allowed_text(value, minimum=1, maximum=240):
    if not isinstance(value, str) or not minimum <= len(value) <= maximum:
        return None
    if any(unicodedata.category(char).startswith("C") for char in value):
        return None
    text = " ".join(unicodedata.normalize("NFC", value).split())
    if not minimum <= len(text) <= maximum:
        return None
    normalized = "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                         if unicodedata.category(c) != "Mn")
    if SEVERE.search(normalized) or CONTACT.search(normalized):
        return None
    return text


def account(value):
    return value if isinstance(value, str) and ACCOUNT.fullmatch(value) else None


def block_sets(conn, me):
    if not account(me):
        return set(), set()
    rows = conn.execute("SELECT blocker,blocked FROM player_blocks WHERE blocker=? OR blocked=?", (me,me)).fetchall()
    own = {row["blocked"] for row in rows if row["blocker"] == me}
    mutual = own | {row["blocker"] for row in rows if row["blocked"] == me}
    return own, mutual


def version(conn, me, names):
    own, hidden = block_sets(conn,me)
    present=set(names)
    payload=json.dumps([sorted(own & present),sorted(hidden & present)],separators=(",",":"))
    return hashlib.sha256(payload.encode()).hexdigest()[:20]


def blocked_pair(conn, me, other):
    if not account(me) or not account(other):
        return False
    return bool(conn.execute("SELECT 1 FROM player_blocks WHERE (blocker=? AND blocked=?) OR (blocker=? AND blocked=?)",
                             (me,other,other,me)).fetchone())


def csrf_token():
    if not session.get("room_moderation_csrf"):
        session["room_moderation_csrf"] = secrets.token_urlsafe(24)
    return session["room_moderation_csrf"]


def require_csrf(supplied):
    expected = session.get("room_moderation_csrf")
    if not expected or not isinstance(supplied,str) or not hmac.compare_digest(expected,supplied):
        abort(403)


def report_reason(game, label, content=None, drawing=False):
    # A drawing is an explicitly reported snapshot, not an archive of traffic.
    if drawing:
        from party_social_games import valid_strokes
        if not valid_strokes(content):
            abort(400)
        return DRAWING_PREFIX + json.dumps(content,separators=(",",":"))
    prefix = f"Signalement dans {game} : {label}."
    if content is not None:
        content = str(content)[:500]
        return prefix + "\n" + content
    return prefix


def drawing_evidence(reason):
    if not isinstance(reason,str) or not reason.startswith(DRAWING_PREFIX) or len(reason)>36000:
        return None
    from party_social_games import valid_strokes
    try:
        value = json.loads(reason[len(DRAWING_PREFIX):])
    except (ValueError,TypeError):
        return None
    if not valid_strokes(value):
        return None
    return [" ".join(f"{x},{y}" for x,y in line) for line in value]


def action(conn, me, other, operation, scope, event="behavior", reason=None, legacy_report=False):
    """Apply a verified room member's action inside the existing transaction."""
    if not account(me) or me==other:
        abort(400)
    if legacy_report:
        if operation!="report" or not isinstance(other,str) or not 1<=len(other)<=20 or not conn.execute("SELECT 1 FROM scores WHERE pseudo=? LIMIT 1",(other,)).fetchone():
            abort(404)
    elif not account(other) or not conn.execute("SELECT 1 FROM player_accounts WHERE handle=?",(other,)).fetchone():
        abort(404)
    if operation=="block":
        conn.execute("INSERT INTO player_blocks(blocker,blocked,created_at) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                     (me,other,int(datetime.now(timezone.utc).timestamp())))
        # Cancel outstanding invitations. Friend relationships are not erased:
        # while blocked their controls are hidden and communication refused.
        conn.execute("DELETE FROM party_invites WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?)",
                     (me,other,other,me))
        return "Joueur bloqué."
    if operation=="unblock":
        conn.execute("DELETE FROM player_blocks WHERE blocker=? AND blocked=?",(me,other))
        return "Joueur débloqué."
    if operation!="report" or not reason:
        abort(400)
    owner = "account:"+me
    report_id = hashlib.sha256(f"{me}:{other}:{scope}:{event}".encode()).hexdigest()
    if conn.postgres:
        # All new group reports from this account share this transaction lock.
        lock=int.from_bytes(hashlib.sha256(("report:"+me).encode()).digest()[:8],"big",signed=True)
        conn.execute("SELECT pg_advisory_xact_lock(?)",(lock,))
    if conn.execute("SELECT 1 FROM admin_reports WHERE id=?",(report_id,)).fetchone():
        return "Signalement déjà envoyé."
    since=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
    if conn.execute("SELECT COUNT(*) AS n FROM admin_reports WHERE owner_key=? AND target_type='player' AND created_at>=?",
                    (owner,since)).fetchone()["n"]>=10:
        abort(429)
    conn.execute("""INSERT INTO admin_reports(id,reporter_pseudo,target_type,target_value,reason,status,created_at,owner_key)
        VALUES (?,?,'player',?,?,'open',?,?) ON CONFLICT DO NOTHING""",
        (report_id,me,other,reason,datetime.now(timezone.utc).isoformat(),owner))
    return "Signalement envoyé."


def visible_players(conn, me, names):
    own, mutual = block_sets(conn,me)
    return [{"name":name,"blocked":name in own} for name in dict.fromkeys(names)
            if account(name) and name!=me], mutual
