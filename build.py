#!/usr/bin/env python3
"""Builds the static site in every language.

  site.json        structure: store links, sections, which screen goes where
  i18n/<lang>.json all visible text for one language (tr.json is the source)

Output: index.html (English, x-default; redirects to the visitor's language)
and <lang>/index.html for every other language, then the blog (see blog.py)
with sitemap.xml and robots.txt. Each homepage carries one JSON-LD @graph
(Organization, WebSite, MobileApplication, WebPage, BreadcrumbList, FAQPage).
Run: python3 build.py
"""
import html, json, os, shutil, struct, sys

import blog

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

# The 49 languages, in the order shown in the language menu (by native name).
LANGS = {
    "en": "English", "tr": "Türkçe", "de": "Deutsch", "fr": "Français", "es": "Español",
    "it": "Italiano", "pt": "Português", "nl": "Nederlands", "sv": "Svenska", "da": "Dansk",
    "nb": "Norsk", "fi": "Suomi", "pl": "Polski", "cs": "Čeština", "sk": "Slovenčina",
    "hu": "Magyar", "ro": "Română", "bg": "Български", "el": "Ελληνικά", "uk": "Українська",
    "ru": "Русский", "hr": "Hrvatski", "sr": "Српски", "sl": "Slovenščina", "lt": "Lietuvių",
    "lv": "Latviešu", "et": "Eesti", "ar": "العربية", "he": "עברית", "fa": "فارسی",
    "ur": "اردو", "hi": "हिन्दी", "bn": "বাংলা", "ta": "தமிழ்", "te": "తెలుగు",
    "mr": "मराठी", "th": "ไทย", "vi": "Tiếng Việt", "id": "Bahasa Indonesia", "ms": "Bahasa Melayu",
    "fil": "Filipino", "zh-Hans": "简体中文", "zh-Hant": "繁體中文", "ja": "日本語", "ko": "한국어",
    "kk": "Қазақ тілі", "az": "Azərbaycan", "uz": "Oʻzbekcha", "sw": "Kiswahili",
}
RTL = {"ar", "he", "fa", "ur"}

# Country (ISO 3166) -> supported languages spoken there; the first is the default.
COUNTRY = {
    "TR": ["tr"], "AZ": ["az", "ru"], "DE": ["de"], "AT": ["de"], "LI": ["de"], "CH": ["de", "fr", "it"],
    "FR": ["fr"], "MC": ["fr"], "BE": ["nl", "fr", "de"], "LU": ["fr", "de"], "ES": ["es"], "AD": ["es"],
    "MX": ["es"], "AR": ["es"], "CO": ["es"], "PE": ["es"], "CL": ["es"], "VE": ["es"], "EC": ["es"],
    "GT": ["es"], "CU": ["es"], "BO": ["es"], "DO": ["es"], "HN": ["es"], "PY": ["es"], "SV": ["es"],
    "NI": ["es"], "CR": ["es"], "PA": ["es"], "UY": ["es"], "PR": ["es", "en"], "US": ["en", "es"],
    "GB": ["en"], "IE": ["en"], "AU": ["en"], "NZ": ["en"], "CA": ["en", "fr"], "ZA": ["en"],
    "IT": ["it"], "SM": ["it"], "VA": ["it"], "PT": ["pt"], "BR": ["pt"], "AO": ["pt"], "MZ": ["pt"],
    "NL": ["nl"], "SR": ["nl"], "SE": ["sv"], "FI": ["fi", "sv"], "AX": ["sv"], "DK": ["da"], "NO": ["nb"],
    "PL": ["pl"], "CZ": ["cs"], "SK": ["sk"], "HU": ["hu"], "RO": ["ro"], "MD": ["ro", "ru"],
    "BG": ["bg"], "GR": ["el"], "CY": ["el", "tr"], "UA": ["uk", "ru"], "RU": ["ru"], "BY": ["ru"],
    "KZ": ["kk", "ru"], "KG": ["ru"], "TJ": ["ru"], "TM": ["ru"], "UZ": ["uz", "ru"],
    "HR": ["hr"], "RS": ["sr"], "BA": ["hr", "sr"], "ME": ["sr"], "SI": ["sl"],
    "LT": ["lt"], "LV": ["lv", "ru"], "EE": ["et", "ru"],
    "SA": ["ar"], "AE": ["ar"], "EG": ["ar"], "IQ": ["ar"], "JO": ["ar"], "KW": ["ar"], "QA": ["ar"],
    "BH": ["ar"], "OM": ["ar"], "YE": ["ar"], "SY": ["ar"], "LB": ["ar"], "PS": ["ar"], "LY": ["ar"],
    "TN": ["ar"], "DZ": ["ar"], "MA": ["ar"], "SD": ["ar"], "MR": ["ar"],
    "IL": ["he", "ar"], "IR": ["fa"], "AF": ["fa"], "PK": ["ur", "en"],
    "IN": ["hi", "en", "bn", "ta", "te", "mr"], "BD": ["bn"], "LK": ["ta", "en"], "NP": ["hi"],
    "TH": ["th"], "VN": ["vi"], "ID": ["id"], "MY": ["ms", "en", "zh-Hans", "ta"], "BN": ["ms"],
    "SG": ["en", "zh-Hans", "ms", "ta"], "PH": ["fil", "en"], "CN": ["zh-Hans"],
    "TW": ["zh-Hant"], "HK": ["zh-Hant"], "MO": ["zh-Hant"], "JP": ["ja"], "KR": ["ko"],
    "KE": ["sw", "en"], "TZ": ["sw", "en"], "UG": ["sw", "en"],
}

