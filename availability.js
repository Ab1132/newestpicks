(()=>{
 if(typeof document==='undefined'||!document.body||!document.querySelectorAll)return;
 const br=location.pathname.startsWith('/br/'),data=(/*WARNINGS*/{})[br?'BR':'US'];
 const active=Object.entries(data).filter(([,day])=>Date.now()<Date.parse(day)+172800000);
 if(!active.length)return;
 const format=new Intl.DateTimeFormat(br?'pt-BR':'en-US',{timeZone:'UTC'});
 function inspect(root){
  if(!root.querySelectorAll)return;
  const links=[...root.querySelectorAll('a[href*="/dp/"]')];
  if(root.matches?.('a[href*="/dp/"]'))links.push(root);
  for(const link of links){
   const match=active.find(([id])=>link.pathname.split('/').includes(id));
   if(!match||link.closest('#np-mobile-buy')||!['amazon.com','www.amazon.com','amazon.com.br','www.amazon.com.br'].includes(link.hostname))continue;
   const group=link.closest('article')||link.parentElement;
   if(group.querySelector('[data-stock-note="'+match[0]+'"]'))continue;
   const day=format.format(Date.parse(match[1]));
   const note=document.createElement('small');
   note.dataset.stockNote=match[0];
   note.style.cssText='display:block;color:#80410b;background:#fff3da;padding:8px;border-radius:8px;font:600 13px/1.4 system-ui;white-space:normal';
   note.textContent=br?'FarejaPreço indicou falta de estoque em '+day+'. Confira na loja.':'TrackPin showed this item out of stock on '+day+'. Check Amazon for updates.';
   link.before(note);
  }
 }
 inspect(document);
 new MutationObserver(changes=>{for(const change of changes)for(const el of change.addedNodes)if(el.nodeType===1)inspect(el)}).observe(document.body,{subtree:true,childList:true});
})();
