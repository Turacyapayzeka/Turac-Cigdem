# Film sürümleri

Bu klasör filmin bütün sürümlerinin videolarını bir arada tutar. Videolar büyük olduğu için sürüm kontrolüne girmez;
her biri aşağıdaki commit'ten yeniden üretilebilir:

```
git archive <commit> | tar -x -C /tmp/surum && node /tmp/surum/render/render.mjs --out surumler/<dosya>.mp4
```

| Sürüm | Tarih | Dosya | Süre | Ses | Commit | Ne değişti |
|---|---|---|---:|---|---|---|
| v13 | 30 Aralık | `v13-uc-firma-sesli.mp4` | 88 sn | var | `6a7191f` | Ortak yapımda üç firma: Turaç, Derya Arms, Urban Savunma. Lasersan adı, kule modelindeki ve fotoğraflardaki kabartma yazı dâhil, filmden çıkarıldı. **En güncel sürüm.** |
| v12 | 30 Aralık | `v12-dron-kalkani-logolu-sesli.mp4` | 88 sn | var | `93630ac` | Açılışta, kapanışta ve köşe yazısında yalnızca "DRON KALKANI" adı ve logosu; İngilizce "DRONE SHIELD" kaldırıldı. |
| v11 | 30 Aralık | `v11-dort-firma-sesli.mp4` | 88 sn | var | `3cc757a` | Ortak yapım sahnesinden İTÜ ARC satırı çıkarıldı; dört firma ve üretim rakamları kaldı. |
| v10 | 13 Kasım | `v10-3b-kule-cekimi-sesli.mp4` | 88 sn | var | `d317e20` | Sahne 04'e gerçek kule CAD modeliyle 3B yörünge çekimi eklendi: kamera kulenin çevresinde 95 derece döner. 17 Kasım'da çekim, aynalaması düzeltilmiş modelle yenilendi (`04fb130`). |
| v9 | 13 Kasım | `v9-ortak-kurgu-sesli.mp4` | 88 sn | var | `e432c93` | Ortak kurgu: önceki konuşmanın kuralları, sloganları, beş katmanlı savunma şeması, ortak yapım sahnesi ve kapanışı bu filmle birleşti. Fotoğraflardan başka firma işaretleri ve plaka silindi. |
| v8 | 12 Kasım | `v8-sade-katman-sahnesi-sesli.mp4` | 80 sn | var | `a9f3a74` | Katman sahnesi yeniden kuruldu: gökyüzünde dört ağ katmanı, yerde iç içe kubbeler; ardından fotoğrafta en iç kubbe ve angajman. |
| v7 | 12 Kasım | `v7-3b-dron-sesli.mp4` | 80 sn | var | `438f4fd` | Dronlar 3B modelden render ediliyor. |
| v6 | 12 Kasım | `v6-3b-gemi-rafineri-sesli.mp4` | 80 sn | var | `fbcfdcf` | Gemi güvertesi ve rafineri kulesi 3B render. Ses bandı eklendi. |
| v5 | 12 Kasım | `v5-net-isaretler.mp4` | 80 sn | yok | `1d86b82` | Hedef kutuları ve etiketler netleşti. Taret kesmeleri temizlendi, katman lejantı eklendi. |
| v4 | 8 Kasım | `v4-gercekci-dronlar-ve-efektler.mp4` | 80 sn | yok | `7451936` | Fotoğraftan kesilmiş dronlar, sinematik namlu alevi, duman, enkaz, el kamerası hareketi. |
| v3 | 8 Kasım | `v3-takip-eden-taret.mp4` | 80 sn | yok | `d7195b0` | Taret fotoğraftan kesildi ve dronları izliyor. Araç, gemi, rafineri sahneleri ve hava katmanları eklendi. |
| v2 | 8 Kasım | `v2-ilk-surum-fotograf-plakalari.mp4` | 72 sn | yok | `f0035ca` | İlk film: gerçek fotoğraflar üzerine HUD ve yazılar. Taret sabit, dronlar çizim. |
| v1 | 8 Kasım | `v1-yalnizca-cizim.mp4` | 64 sn | yok | kayıtsız | Fotoğraf kullanılmadan, tamamı çizimle yapılmış ilk taslak. Kaynağı oturum kaydından kurtarıldı. |
| Deneme | 12 Kasım | `deneme-tamami-3b.mp4` | 5 sn | yok | `c5c0a6d` | Tamamı 3B deneme çekimi: fotoğraflardan kurulmuş sade taret modeli, dönen kamera. |

