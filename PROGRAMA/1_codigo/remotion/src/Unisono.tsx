// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/Unisono.tsx — v6.14: el caption y su motion son UNA pieza (edicion_pro_unisono.py la planifica; ese caption se apaga).
// Redibuja las palabras del bloque con SUS píxeles (las capas de render_sin_resolve: la letra, el color y el sitio del estilo escogido) y, en el
// cuadro en que cae la palabra clave (`golpes`), esa palabra ES el gráfico: la cifra cuenta, lo negado se tacha, la lista se va marcando.
//   porcentaje  personas o barra que se llenan        dinero   barras que suben            tiempo      esfera; con `antes`, dos barras (6 horas → 10 minutos)
//   dias        casillas que se marcan                fecha    hoja de calendario          pasos       línea de pasos: cada uno cae con su palabra
//   tachado     raya a mano sobre la palabra          corte    la palabra se parte         fila        redes o cosas, una a una con su palabra
//   lugar/ruta  pin que cae · avión de A a B          icono    lo que se nombra            opciones    A / B            cta         comentar, seguir…
//   enfasis     subrayado, rayos o marcador           pregunta signo que se asienta
// Colores, letra y curva vienen del estilo (`piel`). `zona` = el hueco libre de caras y captions donde vive el gráfico (px del cuadro).
import { useCuadro, Vista } from './estilo/comun';
import { datoE } from './estilo/Datos';
import { AbsoluteFill, Img, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { useEffect, useState } from 'react';
import { clamp } from './comun';

type Capa = { i: string; x: number; y: number; w: number; h: number; t0: number; t1: number; e: number; s: number; seco?: boolean; g?: number };
type Piel = {
  c1: string; c2: string; tinta: string; fondo: string; curva: 'rebote' | 'suave' | 'seca'; forma: 'redonda' | 'recta' | 'fina'; brillo: number; borde: number;
  letra?: string; letra2?: string; mayus?: boolean; claro?: boolean;       // claro: sobre el papel blanco de Motions completo
};
type Dato = { t: number; texto?: string; img?: string; logo?: string; bandera?: string; valor?: number; num?: string; unidad?: string };
export type UnisonoProps = {
  capas?: Capa[]; tipo?: string; golpes?: number[]; zona?: number[]; piel?: Partial<Piel>; clave?: number[]; items?: Dato[]; variante?: string;
  cuenta?: { de: number; a: number; pre?: string; pos?: string; miles?: string; dec?: number; em?: number; x?: number; base?: number }; sale?: number; energia?: number;
  abraza?: number[];                                                     // la tarjeta que recoge caption y gráfico (estilos de letra pequeña)
  hasta?: number;                                                        // hasta cuándo está en pantalla la palabra clave (lo que la toca se va con ella)
};

const CURVAS = {
  rebote: (q: number) => (q <= 0 ? 0 : 1 - Math.exp(-7.5 * q) * Math.cos(10 * q)),
  suave: (q: number) => 1 - Math.pow(1 - clamp(q), 4),
  seca: (q: number) => 1 - Math.pow(1 - clamp(q * 1.8), 3),
};
const io = (q: number) => { const x = clamp(q); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const rgba = (h: string, a: number) => {
  const n = parseInt(String(h || '#ffffff').replace('#', '').slice(0, 6), 16) || 0;
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};
const luz = (h: string) => { const n = parseInt(h.replace('#', ''), 16) || 0; return (0.3 * ((n >> 16) & 255) + 0.59 * ((n >> 8) & 255) + 0.11 * (n & 255)) / 255; };
const rojiza = (h: string) => { const n = parseInt(h.replace('#', ''), 16) || 0, r = (n >> 16) & 255; return r > 140 && ((n >> 8) & 255) < r * 0.45 && (n & 255) < r * 0.55; };
/** Lo que aún no está lleno: gris sobre blanco o blanco sobre oscuro. */
const vacio = (P: Piel, a: number) => (P.claro ? `rgba(24,28,44,${a * 0.5})` : `rgba(255,255,255,${a})`);
const texto = (P: Piel) => (P.claro ? '#15161a' : '#ffffff');
const sobre = (h: string) => (luz(h) > 0.6 ? '#111214' : '#ffffff');

/** La letra del estilo (el archivo de la fuente, dentro de las props): cifras que cuentan y rótulos con la MISMA letra que el caption. */
const useLetras = (a?: string, b?: string) => {
  const [h] = useState(() => delayRender('letra del estilo'));
  useEffect(() => {
    const una = async (n: string, d?: string) => { const f = new FontFace(n, `url(${d || staticFile('fuentes/inter-700.ttf')})`); await f.load(); document.fonts.add(f); };
    Promise.all([una('UniA', a), una('UniB', b || a)]).then(() => continueRender(h)).catch(() => continueRender(h));
  }, [h, a, b]);
};

type Ctx = { abrazado?: boolean; t: number; Z: { x: number; y: number; w: number; h: number }; K: { x: number; y: number; w: number; h: number }; P: Piel; U: number; g: (n: number) => number;
  curva: (q: number) => number; items: Dato[]; sale: number; E: number; variante: string };
const sombra = (U: number) => `drop-shadow(0 ${5 * U}px ${12 * U}px rgba(0,0,0,.42))`;
const radio = (P: Piel, r: number) => (P.forma === 'redonda' ? r : P.forma === 'fina' ? Math.min(r, 6) : r * 0.28);
const Rotulo: React.FC<{ x: number; y: number; px: number; P: Piel; o?: number; color?: string; ancla?: 'middle' | 'start' | 'end'; fuerte?: boolean; children: React.ReactNode }> =
  ({ x, y, px, P, o = 1, color, ancla = 'middle', fuerte, children }) => (
    <div style={{ position: 'absolute', left: x, top: y, fontFamily: `${fuerte ? "'UniA'" : "'UniB'"}, 'Segoe UI', sans-serif`, fontSize: px, lineHeight: 1, opacity: o, color: color || P.tinta,
      transform: `translate(${ancla === 'middle' ? '-50%' : ancla === 'end' ? '-100%' : '0'}, -50%)`, whiteSpace: 'nowrap', textTransform: P.mayus ? 'uppercase' : 'none',
      textShadow: P.claro ? 'none' : '0 2px 10px rgba(0,0,0,.45)' }}>{children}</div>
  );

/** El fondo del gráfico: nace del borde del caption y lo sostiene sobre cualquier video (una camisa blanca se comía las cifras). */
const Panel: React.FC<{ c: Ctx; x: number; y: number; w: number; h: number; antes?: number }> = ({ c, x, y, w, h, antes = 0.16 }) => {
  if (c.abrazado) { return null; }
  const e = CURVAS.suave((c.g(0) + antes) / 0.34), abajo = y > c.K.y, r = radio(c.P, Math.min(h * 0.3, 34 * c.U));
  return <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, borderRadius: r, background: c.P.claro ? '#ffffff' : c.P.forma === 'recta' ? 'rgba(8,8,10,.88)' : 'linear-gradient(180deg, rgba(22,24,30,.74), rgba(10,11,14,.82))',
    border: c.P.forma === 'recta' ? 'none' : `${Math.max(1, 1.5 * c.U)}px solid ${c.P.claro ? 'rgba(24,28,44,.08)' : 'rgba(255,255,255,.16)'}`, boxSizing: 'border-box', transformOrigin: abajo ? '50% 0' : '50% 100%', transform: `scale(${0.72 + 0.28 * e}, ${e})`, opacity: clamp(e * 1.6), boxShadow: c.P.claro ? `0 ${26 * c.U}px ${60 * c.U}px rgba(40,50,110,.16), 0 ${4 * c.U}px ${12 * c.U}px rgba(40,50,110,.08)` : `0 ${10 * c.U}px ${30 * c.U}px rgba(0,0,0,.34)` }} />;
};

