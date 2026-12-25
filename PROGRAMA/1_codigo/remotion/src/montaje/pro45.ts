// CineCaptions · By Cinema Productions
// montaje/pro45.ts — lo que comparten los planos propios de los Estilos 4 y 5 en el montaje automático: su letra, el encuadre (que se ajusta a lo grande que sale
// la cabeza en ese vídeo), las palabras del vídeo repartidas en los renglones del estilo y lo que se hace cuando falta algo. Todo sale de los datos del plan.
import * as THREE from 'three';
import { cargarFuentes, Contexto, Trozo } from './Montaje';
import { Cam, VH, VW } from './motor';
import { Estilo, TALLA } from './planos/comunes';
import { cifra, estampa, limpio, objeto } from './planos/genericos';
import { TIPOS } from './planos/piloto1';
import { Declarado, dichas, enGrupos, Hacer, Necesita, pesa, sinElla, X, Y } from './pro23';
import { aCabeza, CamCabeza } from './estilo45_comun';
import { mez } from './curvas';

/* eslint-disable @typescript-eslint/no-explicit-any */
const E = 'fuentes/estilos/';
const LETRAS: Record<number, [string, string, FontFaceDescriptors?][]> = { 4: [['InterX', E + 'Inter-ExtraBold.ttf'], ['InterB', E + 'Inter-Bold.ttf']], 5: [['Mont', E + 'Montserrat-Black.ttf'], ['SerifI', E + 'DMSerifText-Italic.ttf']] };
const GENERICOS: Record<string, Hacer> = { ...(TIPOS as Record<string, Hacer>), limpio, objeto, cifra, estampa };
// un plano propio: con su letra ya cargada, y con lo que hace si le falta la persona o el dibujo. Medidos en vertical: en cuadrado y horizontal, el genérico.
export const propio = (n: 4 | 5, necesita: Necesita, hacer: Hacer, otro?: Hacer): Declarado => Object.assign(async (c: Contexto, e: Estilo, d: any) => {
  if (!(VH > VW * 1.3) && GENERICOS[d.tipo]) return GENERICOS[d.tipo](c, e, d); if (typeof FontFace !== 'undefined') await cargarFuentes(LETRAS[n]);
  return ((necesita.persona && sinElla(c, d)) || (necesita.dibujo && !d.objeto?.carpeta)) && otro ? otro(c, e, d) : hacer(c, e, d); }, { necesita });

// ——— el encuadre: la coronilla en (x, y) del cuadro a escala S (la de una persona de cuerpo entero; se ajusta sola). u = lo que mide 1 px de pantalla en px del vídeo ———
export type Marco = { cab: { x: number; y: number }; base: CamCabeza; S: number; u: number; x: number; y: number; barbilla: number; cam: (t: number, S?: number, extra?: Partial<Cam>) => CamCabeza };
export const marco = (c: Contexto, d: any, S: number, yc: number, xc = 0.5): Marco => {
  const s = ((d.escala || 1.42) / 1.42) * S, cab = c.cabeza((d.ini + d.fin) / 2, Math.min(1.6, (d.fin - d.ini) / 2)), base = aCabeza(cab, X(xc), Y(yc), s, 0, 0), sigue = (t: number) => { const k = c.cabeza(t, 1.1); return { x: mez(cab.x, k.x, 0.35), y: mez(cab.y, k.y, 0.35) }; };
  return { cab, base, S: s, u: 1 / base.s, x: (cab.x - VW / 2) / 1000, y: (VH / 2 - cab.y) / 1000, barbilla: Math.max(base.barbilla || Y(0.5), VH / 2 + (cab.y - base.cy) * base.s + TALLA.cab * VH * base.s), cam: (t, S1 = s, extra = {}) => aCabeza(sigue(t), X(xc), Y(yc), S1, t, 1, extra) }; };
// un bloque del pecho que sube `sube` px sobre su renglón y baja `baja`: entero bajo la barbilla; si la cabeza está tan cerca que no cabe, baja un poco más y se encoge
export const encaja = (m: Marco, f: number, sube: number, baja: number) => { const y0 = m.barbilla + Y(0.022), cabe = Y(0.80) - y0 >= sube + baja, fin = Y(cabe ? 0.80 : 0.845), k = cabe ? 1 : Math.min(1, Math.max(0.6, (fin - y0) / (sube + baja))); return { y: Math.min(fin - baja * k, Math.max(Y(f), y0 + sube * k)), k }; };
// cuántos planos iguales van justo antes (dos objetos seguidos: el segundo, en espejo)
export const seguidos = (c: Contexto, d: any): number => { const ps = ((c.plan as any)?.planos || []) as any[]; let i = ps.findIndex(p => p.ini === d.ini && p.tipo === d.tipo), n = 0; while (i > 0 && ps[--i].tipo === d.tipo) n++; return n; };
// la altura de un texto del pecho: por debajo de la barbilla y dentro de la zona segura (12 % arriba, 20 % abajo)
export const pecho = (m: Marco, f: number, alto = 0) => Math.min(Y(0.80) - alto, Math.max(Y(f), m.barbilla + Y(0.05)));

// ——— los renglones del plan, en palabras con su segundo ———
export type Pal = { texto: string; t: number };
const vale = (r: any): r is Pal => !!r && typeof r.texto === 'string' && !!r.texto.trim();
export const palabras = (c: Contexto, rs: (Pal | undefined | null)[] | undefined, fin: number): Pal[] => (rs || []).filter(vale).flatMap((r, i, v) => enGrupos(dichas(c, r.texto, r.t, v[i + 1]?.t ?? fin)).map(w => ({ texto: w.x, t: w.t })));
// un bloque de caption: la palabra que pesa (la marcada por el plan o la más larga con peso) y lo que va antes y después
export type Tres = { antes: Pal[]; grande: Pal; despues: Pal[]; fin: number };
export const tres = (c: Contexto, b: any): Tres | null => {
  const ps = (b?.filas || []).filter(vale).flatMap((r: any, i: number, v: any[]) => enGrupos(dichas(c, r.texto, r.t, v[i + 1]?.t ?? b.fin)).map(w => ({ texto: w.x, t: w.t, m: r.color ? 1 : 0 }))) as (Pal & { m: number })[]; if (!ps.length) return null;
  const nota = (p: Pal & { m: number }, i: number) => (pesa(p.texto) ? 3 : 0) + p.m * 2 + Math.min(9, p.texto.length) * 0.25 + (i / ps.length) * 0.8 - (p.t > b.fin - 0.35 ? 3 : 0); let k = 0; ps.forEach((p, i) => { if (nota(p, i) > nota(ps[k], k)) k = i; });
  return { antes: ps.slice(0, k), grande: ps[k], despues: ps.slice(k + 1), fin: b.fin }; };
export const seguidas = (ps: Pal[]): string => ps.map(p => p.texto).join(' ');
// frases cortas de lo que se dice (para imprimirlas en las hojas)
export const frasesDe = (ws: string[], n = 8, largo = 9) => { const r: string[] = []; for (let i = 0; i < ws.length && r.length < n; i += largo) r.push(ws.slice(i, i + largo).join(' ')); return r; };
export const quita = (o: THREE.Object3D) => { o.visible = false; return o; };
