#!/usr/bin/env python3
"""Every page in sitemap.xml must be reachable from the home page through <a href> links.

A <select> does not count: crawlers do not follow <option>. Run after build.py, from the repo root.
"""
import re, sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
urls = set(re.findall(r"<loc>\s*(.*?)\s*</loc>", (root / "sitemap.xml").read_text(encoding="utf-8")))
home = min(urls, key=len)
host = urlsplit(home).netloc


def links(url):
    path = urlsplit(url).path.lstrip("/")
    file = root / (path + "index.html" if path == "" or path.endswith("/") else path)
    if file.suffix != ".html" or not file.is_file():
        return set()
    found = re.findall(r'<a\b[^>]*?\bhref="([^"]+)"', file.read_text(encoding="utf-8"))
    return {u for u in (urljoin(url, href).split("#")[0] for href in found) if urlsplit(u).netloc == host}


seen, queue = {home}, [home]
while queue:
    for url in links(queue.pop()) - seen:
        seen.add(url)
        queue.append(url)
lost = sorted(urls - seen)
print(f"links: {len(urls) - len(lost)} of {len(urls)} sitemap pages reachable from {home}")
for url in lost:
    print("  not linked:", url)
sys.exit(1 if lost else 0)
