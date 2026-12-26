import { Capacitor, CapacitorHttp } from '@capacitor/core';
import { Browser } from '@capacitor/browser';
import { App } from '@capacitor/app';
import { Haptics, ImpactStyle } from '@capacitor/haptics';
import { Network } from '@capacitor/network';
import { Share } from '@capacitor/share';
import { readPrivacy, writePrivacy, forgetRecent, PUSH_SERVICE } from './privacy.js';
import { parseInvitation } from './room-links.js';

const native=Capacitor.isNativePlatform();
const get=(id)=>document.getElementById(id);
function read(key,fallback){try{return JSON.parse(localStorage.getItem('pb-mobile:'+key))??fallback;}catch{return fallback;}}
function write(key,value){try{localStorage.setItem('pb-mobile:'+key,JSON.stringify(value));}catch{}}
function privacyStorage(){try{return window.localStorage;}catch{return null;}}
function vibrate(){if(native&&read('haptics',true)) Haptics.impact({style:ImpactStyle.Light}).catch(()=>{});}
let connected=navigator.onLine;
let timer;
function notify(message){const el=get('notice');if(!el)return;el.textContent=message;el.hidden=false;clearTimeout(timer);timer=setTimeout(()=>{el.hidden=true;},3500);}
function account(){const a=read('account',null);return a&&/^@[a-z0-9_]{3,18}$/.test(a.handle)&&Number.isFinite(a.expiresAt)&&a.expiresAt>Date.now()&&a.expiresAt<=Date.now()+7*86400000?a:null;}
let pairing=null;let redeemBusy=false;
function connection(value){connected=value;const badge=get('network');if(badge)badge.textContent=(value?'Connecté':'Hors connexion')+' · '+(account()?'Jeux locaux prêts':'Compte requis');}
function showAccount(){const a=account();const status=get('account-status');if(status)status.textContent=a?`${a.handle} · Jeux locaux disponibles jusqu’au ${new Date(a.expiresAt).toLocaleDateString('fr-FR')}`:'Associe ton compte pour jouer, même sans Internet pendant sept jours.';const b=get('pair-start');if(b)b.textContent=a?'Renouveler la liaison':'Associer mon compte';connection(connected);}
function clearDevice(){try{localStorage.clear();sessionStorage.clear();}catch{};}
async function api(action,data){const url='https://playbed.fr/api/mobile/pair/'+action;if(native){const result=await CapacitorHttp.post({url,headers:{'Content-Type':'application/json'},data,connectTimeout:10000,readTimeout:10000});return {status:result.status,data:result.data};}const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),credentials:'omit',cache:'no-store'});return {status:r.status,data:await r.json()};}
const hex=bytes=>Array.from(new Uint8Array(bytes),n=>n.toString(16).padStart(2,'0')).join('');
async function startPair(){if(!connected){notify('Connecte-toi à Internet pour associer ton compte.');return;}const b=get('pair-start');b.disabled=true;try {const verifier=hex(crypto.getRandomValues(new Uint8Array(32)));const challenge=hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(verifier)));const r=await api('start',{challenge});if(r.status!==201)throw new Error('pairing');pairing={verifier,expires:Date.now()+600000,challenge};get('pair-code').textContent='Code de vérification : '+challenge.slice(0,6).toUpperCase()+'. Compare-le sur PlayBed, puis confirme.';get('pair-code').hidden=false;get('pair-open').hidden=false;get('pair-check').hidden=false;}catch{notify('Liaison indisponible. Réessaie lorsque PlayBed est accessible.');}finally{b.disabled=false;}}
async function finishPair(){if(!pairing||redeemBusy)return;if(Date.now()>=pairing.expires){pairing=null;get('pair-code').hidden=true;get('pair-open').hidden=true;get('pair-check').hidden=true;notify('Liaison expirée. Recommence.');return;}redeemBusy=true;try{const r=await api('redeem',{verifier:pairing.verifier});if(r.status===202){notify('Confirme d’abord la liaison dans ton compte PlayBed.');return;}if(r.status!==200||!r.data.local_only||!/^@[a-z0-9_]{3,18}$/.test(r.data.handle)||r.data.expires_in!==604800){throw new Error('pairing');}const old=read('account',null);if(old&&old.handle!==r.data.handle)clearDevice();write('account',{handle:r.data.handle,expiresAt:Date.now()+r.data.expires_in*1000});pairing=null;get('pair-check').hidden=true;get('pair-open').hidden=true;get('pair-code').hidden=true;showAccount();render();recent();showPrivacy();notify('Compte associé. Tu peux jouer hors ligne.');}catch{notify('Liaison impossible ou expirée. Vérifie ta connexion.');}finally{redeemBusy=false;}}

