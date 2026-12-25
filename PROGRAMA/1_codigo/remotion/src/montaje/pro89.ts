// CineCaptions · By Cinema Productions
// montaje/pro89.ts — lo que comparten los planos propios de los Estilos 8 y 9 en el montaje automático: la «sala» (un decorado 3D medido en metros que se
// ajusta solo a la cabeza de ESTE vídeo), sus luces (sol + cielo, como en los pilotos), la letra maciza de cualquier texto y los rótulos pegados a la cámara.
import * as THREE from 'three';
import { staticFile } from 'remotion';
import { cargarFuentes, Contexto, Trozo } from './Montaje';
import { Cam, Estudio, Plano, Post, U, VH, VW } from './motor';
import { Persona } from './persona';
import { Estilo, letra, REAL, TALLA, VISTA } from './planos/comunes';
import { cifra, estampa, limpio, objeto } from './planos/genericos';
import { TIPOS } from './planos/piloto1';
import { aparece, OpLetra, Palabra } from './letras';
import { ruido } from './curvas';
import { leerTtf, Ttf } from './fuente67';
import { sinElla } from './pro23';
import { extruye, malla } from './piezas89';
import type { Escena, Toma } from './estudio89';

/* eslint-disable @typescript-eslint/no-explicit-any */
export type D = any;
export type Hacer = (c: Contexto, e: Estilo, d: D) => Trozo | Promise<Trozo>;
export type V3 = [number, number, number];
export type Necesita = { persona?: boolean; objeto?: boolean; sin: string };                     // `sin` = qué hace cuando falta
const GENERICOS: Record<string, Hacer> = { ...(TIPOS as Record<string, Hacer>), limpio, objeto, cifra, estampa };
const E_ = 'fuentes/estilos/', RESERVA = ",'Segoe UI','Yu Gothic UI','Malgun Gothic','Microsoft YaHei UI',sans-serif", RESERVA_I = ",Georgia,'Yu Mincho',serif";
const FUENTES: Record<8 | 9, [string, string, FontFaceDescriptors?][]> = { 8: [['Mont8', E_ + 'Montserrat-ExtraBold.ttf'], ['Mont5', E_ + 'Montserrat-Medium.ttf']], 9: [['DMSerifI', 'fuentes/dmserif-i.ttf'], ['Int5', 'fuentes/inter-500.ttf']] };
const TTF: Record<8 | 9, [string, string]> = { 8: [E_ + 'Montserrat-ExtraBold.ttf', E_ + 'Montserrat-Medium.ttf'], 9: ['fuentes/dmserif-i.ttf', 'fuentes/inter-500.ttf'] };
/** Declara qué necesita un plano y qué hace si no lo hay. En cuadrado y horizontal se queda el genérico del mismo tipo (estos están medidos en vertical). */
export const con89 = (n: 8 | 9, necesita: Necesita, hacer: Hacer, otro?: Hacer) => Object.assign(async (c: Contexto, e: Estilo, d: D) => {
  if (VH <= VW * 1.3 && GENERICOS[d.tipo]) return GENERICOS[d.tipo](c, e, d); if (typeof FontFace !== 'undefined') await cargarFuentes(FUENTES[n]);
  const falta = (necesita.persona && sinElla(c, d)) || (necesita.objeto && !d.objeto?.carpeta); return (falta && otro ? otro : hacer)(c, e, d); }, { necesita });
export { sinElla };
export const hay = (x: any): x is { texto: string; t: number } => !!(x && typeof x.texto === 'string' && x.texto.trim());
export const uno = (x: any): { texto: string; t: number; tipo?: string }[] => (Array.isArray(x) ? x : [x]).filter(hay);
export const junta = (v: { texto: string }[]) => v.map(x => x.texto.trim()).join(' ');
/** El número del plano dentro del plan: para que dos seguidos nunca salgan en el mismo decorado. */
export const turno = (c: Contexto, d: D) => { const i = ((c.plan.planos as unknown[]) || []).indexOf(d); return i < 0 ? Number(d.semilla) || 0 : i; };
/** El mismo decorado que el plano anterior del mismo tipo de sala, no: cuenta cuántos de esos tipos lleva el plan. */
export const vuelta = (c: Contexto, d: D, tipos: string[]) => ((c.plan.planos as D[]) || []).slice(0, Math.max(0, turno(c, d))).filter(p => tipos.includes(p.tipo)).length;

