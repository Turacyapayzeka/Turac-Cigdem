# Reklam bandı (DefenseHere ana sayfası)

DefenseHere ana sayfasındaki reklam alanı için, 3B simülasyon filminden kurulan hareketli Dron Kalkanı bandı.
Kaynak: `simulasyon/bant.html`; render: `render/bant.mjs`; çıktılar: `surumler/reklam-bandi/`.

## İstek (23 Aralık 2026)

Kullanıcı önce `https://defensehere.com/tr/` bağlantısını, sonra oradaki Sterling Antidrone bandının ekran görüntüsünü gönderdi:
"ana sayfadaki gif reklam alanına Dron Kalkanı simülasyon gifi eklemek istiyorum".

İlk deneme filmden yakın kırpmalarla kurulmuştu (sensör görüntüsünde dron, namlu ateşi, ağır çekimde vuruş, kapanış kartı).
Kullanıcı beğenmedi: "bence olmamış", "kompozisyonu daha genişten göster", "o internet sayfasında konuya bakan durumu anlayamaz";
ardından masaüstü maketin fotoğrafını gönderdi: "bu maketteki gibi" (`docs/kaynak-gorseller/diorama-maket-2.jpg`;
aynı düzenin eski maketi: `diorama-maket.jpg`). Bant buna göre baştan kuruldu.

Ardından gelen istekler (aynı gün): "dronu ve aracı biraz daha büyük göster", "logoları daha farklı yerleştir",
"farklı gif alternatifleri yap", "gemide ve rafineride de", "ateşi biraz daha az çıkart". Bunun üzerine tek bant yerine
beş alternatif hazırlandı; ilk geniş kadraj sürümü (logolar solda üst üste, araç daha küçük) git geçmişindedir (`95cbb2d`).

24 Aralık: kullanıcı üç platformlu bandı (E) seçti, WebP ve GIF dosyalarını aldı; GIF Türkçe ana sayfaya yüklendi.
Sayfanın ekran görüntüsüyle döndü: "biraz küçük görünüyor", "sen de kontrol et, ne yapılabilir". Bant sitede yaklaşık
400 piksel genişliğe küçüldüğü için yazılar, logo ve sahne ufak kalıyordu. Bantların hepsi bu ölçüye göre yeniden
düzenlendi (aşağıda "Sitedeki ölçüye göre düzen"); önceki sürüm git geçmişindedir (`9ac6e79`).

Aynı gün iki istek daha: "Turaç logosunu daha büyük ve okunur yap"; ardından `https://defensehere.com/tr/firma-tanitim/`
sayfasının ekran görüntüsü (bant yan sütunda ince bir şerit, öbür reklamlar daha yüksek) ve "bu sayfa için de ölçeklendir".
Turaç logosu bantlarda yaklaşık iki katına çıkarıldı ve yan sütun için 600×340 ölçüsünde ayrı bir sürüm kuruldu (`?bicim=yan`).

## Reklam alanı (siteden okunan)

23 ve 24 Aralık 2026'da sayfanın kaynağından, stil dosyasından ve `seri.js` betiğinden okundu, ayrıca sayfa tarayıcıda üç genişlikte açılıp ölçüldü.
DefenseHere'den ölçü ya da boyut sınırı bildirilmedi.

- Bantlar **830×230 piksel** (iki bant 864×239 ve 864×240). Ana sayfada üçerli dört reklam satırı ve üstte üçlü bir alan (`ust-reklam`, 1–3 numaralı alanlar; dördüncü satırda yinelenir) vardır.
- Her satır bir kaydırıcıdır (`.dh-seri`, `data-bekle="3000"`). **Bant hiçbir ekranda yaklaşık 400 pikselden geniş görünmez:**

  | Ekran genişliği | Yan yana bant | Bandın görünen ölçüsü (ölçülen) | Kayma |
  |---|---:|---|---|
  | 1024 piksel ve üstü | 3 | 403×112 (1417 piksellik pencerede) | Kaymaz; üçü de hep görünür. |
  | 768 – 1023 | 2 | 386×107 (820 piksellik pencerede) | 3 saniyede bir kayar. |
  | 767 ve altı (telefon) | 1 | 358×99 (390 piksellik pencerede) | 3 saniyede bir kayar; her bant 9 saniyenin 3'ünde görünür. |

  Telefonda ziyaretçi 17 saniyelik bandın yalnız 3 saniyelik bir bölümünü görür; logolar bu yüzden her karede durur, yazılar kısa tutulur. Fare satırın üstündeyken kayma durur.
