// CineCaptions · By Cinema Productions
// montaje/estilo5_papel.ts — el material del Estilo 5: PAPEL. Libro abierto con luz dentro, hojas impresas que vuelan, puente de hojas, corro de gente y
// árbol recortados, casco con brote y globo de hojas. Geometría propia; los colores y los textos entran por parámetro. 1 unidad = 1000 px del vídeo.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { azar, lim, mez, suave } from './curvas';

export type Paleta5 = { papel: string; tinta: string; acento: string; petroleo: string; verde: string; luz: string };
export const P5: Paleta5 = { papel: '#F4EDE1', tinta: '#1B2A33', acento: '#F0523D', petroleo: '#1D4F63', verde: '#5E8F4E', luz: '#FFC48A' };

// ————— la hoja impresa (textura): titular, columnas de texto de verdad y una lámina —————
const FRASES = ['El agua que baja de la cordillera riega los cultivos del valle.', 'Compartir lo que se aprende hace crecer a toda la comunidad.', 'Cada dato abierto ayuda a cuidar mejor el territorio.', 'La información llega más lejos cuando circula de mano en mano.',
  'Medir, escribir y contar: así empieza un cambio.', 'Los bosques altos guardan la humedad de la montaña.', 'Un taller termina; lo aprendido sigue caminando.', 'Quien pregunta abre una puerta para los demás.'];
const LETRA_PAPEL = "SerifI,Georgia,'Yu Mincho','Segoe UI',serif";
const TITULOS = ['Agua', 'Bosques', 'Clima', 'Comunidad', 'Territorio', 'Saberes', 'Semillas', 'Montaña'];
// en el montaje automático, lo impreso son las palabras de ESE vídeo (ponerTexto); en el piloto, las de arriba
const IMPRESO = { titulos: TITULOS, frases: FRASES, juego: '' };
export const ponerTexto = (titulos?: string[], frases?: string[]) => { const ti = (titulos || []).filter(Boolean), fr = (frases || []).filter(Boolean); IMPRESO.titulos = ti.length ? ti : [' ']; IMPRESO.frases = fr.length ? fr : [ti.join(' ') || '·']; IMPRESO.juego = ti.join('|') + fr.length + (fr[0] || ''); };
const texturas = new Map<string, THREE.CanvasTexture>();
export const hojaImpresa = (n: number, P: Paleta5 = P5, W = 512, H = 716) => {
  const k = `${n}_${W}_${P.papel}${P.acento}${IMPRESO.juego}`, NT = IMPRESO.titulos.length, NF = IMPRESO.frases.length; const ya = texturas.get(k); if (ya) return ya;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const c = cv.getContext('2d')!, m = W * 0.1; const e = W / 512;
  c.fillStyle = P.papel; c.fillRect(0, 0, W, H);
  for (let i = 0; i < 900; i++) { c.fillStyle = `rgba(90,70,40,${0.012 + azar(n * 31 + i) * 0.02})`; c.fillRect(azar(i + n) * W, azar(i * 3.1 + n) * H, 1 + azar(i * 7) * 9 * e, 1); }      // fibra
  c.fillStyle = P.tinta; c.textBaseline = 'alphabetic'; { const tt = IMPRESO.titulos[n % NT]; c.font = `${62 * e}px ${LETRA_PAPEL}`; c.font = `${62 * e * Math.min(1, (W - 2 * m) / Math.max(1, c.measureText(tt).width))}px ${LETRA_PAPEL}`; c.fillText(tt, m, m + 50 * e); } c.fillStyle = P.acento; c.fillRect(m, m + 70 * e, 54 * e, 5 * e);
  let y = m + 108 * e; const lam = n % 3; const pinta = (x: number, w: number, y1: number, s0: number) => { c.font = `${15.5 * e}px ${LETRA_PAPEL}`; c.fillStyle = '#3a4249'; let s = s0, li = ''; const pal = () => IMPRESO.frases[(s++) % NF].split(' '); let q = pal();
    while (y < y1) { let tope = 40; while (tope-- > 0 && (!li || c.measureText(li + (q[0] || '')).width < w)) { li += (q.shift() || '') + ' '; if (!q.length) q = pal(); } c.fillText(li, x, y); li = ''; y += 21 * e; } };
  if (lam !== 1) { const h = H * 0.27, g = c.createLinearGradient(0, y, 0, y + h); const A = lam ? [P.petroleo, '#7fb2bd'] : [P.acento, '#f7b59b']; g.addColorStop(0, A[1]); g.addColorStop(1, A[0]); c.fillStyle = g; c.fillRect(m, y, W - 2 * m, h);
    c.save(); c.beginPath(); c.rect(m, y, W - 2 * m, h); c.clip(); c.fillStyle = 'rgba(255,250,235,.85)'; c.beginPath(); c.arc(W * (0.32 + azar(n) * 0.4), y + h * 0.36, 24 * e, 0, 7); c.fill();
    for (let j = 0; j < 3; j++) { c.fillStyle = `rgba(16,34,44,${0.28 + j * 0.24})`; c.beginPath(); c.moveTo(0, y + h); for (let x = 0; x <= W; x += 8) c.lineTo(x, y + h * (0.55 + j * 0.13) - Math.abs(Math.sin(x * 0.011 / e + n * 2 + j * 1.7)) * h * (0.32 - j * 0.07)); c.lineTo(W, y + h); c.fill(); } c.restore(); y += h + 32 * e; }
  const y0 = y, w = (W - 2 * m - 22 * e) / 2; pinta(m, w, H - m, n); y = y0; pinta(m + w + 22 * e, w, H - m, n + 3);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; texturas.set(k, t); return t;
};