// ——— letra maciza de cualquier texto ———
const VACIO = { mapa: new Map(), letra: () => ({ formas: [], avance: 0.5 }) } as unknown as Ttf;
export type Letras3 = { fuerte: Ttf; fina: Ttf };
export const letras3 = async (n: 8 | 9): Promise<Letras3> => { if (typeof FontFace === 'undefined') return { fuerte: VACIO, fina: VACIO }; const [a, b] = await Promise.all(TTF[n].map(u => leerTtf(staticFile(u)).catch(() => VACIO))); return { fuerte: a, fina: b }; };
export type Maciza = { g: THREE.Group; hijas: THREE.Group[]; ancho: number; em: number; plana?: boolean };      // plana: con la letra de reserva
/** La palabra en volumen, a lo ancho de `cabe` (m) y sin pasar de `max` de cuerpo. Si a la letra le falta un signo, entra la de reserva, plana. */
export const maciza = (e: Estilo, f: Ttf, texto: string, cabe: number, max: number, mat: THREE.Material | ((i: number) => THREE.Material[]), o: { fondo?: number; bisel?: number; aire?: number; fuente?: string; color?: string } = {}): Maciza => {
  const chs = [...texto.trim()], g = new THREE.Group(), sirve = f !== VACIO && chs.every(x => x === ' ' || f.mapa.has(x.codePointAt(0)!)), aire = o.aire ?? 0; g.userData.capa = 'detras';
  if (!sirve) { const p = new Palabra(texto, { fuente: (o.fuente || 'DMSerifI') + RESERVA_I, tam: 300, relleno: o.color || '#ffffff', orden: 3, gana: 1.05, sombra: 0.4 }), k = Math.min(cabe / (p.ancho / U), max / 0.3); p.grupo.scale.setScalar(k); p.set({ opac: 1 }); const h = new THREE.Group(); h.userData.x0 = 0; h.add(p.grupo); g.add(h); return { g, hijas: [h], ancho: (p.ancho / U) * k, em: 0.3 * k, plana: true }; }
  const av = chs.map(x => f.letra(x, 1).avance + aire), total = av.reduce((a, b) => a + b, 0) - aire, em = Math.min(max, cabe / Math.max(0.2, total)), hijas: THREE.Group[] = []; let x = -(total * em) / 2, i = 0;
  chs.forEach((ch, k) => { const w = av[k] * em; if (ch !== ' ') { const h = new THREE.Group(), gm = extruye(f.letra(ch, em).formas, em * (o.fondo ?? 0.24), em * (o.bisel ?? 0.016), 4, 12, 0.5), m = malla(gm, (typeof mat === 'function' ? mat(i) : mat) as THREE.Material); m.position.x = -w / 2; h.add(m); h.position.x = x + w / 2; h.userData.x0 = h.position.x; g.add(h); hijas.push(h); i++; } x += w; });
  return { g, hijas, ancho: total * em, em };
};
/** Un rótulo en arco (letras sueltas alrededor de un radio). */
export const arco = (f: Ttf, texto: string, em0: number, radio: number, mat: THREE.Material, vuelta_ = 2.0) => { const chs = [...texto.trim()], sirve = chs.every(x => x === ' ' || f.mapa.has(x.codePointAt(0)!)), g = new THREE.Group(), hijas: THREE.Group[] = []; if (!sirve) return { g, hijas };
  const av = chs.map(x => f.letra(x, 1).avance + 0.03), total = av.reduce((a, b) => a + b, 0), em = Math.min(em0, (radio * vuelta_) / Math.max(1, total)); let x = -(total * em) / 2;
  chs.forEach((ch, k) => { const w = av[k] * em; if (ch !== ' ') { const h = new THREE.Group(), a = (x + w / 2) / radio, m = malla(extruye(f.letra(ch, em).formas, 0.012, 0.0014, 3, 10, 0.5), mat); m.position.x = -w / 2; h.add(m); h.position.set(Math.sin(a) * radio, Math.cos(a) * radio, 0); h.rotation.z = -a; g.add(h); hijas.push(h); } x += w; }); return { g, hijas }; };

