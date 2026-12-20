"""Blog for the static site: posts written as Markdown, one file per language.

  posts/blog.json          per language: the blog's title and description.
                           A language gets a blog only if it is listed here.
  posts/<slug>/<lang>.md   one post in one language. Front matter:
                             ---
                             title: ...
                             description: ...      (one or two sentences)
                             date: 2026-12-20
                             updated: 2026-12-21   (optional)
                             slug: address-in-this-language   (optional; default: folder name)
                             draft: true           (optional; not published)
                             ---
                           then the text in Markdown (## and ### headings,
                           paragraphs, - and 1. lists, > quotes, **bold**,
                           *italic*, [links](https://...), `code`).

Output, made by build.py: blog/ (English) and <lang>/blog/ with an index page,
one folder per post and feed.xml (RSS), plus sitemap.xml and robots.txt for the
whole site. A post dated in the future is published by the first build on or
after its date. This file is the same in every Dörtkol site: change it in one
and copy it to the others.
"""
import datetime, html, json, os, re, shutil

POSTS = "posts"

UI = {
    "en": {"blog": "Blog", "home": "Home", "published": "Published", "updated": "Updated",
           "more": "More posts", "read": "Read", "language": "Language", "empty": "No posts yet.",
           "rights": "All rights reserved."},
    "tr": {"blog": "Blog", "home": "Ana sayfa", "published": "Yayımlanma", "updated": "Güncelleme",
           "more": "Diğer yazılar", "read": "Oku", "language": "Dil", "empty": "Henüz yazı yok.",
           "rights": "Tüm hakları saklıdır."},
}
MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
    "tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
           "Eylül", "Ekim", "Kasım", "Aralık"],
}


def esc(s):
    return html.escape(str(s), quote=True)


def ui(lang):
    return UI.get(lang, UI["en"])


def nice_date(d, lang):
    m = MONTHS.get(lang)
    if lang == "en":
        return f"{m[d.month - 1]} {d.day}, {d.year}"
    if m:
        return f"{d.day} {m[d.month - 1]} {d.year}"
    return d.isoformat()


# ---------- Markdown (the small subset posts use) ----------

def inline(s):
    s = esc(s)
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"
    s = re.sub(r"`([^`]+)`", keep, s)

    def link(m):
        text, href = m.group(1), m.group(2)
        if not re.match(r"(https?://|/|#|\.\./|[\w-]+/)", href):
            return text  # refuse javascript: and other schemes
        ext = href.startswith("http")
        return f'<a href="{href}"{" rel=\"noopener\"" if ext else ""}>{text}</a>'
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", s)


def markdown(text):
    out, para, items, kind, quote = [], [], [], None, []

    def flush():
        nonlocal para, items, kind, quote
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
        if items:
            out.append(f"<{kind}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{kind}>")
        if quote:
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
        para, items, kind, quote = [], [], None, []

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        h = re.match(r"(#{2,4})\s+(.*)", line)
        ul = re.match(r"[-*]\s+(.*)", line)
        ol = re.match(r"\d+[.)]\s+(.*)", line)
        if h:
            flush()
            n = len(h.group(1))
            out.append(f"<h{n}>{inline(h.group(2))}</h{n}>")
        elif ul or ol:
            want = "ul" if ul else "ol"
            if para or quote or (kind and kind != want):
                flush()
            kind = want
            items.append((ul or ol).group(1))
        elif line.startswith(">"):
            if para or items:
                flush()
            quote.append(line.lstrip("> ").strip())
        elif items and raw[:1] in " \t":
            items[-1] += " " + line  # continuation of a list item
        else:
            if items or quote:
                flush()
            para.append(line)
    flush()
    return "\n".join(out)


def plain(text):
    """Markdown to plain text, for the feed and word counts."""
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"[#*`>]", "", t)


# ---------- Loading ----------

