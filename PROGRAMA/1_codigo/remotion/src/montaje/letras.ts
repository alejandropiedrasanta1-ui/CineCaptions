// CineCaptions · By Cinema Productions
// montaje/letras.ts — la letra del montaje PRO: palabras letra a letra en el espacio 3D, con su relleno, su brillo real (luz > 1), su desenfoque óptico
// y el encendido «como una brasa»; en línea o en arco. Fuente, tamaño, relleno y colores por parámetro.
import * as THREE from 'three';
import { Cam, G, U, VH, VW } from './motor';
import { lim, suave } from './curvas';

export type Relleno = string | [number, string][];                    // un color o un degradado de arriba abajo
export type OpLetra = { fuente: string; tam: number; peso?: string; relleno?: Relleno; estira?: number; aprieta?: number; trama?: string; sombra?: number; sombraCol?: string; gana?: number; orden?: number;
                        luz?: boolean; profundo?: boolean };
const VS = () => `varying vec2 vUv; uniform vec2 toma, res; uniform float blur; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); gl_Position.xy += toma*blur*2./res*(res.x/${VW}.)*gl_Position.w; }`;
const FS = `varying vec2 vUv; uniform sampler2D map; uniform float opac, gana, brasa, lod, barrido, anchoB; uniform vec3 plano, caliente, tinte;
void main(){ vec4 c = textureLod(map, vUv, lod); if (c.a*opac < .003) discard; vec3 v = c.rgb/max(c.a,1e-3);
  v = mix(v/12.92, pow((v+.055)/1.055, vec3(2.4)), step(.04045, v))*tinte;
  vec3 h = mix(plano, caliente, smoothstep(.0,.55,brasa)); v = mix(h, v*gana, smoothstep(.45,1.,brasa));       // rojo plano → incandescente → su relleno
  if (barrido > -1.) v += v*3.*exp(-pow((vUv.x-barrido)/anchoB,2.));
  gl_FragColor = vec4(v, c.a*opac); }`;

export type Letra = { malla: THREE.Mesh; u: Record<string, THREE.IUniform>; x: number; ancho: number; ch: string };
let medidor: CanvasRenderingContext2D | null = null;
const fuenteDe = (o: OpLetra) => `${o.peso ? o.peso + ' ' : ''}${o.tam}px "${o.fuente}"`;

