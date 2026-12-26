"""Build a static snapshot from approved captures; keep original research catalog."""
import json, re, shutil, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from html import escape
ROOT = Path(__file__).resolve().parent
ASIN = re.compile(r'^[A-Z0-9]{10}$')
IMG = re.compile(r'^(m\.media-amazon\.com|images(?:-na|-eu)?\.ssl-images-amazon\.com|images-amazon\.com)$', re.I)
CATS = set('home kitchen beauty tools electronics toys fashion pets auto sports other baby office grocery'.split())

# Match actual product type, preferring early and specific title evidence.
CATEGORY_RULES = (
    ('auto', re.compile(r"""\b(?:tire inflator|windshield|dash ?cam|automotive|carplay|jump starter|snow brush|ice scraper|key fob|truck bed|car (?:seat cover|neck pillow|camera|charger|mount|vacuum|mat|cover|organizer|phone holder)|motorcycle helmet|obd2)\b""", re.I)),
    ('toys', re.compile(r"""\b(?:(?:board|card|family|party|video) games?|playstation|nintendo switch|xbox|lego|playmobil|toys?|dollhouse|doll house|action figures?|fidget|squish(?:y|ies)|montessori|marble run|magnetic tiles|remote control (?:car|truck|plane|drift)|rc (?:cars?|planes?|truck)|puzzles?|building blocks|race tracks?|train set|sensory play|science kit|pokemon|drawing board for kids|writing practice books|paint by number|stuffed animals?|plush toy)\b""", re.I)),
    ('beauty', re.compile(r"""\b(?:make[ -]?up|cosmetics?|tooth(?:brush|paste)|brush heads|water flosser|teeth whitening|oral care|shampoo|conditioner|skin[ -]?care|face (?:cream|mask|serum|wash|cleanser)|eye (?:patch|mask|cream|serum|brightener|shadow)|eyeshadow|eyelash|lip (?:mask|balm|gloss|stick)|lipstick|mascara|eyeliner|foundation stick|moisturi[sz][a-z]*|retinol|retinal|hyaluronic|peptides|snail mucin|sunscreen|hair (?:dryer|clipper|straightener|brush|growth|oil|mask|curler|extensions)|curling iron|shaver|razor|beard trimmer|grooming kit|shower (?:cap|steamer)|perfume|cologne|deodorant|body wash|body lotion|nail (?:polish|kit|file|drill)|manicure|pedicure|vitamins?|supplements?|gummies|magnesium|probiotic|protein powder|creatine|fish oil|blood pressure|thermometer|heating pad|massager|massage gun|pain relief|scar (?:sheets|tape)|first aid kit|light therapy|gua sha|facial|spa gift|compression socks|medicine lock box|pill organizer|glucose monitor|blood sugar|scale for body weight|beef tallow for skin|body fat)\b""", re.I)),
    ('baby', re.compile(r"""\b(?:diapers?|diaper bag|baby (?:monitor|carrier|bottle|wipes|crib|bassinet|stroller|walker|swing|bath|food|gate|blanket|breast pump|seat|bouncer|play gym)|breast pump|pacifier|changing pad|nursing pillow|infant car seat|toddler car seat|tummy time mat|stroller|high chair|swaddle)\b""", re.I)),
    ('pets', re.compile(r"""\b(?:(?:dog|cat|pet|puppy|kitten) (?:food|treats?|bed|carrier|crate|collar|leash|harness|litter|toy|water fountain|fountain|feeding|feeder|bowl|mat|grooming|brush|shampoo|coat|jacket|puffer|allergy|chews?|cage|door|tree|scratcher|desk bed|purifier|calming|pheromones|training|scratch)|cat litter|litter box|pet supplies|feliway|fancy feast|blue buffalo|purina|nutrish|bird feeder|aquarium|for (?:small |medium |large )?(?:dogs|cats))\b""", re.I)),
    ('kitchen', re.compile(r"""\b(?:kitchen (?:knife|knives|tool|utensil|gadgets?|scale|appliance|timer|organizer|sink)|chef (?:knife|knives|apron)|knife (?:set|block|sharpener)|knives|cookware|pots and pans|frying pans?|skillet|saucepan|stockpot|wok|dutch oven|cutting boards?|chopping boards?|air fryer|espresso machine|coffee (?:maker|machine|grinder|mug|filter)|milk frother|blender|food processor|stand mixer|kitchenaid|toaster|microwave|rice cooker|pressure cooker|slow cooker|waffle maker|ice maker|electric kettle|food warmer|warming mat for food|vegetable chopper|spiralizer|cooking utensils|spatula|wooden spoon|bakeware|baking sheet|oven mitt|dish rack|dishwasher|refrigerator|dinnerware|flatware|silverware|drinkware|water bottle|travel (?:mug|bottle)|tumbler|thermos|(?:wine|whiskey) glasses|food storage|meal prep|lunch box|grill brush|bbq grill|griddle|chopsticks|can opener|bottle opener|ice cube tray|coffee cups|food scale|table runner)\b""", re.I)),
    ('tools', re.compile(r"""\b(?:pressure washer|power washer|chainsaw|chain saw|cordless drill|drill set|drill bit|impact driver|socket set|wrench|mechanics? tool|tool (?:set|kit|box|bag)|screwdriver|pliers|ratchet straps|tie down straps|soldering|multimeter|workbench|circular saw|jigsaw saw|nail gun|stud finder|laser level|tape measure|saw blades|angle grinder|rotary tool|heat gun|air compressor|shower ?head|faucet|door lock|door knob|hinges|garage door opener|extension cord|surge protector|power strip|electrical outlet|flashlights?|work light|ladder|leaf blower|lawn mower|hedge trimmer)\b""", re.I)),
    ('electronics', re.compile(r"""\b(?:headphones?|earbuds?|airpods|smartphone|iphone|galaxy s[0-9]+|google pixel|tablet|ipad|macbook|laptop|chromebook|computer|gaming monitor|portable monitor|displayport|hdmi|projector|proyector|bluetooth (?:speaker|headset|earphone)|soundbar|speakers?|smart tv|roku tv|television|digital camera|security camera|trail camera|webcam|video camera|camera glasses|smart glasses|doorbell camera|keyboard|(?:computer|gaming|wireless|vertical) mouse|printer|label maker|scanner|usb[ -]*c|charging cable|wireless charger|power bank|portable charger|power station|ssd|nvme|memory card|sd card|hard drive|router|wi-?fi extender|smartwatch|smart watch|fitness tracker|phone (?:case|stand|holder|screen protector)|screen protector|translation pen|digital wall calendar|digital photo frame|microphone|game console|gaming headset|pc case|graphics card|ram memory|aa batteries|aaa batteries|tv backlight|kindle|page turner)\b""", re.I)),
    ('sports', re.compile(r"""\b(?:vibration plate|exercise machine|treadmill|exercise bike|stationary bike|dumbbells?|kettlebell|resistance bands|weight bench|yoga mat|pilates|rowing machine|punching bag|boxing gloves|fitness equipment|bike helmet|bicycle helmet|cycling helmet|bicycle|skateboard|camping (?:tent|stool|chair|lantern|gear|sleeping bag)|hiking backpack|sleeping bag|headlamp|hand warmers|fishing rod|fishing reel|golf (?:club|balls|bag|rangefinder)|basketball hoop|soccer ball|pickleball|tennis racket|kayak|snorkel|ski goggles|sports equipment|jump rope)\b""", re.I)),
    ('fashion', re.compile(r"""\b(?:sneakers?|loafers?|moccasins?|slip[- ]ons?|slippers?|sandals?|oxford shoes|running shoes|water shoes|dress shoes|boots|pajamas?|sleepwear|lounge (?:set|wear)|loungewear|hoodies?|sweatshirts?|sweaters?|sweaterpants|cardigan|pullover|t[- ]?shirts?|shirts?|henley|blouse|leggings|trousers|cargo pants|jeans|shorts|jackets?|peacoat|trench coat|heated vest|puffer vest|winter coat|outfits?|clothing|socks|underwear|bra|swimsuit|bikini|handbags?|purse|crossbody|satchel|tote bag|wallet|sunglasses|eyeglasses|jewelry|jewellery|necklace|earrings|bracelets?|watch band|wristwatch|belt|beanie|scarf|gloves|backpack|luggage|suitcase|wearable blanket|midi dress|maxi dress|floral dress)\b""", re.I)),
    ('office', re.compile(r"""\b(?:stapler|stationery|daily planner|gratitude journal|notebook|notepads?|office supplies|desk organizer|file folders|whiteboard|dry erase|bullet journal|ballpoint pen|gel pens|pens|highlighters|calendar|wrapping paper|gift bags|greeting cards|money holder cards|ink cartridges|printer paper|bookmarks|craft supplies|sewing kit|yarn|crochet|ribbon)\b""", re.I)),
    ('grocery', re.compile(r"""\b(?:lemonade|coffee beans|ground coffee|mushroom coffee|tea bags|snack packs?|chocolate candy|protein bars?|beef jerky|olive oil|cereal|granola|instant noodles|sparkling water|energy drink|soda|honey|sauce|seasoning|spices|candy|cookies|pistachio cream)\b""", re.I)),
    ('home', re.compile(r"""\b(?:vacuum|steam cleaner|spot cleaner|carpet cleaner|garment steamer|clothes steamer|ironing board|cleaning wipes|cleaner wipes|laundry|mop|broom|duster|air purifier|humidifier|dehumidifier|space heater|tower fan|ceiling fan|air conditioner|curtains?|drapes|blinds|comforter|bedding|duvet|bed sheets|pillows?|mattress|blankets?|sofa|couch|recliner|armchair|gaming chair|office chair|desk|bookshelf|bookcase|dresser|nightstand|side table|coffee table|dining table|storage (?:baskets?|bins?|box|rack|shelf|container)|shelving|shoe rack|closet organizer|bath mat|bathroom rugs?|doormat|door mat|area rug|towels?|shower curtain|bathroom (?:tray|organizer|accessories)|toilet|vanity tray|candle|wax warmer|christmas tree|christmas (?:lights|decor|ornaments|stockings|inflatables)|ornaments?|wreath|garland|artificial (?:tree|plant|christmas)|fake tree|faux plants|wind chimes|outdoor lights|strip lights|string lights|led lights|solar lights|flood lights|wall sconces|lamp|light fixture|light bulbs|garden|planter|plant pot|patio furniture|home decor|wall art|picture frame|mirror|trash can|recycling bin|storage organizer|door cover|tree collar|tree skirt|seat cushion|hair bow holder)\b""", re.I)),
)
def classify_category(title, previous='other'):
    title = str(title or '').lower().replace('’', "'").replace('‘', "'")
    best = (-1, previous if previous in CATS else 'other')
    for category, pattern in CATEGORY_RULES:
        match = pattern.search(title)
        if match:
            score = 100 - min(match.start(), 180) * .55 + min(len(match.group()), 35) * .6 + (7 if category == previous else 0)
            if score > best[0]:
                best = (score, category)
    return best[1]


def parse_date(v):
    try:
        d = datetime.fromisoformat(str(v).replace('Z','+00:00'))
        return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)
    except (ValueError, TypeError): return None
def iso(d): return d.isoformat(timespec='seconds').replace('+00:00','Z')
def clean(v,n=450): return ' '.join(str(v or '').split())[:n]
def safe_url(v, photo=False):
    try:
        u=urlsplit(v)
        allowed=IMG.fullmatch(u.hostname or '') and u.path.startswith('/images/I/') if photo else u.hostname in ('www.amazon.com','amazon.com')
        if u.scheme=='https' and allowed and not u.username and not u.password and u.port in (None,443): return 'https://'+u.hostname+u.path
    except (ValueError, TypeError, AttributeError): pass
    return ''
def stamp(d):
    return parse_date((d.get('promo') or {}).get('observedAt') or d.get('observedAt') or d.get('observedOn')) or datetime.min.replace(tzinfo=timezone.utc)
def normalize(r,now):
    if not isinstance(r,dict) or r.get('enabled') is not True or r.get('imageAuthorized') is not True: return None
    a=r.get('asin'); t=clean(r.get('t'),250); im=safe_url(r.get('img'),True); source=safe_url(r.get('researchSource') or r.get('imageSource'))
    # Third-party reported promotions: site-owner publication approval is not a rights-holder license.
    third=r.get('imageAuthorizationBasis')=='site_owner_approved_not_rights_holder_license'
    if third and isinstance(a,str) and ASIN.fullmatch(a):
        u=urlsplit(str(r.get('researchSource','')))
        if u.scheme=='https' and u.netloc=='checkeddealsusa.com' and u.path.startswith('/deal/') and u.path.rstrip('/').lower().endswith('-'+a.lower()):
            source='https://checkeddealsusa.com'+u.path
        elif u.scheme=='https' and u.netloc=='wowpriced.com' and (u.path.startswith('/stores/amazon/') or u.path.startswith('/coupons/') or u.path=='/amazon-promo-codes/'):
            source='https://wowpriced.com'+u.path
        else: return None
    if not isinstance(a,str) or not ASIN.fullmatch(a) or not t or not im or not source: return None
    p=r.get('promo'); p=p if isinstance(p,dict) else None
    api_record=r.get('sourceType')=='creators_api'
    content_expiry=parse_date(r.get('contentExpiry')) if api_record else None
    image_expiry=parse_date(r.get('imgExpiry')) if api_record else None
    if api_record and (not content_expiry or not image_expiry or content_expiry<=now or image_expiry<=now): return None
    observed=parse_date((p or {}).get('observedAt') or r.get('observedAt') or r.get('observedOn'))
    if not observed or observed>now+timedelta(minutes=5): return None
    promo=None
    if p and type(p.get('percent')) is int and 0<p['percent']<100:
        code=clean(p.get('code'),16); code=code if re.fullmatch(r'[A-Z0-9]{5,16}',code) else ''
        end=min(parse_date(p.get('hideAfter')) or observed+timedelta(days=1), observed+timedelta(days=1))
        start=parse_date(p.get('reportedStart')) or observed
        basis='amazon_api' if api_record else 'observed'
        status='amazon_creators_api' if api_record else 'reported_not_checkout_verified'
        terms=clean(p.get('terms')) or ('Amazon-reported savings; price and availability may change.' if api_record else '')
        promo=dict(percent=p['percent'],headlinePercent=p['percent'],code=code,reportedStart=iso(start),reportedEnd=clean(p.get('reportedEnd'),70),hideAfter=iso(end),observedAt=iso(observed),terms=terms,source=source,status=status,issueDate=observed.date().isoformat(),discountBasis=basis)
    result=dict(asin=a,t=t,cat=r.get('cat') if isinstance(r.get('cat'),str) and r.get('cat') in CATS else 'other',img=im,features=[],specs=[],description='Review the product and offer conditions on Amazon. Savings may change or end early.',enabled=True,imageAuthorized=True,imageSource=source,researchSource=source,observedOn=observed.date().isoformat(),observedAt=iso(observed),url=f'https://www.amazon.com/dp/{a}?tag=newestpicks20-20',sourceProductUrl=f'https://www.amazon.com/dp/{a}',promo=promo,couponType=clean(r.get('couponType') or (p or {}).get('couponType'),24))
    if api_record:
        result.update(sourceType='creators_api',imgExpiry=iso(image_expiry),contentExpiry=iso(content_expiry))
        rp=r.get('reportedPrice')
        if isinstance(rp,dict):
            amount=rp.get('amountCents'); reference=rp.get('referenceCents')
            checked=parse_date(rp.get('checkedAt')); expiry=parse_date(rp.get('hideAfter'))
            price_source=safe_url(rp.get('source'))
            source_path=urlsplit(price_source).path
            if (type(amount) is int and 0<amount<=100000000 and rp.get('currency')=='USD'
                and checked and checked<=now and expiry and expiry>now
                and price_source and a in source_path):
                result['reportedPrice']={'amountCents':amount,'currency':'USD','checkedAt':iso(checked),'hideAfter':iso(min(expiry,content_expiry)),'source':price_source,'code':'','sourceType':'amazon_creators_api'}
                if type(reference) is int and amount<reference<=100000000 and rp.get('referenceType') in ('amazon_uvp','source_reference'):
                    result['reportedPrice'].update(referenceCents=reference,referenceType=rp['referenceType'])
    if third:
        result.update(imageAuthorizationBasis='site_owner_approved_not_rights_holder_license',imageReusePermission='not established',sourceCheckedAtLabel=clean(r.get('sourceCheckedAtLabel'),70))
        if result['promo']:
            result['promo']['discountBasis']='third_party_report'
            result['promo']['terms']=clean(p.get('terms')) or 'Third-party reported saving, not verified at Amazon checkout. Source check time: '+clean(r.get('sourceCheckedAtLabel'),70)+' (timezone not supplied).'
    return result
