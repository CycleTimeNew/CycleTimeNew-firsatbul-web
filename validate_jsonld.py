#!/usr/bin/env python3
"""Check JSON-LD on every generated HTML page.

Confirms valid JSON-LD, full coverage of homepages and blog pages, the Google
Article / homepage fields this site can fill from real repo data, and no
index.html in JSON-LD, canonicals, hreflang or the sitemap. Run after build.py.
"""
import html, json, os, re, sys

import blog
import build

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
SITE = build.SITE_URL.rstrip("/")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2}))?$")
FAQ_TITLES = blog._FAQ_TITLES
errors = []


def fail(msg):
    errors.append(msg)


def classify(rel):
    parts = rel.split("/")
    if "blog" in parts:
        return "blog-index" if parts[-2] == "blog" else "post"
    if rel == "index.html" or (len(parts) == 2 and parts[1] == "index.html"):
        return "home"
    return "other"


def html_files():
    found = []
    for dirpath, dirnames, files in os.walk("."):
        dirnames[:] = [d for d in dirnames if d not in ("partials", "posts", ".git")]
        for name in files:
            if name.endswith(".html"):
                found.append(os.path.normpath(os.path.join(dirpath, name)).removeprefix("./"))
    return sorted(found)


def scripts(text):
    return re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)


def load_graph(rel, text):
    blocks = scripts(text)
    if not blocks:
        fail(f"{rel}: no JSON-LD")
        return []
    graphs = []
    for i, raw in enumerate(blocks, 1):
        if "index.html" in raw:
            fail(f"{rel}: JSON-LD block {i} contains index.html")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            fail(f"{rel}: JSON-LD block {i} is invalid ({e})")
            continue
        if data.get("@context") != "https://schema.org":
            fail(f"{rel}: JSON-LD @context is {data.get('@context')!r}")
        graphs.append(data)
        walk_strings(rel, data)
    return graphs


def walk_strings(rel, node):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("price", "ratingValue", "reviewCount", "ratingCount") and v not in ("0", 0):
                fail(f"{rel}: unexpected {k}={v!r}")
            walk_strings(rel, v)
    elif isinstance(node, list):
        for v in node:
            walk_strings(rel, v)
    elif isinstance(node, str) and "index.html" in node:
        fail(f"{rel}: JSON-LD string contains index.html ({node[:120]})")


def nodes_of(graphs, type_name):
    found = []

    def walk(node):
        if isinstance(node, dict):
            types = node.get("@type")
            if isinstance(types, str):
                types = [types]
            if types and type_name in types:
                found.append(node)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for g in graphs:
        walk(g)
    return found


def need(rel, node, fields, label):
    for field in fields:
        value = node.get(field)
        if value is None or value == "" or value == [] or value == {}:
            fail(f"{rel}: {label} missing {field}")


def abs_site(url):
    return isinstance(url, str) and url.startswith(f"{SITE}/") and "index.html" not in url


def image_url(value):
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return value.get("url") or value.get("contentUrl")
    if isinstance(value, list) and value:
        return image_url(value[0])
    return None


def require_image_object(rel, node, label):
    if not isinstance(node, dict) or node.get("@type") != "ImageObject":
        fail(f"{rel}: {label} logo/image is not an ImageObject")
        return
    url = node.get("url")
    if not abs_site(url):
        fail(f"{rel}: {label} image URL is not on this site ({url})")
        return
    rel_path = url[len(SITE) + 1:]
    if not os.path.isfile(rel_path):
        fail(f"{rel}: {label} image does not exist ({rel_path})")
        return
    width, height = build.image_size(rel_path)
    if not width or not height:
        fail(f"{rel}: {label} image size unreadable ({rel_path})")
    elif node.get("width") != width or node.get("height") != height:
        fail(f"{rel}: {label} image dimensions {node.get('width')}x{node.get('height')} != {width}x{height}")


def person_ok(rel, node, label):
    if not isinstance(node, dict) or node.get("@type") != "Person":
        fail(f"{rel}: {label} is not a Person")
        return
    if node.get("name") != "Fatih Selim Dörtkol":
        fail(f"{rel}: {label} name is {node.get('name')!r}")
    if node.get("url") != "https://dortkol.app/":
        fail(f"{rel}: {label} url is {node.get('url')!r}")