/* ------------------------------------------------------------------------------------------------ los gráficos */
const Persona: React.FC<{ w: number; h: number; c: string; llena: number; vacia: string; id: string }> = ({ w, h, c, llena, vacia, id }) => (
  <svg width={w} height={h} viewBox="0 0 40 74" style={{ overflow: 'visible' }}>
    <defs><clipPath id={id}><rect x={0} y={0} width={40 * llena} height={74} /></clipPath></defs>
    {[[vacia, undefined], [c, `url(#${id})`]].map(([col, clip], k) => (
      <g key={k} fill={col} clipPath={clip}><circle cx={20} cy={11} r={10} /><path d="M6 33 a9 9 0 0 1 9 -9 h10 a9 9 0 0 1 9 9 v19 a3.4 3.4 0 0 1 -6.8 0 v-14 h-1 v30 a4 4 0 0 1 -8 0 h-1 a4 4 0 0 1 -0 0 v0 h-2 a4 4 0 0 1 -3.4 -4 v-26 h-1 v14 a3.4 3.4 0 0 1 -6.8 0 z" /></g>
    ))}
  </svg>
);

const Porcentaje: React.FC<Ctx> = (c) => {
  const { Z, P, U, g, curva, items, variante } = c;
  const v = (items[0]?.valor ?? 50) / 100, q = io(g(0) / 0.75);
  if (variante === 'gente') {
    const n = 10, h = Math.min(Z.h * 0.7, 150 * U), w = h * 0.54, paso = Math.min(w * 1.3, (Z.w - 50 * U) / n), x0 = Z.x + (Z.w - paso * n) / 2;
    return <><Panel c={c} x={x0 - 30 * U} y={Z.y} w={paso * n + 60 * U} h={Z.h} />{Array.from({ length: n }, (_, k) => {
      const e = curva((g(0) + 0.1 - k * 0.028) / 0.34), ll = clamp(v * n * q - k);
      return <div key={k} style={{ position: 'absolute', left: x0 + paso * k + (paso - w) / 2, top: Z.y + (Z.h - h) / 2, transform: `translateY(${(1 - e) * 46 * U}px) scale(${0.7 + 0.3 * e + 0.1 * Math.sin(Math.PI * clamp(ll))})`, transformOrigin: '50% 100%', opacity: clamp(e * 1.6) }}>
        <Persona w={w} h={h} c={P.c1} llena={ll} vacia={vacio(P, 0.24)} id={`p${k}`} /></div>;
    })}</>;
  }
  const h = Math.min(Z.h * 0.6, 76 * U), w = Math.min(Z.w, 800 * U), x = Z.x + (Z.w - w) / 2, y = Z.y + (Z.h - h) / 2, e = curva((g(0) + 0.12) / 0.3);
  return <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, borderRadius: radio(P, h / 2), background: P.claro ? '#e9ebf3' : 'rgba(12,13,16,.72)', border: `${Math.max(2, 5 * U)}px solid rgba(255,255,255,.9)`, transform: `scaleX(${e})`, filter: sombra(U), overflow: 'hidden' }}>
    <div style={{ position: 'absolute', inset: 0, width: `${v * q * 100}%`, borderRadius: radio(P, h / 2), background: `linear-gradient(90deg, ${P.c2}, ${P.c1})`, boxShadow: `0 0 ${36 * U}px ${rgba(P.c1, 0.8 * P.brillo)}` }}>
      <div style={{ position: 'absolute', right: 0, top: 0, bottom: 0, width: h * 0.5, background: 'rgba(255,255,255,.55)', filter: `blur(${h * 0.16}px)` }} /></div>
  </div>;
};

const Dinero: React.FC<Ctx> = (c) => {
  const { Z: Z0, P, U, g, curva } = c, Z = { x: Z0.x + 40 * U, y: Z0.y + Z0.h * 0.13, w: Z0.w - 80 * U, h: Z0.h * 0.74 };
  const n = 9, w = Math.min(Z.w, 720 * U), x0 = Z.x + (Z.w - w) / 2, an = (w / n) * 0.7, alto = Z.h;
  const hs = [0.2, 0.28, 0.25, 0.38, 0.46, 0.42, 0.62, 0.78, 1];
  const pt = (k: number): [number, number] => [x0 + (w / n) * (k + 0.5), Z.y + Z.h - alto * hs[k] * 0.94];
  const q = io((g(0) - 0.08) / 0.62), largo = q * (n - 1);
  const pts = Array.from({ length: n }, (_, k) => pt(k)).filter((_, k) => k <= largo);
  const r = Math.min(n - 1, Math.floor(largo)), f = largo - r;
  if (r < n - 1) { const a = pt(r), b = pt(r + 1); pts.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]); }
  const p = pts[pts.length - 1];
  return <div style={{ position: 'absolute', inset: 0 }}><Panel c={c} x={x0 - 34 * U} y={Z0.y} w={w + 68 * U} h={Z0.h} />
    {hs.map((h, k) => { const e = curva((g(0) + 0.1 - k * 0.035) / 0.36), ult = k === n - 1; return <div key={k} style={{ position: 'absolute', left: x0 + (w / n) * k + (w / n - an) / 2, width: an, bottom: undefined, top: Z.y + Z.h - alto * h * e, height: alto * h * e,
      borderRadius: `${radio(P, an * 0.28)}px ${radio(P, an * 0.28)}px 0 0`, background: ult ? `linear-gradient(180deg, ${P.c1}, ${P.c2})` : vacio(P, 0.2 + 0.05 * k), boxShadow: ult ? `0 0 ${34 * U}px ${rgba(P.c1, 0.7 * P.brillo)}` : 'none' }} />; })}
    <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', overflow: 'visible' }}>
      <polyline points={pts.map(a => a.join(',')).join(' ')} fill="none" stroke={P.c1} strokeWidth={7 * U} strokeLinecap="round" strokeLinejoin="round" />
      {q > 0.02 && <circle cx={p[0]} cy={p[1]} r={(11 + 7 * clamp(1 - Math.abs(g(0) - 0.75) * 5)) * U} fill="#fff" stroke={P.c1} strokeWidth={6 * U} />}
    </svg>
  </div>;
};

const Esfera: React.FC<{ cx: number; cy: number; r: number; P: Piel; U: number; q: number; vueltas: number }> = ({ cx, cy, r, P, U, q, vueltas }) => {
  const c = 2 * Math.PI * r, ang = 360 * vueltas * q;
  return <svg style={{ position: 'absolute', left: cx - r - 20 * U, top: cy - r - 20 * U, width: 2 * r + 40 * U, height: 2 * r + 40 * U, overflow: 'visible' }} viewBox={`${-r - 20 * U} ${-r - 20 * U} ${2 * r + 40 * U} ${2 * r + 40 * U}`}>
    <circle r={r} fill="rgba(12,13,16,.62)" stroke={rgba(P.tinta, 0.3)} strokeWidth={r * 0.13} />
    <circle r={r} fill="none" stroke={P.c1} strokeWidth={r * 0.13} strokeLinecap={P.forma === 'recta' ? 'butt' : 'round'} strokeDasharray={`${c * clamp(ang / 360)} ${c}`} transform="rotate(-90)" />
    {Array.from({ length: 12 }, (_, k) => <line key={k} x1={0} y1={-r * 0.8} x2={0} y2={-r * (k % 3 ? 0.73 : 0.64)} stroke={rgba(P.tinta, k % 3 ? 0.45 : 0.9)} strokeWidth={r * 0.04} transform={`rotate(${k * 30})`} />)}
    <line x1={0} y1={r * 0.12} x2={0} y2={-r * 0.6} stroke={P.tinta} strokeWidth={r * 0.075} strokeLinecap="round" transform={`rotate(${ang})`} />
    <line x1={0} y1={0} x2={0} y2={-r * 0.38} stroke={P.tinta} strokeWidth={r * 0.1} strokeLinecap="round" transform={`rotate(${ang / 12 + 40})`} /><circle r={r * 0.09} fill={P.c1} />
  </svg>;
};

