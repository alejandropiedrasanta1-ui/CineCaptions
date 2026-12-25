// CineCaptions · By Cinema Productions
// montaje/escenas9.ts — las escenas de porcelana del Estilo 9. `t` = segundos dentro del plano; `g` = el golpe (cuando se dice la palabra).
import * as THREE from 'three';
import { ligero, sinDifusa, type Entorno, type Escena, type Recursos } from './estudio89';
import * as K from './piezas89';
import { ruido, suave, llega, entre } from './piezas89';
type V3 = [number, number, number];

export const ENTORNO: Entorno = { base: '#8f97a3', ventana: '#fff6ea', fVentana: 5.2, tira: '#ffffff', fTira: 2.2, techo: '#dfe8f4', fTecho: 1.5, suelo: '#8a8f98' };
export const TONO = { azul: '#6483a8', lavanda: '#7a7799', coral: '#a5675f', arena: '#867d77', agua: '#5a7c80', salvia: '#64867a' };   // a contraste ≥ 3:1 con la porcelana
export const SOL = { dir: [-1.15, 1.2, 1.25] as V3, tam: 0.06, color: '#fff6ea', fuerza: 4.3 };
const PX = 2.011 / 1920;                                                          // metros por píxel del vídeo (la persona, a su tamaño)
export const manana = (dir: V3 = SOL.dir) => (t: number) => { const k = 1 - llega(entre(t, -0.25, 0.95)); return { ...SOL, dir: [dir[0] - 2.3 * k + t * 0.035, dir[1] - 0.35 * k, dir[2] - 0.25 * k] as V3, fuerza: SOL.fuerza * (1 + 0.12 * k) }; };
export const sacude = (t: number, golpes: number[], f = 0.0035) => golpes.reduce((a, g) => a + (t > g ? Math.exp(-(t - g) * 13) * Math.sin((t - g) * 52) * f : 0), 0);
export const cielo = (rebote: string, f = 2.9, r = 0.95) => ({ arriba: '#eef4ff', lado: '#fff4e6', dirLado: [-1, 0.4, 0.8] as V3, fuerza: f, rebote, fuerzaRebote: r });

// (el brillo del esmalte sale de un reflejo casi de espejo sobre blanco mate: el mismo aspecto que una capa de barniz aparte y la mitad de cálculo)
export const porcelana = (color = '#ebebea', extra: any = {}) => sinDifusa(new THREE.MeshStandardMaterial({ color, roughness: 0.17, envMapIntensity: 0.95, side: THREE.DoubleSide, ...extra }));
export const bizcocho = (color = '#e6e1d8', extra: any = {}) => sinDifusa(new THREE.MeshLambertMaterial({ color, side: THREE.DoubleSide, envMapIntensity: 0, reflectivity: 0, ...extra }));
export const deLetra = () => porcelana('#fbfaf8');
export const celadon = () => porcelana('#c9dccf');

