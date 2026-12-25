// CineCaptions · By Cinema Productions
// montaje/planos/cierre.ts — cierre mínimo: una línea pequeña sobre un fondo claro liso.
import * as THREE from 'three';
import { Contexto, Trozo } from '../Montaje';
import { aparece, ponerEn } from '../letras';
import { Estilo, letra } from './comunes';
import { Cam, VH, VW } from '../motor';
import { lim, mez, saleExpo, suave } from '../curvas';
import { Dibujo, dibujoSuelto } from './genericos';

export type DatosCierre = { ini: number; fin: number; lineas: { texto: string; tipo: 'sans' | 'fina'; t: number }[]; pie?: { texto: string; t: number }; luz?: string; objeto?: Dibujo };      // objeto = el dibujo del tema del vídeo, encima del texto
export const cierre = (c: Contexto, e: Estilo, d: DatosCierre): Trozo => {
  const C = (x: string) => (e.c ? e.c(x) : x);
  const dib = d.objeto && dibujoSuelto(c, d.objeto, 5), Yt = VH / 2 + (dib ? VH * 0.085 : 0), lado = Math.min(VW, VH) * 0.46; const escena = new THREE.Scene(); const oscuro = d.luz === 'oscura'; escena.background = new THREE.Color(C(oscuro ? '#120A28' : '#D5CEE3')); const base: Cam = { cx: VW / 2, cy: VH / 2, s: 1, fov: 28 };
  const ps = d.lineas.map(l => letra(e, l.texto, l.tipo, l.tipo === 'fina' ? 82 : 66, { relleno: l.tipo === 'fina' ? (oscuro ? e.colores.acento : C('#A80E80')) : oscuro ? '#ffffff' : C('#2A1F45'), orden: 10, aprieta: -1.5 })), an0 = ps.reduce((a, p) => a + p.ancho, 0) + 20 * (ps.length - 1), kk = Math.min(1, (VW * 0.84) / an0); let x = VW / 2 - (an0 * kk) / 2;
  ps.forEach(p => { ponerEn(p.grupo, base, x + (p.ancho * kk) / 2, Yt, 0, kk); x += (p.ancho + 20) * kk; p.grupo.userData.capa = 'textos'; escena.add(p.grupo); }); const pi = d.pie && letra(e, d.pie.texto, 'sans', 36, { relleno: oscuro ? C('#CFC5EE') : C('#4A3D6B'), orden: 11 }); if (pi) { pi.grupo.userData.capa = 'textos'; ponerEn(pi.grupo, base, VW / 2, Yt + 64); escena.add(pi.grupo); }
  if (dib) { dib.malla.userData.capa = 'motions'; escena.add(dib.malla); }
  return { ini: d.ini, fin: d.fin, plano: { escena, ...(dib ? { previo: dib.previo } : {}), cam: t => ({ ...base, s: mez(1.03, 1, suave((t - d.ini) / (d.fin - d.ini))) }), act: t => { ps.forEach((p, i) => aparece(p, t, d.lineas[i].t, 99, { blur: 10 })); if (pi) aparece(pi, t, d.pie!.t, 99, { blur: 8 });
      if (dib) { const en = saleExpo((t - d.ini) / 0.45); dib.mat.uniforms.k.value = dib.mat.uniforms.map.value ? lim(en * 1.4) : 0; ponerEn(dib.malla, base, VW / 2, Yt - 90 - lado / 2 + (1 - en) * 60, -0.01, (lado / 1000) * (0.86 + 0.14 * en)); } },
    post: t => ({ destello: 0.45 * Math.exp(-Math.max(0, t - d.ini) / 0.06), fuga: 0.7 * (1 - suave((t - d.ini) / 0.16)), fugaPos: mez(0.8, 1.3, lim((t - d.ini) / 0.16)), resplandor: 0.2, umbral: 1.1, vineta: 0.16, grano: 0.018 }) } };
};
