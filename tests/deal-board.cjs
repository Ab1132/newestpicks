/* Test the actual browser script against a minimal DOM contract. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require('node:path').join(__dirname,'../deal_board.js'),'utf8');
async function main(){
  const selector = {value:'all',addEventListener(type,fn){this.change=fn;}};
  const controls = {hidden:true,querySelector:()=>selector};
  const status = {textContent:''};
  function card(id,amount,recent,demand){
    const button={hidden:true,addEventListener(type,fn){this.click=fn;}};
    return {id,dataset:{dealAmount:String(amount),dealRecent:String(recent),dealDemand:String(demand)},hidden:false,button,querySelector:()=>button};
  }
  const cards=[card('pick-A',9000,1,1),card('pick-B',1800,0,0),card('pick-C',4500,1,4)];
  let order=cards.slice();
  const list={querySelectorAll:()=>cards,append(c){order=order.filter(x=>x!==c);order.push(c);}};
  const document={documentElement:{lang:'en-US'},getElementById(id){return {'np-deal-board':{},'np-deal-list':list,'np-deal-controls':controls,'np-deal-status':status}[id]}};
  let copied='';
  vm.runInNewContext(source,{document,navigator:{clipboard:{writeText:async s=>{copied=s;}}},window:{isSecureContext:true},location:{origin:'https://www.newestpicks.com',pathname:'/price-checks/'},URL});
  assert.equal(controls.hidden,false);
  assert.equal(status.textContent,'3 of 3 finds');
  selector.value='recent';selector.change();assert.deepEqual(cards.map(c=>c.hidden),[false,true,false]);
  selector.value='budget:2500';selector.change();assert.deepEqual(cards.map(c=>c.hidden),[true,false,true]);
  selector.value='lowest';selector.change();assert.deepEqual(order.map(c=>c.id),['pick-B','pick-C','pick-A']);
  selector.value='demand';selector.change();assert.deepEqual(order.map(c=>c.id),['pick-C','pick-A','pick-B']);
  selector.value='all';selector.change();assert.deepEqual(order.map(c=>c.id),['pick-A','pick-B','pick-C']);
  await cards[0].button.click();assert.equal(copied,'https://www.newestpicks.com/price-checks/?utm_source=copy_link&utm_medium=social_share&utm_campaign=daily_finds#pick-A');
  console.log('Deal board: recent filter, budget, price order, real click ranking, reset and copy link passed');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
