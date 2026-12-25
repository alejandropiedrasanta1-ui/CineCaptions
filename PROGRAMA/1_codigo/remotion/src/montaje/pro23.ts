// CineCaptions · By Cinema Productions
// montaje/pro23.ts — lo que comparten los planos propios de los Estilos 2 y 3 en el montaje automático: su letra, las palabras con su segundo de verdad, el texto que
// siempre cabe (de «AÑO» a «CONOCIMIENTOS») y lo que cada plano NECESITA (persona, manos, un dibujo) con lo que hace si no lo hay.
import * as THREE from 'three';
import { cargarFuentes, Contexto, Trozo } from './Montaje';
import { VH, VW } from './motor';
import { Palabra, OpLetra } from './letras';
import { Estilo, TALLA, VISTA } from './planos/comunes';
import { cifra, estampa, limpio, objeto } from './planos/genericos';
import { TIPOS } from './planos/piloto1';

/* eslint-disable @typescript-eslint/no-explicit-any */
export type Hacer = (c: Contexto, e: Estilo, d: any) => Trozo | Promise<Trozo>;
export const X = (f: number) => f * VW, Y = (f: number) => f * VH;

// ——— la letra de cada estilo (con familias de reserva para lo que no tengan: cirílico, griego, japonés…) ———
const E = 'fuentes/estilos/', K = 'fuentes/kit/';
const LETRAS: Record<number, [string, string, FontFaceDescriptors?][]> = {
  2: [['PopL', E + 'Poppins-Light.ttf'], ['PopR', E + 'Poppins-Regular.ttf'], ['PopB', E + 'Poppins-Bold.ttf'], ['Edi', K + 'serif.ttf']],
  3: [['InM', 'fuentes/inter-500.ttf'], ['InB', 'fuentes/inter-700.ttf'], ['InK', E + 'Inter-Black.ttf'], ['InI', E + 'Inter-Italic.ttf', { weight: '100 900' }]] };
export const letras = async (n: 2 | 3) => { if (typeof FontFace !== 'undefined') await cargarFuentes(LETRAS[n]); };

// ——— qué necesita un plano y qué hace si no lo hay ———
export type Necesita = { persona?: boolean; manos?: boolean; dibujo?: boolean; sin: string };
export const sinElla = (c: Contexto, d: any) => !!d.sin_persona || (!!c.medios.cabeza && !c.medios.cabeza.length);
export type Declarado = Hacer & { necesita: Necesita };
// (medidos en vertical, más alto que 4:5; en cuadrado y horizontal se queda el genérico del mismo tipo, que sí está medido ahí)
const GENERICOS: Record<string, Hacer> = { ...(TIPOS as Record<string, Hacer>), limpio, objeto, cifra, estampa }, alto = () => VH > VW * 1.3;
export const con = (n: 2 | 3, necesita: Necesita, hacer: Hacer, otro?: Hacer): Declarado => Object.assign(async (c: Contexto, e: Estilo, d: any) => { if (!alto() && GENERICOS[d.tipo]) return GENERICOS[d.tipo](c, e, d); await letras(n);
  const falta = (necesita.persona && sinElla(c, d)) || (necesita.manos && !(d.pista && d.pista.length > 2)) || (necesita.dibujo && !d.objeto?.carpeta); return falta && otro ? otro(c, e, d) : hacer(c, e, d); }, { necesita });

// ——— lo que se dice, palabra a palabra: el texto de un renglón con el segundo real de cada palabra ———
export type Dicha = { x: string; t: number };
const llano = (x: string) => x.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''), limpia = (x: string) => x.replace(/^[\s"“”«»(\[¡]+|[\s"“”«»)\].,;:…]+$/g, '');
type Pal = { word: string; start: number; end: number };
// de dónde salen: `plan.voz` = [[palabra, segundo], …] (o `palabras`); si no viaja ninguna, de los textos de los propios planos
const oidas = new WeakMap<object, Pal[]>();
const voz = (c: Contexto): Pal[] => { const ya = oidas.get(c.plan); if (ya) return ya; let r: Pal[] = (c.plan.palabras as Pal[] | undefined) || ((c.plan.voz as [string, number][] | undefined) || []).map(([word, start]) => ({ word, start, end: start + 0.2 }));
  if (!r.length) { const mira = (o: any) => { if (Array.isArray(o)) o.forEach(mira); else if (o && typeof o === 'object') { if (typeof o.texto === 'string' && typeof o.t === 'number') o.texto.trim().split(/\s+/).filter(Boolean).forEach((x: string, i: number) => r.push({ word: x.length > 3 && x === x.toUpperCase() ? x.toLowerCase() : x, start: o.t + 0.06 + i * 0.16, end: o.t + 0.2 + i * 0.16 })); else Object.values(o).forEach(mira); } }; mira(c.plan.planos); r.sort((a, b) => a.start - b.start); }
  oidas.set(c.plan, r); return r; };
export const dichas = (c: Contexto, texto: string, t: number, hasta: number): Dicha[] => { const q = texto.trim().split(/\s+/).filter(Boolean), v = voz(c); if (!q.length) return []; let i = v.findIndex(p => p.start >= t - 0.25 && llano(p.word) === llano(q[0]));
  if (i >= 0 && q.every((x, j) => v[i + j] && llano(v[i + j].word) === llano(x) && v[i + j].start < hasta + 0.3)) return q.map((x, j) => ({ x, t: Math.max(t, v[i + j].start - 0.06) }));
  const paso = Math.min(0.17, Math.max(0.05, (hasta - t - 0.2) / q.length)); return q.map((x, j) => ({ x, t: t + j * paso })); };
