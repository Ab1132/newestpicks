#!/usr/bin/env python3
"""Import Amazon catalog records only through the official Creators API.

Product images and product content are treated as short-lived API content:
their links expire after 23 hours and must be refreshed by this workflow.
"""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
TARGET = 2000
REFRESH_HOURS = 23
TOKEN_URL = "https://api.amazon.com/auth/o2/token"
API_ROOT = "https://creatorsapi.amazon/catalog/v1"
RESOURCES = [
    "images.primary.large",
    "images.primary.medium",
    "itemInfo.title",
    "itemInfo.classifications",
    "offersV2.listings.price",
    "offersV2.listings.availability",
    "offersV2.listings.condition",
    "offersV2.listings.isBuyBoxWinner",
    "offersV2.listings.dealDetails",
]

MARKETS = {
    "br": {
        "marketplace": "www.amazon.com.br",
        "tag": "newestpicks-20",
        "currency": "BRL",
        "language": "pt_BR",
        "file": "catalog_br_amazon_api.json",
        "queries": [
            ("Eletrônicos", "fone bluetooth"),
            ("Eletrônicos", "smartphone desbloqueado"),
            ("Eletrônicos", "carregador usb c"),
            ("Informática", "notebook"),
            ("Informática", "ssd nvme"),
            ("Informática", "monitor computador"),
            ("Informática", "mouse teclado sem fio"),
            ("Eletrônicos", "camera de segurança wifi"),
            ("Eletrônicos", "smartwatch"),
            ("Casa e cozinha", "air fryer"),
            ("Casa e cozinha", "cafeteira"),
            ("Casa e cozinha", "liquidificador"),
            ("Casa e cozinha", "jogo de panelas"),
            ("Casa e cozinha", "aspirador de pó"),
            ("Casa e cozinha", "organizador para casa"),
            ("Casa e cozinha", "iluminação led"),
            ("Ferramentas", "furadeira parafusadeira"),
            ("Jardim e piscina", "ferramentas jardinagem"),
            ("Beleza", "perfume feminino masculino"),
            ("Beleza", "skincare hidratante"),
            ("Beleza", "secador chapinha cabelo"),
            ("Beleza", "maquiagem"),
            ("Brinquedos", "brinquedos educativos"),
            ("Brinquedos", "lego blocos montar"),
            ("Games", "controle videogame"),
            ("Games", "jogos videogame"),
            ("Livros", "livros mais vendidos"),
            ("Pet Shop", "produtos para cachorro gato"),
            ("Esportes", "fitness academia"),
            ("Moda", "mochila mala viagem"),
            ("Papelaria", "material escritório"),
            ("Automotivo", "acessorios automotivos"),
            ("Bebês", "produtos para bebe"),
            ("Eletrônicos", "soundbar caixa de som"),
            ("Eletrônicos", "camera digital"),
            ("Casa e cozinha", "garrafa termica"),
            ("Casa e cozinha", "ventilador"),
            ("Moda", "roupas masculinas femininas"),
            ("Moda", "tenis sapatos"),
            ("Alimentos e bebidas", "cafe alimentos"),
        ],
    },
    "us": {
        "marketplace": "www.amazon.com",
        "tag": "newestpicks20-20",
        "currency": "USD",
        "language": "en_US",
        "file": "amazon-api-products.json",
        "queries": [
            ("electronics", "wireless earbuds"),
            ("electronics", "unlocked smartphones"),
            ("electronics", "usb c chargers"),
            ("electronics", "smart home devices"),
            ("electronics", "security cameras"),
            ("electronics", "smart watches"),
            ("electronics", "bluetooth speakers"),
            ("electronics", "digital cameras"),
            ("electronics", "televisions soundbars"),
            ("electronics", "portable power stations"),
            ("electronics", "computer monitors"),
            ("electronics", "gaming controllers"),
            ("electronics", "streaming devices"),
            ("electronics", "phone accessories"),
            ("electronics", "headphones noise cancelling"),
            ("electronics", "tablets"),
            ("electronics", "printers scanners"),
            ("electronics", "routers wifi mesh"),
            ("electronics", "computer accessories"),
            ("kitchen", "air fryers"),
            ("kitchen", "coffee makers"),
            ("kitchen", "blenders"),
            ("kitchen", "cookware sets"),
            ("home", "vacuum cleaners"),
            ("home", "home organization storage"),
            ("home", "bedding sheets pillows"),
            ("home", "led lighting lamps"),
            ("home", "cleaning supplies"),
            ("home", "furniture home decor"),
            ("tools", "power tools drill sets"),
            ("tools", "hand tools tool kits"),
            ("beauty", "skincare moisturizers"),
            ("beauty", "hair care styling tools"),
            ("beauty", "makeup cosmetics"),
            ("beauty", "electric toothbrush"),
            ("toys", "educational toys"),
            ("toys", "lego building sets"),
            ("toys", "board games puzzles"),
            ("pets", "dog cat supplies"),
            ("sports", "fitness workout equipment"),
            ("sports", "camping hiking gear"),
            ("office", "office supplies"),
            ("auto", "car accessories"),
            ("baby", "baby products"),
            ("fashion", "backpacks luggage"),
            ("fashion", "shoes sneakers"),
            ("fashion", "clothing apparel"),
            ("books", "bestselling books"),
            ("games", "video games accessories"),
            ("grocery", "coffee pantry snacks"),
        ],
    },
}


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_date(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def cents(value):
    try:
        n = Decimal(str(value)) * 100
        return int(n) if n.is_finite() and n == n.to_integral_value() and 0 < n <= 100000000 else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def read_json(path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Cannot read {path.name}: {exc}") from exc


def chunks(values, size):
    for i in range(0, len(values), size):
        yield values[i:i + size]


def http_json(url, payload, headers=None):
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    request = Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST",
    )
    for attempt in range(4):
        try:
            with urlopen(request, timeout=25) as response:
                return json.loads(response.read(8_000_000).decode("utf-8", "replace"))
        except HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 ** (attempt + 1))
                continue
            detail = exc.read(1200).decode("utf-8", "replace")
            raise RuntimeError(f"Amazon API HTTP {exc.code}: {detail[:500]}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt < 3:
                time.sleep(2 ** (attempt + 1))
                continue
            raise RuntimeError(f"Amazon API connection failed: {exc}") from exc
    raise RuntimeError("Amazon API request exhausted retries")


def get_token():
    client_id = os.getenv("AMAZON_CREATORS_CLIENT_ID", "").strip()
    client_secret = os.getenv("AMAZON_CREATORS_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise RuntimeError(
            "GitHub Actions secrets AMAZON_CREATORS_CLIENT_ID and "
            "AMAZON_CREATORS_CLIENT_SECRET are not configured."
        )
    data = http_json(TOKEN_URL, {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "scope": "creatorsapi::default",
    })
    token = data.get("access_token")
    if not token:
        raise RuntimeError("Amazon did not return an access token.")
    return token


def api_post(token, marketplace, operation, payload):
    result = http_json(
        f"{API_ROOT}/{operation}",
        payload,
        {
            "Authorization": "Bearer " + token,
            "x-marketplace": marketplace,
        },
    )
    if result.get("errors"):
        raise RuntimeError("Amazon API returned errors: " + json.dumps(result["errors"])[:700])
    time.sleep(1.1)
    return result


def existing_asins_us():
    seen = set()
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    marker = "const products="
    if marker in html:
        start = html.index(marker) + len(marker)
        try:
            seed, _ = json.JSONDecoder().raw_decode(html[start:])
            seen.update(x.get("asin") for x in seed if isinstance(x, dict) and x.get("asin"))
        except ValueError:
            pass
    for name in ("capturas.json", "imported-deals.json", "coupon-deals.json"):
        rows = read_json(ROOT / name, [])
        if isinstance(rows, list):
            seen.update(x.get("asin") for x in rows if isinstance(x, dict) and x.get("asin"))
    return {x for x in seen if re.fullmatch(r"[A-Z0-9]{10}", str(x))}


def existing_asins_br():
    import build_markets as br
    br.import_curated()
    return {
        x.get("catalogId", x.get("id"))
        for x in br.PRODUCTS
        if x.get("store") == "amazon"
        and re.fullmatch(r"[A-Z0-9]{10}", str(x.get("catalogId", x.get("id", ""))))
    }


def get_offer(item, currency, now):
    listings = (item.get("offersV2") or {}).get("listings") or []
    for listing in listings:
        if listing.get("isBuyBoxWinner") is not True:
            continue
        if str((listing.get("condition") or {}).get("value", "")).casefold() != "new":
            continue
        if (listing.get("availability") or {}).get("type") != "IN_STOCK":
            continue
        deal = listing.get("dealDetails") or {}
        if deal and deal.get("accessType") != "ALL":
            continue
        start = parse_date(deal.get("startTime"))
        end = parse_date(deal.get("endTime"))
        if (start and start > now) or (end and end <= now):
            continue
        price = listing.get("price") or {}
        money = price.get("money") or {}
        if money.get("currency") != currency:
            continue
        amount = cents(money.get("amount"))
        if not amount:
            continue
        basis = price.get("savingBasis") or {}
        basis_money = basis.get("money") or {}
        reference = cents(basis_money.get("amount")) if basis_money.get("currency") == currency else None
        if reference is not None and reference <= amount:
            reference = None
        savings = (price.get("savings") or {}).get("percentage")
        try:
            percent = int(savings) if savings is not None else 0
        except (TypeError, ValueError):
            percent = 0
        if not (0 < percent < 100 and reference):
            percent = int((reference - amount) * 100 / reference) if reference else 0
        return {
            "amount": amount,
            "reference": reference,
            "referenceType": "amazon_uvp" if str(basis.get("savingBasisType", "")).replace("_", "").upper() == "LISTPRICE" else "source_reference",
            "percent": percent if 0 < percent < 100 and reference else 0,
            "dealEnd": iso(end) if end else "",
        }
    return None


def make_record(item, market_key, category, now):
    cfg = MARKETS[market_key]
    asin = item.get("asin", "")
    if not re.fullmatch(r"[A-Z0-9]{10}", str(asin)):
        return None
    title = (((item.get("itemInfo") or {}).get("title") or {}).get("displayValue") or "").strip()
    if not title or len(title) > 250:
        return None
    images = item.get("images") or {}
    primary = images.get("primary") or {}
    image = (primary.get("large") or {}).get("url") or (primary.get("medium") or {}).get("url")
    u = urlsplit(image or "")
    if u.scheme != "https" or u.hostname not in (
        "m.media-amazon.com", "images-amazon.com",
        "images-na.ssl-images-amazon.com", "images-eu.ssl-images-amazon.com",
    ) or not u.path.startswith("/images/I/"):
        return None
    offer = get_offer(item, cfg["currency"], now)
    if not offer:
        return None
    marketplace = cfg["marketplace"]
    product_url = f"https://{marketplace}/dp/{asin}?tag={cfg['tag']}"
    expires = now + timedelta(hours=REFRESH_HOURS)
    deal_end = parse_date(offer.get("dealEnd"))
    if expires <= now:
        return None
    discount_expires = min(expires, deal_end) if deal_end else expires
    pct = offer["percent"]
    reference = offer["reference"]
    common = {
        "img": image,
        "imgExpiry": iso(expires),
        "contentExpiry": iso(expires),
        "sourceType": "creators_api",
    }
    if market_key == "us":
        record = {
            "asin": asin,
            "t": title,
            "cat": category,
            "enabled": True,
            "imageAuthorized": True,
            "researchSource": product_url,
            "imageSource": product_url,
            "observedAt": iso(now),
            **common,
            "reportedPrice": {
                "amountCents": offer["amount"],
                "referenceCents": reference,
                "referenceType": offer["referenceType"] if reference else "",
                "currency": "USD",
                "checkedAt": iso(now),
                "hideAfter": iso(expires),
                "source": product_url,
                "code": "",
                "sourceType": "amazon_creators_api",
            },
        }
        if pct and reference:
            record["promo"] = {
                "percent": pct,
                "code": "",
                "observedAt": iso(now),
                "reportedStart": iso(now),
                "reportedEnd": offer.get("dealEnd", ""),
                "hideAfter": iso(discount_expires),
                "terms": "Amazon-reported savings. Price and availability may change.",
            }
        return record
    local_date = now.astimezone(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y")
    return {
        "id": asin,
        "catalogId": asin,
        "t": title,
        "cat": category,
        "store": "amazon",
        "url": product_url,
        "affiliate": True,
        "kind": "product",
        "source": product_url,
        **common,
        "price": offer["amount"],
        "reference": reference,
        "discount": pct,
        "date": local_date,
        "priceSource": product_url,
        "priceBasis": "amazon_api",
        "priceDateKind": "observed",
        "priceCheckedAt": iso(now),
        "priceCurrency": "BRL",
        "discountExpiry": iso(discount_expires) if pct and reference else "",
    }


def items_from(result):
    return (
        (result.get("searchResult") or {}).get("items")
        or (result.get("itemsResult") or {}).get("items")
        or []
    )


def load_current(path):
    rows = read_json(path, [])
    return {x["asin"] if "asin" in x else x.get("id"): x for x in rows if isinstance(x, dict)}


def refresh_existing(token, market_key, current):
    cfg = MARKETS[market_key]
    refreshed = {}
    ids = list(current)
    for batch in chunks(ids, 10):
        response = api_post(token, cfg["marketplace"], "getItems", {
            "itemIds": batch,
            "itemIdType": "ASIN",
            "marketplace": cfg["marketplace"],
            "partnerTag": cfg["tag"],
            "resources": RESOURCES,
        })
        for item in items_from(response):
            asin = item.get("asin")
            prior = current.get(asin, {})
            record = make_record(item, market_key, prior.get("cat", "other" if market_key == "us" else "Outros"), datetime.now(timezone.utc))
            if record:
                refreshed[asin] = record
    print(f"{market_key.upper()} refreshed existing API products: {len(refreshed)}/{len(ids)}", flush=True)
    return refreshed


def search_new(token, market_key, current, blocked):
    cfg = MARKETS[market_key]
    now = datetime.now(timezone.utc)
    for category, keyword in cfg["queries"]:
        if len(current) >= TARGET:
            break
        for page in range(1, 11):
            if len(current) >= TARGET:
                break
            response = api_post(token, cfg["marketplace"], "searchItems", {
                "keywords": keyword,
                "searchIndex": "All",
                "itemCount": 10,
                "itemPage": page,
                "marketplace": cfg["marketplace"],
                "partnerTag": cfg["tag"],
                "languagesOfPreference": [cfg["language"]],
                "resources": RESOURCES,
            })
            items = items_from(response)
            for item in items:
                asin = item.get("asin")
                if asin in blocked:
                    continue
                record = make_record(item, market_key, category, now)
                if record:
                    current[asin] = record
                    if len(current) >= TARGET:
                        break
            if len(items) < 10:
                break
    return current


def import_market(token, market_key, mode):
    cfg = MARKETS[market_key]
    output = ROOT / cfg["file"]
    current_api = load_current(output)
    blocked = existing_asins_us() if market_key == "us" else existing_asins_br()
    blocked -= set(current_api)
    if mode == "refresh" and current_api:
        current = refresh_existing(token, market_key, current_api)
    else:
        current = {}
    if len(current) < TARGET:
        current = search_new(token, market_key, current, blocked)
    if len(current) < TARGET:
        raise RuntimeError(
            f"{market_key.upper()} only has {len(current)} verified new products with "
            f"an in-stock new Buy Box offer and an official image; {TARGET} required. "
            "No partial catalog will be published."
        )
    current = dict(list(current.items())[:TARGET])
    rows = sorted(current.values(), key=lambda x: (x.get("t", "").casefold(), x.get("asin", x.get("id", ""))))
    output.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    prices = sum(bool(x.get("reportedPrice") or x.get("price")) for x in rows)
    discounts = sum(bool((x.get("promo") or {}).get("percent") or x.get("discount")) for x in rows)
    print(f"{market_key.upper()} catalog ready: {len(rows)} products; {prices} with current price; {discounts} with Amazon-reported savings", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("initial", "refresh"), default="refresh")
    args = parser.parse_args()
    token = get_token()
    for market in ("br", "us"):
        print(f"Starting {market.upper()} catalog {args.mode}", flush=True)
        import_market(token, market, args.mode)
    print("Both Amazon catalogs are ready for build and validation.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Amazon catalog import stopped:", str(exc), file=sys.stderr, flush=True)
        raise
