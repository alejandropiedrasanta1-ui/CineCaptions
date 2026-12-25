// CineCaptions · By Cinema Productions
// montaje/papel2.ts — Estilo 2 «ensayo cinematográfico»: papel de verdad (fibra, canto, luz que lo atraviesa), letras recortadas, luz de ventana y los objetos.
import * as THREE from 'three';
import { Cam, U, VH, VW } from './motor';
import { azar, lim, mez, muelle, sale, suave, suave5 } from './curvas';

export const PAPEL = { crema: '#F2EADC', blanco: '#FBF7EF', kraft: '#D9C4A3', tinta: '#26211D', rosa: '#F0709F', rosaHondo: '#D94C82', azul: '#4E8FD0', azulHondo: '#1F4F8F', cielo: '#A9CDEB', salvia: '#8FAE7C', verde: '#4F7A54', oro: '#F2B84B', noche: '#1C2A49' };

// ——— material: difuso, con fibra, y deja pasar un poco de luz por detrás ———
let _fib: THREE.Texture | null = null;
const fibra = () => { if (_fib) return _fib; const n = 512, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d')!; g.fillStyle = '#808080'; g.fillRect(0, 0, n, n);
  const im = g.getImageData(0, 0, n, n); for (let i = 0; i < n * n; i++) { const v = 128 + (azar(i * 0.731) - 0.5) * 46; im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; } g.putImageData(im, 0, 0);
  g.lineWidth = 0.8; for (let i = 0; i < 1500; i++) { const x = azar(i) * n, y = azar(i + 9000) * n, a = azar(i + 5000) * 6.28, l = 5 + azar(i + 700) * 20; g.strokeStyle = azar(i + 33) > 0.5 ? 'rgba(210,210,210,.30)' : 'rgba(50,50,50,.26)'; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a) * l * 0.5 + 3, y + Math.sin(a) * l * 0.5, x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
  _fib = new THREE.CanvasTexture(c); _fib.wrapS = _fib.wrapT = THREE.RepeatWrapping; _fib.generateMipmaps = true; _fib.minFilter = THREE.LinearMipmapLinearFilter; _fib.anisotropy = 4; return _fib; };
export type OpPapel = { paso?: number; fib?: number; mapa?: THREE.Texture | null; corte?: number; luz?: THREE.ColorRepresentation; luzK?: number };
export const papel = (color: THREE.ColorRepresentation, o: OpPapel = {}) => {
  const m = new THREE.MeshLambertMaterial({ color, side: THREE.DoubleSide, map: o.mapa || null, alphaTest: o.corte || 0, emissive: o.luz || '#000', emissiveIntensity: o.luzK ?? 1 });
  const paso = o.paso ?? 0.28, fib = o.fib ?? 0.55;
  m.onBeforeCompile = s => { s.uniforms.fibra = { value: fibra() };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMun; varying vec3 vNM;').replace('#include <project_vertex>', '#include <project_vertex>\nvMun = (vec4(transformed,1.)).xyz; vNM = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vMun; varying vec3 vNM; uniform sampler2D fibra;')
      .replace('#include <color_fragment>', `#include <color_fragment>\n{ vec3 an = abs(vNM); vec2 q = an.x > max(an.y,an.z) ? vMun.yz : an.y > an.z ? vMun.xz : vMun.xy; float f = texture2D(fibra, q*2.3).r*.6 + texture2D(fibra, q*.61+.37).r*.4; diffuseColor.rgb *= 1. + (f-.5)*${fib.toFixed(3)}; }`)
      .replace('#include <lights_lambert_pars_fragment>', THREE.ShaderChunk.lights_lambert_pars_fragment.replace('float dotNL = saturate( dot( geometryNormal, directLight.direction ) );', `float dn = dot( geometryNormal, directLight.direction ); float dotNL = saturate(dn) + ${paso.toFixed(3)}*saturate(-dn);`)); };
  m.customProgramCacheKey = () => `papel${paso}_${fib}`; return m;
};
const conSombra = (m: THREE.Mesh, da = true, recibe = true) => { m.castShadow = da; m.receiveShadow = recibe; return m; };
export const malla = (g: THREE.BufferGeometry, m: THREE.Material, da = true, recibe = true) => conSombra(new THREE.Mesh(g, m), da, recibe);
export const hoja = (w: number, h: number, color: string, o: OpPapel & { canto?: number } = {}) => malla(o.canto ? new THREE.BoxGeometry(w, h, o.canto) : new THREE.PlaneGeometry(w, h), papel(color, o));
export const recorte = (s: THREE.Shape, canto = 0.006, seg = 24) => { const g = new THREE.ExtrudeGeometry(s, { depth: canto, bevelEnabled: false, curveSegments: seg }); g.translate(0, 0, -canto / 2); return g; };
// un dibujo a tinta sobre el papel
export const lamina = (w: number, h: number, f: (c: CanvasRenderingContext2D) => void, fondo = '#fff', q = 1) => { const c = document.createElement('canvas'); c.width = Math.round(w * q); c.height = Math.round(h * q); const g = c.getContext('2d')!; g.scale(q, q); g.fillStyle = fondo; g.fillRect(0, 0, w, h); f(g);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8; return t; };

