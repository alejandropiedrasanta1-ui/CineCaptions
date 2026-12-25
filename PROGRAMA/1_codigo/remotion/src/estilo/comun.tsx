// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/estilo/comun.tsx — v6.14 «los motions de siempre, con el material de cada estilo»: lo que comparten la píldora, el título, la ruta, la
// lista, el concepto, el misterio, el avión y los gráficos de datos. Se dibujan con el taller de los motions del tema (tema/base.tsx): el estilo de
// captions decide si es un tubo de neón, un objeto con volumen, una pegatina recortada o una línea fina. `piel` la pone edicion_pro (motions_tema._piel_de).
import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { continueRender, delayRender, staticFile, useVideoConfig } from 'remotion';
import { clamp, F, Lienzo, Luz, luma, muelle, Piel, rr, sale, sobre, useC } from '../tema/base';
import { OBJETOS } from '../tema/objetos';

export const PIEL0: Piel = { c1: '#FF8A1F', c2: '#C2650F', tinta: '#FFFFFF', curva: 'suave', brillo: 0.4, borde: 0, acabado: 'volumen', gama: 'natural', grosor: 4, recorte: '' };

/* Dibujar solo un trozo del cuadro: Chrome tarda según lo grande que es el lienzo (con todo el cuadro entre 1,2 y 1,8 veces más que a su medida, sin contar abrir Chrome). motions_estilo.py
   manda `_vista` = [ancho y alto del cuadro entero, x, y del trozo] y luego el clip se pega en su sitio (motions_tema._al_cuadro). */
const Cuadro = createContext<{ W: number; H: number } | null>(null);
/** Como useVideoConfig, pero con el tamaño del cuadro ENTERO. */
export const useCuadro = () => { const v = useVideoConfig(), c = useContext(Cuadro); return c ? { ...v, width: c.W, height: c.H } : v; };
export const Vista: React.FC<{ v?: number[]; children: React.ReactNode }> = ({ v, children }) => {
  const c = useMemo(() => (v ? { W: v[0], H: v[1] } : null), [v]);
  return v ? <Cuadro.Provider value={c}><div style={{ position: 'absolute', left: -v[2], top: -v[3], width: v[0], height: v[1] }}>{children}</div></Cuadro.Provider> : <>{children}</>;
};

/** La piel completa, sus letras cargadas con nombre propio (en una tira hay clips de varios estilos) y con qué medir un texto. */
export const usarPiel = (piel?: Partial<Piel>) => {
  const P = useMemo<Piel>(() => ({ ...PIEL0, ...(piel || {}) }), [piel]);
  const n = useMemo(() => { const s = String(P.letra || '') + String(P.letra2 || ''); let h = 11; for (let k = 0; k < s.length; k += 97) h = (h * 31 + s.charCodeAt(k)) >>> 0; return 'es' + h.toString(36); }, [P.letra, P.letra2]);
  const [h] = useState(() => delayRender('letra del estilo')), [lista, ponerLista] = useState(false);
  useEffect(() => {
    const una = async (nom: string, d?: string) => {
      if ([...document.fonts].some(f => f.family === nom && f.status === 'loaded')) return;
      const f = new FontFace(nom, `url(${d && d.startsWith('data:') ? d : staticFile(d || 'fuentes/inter-700.ttf')})`); await f.load(); document.fonts.add(f);
    };
    Promise.all([una(n + 'A', P.letra), una(n + 'B', P.letra2 || P.letra)]).catch(() => undefined).then(() => { ponerLista(true); setTimeout(() => continueRender(h), 0); });
  }, [h, n, P.letra, P.letra2]);
  const mide = useMemo(() => {
    const c = typeof document === 'undefined' ? null : document.createElement('canvas').getContext('2d');
    return (txt: string, px: number, fina = false) => { if (!c) return txt.length * px * 0.58; c.font = `${fina ? 600 : 800} 100px '${n}${fina ? 'B' : 'A'}', 'Segoe UI'`; return (c.measureText(P.mayus ? txt.toUpperCase() : txt).width * px) / 100; };
  }, [n, P.mayus, lista]);
  const brinca = (q: number) => (P.curva === 'rebote' ? muelle(q, 13, 8) : P.curva === 'seca' ? muelle(q, 11, 13) : sale(q / 0.42));
  const css = `.${n} text[font-family*=TemaA]{font-family:'${n}A','Segoe UI'} .${n} text[font-family*=TemaB]{font-family:'${n}B','Segoe UI'}`;
  return { P, clase: n, css, mide, brinca, oscura: P.acabado === 'neon' || P.acabado === 'linea' };
};

