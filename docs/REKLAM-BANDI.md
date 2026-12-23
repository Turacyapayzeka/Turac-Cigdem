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

## Reklam alanı (siteden okunan)

23 Aralık 2026'da sayfanın kaynağından okundu; DefenseHere'den ayrıca ölçü ya da boyut sınırı bildirilmedi.

- Bantlar **830×230 piksel** (iki bant 864×239 ve 864×240). Sayfada on iki bant, üçerli dört sırada durur.
- Geniş ekranda bir sırada üç bant yan yana görünür (bant yaklaşık 400 piksel genişliğe küçülür), orta ekranda iki, telefonda bir; sıra 3 saniyede bir kayar.
- Turaç'ın şu anki bandı: `Defenshere-ANTIDRONE2.webp`, hareketli WebP, 830×230, 50 kare, 5 saniye, sonsuz döngü, 295 KB; bağlantısı `https://turac.com.tr/tr/`. Sayfa kodunda 7 numaralı alan (`data-s="7"`); Türkçe sayfada ikinci sıranın, İngilizce sayfada (`/en/`) üçüncü sıranın ilk bandı. İki sayfada da aynı dosya ve aynı bağlantı kullanılıyor.
- Sitedeki diğer hareketli bantlar da WebP: 587 KB (148 kare) ve 1,35 MB (136 kare). Kalanlar durağan JPG ya da WebP. Sayfada GIF dosyası yok.

## Alternatifler

Beş bant; hepsi 830×230, 12,5 kare/sn, sonsuz döngü. Her biri Türkçe ve İngilizce, WebP ve GIF olarak `surumler/reklam-bandi/` klasöründedir (depoda durur).

| | Dosya adı (uzantısız) | İçerik | WebP | GIF |
|---|---|---|---:|---:|
| A | `dron-kalkani-830x230-A-arac-tr` · `-en` | Araç üstü. Dron Kalkanı logosu sol uçta, Turaç sağ alt köşede. 8 sn. | 307 KB | 605 KB |
| B | `dron-kalkani-830x230-B-arac-logolar-sagda-tr` · `-en` | Araç üstü. İki logo sağdaki koyu panelde; sahne sol kenardan başlar. 8 sn. | 283 KB | 600 KB |
| C | `dron-kalkani-830x230-C-gemi-tr` · `-en` | Gemi: karakol botunun havadan görünüşü; dron denize düşer. 8 sn. | 189 KB | 293 KB |
| D | `dron-kalkani-830x230-D-rafineri-tr` · `-en` | Rafineri: sütun üstündeki kule, alacakaranlık. 8 sn. | 257 KB | 585 KB |
| E | `dron-kalkani-830x230-E-uc-platform-tr` · `-en` | Araç, gemi ve rafineri art arda; yazı kutusunda platform adı. 15,6 sn. | 653 KB | 1169 KB |

Boyutlar Türkçe dosyalarındır; İngilizceler birkaç KB farklıdır. C, D ve E'de logolar A'daki düzendedir.

İlk sürüme göre ortak değişiklikler: araç ve dron yaklaşık 1,3 kat büyük (kadraj yakınlaştı, mesafeler biraz daha kısaldı);
namlu alevi ve vuruş parlaması küçültüldü (`ATES`, `PARLAMA`); yazı kutusu sabit, yalnız içindeki yazı değişiyor.

## Kurgu

Tek, sabit, geniş kadraj; maketteki düzen: bir yanda kule, öbür yandan gelen dron, "800 m" ve "150 m" işaretleri.

| Süre (sn) | Görüntü | Yazı (TR / EN) |
|---|---|---|
| 0 – 1,9 | Dron sağdan girer; 800 m işaretinin hizasından geçerken işaret yanar, dronun çevresinde hedef kutusu belirir. Kule dönmeye başlar. | 800 METREDE TESPİT EDER / DETECTS AT 800 METRES |
| 1,9 – 2,8 | Namludan drona kesikli takip çizgisi; kule dronu izler. | OTONOM TAKİP EDER / TRACKS AUTONOMOUSLY |
| 2,8 – 5,2 | Tek atış (namlu alevi, saçma izi; atış ve vuruş ağır çekimde), vuruş, dron duman bırakarak düşer; 150 m işareti yeşile döner. | 150 METREDE VURUR / DESTROYS AT 150 METRES |
| 5,2 – 8 | Kapanış. | SON 150 METRE BİZİM. · dronkalkani.com.tr / THE LAST 150 METRES ARE OURS. |

- **Araç (A, B):** filmin geniş arazi çekimi, aynalanmış (araç solda). Dronu, atışı ve düşüşü film çizer; enkaz 150 m işaretine düşer.
- **Gemi (C):** deniz broşüründen gelen karakol botu görseli (`assets/gemi.jpg`). Dron, saçmalar, vuruş ve denize düşüş (sıçrayan su) bant sayfasında çizilir. İşaretler deniz yüzeyindedir.
- **Rafineri (D):** filmin rafineri görüntüsü, aynalanmış; kule döner ve ateş eder (film çizer). Dron sağ üstten alçalır, vurulunca kadrajın altına düşer. İşaretler dronun yolundadır, etiketleri altta, kılavuz çizgisiyle bağlıdır.
- **Üç platform (E):** her sahnenin 0,8 – 5,0 saniyeleri art arda, sonuncusu kapanışa kadar; sahneler arasında düz kesme. Yazı kutusunun üstünde platform adı: ARAÇ ÜSTÜNDE, GEMİDE, RAFİNERİDE (EN: ON VEHICLES, ON SHIPS, AT REFINERIES).