## 3B simülasyon filmi

18 Kasım 2026'da sıfırdan kurulan, 25 Kasım'da daha gerçekçi görüntülerle yeniden kurgulanan film: gelen dronun kulenin merceğinde yansımasıyla başlayan ve donmuş vuruşla biten açılış (31 Aralık), logolu başlık, hava savunma katmanları, arazide araç üstünden tek atışla dronun vurulması, kulenin tanıtımı, gemi güvertesi ve rafineri, logolu ve üç firmalı kapanış. Kaynak: `simulasyon/`; ayrıntı: `docs/SIMULASYON-FILMI.md`.

`oynatici-sayfasi.html`: simülasyon filminin bölüm düğmeli oynatıcı sayfasının kaynağıdır.

`galeri-sayfasi.html`: bütün sürümlerin oynatıldığı galeri sayfasının kaynağıdır (videolar ve kapak kareleri sayfayla birlikte yayınlanır, depoda değildir).

**Not (10 Aralık 2026):** MP4 dosyaları depoya girmez. Oturumun çalıştığı ortam 10 Aralık'ta yenilendi ve bu klasördeki eski videolar silindi; şu an burada yalnızca 75 ve 74 saniyelik sürümler vardır. Önceki sürümler kullanıcıya gönderilen kopyalarda durur; her biri, tabloda yazan git kaydındaki kaynaktan yeniden render edilebilir.

