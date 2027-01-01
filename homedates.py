"""When each language home page last changed, for <lastmod> in sitemap.xml.

home-lastmod.json keeps a hash of the page's text, link targets, store links and structured data, and the
date the hash last changed. Styles, scripts and layout do not count, so a build alone never moves a date.
"""
import datetime, hashlib, html, json, os, re
from urllib.parse import urljoin

FILE = "home-lastmod.json"


def fingerprint(page, path):
    body = page[page.index("<body"):]
    data = re.findall(r'(?s)<script type="application/ld\+json">.*?</script>|window\.STORE = [^;]*;', page)
    body = re.sub(r"(?s)<(script|style|svg)\b.*?</\1>", " ", body)
    links = [urljoin("/" + path, h) for h in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"', body)]  # where it leads, not how it is written
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
    return hashlib.sha256("\n".join([text, *links, *data]).encode("utf-8")).hexdigest()[:16]


def dates(files):
    """{key: path of the built page} -> {key: date}; updates FILE when a page has changed."""
    known = json.load(open(FILE, encoding="utf-8")) if os.path.exists(FILE) else {}
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date().isoformat()  # Europe/Istanbul
    new = {}
    for key, path in files.items():
        h = fingerprint(open(path, encoding="utf-8").read(), path)
        new[key] = known[key] if known.get(key, {}).get("hash") == h else {"date": today, "hash": h}
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(new, f, indent=1, sort_keys=True)
        f.write("\n")
    return {k: datetime.date.fromisoformat(v["date"]) for k, v in new.items()}
