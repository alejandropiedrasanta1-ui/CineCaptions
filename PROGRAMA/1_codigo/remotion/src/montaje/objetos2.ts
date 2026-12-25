// CineCaptions · By Cinema Productions
// montaje/objetos2.ts — Estilo 2: los objetos de papel (puente plegable, planta que nace de un plano, libro, balanza y el libro que se abre en globo).
import * as THREE from 'three';
import { azar, eseExpo, lim, mez, muelle, sale, suave, suave5 } from './curvas';
import { PAPEL, hoja, lamina, malla, papel, recorte, renglones } from './papel2';

const PI = Math.PI;
export type Objeto = { grupo: THREE.Group; act: (g: number, t: number) => void };        // g = segundos desde el golpe del objeto · t = segundos del montaje
const V2 = (x: number, y: number) => new THREE.Vector2(x, y);
// una superficie de papel que se dobla: f(u, v) → punto
export const lienzo = (nu: number, nv: number) => { const g = new THREE.PlaneGeometry(1, 1, nu, nv); return { g, pon: (f: (u: number, v: number) => [number, number, number]) => { const p = g.attributes.position as THREE.BufferAttribute; let k = 0; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const q = f(i / nu, 1 - j / nv); p.setXYZ(k++, q[0], q[1], q[2]); } p.needsUpdate = true; g.computeVertexNormals(); return g; } }; };

