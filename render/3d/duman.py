"""Hacimli duman: küçük bir akışkan benzetimi (numba), kare kare OpenVDB dosyası yazar; Cycles bunları gerçek hacim olarak ışıklandırır.

    namlu    iki namludan çıkan kısa ve ince duman (x: nişan yönü, z: yukarı)
    isabet   ağır çekim vuruşta drondan saçılan toz (x: saçmanın gidiş yönü; yerçekimsiz)
    dusus    vuruş noktasındaki bulut ve düşen dronun bıraktığı iz (x: kuleden drona, z: yukarı)
    buhar    baca ve kolon buharı (sürekli; x: rüzgâr yönü)
Çıktı: render/out/sinema/duman/<ad>/NNN.vdb   (NNN: olaydan sonraki kare)
    PY=<bpy kurulu python>; $PY render/3d/duman.py namlu isabet dusus buhar
"""
import math, os, sys, time
import numpy as np
from numba import njit, prange
import bpy
sys.path.append(os.path.join(bpy.utils.resource_path('LOCAL'), 'python', 'lib', f'python{sys.version_info[0]}.{sys.version_info[1]}', 'site-packages'))     # Blender'ın kendi openvdb kitaplığı
KOK = os.path.dirname(os.path.abspath(__file__)); CIKTI = os.path.join(KOK, '..', '..', 'render', 'out', 'sinema', 'duman'); FPS = 24

@njit(inline='always', fastmath=True)
def _al(A, x, y, z):
    nx, ny, nz = A.shape; x = min(max(x, 0.0), nx - 1.001); y = min(max(y, 0.0), ny - 1.001); z = min(max(z, 0.0), nz - 1.001); i, j, k = int(x), int(y), int(z); a, b, c = x - i, y - j, z - k
    return ((A[i, j, k] * (1 - c) + A[i, j, k + 1] * c) * (1 - b) + (A[i, j + 1, k] * (1 - c) + A[i, j + 1, k + 1] * c) * b) * (1 - a) + ((A[i + 1, j, k] * (1 - c) + A[i + 1, j, k + 1] * c) * (1 - b) + (A[i + 1, j + 1, k] * (1 - c) + A[i + 1, j + 1, k + 1] * c) * b) * a
@njit(parallel=True, fastmath=True)
def _tasi(A, u, v, w, s):
    O = np.empty_like(A); nx, ny, nz = A.shape
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz): O[i, j, k] = _al(A, i - s * u[i, j, k], j - s * v[i, j, k], k - s * w[i, j, k])
    return O
@njit(parallel=True, fastmath=True)
def _duzelt(A, B, C, u, v, w, s):
    """MacCormack düzeltmesi: ayrıntı kaybolmaz; sınırlayıcı ile taşma önlenir."""
    O = np.empty_like(A); nx, ny, nz = A.shape
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                x = min(max(i - s * u[i, j, k], 0.0), nx - 1.001); y = min(max(j - s * v[i, j, k], 0.0), ny - 1.001); z = min(max(k - s * w[i, j, k], 0.0), nz - 1.001); a, b, c = int(x), int(y), int(z); mn, mx = 1e9, -1e9
                for p in range(2):
                    for q in range(2):
                        for r in range(2): e = A[a + p, b + q, c + r]; mn = min(mn, e); mx = max(mx, e)
                O[i, j, k] = min(max(B[i, j, k] + 0.5 * (A[i, j, k] - C[i, j, k]), mn), mx)
    return O
