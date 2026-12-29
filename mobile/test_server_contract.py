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

def check():
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp)/"contract.db"),DATABASE_URL="",SECRET_KEY="mobile-contract-only",SESSION_COOKIE_SECURE="0")
        sys.path.insert(0,str(ROOT))
        import app as project
        from catalog_routes import CATALOG_ORDER, ARCHIVED_DRILLS, party_library
        from party import GUEST_GAMES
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
                assert g['access']==('direct' if {'solo','local'}.intersection(m['modes']) else 'invitation' if slug.startswith('party-') and slug[6:] in GUEST_GAMES else 'account')
                cover=OUT/'covers'/g['cover'];assert cover.is_file() and sha256(cover.read_bytes()).hexdigest()[:24]==cover.stem
        assert len(metadata)>=166 and len(GUEST_GAMES)==10
        assert Counter(g['access'] for g in metadata)=={'direct':len(metadata)-27,'invitation':10,'account':17}
        assert set(index['offline'])==OFFLINE_GAMES=={p.stem for p in (OUT/'games').glob('*.html')}
        assert len(APPROVED)==len(metadata)-100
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
        assert '/api/mobile/pair' not in (OUT/'native.js').read_text()
        assert 'https://playbed.fr/compte/supprimer' not in shell
        c=web.test_client();assert index['web_version']==c.get('/health').json['version']
        for path in ('/mobile/liaison','/mobile/invitation/ludo/01234','/compte/supprimer','/.well-known/apple-app-site-association','/.well-known/assetlinks.json'):
            assert c.get(path).status_code==404
        for path in ('/api/mobile/pair/start','/api/mobile/pair/redeem'):
            assert c.post(path,json={}).status_code==404
        # First entry is a real web proof, never the device-local alias.
        for i,slug in enumerate(('2048','boucle-des-perles')):
            guest=web.test_client();guest.environ_base['REMOTE_ADDR']=f'198.51.100.{91+i}'
            path='/start/'+slug;first=guest.get(path);assert first.status_code==302
            target=urlsplit(first.location);assert target.path=='/compte/invite' and parse_qs(target.query)['next']==[path]
            assert guest.get(first.location).status_code==200
            with guest.session_transaction() as state:
                assert 'guest_token' not in state and 'handle' not in state;token=state['social_token']
            result=guest.post('/compte/invite',data={'token':token,'pseudo':'mobilewebqa','next':path},follow_redirects=True)
            assert result.status_code==200 and result.text.count('data-launch-mode="entry"')==1
            assert ('Développé par PlayBed Studio' in result.text)==(slug in APPROVED)
            with guest.session_transaction() as state:assert state.get('guest_token') and not state.get('handle')
        # Generic invitation is not a room membership or guest proof.
        outsider=web.test_client();r=outsider.get('/party/invite/ABCD23');assert r.status_code==200 and 'Continuer sans compte' in r.text and 'no-store' in r.headers['Cache-Control']
        with outsider.session_transaction() as state:assert 'guest_token' not in state and 'handle' not in state
        assert outsider.get('/party/ABCD23/state').status_code==401
        # Real representative opt-in: account owns lobby, verified guest enters.
        host=web.test_client();host.environ_base['REMOTE_ADDR']='198.51.100.93';host.get('/compte')
        with host.session_transaction() as state:token=state['social_token']
        assert host.post('/compte/acces',data={'mode':'register','handle':'mobilehostqa','password':'fictitious-test-password','token':token}).status_code==200
        assert host.get('/salles').status_code==200
        with host.session_transaction() as state:token=state['party_csrf']
        for opt in ('1',''):
            result=host.post('/party/create',data={'game':'solo','guest_invites':opt,'party_token':token});assert result.status_code==302
            code=result.location.rsplit('/',1)[1];guest=web.test_client();guest.environ_base['REMOTE_ADDR']='198.51.100.94' if opt else '198.51.100.95'
            path='/party/invite/'+code;assert guest.get(path).status_code==200
            with guest.session_transaction() as state:invite_token=state['social_token']
            assert guest.post('/compte/invite',data={'token':invite_token,'pseudo':'mobilepartyqa','next':path}).status_code==302
            assert guest.get(path).status_code==200
            with guest.session_transaction() as state:party_token=state['party_csrf']
            joined=guest.post('/party/invite/join',data={'code':code,'party_token':party_token})
            assert joined.status_code==(302 if opt else 409)
            assert guest.get('/party/'+code+'/state').status_code==(200 if opt else 404)
        print(f"Catalogue {len(metadata)} / {len(OFFLINE_GAMES)} local / {len(APPROVED)} Studio, {len(GUEST_GAMES)} invitations, version {index['web_version']}; canonical routes, guest proof, host opt-in and signature exact.")

if __name__=='__main__':check()
