(function(){
"use strict";
const R=globalThis.ReliefsRules, $=id=>document.getElementById(id);
const level=$("level"),board=$("board"),legend=$("legend"),info=$("info"),count=$("progress"),bar=$("progress-bar"),check=$("check"),next=$("next"),hint=$("hint"),undo=$("undo"),reset=$("reset");
let current=0,state=[],history=[],selected=1,won=false,cells=[],tiles=[],rowClue=[],colClue=[];
const model=()=>R.levels[current];
function message(text,kind=""){info.textContent=text;info.dataset.outcome=kind;}
function create(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function clue(sum,max,label){const e=create("div","projection");e.append(create("strong","sum","Σ"+sum),create("small","maximum","↑"+max));e.setAttribute("aria-label",`${label}, cible total ${sum}, hauteur maximale ${max}`);return e;}
function build(){
 const l=model();board.replaceChildren();legend.replaceChildren();board.dataset.cols=String(l.cols);cells=[];tiles=[];rowClue=[];colClue=[];
 board.append(create("span","projection-corner","Σ ↑"));
 for(let c=0;c<l.cols;c++){const e=clue(l.colSums[c],l.colMax[c],"Colonne "+(c+1));colClue.push(e);board.append(e);}
 for(let r=0;r<l.rows;r++){const e=clue(l.rowSums[r],l.rowMax[r],"Ligne "+(r+1));rowClue.push(e);board.append(e);
  for(let c=0;c<l.cols;c++){const i=r*l.cols+c,b=create("button","cell");b.type="button";b.dataset.index=String(i);b.append(create("strong","height","?"),create("small","cubes","·"));b.addEventListener("click",()=>choose(i));cells.push(b);board.append(b);}
 }
 for(const v of [0,1,2,3,-1]){const b=create("button","tool",v<0?"Effacer":String(v));b.type="button";b.dataset.value=String(v);b.setAttribute("aria-label",v<0?"Effacer la hauteur":"Hauteur "+v);b.addEventListener("click",()=>{if(won)return;selected=v;message(v<0?"Touche une case à effacer.":"Choisis une case de hauteur "+v+".");render();});tiles.push(b);legend.append(b);}
}
function render(){
 const l=model(),e=R.evaluate(l,state);
 tiles.forEach(b=>{b.setAttribute("aria-pressed",String(Number(b.dataset.value)===selected));b.setAttribute("aria-disabled",String(won));});
 cells.forEach((b,i)=>{const v=state[i],fixed=l.fixed[i]>=0;b.dataset.height=String(v);b.dataset.fixed=String(fixed);b.children[0].textContent=v<0?"?":String(v);b.children[1].textContent=fixed?"FIXE":v<0?"·":v===0?"SOL":"▮".repeat(v);b.setAttribute("aria-disabled",String(won||fixed));b.setAttribute("aria-label",`Ligne ${Math.floor(i/l.cols)+1}, colonne ${i%l.cols+1}, ${v<0?"hauteur inconnue":"hauteur "+v}${fixed?", indice fixe":""}`);});
 function mark(item,q,sum,max,label){item.dataset.status=q.match?"match":q.over?"over":"pending";item.children[0].textContent=(q.match?"✓ ":q.over?"! ":"")+"Σ"+sum;item.children[1].textContent="↑"+max;item.setAttribute("aria-label",`${label}, cible somme ${sum}, max ${max}, total actuel ${q.sum}, max actuel ${q.max}, ${q.match?"conforme":q.over?"à corriger":"incomplet"}`);}
 rowClue.forEach((b,i)=>mark(b,e.rows[i],l.rowSums[i],l.rowMax[i],"Ligne "+(i+1)));colClue.forEach((b,i)=>mark(b,e.cols[i],l.colSums[i],l.colMax[i],"Colonne "+(i+1)));
 count.textContent=`${e.count} / ${l.rows+l.cols}`;bar.max=l.rows+l.cols;bar.value=e.count;next.hidden=!won||current===R.levels.length-1;check.disabled=won;hint.disabled=won;undo.disabled=!history.length;
}
function choose(i){
 if(won)return;
 const q=R.assign(model(),state,i,selected);if(!q.ok){message(q.reason,"invalid");return;}
 history.push(state.slice());state=q.cells;message(selected<0?"Hauteur effacée.":"Hauteur "+selected+" posée.");render();
}
function load(i,focus=false){current=i;level.value=String(i);state=R.fresh(model());history=[];selected=1;won=false;build();message("Reconstitue les hauteurs du relief.");render();if(focus)level.focus();}
function validate(){
 if(won)return;
 const e=R.evaluate(model(),state);if(!e.won){message("Relief incomplet ou projection incorrecte. Le repère ! indique une ligne ou colonne à revoir.","invalid");render();return;}
 won=true;message(current===R.levels.length-1?"Tous les reliefs sont reconstitués !":"Relief reconstitué !","won");render();(next.hidden?reset:next).focus();
}
function takeBack(){if(!history.length)return false;const wasWon=won,fromUndo=document.activeElement===undo;state=history.pop();won=false;message("Dernier changement annulé.");render();if(wasWon||(fromUndo&&undo.disabled))check.focus();return true;}
level.addEventListener("change",()=>{const n=Number(level.value);if(Number.isInteger(n)&&n>=0&&n<R.levels.length)load(n);});
check.addEventListener("click",validate);undo.addEventListener("click",takeBack);next.addEventListener("click",()=>{if(won&&current<R.levels.length-1)load(current+1,true);});reset.addEventListener("click",()=>load(current,true));
hint.addEventListener("click",()=>{if(won)return;const l=model(),h=R.hint(l,state);if(h.undo){message("Tes hauteurs ne peuvent pas satisfaire toutes les projections. Annule ou efface une case.","invalid");return;}if(h.at===null){message("Toutes les hauteurs sont placées. Valide le relief.");return;}message(`Essaie hauteur ${h.value}, ligne ${Math.floor(h.at/l.cols)+1}, colonne ${h.at%l.cols+1}.`);});
document.addEventListener("keydown",event=>{const target=event.target;if(!(event.ctrlKey||event.metaKey)||event.shiftKey||event.altKey||String(event.key).toLowerCase()!=="z"||/^(SELECT|INPUT|TEXTAREA|A|SUMMARY)$/.test(target?.tagName||"")||target?.isContentEditable)return;if(takeBack())event.preventDefault();});
R.levels.forEach((l,i)=>{const opt=create("option","",`${i+1}. ${l.title}`);opt.value=String(i);level.append(opt);});load(0);
})();
