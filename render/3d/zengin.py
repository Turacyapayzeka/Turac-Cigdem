"""Sinematik çekimlerin yüzey, arazi ve hava kitaplığı (30 Aralık 2026).

Kullanıcının istediği teknikler ve burada karşılıkları:
    displacement          arazi, sac yüzeyler ve kaynak dikişleri gerçek geometriyle kabarır (numba yükseklik alanları)
    high poly             taş, ot, çalı, tank ve kule modelleri yüz binlerce yüzeyle kurulur, örneklenerek çoğaltılır
    normal map            boya pütürü, çizik, polimer dokusu: hesaplanmış normal ayrıntısı
    pbr                   renk, metal, pürüzlülük, aşınma ve toz ayrı ayrı (boya, celik, polimer, sac, beton)
    ambient occlusion     girintilerde kir ve toz maskesi
    aerial perspective    uzaklaştıkça yüzey, göğün o yöndeki ufuk rengine karışır (hava)
    volumetric clouds     gök, bulut.py'nin ürettiği hacimli bulutlu HDR görüntüdür (gok)
Kamera ve hareketler sinema.py'dedir; bu dosya onları değiştirmez.
"""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from numba import njit, prange
from pikap3b import _islem, _esle, _karistir, _gurultu

KOK = os.path.dirname(os.path.abspath(__file__)); GOK = os.path.join(KOK, '..', '..', 'render', 'out', 'sinema', 'gok')
R = math.radians

# ------------------------------------------------------------------ gürültü alanları
@njit(inline='always', fastmath=True)
def _aci(i, j, t):
    n = (i * 374761393 + j * 668265263 + t * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.0 * 6.283185307
@njit(inline='always', fastmath=True)
def _perlin(x, y, t):
    i = int(math.floor(x)); j = int(math.floor(y)); fx = x - i; fy = y - j; u = fx * fx * fx * (fx * (fx * 6 - 15) + 10); v = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a0, a1, a2, a3 = _aci(i, j, t), _aci(i + 1, j, t), _aci(i, j + 1, t), _aci(i + 1, j + 1, t)
    n0 = math.cos(a0) * fx + math.sin(a0) * fy; n1 = math.cos(a1) * (fx - 1) + math.sin(a1) * fy; n2 = math.cos(a2) * fx + math.sin(a2) * (fy - 1); n3 = math.cos(a3) * (fx - 1) + math.sin(a3) * (fy - 1)
    return ((n0 * (1 - u) + n1 * u) * (1 - v) + (n2 * (1 - u) + n3 * u) * v) * 1.41
@njit(parallel=True, fastmath=True)
def fbm(X, Y, kat, puruz, tohum):
    O = np.empty(X.shape[0], np.float64)
    for k in prange(X.shape[0]):
        x, y, a, s, t = X[k], Y[k], 1.0, 0.0, 0.0
        for q in range(kat): s += a * _perlin(x, y, tohum + q); t += a; a *= puruz; x, y = (0.8 * x - 0.6 * y) * 2.03 + 11.7, (0.6 * x + 0.8 * y) * 2.03 + 5.3
        O[k] = s / t
    return O
@njit(parallel=True, fastmath=True)
def asinmis(X, Y, kat, tohum):
    """Aşınmış dağ biçimi: sırtlar keskin, yamaçlarda eğim arttıkça ayrıntı azalır (suyun açtığı oluklar)."""
    O = np.empty(X.shape[0], np.float64); e = 0.01
    for k in prange(X.shape[0]):
        x, y = X[k], Y[k]; wx = _perlin(x * 0.7 + 3.1, y * 0.7, tohum + 40); wy = _perlin(x * 0.7, y * 0.7 + 9.2, tohum + 41); x += 0.45 * wx; y += 0.45 * wy; a, s, t, dx, dy, w = 1.0, 0.0, 0.0, 0.0, 0.0, 1.0
        for q in range(kat):
            n = _perlin(x, y, tohum + q); r = 1 - abs(n) * 1.7; r = r * r if r > 0 else 0.0; nx = (_perlin(x + e, y, tohum + q) - n) / e; ny = (_perlin(x, y + e, tohum + q) - n) / e; sg = -1.0 if n > 0 else 1.0
            dx += a * nx * sg; dy += a * ny * sg; s += a * r * w / (1 + 0.55 * (dx * dx + dy * dy)); t += a; w = min(1.0, r * 1.4); a *= 0.52; x, y = (0.8 * x - 0.6 * y) * 2.02 + 7.7, (0.6 * x + 0.8 * y) * 2.02 + 2.3
        O[k] = s / t
    return O
@njit(parallel=True, fastmath=True)
def hucre(X, Y, tohum):
    """Çakıl: her hücrede bir taş; döner: tepesi 1, kenarı 0 olan kabarıklık."""
    O = np.empty(X.shape[0], np.float64)
    for k in prange(X.shape[0]):
        x, y = X[k], Y[k]; i = int(math.floor(x)); j = int(math.floor(y)); en = 0.0
        for a in range(-1, 2):
            for b in range(-1, 2):
                p = _aci(i + a, j + b, tohum) / 6.2832; q = _aci(i + a, j + b, tohum + 9) / 6.2832; c = _aci(i + a, j + b, tohum + 17) / 6.2832; r = 0.16 + 0.42 * c * c; d = ((x - i - a - p) ** 2 + (y - j - b - q) ** 2) / (r * r)
                if d < 1: en = max(en, math.sqrt(1 - d) * (0.35 + 0.65 * c))
        O[k] = en
    return O

def ag(ad, V, F, m, c, yumusak=True):
    """Numpy dizilerinden ağ. F: (n, 3) ya da (n, 4)."""
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); k = F.shape[1]; me = bpy.data.meshes.new(ad); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(F), k, np.int32)); me.polygons.foreach_set('use_smooth', np.full(len(F), yumusak)); me.update(calc_edges=True)
    o = bpy.data.objects.new(ad, me); me.materials.append(m); c.objects.link(o); return o
def izgara_yuz(n, m, kapali=False):
    """n satır, m sütunluk noktaların dörtgenleri; kapali: sütunlar halka olur."""
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if kapali else m - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); q = (j + 1) % m; return np.stack([i * m + j, i * m + q, (i + 1) * m + q, (i + 1) * m + j], 1)

class Yigin:
    """Çok sayıda küçük parçayı tek ağda toplar (kutu, boru, halka): çizim ve bellek için ucuz."""
    def __init__(s): s.V, s.F, s.n = [], [], 0
    def ekle(s, V, F): s.V.append(np.asarray(V, np.float64)); s.F.append(np.asarray(F, np.int64) + s.n); s.n += len(V)
    def boru(s, yol, r, k=8, kapat=True):
        yol = np.asarray(yol, np.float64); T = np.gradient(yol, axis=0) if len(yol) > 2 else np.repeat((yol[1] - yol[0])[None], 2, 0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; u = np.cross(T[0], [0, 0, 1.0]); u = np.cross(T[0], [1.0, 0, 0]) if np.linalg.norm(u) < 1e-3 else u; u /= np.linalg.norm(u); a = np.arange(k) / k * 2 * math.pi; P = []
        rr = np.broadcast_to(r, (len(yol),))
        for i in range(len(yol)):
            u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); v = np.cross(T[i], u); P.append(yol[i] + rr[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v))
        V = np.concatenate(P); F = izgara_yuz(len(yol), k, True)
        if kapat: V = np.concatenate([V, yol[:1], yol[-1:]]); b, e = len(V) - 2, len(V) - 1; g = (len(yol) - 1) * k; j = np.arange(k); q = (j + 1) % k; F = np.concatenate([F, np.stack([np.full(k, b), q, j, j], 1), np.stack([np.full(k, e), g + j, g + q, g + q], 1)])
        s.ekle(V, F); return s
    def kutu(s, merkez, boy, Rm=None):
        k = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * np.asarray(boy, float)
        if Rm is not None: k = k @ np.asarray(Rm, float).T
        s.ekle(k + np.asarray(merkez, float), [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]); return s
    def halka(s, merkez, Rb, r, k=48, kesit=8, bas=0.0, son=2 * math.pi):
        tam = son - bas > 6.28; a = np.linspace(bas, son, k + 1); P = np.stack([np.cos(a) * Rb, np.sin(a) * Rb, np.zeros_like(a)], 1) + np.asarray(merkez, float); return s.boru(P, r, kesit, kapat=not tam)
    def disk(s, merkez, r, h, k=24, ic=0.0):
        """Yatay flanş: iç yarıçapı olan kalın halka (ic=0: dolu)."""
        a = np.arange(k) / k * 2 * math.pi; cs = np.stack([np.cos(a), np.sin(a)], 1); m = np.asarray(merkez, float); f = lambda rr, z: np.concatenate([m[:2] + cs * rr, np.full((k, 1), m[2] + z)], 1); V = np.concatenate([f(ic, 0), f(r, 0), f(r, h), f(ic, h)]); s.ekle(V, izgara_yuz(4, k, True)); return s
    def nesne(s, ad, m, c, yumusak=False):
        F = np.concatenate(s.F); V = np.concatenate(s.V); o = ag(ad, V, F, m, c, yumusak); o.data.validate()
        if yumusak:
            try: o.data.set_sharp_from_angle(angle=R(40))
            except Exception: pass
        return o