// ——— letra recortada en papel, con canto y sombra ———
export const letraPapel = (texto: string, o: { fuente: string; alto: number; color: string; estira?: number; capas?: number; canto?: number; aprieta?: number; paso?: number; luz?: string; luzK?: number }) => {
  const T = 420, m = document.createElement('canvas').getContext('2d')!; m.font = `${T}px ${o.fuente}`; const ap = (o.aprieta || 0) * T, me = m.measureText(texto), cap = m.measureText('H').actualBoundingBoxAscent;
  let x = 0; const pos = [...texto].map((c, i, v) => { const h = m.measureText(v.slice(0, i + 1).join('')).width; const p = h - m.measureText(c).width + ap * i; x = h + ap * i; return p; });
  const pad = T * 0.3, sube = Math.max(me.actualBoundingBoxAscent, cap) + pad, baja = me.actualBoundingBoxDescent + pad, W = x + pad * 2, H = sube + baja, q = Math.min(1, 3600 / W);
  const c = document.createElement('canvas'); c.width = W * q; c.height = H * q; const g = c.getContext('2d')!; g.scale(q, q); g.font = m.font; g.fillStyle = '#fff'; [...texto].forEach((ch, i) => g.fillText(ch, pad + pos[i], sube));
  const im = g.getImageData(0, 0, c.width, c.height); if (im) { for (let i = 0; i < im.data.length; i += 4) { im.data[i] = im.data[i + 1] = im.data[i + 2] = 255; } g.putImageData(im, 0, 0); }      // (sin lienzo de verdad, en la prueba en seco, no hay píxeles)
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; t.premultiplyAlpha = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8;
  const k = o.alto / cap, es = o.estira || 1, grupo = new THREE.Group(), n = o.capas ?? 5, ca = o.canto ?? 0.016, ge = new THREE.PlaneGeometry(W * k, H * k * es);
  const frente = papel(o.color, { mapa: t, corte: 0.5, paso: o.paso ?? 0.25, luz: o.luz, luzK: o.luzK }), canto = papel(new THREE.Color(o.color).multiplyScalar(0.72), { mapa: t, corte: 0.5 });
  for (let i = 0; i < n; i++) { const l = malla(ge, i === n - 1 ? frente : canto); l.position.set(0, (sube - H / 2) * k * es, (i / Math.max(1, n - 1)) * ca); grupo.add(l); }
  return { grupo, ancho: x * k, frente, alto: o.alto * es };                      // y = 0: la línea base; centrada en x
};

