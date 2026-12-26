"""One-time owner-approved, exact-scope migration of legacy game scores.

This is an operator-only configuration, never a public endpoint. A matching
nickname by itself does not authorize or trigger any transfer.
"""
import json
import os
import re
from datetime import datetime, timezone


def apply_score_transfer(db_connection, logger=None, command=None):
    raw = os.environ.get("PLAYBED_LEGACY_SCORE_TRANSFER", "") if command is None else command
    if not raw:
        return "absent"
    try:
        job = json.loads(raw)
        if not isinstance(job, dict) or set(job) != {"id", "source", "target", "count", "points"}:
            raise ValueError()
        op, source, target = job["id"], job["source"], job["target"]
        count, points = job["count"], job["points"]
        if (not all(isinstance(s, str) for s in (op, source, target))
                or not re.fullmatch(r"[a-z0-9_-]{6,80}", op)
                or not re.fullmatch(r"[A-Za-z0-9_]{3,18}", source)
                or not re.fullmatch(r"@[a-z0-9_]{3,18}", target)
                or target != "@" + source.lower()
                or type(count) is not int or count < 1
                or type(points) is not int or points < 0):
            raise ValueError()
    except (ValueError, TypeError, json.JSONDecodeError):
        if logger:
            logger.warning("LEGACY_SCORE_TRANSFER_REJECTED invalid_scope")
        return "rejected"

    try:
        with db_connection() as conn:
            if conn.postgres:
                conn.execute("SELECT pg_advisory_xact_lock(703105)")
            else:
                conn.execute("BEGIN IMMEDIATE")
            receipt = conn.execute("SELECT * FROM legacy_score_transfers WHERE id=?", (op,)).fetchone()
            if receipt:
                if (receipt["source_pseudo"], receipt["target_handle"], receipt["transferred_count"],
                    receipt["transferred_points"]) != (source, target, count, points):
                    raise ValueError("operation_scope_mismatch")
                status = "already_applied"
            else:
                if not conn.execute("SELECT 1 FROM player_accounts WHERE handle=?" + (" FOR UPDATE" if conn.postgres else ""), (target,)).fetchone():
                    raise ValueError("target_missing")
                if conn.execute("SELECT 1 FROM player_accounts WHERE LOWER(handle)=LOWER(?)", (source,)).fetchone():
                    raise ValueError("source_is_account")
                if conn.execute("SELECT 1 FROM admin_blocked_pseudos WHERE LOWER(pseudo) IN (?,?)",
                                (source.lower(), target.lower())).fetchone():
                    raise ValueError("blocked_identity")
                actual = conn.execute("""SELECT COUNT(*) AS n, COALESCE(SUM(points),0) AS points
                    FROM scores WHERE pseudo=? AND legacy_transfer_id IS NULL""", (source,)).fetchone()
                if (actual["n"], actual["points"]) != (count, points):
                    raise ValueError("score_scope_changed")
                result = conn.execute("""UPDATE scores SET pseudo=?, legacy_transfer_id=?,
                    legacy_transfer_owner=guest_owner, guest_owner=NULL
                    WHERE pseudo=? AND legacy_transfer_id IS NULL""", (target, op, source))
                if result.rowcount != count:
                    raise ValueError("update_count_mismatch")
                conn.execute("""INSERT INTO legacy_score_transfers
                    (id,source_pseudo,target_handle,transferred_count,transferred_points,created_at)
                    VALUES (?,?,?,?,?,?)""",
                    (op, source, target, count, points, datetime.now(timezone.utc).isoformat()))
                status = "applied"
        # This marker is emitted only after the transaction commits.
        if logger:
            logger.warning("LEGACY_SCORE_TRANSFER_DONE id=%s status=%s rows=%s points=%s",
                           op, status, count, points)
        return status
    except ValueError as exc:
        if logger:
            logger.warning("LEGACY_SCORE_TRANSFER_REJECTED id=%s reason=%s", op, str(exc))
        return "rejected"
    except Exception:
        if logger:
            logger.error("LEGACY_SCORE_TRANSFER_FAILED id=%s", op)
        return "failed"