// ——— las luces de los pilotos (estudio89.tsx) dentro del motor común: cada toma, un punto del sol y una dirección del cielo ———
const R2 = (i: number, s: number): [number, number] => [(0.5 + s + i * 0.7548776662466927) % 1, (0.5 + s * 1.7 + i * 0.5698402909980532) % 1];
class Luces89 { grupo = new THREE.Group(); sol = new THREE.DirectionalLight('#fff', 1); dom = new THREE.DirectionalLight('#fff', 1); t = 0; a: THREE.Color; l: THREE.Color; dl: THREE.Vector3; cen: THREE.Vector3; caja: number; mapa: number;
  constructor(public E: Escena, esc: number, off: THREE.Vector3) { this.a = new THREE.Color(E.cielo.arriba); this.l = new THREE.Color(E.cielo.lado ?? E.cielo.arriba); this.dl = new THREE.Vector3(...(E.cielo.dirLado ?? [-1, 0.3, 0.6])).normalize(); this.cen = new THREE.Vector3(...(E.centro ?? [0, 1, 0])).multiplyScalar(esc).add(off); this.caja = (E.caja ?? 3) * esc; this.mapa = 2048;
    for (const x of [this.sol, this.dom]) { const c = x.shadow.camera, z = this.caja; x.castShadow = true; x.shadow.mapSize.set(this.mapa, this.mapa); c.left = -z; c.right = z; c.top = z; c.bottom = -z; c.near = 0.1; c.far = 26; x.shadow.bias = -0.0005; this.grupo.add(x, x.target); }
    this.grupo.add(new THREE.HemisphereLight('#000', E.cielo.rebote, E.cielo.fuerzaRebote)); }
  toma(kl: number, kc: number, n: number) { const E = this.E, L = typeof E.luz === 'function' ? E.luz(this.t) : E.luz, v = new THREE.Vector3(...L.dir).normalize(), u = new THREE.Vector3(0, 1, 0).cross(v).normalize(), w = v.clone().cross(u), [p, q0] = R2(kl, 0.71), r = Math.sqrt(p), an = q0 * Math.PI * 2;
    this.sol.position.copy(this.cen).addScaledVector(v.addScaledVector(u, r * Math.cos(an) * L.tam).addScaledVector(w, r * Math.sin(an) * L.tam).normalize(), 12); this.sol.target.position.copy(this.cen); this.sol.color.set(L.color); this.sol.intensity = L.fuerza;
    const [a, b] = R2(kc, 0.29), y = 0.06 + 0.94 * a, rr = Math.sqrt(Math.max(0, 1 - y * y)), q = new THREE.Vector3(rr * Math.cos(b * 6.2832), y, rr * Math.sin(b * 6.2832)); if (q.z < -0.25 && !E.cielo.atras) q.z *= -1;
    this.dom.position.copy(this.cen).addScaledVector(q, 12); this.dom.target.position.copy(this.cen); this.dom.color.copy(this.a).lerp(this.l, Math.max(0, q.dot(this.dl)) ** 1.5); this.dom.intensity = E.cielo.fuerza;
    const texel = (2 * this.caja) / this.mapa, ab = Math.max(1, Math.sqrt(24 / n)) * 0.8, k = this.caja, nt = kl + n * (Math.round(this.t * 30 + 300) % 5), rs = 0.004 + 0.0016 * ab * k, rd = 0.008 + 0.0065 * ab * k;
    this.sol.shadow.radius = Math.min(60, rs / texel) + 100 * nt; this.dom.shadow.radius = Math.min(60, rd / texel) + 100 * nt; this.sol.shadow.normalBias = texel * 1.2; this.dom.shadow.normalBias = texel * 1.6; this.sol.target.updateMatrixWorld(); this.dom.target.updateMatrixWorld(); } }

