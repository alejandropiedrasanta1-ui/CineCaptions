// CineCaptions · By Cinema Productions
// montaje/estilo5_tomas.ts — Estilo 5, «cine publicitario»: la cursiva fina y la mayúscula monumental, un solo hilo (la hoja de papel con luz) y una noche
// que amanece a medida que el saber se reparte. Cada toma recibe sus datos (textos y tiempos) y devuelve su plano.
import * as THREE from 'three';
import { Estudio, Plano } from './motor';
import { Contexto, Trozo } from './Montaje';
import { azar, golpe, lim, mez, muelle, ruido, sale, saleExpo, suave, suave5 } from './curvas';
import { entorno } from './modelos';
import { aCabeza, capas, col, en, enPantalla, halo, medir, poner, Rotulo, v3 } from './estilo45_comun';
import { haz, hojas, libro, P5, polvo } from './estilo5_papel';

export const MAY = "Mont,'Arial Black','Yu Gothic UI','Segoe UI',sans-serif", CUR = "SerifI,Georgia,'Yu Mincho','Segoe UI',serif";                              // Montserrat Black y DM Serif Text Italic: las letras del Estilo 5
export type T5 = { texto: string; t: number };
// el color de la película: de la noche (k = 0) al amanecer (k = 1)
export const noche = (k = 0) => ({
  gradoF: { saturacion: mez(0.42, 0.72, k), contraste: mez(0.75, 0.4, k), canal: v3(mez(0.5, 1.02, k), mez(0.78, 0.92, k), mez(0.88, 0.9, k)), sombraC: mez(0.55, 0.12, k), tinteS: col(0, 0.012, 0.03) },
  gradoP: { saturacion: mez(0.86, 1.0, k), contraste: mez(0.55, 0.4, k), canal: v3(mez(0.96, 1.05, k), mez(0.9, 0.98, k), mez(0.92, 0.92, k)), sombraC: mez(0.35, 0.05, k), tinteS: col(0, 0.004, 0.012), tinteL: col(0.03, 0.012, -0.012) },
});
const estudioNoche = (c: Contexto) => entorno(c.r, { fondo: '#16303d', suelo: '#05090c', cajas: [{ dir: [-0.8, 0.7, 0.6], tam: [6, 8], color: '#ffe2c4', k: 3.2 }, { dir: [1, 0.2, 0.3], tam: [2, 9], color: '#9fd4ea', k: 3 }] });

