// CineCaptions · By Cinema Productions
// montaje/modelos.ts — objetos 3D suaves del montaje PRO hechos con geometría propia (nada de bancos): bombilla, engranaje, hoja, libro, puente…
// Los colores entran por parámetro. 1 unidad = 1000 px del vídeo.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { Font } from 'three/examples/jsm/loaders/FontLoader.js';
import { TextGeometry } from 'three/examples/jsm/geometries/TextGeometry.js';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { G } from './motor';

export const mate = (color: THREE.ColorRepresentation, rug = 0.55, metal = 0, env = 0.5) => new THREE.MeshPhysicalMaterial({ color, roughness: rug, metalness: metal, envMapIntensity: env, clearcoat: metal ? 0 : 0.25, clearcoatRoughness: 0.35 });
export const luzMat = (color: THREE.ColorRepresentation, k = 1) => { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k), toneMapped: false }); return m; };
export const redondo = (w: number, h: number, d: number, r = 0.02, s = 5) => new RoundedBoxGeometry(w, h, d, s, r);

// el estudio que se refleja en los materiales: cajas de luz sobre un fondo de color
export const entorno = (r: THREE.WebGLRenderer, o: { fondo: THREE.ColorRepresentation; cajas: { dir: [number, number, number]; tam: [number, number]; color: THREE.ColorRepresentation; k: number }[]; suelo?: THREE.ColorRepresentation }) => {
  const e = new THREE.Scene(), b = new THREE.Mesh(new THREE.SphereGeometry(20, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { a: { value: new THREE.Color(o.fondo) }, b: { value: new THREE.Color(o.suelo || o.fondo) } },
    vertexShader: 'varying vec3 p; void main(){ p=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec3 p; uniform vec3 a,b; void main(){ gl_FragColor=vec4(mix(b,a,smoothstep(-.35,.45,p.y)),1.); }' }));
  e.add(b);
  for (const c of o.cajas) { const m = new THREE.Mesh(new THREE.PlaneGeometry(...c.tam), new THREE.MeshBasicMaterial({ color: new THREE.Color(c.color).multiplyScalar(c.k), side: THREE.DoubleSide, toneMapped: false })); m.position.set(...c.dir).normalize().multiplyScalar(9); m.lookAt(0, 0, 0); e.add(m); }
  const g = new THREE.PMREMGenerator(r), t = g.fromScene(e, 0.015).texture; g.dispose(); return t;
};

// el reflejo del estudio, material a material (con scene.environment three.js no hace caso de envMapIntensity y todo quedaba lavado)
export const vestir = (escena: THREE.Scene) => { const t = escena.environment; escena.environment = null; escena.traverse(o => { const m = (o as THREE.Mesh).material; (Array.isArray(m) ? m : m ? [m] : []).forEach(x => { if ((x as THREE.MeshStandardMaterial).isMeshStandardMaterial) (x as THREE.MeshStandardMaterial).envMap = t; }); }); return escena; };

