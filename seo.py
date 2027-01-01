#!/usr/bin/env python3
"""Structured data and video pages for the app sites (shared file: keep it identical in every app site).

  site.json "seo"  category, os, same_as (social profiles), youtube_channel, store_live
  videos.json      the channel's videos, kept by `python3 seo.py fetch` (never edited by the build)

build.py calls head_meta() and home_ld() for each home page, org_node() for the blog's publisher,
and build_videos() after the blog: a watch page per video in its own language, a videos page per
language, video-sitemap.xml and its line in robots.txt.
"""
import datetime, html, json, os, re, shutil, struct, sys, unicodedata, urllib.request
import xml.etree.ElementTree as ET

import blog

HUB = {"@type": "Organization", "@id": "https://dortkol.app/#organization", "name": "Dörtkol Apps",
       "url": "https://dortkol.app/"}
# Named on the product site as the founder. Same Person the publisher pages already point at.
FOUNDER = {"@type": "Person", "@id": "https://dortkol.app/#person",
           "name": "Fatih Selim Dörtkol", "url": "https://dortkol.app/about/"}

UI = {
    "tr": {"videos": "Videolar", "lead": "{name} için kısa videolar: her biri bir ipucu, bir ekran, bir karar.",
           "watch": "YouTube'da izle", "more": "Diğer videolar", "all": "Tüm videolar"},
    "en": {"videos": "Videos", "lead": "Short videos about {name}: one tip, one screen, one decision each.",
           "watch": "Watch on YouTube", "more": "More videos", "all": "All videos"},
    "de": {"videos": "Videos", "lead": "Kurze Videos zu {name}: jedes ein Tipp, ein Bildschirm, eine Entscheidung.",
           "watch": "Auf YouTube ansehen", "more": "Weitere Videos", "all": "Alle Videos"},
    "fr": {"videos": "Vidéos", "lead": "Courtes vidéos sur {name} : une astuce, un écran, une décision à chaque fois.",
           "watch": "Regarder sur YouTube", "more": "Autres vidéos", "all": "Toutes les vidéos"},
}

esc = lambda s: html.escape(s, quote=True)


def conf(site):
    return site.get("seo", {})


def store_url(site):
    u = site.get("store", {}).get("ios", "")
    return u if u and conf(site).get("store_live", True) else ""


def org_id(url):
    return f"{url}/#org"


def png_size(path):
    """Width and height of a PNG in the repo, or (None, None)."""
    try:
        data = open(path, "rb").read(24)
    except OSError:
        return None, None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    return None, None


def logo_node(url):
    logo = {"@type": "ImageObject", "@id": f"{url}/#logo", "url": f"{url}/assets/app-icon.png",
            "contentUrl": f"{url}/assets/app-icon.png"}
    width, height = png_size("assets/app-icon.png")
    if width and height:
        logo["width"], logo["height"] = int(width), int(height)
    return logo


def org_node(site, url):
    same = list(conf(site).get("same_as", []))
    if store_url(site):
        same.append(store_url(site))
    if site["store"].get("android"):
        same.append(site["store"]["android"])
    o = {"@type": "Organization", "@id": org_id(url), "name": site["brand"], "url": f"{url}/",
         "logo": logo_node(url), "founder": FOUNDER, "parentOrganization": HUB}
    if same:
        o["sameAs"] = same
    return o


def website_node(site, url, langs):
    """The one WebSite entity every page points at. Same @id and fields on every page."""
    node = {"@type": "WebSite", "@id": f"{url}/#website", "name": site["brand"], "url": f"{url}/",
            "inLanguage": list(langs), "publisher": {"@id": org_id(url)}}
    try:
        node["description"] = json.load(open("i18n/en.json", encoding="utf-8"))["meta"]["description"]
    except (OSError, KeyError, json.JSONDecodeError):
        pass
    return node


def feature_list(t):
    """Feature lines from the headings and paragraphs the homepage shows."""
    items = [f"{title} {body}".strip() for title, body in t["s1"]["steps"]]
    items.append(f"{t['s2']['h']} {t['s2']['p']}".strip())
    items.append(f"{t['duo1']['h']} {t['duo1']['p']}".strip())
    items.append(f"{t['duo2']['h']} {t['duo2']['p']}".strip())
    items.extend(f"{card['h']}. {card['p']}".strip() for card in t["more"]["cards"])
    return items


