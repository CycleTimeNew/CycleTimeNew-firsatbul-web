#!/usr/bin/env python3
"""Check JSON-LD on every URL in sitemap.xml and video-sitemap.xml.

Run after python3 build.py. Fails on invalid JSON-LD, missing coverage, duplicate
or contradictory @id values, unresolved references, a missing or altered free-download
Offer, invented ratings or reviews, a publisher name other than this site's brand,
and any index.html URL.
"""
import html, json, os, re, sys

import blog
import build

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
SITE = build.SITE_URL.rstrip("/")
ORG = f"{SITE}/#org"
WEBSITE = f"{SITE}/#website"
BRAND = build.site["brand"]
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$")
STORE = (build.site.get("store") or {}).get("ios") or ""
FREE_OFFER = {"@type": "Offer", "price": "0", "priceCurrency": "TRY", "url": STORE}
errors = []


def fail(msg):
    errors.append(msg)


def page_file(url):
    if not url.startswith(SITE + "/") or "index.html" in url or not url.endswith("/"):
        return None
    rel = url[len(SITE) + 1:]
    return "index.html" if rel == "" else rel + "index.html"


def sitemap_urls(name):
    if not os.path.isfile(name):
        fail(f"missing {name}")
        return []
    text = open(name, encoding="utf-8").read()
    if "index.html" in text:
        fail(f"{name} contains index.html")
    return re.findall(r"<loc>(.*?)</loc>", text)


def scripts(text):
    return re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)


def walk(node, fn):
    fn(node)
    if isinstance(node, dict):
        for v in node.values():
            walk(v, fn)
    elif isinstance(node, list):
        for v in node:
            walk(v, fn)


def types_of(node):
    t = node.get("@type") if isinstance(node, dict) else None
    if isinstance(t, str):
        return [t]
    return list(t or [])


def nodes_of(graph, type_name):
    found = []

    def grab(node):
        if isinstance(node, dict) and type_name in types_of(node):
            found.append(node)

    walk(graph, grab)
    return found


def defined_ids(graph):
    found = {}

    def grab(node):
        if isinstance(node, dict) and node.get("@id") and node.get("@type"):
            found.setdefault(node["@id"], []).append(node)

    walk(graph, grab)
    return found


def is_home(rel):
    return rel == "index.html" or (rel.count("/") == 1 and rel.endswith("/index.html")
                                   and not rel.startswith("blog/") and not rel.startswith("videos/"))


def check_refs(rel, graph):
    defined = defined_ids(graph)

    def grab(node):
        if isinstance(node, dict) and node.get("@id") and not node.get("@type"):
            if node["@id"] not in defined:
                fail(f"{rel}: unresolved @id {node['@id']}")
        if isinstance(node, dict) and (node.get("aggregateRating") or node.get("review")
                                       or node.get("reviews")):
            fail(f"{rel}: invented rating or review")
        if isinstance(node, str) and "index.html" in node:
            fail(f"{rel}: JSON-LD contains index.html")
        if isinstance(node, str) and "Lora" in node:
            fail(f"{rel}: leftover name Lora")

    walk(graph, grab)
    for id_, nodes in defined.items():
        signatures = {(n.get("@type") if isinstance(n.get("@type"), str) else tuple(n.get("@type") or []),
                       n.get("name"), n.get("url")) for n in nodes if n.get("name") or n.get("url")}
        if len(signatures) > 1:
            fail(f"{rel}: contradictory nodes for {id_}")
    orgs = [n for n in nodes_of(graph, "Organization") if n.get("@id") == ORG]
    if not orgs:
        fail(f"{rel}: missing Organization {ORG}")
    for org in orgs:
        if org.get("name") != BRAND:
            fail(f"{rel}: Organization name is {org.get('name')!r}, expected {BRAND}")
    sites = nodes_of(graph, "WebSite")
    if not sites:
        fail(f"{rel}: missing WebSite")
    for site in sites:
        if site.get("@id") != WEBSITE or site.get("name") != BRAND:
            fail(f"{rel}: WebSite @id/name is not the site entity")
    if nodes_of(graph, "AggregateRating") or nodes_of(graph, "Review"):
        fail(f"{rel}: invented rating or review")
    offers = nodes_of(graph, "Offer")
    if is_home(rel):
        if offers != [FREE_OFFER]:
            fail(f"{rel}: homepage Offer is not the free App Store download")
    elif offers:
        fail(f"{rel}: invented offer")


