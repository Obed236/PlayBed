"""One-use proof of account ownership for local-only mobile games.
No password, browser session credential or score-writing token is sent to the app.
"""
import hashlib
import re
import secrets
import time

from flask import abort, Blueprint, jsonify, render_template, request, session
from database import db_connection

mobile = Blueprint('mobile', __name__)
HEX = re.compile(r'[0-9a-f]{64}')
TTL = 600
OFFLINE_TTL = 7 * 86400


def valid(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def lock(conn):
    if not conn.postgres:
        conn.execute('BEGIN IMMEDIATE')
    return ' FOR UPDATE' if conn.postgres else ''


@mobile.after_request
def private(response):
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['X-Robots-Tag'] = 'noindex, nofollow'
    response.headers['Referrer-Policy'] = 'no-referrer'
    return response


@mobile.post('/api/mobile/pair/start')
def start():
    data = request.get_json(silent=True) or {}
    challenge = data.get('challenge') if isinstance(data, dict) else None
    if not valid(challenge):
        abort(400)
    t = int(time.time())
    with db_connection() as conn:
        conn.execute('DELETE FROM mobile_pairings WHERE expires_at<=?', (t,))
        result = conn.execute('INSERT INTO mobile_pairings(challenge,expires_at) VALUES (?,?) ON CONFLICT DO NOTHING', (challenge,t+TTL))
        if not result.rowcount:
            abort(409)
    return jsonify(expires_in=TTL), 201


@mobile.route('/mobile/liaison', methods=['GET', 'POST'])
def confirm():
    handle = session.get('handle')
    if not handle:
        abort(403)
    challenge = request.form.get('challenge') if request.method == 'POST' else request.args.get('c')
    if not valid(challenge):
        abort(400)
    t = int(time.time())
    with db_connection() as conn:
        row = conn.execute('SELECT handle,expires_at FROM mobile_pairings WHERE challenge=?', (challenge,)).fetchone()
        if not row or row['expires_at']<=t or row['handle']:
            abort(410)
        if request.method == 'POST':
            # Recheck the account while binding the mobile proof so an
            # already-open confirmation cannot resurrect an erased identity.
            if not conn.postgres:
                conn.execute("BEGIN IMMEDIATE")
            account = conn.execute("SELECT auth_version FROM player_accounts WHERE handle=?" +
                                   (" FOR KEY SHARE" if conn.postgres else ""), (handle,)).fetchone()
            if not account or account["auth_version"] != session.get("auth_version"):
                abort(403)
            token = session.get('mobile_pair_csrf', '')
            if not token or not secrets.compare_digest(token.encode(), request.form.get('token','').encode()):
                abort(403)
            result = conn.execute('UPDATE mobile_pairings SET handle=?,auth_version=? WHERE challenge=? AND handle IS NULL AND expires_at>?',
                                  (handle,session['auth_version'],challenge,t))
            if not result.rowcount:
                abort(409)
            session.pop('mobile_pair_csrf',None)
            return render_template('mobile_pair.html', confirmed=True)
    session.setdefault('mobile_pair_csrf',secrets.token_urlsafe(24))
    return render_template('mobile_pair.html', challenge=challenge, handle=handle, code=challenge[:6].upper())


@mobile.post('/api/mobile/pair/redeem')
def redeem():
    data = request.get_json(silent=True) or {}
    verifier = data.get('verifier') if isinstance(data,dict) else None
    if not valid(verifier):
        abort(400)
    challenge = hashlib.sha256(verifier.encode('ascii')).hexdigest()
    t = int(time.time())
    with db_connection() as conn:
        suffix = lock(conn)
        row = conn.execute('SELECT * FROM mobile_pairings WHERE challenge=?'+suffix,(challenge,)).fetchone()
        if not row or row['expires_at']<=t:
            return jsonify(error='expired'),410
        if not row['handle']:
            return jsonify(status='pending'),202
        account = conn.execute('SELECT auth_version FROM player_accounts WHERE handle=?',(row['handle'],)).fetchone()
        conn.execute('DELETE FROM mobile_pairings WHERE challenge=?',(challenge,))
        if not account or account['auth_version']!=row['auth_version']:
            return jsonify(error='expired'),410
        if conn.execute('SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo) IN (?,?)',(row['handle'],row['handle'].removeprefix('@'))).fetchone():
            return jsonify(error='blocked'),403
        return jsonify(handle=row['handle'],expires_in=OFFLINE_TTL,local_only=True)
