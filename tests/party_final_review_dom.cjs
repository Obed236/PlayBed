// Exercise the real Party polling/render path with a minimal simulated DOM.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const script = fs.readFileSync(path.join(__dirname, '../static/js/party.js'), 'utf8');

class Element {
    constructor(document) {
        this.document = document; this.children = []; this._text = ''; this.writes = 0;
        this.dataset = {}; this.parent = null;
        this.classList = {toggle() {}, add() {}}; this.attributes = {};
    }
    get textContent() {return this._text;}
    set textContent(value) {this._text=String(value); this.writes++; for(const child of [...this.children]) child.remove();}
    addEventListener() {}
    append(...elements) {for (const el of elements) this.insertBefore(el,null);}
    insertBefore(el, before) {if(el.parent) el.remove(); this.children.splice(before?this.children.indexOf(before):this.children.length,0,el);el.parent=this;}
    replaceChildren(...elements) {for (const child of [...this.children]) child.remove();this.append(...elements);}
    remove() {if (this.contains(this.document.activeElement)) this.document.activeElement=null;
        if(this.parent) {this.parent.children.splice(this.parent.children.indexOf(this),1);this.parent=null;}}
    contains(el) {return el===this||this.children.some(child=>child.contains(el));}
    focus() {this.document.activeElement=this;}
    setAttribute(name, value) { this.attributes[name] = value; }
    getAttribute(name) {return this.attributes[name]??null;}
    removeAttribute(name) { delete this.attributes[name]; }
}
function snapshot(remaining, scores, role = 'captain', phase = 'end') {
    return {phase, title: 'Petit Bac', game: 'petitbac', match: 1, turn: 5, rounds: 5,
        options: [], categories: ["Prénom"], prompt: 'Lettre : A', rule: 'Réponses', minimum: 2, group_game: 'petitbac',
        group_review_remaining: remaining, group_judge: role === 'host',
        review: [{category: 'Prénom', entries: [{seat: 0, name: 'Alice', text: 'Alice',
            eligible: true, valid: scores[0] > scores[1], rejected: scores[0] < scores[1],
            gain: scores[0] > scores[1] ? 2 : 0,
            peer: role === 'host' ? undefined : {can_vote: remaining > 0, mine: false, count: 0, needed: 2}}]}],
        players: ['Alice', 'Boris', 'Céline', 'Diane'].map((name, i) => ({name,
            me: role !== 'host' && i === (role === 'captain' ? 0 : 1), score: scores[i], gain: 0, detail: 'Réponses'}))};
}
async function session(role, views) {
    const nodes = new Map(), events = new Map(), outcomes = [], posts=[], recents=[];
    const byId = id => { if (role==='player'&&id==='next')return null; if (!nodes.has(id)) nodes.set(id, new Element(document)); return nodes.get(id); };
    const document = {getElementById: byId, querySelector: () => root, createElement: () => new Element(document),
        addEventListener: (name, callback) => events.set(name, callback), hidden: false, activeElement:null};
    const root = new Element(document); root.dataset = {role, classroom: role === 'host' ? 'false' : 'true', code: '12345'};
    const window = {addEventListener() {}, PlayBedMotion: {result(anchor, kind, label) { outcomes.push({kind, label}); }}, PlayBedRecents:{recordParty:slug=>recents.push(slug)}};
    let index = 0;
    vm.runInNewContext(script, {document, window, AbortController, setTimeout: () => 1, clearTimeout() {},
        fetch: async (_url,options) => {if(options.body)posts.push(JSON.parse(options.body));const status=views[index].httpStatus||200;return {status,ok:status===200,json:async()=>views[index]};}});
    async function settle() { await new Promise(resolve => setImmediate(resolve)); assert.equal(byId('problem').textContent, ''); }
    await settle();
    return {byId, outcomes, posts, recents, document, async poll(nextIndex) {index = nextIndex; events.get('visibilitychange')(); await settle();}};
}
(async () => {
    const views = [snapshot(30, [14, 13, 9, 8]), snapshot(21, [12, 13, 9, 8]),
        snapshot(1, [12, 13, 9, 8]), snapshot(0, [12, 13, 9, 8])];
    for (const role of ['captain', 'player']) {
        const s = await session(role, views.map(v => ({...v, players: v.players.map((p, i) => ({...p, me: i === (role === 'captain' ? 0 : 1)}))})));
        for (const i of [0, 1, 2]) {
            if (i) await s.poll(i);
            assert.equal(s.byId('phase').textContent, 'Résultats provisoires');
            assert.equal(s.byId('count').textContent, 'Classement provisoire');
            assert.match(s.byId('prompt').textContent, /scores sont provisoires/);
            assert.equal(s.byId('clock').textContent, `Validation collective : ${views[i].group_review_remaining} s`);
            assert.equal(s.byId('players').children[0].children[0].textContent.startsWith(i ? 'Boris' : 'Alice'), true);
            assert.equal(s.byId('party-group-review').hidden, false);
            assert.ok(s.outcomes.every(o => o.kind === null), 'No victory announcement or animation before final validation');
            if (role === 'captain') assert.equal(s.byId('next').disabled, true);
        }
        await s.poll(3);
        assert.equal(s.byId('phase').textContent, 'Résultats');
        assert.equal(s.byId('count').textContent, 'Classement');
        assert.equal(s.byId('prompt').textContent, 'Victoire de Boris');
        assert.equal(s.byId('clock').textContent, '');
        assert.equal(s.outcomes.at(-1).kind, role === 'captain' ? 'loss' : 'win');
        assert.equal(s.outcomes.filter(o => o.kind !== null).length, 1);
        if (role === 'captain') {assert.equal(s.byId('next').disabled, false); assert.equal(s.byId('next').textContent, 'Rejouer');}
    }
    // Hide the room code only when play begins, for classic and opt-in rooms.
    for (const role of ['host','captain','player']) {
        const lobby = snapshot(0,[0,0,0,0],role,'lobby');
        const game = {...lobby,phase:'vote',turn:1};
        const closed = {...lobby,admission_closed:true};
        const code = await session(role,[lobby,game,closed]);
        assert.equal(code.byId('party-code').hidden,false);
        await code.poll(1);assert.equal(code.byId('party-code').hidden,true);
        await code.poll(2);assert.equal(code.byId('party-code').hidden,true);
    }
    const host = await session('host', [snapshot(0, [14, 13, 9, 8], 'host')]);
    assert.equal(host.byId('phase').textContent, 'Résultats');
    assert.equal(host.byId('prompt').textContent, 'Victoire de Alice');
    assert.equal(host.outcomes[0].kind, 'win');
    assert.equal(host.byId('next').disabled, false);
    // A genuinely changed peer snapshot preserves the focused button by
    // identity, updates its label/pressed state and refreshes the callback.
    const base=snapshot(30,[14,13,9,8]);
    const revised=structuredClone(base); revised.review[0].entries[0].peer={can_vote:true,mine:true,count:1,needed:2};
    const repeated={...revised,group_review_remaining:29};
    const expired=structuredClone(revised); expired.group_review_remaining=0;expired.review[0].entries[0].peer.can_vote=false;
    const advanced={...base,turn:1,match:2,phase:'vote',review:undefined,group_review_remaining:0};
    const peer=await session('captain',[base,revised,repeated,expired,advanced]);
    const button=peer.byId('party-group-review').children[0].children[1].children[1]; button.focus();
    await peer.poll(1);
    assert.equal(peer.document.activeElement,button);assert.equal(button.textContent,'Retirer mon vote (1/2)');
    assert.equal(button.getAttribute('aria-pressed'),'true');
    assert.equal(peer.byId('party-group-review').children[0].children[1].children[1],button);
    const writes=button.writes;await peer.poll(2);assert.equal(button.writes,writes);
    assert.equal(peer.document.activeElement,button);
    await button.onclick();assert.equal(peer.posts.at(-1).reject,false);assert.equal(peer.posts.at(-1).turn,5);
    await peer.poll(3);assert.equal(peer.document.activeElement,peer.byId('next'));
    assert.equal(peer.byId('party-group-review').contains(button),false);await peer.poll(4);
    assert.equal(peer.byId('party-group-review').children.length,0);
    // Same removal fallback for a participant, without a captain control.
    const participant=await session('player',[base,expired]);
    participant.byId('party-group-review').children[0].children[1].children[1].focus();
    await participant.poll(1);assert.equal(participant.document.activeElement,participant.byId('prompt'));
    // Classic host can still reverse an arbitration with the very same button.
    const classic=snapshot(0,[14,13,9,8],'host');
    const judged=snapshot(0,[12,13,9,8],'host');
    const referee=await session('host',[classic,judged]);
    const judge=referee.byId('party-group-review').children[0].children[1].children[1];judge.focus();
    await referee.poll(1);assert.equal(referee.document.activeElement,judge);assert.equal(judge.textContent,'Rétablir');
    await judge.onclick();assert.equal(referee.posts.at(-1).action,'judge_bac');
    // Spoken review: changes to a proposal's vote do not remount its control;
    // switching the disqualification target may never silently keep focus.
    const spoken={...base,game:'mimes',group_game:'mimes',review:undefined,
        guess_review:[{index:0,name:'Boris',text:'chat',approved:true,peer:{can_vote:true,mine:false,count:1,needed:2}}],
        group_peer_disqualify:{can_vote:true,mine:false,count:0,needed:2,index:0}};
    const spoken2=structuredClone(spoken);spoken2.guess_review[0].peer.mine=true;spoken2.guess_review[0].peer.count=2;
    const spoken3=structuredClone(spoken2);spoken3.group_peer_disqualify.index=1;
    const mime=await session('player',[spoken,spoken2,spoken3]);
    const guess=mime.byId('party-group-review').children[0].children[1];guess.focus();await mime.poll(1);
    assert.equal(mime.document.activeElement,guess);assert.equal(guess.textContent,'Retirer mon vote (2/2)');
    await guess.onclick();assert.equal(mime.posts.at(-1).approve,false);
    mime.byId('party-group-disqualify').focus();await mime.poll(2);
    assert.equal(mime.document.activeElement,mime.byId('prompt'));
    // Bingo: announce only newest number, and announce availability once
    // while claiming remains possible, even with score/clock changes.
    const bingo=(draws,claim,extra={})=>({...base,game:'bingo',group_game:'bingo',phase:'vote',review:undefined,
        group_review_remaining:0,bingo_draws:draws,bingo_card:[1,2,3,4,5,6,7,8,9],bingo_claim:claim,left:10,...extra});
    const bingoPlayer=await session('player',[bingo([1],false),bingo([1],false,{left:9}),bingo([1,2,3],true),
        bingo([1,2,3],true,{left:7,rule:'unchanged game, changed snapshot'}),bingo([1,2,3,4],true),
        bingo([1,2,3,4],false,{phase:'end'}),bingo([4],false,{turn:1,match:2})]);
    const num=bingoPlayer.byId('bingo-live-number'),claim=bingoPlayer.byId('bingo-live-claim');
    assert.equal(num.textContent,'Dernier numéro : 1');const initialWrites=num.writes;
    await bingoPlayer.poll(1);assert.equal(num.writes,initialWrites);
    await bingoPlayer.poll(2);assert.equal(num.textContent,'Dernier numéro : 3');assert.equal(claim.textContent,'Tu peux annoncer Bingo !');
    const claimWrites=claim.writes,numberWrites=num.writes;await bingoPlayer.poll(3);
    assert.equal(num.writes,numberWrites);assert.equal(claim.writes,claimWrites);
    await bingoPlayer.poll(4);assert.equal(num.textContent,'Dernier numéro : 4');assert.equal(claim.writes,claimWrites);
    await bingoPlayer.poll(5);assert.equal(num.textContent,'');assert.equal(claim.textContent,'');
    await bingoPlayer.poll(6);assert.equal(num.textContent,'Dernier numéro : 4');assert.equal(claim.textContent,'');
    const recentViews=[{...base,phase:'lobby',turn:0,review:undefined}, {...base,httpStatus:409}, base];
    const recentRoom=await session('captain',recentViews);assert.deepEqual(recentRoom.recents,[]);
    await recentRoom.poll(1);assert.deepEqual(recentRoom.recents,[],'no recent from a failed response');
    await recentRoom.poll(2);assert.deepEqual(recentRoom.recents,['petitbac']);
    console.log('Party class final review, stable arbitration focus, Bingo live announcements and classic host verified.');
})().catch(error => {console.error(error); process.exitCode = 1;});