# ------------------------------------------------------------------ gök ve hava
class Gok:
    """bulut.py'nin göğü: hem arka plan hem ortam ışığı. yon: güneşe doğru yatay birim vektör."""
    def __init__(s, ad, yon, guc):
        s.guc = guc; s.az = math.atan2(yon[1], yon[0]); w = bpy.data.worlds.new('gok'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); t = s._doku(nt, tc.outputs['Generated'], os.path.join(GOK, ad + '.exr'))
        nt.links.new(t.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = guc; s.ufuk = os.path.join(GOK, ad + '-ufuk.exr'); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024
    def _doku(s, nt, v, yol):
        im = bpy.data.images.load(yol, check_existing=True); im.colorspace_settings.name = 'Linear Rec.709'; mp = nt.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'; mp.inputs['Rotation'].default_value = (0, 0, -s.az); nt.links.new(v, mp.inputs['Vector']); t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = im; nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    def hava(s, m, D=2500.0, bas=0.0, enk=0.97, taban=None):
        """Hava perspektifi: yüzey, uzaklıkla göğün o yöndeki ufuk rengine karışır. D: havanın yarı saydamlık ölçeği (m)."""
        nt = m.node_tree; N = nt.nodes; L = nt.links.new; ck = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
        if m.get('hava') or not ck.inputs['Surface'].links: return m
        m['hava'] = 1; eski = ck.inputs['Surface'].links[0].from_socket; ge = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ'); L(ge.outputs['Incoming'], sp.inputs['Vector']); cx = N.new('ShaderNodeCombineXYZ'); L(_islem(nt, 'MULTIPLY', sp.outputs['X'], -1.0), cx.inputs['X']); L(_islem(nt, 'MULTIPLY', sp.outputs['Y'], -1.0), cx.inputs['Y']); L(_islem(nt, 'MAXIMUM', _islem(nt, 'MULTIPLY', sp.outputs['Z'], -1.0), 0.03), cx.inputs['Z'])
        t = s._doku(nt, cx.outputs['Vector'], s.ufuk); em = N.new('ShaderNodeEmission'); L(t.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = s.guc
        cd = N.new('ShaderNodeCameraData'); od = _islem(nt, 'DIVIDE', _islem(nt, 'MAXIMUM', _islem(nt, 'SUBTRACT', cd.outputs['View Distance'], bas), 0.0), D)
        if taban:                                                               # alçaktaki pus: yükseldikçe seyrelir
            pz = N.new('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], pz.inputs['Vector']); od = _islem(nt, 'MULTIPLY', od, _islem(nt, 'ADD', 0.35, _islem(nt, 'EXPONENT', _islem(nt, 'DIVIDE', _islem(nt, 'MULTIPLY', _islem(nt, 'MAXIMUM', pz.outputs['Z'], 0.0), -1.0), taban))))
        fac = _islem(nt, 'MULTIPLY', _islem(nt, 'SUBTRACT', 1.0, _islem(nt, 'EXPONENT', _islem(nt, 'MULTIPLY', od, -1.0))), enk); mx = N.new('ShaderNodeMixShader'); L(fac, mx.inputs[0]); L(eski, mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], ck.inputs['Surface']); return m

# ------------------------------------------------------------------ yüzeyler
def _yeni(ad):
    m = bpy.data.materials.new(ad); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes, nt.links.new, nt.nodes['Principled BSDF']
def _es(nt, P, olc, don=(0, 0, 0)):
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = olc; mp.inputs['Rotation'].default_value = don; nt.links.new(P, mp.inputs['Vector']); return mp.outputs['Vector']
def _ao(nt, uzak, ornek=5):
    a = nt.nodes.new('ShaderNodeAmbientOcclusion'); a.samples = 2; a.inputs['Distance'].default_value = uzak; return a.outputs['AO']
def _kabart(nt, h, guc, uzak, normal=None):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = guc; b.inputs['Distance'].default_value = uzak; nt.links.new(h, b.inputs['Height'])
    if normal is not None: nt.links.new(normal, b.inputs['Normal'])
    return b.outputs['Normal']

def yuzey(ad, renk, rough, metal=0.0, tur='boya', asinma=0.5, toz=0.5, cizik=0.5, kenar=0.0008, doku=0.10, ao=0.035, alt=(0.50, 0.50, 0.51), tozrenk=(0.30, 0.235, 0.155)):
    """Kulenin ve dronun yüzeyi. tur: boya (pütürlü mat boya) | polimer | metal.
    Kenarlarda aşınma (yuvarlatılmış normalin yüzey normalinden sapması), girintide kir (ambient occlusion), üst yüzlerde ince toz, çizikler."""
    m, nt, N, L, b = _yeni(ad); P = N.new('ShaderNodeTexCoord').outputs['Object']; ge = N.new('ShaderNodeNewGeometry'); bv = N.new('ShaderNodeBevel'); bv.samples = 2; bv.inputs['Radius'].default_value = kenar
    dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L(bv.outputs['Normal'], dt.inputs[0]); L(ge.outputs['Normal'], dt.inputs[1]); kn = _esle(nt, dt.outputs['Value'], 0.992, 0.80)      # 1: keskin kenar
    A = _ao(nt, ao); oyuk = _esle(nt, A, 0.80, 0.30); lk = _gurultu(nt, P, 7.0, 7, 0.6).outputs['Fac']; ince = _gurultu(nt, P, 85.0, 6, 0.65).outputs['Fac']
    # çizikler: iki yönde çok uzatılmış gürültünün ince tepeleri, geniş lekelerle seyreltilmiş
    c1 = _esle(nt, _gurultu(nt, _es(nt, P, (900, 900, 16), (0.5, 0.35, 0.2)), 1.0, 1).outputs['Fac'], 0.700, 0.745); c2 = _esle(nt, _gurultu(nt, _es(nt, P, (14, 760, 760), (0.2, 0.1, 0.62)), 1.0, 1).outputs['Fac'], 0.705, 0.75)
    ciz = _islem(nt, 'MULTIPLY', _islem(nt, 'MULTIPLY', _islem(nt, 'MAXIMUM', c1, c2), _esle(nt, _gurultu(nt, P, 13.0, 4).outputs['Fac'], 0.50, 0.66)), cizik)
    yip = _islem(nt, 'MULTIPLY', _islem(nt, 'MULTIPLY', _islem(nt, 'MULTIPLY', kn, _esle(nt, _islem(nt, 'ADD', _islem(nt, 'MULTIPLY', ince, 0.55), _islem(nt, 'MULTIPLY', _gurultu(nt, P, 19.0, 4).outputs['Fac'], 0.45)), 0.47, 0.535)), _esle(nt, A, 0.30, 0.60)), asinma); lekeler = _islem(nt, 'MULTIPLY', _esle(nt, _gurultu(nt, P, 46.0, 9, 0.72, 0.4).outputs['Fac'], 0.690, 0.715), asinma)      # yüzeyde tek tük boya kalkması
    yip = _islem(nt, 'MAXIMUM', yip, lekeler); yip = _islem(nt, 'MAXIMUM', yip, _islem(nt, 'MULTIPLY', ciz, 0.55 if tur == 'boya' else 0.25))
    ton = N.new('ShaderNodeHueSaturation'); ton.inputs['Color'].default_value = (*renk, 1); L(_esle(nt, lk, 0.28, 0.72, 0.74, 1.16), ton.inputs['Value']); L(_esle(nt, _gurultu(nt, P, 2.6, 5).outputs['Fac'], 0.3, 0.7, 0.92, 1.06), ton.inputs['Saturation'])
    r2 = _karistir(nt, yip, ton.outputs['Color'], alt if tur == 'boya' else tuple(min(1, v * 3.2 + 0.03) for v in renk) if tur == 'polimer' else tuple(min(1, v * 4.5) for v in renk)); r2 = _karistir(nt, _islem(nt, 'MULTIPLY', oyuk, 0.75), r2, tuple(v * 0.22 for v in renk))                          # girintide koyu kir
    sz = N.new('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'], sz.inputs['Vector']); ust = _islem(nt, 'MULTIPLY', _esle(nt, sz.outputs['Z'], 0.45, 0.95), _esle(nt, _gurultu(nt, P, 22.0, 9, 0.68).outputs['Fac'], 0.36, 0.66)); tz = _islem(nt, 'MULTIPLY', _islem(nt, 'MAXIMUM', _islem(nt, 'MULTIPLY', ust, 0.55), _islem(nt, 'MULTIPLY', oyuk, _esle(nt, lk, 0.35, 0.65))), toz)
    L(_karistir(nt, tz, r2, tozrenk), b.inputs['Base Color'])
    pr = _esle(nt, _gurultu(nt, P, 31.0, 6, 0.62).outputs['Fac'], 0.25, 0.75, max(0.05, rough - 0.10), min(1.0, rough + 0.10)); pr = _islem(nt, 'ADD', pr, _islem(nt, 'MULTIPLY', yip, -0.16 if tur != 'metal' else -0.10)); pr = _islem(nt, 'ADD', pr, _islem(nt, 'MULTIPLY', tz, 0.40)); L(_islem(nt, 'MINIMUM', pr, 1.0), b.inputs['Roughness'])
    if tur == 'boya': L(_islem(nt, 'MULTIPLY', yip, _islem(nt, 'SUBTRACT', 1.0, tz)), b.inputs['Metallic'])
    else: b.inputs['Metallic'].default_value = metal
    if tur == 'boya': dk = _gurultu(nt, P, 1500.0, 2, 0.5).outputs['Fac']
    elif tur == 'polimer':
        vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1500.0; L(P, vo.inputs['Vector']); dk = vo.outputs['Distance']
    else: dk = _gurultu(nt, _es(nt, P, (260, 2600, 2600)), 1.0, 3).outputs['Fac']
    n = _kabart(nt, dk, doku, 0.0003, bv.outputs['Normal']); n = _kabart(nt, _gurultu(nt, P, 420.0, 3, 0.55).outputs['Fac'], 0.30 if tur == 'boya' else 0.16, 0.0007, n); n = _kabart(nt, _islem(nt, 'SUBTRACT', _islem(nt, 'MULTIPLY', _gurultu(nt, P, 38.0, 3).outputs['Fac'], 0.25), yip), 0.30, 0.00035, n); L(n, b.inputs['Normal']); return m

def kule_malzemeleri():
    import urunfilmi; M = getattr(urunfilmi, 'malzemeler_eski', urunfilmi.malzemeler)()
    M.update(kum=yuzey('kum', (0.34, 0.245, 0.125), 0.50, tur='boya', asinma=0.9, toz=0.75, cizik=0.9, doku=0.20, kenar=0.0026, ao=0.05, alt=(0.085, 0.080, 0.078)), kum2=yuzey('kum-koyu', (0.23, 0.165, 0.085), 0.56, tur='boya', asinma=0.85, toz=0.65, cizik=0.7, doku=0.18, kenar=0.0024, ao=0.05, alt=(0.075, 0.070, 0.068)),
             siyah=yuzey('siyah', (0.017, 0.017, 0.019), 0.44, tur='polimer', asinma=0.80, toz=0.50, cizik=0.8, doku=0.14, kenar=0.0018), celik=yuzey('celik', (0.040, 0.040, 0.044), 0.36, metal=1.0, tur='metal', asinma=0.85, toz=0.30, cizik=0.9, doku=0.12, kenar=0.0018),
             vida=yuzey('vida', (0.13, 0.13, 0.135), 0.30, metal=1.0, tur='metal', asinma=0.7, toz=0.30, cizik=0.3, kenar=0.0004, ao=0.006), kaide=yuzey('kaide', (0.012, 0.012, 0.013), 0.60, tur='polimer', asinma=0.45, toz=0.55, cizik=0.4, doku=0.12))
    return M
def dron_malzemesi(o):
    o.data.materials.clear(); o.data.materials.append(yuzey('dron_gri', (0.030, 0.031, 0.034), 0.40, tur='polimer', asinma=0.22, toz=0.22, cizik=0.45, kenar=0.0010, doku=0.14, ao=0.018))

def sac(ad, renk, rough=0.5, metal=0.0, pas=0.4, kir=0.5, panel=0.0, tur='boya'):
    """Tesis yüzeyleri: güneşten solmuş boya ya da galvaniz; dikişlerden aşağı akan pas, dipte çamur, yer yer yıkanma izi. Dünya koordinatında."""
    m, nt, N, L, b = _yeni(ad); ge = N.new('ShaderNodeNewGeometry'); P = ge.outputs['Position']; b.inputs['Metallic'].default_value = metal
    lk = _gurultu(nt, P, 0.22, 9, 0.62).outputs['Fac']; akma = _gurultu(nt, _es(nt, P, (2.6, 2.6, 0.10)), 1.0, 8, 0.62).outputs['Fac']; ince = _gurultu(nt, P, 5.0, 8, 0.66).outputs['Fac']; ps = _islem(nt, 'MULTIPLY', _islem(nt, 'MULTIPLY', _esle(nt, akma, 0.56, 0.72), _esle(nt, lk, 0.40, 0.62)), pas); nk = _islem(nt, 'MULTIPLY', _esle(nt, ince, 0.66, 0.74), pas)
    sp = N.new('ShaderNodeSeparateXYZ'); L(P, sp.inputs['Vector']); dip = _islem(nt, 'MULTIPLY', _esle(nt, _islem(nt, 'ADD', sp.outputs['Z'], _islem(nt, 'MULTIPLY', akma, 2.5)), 3.4, 1.0), kir); ik = _islem(nt, 'MULTIPLY', _esle(nt, _gurultu(nt, _es(nt, P, (1.1, 1.1, 0.06), (0, 0, 0.7)), 1.0, 7).outputs['Fac'], 0.45, 0.70), kir * 0.7)
    r = _karistir(nt, _esle(nt, lk, 0.3, 0.7), tuple(v * 0.80 for v in renk), tuple(min(1, v * 1.10) for v in renk)); r = _karistir(nt, ik, r, tuple(v * 0.45 for v in renk)); r = _karistir(nt, _islem(nt, 'MAXIMUM', ps, nk), r, (0.115, 0.045, 0.018)); r = _karistir(nt, dip, r, (0.075, 0.058, 0.042)); L(r, b.inputs['Base Color'])
    pr = _islem(nt, 'ADD', _esle(nt, ince, 0.3, 0.7, rough - 0.10, rough + 0.10), _islem(nt, 'MULTIPLY', _islem(nt, 'MAXIMUM', ps, dip), 0.35)); L(_islem(nt, 'MINIMUM', pr, 1.0), b.inputs['Roughness'])
    if metal: L(_islem(nt, 'MULTIPLY', metal, _islem(nt, 'SUBTRACT', 1.0, _islem(nt, 'MAXIMUM', ps, dip))), b.inputs['Metallic'])
    L(_kabart(nt, _islem(nt, 'ADD', ince, _islem(nt, 'MULTIPLY', ps, 0.8)), 0.25, 0.012), b.inputs['Normal']); return m

def beton(ad='beton'):
    """Tesis zemini: plaka derzleri, yağ lekeleri, su birikintileri, çatlak."""
    m, nt, N, L, b = _yeni(ad); P = N.new('ShaderNodeNewGeometry').outputs['Position']; br = N.new('ShaderNodeTexBrick'); br.offset = 0.0; br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 6.0; br.inputs['Row Height'].default_value = 6.0; br.inputs['Mortar Size'].default_value = 0.05; L(P, br.inputs['Vector'])
    lk = _gurultu(nt, P, 0.05, 9, 0.62).outputs['Fac']; ince = _gurultu(nt, P, 3.0, 9, 0.7).outputs['Fac']; su = _esle(nt, _gurultu(nt, P, 0.16, 5, 0.5, 0.6).outputs['Fac'], 0.70, 0.72); yag = _esle(nt, _gurultu(nt, P, 0.16, 7, 0.65).outputs['Fac'], 0.60, 0.72)
    r = _karistir(nt, lk, (0.060, 0.058, 0.055), (0.155, 0.148, 0.138)); r = _karistir(nt, 0.35, r, ince, 'OVERLAY'); r = _karistir(nt, _islem(nt, 'MULTIPLY', yag, 0.6), r, (0.018, 0.017, 0.016)); r = _karistir(nt, br.outputs['Fac'], r, (0.02, 0.019, 0.018)); L(_karistir(nt, _islem(nt, 'MULTIPLY', su, 0.72), r, (0.012, 0.012, 0.013)), b.inputs['Base Color'])
    L(_esle(nt, su, 0.0, 1.0, 0.78, 0.045), b.inputs['Roughness']); h = _islem(nt, 'MULTIPLY', _islem(nt, 'SUBTRACT', ince, br.outputs['Fac']), _islem(nt, 'SUBTRACT', 1.0, su)); L(_kabart(nt, h, 0.5, 0.02), b.inputs['Normal']); return m

def toprak(dag=False):
    """Kurak toprak: çakıl tonları, kuru ot örtüsü, nemli oyuklar; dag=True: eğime göre kaya ve otlu yamaç."""
    m, nt, N, L, b = _yeni('dag' if dag else 'toprak2'); ge = N.new('ShaderNodeNewGeometry'); P = ge.outputs['Position']; b.inputs['Roughness'].default_value = 0.93; b.inputs['Specular IOR Level'].default_value = 0.25; sz = N.new('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'], sz.inputs['Vector'])
    if dag:
        bk = _gurultu(nt, P, 0.004, 9, 0.62).outputs['Fac']; ot = _gurultu(nt, P, 0.05, 9, 0.68).outputs['Fac']; r = _karistir(nt, _esle(nt, bk, 0.35, 0.65), (0.17, 0.125, 0.080), (0.30, 0.235, 0.155)); r = _karistir(nt, _esle(nt, ot, 0.46, 0.60, 0.0, 0.75), r, (0.075, 0.075, 0.035))
        kaya = _karistir(nt, _gurultu(nt, _es(nt, P, (0.02, 0.02, 0.20)), 1.0, 9, 0.65).outputs['Fac'], (0.10, 0.088, 0.075), (0.30, 0.27, 0.235)); r = _karistir(nt, _esle(nt, _islem(nt, 'ADD', sz.outputs['Z'], _islem(nt, 'MULTIPLY', _islem(nt, 'SUBTRACT', ot, 0.5), 0.25)), 0.93, 0.82), r, kaya); L(r, b.inputs['Base Color']); L(_kabart(nt, _gurultu(nt, P, 0.10, 12, 0.70).outputs['Fac'], 0.9, 3.0), b.inputs['Normal']); return m
    bk = _gurultu(nt, P, 0.22, 9, 0.62).outputs['Fac']; r = _karistir(nt, _esle(nt, bk, 0.36, 0.66), (0.165, 0.120, 0.078), (0.335, 0.262, 0.178)); ot = _islem(nt, 'MULTIPLY', _esle(nt, _gurultu(nt, P, 0.55, 8, 0.68).outputs['Fac'], 0.50, 0.66), 0.55); r = _karistir(nt, ot, r, (0.21, 0.175, 0.080))
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 46.0; L(P, vo.inputs['Vector']); tn = N.new('ShaderNodeSeparateColor'); L(vo.outputs['Color'], tn.inputs['Color']); tas = N.new('ShaderNodeValToRGB'); e = tas.color_ramp.elements; e[0].color = (0.10, 0.075, 0.055, 1); e[1].color = (0.50, 0.47, 0.42, 1); q = e.new(0.5); q.color = (0.27, 0.215, 0.155, 1); L(tn.outputs[0], tas.inputs['Fac'])
    ck = _islem(nt, 'MULTIPLY', _esle(nt, tn.outputs[1], 0.45, 0.60), _esle(nt, vo.outputs['Distance'], 0.42, 0.30)); r = _karistir(nt, _islem(nt, 'MULTIPLY', ck, 0.8), r, tas.outputs['Color']); r = _karistir(nt, 0.35, r, _gurultu(nt, P, 70.0, 7, 0.7).outputs['Fac'], 'OVERLAY'); r = _karistir(nt, _islem(nt, 'MULTIPLY', _esle(nt, _ao(nt, 0.10, 4), 0.75, 0.30), 0.45), r, (0.055, 0.040, 0.028)); L(r, b.inputs['Base Color'])
    h = _islem(nt, 'ADD', _islem(nt, 'MULTIPLY', ck, 1.0), _islem(nt, 'MULTIPLY', _gurultu(nt, P, 34.0, 8, 0.68).outputs['Fac'], 0.9)); L(_kabart(nt, h, 0.9, 0.012), b.inputs['Normal']); return m

