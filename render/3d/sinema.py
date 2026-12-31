"""Simülasyon filminin sinematik sürümü (29 Aralık 2026): gün batımı ışığı ve tamamı 3B kare dizileri.

    isik       Araç görüntülerinin yeniden aydınlatılması için aynı sahne iki ışıkla render edilir: kapalı hava ve gün batımı.
               İkisinin oranı render/rotus/sinema_isik.py ile aracın kendi görüntüsüne uygulanır (araç render'ı ve markası değişmez).
               --kare genis | yakin | uzak      --hal kapali | aksam
    dronlar    Geniş araç planındaki dronun saydam zeminli kareleri (uçuş ve takla), gün batımı ışığında
    kovalama   Alçaktan uçan dronun arkasından ve yanından giden kamera (kare dizisi)
    sensor     Kulenin elektro-optik kamerasından yaklaşan dron, uzun odaklı mercek (kare dizisi)   --yer arazi | tesis
    kule_cekimi  Araç üstündeki kulenin hedefe dönmesi, takip ve ateş; alçak açı, dar alan derinliği (kare dizisi)
    vurus      Ağır çekim: metal bulutu ve dronun parçalanması (kare dizisi)
    tesis      Rafineri platformu: kule, gelen dron, atış ve düşüş; kayan kamera (kare dizisi)   --plan genel | kule | vurus
Ortak seçenekler: --yuzde 100 --ornek N --bas i --son j --adim k --kareler a,b --atla 1 --cikti KLASOR
    PY=<bpy kurulu python>; $PY render/3d/sinema.py isik --kare genis --hal aksam
"""
import bpy, bmesh, json, math, os, random, sys, time
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[1:]; sys.argv = [sys.argv[0], 'sinema', '--kalite', 'final']
import urunfilmi, sahneler, pikap3b, dron3b, zengin, duman
urunfilmi.malzemeler_eski = urunfilmi.malzemeler
from urunfilmi import kule, tripod, malzemeler, R, bagla
KOK = os.path.dirname(os.path.abspath(__file__)); DEPO = os.path.join(KOK, '..', '..'); VARLIK = os.path.join(DEPO, 'simulasyon', 'assets')
def opt(ad, v): return type(v)(ARGS[ARGS.index('--' + ad) + 1]) if '--' + ad in ARGS else v
FPS = 24
yum = lambda p: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, p)))