// ————— 1 · la pregunta: la cursiva encendida tras la cabeza y un libro que se abre en sus manos y le ilumina la cara —————
export type D1 = { ini: number; fin: number; arriba: T5; grande: T5; clave: T5; pie: T5[]; abre: number };
export const pregunta = (c: Contexto, d: D1): Trozo => {
  const n = noche(0), { escena, persona } = capas(c, { z: -2.0, borroso: 20, exF: 0.26, exP: 0.9, bano: 0.22, ...n, luces: [{ dir: [0, 1], color: '#ffe9d2', fuerza: 0.7 }, { dir: [0, -1], color: P5.luz, fuerza: 0.6 }] });
  escena.environment = estudioNoche(c); const luces = new Estudio({ dir: [-0.4, 0.9, 0.7], tam: 0.5, llave: 0.5, color: '#ffe6cc', cielo: 0.35, arriba: '#9cc6d8', abajo: '#ffb27a', centro: [0, 0, 0.2], radio: 0.7, mapa: 1024 }); escena.add(luces.grupo);
  const cab = c.cabeza(d.ini + 1.2, 1), S = 1.36, base = aCabeza(cab, 540, 640, S, 0, 0);
  const G1 = new Rotulo(d.grande.texto, { fuente: CUR, tam: 250, orden: 40, aprieta: -6 }), kg = 880 / G1.ancho; poner(G1.grupo, base, 540, 640, -0.42, kg); escena.add(G1.grupo);
  const A1 = new Rotulo(d.arriba.texto, { fuente: CUR, tam: 118, orden: 41, aprieta: -2 }); poner(A1.grupo, base, 246, 474, -0.36); escena.add(A1.grupo);
  const hh = halo('#ffcf9a', 1500, 30, 2.6, 1.2); poner(hh.malla, base, 540, 600, -0.6); escena.add(hh.malla);
  // el libro, delante de las manos, con su haz y su polvo
  const L = libro({ ancho: 0.195, alto: 0.275 }), gl = new THREE.Group(); gl.add(L.grupo); escena.add(gl); const hz = haz(0.95, 1.0, P5.luz, 60); hz.malla.position.set(0, 0.42, -0.30); gl.add(hz.malla);
  const HV = 9, sueltas = hojas(HV, { w: 0.085, h: 0.12, rizo: 0.9, pasa: 0.25, variantes: 3 }); escena.add(sueltas.grupo); const po = polvo(46, [0.7, 0.9, 0.7], '#ffdcb0', 0.0026, 3, 131); gl.add(po.malla); po.malla.position.y = 0.3;
  const luzL = halo(P5.luz, 900, 117, 2.4); escena.add(luzL.malla);
  // la mayúscula (la palabra clave), al pie, y la «?» enorme y borrosa delante del todo
  const B = bloque({ antes: [], grande: d.clave, despues: d.pie }, { ancho: 880, cur: 92 }); poner(B.grupo, base, 540, 1452, 0.02); escena.add(B.grupo);
  const Q = new Rotulo('?', { fuente: CUR, tam: 1150, orden: 220, profundo: false }); escena.add(Q.grupo);
  const cam = (t: number) => { const k = (t - d.ini) / (d.fin - d.ini), s = S * mez(0.985, 1.05, suave(k)) * (1 + 0.5 * Math.pow(lim((t - d.fin + 0.2) / 0.2), 3)); return aCabeza(cab, 540, mez(640, 628, k), s, t, 1, { yaw: mez(-1.6, 1.4, k), pitch: 1.5 }); };
  en('V3', G1.grupo, A1.grupo); en('V2', hh.malla, hz.malla); en('V5', L.grupo, po.malla, sueltas.grupo, luzL.malla); en('V6', B.grupo, Q.grupo);
  const plano: Plano = { escena, cam, luces, apertura: 0.026, foco: 0.0, obturador: 0.5,
    act: t => {
      const ab = lim(suave5(lim((t - d.abre + 0.12) / 0.55)) + 0.12), x = t - d.ini;
      G1.set({ opac: 1, gana: 1.12 + 0.5 * Math.exp(-x / 0.12), barrido: mez(-0.2, 1.3, (x - 0.1) / 0.9) }); G1.u.luzB.value.setRGB(0.7, 0.45, 0.25);
      A1.set({ opac: 1, gana: 1.05 }); hh.u.k.value = 0.07;
      const p = enPantalla(base, 540, mez(1362, 1210, muelle(t - d.abre + 0.10, 0.8, 8)), 0.2); gl.position.set(p.x, p.y + 0.006 * Math.sin(t * 2.1), 0.2); gl.rotation.set(0.62 + 0.05 * Math.sin(t * 1.3), 0.16 + 0.05 * Math.sin(t * 0.9), -0.03);
      L.abrir(mez(0.78 + 0.05 * Math.sin(t * 3), 0.02 + 0.015 * Math.sin(t * 2), muelle(t - d.abre + 0.10, 0.62, 9)));
      // al abrirse suelta unas hojas que suben por los lados (nunca por delante de la cara)
      sueltas.pon((i, v) => { const u = lim((t - d.abre - 0.05 - i * 0.075) / 1.7), e = sale(u, 2), l = i % 2 ? 1 : -1; v.s = u <= 0 ? 0 : lim(u * 9) * (0.8 + 0.4 * azar(i * 3)); v.p.set(gl.position.x + l * (0.03 + (0.22 + 0.13 * azar(i * 5)) * Math.min(1, e * 1.5)), gl.position.y + 0.04 + (0.55 + 0.35 * azar(i * 7)) * e, 0.2 + (azar(i * 11) - 0.25) * 0.5 * e); v.r.set(-1.1 + 3.2 * e * (azar(i) + 0.3), l * (0.4 + 2.2 * e), 2 * e * (azar(i * 2) - 0.5)); }); L.brillo(0.03 + 0.30 * ab); hz.u.k.value = 1.25 * ab; hz.u.t.value = t; po.act(t, 0.09); (po.malla.material as THREE.MeshBasicMaterial).opacity = 0.25 + 0.7 * ab;
      luzL.malla.position.set(p.x, p.y + 0.05, 0.05); luzL.u.k.value = 0.20 * ab;
      persona.u.exposicion.value = mez(0.72, 1.12, ab); persona.u.volumen.value.set(0, -1, 0.5 * ab); persona.luces([{ dir: [0, 1], color: '#ffe0c0', fuerza: 0.75 }, { dir: [0, -1], color: P5.luz, fuerza: 2.4 * ab }]);
      B.act(t);
      { const r = suave5(lim((t - d.clave.t + 0.25) / 0.5)); poner(Q.grupo, base, 868 + x * 16 + 110 * r, 1850 - x * 20 + 190 * r, 0.95, 0.72); } Q.grupo.rotation.z = -0.16 - x * 0.02; Q.set({ opac: 0.92, gana: 0.85, blur: 26 });
    },
    post: t => ({ resplandor: 0.55, umbral: 0.96, vineta: 0.75, grano: 0.024, croma: 0.008, tinte: '#fff6ec', destello: 0.10 * Math.exp(-(t - d.ini) / 0.05) + 1.3 * Math.pow(lim((t - d.fin + 0.1) / 0.1), 2) }) };
  return { ini: d.ini, fin: d.fin, plano };
};

