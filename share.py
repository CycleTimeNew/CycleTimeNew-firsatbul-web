"""The share link: <site>/indir/. One address for everybody.

middleware.js sends an iPhone to the App Store and an Android phone to Google Play. This page is what
everyone else gets: computers, link previews (WhatsApp, Instagram...) and a phone whose store has no
listing yet. It is built from site.json "store"; fill in a store URL there and run build.py.
"""
import html, json, os
import seo


def stores(site):
    """Only listings that are really public. An empty value means: not released there."""
    return {"ios": seo.store_url(site), "android": site["store"].get("android", "")}


def note(st):
    """Said when one or both stores have no listing (Turkish, English)."""
    if not st["ios"] and not st["android"]:
        return "Uygulama henüz mağazalarda yayında değil.", "The app is not in the stores yet."
    if not st["android"]:
        return "Android sürümü henüz yayında değil.", "The Android version is not available yet."
    if not st["ios"]:
        return "iPhone sürümü henüz yayında değil.", "The iPhone version is not available yet."
    return "", ""


def build(site, site_url, texts, rtl):
    st, esc = stores(site), lambda s: html.escape(str(s), quote=True)
    tr, name = texts["tr"], site["app_name"]
    badges = open("partials/badges.html", encoding="utf-8").read()
    for p in ("ios", "android"):
        badges = badges.replace("{{%s_label}}" % p, esc(tr["badges"][p + "_aria"])).replace("{{%s_small}}" % p, esc(tr["badges"][p + "_small"]))
        old = f'data-store="{p}" href="#indir"'
        assert old in badges
        badges = badges.replace(old, f'data-store="{p}" href="{esc(st[p])}" rel="noopener"' if st[p] else f'data-store="{p}" hidden')
    n_tr, n_en = note(st)
    words = {l: [t["hero"]["lead"], t["badges"]["ios_small"], t["badges"]["ios_aria"], t["badges"]["android_small"],
                 t["badges"]["android_aria"]] for l, t in texts.items()}
    data = json.dumps({"store": st, "words": words, "rtl": sorted(rtl), "note": [n_tr, n_en]},
                      ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    url = f"{site_url}/indir"
    title = f'{name} – {tr["ui"]["download"]}'
    os.makedirs("indir", exist_ok=True)
    open("indir/index.html", "w", encoding="utf-8").write(f"""<!DOCTYPE html>
<html lang="tr" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(tr["hero"]["lead"])}">
<meta name="robots" content="noindex, follow">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{esc(site["brand"])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(tr["hero"]["lead"])}">
<meta property="og:image" content="{site_url}/assets/app-icon.png">
<meta property="og:image:width" content="1024">
<meta property="og:image:height" content="1024">
<meta name="twitter:card" content="summary">
<link rel="icon" href="/assets/favicon-64.png">
<link rel="stylesheet" href="/styles.css">
<style>
.get {{ min-height: 100vh; min-height: 100svh; box-sizing: border-box; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 48px 24px; }}
.get img {{ width: 120px; height: 120px; border-radius: 27px; }}
.get h1 {{ margin: 24px 0 8px; }}
.get .lead {{ max-width: 32ch; margin: 0 auto; }}
.get .badges {{ margin-top: 32px; }}
.get .note {{ margin: 24px 0 0; }}
.get .site {{ margin-top: 32px; }}
.get .store-badge {{ background: #000; color: #fff; }}
.get .badges [hidden], .get [hidden] {{ display: none; }}
</style>
<script>
// A phone that reaches this page without the server redirect, and an iPad (it says it is a Mac).
var GET = {data};
(function () {{
  var ua = navigator.userAgent, ios = /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/i.test(ua) && navigator.maxTouchPoints > 1);
  var to = ios ? GET.store.ios : /Android/i.test(ua) ? GET.store.android : "";
  if (to && !/(google|bing|apple|yandex|twitter)bot|externalhit/i.test(ua)) location.replace(to);
}})();
</script>
</head>
<body>
<main class="get">
  <img src="/assets/app-icon-256.png" width="120" height="120" alt="">
  <h1>{esc(name)}</h1>
  <p class="lead" id="lead">{esc(tr["hero"]["lead"])}</p>
  {badges.strip()}
  <p class="note" id="note"{"" if n_tr else " hidden"}>{esc(n_tr)}</p>
  <p class="site"><a href="/">{esc(site_url.split("//")[1])}</a></p>
</main>
<script>
(function () {{
  var W = GET.words, pick = null;
  (navigator.languages || [navigator.language]).some(function (x) {{
    var l = String(x).toLowerCase(), b = l.split("-")[0];
    l = /^zh-(tw|hk|mo|hant)/.test(l) ? "zh-Hant" : b === "zh" ? "zh-Hans" : b === "no" || b === "nn" ? "nb" : b === "tl" ? "fil" : b;
    if (W[l]) pick = l;
    return pick;
  }});
  pick = pick || "en";
  if (pick === "tr") return;
  var w = W[pick], root = document.documentElement;
  root.lang = pick; root.dir = GET.rtl.indexOf(pick) < 0 ? "ltr" : "rtl";
  document.getElementById("lead").textContent = w[0];
  [["ios", 1], ["android", 3]].forEach(function (p) {{
    var a = document.querySelector('[data-store="' + p[0] + '"]');
    a.querySelector("small").textContent = w[p[1]]; a.setAttribute("aria-label", w[p[1] + 1]);
  }});
  document.getElementById("note").textContent = GET.note[1];
}})();
</script>
</body>
</html>
""")
    return st
