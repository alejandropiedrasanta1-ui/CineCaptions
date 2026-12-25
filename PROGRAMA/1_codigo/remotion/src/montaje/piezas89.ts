// CineCaptions · By Cinema Productions
// montaje/piezas89.ts — las piezas 3D de los Estilos 8 y 9 (geometría pura; el material lo pone cada estilo). Medidas en metros.
import * as THREE from 'three';
import { mergeGeometries, toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Font } from 'three/examples/jsm/loaders/FontLoader.js';

export type Mat = THREE.Material;
export const suave = (x: number) => { x = Math.min(1, Math.max(0, x)); return x * x * x * (x * (x * 6 - 15) + 10); };
export const llega = (x: number) => { x = Math.min(1, Math.max(0, x)); return 1 - (1 - x) ** 4; };                       // entra rápido y se posa
export const entre = (t: number, a: number, b: number) => Math.min(1, Math.max(0, (t - a) / (b - a)));
export const malla = (g: THREE.BufferGeometry, m: Mat, p: [number, number, number] = [0, 0, 0]) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = true; x.position.set(...p); return x; };
export const grupo = (...h: THREE.Object3D[]) => { const g = new THREE.Group(); g.add(...h); return g; };
const V2 = (a: number[][]) => a.map(([x, y]) => new THREE.Vector2(x, y));

