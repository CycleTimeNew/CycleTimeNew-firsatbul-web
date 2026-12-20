# Fırsat Bul — web sitesi (49 dil)

Fırsat Bul mobil uygulamasının tanıtım sitesi. Apple tarzı tasarım (DESIGN.md), statik HTML/CSS/JS.

## Diller ve yönlendirme
- Her dilin metni `i18n/<dil>.json` dosyasında. Kaynak `i18n/tr.json`; diğer diller onunla aynı anahtarlara sahip olmalı.
- `python3 build.py` her dil için `<dil>/index.html` üretir; kökteki `index.html` İngilizcedir.
- Ziyaretçi kök adrese geldiğinde:
  - **Vercel'de** `middleware.js` ziyaretçinin ülkesine (IP konumu) bakar ve o ülkenin dil sayfasına yönlendirir. Ülkede birden fazla dil varsa tarayıcının istediği dil seçilir.
  - **Başka sunucularda** `lang.js` aynı kuralları saat dilimi ve tarayıcı diliyle tarayıcıda uygular.
  - Altbilgideki dil menüsünden yapılan seçim hatırlanır ve her zaman önceliklidir.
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
- Bir dilde blog açmak için `posts/blog.json` içine o dilin başlığını ve açıklamasını ekle.
- `python3 build.py` blog sayfalarını (`blog/`, `<dil>/blog/`), RSS (`feed.xml`), `sitemap.xml` ve `robots.txt` dosyalarını da üretir. `blog.py`, `blog.css` ve `blog.js` beş Dörtkol sitesinde aynıdır; birinde değiştirip diğerlerine kopyala.