def org_ok(rel, node, label, inline_logo=False):
    if not isinstance(node, dict) or node.get("@type") != "Organization":
        fail(f"{rel}: {label} is not an Organization")
        return
    need(rel, node, ["@id", "name", "url"], label)
    if node.get("name") != build.site["brand"]:
        fail(f"{rel}: {label} name is {node.get('name')!r}")
    if node.get("url") != f"{SITE}/":
        fail(f"{rel}: {label} url is {node.get('url')!r}")
    if inline_logo or isinstance(node.get("logo"), dict):
        require_image_object(rel, node.get("logo"), label)
    founder = node.get("founder")
    if founder:
        person_ok(rel, founder, f"{label} founder")


def without_ld(text):
    """Page HTML with structured data removed, so visibility checks see the rendered copy."""
    return re.sub(r'<script type="application/ld\+json">.*?</script>', "", text, flags=re.S)


def visible_plain(text):
    """Visible text with tags stripped, for comparing FAQ copy to the markup."""
    text = without_ld(text)
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.S)
    # Drop tags without injecting spaces, so "word</a>." stays "word."
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text)


def check_links(rel, text, kind):
    canons = re.findall(r'<link rel="canonical" href="([^"]*)"', text)
    if kind in ("home", "blog-index", "post"):
        if len(canons) != 1:
            fail(f"{rel}: expected one canonical, found {len(canons)}")
        elif not abs_site(canons[0]) or not canons[0].endswith("/"):
            fail(f"{rel}: canonical is not a clean trailing-slash URL ({canons[0]})")
    for href in canons + re.findall(r'<link rel="alternate" hreflang="[^"]*" href="([^"]*)"', text):
        if "index.html" in href:
            fail(f"{rel}: link href contains index.html ({href})")
    return canons[0] if canons else ""


def expected_os():
    store = build.site.get("store") or {}
    systems = []
    if store.get("ios"):
        systems.append("iOS")
    if store.get("android"):
        systems.append("Android")
    return ", ".join(systems) or "iOS"


def expected_downloads():
    store = build.site.get("store") or {}
    return [u for u in (store.get("ios"), store.get("android")) if isinstance(u, str) and u.startswith("http")]


