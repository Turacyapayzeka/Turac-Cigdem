"""Saha fotoğraflarında kule parçalarına kazınmış firma yazısını siler.

Yazının durduğu düz yüzeyin rengi, yazı çokgeninin çevresindeki halkadan ikinci
dereceden bir yüzey olarak hesaplanır; yazının yerine bu yüzey ve fotoğrafın
kendi greni konur. Üstüne gölge düşen yüzeyde gölgenin sınırı --golge ile verilir;
ışıklı ve gölgeli kısım ayrı doldurulur, gölge yerinde kalır.

  python render/rotus/yazi_sil.py GIRDI CIKTI x,y x,y x,y … [--koru x,y,r] [--golge "x,y x,y …" "…"] [--halka 5]
"""
import argparse
import cv2
import numpy as np

a = argparse.ArgumentParser()
a.add_argument('girdi'), a.add_argument('cikti'), a.add_argument('nokta', nargs='+')
a.add_argument('--koru', nargs='*', default=[]), a.add_argument('--golge', nargs='*', default=[])
a.add_argument('--halka', type=int, default=4), a.add_argument('--kalite', type=int, default=94)
a = a.parse_args()
I = cv2.imread(a.girdi, cv2.IMREAD_UNCHANGED)
B = I[..., :3].astype(np.float32)
P = np.array([[float(v) for v in n.split(',')] for n in a.nokta], np.float32)
M = np.zeros(I.shape[:2], np.uint8)
cv2.fillPoly(M, [np.round(P * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
for k in a.koru:
    x, y, r = (float(v) for v in k.split(','))
    cv2.circle(M, (round(x), round(y)), round(r), 0, -1)
rng = np.random.default_rng(3)
if a.golge:
    # Gölge sınırı çokgenlerle verilir; ışıklı ve gölgeli yüzey ayrı ayrı hesaplanır
    G = np.zeros(M.shape, np.uint8)
    for c in a.golge:
        c = np.array([[float(v) for v in n.split(',')] for n in c.split()], np.float32)
        cv2.fillPoly(G, [np.round(c * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
    n = 2 * a.halka + 1
    genis = cv2.dilate(M, np.ones((n, n), np.uint8)) > 0
    g = cv2.cvtColor(I[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    yy, xx = np.nonzero(M)
    yuz = []
    for sinif, lo, hi in ((cv2.dilate(G, np.ones((5, 5), np.uint8)) == 0, .93, 1.12), (cv2.erode(G, np.ones((5, 5), np.uint8)) == 255, .85, 1.12)):
        k = sinif & genis
        ort = np.percentile(g[k], 70) if hi and lo > .9 else np.median(g[k])
        y, x = np.nonzero(k & (g > ort * lo) & (g < ort * hi))
        K = np.linalg.lstsq(np.stack([np.ones(len(x)), x / 100, y / 100], -1), B[y, x], rcond=None)[0]
        yuz.append(np.stack([np.ones(len(xx)), xx / 100, yy / 100], -1) @ K)
    p = cv2.GaussianBlur(G.astype(np.float32) / 255, (0, 0), .7)[yy, xx][:, None]
    Y = B.copy()
    Y[yy, xx] = yuz[0] * (1 - p) + yuz[1] * p
    w = cv2.GaussianBlur(M.astype(np.float32) / 255, (0, 0), 1.0) * (M > 0)
    s = 1.3
else:
    n = 2 * a.halka + 1
    hal = (cv2.dilate(M, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))) > 0) & (M == 0)
    y, x = np.nonzero(hal)
    ox, oy = x.mean(), y.mean()
    T = lambda x, y: np.stack([np.ones_like(x), x, y, x * y, x * x, y * y], -1)
    A = T((x - ox) / 60, (y - oy) / 60)
    V = B[y, x]
    w = np.ones(len(x))
    for _ in range(12):   # aykırı noktaların (vida, kenar) etkisi azaltılır
        K = np.linalg.lstsq(A * w[:, None], V * w[:, None], rcond=None)[0]
        e = np.abs(V - A @ K).mean(1)
        w = 1 / (1 + (e / (1.5 * np.median(e) + .5)) ** 2)
    s = float(np.clip(1.2 * np.median(e), .6, 3))
    yy, xx = np.nonzero(M)
    Y = B.copy()
    Y[yy, xx] = T((xx - ox) / 60, (yy - oy) / 60) @ K
    w = cv2.GaussianBlur(M.astype(np.float32) / 255, (0, 0), 1.0) * (M > 0)
gren = cv2.GaussianBlur(rng.normal(0, 1, M.shape).astype(np.float32), (0, 0), .8)
gren *= s / gren.std()
S = B + ((Y + gren[..., None]) - B) * w[..., None]
I[..., :3] = np.clip(np.round(S), 0, 255).astype(np.uint8)
cv2.imwrite(a.cikti, I, [cv2.IMWRITE_JPEG_QUALITY, a.kalite] if a.cikti.lower().endswith('jpg') else [])
print(a.cikti, 'gren', round(s, 2))
