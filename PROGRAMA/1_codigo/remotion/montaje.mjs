// CineCaptions · By Cinema Productions
// montaje.mjs — graba un montaje (composición «Montaje») en el PC del usuario; lo llama 1_codigo/montaje_obra.py.   node montaje.mjs <trabajo.json>
// trabajo = {bundle, navegador, medios: carpeta con los cuadros, props, trozos: [{desde, hasta, salida}], procesos, hilos, crf, muestras?: carpeta (cuadros
// sueltos en PNG/JPG), formato?: 'jpeg'|'png', capas?: [{desde (s), dur, capas: ['fondo', …], dir}] (un plano por capas: cada cuadro, un PNG con una columna por
// capa, que Python parte y borra)}. Los cuadros del vídeo se sirven por un servidor local, solo para este equipo y solo de esa carpeta.
// Una línea JSON por novedad: {"progreso": 0–1} · {"trozo": salida} · {"cuadro": n, "ruta"} · {"motor": "tarjeta"|"procesador"} · {"error"}.
import { openBrowser, renderFrames, renderMedia, selectComposition } from '@remotion/renderer';
import { createReadStream, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const o = JSON.parse(readFileSync(process.argv[2], 'utf8')), decir = x => console.log(JSON.stringify(x)), ESPERA = 180000, TIPO = { '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.json': 'application/json' };
const raices = [o.medios, o.medios2].filter(Boolean).map(x => path.resolve(x)), servidor = http.createServer((q, r) => {
  const pide = '.' + decodeURIComponent(new URL(q.url, 'http://x').pathname), raiz = raices.find(r => existsSync(path.resolve(r, pide))) || raices[0], f = path.resolve(raiz, pide);      // (los cuadros pueden ser de la carpeta común a las tres propuestas)
  if (q.method !== 'GET' || !(f + path.sep).startsWith(raiz + path.sep) || !existsSync(f) || !statSync(f).isFile()) { r.writeHead(404, { 'Access-Control-Allow-Origin': '*' }); r.end(); return; }
  r.writeHead(200, { 'Content-Type': TIPO[path.extname(f)] || 'application/octet-stream', 'Content-Length': statSync(f).size, 'Access-Control-Allow-Origin': '*', 'Cache-Control': 'no-store' }); createReadStream(f).pipe(r); });
await new Promise(ok => servidor.listen(0, '127.0.0.1', ok));
o.props.medios.base = `http://127.0.0.1:${servidor.address().port}`;
// con la tarjeta (en Windows, D3D11) salvo que se pida que no; si no abre, por software (mucho más lento: montaje_obra baja la calidad)
const pedido = process.env.CC_REMOTION_GL, GL = pedido === 'no' ? 'swiftshader' : pedido || (process.platform === 'win32' || process.platform === 'darwin' ? 'angle' : undefined);
const abrir = gl => openBrowser('chrome', { ...(o.navegador && existsSync(o.navegador) ? { browserExecutable: o.navegador } : {}), ...(gl ? { chromiumOptions: { gl } } : {}) });
let gl = GL; const primero = await abrir(gl).catch(async () => { gl = 'swiftshader'; return abrir(gl); }); decir({ motor: gl === 'swiftshader' ? 'procesador' : 'tarjeta' });
const base = nav => ({ serveUrl: o.bundle, inputProps: o.props, puppeteerInstance: nav, timeoutInMilliseconds: ESPERA, logLevel: 'error', ...(gl ? { chromiumOptions: { gl } } : {}), onBrowserLog: l => { if (l.text.startsWith('CAM ')) decir({ cam: JSON.parse(l.text.slice(4)) }); else if (l.text.startsWith('CRONO ')) decir({ crono: JSON.parse(l.text.slice(6)) }); else if (l.text.startsWith('HECHO ')) nav.alHacer?.(Number(l.text.slice(6))); else if (l.type === 'error') decir({ aviso: l.text.slice(0, 600) }); } });
// cada trozo arma solo los planos que se ven en él (y el de antes, por si hay fundido): armarlos todos en cada pestaña costaba más que pintarlos
const FPS = o.props.plan?.fps || 30, solo = (a, b) => { const P = o.props.plan?.planos; if (!P || o.props.plan.solo) return {}; const v = P.map((p, i) => [p, i]).filter(([p]) => p.fin > a - 0.5 && p.ini < b + 0.05).map(([, i]) => i); return v.length ? { plan: { ...o.props.plan, solo: v } } : {}; };
if (o.crono) o.props.crono = true;
// entrega directa: la página pinta y manda ella sola los cuadros a…b (`seguidos`); para Remotion es UN cuadro que tarda (de ahí las 3 h de plazo: sin tarjeta gráfica va muy lento; si se cuelga de
// verdad, montaje_obra lo corta a los 4 minutos sin noticias). De uno en uno, el ir y venir costaba 0,3 s por cuadro
const seguido = async (nav, x, directo, a, b, avanza) => { const p = { ...x.inputProps, directo, seguidos: [a, b] }; nav.alHacer = avanza;
  await renderFrames({ ...x, inputProps: p, composition: { ...x.composition, props: { ...x.composition.props, ...p } }, timeoutInMilliseconds: 10800000, outputDir: null, imageFormat: 'none', frameRange: [a, a], concurrency: 1, muted: true, onStart: () => {}, onFrameUpdate: () => {} }); avanza(b - a + 1); };
let mal = 0;
try {
  const composition = o.capas ? null : await selectComposition({ ...base(primero), id: o.id || 'Montaje' });
  if (o.capas) {
    const total = o.capas.reduce((a, c) => a + c.dur, 0); let hecho = 0;
    for (const [i, c] of o.capas.entries()) {
      const inputProps = { ...o.props, ...solo(c.desde, c.desde + c.dur), capas: c.capas, desde: c.desde, dur: c.dur, camaras: true }, b = { ...base(primero), inputProps }, comp = await selectComposition({ ...b, id: o.id || 'Montaje' }); mkdirSync(c.dir, { recursive: true });
      if (o.directo) { const avanza = n => decir({ progreso: (hecho + c.dur * n / comp.durationInFrames) / total }); await seguido(primero, { ...b, inputProps, composition: comp }, `${o.directo}/${i}`, 0, comp.durationInFrames - 1, avanza); }
      else await renderFrames({ ...b, composition: comp, outputDir: null, imageFormat: 'png', concurrency: o.hilos || 2, onStart: () => {}, onFrameUpdate: () => {}, onFrameBuffer: (buf, f) => { const ruta = path.join(c.dir, String(f).padStart(5, '0') + '.png'); writeFileSync(ruta, buf); decir({ capa: i, cuadro: f, ruta, de: comp.durationInFrames, progreso: (hecho + c.dur * (f + 1) / comp.durationInFrames) / total }); } });
      hecho += c.dur;
    }
  } else if (o.muestras) {
    mkdirSync(o.muestras, { recursive: true });
    await renderFrames({ ...base(primero), composition, outputDir: o.muestras, imageFormat: o.formato || 'jpeg', ...(o.formato === 'png' ? {} : { jpegQuality: 95 }), concurrency: 1, onStart: () => {}, onFrameUpdate: n => decir({ progreso: n / composition.durationInFrames }) });
  } else {
    const cola = [...o.trozos], total = cola.reduce((a, t) => a + t.hasta - t.desde + 1, 0), hechos = {}; let ultimo = -1, dicho = 0;
    const obrero = async nav => { try { for (;;) { const t = cola.shift(); if (!t) return; mkdirSync(path.dirname(t.salida), { recursive: true });
      const inputProps = { ...o.props, ...solo(t.desde / FPS, (t.hasta + 1) / FPS) };
      const avanza = n => { hechos[t.salida] = n; const p = Object.values(hechos).reduce((a, b) => a + b, 0) / total, q = Math.floor(p * 50); if (q > ultimo || Date.now() - dicho > 15000) { ultimo = q; dicho = Date.now(); decir({ progreso: p }); } };      // (y si va lento, señal de vida cada 15 s)
      try { if (o.directo) await seguido(nav, { ...base(nav), inputProps, composition }, `${o.directo}/${o.trozos.indexOf(t)}`, t.desde, t.hasta, avanza);
      else await renderMedia({ ...base(nav), inputProps, composition: { ...composition, props: { ...composition.props, ...inputProps } }, codec: 'h264', crf: o.crf || 15, x264Preset: o.preset || 'medium', pixelFormat: 'yuv420p', colorSpace: 'bt709', imageFormat: 'jpeg', jpegQuality: 98, outputLocation: t.salida, frameRange: [t.desde, t.hasta], concurrency: o.hilos || 2, overwrite: true, muted: true,
          onProgress: ({ renderedFrames }) => avanza(renderedFrames) });
        decir({ trozo: t.salida });
      } catch (e) { mal++; decir({ error: String(e && e.message || e).slice(0, 500), trozo_fallido: t.salida }); } } } finally { if (nav !== primero) await nav.close({ silent: true }).catch(() => {}); } };
    const n = Math.max(1, Math.min(o.procesos || 1, o.trozos.length)); await Promise.all(Array.from({ length: n }, async (_, i) => obrero(i ? await abrir(gl) : primero)));
  }
} catch (e) { mal++; decir({ error: String(e && e.message || e).slice(0, 600) }); }
await primero.close({ silent: true }).catch(() => {}); servidor.close(); process.exit(mal ? 1 : 0);
