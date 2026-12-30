/* Use only the generated canonical URL, never visitor-supplied query values. */
(function(){
 'use strict';
 const br=document.documentElement.lang==='pt-BR';
 for(const box of document.querySelectorAll('[data-np-guide-share]')){
   const copy=box.querySelector('button'),status=box.querySelector('[role=status]');
   const measure=channel=>{
     if(typeof window.gtag==='function')window.gtag('event','share',{method:channel,content_type:'guide',item_id:location.pathname,market:br?'BR':'US'});
   };
   box.querySelector('a').addEventListener('click',()=>measure('whatsapp'));
   copy.hidden=false;
   copy.addEventListener('click',async()=>{
     try{
       await navigator.clipboard.writeText(copy.dataset.url);
       status.textContent=br?'Link copiado.':'Link copied.';
       measure('copy_link');
     }catch{
       const field=document.createElement('input');
       field.readOnly=true;field.value=copy.dataset.url;field.setAttribute('aria-label',br?'Link para copiar':'Copy this link');
       status.replaceChildren(field);field.focus();field.select();
     }
   });
 }
})();