def tasi(A, u, v, w, s): B = _tasi(A, u, v, w, s); return _duzelt(A, B, _tasi(B, u, v, w, -s), u, v, w, s)
@njit(parallel=True, fastmath=True)
def sikistirma(u, v, w, p, tur):
    """Basınç çözümü (kırmızı-siyah SOR) ve hızın sıkıştırılamaz hâle getirilmesi; sınırlar açık."""
    nx, ny, nz = u.shape; D = np.zeros_like(u)
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1): D[i, j, k] = 0.5 * (u[i + 1, j, k] - u[i - 1, j, k] + v[i, j + 1, k] - v[i, j - 1, k] + w[i, j, k + 1] - w[i, j, k - 1])
    for t in range(tur * 2):
        for i in prange(1, nx - 1):
            for j in range(1, ny - 1):
                for k in range(1 + (i + j + t) % 2, nz - 1, 2): p[i, j, k] += 1.75 * ((p[i + 1, j, k] + p[i - 1, j, k] + p[i, j + 1, k] + p[i, j - 1, k] + p[i, j, k + 1] + p[i, j, k - 1] - D[i, j, k]) / 6 - p[i, j, k])
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1): u[i, j, k] -= 0.5 * (p[i + 1, j, k] - p[i - 1, j, k]); v[i, j, k] -= 0.5 * (p[i, j + 1, k] - p[i, j - 1, k]); w[i, j, k] -= 0.5 * (p[i, j, k + 1] - p[i, j, k - 1])
@njit(parallel=True, fastmath=True)
def kuvvet(u, v, w, d, dt, h, kaldir, girdap):
    """Isınan dumanın kalkması ve küçük girdapların korunması (vorticity confinement)."""
    nx, ny, nz = u.shape; X = np.zeros_like(u); Y = np.zeros_like(u); Z = np.zeros_like(u); M = np.zeros_like(u)
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = 0.5 * (w[i, j + 1, k] - w[i, j - 1, k] - v[i, j, k + 1] + v[i, j, k - 1]); b = 0.5 * (u[i, j, k + 1] - u[i, j, k - 1] - w[i + 1, j, k] + w[i - 1, j, k]); c = 0.5 * (v[i + 1, j, k] - v[i - 1, j, k] - u[i, j + 1, k] + u[i, j - 1, k]); X[i, j, k] = a; Y[i, j, k] = b; Z[i, j, k] = c; M[i, j, k] = math.sqrt(a * a + b * b + c * c)
    for i in prange(2, nx - 2):
        for j in range(2, ny - 2):
            for k in range(2, nz - 2):
                a = M[i + 1, j, k] - M[i - 1, j, k]; b = M[i, j + 1, k] - M[i, j - 1, k]; c = M[i, j, k + 1] - M[i, j, k - 1]; n = math.sqrt(a * a + b * b + c * c) + 1e-6; a /= n; b /= n; c /= n; g = girdap * dt / h * min(1.0, d[i, j, k] * 4)
                u[i, j, k] += g * (b * Z[i, j, k] - c * Y[i, j, k]); v[i, j, k] += g * (c * X[i, j, k] - a * Z[i, j, k]); w[i, j, k] += g * (a * Y[i, j, k] - b * X[i, j, k]) + dt * kaldir * min(d[i, j, k], 1.5)
@njit(parallel=True, fastmath=True)
def kaynak(d, u, v, w, x0, y0, z0, h, px, py, pz, r, miktar, hx, hy, hz, sac, oran, tohum):
    """Küresel kaynak: yoğunluk ekler, hızı hedefe çeker; sac: merkezden dışa saçılma hızı."""
    nx, ny, nz = d.shape
    for i in prange(max(1, int((px - x0 - 2.2 * r) / h)), min(nx - 1, int((px - x0 + 2.2 * r) / h) + 2)):
        for j in range(max(1, int((py - y0 - 2.2 * r) / h)), min(ny - 1, int((py - y0 + 2.2 * r) / h) + 2)):
            for k in range(max(1, int((pz - z0 - 2.2 * r) / h)), min(nz - 1, int((pz - z0 + 2.2 * r) / h) + 2)):
                a, b, c = x0 + i * h - px, y0 + j * h - py, z0 + k * h - pz; q = (a * a + b * b + c * c) / (r * r)
                if q > 4: continue
                t = math.sin(i * 12.9898 + j * 78.233 + k * 37.719 + tohum * 4.1) * 43758.5453; t -= math.floor(t); g = math.exp(-1.6 * q) * (0.45 + 1.1 * t); e = math.sqrt(q) * r + 1e-6; m = min(1.0, g * oran); d[i, j, k] += miktar * g
                u[i, j, k] += (hx + sac * a / e * (0.4 + 1.2 * t) - u[i, j, k]) * m; v[i, j, k] += (hy + sac * b / e * (0.4 + 1.2 * t) - v[i, j, k]) * m; w[i, j, k] += (hz + sac * c / e * (0.4 + 1.2 * t) - w[i, j, k]) * m

