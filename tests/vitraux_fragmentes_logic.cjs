'use strict';
const assert=require('node:assert/strict'),{test}=require('node:test');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),vm=require('node:vm');
const root=path.join(__dirname,'../studio/games/vitraux-fragmentes');
const R=require(path.join(root,'rules.js'));
const solution=l=>l.choices.findIndex((_,i)=>R.compatible(l,i));
test('six motifs originaux, complémentarité, deux choix par fenêtre, solution unique sur 24 choix',()=>{
  assert.equal(R.levels.length,6);
  assert.deepEqual(R.levels.map(l=>l.size),[3,3,4,4,5,5]);
  for(const l of R.levels){
    assert.equal(l.choices.length,4);assert.equal(new Set(l.choices.map(c=>c.join(','))).size,4);
    for(const c of l.choices){assert.equal(c.length,l.size**2);assert(c.every(v=>Number.isInteger(v)&&v>=0&&v<R.symbols.length));}
    for(let i=0;i<l.size**2;i++)assert.notEqual(l.views[0][i]===null,l.views[1][i]===null);
    // Oracle indépendant : chaque case visible doit être identique ; pas de recours à la fonction matches.
    const candidates=l.views.map(v=>l.choices.map((c,i)=>c.every((s,j)=>v[j]===null||v[j]===s)?i:-1).filter(i=>i>=0));
    assert.deepEqual(candidates.map(a=>a.length),[2,2]);
    const both=candidates[0].filter(c=>candidates[1].includes(c));assert.equal(both.length,1);
    assert.equal(solution(l),both[0]);
  }
});
function permutations(a){return a.length===0?[[]]:a.flatMap((v,i)=>permutations(a.filter((_,k)=>k!==i)).map(p=>[v,...p]));}
test('144 ordres de choix : score exact, mauvaises réponses irréversibles, victoire unique',()=>{
  let paths=0;
  for(let i=0;i<6;i++)for(const order of permutations([0,1,2,3])){
    let s={...R.initial(()=>.999),index:i};const good=solution(R.levels[i]);
    assert.equal(R.submit(s),s);assert.equal(R.choose(s,-1),s);assert.equal(R.choose(s,4),s);
    for(const c of order){
      s=R.choose(s,c);s=R.submit(s);
      if(c===good){assert(s.won);assert.equal(R.score(s),100-order.indexOf(c)*25);assert.equal(R.submit(s),s);assert.equal(R.choose(s,0),s);break;}
      assert(s.rejected.includes(c));assert.equal(s.selected,null);assert.equal(R.choose(s,c),s);
    }
    paths++;
  }
  assert.equal(paths,144);
});
test('six niveaux et score maximal, rejeu, transitions verrouillées',()=>{
  let s=R.initial(()=>.999);assert.equal(R.next(s),s);
  for(let i=0;i<6;i++){s=R.submit(R.choose(s,solution(R.levels[i])));assert.equal(R.score(s),(i+1)*100);s=R.next(s);}
  assert(s.finished);assert.equal(R.next(s),s);assert.equal(R.score(R.initial(()=>.999)),0);
});
test('manifeste scellé, aucune ressource externe, contrat d’accessibilité',()=>{
  const m=JSON.parse(fs.readFileSync(path.join(root,'manifest.json')));
  assert.equal(m.design_id,'perception-deux-fenetres-motif-partiel-choix');
  assert.deepEqual(Object.keys(m.files).sort(),['game.js','index.html','rules.js','style.css']);
  for(const [name,hash] of Object.entries(m.files))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(root,name))).digest('hex'),hash);
  const html=fs.readFileSync(path.join(root,'index.html'),'utf8'),css=fs.readFileSync(path.join(root,'style.css'),'utf8');
  for(const v of ['role="status"','aria-live="polite"','aria-pressed="false"','role="img"','Content-Security-Policy'])assert(html.includes(v));
  for(const v of ['min-height:44px',':focus-visible','#f4f4f1','#151619','#ffcf39','data-theme=light','data-theme=dark'])assert(css.includes(v));
  assert(!/https?:\/\//.test(html));
});
test('DOM simulé : lecture des motifs, choix, rejet, focus, six victoires et rejeu',()=>{
  const ids=new Map();
  class El{
    constructor(){this.handlers={};this.dataset={};this.attrs={};this.children=[];this.parts={};this.hidden=false;this.disabled=false;this.textContent='';}
    setAttribute(k,v){this.attrs[k]=String(v);}
    addEventListener(k,f){this.handlers[k]=f;}
    replaceChildren(){this.children=[];}
    append(c){this.children.push(c);}
    querySelector(sel){return this.parts[sel]??(this.parts[sel]=new El());}
    click(){if(!this.disabled&&!this.hidden)this.handlers.click?.();}
    focus(){doc.activeElement=this;}
  }
  const get=id=>{if(!ids.has(id))ids.set(id,new El());return ids.get(id);};
  const cards=[0,1,2,3].map(i=>get('card'+i));
  const doc={getElementById:get,querySelectorAll:()=>cards,createElement:()=>new El()};
  let runs=0;
  vm.runInNewContext(fs.readFileSync(path.join(root,'game.js'),'utf8'),{window:{VitrauxFragmentes:{...R,initial:()=>{const r=runs++===0?.999:0;return R.initial(()=>r);}}},document:doc});
  for(const [i,l] of R.levels.entries()){
    const good=solution(l),bad=(good+1)%4;
    assert.equal(get('view-a').children.length,l.size**2);assert(get('view-a').attrs['aria-label'].includes('masqué'));
    assert.equal(get('view-a').children.filter(c=>c.dataset.symbol==='masked').length,l.views[0].filter(v=>v===null).length);
    assert(get('validate').disabled);cards[bad].click();assert.equal(cards[bad].attrs['aria-pressed'],'true');
    get('validate').click();assert(cards[bad].disabled);assert(get('validate').disabled);assert.notEqual(doc.activeElement,cards[bad]);
    cards[good].click();get('validate').click();assert.strictEqual(doc.activeElement,get('next'));assert.equal(get('score').textContent,(i+1)*75+' / 600');
    assert(cards.every(c=>c.disabled));get('next').click();assert.equal(doc.activeElement,get(i===5?'replay':'card0'));
  }
  assert.match(get('status').textContent,/450 \/ 600/);get('replay').click();assert.equal(get('score').textContent,'0 / 600');assert(cards.every(c=>!c.disabled));
  const order=R.initial(()=>0).orders[0],level=R.levels[0];
  cards.forEach((card,i)=>assert.deepEqual(card.querySelector('.pattern').children.map(c=>Number(c.dataset.symbol)),level.choices[order[i]]));
  cards[order.indexOf(solution(level))].click();get('validate').click();assert.equal(get('score').textContent,'100 / 600');
});

test('ordre mélangé à chaque partie : 24 permutations possibles, sans modifier la solution logique',()=>{
  const observed=new Set();
  for(let i=0;i<4;i++)for(let j=0;j<3;j++)for(let k=0;k<2;k++){
    const values=[(i+.5)/4,(j+.5)/3,(k+.5)/2];let n=0;
    const s=R.initial(()=>values[n++%3]);observed.add(s.orders[0].join(','));
    for(let level=0;level<6;level++){
      assert.deepEqual(s.orders[level].slice().sort(),[0,1,2,3]);
      const good=s.orders[level].indexOf(solution(R.levels[level]));
      const won=R.submit(R.choose({...s,index:level},good));assert(won.won);assert.equal(R.score(won),100);
    }
  }
  assert.equal(observed.size,24);
  assert.notDeepEqual(R.initial(()=>0).orders,R.initial(()=>.999).orders);
});
