// CineCaptions · By Cinema Productions
// montaje/planos/impacto.ts — golpe corto: primer plano de ella, la palabra enorme detrás y un instante en blanco y negro.
import { Contexto, Trozo } from '../Montaje';
import { aparece, enciende, ponerEn } from '../letras';
import { aCabeza, bajo, bloqueCaption, escenaReal, Estilo, letra, Renglon } from './comunes';
import { claves, golpe, mez, sale, suave, suave5 } from '../curvas';

export type DatosImpacto = { ini: number; fin: number; previo: Renglon[]; clave: { texto: string; t: number }; pie?: { texto: string; t: number } };
export const impacto = (c: Contexto, e: Estilo, d: DatosImpacto): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const { escena, fondo, persona } = escenaReal(c, { z: -2.2, borroso: 16, exposicionFondo: 0.34, bano: 0.55, luces: [{ dir: [-1, 0.5], color: C('#EDE6FF'), fuerza: 0.5 }, { dir: [1, 0.4], color: C('#FF8FE6'), fuerza: 0.6 }] });
  const cab = c.cabeza((d.ini + d.fin) / 2, 1), S0 = 1.92, base = aCabeza(cab, 540, 700, S0, 0, 0), T0 = d.clave.t;
  const cl = letra(e, d.clave.texto, 'fuerte', 430, { relleno: 'lima', estira: 1.55, orden: 40, gana: 1.2 }).colores(C('#5E7A00'), C('#E6FF4A'), 2.6), kc = 960 / cl.ancho; escena.add(cl.grupo);
  const pv = bloqueCaption(e, base, escena, d.previo, 540, 1380);
  const pi = d.pie && letra(e, d.pie.texto, 'sans', 70, { orden: 165, sombra: 0.72, aprieta: -2 }); if (pi) { ponerEn(pi.grupo, base, 540, bajo(base, 1360), 0.04); escena.add(pi.grupo); }
  return { ini: d.ini, fin: d.fin, plano: { escena, apertura: 0.012,
    cam: t => aCabeza(c.cabeza(t, 0.9), 540, 700, claves(t, [[d.ini, 1.55], [T0 - 0.06, 1.62], [T0 + 0.10, 1.95], [d.fin, 2.05]], suave5), t, 1.2),
    act: t => { enciende(cl, t, T0, 99, { ent: 0.12, gana: 1.2, pico: 2.6 }); ponerEn(cl.grupo, base, 540, 776, -0.4, kc * mez(1.16, 1, sale((t - T0) / 0.35, 4))); pv.act(t, T0 - 0.02); if (pi) aparece(pi, t, d.pie!.t, 99);
      const g = golpe(t - T0, 0.02, 0.10); persona.u.saturacion.value = mez(0.98, 0.0, Math.min(1, g * 1.6)); fondo.u.saturacion.value = mez(0.86, 0, Math.min(1, g * 1.6)); persona.u.contraste.value = 0.42 + 0.7 * g; persona.u.volumen.value.set(-0.8, 0.4, 0.2); },
    post: t => ({ destello: 0.35 * golpe(t - T0, 0.02, 0.05) + 0.25 * Math.exp(-Math.max(0, t - d.ini) / 0.045), croma: 0.09 * golpe(t - T0, 0.03, 0.14), resplandor: 0.6, vineta: 0.42, grano: 0.03, negro: 0 * suave(t) }) } };
};
