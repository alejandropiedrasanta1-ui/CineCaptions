// CineCaptions · By Cinema Productions
// montaje/fuente67.ts — lee un .ttf (sin red ni librerías) y da sus letras como formas de three.js: letra con cuerpo en 3D (Estilos 6 y 7).
import * as THREE from 'three';

type Punto = { x: number; y: number; on: boolean };
export class Ttf {
  d: DataView; tab: Record<string, number> = {}; em: number; largo: boolean; nh: number; mapa = new Map<number, number>();
  constructor(b: ArrayBuffer) {
    const d = (this.d = new DataView(b)), n = d.getUint16(4);
    for (let i = 0; i < n; i++) { const o = 12 + i * 16; this.tab[String.fromCharCode(d.getUint8(o), d.getUint8(o + 1), d.getUint8(o + 2), d.getUint8(o + 3))] = d.getUint32(o + 8); }
    this.em = d.getUint16(this.tab.head + 18); this.largo = d.getInt16(this.tab.head + 50) === 1; this.nh = d.getUint16(this.tab.hhea + 34);
    const c = this.tab.cmap, k = d.getUint16(c + 2);
    for (let i = 0; i < k; i++) { const s = c + d.getUint32(c + 4 + i * 8 + 4); if (d.getUint16(s) !== 4) continue;
      const m = d.getUint16(s + 6) / 2;
      for (let j = 0; j < m; j++) { const fin = d.getUint16(s + 14 + j * 2), ini = d.getUint16(s + 16 + m * 2 + j * 2), del = d.getInt16(s + 16 + m * 4 + j * 2), po = s + 16 + m * 6 + j * 2, ro = d.getUint16(po);
        for (let q = ini; q <= fin && q < 0xffff; q++) { let g = 0; if (!ro) g = (q + del) & 0xffff; else { g = d.getUint16(po + ro + (q - ini) * 2); if (g) g = (g + del) & 0xffff; } if (g) this.mapa.set(q, g); } }
      break; }
  }
  avance(g: number) { return this.d.getUint16(this.tab.hmtx + Math.min(g, this.nh - 1) * 4); }
  contornos(g: number, prof = 0): Punto[][] {
    const d = this.d, l = this.tab.loca, a = this.largo ? d.getUint32(l + g * 4) : d.getUint16(l + g * 2) * 2, z = this.largo ? d.getUint32(l + g * 4 + 4) : d.getUint16(l + g * 2 + 2) * 2;
    if (a === z || prof > 4) return [];
    let p = this.tab.glyf + a; const nc = d.getInt16(p); p += 10;
    if (nc < 0) { const r: Punto[][] = []; for (;;) { const f = d.getUint16(p), h = d.getUint16(p + 2); p += 4; let dx = 0, dy = 0, m = [1, 0, 0, 1];
        if (f & 1) { dx = d.getInt16(p); dy = d.getInt16(p + 2); p += 4; } else { dx = d.getInt8(p); dy = d.getInt8(p + 1); p += 2; }
        const e = () => { const v = d.getInt16(p) / 16384; p += 2; return v; };
        if (f & 8) { const s = e(); m = [s, 0, 0, s]; } else if (f & 0x40) { m = [e(), 0, 0, 1]; m[3] = e(); } else if (f & 0x80) m = [e(), e(), e(), e()];
        for (const c of this.contornos(h, prof + 1)) r.push(c.map(q => ({ x: q.x * m[0] + q.y * m[2] + dx, y: q.x * m[1] + q.y * m[3] + dy, on: q.on })));
        if (!(f & 0x20)) break; } return r; }
    const fin: number[] = []; for (let i = 0; i < nc; i++) { fin.push(d.getUint16(p)); p += 2; }
    p += 2 + d.getUint16(p); const n = fin[nc - 1] + 1, fl: number[] = [];
    while (fl.length < n) { const f = d.getUint8(p++); fl.push(f); if (f & 8) { let r = d.getUint8(p++); while (r--) fl.push(f); } }
    const lee = (corto: number, igual: number) => { let v = 0; return fl.map(f => { if (f & corto) { const b = d.getUint8(p++); v += f & igual ? b : -b; } else if (!(f & igual)) { v += d.getInt16(p); p += 2; } return v; }); };
    const xs = lee(2, 16), ys = lee(4, 32), r: Punto[][] = []; let i0 = 0;
    for (const e of fin) { const c: Punto[] = []; for (let i = i0; i <= e; i++) c.push({ x: xs[i], y: ys[i], on: !!(fl[i] & 1) }); r.push(c); i0 = e + 1; }
    return r;
  }
  // las formas de una letra, a `tam` por eme, con su avance
  letra(ch: string, tam: number, estira = 1): { formas: THREE.Shape[]; avance: number } {
    const g = this.mapa.get(ch.codePointAt(0)!) || 0, k = tam / this.em, sp = new THREE.ShapePath();
    for (const c of this.contornos(g)) { if (c.length < 2) continue;
      const m = (a: Punto, b: Punto) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, on: true }), X = (q: Punto) => q.x * k, Y = (q: Punto) => q.y * k * estira;
      let i0 = c.findIndex(q => q.on), pts = c; if (i0 < 0) { pts = [m(c[0], c[c.length - 1]), ...c]; i0 = 0; }
      const o = [...pts.slice(i0), ...pts.slice(0, i0)]; sp.moveTo(X(o[0]), Y(o[0]));
      for (let i = 1; i <= o.length; i++) { const q = o[i % o.length]; if (q.on) { sp.lineTo(X(q), Y(q)); continue; } const s = o[(i + 1) % o.length], f = s.on ? s : m(q, s); sp.quadraticCurveTo(X(q), Y(q), X(f), Y(f)); if (s.on) i++; }
    }
    return { formas: sp.toShapes(false), avance: this.avance(g) * k };
  }
}
const cache = new Map<string, Promise<Ttf>>();
export const leerTtf = (url: string) => { if (!cache.has(url)) cache.set(url, fetch(url).then(r => { if (!r.ok) throw new Error(url); return r.arrayBuffer(); }).then(b => new Ttf(b))); return cache.get(url)!; };
// una palabra con cuerpo: cada letra es una malla; el grupo queda centrado en x, con la línea base en y = 0 y la cara de delante en z = 0
export const palabra3D = (f: Ttf, texto: string, o: { tam: number; estira?: number; hondo: number; aprieta?: number; bisel?: number; material: THREE.Material | THREE.Material[]; curvas?: number; reserva?: string }) => {
  const g = new THREE.Group(), l: THREE.Mesh[] = []; let x = 0; const bi = o.bisel ?? o.tam * 0.012;
  // un alfabeto que esta fuente no tiene: cada letra es una losa maciza con su signo pintado delante (con la letra de reserva)
  if (o.reserva && [...texto].some(ch => ch !== ' ' && !f.mapa.get(ch.codePointAt(0)!))) { const H = o.tam * 0.73 * (o.estira || 1), an = o.tam * 0.62, [cara, lado] = Array.isArray(o.material) ? o.material : [o.material, o.material];
    for (const ch of texto) { if (ch !== ' ') { const b = new THREE.Mesh(new THREE.BoxGeometry(an, H, o.hondo), [lado, lado, lado, lado, cara, lado]), c = document.createElement('canvas'); c.width = 256; c.height = Math.min(1024, Math.round((256 * H) / an)); const q = c.getContext('2d')!; q.fillStyle = '#fff'; q.textAlign = 'center'; q.textBaseline = 'middle'; q.font = `200px ${o.reserva}`; q.fillText(ch, 128, c.height / 2); const s = new THREE.Mesh(new THREE.PlaneGeometry(an * 0.94, H * 0.94), new THREE.MeshLambertMaterial({ color: '#0E0C0D', alphaMap: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }));
      s.position.z = o.hondo / 2 + 0.002; b.add(s); b.geometry.translate(0, H / 2, -o.hondo / 2); s.position.y = H / 2; s.position.z = 0.002; b.castShadow = b.receiveShadow = true; b.position.x = x + an / 2; b.userData.ancho = an; g.add(b); l.push(b); } x += an + (o.aprieta || 0) + o.tam * 0.05; }
    const W = x; l.forEach(m => { m.position.x -= W / 2; m.userData.x0 = m.position.x; }); return { grupo: g, letras: l, ancho: W }; }
  for (const ch of texto) { const { formas, avance } = f.letra(ch, o.tam, o.estira);
    if (formas.length) { const ge = new THREE.ExtrudeGeometry(formas, { depth: o.hondo - bi * 2, bevelEnabled: bi > 0, bevelThickness: bi, bevelSize: bi, bevelOffset: -bi, bevelSegments: 2, curveSegments: o.curvas ?? 8 });
      ge.translate(-avance / 2, 0, -o.hondo + bi); const m = new THREE.Mesh(ge, o.material); m.castShadow = m.receiveShadow = true; m.position.x = x + avance / 2; m.userData.ancho = avance; g.add(m); l.push(m); }
    x += avance + (o.aprieta || 0); }
  const W = x - (o.aprieta || 0); l.forEach(m => { m.position.x -= W / 2; m.userData.x0 = m.position.x; });
  return { grupo: g, letras: l, ancho: W };
};
