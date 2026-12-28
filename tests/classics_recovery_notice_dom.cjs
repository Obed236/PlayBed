/* Production UI on a modeled DOM, real engine positions supplied by Python.
 * The fetch adapter injects ordinary transport and explicit HTTP failures.
 * This is a deterministic UI unit test, not a network/device/browser test. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const fixtures=JSON.parse(fs.readFileSync(0,"utf8"));
const source=fs.readFileSync(require.resolve("../static/js/classics-games.js"),"utf8");

class Element {
    constructor(){
        this.dataset={}; this.attrs={}; this.handlers={}; this.children=[];
        this.classes=new Set(); this.hidden=true; this.disabled=false; this.value="";
        this.text=""; this.textUpdates=0; this.style={setProperty(){}};
        this.classList={toggle:(c,on)=>on?this.classes.add(c):this.classes.delete(c)};
    }
    get textContent(){return this.text;}
    set textContent(value){this.text=value;this.textUpdates++;}
    setAttribute(k,v){this.attrs[k]=String(v);}
    addEventListener(k,f){this.handlers[k]=f;}
    append(...nodes){this.children.push(...nodes);}
    replaceChildren(...nodes){this.children=[...nodes];}
    querySelector(k){this.map??={};return this.map[k]??=new Element();}
    querySelectorAll(){return [];}
    click(){assert.equal(this.disabled,false);return this.handlers.click?.();}
}
const ok=state=>({ok:true,status:200,json:async()=>structuredClone(state)});
const reject=(status,message,state)=>({ok:false,status,json:async()=>({error:message,state})});
const offline=()=>new TypeError("Connexion interrompue (fixture)");
const lostBody=(status=200)=>({ok:status===200,status,json:async()=>{throw new TypeError("Corps de réponse interrompu (fixture)");}});
const flush=async()=>{for(let i=0;i<30;i++)await Promise.resolve();};

async function boot(game,initial){
    const root=new Element(),back=new Element(),queue=[ok(initial)],requests=[],timers=[];
    const error=root.querySelector(".classics-error");
    root.dataset={game,resume:initial.code,endpoint:"/api/classics/"+game,token:"fixture-csrf"};
    const modes=["online","local","solo"].map(mode=>{const b=new Element();b.dataset.mode=mode;return b;});
    root.querySelectorAll=selector=>selector===".classics-back"?[back]:selector==="[data-mode]"?modes:[];
    vm.runInNewContext(source,{
        document:{querySelector:()=>root,createElement:()=>new Element(),
                  createElementNS:()=>new Element(),hidden:false},
        window:{},URLSearchParams,location:{search:"?resume=1"},
        setTimeout:(callback,ms)=>{assert.equal(ms,1300);timers.push(callback);},
        fetch:async(url,options)=>{
            requests.push({url,method:options.method,body:options.body?JSON.parse(options.body):null});
            assert(queue.length,"unexpected request");
            const response=await queue.shift();
            if(response instanceof Error)throw response;
            return response;
        },
    });
    await flush();
    function cell(i){return root.querySelector(".classics-board").children.find(c=>Number(c.dataset.index)===i);}
    return {
        root,back,error,requests,modes,
        push(response){queue.push(response);},
        async move(move,response){
            queue.push(response);for(const index of move)cell(index).click();await flush();
        },
        async poll(response){
            assert.equal(timers.length,1);queue.push(response);await timers.shift()();await flush();
        },
        assertBoard(view){
            const cells=root.querySelector(".classics-board").children;
            assert.equal(cells.length,view.board.length);
            const enabled=new Set(view.legal.map(m=>m[0]));
            for(const cell of cells){
                const i=Number(cell.dataset.index),piece=view.board[i];
                assert.equal(cell.children[0]?.dataset.motionKey||"",piece?String(piece):"");
                assert.equal(cell.disabled,!enabled.has(i));
                assert(!cell.classes.has("selected")&&!cell.classes.has("target"));
            }
            assert(root.querySelector(".classics-status").textContent.includes(view.players[view.turn-1]));
        },
        assertPosts(count,expected){
            const posts=requests.filter(r=>r.method==="POST");
            assert.equal(posts.length,count);
            if(expected)assert.deepEqual(posts[0].body,expected);
        },
    };
}

async function run(game,{initial,accepted,afterOpponent,move}){
    const expected={action:"move",code:initial.code,revision:initial.revision,move};
    // A genuinely newer authoritative revision resolves a lost move response.
    let p=await boot(game,initial);
    await p.move(move,offline());
    assert.equal(p.error.hidden,false);p.assertBoard(initial);
    await p.poll(ok(accepted));
    p.assertBoard(accepted);assert.equal(p.error.hidden,true);assert.equal(p.error.textContent,"");
    await p.poll(ok(afterOpponent));p.assertBoard(afterOpponent);
    p.assertPosts(1,expected);

    // Headers received but body lost or structurally incomplete: preserve
    // the actual room/board until an authoritative poll succeeds.
    for(const broken of [lostBody(),ok({}),ok({...accepted,players:undefined}),ok({...accepted,board:[]})]){
        p=await boot(game,initial);
        await p.move(move,broken);
        p.assertBoard(initial);assert.match(p.error.textContent,/Réponse du coup non reçue/);
        await p.poll(ok(initial));p.assertBoard(initial);assert.match(p.error.textContent,/Coup non confirmé/);
        await p.poll(ok(accepted));p.assertBoard(accepted);assert.equal(p.error.hidden,true);
        p.back.click();p.push(ok(accepted));await p.root.querySelector(".classics-resume").click();await flush();
        p.assertBoard(accepted);assert.equal(p.error.hidden,true);
        assert.equal(p.requests.at(-1).url,"/api/classics/"+game+"?code="+initial.code);
        p.assertPosts(1,expected);
    }
    // An unreadable explicit HTTP refusal remains a refusal, not uncertainty.
    p=await boot(game,initial);
    await p.move(move,lostBody(429));p.assertBoard(initial);
    assert.match(p.error.textContent,/Trop de tentatives/);
    await p.poll(ok(initial));assert.match(p.error.textContent,/Trop de tentatives/);p.assertPosts(1,expected);

    // Interrupted polling is still a real active error, even after the POST
    // fails. A successful but unchanged or stale revision cannot confirm it.
    p=await boot(game,initial);
    await p.move(move,offline());
    assert.match(p.error.textContent,/Réponse du coup non reçue/);
    await p.poll(offline());assert.equal(p.error.hidden,false);
    await p.poll(offline());assert.match(p.error.textContent,/Connexion interrompue/);
    await p.poll(offline());assert.equal(p.error.hidden,false);
    await p.poll(ok(initial));assert.match(p.error.textContent,/Coup non confirmé/);
    const writes=p.error.textUpdates;
    await p.poll(ok(initial));assert.equal(p.error.textUpdates,writes,"do not reannounce identical text");
    await p.poll(ok({...initial,revision:initial.revision-1}));
    assert.match(p.error.textContent,/Coup non confirmé/);p.assertBoard(initial);
    await p.poll(ok(accepted));assert.equal(p.error.hidden,true);p.assertBoard(accepted);
    p.assertPosts(1,expected);

    // A definite HTTP rejection is not a lost-response message. A successful
    // read, even at a newer revision, cannot imply the rejected move succeeded.
    p=await boot(game,initial);
    await p.move(move,reject(403,"Action refusée (fixture)"));
    assert.equal(p.error.textContent,"Action refusée (fixture)");
    await p.poll(ok(initial));assert.equal(p.error.textContent,"Action refusée (fixture)");
    await p.poll(offline());await p.poll(offline());
    assert.match(p.error.textContent,/Connexion interrompue/);
    await p.poll(ok(accepted));assert.equal(p.error.textContent,"Action refusée (fixture)");
    p.assertBoard(accepted);p.assertPosts(1,expected);

    // A revision conflict may itself include authoritative state; its
    // explicit refusal must not be reclassified as a network loss.
    p=await boot(game,initial);
    await p.move(move,reject(409,"Partie actualisée (fixture)",accepted));
    p.assertBoard(accepted);assert.equal(p.error.textContent,"Partie actualisée (fixture)");
    await p.poll(ok(accepted));assert.equal(p.error.textContent,"Partie actualisée (fixture)");
    p.assertPosts(1,expected);

    // Poll-only failures are cleared only after an authoritative success.
    p=await boot(game,initial);
    await p.poll(offline());await p.poll(offline());
    assert.equal(p.error.hidden,false);
    await p.poll(ok({...initial,revision:initial.revision-1}));assert.equal(p.error.hidden,false);
    await p.poll(ok(initial));assert.equal(p.error.hidden,true);p.assertPosts(0);

    // An in-flight poll started before the user acts cannot replace the
    // mutation notice; a fresh poll can confirm the new authoritative state.
    p=await boot(game,initial);
    let resolve;
    const delayed=new Promise(r=>resolve=r);
    const oldPoll=p.poll(delayed);await flush();
    await p.move(move,offline());const uncertain=p.error.textContent;
    resolve(ok(initial));await oldPoll;assert.equal(p.error.textContent,uncertain);
    await p.poll(ok(accepted));assert.equal(p.error.hidden,true);p.assertPosts(1,expected);

    // Ignore unrelated or malformed snapshots without consuming the notice.
    p=await boot(game,initial);
    await p.move(move,offline());
    const pending=p.error.textContent;
    for(const invalid of [
        {...accepted,code:"54321"}, {...accepted,game:game==="dames"?"echecs":"dames"},
        ...[9,10.5,"11",Number.MAX_SAFE_INTEGER+1,null,undefined].map(revision=>({...accepted,revision})),
        {...accepted,players:undefined}, {...accepted,board:[]}, null
    ]){
        await p.poll(ok(invalid));
        p.assertBoard(initial);assert.equal(p.error.textContent,pending);
    }
    await p.poll(ok(accepted));p.assertBoard(accepted);
    assert.equal(p.error.hidden,true);p.assertPosts(1,expected);

    // A previous poll cannot render after a newer action, even in the same room.
    p=await boot(game,initial);
    const previous=p.poll(new Promise(r=>resolve=r));await flush();
    await p.move(move,offline());
    resolve(ok(accepted));await previous;p.assertBoard(initial);
    await p.poll(ok(accepted));p.assertBoard(accepted);p.assertPosts(1,expected);

    p=await boot(game,initial);
    await p.poll(reject(409,"Conflit",{...accepted,code:"54321"}));
    p.assertBoard(initial);p.assertPosts(0);

    // Navigation resets notice history, but does not send another mutation.
    p=await boot(game,initial);
    await p.move(move,offline());p.back.click();assert.equal(p.error.hidden,true);
    p.push(ok(accepted));await p.root.querySelector(".classics-resume").click();await flush();
    assert.equal(p.error.hidden,true);p.assertBoard(accepted);p.assertPosts(1,expected);
    // Actual create/join handlers still accept normal server shapes, including
    // a one-player online lobby and a 32-character local/solo room identifier.
    p=await boot(game,initial);p.back.click();
    const lobby={...initial,code:"54321",ready:false,players:[initial.players[0]],legal:[],claim_moves:[]};
    p.push(ok(lobby));await p.modes[0].click();await flush();
    assert.equal(p.root.querySelector(".classics-lobby").hidden,false);
    assert.equal(p.root.querySelector(".classics-room-code").textContent,lobby.code);
    p.back.click();p.root.querySelector("#classics-code").value=lobby.code;
    const joined={...initial,code:lobby.code};
    p.push(ok(joined));p.root.querySelector(".classics-join").handlers.submit({preventDefault(){}});await flush();
    p.assertBoard(joined);assert.equal(p.error.hidden,true);
    for(const [i,mode] of [[1,"local"],[2,"solo"]]){
        p.back.click();const view={...initial,mode,code:"a".repeat(32)};
        p.push(ok(view));await p.modes[i].click();await flush();p.assertBoard(view);assert.equal(p.error.hidden,true);
    }
    console.log(game+": récupération, réponse non confirmée, erreurs actives/HTTP, poll ancien et navigation OK");
}
(async()=>{for(const [game,fixture] of Object.entries(fixtures))await run(game,fixture);})()
    .catch(error=>{console.error(error);process.exitCode=1;});
