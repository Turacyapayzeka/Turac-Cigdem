"""Araç görüntülerini gün batımı ışığına geçirir (sinematik sürüm).

Aracın kendi görüntüsü (kullanıcının stüdyo render'ı, markası ve kamuflajı) değiştirilmez; üstüne ışık oranı çarpılır:
aynı kamera ve aynı arazi Blender'da iki ışıkla render edilir (render/3d/sinema.py isik), oran = gün batımı / kapalı hava.
Aracın üç boyutlu karşılığı kullanıcının aracıyla birebir aynı olmadığından araç bölgesinde oran yumuşatılır.

Girdi:  render/out/sinema/isik/{genis,yakin,uzak}-{aksam,kapali}.exr, uzak-kapali.jpg; render/out/sinema/dron/ustNN.png
Çıktı:  simulasyon/assets/aksam/  arac.jpg, arac-genis.jpg, arac-uzak.jpg, kare/arac-genis/pNN.jpg, kare/arac/pNN.jpg, dron/ustNN.webp, gemi.jpg, guverte.jpg, deniz-maske.png, klip/<çekim>/NNN.webp, klip/klip.json
        (eski görüntüler yerinde durur; reklam bandı onları kullanır)
    python3 render/rotus/sinema_isik.py [genis] [yakin] [uzak] [dron] [gemi] [kareler]
"""
import os, sys, glob, json
import cv2, numpy as np, OpenEXR                       # pip install opencv-python-headless OpenEXR
KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); VAR = os.path.join(KOK, 'simulasyon', 'assets'); HEDEF = os.path.join(VAR, 'aksam'); ISIK = os.path.join(KOK, 'render', 'out', 'sinema', 'isik')
KARELER = os.path.join(KOK, 'render', 'out', 'sinema2')          # 3B çekimlerin kareleri (sinema.py --cikti render/out/sinema2)
S = json.load(open(os.path.join(VAR, 'sahne.json')))
oku = lambda p: cv2.imread(p).astype(np.float32) / 255
def yaz(p, im, q=93): os.makedirs(os.path.dirname(p), exist_ok=True); cv2.imwrite(p, (np.clip(im, 0, 1) * 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])
GUC, SOG = 1.95, np.array([1.10, 1.0, 0.96], np.float32)                  # genel parlaklık; gölgelerdeki soğuk tonun payı (BGR)
SICAK = np.array([0.74, 1.0, 1.17], np.float32)                           # güneş alan yerlerde altın ton (BGR)

ARAC = [(0.5425, 0.6428), (0.5439, 0.5967), (0.5535, 0.5886), (0.5966, 0.5313), (0.6057, 0.5175), (0.6353, 0.4731), (0.6557, 0.4731), (0.683, 0.4626), (0.7103, 0.4674), (0.7303, 0.5014), (0.7316, 0.5539), (0.7289, 0.5862), (0.718, 0.5975), (0.7057, 0.5959), (0.6585, 0.663), (0.6521, 0.701), (0.6376, 0.7179), (0.6239, 0.709), (0.6103, 0.7147), (0.5876, 0.705), (0.5671, 0.6848), (0.5466, 0.6622)]      # aracın dış çizgisi (arac-genis.jpg, görüntünün oranı)

def arac_maskesi(ad, w, h):
    """Aracın dış çizgisi üç görüntüde de aynıdır: yakın plan kulenin çevresinde büyütülmüş, uzak plan ortada dörtte bire küçülmüş hâlidir."""
    g, y = S['arac_genis'], S['arac']; u = lambda n: float(np.hypot((n[0][0] - n[1][0]) * 16, (n[0][1] - n[1][1]) * 9)); OR = u(y['namlu']) / u(g['namlu']); P = np.array(ARAC)
    if ad == 'yakin': P = np.array(y['kule']) + (P - np.array(g['kule'])) * OR
    if ad == 'uzak': P = 0.5 + (P - 0.5) / 4
    m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [(P * [w, h] * 16).round().astype(np.int32)], 255, cv2.LINE_AA, 4); return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), {'genis': 1.4, 'yakin': 3.0, 'uzak': 0.6}[ad])[..., None]