// ——— la sala: metros → el espacio del motor, con la coronilla de ella siempre en (0, 1,482, 0) y su cabeza de 22 cm ———
export const CORONILLA = 1.482, CABEZA = 0.222;
export type Medida = { esc: number; off: THREE.Vector3; cab: { x: number; y: number }; sin: boolean; barba?: number };   // barba: de la coronilla a la barbilla, en metros de la sala
/** `cabezas`: cuántas cabezas tienen que verse por debajo de la coronilla; si el vídeo da menos (un primer plano), el decorado se encoge y ella llena más. */
export const medir = (c: Contexto, d: D, cabezas = 3.85): Medida => { const sin = sinElla(c, d), cab = sin ? { x: VW / 2, y: VH * 0.26 } : c.cabeza((d.ini + d.fin) / 2, 1.2), H = Math.max(0.03, TALLA.cab) * (VH / U), hx = (cab.x - VW / 2) / U, hy = (VH / 2 - cab.y) / U, hayMas = (hy + VH / U / 2) / H;
  const q = sin ? 1 : Math.min(1, (hayMas * 0.96) / cabezas) / (VISTA.zoom > 1 ? 1.15 : 1), esc = sin ? 0.955 : (q * H) / CABEZA; return { esc, off: new THREE.Vector3(hx, hy - CORONILLA * esc, 0), cab, sin, barba: sin ? undefined : CABEZA / q }; };
const G2 = 180 / Math.PI;
/** Una toma en metros → la cámara del motor. */
export const camara = (m: Medida, T: Toma): Cam => { const p = new THREE.Vector3(...T.pos).multiplyScalar(m.esc).add(m.off), o = new THREE.Vector3(...T.mira).multiplyScalar(m.esc).add(m.off), v = p.sub(o), d = v.length(); v.divideScalar(d); return { cx: o.x * U + VW / 2, cy: VH / 2 - o.y * U, z: o.z, s: VH / U / 2 / (d * Math.tan((T.fov * Math.PI) / 360)), fov: T.fov, yaw: Math.atan2(v.x, v.z) * G2, pitch: Math.asin(Math.max(-1, Math.min(1, v.y))) * G2, giro: (T.giro ?? 0) * G2 }; };
/** El visor: un grupo pegado a la cámara, a la distancia que está a foco, donde (x, y) son px de la pantalla. Ahí van los textos de delante. */
export class Visor { g = new THREE.Group(); cam = new THREE.PerspectiveCamera(); minimo = 0;      // minimo: la altura (px) por encima de la cual un texto taparía su cara
  constructor() { this.g.userData.capa = 'textos'; }
  sigue(c: Cam, foco = 0) { const tan = Math.tan(((c.fov || 28) * Math.PI) / 360), d = VH / U / 2 / c.s / tan, o = new THREE.Vector3((c.cx - VW / 2) / U, (VH / 2 - c.cy) / U, c.z || 0), dir = new THREE.Vector3(0, 0, 1).applyEuler(new THREE.Euler(-(c.pitch || 0) / G2, (c.yaw || 0) / G2, 0, 'YXZ')), f = Math.max(0.1, d - foco + (c.z || 0)), q = this.cam;
    q.position.copy(o).addScaledVector(dir, d); q.up.set(0, 1, 0); q.lookAt(o); q.rotateZ((c.giro || 0) / G2); this.g.quaternion.copy(q.quaternion); this.g.position.copy(q.position).addScaledVector(dir, -f); this.g.scale.setScalar((2 * f * tan * U) / VH); }
  /** La altura de un texto: donde se pide, pero nunca sobre su cara ni fuera de la zona segura. */
  y(y: number) { return Math.min(VH * 0.845, Math.max(y, this.minimo)); }
  pon(o: THREE.Object3D, sx: number, sy: number, k = 1) { o.position.set((sx - VW / 2) / U, (VH / 2 - sy) / U, 0); o.scale.setScalar(k); this.g.add(o); return o; } }
