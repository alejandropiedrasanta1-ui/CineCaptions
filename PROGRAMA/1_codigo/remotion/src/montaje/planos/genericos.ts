// CineCaptions · By Cinema Productions
// montaje/planos/genericos.ts — los planos que valen para cualquier vídeo, con medidas relativas al cuadro (X, Y = fracción del ancho y del alto):
//   limpio   ella y su mundo, cámara viva y el caption del estilo (el aire del montaje)      objeto   lo que se nombra, dibujado, aterriza junto a su cabeza o detrás
//   cifra    el número enorme detrás, contando hasta su valor                                 estampa  ella recortada en un estudio del estilo con la palabra maciza detrás
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enciende, poneBlur, ponerEn } from '../letras';
import { aCabeza, bloqueCaption, escenaReal, Estilo, letra, luzPunto, Renglon } from './comunes';
import { ciclorama, entorno, texto3D, vestir, mate } from '../modelos';
import { Cam, Estudio, horizontal, VH, VW } from '../motor';
import { Persona } from '../persona';
import { azar, claves, golpe, lim, mez, muelle, ruido, sale, saleExpo, suave, suave5 } from '../curvas';
import COND from '../cond3d.json';

const X = (f: number) => f * VW, Y = (f: number) => f * VH;
// dónde va cada cosa según la forma del cuadro: xP, yP = coronilla · xG, yG, aG = lo grande (centro, línea base, ancho máximo) · yC = captions
const sitio = (alto: number) => (horizontal() ? { xP: 0.30, yP: 0.17, xG: 0.70, yG: 0.52, aG: 0.52, yC: 0.75, xC: 0.5, h: true } : { xP: 0.5, yP: alto, xG: 0.5, yG: alto + 0.005, aG: 0.92, yC: 0.68, xC: 0.5, h: false });
export type Bloque = { filas: Renglon[]; fin: number };                    // un caption (dos renglones) y el segundo en que se va
type Comun = { ini: number; fin: number; bloques?: Bloque[]; semilla?: number; escala?: number };
export type DatosLimpio = Comun & { empuje?: number; sin_persona?: boolean };                      // empuje = segundo de la palabra fuerte (la cámara se acerca ahí)
export type DatosObjeto = Comun & { golpe: number; objeto: { carpeta: string; total: number; fps: number; desde: number; lado?: number; prop?: number }; clave?: { texto: string; t: number }; sitio?: 'lado' | 'detras' };
export type DatosCifra = Comun & { golpe: number; valor: number; antes?: string; despues?: string; decimales?: number; miles?: string; coma?: string; pie?: { texto: string; t: number } };
export type DatosEstampa = Comun & { golpe: number; clave: { texto: string; t: number }; luz?: 'clara' | 'oscura' };

const captions = (e: Estilo, base: Cam, escena: THREE.Scene, bs: Bloque[] | undefined, y: number, claro = false, x = 0.5) => {
  const v = (bs || []).map((b, i) => ({ b, c: bloqueCaption(e, base, escena, b.filas, X(x), Y(y), { orden: 160 + i * 6, claro, ancho: VW * 0.68 }) })); return (t: number) => v.forEach(({ b, c }) => c.act(t, b.fin)); };
const sCam = (c: Contexto, ini: number, fin: number, S: number, Yc: number, Xc = 0.5) => { const cab = c.cabeza((ini + fin) / 2, 1.2); return { cab, base: aCabeza(cab, X(Xc), Y(Yc), S, 0, 0) }; };
// cuánto hay que acercarse para que se la vea de cintura para arriba (de la coronilla al borde de abajo, unos 2,6 cabezas): lo mide el plan (escala)
const escala = (d: Comun, por: number) => (d.escala || 1.42) * por;