def tek_renk(ad, renkler, rough=0.85, gecir=0.0):
    """Örneklenen her taş, ot ya da çalı için ayrı ton (nesne başına rastgele); gecir: güneşin yapraktan geçmesi."""
    m, nt, N, L, b = _yeni(ad); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = 0.3; oi = N.new('ShaderNodeObjectInfo'); ge = N.new('ShaderNodeNewGeometry'); cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].color = (*renkler[0], 1); e[1].color = (*renkler[-1], 1)
    for i, k in enumerate(renkler[1:-1]): q = e.new((i + 1) / (len(renkler) - 1)); q.color = (*k, 1)
    fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'; L(_islem(nt, 'ADD', oi.outputs['Random'], _islem(nt, 'MULTIPLY', ge.outputs['Random Per Island'], 0.45)), fr.inputs[0]); L(fr.outputs[0], cr.inputs['Fac']); L(cr.outputs['Color'], b.inputs['Base Color'])
    if gecir:
        tr = N.new('ShaderNodeBsdfTranslucent'); L(cr.outputs['Color'], tr.inputs['Color']); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = gecir; ck = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); L(b.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], ck.inputs['Surface'])
    else: P = N.new('ShaderNodeTexCoord').outputs['Object']; L(_kabart(nt, _gurultu(nt, P, 9.0, 10, 0.7).outputs['Fac'], 0.6, 0.05), b.inputs['Normal'])
    return m

