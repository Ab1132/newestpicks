"""Dated price comparisons for static pages. Values are in integer cents."""
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo


def us_discount(row):
    p = row.get('historicalPrice') or {}
    amount, ref = p.get('amountCents'), p.get('referenceCents')
    if amount and ref and ref > amount:
        # Round the exact comparison to the nearest whole percent without ever implying free.
        return min(99, (200 * (ref - amount) + ref) // (2 * ref))
    pct = (row.get('historicalPromo') or {}).get('percent')
    return pct if type(pct) is int and 0 < pct < 100 else 0


def historical_block(row, br=False):
    """Keep the offer date and coupon condition next to the amount."""
    if br:
        if row.get('priceBasis') == 'amazon_api':
            return ''
        amount, ref, pct = row.get('price'), row.get('reference'), row.get('discount')
        date = row.get('date')
        label = 'Preço registrado'
        if row.get('referenceDate'):
            ref_date = row['referenceDate']
            date = f'{date} · comparação com {ref_date}'
        ref_label = 'Preço típico' if row.get('priceBasis') == 'typical' else 'Referência'
    else:
        p = row.get('historicalPrice') or {}
        promo = row.get('historicalPromo') or {}
        amount, ref, pct = p.get('amountCents'), p.get('referenceCents'), us_discount(row)
        stamp = p.get('checkedAt') or promo.get('observedAt')
        if not stamp:
            return ''
        date = datetime.fromisoformat(stamp.replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).strftime('%b %d, %Y')
        if p.get('observationDayUTC'):
            date = datetime.fromisoformat(p['observationDayUTC']).strftime('%b %d, %Y UTC')
        label = ('Past price with code' if p.get('code') else 'Past price') if amount else 'Past offer'
        ref_label = {'amazon_uvp':'List','median_90d':'90-day median','median90d':'90-day median'}.get(p.get('referenceType'),'Reference')
    if not date or not (amount or pct):
        return ''
    def money(cents):
        value = format(cents/100, ',.2f')
        return 'R$ ' + value.translate(str.maketrans(',.','.,')) if br else '$'+value
    parts = [f'<strong>{money(amount)}</strong>'] if amount else []
    if amount and ref and ref > amount:
        parts.append(f'<s aria-label="{ref_label} {money(ref)}">{money(ref)}</s>')
    separate = not br and amount and not ref and pct
    if pct and not separate:
        parts.append(f'<b>−{pct}%</b>')
    from br_price_sources import credit_html
    credit = credit_html(row) if br else ''
    parts.append(f'<small>{label} · {escape(date)}'+(' · '+credit if credit else '')+'</small>')
    if separate:
        promo_date = datetime.fromisoformat(promo['observedAt'].replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).strftime('%b %d, %Y')
        parts.append(f'<small>Past offer · −{pct}% · {promo_date}</small>')
    return '<div class="np-record">' + ''.join(parts) + '</div>'