# IANA time zone -> country, for hosts without IP geolocation (browser-side guess).
TZ = {
    "Europe/Istanbul": "TR", "Asia/Istanbul": "TR", "Asia/Baku": "AZ", "Europe/Berlin": "DE",
    "Europe/Vienna": "AT", "Europe/Zurich": "CH", "Europe/Paris": "FR", "Europe/Brussels": "BE",
    "Europe/Luxembourg": "LU", "Europe/Madrid": "ES", "Atlantic/Canary": "ES",
    "America/Mexico_City": "MX", "America/Monterrey": "MX", "America/Tijuana": "MX", "America/Cancun": "MX",
    "America/Argentina/Buenos_Aires": "AR", "America/Buenos_Aires": "AR", "America/Bogota": "CO",
    "America/Lima": "PE", "America/Santiago": "CL", "America/Caracas": "VE", "America/Guayaquil": "EC",
    "America/Guatemala": "GT", "America/Havana": "CU", "America/La_Paz": "BO", "America/Santo_Domingo": "DO",
    "America/Tegucigalpa": "HN", "America/Asuncion": "PY", "America/El_Salvador": "SV",
    "America/Managua": "NI", "America/Costa_Rica": "CR", "America/Panama": "PA", "America/Montevideo": "UY",
    "America/Puerto_Rico": "PR", "America/New_York": "US", "America/Chicago": "US", "America/Denver": "US",
    "America/Los_Angeles": "US", "America/Phoenix": "US", "America/Anchorage": "US", "Pacific/Honolulu": "US",
    "America/Detroit": "US", "America/Toronto": "CA", "America/Vancouver": "CA", "America/Montreal": "CA",
    "America/Edmonton": "CA", "America/Winnipeg": "CA", "America/Halifax": "CA",
    "Europe/London": "GB", "Europe/Dublin": "IE", "Australia/Sydney": "AU", "Australia/Melbourne": "AU",
    "Australia/Brisbane": "AU", "Australia/Perth": "AU", "Australia/Adelaide": "AU", "Pacific/Auckland": "NZ",
    "Africa/Johannesburg": "ZA", "Europe/Rome": "IT", "Europe/Lisbon": "PT", "America/Sao_Paulo": "BR",
    "America/Fortaleza": "BR", "America/Recife": "BR", "America/Manaus": "BR", "America/Bahia": "BR",
    "Africa/Luanda": "AO", "Africa/Maputo": "MZ", "Europe/Amsterdam": "NL", "Europe/Stockholm": "SE",
    "Europe/Helsinki": "FI", "Europe/Copenhagen": "DK", "Europe/Oslo": "NO", "Europe/Warsaw": "PL",
    "Europe/Prague": "CZ", "Europe/Bratislava": "SK", "Europe/Budapest": "HU", "Europe/Bucharest": "RO",
    "Europe/Chisinau": "MD", "Europe/Sofia": "BG", "Europe/Athens": "GR", "Asia/Nicosia": "CY",
    "Europe/Kiev": "UA", "Europe/Kyiv": "UA", "Europe/Moscow": "RU", "Asia/Yekaterinburg": "RU",
    "Asia/Novosibirsk": "RU", "Asia/Vladivostok": "RU", "Europe/Samara": "RU", "Europe/Minsk": "BY",
    "Asia/Almaty": "KZ", "Asia/Qostanay": "KZ", "Asia/Aqtobe": "KZ", "Asia/Bishkek": "KG",
    "Asia/Dushanbe": "TJ", "Asia/Ashgabat": "TM", "Asia/Tashkent": "UZ", "Asia/Samarkand": "UZ",
    "Europe/Zagreb": "HR", "Europe/Belgrade": "RS", "Europe/Sarajevo": "BA", "Europe/Podgorica": "ME",
    "Europe/Ljubljana": "SI", "Europe/Vilnius": "LT", "Europe/Riga": "LV", "Europe/Tallinn": "EE",
    "Asia/Riyadh": "SA", "Asia/Dubai": "AE", "Africa/Cairo": "EG", "Asia/Baghdad": "IQ", "Asia/Amman": "JO",
    "Asia/Kuwait": "KW", "Asia/Qatar": "QA", "Asia/Bahrain": "BH", "Asia/Muscat": "OM", "Asia/Aden": "YE",
    "Asia/Damascus": "SY", "Asia/Beirut": "LB", "Asia/Gaza": "PS", "Asia/Hebron": "PS", "Africa/Tripoli": "LY",
    "Africa/Tunis": "TN", "Africa/Algiers": "DZ", "Africa/Casablanca": "MA", "Africa/Khartoum": "SD",
    "Asia/Jerusalem": "IL", "Asia/Tel_Aviv": "IL", "Asia/Tehran": "IR", "Asia/Kabul": "AF",
    "Asia/Karachi": "PK", "Asia/Kolkata": "IN", "Asia/Calcutta": "IN", "Asia/Dhaka": "BD",
    "Asia/Colombo": "LK", "Asia/Kathmandu": "NP", "Asia/Bangkok": "TH", "Asia/Ho_Chi_Minh": "VN",
    "Asia/Saigon": "VN", "Asia/Jakarta": "ID", "Asia/Makassar": "ID", "Asia/Jayapura": "ID",
    "Asia/Kuala_Lumpur": "MY", "Asia/Brunei": "BN", "Asia/Singapore": "SG", "Asia/Manila": "PH",
    "Asia/Shanghai": "CN", "Asia/Urumqi": "CN", "Asia/Taipei": "TW", "Asia/Hong_Kong": "HK",
    "Asia/Macau": "MO", "Asia/Tokyo": "JP", "Asia/Seoul": "KR", "Africa/Nairobi": "KE",
    "Africa/Dar_es_Salaam": "TZ", "Africa/Kampala": "UG",
}