def exr(p):
    with OpenEXR.File(p) as f: K = f.channels(); k = next(iter(K)); return (K[k].pixels[..., :3][..., ::-1] if len(K) == 1 else np.stack([K[next(q for q in K if q.split('.')[-1] == h)].pixels for h in 'BGR'], -1)).astype(np.float32)

def oran(ad, H, W, arac_yumusat=5.0):
    G, O = (exr(os.path.join(ISIK, f'{ad}-{h}.exr')) for h in ('aksam', 'kapali')); e = 0.012; r = (G + e) / (O + e); h, w = r.shape[:2]
    # araç bölgesi: kapalı hava render'ında zeminden ayrılan yer (doygunluk ve koyuluk), genişletilip yumuşatılır
    k = S['arac_genis']['kule'] if ad != 'yakin' else S['arac']['kule']; m = np.zeros((h, w), np.float32); olc = {'genis': 1.0, 'uzak': 0.25, 'yakin': 2.85}[ad]; cx, cy = (k if ad != 'uzak' else [0.5 + (k[0] - 0.5) / 4, 0.5 + (k[1] - 0.5) / 4])
    cv2.ellipse(m, (int((cx + 0.028 * olc) * w), int((cy + 0.035 * olc) * h)), (int(0.115 * olc * w), int(0.10 * olc * w)), -32, 0, 360, 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), 6 * olc + 1)[..., None]
    yum = cv2.GaussianBlur(cv2.bilateralFilter(np.clip(r, 0, 2.5), 9, 0.5, arac_yumusat * olc), (0, 0), arac_yumusat * 0.35 * max(olc, 0.5)); r = r * (1 - m) + yum * m
    # aracın dibindeki temas gölgesi özgün görüntüde zaten var: oran açık zeminin oranını aşarsa parlak bir hale oluşur, bu yüzden sınırlanır
    acik = np.median(r.reshape(-1, 3), 0); ma = arac_maskesi(ad, w, h); sinir = acik * (1.03 + 0.62 * ma); r = np.where(r > sinir * 0.8, sinir - sinir * 0.2 * np.exp(-(r - sinir * 0.8) / (sinir * 0.2)), r)
    isikli = cv2.GaussianBlur(np.clip(r.mean(-1) / acik.mean(), 0, 1), (0, 0), 1.2)[..., None]; r = r * (1 + (SICAK - 1) * isikli)
    return np.clip(cv2.resize(r.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC), 0.02, 3.0)

def ton(L):
    """Doğrusal ışıktan ekrana: yumuşak omuz, gölgede hafif soğuk ton."""
    L = L * GUC; Y = L.mean(-1, keepdims=True); L = L * (SOG + (1 - SOG) * np.clip(Y / 0.22, 0, 1)); x = np.maximum(L, 0); return np.clip((x * (1 + x / 2.6)) / (1 + x), 0, 1) ** (1 / 2.2) * 1.12

def arac_alfa(ad, W, H):
    """Aracın saydamlığı (arac-maske.png, yakın planın yarı boyunda): geniş ve uzak plan aynı maskenin küçülmüş hâlidir."""
    g, y = S['arac_genis'], S['arac']; u = lambda n: float(np.hypot((n[0][0] - n[1][0]) * 16, (n[0][1] - n[1][1]) * 9)); o = u(y['namlu']) / u(g['namlu']); m = cv2.imread(os.path.join(KOK, 'render', 'rotus', 'arac-maske.png'), 0).astype(np.float32) / 255; h, w = m.shape
    m = yumusak(cv2.GaussianBlur(m, (0, 0), 1.5), 0.42, 0.80)                     # testere dişi gider, kenar bir piksel içeri çekilir
    f = {'yakin': 1.0, 'genis': 1 / o, 'uzak': 0.25 / o}[ad]; yk, gk = np.array(y['kule']), np.array(g['kule']); gk = 0.5 + (gk - 0.5) / 4 if ad == 'uzak' else yk if ad == 'yakin' else gk
    if f < 0.6: m = cv2.GaussianBlur(m, (0, 0), 0.32 * (w / W) / f)
    return np.clip(cv2.warpAffine(m, np.float32([[f * W / w, 0, (gk[0] - yk[0] * f) * W], [0, f * H / h, (gk[1] - yk[1] * f) * H]]), (W, H), flags=cv2.INTER_LINEAR), 0, 1)[..., None]