// ——— PUENTE: cada arco es un plegable (paralelogramo) que se levanta de la hoja ———
export const puente = (o: { arcos?: number; ancho?: number; alto?: number; fondo?: number; color?: string; borde?: string; hojas?: number; paso?: number; tiempos?: number[] } = {}): Objeto & { largo: number; alto: number } => {
  const n = o.arcos ?? 5, a = o.ancho ?? 0.34, h = o.alto ?? 0.5, d = o.fondo ?? 0.2, L = n * a, grupo = new THREE.Group(), p = a * 0.11, r = (a - 2 * p) / 2, yc = -a * 0.13 - r, ca = 0.007;
  const cara = papel(o.color || PAPEL.blanco, { paso: 0.34 }), dentro = papel(new THREE.Color(o.color || PAPEL.blanco).multiplyScalar(0.94), { paso: 0.5 }), borde = papel(o.borde || PAPEL.rosa);
  const s = new THREE.Shape(); s.moveTo(-a / 2, 0); s.lineTo(a / 2, 0); s.lineTo(a / 2, -h); s.lineTo(a / 2 - p, -h); s.lineTo(a / 2 - p, yc); s.absarc(0, yc, r, 0, PI, false); s.lineTo(-a / 2 + p, -h); s.lineTo(-a / 2, -h); s.closePath();
  const ge = recorte(s, ca, 30), pts: [number, number][] = [[r, -h]]; for (let i = 0; i <= 26; i++) pts.push([r * Math.cos((PI * i) / 26), yc + r * Math.sin((PI * i) / 26)]); pts.push([-r, -h]);
  const it = lienzo(pts.length - 1, 1).pon((u, v) => { const q = pts[Math.round(u * (pts.length - 1))]; return [q[0], q[1], (v - 0.5) * d]; });
  const tx = lamina(1500, 300, c => { renglones(c, 24, 52, 1450, 7, 24, 3, '#4b433b'); }, '#fbf7ef'); tx.wrapS = THREE.RepeatWrapping;
  const segs: THREE.Group[] = [];
  for (let i = 0; i < n; i++) { const g = new THREE.Group(); g.matrixAutoUpdate = false; g.userData.x = (i - (n - 1) / 2) * a;
    for (const z of [-1, 1]) { const m = malla(ge, cara); m.position.set(0, h, (z * d) / 2); g.add(m); }
    const m = malla(it, dentro); m.position.y = h; g.add(m);
    const tb = tx.clone(); tb.repeat.x = 1 / n; tb.offset.x = i / n; tb.needsUpdate = true; const ta = malla(new THREE.BoxGeometry(a, 0.009, d + 0.05), papel('#fff', { mapa: tb })); ta.position.y = h + 0.005; g.add(ta);
    for (const z of [-1, 1]) { const b = malla(new THREE.BoxGeometry(a, 0.026, 0.006), borde); b.position.set(0, h + 0.012, z * (d / 2 + 0.026)); g.add(b); }
    segs.push(g); grupo.add(g); }
  // las hojas que cruzan con la información
  const pag = lamina(180, 240, c => { c.fillStyle = PAPEL.rosa; c.fillRect(20, 24, 96, 26); c.fillStyle = '#4b433b'; for (let i = 0; i < 9; i++) c.fillRect(20, 74 + i * 17, i % 4 === 3 ? 84 : 140, 7); }, '#fffdf8'), hojas: THREE.Mesh[] = []; const nh = o.hojas ?? 7;
  for (let i = 0; i < nh; i++) { const li = lienzo(8, 1), cu = 0.5 + azar(i + 3) * 0.5; li.pon((u, v) => [(u - 0.5) * 0.115, v * 0.155, Math.sin(u * PI) * 0.012 * cu]); const m = malla(li.g, papel('#fff', { mapa: pag, paso: 0.45 })); hojas.push(m); grupo.add(m); }
  const act = (g: number, t: number) => {
    segs.forEach((s, i) => { const k = muelle(g - (o.tiempos ? o.tiempos[i] : i * (o.paso ?? 0.09)) + 0.62, 0.62, 10), th = lim(k, 0, 1.12) * PI / 2; s.visible = k > 0.004;
      s.matrix.set(1, 0, 0, s.userData.x, 0, Math.sin(th), 0, -h, 0, -Math.cos(th), 1, 0, 0, 0, 0, 1); });
    hojas.forEach((m, i) => { const u = (g * 0.17 + 0.98 - i * 0.155), x = mez(-L / 2 - 0.35, L / 2 + 0.35, u), pas = g * 9 + i * 2; m.visible = u > 0 && u < 1.05 && g > -0.25 + (o.tiempos ? 0.2 : Math.max(0, (x + L / 2) / a) * (o.paso ?? 0.09)); m.position.set(x, 0.012 + Math.abs(Math.sin(pas)) * 0.014, (azar(i + 8) - 0.5) * d * 0.5); m.rotation.set(-0.10, 0.30 + Math.sin(pas) * 0.12, -0.09 + Math.sin(pas) * 0.05); });
  };
  return { grupo, act, largo: L, alto: h };
};
// el valle por capas (curvas de nivel recortadas) con su río
export const valle = (gap: number, h: number, o: { capas?: number; largo?: number; lejos?: number } = {}) => {
  const g = new THREE.Group(), n = o.capas ?? 6, Z = o.largo ?? 3.4, X = o.lejos ?? 2.6, col = [PAPEL.crema, '#F0E2CB', '#EAD6B6', '#DCE9F2', '#A9CDEB', '#6FA8DC'];
  for (let i = 0; i < n; i++) { const w = (gap / 2) * mez(1.0, 0.34, Math.pow(i / (n - 1), 0.9)), ed = (z: number, l: number) => w + 0.045 * (i ? 1 : 0.35) * Math.sin(z * 2.6 + i * 1.3 + l * 2) + 0.028 * (i ? 1 : 0.3) * Math.sin(z * 6.1 + i * 2.1 + l);
    if (i === n - 1) { const f = hoja(gap * 2.4, Z, col[n - 1]); f.rotation.x = -PI / 2; f.position.y = -h - 0.004; g.add(f); }
    for (const l of [-1, 1]) { const s = new THREE.Shape(); s.moveTo(l * X, -Z / 2); for (let k = 0; k <= 60; k++) { const z = -Z / 2 + (Z * k) / 60; s.lineTo(l * ed(z, l), z); } s.lineTo(l * X, Z / 2); s.closePath(); const m = malla(recorte(s, 0.02, 2), papel(col[Math.min(i, col.length - 1)], { paso: 0.1 })); m.rotation.x = -PI / 2; m.position.y = -0.012 - (h * i) / (n - 0.35); g.add(m); } }
  return g;
};

