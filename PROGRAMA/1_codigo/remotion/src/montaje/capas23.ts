// CineCaptions · By Cinema Productions
// montaje/capas23.ts — Estilos 2 y 3 por CAPAS (para el proyecto editable): cada objeto lleva su pista (2 fondos · 3 palabras detrás · 4 persona · 5 motions · 6 textos)
// y el plan pide qué se graba:  plan.capa = n → la suma hasta la pista n, sin acabado (el grano sí va, en cada capa); capa 7 = el cuadro final;  plan.solo = n + plan.gris → solo esa pista sobre un gris liso (de ahí sale su alfa).
// Con las sumas S2…S6 y el vídeo final, `separa.py` calcula capas de alfa recto cuya suma ES el vídeo. Se hace con las «layers» de three.js: las sombras y la luz siguen siendo las de verdad.
import * as THREE from 'three';
import { Contexto, Trozo } from './Montaje';
import { Post } from './motor';

export type Tabla = [THREE.Object3D | undefined, number][];
// lo que no está en la tabla va a `defecto`; las luces y lo que solo echa sombra (userData.siempre) están en todas
export const capas = (escena: THREE.Scene, defecto: number, tabla: Tabla) => {
  escena.traverse(o => { o.layers.set((o as THREE.Light).isLight || o.userData.siempre ? 0 : defecto); });
  tabla.forEach(([o, n]) => o?.traverse(q => { if (!(q as THREE.Light).isLight) q.layers.set(n); }));
};
const LIMPIO: Partial<Post> = { vineta: 0, grano: 0, croma: 0, brillo: 1, destello: 0, negro: 0, fuga: 0, sat: 1, contraste: 1, tinte: '#ffffff' };
export const porCapas = (c: Contexto, z: Trozo): Trozo => {
  const { capa, solo, gris } = c.plan as { capa?: number; solo?: number; gris?: number }, p = z.plano; let m = ~0;
  if (solo) m = 1 | (1 << solo); else if (capa) { m = 1; for (let i = 2; i <= capa; i++) m |= 1 << i; }
  const antes = p.escena.onBeforeRender; p.escena.onBeforeRender = (...a) => { a[2].layers.mask = m; antes?.apply(p.escena, a); };
  if (solo) { p.escena.background = new THREE.Color().setRGB(gris || 0, gris || 0, gris || 0); p.post = () => ({ ...LIMPIO, resplandor: 0 }); } else if (capa && capa < 7) { const q = p.post; p.post = t => { const v = q?.(t) || {}; return { ...v, ...LIMPIO, grano: v.grano ?? 0 }; }; }
  // plan.vuelca: la cámara de cada cuadro, para poner el vídeo original (V1) con su zoom editable
  if (c.plan.vuelca) { const r: number[][] = []; for (let f = Math.ceil(z.ini * c.fps - 1e-6); f < z.fin * c.fps - 1e-6; f++) { const t = f / c.fps; p.cuadro?.(t); const k = p.cam(t); r.push([f, +k.cx.toFixed(2), +k.cy.toFixed(2), +k.s.toFixed(4)]); } console.log('CAM ' + JSON.stringify(r)); }
  return z;
};
