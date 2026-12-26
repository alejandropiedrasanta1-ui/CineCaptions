// CineCaptions · By Cinema Productions
// montaje/Montaje.tsx — el componente: recibe el plan (datos) y pinta el cuadro con motor.ts. Los planos los arma `armar` (el guion de cada estilo).
// props: plan (planos, textos, tiempos), medios (carpetas de la persona y del fondo), tomas (calidad) y muestras (segundos sueltos, para mirar cuadros).
import React, { useLayoutEffect, useRef } from 'react';
import * as THREE from 'three';
import { AbsoluteFill, cancelRender, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { Motor, Plano, ponerCuadro } from './motor';
import { Capa, MotorCapas } from './capas';
import { Ayudantes } from './ayudantes';
import { cede, Entrega } from './entrega';
import { RecorteGPU } from './recorte_gpu';

export type Tramo = { t0: number; t1: number; src: number; vel?: number };               // del segundo t0 al t1 del montaje suena/se ve el vídeo desde `src`
export type Medios = { persona: string; fondo: string; fps: number; total: number; tramos: Tramo[]; cabeza?: number[][]; desfase?: number;
                        base?: string; crudo?: boolean; tiempos?: number[]; ancho?: number; alto?: number; prof?: string; prof_persona?: (number | null)[]; placa?: string; placa_m?: (number[] | null)[] };
// base = dirección de donde se sirven (sin ella, public/) · crudo: `fondo` son los cuadros del vídeo y `persona` su máscara (el recorte lo afina recorte_gpu.ts)
// tiempos = segundo de cada cuadro (vídeos de cadencia variable); sin ellos, cuadro = segundo × fps
   // desfase = s que la imagen va por detrás del audio en el archivo
// prof = carpeta con la distancia de cada cosa del fondo (montaje_prof.py), solo en los cuadros que la usan; prof_persona = la de ella, por cuadro
export type Texturas = { persona: { value: THREE.Texture | null }; fondo: { value: THREE.Texture | null }; prof?: { value: THREE.Texture | null } };
export type Contexto = { textura: (ruta: string) => Promise<THREE.Texture>;      // una imagen servida (con alfa)
                         r: THREE.WebGLRenderer; tex: Texturas; fps: number; plan: Record<string, unknown>; medios: Medios; src: (t: number) => number; cabeza: (t: number, suave?: number) => { x: number; y: number }; cuadro?: (t: number) => number };
export type Trozo = { ini: number; fin: number; plano: Plano; funde?: number; n?: number };      // n = su número en el plan (si solo se arman algunos)   // funde = s de fundido con el anterior (repartido entre tomas)
export type Armar = (c: Contexto) => Promise<Trozo[]> | Trozo[];
export type MontajeProps = { plan: Record<string, unknown>; medios: Medios; tomas?: number; muestras?: number[]; fuentes?: [string, string, FontFaceDescriptors?][];
                             capas?: Capa[]; desde?: number; camaras?: boolean; crono?: boolean; directo?: string; seguidos?: [number, number] };      // directo = a qué dirección se entregan los píxeles (montaje_directo.py), en vez de que el navegador haga una foto; seguidos = [a, b]: esta página pinta y entrega ella sola todos esos cuadros, sin que Remotion los pida de uno en uno (ese ir y venir costaba 20 veces más que dibujar)   // capas = el cuadro separado en capas con alfa, una columna por capa (ver capas.ts); desde = s del primer cuadro

const cuadroDe = (m: Medios, s: number) => { const t = m.tiempos; if (!t || !t.length) return Math.max(0, Math.min(m.total - 1, Math.round(s * m.fps))); let a = 0, b = t.length - 1; while (a < b) { const c = (a + b) >> 1; if (t[c] < s) a = c + 1; else b = c; } return a > 0 && s - t[a - 1] < t[a] - s ? a - 1 : a; };
export const segundoDe = (m: Medios, t: number) => { const x = m.tramos.find(q => t < q.t1) || m.tramos[m.tramos.length - 1]; return x.src + (t - x.t0) * (x.vel ?? 1); };
const listas = new Map<string, Promise<void>>();
export const cargarFuentes = (f: [string, string, FontFaceDescriptors?][]) => Promise.all(f.map(([n, r, d]) => { const k = n + r + JSON.stringify(d || {});
  if (!listas.has(k)) listas.set(k, (async () => { const ff = new FontFace(n, `url("${staticFile(r)}")`, d || {}); await ff.load(); document.fonts.add(ff); })().catch(x => console.error(`falta la letra ${n} (${r}): se usa otra`, String(x)))); return listas.get(k)!; }));

const COMO: ImageBitmapOptions = { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }; let ayudan: Ayudantes | undefined;      // (los hilos de ayudantes.ts, solo al grabar seguido)
const trae = async (url: string) => { if (ayudan) return ayudan.imagen(url, COMO); const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status);
  return createImageBitmap(await r.blob(), COMO); };