// ——— PLANTA: nace del dibujo técnico; hojas plisadas que se abren por el nervio ———
const mediaHoja = (L: number, W: number) => lienzo(5, 26).pon((u, v) => { const w = W * Math.pow(Math.sin(PI * Math.pow(v, 0.82)), 0.9) * (1 - 0.12 * v), pl = Math.abs((((v * 9 + u * 1.6) % 1) + 1) % 1 - 0.5) * 0.013 * (0.4 + u); return [u * w, v * L + u * w * 0.28, pl - 0.10 * L * v * v]; });
export const planta = (o: { alto?: number; pares?: number; semilla?: number; colores?: string[]; escala?: number } = {}): Objeto => {
  const H = o.alto ?? 0.9, n = o.pares ?? 9, col = o.colores || ['#6FA56B', '#A5C98C', '#83B57C', '#BBD69C'], grupo = new THREE.Group(), S = o.semilla ?? 1, hs: { g: THREE.Group; a: THREE.Mesh; b: THREE.Mesh; y: number; e: number; k: number }[] = [];
  const ta = new THREE.Group(); for (const r of [0, PI / 2]) { const m = malla(new THREE.BoxGeometry(0.016, H, 0.004), papel('#6B8F5E')); m.position.y = H / 2; m.rotation.y = r; ta.add(m); } grupo.add(ta);
  for (let i = 0; i < n; i++) { const k = i / (n - 1), L = mez(0.46, 0.17, k) * (0.92 + azar(S + i) * 0.16), ge = mediaHoja(L, L * 0.31), ma = papel(col[i % col.length], { paso: 0.5 }), g = new THREE.Group(), a = malla(ge, ma), b = malla(ge, ma); b.scale.x = -1; g.add(a, b); g.rotation.order = 'YXZ'; const y = H * mez(0.16, 0.99, Math.pow(k, 0.85)); g.position.y = y; g.rotation.y = i * 2.39996 + S; grupo.add(g); hs.push({ g, a, b, y, e: mez(1.12, 0.35, k), k }); }
  return { grupo, act: (g, t) => { const cr = suave5(lim((g + 0.85) / 0.9)); ta.scale.y = Math.max(0.001, cr); hs.forEach((h, i) => { const ap = muelle(g + 0.62 - h.k * 0.62, 0.7, 7.5), q = lim(ap, 0, 1.1); h.g.visible = q > 0.01; h.g.scale.setScalar(Math.max(0.001, mez(0.15, 1, q))); h.g.position.y = h.y * cr; h.g.rotation.x = mez(0.05, h.e, q) + Math.sin(t * 1.3 + i) * 0.018; const f = mez(1.5, 0.24, q); h.a.rotation.y = -f; h.b.rotation.y = f; }); } };
};
// el dibujo técnico: un engranaje acotado (k = cuánto se ha trazado)
export const planoTecnico = (c: CanvasRenderingContext2D, N: number, k = 1, o: { tinta?: string; rotulo?: [string, string] } = {}) => {
  const tin = o.tinta || '#1F4F8F', m = N / 2; c.save(); c.strokeStyle = 'rgba(78,143,208,.26)'; c.lineWidth = N * 0.0008; for (let i = 0; i <= 40; i++) { const p = (i * N) / 40; c.beginPath(); c.moveTo(p, 0); c.lineTo(p, N); c.moveTo(0, p); c.lineTo(N, p); c.stroke(); }
  c.translate(m, m); c.strokeStyle = tin; c.fillStyle = tin; const cir = (r: number, w: number, a = 0, b = 1) => { c.lineWidth = w * N; c.beginPath(); c.arc(0, 0, r * N, a, a + 2 * PI * lim(k * 1.2 - (1 - b))); c.stroke(); };
  const R = 0.30, D = 14; c.lineWidth = N * 0.0062; c.lineJoin = 'round'; c.beginPath(); const T = 420, hasta = Math.floor(T * lim(k * 1.15)); for (let i = 0; i <= hasta; i++) { const a = (i / T) * 2 * PI, f = ((a * D) / (2 * PI)) % 1, e = f < 0.08 ? f / 0.08 : f < 0.42 ? 1 : f < 0.5 ? 1 - (f - 0.42) / 0.08 : 0, r = (R + 0.045 * e) * N; if (i) c.lineTo(r * Math.cos(a), r * Math.sin(a)); else c.moveTo(r, 0); } c.stroke();
  cir(0.215, 0.0032, 1); cir(0.105, 0.0055, 2); cir(0.052, 0.0032, 3); for (let i = 0; i < 6; i++) { const a = (i * PI) / 3 + 0.3, q = lim(k * 2 - 0.6 - i * 0.1); c.lineWidth = N * 0.0036; c.beginPath(); c.arc(Math.cos(a) * 0.16 * N, Math.sin(a) * 0.16 * N, 0.026 * N, 0, 2 * PI * q); c.stroke(); }
  c.lineWidth = N * 0.0022; c.setLineDash([N * 0.022, N * 0.006, N * 0.004, N * 0.006]); const lk = lim(k * 1.4) * 0.44 * N; c.beginPath(); c.moveTo(-lk, 0); c.lineTo(lk, 0); c.moveTo(0, -lk); c.lineTo(0, lk); c.stroke(); c.setLineDash([]);
  if (k > 0.6) { c.globalAlpha = lim((k - 0.6) / 0.3); const y = 0.40 * N; c.lineWidth = N * 0.0022; c.beginPath(); c.moveTo(-0.345 * N, 0); c.lineTo(-0.345 * N, y + 14); c.moveTo(0.345 * N, 0); c.lineTo(0.345 * N, y + 14); c.moveTo(-0.345 * N, y); c.lineTo(0.345 * N, y); c.stroke();
    for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 0.345 * N, y); c.lineTo(s * 0.322 * N, y - 0.007 * N); c.lineTo(s * 0.322 * N, y + 0.007 * N); c.fill(); } c.font = `${N * 0.024}px PopR`; c.textAlign = 'center'; c.fillText('Ø 690', 0, y - N * 0.012); c.font = `${N * 0.018}px PopL`; c.fillText('R 215', 0.27 * N, -0.29 * N); c.beginPath(); c.moveTo(0.15 * N, -0.155 * N); c.lineTo(0.235 * N, -0.285 * N); c.lineTo(0.31 * N, -0.285 * N); c.stroke(); }
  c.restore();
};