// papel: mate, por las dos caras, y deja pasar algo de la luz que tiene detrás
export const papel = (o: { mapa?: THREE.Texture; color?: THREE.ColorRepresentation; pasa?: number; env?: number } = {}) => {
  const m = new THREE.MeshStandardMaterial({ color: o.color ?? '#ffffff', map: o.mapa ?? null, roughness: 0.92, metalness: 0, side: THREE.DoubleSide, envMapIntensity: o.env ?? 0.25, emissive: new THREE.Color(o.color ?? '#ffffff'), emissiveMap: o.mapa ?? null, emissiveIntensity: o.pasa ?? 0.0 });
  m.shadowSide = THREE.DoubleSide; return m;
};
// hoja suelta curvada: `rizo` = ángulo total que dobla (rad), `eje` = giro del pliegue
export const hojaCurva = (w: number, h: number, rizo = 0.6, eje = 0.3, nu = 14, nv = 18) => {
  const g = new THREE.PlaneGeometry(w, h, nu, nv), p = g.attributes.position as THREE.BufferAttribute, c = Math.cos(eje), s = Math.sin(eje), L = Math.hypot(w, h) / 2;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), u = x * c + y * s, v = -x * s + y * c, r = (2 * L) / Math.max(1e-3, Math.abs(rizo)), a = u / r, u2 = r * Math.sin(a), z = (r - r * Math.cos(a)) * Math.sign(rizo); p.setXYZ(i, u2 * c - v * s, u2 * s + v * c, z); }
  g.computeVertexNormals(); return g;
};