DEFAULT = "en"  # served at the site root

site = json.load(open("site.json", encoding="utf-8"))
SITE_URL = site.get("site_url", "").rstrip("/")


def esc(s):
    return html.escape(s, quote=True)


def rich(s):
    """Escape text but keep the one allowed tag, a line break written as \\n."""
    return "<br>".join(esc(p) for p in s.split("\n"))


def load(lang):
    path = f"i18n/{lang}.json"
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None


def check(t, ref, lang):
    """Every language must have exactly the keys and list lengths of tr.json."""
    def walk(a, b, p):
        if type(a) is not type(b):
            raise ValueError(f"{lang}: {p} has the wrong type")
        if isinstance(a, dict):
            if set(a) != set(b):
                raise ValueError(f"{lang}: {p} keys differ: missing {sorted(set(b)-set(a))}, extra {sorted(set(a)-set(b))}")
            for k in a:
                walk(a[k], b[k], f"{p}.{k}")
        elif isinstance(a, list):
            if len(a) != len(b):
                raise ValueError(f"{lang}: {p} should have {len(b)} items")
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f"{p}[{i}]")
        elif not a.strip():
            raise ValueError(f"{lang}: {p} is empty")
    walk(t, ref, "")


# The only person named by the product: founder of Fırsat Bul, and the author of the site.
FOUNDER = {
    "@type": "Person",
    "@id": "https://dortkol.app/#fatih-selim-dortkol",
    "name": "Fatih Selim Dörtkol",
    "url": "https://dortkol.app/",
}