# ------------------------------------------------------------------ arazi
def _duz_yukseklik(X, Y):
    """Yakın zemin: hafif dalga, su izleri, kesekler ve çakıl (metre)."""
    h = 0.022 * fbm(X / 2.6, Y / 2.6, 3, 0.5, 3) + 0.030 * fbm(X / 0.9, Y / 0.9, 5, 0.55, 21); s = 1 - np.abs(fbm(X / 3.4, Y / 1.5, 4, 0.5, 33)) * 5.0; h -= 0.030 * np.clip(s, 0, 1) ** 2                                   # sığ su izleri
    ort = np.clip(fbm(X / 1.7, Y / 1.7, 4, 0.55, 51) * 2.2 + 0.62, 0, 1); h += 0.020 * hucre(X / 0.105, Y / 0.105, 61) * ort + 0.009 * hucre(X / 0.043 + 3.7, Y / 0.043, 77); return h
def yukseklik(X, Y):
    d = np.hypot(X, Y); k = np.clip((d - 90) / 900, 0, 1); k = k * k * (3 - 2 * k); k2 = np.clip((d - 700) / 2600, 0, 1); k2 = k2 * k2 * (3 - 2 * k2); return k * (26 * asinmis(X / 520, Y / 520, 9, 5) - 6 + 5 * fbm(X / 60, Y / 60, 6, 0.5, 90)) + k2 * (330 * asinmis(X / 2700 + 0.3, Y / 2700 + 1.1, 11, 14) - 40)