İşaret etiketleri: "800 m TESPİT", "150 m İMHA" (EN: DETECT, DEFEAT). Sol altta küçük not: "3B simülasyon · ölçeksiz gösterim".

## Üretim

```bash
node render/bant.mjs --alt A            # Türkçe: .webp ve .gif  (alt: A, B, C, D, E)
node render/bant.mjs --alt C --dil en   # İngilizce
node render/bant.mjs --alt D --stills 0.5,2.5,3.45,7   # denetim kareleri (render/out/bant-D-tr/stills/)
```

- `simulasyon/bant.html` filmi (`index.html?render=1`) gizli bir çerçevede açar ve görüntüyü ondan alır. Araç için `window.__film.genis(kadraj, an, ayarlar)`: geniş arazi sahnesini çizer ve ekran noktalarını döndürür (namlu, dron, zemin noktaları, enkazın düşeceği yer). Gemi ve rafineri için `window.__film.plaka(ad, kadraj, an, ayarlar)`: görüntüyü (rafineride dönen ve ateş eden kuleyi de) çizer, görüntü oranlarını tuval noktasına çeviren işlevi döndürür.
- Alternatifler sayfada `ALTLAR` tablosundadır (`?alt=A…E`); sahnelerin yerleşimi `aracSahnesi` ve `SAHNELER` içindedir (ölçek, köşe noktası, dronun giriş ve vuruş noktaları, işaretlerin yeri, dron boyu).
- Ortak ayarlar: `Z` (zamanlama), `AGIR` (ağır çekim aralığı), `ATES` ve `PARLAMA` (alev ve parlama ölçeği), `PARCA` (üç platformlu kurgunun parçaları).
- Kareler iki kat ölçüde (1660×460) çizilir, dosyalar 830×230'a küçültülür. Zemin sabit olduğu için dosyalar küçüktür.
- GIF: ffmpeg ile tek palet (256 renk), ardından kuruluysa `gifsicle -O3 --lossy=60`. gifsicle yoksa bu adım atlanır ve GIF yaklaşık iki kat büyük çıkar (`apt-get install gifsicle`).
- Sayfa tarayıcıda da açılır (`simulasyon/` klasörü bir HTTP sunucusundan): bandı gerçek ölçüde ve masaüstündeki yaklaşık 400 piksellik ölçüde oynatır; alternatif ve dil düğmeleri altındadır.

Film sayfasına eklenenler yalnız bant içindir ve filmin kendi karelerini değiştirmez (18 kare öncesiyle piksel piksel karşılaştırıldı):
`genisArazi` içinde isteğe bağlı `rGir`, `rVur`, `dusHiz`, `dronKat`, `parlama` ve `genisArazi.iz` ekran noktaları; `ATES_KAT` (alev ölçeği, filmde 1); `__film.tuval`, `__film.genis`, `__film.plaka`.

## Bilinmesi gerekenler

- Bantlar sitede denenmedi; ölçü ve tür sayfadaki mevcut bantlardan çıkarıldı. DefenseHere boyut sınırı ya da başka ölçü bildirirse `--en`, `--kalite`, `--gifkayip`, `--renk` ile yeniden üretilir.
- Mesafeler gösterim için kısaltılmıştır (makette olduğu gibi) ve dron seçilsin diye büyük çizilir.
- **Gemi bandı:** görüntü durağan bir konsept görseldir; kuleler dönmez, namlular yukarı bakar. Vuruş bu yüzden kulenin sağ üstünde, yakındadır ve saçma izi namlu doğrultusundan yaklaşık 40° sapar. Dron koyu denizde seçilsin diye açık gri çizilir. Direkteki bayrak yazı kutusunun arkasında kalır.
- **Rafineri bandı:** dron kadrajın altına düşer; yerde enkaz görünmez.
- Araç sahnesi aynalandığı için aracın kapısındaki Sterling yazısı ters durur; bantta yaklaşık 20 piksel genişliktedir ve okunmaz.
- Logo düzeni B yalnız araç sahnesi için kuruldu; gemi ve rafineri görüntüleri sola kaydırılamadığı için o düzende yeniden yerleştirilmeleri gerekir.
- Turaç logosu düşük çözünürlüklü kaynaktan gelir (`simulasyon/assets/logo-turac.png`); bantta 56 piksel çapındadır.
- Yazı tipleri Google Fonts'tan yüklenir; render sırasında internet gerekir.
- Bağlantı adresi DefenseHere tarafında girilir; mevcut bant `turac.com.tr/tr/` adresine gider, bantlarda `dronkalkani.com.tr` yazar.
