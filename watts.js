(() => {
  'use strict';
  const panel = document.getElementById('np-watts');
  if (!panel) return;
  const br = panel.lang === 'pt-BR';
  const fields = Array.from(panel.querySelectorAll('input'));
  const output = panel.querySelector('output');
  function update() {
    if (fields.some(field => !field.validity.valid)) {
      output.textContent = br ? 'Digite valores inteiros de 1 a 999 W.' : 'Enter whole numbers from 1 to 999 W.';
      return;
    }
    const [a,b,x,y] = fields.map(field => field.valueAsNumber);
    let text = br ? 'Meta de ' + (a+b) + ' W. ' : 'Target of ' + (a+b) + ' W. ';
    if (a<=x && b<=y) text += br ? 'As duas portas atendem às metas de potência informadas.' : 'Both ports meet the wattage targets you entered.';
    else if (a<=y && b<=x) text += br ? 'Inverta as portas para atingir as duas metas de potência.' : 'Swap the ports to meet both wattage targets.';
    else {
      const gaps = [a-x,b-y].map((gap,i)=>gap>0 ? (br ? 'Faltam ' + gap + ' W na porta ' : 'Short by '+gap+' W on port ')+(i+1)+'.' : '');
      text += gaps.filter(Boolean).join(' ');
    }
    output.textContent = text;
  }
  panel.addEventListener('input',update);
  update();
  panel.hidden = false;
})();