def head_meta(site, url, lang, path, t):
    """Open Graph and Twitter tags with absolute URLs (crawlers ignore relative og:image)."""
    page = f"{url}/{path}"
    return (f'<meta property="og:type" content="website">\n<meta property="og:url" content="{page}">\n'
            f'<meta property="og:site_name" content="{esc(site["brand"])}">\n'
            f'<meta property="og:image" content="{url}/assets/app-icon.png">\n'
            f'<meta name="twitter:card" content="summary">\n')


def home_ld(site, url, lang, path, t, langs, shots):
    """JSON-LD for a home page. Extends the existing graph; does not add a second script.

    The homepage states that the App Store download is free, so the app node
    carries a matching Offer at price 0. No ratings or reviews.
    """
    page = f"{url}/{path}"
    s = conf(site)
    shots = list(shots)
    locale = shots[0].split("/")[2] if shots and shots[0].startswith("assets/screens/") else ""
    for name in (site.get("sections", {}).get("more", {}).get("shots") or [])[:1] + [
            site.get("sections", {}).get("duo1", {}).get("shot"),
            site.get("sections", {}).get("duo2", {}).get("shot")]:
        rel = f"assets/screens/{locale}/{name}.webp" if locale and name else ""
        if rel and rel not in shots and os.path.isfile(rel):
            shots.append(rel)
    app = {"@type": ["MobileApplication", "SoftwareApplication"], "@id": f"{page}#app", "name": site["app_name"],
           "description": t["meta"]["description"], "url": page, "inLanguage": lang,
           "image": logo_node(url), "screenshot": [f"{url}/{p}" for p in shots],
           "applicationCategory": s.get("category", "LifestyleApplication"),
           "operatingSystem": s.get("os", "iOS"), "author": FOUNDER, "publisher": {"@id": org_id(url)},
           "featureList": feature_list(t)}
    if store_url(site):
        # Free download in every storefront. Rich Results Test flags a missing priceCurrency even at
        # price 0, so the currency of the developer's home storefront (TR) is given.
        app.update(downloadUrl=store_url(site), installUrl=store_url(site), sameAs=store_url(site),
                   offers={"@type": "Offer", "price": "0", "priceCurrency": "TRY", "url": store_url(site)})
    webpage = {"@type": "WebPage", "@id": f"{page}#webpage", "url": page, "name": t["meta"]["title"],
               "description": t["meta"]["description"], "inLanguage": lang, "isPartOf": {"@id": f"{url}/#website"},
               "about": {"@id": f"{page}#app"}, "mainEntity": {"@id": f"{page}#app"},
               "primaryImageOfPage": {"@type": "ImageObject", "url": f"{url}/{shots[0]}"} if shots else None}
    nodes = [
        org_node(site, url),
        website_node(site, url, langs),
        webpage,
        app,
        # No BreadcrumbList: a home page is a root, and Google asks for at least two items.
    ]
    if t.get("faq", {}).get("items"):
        webpage["hasPart"] = {"@id": f"{page}#faq"}
        nodes.append({
            "@type": "FAQPage", "@id": f"{page}#faq", "url": page, "inLanguage": lang,
            "isPartOf": {"@id": f"{page}#webpage"},
            "mainEntity": [{"@type": "Question", "name": item["q"],
                            "acceptedAnswer": {"@type": "Answer", "text": item["a"]}}
                           for item in t["faq"]["items"]],
        })
    for n in nodes:
        for k in [k for k, v in n.items() if v is None]:
            del n[k]
    return ('<script type="application/ld+json">'
            + json.dumps({"@context": "https://schema.org", "@graph": nodes}, ensure_ascii=False) + "</script>\n")


# ---------- Videos ----------

