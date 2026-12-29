const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const code=fs.readFileSync(path.join(__dirname,'../find-actions.js'),'utf8');
function element(){return {hidden:true,attrs:{},dataset:{},events:{},textContent:'',setAttribute(k,v){this.attrs[k]=v},addEventListener(k,fn){this.events[k]=fn}}}
async function test(br){
 const key=br?'np_saved_br':'np_saved_v1',old='OLD0000000',id='TEST000001',save=element(),copy=element(),share=element(),status=element(),counter=element(),events=[],windowEvents={};
 const group={dataset:{npFindProduct:id},querySelector(q){return {'[data-np-find-save]':save,'[data-np-find-copy]':copy,'[data-np-find-share]':share,'[role=status]':status}[q]}};
 const storage={[key]:JSON.stringify([old])};
 let clipboard='';
 copy.dataset.npFindCopy='https://www.newestpicks.com/product/test000001/?utm_source=copy_link';
 const ctx={location:{pathname:br?'/br/achadinhos/':'/finds/'},document:{querySelectorAll(q){return q.includes('product')?[group]:[counter]}},localStorage:{getItem:k=>storage[k],setItem:(k,v)=>storage[k]=v},navigator:{clipboard:{writeText:async s=>{clipboard=s}}},window:{isSecureContext:true,gtag:(...args)=>events.push(args),addEventListener:(k,fn)=>windowEvents[k]=fn}};
 vm.runInNewContext(code,ctx);
 assert.equal(save.hidden,false);assert.equal(save.attrs['aria-pressed'],'false');assert.ok(counter.textContent.includes('(1)'));
 save.events.click();assert.deepEqual(JSON.parse(storage[key]),[old,id]);assert.equal(save.attrs['aria-pressed'],'true');assert.ok(counter.textContent.includes('(2)'));
 await copy.events.click();assert.equal(clipboard,copy.dataset.npFindCopy);share.events.click();
 save.events.click();assert.deepEqual(JSON.parse(storage[key]),[old]);assert.equal(save.attrs['aria-pressed'],'false');
 storage[key]=JSON.stringify([old,id]);windowEvents.storage({key});assert.equal(save.attrs['aria-pressed'],'true');
 assert.deepEqual(events.map(e=>e[2].find_action),['save','copy_link','whatsapp_open','unsave']);
}
(async()=>{await test(false);await test(true);console.log('Find actions: US/BR shared saved lists, copy, WhatsApp intent, storage refresh passed')})().catch(e=>{console.error(e);process.exitCode=1});
