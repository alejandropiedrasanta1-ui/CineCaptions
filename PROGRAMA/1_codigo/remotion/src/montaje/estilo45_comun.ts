// CineCaptions · By Cinema Productions
// montaje/estilo45_comun.ts — lo que comparten los montajes de los Estilos 4 y 5: la persona en capas, la cámara y los rótulos (palabras sueltas o
// muchas en un bloque, con el «mordisco» de una línea sobre otra). Encima de motor.ts, persona.ts y curvas.ts.
import * as THREE from 'three';
import { Cam, G, U, VH, VW } from './motor';
import { Fondo, Grado, Luz2D, Persona } from './persona';
import { Contexto } from './Montaje';
import { lim, ruido, suave } from './curvas';
import { TALLA, VISTA } from './planos/comunes';

export type GradoP = Partial<Record<keyof Grado, unknown>>;
export const col = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
export const v3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

// a qué pista del proyecto editable va cada cosa (V2 fondos · V3 palabras de detrás · V4 persona · V5 objetos y 3D · V6 textos · HO = hojas: V3 las de detrás, V5 las de delante)
export type Pista = 'V2' | 'V3' | 'V4' | 'V5' | 'V6' | 'HO';
export const en = (p: Pista, ...o: THREE.Object3D[]) => o.forEach(x => { x.userData.capa = p; });

// cámara que deja la coronilla en (X, Y) de la pantalla a escala s
// (en el montaje automático se ajusta a lo grande que sale la cabeza en ESE vídeo y a la vista del plano; en el piloto, TALLA y VISTA valen 1)
export type CamCabeza = Cam & { barbilla?: number };
export const aCabeza = (cab: { x: number; y: number }, X: number, Y: number, s0: number, t = 0, vida = 1, extra: Partial<Cam> = {}): CamCabeza => { const s = Math.max(1, s0 * (TALLA.base / TALLA.cab)) * VISTA.zoom; Y -= VISTA.sube * VH; return {
  cx: cab.x + (VW / 2 - X) / s + ruido(t * 0.55, 1) * 4 * vida, cy: Math.min(cab.y + (VH / 2 - Y) / s + ruido(t * 0.5, 2) * 4 * vida, VH - VH / 2 / s), s, giro: ruido(t * 0.4, 3) * 0.2 * vida, barbilla: Y + TALLA.cab * VH * s, ...extra }; };
// punto (sx, sy) de la pantalla visto con la cámara `c` a la profundidad z, y cuánto mide allí 1 px de pantalla (en px del vídeo)
export const enPantalla = (c: Cam, sx: number, sy: number, z = 0) => {
  const tan = Math.tan(((c.fov || 28) * Math.PI) / 360), d = VH / U / 2 / c.s / tan, px = ((d - z) * 2 * tan) / VH;
  return { x: (c.cx - VW / 2) / U + (sx - VW / 2) * px, y: (VH / 2 - c.cy) / U + (VH / 2 - sy) * px, z, k: px * U };
};
export const poner = (o: THREE.Object3D, c: Cam, sx: number, sy: number, z = 0, escala = 1) => { const p = enPantalla(c, sx, sy, z); o.position.set(p.x, p.y, p.z); o.scale.setScalar(p.k * escala); return p; };

export const capas = (c: Contexto, o: { z?: number; borroso?: number; exF?: number; exP?: number; gradoP?: GradoP; gradoF?: GradoP; luces?: Luz2D[]; bano?: number; fondo?: string } = {}) => {
  const escena = new THREE.Scene(); escena.background = new THREE.Color(o.fondo || '#04080c');
  const fondo = new Fondo(c.tex.fondo, { z: o.z ?? -2.2, borroso: o.borroso ?? 6, grado: { exposicion: o.exF ?? 0.5, ...o.gradoF } });
  const persona = new Persona(c.tex.persona, { bano: o.bano ?? 0.4, luces: o.luces, grado: { exposicion: o.exP ?? 1, ...o.gradoP } });
  en('V2', fondo.malla); en('V4', persona.malla); escena.add(fondo.malla, persona.malla); return { escena, fondo, persona };
};