// ——— LIBRO abierto: hojas de verdad, una encima de otra, y páginas que pasan ———
const lomo = (u: number, k: number, H: number) => { const s = Math.pow(u, 0.62); return k * (H * Math.pow(Math.sin(PI * mez(0.03, 0.93, s)), 0.85) + 0.012); };
export const libro = (o: { ancho?: number; fondo?: number; alto?: number; hojas?: number; pasan?: number } = {}): Objeto => {
  const L = o.ancho ?? 0.5, D = o.fondo ?? 0.62, H = o.alto ?? 0.17, n = o.hojas ?? 20, grupo = new THREE.Group();
  const pag = (s: number) => lamina(700, 880, c => { c.strokeStyle = '#4E8FD0'; c.fillStyle = '#26211D'; c.font = '46px Edi'; c.textBaseline = 'alphabetic'; c.fillText(['aprender', 'el taller', 'el puente', 'la fuente'][s % 4], 70, 120); renglones(c, 70, 190, 560, 8, 23, s * 3 + 1, '#4b433b'); if (s % 2) { c.save(); c.translate(350, 640); c.scale(0.42, 0.42); c.translate(-500, -500); planoTecnico(c, 1000, 1); c.restore(); } else renglones(c, 70, 530, 560, 8, 23, s * 5 + 2, '#4b433b'); }, '#fdf9f1');
  const tp = [0, 1, 2, 3].map(pag);
  for (const l of [-1, 1]) for (let i = 0; i < n; i++) { const k = (i + 1) / n, dz = (azar(i * 3 + l) - 0.5) * 0.008, dx = (azar(i * 5 + l) - 0.5) * 0.006, li = lienzo(22, 1); li.pon((u, v) => [l * (0.004 + u * (L + dx) * mez(1, 0.985, k)), lomo(u, k, H), (0.5 - v) * D + dz]);
    const uv = li.g.attributes.uv as THREE.BufferAttribute; if (l < 0) for (let q = 0; q < uv.count; q++) uv.setX(q, 1 - uv.getX(q)); grupo.add(malla(li.g, papel(i === n - 1 ? '#fff' : i % 3 ? '#F6EFE2' : '#EFE5D3', { mapa: i === n - 1 ? tp[l < 0 ? 0 : 1] : null, paso: 0.2 }))); }
  const tapa = malla(new THREE.BoxGeometry(L * 2 + 0.05, 0.014, D + 0.05), papel(PAPEL.azulHondo)); tapa.position.y = -0.004; grupo.add(tapa);
  const cinta = lienzo(1, 14); cinta.pon((u, v) => [(u - 0.5) * 0.028 + 0.02, v < 0.25 ? 0.03 * (v / 0.25) - 0.02 : 0.02, D / 2 + mez(0.12, -0.05, v)]); grupo.add(malla(cinta.g, papel(PAPEL.rosa)));
  const m = o.pasan ?? 4, pas = Array.from({ length: m }, (_, i) => { const li = lienzo(24, 1), a = malla(li.g, papel('#fff', { mapa: tp[(i + 2) % 4], paso: 0.5 })); grupo.add(a); return { li, a }; });
  return { grupo, act: (g) => { pas.forEach((p, i) => { const k = eseExpo(lim((g + 0.75 - i * 0.2) / 0.62), 2.2), th = PI * k, cv = Math.sin(PI * k) * 1.15; p.a.visible = k > 0 && k < 1;
    let x = 0, y = 0; const X = [0], Y = [0], N = 24; for (let j = 1; j <= N; j++) { const u = j / N, an = th - cv * (1 - u) * 0.9 + cv * 0.25 + (1 - k) * 0.9 * (0.42 - u) * (k < 0.5 ? 1 - 2 * k : 0) - k * 0.9 * (0.42 - u) * (k > 0.5 ? 2 * k - 1 : 0); x += (Math.cos(an) * L) / N; y += (Math.sin(an) * L) / N; X.push(x); Y.push(y); }
    p.li.pon((u, v) => { const j = Math.round(u * N), b = lomo(Math.min(1, Math.abs(X[j]) / L), 1, H); return [X[j], Math.max(Y[j] + 0.012, b + 0.004), (0.5 - v) * D * 0.995]; }); }); } };
};

