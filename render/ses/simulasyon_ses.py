"""Dron Kalkanı 3B simülasyon filmi (74 sn) için sentezlenmiş ses bandı.

    python3 render/ses/simulasyon_ses.py render/out/simulasyon-ses.wav
    ffmpeg -i render/out/simulasyon-ses.wav -af loudnorm=I=-17:TP=-1.5:LRA=11 -b:a 192k simulasyon/assets/ses.mp3

Zamanlar simulasyon/index.html içindeki kurguyla aynıdır. Tamamı sentezdir; kayıt ya da telifli malzeme yoktur.
"""
import sys, math, wave
import numpy as np

SR = 48000; DUR = 74.0; N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N); WL = np.zeros(N); WR = np.zeros(N)
rng = np.random.default_rng(23); t_all = np.arange(N) / SR

GIRIS = tuple(k / 24 for k in (44, 86, 110, 160))           # açılıştaki dört çekimin sonu: saldırı, kule görür, kule vurur, donmuş vuruş (simulasyon/index.html içindeki GIRIS)
BASLIK = 7.0                                                # logolu başlık
B = dict(katman=9.5, arac=18.0, kule=34.5, gemi=44.0, tesis=57.0, kapanis=66.5)        # bölümlerin başlangıcı (simulasyon/index.html içindeki KURGU)
KESME = list(B.values())                                    # bölüm geçişleri
AGIR = (B['arac'] + 9.5583, B['arac'] + 11.1417, 0.12)       # araç bölümünde ağır çekimin başı, sonu ve hızı
def arac_ani(tau):
    """Araç bölümünde simülasyon saatindeki bir anın (tau) filmdeki zamanı; ağır çekim arada zamanı uzatır."""
    u = 2.4 + tau; u0, u1, hiz = AGIR[0] - B['arac'], AGIR[1] - B['arac'], AGIR[2]; son = u0 + (u1 - u0) * hiz
    return B['arac'] + (u if u < u0 else u0 + (u - u0) / hiz if u < son else u1 + (u - son))
ARA = [B['arac'] + x for x in (4.6, 5.8, 7.6, 9.1, 9.5583, 11.1417)] + [B['gemi'] + x for x in (2.8, 5.4, 6.9, 8.3, 8.8)] + [B['tesis'] + x for x in (2.0, 3.0, 4.5)]      # bölüm içi çekim değişimleri
KUBBE = [10.1 + i * 0.5 for i in range(5)]                  # katman kubbelerinin belirişi (dıştan içe)
DURDUR = [13.8 + i * 0.5 for i in range(5)]                 # her tehdidin kendi katmanında durdurulması
KULE_KESME = B['kule'] + 3.3                                # kulenin 3B açılış çekiminden stüdyo karesine geçiş
PARCA = [B['kule'] + 3.75 + i * 1.05 for i in range(4)]     # kule tanıtımında parça yazıları
# platformlar: (ortam, tespit, kule dönüşünün başı, kilit, yaklaşan dron sesinin başı, atış (iki namlu aynı anda, tek kez), vuruş, düşüş, saha temiz)
tt0 = B['tesis'] + 1.4                                      # rafineride simülasyon saatinin başı
tg = B['gemi'] + 2.8                                        # deniz bölümünde simülasyon saati 360° halka görünümüyle başlar
PLATFORM = [('arazi', arac_ani(0.9), arac_ani(1.5), arac_ani(2.7), B['arac'] + 2.2, arac_ani(6.99), arac_ani(7.21), arac_ani(8.03), arac_ani(8.61)),
            ('deniz', tg + 0.96, tg + 1.3, tg + 2.1, tg, tg + 5.8, tg + 6.22, tg + 7.1, tg + 7.62),
            ('tesis', tt0 + 1.01, tt0 + 1.6, tt0 + 2.5, B['tesis'] + 2.0, tt0 + 4.6, tt0 + 4.84, tt0 + 5.75, tt0 + 6.24)]

