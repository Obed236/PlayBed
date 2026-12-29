(function(root){
"use strict";
const levels=[{"title":"Premières galaxies","rows":3,"cols":4,"centers":[[2,1],[2,5],[4,4],[0,6]]},{"title":"Nébuleuse carrée","rows":4,"cols":4,"centers":[[0,6],[4,0],[2,1],[6,1],[5,5],[1,4]]},{"title":"Voie lactée","rows":4,"cols":5,"centers":[[6,8],[1,6],[4,2],[4,7],[0,2],[6,0]]},{"title":"Constellation lointaine","rows":5,"cols":5,"centers":[[7,2],[2,1],[8,0],[2,5],[0,7],[5,8],[6,5]]},{"title":"Galaxies en chaîne","rows":4,"cols":6,"centers":[[3,8],[1,0],[4,0],[6,7],[6,0],[2,3],[0,7],[5,2]]},{"title":"Grand ciel partagé","rows":5,"cols":6,"centers":[[2,4],[1,10],[4,2],[2,7],[0,3],[5,8],[8,4],[6,10],[8,9],[7,0]]}];
const integer=(l,i)=>Number.isInteger(i)&&i>=0&&i<l.rows*l.cols;
function neighbors(l,i){const r=Math.floor(i/l.cols),c=i%l.cols;return [[r-1,c],[r+1,c],[r,c-1],[r,c+1]].filter(([y,x])=>y>=0&&x>=0&&y<l.rows&&x<l.cols).map(([y,x])=>y*l.cols+x);}
function anchors(l,k){const [y,x]=l.centers[k],a=[];for(let dy=0;dy<=y%2;dy++)for(let dx=0;dx<=x%2;dx++)a.push((Math.floor(y/2)+dy)*l.cols+Math.floor(x/2)+dx);return a;}
function mirror(l,k,i){if(!integer(l,i)||!Number.isInteger(k)||k<0||k>=l.centers.length)return -1;const [y,x]=l.centers[k],r=y-Math.floor(i/l.cols),c=x-i%l.cols;return r>=0&&c>=0&&r<l.rows&&c<l.cols?r*l.cols+c:-1;}
function fresh(l){const a=Array(l.rows*l.cols).fill(-1);l.centers.forEach((_,k)=>anchors(l,k).forEach(i=>{a[i]=k;}));return a;}
function valid(l,cells){
 return Array.isArray(cells)&&cells.length===l.rows*l.cols&&Object.keys(cells).length===cells.length&&cells.every((v,i)=>Number.isInteger(v)&&v>=-1&&v<l.centers.length&&(v<0||cells[mirror(l,v,i)]===v))&&l.centers.every((_,k)=>anchors(l,k).every(i=>cells[i]===k));
}
function assign(l,cells,k,at){
 if(!valid(l,cells)||!integer(l,at)||!Number.isInteger(k)||k<0||k>=l.centers.length)return {ok:false,reason:"Case ou galaxie inconnue.",cells};
 const other=mirror(l,k,at);if(other<0)return {ok:false,reason:"La case symétrique est hors de la carte.",cells};
 const pair=[...new Set([at,other])],base=fresh(l);
 if(pair.some(i=>base[i]>=0))return {ok:false,reason:"Les cases du centre sont fixes.",cells};
 if(pair.some(i=>cells[i]>=0&&cells[i]!==k))return {ok:false,reason:"Une des deux cases appartient déjà à une autre galaxie.",cells};
 const out=cells.slice(),value=cells[at]===k?-1:k;pair.forEach(i=>out[i]=value);return {ok:true,cells:out};
}
function connected(l,group){
 if(!group.length)return false;
 const set=new Set(group),seen=new Set([group[0]]),todo=[group[0]];
 while(todo.length){for(const i of neighbors(l,todo.pop()))if(set.has(i)&&!seen.has(i)){seen.add(i);todo.push(i);}}
 return seen.size===set.size;
}
function evaluate(l,cells){
 if(!valid(l,cells))return {count:0,connected:[],won:false};
 const groups=l.centers.map((_,k)=>cells.map((v,i)=>v===k?i:-1).filter(i=>i>=0)),checks=groups.map(g=>connected(l,g)),count=cells.filter(v=>v>=0).length;
 return {count,connected:checks,won:count===cells.length&&checks.every(Boolean)};
}
function solve(l,cells=fresh(l),limit=2){
 if(!valid(l,cells))return [];
 const n=l.rows*l.cols,allMask=(1<<n)-1,opts=[];
 for(let k=0;k<l.centers.length;k++){
  const required=cells.map((v,i)=>v===k?i:-1).filter(i=>i>=0),seen=new Set(required),pairMasks=[],base=required.reduce((v,i)=>v|(1<<i),0);
  for(let i=0;i<n;i++){
   if(seen.has(i)||cells[i]>=0)continue;const j=mirror(l,k,i);if(j<0||cells[j]>=0)continue;seen.add(i);seen.add(j);pairMasks.push((1<<i)|(1<<j));
  }
  const options=[];
  for(let bits=0;bits<(1<<pairMasks.length);bits++){
   let mask=base;for(let v=0;v<pairMasks.length;v++)if(bits&(1<<v))mask|=pairMasks[v];
   const group=Array.from({length:n},(_,i)=>i).filter(i=>mask&(1<<i));if(connected(l,group))options.push(mask);
  }
  opts.push(options);
 }
 const order=opts.map((_,i)=>i).sort((a,b)=>opts[a].length-opts[b].length),out=[];
 function visit(t,used,regions){if(out.length>=limit)return;if(t===order.length){if(used===allMask){const a=Array(n).fill(-1);regions.forEach((mask,k)=>{for(let i=0;i<n;i++)if(mask&(1<<i))a[i]=k;});if(evaluate(l,a).won)out.push(a);}return;}
  const k=order[t];for(const mask of opts[k])if(!(mask&used)){regions[k]=mask;visit(t+1,used|mask,regions);}
 }
 visit(0,0,Array(l.centers.length).fill(0));return out;
}
function hint(l,cells){const s=solve(l,cells,1)[0];if(!s)return {undo:true};const at=cells.indexOf(-1);return {at:at<0?null:at,region:at<0?null:s[at]};}
const api={levels,neighbors,anchors,mirror,fresh,valid,assign,connected,evaluate,solve,hint};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.GalaxiesRules=api;
})(typeof globalThis!=="undefined"?globalThis:this);
