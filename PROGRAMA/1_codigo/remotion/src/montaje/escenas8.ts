// CineCaptions · By Cinema Productions
// montaje/escenas8.ts — las escenas del Estilo 8 «hora dorada»: contraluz, latón, vidrio y nogal. `t` = segundos dentro del plano; `g` = el golpe.
import * as THREE from 'three';
import { sinDifusa, type Entorno, type Escena, type Recursos } from './estudio89';
import * as K from './piezas89';
import { ruido, suave, llega, entre } from './piezas89';
type V3 = [number, number, number];

export const AMBAR = '#f6b856', AMBAR_CLARO = '#f2c275';
export const ENTORNO8: Entorno = { base: '#24160d', ventana: '#ffb35c', fVentana: 3.2, tira: '#ffdca0', fTira: 6.5, techo: '#7a5432', fTecho: 0.9, suelo: '#33200f' };
export const SOL: { dir: V3; tam: number; color: string; fuerza: number } = { dir: [0.75, 0.62, -1.2], tam: 0.05, color: '#ffbf72', fuerza: 5.2 };
const PX = 2.011 / 1920;
export const cielo = (f = 1.5, r = 0.5) => ({ arriba: '#4a6480', lado: '#ffb468', dirLado: [0.6, 0.2, -1] as V3, fuerza: f, rebote: '#7a4a24', fuerzaRebote: r, atras: true });
export const LUZ = new THREE.Color().setRGB(1.75, 0.37, 0.075);                             // la luz que, ya revelada, se ve ámbar #F6B856
export const hdr = (c: string, k: number) => new THREE.Color(c).multiplyScalar(k);