def check_home(rel, text, graphs, lang):
    canon = check_links(rel, text, "home")
    t = build.load(lang)
    url = build.page_url(lang)
    if canon != url:
        fail(f"{rel}: canonical {canon} != {url}")
    hrefs = dict(re.findall(r'<link rel="alternate" hreflang="([^"]*)" href="([^"]*)"', text))
    expected = {l: build.page_url(l) for l in build.LANGS}
    expected["x-default"] = f"{SITE}/"
    if hrefs != expected:
        missing = sorted(set(expected) - set(hrefs))
        extra = sorted(set(hrefs) - set(expected))
        fail(f"{rel}: hreflang mismatch missing={missing[:8]} extra={extra[:8]}")
    types = ["Organization", "WebSite", "MobileApplication", "SoftwareApplication",
             "WebPage", "BreadcrumbList", "FAQPage"]
    for typ in types:
        if not nodes_of(graphs, typ):
            fail(f"{rel}: missing {typ}")
    org = next(iter(nodes_of(graphs, "Organization")), None)
    if org:
        org_ok(rel, org, "Organization", inline_logo=True)
        person_ok(rel, org.get("founder"), "founder")
    site_node = next((n for n in nodes_of(graphs, "WebSite") if n.get("url") == url), None)
    if site_node:
        need(rel, site_node, ["@id", "name", "url", "inLanguage", "description", "publisher"], "WebSite")
        if site_node.get("inLanguage") != lang:
            fail(f"{rel}: WebSite inLanguage {site_node.get('inLanguage')!r}")
        if site_node.get("description") != t["meta"]["description"]:
            fail(f"{rel}: WebSite description does not match meta description")
    apps = nodes_of(graphs, "MobileApplication")
    if apps:
        app = apps[0]
        need(rel, app, ["@id", "name", "description", "url", "inLanguage", "applicationCategory",
                        "operatingSystem", "image", "author", "publisher", "featureList"], "App")
        if app.get("name") != build.site["app_name"]:
            fail(f"{rel}: app name {app.get('name')!r}")
        if app.get("applicationCategory") != "LifestyleApplication":
            fail(f"{rel}: applicationCategory {app.get('applicationCategory')!r}")
        if app.get("operatingSystem") != expected_os():
            fail(f"{rel}: operatingSystem {app.get('operatingSystem')!r}")
        if app.get("description") != t["meta"]["description"]:
            fail(f"{rel}: app description does not match the page meta description")
        if app.get("featureList") != build.feature_list(t):
            fail(f"{rel}: featureList is not the homepage's real feature copy")
        require_image_object(rel, app.get("image"), "app image")
        person_ok(rel, app.get("author"), "app author")
        shots = app.get("screenshot") or []
        if len(shots) < 3:
            fail(f"{rel}: expected the homepage screenshots, found {len(shots)}")
        shown = without_ld(text)
        for shot in shots:
            require_image_object(rel, shot, "screenshot")
            caption = shot.get("caption")
            if not caption or html.escape(caption, quote=True) not in shown:
                fail(f"{rel}: screenshot caption is not the visible alt text")
        downloads = expected_downloads()
        for key in ("downloadUrl", "installUrl"):
            if downloads and app.get(key) != (downloads[0] if len(downloads) == 1 else downloads):
                fail(f"{rel}: {key} does not match the real store link")
            if not downloads and key in app:
                fail(f"{rel}: {key} set without a store link")
        if "offers" in app or "aggregateRating" in app or "review" in app:
            fail(f"{rel}: app carries a price or rating the page does not state")
    page = next((n for n in nodes_of(graphs, "WebPage") if n.get("@type") == "WebPage"), None)
    if page:
        need(rel, page, ["@id", "url", "name", "description", "inLanguage", "isPartOf",
                         "primaryImageOfPage", "breadcrumb", "mainEntity"], "WebPage")
        if page.get("url") != url or page.get("name") != t["meta"]["title"]:
            fail(f"{rel}: WebPage url/name does not match the page")
        if page.get("inLanguage") != lang:
            fail(f"{rel}: WebPage inLanguage {page.get('inLanguage')!r}")
        require_image_object(rel, page.get("primaryImageOfPage"), "primary image")
    crumbs = nodes_of(graphs, "BreadcrumbList")
    if crumbs:
        items = crumbs[0].get("itemListElement") or []
        if lang == build.DEFAULT and len(items) != 1:
            fail(f"{rel}: English homepage breadcrumb should be the page itself")
        if lang != build.DEFAULT and len(items) != 2:
            fail(f"{rel}: language homepage breadcrumb should be site root plus this language")
        for item in items:
            if not abs_site(item.get("item")) or not str(item.get("item")).endswith("/"):
                fail(f"{rel}: breadcrumb item is not a trailing-slash URL")
    faqs = nodes_of(graphs, "FAQPage")
    visible = [(q["q"], q["a"]) for q in t["faq"]["items"]]
    got = []
    for faq in faqs:
        for q in faq.get("mainEntity") or []:
            ans = (q.get("acceptedAnswer") or {}).get("text")
            got.append((q.get("name"), ans))
    if got != visible:
        fail(f"{rel}: FAQPage does not match the visible questions")
    shown = visible_plain(text)
    for q, a in visible:
        if q not in shown or a not in shown:
            fail(f"{rel}: FAQ text is not visible on the page ({q[:40]})")
    if nodes_of(graphs, "AggregateRating") or nodes_of(graphs, "Review"):
        fail(f"{rel}: fabricated rating or review")


def check_blog_index(rel, text, graphs, lang, posts):
    canon = check_links(rel, text, "blog-index")
    url = f"{build.page_url(lang)}blog/"
    if canon != url:
        fail(f"{rel}: canonical {canon} != {url}")
    for typ in ("CollectionPage", "ItemList", "Organization", "WebSite", "BreadcrumbList"):
        if not nodes_of(graphs, typ):
            fail(f"{rel}: missing {typ}")
    org = next(iter(nodes_of(graphs, "Organization")), None)
    if org:
        org_ok(rel, org, "Organization", inline_logo=True)
    site_node = next(iter(nodes_of(graphs, "WebSite")), None)
    if site_node:
        need(rel, site_node, ["@id", "name", "url", "inLanguage", "description", "publisher"], "WebSite")
        if site_node.get("url") != build.page_url(lang):
            fail(f"{rel}: WebSite url {site_node.get('url')}")
    lists = nodes_of(graphs, "ItemList")
    if lists:
        items = lists[0].get("itemListElement") or []
        if lists[0].get("numberOfItems") != len(posts) or len(items) != len(posts):
            fail(f"{rel}: ItemList has {len(items)} items, blog has {len(posts)} posts")
        for i, (item, post) in enumerate(zip(items, posts), 1):
            post_url = f"{url}{post['path']}/"
            if item.get("position") != i or item.get("url") != post_url:
                fail(f"{rel}: ItemList position {i} URL mismatch")
                break
            posting = item.get("item") or {}
            if posting.get("headline") != post["title"] or posting.get("datePublished") != post["date"].isoformat():
                fail(f"{rel}: ItemList post {i} does not match the source")
                break
    crumbs = nodes_of(graphs, "BreadcrumbList")
    if crumbs and len(crumbs[0].get("itemListElement") or []) < 2:
        fail(f"{rel}: blog index breadcrumb needs the home page and the blog")


