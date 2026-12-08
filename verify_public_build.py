"""Verify that the generated deployment contains its public SEO files."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

root = Path(sys.argv[1])
for name in ("index.html", "sitemap.xml", "robots.txt", "BingSiteAuth.xml", "catalogo.json", "favicon.png", "blog/index.html", "comparisons/index.html", "reviews/index.html"):
    assert (root / name).is_file(), f"Missing deployment file: {name}"
home = (root / "index.html").read_text(encoding="utf-8")
assert '<meta name="robots" content="index,follow">' in home
assert 'msvalidate.01' in home
assert 'GTM-PLTTF4WB' in home
urls = ET.parse(root / "sitemap.xml").findall("{*}url/{*}loc")
assert urls, "Empty sitemap"
for loc in urls:
    u = urlsplit(loc.text)
    assert u.scheme == "https" and u.netloc == "newestpicks.com", loc.text
    page = root / u.path.strip("/") / "index.html"
    assert page.is_file(), f"Missing sitemap page: {loc.text}"
    assert '<meta name="robots" content="index,follow">' in page.read_text(encoding="utf-8"), loc.text
print(f"Validated {len(urls)} indexable URLs and public verification files")
