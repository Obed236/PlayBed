(function(root){
"use strict";
const levels=[{"title":"Petit relief","rows":2,"cols":3,"rowSums":[5,5],"rowMax":[3,2],"colSums":[5,1,4],"colMax":[3,1,2],"fixed":[-1,-1,-1,-1,-1,-1]},{"title":"Terrasse des cubes","rows":3,"cols":3,"rowSums":[6,2,2],"rowMax":[3,1,2],"colSums":[4,3,3],"colMax":[2,3,2],"fixed":[-1,-1,-1,-1,-1,1,-1,-1,-1]},{"title":"Deux horizons","rows":3,"cols":4,"rowSums":[7,2,5],"rowMax":[3,2,3],"colSums":[1,4,6,3],"colMax":[1,3,3,3],"fixed":[-1,3,-1,-1,-1,-1,2,-1,0,-1,-1,-1]},{"title":"Îlots de hauteur","rows":4,"cols":4,"rowSums":[4,4,9,5],"rowMax":[3,3,3,3],"colSums":[6,11,5,0],"colMax":[3,3,3,0],"fixed":[-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,3,-1,-1,-1]},{"title":"Silhouettes jumelles","rows":4,"cols":4,"rowSums":[2,9,3,2],"rowMax":[2,3,1,2],"colSums":[6,4,5,1],"colMax":[3,3,3,1],"fixed":[2,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1]},{"title":"Grand panorama","rows":4,"cols":5,"rowSums":[6,10,8,5],"rowMax":[2,3,3,3],"colSums":[8,3,4,6,8],"colMax":[2,3,2,3,3],"fixed":[-1,-1,-1,0,-1,-1,-1,-1,-1,3,-1,0,-1,2,-1,-1,-1,-1,3,-1]}];
const integer=(x,l)=>Number.isInteger(x)&&x>=0&&x<l.rows*l.cols;
const fresh=l=>l.fixed.slice();
function valid(l,cells){return Array.isArray(cells)&&cells.length===l.rows*l.cols&&Object.keys(cells).length===cells.length&&cells.every((v,i)=>Number.isInteger(v)&&v>=-1&&v<=3&&(l.fixed[i]<0||v===l.fixed[i]));}
function assign(l,cells,at,value){
 if(!valid(l,cells)||!integer(at,l)||!Number.isInteger(value)||value< -1||value>3)return {ok:false,reason:"Case ou hauteur inconnue.",cells};
 if(l.fixed[at]>=0)return {ok:false,reason:"Cette hauteur est un indice fixe.",cells};
 if(cells[at]===value)return {ok:false,reason:"Cette hauteur est déjà placée.",cells};
 const next=cells.slice();next[at]=value;return {ok:true,cells:next};
}
function describe(values,s,m){const placed=values.filter(x=>x>=0),sum=placed.reduce((a,b)=>a+b,0),max=placed.length?Math.max(...placed):0,filled=placed.length===values.length;return {sum,max,match:filled&&sum===s&&max===m,over:sum>s||max>m||(filled&&(sum!==s||max!==m))};}
function evaluate(l,cells){
 if(!valid(l,cells))return {rows:[],cols:[],count:0,won:false};
 const rows=Array.from({length:l.rows},(_,r)=>describe(cells.slice(r*l.cols,(r+1)*l.cols),l.rowSums[r],l.rowMax[r]));
 const cols=Array.from({length:l.cols},(_,c)=>describe(Array.from({length:l.rows},(_,r)=>cells[r*l.cols+c]),l.colSums[c],l.colMax[c]));
 const count=[...rows,...cols].filter(x=>x.match).length;return {rows,cols,count,won:count===l.rows+l.cols};
}
function solve(l,cells=fresh(l),limit=2){
 if(!valid(l,cells))return [];
 const options=[];
 for(let r=0;r<l.rows;r++){
  const row=[];
  function gen(c,p,sum,max){
   if(c===l.cols){if(sum===l.rowSums[r]&&max===l.rowMax[r])row.push(p.slice());return;}
   const at=r*l.cols+c,maxV=Math.min(l.rowMax[r],l.colMax[c]);
   const values=cells[at]>=0?[cells[at]]:Array.from({length:maxV+1},(_,x)=>x);
   for(const v of values)if(v<=maxV&&sum+v<=l.rowSums[r])gen(c+1,[...p,v],sum+v,Math.max(max,v));
  }
  gen(0,[],0,0);options.push(row);
 }
 const out=[];
 function dfs(r,board,sums,maxima){if(out.length>=limit)return;
  if(r===l.rows){if(sums.every((v,c)=>v===l.colSums[c]&&maxima[c]===l.colMax[c]))out.push(board.slice());return;}
  for(const vector of options[r]){
   const ss=sums.map((v,c)=>v+vector[c]),mm=maxima.map((v,c)=>Math.max(v,vector[c]));
   if(ss.every((v,c)=>v<=l.colSums[c]&&v+(l.rows-r-1)*l.colMax[c]>=l.colSums[c]))dfs(r+1,[...board,...vector],ss,mm);
  }
 }
 dfs(0,[],Array(l.cols).fill(0),Array(l.cols).fill(0));return out;
}
function hint(l,cells){const result=solve(l,cells,1)[0];if(!result)return {undo:true};const at=cells.indexOf(-1);return {at:at<0?null:at,value:at<0?null:result[at]};}
const api={levels,fresh,valid,assign,evaluate,solve,hint};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.ReliefsRules=api;
})(typeof globalThis!=="undefined"?globalThis:this);