// ——— BALANZA: personas de papel dadas de la mano contra una planta ———
const figura = (x: number, a: number, falda: boolean) => { const g: THREE.Shape[] = [], c = new THREE.Shape(); c.absarc(x, a * 0.86, a * 0.115, 0, 2 * PI, false); g.push(c); const s = new THREE.Shape(), w = a * 0.36;
  s.moveTo(x - a * 0.05, a * 0.76); s.lineTo(x + a * 0.05, a * 0.76); s.quadraticCurveTo(x + a * 0.13, a * 0.73, x + a * 0.16, a * 0.66); s.lineTo(x + w, a * 0.44); s.lineTo(x + w, a * 0.37); s.lineTo(x + a * 0.13, a * 0.55);
  if (falda) { s.lineTo(x + a * 0.11, a * 0.45); s.lineTo(x + a * 0.22, a * 0.17); s.lineTo(x + a * 0.09, a * 0.17); s.lineTo(x + a * 0.08, 0); s.lineTo(x + a * 0.02, 0); s.lineTo(x + a * 0.015, a * 0.17); s.lineTo(x - a * 0.015, a * 0.17); s.lineTo(x - a * 0.02, 0); s.lineTo(x - a * 0.08, 0); s.lineTo(x - a * 0.09, a * 0.17); s.lineTo(x - a * 0.22, a * 0.17); s.lineTo(x - a * 0.11, a * 0.45); }
  else { s.lineTo(x + a * 0.12, a * 0.40); s.lineTo(x + a * 0.13, 0); s.lineTo(x + a * 0.04, 0); s.lineTo(x, a * 0.33); s.lineTo(x - a * 0.04, 0); s.lineTo(x - a * 0.13, 0); s.lineTo(x - a * 0.12, a * 0.40); }
  s.lineTo(x - a * 0.13, a * 0.55); s.lineTo(x - w, a * 0.37); s.lineTo(x - w, a * 0.44); s.lineTo(x - a * 0.16, a * 0.66); s.quadraticCurveTo(x - a * 0.13, a * 0.73, x - a * 0.05, a * 0.76); g.push(s); return g; };
