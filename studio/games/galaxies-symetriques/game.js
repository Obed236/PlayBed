(function(){
"use strict";
const R=globalThis.GalaxiesRules, $=id=>document.getElementById(id);
const level=$("level"),board=$("board"),legend=$("legend"),info=$("info"),count=$("progress"),bar=$("progress-bar"),check=$("check"),next=$("next"),hint=$("hint"),undo=$("undo"),reset=$("reset");
const labels="ABCDEFGHIJKLMNOPQRSTUVWXYZ";let current=0,state=[],history=[],selected=0,won=false,cells=[],tiles=[];
const model=()=>R.levels[current];
function message(text,kind=""){info.textContent=text;info.dataset.outcome=kind;}
function create(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function build(){
 const l=model();board.replaceChildren();legend.replaceChildren();board.dataset.cols=String(l.cols);cells=[];tiles=[];
 for(let i=0;i<l.rows*l.cols;i++){const b=create("button","cell");b.type="button";b.dataset.index=String(i);b.append(create("strong","region","?"),create("small","anchor",""));b.addEventListener("click",()=>choose(i));cells.push(b);board.append(b);}
 l.centers.forEach(([y,x],k)=>{const b=create("button","region-tool",labels[k]);b.type="button";b.dataset.region=String(k);b.setAttribute("aria-label",`Galaxie ${labels[k]}, centre ligne ${(y/2+1).toString().replace(".",",")}, colonne ${(x/2+1).toString().replace(".",",")}`);b.addEventListener("click",()=>{if(won)return;selected=k;message("Galaxie "+labels[k]+" sélectionnée. Choisis une case.");render();});tiles.push(b);legend.append(b);});
}
function render(){
 const l=model(),base=R.fresh(l),e=R.evaluate(l,state);
 tiles.forEach((b,k)=>{b.setAttribute("aria-pressed",String(k===selected));b.setAttribute("aria-disabled",String(won));b.dataset.connected=String(e.connected[k]);b.textContent=labels[k]+(e.connected[k]?"":" !");const [y,x]=l.centers[k];b.setAttribute("aria-label",`Galaxie ${labels[k]}, centre ligne ${(y/2+1).toString().replace(".",",")}, colonne ${(x/2+1).toString().replace(".",",")}, ${e.connected[k]?"connexe":"non connexe"}`);});
 cells.forEach((b,i)=>{const k=state[i],fixed=base[i]>=0;b.dataset.region=k<0?"none":String(k);b.dataset.fixed=String(fixed);b.setAttribute("aria-pressed",String(k===selected));b.setAttribute("aria-disabled",String(won||fixed));b.children[0].textContent=k<0?"?":labels[k];b.children[1].textContent=fixed?"●":k<0?"·":"↔";b.setAttribute("aria-label",`Ligne ${Math.floor(i/l.cols)+1}, colonne ${i%l.cols+1}, ${k<0?"non attribuée":"galaxie "+labels[k]}${fixed?", ancrage fixe":""}`);});
 count.textContent=`${e.count} / ${state.length}`;bar.max=state.length;bar.value=e.count;next.hidden=!won||current===R.levels.length-1;check.disabled=won;hint.disabled=won;undo.disabled=!history.length;
}
function choose(i){
 if(won)return;
 const q=R.assign(model(),state,selected,i);if(!q.ok){message(q.reason,"invalid");return;}
 history.push(state.slice());state=q.cells;message(state[i]<0?"Cases retirées de la galaxie.":"Cases attribuées à la galaxie "+labels[selected]+".");render();
}
function load(i,focus=false){current=i;level.value=String(i);state=R.fresh(model());history=[];selected=0;won=false;build();message("Attribue les cases à leurs galaxies symétriques.");render();if(focus)level.focus();}
function validate(){
 if(won)return;
 const e=R.evaluate(model(),state);if(!e.won){message(e.count<state.length?"Carte incomplète : attribue toutes les cases.":"Une galaxie n'est pas connexe : relie ses cases horizontalement ou verticalement.","invalid");render();return;}
 won=true;message(current===R.levels.length-1?"Toutes les cartes galactiques sont complètes !":"Carte galactique complète !","won");render();(next.hidden?reset:next).focus();
}
function takeBack(){if(!history.length)return false;const wasWon=won,fromUndo=document.activeElement===undo;state=history.pop();won=false;message("Dernier changement annulé.");render();if(wasWon||(fromUndo&&undo.disabled))check.focus();return true;}
level.addEventListener("change",()=>{const n=Number(level.value);if(Number.isInteger(n)&&n>=0&&n<R.levels.length)load(n);});
check.addEventListener("click",validate);undo.addEventListener("click",takeBack);next.addEventListener("click",()=>{if(won&&current<R.levels.length-1)load(current+1,true);});reset.addEventListener("click",()=>load(current,true));
hint.addEventListener("click",()=>{if(won)return;const l=model(),h=R.hint(l,state);if(h.undo){message("Cette répartition bloque la carte. Retire une paire ou annule un changement.","invalid");return;}if(h.at===null){message("Toutes les cases sont attribuées. Valide la carte.");return;}message(`Essaie la galaxie ${labels[h.region]}, ligne ${Math.floor(h.at/l.cols)+1}, colonne ${h.at%l.cols+1}.`);});
document.addEventListener("keydown",event=>{const target=event.target;if(!(event.ctrlKey||event.metaKey)||event.shiftKey||event.altKey||String(event.key).toLowerCase()!=="z"||/^(SELECT|INPUT|TEXTAREA|A|SUMMARY)$/.test(target?.tagName||"")||target?.isContentEditable)return;if(takeBack())event.preventDefault();});
R.levels.forEach((l,i)=>{const opt=create("option","",`${i+1}. ${l.title}`);opt.value=String(i);level.append(opt);});load(0);
})();
