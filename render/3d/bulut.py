"""Hacimli bulutlu gün batımı göğü: 360 derecelik HDR görüntü (30 Aralık 2026).

Açık gök Blender'ın atmosfer modelinden alınır, bulutlar üç boyutlu yoğunluk alanında ışın yürütülerek hesaplanır:
her adımda güneşe doğru ikinci bir yürüyüş gölgeyi verir, uzak bulutlar havanın rengine karışır (hava perspektifi).
Sonuç bir kez üretilir, sinema.py bütün çekimlerde hem arka plan hem ortam ışığı olarak kullanır.

    PY=<bpy + numba kurulu python>
    $PY render/3d/bulut.py aksam   # arazi çekimleri: güneş 4,5 derece
    $PY render/3d/bulut.py tesis   # rafineri: güneş ufka daha yakın
    seçenekler: --en 8192  --goster 1 (önizleme JPEG'i)
Çıktı: render/out/sinema/gok/<ad>.exr ve <ad>-ufuk.exr (pusun yöne göre rengi); güneş görüntünün tam ortasındadır. --ufuk 1: yalnızca ikincisi
"""
import math, os, sys, time
import numpy as np
from numba import njit, prange

KOK = os.path.dirname(os.path.abspath(__file__)); DEPO = os.path.join(KOK, '..', '..')
ARGS = sys.argv[1:]
def opt(ad, v): return type(v)(ARGS[ARGS.index('--' + ad) + 1]) if '--' + ad in ARGS else v
def exr_oku(p):
    import OpenEXR
    k = OpenEXR.File(p).channels(); return (k['RGB'].pixels if 'RGB' in k else k['RGBA'].pixels[..., :3] if 'RGBA' in k else np.stack([k[c].pixels for c in 'RGB'], -1)).astype(np.float32)
def exr_yaz(p, X):
    import OpenEXR
    OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': X.astype(np.float16)}).write(p)
# ad: güneş yüksekliği (derece), aerosol, örtü, alt taban (m), kalınlık (m), güneş rengi, güneş gücü (ufuk parlaklığına göre), tohum
AYAR = {'aksam': dict(gunes=4.5, aerosol=2.0, ortu=0.50, taban=1700.0, kalin=1500.0, renk=(1.0, 0.60, 0.30), guc=2.6, tohum=11, tul=0.55),
        'tesis': dict(gunes=1.6, aerosol=1.6, ortu=opt('ortu', 0.42), taban=2400.0, kalin=1200.0, renk=(1.0, 0.44, 0.20), guc=2.2, tohum=opt('tohum', 29), tul=0.60)}

# ------------------------------------------------------------------ döşenebilir üç boyutlu gürültü
def perlin3(n, hucre, tohum):
    r = np.random.default_rng(tohum); g = r.normal(size=(hucre, hucre, hucre, 3)); g /= np.linalg.norm(g, axis=-1, keepdims=True)
    k = np.arange(n) * hucre / n; i = k.astype(int); f = k - i; s = f * f * f * (f * (f * 6 - 15) + 10); X = np.zeros((n, n, n), np.float32)
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                gg = g[np.ix_((i + a) % hucre, (i + b) % hucre, (i + c) % hucre)]
                d = gg[..., 0] * (f - a)[:, None, None] + gg[..., 1] * (f - b)[None, :, None] + gg[..., 2] * (f - c)[None, None, :]
                w = (s if a else 1 - s)[:, None, None] * (s if b else 1 - s)[None, :, None] * (s if c else 1 - s)[None, None, :]; X += (d * w).astype(np.float32)
    return X

def worley3(n, hucre, tohum):
    from scipy.spatial import cKDTree
    r = np.random.default_rng(tohum); p = (np.stack(np.meshgrid(*[np.arange(hucre)] * 3, indexing='ij'), -1).reshape(-1, 3) + r.random((hucre ** 3, 3))) / hucre
    q = np.stack(np.meshgrid(*[(np.arange(n) + 0.5) / n] * 3, indexing='ij'), -1).reshape(-1, 3); d, _ = cKDTree(p, boxsize=1.0).query(q, workers=-1)
    return np.clip(1.0 - d.reshape(n, n, n) * hucre, 0, 1).astype(np.float32)

