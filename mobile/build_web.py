"""Export audited client-only game families and a local native app catalogue.
Uses a disposable DB, no production data or network requests.
"""
import os
from pathlib import Path
import shutil
import sys
import tempfile
from jinja2 import ChoiceLoader, FileSystemLoader

MOBILE = Path(__file__).resolve().parent
ROOT = MOBILE.parent
OUT = MOBILE / "www"
sys.path.insert(0, str(ROOT))
FAMILIES = {
    "puzzle_play", "action_arcade_game", "classic_puzzle_game", "more_arcade_game",
    "casual_game", "sports_arcade_game", "brain_game", "tabletop_game",
    "word_logic_game", "card_classic_game", "sport_classic_game",
    "puzzle_plus_game", "general_game",
}

# Offline games are explicitly audited. New web games remain online until reviewed.
OFFLINE_GAMES = {
    '2048', 'air-hockey', 'anagrammes', 'anneaux', 'basket', 'belote', 'billard',
    'blocs', 'bowling', 'casse-briques', 'code-secret', 'coeurs', 'course-auto', 'demineur',
    'dominos', 'flechettes', 'freecell', 'futoshiki', 'grille-mots', 'hanoi', 'kakuro',
    'labyrinthe', 'mahjong', 'match3', 'memoire-sequentielle', 'mini-golf', 'morpion', 'mots-croises',
    'mots-meles', 'mots-mystere', 'nonogramme', 'penalty', 'pong', 'ponts', 'president',
    'puzzle', 'pyramide', 'rami', 'runner', 'slalom', 'snake', 'sokoban',
    'solitaire', 'spider', 'sudoku', 'tangram', 'taquin', 'tir-arc', 'tuyaux',
    'whist', 'yams',
}

def build():
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"build.db"), DATABASE_URL="", SECRET_KEY="mobile-build-only", SESSION_COOKIE_SECURE="0")
        import app as project
        from flask import url_for, render_template
        from catalog_routes import CATALOG_ORDER, ARCHIVED_DRILLS, party_library
        app=project.app
        app.jinja_loader=ChoiceLoader([FileSystemLoader(MOBILE/"templates"),app.jinja_loader])
        app.jinja_env.cache.clear()
        if OUT.exists(): shutil.rmtree(OUT)
        (OUT/"games").mkdir(parents=True)
        for folder in ("css","icons"):
            shutil.copytree(ROOT/"static"/folder,OUT/"static"/folder)
        (OUT/"static/js").mkdir(parents=True)
        for src in ("game-motion.js", "csp-events.js"):
            shutil.copy2(ROOT/"static/js"/src,OUT/"static/js"/src)
        scripts=set()
        from re import findall, sub
        with app.test_request_context("/jeux"):
            party=party_library()
            library={**project.GAMES,**party}
            order=[s for s in CATALOG_ORDER if s in library and s not in ARCHIVED_DRILLS]
            order.extend(s for s in library if s not in order and s not in ARCHIVED_DRILLS)
            assert len(order)==len(set(order)), "Duplicate catalogue identifiers"
            assert order, "Empty mobile catalogue"
            games=[]
            for slug in order:
                item=library[slug]
                online_url="https://playbed.fr"+(item.get("play_url") or url_for("start_game",game=slug))
                offline=slug in OFFLINE_GAMES and item.get("arcade_endpoint") in FAMILIES
                games.append(dict(slug=slug,name=item["name"],tag=item["tag"],short=item.get("short",item["description"]),
                                  href=f"games/{slug}.html" if offline else online_url,online_url=online_url,
                                  offline=offline,online_mode="online" in item["modes"],
                                  cover=render_template("game_cover.html",slug=slug)))
            routes={g["slug"]:url_for(library[g["slug"]]["arcade_endpoint"],game=g["slug"]) for g in games if g["offline"]}
            import json
            (OUT/"catalogue.json").write_text(json.dumps({"games": [g["slug"] for g in games], "offline": sorted(routes)}, ensure_ascii=False), encoding="utf-8")
            (OUT/"index.html").write_text(render_template("index.html",games=games,offline_count=len(routes)),encoding="utf-8")
        def mobile_url(endpoint,**kw):
            if endpoint=="static":
                return "../static/"+kw["filename"]
            if endpoint=="games_catalog":return "../index.html"
            return url_for(endpoint,**kw)
        app.jinja_env.globals["url_for"]=mobile_url
        client=app.test_client()
        # Only the disposable export database gets this synthetic account.
        from database import db_connection
        with db_connection() as conn:
            conn.execute("INSERT INTO player_accounts(handle,password_hash,avatar,auth_version) VALUES (?,?,0,1)", ("@mobilebuild", "not-a-real-password"))
        with client.session_transaction() as state:
            state.update(handle="@mobilebuild",pseudo="@mobilebuild",auth_version=1,avatar=0)
        for slug,path in routes.items():
            response=client.get(path)
            assert response.status_code==200,(slug,response.status_code)
            html=sub(r' nonce="[^"]+"', "", response.get_data(as_text=True))
            # Never bundle a network-dependent game as offline.
            assert 'data-offline-game="'+slug+'"' in html and "https://" not in html,slug
            for src in findall(r'src="../static/js/([^"]+)"',html):
                scripts.add(src)
                code=(ROOT/"static/js"/src).read_text()
                assert "fetch(" not in code and "XMLHttpRequest" not in code,src
            (OUT/"games"/(slug+".html")).write_text(html,encoding="utf-8")
        for src in scripts:shutil.copy2(ROOT/"static/js"/src,OUT/"static/js"/src)
        shutil.copy2(MOBILE/"src/app.css",OUT/"app.css")
        shutil.copy2(MOBILE/"src/offline-gate.js",OUT/"offline-gate.js")
        print(f"{len(games)} jeux référencés, {len(routes)} jeux embarqués hors connexion ({len(scripts)} scripts).")

if __name__=="__main__":build()