def image_size(rel):
    """Pixel size of a PNG or WebP in the repo, or (None, None) when it can't be read."""
    path = rel if os.path.isabs(rel) else os.path.join(ROOT, rel)
    try:
        data = open(path, "rb").read(32)
    except OSError:
        return None, None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        if data[12:16] == b"VP8X":
            return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
        if data[12:16] == b"VP8L":
            b0, b1, b2, b3 = data[21:25]
            return (1 + (((b1 & 0x3F) << 8) | b0),
                    1 + (((b3 & 0x0F) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6)))
        if data[12:16] == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return int(w), int(h)
    return None, None


_image_cache = {}


def image_node(rel, id_=None, caption=None):
    """ImageObject pointing at a file that exists in this repo. Absolute URL, no index.html."""
    url = f"{SITE_URL}/{rel.lstrip('/')}"
    if rel not in _image_cache:
        _image_cache[rel] = image_size(rel)
    width, height = _image_cache[rel]
    node = {"@type": "ImageObject", "url": url, "contentUrl": url}
    if id_:
        node["@id"] = id_
    if width and height:
        node["width"] = int(width)
        node["height"] = int(height)
    if caption:
        node["caption"] = caption
    return node


def asset_meta(rel):
    """{url, width, height} for blog.py. Dimensions come from the file, not a guess."""
    width, height = image_size(rel)
    meta = {"url": rel}
    if width and height:
        meta["width"] = int(width)
        meta["height"] = int(height)
    return meta


def page_url(lang):
    return f"{SITE_URL}/" if lang == DEFAULT else f"{SITE_URL}/{lang}/"


def feature_list(t):
    """Feature lines taken from the headings and paragraphs the homepage actually shows."""
    items = [f"{title} {body}".strip() for title, body in t["s1"]["steps"]]
    items.append(f"{t['s2']['h']} {t['s2']['p']}".strip())
    items.append(f"{t['duo1']['h']} {t['duo1']['p']}".strip())
    items.append(f"{t['duo2']['h']} {t['duo2']['p']}".strip())
    items.extend(f"{card['h']}. {card['p']}".strip() for card in t["more"]["cards"])
    return items


def screenshot_nodes(lang, t):
    """Screenshots the homepage actually shows, captioned with the alt text on that image."""
    sl = screens_for(lang)
    S = site["sections"]
    caption = {}
    for name, alt in zip(S["hero"], t["hero"]["alts"]):
        caption.setdefault(name, alt)
    for name, card in zip(S["more"]["shots"], t["more"]["cards"]):
        caption.setdefault(name, card["alt"])
    # Story chapters use the visible headline as the image alt.
    story = S["s1"].get("story") or (S["s1"]["shots"] * 3)[:3]
    for (title, _), name in zip(t["s1"]["steps"], story):
        caption.setdefault(name, title)
    for key in ("s2", "duo1", "duo2"):
        caption.setdefault(S[key]["shot"], t[key]["h"])
    nodes = []
    for name, alt in caption.items():
        rel = f"assets/screens/{sl}/{name}.webp"
        if not os.path.isfile(os.path.join(ROOT, rel)):
            continue
        nodes.append(image_node(rel, caption=alt))
    return nodes