def check_post(rel, text, graphs, post):
    canon = check_links(rel, text, "post")
    url = f"{build.page_url(post['lang'])}blog/{post['path']}/"
    if canon != url:
        fail(f"{rel}: canonical {canon} != {url}")
    for typ in ("BlogPosting", "WebPage", "Organization", "WebSite", "BreadcrumbList"):
        if not nodes_of(graphs, typ):
            fail(f"{rel}: missing {typ}")
    posting = next((n for n in nodes_of(graphs, "BlogPosting") if str(n.get("@id", "")).endswith("#post")), None)
    if not posting:
        fail(f"{rel}: no BlogPosting @id")
        return
    need(rel, posting, ["@id", "headline", "description", "image", "datePublished", "dateModified",
                        "author", "publisher", "mainEntityOfPage", "inLanguage", "wordCount"], "BlogPosting")
    if posting.get("headline") != post["title"] or posting.get("description") != post["description"]:
        fail(f"{rel}: headline/description does not match the post")
    if posting.get("datePublished") != post["date"].isoformat() or posting.get("dateModified") != post["updated"].isoformat():
        fail(f"{rel}: dates do not match the post")
    for field in ("datePublished", "dateModified"):
        if not ISO_DATE.match(str(posting.get(field, ""))):
            fail(f"{rel}: {field} is not ISO-8601")
    if posting.get("inLanguage") != post["lang"]:
        fail(f"{rel}: inLanguage {posting.get('inLanguage')!r}")
    words = len(blog.plain(post["body"]).split())
    if posting.get("wordCount") != words:
        fail(f"{rel}: wordCount {posting.get('wordCount')} != {words}")
    section = (post.get("category") or "").replace("-", " ").strip()
    if section and posting.get("articleSection") != section:
        fail(f"{rel}: articleSection missing for category {post.get('category')!r}")
    if not section and "articleSection" in posting:
        fail(f"{rel}: articleSection set without a category")
    keyword = post.get("trend_keyword") or ""
    if keyword and posting.get("keywords") != keyword:
        fail(f"{rel}: keywords do not match trend_keyword")
    if not keyword and "keywords" in posting:
        fail(f"{rel}: keywords set without a trend keyword")
    image = posting.get("image")
    images = image if isinstance(image, list) else [image]
    if not images:
        fail(f"{rel}: image missing")
    for img in images:
        require_image_object(rel, img, "article image")
        if isinstance(img, dict) and (img.get("width") or 0) < 696:
            fail(f"{rel}: article image is under Google's 696px guidance")
    person_ok(rel, posting.get("author"), "author")
    pub = posting.get("publisher")
    org_ok(rel, pub, "publisher", inline_logo=True)
    main = posting.get("mainEntityOfPage")
    if not isinstance(main, dict) or main.get("@type") != "WebPage" or not main.get("@id"):
        fail(f"{rel}: mainEntityOfPage is not a WebPage with @id")
    page = next((n for n in nodes_of(graphs, "WebPage") if n.get("@type") == "WebPage"), None)
    if page:
        need(rel, page, ["@id", "url", "name", "description", "inLanguage", "isPartOf",
                         "breadcrumb", "mainEntity"], "WebPage")
        if page.get("url") != url:
            fail(f"{rel}: WebPage url {page.get('url')}")
        require_image_object(rel, page.get("primaryImageOfPage"), "primary image")
    crumbs = nodes_of(graphs, "BreadcrumbList")
    if not crumbs or len(crumbs[0].get("itemListElement") or []) < 3:
        fail(f"{rel}: post breadcrumb should be home, blog, article")
    visible_faq = blog.faq_pairs(post["body"])
    faqs = nodes_of(graphs, "FAQPage")
    shown = visible_plain(text)
    bare = without_ld(text)
    h2s = [html.unescape(re.sub(r"<[^>]+>", "", h)).casefold()
           for h in re.findall(r"<h2>(.*?)</h2>", bare, re.S)]
    if any(h in FAQ_TITLES for h in h2s):
        if not faqs:
            fail(f"{rel}: visible FAQ heading without FAQPage")
        got = [(q.get("name"), (q.get("acceptedAnswer") or {}).get("text"))
               for faq in faqs for q in faq.get("mainEntity") or []]
        if got != visible_faq:
            fail(f"{rel}: FAQPage does not match the visible Q&A ({len(got)} vs {len(visible_faq)})")
        for q, a in visible_faq:
            if q not in shown or a not in shown:
                fail(f"{rel}: FAQ answer is not visible ({q[:40]})")
    elif faqs:
        fail(f"{rel}: FAQPage without a visible FAQ section")
    if nodes_of(graphs, "AggregateRating") or nodes_of(graphs, "Review"):
        fail(f"{rel}: fabricated rating or review")