| Dosya | Süre | Ses | Açıklama |
|---|---:|---|---|
| `simulasyon-filmi-yeni-giris-74sn.mp4` | 74 sn | var | Yazılı. 1920×1080, 24 fps. **Güncel sürüm (31 Aralık):** açılış dron saldırısıyla başlar: dron araca dalar (HEDEF çerçevesi), kule dronu görür, vurur, vuruş havada donar. Araçlı sahnede çalılar kaldırıldı. |
| `simulasyon-filmi-yeni-giris-74sn-yazisiz.mp4` | 74 sn | var | Aynı film, anlatım yazıları kapalı. |
| `simulasyon-filmi-yeni-goruntu-74sn.mp4` | 74 sn | var | Yazılı. 1920×1080, 24 fps. 30 Aralık, görüntü yenilemesi: bütün 3B çekimler yeniden render edildi (kabartmalı arazi, ayrıntılı rafineri, hacimli bulut ve duman, hava perspektifi, ortak gün batımı rengi). Eski açılış. |
| `simulasyon-filmi-yeni-goruntu-74sn-yazisiz.mp4` | 74 sn | var | Anlatım yazıları kapalı; hedef çerçevesi, mesafe işaretleri ve logolar durur. |
| `simulasyon-filmi-sinematik-74sn.mp4` | 74 sn | var | 29 Aralık'ın sinematik sürümü (30 Aralık'taki ad ve firma düzeltmelerinden önce): gerçek 3B vuruş çekimleri, gün batımı ışığı, 2:1 sinema çerçevesi, sade göstergeler; mesafe notu üç platformda da var. |
| `simulasyon-filmi-sinematik-74sn-yazisiz.mp4` | 74 sn | var | Anlatım yazıları kapalı; hedef çerçevesi, mesafe işaretleri ve logolar durur. |
| `simulasyon-filmi-74sn.mp4` | 74 sn | var | 29 Aralık'ın ilk kurgusu; kaynağı git geçmişindedir (`0640144`): gemi ve rafineride de vuruş kuleyle aynı karede, 800 m ve 150 m işaretleri, büyük Turaç logosu ve yazılar, küçük namlu alevi. |
| `simulasyon-filmi-74sn-yazisiz.mp4` | 74 sn | var | Aynı kurgunun yazısız hâli. |
| `simulasyon-filmi-75sn.mp4`, `simulasyon-filmi-75sn-yazisiz.mp4` | 75 sn | var | 10 Aralık kurgusu: deniz bölümü deniz broşürüne göre (karakol botu, iki kule, 360° halka, mavi güverte kulesi). Kaynağı git geçmişindedir (`df7b49a`). |
| `simulasyon-filmi-73sn.mp4`, `simulasyon-filmi-73sn-yazisiz.mp4` | 73 sn | var | 8 Aralık kurgusu: ağır çekimde vuruş, kulenin 3B açılış çekimi, eski gemi güvertesi sahnesi. Kaynağı git geçmişindedir (`296b1bc`). |
| `simulasyon-filmi-70sn.mp4`, `simulasyon-filmi-70sn-yazisiz.mp4` | 70 sn | var | 25 Kasım kurgusu (yeni açılış, logolar, tek atış, dört firma), 8 Aralık'ta Türkçe "DRON KALKANI" logosuyla. Kaynağı git geçmişindedir (`4c6b5e5`). |
| `simulasyon-filmi-66sn.mp4`, `simulasyon-filmi-66sn-yazisiz.mp4` | 66 sn | var | 25 Kasım'ın ilk kurgusu: iki atış, logosuz, eski açılış. Kaynağı git geçmişindedir (`53337c8`). |
| `simulasyon-filmi-60sn.mp4`, `simulasyon-filmi-60sn-yazisiz.mp4` | 60 sn | var | 18 Kasım'daki ilk kurgu (taktik şema ağırlıklı). Kaynağı git geçmişindedir (`394572f`). |

```
node render/render.mjs --sayfa simulasyon --crf 19 --out surumler/simulasyon-filmi-yeni-goruntu-74sn.mp4
node render/render.mjs --sayfa simulasyon --sorgu temiz=1 --crf 19 --out surumler/simulasyon-filmi-yeni-goruntu-74sn-yazisiz.mp4
```

## Reklam bandı

DefenseHere için hareketli reklamlar (23–24 Aralık 2026): ana sayfadaki üçlü sıra için 830×230 (sitede yaklaşık 400 piksel görünür), firma tanıtım sayfasındaki yan sütun için 600×340 (sitede 250 piksel). Her dosya Türkçe ve İngilizce, WebP ve GIF. Kaynak: `simulasyon/bant.html`; ayrıntı: `docs/REKLAM-BANDI.md`. Dosyalar küçük olduğu için depoda durur.

| Dosya (`reklam-bandi/dron-kalkani-…`) | Süre | Açıklama |
|---|---:|---|
| `830x230-E-uc-platform-tr`, `-en` | 17,4 sn | **Ana sayfa bandı.** Araç, gemi ve rafineri art arda. Kullanıcının seçtiği. |
| `600x340-E-uc-platform-tr`, `-en` | 17,4 sn | **Yan sütun.** Aynı kurgu; üstte logolar ve yazı, altta sahne. |
| `830x230-A-arac-tr`, `-en` | 8 sn | Araç üstü; Dron Kalkanı logosu solda, Turaç sağ alt köşede. |
| `830x230-B-arac-logolar-sagda-tr`, `-en` | 8 sn | Araç üstü; iki logo sağdaki panelde. |
| `830x230-C-gemi-tr`, `-en` | 8 sn | Karakol botu; dron denize düşer. |
| `830x230-D-rafineri-tr`, `-en` | 8 sn | Rafineri kulesi, alacakaranlık. |

