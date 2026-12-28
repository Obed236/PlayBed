/* Production scripts on a modeled DOM; actual HTTP goes only to the fixture server.
 * A committed POST's response is deliberately discarded by the fetch adapter.
 * No browser, timing/animation/layout, or real-world network is claimed. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const cfg = JSON.parse(fs.readFileSync(0, "utf8"));
const origin = new URL(cfg.origin);
assert.equal(origin.hostname, "127.0.0.1");
assert.equal(origin.protocol, "http:");
assert.match(cfg.code, /^[0-9]{5}$/);
const isLudo = cfg.game === "ludo";
assert.equal(cfg.path, isLudo ? "/ludo/" + cfg.code + "/state" : "/api/classics/" + cfg.game);
assert(["ludo", "echecs", "dames"].includes(cfg.game));
const stateURL = cfg.path + (isLudo ? "" : "?code=" + cfg.code);
const source = fs.readFileSync(path.join(__dirname, "../static/js",
    isLudo ? "ludo.js" : "classics-games.js"), "utf8");
const plain = v => JSON.parse(JSON.stringify(v));
const pause = () => new Promise(resolve => setImmediate(resolve));

class Element {
    constructor() {
        this.classes = new Set(); this.dataset = {}; this.handlers = {};
        this.attrs = {}; this.children = []; this.hidden = true;
        this.disabled = false; this.textContent = "";
        this.style = {setProperty(){}, removeProperty(){}};
        this.classList = {
            toggle: (c, on) => on ? this.classes.add(c) : this.classes.delete(c),
            add: (...cs) => cs.forEach(c => this.classes.add(c)),
            remove: (...cs) => cs.forEach(c => this.classes.delete(c)),
            contains: c => this.classes.has(c),
        };
    }
    addEventListener(name, fn) { this.handlers[name] = fn; }
    setAttribute(name, val) { this.attrs[name] = String(val); }
    getAttribute(name) { return this.attrs[name]; }
    append(...children) { this.children.push(...children); children.forEach(c => c.parentElement = this); }
    replaceChildren(...children) { this.children = []; this.append(...children); }
    querySelector(selector) { this.map ??= {}; return this.map[selector] ??= new Element(); }
    querySelectorAll() { return []; }
    click() { assert.equal(this.disabled, false); return this.handlers.click?.(); }
}

function transport(index) {
    const player = cfg.players[index];
    const posts = [], lost = [], calls = [], pending = new Set();
    let lose = false, failPoll = false, injectPollFailure = false;
    async function send(url, opts = {}) {
        const method = opts.method || "GET";
        const target = new URL(url, origin);
        assert.equal(target.origin, origin.origin);
        assert.equal(target.pathname, cfg.path);
        assert.equal(target.search, method === "GET" && !isLudo ? "?code=" + cfg.code : "");
        calls.push(method);
        if (method === "GET" && failPoll) {
            failPoll = false;
            throw new TypeError("fixture: temporary connection unavailable");
        }
        const body = method === "POST" ? JSON.parse(opts.body) : null;
        if (body) posts.push(body);
        const headers = {...opts.headers, Cookie: player.cookie, Origin: origin.origin,
                         "X-Forwarded-For": player.ip};
        // Actual server route. The response has arrived at the network adapter
        // before it deliberately fails the application's fetch promise.
        const response = await fetch(target, {...opts, method, headers, redirect: "error"});
        if (method === "POST" && lose) {
            lose = false;
            assert.equal(response.status, 200);
            const ack = await response.json();
            lost.push(ack);
            if (injectPollFailure) failPoll = true;
            injectPollFailure = false;
            throw new TypeError("fixture: successful POST response lost");
        }
        return response;
    }
    const adapter = (url, opts) => {
        const promise = send(url, opts);
        pending.add(promise);
        promise.then(() => pending.delete(promise), () => pending.delete(promise));
        return promise;
    };
    return {
        adapter, posts, lost, calls,
        loseNext({temporaryOffline = false} = {}) { assert(!lose); lose = true; injectPollFailure = temporaryOffline; },
        async drain() {
            for (let i=0; i<10; i++) {
                await Promise.allSettled([...pending]); await pause();
                if (!pending.size) { await pause(); if (!pending.size) return; }
            }
            throw Error("fetch did not settle");
        },
        async read() {
            const response = await fetch(new URL(stateURL, origin), {
                headers: {Cookie: player.cookie, "X-Forwarded-For": player.ip},
                redirect: "error",
            });
            assert.equal(response.status, 200);
            return response.json();
        },
    };
}

function boot(index) {
    const net = transport(index);
    const elements = new Map(), get = id => {
        if (!elements.has(id)) elements.set(id, new Element()); return elements.get(id);
    };
    const root = new Element(), doc = new Element(), window = new Element(), table = new Element();
    root.dataset = isLudo
        ? {ludoRoom: cfg.code, token: cfg.players[index].token, ludoGuest: "true"}
        : {game: cfg.game, resume: cfg.code, endpoint: cfg.path, token: cfg.players[index].token};
    if (isLudo) root.querySelector = () => table;
    doc.querySelector = () => root;
    doc.getElementById = id => get(id.replace(/^ludo-/, ""));
    doc.createElement = () => new Element(); doc.createElementNS = () => new Element();
    doc.hidden = false;
    window.matchMedia = () => ({matches: true}); window.scrollTo = () => {};
    const intervals = new Map(), timeouts = new Map();
    let sequence=0;
    vm.runInNewContext(source, {
        document: doc, window, AbortController, URL, URLSearchParams,
        performance: {now: () => 0}, requestAnimationFrame: cb => cb(),
        location: {href: origin.origin + cfg.path, search: "?resume=1"},
        setTimeout: (fn, ms) => {timeouts.set(++sequence,{fn,ms}); return sequence;},
        clearTimeout: id => timeouts.delete(id),
        setInterval: fn => {intervals.set(++sequence,fn); return sequence;},
        clearInterval: id => intervals.delete(id),
        fetch: net.adapter,
    });
    return {
        net, get, root, table,
        cell(i) {return root.querySelector(".classics-board").children.find(c => Number(c.dataset.index) === i);},
        async poll() {
            if (isLudo) await window.handlers.online();
            else {
                // Run the real scheduled sync callback, not a rebinding of state.
                const candidates = [...timeouts.entries()].filter(([,t]) => t.ms===1300);
                assert.equal(candidates.length,1);
                const [id,t] = candidates[0]; timeouts.delete(id); await t.fn();
            }
            await net.drain();
        },
    };
}

function checkClassic(page, view) {
    const cells = page.root.querySelector(".classics-board").children;
    assert.equal(cells.length, view.board.length);
    assert.equal(Number(cells[0].dataset.index), view.seat===2 ? cells.length-1 : 0);
    const legal = new Set(view.legal.map(m => m[0]));
    for (const cell of cells) {
        const i = Number(cell.dataset.index), piece = view.board[i];
        assert.equal(cell.children[0]?.dataset.motionKey || "", piece ? String(piece) : "");
        assert.equal(cell.disabled,!legal.has(i));
        assert(!cell.classes.has("selected") && !cell.classes.has("target"));
    }
    assert(page.root.querySelector(".classics-status").textContent.includes(view.players[view.turn-1]));
}
function checkLudo(page, view) {
    assert.equal(page.table.dataset.phase,"playing");
    assert.equal(page.get("dice").dataset.face,String(view.last_die));
    assert.equal(page.get("roll").disabled,!view.can_play || !!view.die);
    assert.equal(page.get("instruction").textContent,
        view.can_play ? (view.die ? "Choisis un pion" : "Lance le dé") : "Tour adverse");
    const pieces = page.get("pieces").children;
    assert.equal(pieces.length, 8);
    for(const node of pieces) {
        const [seat,index]=node.dataset.piece.split(":").map(Number);
        assert.equal(node.dataset.progress,view.pieces[seat][index]);
        assert.equal(node.disabled,!view.can_play || view.turn!==seat || !view.legal.includes(index));
    }
}

async function classics(a,b) {
    const initial = await a.net.read();
    checkClassic(a,initial); checkClassic(b,await b.net.read());
    const move = initial.legal[0];
    a.net.loseNext();
    for(const i of move) a.cell(i).click();
    await a.net.drain();
    assert.equal(a.net.lost.length,1);
    assert.deepEqual(a.net.posts,[{action:"move",code:cfg.code,revision:initial.revision,move}]);
    const accepted = await a.net.read();
    assert.equal(accepted.revision,initial.revision+1);
    assert.notDeepEqual(accepted.board,initial.board);
    assert.deepEqual(accepted.board,a.net.lost[0].board);
    assert.equal(accepted.turn,2);
    // No new action is issued by polling, even across repeated sync callbacks.
    await a.poll(); await b.poll(); await a.poll();
    checkClassic(a,accepted); const opponent=await b.net.read(); checkClassic(b,opponent);
    assert.equal(opponent.revision,accepted.revision);
    assert.equal(a.net.posts.length,1); assert.equal(b.net.posts.length,0);
    const second=opponent.legal[0];
    for(const i of second) b.cell(i).click();
    await b.net.drain(); await a.poll();
    const final=await a.net.read();
    assert.equal(final.revision,accepted.revision+1);
    assert.equal(final.turn,1); assert(final.legal.length);
    checkClassic(a,final); checkClassic(b,await b.net.read());
    assert.equal(a.net.posts.length,1); assert.equal(b.net.posts.length,1);
    return {board:final.board,posts:[a.net.posts.length,b.net.posts.length]};
}
async function ludo(a,b) {
    const initial=await a.net.read();
    checkLudo(a,initial); checkLudo(b,await b.net.read());
    a.net.loseNext({temporaryOffline:true});
    await a.get("roll").click(); await a.net.drain();
    assert.equal(a.net.lost.length,1);
    assert.equal(a.net.posts.length,1);
    assert.deepEqual(a.net.posts[0],{action:"roll",revision:initial.revision});
    assert.match(a.get("status").textContent,/Nouvelle tentative/);
    let pending=await a.net.read();
    assert.equal(pending.revision,initial.revision+1);
    assert.equal(pending.die,6); assert.deepEqual(pending.legal,[0,1,2,3]);
    assert.deepEqual(pending.pieces,a.net.lost[0].pieces);
    await a.poll(); await b.poll(); await a.poll();
    checkLudo(a,pending); checkLudo(b,await b.net.read());
    assert.equal(a.get("status").textContent,"");
    assert.equal(a.net.posts.length,1);
    a.net.loseNext();
    const piece=pending.legal[0];
    await a.get("pieces").children.find(node=>node.dataset.piece==="0:"+piece).click();
    await a.net.drain(); await a.poll(); await b.poll();
    const final=await a.net.read();
    assert.equal(final.revision,pending.revision+1);
    assert.equal(final.pieces[0][piece],0);
    assert.deepEqual(final.pieces,a.net.lost[1].pieces);
    assert.equal(a.net.lost.length,2);
    assert.deepEqual(a.net.posts[1],{action:"move",piece,revision:pending.revision});
    checkLudo(a,final); checkLudo(b,await b.net.read());
    assert.equal(a.get("status").textContent,"");
    assert.equal(a.net.posts.length,2); assert.equal(b.net.posts.length,0);
    return {pieces:final.pieces,posts:[a.net.posts.length,b.net.posts.length]};
}
(async()=>{
    const a=boot(0),b=boot(1);
    await a.net.drain();await b.net.drain();
    const result=isLudo?await ludo(a,b):await classics(a,b);
    process.stdout.write(JSON.stringify(plain(result)));
})().catch(err=>{console.error(err);process.exitCode=1;});