def pan_gains(p): a = (p + 1) * math.pi / 4; return math.cos(a), math.sin(a)
def add(sig, start, gain=1.0, pan=0.0, wet=0.0):
    i = int(round(start * SR))
    if i >= N or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N - i); gl, gr = pan_gains(pan); s = sig[:n] * gain
    L[i:i + n] += s * gl; R[i:i + n] += s * gr
    if wet: WL[i:i + n] += s * gl * wet; WR[i:i + n] += s * gr * wet
def tt(dur): return np.arange(int(dur * SR)) / SR
def filt(x, lo=None, hi=None, order=2):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); H = np.ones_like(f)
    if lo: H *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    if hi: H *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * H, len(x))
def noise(dur): return rng.standard_normal(int(dur * SR))
def ramp(n, a, r):
    e = np.ones(n); na = min(n, int(a * SR)); nr = min(n, int(r * SR))
    if na: e[:na] = 0.5 - 0.5 * np.cos(np.linspace(0, math.pi, na))
    if nr: e[-nr:] *= 0.5 + 0.5 * np.cos(np.linspace(0, math.pi, nr))
    return e
def saw(f, t, ph=0.0): return 2 * ((f * t + ph) % 1.0) - 1

# ---- atmosfer: alçak, gergin pad; kapanışta majöre çözülür
BOLUM = [(0.0, 3.9, 32.7, 'm'), (8.2, 9.5, 36.71, 'M'), (9.5, B['arac'], 36.71, 'm'), (B['arac'], B['kule'], 32.7, 'm'), (B['kule'], B['gemi'], 43.65, 'M'), (B['gemi'], B['tesis'], 41.2, 'm'), (B['tesis'], B['kapanis'], 32.7, 'm'), (B['kapanis'], DUR, 36.71, 'M')]
pad = np.zeros(N); alt = np.zeros(N)
for a, b, f, kip in BOLUM:
    i0 = max(0, int((a - 1.2) * SR)); i1 = min(N, int((b + 1.2) * SR)); t = t_all[i0:i1]; env = ramp(i1 - i0, 2.2, 2.2)
    tonlar = [f, f * 2, f * 3, f * 4 * (2 ** ((4 if kip == 'M' else 3) / 12)) / 2, f * 6]; s = np.zeros(i1 - i0)
    for k, ton in enumerate(tonlar):
        for det in (-0.003, 0.003): s += saw(ton * (1 + det), t, ph=rng.random()) * (0.9 if k == 0 else 0.5) / (1 + 0.4 * k)
    pad[i0:i1] += s * env
    j0 = max(0, int((a - 0.6) * SR)); j1 = min(N, int((b + 0.6) * SR)); alt[j0:j1] += np.sin(2 * math.pi * f * t_all[j0:j1]) * ramp(j1 - j0, 1.2, 1.2)
pad = filt(pad, lo=30, hi=360, order=2) * (0.8 + 0.2 * np.sin(2 * math.pi * 0.07 * t_all))
kazanc = np.interp(t_all, [0, 0.6, GIRIS[2] - 0.05, GIRIS[2] + 0.05, 6.95, 7.5, 9.5, B['kapanis'], B['kapanis'] + 1.5, DUR - 1.5, DUR], [0.0, 0.8, 0.95, 0.0, 0.0, 0.8, 0.85, 0.85, 1.0, 0.8, 0.0])      # zaman donunca atmosfer de susar
L += (pad * 0.05 + alt * 0.05) * kazanc; R += (np.roll(pad, 337) * 0.05 + alt * 0.05) * kazanc
nabiz = np.zeros(N)                                           # katman ve simülasyon bölümlerinde yavaş nabız
for ts in np.arange(10.0, B['kapanis'] - 0.5, 1.5):
    t = tt(0.5); i = int(ts * SR); nabiz[i:i + len(t)] += np.sin(2 * math.pi * np.cumsum(52 + 30 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.12)
L += nabiz * 0.05; R += nabiz * 0.05

# ---- vuruşlar ve geçişler
def derin(level=1.0):
    t = tt(2.6); f = 34 + 22 * np.exp(-t / 0.09); govde = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t / 0.8)
    return (govde + filt(noise(2.6), hi=220) * np.exp(-t / 0.2) * 1.6) * level