export const limpio = (c: Contexto, e: Estilo, d: DatosLimpio): Trozo => {
  const s = d.semilla || 0, S0 = escala(d, 1), { escena, persona } = escenaReal(c, { z: -2.3, borroso: d.sin_persona ? 0 : 7, exposicionFondo: d.sin_persona ? 0.95 : 0.62, bano: 0.4, luces: [{ dir: [-1, 0.5], color: (e.c || String)('#B9A2FF'), fuerza: 0.45 }, { dir: [1, 0.3], color: '#FFF1E6', fuerza: 0.3 }] });
  const lado = (azar(s + 3) - 0.5) * 0.10, L = sitio(0.37), { base } = sCam(c, d.ini, d.fin, S0, L.yP), act = captions(e, base, escena, d.bloques, L.h ? L.yC : 0.665), E = d.empuje ?? d.fin + 9;
  return { ini: d.ini, fin: d.fin, plano: { escena, apertura: 0.012, cam: t => aCabeza(c.cabeza(t, 0.9), X(0.5 + lado * suave(1)), Y(L.yP - 0.015 * suave((t - d.ini) / (d.fin - d.ini))), claves(t, [[d.ini, S0 * 0.97], [Math.min(E - 0.12, d.fin), S0 * 1.03], [Math.min(E + 0.14, d.fin + 1), S0 * 1.17], [d.fin + 1.2, S0 * 1.24]], suave5), t, 1),
    act: t => { act(t); persona.u.volumen.value.set(-0.8, 0.4, 0.15); }, post: t => ({ destello: 0.18 * Math.exp(-Math.max(0, t - d.ini) / 0.045), resplandor: 0.5, vineta: 0.36, grano: 0.028 }) } };
};

