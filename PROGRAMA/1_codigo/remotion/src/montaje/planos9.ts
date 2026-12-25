// CineCaptions · By Cinema Productions
// montaje/planos9.ts — los DATOS del piloto del Estilo 9: cortes de la voz y planos (tipo, inicio, fin, golpe, textos). Segundos del vídeo montado.
export type Corte = { de: number; a: number; pausa?: number };                    // tramo del original; pausa: segundos sin voz al terminar
export const CORTES: Corte[] = [{ de: 1.04, a: 3.6 }, { de: 4.58, a: 8.74 }, { de: 9.04, a: 13.6 }, { de: 13.76, a: 15.78, pausa: 0.9 }, { de: 15.94, a: 20.64 }, { de: 20.82, a: 24.1 }];
export const tiempo = (C: Corte[]) => ({
  alMontaje: (s: number) => { let t = 0; for (const c of C) { if (s <= c.a) return t + Math.max(0, s - c.de); t += c.a - c.de + (c.pausa ?? 0); } return t; },
  alOriginal: (t: number) => { for (const c of C) { const d = c.a - c.de; if (t < d) return c.de + t; t -= d; const q = c.pausa ?? 0; if (t < q) return c.a + 0.16 * (t / q); t -= q; } return C[C.length - 1].a; },
});
export const { alMontaje, alOriginal } = tiempo(CORTES);
export type Pal = { t: string; en: number; letra?: 'palo' | 'grande' | 'serif' };  // en: segundo del montaje en que se dice
export type Plano = { tipo: string; ini: number; fin: number; golpe?: number; foto?: string; pila?: { arriba?: Pal[]; clave?: Pal; abajo?: Pal[]; y?: number; fin?: number; em?: number }[]; paso?: 'barrido' | 'corte' };
const m = alMontaje;
export const PLANOS: Plano[] = [
  { tipo: 'nicho', ini: 0, fin: 2.56, foto: '1.90', golpe: m(1.92), pila: [{ arriba: [{ t: 'aprendido', en: m(2.56) }, { t: 'en el', en: m(3.04) }], clave: { t: 'taller', en: m(3.2) }, y: 1496 }] },
  { tipo: 'nombre', ini: 2.56, fin: 4.76, foto: '5.60', golpe: m(5.44), paso: 'barrido', pila: [{ arriba: [{ t: 'Hola,', en: m(4.64) }, { t: 'mi', en: m(4.96) }, { t: 'nombre', en: m(5.04) }, { t: 'es', en: m(5.36) }], fin: m(5.44) + 0.35, y: 1352 }] },
  { tipo: 'letrero', ini: 4.76, fin: 5.72, foto: '7.10', paso: 'corte', pila: [{ arriba: [{ t: 'Estudio', en: m(6.8) }, { t: 'la', en: m(7.12) }], clave: { t: 'carrera', en: m(7.28) } }] },
  { tipo: 'brote', ini: 5.72, fin: 7.4, golpe: m(8.16), paso: 'corte' },
  { tipo: 'libros', ini: 7.4, fin: 9.62, foto: '10.90', golpe: m(10.4), paso: 'barrido', pila: [{ arriba: [{ t: 'todos', en: m(10.8) }, { t: 'los', en: m(11.04) }], clave: { t: 'conocimientos', en: m(11.2) }, y: 1530 }] },
  { tipo: 'torno', ini: 9.62, fin: 11.28, golpe: m(13.12), paso: 'corte' },
  { tipo: 'puente', ini: 11.28, fin: 14.9, foto: '15.72', golpe: m(14.56), paso: 'barrido' },
  { tipo: 'balanza', ini: 14.9, fin: 16.92, golpe: m(18.08), paso: 'corte' },
  { tipo: 'ondas', ini: 16.92, fin: 18.9, foto: '19.90', golpe: m(19.04), paso: 'barrido', pila: [{ arriba: [{ t: 'más', en: m(19.82) }, { t: 'la', en: m(19.84) }], clave: { t: 'información', en: m(19.88) } }] },
  { tipo: 'datos', ini: 18.9, fin: 20.4, foto: '21.40', golpe: m(21.36), paso: 'corte' },
  { tipo: 'tomos', ini: 20.4, fin: 22.0, golpe: m(22.4), paso: 'corte' },
  { tipo: 'cierre', ini: 22.0, fin: 22.9, paso: 'barrido' },
];
export const DURA = 22.9;
