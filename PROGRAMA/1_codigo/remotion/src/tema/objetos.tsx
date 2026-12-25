// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/objetos.tsx — «Motions del tema»: toda la biblioteca por su nombre (los mismos de motions_tema.OBJETOS).
import type { Obj } from './base';
import { INMOBILIARIA } from './inmobiliaria';
import { COMIDA } from './comida';
import { FINANZAS, NEGOCIOS } from './negocios';
import { AMBIENTE } from './ambiente';
import { CONSTRUCCION, FAMILIA } from './hogar';
import { FITNESS, VIAJES } from './fitness';
import { BELLEZA, BODAS } from './bodas';
import { COCHES, SALUD } from './salud';
import { MARKETING, TECNOLOGIA } from './marketing';
import { EDUCACION } from './educacion';
import { LEGAL } from './legal';
import { ESPIRITU, MASCOTAS } from './mascotas';
import { MUSICA, NOTICIAS } from './musica';
import { AGRO, FUTBOL } from './campo';
import { GRANDES } from './grandes';

export const OBJETOS: Record<string, Obj> = { ...INMOBILIARIA, ...COMIDA, ...NEGOCIOS, ...FINANZAS, ...MARKETING, ...TECNOLOGIA, ...SALUD, ...COCHES, ...BODAS, ...BELLEZA, ...FITNESS, ...VIAJES, ...AMBIENTE, ...EDUCACION, ...LEGAL, ...FAMILIA, ...CONSTRUCCION, ...MASCOTAS, ...ESPIRITU, ...MUSICA, ...NOTICIAS, ...FUTBOL, ...AGRO, ...GRANDES };