def homepage_graph(lang, t):
    """JSON-LD @graph for one language homepage. Offers are omitted: the page states no price."""
    url = page_url(lang)
    org_id = f"{SITE_URL}/#org"
    site_id = f"{url}#website"
    app_id = f"{url}#app"
    web_id = f"{url}#webpage"
    crumb_id = f"{url}#breadcrumb"
    faq_id = f"{url}#faq"
    logo = image_node("assets/app-icon.png", id_=f"{SITE_URL}/#logo", caption=t["hero"]["icon_alt"])
    shots = screenshot_nodes(lang, t)
    main_name = site["sections"]["hero"][1]
    primary = next((n for n in shots if n["url"].endswith(f"/{main_name}.webp")), shots[0] if shots else logo)
    store = site.get("store") or {}
    systems = []
    if store.get("ios"):
        systems.append("iOS")
    if store.get("android"):
        systems.append("Android")
    if not systems:
        systems.append("iOS")
    downloads = [u for u in (store.get("ios"), store.get("android")) if isinstance(u, str) and u.startswith("http")]
    org = {
        "@type": "Organization",
        "@id": org_id,
        "name": site["brand"],
        "url": f"{SITE_URL}/",
        "logo": logo,
        "founder": FOUNDER,
    }
    website = {
        "@type": "WebSite",
        "@id": site_id,
        "name": site["app_name"],
        "url": url,
        "inLanguage": lang,
        "description": t["meta"]["description"],
        "publisher": {"@id": org_id},
    }
    app = {
        "@type": ["MobileApplication", "SoftwareApplication"],
        "@id": app_id,
        "name": site["app_name"],
        "description": t["meta"]["description"],
        "url": url,
        "inLanguage": lang,
        "applicationCategory": "LifestyleApplication",
        "operatingSystem": ", ".join(systems),
        "image": logo,
        "author": FOUNDER,
        "publisher": {"@id": org_id},
        "featureList": feature_list(t),
    }
    if shots:
        app["screenshot"] = shots
    if len(downloads) == 1:
        app["downloadUrl"] = downloads[0]
        app["installUrl"] = downloads[0]
    elif downloads:
        app["downloadUrl"] = downloads
        app["installUrl"] = downloads
    webpage = {
        "@type": "WebPage",
        "@id": web_id,
        "url": url,
        "name": t["meta"]["title"],
        "description": t["meta"]["description"],
        "inLanguage": lang,
        "isPartOf": {"@id": site_id},
        "primaryImageOfPage": primary,
        "breadcrumb": {"@id": crumb_id},
        "mainEntity": {"@id": app_id},
        "publisher": {"@id": org_id},
    }
    crumbs = [{"@type": "ListItem", "position": 1, "name": site["app_name"], "item": f"{SITE_URL}/"}]
    if lang != DEFAULT:
        crumbs.append({"@type": "ListItem", "position": 2, "name": LANGS[lang], "item": url})
    breadcrumb = {"@type": "BreadcrumbList", "@id": crumb_id, "itemListElement": crumbs}
    graph = [org, website, app, webpage, breadcrumb]
    if t["faq"]["items"]:
        webpage["hasPart"] = {"@id": faq_id}
        graph.append({
            "@type": "FAQPage",
            "@id": faq_id,
            "url": url,
            "inLanguage": lang,
            "isPartOf": {"@id": web_id},
            "mainEntity": [
                {"@type": "Question", "name": item["q"],
                 "acceptedAnswer": {"@type": "Answer", "text": item["a"]}}
                for item in t["faq"]["items"]
            ],
        })
    return graph


def ld_script(graph):
    if not graph or not SITE_URL:
        return ""
    raw = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    raw = raw.replace("<", "\\u003c")
    return f'<script type="application/ld+json">{raw}</script>\n'


def url_for(lang, from_lang):
    """Relative link from the page of from_lang to the page of lang.

    Trailing-slash directory URLs (`./`, `tr/`, `../de/`). Never index.html:
    that path is a second address for the same page.
    """
    up = "" if from_lang == DEFAULT else "../"
    href = up + ("" if lang == DEFAULT else f"{lang}/")
    return href or "./"


def screens_for(lang):
    have = site["screen_locales"]
    base = lang.split("-")[0]
    for cand in (lang, base, "en", have[0]):
        if cand in have:
            return cand