def detect_lang(text):
    t = text.lower()
    if re.search(r"[ğışİ]|\b(ve|bir|bu|için|neden|nasıl|ile|önce|mı|mi|mu|mü)\b", t):
        return "tr"
    if re.search(r"[äß]|\b(der|die|das|und|ist|nicht|dein|deine|ich|auf|mit|wie|was|erst|zum|für)\b", t):
        return "de"
    if re.search(r"[éèêàçù]|\b(le|la|les|et|est|pour|avec|une|des|du|ton|ta)\b", t):
        return "fr"
    return "en"


def slugify(text):
    t = text.lower().translate(str.maketrans({"ı": "i", "ğ": "g", "ş": "s", "ç": "c", "ö": "o", "ü": "u",
                                              "ß": "ss", "ä": "a", "â": "a", "î": "i", "û": "u"}))
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    if len(t) > 70:
        t = t[:70].rsplit("-", 1)[0]
    return t or "video"


def clean_title(title):
    return re.sub(r"\s*#shorts\b", "", title, flags=re.I).strip()


def load_videos():
    if not os.path.exists("videos.json"):
        return []
    return json.load(open("videos.json", encoding="utf-8"))


def fetch():
    """Merge the channel's latest videos (YouTube feed: the last 15) into videos.json. Keeps older ones."""
    site = json.load(open("site.json", encoding="utf-8"))
    ch = conf(site).get("youtube_channel")
    if not ch:
        print("no youtube_channel in site.json")
        return
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
          "m": "http://search.yahoo.com/mrss/"}
    req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={ch}",
                                 headers={"User-Agent": "Mozilla/5.0"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    have = {v["id"]: v for v in load_videos()}
    added = 0
    for e in root.findall("a:entry", ns):
        vid = e.find("yt:videoId", ns).text
        g = e.find("m:group", ns)
        title = g.find("m:title", ns).text or ""
        desc = g.find("m:description", ns).text or ""
        link = e.find("a:link", ns).get("href")
        v = have.get(vid, {})
        if not v:
            added += 1
        v.update(id=vid, title=title, description=desc, published=e.find("a:published", ns).text,
                 updated=e.find("a:updated", ns).text, short="/shorts/" in link)
        v.setdefault("lang", detect_lang(title + "\n" + desc))
        have[vid] = v
    vids = sorted(have.values(), key=lambda v: v["published"], reverse=True)
    used = set()
    for v in sorted(vids, key=lambda v: v["published"]):  # slugs are fixed once given
        if "slug" not in v:
            s, n = slugify(clean_title(v["title"])), 2
            while (v["lang"], s) in used or any(o.get("slug") == s and o["lang"] == v["lang"] for o in vids):
                s = f"{slugify(clean_title(v['title']))}-{n}"
                n += 1
            v["slug"] = s
        used.add((v["lang"], v["slug"]))
    json.dump(vids, open("videos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"videos.json: {len(vids)} videos ({added} new)")


def video_langs(langs):
    return {v["lang"] for v in load_videos() if v["lang"] in langs}


def home_link(cfg, lang, depth):
    up = "../" * depth
    return (up or "./") if lang == cfg["default"] else f"{up}{lang}/"


def ui(lang):
    return UI.get(lang, UI["en"])


def desc_html(text):
    """The YouTube description as page text: bullets become a list, hashtag lines go, links work."""
    out, items = [], []

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()

    def inline(s):
        s = esc(s)
        return re.sub(r"(https?://[^\s<]+)", r'<a href="\1" rel="nofollow">\1</a>', s)

    for line in text.splitlines():
        line = line.strip()
        if not line or re.fullmatch(r"(#\S+\s*)+", line):
            flush()
            continue
        if line[:1] in "•-–*":
            items.append(inline(line[1:].strip()))
        else:
            flush()
            out.append(f"<p>{inline(line)}</p>")
    flush()
    return "".join(out)


def plain_desc(text):
    lines = [l.strip() for l in text.splitlines() if l.strip() and not re.fullmatch(r"(#\S+\s*)+", l.strip())]
    return " ".join(l.lstrip("•-–* ") for l in lines)


def summary(v, n=155):
    d = plain_desc(v["description"]) or clean_title(v["title"])
    return d if len(d) <= n else d[:n].rsplit(" ", 1)[0] + "…"


def thumb(v):
    return f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg"


def video_obj(cfg, v, url):
    return {"@type": "VideoObject", "@id": f"{url}#video", "name": clean_title(v["title"]),
            "description": plain_desc(v["description"]) or clean_title(v["title"]),
            "thumbnailUrl": [thumb(v)], "uploadDate": v["published"], "embedUrl": f"https://www.youtube.com/embed/{v['id']}",
            "url": url, "inLanguage": v["lang"], "publisher": {"@id": blog.org_id(cfg)},
            "sameAs": f"https://www.youtube.com/{'shorts/' if v.get('short') else 'watch?v='}{v['id']}",
            **({"duration": v["duration"]} if v.get("duration") else {})}  # only durations read from YouTube


def build_videos(cfg, langs):
    """Writes <lang>/videos/ and one page per video, video-sitemap.xml and its robots.txt line."""
    url = cfg["site_url"]
    for lang in langs:
        d = f"{blog.base(cfg, lang)}videos"
        if os.path.isdir(d):
            shutil.rmtree(d)
    vids = [v for v in load_videos() if v["lang"] in langs]
    by_lang = {}
    for v in vids:
        by_lang.setdefault(v["lang"], []).append(v)
    rows = []
    for lang, vs in by_lang.items():
        u, b = ui(lang), blog.base(cfg, lang)
        hub = f"{url}/{b}videos/"
        root = f"/{b}videos/"  # links start at the site root: see blog_root in blog.py
        depth = 1 if lang == cfg["default"] else 2
        up = "../" * depth
        home = home_link(cfg, lang, depth)
        cards = "".join(
            f'<li><a class="video-card" href="{root}{v["slug"]}/"><img src="{thumb(v)}" width="480" height="360" loading="lazy" alt="">'
            f'<h2>{esc(clean_title(v["title"]))}</h2><time datetime="{v["published"][:10]}">'
            f'{blog.nice_date(datetime.date.fromisoformat(v["published"][:10]), lang)}</time></a></li>' for v in vs)
        lead = u["lead"].format(name=cfg["name"])
        body = (f'<header class="blog-head"><h1>{esc(u["videos"])}</h1><p class="blog-lead">{esc(lead)}</p></header>'
                f'<ol class="video-grid">{cards}</ol>')
        ld = [{"@type": "CollectionPage", "@id": f"{hub}#webpage", "url": hub, "name": f'{u["videos"]} — {cfg["name"]}',
               "description": lead, "inLanguage": lang, "isPartOf": {"@id": blog.website_node(cfg)["@id"]},
               "publisher": {"@id": blog.org_id(cfg)},
               "breadcrumb": {"@id": f"{hub}#breadcrumb"},
               "mainEntity": {"@type": "ItemList", "@id": f"{hub}#itemlist", "itemListElement": [
                   {"@type": "ListItem", "position": i + 1, "url": f'{hub}{v["slug"]}/', "name": clean_title(v["title"])}
                   for i, v in enumerate(vs)]}},
              blog.website_node(cfg),
              *blog.org_nodes(cfg),
              blog.crumbs_ld([(cfg["name"], f"{url}/{b}"), (u["videos"], hub)], f"{hub}#breadcrumb")]
        blog.write(f"{b}videos/index.html", blog.shell(
            cfg, lang, depth, f'{u["videos"]} — {cfg["name"]}', lead, hub,
            f'<link rel="alternate" hreflang="{lang}" href="{hub}">\n', [(cfg["name"], home), (u["videos"], None)],
            body, ld, [], f"{up}{b}blog/feed.xml", "website"))
        rows.append((hub, None))
        for i, v in enumerate(vs):
            page = f'{hub}{v["slug"]}/'
            title = clean_title(v["title"])
            vdepth = depth + 1
            vup = "../" * vdepth
            vhome = home_link(cfg, lang, vdepth)
            day = datetime.date.fromisoformat(v["published"][:10])
            others = [o for o in vs if o is not v][:6]
            more = ""
            if others:
                more = (f'<aside class="more-posts"><h2>{esc(u["more"])}</h2><ul>' + "".join(
                    f'<li><a href="{root}{o["slug"]}/">{esc(clean_title(o["title"]))}</a>'
                    f'<time datetime="{o["published"][:10]}">{blog.nice_date(datetime.date.fromisoformat(o["published"][:10]), lang)}</time></li>'
                    for o in others) + f'</ul><p><a href="{root}">{esc(u["all"])} ›</a></p></aside>')
            yt = f"https://www.youtube.com/{'shorts/' if v.get('short') else 'watch?v='}{v['id']}"
            cta = cfg["cta"].get(lang) or cfg["cta"].get("en")
            body = (f'<article class="post video-post"><header class="post-head"><p class="post-date">'
                    f'<time datetime="{day.isoformat()}">{blog.nice_date(day, lang)}</time></p>'
                    f'<h1>{esc(title)}</h1></header>'
                    f'<div class="video-frame{" is-short" if v.get("short") else ""}"><iframe src="https://www.youtube-nocookie.com/embed/{v["id"]}" '
                    f'title="{esc(title)}" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
                    f'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>'
                    f'<div class="prose">{desc_html(v["description"])}<p><a href="{yt}" rel="noopener">{esc(u["watch"])} ›</a></p></div></article>'
                    f'<div class="post-cta"><img src="{vup}{cfg["icon"]}" width="56" height="56" alt=""><p><strong>{esc(cfg["name"])}</strong></p>'
                    f'<a class="pill" href="{vhome}#{cfg["cta_anchor"]}">{esc(cta)}</a></div>{more}')
            vo = video_obj(cfg, v, page)
            ld = [{"@type": "WebPage", "@id": f"{page}#webpage", "url": page, "name": title, "description": summary(v),
                   "inLanguage": lang, "isPartOf": {"@id": f"{hub}#webpage"}, "breadcrumb": {"@id": f"{page}#breadcrumb"},
                   "mainEntity": {"@id": f"{page}#video"}, "primaryImageOfPage": {"@type": "ImageObject", "url": thumb(v)}},
                  {"@type": "CollectionPage", "@id": f"{hub}#webpage", "url": hub,
                   "name": f'{u["videos"]} — {cfg["name"]}', "inLanguage": lang},
                  vo, blog.website_node(cfg), *blog.org_nodes(cfg),
                  blog.crumbs_ld([(cfg["name"], f"{url}/{b}"), (u["videos"], hub), (title, page)], f"{page}#breadcrumb")]
            blog.write(f'{b}videos/{v["slug"]}/index.html', blog.shell(
                cfg, lang, vdepth, f'{title} — {cfg["name"]}', summary(v), page,
                f'<link rel="alternate" hreflang="{lang}" href="{page}">\n',
                [(cfg["name"], vhome), (u["videos"], root), (title, None)], body, ld, [],
                f"{vup}{b}blog/feed.xml", "video.other"))
            rows.append((page, v))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">']
    for page, v in rows:
        if not v:
            out.append(f"<url><loc>{page}</loc></url>")
            continue
        out.append(f"<url><loc>{page}</loc><lastmod>{v['updated'][:10]}</lastmod><video:video>"
                   f"<video:thumbnail_loc>{thumb(v)}</video:thumbnail_loc>"
                   f"<video:title>{esc(clean_title(v['title']))}</video:title>"
                   f"<video:description>{esc((plain_desc(v['description']) or clean_title(v['title']))[:2000])}</video:description>"
                   f"<video:player_loc>https://www.youtube.com/embed/{v['id']}</video:player_loc>"
                   f"<video:publication_date>{v['published']}</video:publication_date>"
                   f"<video:family_friendly>yes</video:family_friendly></video:video></url>")
    out.append("</urlset>")
    blog.write("video-sitemap.xml", "\n".join(out) + "\n")
    robots = open("robots.txt", encoding="utf-8").read() if os.path.exists("robots.txt") else "User-agent: *\n"
    line = f"Sitemap: {url}/video-sitemap.xml"
    if vids and line not in robots:
        open("robots.txt", "w", encoding="utf-8").write(robots.rstrip("\n") + "\n" + line + "\n")
    print(f"videos: {len(vids)} pages in {len(by_lang)} languages" + (f" ({', '.join(by_lang)})" if by_lang else ""))


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        fetch()
    else:
        print("usage: python3 seo.py fetch")
