// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/Hueco.tsx — v6.13 «Motions completo»: la tarjeta cabe en el hueco que deja el titular. Con un titular de 3-4 líneas (o en
// horizontal, donde hay menos alto) el texto pisaba la parte de arriba de la tarjeta de ruta y de otras. Aquí se calcula hasta dónde baja el titular
// y, SOLO si la tarjeta no cabe debajo, se baja un poco y se encoge lo justo; si cabe, no se toca nada (sale idéntica).
import React, { useEffect, useState } from 'react';
import { AbsoluteFill, continueRender, delayRender, useVideoConfig } from 'remotion';
import { FAMILIA, cargarFuentes } from './comun';
import type { PalabraR } from './Reel';

export type TitularH = { ini: number; fin: number; titular?: { t: number; texto: string; clave?: boolean; estilo?: PalabraR['estilo'] }[]; arriba?: string };

// lo que ocupa cada tarjeta por encima y por debajo de su centro (cy), en unidades U: medido en los fotogramas, con sus adornos
const ALTO: Record<string, [number, number]> = {
  ruta: [500, 500], orbita: [410, 520], conectores: [256, 226], contador: [288, 280], versiones: [240, 216],
  rec: [374, 445], reloj: [376, 385], archivos: [212, 372], buscar: [137, 268], cortar: [218, 212], largo: [318, 320], movil: [410, 394], chat: [428, 375],
  abc: [242, 388], ideas: [373, 383], fecha: [341, 347], lugar: [315, 317], entrada: [239, 206], personas: [361, 252], musica: [326, 193], premio: [319, 234],
  compartir: [366, 250], aviso: [331, 145], lista: [282, 285], buscador: [296, 270], post: [386, 436], encuesta: [256, 261], carga: [183, 165],
  nota: [342, 346], antesdespues: [345, 345], cuenta: [154, 127], grafica: [311, 304], golpe: [337, 152],
};
const AIRE = 28;                                                            // entre el titular y la tarjeta
const ACERCA = 1.12;                                                        // lo que se acerca la cámara cuando la misma tarjeta sigue (Vida)

/** true cuando las fuentes ya están (el render espera): hasta entonces las medidas saldrían de otra letra. */
export const useMedidas = () => {
  const [h] = useState(() => delayRender('medidas del titular'));
  const [listas, poner] = useState(false);
  useEffect(() => {
    let vivo = true;
    cargarFuentes().catch(() => undefined).then(() => { if (vivo) poner(true); });
    return () => { vivo = false; };
  }, []);
  useEffect(() => { if (listas) continueRender(h); }, [listas, h]);
  return listas;
};

/** El tamaño de letra del titular (lo usa RTitular; aquí hace falta para saber cuánto ocupa). */
export const tamTitular = (palabras: { texto: string }[], ancho: number, U: number) => {
  const largo = palabras.reduce((n, p) => n + p.texto.length + 1, 0);
  return Math.max(92, Math.min(132, (ancho / U) * 2.6 / Math.max(10, largo))) * U;
};

let lienzo: CanvasRenderingContext2D | null = null;
const anchoDe = (texto: string, letra: string, espacio: number) => {
  lienzo = lienzo || document.createElement('canvas').getContext('2d');
  if (!lienzo) return texto.length * 60;
  lienzo.font = letra;
  return lienzo.measureText(texto).width + texto.length * espacio;
};

/** Lo que baja el titular desde su `top`, con las MISMAS reglas que RTitular: píldora de arriba, palabras que saltan de línea y su interlineado. */
export const altoTitular = (e: TitularH, ancho: number, U: number) => {
  const ps = e.titular || [];
  const pildora = e.arriba ? (60 * 1.21 + 2 * 18 + 2 * 3 + 26) * U : 0;
  if (!ps.length) return pildora;
  const tam = tamTitular(ps, ancho, U), hueco = ancho - 140 * U;
  const lineas: number[] = [0];
  let x = 0;
  for (const p of ps) {
    const estilo = p.estilo || (p.clave ? 'clave' : undefined);
    const w = tam * 0.26 + (estilo === 'clave' ? anchoDe(p.texto, `italic 400 ${tam * 1.1}px ${FAMILIA.display}`, 0)
      : anchoDe(p.texto, `${estilo === 'gris' ? 600 : 800} ${tam}px ${FAMILIA.inter}`, -0.03 * tam) + (estilo === 'pildora' ? tam * 0.44 + 6 * U : 0));
    if (x > 0 && x + w > hueco) { lineas.push(0); x = 0; }
    x += w;
    const alto = estilo === 'clave' ? tam * 1.23 : estilo === 'pildora' ? tam * 1.1 + 10 * U : tam * 1.1;
    lineas[lineas.length - 1] = Math.max(lineas[lineas.length - 1], alto);
  }
  return pildora + lineas.reduce((a, b) => a + b, 0) + 4 * U * (lineas.length - 1);
};

/** Mete la tarjeta en el hueco. `tipo` = su nombre en ALTO; `cy` = su centro; `titulares` = los que se ven mientras dura (del tramo ini–fin). */
export const EnSuHueco: React.FC<{ tipo: string; cy: number; ini: number; fin: number; empuje?: number; titulares: TitularH[]; top: number; children: React.ReactNode }> =
({ tipo, cy, ini, fin, empuje, titulares, top, children }) => {
  const { width: W, height: H } = useVideoConfig();
  const alto = ALTO[tipo];
  if (!alto) return <>{children}</>;
  const U = Math.min(W, H) / 1080;
  const mios = titulares.filter(e => e.ini < fin - 0.05 && e.fin > ini + 0.05 && ((e.titular && e.titular.length) || e.arriba));
  let techo = mios.length ? top + AIRE * U + Math.max(...mios.map(e => altoTitular(e, W, U))) : 0;
  const y0 = cy - alto[0] * U, y1 = cy + alto[1] * U;
  let suelo = H > W ? Math.max(y1, H * 0.86) : H - 30 * U;
  if (typeof empuje === 'number') {                                         // la cámara se acerca al centro: el hueco, visto ya de cerca
    techo = H / 2 + (techo - H / 2) / ACERCA;
    suelo = Math.min(suelo, H / 2 + (H - H / 2) / ACERCA);
  }
  if (y0 >= techo && y1 <= suelo) return <>{children}</>;
  const s = Math.max(0.45, Math.min(1, (suelo - techo) / (y1 - y0)));
  const y = Math.min(Math.max(y0, techo), suelo - (y1 - y0) * s);
  return <AbsoluteFill style={{ transform: `translateY(${(y - y0).toFixed(1)}px) scale(${s.toFixed(4)})`, transformOrigin: `50% ${y0.toFixed(1)}px` }}>{children}</AbsoluteFill>;
};