/** Una imagen que se pinta dentro de un SVG: Remotion no la espera (la bandera faltaba en algún fotograma), así que se carga antes. */
export const usarImagen = (ruta: string) => {
  const [h] = useState(() => (ruta ? delayRender('imagen ' + ruta) : 0));
  useEffect(() => { if (!ruta) return; const i = new Image(), ya = () => continueRender(h); i.onload = ya; i.onerror = ya; i.src = staticFile(ruta); }, [h, ruta]);
};

/** De qué se hace la placa de cada estilo, su radio y el color de lo que va escrito encima. */
export const placaDe = (P: Piel) => ({
  m: P.acabado === 'neon' || P.acabado === 'linea' ? 'noche' : P.gama === 'ambar' ? 'crema' : P.gama === 'natural' ? 'papel' : 'blanco',
  r: P.acabado === 'neon' ? 0.5 : P.acabado === 'linea' ? 0.05 : P.acabado === 'contorno' ? 0.2 : 0.34,
  letra: P.acabado === 'neon' || P.acabado === 'linea' ? '#ffffff' : P.gama === 'ambar' ? '#3a2410' : '#15161a',
  // el color vivo del estilo sobre su placa: si no se lee (el lima sobre blanco), la tinta
  vivo: P.acabado === 'neon' || P.acabado === 'linea' ? P.c1 : luma(P.c1) > 0.62 ? (P.gama === 'ambar' ? '#8a5a14' : '#15161a') : P.c1,
});

/** Una placa con cuerpo: canto debajo, cara, brillo arriba. (x, y) esquina; `hunde` 0-1 la aprieta como un botón. */
export const Placa: React.FC<{ x: number; y: number; w: number; h: number; m?: string; hunde?: number; canto?: number; r?: number }> = ({ x, y, w, h, m, hunde = 0, canto = 9, r }) => {
  const { P } = useC(), q = placaDe(P), mat = m || q.m, rad = r ?? h * q.r, c = P.acabado === 'volumen' || P.acabado === 'contorno' ? canto : 0, yy = y + c * hunde * 0.85;
  if (w < 4) return null;
  return <g>{c > 0 && <F d={rr(x, y + c, w, h, rad)} m={mat} b="s" />}
    <F d={rr(x, yy, w, h, rad)} m={mat} b="v" k={P.acabado === 'neon' || P.acabado === 'linea' ? 'a' : undefined} />
    {P.acabado === 'volumen' && w > h * 0.6 && <Luz d={rr(x + rad * 0.5, yy + h * 0.07, w - rad, h * 0.1, h * 0.05)} o={0.55} />}
    {P.acabado === 'neon' && <F d={rr(x + 7, yy + 7, w - 14, h - 14, Math.max(2, rad - 7))} m={mat} b="v" sin o={0.9} />}</g>;
};

/** Un objeto de la biblioteca del tema en un cuadro de `lado` px con el centro en (cx, cy). */
export const Cosa: React.FC<{ o: string; P: Piel; cx: number; cy: number; lado: number; g: number; k?: number; v?: any; uid?: string; style?: React.CSSProperties }> = ({ o, P, cx, cy, lado, g, k = 1, v = {}, uid = '', style }) => {
  const C = OBJETOS[o]; if (!C) return null;
  return <div style={{ position: 'absolute', left: cx - lado / 2, top: cy - lado / 2, width: lado, height: lado, ...style }}><Lienzo P={P} lado={lado} uid={'e' + o + uid}><C g={g} k={k} v={v} /></Lienzo></div>;
};

export const conMiles = (v: number, dec = 0, sep = ',') => { const [a, b] = Math.abs(v).toFixed(dec).split('.'); return a.replace(/\B(?=(\d{3})+$)/g, sep) + (b ? '.' + b : ''); };
export const quieta = (g: number, a = 2.4, w = 1.7) => Math.sin(g * w) * a * clamp(g / 0.6);          // (el detalle vivo de lo que ya se quedó)
export { sobre };