const Tiempo: React.FC<Ctx> = (c) => {
  const { Z, P, U, g, curva, items } = c;
  if (items.length >= 2) {                                               // antes → ahora: dos barras en proporción (de verdad: con sus minutos)
    const h = Math.min(Z.h * 0.37, 84 * U), sep = h * 0.18, w = Math.min(Z.w - 40 * U, 820 * U), x = Z.x + (Z.w - w) / 2, y = Z.y + (Z.h - 2 * h - sep) / 2;
    const m = Math.max(items[0].valor || 1, items[1].valor || 1), baja = clamp((g(1) + 0.05) / 0.3);
    return <><Panel c={c} x={x - 20 * U} y={y - 18 * U} w={w + 40 * U} h={2 * h + sep + 36 * U} />{[0, 1].map(k => {
      const e = curva(g(k) / 0.45), f = Math.max(0.055, (items[k].valor || 0) / m), col = vacio(P, 0.42 - 0.2 * baja), l = Math.min(w * f * e, w);                      // (el rebote no la saca de su tarjeta)
      const dentro = f > 0.5;
      return g(k) > -0.02 && <div key={k} style={{ position: 'absolute', left: x, top: y + k * (h + sep), width: w, height: h }}>
        <div style={{ position: 'absolute', left: 0, top: 0, height: h, width: l, background: k ? `linear-gradient(90deg, ${P.c1}, ${P.c2})` : col, borderRadius: radio(P, h * 0.32), boxShadow: k ? `0 0 ${34 * U}px ${rgba(P.c1, 0.75 * P.brillo)}` : 'none' }} />
        <Rotulo x={dentro ? 22 * U : l + 18 * U} y={h / 2 + 1} px={h * 0.62} P={{ ...P, tinta: texto(P) }} o={clamp(g(k) / 0.2)} ancla="start" color={dentro && k ? '#fff' : texto(P)} fuerte={!!k}>{items[k].num} {items[k].unidad}</Rotulo>
        {!k && baja > 0 && <div style={{ position: 'absolute', left: 14 * U, top: h * 0.5 - 3 * U, height: 7 * U, width: Math.min(l - 28 * U, h * 0.36 * (String(items[k].num).length + String(items[k].unidad).length + 1)) * io(baja), background: texto(P), borderRadius: 9 }} />}
      </div>;
    })}</>;
  }
  const r = Math.min(Z.h * 0.42, 105 * U), e = curva((g(0) + 0.12) / 0.36);
  return <div style={{ position: 'absolute', inset: 0, transformOrigin: `${Z.x + Z.w / 2}px ${Z.y + Z.h / 2}px`, transform: `scale(${e})`, opacity: clamp(e * 2), filter: sombra(U) }}>
    <Esfera cx={Z.x + Z.w / 2} cy={Z.y + Z.h / 2} r={r} P={P} U={U} q={io(g(0) / 0.9)} vueltas={items[0]?.unidad?.toLowerCase().startsWith('h') ? 1 : 0.78} /></div>;
};

const Palomita: React.FC<{ s: number; c: string; q: number }> = ({ s, c, q }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" style={{ position: 'absolute', left: '50%', top: '50%', transform: 'translate(-50%,-50%)' }}>
    <path d="M5 12.6 L10 17.4 L19.4 7" fill="none" stroke={c} strokeWidth={3.6} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={24} strokeDashoffset={24 * (1 - clamp(q))} /></svg>
);

const Dias: React.FC<Ctx> = ({ Z, P, U, g, curva, items }) => {
  const n = Math.round(clamp(items[0]?.valor || 7, 2, 10)), l = Math.min(Z.h * 0.86, (Z.w / n) * 0.86, 124 * U), paso = l * 1.17, x0 = Z.x + (Z.w - paso * n + (paso - l)) / 2, y = Z.y + (Z.h - l) / 2;
  const cada = Math.min(0.09, 0.7 / n);
  return <>{Array.from({ length: n }, (_, k) => {
    const e = curva((g(0) + 0.14 - k * 0.022) / 0.3), m = g(0) - 0.04 - k * cada, on = clamp(m / 0.1), s = 1 + 0.16 * Math.exp(-9 * Math.max(0, m)) * (m > 0 ? 1 : 0);
    return <div key={k} style={{ position: 'absolute', left: x0 + k * paso, top: y, width: l, height: l, borderRadius: radio(P, l * 0.24), transform: `scale(${e * s})`, opacity: clamp(e * 2), filter: sombra(U),
      background: on ? `linear-gradient(160deg, ${P.c1}, ${P.c2})` : P.claro ? '#ffffff' : 'rgba(14,15,18,.78)', border: `${Math.max(2, 4 * U)}px solid ${on ? 'rgba(255,255,255,.9)' : P.claro ? 'rgba(24,28,44,.14)' : 'rgba(255,255,255,.5)'}`, boxSizing: 'border-box' }}>
      <Palomita s={l * 0.72} c={sobre(P.c1)} q={m / 0.14} /></div>;
  })}</>;
};

const Fecha: React.FC<Ctx> = ({ t, Z, P, U, g, curva, items }) => {
  const h = Math.min(Z.h, 215 * U), w = h * 0.92, x = Z.x + (Z.w - w) / 2, y = Z.y + (Z.h - h) / 2, e = curva((g(0) + 0.34) / 0.34), dia = items[0]?.valor || 1;
  const pasa = clamp((g(0) + 0.26) / 0.3), n = 4, k = Math.min(n - 1, Math.floor(pasa * n)), f = pasa >= 1 ? 0 : pasa * n - k, num = Math.max(1, dia - (n - 1 - k)) || dia, golpe = Math.exp(-8 * Math.max(0, g(0))) * (g(0) > 0 ? 1 : 0);
  const hoja = (v: number, giro: number, z: number) => <div key={z} style={{ position: 'absolute', left: 0, right: 0, top: h * 0.27, bottom: 0, background: '#f7f4ee', borderRadius: `0 0 ${radio(P, h * 0.1)}px ${radio(P, h * 0.1)}px`, transformOrigin: '50% 0', transform: `perspective(${900 * U}px) rotateX(${-giro}deg)`, zIndex: z, overflow: 'hidden' }}>
    <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: "'UniA', sans-serif", fontSize: h * 0.52, lineHeight: 1, color: '#15161a' }}>{v}</div></div>;
  return <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, transform: `translateY(${(1 - e) * 60 * U}px) scale(${(0.8 + 0.2 * e) * (1 + 0.09 * golpe)}) rotate(${-3 * golpe}deg)`, opacity: clamp(e * 1.8), filter: sombra(U) }}>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: h * 0.28, background: `linear-gradient(90deg, ${P.c1}, ${P.c2})`, borderRadius: `${radio(P, h * 0.1)}px ${radio(P, h * 0.1)}px 0 0`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: "'UniB', sans-serif", fontSize: h * 0.15, color: sobre(P.c1), textTransform: 'uppercase', zIndex: 5 }}>{items[0]?.texto || ''}</div>
    {hoja(num, 0, 1)}{f > 0 && k > 0 && hoja(Math.max(1, num - 1), 0, 0)}{pasa < 1 && hoja(num, 88 * io(f), 2)}
    {[0.26, 0.74].map(q => <div key={q} style={{ position: 'absolute', left: w * q - 5 * U, top: -h * 0.06, width: 10 * U, height: h * 0.16, borderRadius: 6 * U, background: '#e9e9ee', zIndex: 6 }} />)}
    <span style={{ display: 'none' }}>{t}</span>
  </div>;
};