def page(lang, t):
    a = "" if lang == DEFAULT else "../"           # asset prefix
    sl = screens_for(lang)
    shot = lambda name: f"{a}assets/screens/{sl}/{name}.webp"
    W, H = site["shot_size"]
    icon = f"{a}assets/app-icon-256.png"
    nav = site["nav"]                              # list of anchors, labels in t["nav"]

    def img(cls, name, alt, lazy=True):
        return (f'<img class="{cls}" src="{shot(name)}" width="{W}" height="{H}"'
                f'{" loading=\"lazy\"" if lazy else ""} alt="{esc(alt)}">')

    s1, s2, d1, d2 = t["s1"], t["s2"], t["duo1"], t["duo2"]
    S = site["sections"]

    alternates = ""
    if SITE_URL:
        canon = f"{SITE_URL}/" if lang == DEFAULT else f"{SITE_URL}/{lang}/"
        alternates = f'<link rel="canonical" href="{canon}">\n' + "".join(
            f'<link rel="alternate" hreflang="{l}" href="{SITE_URL}/{"" if l == DEFAULT else l + "/"}">\n'
            for l in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}/">\n'

    story = S["s1"].get("story") or (S["s1"]["shots"] * 3)[:3]
    arrow = "‹" if lang in RTL else "›"
    # One continuous scroll story: the three steps, then each headline feature.
    chapters = [("", "step", b, x, n, "") for (b, x), n in zip(s1["steps"], story)]
    chapters += [
        (S["s2"]["id"], "feature", s2["h"], s2["p"], S["s2"]["shot"],
         f'<a href="#indir" class="text-link">{esc(s2["link"])} {arrow}</a>'),
        (S["duo1"]["id"], "feature", d1["h"], d1["p"], S["duo1"]["shot"], ""),
        (S["duo2"]["id"], "feature", d2["h"], d2["p"], S["duo2"]["shot"], ""),
    ]
    N = len(chapters)
    steps = "".join(
        f'<li class="chapter {kind}{" is-active" if i == 0 else ""}" data-step="{i}"{f" id={chr(34)}{cid}{chr(34)}" if cid else ""}>'
        f'<div class="step-card"><span class="step-num" aria-hidden="true">{i + 1:02d}<i>/{N:02d}</i></span>'
        f'<h3>{esc(h)}</h3><p>{esc(x)}</p>{extra}</div>'
        f'<img class="chapter-shot" src="{shot(n)}" width="{W}" height="{H}" loading="lazy" alt="{esc(h)}"></li>'
        for i, (cid, kind, h, x, n, extra) in enumerate(chapters))
    story_imgs = "".join(
        f'<img class="story-shot" data-shot="{i}" src="{shot(n)}" width="{W}" height="{H}" alt="" style="--i:{i}">'
        for i, (_, _, _, _, n, _) in enumerate(chapters))
    dots = "".join(f'<i class="{"is-on" if i == 0 else ""}"></i>' for i in range(N))
    grade = ""
    if S["s1"].get("grade_scale"):
        grade = (f'<div class="grade-scale" role="img" aria-label="{esc(s1["grade_label"])}">'
                 + "".join(f'<span class="g g{c.lower()}">{c}</span>' for c in "ABCDE") + "</div>")

    cards = "".join(
        f'<article class="card" data-reveal><div class="card-img"><img src="{shot(n)}" width="{W}" height="{H}" loading="lazy" alt="{esc(c["alt"])}"></div>'
        f'<h3>{esc(c["h"])}</h3><p>{esc(c["p"])}</p></article>'
        for n, c in zip(S["more"]["shots"], t["more"]["cards"]))
    faq = "".join(f"<details><summary>{esc(q['q'])}</summary><p>{esc(q['a'])}</p></details>" for q in t["faq"]["items"])

    langs_opts = "".join(
        f'<option value="{url_for(l, lang)}" data-lang="{l}"{" selected" if l == lang else ""}>{esc(n)}</option>'
        for l, n in LANGS.items())

    f = t["footer"]
    ld = ld_script(homepage_graph(lang, t)) if SITE_URL else ""
    cols = site["footer_cols"]   # [[ [href, data-store or null], ... ], ...] matching f["cols"]
    footer_cols = ""
    for (head, labels), links in zip(f["cols"], cols):
        items = "".join(
            f'<a href="{href}"{f" data-store={chr(34)}{store}{chr(34)}" if store else ""}>{esc(lbl)}</a>'
            for lbl, (href, store) in zip(labels, links))
        footer_cols += f"<div><h4>{esc(head)}</h4>{items}</div>"

    apple = open("partials/badges.html", encoding="utf-8").read()
    apple = apple.replace("{{ios_label}}", esc(t["badges"]["ios_aria"])).replace("{{android_label}}", esc(t["badges"]["android_aria"]))
    apple = apple.replace("{{ios_small}}", esc(t["badges"]["ios_small"])).replace("{{android_small}}", esc(t["badges"]["android_small"]))

    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{"rtl" if lang in RTL else "ltr"}">