def yaz(ad, no, d, x0, h, es=0.004):
    import openvdb as vdb
    y = os.path.join(CIKTI, ad); os.makedirs(y, exist_ok=True); g = vdb.FloatGrid(); A = np.where(d > es, d, 0).astype(np.float32); b = 4; s = np.ones(A.shape, np.float32)
    for ek in range(3): n = A.shape[ek]; k = np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / b - 0.25, 0, 1); s *= k.reshape([-1 if q == ek else 1 for q in range(3)])        # kutunun kenarında kesik görünmesin
    g.copyFromArray(A * s, tolerance=es * 0.5); g.name = 'density'; g.gridClass = vdb.GridClass.FOG_VOLUME; g.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*x0, 1]]); vdb.write(os.path.join(y, f'{no:03d}.vdb'), grids=[g])

def benzet(ad, alt_, ust, h, kare, olay, alt_adim=2, kaldir=0.0, girdap=0.25, omur=3.0, ruzgar=(0, 0, 0), isinma=0, surtunme=0.0, tur=24):
    n = [int(round((b - a) / h)) + 1 for a, b in zip(alt_, ust)]; d, p = (np.zeros(n, np.float32) for _ in range(2)); u, v, w = (np.full(n, r, np.float32) for r in ruzgar); t0 = time.time(); dt = 1 / FPS / alt_adim
    for f in range(-isinma, kare):
        for a in range(alt_adim):
            t = (f + a / alt_adim) / FPS; olay(t, dt, lambda P, r, m, H=(0, 0, 0), sac=0.0, oran=1.0: kaynak(d, u, v, w, *alt_, h, *P, r, m, *H, sac, oran, int(t * 1000) % 997)); kuvvet(u, v, w, d, dt, h, kaldir, girdap); sikistirma(u, v, w, p, tur); s = dt / h; U = tasi(u, u, v, w, s); V = tasi(v, u, v, w, s); W = tasi(w, u, v, w, s); d = np.maximum(tasi(d, u, v, w, s), 0) * math.exp(-dt / omur); u, v, w = U, V, W
            if surtunme: q = math.exp(-dt * surtunme); u = (u - ruzgar[0]) * q + ruzgar[0]; v = (v - ruzgar[1]) * q + ruzgar[1]; w = (w - ruzgar[2]) * q + ruzgar[2]
        if f >= 0: yaz(ad, f, d, alt_, h)
        if f in (1, 3, 8, 24, 60): print(ad, f, 'azami', round(float(d.max()), 3), 'toplam', round(float(d.sum()) * h ** 3, 5), flush=True)
    print(ad, n, 'kare', kare, 'azami yoğunluk', round(float(d.max()), 2), round(time.time() - t0, 1), 'sn', flush=True)

ARA = 0.4551                                               # iki namlunun aralığı (m); sinema.py ölçer ve denetler
def namlu():
    def o(t, dt, K):
        if t < 0.085:
            q = math.exp(-t / 0.035)
            for i, s in enumerate((-1, 1)):
                for j in range(3): K((0.02 + 0.05 * j, s * ARA / 2, 0.004 * math.sin(j * 2 + i)), 0.026 + 0.010 * j, 9.0 * dt * 24 * q * 0.75, (13 * q + 1.0, s * 0.7 * q, 0.5 * q), 1.6 * q, 0.9)
        elif t < 0.75:
            for s in (-1, 1): K((0.0, s * ARA / 2, 0.0), 0.014, 1.1 * dt * 24 * math.exp(-(t - 0.085) / 0.22) * 0.8, (0.35, 0, 0.18), 0.0, 0.3)      # namlu ağzından sızan ince duman
    benzet('namlu', (-0.30, -0.62, -0.36), (2.00, 0.62, 0.84), 0.0165, 106, o, 3, kaldir=0.45, girdap=0.42, omur=0.62, ruzgar=(0.10, 0.16, 0.02), surtunme=1.6)
