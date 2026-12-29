"""Current web routes and export contract using only a disposable SQLite DB."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import sys
import tempfile
from urllib.parse import urlsplit, parse_qs
from catalogue_export import online_path, ordered_slugs
from build_web import OFFLINE_GAMES

MOBILE = Path(__file__).resolve().parent
ROOT = MOBILE.parent
OUT = MOBILE / "www"

def check(export_only=False):
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"contract.db"),DATABASE_URL="",SECRET_KEY="mobile-contract-only",SESSION_COOKIE_SECURE="0")
        sys.path.insert(0,str(ROOT))
        import app as project
        from catalog_routes import CATALOG_ORDER, ARCHIVED_DRILLS, party_library
        from party import GUEST_GAMES
        from identity_policy import guest_game_allowed
        from database import db_connection
        from studio.originals import APPROVED
        from flask import url_for
        web=project.app
        metadata=[]
        for path in sorted((OUT/"catalogue").glob("chunk-*.js")):
            metadata.extend(json.loads(path.read_text().split('.push(',1)[1][:-3]))
        index=json.loads((OUT/"catalogue.json").read_text())
        with web.test_request_context('/jeux'):
            library={**project.GAMES,**party_library()}
            assert index['games']==ordered_slugs(library,CATALOG_ORDER,ARCHIVED_DRILLS)
            assert [g['slug'] for g in metadata]==index['games']
            for g in metadata:
                slug=g['slug'];m=library[slug]
                assert g['path']==online_path(m.get('play_url') or url_for('start_game',game=slug),slug)
                assert g['name']==m['name'] and g['online_mode']==('online' in m['modes'])
                assert g['studio_credit']==(slug in APPROVED)
                assert g['access']==('direct' if (slug[6:] in GUEST_GAMES if slug.startswith('party-') else guest_game_allowed('start_game',slug)) else 'account')
                cover=OUT/'covers'/g['cover'];assert cover.is_file() and sha256(cover.read_bytes()).hexdigest()[:24]==cover.stem
        assert len(metadata)==170 and len(GUEST_GAMES)==26
        assert Counter(g['access'] for g in metadata)=={'direct':170}
        assert sum(g['online_mode'] for g in metadata)==35
        for slug in ('grille-binaire','golf-des-cartes','tentes-et-arbres','archipel-des-lagunes'):
            assert next(g for g in metadata if g['slug']==slug)['offline'] is False
        assert set(index['offline'])==OFFLINE_GAMES=={p.stem for p in (OUT/'games').glob('*.html')}
        assert len(APPROVED)==70
        for name in ('static/js/game-launch.js','static/css/game-launch.css'):
            assert (OUT/name).read_bytes()==(ROOT/name).read_bytes()
        marked=set();visible=[]
        for p in (OUT/'games').glob('*.html'):
            html=p.read_text();assert html.count('data-launch-mode="entry"')==1 and '../local-profile.js' in html and '../offline-gate.js' in html
            assert 'Développé par PlayBed Studio' not in html
            assert 'https://' not in html and '@mobilebuild' not in html
            assert html.count('<p id="local-player-label" class="pb-local-player-label">Pseudo local : <strong data-local-player-text="true">Joueur local</strong></p>')==1
            scripts=re.findall(r'<script[^>]+src="([^"]+)"',html)
            hydrate=scripts.index('../local-player.js');assert scripts.index('../local-profile.js')<scripts.index('../offline-gate.js')<hydrate
            assert all(i>hydrate for i,src in enumerate(scripts) if src.startswith('../static/js/') and not src.endswith(('game-launch.js','game-motion.js')))
            if 'data-local-player="true"' in html:
                assert html.count('data-player="Joueur local" data-local-player="true"')==1;marked.add(p.stem)
            slots=re.findall(r'<span id="(aaTurn|maBottomName)"[^>]*data-local-player-text="true">Joueur local</span>',html)
            visible.extend((p.stem,slot) for slot in slots)
        assert marked=={'air-hockey','basket','billard','blocs','bowling','casse-briques','code-secret','course-auto','flechettes','match3','mini-golf','morpion','penalty','pong','runner','slalom','snake','taquin','yams'}
        assert sorted(visible)==[('casse-briques','aaTurn'),('pong','maBottomName'),('snake','aaTurn')]
        assert all(b'@mobilebuild' not in p.read_bytes() for p in OUT.rglob('*') if p.is_file())
        shell=(OUT/'index.html').read_text();assert 'data-launch-mode=' not in shell and 'id="local-player-label"' not in shell
        # A normal CI run requires the actual npm bundle. The explicit local
        # export-only mode is useful on disconnected machines and is not CI.
        if export_only:
            assert '/api/mobile/pair' not in (MOBILE/'src/native.js').read_text()
        else:
            assert '/api/mobile/pair' not in (OUT/'native.js').read_text()
        assert 'https://playbed.fr/compte/supprimer' not in shell
        c=web.test_client();assert index['web_version']==c.get('/health').json['version']
        for path in ('/mobile/liaison','/mobile/invitation/ludo/01234','/compte/supprimer','/.well-known/apple-app-site-association','/.well-known/assetlinks.json'):
            assert c.get(path).status_code==404
        for path in ('/api/mobile/pair/start','/api/mobile/pair/redeem'):
            assert c.post(path,json={}).status_code==404
        # First entry is a real web proof, never the device-local alias.
        for i,slug in enumerate(('2048','boucle-des-perles','grille-binaire','golf-des-cartes','tentes-et-arbres','archipel-des-lagunes')):
            guest=web.test_client();guest.environ_base['REMOTE_ADDR']=f'192.0.2.{91+i}'
            path='/start/'+slug;first=guest.get(path);assert first.status_code==302
            target=urlsplit(first.location);assert target.path=='/compte/invite' and parse_qs(target.query)['next']==[path]
            assert guest.get(first.location).status_code==200
            with guest.session_transaction() as state:
                assert 'guest_token' not in state and 'handle' not in state;token=state['social_token']
            result=guest.post('/compte/invite',data={'token':token,'pseudo':'mobilewebqa','next':path},follow_redirects=True)
            assert result.status_code==200 and result.text.count('data-launch-mode="entry"')==1
            assert ('Développé par PlayBed Studio' in result.text)==(slug in APPROVED)
            with guest.session_transaction() as state:assert state.get('guest_token') and not state.get('handle')
        # All bundled canonical routes really open for that proof. Metadata
        # alone does not establish access to a game.
        with guest.session_transaction() as state:proof=state['guest_token']
        for g in metadata:
            response=guest.get(g['path'],follow_redirects=True)
            assert response.status_code==200,(g['slug'],response.status_code)
            assert response.request.path not in ('/compte','/compte/invite','/'),g['slug']
            if g['slug'].startswith('party-'):
                assert response.request.path=='/salles' and re.search(r'<option\b(?=[^>]*\bvalue="'+re.escape(g['slug'][6:])+r'"[^>]*)(?=[^>]*\bselected(?:\s|>))[^>]*>',response.text),g['slug']
        with guest.session_transaction() as state:assert state['guest_token']==proof and 'handle' not in state
        # Generic invitation is not a room membership or guest proof.
        outsider=web.test_client();r=outsider.get('/party/invite/ABCD23');assert r.status_code==200 and 'Continuer sans compte' in r.text and 'no-store' in r.headers['Cache-Control']
        with outsider.session_transaction() as state:assert 'guest_token' not in state and 'handle' not in state
        assert outsider.get('/party/ABCD23/state').status_code==401
        # Actual host and member remain separate verified guest sessions.
        # Old opt-in field is no longer an admission gate; both new rooms open.
        def chosen_guest(alias,ip,path='/salles'):
            client=web.test_client();client.environ_base['REMOTE_ADDR']=ip
            entry=client.get(path,follow_redirects=True)
            assert entry.status_code==200
            with client.session_transaction() as state:token=state['social_token'];assert 'guest_token' not in state
            response=client.post('/compte/invite',data={'token':token,'pseudo':alias,'next':path},follow_redirects=True)
            assert response.status_code==200
            with client.session_transaction() as state:assert state['guest_token'] and 'handle' not in state
            return client

        host=chosen_guest('mobilehostqa','198.51.100.96')
        with host.session_transaction() as state:token=state['party_csrf'];host_proof=state['guest_token']
        for n,opt in enumerate(('1','')):
            result=host.post('/party/create',data={'game':'solo','guest_invites':opt,'party_token':token});assert result.status_code==302
            code=result.location.rsplit('/',1)[1]
            path='/party/invite/'+code
            member=chosen_guest('mobilepartyqa'+str(n),'198.51.100.'+str(97+n),path)
            with member.session_transaction() as state:party_token=state['party_csrf'];assert state['guest_token']!=host_proof
            joined=member.post('/party/invite/join',data={'code':code,'party_token':party_token})
            assert joined.status_code==302 and joined.location=='/party/'+code
            assert member.get('/party/'+code+'/state').status_code==200
            outsider=chosen_guest('moboutsider'+str(n),'198.51.100.'+str(100+n))
            assert outsider.get('/party/'+code+'/state').status_code==404

        # Ludo's old 8-character public invitation format is supported by
        # the server, but membership is never granted just by code syntax.
        with host.session_transaction() as state:ludo_token=state['ludo_token']
        made=host.post('/ludo/create',data={'mode':'online','capacity':'2','token':ludo_token})
        assert made.status_code==302 and re.fullmatch(r'/ludo/[0-9]{5}',made.location)
        code=made.location.rsplit('/',1)[1]
        legacy='ABCD2345'
        with db_connection() as conn:
            row=conn.execute('SELECT state,expires_at FROM ludo_rooms WHERE code=?',(code,)).fetchone()
            conn.execute('INSERT INTO ludo_rooms(code,state,expires_at) VALUES (?,?,?)',(legacy,row['state'],row['expires_at']))
        member=chosen_guest('mobileludoqa','198.51.100.103','/ludo/'+legacy)
        assert member.get('/ludo/'+legacy+'/state').status_code==403
        with member.session_transaction() as state:member_token=state['ludo_token']
        joined=member.post('/ludo/join',data={'code':legacy,'token':member_token})
        assert joined.status_code==302 and joined.location=='/ludo/'+legacy
        state=member.get('/ludo/'+legacy+'/state').json
        assert state['you']==1 and state['capacity']==2 and len(state['players'])==2

        # Existing routes and proof boundaries for all room variants also
        # run in the main test suite. Here exercise mobile canonical links
        # for each family and verify no automatic membership on a GET.
        for n,(slug,family,header,token_key) in enumerate((
            ('puissance4','strategy','X-Strategy-Token','strategy_token'),
            ('reversi','strategy','X-Strategy-Token','strategy_token'),
            ('echecs','classics','X-Classics-Token','classics_token'),
            ('dames','classics','X-Classics-Token','classics_token'),
            ('bataille-navale','naval-cards','X-Naval-Token','naval_token'),
            ('huit-americain','naval-cards','X-Naval-Token','naval_token'),
        )):
            endpoint='/api/'+family+'/'+slug
            with host.session_transaction() as state:api_token=state[token_key]
            made=host.post(endpoint,json={'action':'create','mode':'online','capacity':2},headers={header:api_token})
            assert made.status_code==200,(slug,made.status_code)
            code=made.json['code'];assert re.fullmatch(r'[0-9]{5}',code)
            path='/arcade/'+family+'/'+slug+'?join='+code
            member=chosen_guest('mobhybrid'+str(n),'198.51.100.'+str(104+n),path)
            before=member.get(endpoint+'?code='+code);assert before.status_code==404
            with member.session_transaction() as state:member_token=state[token_key]
            joined=member.post(endpoint,json={'action':'join','code':code},headers={header:member_token})
            assert joined.status_code==200,(slug,joined.status_code)
            assert member.get(endpoint+'?code='+code).status_code==200
        av=host.post('/action-verite/classe/creer',data={'age':'21','content_mode':'classic','party_token':token})
        assert av.status_code==302 and re.fullmatch(r'/action-verite/classe/[0-9]{4}',av.location)
        im=host.post('/imposteur/creer',data={'visibility':'private','max_players':'3','impostor_count':'1','party_token':token})
        assert im.status_code==302 and re.fullmatch(r'/imposteur/[A-Z2-9]{6}',im.location)
        for n,(room,path,join,params) in enumerate((
            (av.location,'/action-verite/classe/rejoindre?code='+av.location.rsplit('/',1)[1],'/action-verite/classe/rejoindre',{'age':'21','content_mode':'classic'}),
            (im.location,im.location,'/imposteur/rejoindre',{}),
        )):
            member=chosen_guest('mobroom'+str(n),'198.51.100.'+str(112+n),path)
            assert member.get(room+'/etat').status_code==404
            with member.session_transaction() as state:member_token=state['party_csrf']
            result=member.post(join,data={'code':room.rsplit('/',1)[1],'party_token':member_token,**params})
            assert result.status_code==302 and result.location==room,(room,result.status_code,result.location)
            assert member.get(room+'/etat').status_code==200
        print(f"Catalogue {len(metadata)} / {len(OFFLINE_GAMES)} local / {len(APPROVED)} Studio, {len(GUEST_GAMES)} Party, version {index['web_version']}; 170 canonical guest entries, room proofs and signature exact.")
        if export_only: print("Export-only: native.js npm bundle not built/validated. Full CI remains required.")

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--export-only',action='store_true',help='Disconnected local diagnostics only; skips actual npm bundle assertion')
    check(parser.parse_args().export_only)
