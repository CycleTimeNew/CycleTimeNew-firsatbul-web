# Fırsat Bul — web sitesi (49 dil)

Fırsat Bul mobil uygulamasının tanıtım sitesi. Apple tarzı tasarım (DESIGN.md), statik HTML/CSS/JS.

## Diller ve yönlendirme
- Her dilin metni `i18n/<dil>.json` dosyasında. Kaynak `i18n/tr.json`; diğer diller onunla aynı anahtarlara sahip olmalı.
- `python3 build.py` her dil için `<dil>/index.html` üretir; kökteki `index.html` İngilizcedir.
- Ziyaretçi kök adrese geldiğinde:
  - **Vercel'de** `middleware.js` ziyaretçinin ülkesine (IP konumu) bakar ve o ülkenin dil sayfasına yönlendirir. Ülkede birden fazla dil varsa tarayıcının istediği dil seçilir.
  - **Başka sunucularda** `lang.js` aynı kuralları saat dilimi ve tarayıcı diliyle tarayıcıda uygular.
  - Altbilgideki dil menüsünden yapılan seçim hatırlanır ve her zaman önceliklidir.
- Menünün altındaki dil bağlantıları gerçek `<a>` bağlantılarıdır; menü (`<select>`) arama motorlarınca izlenmez, bu yüzden bağlantıları kaldırma.
  `python3 check_links.py` sitemap'teki her sayfaya ana sayfadan bağlantıyla ulaşıldığını denetler.
- Sağdan sola diller (ar, he, fa, ur) otomatik olarak `dir="rtl"` ile çıkar.

## Düzenleme
- Mağaza bağlantıları ve bölüm yapısı: `site.json`. Boş bırakılan mağazanın rozeti gizlenir.
- Ekran görüntüleri: `assets/screens/<dil>/`. Bir dilin klasörü yoksa İngilizce, o da yoksa Türkçe görüntüler kullanılır.
- Metni veya yapıyı değiştirdikten sonra `python3 build.py` çalıştırıp üretilen dosyaları da commit et. Vercel'de derleme adımı gerekmez.
- Alan adı belli olunca `site.json` içindeki `site_url` alanını doldur; hreflang bağlantıları eklenir.

## Yayın
Vercel'de repoyu içe aktar (Framework: Other, build komutu yok) ya da `npx vercel --prod`.

## Canlı adres
https://firsatbul.dortkol.app (Vercel projesi `firsatbul-web`, her push otomatik yayınlanır)

## Blog
- Yazılar `posts/<klasör>/<dil>.md` dosyalarındadır; her dil ayrı dosyadır. Bir yazı yalnızca dosyası olan dillerde yayımlanır.
- Dosyanın başındaki bilgiler: `title`, `description`, `date` (YYYY-AA-GG), isteğe bağlı `updated`, `slug` (o dildeki adres; yoksa klasör adı) ve `draft: true` (yayımlanmaz). Tarihi ileride olan yazı, o tarihten sonraki ilk derlemede yayımlanır.
- İsteğe bağlı iki alan daha: `keywords` (virgülle ayrılmış arama ifadeleri; yapısal verideki `keywords`) ve `section` (kategori adı; yazının üstünde görünür, yapısal verideki `articleSection`, ve "Diğer yazılar" listesinde önce aynı kategoridekiler gelir).
- Bir dilin blogu, o dilde ilk yazı olduğunda kendiliğinden açılır. Başlığı ve açıklamayı değiştirmek istersen `posts/blog.json` içine o dili ekle.
- Henüz yayımlanmamış bir yazıya (`draft: true` ya da ileri tarihli) verilen `../adres/` bağlantısı düz yazı olarak görünür; o yazı yayımlanınca bağlantı kendiliğinden açılır.
- Kapak görselleri: yazı ekledikten ya da başlığını değiştirdikten sonra `python3 make_blog_images.py` çalıştır. Her yazı için `assets/blog/<klasör>-<dil>.png` (1200×630) üretir; bu görsel paylaşım önizlemesinde (og:image) ve yapısal verideki `image` alanında kullanılır. Görsel olmayan diller uygulama simgesine düşer.
- `posts/` klasörü ve `make_blog_images.py` sitede yayımlanmaz (`.vercelignore`).
- `python3 build.py` blog sayfalarını (`blog/`, `<dil>/blog/`), RSS (`feed.xml`), `sitemap.xml` ve `robots.txt` dosyalarını da üretir. `blog.py`, `blog.css` ve `blog.js` beş Dörtkol sitesinde aynıdır; birinde değiştirip diğerlerine kopyala.
