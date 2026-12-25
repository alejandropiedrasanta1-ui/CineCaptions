// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/base.tsx — v6.14 «Motions del tema»: el taller con el que se dibujan todos los objetos (motions_tema.py los elige).
// Cada objeto se dibuja UNA vez con materiales («pared», «metal», «hoja»…) y el estilo de captions decide cómo se ven: tubos de neón (Estilo 1), volumen
// con luz (2, 4, 8, 9), recorte con contorno (3, 5, 7) o línea fina de revista (6). Todo en un cuadro de 400 × 400 con el centro en 0,0 y el suelo en y = 150.
import React, { createContext, useContext, useMemo, useState } from 'react';
import { createPortal } from 'react-dom';

export type Tono = { l: string; m: string; s: string; k: string };         // luz · medio · sombra · línea
export type Piel = {
  c1: string; c2: string; tinta: string; curva: 'rebote' | 'suave' | 'seca'; brillo: number; borde: number; letra?: string; letra2?: string; mayus?: boolean;
  acabado: 'neon' | 'volumen' | 'contorno' | 'linea'; gama: 'natural' | 'duo' | 'ambar' | 'porcelana' | 'tinta' | 'rojo'; grosor: number; recorte: string;
};

/* ---------------------------------------------------------------------------------------------------- tiempo */
export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const sale = (q: number) => 1 - Math.pow(1 - clamp(q), 3);
export const entra = (q: number) => Math.pow(clamp(q), 2.4);
export const io = (q: number) => { const x = clamp(q); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
export const mezcla = (a: number, b: number, q: number) => a + (b - a) * q;
/** 0 → 1 entre t0 y t0 + d. */
export const tr = (g: number, t0: number, d: number, f: (q: number) => number = io) => f((g - t0) / d);
/** 0 → 1 pasándose un poco (un muelle), desde g = 0. */
export const muelle = (g: number, f = 13, a = 7.5) => (g <= 0 ? 0 : 1 - Math.exp(-a * g) * Math.cos(f * g));
/** Lo que tiembla algo después de un golpe en g = 0: empieza y acaba en 0. */
export const tiembla = (g: number, f = 26, a = 7) => (g <= 0 ? 0 : Math.exp(-a * g) * Math.sin(f * g));
/** El destello de un golpe: 1 en g = 0 y se apaga. */
export const golpe = (g: number, a = 8) => (g < 0 ? 0 : Math.exp(-a * g));
/** Un número de 0 a 1 siempre igual para el mismo `n` (la misma semilla da el mismo dibujo). */
let SEMILLA = 0;
export const sembrar = (s: number) => { SEMILLA = s || 0; };
export const azar = (n: number) => { const x = Math.sin((n + 1) * 127.1 + SEMILLA * 311.7) * 43758.5453; return x - Math.floor(x); };
/** Caer desde `alto` y llegar justo en g = 0, con dos botes pequeños. */
export const caida = (g: number, alto: number, antes = 0.26, bote = 0.12) => {
  if (g <= -antes) return -alto;
  if (g < 0) { const q = 1 + g / antes; return -alto * (1 - q * q); }
  const d = 0.2; if (g < d) { const q = g / d; return -alto * bote * 4 * q * (1 - q); }
  if (g < d + 0.12) { const q = (g - d) / 0.12; return -alto * bote * 0.9 * q * (1 - q); }
  return 0;
};

/* ---------------------------------------------------------------------------------------------------- color */
const num = (h: string) => { const n = parseInt(String(h || '#fff').replace('#', '').slice(0, 6), 16) || 0; return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
const hex = (c: number[]) => '#' + c.map(v => Math.round(clamp(v, 0, 255)).toString(16).padStart(2, '0')).join('');
export const mez = (a: string, b: string, q: number) => { const x = num(a), y = num(b); return hex(x.map((v, k) => v + (y[k] - v) * q)); };
export const rgba = (h: string, a: number) => { const [r, g, b] = num(h); return `rgba(${r},${g},${b},${a})`; };
export const luma = (h: string) => { const [r, g, b] = num(h); return (0.3 * r + 0.59 * g + 0.11 * b) / 255; };
export const sobre = (h: string) => (luma(h) > 0.58 ? '#14151a' : '#ffffff');

// de qué está hecho cada trozo, en su color de verdad (los estilos lo traducen al suyo)
export const NATURAL: Record<string, string> = {
  pared: '#F4E8D6', piedra: '#CFC7BC', techo: '#C8553A', ladrillo: '#C4694B', madera: '#B97B48', roble: '#8A5632', hoja: '#58AE5E', pasto: '#7CC46B', tierra: '#7A5236',
  vidrio: '#9FD8F0', agua: '#4FB4E6', cielo: '#8FD0F2', metal: '#C3CBD6', acero: '#8D97A6', oro: '#F4B93A', bronce: '#C9803B', papel: '#FCF8F0', carton: '#D2A26C', tinta: '#262A35', noche: '#1D2233',
  gris: '#9AA3B0', claro: '#E9EDF2', blanco: '#FFFFFF', piel: '#EDB690', pelo: '#5A3A2A', carne: '#8B4A2E', pan: '#E3A050', queso: '#FFC83A', tomate: '#E2463A', crema: '#FFEFD6', cafe: '#5B3622', vino: '#8E1F3B',
  rojo: '#E5443B', azul: '#3B7DE2', verde: '#35B26A', rosa: '#F47FA9', morado: '#8B62E0', naranja: '#F5873C', amarillo: '#FFD04A', goma: '#2E323D', luz: '#FFE9A8', tela: '#5E79C9', labio: '#D42E55', sangre: '#E33B45', petalo: '#F6A6BE', cielo2: '#5BA9DC', billete: '#4CAF73',
};
const VIVOS = new Set(['verde', 'oro', 'luz']);                                                                  // lo que el Estilo 4 pinta de su lima
const ROJOS = new Set(['techo', 'rojo', 'rosa', 'ladrillo', 'tela', 'azul']);                                      // lo que el Estilo 7 pinta de su rojo
// lo que se reconoce POR su color (comida, piel, fuego, plantas, el corazón, el dinero): ningún estilo se lo quita, solo lo templa
const VIVO_SIEMPRE = new Set(['hoja', 'pasto', 'tierra', 'agua', 'piel', 'pelo', 'carne', 'pan', 'queso', 'tomate', 'crema', 'cafe', 'vino', 'naranja', 'amarillo', 'labio', 'sangre', 'petalo', 'billete', 'cielo2']);
const CALIDOS = new Set(['techo', 'tomate', 'rojo', 'rosa', 'ladrillo', 'labio', 'vino', 'naranja', 'carne', 'piel', 'pan', 'roble', 'madera', 'bronce', 'carton', 'sangre', 'petalo']);
const FRIOS = new Set(['vidrio', 'agua', 'cielo', 'cielo2', 'azul', 'morado', 'tela', 'noche', 'metal', 'acero', 'gris']);
const rampa = (paradas: [number, string][], v: number) => {
  for (let k = 1; k < paradas.length; k++) if (v <= paradas[k][0]) return mez(paradas[k - 1][1], paradas[k][1], (v - paradas[k - 1][0]) / (paradas[k][0] - paradas[k - 1][0]));
  return paradas[paradas.length - 1][1];
};
const R_DUO: [number, string][] = [[0, '#101114'], [0.3, '#2c2f36'], [0.62, '#8b919c'], [0.85, '#e4e7ec'], [1, '#ffffff']];
const R_AMBAR: [number, string][] = [[0, '#1f1409'], [0.3, '#5a3a17'], [0.6, '#c18a38'], [0.82, '#efcf8f'], [1, '#fff6e2']];
const R_PORCELANA: [number, string][] = [[0, '#4d5260'], [0.3, '#8d94a2'], [0.6, '#c3c8d2'], [0.85, '#eaecf1'], [1, '#ffffff']];
const R_TINTA: [number, string][] = [[0, '#0c0d10'], [0.32, '#33363d'], [0.6, '#9aa0aa'], [0.82, '#eceef1'], [1, '#ffffff']];
const RAMPAS: Record<string, [[number, string][], number]> = { duo: [R_DUO, 0.2], tinta: [R_TINTA, 0.16], rojo: [R_TINTA, 0.16], ambar: [R_AMBAR, 0.42], porcelana: [R_PORCELANA, 0.36] };

export const tonos = (P: Piel): Record<string, Tono> => {
  const out: Record<string, Tono> = {};
  const todos: Record<string, string> = { ...NATURAL, a: P.c1, b: P.c2, sobre: sobre(P.c1) };                      // (sobre = lo que se lee encima del acento)
  for (const [r, n] of Object.entries(todos)) {
    const acento = r === 'a' || r === 'b', v = luma(n), vivo = VIVO_SIEMPRE.has(r);
    if (P.acabado === 'neon') {
      const k = r === 'a' ? P.c1 : r === 'b' ? '#FF3FC0' : r === 'sobre' ? '#FFFFFF' : r === 'naranja' || r === 'amarillo' || r === 'queso' ? '#FFB02E' : CALIDOS.has(r) ? '#FF3FC0' : r === 'agua' || r === 'cielo2' ? '#38D6FF' : FRIOS.has(r) ? '#8F6BFF' : VIVOS.has(r) || r === 'hoja' || r === 'pasto' || r === 'billete' ? P.c1 : '#F6F2FF';
      const f = mez('#140B22', k, acento ? 0.5 : 0.13 + 0.17 * v);
      out[r] = { l: mez(f, k, 0.3), m: f, s: mez(f, '#08040F', 0.55), k };
      continue;
    }
    if (P.acabado === 'linea') {                                             // línea clara sobre oscuro, con su tono de color dentro (más, en lo que vive de él)
      const k = acento ? P.c1 : vivo ? mez('#FBF6EC', n, 0.3) : '#FBF6EC', f = acento ? mez('#171614', P.c1, 0.62) : r === 'sobre' ? '#FFFDF7' : mez(mez('#1b1a18', '#b9b2a4', 0.06 + 0.42 * v * v), n, vivo ? 0.62 : 0.24);
      out[r] = { l: mez(f, k, 0.26), m: f, s: mez(f, '#0c0b0a', 0.5), k };
      continue;
    }
    let m = n;
    if (!acento && r !== 'sobre' && P.gama !== 'natural') {
      const [R, templa] = RAMPAS[P.gama];
      if (vivo) m = mez(n, rampa(R, v), templa);
      else if (P.gama === 'duo') m = VIVOS.has(r) ? P.c1 : rampa(R, v);
      else if (P.gama === 'rojo') m = ROJOS.has(r) ? P.c1 : r === 'oro' ? mez(n, rampa(R, v), 0.2) : rampa(R, v);
      else m = mez(rampa(R, v), n, P.gama === 'ambar' ? 0.14 : r === 'oro' ? 0.6 : 0.08);
    }
    const plano = P.acabado === 'contorno', o = luma(m);
    out[r] = { l: mez(m, '#fff9ec', plano ? (o > 0.8 ? 0.8 : 0.24) : o > 0.8 ? 0.75 : 0.34), m, s: mez(m, P.gama === 'natural' ? '#2a1440' : P.gama === 'ambar' ? '#1c0f04' : '#15161c', plano ? 0.24 : 0.3 + 0.06 * o), k: P.gama === 'tinta' || P.gama === 'rojo' || P.gama === 'natural' ? '#101116' : m };
  }
  return out;
};

/* ---------------------------------------------------------------------------------------------------- el lienzo */
export type Ctx = { P: Piel; T: Record<string, Tono>; id: string; b: number; brinca: (q: number) => number; fx: SVGGElement | null; bajo: SVGGElement | null };
const Contexto = createContext<Ctx>(null as unknown as Ctx);
export const useC = () => useContext(Contexto);
const CLASES = ['v', 'h', 'c', 'r', 'd'] as const;
type Clase = (typeof CLASES)[number];

const Degradados = React.memo<{ T: Record<string, Tono>; id: string; plano: boolean }>(({ T, id, plano }) => (
  <defs>{Object.entries(T).map(([r, t]) => {
    const p = (o: number, c: string) => <stop key={o + c} offset={o} stopColor={c} />;
    if (plano) return <React.Fragment key={r}>
      <linearGradient id={`${id}v${r}`} x1="0" y1="0" x2="0" y2="1">{[p(0, t.l), p(0.16, t.l), p(0.161, t.m), p(0.74, t.m), p(0.741, t.s), p(1, t.s)]}</linearGradient>
      <linearGradient id={`${id}h${r}`} x1="0" y1="0" x2="1" y2="0">{[p(0, t.m), p(0.68, t.m), p(0.681, t.s), p(1, t.s)]}</linearGradient>
      <linearGradient id={`${id}c${r}`} x1="0" y1="0" x2="1" y2="0">{[p(0, t.m), p(0.14, t.m), p(0.141, t.l), p(0.3, t.l), p(0.301, t.m), p(0.72, t.m), p(0.721, t.s), p(1, t.s)]}</linearGradient>
      <radialGradient id={`${id}r${r}`} cx="0.38" cy="0.32" r="0.8">{[p(0, t.l), p(0.3, t.l), p(0.301, t.m), p(0.74, t.m), p(0.741, t.s), p(1, t.s)]}</radialGradient>
      <linearGradient id={`${id}d${r}`} x1="0" y1="0" x2="1" y2="1">{[p(0, t.l), p(0.3, t.l), p(0.301, t.m), p(0.7, t.m), p(0.701, t.s), p(1, t.s)]}</linearGradient>
    </React.Fragment>;
    const m2 = mez(t.m, t.s, 0.4);
    return <React.Fragment key={r}>
      <linearGradient id={`${id}v${r}`} x1="0" y1="0" x2="0" y2="1">{[p(0, t.l), p(0.42, t.m), p(1, m2)]}</linearGradient>
      <linearGradient id={`${id}h${r}`} x1="0" y1="0" x2="1" y2="0">{[p(0, t.l), p(0.5, t.m), p(1, t.s)]}</linearGradient>
      <linearGradient id={`${id}c${r}`} x1="0" y1="0" x2="1" y2="0">{[p(0, m2), p(0.24, t.l), p(0.55, t.m), p(0.9, t.s), p(1, m2)]}</linearGradient>
      <radialGradient id={`${id}r${r}`} cx="0.36" cy="0.3" r="0.82">{[p(0, t.l), p(0.45, t.m), p(1, t.s)]}</radialGradient>
      <linearGradient id={`${id}d${r}`} x1="0" y1="0" x2="1" y2="1">{[p(0, t.l), p(0.5, t.m), p(1, t.s)]}</linearGradient>
    </React.Fragment>;
  })}</defs>
));

/** Lo que separa al objeto del video: el halo del neón, el borde blanco de pegatina, el negro duro o una sombra suave. `u` = px por unidad. */
export const filtroDe = (P: Piel, u: number) => {
  const s = (x: number, y: number, r: number, c: string) => `drop-shadow(${(x * u).toFixed(2)}px ${(y * u).toFixed(2)}px ${(r * u).toFixed(2)}px ${c})`;
  // (de día, sobre un parque o una pared clara, el brillo se perdía: primero un contorno casi negro y luego el halo)
  if (P.acabado === 'neon') return `${s(2.5, 0, 0, '#0a0412')} ${s(-2.5, 0, 0, '#0a0412')} ${s(0, 2.5, 0, '#0a0412')} ${s(0, -2.5, 0, '#0a0412')} ${s(0, 0, 5, 'rgba(10,4,18,.8)')} ${s(0, 0, 12, rgba(P.c1, 0.55))}`;
  if (P.recorte === 'blanco') return `${s(5, 0, 0, '#fff')} ${s(-5, 0, 0, '#fff')} ${s(0, 5, 0, '#fff')} ${s(0, -5, 0, '#fff')} ${s(0, 10, 12, 'rgba(0,0,0,.42)')}`;
  if (P.recorte === 'negro') return `${s(3.5, 0, 0, '#0b0b0d')} ${s(-3.5, 0, 0, '#0b0b0d')} ${s(0, 3.5, 0, '#0b0b0d')} ${s(0, -3.5, 0, '#0b0b0d')} ${s(8, 9, 0, 'rgba(0,0,0,.8)')}`;
  if (P.acabado === 'linea') return `${s(0, 0, 3, 'rgba(0,0,0,.75)')} ${s(0, 8, 16, 'rgba(0,0,0,.5)')}`;
  if (P.gama === 'porcelana') return `${s(0, 0, 2.5, 'rgba(24,28,44,.6)')} ${s(0, 9, 15, 'rgba(10,12,24,.5)')}`;       // (blanco sobre una camisa blanca: un filo fino y sombra)
  return s(0, 9, 14, 'rgba(0,0,0,.4)');
};

/** El cuadro de un objeto (400 × 400, centro 0,0), con los materiales y el borde de su estilo. `lado` en px. Las chispas, el vapor y las ondas van en su
 *  propia capa cuando el estilo recorta con borde (si no, el borde los convertía en pegotes). */
export const Lienzo: React.FC<{ P: Piel; lado: number; uid: string; style?: React.CSSProperties; children: React.ReactNode }> = ({ P, lado, uid, style, children }) => {
  const [fx, ponerFx] = useState<SVGGElement | null>(null), [bajo, ponerBajo] = useState<SVGGElement | null>(null);
  const c = useMemo<Ctx>(() => ({
    // (a tamaño de plano entero, el trazo no crece igual que el dibujo: más fino, más detalle)
    P: lado > 430 ? { ...P, grosor: P.grosor * Math.pow(430 / lado, 0.45) } : P, T: tonos(P), id: 'tm' + uid, fx, bajo, b: P.curva === 'rebote' ? 1 : P.curva === 'seca' ? 0.6 : 0.4,
    brinca: P.curva === 'rebote' ? (q: number) => muelle(q * 0.42, 14, 8) : P.curva === 'seca' ? (q: number) => muelle(q * 0.36, 11, 12) : (q: number) => 1 - Math.pow(1 - clamp(q), 4),
  }), [P, uid, fx, bajo, lado]);
  const caja: React.CSSProperties = { position: 'absolute', left: 0, top: 0, overflow: 'visible', display: 'block' };
  return <Contexto.Provider value={c}><div style={{ position: 'relative', width: lado, height: lado, ...style }}>
    <svg width={lado} height={lado} viewBox="-200 -200 400 400" style={caja}><g ref={ponerBajo} /></svg>
    <svg width={lado} height={lado} viewBox="-200 -200 400 400" style={{ ...caja, filter: filtroDe(P, lado / 400) }}><Degradados T={c.T} id={c.id} plano={P.acabado === 'contorno'} />{children}</svg>
    {conCapa(P) && <svg width={lado} height={lado} viewBox="-200 -200 400 400" style={{ ...caja, filter: P.acabado === 'neon' ? `drop-shadow(0 0 ${lado / 60}px ${rgba(P.c1, 0.8)})` : `drop-shadow(0 ${lado / 200}px ${lado / 130}px rgba(0,0,0,.5))` }}><g ref={ponerFx} /></svg>}
  </div></Contexto.Provider>;
};
/** Lo que va por DEBAJO del objeto y sin su borde: halos, haces de luz, sombras del suelo. */
export const Bajo: React.FC<{ children: React.ReactNode }> = ({ children }) => { const { bajo } = useC(); return bajo ? createPortal(children, bajo) : null; };
const conCapa = (P: Piel) => P.acabado === 'contorno' || P.acabado === 'neon';
export const Fx: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { P, fx } = useC();
  return !conCapa(P) ? <>{children}</> : fx ? createPortal(children, fx) : null;
};

/* ---------------------------------------------------------------------------------------------------- las piezas de dibujo */
type G = { m?: string; b?: 'l' | 'm' | 's' | Clase; o?: number; t?: string; sin?: boolean; fino?: boolean; style?: React.CSSProperties; clip?: string; k?: string };
const n2 = (v: number) => Math.round(v * 100) / 100;
export const rr = (x: number, y: number, w: number, h: number, r: number | [number, number, number, number]) => {
  const [a, b, c, d] = (Array.isArray(r) ? r : [r, r, r, r]).map(v => Math.max(0, Math.min(v, w / 2, h / 2)));
  return `M${n2(x + a)} ${n2(y)}H${n2(x + w - b)}Q${n2(x + w)} ${n2(y)} ${n2(x + w)} ${n2(y + b)}V${n2(y + h - c)}Q${n2(x + w)} ${n2(y + h)} ${n2(x + w - c)} ${n2(y + h)}H${n2(x + d)}Q${n2(x)} ${n2(y + h)} ${n2(x)} ${n2(y + h - d)}V${n2(y + a)}Q${n2(x)} ${n2(y)} ${n2(x + a)} ${n2(y)}Z`;
};
export const pol = (p: [number, number][], cierra = true) => 'M' + p.map(a => `${n2(a[0])} ${n2(a[1])}`).join('L') + (cierra ? 'Z' : '');
export const elp = (cx: number, cy: number, rx: number, ry = rx) => `M${n2(cx - rx)} ${n2(cy)}A${n2(rx)} ${n2(ry)} 0 1 1 ${n2(cx + rx)} ${n2(cy)}A${n2(rx)} ${n2(ry)} 0 1 1 ${n2(cx - rx)} ${n2(cy)}Z`;
export const sector = (cx: number, cy: number, r: number, a0: number, a1: number) => {
  const p = (a: number) => [cx + r * Math.cos(((a - 90) * Math.PI) / 180), cy + r * Math.sin(((a - 90) * Math.PI) / 180)], [x0, y0] = p(a0), [x1, y1] = p(a1);
  return `M${n2(cx)} ${n2(cy)}L${n2(x0)} ${n2(y0)}A${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${n2(x1)} ${n2(y1)}Z`;
};
export const arco = (cx: number, cy: number, r: number, a0: number, a1: number) => {
  const p = (a: number) => [cx + r * Math.cos(((a - 90) * Math.PI) / 180), cy + r * Math.sin(((a - 90) * Math.PI) / 180)], [x0, y0] = p(a0), [x1, y1] = p(a1);
  return `M${n2(x0)} ${n2(y0)}A${r} ${r} 0 ${Math.abs(a1 - a0) > 180 ? 1 : 0} ${a1 > a0 ? 1 : 0} ${n2(x1)} ${n2(y1)}`;
};
export const estrella = (cx: number, cy: number, r: number, puntas = 5, dentro = 0.46, giro = 0) => pol(Array.from({ length: puntas * 2 }, (_, k) => {
  const a = ((k * 180) / puntas - 90 + giro) * (Math.PI / 180), q = k % 2 ? r * dentro : r; return [cx + q * Math.cos(a), cy + q * Math.sin(a)] as [number, number]; }));
export const CORAZON = 'M0 62C-74 14-92-20-78-48C-62-80-20-78 0-42C20-78 62-80 78-48C92-20 74 14 0 62Z';

/** Un trozo relleno de su material. `b`: cara (l luz, m medio, s sombra) o degradado (v vertical, h horizontal, c cilindro, r esfera, d diagonal). */
export const F: React.FC<G & { d: string }> = ({ d, m = 'pared', b = 'v', o = 1, t, sin, fino, style, clip, k }) => {
  const { P, T, id } = useC(), T0 = T[m] || T.pared;
  const relleno = b === 'l' || b === 'm' || b === 's' ? T0[b] : `url(#${id}${b}${T[m] ? m : 'pared'})`, linea = k ? (T[k] || T0).k : T0.k, w = P.grosor * (fino ? 0.55 : 1);
  if (P.acabado === 'neon') return <g opacity={o} transform={t} style={style} clipPath={clip}>
    <path d={d} fill={relleno} fillOpacity={0.94} />
    {!sin && <><path d={d} fill="none" stroke={linea} strokeWidth={w * 3.4} strokeOpacity={0.2} strokeLinejoin="round" /><path d={d} fill="none" stroke={linea} strokeWidth={w} strokeLinejoin="round" />
      <path d={d} fill="none" stroke="#ffffff" strokeOpacity={0.6} strokeWidth={w * 0.34} strokeLinejoin="round" /></>}</g>;
  if (P.acabado === 'linea') return <g opacity={o} transform={t} style={style} clipPath={clip}><path d={d} fill={relleno} fillOpacity={0.9} />{!sin && <path d={d} fill="none" stroke={linea} strokeWidth={w} strokeLinejoin="round" />}</g>;
  if (P.acabado === 'contorno') return <path d={d} fill={relleno} opacity={o} transform={t} style={style} clipPath={clip} stroke={sin ? 'none' : linea} strokeWidth={w} strokeLinejoin="round" />;
  return <path d={d} fill={relleno} opacity={o} transform={t} style={style} clipPath={clip} />;
};
/** Un trazo (cable, tallo, vapor, costura). */
export const L: React.FC<{ d: string; m?: string; w?: number; o?: number; t?: string; q?: number; b?: 'l' | 'm' | 's'; punta?: 'round' | 'butt'; trama?: string; style?: React.CSSProperties; clip?: string }> =
  ({ d, m = 'tinta', w = 6, o = 1, t, q, b = 'm', punta = 'round', trama, style, clip }) => {
    const { P, T } = useC(), T0 = T[m] || T.tinta, raya = q !== undefined ? { pathLength: 1, strokeDasharray: 1, strokeDashoffset: 1 - clamp(q) } : trama ? { strokeDasharray: trama } : {};
    if (q !== undefined && q <= 0.001) return null;
    const c = { fill: 'none', strokeLinecap: punta, strokeLinejoin: 'round' as const, ...raya };
    if (P.acabado === 'neon') return <g opacity={o} transform={t} style={style} clipPath={clip}><path d={d} {...c} stroke={T0.k} strokeOpacity={0.22} strokeWidth={Math.max(3, w * 0.8) * 2.6} />
      <path d={d} {...c} stroke={T0.k} strokeWidth={Math.max(3, w * 0.8)} /><path d={d} {...c} stroke="#fff" strokeOpacity={0.6} strokeWidth={Math.max(1.2, w * 0.28)} /></g>;
    if (P.acabado === 'linea') return <path d={d} {...c} stroke={T0.k} strokeWidth={Math.max(P.grosor, w * 0.42)} opacity={o} transform={t} style={style} clipPath={clip} />;
    const contorno = P.acabado === 'contorno' && w > 5 && q === undefined && !trama;
    return <g opacity={o} transform={t} style={style} clipPath={clip}>{contorno && <path d={d} {...c} stroke={T0.k} strokeWidth={w + P.grosor * 2} />}<path d={d} {...c} stroke={T0[b]} strokeWidth={w} /></g>;
  };
/** Reflejo (blanco) y sombra que cae de un trozo sobre otro: solo donde hay volumen. */
export const Luz: React.FC<{ d: string; o?: number; t?: string; clip?: string }> = ({ d, o = 0.4, t, clip }) => {
  const { P } = useC();
  return <path d={d} fill="#fff" opacity={P.acabado === 'volumen' ? o : P.acabado === 'contorno' ? o * 1.15 : o * 0.22} transform={t} clipPath={clip} />;
};
export const Sombra: React.FC<{ d: string; o?: number; t?: string; clip?: string; suelta?: boolean }> = ({ d, o = 0.2, t, clip, suelta }) => {
  const { P } = useC();                                                      // (suelta = fuera del objeto: el borde de pegatina la perfilaría)
  return P.acabado === 'neon' || (suelta && P.acabado === 'contorno') ? null : <path d={d} fill={P.gama === 'natural' ? '#1c0f2e' : '#000'} opacity={P.acabado === 'linea' ? o * 1.2 : o} transform={t} clipPath={clip} />;
};
/** Luz que cae de una lámpara o sale por una puerta. */
export const Haz: React.FC<{ d: string; o?: number }> = ({ d, o = 0.35 }) => {
  const { P, T } = useC();
  return P.acabado === 'contorno' ? null : <Bajo><path d={d} fill={P.acabado === 'neon' ? P.c1 : T.luz.l} opacity={o} /></Bajo>;
};
/** La sombra en el suelo: crece cuando algo cae cerca. */
export const Suelo: React.FC<{ rx?: number; y?: number; x?: number; q?: number }> = ({ rx = 120, y = 152, x = 0, q = 1 }) => {
  const { P, T } = useC(); if (P.acabado === 'contorno' || q <= 0) return null;
  if (P.acabado === 'neon') return <Bajo><ellipse cx={x} cy={y} rx={rx * q} ry={11 * q} fill="#08030f" opacity={0.5 * q} /><ellipse cx={x} cy={y} rx={rx * q * 0.8} ry={7 * q} fill={T.a.k} opacity={0.25 * q} /></Bajo>;
  return <g><ellipse cx={x} cy={y} rx={rx * q * 1.08} ry={13 * q} fill="#000" opacity={0.16 * q} /><ellipse cx={x} cy={y} rx={rx * q * 0.86} ry={8 * q} fill="#000" opacity={0.26 * q} /></g>;
};
export const Letrero: React.FC<{ x?: number; y?: number; px: number; max?: number; m?: string; b?: 'l' | 'm' | 's'; color?: string; ancla?: 'middle' | 'start' | 'end'; fina?: boolean; o?: number; t?: string; children: React.ReactNode }> =
  ({ x = 0, y = 0, px, max, m = 'tinta', b = 'm', color, ancla = 'middle', fina, o = 1, t, children }) => {
    const { P, T } = useC(), txt = P.mayus ? String(children ?? '').toUpperCase() : String(children ?? ''), an = P.mayus ? 0.66 : 0.58, tam = max ? Math.min(px, max / Math.max(1, txt.length * an)) : px;
    const tono = T[m] || T.tinta, c = color || (P.acabado === 'neon' ? '#ffffff' : P.acabado === 'linea' ? (m === 'a' || m === 'b' ? tono.k : '#FFFDF7') : tono[b]);
    return <text x={x} y={y} fontSize={tam} fontFamily={`${fina ? "'TemaB'" : "'TemaA'"}, 'CCInter', 'Segoe UI', sans-serif`} fontWeight={fina ? 600 : 800} textAnchor={ancla} dominantBaseline="central" fill={c} opacity={o} transform={t}>{txt}</text>;
  };

/* ---------------------------------------------------------------------------------------------------- cuerpos con volumen */
/** Una caja: cara de frente, costado y tapa. (x, y) = esquina de arriba a la izquierda del frente. */
export const Caja: React.FC<{ x: number; y: number; w: number; h: number; f?: number; m?: string; r?: number; children?: React.ReactNode }> = ({ x, y, w, h, f = 24, m = 'pared', children }) => (
  <g><F d={pol([[x, y], [x + f, y - f * 0.62], [x + w + f, y - f * 0.62], [x + w, y]])} m={m} b="l" />
    <F d={pol([[x + w, y], [x + w + f, y - f * 0.62], [x + w + f, y + h - f * 0.62], [x + w, y + h]])} m={m} b="s" /><F d={pol([[x, y], [x + w, y], [x + w, y + h], [x, y + h]])} m={m} b="v" />{children}</g>
);
/** Un cilindro de pie (moneda, frasco, pastel). (x, y) = centro de la tapa. */
export const Cilindro: React.FC<{ x: number; y: number; rx: number; h: number; ry?: number; m?: string; tapa?: string; o?: number }> = ({ x, y, rx, h, ry = rx * 0.28, m = 'oro', tapa, o = 1 }) => (
  <g opacity={o}><F d={`M${x - rx} ${y}V${y + h}A${rx} ${ry} 0 0 0 ${x + rx} ${y + h}V${y}Z`} m={m} b="c" /><F d={elp(x, y, rx, ry)} m={tapa || m} b="l" /></g>
);
export const Bola: React.FC<{ x: number; y: number; r: number; m?: string; o?: number; brillo?: boolean }> = ({ x, y, r, m = 'a', o = 1, brillo = true }) => (
  <g opacity={o}><F d={elp(x, y, r)} m={m} b="r" />{brillo && <Luz d={elp(x - r * 0.34, y - r * 0.4, r * 0.26, r * 0.17)} o={0.6} t={`rotate(-34 ${x - r * 0.34} ${y - r * 0.4})`} />}</g>
);

/* ---------------------------------------------------------------------------------------------------- lo que pasa después del golpe */
/** Aros de golpe en el suelo o alrededor. */
export const Onda: React.FC<{ x?: number; y?: number; r: number; g: number; m?: string; d?: number; plana?: boolean; w?: number }> = ({ x = 0, y = 0, r, g, m = 'a', d = 0.5, plana, w = 7 }) => {
  const { T, P } = useC(), q = clamp(g / d); if (g <= 0 || q >= 1) return null;
  return <Fx><ellipse cx={x} cy={y} rx={r * (0.25 + 0.85 * sale(q))} ry={r * (0.25 + 0.85 * sale(q)) * (plana ? 0.16 : 1)} fill="none" stroke={P.acabado === 'linea' || P.acabado === 'neon' ? T[m].k : T[m].m} strokeWidth={w * (1 - q)} opacity={1 - q * q} /></Fx>;
};
/** Rayitas que saltan alrededor de un punto. */
export const Chispas: React.FC<{ x?: number; y?: number; r: number; g: number; n?: number; m?: string; m2?: string; d?: number; w?: number; desde?: number; hasta?: number }> =
  ({ x = 0, y = 0, r, g, n = 10, m = 'a', m2 = 'blanco', d = 0.5, w = 7, desde = 0, hasta = 360 }) => {
    const { T, P } = useC(), q = clamp(g / d); if (g <= 0 || q >= 1) return null;
    return <Fx><g>{Array.from({ length: n }, (_, k) => {
      const a = ((desde + ((hasta - desde) * k) / (hasta - desde >= 360 ? n : n - 1) - 90) * Math.PI) / 180, lar = k % 2 ? 0.72 : 1, r0 = r * (0.55 + 0.5 * sale(q * 1.25)) * lar, r1 = r * (0.6 + 0.62 * sale(q)) * lar, c = T[k % 2 ? m2 : m];
      return <line key={k} x1={x + r0 * Math.cos(a)} y1={y + r0 * Math.sin(a)} x2={x + r1 * Math.cos(a)} y2={y + r1 * Math.sin(a)} stroke={P.acabado === 'linea' || P.acabado === 'neon' ? c.k : c.m} strokeWidth={w * (1 - q * 0.8)} strokeLinecap="round" opacity={1 - q * q * q} />; })}</g></Fx>;
  };
/** Papelitos (celebración): suben y caen girando. */
export const Papelitos: React.FC<{ x?: number; y?: number; g: number; n?: number; r?: number; ms?: string[]; d?: number }> = ({ x = 0, y = 0, g, n = 16, r = 190, ms = ['a', 'b', 'blanco', 'oro'], d = 1.5 }) => {
  const { T, P } = useC(); if (g <= 0 || g >= d) return null;
  return <Fx><g>{Array.from({ length: n }, (_, k) => {
    const a = (-160 + (140 * (k * 7 % n)) / (n - 1)) * (Math.PI / 180), v = r * (1.5 + 0.7 * ((k * 5) % 7) / 7), px = x + Math.cos(a) * v * sale(g / 0.9) * 0.8, py = y + Math.sin(a) * v * sale(g / 0.7) * 0.75 + 230 * g * g * 0.55, c = T[ms[k % ms.length]];
    return <rect key={k} x={-6} y={-3.5} width={k % 3 ? 13 : 8} height={k % 3 ? 7 : 8} rx={k % 3 ? 1.5 : 4} fill={P.acabado === 'linea' || P.acabado === 'neon' ? c.k : c.m} opacity={1 - clamp((g - d + 0.45) / 0.45)} transform={`translate(${n2(px)} ${n2(py)}) rotate(${k * 47 + g * 420 * (k % 2 ? 1 : -1)}) scale(1 ${n2(Math.cos(g * 9 + k))})`} />; })}</g></Fx>;
};
/** Vapor o humo que sube en hilos. */
export const Vapor: React.FC<{ x?: number; y: number; g: number; alto?: number; ancho?: number; n?: number; o?: number }> = ({ x = 0, y, g, alto = 90, ancho = 60, n = 3, o = 0.75 }) => {
  const { P } = useC(); if (g <= 0) return null;
  return <Fx><g fill="none" stroke={P.acabado === 'neon' ? P.c1 : '#fff'} strokeLinecap="round">{Array.from({ length: n }, (_, k) => {
    const q = (g * 0.55 + k / n) % 1, cx = x + (n > 1 ? (k / (n - 1) - 0.5) * ancho : 0), h = alto * (0.42 + 0.2 * (k % 2)), y0 = y - alto * 0.72 * q, s = Math.sin(g * 2.2 + k * 2) * 7;
    return <path key={k} d={`M${n2(cx)} ${n2(y0)}c${n2(-15 + s)} ${n2(-h * 0.33)} ${n2(17 + s)} ${n2(-h * 0.6)} ${n2(s)} ${n2(-h)}`} strokeWidth={10 * (1 - q * 0.55)} opacity={o * Math.sin(Math.PI * clamp(q)) * clamp(g * 4)} />; })}</g></Fx>;
};
/** Polvo que levanta algo pesado al caer. */
export const Polvo: React.FC<{ x?: number; y?: number; g: number; r?: number; m?: string }> = ({ x = 0, y = 148, g, r = 120, m = 'claro' }) => {
  const { T, P } = useC(), q = clamp(g / 0.55); if (g <= 0 || q >= 1) return null;
  if (P.acabado === 'neon' || P.acabado === 'linea') return <Onda x={x} y={y} r={r} g={g} plana m="a" />;
  return <Fx><g opacity={0.85 * (1 - q)}>{[-1, 1].map(l => [0, 1, 2].map(k => <circle key={`${l}${k}`} cx={x + l * (r * 0.5 + (r * 0.72 + 22 * k) * sale(q) - k * 20)} cy={y - 7 - k * 9 * sale(q)} r={(15 - 3 * k) * (0.5 + 0.8 * sale(q))} fill={T[m].m} />))}</g></Fx>;
};
/** Un brillo de cuatro puntas que aparece y se va. */
export const Destello: React.FC<{ x: number; y: number; r: number; g: number; m?: string; d?: number }> = ({ x, y, r, g, m = 'blanco', d = 0.55 }) => {
  const { T, P } = useC(), q = clamp(g / d); if (g <= 0 || q >= 1) return null;
  const s = r * Math.sin(Math.PI * Math.pow(q, 0.7));
  return <Fx><path d={`M0 ${-s}C${s * 0.1} ${-s * 0.16} ${s * 0.16} ${-s * 0.1} ${s} 0C${s * 0.16} ${s * 0.1} ${s * 0.1} ${s * 0.16} 0 ${s}C${-s * 0.1} ${s * 0.16} ${-s * 0.16} ${s * 0.1} ${-s} 0C${-s * 0.16} ${-s * 0.1} ${-s * 0.1} ${-s * 0.16} 0 ${-s}Z`} fill={P.acabado === 'neon' ? '#fff' : P.acabado === 'linea' ? T[m].k : T[m].l} transform={`translate(${x} ${y}) rotate(${q * 50})`} /></Fx>;
};
/** Palomita que se dibuja. */
export const Visto: React.FC<{ x?: number; y?: number; s: number; q: number; m?: string; w?: number }> = ({ x = 0, y = 0, s, q, m = 'blanco', w = 0.17 }) => (
  <L d={`M${x - s * 0.34} ${y + s * 0.02}L${x - s * 0.08} ${y + s * 0.28}L${x + s * 0.38} ${y - s * 0.26}`} m={m} w={s * w} q={q} />
);
/** Un sello redondo con palomita que cae de golpe. */
export const Sello: React.FC<{ x: number; y: number; r: number; g: number; m?: string; equis?: boolean }> = ({ x, y, r, g, m = 'a', equis }) => {
  const { P, T } = useC(); if (g < -0.1) return null;
  const s = g < 0 ? 2 + 10 * -g : 1 + 0.16 * golpe(g, 12) + 0.05 * tiembla(g, 30, 8), marca = P.acabado === 'neon' || P.acabado === 'linea' ? 'blanco' : luma(T[m].m) > 0.58 ? 'tinta' : 'blanco';
  return <g transform={`translate(${x} ${y}) scale(${s})`} opacity={clamp((g + 0.1) / 0.08)}><F d={estrella(0, 0, r, 14, 0.88)} m={m} b="d" />
    {equis ? <L d={`M${-r * 0.3} ${-r * 0.3}L${r * 0.3} ${r * 0.3}M${r * 0.3} ${-r * 0.3}L${-r * 0.3} ${r * 0.3}`} m={marca} w={r * 0.18} /> : <Visto s={r * 0.95} q={tr(g, 0.04, 0.2)} m={marca} />}</g>;
};
/** Una persona sencilla (cabeza y hombros), con sombreado. */
export const Persona: React.FC<{ x: number; y: number; s?: number; ropa?: string; pelo?: string; tez?: string; largo?: boolean; o?: number }> = ({ x, y, s = 1, ropa = 'tela', pelo = 'pelo', tez = 'piel', largo, o = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} opacity={o}>{largo && <F d="M-30-62C-34-98 34-98 30-62C34-36 36-18 28-10H-28C-36-18-34-36-30-62Z" m={pelo} b="v" />}
    <F d="M-46 50C-46 10-26-2 0-2C26-2 46 10 46 50Z" m={ropa} b="v" /><F d="M-11-20H11V2C11 10-11 10-11 2Z" m={tez} b="s" sin /><F d={elp(0, -44, 25, 28)} m={tez} b="r" />
    <F d={largo ? 'M-26-44C-28-80 28-80 26-44C18-60 6-64-4-64C-12-62-20-56-26-44Z' : 'M-26-46C-30-82 30-82 26-46C22-58 12-62 0-62C-12-62-22-58-26-46Z'} m={pelo} b="v" /></g>
);

/* ---------------------------------------------------------------------------------------------------- isométrico (planos, mapas, maquetas) */
/** (x, y) en el suelo, z hacia arriba → el cuadro. x va a la derecha-abajo; y, a la izquierda-abajo. */
export const iso = (x: number, y: number, z = 0): [number, number] => [(x - y) * 0.866, (x + y) * 0.5 - z];
export const IsoCaja: React.FC<{ x: number; y: number; z?: number; w: number; d: number; h: number; m?: string; tapa?: string; o?: number; t?: string }> = ({ x, y, z = 0, w, d, h, m = 'pared', tapa, o = 1, t }) => (
  <g opacity={o} transform={t}>{h > 0.5 && <><F d={pol([iso(x, y + d, z + h), iso(x + w, y + d, z + h), iso(x + w, y + d, z), iso(x, y + d, z)])} m={m} b="m" fino />
    <F d={pol([iso(x + w, y, z + h), iso(x + w, y + d, z + h), iso(x + w, y + d, z), iso(x + w, y, z)])} m={m} b="s" fino /></>}
    <F d={pol([iso(x, y, z + h), iso(x + w, y, z + h), iso(x + w, y + d, z + h), iso(x, y + d, z + h)])} m={tapa || m} b="l" fino /></g>
);

/* ---------------------------------------------------------------------------------------------------- un objeto de la biblioteca */
/** Lo que se le cuenta a un objeto: textos cortos, la cifra (ya con su cuenta), los sitios y las cosas de una lista. */
export type Datos = { texto?: string; texto2?: string; num?: string; valor?: number; lugares?: string[]; moneda?: string; items?: string[]; paises?: string[] };
/** g = segundos desde el golpe (negativo: entrando) · k = cuánto hace lo suyo (0 = nada, 1 = del todo; lo usan antes → después y la comparación). */
export type Obj = React.FC<{ g: number; k: number; v: Datos }>;
