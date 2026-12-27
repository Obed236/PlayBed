import { Capacitor } from '@capacitor/core';
import './local-profile.js';
import { Browser } from '@capacitor/browser';
import { App } from '@capacitor/app';
import { Haptics, ImpactStyle } from '@capacitor/haptics';
import { Network } from '@capacitor/network';
import { Share } from '@capacitor/share';
import { readPrivacy, writePrivacy, forgetRecent, PUSH_SERVICE } from './privacy.js';
import { parseInvitation } from './room-links.js';
import { catalogueIndex, filterCatalogue, pageCatalogue, localEntry } from './catalogue.js';

const native=Capacitor.isNativePlatform();
const get=(id)=>document.getElementById(id);
function read(key,fallback){try{return JSON.parse(localStorage.getItem('pb-mobile:'+key))??fallback;}catch{return fallback;}}
function write(key,value){try{localStorage.setItem('pb-mobile:'+key,JSON.stringify(value));}catch{}}
function privacyStorage(){try{return window.localStorage;}catch{return null;}}
function vibrate(){if(native&&read('haptics',true)) Haptics.impact({style:ImpactStyle.Light}).catch(()=>{});}
let connected=navigator.onLine;
let timer;
function notify(message){const el=get('notice');if(!el)return;el.textContent=message;el.hidden=false;clearTimeout(timer);timer=setTimeout(()=>{el.hidden=true;},3500);}
const LocalProfile=globalThis.PlayBedLocalProfile;
const localAlias=()=>LocalProfile.readProfile(privacyStorage());
let pendingLocalGame=null;
function connection(value){connected=value;const badge=get('network');if(badge)badge.textContent=value?'Connecté':'Hors connexion';}
function showProfile(){const alias=localAlias();const game=!alias&&pendingLocalGame?catalogue?.bySlug.get(pendingLocalGame):null;const status=get('local-profile-status');if(status)status.textContent=alias?`${alias} · Profil sur cet appareil, sans compte web associé.`:game?'Choisis ton pseudo local pour jouer à '+game.name+'.':'Choisis un pseudo pour jouer hors connexion.';const summary=get('local-profile-summary');if(summary)summary.textContent=alias?'Pseudo : '+alias:'Pseudo local';const toggle=get('local-profile-toggle');if(toggle)toggle.setAttribute('aria-label',alias?'Pseudo local : '+alias:'Pseudo local');const b=get('local-profile-submit');if(b)b.textContent=alias?'Modifier mon pseudo local':game?'Valider et jouer':'Valider mon pseudo';const field=get('local-alias');if(field&&document.activeElement!==field)field.value=alias||'';connection(connected);}
function clearDevice(){try{localStorage.clear();sessionStorage.clear();}catch{};}
function syncLocalProfile(){
  const panel=get('local-profile-panel'), toggle=get('local-profile-toggle');
  if(toggle&&panel){toggle.setAttribute('aria-expanded',String(panel.open));if(!panel.open)toggle.focus();}
}
function openLocalProfile(){const panel=get('local-profile-panel');if(panel)panel.open=true;syncLocalProfile();get('local-alias')?.focus();}
get('local-profile-panel')?.addEventListener('toggle',syncLocalProfile);
get('local-profile-toggle')?.addEventListener('click',()=>{const panel=get('local-profile-panel');if(panel.open){panel.open=false;syncLocalProfile();}else openLocalProfile();});
function requireLocalGame(slug){pendingLocalGame=slug;const game=catalogue?.bySlug.get(slug);const status=get('local-profile-status');if(status)status.textContent='Choisis ton pseudo local pour jouer à '+(game?.name||'ce jeu')+'.';const b=get('local-profile-submit');if(b)b.textContent='Valider et jouer';notify('Choisis ton pseudo local pour jouer.');openLocalProfile();}
get('local-profile-form')?.addEventListener('submit',event=>{
  event.preventDefault();const field=get('local-alias'),alias=field.value.trim();
  if(!LocalProfile.validAlias(alias)){notify('Pseudo : 3 à 18 lettres sans accent, chiffres ou _.');field.focus();return;}
  if(!LocalProfile.saveProfile(privacyStorage(),alias)){notify('Le stockage local est indisponible. Tu peux jouer sur le site avec Internet.');return;}
  showProfile();notify('Pseudo local enregistré. Aucun compte web associé.');
  if(pendingLocalGame){const slug=pendingLocalGame;pendingLocalGame=null;const game=catalogue?.bySlug.get(slug);if(game?.offline){played(slug);window.location.assign(game.href);}}
});