const Pasos: React.FC<Ctx> = (c) => {
  const { Z, P, U, g, curva, items } = c;
  const n = Math.max(2, items.length), d = Math.min(Z.h * 0.5, 104 * U), w = Math.min(Z.w - d * 1.9, 620 * U), x0 = Z.x + (Z.w - w) / 2, y = Z.y + Math.min(Z.h * 0.36, d * 0.62 + (Z.h - d * 1.55) / 2);
  const ent = curva((g(0) + 0.16) / 0.36);
  let av = 0; items.forEach((_, k) => { if (k) av += io((g(k) + 0.2) / 0.24); });
  const dentro = Z.h * 0.32 > 20 * U;
  return <div style={{ position: 'absolute', inset: 0, opacity: clamp(ent * 1.6) }}><Panel c={c} x={x0 - d * 0.95} y={Z.y} w={w + d * 1.9} h={Z.h} />
    <div style={{ position: 'absolute', left: x0, top: y - 5 * U, width: w * ent, height: 10 * U, borderRadius: 9, background: vacio(P, 0.28) }} />
    <div style={{ position: 'absolute', left: x0, top: y - 5 * U, width: (w * av) / (n - 1), height: 10 * U, borderRadius: 9, background: `linear-gradient(90deg, ${P.c2}, ${P.c1})`, boxShadow: `0 0 ${20 * U}px ${rgba(P.c1, 0.8 * P.brillo)}` }} />
    {items.map((it, k) => {
      const x = x0 + (w * k) / (n - 1), on = curva(g(k) / 0.34), hecho = k < n - 1 ? clamp((g(k + 1) + 0.1) / 0.16) : 0, s = (0.62 * ent + 0.38 * clamp(on * 1.0)) * (g(k) > 0 ? 1 + 0.2 * Math.exp(-8 * g(k)) : 1);
      return <div key={k}><div style={{ position: 'absolute', left: x - d / 2, top: y - d / 2, width: d, height: d, borderRadius: P.forma === 'recta' ? d * 0.16 : d, transform: `scale(${s})`, boxSizing: 'border-box',
        background: g(k) > 0 ? `linear-gradient(150deg, ${P.c1}, ${P.c2})` : P.claro ? '#ffffff' : 'rgba(18,19,23,.92)', border: `${4 * U}px solid ${g(k) > 0 ? rgba('#ffffff', 0.9) : P.claro ? 'rgba(24,28,44,.18)' : rgba(P.tinta, 0.4)}` }}>
        <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: "'UniA', sans-serif", fontSize: d * 0.5, lineHeight: 1, color: g(k) > 0 ? sobre(P.c1) : P.claro ? 'rgba(24,28,44,.4)' : rgba(P.tinta, 0.6), opacity: 1 - hecho }}>{k + 1}</div>
        <Palomita s={d * 0.62} c={sobre(P.c1)} q={hecho} /></div>
        {dentro && it.texto && <Rotulo x={x} y={y + d * 0.5 + 28 * U} px={Math.min(40 * U, Z.h * 0.2, (w / (n - 1)) * 0.17) * (P.forma === 'fina' ? 1.25 : 1)} P={{ ...P, tinta: texto(P) }} o={clamp(g(k) / 0.18)}>{it.texto}</Rotulo>}</div>;
    })}
  </div>;
};

const Logo: React.FC<{ r: string; s: number }> = ({ r, s }) => {
  const C: Record<string, string> = { whatsapp: '#25D366', instagram: 'linear-gradient(45deg,#FEDA75,#FA7E1E 25%,#D62976 55%,#962FBF 78%,#4F5BD5)', youtube: '#FF0033', facebook: '#1877F2', tiktok: '#0b0b0d', web: '#2F6BFF', x: '#0b0b0d', telegram: '#29A9EA', linkedin: '#0A66C2', spotify: '#1DB954', correo: '#EA4335' };
  const b = { fill: 'none', stroke: '#fff', strokeWidth: 2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const };
  const D: Record<string, React.ReactNode> = {
    whatsapp: <><path d="M4.6 19.4 L5.7 15.6 A8 8 0 1 1 8.6 18.4 Z" {...b} /><path d="M9 8.6 c.4-.9 1.3-.7 1.5-.1 l.5 1.3 c.1.4-.6.9-.5 1.2 .4 1 1.4 2 2.5 2.5 .3.1.8-.6 1.2-.5 l1.4.6 c.6.3.6 1.2-.1 1.6 -2.6 1.5-7.4-3.500-6.500-6.600z" fill="#fff" /></>,
    instagram: <><rect x={4.6} y={4.6} width={14.8} height={14.8} rx={4.4} {...b} /><circle cx={12} cy={12} r={3.5} {...b} /><circle cx={16.4} cy={7.6} r={1.1} fill="#fff" /></>,
    youtube: <path d="M9 7.400 L17.400 12 L9 16.600 Z" fill="#fff" />, facebook: <path d="M13.400 20 v-7 h2.400 l.4-2.700 h-2.800 V8.600 c0-.9.4-1.400 1.500-1.400 h1.400 V4.700 c-3.200-.5-5.300.5-5.300 3.500 v2.100 H8.600 V13 H11 v7 z" fill="#fff" />,
    tiktok: <path d="M13 4.500 v10.200 a3 3 0 1 1-3-3 M13 4.500 c.3 2.300 1.900 3.800 4.200 4" {...b} strokeWidth={2.500} />, web: <><circle cx={12} cy={12} r={7.400} {...b} /><path d="M4.800 12 H19.200 M12 4.600 c-4 4-4 10.800 0 14.800 M12 4.600 c4 4 4 10.800 0 14.800" {...b} strokeWidth={1.700} /></>,
    x: <path d="M6 5.500 L18 18.500 M18 5.500 L6 18.500" {...b} strokeWidth={2.600} />, telegram: <path d="M4.500 11.800 L19 5.600 L16.600 18 L11.800 14.600 L9.600 16.800 L9.400 13.200 L15.600 8.400 L7.800 12.900 Z" fill="#fff" />,
    linkedin: <path d="M6 9.500 V18 M6 6.300 v.1 M10.500 18 V9.500 M10.500 13 c0-4.500 7-4.800 7 0 V18" {...b} strokeWidth={2.500} />, spotify: <path d="M6 9.300 c4-1.300 8.500-.9 12 1 M7 12.700 c3.300-1 6.700-.6 9.600.9 M7.800 15.800 c2.600-.7 5-.4 7.200.7" {...b} />, correo: <><rect x={4.500} y={6.500} width={15} height={11} rx={1.800} {...b} /><path d="M5 7.500 L12 13 L19 7.500" {...b} /></>,
  };
  return <div style={{ width: s, height: s, borderRadius: s * 0.27, background: C[r] || C.web, boxShadow: 'inset 0 0 0 1.500px rgba(255,255,255,.25)' }}><svg width={s} height={s} viewBox="0 0 24 24">{D[r] || D.web}</svg></div>;
};

const Fila: React.FC<Ctx> = ({ t, Z, P, U, g, curva, items }) => {
  const n = Math.max(1, items.length), s = Math.min(Z.h * 0.82, 165 * U, (Z.w / n) * 0.8), paso = Math.min(s * 1.3, Z.w / n);
  const vistos = items.map((_, k) => io((g(k) + 0.12) / 0.26)), total = vistos.reduce((a, b) => a + b, 0);
  let x = Z.x + Z.w / 2 - (total * paso) / 2;
  return <>{items.map((it, k) => {
    const cx = x + (vistos[k] * paso) / 2; x += vistos[k] * paso;
    const e = curva((g(k) + 0.07) / 0.4), giro = (1 - clamp(e)) * -28, flota = Math.sin((t + k * 0.7) * 2.200) * 5 * U * clamp(g(k) * 2 - 0.6);
    if (g(k) < -0.07) { return null; }
    return <div key={k} style={{ position: 'absolute', left: cx - s / 2, top: Z.y + (Z.h - s) / 2 + flota, width: s, height: s, transform: `scale(${Math.max(0, e)}) rotate(${giro}deg)`, filter: sombra(U) }}>
      <div style={{ position: 'absolute', left: '50%', top: '50%', width: s, height: s, borderRadius: s, border: `${5 * U}px solid ${P.c1}`, transform: `translate(-50%,-50%) scale(${1 + 0.9 * io(g(k) / 0.5)})`, opacity: 0.8 * (1 - clamp(g(k) / 0.45)) }} />
      {it.logo ? <Logo r={it.logo} s={s} /> : <Img src={staticFile(it.img || 'stickers/rcs_emoji_star.png')} style={{ width: s, height: s, objectFit: 'contain' }} />}</div>;
  })}</>;
};