// al grabar seguido, las imágenes de los cuadros que vienen se van abriendo por delante
const pedidas = new Map<string, Promise<ImageBitmap>>(), adelanta = (url: string) => { if (pedidas.has(url)) return; const p = trae(url); p.catch(() => {}); pedidas.set(url, p); if (pedidas.size > 40) { const [k, v] = pedidas.entries().next().value!; pedidas.delete(k); v.then(b => b.close(), () => {}); } };
const imagen = (url: string) => { const p = pedidas.get(url); if (!p) return trae(url); pedidas.delete(url); return p.catch(() => trae(url)); };
const textura = (b: ImageBitmap, espejo = false) => { const t = new THREE.Texture(b); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
  t.wrapS = espejo ? THREE.MirroredRepeatWrapping : THREE.ClampToEdgeWrapping; t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true; return t; };

type Vivo = { placa?: THREE.Texture; motor: Motor; ctx: Contexto; trozos: Trozo[]; n: number; gpu?: RecorteGPU; crudas?: THREE.Texture[]; sep?: MotorCapas; col?: CanvasRenderingContext2D[]; ent?: Entrega };
export const crearMontaje = (armar: Armar): React.FC<MontajeProps> => {
  let vivo: Promise<Vivo> | null = null;
  let turno: Promise<unknown> = Promise.resolve();
  return ({ plan, medios, tomas = 24, muestras, fuentes = [], capas, desde = 0, camaras, crono, directo, seguidos }) => {
    const f = useCurrentFrame(), { fps, width: anchoT, height } = useVideoConfig(), width = capas ? Math.round(anchoT / capas.length) : anchoT, ref = useRef<HTMLDivElement>(null), segundo = (f: number) => (muestras ? muestras[f] ?? 0 : desde + f / fps);
    useLayoutEffect(() => {
      const h = delayRender(`montaje ${segundo(f).toFixed(2)}`, { timeoutInMilliseconds: seguidos ? 1.08e7 : 110000 }), pedido = performance.now();
      const pintar = async (f: number) => {
        const t = segundo(f), T = [seguidos ? performance.now() : pedido], marca = () => { T.push(performance.now()); };
        marca(); vivo = vivo || (async () => {
          if (seguidos) ayudan = ayudan || new Ayudantes(4);
          await cargarFuentes(fuentes);
          const cv = document.createElement('canvas'); cv.width = width; cv.height = height; cv.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%';
          if (medios.ancho && medios.alto) { const k = 1080 / Math.min(medios.ancho, medios.alto); ponerCuadro(medios.ancho * k, medios.alto * k); }      // (el montaje sale con la forma del vídeo)
          const motor = new Motor(cv, width, height), cab = medios.cabeza || [];
          const ctx: Contexto = { textura: async ruta => { const url = medios.base ? `${medios.base}/${ruta}` : staticFile(ruta), s = seguidos && /^(.*\/)(\d{4})(\.webp)$/.exec(url); if (s) for (let k = 1; k <= 4; k++) adelanta(s[1] + String(Number(s[2]) + k).padStart(4, '0') + s[3]); return textura(await imagen(url)); }, r: motor.r, tex: { persona: { value: null }, fondo: { value: null }, prof: { value: null } }, fps, plan, medios, src: x => segundoDe(medios, x), cuadro: x => cuadroDe(medios, segundoDe(medios, x) + (medios.desfase || 0)),
            cabeza: (x, s = 0.35) => { const esc = medios.ancho && medios.alto ? 1080 / Math.min(medios.ancho, medios.alto) : 1; if (!cab.length) return { x: 540, y: 500 }; let a = 0, b = 0, w = 0; const T = medios.tramos.find(q => x < q.t1) || medios.tramos[medios.tramos.length - 1];
              for (let i = -8; i <= 8; i++) { const u = Math.min(T.t1, Math.max(T.t0, x + (i / 8) * s * 2)), j = Math.min(cab.length - 1, cuadroDe(medios, T.src + (u - T.t0) * (T.vel ?? 1) + (medios.desfase || 0))), k = Math.exp(-(i * i) / 32); a += cab[j][0] * k; b += cab[j][1] * k; w += k; }
              return { x: a / w * esc, y: b / w * esc }; } };
          const sep = capas ? new MotorCapas(motor, capas) : undefined, col = capas?.map((_, i) => { const x = document.createElement('canvas'); x.width = width; x.height = height; x.style.cssText = `position:absolute;left:${width * i}px;top:0`; return x.getContext('2d')!; });
          const ent = directo && seguidos ? new Entrega(motor.r, width, height, directo, capas ? capas.length * 2 : 4) : undefined; if (ent && !capas) motor.destino = ent.salida;
          return { motor, ctx, trozos: await armar(ctx), n: -1, sep, col, ent };
        })();
        const v = await vivo; marca(); if (v.col) { if (ref.current && v.col[0].canvas.parentElement !== ref.current) v.col.forEach(x => ref.current!.appendChild(x.canvas)); } else if (ref.current && v.motor.lienzo.parentElement !== ref.current) ref.current.appendChild(v.motor.lienzo);
        const n = cuadroDe(medios, segundoDe(medios, t) + (medios.desfase || 0)), de = (r: string) => (medios.base ? `${medios.base}/${r}` : staticFile(r));
        if (seguidos) for (let g = f + 1, van = 0; g <= seguidos[1] && van < 6; g++, van++) { const m = cuadroDe(medios, segundoDe(medios, segundo(g)) + (medios.desfase || 0)); if (m === v.n || m === n) continue; const k = String(m).padStart(4, '0'); adelanta(de(`${medios.persona}/${k}.${medios.crudo ? 'png' : 'webp'}`)); adelanta(de(`${medios.fondo}/${k}.jpg`)); }
        if (n !== v.n) {
          if (medios.prof) { const pr = v.ctx.tex.prof!; pr.value?.dispose(); pr.value = medios.prof_persona?.[n] == null ? null : await imagen(de(`${medios.prof}/${String(n).padStart(4, '0')}.png`)).then(b => textura(b, true)).catch(() => null); }
          const k = String(n).padStart(4, '0'), [p, q] = await Promise.all([imagen(de(`${medios.persona}/${k}.${medios.crudo ? 'png' : 'webp'}`)), imagen(de(`${medios.fondo}/${k}.jpg`))]);
          if (medios.crudo) {
            v.gpu = v.gpu || new RecorteGPU(v.motor.r); (v.crudas || []).forEach(x => x.dispose()); v.crudas = [textura(q), textura(p)]; const pm = medios.placa && medios.placa_m?.[n];
            if (pm && !v.placa) v.placa = textura(await imagen(de(medios.placa!))); const z = v.gpu.hacer(v.crudas[0], v.crudas[1], 1, pm ? { tex: v.placa!, m: pm } : undefined); v.ctx.tex.persona.value = z.persona; v.ctx.tex.fondo.value = z.fondo; v.n = n; p.close(); q.close();
          } else {
          v.ctx.tex.persona.value?.dispose(); v.ctx.tex.fondo.value?.dispose(); v.ctx.tex.persona.value = textura(p); v.ctx.tex.fondo.value = textura(q, true); v.n = n; }
        }
        if (crono) v.motor.r.getContext().finish(); marca();
        const i = Math.max(0, v.trozos.findIndex(x => t >= x.ini - 1e-6 && t < x.fin - 1e-6)), a = v.trozos[t >= v.trozos[v.trozos.length - 1].fin - 1e-6 ? v.trozos.length - 1 : i];
        const fu = a.funde || 0, k = fu ? Math.min(1, Math.max(0, (t - a.ini) / fu)) : 1, ant = v.trozos[v.trozos.indexOf(a) - 1];
        const planos = k < 1 && ant ? [{ plano: ant.plano, peso: 1 - k }, { plano: a.plano, peso: k }].filter(x => x.peso > 0.001) : [{ plano: a.plano, peso: 1 }];
        const nt = a.plano.tomas ? Math.round((tomas * (typeof a.plano.tomas === 'function' ? a.plano.tomas(t) : a.plano.tomas)) / 24) : tomas, sem = Math.round(t * fps) % 997;
        for (const x of planos) await x.plano.previo?.(t);
        if (camaras) console.log('CAM ' + JSON.stringify({ t, plano: a.n ?? v.trozos.indexOf(a), ...a.plano.cam(t) }));      // (para llevar el zoom al editor como fotogramas clave)
        const da: Promise<void>[] = []; if (v.sep) v.sep.pintar(t, fps, planos, nt, sem, v.col!, v.ent && ((rt, c) => { da.push(v.ent!.capa(rt, f, c)); })); else v.motor.pintar(t, fps, planos, nt, sem);
        if (!v.ent) v.motor.r.getContext().finish(); marca();
        if (v.ent) { if (v.sep) await Promise.all(da); else await v.ent.video(f); }
        else if (directo) {      // (leer aquí mismo, antes de ceder el paso: después el lienzo ya puede estar vacío)
          const gl = v.motor.r.getContext(), manda = async (c: number, b: Uint8Array | Uint8ClampedArray, al: number) => { const r = await fetch(`${directo}?n=${f}&c=${c}&v=${al}`, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: b as unknown as BodyInit }); if (!r.ok) throw new Error('entrega directa: ' + r.status + ' ' + (await r.text())); };
          if (v.col) { const D = v.col.map(x => x.getImageData(0, 0, width, height).data); await Promise.all(D.map((d, c) => manda(c, d, 0))); }
          else { const b = new Uint8Array(width * height * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, b); await manda(0, b, 1); }
        }
        marca(); if (crono) console.log('CRONO ' + JSON.stringify({ t, tomas: nt, turno: T[1] - T[0], armar: T[2] - T[1], cuadro: T[3] - T[2], pintar: T[4] - T[3], entrega: T[5] - T[4], a: Date.now() }));
      };
      const todos = async () => { if (!seguidos) return pintar(f); let dicho = 0; for (let g = seguidos[0]; g <= seguidos[1]; g++) { await pintar(g); await cede(); if (performance.now() - dicho > 400) { dicho = performance.now(); console.log(`HECHO ${g - seguidos[0] + 1}`); } } const v = await vivo!; await v.ent?.acaba(); };
      turno = turno.then(todos).then(() => continueRender(h)).catch(e => cancelRender(e));
    }, [f]);
    return <AbsoluteFill style={{ background: capas ? 'transparent' : '#000' }}><div ref={ref} style={{ position: 'absolute', inset: 0 }} /></AbsoluteFill>;
  };
};
