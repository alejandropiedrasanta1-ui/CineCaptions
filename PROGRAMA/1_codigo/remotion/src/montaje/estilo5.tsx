// CineCaptions · By Cinema Productions
// montaje/estilo5.tsx — el montaje PRO del Estilo 5: del plan (datos: tipo, inicio, fin, golpes y textos) a sus tomas.
import React from 'react';
import { Composition } from 'remotion';
import { Armar, crearMontaje, MontajeProps, Trozo } from './Montaje';
import { letrero, pregunta } from './estilo5_tomas';
import { balanza, casco, cierre, expande, habla, puente, torre, vuelo } from './estilo5_conceptos';

/* eslint-disable @typescript-eslint/no-explicit-any */
const TIPOS: Record<string, (c: any, d: any) => Trozo | Promise<Trozo>> = { pregunta, letrero, casco, habla, vuelo, puente, balanza, expande, torre, cierre };
export const armarE5: Armar = (c) => { const quiero = (c.plan as any).solo as string[] | undefined;
  return Promise.all((c.plan.planos as any[]).filter(p => TIPOS[p.tipo] && (!quiero || quiero.includes(p.tipo))).map(p => TIPOS[p.tipo](c, { ...p, panel: (t: number) => { const m = (c.plan as any).panel; return m[Math.min(m.length - 1, Math.max(0, Math.round(c.src(t) * c.medios.fps)))] || m[0]; } }))); };
export const Estilo5 = crearMontaje(armarE5);
export const FUENTES5: [string, string][] = [['Mont', 'fuentes/Montserrat-Black.ttf'], ['SerifI', 'fuentes/DMSerifText-Italic.ttf']];
export const ComposicionE5: React.FC = () => <Composition id="Estilo5" component={Estilo5 as any} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{ plan: { planos: [] }, medios: { persona: 'fp', fondo: 'ff', fps: 30, total: 760, tramos: [{ t0: 0, t1: 99, src: 0 }] }, fuentes: FUENTES5 } as any}
  calculateMetadata={({ props }: any) => ({ width: props.w || 1080, height: props.h || 1920, durationInFrames: props.muestras ? props.muestras.length : Math.round((props.dura || 1) * 30) })} />;
export type { MontajeProps };