def load_graph(rel, text):
    blocks = scripts(text)
    if len(blocks) != 1:
        fail(f"{rel}: expected one JSON-LD script, found {len(blocks)}")
        return None
    if "index.html" in blocks[0]:
        fail(f"{rel}: JSON-LD contains index.html")
    try:
        data = json.loads(blocks[0])
    except json.JSONDecodeError as e:
        fail(f"{rel}: invalid JSON-LD ({e})")
        return None
    if data.get("@context") != "https://schema.org" or not isinstance(data.get("@graph"), list):
        fail(f"{rel}: JSON-LD is not a schema.org @graph")
        return None
    check_refs(rel, data)
    canons = re.findall(r'<link rel="canonical" href="([^"]*)"', text)
    if len(canons) != 1 or "index.html" in canons[0] or not canons[0].endswith("/"):
        fail(f"{rel}: canonical is missing or not a trailing-slash URL")
    return data


def visible(text):
    text = re.sub(r'<script type="application/ld\+json">.*?</script>', "", text, flags=re.S)
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", html.unescape(text))


def check_home(rel, text, graph, lang):
    t = build.load(lang)
    for typ in ("Organization", "WebSite", "MobileApplication", "SoftwareApplication",
                "WebPage", "FAQPage"):
        if not nodes_of(graph, typ):
            fail(f"{rel}: missing {typ}")
    org = next(iter(nodes_of(graph, "Organization")), {})
    founder = org.get("founder") or {}
    if founder.get("name") != "Fatih Selim Dörtkol" or founder.get("url") != "https://dortkol.app/about/":
        fail(f"{rel}: founder is not the named person")
    logo = org.get("logo") or {}
    if logo.get("url") != f"{SITE}/assets/app-icon.png" or not logo.get("width"):
        fail(f"{rel}: Organization logo is not the real app icon")
    app = next(iter(nodes_of(graph, "MobileApplication")), {})
    if app.get("name") != build.site["app_name"] or app.get("operatingSystem") != build.site.get("seo", {}).get("os", "iOS"):
        fail(f"{rel}: app name or operating system does not match the site")
    if app.get("featureList") != __import__("seo").feature_list(t):
        fail(f"{rel}: featureList is not the homepage copy")
    store = (build.site.get("store") or {}).get("ios")
    if store and (app.get("downloadUrl") != store or app.get("installUrl") != store):
        fail(f"{rel}: store links do not match site.json")
    if app.get("offers") != FREE_OFFER:
        fail(f"{rel}: app Offer is not the free App Store download")
    if app.get("aggregateRating") or app.get("review") or app.get("reviews"):
        fail(f"{rel}: app has an unverified rating or review")
    faqs = [(q.get("name"), (q.get("acceptedAnswer") or {}).get("text"))
            for faq in nodes_of(graph, "FAQPage") for q in faq.get("mainEntity") or []]
    if faqs != [(i["q"], i["a"]) for i in t["faq"]["items"]]:
        fail(f"{rel}: FAQPage does not match the visible FAQ")
    shown = visible(text)
    for q, a in faqs:
        if q not in shown or a not in shown:
            fail(f"{rel}: FAQ text is not visible")
    free = t["download"]["free"]
    if free not in shown:
        fail(f"{rel}: free-download line is not visible")
    if 'class="free-download"' not in text:
        fail(f"{rel}: free-download line is missing from the download section")