// un dibujo ya animado, suelto (el del tema en el cierre): la malla mide 1 unidad de ancho; `previo` trae su cuadro
export type Dibujo = { carpeta: string; total: number; fps: number; desde: number; prop?: number };
export const dibujoSuelto = (c: Contexto, o: Dibujo, orden: number) => {
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: { map: { value: null }, k: { value: 0 } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 u; uniform sampler2D map; uniform float k; void main(){ vec4 c=texture2D(map,u); if(c.a*k<.003) discard; gl_FragColor=vec4(mix(c.rgb/12.92,pow((c.rgb+.055)/1.055,vec3(2.4)),step(.04045,c.rgb)),c.a*k); }' });
  const malla = new THREE.Mesh(new THREE.PlaneGeometry(1, 1 / (o.prop || 1)), mat); malla.renderOrder = orden; malla.frustumCulled = false; let puesto = -1, tx: THREE.Texture | null = null;
  return { malla, mat, previo: async (t: number) => { const n = Math.max(0, Math.min(o.total - 1, Math.round((t - o.desde) * o.fps))); if (n !== puesto) { const v = await c.textura(`${o.carpeta}/${String(n).padStart(4, '0')}.webp`); tx?.dispose(); tx = v; puesto = n; mat.uniforms.map.value = v; } } };
};

// el objeto llega ya dibujado y animado (una carpeta de cuadros con alfa, cuadro 0 = segundo `desde`): entra en profundidad, le da luz al fondo y flota
export const objeto = async (c: Contexto, e: Estilo, d: DatosObjeto): Promise<Trozo> => {
  const o = d.objeto, S0 = escala(d, 0.93), detras = d.sitio !== 'lado' || !!d.clave, { escena, fondo, persona } = escenaReal(c, { z: -2.3, borroso: 14, exposicionFondo: 0.34, bano: 0.5 }), C = (x: string) => (e.c ? e.c(x) : x), L = sitio(detras ? 0.455 : 0.38), { base } = sCam(c, d.ini, d.fin, S0, L.yP, L.xP);
  const pr = o.prop || 1, lado = (o.lado || (detras ? 0.80 : 0.46)) * (L.h ? 0.42 : 1), mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: { map: { value: null }, k: { value: 0 } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 u; uniform sampler2D map; uniform float k; void main(){ vec4 c=texture2D(map,u); if(c.a*k<.003) discard; vec3 v=mix(c.rgb/12.92,pow((c.rgb+.055)/1.055,vec3(2.4)),step(.04045,c.rgb)); gl_FragColor=vec4(v*1.04,c.a*k); }' });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1 / pr), mat); m.renderOrder = detras ? 46 : 120; m.frustumCulled = false; escena.add(m); const luz = luzPunto(C('#D6FF3B'), 1500, 20, 2.3); escena.add(luz);
  const x = L.h ? L.xG : detras ? 0.5 : 0.77, y = L.h ? 0.40 : detras ? 0.30 : 0.40, z = detras ? -0.5 : 0.10; ponerEn(luz, base, X(x), Y(y), -1.0); const act = captions(e, base, escena, d.bloques, L.yC);
  const cl = d.clave && letra(e, d.clave.texto, 'fuerte', 230, { relleno: 'blanco', estira: 1.35, orden: 48, gana: 1.12, sombra: 0.6 }); if (cl) { ponerEn(cl.grupo, base, X(L.xG), Y(L.h ? 0.70 : 0.435), -0.34, Math.min(1.25, X(L.aG - 0.02) / cl.ancho)); escena.add(cl.grupo); }
  const k0 = X(lado) / 1000; let puesto = -1, tx: THREE.Texture | null = null;
  return { ini: d.ini, fin: d.fin, plano: { escena, apertura: 0.03, foco: 0, cam: t => aCabeza(c.cabeza(t, 1), X(L.xP), Y(L.yP), claves(t, [[d.ini, S0 * 1.14], [d.golpe - 0.1, S0 * 1.04], [d.golpe + 0.2, S0], [d.fin, S0 * 1.04]], suave5), t, 1),
    previo: async t => { const n = Math.max(0, Math.min(o.total - 1, Math.round((t - o.desde) * o.fps))); if (n !== puesto) { const v = await c.textura(`${o.carpeta}/${String(n).padStart(4, '0')}.webp`); tx?.dispose(); tx = v; puesto = n; mat.uniforms.map.value = v; } },
    act: t => { const q = t - d.golpe, en = saleExpo((t - Math.max(d.ini, o.desde)) / 0.6), g = golpe(q, 0.04, 0.30), f = suave((t - d.fin + 0.14) / 0.14); mat.uniforms.k.value = mat.uniforms.map.value ? lim(en * 1.4) * (1 - f) : 0;
      ponerEn(m, base, X(x) + (1 - en) * X(detras ? 0 : 0.35) + ruido(t * 0.6, 5) * 6, Y(y) + (1 - en) * Y(0.05) + ruido(t * 0.5, 6) * 7, z, k0 * (1 + 0.05 * g)); m.rotation.set(0, mez(0.7, 0, en) + 0.05 * Math.sin(t * 0.9), (detras ? 0 : -0.05) + 0.015 * Math.sin(t * 1.2));
      (luz.material as THREE.ShaderMaterial).uniforms.k.value = 0.16 * lim(en) + 0.32 * g; persona.luces([{ dir: detras ? [0, 1] : [1, 0.2], color: C('#EFFFBF'), fuerza: 0.35 * en + 0.6 * g }, { dir: [-1, 0.4], color: C('#B79BFF'), fuerza: 0.4 }]); fondo.u.exposicion.value = mez(0.5, 0.30, suave((t - d.ini) / 0.4));
      if (cl) enciende(cl, t, d.clave!.t, d.fin - 0.12, { ent: 0.17, porLetra: 0.014, gana: 1.15, pico: 1.9 }); act(t); },
    post: t => ({ destello: 0.2 * Math.exp(-Math.max(0, t - d.ini) / 0.045) + 0.07 * golpe(t - d.golpe, 0.03, 0.08), resplandor: 0.55, vineta: 0.42, grano: 0.028 }) } };
};

export const cifra = (c: Contexto, e: Estilo, d: DatosCifra): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x), S0 = escala(d, 1.05), { escena, fondo, persona } = escenaReal(c, { z: -2.3, borroso: 15, exposicionFondo: 0.34, bano: 0.5, luces: [{ dir: [-1, 0.5], color: C('#D9FF7A'), fuerza: 0.35 }, { dir: [1, 0.4], color: C('#FF8FE6'), fuerza: 0.45 }] }), L = sitio(0.42), { base } = sCam(c, d.ini, d.fin, S0, L.yP, L.xP);
  const escribe = (v: number) => { const f = v.toFixed(d.decimales || 0).split('.'), en = f[0].replace(/\B(?=(\d{3})+(?!\d))/g, d.miles ?? '.'); return `${d.antes || ''}${en}${f[1] ? (d.coma ?? ',') + f[1] : ''}${d.despues || ''}`; };
  // la cuenta: nueve pasos ya dibujados (cambiar de textura en cada toma sería lento), el último es el de verdad
  const N = 9, ps = Array.from({ length: N }, (_, i) => letra(e, escribe(i === N - 1 ? d.valor : d.valor * (0.12 + 0.86 * sale(i / (N - 1), 2.2))), 'fuerte', 380, { relleno: 'lima', estira: 1.4, orden: 40, gana: 1.2 }).colores(C('#5E7A00'), C('#E6FF4A'), 2.4)), an = ps[N - 1].ancho, k0 = Math.min(1.5, X(L.aG - 0.07) / an); ps.forEach(p => escena.add(p.grupo));
  const pi = d.pie && letra(e, d.pie.texto, 'fina', 150, { relleno: 'blanco', orden: 60, sombra: 0.6 }); if (pi) { ponerEn(pi.grupo, base, X(L.xG), Y(L.h ? 0.68 : 0.165), -0.3, Math.min(1, X(L.aG * 0.86) / pi.ancho)); escena.add(pi.grupo); } const act = captions(e, base, escena, d.bloques, L.yC + (L.h ? 0.02 : 0.01)), T = d.golpe, T0 = T - 0.42;
  return { ini: d.ini, fin: d.fin, plano: { escena, apertura: 0.012, cam: t => aCabeza(c.cabeza(t, 0.9), X(L.xP), Y(L.yP), claves(t, [[d.ini, S0 * 0.90], [T - 0.05, S0 * 0.94], [T + 0.12, S0 * 1.06], [d.fin, S0 * 1.11]], suave5), t, 1.1),
    act: t => { const u = lim((t - T0) / 0.42), i = u >= 1 ? N - 1 : Math.floor(u * (N - 1)); ps.forEach((p, j) => { const v = j === i && t >= T0; p.grupo.visible = v; if (!v) return; ponerEn(p.grupo, base, X(L.xG), Y(L.yG), -0.42, k0 * mez(1.10, 1, sale((t - T) / 0.3, 4))); p.set({ opac: lim((t - T0) / 0.08) * (1 - suave((t - d.fin + 0.1) / 0.1)), blur: u < 1 ? 5 : 0, brasa: 1, gana: 1.2 + 2.0 * golpe(t - T, 0.02, 0.14) }); });
      if (pi) aparece(pi, t, d.pie!.t, d.fin - 0.1); act(t); fondo.u.exposicion.value = mez(0.55, 0.30, suave((t - T0) / 0.3)); persona.u.volumen.value.set(-0.8, 0.4, 0.2); },
    post: t => ({ destello: 0.18 * Math.exp(-Math.max(0, t - d.ini) / 0.045) + 0.16 * golpe(t - T, 0.02, 0.06), croma: 0.05 * golpe(t - T, 0.03, 0.12), resplandor: 0.55, vineta: 0.42, grano: 0.028 }) } };
};

