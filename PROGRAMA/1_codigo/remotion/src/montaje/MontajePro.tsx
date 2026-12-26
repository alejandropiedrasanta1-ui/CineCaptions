// CineCaptions · By Cinema Productions
// montaje/MontajePro.tsx — la composición del montaje automático: recibe el plan de 1_codigo/montaje_pro.py (estilo y planos como datos) y pinta cada plano.
import React from 'react';
import { Composition } from 'remotion';
import { cargarFuentes, Armar, Contexto, crearMontaje, MontajeProps, Trozo } from './Montaje';
import { horizontal } from './motor';
export { ponerCuadro } from './motor';
import { ESTILOS, FUENTES_DE, FUENTES_MONTAJE } from './estilos';
import { conPasos } from './transiciones';
import { Estilo, ponerVista, PROF, REAL, TALLA } from './planos/comunes';
import { tapaPorProf, UsoProf } from './profundidad';
import { tono } from './estilos';
import * as THREE from 'three';
import { TIPOS } from './planos/piloto1';
import { cifra, estampa, limpio, objeto } from './planos/genericos';
import { PLANOS2 } from './pro2';
import { PLANOS3 } from './pro3';
import { PLANOS4 } from './pro4';
import { PLANOS5 } from './pro5';
import { PLANOS6 } from './pro6';
import { PLANOS7 } from './pro7';
import { PLANOS8 } from './pro8';
import { PLANOS9 } from './pro9';

/* eslint-disable @typescript-eslint/no-explicit-any */
export type Hacer = (c: Contexto, e: Estilo, d: any) => Trozo | Promise<Trozo>;
export const TIPOS_PRO: Record<string, Hacer> = { ...TIPOS, limpio, objeto, cifra, estampa };
const PROPIOS: Record<number, () => Record<string, Hacer>> = { 2: () => PLANOS2, 3: () => PLANOS3, 4: () => PLANOS4, 5: () => PLANOS5, 6: () => PLANOS6, 7: () => PLANOS7, 8: () => PLANOS8, 9: () => PLANOS9 };
// el campo `prof` de un plano: {uso: 'desenfoque' | 'luz' | 'camara' | 'entre', fuerza?, distancia?}; 'entre' = las palabras de detrás quedan tras lo que esté más cerca
const conProfundidad = (c: Contexto, p: any, tr: Trozo): Trozo => {
  const fo = PROF.fondo; PROF.uso = ''; PROF.fondo = null; if (!fo) return tr;
  const { uso, fuerza = 0.6, distancia = 0.31 } = p.prof, act = tr.plano.act; fo.usa(null);
  if (uso === 'entre') tr.plano.escena.traverse(o => { const m = o as THREE.Mesh; if (m.renderOrder < 100 && (m.material as THREE.ShaderMaterial)?.uniforms?.brasa) tapaPorProf(m, fo, c.tex.prof!, distancia); });
  tr.plano.act = t => { act?.(t); fo.enfoca(c.medios.prof_persona?.[c.cuadro!(t)]); if (uso !== 'entre') fo.usa(uso as UsoProf, fuerza, uso === 'camara' ? -Math.cos((Math.PI * (t - tr.ini)) / (tr.fin - tr.ini)) : 0); };
  return tr;
};
// el campo `vista` ('cerca' | 'noche' | 'dia') vale para cualquier plano que use aCabeza o escenaReal: se pone mientras se arma y mientras se pinta
const conVista = (p: any, tr: Trozo): Trozo => {
  if (!p.vista) return tr; const { cam, act } = tr.plano, con = <T,>(f: () => T): T => { ponerVista(p.vista); try { return f(); } finally { ponerVista(); } };
  tr.plano.cam = t => con(() => cam(t)); if (act) tr.plano.act = t => con(() => act(t)); return tr;
};
export const armarPro: Armar = async c => {
  const e = ESTILOS[Number(c.plan.estilo) || 1] || ESTILOS[1], solo = c.plan.solo as number[] | undefined, out: Trozo[] = [];
  if (typeof FontFace !== 'undefined' && FUENTES_DE[e.n || 1]) await cargarFuentes(FUENTES_DE[e.n || 1]);
  TALLA.cab = Number(c.plan.cabeza) || 0.1104; TALLA.base = horizontal() ? 0.205 : 0.1104;      // (en horizontal la cabeza ocupa más del alto)
  if ((e.n || 1) !== 1 && e.mundo) {      // el mundo real, hacia la base del estilo (un paso, no un baño)
    const b = new THREE.Color(tono(e.mundo, '#5B2AB0')).convertLinearToSRGB(), m = Math.max(b.r, b.g, b.b), k = 0.22; REAL.canal.set(1.02 - k + k * b.r / m, 0.98 - k + k * b.g / m, 1.0 - k + k * b.b / m); REAL.tinteS.setRGB(b.r * 0.10, b.g * 0.10, b.b * 0.10); REAL.saturacion = e.n === 7 ? 0 : 0.62 + 0.24 * (e.mundo as { viveza?: number }).viveza!;
    REAL.persona = e.n === 7 ? { saturacion: 0.0, contraste: 0.75 } : { saturacion: e.n === 6 || e.n === 9 ? 0.86 : 0.98, contraste: 0.42 };
  }
  for (const [i, p] of (c.plan.planos as any[]).entries()) { if (solo && !solo.includes(i)) continue; const f = PROPIOS[e.n || 1]?.()[p.tipo] || TIPOS_PRO[p.tipo]; if (!f) throw new Error('plano desconocido: ' + p.tipo); PROF.uso = p.prof?.uso || ''; PROF.acento = e.colores.acento; ponerVista(p.vista); const hecho = conVista(p, conProfundidad(c, p, await f(c, e, p))); ponerVista(); const tr = conPasos(hecho, p.ent, p.sal); tr.n = i; out.push(tr); }
  return out;
};
export const MontajePro = crearMontaje(armarPro);
export const ComposicionMontaje: React.FC = () => (
  <Composition id="Montaje" component={MontajePro as React.FC<any>} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{ fuentes: FUENTES_MONTAJE } as any}
    calculateMetadata={({ props }) => { const q = props as unknown as MontajeProps & { dur?: number; escala?: number }, u = 1080 / Math.min(q.medios?.ancho || 1080, q.medios?.alto || 1920), k = q.escala || 1, n = q.capas ? q.capas.length : 1, fps = (q.medios as any)?.salida_fps || 30;
      return { fps, durationInFrames: Math.max(1, q.muestras ? q.muestras.length : Math.round((q.dur || 1) * fps)), width: Math.round(((q.medios?.ancho || 1080) / 2) * k * u) * 2 * n, height: Math.round(((q.medios?.alto || 1920) / 2) * k * u) * 2 }; }} />
);
