// Shared by both catalog filters, their facet counts, and the search dropdown.
function shoppingKey(value){
 return String(value??'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
  .replace(/(\d),(?=\d)/g,'$1.')
  .replace(/\bair[\s-]*fryers?\b|\bfritadeira(?:s)? (?:sem oleo|a ar)\b/g,'airfryer')
  .replace(/\busb[\s-]*c\b/g,'usbc').replace(/\bwi[\s-]*fi\b/g,'wifi')
  .replace(/\bblu[\s-]*tooth\b/g,'bluetooth').replace(/\bhydro\s+jug\b/g,'hydrojug')
  .replace(/\b(\d+(?:\.\d+)?)\s*-?\s*(litros?|liters?|litres?|volts?|watts?|ounces?|fl\s*oz|oz|mah|ml|kg|gb|tb|hz|mm|cm|qt|lb|w|v|l)\b/g,
   (_,n,u)=>n+(/^(lit)/.test(u)?'l':/^volt/.test(u)?'v':/^watt/.test(u)?'w':/^(fl|ounce)/.test(u)?'oz':u))
  .replace(/\.(?!\d)|[^a-z0-9.]+/g,' ').replace(/\s+/g,' ').trim();
}
function shoppingTerms(value){
 return shoppingKey(value).split(' ').filter(w=>w&&!['de','da','do','das','dos','para','com','the','for','of','a','an'].includes(w));
}
function shoppingMatch(key,words,id){
 return words.every(w=>{
  if(/^\d+(?:\.\d+)?(?:[a-z]+)?$/.test(w)){
   // Capacity, voltage and model numbers must not match inside other numbers or IDs.
   return (' '+key+' ').includes(' '+w+' ') || (/^\d+$/.test(w)&&key.split(' ').some(t=>t.startsWith(w)&&/^[a-z]/.test(t.slice(w.length))));
  }
  if(w==='fritadeira'||w==='fritadeiras')return key.includes('airfryer')||key.includes('fritadeira');
  return key.includes(w)||(w.length>=5&&String(id||'').toLowerCase().includes(w));
 });
}
function shoppingRow(row){
 return row.searchKey||(row.searchKey=shoppingKey(row.t+' '+(row.keywords||'')+' '+(row.id?row.cat:'')));
}