def check_other(rel, text, graphs):
    check_links(rel, text, "other")
    for typ in ("WebPage", "Organization", "BreadcrumbList"):
        if not nodes_of(graphs, typ):
            fail(f"{rel}: static page missing {typ}")


def check_sitemap():
    for name in ("sitemap.xml", "robots.txt"):
        if not os.path.isfile(name):
            fail(f"missing {name}")
            continue
        text = open(name, encoding="utf-8").read()
        if "index.html" in text:
            fail(f"{name} contains index.html")
    if os.path.isfile("sitemap.xml"):
        locs = re.findall(r"<loc>(.*?)</loc>", open("sitemap.xml", encoding="utf-8").read())
        homes = {build.page_url(l) for l in build.LANGS}
        if not homes <= set(locs):
            fail(f"sitemap is missing homepages: {sorted(homes - set(locs))[:5]}")
        for loc in locs:
            if not loc.startswith(f"{SITE}/") or not loc.endswith("/"):
                fail(f"sitemap loc is not a trailing-slash URL ({loc})")


def main():
    files = html_files()
    pages = []
    for rel in files:
        text = open(rel, encoding="utf-8").read()
        if "<html" not in text.lower():
            continue
        pages.append((rel, text))
    if not pages:
        fail("no HTML pages found")
    loaded = blog.load(build.LANGS)
    post_files = {}
    index_posts = {}
    for lang, entry in loaded.items():
        index_posts[f"{'' if lang == build.DEFAULT else lang + '/'}blog/index.html"] = (lang, entry["posts"])
        for post in entry["posts"]:
            rel = f"{'' if lang == build.DEFAULT else lang + '/'}blog/{post['path']}/index.html"
            post_files[rel] = post
    seen_home, seen_index, seen_post = set(), set(), set()
    for rel, text in pages:
        kind = classify(rel)
        graphs = load_graph(rel, text)
        if kind == "home":
            lang = "en" if rel == "index.html" else rel.split("/")[0]
            if lang not in build.LANGS:
                fail(f"{rel}: unknown language homepage")
                continue
            check_home(rel, text, graphs, lang)
            seen_home.add(lang)
        elif kind == "blog-index":
            if rel not in index_posts:
                fail(f"{rel}: blog index without source posts")
                continue
            lang, posts = index_posts[rel]
            check_blog_index(rel, text, graphs, lang, posts)
            seen_index.add(rel)
        elif kind == "post":
            post = post_files.get(rel)
            if not post:
                fail(f"{rel}: blog post HTML without a published source")
                continue
            check_post(rel, text, graphs, post)
            seen_post.add(rel)
        else:
            check_other(rel, text, graphs)
    for lang in build.LANGS:
        if lang not in seen_home and build.load(lang):
            fail(f"missing homepage for {lang}")
    for rel in index_posts:
        if rel not in seen_index:
            fail(f"missing blog index {rel}")
    for rel in post_files:
        if rel not in seen_post:
            fail(f"missing blog post {rel}")
    check_sitemap()
    print(f"checked {len(pages)} HTML pages: {len(seen_home)} homepages, "
          f"{len(seen_index)} blog indexes, {len(seen_post)} posts")
    if errors:
        print(f"{len(errors)} problems")
        for msg in errors[:80]:
            print(" -", msg)
        if len(errors) > 80:
            print(f" ... {len(errors) - 80} more")
        return 1
    print("JSON-LD OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