// ————— rótulo: texto en un plano, con sombreado propio (brillo real, desenfoque, barrido de luz, «mordisco» de otra línea) —————
const VS = `varying vec2 vUv; uniform vec2 toma, res; uniform float blur; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); gl_Position.xy += toma*blur*2./res*(res.x/${VW}.)*gl_Position.w; }`;
const FS = `varying vec2 vUv; uniform sampler2D map; uniform float opac, gana, barrido, anchoB, corte; uniform vec3 tinte, luzB; void main(){ vec4 c = texture2D(map, vUv); if (c.a*opac < .003 || vUv.x > corte) discard; vec3 v = c.rgb/max(c.a,1e-3);
  v = mix(v/12.92, pow((v+.055)/1.055, vec3(2.4)), step(.04045, v))*tinte*gana; v += luzB*exp(-pow((vUv.x-barrido)/anchoB,2.)); gl_FragColor = vec4(v, c.a*opac); }`;
export type OpRotulo = { fuente: string; tam: number; color?: string; degradado?: [number, string][]; aprieta?: number; sombra?: number; sombraCol?: string; orden?: number; muerde?: { texto: string; fuente: string; tam: number; x: number; y: number; hueco: number; aprieta?: number }[]; bisel?: number; profundo?: boolean };
let med: CanvasRenderingContext2D | null = null;
export const medir = (texto: string, fuente: string, tam: number, ap = 0) => { med = med || document.createElement('canvas').getContext('2d')!; med.font = `${tam}px ${fuente}`; (med as unknown as { letterSpacing: string }).letterSpacing = `${ap}px`; const m = med.measureText(texto); return { ancho: m.width - ap, sube: m.actualBoundingBoxAscent, baja: m.actualBoundingBoxDescent, izq: m.actualBoundingBoxLeft, der: m.actualBoundingBoxRight }; };
export class Rotulo {
  grupo = new THREE.Group(); malla: THREE.Mesh; u: Record<string, THREE.IUniform>; ancho: number; som?: Record<string, THREE.IUniform>; k = 1;
  // origen: centro en x, línea base en y = 0
  constructor(public texto: string, public o: OpRotulo) {
    const m = medir(texto, o.fuente, o.tam, o.aprieta || 0), pad = o.tam * 0.3, W = m.ancho + pad * 2, H = m.sube + m.baja + pad * 2, q = Math.min(2.2, Math.max(0.5, Math.min(4000 / W, 2))); this.ancho = m.ancho;
    const cv = document.createElement('canvas'); cv.width = Math.ceil(W * q); cv.height = Math.ceil(H * q); const c = cv.getContext('2d')! as CanvasRenderingContext2D & { letterSpacing: string }; c.scale(q, q); c.font = `${o.tam}px ${o.fuente}`; c.letterSpacing = `${o.aprieta || 0}px`; c.textBaseline = 'alphabetic';
    const y0 = pad + m.sube; if (o.degradado) { const g = c.createLinearGradient(0, y0 - m.sube, 0, y0); o.degradado.forEach(([p, k]) => g.addColorStop(p, k)); c.fillStyle = g; } else if (o.bisel) { const g = c.createLinearGradient(0, y0 - m.sube, 0, y0); g.addColorStop(0, '#ffffff'); g.addColorStop(0.5, '#ffffff'); g.addColorStop(1, `rgb(${Math.round(255 - 44 * o.bisel)},${Math.round(255 - 30 * o.bisel)},${Math.round(255 - 24 * o.bisel)})`); c.fillStyle = g; } else c.fillStyle = o.color || '#ffffff';
    c.fillText(texto, pad, y0);
    if (o.muerde) { c.globalCompositeOperation = 'destination-out'; c.lineJoin = 'round'; for (const x of o.muerde) { c.font = `${x.tam}px ${x.fuente}`; c.letterSpacing = `${x.aprieta || 0}px`; c.lineWidth = x.hueco * 2; const w = medir(x.texto, x.fuente, x.tam, x.aprieta || 0).ancho; const X = pad + m.ancho / 2 + x.x - w / 2, Y = y0 - x.y; c.strokeStyle = '#000'; c.strokeText(x.texto, X, Y); c.fillText(x.texto, X, Y); } }
    const tex = (cc: HTMLCanvasElement) => { const t = new THREE.CanvasTexture(cc); t.colorSpace = THREE.NoColorSpace; t.premultiplyAlpha = true; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8; return t; };
    const mat = (t: THREE.Texture) => { const u: Record<string, THREE.IUniform> = { map: { value: t }, toma: G.toma, res: G.res, blur: { value: 0 }, opac: { value: 1 }, gana: { value: 1 }, brasa: { value: 1 }, barrido: { value: -9 }, anchoB: { value: 0.07 }, corte: { value: 2 }, tinte: { value: new THREE.Color(1, 1, 1) }, luzB: { value: new THREE.Color(0, 0, 0) } };
      return { u, m: new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, depthTest: o.profundo !== false, toneMapped: false, side: THREE.DoubleSide }) }; };
    const g = mat(tex(cv)); this.u = g.u; this.malla = new THREE.Mesh(new THREE.PlaneGeometry(W / U, H / U), g.m); this.malla.position.y = (y0 - H / 2) / U; this.malla.renderOrder = o.orden ?? 50; this.grupo.add(this.malla);
    if (o.sombra) { const s = document.createElement('canvas'), k = 0.3, mg = o.tam * 0.8; s.width = Math.ceil((W + mg * 2) * k); s.height = Math.ceil((H + mg * 2) * k); const d = s.getContext('2d')!; d.filter = `blur(${o.tam * 0.14 * k}px)`; d.scale(k, k); const cc = document.createElement('canvas'); cc.width = cv.width; cc.height = cv.height; const e = cc.getContext('2d')!; e.drawImage(cv, 0, 0); e.globalCompositeOperation = 'source-in'; e.fillStyle = o.sombraCol || '#02070b'; e.fillRect(0, 0, cc.width, cc.height);
      d.drawImage(cc, mg, mg + o.tam * 0.03, W, H); d.drawImage(cc, mg, mg + o.tam * 0.06, W, H); const z = mat(tex(s)); this.som = z.u; const sm = new THREE.Mesh(new THREE.PlaneGeometry((W + mg * 2) / U, (H + mg * 2) / U), z.m); sm.position.set(0, (y0 - H / 2) / U, -0.0006); sm.renderOrder = (o.orden ?? 50) - 0.4; this.grupo.add(sm); }
    this.grupo.traverse(x => { x.frustumCulled = false; });
  }
  set(v: { opac?: number; blur?: number; gana?: number; barrido?: number }) { if (v.opac !== undefined) { this.u.opac.value = v.opac; if (this.som) this.som.opac.value = v.opac * (this.o.sombra || 0); this.grupo.visible = v.opac > 0.002; } if (v.blur !== undefined) this.u.blur.value = v.blur; if (v.gana !== undefined) this.u.gana.value = v.gana; if (v.barrido !== undefined) this.u.barrido.value = v.barrido; return this; }
  // aparece del desenfoque sin moverse y se va en 3 cuadros
  vive(t: number, ini: number, fin = 1e9, o: { ent?: number; sal?: number; blur?: number } = {}) { const e = suave(lim((t - ini) / (o.ent ?? 0.17))), s = suave(lim((t - fin) / (o.sal ?? 0.1))); this.set({ opac: e * (1 - s), blur: (1 - e) * (o.blur ?? 16) + s * 12 }); return e * (1 - s); }
}
// un halo de luz aditivo (lado en px)
export const halo = (color: THREE.ColorRepresentation, lado: number, orden: number, dura = 2.2, estira = 1) => {
  const u = { c: { value: new THREE.Color(color) }, k: { value: 1 }, d: { value: dura } }, m = new THREE.Mesh(new THREE.PlaneGeometry((lado / U) * estira, lado / U), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, toneMapped: false, uniforms: u,
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 vUv; uniform vec3 c; uniform float k,d; void main(){ float r=length(vUv-.5)*2.; gl_FragColor=vec4(c*pow(max(0.,1.-r),d)*k,1.); }' }));
  m.renderOrder = orden; m.frustumCulled = false; return { malla: m, u };
};