<head>
<meta charset="utf-8">
<script>document.documentElement.className+=" js"+(matchMedia("(prefers-reduced-motion: reduce)").matches?"":" motion");</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(t["meta"]["title"])}</title>
<meta name="description" content="{esc(t["meta"]["description"])}">
<meta property="og:title" content="{esc(t["meta"]["title"])}">
<meta property="og:description" content="{esc(t["meta"]["og"])}">
<meta property="og:locale" content="{lang.replace("-", "_")}">
{alternates}<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{a}styles.css">
<link rel="icon" type="image/png" href="{a}assets/favicon-64.png">
<link rel="apple-touch-icon" href="{a}assets/apple-touch-icon.png">
<meta name="apple-itunes-app" content="app-id={site["apple_id"]}">
<meta property="og:image" content="{a}assets/app-icon.png">
{ld}{'<script src="lang.js"></script>' if lang == DEFAULT else ""}
</head>
<body>
<div class="scroll-progress" aria-hidden="true"><span id="scrollBar"></span></div>

<nav class="global-nav" aria-label="{esc(t["ui"]["nav_label"])}">
  <div class="gn-inner">
    <a href="#top" class="gn-brand">{esc(site["brand"])}</a>
    {"".join(f'<a href="#{h}">{esc(lbl)}</a>' for h, lbl in zip(nav, t["nav"]))}{f'<a href="blog/">{esc(blog.ui(lang)["blog"])}</a>' if lang in BLOG_LANGS else ""}
  </div>
</nav>

<div class="sub-nav">
  <div class="sn-inner">
    <a href="#top" class="sn-title"><img src="{icon}" width="28" height="28" alt="" class="sn-icon">{esc(site["app_name"])}</a>
    <a href="#indir" class="pill pill-sm" id="navDownload">{esc(t["ui"]["download"])}</a>
  </div>
</div>

<main id="top">

<section class="tile tile-light hero" id="hero">
  <div class="hero-copy">
  <img src="{icon}" width="112" height="112" alt="{esc(t["hero"]["icon_alt"])}" class="app-icon">
  <h1>{esc(site["app_name"])}</h1>
  <p class="lead">{esc(t["hero"]["lead"])}</p>
  <div class="cta-row">
    <a href="#indir" class="pill" id="heroDownload">{esc(t["ui"]["download"])}</a>
    <a href="#{nav[0]}" class="pill pill-ghost">{esc(t["hero"]["cta2"])}</a>
  </div>
  </div>
  <div class="hero-shots">
    {img("shot side", S["hero"][0], t["hero"]["alts"][0], False)}
    {img("shot main", S["hero"][1], t["hero"]["alts"][1], False)}
    {img("shot side", S["hero"][2], t["hero"]["alts"][2], False)}
  </div>
</section>

<section class="tile tile-dark story" id="{S["s1"]["id"]}">
  <header class="story-head" data-reveal>
    <h2>{esc(s1["h"])}</h2>
    <p class="tagline">{esc(s1["p"])}</p>
    {grade}
  </header>
  <div class="story-body">
    <div class="story-stage" aria-hidden="true">
      <div class="glow"></div>
      <div class="phone" style="aspect-ratio:{W}/{H}"><div class="reel">{story_imgs}</div></div>
      <div class="story-dots">{dots}</div>
    </div>
    <ol class="story-steps">{steps}</ol>
  </div>
</section>

<section class="tile tile-parchment" id="daha">
  <h2 data-reveal>{esc(t["more"]["h"])}</h2>
  <p class="tagline center">{esc(t["more"]["p"])}</p>
  <div class="card-grid">{cards}</div>
</section>

<section class="tile tile-light" id="sss">
  <h2>{esc(t["faq"]["h"])}</h2>
  <div class="faq">{faq}</div>
</section>

<section class="tile tile-black" id="indir">
  <img src="{icon}" width="96" height="96" alt="" class="app-icon app-icon-dark">
  <h2 class="hero-size" data-reveal>{rich(t["download"]["h"])}</h2>
  <p class="lead">{esc(t["download"]["lead"])}</p>
  {apple}
