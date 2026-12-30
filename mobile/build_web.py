"""Export audited client-only game families and a local native app catalogue.
Uses a disposable DB, no production data or network requests.
"""
import os
from pathlib import Path
import shutil
import sys
import tempfile
from jinja2 import ChoiceLoader, FileSystemLoader
from catalogue_export import ordered_slugs, online_path, write_cover, write_chunks, PAGE_SIZE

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
        from party import GUEST_GAMES
        from identity_policy import guest_game_allowed
        from studio.originals import STUDIO_CREDIT
        app=project.app
        app.jinja_loader=ChoiceLoader([FileSystemLoader(MOBILE/"templates"),app.jinja_loader])
        app.jinja_env.cache.clear()
        if OUT.exists(): shutil.rmtree(OUT)
        (OUT/"games").mkdir(parents=True)
        (OUT/"covers").mkdir()
        for folder in ("css","icons"):
            shutil.copytree(ROOT/"static"/folder,OUT/"static"/folder)
        (OUT/"static/js").mkdir(parents=True)
        for src in ("game-motion.js", "game-launch.js", "csp-events.js"):
            shutil.copy2(ROOT/"static/js"/src,OUT/"static/js"/src)
        scripts=set()
        from re import findall, sub
        with app.test_request_context("/jeux"):
            party=party_library()
            library={**project.GAMES,**party}
            order=ordered_slugs(library, CATALOG_ORDER, ARCHIVED_DRILLS)
            assert len(order)==len(set(order)), "Duplicate catalogue identifiers"
            assert order, "Empty mobile catalogue"
            games=[]
            cover_template=app.jinja_env.get_template("game_cover.html")
            for slug in order:
                item=library[slug]
                path=online_path(item.get("play_url") or url_for("start_game",game=slug), slug)
                offline=slug in OFFLINE_GAMES and item.get("arcade_endpoint") in FAMILIES
                games.append(dict(slug=slug,name=item["name"],tag=item["tag"],short=item.get("short",item["description"]),
                                  path=path,offline=offline,online_mode="online" in item["modes"],
                                  cover=write_cover(OUT, cover_template.render(slug=slug)),
                                  access="direct" if (slug.removeprefix("party-") in GUEST_GAMES if slug.startswith("party-") else guest_game_allowed("start_game", slug)) else "account",
                                  studio_credit=item.get("arcade_endpoint")=="original_game" and item.get("studio_credit")==STUDIO_CREDIT))
            routes={g["slug"]:url_for(library[g["slug"]]["arcade_endpoint"],game=g["slug"]) for g in games if g["offline"]}
            import json
            version=app.test_client().get("/health").json["version"]
            (OUT/"catalogue.json").write_text(json.dumps({"games": [g["slug"] for g in games], "offline": sorted(routes), "web_version": version}, ensure_ascii=False), encoding="utf-8")
            chunks=write_chunks(OUT, games)
            (OUT/"index.html").write_text(render_template("index.html",game_count=len(games),offline_count=len(routes),chunks=chunks,page_size=PAGE_SIZE,web_version=version),encoding="utf-8")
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
            # The disposable server account is only a rendering fixture. Mark
            # display-name slots explicitly; never ship its alias as a player.
            html=html.replace('data-player="@mobilebuild"', 'data-player="Joueur local" data-local-player="true"')
            html=sub(r'(<span id="(?:aaTurn|maBottomName)"(?: [^>]*)?)>@mobilebuild</span>',
                     r'\1 data-local-player-text="true">Joueur local</span>', html)
            assert '@mobilebuild' not in html, (slug, 'Unexpected rendering fixture')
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
        shutil.copy2(MOBILE/"src/local-profile.js",OUT/"local-profile.js")
        shutil.copy2(MOBILE/"src/local-player.js",OUT/"local-player.js")
        assert all(b"@mobilebuild" not in p.read_bytes() for p in OUT.rglob("*") if p.is_file()), "Fixture alias leaked into mobile export"
        print(f"{len(games)} jeux référencés, {len(routes)} jeux embarqués hors connexion ({len(scripts)} scripts).")

if __name__=="__main__":build()