## Ürün filmi

Tanıtım filminden ayrı, fuar ekranı için 35 saniyelik sinematik ürün filmi (17 Kasım 2026). Kaynak: `urunfilmi/`; ayrıntı: `docs/URUN-FILMI.md`. 18 Kasım'da araç çekimi yenilendi: araç artık kullanıcının stüdyo render'ı, kule kasaya 3B olarak yerleştirildi.

| Dosya | Süre | Ses | Açıklama |
|---|---:|---|---|
| `urun-filmi-35sn.mp4` | 35 sn | var | Dört kısa yazıyla. 1920×1080, 24 fps. |
| `urun-filmi-35sn-yazisiz.mp4` | 35 sn | var | Yazısız; logo ve başlık kurguda eklenir. |

```
node render/render.mjs --sayfa urunfilmi --out surumler/urun-filmi-35sn.mp4
node render/render.mjs --sayfa urunfilmi --sorgu temiz=1 --out surumler/urun-filmi-35sn-yazisiz.mp4
```

## Bu yazışmadan önceki çalışmalar

`ilk-calismalar/` klasöründe, "Dron kalkanı simülasyonu" başlıklı önceki konuşmada yapılmış çalışmalar durur: üç etkileşimli sayfanın kopyası ve iki filmin video dosyası. Filmler, film sayfasının kendi çizicisinden kare kare alınarak üretildi; sayfadaki Dışa Aktar düğmesinin çıktısı değildir. Videolar sürüm kontrolüne girmez.

| Çalışma | Tarih | Tür | Yerel kopya | Bağlantı |
|---|---|---|---|---|
| Dron Kalkanı Vitrin | 6 Kasım | Etkileşimli 3B sayfa, gerçek taret modeli, 60 sn tur | `ilk-calismalar/2026-11-06-vitrin-3b.html` (+ `model/kule.json`), video: `2026-11-06-vitrin-3b.mp4` | https://claude.ai/artifact/WvuQjkEA245ak96Smsket2 |
| Dron Kalkanı Vitrin | 2 Kasım | Etkileşimli 3B sayfa, sade taret | `ilk-calismalar/2026-11-02-vitrin.html`, video: `2026-11-02-vitrin.mp4` | https://claude.ai/artifact/Gs282H3eU9yvDJu8gMMmWX |
| Dron Kalkanı Mühendislik Filmi | 31 Ekim | Film, 9 sahne, 55 sn, sesli | `ilk-calismalar/2026-10-31-muhendislik-filmi.mp4` | https://claude.ai/artifact/SqAWM8pSunY6wrp41DJapu |
| Dron Kalkanı Tanıtım Filmi | 28 Ekim | Film, 11 sahne, 59 sn, sesli | `ilk-calismalar/2026-10-28-tanitim-filmi.mp4` | https://claude.ai/artifact/4D2J8fx2N9SFVRJHmrajzU |
| Dron Kalkanı Simülasyonu | 28 Ekim | Etkileşimli 3B simülasyon | `ilk-calismalar/2026-10-28-simulasyon.html`, video: `2026-10-28-simulasyon.mp4` ve dikey `2026-10-28-simulasyon-dikey.mp4` | https://claude.ai/artifact/7V4VHVvJBVT8fmECVycWLt |

Yerel kopyalar three.js kitaplığını internetten yükler. `model/kule.json` taretin 3B modelidir (12 MB) ve sürüm kontrolüne girmez; aynı model `render/3d/modeller/taret.glb` olarak depoda durur.

`ilk-calismalar/kaynak/` altında iki filmin kaynakları durur: sahne betikleri ile görseller (3B kareler, kırpılmış saha fotoğrafları, teknik çizim katmanları). `ilk-calismalar/PROJE-OZETI-simulasyon-sohbeti.md`, o konuşmanın devir özetidir: ürün bilgileri ve v9'un uyduğu kurallar oradan alındı.
