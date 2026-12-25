// CineCaptions · By Cinema Productions
// montaje/planos/nombre.ts — quién habla: su nombre gigante detrás de la cabeza, las mismas letras borrosas delante y la pegatina con el lugar.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enciende, poneBlur, ponerEn } from '../letras';
import { aCabeza, bajo, bloqueCaption, escenaReal, Estilo, letra, pegatina, Renglon } from './comunes';
import { claves, golpe, lim, mez, muelle, suave, suave5 } from '../curvas';

export type DatosNombre = { ini: number; fin: number; previo: Renglon[]; nombre: { texto: string; t: number }[]; lugar?: { texto: string; t: number }; siguiente?: { texto: string; t: number }[] };
export const nombre = (c: Contexto, e: Estilo, d: DatosNombre): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const { escena, persona, fondo } = escenaReal(c, { z: -2.2, borroso: 7, exposicionFondo: 0.6, bano: 0.45, luces: [{ dir: [-1, 0.5], color: e.colores.segundo, fuerza: 0.5 }, { dir: [1, 0.3], color: C('#B9A2FF'), fuerza: 0.5 }] });
  const cab = c.cabeza((d.ini + d.fin) / 2, 1.2), S0 = 1.42, base = aCabeza(cab, 540, 690, S0, 0, 0), T0 = d.nombre[0].t;
  const pv = bloqueCaption(e, base, escena, d.previo, 540, 1385);
  const [a, b] = d.nombre.map((n, i) => letra(e, n.texto, 'fina', 330, { relleno: 'magenta', estira: 1.12, orden: 40 + i, gana: 1.25, aprieta: -6 }).colores(C('#7A0A5A'), C('#FF5FD6'), 2.6));
  const ka = 640 / a.ancho, kb = 660 / b.ancho; ponerEn(a.grupo, base, 372, 452, -0.62, ka); ponerEn(b.grupo, base, 690, 742, -0.4, kb); escena.add(a.grupo, b.grupo);
  const de = letra(e, d.nombre[1].texto.slice(0, 2), 'fina', 760, { relleno: 'magenta', orden: 200, profundo: false }).colores(C('#7A0A5A'), C('#FF5FD6'), 2.2); escena.add(de.grupo);
  // la pegatina del estilo: papel blanco, algo girada, con su sombra
  const lg = d.lugar || { texto: ' ', t: 1e6 }, pg = pegatina(e, lg.texto, { tam: 104, orden: 170 }); pg.grupo.visible = false; if (d.lugar) escena.add(pg.grupo);
  return { ini: d.ini, fin: d.fin, plano: { escena, apertura: 0.012,
    cam: t => { const k = t - d.ini; return aCabeza(c.cabeza(t, 0.9), 540, 690, claves(k, [[0, 1.86], [0.5, 1.5], [T0 - d.ini, 1.44], [T0 - d.ini + 0.3, 1.40], [d.fin - d.ini, 1.46]], suave5), t, 1); },
    act: t => {
      pv.act(t, T0 - 0.06);
      enciende(a, t, d.nombre[0].t, d.fin - 0.16, { ent: 0.2, porLetra: 0.02, gana: 1.2, pico: 2 }); enciende(b, t, d.nombre[1].t, d.fin - 0.16, { ent: 0.2, porLetra: 0.02, gana: 1.2, pico: 2 });
      enciende(de, t, d.nombre[1].t, d.fin - 0.16, { ent: 0.22, gana: 0.62, pico: 0.8 }); de.cada(l => poneBlur(l.u, 40, 760));
      ponerEn(de.grupo, base, 800 + (t - T0) * 22, 2110 - (t - T0) * 10, 0.42); de.grupo.rotation.z = -0.12;
      const q = t - lg.t, m = muelle(q, 0.62, 17), s = suave((t - d.fin + 0.16) / 0.12);
      ponerEn(pg.grupo, base, 540, bajo(base, mez(1390, 1330, m)), 0.06, mez(1.35, 1, m)); pg.grupo.rotation.z = mez(0.10, -0.055, m); pg.set(lim(q / 0.07) * (1 - s), lim(m));
      const osc = suave((t - T0 + 0.05) / 0.3); fondo.u.exposicion.value = mez(0.6, 0.36, osc); fondo.u.borroso.value = mez(7, 20, osc);      // al salir el nombre, el cartel de detrás se retira
      persona.u.volumen.value.set(-0.8, 0.4, 0.16);
    },
    post: t => ({ destello: 0.85 * Math.exp(-Math.max(0, t - d.ini) / 0.055) + 0.06 * golpe(t - d.nombre[0].t, 0.03, 0.12), resplandor: 0.6, vineta: 0.36, grano: 0.028 }) } };
};
