// CineCaptions · By Cinema Productions
// montaje/estilo9.tsx — Estilo 9 «galería blanca»: porcelana y luz de mañana. Los datos (planos9.ts) mandan; las escenas 3D están en escenas9.ts.
import React from 'react';
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { Estudio } from './estudio89';
import { ESCENAS, ENTORNO } from './escenas9';
import { PLANOS, alMontaje, alOriginal, type Pal, type Plano } from './planos9';
import { entre, llega, suave } from './piezas89';

const LETRAS = { dm: 'dm.json', inter: 'inter.json' };
export type Medios = { persona: (s: number) => string; fondo: (s: number) => string; cabeza: (s: number) => [number, number] };   // cabeza: [x, y de la coronilla] en px del original
const Fuentes = () => <style>{`@font-face{font-family:DMI;src:url(${staticFile('fuentes/DMSerifText-Italic.ttf')})}@font-face{font-family:IN;font-weight:400;src:url(${staticFile('fuentes/Inter_18pt-Regular.ttf')})}@font-face{font-family:IN;font-weight:500;src:url(${staticFile('fuentes/Inter_18pt-Medium.ttf')})}`}</style>;

// una palabra que entra del desenfoque (8 fotogramas), blanca y con su sombra ancha
const Palabra: React.FC<{ p: Pal; t: number; px: number; dm?: boolean }> = ({ p, t, px, dm }) => {
  const k = llega(entre(t, p.en - 0.06, p.en + 0.24));
  return <span style={{ display: 'inline-block', opacity: k, filter: k < 1 ? `blur(${(1 - k) * px * 0.12}px)` : undefined, transform: `translateY(${(1 - k) * px * 0.14}px)`, fontFamily: dm ? 'DMI' : 'IN', fontWeight: dm ? 400 : 500, fontSize: px, letterSpacing: dm ? '-0.012em' : '-0.018em', marginRight: '0.24em' }}>{p.t}</span>;
};
// la pila del Estilo 9: palo seco fino, la clave grande en cursiva montada sobre la línea de arriba, y lo de después
export const Pila: React.FC<{ p: NonNullable<Plano['pila']>[number]; t: number; fin: number }> = ({ p, t, fin }) => {
  const s = 1 - suave(entre(t, (p.fin ?? fin) - 0.2, p.fin ?? fin)), em = p.em ?? 172, largo = p.clave ? p.clave.t.length : 0, EM = largo > 9 ? Math.min(em, 1490 / largo) : em;
  return <div style={{ position: 'absolute', left: 0, right: 0, top: p.y ?? 1496, height: 0, color: '#fff', textAlign: 'center', opacity: s, textShadow: '0 2px 7px rgba(16,20,34,.55), 0 6px 40px rgba(16,20,34,.62)', whiteSpace: 'nowrap' }}>
    {p.arriba && <div style={{ position: 'absolute', left: 0, right: '-0.9em', bottom: p.clave ? EM * 0.60 : 0, lineHeight: 1 }}>{p.arriba.map((q, i) => <Palabra key={i} p={i === 1 ? { ...q, en: Math.min(q.en, p.arriba![0].en + 0.05) } : q} t={t} px={70} />)}</div>}
    {p.clave && <div style={{ position: 'absolute', left: 0, right: -EM * 0.24, bottom: -EM * 0.24, lineHeight: 1 }}><Palabra p={p.clave} t={t} px={EM} dm /></div>}
    {p.abajo && <div style={{ position: 'absolute', left: 0, right: '-0.9em', top: EM * 0.16, lineHeight: 1 }}>{p.abajo.map((q, i) => <Palabra key={i} p={q} t={t} px={q.letra === 'serif' ? 76 : 62} dm={q.letra === 'serif'} />)}</div>}
  </div>;
};

// Las capas del montaje, de abajo arriba. 'todo' las junta; las demás salen sueltas (con transparencia) para retocarlas en Premiere o Resolve.
export type Capa = 'todo' | 'planos' | 'fondo' | 'palabra' | 'persona' | 'textos' | 'acabado';
const hay = (c: Capa, x: Capa) => c === 'todo' || c === x;

