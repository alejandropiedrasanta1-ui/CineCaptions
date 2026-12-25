// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/MotionTema.tsx — v6.14 «Motions del tema»: un objeto que ACTÚA lo que se dice (la casa que se construye, el corazón que late…),
// con las letras, los colores y la curva del estilo de captions. motions_tema.py elige el objeto, la forma de usarlo, dónde va (`zona`, px) y en qué segundo
// aterriza (`golpes`, s desde el principio del clip). Nada se pinta fuera de `zona`: así no tapa una cara ni el caption.
//   palabra        el objeto, junto a la palabra clave            cifra        con su número contando             cuenta   tantas copias como se dicen («tres recámaras»)
//   antes_despues  una cortina lo pasa de apagado a vivo          comparacion  A contra B: gana la segunda        pasos    1-2-3, cada uno con su palabra
//   recorrido      viaja de un sitio a otro                       crecimiento  pequeño → mediano → grande         remate   grande, con rayos y una llamada
import React, { useEffect, useMemo, useState } from 'react';
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { clamp, Datos, filtroDe, golpe, io, Lienzo, muelle, Piel, rgba, sale, sobre, tiembla } from './base';
import { FORMAS, SIN_CORTINA } from './formas';
import { OBJETOS } from './objetos';

type Parte = { objeto: string; v?: Datos; rotulo?: string };
export type MotionTemaProps = {
  objeto?: string; forma?: string; piel?: Partial<Piel>; golpes?: number[]; zona?: number[]; v?: Datos; partes?: Parte[]; n?: number; sale?: number; energia?: number;
  cifra?: { de?: number; a: number; pre?: string; pos?: string; miles?: string; dec?: number; unidad?: string }; rotulo?: string; kk?: number;
  texto?: string; texto2?: string; desde?: number[]; otros?: string[];        // las de formas.tsx
};

const PIEL: Piel = { c1: '#FF8A1F', c2: '#C2650F', tinta: '#FFFFFF', curva: 'suave', brillo: 0.4, borde: 0, acabado: 'volumen', gama: 'natural', grosor: 4, recorte: '' };

/** La letra del estilo, con su nombre propio (en una tira hay clips de varias letras a la vez). */
const useLetra = (a?: string, b?: string) => {
  const nombre = useMemo(() => { const s = String(a || '') + String(b || ''); let h = 7; for (let k = 0; k < s.length; k += 97) h = (h * 31 + s.charCodeAt(k)) >>> 0; return `T${h}_${s.length}`; }, [a, b]);
  const [h] = useState(() => delayRender('letra del estilo'));
  useEffect(() => {
    const una = async (n: string, d?: string) => { if ([...document.fonts].some(f => f.family === n)) return; const f = new FontFace(n, `url(${d && d.startsWith('data:') ? d : staticFile(d || 'fuentes/inter-700.ttf')})`); await f.load(); document.fonts.add(f); };
    Promise.all([una(nombre + 'A', a), una(nombre + 'B', b || a)]).then(() => continueRender(h)).catch(() => continueRender(h));
  }, [h, nombre, a, b]);
  return nombre;
};
const cuenta = (c: NonNullable<MotionTemaProps['cifra']>, q: number) => {
  const v = (c.de || 0) + (c.a - (c.de || 0)) * q, dec = c.dec || 0, [e, d] = Math.abs(v).toFixed(dec).split('.');
  return `${c.pre || ''}${c.miles ? e.replace(/\B(?=(\d{3})+$)/g, c.miles) : e}${d ? (c.miles === '.' ? ',' : '.') + d : ''}${c.pos || ''}`;
};