// vidrio de estudio: reflejos de dos cajas de luz, borde que refracta lo de detrás y tinte; `luz` = cuánto brilla por dentro
export const vidrio = (o: { tinte?: THREE.ColorRepresentation; borde?: THREE.ColorRepresentation; orden?: number; cuerpo?: number } = {}) => {
  const u = { ambiente: G.ambiente, res: G.res, tinte: { value: new THREE.Color(o.tinte || '#ffffff') }, borde: { value: new THREE.Color(o.borde || '#ffffff') }, luz: { value: 0 }, luzCol: { value: new THREE.Color('#F4FF9A') }, cuerpo: { value: o.cuerpo ?? 0.16 }, solido: { value: 0 }, opac: { value: 1 } };
  const m = new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, toneMapped: false, side: THREE.FrontSide,
    vertexShader: 'varying vec3 n, v; void main(){ vec4 p = modelViewMatrix*vec4(position,1.); n = normalize(normalMatrix*normal); v = normalize(-p.xyz); gl_Position = projectionMatrix*p; }',
    fragmentShader: `varying vec3 n, v; uniform sampler2D ambiente; uniform vec2 res; uniform vec3 tinte, borde, luzCol; uniform float luz, cuerpo, solido, opac;
      float caja(vec3 r, vec3 d, vec3 x, vec2 t){ vec3 y = cross(d,x); float k = dot(r,d); if (k<.05) return 0.; vec2 p = vec2(dot(r,x),dot(r,y))/k; vec2 q = smoothstep(t+.05, t-.05, abs(p)); return q.x*q.y; }
      void main(){ vec3 N = normalize(n), V = normalize(v), R = reflect(-V, N); float f = pow(1.-max(0.,dot(N,V)), 2.6);
        vec2 p = gl_FragCoord.xy/res; vec3 det = textureLod(ambiente, p - N.xy*(.05+.10*f), 1.+f*2.).rgb*tinte;
        float a = caja(R, normalize(vec3(-.75,.55,.45)), normalize(vec3(.5,.0,.83)), vec2(.36,.75)), b = caja(R, normalize(vec3(.9,.1,.35)), normalize(vec3(-.36,0.,.93)), vec2(.13,.9)), c = caja(R, normalize(vec3(.1,.95,.3)), vec3(1.,0.,0.), vec2(.5,.16));
        vec3 col = det*(1.-.35*f) + borde*f*.55 + vec3(1.)*(a*.85+b*.5+c*.22); 
        col += luzCol*luz*(.55*pow(max(0.,dot(N,V)),1.6) + .5*f);
        col = mix(col, luzCol*(1.15-.55*f)+vec3(1.)*(a*.5+c*.4), min(1.,luz)*solido);                  // sobre fondo claro la luz es color, no blanco
        float al = clamp(cuerpo + min(1.,luz)*solido + f*.85 + (a+b+c*.35)*.8 + luz*.45, 0., 1.);
        gl_FragColor = vec4(col, al*opac); }` });
  return { m, u };
};

export type Bombilla = { grupo: THREE.Group; encender: (k: number) => void };
export const bombilla = (o: { alto: number; luz?: THREE.ColorRepresentation; metal?: THREE.ColorRepresentation; orden?: number; solido?: number }): Bombilla => {
  const fuera = new THREE.Group(), g = new THREE.Group(), e = o.alto / 1.62, ord = o.orden ?? 120, perfil: THREE.Vector2[] = [];
  // el perfil del vidrio: esfera arriba que se estrecha en cuello
  const R = 0.5, cy = 0.62; for (let i = 0; i <= 44; i++) { const a = -Math.PI / 2 + 0; const th = (i / 44) * Math.PI * 0.70; perfil.push(new THREE.Vector2(Math.max(0.0001, R * Math.sin(th)), cy + R * Math.cos(th))); void a; }
  const u = perfil[perfil.length - 1], cu = new THREE.CubicBezierCurve(u.clone(), new THREE.Vector2(u.x - 0.13, u.y - 0.17), new THREE.Vector2(0.215, -0.02), new THREE.Vector2(0.205, -0.16)); cu.getPoints(26).slice(1).forEach(p => perfil.push(p));
  const v = vidrio({ borde: '#E9E2FF', cuerpo: 0.10 }); v.u.luzCol.value.set(o.luz || '#F2FF8C'); v.u.solido.value = o.solido || 0;
  const vid = new THREE.Mesh(new THREE.LatheGeometry(perfil, 96), v.m); vid.renderOrder = ord + 3; g.add(vid);
  const metal = new THREE.MeshPhysicalMaterial({ color: o.metal || '#C9C3DA', metalness: 1, roughness: 0.26, envMapIntensity: 1.25 });
  const ros: THREE.Vector2[] = []; for (let i = 0; i <= 90; i++) { const x = i / 90; ros.push(new THREE.Vector2(0.205 + 0.017 * Math.sin(x * Math.PI * 2 * 4.5) - 0.012 * x, -0.15 - x * 0.27)); }
  ros.push(new THREE.Vector2(0.17, -0.45), new THREE.Vector2(0.10, -0.50), new THREE.Vector2(0.07, -0.53), new THREE.Vector2(0.0001, -0.54));
  const cas = new THREE.Mesh(new THREE.LatheGeometry(ros, 72), metal); cas.renderOrder = ord; g.add(cas);
  const cin = new THREE.Mesh(new THREE.CylinderGeometry(0.212, 0.212, 0.05, 72), metal); cin.position.y = -0.145; cin.renderOrder = ord; g.add(cin);
  // el pie de vidrio, los soportes y el filamento en espiral
  const pie = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.075, 0.36, 32), new THREE.MeshPhysicalMaterial({ color: '#DCD6F2', roughness: 0.15, transparent: true, opacity: 0.45 })); pie.position.y = 0.03; pie.renderOrder = ord + 1; g.add(pie);
  const hilo = new THREE.MeshStandardMaterial({ color: '#8f88a5', metalness: 1, roughness: 0.35 });
  for (const s of [-1, 1]) { const c = new THREE.CatmullRomCurve3([new THREE.Vector3(0.03 * s, 0.16, 0), new THREE.Vector3(0.07 * s, 0.36, 0), new THREE.Vector3(0.2 * s, 0.6, 0)]); const m = new THREE.Mesh(new THREE.TubeGeometry(c, 24, 0.0085, 8), hilo); m.renderOrder = ord + 1; g.add(m); }
  const pts: THREE.Vector3[] = []; for (let i = 0; i <= 300; i++) { const x = i / 300, a = x * Math.PI * 2 * 11, env = 0.03; pts.push(new THREE.Vector3(-0.2 + 0.4 * x, 0.6 + 0.10 * Math.sin(x * Math.PI) + env * Math.cos(a), env * Math.sin(a))); }
  const fil = new THREE.MeshBasicMaterial({ color: '#3a3347', toneMapped: false }), fm = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 500, 0.0105, 7), fil); fm.renderOrder = ord + 2; g.add(fm);
  g.scale.setScalar(e); g.position.y = -0.3 * e; fuera.add(g);
  const col = new THREE.Color(o.luz || '#F2FF8C'), frio = new THREE.Color('#3a3347');
  return { grupo: fuera, encender: k => { fil.color.copy(frio).lerp(col, Math.min(1, k)).multiplyScalar(1 + 9 * k); v.u.luz.value = k; } };
};

