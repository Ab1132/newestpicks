/* Progressive enhancement: all picks and purchase links work without JS. */
(() => {
  const board = document.getElementById('np-deal-board');
  if (!board) return;
  const list = document.getElementById('np-deal-list'), controls = document.getElementById('np-deal-controls');
  const cards = Array.from(list.querySelectorAll('[data-deal-amount]'));
  const br = document.documentElement.lang === 'pt-BR';
  const status = document.getElementById('np-deal-status');
  const filter = controls.querySelector('select');
  controls.hidden = false;
  function render() {
    const mode = filter.value, limit = Number(mode.split(':')[1]);
    const ordered = mode === 'demand' ? cards.slice().sort((a,b) => Number(b.dataset.dealDemand||0) - Number(a.dataset.dealDemand||0)) : mode === 'lowest' ? cards.slice().sort((a,b) => Number(a.dataset.dealAmount) - Number(b.dataset.dealAmount)) : cards;
    let visible = 0;
    for (const card of ordered) {
      const show = mode === 'recent' ? card.dataset.dealRecent === '1' :
        mode.startsWith('budget:') ? Number(card.dataset.dealAmount) <= limit : true;
      card.hidden = !show;
      if (show) visible++;
      list.append(card);
    }
    status.textContent = br ? visible + ' de ' + cards.length + ' achadinhos' : visible + ' of ' + cards.length + ' finds';
    if (!visible) status.textContent += br ? ' — teste outro filtro.' : ' — try a different filter.';
  }
  filter.addEventListener('change', render);
  for (const card of cards) {
    const button = card.querySelector('[data-copy-pick]');
    if (!button || !navigator.clipboard || !window.isSecureContext) continue;
    button.hidden = false;
    button.addEventListener('click', async () => {
      const url = new URL(location.pathname, location.origin);
      url.searchParams.set('utm_source','copy_link');
      url.searchParams.set('utm_medium','social_share');
      url.searchParams.set('utm_campaign','daily_finds');
      url.hash = card.id;
      try {
        await navigator.clipboard.writeText(url.href);
        button.textContent = br ? 'Link copiado!' : 'Link copied!';
      } catch (_) {
        button.textContent = br ? 'Não foi possível copiar' : 'Could not copy';
      }
    });
  }
  render();
})();
