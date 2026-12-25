// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/ObjetoTema.tsx — «Motions del tema»: UN objeto de la biblioteca para ponerlo en cualquier composición (un plano entero, detrás
// de la persona…). Nítido a cualquier tamaño (es vectorial); el trazo se afina solo cuando es grande.
import React, { useMemo } from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { Datos, golpe, Lienzo, Piel, sembrar } from './base';
import { OBJETOS } from './objetos';

/** Las pieles de los nueve estilos sin su letra (la letra: `letra`, el nombre de una familia ya cargada). Las mismas de motions_tema.ACABADOS. */
export const PIELES: Record<string, Piel> = Object.fromEntries(([
  ['Kinetic', '#C8FF1E', '#FF3FC0', 'rebote', 'neon', 'natural', 4.5, ''], ['Referencia', '#FF8A1F', '#C2650F', 'suave', 'volumen', 'natural', 0, ''], ['VIRAL', '#FFFFFF', '#BFC4CC', 'seca', 'contorno', 'tinta', 5, 'blanco'],
  ['Tema4', '#E1FF4D', '#A9C400', 'rebote', 'volumen', 'duo', 0, ''], ['Tema5', '#F0523D', '#B53222', 'seca', 'contorno', 'natural', 4, 'blanco'], ['Tema6', '#DDF08A', '#AFC45A', 'suave', 'linea', 'natural', 3.2, ''],
  ['Tema7', '#E2061F', '#9E0415', 'seca', 'contorno', 'rojo', 6, 'negro'], ['Tema8', '#E9A93C', '#A87420', 'suave', 'volumen', 'ambar', 0, ''], ['Tema9', '#FFFFFF', '#D9DCE3', 'suave', 'volumen', 'porcelana', 0, ''],
] as [string, string, string, Piel['curva'], Piel['acabado'], Piel['gama'], number, string][]).map(([k, c1, c2, curva, acabado, gama, grosor, recorte]) => [k, { c1, c2, tinta: '#FFFFFF', curva, brillo: 0.5, borde: 0, acabado, gama, grosor, recorte }]));

export type ObjetoTemaProps = {
  objeto: string;                       // «puente», «balanza», «eco»… (los de OBJETOS)
  lado: number;                         // px del cuadro (cuadrado); el puente se dibuja 1,5 veces más ancho, centrado
  progreso?: number;                    // 0–1: armarse y dar el golpe (0,45 = el golpe). Con él, el objeto no usa el reloj
  golpe?: number;                       // o bien: el segundo de la composición (o de la <Sequence>) en que aterriza; sigue vivo después
  segundos?: number;                    // lo que dura `progreso` de 0 a 1 (2,7 s)
  k?: number;                           // cuánto hace lo suyo (0 = apagado / a medio hacer, 1 = del todo)
  estilo?: string; piel?: Partial<Piel>; colores?: [string, string]; letra?: string; letra2?: string; mayus?: boolean;
  textos?: Datos; semilla?: number; id?: string; style?: React.CSSProperties;
};
export const ObjetoTema: React.FC<ObjetoTemaProps> = ({ objeto, lado, progreso, golpe = 0.4, segundos = 2.7, k = 1, estilo = 'Kinetic', piel, colores, letra, letra2, mayus, textos, semilla = 0, id = '', style }) => {
  const f = useCurrentFrame(), { fps } = useVideoConfig(), g = progreso !== undefined ? (progreso - 0.45) * segundos : f / fps - golpe, C = OBJETOS[objeto], a = colores?.[0], b = colores?.[1];
  const P = useMemo<Piel>(() => ({ ...(PIELES[estilo] || PIELES.Kinetic), mayus: mayus ?? estilo === 'Kinetic', ...(a && b ? { c1: a, c2: b } : {}), ...(piel || {}) }), [estilo, piel, a, b, mayus]);
  if (!C) throw new Error('ObjetoTema: no existe «' + objeto + '»');
  sembrar(semilla);
  const cl = 'ot' + (id || objeto) + String(semilla);
  return <div className={cl} style={{ position: 'relative', width: lado, height: lado, ...style }}>
    {letra && <style>{`.${cl} text[font-family*=TemaA]{font-family:${letra}} .${cl} text[font-family*=TemaB]{font-family:${letra2 || letra}}`}</style>}
    <Lienzo P={P} lado={lado} uid={cl}><C g={g} k={k} v={textos || {}} /></Lienzo></div>;
};
