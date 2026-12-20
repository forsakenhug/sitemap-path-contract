"""Check the URL paths in a generated sitemap leaf without fetching pages."""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
MAX_BYTES = 50 * 1024 * 1024


class NoDTD(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("DTD is not supported")


def paths(file):
    with file.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("XML exceeds 50 MiB")
    root = ET.fromstring(raw, parser=ET.XMLParser(target=NoDTD()))
    if root.tag != NS + "urlset":
        raise ValueError("expected a namespaced urlset; pass leaf files, not a sitemap index")
    for row in root.findall(NS + "url"):
        nodes = row.findall(NS + "loc")
        if len(nodes) != 1 or len(nodes[0]) or not (nodes[0].text or "").strip():
            raise ValueError("each url needs exactly one loc")
        loc = nodes[0].text.strip()
        url = urlsplit(loc)
        if url.scheme not in {"http", "https"} or not url.hostname or any(c.isspace() for c in loc):
            raise ValueError("loc must be an absolute HTTP(S) URL")
        yield url.path or "/"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", nargs="+", type=Path)
    p.add_argument("--deny", action="append", default=[], metavar="REGEX")
    p.add_argument("--require", action="append", default=[], metavar="REGEX")
    args = p.parse_args(argv)
    if not (args.deny or args.require):
        p.error("provide at least one --deny or --require")
    try:
        denials = [re.compile(rule) for rule in args.deny]
        required = [(re.compile(rule), False) for rule in args.require]
        rejected = total = 0
        for file in args.file:
            for path in paths(file):
                total += 1
                if any(rule.fullmatch(path) for rule in denials):
                    rejected += 1
                    print(f"forbidden path in {file.name}: {path}")
                required = [(rule, seen or bool(rule.fullmatch(path))) for rule, seen in required]
    except (OSError, ValueError, ET.ParseError, re.error) as error:
        print(f"input error: {error}", file=sys.stderr)
        return 2
    missing = [rule.pattern for rule, seen in required if not seen]
    for rule in missing:
        print(f"required pattern missing: {rule}")
    print(f"URLs: {total}; forbidden: {rejected}; required patterns missing: {len(missing)}")
    return int(bool(rejected or missing))


if __name__ == "__main__":
    raise SystemExit(main())
