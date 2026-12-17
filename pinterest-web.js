(function(){
'use strict';
const TAG='2612824709918', KEY='np_pinterest_consent_v1';
const br=document.documentElement.lang.toLowerCase().startsWith('pt');
const tr=(pt,en)=>br?pt:en;
let enabled=false, lastRoute='', lastSearch='', searchTimer;
function choice(){try{return localStorage.getItem(KEY)}catch(e){return null}}
function store(v){try{localStorage.setItem(KEY,v)}catch(e){}}
function track(name,data={}){if(enabled&&choice()==='yes'&&!navigator.globalPrivacyControl&&typeof window.pintrk==='function')window.pintrk('track',name,data);}
function route(){
 if(!enabled)return;
 const h=location.hash.slice(1), path=h.split('?')[0], id=(path.match(/^\/(?:deal|produto)\/([A-Z0-9]+)$/)||[])[1];
 const key=location.pathname+(path.startsWith('/')?path:'');
 if(key!==lastRoute){lastRoute=key;track('pagevisit',id?{line_items:[{product_id:id}]}:{});if(id)track('viewcontent',{line_items:[{product_id:id}]});if(path.startsWith('/category/'))track('viewcategory');}
 const q=new URLSearchParams(h.split('?')[1]||'').get('q')||'';
 if(q&&q!==lastSearch){lastSearch=q;track('search');}else if(!q)lastSearch='';
}
function start(){
 if(enabled||navigator.globalPrivacyControl||choice()!=='yes')return;
 enabled=true;
 if(!window.pintrk){
   window.pintrk=function(){window.pintrk.queue.push(Array.prototype.slice.call(arguments))};
   window.pintrk.queue=[];window.pintrk.version='3.0';
   const script=document.createElement('script');script.async=true;script.src='https://s.pinimg.com/ct/core.js';document.head.appendChild(script);
   window.pintrk('load',TAG);
 }
 window.pintrk('page');route();
}
const panel=document.createElement('section');
panel.setAttribute('aria-label',tr('Preferências do Pinterest','Pinterest preferences'));
panel.className='np-consent';
panel.id='np-consent';
const message=document.createElement('p');message.style.margin='0';message.textContent=tr('Podemos usar a tag do Pinterest para medir visitas e cliques e melhorar anúncios? É opcional.','May we use the Pinterest tag to measure visits and clicks and improve ads? This is optional.');panel.appendChild(message);
const privacy=document.createElement('a');privacy.href='/privacy/#pinterest-web-tracking';privacy.textContent=tr('Privacidade','Privacy');privacy.style.cssText='color:#075740;display:inline-flex;align-items:center;min-height:44px';panel.appendChild(privacy);
const actions=document.createElement('div');actions.style.cssText='display:flex;gap:8px;flex-wrap:wrap';panel.appendChild(actions);
function button(label,yes){const b=document.createElement('button');b.type='button';b.textContent=label;b.style.cssText='flex:1;min-height:44px;padding:8px 12px;border:1px solid #075740;border-radius:8px;font:inherit;cursor:pointer;'+(yes?'background:#075740;color:white;':'background:white;color:#075740;');b.addEventListener('click',()=>{store(yes?'yes':'no');panel.hidden=true;if(yes)start();else if(enabled){enabled=false;location.reload();}});actions.appendChild(b);}
button(tr('Recusar','Decline'),false);button(tr('Aceitar','Accept'),true);
panel.hidden=!!choice()||!!navigator.globalPrivacyControl;const footer=document.querySelector('footer');
if(footer)footer.before(panel);else document.body.appendChild(panel);
const prefs=document.createElement('button');prefs.type='button';prefs.textContent=tr('Preferências do Pinterest','Pinterest preferences');prefs.style.cssText='border:0;background:transparent;color:inherit;text-decoration:underline;cursor:pointer;font:inherit;min-height:44px;padding:6px 0';
prefs.addEventListener('click',()=>{if(!navigator.globalPrivacyControl){
 panel.hidden=false;panel.scrollIntoView({block:'center'});actions.querySelector('button').focus({preventScroll:true});
}});if(!navigator.globalPrivacyControl)(footer||document.body).appendChild(prefs);
window.addEventListener('hashchange',route);
document.addEventListener('click',function(ev){
 const a=ev.target.closest('a[href]');if(a){try{const u=new URL(a.href);const host=u.hostname.toLowerCase();const amazon=(host==='amazon.com'||host==='www.amazon.com'||host==='amazon.com.br'||host==='www.amazon.com.br')&&['newestpicks20-20','newestpicks-20','npusseo-20','npusfb-20','npusig-20','npusyt-20','npuspin-20','npusthreads-20','npbrseo-20','npbrfb-20','npbrig-20','npbryt-20','npbrpinv-20','npbrthreads-20'].includes(u.searchParams.get('tag'));const ml=host==='meli.la'&&a.rel.split(/\s+/).includes('sponsored');if(amazon||ml){const asin=(u.pathname.match(/\/dp\/([A-Z0-9]{10})/)||[])[1];track('affiliate_click',asin?{line_items:[{product_id:asin}]}:{});}}catch(e){}}
 const b=ev.target.closest('[data-save]');if(b&&b.getAttribute('aria-pressed')!=='true'&&b.dataset.save)track('addtowishlist',{line_items:[{product_id:b.dataset.save}]});
},true);
document.addEventListener('input',function(ev){if(!br||ev.target.id!=='q')return;clearTimeout(searchTimer);searchTimer=setTimeout(()=>{const q=ev.target.value.trim();if(q&&q!==lastSearch){lastSearch=q;track('search');}else if(!q)lastSearch='';},800);});
start();
})();