const Icono: React.FC<Ctx> = ({ t, Z, P, U, g, curva, items, E, variante }) => {
  const s = Math.min(Z.h * 0.98, 235 * U), cx = Z.x + Z.w / 2, cy = Z.y + Z.h / 2, e = curva((g(0) + 0.07) / 0.46), r = clamp(g(0) / 0.5), flota = Math.sin(t * 2.300) * 6 * U;
  return <>
    {variante !== 'limpio' && <div style={{ position: 'absolute', left: cx - s * 0.56, top: cy - s * 0.42, width: s * 1.12, height: s * 0.84, borderRadius: P.forma === 'recta' ? s * 0.08 : s, background: `linear-gradient(135deg, ${P.c1}, ${P.c2})`, transform: `scale(${curva((g(0) + 0.05) / 0.32)}) rotate(${-6 + 6 * clamp(e)}deg)`, opacity: 0.94, filter: sombra(U) }} />}
    <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', overflow: 'visible' }}>{E > 0.6 && Array.from({ length: 12 }, (_, k) => {
      const a = (k / 12) * Math.PI * 2 + 0.26, r0 = s * (0.58 + 0.34 * io(r)), r1 = s * (0.66 + 0.46 * io(r));
      return r > 0 && r < 1 && <line key={k} x1={cx + Math.cos(a) * r0} y1={cy + Math.sin(a) * r0} x2={cx + Math.cos(a) * r1} y2={cy + Math.sin(a) * r1} stroke={k % 2 ? P.c1 : P.tinta} strokeWidth={7 * U * (1 - r)} strokeLinecap="round" />; })}</svg>
    <Img src={staticFile(items[0]?.img || 'stickers/rcs_emoji_star.png')} style={{ position: 'absolute', left: cx - s / 2, top: cy - s / 2 + flota * clamp(g(0) - 0.4), width: s, height: s, objectFit: 'contain', transform: `translateY(${(1 - e) * 70 * U}px) scale(${Math.max(0, 0.3 + 0.7 * e)}) rotate(${(1 - e) * 24}deg)`, opacity: clamp((g(0) + 0.07) / 0.08), filter: sombra(U) }} />
  </>;
};

const Bandera: React.FC<{ iso?: string; s: number; P: Piel; U: number }> = ({ iso, s, P, U }) => (
  <div style={{ width: s, height: s, borderRadius: s, overflow: 'hidden', border: `${5 * U}px solid #fff`, boxSizing: 'border-box', background: `linear-gradient(150deg, ${P.c1}, ${P.c2})`, position: 'relative' }}>
    {iso ? <Img src={staticFile(`mapa/banderas/${iso}.svg`)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
      : <div style={{ position: 'absolute', left: '50%', top: '50%', width: s * 0.3, height: s * 0.3, borderRadius: s, background: sobre(P.c1), transform: 'translate(-50%,-50%)' }} />}</div>
);

const Lugar: React.FC<Ctx> = ({ Z, P, U, g, curva, items }) => {
  if (items.length >= 2) {                                               // la ruta: cada sitio cae con su nombre y el avión va de uno a otro
    const n = items.length, d = Math.min(Z.h * 0.44, 96 * U), w = Math.min(Z.w - d * 1.1, 690 * U), x0 = Z.x + (Z.w - w) / 2, y = Z.y + Z.h * 0.6, alto = Math.min(Z.h * 0.5, 120 * U);
    let av = 0; items.forEach((_, k) => { if (k) av += io((g(k) + 0.42) / 0.46); });
    const tramo = Math.min(n - 2, Math.floor(Math.min(av, n - 1 - 1e-6))), f = clamp(av - tramo);
    const p = (k: number, q: number) => { const a = x0 + (w * k) / (n - 1), b = x0 + (w * (k + 1)) / (n - 1); return [a + (b - a) * q, y - Math.sin(Math.PI * q) * alto]; };
    const [ax, ay] = p(tramo, f), [bx, by] = p(tramo, Math.min(1, f + 0.02)), ang = (Math.atan2(by - ay, bx - ax) * 180) / Math.PI;
    return <div style={{ position: 'absolute', inset: 0, filter: sombra(U) }}>
      <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', overflow: 'visible' }}>{Array.from({ length: n - 1 }, (_, k) => {
        const hasta = clamp(av - k), pts = Array.from({ length: 25 }, (_v, j) => p(k, (j / 24) * hasta));
        return g(k + 1) > -0.45 && <polyline key={k} points={pts.map(a => a.join(',')).join(' ')} fill="none" stroke={P.c1} strokeWidth={7 * U} strokeLinecap="round" strokeDasharray={`${1 * U} ${17 * U}`} />; })}</svg>
      {items.map((it, k) => { const e = curva((g(k) + (k ? 0 : 0.05)) / 0.36); return g(k) > -0.05 && <div key={k}><div style={{ position: 'absolute', left: x0 + (w * k) / (n - 1) - d / 2, top: y - d / 2, transform: `scale(${Math.max(0, e)})` }}><Bandera iso={it.bandera} s={d} P={P} U={U} /></div>
        <Rotulo x={x0 + (w * k) / (n - 1)} y={y + d * 0.5 + 24 * U} px={Math.min(34 * U, Z.h * 0.17)} P={{ ...P, tinta: P.claro ? '#15161a' : P.tinta }} o={clamp(g(k) / 0.2)}>{it.texto}</Rotulo></div>; })}
      {av > 0.01 && av < n - 1 - 0.01 && <svg style={{ position: 'absolute', left: ax - 34 * U, top: ay - 34 * U, width: 68 * U, height: 68 * U, transform: `rotate(${ang}deg)`, overflow: 'visible' }} viewBox="0 0 24 24"><path d="M22 12 c0 1-1 1.500-2 1.500 h-5 l-4.500 7 h-2 l2-7 h-4 l-1.700 2.200 H3 L4.200 12 L3 8.300 h1.800 L6.500 10.500 h4 l-2-7 h2 l4.500 7 h5 c1 0 2 .5 2 1.500z" fill="#fff" stroke={P.c1} strokeWidth={0.8} /></svg>}
    </div>;
  }
  const s = Math.min(Z.h * 0.72, 165 * U), cx = Z.x + Z.w / 2, base = Z.y + Z.h * 0.94, cae = clamp(g(0) / 0.2), bote = g(0) > 0.2 ? Math.abs(Math.sin((g(0) - 0.2) * 12)) * Math.exp(-7 * (g(0) - 0.2)) * 0.28 : 0, y = base - (1 - cae * cae) * Z.h * 1.200 - bote * s;
  return <><svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', overflow: 'visible' }}>{[0, 0.22].map(d => { const q = clamp((g(0) - 0.2 - d) / 0.7); return q > 0 && q < 1 && <ellipse key={d} cx={cx} cy={base} rx={s * (0.2 + 1.300 * io(q))} ry={s * (0.06 + 0.34 * io(q))} fill="none" stroke={P.c1} strokeWidth={6 * U * (1 - q)} />; })}
    <ellipse cx={cx} cy={base} rx={s * 0.24 * cae} ry={s * 0.06 * cae} fill="rgba(0,0,0,.4)" /></svg>
    <div style={{ position: 'absolute', left: cx - s * 0.42, top: y - s * 1.180, width: s * 0.84, height: s * 1.180, opacity: clamp((g(0) + 0.04) / 0.06), transformOrigin: '50% 100%', transform: `scaleY(${1 - 0.18 * bote * 3})`, filter: sombra(U) }}>
      <svg width="100%" height="100%" viewBox="0 0 84 118" style={{ position: 'absolute', overflow: 'visible' }}><defs><linearGradient id="pin" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={P.c1} /><stop offset="1" stopColor={P.c2} /></linearGradient></defs><path d="M42 118 C 20 84 2 66 2 41 A40 40 0 1 1 82 41 C 82 66 64 84 42 118 Z" fill="url(#pin)" /></svg>
      <div style={{ position: 'absolute', left: '50%', top: s * 0.415, transform: 'translate(-50%,-50%)' }}><Bandera iso={items[0]?.bandera} s={s * 0.6} P={{ ...P, c1: '#ffffff', c2: '#ffffff' }} U={U * 0.6} /></div></div></>;
};