// rueda dentada con chaflán (matiz metálico), radio 1 → escalar
export const engranaje = (dientes = 14, hondo = 0.16, grueso = 0.16, agujero = 0.42, rayos = 6) => {
  const s = new THREE.Shape(), n = dientes; const R1 = 1, R0 = 1 - hondo;
  for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2, p = (Math.PI * 2) / n; const pt = (r: number, x: number) => [r * Math.cos(a + p * x), r * Math.sin(a + p * x)] as [number, number];
    if (i === 0) s.moveTo(...pt(R0, 0)); else s.lineTo(...pt(R0, 0)); s.lineTo(...pt(R0, 0.18)); s.lineTo(...pt(R1, 0.30)); s.lineTo(...pt(R1, 0.62)); s.lineTo(...pt(R0, 0.74)); for (let k = 1; k <= 3; k++) s.lineTo(...pt(R0, 0.74 + 0.26 * k / 3)); }
  const h = new THREE.Path(); h.absarc(0, 0, agujero * 0.42, 0, Math.PI * 2, true); s.holes.push(h);
  if (rayos) for (let i = 0; i < rayos; i++) { const a = (i / rayos) * Math.PI * 2, d = (Math.PI * 2) / rayos * 0.33, q = new THREE.Path(), r0 = agujero * 0.42 + 0.14, r1 = R0 - 0.15; q.absarc(0, 0, r1, a - d, a + d, false); q.absarc(0, 0, r0, a + d * 0.72, a - d * 0.72, true); q.closePath(); s.holes.push(q); }
  const g = new THREE.ExtrudeGeometry(s, { depth: grueso, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.022, bevelSegments: 4, curveSegments: 18 }); g.translate(0, 0, -grueso / 2); g.computeVertexNormals(); return g;
};

