// CineCaptions · By Cinema Productions
// montaje/estilos.ts — los nueve estilos para los planos comunes: su letra, sus rellenos y su mundo (los planos se pintan con los colores del 1 y `tono` los
// lleva a la familia de cada uno: el morado a su base, el magenta a su segundo color, la lima a su acento y los grises a su blanco).
import * as THREE from 'three';
import { Estilo } from './planos/comunes';

const hsl = (c: string) => { const h = { h: 0, s: 0, l: 0 }; new THREE.Color(c).getHSL(h, THREE.SRGBColorSpace); return h; };
const hex = (h: number, s: number, l: number) => '#' + new THREE.Color().setHSL(((h % 1) + 1) % 1, Math.min(1, Math.max(0, s)), Math.min(1, Math.max(0, l)), THREE.SRGBColorSpace).getHexString(THREE.SRGBColorSpace);
export type Mundo = { base: string; acento: string; segundo: string; blanco: string; viveza?: number; claridad?: number };
// un color de la paleta del Estilo 1 → el que le toca en `m`
export const tono = (m: Mundo, c: string): string => {
  const x = hsl(c), g = x.h * 360, b = hsl(m.base), a = hsl(m.acento), s = hsl(m.segundo), w = hsl(m.blanco), k = m.viveza ?? 1, cl = m.claridad ?? 0;
  if (x.s < 0.10 || x.l > 0.965) return hex(w.h, w.s * Math.min(1, x.s * 4 + 0.25), x.l);                                    // grises y casi blancos
  if (g >= 225 && g < 291) return x.l > 0.8 ? hex(w.h, Math.max(0.08, w.s * 0.8), x.l) : hex(b.h + (x.h - 0.728) * 0.25, x.s * (b.s / 0.62) * k, x.l + cl * (1 - x.l) * x.l * 1.6);
  if (g >= 291 && g < 348) return hex(s.h + (x.h - 0.878) * 0.4, Math.min(x.s, 0.35 + s.s) * (0.4 + 0.6 * s.s), x.l + (s.l - 0.588) * 0.7 * Math.min(1, x.s * 1.4));
  if (g >= 52 && g < 100) return hex(a.h + (x.h - 0.202) * 0.4, x.s * (0.25 + 0.75 * a.s), x.l + (a.l - 0.615) * 0.7);
  return c;
};
const relleno = (c: string, arriba = 0.72, abajo = -0.16): [number, string][] => { const h = hsl(c), sube = (k: number) => hex(h.h + (k < 0 ? -0.02 : 0.01), h.s, k > 0 ? h.l + (1 - h.l) * k : h.l * (1 + k * 1.6)); return [[0, sube(arriba)], [0.36, sube(arriba * 0.32)], [0.72, c], [1, sube(abajo)]]; };

type Base = { n: number; fuentes: Estilo['fuentes']; mundo: Mundo; tinta: string; claro: string; noche: string; blanco?: [number, string][] };
const crear = (b: Base): Estilo => ({ n: b.n, fuentes: b.fuentes, mundo: b.mundo, c: c => (b.n === 1 ? c : tono(b.mundo, c)),
  colores: { acento: b.mundo.acento, segundo: b.mundo.segundo, tercero: b.mundo.base, tinta: b.tinta, claro: b.claro, noche: b.noche, hondo: b.n === 1 ? '#1E0E42' : tono(b.mundo, '#1E0E42') },
  rellenos: b.n === 1 ? { lima: [[0, '#FBFFD0'], [0.34, '#E4FF5E'], [0.72, '#C2F52A'], [1, '#8FD90F']], magenta: [[0, '#FFE3F8'], [0.36, '#FF86E4'], [0.72, '#FF2DCB'], [1, '#B01CC9']], blanco: [[0, '#FFFFFF'], [0.6, '#F4F0FF'], [1, '#CFC5EE']], morado: [[0, '#D9C8FF'], [0.45, '#8E5BFF'], [1, '#4A17B8']] }
    : { lima: relleno(b.mundo.acento), magenta: relleno(b.mundo.segundo), blanco: b.blanco || [[0, '#FFFFFF'], [0.6, tono(b.mundo, '#F4F0FF')], [1, tono(b.mundo, '#CFC5EE')]], morado: relleno(b.mundo.base) } });

