'use strict';
const assert=require('node:assert/strict');
const {test}=require('node:test');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.join(__dirname,'../studio/games/point-de-fuite');
const R=require(path.join(root,'rules.js'));
test('six décors distincts, huit segments tronqués convergeant vers le point attendu',()=>{
  assert.equal(R.levels.length,6);
  assert.equal(new Set(R.levels.map(l=>l.target.join(','))).size,6);
  for(const l of R.levels){
    assert(l.target[0]>0&&l.target[0]<R.W&&l.target[1]>0&&l.target[1]<R.H);
    const segments=R.segments(l);assert.equal(segments.length,8);
    for(const s of segments){
      const cross=(s.to[0]-s.from[0])*(l.target[1]-s.from[1])-(s.to[1]-s.from[1])*(l.target[0]-s.from[0]);
      assert(Math.abs(cross)<1e-8);
      assert(Math.hypot(s.to[0]-l.target[0],s.to[1]-l.target[1])>60);
    }
    assert.equal(R.evaluate(l,l.target).score,100);
    assert(R.evaluate(l,[l.target[0]+25,l.target[1]]).score>R.evaluate(l,[l.target[0]+50,l.target[1]]).score);
    assert.equal(R.evaluate(l,[0,0]).score,0);
  }
  assert(R.levels.every((l,i)=>i===0||l.reach<R.levels[i-1].reach));
});
test('repère borné, validation unique, six décors, total et remise à zéro',()=>{
  let s=R.initial();
  assert.equal(R.next(s),s);
  s=R.move(s,-200,999);assert.deepEqual(s.marker,[0,R.H]);
  assert.deepEqual(R.point(NaN,Infinity),[R.W/2,R.H/2]);
  for(let i=0;i<6;i++){
    s=R.move(s,...R.levels[i].target);
    s=R.submit(s);assert.equal(s.results.length,i+1);assert.equal(R.submit(s),s);
    assert.equal(R.move(s,0,0),s);assert.equal(R.total(s),(i+1)*100);
    s=R.next(s);
  }
  assert(s.finished);assert.equal(R.next(s),s);assert.equal(R.total(s),600);
  assert.equal(R.total(R.initial()),0);
});
test('manifeste scellé et interface autonome',()=>{
  const m=JSON.parse(fs.readFileSync(path.join(root,'manifest.json')));
  assert.equal(m.design_id,'perspective-convergence-segments-tronques');
  assert.deepEqual(Object.keys(m.files).sort(),['game.js','index.html','rules.js','style.css']);
  for(const [name,hash] of Object.entries(m.files))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(root,name))).digest('hex'),hash);
  const html=fs.readFileSync(path.join(root,'index.html'),'utf8'),css=fs.readFileSync(path.join(root,'style.css'),'utf8');
  for(const marker of ['role="status"','aria-live="polite"','tabindex="0"','<details>','Content-Security-Policy'])assert(html.includes(marker));
  for(const marker of ['min-height:44px',':focus-visible','#f4f4f1','#151619','#ffcf39','data-theme=light','data-theme=dark'])assert(css.includes(marker));
});
test('DOM simulé : clic/toucher, clavier, focus, six validations et rejeu',()=>{
  const vm=require('node:vm');
  const ids=new Map(),paint=new Proxy({}, {get(target,key){if(key==='createLinearGradient')return ()=>({addColorStop(){}});return target[key]||(()=>{});}});
  class Element{
    constructor(){this.handlers={};this.hidden=false;this.textContent='';this.attrs={};}
    addEventListener(k,f){this.handlers[k]=f;}
    setAttribute(k,v){this.attrs[k]=String(v);}
    getContext(){return paint;}
    getBoundingClientRect(){return {left:20,top:40,width:320,height:210};}
    focus(){doc.activeElement=this;}
    emit(k,e={}){this.handlers[k]?.({preventDefault(){},button:0,...e});}
  }
  const get=id=>{if(!ids.has(id))ids.set(id,new Element());return ids.get(id);};
  const doc={getElementById:get};
  vm.runInNewContext(fs.readFileSync(path.join(root,'game.js'),'utf8'),{window:{PointDeFuite:R},document:doc});
  const scene=get('scene');
  scene.emit('keydown',{key:'ArrowRight',shiftKey:true});assert.equal(get('position').textContent,'53 % · 50 %');
  scene.emit('keydown',{key:'ArrowLeft',ctrlKey:true});assert.equal(get('position').textContent,'53 % · 50 %');
  for(const [i,l] of R.levels.entries()){
    scene.emit('pointerdown',{clientX:20+l.target[0]/2,clientY:40+l.target[1]/2,pointerType:i%2?'touch':'mouse'});
    get('validate').emit('click');assert(get('validate').hidden);assert.equal(doc.activeElement,get('next'));
    assert.equal(get('score').textContent,(i+1)*100+' / 600');
    scene.emit('pointerdown',{clientX:20,clientY:40});
    get('validate').emit('click');assert.equal(get('score').textContent,(i+1)*100+' / 600');
    get('next').emit('click');assert.equal(doc.activeElement,get(i===5?'restart':'scene'));
  }
  assert(get('next').hidden);assert.match(get('status').textContent,/600 \/ 600/);
  get('restart').emit('click');assert.equal(get('score').textContent,'0 / 600');assert.equal(doc.activeElement,scene);
  // From the reset centre, use only keyboard events, with coarse then precise 1-unit movements.
  for(const [i,l] of R.levels.entries()){
    for(const [axis,negative,positive,centre] of [[0,'ArrowLeft','ArrowRight',R.W/2],[1,'ArrowUp','ArrowDown',R.H/2]]){
      const offset=l.target[axis]-centre,key=offset<0?negative:positive;
      for(let k=0;k<Math.floor(Math.abs(offset)/16);k++)scene.emit('keydown',{key,shiftKey:true});
      for(let k=0;k<Math.abs(offset)%16;k++)scene.emit('keydown',{key});
    }
    get('validate').emit('click');assert.equal(get('score').textContent,(i+1)*100+' / 600');
    get('next').emit('click');
  }
  assert.match(get('status').textContent,/600 \/ 600/);
});
