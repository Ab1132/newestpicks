'use strict';
// Read-only, bounded official price lookups. No scraping or unauthenticated fallback.
const curated = require('../catalog_br_curated.json');
const seed = [["amazon","B0DGLXRFXB","asin"],["amazon","B0BPP8DRKL","asin"],["amazon","B0F99ZZV44","asin"],["amazon","B0FNV6GP6K","asin"],["amazon","B0H4HKXMFH","asin"],["amazon","B0HDYHWNGM","asin"],["ml","MLB22530387","catalog"],["ml","MLB65839916","catalog"],["amazon","B0GY8QSDYS","asin"],["amazon","B076PQYBN3","asin"],["amazon","B0DY364D4K","asin"],["amazon","B0DY2MB9WT","asin"],["amazon","B0B8QYKJW2","asin"],["amazon","B0FRCM6QZS","asin"],["amazon","B0D369SKPK","asin"],["amazon","B0C2JFGFK9","asin"],["amazon","B0D98VK8PP","asin"],["amazon","B0GT6LHMSC","asin"],["amazon","B0FQWGG5QV","asin"],["amazon","B07CTN7X2Y","asin"],["amazon","B08XQWLDKP","asin"],["amazon","B0DK7X4DPD","asin"],["amazon","B0DVCJ3JSQ","asin"],["amazon","B0F3PQHWTZ","asin"],["amazon","B0H7L9RK6S","asin"],["amazon","B0CJ9RGJ18","asin"],["amazon","B0FC5SJNQX","asin"],["amazon","B08TMCHQJM","asin"],["amazon","B089Y8BR2P","asin"],["amazon","B0C6KJ3R71","asin"],["amazon","B0F8VX632S","asin"],["amazon","B0CRHVRZWY","asin"],["amazon","B0C37GPH4B","asin"],["ml","MLB56669422","catalog"],["ml","MLB18610706","catalog"],["amazon","B0FPPJF4Y7","asin"],["amazon","B0DYVNRG3B","asin"],["amazon","B0GVT85MNH","asin"],["amazon","B0FTCYVMVC","asin"],["amazon","B0GVT89H5W","asin"],["amazon","B0GVT1T3PB","asin"],["amazon","B0H85974N5","asin"],["amazon","B0GVT7QXF7","asin"],["amazon","B0FPJ5GYPG","asin"],["amazon","B0BBWJH1P8","asin"],["amazon","B0BBWH1R8H","asin"],["amazon","B0DBR3DZWG","asin"],["amazon","B0FD2LGBZF","asin"],["amazon","B0DBR9RZLV","asin"],["amazon","B0DBR6TRZQ","asin"],["amazon","B0D9HJNR5W","asin"],["amazon","B0H6QJG8FK","asin"],["amazon","B0D9HL9WKZ","asin"],["amazon","B0CCQG7RS8","asin"],["amazon","B0G2T157KF","asin"],["amazon","B0DJDLS8Q1","asin"],["amazon","B07FTNFM4T","asin"],["amazon","B0DVZSG8D5","asin"],["amazon","B0F8BR2H6Z","asin"],["amazon","B07RK4HST7","asin"],["amazon","B0CQKCQZL7","asin"],["amazon","B0CLDRS18S","asin"],["amazon","B0CTGD2SJY","asin"],["amazon","B08Y1CYNF3","asin"],["amazon","B0BMKJ9HGT","asin"],["amazon","B0BKPYLT73","asin"],["amazon","B0F7CDZ7SB","asin"],["amazon","B0CFFD7K4F","asin"],["amazon","B0CRTYZG5C","asin"],["amazon","B0CGBCK7MW","asin"],["amazon","B093QNKSYR","asin"]];
const known = new Map(seed.map(([store,id,kind])=>[store+':'+id,kind]));
for(const p of curated){
 if(p.store==='ml' && /^MLB\d{6,12}$/.test(p.id))known.set('ml:'+p.id,/\/p\/MLB\d+/.test(p.source)?'catalog':'item');
 if(p.store==='amazon' && /^[A-Z0-9]{10}$/.test(p.id))known.set('amazon:'+p.id,'asin');
}
const config=()=>({amazon:!!(process.env.AMAZON_BR_CREATORS_CLIENT_ID&&process.env.AMAZON_BR_CREATORS_CLIENT_SECRET),ml:!!(process.env.MERCADOLIVRE_ACCESS_TOKEN||process.env.MELI_ACCESS_TOKEN)});
function cents(n,currency){if(currency!=='BRL'||typeof n!=='number'||!Number.isFinite(n)||n<=0||n>1000000)return null;return Math.round(n*100);}
function offer(amount,reference,source){if(!Number.isSafeInteger(amount)||amount<=0)return null;return {price:amount,reference:Number.isSafeInteger(reference)&&reference>amount?reference:null,checkedAt:new Date().toISOString(),source};}
function parseAmazon(row){
 const offers=(row.offersV2?.listings||[]).filter(x=>x.isBuyBoxWinner===true&&x.violatesMAP!==true&&String(x.condition?.value).toLowerCase()==='new'&&x.availability?.type==='IN_STOCK'&&(!x.dealDetails||x.dealDetails.accessType==='ALL'));
 if(offers.length!==1)return null;
 const x=offers[0],p=x.price||{},deal=x.dealDetails||{};
 if(deal.endTime&&(!Number.isFinite(Date.parse(deal.endTime))||Date.parse(deal.endTime)<=Date.now()))return null;
 if(deal.startTime&&(!Number.isFinite(Date.parse(deal.startTime))||Date.parse(deal.startTime)>Date.now()))return null;
 return offer(cents(p.money?.amount,p.money?.currency),cents(p.savingBasis?.money?.amount,p.savingBasis?.money?.currency),'amazon');
}
function parseML(p){return offer(cents(p.amount,p.currency_id),cents(p.regular_amount,p.currency_id),'ml');}
async function json(url,options={}){
 const r=await fetch(url,{...options,signal:AbortSignal.timeout(6000)});
 if(!r.ok)throw Error('provider_http_'+r.status);
 return r.json();
}
let access=null,expires=0;
async function amazon(ids){
 if(!access||Date.now()>=expires){
  const t=await json('https://api.amazon.com/auth/o2/token',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({grant_type:'client_credentials',client_id:process.env.AMAZON_BR_CREATORS_CLIENT_ID,client_secret:process.env.AMAZON_BR_CREATORS_CLIENT_SECRET,scope:'creatorsapi::default'})});
  if(!t.access_token)throw Error('authentication');access=t.access_token;expires=Date.now()+Math.max(0,(Number(t.expires_in||300)-60)*1000);
 }
 const data=await json('https://creatorsapi.amazon/catalog/v1/getItems',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+access,'x-marketplace':'www.amazon.com.br'},body:JSON.stringify({itemIds:ids,itemIdType:'ASIN',marketplace:'www.amazon.com.br',partnerTag:'newestpicks-20',condition:'New',currencyOfPreference:'BRL',resources:['offersV2.listings.price','offersV2.listings.availability','offersV2.listings.condition','offersV2.listings.dealDetails','offersV2.listings.isBuyBoxWinner','offersV2.listings.type']})});
 const out={};for(const row of data.itemsResult?.items||[]){if(ids.includes(row.asin)){const p=parseAmazon(row);if(p)out[row.asin]=p;}}return out;
}
async function ml(id){
 const headers={Authorization:'Bearer '+(process.env.MERCADOLIVRE_ACCESS_TOKEN||process.env.MELI_ACCESS_TOKEN)};
 let itemId=id;
 if(known.get('ml:'+id)==='catalog'){
  const p=await json('https://api.mercadolibre.com/products/'+id,{headers});
  const w=p.buy_box_winner;
  if(p.id!==id||p.status!=='active'||!w||!/^MLB\d{6,12}$/.test(w.item_id)||w.currency_id!=='BRL'||w.condition!=='new')return null;
  itemId=w.item_id;
 }
 const item=await json('https://api.mercadolibre.com/items/'+itemId,{headers});
 if(item.id!==itemId||item.status!=='active'||item.condition!=='new'||item.currency_id!=='BRL')return null;
 if(known.get('ml:'+id)==='catalog'&&item.catalog_product_id!==id)return null;
 const p=await json('https://api.mercadolibre.com/items/'+itemId+'/sale_price?context=channel_marketplace',{headers});
 return parseML(p);
}
async function handler(req,res){
 if(req.method!=='GET'){res.setHeader('Allow','GET');return res.status(405).json({error:'method_not_allowed'});}
 const q=req.query||{},enabled=config();
 res.setHeader('X-Content-Type-Options','nosniff');
 if(q.status==='1'){res.setHeader('Cache-Control','no-store');return res.status(200).json({enabled});}
 const store=q.store;
 if(!['amazon','ml'].includes(store)||typeof q.ids!=='string'||q.ids.length>160)return res.status(400).json({error:'invalid_request'});
 const ids=[...new Set(q.ids.split(','))].sort();
 if(!ids.length||ids.length>(store==='amazon'?10:4)||ids.some(id=>!known.has(store+':'+id)))return res.status(400).json({error:'invalid_product'});
 if(!enabled[store]){res.setHeader('Cache-Control','no-store');return res.status(503).json({error:'provider_not_configured',store});}
 try{
  const prices=store==='amazon'?await amazon(ids):Object.fromEntries((await Promise.all(ids.map(async id=>[id,await ml(id).catch(()=>null)]))).filter(([,p])=>p));
  res.setHeader('Cache-Control',Object.keys(prices).length?'public, max-age=0, s-maxage=3600':'no-store');
  return res.status(200).json({prices});
 }catch(e){res.setHeader('Cache-Control','no-store');return res.status(502).json({error:'provider_unavailable',store});}
}
module.exports=handler;
module.exports.parseAmazon=parseAmazon;
module.exports.parseML=parseML;
module.exports.offer=offer;
module.exports.known=known;