// entran en grupos con sentido: las palabras sin peso, con la que viene («y lo mejor», no «y», «y lo»)
export const enGrupos = (q: Dicha[]): Dicha[] => { const r: Dicha[] = []; let g: Dicha[] = []; const echa = () => { g.forEach(w => r.push({ ...w, t: g[0].t })); g = []; }; q.forEach((w, i) => { if (g.length && (g.length >= 4 || w.t - g[0].t > 0.75)) echa(); g.push(w); if (pesa(w.x) || i === q.length - 1) echa(); }); return r; };
// un renglón demasiado largo se parte en dos parejos, cada uno con su segundo
export const reparte = (c: Contexto, filas: { texto: string; t: number }[], fin: number, max = 26) => filas.filter(f => f?.texto?.trim()).flatMap((f, i, v) => { const q = dichas(c, f.texto, f.t, v[i + 1]?.t ?? fin); if (f.texto.length <= max || q.length < 2) return [f]; const L = (a: number, b: number) => q.slice(a, b).map(w => w.x).join(' '); let k = 1; for (let j = 2; j < q.length; j++) if (Math.abs(L(0, j).length - L(j, q.length).length) < Math.abs(L(0, k).length - L(k, q.length).length)) k = j; return [{ texto: L(0, k), t: q[0].t }, { texto: L(k, q.length), t: q[k].t }]; });
// una palabra suelta tal como se dijo (el plan la trae en mayúsculas): con su inicial y sus acentos
export const como = (c: Contexto, texto: string, t: number) => { const v = voz(c).filter(p => llano(p.word) === llano(texto)); if (!v.length) return texto === texto.toUpperCase() && texto.length > 4 ? texto.toLowerCase() : texto; const p = v.reduce((a, b) => (Math.abs(b.start - t) < Math.abs(a.start - t) ? b : a)); return (/^\s*¿/.test(texto) ? '¿' : '') + limpia(p.word).replace(/^¿/, ''); };
export const inicial = (x: string) => x.replace(/^(¿?¡?)(\p{Ll})/u, (_, a, b) => a + b.toUpperCase());
// las palabras con peso del vídeo, sin repetir (para imprimirlas en hojas y fichas): nunca un texto inventado
export const fuertes = (c: Contexto, n: number, tope = 12) => { const r = new Map<string, string>(); voz(c).forEach(p => { const x = limpia(p.word).replace(/[¿?!]/g, ''); if (llano(x).length > 4 && x.length <= tope && !r.has(llano(x))) r.set(llano(x), x); }); return [...r.values()].sort((a, b) => b.length - a.length).slice(0, n); };
export const todas = (c: Contexto) => voz(c).map(p => limpia(p.word)).filter(Boolean);
const FLOJA = /^(a|al|and|are|at|con|como|cuando|das|de|del|der|des|die|do|du|e|el|ella|en|es|est|esta|este|for|from|ha|han|he|i|il|in|is|it|la|las|le|les|lo|los|me|mi|my|no|nos|o|of|on|or|para|pero|por|que|qué|se|si|sin|so|son|su|sus|te|that|the|this|to|tu|tus|un|una|uno|und|with|y|ya|yo|you|your|what|if|had|has|have|was|were|we|us|our|be|can|will|would|not|but|all|an|as|by|do|does|did|they|them|their|there|than|then|when|who|how|just|muy|mas|ser|era|fue|hay|nada|cada|sobre|entre|hasta|desde|donde|porque|ese|esa|eso|esos|esas|estos|estas|auf|mit|fur|von|wir|wie|dans|avec|pour|nous|vous|com|uma|mais|isso|nao)$/i;
export const pesa = (x: string) => llano(x).length > 3 && !FLOJA.test(llano(x));

// con la cara muy cerca, la coronilla sube lo que haga falta para que el texto del pecho no le tape la barbilla (fracciones del alto; s = la escala pedida)
export const alza = (y: number, s: number) => Math.min(y, 0.685 + VISTA.sube - TALLA.cab * Math.max(1, s * (TALLA.base / TALLA.cab)) * VISTA.zoom);

// ——— que quepa siempre: la escala para un ancho y un alto máximos (px de pantalla) ———
export const cabe = (p: Palabra, ancho: number, alto: number) => Math.min(ancho / Math.max(1, p.ancho), alto / Math.max(1, p.alto));
export const larga = (x: string, min = 1.18, max = 1.6) => Math.min(max, Math.max(min, min + (x.length - 7) * 0.065));      // las palabras largas se estiran a lo alto: igual de presentes
export type { OpLetra };
// los planos del piloto se reparten por capas a mano (capas23.ts); aquí las separa el motor (capas.ts): todo a la capa normal
export const suelta = (z: Trozo): Trozo => { z.plano.escena.traverse(o => o.layers.set(0)); return z; };
// a qué capa va cada cosa al separarlas para Premiere y DaVinci (capas.ts); lo que no se diga va a «fondo» y las letras de delante a «textos»
export const capa = (n: 'fondo' | 'detras' | 'persona' | 'motions' | 'textos', ...os: (THREE.Object3D | undefined | null)[]) => os.forEach(o => { if (o) o.userData.capa = n; });
