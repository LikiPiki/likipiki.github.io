"""Regression tests for the publication gate, using a small offline site."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class SiteCheckTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, *expected_errors):
        result = subprocess.run(
            [sys.executable, Path(__file__).with_name("check-site.py"), self.root,
             "--base-url", "https://example.org/blog/"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1 if expected_errors else 0, result.stderr)
        for error in expected_errors:
            self.assertIn(error, result.stderr)

    def test_empty_build(self):
        self.check("index.html")
        self.write("index.html", '<a href="https://elsewhere.example/">External</a>')
        self.check("No local references")

    def test_relative_urls_and_encoded_fragments(self):
        self.write("index.html", """
            <a href="/blog/post/?q=1#%D0%AF">Post</a>
            <link rel="manifest" href="app/site.webmanifest">
            <a href="https://elsewhere.example/#unknown">External</a>
        """)
        self.write("post/index.html", """
            <h2 id="Я">Heading</h2><a href="#Я">Jump</a>
            <img srcset="data:image/png;base64,AAAA 1x, ../Cover.JPG 2x">
        """)
        self.write("Cover.JPG", "image")
        self.write("app/site.webmanifest", '{"icons":[{"src":"../Cover.JPG"}]}')
        self.check()

    def test_broken_targets_are_reported_together(self):
        self.write("index.html", """
            <a href="post/#missing">Post</a><a href="files/boot.hex">Download</a>
            <source srcset="cover.JPG 480w, missing.webp 720w">
            <link rel="manifest" href="site.webmanifest">
        """)
        self.write("post/index.html", '<h2 id="other">Heading</h2>')
        self.write("Cover.JPG", "image")
        self.write("site.webmanifest", '{"icons":[{"src":"missing.png"}]}')
        self.check("#missing", "files/boot.hex", "cover.JPG", "missing.webp", "missing.png")

    def test_invalid_manifest(self):
        self.write("index.html", '<link rel="manifest" href="site.webmanifest">')
        for manifest in ("{", '{"icons":[]}', '{"icons":[{}]}'):
            with self.subTest(manifest=manifest):
                self.write("site.webmanifest", manifest)
                self.check("invalid web manifest")


if __name__ == "__main__":
    unittest.main()