def yeni_zemin(ad, W, H):
    """Kabartmalı arazi (sinema.py zemin), 3B çekimlerle aynı renk düzeninde. Aracın dibine, maskenin kenarı boyunca yumuşak bir temas gölgesi eklenir."""
    G = np.maximum(exr(os.path.join(ISIK, f'zemin-{ad}.exr')), 0); G = cv2.resize(G, (W, H), interpolation=cv2.INTER_CUBIC) if G.shape[1] != W else G; return np.clip(ton(np.maximum(G, 0) * ZEMIN_GUC), 0, 1)
ZEMIN_GUC = np.array([1.0, 1.0, 1.0], np.float32) * 1.9          # zeminin parlaklığı aracın ışığına göre
def doku(im): return keskin(np.clip(im, 0, 1), 0.45)
def genis():
    P = oku(os.path.join(VAR, 'arac-genis.jpg')); H, W = P.shape[:2]; r = oran('genis', H, W); Z = doku(yeni_zemin('genis', W, H)); A = arac_alfa('genis', W, H); im = ton(P ** 2.2 * r); yaz(os.path.join(HEDEF, 'arac-genis.jpg'), Z * (1 - A) + im * A)
    # kule pozları: aracın dışına taşan namlu, pozların ortancasından (hareketsiz zemin) ayrılan koyu piksellerdir
    k = S['arac_genis']['kutu']; x0, y0 = int(round(k[0] * W)), int(round(k[1] * H)); L = sorted(glob.glob(os.path.join(VAR, 'kare', 'arac-genis', 'p*.jpg'))); O = [oku(f) for f in L]; h, w = O[0].shape[:2]; s_ = (slice(y0, y0 + h), slice(x0, x0 + w)); orta = np.median(np.stack(O[::2]), 0); govde = arac_alfa('genis', W, H)[s_]; sabit = _govde_alfa(govde)
    for f, p in zip(L, O):
        d = cv2.GaussianBlur(np.maximum(orta - p, 0).max(-1), (0, 0), 0.7); n = yumusak(d, 0.10, 0.24); n *= (cv2.dilate((n > 0.5).astype(np.uint8), np.ones((5, 5))) > 0); a = np.maximum(sabit, n[..., None]); yaz(os.path.join(HEDEF, 'kare', 'arac-genis', os.path.basename(f)), Z[s_] * (1 - a) + ton(p ** 2.2 * r[s_]) * a, 92)
