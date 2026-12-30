"""Eski kule görüntülerinden gövdedeki firma yazısını kaldırır (30 Aralık 2026).

Kule modeli yazısız yapıldıktan sonra (kule_parcala.yazi_sil) bütün kareleri baştan render etmek yerine, her karede yalnız
yazının bulunduğu küçük bölge aynı kamera ve ışıkla yeniden render edilir ve yumuşak kenarla görüntüye yerleştirilir.

    $PY render/3d/yazi_temizle.py <dizi> --cikti KLASOR [--bas i --son j]      dizi: kule3b | acilis | final | sensor
KLASOR: yamalar (NNN.png ve NNN.json) yazılır;  $PY render/3d/yazi_temizle.py yapistir --cikti KLASOR --hedef DOSYA_KALIBI --kalite 92
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = sys.argv[1:]; o_ = lambda ad, v: type(v)(A[A.index('--' + ad) + 1]) if '--' + ad in A else v
CIKTI = o_('cikti', ''); os.makedirs(CIKTI, exist_ok=True); PAY = 26
KOSE = [(0.0958, 0.0752, 0.3018), (0.124, 0.045, 0.273), (0.1226, -0.0442, 0.2738), (0.0926, -0.0709, 0.3041), (0.0933, 0.0731, 0.3044)]      # yazının bulunduğu pah

def yapistir():
    import cv2, numpy as np, glob
    for j in sorted(glob.glob(os.path.join(CIKTI, '[0-9]*.json'))):
        b = json.load(open(j)); hedef = o_('hedef', '') % b['kare'] if '%' in o_('hedef', '') else o_('hedef', ''); im = cv2.imread(hedef); H, W = im.shape[:2]; y = cv2.imread(j[:-5] + '.png'); olc = W / b['en']; X = im.astype(np.float32)
        x0, y0 = b['x0'], b['y0']; h, w = y.shape[:2]; m = np.zeros((h, w), np.float32); m[12:-12, 12:-12] = 1; m = cv2.GaussianBlur(m, (0, 0), 4.5); m = np.clip((m - 0.1) / 0.8, 0, 1); T = np.zeros((b['boy'], b['en'], 4), np.float32); T[y0:y0 + h, x0:x0 + w, :3] = y; T[y0:y0 + h, x0:x0 + w, 3] = m
        if olc != 1: T = cv2.resize(T, (W, H), interpolation=cv2.INTER_AREA)
        a = T[..., 3:]; kenar = (a[..., 0] > 0.02) & (a[..., 0] < 0.5); fark = float(np.abs(X - T[..., :3])[kenar].mean()) if kenar.any() else 0; cv2.imwrite(hedef, np.clip(X * (1 - a) + T[..., :3] * a, 0, 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, o_('kalite', 92)]); print(os.path.basename(hedef), 'kenar farkı', round(fark, 2))

def main(dizi):
    if '--kalite' not in sys.argv: sys.argv += ['--kalite', 'final']
    import bpy, urunfilmi; from mathutils import Vector; from bpy_extras.object_utils import world_to_camera_view as wc
    urunfilmi.FINAL = True; bas, son = o_('bas', 0), o_('son', 999)
    def yama(i):
        sc = bpy.context.scene; bpy.context.view_layer.update(); yat = bpy.data.objects['yatay']; g = next(o for o in bpy.data.objects if o.name.startswith('govde')); p = [wc(sc, sc.camera, g.matrix_world @ Vector(k)) for k in KOSE]; W, H = sc.render.resolution_x, sc.render.resolution_y
        x0, x1, y0, y1 = min(q.x for q in p) * W - PAY, max(q.x for q in p) * W + PAY, min(q.y for q in p) * H - PAY, max(q.y for q in p) * H + PAY; x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))
        if x1 - x0 < 30 or y1 - y0 < 30: return
        sc.render.use_border = True; sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0 / W, x1 / W, y0 / H, y1 / H; sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = os.path.join(CIKTI, f'{i:03d}.png'); bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath); json.dump({'kare': i, 'x0': x0, 'y0': H - y0 - im.size[1], 'en': W, 'boy': H}, open(os.path.join(CIKTI, f'{i:03d}.json'), 'w')); bpy.data.images.remove(im); print(dizi, i, flush=True)
    if dizi == 'kule3b':
        import kule3b
        sc, cam = kule3b.sahne('cekim')
        for i in range(max(bas, 60), min(son, kule3b.N - 1) + 1): kule3b.kamera_at(sc, cam, i); yama(i)
    elif dizi == 'acilis':
        urunfilmi.kare = lambda yol: yama(int(os.path.basename(yol)[1:4])) if bas <= int(os.path.basename(yol)[1:4]) <= son else None; urunfilmi.acilis('/yok')
    else: urunfilmi.kare = lambda yol: yama(0); getattr(urunfilmi, dizi)(CIKTI)

if __name__ == '__main__': yapistir() if A[0] == 'yapistir' else main(A[0])