const Opciones: React.FC<Ctx> = ({ Z, P, U, g, curva, items }) => {
  const h = Math.min(Z.h * 0.94, 175 * U), w = Math.min((Z.w - 30 * U) / 2, h * 1.5), x0 = Z.x + (Z.w - 2 * w - 30 * U) / 2, y = Z.y + (Z.h - h) / 2;
  return <>{items.slice(0, 2).map((it, k) => {
    const e = curva((g(k) + 0.07) / 0.4), otro = g(1 - k) > 0 && g(1 - k) < g(k), act = clamp(1 - clamp(otro ? g(1 - k) / 0.2 : 0));
    return g(k) > -0.07 && <div key={k} style={{ position: 'absolute', left: x0 + k * (w + 30 * U), top: y, width: w, height: h, borderRadius: radio(P, h * 0.2), transform: `translateX(${(1 - e) * (k ? 1 : -1) * 90 * U}px) scale(${0.94 + 0.06 * act + (g(k) > 0 ? 0.1 * Math.exp(-8 * g(k)) : 0)}) rotate(${(k ? 1 : -1) * 2.500}deg)`, opacity: clamp((g(k) + 0.07) / 0.1), boxSizing: 'border-box',
      background: k ? '#f6f4ef' : `linear-gradient(150deg, ${P.c1}, ${P.c2})`, border: `${5 * U}px solid rgba(255,255,255,.92)`, filter: sombra(U), display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: "'UniA', sans-serif", fontSize: h * 0.66, lineHeight: 1, color: k ? '#15161a' : sobre(P.c1) }}>{it.texto}</div>;
  })}</>;
};

const Cursor: React.FC<{ x: number; y: number; s: number }> = ({ x, y, s }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" style={{ position: 'absolute', left: x, top: y, filter: 'drop-shadow(0 4px 6px rgba(0,0,0,.45))' }}><path d="M5 2.500 L19.500 13.200 L12.800 14 L16.300 21 L13.200 22.400 L9.800 15.300 L5 20 Z" fill="#fff" stroke="#111" strokeWidth={1.400} strokeLinejoin="round" /></svg>
);

const Cta: React.FC<Ctx> = ({ t, Z, P, U, g, curva, items, variante }) => {
  const h = Math.min(Z.h * 0.82, 142 * U), e = curva((g(0) + 0.1) / 0.36), cy = Z.y + Z.h / 2, cx = Z.x + Z.w / 2, on = clamp((g(0) - 0.5) / 0.14), pulsa = Math.exp(-14 * Math.abs(g(0) - 0.5)) * 0.1;
  if (variante === 'comentar') {
    const txt = String(items[0]?.texto || ''), w = Math.min(Z.w, 800 * U), n = Math.floor(clamp((g(0) - 0.1) / Math.max(0.25, txt.length * 0.05)) * txt.length + 0.001), va = clamp((g(0) - 0.35 - txt.length * 0.05) / 0.14);
    return <div style={{ position: 'absolute', left: cx - w / 2, top: cy - h / 2, width: w, height: h, borderRadius: radio(P, h / 2), background: '#ffffff', transform: `translateY(${(1 - e) * 50 * U}px) scale(${0.9 + 0.1 * e})`, opacity: clamp(e * 1.800), filter: sombra(U) }}>
      <div style={{ position: 'absolute', left: h * 0.14, top: h * 0.14, width: h * 0.72, height: h * 0.72, borderRadius: h, background: `linear-gradient(150deg, ${P.c1}, ${P.c2})` }}><svg viewBox="0 0 24 24" width="100%" height="100%"><circle cx={12} cy={9.500} r={3.800} fill={sobre(P.c1)} /><path d="M4.800 20.500 a7.200 7.200 0 0 1 14.400 0" fill={sobre(P.c1)} /></svg></div>
      <div style={{ position: 'absolute', left: h * 1.080, top: 0, height: h, display: 'flex', alignItems: 'center', fontFamily: "'UniB', sans-serif", fontWeight: 700, fontSize: h * 0.46, color: '#15161a', textTransform: 'uppercase' }}>{txt.slice(0, n)}<span style={{ width: 4 * U, height: h * 0.44, marginLeft: 5 * U, background: P.c1, opacity: Math.floor(t * 3.2) % 2 ? 0 : 1 }} /></div>
      <div style={{ position: 'absolute', right: h * 0.13, top: h * 0.13, width: h * 0.74, height: h * 0.74, borderRadius: h, background: P.c1, transform: `scale(${0.75 + 0.25 * curva(va * 1.200) + pulsa})`, opacity: 0.35 + 0.65 * va }}><svg viewBox="0 0 24 24" width="100%" height="100%"><path d="M12 18 V7 M7.200 11.500 L12 6.600 L16.800 11.500" fill="none" stroke={sobre(P.c1)} strokeWidth={2.600} strokeLinecap="round" strokeLinejoin="round" /></svg></div>
    </div>;
  }
  const icono: Record<string, React.ReactNode> = {
    guardar: <path d="M6.500 4 h11 v16.500 l-5.500-4.300 l-5.500 4.300 z" />, gustar: <path d="M12 20.300 C 4 14.500 2.800 10.500 4.200 7.600 C 5.800 4.500 10 4.500 12 7.900 C 14 4.500 18.200 4.500 19.800 7.600 C 21.200 10.500 20 14.500 12 20.300 Z" />,
    compartir: <path d="M3.500 11.500 L21 4 L15 21 L11.500 13.500 Z" />, seguir: <><circle cx={10} cy={8.500} r={3.800} /><path d="M3 20 a7 7 0 0 1 14 0" /><path d="M19 7 v6 M16 10 h6" strokeWidth={2.400} /></>,
  };
  const etiqueta = on > 0.5 ? items[0]?.unidad || items[0]?.texto : items[0]?.texto, px = h * 0.42, w = Math.min(Z.w, h * 1.350 + String(etiqueta || '').length * px * 0.62);
  const vuela = variante === 'compartir' ? clamp((g(0) - 0.6) / 0.5) : 0;
  return <><div style={{ position: 'absolute', left: cx - w / 2, top: cy - h / 2, width: w, height: h, borderRadius: radio(P, h / 2), background: on > 0.5 ? '#ffffff' : `linear-gradient(120deg, ${P.c1}, ${P.c2})`, transform: `translateY(${(1 - e) * 50 * U}px) scale(${(0.88 + 0.12 * e) * (1 - pulsa)})`, opacity: clamp(e * 1.800), filter: sombra(U), boxShadow: `0 0 ${40 * U * on}px ${rgba(P.c1, 0.8)}` }}>
    <svg viewBox="0 0 24 24" style={{ position: 'absolute', left: h * 0.24, top: h * 0.2, width: h * 0.6, height: h * 0.6, overflow: 'visible', transform: `translate(${vuela * 260 * U}px, ${-vuela * 200 * U}px) scale(${1 + 0.35 * Math.exp(-9 * Math.max(0, g(0) - 0.5)) * (g(0) > 0.5 ? 1 : 0)})`, opacity: 1 - clamp((vuela - 0.7) / 0.3) }} fill={on > 0.5 ? (luz(P.c1) > 0.8 ? '#15161a' : P.c1) : 'none'} stroke={on > 0.5 ? (luz(P.c1) > 0.8 ? '#15161a' : P.c1) : sobre(P.c1)} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round">{icono[variante] || icono.seguir}</svg>
    <div style={{ position: 'absolute', left: h * 1.020, top: 0, height: h, display: 'flex', alignItems: 'center', fontFamily: "'UniA', sans-serif", fontSize: px, lineHeight: 1, whiteSpace: 'nowrap', color: on > 0.5 ? '#15161a' : sobre(P.c1), textTransform: P.mayus ? 'uppercase' : 'none' }}>{etiqueta}</div></div>
    <Cursor x={cx + w * 0.2 + (1 - io(g(0) / 0.42)) * 210 * U} y={cy + h * 0.02 + (1 - io(g(0) / 0.42)) * 170 * U} s={h * 0.62 * (1 - pulsa * 1.500)} /></>;
};

const Pregunta: React.FC<Ctx> = ({ t, Z, P, U, g, curva }) => {
  const s = Math.min(Z.h * 1.020, 230 * U), e = curva(g(0) / 0.46);
  return <>{[-1, 1].map(l => <div key={l} style={{ position: 'absolute', left: Z.x + Z.w / 2 + l * s * 0.95 - s * 0.25, top: Z.y + (Z.h - s * 0.55) / 2, fontFamily: "'UniA', sans-serif", fontSize: s * 0.55, lineHeight: 1, color: P.tinta, opacity: 0.5 * clamp((g(0) - 0.12) / 0.2), transform: `rotate(${l * 16}deg) translateY(${Math.sin(t * 2 + l) * 6 * U}px)` }}>?</div>)}
    <div style={{ position: 'absolute', left: Z.x + Z.w / 2, top: Z.y + Z.h / 2, fontFamily: "'UniA', sans-serif", fontSize: s, lineHeight: 1, color: P.c1, transform: `translate(-50%,-50%) scale(${Math.max(0, e)}) rotate(${(1 - e) * -40}deg)`, opacity: clamp(g(0) / 0.08), filter: sombra(U) }}>?</div></>;
};