def _tas(tohum, alt=5):
    """Yüksek yüzeyli kaya: küre, rastgele düzlemlerle kesilir, gürültüyle kabartılır."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=alt, radius=1.0); V = np.array([v.co for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); r = np.random.default_rng(tohum); V *= r.uniform([0.8, 0.7, 0.5], [1.25, 1.1, 0.85])
    for _ in range(11): n = r.normal(size=3); n /= np.linalg.norm(n); d = r.uniform(0.52, 0.86); t = V @ n - d; V -= np.where(t > 0, t * 0.92, 0)[:, None] * n
    n = V / np.linalg.norm(V, axis=1, keepdims=True); g = sum(a * (fbm(V[:, i] * f + 5 * i, V[:, j] * f + tohum, 5, 0.55, tohum * 7 + i)) for i, j, a, f in ((0, 1, 0.10, 1.7), (1, 2, 0.10, 1.9), (2, 0, 0.10, 1.8), (0, 2, 0.035, 7.0), (1, 0, 0.035, 6.3))); return V + n * g[:, None], F
def _ot(tohum, n, boy, yay):
    """Kuru ot öbeği: her yaprak beş boğumlu, kıvrılan ince şerit."""
    r = np.random.default_rng(tohum); V, F = [], []
    for i in range(n):
        a = r.uniform(0, 6.28); d = r.uniform(0, 0.055) * yay; h = boy * r.uniform(0.45, 1.0); e = r.uniform(0.10, 0.75) * h * yay; g = r.uniform(0.0012, 0.0030) * (1 + h); y = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-y[1], y[0], 0]); b = np.array([math.cos(a * 1.7) * d, math.sin(a * 1.7) * d, -0.02]); q = np.linspace(0, 1, 6); T0 = len(V) * 2; dus = r.uniform(0.0, 0.35)
        for t in q: p = b + y * e * t ** 1.8 + np.array([0, 0, h * (t - dus * t ** 3)]); w = g * (1 - t) ** 0.6 + 0.0002; V.append((p - s * w, p + s * w))
        for k in range(5): F.append((T0 + 2 * k, T0 + 2 * k + 1, T0 + 2 * k + 3, T0 + 2 * k + 2))
    return np.array(V).reshape(-1, 3), np.array(F)
def _cali(tohum, n=5200):
    """Alçak çalı: dallar ve binlerce küçük yaprak."""
    r = np.random.default_rng(tohum); y = Yigin()
    for i in range(46):
        a = r.uniform(0, 6.28); e = r.uniform(0.25, 1.0); u = np.array([math.cos(a) * e, math.sin(a) * e, r.uniform(0.35, 0.95)]); t = np.linspace(0, 1, 6)[:, None]; yol = u * t * r.uniform(0.6, 1.0) + np.cumsum(r.normal(0, 0.025, (6, 3)), 0) * t; y.boru(yol, 0.012 * (1 - 0.8 * t[:, 0]), 5, False)
    a = r.uniform(0, 6.28, n); z = r.random(n); rr = r.random(n) ** 0.45; c = np.stack([np.cos(a) * rr * (1 - 0.35 * z), np.sin(a) * rr * (1 - 0.35 * z), 0.10 + 0.85 * z * np.sqrt(np.clip(1 - rr ** 2 * 0.75, 0, 1))], 1); c *= (1 + 0.30 * fbm(c[:, 0] * 2.2, c[:, 1] * 2.2 + c[:, 2], 3, 0.5, tohum))[:, None]
    u = r.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(u, r.normal(size=(n, 3))); v /= np.linalg.norm(v, axis=1, keepdims=True); L = r.uniform(0.022, 0.050, n)[:, None]; V = np.stack([c - u * L, c + v * L * 0.42, c + u * L, c - v * L * 0.42], 1).reshape(-1, 3); y.ekle(V, np.arange(n * 4).reshape(-1, 4)); return np.concatenate(y.V), np.concatenate(y.F)

def _kopya(ad, me, konum, c):
    """Aynı ağın çok sayıda örneği. konum: (x, y, z, açı, ölçek, eğim) dizisi."""
    for x, y, z, a, s, e in konum:
        o = bpy.data.objects.new(ad, me); o.matrix_world = Matrix.LocRotScale((x, y, z), Euler((e, e * 0.6, a)), (s, s, s)); c.objects.link(o)

def arazi(c, G, merkez=(0, 0), yon=0.0, boy=(60, 26), adim=0.05, yogun=1.0, bos=None, cali_bos=None, dag=True, zemin_z=None, D=5200.0, ag_boy=None, ag_merkez=None):
    """Zemin (yakında gerçek geometriyle kabaran toprak), taş, ot, çalı ve aşınmış dağlar.
    merkez, yon (rad), boy: ayrıntılı zeminin dikdörtgeni; bos(x, y): içinde bitki ve taş olmayan yer.
    ag_boy, ag_merkez: ayrıntılı ağın yeri bitki ve taşların alanından farklıysa (aynı arazi, başka kadraj)."""
    ab, am = ag_boy or boy, ag_merkez or merkez; r = np.random.default_rng(17); ca, sa = math.cos(yon), math.sin(yon); u = np.arange(-ab[0] / 2, ab[0] / 2 + adim, adim); v = np.arange(-ab[1] / 2, ab[1] / 2 + adim, adim); A, B = np.meshgrid(u, v, indexing='ij'); X = (am[0] + ca * A - sa * B).ravel(); Y = (am[1] + sa * A + ca * B).ravel()
    kn = np.clip(np.minimum(ab[0] / 2 - np.abs(A), ab[1] / 2 - np.abs(B)) / 1.5, 0, 1).ravel(); Z = _duz_yukseklik(X, Y) * (0.25 + 0.75 * kn) - 0.03 * (1 - kn)
    if zemin_z is not None: Z = zemin_z(X, Y, Z)
    tm = G.hava(toprak(), D); ag('zemin', np.stack([X, Y, Z], 1), izgara_yuz(len(u), len(v)), tm, c)
    # çevre: kutupsal ızgara, uzaklaştıkça seyrelir
    n_a = 1800; rr = np.concatenate([np.geomspace(4.0, 90, 160), np.geomspace(92, 9000 if dag else 1500, 620)]); a = np.arange(n_a) / n_a * 2 * math.pi; RR, AA = np.meshgrid(rr, a, indexing='ij'); X = (merkez[0] + RR * np.cos(AA)).ravel(); Y = (merkez[1] + RR * np.sin(AA)).ravel(); Z = yukseklik(X, Y); yk = RR.ravel() < 400; Z[yk] += 0.5 * _duz_yukseklik(X[yk], Y[yk]) - 0.02
    p = X - am[0]; q = Y - am[1]; ic = (np.abs(ca * p + sa * q) < ab[0] / 2 - 0.6) & (np.abs(-sa * p + ca * q) < ab[1] / 2 - 0.6); Z[ic] -= 0.35; F = izgara_yuz(len(rr), n_a, True); uz = RR.ravel()[F[:, 0]] > 260; V = np.stack([X, Y, Z], 1); ag('cevre', V, F[~uz], tm, c); ag('daglar', V, F[uz], G.hava(toprak(dag=True), D), c)
    # örnekler
    bos = bos or (lambda x, y: False); dik = lambda a, b: (merkez[0] + ca * a - sa * b, merkez[1] + sa * a + ca * b)
    def z0(x, y): X = np.array([x]); Y = np.array([y]); d = math.hypot(x, y); return float((_duz_yukseklik(X, Y) * (1 if d < 80 else 0.5) + yukseklik(X, Y))[0])
    def serp(n, yakin_oran, olcek, uzak=170):
        S = []
        while len(S) < n:
            if r.random() < yakin_oran: x, y = dik(r.uniform(-boy[0] / 2, boy[0] / 2), r.normal(0, boy[1] / 5))
            else: d = boy[1] * 0.4 + uzak * r.random() ** 1.5; t = r.uniform(0, 6.283); x, y = merkez[0] + d * math.cos(t), merkez[1] + d * math.sin(t)
            if bos(x, y): continue
            S.append((x, y, 0.0, r.uniform(0, 6.283), olcek(), r.normal(0, 0.12)))
        S = np.array(S); d = np.hypot(S[:, 0], S[:, 1]); S[:, 2] = _duz_yukseklik(S[:, 0].copy(), S[:, 1].copy()) * np.where(d < 80, 1, 0.5) + yukseklik(S[:, 0].copy(), S[:, 1].copy()); return S
    mt = G.hava(tek_renk('tas', [(0.13, 0.112, 0.092), (0.24, 0.212, 0.175), (0.33, 0.305, 0.268), (0.19, 0.155, 0.115)]), D); mo = G.hava(tek_renk('ot', [(0.36, 0.285, 0.125), (0.28, 0.235, 0.105), (0.17, 0.175, 0.070), (0.42, 0.345, 0.180)], 0.7, 0.35), D); mc = G.hava(tek_renk('cali', [(0.070, 0.082, 0.038), (0.115, 0.112, 0.052), (0.155, 0.132, 0.066), (0.085, 0.075, 0.042)], 0.75, 0.30), D)
    top = 0
    for i in range(6):
        V, F = _tas(100 + i, 5 if i < 3 else 4); me = ag('tas', V, F, mt, c).data; bpy.data.objects.remove(bpy.data.objects['tas']); S = serp(int(520 * yogun), 0.72, lambda: 0.018 + 0.055 * r.random() ** 3 + (0.22 * r.random() ** 2 if r.random() < 0.035 else 0)); S[:, 2] += S[:, 4] * 0.12; _kopya('tas', me, S, c); top += len(S) * len(F)
    for i, (n, b, y) in enumerate(((46, 0.34, 1.0), (34, 0.22, 1.4), (60, 0.42, 0.8), (22, 0.13, 1.6))):
        V, F = _ot(200 + i, n, b, y); me = ag('ot', V, F, mo, c, False).data; bpy.data.objects.remove(bpy.data.objects['ot']); S = serp(int((1500, 1700, 900, 2200)[i] * yogun), 0.62, lambda: r.uniform(0.65, 1.35)); _kopya('ot', me, S, c); top += len(S) * len(F)
    for i in range(3):
        V, F = _cali(300 + i); me = ag('cali', V, F, mc, c, False).data; bpy.data.objects.remove(bpy.data.objects['cali']); S = serp(int(190 * yogun), 0.10, lambda: r.uniform(0.22, 0.75), 420); S = np.array([q for q in S if math.hypot(q[0] - merkez[0], q[1] - merkez[1]) > 6 and not (cali_bos and cali_bos(q[0], q[1]))]); _kopya('cali', me, S, c); top += len(S) * len(F)
    print(f'arazi: {sum(len(o.data.polygons) for o in c.objects if o.name in ("zemin", "cevre", "daglar")) / 1e6:.1f} milyon yüzey zemin, {top / 1e6:.0f} milyon yüzey örnek', flush=True)

# ------------------------------------------------------------------ rafineri
def _kabuk(r, h, taban, m, c, x, y, dilim, panel, tohum, derz=0.018, burus=0.012, ad='kabuk'):
    """Sac levhalı silindir: levha derzleri ve sacın hafif burkulması gerçek geometridir."""
    n = max(4, int(h / 0.16)); z = np.linspace(0, h, n); a = np.arange(dilim) / dilim * 2 * math.pi; ZZ, AA = np.meshgrid(z, a, indexing='ij'); u = AA * r; sira = np.floor(ZZ / panel); lev = panel * 2.4
    d1 = np.abs((ZZ / panel) - np.round(ZZ / panel)) * panel; uu = u / lev + 0.5 * (sira % 2); d2 = np.abs(uu - np.round(uu)) * lev; yar = np.maximum(np.exp(-(d1 / 0.05) ** 2), np.exp(-(d2 / 0.05) ** 2)); bur = fbm((u / 1.1).ravel(), (ZZ / 0.9).ravel() + tohum, 3, 0.5, tohum).reshape(u.shape); dv = _aci_np(sira, np.floor(uu), tohum)
    R_ = r - derz * yar + burus * bur * (1 - yar) + (dv - 0.5) * 0.010; V = np.stack([x + np.cos(AA) * R_, y + np.sin(AA) * R_, taban + ZZ], -1).reshape(-1, 3); return ag(ad, V, izgara_yuz(n, dilim, True), m, c)
def _aci_np(i, j, t): n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + t * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.0
def _merdiven(y_, x, y, z0, z1, a, r):
    """Kafesli dikey merdiven."""
    u = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-u[1], u[0], 0]); b = np.array([x, y, 0]) + u * (r + 0.22)
    for k in (-1, 1): y_.boru([b + s * k * 0.23 + [0, 0, z0], b + s * k * 0.23 + [0, 0, z1]], 0.03, 6)
    for z in np.arange(z0 + 0.3, z1, 0.3): y_.boru([b - s * 0.23 + [0, 0, z], b + s * 0.23 + [0, 0, z]], 0.014, 5)
    t = np.linspace(-1.9, 1.9, 9)
    for z in np.arange(z0 + 2.4, z1, 0.95): y_.boru([b + u * (0.10 + 0.40 * math.cos(q * 0.82)) + s * 0.40 * math.sin(q * 0.82) + [0, 0, z] for q in t], 0.018, 5)
    for q in (-1.2, 0, 1.2): p = b + u * (0.10 + 0.40 * math.cos(q * 0.82)) + s * 0.40 * math.sin(q * 0.82); y_.boru([p + [0, 0, z0 + 2.4], p + [0, 0, z1]], 0.013, 5)
def _korkuluk(y_, P, h=1.05, adim=1.2, r=0.024):
    P = np.asarray(P, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(1, int(round(L[-1] / adim))); s = np.linspace(0, L[-1], n + 1); Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1)
    for q in Q: y_.boru([q, q + [0, 0, h]], r, 6)
    for k in (h, h * 0.55): y_.boru(P + [0, 0, k], r * 0.9, 6)
    for i in range(len(P) - 1): d = P[i + 1] - P[i]; l = np.linalg.norm(d); a = math.atan2(d[1], d[0]); y_.kutu((P[i] + P[i + 1]) / 2 + [0, 0, 0.07], (l, 0.01, 0.13), np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]))

def rafineri(BG, FG, G, D=1250.0):
    """sahneler.rafineri'nin üstüne ayrıntı kurar: sac levhalı kolon ve tanklar, merdivenler, korkuluklar, flanşlar, çelik iskelet, ızgara platform.
    Büyük gövdelerin yeri ve boyu değişmez."""
    rnd = random.Random(5); k_ = sac('kolon-boya', (0.34, 0.355, 0.37), 0.46, 0.35, pas=0.45, kir=0.55); t_ = sac('tank-boya', (0.60, 0.60, 0.585), 0.50, 0.0, pas=0.42, kir=0.6); g_ = sac('galvaniz2', (0.46, 0.475, 0.49), 0.40, 0.85, pas=0.30, kir=0.35); b_ = sac('boru2', (0.42, 0.43, 0.435), 0.34, 0.80, pas=0.35, kir=0.35); s_ = sac('celik2', (0.12, 0.13, 0.145), 0.52, 0.25, pas=0.60, kir=0.4); sr = sac('sari2', (0.50, 0.33, 0.03), 0.55, 0.0, pas=0.35, kir=0.45); bt = beton()
    degis = {'gri': k_, 'beyaz': t_, 'galvaniz': g_, 'boru': b_, 'celik': s_, 'zemin': bt, 'sari': sr}
    for col in (BG, FG):
        for o in col.objects:
            for sl in o.material_slots:
                if sl.material and sl.material.name in degis: sl.material = degis[sl.material.name]
    ys, yg, yb, yk = Yigin(), Yigin(), Yigin(), Yigin(); sil = []
    for o in list(BG.objects):
        if o.type != 'MESH' or not o.name.startswith('cyl'): continue
        dx, dy, dz = o.dimensions; x, y, z = o.location; dikey = abs(o.rotation_euler.x) < 0.01 and abs(o.rotation_euler.y) < 0.01
        if not dikey: continue
        r = dx / 2; alt_ = z - dz / 2; m = o.material_slots[0].material
        if m is k_ and dz > 20 and r > 1.4:                                         # damıtma kolonu ya da baca
            sil.append(o); _kabuk(r, dz, alt_, k_, BG, x, y, 132, 1.55, int(x * 3 + y) % 900); a = rnd.uniform(3.6, 5.2)
            if r < 2.45 and dz < 60 and y < 190:
                _merdiven(ys, x, y, 1.0, dz - 1, a, r)
                for zz in np.arange(3.2, dz - 1, rnd.uniform(5.0, 6.5)): ys.disk((x, y, zz), r + 0.16, 0.14, 48, r * 0.96); ys.disk((x, y, zz + 0.17), r + 0.16, 0.14, 48, r * 0.96); [ys.boru([(x + (r + 0.11) * math.cos(q), y + (r + 0.11) * math.sin(q), zz - 0.05), (x + (r + 0.11) * math.cos(q), y + (r + 0.11) * math.sin(q), zz + 0.37)], 0.026, 6) for q in np.arange(24) / 24 * 6.283]
                for i in range(rnd.randint(2, 4)):                                  # yan borular: yukarıdan aşağı inip dirsekle ayrılır
                    q = a + rnd.uniform(0.7, 5.4); zt = dz * rnd.uniform(0.45, 0.98); rb = rnd.uniform(0.13, 0.30); u = np.array([math.cos(q), math.sin(q), 0]); p0 = np.array([x, y, 0]); w = r + rb + 0.35; yol = [p0 + u * (r - 0.1) + [0, 0, zt]] + [p0 + u * (w - 0.45 + 0.45 * math.sin(t)) + [0, 0, zt - 0.45 + 0.45 * math.cos(t)] for t in np.linspace(0.2, 1.57, 6)] + [p0 + u * w + [0, 0, zz] for zz in np.arange(zt - 2, 6.0, -3.0)] + [p0 + u * w + [0, 0, 5.6]]; yb.boru(yol, rb, 14)
                    for zz in np.arange(8, zt - 2, 5.5): yb.disk((*(p0 + u * w)[:2], zz), rb * 1.55, 0.09, 18); yb.disk((*(p0 + u * w)[:2], zz + 0.11), rb * 1.55, 0.09, 18)
        elif m is t_ and dz > 8: sil.append(o); _kabuk(r, dz, alt_, t_, BG, x, y, 420, 2.3, int(x + y * 3) % 900, derz=0.014, burus=0.030, ad='tank'); _tank_ek(ys, yg, yb, x, y, r, dz, rnd)
        elif abs(dz - 0.08) < 0.01 and r > 2: a = np.linspace(0, 6.283, 41); _korkuluk(yg, np.stack([x + np.cos(a) * (r - 0.05), y + np.sin(a) * (r - 0.05), np.full(41, z + 0.04)], 1)); [ys.boru([(x + (r - 1.1) * math.cos(q), y + (r - 1.1) * math.sin(q), z - 1.0), (x + (r - 0.1) * math.cos(q), y + (r - 0.1) * math.sin(q), z - 0.05)], 0.045, 6) for q in np.arange(8) / 8 * 6.283]
    for o in sil: bpy.data.objects.remove(o)
    for o in [o for o in BG.objects if o.name.startswith('sph') and o.dimensions.x > 10]:        # küresel tanklar: kaynak dikişleri, bağ çubukları, tepe platformu
        x, y, z = o.location; bpy.data.objects.remove(o); n, k = 150, 260; t = np.linspace(0.001, math.pi - 0.001, n); a = np.arange(k) / k * 6.28318; TT, AA = np.meshgrid(t, a, indexing='ij'); d1 = np.min([np.abs(TT - q) for q in (0.45, 1.05, 1.57, 2.09, 2.69)], 0) * 6.2; d2 = np.abs(AA / 0.5236 - np.round(AA / 0.5236)) * 0.5236 * 6.2 * np.sin(TT); RR = 6.2 + 0.022 * np.maximum(np.exp(-(d1 / 0.05) ** 2), np.exp(-(d2 / 0.05) ** 2)) + 0.010 * fbm(AA.ravel() * 5, TT.ravel() * 5, 3, 0.5, 8).reshape(TT.shape)
        ag('kure', np.stack([x + RR * np.sin(TT) * np.cos(AA), y + RR * np.sin(TT) * np.sin(AA), z + RR * np.cos(TT)], -1).reshape(-1, 3), izgara_yuz(n, k, True), t_, BG); p = [np.array([x + 5.2 * math.cos(R(q)), y + 5.2 * math.sin(R(q)), 0]) for q in range(0, 360, 60)]
        for i in range(6): A_, B_ = p[i], p[(i + 1) % 6]; ys.boru([A_ + [0, 0, 0.8], B_ + [0, 0, 6.6]], 0.05, 6); ys.boru([B_ + [0, 0, 0.8], A_ + [0, 0, 6.6]], 0.05, 6)
        a = np.linspace(0, 6.283, 25); _korkuluk(yg, np.stack([x + np.cos(a) * 1.6, y + np.sin(a) * 1.6, np.full(25, z + 6.05)], 1)); q = np.linspace(0.3, 2.5, 60); P = np.stack([x + np.cos(q + 3) * (6.5 * np.sin(q) + 0.35), y + np.sin(q + 3) * (6.5 * np.sin(q) + 0.35), z + 6.5 * np.cos(q)], 1); _korkuluk(yg, P, 1.0, 1.0); [yg.kutu(p_, (0.75, 0.75, 0.04)) for p_ in P[::1]]
    # proses iskeletleri: kolonların arasında çok katlı çelik yapı, eşanjörler, borular
    for x, y, nx, ny, kat, ac in ((-66, 98, 3, 2, 6, 0.2), (-34, 104, 3, 2, 5, 0.0), (-98, 100, 3, 2, 5, 0.1), (-14, 122, 2, 3, 7, 0.3), (24, 104, 3, 2, 4, -0.1), (-132, 118, 3, 2, 5, 0.2)):
        a_, kh = 5.2, 5.0; Rm = np.array([[math.cos(ac), -math.sin(ac), 0], [math.sin(ac), math.cos(ac), 0], [0, 0, 1]]); yer = lambda i, j, zz: Rm @ np.array([i * a_, j * a_, 0.0]) + [x, y, zz]
        for i in range(nx + 1):
            for j in range(ny + 1): ys.kutu(yer(i, j, kat * kh / 2), (0.30, 0.30, kat * kh), Rm)
        for f in range(1, kat + 1):
            zz = f * kh
            for j in range(ny + 1): ys.kutu((yer(0, j, zz) + yer(nx, j, zz)) / 2, (nx * a_, 0.18, 0.34), Rm)
            for i in range(nx + 1): ys.kutu((yer(i, 0, zz) + yer(i, ny, zz)) / 2, (0.18, ny * a_, 0.34), Rm)
            if f % 2 == 0 or rnd.random() < 0.5: yk.kutu((yer(0, 0, zz) + yer(nx, ny, zz)) / 2 + [0, 0, 0.2], (nx * a_, ny * a_, 0.05), Rm); K = [yer(0, 0, zz + 0.2), yer(nx, 0, zz + 0.2), yer(nx, ny, zz + 0.2), yer(0, ny, zz + 0.2), yer(0, 0, zz + 0.2)]; _korkuluk(yg, K, 1.05, 1.7)
            i = rnd.randrange(nx); ys.boru([yer(i, 0, zz - kh), yer(i + 1, 0, zz)], 0.07, 6); ys.boru([yer(i + 1, 0, zz - kh), yer(i, 0, zz)], 0.07, 6)
            for q in range(rnd.randint(1, 3)):                                                    # yatay eşanjör ya da kap: iki başı bombeli
                j = rnd.uniform(0.3, ny - 0.3); re = rnd.uniform(0.45, 0.95); x0 = rnd.uniform(0.1, 0.5); x1 = rnd.uniform(nx - 1.0, nx - 0.1); t = np.linspace(0, 1, 26); yol = np.array([yer(x0 + (x1 - x0) * v, j, zz - kh + 1.0 + re) for v in t]); yb.boru(yol, re * np.minimum(1, np.sqrt(np.clip(np.minimum(t, 1 - t) * 14, 0.02, 1))), 28); [yb.boru([yer(x0 + (x1 - x0) * v, j, zz - kh + 1.0 + re), yer(x0 + (x1 - x0) * v + 0.02, j, zz - kh + 1.0 + re)], re * 1.10, 28) for v in (0.14, 0.86)]
            for q in range(4): j = rnd.uniform(0, ny); rb = rnd.uniform(0.07, 0.17); zb = zz - rnd.uniform(0.35, 0.9); yb.boru([yer(-0.6, j, zb), yer(nx + 0.6, j, zb)], rb, 10)
        for q in range(7): i, j = rnd.uniform(0, nx), rnd.uniform(0, ny); rb = rnd.uniform(0.08, 0.2); yb.boru([yer(i, j, 0), yer(i, j, kat * kh * rnd.uniform(0.6, 1.1))], rb, 10)
        _merdiven(ys, *(yer(nx, 0, 0)[:2]), 0.5, kat * kh + 1, ac - 1.2, 0.1)
    # boru rafı: flanşlar, vanalar, kablo tavası
    for x0, y0, x1, y1, L in ((-170, 30, 130, 30, 300), (-12, 30, -12, 180, 150), (36, 30, 36, 150, 120)):
        d = np.array([(x1 - x0) / L, (y1 - y0) / L, 0]); v = np.array([-d[1], d[0], 0]); p0 = np.array([x0, y0, 0.0])
        for i in range(int(L // 7)):
            for q in range(2): of = rnd.uniform(-2.1, 2.1); p = p0 + d * (i * 7 + rnd.uniform(0.5, 6.5)) + v * of + [0, 0, 6.84]; [yb.boru([p + d * k, p + d * (k + 0.10)], 0.36, 18) for k in (0, 0.13)]
            if rnd.random() < 0.45: p = p0 + d * (i * 7 + 3.5) + v * rnd.uniform(-1.8, 1.8) + [0, 0, 6.84]; yb.kutu(p + [0, 0, 0.1], (0.55, 0.55, 0.7)); yb.boru([p, p + [0, 0, 1.15]], 0.05, 8); yb.halka(p + [0, 0, 1.15], 0.34, 0.03, 20, 6)
            A_, B_ = p0 + d * (i * 7) - v * 2.5, p0 + d * (i * 7 + 7) - v * 2.5; ys.boru([A_ + [0, 0, 1], B_ + [0, 0, 6.2]] if i % 2 else [A_ + [0, 0, 6.2], B_ + [0, 0, 1]], 0.05, 6)
        ys.kutu((p0 + np.array([x1, y1, 0])) / 2 + [0, 0, 8.75] + v * 1.6, (L, 0.7, 0.12), np.array([[d[0], v[0], 0], [d[1], v[1], 0], [0, 0, 1]]))
    for o in [o for o in BG.objects if o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name.startswith('alev')]: bpy.data.objects.remove(o)      # meşale: yerine hacimli alev gelir
    # sedde duvarları, variller, yol çizgisi
    for x, y, w, h in ((-95, 70, 38, 36), (-60, 62, 30, 30), (70, 78, 34, 34), (104, 100, 40, 40), (-128, 96, 40, 38)): [yk.kutu((x + a_ * w / 2, y, 0.6), (0.3, h, 1.2)) or yk.kutu((x, y + a_ * h / 2, 0.6), (w, 0.3, 1.2)) for a_ in (-1, 1)]
    ys.nesne('celik-ayrinti', s_, BG); yg.nesne('korkuluklar', g_, BG); yb.nesne('borular', b_, BG, True); yk.nesne('beton-ek', bt, BG)
    # --- ön plan: gerçek ızgara platform, vidalı taban plakaları, kaynak dikişleri
    Z = 14.0; esk = next(o for o in FG.objects if o.material_slots and o.material_slots[0].material.name == 'izgara'); bpy.data.objects.remove(esk); iz = Yigin(); X0, X1, Y0, Y1 = -2.6, 1.9, -1.55, 5.05
    for x in np.arange(X0 + 0.02, X1, 0.034): iz.kutu((x, (Y0 + Y1) / 2, Z - 0.02), (0.004, Y1 - Y0, 0.036))
    for y in np.arange(Y0 + 0.05, Y1, 0.10): iz.boru([(X0, y, Z - 0.006), (X1, y, Z - 0.006)], 0.0042, 6)
    for y in np.arange(Y0, Y1 + 0.1, 1.1): iz.kutu(((X0 + X1) / 2, y, Z - 0.09), (X1 - X0, 0.07, 0.10))
    m_iz = yuzey('izgara-celik', (0.30, 0.31, 0.32), 0.42, metal=0.9, tur='metal', asinma=0.5, toz=0.35, cizik=0.5, ao=0.02); iz.nesne('izgara', m_iz, FG); kn = Yigin(); r = np.random.default_rng(3); pl = Yigin()
    for o in [o for o in FG.objects if o.name.startswith('cyl') and abs(o.dimensions.x - 0.042) < 0.003 and o.dimensions.z > 1.0]:                # korkuluk ayakları: plaka, dört cıvata, kaynak
        x, y, _ = o.location; pl.kutu((x, y, Z + 0.006), (0.10, 0.10, 0.010)); [pl.boru([(x + a_ * 0.036, y + b__ * 0.036, Z + 0.010), (x + a_ * 0.036, y + b__ * 0.036, Z + 0.024)], 0.0085, 6) for a_ in (-1, 1) for b__ in (-1, 1)]; a = np.linspace(0, 6.283, 41); kn.boru(np.stack([x + np.cos(a) * 0.0235, y + np.sin(a) * 0.0235, Z + 0.0125 + 0.0012 * np.sin(a * 19)], 1), 0.0046 + 0.0011 * np.sin(a * 19 + 1), 7, False)
    ped = (-0.1, 3.3)
    for q in np.arange(8) / 8 * 6.283: pl.boru([(ped[0] + 0.205 * math.cos(q), ped[1] + 0.205 * math.sin(q), Z + 0.03), (ped[0] + 0.205 * math.cos(q), ped[1] + 0.205 * math.sin(q), Z + 0.060)], 0.015, 6)
    a = np.linspace(0, 6.283, 201); kn.boru(np.stack([ped[0] + np.cos(a) * 0.110, ped[1] + np.sin(a) * 0.110, Z + 0.041 + 0.002 * np.sin(a * 60)], 1), 0.0090 + 0.0016 * np.sin(a * 60 + 1), 8, False); kn.nesne('kaynak', yuzey('kaynak', (0.16, 0.155, 0.15), 0.45, metal=0.9, tur='metal', asinma=0.3, toz=0.5, ao=0.01), FG, True); pl.nesne('plakalar', m_iz, FG, True)
    for o in FG.objects:                                                      # ön plandaki boyalı ve galvaniz parçalar yakın plan malzemesi alır
        for sl in o.material_slots:
            if sl.material is k_: sl.material = bpy.data.materials.get('kaide-gri') or yuzey('kaide-gri', (0.20, 0.215, 0.23), 0.46, tur='boya', asinma=1.0, toz=0.8, cizik=0.9, doku=0.20, kenar=0.003, ao=0.10, alt=(0.12, 0.055, 0.028))
            elif sl.material in (g_, b_): sl.material = m_iz
            elif sl.material is s_: sl.material = bpy.data.materials.get('celik-on') or yuzey('celik-on', (0.10, 0.108, 0.12), 0.50, tur='boya', asinma=0.7, toz=0.5, cizik=0.5, doku=0.14, kenar=0.0015, ao=0.06)
            elif sl.material is sr: sl.material = bpy.data.materials.get('sari-on') or yuzey('sari-on', (0.50, 0.33, 0.03), 0.50, tur='boya', asinma=0.8, toz=0.5, cizik=0.8, doku=0.14, kenar=0.0015, ao=0.05, alt=(0.16, 0.10, 0.07))
    for m in list({sl.material for o in BG.objects for sl in o.material_slots if sl.material}):
        if not m.name.startswith(('sodyum', 'led', 'kirmizi', 'alev', 'pencere')): G.hava(m, D, bas=25.0, taban=45.0)
    print(f'rafineri: {sum(len(o.data.polygons) for o in BG.objects if o.type == "MESH") / 1e6:.2f} milyon yüzey', flush=True)

def _tank_ek(ys, yg, yb, x, y, r, h, rnd):
    """Tank: döner merdiven, rüzgâr kuşakları, tepe korkuluğu, dip bağlantıları."""
    for z in (h * 0.55, h * 0.93): ys.halka((x, y, z), r + 0.10, 0.10, 120, 6)
    a = np.linspace(0, 6.283, 81); _korkuluk(yg, np.stack([x + np.cos(a) * (r - 0.1), y + np.sin(a) * (r - 0.1), np.full(81, h + 0.35)], 1), 1.05, 2.2); a0 = rnd.uniform(3.4, 4.6); n = int(h / 0.21); q = a0 + np.arange(n) * 0.27 / r; P = np.stack([x + np.cos(q) * (r + 0.5), y + np.sin(q) * (r + 0.5), 0.2 + np.arange(n) * 0.21], 1)
    for i in range(n): c_, s_ = math.cos(q[i]), math.sin(q[i]); yg.kutu(P[i], (0.85, 0.27, 0.035), np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]]))
    _korkuluk(yg, np.stack([x + np.cos(q) * (r + 0.92), y + np.sin(q) * (r + 0.92), P[:, 2]], 1)[::3], 1.0, 1.3)
    for i in range(5): t = rnd.uniform(3.2, 6.2); u = np.array([math.cos(t), math.sin(t), 0]); p = np.array([x, y, 0]) + u * r; rb = rnd.uniform(0.18, 0.35); z = rnd.uniform(0.7, 1.6); yb.boru([p + [0, 0, z], p + u * 2.4 + [0, 0, z]], rb, 14); [yb.boru([p + u * k + [0, 0, z], p + u * (k + 0.1) + [0, 0, z]], rb * 1.6, 16) for k in (0.5, 0.63, 1.7, 1.83)]

# ------------------------------------------------------------------ uzak yapıların bir kez hesaplanması
def yansit(BG, yol):
    """Arka planın yüksek kaliteli tek karesini (yol + .exr/.json) kendi geometrisinin üstüne yansıtır: paralaks, odak ve duman her karede doğru kalır, ışık yeniden hesaplanmaz."""
    import json
    K = json.load(open(yol + '.json')); im = bpy.data.images.load(yol + '.exr'); im.colorspace_settings.name = 'Linear Rec.709'; m = bpy.data.materials.new('yansitma'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; N.remove(N['Principled BSDF']); P = N.new('ShaderNodeNewGeometry').outputs['Position']
    f = N.new('ShaderNodeVectorMath'); f.operation = 'SUBTRACT'; f.inputs[1].default_value = K['yer']; L(P, f.inputs[0])
    def nokta(v): d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; d.inputs[1].default_value = v; L(f.outputs['Vector'], d.inputs[0]); return d.outputs['Value']
    z = _islem(nt, 'MAXIMUM', nokta(K['ileri']), 0.1); cx = N.new('ShaderNodeCombineXYZ'); L(_islem(nt, 'ADD', 0.5, _islem(nt, 'MULTIPLY', _islem(nt, 'DIVIDE', nokta(K['sag']), z), K['odak'])), cx.inputs['X']); L(_islem(nt, 'ADD', 0.5, _islem(nt, 'MULTIPLY', _islem(nt, 'DIVIDE', nokta(K['yukari']), z), K['odak'] * K['oran'])), cx.inputs['Y'])
    t = N.new('ShaderNodeTexImage'); t.image = im; t.extension = 'EXTEND'; t.interpolation = 'Cubic'; L(cx.outputs['Vector'], t.inputs['Vector']); lp = N.new('ShaderNodeLightPath'); kis = N.new('ShaderNodeVectorMath'); kis.operation = 'MINIMUM'; kis.inputs[1].default_value = (1.6, 1.4, 1.2); L(t.outputs['Color'], kis.inputs[0]); em = N.new('ShaderNodeEmission'); L(_karistir(nt, lp.outputs['Is Camera Ray'], kis.outputs['Vector'], t.outputs['Color']), em.inputs['Color']); L(em.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs['Surface']); m.cycles.emission_sampling = 'NONE'
    for o in list(BG.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
        elif o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(m)

# ------------------------------------------------------------------ uzak sırtlar ve havadaki toz
def sirtlar(c, G, goz, yon, en=5.2, D=4200.0):
    """Sensör kamerasının baktığı uzak sıradağlar: aşınmış yükseklik alanı; uzaklaştıkça göğün rengine karışır. yon: bakış yönü (yatay), en: açı (derece)."""
    n, k = 420, 520; rr = np.geomspace(500, 7000, n); a = np.radians(np.linspace(-en, en, k)); RR, AA = np.meshgrid(rr, a, indexing='ij'); p = math.atan2(yon[1], yon[0]); dx = RR * np.cos(AA); dy = RR * np.sin(AA); q = asinmis((dx / 1500).ravel(), (dy / 1500).ravel(), 7, 23).reshape(RR.shape); q2 = asinmis((dx / 210).ravel(), (dy / 210).ravel(), 8, 29).reshape(RR.shape)
    e = np.radians(1.2 + 1.35 * np.clip((RR - 500) / 5200, 0, 1) ** 0.8); Z = goz[2] + RR * np.tan(e) + RR * (0.030 * (q - 0.33) + 0.050 * fbm((dx / 1300).ravel(), (dy / 700).ravel() + 3.3, 5, 0.42, 71).reshape(RR.shape)); X = goz[0] + dx * math.cos(p) - dy * math.sin(p); Y = goz[1] + dx * math.sin(p) + dy * math.cos(p); ag('sirtlar', np.stack([X, Y, Z], -1).reshape(-1, 3), izgara_yuz(n, k), G.hava(sac('sirt', (0.17, 0.115, 0.075), 0.9, pas=0.0, kir=0.0), D), c)

def toz_zerresi(c, merkez, yon, boy, adet, hiz, sure, bas=-1, cap=(0.0004, 0.0016), tohum=6, parlak=0.55):
    """Işıkta parlayan ince toz: üç katman, her biri kendi hızıyla sürüklenir. boy: kutunun ölçüsü (yon ekseninde, yanda, düşeyde)."""
    r = np.random.default_rng(tohum); m, nt, N, L, b = _yeni('toz'); b.inputs['Base Color'].default_value = (0.75, 0.62, 0.46, 1); b.inputs['Roughness'].default_value = 0.9; tr = N.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (0.95, 0.80, 0.60, 1); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = parlak; ck = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); L(b.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], ck.inputs['Surface'])
    y = Vector((yon[0], yon[1], 0)).normalized(); s = Vector((-y.y, y.x, 0)); K = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float); F = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
    for i in range(3):
        n = adet // 3; P = r.uniform(-0.5, 0.5, (n, 3)) * boy; P = np.asarray(merkez) + P[:, :1] * np.array(y) + P[:, 1:2] * np.array(s) + P[:, 2:] * np.array([0, 0, 1.0]); q = (cap[0] + (cap[1] - cap[0]) * r.random(n) ** 3)[:, None, None]; V = (P[:, None] + K[None] * q * r.uniform(0.5, 1.3, (n, 6, 1))).reshape(-1, 3); o = ag('toz', V, (F[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3), m, c, False); h = np.asarray(hiz) * (0.6 + 0.4 * i) + r.normal(0, 0.03, 3)
        for f, t in ((bas, bas / 24), (bas + sure + 2, (bas + sure + 2) / 24)): o.location = h * t; o.keyframe_insert('location', frame=f)
        ad = o.animation_data.action; egri = [f for l in ad.layers for st in l.strips for bg in st.channelbags for f in bg.fcurves] if hasattr(ad, 'layers') else ad.fcurves
        for f in egri:
            for kp in f.keyframe_points: kp.interpolation = 'LINEAR'
