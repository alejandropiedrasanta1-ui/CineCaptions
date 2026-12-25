// CineCaptions · By Cinema Productions
// montaje/estilo4.tsx — el montaje PRO del Estilo 4: un único espacio con todas las salas en fila y UNA cámara que las recorre (sin cortes ni destellos).
import React from 'react';
import * as THREE from 'three';
import { Composition } from 'remotion';
import { Armar, Contexto, crearMontaje, Trozo } from './Montaje';
import { Cam, Estudio, G, Plano, VH, U } from './motor';
import { entorno } from './modelos';
import { eseExpo, lim, mez } from './curvas';
import { C4, PASO, SALAS, Sala } from './estilo4_salas';

/* eslint-disable @typescript-eslint/no-explicit-any */
const VIAJE = 0.30;                                                             // lo que dura el paso de una sala a la siguiente (repartido a los dos lados del corte)
export const armarE4: Armar = (c: Contexto) => {
  const escena = new THREE.Scene(); const fondo = new THREE.Color(C4.grafito); escena.background = fondo;
  escena.environment = entorno(c.r, { fondo: '#d8dcdf', suelo: '#6d7276', cajas: [{ dir: [-0.8, 0.8, 0.6], tam: [6, 8], color: '#ffffff', k: 3 }, { dir: [1, 0.35, 0.2], tam: [2, 9], color: '#ffffff', k: 2 }] });
  const luces = new Estudio({ dir: [-0.62, 1.0, 0.85], tam: 0.26, llave: 0.72, color: '#fffaf2', cielo: 0.46, arriba: '#f2f6ff', abajo: '#cfd4d8', centro: [0, 0, 0], radio: 1.35, mapa: 2048 }); escena.add(luces.grupo);
  const quiero = (c.plan as any).solo as string[] | undefined, S: Sala[] = (c.plan as any).planos.map((p: any) => (quiero && !quiero.includes(p.tipo) ? null : SALAS[p.tipo](c, p as never)));
  S.forEach((s, i) => { if (s) { s.g.position.x = i * PASO; escena.add(s.g); } }); const P = (c.plan as any).planos as any[];
  const cual = (t: number) => { let i = 0; while (i < P.length - 1 && t >= P[i].fin) i++; return i; };
  const mezCam = (a: Cam, b: Cam, k: number): Cam => ({ cx: mez(a.cx, b.cx, k), cy: mez(a.cy, b.cy, k), s: mez(a.s, b.s, k), yaw: mez(a.yaw || 0, b.yaw || 0, k), pitch: mez(a.pitch || 0, b.pitch || 0, k), giro: mez(a.giro || 0, b.giro || 0, k) });
  const camS = (i: number, t: number): Cam => { const q = S[i] || S.find(x => x)!, a = q.cam(Math.min(q.fin + 0.2, Math.max(q.ini - 0.2, t))); return { ...a, cx: a.cx + i * PASO * 1000 }; };
  const pos = (t: number) => { const i = cual(t); for (const j of [i, i + 1]) if (j > 0 && j < P.length && S[j] && S[j - 1]) { const u = (t - P[j].ini) / VIAJE + 0.5; if (u > 0 && u < 1) return { i: j - 1, k: eseExpo(u, 4) }; } return { i, k: 0 }; };
  const cam = (t: number) => { const { i, k } = pos(t); return k > 0 ? mezCam(camS(i, t), camS(i + 1, t), k) : camS(i, t); };
  const post = (t: number) => { const { i, k } = pos(t), b = { resplandor: 0.42, umbral: 0.98, vineta: 0.30, grano: 0.010, croma: 0 }, q = (n: number) => ({ ...b, ...(S[n]?.post?.(t) || {}) }) as Record<string, number>; if (!k) return q(i); const x = q(i), y = q(i + 1), r: Record<string, number> = {}; for (const z in x) r[z] = mez(x[z], y[z] ?? x[z], k); return r; };
  const plano: Plano = { escena, cam, luces, apertura: 0.018, foco: t => { const { i, k } = pos(t); return mez(S[i]?.foco?.(t) ?? 0.05, S[i + 1]?.foco?.(t) ?? 0.05, k); }, obturador: 0.55, post,
    act: t => { const { i, k } = pos(t); S.forEach((s, n) => { if (!s) return; const v = n === i || (k > 0 && n === i + 1); s.g.visible = v; if (v) s.act(t); }); const a = S[i] || S.find(x => x)!, b = k > 0 ? S[i + 1] : a; fondo.set(a.fondo).lerp(new THREE.Color(b.fondo), k); const x = cam(t); luces.o.centro = [(x.cx - 540) / U, 0.05, 0]; luces.llave.intensity = mez(a.luz?.llave ?? 0.72, b.luz?.llave ?? 0.72, k) * Math.PI; luces.o.cielo = mez(a.luz?.cielo ?? 0.46, b.luz?.cielo ?? 0.46, k); } };
  // en el paso de una sala a otra todo corre: más tomas para que el barrido salga continuo
  Object.defineProperty(plano, 'tomas', { get: () => { const t = G.t.value + 1 / 30; return P.some((p, j) => j > 0 && Math.abs(t - p.ini) < VIAJE / 2 + 0.05) ? 84 : 24; } });
  void VH; void lim; const t: Trozo = { ini: 0, fin: 1e6, plano }; return [t];
};
export const Estilo4 = crearMontaje(armarE4);
export const ComposicionE4: React.FC = () => <Composition id="Estilo4" component={Estilo4 as any} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{ plan: { planos: [] }, medios: { persona: 'fp', fondo: 'ff', fps: 30, total: 760, tramos: [{ t0: 0, t1: 99, src: 0 }] }, fuentes: [] } as any}
  calculateMetadata={({ props }: any) => ({ width: props.w || 1080, height: props.h || 1920, durationInFrames: props.muestras ? props.muestras.length : Math.round((props.dura || 1) * 30) })} />;
