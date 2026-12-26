'use strict';
const Safari=(()=>{
  const album=[1,3,2,3,1,2];
  function debut(){
    return {temps:0,x:420,y:180,prises:0,reste:9,fin:'',message:''};
  }
  function oiseaux(t){
    return [1,2,3].map(n=>({
      n,x:Math.round(420+310*Math.sin(t*.022*n+n*2)),
      y:Math.round(180+101*Math.cos(t*.037+n*2.7))
    }));
  }
  function cadrer(s,x,y){
    if(s.fin || !Number.isFinite(x) || !Number.isFinite(y)) return s;
    return {...s,x:Math.round(Math.max(80,Math.min(760,x))),y:Math.round(Math.max(56,Math.min(304,y)))};
  }
  function photo(s){
    if(s.fin) return s;
    const liste=oiseaux(s.temps);
    const cible=liste[album[s.prises]-1];
    const dedans=(p,w,h)=>Math.abs(p.x-s.x)<w && Math.abs(p.y-s.y)<h;
    const centre=dedans(cible,46,36);
    const seul=!liste.some(p=>p!==cible && dedans(p,81,57));
    const prises=s.prises+Number(centre && seul),reste=s.reste-1;
    const message=!centre?'Sujet décentré.':!seul?'Un autre oiseau entre dans le cadre.':'Portrait réussi !';
    const fin=prises===6?'Album complet !':prises+reste<4?'Défi perdu.':!reste?'Défi réussi !':'';
    return {...s,prises,reste,message,fin};
  }
  return {debut,oiseaux,cadrer,photo,album};
})();
if(typeof module!=='undefined') module.exports=Safari;
