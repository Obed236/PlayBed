"""Règles de tour de L’Imposteur."""
from copy import deepcopy
import json



from . import rooms as _legacy

IMPOSTEUR_GAME = deepcopy(_legacy.IMPOSTEUR_GAME)
IMPOSTEUR_GAME_CONTENT = deepcopy(_legacy.IMPOSTEUR_GAME_CONTENT)

_rules = IMPOSTEUR_GAME_CONTENT["imposteur"]["rules"]
_turn_rule = (
    "L’ordre de prise de parole est déterminé automatiquement par le jeu. "
    "Chaque joueur doit attendre son tour pour donner sa description."
)
if _turn_rule not in _rules:
    _rules.insert(4, _turn_rule)

_tips = IMPOSTEUR_GAME_CONTENT["imposteur"]["tips"]
_tips[1] = (
    "Si tu es imposteur, écoute les indices déjà donnés, s’il y en a, puis donne un indice "
    "crédible sans copier les autres."
)


def register_imposteur(app, games, game_content, db_connection, current_pseudo):
    """Enregistre le jeu historique puis ajoute un vrai tour de parole."""

    _legacy.register_imposteur(app, games, game_content, db_connection, current_pseudo)

    def room_state(code):
        with db_connection() as conn:
            row = conn.execute(
                "SELECT status, round_no, result_message, updated_at "
                "FROM im_rooms WHERE code = ?",
                (code,),
            ).fetchone()
        return dict(row) if row else None

    def ordered_players(code, alive_only=False):
        sql = (
            "SELECT player_token, name, role, alive, player_order "
            "FROM im_players WHERE room_code = ?"
        )
        params = [code]
        if alive_only:
            sql += " AND alive = 1"
        sql += " ORDER BY player_order ASC"
        with db_connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [dict(row) for row in rows]

    def clue_tokens(code, round_no):
        with db_connection() as conn:
            rows = conn.execute(
                "SELECT player_token FROM im_clues "
                "WHERE room_code = ? AND round_no = ?",
                (code, int(round_no)),
            ).fetchall()
        return {row["player_token"] for row in rows}

    def current_turn(code, round_no=None):
        room = room_state(code)
        if not room or room["status"] != "playing":
            return None
        round_no = int(round_no if round_no is not None else room["round_no"])
        already_played = clue_tokens(code, round_no)
        for player in ordered_players(code, alive_only=True):
            if player["player_token"] not in already_played:
                return player
        return None

    # L'ancien template affiche le formulaire à tous les joueurs vivants. On
    # conserve le template, mais on masque immédiatement le formulaire pour les
    # joueurs hors-tour. Le serveur vérifie aussi l'ordre ci-dessus : contourner
    # le JavaScript ne permet donc pas de jouer avant son tour.
    base_render_template = _legacy.render_template

    def render_template_with_turn(template_name, *args, **context):
        html = base_render_template(template_name, *args, **context)
        if template_name != "imposteur_room.html":
            return html

        room = context.get("room")
        member = context.get("member")
        if not room or not member or room.get("status") != "playing":
            return html

        turn = current_turn(room["code"], room["round_no"])
        if not turn:
            return html

        is_current = member.get("player_token") == turn["player_token"]
        has_clue = bool(context.get("member_clue"))
        is_alive = bool(member.get("alive"))
        turn_name = json.dumps(turn["name"], ensure_ascii=False)
        should_hide = json.dumps(bool(is_alive and not has_clue and not is_current))

        script = f"""
<script>
(() => {{
    const turnName = {turn_name};
    const shouldHide = {should_hide};
    const clueForm = document.querySelector('form[action$="/indice"]');
    if (!clueForm) return;

    const notice = document.createElement('p');
    notice.className = shouldHide ? 'muted' : 'message';
    notice.textContent = shouldHide
        ? `Attends : c’est au tour de ${{turnName}} de donner sa description.`
        : 'C’est à toi de donner ta description.';

    if (shouldHide) {{
        clueForm.replaceWith(notice);
    }} else {{
        clueForm.parentNode.insertBefore(notice, clueForm);
    }}
}})();
</script>
"""
        marker = "</body>"
        if marker in html:
            return html.replace(marker, script + marker, 1)
        return html + script

    _legacy.render_template = render_template_with_turn