// hoja con nervio, combada (largo 1, nace en el origen y crece hacia +y)
export const hoja = (ancho = 0.42, comba = 0.28, nu = 10, nv = 26) => {
  const g = new THREE.PlaneGeometry(1, 1, nu, nv), p = g.attributes.position as THREE.BufferAttribute, col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) { const x = p.getX(i) * 2, y = p.getY(i) + 0.5, w = ancho * Math.pow(Math.sin(Math.PI * Math.pow(y, 0.72)), 0.9) * (1 - 0.15 * y), ner = 0.5 + 0.5 * Math.cos((y * 13 + Math.abs(x) * 2.2) * Math.PI);
    p.setXYZ(i, x * w * 0.5, y, -comba * y * y + 0.09 * Math.abs(x) * w * 2 - 0.006 * ner * Math.abs(x)); const c = 0.72 + 0.28 * y + (Math.abs(x) < 0.12 ? 0.22 : 0) - 0.10 * ner * Math.abs(x); col.set([c, c, c], i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.computeVertexNormals(); return g;
};
export const unir = (g: THREE.BufferGeometry[]) => mergeGeometries(g, false)!;

// ————— agua nocturna: refleja la escena de verdad, con ondas finas y la niebla del plano —————
export const lago = (lado: number, y: number, o: { hondo: THREE.ColorRepresentation; niebla: THREE.ColorRepresentation; densidad: number }) => {
  const sh = { name: 'lago', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, toma: G.toma, t: G.t, hondo: { value: new THREE.Color(o.hondo) }, niebla: { value: new THREE.Color(o.niebla) }, den: { value: o.densidad } },
    vertexShader: 'uniform mat4 textureMatrix; varying vec4 q; varying vec3 w; varying float z; void main(){ q = textureMatrix*vec4(position,1.); vec4 p = modelMatrix*vec4(position,1.); w = p.xyz; vec4 v = viewMatrix*p; z = -v.z; gl_Position = projectionMatrix*v; }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform vec2 toma; uniform float t, den; uniform vec3 hondo, niebla; varying vec4 q; varying vec3 w; varying float z;
      float h(vec2 p){ vec3 k = fract(vec3(p.xyx)*.1031); k += dot(k, k.yzx+33.33); return fract((k.x+k.y)*k.z); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y)*2.-1.; }
      void main(){ vec2 p = w.xz*vec2(1.5,2.6); float a = n(p+vec2(t*.35,t*.8)) + .5*n(p*2.3-vec2(t*.7,-t*.5)) + .25*n(p*5.1+t);
        vec2 u = q.xy/q.w; float k = 1./(1.+z*.12); u += vec2(a*.012, a*.030)*(.35+k) + toma*vec2(.0022,.0085);
        vec3 r = min(texture2D(tDiffuse, clamp(u, .001, .999)).rgb, vec3(3.)); float f = mix(.30, .82, clamp(z/26., 0., 1.));
        vec3 c = mix(hondo*(1.+.25*a), r, f); float g = 1.-exp(-den*den*z*z); gl_FragColor = vec4(mix(c, niebla, g*.85), 1.); }` };
  const m = new Reflector(new THREE.PlaneGeometry(lado, lado), { textureWidth: 540, textureHeight: 960, clipBias: 0.003, multisample: 0, shader: sh }); m.rotation.x = -Math.PI / 2; m.position.y = y; return m as unknown as THREE.Mesh;
};

// ————— estudio claro: fondo sin costura (suelo que sube en curva) —————
export const ciclorama = (color: THREE.ColorRepresentation, suelo: number, atras = -1.9, radio = 1.3, frente = 5) => {
  const p: THREE.Vector2[] = [new THREE.Vector2(frente, suelo)]; for (let i = 0; i <= 28; i++) { const a = (i / 28) * Math.PI / 2; p.push(new THREE.Vector2(atras + radio - radio * Math.sin(a), suelo + radio - radio * Math.cos(a))); } p.push(new THREE.Vector2(atras, 9));
  const X = 9, pos: number[] = [], ind: number[] = []; p.forEach(q => pos.push(-X, q.y, q.x, X, q.y, q.x)); for (let i = 0; i < p.length - 1; i++) { const a = i * 2; ind.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(ind); g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color, roughness: 0.95, metalness: 0, envMapIntensity: 0.12, side: THREE.DoubleSide })); m.receiveShadow = true; return m;
};
// ————— libro tumbado (ancho x, grueso y, fondo z): tapas, lomo redondo y hojas —————
export const libro = (w: number, h: number, d: number, tapa: THREE.ColorRepresentation, cinta?: THREE.ColorRepresentation) => {
  const g = new THREE.Group(), mt = mate(tapa, 0.5, 0, 0.6), t = h * 0.13, som = (m: THREE.Mesh) => { m.castShadow = m.receiveShadow = true; g.add(m); return m; };
  som(new THREE.Mesh(redondo(w, t, d, t * 0.45, 4), mt)).position.y = h / 2 - t / 2; som(new THREE.Mesh(redondo(w, t, d, t * 0.45, 4), mt)).position.y = -h / 2 + t / 2;
  const lo = new THREE.CylinderGeometry(h / 2, h / 2, w - 0.0001, 32, 1, false, 0, Math.PI); lo.rotateZ(Math.PI / 2); lo.rotateX(-Math.PI / 2); const l = som(new THREE.Mesh(lo, mt)); l.scale.set(1, 1, 0.42); l.position.z = d / 2 - 0.0005;
  const cv = document.createElement('canvas'); cv.width = 8; cv.height = 128; const c = cv.getContext('2d')!; for (let y = 0; y < 128; y++) { const v = 232 + 18 * Math.sin(y * 2.1) - (y % 5 === 0 ? 26 : 0); c.fillStyle = `rgb(${v},${v - 5},${v - 2})`; c.fillRect(0, y, 8, 1); }
  const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; const hj = som(new THREE.Mesh(new THREE.BoxGeometry(w * 0.955, h - t * 2, d * 0.93), new THREE.MeshStandardMaterial({ map: tx, roughness: 0.9 }))); hj.position.z = d * 0.02;
  if (cinta) { const q = som(new THREE.Mesh(new THREE.BoxGeometry(w * 0.07, h + 0.002, d + 0.002), mate(cinta, 0.6))); q.position.x = -w * 0.26; q.scale.z = 1.0; }
  return g;
};
// ————— figura de persona (peón suave) y arbolito —————
export const peon = (color: THREE.ColorRepresentation, h = 0.16) => {
  const p = [[0.0001, 0], [0.30, 0], [0.33, 0.03], [0.31, 0.09], [0.20, 0.30], [0.155, 0.52], [0.15, 0.60], [0.10, 0.66], [0.0001, 0.67]].map(([x, y]) => new THREE.Vector2(x, y));
  const cu = new THREE.SplineCurve(p.slice(2, 8)), pts = [p[0], p[1], ...cu.getPoints(30), p[8]], g = new THREE.Group(), m = mate(color, 0.38, 0, 0.8), a = new THREE.Mesh(new THREE.LatheGeometry(pts, 48), m), b = new THREE.Mesh(new THREE.SphereGeometry(0.185, 40, 28), m); b.position.y = 0.815; [a, b].forEach(o => { o.castShadow = o.receiveShadow = true; g.add(o); }); g.scale.setScalar(h); return g;
};
// ————— letras macizas: `datos` = contornos de la fuente del estilo (montaje/cond3d.json, hecho con fuente_json.py) —————
export const texto3D = (datos: unknown, texto: string, ancho: number, estira: number, fondo: number, mats: THREE.Material[], aprieta = 0.02) => {
  const f = new Font(datos as never), g = new THREE.Group(), gl = (datos as { glyphs: Record<string, { ha: number }>; resolution: number }), geo = [...texto].map(c => { const q = new TextGeometry(c, { font: f, size: 1, depth: fondo, curveSegments: 10, bevelEnabled: true, bevelThickness: 0.018, bevelSize: 0.012, bevelSegments: 4 }); q.computeBoundingBox(); return q; });
  let x = 0; const px = [...texto].map(c => { const p = x; x += (gl.glyphs[c]?.ha || 500) / gl.resolution + aprieta; return p; }), tot = x - aprieta, k = ancho / tot;
  const letras = geo.map((q, i) => { const m = new THREE.Mesh(q, mats), b = q.boundingBox!, cx = (b.min.x + b.max.x) / 2, h = new THREE.Group(); q.translate(-cx, 0, -fondo / 2); m.castShadow = m.receiveShadow = true; h.add(m); h.position.x = px[i] + cx - tot / 2; g.add(h); return h; });
  g.scale.set(k, k * estira, k); return { grupo: g, letras, alto: geo[0].boundingBox!.max.y * k * estira };
};