def check_post(rel, text, graph, post):
    posting = next((n for n in nodes_of(graph, "BlogPosting") if str(n.get("@id", "")).endswith("#post")), None)
    if not posting:
        fail(f"{rel}: missing BlogPosting")
        return
    for field in ("headline", "description", "image", "datePublished", "dateModified", "author",
                  "publisher", "mainEntityOfPage", "inLanguage", "wordCount"):
        if not posting.get(field):
            fail(f"{rel}: BlogPosting missing {field}")
    if posting.get("headline") != post["title"] or not str(posting.get("datePublished")).startswith(post["date"].isoformat()):
        fail(f"{rel}: BlogPosting does not match the post")
    if not str(posting.get("dateModified")).startswith(post["updated"].isoformat()) or not ISO.match(str(posting.get("datePublished"))):
        fail(f"{rel}: BlogPosting dates are wrong")
    if posting.get("wordCount") != len(blog.plain(post["body"]).split()):
        fail(f"{rel}: wordCount does not match the post")
    if post.get("section") and posting.get("articleSection") != post["section"]:
        fail(f"{rel}: articleSection does not match the visible section")
    if post.get("keywords") and posting.get("keywords") != ", ".join(post["keywords"]):
        fail(f"{rel}: keywords do not match the post")
    author = posting.get("author") or {}
    if author.get("@type") != "Organization" or author.get("@id") != ORG or author.get("name") not in visible(text):
        fail(f"{rel}: author is not the publisher shown on the page")
    pub = posting.get("publisher") or {}
    if pub.get("name") != BRAND or pub.get("@id") != ORG or not isinstance(pub.get("logo"), dict):
        fail(f"{rel}: publisher is not {BRAND} with a logo")
    image = posting.get("image")
    image_url = image.get("url") if isinstance(image, dict) else image
    og = re.search(r'<meta property="og:image" content="([^"]+)"', text)
    if not og or image_url != og.group(1):
        fail(f"{rel}: article image does not match the page image")
    if post.get("image") and post["image"] not in (image_url or ""):
        fail(f"{rel}: article image is not the post cover")
    faqs = blog.faq_pairs(post["body"])
    got = [(q.get("name"), (q.get("acceptedAnswer") or {}).get("text"))
           for faq in nodes_of(graph, "FAQPage") for q in faq.get("mainEntity") or []]
    if faqs and got != faqs:
        fail(f"{rel}: FAQPage does not match the post FAQ")
    if not faqs and got:
        fail(f"{rel}: FAQPage without a visible FAQ")


def check_video(rel, text, graph):
    if "/videos/" not in rel:
        return
    if rel.endswith("videos/index.html"):
        if not nodes_of(graph, "CollectionPage") or not nodes_of(graph, "ItemList"):
            fail(f"{rel}: video index missing CollectionPage or ItemList")
        return
    videos = nodes_of(graph, "VideoObject")
    if not videos:
        fail(f"{rel}: missing VideoObject")
        return
    video = videos[0]
    for field in ("name", "description", "thumbnailUrl", "uploadDate", "embedUrl"):
        if not video.get(field):
            fail(f"{rel}: VideoObject missing {field}")
    if video.get("name") and video["name"] not in visible(text):
        fail(f"{rel}: VideoObject name is not the visible title")


def main():
    urls = sitemap_urls("sitemap.xml") + sitemap_urls("video-sitemap.xml")
    if not urls:
        fail("no sitemap URLs")
    loaded = blog.load(build.LANGS)
    posts = {}
    for lang, entry in loaded.items():
        for post in entry["posts"]:
            home = f"{SITE}/" if lang == build.DEFAULT else f"{SITE}/{lang}/"
            posts[f"{home}blog/{post['path']}/"] = post
    seen = 0
    for url in urls:
        rel = page_file(url)
        if not rel or not os.path.isfile(rel):
            fail(f"sitemap URL has no page: {url}")
            continue
        text = open(rel, encoding="utf-8").read()
        graph = load_graph(rel, text)
        if not graph:
            continue
        seen += 1
        if is_home(rel):
            lang = "en" if rel == "index.html" else rel.split("/")[0]
            check_home(rel, text, graph, lang)
        elif url in posts:
            check_post(rel, text, graph, posts[url])
        elif "/blog/" in rel and rel.endswith("blog/index.html"):
            if not nodes_of(graph, "CollectionPage") or not nodes_of(graph, "ItemList"):
                fail(f"{rel}: blog index missing CollectionPage or ItemList")
        check_video(rel, text, graph)
    print(f"checked {seen} sitemap pages")
    if errors:
        print(f"{len(errors)} problems")
        for msg in errors[:60]:
            print(" -", msg)
        if len(errors) > 60:
            print(f" ... {len(errors) - 60} more")
        return 1
    print("JSON-LD OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