- Ana sayfada daha geniş bir reklam alanı kullanılmıyor (stil dosyasında `reklam-genis` ve `reklam-yan` kuralları var, ana sayfada bu sınıflardan öğe yok).
- **24 Aralık'taki durum:** Türkçe ana sayfada 7 numaralı alanda (`data-s="7"`, ikinci satırın ilk bandı) `dron-kalkani-830x230-E-uc-platform-tr.gif` yayında; bağlantısı `https://www.dronkalkani.com.tr/`. Yayındaki dosya `9ac6e79` sürümüdür (küçük yazılı). İngilizce sayfada (`/en/`, üçüncü satırın ilk bandı) hâlâ eski bant duruyor: `Defenshere-ANTIDRONE2.webp` (hareketli WebP, 50 kare, 5 saniye, 295 KB).
- Sitedeki diğer hareketli bantlar WebP'dir (23 Aralık'ta 587 KB ve 1,35 MB'lık iki dosya); site GIF'i de kabul etti.

### Yan sütun (firma tanıtım sayfası)

24 Aralık 2026'da `https://defensehere.com/tr/firma-tanitim/` sayfasından okundu ve tarayıcıda ölçüldü. Başka iç sayfalara bakılmadı.

- Sayfanın sağında bir reklam sütunu vardır (`aside.yan.reklam-yan`, `data-karistir`: reklamların sırası her açılışta karışır). 24 Aralık'ta beş reklam: 13, 15, 16, 18 ve 19 numaralı alanlar.
- Dron Kalkanı **15 numaralı alandadır**; ana sayfadaki dosyanın aynısı kullanılıyor (`dron-kalkani-830x230-E-uc-platform-tr.gif`), bağlantısı `https://www.dronkalkani.com.tr/`.
- Öbür dört reklam **600×340** ölçüsündedir (biri 600×337, biri 640×340). İçlerinde hareketli olanlar var; ölçülen biri hareketli WebP: 91 kare, 12 saniye, 969 KB. Sütun reklamı genişliğe göre küçültür; 830×230'luk bant bu yüzden öbürlerinin yarı yüksekliğinde kalır:

  | Ekran genişliği | Sütun | 600×340 reklam | 830×230 bant |
  |---|---|---|---|
  | 1417 piksel (masaüstü) | tek sıra, 250 piksel | 250×142 | 250×69 |
  | 820 piksel | ikili sıra, 386 piksel | 386×219 | 386×107 |
  | 390 piksel (telefon) | ikili sıra, 171 piksel | 171×97 | 171×47 |

## Alternatifler

Ana sayfa bandı için beş alternatif; hepsi 830×230, 12,5 kare/sn, sonsuz döngü. Her biri Türkçe ve İngilizce, WebP ve GIF olarak `surumler/reklam-bandi/` klasöründedir (depoda durur).

| | Dosya adı (uzantısız) | İçerik | WebP | GIF |
|---|---|---|---:|---:|
| A | `dron-kalkani-830x230-A-arac-tr` · `-en` | Araç üstü. Dron Kalkanı logosu sol uçta, Turaç sağ alt köşede. 8 sn. | 323 KB | 679 KB |
| B | `dron-kalkani-830x230-B-arac-logolar-sagda-tr` · `-en` | Araç üstü. İki logo sağdaki koyu panelde; sahne sol kenardan başlar. 8 sn. | 290 KB | 619 KB |
| C | `dron-kalkani-830x230-C-gemi-tr` · `-en` | Gemi: karakol botunun havadan görünüşü; dron denize düşer. 8 sn. | 192 KB | 328 KB |
| D | `dron-kalkani-830x230-D-rafineri-tr` · `-en` | Rafineri: sütun üstündeki kule, alacakaranlık. 8 sn. | 258 KB | 607 KB |
| E | `dron-kalkani-830x230-E-uc-platform-tr` · `-en` | Araç, gemi ve rafineri art arda; her sahnenin başında platformun adı. 17,4 sn. **Kullanıcının seçtiği, sitede yayında olan.** | 688 KB | 1329 KB |

Yan sütun için (600×340, aynı kurgu, 17,4 sn):