def isabet():
    def o(t, dt, K):                                       # ağır çekim: gövdeden saçma yönünde fışkıran toz
        if t < 0.30:
            q = math.exp(-t / 0.10); r = np.random.default_rng(int(t * 480) + 3)
            for i in range(7): a = r.normal(0, 1, 3) * (0.045, 0.07, 0.05); y = r.normal(0, 1, 3) * 0.55 + (1.0, 0, 0); K((a[0] + 0.03, a[1], a[2]), 0.030 + 0.022 * r.random(), 3.4 * dt * 24 * q * 0.26, tuple(y * 1.9 * q), 0.9 * q, 0.75)
        if t < 0.9: K((0.02 + 0.10 * t, 0.0, 0.0), 0.035, 0.9 * dt * 24 * math.exp(-t / 0.5) * 0.16, (0.16, 0.0, 0.05), 0.10, 0.3)
    benzet('isabet', (-0.75, -0.80, -0.70), (1.35, 0.80, 0.90), 0.0165, 34, o, 3, kaldir=0.05, girdap=0.35, omur=1.5, surtunme=2.4)
def dusus():
    yer = lambda t: np.array([-1.7 * t, -0.35 * t, -4.905 * t * t])
    def o(t, dt, K):
        if t < 0.12:
            q = math.exp(-t / 0.05); r = np.random.default_rng(int(t * 480) + 8)
            for i in range(9): a = r.normal(0, 1, 3) * (0.16, 0.20, 0.13); y = r.normal(0, 1, 3) * 2.4 + (3.2, 0, 0.4); K(tuple(a), 0.11 + 0.09 * r.random(), 3.2 * dt * 24 * q * 0.24, tuple(y * q), 3.0 * q, 0.8)
        if t < 1.55:                                       # düşerken arkada kalan iz
            A, B = yer(max(0, t - dt)), yer(t); L = float(np.linalg.norm(B - A)); n = max(1, int(L / 0.06)); hz = (B - A) / dt * 0.16
            for i in range(n): c = (i + 0.5) / n; s = 0.05 * np.array([math.sin(t * 61 + c * 3), math.cos(t * 47 + c * 2), 0]); K(tuple(A + (B - A) * c + s), 0.10, 1.25 * dt * 24 * 0.42 / n * min(3.0, 0.8 + L / 0.10) * math.exp(-t / 1.6), tuple(hz), 0.35, 0.45)
    benzet('dusus', (-4.2, -2.3, -11.0), (2.6, 1.9, 2.4), 0.075, 106, o, 2, kaldir=0.9, girdap=0.55, omur=1.55, ruzgar=(-0.35, -0.55, 0.0), surtunme=0.7)
def buhar():
    def o(t, dt, K):
        for i in range(3): a = t * 5.1 + i * 2.1; K((0.55 * math.cos(a) * 0.6, 0.55 * math.sin(a * 1.3) * 0.6, 1.0), 0.95, 0.40 * dt * 24 * 0.30 * (1 + 0.45 * math.sin(t * 3.7 + i)), (0.5 * math.sin(t * 2.9), 0.5 * math.cos(t * 2.3), 5.2 + 1.1 * math.sin(t * 4.3)), 0.5, 0.5)
    benzet('buhar', (-5.0, -7.0, -0.5), (33.0, 7.0, 25.0), 0.30, 234, o, 1, kaldir=1.1, girdap=0.75, omur=4.2, ruzgar=(2.3, 0.35, 0.0), isinma=24 * 12, surtunme=0.05)

def mesale():
    def o(t, dt, K):                                       # yakma bacasının alevi
        for i in range(3): a = t * 9.1 + i * 2.1; K((0.5 * math.cos(a), 0.5 * math.sin(a * 1.3), 0.6), 0.85, 0.75 * dt * 24 * 0.35 * (1 + 0.5 * math.sin(t * 7.7 + i)), (1.2 * math.sin(t * 5.9), 1.2 * math.cos(t * 4.3), 9.0 + 2.2 * math.sin(t * 8.3)), 1.2, 0.6)
    benzet('mesale', (-3.0, -4.0, -0.5), (12.0, 4.0, 14.0), 0.25, 160, o, 2, kaldir=5.0, girdap=1.1, omur=0.42, ruzgar=(3.2, 0.5, 0.0), isinma=24 * 3)