const GRAFICOS: Record<string, React.FC<Ctx>> = { porcentaje: Porcentaje, dinero: Dinero, tiempo: Tiempo, dias: Dias, fecha: Fecha, pasos: Pasos, fila: Fila, icono: Icono, lugar: Lugar, opciones: Opciones, cta: Cta, pregunta: Pregunta };

/** Una palabra enorme que hace lo que dice: se tacha, se parte o se subraya (tarjetas de «Motions completo»). */
const Palabra: React.FC<Ctx> = ({ Z, P, U, g, curva, items, variante }) => {
  const txt = String(items[0]?.texto || ''), px = Math.min(Z.h * 0.9, (Z.w * 1.55) / Math.max(3, txt.length)), e = curva((g(0) + 0.04) / 0.36), cy = Z.y + Z.h / 2, an = txt.length * px * 0.56;
  const parte = variante === 'corte' ? io((g(0) - 0.32) / 0.35) : 0, raya = variante === 'corte' ? 0 : clamp((g(0) - 0.16) / 0.24), linea = variante === 'tachado' ? cy + px * 0.06 : cy + px * 0.62;
  const una = (m: number) => <div key={m} style={{ position: 'absolute', left: 0, right: 0, top: cy - px * 0.62, height: px * 1.24, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: "'UniA', sans-serif", fontSize: px, letterSpacing: '-0.045em', lineHeight: 1, color: variante === 'subraya' ? P.c1 : P.tinta,
    clipPath: parte ? (m ? 'polygon(0 56%, 100% 44%, 100% 100%, 0 100%)' : 'polygon(0 0, 100% 0, 100% 44%, 0 56%)') : undefined, transform: parte ? `translate(${(m ? 34 : -26) * U * parte}px, ${(m ? 26 : -18) * U * parte}px) rotate(${(m ? 2.5 : -2.5) * parte}deg)` : undefined }}>{txt}</div>;
  return <div style={{ position: 'absolute', inset: 0, transformOrigin: `50% ${cy}px`, transform: `scale(${0.7 + 0.3 * e}) rotate(${variante === 'tachado' ? -2 * raya : 0}deg)`, opacity: clamp((g(0) + 0.04) / 0.1) }}>
    {parte ? [una(0), una(1)] : una(0)}
    <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', overflow: 'visible' }}>{raya > 0 && <path d={`M ${Z.x + Z.w / 2 - an * 0.54} ${linea + px * 0.05} C ${Z.x + Z.w / 2 - an * 0.2} ${linea - px * 0.07}, ${Z.x + Z.w / 2 + an * 0.2} ${linea + px * 0.09}, ${Z.x + Z.w / 2 + an * 0.54} ${linea - px * 0.04}`} fill="none" stroke={variante === 'tachado' ? '#FF3B30' : P.c2} strokeWidth={px * 0.085} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - raya} />}</svg></div>;
};

/** El gráfico solo, grande: una tarjeta de «Motions completo» (el titular ya lleva las palabras). `numero` = la cifra que se dice, contando encima. */
export const GraficoSolo: React.FC<{ tipo: string; items: Dato[]; golpes: number[]; variante?: string; numero?: UnisonoProps['cuenta']; colores: [string, string]; claro: boolean; cy: number }> =
  ({ tipo, items, golpes, variante = '', numero, colores, claro, cy }) => {
    useLetras();
    const { width: W, height: H, fps } = useVideoConfig(), t = useCurrentFrame() / fps, U = Math.min(W, H) / 1080, G = tipo === 'palabra' ? Palabra : GRAFICOS[tipo];
    const g = (n: number) => t - (golpes[Math.min(n, golpes.length - 1)] ?? 0);
    const P: Piel = { c1: colores[0], c2: colores[1], tinta: claro ? '#15161a' : '#ffffff', fondo: '', curva: 'rebote', forma: 'redonda', brillo: claro ? 0.25 : 0.6, borde: 0, claro };
    const alto = { fecha: 460, icono: 420, lugar: items.length > 1 ? 380 : 440, fila: 260, pregunta: 420, opciones: 340, cta: 210, dinero: 330, porcentaje: 240, dias: 190, tiempo: 300, pasos: 270, palabra: 300 }[tipo] || 300;
    const Zh = alto * U, w = Math.min(W * 0.84, 900 * U), arriba = numero ? 250 * U : 0, y = cy - (Zh + arriba) / 2, q = io(g(0) / 0.6), pega = g(0) > 0 ? Math.exp(-7 * g(0)) * Math.cos(15 * g(0)) * 0.16 : 0;
    const x = numero ? numero.de + (numero.a - numero.de) * q : 0, s = x.toFixed(numero?.dec || 0).split('.'); if (numero?.miles) { s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, numero.miles); }
    const ctx: Ctx = { t, Z: { x: (W - w) / 2, y: y + arriba, w, h: Zh }, K: { x: (W - w) / 2, y, w, h: arriba }, P, U: U * ({ fecha: 2, pregunta: 1.8, opciones: 1.9, cta: 1.35, lugar: items.length > 1 ? 1.25 : 2.2, icono: 1.7, fila: 1.5, dias: 1.1 }[tipo] || 1), g, curva: CURVAS.rebote, items, sale: 0.2, E: 1, variante };
    return <AbsoluteFill>
      {numero && <div style={{ position: 'absolute', left: 0, right: 0, top: y, height: arriba * 0.9, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: "'UniA', sans-serif", fontWeight: 800, letterSpacing: '-0.045em', fontSize: Math.min(230, 1500 / Math.max(3, String(numero.a).length + (numero.pre || '').length + (numero.pos || '').length)) * U,
        lineHeight: 1, color: P.tinta, opacity: clamp((g(0) + 0.05) / 0.08), transform: `scale(${1 + pega})` }}><span style={{ color: P.c1 }}>{numero.pre}</span>{s.join('.')}<span style={{ color: P.c1, marginLeft: String(numero.pos || '').startsWith(' ') ? '0.22em' : 0, fontSize: String(numero.pos || '').length > 3 ? '0.62em' : '1em' }}>{String(numero.pos || '').trim()}</span></div>}
      {G && <G {...ctx} />}
    </AbsoluteFill>;
  };