def fbm(uret, n, hucre, tohum, kat=4, puruz=0.5):
    X = 0; a = 1.0; t = 0
    for k in range(kat):
        if hucre * 2 ** k > n // 2: break
        X = X + a * uret(n, hucre * 2 ** k, tohum + k * 7); t += a; a *= puruz
    return X / t
nor = lambda x, a=0.5, b=99.5: np.clip((x - np.percentile(x, a)) / (np.percentile(x, b) - np.percentile(x, a)), 0, 1).astype(np.float32)

def alanlar(tohum):
    P = nor(fbm(perlin3, 128, 4, tohum, 5, 0.55)); Wo = nor(fbm(worley3, 128, 5, tohum + 50, 4, 0.5)); ana = nor(P * 0.52 + Wo * 0.62)            # kabarık yüzey: perlin + worley
    ince = nor(fbm(worley3, 64, 5, tohum + 90, 3, 0.55) * 0.75 + fbm(perlin3, 64, 5, tohum + 120, 3, 0.55) * 0.5)
    r = np.random.default_rng(tohum + 3); n = 512; f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.rfftfreq(n)[None] ** 2; f[0, 0] = 1; S = np.fft.irfft2(np.fft.rfft2(r.normal(size=(n, n))) * f ** -0.85 * (np.sqrt(f) > 2.5 / n) * np.exp(-f * 2500), s=(n, n))
    return ana, ince, nor(S, 1, 99)

# ------------------------------------------------------------------ ışın yürütme
@njit(fastmath=True, inline='always')
def ornek3(A, x, y, z):
    n = A.shape[0]; x = (x - math.floor(x)) * n; y = (y - math.floor(y)) * n; z = (z - math.floor(z)) * n; i = int(x); j = int(y); k = int(z); fx = x - i; fy = y - j; fz = z - k; i %= n; j %= n; k %= n; I = (i + 1) % n; J = (j + 1) % n; K = (k + 1) % n
    a = (A[i, j, k] * (1 - fx) + A[I, j, k] * fx) * (1 - fy) + (A[i, J, k] * (1 - fx) + A[I, J, k] * fx) * fy
    b = (A[i, j, K] * (1 - fx) + A[I, j, K] * fx) * (1 - fy) + (A[i, J, K] * (1 - fx) + A[I, J, K] * fx) * fy
    return a * (1 - fz) + b * fz
@njit(fastmath=True, inline='always')
def ornek2(A, x, y):
    n = A.shape[0]; x = (x - math.floor(x)) * n; y = (y - math.floor(y)) * n; i = int(x); j = int(y); fx = x - i; fy = y - j; i %= n; j %= n; I = (i + 1) % n; J = (j + 1) % n
    return (A[i, j] * (1 - fx) + A[I, j] * fx) * (1 - fy) + (A[i, J] * (1 - fx) + A[I, J] * fx) * fy
YR = 6.36e6
@njit(fastmath=True, inline='always')
def yogunluk(x, y, z, ana, ince, hava, ortu, taban, kalin, detay):
    h = math.sqrt(x * x + y * y + (z + YR) ** 2) - YR; u = (h - taban) / kalin
    if u <= 0 or u >= 1: return 0.0
    w = ornek2(hava, x / 52000.0 + 0.31, y / 52000.0 + 0.77); c = (w - (1 - ortu)) / ortu
    if c <= 0: return 0.0
    c = min(1.0, c * 1.7); tepe = 0.28 + 0.72 * c                                                  # örtünün zayıf olduğu yerde alçak bulut
    if u > tepe: return 0.0
    q = u / tepe; prof = min(1.0, q / 0.10) * min(1.0, (1 - q) / 0.55); prof = prof * (2 - prof)       # düz taban, yuvarlak tepe
    a = ornek3(ana, x / 9000.0, y / 6600.0, h / 4600.0); d = a * prof - (1 - c * 0.74)
    if d <= 0: return 0.0
    if detay:
        b = ornek3(ince, x / 1150.0, y / 1150.0, h / 950.0); b2 = ornek3(ince, x / 390.0 + 0.4, y / 390.0, h / 340.0); d -= (0.30 * (1 - min(1.0, d * 1.5))) * (0.64 * b + 0.36 * b2)
        if d <= 0: return 0.0
    return min(1.0, d * 2.1)