def hisirti(dur=1.0):
    t = tt(dur); a = filt(noise(dur), lo=250, hi=1300) * np.sin(math.pi * t / dur) ** 2; b = filt(noise(dur), lo=1300, hi=5200) * np.sin(math.pi * np.clip(t / dur * 1.3 - 0.3, 0, 1)) ** 2
    return a * 0.8 + b * 0.6
def can(f, dur=4.0):
    t = tt(dur); s = np.sin(2 * math.pi * f * t) + 0.4 * np.sin(2 * math.pi * 2.76 * f * t) * np.exp(-t / 0.6)
    return s * np.exp(-t / 1.3) * ramp(len(t), 0.004, 0.3)
def blip(f, dur=0.22, tau=0.05): t = tt(dur); return np.sin(2 * math.pi * f * t) * np.exp(-t / tau) * ramp(len(t), 0.003, 0.05)
def servo(dur, f=300):
    t = tt(dur); s = saw(f * (1 + 0.05 * np.sin(2 * math.pi * 0.9 * t)), t) * 0.6 + noise(dur) * 0.2
    return filt(s, lo=240, hi=1500) * ramp(len(t), 0.25, 0.35)
def atis(ortam):
    t = tt(1.4); tik = noise(1.4) * np.exp(-t / 0.0015) * 1.6; govde = filt(noise(1.4), lo=180, hi=5200) * np.exp(-t / 0.045) * 1.4
    vurus = np.sin(2 * math.pi * np.cumsum(46 + 70 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.09) * 1.3
    kuyruk = filt(noise(1.4), lo=150, hi={'arazi': 2600, 'deniz': 3200, 'tesis': 4200}[ortam]) * np.exp(-t / {'arazi': 0.42, 'deniz': 0.5, 'tesis': 0.34}[ortam]) * 0.42
    return tik + govde + vurus + kuyruk
def carpma():
    t = tt(1.2); return filt(noise(1.2), lo=300, hi=3800) * np.exp(-t / 0.07) * 1.2 + np.sin(2 * math.pi * np.cumsum(90 + 120 * np.exp(-t / 0.02)) / SR) * np.exp(-t / 0.12)
def pervane(dur):
    t = tt(dur); f = 190 * (1 + 0.004 * np.sin(2 * math.pi * 4.7 * t)) * (1 + 0.1 * t / dur); ph = 2 * math.pi * np.cumsum(f) / SR
    s = sum(np.sin(h * ph + h) / h ** 1.2 for h in range(1, 6)) * (1 + 0.4 * np.sin(2 * math.pi * 88 * t)); return filt(s, hi=1800) * (t / dur) ** 1.6 * ramp(len(t), 0.4, 0.04)

# ---- açılış: araca dalan dron, kulenin dönüşü ve hedefi yakalaması, tek atış, donan zaman; ardından logolu başlık
def motor(sure, f, siddet, ust=2800):
    """Dört pervanenin sesi: f ve siddet zamana göre dizidir."""
    t = tt(sure); ph = 2 * math.pi * np.cumsum(f * (1 + 0.004 * np.sin(2 * math.pi * 4.7 * t))) / SR
    return filt(sum(np.sin(h * ph + h) / h ** 1.1 for h in range(1, 7)) * (1 + 0.4 * np.sin(2 * math.pi * 88 * t)), hi=ust) * siddet
add(derin(1.0), 0.0, gain=0.34, wet=0.4)                                                                                                             # başlığın vuruşu
t = tt(GIRIS[0]); q = t / t[-1]; add(motor(GIRIS[0], 185 + 70 * q ** 1.7, (0.45 + 0.75 * q ** 1.5) * ramp(len(t), 0.04, 0.02), 4600), 0.0, gain=0.25, pan=-0.15, wet=0.2)       # dalış: motor hemen duyulur, tizleşerek yükselir
add(filt(noise(GIRIS[0]), lo=300, hi=4200) * (0.10 + 0.9 * q ** 2.2) * ramp(len(t), 0.05, 0.02), 0.0, gain=0.20, wet=0.2)                               # hızlanan rüzgâr
for k in (0.10, 0.28, 0.46): add(blip(740.0, 0.12, 0.05), k, gain=0.05, wet=0.3)                                                                        # HEDEF çerçevesi
K0 = GIRIS[0]; add(derin(0.6), K0, gain=0.20, wet=0.4); t = tt(0.62); add(servo(0.62, 330) * (1.2 - 0.5 * t / 0.62), K0, gain=0.10, pan=-0.15, wet=0.3); add(carpma(), K0 + 0.60, gain=0.05, wet=0.3)      # sert kesme; kule döner, yerine oturur
t = tt(0.75); add(filt(noise(0.75), lo=180, hi=1500) * np.sin(math.pi * t / 0.75) ** 2, K0 + 0.40, gain=0.10, wet=0.3)                                 # kamera merceğe girer
sure = GIRIS[1] - K0 - 0.5; t = tt(sure); q = t / t[-1]; add(motor(sure, 175 + 30 * q ** 2, (0.05 + 0.95 * q ** 2) * ramp(len(t), 0.2, 0.01), 1100), K0 + 0.5, gain=0.26, pan=0.1, wet=0.35)      # yansımada büyüyen dronun boğuk sesi
for k, fr in ((20, 1318.5), (27, 1318.5), (31, 1760.0), (34, 1760.0)): add(blip(fr, 0.18, 0.05), K0 + k / 24, gain=0.045, wet=0.4)                      # DRON çerçevesi: hedef yakalandı, kilitlendi
sure = GIRIS[2] - GIRIS[1]; t = tt(sure); q = t / t[-1]; add(motor(sure, 200 + 45 * q, (0.35 + 0.65 * q ** 1.5) * ramp(len(t), 0.02, 0.01), 3000), GIRIS[1], gain=0.16, pan=0.25, wet=0.25); add(servo(0.35, 330), GIRIS[1], gain=0.06, pan=-0.15, wet=0.3)
ATIS = GIRIS[1] + 22 / 24; add(atis('arazi'), ATIS, gain=0.5, pan=0.2, wet=0.35); add(atis('arazi'), ATIS + 0.012, gain=0.42, pan=-0.2, wet=0.35)
D0 = GIRIS[2]; add(carpma(), D0, gain=0.26, wet=0.6); add(derin(), D0 + 0.02, gain=0.46, wet=0.5); rd = np.random.default_rng(11)
for k in range(12): add(blip(2400 + rd.random() * 2800, 0.14, 0.022), D0 + 0.01 + k * 0.03 + rd.random() * 0.02, gain=0.034, pan=-0.5 + rd.random(), wet=0.7)       # saçmaların gövdeye çarpması
t = tt(0.7); f = 620 * (60 / 620) ** (t / 0.7); add((np.sin(2 * math.pi * np.cumsum(f) / SR) * 0.7 + filt(noise(0.7), lo=200, hi=1800) * 0.5) * ramp(len(t), 0.02, 0.2), D0 + 0.03, gain=0.11, wet=0.6)     # zaman yavaşlar
t = tt(GIRIS[3] - D0 - 0.25); asili = sum(np.sin(2 * math.pi * fr * t + k) * (0.6 + 0.4 * np.sin(2 * math.pi * (0.5 + 0.17 * k) * t + k)) / (1 + 0.5 * k) for k, fr in enumerate((587.33, 880.0, 1174.66, 1760.0))); add(asili * ramp(len(t), 0.5, 0.25), D0 + 0.25, gain=0.016, wet=0.9)      # donmuş anın üstünde asılı kalan ince tını
t = tt(1.0); add(filt(noise(1.0), lo=300, hi=5200) * (t / 1.0) ** 3 * ramp(len(t), 0.01, 0.01), GIRIS[3] - 1.0, gain=0.10, wet=0.2); add(derin(0.8), GIRIS[3], gain=0.34, wet=0.45)                                    # siyaha kesilirken yükselen hışırtı ve vuruş
add(hisirti(0.8), BASLIK - 0.6, gain=0.06, wet=0.4); add(derin(0.7), BASLIK + 0.12, gain=0.3, wet=0.4)
for f, pn, g in [(146.83, -0.25, 0.05), (220.0, 0.25, 0.045), (293.66, 0.0, 0.05)]: add(can(f, 4.5), BASLIK + 0.15, gain=g, pan=pn, wet=0.6)
add(can(440.0, 3.0), BASLIK + 0.9, gain=0.028, pan=0.15, wet=0.6)
for k in KESME: add(hisirti(1.3), k - 0.45, gain=0.075, wet=0.4); add(derin(), k + 0.25, gain=0.36, wet=0.35)
for k in ARA: add(hisirti(0.5), k - 0.18, gain=0.035, wet=0.3)
for i, ts in enumerate(KUBBE): add(can([146.83, 174.61, 196.0, 220.0, 293.66][i], 3.0), ts, gain=0.045 if i < 4 else 0.07, pan=-0.4 + i * 0.2, wet=0.6); add(blip(1318.5), ts + 0.3, gain=0.016, pan=0.3, wet=0.5)
for i, ts in enumerate(DURDUR): add(blip(880.0 if i < 4 else 1318.5, 0.3, 0.07), ts, gain=0.03, pan=-0.5, wet=0.5); add(carpma(), ts, gain=0.035, pan=-0.5, wet=0.4)
add(can(587.33), 16.2, gain=0.05, wet=0.6)
for k, ts in enumerate(PARCA): add(blip(1318.5 if k % 2 == 0 else 1760.0), ts, gain=0.024, pan=-0.3, wet=0.5)
add(hisirti(2.6), B['kule'] + 0.5, gain=0.05, wet=0.5); add(derin(0.8), KULE_KESME, gain=0.32, wet=0.4); add(can(293.66, 3.0), KULE_KESME + 0.05, gain=0.04, wet=0.6)          # 3B açılış çekimi: yükselen hışırtı, kesmede vuruş

# ---- platformlar: tespit sinyali, kulenin dönüşü, kilit, yaklaşan pervane sesi, iki namludan tek atış, vuruş ve düşüş
def ort(a, b, sig, gain):
    n = int((b - a) * SR); add(sig[:n] * ramp(n, 0.7, 0.7), a, gain=gain)
for ortam, tespit, don, kilit, bas, ta, vur, dus, temiz in PLATFORM:
    add(blip(987.77, 0.5, 0.11), tespit, gain=0.035, pan=-0.3, wet=0.55); add(blip(987.77, 0.5, 0.11), tespit + 0.25, gain=0.03, pan=-0.3, wet=0.55)
    add(servo(0.9, 310), don, gain=0.024, pan=0.35, wet=0.3)
    add(blip(1318.5, 0.18, 0.04), kilit, gain=0.035, wet=0.4); add(blip(1760.0, 0.3, 0.06), kilit + 0.12, gain=0.035, wet=0.4)
    add(pervane(vur - bas), bas, gain=0.034, pan=-0.5, wet=0.4)
    add(atis(ortam), ta, gain=0.55, pan=0.3, wet=0.35); add(atis(ortam), ta + 0.012, gain=0.46, pan=-0.1, wet=0.35)                          # iki namlu aynı anda
    add(carpma(), vur, gain=0.2, pan=-0.4, wet=0.5); add(derin(0.6), dus, gain=0.22, pan=-0.3, wet=0.4)
    add(can(392.0, 2.5), temiz, gain=0.04, wet=0.6); add(can(587.33, 2.5), temiz + 0.18, gain=0.03, pan=0.2, wet=0.6)
    if ortam == 'arazi': rz = filt(noise(19.0), lo=70, hi=420) * (0.6 + 0.4 * np.sin(2 * math.pi * 0.11 * tt(19.0) + 0.7)); ort(B['arac'] + 0.2, B['kule'], rz, 0.03)
    if ortam == 'deniz': dz = filt(noise(14.0), lo=160, hi=2400) * (0.55 + 0.45 * np.sin(2 * math.pi * 0.25 * tt(14.0) - 1)) ** 2; sic = filt(noise(1.6), lo=350, hi=5200) * np.minimum(1, tt(1.6) / 0.05) * np.exp(-tt(1.6) / 0.33); add(sic, dus, gain=0.13, pan=0.2, wet=0.35); ort(B['gemi'] + 0.2, B['tesis'] + 0.2, dz, 0.03)
    if ortam == 'tesis': th = tt(10.0); ug = (np.sin(2 * math.pi * 50 * th) + 0.5 * np.sin(2 * math.pi * 100 * th)) * 0.5 + filt(noise(10.0), lo=90, hi=600) * 0.8; ort(B['tesis'] + 0.2, B['kapanis'] + 0.1, ug, 0.018)

# ---- araç bölümünde ağır çekim: zaman yavaşlarken alçalan, hızlanırken yükselen ses; saçmaların gövdeye çarpması
def kayma(f0, f1, dur):
    t = tt(dur); f = f0 * (f1 / f0) ** (t / dur); return (np.sin(2 * math.pi * np.cumsum(f) / SR) * 0.7 + filt(noise(dur), lo=200, hi=1800) * 0.5) * ramp(len(t), 0.03, 0.12)
add(kayma(520, 70, 0.55), AGIR[0] - 0.05, gain=0.09, wet=0.5); add(kayma(70, 420, 0.4), AGIR[1] - 0.35, gain=0.07, wet=0.4)
vurus = arac_ani(7.21); rs = np.random.default_rng(7)
for k in range(9): add(blip(2400 + rs.random() * 2600, 0.12, 0.018), vurus + k * 0.035 + rs.random() * 0.02, gain=0.03, pan=-0.3 + rs.random() * 0.6, wet=0.5)       # saçmaların metale çarpması
add(derin(0.7), vurus, gain=0.3, wet=0.5)

# ---- kapanış
for dt, f, pn in [(0.6, 293.66, -0.2), (1.4, 440.0, 0.25), (2.3, 587.33, 0.0), (3.3, 392.0, 0.1)]: add(can(f), B['kapanis'] + dt, gain=0.055 if dt < 3 else 0.03, pan=pn, wet=0.6)

def yanki(x, seed, decay=2.2):
    r = np.random.default_rng(seed); n = int(decay * SR); t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t / (decay / 5.5)); ir[:int(0.014 * SR)] = 0
    ir = np.fft.irfft(np.fft.rfft(ir) * (1 / np.sqrt(1 + (np.fft.rfftfreq(n, 1 / SR) / 3600) ** 4)), n)
    m = 1 << int(math.ceil(math.log2(len(x) + n))); y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]
    return y / (np.sqrt(np.sum(ir ** 2)) + 1e-9)
L += yanki(WL, 1) * 0.6; R += yanki(WR, 2) * 0.6
mix = np.stack([filt(L, lo=24), filt(R, lo=24)])
mix *= np.interp(t_all, [0, 0.12, DUR - 1.4, DUR], [0, 1, 1, 0])
mix = np.tanh(mix * 1.2) / 1.2; mix *= 0.89 / np.max(np.abs(mix))
cikti = sys.argv[1] if len(sys.argv) > 1 else 'simulasyon-ses.wav'
with wave.open(cikti, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix.T * 32767).astype('<i2').tobytes())
db = lambda x: round(20 * math.log10(max(1e-9, float(np.sqrt(np.mean(x ** 2))))), 1)
print('tepe', round(float(np.max(np.abs(mix))), 3), '| rms dBFS', {f'{a:g}-{b:g}': db(mix[:, int(a * SR):int(b * SR)]) for a, b in [(0, 1.83), (1.83, 3.58), (3.58, 4.58), (4.58, 6.67), (6.67, 7), (7, 9.5), (9.5, 18), (18, 34.5), (34.5, 44), (44, 57), (57, 66.5), (66.5, 74)]})