export const cadena = (n: number, a: number, cols: string[]) => { const g = new THREE.Group(); for (let i = 0; i < n; i++) { const q = new THREE.Group(), m = papel(cols[i % cols.length], { paso: 0.5 }); for (const s of figura(0, a, i % 2 === 1)) q.add(malla(recorte(s, 0.006, 20), m)); q.position.x = (i - (n - 1) / 2) * a * 0.70; q.rotation.y = (i % 2 ? 1 : -1) * 0.24; g.add(q); } return g; };
// `pesas`: lo que cae en cada plato (si no, las figuras del piloto); la primera llega en g = tPeso y la segunda en −0,20
export const balanza = (o: { brazo?: number; alto?: number; pesas?: THREE.Object3D[]; tPeso?: number } = {}): Objeto => {
  const B = o.brazo ?? 0.36, H = o.alto ?? 1.0, grupo = new THREE.Group(), bl = papel(PAPEL.blanco), cr = papel(PAPEL.crema), ro = papel(PAPEL.rosa);
  const b1 = malla(new THREE.CylinderGeometry(0.20, 0.215, 0.026, 60), bl), b2 = malla(new THREE.CylinderGeometry(0.135, 0.145, 0.026, 60), cr); b1.position.y = 0.013; b2.position.y = 0.039; grupo.add(b1, b2);
  const po = new THREE.Shape(); po.moveTo(-0.032, 0); po.lineTo(0.032, 0); po.lineTo(0.013, H); po.lineTo(-0.013, H); for (const r of [0, PI / 2]) { const m = malla(recorte(po, 0.006), bl); m.position.y = 0.05; m.rotation.y = r + 0.5; grupo.add(m); }
  const cruz = new THREE.Group(); cruz.position.y = H + 0.05; grupo.add(cruz); const br = new THREE.Shape(); br.moveTo(-B - 0.012, -0.012); br.quadraticCurveTo(0, 0.085, B + 0.012, -0.012); br.lineTo(B + 0.012, 0.008); br.quadraticCurveTo(0, 0.15, -B - 0.012, 0.008); br.closePath();
  for (const z of [-0.012, 0.012]) { const m = malla(recorte(br, 0.006, 40), bl); m.position.z = z; cruz.add(m); } const pi = malla(new THREE.CylinderGeometry(0.032, 0.032, 0.05, 40), ro); pi.rotation.x = PI / 2; pi.position.y = 0.05; cruz.add(pi);
  const hilo = new THREE.MeshLambertMaterial({ color: '#6b6158' }), P = 0.215, C = 0.40, pl = [-1, 1].map(l => { const g = new THREE.Group(); grupo.add(g); for (let i = 0; i < 3; i++) { const a = (i * 2 * PI) / 3 + 0.5, x = P * 0.95 * Math.cos(a), z = P * 0.95 * Math.sin(a), le = Math.hypot(P * 0.95, C), m = malla(new THREE.CylinderGeometry(0.0022, 0.0022, le, 6), hilo); m.position.set(x / 2, -C / 2, z / 2); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(-x, C, -z).normalize()); g.add(m); }
    const pf = [V2(0, -0.034), V2(P * 0.55, -0.030), V2(P * 0.85, -0.012), V2(P, 0.012), V2(P + 0.006, 0.012), V2(P * 0.86, -0.020), V2(P * 0.55, -0.038), V2(0, -0.042)], m = malla(new THREE.LatheGeometry(pf, 60), papel(l < 0 ? PAPEL.crema : PAPEL.crema, { paso: 0.3 })); m.position.y = -C; g.add(m); return g; });
  const ge = cadena(3, 0.25, [PAPEL.rosa, PAPEL.blanco, PAPEL.azulHondo]); ge.position.y = -C - 0.026; if (!o.pesas) pl[0].add(ge); const pn = planta({ alto: 0.24, pares: 7, semilla: 4 }); pn.grupo.position.y = -C - 0.03; pn.grupo.scale.setScalar(0.62); if (!o.pesas) pl[1].add(pn.grupo); o.pesas?.forEach((p, i) => pl[i].add(p)); const t1 = o.tPeso ?? -0.62;
  // caen las personas (pesa ese lado) → brota la planta → queda a nivel EN el golpe
  return { grupo, act: (g, t) => { const an = 0.25 * (muelle(g - t1, 0.5, 11) - muelle(g + 0.20, 0.66, 13)) + 0.012 * Math.sin(t * 2.4) * (1 - lim(g * 4)) , q = lim((g + 0.84) / 0.22); ge.visible = q > 0; ge.position.y = -C - 0.026 + 0.9 * (1 - q * q); o.pesas?.forEach((p, i) => { const u = lim((g - (i ? -0.20 : t1) + 0.24) / 0.24); p.visible = u > 0; p.position.y = -C + 0.09 + 0.40 * (1 - u * u); }); /* caen de cerca: no pasan por delante del título */ cruz.rotation.z = an; pl.forEach((p, i) => { const l = i ? 1 : -1; p.position.set(l * B * Math.cos(an) , H + 0.05 + l * B * Math.sin(an) + 0.0, 0); p.rotation.z = -an * 0.35 + Math.sin(t * 2.2 + i) * 0.006; p.rotation.y = 0.12 * Math.sin(t * 0.8 + i * 2); }); pn.act((g + 0.02) * 1.5, t); } };
};

