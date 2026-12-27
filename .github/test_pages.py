"""Run with python3 .github/test_pages.py to exercise the Pages preview policy."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from pages import BASE, build


class PreviewTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        self.site = Path(temp.name) / "site"
        self.root.mkdir()
        Image.new("RGB", (1200, 630), "cyan").save(self.root / "og.png")

    def page(self, name, tags=""):
        path = self.root / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(f'<!doctype html><html><head>\n<meta charset="utf-8">\n{tags}</head>'
                        '<body><script>const text = "<meta name=foo>"</script></body></html>')

    def check(self, name, image):
        result = (self.site / name).read_text()
        self.assertEqual(result.count('property="og:image"'), 1)
        self.assertEqual(result.count('name="twitter:image"'), 1)
        self.assertEqual(result.count(f'content="{BASE}{image}"'), 2)
        self.assertIn('const text = "<meta name=foo>"', result)
        self.assertTrue((self.site / image).is_file())

    def test_missing_broken_and_generated(self):
        self.page("new.html")
        self.page("broken.html", '<meta property="og:image" content="missing.png">')
        (self.root / "broken.preview.png").write_bytes(b"not an image")
        self.page("auto/index.html", '<!-- jazz:og --><meta property="og:image" content="og.png">')
        Image.new("RGB", (10, 10), "red").save(self.root / "auto/og.png")
        build(self.root, self.site)
        for page in ("new.html", "broken.html", "auto/index.html"):
            self.check(page, "og.png")
        self.assertEqual((self.site / "auto/og.png").read_bytes(), (self.root / "og.png").read_bytes())

    def test_custom_preview_survives_republishing(self):
        self.page("demo/index.html", '<!-- jazz:og --><meta property="og:image" content="og.png">'
                  '<meta property="og:image" content="duplicate.png"><meta name="twitter:image" content="old">')
        self.page("tool.html")
        self.page("explicit.html", "<meta content='card.png' property='og:image'/>")
        for path in ["demo/preview.png", "tool.preview.png", "card.png"]:
            Image.new("RGB", (1200, 630), "purple").save(self.root / path)
        build(self.root, self.site)
        self.check("tool.html", "tool.preview.png")
        self.check("demo/index.html", "demo/preview.png")
        self.check("explicit.html", "card.png")

    def test_missing_fallback_blocks_deployment(self):
        (self.root / "og.png").unlink()
        with self.assertRaisesRegex(ValueError, "collection preview"):
            build(self.root, self.site)


if __name__ == "__main__":
    unittest.main()