export class Palabra {
  grupo = new THREE.Group(); letras: Letra[] = []; ancho = 0; alto = 0; sombra?: THREE.Mesh; sombraU?: Record<string, THREE.IUniform>; sombraOp = 1;
  constructor(public texto: string, public o: OpLetra) {
    const m = (medidor = medidor || document.createElement('canvas').getContext('2d')!), f = fuenteDe(o), ap = o.aprieta || 0;
    m.font = f; const chs = [...texto], pos: number[] = []; let x = 0;
    chs.forEach((c, i) => { const hasta = m.measureText(chs.slice(0, i + 1).join('')).width; pos.push(hasta - m.measureText(c).width + ap * i); x = hasta + ap * i; });
    this.ancho = x; const me = m.measureText('ÁHgpy'), sube = me.actualBoundingBoxAscent * 1.12, baja = me.actualBoundingBoxDescent * 1.12; this.alto = m.measureText('H').actualBoundingBoxAscent * (o.estira || 1);
    const pad = o.tam * 0.22, an = chs.map(c => m.measureText(c).width), cel: number[] = []; let tot = 0; an.forEach(w => { cel.push(tot); tot += w + pad * 2; });
    const q = Math.min(3, Math.max(0.4, Math.min(8000 / tot, o.tam < 90 ? 3 : o.tam > 420 ? 1.2 : 2))), cv = document.createElement('canvas'), est = o.estira || 1;
    cv.width = Math.ceil(tot * q); cv.height = Math.ceil((sube + baja + pad * 2) * q);
    const c = cv.getContext('2d')!; c.scale(q, q); c.font = f; c.textBaseline = 'alphabetic';
    const y0 = pad + sube, capAlt = m.measureText('H').actualBoundingBoxAscent;
    let rel: string | CanvasGradient = '#fff';
    if (Array.isArray(o.relleno)) { const g = c.createLinearGradient(0, y0 - capAlt * 1.04, 0, y0 + capAlt * 0.04); o.relleno.forEach(([p, k]) => g.addColorStop(p, k)); rel = g; } else if (o.relleno) rel = o.relleno;
    c.fillStyle = rel; chs.forEach((ch, i) => c.fillText(ch, cel[i] + pad, y0));      // (cada letra en su celda: los remates no se cortan)
    if (o.trama) { c.globalCompositeOperation = 'source-atop'; c.fillStyle = o.trama; const p = o.tam / 34; for (let yy = 0; yy < cv.height / q; yy += p * 1.7) for (let xx = 0; xx < cv.width / q; xx += p * 1.7) { c.beginPath(); c.arc(xx, yy, p * 0.32, 0, 7); c.fill(); } }
    const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.NoColorSpace; tx.premultiplyAlpha = true; tx.generateMipmaps = true; tx.minFilter = THREE.LinearMipmapLinearFilter; tx.anisotropy = 8; tx.needsUpdate = true;
    const W = tot, H = cv.height / q, ord = o.orden ?? 50;
    const mat = (t: THREE.Texture) => { const u: Record<string, THREE.IUniform> = { map: { value: t }, toma: G.toma, res: G.res, opac: { value: 1 }, gana: { value: o.gana ?? 1 }, brasa: { value: 1 }, blur: { value: 0 }, lod: { value: 0 },
      plano: { value: new THREE.Color('#B3126E') }, caliente: { value: new THREE.Color('#FF6AD8').multiplyScalar(2.2) }, tinte: { value: new THREE.Color(1, 1, 1) }, barrido: { value: -9 }, anchoB: { value: 0.08 } };
      return { u, m: new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS(), fragmentShader: FS, transparent: true, depthWrite: false, depthTest: o.profundo !== false, toneMapped: false, side: THREE.DoubleSide }) }; };
    if (o.sombra) {                                                       // sombra muy difusa (se lee sobre cualquier fondo)
      const s = document.createElement('canvas'), k = 0.35, mg = o.tam * 0.9, SW = x + pad * 2; s.width = Math.ceil((SW + mg * 2) * k); s.height = Math.ceil((H + mg * 2) * k); const d = s.getContext('2d')!;
      d.filter = `blur(${o.tam * 0.16 * k}px)`; d.scale(k, k); d.font = f; d.fillStyle = o.sombraCol || '#0A0516'; chs.forEach((ch, i) => { d.fillText(ch, mg + pad + pos[i], mg + y0); d.fillText(ch, mg + pad + pos[i], mg + y0 + o.tam * 0.05); });
      const t = new THREE.CanvasTexture(s); t.colorSpace = THREE.NoColorSpace; t.premultiplyAlpha = true; t.needsUpdate = true; const g = mat(t); g.u.gana.value = 1;
      this.sombra = new THREE.Mesh(new THREE.PlaneGeometry((SW + mg * 2) / U, ((H + mg * 2) * est) / U), g.m); this.sombra.renderOrder = ord - 0.5; this.sombraU = g.u; this.sombraOp = o.sombra;
      this.sombra.position.set(0, ((y0 - H / 2) * est) / U, -0.0004); this.grupo.add(this.sombra);
    }
    chs.forEach((ch, i) => {
      if (ch === ' ') return;
      const w = an[i], wc = w + pad * 2, ge = new THREE.PlaneGeometry(wc / U, (H * est) / U), uv = ge.attributes.uv as THREE.BufferAttribute;
      for (let v = 0; v < 4; v++) uv.setX(v, (cel[i] + (uv.getX(v) < 0.5 ? 0 : wc)) / W);
      const g = mat(tx), me2 = new THREE.Mesh(ge, g.m); me2.renderOrder = ord + i * 0.001; const px = (pos[i] + w / 2 - x / 2) / U; me2.position.set(px, ((y0 - H / 2) * est) / U, 0); this.grupo.add(me2);
      this.letras.push({ malla: me2, u: g.u, x: px, ancho: w / U, ch });
    });
  }
  // y = 0 es la línea base; la palabra queda centrada en x
  cada(f: (l: Letra, i: number, n: number) => void) { this.letras.forEach((l, i) => f(l, i, this.letras.length)); }
  set(v: { opac?: number; blur?: number; gana?: number; brasa?: number; barrido?: number }) {
    for (const l of this.letras) { if (v.opac !== undefined) l.u.opac.value = v.opac; if (v.blur !== undefined) poneBlur(l.u, v.blur, this.o.tam); if (v.gana !== undefined) l.u.gana.value = v.gana; if (v.brasa !== undefined) l.u.brasa.value = v.brasa; if (v.barrido !== undefined) l.u.barrido.value = v.barrido; }
    if (this.sombraU && v.opac !== undefined) this.sombraU.opac.value = v.opac * this.sombraOp;
    this.grupo.visible = v.opac === undefined ? this.grupo.visible : v.opac > 0.002;
  }
  colores(plano: THREE.ColorRepresentation, caliente: THREE.ColorRepresentation, k = 2.2) { for (const l of this.letras) { l.u.plano.value.set(plano); l.u.caliente.value.set(caliente).multiplyScalar(k); } return this; }
}
export const poneBlur = (u: Record<string, THREE.IUniform>, b: number, tam = 100) => { u.blur.value = b; u.lod.value = b > 2 ? Math.min(6, Math.log2(b * (tam < 90 ? 3 : 2) * 0.34)) : 0; if (u.lod.value < 0) u.lod.value = 0; };

