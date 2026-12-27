(function(root,factory){
  if(typeof module==='object'&&module.exports)module.exports=factory();
  else root.Cribbage=factory();
})(typeof globalThis==='object'?globalThis:this,function(){
  'use strict';
  const TARGET=121;
  const rank=c=>c%13+1, suit=c=>Math.floor(c/13), value=c=>Math.min(rank(c),10);
  const deck=()=>Array.from({length:52},(_,i)=>i);
  function rng(seed){
    let x=seed>>>0;
    return ()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x/4294967296;};
  }
  function shuffle(random){
    const cards=deck();
    for(let i=51;i>0;i--){const j=Math.floor(random()*(i+1));[cards[i],cards[j]]=[cards[j],cards[i]];}
    return cards;
  }
  function scoreHand(hand,cut,crib=false){
    const cards=[...hand,cut];
    let fifteens=0,pairs=0,runs=0,flush=0,nobs=0,longest=0;
    for(let mask=1;mask<32;mask++){
      const group=cards.filter((_,i)=>mask&(1<<i));
      if(group.reduce((sum,c)=>sum+value(c),0)===15)fifteens+=2;
      if(group.length===2&&rank(group[0])===rank(group[1]))pairs+=2;
      if(group.length>=3){
        const ordered=group.map(rank).sort((a,b)=>a-b);
        if(ordered.every((r,i)=>i===0||r===ordered[i-1]+1)){
          if(group.length>longest){longest=group.length;runs=0;}
          if(group.length===longest)runs+=group.length;
        }
      }
    }
    if(hand.every(c=>suit(c)===suit(hand[0]))){
      flush=suit(cut)===suit(hand[0])?5:crib?0:4;
    }
    nobs=hand.some(c=>rank(c)===11&&suit(c)===suit(cut))?1:0;
    return {fifteens,pairs,runs,flush,nobs,total:fifteens+pairs+runs+flush+nobs};
  }
  function pegScore(sequence){
    const total=sequence.reduce((n,c)=>n+value(c),0);
    let same=1,runs=0;
    for(let i=sequence.length-2;i>=0&&rank(sequence[i])===rank(sequence.at(-1));i--)same++;
    const pairs=same*(same-1);
    for(let k=sequence.length;k>=3;k--){
      const sorted=sequence.slice(-k).map(rank).sort((a,b)=>a-b);
      if(sorted.every((r,i)=>i===0||r===sorted[i-1]+1)){runs=k;break;}
    }
    return {fifteen:total===15?2:0,thirtyOne:total===31?2:0,pairs,runs,total:(total===15?2:0)+(total===31?2:0)+pairs+runs};
  }
  const names=['Joueur 1','Joueur 2'];
  function create(seed,firstDealer=0){
    if(firstDealer!==0&&firstDealer!==1)throw Error('Donneur invalide');
    const s={random:rng(seed),dealer:firstDealer,round:0,scores:[0,0],winner:null,phase:'',event:'',history:[]};
    deal(s);
    return s;
  }
  function deal(s){
    const cards=shuffle(s.random);
    s.round++;
    s.hands=[[],[]];s.crib=[];s.remaining=[[],[]];s.played=[];
    for(let i=0;i<12;i++)s.hands[(1-s.dealer+i)%2].push(cards.pop());
    s.hands.forEach(h=>h.sort((a,b)=>rank(a)-rank(b)||a-b));
    s.stock=cards;s.cut=null;s.sequence=[];s.count=0;s.last=null;
    s.actor=1-s.dealer;s.discarded=[false,false];s.phase='discard';
    s.countStep=0;s.reveal=null;s.event='Deux cartes à donner au crib.';
    s.history=[];
  }
  function add(s,player,points,reason){
    if(points){
      s.scores[player]+=points;
      s.history.push({player,points,reason});
      if(s.scores[player]>=TARGET){s.winner=player;s.phase='finished';s.actor=null;}
    }
  }
  function discard(s,player,cards){
    if(s.phase!=='discard'||s.actor!==player||s.discarded[player]||!Array.isArray(cards)||cards.length!==2||
      cards[0]===cards[1]||cards.some(c=>!s.hands[player].includes(c)))return false;
    s.hands[player]=s.hands[player].filter(c=>!cards.includes(c));
    s.crib.push(...cards);s.discarded[player]=true;
    if(!s.discarded[1-player]){s.actor=1-player;s.event='Deux cartes à donner au crib.';return true;}
    s.cut=s.stock.pop();s.remaining=s.hands.map(h=>h.slice());s.phase='peg';s.actor=1-s.dealer;
    s.event='Coupe dévoilée. Le non-donneur joue en premier.';
    if(rank(s.cut)===11){add(s,s.dealer,2,'Valet à la coupe');s.event='Valet à la coupe : 2 points au donneur.';}
    return true;
  }
  function legalCards(s,player){
    return s.phase==='peg'?s.remaining[player].filter(c=>s.count+value(c)<=31):[];
  }
  function toCount(s){
    s.phase='count';s.actor=null;s.countStep=0;s.reveal=null;
    s.event='Décompte des mains, puis du crib.';
  }
  function nextSequence(s,last){
    s.sequence=[];s.count=0;s.last=null;
    if(s.remaining[0].length+s.remaining[1].length===0){toCount(s);return;}
    s.actor=s.remaining[1-last].length?1-last:last;
  }
  function play(s,player,card){
    if(s.phase!=='peg'||s.actor!==player||!legalCards(s,player).includes(card))return false;
    s.remaining[player]=s.remaining[player].filter(c=>c!==card);
    s.sequence.push(card);s.played.push({player,card});s.count+=value(card);s.last=player;
    const points=pegScore(s.sequence);
    const labels=[];
    if(points.fifteen)labels.push('15 : 2');
    if(points.thirtyOne)labels.push('31 : 2');
    if(points.pairs)labels.push('Même rang : '+points.pairs);
    if(points.runs)labels.push('Suite : '+points.runs);
    s.event=names[player]+' joue. '+(labels.length?labels.join(' · ')+' points.':'');
    add(s,player,points.total,labels.join(' · '));
    if(s.phase==='finished')return true;
    if(s.count===31){nextSequence(s,player);return true;}
    if(legalCards(s,1-player).length){s.actor=1-player;return true;}
    if(legalCards(s,player).length){
      s.actor=player;s.event+=' L’autre joueur passe.';return true;
    }
    // Both players are unable to play below 31. Last card earns one point,
    // including the very last card of the hand. A 31 never earns this point.
    add(s,player,1,'Dernière carte de la série');
    s.event+=' Dernière carte de la série : 1 point.';
    if(s.phase!=='finished')nextSequence(s,player);
    return true;
  }
  function countNext(s){
    if(s.phase!=='count'||s.countStep>2)return false;
    const crib=s.countStep===2,player=s.countStep===0?1-s.dealer:s.dealer;
    const cards=crib?s.crib:s.hands[player],points=scoreHand(cards,s.cut,crib);
    s.reveal={player,crib,cards:cards.slice(),points};
    s.countStep++;
    s.event=(crib?'Crib':names[player])+' : '+points.total+' points.';
    add(s,player,points.total,crib?'Crib':'Main');
    if(s.phase!=='finished'&&s.countStep===3)s.phase='round-end';
    return true;
  }
  function nextRound(s){
    if(s.phase!=='round-end')return false;
    s.dealer=1-s.dealer;deal(s);return true;
  }
  function chooseDiscard(cards,ownsCrib){
    const unknown=deck().filter(c=>!cards.includes(c));
    let best=null,high=-Infinity;
    for(let i=0;i<cards.length;i++)for(let j=i+1;j<cards.length;j++){
      const pair=[cards[i],cards[j]],kept=cards.filter(c=>!pair.includes(c));
      let expectation=0;
      for(const cut of unknown)expectation+=scoreHand(kept,cut).total;
      expectation/=unknown.length;
      // The two visible discarded cards have a small known synergy. No
      // opponent cards, cut, deck order or hidden crib are consulted.
      const synergy=(rank(pair[0])===rank(pair[1])?2:0)+(value(pair[0])+value(pair[1])===15?2:0)+
        (pair.some(c=>rank(c)===5)?1:0);
      const estimate=expectation+(ownsCrib?1:-1)*synergy*.65;
      if(estimate>high){high=estimate;best=pair;}
    }
    return best;
  }
  function choosePlay(cards,sequence,total){
    let best=null,high=-Infinity;
    for(const c of cards){
      const n=total+value(c);
      if(n>31)continue;
      const estimate=pegScore([...sequence,c]).total*10+(n===5||n===21?-3:0)+value(c)/100;
      if(estimate>high){high=estimate;best=c;}
    }
    return best;
  }
  return {TARGET,rank,suit,value,deck,shuffle,scoreHand,pegScore,create,discard,legalCards,play,countNext,nextRound,chooseDiscard,choosePlay};
});
