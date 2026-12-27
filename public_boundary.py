"""Prevent internal Amazon research tools from entering any public build."""
from pathlib import Path
import re
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

ADMIN_FILES = frozenset({
    "capturar.html", "ofertas-admin.html", "capture.js", "favorito.txt",
})
ADMIN_ROUTES = ADMIN_FILES | {"capturar", "ofertas-admin"}
TEXT_SUFFIXES = {".html", ".js", ".json", ".xml", ".md", ".txt", ".css", ".webmanifest"}
ADMIN_REFERENCE = re.compile(
    r"(?<![\w-])(?:" + "|".join(re.escape(name) for name in sorted(ADMIN_FILES)) +
    r")(?![\w.-])|/(?:capturar|ofertas-admin)(?=[/?#\s\"'<>]|$)", re.IGNORECASE
)


def clear_stale_admin_files(root: Path) -> None:
    # The catalog builder can reuse an existing output directory. Remove
    # artifacts left there by older builds before writing any public files.
    for name in ADMIN_FILES:
        (root / name).unlink(missing_ok=True)


def verify_admin_exclusion(root: Path) -> None:
    """Fail closed if a file, route or textual reference to admin tools leaks."""
    for path in root.rglob("*"):
        if path.name.lower() in ADMIN_ROUTES:
            raise RuntimeError(f"Private administration artifact in public output: {path.relative_to(root)}")
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            content = unquote(path.read_text(encoding="utf-8"))
            if ADMIN_REFERENCE.search(content):
                raise RuntimeError(f"Private administration reference in public output: {path.relative_to(root)}")
    print("Public boundary: no administration files, routes or references (including sitemap)")


class _Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.references = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if attributes.get("id"):
            self.ids.add(attributes["id"])
        for attr in ("href", "src", "action"):
            if attributes.get(attr):
                self.references.append(attributes[attr])


def verify_internal_links(root: Path) -> None:
    """Verify static internal link, asset and anchor targets even on noindex pages."""
    origin = "https://www.newestpicks.com"
    hostnames = {"www.newestpicks.com", "newestpicks.com"}
    documents = {}
    for page in root.rglob("*.html"):
        doc = _Document()
        doc.feed(page.read_text(encoding="utf-8"))
        documents[page] = doc
    count = 0
    for page, doc in documents.items():
        relative = page.relative_to(root).as_posix()
        route = "/" + (relative[:-len("index.html")] if relative.endswith("index.html") else relative)
        for href in doc.references:
            # SPA hash routes have their own behavioral tests; bare # is a
            # current-page reference, not a static fragment target.
            if href == "#" or href.startswith("#/"):
                continue
            target = urlsplit(urljoin(origin + route, href))
            if target.scheme not in ("http", "https") or target.hostname not in hostnames:
                continue
            candidate = root / unquote(target.path).lstrip("/")
            if candidate.is_dir():
                candidate /= "index.html"
            if not candidate.is_file():
                raise RuntimeError(f"Broken internal reference {href!r} in {relative}")
            if target.fragment and candidate in documents and not target.fragment.startswith("/"):
                if unquote(target.fragment) not in documents[candidate].ids:
                    raise RuntimeError(f"Broken internal anchor {href!r} in {relative}")
            count += 1
    print(f"Static internal references: {count} valid targets across {len(documents)} HTML pages")