def _govde_alfa(a):
    """Kulenin sıfır pozundaki namlular maskeden silinir (öteki pozlarda yerleri zemindir)."""
    m = (a[..., 0] > 0.5).astype(np.uint8); ac = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))); yakin_ = cv2.GaussianBlur(cv2.dilate(ac, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 0.8)[..., None]; return a * np.clip(yakin_ * 1.6, 0, 1)
def yakin():
    P = oku(os.path.join(VAR, 'arac.jpg')); H, W = P.shape[:2]; r = oran('yakin', H, W); A = arac_alfa('yakin', W, H); yaz(os.path.join(HEDEF, 'arac.jpg'), doku(yeni_zemin('yakin', W, H)) * (1 - A) + ton(P ** 2.2 * r) * A)

def uzak():
    W, H = 3200, 1800; w, h = W // 4, H // 4; x0, y0 = (W - w) // 2, (H - h) // 2; Z = doku(yeni_zemin('uzak', W, H)); a = np.zeros_like(Z); a[y0:y0 + h, x0:x0 + w] = cv2.resize(oku(os.path.join(HEDEF, 'arac-genis.jpg')), (w, h), interpolation=cv2.INTER_AREA); A = arac_alfa('uzak', W, H); yaz(os.path.join(HEDEF, 'arac-uzak.jpg'), Z * (1 - A) + a * A, 90)
def dron():
    os.makedirs(os.path.join(HEDEF, 'dron'), exist_ok=True)
    for f in sorted(glob.glob(os.path.join(KOK, 'render', 'out', 'sinema', 'dron', 'ust*.png'))): cv2.imwrite(os.path.join(HEDEF, 'dron', os.path.basename(f)[:-4] + '.webp'), cv2.imread(f, cv2.IMREAD_UNCHANGED), [cv2.IMWRITE_WEBP_QUALITY, 90])

def bacalar(p, _t={}):
    """Rafineri sensör görüntüsünün arkasındaki odak dışı kuleler: rafineri çekiminin ilk karesinden kırpılır, bulanıklaştırılır, göğe oranı çarpan olarak döner; p ile yavaşça kayar."""
    if not _t:
        im = lin(oku(os.path.join(KARELER, 'tesis-vurus', 'k000.jpg'))); H, W = im.shape[:2]; k = cv2.resize(im[int(0.03 * H):int(0.57 * H), :int(0.54 * W)], (2080, 1170), interpolation=cv2.INTER_CUBIC); Y = np.minimum(k.mean(-1), np.percentile(k.mean(-1), 85, axis=1, keepdims=True) * 1.05)
        gok = cv2.GaussianBlur(np.percentile(Y, 80, axis=1, keepdims=True).astype(np.float32), (1, 0), sigmaX=0.1, sigmaY=60); _t['T'] = cv2.GaussianBlur(np.clip(Y / np.maximum(gok, 1e-3), 0.0, 1.0).astype(np.float32), (0, 0), 24)
    x = 20 + int(round(110 * p)); return (0.30 + 0.70 * _t['T'][45:1125, x:x + 1920])[..., None]
def keskin(im, guc=0.35):
    """Küçük render boyutundan büyütülen karede ince ayrıntıyı geri getirir (gürültüyü artırmadan)."""
    d = im - cv2.GaussianBlur(im, (0, 0), 1.3); return np.clip(im + guc * np.sign(d) * np.maximum(np.abs(d) - 0.004, 0), 0, 1)
def isima_kat(L, guc, kucuk=1.0):
    """Bloom: lamba, güneş parlaması, kıvılcım ve dronun kırmızı ışığı çevresine dört ölçekte ışık yayılır; geniş ölçek sıcak, dar ölçek ışığın kendi rengindedir."""
    Y = L @ np.array([0.0722, 0.7152, 0.2126], np.float32); az = L.min(-1); ust = cv2.morphologyEx(az, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))); kirmizi = np.clip((L[..., 2] - np.maximum(L[..., 0], L[..., 1]) - 0.38) * 3, 0, 1) * yumusak(L[..., 2], 0.75, 0.95)
    nokta = np.maximum(yumusak(az, 0.70, 0.93) * yumusak(ust, 0.30, 0.55), kirmizi)[..., None] * kucuk      # beyaza ulaşan küçük lambalar ve kırmızı uyarı ışıkları; yapıların arasından görünen gök sayılmaz
    P = L * nokta; S = L * yumusak(Y, 0.55, 0.98)[..., None]; k = lambda im, o, sg: cv2.resize(cv2.GaussianBlur(cv2.resize(im, None, fx=1 / o, fy=1 / o, interpolation=cv2.INTER_AREA), (0, 0), sg / o), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC)
    B = 0.9 * k(P, 1, 3.0) + 1.9 * k(P, 2, 11) + 2.8 * k(P, 4, 34) + (0.10 * k(S, 4, 22) + 0.13 * k(S, 8, 80)) * np.array([0.72, 0.95, 1.12], np.float32); return np.maximum(B, 0) * guc
