// Invitations contain only public join codes. Never accept a credential,
// session URL, redirect parameter, fragment, custom scheme or arbitrary page.
const origin='https://playbed.fr';
const families={
  puissance4:'strategy',reversi:'strategy',echecs:'classics',dames:'classics',
  'bataille-navale':'naval-cards','huit-americain':'naval-cards'
};
const names={ludo:'Ludo',party:'PlayBed Party',imposteur:'L’Imposteur','action-verite':'Action ou Vérité',puissance4:'Puissance 4',reversi:'Reversi',echecs:'Échecs',dames:'Dames','bataille-navale':'Bataille navale','huit-americain':'8 américain'};
export function parseInvitation(value){
  if(typeof value!=='string'||value.length>240)return null;
  const raw=value.trim();
  if(!raw.startsWith(origin+'/')||/[\\%#\s]/.test(raw))return null;
  let game,code;
  const guestParty=raw.match(/^https:\/\/playbed\.fr\/party\/invite\/([ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6})$/);
  if(guestParty)return {game:"party",name:names.party,href:origin+"/party/invite/"+guestParty[1],guestInvitation:true};
  const invite=raw.match(/^https:\/\/playbed\.fr\/mobile\/invitation\/([a-z0-9-]+)\/([A-Z0-9]+)$/);
  const old=raw.match(/^https:\/\/playbed\.fr\/(ludo|party|imposteur)\/([A-Z0-9]+)$/);
  const arcade=raw.match(/^https:\/\/playbed\.fr\/arcade\/(strategy|classics|naval-cards)\/([a-z0-9-]+)\?join=([0-9]{5})$/);
  const av=raw.match(/^https:\/\/playbed\.fr\/action-verite\/classe\/(?:rejoindre\?code=)?([0-9]{4})$/);
  if(av){game='action-verite';code=av[1];}
  else if(invite||old){[,game,code]=invite||old;}
  else if(arcade&&families[arcade[2]]===arcade[1]){[, ,game,code]=arcade;}
  else return null;
  if(!Object.hasOwn(names,game))return null;
  const allowed=game==='ludo'?/^(?:[0-9]{5}|[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{8})$/
    :['party','imposteur'].includes(game)?/^[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}$/
    :game==='action-verite'?/^[0-9]{4}$/:/^[0-9]{5}$/;
  if(!allowed.test(code))return null;
  const href=game==='action-verite'?origin+'/action-verite/classe/rejoindre?code='+code:['ludo','party','imposteur'].includes(game)?origin+'/'+game+'/'+code:origin+'/arcade/'+families[game]+'/'+game+'?join='+code;
  return {game,name:names[game],href};
}
