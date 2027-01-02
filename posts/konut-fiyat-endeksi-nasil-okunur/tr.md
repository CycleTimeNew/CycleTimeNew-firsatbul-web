---
title: Konut fiyat endeksi nedir, nasıl okunur?
description: Merkez Bankası'nın konut fiyat endeksi neyi ölçer, neyi ölçmez? Yüzde değişim ve enflasyondan arındırma hesabı, ilan fiyatıyla farkı ve sınırları.
date: 2027-01-02
slug: konut-fiyat-endeksi-nasil-okunur
keywords: konut fiyat endeksi, konut fiyat endeksi nedir, TCMB konut fiyat endeksi, KFE nasıl hesaplanır, reel konut fiyatı
section: Değerleme
---
**Konut fiyat endeksi (KFE), Türkiye'deki konut fiyatlarının zaman içinde ne kadar değiştiğini gösteren aylık bir göstergedir. Merkez Bankası hesaplar. Bir evin kaç lira ettiğini söylemez. Endeks 180'den 207'ye çıktıysa fiyatlar yüzde 27 değil, yüzde 15 artmıştır.**

Haberlerde "konut fiyatları yüzde şu kadar arttı" cümlesini okuduğunuzda kaynağın bu endeks olup olmadığına bakın. Ne ölçtüğünü bilirseniz ev ararken işinize yarar.

## Veri nereden geliyor?

