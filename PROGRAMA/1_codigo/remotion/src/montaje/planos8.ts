// CineCaptions · By Cinema Productions
// montaje/planos8.ts — los DATOS del piloto del Estilo 8: cortes de la voz, planos y líneas de texto. Segundos del vídeo montado.
import { CORTES, tiempo } from './planos9';
export const { alMontaje, alOriginal } = tiempo(CORTES);
export type Pal8 = { t: string; en: number; clave?: boolean };
export type Linea = { p: Pal8[]; fin?: number; y?: number; px?: number };           // una sola línea; la clave en ExtraBold
export type Plano8 = { tipo: string; ini: number; fin: number; golpe?: number; foto?: string; lineas?: Linea[]; paso?: 'fuga' | 'corte'; ficha?: { uno: string; dos: string; en: number } };
// las dos primeras palabras entran juntas: nunca una palabra suelta
const m = alMontaje, L = (s: string, fin?: number): Linea => { const p = s.split(' ').map((x) => { const [t, en] = x.split('@'); return { t: t.replace('*', ''), clave: t.startsWith('*'), en: m(+en) }; }); if (p[1]) p[1].en = p[0].en; return { fin, p }; };
export const PLANOS8: Plano8[] = [
  { tipo: 'gancho', ini: 0, fin: 2.56, foto: '1.90', golpe: m(1.92), lineas: [L('¿Cómo@1.12 aplicarías@1.28 el@1.84', m(2.5)), L('aprendido@2.56 en@3.04 el@3.1 *taller?@3.2')] },
  { tipo: 'entrevista', ini: 2.56, fin: 4.76, foto: '5.60', golpe: m(5.44), paso: 'fuga', lineas: [L('Hola,@4.64 mi@4.96 nombre@5.04 es@5.36', m(5.44) - 0.02)], ficha: { uno: 'Isabel', dos: 'Palma', en: m(5.44) } },
  { tipo: 'campana', ini: 4.76, fin: 6.74, golpe: m(8.16), paso: 'corte', lineas: [L('Estudio@6.8 la@7.12 carrera@7.28 de@7.68', m(7.74)), L('Ingeniería@7.76 *Ambiental@8.16')] },
  { tipo: 'entrevistaB', ini: 6.74, fin: 7.98, foto: '10.90', paso: 'fuga', lineas: [L('lo@9.52 que@9.6 yo@9.76 *haría@9.92')] },
  { tipo: 'engranes', ini: 7.98, fin: 9.66, golpe: m(10.4), paso: 'corte', lineas: [L('para@10.16 *aplicar@10.4', m(10.8)), L('todos@10.8 los@11.04 *conocimientos@11.2')] },
  { tipo: 'compas', ini: 9.66, fin: 11.28, golpe: m(13.12), paso: 'corte', lineas: [L('durante@12.72 el@13.04 *taller@13.12')] },
  { tipo: 'puente', ini: 11.28, fin: 14.5, foto: '15.72', golpe: m(14.56), paso: 'corte', lineas: [L('es@13.84 generar@14 más@14.3', m(14.84)), L('de@14.88 *información@15.04')] },
  { tipo: 'nivel', ini: 14.5, fin: 16.92, golpe: m(17.36), paso: 'fuga', lineas: [L('justicia@17.12 *social@17.6', m(17.98)), L('y@18 *ambiental@18.08')] },
  { tipo: 'abrir', ini: 16.92, fin: 18.9, foto: '19.90', golpe: m(19.04), paso: 'fuga', lineas: [L('más@19.6 la@19.84 *información@19.92')] },
  { tipo: 'fichero', ini: 18.9, fin: 22.0, golpe: m(22.4), paso: 'corte', lineas: [L('toda@20.96 la@21.2 *data@21.36', m(21.7)), L('que@21.68 está@21.76 dentro@22 de@22.24', m(22.42))] },
  { tipo: 'ascua', ini: 22.0, fin: 22.9, paso: 'corte' },
];
export const DURA8 = 22.9;