/* ------------------------------------------------------------------------------------------------ la pieza */
export const Unisono: React.FC<UnisonoProps & { _vista?: number[] }> = (p) => <Vista v={p._vista}><Pieza {...p} /></Vista>;
const Pieza: React.FC<UnisonoProps> = ({ capas = [], tipo = 'enfasis', golpes = [0.3], zona, piel, clave, items = [], variante = '', cuenta, sale = 0.2, energia = 1, hasta = 1e9, abraza }) => {
  useLetras(piel?.letra, piel?.letra2);
  const { width: W, height: H, fps, durationInFrames } = useCuadro(), t = useCurrentFrame() / fps, fin = durationInFrames / fps, U = Math.min(W, H) / 1080;
  const P: Piel = { c1: '#FFD84D', c2: '#FF9F1C', tinta: '#ffffff', fondo: '#101114', curva: 'suave', forma: 'redonda', brillo: 0.5, borde: 0, ...piel };
  const curva = CURVAS[P.curva] || CURVAS.suave, g = (n: number) => t - (golpes[Math.min(n, golpes.length - 1)] ?? 0);
  const [zx, zy, zw, zh] = zona || [W * 0.12, H * 0.63, W * 0.76, H * 0.11], [kx, ky, kw, kh] = clave || [W * 0.3, H * 0.52, W * 0.4, H * 0.06];
  const q = io((t - (fin - sale)) / Math.max(0.05, sale)), G = GRAFICOS[tipo], g0 = g(0);
  const ctx: Ctx = { t, Z: { x: zx, y: zy, w: zw, h: zh }, K: { x: kx, y: ky, w: kw, h: kh }, P, U, g, curva, items, sale, E: energia, variante, abrazado: !!abraza }, nuevo = zona ? datoE(tipo, ctx) : null;                  // (v6.14: con el material del estilo, estilo/Datos.tsx)
  const pega = g0 > 0 ? (P.curva === 'rebote' ? Math.exp(-8 * g0) * Math.cos(16 * g0) : Math.exp(-9 * g0)) * (0.10 + 0.10 * energia) : 0;       // la palabra clave da el golpe
  const contando = cuenta && g0 > -0.02 && g0 < 0.62, tacha = tipo === 'tachado' ? clamp((g0 - 0.1) / 0.2) : 0, parte = tipo === 'corte' ? io((g0 - 0.28) / 0.35) : 0;
  const capa = (c: Capa, k: number, extra: React.CSSProperties = {}) => {
    if (t < c.t0 || t >= c.t1) { return null; }
    let f = c.e > 0 ? clamp((t - c.t0) / c.e) : 1; f = f * f * (3 - 2 * f);
    const dy = c.s && c.e > 0 && t - c.t0 < c.e ? c.s * Math.pow(1 - clamp((t - c.t0) / c.e), 2) : 0;
    if (!c.seco) { f *= clamp((c.t1 - t) / 0.05); }
    const esc = c.g ? 1 + pega : 1;
    return <Img key={k} src={c.i} style={{ position: 'absolute', left: c.x, top: c.y + dy, width: c.w, height: c.h, opacity: f, transform: esc !== 1 ? `scale(${esc})` : undefined, ...extra }} />;
  };
  const numero = () => {
    const c = cuenta!, x = c.de + (c.a - c.de) * io(g0 / 0.55), s = x.toFixed(c.dec || 0).split('.'); if (c.miles) { s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, c.miles); }
    const txt = `${c.pre || ''}${s.join('.')}${c.pos || ''}`;
    return <svg style={{ position: 'absolute', left: kx - kw, top: ky - kh * 0.25, width: kw * 3, height: kh * 1.500, overflow: 'visible', opacity: clamp((g0 + 0.02) / 0.05) * (1 - clamp((g0 - 0.55) / 0.07)) }}>
      <defs><linearGradient id="cu" x1="0" y1="0" x2="0" y2="1"><stop offset="0.200" stopColor={P.c1} /><stop offset="0.850" stopColor={P.c2} /></linearGradient></defs>
      <text x={(c.x ?? kx + kw / 2) - (kx - kw)} y={(c.base ?? ky + kh) - (ky - kh * 0.25)} textAnchor="middle" fontFamily="UniA" fontSize={c.em || kh / 0.72} fill="url(#cu)" stroke="#000" strokeWidth={P.borde * (c.em || kh)} paintOrder="stroke" strokeLinejoin="round" transform={`translate(${kw * 1.500} ${kh}) scale(${1 + pega}) translate(${-kw * 1.500} ${-kh})`} style={{ filter: 'drop-shadow(0 3px 8px rgba(0,0,0,.35))' }}>{txt}</text></svg>;
  };
  const enf = tipo === 'enfasis' ? io(g0 / 0.3) : 0, viva = clamp((hasta - t) / 0.06);
  return <AbsoluteFill>
    {abraza && <AbsoluteFill style={{ opacity: 1 - q }}><Panel c={{ ...ctx, abrazado: false, K: { ...ctx.K, y: abraza[1] - 1 } }} x={abraza[0]} y={abraza[1]} w={abraza[2]} h={abraza[3]} antes={0.24} /></AbsoluteFill>}
    {enf > 0 && variante === 'marcador' && <div style={{ position: 'absolute', left: kx - kw * 0.05, top: ky - kh * 0.08, width: kw * 1.100 * enf, height: kh * 1.160, background: `linear-gradient(90deg, ${P.c1}, ${P.c2})`, borderRadius: radio(P, kh * 0.16), opacity: 0.92 * (1 - q) * viva, transform: 'rotate(-1.200deg)' }} />}
    <AbsoluteFill>{capas.map((c, k) => {
      if (c.g && contando) { return g0 < 0.55 ? null : capa(c, k); }
      if (c.g && tacha) { return capa(c, k, { filter: `saturate(${1 - 0.55 * tacha})`, transform: `rotate(${-2.200 * tacha}deg) scale(${1 + pega})` }); }
      if (c.g && parte > 0) {
        return <div key={k}>{[0, 1].map(m => <div key={m} style={{ position: 'absolute', inset: 0, clipPath: m ? `polygon(0 ${ky + kh * 0.62}px, ${W}px ${ky + kh * 0.4}px, ${W}px ${H}px, 0 ${H}px)` : `polygon(0 0, ${W}px 0, ${W}px ${ky + kh * 0.4}px, 0 ${ky + kh * 0.62}px)`,
          transform: `translate(${(m ? 26 : -20) * U * parte}px, ${(m ? 24 : -14) * U * parte}px) rotate(${(m ? 2.400 : -2.400) * parte}deg)`, transformOrigin: `${kx + kw / 2}px ${ky + kh / 2}px` }}>{capa(c, m)}</div>)}</div>;
      }
      return capa(c, k);
    })}{contando && numero()}</AbsoluteFill>
    <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', overflow: 'visible', opacity: (1 - q) * viva }}>
      {tacha > 0 && <path d={`M ${kx - 18 * U} ${ky + kh * 0.62} C ${kx + kw * 0.3} ${ky + kh * 0.3}, ${kx + kw * 0.6} ${ky + kh * 0.74}, ${kx + kw + 22 * U} ${ky + kh * 0.36}`} fill="none" stroke={rojiza(P.c1) ? '#FFFFFF' : '#FF3B30'} strokeWidth={Math.max(9 * U, kh * 0.13)} style={{ filter: 'drop-shadow(0 2px 3px rgba(0,0,0,.6))' }} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - tacha} />}
      {tipo === 'corte' && g0 > 0 && g0 < 0.62 && (() => { const x = kx - 60 * U + (kw + 140 * U) * io(g0 / 0.5), ab = Math.abs(Math.sin(g0 * 26)) * 22; return <g transform={`translate(${x} ${ky + kh * 0.52}) rotate(-4) scale(${2.800 * U})`} fill="none" stroke="#fff" strokeWidth={3} strokeLinecap="round"><g transform={`rotate(${ab})`}><path d="M22 0 L-8 0" /><circle cx={-14} cy={3} r={6} /></g><g transform={`rotate(${-ab})`}><path d="M22 0 L-8 0" /><circle cx={-14} cy={-3} r={6} /></g></g>; })()}
      {enf > 0 && variante !== 'marcador' && variante !== 'rayos' && <path d={`M ${kx + 2 * U} ${ky + kh * 1.200} C ${kx + kw * 0.3} ${ky + kh * 1.120}, ${kx + kw * 0.7} ${ky + kh * 1.140}, ${kx + kw - 2 * U} ${ky + kh * 1.180}`} fill="none" stroke={P.c1} strokeWidth={Math.max(7 * U, kh * 0.1)} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - enf} />}
      {enf > 0 && variante === 'rayos' && Array.from({ length: 14 }, (_, k) => { const a = (k / 14) * Math.PI * 2 + 0.1, r = clamp(g0 / 0.42), rx = kw * 0.56, ry = kh * 0.85, r0 = 1.020 + 0.3 * io(r), r1 = 1.120 + 0.52 * io(r); return r < 1 && <line key={k} x1={kx + kw / 2 + Math.cos(a) * rx * r0} y1={ky + kh / 2 + Math.sin(a) * ry * r0} x2={kx + kw / 2 + Math.cos(a) * rx * r1} y2={ky + kh / 2 + Math.sin(a) * ry * r1} stroke={k % 2 ? P.c1 : P.tinta} strokeWidth={8 * U * (1 - r)} strokeLinecap="round" />; })}
    </svg>
    {(G || nuevo) && <AbsoluteFill style={{ opacity: 1 - q, transform: `translateY(${q * 34 * U}px)` }}>{nuevo || <G {...ctx} />}</AbsoluteFill>}
  </AbsoluteFill>;
};