@njit(fastmath=True, inline='always')
def tul(x, y, ince, hava):                                                                       # yüksek ince bulutlar: rüzgârla çekilmiş lifler
    w = ornek2(hava, x / 160000.0 + 0.11, y / 160000.0 + 0.42); a = ornek3(ince, x / 26000.0 + 0.6 * w, y / 9000.0 + 0.9 * w, 0.37); b = ornek3(ince, x / 9000.0 + w, y / 2600.0 - w, 0.71)
    v = (w - 0.45) * 2.0 * (0.55 * a + 0.45 * b)
    return max(0.0, min(1.0, v * 1.6 - 0.10))
@njit(fastmath=True, inline='always')
def hg(c, g): return (1 - g * g) / (4 * math.pi * (1 + g * g - 2 * g * c) ** 1.5)

@njit(fastmath=True, parallel=True)
def yurut(W, H0, el, gy, ana, ince, hava, ortu, taban, kalin, tulk, adim, titre):
    """Her piksel için: geçirgenlik, doğrudan güneş payı, ortam payı, uzaklık, tül örtüsü."""
    O = np.zeros((H0, W, 6), np.float32); gx, gyy, gz = 0.0, math.cos(gy), math.sin(gy); SIG = 0.021
    for r in prange(H0):
        e = el[r]; ce, se = math.cos(e), math.sin(e)
        for s in range(W):
            az = (s + 0.5) / W * 2 * math.pi - math.pi; dx, dy, dz = ce * math.sin(az), ce * math.cos(az), se
            b = YR * dz; t0 = -b + math.sqrt(b * b + 2 * YR * taban + taban * taban); t1 = -b + math.sqrt(b * b + 2 * YR * (taban + kalin) + (taban + kalin) ** 2); cosg = dx * gx + dy * gyy + dz * gz
            tt = -b + math.sqrt(b * b + 2 * YR * 8200.0 + 8200.0 ** 2); O[r, s, 4] = tul(dx * tt, dy * tt, ince, hava) * tulk; O[r, s, 5] = tt
            if t0 > 95000: O[r, s, 0] = 1.0; continue
            n = adim; dt = (min(t1, t0 + 60000.0) - t0) / n; t = t0 + dt * titre[r % 64, s % 64]; T = 1.0; L = 0.0; A = 0.0; U = 0.0; Ua = 0.0
            f1 = 0.72 * hg(cosg, 0.80) + 0.28 * hg(cosg, -0.18); f2 = 0.72 * hg(cosg, 0.40) + 0.28 * hg(cosg, -0.09); f3 = 1 / (4 * math.pi)
            for i in range(n):
                x, y, z = dx * t, dy * t, dz * t; d = yogunluk(x, y, z, ana, ince, hava, ortu, taban, kalin, True)
                if d > 0:
                    od = 0.0; l = 60.0; q = 0.0
                    for j in range(7):                                                        # güneşe doğru gölge yürüyüşü
                        q += l * 0.5; dd = yogunluk(x + gx * q, y + gyy * q, z + gz * q, ana, ince, hava, ortu, taban, kalin, j < 3); od += dd * l; q += l * 0.5; l *= 1.75
                    od *= SIG; sig = d * SIG; st = math.exp(-sig * dt); toz = 1 - math.exp(-sig * 260.0)
                    isik = (f1 * math.exp(-od) + 0.55 * f2 * math.exp(-od * 0.42) + 0.34 * f3 * math.exp(-od * 0.14)) * 4 * math.pi * (0.35 + 0.65 * toz)      # çoklu saçılma yaklaşıklığı
                    h = math.sqrt(x * x + y * y + (z + YR) ** 2) - YR; u = (h - taban) / kalin; ga = 0.40 + 0.60 * min(1.0, u * 1.5); w = T * (1 - st)
                    L += w * isik; A += w * ga; U += w * t; Ua += w; T *= st
                    if T < 0.008: T = 0.0; break
                t += dt
            O[r, s, 0] = T; O[r, s, 1] = L; O[r, s, 2] = A; O[r, s, 3] = U / Ua if Ua > 1e-5 else 0.0
    return O