def front(path):
    raw = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        raise ValueError(f"{path}: front matter (--- ... ---) is missing")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    for k in ("title", "description", "date"):
        if not meta.get(k):
            raise ValueError(f"{path}: '{k}' is missing")
    meta["date"] = datetime.date.fromisoformat(meta["date"])
    meta["updated"] = datetime.date.fromisoformat(meta["updated"]) if meta.get("updated") else meta["date"]
    meta["draft"] = meta.get("draft", "").lower() in ("true", "yes", "1")
    meta["slug_url"] = meta.pop("slug", "")
    if meta["slug_url"] and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", meta["slug_url"]):
        raise ValueError(f"{path}: slug may use only a-z, 0-9 and -")
    meta["body"] = m.group(2).strip()
    return meta


_cache = {}


def load(langs):
    """{lang: {"info": {...}, "posts": [post, ...] newest first}} for languages with a blog."""
    if "blog" in _cache:
        return _cache["blog"]
    blog = {}
    info_path = os.path.join(POSTS, "blog.json")
    if os.path.exists(info_path):
        info = json.load(open(info_path, encoding="utf-8"))
        today = datetime.date.today()
        for lang in langs:
            if lang not in info:
                continue
            posts = []
            for slug in sorted(os.listdir(POSTS)):
                p = os.path.join(POSTS, slug, f"{lang}.md")
                if not os.path.isfile(p):
                    continue
                if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
                    raise ValueError(f"{slug}: a post folder name may use only a-z, 0-9 and -")
                post = front(p)
                if post["draft"] or post["date"] > today:
                    continue
                post["slug"], post["lang"] = slug, lang  # slug: the folder, same in every language
                post["path"] = post.get("slug_url") or slug   # address in this language
                posts.append(post)
            paths = [p["path"] for p in posts]
            if len(paths) != len(set(paths)):
                raise ValueError(f"{lang}: two posts have the same address")
            if posts:
                posts.sort(key=lambda x: (x["date"], x["slug"]), reverse=True)
                blog[lang] = {"info": info[lang], "posts": posts}
    _cache["blog"] = blog
    return blog


def langs(all_langs):
    """Languages that have a blog, for the home page's Blog link."""
    return set(load(all_langs))


# ---------- Pages ----------

def base(cfg, lang):
    return "" if lang == cfg["default"] else f"{lang}/"


def abs_url(cfg, path):
    return f'{cfg["site_url"]}/{path}'


def shell(cfg, lang, depth, title, description, canonical, alternates, crumbs, body, ld, options, feed, kind):
    """The page around a blog index or post. depth = folders below the site root."""
    up = "../" * depth
    u = ui(lang)
    home = up + ("index.html" if lang == cfg["default"] else f"{lang}/index.html")
    blog_home = up + base(cfg, lang) + "blog/"
    cta = cfg["cta"].get(lang) or cfg["cta"].get("en")
    icon = f'<img src="{up}{cfg["icon"]}" width="28" height="28" alt="" class="sn-icon">' if cfg.get("icon") else ""
    langs_opts = "".join(
        f'<option value="{href}" data-lang="{l}"{" selected" if l == lang else ""}>{esc(cfg["langs"][l])}</option>'
        for l, href in options)
    lang_menu = ""
    if len(options) > 1:
        lang_menu = (f'<label class="lang-select"><span class="sr-only">{esc(u["language"])}</span>'
                     '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.5" d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 0c2.5 2.4 3.8 5.4 3.8 9s-1.3 6.6-3.8 9m0-18C9.5 5.4 8.2 8.4 8.2 12s1.3 6.6 3.8 9M3.5 9h17M3.5 15h17"/></svg>'
                     f'<select id="langSelect" aria-label="{esc(u["language"])}">{langs_opts}</select></label>')
    sep = "‹" if lang in cfg["rtl"] else "›"
    trail = f' <span aria-hidden="true">{sep}</span> '.join(
        f'<a href="{href}">{esc(name)}</a>' if href else f'<span aria-current="page">{esc(name)}</span>'
        for name, href in crumbs)
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{"rtl" if lang in cfg["rtl"] else "ltr"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
{alternates}<meta property="og:type" content="{kind}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="{og_locale(cfg, lang)}">
{f'<meta property="og:image" content="{abs_url(cfg, cfg["og_image"])}">' + chr(10) if cfg.get("og_image") else ""}<link rel="alternate" type="application/rss+xml" title="{esc(cfg["brand"])} {esc(u["blog"])}" href="{feed}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}styles.css">
<link rel="stylesheet" href="{up}blog.css">
<link rel="icon" href="{up}{cfg["favicon"]}">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False)}</script>
</head>
<body class="blog-page">
<nav class="global-nav" aria-label="{esc(cfg["nav_label"].get(lang) or cfg["nav_label"]["en"])}">
  <div class="gn-inner">
    <a href="{home}" class="gn-brand">{esc(cfg["brand"])}</a>
    <a href="{blog_home}">{esc(u["blog"])}</a>
  </div>
