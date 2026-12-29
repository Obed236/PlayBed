(function(){
"use strict";
const R=globalThis.EtoilesRules, $=id=>document.getElementById(id);
const level=$("level"),board=$("board"),legend=$("legend"),info=$("info"),count=$("progress"),bar=$("progress-bar"),check=$("check"),next=$("next"),hint=$("hint"),undo=$("undo"),reset=$("reset");
const labels="ABCDEFGHIJKLMNOPQRSTUVWXYZ";let current=0,stars=[],history=[],won=false,cells=[],sectors=[];
const model=()=>R.levels[current];
function message(text,kind=""){info.textContent=text;info.dataset.outcome=kind;}
function create(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function build(){
 const l=model(),n=l.size;board.replaceChildren();legend.replaceChildren();board.dataset.cols=String(n);cells=[];sectors=[];
 for(let i=0;i<n*n;i++){
  const r=R.row(l,i),c=R.col(l,i),region=l.regions[i],b=create("button","cell");b.type="button";b.dataset.index=String(i);b.dataset.region=String(region);
  b.dataset.north=String(r===0||l.regions[i-n]!==region);b.dataset.south=String(r===n-1||l.regions[i+n]!==region);b.dataset.west=String(c===0||l.regions[i-1]!==region);b.dataset.east=String(c===n-1||l.regions[i+1]!==region);
  b.append(create("small","region-letter",labels[region]),create("strong","star","·"));b.addEventListener("click",()=>choose(i));cells.push(b);board.append(b);
 }
 for(let i=0;i<n;i++){const t=create("span","sector",labels[i]+" · vide");t.dataset.region=String(i);sectors.push(t);legend.append(t);}
}
function render(){
 const l=model();cells.forEach((b,i)=>{const placed=stars.includes(i);b.dataset.star=String(placed);b.setAttribute("aria-pressed",String(placed));b.setAttribute("aria-disabled",String(won));b.children[1].textContent=placed?"★":"·";b.setAttribute("aria-label",`Ligne ${R.row(l,i)+1}, colonne ${R.col(l,i)+1}, secteur ${labels[l.regions[i]]}, ${placed?"étoile posée":"case libre"}`);});
 const used=new Set(stars.map(i=>l.regions[i]));sectors.forEach((t,i)=>{t.dataset.used=String(used.has(i));t.textContent=labels[i]+(used.has(i)?" · ✓":" · vide");});
 count.textContent=`${stars.length} / ${l.size}`;bar.max=l.size;bar.value=stars.length;next.hidden=!won||current===R.levels.length-1;check.disabled=won;hint.disabled=won;undo.disabled=!history.length;
}
function choose(i){
 if(won)return;
 const q=R.toggle(model(),stars,i);if(!q.ok){message(q.reason,"invalid");return;}
 history.push(stars.slice());stars=q.stars;message(stars.includes(i)?"Étoile posée.":"Étoile retirée.");render();
}
function load(i,focus=false){
 current=i;level.value=String(i);stars=[];history=[];won=false;build();message("Place une étoile par secteur, ligne et colonne.");render();if(focus)level.focus();
}
function validate(){
 if(won)return;
 if(!R.complete(model(),stars)){message("La carte est incomplète. Chaque ligne, colonne et secteur doit contenir une étoile.","invalid");render();return;}
 won=true;message(current===R.levels.length-1?"Tous les ciels sont complets !":"Ciel complet !","won");render();(next.hidden?reset:next).focus();
}
function takeBack(){
 if(!history.length)return false;
 const wasWon=won,fromUndo=document.activeElement===undo;stars=history.pop();won=false;message("Dernier changement annulé.");render();if(wasWon||(fromUndo&&undo.disabled))check.focus();return true;
}
level.addEventListener("change",()=>{const n=Number(level.value);if(Number.isInteger(n)&&n>=0&&n<R.levels.length)load(n);});
check.addEventListener("click",validate);undo.addEventListener("click",takeBack);next.addEventListener("click",()=>{if(won&&current<R.levels.length-1)load(current+1,true);});reset.addEventListener("click",()=>load(current,true));
hint.addEventListener("click",()=>{
 if(won)return;
 const l=model(),q=R.hint(l,stars);
 if(q.undo){message("Cette disposition bloque. Retire une étoile ou annule un changement.","invalid");return;}
 if(q.cell===null){message("Toutes les étoiles sont posées. Valide la carte.");return;}
 message(`Essaie ligne ${R.row(l,q.cell)+1}, colonne ${R.col(l,q.cell)+1}, secteur ${labels[l.regions[q.cell]]}.`);
});
document.addEventListener("keydown",event=>{const target=event.target;if(!(event.ctrlKey||event.metaKey)||event.shiftKey||event.altKey||String(event.key).toLowerCase()!=="z"||/^(SELECT|INPUT|TEXTAREA|A|SUMMARY)$/.test(target?.tagName||"")||target?.isContentEditable)return;if(takeBack())event.preventDefault();});
R.levels.forEach((l,i)=>{const opt=create("option","",`${i+1}. ${l.title}`);opt.value=String(i);level.append(opt);});load(0);
})();