export const MotionTema: React.FC<MotionTemaProps> = ({ objeto = 'casa', forma = 'palabra', piel, golpes = [0.4], zona, v = {}, partes = [], n = 1, sale: fin = 0.24, energia = 0.7, cifra, rotulo, kk = 1, texto = '', texto2 = '', desde, otros = [] }) => {
  const P = useMemo<Piel>(() => ({ ...PIEL, ...(piel || {}) }), [piel]), letra = useLetra(P.letra, P.letra2);
  const f = useCurrentFrame(), { fps, width: W, height: H, durationInFrames } = useVideoConfig(), t = f / fps, dur = durationInFrames / fps;
  const [zx, zy, zw, zh] = zona || [W * 0.25, H * 0.55, W * 0.5, W * 0.5], g = (k: number) => t - (golpes[Math.min(k, golpes.length - 1)] ?? 0.4), u = Math.min(zw, zh) / 400;
  const s = clamp((t - (dur - fin)) / fin), sal = io(s), vida = 1 - s, viejo = P.acabado === 'contorno' || P.acabado === 'neon';
  const claro = '#ffffff', A = { fontFamily: `'${letra}A', 'Segoe UI', sans-serif`, lineHeight: 1, whiteSpace: 'nowrap' as const, textTransform: P.mayus ? ('uppercase' as const) : ('none' as const) };
  const brinca = (q: number) => (P.curva === 'rebote' ? muelle(q, 13, 8) : P.curva === 'seca' ? muelle(q, 11, 13) : sale(q / 0.42));

  /** El objeto `o` en un cuadro de lado `l` con su esquina en (x, y) de la zona. */
  const cosa = (o: string, x: number, y: number, l: number, gg: number, k = 1, vv: Datos = v, extra: React.CSSProperties = {}, id = '') => {
    const C = OBJETOS[o]; if (!C) return null;
    return <div key={o + x + id} style={{ position: 'absolute', left: x, top: y, width: l, height: l, ...extra }}><Lienzo P={P} lado={l} uid={`${o}${id}`}><C g={gg} k={k} v={vv} /></Lienzo></div>;
  };
  const sombraT = P.acabado === 'neon' ? `drop-shadow(0 0 ${2 * u}px #0a0412) drop-shadow(0 0 ${2 * u}px #0a0412) drop-shadow(0 0 ${12 * u}px ${rgba(P.c1, 0.6)})` : viejo ? filtroDe(P, u) : `drop-shadow(0 ${2 * u}px ${3 * u}px rgba(0,0,0,.5)) drop-shadow(0 ${7 * u}px ${16 * u}px rgba(0,0,0,.45))`;
  const vivo = P.c1 !== '#FFFFFF' ? P.c1 : claro;
  const Cifra: React.FC<{ x: number; y: number; w: number; h: number; gg: number; centro?: boolean }> = ({ x, y, w, h, gg, centro }) => {
    if (!cifra) return null;
    const q = 1 - Math.pow(1 - clamp((gg + 0.05) / 0.72), 3), txt = cuenta(cifra, q), final = cuenta(cifra, 1), an = P.mayus || P.letra === undefined ? 0.6 : 0.6, px = Math.min(h * (cifra.unidad ? 0.66 : 0.86), w / Math.max(2, final.length * an)), e = brinca(gg + 0.12), golpe = gg > 0.67 ? Math.exp(-9 * (gg - 0.67)) * 0.09 : 0;
    return <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: centro ? 'center' : 'flex-start', opacity: clamp((gg + 0.12) / 0.1), transform: `translateY(${(1 - e) * 40 * u}px) scale(${1 + golpe})`, transformOrigin: centro ? '50% 60%' : '0 60%', filter: sombraT }}>
      <div style={{ ...A, fontSize: px, color: P.acabado === 'contorno' && P.gama === 'tinta' ? '#ffffff' : vivo, letterSpacing: '-0.02em', fontVariantNumeric: 'tabular-nums' }}>{txt}</div>
      {cifra.unidad && <div style={{ ...A, fontFamily: `'${letra}B', 'Segoe UI', sans-serif`, fontSize: Math.min(px * 0.42, w / Math.max(3, cifra.unidad.length * 0.56)), color: claro, marginTop: px * 0.06 }}>{cifra.unidad}</div>}</div>;
  };
  const Chapa: React.FC<{ txt: string; x: number; y: number; h: number; max: number; gg: number }> = ({ txt, x, y, h, max, gg }) => {
    const px = Math.min(h * 0.56, max / Math.max(3, txt.length * 0.62)), e = brinca(gg); if (gg <= 0 || !txt) return null;
    return <div style={{ position: 'absolute', left: x, top: y, height: h, transform: `translate(-50%, 0) scale(${e})`, display: 'flex', alignItems: 'center', padding: `0 ${h * 0.42}px`, borderRadius: P.curva === 'seca' ? h * 0.14 : h, background: P.acabado === 'neon' ? '#120818' : P.acabado === 'linea' ? 'rgba(22,21,19,.88)' : P.c1, border: P.acabado === 'neon' || P.acabado === 'linea' ? `${Math.max(2, h * 0.05)}px solid ${P.c1}` : 'none', filter: sombraT }}>
      <span style={{ ...A, fontSize: px, color: P.acabado === 'neon' || P.acabado === 'linea' ? '#fff' : sobre(P.c1) }}>{txt}</span></div>;
  };

  let dentro: React.ReactNode = null;
  const L0 = Math.min(zw, zh), x0 = (zw - L0) / 2, y0 = (zh - L0) / 2;
  if (forma === 'cifra' && cifra) {
    const ancha = zw > zh * 1.35, l = ancha ? zh : Math.min(zw, zh * 0.74);
    dentro = ancha ? <>{cosa(objeto, 0, 0, l, g(0), 1)}<Cifra x={l * 0.98} y={0} w={zw - l * 0.98} h={zh} gg={g(0)} /></> : <>{cosa(objeto, (zw - l) / 2, 0, l, g(0), 1)}<Cifra x={0} y={l * 0.97} w={zw} h={zh - l * 0.97} gg={g(0)} centro /></>;
  } else if (forma === 'cuenta') {
    const c = clamp(Math.round(n), 2, 5), filas = zw / zh > c * 0.62 || c < 4 ? 1 : 2, col = Math.ceil(c / filas), l = Math.min(zw / (col - (col - 1) * 0.12), zh / filas), paso = l * 0.88, an = l + paso * (col - 1);
    dentro = Array.from({ length: c }, (_, k) => cosa(objeto, (zw - an) / 2 + (k % col) * paso, (zh - l * filas) / 2 + Math.floor(k / col) * l, l, g(0) - k * 0.17, 1, v, {}, String(k)));
  } else if (forma === 'antes_despues') {
    const q = io((g(1) + 0.12) / 0.5), x = x0 + L0 * q;
    dentro = <>{q < 1 && <div style={{ position: 'absolute', inset: 0, clipPath: `inset(-20% -20% -20% ${x}px)` }}>{cosa(objeto, x0, y0, L0, Math.min(g(0), 9), 0.12, v, { filter: 'grayscale(.92) brightness(.78)' }, 'a')}</div>}
      {q > 0 && <div style={{ position: 'absolute', inset: 0, clipPath: `inset(-20% ${zw - x}px -20% -20%)` }}>{cosa(objeto, x0, y0, L0, g(1) + 0.1, 1, v, {}, 'd')}</div>}
      {q > 0 && q < 1 && <div style={{ position: 'absolute', left: x - 4 * u, top: y0, width: 8 * u, height: L0, borderRadius: 9, background: vivo, boxShadow: `0 0 ${26 * u}px ${rgba(vivo, 0.9)}` }} />}</>;
  } else if (forma === 'comparacion' && partes.length >= 2) {
    const l = Math.min(zw * 0.52, zh * 0.86), gana = io((g(1) - 0.35) / 0.35), y = zh - l - zh * 0.12;
    dentro = <>{[0, 1].map(k => <div key={k} style={{ position: 'absolute', left: k ? zw - l : 0, top: y, width: l, height: l, transformOrigin: '50% 88%', transform: `scale(${k ? 0.9 + 0.12 * gana : 0.9 - 0.16 * gana})`, filter: k ? undefined : `grayscale(${0.8 * gana}) brightness(${1 - 0.25 * gana})` }}>{g(k) > -0.45 && cosa(partes[k].objeto, 0, 0, l, g(k), 1, partes[k].v || {}, {}, String(k))}</div>)}
      {partes.slice(0, 2).map((p, k) => p.rotulo && <Chapa key={'r' + k} txt={p.rotulo} x={k ? zw - l / 2 : l / 2} y={zh * 0.87} h={zh * 0.13} max={l * 0.8} gg={g(k) - 0.1} />)}
      <div style={{ ...A, position: 'absolute', left: zw / 2, top: y + l * 0.5, fontSize: l * 0.17, color: claro, transform: `translate(-50%,-50%) scale(${brinca(g(1) + 0.15)})`, filter: sombraT }}>VS</div></>;
  } else if (forma === 'pasos' && partes.length >= 2) {
    const c = Math.min(4, partes.length), l = Math.min((zw / c) * 1.06, zh * 0.78), paso = c > 1 ? (zw - l) / (c - 1) : 0, d = Math.max(34 * u, l * 0.2), av = Array.from({ length: c }, (_, k) => (k ? io((g(k) + 0.22) / 0.26) : 0)).reduce((a, b) => a + b, 0), yl = zh - d * 0.62;
    dentro = <><div style={{ position: 'absolute', left: l / 2, top: yl - 3 * u, width: (zw - l) * clamp((g(0) + 0.1) / 0.3), height: 7 * u, borderRadius: 9, background: 'rgba(255,255,255,.4)', filter: `drop-shadow(0 2px 4px rgba(0,0,0,.6))` }} /><div style={{ position: 'absolute', left: l / 2, top: yl - 3 * u, width: ((zw - l) * av) / Math.max(1, c - 1), height: 7 * u, borderRadius: 9, background: vivo }} />
      {partes.slice(0, c).map((p, k) => g(k) > -0.45 && <React.Fragment key={k}>{cosa(p.objeto, k * paso, zh - d - l * 0.98, l, g(k), 1, p.v || {}, {}, String(k))}
        <div style={{ position: 'absolute', left: k * paso + l / 2 - d / 2, top: yl - d / 2, width: d, height: d, borderRadius: P.curva === 'seca' ? d * 0.2 : d, background: P.acabado === 'neon' ? '#120818' : P.c1, border: P.acabado === 'neon' || P.acabado === 'linea' ? `${3 * u}px solid ${P.c1}` : 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${brinca(g(k) + 0.06)})`, filter: `drop-shadow(0 ${4 * u}px ${6 * u}px rgba(0,0,0,.45))` }}><span style={{ ...A, fontSize: d * 0.58, color: P.acabado === 'neon' ? '#fff' : sobre(P.c1) }}>{k + 1}</span></div></React.Fragment>)}</>;
  } else if (forma === 'recorrido') {
    const q = io((t - (golpes[0] ?? 0.3) - 0.05) / Math.max(0.5, (golpes[1] ?? (golpes[0] ?? 0.3) + 1.1) - (golpes[0] ?? 0.3) - 0.05)), l = Math.min(zh * 0.62, zw * 0.36), ax = zw * 0.13, bx = zw * 0.87, y = zh * 0.76, alto = Math.min(zh * 0.52, zw * 0.3), pt = (k: number): [number, number] => [ax + (bx - ax) * k, y - Math.sin(Math.PI * k) * alto], [px, py] = pt(q), [nx, ny] = pt(Math.min(1, q + 0.03)), [mx, my] = pt(Math.max(0, q - 0.03)), ang = (Math.atan2(ny - my, nx - mx) * 180) / Math.PI, tierra = !['avion', 'cohete'].includes(objeto), sitios = v.lugares || [], e = brinca(g(0) + 0.3), pr = 15 * u;
    const camino = Array.from({ length: 41 }, (_, k) => (tierra ? [ax + ((bx - ax) * k) / 40, y] : pt(k / 40)).map(z => z.toFixed(1)).join(' ')).join('L');
    dentro = <><svg width={zw} height={zh} style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible', filter: 'drop-shadow(0 2px 4px rgba(0,0,0,.6))' }}><path d={`M${camino}`} fill="none" stroke="rgba(255,255,255,.75)" strokeWidth={6 * u} strokeLinecap="round" strokeDasharray={`${1 * u} ${15 * u}`} opacity={clamp(e)} /><path d={`M${camino}`} fill="none" stroke={vivo} strokeWidth={8 * u} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - q} />
        {[ax, bx].map((x, k) => { const en = k ? q > 0.97 : true, s1 = k ? 0.8 + 0.4 * (en ? muelle(g(1) + 0.02) : 0) : e; return <g key={k} transform={`translate(${x} ${y}) scale(${s1})`}><circle r={pr} fill={en ? vivo : '#fff'} stroke="#fff" strokeWidth={5 * u} /></g>; })}</svg>
      {sitios.slice(0, 2).map((s2, k) => <Chapa key={k} txt={s2} x={k ? Math.min(bx, zw * 0.8) : Math.max(ax, zw * 0.2)} y={y + 26 * u} h={zh * 0.17} max={zw * 0.4} gg={g(k) + (k ? 0.05 : 0.2)} />)}
      <div style={{ position: 'absolute', left: (tierra ? ax + (bx - ax) * q : px) - l / 2, top: (tierra ? y - l * 0.86 : py - l / 2), width: l, height: l, transform: tierra ? undefined : `rotate(${ang * 0.8}deg)`, opacity: clamp(e * 2) }}>{cosa(objeto, 0, 0, l, Math.max(0.9, g(0) + 0.6), 1)}</div></>;
  } else if (forma === 'crecimiento') {
    const tam = [0.36, 0.56, 0.86], c = 3, hs = tam.map(k => k * Math.min(zh, zw / 1.55)); let x = (zw - hs.reduce((a, b) => a + b, 0) * 0.93) / 2;
    dentro = <>{hs.map((l, k) => { const xx = x; x += l * 0.92; return cosa(objeto, xx, zh * 0.94 - l, l, g(0) - (k - 0) * 0.3 + 0.12, [0.35, 0.65, 1][k], k === c - 1 ? v : {}, {}, String(k)); })}{cifra && <Cifra x={0} y={0} w={zw * 0.5} h={zh * 0.36} gg={g(0) - 0.5} />}</>;
  } else {                                                                   // palabra · remate
    const grande = forma === 'remate', conTxt = grande && rotulo, l = conTxt ? Math.min(zw, zh * 0.8) : L0, x = (zw - l) / 2, rq = brinca(g(0) + 0.05);
    dentro = <>{grande && P.acabado !== 'linea' && <svg width={l} height={l} viewBox="-200 -200 400 400" style={{ position: 'absolute', left: x, top: 0, overflow: 'visible', opacity: 0.55 * clamp((g(0) + 0.05) / 0.2) }}><g transform={`rotate(${t * 16}) scale(${rq})`}>{Array.from({ length: 12 }, (_, k) => <path key={k} d="M0 0L-17-196H17Z" fill={vivo} opacity={k % 2 ? 0.5 : 0.22} transform={`rotate(${k * 30})`} />)}</g></svg>}
      {cosa(objeto, x, conTxt ? 0 : y0, l, g(0), kk)}{conTxt && <Chapa txt={rotulo || ''} x={zw / 2} y={zh * 0.82} h={zh * 0.17} max={zw * 0.86} gg={g(golpes.length > 1 ? 1 : 0) - (golpes.length > 1 ? 0 : 0.28)} />}</>;
  }
  const Suya = FORMAS[forma];
  if (Suya) dentro = <Suya P={P} A={A} A2={{ ...A, fontFamily: `'${letra}B', 'Segoe UI', sans-serif` }} t={t} g={g} zw={zw} zh={zh} u={u} objeto={objeto} texto={texto} texto2={texto2} desde={desde} otros={otros} cosa={cosa} />;
  // el suelto: respira un poco, y al irse se encoge hacia abajo y se funde. La cortina de arriba hace que lo que cae APAREZCA dentro de su hueco
  const flota = Math.sin(t * 1.9) * 3 * u * energia * clamp(g(0) - 0.6), m = 0.05 * zh;
  const suave = SIN_CORTINA.has(forma), tapa = suave ? 'linear-gradient(to bottom, transparent, #000 5%, #000 94%, transparent), linear-gradient(to right, transparent, #000 4%, #000 96%, transparent)' : `linear-gradient(to bottom, transparent 0, #000 ${(1.7 * m).toFixed(1)}px)`;
  return <AbsoluteFill><div style={{ position: 'absolute', left: zx - m, top: zy - m, width: zw + 2 * m, height: zh + 2 * m, WebkitMaskImage: tapa, maskImage: tapa, ...(suave ? { maskComposite: 'intersect', WebkitMaskComposite: 'source-in' } as React.CSSProperties : {}), opacity: clamp(vida * 2.2), transformOrigin: '50% 82%', transform: `translateY(${flota + sal * 16 * u}px) scale(${1 - 0.22 * sal}) rotate(${0.5 * tiembla(g(0), 20, 6) * energia}deg)` }}>
    <style>{`.${letra} text[font-family*=TemaA]{font-family:'${letra}A','Segoe UI'} .${letra} text[font-family*=TemaB]{font-family:'${letra}B','Segoe UI'}`}</style>
    <div className={letra} style={{ position: 'absolute', left: m, top: m, width: zw, height: zh }}>{dentro}</div></div></AbsoluteFill>;
};