</nav>

<div class="sub-nav">
  <div class="sn-inner">
    <a href="{home}" class="sn-title">{icon}{esc(cfg["name"])}</a>
    <a href="{home}#{cfg["cta_anchor"]}" class="pill pill-sm">{esc(cta)}</a>
  </div>
</div>

<main class="blog-main">
<nav class="crumbs" aria-label="Breadcrumb">{trail}</nav>
{body}
</main>

<footer class="footer">
  <div class="footer-inner">
    <div class="footer-bottom">
      <p class="copyright">Copyright © <span id="year"></span> {esc(cfg["owner"])}. {esc(u["rights"])}</p>
      {lang_menu}
    </div>
  </div>
</footer>
<script src="{up}blog.js"></script>
</body>
</html>
"""


def og_locale(cfg, lang):
    return cfg.get("og_locale", {}).get(lang) or {"en": "en_US", "tr": "tr_TR"}.get(lang) or lang.replace("-", "_")


def alt_pairs(cfg, hrefs):
    """hrefs: {lang: absolute url} of the same page in each language -> [(hreflang, url)], x-default last."""
    hl = cfg.get("hreflang") or (lambda l: l)
    xd = hrefs.get(cfg["default"]) or next(iter(hrefs.values()))
    return [(hl(l), h) for l, h in hrefs.items()] + [("x-default", xd)]


def alternates_for(cfg, hrefs):
    return "".join(f'<link rel="alternate" hreflang="{l}" href="{h}">\n' for l, h in alt_pairs(cfg, hrefs))


def org_id(cfg):
    return cfg.get("org_id") or f'{cfg["site_url"]}/#org'


def org_nodes(cfg):
    """The publisher nodes every blog page carries (a site can pass its own in cfg["graph_nodes"])."""
    if cfg.get("graph_nodes"):
        return list(cfg["graph_nodes"])
    o = {"@type": "Organization", "@id": org_id(cfg), "name": cfg["owner"], "url": f'{cfg["site_url"]}/'}
    if cfg.get("logo"):
        o["logo"] = abs_url(cfg, cfg["logo"])
    return [o]


def crumbs_ld(items, id_):
    return {"@type": "BreadcrumbList", "@id": id_, "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def index_page(cfg, blog, lang):
    b = blog[lang]
    u, info, posts = ui(lang), b["info"], b["posts"]
    depth = 1 if lang == cfg["default"] else 2
    path = f"{base(cfg, lang)}blog/"
    canonical = abs_url(cfg, path)
    home_url = abs_url(cfg, base(cfg, lang))
    hrefs = {l: abs_url(cfg, f"{base(cfg, l)}blog/") for l in blog}
    rows = "".join(
        f'<li><a class="post-row" href="{p["path"]}/"><time datetime="{p["date"].isoformat()}">{nice_date(p["date"], lang)}</time>'
        f'<h2>{esc(p["title"])}</h2><p>{esc(p["description"])}</p></a></li>'
        for p in posts)
    body = (f'<header class="blog-head"><h1>{esc(info["title"])}</h1><p class="blog-lead">{esc(info["description"])}</p></header>'
            f'<ol class="post-list">{rows}</ol>')
    ld = [
        {"@type": "CollectionPage", "@id": f"{canonical}#webpage", "url": canonical, "name": info["title"],
         "description": info["description"], "inLanguage": lang, "publisher": {"@id": org_id(cfg)},
         "breadcrumb": {"@id": f"{canonical}#breadcrumb"},
         "mainEntity": {"@type": "Blog", "@id": f"{canonical}#blog", "name": info["title"],
                        "description": info["description"], "url": canonical, "inLanguage": lang,
                        "publisher": {"@id": org_id(cfg)},
                        "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "name": p["title"],
                                      "url": f"{canonical}{p['path']}/", "datePublished": p["date"].isoformat()}
                                     for p in posts]}},
        *org_nodes(cfg),
        crumbs_ld([(cfg["name"], home_url), (u["blog"], canonical)], f"{canonical}#breadcrumb"),
    ]
    up = "../" * depth
    options = [(l, up + f"{base(cfg, l)}blog/") for l in cfg["langs"] if l in blog]
    return shell(cfg, lang, depth, f'{info["title"]} — {cfg["name"]}', info["description"], canonical,
                 alternates_for(cfg, hrefs), [(cfg["name"], up + ("index.html" if lang == cfg["default"] else f"{lang}/index.html")), (u["blog"], None)],
                 body, ld, options, "feed.xml", "website")


def post_page(cfg, blog, post):
    lang, slug = post["lang"], post["slug"]
    u = ui(lang)
    depth = 2 if lang == cfg["default"] else 3
    up = "../" * depth
    blog_url = abs_url(cfg, f"{base(cfg, lang)}blog/")
    canonical = f"{blog_url}{post['path']}/"
    same = {l: next((p for p in blog[l]["posts"] if p["slug"] == slug), None) for l in blog}
    same = {l: p for l, p in same.items() if p}
    hrefs = {l: abs_url(cfg, f"{base(cfg, l)}blog/{p['path']}/") for l, p in same.items()}
    others = [p for p in blog[lang]["posts"] if p["slug"] != slug][:3]
    more = ""
    if others:
        more = (f'<aside class="more-posts"><h2>{esc(u["more"])}</h2><ul>' + "".join(
            f'<li><a href="../{p["path"]}/">{esc(p["title"])}</a><time datetime="{p["date"].isoformat()}">{nice_date(p["date"], lang)}</time></li>'
            for p in others) + "</ul></aside>")
    when = f'<time datetime="{post["date"].isoformat()}">{nice_date(post["date"], lang)}</time>'
    if post["updated"] > post["date"]:
        when += f' · {esc(u["updated"])}: <time datetime="{post["updated"].isoformat()}">{nice_date(post["updated"], lang)}</time>'
    cta = cfg["cta"].get(lang) or cfg["cta"].get("en")
    home = up + ("index.html" if lang == cfg["default"] else f"{lang}/index.html")
    icon = f'<img src="{up}{cfg["icon"]}" width="56" height="56" alt="">' if cfg.get("icon") else ""
    body = (f'<article class="post"><header class="post-head"><p class="post-date">{when}</p>'
            f'<h1>{esc(post["title"])}</h1><p class="post-lead">{esc(post["description"])}</p></header>'
            f'<div class="prose">{markdown(post["body"])}</div></article>'
            f'<div class="post-cta">{icon}<p><strong>{esc(cfg["name"])}</strong></p>'
            f'<a class="pill" href="{home}#{cfg["cta_anchor"]}">{esc(cta)}</a></div>{more}')
    words = len(plain(post["body"]).split())
    article = {
        "@type": "BlogPosting", "@id": f"{canonical}#post", "headline": post["title"], "name": post["title"],
        "description": post["description"], "url": canonical, "mainEntityOfPage": {"@id": f"{canonical}#webpage"},
        "datePublished": post["date"].isoformat(), "dateModified": post["updated"].isoformat(),
        "inLanguage": lang, "wordCount": words, "author": cfg.get("author") or {"@id": org_id(cfg)},
        "publisher": {"@id": org_id(cfg)},
    }
    if cfg.get("og_image"):
        article["image"] = abs_url(cfg, cfg["og_image"])
    webpage = {"@type": "WebPage", "@id": f"{canonical}#webpage", "url": canonical, "name": post["title"],
               "description": post["description"], "inLanguage": lang,
               "breadcrumb": {"@id": f"{canonical}#breadcrumb"}, "mainEntity": article}
    ld = [webpage, *org_nodes(cfg), crumbs_ld([(cfg["name"], abs_url(cfg, base(cfg, lang))),
                                               (u["blog"], blog_url), (post["title"], canonical)],
                                              f"{canonical}#breadcrumb")]
    options = [(l, up + f"{base(cfg, l)}blog/{same[l]['path']}/") for l in cfg["langs"] if l in same]
    return shell(cfg, lang, depth, f'{post["title"]} — {cfg["name"]}', post["description"], canonical,
                 alternates_for(cfg, hrefs), [(cfg["name"], home), (u["blog"], "../"), (post["title"], None)],
                 body, ld, options, "../feed.xml", "article")


def feed(cfg, blog, lang):
    b = blog[lang]
    url = abs_url(cfg, f"{base(cfg, lang)}blog/")
    items = "".join(
        f"<item><title>{esc(p['title'])}</title><link>{url}{p['path']}/</link><guid>{url}{p['path']}/</guid>"
        f"<pubDate>{datetime.datetime.combine(p['date'], datetime.time(9)).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>"
        f"<description>{esc(p['description'])}</description></item>"
        for p in b["posts"])
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            f'<title>{esc(b["info"]["title"])}</title><link>{url}</link>'
            f'<description>{esc(b["info"]["description"])}</description><language>{lang}</language>'
            f"{items}</channel></rss>\n")


def entries(cfg, blog):
    """Every blog page: [(url, lastmod date, [(hreflang, url)])], for a sitemap."""
    out = []
    idx = {l: abs_url(cfg, f"{base(cfg, l)}blog/") for l in cfg["langs"] if l in blog}
    out += [(idx[l], blog[l]["posts"][0]["updated"], alt_pairs(cfg, idx)) for l in idx]
    slugs = sorted({p["slug"] for b in blog.values() for p in b["posts"]})
    for slug in slugs:
        same = {l: p for l in cfg["langs"] if l in blog for p in blog[l]["posts"] if p["slug"] == slug}
        hrefs = {l: abs_url(cfg, f"{base(cfg, l)}blog/{p['path']}/") for l, p in same.items()}
        out += [(hrefs[l], same[l]["updated"], alt_pairs(cfg, hrefs)) for l in same]
    return out


def sitemap(cfg, blog, home_langs):
    homes = {l: abs_url(cfg, base(cfg, l)) for l in cfg["langs"] if l in home_langs}
    rows = [(u, None, alt_pairs(cfg, homes)) for u in homes.values()] + entries(cfg, blog)
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for url, lastmod, alts in rows:
        out.append(f"<url><loc>{url}</loc>" + (f"<lastmod>{lastmod.isoformat()}</lastmod>" if lastmod else ""))
        out += [f'<xhtml:link rel="alternate" hreflang="{l}" href="{h}"/>' for l, h in alts]
        out.append("</url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


def build(cfg, home_langs, sitemap_files=True):
    """cfg: brand, name, owner, site_url, default, langs, rtl, icon, logo, favicon, og_image,
    cta {lang: label}, cta_anchor, nav_label {lang: label}; optional hreflang (function),
    og_locale {lang: xx_XX}, org_id, graph_nodes, author. home_langs: languages with a home page.
    With sitemap_files=False the site writes its own sitemap.xml and robots.txt and adds the
    blog pages it gets back: [(url, lastmod date, [(hreflang, url)])]."""
    cfg = dict(cfg, site_url=cfg["site_url"].rstrip("/"))
    blog = load(cfg["langs"])
    for lang in cfg["langs"]:  # start clean: posts that were removed disappear
        d = f"{base(cfg, lang)}blog"
        if os.path.isdir(d):
            shutil.rmtree(d)
    count = 0
    for lang in blog:
        root = f"{base(cfg, lang)}blog"
        write(f"{root}/index.html", index_page(cfg, blog, lang))
        write(f"{root}/feed.xml", feed(cfg, blog, lang))
        for post in blog[lang]["posts"]:
            write(f"{root}/{post['path']}/index.html", post_page(cfg, blog, post))
            count += 1
    if sitemap_files:
        write("sitemap.xml", sitemap(cfg, blog, home_langs))
        write("robots.txt", f"User-agent: *\nDisallow: /posts/\n\nSitemap: {cfg['site_url']}/sitemap.xml\n")
    print(f"blog: {count} pages in {len(blog)} languages" + (f" ({', '.join(blog)})" if blog else ""))
    return entries(cfg, blog)