// ————— 2 · el nombre: el letrero de verdad de la fachada se apaga y se enciende letra a letra con el suyo —————
export type D2 = { ini: number; fin: number; previo: T5; nombre: T5; lugar: T5; panel: (t: number) => [number, number][] };
export const letrero = (c: Contexto, d: D2): Trozo => {
  const n = noche(0.22), { escena, persona, fondo } = capas(c, { z: -1.2, borroso: 3.2, exF: 0.40, exP: 1.0, bano: 0.22, ...n, luces: [{ dir: [-0.3, 1], color: '#fff0de', fuerza: 1.5 }, { dir: [1, 0.2], color: '#7fc4de', fuerza: 0.5 }] });
  void fondo; const kz = (3.85 + 1.2) / 3.85, zP = -1.19;
  // el tablero: tapa lo impreso con un panel oscuro del mismo tamaño y perspectiva (4 esquinas que siguen a la cámara)
  const RW = 1000, RH = 330, ANL = 812, cv = document.createElement('canvas'); cv.width = 1600; cv.height = 528; const x = cv.getContext('2d')!, e = 1.6; const gr = x.createLinearGradient(0, 0, 0, 528); gr.addColorStop(0, '#0f2c39'); gr.addColorStop(0.5, '#123644'); gr.addColorStop(1, '#0b222d'); x.fillStyle = gr; x.fillRect(0, 0, 1600, 528);
  x.fillStyle = 'rgba(255,255,255,.03)'; for (let i = 0; i < 400; i++) x.fillRect(azar(i) * 1600, azar(i + 9) * 528, 1 + azar(i * 3) * 60, 1);
  const lienzo = (f: (q: CanvasRenderingContext2D) => void) => { const k = document.createElement('canvas'); k.width = 1600; k.height = 528; f(k.getContext('2d')!); const t = new THREE.CanvasTexture(k); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };
  const tam = 250 * (ANL / medir(d.nombre.texto, MAY, 250, -4).ancho), cap = tam * 0.7, by = (RH + cap) / 2 + 2, letras = [...d.nombre.texto]; let px = (RW - ANL) / 2; const pos = letras.map(l => { const q = px; px += medir(l, MAY, tam).ancho - 4; return q; });
  const uL = { base: { value: null as THREE.Texture | null }, letra: { value: null as THREE.Texture | null }, glow: { value: null as THREE.Texture | null }, on: { value: new Array(6).fill(0) }, lim: { value: pos.map((q, i) => ((i < pos.length - 1 ? pos[i + 1] : px) ) / RW) }, luz: { value: new THREE.Color('#ffd9b0') } };
  const pinta = (q: CanvasRenderingContext2D, dx = 0, dy = 0) => { q.scale(e, e); q.font = `${tam}px ${MAY}`; q.fillStyle = '#fff'; letras.forEach((l, i) => q.fillText(l, pos[i] + dx, by + dy)); };
  uL.base.value = lienzo(q => { q.drawImage(cv, 0, 0); q.save(); q.filter = `blur(${6 * e}px)`; q.globalAlpha = 0.6; q.save(); pinta(q, 6, 12); q.restore(); q.restore(); q.globalCompositeOperation = 'source-over'; });
  // sombra de las letras sobre el tablero
  uL.base.value = lienzo(q => { q.drawImage(cv, 0, 0); const s = document.createElement('canvas'); s.width = 1600; s.height = 528; const w = s.getContext('2d')!; w.filter = `blur(${7 * e}px)`; pinta(w, 7, 13); w.setTransform(1, 0, 0, 1, 0, 0); w.filter = 'none'; w.globalCompositeOperation = 'source-in'; w.fillStyle = '#020709'; w.fillRect(0, 0, 1600, 528); q.globalAlpha = 0.85; q.drawImage(s, 0, 0); });
  // letra corpórea: canto (varias copias desplazadas) y cara; en R la cara, en G el canto
  uL.letra.value = lienzo(q => { const w = document.createElement('canvas'); w.width = 1600; w.height = 528; const a = w.getContext('2d')!; for (let k = 9; k >= 1; k--) { a.save(); pinta(a, k * 0.75, k * 1.15); a.restore(); } a.globalCompositeOperation = 'source-in'; a.fillStyle = '#00ff00'; a.fillRect(0, 0, 1600, 528); q.fillStyle = '#000'; q.fillRect(0, 0, 1600, 528); q.drawImage(w, 0, 0); const b = document.createElement('canvas'); b.width = 1600; b.height = 528; const z = b.getContext('2d')!; pinta(z); z.setTransform(1, 0, 0, 1, 0, 0); z.globalCompositeOperation = 'source-in'; z.fillStyle = '#ff0000'; z.fillRect(0, 0, 1600, 528); q.drawImage(b, 0, 0); }); (uL.letra.value as THREE.Texture).colorSpace = THREE.NoColorSpace;
  uL.glow.value = lienzo(q => { q.fillStyle = '#000'; q.fillRect(0, 0, 1600, 528); for (const [b, a] of [[8, 0.9], [22, 0.8], [60, 0.8]]) { q.save(); q.filter = `blur(${b * e}px)`; q.globalAlpha = a; q.globalCompositeOperation = 'lighter'; pinta(q, 2, 4); q.restore(); } }); (uL.glow.value as THREE.Texture).colorSpace = THREE.NoColorSpace;
  const gp = new THREE.PlaneGeometry(1, 1, 24, 8), uv0 = (gp.attributes.uv as THREE.BufferAttribute).clone();
  const panel = new THREE.Mesh(gp, new THREE.ShaderMaterial({ uniforms: uL, toneMapped: false, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec2 vUv; uniform sampler2D base, letra, glow; uniform float on[6], lim[6]; uniform vec3 luz;
    void main(){ float a = 0., g = 0.; for (int i=5;i>=0;i--){ if (vUv.x < lim[i]) a = on[i]; float c = i==0 ? lim[0]*.5 : (lim[i-1]+lim[i])*.5; g += on[i]*exp(-pow((vUv.x-c)/.11,2.)); } g = min(g, 1.6);
      vec3 b = texture2D(base, vUv).rgb*.42; vec3 L = texture2D(letra, vUv).rgb; float gl = texture2D(glow, vUv).g;
      vec3 c = b*(.5 + g*1.1*luz) + luz*gl*g*.42; c = mix(c, vec3(.045,.06,.07)+luz*a*.35, L.g*(1.-L.r)); vec3 cara = mix(vec3(.075,.095,.105), vec3(1.)*(1.55+.25*vUv.y), min(a,1.)) + luz*max(0.,a-1.)*2.; c = mix(c, cara, L.r); gl_FragColor = vec4(c,1.); }` }));
  panel.renderOrder = 10; panel.frustumCulled = false; (panel.material as THREE.Material).depthTest = false; (panel.material as THREE.Material).transparent = true; escena.add(panel);
  const homografia = (q: [number, number][]) => { // cuadrado unidad → 4 esquinas (arriba-izq, arriba-der, abajo-der, abajo-izq)
    const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q, dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3, dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3, D = dx1 * dy2 - dx2 * dy1, g = (dx3 * dy2 - dx2 * dy3) / D, h = (dx1 * dy3 - dx3 * dy1) / D;
    return (u: number, v: number) => { const w = g * u + h * v + 1; return [((x1 - x0 + g * x1) * u + (x3 - x0 + h * x3) * v + x0) / w, ((y1 - y0 + g * y1) * u + (y3 - y0 + h * y3) * v + y0) / w]; }; };
  const cab = c.cabeza(d.ini + 1.1, 1.2), S0 = 1.0;
  const P1 = new Rotulo(d.previo.texto, { fuente: CUR, tam: 104, orden: 150, sombra: 0.7, profundo: false }), L1 = new Rotulo(d.lugar.texto, { fuente: CUR, tam: 122, orden: 150, sombra: 0.7, profundo: false }); escena.add(P1.grupo, L1.grupo);
  const cam = (t: number) => { const k = (t - d.ini) / (d.fin - d.ini), s = S0 * mez(1.12, 1.01, sale(k, 3)) * (1 + 0.035 * k); return { cx: 540 + ruido(t * 0.5, 1) * 4, cy: mez(800, 850, sale(k, 3)) + ruido(t * 0.5, 2) * 4, s, giro: ruido(t * 0.4, 3) * 0.2, yaw: mez(1.4, -1.0, k) }; };
  en('V3', panel); en('V6', P1.grupo, L1.grupo);
  const plano: Plano = { escena, cam, apertura: 0.012, foco: -0.35,
    cuadro: t => { const H = homografia(d.panel(t)), p = gp.attributes.position as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) { const [X, Y] = H(uv0.getX(i), 1 - uv0.getY(i)); p.setXYZ(i, ((X - 540) / 1000) * kz, ((960 - Y) / 1000) * kz, zP); } p.needsUpdate = true; },
    act: t => {
      letras.forEach((_, i) => { const u = t - d.nombre.t - i * 0.05; uL.on.value[i] = u <= 0 ? 0 : (u < 0.05 ? 0.7 : u < 0.09 ? 0.15 : 1) + 0.9 * Math.exp(-Math.max(0, u - 0.09) / 0.14) * (u > 0.09 ? 1 : 0); });
      const on = uL.on.value.reduce((a: number, b: number) => a + Math.min(1, b), 0) / 6; persona.luces([{ dir: [-0.2, 1], color: '#ffe3c4', fuerza: 0.5 + 1.9 * on }, { dir: [1, 0.2], color: '#7fc4de', fuerza: 0.5 }]);
      const q = cam(t); poner(P1.grupo, q, 100 + P1.ancho / 2, 306, -0.2); poner(L1.grupo, q, 1006 - L1.ancho / 2, 1444, 0.05); P1.vive(t, d.previo.t); L1.vive(t, d.lugar.t);
    },
    post: t => ({ resplandor: 0.75, umbral: 0.95, vineta: 0.62, grano: 0.022, croma: 0.01, tinte: '#fff8f0', destello: 1.3 * Math.exp(-(t - d.ini) / 0.05) }) };
  return { ini: d.ini, fin: d.fin, plano };
};

// ————— bloque de caption del estilo: la mayúscula llena el ancho y la cursiva la muerde por arriba y por abajo, palabra a palabra —————
export type B5 = { antes: T5[]; grande: T5; despues: T5[] };
export const bloque = (d: B5, o: { ancho?: number; cap?: number; cur?: number; orden?: number; color?: string; colorCur?: string; sombra?: number; brillo?: number; hueco?: number; sube?: number; velo?: number } = {}) => {
  const W = o.ancho ?? 940, w0 = medir(d.grande.texto, MAY, 100, -2).ancho, tam = Math.min((W / w0) * 100, (o.cap ?? 210) / 0.7), cap = tam * 0.7, g = new THREE.Group(), an = (w0 * tam) / 100, cu0 = o.cur ?? Math.min(150, Math.max(84, cap * 0.92)), larga = Math.max(...[d.antes, d.despues].map(l => l.reduce((a, p) => a + medir(p.texto, CUR, cu0).ancho + cu0 * 0.23, 0))), cu = cu0 * Math.min(1, (o.ancho ?? 940) / Math.max(1, larga)), or = o.orden ?? 160, HU = o.hueco ?? cu * 0.055;
  const linea = (l: T5[], izq: boolean, y: number) => { const esp = cu * 0.23, ms = l.map(p => medir(p.texto, CUR, cu).ancho), tot = ms.reduce((a, b) => a + b + esp, -esp); let x = izq ? -Math.max(an, tot) / 2 + (tot > an ? 0 : an * 0.012) : Math.max(an, tot) / 2 - tot - (tot > an ? 0 : an * 0.012);
    return l.map((p, i) => { const q = { p, x: x + ms[i] / 2, y }; x += ms[i] + esp; return q; }); };
  const arr = linea(d.antes, true, cap + cu * (o.sube ?? 0.0)), aba = linea(d.despues, false, -cu * (cap < 125 ? 0.6 : 0.46)), mk = (l: typeof arr) => l.map(q => ({ texto: q.p.texto, fuente: CUR, tam: cu, x: q.x, y: q.y, hueco: HU }));
  const som = o.sombra ?? 0.8, OG = { fuente: MAY, tam, aprieta: (-2 * tam) / 100, orden: or, sombra: som, bisel: o.color ? 0 : 0.5, color: o.color, profundo: false };
  const G0 = new Rotulo(d.grande.texto, { ...OG, muerde: mk(arr) }), GS = d.despues.map((_, i) => { const r = new Rotulo(d.grande.texto, { ...OG, orden: or + 0.1, sombra: 0, muerde: [...mk(arr), ...mk(aba.slice(0, i + 1))] }); g.add(r.grupo); return r; }); g.add(G0.grupo);     // (cada palabra abre su hueco cuando se dice)
  // velo: una penumbra muy suave detrás del bloque (para cuando lo de atrás es claro)
  const uv = { k: { value: 0 } }; if (o.velo) { const m = new THREE.Mesh(new THREE.PlaneGeometry((an * 1.9) / 1000, ((cap + cu * 2) * 2.4) / 1000), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, toneMapped: false, uniforms: uv, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 vUv; uniform float k; void main(){ float r=length(vUv-.5)*2.; gl_FragColor=vec4(.008,.03,.042,k*pow(max(0.,1.-r),1.1)); }' })); m.position.set(0, cap * 0.75 / 1000, -0.002); m.renderOrder = or - 2; g.add(m); }
  const cur = [...arr, ...aba].map(q => { const r = new Rotulo(q.p.texto, { fuente: CUR, tam: cu, orden: or + 1, sombra: som, color: o.colorCur || o.color, profundo: false }); r.grupo.position.set(q.x / 1000, q.y / 1000, 0.001); g.add(r.grupo); return { r, t: q.p.t }; });
  return { grupo: g, cap, cu, tam, act: (t: number, fin = 1e9) => { const ks = d.despues.map(p => suave(lim((t - p.t) / 0.12))); const e = G0.vive(t, d.grande.t, fin, { blur: 24, ent: 0.18 }); G0.u.gana.value = 1 + (o.brillo ?? 0.7) * golpe(t - d.grande.t, 0.05, 0.18); GS.forEach((r, i) => r.set({ opac: e * ks[i] * (1 - (ks[i + 1] ?? 0)), blur: G0.u.blur.value as number, gana: G0.u.gana.value as number })); if (ks.length) G0.u.opac.value = e * (1 - ks[0]); cur.forEach(c => c.r.vive(t, c.t, fin)); if (o.velo) { const t0 = Math.min(d.grande.t, d.antes[0]?.t ?? 1e9); uv.k.value = o.velo * suave(lim((t - t0 + 0.1) / 0.3)) * (1 - suave(lim((t - fin) / 0.15))); } return e; } };
};
