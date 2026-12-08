"""Simülasyon filminin logolarını hazırlar (simulasyon/assets/).

    dk      Dron Kalkanı logosu: beyaz zemin üstündeki siyah logodan, koyu zeminde kullanılacak beyaz renkli ve
            saydam zeminli PNG. Girdi: docs/kaynak-gorseller/dron-kalkani-logo.webp (kullanıcının gönderdiği logo, 8 Aralık 2026)
    turac   Turaç logosu: afişten ayıklanmış küçük dosya (animasyon/assets/logo-turac.png, 192×176) iki kat büyütülür ve
            alt kenarda kırpık kalan dairenin eksik yayı, üst yayın ayna görüntüsüyle tamamlanır.

    python3 render/rotus/logo_hazirla.py dk
    python3 render/rotus/logo_hazirla.py turac [--model EDSR_x2.pb]      # model verilmezse bikübik büyütme
(EDSR modeli için opencv-contrib gerekir; pikap_studyo.py ile aynı.)
"""
import os, sys
import cv2, numpy as np

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); HEDEF = os.path.join(KOK, 'simulasyon', 'assets')
ARGS = sys.argv[1:]
def opt(ad, v): return ARGS[ARGS.index('--' + ad) + 1] if '--' + ad in ARGS else v

def dk(genislik=1200):
    im = cv2.imread(os.path.join(KOK, 'docs', 'kaynak-gorseller', 'dron-kalkani-logo.webp'), cv2.IMREAD_COLOR).astype(np.float32); koyuluk = 1 - im.mean(2) / 255     # siyah = 1, beyaz zemin = 0
    ys, xs = np.where(koyuluk > 0.5); pay = 12; x0, y0, x1, y1 = max(xs.min() - pay, 0), max(ys.min() - pay, 0), xs.max() + pay + 1, ys.max() + pay + 1          # logonun kutusu, dar bir payla
    alfa = np.clip((koyuluk[y0:y1, x0:x1] - 0.04) / 0.92, 0, 1); boy = round(genislik * alfa.shape[0] / alfa.shape[1]); alfa = cv2.resize(alfa, (genislik, boy), interpolation=cv2.INTER_AREA)
    png = np.dstack([np.full((boy, genislik, 3), 255, np.uint8), (alfa * 255).round().astype(np.uint8)]); yol = os.path.join(HEDEF, 'logo.png'); cv2.imwrite(yol, png); print('->', yol, genislik, 'x', boy)

def turac():
    im = cv2.imread(os.path.join(KOK, 'animasyon', 'assets', 'logo-turac.png'), cv2.IMREAD_UNCHANGED); a = im[..., 3]; model = opt('model', None)
    on = (im[..., :3].astype(np.float32) * (a[..., None] / 255.0)).round().astype(np.uint8)                 # saydam bölgelerin rengi gürültü yapmasın: renk alfayla çarpılıp büyütülür
    if model and hasattr(cv2, 'dnn_superres'):
        sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(model); sr.setModel('edsr', 2); b = sr.upsample(on); ab = sr.upsample(cv2.cvtColor(a, cv2.COLOR_GRAY2BGR))[..., 0]
    else: b = cv2.resize(on, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); ab = cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    af = ab.astype(np.float32) / 255; g = np.dstack([np.clip(b.astype(np.float32) / np.maximum(af[..., None], 0.04), 0, 255), ab.astype(np.float32)]); H, W = g.shape[:2]
    # dairenin dış kenarından merkez ve yarıçap; dosyanın altında kalan yay, merkezden geçen yatay eksene göre üst yayın aynasıdır
    dolu = ab > 40; ust = np.where(dolu.any(1))[0].min(); pts = []
    for y in range(ust, ust + 150, 3): r = np.where(dolu[y])[0]; pts += [(r.min(), y), (r.max(), y)]
    pts = np.array(pts, np.float64); A = np.c_[2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))]; cx, cy, c = np.linalg.lstsq(A, (pts ** 2).sum(1), rcond=None)[0]; R = float(np.sqrt(c + cx * cx + cy * cy))
    Hy = int(np.ceil(cy + R)) + ust; tam = np.zeros((Hy, W, 4), np.float32); tam[:H] = g
    yy, xx = np.mgrid[0:Hy, 0:W].astype(np.float32); ayna = cv2.remap(g, xx, (2 * cy - yy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    gecis = np.clip((yy - (H - 7)) / 6, 0, 1)[..., None]; tam = tam * (1 - gecis) + ayna * gecis                # son birkaç satırda yumuşak geçiş
    yol = os.path.join(HEDEF, 'logo-turac.png'); cv2.imwrite(yol, np.clip(tam, 0, 255).round().astype(np.uint8)); print('->', yol, W, 'x', Hy, '| daire merkezi', round(float(cx), 1), round(float(cy), 1), 'yarıçap', round(R, 1))

if __name__ == '__main__':
    for adim in [a for a in ARGS if a in ('dk', 'turac')] or ['dk', 'turac']: {'dk': dk, 'turac': turac}[adim]()
