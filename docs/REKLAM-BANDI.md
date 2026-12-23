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

## Reklam alanı (siteden okunan)

23 Aralık 2026'da sayfanın kaynağından okundu; DefenseHere'den ayrıca ölçü ya da boyut sınırı bildirilmedi.

- Bantlar **830×230 piksel** (iki bant 864×239 ve 864×240). Sayfada on iki bant, üçerli dört sırada durur.
- Geniş ekranda bir sırada üç bant yan yana görünür (bant yaklaşık 400 piksel genişliğe küçülür), orta ekranda iki, telefonda bir; sıra 3 saniyede bir kayar.
- Turaç'ın şu anki bandı: `Defenshere-ANTIDRONE2.webp`, hareketli WebP, 830×230, 50 kare, 5 saniye, sonsuz döngü, 295 KB; bağlantısı `https://turac.com.tr/tr/`. Sayfa kodunda 7 numaralı alan (`data-s="7"`); Türkçe sayfada ikinci sıranın, İngilizce sayfada (`/en/`) üçüncü sıranın ilk bandı. İki sayfada da aynı dosya ve aynı bağlantı kullanılıyor.
- Sitedeki diğer hareketli bantlar da WebP: 587 KB (148 kare) ve 1,35 MB (136 kare). Kalanlar durağan JPG ya da WebP. Sayfada GIF dosyası yok.

## Kurgu

Tek, sabit, geniş kadraj; maketteki düzen: solda kuleli araç, sağdan gelen dron, zeminde "800 m" ve "150 m" işaretleri.
Sol blokta Dron Kalkanı logosu ile altında Turaç logosu her karede durur. 8 saniye, 12,5 kare/sn, sonsuz döngü.

| Süre (sn) | Görüntü | Yazı (TR / EN) |
|---|---|---|
| 0 – 1,9 | Dron sağ üstten girer; 800 m işaretinin üstünden geçerken işaret yanar, dronun çevresinde hedef kutusu belirir. Kule dönmeye başlar. | 800 METREDE TESPİT EDER / DETECTS AT 800 METRES |
| 1,9 – 2,8 | Namludan drona kesikli takip çizgisi; kule dronu izler. | OTONOM TAKİP EDER / TRACKS AUTONOMOUSLY |
| 2,8 – 5,2 | Tek atış (namlu ateşi, saçma izi; atış ve vuruş ağır çekimde), vuruş parlaması, dron duman bırakarak 150 m işaretine düşer; işaret yeşile döner. | 150 METREDE VURUR / DESTROYS AT 150 METRES |
| 5,2 – 8 | Enkaz 150 m işaretinde. | SON 150 METRE BİZİM. · dronkalkani.com.tr / THE LAST 150 METRES ARE OURS. |

İşaret etiketleri: "800 m TESPİT", "150 m İMHA" (EN: DETECT, DEFEAT). Alt köşede küçük not: "3B simülasyon · ölçeksiz gösterim".

## Dosyalar

`surumler/reklam-bandi/` (depoda durur):

| Dosya | Boyut | Not |
|---|---:|---|
| `dron-kalkani-830x230-tr.webp` | 262 KB | Türkçe. Sitedeki bantlarla aynı tür; önerilen dosya. |
| `dron-kalkani-830x230-tr.gif` | 509 KB | Türkçe, GIF istenirse. |
| `dron-kalkani-830x230-en.webp` | 263 KB | İngilizce sayfa için. |
| `dron-kalkani-830x230-en.gif` | 509 KB | İngilizce, GIF istenirse. |

Hepsi 830×230, 100 kare, 8,0 saniye, sonsuz döngü.

## Üretim

```bash
node render/bant.mjs              # Türkçe: .webp ve .gif
node render/bant.mjs --dil en     # İngilizce
node render/bant.mjs --stills 0.5,2.3,3.3,7   # denetim kareleri (render/out/bant-tr/stills/)
```

- `simulasyon/bant.html` filmi (`index.html?render=1`) gizli bir çerçevede açar ve filmin geniş arazi sahnesini kendi kadrajı ve zamanlamasıyla çizdirir (`window.__film.genis(kadraj, an, ayarlar)`). Bu çağrı ekran noktalarını da döndürür (namlu, dron, zemin noktaları, enkazın düşeceği yer); işaretler, hedef kutusu ve takip çizgisi bunlarla yerleşir.
- Sahne aynalanarak çizilir: filmde dron soldan gelir, makette ve bantta sağdan.
- Bant için ayarlar `bant.html` içinde: `SAHNE` (dron ölçeği 2 kat, vuruş uzaklığı, düşüş hızı), `Z` (zamanlama), `AGIR` (ağır çekim aralığı), `KY`/`KH` (film karesinden alınan şerit), `RENK` (kum tonu).
- Kareler iki kat ölçüde (1660×460) çizilir, dosyalar 830×230'a küçültülür. Zemin sabit olduğu için dosyalar küçüktür.
- GIF: ffmpeg ile tek palet (256 renk), ardından kuruluysa `gifsicle -O3 --lossy=60`. gifsicle yoksa bu adım atlanır ve GIF yaklaşık 1,1 MB çıkar (`apt-get install gifsicle`).
- Sayfa tarayıcıda da açılır (`simulasyon/` klasörü bir HTTP sunucusundan): bandı gerçek ölçüde ve masaüstündeki yaklaşık 400 piksellik ölçüde oynatır; `?dil=en` İngilizce sürümdür.

Film sayfasına eklenenler yalnız bant içindir ve filmin kendi karelerini değiştirmez (18 kare öncesiyle piksel piksel karşılaştırıldı):
`genisArazi` içinde isteğe bağlı `rGir`, `rVur`, `dusHiz`, `dronKat` ve `genisArazi.iz` ekran noktaları; `__film.tuval` ve `__film.genis`.

## Bilinmesi gerekenler

- Bant sitede denenmedi; ölçü ve tür sayfadaki mevcut bantlardan çıkarıldı. DefenseHere boyut sınırı ya da başka ölçü bildirirse `--en`, `--kalite`, `--gifkayip`, `--renk` ile yeniden üretilir.
- Mesafeler gösterim için kısaltılmıştır (makette olduğu gibi): araç ile işaretler arası gerçek ölçekte değildir; dron da küçük ölçüde seçilsin diye büyük çizilir.
- Sahne aynalandığı için aracın kapısındaki Sterling yazısı ters durur; bantta yaklaşık 15 piksel genişliktedir ve okunmaz.
- Turaç logosu düşük çözünürlüklü kaynaktan gelir (`simulasyon/assets/logo-turac.png`); bantta 62 piksel çapındadır.
- Yazı tipleri Google Fonts'tan yüklenir; render sırasında internet gerekir.
- Bağlantı adresi DefenseHere tarafında girilir; mevcut bant `turac.com.tr/tr/` adresine gider, bantta `dronkalkani.com.tr` yazar.
