// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/estilo/Kit.tsx — v6.14: el título, la lista, la ruta, el concepto, las cajas misterio y el avión de papel, rehechos con el material de cada
// estilo (tema/base.tsx). Mismas props que los de antes (Kit7.tsx, MotionsPila.tsx) más `pielE` y `golpe` (s del clip en que aterrizan).
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { Bajo, Caja, caida, Chispas, clamp, elp, estrella, F, golpe as chispa, io, L, Letrero, Lienzo, Luz, muelle, Onda, Papelitos, Piel, pol, Polvo, rgba, rr, sale, sobre, tiembla, tr, useC, Visto } from '../tema/base';
import { Cosa, Placa, placaDe, quieta, useCuadro, usarPiel } from './comun';

type Base = { x?: number; y?: number; escala?: number; salida?: number; pielE?: Partial<Piel>; golpe?: number };
const suave = (q: number) => { const x = clamp(q); return x * x * (3 - 2 * x); };

/** Todo lo común: la piel, el tiempo desde el golpe, la salida y un lienzo con 1 unidad = 1 px (de un video de 1080) centrado en (x %, y %). */
const usar = ({ x = 50, y = 50, escala = 1, salida = 0.28, pielE, golpe = 0.3 }: Base) => {
  const p = usarPiel(pielE), f = useCurrentFrame(), { fps, width: W, height: H, durationInFrames } = useCuadro(), t = f / fps, dur = durationInFrames / fps, U = (Math.min(W, H) / 1080) * escala;
  const s = io(clamp((t - (dur - salida)) / salida)), cx = (W * x) / 100, cy = (H * y) / 100;
  return { ...p, g: t - golpe, s, U, cx, cy, cu: { P: p.P, U, cx, cy } };
};
const Hoja: React.FC<{ cu: { P: Piel; U: number; cx: number; cy: number }; uid: string; children: React.ReactNode; dy?: number }> = ({ cu, uid, children, dy = 0 }) =>
  <div style={{ position: 'absolute', left: cu.cx - 200 * cu.U, top: cu.cy - 200 * cu.U + dy * cu.U }}><Lienzo P={cu.P} lado={400 * cu.U} uid={uid}>{children}</Lienzo></div>;

/** Letra con cuerpo: canto y degradado (volumen), pegatina (contorno), tubo (neón) o trazo (línea). */
export const Bulto: React.FC<{ txt: string; x?: number; y?: number; px: number; m?: string; ancla?: 'middle' | 'start' | 'end'; fondo?: number; t?: string; o?: number }> = ({ txt, x = 0, y = 0, px, m = 'a', ancla = 'middle', fondo = 1, t, o = 1 }) => {
  const { P, T, id } = useC(), c = T[m] || T.a, s = P.mayus ? txt.toUpperCase() : txt;
  const base = { x, fontSize: px, fontFamily: "'TemaA', 'CCInter', 'Segoe UI', sans-serif", fontWeight: 800, textAnchor: ancla, dominantBaseline: 'central' as const, letterSpacing: '-0.02em' };
  if (P.acabado === 'neon' && m === 'blanco') return <g transform={t} opacity={o}><text {...base} y={y} fill="#fff" stroke={P.c2} strokeOpacity={0.75} strokeWidth={px * 0.05} strokeLinejoin="round" paintOrder="stroke">{s}</text></g>;
  if (P.acabado === 'neon') return <g transform={t} opacity={o}><text {...base} y={y} fill={T.noche.m} stroke={c.k} strokeOpacity={0.25} strokeWidth={px * 0.07} strokeLinejoin="round" /><text {...base} y={y} fill={T.noche.m} stroke={c.k} strokeWidth={px * 0.03} strokeLinejoin="round">{s}</text>
    <text {...base} y={y} fill="none" stroke="#fff" strokeOpacity={0.7} strokeWidth={px * 0.01} strokeLinejoin="round">{s}</text></g>;
  if (P.acabado === 'linea') return <g transform={t} opacity={o}><text {...base} y={y} fill={rgba(P.c1, 0.16)} stroke={c.k} strokeWidth={Math.max(2.2, px * 0.012)} strokeLinejoin="round">{s}</text></g>;
  const n = Math.round((P.acabado === 'volumen' ? 9 : 5) * fondo), paso = px * 0.0085, borde = Math.min(P.grosor * 1.6, px * 0.045);      // (en letra pequeña, el trazo de la pegatina se la comía)
  return <g transform={t} opacity={o}>{Array.from({ length: n }, (_, k) => <text key={k} {...base} y={y + (n - k) * paso} fill={P.acabado === 'contorno' ? c.k : c.s} stroke={P.acabado === 'contorno' ? c.k : c.s} strokeWidth={P.acabado === 'contorno' ? borde : 1}>{s}</text>)}
    <text {...base} y={y} fill={P.acabado === 'contorno' && px < 180 ? c.m : `url(#${id}v${T[m] ? m : 'a'})`} stroke={P.acabado === 'contorno' ? c.k : 'none'} strokeWidth={P.acabado === 'contorno' ? borde : 0} paintOrder="stroke" strokeLinejoin="round">{s}</text></g>;
};

