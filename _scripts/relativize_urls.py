#!/usr/bin/env python3

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ATTRIBUTE_PATTERN = re.compile(
    r'(\b(?:href|src|poster|action|data-src)\s*=\s*")([^"]*)(")'
)
SKIP_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "#")


def page_prefix(root, page):
    return "../" * (len(page.relative_to(root).parts) - 1)


def local_target(root, url):
    path, _, fragment = url.partition("#")
    path = path.split("?", 1)[0].lstrip("/")
    if path == "":
        path = "index.html"
    elif path.endswith("/"):
        path += "index.html"
    elif (root / path).is_dir():
        path += "/index.html"
    return path


def relativize_url(root, page, url):
    if not url.startswith("/") or url.startswith("//"):
        return url
    query = ""
    if "?" in url:
        url, _, query_part = url.partition("?")
        query = "?" + query_part
    fragment = ""
    if "#" in url:
        url, _, fragment = url.partition("#")
        fragment = "#" + fragment
    target = local_target(root, url)
    return page_prefix(root, page) + target + query + fragment


def relativize_redirect(root, page, text, site_url):
    if 'http-equiv="refresh"' not in text or not site_url:
        return text
    prefix = page_prefix(root, page)

    def replace(match):
        target = local_target(root, match.group(1))
        return prefix + target

    return re.sub(re.escape(site_url.rstrip("/")) + r"(/[^\"\s<]*)", replace, text)


def rewrite_page(root, page, site_url):
    text = page.read_text(encoding="utf-8")

    def replace(match):
        value = match.group(2)
        if not value.startswith("/") or value.startswith("//"):
            return match.group(0)
        return match.group(1) + relativize_url(root, page, value) + match.group(3)

    text = ATTRIBUTE_PATTERN.sub(replace, text)
    text = relativize_redirect(root, page, text, site_url)
    page.write_text(text, encoding="utf-8")


def collect_links(text):
    for match in ATTRIBUTE_PATTERN.finditer(text):
        yield match.group(2)


def check_page(root, page):
    problems = []
    for value in collect_links(page.read_text(encoding="utf-8")):
        if not value or value.startswith(SKIP_SCHEMES) or "://" in value:
            continue
        if "${" in value or value.startswith("$"):
            continue
        path = value.split("#", 1)[0].split("?", 1)[0]
        if not path:
            continue
        target = (page.parent / unquote(path)).resolve()
        if not target.exists():
            problems.append((page.relative_to(root).as_posix(), value))
    return problems


def main(argv):
    if len(argv) < 2:
        print("usage: relativize_urls.py <build-dir> [site-url]", file=sys.stderr)
        return 2

    root = Path(argv[1]).resolve()
    site_url = argv[2] if len(argv) > 2 else ""

    pages = sorted(root.rglob("*.html"))
    for page in pages:
        rewrite_page(root, page, site_url)

    problems = []
    for page in pages:
        problems.extend(check_page(root, page))

    print(f"Relativized {len(pages)} HTML files for file:// use")
    if problems:
        print(f"Unresolved local links: {len(problems)}", file=sys.stderr)
        for source, value in problems[:20]:
            print(f"  {source}: {value}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