def acik_gok(A, en, yol):
    """Blender'ın atmosfer modelinden bulutsuz gök (güneş diski kapalı), güneş +Y yönünde."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; w = bpy.data.worlds.new('g'); sc.world = w; w.use_nodes = True; nt = w.node_tree; s = nt.nodes.new('ShaderNodeTexSky'); s.sky_type = 'MULTIPLE_SCATTERING'; s.sun_disc = False
    s.sun_elevation = math.radians(A['gunes']); s.sun_rotation = 0.0; s.aerosol_density = A['aerosol']; nt.links.new(s.outputs[0], nt.nodes['Background'].inputs['Color'])
    cd = bpy.data.cameras.new('c'); cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'; co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; co.rotation_euler = (math.pi / 2, 0, 0)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.cycles.use_denoising = False; sc.render.resolution_x, sc.render.resolution_y = en, en // 2; sc.view_settings.view_transform = 'Raw'
    try: sc.render.image_settings.media_type = 'IMAGE'
    except Exception: pass
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.filepath = yol; bpy.ops.render.render(write_still=True)

def main(ad):
    import cv2
    A = AYAR[ad]; W = opt('en', 8192); H = W // 2; hedef = opt('cikti', os.path.join(DEPO, 'render', 'out', 'sinema', 'gok')); os.makedirs(hedef, exist_ok=True); g_yol = os.path.join(hedef, ad + '-acik.exr')
    if not os.path.exists(g_yol) or opt('yenile', 0): acik_gok(A, 1024, g_yol)
    G = exr_oku(g_yol); G = cv2.resize(cv2.GaussianBlur(G, (0, 0), 1.2), (W, H), interpolation=cv2.INTER_CUBIC); t0 = time.time()
    ana, ince, hava = alanlar(A['tohum']); print('gürültü', round(time.time() - t0, 1), flush=True); t0 = time.time()
    el = (0.5 - (np.arange(H) + 0.5) / H) * math.pi; ust = int((el > math.radians(0.15)).sum()); titre = np.random.default_rng(1).random((64, 64)).astype(np.float32)
    O = yurut(W, ust, el[:ust], math.radians(A['gunes']), ana, ince, hava, A['ortu'], A['taban'], A['kalin'], A['tul'], opt('adim', 150), titre); print('bulut', round(time.time() - t0, 1), flush=True)
    O[..., :3] = cv2.bilateralFilter(O[..., :3].copy(), 5, 0.12, 1.4)
    ufuk = lambda a: int(np.argmin(np.abs(el - math.radians(a)))); Y = lambda c: c.mean(-1, keepdims=True); g = G[:ust]; ufk = cv2.GaussianBlur(G[ufuk(3):ufuk(1.0)].mean(0, keepdims=True), (0, 1), sigmaX=W / 60)        # ufkun yöne göre rengi
    olcu = float(np.percentile(Y(G[ufuk(14):ufuk(1)]), 60)); tepe = G[ufuk(75):ufuk(35)].mean((0, 1)); gunes = np.array(A['renk'], np.float32) * olcu * A['guc']; ortam = (tepe * 1.15 + G[ufuk(20):ufuk(4)].mean((0, 1)) * 0.55)
    T, L, K, U, ci, ut = [O[..., i:i + 1] for i in range(6)]; mes = np.exp(-U / 34000.0); alt_isik = np.exp(-np.maximum(U, 1) / 90000.0)
    bulut = L * gunes * 0.62 * alt_isik + K * ortam * np.array([0.40, 0.42, 0.47], np.float32); yakin = np.exp(-np.maximum(el[:ust, None, None], 0) / math.radians(5.0)); pus = g * (1 - yakin) + ufk * yakin                        # pusun rengi: ufka yakınken ufkun, yukarıda o yöndeki göğün rengi
    bulut = bulut * mes + pus * (1 - T) * (1 - mes)                                        # hava perspektifi: uzak bulut pusun rengine karışır
    az = (np.arange(W) + 0.5) / W * 2 * math.pi - math.pi; cosg = (np.cos(el[:ust])[:, None] * np.cos(az)[None] * math.cos(math.radians(A['gunes'])) + np.sin(el[:ust])[:, None] * math.sin(math.radians(A['gunes'])))[..., None]
    ci = ci * np.exp(-ut / 120000.0) * np.clip((el[:ust, None, None] - math.radians(0.8)) / math.radians(7), 0, 1); tulr = gunes * (0.34 + 0.55 * np.clip(cosg, 0, 1) ** 6) + ortam * 0.25
    S = G.copy(); S[:ust] = (g * (1 - ci) + tulr * ci) * T + bulut
    alt = S[ust - 1:ust].copy(); m = np.clip((math.radians(0.15) - el[ust:]) / math.radians(14), 0, 1)[:, None, None]; S[ust:] = alt * (1 - m) + np.array([0.20, 0.155, 0.115], np.float32) * float(Y(alt).mean()) * m      # ufkun altı: toprağın geri verdiği ışık
    S = np.maximum(S, 0).astype(np.float32); exr_yaz(os.path.join(hedef, ad + '.exr'), S); print(ad, 'ölçü', round(olcu, 3), 'en', W, flush=True)
    if opt('goster', 0):
        v = S / olcu * 0.55; v = v / (1 + v * 0.55); v = np.clip(v, 0, 1) ** (1 / 2.2); cv2.imwrite(os.path.join(hedef, ad + '-goster.jpg'), (cv2.resize(v[:ust + H // 40], (2048, int(2048 * (ust + H // 40) / W)), interpolation=cv2.INTER_AREA)[..., ::-1] * 255).astype(np.uint8), [1, 93])

def ufuk_yaz(ad):
    """Hava perspektifinin renk haritası: göğün, yöne göre yumuşatılmış ufuk rengi (<ad>-ufuk.exr). Ufkun altı da aynı rengi alır."""
    import cv2
    hedef = opt('cikti', os.path.join(DEPO, 'render', 'out', 'sinema', 'gok')); S = cv2.resize(exr_oku(os.path.join(hedef, ad + '.exr')), (1024, 512), interpolation=cv2.INTER_AREA); el = (0.5 - (np.arange(512) + 0.5) / 512) * 180
    S = np.minimum(S, np.percentile(S[(el > 0) & (el < 30)], 99.2)); U = np.concatenate([S] * 3, 1); U = cv2.GaussianBlur(U, (0, 0), sigmaX=1024 / 360 * 5.0, sigmaY=512 / 180 * 1.2)[:, 1024:2048]; k = U[(el > 1.0) & (el < 4.0)].mean(0, keepdims=True); y = k.mean(-1, keepdims=True); o = float(np.median(y)); y2 = np.where(y > o, o + 1.1 * o * (1 - np.exp(-(y - o) / (1.1 * o))), y); f = np.clip((y - o) / (3 * o), 0, 1) * 0.45; k = (k * (1 - f) + y * f * np.array([1.12, 0.98, 0.90], np.float32)) * np.array([1.05, 0.955, 0.97], np.float32) * y2 / np.maximum(y, 1e-6); U = np.minimum(U, k.max(axis=(0, 1)) * 1.1);      # güneşe bakan pus parlak ama boğulmadan, sarıya kaçmadan
    m = np.clip((el - 2.0) / 4.0, 0, 1)[:, None, None]; exr_yaz(os.path.join(hedef, ad + '-ufuk.exr'), U * m + k * (1 - m)); print(ad, 'ufuk', k.mean((0, 1)).round(2), flush=True)

if __name__ == '__main__':
    if not opt('ufuk', 0): main(ARGS[0])
    ufuk_yaz(ARGS[0])