# ------------------------------------------------------------------ ışık
GUNES_YON = Vector((-0.747, 0.664, 0.0))                # gün batımında ışığın yatay ilerleyişi: kulenin arkasından drona doğru
def aksam(c, yuk=13.0, yon=GUNES_YON, guc=5.2, gok=0.55, aci=0.9, renk=(1.0, 0.62, 0.33)):
    """Gün batımı: alçak ve sıcak güneş, soğuk gök ışığı."""
    y = Vector(yon).normalized(); az = math.atan2(-y.y, -y.x)                                              # güneşin bulunduğu yön
    w = bpy.data.worlds.new('aksam'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    s = nt.nodes.new('ShaderNodeTexSky'); s.sky_type = 'MULTIPLE_SCATTERING'; s.sun_elevation = R(max(yuk * 0.55, 2.0)); s.sun_rotation = math.pi / 2 - az; s.sun_disc = False; s.aerosol_density = 2.2
    bg.inputs['Strength'].default_value = gok * 0.18; nt.links.new(s.outputs[0], bg.inputs['Color'])
    ld = bpy.data.lights.new('gunes', 'SUN'); ld.energy = guc; ld.angle = R(aci); ld.color = renk; lo = bpy.data.objects.new('gunes', ld); c.objects.link(lo)
    lo.rotation_euler = Vector((y.x * math.cos(R(yuk)), y.y * math.cos(R(yuk)), -math.sin(R(yuk)))).to_track_quat('-Z', 'Y').to_euler(); return lo, az

def kapali(c):                                          # simfilm.kapali_hava ile aynı ışık
    sahneler.sky(elev_deg=48, rot_deg=0, strength=0.07, aerosol=4.5, sun_intensity=0.0)
    for n in bpy.context.scene.world.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeTexSky': n.sun_disc = False
    ld = bpy.data.lights.new('gunes', 'SUN'); ld.energy = 5.0; ld.angle = R(28); ld.color = (1.0, 0.97, 0.93); lo = bpy.data.objects.new('gunes', ld); c.objects.link(lo)
    lo.rotation_euler = Vector((-0.12, -0.62, -0.78)).to_track_quat('-Z', 'Y').to_euler()

def ayar(en, boy, ornek, pozlama=0.0, ham=False):
    sc = urunfilmi.ayar(en, boy, ornek, pozlama=pozlama); sc.cycles.samples = opt('ornek', ornek); sc.render.resolution_percentage = opt('yuzde', 100)
    if ham:
        sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
        sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '16'
    return sc

def plaka_kamerasi(sc, kare):
    """Araç görüntülerinin paralel izdüşüm kamerası; sahne.json'daki izdüşüm matrisinden geri kurulur."""
    S = json.load(open(os.path.join(VARLIK, 'sahne.json'))); G = S['arac_genis']; pm = G['pm']; A = np.array(G['A']) * np.array([[3840], [2160]]) / pm      # satırlar: sağ ve aşağı birim yönleri
    sag, asagi = Vector(A[0]).normalized(), Vector(A[1]).normalized(); ileri = sag.cross(asagi).normalized()                                      # kameranın baktığı yön
    if ileri.z > 0: ileri = -ileri
    kule3 = Vector(G['kule3']); 
    if kare in ('genis', 'uzak'): px, en = G['kule'], 25.0
    else:                                               # yakın plan: ölçek iki namlunun uzaklığından
        a, g = S['arac']['namlu'], G['namlu']; o = math.hypot((a[0][0] - a[1][0]) * 16, (a[0][1] - a[1][1]) * 9) / math.hypot((g[0][0] - g[1][0]) * 16, (g[0][1] - g[1][1]) * 9); px, en = S['arac']['kule'], 25.0 / o
    merkez = kule3 - sag * ((px[0] - 0.5) * en) - asagi * ((px[1] - 0.5) * en * 9 / 16)
    if kare == 'uzak': en = 100.0                        # geniş planla aynı merkez, dört katı en
    cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co; cd.type = 'ORTHO'; cd.ortho_scale = en; cd.clip_start = 0.1; cd.clip_end = 400; yer = merkez - ileri * 120
    co.matrix_world = Matrix(((sag.x, -asagi.x, -ileri.x, yer.x), (sag.y, -asagi.y, -ileri.y, yer.y), (sag.z, -asagi.z, -ileri.z, yer.z), (0, 0, 0, 1))); bpy.context.view_layer.update(); return co, kule3

def arazi_genislet(c, boyut=170):
    """Ayrıntılı zemini ve otları 100 metrelik kadraja yayar (açılıştaki dalış)."""
    from pikap3b import yukseklik, nesne, _rastgele_renk
    uz = bpy.data.objects['arazi']
    for v in uz.data.vertices:
        if max(abs(v.co.x), abs(v.co.y)) < boyut / 2 + 8: v.co.z -= 0.6
    me = bpy.data.meshes.new('zemin2'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=420, y_segments=420, size=boyut / 2)
    for v in bm.verts: v.co.z = yukseklik(v.co.x, v.co.y) - (0.05 if max(abs(v.co.x), abs(v.co.y)) < 34 else 0)
    bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new('zemin2', me); o.data.materials.append(bpy.data.objects['zemin'].data.materials[0]); c.objects.link(o)
    rnd = random.Random(21); bm = bmesh.new()
    for i in range(5200):
        x, y = rnd.uniform(-boyut / 2, boyut / 2), rnd.uniform(-boyut / 2, boyut / 2)
        if math.hypot(x, y) < 24 or (abs(y) < 1.6 and x < 3): continue
        z0 = yukseklik(x, y)
        for k in range(rnd.randint(6, 12)):
            b = rnd.uniform(0, 6.2832); h = rnd.uniform(0.10, 0.38); e = rnd.uniform(0.1, 0.55); g = rnd.uniform(0.004, 0.008); kk = Vector((x + rnd.uniform(-0.06, 0.06), y + rnd.uniform(-0.06, 0.06), z0 - 0.01)); yo = Vector((math.cos(b), math.sin(b), 0)); ya = Vector((-yo.y, yo.x, 0)) * g
            v = [bm.verts.new(q) for q in (kk - ya, kk + ya, kk + yo * h * e + Vector((0, 0, h)))]; bm.faces.new(v)
    nesne('otlar2', bm, _rastgele_renk('ot2', [(0.33, 0.27, 0.11), (0.25, 0.22, 0.09), (0.15, 0.17, 0.06), (0.36, 0.30, 0.14)], rough=0.8), c, aci=0)

def isik(cikti):
    kare, hal = opt('kare', 'genis'), opt('hal', 'aksam'); sahneler.reset(); c = sahneler.coll('arazi'); pikap3b.arazi(c)
    if kare == 'uzak': arazi_genislet(c)
    if opt('arac', 1): pikap3b.pikap(c)
    M = malzemeler(); kok, yat, dik = kule(c, M, 0.0, 12.0); tripod(c, M, 0.95, kok)
    sc = ayar(opt('en', 1920), opt('en', 1920) * 9 // 16, 48, ham=not opt('goster', 0)); co, k3 = plaka_kamerasi(sc, kare); kok.rotation_euler.z = R(140); bpy.context.view_layer.update(); kok.location += k3 - dik.matrix_world.translation
    if hal == 'aksam': aksam(c, yuk=opt('yuk', 13.0), yon=Matrix.Rotation(R(opt('don', 0.0)), 3, 'Z') @ GUNES_YON)
    else: kapali(c)
    if opt('goster', 0): sc.view_settings.exposure = opt('pozlama', -0.5)
    urunfilmi.kare(os.path.join(cikti, f'{kare}-{hal}' + ('.jpg' if opt('goster', 0) else '.exr')))

class _Havasiz:                                          # yukarıdan bakan paralel izdüşümde hava perspektifi yoktur
    def hava(self, m, D, *a, **k): return m
def _iz_y(x): return 0.0016 * np.minimum(0.0, x + 3.0) ** 2                                  # aracın geldiği yol: hafif kıvrılır
def _iz_kabartma(X, Y, Z):
    """Tekerlek izi: iki yanı kabarmış, içi sıkışmış ve diş desenli oluk; tekerin altında zemin düzdür."""
    Z = Z * 0.78; d = np.abs(np.abs(Y - _iz_y(X)) - pikap3b.TEKER_Y); arka = np.clip((1.9 - X) / 0.35, 0, 1); ic = np.clip((0.165 - d) / 0.045, 0, 1) * arka; sirt = np.exp(-((d - 0.20) / 0.045) ** 2) * arka; sol = np.clip(1.15 - (np.abs(X) - 4) / 60, 0.35, 1); s = (d * 9 + X) / 0.115; dis = np.clip(np.sin(2 * np.pi * s) * 1.6, -1, 1)
    Z = Z * (1 - 0.85 * ic) + ic * (-0.020 + 0.006 * dis) * sol + sirt * 0.016 * sol
    for x in (pikap3b.ON_DINGIL, pikap3b.ARKA_DINGIL):
        t = np.clip(1.5 - np.hypot(X - x, np.abs(Y) - pikap3b.TEKER_Y) / 0.30, 0, 1); Z = Z * (1 - t) - 0.004 * t
    return Z
def zemin(cikti):
    """Araç görüntülerinin yeni zemini: aynı kamera, aynı güneş, kabartmalı arazi. Araç ve kule kameraya görünmez, gölgeleri zemine düşer. --kare genis | yakin | uzak"""
    kare = opt('kare', 'genis'); sahneler.reset(); c = sahneler.coll('arazi'); a = sahneler.coll('arac'); pikap3b.pikap(a); kok, yat, dik = kule(a, malzemeler(), 0.0, 12.0); tripod(a, malzemeler(), 0.95, kok); en = opt('en', 3840 if kare != 'uzak' else 3200)
    sc = ayar(en, en * 9 // 16, opt('ornek', 24), ham=not opt('goster', 0)); co, k3 = plaka_kamerasi(sc, kare); kok.rotation_euler.z = R(140); bpy.context.view_layer.update(); kok.location += k3 - dik.matrix_world.translation
    for o in a.all_objects: o.visible_camera = False
    M = co.matrix_world; il = -M.col[2].xyz; yer = M.translation; m = yer - il * (yer.z / il.z); boy, adim = {'yakin': ((20, 18), 0.0125), 'genis': ((44, 42), 0.03), 'uzak': ((178, 172), 0.09)}[kare]
    zengin.arazi(c, _Havasiz(), merkez=(-3, 0), boy=(84, 80), yogun=opt('yogun', 1.5), adim=adim, ag_boy=boy, ag_merkez=(m.x, m.y), dag=False, zemin_z=_iz_kabartma, bos=lambda x, y: (abs(x) < 3.1 and abs(y) < 1.2) or (x < 2.2 and abs(abs(y - float(_iz_y(np.float64(x)))) - pikap3b.TEKER_Y) < 0.24), cali_bos=lambda x, y: abs(x - m.x) < 26 and abs(y - m.y) < 25)      # aracın çevresinde çalı yok: kamera açılınca kadraja giren yuvarlak çalı ikinci bir dron sanılıyordu
    aksam(c, yuk=13.0, yon=GUNES_YON)
    if opt('goster', 0): sc.view_settings.exposure = opt('pozlama', -0.5)
    if opt('pencere', ''): x0, x1, y0, y1 = (float(v) for v in opt('pencere', '').split(',')); sc.render.use_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, 1 - y1, 1 - y0       # karenin yalnızca bir parçası, dışı boş
    os.makedirs(cikti, exist_ok=True); t0 = time.time(); urunfilmi.kare(os.path.join(cikti, f'zemin-{kare}' + ('.jpg' if opt('goster', 0) else '.exr'))); print('zemin', kare, round(time.time() - t0), 'sn', flush=True)

# ------------------------------------------------------------------ kare dizileri: ortak
def anahtar(o, fn, n, bas=-1):
    """Nesnenin yerini ve dönüşünü her karede anahtarlar (hareket bulanıklığı için kareler arası doğrusal)."""
    for i in range(bas, n + 2):
        v = fn(i / FPS)
        for ad in ('location', 'rotation_euler', 'scale'):
            if ad in v: setattr(o, ad, v[ad]); o.keyframe_insert(ad, frame=i)
    ad = o.animation_data.action
    try: egriler = ad.fcurves
    except AttributeError: egriler = [f for l in ad.layers for st in l.strips for b in st.channelbags for f in b.fcurves]
    for f in egriler:
        for k in f.keyframe_points: k.interpolation = 'LINEAR'

def anahtar_deger(veri, alan_, fn, n):
    for i in range(-1, n + 2): setattr(veri, alan_, fn(i / FPS)); veri.keyframe_insert(alan_, frame=i)

def cek(cikti, ad, n, en=1920, boy=1080, ornek=20, pozlama=0.0, perde=0.5, kur=None):
    sc = ayar(en, boy, ornek, pozlama=pozlama); sc.cycles.denoising_quality = 'BALANCED'; sc.cycles.denoising_prefilter = 'ACCURATE'; sc.cycles.adaptive_threshold = 0.015; sc.render.use_persistent_data = True; sc.render.use_motion_blur = perde > 0; sc.render.motion_blur_shutter = perde; sc.cycles.max_bounces = opt('sekme', 4); sc.cycles.volume_biased = True; sc.cycles.volume_step_rate = opt('hacim', 1.0); sc.cycles.volume_max_steps = 256; sc.cycles.volume_bounces = 1
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 96; d = os.path.join(cikti, ad); os.makedirs(d, exist_ok=True)
    liste = [int(v) for v in opt('kareler', '').split(',') if v] or list(range(opt('bas', 0), min(opt('son', n), n), opt('adim', 1)))
    if opt('pencere', ''): x0, x1, y0, y1 = (float(v) for v in opt('pencere', '').split(',')); sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, 1 - y1, 1 - y0       # deneme: karenin bir parçası
    for i in liste:
        yol = os.path.join(d, f'k{i:03d}.jpg')
        if os.path.exists(yol) and opt('atla', 0): continue
        (kur or sc.frame_set)(i); t0 = time.time(); sc.render.filepath = yol;       # kur: sahne zamanı kare sırasından ayrı ilerliyorsa
        bpy.ops.render.render(write_still=True); print(f'{ad} {i}/{n} {time.time() - t0:.1f} sn', flush=True)

GOK = None                                               # son kurulan gök (hava perspektifi bununla verilir)
def gok_aksam(c, yuk=7.0, yon=GUNES_YON, guc=4.5, gok=0.11, renk=(1.0, 0.60, 0.32), aci=0.6, ad='aksam'):
    """Perspektif çekimler için gün batımı göğü: hacimli bulutlar (bulut.py) arka planı ve ortam ışığını, ayrı bir güneş doğrudan ışığı verir."""
    global GOK
    y = Vector(yon).normalized(); az = math.atan2(-y.y, -y.x); GOK = zengin.Gok(ad, (math.cos(az), math.sin(az)), gok)
    ld = bpy.data.lights.new('gunes', 'SUN'); ld.energy = guc; ld.angle = R(aci); ld.color = renk; lo = bpy.data.objects.new('gunes', ld); c.objects.link(lo)
    lo.rotation_euler = Vector((y.x * math.cos(R(yuk)), y.y * math.cos(R(yuk)), -math.sin(R(yuk)))).to_track_quat('-Z', 'Y').to_euler(); return Vector((math.cos(az), math.sin(az), 0))     # güneşe doğru birim vektör

def dron_kur(c, kanat=True, donme=1900.0, n=0, parcali=False):
    """Dron: kullanıcının modeli + dönen gerçek kanatlar. parcali: iki kolu kopabilen sürüm. Döner: kök, kollar."""
    kok, ledler = dron3b.dron_yukle(c, pervane=False); k = dron3b.GERCEK; govde = bpy.data.objects['dron_govde']; zengin.dron_malzemesi(govde); m = govde.data.materials[0]
    pm = urunfilmi.pbr('kanat', (0.02, 0.02, 0.022), 0.35, kenar=0.0); kollar = []; motor = [Vector((-my * k, mx * k, (mz + 2.5) * k)) for mx, my, mz in dron3b.MOTOR]
    if parcali:
        for i, mp in enumerate(motor):
            o = govde.copy(); o.data = govde.data.copy(); o.name = f'kol{i}'; c.objects.link(o); bm = bmesh.new(); bm.from_mesh(o.data)
            icte = lambda f: (lambda q: (q.x - mp.x) ** 2 + (q.y - mp.y) ** 2 < (0.074 + 0.008 * noise.noise(q * 90)) ** 2)(f.calc_center_median())
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if not icte(f)], context='FACES'); bm.to_mesh(o.data); bm.free(); o.parent = kok; kollar.append(o)
            if i < len(ledler): ledler[i].parent = o                                # koldaki ışık kolla birlikte kopar
        bm = bmesh.new(); bm.from_mesh(govde.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if any((lambda q: (q.x - mp.x) ** 2 + (q.y - mp.y) ** 2 < (0.074 + 0.008 * noise.noise(q * 90)) ** 2)(f.calc_center_median()) for mp in motor)], context='FACES'); bm.to_mesh(govde.data); bm.free()
    ledler[0].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 5.5; ledler[0].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.25, 0.01, 0.01, 1)      # kırmızı kalsın, beyaza patlamasın
    pervaneler = []
    for i, mp in enumerate(motor):
        e = bpy.data.objects.new(f'pervane{i}', None); c.objects.link(e); e.location = mp; e.parent = kollar[i] if parcali else kok
        for a in (0, 180):                                                      # iki kanat: uca doğru incelen, burulan ince yüzey
            bm = bmesh.new(); H = []
            for j in range(9):
                r = (0.008 + 0.080 * j / 8); g = 0.0085 * (1.0 - 0.55 * j / 8) * (0.7 if j == 0 else 1); bur = R(24 - 15 * j / 8)
                H.append([bm.verts.new((r, s_ * g * math.cos(bur), s_ * g * math.sin(bur) + 0.0008 * u)) for s_, u in ((-1, 0), (1, 0), (1, 1), (-1, 1))])
            for A, B in zip(H, H[1:]):
                for q in range(4): bm.faces.new((A[q], A[(q + 1) % 4], B[(q + 1) % 4], B[q]))
            me = bpy.data.meshes.new('kanat'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('kanat', me); o.data.materials.append(pm); c.objects.link(o); o.rotation_euler.z = R(a); o.parent = e
        cyl_ = sahneler.cyl(0.010, (0, 0, -0.006), (0, 0, 0.004), m, c, verts=24); cyl_.parent = e; pervaneler.append(e)
    if n:
        for i, e in enumerate(pervaneler):
            yon = 1 if i in (0, 3) else -1; h = donme if not callable(donme) else None
            anahtar(e, lambda t, i=i, yon=yon: {'rotation_euler': (0, 0, yon * R((donme(t) if callable(donme) else h * t) + 40 * i))}, n)
    return kok, kollar

def dronlar(cikti):
    """Geniş araç planındaki dron: aynı paralel kameradan, gün batımı ışığında; uçuş ve takla kareleri (kanatlar dönerken bulanık)."""
    rnd = np.random.default_rng(5); sahneler.reset(); c = sahneler.coll('dron'); sc = ayar(400, 400, 48, pozlama=opt('pozlama', 0.1)); co, k3 = plaka_kamerasi(sc, 'genis'); kok, _ = dron_kur(c, donme=2300.0, n=2); aksam(c, yuk=13.0, guc=6.5, gok=0.9)
    M = co.matrix_world.copy(); ileri = M.to_3x3() @ Vector((0, 0, -1)); M.translation = -ileri * 20; co.matrix_world = M; co.data.ortho_scale = 0.9; sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
    bas = R(140 + 180); pozlar = [(0.0, R(17), bas)] + [(R(40 * i + 15 * rnd.random()), R(17 + 33 * i), bas + R(24 * i)) for i in range(1, 17)]
    for i, e in enumerate(pozlar): kok.rotation_euler = e; sc.frame_set(1); sc.render.filepath = os.path.join(cikti, f'ust{i:02d}.png'); bpy.ops.render.render(write_still=True)
    print('dron', len(pozlar), flush=True)

def kovalama(cikti):
    """Alçaktan uçan FPV dron: kamera arkasında ve yanında, güneşe karşı."""
    n = opt('n', 52); sahneler.reset(); c = sahneler.coll('sahne'); g = gok_aksam(c, yuk=6.5, guc=5.0); kok, _ = dron_kur(c, donme=4300.0, n=n); d = Matrix.Rotation(R(26), 3, 'Z') @ g; zengin.arazi(c, GOK, merkez=tuple(d.xy * 12), yon=math.atan2(d.y, d.x), boy=(100, 24), cali_bos=lambda x, y: abs(-d.y * x + d.x * y) < 3.4); yan = Vector((-d.y, d.x, 0)); hiz = 27.0; bas = -d * 32
    sars = lambda t, o: noise.noise(Vector((t * 2.3, o, 0.3))) * 0.05 + noise.noise(Vector((t * 7.0, o, 4.3))) * 0.012
    yol = lambda t: bas + d * hiz * t + yan * (0.35 * math.sin(t * 1.9)) + Vector((0, 0, 1.75 + 0.18 * math.sin(t * 2.6 + 0.6)))
    psi = math.atan2(d.y, d.x)
    anahtar(kok, lambda t: {'location': yol(t), 'rotation_euler': (R(9 * math.cos(t * 1.9 + 0.5)), R(24 + 3 * math.sin(t * 2.6)), psi + R(4 * math.sin(t * 1.9)))}, n)
    cam = urunfilmi.kamera((0, 0, 2), (1, 0, 2), 34, fstop=2.8, odak=1.5); cam.data.clip_end = 20000
    def k(t):
        q = yum(t / (n / FPS)); X = yol(t * 0.985 + 0.0); X = bas + d * hiz * t; yer = X - d * (1.75 - 0.55 * q) - yan * (0.80 - 0.95 * q) + Vector((sars(t, 1) * 0.6, sars(t, 2) * 0.6, 1.86 - 0.05 * q + sars(t, 3)))
        hedef = yol(t) + d * 0.35 + Vector((0, 0, 0.06)); e = (hedef - yer).to_track_quat('-Z', 'Y').to_euler(); e.z += sars(t, 5) * 0.12; e.y += 0; return {'location': yer, 'rotation_euler': e}
    onceki = [None]
    def k2(t):
        v = k(t); e = v['rotation_euler']
        if onceki[0] is not None: e.make_compatible(onceki[0])
        onceki[0] = e.copy(); return v
    anahtar(cam, k2, n); cek(cikti, 'kovalama', n, pozlama=opt('pozlama', 0.45), perde=0.28)

def sensor(cikti):
    """Kulenin elektro-optik kamerasından yaklaşan dron: uzun odaklı mercek, arkada bulanık tepeler. --yer arazi | tesis"""
    yer_ = opt('yer', 'arazi'); n = opt('n', {'arazi': 32, 'tesis': 28}[yer_]); sahneler.reset(); c = sahneler.coll('sahne'); g = gok_aksam(c, yuk=7.0, yon=Matrix.Rotation(R(opt('don', 9.0)), 3, 'Z') @ GUNES_YON, guc=6.5, gok={'arazi': 0.095, 'tesis': 0.075}[yer_])
    d = -Vector((GUNES_YON[0], GUNES_YON[1], 0)).normalized(); yan = Vector((-d.y, d.x, 0)); K0 = Vector((0, 0, 40.0)); kok, _ = dron_kur(c, donme=3700.0, n=n); uz = lambda t: 21.0 - 7.0 * t / (n / FPS); Y = 0.066
    P = lambda t: K0 + d * uz(t) + yan * (0.16 * math.sin(t * 2.4)) + Vector((0, 0, uz(t) * Y + 0.05 * math.cos(t * 3.1))); psi = math.atan2(-d.y, -d.x)
    anahtar(kok, lambda t: {'location': P(t), 'rotation_euler': (R(7 * math.cos(t * 2.4)), R(19 + 2 * math.sin(t * 3)), psi + R(5 * math.sin(t * 1.7)))}, n)
    if yer_ == 'arazi':                                                      # uzak sıradağlar, geriye doğru pusla açılır
        zengin.sirtlar(c, GOK, K0, d)
    ad_ = bpy.data.lights.new('dolgu', 'AREA'); ad_.energy = opt('dolgu', 9000.0); ad_.size = 6; ad_.color = (0.72, 0.84, 1.0); ao = bpy.data.objects.new('dolgu', ad_); c.objects.link(ao); ao.location = K0 + d * 8 + yan * -5 + Vector((0, 0, 3)); ao.rotation_euler = (P(0.6) - ao.location).to_track_quat('-Z', 'Y').to_euler()
    cam = urunfilmi.kamera(K0, P(0), 400, fstop=5.6, odak=20); cam.data.clip_end = 20000
    def k(t):
        e = (P(t * 0.96) + yan * 0.02 * math.sin(t * 9) + Vector((0, 0, 0.012 * math.sin(t * 13))) - K0).to_track_quat('-Z', 'Y').to_euler(); return {'location': K0, 'rotation_euler': e}
    anahtar(cam, k, n); anahtar_deger(cam.data.dof, 'focus_distance', lambda t: uz(t), n); cek(cikti, 'sensor-' + yer_, n, pozlama=opt('pozlama', -1.55)); sc = bpy.context.scene; J = []
    for i in range(n): sc.frame_set(i); J.append(urunfilmi.piksel(kok.matrix_world.translation))
    json.dump({'dron': J, 'uzaklik': [uz(i / FPS) for i in range(n)]}, open(os.path.join(cikti, f'sensor-{yer_}.json'), 'w'))

def flans():
    """Kulenin alt flanşının, kök noktasına göre yüksekliği (tripod tablasının değmesi gereken yer)."""
    o = bpy.data.objects['taban']; k = bpy.data.objects['kule'].matrix_world.inverted() @ o.matrix_world; V = [k @ v.co for v in o.data.vertices]; return min(q.z for q in V if math.hypot(q.x, q.y) > 0.09)

def arac_ustu(c, yukselis=12.0):
    M = zengin.kule_malzemeleri(); taban = pikap3b.pikap(c); kok, yat, dik = kule(c, M, 0.0, yukselis); once = set(c.objects); tripod(c, M, ebeveyn=kok); bpy.context.view_layer.update()
    U = flans(); D = Matrix.Translation((0, 0, -0.95)) @ Matrix.Diagonal((1, 1, 1 + U / 0.95, 1)) @ Matrix.Translation((0, 0, 0.95))      # tabla kulenin flanşına değsin: tripod, ayak uçları yerinde kalarak uzatılır
    for o in set(c.objects) - once: o.matrix_basis = D @ o.matrix_basis
    kok.location = (-1.86, 0.0, taban + 0.95); kok.rotation_euler.z = R(140); bpy.context.view_layer.update(); return kok, yat, dik

def uclar(dik):
    import simfilm
    return simfilm.namlu_uclari(dik)

def namlu_dumani(c, uc, yon, kare_, incelik=(0.04, 0.08, 0.40, 0.9)):
    """İki namludan çıkan kısa, ince duman (duman.py benzetimi). Aralık benzetimle uyuşmazsa ölçek düzeltilir."""
    ara = (uc[0] - uc[1]).length; yg = opt('barut', 5.5); m = duman.malzeme('barut', (0.80, 0.77, 0.73), yg, 0.45, tel=7.0); g = m.node_tree.nodes['yogun'].inputs[1]
    for i, q in enumerate(incelik): g.default_value = yg * q; g.keyframe_insert('default_value', frame=kare_ + i)      # ilk karelerde ince: alevin ışığıyla pamuk gibi parlamasın
    return duman.koy(c, 'namlu', (uc[0] + uc[1]) / 2 - yon * 0.06, yon, m, kare_, ara / duman.ARA, y_yon=uc[0] - uc[1])

def kule_cekimi(cikti):
    """Araç üstündeki kule hedefe döner, izler ve ateş eder."""
    n = opt('n', 60); sahneler.reset(); c = sahneler.coll('sahne'); kok, yat, dik = arac_ustu(c); g = gok_aksam(c, yuk=8.0, yon=Matrix.Rotation(R(opt('don', 150.0)), 3, 'Z') @ GUNES_YON, guc=5.0)
    zengin.arazi(c, GOK, merkez=(0, 0), boy=(24, 24), adim=0.06, yogun=0.7, bos=lambda x, y: abs(x) < 3.2 and abs(y) < 1.3)
    P = dik.matrix_world.translation.copy(); T_ATES = opt('ates', 50) / FPS
    def tepme(t): v = t - T_ATES; return 0 if v < 0 else 1.5 * math.exp(-v * 9) * math.cos(v * 24)
    anahtar(yat, lambda t: {'rotation_euler': (0, 0, R(-34 * (1 - yum(t / 1.15)) + 1.2 * yum((t - 1.2) / 1.2)))}, n); anahtar(dik, lambda t: {'rotation_euler': (0, -R(3 + 9 * yum((t - 0.25) / 1.1) + 1.8 * yum((t - 1.3) / 1.1) + tepme(t)), 0)}, n)
    uc, yon = uclar(dik); y = Vector((yon.x, yon.y, 0)).normalized(); s = Vector((-y.y, y.x, 0)); sn = opt('yan', 1.0)
    cam = urunfilmi.kamera(P, P + y, opt('lens', 50.0), fstop=2.0, odak=1.6); cam.data.clip_end = 20000; A = P + y * opt('kx', 1.9) + s * sn * opt('ky', 1.05) + Vector((0, 0, opt('kz', -0.16))); B = A + s * sn * -0.22 + y * 0.12 + Vector((0, 0, 0.05))
    def k(t):
        q = yum(t / (n / FPS)); yer = A.lerp(B, q); sa = [noise.noise(Vector((t * 1.4, o, 0))) * 0.010 + (tepme(t) * 0.004 if t > T_ATES else 0) for o in (1, 2, 3)]; yer = yer + Vector(sa); hedef = P + Vector((0, 0, opt('hz', 0.13))) + y * opt('hx', 0.25)
        return {'location': yer, 'rotation_euler': (hedef - yer).to_track_quat('-Z', 'Y').to_euler()}
    anahtar(cam, k, n); anahtar_deger(cam.data.dof, 'focus_distance', lambda t: (P + y * 0.12 + Vector((0, 0, 0.2)) - k(t)['location']).length, n)
    kr = bpy.context.scene.frame_current; bpy.context.scene.frame_set(int(round(T_ATES * FPS))); bpy.context.view_layer.update(); atis = uclar(dik); bpy.context.scene.frame_set(kr)      # namlunun atış anındaki yeri
    print('atış sapması', [round((a - b).length, 3) for a, b in zip(atis[0], uc)], round(math.degrees(atis[1].angle(yon)), 2), 'kare', kr)
    # alev ışığı: namlu uçlarında tek karelik parlama
    for i, u in enumerate(atis[0]):
        ld = bpy.data.lights.new(f'alev{i}', 'POINT'); ld.color = (1.0, 0.62, 0.28); ld.shadow_soft_size = 0.05; lo = bpy.data.objects.new(f'alev{i}', ld); c.objects.link(lo); lo.location = u + atis[1] * 0.14
        anahtar_deger(ld, 'energy', lambda t: 0.0 if t < T_ATES - 0.001 else 36.0 * math.exp(-(t - T_ATES) * 34), n)
    namlu_dumani(c, *atis, int(round(T_ATES * FPS)), (0.0, 0.015, 0.12, 0.42, 0.8)); zengin.toz_zerresi(c, P + y * 0.8 + s * sn * 0.4, y, (3.2, 2.4, 1.6), 420, s * 0.22 + Vector((0, 0, 0.04)), n, cap=(0.0003, 0.0010))
    sc = bpy.context.scene; J = []
    cek(cikti, opt('ad', 'kule'), n, pozlama=opt('pozlama', -0.05))
    for i in range(n): sc.frame_set(i); bpy.context.view_layer.update(); u, yy = uclar(dik); J.append({'uc': [urunfilmi.piksel(q) for q in u], 'ileri': urunfilmi.piksel(u[0] + yy * 0.3)})
    json.dump({'ates': T_ATES, 'kareler': J}, open(os.path.join(cikti, opt('ad', 'kule') + '.json'), 'w'))

def parcalar(c, merkez, hiz0, n, t0, hizlandir=1.0, adet=90, yay=2.6, boy=0.012, tohum=4, yercekimi=9.81, m=None, kivilcim=36):
    """Vuruştan sonra saçılan kırıklar ve kıvılcımlar. hizlandir: ekrandaki bir saniyenin gerçek saniye karşılığı (ağır çekimde < 1)."""
    rnd = random.Random(tohum); m = m or urunfilmi.pbr('kirik', (0.024, 0.024, 0.027), 0.40, kenar=0.0); kv = bpy.data.materials.new('kivilcim'); kv.use_nodes = True; b = kv.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1.0, 0.55, 0.18, 1); b.inputs['Emission Strength'].default_value = 60.0
    kart = urunfilmi.pbr('kart', (0.012, 0.075, 0.035), 0.32, kenar=0.0)
    for i in range(adet + kivilcim):
        kiv = i >= adet; bm = bmesh.new(); u = boy * (0.10 if kiv else (0.16 + 1.9 * rnd.random() ** 2.6) * (2.2 if rnd.random() < 0.06 else 1))
        if kiv: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=u)
        elif i % 11 == 3:                                                     # kablo parçası
            kb = [Vector((u * 3 * (q / 9 - 0.5), u * 0.8 * math.sin(q * 0.6 + i), u * 0.7 * math.cos(q * 0.5 + i))) for q in range(10)]; hal = [[bm.verts.new(k + Vector((0, math.cos(a) * 0.0011, math.sin(a) * 0.0011))) for a in np.arange(7) / 7 * 6.283] for k in kb]
            for A, B in zip(hal, hal[1:]):
                for j in range(7): bm.faces.new((A[j], A[(j + 1) % 7], B[(j + 1) % 7], B[j]))
        else:                                                                 # çentikli kenarlı, hafif bükük kabuk kırığı
            ns = rnd.randint(16, 24); e1, e2 = rnd.uniform(0.5, 1.0), rnd.uniform(0.3, 0.8); egri_ = rnd.uniform(-0.35, 0.35) / max(u, 1e-4); kal = rnd.uniform(0.0006, 0.0013); ks = [rnd.uniform(0.62, 1.0) for _ in range(6)]
            kon = [(lambda a: (u * e1 * math.cos(a) * w_, u * e2 * math.sin(a) * w_))(6.2832 * q / ns) for q in range(ns) for w_ in [ks[q * 6 // ns] * rnd.uniform(0.86, 1.06)]]; H = []
            for z in (-kal, kal): H.append([[bm.verts.new((x * s_, y * s_, z + egri_ * (x * x + 0.4 * y * y) * s_ * s_)) for x, y in kon] for s_ in (1.0, 0.55)] + [bm.verts.new((0, 0, z))])
            for y_, ters in ((H[0], 1), (H[1], 0)):
                for j in range(ns):
                    k_ = (j + 1) % ns; f1 = (y_[0][j], y_[0][k_], y_[1][k_], y_[1][j]); f2 = (y_[1][j], y_[1][k_], y_[2]); bm.faces.new(f1[::-1] if ters else f1); bm.faces.new(f2[::-1] if ters else f2)
            for j in range(ns): bm.faces.new((H[0][0][j], H[0][0][(j + 1) % ns], H[1][0][(j + 1) % ns], H[1][0][j]))
        me = bpy.data.meshes.new('kirik'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('kirik', me); o.data.materials.append(kv if kiv else kart if i % 9 == 4 else m); c.objects.link(o)
        yon = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0.15, 1))).normalized(); h = Vector(hiz0) * rnd.uniform(0.2, 1.0) + yon * yay * rnd.uniform(0.15, 1.0) * (1.9 if kiv else 1.0); X0 = Vector(merkez) + yon * rnd.uniform(0.0, 0.07); w = [rnd.uniform(-26, 26) for _ in range(3)]; e0 = [rnd.uniform(0, 6.28) for _ in range(3)]
        def f(t, X0=X0, h=h, w=w, e0=e0, kiv=kiv):
            v = (t - t0) * hizlandir
            if v < 0: return {'location': X0, 'rotation_euler': e0, 'scale': (0, 0, 0)}
            olc = max(0.0, 1 - v / (0.10 if hizlandir < 0.5 else 0.35)) if kiv else 1.0
            return {'location': X0 + h * v * (1 - 0.35 * min(v, 1)) - Vector((0, 0, 0.5 * yercekimi * v * v)), 'rotation_euler': [e0[j] + w[j] * v for j in range(3)], 'scale': (olc,) * 3}
        anahtar(o, f, n)

def sacma(c, hedef, yon, n, t0, hiz, adet=70, yaricap=0.0021, dagilim=0.22, uzun=0.9, tohum=9):
    """Metal bulutu: hedefe doğru giden saçmalar. t0: bulutun ortasının hedefe vardığı an; hiz: ekrandaki hız (m/sn)."""
    rnd = random.Random(tohum); m = urunfilmi.pbr('sacma', (0.62, 0.60, 0.57), 0.22, metal=1.0, kenar=0.0); yon = Vector(yon).normalized(); a = yon.orthogonal().normalized(); b = yon.cross(a)
    for i in range(adet):
        r = dagilim * math.sqrt(rnd.random()); q = rnd.uniform(0, 6.28); X = Vector(hedef) + a * r * math.cos(q) + b * r * math.sin(q) + yon * rnd.gauss(0, uzun / 2); o = sahneler.sphere(yaricap, X, m, c, name='sacma'); hh = hiz * rnd.uniform(0.94, 1.06)
        anahtar(o, lambda t, X=X, hh=hh: {'location': X + yon * hh * (t - t0)}, n)

def vurus(cikti):
    """Ağır çekim: metal bulutu dronu parçalar. Kamera dronun önünde, güneş arkada."""
    n = opt('n', 44); T = 11 / FPS; YAVAS = 0.075; sahneler.reset(); c = sahneler.coll('sahne'); g = gok_aksam(c, yuk=9.0, guc=9.0, gok=0.075); yan = Vector((-g.y, g.x, 0)); M0 = Vector((0, 0, 30.0))
    kok, kollar = dron_kur(c, donme=1250.0, n=n, parcali=True); psi = math.atan2(-g.y, -g.x) + R(24); at = (yan * 0.75 + Vector((0, 0, 0.42)) + g * 0.25).normalized()       # saçmanın geliş yönü
    def govde(t):
        v = max(0.0, t - T); q = 1 - math.exp(-v * 3.2); return {'location': M0 + at * 0.17 * q + Vector((0, 0, -0.10 * v * v)) - g * 0.25 * min(t, T), 'rotation_euler': (R(3 + 74 * q), R(12 - 40 * q), psi + R(52 * q))}
    anahtar(kok, govde, n); rnd = random.Random(3); motor = [Vector((-my * dron3b.GERCEK, mx * dron3b.GERCEK, mz * dron3b.GERCEK)) for mx, my, mz in dron3b.MOTOR]
    for i, kol in enumerate(kollar):                                          # ilk ve üçüncü kol kopar
        if i not in (0, 3): continue
        def kf(t, i=i):
            v = max(0.0, t - T - 0.04 * i); d = Vector((motor[i].x, motor[i].y, 0)).normalized(); ang = (2.6 if i == 0 else -2.0) * (1 - math.exp(-v * 1.6)); E = Euler((ang * 0.8, ang * 0.5, ang)); mp = motor[i]
            return {'rotation_euler': E, 'location': mp + (d * 0.34 + Vector((0, 0, 0.16 if i else -0.10))) * (1 - math.exp(-v * 1.3)) - E.to_matrix() @ mp}
        anahtar(kol, kf, n)
    parcalar(c, M0 - g * 0.11, at * 1.6, n, T, hizlandir=YAVAS * 2.0, adet=260, yay=3.4, boy=0.0085, kivilcim=70); sacma(c, M0 - g * 0.11, at, n, T, 2.9, adet=150, yaricap=0.0048, dagilim=0.26, uzun=1.1)
    ad_ = bpy.data.lights.new('dolgu', 'AREA'); ad_.energy = 85; ad_.size = 1.2; ad_.color = (0.72, 0.84, 1.0); ao = bpy.data.objects.new('dolgu', ad_); c.objects.link(ao); ao.location = M0 - g * 1.8 - yan * 1.1 + Vector((0, 0, 0.9)); ao.rotation_euler = (M0 - ao.location).to_track_quat('-Z', 'Y').to_euler()
    cam = urunfilmi.kamera((0, 0, 0), (1, 0, 0), 62, fstop=2.0, odak=1.2)
    def k(t):
        q = t / (n / FPS); yer = M0 - g * (1.42 - 0.20 * q) + yan * (0.34 - 0.16 * q) + Vector((0, 0, -0.30 + 0.05 * q)); vv = t - T; s_ = 0.010 * math.exp(-vv * 8) * math.sin(vv * 70) if vv > 0 else 0; hedef = M0 + at * 0.15 * (1 - math.exp(-max(vv, 0) * 2.2)) - Vector((0, 0, 0.085 * max(vv, 0) ** 2)) - g * 0.1 + Vector((0, 0, 0.005 + s_))
        return {'location': yer, 'rotation_euler': (hedef - yer).to_track_quat('-Z', 'Y').to_euler()}
    anahtar(cam, k, n); anahtar_deger(cam.data.dof, 'focus_distance', lambda t: (M0 - g * 0.06 - k(t)['location']).length, n)
    duman.koy(c, 'isabet', M0 - g * 0.11, at, duman.malzeme('toz-bulutu', (0.62, 0.56, 0.50), opt('toz', 16.0), 0.45, 0.15), int(round(T * FPS)))
    # vuruş parlaması
    ld = bpy.data.lights.new('vurus', 'POINT'); ld.color = (1.0, 0.66, 0.32); ld.shadow_soft_size = 0.03; lo = bpy.data.objects.new('vurus', ld); c.objects.link(lo); lo.location = M0 - g * 0.2 - at * 0.08; anahtar_deger(ld, 'energy', lambda t: 0.0 if t < T - 0.02 else 7.0 * math.exp(-(t - T) * 9), n)
    if opt('donmus', 0): return donmus_vurus(cikti, cam, M0, g, yan, at, T)
    cek(cikti, 'vurus', n, pozlama=opt('pozlama', -0.25)); sc = bpy.context.scene; J = []
    for i in range(n): sc.frame_set(i); J.append(urunfilmi.piksel(kok.matrix_world.translation))
    json.dump({'vurus': T, 'dron': J}, open(os.path.join(cikti, 'vurus.json'), 'w'))

def kamera_kur(cam, yer, hedef, lens, odak, yatis=0.0):
    e = (Vector(hedef) - Vector(yer)).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(R(yatis), 3, 'Z'); cam.location = yer; cam.rotation_euler = e.to_euler(); cam.data.lens = lens; cam.data.dof.focus_distance = odak

def donmus_vurus(cikti, cam, M0, g, yan, at, T):
    """Açılış: vuruşla birlikte zaman donar, kamera asılı kalan parçaların çevresinden dolanıp altına iner (vurus --donmus 1)."""
    n = opt('n', 54); cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.dof.aperture_fstop = 4.0; sc = bpy.context.scene; f0 = T * FPS
    def kur(i):
        f = f0 + 8.9 * (1 - math.exp(-i / 4.2)); sc.frame_set(int(f), subframe=f - int(f))                             # zaman hızla yavaşlar ve durur
        q = i / (n - 1); q = 1 - (1 - q) ** 1.9; az = R(147 - 205 * q); yk = R(-20 - 17 * q); r = 1.28 - 0.24 * q; hedef = M0 + at * 0.10 + Vector((0, 0, 0.03))
        s_ = 0.012 * math.exp(-i / 2.6) * math.sin(i * 2.4); yer = hedef + (g * math.cos(az) + yan * math.sin(az)) * r * math.cos(yk) + Vector((0, 0, r * math.sin(yk) + s_)); sag = (hedef - yer).cross(Vector((0, 0, 1))).normalized(); kamera_kur(cam, yer, hedef + Vector((0, 0, s_ - 0.03 * q)) - sag * 0.09 * q, 30, r - 0.06, -9 + 17 * q)
    cek(cikti, 'giris-donmus', n, pozlama=opt('pozlama', -0.22), perde=0, kur=kur)

def saldiri(cikti):
    """Açılışın ilk çekimi: araca dalan dron arkadan ve yukarıdan. Yalnızca dron, saydam zeminde; sayfada kullanıcının araç görüntüsünün üstüne bindirilir.
    Kamera, araç görüntüsünün bakış yönüne bakar; güneş de aynı yerdedir."""
    n = opt('n', 44); sahneler.reset(); c = sahneler.coll('dron'); sc = ayar(1200, 760, 40, pozlama=opt('pozlama', 0.7)); co, k3 = plaka_kamerasi(sc, 'genis'); M = co.matrix_world.to_3x3(); ileri = M @ Vector((0, 0, -1)); yuk = M @ Vector((0, 1, 0)); sag = M @ Vector((1, 0, 0)); bpy.data.objects.remove(co)
    kok, _ = dron_kur(c, donme=opt('devir', 1900.0), n=n); aksam(c, yuk=13.0, guc=6.5, gok=0.9); d = Vector((ileri.x, ileri.y, 0)).normalized(); psi = math.atan2(d.y, d.x) - R(opt('sapma', 16.0))      # araç kameranın sağ ilerisinde: dron oraya döner
    ld = bpy.data.lights.new('zemin', 'AREA'); ld.energy = opt('dolgu', 9.0); ld.size = 2.0; ld.color = (1.0, 0.80, 0.58); lo = bpy.data.objects.new('zemin', ld); c.objects.link(lo); lo.location = -ileri * 1.2 - sag * 1.0 + yuk * 0.2; lo.rotation_euler = (-lo.location).to_track_quat('-Z', 'Y').to_euler()      # kumdan yansıyan ışık
    sal = lambda t, o, h=2.0: noise.noise(Vector((t * h, o, 1.7)))
    anahtar(kok, lambda t: {'location': sag * 0.018 * sal(t, 1, 3) + yuk * 0.014 * sal(t, 2, 3), 'rotation_euler': (R(opt('yatis', 9.0) + 9 * sal(t, 3, 1.6) + 1.6 * sal(t, 4, 9)), R(opt('egim', 27.0) + 5 * sal(t, 5, 1.8)), psi + R(4 * sal(t, 6, 1.5)))}, n)
    cam = urunfilmi.kamera(-ileri * 1.05 + yuk * 0.10, Vector((0, 0, 0)), opt('lens', 60.0)); cam.data.clip_end = 100
    sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.3; yer = os.path.join(cikti, 'giris-saldiri'); os.makedirs(yer, exist_ok=True)
    for i in [int(v) for v in opt('kareler', '').split(',') if v] or range(n):
        y = os.path.join(yer, f'k{i:03d}.png')
        if os.path.exists(y) and opt('atla', 0): continue
        sc.frame_set(i); t0 = time.time(); sc.render.filepath = y; bpy.ops.render.render(write_still=True); print(f'saldiri {i}/{n} {time.time() - t0:.1f} sn', flush=True)

def yansima(K, D, C, r):
    """Dış bükey küresel aynada D noktasının K'den görüldüğü yer: |K-X|+|X-D| yolunu en kısa yapan küre noktası."""
    a = (K - C).normalized(); b = (D - C).normalized(); e = a.angle(b); lo, hi = 0.0, 1.0; X = lambda q: C + (a.lerp(b, q) if e < 1e-4 else (a * math.sin((1 - q) * e) + b * math.sin(q * e)) / math.sin(e)).normalized() * r
    f = lambda q: (K - X(q)).length + (X(q) - D).length
    for _ in range(60):
        m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if f(m1) < f(m2): hi = m2
        else: lo = m1
    return X((lo + hi) / 2)

def giris(cikti):
    """Filmin açılışı. --plan mercek: kamera kuleden merceğine girer, gelen dron orada yansır | kule: kule hedefe döner | gunes: dron güneşin içinden gelip kameranın üstünden geçer (filmde şimdilik kullanılmıyor).
    İlk çekimdeki dron saldiri ile, donmuş vuruş vurus --donmus 1 ile çekilir."""
    plan = opt('plan', 'mercek'); n = opt('n', {'mercek': 42, 'gunes': 33, 'kule': 27}[plan]); sahneler.reset(); c = sahneler.coll('sahne'); sc = bpy.context.scene
    UZ = ((0.80, 1.14, 1.20, 1.24, 1.40), (1.75, 1.02, 0.62, 0.0, -4.0)); sal = lambda t, o, h=2.0: noise.noise(Vector((t * h, o, 0.7)))
    if plan == 'gunes':
        g = gok_aksam(c, yuk=4.0, guc=6.0); yan = Vector((-g.y, g.x, 0)); psi = math.atan2(-g.y, -g.x)
        zengin.arazi(c, GOK, merkez=tuple(g.xy * 9), yon=math.atan2(g.y, g.x), boy=(46, 24), adim=0.06, yogun=0.8, cali_bos=lambda x, y: abs(-g.y * x + g.x * y) < 4); kd, _ = dron_kur(c, donme=4300.0, n=n)
        K = Vector((0, 0, 0.42)); T_GEC = 1.24; u = lambda t: float(np.interp(t, UZ[0], UZ[1])) if t > 0.80 else 44.0 * (1.75 / 44.0) ** ((max(t, 0) / 0.80) ** 1.55)      # dronun kameraya uzaklığı: hızla gelir, önde zaman yavaşlar, üstten geçer
        yol = lambda t: g * u(t) + yan * (0.30 * math.sin(t * 3.2 + 0.4) * min(1.0, abs(u(t)) / 12)) + Vector((0, 0, 0.80 + 0.036 * max(u(t), 0) + 0.45 * yum((1.0 - u(t)) / 1.0)))
        anahtar(kd, lambda t: {'location': yol(t), 'rotation_euler': (R(7 * math.sin(t * 4.1)), R(24), psi)}, n)
        ld = bpy.data.lights.new('dolgu', 'AREA'); ld.energy = opt('dolgu', 9.0); ld.size = 1.2; ld.color = (0.72, 0.84, 1.0); lo = bpy.data.objects.new('dolgu', ld); c.objects.link(lo); lo.location = K - g * 0.5 + yan * 0.9 + Vector((0, 0, 0.1)); lo.rotation_euler = (g * 1.2 + Vector((0, 0, 0.9)) - lo.location).to_track_quat('-Z', 'Y').to_euler()
        cam = urunfilmi.kamera(K, g, 80, fstop=4.0, odak=10); cam.data.clip_end = 20000; onceki = [None]
        def k(t):
            q = yum((t - 0.40) / 0.45); d = yol(min(t, T_GEC - 0.06)) - K; sars = 0.055 * math.exp(-abs(t - T_GEC) * 13); yer = K + Vector((sal(t, 1, 9), sal(t, 2, 9), sal(t, 3, 9))) * sars; ek = Vector((0, 0, -0.012 * d.length * (1 - q)))
            e = (d + ek).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(R(-5 * q + 140 * sars * sal(t, 5, 9)), 3, 'Z'); e = e.to_euler()
            if onceki[0] is not None: e.make_compatible(onceki[0])
            onceki[0] = e.copy(); return {'location': yer, 'rotation_euler': e}
        anahtar(cam, k, n); anahtar_deger(cam.data, 'lens', lambda t: 95 - 59 * yum((t - 0.40) / 0.45), n); anahtar_deger(cam.data.dof, 'focus_distance', lambda t: max(1.0, (yol(t) - K).length), n)
        zengin.toz_zerresi(c, K + g * 2.2 + Vector((0, 0, 0.5)), g, (3.6, 3.0, 1.8), 360, -g * 0.5 + yan * 0.2, n, cap=(0.0004, 0.0014)); return cek(cikti, 'giris-gunes', n, pozlama=opt('pozlama', -0.72), perde=0.35)
    kok, yat, dik = arac_ustu(c); P = dik.matrix_world.translation.copy(); uc, yon = uclar(dik); y = Vector((yon.x, yon.y, 0)).normalized(); s = Vector((-y.y, y.x, 0)); ld = bpy.data.lights.new('dolgu', 'AREA'); ld.color = (0.72, 0.84, 1.0); lo = bpy.data.objects.new('dolgu', ld); c.objects.link(lo); lo.visible_glossy = False      # dolgu ışığı mercekte beyaz pencere gibi yansımasın
    def isik_kur(yer, hedef, guc, boyut): ld.energy = guc; ld.size = boyut; lo.location = yer; lo.rotation_euler = (hedef - lo.location).to_track_quat('-Z', 'Y').to_euler()
    if plan == 'mercek':                                       # kule tanınacak genişlikte başlar, kamera büyük merceğe girer; gelen dron merceğin yansımasında büyür. Güneş kulenin ön yüzüne vurur
        gok_aksam(c, yuk=opt('yuk', 8.0), yon=Matrix.Rotation(R(opt('don', 150.0)), 3, 'Z') @ GUNES_YON, guc=5.0); zengin.arazi(c, GOK, merkez=(-3, 2.5), boy=(34, 30), adim=0.09, yogun=0.45, bos=lambda x, y: abs(x) < 3.2 and abs(y) < 1.3)
        o = bpy.data.objects['mercek']; m = o.data.materials[0].copy(); o.data.materials[0] = m; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = 1.0; b.inputs['Base Color'].default_value = (*[opt('ayna', 0.60) * q for q in (0.86, 0.96, 1.12)], 1)      # kaplamalı ön cam: yansıma okunsun diye normalden parlak
        V = np.array([v.co for v in o.data.vertices]); q_ = np.linalg.lstsq(np.c_[2 * V, np.ones(len(V))], (V ** 2).sum(1), rcond=None)[0]; Cy = Vector(q_[:3]); r_ = math.sqrt(q_[3] + float((q_[:3] ** 2).sum())); L = o.matrix_world @ (sum((Vector(k_) for k_ in o.bound_box), Vector()) / 8)
        kd, _ = dron_kur(c, donme=3700.0, n=n); sure = n / FPS; T0 = 1.0; uz = lambda t: 6.0 * (0.50 / 6.0) ** (max(0.0, (t - 0.25 * T0) / (sure - 0.25 * T0)) ** 1.15); psi = math.atan2(-y.y, -y.x)
        yol = lambda t: L + yon * uz(t) + Vector((0, 0, (0.13 + 0.02 * math.sin(t * 4.2)) * uz(t))) + s * ((0.02 + 0.05 * math.sin(t * 2.6 + 2.6)) * uz(t))
        anahtar(kd, lambda t: {'location': yol(t), 'rotation_euler': (R(6 * math.sin(t * 3.4)), R(14 + 5 * math.sin(t * 2.1)), psi)}, n)
        z0 = yat.rotation_euler.z; anahtar(yat, lambda t: {'rotation_euler': (0, 0, z0 + R(-opt('donus', 16.0) * (1 - yum(t / 0.62)) + 0.12 * math.sin(t * 2.3)))}, n)      # hedefe döner, sonra ince ince izler; hiç tam durmaz (durduğu karede Cycles'ın sakladığı normaller bozuluyor)
        isik_kur(P + y * 1.6 - s * 1.6 + Vector((0, 0, 0.9)), P, opt('dolgu', 10.0), 1.2); cam = urunfilmi.kamera(P + y * 2, P, 40, fstop=4.0, odak=1.6); cam.data.clip_start = 0.01; cam.data.clip_end = 20000
        A = P + y * opt('kx', 1.75) + s * opt('ky', 0.80) + Vector((0, 0, opt('kz', 0.16))); O = L + yon * 0.75 + s * 0.30 + Vector((0, 0, 0.10)); B = L + yon * 0.235 + s * 0.060 + Vector((0, 0, -0.008)); BB = L + yon * 0.200 + s * 0.050 + Vector((0, 0, -0.008)); GEC = lambda t: yum((t - opt('gec', 0.42)) / 0.72)
        def k(t):
            q = GEC(t); yer = A.lerp(O, q).lerp(O.lerp(B.lerp(BB, yum((t - 0.95) / 0.80)), q), q) + s * 0.03 * (1 - q) * t; yer = yer + Vector((sal(t, 1), sal(t, 2), sal(t, 3))) * (0.006 * (1 - q) + 0.0008); hedef = (P + y * 0.16 + s * 0.02 + Vector((0, 0, 0.12))).lerp(L + s * 0.002, yum(q * 1.5)); return {'location': yer, 'rotation_euler': (hedef - yer).to_track_quat('-Z', 'Y').to_euler()}
        anahtar(cam, k, n); anahtar_deger(cam.data, 'lens', lambda t: 38 + 24 * GEC(t), n); anahtar_deger(cam.data.dof, 'aperture_fstop', lambda t: 4.0 + 6.0 * GEC(t), n); anahtar_deger(cam.data.dof, 'focus_distance', lambda t: (k(t)['location'] - L).length + 0.022 * GEC(t), n)
        J = []
        for i in range(n):                                     # yansıyan dronun ekrandaki yeri ve genişliği (sayfadaki hedef çerçevesi için)
            sc.frame_set(i); bpy.context.view_layer.update(); C_ = o.matrix_world @ Cy; K_ = cam.matrix_world.translation; D_ = kd.matrix_world.translation; e = [urunfilmi.piksel(yansima(K_, D_ + s * w, C_, r_)) for w in (-0.19, 0, 0.19)]; J.append({'dron': e[1], 'en': round(abs(e[2][0] - e[0][0]), 5)})
        os.makedirs(cikti, exist_ok=True); json.dump({'kareler': J}, open(os.path.join(cikti, 'giris-mercek.json'), 'w')); return cek(cikti, 'giris-mercek', n, pozlama=opt('pozlama', -0.05), perde=0.3)
    gok_aksam(c, yuk=5.0, guc=5.0); zengin.arazi(c, GOK, merkez=(-8, 7), boy=(30, 24), adim=0.08, yogun=0.5, bos=lambda x, y: abs(x) < 3.2 and abs(y) < 1.3)
    # kule kameranın önünden geçerek hedefe döner; güneş arkada
    z0 = yat.rotation_euler.z + R(opt('bitis', -24.0)); EL = opt('yukselis', 7.0)
    def don(t): v = max(t, 0) / 0.50; return -58 * (1 - yum(v)) + (2.2 * math.exp(-(t - 0.50) * 9) * math.sin((t - 0.50) * 26) if t > 0.50 else 0)
    anahtar(yat, lambda t: {'rotation_euler': (0, 0, z0 + R(don(t)))}, n); anahtar(dik, lambda t: {'rotation_euler': (0, -R(16 + (EL - 16) * yum((t - 0.08) / 0.50)), 0)}, n)
    isik_kur(P + y * 2.6 + s * 2.2 + Vector((0, 0, 1.0)), P, opt('dolgu', 60.0), 1.4); cam = urunfilmi.kamera(P + y * 2, P, opt('lens', 32.0), fstop=2.8, odak=1.6); cam.data.clip_end = 20000
    def k(t):
        q = yum(t / (n / FPS)); yer = P + y * (opt('kx', 2.0) - 0.16 * q) + s * opt('ky', 0.10) + Vector((0, 0, opt('kz', -0.30))) + Vector((sal(t, 1), sal(t, 2), sal(t, 3))) * 0.008; hedef = P + Vector((0, 0, opt('hz', 0.17))); return {'location': yer, 'rotation_euler': (hedef - yer).to_track_quat('-Z', 'Y').to_euler()}
    anahtar(cam, k, n); anahtar_deger(cam.data.dof, 'focus_distance', lambda t: (P + y * 0.35 - k(t)['location']).length, n); zengin.toz_zerresi(c, P + y * 0.9, y, (2.6, 2.4, 1.6), 360, s * 0.25 + Vector((0, 0, 0.04)), n, cap=(0.0003, 0.0010))
    cek(cikti, 'giris-kule', n, pozlama=opt('pozlama', 0.25)); J = []
    for i in range(n): sc.frame_set(i); bpy.context.view_layer.update(); u, yy = uclar(dik); J.append({'uc': [urunfilmi.piksel(q) for q in u], 'ileri': urunfilmi.piksel(u[0] + yy * 0.3)})
    json.dump({'kareler': J}, open(os.path.join(cikti, 'giris-kule.json'), 'w'))

def tesis(cikti):
    """Rafineri platformu. --plan arka (önce, bir kez) | genel | kule | vurus"""
    plan = opt('plan', 'vurus'); n = {'genel': 52, 'kule': 40, 'vurus': 152, 'arka': 1}[plan]; urunfilmi.kare = lambda yol: None; urunfilmi.malzemeler = zengin.kule_malzemeleri; urunfilmi.ortam(cikti, 'tesis'); sc = bpy.context.scene; c = bpy.data.collections['urun']; cam = sc.camera; yat, dik, kok = (bpy.data.objects[a] for a in ('yatay', 'dikey', 'kule')); az = R(138); gok_aksam(c, yuk=opt('yuk', 3.2), yon=Vector((-math.cos(az), -math.sin(az), 0)), guc=opt('guc', 2.2), gok=opt('gok', 0.30), renk=(1.0, 0.46, 0.21), aci=1.0, ad='tesis'); bpy.context.view_layer.update(); zengin.rafineri(bpy.data.collections['BG'], bpy.data.collections['FG'], GOK); kok.rotation_euler.z = R(opt('yon', 143.0))      # kule ufka doğru nişan alır: dron uzaktan gelirken kadrajdadır
    arka = os.path.join(DEPO, 'render', 'out', 'sinema', 'tesis-arka')
    if plan == 'arka':                                                       # uzak yapıların yüksek kaliteli tek karesi (bir kez): ön plan ve kule gizli, odak bulanıklığı yok, kadraj biraz geniş
        for o in list(bpy.data.collections['FG'].objects) + [o for o in c.objects if o.type == 'MESH']: o.hide_render = True
        cam.data.dof.use_dof = False; cam.data.lens *= 0.86; e, b = opt('en', 3200), opt('en', 3200) * 9 // 16; ayar(e, b, opt('ornek', 40)); sc.cycles.max_bounces = 4; sc.cycles.denoising_prefilter = 'ACCURATE'; sc.render.use_motion_blur = False; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '16'; bpy.context.view_layer.update(); M3 = cam.matrix_world.to_3x3()
        json.dump({'yer': list(cam.matrix_world.translation), 'sag': list(M3 @ Vector((1, 0, 0))), 'yukari': list(M3 @ Vector((0, 1, 0))), 'ileri': list(M3 @ Vector((0, 0, -1))), 'odak': cam.data.lens / cam.data.sensor_width, 'oran': e / b}, open(arka + '.json', 'w')); sc.render.filepath = arka + '.exr'; t0 = time.time(); bpy.ops.render.render(write_still=True); print('arka plan', round(time.time() - t0), 'sn', flush=True); return
    if opt('yansit', 1): zengin.yansit(bpy.data.collections['BG'], arka)
    T_ATES = 46 / FPS; UC = 0.22; T = T_ATES + UC; tepme = lambda t: 0 if t < T_ATES or plan != 'vurus' else 1.4 * math.exp(-(t - T_ATES) * 9) * math.cos((t - T_ATES) * 24); kad = lambda t: {'genel': 42.0, 'kule': 78 * (1 - yum((t - 0.15) / 1.35)), 'vurus': 0.0}[plan]; yuk = lambda t: {'genel': 4.0, 'kule': 4 + 3 * yum((t - 0.15) / 1.3), 'vurus': 7 + 4 * yum(t / T_ATES)}[plan]
    anahtar(yat, lambda t: {'rotation_euler': (0, 0, R(kad(t)))}, n); anahtar(dik, lambda t: {'rotation_euler': (0, -R(yuk(t) + tepme(t)), 0)}, n)
    sc.frame_set(int(T_ATES * FPS)); bpy.context.view_layer.update(); uc, yon = uclar(dik); orta = (uc[0] + uc[1]) / 2; Rv = opt('rv', 3.5); H = orta + yon * Rv; L0 = cam.location.copy(); E0 = cam.rotation_euler.copy(); sag = cam.matrix_world.to_3x3() @ Vector((1, 0, 0)); ileri = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    kay = {'genel': (0.62, 0.15), 'kule': (0.30, 0.45), 'vurus': (0.42, 0.10)}[plan]
    def k(t):
        q = yum(t / (n / FPS)) if plan != 'vurus' else t / (n / FPS); sa = Vector([noise.noise(Vector((t * 0.9, o, 0))) * 0.008 for o in (1, 2, 3)]); vv = t - T_ATES; e = E0.copy()
        if plan == 'vurus' and vv > 0: e.x += 0.004 * math.exp(-vv * 7) * math.sin(vv * 60)
        return {'location': L0 + sag * kay[0] * (q - 0.5) * (1 if plan != 'genel' else -1) + ileri * (kay[1] * q + (0.7 if plan == 'kule' else 0)) + sa, 'rotation_euler': e}
    anahtar(cam, k, n)
    if plan == 'kule': cam.data.lens = 40
    P = dik.matrix_world.translation.copy(); anahtar_deger(cam.data.dof, 'focus_distance', lambda t: (P - k(t)['location']).dot(ileri), n); cam.data.dof.aperture_fstop = 4.0 if plan != 'kule' else 2.4
    if plan == 'vurus':
        dk, _ = dron_kur(c, donme=2300.0, n=n); olc = opt('dron', 2.2); yatay = Vector((yon.x, yon.y, 0)).normalized(); hz = opt('hiz', 11.0)
        def yer(t):
            if t < T: r = Rv + hz * (T - t); X = orta + yon * r; X.z = H.z + 0.05 * math.sin(t * 4) + (r - Rv) * yon.z * 0.55; return X
            v = t - T; return H - yatay * 1.7 * v - Vector((0, 0, 4.905 * v * v)) - Vector((0, 0, 1)).cross(yatay) * 0.35 * v
        psi = math.atan2(-yatay.y, -yatay.x)
        anahtar(dk, lambda t: {'location': yer(t), 'rotation_euler': (R(4 * math.sin(t * 3)), R(14), psi) if t < T else (R(330 * (t - T)), R(14 + 190 * (t - T)), psi + R(240 * (t - T))), 'scale': (olc,) * 3}, n)
        parcalar(c, H, yon * 2.2, n, T, adet=130, yay=3.0, boy=0.02 * olc, kivilcim=50); sacma(c, H, yon, n, T, 40.0, adet=90, yaricap=0.004, dagilim=0.35, uzun=0.7)
        for i, u in enumerate(uc):
            ld = bpy.data.lights.new(f'alev{i}', 'POINT'); ld.color = (1.0, 0.6, 0.26); ld.shadow_soft_size = 0.05; lo = bpy.data.objects.new(f'alev{i}', ld); c.objects.link(lo); lo.location = u + yon * 0.16; anahtar_deger(ld, 'energy', lambda t: 0.0 if t < T_ATES - 0.001 else 42.0 * math.exp(-(t - T_ATES) * 34), n)
        ld = bpy.data.lights.new('vurus', 'POINT'); ld.color = (1.0, 0.66, 0.32); lo = bpy.data.objects.new('vurus', ld); c.objects.link(lo); lo.location = H - yon * 0.2; anahtar_deger(ld, 'energy', lambda t: 0.0 if t < T - 0.02 else 60.0 * math.exp(-(t - T) * 14), n)
        namlu_dumani(c, uc, yon, int(round(T_ATES * FPS))); duman.koy(c, 'dusus', H, yatay, duman.malzeme('is', (0.42, 0.39, 0.37), opt('is', 9.0), 0.35, 0.5), int(round(T * FPS)))
    if opt('buhar', 1):                                                       # bacalardan ve kolon tepelerinden çıkan buhar
        bm = duman.malzeme('buhar', (0.97, 0.95, 0.93), opt('buhar_yogun', 0.75), 0.55)
        for (x, y, z), olc_, aci, kay in (((-80, 89, 53), 1.0, 8, 0), ((14, 134, 47), 1.25, -6, 38), ((-118, 120, 49), 0.85, 14, 72), ((70, 230, 62), 1.7, 2, 20)): duman.koy(c, 'buhar', (x, y, z), Matrix.Rotation(R(aci), 3, 'Z') @ Vector((0.94, 0.34, 0)), bm, -1, olc_, adet=n + 4, kaydir=kay)
    duman.koy(c, 'mesale', (-170, 271, 78), Matrix.Rotation(R(10), 3, 'Z') @ Vector((0.94, 0.34, 0)), duman.alev_malzemesi(), -1, 1.25)
    ad_ = bpy.data.lights.new('dolgu', 'AREA'); ad_.energy = opt('dolgu', 170.0); ad_.size = 3.0; ad_.color = (0.80, 0.88, 1.0); ao = bpy.data.objects.new('dolgu', ad_); c.objects.link(ao); ao.location = P - ileri * 3.6 + sag * 2.4 + Vector((0, 0, 1.7)); ao.rotation_euler = (P - ao.location).to_track_quat('-Z', 'Y').to_euler()
    zengin.toz_zerresi(c, P - ileri * 0.8, ileri, (3.4, 3.0, 1.8), 330, sag * 0.16 + Vector((0, 0, 0.03)), n, cap=(0.0003, 0.0011))
    if opt('goster', 0): sc.cycles.samples = 16
    cek(cikti, 'tesis-' + plan, n, pozlama=opt('pozlama', -0.05)); J = []
    for i in range(n):
        sc.frame_set(i); bpy.context.view_layer.update(); u, yy = uclar(dik); J.append({'uc': [urunfilmi.piksel(q) for q in u], 'ileri': urunfilmi.piksel(u[0] + yy * 0.3), 'dron': urunfilmi.piksel(bpy.data.objects['dron'].matrix_world.translation) if plan == 'vurus' else None, 'hedef': urunfilmi.piksel(H), 'baca': [urunfilmi.piksel(q) for q in ((-51, 92, 61), (2, 110, 55), (-80, 89, 53), (14, 134, 47), (-118, 120, 49))]})
    json.dump({'ates': T_ATES, 'vurus': T, 'kareler': J}, open(os.path.join(cikti, 'tesis-' + plan + '.json'), 'w'))

if __name__ == '__main__':
    cikti = opt('cikti', os.path.join(DEPO, 'render', 'out', 'sinema')); os.makedirs(cikti, exist_ok=True); globals()[ARGS[0]](cikti)
