// CineCaptions · By Cinema Productions
// montaje/planos/gancho.ts — la pregunta: la imagen empieza apagada; el objeto (bombilla) se enciende en la palabra clave y su luz devuelve el color.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, enciende, Palabra, poneBlur, ponerEn } from '../letras';
import { aCabeza, bajo, escenaReal, Estilo, letra, luzPunto } from './comunes';
import { bombilla, entorno, vestir } from '../modelos';
import { claves, eseExpo, golpe, lim, mez, ruido, sale, saleExpo, suave, suave5 } from '../curvas';

export type DatosGancho = { ini: number; fin: number; grande: { texto: string; sale: number }; linea: { texto: string; t: number }[]; clave: { texto: string; t: number }; pie: { texto: string; t: number }; remate: { texto: string; t: number } };
export const gancho = (c: Contexto, e: Estilo, d: DatosGancho): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const { escena, fondo, persona } = escenaReal(c, { z: -2.2, borroso: 9, exposicionFondo: 0.5, bano: 0.5 });
  escena.environment = entorno(c.r, { fondo: C('#1b1236'), suelo: C('#07040f'), cajas: [{ dir: [-1, 0.5, 0.7], tam: [6, 9], color: C('#ffffff'), k: 5 }, { dir: [1, 0.2, 0.4], tam: [2, 9], color: C('#cbb6ff'), k: 6 }, { dir: [0, 1, 0.2], tam: [8, 3], color: C('#ffffff'), k: 3 }] });
  const cab = c.cabeza(d.ini + 1.3, 1.2), S0 = 1.5, base = aCabeza(cab, 540, 660, S0, 0, 0), G0 = d.clave.t;
  // «¿CÓMO» llena el alto por detrás y se encoge hasta su sitio en la línea
  const gr = letra(e, d.grande.texto, 'fuerte', 400, { relleno: 'blanco', estira: 1.12, orden: 40, gana: 1.05 });
  const gk = 905 / gr.ancho; escena.add(gr.grupo);
  const pesa = d.linea.reduce((a, x) => a + x.texto.length + 1, d.grande.texto.length), TL = Math.min(104, 104 * 19 / Math.max(1, pesa)), ln = d.linea.map(x => letra(e, x.texto, 'fuerte', TL, { relleno: 'blanco', orden: 44, gana: 1.05, sombra: 0.5 })), hueco = 30, anchoL = (gr.ancho * TL) / 400 + ln.reduce((a, p) => a + p.ancho + hueco, 0);
  let x = 540 - anchoL / 2; const xg = x + (gr.ancho * TL) / 800; x += (gr.ancho * TL) / 400 + hueco; const xs = ln.map(p => { const q = x + p.ancho / 2; x += p.ancho + hueco; return q; });
  ln.forEach((p, i) => { ponerEn(p.grupo, base, xs[i], 452, -0.5); escena.add(p.grupo); });
  const cl = letra(e, d.clave.texto, 'fuerte', 190, { relleno: 'lima', estira: 1.5, orden: 42, gana: 1.2 }).colores(C('#5E7A00'), C('#E6FF4A'), 2.6); ponerEn(cl.grupo, base, 540, 706, -0.36, 968 / cl.ancho); escena.add(cl.grupo);
  // las mismas letras, enormes y borrosas, delante del todo
  const de = letra(e, d.clave.texto.slice(0, 3), 'fuerte', 640, { relleno: 'lima', orden: 200, gana: 1.1, profundo: false }).colores(C('#5E7A00'), C('#E6FF4A'), 2.2); escena.add(de.grupo);
  const pie = letra(e, d.pie.texto, 'sans', 62, { orden: 160, sombra: 0.75, aprieta: -2 }), re = letra(e, d.remate.texto, 'fina', 168, { relleno: 'lima', orden: 161, sombra: 0.7, aprieta: -3 });
  ponerEn(pie.grupo, base, 540, bajo(base, 1262), 0.05); ponerEn(re.grupo, base, 540, bajo(base, 1400), 0.05); escena.add(pie.grupo, re.grupo);
  // la bombilla flota junto a la cabeza
  const bo = bombilla({ alto: 0.27, luz: C('#F3FF8E') }), halo = luzPunto(C('#E9FF6A'), 1500, 118, 3), nuc = luzPunto(C('#FFFFE0'), 420, 126, 2.4); escena.add(bo.grupo, halo, nuc);
  const bx = 878, by = 930, pant = new THREE.Vector2(bx / 1080, 1 - (by + 2) / 1920);
  persona.u.ondaCol.value.set(0.55, 0.62, 0.12); fondo.u.ondaCol.value.set(0.5, 0.6, 0.12);
  vestir(escena);
  return { ini: d.ini, fin: d.fin, plano: { escena, apertura: 0.012, foco: 0,
    cam: t => { const k = t - d.ini; return aCabeza(c.cabeza(t, 0.9), 540, 660, claves(k, [[0, 1.66], [0.55, S0], [G0 - d.ini, 1.51], [G0 - d.ini + 0.22, 1.555], [d.fin - d.ini, 1.60]], suave5), t, 1); },
    act: t => {
      const k = t - d.ini, sal = eseExpo((t - d.grande.sale) / 0.3, 3), z = mez(1.03, 1, saleExpo(k / 0.5));
      ponerEn(gr.grupo, base, mez(540, xg, sal), mez(742, 452, sal), mez(-0.42, -0.5, sal), mez(gk * z, TL / 400, sal)); gr.set({ opac: 1 - suave((t - d.fin + 0.05) / 0.1), gana: 1.05 + 1.2 * Math.exp(-k / 0.12) });
      ln.forEach((p, i) => aparece(p, t, d.linea[i].t, 99, { blur: 16 }));
      enciende(cl, t, G0, 99, { ent: 0.17, porLetra: 0.012, gana: 1.18, pico: 2.4 });
      enciende(de, t, G0, 99, { ent: 0.2, gana: 0.62, pico: 0.9 }); de.cada(l => poneBlur(l.u, 38, 640));
      ponerEn(de.grupo, base, 330 - (t - G0) * 26, 2120 - (t - G0) * 14, 0.42); de.grupo.rotation.z = 0.13;
      aparece(pie, t, d.pie.t, 99); aparece(re, t, d.remate.t, 99, { blur: 18 });
      const en = saleExpo((k + 0.22) / 0.8), on = t < G0 ? 0 : lim(0.25 + 0.75 * sale((t - G0 - 0.03) / 0.12, 2)) * (t > G0 + 0.05 && t < G0 + 0.085 ? 0.35 : 1), luz = on * (1 + 0.9 * golpe(t - G0 - 0.08, 0.02, 0.18));
      ponerEn(bo.grupo, base, mez(1230, bx, en) + ruido(t * 0.7, 5) * 7, by + 60 + ruido(t * 0.6, 6) * 9, 0.14); bo.grupo.rotation.set(0.12, mez(2.4, 0.35, en) + 0.12 * Math.sin(t * 0.9), mez(-0.9, -0.2, en) + 0.03 * Math.sin(t * 1.3)); bo.encender(luz);
      ponerEn(halo, base, bx + 8, by + 2, 0.1); ponerEn(nuc, base, bx + 8, by + 2, 0.16); (halo.material as THREE.ShaderMaterial).uniforms.k.value = 0.36 * luz; (nuc.material as THREE.ShaderMaterial).uniforms.k.value = 0.5 * luz;
      // la luz de la bombilla le da en ese lado y la onda devuelve el color a todo
      const r = t < G0 ? 0 : 0.05 + 2.3 * suave(Math.pow(lim((t - G0 - 0.04) / 0.62), 0.8));
      for (const u of [persona.u, fondo.u]) { u.apagado.value = 1 - lim((r - 1.9) / 0.3); u.onda.value.set(pant.x, pant.y, r); }
      persona.luces([{ dir: [1, 0.15], color: C('#FFF4CF'), fuerza: 0.75 * luz }, { dir: [-1, 0.4], color: C('#B79BFF'), fuerza: 0.5 }]); persona.u.volumen.value.set(1, 0.1, 0.34 * luz);
      fondo.u.exposicion.value = mez(0.55, 0.52, lim(luz)); persona.u.exposicion.value = mez(0.82, 1.0, lim(luz));
    },
    post: t => ({ destello: 0.16 * golpe(t - G0 - 0.06, 0.02, 0.09) + 0.05 * Math.exp(-(t - d.ini) / 0.05), resplandor: 0.62, vineta: 0.42, grano: 0.03 }) } };
};