// el plano real: fondo, palabra de detrás y ella, cada uno en su capa
const Real: React.FC<{ m: Medios; s: number; capa: Capa; zoom: number; cx?: number; arriba?: number; velo?: number; nitido?: boolean; children?: React.ReactNode }> = ({ m, s, capa, zoom, cx, arriba = 690, velo = 0, nitido, children }) => {
  const [x, y] = m.cabeza(s), tr: React.CSSProperties = { position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transformOrigin: '0 0', transform: `translate(${(cx ?? 540) - x * zoom}px, ${arriba - y * zoom}px) scale(${zoom})` };
  return <AbsoluteFill style={{ overflow: 'hidden' }}>
    {hay(capa, 'fondo') && <AbsoluteFill style={{ background: '#8fabc9' }}><Img src={staticFile(m.fondo(s))} style={{ ...tr, filter: `saturate(.50) brightness(1.10) contrast(.90)${nitido ? '' : ' blur(13px)'}` }} />
      {velo > 0 && <AbsoluteFill style={{ background: `linear-gradient(115deg, rgba(255,248,238,${velo * 0.8}) 0%, rgba(255,250,244,${velo * 0.28}) 38%, rgba(255,252,248,0) 62%)` }} />}</AbsoluteFill>}
    {hay(capa, 'palabra') && children}
    {hay(capa, 'persona') && <Img src={staticFile(m.persona(s))} style={{ ...tr, filter: 'saturate(.88) brightness(1.06) contrast(.95)' }} />}
  </AbsoluteFill>;
};
const Nombre: React.FC<{ m: Medios; s: number; t: number; g: number; d: number; capa: Capa }> = ({ m, s, t, g, d, capa }) => <Real m={m} s={s} capa={capa} zoom={1.36 + entre(t, -0.3, d + 0.3) * 0.07} arriba={640 - entre(t, -0.3, d + 0.3) * 6} velo={0.55}>
  <div style={{ position: 'absolute', left: -40, right: -20, top: 292, textAlign: 'center', fontFamily: 'DMI', fontSize: 368, lineHeight: 1, letterSpacing: '-0.02em', color: '#fff', whiteSpace: 'nowrap', textShadow: '0 6px 18px rgba(30,56,92,.45), 0 18px 70px rgba(30,56,92,.55)' }}>
    {'Isabel'.split('').map((l, i) => { const q = llega(entre(t, g - 0.12 + i * 0.035, g + 0.42 + i * 0.035)); return <span key={i} style={{ display: 'inline-block', opacity: q, filter: q < 1 ? `blur(${(1 - q) * 34}px)` : undefined, transform: `translateY(${(1 - q) * 90}px)` }}>{l}</span>; })}
  </div></Real>;
// cartela de museo: una placa de porcelana con el nombre
const Cartela: React.FC<{ t: number; en: number; fin: number; uno: string; dos: string; x: number; y: number }> = ({ t, en, fin, uno, dos, x, y }) => {
  const k = llega(entre(t, en - 0.08, en + 0.5)) * (1 - suave(entre(t, fin - 0.18, fin)));
  return <div style={{ position: 'absolute', left: x, top: y, padding: '30px 44px 34px', borderRadius: 14, background: 'linear-gradient(150deg,#ffffff 0%,#f3f1ed 55%,#e4e3e2 100%)', boxShadow: 'inset 0 2px 2px #fff, inset 0 -3px 5px rgba(90,100,120,.28), 0 3px 5px rgba(18,30,52,.30), 0 26px 60px rgba(18,30,52,.38)', opacity: k, transform: `translateY(${(1 - k) * 46}px) rotate(${(1 - k) * 2}deg)`, filter: k < 1 ? `blur(${(1 - k) * 12}px)` : undefined, color: '#33404f' }}>
    <div style={{ fontFamily: 'DMI', fontSize: 86, lineHeight: 1, letterSpacing: '-0.01em' }}>{uno}</div><div style={{ fontFamily: 'IN', fontWeight: 500, fontSize: 34, marginTop: 14, color: '#56647a', letterSpacing: '-0.01em' }}>{dos}</div></div>;
};