// ——— la luz de la ventana: travesaños y hojas de un árbol, fuera de cuadro, que solo echan sombra ———
export const ventana = (dir: [number, number, number], o: { dist?: number; barras?: number; hojas?: number; centro?: [number, number, number]; hueco?: number; semilla?: number; giro?: number } = {}) => {
  const g = new THREE.Group(), mat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide }), d = new THREE.Vector3(...dir).normalize(), c = new THREE.Vector3(...(o.centro || [0, 0, 0]));
  g.position.copy(c).addScaledVector(d, o.dist ?? 3.4); g.lookAt(c); const dentro = new THREE.Group(); dentro.rotation.z = o.giro ?? 0.12; g.add(dentro); const S = o.semilla ?? 1, hu = o.hueco ?? 0.62, ramas: THREE.Group[] = [];
  const pon = (ge: THREE.BufferGeometry) => { const m = new THREE.Mesh(ge, mat); m.castShadow = true; m.renderOrder = -10; m.userData.siempre = true; return m; };
  if (o.barras !== 0) for (let i = -3; i <= 3; i++) { const v = pon(new THREE.PlaneGeometry(0.05, 6)); v.position.x = i * hu; dentro.add(v); const h = pon(new THREE.PlaneGeometry(6, 0.05)); h.position.y = i * hu * 1.35; dentro.add(h); }
  const n = o.hojas ?? 26, s = new THREE.Shape(); s.moveTo(0, 0); s.quadraticCurveTo(0.075, 0.10, 0, 0.27); s.quadraticCurveTo(-0.075, 0.10, 0, 0); const ho = new THREE.ShapeGeometry(s, 8);
  for (let r = 0; r < Math.ceil(n / 9); r++) { const ra = new THREE.Group(); ra.position.set(-1.6 + azar(S + r) * 1.0, 1.3 - azar(S + r + 40) * 1.6, 0.25 + r * 0.12); ra.rotation.z = -1.1 - azar(S + r + 9) * 0.6; const ta = pon(new THREE.PlaneGeometry(0.014, 1.9)); ta.position.y = 0.95; ra.add(ta);
    for (let i = 0; i < 9; i++) { const l = pon(ho); l.position.y = 0.25 + i * 0.19; l.rotation.z = (i % 2 ? 1 : -1) * (0.75 + azar(S + i * 3 + r) * 0.4); l.scale.setScalar(1.25 - i * 0.05); ra.add(l); } ramas.push(ra); dentro.add(ra); }
  return { grupo: g, viento: (t: number) => ramas.forEach((r, i) => { r.rotation.z = -1.1 - azar(S + i + 9) * 0.6 + Math.sin(t * 0.9 + i * 1.7) * 0.05 + Math.sin(t * 2.1 + i) * 0.018; r.children.forEach((l, j) => { if (j) l.rotation.x = Math.sin(t * 2.6 + j * 1.3 + i) * 0.25; }); }) };
};

// ——— pantalla ↔ mundo con cámara girada: deja `o` mirando a la cámara en el px (sx, sy), a la distancia de foco ———
const _e = new THREE.Euler(), _o = new THREE.Object3D();
export const anclar = (o: THREE.Object3D, c: Cam, sx: number, sy: number, foco = 0, k = 1) => {
  const tan = Math.tan(((c.fov || 28) * Math.PI) / 360), d = VH / U / 2 / c.s / tan, ob = new THREE.Vector3((c.cx - VW / 2) / U, (VH / 2 - c.cy) / U, 0);
  const dir = new THREE.Vector3(0, 0, 1).applyEuler(_e.set(-(c.pitch || 0) * Math.PI / 180, (c.yaw || 0) * Math.PI / 180, 0, 'YXZ'));
  _o.position.copy(ob).addScaledVector(dir, d); _o.up.set(0, 1, 0); const m = new THREE.Matrix4().lookAt(_o.position, ob, _o.up); _o.quaternion.setFromRotationMatrix(m); _o.rotateZ(((c.giro || 0) * Math.PI) / 180);
  const f = d - foco, px = (f * 2 * tan) / VH; o.quaternion.copy(_o.quaternion); o.position.set((sx - VW / 2) * px, (VH / 2 - sy) * px, -f).applyQuaternion(_o.quaternion).add(_o.position); o.scale.setScalar(px * U * k); return o;
};

// texto pequeño «impreso»: renglones de verdad (palabras del propio vídeo), para hojas y tableros
let DICE = ['conocimiento', 'aprendido', 'en', 'el', 'taller', 'ingeniería', 'ambiental', 'aplicar', 'puentes', 'de', 'información', 'justicia', 'social', 'y', 'ambiental', 'expandir', 'la', 'data', 'dentro'];
export const imprime = (p: string[]) => { if (p.length > 3) DICE = p; };      // el montaje automático pone aquí lo que se dice en ESE vídeo
export const renglones = (c: CanvasRenderingContext2D, x: number, y: number, w: number, n: number, tam: number, s = 0, color = '#3a342e', fuente = 'PopL') => {
  const P = DICE, m = P.length;
  c.fillStyle = color; c.font = `${tam}px ${fuente}`; c.textBaseline = 'alphabetic'; let k = Math.floor(azar(s) * m);
  for (let i = 0; i < n; i++) { let l = ''; const mx = i === n - 1 ? w * 0.6 : w; for (;;) { const q = l ? l + ' ' + P[k % m] : P[k % m]; if (c.measureText(q).width > mx) break; l = q; k++; } c.fillText(l, x, y + i * tam * 1.55); }
};