// la persona dentro del plató: se ve con su propia luz (más un poco de la del plató) y echa sombra de verdad
export const persona = (tex: THREE.Texture, cx: number, z = 0) => {
  const g = new THREE.PlaneGeometry(1080 * PX, 1920 * PX), x = (540 - cx) * PX, y = 960 * PX;
  const mm = new THREE.MeshLambertMaterial({ map: tex, transparent: true, reflectivity: 0 });
  mm.onBeforeCompile = (q) => { q.fragmentShader = ligero(q.fragmentShader).replace('#include <map_fragment>', `#include <map_fragment>
    { vec3 c=pow(max(diffuseColor.rgb,vec3(0.)),vec3(1./2.2)); float l=dot(c,vec3(.2126,.7152,.0722)); c=mix(vec3(l),c,.86); c=.028+pow(c,vec3(.90))*.965; c*=vec3(1.02,1.,.985); diffuseColor.rgb=pow(c,vec3(2.2)); }`).replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance=diffuseColor.rgb*.52;'); };
  const m = new THREE.Mesh(g, mm); m.position.set(x, y, z); m.receiveShadow = true; m.renderOrder = 5;
  const s = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: tex, alphaTest: 0.5, colorWrite: false, depthWrite: false, side: THREE.DoubleSide })); s.position.set(x, y, z - 0.03); s.castShadow = true;
  return K.grupo(m, s);
};
// rama fuera de cuadro: de ella solo se ve la sombra de las hojas en la pared
export const rama = (p: V3, esc = 1, semilla = 1) => {
  const m = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide }), g = new THREE.Group();
  for (let k = 0; k < 3; k++) { const eje = new THREE.Group(); eje.rotation.z = -0.5 + k * 0.55 + ruido(semilla + k) * 0.2; const L = 0.9 + ruido(semilla * 3 + k) * 0.3, tallo = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.008, L, 5), m); tallo.position.y = L / 2; tallo.castShadow = true; eje.add(tallo);
    for (let i = 0; i < 9; i++) { const h = new THREE.Mesh(K.hojaPlanta(0.26 - i * 0.012, 0.075, 0.2, 0), m); h.castShadow = true; h.position.y = 0.12 + (i / 9) * (L - 0.12); h.rotation.set(0.3 * (ruido(i + k * 9) - 0.5), 0, (i % 2 ? 1 : -1) * (0.75 + 0.25 * ruido(i * 7 + k))); eje.add(h); } g.add(eje); }
  g.position.set(...p); g.scale.setScalar(esc); g.rotation.z = Math.PI * 0.86; return g;
};
export const palabra3d = (r: Recursos, letra: string, texto: string, em: number, fondo: number, mat: THREE.Material, junta = 0, bisel = 0.016) => {
  const { letras, ancho } = K.letras3d(r.letra[letra], texto, em, fondo, em * bisel, junta), g = new THREE.Group();
  const hijas = letras.map((l) => { const e = new THREE.Group(), m = K.malla(l.g, mat); m.position.x = -l.w / 2; e.add(m); e.position.x = l.x + l.w / 2 - ancho / 2; e.userData.x0 = e.position.x; g.add(e); return e; });
  return { g, hijas, ancho };
};
// letras en arco, como el rótulo de un museo alrededor del nicho
const arco3d = (r: Recursos, texto: string, em: number, radio: number, mat: THREE.Material) => {
  const { letras, ancho } = K.letras3d(r.letra.inter, texto, em, 0.012, 0.0014, em * 0.03), g = new THREE.Group();
  const hijas = letras.map((l) => { const e = new THREE.Group(), a = (l.x + l.w / 2 - ancho / 2) / radio, m = K.malla(l.g, mat); m.position.x = -l.w / 2; e.add(m); e.position.set(Math.sin(a) * radio, Math.cos(a) * radio, 0); e.rotation.z = -a; g.add(e); return e; });
  return { g, hijas };
};
// rótulo de una escena de concepto: línea fina y la palabra grande, en porcelana, detrás del objeto
export const rotulo = (r: Recursos, chico: string, grande: string, em: number, p: V3, por: THREE.Material) => {
  por = deLetra(); const G = new THREE.Group(), a = palabra3d(r, 'inter', chico, em * 0.36, 0.012, por, em * 0.008, 0.02), b = palabra3d(r, 'dm', grande, em, em * 0.26, por); a.g.position.y = em * 0.86; G.add(a.g, b.g); G.traverse((o) => { o.castShadow = false; }); G.position.set(...p);
  const entra = (hs: THREE.Object3D[], t: number, t0: number, salto: number) => hs.forEach((h, i) => { const k = llega(entre(t, t0 + i * salto, t0 + 0.55 + i * salto)); h.position.z = (1 - k) * -0.16; h.scale.setScalar(0.86 + 0.14 * k); h.visible = k > 0.02; });
  return { G, mover: (t: number, tc: number, tg: number) => { entra(a.hijas, t, tc, 0.014); entra(b.hijas, t, tg, 0.024); } };
};
export const plinto = (r0: number, h: number, mat: THREE.Material) => K.malla(K.tornoRecto([[0, h], [r0 - 0.006, h], [r0, h - 0.006], [r0, 0.006], [r0 - 0.006, 0], [0, 0]], 120), mat);
const deriva = (t: number, d: number) => entre(t, -0.4, d + 0.4);                 // cámara muy lenta y constante

