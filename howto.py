"""How-to pages: one task, steps, FAQ, and a link back to the app.

Source files live in howto/<slug>/<lang>.md with the same front matter as blog posts.
Turkish pages are written under /tr/nasil/<slug>/. English pages under /how-to/<slug>/.
"""
import html, json, os, re

import blog

ROOT = "howto"
esc = lambda s: html.escape(s, quote=True)


def parse(path):
    raw = open(path, encoding="utf-8").read()
    meta, body = {}, raw
    if raw.startswith("---"):
        _, fm, body = raw.split("---", 2)
        for line in fm.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta, body.strip()


def pages():
    found = []
    if not os.path.isdir(ROOT):
        return found
    for slug in sorted(os.listdir(ROOT)):
        folder = os.path.join(ROOT, slug)
        if not os.path.isdir(folder):
            continue
        for lang in ("tr", "en"):
            path = os.path.join(folder, f"{lang}.md")
            if os.path.isfile(path):
                meta, body = parse(path)
                found.append({"slug": slug, "lang": lang, "meta": meta, "body": body})
    return found


def url_path(page):
    if page["lang"] == "tr":
        return f"tr/nasil/{page['meta'].get('slug', page['slug'])}/"
    return f"how-to/{page['meta'].get('slug', page['slug'])}/"


def render(site, page, pages_by_key):
    lang = page["lang"]
    meta, body = page["meta"], page["body"]
    path = url_path(page)
    canonical = site["site_url"].rstrip("/") + "/" + path
    up = "../../../" if lang == "tr" else "../../"
    home = "/tr/" if lang == "tr" else "/"
    about = "https://dortkol.app/tr/about/" if lang == "tr" else "https://dortkol.app/about/"
    other = None
    twin = pages_by_key.get((page["slug"], "en" if lang == "tr" else "tr"))
    alts = [f'<link rel="alternate" hreflang="{lang}" href="{canonical}">']
    if twin:
        twin_url = site["site_url"].rstrip("/") + "/" + url_path(twin)
        alts.append(f'<link rel="alternate" hreflang="{twin["lang"]}" href="{twin_url}">')
        alts.append(f'<link rel="alternate" hreflang="x-default" href="{site["site_url"].rstrip("/") + "/" + url_path(twin if twin["lang"]=="en" else page)}">')
    else:
        alts.append(f'<link rel="alternate" hreflang="x-default" href="{canonical}">')
    shot = ""
    if meta.get("shot"):
        shot_lang = "tr" if os.path.isfile(f"assets/screens/tr/{meta['shot']}.webp") else "en"
        shot_path = f"assets/screens/{shot_lang}/{meta['shot']}.webp"
        if os.path.isfile(shot_path):
            shot = (f'<figure class="howto-shot"><img src="{up}{shot_path}" width="430" height="840" '
                    f'alt="{esc(meta.get("shot_alt", meta["title"]))}"></figure>')
    stores = []
    ios = (site.get("store") or {}).get("ios") or ""
    android = (site.get("store") or {}).get("android") or ""
    live = (site.get("seo") or {}).get("store_live", True)
    if live and ios:
        stores.append(f'<a href="{esc(ios)}">App Store</a>')
    if android:
        stores.append(f'<a href="{esc(android)}">Google Play</a>')
    if stores:
        store_html = "<p>" + " · ".join(stores) + "</p>"
    elif site["app_name"] == "Lora AI":
        store_html = ("<p>Lora AI şu an App Store’da listelenmiyor. Bu sayfa mağaza bağlantısı vermez.</p>"
                      if lang == "tr" else
                      "<p>Lora AI is not on the App Store. This page describes the app and does not link to a store listing.</p>")
    else:
        store_html = ""
    related = ""
    if meta.get("related"):
        links = []
        for item in meta["related"].split(","):
            item = item.strip()
            if item:
                href, label = item.split("|", 1)
                links.append(f'<li><a href="{esc(href)}">{esc(label)}</a></li>')
        related = "<h2>" + ("İlgili yazılar" if lang == "tr" else "Related posts") + "</h2><ul>" + "".join(links) + "</ul>"
    date = meta.get("date", "2027-01-02")
    byline = "Yayımlanma" if lang == "tr" else "Published"
    site_url = site["site_url"].rstrip("/")
    org_id = site_url + "/#org"
    logo = site_url + "/assets/app-icon.png"
    home_url = site_url + ("/tr/" if lang == "tr" else "/")
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Organization", "@id": org_id, "name": site["app_name"], "url": site_url + "/",
             "logo": {"@type": "ImageObject", "url": logo, "width": 1024, "height": 1024},
             "founder": {"@type": "Person", "name": "Fatih Selim Dörtkol", "url": "https://dortkol.app/about/"}},
            {"@type": "WebSite", "@id": site_url + "/#website", "name": site["app_name"], "url": site_url + "/",
             "publisher": {"@id": org_id}},
            {"@type": "WebPage", "@id": canonical + "#webpage", "url": canonical, "name": meta["title"],
             "description": meta["description"], "inLanguage": lang,
             "datePublished": date, "dateModified": meta.get("updated", date),
             "author": {"@type": "Person", "@id": "https://dortkol.app/#person",
                        "name": "Fatih Selim Dörtkol", "url": "https://dortkol.app/about/"},
             "publisher": {"@id": org_id}, "isPartOf": {"@id": site_url + "/#website"}},
            {"@type": "BreadcrumbList", "@id": canonical + "#breadcrumb", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": site["app_name"], "item": home_url},
                {"@type": "ListItem", "position": 2, "name": meta["title"], "item": canonical},
            ]},
        ],
    }
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(meta["title"])} — {esc(site["app_name"])}</title>
<meta name="description" content="{esc(meta["description"])}">
<link rel="canonical" href="{canonical}">
{"".join(alts)}
<link rel="stylesheet" href="{up}styles.css">
<link rel="stylesheet" href="{up}blog.css">
<link rel="icon" type="image/png" href="{up}assets/favicon-64.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body class="blog-page">
<nav class="global-nav" aria-label="Site"><div class="gn-inner">
<a href="{home}" class="gn-brand">{esc(site["app_name"])}</a>
<a href="{home}blog/" class="gn-blog">Blog</a>
</div></nav>
<main class="blog-main">
<article class="post">
<header class="post-head">
<p class="post-date"><time datetime="{date}">{date}</time></p>
<p class="post-byline"><a href="{about}" rel="author">Fatih Selim Dörtkol</a></p>
<h1>{esc(meta["title"])}</h1>
<p class="post-lead">{esc(meta["description"])}</p>
</header>
{shot}
<div class="prose">{blog.markdown(body)}{related}{store_html}
<p><a href="{home}">{esc(site["app_name"])}</a></p>
</div>
</article>
</main>
</body>
</html>
"""


def build(site):
    items = pages()
    by_key = {(p["slug"], p["lang"]): p for p in items}
    urls = []
    for page in items:
        path = url_path(page)
        os.makedirs(path, exist_ok=True)
        open(path + "index.html", "w", encoding="utf-8").write(render(site, page, by_key))
        urls.append(site["site_url"].rstrip("/") + "/" + path)
    if urls and os.path.isfile("sitemap.xml"):
        xml = open("sitemap.xml", encoding="utf-8").read()
        extra = "".join(f"<url><loc>{u}</loc><lastmod>2027-01-02</lastmod></url>\n" for u in urls)
        xml = xml.replace("</urlset>", extra + "</urlset>")
        open("sitemap.xml", "w", encoding="utf-8").write(xml)
    print(f"howto: {len(urls)} pages")
    return urls
