import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from public_boundary import ADMIN_FILES, clear_stale_admin_files, verify_admin_exclusion, verify_internal_links


class PublicBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, content=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_stale_files_removed_without_removing_catalog(self):
        for name in ADMIN_FILES:
            self.write(name)
        self.write("catalogo.json", "{}")
        clear_stale_admin_files(self.root)
        verify_admin_exclusion(self.root)
        self.assertTrue((self.root / "catalogo.json").is_file())

    def test_nested_admin_file_rejected(self):
        self.write("br/capturar.html")
        with self.assertRaises(RuntimeError):
            verify_admin_exclusion(self.root)

    def test_sitemap_and_discovery_references_rejected(self):
        for name, content in (
            ("sitemap.xml", "<loc>https://www.newestpicks.com/ofertas-admin.html</loc>"),
            ("llms.json", '{"url":"/capturar"}'),
            ("index.html", '<a href="/capture%2Ejs">a</a>'),
        ):
            self.write(name, content)
            with self.assertRaises(RuntimeError):
                verify_admin_exclusion(self.root)
            (self.root / name).unlink()

    def test_valid_internal_links(self):
        self.write("index.html", '<a href="/guide/#intro">Guide</a><img src="/favicon.png">')
        self.write("guide/index.html", '<h1 id="intro">Guide</h1>')
        self.write("favicon.png")
        verify_internal_links(self.root)

    def test_missing_target_and_anchor_rejected(self):
        self.write("index.html", '<a href="/guide/#intro">Guide</a>')
        with self.assertRaises(RuntimeError):
            verify_internal_links(self.root)
        self.write("guide/index.html", "<h1>Guide</h1>")
        with self.assertRaises(RuntimeError):
            verify_internal_links(self.root)


if __name__ == "__main__":
    unittest.main()