export const estampa = (c: Contexto, e: Estilo, d: DatosEstampa): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x), clara = d.luz !== 'oscura', escena = new THREE.Scene(), S0 = escala(d, 0.92), L = sitio(0.45), { cab, base: b0 } = sCam(c, d.ini, d.fin, S0, L.yP, L.xP), base = { ...b0, fov: 26 }; escena.background = new THREE.Color(C(clara ? '#E6E0F2' : '#120A28'));
  escena.environment = entorno(c.r, { fondo: C(clara ? '#efeaf8' : '#2a1c52'), suelo: C(clara ? '#b9aed6' : '#0a0616'), cajas: [{ dir: [-1, 0.7, 0.8], tam: [6, 8], color: '#ffffff', k: clara ? 3.4 : 5 }, { dir: [1, 0.3, 0.5], tam: [2, 8], color: C('#f2e9ff'), k: 3 }] });
  const cen = new THREE.Vector3((base.cx - VW / 2) / 1000, (VH / 2 - base.cy) / 1000, 0); escena.add(ciclorama(C(clara ? '#EFEAF9' : '#2a1c52'), cen.y - 1.5, -1.25, 1.0)); const luces = new Estudio({ dir: [-0.6, 0.95, 1.15], tam: 0.3, llave: clara ? 0.8 : 0.9, color: '#FFFAF2', cielo: clara ? 0.56 : 0.30, arriba: clara ? '#FFFFFF' : C('#A48BFF'), abajo: C('#CDBDF2'), centro: [cen.x, cen.y + 0.2, -0.6], radio: 1.6, mapa: 3072, contacto: 0.3 }); escena.add(luces.grupo);
  // la palabra maciza, de pie detrás de ella (si la letra del estilo no está en contornos, la suya plana)
  let P = Y(L.h ? 0.52 : 0.375); const an = L.aG - 0.04, maciza = (e.fuentes.fuerte === 'Cond' || e.n === 3 || e.n === 4), g = new THREE.Group(); escena.add(g); let letras: THREE.Object3D[] = [];
  const pl = maciza ? null : letra(e, d.clave.texto, 'fuerte', 300, { relleno: clara ? 'morado' : 'lima', estira: 1.25, orden: 40, gana: 1.0, sombra: 0.35 });
  if (maciza) { const T = texto3D(COND, d.clave.texto, (X(an) / 1000), 1.45, 0.24, [mate(C(clara ? '#7B2FF7' : '#C6F02A'), 0.34, 0, 0.8), mate(C(clara ? '#3E12A0' : '#5E7A00'), 0.5, 0, 0.5)], 0.03); T.grupo.scale.multiplyScalar(Math.min(1, (Y(0.2) / 1000) / T.alto)); if (!L.h) P = Y(L.yP) + 0.17 * T.alto * T.grupo.scale.y * 1000; T.grupo.userData.capa = 'detras'; g.add(T.grupo); letras = T.letras; } else { g.add(pl!.grupo); }
  const persona = new Persona(c.tex.persona, { bano: clara ? 0.12 : 0.4, luces: clara ? [{ dir: [-1, 0.5], color: '#ffffff', fuerza: 0.22 }] : [{ dir: [-1, 0.55], color: C('#FF9BE8'), fuerza: 0.7 }, { dir: [1, 0.3], color: C('#B7A4FF'), fuerza: 0.6 }], grado: { exposicion: clara ? 1.0 : 0.82, contraste: 0.4, saturacion: 0.98 } }); escena.add(persona.malla);
  const som = new THREE.Mesh(new THREE.PlaneGeometry(1.9, 2.7), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 u; void main(){ u=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 u; void main(){ gl_FragColor=vec4(.10,.07,.14,.30*pow(max(0.,1.-length(u)),1.5)); }' })); som.position.set((cab.x - VW / 2) / 1000 + 0.2, (VH / 2 - cab.y) / 1000 - 0.78, -1.0); som.renderOrder = 2; escena.add(som);
  const act = captions(e, base, escena, d.bloques, L.yC + (L.h ? 0.02 : 0.01)), T0 = d.clave.t; vestir(escena);
  return { ini: d.ini, fin: d.fin, plano: { escena, luces, apertura: 0.02, foco: -0.05, cam: t => ({ ...aCabeza(c.cabeza(t, 1.1), X(L.xP), Y(L.yP), claves(t, [[d.ini, S0 * 1.22], [d.ini + 0.5, S0 * 1.05], [d.fin, S0 * 0.98]], suave5), t, 0.8), fov: 26, yaw: mez(3, -2.4, suave((t - d.ini) / (d.fin - d.ini))), pitch: 1.2 }),
    act: t => { ponerEn(g, base, X(L.xG), P, -0.42); if (pl) { const kp = Math.min(1.4, X(an) / pl.ancho); if (!L.h) P = Y(L.yP) + 45 * kp; pl.grupo.scale.setScalar(kp); aparece(pl, t, T0, d.fin + 1, { blur: 20 }); pl.cada(l => poneBlur(l.u, l.u.blur.value, 300)); }
      letras.forEach((l, i) => { const q = t - T0 - i * 0.026, u = lim((q + 0.22) / 0.22), reb = q > 0 ? 0.05 * Math.abs(Math.sin(q * 19)) * Math.exp(-q * 13) : 0; l.visible = u > 0; l.position.y = (1 - u * u) * 0.9 + reb; l.rotation.z = (1 - u) * (i % 2 ? 0.22 : -0.22); }); act(t); void muelle; },
    post: t => ({ destello: 0.4 * Math.exp(-Math.max(0, t - d.ini) / 0.05), resplandor: clara ? 0.3 : 0.6, umbral: clara ? 1.08 : 0.95, vineta: clara ? 0.2 : 0.42, grano: 0.022 }) } };
};