const REALES = ['nombre', 'letrero'];
const Contenido: React.FC<{ p: Plano; t: number; m: Medios; muestras: number; capa: Capa }> = ({ p, t, m, muestras, capa }) => {
  const { width, height } = useVideoConfig(), s = alOriginal(p.ini + t), d = p.fin - p.ini, g = (p.golpe ?? p.ini) - p.ini, E = ESCENAS[p.tipo], [cx] = m.cabeza(alOriginal(p.golpe ?? (p.ini + p.fin) / 2));
  if (p.tipo === 'nombre') return <Nombre m={m} s={s} t={t} g={g} d={d} capa={capa} />;
  if (p.tipo === 'letrero') return <Real m={m} s={s} capa={capa} zoom={1.22 + 0.03 * entre(t, -0.2, d)} arriba={575} cx={560} nitido velo={0.3} />;
  return <Estudio t={t} ancho={width} alto={height} muestras={muestras} crear={(r) => E(r, { cx, g, d })} letras={LETRAS} cuadros={p.foto ? { p: m.persona(s) } : {}} entorno={ENTORNO} halo={0.22} sombra={width > 700 ? 2048 : 1024} estilo={{ width: 1080, height: 1920 }} />;
};
const Textos: React.FC<{ p: Plano; T: number }> = ({ p, T }) => <AbsoluteFill>
  {p.tipo === 'nombre' && <Cartela t={T} en={p.golpe! + 0.42} fin={p.fin} uno="Isabel Palma" dos="Ingeniería Ambiental" x={476} y={1322} />}
  {p.tipo === 'puente' && <div style={{ position: 'absolute', left: 716, top: 716, color: '#fff', textShadow: '0 3px 12px rgba(20,40,74,.45)', lineHeight: 1 }}><Palabra p={{ t: 'de', en: alMontaje(14.88) }} t={T} px={48} /><div style={{ marginTop: -2 }}><Palabra p={{ t: 'información', en: alMontaje(15.04) }} t={T} px={57} dm /></div></div>}
  {p.tipo === 'cierre' && <div style={{ position: 'absolute', left: 0, right: 0, top: 1290, textAlign: 'center', color: '#fff', textShadow: '0 2px 14px rgba(20,40,74,.4)', lineHeight: 1.05 }}><Palabra p={{ t: 'más', en: p.ini + 0.1 }} t={T} px={60} /><Palabra p={{ t: 'puentes de información', en: p.ini + 0.2 }} t={T} px={77} dm /></div>}
  {p.pila?.map((q, i) => <Pila key={i} p={q} t={T} fin={p.fin} />)}
</AbsoluteFill>;

// barrido de luz: una franja de sol cruza el cuadro y detrás viene el plano nuevo
export const PASO = 0.3;
export const Estilo9: React.FC<{ medios: Medios; muestras: number; capa?: Capa }> = ({ medios, muestras, capa = 'todo' }) => {
  const f = useCurrentFrame(), { fps, width } = useVideoConfig(), T = f / fps, borde = (p: Plano) => -45 + suave(entre(T, p.ini - PASO, p.ini + PASO)) * 190, entra = (p: Plano) => p.paso === 'barrido' && T < p.ini + PASO - 1e-6 && T >= p.ini - PASO - 1e-6;
  const planos = hay(capa, 'planos') || ['fondo', 'palabra', 'persona'].includes(capa);
  return <AbsoluteFill><Fuentes /><div style={{ position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transformOrigin: '0 0', transform: `scale(${width / 1080})`, overflow: 'hidden' }}>
    {planos && PLANOS.map((p, i) => {
      const sig = PLANOS[i + 1], real = REALES.includes(p.tipo), a = p.ini - (p.paso === 'barrido' ? PASO : 0), z = p.fin + (sig?.paso === 'barrido' ? PASO : 0); if (T < a - 1e-6 || T >= z - 1e-6) return null;
      if (capa !== 'todo' && real !== (capa !== 'planos')) return null;               // en capas sueltas: los planos 3D van en «planos»; los reales, en fondo + palabra + persona
      const mio = entra(p) && capa !== 'fondo' && capa !== 'palabra' && capa !== 'persona', sale = capa === 'planos' && sig && REALES.includes(sig.tipo) && entra(sig), x = mio ? borde(p) : sale ? borde(sig) : 0;
      const mask = mio ? `linear-gradient(105deg, #000 ${x - 26}%, transparent ${x}%)` : sale ? `linear-gradient(105deg, transparent ${x - 26}%, #000 ${x}%)` : undefined;
      return <AbsoluteFill key={i} style={{ maskImage: mask, WebkitMaskImage: mask }}><Contenido p={p} t={T - p.ini} m={medios} muestras={muestras} capa={capa} /></AbsoluteFill>;
    })}
    {hay(capa, 'textos') && PLANOS.map((p, i) => (T >= p.ini - 0.12 && T < p.fin ? <Textos key={i} p={p} T={T} /> : null))}
    {hay(capa, 'acabado') && <>{PLANOS.filter(entra).map((p, i) => { const x = borde(p); return <AbsoluteFill key={i} style={{ background: `linear-gradient(105deg, rgba(255,250,242,0) ${x - 58}%, rgba(255,250,242,.52) ${x - 26}%, rgba(255,253,249,.97) ${x - 9}%, rgba(255,250,242,.48) ${x + 6}%, rgba(255,250,242,0) ${x + 26}%)` }} />; })}
      <AbsoluteFill style={{ backgroundImage: `url(${staticFile('grano9.png')})`, backgroundPosition: `${(f * 137) % 512}px ${(f * 71) % 512}px` }} /></>}
  </div></AbsoluteFill>;
};