| Dosya adı (uzantısız) | İçerik | WebP | GIF |
|---|---|---:|---:|
| `dron-kalkani-600x340-E-uc-platform-tr` · `-en` | Üstte logolar ve iki satırlık yazı, altta sahne; araç, gemi ve rafineri art arda. | 630 KB | 1147 KB |

Boyutlar Türkçe dosyalarındır; İngilizceler birkaç KB farklıdır. C, D ve E'de logolar A'daki düzendedir. Yan sütun biçimi yalnız E için üretildi; öbür alternatifler aynı komutla üretilebilir.

## Sitedeki ölçüye göre düzen

**Ana sayfa bandı (830×230).** Sitede yaklaşık 400 piksele küçülür; ölçüler buna göre seçildi (parantez içinde sitede görünen yaklaşık ölçü):

- **Yazı:** 46 piksele kadar (22), en çok üç sözcük; en uzun yazı kutuya sığacak biçimde ölçülür. Kutu sabittir, yalnız içindeki yazı değişir; kapanışta genişler. İlk yayımlanan sürümde 28 piksel (14) ve uzundu ("800 METREDE TESPİT EDER").
- **Dron Kalkanı logosu:** 180 piksel genişlik (87), koyu sol blokta dikey ortada. İlk sürümde 150 (73). B düzeninde 162.
- **Turaç logosu:** 124 piksel çap (60), sağ alt köşede, arkasında koyu bir hale; içindeki "TURAÇ" yazısı sitede yaklaşık 7 piksel yüksekliğe gelir ve okunur. İlk sürümde 56 (27), ara sürümde 64 (31) pikseldi ve okunmuyordu. B düzeninde 106 (51).
- **Mesafe etiketleri:** yalnız "800 m" ve "150 m", 25 piksel (12); halkalar da büyüdü. İlk sürümde 19 piksel (9) ve yanında 12,5 piksellik "TESPİT" / "İMHA" (6). Turaç logosu büyüyünce işaretler onun soluna alındı: araçta vuruş kuleye yaklaştı (`rVur` 6,4 yerine 4,85), gemide 800 m halkası daha yukarıda ve içeride, rafineride iki işaret de kuleye daha yakın.
- **Sahne:** araç kadrajı 1,3 yerine 1,5 yakınlıkta (aracın önü logo bloğunun arkasında kalır; B düzeninde 1,3 kaldı), gemi 0,22 yerine 0,28, rafineri 0,30 yerine 0,36 ölçekte; dron ve hedef kutusu da büyüdü.
- Alttaki "3B simülasyon · ölçeksiz gösterim" notu kaldırıldı: sitede 5 piksele düşüyor, okunmuyordu.

**Yan sütun (600×340).** Masaüstünde 250 piksele küçülür (parantez içinde o ölçü):

- Üstte 150 piksel yüksekliğinde koyu şerit: solda Dron Kalkanı logosu, 186 piksel genişlik (78); sağda Turaç logosu, 136 piksel çap (57); ortada iki satırlık yazı, 52 piksele kadar (22). İlk satır evrenin rengindedir: "800 m / TESPİT", "OTONOM / TAKİP", "150 m / İMHA". Kapanışta "SON 150 METRE / BİZİM." ve altında adres.
- Altta 600×190'lık sahne; yazı ve logolar sahnenin üstüne binmez, araç baştan sona görünür. Etiketler 29 piksel (12).
- Gemi sahnesinde kadraj direkteki bayrağın altından başlar; bayrak kadrajın dışındadır.

Denetim: yeni Türkçe E dosyaları (bant ve yan sütun) canlı sayfalarda, yalnız deneme tarayıcısında yayındaki dosyanın yerine gösterildi (istek yerel dosyayla yanıtlandı; siteye bir şey yüklenmedi) ve yayındaki sürümle yan yana karşılaştırıldı. Yan sütunda yeni dosya öbür reklamlarla aynı ölçüde (250×142) görünür.

## Kurgu

Tek, sabit, geniş kadraj; maketteki düzen: bir yanda kule, öbür yandan gelen dron, "800 m" ve "150 m" işaretleri.