// ————— el libro abierto (mira hacia +y; el lomo va en z) —————
export const libro = (o: { ancho?: number; alto?: number; P?: Paleta5; tapa?: string } = {}) => {
  const P = o.P || P5, w = o.ancho ?? 0.3, h = o.alto ?? 0.4, g = new THREE.Group(), brillo: THREE.MeshStandardMaterial[] = [], NH = 13;
  const perfil = (x: number, k: number) => { const u = x / w; return (0.012 + 0.052 * k) * (0.55 + 0.75 * Math.pow(Math.sin(Math.PI * Math.min(1, 0.12 + u * 0.88)), 0.8)) * suave(u * 9 + 0.05) - 0.004 * u; };
  const alas: THREE.Group[] = [];                                    // cada mitad gira sobre el lomo: `abrir(0)` = de par en par
  for (const lado of [-1, 1]) {
    const ala = new THREE.Group(); ala.userData.lado = lado; alas.push(ala); g.add(ala);
    for (let j = 0; j < NH; j++) {
      const k = (j + 1) / NH, ge = new THREE.PlaneGeometry(w, h, 30, 1), p = ge.attributes.position as THREE.BufferAttribute, uv = ge.attributes.uv as THREE.BufferAttribute, an = w * (1 - 0.018 * (1 - k)) ;
      for (let i = 0; i < p.count; i++) { const u = p.getX(i) / w + 0.5, z = -p.getY(i); p.setXYZ(i, lado * u * an, perfil(u * w, k) + 0.002, z); uv.setX(i, lado > 0 ? u : 1 - u); }
      if (lado < 0) { const ix = ge.index!; for (let i = 0; i < ix.count; i += 3) { const a = ix.getX(i); ix.setX(i, ix.getX(i + 1)); ix.setX(i + 1, a); } }
      ge.computeVertexNormals(); const arriba = j === NH - 1, m = papel({ mapa: arriba ? hojaImpresa(lado > 0 ? 2 : 1, P, 1024, 1432) : undefined, color: arriba ? '#fff' : '#efe6d6', pasa: 0 }); if (arriba) brillo.push(m);
      const me = new THREE.Mesh(ge, m); me.castShadow = arriba || j === 0; me.receiveShadow = true; ala.add(me);
    }
    const s = new THREE.Shape(); const W2 = w + 0.014, H2 = h / 2 + 0.013, r = 0.012; s.moveTo(0, -H2); s.lineTo(W2 - r, -H2); s.quadraticCurveTo(W2, -H2, W2, -H2 + r); s.lineTo(W2, H2 - r); s.quadraticCurveTo(W2, H2, W2 - r, H2); s.lineTo(0, H2); s.closePath();
    const t = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: 0.007, bevelEnabled: true, bevelSize: 0.002, bevelThickness: 0.002, bevelSegments: 2 }), new THREE.MeshPhysicalMaterial({ color: o.tapa || P.acento, roughness: 0.62, envMapIntensity: 0.5, sheen: 0.4, sheenColor: new THREE.Color('#ffd0c0') }));
    t.rotation.set(-Math.PI / 2, 0, 0); if (lado < 0) t.rotation.set(-Math.PI / 2, 0, Math.PI); t.position.y = -0.010; t.castShadow = t.receiveShadow = true; ala.add(t);
  }
  return { grupo: g, abrir: (f: number) => alas.forEach(a => { a.rotation.z = a.userData.lado * f; }), brillo: (k: number, col: THREE.ColorRepresentation = P.luz) => brillo.forEach(m => { m.emissive.set(col); m.emissiveIntensity = k; }) };
};

