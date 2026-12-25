// CineCaptions · By Cinema Productions
// montaje/estilo8.tsx — Estilo 8 «hora dorada»: documental a contraluz, ámbar, latón, vidrio y nogal. Datos en planos8.ts; escenas en escenas8.ts.
import React from 'react';
import { AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { Estudio } from './estudio89';
import { ESCENAS8, ENTORNO8, AMBAR } from './escenas8';
import { PLANOS8, alOriginal, type Linea, type Plano8 } from './planos8';
import { entre, llega, suave } from './piezas89';

export type Medios8 = { persona: (s: number) => string; fondo: (s: number) => string; cabeza: (s: number) => [number, number] };
const Fuentes = () => <style>{`@font-face{font-family:MO;font-weight:400;src:url(${staticFile('fuentes/Montserrat-Regular.ttf')})}@font-face{font-family:MO;font-weight:500;src:url(${staticFile('fuentes/Montserrat-Medium.ttf')})}@font-face{font-family:MO;font-weight:800;src:url(${staticFile('fuentes/Montserrat-ExtraBold.ttf')})}`}</style>;
const SOMBRA = '0 2px 5px rgba(8,4,0,.8), 0 0 22px rgba(8,4,0,.75), 0 4px 60px rgba(8,4,0,.9)';

const Pal: React.FC<{ t: string; k: number; clave?: boolean; px: number }> = ({ t, k, clave, px }) => <span style={{ position: 'relative', display: 'inline-block', opacity: k, transform: `translateY(${(1 - k) * px * 0.45}px)`, filter: k < 1 ? `blur(${(1 - k) * px * 0.16}px)` : undefined, fontWeight: clave ? 800 : 500, color: clave ? AMBAR : '#ffdfa8', marginRight: '0.27em', textShadow: clave ? `0 0 26px rgba(255,160,50,${0.55 * k}), ${SOMBRA}` : SOMBRA }}>{t}</span>;
// UNA línea pequeña y elegante, base al 70,5 % del alto; todas las palabras se van a la vez
const LineaTx: React.FC<{ l: Linea; t: number; fin: number }> = ({ l, t, fin }) => {
  const z = l.fin ?? fin, s = 1 - suave(entre(t, z - 0.14, z)), px = l.px ?? Math.min(75, 1560 / l.p.map((q) => q.t).join(' ').length); if (t > z || t < l.p[0].en - 0.1) return null;
  return <div style={{ position: 'absolute', left: 0, right: '-0.27em', top: (l.y ?? 1354) - px, lineHeight: 1.2, fontFamily: 'MO', fontSize: px, letterSpacing: '-0.012em', textAlign: 'center', whiteSpace: 'nowrap', opacity: s }}><div style={{ position: 'absolute', left: 60, right: 100, top: -px * 1.1, height: px * 3.4, background: 'radial-gradient(closest-side, rgba(8,4,2,.62), rgba(8,4,2,0))', opacity: llega(entre(t, l.p[0].en - 0.06, l.p[0].en + 0.3)) }} />{l.p.map((q, i) => <Pal key={i} t={q.t} k={llega(entre(t, q.en - 0.06, q.en + 0.18))} clave={q.clave} px={px} />)}</div>;
};
// rótulo de documental: el nombre, grande, abajo a la izquierda
const Ficha: React.FC<{ f: NonNullable<Plano8['ficha']>; t: number; fin: number }> = ({ f, t, fin }) => {
  const s = 1 - suave(entre(t, fin - 0.16, fin)), k = (d: number) => llega(entre(t, f.en - 0.06 + d, f.en + 0.34 + d));
  return <div style={{ position: 'absolute', left: 84, top: 1236, fontFamily: 'MO', lineHeight: 0.98, letterSpacing: '-0.03em', fontSize: 138, opacity: s }}><Pal t={f.uno} k={k(0)} px={138} /><br /><Pal t={f.dos} k={k(0.4)} clave px={138} /></div>;
};

const Contenido: React.FC<{ p: Plano8; T: number; m: Medios8; muestras: number }> = ({ p, T, m, muestras }) => {
  const { width, height } = useVideoConfig(), t = T - p.ini, s = alOriginal(T), [cx] = m.cabeza(alOriginal(p.golpe ?? (p.ini + p.fin) / 2)), E = ESCENAS8[p.tipo], conFondo = ['gancho', 'entrevista', 'entrevistaB', 'abrir'].includes(p.tipo);
  return <AbsoluteFill>
    <Estudio t={t} ancho={width} alto={height} muestras={muestras} crear={(r) => E(r, { cx, g: (p.golpe ?? p.ini) - p.ini, d: p.fin - p.ini })} letras={{ mont: 'mont.json' }} texturas={{ madera: 'madera.jpg', disco: 'disco.png', mota: 'mota.png' }} cuadros={{ ...(p.foto ? { p: m.persona(s) } : {}), ...(conFondo ? { f: m.fondo(s) } : {}) }} entorno={ENTORNO8} halo={0.42} umbral={0.95} cine sombra={width > 700 ? 2048 : 1024} obturador={1 / 50} estilo={{ width: 1080, height: 1920 }} />
  </AbsoluteFill>;
};
const Textos: React.FC<{ p: Plano8; T: number }> = ({ p, T }) => <AbsoluteFill>
  {p.lineas?.map((l, i) => <LineaTx key={i} l={l} t={T} fin={p.fin} />)}
  {p.ficha && <Ficha f={p.ficha} t={T} fin={p.fin} />}
  {p.tipo === 'ascua' && <LineaTx l={{ p: [{ t: 'más', en: p.ini + 0.05 }, { t: 'puentes', en: p.ini + 0.05, clave: true }], y: 1230 }} t={T} fin={p.fin} />}
</AbsoluteFill>;

// fuga de luz: el sol se cuela en la cámara y quema el cambio de plano
const FU = 0.3;
const Fuga: React.FC<{ x: number; lado: number }> = ({ x, lado }) => {                 // x: −1 … 0 (corte) … 1
  const k = Math.exp(-((x / 0.48) ** 2)), p = (a: number, b: number) => a + (b - a) * (x * 0.5 + 0.5), q = (v: number) => (lado > 0 ? v : 1080 - v);
  // (sin modos de fusión: así la capa suelta da lo mismo en Premiere y en Resolve)
  const mancha = (cx: number, cy: number, w: number, h: number, c: string, o: number, g = 0) => <div style={{ position: 'absolute', left: cx - w / 2, top: cy - h / 2, width: w, height: h, borderRadius: '50%', background: `radial-gradient(closest-side, rgba(${c},.96) 0%, rgba(${c},.72) 34%, rgba(${c},.22) 70%, rgba(${c},0) 100%)`, opacity: o, transform: `rotate(${g}deg)` }} />;
  return <AbsoluteFill style={{ opacity: Math.min(1, k * 1.15) }}>{mancha(q(p(300, 1500)), 300, 900, 900, '222,52,18', 0.6)}{mancha(q(p(-500, 900)), 620, 1900, 2700, '255,98,22', 0.7, 18)}{mancha(q(p(-900, 700)), 1250, 1500, 2300, '255,150,52', 0.78, -14)}{mancha(q(p(-700, 1250)), 860, 1250, 2100, '255,220,150', 0.86, 8)}<AbsoluteFill style={{ background: `rgba(255,190,104,${0.74 * Math.exp(-((x / 0.2) ** 2))})` }} /></AbsoluteFill>;
};

export type Capa8 = 'todo' | 'planos' | 'textos' | 'acabado';
export const Estilo8: React.FC<{ medios: Medios8; muestras: number; capa?: Capa8 }> = ({ medios, muestras, capa = 'todo' }) => {
  const hay = (x: Capa8) => capa === 'todo' || capa === x;
  const f = useCurrentFrame(), { fps, width } = useVideoConfig(), T = f / fps, fuga = PLANOS8.findIndex((p) => p.paso === 'fuga' && Math.abs(T - p.ini) < FU);
  const fin = suave(entre(T, PLANOS8[PLANOS8.length - 1].fin - 0.2, PLANOS8[PLANOS8.length - 1].fin));
  return <AbsoluteFill><Fuentes /><div style={{ position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transformOrigin: '0 0', transform: `scale(${width / 1080})`, overflow: 'hidden' }}>
    {hay('planos') && <AbsoluteFill style={{ background: '#0b0502' }} />}
    {hay('planos') && PLANOS8.map((p, i) => {
      const sig = PLANOS8[i + 1], ov = 0.1, a = p.ini - (p.paso === 'fuga' ? ov : 0), z = p.fin + (sig?.paso === 'fuga' ? ov : 0); if (T < a - 1e-6 || T >= z - 1e-6) return null;
      return <AbsoluteFill key={i} style={{ opacity: p.paso === 'fuga' ? suave(entre(T, p.ini - ov, p.ini + ov)) : 1 }}><Contenido p={p} T={T} m={medios} muestras={muestras} /></AbsoluteFill>;
    })}
    {hay('textos') && PLANOS8.map((p, i) => (T >= p.ini - 0.12 && T < p.fin ? <Textos key={i} p={p} T={T} /> : null))}
    {hay('acabado') && <>{fuga >= 0 && <Fuga x={(T - PLANOS8[fuga].ini) / FU} lado={fuga % 2 ? 1 : -1} />}
      <AbsoluteFill style={{ background: 'radial-gradient(120% 95% at 50% 46%, rgba(8,3,0,0) 52%, rgba(8,3,0,.5) 100%)' }} />
      <AbsoluteFill style={{ backgroundImage: `url(${staticFile('grano8.png')})`, backgroundPosition: `${(f * 137) % 512}px ${(f * 71) % 512}px` }} />
      <AbsoluteFill style={{ background: '#000', opacity: fin }} /></>}
  </div></AbsoluteFill>;
};
