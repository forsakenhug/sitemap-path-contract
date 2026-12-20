import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from xml.sax.saxutils import escape

from sitemap_path_contract import main, NS


class ContractTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def leaf(self, name, urls):
        path = self.root / name
        body = "".join(f"<url><loc>{escape(url)}</loc></url>" for url in urls)
        path.write_text(f'<urlset xmlns="{NS[1:-1]}">{body}</urlset>', encoding="utf-8")
        return str(path)

    def check(self, expected, args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(main(args), expected, out.getvalue())
        return out.getvalue()

    def test_old_docs_are_reported(self):
        leaf = self.leaf("leaf.xml", ["https://site.example/docs/v0.0/setup/", "https://site.example/docs/latest/setup/"])
        out = self.check(1, [leaf, "--deny", r"/docs/v\d+\.\d+(?:/.*)?", "--require", "/docs/latest/.*"])
        self.assertIn("forbidden: 1", out)
        self.assertIn("required patterns missing: 0", out)

    def test_path_only_and_full_match(self):
        leaf = self.leaf("leaf.xml", ["https://site.example/docs/v0.0-releases?next=/docs/v0.0", "https://site.example/?mode=one&tab=two"])
        self.check(0, [leaf, "--deny", r"/docs/v\d+\.\d+(?:/.*)?", "--require", "/"])

    def test_split_leaves_and_missing_requirement(self):
        a = self.leaf("a.xml", ["https://site.example/"])
        b = self.leaf("b.xml", ["https://site.example/docs/latest/"])
        opts = [a, b, "--require", "/", "--require", "/docs/latest/.*"]
        self.check(0, opts)
        self.check(1, [a, "--require", "/docs/latest/.*"])

    def test_index_and_relative_urls_are_input_errors(self):
        index = self.root / "index.xml"
        index.write_text(f'<sitemapindex xmlns="{NS[1:-1]}"/>', encoding="utf-8")
        self.check(2, [str(index), "--require", "/"])
        self.check(2, [self.leaf("bad.xml", ["/docs/latest/"]), "--require", "/"])

    def test_bad_xml_and_bad_pattern(self):
        path = self.root / "broken.xml"
        path.write_text("<urlset>", encoding="utf-8")
        self.check(2, [str(path), "--require", "/"])
        self.check(2, [str(path), "--require", "["])


    def test_static_html_route_with_case_and_missing_index(self):
        leaf = self.leaf("leaf.xml", ["https://site.example/docs/adr", "https://site.example/docs/adr/adr-005"])
        target = self.root / "docs" / "adr"
        target.mkdir(parents=True)
        wrong = target / "ADR-005.html"
        wrong.write_text("<html>ADR</html>", encoding="utf-8")
        args = [leaf, "--require", "/docs/adr(?:/.*)?", "--html-root", str(self.root),
                "--html-route", "/docs/adr", "--html-route", "/docs/adr/adr-005"]
        result = self.check(1, args)
        self.assertIn("generated HTML missing: /docs/adr\n", result)
        self.assertIn("generated HTML missing: /docs/adr/adr-005", result)
        wrong.rename(target / "temporary.html")
        (target / "temporary.html").rename(target / "adr-005.html")
        (target / "index.html").write_text("<html>Index</html>", encoding="utf-8")
        self.check(0, args)

    def test_static_route_with_trailing_slash_requires_index(self):
        leaf = self.leaf("leaf.xml", ["https://site.example/topic/"])
        (self.root / "topic.html").write_text("<html>Topic</html>", encoding="utf-8")
        args = [leaf, "--html-root", str(self.root), "--html-route", "/topic/"]
        self.check(1, args)
        (self.root / "topic").mkdir()
        index = self.root / "topic" / "index.html"
        index.touch()
        self.check(1, args)
        index.write_text("<html>Topic</html>", encoding="utf-8")
        self.check(0, args)

    def test_static_route_outside_basic_ascii_is_input_error(self):
        leaf = self.leaf("leaf.xml", ["https://site.example/docs"])
        self.check(2, [leaf, "--html-root", str(self.root), "--html-route", "/../outside"])


if __name__ == "__main__":
    unittest.main()