Endeks ilan fiyatlarından ya da tapudaki satış bedellerinden hesaplanmaz. Kaynağı, [bireysel konut kredisi başvurularında hazırlanan değerleme raporlarıdır](https://www.tcmb.gov.tr/wps/wcm/connect/b4628fa9-11a7-4426-aee6-dae67fc56200/KFE-Metaveri.pdf?MOD=AJPERES&CACHEID=ROOTWORKSPACE-b4628fa9-11a7-4426-aee6-dae67fc56200-pNGpxDv). Bu raporları gayrimenkul değerleme şirketleri düzenler.

Kapsam konusunda iki ayrıntı önemlidir:

- Satışın gerçekleşmesi ve kredinin kullandırılması şart değildir. Değerlemesi yapılan bütün konutlar kapsama girer; uç değerler hesaptan çıkarılır.
- Peşin alınan, yani hiç kredi başvurusu yapılmayan evler bu veride görünmez.

İlk madde Merkez Bankası'nın yöntem notunda yazar. İkincisi bizim çıkarımımızdır: veri kaynağı kredi başvurusu olduğuna göre, başvurusuz satışlar bu veriye girmez.

## Endeks ile ortalama fiyat neden farklı?

Bir ay lüks daireler, ertesi ay küçük daireler çok satılırsa ortalama fiyat düşer. Oysa hiçbir ev ucuzlamamış olabilir.

KFE bu etkiyi ayıklamaya çalışır. Yöntem notu, endeksin konutların gözlemlenebilen özelliklerinden gelen [kalite etkisinden arındırılmış](https://www.tcmb.gov.tr/wps/wcm/connect/b4628fa9-11a7-4426-aee6-dae67fc56200/KFE-Metaveri.pdf?MOD=AJPERES&CACHEID=ROOTWORKSPACE-b4628fa9-11a7-4426-aee6-dae67fc56200-pNGpxDv) fiyat değişimini izlediğini yazar. Kabaca, benzer özellikteki evin fiyatının nasıl değiştiğini tahmin eder.

## Aynı ailede dört endeks

[table: Merkez Bankası'nın konut endeksleri (TCMB yöntem notu, Ocak 2027'de okundu)]
| Endeks | Neyi izler |
|---|---|
| Konut Fiyat Endeksi (KFE) | Tüm konutların fiyat değişimi |
| Yeni Konutlar Fiyat Endeksi (YKFE) | Yapım yılı bu yıl veya geçen yıl olan konutlar |
| Yeni Olmayan Konutlar Fiyat Endeksi (YOKFE) | Daha eski konutlar |
| Yeni Kiracı Kira Endeksi (YKKE) | Yeni kiracıların kiralarındaki değişim |

Otuz yıllık bir daireye bakıyorsanız genel endeks yerine YOKFE daha yakın bir karşılaştırmadır. Ancak YOKFE yalnızca Türkiye geneli için yayımlanır; bölge için KFE'ye bakmanız gerekir. YKFE ile YKKE kısaltmaları da benzer: ilki yeni konutların değerini, ikincisi yeni kiracıların kirasını izler.

Endeksler 2023 yılını temel alır. Bölge ayrıntısı il düzeyinde değildir. KFE, bazı büyük illerin tek başına oluşturduğu ya da birkaç ilin birleştiği istatistik bölgeleri için yayımlanır.

## Yüzde değişimi hesaplamak

Endeks puanı yüzde değildir. Değişimi bulmak için yeni değeri eskiye bölün:

`Değişim = (Yeni endeks / Eski endeks) − 1`

Varsayımsal bir örnek: bir yıl önce 180, bugün 207. 207 / 180 = 1,15, yani yüzde 15 artış.

### Enflasyondan arındırmak

Yüzde 15 artış, aynı dönemde genel fiyatlar yüzde 25 arttıysa aslında bir gerilemedir. Hesap çıkarma değil, bölme ile yapılır:

`Reel değişim = (1 + konut artışı) / (1 + enflasyon) − 1`

1,15 / 1,25 = 0,92. Reel değişim yüzde −8'dir. Basitçe 15'ten 25'i çıkarsaydınız −10 bulurdunuz. Bu örnekte enflasyon yüzde 25'in üzerine çıktıkça iki sonuç arasındaki fark büyür.

Aynı dönemi başka bir ölçüyle görmek isterseniz [ev fiyatını altın ve dolarla okumak](../ev-fiyatini-altin-ve-dolarla-okumak/) yazısına bakın.

## Tek bir eve uygulanır mı?

Kısmen. Üç yıl önce 2 milyon TL'ye satılan bir evi endeksle bugüne taşıyıp kaba bir başlangıç sayısı bulabilirsiniz. Bu sayı bir değerleme değildir, çünkü:

- Endeks bölgenin genelini anlatır. Aynı ilçede iki sokak farklı yönde gidebilir.
- Evin tadilatı, katı, cephesi ve tapu durumu hesapta yoktur.
- Eski satış fiyatı o günün piyasasının altında ya da üstünde olmuş olabilir.

Bir ilana bakarken asıl karşılaştırma yakındaki benzer evlerdir. Yöntemi [metrekare birim fiyatı](../tr-metrekare-birim-fiyat-kiyaslama/) ve [ev ilanı fiyatı adil mi](../ev-ilani-fiyati-adil-mi/) yazılarında anlattık. Endeks bu karşılaştırmaya "piyasa son bir yılda ne yaptı" bilgisini ekler.

## Okurken dikkat edilecekler

- **Gecikme var.** Her ay bir önceki ayın verisi açıklanır, yaklaşık 15 gün sonra.
- **Eski sayılar değişebilir.** Bankalardan geç gelen raporlar yüzünden geçmiş aylar güncellenebilir. Karşılaştırmayı her zaman aynı gün indirdiğiniz tabloyla yapın.
- **Mevsim düzeltmesi yok.** Yazın ve kışın piyasa farklı hareket edebilir. Ayı önceki ayla değil, geçen yılın aynı ayıyla karşılaştırmak daha sakin bir resim verir.
- **Birim fiyat brüt alana göredir.** Merkez Bankası'nın ayrıca yayımladığı metrekare fiyatlarında konut değeri brüt alana bölünür. Net metrekareyle hesapladığınız bir ilanla doğrudan kıyaslamayın.

Fırsat Bul tahmini piyasa değerini endeksten değil, aynı ilçedeki benzer ilanlardan kurar. İkisi farklı sorulara cevap verir; birini diğerinin yerine koymayın.

## Sık sorulan sorular

### Konut fiyat endeksini kim açıklıyor?

Türkiye Cumhuriyet Merkez Bankası hesaplar ve her ay yayımlar.

### Endeks 200 ise ev fiyatları iki katına mı çıktı?

Temel dönem değeri 100 kabul edilirse, temel döneme göre evet. Bir önceki yıla göre değişimi bulmak için iki dönemin endeks değerini birbirine bölün.

### Konut fiyat endeksi ilan fiyatlarını mı ölçer?

Hayır. Konut kredisi başvurularında hazırlanan değerleme raporlarındaki değerleri kullanır.

### Endeks düşerse ev fiyatı düşmüş mü demektir?

Bölge genelinde benzer konutların değerinin gerilediğini gösterir. Baktığınız evin fiyatı farklı yönde gidebilir.

---

*Ocak 2027'de Merkez Bankası'nın yöntem notu okunarak hazırlandı. Örneklerdeki sayılar varsayımsaldır, güncel endeks değeri değildir. Genel bilgidir; yatırım veya değerleme tavsiyesi değildir.*
