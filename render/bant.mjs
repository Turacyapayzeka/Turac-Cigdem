#!/usr/bin/env node
/* Reklam bandı (simulasyon/bant.html) render betiği: 830×230 hareketli WebP ve GIF üretir.
 * Kullanım:
 *   node render/bant.mjs --alt E                 -> surumler/reklam-bandi/dron-kalkani-830x230-E-uc-platform-tr.webp ve .gif
 *                                                   (alt: A araç, B araç/logolar sağda, C gemi, D rafineri, E üç platform; verilmezse A)
 *   node render/bant.mjs --alt E --bicim yan     -> yan sütun biçimi: dron-kalkani-600x340-E-uc-platform-tr.webp ve .gif
 *   node render/bant.mjs --alt E --dil en        -> İngilizce sürüm (…-en.webp, …-en.gif)
 *   node render/bant.mjs --alt D --stills 0.5,1.5,3.3,6  -> verilen bant saniyelerinde PNG kareler (render/out/<biçim>-<alt>-<dil>/stills/)
 *   node render/bant.mjs --kalite 68 --gifkayip 90 --renk 160   -> dosya boyutunu küçültmek için (varsayılan: 74, 60, 256)
 * Kareler sayfada iki kat ölçüde (1660×460 ya da 1200×680) çizilir, dosyalar 830×230'a ya da 600×340'a küçültülür.
 * Gereksinim: Playwright (Chromium) ve ffmpeg. gifsicle kuruluysa GIF onunla küçültülür (yoksa bu adım atlanır).
 */
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
import { spawnSync } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const DIL = opt('dil', 'tr') === 'en' ? 'en' : 'tr';
const ADLAR = { A: 'A-arac', B: 'B-arac-logolar-sagda', C: 'C-gemi', D: 'D-rafineri', E: 'E-uc-platform' };   // alternatifler: simulasyon/bant.html içindeki ALTLAR
const ALT = ADLAR[opt('alt', 'A')] ? opt('alt', 'A') : 'A';
const BICIM = opt('bicim', 'bant') === 'yan' ? 'yan' : 'bant';   // bant: 830×230 (ana sayfa) · yan: 600×340 (iç sayfalardaki yan sütun)
const OUT = path.resolve(ROOT, opt('out', `surumler/reklam-bandi/dron-kalkani-${BICIM === 'yan' ? '600x340' : '830x230'}-${ADLAR[ALT]}-${DIL}`));   // uzantısız
const KARELER = path.resolve(ROOT, `render/out/${BICIM}-${ALT}-${DIL}`);
const STILLS = opt('stills', null);
const KALITE = opt('kalite', '74'), GIFKAYIP = opt('gifkayip', '60'), RENK = opt('renk', '256');
const EN = +opt('en', BICIM === 'yan' ? 600 : 830), BOY = Math.round(EN * (BICIM === 'yan' ? 340 / 600 : 230 / 830));
const KOKDIZIN = path.resolve(ROOT, 'simulasyon');
const MIME = { '.html': 'text/html; charset=utf-8', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.js': 'text/javascript', '.css': 'text/css', '.mp3': 'audio/mpeg', '.json': 'application/json' };

const server = http.createServer((req, res) => {
  const p = decodeURIComponent(req.url.split('?')[0]);
  const file = path.join(KOKDIZIN, p === '/' ? 'index.html' : p);
  if (!file.startsWith(KOKDIZIN) || !fs.existsSync(file)) { res.statusCode = 404; return res.end('yok'); }
  res.setHeader('Content-Type', MIME[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
page.on('pageerror', e => console.error('sayfa hatası:', e.message));
await page.goto(`http://127.0.0.1:${server.address().port}/bant.html?render=1&alt=${ALT}&dil=${DIL}${BICIM === 'yan' ? '&bicim=yan' : ''}`);
await page.waitForFunction(() => window.__bant && (window.__bant.ready || window.__bant.error), null, { timeout: 180000 });
const bant = await page.evaluate(() => ({ DUR: window.__bant.DUR, FPS: window.__bant.FPS, W: window.__bant.W, H: window.__bant.H, error: window.__bant.error }));
if (bant.error) { console.error(bant.error); process.exit(1); }
const kare = async t => Buffer.from((await page.evaluate(t => window.__bant.renderFrame(t), t)).split(',')[1], 'base64');
const calistir = (komut, a) => { const r = spawnSync(komut, a, { stdio: ['ignore', 'inherit', 'inherit'] }); if (r.status !== 0) throw new Error(komut + ' çıkış kodu ' + r.status); };
const boyut = f => (fs.statSync(f).size / 1024).toFixed(0) + ' KB';

if (STILLS) {
  const dir = path.join(KARELER, 'stills'); fs.mkdirSync(dir, { recursive: true });
  for (const s of STILLS.split(',')) { const t = +s; const f = path.join(dir, `t${t.toFixed(2).replace('.', '_')}.png`); fs.writeFileSync(f, await kare(t)); console.log('kare', t, '->', f); }
} else {
  fs.rmSync(KARELER, { recursive: true, force: true }); fs.mkdirSync(KARELER, { recursive: true }); fs.mkdirSync(path.dirname(OUT), { recursive: true });
  const toplam = Math.round(bant.DUR * bant.FPS);
  for (let i = 0; i < toplam; i++) fs.writeFileSync(path.join(KARELER, `k${String(i).padStart(3, '0')}.png`), await kare((i + 0.5) / bant.FPS));
  console.log(`${toplam} kare (${bant.W}×${bant.H}) -> ${KARELER}`);
  const giris = ['-y', '-loglevel', 'error', '-framerate', String(bant.FPS), '-i', path.join(KARELER, 'k%03d.png')], olcek = `scale=${EN}:${BOY}:flags=lanczos`;
  calistir('ffmpeg', [...giris, '-vf', olcek, '-c:v', 'libwebp_anim', '-quality', KALITE, '-compression_level', '6', '-loop', '0', OUT + '.webp']);
  console.log('WebP ->', OUT + '.webp', boyut(OUT + '.webp'));
  calistir('ffmpeg', [...giris, '-vf', `${olcek},split[a][b];[a]palettegen=max_colors=${RENK}:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle`, '-loop', '0', OUT + '.gif']);
  const ham = boyut(OUT + '.gif');
  if (spawnSync('gifsicle', ['--version']).status === 0) { calistir('gifsicle', ['-O3', '--lossy=' + GIFKAYIP, '-o', OUT + '.gif', OUT + '.gif']); console.log('GIF  ->', OUT + '.gif', boyut(OUT + '.gif'), `(gifsicle öncesi ${ham})`); }
  else console.log('GIF  ->', OUT + '.gif', ham, '(gifsicle yok, küçültme atlandı)');
}
await browser.close(); server.close();