// haz de luz vertical que sale del libro (aditivo, con polvo en el aire)
export const haz = (ancho: number, alto: number, color: string, orden = 120) => {
  const u = { c: { value: new THREE.Color(color) }, k: { value: 1 }, t: { value: 0 } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(ancho, alto), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, side: THREE.DoubleSide, uniforms: u, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 vUv; uniform vec3 c; uniform float k,t; void main(){ float y=vUv.y, x=(vUv.x-.5)*2.; float an=mix(.42,.98,y); float b=1.-smoothstep(an*.25,an,abs(x)); float r=.72+.28*sin(x*9./an+t*.7+1.3)*sin(x*21./an-t*.5); float a=b*b*r*pow(1.-y,1.9)*smoothstep(0.,.03,y); gl_FragColor=vec4(c*a*k,1.); }` }));
  m.renderOrder = orden; m.position.y = alto / 2; return { malla: m, u };
};
// polvo en suspensión: puntitos redondos con profundidad (se vuelven discos al desenfocar la lente)
export const polvo = (n: number, caja: [number, number, number], color: string, tam = 0.0035, sem = 1, orden = 130) => {
  const g = new THREE.InstancedMesh(new THREE.CircleGeometry(1, 10), new THREE.MeshBasicMaterial({ color: new THREE.Color(color), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, opacity: 0.8 }), n), o = new THREE.Object3D(); g.renderOrder = orden; g.frustumCulled = false;
  const act = (t: number, sube = 0.05) => { for (let i = 0; i < n; i++) { const a = azar(i * 1.7 + sem), b = azar(i * 2.9 + sem), c = azar(i * 4.3 + sem), y = (b + t * sube * (0.4 + a)) % 1; o.position.set((a - 0.5) * caja[0] + Math.sin(t * 0.6 + i) * 0.02, (y - 0.5) * caja[1], (c - 0.5) * caja[2]); o.scale.setScalar(Math.max(0.0021, tam * (0.4 + azar(i * 5.1) * 1.2))); /* nunca tan chico que la lente lo deje en puntitos sueltos */ o.updateMatrix(); g.setMatrixAt(i, o.matrix); } g.instanceMatrix.needsUpdate = true; };
  act(0); return { malla: g, act };
};

// ————— el casco con su brote (ingeniería + ambiental en un solo objeto) —————
export const cascoConBrote = (P: Paleta5 = P5) => {
  const g = new THREE.Group(), pl = new THREE.MeshPhysicalMaterial({ color: P.acento, roughness: 0.36, clearcoat: 0.55, clearcoatRoughness: 0.28, envMapIntensity: 0.75 });
  const R = 0.2, pts: THREE.Vector2[] = []; for (let i = 40; i >= 0; i--) { const a = (i / 40) * Math.PI / 2; pts.push(new THREE.Vector2(R * Math.pow(Math.sin(a), 0.92) + 1e-4, R * 0.98 * Math.pow(Math.cos(a), 0.86))); }
  const cu = new THREE.LatheGeometry(pts, 96), p = cu.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const h = y / R, ner = (c: number, w: number) => Math.exp(-Math.pow((x - c) / w, 2)) * suave((h - 0.12) * 3) * suave((1.02 - h) * 30 + 0.6); const e = 0.016 * ner(0, 0.02) + 0.008 * (ner(0.068, 0.012) + ner(-0.068, 0.012)); const n = new THREE.Vector3(x, y, z).normalize(); x += n.x * e; y += n.y * e; z += n.z * e; p.setXYZ(i, x * 0.93, y, z * 1.12); }
  cu.computeVertexNormals(); const cuerpo = new THREE.Mesh(cu, pl);
  const al = new THREE.Shape(); for (let i = 0; i <= 90; i++) { const a = (i / 90) * Math.PI * 2, vi = Math.max(0, Math.cos(a)), r = 1 + 0.045, rx = R * 0.93 * r + 0.006, rz = R * 1.12 * r + 0.006 + 0.075 * Math.pow(vi, 1.6); const x = Math.sin(a) * rx, z = Math.cos(a) * rz; if (i) al.lineTo(x, z); else al.moveTo(x, z); }
  const ala = new THREE.Mesh(new THREE.ExtrudeGeometry(al, { depth: 0.008, bevelEnabled: true, bevelSize: 0.005, bevelThickness: 0.005, bevelSegments: 4 }), pl); ala.rotation.x = Math.PI / 2; ala.position.y = 0.012;
  for (const m of [cuerpo, ala]) { m.castShadow = m.receiveShadow = true; g.add(m); }
  // el brote: tallo y hojas de papel verde
  const tallo = new THREE.Group(); tallo.position.y = R * 0.985; g.add(tallo);
  const curva = new THREE.CatmullRomCurve3([[0, -0.02, 0], [0.004, 0.05, 0.004], [-0.006, 0.12, 0.002], [0.006, 0.2, 0]].map(q => new THREE.Vector3(...(q as [number, number, number]))));
  const vt = new THREE.MeshStandardMaterial({ color: '#6f9a4f', roughness: 0.7, envMapIntensity: 0.4 }), ta = new THREE.Mesh(new THREE.TubeGeometry(curva, 30, 0.0052, 10), vt); ta.castShadow = true; tallo.add(ta);
  const tierra = new THREE.Mesh(new THREE.SphereGeometry(0.03, 24, 12, 0, 7, 0, Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#4a382c', roughness: 1 })); tierra.scale.set(1.25, 0.42, 1.25); tierra.position.y = 0.006; tierra.castShadow = tierra.receiveShadow = true; tallo.add(tierra);
  const hojas: THREE.Mesh[] = []; const H: [number, number, number, number][] = [[0.40, 1.25, 0.125, 1.05], [0.62, -1.75, 0.14, 1.0], [0.82, 1.9, 0.115, 0.85], [0.99, -1.1, 0.12, 0.62], [0.99, 1.45, 0.125, 0.5]];
  H.forEach(([u, gi, l, ca], i) => { const m = new THREE.Mesh(hojaVerde(0.52, 0.32), new THREE.MeshStandardMaterial({ color: i % 2 ? '#7fae58' : P.verde, vertexColors: true, roughness: 0.62, side: THREE.DoubleSide, envMapIntensity: 0.45 })); m.castShadow = m.receiveShadow = true; const pv = new THREE.Group(); pv.position.copy(curva.getPointAt(u)); pv.rotation.y = gi; m.rotation.x = ca; m.userData = { l, ca, i }; pv.add(m); tallo.add(pv); hojas.push(m); });
  const crecer = (k: number) => { tallo.scale.setScalar(Math.max(1e-3, mez(0.02, 1, lim(k * 1.6)))); hojas.forEach((m, i) => { const q = lim(k * 1.9 - 0.18 * i - 0.1), s = m.userData.l * Math.max(1e-3, q); m.scale.setScalar(s); m.rotation.x = mez(0.12, m.userData.ca, suave(q)); }); };
  const brisa = (t: number) => { tallo.rotation.z = 0.035 * Math.sin(t * 1.9); tallo.rotation.x = 0.02 * Math.sin(t * 1.3 + 1); hojas.forEach((m, i) => { m.rotation.x += 0.05 * Math.sin(t * 2.3 + i * 1.4); }); };
  crecer(1); return { grupo: g, crecer, brisa };
};
// hoja de planta plegada por el nervio (largo 1, crece hacia +y)
export const hojaVerde = (ancho = 0.5, comba = 0.3) => {
  const g = new THREE.PlaneGeometry(1, 1, 12, 26), p = g.attributes.position as THREE.BufferAttribute, col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) { const x = p.getX(i) * 2, y = p.getY(i) + 0.5, w = ancho * Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(y, 0.78))), 0.85), z = -comba * y * y + 0.26 * Math.abs(x) * w; p.setXYZ(i, x * w * 0.5, y, z); const v = 0.5 + 0.5 * Math.cos((y * 15 - Math.abs(x) * 4) * Math.PI), c = 0.82 + 0.16 * y + (Math.abs(x) < 0.09 ? 0.2 : 0) - 0.07 * v * Math.min(1, Math.abs(x) * 3); col.set([c, c, c * 0.97], i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.computeVertexNormals(); return g;
};

// ————— el corro de gente recortada en papel (lo social) y el árbol de papel (lo ambiental) —————
export const corro = (n = 9, R = 0.12, alto = 0.13, colores: string[] = ['#F4EDE1']) => {
  const g = new THREE.Group(), paso = (Math.PI * 2) / n, W = paso * R, NX = 26, NY = 40;
  // silueta de una persona con los brazos hacia las de al lado; se recorta en la textura y se curva la tira entera
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = Math.round((256 * alto) / W); const c = cv.getContext('2d')!, h = cv.height; c.fillStyle = '#fff'; c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = '#fff';
  c.beginPath(); c.arc(128, h * 0.135, h * 0.105, 0, 7); c.fill(); c.lineWidth = h * 0.075; c.beginPath(); c.moveTo(128, h * 0.34); c.quadraticCurveTo(60, h * 0.36, -8, h * 0.5); c.moveTo(128, h * 0.34); c.quadraticCurveTo(196, h * 0.36, 264, h * 0.5); c.stroke();
  c.beginPath(); c.moveTo(128 - h * 0.09, h * 0.3); c.lineTo(128 + h * 0.09, h * 0.3); c.lineTo(128 + h * 0.135, h * 0.68); c.lineTo(128 - h * 0.135, h * 0.68); c.closePath(); c.fill(); c.lineWidth = h * 0.03; c.stroke(); c.lineWidth = h * 0.085; c.beginPath(); c.moveTo(128 - h * 0.06, h * 0.66); c.lineTo(128 - h * 0.068, h * 0.95); c.moveTo(128 + h * 0.06, h * 0.66); c.lineTo(128 + h * 0.068, h * 0.95); c.stroke();
  const al = new THREE.CanvasTexture(cv); al.anisotropy = 8;
  for (let i = 0; i < n; i++) { const ge = new THREE.PlaneGeometry(W, alto, NX, 2), p = ge.attributes.position as THREE.BufferAttribute; for (let j = 0; j < p.count; j++) { const a = i * paso + (p.getX(j) / W) * paso, q = R + 0.012 * Math.cos((p.getX(j) / W) * Math.PI * 2); p.setXYZ(j, Math.sin(a) * q, p.getY(j) + alto / 2, Math.cos(a) * q); } ge.computeVertexNormals();
    const m = new THREE.MeshStandardMaterial({ color: colores[i % colores.length], alphaMap: al, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.9, envMapIntensity: 0.3 }); m.shadowSide = THREE.DoubleSide; const me = new THREE.Mesh(ge, m); me.castShadow = me.receiveShadow = true; g.add(me); }
  return g;
};
export const arbolPapel = (alto = 0.26, verdes: string[] = ['#5E8F4E', '#7FAE58', '#A9C97B', '#3F6B45'], n = 150) => {
  const g = new THREE.Group(), tr = new THREE.MeshStandardMaterial({ color: '#EADFCB', roughness: 0.9, envMapIntensity: 0.3 }), V = (x: number, y: number, z: number) => new THREE.Vector3(x * alto, y * alto, z * alto);
  const rama = (a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, r: number) => { const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([a, b, c]), 14, r * alto, 9), tr); m.castShadow = m.receiveShadow = true; g.add(m); };
  rama(V(0, 0, 0), V(0.02, 0.22, 0), V(-0.01, 0.5, 0), 0.035); rama(V(0, 0.34, 0), V(0.09, 0.46, 0.03), V(0.2, 0.62, 0.05), 0.017); rama(V(0, 0.3, 0), V(-0.1, 0.43, 0.02), V(-0.21, 0.56, -0.03), 0.017); rama(V(0, 0.45, 0), V(0.03, 0.6, -0.06), V(0.02, 0.78, -0.08), 0.016);
  const ho = hojaVerde(0.55, 0.22), centro = V(0, 0.68, 0), grupos: THREE.BufferGeometry[][] = verdes.map(() => []), o = new THREE.Object3D(); ho.deleteAttribute('color');
  for (let i = 0; i < n; i++) { const u = 1 - (2 * (i + 0.5)) / n, a = i * 2.39996, r = Math.sqrt(1 - u * u), bul = 0.86 + 0.2 * Math.sin(a * 2 + u * 4), d = new THREE.Vector3(r * Math.cos(a), u, r * Math.sin(a)); o.position.copy(centro).addScaledVector(d.clone().multiply(new THREE.Vector3(1.08, 0.86, 1.08)), alto * 0.3 * bul * (0.72 + 0.28 * azar(i))); o.up.set(0, 1, 0);
    o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().add(new THREE.Vector3((azar(i * 3) - 0.5) * 0.9, 0.25 + (azar(i * 5) - 0.5) * 0.7, (azar(i * 7) - 0.5) * 0.9)).normalize()); o.rotateY(azar(i * 11) * 6.3); o.scale.setScalar(alto * (0.15 + 0.08 * azar(i * 13))); o.updateMatrix(); const q = ho.clone(); q.applyMatrix4(o.matrix); grupos[i % verdes.length].push(q); }
  grupos.forEach((l, i) => { const m = new THREE.Mesh(mergeGeometries(l, false)!, new THREE.MeshStandardMaterial({ color: verdes[i], roughness: 0.8, side: THREE.DoubleSide, envMapIntensity: 0.35 })); (m.material as THREE.Material).shadowSide = THREE.DoubleSide; m.castShadow = m.receiveShadow = true; g.add(m); });
  return g;
};

// ————— piezas de los planos de concepto —————
export const ciclorama = (color: THREE.ColorRepresentation, suelo = -0.42, fondo = -1.6, rad = 0.9) => {        // suelo y pared sin esquina
  const pts: [number, number][] = [[3.2, 0]]; for (let i = 0; i <= 20; i++) { const a = (i / 20) * Math.PI / 2; pts.push([fondo + rad - rad * Math.sin(a), rad - rad * Math.cos(a)]); } pts.push([fondo, 5]);
  const g = new THREE.PlaneGeometry(1, 1, 1, pts.length - 1), p = g.attributes.position as THREE.BufferAttribute; for (let i = 0; i < pts.length; i++) for (let k = 0; k < 2; k++) p.setXYZ(i * 2 + k, k ? 6 : -6, pts[i][1] + suelo, pts[i][0]); g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color, roughness: 1, side: THREE.DoubleSide, envMapIntensity: 0 })); m.receiveShadow = true; return m;
};
export type Vuelo = { p: THREE.Vector3; r: THREE.Euler; s?: number };
// un montón de hojas impresas (unas pocas formas y texturas repetidas): `pon` dice dónde está cada una en cada instante
export const hojas = (n: number, o: { w?: number; h?: number; P?: Paleta5; rizo?: number; pasa?: number; variantes?: number; sombra?: boolean } = {}) => {
  const V = o.variantes ?? 5, w = o.w ?? 0.15, h = o.h ?? 0.21, g = new THREE.Group(), mallas: THREE.InstancedMesh[] = [], d = new THREE.Object3D(), mats: THREE.MeshStandardMaterial[] = [];
  for (let v = 0; v < V; v++) { const m = papel({ mapa: hojaImpresa(v, o.P || P5), pasa: o.pasa ?? 0.06 }), q = new THREE.InstancedMesh(hojaCurva(w, h, (o.rizo ?? 0.7) * (v % 2 ? 1 : -0.8) * (0.7 + 0.5 * azar(v + 3)), 0.25 + v * 0.5), m, Math.ceil(n / V)); q.castShadow = q.receiveShadow = o.sombra !== false; q.frustumCulled = false; g.add(q); mallas.push(q); mats.push(m); }
  const pon = (f: (i: number, v: { p: THREE.Vector3; r: THREE.Euler; s: number; q?: THREE.Quaternion }) => void) => { const e = { p: new THREE.Vector3(), r: new THREE.Euler(), s: 1, q: undefined as THREE.Quaternion | undefined };
    for (let v = 0; v < V; v++) { const m = mallas[v]; for (let j = 0; j < m.count; j++) { const i = j * V + v; e.s = i < n ? 1 : 0; e.q = undefined; e.r.set(0, 0, 0); if (i < n) f(i, e); d.position.copy(e.p); if (e.q) d.quaternion.copy(e.q); else d.rotation.copy(e.r); d.scale.setScalar(Math.max(1e-5, e.s)); d.updateMatrix(); m.setMatrixAt(j, d.matrix); } m.instanceMatrix.needsUpdate = true; } };
  return { grupo: g, pon, luz: (k: number, c: THREE.ColorRepresentation = '#ffffff') => mats.forEach(m => { m.emissive.set(c); m.emissiveIntensity = k; }) };
};
// pilas de libros cerrados (las torres del puente)
export const pilas = (sitios: { x: number; z: number; y0: number; y1: number; w: number; d: number }[], P: Paleta5 = P5) => {
  const g = new THREE.Group(), L: { x: number; y: number; z: number; w: number; h: number; d: number; r: number; c: number }[] = [];
  sitios.forEach((s, k) => { let y = s.y0, i = 0; while (y < s.y1) { const h = 0.034 + 0.034 * azar(k * 17 + i), e = 1 - 0.13 * azar(k * 5 + i * 3); L.push({ x: s.x + (azar(i * 7 + k) - 0.5) * 0.014, y: y + h / 2, z: s.z + (azar(i * 9 + k) - 0.5) * 0.014, w: s.w * e, h, d: s.d * e, r: (azar(i * 13 + k) - 0.5) * 0.26, c: Math.floor(azar(i * 3.7 + k * 1.3) * 6) }); y += h; i++; } });
  const cols = [P.petroleo, '#C9BFAE', P.acento, '#16323F', '#E9DFCE', '#2F6B7C'], o = new THREE.Object3D(), pag = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: '#efe5d3', roughness: 0.95, envMapIntensity: 0.3 }), L.length);
  const tap = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ roughness: 0.7, envMapIntensity: 0.4 }), L.length * 3);
  L.forEach((l, i) => { o.rotation.set(0, l.r, 0); o.position.set(l.x, l.y, l.z); o.scale.set(l.w * 0.95, l.h * 0.8, l.d * 0.95); o.updateMatrix(); pag.setMatrixAt(i, o.matrix); const c = new THREE.Color(cols[l.c]);
    for (let k = 0; k < 3; k++) { o.position.set(l.x, l.y, l.z); if (k < 2) { o.position.y += (k ? 1 : -1) * l.h * 0.44; o.scale.set(l.w, l.h * 0.12, l.d); } else { o.translateZ(l.d * 0.485); o.scale.set(l.w, l.h * 0.98, l.d * 0.03); if (azar(i * 5.3) < 0.45) { o.position.set(l.x, l.y, l.z); o.translateZ(-l.d * 0.485); } } o.updateMatrix(); tap.setMatrixAt(i * 3 + k, o.matrix); tap.setColorAt(i * 3 + k, c); } });
  for (const m of [pag, tap]) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; g.add(m); } return g;
};