def renk_duzeni(L, isik, doygun, kont, isima, kucuk=1.0):
    """Bütün 3B çekimlerin ortak renk düzeni: ışıma, soğuk gölge, sıcak ışık, aynı karşıtlık. L: doğrusal BGR; döner: ekran değeri."""
    L = L * isik; L = 1 - (1 - np.clip(L, 0, 1)) * (1 - np.clip(isima_kat(L, isima, kucuk), 0, 1)); Y = L.mean(-1, keepdims=True); L = Y + (L - Y) * doygun; g = yumusak(Y, 0.015, 0.42); L = L * (g * np.array([0.91, 1.0, 1.055], np.float32) + (1 - g) * np.array([1.15, 1.0, 0.91], np.float32)); return np.clip(egri(ekran(L), kont), 0, 1)
def ufuk_rengi(H):
    """Uzun odaklı sensör görüntüsünde göğün derinliği: ufukta sıcak, yukarıda soğuk."""
    q = yumusak(np.linspace(0, 1, H, dtype=np.float32)[:, None, None], 0.02, 0.66); return np.array([1.12, 0.86, 0.74], np.float32) * (1 - q) + np.array([0.84, 0.80, 1.10], np.float32) * q
SAYDAM = ('giris-saldiri',)                              # saydam zeminli diziler: sayfada bir görüntünün üstüne biner
def saydam_kare(y, isik, doygun, kont):
    """Saydam zeminli dron karesi. Dönen pervanelerin noktalı saydamlığı yumuşatılır; gövdenin kenarı keskin kalır."""
    im = cv2.imread(y, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; a = im[..., 3:]; L = lin(im[..., :3]) * a      # ön çarpımlı
    ga, gL = cv2.GaussianBlur(a, (0, 0), 2.0)[..., None], cv2.GaussianBlur(L, (0, 0), 2.0); m = 1 - yumusak(cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3))), (0, 0), 1.2)[..., None], 0.35, 0.75); a = a * (1 - m) + np.minimum(ga * 1.7, 1) * m; L = L * (1 - m) + gL * 1.7 * m      # dönen kanatlar seçilsin diye biraz koyu
    c = renk_duzeni(L / np.maximum(a, 1e-3), isik, doygun, kont, 0.0, 0.0); return (np.dstack([c, np.clip(a, 0, 1)]) * 255).round().astype(np.uint8)
def kareler():
    """3B çekimlerin karelerini renk düzeniyle WebP'ye çevirir ve ekran konumlarını tek dosyada toplar. SINEMA_EKSIK=1: eksik karelerin yerine en yakınını koyar (yalnızca deneme için)."""
    G = KARELER; eksik = os.environ.get('SINEMA_EKSIK') == '1'; J = {}
    y = os.path.join(HEDEF, 'klip', 'klip.json'); eski = json.load(open(y)) if os.path.exists(y) else {}      # kareler <çekim> …: yalnızca o çekimler yenilenir
    for ad, (n, isik, doygun, kont, isima, kucuk) in KLIP.items():
        if set(sys.argv) & set(KLIP) and ad not in sys.argv: J[ad] = eski.get(ad, {'n': n}); continue
        yer = os.path.join(G, ad); var_ = sorted(int(f[1:4]) for f in os.listdir(yer) if f[0] == 'k') if os.path.isdir(yer) else []; hedef = os.path.join(HEDEF, 'klip', ad); os.makedirs(hedef, exist_ok=True)
        if not eksik and (not var_ or [i for i in range(n) if i not in var_]): raise SystemExit(f'{ad}: eksik kare var')
        for i in range(n):
            if not var_: break
            y = os.path.join(yer, f'k{min(var_, key=lambda q: abs(q - i)):03d}' + ('.png' if ad in SAYDAM else '.jpg')); c = os.path.join(hedef, f'{i:03d}.webp')
            if os.path.exists(c) and not eksik and os.path.getmtime(c) > os.path.getmtime(y): continue
            if ad in SAYDAM: cv2.imwrite(c, saydam_kare(y, isik, doygun, kont), [cv2.IMWRITE_WEBP_QUALITY, 88]); continue
            im = oku(y); im = im if im.shape[1] == 1920 else np.clip(cv2.resize(im, (1920, 1080), interpolation=cv2.INTER_LANCZOS4), 0, 1); im = keskin(im); L = lin(im)
            if ad == 'sensor-tesis': L = L * bacalar(i / n)
            if ad.startswith('sensor'): L = L * ufuk_rengi(L.shape[0])
            kk = kucuk
            if ad == 'tesis-kule' and i < 10: kk = np.full((1080, 1920, 1), kucuk, np.float32); kk[130:640, 1480:1860] = 0      # kulenin aralığından görünen gök lamba sanılmasın
            cv2.imwrite(c, (renk_duzeni(L, isik, doygun, kont, isima, kk) * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 84])
        j = os.path.join(G, ad + '.json'); J[ad] = dict({'n': n}, **(json.load(open(j)) if os.path.exists(j) else {}))
    json.dump(J, open(os.path.join(HEDEF, 'klip', 'klip.json'), 'w'), separators=(',', ':'))
