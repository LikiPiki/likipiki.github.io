#!/usr/bin/env python3
"""Check local links, anchors and assets in the generated Hugo site offline."""

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.anchors = set()
        self.manifests = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.anchors.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.anchors.add(attrs["name"])
        if tag in {"a", "link"} and attrs.get("href"):
            self.urls.append(attrs["href"])
            if tag == "link" and "manifest" in (attrs.get("rel") or "").lower().split():
                self.manifests.add(attrs["href"])
        if tag in {"img", "script", "source", "iframe"} and attrs.get("src"):
            self.urls.append(attrs["src"])
        if tag in {"img", "source"} and attrs.get("srcset"):
            # A data URI contains a comma that does not separate candidates.
            self.urls.extend(re.findall(r"(?:^|,)\s*(data:\S+|[^\s,]+)", attrs["srcset"]))


def manifest_urls(path):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    icons = manifest.get("icons") if isinstance(manifest, dict) else None
    if not isinstance(icons, list) or not icons:
        raise ValueError("expected a non-empty icons array")
    for icon in icons:
        src = icon.get("src") if isinstance(icon, dict) else None
        if not isinstance(src, str) or not src.strip():
            raise ValueError("each icon needs a src URL")
        yield src
    if "start_url" in manifest:
        yield manifest["start_url"]


def check_site(root, base_url):
    # Compare URL strings, not Path.exists(): macOS may accept the wrong case.
    files = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    if "index.html" not in files:
        raise SystemExit(f"Missing home page: {root / 'index.html'}")

    pages = {}
    for name in sorted(files):
        if name.endswith(".html"):
            page = Page()
            page.feed((root / name).read_text(encoding="utf-8"))
            page.close()
            pages[name] = page

    base = urlsplit(base_url)
    prefix = unquote(base.path)
    errors = set()
    checked = anchors = 0

    def check_url(source, href):
        nonlocal checked, anchors
        if not isinstance(href, str) or not href.strip():
            errors.add(f"{source}: invalid URL {href!r}")
            return None
        try:
            url = urlsplit(urljoin(urljoin(base_url, source), href))
        except ValueError as exc:
            errors.add(f"{source}: invalid URL {href!r}: {exc}")
            return None
        if url.scheme not in {"http", "https"} or url.netloc.lower() != base.netloc.lower():
            return None

        checked += 1
        path = unquote(url.path) or "/"
        if not path.startswith(prefix):
            errors.add(f"{source}: URL outside {base_url}: {href}")
            return None
        target = path[len(prefix):]
        if not target or target.endswith("/"):
            target += "index.html"
        elif target not in files and f"{target}/index.html" in files:
            target += "/index.html"
        if target not in files:
            errors.add(f"{source}: missing {target} (from {href})")
            return None

        fragment = unquote(url.fragment.split(":~:", 1)[0])
        if fragment and target in pages:
            anchors += 1
            if fragment.lower() != "top" and fragment not in pages[target].anchors:
                errors.add(f"{source}: missing anchor #{fragment} in {target}")
        return target

    manifests = set()
    for name, page in pages.items():
        for href in page.urls:
            target = check_url(name, href)
            if target and href in page.manifests:
                manifests.add(target)
    for name in sorted(manifests):
        try:
            for href in manifest_urls(root / name):
                check_url(name, href)
        except ValueError as exc:
            errors.add(f"{name}: invalid web manifest: {exc}")

    if not checked or not pages["index.html"].urls:
        errors.add("No local references found in the generated site")
    if errors:
        raise SystemExit("\n".join(sorted(errors)))
    print(f"Checked HTML files: {len(pages)}, local references: {checked}, "
          f"anchors: {anchors}, web manifests: {len(manifests)}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", default="public")
    parser.add_argument("--base-url", default="https://likipiki.ru/")
    args = parser.parse_args()
    root = Path(args.directory)
    if not root.is_dir():
        parser.error(f"Build output does not exist: {root}")
    base = urlsplit(args.base_url)
    if base.scheme not in {"http", "https"} or not base.netloc or base.query or base.fragment:
        parser.error("--base-url must be an absolute site URL without a query or fragment")
    check_site(root, args.base_url.rstrip("/") + "/")


if __name__ == "__main__":
    main()
