"""3B simülasyon filmi, deniz bölümü: görüntüleri deniz broşüründeki iki konsept görselden hazırlar.

Girdi (docs/kaynak-gorseller/; "DronKalkani_Deniz_Brosur_TR_REVİZE-2.pdf" içinden çıkarılan gömülü görseller, 10 Aralık 2026):
    deniz-karakol-botu.png      Yeni Tip Karakol Botu, havadan; iki kule (köprüüstü tavanı ve kıç üst yapı)   1059×1486
    deniz-guverte-kulesi.png    güverte kaidesindeki deniz kulesi, ufuk ve gök                                 925×588
Çıktı (simulasyon/assets/):
    gemi.jpg        havadan görünüm, 16:9. Geminin tamamı sığsın diye sağ yana açık deniz yansıtılarak eklenir (soldaki dümen suyu yansıtılınca belli olur)
    guverte.jpg     güvertedeki kule, 16:9
    ufuk-gemi.jpg   sensör görüntüsünün arka planı: güverte görselindeki gök ve ufuk
    sahne.json      'gemi' ve 'guverte' kayıtları (kule ve namlu konumları görüntünün oranıdır)
Adımlar tek tek de çalışır: hava | guverte | ufuk | sahne

Kaynak görseller küçüktür; EDSR modeliyle dört kat büyütülür (model verilmezse bikübik).
    PYTHONPATH=<opencv-contrib> python3 render/rotus/sim_deniz.py --model EDSR_x4.pb
"""
import os, sys, json
import cv2, numpy as np

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); KAYNAK = os.path.join(KOK, 'docs', 'kaynak-gorseller'); HEDEF = os.path.join(KOK, 'simulasyon', 'assets')
ARGS = sys.argv[1:]
def opt(ad, v): return ARGS[ARGS.index('--' + ad) + 1] if '--' + ad in ARGS else v

HAVA = dict(sag=200, ust=508, boy=708)          # havadan görünümün kadrajı (kaynak pikseli): sağa eklenen deniz, üst kenar, yükseklik
GUVERTE = dict(ust=34, boy=520)                 # güverte görselinin 16:9 kadrajı
UFUK = (0, 165, 360, 202)                       # güverte görselinde gök, korkuluk ve ufuk (kulenin solu): x, y, en, boy

def buyut(im, kat=4):
    model = opt('model', None)
    if model and hasattr(cv2, 'dnn_superres'):
        sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(model); sr.setModel('edsr', kat); return sr.upsample(im)
    return cv2.resize(im, None, fx=kat, fy=kat, interpolation=cv2.INTER_CUBIC)

def yaz(ad, im, q=92): yol = os.path.join(HEDEF, ad); cv2.imwrite(yol, im, [cv2.IMWRITE_JPEG_QUALITY, q]); print('->', ad, im.shape[1], 'x', im.shape[0])

# kulelerin ve namluların görüntüdeki yerleri (kaynak görselde elle ölçüldü). Havadan görünümde bir metrenin karşılığı geminin
# ölçülerinden çıkarıldı: boy 55,75 m (kıç ortası → pruva), en 8,85 m (kıç köşeleri arası)
HAVA_KULE = [(517, 759), (344, 696)]            # 1 köprüüstü tavanı, 2 kıç üst yapı: kule başlarının kaynak pikseli
HAVA_BAS, HAVA_SANCAK = (12.66, 9.36), (9.15, -2.03)   # bir metre: baş yönünde ve sancak yönünde kaynak pikseli
SAHNE_GUVERTE = dict(kule=[0.555, 0.36], namlu=[[0.415, 0.125], [0.678, 0.125]], atesler=[[-0.162, -0.987], [0.098, -0.995]],      # namluların ucu ve ekrandaki yönü
                     kovan=[[0.44, 0.44], [0.665, 0.44]], halka=[0.555, 0.645], dn=0.054)                                              # kovan çıkışı, kamera halkası, ölçü (0,3 m'nin görüntü genişliğine oranı)

def sahne():
    H = HAVA; en, boy = 1059 + H['sag'], H['boy']; yol = os.path.join(HEDEF, 'sahne.json'); S = json.load(open(yol))
    S['gemi'] = dict(kule=[[round(x / en, 4), round((y - H['ust']) / boy, 4)] for x, y in HAVA_KULE], a=[round(HAVA_BAS[0] / en, 6), round(HAVA_BAS[1] / boy, 6)], b=[round(HAVA_SANCAK[0] / en, 6), round(HAVA_SANCAK[1] / boy, 6)])
    S['guverte'] = SAHNE_GUVERTE; json.dump(S, open(yol, 'w'), indent=1); print('sahne.json: gemi', S['gemi'])

def hava():
    im = cv2.imread(os.path.join(KAYNAK, 'deniz-karakol-botu.png')); H = HAVA; k = cv2.copyMakeBorder(im[H['ust']:H['ust'] + H['boy']], 0, 0, 0, H['sag'], cv2.BORDER_REFLECT_101)
    yaz('gemi.jpg', cv2.resize(buyut(k), (3840, 2160), interpolation=cv2.INTER_AREA)); return k.shape[1], k.shape[0]

def guverte():
    im = cv2.imread(os.path.join(KAYNAK, 'deniz-guverte-kulesi.png')); G = GUVERTE; k = im[G['ust']:G['ust'] + G['boy']]
    yaz('guverte.jpg', cv2.resize(buyut(k), (2880, 1620), interpolation=cv2.INTER_AREA))

def ufuk():
    im = cv2.imread(os.path.join(KAYNAK, 'deniz-guverte-kulesi.png')); x, y, w, h = UFUK; u = cv2.resize(buyut(im[y:y + h, x:x + w]), (1920, 1080), interpolation=cv2.INTER_AREA); yaz('ufuk-gemi.jpg', cv2.GaussianBlur(u, (0, 0), 1.6), 90)

if __name__ == '__main__':
    for adim in [a for a in ARGS if a in ('hava', 'guverte', 'ufuk', 'sahne')] or ['hava', 'guverte', 'ufuk', 'sahne']: {'hava': hava, 'guverte': guverte, 'ufuk': ufuk, 'sahne': sahne}[adim]()