connection(connected);
window.addEventListener('online',()=>connection(true));window.addEventListener('offline',()=>connection(false));
if(native){Network.getStatus().then(s=>connection(s.connected)).catch(()=>{});Network.addListener('networkStatusChange',s=>connection(s.connected));}
async function openOnline(href){
  const u=new URL(href);
  if(u.origin!=='https://playbed.fr')return;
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
  get('invitation-detail').textContent=invite.name+' : la salle s’ouvre sur le site PlayBed. Connecte-toi à ton compte si nécessaire.';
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
const cards=[...document.querySelectorAll('.card[data-slug]')];
const normalize=value=>value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
let filter='all';
function favorites(){const value=read('favorites',[]);return Array.isArray(value)?value:[];}
function render(){const q=normalize(get('search')?.value||'');let count=0;const fav=favorites();for(const c of cards){const {slug,name,tag,offline,onlineMode}=c.dataset;const match=normalize(name+' '+tag).includes(q);const ok=filter==='all'||filter==='offline'&&offline==='true'||filter==='online'&&onlineMode==='true'||filter==='favorite'&&fav.includes(slug);c.hidden=!(match&&ok);if(!c.hidden)count++;const b=c.querySelector('.favorite');const active=fav.includes(slug);b.setAttribute('aria-pressed',String(active));b.setAttribute('aria-label',(active?'Retirer ':'Ajouter ')+name+(active?' des favoris':' aux favoris'));b.textContent=active?'★':'+';}if(get('results'))get('results').textContent=count+' jeux';if(get('empty'))get('empty').hidden=count!==0;}
function recent(){if(!readPrivacy(privacyStorage()).rememberRecent)forgetRecent(privacyStorage());const box=get('recent-games');if(!box)return;box.replaceChildren();let items=readPrivacy(privacyStorage()).rememberRecent?read('recent',[]):[];if(!Array.isArray(items))items=[];for(const slug of items){const c=cards.find(x=>x.dataset.slug===slug);if(!c)continue;const a=c.querySelector('h3 a').cloneNode(true);box.append(a);}get('recent').hidden=!box.children.length;}
function played(slug){if(!readPrivacy(privacyStorage()).rememberRecent)return;let items=read('recent',[]);if(!Array.isArray(items))items=[];write('recent',[slug,...items.filter(x=>x!==slug)].slice(0,8));}
document.addEventListener('click',e=>{
 const button=e.target.closest('button:not(:disabled)');if(button)vibrate();
 const a=e.target.closest('a[data-online]');const filterButton=e.target.closest('[data-filter]');const fav=e.target.closest('[data-favorite]');const game=e.target.closest('[data-play]');
 if(filterButton){filter=filterButton.dataset.filter;document.querySelectorAll('.filters [data-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===filter)));render();return;}
 if(fav){const slug=fav.dataset.favorite,arr=favorites();write('favorites',arr.includes(slug)?arr.filter(x=>x!==slug):[...arr,slug]);render();return;}
 if(game){if(!a&&!account()){e.preventDefault();notify('Associe ton compte pour jouer.');get('pair-start')?.focus();return;}played(game.dataset.play);}
 if(a){e.preventDefault();openOnline(a.href);}
});
get('search')?.addEventListener('input',render);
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
get('pair-start')?.addEventListener('click',startPair);get('pair-open')?.addEventListener('click',()=>{if(pairing){const url='https://playbed.fr/mobile/liaison?c='+pairing.challenge;if(native)openOnline(url);else window.open(url,'_blank','noopener,noreferrer');}});get('pair-check')?.addEventListener('click',finishPair);
get('local-forget')?.addEventListener('click',()=>get('forget-confirm').hidden=false);
get('forget-yes')?.addEventListener('click',()=>{clearDevice();location.replace('index.html');});
if(native&&get('pair-start'))Browser.addListener('browserFinished',finishPair);
if(native&&get('pair-start'))App.addListener('appStateChange',s=>{if(s.isActive){showAccount();if(pairing)finishPair();}});
if(get('pair-start')&&new URLSearchParams(location.search).has('connexion'))notify('Associe ou renouvelle ton compte pour jouer.');
render();recent();showAccount();window.addEventListener('pageshow',()=>{render();recent();showAccount();showPrivacy();});
