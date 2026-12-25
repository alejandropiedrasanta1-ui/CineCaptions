// CineCaptions · By Cinema Productions
// montaje/planos/vertigo.ts — la palabra clave detrás de ella con «vértigo»: ella no cambia de tamaño y el mundo de detrás se le viene encima.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enciende, ponerEn } from '../letras';
import { aCabeza, bajo, bloqueCaption, escenaReal, Estilo, letra, Renglon } from './comunes';
import { anticipa, claves, golpe, lim, mez, sale, suave, suave5 } from '../curvas';

export type DatosVertigo = { ini: number; fin: number; previo: Renglon[]; clave: { texto: string; t: number }; pie?: { texto: string; t: number } };
export const vertigo = (c: Contexto, e: Estilo, d: DatosVertigo): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const { escena, fondo, persona } = escenaReal(c, { z: -2.6, borroso: 8, exposicionFondo: 0.6, bano: 0.4, luces: [{ dir: [-1, 0.5], color: C('#B9A2FF'), fuerza: 0.5 }, { dir: [1, 0.3], color: C('#FFD9F4'), fuerza: 0.35 }] });
  const cab = c.cabeza((d.ini + d.fin) / 2, 1.2), S0 = 1.5, base = aCabeza(cab, 540, 720, S0, 0, 0), T0 = d.clave.t;
  const pv = bloqueCaption(e, base, escena, d.previo, 540, 1290);
  // la palabra y sus ecos, cada uno más lejos: al acercarse el mundo se separan
  const ec = [0, 1, 2].map(i => letra(e, d.clave.texto, 'fuerte', 300, { relleno: i ? C('#8E7BFF') : 'lima', estira: 1.45, orden: 44 - i, gana: i ? 0.8 : 1.2 }).colores(C('#5E7A00'), C('#E6FF4A'), 2.4));
  ec.forEach(p => escena.add(p.grupo)); const k0 = 965 / ec[0].ancho;
  const pie = d.pie && letra(e, d.pie.texto, 'sans', 96, { orden: 165, sombra: 0.72, aprieta: -3 }); if (pie) { ponerEn(pie.grupo, base, 540, bajo(base, 1300), 0.05); escena.add(pie.grupo); }
  return { ini: d.ini, fin: d.fin, plano: { escena, apertura: 0.012,
    cam: t => { const k = t - T0, S = claves(t, [[d.ini, 1.34], [T0 - 0.35, 1.42], [T0 + 0.12, 1.62], [d.fin, 1.70]], suave5), v = suave5((k + 0.28) / 0.55);
      return aCabeza(c.cabeza(t, 0.9), 540, mez(690, 730, v), S, t, 1, { fov: mez(20, 44, v) }); },
    act: t => {
      pv.act(t, T0 - 0.04); if (pie) aparece(pie, t, d.pie!.t, d.fin - 0.12);
      const v = sale((t - T0) / 0.5, 4);
      ec.forEach((p, i) => { enciende(p, t, T0 + i * 0.045, d.fin - 0.1, { ent: 0.15, gana: i ? 0.55 - i * 0.15 : 1.2, pico: i ? 0.5 : 2.2 }); ponerEn(p.grupo, base, 540, 758 - i * 236 * v, -0.42 - i * 0.02, k0 * mez(1.12, 1, v)); if (i) p.cada(l => { l.u.opac.value *= 0.5 - i * 0.14; }); });
      void anticipa; persona.u.volumen.value.set(-0.8, 0.4, 0.16 + 0.1 * lim(v)); fondo.u.exposicion.value = mez(0.6, 0.4, suave((t - T0 + 0.1) / 0.25));
    },
    post: t => ({ destello: 0.2 * golpe(t - T0, 0.03, 0.07) + 0.3 * Math.exp(-Math.max(0, t - d.ini) / 0.045), croma: 0.05 * golpe(t - T0 + 0.05, 0.08, 0.15), resplandor: 0.55, vineta: 0.36, grano: 0.028 }) } };
};
