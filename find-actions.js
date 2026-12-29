/* Saved lists deliberately use the very same keys as each main storefront. */
(()=>{
'use strict';
const br=location.pathname.startsWith('/br/'),t=(pt,en)=>br?pt:en;
const key=br?'np_saved_br':'np_saved_v1', valid=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const groups=Array.from(document.querySelectorAll('[data-np-find-product]'));
const counters=Array.from(document.querySelectorAll('[data-np-saved-count]'));
function read(){
 try{const data=JSON.parse(localStorage.getItem(key)||'[]');return new Set(Array.isArray(data)?data.filter(valid):[])}catch{return new Set()}
}
function write(next){try{localStorage.setItem(key,JSON.stringify([...next]));return true}catch{return false}}
function refresh(){
 const saved=read();
 for(const group of groups){
  const button=group.querySelector('[data-np-find-save]'),on=saved.has(group.dataset.npFindProduct);
  button.setAttribute('aria-pressed',String(on));button.textContent=on?t('♥ Salvo','♥ Saved'):t('♡ Salvar','♡ Save');
 }
 for(const counter of counters)counter.textContent=t('Seus favoritos','Your saved products')+(saved.size?' ('+saved.size+')':'');
}
function signal(action,id){
 // Only bounded public product ID and action, never user input or recipient.
 if(typeof window.gtag==='function')window.gtag('event','np_find_action',{send_to:'G-T8EWC5BSV9',find_action:action,product_id:id,market:br?'BR':'US',page_path:location.pathname,transport_type:'beacon'});
}
for(const group of groups){
 const id=group.dataset.npFindProduct;if(!valid(id))continue;
 const save=group.querySelector('[data-np-find-save]'),copy=group.querySelector('[data-np-find-copy]'),share=group.querySelector('[data-np-find-share]'),status=group.querySelector('[role=status]');
 save.hidden=false;
 save.addEventListener('click',()=>{
  const current=read(),was=current.has(id);
  if(was)current.delete(id);else current.add(id);
  if(!write(current)){status.textContent=t('Não foi possível salvar neste navegador.','Could not save in this browser.');return}
  refresh();status.textContent=was?t('Removido dos favoritos.','Removed from your saved products.'):t('Salvo nos favoritos deste navegador.','Saved in this browser.');
  signal(was?'unsave':'save',id);
 });
 share.addEventListener('click',()=>signal('whatsapp_open',id));
 if(window.isSecureContext&&navigator.clipboard?.writeText){
  copy.hidden=false;
  copy.addEventListener('click',async()=>{
   try{await navigator.clipboard.writeText(copy.dataset.npFindCopy);status.textContent=t('Link copiado!','Link copied!');signal('copy_link',id)}
   catch{status.textContent=t('Não foi possível copiar o link.','Could not copy the link.')}
  });
 }
}
window.addEventListener('storage',event=>{if(event.key===key||event.key===null)refresh()});
window.addEventListener('pageshow',refresh);
refresh();
})();