export const laton = (color = '#d8a04a', rug = 0.24) => sinDifusa(new THREE.MeshPhysicalMaterial({ color, metalness: 1, roughness: rug, envMapIntensity: 1.15, side: THREE.DoubleSide }));
export const vidrio = (f = 1) => sinDifusa(new THREE.MeshPhysicalMaterial({ color: '#000000', metalness: 0, roughness: 0.02, ior: 1.7, envMapIntensity: 2.2 * f, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
export const madera = (r: Recursos, rx = 1, ry = 1, giro = 0, color = '#ffffff', rug = 0.46) => { const m = r.tex.madera.clone(); m.wrapS = m.wrapT = THREE.RepeatWrapping; m.repeat.set(rx, ry); m.rotation = giro; m.needsUpdate = true; return sinDifusa(new THREE.MeshPhysicalMaterial({ map: m, bumpMap: m, bumpScale: 0.6, color, roughness: rug, clearcoat: 0.35, clearcoatRoughness: 0.3, envMapIntensity: 0.5, side: THREE.DoubleSide })); };
export const mate = (color: string, extra: any = {}) => sinDifusa(new THREE.MeshStandardMaterial({ color, roughness: 0.9, envMapIntensity: 0.2, side: THREE.DoubleSide, ...extra }));

// la persona a contraluz: color de atardecer, filo de sol por un lado y un poco de la luz del fondo que la envuelve
export type SolPersona = { rim: { value: number }; dir: { value: THREE.Vector2 }; color: { value: THREE.Color }; palabra: { value: number }; oscuro: { value: number } };
export const persona = (tex: THREE.Texture, cx: number, z = 0) => {
  const u: SolPersona = { rim: { value: 1 }, dir: { value: new THREE.Vector2(0.8, 0.6) }, color: { value: new THREE.Color().setRGB(1.0, 0.30, 0.05) }, palabra: { value: 0 }, oscuro: { value: 1 } };
  const m = new THREE.MeshBasicMaterial({ map: tex, transparent: true });
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, { uRim: u.rim, uDir: u.dir, uCol: u.color, uPal: u.palabra, uOsc: u.oscuro }); s.fragmentShader = 'uniform float uRim, uPal, uOsc; uniform vec2 uDir; uniform vec3 uCol;\n' + s.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
    { vec3 c=diffuseColor.rgb; float l=dot(c,vec3(.2126,.7152,.0722)); float az=clamp((c.b-c.r)*6.,0.,1.); c=mix(c,vec3(l)*vec3(1.15,.9,.66),.40+.50*az); c*=vec3(1.10,.80,.52); c=pow(max(c,vec3(0.)),vec3(1.16))*.80*uOsc; c+=vec3(-.002,.004,.014)*uOsc*exp(-l*7.);
      float f=0., g=0.; vec2 e=vec2(1./1080.,1./1920.); for(int i=1;i<=7;i++){ float k=float(i); f+=texture2D(map,vMapUv+uDir*e*k*1.55).a; g+=texture2D(map,vMapUv+vec2(0.,1.)*e*k*1.7).a; } f=clamp(1.-f/7.,0.,1.); g=clamp(1.-g/7.,0.,1.);
      float an=0.; for(int i=0;i<8;i++){ float a=float(i)*.785; an+=texture2D(map,vMapUv+(uDir*26.+vec2(cos(a),sin(a))*22.)*e).a; } an=clamp(1.-an/8.,0.,1.);
      float cabeza=smoothstep(.62,.80,vMapUv.y); c+=uCol*uRim*(pow(f,2.1)*1.55*(.16+l*2.6+.9*pow(f,3.))+an*(1.-an)*f*.5*(.25+l*2.)); c+=uCol*uPal*pow(g,2.2)*cabeza*.8*(.35+l*3.+.8*g); diffuseColor.rgb=c; }`); };
  const g = new THREE.PlaneGeometry(1080 * PX, 1920 * PX), x = (540 - cx) * PX, y = 960 * PX, v = new THREE.Mesh(g, m); v.position.set(x, y, z); v.renderOrder = 5;
  return { g: v, u };
};
// el sitio real al atardecer: el fondo del vídeo, teñido, con el sol entrando por una esquina; lejos (lo desenfoca la lente)
const lugar = (tex: THREE.Texture, cx: number, z: number, dCam: number, sol: [number, number], yCam: number) => {
  const m = new THREE.MeshBasicMaterial({ map: tex }), u = { uSol: { value: new THREE.Vector2(...sol) }, uF: { value: 1 } };
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, u); s.fragmentShader = 'uniform vec2 uSol; uniform float uF;\n' + s.fragmentShader.replace('#include <map_fragment>', `
    vec4 q=texture2D(map,vMapUv,2.6); float l=dot(q.rgb,vec3(.30,.50,.20)); l=pow(clamp(l*1.25,0.,1.),1.25); vec3 a=mix(vec3(.005,.008,.012),vec3(.026,.022,.022),smoothstep(0.,.30,l)); a=mix(a,vec3(.115,.060,.036),smoothstep(.22,.9,l)); a=mix(a,q.rgb*vec3(.26,.18,.13),.12);
    vec2 d=(vMapUv-uSol)*vec2(1.,1.78); float r=length(d); a*=.55+1.9*exp(-r*2.2); a+=vec3(1.0,.33,.065)*uF*(exp(-r*r*34.)*2.4+exp(-r*5.2)*.60+exp(-r*2.2)*.07); diffuseColor.rgb*=a;`); };
  const k = (dCam - z) / dCam, geo = new THREE.PlaneGeometry(1080 * PX * 1.5, 1920 * PX * 1.5), uv = geo.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < 4; i++) uv.setXY(i, (uv.getX(i) - 0.5) * 1.5 + 0.5, (uv.getY(i) - 0.5) * 1.5 + 0.5); tex.wrapS = tex.wrapT = THREE.MirroredRepeatWrapping; tex.needsUpdate = true;
  const g = new THREE.Mesh(geo, m); g.scale.setScalar(k); g.position.set((540 - cx) * PX * k, yCam + (960 * PX - yCam) * k, z); g.renderOrder = -5; return { g, u };
};
// telón de los planos de concepto: sol bajo tras un ventanal muy lejos, y círculos de luz desenfocada
export const telon = (r: Recursos, z: number, sol: [number, number], f = 1, n = 16, semilla = 1) => {
  const G = new THREE.Group(), m = new THREE.ShaderMaterial({ depthWrite: false, uniforms: { s: { value: new THREE.Vector2(...sol) }, f: { value: f } }, vertexShader: 'varying vec2 p; void main(){ p=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec2 p; uniform vec2 s; uniform float f; void main(){ float r=length((p-s)*vec2(1.,1.15)); vec3 c=vec3(.006,.013,.022)+vec3(.80,.22,.035)*f*exp(-r*1.9)*.44+vec3(1.,.36,.08)*f*exp(-r*r*4.)*.60; gl_FragColor=vec4(c,1.); }` });
  const pl = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), m); pl.position.z = z; pl.renderOrder = -6; G.add(pl);
  for (let i = 0; i < n; i++) { const a = ruido(semilla + i * 3.1) * 6.28, q = 0.25 + 1.35 * ruido(semilla + i * 1.7), R = 0.07 + 0.13 * ruido(semilla + i * 5.3), b = new THREE.Mesh(new THREE.PlaneGeometry(R * 2, R * 2), new THREE.MeshBasicMaterial({ alphaMap: r.tex.disco, color: hdr(i % 4 ? '#ffb050' : '#ffd79a', 0.04 + 0.20 * ruido(i + semilla * 7) * Math.exp(-q * 0.5)), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); b.position.set(sol[0] + Math.cos(a) * q, sol[1] + Math.sin(a) * q * 1.1, z + 0.2 + 0.02 * i); b.renderOrder = -4; b.userData = { x: b.position.x, i }; G.add(b); }
  return { G, mover: (t: number) => G.children.forEach((b) => { if (b.userData.i !== undefined) { b.position.x = b.userData.x + Math.sin(t * 0.5 + b.userData.i) * 0.03; } }) };
};
// polvo en el aire
export const polvo = (r: Recursos, n: number, caja: V3, c: V3, semilla = 1, k = 1) => {
  const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ alphaMap: r.tex.mota, color: '#ffffff', transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }), n), M4 = new THREE.Matrix4(), v = new THREE.Vector3(), q = new THREE.Quaternion(), e = new THREE.Vector3(); m.renderOrder = 8; m.frustumCulled = false;
  for (let i = 0; i < n; i++) m.setColorAt(i, hdr(i % 3 ? '#ffbe6a' : '#ffe3b4', k * (0.25 + 1.5 * ruido(i * 2.3 + semilla) ** 3)));
  return { m, mover: (t: number, empuje = 0, foco: V3 = c) => { for (let i = 0; i < n; i++) { const a = ruido(i + semilla), b = ruido(i * 1.9 + semilla), d = ruido(i * 4.7 + semilla); v.set(c[0] + (a - 0.5) * caja[0] + Math.sin(t * 0.35 + i) * 0.03, c[1] + (((b + t * 0.018 * (0.4 + d)) % 1) - 0.5) * caja[1], c[2] + (d - 0.5) * caja[2] + Math.cos(t * 0.3 + i * 2) * 0.03); if (empuje) { e.set(v.x - foco[0], v.y - foco[1], 0); const L = Math.max(0.12, e.length()); v.addScaledVector(e, empuje * 0.35 / L); } const s = 0.0035 + 0.007 * ruido(i * 7.7 + semilla) ** 2; M4.compose(v, q, e.set(s, s, s)); m.setMatrixAt(i, M4); } m.instanceMatrix.needsUpdate = true; } };
};
// haces de sol: láminas de luz muy tenues que salen de la esquina del sol
export const haces = (desde: V3, hacia: V3, n = 4, k = 0.05) => { const G = new THREE.Group(), mat = (i: number) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { k: { value: k * (0.5 + ruido(i * 3 + 1)) } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 u; uniform float k; void main(){ float a=pow(sin(u.x*3.14159),3.)*pow(1.-u.y,1.4)*smoothstep(0.,.08,u.y); gl_FragColor=vec4(vec3(1.,.66,.30)*k*a,1.); }' });
  const dx = hacia[0] - desde[0], dy = hacia[1] - desde[1], L = Math.hypot(dx, dy), a = Math.atan2(dy, dx) - Math.PI / 2; for (let i = 0; i < n; i++) { const g = new THREE.PlaneGeometry(0.16 + 0.2 * ruido(i + 5), L); g.translate(0, L / 2, 0); const m = new THREE.Mesh(g, mat(i)); m.position.set(desde[0], desde[1], desde[2] + i * 0.02); m.rotation.z = a + (i - (n - 1) / 2) * 0.13 + 0.05 * ruido(i); m.renderOrder = 7; G.add(m); } return G; };

// la palabra que se enciende: cajas de latón con el frente de luz, letra a letra
export const encendida = (r: Recursos, texto: string, em: number, junta = 0, fondo = 0.16) => {
  const { letras, ancho } = K.letras3d(r.letra.mont, texto, em, em * fondo, em * 0.012, junta), g = new THREE.Group(), canto = laton('#b27a30', 0.35);
  const hijas = letras.map((l) => { const cara = new THREE.MeshBasicMaterial({ color: '#000' }), e = new THREE.Group(), m = K.malla(l.g, cara); m.material = [cara, canto] as any; m.position.x = -l.w / 2; e.add(m); e.position.x = l.x + l.w / 2 - ancho / 2; e.userData = { x0: e.position.x, cara }; g.add(e); return e; });
  // k 0 → 1: brasa oscura → ámbar encendido (se pasa un poco y se posa)
  const enciende = (i: number, x: number) => { const k = suave(x / 0.55), pico = Math.exp(-(((x - 0.42) / 0.16) ** 2)); (hijas[i].userData.cara as THREE.MeshBasicMaterial).color.set('#3a1c08').multiplyScalar(0.35).lerp(LUZ, k).lerp(hdr('#ffc27a', 3.2), pico * 0.5); };
  return { g, hijas, ancho, enciende, luz: (t: number, g0: number, paso = 0.04) => { hijas.forEach((_, i) => enciende(i, t - g0 - i * paso)); return Math.max(0, suave((t - g0 - hijas.length * paso * 0.5) / 0.5)); } };
};
// bombilla de filamento: ampolla, casquillo, cordón y filamento
export const bombilla = (h: number) => {
  const G = new THREE.Group(), k = h / 0.2, la = laton(), fil = new THREE.MeshBasicMaterial({ color: '#000' });
  const amp = K.malla(K.torno([[0.0005, 0], [0.028, 0.004], [0.052, 0.026], [0.06, 0.058], [0.05, 0.095], [0.03, 0.128], [0.022, 0.15]], 72, 80).scale(k, k, k), vidrio()); amp.castShadow = false; amp.renderOrder = 6;
  const cas = K.grupo(K.malla(K.torno([[0.023, 0.142], [0.0245, 0.15], [0.0225, 0.156], [0.025, 0.162], [0.0225, 0.168], [0.025, 0.174], [0.0225, 0.18], [0.024, 0.19]], 48, 70), la), K.malla(K.torno([[0.0275, 0.186], [0.029, 0.2], [0.028, 0.226], [0.014, 0.24], [0.004, 0.244]], 48, 40), la), K.malla(new THREE.CylinderGeometry(0.0028, 0.0028, 2.4, 8), mate('#1a0f08'), [0, 1.444, 0])); cas.scale.setScalar(k);
  const pts: number[][] = []; for (let i = 0; i <= 80; i++) { const u = i / 80, a = u * Math.PI * 2 * 5; pts.push([Math.cos(a) * 0.017 * (0.8 + 0.2 * Math.cos(u * 6.28)), 0.045 + 0.055 * Math.abs(((u * 5) % 1) * 2 - 1), Math.sin(a) * 0.017]); }
  const f = new THREE.Mesh(K.tubo(pts, 0.0011, 260, 6).scale(k, k, k), fil), eje = K.malla(new THREE.CylinderGeometry(0.0022, 0.0034, 0.1, 10).scale(k, k, k), vidrio(0.6), [0, 0.095 * k, 0]); eje.castShadow = false;
  G.add(amp, cas, f, eje); G.children.forEach((o) => (o.position.y -= 0.25 * k)); const pivote = new THREE.Group(); pivote.add(G); return { g: pivote, prende: (x: number) => fil.color.copy(hdr('#ff7a1c', 0.6 * Math.min(1, x * 3))).lerp(hdr('#ffc46a', 9), x) };
};
export const pulso = (t: number, s = 1) => [Math.sin(t * 1.7 + s) * 0.5 + Math.sin(t * 2.9 + s * 2) * 0.3 + Math.sin(t * 0.8 + s * 5) * 0.6, Math.cos(t * 1.4 + s * 3) * 0.5 + Math.sin(t * 2.3 + s) * 0.35] as const;   // cámara en mano
const deriva = (t: number, d: number) => suave(entre(t, -0.5, d + 0.5));
export const sinSombra = (o: THREE.Object3D) => { o.traverse((x) => { x.castShadow = false; }); return o; };

const entrevista = (r: Recursos, { cx, d }: { cx: number; d: number }, q: 1 | -1): Escena => {
  const s = new THREE.Scene(), D = 4.35, fo = lugar(r.tex.f, cx, -1.5, D, [0.5 - q * 0.33, 0.78], 1.3), pe = persona(r.tex.p, cx); pe.u.dir.value.set(-0.85 * q, 0.55); const po = polvo(r, 130, [1.4, 1.5, 0.7], [-0.1 * q, 1.35, 0.35], 9 + q);
  const cad = new THREE.Group(); for (const [x, y, R, k] of q > 0 ? [[-0.36, 1.70, 0.13, 0.5], [-0.27, 1.52, 0.055, 0.9], [-0.40, 1.02, 0.085, 0.45]] : [[0.36, 1.62, 0.12, 0.5], [0.31, 1.44, 0.05, 0.9]]) { const b = new THREE.Mesh(new THREE.PlaneGeometry(R * 2, R * 2), new THREE.MeshBasicMaterial({ alphaMap: r.tex.disco, color: hdr('#ff9a3c', k), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); b.position.set(x, y, 0.4); b.renderOrder = 9; cad.add(b); } s.add(fo.g, pe.g, cad, po.m, haces([-0.7 * q, 2.2, -0.2], [0.5 * q, 0.8, -0.2]));
  return { escena: s, luz: { ...SOL, dir: [-0.75 * q, 0.62, -1.2] }, cielo: cielo(), caja: 1.6, centro: [0, 1.4, 0], mover: (t) => { pe.u.rim.value = 1.2; po.mover(t); cad.children.forEach((c, i) => { c.position.z = 0.4 + Math.sin(t * 0.7 + i) * 0.02; }); },
    toma: (t) => { const k = deriva(t, d), [a, b] = pulso(t, 3 + q), L = q > 0 ? 3.75 : 3.3; return { pos: [q * (-0.2 + k * 0.07) + a * 0.011, 1.36 + b * 0.009, L - k * 0.15], mira: [q * -0.115 + a * 0.004, (q > 0 ? 1.31 : 1.34) + b * 0.004, 0], fov: 18.4, foco: L - k * 0.15, lente: 0.05, giro: a * 0.004 }; } };
};

type Hacer = (r: Recursos, o: { cx: number; g: number; d: number }) => Escena;
export const ESCENAS8: Record<string, Hacer> = {
  // 1 · el gancho: contraluz en el sitio real; la palabra se enciende detrás de la cabeza y, con ella, la bombilla
  gancho: (r, { cx, g, d }) => {
    const s = new THREE.Scene(), D = 4.35, fo = lugar(r.tex.f, cx, -1.5, D, [0.13, 0.90], 1.3), pe = persona(r.tex.p, cx), w = encendida(r, 'conocimiento', 0.107); pe.u.dir.value.set(-0.75, 0.66); w.g.position.set(0, 1.545, -0.32); sinSombra(w.g);
    const bo = bombilla(0.235), po = polvo(r, 150, [1.5, 1.7, 0.7], [0, 1.35, 0.35], 3); bo.g.position.set(0.285, 1.5, 0.22);
    s.add(fo.g, w.g, pe.g, bo.g, po.m, haces([-0.75, 2.25, -0.2], [0.5, 0.7, -0.2]));
    return { escena: s, luz: SOL, cielo: cielo(), caja: 1.6, centro: [0, 1.4, 0],
      mover: (t) => { const k0 = 1 - suave(entre(t, 0.16, 0.5)), parp = t < 0.5 ? k0 * (1 - 0.6 * Math.exp(-(((t - 0.2) / 0.03) ** 2))) : 0; let k = w.luz(t, g - 0.12, 0.028); if (parp > 0) { k = Math.max(k, parp); w.hijas.forEach((_, i) => w.enciende(i, 0.9 * parp)); } pe.u.palabra.value = k * 0.9; pe.u.rim.value = 1.15; const b = Math.max(parp * 0.9, suave(entre(t, g + 0.02, g + 0.5))); bo.prende(b * (1 - 0.35 * Math.exp(-(((t - g - 0.2) / 0.05) ** 2)))); bo.g.rotation.z = Math.sin(t * 1.5) * 0.045; po.mover(t); },
      toma: (t) => { const k = deriva(t, d), [a, b] = pulso(t); return { pos: [0.1 - k * 0.12 + a * 0.012, 1.33 + b * 0.009, D - k * 0.3], mira: [a * 0.004, 1.3 + b * 0.004, 0], fov: 19.6, foco: D - k * 0.3, lente: 0.045, giro: a * 0.004 }; } };
  },
  // 2 · entrevista: ella a un lado, el sol al otro, y algo desenfocado delante (B: el contraplano)
  entrevista: (r, o) => entrevista(r, o, 1), entrevistaB: (r, o) => entrevista(r, o, -1),
  // 3 · Ingeniería Ambiental: un jardín bajo una campana de vidrio, con los engranajes al lado
  campana: (r, { g, d }) => {
    const s = new THREE.Scene(), la = laton(), te = telon(r, -2.6, [0.55, 0.95], 1.0, 18, 4), po = polvo(r, 110, [1.0, 1.0, 0.7], [0, 0.4, 0.1], 5);
    const mesa = K.malla(new THREE.PlaneGeometry(4, 3).rotateX(-Math.PI / 2), madera(r, 1.6, 1.4, Math.PI / 2), [0, 0, 0]); s.add(te.G, mesa);
    s.add(K.malla(K.tornoRecto([[0, 0.045], [0.185, 0.045], [0.197, 0.038], [0.203, 0.024], [0.197, 0.008], [0.19, 0], [0, 0]], 120), madera(r, 2, 0.4, 0, '#d8b48c')), K.malla(K.torno([[0.168, 0.045], [0.176, 0.05], [0.176, 0.062], [0.168, 0.066]], 120, 30), la));
    const cam = K.malla(K.torno([[0.165, 0.05], [0.166, 0.2], [0.164, 0.34], [0.14, 0.44], [0.08, 0.5], [0.0005, 0.518]], 110, 110), vidrio(1)); cam.castShadow = false; cam.renderOrder = 6; s.add(cam, K.malla(new THREE.SphereGeometry(0.02, 36, 24), la, [0, 0.531, 0]));
    s.add(K.malla(new THREE.SphereGeometry(0.135, 48, 24).scale(1, 0.3, 1), mate('#2b1a0e'), [0, 0.045, 0]));
    const hoja = mate('#6f7a2c', { emissive: '#6b5a10', emissiveIntensity: 0.32 }), hojas: { m: THREE.Mesh; i: number; k: number }[] = [], tal: { m: THREE.Mesh; a: number; L: number; k: number }[] = [];
    [[0.2, 0.36], [2.4, 0.25], [4.4, 0.29], [5.6, 0.18]].forEach(([a, L], k) => { const m = K.malla(new THREE.BufferGeometry(), hoja); s.add(m); tal.push({ m, a, L, k }); for (let i = 0; i < 6; i++) { const h = K.malla(K.hojaPlanta(0.105 - i * 0.009, 0.05 - i * 0.004, -0.8, 0.45), hoja); const e = K.grupo(h) as any; s.add(e); hojas.push({ m: e, i, k }); } });
    const e1 = K.malla(K.engranaje(0.1, 16, 0.02, 0.03).rotateX(Math.PI / 2), la, [-0.235, 0.1, 0.1]), e2 = K.malla(K.engranaje(0.062, 10, 0.018, 0.018).rotateX(Math.PI / 2), laton('#c98d3c', 0.3), [0.245, 0.062, 0.24]), e3 = K.malla(K.engranaje(0.15, 18, 0.03, 0.05).rotateX(Math.PI / 2), la, [-0.2, 0.05, 0.95]); e1.rotation.y = 0.35; e2.rotation.y = -0.5; s.add(e1, e2, e3, po.m, haces([0.6, 1.15, -0.4], [-0.35, 0.02, -0.4], 4, 0.05));
    return { escena: s, luz: { ...SOL, dir: [0.8, 0.62, -1.15] }, cielo: cielo(1.3), caja: 1.1, centro: [0, 0.25, 0],
      mover: (t) => {
        tal.forEach(({ m, a, L, k }) => { const c = 0.45 + 0.55 * llega(entre(t, -0.4 + k * 0.08, g + 0.4 + k * 0.08)), p = (u: number) => [Math.sin(a) * 0.075 * u * u + Math.sin(u * 3 + k) * 0.01, 0.08 + u * L * c, Math.cos(a) * 0.075 * u * u] as V3; m.geometry.dispose(); m.geometry = K.tubo([0, 0.25, 0.5, 0.75, 1].map(p), 0.0042, 24, 8, 0.5);
          hojas.filter((h) => h.k === k).forEach(({ m: e, i }) => { const u = 0.3 + i * 0.14, n = llega(entre(c, 0.35 + u * 0.35, 0.65 + u * 0.35)); e.position.set(...p(Math.min(1, u))); e.scale.setScalar(Math.max(0.001, n)); e.rotation.set(0, i * 2.4 + k, 0); (e.children[0] as THREE.Mesh).rotation.x = 1.0 - 0.1 * i + Math.sin(t * 1.3 + i + k) * 0.025; }); });
        e1.rotation.z = t * 0.5; e2.rotation.z = -t * 0.8; e3.rotation.z = t * 0.4; po.mover(t); te.mover(t);
      },
      toma: (t) => { const k = deriva(t, d), [a, b] = pulso(t, 4), f = 3.35 + 0.0 * k; return { pos: [-0.32 + k * 0.2 + a * 0.006, 0.5 + b * 0.005, 3.3], mira: [0.0 + a * 0.002, 0.27 + b * 0.002, 0], fov: 18.5, foco: f - 1.2 * (1 - suave(entre(t, 0.02, 0.5))), lente: 0.03, giro: a * 0.003 }; } };
  },
  // 4 · aplicar: el tren de engranajes echa a andar
  engranes: (r, { g, d }) => {
    const s = new THREE.Scene(), te = telon(r, -2.4, [-0.6, 0.9], 0.9, 14, 8), po = polvo(r, 90, [1, 1.2, 0.7], [0, 0.45, 0.2], 7), A = laton(), B = laton('#c2843a', 0.32), C = laton('#e2bd78', 0.2);
    s.add(te.G, K.malla(K.losa(1.5, 1.7, 0.05, 0.02, 0.01), madera(r, 1, 1, 0, '#b98d62'), [0, 0.48, -0.09]));
    const T = [[-0.12, 0.6, 0.2, 24, A], [0.187, 0.46, 0.137, 16, B], [-0.02, 0.255, 0.147, 17, C], [0.24, 0.73, 0.13, 15, C], [0.225, 0.2, 0.108, 12, A], [-0.27, 0.32, 0.118, 13, B]] as const; const R: { G: THREE.Group; n: number; s: number; f: number }[] = [];
    T.forEach(([x, y, q, n, m], i) => { const G = new THREE.Group(); G.add(K.malla(K.engranaje(q, n, 0.034, q * 0.72).rotateX(Math.PI / 2), m), K.malla(K.tornoRecto([[0, 0.022], [q * 0.22, 0.022], [q * 0.24, 0.016], [q * 0.24, -0.012], [0, -0.012]], 64).rotateX(Math.PI / 2), m), K.malla(K.tornoRecto([[0, 0.034], [q * 0.07, 0.034], [q * 0.09, 0.028], [q * 0.09, 0], [0, 0]], 48).rotateX(Math.PI / 2), C)); for (let k = 0; k < 5; k++) { const e = K.malla(K.losa(q * 0.56, q * 0.1, 0.016, 0.004, 0.003, 3), m); e.position.set(Math.cos(k * 1.2566) * q * 0.47, Math.sin(k * 1.2566) * q * 0.47, 0); e.rotation.z = k * 1.2566; G.add(e); } G.position.set(x, y, 0.0 + (i % 2) * 0.012); s.add(G); R.push({ G, n, s: i % 2 ? -1 : 1, f: ruido(i) }); });
    s.add(po.m, haces([-0.7, 1.3, 0.12], [0.45, 0.1, 0.12], 4, 0.05));
    return { escena: s, luz: { dir: [-1.3, 0.95, 0.85], tam: 0.04, color: '#ffb766', fuerza: 6.5 }, cielo: cielo(1.2), caja: 1.1, centro: [0, 0.45, 0],
      mover: (t) => { const x = t - g + 0.12, a = x <= 0 ? 0 : x < 0.5 ? x * x * 1.3 : 0.325 + (x - 0.5) * 1.3; R.forEach((q) => (q.G.rotation.z = q.s * a * 22 / q.n + q.f)); po.mover(t); te.mover(t); },
      toma: (t) => { const k = deriva(t, d), [a, b] = pulso(t, 6); return { pos: [0.95 - k * 0.35 + a * 0.005, 0.3 + b * 0.004, 2.55 - k * 0.12], mira: [0.02 + a * 0.002, 0.46 + b * 0.002, 0], fov: 21, foco: 2.65 - k * 0.2, lente: 0.05, giro: 0.05 + a * 0.003 }; } };
  },
  // 5 · el taller: un compás de latón traza un círculo de luz sobre la mesa
  compas: (r, { g, d }) => {
    const s = new THREE.Scene(), la = laton(), tc = telon(r, -2.4, [0.75, 1.0], 0.7, 12, 51); s.add(tc.G); const po = polvo(r, 80, [0.9, 0.8, 0.7], [0, 0.35, 0.1], 11), R = 0.2;
    s.add(K.malla(new THREE.PlaneGeometry(3, 3).rotateX(-Math.PI / 2), madera(r, 1.2, 1.2, 0.2))); const papel = K.malla(K.losa(0.56, 0.74, 0.003, 0.004, 0.001, 2).rotateX(-Math.PI / 2), mate('#8a6236'), [0, 0.003, 0]); papel.rotation.y = -0.12; s.add(papel);
    const linea = (p: number[][], k: number) => { const m = new THREE.Mesh(K.tubo(p, 0.0007, 12, 6), new THREE.MeshBasicMaterial({ color: hdr('#5a3413', k) })); m.position.y = 0.0055; s.add(m); }; linea([[-0.26, 0, 0.03], [0, 0, 0], [0.26, 0, -0.03]], 0.7); linea([[-0.03, 0, -0.33], [0, 0, 0], [0.03, 0, 0.33]], 0.7);
    const trazoMat = new THREE.MeshBasicMaterial({ color: hdr('#ffb04a', 2.4) }), trazo = new THREE.Mesh(new THREE.BufferGeometry(), trazoMat); trazo.position.y = 0.0062; s.add(trazo); const punta = new THREE.Mesh(new THREE.SphereGeometry(0.0055, 20, 14), new THREE.MeshBasicMaterial({ color: hdr('#ffd9a0', 9) })); s.add(punta);
    const cp = new THREE.Group(), alto = 0.42; const pata = (x: number, m: THREE.Material) => { const L = Math.hypot(alto, R / 2), G = new THREE.Group(); G.add(K.malla(K.torno([[0.0012, 0], [0.003, 0.02], [0.0085, 0.07], [0.0095, 0.16], [0.012, 0.28], [0.013, L - 0.02], [0.011, L]], 24, 60), m)); G.position.set(x, 0, 0); G.rotation.z = -Math.sign(x - R / 2) * -Math.atan2(R / 2, alto); return G; };
    const p1 = pata(0, la), p2 = pata(R, la); cp.add(p1, p2, K.malla(new THREE.CylinderGeometry(0.024, 0.024, 0.026, 48).rotateX(Math.PI / 2), laton('#e2bd78', 0.18), [R / 2, alto, 0]), K.malla(K.torno([[0.006, 0], [0.008, 0.02], [0.0065, 0.03], [0.009, 0.05], [0.0085, 0.08], [0.0005, 0.084]], 28, 40), la, [R / 2, alto + 0.02, 0]), K.malla(K.tubo([[R * 0.2, alto * 0.42, 0], [R * 0.5, alto * 0.47, 0], [R * 0.8, alto * 0.42, 0]], 0.0026, 24, 10), la)); cp.position.y = 0.007; s.add(cp);
    s.add(K.malla(new THREE.CylinderGeometry(0.0085, 0.0085, 0.34, 6).rotateZ(Math.PI / 2), mate('#c98a2e'), [0.05, 0.012, 0.4]), K.malla(K.losa(0.5, 0.035, 0.006, 0.002, 0.001, 2).rotateX(-Math.PI / 2), la, [-0.1, 0.008, -0.42]), po.m, haces([0.55, 0.95, -0.3], [-0.3, 0.05, -0.3], 3, 0.04));
    return { escena: s, luz: { ...SOL, dir: [0.95, 0.72, -0.95], fuerza: 4.2 }, cielo: cielo(1.3), caja: 0.9, centro: [0, 0.15, 0],
      mover: (t) => { const k = suave(entre(t, 0.0, g + 0.28)), a = -0.6 + k * Math.PI * 2; cp.rotation.y = -a; const n = Math.max(2, Math.round(120 * k)), P: number[][] = []; for (let i = 0; i <= n; i++) { const q = -0.6 + (i / n) * k * Math.PI * 2 + 1e-4; P.push([Math.cos(q) * R, 0, Math.sin(q) * R]); } trazo.geometry.dispose(); trazo.geometry = K.tubo(P, 0.0021, Math.max(8, n * 2), 8); punta.position.set(Math.cos(a) * R, 0.0085, Math.sin(a) * R); trazoMat.color.copy(hdr('#ffb04a', 1.7 + 2.2 * Math.exp(-(((t - g - 0.3) / 0.16) ** 2)))); po.mover(t); },
      toma: (t) => { const k = deriva(t, d), z = suave(entre(t, d - 0.55, d + 0.1)), [a, b] = pulso(t, 8); return { pos: [-0.25 + k * 0.15 + 0.1 * z + a * 0.004, 1.05 + z * 1.35 + b * 0.004, 2.35 - z * 2.1], mira: [0.02 * (1 - z) + a * 0.002, 0.20 - z * 0.20, 0.0], fov: 24.5, foco: 2.5, lente: 0.03, giro: a * 0.003 }; } };
  },
  // 6 · LA ESTRELLA: el círculo se vuelve arco de puente y su reflejo; las luces lo cruzan
  puente: (r, { cx, g, d }) => {
    const s = new THREE.Scene(), la = laton('#c98f3e', 0.3), wood = madera(r, 3, 0.3, 0, '#c79a6c'), R = 0.92, mundo = new THREE.Group(), po = polvo(r, 170, [4, 3.4, 0.7], [0, 0.9, 1], 13, 1.1);
    const te = new THREE.ShaderMaterial({ depthWrite: false, uniforms: { sol: { value: 0.18 }, f: { value: 1 } }, vertexShader: 'varying vec2 p; void main(){ p=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec2 p; uniform float sol, f; void main(){ float y=abs(p.y); vec2 q=vec2(p.x,y-sol); float r=length(q); vec3 c=mix(vec3(.34,.085,.016),vec3(.006,.016,.030),smoothstep(0.,2.4,y)); c+=vec3(1.,.31,.055)*exp(-r*1.15)*.62*f; c+=vec3(1.,.44,.11)*exp(-r*r*2.6)*.55*f; c=mix(c,vec3(3.2,1.25,.34)*f,smoothstep(.50,.485,r)); if(p.y<0.) c*=.40*exp(p.y*.30)*(.80+.20*sin(p.y*46.+sin(p.x*5.)*1.6)); gl_FragColor=vec4(c,1.); }` });
    const cie = new THREE.Mesh(new THREE.PlaneGeometry(20, 16), te); cie.position.z = -4; cie.renderOrder = -6; s.add(cie);
    // una mitad (arriba) y su reflejo (abajo, más apagado)
    const hacer = (reflejo: boolean) => { const G = new THREE.Group(), k = reflejo ? 0.05 : 1, mm = reflejo ? laton('#2c1908', 0.7) : la, md = reflejo ? mate('#241206') : wood; const arcos = [-0.13, 0.13].map((z) => { const P: number[][] = []; for (let i = 0; i <= 64; i++) { const a = Math.PI - (i / 64) * Math.PI; P.push([Math.cos(a) * R, Math.sin(a) * R, 0]); } const m = K.malla(K.tubo(P, 0.022, 128, 14), mm, [0, 0, z]); G.add(m); return m; }), trazo = new THREE.MeshBasicMaterial({ color: '#000', transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }), trazoM = new THREE.Mesh(arcos[1].geometry, trazo); trazoM.position.z = 0.17; trazoM.renderOrder = 9; G.add(trazoM); const N = 15, tir: THREE.Mesh[] = []; for (let i = 0; i < N; i++) for (const z of [-0.13, 0.13]) { const x = -R + (2 * R * (i + 1)) / (N + 1), h = Math.sqrt(R * R - x * x), m = K.malla(new THREE.CylinderGeometry(0.0035, 0.0035, h, 6).translate(0, h / 2, 0), mm, [x, 0.0, z]); m.userData.i = i; G.add(m); tir.push(m); }
      const tab = K.malla(K.losa(7, 0.045, 0.36, 0.004, 0.006, 2), md, [0, 0.02, 0]), can = K.malla(K.losa(7, 0.016, 0.02, 0.003, 0.003, 2), mm, [0, 0.055, 0.18]); G.add(tab, can);
      const luces = Array.from({ length: 31 }, (_, i) => { const a = Math.PI - (i / 30) * Math.PI, m = new THREE.Mesh(new THREE.SphereGeometry(reflejo ? 0.012 : 0.0125, 18, 12), new THREE.MeshBasicMaterial({ color: '#000' })); m.position.set(Math.cos(a) * R, Math.sin(a) * R, 0.155); G.add(m); return m; });
      const datos = Array.from({ length: 26 }, (_, i) => { const m = new THREE.Mesh(new THREE.SphereGeometry(0.010 + 0.007 * ruido(i), 14, 10), new THREE.MeshBasicMaterial({ color: hdr('#ffcf86', 5 * k) })); G.add(m); return m; });
      return { G, arcos, tir, luces, datos, k, trazo, trazoM }; };
    const arr = hacer(false), aba = hacer(true); aba.G.scale.y = -1; mundo.add(arr.G, aba.G); s.add(mundo);
    const q = 0.36, yo = [1, -1].map((v) => { const p = persona(r.tex.p, cx); p.g.scale.set(q, q * v, 1); p.g.position.set((540 - cx) * PX * q, v * (960 * PX * q + 0.012), v > 0 ? -0.02 : -0.02); p.u.rim.value = v > 0 ? 1.9 : 0.25; p.u.dir.value.set(0.1, 1); p.u.oscuro.value = v > 0 ? 0.17 : 0.03; s.add(p.g); return p; });
    const w = encendida(r, 'puentes', 0.36, 0.004, 0.13), wr = encendida(r, 'puentes', 0.36, 0.004, 0.02); w.g.position.set(0, 1.13, 0.1); wr.g.position.set(0, -1.13, 0.1); wr.g.scale.y = -1; sinSombra(w.g); sinSombra(wr.g); s.add(w.g, wr.g, po.m);
    const ave = new THREE.MeshBasicMaterial({ color: '#0a0503', side: THREE.DoubleSide }), aves = Array.from({ length: 9 }, (_, i) => { const G = new THREE.Group(), alas = [-1, 1].map((l) => { const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.012, 0, 0, -0.012, l * 0.05, 0.004, -0.004, l * 0.05, 0.004, -0.004, l * 0.05, 0.004, 0.006, 0, 0, 0.012], 3)); const m = new THREE.Mesh(q, ave); G.add(m); return m; }); const punta = [-1, 1].map((l, j) => { const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.005, 0, 0, -0.004, l * 0.055, -0.006, -0.012], 3)); const m = new THREE.Mesh(q, ave); m.position.set(l * 0.05, 0.004, 0); alas[j].add(m); return m; }); G.userData = { alas, punta, i }; G.rotation.x = 0.5; s.add(G); return G; });
    return { escena: s, luz: { ...SOL, dir: [0.25, 0.45, -1.3], fuerza: 6 }, cielo: cielo(1.6, 0.7), caja: 2.6, centro: [0, 0.4, 0],
      mover: (t) => {
        const brasa = 1 - suave(entre(t, 0.05, 0.85));   // el trazo del compás se enfría y queda el arco de latón
        for (const q of [arr, aba]) { q.trazo.color.copy(hdr('#ffa53a', brasa * (q.k > 0.5 ? 2.6 : 2.6 * brasa))); q.trazoM.visible = brasa > 0.01;
          q.tir.forEach((m) => { const p = llega(entre(t, 0.1 + m.userData.i * 0.045, 0.45 + m.userData.i * 0.045)); m.scale.y = Math.max(0.001, p); m.visible = p > 0.002; });
          q.luces.forEach((m, i) => { const x = t - (g - 0.1) - i * 0.026; (m.material as THREE.MeshBasicMaterial).color.copy(hdr('#ffbe62', q.k * (x < 0 ? 0.02 : 3.0 + 5 * Math.exp(-x * 7) + (t > g + 1.1 ? 7 * Math.exp(-(((i / 30 - ((t - g - 1.1) * 0.62) % 1.25) / 0.07) ** 2)) : 0)))); });
          q.datos.forEach((m, i) => { const v = 0.55 + 0.45 * ruido(i * 3), x = -2.6 + ((ruido(i) * 5.2 + Math.max(0, t - g) * v * 1.5) % 5.2), p = suave(entre(t, g + 0.1, g + 0.7)); m.position.set(i % 2 ? x : -x, 0.075, -0.1 + 0.2 * ruido(i * 9)); m.scale.set(p * 2.6, p, p); m.visible = p > 0.01; }); }
        w.luz(t, g - 0.1, 0.05); wr.luz(t, g - 0.1, 0.05); wr.hijas.forEach((h) => (h.userData.cara as THREE.MeshBasicMaterial).color.multiplyScalar(0.10)); te.uniforms.sol.value = 0.34 - 0.03 * t; po.mover(t);
        aves.forEach((G) => { const { alas, punta, i } = G.userData, f = i === 0 ? 0 : Math.ceil(i / 2), l = i % 2 ? 1 : -1, x = -2.2 + (t - g + 0.2) * 1.15 - f * 0.13 - 0.03 * ruido(i), y = 0.78 + f * l * 0.05 + 0.02 * Math.sin(t * 2 + i) + (t - g) * 0.05, al = Math.sin(t * 13 + i * 1.7) * 0.55 + 0.12; G.position.set(x, y, -1.2); G.scale.setScalar(1.15); alas[0].rotation.z = -al; alas[1].rotation.z = al; punta[0].rotation.z = al * 0.7; punta[1].rotation.z = -al * 0.7; });
      },
      toma: (t) => { const k = deriva(t, d), z = llega(entre(t, -0.25, 1.4)), [a, b] = pulso(t, 10); return { pos: [-0.5 + k * 0.55 + a * 0.01, 0.42 + b * 0.008, 8.6 + z * 1.4 - k * 0.5], mira: [a * 0.003, 0.50 * z + b * 0.003, 0], fov: 21.5, foco: 10 - k * 0.5, lente: 0.03, giro: a * 0.002 }; } };
  },
  // 7 · justicia social y ambiental: el nivel de burbuja encuentra el centro
  nivel: (r, { g, d }) => {
    const s = new THREE.Scene(), la = laton(), te = telon(r, -2.6, [0.5, 0.95], 0.9, 16, 21), po = polvo(r, 90, [1, 0.9, 0.7], [0, 0.3, 0.2], 17), G = new THREE.Group(), L = 0.33; s.add(te.G, K.malla(new THREE.PlaneGeometry(4, 3).rotateX(-Math.PI / 2), madera(r, 1.6, 1.4, Math.PI / 2)));
    const cu = new THREE.Shape(), W = L / 2 + 0.075, H = 0.17; cu.moveTo(-W, 0); cu.lineTo(W, 0); cu.lineTo(W, H); cu.lineTo(-W, H); cu.lineTo(-W, 0); const vent = new THREE.Path(); vent.moveTo(-L / 2, 0.062); vent.lineTo(L / 2, 0.062); vent.lineTo(L / 2, 0.142); vent.lineTo(-L / 2, 0.142); vent.lineTo(-L / 2, 0.062); cu.holes.push(vent); const cuerpo = K.malla(K.extruye(cu, 0.075, 0.004, 3), madera(r, 0.9, 3.2, Math.PI / 2, '#d9a878')); G.add(cuerpo, K.malla(K.losa(2 * W + 0.004, 0.012, 0.079, 0.003, 0.002, 2), la, [0, H + 0.005, 0]));
    for (const x of [-1, 1]) G.add(K.malla(K.losa(0.05, H + 0.004, 0.082, 0.006, 0.003, 3), la, [x * (W - 0.02), H / 2, 0]), K.malla(new THREE.SphereGeometry(0.007, 20, 12).scale(1, 1, 0.5), laton('#e2bd78', 0.2), [x * (W - 0.02), 0.04, 0.043]), K.malla(new THREE.SphereGeometry(0.007, 20, 12).scale(1, 1, 0.5), laton('#e2bd78', 0.2), [x * (W - 0.02), 0.13, 0.043]));
    const yT = 0.102, rT = 0.03, liq = new THREE.Mesh(new THREE.CylinderGeometry(rT * 0.93, rT * 0.93, L * 0.99, 48).rotateZ(Math.PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(0.62, 0.17, 0.012) })); liq.position.y = yT; const tubo = K.malla(new THREE.CylinderGeometry(rT, rT, L, 64, 1, true).rotateZ(Math.PI / 2), vidrio(1.3), [0, yT, 0]); tubo.castShadow = false; tubo.renderOrder = 6;
    const bur = new THREE.Mesh(new THREE.CapsuleGeometry(0.0185, 0.07, 12, 32).rotateZ(Math.PI / 2), new THREE.MeshBasicMaterial({ color: hdr('#ffd68a', 1.35) })); const bb = K.malla(new THREE.CapsuleGeometry(0.0195, 0.07, 12, 32).rotateZ(Math.PI / 2), vidrio(1.6)); bb.castShadow = false; bb.renderOrder = 7; G.add(liq, tubo, bur, bb); for (const x of [-0.062, 0.062]) G.add(K.malla(new THREE.TorusGeometry(rT * 1.02, 0.0016, 8, 48).rotateY(Math.PI / 2), mate('#1b0e06'), [x, yT, 0]));
    const cu1 = K.malla(K.losa(0.12, 0.06, 0.12, 0.004, 0.003, 2), madera(r, 0.4, 0.4, 0, '#b07b4c'), [0.2, 0.03, 0]); s.add(cu1, G, po.m, haces([0.55, 0.95, -0.35], [-0.35, 0.0, -0.35], 4, 0.05));
    return { escena: s, luz: { ...SOL, dir: [-1.0, 0.95, 0.75], fuerza: 4.2 }, cielo: cielo(1.7, 0.8), caja: 1.0, centro: [0, 0.15, 0],
      mover: (t) => { const q = 1 - suave(entre(t, 0.15, g)), a = 0.15 * q; G.rotation.z = a; G.position.set(-0.0, 0.002 + 0.05 * q, 0); cu1.position.x = 0.2 + 0.5 * (1 - q); cu1.visible = q > 0.02; const x = t - g, bx = 0.118 * suave(Math.min(1, a / 0.10)), rest = x > -0.3 ? 0.02 * Math.exp(-Math.max(0, x) * 4) * Math.sin(x * 11) : 0; bur.position.set(bx + rest, yT + 0.0085, 0.012); bb.position.copy(bur.position); (bur.material as THREE.MeshBasicMaterial).color.copy(hdr('#ffd68a', 1.2 + 2.6 * suave(entre(t, g - 0.05, g + 0.25)) * Math.exp(-Math.max(0, x) * 1.2))); po.mover(t); te.mover(t); },
      toma: (t) => { const k = deriva(t, d), [a, b] = pulso(t, 12); return { pos: [-0.5 + k * 0.32 + a * 0.005, 0.74 - k * 0.08 + b * 0.004, 2.95 - k * 0.42], mira: [a * 0.002, 0.13 + b * 0.002, 0], fov: 19, foco: 3.02 - k * 0.44, lente: 0.04, giro: a * 0.003 }; } };
  },
  // 8 · expandir: abre los brazos y el polvo dorado sale de ella
  abrir: (r, { cx, g, d }) => {
    const s = new THREE.Scene(), D = 4.4, fo = lugar(r.tex.f, cx, -1.5, D, [0.5, 0.60], 1.3), pe = persona(r.tex.p, cx), w = encendida(r, 'expandir', 0.165, 0.004); pe.u.dir.value.set(0.1, 1); w.g.position.set(0, 1.615, -0.35); sinSombra(w.g); const po = polvo(r, 420, [1.5, 1.7, 0.7], [0, 1.3, 0.1], 23, 1.5); s.add(fo.g, w.g, pe.g, po.m);
    return { escena: s, luz: SOL, cielo: cielo(), caja: 1.6, centro: [0, 1.4, 0],
      mover: (t) => { const k = w.luz(t, g - 0.12, 0.03), z = llega(entre(t, g - 0.1, g + 1.0)); pe.u.palabra.value = k; pe.u.rim.value = 1 + k * 0.5; fo.u.uF.value = 0.55 + 0.75 * z; w.hijas.forEach((h) => (h.position.x = h.userData.x0 * (0.84 + 0.16 * z))); po.mover(t, z, [0, 1.15, 0]); },
      toma: (t) => { const k = deriva(t, d), [a, b] = pulso(t, 14); return { pos: [a * 0.012, 1.3 + b * 0.009, D + k * 0.35], mira: [a * 0.004, 1.32 + b * 0.004, 0], fov: 20, foco: D + k * 0.35, lente: 0.045, giro: a * 0.004 }; } };
  },
  // 9 · toda la data → Wikipedia: un fichero de nogal; el cajón se abre y sale la luz
  fichero: (r, { g, d }) => {
    const s = new THREE.Scene(), la = laton(), frente = madera(r, 0.34, 0.16, Math.PI / 2, '#a8a08e'), marco = madera(r, 1, 0.2, 0, '#7d6448'), po = polvo(r, 150, [1.1, 1.3, 0.7], [0, 0.6, 0.5], 31, 1.2), W = 0.235, H = 0.165, nx = 5, ny = 9;
    const caj: { G: THREE.Group; i: number; j: number }[] = []; const fr = K.losa(W - 0.014, H - 0.014, 0.02, 0.004, 0.004, 3); { const uv = fr.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 4, uv.getY(i) * 4); }
    const tir = K.torno([[0.0005, 0.03], [0.008, 0.029], [0.0115, 0.022], [0.008, 0.013], [0.005, 0.006], [0.009, 0]], 32, 40).rotateX(Math.PI / 2), placa = K.losa(0.085, 0.036, 0.004, 0.004, 0.0015, 2), papel = mate('#e9d3a6');
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const G = new THREE.Group(); G.add(K.malla(fr, frente), K.malla(placa, la, [0, 0.026, 0.0115]), K.malla(K.losa(0.07, 0.022, 0.003, 0.002, 0.0008, 2), papel, [0, 0.026, 0.0135]), K.malla(tir, la, [0, -0.03, 0.01])); G.position.set((i - 2) * W, (j - 3) * H + 0.55, 0); s.add(G); caj.push({ G, i, j }); }
    s.add(K.malla(new THREE.PlaneGeometry(3, 3), marco, [0, 0.6, -0.006]));
    const ab = caj.find((c) => c.i === 2 && c.j === 2)!, hondo = 0.3, luzM = new THREE.MeshBasicMaterial({ color: '#000' }), caja = K.grupo(K.malla(new THREE.BoxGeometry(0.004, H * 0.62, hondo), marco, [-W * 0.42, -0.02, -hondo / 2]), K.malla(new THREE.BoxGeometry(0.004, H * 0.62, hondo), marco, [W * 0.42, -0.02, -hondo / 2]), new THREE.Mesh(new THREE.PlaneGeometry(W * 0.82, hondo).rotateX(-Math.PI / 2).translate(0, -0.02, -hondo / 2), luzM)); ab.G.add(caja);
    const fichas = Array.from({ length: 13 }, (_, i) => { const m = K.malla(K.losa(W * 0.74, H * 0.62, 0.0016, 0.003, 0.0005, 2), mate(i % 4 === 1 ? '#f1b85a' : '#ecd9b2', { emissive: '#ff9d35', emissiveIntensity: 0 }), [0, 0, -0.03 - i * 0.02]); ab.G.add(m); return m; });
    const w = encendida(r, 'Wikipedia', 0.075, 0.001); w.g.position.set(0, 0.915, 0.2); sinSombra(w.g); const punto = new THREE.PointLight('#ffa648', 0, 1.6, 1.6); punto.position.set(0, 0.5, 0.16); s.add(w.g, po.m, punto);
    return { escena: s, luz: { dir: [-1.5, 0.8, 0.62], tam: 0.03, color: '#ffcf96', fuerza: 4.6 }, cielo: { ...cielo(1.15, 0.25), lado: '#5f86ad', dirLado: [0.9, 0.3, 0.9] as V3 }, caja: 1.1, centro: [0, 0.6, 0.1],
      mover: (t) => { const k = llega(entre(t, 0.42, 1.25)), l = suave(entre(t, 0.5, 1.2)); ab.G.position.z = k * 0.27; luzM.color.copy(hdr('#ffb454', l * 5)); punto.intensity = l * 0.55; fichas.forEach((m, i) => { const q = llega(entre(t, 0.7 + i * 0.05, 1.5 + i * 0.05)); m.position.y = -0.005 + q * (0.05 + 0.035 * Math.sin(i * 1.7)); m.rotation.x = -0.12 * q; (m.material as THREE.MeshStandardMaterial).emissiveIntensity = l * 0.5; }); w.luz(t, g - 0.12, 0.045); w.hijas.forEach((h, i) => { h.visible = t > g - 0.3; h.position.y = -0.03 * (1 - llega(entre(t, g - 0.25 + i * 0.03, g + 0.4 + i * 0.03))); }); po.mover(t, l * 0.4, [0, 0.45, 0.1]); },
      toma: (t) => { const k = suave(entre(t, -0.4, d + 0.2)), z = suave(entre(t, 0.35, g + 0.5)), [a, b] = pulso(t, 16); return { pos: [0.95 - k * 0.62 + a * 0.005, 0.98 - z * 0.05 + b * 0.004, 3.3 - k * 0.45], mira: [0.04 - 0.04 * z + a * 0.002, 0.62 + 0.05 * z + b * 0.002, 0.05], fov: 19, foco: 3.35 - k * 0.65, lente: 0.045, giro: a * 0.003 }; } };
  },
  // 10 · cierre: la bombilla del principio, que se apaga
  ascua: (r, { d }) => {
    const s = new THREE.Scene(), bo = bombilla(0.3), po = polvo(r, 60, [0.8, 1.2, 0.7], [0, 0.3, 0], 41, 0.7); bo.g.position.set(0, 0.62, 0); s.add(bo.g, po.m);
    return { escena: s, luz: { ...SOL, fuerza: 0.6 }, cielo: cielo(0.15, 0.1), caja: 0.8, centro: [0, 0.4, 0], mover: (t) => { const k = 1 - suave(entre(t, 0.35, d - 0.05)); bo.prende(0.02 + 0.8 * k); bo.g.rotation.z = Math.sin(t * 1.4 + 1) * 0.03; po.mover(t); }, toma: () => ({ pos: [0, 0.3, 3.4], mira: [0, 0.3, 0], fov: 19.5, foco: 3.4, lente: 0.02 }) };
  },
};
