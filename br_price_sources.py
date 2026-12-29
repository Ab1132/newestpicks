"""Small, offline, individually attributed price research updates.

Never import a third-party catalog or infer price, discounts, dates or imagery.
"""
import json
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlsplit


def observed_day(value):
    try:
        return datetime.strptime(value, "%d/%m/%Y").date()
    except (TypeError, ValueError):
        return date.min


def fareja_source(source, ident):
    if not isinstance(source, str) or not isinstance(ident, str):
        return False
    try:
        url = urlsplit(source)
    except ValueError:
        return False
    kind = "mercadolivre" if re.fullmatch(r"MLB\d+", ident) else "amazon"
    return (url.scheme == "https" and url.netloc == "farejapreco.com.br"
            and not url.query and not url.fragment
            and url.path.startswith(f"/p/{kind}-{ident}/")
            and bool(url.path.split("/")[-1]))


def credit_html(row):
    source = row.get("priceSource")
    ident = row.get("catalogId", row.get("id"))
    if fareja_source(source, ident):
        return f'<a class="np-source" href="{escape(source, quote=True)}" target="_blank" rel="noopener nofollow">segundo o FarejaPreço</a>'
    return ""


def merge_selected(observations, products, path=None, today=None):
    path = path or Path(__file__).with_name("br-recent-observations.json")
    today = today or datetime.now(timezone(timedelta(hours=-3))).date()
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, dict) or len(records) > 10:
        raise ValueError("Use only individually reviewed observations, not bulk catalog imports")
    allowed = {d.get("catalogId", d["id"]) for d in products if d["store"] == "ml"}
    count = 0
    for ident, row in records.items():
        if ident not in allowed or not isinstance(row, dict):
            raise ValueError(f"Unknown Mercado Livre observation: {ident}")
        amount = row.get("price")
        day = observed_day(row.get("date"))
        if (type(amount) is not int or not 0 < amount <= 100000000
                or not date.min < day <= today or row.get("reference") is not None
                or not fareja_source(row.get("source"), ident)):
            raise ValueError(f"Invalid dated price evidence: {ident}")
        if day <= observed_day(observations.get(ident, {}).get("date")):
            continue
        observations[ident] = {k: row[k] for k in ("price", "reference", "date", "source")}
        count += 1
    return count