| Süre (sn) | Görüntü | Yazı (TR / EN) |
|---|---|---|
| 0 – 1,9 | Dron sağdan girer; 800 m işaretinin hizasından geçerken işaret yanar, dronun çevresinde hedef kutusu belirir. Kule dönmeye başlar. | 800 m TESPİT / 800 m DETECT |
| 1,9 – 2,8 | Namludan drona kesikli takip çizgisi; kule dronu izler. | OTONOM TAKİP / AUTO-TRACK |
| 2,8 – 5,2 | Tek atış (namlu alevi, saçma izi; atış ve vuruş ağır çekimde), vuruş, dron duman bırakarak düşer; 150 m işareti yeşile döner. | 150 m İMHA / 150 m DEFEAT |
| 5,2 – 8 | Kapanış. | SON 150 METRE BİZİM. · dronkalkani.com.tr / THE LAST 150 METRES ARE OURS. |

Yan sütun biçiminde aynı yazılar iki ya da üç satıra bölünür (İngilizce: "AUTO / TRACK", "THE LAST / 150 METRES / ARE OURS.").

- **Araç (A, B):** filmin geniş arazi çekimi, aynalanmış (araç solda). Dronu, atışı ve düşüşü film çizer; enkaz 150 m işaretine düşer.
- **Gemi (C):** deniz broşüründen gelen karakol botu görseli (`assets/gemi.jpg`). Dron, saçmalar, vuruş ve denize düşüş (sıçrayan su) bant sayfasında çizilir. İşaretler deniz yüzeyindedir.
- **Rafineri (D):** filmin rafineri görüntüsü, aynalanmış; kule döner ve ateş eder (film çizer). Dron sağ üstten alçalır, vurulunca kadrajın altına düşer. İşaretler dronun yolundadır, etiketleri altta, kılavuz çizgisiyle bağlıdır.
- **Üç platform (E):** her sahnenin 0,2 – 5,0 saniyeleri art arda, sonuncusu kapanışa kadar; sahneler arasında düz kesme. Her sahnenin ilk 1,1 saniyesinde yazı kutusunda platformun adı durur: ARAÇ ÜSTÜNDE, GEMİDE, RAFİNERİDE (EN: ON VEHICLES, ON SHIPS, AT REFINERIES).

## Üretim

```bash
node render/bant.mjs --alt A            # Türkçe: .webp ve .gif  (alt: A, B, C, D, E)
node render/bant.mjs --alt C --dil en   # İngilizce
node render/bant.mjs --alt E --bicim yan   # yan sütun biçimi: dron-kalkani-600x340-…
node render/bant.mjs --alt D --stills 0.5,2.5,3.45,7   # denetim kareleri (render/out/bant-D-tr/stills/)
```

- `simulasyon/bant.html` filmi (`index.html?render=1`) gizli bir çerçevede açar ve görüntüyü ondan alır. Araç için `window.__film.genis(kadraj, an, ayarlar)`: geniş arazi sahnesini çizer ve ekran noktalarını döndürür (namlu, dron, zemin noktaları, enkazın düşeceği yer). Gemi ve rafineri için `window.__film.plaka(ad, kadraj, an, ayarlar)`: görüntüyü (rafineride dönen ve ateş eden kuleyi de) çizer, görüntü oranlarını tuval noktasına çeviren işlevi döndürür.
- Alternatifler sayfada `ALTLAR` tablosundadır (`?alt=A…E`); sahnelerin yerleşimi `aracSahnesi` ve `SAHNELER` içindedir (ölçek, köşe noktası, dronun giriş ve vuruş noktaları, işaretlerin yeri, dron boyu).
- Biçim `?bicim=yan` ile seçilir: `TW×TH` tuvalin, `BW×BH` sahnenin ölçüsüdür; yan biçimde sahne `UST` (150 piksel) kadar aşağıda çizilir ve her sahnenin o biçime özel yerleşimi vardır. Üst şeridi `ustYan`, banttaki yazı kutusunu `aciklama`, logoları `marka` çizer; yazının hangi evrede olduğunu ikisi için de `evre` verir.
- Ortak ayarlar: `Z` (zamanlama), `AGIR` (ağır çekim aralığı), `ATES` ve `PARLAMA` (alev ve parlama ölçeği), `PARCA` (üç platformlu kurgunun parçaları), `PLATFORM` (platform adının süresi), `YAZI` (yazılar; `a2`, `ad2`, `slogan2` yan biçimin satırlara bölünmüş hâlidir), `TURAC` (banttaki Turaç logosunun yeri ve çapı), `YU` (yan biçimin logo ölçüleri), `IS` (etiket ölçüleri).
- Kareler iki kat ölçüde (1660×460 ya da 1200×680) çizilir, dosyalar 830×230'a ya da 600×340'a küçültülür. Zemin sabit olduğu için dosyalar küçüktür.
- GIF: ffmpeg ile tek palet (256 renk), ardından kuruluysa `gifsicle -O3 --lossy=60`. gifsicle yoksa bu adım atlanır ve GIF yaklaşık iki kat büyük çıkar (`apt-get install gifsicle`).
- Sayfa tarayıcıda da açılır (`simulasyon/` klasörü bir HTTP sunucusundan): bandı gerçek ölçüde ve sitede göründüğü ölçüde (bant 403, yan sütun 250 piksel) oynatır; biçim, alternatif ve dil düğmeleri altındadır.