// torno: perfil [radio, alto] pasado por una curva suave
export const torno = (perfil: number[][], seg = 72, pasos = 90) => new THREE.LatheGeometry(new THREE.SplineCurve(V2(perfil)).getPoints(pasos).map((p) => new THREE.Vector2(Math.max(0.0001, p.x), p.y)), seg);
export const tornoRecto = (perfil: number[][], seg = 72) => toCreasedNormals(new THREE.LatheGeometry(V2(perfil).map((p) => new THREE.Vector2(Math.max(0.0001, p.x), p.y)), seg), 0.6);
// caja con cantos redondeados (extruida con bisel)
export const losa = (w: number, h: number, d: number, r = 0.01, b = 0.006, seg = 5) => {
  const s = new THREE.Shape(), x = w / 2 - b, y = h / 2 - b; r = Math.min(r, x, y);
  s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.absarc(x - r, -y + r, r, -Math.PI / 2, 0, false); s.lineTo(x, y - r); s.absarc(x - r, y - r, r, 0, Math.PI / 2, false); s.lineTo(-x + r, y); s.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI, false); s.lineTo(-x, -y + r); s.absarc(-x + r, -y + r, r, Math.PI, Math.PI * 1.5, false);
  return extruye(s, d, b, seg, 8);
};
export const extruye = (s: THREE.Shape | THREE.Shape[], d: number, b = 0.006, seg = 5, curva = 24, dentro = 0) => {
  const g = new THREE.ExtrudeGeometry(s, { depth: Math.max(0.0005, d - 2 * b), bevelEnabled: b > 0, bevelThickness: b, bevelSize: b, bevelSegments: seg, bevelOffset: -b * dentro, curveSegments: curva }); g.translate(0, 0, -(d - 2 * b) / 2);
  return toCreasedNormals(g, 0.7);
};
// letras de verdad, en volumen: una geometría por letra (para que entren una a una). `alto` = tamaño de la letra (em)
export type Letra = { g: THREE.BufferGeometry; x: number; w: number; c: string };
export const letras3d = (f: Font, texto: string, alto: number, fondo: number, b = 0.004, junta = 0): { letras: Letra[]; ancho: number } => {
  const d: any = f.data, k = alto / d.resolution, out: Letra[] = []; let x = 0;
  for (const c of texto) {
    const gl = d.glyphs[c] ?? d.glyphs['?']; if (c !== ' ') out.push({ g: extruye(f.generateShapes(c, alto) as any, fondo, b, 4, 12, 0.5), x, w: gl.ha * k, c });
    x += gl.ha * k + junta;
  }
  return { letras: out, ancho: x - junta };
};
// libro abierto: el corte de las hojas, curvo, llevado a lo hondo
export const libroAbierto = (w = 0.34, d = 0.24, h = 0.05) => {
  const s = new THREE.Shape(); s.moveTo(0, 0.004); s.bezierCurveTo(w * 0.08, h * 1.15, w * 0.26, h * 1.25, w * 0.5, h * 0.42); s.lineTo(w * 0.5, 0.004); s.lineTo(0, 0.004);
  const hoja = extruye(s, d, 0.002, 2, 28), otra = hoja.clone().scale(-1, 1, 1); const i = otra.index; if (!i) { const p = otra.attributes.position as THREE.BufferAttribute, n = otra.attributes.normal as THREE.BufferAttribute; for (let k = 0; k < p.count; k += 3) for (const a of [p, n]) for (let c = 0; c < 3; c++) { const q = a.array as any, x = q[(k + 1) * 3 + c]; q[(k + 1) * 3 + c] = q[(k + 2) * 3 + c]; q[(k + 2) * 3 + c] = x; } }
  const tapa = losa(w * 1.05, 0.008, d * 1.07, 0.003, 0.0025, 3); tapa.translate(0, 0.002, 0);
  return { hojas: mergeGeometries([hoja, otra])!, tapa };
};
// una hoja de papel curva que se levanta (para pasar página): ángulo 0 = tumbada a la derecha, π = a la izquierda
export const paginaCurva = (w: number, d: number, ang: number, comba: number) => {
  const g = new THREE.PlaneGeometry(1, 1, 24, 1), p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) { const u = p.getX(i) + 0.5, z = p.getY(i) * d, a = ang + comba * Math.sin(u * Math.PI) * 0.5 - comba * u * 0.6; p.setXYZ(i, Math.cos(a) * u * w, Math.sin(a) * u * w, -z); }
  g.computeVertexNormals(); return g;
};
export const libroCerrado = (w: number, h: number, d: number) => { // tumbado: lomo redondo a la izquierda; tapa y bloque de hojas
  const tapa = new THREE.Shape(), g = h * 0.09, r = h / 2; tapa.moveTo(w / 2, -r); tapa.lineTo(-w / 2 + r, -r); tapa.absarc(-w / 2 + r, 0, r, -Math.PI / 2, -Math.PI * 1.5, true); tapa.lineTo(w / 2, r); tapa.lineTo(w / 2, r - g); tapa.lineTo(-w / 2 + r, r - g); tapa.absarc(-w / 2 + r, 0, r - g, -Math.PI * 1.5, -Math.PI / 2, false); tapa.lineTo(w / 2, -r + g); tapa.lineTo(w / 2, -r);
  const hojas = losa(w - r * 0.7, h - 2.6 * g, d * 0.94, 0.004, 0.002, 2); hojas.translate(r * 0.12, 0, 0); return { tapa: extruye(tapa, d, 0.0022, 3, 20), hojas };
};
export const engranaje = (r: number, dientes: number, alto: number, hueco: number) => {
  const s = new THREE.Shape(), n = dientes * 2, ri = r * 0.84; for (let i = 0; i <= n; i++) { const a0 = (i - 0.5) / n * Math.PI * 2, a1 = (i + 0.5) / n * Math.PI * 2, R = i % 2 ? r : ri, m = i % 2 ? 0.16 : -0.1; const p = (a: number, q: number) => [Math.cos(a) * q, Math.sin(a) * q] as const; const [x0, y0] = p(a0 + m * (a1 - a0), R), [x1, y1] = p(a1 - m * (a1 - a0), R); if (!i) s.moveTo(x0, y0); else s.lineTo(x0, y0); s.lineTo(x1, y1); }
  const h = new THREE.Path(); h.absarc(0, 0, hueco, 0, Math.PI * 2, true); s.holes.push(h); const g = extruye(s, alto, alto * 0.14, 5, 64); g.rotateX(-Math.PI / 2); return g;
};
// hoja de planta: lámina con nervio, punta y comba. Crece desde el origen hacia +y
export const hojaPlanta = (largo: number, ancho: number, comba = 0.5, copa = 0.35) => {
  const nu = 22, nv = 12, g = new THREE.PlaneGeometry(1, 1, nv, nu), p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) { const u = p.getY(i) + 0.5, v = p.getX(i) * 2, w = ancho * 0.5 * Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(u, 0.62))), 0.9), x = v * w, z0 = -comba * largo * u * u * 0.5, y = largo * (u - comba * u * u * 0.22); p.setXYZ(i, x, y, z0 + copa * w * v * v - 0.02 * largo * Math.exp(-v * v * 60) * Math.sin(Math.PI * u) + 0.012 * largo * Math.sin(u * 34 + Math.abs(v) * 5) * Math.abs(v) * 0.25); }
  g.computeVertexNormals(); return g;
};
export const tubo = (pts: number[][], r: number, seg = 48, lados = 14, cierra = 0) => {
  const c = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...(p as [number, number, number])))), g = new THREE.TubeGeometry(c, seg, r, lados, false);
  if (cierra) { const p = g.attributes.position as THREE.BufferAttribute, q = new THREE.Vector3(); for (let i = 0; i <= seg; i++) { const o = c.getPointAt(i / seg), k = 1 - cierra * (i / seg); for (let j = 0; j <= lados; j++) { const n = i * (lados + 1) + j; q.fromBufferAttribute(p, n).sub(o).multiplyScalar(k).add(o); p.setXYZ(n, q.x, q.y, q.z); } } g.computeVertexNormals(); }
  return g;
};
// viaducto: `n` arcos de luz `luz`, pilares `pilar`, alto total `alto`, grueso `d`. Un tramo por pieza (para armarlo arco a arco)
export const tramoArco = (luz: number, pilar: number, alto: number, d: number, corona: number) => {
  const s = new THREE.Shape(), W = luz + pilar, b = 0.008, r = luz / 2; s.moveTo(-W / 2 + b * 0.2, 0); s.lineTo(-luz / 2, 0); s.lineTo(-luz / 2, alto - corona - r); s.absarc(0, alto - corona - r, r, Math.PI, 0, true); s.lineTo(luz / 2, 0); s.lineTo(W / 2 - b * 0.2, 0); s.lineTo(W / 2 - b * 0.2, alto); s.lineTo(-W / 2 + b * 0.2, alto); s.lineTo(-W / 2 + b * 0.2, 0);
  return extruye(s, d, b, 4, 40);
};
// pretil calado: `n` arquitos en una losa de w × h
export const pretil = (w: number, h: number, d: number, n: number) => {
  const s = new THREE.Shape(), b = 0.006, W = w / 2 - b * 0.2; s.moveTo(-W, 0); s.lineTo(W, 0); s.lineTo(W, h); s.lineTo(-W, h); s.lineTo(-W, 0);
  const paso = w / n, r = paso * 0.33, y0 = h * 0.13, y1 = h * 0.9 - r; for (let i = 0; i < n; i++) { const x = -w / 2 + paso * (i + 0.5), a = new THREE.Path(); a.moveTo(x - r, y0); a.lineTo(x - r, y1); a.absarc(x, y1, r, Math.PI, 0, true); a.lineTo(x + r, y0); a.lineTo(x - r, y0); s.holes.push(a); }
  return extruye(s, d, b, 3, 24);
};
// pared con nicho de arco: hueco de ancho `w`, arranque del arco a `y1`; y el fondo del nicho aparte
export const paredNicho = (W: number, H: number, w: number, y0: number, y1: number, hondo: number) => {
  const s = new THREE.Shape(); s.moveTo(-W / 2, -0.5); s.lineTo(W / 2, -0.5); s.lineTo(W / 2, H); s.lineTo(-W / 2, H); s.lineTo(-W / 2, -0.5);
  const h = new THREE.Path(); h.moveTo(-w / 2, y0); h.lineTo(-w / 2, y1); h.absarc(0, y1, w / 2, Math.PI, 0, true); h.lineTo(w / 2, y0); h.lineTo(-w / 2, y0); s.holes.push(h);
  const g = new THREE.ExtrudeGeometry(s, { depth: hondo, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 6, curveSegments: 72, bevelOffset: -0.02 }); g.translate(0, 0, -hondo); return toCreasedNormals(g, 0.7);
};
// ciclorama: suelo que sube en curva hasta la pared
export const ciclorama = (W: number, fondo: number, r: number, alto: number, delante = 6) => {
  const pts: THREE.Vector2[] = [new THREE.Vector2(delante, 0)]; for (let i = 0; i <= 24; i++) { const a = (i / 24) * Math.PI / 2; pts.push(new THREE.Vector2(-fondo + r - Math.sin(a) * r, r - Math.cos(a) * r)); } pts.push(new THREE.Vector2(-fondo, alto));
  const pos: number[] = [], idx: number[] = []; pts.forEach((p, i) => { pos.push(-W / 2, p.y, p.x, W / 2, p.y, p.x); if (i) { const a = (i - 1) * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
};
export const ruido = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// muñeco de torno: cuerpo de peón y cabeza
export const peon = (h: number) => { const c = torno([[0, 0], [h * 0.2, 0], [h * 0.235, h * 0.05], [h * 0.215, h * 0.3], [h * 0.13, h * 0.62], [h * 0.075, h * 0.68], [0.0005, h * 0.69]], 48, 60), b = new THREE.SphereGeometry(h * 0.165, 40, 28); b.translate(0, h * 0.82, 0); return mergeGeometries([c.toNonIndexed(), b.toNonIndexed()])!; };
// jarrón que nace del barro: k = 0 (pella) → 1 (jarrón)
export const jarron = (k: number) => {
  const A = [[0, 0], [0.105, 0], [0.125, 0.03], [0.13, 0.07], [0.115, 0.115], [0.075, 0.14], [0.02, 0.146], [0.001, 0.146]], B = [[0, 0], [0.085, 0], [0.125, 0.07], [0.158, 0.17], [0.14, 0.29], [0.07, 0.385], [0.058, 0.43], [0.088, 0.478]];
  const q = A.map((a, i) => [a[0] + (B[i][0] - a[0]) * suave(k * 1.15 - 0.15 * (i / 7)), a[1] + (B[i][1] - a[1]) * k]), out = new THREE.SplineCurve(V2(q)).getPoints(110);
  const dentro = out.slice(Math.round(110 * (1 - 0.62 * k))).reverse().map((p) => new THREE.Vector2(Math.max(0.0005, p.x - 0.012), p.y)); const pts = [...out, ...(k > 0.12 ? dentro : [])].map((p) => new THREE.Vector2(Math.max(0.0005, p.x + 0.0011 * Math.sin(p.y * 210) * (1 - k * 0.75)), p.y));
  return new THREE.LatheGeometry(pts, 96);
};
// tomo de pie: lomo redondo hacia +z con sus nervios, y tapas que sobresalen de las hojas
export const tomo = (w: number, h: number, d: number) => {
  const s = new THREE.Shape(), r = w / 2, b = 0.0016; s.moveTo(-r + b, -d); s.lineTo(r - b, -d); s.lineTo(r - b, -r * 0.55); s.quadraticCurveTo(r - b, 0, 0, 0); s.quadraticCurveTo(-r + b, 0, -r + b, -r * 0.55); s.lineTo(-r + b, -d);
  const g = extruye(s, h, b, 2, 10); g.rotateX(Math.PI / 2); g.translate(0, h / 2, 0); const out = [g.index ? g.toNonIndexed() : g];
  for (const k of [0.16, 0.3, 0.72, 0.86]) { const n = new THREE.TorusGeometry(r * 0.86, 0.0022, 6, 12, Math.PI); n.rotateX(Math.PI / 2); n.scale(1, 1, 0.62); n.translate(0, h * k, -r * 0.5); out.push(n.toNonIndexed()); }
  out.forEach((q) => { for (const a of Object.keys(q.attributes)) if (!['position', 'normal', 'uv'].includes(a)) q.deleteAttribute(a); q.clearGroups(); }); return mergeGeometries(out)!;
};