def active(d,now):
    p=d.get('promo') or {}; o=parse_date(p.get('observedAt')); s=parse_date(p.get('reportedStart')); e=parse_date(p.get('hideAfter'))
    return bool(o and e and o<=now<min(e,o+timedelta(days=1)) and (not s or s<=now))
def build(seed,raw,now):
    if not isinstance(raw,list): raise ValueError('capturas.json must be a JSON array')
    base={r['asin']:r for r in seed}; accepted={}; rejected=0
    for r in raw:
        d=normalize(r,now)
        if d is None: rejected+=1; continue
        a=d['asin']; old=accepted.get(a)
        if not old or stamp(d)>=stamp(old): accepted[a]=d
    combined=base.copy(); added=[]
    for a,d in accepted.items():
        if a in base and stamp(base[a])>stamp(d): continue
        combined[a]=d; added.append(d)
    offers=[d for d in combined.values() if active(d,now)]
    return {'version':1,'generatedAt':iso(now),'baseCount':len(base),'capturedCount':len(accepted),'newFromCaptures':len(set(accepted)-set(base)),'totalCount':len(combined),'activeOffers':len(offers),'activeCodes':len({d['promo']['code'] for d in offers if d['promo'].get('code')}),'rejectedCount':rejected,'items':added}

def main():
    html=(ROOT/'index.html').read_text(encoding='utf-8')
    marker='const products='; i=html.index(marker)+len(marker); seed,end= json.JSONDecoder().raw_decode(html[i:])
    # Never publish the private research seed or unapproved product images.
    now=datetime.now(timezone.utc)
    # Only publish products with an approved image URL; keep research in source.
    seed=[d for r in seed if (d:=normalize(r,now)) is not None and not re.search(r'\b(?:dupe|replica|counterfeit)\b',d['t'],re.I)]
    seed=list({d['asin']:d for d in seed}.values())
    public_html=html[:i]+json.dumps(seed,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+html[i+end:]
    path=ROOT/'capturas.json'; raw=json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else []
    imported=ROOT/'imported-deals.json'
    if imported.exists():
        batch=json.loads(imported.read_text(encoding='utf-8'))
        existing_asins={r.get('asin') for r in raw if isinstance(r,dict)}
        raw=raw+[r for r in batch if isinstance(r,dict) and r.get('asin') not in existing_asins]
    coupon_path=ROOT/'coupon-deals.json'
    if coupon_path.exists():
        raw=raw+json.loads(coupon_path.read_text(encoding='utf-8'))
    snapshot=build(seed,raw,datetime.now(timezone.utc))
    # Keep only a lightweight initial batch in the HTML; the complete catalog lives in JSON.
    embedded={d['asin']:d for d in seed}
    embedded.update({d['asin']:d for d in snapshot['items']})
    capture_items=snapshot['items']
    all_items=list(embedded.values())
    for d in all_items:
        d['cat']=classify_category(d['t'],d.get('cat','other'))
    # Preserve the source catalog. Promote reviewed names by exact ASIN.
    labels=json.loads((ROOT/'product-labels.json').read_text())
    for d in all_items:
        if d['asin'] in labels:
            group,title=labels[d['asin']]
            assert group in CATS and 5<len(title)<92
            d['cat'],d['t']=group,title
    snapshot['categoryCounts']={cat:sum(d['cat']==cat for d in all_items) for cat in sorted(CATS)}
    # Preserve only fresh official Creators API prices; third-party historical reports are not current retail prices.
    for d in all_items:
        if (d.get('reportedPrice') or {}).get('sourceType')!='amazon_creators_api':
            d.pop('reportedPrice',None)
    # Preserve dated observations separately from current API prices.
    price_file=ROOT/'reported-prices.json'
    price_rows=json.loads(price_file.read_text(encoding='utf-8')) if price_file.exists() else {}
    prior_prices={}
    for a,p in json.loads((ROOT/'price-samples.json').read_text()).items():
        old=price_rows.get(a,{})
        if not old.get('code') and (not old or parse_date(p['checkedAt'])>parse_date(old['checkedAt'])):
            if old: prior_prices[a]=old
            price_rows[a]=p
    supplement=ROOT/'supplemental-prices.json'
    if supplement.exists():
        for a,p in json.loads(supplement.read_text(encoding='utf-8')).items():
            if not isinstance(p,dict): continue
            old=price_rows.get(a) or {}
            checked=parse_date(p.get('checkedAt'))
            previous=parse_date(old.get('checkedAt'))
            if checked and (not previous or checked>previous):
                price_rows[a]=p
    bird=ROOT/'bird-prices.json'
    if bird.exists():
        for a,p in json.loads(bird.read_text(encoding='utf-8')).items():
            if not isinstance(p,dict): continue
            checked=parse_date(p.get('checkedAt'))
            old=parse_date((price_rows.get(a) or {}).get('checkedAt'))
            if checked and (not old or checked>old): price_rows[a]=p
    from market_tools import daily
    daily_ids=set()
    for a,p in daily()['US'].items():
        old=price_rows.get(a) or {}
        checked=parse_date(p.get('checkedAt'))
        previous=parse_date(old.get('checkedAt'))
        if (checked and checked<=now and (not previous or checked.date()>previous.date())
            and p.get('source')=='https://trackpin.co/p/'+a and type(p.get('amountCents')) is int
            and 0<p['amountCents']<=100000000 and not old.get('code')):
            if old:prior_prices[a]=old
            price_rows[a]=p
            daily_ids.add(a)
    for d in all_items:
        p=price_rows.get(d['asin'])
        if not isinstance(p,dict): continue
        value=p.get('amountCents'); checked=parse_date(p.get('checkedAt')); code=p.get('code','')
        source=urlsplit(str(p.get('source','')))
        if type(value) is not int or not 0<value<=100000000 or not checked or not checked<=now: continue
        if source.scheme!='https' or source.netloc not in ('checkeddealsusa.com','wowpriced.com','trackpin.co','www.birdxdeal.com','dealschecked.com','onecutecouponer.com','www.basketprice.com','www.getfindsy.com','www.outletpicks.com','www.nabstash.com') or source.username or source.password: continue
        if source.netloc=='www.birdxdeal.com' and (source.path!='/p.php' or not re.fullmatch(r'id=\d+',source.query) or (d.get('promo') or {}).get('code')): continue
        if source.netloc=='trackpin.co' and source.path.rstrip('/')!='/p/'+d['asin']: continue
        if source.netloc=='dealschecked.com' and (not source.path.startswith('/deals/') or not source.path.lower().endswith('-'+d['asin'].lower()) or code): continue
        if source.netloc=='onecutecouponer.com' and (d['asin']!='B0HKFMR5VC' or source.path!='/amazon-deals/december112026/' or code!='8U5RFRHR'): continue
        if source.netloc=='www.basketprice.com' and {'B0CF88RN17':'/p/jack-rose-travel-steamer-for-clothes-100-240v-portable-iron','B0D24LTPS7':'/p/national-geographic-kids-magic-kit-with-45-tricks-for-kids'}.get(d['asin'])!=source.path: continue
        if source.netloc in ('www.getfindsy.com','www.outletpicks.com') and (not source.path.startswith('/deals/') or not source.path.lower().rstrip('/').endswith('-'+d['asin'].lower()) or code): continue
        if source.netloc=='www.nabstash.com' and (source.path!='/p.php' or {'B0H7T1L789':'id=94246','B0C14M5HR9':'id=146777'}.get(d['asin'])!=source.query): continue
        if code and code!=(d.get('promo') or {}).get('code'): continue
        price_end=checked+timedelta(hours=24)
        if code and parse_date(d['promo'].get('hideAfter')): price_end=min(price_end,parse_date(d['promo']['hideAfter']))
        d['historicalPrice']={'amountCents':value,'currency':'USD','checkedAt':iso(checked),'hideAfter':iso(price_end),'source':'https://'+source.netloc+source.path+('?' + source.query if source.netloc in ('www.birdxdeal.com','www.nabstash.com') else ''),'code':code}
        if p.get('dateOnly'):
            d['historicalPrice']['observationDayUTC']=p['checkedAt']
        if d['asin'] in prior_prices:
            d['previousObservation']=prior_prices[d['asin']]
        reference=p.get('referenceCents')
        kind=p.get('referenceType')
        if type(reference) is int and value<reference<=100000000 and kind in ('amazon_uvp','median_90d','median90d','source_reference'):
            d['historicalPrice'].update(referenceCents=reference,referenceType=kind)
    for d in all_items:
        p=d.get('promo')
        if p and not active(d,now) and d['asin'] not in daily_ids: d['historicalPromo']={k:p[k] for k in ('percent','observedAt','hideAfter','source') if k in p}
    from price_history import us_discount, historical_block
    for d in all_items:
        if pct:=us_discount(d):
            d['historicalDiscount']=pct
    # Publish static source records; no remote price feed or API credentials.
    now=datetime.now(timezone.utc)
    live=[d for d in all_items if active(d,now)]
    snapshot['activeOffers']=len(live)
    snapshot['activeCodes']=len({d['promo']['code'] for d in live if d['promo'].get('code')})
    snapshot['comparisonPriceCount']=sum('referenceCents' in d.get('reportedPrice',{}) for d in all_items)
    snapshot['items']=all_items
    snapshot['reportedPriceCount']=sum('reportedPrice' in d for d in all_items)
    snapshot['historicalPriceCount']=sum('historicalPrice' in d for d in all_items)
    snapshot['historicalPromoCount']=sum('historicalPromo' in d for d in all_items)
    snapshot['fullCatalog']=True
    # Do not redistribute third-party photographs without a documented license.
    import textwrap
    art=Path(sys.argv[1] if len(sys.argv)>1 else ROOT/'_site')/'product-labels'
    art.mkdir(parents=True,exist_ok=True)
    for d in all_items:
        if d.get('imageReusePermission')!='not established':
            continue
        key=d['asin']
        assert ASIN.fullmatch(key)
        cat=d['cat'].upper()
        lines=textwrap.wrap(' '.join(d['t'].split()),width=22,max_lines=4,placeholder='…')
        color=['#134e46','#253d62','#623451','#584322'][sum(map(ord,cat))%4]
        lettering=''.join(f'<text x="26" y="{105+34*i}" font-size="24" font-weight="bold">{escape(line)}</text>' for i,line in enumerate(lines))
        svg=f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="280" viewBox="0 0 400 280">
<title>{escape(d['t'])}</title><rect width="400" height="280" fill="{color}" rx="18"/>
<g font-family="Arial,sans-serif" fill="white"><text x="26" y="43" font-size="16" letter-spacing="2">{escape(cat)}</text>
<path d="M26 63H374" stroke="#fff" opacity=".35"/>{lettering}
<text x="26" y="252" font-size="16" fill="#fff">NewestPicks  ·  {key}</text></g></svg>"""
        (art/(key+'.svg')).write_text(svg,encoding='utf8')
        url='https://www.newestpicks.com/product-labels/'+key+'.svg'
        d.update(img=url,imageSource=url,imageAuthorizationBasis='original_product_label',imageReusePermission='original layout',imageKind='text_label')
    print('Original labels replacing unlicensed photos:',sum(d.get('imageKind')=='text_label' for d in all_items))
    initial=sorted(all_items,key=lambda d:(active(d,now),bool(d.get('reportedPrice')),bool(d.get('historicalPrice')),bool(d.get('historicalPromo')),stamp(d),(d.get('promo') or {}).get('percent',0)),reverse=True)[:8]
    public_html=html[:i]+json.dumps(initial,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+html[i+end:]
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'_site'; dest.mkdir(parents=True,exist_ok=True)
    for name in ('index.html','coupons.js','coupons.css','capturar.html','capture.js','favorito.txt','favicon.png','ofertas-admin.html'):
        shutil.copyfile(ROOT/name,dest/name)
    shutil.copyfile(ROOT/'affiliate-analytics.js',dest/'affiliate-analytics.js')
    # IndexNow verification requires a public key file at the site root.
    # Publish only filenames whose entire contents match the key, never .env/credentials.
    for key_file in ROOT.glob("*.txt"):
        if re.fullmatch(r"[0-9a-f]{32}\.txt",key_file.name) and key_file.read_text(encoding="utf-8").strip()==key_file.stem:
            shutil.copyfile(key_file,dest/key_file.name)

    # Keep the public favicon URL stable, but publish a 96px version of the
    # existing 32px RGBA brand icon using only the Python standard library.
    import struct, zlib
    icon = dest/'favicon.png'
    png = icon.read_bytes()
    assert png[:8] == b'\x89PNG\r\n\x1a\n'
    offset, compressed = 8, []
    while offset < len(png):
        length = struct.unpack_from('>I', png, offset)[0]
        kind = png[offset+4:offset+8]
        data = png[offset+8:offset+8+length]
        if kind == b'IHDR':
            w,h,depth,mode,compression,filter_method,interlace = struct.unpack('>IIBBBBB',data)
        elif kind == b'IDAT':
            compressed.append(data)
        offset += length+12
        if kind == b'IEND':
            break
    if w == h == 32 and (depth,mode,compression,filter_method,interlace) == (8,6,0,0,0):
        raw = zlib.decompress(b''.join(compressed))
        stride = w*4
        assert len(raw) == h*(stride+1)
        previous = bytearray(stride)
        scaled = bytearray()
        logo_scaled = bytearray()
        def paeth(a,b,c):
            p = a+b-c
            da,db,dc = abs(p-a),abs(p-b),abs(p-c)
            return a if da<=db and da<=dc else b if db<=dc else c
        for y in range(h):
            pos=y*(stride+1)
            method=raw[pos]
            row=bytearray(raw[pos+1:pos+1+stride])
            assert 0<=method<=4
            for x in range(stride):
                a=row[x-4] if x>=4 else 0
                b=previous[x]
                c=previous[x-4] if x>=4 else 0
                predictor=(0,a,b,(a+b)//2,paeth(a,b,c))[method]
                row[x]=(row[x]+predictor)&255
            enlarged=b'\x00'+b''.join(bytes(row[x:x+4])*3 for x in range(0,stride,4))
            scaled.extend(enlarged*3)
            brand_row=b'\x00'+b''.join(bytes(row[x:x+4])*6 for x in range(0,stride,4))
            logo_scaled.extend(brand_row*6)
            previous=row
        def chunk(kind,data):
            return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
        icon.write_bytes(png[:8]+chunk(b'IHDR',struct.pack('>IIBBBBB',96,96,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(scaled,9))+chunk(b'IEND',b''))
        (dest/'brand-logo.png').write_bytes(png[:8]+chunk(b'IHDR',struct.pack('>IIBBBBB',192,192,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(logo_scaled,9))+chunk(b'IEND',b''))
        w=h=96
    assert w==h and w>=48, 'Public favicon must be square and at least 48px'
    assert (dest/'brand-logo.png').is_file(), 'Organization logo must be at least 112 pixels'
    old_icon='<link rel="icon" type="image/png" sizes="32x32" href="./favicon.png">'
    assert old_icon in public_html
    public_html=public_html.replace(old_icon,f'<link rel="icon" type="image/png" sizes="{w}x{h}" href="/favicon.png">',1)
    public_html=public_html.replace("</head>",'<script src="/affiliate-analytics.js" defer></script></head>',1)
    # Administrative pages are noindex but still have descriptive metadata.
    for name,desc in {
        'capturar.html':'Ferramenta de revisão e captura de produtos para o catálogo NewestPicks.',
        'ofertas-admin.html':'Central de pesquisa de ofertas da Amazon para o catálogo NewestPicks.'
    }.items():
        page=dest/name
        content=page.read_text(encoding='utf-8')
        if 'name="description"' not in content.lower():
            content=content.replace('</head>','<meta name="description" content="'+escape(desc,quote=True)+'"></head>',1)
        page.write_text(content,encoding='utf-8')

    public_html=public_html.replace('Research preview','US shopping research').replace('Private catalog research preview.','Independent shopping research.').replace('Photo and content rights must be cleared before publishing.','Offers are reported, not guaranteed.').replace('Photos are for private review pending permission.','Check Amazon for current eligibility.').replace('<a href="./capturar.html">Deal collector</a> · ','').replace('<a href="#/about">About our deal checks</a>','<a href="./about/">About our deal checks</a>')
    # Permanent editorial navigation remains visible even when the catalog is empty.
    public_html=public_html.replace('</main><footer', '</main><section class="wrap panel" aria-labelledby="shopping-resources"><h2 id="shopping-resources">Shop smarter on Amazon US</h2><p>Compare products, understand coupon restrictions and choose the right model before buying.</p><p><a href="/deals/">Shopping guides</a> · <a href="/blog/">Buying advice</a> · <a href="/comparisons/">Product comparisons</a> · <a href="/reviews/">Research-based reviews</a></p><p><a class="buy" href="https://www.amazon.com/deals?tag=newestpicks20-20" rel="sponsored nofollow noopener" target="_blank">Browse current Amazon deals (paid link)</a></p><p>As an Amazon Associate I earn from qualifying purchases.</p></section><footer',1)
    public_html=public_html.replace('<a href="#/about">How it works</a>','<a href="/about/">How it works</a>')
    public_html=public_html.replace('No recent offers available','No recently checked offers available')
    public_html=public_html.replace('Explore the catalog while the next source update is pending.','Browse product picks and buying guides, or check current offers directly on Amazon.')
    public_html=public_html.replace('products researched</span>','products in catalog</span>')
    public_html=public_html.replace('Photos are for private review pending permission.','Check Amazon for current eligibility.')
    # Keep the home useful when there are no approved recent offers.
    articles=json.loads((ROOT/'editorial.json').read_text(encoding='utf-8'))
    featured=[a for a in articles if a.get('products')][-6:]
    cards=''.join('<a class="panel" style="display:block;text-decoration:none" href="/'+escape(a['section'],quote=True)+'/'+escape(a['slug'],quote=True)+'/"><strong>'+escape(a['title'])+'</strong><p>'+escape(a['desc'])+'</p></a>' for a in featured)
    public_html=public_html.replace('<section class="wrap panel" aria-labelledby="shopping-resources">','<section class="wrap" aria-labelledby="featured-guides"><h2 id="featured-guides">Featured buying guides</h2><div class="guidegrid">'+cards+'</div></section><section class="wrap panel" aria-labelledby="shopping-resources">',1)
    # Put a small, clear decision-first shelf on the homepage. The full ten
    # live on an indexable page, so the homepage HTML stays under its size cap.
    featured_cfg=json.loads((ROOT/'featured-picks.json').read_text(encoding='utf-8'))
    by_asin={d['asin']:d for d in all_items}
    spotlight=[]
    for choice in featured_cfg['items'][:4]:
        asin=choice['asin']
        d=by_asin.get(asin)
        if not d or d.get('imageAuthorized') is not True or not d.get('img'):
            raise ValueError('Missing authorized spotlight product '+asin)
        detail='/product/'+asin.lower()+'/'
        title=escape(d['t'][:115],quote=True)
        img=escape(d['img'],quote=True)
        brief=escape(choice['heading'],quote=True)
        url='https://www.amazon.com/dp/'+asin+'?tag=newestpicks20-20'
        spotlight.append('<article class="np-spot-card"><a href="'+detail+'" data-curated-asin="'+asin+'" data-curated-action="details" class="np-spot-photo"><img loading="lazy" decoding="async" src="'+img+'" alt="'+title+'" width="220" height="180"></a><div class="np-spot-info"><small>'+brief+'</small><h3><a data-curated-asin="'+asin+'" data-curated-action="details" href="'+detail+'">'+title+'</a></h3>'+historical_block(d)+'<a class="np-spot-buy" data-curated-asin="'+asin+'" data-curated-action="amazon" rel="sponsored nofollow noopener" target="_blank" href="'+escape(url,quote=True)+'">Check on Amazon</a><span class="np-spot-paid">Paid link · verify current price</span></div></article>')
    spotlight_html='<section class="wrap np-spotlight" aria-labelledby="np-spotlight-title"><div class="np-spot-head"><div><p>NEWESTPICKS EDITORIAL PICKS</p><h2 id="np-spotlight-title">Products worth comparing</h2><span>Research-based suggestions, not confirmed current deals.</span></div><a href="/featured-picks/">See all 10 with buying checklists</a></div><div class="np-spot-grid">'+''.join(spotlight)+'</div></section>'
    public_html=public_html.replace('<section class="wrap" aria-labelledby="featured-guides">',spotlight_html+'<section class="wrap" aria-labelledby="featured-guides">',1)
    public_html=public_html.replace('</style>',"""
    .np-spotlight{margin:24px auto 32px}.np-spot-head{display:flex;justify-content:space-between;align-items:end;gap:16px;margin-bottom:13px}
    .np-spot-head p{font-size:10px;font-weight:850;letter-spacing:.12em;color:#35674e;margin:0 0 4px}
    .np-spot-head h2{font-size:24px;margin:0 0 4px;color:#26382f}.np-spot-head span{font-size:12px;color:#5a6c60}
    .np-spot-head>a{color:#275a44;font-size:13px;font-weight:800}
    .np-spot-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
    .np-spot-card{background:#fff;border:1px solid #dde6de;border-radius:9px;display:flex;flex-direction:column;overflow:hidden}
    .np-spot-photo{height:154px;background:#f8faf8;padding:11px;display:grid;place-items:center}
    .np-spot-photo img{max-width:100%;width:100%;height:130px;object-fit:contain}
    .np-spot-info{display:flex;flex-direction:column;align-items:stretch;flex:1;padding:12px;gap:8px}
    .np-spot-info small{font-size:10px;font-weight:800;color:#3b604a}
    .np-spot-info h3{font-size:13px;line-height:1.4;min-height:3.9em;margin:0}
    .np-spot-info h3 a{color:#25352b;text-decoration:none}.np-spot-info h3 a:hover{text-decoration:underline}
    .np-spot-buy{background:#f1c85c;color:#2c2d1f;padding:10px 7px;text-align:center;border-radius:5px;text-decoration:none;font-size:12px;font-weight:850;margin-top:auto;min-height:42px}
    .np-spot-paid{font-size:9px;color:#65746a;text-align:center}
    @media(max-width:750px){.np-spot-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.np-spot-head{align-items:start}.np-spot-head h2{font-size:20px}}
    @media(max-width:385px){.np-spot-grid{grid-template-columns:1fr 1fr}.np-spot-info{padding:9px}.np-spot-photo{height:130px}.np-spot-photo img{height:105px}.np-spot-head{flex-direction:column}}
    </style>""",1)

    public_html=public_html.replace('</style>',"/* Quiet editorial storefront */\n:root{--green:#245449;--deep:#24342e;--ink:#222923;--muted:#626a63;--line:#e3e5df;--bg:#fafaf8;--gold:#efc65c;--mint:#e8efe9;--red:#a52d35}\n.status{background:#27352e}.nav{background:#fff;box-shadow:none}.nav .logo{color:#222923}.logo span{color:#38674f}.nav .search{background:#f7f7f4}.nav .search input,.nav .search button{color:#38674f}.brand-hero{display:flex;align-items:center;justify-content:space-between;gap:24px;background:#f0f2ec;color:#222923;border:1px solid #e0e4db;border-radius:8px;box-shadow:none;padding:22px 28px;margin:22px auto 16px}.brand-hero:before{display:none}.brand-hero h2{font-size:clamp(25px,3vw,34px);font-weight:700;letter-spacing:-.035em;margin:0 0 7px;line-height:1.2}.brand-hero p{font-size:14px;color:#626a63;margin:0;max-width:65ch}.hero-actions{margin:0;flex-shrink:0}.hero-primary{background:#245449;color:white}.hero-actions a{border-radius:5px;font-size:13px;min-height:40px}.intro{border-radius:7px;padding:16px 20px;margin:16px 0 12px;background:#fff}.intro h1{font-size:25px;letter-spacing:-.03em}.tagline{display:none}.stats2 b{color:#245449;font-size:17px}.chip{border-radius:5px}.chip.active{background:#245449;border-color:#245449}.product{border-radius:7px;box-shadow:none;transition:border-color .15s}.product:hover{transform:none;box-shadow:none;border-color:#9ea99e}.cardbody{padding:12px}.buy{background:#efc65c;border-radius:5px;min-height:40px;color:#222923}.buy:hover{background:#e7b94d}.discount{border-radius:3px;background:#a52d35}.promoamount{color:#a52d35}.cardbody .reported{background:#f6ecea;color:#8a3532}.save,.save[aria-pressed=true],.foot a,.codebutton{color:#245449}.guidegrid .panel{border:1px solid var(--line);border-radius:7px;box-shadow:none}.guidegrid .panel:hover{border-color:#9ea99e}.guidegrid .panel strong{font-size:16px}.featured-strip{margin:22px auto 26px}.strip-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:12px}.strip-head h2{font-size:21px;letter-spacing:-.03em;margin:0}.strip-head p{color:var(--muted);margin:3px 0 0;font-size:12px}.strip-controls{display:flex;gap:6px;align-items:center}.strip-controls button{width:38px;height:38px;border:1px solid var(--line);background:#fff;color:#222923;border-radius:5px;font-size:22px;line-height:1}.strip-controls button:disabled{opacity:.35;cursor:default}.strip-track{display:grid;grid-auto-flow:column;grid-auto-columns:calc((100% - 56px)/5);gap:14px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:thin;padding:0 0 10px;overscroll-behavior-inline:contain}.strip-track>.product{scroll-snap-align:start;min-width:0}.strip-track .photo img{padding:14px}.strip-track .cardbody .name{font-size:13px}.strip-track .product{min-height:100%}.strip-track:focus-visible{outline:2px solid #245449;outline-offset:3px}.reviewnote{background:#f6f3eb;border-color:#b6a570;color:#5f5845}.nav .wrap a:focus-visible,.nav button:focus-visible{outline-color:#245449}@media(max-width:1050px){.strip-track{grid-auto-columns:calc((100% - 42px)/4)}}@media(max-width:760px){.brand-hero{align-items:flex-start;flex-direction:column;gap:12px;padding:18px;margin-top:12px}.brand-hero h2{font-size:25px}.strip-track{grid-auto-columns:calc((100% - 20px)/2.2);gap:10px}.strip-head h2{font-size:18px}.strip-controls button{width:34px;height:34px}.intro{padding:14px}.intro h1{font-size:22px}}"+'</style>',1)
    public_html=public_html.replace('<main class="wrap" id="main">',"<section class=\"wrap brand-hero\" id=\"brand-hero\" aria-label=\"Discover NewestPicks\"><div><h2>Find something worth buying.</h2><p>Browse Amazon product picks, reported offers and independent buying guides.</p></div><div class=\"hero-actions\"><a class=\"hero-primary\" href=\"#/all\">Browse all products</a></div></section><section class=\"wrap featured-strip\" id=\"featured-strip\" aria-labelledby=\"strip-title\" hidden><div class=\"strip-head\"><div><h2 id=\"strip-title\">Featured picks</h2><p id=\"strip-caption\">Recently researched products</p></div><div class=\"strip-controls\"><button id=\"strip-prev\" type=\"button\" aria-label=\"Previous products\">‹</button><button id=\"strip-next\" type=\"button\" aria-label=\"Next products\">›</button></div></div><div class=\"strip-track\" id=\"strip-track\" tabindex=\"0\" aria-label=\"Featured product carousel\"></div></section>"+'<main class="wrap" id="main">',1)
    public_html=public_html.replace("const el=document.getElementById('main');","const el=document.getElementById('main');document.getElementById('brand-hero').hidden=path!=='/'||!!p.get('q')||Number(p.get('page')||1)>1;")
    public_html=public_html.replace('function render(){',"function refreshStrip(path,p){const section=document.getElementById('featured-strip'),track=document.getElementById('strip-track');const show=path==='/'&&!p.get('q')&&Number(p.get('page')||1)===1;const ds=[...products].sort((a,b)=>Number(active(b))-Number(active(a))||(Date.parse(b.promo?.observedAt||b.observedAt||b.observedOn)||0)-(Date.parse(a.promo?.observedAt||a.observedAt||a.observedOn)||0)).slice(0,15);section.hidden=!show||!ds.length;if(section.hidden)return;const key=JSON.stringify(ds.map(d=>[d.asin,d.t,d.img,active(d),d.promo?.percent,d.promo?.code,saved.has(d.asin)]));if(track.dataset.key!==key){track.dataset.key=key;track.innerHTML=ds.map(card).join('');}document.getElementById('strip-caption').textContent=ds.some(d=>active(d))?'Recent reported offers and product picks':'Recently researched products · check current offers on Amazon';updateStripButtons();}\nfunction updateStripButtons(){const t=document.getElementById('strip-track');document.getElementById('strip-prev').disabled=t.scrollLeft<=2;document.getElementById('strip-next').disabled=t.scrollLeft+t.clientWidth>=t.scrollWidth-2;}\nfunction moveStrip(dir){const t=document.getElementById('strip-track');t.scrollBy({left:dir*Math.max(1,t.clientWidth*.85),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}\ndocument.getElementById('strip-prev').addEventListener('click',()=>moveStrip(-1));document.getElementById('strip-next').addEventListener('click',()=>moveStrip(1));document.getElementById('strip-track').addEventListener('scroll',updateStripButtons,{passive:true});window.addEventListener('resize',updateStripButtons);"+'\nfunction render(){',1)
    public_html=public_html.replace("Number(p.get('page')||1)>1;","Number(p.get('page')||1)>1;refreshStrip(path,p);",1)
    public_html=public_html.replace("fetch('./catalogo.json',{cache:'no-store'})","fetch('./catalogo.json',{cache:'no-cache'})")
    public_html=public_html.replace("loading=\"${detail?'eager':'lazy'}\"","decoding=\"async\" loading=\"${detail?'eager':'lazy'}\"")
    public_html=public_html.replace("Research catalog","Product picks")
    public_html=public_html.replace('<a href="./blog/">Blog</a>','<a href="/more-picks/">More picks</a><a href="./blog/">Blog</a>',1)
    public_html=public_html.replace('<a class="hero-primary" href="#/all">Browse all products</a>','<a class="hero-primary" href="#/all">Browse all products</a> <a href="/more-picks/" style="color:var(--green)">More product picks →</a>',1)
    public_html=public_html.replace('const photo=(d,badge=false,detail=false)=>','const photo=(d,badge=false,detail=false)=>d.linkOnly?\x60<a class="photo" href="\x24{E(d.url)}" target="_blank" rel="sponsored nofollow noopener"><span class="missing">View product photo on Amazon</span></a>\x60:')
    public_html=public_html.replace("isAll?products:path==='/coupons'?deals.filter(d=>d.promo.code):deals","isAll?products:path==='/coupons'?deals.filter(d=>d.promo.code):deals")
    public_html=public_html.replace("'Latest reported promotions'","'Latest reported deals'")
    public_html=public_html.replace("const ds=[...products].sort","const ds=products.filter(d=>!d.linkOnly&&active(d)).sort")
    public_html=public_html.replace('Featured picks','Featured deals').replace('Browse all products</a>','Browse all products</a>').replace('Find something worth buying.','Find the latest Amazon deals.').replace('Browse Amazon product picks, reported offers and independent buying guides.','Browse recently reported discounts. Check current prices and eligibility on Amazon.')
    public_html=public_html.replace('Recently researched products · check current offers on Amazon','Check current offers on Amazon').replace('Recent reported offers and product picks','Recently reported discounts')
    # Give shoppers a direct route to the strongest current reported offers.
    public_html=public_html.replace('<a class="hero-primary" href="#/all">Browse all products</a>','<a class="hero-primary" href="/featured-picks/">Shop product picks</a> <a href="#/all">All products</a>',1)
    public_html=public_html.replace('Featured deals','Featured deals').replace('Check offer on Amazon','Check on Amazon')
    # Shareable editorial destinations use stable URLs and do not advertise expired discounts.
    public_html=public_html.replace('</footer>','<p><a href="/blog/practical-kitchen-gifts/">Kitchen gift ideas</a> · <a href="/blog/headphone-gift-buying-guide/">Headphone gift guide</a> · <a href="/blog/vegetable-chopper-vs-knife/">Meal prep guide</a></p><p><strong>Practical buying guides:</strong> <a href="/blog/usb-c-charger-watts-cable-guide/">USB-C chargers</a> · <a href="/blog/cordless-drill-12v-vs-18v-buying-guide/">Cordless drills</a> · <a href="/blog/air-fryer-size-capacity-buying-guide/">Air fryer sizes</a> · <a href="/blog/electric-toothbrush-head-compatibility-guide/">Toothbrush refills</a> · <a href="/amazon-deal-calculator/">Free deal calculator</a></p></footer>',1)
    from build_seo import TRACK
    public_html=public_html.replace('</body>',TRACK+'</body>')
    public_html=public_html.replace('</footer>','<p><a href="/privacy/">Privacy</a> · <a href="/affiliate-disclosure/">Affiliate disclosure</a></p></footer>',1)
    # Describe the actual site, not unverified prices, ratings or offers.
    schema={"@context":"https://schema.org","@graph":[
        {"@type":"Organization","@id":"https://www.newestpicks.com/#organization","name":"NewestPicks","url":"https://www.newestpicks.com/","logo":{"@type":"ImageObject","url":"https://www.newestpicks.com/brand-logo.png","width":192,"height":192}},
        {"@type":"WebSite","@id":"https://www.newestpicks.com/#website","name":"NewestPicks","url":"https://www.newestpicks.com/","inLanguage":"en-US","publisher":{"@id":"https://www.newestpicks.com/#organization"}},
        {"@type":"WebPage","@id":"https://www.newestpicks.com/#webpage","url":"https://www.newestpicks.com/","name":"Newest Amazon deals & coupon finds","description":"Independent Amazon US shopping research, reported promotions and buying guides.","isPartOf":{"@id":"https://www.newestpicks.com/#website"},"inLanguage":"en-US"}
    ]}
    markup='<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace('<','\\u003c')+'</script>'
    public_html=public_html.replace('</head>',markup+'</head>',1)
    # Progressive catalog: show every product on home, with verified active offers first.
    public_html=public_html.replace("isAll?products:path==='/coupons'?deals.filter(d=>d.promo.code):deals", "isAll?products:path==='/coupons'?deals.filter(d=>d.promo.code):products")
    public_html=public_html.replace('Latest reported deals','All products · recent deals first').replace('Latest reported promotions','All products · recent deals first')
    public_html=public_html.replace('function render(){','let catalogObserver=null,catalogRoute=null,catalogLimit=48;function render(){if(catalogObserver){catalogObserver.disconnect();catalogObserver=null;}if(catalogRoute!==location.hash){catalogRoute=location.hash;catalogLimit=48;}')
    public_html=public_html.replace('const pages=Math.max(1,Math.ceil(ds.length/48)),n=Math.max(1,Math.min(pages,parseInt(p.get(\'page\'))||1));','const pages=Math.max(1,Math.ceil(ds.length/48)),n=1;catalogLimit=Math.max(catalogLimit,48);')
    public_html=public_html.replace('${ds.length} results · Page ${n} of ${pages}','<span id="catalog-count">${Math.min(catalogLimit,ds.length)} of ${ds.length} products</span>')
    public_html=public_html.replace('grid(ds.slice((n-1)*48,n*48))+pager', "grid(ds.slice(0,catalogLimit))+(catalogLimit<ds.length?'<div id=\"catalog-more\" style=\"text-align:center;padding:24px\"><button type=\"button\" id=\"catalog-next\" class=\"chip\">Load more products</button></div>':'')")
    public_html=public_html.replace("document.getElementById('min').value=String(min);", """const more=document.getElementById('catalog-more');if(more){const loadMore=()=>{if(!more.isConnected)return;const target=el.querySelector('.grid');const next=ds.slice(catalogLimit,catalogLimit+48);if(!target||!next.length)return;target.insertAdjacentHTML('beforeend',next.map(card).join(''));catalogLimit+=48;document.getElementById('catalog-count').textContent=Math.min(catalogLimit,ds.length)+' of '+ds.length+' products';if(catalogObserver)catalogObserver.unobserve(more);if(catalogLimit>=ds.length){more.remove();if(catalogObserver)catalogObserver.disconnect();}else if(catalogObserver&&catalogLimit<300)catalogObserver.observe(more);};document.getElementById('catalog-next').onclick=loadMore;if(catalogLimit<300&&'IntersectionObserver' in window){catalogObserver=new IntersectionObserver(entries=>{if(entries.some(entry=>entry.isIntersecting))loadMore();},{rootMargin:'600px'});catalogObserver.observe(more);}}document.getElementById('min').value=String(min);""")
    # If a product photo fails, remove its card instead of showing an empty image placeholder.
    public_html=public_html.replace("if(i.tagName==='IMG'){i.hidden=true;", "if(i.tagName==='IMG'){const card=i.closest('article.product');if(card){card.remove();return;}i.hidden=true;")
    # A full snapshot replaces the initial batch rather than keeping stale records.
    public_html=public_html.replace("const merged=new Map(baseProducts.map(d=>[d.asin,d]));","const merged=snap.fullCatalog===true?new Map():new Map(baseProducts.map(d=>[d.asin,d]));")
    # Make the coupon section visible from both navigation and the homepage summary.
    public_html=public_html.replace('<a href="#/coupons">Coupons</a>','<a href="#/coupons">Coupons <span id="nav-coupon-count" aria-label="Active codes"></span></a>',1)
    public_html=public_html.replace('<span><b>${activeCodes()}</b> recent coupon codes</span>','<a href="#/coupons" style="color:var(--green);font-weight:600"><b>${activeCodes()}</b> coupon codes →</a>')
    public_html=public_html.replace("document.getElementById('couponcount').textContent=deals.length+' reported offers';","document.getElementById('couponcount').textContent=deals.length+' reported offers';document.getElementById('nav-coupon-count').textContent=activeCodes()?'('+activeCodes()+')':'';")
    public_html=public_html.replace('Check on Amazon</a><span class="paid">Paid link</span>','See current price on Amazon</a><span class="paid">Paid link · prices may change</span>')
    public_html=public_html.replace('Reveal code</button>','Reveal code &amp; copy</button>')
    public_html=public_html.replace("if(!d||!active(d)){render();return}const out=b.nextElementSibling;if(out.hidden){", """if(!d||!d.promo?.code||(!active(d)&&!b.closest('.coupon-card'))){render();return}const out=b.nextElementSibling;if(out.hidden){
      const url=new URL(d.url,location.href);
      if(url.protocol!=='https:'||!['amazon.com','www.amazon.com'].includes(url.hostname))return;
      navigator.clipboard?.writeText(d.promo.code).then(()=>{b.textContent='Copied!'}).catch(()=>{});
      
    """)
    # Display one recent reported USD amount, with the source and expiration.
    public_html=public_html.replace('const card=d=>',"const usd=c=>(c/100).toLocaleString('en-US',{style:'currency',currency:'USD'});const priceFallback=()=>`<div class=\"price-fallback\"><small>See the latest price using the button below.</small></div>`;const price=d=>{const p=d.reportedPrice;if(!p||!Number.isInteger(p.amountCents)||p.amountCents<=0||!Number.isFinite(Date.parse(p.hideAfter))||Date.now()>=Date.parse(p.hideAfter)||(p.code&&(!active(d)||d.promo.code!==p.code)))return priceFallback();const ref=Number.isInteger(p.referenceCents)&&p.referenceCents>p.amountCents;const label=p.referenceType==='amazon_uvp'?'List price':p.referenceType==='median_90d'||p.referenceType==='median90d'?'90-day median':'Reference price';return `<div class=\"price-report\" data-price-expiry=\"${E(p.hideAfter)}\">${ref?`<div class=\"price-before\">${label}: <s>${usd(p.referenceCents)}</s></div>`:''}<strong>${usd(p.amountCents)}</strong>${p.code?' <span class=\"price-with-code\">with code</span>':''}${ref?`<span class=\"price-savings\">Save ${usd(p.referenceCents-p.amountCents)} vs. reference</span>`:''}<small>Amazon price data · <a href=\"${E(p.source)}\" target=\"_blank\" rel=\"noopener nofollow\">Source</a> · ${E(new Date(p.checkedAt).toLocaleString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',hour:'numeric',minute:'2-digit'}))} ET. Price and availability on Amazon at purchase apply.</small></div>`};setInterval(()=>document.querySelectorAll('[data-price-expiry]').forEach(el=>{if(Date.now()>=Date.parse(el.dataset.priceExpiry))el.outerHTML=priceFallback()}),30000);"+'const card=d=>',1)
    public_html=public_html.replace('${promo(d)}<a class="detailslink"', '${promo(d)}${price(d)}<a class="detailslink"')
    public_html=public_html.replace('<aside>${promo(d)}','<aside>${promo(d)}${price(d)}')
    public_html=public_html.replace('</style>','.price-report{margin:8px 0}.price-fallback{margin:8px 0;padding:10px 11px;border:1px solid #e2e8e3;border-radius:8px;background:#f7f9f7;line-height:1.4}.price-fallback strong{display:block;font-size:13px;color:#253e32}.price-fallback small{display:block;font-size:11px;color:#626a63;margin-top:3px}.price-report strong{font-size:24px;color:#253e32;letter-spacing:-.025em}.price-before{font-size:12px;color:#626a63}.price-with-code{font-size:11px;color:#626a63}.price-savings{display:block;font-size:12px;color:#245449;font-weight:700}.price-report small{display:block;font-size:11px;color:#626a63;line-height:1.4}.price-report small a{color:inherit;text-decoration:underline}</style>',1)
    # Remove redundant coupon and missing end-date text from every promotion card.
    public_html=public_html.replace("<span class=\"couponhint\">${d.promo.code?(d.promo.discountBasis==='code'?'Code discount':'Reported savings with code'):'No separate code reported'} · ${d.promo.reportedEnd?`ends ${E(d.promo.reportedEnd)}`:\"end date not provided\"}</span>",'')
    assert 'No separate code reported' not in public_html, 'Old card hint still present'
    # Real crawlable routes alongside the interactive filters.
    from build_seo import SHOP_PAGES
    shopnav='<nav class="wrap shopnav" aria-label="Shopping categories"><strong>Shop by category</strong><div>'+''.join('<a href="/'+path+'">'+label+'</a>' for path,label in (('amazon-deals/','Deals'),('amazon-coupons/','Coupons'),('electronics-deals/','Electronics'),('kitchen-deals/','Kitchen'),('home-deals/','Home & Garden'),('beauty-deals/','Beauty'),('tools-deals/','Tools'),('deals-under-25/','$25 budget'),('deals-under-50/','$50 budget')))+'</div></nav>'
    # Keep the crawlable shopping pages in the footer, not a duplicate shopping toolbar.
    public_html=public_html.replace('</footer>', '<details class="shopping-guides"><summary>Shopping guides by category</summary>'+shopnav.replace('<strong>Shop by category</strong>','')+'</details></footer>',1)
    public_html=public_html.replace('</style>','.shopnav{margin:12px auto 18px}.shopnav strong{display:block;font-size:13px;margin-bottom:8px}.shopnav>div{display:flex;gap:7px;overflow-x:auto;padding:3px 2px 8px;scrollbar-width:thin}.shopnav a{flex:0 0 auto;border:1px solid var(--line);background:#fff;border-radius:5px;padding:8px 12px;text-decoration:none;font-size:12px;font-weight:650;color:var(--green)}.shopnav a:hover,.shopnav a:focus-visible{border-color:var(--green)}.cardbody .tag.reported{font-size:9px}.cardbody .promoamount{font-size:18px}.cardbody .name{min-height:2.8em;line-height:1.4}.cardbody .buy{min-height:44px}.price-report small{font-size:11px;line-height:1.35}.price-fallback{padding:8px}.price-before{font-size:12px}.detailslink{min-height:28px;display:flex;align-items:center;justify-content:center}.skiplink{position:absolute;left:12px;top:-100px;padding:10px;background:#fff;z-index:100}.skiplink:focus{top:12px}@media(max-width:700px){.cardbody .buy{min-height:44px}.shopnav{margin-top:8px}.shopnav a{min-height:40px;display:flex;align-items:center}.cardbody .name{font-size:13px}.price-report strong{font-size:20px}.price-report small{font-size:10px}.price-fallback strong{font-size:12px}}'+'</style>',1)
    public_html=public_html.replace('<nav class="nav">','<a class="skiplink" href="#main">Skip to products</a><nav class="nav">',1)
    # Keep hash navigation intact; handle the skip control without routing.
    public_html=public_html.replace('window.addEventListener(\'hashchange\',()=>{render();window.scrollTo(0,0)});','document.querySelector(".skiplink").addEventListener("click",e=>{e.preventDefault();const m=document.getElementById("main");m.setAttribute("tabindex","-1");m.focus();m.scrollIntoView({block:"start"});});window.addEventListener(\'hashchange\',()=>{render();window.scrollTo(0,0)});',1)
    # Preconnect to the main image host, prioritize the first visible product image.
    public_html=public_html.replace('</head>','<link rel="preconnect" href="https://m.media-amazon.com" crossorigin></head>',1)
    public_html=public_html.replace('track.innerHTML=ds.map(card).join(\'\');','track.innerHTML=ds.map(card).join(\'\');const first=track.querySelector("img");if(first){first.loading="eager";first.fetchPriority="high";}',1)
    # Track actionable shopper interactions without collecting search text or coupon values.
    metrics="""<script>(function(){function emit(event,data){window.dataLayer=window.dataLayer||[];window.dataLayer.push(Object.assign({event:event,page_path:location.pathname,page_section:(location.hash.slice(1).split('?')[0]||'/').split('/').slice(0,3).join('/')},data));}document.addEventListener('click',function(e){const b=e.target.closest('button[data-asin]');if(b)emit(b.nextElementSibling&&b.nextElementSibling.hidden?'coupon_reveal':'coupon_copy_attempt',{product_asin:b.dataset.asin});const s=e.target.closest('[data-save]');if(s)emit('save_pick_toggle',{product_asin:s.dataset.save});if(e.target.closest('#catalog-next'))emit('catalog_load_more',{});},true);document.addEventListener('change',function(e){if(['min','sort'].includes(e.target.id))emit('catalog_filter',{filter_name:e.target.id,filter_value:e.target.value});});document.addEventListener('submit',function(e){if(e.target.id==='search')emit('catalog_search',{});});})();</script>"""
    public_html=public_html.replace('</body>',metrics+'</body>',1)

    # Replace the original disconnected filters with a single composable catalog query.
    public_html=public_html.replace('const card=d=>',"const filterPrice=(d,now=Date.now())=>{const p=d.reportedPrice;return p&&Number.isInteger(p.amountCents)&&p.amountCents>0&&Number.isFinite(Date.parse(p.hideAfter))&&now<Date.parse(p.hideAfter)&&(!p.code||(active(d,now)&&d.promo.code===p.code))?p.amountCents:null};\nconst discountOf=(d,now=Date.now())=>active(d,now)?Number(d.promo.percent)||0:0;\nconst savingsOf=(d,now=Date.now())=>{const amount=filterPrice(d,now),ref=d.reportedPrice?.referenceCents;return amount!==null&&Number.isInteger(ref)&&ref>amount?ref-amount:null};\nfunction filterCatalog(items,f,now=Date.now()){\n const q=String(f.q||'').toLowerCase().trim().split(/\\s+/).filter(Boolean);\n const max=Number(f.budget)||0,min=Number(f.min)||0;\n const ds=items.filter(d=>{\n  const amount=filterPrice(d,now),on=active(d,now),code=on&&!!d.promo.code;\n  return (!f.cat||d.cat===f.cat)&&q.every(t=>(d.t+' '+d.asin).toLowerCase().includes(t))&&(!min||discountOf(d,now)>=min)&&(!max||(amount!==null&&amount<=max*100))&&(!f.priced||amount!==null)&&(f.offer!=='deals'||on)&&(f.offer!=='coupons'||code);\n });\n const cmp=(a,b)=>{const pa=filterPrice(a,now),pb=filterPrice(b,now),sa=savingsOf(a,now),sb=savingsOf(b,now);\n  if(f.sort==='price-low'||f.sort==='price-high'){if(pa===null||pb===null)return Number(pa===null)-Number(pb===null);return f.sort==='price-low'?pa-pb:pb-pa;}\n  if(f.sort==='savings'){if(sa===null||sb===null)return Number(sa===null)-Number(sb===null);return sb-sa;}\n  if(f.sort==='off')return discountOf(b,now)-discountOf(a,now);\n  if(f.sort==='end')return (active(a,now)?Date.parse(a.promo.hideAfter):Infinity)-(active(b,now)?Date.parse(b.promo.hideAfter):Infinity)||0;\n  if(f.sort==='az')return a.t.localeCompare(b.t);\n  return Number(active(b,now))-Number(active(a,now))||Number(filterPrice(b,now)!==null)-Number(filterPrice(a,now)!==null)||((Date.parse(b.promo?.observedAt||b.observedAt||b.observedOn)||0)-(Date.parse(a.promo?.observedAt||a.observedAt||a.observedOn)||0))||discountOf(b,now)-discountOf(a,now);\n };\n return ds.sort(cmp);\n}\nconst opts=(values,chosen)=>values.map(([v,t])=>'<option value=\"'+E(v)+'\"'+(String(v)===String(chosen)?' selected':'')+'>'+E(t)+'</option>').join('');\nfunction filterControls(f,path,p){\n const reset=path==='/saved'?'#/saved':'#/all';\n const filters=!!(f.cat||f.offer!=='all'||f.budget||f.min||f.priced||f.q||f.sort!=='new');\n return '<section class=\"filterpanel\" id=\"catalog-filters\" aria-label=\"Filter products\"><div class=\"filtertop\"><div><h2>Find your next deal</h2><p>Combine filters to narrow the catalog.</p></div>'+(filters?'<a class=\"filterreset\" href=\"'+reset+'\" data-filter-nav>Clear all</a>':'')+'</div><div class=\"filterfields\"><label>Category<select id=\"cat\">'+opts([['','All categories'],...Object.entries(cats)],f.cat)+'</select></label><label>Offer type<select id=\"offer\">'+opts([['all','All products'],['deals','Active deals'],['coupons','With coupon code']],f.offer)+'</select></label><label>Price range<select id=\"budget\">'+opts([['0','Any price'],['10','Up to $10'],['25','Up to $25'],['50','Up to $50'],['100','Up to $100'],['200','Up to $200']],f.budget||0)+'</select></label><label>Discount<select id=\"min\">'+opts([['0','Any discount'],['10','10% or more'],['20','20% or more'],['30','30% or more'],['50','50% or more'],['60','60% or more'],['70','70% or more'],['80','80% or more']],f.min||0)+'</select></label><label>Sort by<select id=\"sort\">'+opts([['new','Newest first'],['off','Biggest discount'],['price-low','Price: low to high'],['price-high','Price: high to low'],['savings','Most dollars saved'],['end','Ending soon'],['az','Name A–Z']],f.sort)+'</select></label></div><div class=\"filterbottom\"><label><input id=\"priced\" type=\"checkbox\" '+(f.priced?'checked':'')+'> Only products with a recent reported price</label><span>Budget filters exclude unknown prices.</span></div>'+(f.q?'<p class=\"filtersearch\">Search: <b>'+E(f.q)+'</b> <a data-filter-nav href=\"'+E(link(path,p,{q:null}))+'\">Clear search</a></p>':'')+'</section>';\n}\n"+'const card=d=>',1)
    start=public_html.index("const isSaved=path==='/saved';")
    finish=public_html.index('const pages=Math.max',start)
    public_html=public_html[:start]+"""const isSaved=path==='/saved';const isAll=true;const cat=path.startsWith('/category/')?path.split('/')[2]:(p.get('cat')||'');const q=p.get('q')||'';const min=Number(p.get('min')||0);const sort=p.get('sort')||'new';const offer=p.get('offer')|| (path==='/coupons'?'coupons':'all');const budget=Number(p.get('budget')||0);const priced=p.get('priced')==='1';const filters={cat,q,min,sort,offer,budget,priced};const ds=filterCatalog(isSaved?products.filter(d=>saved.has(d.asin)):products,filters);"""+public_html[finish:]
    start=public_html.index('const chips=[',start)
    finish=public_html.index('let pager=',start)
    public_html=public_html[:start]+public_html[finish:]
    start=public_html.index('<div class="chips">${chips}</div>',start)
    finish=public_html.index('grid(ds.slice(0,catalogLimit))',start)
    public_html=public_html[:start]+"""`+filterControls(filters,path,p)+`<div class="sectionhead resultshead"><div><h2>${isSaved?'Your saved products':cat&&cats[cat]?E(cats[cat]):offer==='coupons'?'Coupon codes':offer==='deals'?'Active deals':'Browse products'}</h2><p aria-live="polite"><span id="catalog-count">${Math.min(catalogLimit,ds.length)} of ${ds.length} products</span></p></div><a class="subtlelink" data-filter-nav href="${isSaved?'#/all':'#/saved'}">${isSaved?'Browse all':'Saved picks'}</a></div>`+"""+public_html[finish:]
    # The preceding expression originally opened a template literal after +notice+.
    public_html=public_html.replace('+notice+``+filterControls','+notice+filterControls',1)
    start=public_html.index("document.getElementById('min').value=String(min);",start)
    finish=public_html.index("\n}",start)
    public_html=public_html[:start]+"""for(const key of ['cat','offer','budget','min','sort','priced']){const control=document.getElementById(key);control.onchange=()=>{const next=new URLSearchParams(p);const nextPath=isSaved?'/saved':'/all';for(const name of ['cat','offer','budget','min','sort','priced']){const node=document.getElementById(name);const value=name==='priced'?(node.checked?'1':''):node.value;if(!value||value==='0'||(name==='offer'&&value==='all')||(name==='sort'&&value==='new'))next.delete(name);else next.set(name,value);}next.delete('page');filterScroll=true;filterFocus=key;location.hash=nextPath+(next.size?'?'+next:'');};}"""+public_html[finish:]
    # Make filter changes stay at the results rather than jumping to the top of the page.
    public_html=public_html.replace('let catalogObserver=null,catalogRoute=null,catalogLimit=48;', 'let catalogObserver=null,catalogRoute=null,catalogLimit=48,filterScroll=false,filterFocus="";',1)
    public_html=public_html.replace("window.addEventListener('hashchange',()=>{render();window.scrollTo(0,0)});", """document.addEventListener('click',e=>{if(e.target.closest('[data-filter-nav]'))filterScroll=true;});window.addEventListener('hashchange',()=>{const stay=filterScroll,key=filterFocus;filterScroll=false;filterFocus='';render();if(stay){const panel=document.getElementById('catalog-filters');if(panel){panel.scrollIntoView({block:'start'});if(key)document.getElementById(key)?.focus({preventScroll:true});}}else window.scrollTo(0,0)});""",1)
    public_html=public_html.replace("const show=path==='/'&&!p.get('q')&&Number(p.get('page')||1)===1;","const show=path==='/'&&p.size===0;",1)
    public_html=public_html.replace("path!=='/'||!!p.get('q')||Number(p.get('page')||1)>1;refreshStrip(path,p);","path!=='/'||p.size>0;refreshStrip(path,p);",1)
    public_html=public_html.replace('if([\'min\',\'sort\'].includes(e.target.id))','if([\'cat\',\'offer\',\'budget\',\'min\',\'sort\',\'priced\'].includes(e.target.id))',1)
    public_html=public_html.replace("filter_value:e.target.value","filter_value:e.target.type==='checkbox'?String(e.target.checked):e.target.value",1)
    public_html=public_html.replace('</style>','.filterpanel{background:#fff;border:1px solid var(--line);border-radius:8px;padding:16px;margin:16px 0 18px;scroll-margin-top:80px}.filtertop{display:flex;align-items:center;justify-content:space-between;gap:14px;margin-bottom:12px}.filtertop h2{margin:0;font-size:19px;letter-spacing:-.025em}.filtertop p{margin:3px 0 0;font-size:12px;color:var(--muted)}.filterreset{color:var(--green);font-weight:650;font-size:12px;white-space:nowrap}.filterfields{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}.filterfields label{display:flex;flex-direction:column;gap:5px;font-size:11px;font-weight:700;color:var(--muted);min-width:0}.filterfields select{width:100%;min-height:42px;background:#fafaf8;border:1px solid #dce3dc;border-radius:5px;color:var(--ink);padding:8px;font-size:13px}.filterbottom{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:12px;font-size:12px;color:var(--muted)}.filterbottom label{display:flex;align-items:center;gap:6px;color:var(--ink)}.filterbottom input{accent-color:var(--green);width:17px;height:17px}.filtersearch{font-size:13px;margin:9px 0 0}.resultshead{margin-top:10px}.shopping-guides summary{cursor:pointer;font-size:12px;font-weight:600}.shopping-guides .shopnav{width:100%;margin:8px 0}.shopping-guides .shopnav a{font-size:11px;padding:5px 8px;background:transparent;border:0;text-decoration:underline}@media(max-width:850px){.filterfields{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:540px){.filterpanel{padding:12px;scroll-margin-top:20px}.filterfields{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.filterfields label:last-child{grid-column:1/-1}.filterfields select{min-height:44px}.filtertop h2{font-size:17px}.filterbottom{gap:6px}.filterbottom span{font-size:11px}}'+'</style>',1)
    # Search retains the chosen filters and a category route's current selection.
    public_html=public_html.replace("location.hash='/all?q='+encodeURIComponent(e.target.q.value)", """const [route,query='']=(location.hash.slice(1)||'/').split('?');const next=new URLSearchParams(query);if(route.startsWith('/category/'))next.set('cat',route.split('/')[2]);if(route==='/coupons'&&!next.has('offer'))next.set('offer','coupons');const q=e.target.q.value.trim();if(q)next.set('q',q);else next.delete('q');next.delete('page');filterScroll=true;location.hash=(route==='/saved'?'/saved':'/all')+(next.size?'?'+next:'')""",1)
    public_html=public_html.replace("const k=current().map(d=>d.asin+':'+d.promo.percent+':'+d.promo.code).join('|');", """const q=new URLSearchParams(location.hash.split('?')[1]||'');const priceSensitive=q.has('budget')||q.has('priced')||['price-low','price-high','savings'].includes(q.get('sort'));const k=current().map(d=>d.asin+':'+d.promo.percent+':'+d.promo.code).join('|')+(priceSensitive?'|'+products.filter(d=>filterPrice(d)!==null).map(d=>d.asin).join(','):'');""",1)
    assert 'id="catalog-filters"' in public_html and '<div class="chips">${chips}</div>' not in public_html
    # Make unavailable offers explicit instead of presenting ordinary picks as deals.
    public_html=public_html.replace("Find the latest Amazon deals.","Amazon deals & product picks.")
    public_html=public_html.replace("Browse recently reported discounts. Check current prices and eligibility on Amazon.","Explore current reported deals when available, or check prices directly on Amazon.")
    public_html=public_html.replace("const offer=p.get('offer')|| (path==='/coupons'?'coupons':'all');","const offer=p.get('offer')|| (path==='/coupons'?'coupons':path==='/'&&p.get('sort')==='off'?'deals':'all');")
    public_html=public_html.replace("offer==='deals'?'Active deals':'Browse products'","offer==='deals'?'Active deals':path==='/'?'Product picks · current offers first':'Browse products'")
    public_html=public_html.replace('</style>','.price-fallback{padding:0;border:0;background:transparent;margin:3px 0}.price-fallback small{font-size:11px;margin:0;color:var(--muted)}.cardbody .buy{margin-top:6px}.catalog-availability{background:#eef3ed;border:1px solid #dce5dc;border-radius:7px;padding:14px 18px;margin:12px 0;color:var(--ink);font-size:13px}.catalog-availability a{font-weight:700;color:var(--green)}</style>',1)
    public_html=public_html.replace('+notice+filterControls(filters,path,p)', '''+notice+(!deals.length&&(path==='/'||offer==='deals'||offer==='coupons')?'<div class="catalog-availability"><strong>No recently confirmed deals in our catalog.</strong> <a href="https://www.amazon.com/deals?tag=newestpicks20-20" target="_blank" rel="sponsored nofollow noopener">Browse live Amazon deals (paid link)</a>. Product picks below are not advertised as discounted.</div>':'')+filterControls(filters,path,p)''',1)
    public_html=public_html.replace('<p><a href="/privacy/">Privacy</a> · <a href="/affiliate-disclosure/">Affiliate disclosure</a></p>','<p><a href="/privacy/">Privacy</a> · <a href="/affiliate-disclosure/">Affiliate disclosure</a> · <a href="/terms/">Terms of Service</a></p>',1)
    # Clearly labeled historical observations are not active offers.
    public_html=public_html.replace("const price=d=>","""const historyDate=v=>{const t=Date.parse(v);return Number.isFinite(t)?new Date(t).toLocaleDateString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',year:'numeric'}):'date unknown'};
const historicalPrice=d=>{
 const p=d.historicalPrice;
 if(!p||!Number.isInteger(p.amountCents)||p.amountCents<=0)return d.historicalPromo?'':priceFallback();
 const ref=Number.isInteger(p.referenceCents)&&p.referenceCents>p.amountCents;
 const label=p.referenceType==='amazon_uvp'?'List':p.referenceType==='median_90d'||p.referenceType==='median90d'?'90-day median':'Reference';
 const was=ref?'<s aria-label="'+label+' '+usd(p.referenceCents)+'">'+usd(p.referenceCents)+'</s>':'';
 const badge=ref&&d.historicalDiscount?'<b>−'+d.historicalDiscount+'%</b>':'';
 const separate=!ref&&d.historicalPromo?historicalPromo(d):'';
 const note=p.code?'Past price with code':'Past price';
 return '<div class="np-record"><strong>'+usd(p.amountCents)+'</strong>'+was+badge+'<small>'+note+' · <a href="'+E(p.source)+'" target="_blank" rel="noopener nofollow">'+(p.observationDayUTC?p.observationDayUTC+' UTC':historyDate(p.checkedAt))+'</a></small></div>'+separate;
};
const historicalPromo=d=>{const p=d.historicalPromo;if(!p||!Number.isInteger(p.percent)||p.percent<=0||p.percent>=100)return '';return '<div class="np-record"><b>−'+p.percent+'%</b><small>Past offer · '+historyDate(p.observedAt)+'</small></div>'};
const price=d=>""",1)
    public_html=public_html.replace("<span class=\"tag\">CURATED PICK</span><span class=\"timestamp\">No current promotion confirmed</span>","${d.historicalPromo?historicalPromo(d):`<span class=\"tag\">CURATED PICK</span><span class=\"timestamp\">No current promotion confirmed</span>`}",1)
    public_html=public_html.replace("Number(filterPrice(b,now)!==null)-Number(filterPrice(a,now)!==null)||((Date.parse","Number(filterPrice(b,now)!==null)-Number(filterPrice(a,now)!==null)||Number(!!b.historicalPrice)-Number(!!a.historicalPrice)||Number(!!b.historicalPromo)-Number(!!a.historicalPromo)||((Date.parse",1)
    public_html=public_html.replace("const ds=products.filter(d=>!d.linkOnly&&active(d)).sort","const ds=products.filter(d=>!d.linkOnly&&(active(d)||d.historicalPrice||d.historicalPromo)).sort",1)
    public_html=public_html.replace("Number(active(b))-Number(active(a))||","Number(active(b))-Number(active(a))||Number(!!b.historicalPrice)-Number(!!a.historicalPrice)||Number(!!b.historicalPromo)-Number(!!a.historicalPromo)||",1)
    public_html=public_html.replace("ds.some(d=>active(d))?'Recently reported discounts':'Check current offers on Amazon'","ds.some(d=>active(d))?'Current reported offers first':'Historical price and discount reports · verify on Amazon'",1)
    public_html=public_html.replace("Featured deals","Featured picks & deal history",1)
    public_html=public_html.replace("['coupons','With coupon code']","['coupons','With active coupon code'],['history','Previously reported deals']",1)
    public_html=public_html.replace("(f.offer!=='coupons'||code);","(f.offer!=='coupons'||code)&&(f.offer!=='history'||!!d.historicalPromo);",1)
    public_html=public_html.replace("offer==='deals'?'Active deals':path","offer==='deals'?'Active deals':offer==='history'?'Previously reported deals':path",1)
    public_html=public_html.replace("Product picks below are not advertised as discounted.","Historical prices and discounts below are dated; check the current price and eligibility on Amazon.",1)
    public_html=public_html.replace('</style>',":root{--bg:#f4f7f6;--green:#087550;--deep:#064936;--gold:#ffce43;--ink:#152923;--red:#c81e3c}.status{background:#064936}.brand-hero{background:linear-gradient(112deg,#064936,#118259);border:0;color:#fff;padding:30px 28px;border-radius:16px}.brand-hero p{color:#e5f5ec}.hero-primary{background:#ffce43!important;color:#182719!important}.hero-actions a:not(.hero-primary){color:#fff!important}.grid{grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}.product{border:1px solid #e0e9e3;border-radius:14px;box-shadow:0 3px 12px #143c2410}.product:hover{border-color:#83bda4;box-shadow:0 8px 20px #143c2419;transform:translateY(-2px)}.photo{border-bottom:1px solid #edf0ee}.photo img{padding:15px}.cardbody{padding:13px;gap:7px}.cardbody .name{font-size:14px;font-weight:700;color:#182b23;min-height:2.8em}.history-promo{display:flex;align-items:center;gap:6px;flex-wrap:wrap}.history-promo strong{background:#c81e3c;color:#fff;font-size:12px;letter-spacing:.02em;border-radius:5px;padding:4px 7px;white-space:nowrap}.history-promo span{font-size:10px;line-height:1.2;color:#626a63}.price-history{margin:3px 0 4px;line-height:1.25}.history-label{display:block;font-size:10px;font-weight:600;color:#53645b}.price-line{display:flex;flex-wrap:wrap;align-items:baseline;column-gap:7px}.price-history strong{font-size:25px;letter-spacing:-.045em;color:#087550;font-weight:800}.price-before{font-size:11px;color:#626a63}.price-history small{display:block;font-size:10px;color:#58675e;line-height:1.35}.price-history small a{color:inherit}.cardbody .buy{margin-top:auto;background:#ffce43;border:1px solid #eab62c;border-radius:8px;font-size:13px;min-height:44px;display:flex;align-items:center;justify-content:center;padding:9px 6px}.cardbody .buy:hover{background:#f7b928}.cardbody .detailslink{min-height:22px;text-decoration:none}.cardbody .paid{font-size:9px}.filterpanel{border-radius:12px}.catalog-availability{border-radius:10px;background:#edf5f0}.strip-track{grid-auto-columns:calc((100% - 64px)/5);gap:16px}@media(max-width:1050px){.grid{grid-template-columns:repeat(4,minmax(0,1fr))}.strip-track{grid-auto-columns:calc((100% - 48px)/4)}}@media(max-width:760px){.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.strip-track{grid-auto-columns:calc((100% - 10px)/2.1);gap:10px}.cardbody{padding:10px}.cardbody .name{font-size:13px}.price-history strong{font-size:22px}.brand-hero{padding:22px 18px}}</style>",1)
    price_start=public_html.index('const price=d=>')
    price_end=public_html.index('};setInterval(',price_start)
    price_fn=public_html[price_start:price_end].replace('return priceFallback();','return historicalPrice(d);',1)
    public_html=public_html[:price_start]+price_fn+public_html[price_end:]
    # Conversion-oriented storefront styling; keep dates next to historic figures.
    public_html=public_html.replace("See current price on Amazon","Check price on Amazon →")
    public_html=public_html.replace("Historical prices and discounts below are dated; check the current price and eligibility on Amazon.","Recent price history is shown below. Confirm the current offer on Amazon.")
    public_html=public_html.replace("No recently confirmed deals in our catalog.","Explore recent price history.")
    public_html=public_html.replace("Historical price and discount reports · verify on Amazon","Previous deals · check current prices on Amazon")
    public_html=public_html.replace("Featured picks & deal history","Featured picks")
    public_html=public_html.replace("Product picks · current offers first","Shop product picks")
    # Compact catalog introduction with a single visible disclosure.
    intro_start=public_html.index('function intro(title,text){')
    intro_end=public_html.index('\n',intro_start)
    assert public_html[intro_start:intro_end].rstrip().endswith('}')
    public_html=public_html[:intro_start]+"function intro(title,text){return `<header class=\"intro catalog-intro\"><h1>${E(title)}</h1><span>${products.length.toLocaleString('en-US')} products</span></header>`}"+public_html[intro_end:]
    notice_start=public_html.index('const notice=')
    notice_end=public_html.index('\n',notice_start)
    public_html=public_html[:notice_start]+"const notice='<p class=\"reviewnote compact-disclosure\">Past offers and reported prices are not current guarantees. Check Amazon for price and coupon eligibility.</p>';"+public_html[notice_end:]
    avail_start=public_html.index('+notice+(!deals.length')
    avail_end=public_html.index('+filterControls(filters,path,p)',avail_start)
    public_html=public_html[:avail_start]+'+notice'+public_html[avail_end:]
    public_html=public_html.replace("<p>Combine filters to narrow the catalog.</p>","",1)
    public_html=public_html.replace("<span>Budget filters exclude unknown prices.</span>","",1)
    public_html=public_html.replace("Only products with a recent reported price","Only recently confirmed prices",1)
    public_html=public_html.replace("All Amazon picks","Explore Amazon picks",1)
    public_html=public_html.replace("</style>",".intro.catalog-intro{display:flex;align-items:center;justify-content:space-between;gap:12px;background:transparent;border:0;box-shadow:none;padding:0;margin:16px 0 4px}.catalog-intro h1{margin:0;font-size:24px}.catalog-intro>span{color:var(--muted);font-size:12px;white-space:nowrap}.reviewnote.compact-disclosure{background:transparent;border:0;padding:0;margin:0 0 12px;color:var(--muted);font-size:11px;line-height:1.45}.filterpanel{margin:10px 0 12px;padding:12px 16px}.filtertop{margin-bottom:8px}.filtertop h2{font-size:15px}.filterbottom{margin-top:8px}.filterfields select{min-height:38px}.resultshead{margin-top:8px}@media(max-width:540px){.catalog-intro h1{font-size:19px}.filterpanel{padding:10px}.filterfields select{min-height:44px}}</style>",1)
    # Amazon-inspired side arrows on the actual carousel viewport; richer brand palette.
    assert "<div class=\"strip-controls\"><button id=\"strip-prev\" type=\"button\" aria-label=\"Previous products\">‹</button><button id=\"strip-next\" type=\"button\" aria-label=\"Next products\">›</button></div></div><div class=\"strip-track\" id=\"strip-track\" tabindex=\"0\" aria-label=\"Featured product carousel\"></div></section>" in public_html
    public_html=public_html.replace("<div class=\"strip-controls\"><button id=\"strip-prev\" type=\"button\" aria-label=\"Previous products\">‹</button><button id=\"strip-next\" type=\"button\" aria-label=\"Next products\">›</button></div></div><div class=\"strip-track\" id=\"strip-track\" tabindex=\"0\" aria-label=\"Featured product carousel\"></div></section>","</div><div class=\"strip-viewport\"><div class=\"strip-track\" id=\"strip-track\" tabindex=\"0\" aria-label=\"Featured product carousel\"></div><div class=\"strip-controls\"><button id=\"strip-prev\" type=\"button\" aria-label=\"Previous products\" aria-controls=\"strip-track\"><svg viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m15 5-7 7 7 7\"/></svg></button><button id=\"strip-next\" type=\"button\" aria-label=\"Next products\" aria-controls=\"strip-track\"><svg viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m9 5 7 7-7 7\"/></svg></button></div></div></section>",1)
    (dest/'storefront-carousel-v2.css').write_text(":root{--bg:#e7efe9;--line:#d5e4da;--mint:#dceee3;--green:#087550;--deep:#064936}body{background:linear-gradient(180deg,#d7e9dc 0,#e7efe9 420px,#edf3ee 100%)}.nav{background:#064936;color:#fff;border-bottom:1px solid #0b6249}.nav .logo{color:#fff}.nav .logo span{color:#a8edc4}.nav .wrap>a:not(.logo){color:#fff}.nav .search{background:#fff}.nav .search input,.nav .search button{color:#064936}.brand-hero{background:linear-gradient(110deg,#064936,#087550 65%,#14945d);box-shadow:0 6px 18px #06493622}.featured-strip{background:#dcece0;border:1px solid #c5dfce;border-radius:16px;padding:18px 16px 12px}.strip-head h2{color:#064936}.strip-viewport{position:relative;min-width:0}.strip-track{scrollbar-width:none;padding:2px 0 8px;scroll-padding-inline:0}.strip-track::-webkit-scrollbar{display:none}.strip-controls{position:absolute;inset:0;pointer-events:none;display:block;z-index:5}.strip-controls button{position:absolute;top:50%;transform:translateY(-50%);width:46px;height:92px;display:grid;place-items:center;background:#fff;color:#16251e;border:1px solid #becbc2;box-shadow:0 2px 9px #14291e33;pointer-events:auto;cursor:pointer;transition:background .15s,box-shadow .15s,border-color .15s}.strip-controls #strip-prev{left:0;border-radius:0 9px 9px 0}.strip-controls #strip-next{right:0;border-radius:9px 0 0 9px}.strip-controls button:hover:not(:disabled){background:#f6faf7;border-color:#829e8d;box-shadow:0 3px 12px #14291e45}.strip-controls button:focus-visible{outline:3px solid #087550;outline-offset:2px}.strip-controls button:disabled{visibility:hidden;pointer-events:none}.filterpanel{background:#f6fbf7;border-color:#c9dfcf}.filterfields select{background:#fff;border-color:#bfd5c5}.product{border-color:#cddfd2}.cardbody .buy{background:linear-gradient(180deg,#ffda61,#ffce43)}.cardbody .buy:hover{background:#f9c12e}.chip{background:#dceee3;border-color:#bcd8c7}.chip.active{background:#087550;color:white}.guidegrid .panel{background:#f5faf6;border-color:#c7e0cf}@media(max-width:760px){.featured-strip{padding:12px 9px 6px;border-radius:12px}.strip-controls button{width:35px;height:66px}.strip-controls button svg{width:19px;height:19px}}\n/* Lightweight storefront motion */\n.strip-track{scroll-behavior:smooth}\n.strip-controls button{transition:background .2s ease,box-shadow .2s ease,border-color .2s ease,transform .2s cubic-bezier(.2,.8,.2,1)}\n.strip-controls button svg{transition:transform .2s cubic-bezier(.2,.8,.2,1)}\n.strip-controls button:not(:disabled):active{transform:translateY(-50%) scale(.94)}\n.product{transition:transform .22s cubic-bezier(.2,.8,.2,1),box-shadow .22s ease,border-color .22s ease}\n.product .photo img{transition:transform .28s cubic-bezier(.2,.8,.2,1)}\n.cardbody .buy,.hero-primary,.chip,.save{transition:background .18s ease,box-shadow .18s ease,transform .18s ease,color .18s ease}\n.cardbody .buy:active,.hero-primary:active,.save:active{transform:scale(.97)}\n@media(hover:hover) and (pointer:fine){\n.strip-controls #strip-next:hover:not(:disabled) svg{transform:translateX(3px)}\n.strip-controls #strip-prev:hover:not(:disabled) svg{transform:translateX(-3px)}\n.product:hover{transform:translateY(-3px);box-shadow:0 9px 22px #143c2420}\n.product:hover .photo img{transform:scale(1.045)}\n.cardbody .buy:hover,.hero-primary:hover{transform:translateY(-1px);box-shadow:0 4px 10px #986c1726}\n.save:hover{transform:scale(1.08)}\n}\n@keyframes np-arrive{from{opacity:.25;transform:translateY(9px)}to{opacity:1;transform:translateY(0)}}\n.brand-hero{animation:np-arrive .34s ease-out both}\n.featured-strip{animation:np-arrive .38s ease-out both}\n@media(prefers-reduced-motion:reduce){.strip-track{scroll-behavior:auto}.brand-hero,.featured-strip{animation:none}.product,.product .photo img,.strip-controls button,.strip-controls button svg,.cardbody .buy,.hero-primary,.chip,.save{transition:none}.product:hover,.product:hover .photo img,.cardbody .buy:hover,.hero-primary:hover,.save:hover,.cardbody .buy:active,.hero-primary:active,.save:active,.strip-controls #strip-next:hover svg,.strip-controls #strip-prev:hover svg{transform:none}.strip-controls button:not(:disabled):active{transform:translateY(-50%)}}",encoding='utf-8')
    public_html=public_html.replace('</head>','<link rel="stylesheet" href="/storefront-carousel-v2.css"></head>',1)
    # Smooth carousel movement aligned to whole product cards.
    assert "function moveStrip(dir){const t=document.getElementById('strip-track');t.scrollBy({left:dir*Math.max(1,t.clientWidth*.85),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}" in public_html
    public_html=public_html.replace("function moveStrip(dir){const t=document.getElementById('strip-track');t.scrollBy({left:dir*Math.max(1,t.clientWidth*.85),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}","function moveStrip(dir){const t=document.getElementById('strip-track'),first=t.querySelector('.product');if(!first)return;const gap=parseFloat(getComputedStyle(t).columnGap)||0;const step=first.getBoundingClientRect().width+gap;const count=Math.max(1,Math.floor((t.clientWidth+gap)/step));const target=Math.max(0,Math.min(t.scrollWidth-t.clientWidth,(Math.round(t.scrollLeft/step)+dir*count)*step));t.scrollTo({left:target,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}",1)
    # Explicit easing avoids browser-dependent instant scroll or scroll-snap jumps.
    assert "function moveStrip(dir){const t=document.getElementById('strip-track'),first=t.querySelector('.product');if(!first)return;const gap=parseFloat(getComputedStyle(t).columnGap)||0;const step=first.getBoundingClientRect().width+gap;const count=Math.max(1,Math.floor((t.clientWidth+gap)/step));const target=Math.max(0,Math.min(t.scrollWidth-t.clientWidth,(Math.round(t.scrollLeft/step)+dir*count)*step));t.scrollTo({left:target,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}" in public_html
    public_html=public_html.replace("function moveStrip(dir){const t=document.getElementById('strip-track'),first=t.querySelector('.product');if(!first)return;const gap=parseFloat(getComputedStyle(t).columnGap)||0;const step=first.getBoundingClientRect().width+gap;const count=Math.max(1,Math.floor((t.clientWidth+gap)/step));const target=Math.max(0,Math.min(t.scrollWidth-t.clientWidth,(Math.round(t.scrollLeft/step)+dir*count)*step));t.scrollTo({left:target,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}","function moveStrip(dir){window.npAnimateStrip(dir);}",1)
    (dest/'storefront-motion-v3.js').write_text("/* Explicit frame-by-frame carousel motion. */\n(function(){\n'use strict';\nlet frame=0, animation=null;\nfunction cancel(){\n  if(frame) cancelAnimationFrame(frame);\n  frame=0;\n  if(animation){\n    const a=animation;\n    animation=null;\n    a.track.style.scrollBehavior=a.behavior;\n    a.track.style.scrollSnapType=a.snap;\n  }\n}\nwindow.npAnimateStrip=function(dir){\n  const t=document.getElementById('strip-track');\n  const first=t&&t.querySelector('.product');\n  if(!first)return;\n  const prior=animation&&animation.track===t?animation.target:t.scrollLeft;\n  cancel();\n  const gap=parseFloat(getComputedStyle(t).columnGap)||0;\n  const step=first.getBoundingClientRect().width+gap;\n  if(!(step>0))return;\n  const count=Math.max(1,Math.floor((t.clientWidth+gap)/step));\n  const max=Math.max(0,t.scrollWidth-t.clientWidth);\n  const target=Math.max(0,Math.min(max,(Math.round(prior/step)+dir*count)*step));\n  const start=t.scrollLeft, delta=target-start;\n  if(Math.abs(delta)<1)return;\n  const behavior=t.style.scrollBehavior,snap=t.style.scrollSnapType;\n  t.style.scrollBehavior='auto';\n  t.style.scrollSnapType='none';\n  if(matchMedia('(prefers-reduced-motion: reduce)').matches){\n    t.scrollLeft=target;\n    t.style.scrollBehavior=behavior;t.style.scrollSnapType=snap;\n    return;\n  }\n  const duration=650;\n  animation={track:t,target,behavior,snap};\n  const activeAnimation=animation;\n  let began=null;\n  function tick(now){\n    if(animation!==activeAnimation)return;\n    if(began===null)began=now;\n    const p=Math.min(1,(now-began)/duration);\n    const eased=p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2;\n    t.scrollLeft=start+delta*eased;\n    if(p<1){frame=requestAnimationFrame(tick);return;}\n    t.scrollLeft=target;\n    cancel();\n  }\n  frame=requestAnimationFrame(tick);\n};\ndocument.addEventListener('pointerdown',e=>{if(e.target.closest('#strip-track'))cancel();},{passive:true});\ndocument.addEventListener('wheel',e=>{if(e.target.closest('#strip-track'))cancel();},{passive:true});\nwindow.addEventListener('resize',cancel);\n})();",encoding='utf-8')
    public_html=public_html.replace('</head>','<script src="/storefront-motion-v3.js" defer></script></head>',1)
    import subprocess
    subprocess.run(['node','-e',"const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');let callback=null,id=0;const track={scrollLeft:0,scrollWidth:1500,clientWidth:500,style:{scrollBehavior:'',scrollSnapType:''},querySelector:()=>({getBoundingClientRect:()=>({width:90})})};const window={addEventListener(){}},document={getElementById:()=>track,addEventListener(){}};const ctx={window,document,getComputedStyle:()=>({columnGap:'10'}),matchMedia:()=>({matches:false}),requestAnimationFrame:f=>{callback=f;return ++id},cancelAnimationFrame:()=>{callback=null}};vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),ctx);function tick(t){const f=callback;assert(f);callback=null;f(t)}window.npAnimateStrip(1);tick(0);assert.equal(track.scrollLeft,0);tick(325);assert.equal(track.scrollLeft,250);tick(650);assert.equal(track.scrollLeft,500);assert.equal(track.style.scrollSnapType,'');window.npAnimateStrip(-1);tick(700);tick(1025);assert.equal(track.scrollLeft,250);tick(1350);assert.equal(track.scrollLeft,0);console.log('Carousel animation: both directions, intermediate frame, exact endpoints and snap restoration passed');",str(dest/'storefront-motion-v3.js')],check=True)
    # Product photos and cards navigate internally; only purchase buttons go to Amazon.
    photo_start=public_html.index('const photo=(d,badge=false,detail=false)=>')
    photo_end=public_html.index('\n',photo_start)
    public_html=public_html[:photo_start]+"const photo=(d,badge=false,detail=false)=>{const href='#/deal/'+E(d.asin);const content=(badge&&active(d)?`<span class=\"discount\">-${d.promo.percent}%*</span>`:'')+(d.linkOnly?'<span class=\"missing\">Product photo unavailable</span>':`<img src=\"${E(d.img)}\" alt=\"${E(d.t)}\" decoding=\"async\" loading=\"${detail?'eager':'lazy'}\" referrerpolicy=\"no-referrer\"><span class=\"missing\" hidden>Photo unavailable</span>`);return detail?`<div class=\"photo detailphoto\">${content}</div>`:`<a class=\"photo\" href=\"${href}\" aria-label=\"View ${E(d.t)}\">${content}</a>`;};"+public_html[photo_end:]
    assert "<article class=\"product\"><div class=\"imagewrap\">" in public_html
    public_html=public_html.replace("<article class=\"product\"><div class=\"imagewrap\">","<article class=\"product\" data-product-route=\"/deal/${E(d.asin)}\"><div class=\"imagewrap\">",1)
    assert "<a class=\"detailslink\" href=\"#/deal/${E(d.asin)}\">Product details ›</a>" in public_html
    public_html=public_html.replace("<a class=\"detailslink\" href=\"#/deal/${E(d.asin)}\">Product details ›</a>","",1)
    assert "Check price on Amazon →" in public_html
    public_html=public_html.replace("Check price on Amazon →","Go to Amazon →",1)
    assert "Amazon price data · <a href=\"${E(p.source)}\" target=\"_blank\" rel=\"noopener nofollow\">Source</a>" in public_html
    public_html=public_html.replace("Amazon price data · <a href=\"${E(p.source)}\" target=\"_blank\" rel=\"noopener nofollow\">Source</a>","Amazon price data",1)
    assert "<a href=\"${E(p.source)}\" target=\"_blank\" rel=\"noopener\">reported offer</a>" in public_html
    public_html=public_html.replace("<a href=\"${E(p.source)}\" target=\"_blank\" rel=\"noopener\">reported offer</a>","${p.status==='amazon_creators_api'?'Amazon':`<a href=\"${E(p.source)}\" target=\"_blank\" rel=\"noopener\">reported offer</a>`}",1)
    public_html=public_html.replace('</body>',"<script>document.addEventListener('click',e=>{if(e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.target.closest('a,button,input,select,textarea,label,[role=button]')||String(window.getSelection()||''))return;const c=e.target.closest('article.product[data-product-route]');if(c)location.hash=c.dataset.productRoute;});</script></body>",1)
    with (dest/'storefront-carousel-v2.css').open('a',encoding='utf-8') as styles:
        styles.write('\n.product[data-product-route]{cursor:pointer}.cardbody .name:hover{color:var(--green)}.detailgrid .photo{cursor:default}.product .photo:focus-visible{outline:3px solid var(--green);outline-offset:-3px}')
    assert 'Product details ›' not in public_html and 'data-product-route' in public_html
    # Full-catalog filters: historical values are included only outside strict live modes.
    def patch_filter(old,new):
        nonlocal public_html
        assert old in public_html, 'Missing filter patch anchor: '+old[:100]
        public_html=public_html.replace(old,new,1)
    patch_filter('"sports":"Sports & Outdoors"}', '"sports":"Sports & Outdoors","baby":"Baby & Kids","office":"Office & Crafts","grocery":"Grocery & Food"}')
    patch_filter("const discountOf=(d,now=Date.now())=>active(d,now)?Number(d.promo.percent)||0:0;", """const discountOf=(d,now=Date.now())=>active(d,now)?Number(d.promo.percent)||0:0;
const browsePrice=(d,now=Date.now())=>{const live=filterPrice(d,now),p=d.historicalPrice;return live!==null?live:p&&Number.isInteger(p.amountCents)&&p.amountCents>0?p.amountCents:null};
const browseDiscount=(d,now=Date.now())=>discountOf(d,now)||d.historicalDiscount||Number(d.historicalPromo?.percent)||0;
const browseSavings=(d,now=Date.now())=>{const live=filterPrice(d,now),amount=browsePrice(d,now),ref=(live!==null?d.reportedPrice:d.historicalPrice)?.referenceCents;return amount!==null&&Number.isInteger(ref)&&ref>amount?ref-amount:null};""")
    patch_filter("const amount=filterPrice(d,now),on=active(d,now),code=on&&!!d.promo.code;", "const on=active(d,now),code=on&&!!d.promo.code,strict=f.priced||f.offer==='deals'||f.offer==='coupons',amount=strict?filterPrice(d,now):browsePrice(d,now),discount=strict?discountOf(d,now):browseDiscount(d,now);")
    patch_filter("(!min||discountOf(d,now)>=min)", "(!min||discount>=min)")
    patch_filter("(!f.priced||amount!==null)", "(!f.priced||filterPrice(d,now)!==null)")
    patch_filter("(f.offer!=='history'||!!d.historicalPromo);", "(f.offer!=='history'||!!d.historicalPromo)&&(f.offer!=='reported'||on||!!d.historicalPromo||!!d.historicalDiscount)&&(f.offer!=='priced'||amount!==null);")
    patch_filter("const pa=filterPrice(a,now),pb=filterPrice(b,now),sa=savingsOf(a,now),sb=savingsOf(b,now);", "const strict=f.priced||f.offer==='deals'||f.offer==='coupons',priceFor=strict?filterPrice:browsePrice,savingFor=strict?savingsOf:browseSavings,pa=priceFor(a,now),pb=priceFor(b,now),sa=savingFor(a,now),sb=savingFor(b,now);")
    patch_filter("if(f.sort==='off')return discountOf(b,now)-discountOf(a,now);", "if(f.sort==='off')return (strict?discountOf(b,now)-discountOf(a,now):browseDiscount(b,now)-browseDiscount(a,now));")
    patch_filter("return ds.sort(cmp);","return f.countOnly?ds:ds.sort(cmp);")
    patch_filter("path==='/coupons'?'coupons':path==='/'&&p.get('sort')==='off'?'deals':'all'", "path==='/coupons'?'coupons':'all'")
    patch_filter("const reset=path==='/saved'?'#/saved':'#/all';", """const reset=path==='/saved'?'#/saved':'#/all';
 const pool=path==='/saved'?products.filter(d=>saved.has(d.asin)):products;
 const count=(changes)=>filterCatalog(pool,{...f,...changes,countOnly:true}).length;
 const named=(rows,field)=>rows.map(([v,t])=>[v,t+' ('+(catalogReady?count({[field]:v}):'…')+')']);
 const catRows=named([['','All categories'],...Object.entries(cats).filter(([k])=>k!=='other'),['other',cats.other]],'cat');""")
    patch_filter("opts([['','All categories'],...Object.entries(cats)],f.cat)", "opts(catRows,f.cat)")
    patch_filter("opts([['all','All products'],['deals','Active deals'],['coupons','With active coupon code'],['history','Previously reported deals']],f.offer)", "opts(named([['all','All products'],['priced','With prices'],['reported','Reported deals (incl. past)'],['deals','Active deals only'],['coupons','Active coupon codes'],['history','Previously reported deals']],'offer'),f.offer)")
    patch_filter("opts([['0','Any price'],['10','Up to $10'],['25','Up to $25'],['50','Up to $50'],['100','Up to $100'],['200','Up to $200']],f.budget||0)", "opts(named([['0','Any price'],['10','Up to $10'],['25','Up to $25'],['50','Up to $50'],['100','Up to $100'],['200','Up to $200']],'budget'),f.budget||0)")
    patch_filter("opts([['0','Any discount'],['10','10% or more'],['20','20% or more'],['30','30% or more'],['50','50% or more'],['60','60% or more'],['70','70% or more'],['80','80% or more']],f.min||0)", "opts(named([['0','Any discount'],['10','10% or more'],['20','20% or more'],['30','30% or more'],['50','50% or more'],['60','60% or more'],['70','70% or more'],['80','80% or more']],'min'),f.min||0)")
    patch_filter("Only recently confirmed prices</label>", "Only recently confirmed prices</label><span>Price and discount filters include last reported figures unless active/current only is selected. Unknown prices are excluded from budgets.</span>")
    patch_filter("let catalogObserver=null,catalogRoute=null,catalogLimit=48,", "let catalogReady=false,catalogFailed=false,catalogObserver=null,catalogRoute=null,catalogLimit=48,")
    patch_filter("${Math.min(catalogLimit,ds.length)} of ${ds.length} products", "${catalogReady?Math.min(catalogLimit,ds.length)+' of '+ds.length+' products':catalogFailed?'Full catalog unavailable — retrying':'Loading full catalog…'}")
    patch_filter("grid(ds.slice(0,catalogLimit))", """(ds.length?grid(ds.slice(0,catalogLimit)):!catalogReady?'<p class="empty">'+(catalogFailed?'Full catalog unavailable. Reload to retry.':'Loading the complete product catalog…')+'</p>':'<p class="empty">No products match these combined filters. <a data-filter-nav href="'+(isSaved?'#/saved':'#/all')+'">Clear filters</a> or choose a category with results.</p>')""")
    patch_filter("captureCount=Number.isInteger(snap.capturedCount)?snap.capturedCount:0;lastSnapshot=snap.generatedAt;render();", "captureCount=Number.isInteger(snap.capturedCount)?snap.capturedCount:0;lastSnapshot=snap.generatedAt;catalogReady=true;catalogFailed=false;render();")
    patch_filter("}catch(e){updateSyncLabel(lastSnapshot?", "}catch(e){if(!catalogReady){catalogFailed=true;render();setTimeout(syncCatalog,15000);}updateSyncLabel(lastSnapshot?")
    patch_filter("const card=i.closest('article.product');if(card){card.remove();return;}i.hidden=true;", "i.hidden=true;")
    assert sum(snapshot['categoryCounts'].values())==len(all_items)
    assert all(d['cat'] in CATS for d in all_items)
    # Move the main storefront script into a cacheable asset to keep HTML lightweight.

    # Feature only ordinary offers with an actual observed price and discount.
    # Coupon-dependent prices and expired codes remain in the catalog, not the carousel.
    strip_start=public_html.index("function refreshStrip(path,p){")
    strip_end=public_html.index("\nfunction updateStripButtons",strip_start)
    public_html=public_html[:strip_start]+"""function featuredOffer(d,now=Date.now()){if(d.linkOnly||!d.img||d.promo?.code)return false;const p=filterPrice(d,now)!==null?d.reportedPrice:d.historicalPrice;const pct=active(d,now)?d.promo.percent:d.historicalPromo?.percent;return !!p&&!p.code&&Number.isInteger(p.amountCents)&&p.amountCents>0&&Number.isInteger(pct)&&pct>0&&pct<100;}
function featuredProducts(items,now=Date.now()){return items.filter(d=>featuredOffer(d,now)).sort((a,b)=>Number(active(b,now)&&filterPrice(b,now)!==null)-Number(active(a,now)&&filterPrice(a,now)!==null)||browseDiscount(b,now)-browseDiscount(a,now)||(Date.parse(b.reportedPrice?.checkedAt||b.historicalPrice?.checkedAt)||0)-(Date.parse(a.reportedPrice?.checkedAt||a.historicalPrice?.checkedAt)||0)).slice(0,15);}
function refreshStrip(path,p){const section=document.getElementById('featured-strip'),track=document.getElementById('strip-track');const ds=featuredProducts(products);section.hidden=path!=='/'||p.size>0||!ds.length;if(section.hidden)return;const key=JSON.stringify(ds.map(d=>[d.asin,d.img,active(d),browseDiscount(d),browsePrice(d),saved.has(d.asin)]));if(track.dataset.key!==key){track.dataset.key=key;track.innerHTML=ds.map(card).join('');const first=track.querySelector('img');if(first){first.loading='eager';first.fetchPriority='high';}}document.getElementById('strip-title').textContent='Featured price & discount picks';document.getElementById('strip-caption').textContent='No coupon required · dated prices and discounts · verify on Amazon';updateStripButtons();}"""+public_html[strip_end:]
    # Put coupon offers in a distinct destination; keep the usual product grid available.
    public_html=public_html.replace('Shop product picks','Shop product picks',1)
    public_html=public_html.replace('<div class="strip-head">','<div class="strip-head">',1)
    # Use exactly the same featured ranking for the initial render and the full snapshot.
    # A complete first carousel avoids a visible three-card-to-fifteen-card replacement.
    def featured_seed(d):
        p=d.get("reportedPrice") if d.get("reportedPrice") else d.get("historicalPrice")
        promo=d.get("promo") or {}
        pct=promo.get("percent") if active(d,now) else (d.get("historicalPromo") or {}).get("percent")
        return bool(d.get("img") and not d.get("linkOnly") and not promo.get("code") and p and not p.get("code") and isinstance(p.get("amountCents"),int) and p["amountCents"]>0 and isinstance(pct,int) and 0<pct<100)
    def featured_rank(d):
        live=active(d,now)
        p=d.get("reportedPrice") or d.get("historicalPrice") or {}
        pct=(d.get("promo") or {}).get("percent") if live else (d.get("historicalPromo") or {}).get("percent",0)
        return (bool(live and d.get("reportedPrice")),pct or 0,p.get("checkedAt") or "")
    featured_initial=sorted([d for d in all_items if featured_seed(d)],key=featured_rank,reverse=True)[:15]
    # Include the same first grid products as the full catalog, without changing catalog ordering.
    initial=list({d["asin"]:d for d in featured_initial+all_items[:12]}.values())
    public_html=public_html.replace("catalogLimit=48,filterScroll", "catalogLimit=12,filterScroll",1)
    public_html=public_html.replace("catalogLimit=48;}const [path", "catalogLimit=12;}const [path",1)
    public_html=public_html.replace("catalogLimit=Math.max(catalogLimit,48)", "catalogLimit=Math.max(catalogLimit,12)",1)
    public_html=public_html.replace("catalogLimit+48", "catalogLimit+12").replace("catalogLimit+=48","catalogLimit+=12")
    public_html=public_html.replace("lastRefresh=Date.now();updateSyncLabel", "lastActiveKey=current().map(d=>d.asin+':'+d.promo.percent+':'+d.promo.code).join('|');lastRefresh=Date.now();updateSyncLabel",1)
    # Keep image layout independent of download completion.
    public_html=public_html.replace('decoding="async" loading="${detail?', 'width="320" height="320" decoding="async" loading="${detail?',1)
    # Keep inline script for verifier compatibility; trim duplicated initial records instead.
    initial_start=public_html.index('const products=')+len('const products=')
    _,initial_end=json.JSONDecoder().raw_decode(public_html[initial_start:])
    public_html=public_html[:initial_start]+json.dumps(initial,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+public_html[initial_start+initial_end:]
    public_html=public_html.replace('</head>','<link rel="stylesheet" href="/conversion-ux.css"></head>',1)
    (dest/'index.html').write_text(public_html,encoding='utf-8')
    subprocess.run(['node','-e',"const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');const src=fs.readFileSync(process.argv[1],'utf8');const code=['photo','buy','card'].map(n=>src.split('\\n').find(l=>l.startsWith('const '+n+'='))).join('\\n');const d={asin:'B012345678',t:'Sample product',img:'https://example.com/a.jpg',url:'https://www.amazon.com/dp/B012345678?tag=newestpicks20-20'};const ctx={d,E:String,active:()=>false,heart:()=>'<button>Save</button>',promo:()=>'',price:()=>''};const out=vm.runInNewContext(code+'\\n;({card:card(d),detail:photo(d,true,true),fallback:photo({...d,linkOnly:true})})',ctx);assert(out.card.includes('href=\"#/deal/B012345678\"'));assert(out.card.includes('data-product-route=\"/deal/B012345678\"'));assert.equal((out.card.match(/href=\"https:\\/\\/www\\.amazon\\.com/g)||[]).length,1);assert(out.card.includes('Go to Amazon'));assert(!out.card.includes('Product details'));assert(!out.detail.includes('href='));assert(out.fallback.includes('href=\"#/deal/B012345678\"'));console.log('Product navigation: card, photo, detail image, fallback and exclusive Amazon CTA passed');",str(dest/'index.html')],check=True)
    (dest/'catalogo.json').write_text(json.dumps(snapshot,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    (dest/'capturas.json').write_text(json.dumps(capture_items,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    (dest/'6295170a78004cc096d21139b2480e6b.txt').write_text('6295170a78004cc096d21139b2480e6b',encoding='utf-8')
    (dest/'.nojekyll').touch()
    from build_seo import generate
    combined={d['asin']:d for d in seed}
    combined.update({d['asin']:d for d in snapshot['items']})
    generate(dest,list(combined.values()),datetime.now(timezone.utc),active)
    print(json.dumps({k:v for k,v in snapshot.items() if k!='items'},ensure_ascii=False))
if __name__=='__main__':main()