// dónde está, a la profundidad z, el punto (sx, sy) de la pantalla de 1080×1920 vista con la cámara `c` (sin giros) y cuánto mide ahí un px
export const enPantalla = (c: Cam, sx: number, sy: number, z = 0) => {
  const tan = Math.tan(((c.fov || 28) * Math.PI) / 360), d = VH / U / 2 / c.s / tan, px = ((d - z) * 2 * tan) / VH;
  return { x: (c.cx - VW / 2) / U + (sx - VW / 2) * px, y: (VH / 2 - c.cy) / U + (VH / 2 - sy) * px, z, k: px * U };
};
export const ponerEn = (o: THREE.Object3D, c: Cam, sx: number, sy: number, z = 0, k = 1) => { const p = enPantalla(c, sx, sy, z); o.position.set(p.x, p.y, p.z); o.scale.setScalar(p.k * k); return o; };

// caption sobrio de la referencia: aparece SIN moverse en 4–5 cuadros (del desenfoque a nítida) y sale en 3
export const aparece = (p: Palabra, t: number, ini: number, fin: number, o: { ent?: number; sal?: number; blur?: number; gana?: number } = {}) => {
  const e = suave(lim((t - ini) / (o.ent ?? 0.16))), s = suave(lim((t - fin) / (o.sal ?? 0.1)));
  p.set({ opac: e * (1 - s), blur: (1 - e) * (o.blur ?? 12) + s * (o.blur ?? 12) * 0.7 });
  return e * (1 - s);
};
// el título se enciende como una brasa (rojo plano → incandescente → su relleno) y se apaga
export const enciende = (p: Palabra, t: number, ini: number, fin: number, o: { ent?: number; gana?: number; pico?: number; porLetra?: number; blur?: number; sal?: number } = {}) => {
  const n = p.letras.length, d = o.ent ?? 0.2; let mx = 0;
  p.cada((l, i) => { const ti = t - ini - (o.porLetra || 0) * i, e = lim(ti / d), s = suave(lim((t - fin - (o.porLetra || 0) * 0.5 * (n - i)) / (o.sal ?? 0.12)));
    l.u.brasa.value = e; l.u.opac.value = lim(ti / 0.05) * (1 - s); l.u.gana.value = (o.gana ?? 1.15) + (o.pico ?? 1.6) * Math.exp(-Math.max(0, ti - d * 0.6) / 0.13); poneBlur(l.u, s * 14 + (1 - suave(lim(ti / (d * 0.8)))) * (o.blur ?? 8), p.o.tam); mx = Math.max(mx, l.u.opac.value); });
  if (p.sombraU) p.sombraU.opac.value = mx * p.sombraOp * lim((t - ini) / d); p.grupo.visible = mx > 0.002; return mx;
};
// las letras sobre un arco de radio r (px) con el centro en el origen del grupo: `giro` lo hace correr por el arco
export const enArco = (p: Palabra, r: number, giro = 0) => { p.cada(l => { const a = l.x * U / r + giro; l.malla.position.x = (r / U) * Math.sin(a); l.malla.position.y = (r / U) * Math.cos(a) + BASE_ARCO(p, l, a).y; l.malla.position.x += BASE_ARCO(p, l, a).x; l.malla.rotation.z = -a; }); };
const BASE_ARCO = (p: Palabra, l: Letra, a: number) => { const h = (l.malla.userData.dy ??= l.malla.position.y) as number; return { x: h * Math.sin(a), y: h * Math.cos(a) }; };
