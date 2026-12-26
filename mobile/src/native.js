import { Capacitor } from '@capacitor/core';
import { Browser } from '@capacitor/browser';
import { App } from '@capacitor/app';
import { Haptics, ImpactStyle } from '@capacitor/haptics';
import { Network } from '@capacitor/network';
import { Share } from '@capacitor/share';

const native=Capacitor.isNativePlatform();
const get=(id)=>document.getElementById(id);
function read(key,fallback){try{return JSON.parse(localStorage.getItem('pb-mobile:'+key))??fallback;}catch{return fallback;}}
function write(key,value){try{localStorage.setItem('pb-mobile:'+key,JSON.stringify(value));}catch{}}
function vibrate(){if(native&&read('haptics',true)) Haptics.impact({style:ImpactStyle.Light}).catch(()=>{});}
let connected=navigator.onLine;
let timer;
function notify(message){const el=get('notice');if(!el)return;el.textContent=message;el.hidden=false;clearTimeout(timer);timer=setTimeout(()=>{el.hidden=true;},3500);}
function connection(value){connected=value;const badge=get('network');if(badge)badge.textContent=value?'Connecté · Jeux locaux prêts':'Hors connexion · Jeux locaux prêts';}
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
const cards=[...document.querySelectorAll('.card[data-slug]')];
const normalize=value=>value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
let filter='all';
function favorites(){const value=read('favorites',[]);return Array.isArray(value)?value:[];}
function render(){const q=normalize(get('search')?.value||'');let count=0;const fav=favorites();for(const c of cards){const {slug,name,tag,offline,onlineMode}=c.dataset;const match=normalize(name+' '+tag).includes(q);const ok=filter==='all'||filter==='offline'&&offline==='true'||filter==='online'&&onlineMode==='true'||filter==='favorite'&&fav.includes(slug);c.hidden=!(match&&ok);if(!c.hidden)count++;const b=c.querySelector('.favorite');const active=fav.includes(slug);b.setAttribute('aria-pressed',String(active));b.setAttribute('aria-label',(active?'Retirer ':'Ajouter ')+name+(active?' des favoris':' aux favoris'));b.textContent=active?'★':'+';}if(get('results'))get('results').textContent=count+' jeux';if(get('empty'))get('empty').hidden=count!==0;}
function recent(){const box=get('recent-games');if(!box)return;box.replaceChildren();let items=read('recent',[]);if(!Array.isArray(items))items=[];for(const slug of items){const c=cards.find(x=>x.dataset.slug===slug);if(!c)continue;const a=c.querySelector('h3 a').cloneNode(true);box.append(a);}get('recent').hidden=!box.children.length;}
function played(slug){let items=read('recent',[]);if(!Array.isArray(items))items=[];write('recent',[slug,...items.filter(x=>x!==slug)].slice(0,8));}
document.addEventListener('click',e=>{
 const button=e.target.closest('button:not(:disabled)');if(button)vibrate();
 const a=e.target.closest('a[data-online]');const filterButton=e.target.closest('[data-filter]');const fav=e.target.closest('[data-favorite]');const game=e.target.closest('[data-play]');
 if(filterButton){filter=filterButton.dataset.filter;document.querySelectorAll('.filters [data-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===filter)));render();return;}
 if(fav){const slug=fav.dataset.favorite,arr=favorites();write('favorites',arr.includes(slug)?arr.filter(x=>x!==slug):[...arr,slug]);render();return;}
 if(game)played(game.dataset.play);
 if(a){e.preventDefault();openOnline(a.href);}
});
get('search')?.addEventListener('input',render);
get('settings')?.addEventListener('click',()=>get('settings-panel').showModal());
get('close-settings')?.addEventListener('click',()=>get('settings-panel').close());
const haptics=get('haptics');if(haptics){haptics.checked=read('haptics',true);haptics.addEventListener('change',()=>write('haptics',haptics.checked));}
get('share')?.addEventListener('click',async()=>{try{if(native)await Share.share({title:'PlayBed',text:'Viens jouer sur PlayBed !',url:'https://playbed.fr/'});else if(navigator.share)await navigator.share({title:'PlayBed',url:'https://playbed.fr/'});else await navigator.clipboard.writeText('https://playbed.fr/');}catch{}});
if(native&&Capacitor.getPlatform()==='android') App.addListener('backButton',()=>{if(get('settings-panel')?.open)get('settings-panel').close();else if(document.body.dataset.offlineGame)window.location.replace('../index.html');else App.minimizeApp().catch(()=>{});});
render();recent();window.addEventListener('pageshow',()=>{render();recent();});