# çekim: (kare sayısı, parlaklık, doygunluk, karşıtlık, ışıma, küçük ışıkların ışıması)
KLIP = {'giris-saldiri': (44, 1.25, 1.06, 0.30, 0.0, 0.0), 'giris-mercek': (42, 1.18, 1.08, 0.36, 0.6, 0.0), 'giris-kule': (27, 1.06, 1.08, 0.40, 0.8, 0.4), 'giris-donmus': (50, 1.02, 1.16, 0.42, 0.9, 0.8), 'kule': (55, 1.08, 1.06, 0.38, 0.8, 0.5), 'vurus': (40, 0.95, 1.18, 0.42, 1.0, 0.8), 'sensor-arazi': (29, 1.0, 1.12, 0.40, 0.7, 0.0), 'sensor-tesis': (24, 1.0, 1.12, 0.40, 0.7, 0.0), 'tesis-genel': (48, 1.0, 1.10, 0.44, 1.0, 1.0), 'tesis-kule': (36, 1.04, 1.10, 0.44, 1.0, 1.0), 'tesis-vurus': (152, 1.0, 1.10, 0.44, 1.0, 1.0)}

lin = lambda x: np.clip(x, 0, 1) ** 2.2
ekran = lambda x: np.clip(x, 0, None) ** (1 / 2.2)
def yumusak(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def egri(x, k=0.25): x = np.clip(x, 0, 1); return x * (1 - k) + (x * x * (3 - 2 * x)) * k
def dikis(A, B):
    """Üst üste binen iki parçanın arasında, farkın en az olduğu yoldan geçen düşey dikişin maskesi (1: B)."""
    E = np.abs(cv2.GaussianBlur(A, (0, 0), 1.5) - cv2.GaussianBlur(B, (0, 0), 1.5)).sum(-1) + 0.02; H, W = E.shape; C = E.copy()
    for y in range(1, H): q = np.pad(C[y - 1], 1, constant_values=1e9); C[y] += np.minimum(np.minimum(q[:-2], q[1:-1]), q[2:])
    m = np.zeros((H, W), np.float32); x = int(C[-1].argmin())
    for y in range(H - 1, -1, -1):
        if y < H - 1: a = max(0, x - 1); x = a + int(C[y, a:x + 2].argmin())
        m[y, x:] = 1
    return cv2.GaussianBlur(m, (0, 0), 3)[..., None], float(C[-1].min()) / H
def deniz_uzat(P):
    """gemi.jpg'nin sağ yanı ayna görüntüsüdür (dalgalar simetrik, sağ altta ikinci bir burun). Orası aynı görüntünün temiz deniz parçalarıyla, çevrilmeden ve dikiş yeri aranarak doldurulur."""
    EKSEN, BIN, ORT = 3228, 170, 1040; x0 = EKSEN - BIN; en = 3840 - x0; P = P.copy(); alt = lambda im, sg: cv2.GaussianBlur(im, (0, 0), sg)
    def parca(y0, y1, xs, ys, komsu):      # kaynak yerlerinden dikişi en ucuz olanı seçer; geniş ölçekli parlaklığı hedefe uydurur
        iyi = None; hedef = alt(P[:, x0 - 300:x0 + BIN].mean(1, keepdims=True).repeat(2, 1), 120)[y0:y1, :1]
        for sx in xs:
            for sy in ys:
                k = P[sy:sy + y1 - y0, sx:sx + en]; k = k * (hedef / np.maximum(alt(k.mean(1, keepdims=True).repeat(2, 1), 120)[:, :1], 1e-3)); m, bedel = dikis(P[y0:y1, x0:x0 + BIN], k[:, :BIN])
                if komsu is not None: my, b2 = dikis(komsu.transpose(1, 0, 2), k[:komsu.shape[0]].transpose(1, 0, 2)); bedel += b2
                if iyi is None or bedel < iyi[0]: iyi = (bedel, k, m, None if komsu is None else my.transpose(1, 0, 2))
        return iyi
    _, U, mu, _ = parca(0, ORT + BIN // 2, range(2120, 2440, 40), (0,), None); _, A, ma, my = parca(ORT - BIN // 2, 2160, range(2360, EKSEN - en + 1, 16), (0, 20), U[ORT - BIN // 2:])
    D = np.zeros((2160, en, 3), np.float32); D[:ORT + BIN // 2] = U; g = ORT - BIN // 2; D[ORT + BIN // 2:] = A[BIN:]; D[g:g + BIN] = U[g:] * (1 - my) + A[:BIN] * my
    m = np.ones((2160, en, 1), np.float32); m[:, :BIN], _ = dikis(P[:, x0:x0 + BIN], D[:, :BIN]); P[:, x0:] = P[:, x0:] * (1 - m) + D * m; return P
def gemi():
    """Broşürdeki iki gemi görüntüsünü akşam ışığına çeker: ışık alan yerler altın, gölgeler soğuk; kulelerin mavisi korunur.
    Ayrıca havadan görünümde denizin maskesi yazılır (sayfa dalgaları bununla kıpırdatır)."""
    BGR = lambda r, g, b: np.array([b, g, r], np.float32)
    # havadan görünüm
    P = deniz_uzat(oku(os.path.join(VAR, 'gemi.jpg'))); H, W = P.shape[:2]; hsv = cv2.cvtColor(P, cv2.COLOR_BGR2HSV); h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    kule_ = yumusak(s, 0.62, 0.8) * yumusak(v, 0.30, 0.5) * ((h > 200) & (h < 226)); K = np.zeros((H, W), np.float32)
    for x, y in S['gemi']['kule']: cv2.ellipse(K, (int(x * W), int(y * H)), (int(0.04 * W), int(0.055 * W)), 0, 0, 360, 1.0, -1)
    kule_ = cv2.GaussianBlur((kule_ * cv2.GaussianBlur(K, (0, 0), 12)).astype(np.float32), (0, 0), 1.5)[..., None]
    L = lin(P); Y = L @ np.array([0.0722, 0.7152, 0.2126], np.float32); g = yumusak(Y, 0.03, 0.42)[..., None]; x_ = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]; y_ = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    isik = 0.80 + 0.42 * np.clip(0.75 * (1 - x_) + 0.45 * (1 - y_), 0, 1); R = L * (g * BGR(1.42, 0.97, 0.62) + (1 - g) * BGR(0.92, 0.86, 0.86)) * isik; gri = R.mean(-1, keepdims=True); R = gri + (R - gri) * 0.90; R = R * (1 - kule_) + L * 1.02 * kule_
    yaz(os.path.join(HEDEF, 'gemi.jpg'), egri(ekran(R), 0.30), 92)
    # deniz maskesi: geminin gövdesi dışında kalan her yer
    G = [(0.133, 0.262), (0.152, 0.250), (0.20, 0.240), (0.262, 0.225), (0.30, 0.232), (0.31, 0.16), (0.33, 0.0), (0.365, 0.0), (0.38, 0.27), (0.42, 0.33), (0.445, 0.32), (0.50, 0.42), (0.575, 0.60), (0.585, 0.65), (0.665, 0.77), (0.70, 0.85), (0.735, 0.95), (0.74, 1.02), (0.595, 1.02), (0.56, 0.985), (0.42, 0.83), (0.33, 0.70), (0.25, 0.56), (0.145, 0.38)]
    m = np.full((H // 4, W // 4), 255, np.uint8); cv2.fillPoly(m, [(np.array(G) * [W // 4, H // 4]).astype(np.int32)], 0); cv2.rectangle(m, (int(0.17 * W / 4), 0), (int(0.215 * W / 4), int(0.26 * H / 4)), 0, -1); m = cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5), np.uint8)), (0, 0), 5)
    cv2.imwrite(os.path.join(HEDEF, 'deniz-maske.png'), cv2.merge([np.full_like(m, 255)] * 3 + [m]))
    # güverte
    P = oku(os.path.join(VAR, 'guverte.jpg')); H, W = P.shape[:2]; hsv = cv2.cvtColor(P, cv2.COLOR_BGR2HSV); h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]; L = lin(P); y_ = np.linspace(0, 1, H, dtype=np.float32)[:, None]; x_ = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    kule_ = cv2.GaussianBlur((yumusak(s, 0.60, 0.74) * yumusak(v, 0.10, 0.25) * ((h > 196) & (h < 228)) * ((x_ > 0.44) & (x_ < 0.64))).astype(np.float32), (0, 0), 1.6)[..., None]
    Y = L @ np.array([0.0722, 0.7152, 0.2126], np.float32); ufuk = 0.592; gok_ = (yumusak(v, 0.55, 0.72) * (y_ < ufuk) * (x_ < np.interp(y_[:, 0], [0, 0.10, 0.22, 0.32, 0.60, 1], [0.918, 0.920, 0.930, 0.925, 0.910, 0.90])[:, None]) * (1 - kule_[..., 0]) * ((h > 195) & (h < 235) | (s < 0.14))).astype(np.float32); gok_ = cv2.GaussianBlur(gok_, (0, 0), 1.2)[..., None]
    q = np.clip(y_ / ufuk, 0, 1)[..., None]; bulut = yumusak(1 - s, 0.62, 0.93)[..., None]; ust, orta, alt_ = BGR(0.12, 0.20, 0.34), BGR(0.46, 0.40, 0.42), BGR(1.02, 0.60, 0.27); zemin = np.where(q < 0.55, ust + (orta - ust) * yumusak(q, 0, 0.55), orta + (alt_ - orta) * yumusak(q, 0.55, 1.0)); parlak = BGR(1.12, 0.70, 0.42) * (0.55 + 0.55 * q); G_ = zemin * (1 - bulut) + (zemin * 0.35 + parlak * 0.75) * bulut; G_ = G_ * (0.80 + 0.35 * (1 - x_[..., None]))
    g = yumusak(Y, 0.04, 0.55)[..., None]; R = L * (g * BGR(1.16, 0.83, 0.55) + (1 - g) * BGR(0.74, 0.77, 0.80)) * (0.66 + 0.30 * (1 - x_[..., None])); R = R * (1 - gok_) + G_ * gok_ ; R = R * (1 - kule_) + L * BGR(0.92, 0.94, 0.86) * kule_
    yaz(os.path.join(HEDEF, 'guverte.jpg'), egri(ekran(R), 0.22), 92)

if __name__ == '__main__':
    for a in sys.argv[1:] or ['genis', 'yakin', 'uzak', 'dron', 'gemi', 'kareler']:
        if a not in KLIP: globals()[a](); print(a, 'tamam', flush=True)