export type Sala = { trozo: Trozo; mundo: THREE.Group; persona: Persona | null; visor: Visor; m: Medida };
/** Un visor que ya sabe dónde acaba su cara (con la cámara a mitad del plano). */
export const visorDe = (m: Medida, toma: (t: number) => Toma, t: number) => { const v = new Visor(); if (m.sin || !m.barba) return v; const q = toma(t), alto = 2 * Math.hypot(q.pos[0] - q.mira[0], q.pos[1] - q.mira[1], q.pos[2] - q.mira[2]) * Math.tan((q.fov * Math.PI) / 360); v.minimo = VH / 2 - ((CORONILLA - m.barba - q.mira[1]) / alto) * VH + VH * 0.05; return v; };
/** Monta una escena de metros como plano del motor. `E.mover` y `E.toma` reciben segundos dentro del plano; `textos(t)`, segundos del montaje. */
export const enSala = (c: Contexto, d: D, E: Escena, o: { m?: Medida; persona?: ConstructorParameters<typeof Persona>[1] | false; visor?: Visor; textos?: (t: number) => void; act?: (t: number, p: Persona | null) => void; post: (t: number) => Partial<Post>; entero?: boolean; previo?: (t: number) => Promise<void>; quieta?: number }): Sala => {
  const m = o.m || medir(c, d), escena = E.escena, mundo = new THREE.Group(), visor = o.visor || new Visor(); mundo.add(...escena.children.slice()); mundo.scale.setScalar(m.esc); mundo.position.copy(m.off); mundo.userData.capa = 'motions'; escena.add(mundo, visor.g);
  escena.background ??= new THREE.Color('#0b0705'); escena.userData.entero = o.entero !== false;
  const persona = o.persona === false || m.sin ? null : new Persona(c.tex.persona, { orden: 5, ...o.persona }); if (persona) escena.add(persona.malla);
  const luces = new Luces89(E, m.esc, m.off); escena.add(luces.grupo); const focoDe = (t: number) => { const T = E.toma(t - d.ini), D0 = Math.hypot(T.pos[0] - T.mira[0], T.pos[1] - T.mira[1], T.pos[2] - T.mira[2]); return (D0 - (T.foco ?? D0)) * m.esc + T.mira[2] * m.esc + m.off.z; }, cam = (t: number) => camara(m, E.toma(t - d.ini));
  const act = (t: number) => { luces.t = t - d.ini; E.mover?.(t - d.ini); if (persona) { const h = c.cabeza(t, 1.0), k = o.quieta ?? 0.85; persona.malla.position.set(((m.cab.x - h.x) / U) * k, ((h.y - m.cab.y) / U) * k, 0); } visor.sigue(cam(t), focoDe(t)); o.act?.(t, persona); o.textos?.(t); };
  const plano: Plano = { escena, cam, act, luces: luces as unknown as Estudio, foco: focoDe, apertura: t => (E.toma(t - d.ini).lente ?? 0) * m.esc, obturador: 0.55, post: o.post, previo: o.previo };
  return { trozo: { ini: d.ini, fin: d.fin, plano }, mundo, persona, visor, m };
};