# ------------------------------------------------------------------ sahneye yerleştirme
def alev_malzemesi(ad='alev-hacim', guc=9.0):
    """Işık saçan alev: yoğun yerde sarı, seyrelince kızıl."""
    m = bpy.data.materials.new(ad); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; N.remove(N['Principled BSDF']); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'density'; r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].color = (0.75, 0.07, 0.01, 1); e[1].color = (1.0, 0.62, 0.22, 1); e[1].position = 0.8; L(at.outputs['Fac'], r.inputs['Fac']); em = N.new('ShaderNodeEmission'); L(r.outputs['Color'], em.inputs['Color']); c = N.new('ShaderNodeMath'); c.operation = 'MULTIPLY'; c.inputs[1].default_value = guc; L(at.outputs['Fac'], c.inputs[0]); L(c.outputs[0], em.inputs['Strength']); L(em.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Volume']); return m

def malzeme(ad, renk, yogun, yayilma=0.25, sogurma=0.0, tel=0.0):
    """Hacim malzemesi: yayılma (yoğunluk ızgarasından), hafif ileri saçılma; sogurma: koyu dumanın kendi ışığı yutması; tel: dumanı lif lif ayıran gürültünün ölçeği (0: kapalı)."""
    m = bpy.data.materials.new(ad); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; N.remove(N['Principled BSDF']); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'density'; c = N.new('ShaderNodeMath'); c.name = 'yogun'; c.operation = 'MULTIPLY'; c.inputs[1].default_value = yogun; L(at.outputs['Fac'], c.inputs[0]); s = N.new('ShaderNodeVolumeScatter'); s.inputs['Color'].default_value = (*renk, 1); s.inputs['Anisotropy'].default_value = yayilma; son = s
    if tel:
        tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = tel; nz.inputs['Detail'].default_value = 4.0; nz.inputs['Distortion'].default_value = 1.4; L(tc.outputs['Object'], nz.inputs['Vector']); es = N.new('ShaderNodeMapRange'); es.inputs['From Min'].default_value = 0.44; es.inputs['From Max'].default_value = 0.66; es.inputs['To Max'].default_value = 1.7; L(nz.outputs['Fac'], es.inputs['Value'])
        kr = N.new('ShaderNodeMath'); kr.operation = 'MULTIPLY'; L(c.outputs[0], kr.inputs[0]); L(es.outputs['Result'], kr.inputs[1]); c = kr
    L(c.outputs[0], s.inputs['Density'])
    if sogurma: ab = N.new('ShaderNodeVolumeAbsorption'); ab.inputs['Color'].default_value = (0.5, 0.47, 0.44, 1); e = N.new('ShaderNodeMath'); e.operation = 'MULTIPLY'; e.inputs[1].default_value = sogurma; L(c.outputs[0], e.inputs[0]); L(e.outputs[0], ab.inputs['Density']); a = N.new('ShaderNodeAddShader'); L(s.outputs[0], a.inputs[0]); L(ab.outputs[0], a.inputs[1]); son = a
    L(son.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Volume']); return m
def koy(c, ad, konum, x_yon, m, bas_kare, olcek=1.0, adet=None, kaydir=0, y_yon=None):
    """Hacim dizisini sahneye koyar. konum: benzetimin sıfır noktası; x_yon: benzetimin x ekseninin dünyadaki yönü; bas_kare: olayın karesi."""
    from mathutils import Vector, Matrix
    d = os.path.join(CIKTI, ad); K = sorted(f for f in os.listdir(d) if f.endswith('.vdb')); v = bpy.data.volumes.new(ad); v.filepath = os.path.join(d, K[0]); v.is_sequence = True; v.frame_duration = adet or len(K); v.frame_start = bas_kare; v.frame_offset = kaydir - 1; v.sequence_mode = 'CLIP'; v.materials.append(m)       # dosya numarası 000'dan başlar
    o = bpy.data.objects.new(ad, v); c.objects.link(o); X = Vector(x_yon).normalized(); Y = Vector((0, 0, 1)).cross(X) if y_yon is None else Vector(y_yon) - X * X.dot(Vector(y_yon)); Y = Y.normalized() if Y.length > 1e-3 else Vector((0, 1, 0)); Z = X.cross(Y); R = Matrix((X, Y, Z)).transposed().to_4x4(); R.translation = Vector(konum); o.matrix_world = R @ Matrix.Scale(olcek, 4)
    o.hide_render = False; o.keyframe_insert('hide_render', frame=bas_kare); o.hide_render = True; o.keyframe_insert('hide_render', frame=bas_kare - 1); o.hide_render = False; return o

if __name__ == '__main__':
    for a in sys.argv[1:]: globals()[a]()