Film sayfasına eklenenler yalnız bant içindir ve filmin kendi karelerini değiştirmez (18 kare öncesiyle piksel piksel karşılaştırıldı):
`genisArazi` içinde isteğe bağlı `rGir`, `rVur`, `dusHiz`, `dronKat`, `parlama` ve `genisArazi.iz` ekran noktaları; `ATES_KAT` (alev ölçeği, filmde 1); `__film.tuval`, `__film.genis`, `__film.plaka`.

## Bilinmesi gerekenler

- Yeni dosyalar siteye henüz yüklenmedi (yükleme DefenseHere tarafında yapılır); 24 Aralık'ta iki alanda da ilk sürüm yayındaydı. 7 numaralı alana (ana sayfa) 830×230, 15 numaralı alana (yan sütun) 600×340 dosyası verilmelidir. İngilizce sayfada bant değişmedi; İngilizce firma tanıtım sayfasına bakılmadı. DefenseHere boyut sınırı ya da başka ölçü bildirirse `--en`, `--kalite`, `--gifkayip`, `--renk` ile yeniden üretilir.
- Canlı sayfa denemesi masaüstü Chromium ile yapıldı; telefon ve tablet genişliklerinde yalnız ölçü alındı, gerçek telefonda bakılmadı.
- Mesafeler gösterim için kısaltılmıştır (makette olduğu gibi) ve dron seçilsin diye büyük çizilir; bantta bunu söyleyen not artık yok.
- **Gemi bandı:** görüntü durağan bir konsept görseldir; kuleler dönmez, namlular yukarı bakar. Vuruş bu yüzden kulenin sağ üstünde, yakındadır ve saçma izi namlu doğrultusundan belirgin biçimde sapar. Dron koyu denizde seçilsin diye açık gri çizilir. Direkteki bayrak bantta yazı kutusunun arkasında kalır, yan sütun biçiminde kadrajın dışındadır (her gemi karesinde piksel sayımıyla denetlendi).
- **Rafineri bandı:** dron kadrajın altına düşer; yerde enkaz görünmez.
- Araç sahnesi aynalandığı için aracın kapısındaki Sterling yazısı ters durur; küçüktür ve okunmaz. Yan sütun biçiminde aracın tamamı göründüğü için kapı da görünür.
- Logo düzeni B yalnız araç sahnesi için kuruldu; gemi ve rafineri görüntüleri sola kaydırılamadığı için o düzende yeniden yerleştirilmeleri gerekir.
- Turaç logosu düşük çözünürlüklü kaynaktan gelir (`simulasyon/assets/logo-turac.png`, 384 piksel, afişten ayıklanıp büyütülmüş). Banttaki ölçüde yeterlidir; "TURAÇ" okunur, altındaki küçük yazılar ("Dış Ticaret Ltd. Şti.", "1987'den beri") okunmaz. Telefonda yan sütun 171 piksele düştüğünde logo 39 piksel kalır ve içindeki yazı da okunmaz.
- Rafineri bandının kapanışında genişleyen yazı kutusu 150 m halkasının bir kenarını örter.
- Yazı tipleri Google Fonts'tan yüklenir; render sırasında internet gerekir.
- Bağlantı adresi DefenseHere tarafında girilir; 24 Aralık'ta Türkçe sayfalardaki iki alan da `https://www.dronkalkani.com.tr/` adresine gidiyordu. İngilizce ana sayfadaki eski bant `turac.com.tr/tr/` adresine gider.