// ——— rótulos de delante ———
export const MARGEN = 0.86;
const op = (o: Partial<OpLetra>): Partial<OpLetra> => ({ sombra: 0.8, orden: 160, gana: 1.04, profundo: false, ...o });
export const sans9 = (e: Estilo, t: string, tam = 70, o: Partial<OpLetra> = {}) => letra(e, t, 'sans', tam, op({ relleno: '#ffffff', aprieta: -tam * 0.018, ...o, fuente: 'Int5' + RESERVA, peso: '500' }));
export const cursiva9 = (e: Estilo, t: string, tam = 172, o: Partial<OpLetra> = {}) => letra(e, t, 'fina', tam, op({ relleno: '#ffffff', aprieta: -tam * 0.012, ...o, fuente: 'DMSerifI' + RESERVA_I, peso: '400' }));
export const media8 = (e: Estilo, t: string, tam = 75, o: Partial<OpLetra> = {}) => letra(e, t, 'sans', tam, op({ relleno: '#ffdfa8', aprieta: -tam * 0.012, ...o, fuente: 'Mont5' + RESERVA, peso: '500' }));
export const gorda8 = (e: Estilo, t: string, tam = 75, o: Partial<OpLetra> = {}) => letra(e, t, 'sans', tam, op({ relleno: '#f6b856', aprieta: -tam * 0.012, gana: 1.12, ...o, fuente: 'Mont8' + RESERVA, peso: '800' }));
export type Fila = { texto: string; t: number; tipo?: string };
/** La pila del Estilo 9: la línea fina y, montada debajo, la clave grande en cursiva. `y` = línea base de la grande (px). */
export const pila9 = (e: Estilo, v: Visor, filas: Fila[], fin: number, y0 = VH * 0.78) => { const y = v.y(y0), fs = uno(filas) as Fila[]; if (!fs.length) return () => {}; const g = fs.length > 1 ? fs[fs.length - 1] : fs[0].tipo && fs[0].tipo !== 'sans' ? fs[0] : null, a = g ? fs.slice(0, -1) : fs;
  const G = g && cursiva9(e, g.texto), kg = G ? Math.min(1, (VW * MARGEN) / G.ancho) : 1, A = a.length ? sans9(e, junta(a), 70, { orden: 162 }) : null, ka = A ? Math.min(1, (VW * MARGEN) / A.ancho) : 1; if (G) v.pon(G.grupo, VW / 2, y, kg); if (A) v.pon(A.grupo, VW / 2, G ? y - 172 * kg * 0.80 : y, ka);
  return (t: number) => { if (A) aparece(A, t, a[0].t - 0.06, fin, { ent: 0.24, sal: 0.18, blur: 12 }); if (G) aparece(G, t, g!.t - 0.06, fin, { ent: 0.28, sal: 0.18, blur: 22 }); }; };
/** La línea del Estilo 8: todo en UNA línea (dos si no cabe a buen tamaño); lo último, en negrita y ámbar. */
export const linea8 = (e: Estilo, v: Visor, filas: Fila[], fin: number, y0 = VH * 0.705) => { const y = v.y(y0), fs = uno(filas) as Fila[]; if (!fs.length) return () => {}; const n = fs.length, clave = n > 1 || (fs[0].tipo && fs[0].tipo !== 'sans'), P = fs.map((f, i) => (clave && i === n - 1 ? gorda8 : media8)(e, f.texto.trim(), 75, { orden: 160 + i })), hueco = 20, max = VW * MARGEN, an = P.reduce((a, p) => a + p.ancho, 0) + hueco * (n - 1);
  if (an * 0.74 <= max || n < 2) { const k = Math.min(1, max / an); let x = VW / 2 - (an * k) / 2; P.forEach(p => { v.pon(p.grupo, x + (p.ancho * k) / 2, y, k); x += (p.ancho + hueco) * k; }); }
  else { const an1 = P.slice(0, -1).reduce((a, p) => a + p.ancho + hueco, -hueco), k1 = Math.min(1, max / an1), k2 = Math.min(1.12, max / P[n - 1].ancho); let x = VW / 2 - (an1 * k1) / 2; P.slice(0, -1).forEach(p => { v.pon(p.grupo, x + (p.ancho * k1) / 2, y - 44, k1); x += (p.ancho + hueco) * k1; }); v.pon(P[n - 1].grupo, VW / 2, y + 48, k2); }
  return (t: number) => P.forEach((p, i) => aparece(p, t, (i === 1 && fs[1].t - fs[0].t < 0.6 ? fs[0].t : fs[i].t) - 0.06, fin, { ent: 0.24, sal: 0.14, blur: 12 })); };
/** Todos los captions de un plano. */
export const captions = (hace: (e: Estilo, v: Visor, f: Fila[], fin: number, y?: number) => (t: number) => void, e: Estilo, v: Visor, bs: { filas: Fila[]; fin: number }[] | undefined, y?: number) => { const A = (bs || []).map(b => hace(e, v, b.filas, b.fin, y)); return (t: number) => A.forEach(f => f(t)); };
export const vivo = (t: number, s = 1) => [ruido(t * 0.55, s) * 0.9, ruido(t * 0.5, s + 7) * 0.9] as const;
export { REAL, VISTA };
