"""Choose varied first rows without hiding matching products from searches."""
import re,unicodedata
from collections import Counter
from market_tools import stock_alerts
from picks import BR

def family(row):
    name=BR.get(row['id'],row['t'])
    name=unicodedata.normalize('NFKD',name.lower()).encode('ascii','ignore').decode()
    for pattern,group in (
        ('ssd|kingston nv','ssd'),('air ?fryer|fritadeira|walita|visor glass','air fryer'),
        ('aspirador|wap high','aspirador'),('cafeteira|aeropress','cafe'),
        ('teclado|pebble keys|mx keys','teclado'),('mouse|mx master','mouse'),
        ('fone|qcy|headset|earbud','fone'),('galaxy|smartphone|iphone','celular'),
        ('bosch|parafusadeira|furadeira','ferramentas')):
        if re.search(pattern,name):return group
    return ' '.join(name.split()[:2])

def arrange(rows,exclude):
    blocked=stock_alerts('BR')
    pool=[r for r in rows if r['id'] not in exclude and r['id'] not in blocked and r.get('affiliate') and r.get('price') and r.get('date') and r.get('img')]
    chosen=[]
    counts=Counter()
    while len(chosen)<15 and pool:
        recent={family(r) for r in chosen[-4:]}
        def rank(r):
            return (family(r) in recent,not bool(r.get('choice')),counts[r['cat']],
                    len(chosen) in (0,2) and r['price']>10000,
                    sum(family(k)==family(r) for k in chosen))
        winner=min(pool,key=rank)
        chosen.append(winner)
        counts[winner['cat']]+=1
        pool=[r for r in pool if r['id']!=winner['id'] and r['img']!=winner['img'] and r['url']!=winner['url']]
    assert len(chosen)==15 and len(set(map(family,chosen[:5])))==5
    front={r['id'] for r in chosen}
    rows[:]=chosen+[r for r in rows if r['id'] not in front]
    print('BR first five:',[family(r) for r in chosen[:5]])