type Hacer = (r: Recursos, o: { cx: number; g: number; d: number }) => Escena;
export const ESCENAS: Record<string, Hacer> = {
  // 1 · el nicho: la palabra en porcelana detrás de la cabeza
  nicho: (r, { cx, g, d }) => {
    const s = new THREE.Scene(), por = porcelana();
    s.add(K.malla(K.paredNicho(4, 4, 0.7, -0.4, 1.62, 0.26), bizcocho(TONO.azul), [0, 0, -0.42]), K.malla(new THREE.PlaneGeometry(2, 4), bizcocho('#6c8cb3'), [0, 1.5, -0.68]));
    s.add(rama([-2.3, 3.95, 2.1], 1.15, 2));
    const a = arco3d(r, '¿Cómo aplicarías el', 0.064, 0.392, deLetra()); a.g.position.set(0, 1.62, -0.405); s.add(a.g);
    const w = palabra3d(r, 'dm', 'conocimiento', 0.144, 0.038, deLetra()); w.g.position.set(0, 1.498, -0.33); s.add(w.g);
    const li = K.libroAbierto(0.26, 0.18, 0.05), libro = K.grupo(K.malla(li.hojas, por), K.malla(li.tapa, porcelana('#c3d2e4'))); s.add(libro);
    const pag = [0, 1, 2].map(() => { const m = K.malla(new THREE.BufferGeometry(), por); libro.add(m); return m; });
    const vuelan = palabra3d(r, 'dm', 'conocimiento', 0.052, 0.012, deLetra()); vuelan.hijas.forEach((h) => { s.add(h); h.visible = false; }); const p0 = new THREE.Vector3(0.262, 1.19, 0.16);
    s.add(persona(r.tex.p, cx));
    return { escena: s, luz: manana(), cielo: cielo('#8fb0d8'), caja: 1.5, centro: [0, 1.35, -0.2],
      mover: (t) => {
        a.hijas.forEach((h, i) => { const p = llega(entre(t, -0.5 + i * 0.03, 0.05 + i * 0.03)); h.position.z = (1 - p) * 0.12; h.scale.setScalar(0.9 + 0.1 * p); });
        w.hijas.forEach((h, i) => { const p = llega(entre(t, -0.55 + i * 0.03, 0.2 + i * 0.03)); const u = t - (0.12 + i * 0.055) - 0.62, salto = u > 0 ? Math.exp(-u * 7) * Math.sin(u * 15) : 0; h.position.z = (1 - p) * 0.3 + salto * 0.085; h.scale.setScalar(1 + salto * 0.07); });
        vuelan.hijas.forEach((h, i) => { const k = entre(t, 0.12 + i * 0.055, 0.74 + i * 0.055), q = k * k * (3 - 2 * k), x1 = w.hijas[i].userData.x0; h.visible = k > 0 && k < 1; const B = (a: number, b: number, c: number, e: number) => (1 - q) ** 3 * a + 3 * (1 - q) ** 2 * q * b + 3 * (1 - q) * q * q * c + q ** 3 * e; h.position.set(B(p0.x, 0.36, x1 + 0.16, x1), B(p0.y, 1.46, 1.72, 1.53), B(p0.z, 0.12, -0.14, -0.29)); h.rotation.set(0, (1 - q) * 5, (1 - q) * -1.2); h.scale.setScalar(0.25 + 1.5 * q * (1 - 0.9 * suave((q - 0.62) / 0.38))); });
        libro.scale.setScalar(0.86); libro.position.set(0.262, 1.16 + Math.sin(t * 1.3) * 0.006, 0.17); libro.rotation.set(0.66, -0.3 + t * 0.05, 0.1 + Math.sin(t * 1.1) * 0.02);
        pag.forEach((m, i) => { const k = suave(entre(t, 0.15 + i * 0.5, 1.15 + i * 0.5)); m.geometry.dispose(); m.geometry = K.paginaCurva(0.122, 0.17, 0.14 + k * (Math.PI - 0.28), 0.9 * Math.sin(k * Math.PI) + 0.25 * (1 - 2 * k)); m.position.set(0, 0.016, 0); m.visible = k > 0 && k < 1; });
      },
      toma: (t) => { const k = deriva(t, d); return { pos: [0.03 - k * 0.07, 1.41, 4.55 - k * 0.2], mira: [0, 1.365, 0], fov: 19.8, foco: 4.55 - k * 0.2, lente: 0.009 }; } };
  },
  // 3 · Ingeniería Ambiental: del engranaje brota la planta
  brote: (r, { g, d }) => {
    const s = new THREE.Scene(), por = porcelana(), cel = celadon();
    s.add(K.malla(K.ciclorama(8, 1.3, 0.8, 5), bizcocho(TONO.salvia)));
    const pl = plinto(0.235, 0.12, por); s.add(pl); const ro = rotulo(r, 'Ingeniería', 'Ambiental', 0.146, [0, 0.93, -0.36], por); s.add(ro.G);
    const eng = K.malla(K.engranaje(0.175, 14, 0.07, 0.088), por, [0, 0.156, 0]); s.add(eng);
    const eng2 = K.malla(K.engranaje(0.1, 8, 0.055, 0.03).rotateX(Math.PI / 2), por, [0.235, 0.1, 0.17]); eng2.rotation.x = -0.12; s.add(eng2);
    s.add(K.malla(new THREE.SphereGeometry(0.084, 48, 24).scale(1, 0.34, 1), bizcocho('#a3917d'), [0, 0.17, 0]));
    const tallos = [{ a: 0.25, l: 0.42, c: 0.03, e: 0 }];
    const planta = tallos.map((q, k) => { const G = new THREE.Group(); G.position.set(0, 0.185, 0); G.rotation.y = q.a; const hojas = Array.from({ length: 7 }, (_, i) => { const e = new THREE.Group(), m = K.malla(K.hojaPlanta(0.235 - Math.floor(i / 2) * 0.042, 0.115 - Math.floor(i / 2) * 0.017, i === 6 ? -0.15 : -0.75, 0.5), cel); e.add(m); G.add(e); return e; }); const st = K.malla(new THREE.BufferGeometry(), cel); G.add(st); s.add(G); return { G, hojas, st, q }; });
    return { escena: s, luz: manana([-1.3, 1.25, 1.0]), cielo: cielo('#a4c4b8'), caja: 1.0, centro: [0, 0.35, 0],
      mover: (t) => {
        ro.mover(t, 0.0, g - 0.1); const giro = 0.9 * llega(entre(t, -0.3, 1.5)) + t * 0.12; eng.rotation.y = giro; eng2.rotation.z = -giro * 0.8;
        planta.forEach(({ hojas, st, q }) => { const k = llega(entre(t, 0.02 + q.e, g + 0.25 + q.e)), L = q.l * (0.08 + 0.92 * k), punto = (u: number) => [Math.sin(u * 1.5) * q.c * L * 2.2, u * L, Math.sin(u * 2.4 + 0.4) * 0.02] as V3;
          st.geometry.dispose(); st.geometry = K.tubo([0, 0.25, 0.5, 0.75, 1].map(punto), 0.0085, 30, 10, 0.55);
          hojas.forEach((h, i) => { const u = i === 6 ? 1 : 0.4 + Math.floor(i / 2) * 0.24, n = llega(entre(k, u * 0.62, u * 0.62 + 0.42)); h.position.set(...punto(Math.min(1, u) )); h.scale.setScalar(Math.max(0.001, n)); h.rotation.set(0, i * Math.PI + Math.floor(i / 2) * 1.25 + 0.9, 0); (h.children[0] as THREE.Mesh).rotation.x = (i === 6 ? 0.12 : 0.95 - 0.5 * (1 - n) - 0.32 * Math.floor(i / 2) * 0.5) + Math.sin(t * 1.4 + i) * 0.02; }); });
      },
      toma: (t) => { const k = deriva(t, d); return { pos: [0.5 - k * 0.3, 1.06 + k * 0.05, 4.15 - k * 0.2], mira: [0.02, 0.575, 0], fov: 19.5, foco: 4.15 - k * 0.2, lente: 0.02 }; } };
  },
  // 4 · aplicar todos los conocimientos: los libros se posan a su lado
  libros: (r, { cx, g, d }) => {
    const s = new THREE.Scene(), por = porcelana(), pared = bizcocho(TONO.arena);
    s.add(K.malla(new THREE.PlaneGeometry(6, 5), pared, [0, 1.6, -0.5]), rama([-2.35, 4.1, 2.1], 1.2, 5));
    const w = palabra3d(r, 'dm', 'aplicar', 0.25, 0.045, deLetra()); w.g.position.set(0.0, 1.545, -0.38); s.add(w.g);
    const col = K.malla(K.tornoRecto([[0, 0.8], [0.15, 0.8], [0.156, 0.794], [0.156, 0.775], [0.13, 0.76], [0.13, 0], [0, 0]], 96), por, [0.285, 0, -0.06]); s.add(col);
    const datos = [[0.25, 0.052, 0.19, '#ebe8e3', 0.1], [0.245, 0.04, 0.18, '#b9cade', -0.16], [0.255, 0.058, 0.17, '#ebe8e3', 0.22], [0.21, 0.036, 0.16, '#dcb9ae', -0.05], [0.2, 0.046, 0.15, '#ebe8e3', 0.3]] as const; let y = 0.8;
    const libros = datos.map(([wd, h, de, c, a], i) => { const q = K.libroCerrado(wd, h, de), l = K.grupo(K.malla(q.tapa, porcelana(c)), K.malla(q.hojas, bizcocho('#f0ece4'))); l.userData = { y: y + h / 2, a, i }; y += h; l.position.set(0.285, 0, -0.06); s.add(l); return l; });
    s.add(persona(r.tex.p, cx + 100));
    return { escena: s, luz: manana(), cielo: cielo('#d8bfa6'), caja: 1.5, centro: [0, 1.25, -0.1],
      mover: (t) => {
        w.hijas.forEach((h, i) => { const p = llega(entre(t, g - 0.18 + i * 0.03, g + 0.5 + i * 0.03)); h.position.z = (1 - p) * -0.09; h.visible = p > 0.01; });
        libros.forEach((l) => { const { y: y0, a, i } = l.userData, t0 = 0.12 + i * 0.26, k = entre(t, t0, t0 + 0.42), c = 1 - k * k; l.visible = k > 0; l.position.y = y0 + (k < 1 ? c * 0.16 + 0.05 * Math.sin(k * Math.PI) : 0); l.position.x = 0.285 + (k < 1 ? c * 0.5 : 0); l.rotation.set((k < 1 ? c : 0) * 0.35, a + (k < 1 ? c : 0) * 0.8, (k < 1 ? c : 0) * -0.25); });
      },
      toma: (t) => { const k = deriva(t, d); return { pos: [-0.05 + k * 0.08, 1.3 + sacude(t, [0.54, 0.8, 1.06, 1.32, 1.58]), 4.3 - k * 0.22], mira: [0.0, 1.24, 0], fov: 19.6, foco: 4.3 - k * 0.22, lente: 0.009 }; } };
  },
  // 5 · el taller: el barro se vuelve jarrón en el torno
  torno: (r, { g, d }) => {
    const s = new THREE.Scene(), por = porcelana();
    s.add(K.malla(K.ciclorama(8, 1.3, 0.8, 5), bizcocho(TONO.lavanda)));
    const rueda = K.grupo(K.malla(K.tornoRecto([[0, 0.085], [0.25, 0.085], [0.262, 0.079], [0.262, 0.056], [0.25, 0.05], [0.05, 0.05], [0.05, 0], [0, 0]], 120), por)); s.add(rueda, K.malla(K.tornoRecto([[0, 0.03], [0.32, 0.03], [0.33, 0.02], [0.33, 0], [0, 0]], 120), por));
    const marca = K.malla(new THREE.TorusGeometry(0.21, 0.0028, 10, 120, 5.6).rotateX(Math.PI / 2), porcelana('#aaa6cc'), [0, 0.085, 0]); rueda.add(marca);
    const v = K.malla(new THREE.BufferGeometry(), por); v.position.y = 0.086; s.add(v); const ro = rotulo(r, 'durante el', 'taller', 0.25, [0, 0.72, -0.36], por); s.add(ro.G);
    return { escena: s, luz: manana([-1.4, 1.15, 0.9]), cielo: cielo('#bdb9e0'), caja: 1.0, centro: [0, 0.3, 0],
      mover: (t) => { ro.mover(t, 0.35, g - 0.1); const k = suave(entre(t, 0.0, Math.max(0.9, g + 0.1))); v.geometry.dispose(); v.geometry = K.jarron(k); rueda.rotation.y = t * 9 - 1.6 * t * t; const b = (1 - k) * 0.006; v.position.x = Math.cos(t * 26) * b; v.position.z = Math.sin(t * 26) * b; },
      toma: (t) => { const k = deriva(t, d); return { pos: [-0.35 + k * 0.25, 1.03, 4.0 - k * 0.2], mira: [0, 0.5, 0], fov: 19.5, foco: 4.0 - k * 0.2, lente: 0.02 }; } };
  },
  // 6 · LA ESTRELLA: el puente se arma arco a arco y la información lo cruza
  puente: (r, { cx, g, d }) => {
    const s = new THREE.Scene(), por = porcelana(), LUZ = 0.86, PIL = 0.2, W = LUZ + PIL, ALTO = 1.9, D = 0.62;
    const fondo = K.malla(new THREE.PlaneGeometry(40, 24), bizcocho(TONO.azul), [0, 2, -5]); fondo.castShadow = false; s.add(fondo);
    const tramo = K.tramoArco(LUZ, PIL, ALTO, D, 0.17), corn = K.losa(W * 0.998, 0.045, D + 0.12, 0.004, 0.006, 3), peto = K.pretil(W * 0.998, 0.6, 0.06, 7), rem = K.losa(W * 0.998, 0.04, 0.1, 0.004, 0.01, 4), base = K.losa(PIL + 0.07, 0.12, D + 0.08, 0.004, 0.008, 3);
    const tramos = [-3, -2, -1, 0, 1, 2, 3].map((i) => { const G = new THREE.Group(); G.add(K.malla(tramo, por, [0, -ALTO, 0]), K.malla(corn, por), K.malla(peto, por, [0, 0.02, D / 2 - 0.03]), K.malla(rem, por, [0, 0.63, D / 2 - 0.03]), K.malla(base, por, [-W / 2, -ALTO + 0.02, 0]), K.malla(base, por, [W / 2, -ALTO + 0.02, 0])); G.position.x = i * W; G.userData.i = i; s.add(G); return G; });
    const w = palabra3d(r, 'dm', 'puentes', 0.66, 0.14, deLetra()); w.g.position.set(0.02, 1.47, -0.85); s.add(w.g);
    const cosas = ['a', 'ñ', 'Ω', 'é', '7', 'g', 'k', '&', 'R', 'ú'].map((c, i) => { const f = r.letra.dm.data as any, L = palabra3d(r, f.glyphs[c] ? 'dm' : 'inter', c, 0.36, 0.09, porcelana(i % 3 === 1 ? '#b9cade' : i % 3 === 2 ? '#dcb9ae' : '#ebe8e3')); L.g.userData.i = i; s.add(L.g); return L.g; });
    const chico = palabra3d(r, 'inter', 'generar más', 0.2, 0.02, deLetra(), 0.004, 0.02); chico.g.position.set(0.02, 2.1, -0.85); s.add(chico.g);
    s.add(persona(r.tex.p, cx));
    const G0 = g;
    return { escena: s, luz: manana([-1.2, 1.3, 1.15]), cielo: cielo('#9dbbe0', 2.9, 1.1), caja: 3.4, centro: [0, 0.2, 0],
      mover: (t) => {
        tramos.forEach((T) => { const i = Math.abs(T.userData.i), t0 = G0 - 0.12 + (i - 1) * 0.2, x = entre(t, t0, t0 + 0.42), k = i ? 1 - (1 - x) ** 3 : 1; T.position.y = (1 - k) * -2.9 + (i && x >= 1 ? -0.035 * Math.exp(-(t - t0 - 0.42) * 14) * Math.sin((t - t0 - 0.42) * 40) : 0); T.visible = k > 0; });
        w.hijas.forEach((h, i) => { const p = llega(entre(t, G0 - 0.1 + i * 0.035, G0 + 0.6 + i * 0.035)); h.position.y = (1 - p) * -0.7; h.visible = p > 0.005; });
        const sube = 0.09 + 0.16 * suave(entre(t, G0 + 0.95, d + 0.35)); w.g.position.y = 1.47 + sube; chico.g.position.y = 2.1 + sube * 0.9;
        chico.hijas.forEach((h, i) => { const p = llega(entre(t, G0 - 0.12 + i * 0.015, G0 + 0.4 + i * 0.015)); h.scale.setScalar(0.86 + 0.14 * p); h.position.z = (1 - p) * -0.3; h.visible = p > 0.02; });
        cosas.forEach((c) => { const i = c.userData.i, x = -1.22 - i * 0.44 + (t - G0 - 0.34) * 1.35, paso = Math.abs(Math.sin(t * 7.5 + i * 1.3)); c.position.set(x, 0.024 + paso * 0.035, D / 2 + 0.035); c.rotation.set(0, 0.12, Math.sin(t * 7.5 + i * 1.3) * -0.07); c.visible = t > G0 + 0.34 && x > -3.6; });
      },
      toma: (t) => { const k = suave(entre(t, G0 - 0.78, G0 + 0.32)), z = deriva(t, d), q = suave(entre(t, G0 + 0.95, d + 0.35)); return { pos: [-k * (2.0 - z * 0.7) + q * 1.9, 1.28 - k * 0.55 - q * 0.25, 4.6 + k * 7.6 + z * 0.25 + q * 1.7], mira: [0, 1.22 - k * 0.67 - q * 0.06 + sacude(t, [G0 + 0.1, G0 + 0.3, G0 + 0.5], 0.012), 0], fov: 19.6, foco: 4.6 + k * 7.8 + z * 0.25 + q * 1.7, lente: 0.01 + 0.012 * k }; } };
  },
  // 7 · justicia social y ambiental: la balanza encuentra su sitio
  balanza: (r, { g, d }) => {
    const s = new THREE.Scene(), por = porcelana(), cel = celadon(), hilo = porcelana('#d8d2ca');
    s.add(K.malla(K.ciclorama(8, 1.3, 0.8, 5), bizcocho(TONO.coral)));
    s.add(K.malla(K.torno([[0, 0.05], [0.0001, 0.05], [0.12, 0.045], [0.155, 0.03], [0.16, 0.012], [0.155, 0]], 96), por), K.malla(K.torno([[0.05, 0.03], [0.036, 0.07], [0.02, 0.13], [0.026, 0.2], [0.019, 0.3], [0.015, 0.45], [0.02, 0.56], [0.028, 0.6], [0.012, 0.64], [0.0005, 0.645]], 72), por), K.malla(new THREE.SphereGeometry(0.03, 40, 28), por, [0, 0.665, 0]));
    const viga = new THREE.Group(); viga.position.y = 0.6; viga.add(K.malla(K.tubo([[-0.29, 0.0, 0], [-0.2, 0.035, 0], [-0.09, 0.012, 0], [0, 0.03, 0], [0.09, 0.012, 0], [0.2, 0.035, 0], [0.29, 0.0, 0]], 0.0115, 90, 18), por), K.malla(new THREE.SphereGeometry(0.018, 28, 20), por, [-0.29, 0, 0]), K.malla(new THREE.SphereGeometry(0.018, 28, 20), por, [0.29, 0, 0])); s.add(viga);
    const plato = K.torno([[0.0005, 0], [0.05, 0.002], [0.1, 0.014], [0.132, 0.038], [0.136, 0.042], [0.13, 0.043], [0.097, 0.021], [0.05, 0.009], [0.0005, 0.008]], 84);
    const platos = [-1, 1].map((l) => { const G = new THREE.Group(); G.add(K.malla(plato, por, [0, -0.36, 0])); for (let i = 0; i < 3; i++) { const a = i * 2.094 + 0.5; G.add(K.malla(K.tubo([[0, 0, 0], [Math.cos(a) * 0.066, -0.16, Math.sin(a) * 0.066], [Math.cos(a) * 0.132, -0.32, Math.sin(a) * 0.132]], 0.0022, 12, 6), hilo)); } G.userData.l = l; s.add(G); return G; });
    const gente = [[-0.05, 0.02, 0.15], [0.045, 0.035, 0.125], [0.005, -0.05, 0.17]].map(([x, z, h], i) => { const m = K.malla(K.peon(h), i === 1 ? porcelana('#efcfc6') : por, [x, -0.35, z]); platos[0].add(m); return m; });
    const arbol = K.grupo(K.malla(K.torno([[0.02, 0], [0.013, 0.03], [0.011, 0.09], [0.0005, 0.1]], 24, 20), por)); [[0, 0.15, 0, 0.062], [0.045, 0.125, 0.02, 0.043], [-0.046, 0.125, 0.012, 0.045], [0.01, 0.12, -0.045, 0.046], [0.012, 0.205, 0.004, 0.042]].forEach(([x, y, z, q]) => arbol.add(K.malla(new THREE.SphereGeometry(q, 36, 26), cel, [x, y, z]))); platos[1].add(arbol);
    const ro = rotulo(r, 'en temas de', 'justicia', 0.235, [0, 0.98, -0.36], por); s.add(ro.G); const so = palabra3d(r, 'dm', 'social', 0.072, 0.02, deLetra()), am = palabra3d(r, 'dm', 'ambiental', 0.072, 0.02, deLetra()); so.g.position.set(-0.285, 0.1, 0.02); am.g.position.set(0.268, 0.1, 0.02); s.add(so.g, am.g); for (const q of [so, am]) q.g.traverse((o) => { o.castShadow = false; }); const gs = 0.76;                                                              // «social»: la gente; `g`: «ambiental», el árbol
    return { escena: s, luz: manana([-1.3, 1.2, 1.0]), cielo: cielo('#e8aaa0'), caja: 1.0, centro: [0, 0.4, 0],
      mover: (t) => {
        ro.mover(t, -0.35, 0.18); for (const [q, t0] of [[so, gs - 0.05], [am, g - 0.05]] as const) q.hijas.forEach((h, i) => { const p = llega(entre(t, t0 + i * 0.02, t0 + 0.4 + i * 0.02)); h.scale.setScalar(0.85 + 0.15 * p); h.position.z = (1 - p) * -0.1; h.visible = p > 0.03; });
        gente.forEach((m, i) => { const k = entre(t, gs - 0.36 + i * 0.09, gs - 0.02 + i * 0.09); m.visible = k > 0; m.position.y = -0.35 + (1 - k * k) * 0.3; m.scale.setScalar(Math.min(1, 0.2 + k * 2)); });
        const ka = entre(t, g - 0.34, g); arbol.visible = ka > 0; arbol.position.set(0, -0.35 + (1 - ka * ka) * 0.3, 0); arbol.scale.setScalar(Math.min(1, 0.2 + ka * 2));
        const osc = (x: number, f: number, m: number) => (x <= 0 ? 0 : 1 - Math.exp(-x * m) * Math.cos(x * f)); const a = 0.2 * osc(t - gs, 6.5, 3.6) - 0.2 * osc(t - g, 6.0, 3.4); viga.rotation.z = a;
        platos.forEach((P) => { const l = P.userData.l; P.position.set(Math.cos(a) * 0.29 * l, 0.6 + Math.sin(a) * 0.29 * l, 0); P.rotation.z = -Math.sin((t - gs) * 5) * 0.03 * Math.exp(-Math.max(0, t - gs)); });
      },
      toma: (t) => { const k = deriva(t, d); return { pos: [0.5 - k * 0.35, 0.92 + sacude(t, [gs - 0.02, gs + 0.07, gs + 0.16, g], 0.004), 5.0 - k * 0.25], mira: [0, 0.61, 0], fov: 19.5, foco: 5.0 - k * 0.25, lente: 0.02 }; } };
  },
  // 8 · expandir: la pared se abre en ondas desde sus manos
  ondas: (r, { cx, g, d }) => {
    const s = new THREE.Scene(), por = porcelana(), pared = bizcocho(TONO.lavanda);
    s.add(K.malla(new THREE.PlaneGeometry(8, 6), pared, [0, 1.6, -0.62]));
    const aros = Array.from({ length: 9 }, (_, i) => { const R = 0.2 + i * 0.135, m = K.malla(K.tornoRecto([[R - 0.055, 0], [R - 0.05, 0.03], [R - 0.043, 0.036], [R + 0.043, 0.036], [R + 0.05, 0.03], [R + 0.055, 0]], 160).rotateX(Math.PI / 2), pared, [0, 1.16, -0.62]); s.add(m); return m; });
    const w = palabra3d(r, 'dm', 'expandir', 0.2, 0.045, deLetra()); w.g.position.set(0, 1.575, -0.4); s.add(w.g);
    s.add(persona(r.tex.p, cx));
    return { escena: s, luz: manana([-1.5, 1.35, 0.95]), cielo: cielo('#bdb9e0'), caja: 1.5, centro: [0, 1.25, -0.2],
      mover: (t) => {
        aros.forEach((m, i) => { const k = llega(entre(t, g - 0.25 + i * 0.075, g + 0.45 + i * 0.075)), o = Math.sin((t - g) * 4.2 - i * 0.75) * 0.5 + 0.5; m.scale.set(0.6 + 0.4 * k, 0.6 + 0.4 * k, Math.max(0.001, k * (0.5 + 1.3 * o))); m.visible = k > 0.001; });
        const k = llega(entre(t, g - 0.05, g + 0.9)); w.hijas.forEach((h, i) => { const p = llega(entre(t, g - 0.15 + Math.abs(i - 3.5) * 0.04, g + 0.45 + Math.abs(i - 3.5) * 0.04)); h.position.x = h.userData.x0 * (0.62 + 0.38 * k); h.position.z = (1 - p) * -0.2; h.visible = p > 0.01; });
      },
      toma: (t) => { const k = deriva(t, d); return { pos: [0, 1.3, 4.25 + k * 0.45], mira: [0, 1.25, 0], fov: 19.8, foco: 4.25 + k * 0.45, lente: 0.009 }; } };
  },
  // 9 · toda la data: columnas que crecen por delante y por detrás
  datos: (r, { cx, g, d }) => {
    const s = new THREE.Scene(), por = porcelana();
    s.add(K.malla(new THREE.PlaneGeometry(8, 6), bizcocho(TONO.agua), [0, 1.6, -1.7]));
    const w = palabra3d(r, 'dm', 'data', 0.4, 0.07, deLetra()); w.g.position.set(-0.02, 1.54, -0.5); s.add(w.g);
    const P: [number, number, number, number, string][] = []; for (let i = 0; i < 11; i++) P.push([-0.75 + i * 0.15, -0.95 - 0.25 * ruido(i), 0.062, 1.0 + 0.62 * Math.abs(Math.sin(i * 1.7 + 0.6)), i % 4 === 2 ? '#b9cade' : '#ebe8e3']);
    for (const [x, z, R, h] of [[-0.36, 0.42, 0.06, 0.93], [-0.235, 0.5, 0.055, 0.8], [0.3, 0.45, 0.06, 1.02], [0.41, 0.36, 0.055, 1.18], [0.18, 0.62, 0.05, 0.74], [-0.45, 0.3, 0.05, 1.12]]) P.push([x, z, R, h, x > 0.35 ? '#dcb9ae' : '#ebe8e3']);
    const cols = P.map(([x, z, R, h, c], i) => { const m = K.malla(K.tornoRecto([[0, 1.9], [R - 0.012, 1.9], [R - 0.004, 1.896], [R, 1.888], [R, 0], [0, 0]], 64), porcelana(c)); m.position.set(x, 0, z); m.userData = { h, i, x }; s.add(m); return m; });
    s.add(persona(r.tex.p, cx));
    return { escena: s, luz: manana(), cielo: cielo('#a9cccb'), caja: 1.7, centro: [0, 1.2, -0.3],
      mover: (t) => { cols.forEach((m) => { const { h, i, x } = m.userData, k = llega(entre(t, -0.1 + Math.abs(x) * 0.5 + (i % 3) * 0.05, 0.75 + Math.abs(x) * 0.5 + (i % 3) * 0.05)); m.position.y = h * k - 1.9 + Math.sin(t * 2 + i) * 0.006; }); w.hijas.forEach((h, i) => { const p = llega(entre(t, g - 0.15 + i * 0.04, g + 0.5 + i * 0.04)); h.position.y = (1 - p) * -0.35; h.visible = p > 0.01; }); },
      toma: (t) => { const k = deriva(t, d); return { pos: [0.22 - k * 0.4, 1.32, 4.4 - k * 0.3], mira: [0, 1.25, 0], fov: 19.6, foco: 4.4 - k * 0.3, lente: 0.03 }; } };
  },
  // 10 · toda la data ordenada: una torre redonda de tomos; se colocan solos y el último entra al decirlo
  tomos: (r, { g, d }) => {
    const s = new THREE.Scene(), por = porcelana(), tint = [por, por, porcelana('#bccbdd'), por, porcelana('#dcc0b8'), por, por, porcelana('#d5dfd3')]; s.add(K.malla(K.ciclorama(8, 1.5, 0.9, 5), bizcocho(TONO.azul)));
    const torre = new THREE.Group(), pisos = 3, H = 0.225, R = 0.235; s.add(torre); torre.add(K.malla(K.tornoRecto([[0, 0.05], [0.292, 0.05], [0.3, 0.043], [0.3, 0.007], [0.292, 0], [0, 0]], 140), por));
    const libros: { e: THREE.Group; a: number; i: number; y: number }[] = [];
    for (let p = 0; p < pisos; p++) {
      const y = 0.05 + p * (H + 0.018), n = 34; torre.add(K.malla(K.tornoRecto([[0, 0.018], [0.27, 0.018], [0.275, 0.014], [0.275, 0.004], [0.27, 0], [0, 0]], 140), por, [0, y + H, 0]), K.malla(new THREE.CylinderGeometry(0.13, 0.13, H, 48), bizcocho('#8497ad'), [0, y + H / 2, 0]));
      for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2 + p * 0.06, q = ruido(p * 50 + i), h = H * (0.74 + 0.2 * q), w = (2 * Math.PI * R / n) * 0.9, e = new THREE.Group(), l = K.malla(K.tomo(w, h, 0.1), tint[Math.floor(ruido(i * 3 + p * 17) * 8)]); e.add(l); e.userData.l = l; torre.add(e); libros.push({ e, a, i: i + p * 11, y }); }
    }
    const ultimo = libros.find((l) => l.y > 0.25 && l.y < 0.4 && Math.abs(((l.a + 0.35) % (Math.PI * 2)) - Math.PI / 2) < 0.12) ?? libros[40];
    const w = palabra3d(r, 'dm', 'Wikipedia', 0.158, 0.045, deLetra()); w.g.position.set(0, 0.95, 0.05); s.add(w.g); w.g.traverse((o) => { o.castShadow = false; });
    return { escena: s, luz: manana([-1.3, 1.25, 1.1]), cielo: cielo('#9dbbe0'), caja: 1.1, centro: [0, 0.45, 0],
      mover: (t) => {
        torre.rotation.y = -0.35 + 0.5 * llega(entre(t, -0.4, 2.0)) - 0.15;
        libros.forEach((l) => { const t0 = -0.35 + ruido(l.i * 7 + 2) * 0.55, u = l === ultimo ? suave(entre(t, g + 0.05, g + 0.6)) : llega(entre(t, t0, t0 + 0.5)), f = 1 - u, R0 = R + f * (l === ultimo ? 0.3 : 0.1 + 0.08 * ruido(l.i)); l.e.position.set(Math.sin(l.a) * R0, l.y, Math.cos(l.a) * R0); l.e.rotation.y = l.a; l.e.userData.l.rotation.x = f * (l === ultimo ? 0.16 : 0.22 * (ruido(l.i + 9) - 0.3)); });
        w.hijas.forEach((h, i) => { const p = llega(entre(t, g - 0.12 + i * 0.03, g + 0.5 + i * 0.03)); h.position.z = (1 - p) * -0.2; h.position.y = (1 - p) * -0.05; h.visible = p > 0.01; });
      },
      toma: (t) => { const k = deriva(t, d); return { pos: [0.25 - k * 0.2, 1.12 + sacude(t, [g + 0.6], 0.005), 4.75 - k * 0.3], mira: [0, 0.56, 0], fov: 19.5, foco: 4.5 - k * 0.3, lente: 0.016 }; } };
  },
  // 11 · cierre: un solo arco, y silencio
  cierre: (r, { d }) => {
    const s = new THREE.Scene(), por = porcelana(); s.add(K.malla(K.ciclorama(8, 1.3, 0.8, 5), bizcocho(TONO.azul)), ...[-1, 0, 1].map((i) => K.malla(K.tramoArco(0.135, 0.04, 0.17, 0.075, 0.03), por, [i * 0.175, 0, 0])), K.malla(K.losa(0.555, 0.018, 0.1, 0.003, 0.004, 3), por, [0, 0.178, 0]));
    return { escena: s, luz: manana([-1.4, 1.1, 0.9]), cielo: cielo('#9dbbe0'), caja: 1.0, centro: [0, 0.2, 0], toma: (t) => { const k = deriva(t, d); return { pos: [0.5 - k * 0.12, 0.72, 4.7], mira: [0, 0.2, 0], fov: 19.5, foco: 4.7, lente: 0.014 }; } };
  },
};
