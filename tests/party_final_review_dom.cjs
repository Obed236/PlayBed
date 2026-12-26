// Exercise the real Party polling/render path with a minimal simulated DOM.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const script = fs.readFileSync(path.join(__dirname, '../static/js/party.js'), 'utf8');

class Element {
    constructor() {
        this.children = []; this.textContent = ''; this.dataset = {};
        this.classList = {toggle() {}, add() {}}; this.attributes = {};
    }
    addEventListener() {}
    append(...elements) { this.children.push(...elements); }
    replaceChildren(...elements) { this.children = elements; }
    setAttribute(name, value) { this.attributes[name] = value; }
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
    const nodes = new Map(), events = new Map(), outcomes = [];
    const byId = id => { if (!nodes.has(id)) nodes.set(id, new Element()); return nodes.get(id); };
    const root = new Element(); root.dataset = {role, classroom: role === 'host' ? 'false' : 'true', code: '12345'};
    const document = {getElementById: byId, querySelector: () => root, createElement: () => new Element(),
        addEventListener: (name, callback) => events.set(name, callback), hidden: false};
    const window = {addEventListener() {}, PlayBedMotion: {result(anchor, kind, label) { outcomes.push({kind, label}); }}};
    let index = 0;
    vm.runInNewContext(script, {document, window, AbortController, setTimeout: () => 1, clearTimeout() {},
        fetch: async () => ({status: 200, ok: true, json: async () => views[index]})});
    async function settle() { await new Promise(resolve => setImmediate(resolve)); assert.equal(byId('problem').textContent, ''); }
    await settle();
    return {byId, outcomes, async poll(nextIndex) {index = nextIndex; events.get('visibilitychange')(); await settle();}};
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
    const host = await session('host', [snapshot(0, [14, 13, 9, 8], 'host')]);
    assert.equal(host.byId('phase').textContent, 'Résultats');
    assert.equal(host.byId('prompt').textContent, 'Victoire de Alice');
    assert.equal(host.outcomes[0].kind, 'win');
    assert.equal(host.byId('next').disabled, false);
    console.log('Party class final review: provisional scores, rollback, final victory, classic host verified.');
})().catch(error => {console.error(error); process.exitCode = 1;});