/* ---------------------------------------------------------------------------------------------------- «3 RAZONES para empezar hoy» */
export const TituloE: React.FC<Base & { numero?: string; titulo?: string; subtitulo?: string }> = ({ numero = '', titulo = '', subtitulo = '', ...b }) => {
  const { P, clase, css, mide, brinca, g, s, cu } = usar({ y: 30, ...b }), q = placaDe(P), pxN = numero.length > 2 ? 230 : 330, anN = numero ? mide(numero, pxN) : 0, hueco = numero ? 30 : 0;
  const pxT = Math.min(120, (840 - anN - hueco) / Math.max(1, mide(titulo, 1))), dentro = pxT >= 54, px = dentro ? pxT : Math.min(96, 840 / Math.max(1, mide(titulo, 1))), anT = mide(titulo, px), pxS = Math.min(42, 560 / Math.max(1, mide(subtitulo, 1, true)));
  const an = dentro ? anN + hueco + anT : Math.max(anN, anT), xN = dentro ? -an / 2 + anN / 2 : 0, yN = dentro ? 0 : -pxN * 0.42, xT = dentro ? -an / 2 + anN + hueco : -anT / 2, yT = dentro ? (subtitulo ? -34 : 6) : pxN * 0.24, anS = subtitulo ? mide(subtitulo, pxS, true) + 56 : 0;
  const cae = caida(g, 620, 0.24, 0.07), plano = 1 - 0.14 * chispa(g, 13), corre = sale(clamp((g - 0.1) / 0.34)), chapa = Math.max(0, Math.min(1.03, brinca(g - 0.34))), xs = dentro ? xT : -anS / 2, ys = yT + px * 0.62;
  return <AbsoluteFill className={clase}><style>{css}</style><div style={{ position: 'absolute', inset: 0, opacity: 1 - s }}><Hoja cu={cu} uid="tit" dy={quieta(g, 3) - 60 * s}>
    <clipPath id="titc"><path d={rr(xT - 12, yT - px * 0.8, anT + 40, px * 1.6, 0)} /></clipPath>
    {titulo && <g clipPath="url(#titc)"><Bulto txt={titulo} x={xT} y={yT + (1 - corre) * px * 1.3} px={px} m="blanco" ancla="start" fondo={0.6} o={clamp((g - 0.08) / 0.08)} /></g>}
    {subtitulo && chapa > 0.01 && <g><Placa x={xs} y={ys} w={anS * chapa} h={66} m={P.acabado === 'neon' || P.acabado === 'linea' ? undefined : 'a'} canto={6} />
      <Letrero x={xs + 28} y={ys + 34} px={pxS} ancla="start" fina color={P.acabado === 'neon' || P.acabado === 'linea' ? '#fff' : sobre(P.c1)} o={clamp((chapa - 0.75) / 0.25)}>{subtitulo}</Letrero></g>}
    {numero && g > -0.24 && <g><Polvo x={xN} y={yN + pxN * 0.4} r={150} g={g} /><g transform={`translate(${xN} ${yN + cae + pxN * 0.36}) scale(${2 - plano} ${plano}) rotate(${tiembla(g, 20, 6) * 3})`}><Bulto txt={numero} y={-pxN * 0.36} px={pxN} m="a" /></g><Chispas x={xN} y={yN} r={pxN * 0.72} g={g} n={14} /></g>}
  </Hoja></div></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- la lista */
export const ListaE: React.FC<Base & { items?: string; n?: number; prefijo?: string; actual?: number; cada?: number }> = ({ items = '', n = 3, prefijo = '', cada = 0.22, ...b }) => {
  const { P, clase, css, mide, brinca, g, s, cu, oscura } = usar({ y: 62, ...b }), q = placaDe(P), dichos = String(items || '').split('|').map(x => x.trim()).filter(Boolean), m = Math.max(1, Math.min(6, dichos.length || n));
  const h = m <= 4 ? 122 : 96, paso = h + 22, pxB = m <= 4 ? 56 : 44, txt = Array.from({ length: m }, (_, k) => dichos[k] || `${prefijo} ${k + 1}`), px = Math.min(pxB, 520 / Math.max(...txt.map(x => mide(x, 1)))), an = Math.max(430, Math.min(690, Math.max(...txt.map(x => mide(x, px))) + 230));
  const y0 = -((m - 1) * paso) / 2, ritmo = Math.max(cada, 0.26), llega = clamp((g + 0.02) / Math.max(0.1, ritmo * (m - 1)));
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="lis">
    {m > 1 && <L d={`M${-an / 2 + 22} ${y0}V${y0 + (m - 1) * paso}`} m="a" w={10} q={llega} o={0.9 * (1 - s)} />}
    {txt.map((x, k) => {
      const gk = g - k * ritmo, e = brinca(gk + 0.16), lado = k % 2 ? 1 : -1, sk = clamp(s * 1.6 - k * 0.12), y = y0 + k * paso, medal = Math.max(0, brinca(gk + 0.04)); if (gk < -0.16) return null;
      return <g key={k} transform={`translate(${lado * 460 * (1 - Math.min(1.04, e)) + lado * 520 * sk} ${y + quieta(gk + k, 1.6)}) rotate(${lado * 7 * (1 - clamp(e))})`} opacity={clamp((gk + 0.16) / 0.1) * (1 - sk)}>
        <Placa x={-an / 2 + 14} y={-h / 2} w={an - 14} h={h} /><Letrero x={-an / 2 + 118} y={3} px={px} ancla="start" color={q.letra}>{x}</Letrero>
        <g transform={`translate(${-an / 2 + 22} 0) scale(${medal})`}><F d={elp(0, 0, h * 0.5)} m="a" b="r" /><Luz d={elp(-h * 0.17, -h * 0.22, h * 0.13, h * 0.08)} o={0.5} t={`rotate(-34 ${-h * 0.17} ${-h * 0.22})`} /><Letrero px={h * 0.56} y={3} color={oscura ? '#fff' : sobre(P.c1)}>{String(k + 1)}</Letrero></g>
        <g transform={`translate(${an / 2 - 58} 0)`}><F d={elp(0, 0, h * 0.24)} m={gk > 0.42 ? 'verde' : 'gris'} b="r" o={gk > 0.42 ? 1 : 0.35} /><Visto s={h * 0.36} q={tr(gk, 0.42, 0.2)} m="blanco" w={0.2} /></g>
        <Chispas x={-an / 2 + 22} r={h * 0.82} g={gk} n={9} /></g>;
    })}
  </Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- la ruta */
export const RutaE: React.FC<Base & { n?: number; forma?: string; numero?: string; titulo?: string; subtitulo?: string; cada?: number }> = ({ n = 4, forma = 'ola', numero = '', titulo = '', cada = 0.26, ...b }) => {
  const { P, clase, css, mide, brinca, g, s, cu, oscura } = usar({ y: 58, ...b }), q = placaDe(P), m = Math.max(2, Math.min(7, n)), an = 660, al = m > 4 ? 330 : 280;
  const pts = Array.from({ length: m }, (_, k) => { const u = k / (m - 1); return [-an / 2 - 44 + an * u, forma === 'subida' || forma === 'escalera' ? al / 2 - al * u : (k % 2 ? 1 : -1) * al * 0.3 + (forma === 'gancho' ? al * 0.2 * u : 0)] as [number, number]; });
  const d = 'M' + pts.map(p => p.map(v => v.toFixed(1)).join(' ')).reduce((a, p, k) => { if (!k) return p; const [x0] = pts[k - 1], [x1] = pts[k], mx = (x0 + x1) / 2; return `${a}C${mx} ${pts[k - 1][1]} ${mx} ${pts[k][1]} ${p}`; }, '');
  const ritmo = Math.max(0.2, cada), fin = ritmo * (m - 1), avance = clamp((g + 0.02) / fin), r = m > 5 ? 42 : 52, rot = `${numero ? numero + ' ' : ''}${titulo}`, pxT = Math.min(74, 620 / Math.max(1, mide(rot, 1))), anT = titulo ? mide(rot, pxT) + 84 : 0, chapa = Math.max(0, Math.min(1.03, brinca(g + 0.2))) * (1 - s);
  const [fx, fy] = pts[m - 1], gf = g - fin, ola = (k: number) => Math.sin(g * 7 - k * 1.1) * 5;
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="rut">
    <g opacity={clamp((g + 0.2) / 0.12) * (1 - s)}><L d={d} m={oscura ? 'noche' : 'acero'} w={40} q={sale(clamp((g + 0.2) / 0.35))} />{g > 0.1 && <L d={d} m="blanco" w={5} trama="22 20" o={0.8} />}<L d={d} m="a" w={oscura ? 22 : 30} q={avance} /></g>
    {pts.map(([x, y], k) => { const gk = g - k * ritmo, e = Math.max(0, brinca(gk + 0.05)) * (1 - clamp(s * 1.5 - k * 0.06)), ya = gk > -0.02; return e > 0.01 && <g key={k} transform={`translate(${x} ${y + quieta(gk + k, 2)}) scale(${e})`}>
      <F d={elp(0, 8, r)} m={ya ? 'a' : 'gris'} b="s" /><F d={elp(0, 0, r)} m={ya ? 'a' : 'gris'} b="r" /><F d={elp(0, 0, r * 0.72)} m={q.m} b="l" /><Letrero px={r * 0.98} y={3} color={q.letra}>{String(k + 1)}</Letrero><Onda r={r * 2.1} g={gk} /></g>; })}
    {gf > -0.1 && <g transform={`translate(${fx + 6} ${fy - r * 0.8}) scale(${Math.max(0, brinca(gf + 0.1)) * (1 - s)})`}><L d="M0 0V-150" m="madera" w={11} /><F d={`M4-150C40 ${-166 + ola(0)} 74 ${-134 + ola(1)} 118 ${-150 + ola(2)}V${-84 + ola(2)}C74 ${-68 + ola(1)} 40 ${-100 + ola(0)} 4-84Z`} m="b" b="h" /><Papelitos x={30} y={-150} g={gf - 0.05} n={14} r={120} /></g>}
    {titulo && chapa > 0.01 && <g transform={`translate(0 ${-al / 2 - r - 120})`}><Placa x={-anT / 2} y={-56} w={anT * chapa} h={112} m={oscura ? undefined : 'a'} /><Letrero px={pxT} y={3} color={oscura ? '#fff' : sobre(P.c1)} o={clamp((chapa - 0.75) / 0.25)}>{rot}</Letrero></g>}
  </Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- el concepto */
const DEL_CONCEPTO: Record<string, string> = { EXITO: 'trofeo', SUCCESS: 'trofeo', FRACASO: 'deuda', FAILURE: 'deuda', PROCESO: 'fabrica', PROCESS: 'fabrica', DISCIPLINA: 'mancuerna', DISCIPLINE: 'mancuerna', EQUIPO: 'equipo', TEAM: 'equipo' };
export const ConceptoE: React.FC<Base & { palabra?: string; sub?: string; grafica?: string; objeto?: string }> = ({ palabra = '', sub = '', grafica = '', objeto, ...b }) => {
  const { P, clase, css, mide, brinca, g, s, U, cx, cy, cu, oscura } = usar(b), llano = palabra.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase(), o = objeto || DEL_CONCEPTO[llano] || (grafica === 'baja' ? 'deuda' : grafica === 'sube' ? 'grafico' : 'bombilla');
  const px = Math.min(118, 640 / Math.max(1, mide(palabra, 1))), an = mide(palabra, px) + 110, pxS = Math.min(42, 760 / Math.max(1, mide(sub, 1, true))), chapa = Math.max(0, Math.min(1.03, brinca(g + 0.02))) * (1 - s), giro = g * 7;
  return <AbsoluteFill className={clase}><style>{css}</style>
    <Hoja cu={cu} uid="con" dy={150}><Bajo><g opacity={0.5 * clamp(g / 0.25) * (1 - s)} transform="translate(0 -290)">{Array.from({ length: 12 }, (_, k) => { const a = ((k * 30 + giro) * Math.PI) / 180, b2 = a + 0.13, r1 = 330 * sale(clamp(g / 0.5)); return <path key={k} d={`M0 0L${r1 * Math.cos(a)} ${r1 * Math.sin(a)}L${r1 * Math.cos(b2)} ${r1 * Math.sin(b2)}Z`} fill={P.c1} opacity={0.34} />; })}</g></Bajo></Hoja>
    <Cosa o={o} P={P} cx={cx} cy={cy - 140 * U + 80 * s * U} lado={500 * U} g={g} uid="con" style={{ opacity: clamp((g + 0.26) / 0.1) * (1 - s), transform: `scale(${1 - 0.25 * s})` }} />
    <Hoja cu={cu} uid="con2" dy={150}>{chapa > 0.01 && <g><Placa x={(-an / 2) * chapa} y={-78} w={an * chapa} h={156} m={oscura ? undefined : 'a'} canto={14} /><Letrero px={px} y={4} color={oscura ? '#fff' : sobre(P.c1)} o={clamp((chapa - 0.7) / 0.3)}>{palabra}</Letrero></g>}
      {sub && <g opacity={clamp((g - 0.3) / 0.2) * (1 - s)}><Placa x={-mide(sub, pxS, true) / 2 - 30} y={104} w={mide(sub, pxS, true) + 60} h={70} canto={6} /><Letrero y={141} px={pxS} fina color={placaDe(P).letra}>{sub}</Letrero></g>}</Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- las cajas misterio */
export const MisterioE: React.FC<Base & { n?: number; revelar?: number; texto?: string }> = ({ n = 3, revelar = 0, texto = '', ...b }) => {
  const { P, clase, css, mide, brinca, g, s, cu, oscura } = usar({ y: 58, ...b }), m = Math.max(1, Math.min(5, n)), w = m <= 3 ? 196 : m === 4 ? 160 : 132, h = w * 0.86, f = w * 0.24, paso = w + f + 26, x0 = (-(m - 1) * paso) / 2, mia = revelar > 0 ? Math.min(m, revelar) - 1 : -1;
  const px = Math.min(64, 600 / Math.max(1, mide(texto, 1))), anT = texto ? mide(texto, px) + 80 : 0, abre = 0.55 + 0.18 * (m - 1), ga = g - abre, chapa = Math.max(0, Math.min(1.03, brinca(ga - 0.1))) * (1 - s);
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="mis">
    {Array.from({ length: m }, (_, k) => {
      const gk = g - k * 0.18, sk = clamp(s * 1.5 - k * 0.1), abierta = k === mia && ga > 0, turno = (g * 0.9 - k * 0.42) % (m * 0.42 + 0.7), late = !abierta && gk > 0.5 && turno > 0 && turno < 0.42 ? Math.sin(turno * 46) * (1 - turno / 0.42) : 0, espera = k === mia && !abierta && ga > -0.45 ? Math.sin(g * 60) * 0.7 : 0;
      if (gk < -0.26) return null; const vuela = abierta ? sale(clamp(ga / 0.5)) : 0;
      return <g key={k} transform={`translate(${x0 + k * paso} ${caida(gk, 560, 0.26, 0.08) + 300 * entraEn(sk)}) rotate(${(late + espera) * 4.5} 0 ${h / 2}) scale(${1 + 0.05 * chispa(gk, 10)} ${1 - 0.08 * chispa(gk, 10)})`} opacity={1 - sk}>
        {abierta && <><Bajo><linearGradient id="mishaz" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stopColor={P.c1} stopOpacity="0.85" /><stop offset="1" stopColor={P.c1} stopOpacity="0" /></linearGradient><path transform={`translate(${x0 + k * paso} 0)`} d={pol([[-w * 0.42, -h / 2], [w * 0.42, -h / 2], [w * 0.9, -h * 2.2], [-w * 0.9, -h * 2.2]])} fill="url(#mishaz)" opacity={clamp(ga / 0.2) * (1 - s)} /></Bajo>
          <g transform={`translate(0 ${-h * 0.42 - h * 0.78 * Math.max(0, muelle(ga, 11, 6)) + quieta(ga, 8, 3)}) rotate(${ga * 46})`}><F d={estrella(0, 0, w * 0.44 * clamp(ga / 0.2))} m="oro" b="r" /></g><Papelitos y={-h / 2} g={ga} n={20} r={210} /></>}
        <Caja x={-w / 2} y={-h / 2} w={w} h={h} f={f} m={k % 2 ? 'b' : 'a'}>{abierta && <F d={rr(-w * 0.09, -h / 2, w * 0.18, h, 0)} m="blanco" b="v" sin />}</Caja>
        <g transform={`translate(${70 * vuela} ${-250 * vuela}) rotate(${56 * vuela})`} opacity={1 - clamp((ga - 0.35) / 0.2) * (abierta ? 1 : 0)}><Caja x={-w / 2 - 8} y={-h / 2 - 34} w={w + 16} h={36} f={f} m={k % 2 ? 'b' : 'a'}><F d={rr(-w * 0.09, -h / 2 - 34, w * 0.18, 36, 0)} m="blanco" b="l" sin /></Caja>
          <F d={`M0 ${-h / 2 - 44}C${-w * 0.34} ${-h / 2 - 96} ${-w * 0.38} ${-h / 2 - 40} 0 ${-h / 2 - 44}C${w * 0.38} ${-h / 2 - 40} ${w * 0.34} ${-h / 2 - 96} 0 ${-h / 2 - 44}Z`} m="blanco" b="v" /></g>
        {!abierta && <Bulto txt="?" y={h * 0.08} px={h * 0.74} m={oscura ? 'a' : 'blanco'} fondo={0.5} />}<Polvo y={h / 2} r={w * 0.7} g={gk} /></g>;
    })}
    {texto && chapa > 0.01 && <g transform={`translate(0 ${h / 2 + 100})`}><Placa x={(-anT / 2) * chapa} y={-50} w={anT * chapa} h={100} /><Letrero px={px} y={3} color={placaDe(P).letra} o={clamp((chapa - 0.7) / 0.3)}>{texto}</Letrero></g>}
  </Hoja></AbsoluteFill>;
};
const entraEn = (q: number) => q * q;

/* ---------------------------------------------------------------------------------------------------- el avión de papel */
export const AvionE: React.FC<Base & { esc?: number; entra?: number }> = ({ esc = 1, entra = 0, golpe, ...b }) => {
  const { clase, css, g, s, cu } = usar({ ...b, golpe: golpe ?? entra + 0.62 }), v = clamp((g + 0.62) / 0.62), q = suave(v), k = 1.35 * esc;
  // un rizo que entra por la izquierda, gira y se queda planeando en su sitio
  const donde = (u: number): [number, number] => { const a = u * Math.PI * 2; return [-620 * (1 - u) + 120 * Math.sin(a) * (1 - u), 250 * (1 - u) - 190 * Math.sin(u * Math.PI) + 40 * (1 - Math.cos(a)) * (1 - u)]; };
  const [x, y] = donde(q), [x2, y2] = donde(Math.min(1, q + 0.02)), giro = v < 1 ? (Math.atan2(y2 - y, x2 - x) * 180) / Math.PI : -8, fuera = entraEn(s);
  const cola = Array.from({ length: 22 }, (_, i) => donde(q * (i / 21))).map(p => p.map(n => n.toFixed(1)).join(' ')).join('L');
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="avi">{g > -0.62 && <><L d={'M' + cola} m="blanco" w={7} trama="3 20" o={0.85 * (1 - clamp((g - 0.5) / 0.6))} />
    <g transform={`translate(${x + 760 * fuera} ${y - 420 * fuera + quieta(g, 11, 2.2)}) rotate(${giro + 8 + quieta(g, 3, 1.6) - 16 * fuera}) scale(${k})`}>
      <F d={pol([[-128, -34], [138, -8], [-56, 26]])} m="blanco" b="l" /><F d={pol([[-56, 26], [138, -8], [-74, 86]])} m="claro" b="s" /><F d={pol([[-56, 26], [138, -8], [-14, 52]])} m="a" b="v" /><F d={pol([[-14, 52], [138, -8], [38, 96]])} m="blanco" b="d" /></g>
    <Onda r={150} g={g} /></>}</Hoja></AbsoluteFill>;
};