// ——— GLOBO: un libro redondo que se abre hasta dar la vuelta entera ———
export const globoLibro = (o: { radio?: number; hojas?: number; luz?: string; puente?: boolean } = {}): Objeto & { hojas: THREE.Group } => {
  const R = o.radio ?? 0.42, n = o.hojas ?? 40, grupo = new THREE.Group(), hojas = new THREE.Group(); grupo.add(hojas);
  const tex = [0, 1, 2, 3, 4, 5].map(s => lamina(512, 1024, c => { const g = c.createRadialGradient(0, 512, 0, 0, 512, 500); g.addColorStop(0, '#FFD28A'); g.addColorStop(0.35, '#FFEBC8'); g.addColorStop(1, '#FFF8EA'); c.fillStyle = g; c.fillRect(0, 0, 512, 1024);
    for (let i = 0; i < 26; i++) { const y = 90 + i * 34, w = Math.sqrt(Math.max(0, 1 - Math.pow((y - 512) / 512, 2))) * 512 - 46; if (w > 70) renglones(c, 34, y, w - 30, 1, 17, s * 7 + i, 'rgba(70,55,40,.62)'); }
    }));
  // las dos páginas del centro: las que se leen
  const doble = [0, 1].map(l => lamina(700, 1400, c => { c.fillStyle = '#FFF7E6'; c.fillRect(0, 0, 700, 1400); const x0 = (y: number) => { const w = Math.sqrt(Math.max(0, 1 - Math.pow((y - 700) / 700, 2))) * 700; return l ? 46 : 700 - w + 60; }, an = (y: number) => { const w = Math.sqrt(Math.max(0, 1 - Math.pow((y - 700) / 700, 2))) * 700; return w - 106; };
    for (let i = 0; i < 9; i++) { const y = 235 + i * 36; renglones(c, x0(y), y, an(y), 1, 23, i * 3 + l, '#2c241d'); } for (let i = 0; i < 8; i++) { const y = 940 + i * 36; renglones(c, x0(y), y, an(y), 1, 23, i * 5 + l + 40, '#2c241d'); }
    if (l) { c.fillStyle = PAPEL.azul; [0.35, 0.55, 0.48, 0.78, 1].forEach((q, j) => c.fillRect(70 + j * 104, 860 - q * 250, 72, q * 250)); } else if (o.puente === false) { [[0, 0.62, PAPEL.rosaHondo], [0.62, 0.86, PAPEL.azul], [0.86, 1, '#E9B44C']].forEach(([a, b, q]) => { c.fillStyle = q as string; c.beginPath(); c.moveTo(430, 735); c.arc(430, 735, 132, (a as number) * 2 * PI - PI / 2, (b as number) * 2 * PI - PI / 2); c.closePath(); c.fill(); }); c.fillStyle = '#FFF7E6'; c.beginPath(); c.arc(430, 735, 62, 0, 7); c.fill(); } else { c.fillStyle = PAPEL.rosaHondo; c.fillRect(130, 610, 540, 26); for (let j = 0; j < 4; j++) { const x = 152 + j * 124; c.beginPath(); c.moveTo(x, 636); c.lineTo(x + 124, 636); c.lineTo(x + 124, 850); c.lineTo(x + 108, 850); c.lineTo(x + 108, 742); c.arc(x + 62, 742, 46, 0, Math.PI, true); c.lineTo(x + 16, 850); c.lineTo(x, 850); c.closePath(); c.fill(); } } }));
  const media = (dcha: boolean) => { const ge = new THREE.CircleGeometry(R, 56, -PI / 2, PI), uv = ge.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) { const u = (uv.getX(i) - 0.5) * 2; uv.setX(i, dcha ? u : 1 - u); } return ge; }, ge = media(true), gi = media(false), ps: THREE.Mesh[] = [];
  for (let i = 0; i < n; i++) { const izq = i === n / 2, der = i === n / 2 - 1, m = malla(izq ? gi : ge, papel('#fff', { mapa: izq ? doble[0] : der ? doble[1] : tex[i % 6], paso: 0.62, luz: '#FFB45C', luzK: izq || der ? 0.03 : 0.08 })); ps.push(m); hojas.add(m); }
  const s = new THREE.Shape(); s.absarc(0, 0, R * 1.03, -PI / 2, PI / 2, false); s.closePath(); const tapas = [0, 1].map(() => { const m = malla(recorte(s, 0.012, 60), papel(PAPEL.rosa)); hojas.add(m); return m; });
  return { grupo, hojas, act: (g, t) => { const k = lim(eseExpo(lim((g + 1.0) / 1.25), 2.4)), to = 2 * PI * 0.985 * k, hu = 1.42 * k, pa = (to - hu) / n; ps.forEach((p, i) => { p.rotation.y = -((i + 0.5) * pa + (i >= n / 2 ? hu : 0)); p.position.x = 0.004; }); tapas[0].rotation.y = 0.012; tapas[1].rotation.y = -to - 0.012; hojas.rotation.y = to / 2 - PI / 2 + Math.sin(t * 0.7 + 0.6) * 0.16; } };
};