connection(connected);
window.addEventListener('online',()=>connection(true));window.addEventListener('offline',()=>connection(false));
if(native){Network.getStatus().then(s=>connection(s.connected)).catch(()=>{});Network.addListener('networkStatusChange',s=>connection(s.connected));}
async function openOnline(href){
  const u=new URL(href);
  if(u.origin!=='https://playbed.fr'||u.username||u.password||u.hash)return;
  if(!connected){notify('Ce jeu nécessite Internet. Essaie les jeux hors ligne.');return;}
  if(native){try{await Browser.open({url:u.href,toolbarColor:'#101013'});}catch{notify('Impossible d’ouvrir PlayBed. Réessaie.');}}
  else window.location.assign(u.href);
}
// Use the canonical web destination, not the incoming app-link path. This
// prevents reopening the native app and leaves authentication to PlayBed.
let pendingInvitation=null;
function offerInvitation(raw){
  const invite=parseInvitation(raw);
  if(!invite){notify('Ce lien d’invitation PlayBed est invalide.');return;}
  if(pendingInvitation?.href===invite.href)return;
  pendingInvitation=invite;
  let panel=get('invitation-panel');
  if(!panel){
    panel=document.createElement('dialog');panel.id='invitation-panel';
    const title=document.createElement('h2');title.id='invitation-title';title.textContent='Invitation PlayBed';
    const detail=document.createElement('p');detail.id='invitation-detail';
    const launch=document.createElement('button');launch.className='primary';launch.type='button';launch.textContent='Ouvrir le salon';
    const cancel=document.createElement('button');cancel.type='button';cancel.textContent='Plus tard';
    panel.setAttribute('aria-labelledby',title.id);
    panel.append(title,detail,launch,cancel);document.body.append(panel);
    launch.addEventListener('click',()=>{if(!connected){detail.textContent='Connecte-toi à Internet pour ouvrir ce salon.';return;}const target=pendingInvitation;panel.close();if(target)openOnline(target.href);});
    cancel.addEventListener('click',()=>panel.close());
    panel.addEventListener('close',()=>{pendingInvitation=null;});
  }
  get('invitation-detail').textContent=invite.name+' : ouvre le salon sur le site PlayBed. Un pseudo web suffit ; le site vérifie ta place et si la salle est encore ouverte.';
  if(!panel.open)panel.showModal();
}
get('open-invitation')?.addEventListener('submit',e=>{e.preventDefault();const input=get('invite-url');const raw=input.value;input.value='';offerInvitation(raw);});
if(native){
  // Cold and warm starts can report the same URL. The live dialog deduplicates
  // them; launch URLs are not stored across pages or in localStorage.
  App.addListener('appUrlOpen',event=>offerInvitation(event.url));
  if(get('open-invitation')){
    let checked=false;try{checked=sessionStorage.getItem('pb-mobile:launch-checked')==='1';sessionStorage.setItem('pb-mobile:launch-checked','1');}catch{}
    if(!checked)App.getLaunchUrl().then(event=>{if(event?.url)offerInvitation(event.url);}).catch(()=>{});
  }
}
const cardGrid=get('game-cards');
let catalogue=null, filter='all', pageNumber=1, matches=[];
const pageSize=Number(cardGrid?.dataset.pageSize)||24;
if(cardGrid){
  try{catalogue=catalogueIndex(globalThis.PlayBedCatalogueChunks||[],Number(cardGrid.dataset.count));}
  catch{get('catalogue-error').hidden=false;get('results').textContent='Catalogue indisponible';}
  delete globalThis.PlayBedCatalogueChunks;
  cardGrid.setAttribute('aria-busy','false');
}
function favorites(){const value=read('favorites',[]);return Array.isArray(value)?value:[];}
function node(tag,text,className){const el=document.createElement(tag);if(text!==null)el.textContent=text;if(className)el.className=className;return el;}
function gameLink(game, text){const link=node('a',text);link.href=game.href;link.dataset.play=game.slug;if(!game.offline)link.dataset.online='';return link;}
function compactBadge(parent, text, accessibleText, className){
  const visual=node('span',text,className);visual.setAttribute('aria-hidden','true');
  parent.append(visual,node('span',accessibleText,'sr-only '+className+'-label'));
}
function card(game, fav){
  const article=node('article',null,'card');Object.assign(article.dataset,{slug:game.slug,name:game.name,tag:game.tag,offline:String(game.offline),onlineMode:String(game.online_mode)});
  const cover=gameLink(game,null);cover.className='cover';cover.setAttribute('aria-label','Jouer à '+game.name);
  const image=node('img',null,'game-cover-art');image.src='covers/'+game.cover;image.alt='';image.loading='lazy';image.decoding='async';image.width=320;image.height=180;cover.append(image);
  const copy=node('div',null,'card-copy');const title=node('h3',null);title.append(gameLink(game,game.name));
  const active=fav.has(game.slug), button=node('button',active?'★':'+','favorite');button.type='button';button.dataset.favorite=game.slug;button.setAttribute('aria-pressed',String(active));button.setAttribute('aria-label',(active?'Retirer ':'Ajouter ')+game.name+(active?' des favoris':' aux favoris'));
  const badges=node('div',null,'badges');
  if(game.offline)badges.append(node('span','Hors ligne','badge-offline'));
  else compactBadge(badges,'En ligne','En ligne, Internet requis','badge-online');
  if(game.online_mode)compactBadge(badges,'Multijoueur','Multijoueur en ligne','badge-multiplayer');
  if(game.access==='invitation')badges.append(node('span','Invitation sur le site'));
  else if(game.access==='account')badges.append(node('span','Compte requis sur le site'));
  else badges.append(node('span','Invité sur le site','access-direct'));
  if(game.studio_credit)compactBadge(badges,'PlayBed Studio','Développé par PlayBed Studio','studio-credit');
  if(game.offline){const web=gameLink(game,'Jouer sur le site');web.href=game.online_url;web.dataset.online='';web.className='web-choice';badges.append(web);}
  copy.append(title,button,node('p',game.short),badges);article.append(cover,copy);return article;
}
function render(reset=false, reuseMatches=false){
  if(!catalogue)return;
  if(reset)pageNumber=1;
  const fav=favorites();
  if(!reuseMatches)matches=filterCatalogue(catalogue,get('search').value,filter,fav);
  const result=pageCatalogue(matches,pageNumber,pageSize);pageNumber=result.page;
  const focused=document.activeElement?.dataset.favorite;
  const active=new Set(fav), fragment=document.createDocumentFragment();let restore=null;
  for(const game of result.items){const el=card(game,active);fragment.append(el);if(game.slug===focused)restore=el.querySelector('.favorite');}
  cardGrid.replaceChildren(fragment);
  if(restore)restore.focus({preventScroll:true});else if(focused)get('catalogue-heading').focus({preventScroll:true});
  get('results').textContent=matches.length+' jeux'+(matches.length>pageSize?' · '+(result.start+1)+' à '+(result.start+result.items.length):'');
  get('empty').hidden=matches.length!==0;
  get('catalogue-pages').hidden=result.pages===1;
  get('page-number').textContent=pageNumber+' / '+result.pages;
  get('page-prev').disabled=pageNumber===1;get('page-next').disabled=pageNumber===result.pages;
}
function changePage(delta){pageNumber+=delta;render(false,true);get('catalogue-heading').focus();}
get('page-prev')?.addEventListener('click',()=>changePage(-1));
get('page-next')?.addEventListener('click',()=>changePage(1));
function recent(){if(!readPrivacy(privacyStorage()).rememberRecent)forgetRecent(privacyStorage());const box=get('recent-games');if(!box)return;box.replaceChildren();let items=readPrivacy(privacyStorage()).rememberRecent?read('recent',[]):[];if(!Array.isArray(items))items=[];for(const slug of items.slice(0,8)){const game=catalogue?.bySlug.get(slug);if(game)box.append(gameLink(game,game.name));}get('recent').hidden=!box.children.length;}
function played(slug){if(!readPrivacy(privacyStorage()).rememberRecent)return;let items=read('recent',[]);if(!Array.isArray(items))items=[];write('recent',[slug,...items.filter(x=>x!==slug)].slice(0,8));}
document.addEventListener('click',e=>{
 const button=e.target.closest('button:not(:disabled)');if(button)vibrate();
 const a=e.target.closest('a[data-online]');const filterButton=e.target.closest('[data-filter]');const fav=e.target.closest('[data-favorite]');const game=e.target.closest('[data-play]');
 if(filterButton){filter=filterButton.dataset.filter;document.querySelectorAll('.filters [data-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===filter)));render(true);return;}
 if(fav){const slug=fav.dataset.favorite,arr=favorites();write('favorites',arr.includes(slug)?arr.filter(x=>x!==slug):[...arr,slug]);render();return;}
 if(game){if(!a&&!localAlias()){e.preventDefault();requireLocalGame(game.dataset.play);return;}played(game.dataset.play);}
 if(a){e.preventDefault();openOnline(a.href);}
});
get('search')?.addEventListener('input',()=>render(true));
get('settings')?.addEventListener('click',()=>{showPrivacy();const status=get('privacy-save-status');if(status)status.textContent='';get('settings-panel').showModal();});
get('close-settings')?.addEventListener('click',()=>get('settings-panel').close());
get('close-settings-top')?.addEventListener('click',()=>get('settings-panel').close());
const haptics=get('haptics');if(haptics){haptics.checked=read('haptics',true);haptics.addEventListener('change',()=>write('haptics',haptics.checked));}
const privacyOptions={'remember-recent':'rememberRecent','notification-invites':'invitationInterest','notification-turns':'turnInterest'};
function showPrivacy(){
  const prefs=readPrivacy(privacyStorage());
  for(const [id,key] of Object.entries(privacyOptions)){const el=get(id);if(el)el.checked=prefs[key];}
  const status=get('push-service-status');
  if(status&&!PUSH_SERVICE.configured)status.textContent='Service non disponible dans cette version';
}
for(const [id,key] of Object.entries(privacyOptions)){
  const el=get(id);
  if(!el)continue;
  el.addEventListener('change',()=>{
    const saved=writePrivacy(privacyStorage(),key,el.checked);
    if(key==='rememberRecent'&&!el.checked)forgetRecent(privacyStorage());
    showPrivacy();recent();
    const status=get('privacy-save-status');
    if(status)status.textContent=saved?'Préférence enregistrée sur cet appareil.':'Impossible d’enregistrer ce choix.';
  });
}
showPrivacy();

get('share')?.addEventListener('click',async()=>{try{if(native)await Share.share({title:'PlayBed',text:'Viens jouer sur PlayBed !',url:'https://playbed.fr/'});else if(navigator.share)await navigator.share({title:'PlayBed',url:'https://playbed.fr/'});else await navigator.clipboard.writeText('https://playbed.fr/');}catch{}});
if(native&&Capacitor.getPlatform()==='android') App.addListener('backButton',()=>{if(get('invitation-panel')?.open)get('invitation-panel').close();else if(get('settings-panel')?.open)get('settings-panel').close();else if(document.body.dataset.offlineGame)window.location.replace('../index.html');else App.minimizeApp().catch(()=>{});});
get('local-forget')?.addEventListener('click',()=>get('forget-confirm').hidden=false);
get('forget-yes')?.addEventListener('click',()=>{clearDevice();location.replace('index.html');});
if(native&&get('local-profile-form'))App.addListener('appStateChange',s=>{if(s.isActive)showProfile();});
render();recent();showProfile();
if(get('local-profile-form')&&!localAlias()&&new URLSearchParams(location.search).get('pseudo')==='1'){const game=localEntry(catalogue,location.search);if(game)requireLocalGame(game.slug);else{notify('Choisis ton pseudo local pour jouer.');openLocalProfile();}}
window.addEventListener('pageshow',()=>{render();recent();showProfile();showPrivacy();});
