/* NewestPicks: measure outbound affiliate clicks in the connected GA4 web stream.
   Kept separate from existing GTM custom events; never sends coupon codes, prices,
   visitor-entered search text, or query parameters to Analytics. */
(function(){
  'use strict';
  if(window.__newestPicksAffiliateAnalyticsLoaded)return;
  window.__newestPicksAffiliateAnalyticsLoaded=true;
  const measurementId='G-T8EWC5BSV9';
  window.dataLayer=window.dataLayer||[];
  window.gtag=window.gtag||function(){window.dataLayer.push(arguments);};
  window.gtag('js',new Date());
  // The site already receives page views through GTM. Avoid sending them twice.
  window.gtag('config',measurementId,{send_page_view:false});
  const script=document.createElement('script');
  script.async=true;
  script.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(measurementId);
  document.head.appendChild(script);
  // Fixed campaign IDs, never unique to a person. Remember only the coarse
  // acquisition channel within the tab, not a visitor ID or a history.
  const tags={
    US:{base:'newestpicks20-20',seo:'newestpicks20-20',facebook:'newestpicks20-20',instagram:'newestpicks20-20',youtube:'newestpicks20-20',pinterest:'newestpicks20-20',threads:'newestpicks20-20'},
    BR:{base:'newestpicks-20',seo:'newestpicks-20',facebook:'newestpicks-20',instagram:'newestpicks-20',youtube:'newestpicks-20',pinterest:'newestpicks-20',threads:'newestpicks-20'}
  };
  const sources={google:'seo',bing:'seo',yahoo:'seo',duckduckgo:'seo',seo:'seo',organic:'seo',facebook:'facebook',fb:'facebook',instagram:'instagram',ig:'instagram',youtube:'youtube',yt:'youtube',pinterest:'pinterest',pin:'pinterest',threads:'threads',whatsapp:'whatsapp',telegram:'telegram',rss:'rss',copy_link:'copy_link'};
  // Distribution channels are independent of Associates tracking IDs. Do not
  // make up new tags for shared links; carry only a fixed channel label.
  const knownChannels=new Set(Object.values(sources));
  const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  const normalize=v=>String(v||'').trim().toLowerCase();
  const isHost=(host,domain)=>host===domain||host.endsWith('.'+domain);
  function channel(){
    const key='np_campaign_channel_v1';
    let current=''; let known=false;
    try{
      const page=new URL(location.href);
      if(page.searchParams.has('utm_source')){
        const source=normalize(page.searchParams.get('utm_source'));
        const medium=normalize(page.searchParams.get('utm_medium'));
        current=own(sources,source)?sources[source]:'';
        if(current==='seo'&&/^(cpc|ppc|paid|paidsearch|paid_search)$/.test(medium))current='';
        known=true;
      }else if(document.referrer){
        const host=new URL(document.referrer).hostname.toLowerCase();
        if(!isHost(host,'newestpicks.com')){
          known=true;
          if(isHost(host,'facebook.com')||isHost(host,'fb.com'))current='facebook';
          else if(isHost(host,'instagram.com'))current='instagram';
          else if(isHost(host,'threads.net')||isHost(host,'threads.com'))current='threads';
          else if(isHost(host,'youtube.com')||isHost(host,'youtu.be'))current='youtube';
          else if(isHost(host,'pinterest.com')||isHost(host,'pinterest.com.br')||isHost(host,'pin.it'))current='pinterest';
          else if(isHost(host,'whatsapp.com')||isHost(host,'wa.me'))current='whatsapp';
          else if(isHost(host,'t.me')||isHost(host,'telegram.org'))current='telegram';
          else if(/^(?:[a-z0-9-]+\.)*google\.(?:com(?:\.br)?|[a-z]{2}|co\.[a-z]{2})$/.test(host)||isHost(host,'bing.com')||isHost(host,'duckduckgo.com')||isHost(host,'yahoo.com'))current='seo';
        }
      }
      if(known){
        if(current)window.sessionStorage?.setItem(key,current);
        else window.sessionStorage?.removeItem(key);
      }else{
        const stored=window.sessionStorage?.getItem(key);
        if(stored&&knownChannels.has(stored))current=stored;
      }
    }catch(_){}
    return current;
  }
  const campaignChannel=channel();
  // Attribute only known public topic anchors, never arbitrary URL fragments.
  const topics=['printing','engine','pullback','sound','kitchen'];
  const videoPage=/^\/(?:br\/)?videos\/?$/.test(location.pathname);
  function topicFor(anchor){
    if(!videoPage)return '';
    const section=anchor?.closest?.('.np-topic');
    const id=section?.id||section?.closest?.('[id]')?.id;
    if(topics.includes(id))return id;
    return !section&&topics.includes(location.hash.slice(1))?location.hash.slice(1):'';
  }
  if(videoPage){
    const report=()=>{
      const topic=topicFor();
      if(topic)window.gtag('event','np_video_topic_view',{send_to:measurementId,video_topic:topic,market:location.pathname.startsWith('/br/')?'BR':'US'});
    };
    report();
    window.addEventListener('hashchange',report);
  }
  function amazonMarket(url){
    const host=url.hostname.toLowerCase();
    if(url.protocol!=='https:')return '';
    if(host==='amazon.com'||host==='www.amazon.com')return 'US';
    if(host==='amazon.com.br'||host==='www.amazon.com.br')return 'BR';
    return '';
  }
  function tagLink(a){
    if(!campaignChannel||!a||!a.href)return;
    try{
      const url=new URL(a.href,location.href), market=amazonMarket(url);
      if(!market||url.searchParams.get('tag')!==tags[market].base)return;
      const tag=tags[market][campaignChannel];
      if(!tag)return;
      url.searchParams.set('tag',tag);
      a.href=url.href;
    }catch(_){}
  }
  function prepareLink(event){
    const a=event.target&&event.target.closest&&event.target.closest('a[href]');
    tagLink(a);
  }
  function destination(a){
    if(!a||!a.href)return null;
    let url;
    try{url=new URL(a.href,location.href)}catch(_){return null}
    if(url.protocol!=='https:')return null;
    const host=url.hostname.toLowerCase();
    if((host==='amazon.com'||host==='www.amazon.com')&&Object.values(tags.US).includes(url.searchParams.get('tag')))
      return {market:'US',network:'amazon',tracking_id:url.searchParams.get('tag'),asin:(url.pathname.match(/\/dp\/([a-z0-9]{10})/i)||[])[1]||''};
    if((host==='amazon.com.br'||host==='www.amazon.com.br')&&Object.values(tags.BR).includes(url.searchParams.get('tag')))
      return {market:'BR',network:'amazon',tracking_id:url.searchParams.get('tag'),asin:(url.pathname.match(/\/dp\/([a-z0-9]{10})/i)||[])[1]||''};
    if(a.dataset&&a.dataset.affiliate==='true'&&a.dataset.store==='ml'&&
       (host==='mercadolivre.com.br'||host.endsWith('.mercadolivre.com.br')||
        host==='mercadolivre.com'||host.endsWith('.mercadolivre.com')||host==='meli.la'))
      return {market:'BR',network:'mercadolivre',asin:''};
    return null;
  }
  // A positive signal of browser interaction, not a claim that the visitor
  // is human. Never classify a city, IP address or device as a bot.
  // Count once per tab session when storage is available.
  const interactionKey='np_interaction_v1';
  let interactionSent=false;
  try{interactionSent=window.sessionStorage?.getItem(interactionKey)==='1';}catch(_){}
  function recordInteraction(event){
    if(event.isTrusted!==true||interactionSent)return;
    if(event.type==='keydown'&&(event.repeat||['Shift','Control','Alt','Meta','Escape'].includes(event.key)))return;
    interactionSent=true;
    try{window.sessionStorage?.setItem(interactionKey,'1');}catch(_){}
    window.gtag('event','np_verified_interaction',{
      send_to:measurementId,
      market:/^\/br(?:\/|$)/.test(location.pathname)?'BR':'US',
      campaign_channel:campaignChannel||'unknown',
      interaction_type:event.type,
      transport_type:'beacon'
    });
  }
  function recordClick(event){
    // Synthetic DOM clicks are not a valid affiliate conversion.
    if(event.isTrusted===false)return;
    if(event.type==='auxclick'&&event.button!==1)return;
    recordInteraction(event);
    const a=event.target&&event.target.closest&&event.target.closest('a[href]');
    if(a&&a.dataset&&/^[A-Z0-9]{10}$/.test(a.dataset.curatedAsin||'')&&
       (a.dataset.curatedAction==='details'||a.dataset.curatedAction==='amazon')){
      window.gtag('event','curated_product_click',{
        send_to:measurementId,
        product_asin:a.dataset.curatedAsin,
        click_target:a.dataset.curatedAction,
        market:location.pathname.startsWith('/br/')?'BR':'US',
        page_path:location.pathname,
        transport_type:'beacon'
      });
    }
    // Track the step before the affiliate exit, without recording visitor search text.
    if(a&&a.href){
      try{
        const url=new URL(a.href,location.href);
        if(a.dataset?.npShortcut && url.origin===new URL(location.href).origin){
          window.gtag('event','np_shortcut_click',{send_to:measurementId,page_path:location.pathname,shortcut_target:url.pathname+(/^#\/(?:all|catalogo)\?(?:store=amazon&)?(?:budget|min)=\d{1,3}$/.test(url.hash)?url.hash:''),market:location.pathname.startsWith('/br/')?'BR':'US',transport_type:'beacon'});
        }
        const local=url.origin===new URL(location.href).origin;
        const detail=local&&url.hash.match(/^#\/(deal|produto)\/([a-z0-9_-]{1,80})$/i);
        if(detail)window.gtag('event','product_detail_click',{
          send_to:measurementId,product_id:detail[2],market:detail[1]==='produto'?'BR':'US',
          page_path:location.pathname,transport_type:'beacon'
        });
        const brItem=url.pathname.match(/^\/br\/produto\/([a-z0-9]{10})\/?$/i);
        if(local&&brItem)window.gtag('event','product_detail_click',{
          send_to:measurementId,product_asin:brItem[1].toUpperCase(),market:'BR',
          page_path:location.pathname,transport_type:'beacon'
        });
        const product=url.pathname.match(/^\/product\/([a-z0-9]{10})\/?$/i);
        if(product&&url.origin===new URL(location.href).origin){
          window.gtag('event','product_detail_click',{
            send_to:measurementId,
            product_asin:product[1].toUpperCase(),
            market:'US',
            page_path:location.pathname,
            transport_type:'beacon'
          });
        }
      }catch(_){}
    }
    tagLink(a);
    recordExit(a);
  }
  // Only the first reveal calls this, synchronously in the original gesture.
  // A copy, a rejected URL or a blocked popup is not an outbound click.
  const handledCoupons=new WeakSet();
  window.npOpenCoupon=function(event,href){
    if(event?.type!=='click'||event.isTrusted!==true||handledCoupons.has(event))return;
    const link={href};
    tagLink(link);
    const info=destination(link);
    if(info?.network!=='amazon')return;
    handledCoupons.add(event);
    let tab;
    try{
      tab=window.open('about:blank','_blank');
      if(tab){
        // Ask from the same-origin blank tab while it still has an opener.
        // Browser preferences ultimately determine which tab is selected.
        try{
          const request=tab.document.createElement('script');
          request.textContent='if(window.opener) window.opener.focus()';
          tab.document.head.appendChild(request);
          request.remove();
        }catch(_){}
        try{tab.blur();}catch(_){}
        try{window.focus();}catch(_){}
        tab.opener=null;
        tab.location.replace(link.href);
      }
    }catch(_){
      try{tab?.close();}catch(_){}
      tab=null;
    }
    if(!tab){
      window.gtag('event','np_coupon_blocked',{send_to:measurementId,market:info.market});
      return;
    }
    try{window.focus();}catch(_){}
    recordExit(link,true);
  };
  // Coupon handoff stays in the new tab only. Never put a code in a URL or analytics.
  function installCouponDialog(){
    if(!document.querySelector('button[data-br-reveal],button[data-coupon-code],button.codebutton[data-asin]') &&
       !['/','/br/','/amazon-coupons/','/br/cupons/'].includes(location.pathname) &&
       !sessionStorageSafePending())return;
    function sessionStorageSafePending(){
      try{return !!sessionStorage.getItem('np.pendingCoupon.v1')}catch(_){return false}
    }
    const selector='button[data-br-reveal],button[data-coupon-code],button.codebutton[data-asin]';
    const br=location.pathname.startsWith('/br/');
    const tr=(pt,en)=>br?pt:en;
    const key='np.pendingCoupon.v1';
    const label=tr('Revelar código','Show code');
    const note=tr('Revelar e abrir Amazon ↗','Show code & open Amazon ↗');
    function valid(item){
      const info=destination(item);
      return info?.network==='amazon' && info.market===(br?'BR':'US') &&
        typeof item.code==='string' && item.code.length>0 && item.code.length<=100;
    }
    function offer(button){
      const data=button.dataset;
      const product=data.asin && typeof products!=='undefined' && Array.isArray(products)
        ? products.find(p=>p.asin===data.asin) : null;
      const anchor=button.parentElement.querySelector('a[href*="amazon.com"]');
      const item={code:data.brReveal||data.couponCode||product?.promo?.code,
                  href:product?.url||anchor?.href};
      tagLink(item);
      return valid(item)?item:null;
    }
    const styles=document.createElement('style');
    styles.textContent=`
      button.np-ticket{display:flex!important;flex-wrap:wrap;align-items:center;justify-content:center;gap:5px 9px;width:100%;padding:10px 6px!important;background:#195445!important;color:white!important;border:0!important;border-radius:10px;line-height:1.25;cursor:pointer}
      .np-ticket b{font:700 14px monospace;letter-spacing:1px;background:#fff4cd;color:#263732;padding:5px 7px;border-radius:5px;border-left:2px dashed #b99a54}
      .np-ticket small{flex:0 0 100%;color:#fff;font:500 12px system-ui}
      .np-ticket:hover{filter:brightness(1.12)}
      .np-ticket:focus-visible,.np-redeem :focus-visible{outline:3px solid #de9227;outline-offset:3px}
      dialog.np-redeem{box-sizing:border-box;width:min(420px,93vw);max-height:90dvh;overflow:auto;margin:auto;padding:26px;border:0;border-radius:20px;background:white;color:#193a32;text-align:center;font:15px/1.45 system-ui;box-shadow:0 18px 75px #001c2644}
      .np-redeem::backdrop{background:#0c212aba}
      .np-redeem h2{font:750 23px/1.2 system-ui;margin:0 0 12px;color:inherit}
      .np-redeem strong{display:block;padding:16px 6px;margin:18px 0;background:#f2f8f4;border:2px dashed #8bb3a2;border-radius:12px;font:800 26px monospace;letter-spacing:2px;overflow-wrap:anywhere;user-select:all}
      .np-redeem button,.np-redeem a{box-sizing:border-box;display:block;width:100%;margin:9px 0;padding:13px;border:0;border-radius:10px;background:#195445;color:white;font:700 15px system-ui;cursor:pointer;text-decoration:none}
      .np-redeem a{background:#ffda76;color:#27230f}
      .np-redeem small{display:block;color:#536562;margin-top:16px}
      .np-redeem button:last-child{background:transparent;color:#195445;margin-bottom:0}
    `;
    document.head.append(styles);
    function decorate(button){
      if(button.classList.contains('np-ticket'))return;
      const item=offer(button);
      if(!item)return;
      button.classList.add('np-ticket');
      button.removeAttribute('aria-expanded');
      button.setAttribute('aria-haspopup','dialog');
      button.setAttribute('aria-label',note);
      const hint=document.createElement('b'),detail=document.createElement('small');
      hint.textContent='••'+item.code.slice(-Math.min(4,Math.floor(item.code.length/2)));
      detail.textContent=note;
      button.replaceChildren(label,hint,detail);
    }
    function scan(node){
      if(node.nodeType!==1)return;
      if(node.matches(selector))decorate(node);
      node.querySelectorAll(selector).forEach(decorate);
    }
    scan(document.body);
    new MutationObserver(changes=>{
      for(const change of changes)change.addedNodes.forEach(scan);
    }).observe(document.body,{subtree:true,childList:true});
    function display(item,opened){
      const dialog=document.createElement('dialog');
      dialog.className='np-redeem';
      dialog.setAttribute('aria-labelledby','np-code-title');
      function add(tag,text){
        const el=document.createElement(tag);
        el.textContent=text;
        dialog.append(el);
        return el;
      }
      add('h2',tr('Seu código da Amazon','Your Amazon promo code')).id='np-code-title';
      add('p',opened?tr('A Amazon abriu na aba original. Copie o código para usar no pagamento.','Amazon opened in the original tab. Copy the code to use at checkout.'):
        tr('Copie o código e abra a Amazon pelo botão abaixo.','Copy the code and open Amazon below.'));
      const code=add('strong',item.code);
      const copy=add('button',tr('Copiar código','Copy code'));
      copy.autofocus=true;
      copy.setAttribute('aria-live','polite');
      copy.onclick=async()=>{
        try{
          await navigator.clipboard.writeText(item.code);
          copy.textContent=tr('Copiado!','Copied!');
        }catch(_){
          const range=document.createRange();
          range.selectNodeContents(code);
          const selection=window.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
          copy.textContent=tr('Código selecionado. Copie manualmente.','Code selected. Copy manually.');
        }
      };
      const link=add('a',tr('Abrir Amazon ↗','Open Amazon ↗'));
      link.href=item.href;
      link.target='_blank';
      link.rel='sponsored nofollow noopener';
      add('small',tr('Confira as condições e o desconto no pagamento. Podemos receber comissão pela compra.','Check eligibility and the discount at checkout. As an Amazon Associate we earn from qualifying purchases.'));
      add('button',tr('Continuar navegando','Keep browsing')).onclick=()=>dialog.close();
      dialog.onclose=()=>dialog.remove();
      dialog.onclick=e=>{if(e.target===dialog && !dialog.matches(':hover'))dialog.close()};
      document.body.append(dialog);
      dialog.showModal();
      copy.focus();
    }
    try{
      const pending=JSON.parse(sessionStorage.getItem(key));
      if(pending){
        sessionStorage.removeItem(key);
        if(pending.path===location.pathname && Date.now()-pending.at<120000 && valid(pending))display(pending,true);
      }
    }catch(_){}
    window.addEventListener('click',event=>{
      const button=event.target.closest?.(selector);
      if(!button)return;
      const item=offer(button);
      if(!item)return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if(!event.isTrusted)return;
      recordInteraction(event);
      window.dataLayer.push({event:'coupon_reveal',market:br?'BR':'US',merchant:'amazon'});
      let tab;
      try{
        tab=window.open('about:blank','_blank');
        if(tab){
          tab.sessionStorage.setItem(key,JSON.stringify({...item,path:location.pathname,at:Date.now()}));
          tab.opener=null;
          tab.location.replace(location.href);
          tab.focus();
        }
      }catch(_){
        try{tab?.close()}catch(_){}
        tab=null;
      }
      if(!tab){display(item,false);return}
      try{recordExit(item,true)}finally{location.assign(item.href)}
    },true);
  }
  if(document.body && window.MutationObserver && window.HTMLDialogElement)installCouponDialog();
  const pickIds=/*PICK_IDS*/null;
  function recordExit(a,coupon=false){
    const info=destination(a);
    if(!info)return;
    // Capture placement and public product identifiers only; never a search
    // phrase, full destination URL, coupon code or visitor identifier.
    const inside=selector=>!!(a&&a.closest&&a.closest(selector));
    const hash=String(location.hash||'');
    const item=inside('article.product')&&a.closest('article.product');
    const selectedId=a.dataset&&/^[A-Za-z0-9_-]{1,80}$/.test(a.dataset.productId||'')?a.dataset.productId:'';
    const productId=info.asin||selectedId||(info.market==='BR'
      ? ((item&&item.dataset&&item.dataset.id)||((hash.match(/^#\/produto\/([^/?#]+)/)||[])[1])||'')
      : ((location.pathname.match(/^\/product\/([a-z0-9]{10})\/?$/i)||[])[1]||'').toUpperCase());
    if(!coupon&&pickIds?.[info.market]?.includes(productId)){
      window.gtag('event','np_pick_'+info.market+'_'+productId,{send_to:measurementId,transport_type:'beacon'});
    }
    const placement=coupon?(info.market==='BR'?'br_coupon':'us_coupon'):
      inside('.nc-dialog')?'product_comparison':
      inside('.np-topic')?'video_topic':
      inside('.calc-model')?'calculator':
      inside('.np-offer')?'br_product_detail':
      inside('.choice-products')?'decision_guide':
      inside('#np-mobile-buy')?'mobile_sticky':
      inside('#dog-food-picks')?'dog_food_comparison':
      inside('.find-card')?'commercial_find':
      inside('.featured-strip')?'featured_carousel':
      inside('#brand-hero')?'home_feature':
      inside('.pair')?'cost_comparison':
      inside('.exact-models')?'exact_model':
      inside('.np-spotlight')?'home_spotlight':
      inside('#np-deal-board')?'daily_finds':
      inside('.purchase-path')&&/^\/(?:amazon-coupons|br\/cupons)\/?$/.test(location.pathname)?'coupon_hub':
      inside('.quick-buy')?'guide_quick_buy':
      inside('.shop-product')?'editorial_product_card':
      inside('.br-coupon-card')?'br_coupon':
      inside('.product')?'catalog_product_card':
      inside('.curated-card')?'featured_product_card':
      inside('.coupon-card')?'us_coupon':
      (location.pathname.startsWith('/product/')||hash.startsWith('#/deal/'))?'us_product_detail':
      (location.pathname==='/br/'&&hash.startsWith('#/produto/'))?'br_product_detail':'other';
    // Diagnostic event for GTM, distinct from the GA4 conversion name.
    // Do not expose the destination query, search text or coupon codes.
    window.dataLayer.push({
      event:'np_affiliate_outbound',
      affiliate_network:info.network,
      affiliate_tracking_id:info.tracking_id||'',
      market:info.market,
      product_asin:info.asin,
      product_id:productId,
      campaign_channel:campaignChannel||'unknown',
      click_placement:placement,
      page_path:location.pathname
    });
    // GA4 can break down these mutually exclusive diagnostics by event name
    // even if custom dimensions are unavailable. Only affiliate_click is a key event.
    const marker=info.network==='mercadolivre'?'np_exit_ml_br':info.market==='BR'?'np_exit_amazon_br':'np_exit_amazon_us';
    if(placement==='product_comparison')window.gtag('event','np_compare_exit',{send_to:measurementId,market:info.market,transport_type:'beacon'});
    window.gtag('event',marker,{send_to:measurementId,transport_type:'beacon'});
    window.gtag('event','affiliate_click',{
      send_to:measurementId,
      affiliate_network:info.network,
      affiliate_tracking_id:info.tracking_id||'',
      market:info.market,
      product_asin:info.asin,
      product_id:productId,
      campaign_channel:campaignChannel||'unknown',
      click_placement:placement,
      ...(topicFor(a)?{video_topic:topicFor(a)}:{}),
      page_path:location.pathname,
      transport_type:'beacon'
    });
  }
  // One signal per document after a shop button is at least half in view
  // for one second while visible. This does not prove intent or a purchase.
  if(window.IntersectionObserver&&document.querySelectorAll){
    const visible=new Map();
    let changes;
    let watched=new WeakSet();
    let done=false;
    // Each element must remain in view for a full second of foreground time.
    function cancelView(a){
      clearTimeout(visible.get(a));
      visible.delete(a);
    }
    function scheduleView(a){
      if(done||visible.has(a)||document.visibilityState!=='visible')return;
      visible.set(a,setTimeout(()=>{
        visible.delete(a);
        if(done||document.visibilityState!=='visible'||!a.isConnected||!destination(a))return;
        const box=a.getBoundingClientRect();
        if(!box.height||Math.min(box.bottom,window.innerHeight)-Math.max(box.top,0)<box.height/2)return;
        done=true;
        observer.disconnect();
        changes?.disconnect();
        for(const link of visible.keys())cancelView(link);
        window.gtag('event','np_offer_visible',{send_to:measurementId,transport_type:'beacon'});
      },1000));
    }
    const observer=new window.IntersectionObserver(entries=>{
      for(const entry of entries){
        if(entry.isIntersecting&&entry.intersectionRatio>=0.5)scheduleView(entry.target);
        else cancelView(entry.target);
      }
    },{threshold:[0.5]});
    const watch=()=>{
      if(done)return;
      for(const a of document.querySelectorAll('a[rel~="sponsored"][href]')){
        if(watched.has(a)||!destination(a))continue;
        watched.add(a);observer.observe(a);
      }
    };
    // Cards, code reveals and the sticky buy bar can arrive after the initial scan.
    if(window.MutationObserver&&document.body){
      let pending=false;
      changes=new window.MutationObserver(records=>{
        if(done||pending||!records.some(r=>r.addedNodes.length))return;
        pending=true;
        window.requestAnimationFrame(()=>{pending=false;watch();});
      });
      changes.observe(document.body,{childList:true,subtree:true});
    }
    watch();
    document.addEventListener('np:results',watch);
    document.addEventListener('visibilitychange',()=>{
      if(done)return;
      for(const a of visible.keys())cancelView(a);
      observer.disconnect();
      watched=new WeakSet();
      if(document.visibilityState==='visible')watch();
    });
    document.addEventListener('change',watch);
    document.addEventListener('click',e=>{if(e.target?.closest?.('[data-volt]'))watch()});
    window.addEventListener('hashchange',()=>requestAnimationFrame(watch));
  }
  // One visible, engaged visit per document. No referrer, query or user ID.
  // Distinguish this from a page load, and from a completed affiliate exit.
  let qualified=false,started=0;
  function visibility(){
    started=document.visibilityState==='visible'?Date.now():0;
  }
  function qualify(event){
    if(qualified||!started||!event.isTrusted||Date.now()-started<2500)return;
    // Scrolling during page restore, hash navigation and automated previews can
    // emit trusted scroll events. Require an input gesture for engagement.
    if(event.type==='keydown'&&event.repeat)return;
    qualified=true;
    window.gtag('event','np_engaged_visit',{
      send_to:measurementId,market:location.pathname.startsWith('/br/')?'BR':'US',
      campaign_channel:campaignChannel||'unknown',interaction_type:event.type,
      page_path:location.pathname,transport_type:'beacon'
    });
  }
  if(document.visibilityState&&window.addEventListener){
    visibility();
    document.addEventListener('visibilitychange',visibility);
    window.addEventListener('wheel',qualify,{passive:true});
    window.addEventListener('pointerdown',qualify,{capture:true,passive:true});
    window.addEventListener('keydown',qualify,true);
  }
  document.addEventListener('pointerdown',function(event){
    recordInteraction(event);
    prepareLink(event);
  },true);
  document.addEventListener('keydown',recordInteraction,true);
  document.addEventListener('contextmenu',prepareLink,true);
  document.addEventListener('click',recordClick,true);
  document.addEventListener('auxclick',recordClick,true);
})();