const K = 'fuentes/kit/', F = 'fuentes/';
// las letras que solo usa un estilo: se cargan con él (armarPro), no en todos los vídeos
export const FUENTES_DE: Record<number, [string, string, FontFaceDescriptors?][]> = { 4: [['InterX', 'fuentes/estilos/Inter-ExtraBold.ttf']], 5: [['Mont', 'fuentes/estilos/Montserrat-Black.ttf'], ['SerifI', 'fuentes/dmserif-i.ttf']] };
export const FUENTES_MONTAJE: [string, string, FontFaceDescriptors?][] = [['Cond', K + 'cond.ttf'], ['Inter', K + 'inter.ttf', { weight: '100 900' }], ['Serif', K + 'serif.ttf'], ['Script', K + 'script.ttf'],
  ['CCAnton', F + 'anton.ttf'], ['CCCaveat', F + 'caveat.ttf'], ['CCInstr', F + 'serif-400.woff2'], ['CCInstrI', F + 'serif-400i.woff2'], ['CCOutfit', F + 'outfit-800.woff2'], ['CCEsp', F + 'especial.ttf']];
export const ESTILOS: Record<number, Estilo> = Object.fromEntries(([
  { n: 1, fuentes: { fuerte: 'Cond', sans: 'Inter', fina: 'Serif', mano: 'Script', pesoSans: '800' }, mundo: { base: '#5B2AB0', acento: '#D6FF3B', segundo: '#FF2DCB', blanco: '#ECE8F6' }, tinta: '#14101E', claro: '#ECE8F6', noche: '#0B0716' },
  { n: 2, fuentes: { fuerte: 'Serif', sans: 'Inter', fina: 'CCInstrI', mano: 'CCCaveat', pesoSans: '700' }, mundo: { base: '#24508C', acento: '#E2558A', segundo: '#C9386F', blanco: '#F3E7CF', viveza: 0.85 }, tinta: '#231F2E', claro: '#F3E7CF', noche: '#11182A' },
  { n: 3, fuentes: { fuerte: 'Inter', sans: 'Inter', fina: 'Serif', mano: 'CCCaveat', pesoSans: '900' }, mundo: { base: '#243049', acento: '#5AA0FF', segundo: '#F0322F', blanco: '#F2F5FA', viveza: 0.75 }, tinta: '#10141C', claro: '#F2F5FA', noche: '#0A0D13' },
  { n: 4, fuentes: { fuerte: 'InterX', sans: 'Inter', fina: 'Serif', mano: 'CCCaveat', pesoSans: '800' }, mundo: { base: '#3B3D41', acento: '#C8F21C', segundo: '#8E96A8', blanco: '#F1F3EE', viveza: 0.2 }, tinta: '#141518', claro: '#F1F3EE', noche: '#101113' },
  { n: 5, fuentes: { fuerte: 'Mont', sans: 'Inter', fina: 'SerifI', mano: 'CCCaveat', pesoSans: '700' }, mundo: { base: '#17354F', acento: '#F8E3BE', segundo: '#F0553B', blanco: '#F7EEDD', viveza: 0.8 }, tinta: '#14202C', claro: '#F7EEDD', noche: '#08121C' },
  { n: 6, fuentes: { fuerte: 'CCInstr', sans: 'Inter', fina: 'CCInstrI', mano: 'CCInstrI', pesoSans: '600' }, mundo: { base: '#174534', acento: '#D3DF5A', segundo: '#B5472F', blanco: '#EDE5D2', viveza: 0.8 }, tinta: '#17211B', claro: '#EDE5D2', noche: '#08170F' },
  { n: 7, fuentes: { fuerte: 'CCAnton', sans: 'Inter', fina: 'Serif', mano: 'CCEsp', pesoSans: '900' }, mundo: { base: '#2C2C2E', acento: '#F4F2EC', segundo: '#DB121E', blanco: '#EFEDE8', viveza: 0.08 }, tinta: '#0C0C0D', claro: '#EFEDE8', noche: '#070707' },
  { n: 8, fuentes: { fuerte: 'CCOutfit', sans: 'Inter', fina: 'Serif', mano: 'CCCaveat', pesoSans: '700' }, mundo: { base: '#5A3A1E', acento: '#FFB53D', segundo: '#E8742A', blanco: '#FFF3DD', viveza: 0.95 }, tinta: '#24160A', claro: '#FFF3DD', noche: '#130B04' },
  { n: 9, fuentes: { fuerte: 'CCInstr', sans: 'Inter', fina: 'CCInstrI', mano: 'CCInstrI', pesoSans: '600' }, mundo: { base: '#4C78A8', acento: '#F4EFE6', segundo: '#A4513F', blanco: '#F6F4EF', viveza: 0.7, claridad: 0.25 }, tinta: '#22303F', claro: '#F6F4EF', noche: '#142130' },
] as Base[]).map(b => [b.n, crear(b)]));