</section>

</main>

<footer class="footer">
  <div class="footer-inner">
    <p class="footer-brand"><img src="{icon}" width="24" height="24" alt="">{esc(f["brand"])}</p>
    <p class="legal-note">{esc(f["note"])}</p>
    <div class="footer-cols">{footer_cols}</div>
    <div class="footer-bottom">
      <p class="copyright">Copyright © <span id="year"></span> {esc(site["owner"])}. {esc(f["rights"])}</p>
      <label class="lang-select"><span class="sr-only">{esc(t["ui"]["language"])}</span>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.5" d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 0c2.5 2.4 3.8 5.4 3.8 9s-1.3 6.6-3.8 9m0-18C9.5 5.4 8.2 8.4 8.2 12s1.3 6.6 3.8 9M3.5 9h17M3.5 15h17"/></svg>
        <select id="langSelect" aria-label="{esc(t["ui"]["language"])}">{langs_opts}</select>
      </label>
    </div>
  </div>
</footer>

<div class="sticky-bar" id="mobileBar">
  <img src="{icon}" width="40" height="40" alt="" class="sb-icon">
  <span class="sb-text"><strong>{esc(site["app_name"])}</strong><small>{esc(t["ui"]["platforms"])}</small></span>
  <a class="pill pill-sm" id="mobileBarBtn" href="#indir">{esc(t["ui"]["download"])}</a>
</div>

<script>window.STORE = {json.dumps(site["store"])};</script>
<script src="{a}script.js"></script>
</body>
</html>
"""


BLOG_LANGS = set()


def main():
    global BLOG_LANGS
    BLOG_LANGS = blog.langs(LANGS)
    ref = load("tr")
    built, missing, texts = [], [], {}
    for lang in LANGS:
        try:
            t = load(lang)
        except json.JSONDecodeError as e:
            print(f"skipped {lang}: invalid JSON ({e})")
            t = None
        if t is None:
            missing.append(lang)
            continue
        try:
            check(t, ref, lang)
        except ValueError as e:
            print(f"skipped {e}")
            missing.append(lang)
            continue
        out = "index.html" if lang == DEFAULT else f"{lang}/index.html"
        if lang != DEFAULT:
            os.makedirs(lang, exist_ok=True)
        open(out, "w", encoding="utf-8").write(page(lang, t))
        built.append(lang)
        texts[lang] = t
    # remove pages of languages that no longer have a text file
    for lang in LANGS:
        if lang in missing and os.path.isdir(lang):
            shutil.rmtree(lang)
    # the redirect script only offers languages that were built
    for src, dst in (("partials/lang.js", "lang.js"), ("partials/middleware.js", "middleware.js")):
        js = open(src, encoding="utf-8").read()
        js = js.replace("__LANGS__", json.dumps(built)).replace("__COUNTRY__", json.dumps(COUNTRY, separators=(",", ":")))
        js = js.replace("__TZ__", json.dumps(TZ, separators=(",", ":")))
        open(dst, "w", encoding="utf-8").write(js)
    print(f"built {len(built)} languages" + (f"; missing: {', '.join(missing)}" if missing else ""))
    blog.build({
        "brand": site["brand"], "name": site["app_name"], "owner": site["owner"], "site_url": SITE_URL,
        "default": DEFAULT, "langs": LANGS, "rtl": RTL,
        "icon": "assets/app-icon-256.png", "logo": asset_meta("assets/app-icon.png"),
        "favicon": "assets/favicon-64.png", "og_image": asset_meta("assets/app-icon.png"),
        "org_name": site["brand"], "founder": FOUNDER, "author": FOUNDER,
        "descriptions": {l: tx["meta"]["description"] for l, tx in texts.items()},
        "cta": {l: t["ui"]["download"] for l, t in texts.items()}, "cta_anchor": "indir",
        "nav_label": {l: t["ui"]["nav_label"] for l, t in texts.items()},
        "labels": {l: {"language": t["ui"]["language"], "rights": t["footer"]["rights"]} for l, t in texts.items()},
    }, built)


if __name__ == "__main__":
    main()
