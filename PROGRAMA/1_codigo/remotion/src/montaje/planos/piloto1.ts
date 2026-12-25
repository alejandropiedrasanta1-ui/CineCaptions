// CineCaptions · By Cinema Productions
// montaje/planos/piloto1.ts — del plan (datos) a los planos: cada pieza del plan dice su `tipo` y sus textos con tiempos; el estilo entra por parámetro.
import { Armar, Contexto, Trozo } from '../Montaje';
import { Estilo } from './comunes';
import { E1 } from './estilo1';
import { conPasos } from '../transiciones';
import { gancho } from './gancho';
import { nombre } from './nombre';
import { brote } from './brote';
import { vertigo } from './vertigo';
import { estudio } from './estudio';
import { puente } from './puente';
import { balanza } from './balanza';
import { red } from './red';
import { impacto } from './impacto';
import { muro } from './muro';
import { cierre } from './cierre';

/* eslint-disable @typescript-eslint/no-explicit-any */
export const TIPOS: Record<string, (c: Contexto, e: Estilo, d: any) => Trozo | Promise<Trozo>> = { gancho, nombre, brote, vertigo, estudio, puente, balanza, red, impacto, muro, cierre };
export const armarCon = (e: Estilo): Armar => c => { const solo = c.plan.solo as string[] | undefined; return Promise.all((c.plan.planos as any[]).filter(p => TIPOS[p.tipo] && (!solo || solo.includes(p.tipo))).map(async p => conPasos(await TIPOS[p.tipo](c, e, p), p.ent, p.sal))); };
export const armarE1: Armar = armarCon(E1);
