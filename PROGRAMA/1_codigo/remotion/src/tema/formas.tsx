// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/formas.tsx — v6.14: más formas de usar CUALQUIER objeto (`forma=` de MotionTema), sacadas de los guiones hechos a mano:
//   sombra          de pie bajo un sol bajo: su sombra larga gira y se asienta       manos       flota entre las manos de quien habla
//   gesto           piezas que salen de su mano (`desde`) y lo arman                  letrero     un cartel que dice una palabra y se voltea a otra (`texto` → `texto2`)
//   palabra_objeto  la palabra se recoge letra a letra y se vuelve el objeto          arco        la frase en arco; el objeto la va escribiendo y corona
//   muro            fichas que llegan volando y forman un muro detrás                 delante     letras enormes desenfocadas que pasan por delante
//   repite          la palabra repetida en filas que se abren desde el centro
// Todas pintan solo dentro de su zona (zw × zh) y sirven para los nueve estilos.
import React from 'react';
import { arco, azar, clamp, golpe, io, L, muelle, Piel, rgba, sale, sembrar, sobre, tiembla } from './base';

export type PF = {
  P: Piel; A: React.CSSProperties; A2: React.CSSProperties; t: number; g: (k: number) => number; zw: number; zh: number; u: number; objeto: string; texto: string; texto2: string; desde?: number[]; otros: string[];
  cosa: (o: string, x: number, y: number, l: number, gg: number, k?: number, v?: any, extra?: React.CSSProperties, id?: string) => React.ReactNode;
};
const lerp = (a: number, b: number, q: number) => a + (b - a) * q;
/** El tamaño con que un texto cabe en `an` (las letras del estilo rondan 0,56 de ancho; en mayúsculas, 0,64). */
const cabe = (txt: string, an: number, tope: number, mayus?: boolean) => Math.min(tope, an / Math.max(1, txt.length * (mayus ? 0.64 : 0.56)));
/** Cómo escribe este estilo una palabra grande sobre el video. */
export const tinta = (P: Piel, k = 1, plana = false): React.CSSProperties => P.acabado === 'neon' ? { color: '#fff', textShadow: `0 0 ${10 * k}px ${P.c1}, 0 0 ${26 * k}px ${rgba(P.c1, 0.8)}, 0 ${2 * k}px ${5 * k}px rgba(0,0,0,.8)` }
  : P.acabado === 'contorno' ? { color: P.gama === 'tinta' ? '#101014' : P.c1 === '#FFFFFF' ? '#101014' : P.c1, WebkitTextStroke: `${plana ? 0 : 9 * k}px ${P.recorte === 'negro' ? '#0b0b0d' : '#fff'}`, paintOrder: 'stroke fill', filter: `drop-shadow(0 ${4 * k}px ${7 * k}px rgba(0,0,0,.45))` }
    : { color: P.gama === 'porcelana' ? '#F6F1E7' : P.c1, textShadow: `0 ${1.5 * k}px 0 ${rgba(P.c2, 0.9)}, 0 ${4 * k}px ${12 * k}px rgba(0,0,0,.5)` };
/** La ficha o el tablero de este estilo: fondo, filo y con qué se escribe encima. */
const tabla = (P: Piel, u: number, viva = true) => { const c = viva ? P.c1 : '#F6F3EC', oscuro = P.acabado === 'neon';
  return { background: oscuro ? 'linear-gradient(160deg,#1d1030,#0d0716)' : `linear-gradient(160deg, ${c}, ${viva ? P.c2 : '#DAD5C9'})`, border: oscuro ? `${4 * u}px solid ${viva ? P.c1 : P.c2}` : P.acabado === 'contorno' ? `${6 * u}px solid ${P.recorte === 'negro' ? '#0b0b0d' : '#fff'}` : `${1.5 * u}px solid rgba(255,255,255,.45)`,
    boxShadow: oscuro ? `0 0 ${26 * u}px ${rgba(viva ? P.c1 : P.c2, 0.55)}, 0 ${8 * u}px ${20 * u}px rgba(0,0,0,.55)` : `0 ${10 * u}px ${26 * u}px rgba(0,0,0,.42)`, color: oscuro ? '#fff' : sobre(c), borderRadius: P.curva === 'seca' ? 8 * u : 26 * u } as React.CSSProperties; };

const Sombra: React.FC<PF> = ({ cosa, objeto, zw, zh, g, t, P }) => {
  const l = Math.min(zw * 0.8, zh * 0.86), x = zw * 0.03, y = zh - l * 0.98, q = sale((g(0) + 0.42) / 1.5), ang = lerp(-74, -50, q) - 1.2 * Math.sin(t * 0.7), a = 0.5 * clamp((g(0) + 0.3) / 0.35), luz = P.gama === 'porcelana' || P.gama === 'ambar' || P.gama === 'natural';
  return <>
    {luz && <svg width={zw} height={zh} style={{ position: 'absolute', inset: 0, opacity: 0.85 * sale((g(0) + 0.42) / 0.7) }}><defs><linearGradient id="solt" x1="0" y1="1" x2="1" y2="0.2"><stop offset="0" stopColor="#fff3cf" stopOpacity="0" /><stop offset="0.5" stopColor="#fff3cf" stopOpacity="0.3" /><stop offset="1" stopColor="#fff3cf" stopOpacity="0" /></linearGradient></defs>{[0, 1, 2].map(k => <path key={k} d={`M${zw * (0.1 + 0.3 * k)} ${zh}L${zw * (0.34 + 0.3 * k)} ${zh}L${zw * (0.62 + 0.3 * k)} ${zh * 0.1}L${zw * (0.44 + 0.3 * k)} ${zh * 0.1}Z`} fill="url(#solt)" />)}</svg>}
    {cosa(objeto, x, y, l, g(0), 1, undefined, { transformOrigin: '50% 87%', transform: `skewX(${ang}deg) scaleY(${lerp(0.3, 0.62, q)})`, filter: `brightness(0) blur(${l * 0.012}px)`, opacity: a, maskImage: 'linear-gradient(to top, #000 12%, rgba(0,0,0,.15) 92%)', WebkitMaskImage: 'linear-gradient(to top, #000 12%, rgba(0,0,0,.15) 92%)' }, 'som')}
    {cosa(objeto, x, y, l, g(0))}</>;
};

const Manos: React.FC<PF> = ({ cosa, objeto, zw, zh, g, t, u, P }) => {
  const e = muelle(g(0) + 0.32, 9, 6), l = Math.min(zw, zh) * 0.86, x = (zw - l) / 2, y = (zh - l) / 2 + Math.sin(t * 2.1) * 5 * u, s = 0.12 + 0.88 * e, on = golpe(g(0), 3);
  return <><div style={{ position: 'absolute', left: zw * 0.02, top: zh * 0.02, width: zw * 0.96, height: zh * 0.96, borderRadius: '50%', opacity: 0.55 * clamp(e) + 0.4 * on, background: `radial-gradient(closest-side, ${rgba(P.acabado === 'neon' ? P.c1 : '#fff6da', 0.5)}, transparent)` }} />
    {[-1, 1].map(d => <svg key={d} width={zw} height={zh} style={{ position: 'absolute', inset: 0, overflow: 'visible' }}>{[0, 1].map(k => { const q = (t * 0.9 + k * 0.5) % 1, r = l * (0.46 + 0.1 * q), cx = zw / 2, cy = zh / 2, a = 0.42; return <path key={k} d={`M${cx + d * r * Math.cos(a)} ${cy - r * Math.sin(a)}A${r} ${r} 0 0 ${d > 0 ? 1 : 0} ${cx + d * r * Math.cos(a)} ${cy + r * Math.sin(a)}`} fill="none" stroke={P.gama === 'porcelana' ? '#fff' : P.c1} strokeWidth={4 * u * (1 - q)} strokeLinecap="round" opacity={0.8 * Math.sin(Math.PI * q) * clamp(e)} />; })}</svg>)}
    {cosa(objeto, x, y, l, g(0), 1, undefined, { transform: `scale(${s}) rotate(${Math.sin(t * 1.5) * 3}deg)`, transformOrigin: '50% 50%', opacity: clamp(e * 3) })}</>;
};

const Gesto: React.FC<PF> = ({ cosa, objeto, zw, zh, g, u, P, desde }) => {
  const l = Math.min(zw, zh) * 0.94, x = (zw - l) / 2, y = zh - l, [dx, dy] = desde || [zw / 2, zh], N = 40, cs = [P.c1, P.c2, '#FFFFFF', P.c1], G = g(0), aparece = clamp((G + 0.16) / 0.26);
  sembrar(11);
  return <>{cosa(objeto, x, y, l, G, 1, undefined, { clipPath: `circle(${(io(aparece) * 78).toFixed(1)}% at 50% 56%)` })}
    <svg width={zw} height={zh} style={{ position: 'absolute', inset: 0, overflow: 'hidden' }}>{Array.from({ length: N }, (_, k) => {
      const t0 = -0.78 + 0.42 * azar(k + 1), q = clamp((G - t0) / 0.44); if (q <= 0 || q >= 1) return null;
      const w = io(q), a = azar(k + 40) * Math.PI * 2, r = l * (0.16 + 0.24 * azar(k + 80)), tx = zw / 2 + r * Math.cos(a), ty = y + l * 0.55 + r * Math.sin(a) * 0.9, bx = (dx + tx) / 2 + (azar(k + 120) - 0.5) * zw * 0.7, by = Math.min(dy, ty) - zh * 0.16 * azar(k + 160);
      const px = (1 - w) * (1 - w) * dx + 2 * w * (1 - w) * bx + w * w * tx, py = (1 - w) * (1 - w) * dy + 2 * w * (1 - w) * by + w * w * ty, m = u * (9 + 13 * azar(k + 200)) * Math.sin(Math.PI * Math.min(0.92, q + 0.12)), c = cs[k % 4];
      return <g key={k} transform={`translate(${px} ${py}) rotate(${azar(k) * 360 + q * 420})`}>{k % 3 === 0 ? <circle r={m * 0.6} fill={c} /> : k % 3 === 1 ? <rect x={-m * 0.6} y={-m * 0.6} width={m * 1.2} height={m * 1.2} rx={m * 0.25} fill={c} /> : <path d={`M0 ${-m * 0.8}L${m * 0.75} ${m * 0.6}H${-m * 0.75}Z`} fill={c} />}</g>; })}</svg></>;
};

const Letrero: React.FC<PF> = ({ cosa, objeto, zw, zh, g, t, u, P, A, texto, texto2 }) => {
  const an = zw * 0.96, al = Math.min(zh * 0.46, an * 0.5), y = zh * 0.4, x = (zw - an) / 2, cae = muelle(g(0) + 0.4, 9, 5), v = clamp((g(1) + 0.12) / 0.34), giro = 180 * (v < 1 ? io(v) : 1) + (v >= 1 ? 16 * tiembla(g(1) - 0.22, 17, 6) : 0), dos = giro > 90, mece = 2.6 * Math.exp(-1.3 * Math.max(0, g(0))) * Math.sin(5 * g(0)) + 0.5 * Math.sin(t * 1.4), w = dos ? texto2 : texto, s = cabe(w, an * 0.88, al * 0.5, !!P.mayus);
  return <div style={{ position: 'absolute', inset: 0, transform: `translateY(${-(1 - Math.min(1, cae)) * zh * 0.9 + (cae > 1 ? (cae - 1) * 30 * u : 0)}px) rotate(${mece}deg)`, transformOrigin: '50% 0' }}>
    <svg width={zw} height={zh} style={{ position: 'absolute', inset: 0 }}>{[0.2, 0.8].map(k => <path key={k} d={`M${zw * k} 0V${y + 6 * u}`} stroke={P.acabado === 'neon' ? P.c2 : '#D8D3C8'} strokeWidth={6 * u} strokeDasharray={`${13 * u} ${7 * u}`} strokeLinecap="round" />)}</svg>
    <div style={{ position: 'absolute', left: x, top: y, width: an, height: al, transform: `perspective(${1000 * u}px) rotateX(${dos ? giro - 180 : giro}deg)`, display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden', ...tabla(P, u, dos) }}>
      <div style={{ position: 'absolute', inset: `${7 * u}px`, border: `${2 * u}px dashed ${dos ? rgba('#ffffff', 0.45) : 'rgba(90,80,70,.35)'}`, borderRadius: P.curva === 'seca' ? 4 * u : 18 * u }} />
      <div style={{ ...A, fontSize: s, opacity: dos ? 1 : 0.86 }}>{w}</div></div>
    {cosa(objeto, zw * 0.5 - zh * 0.2, y + al * 0.86, zh * 0.4 * 0.92, g(1) + 0.02, 1, undefined, { opacity: clamp((g(1) + 0.2) / 0.15) })}</div>;
};

const PalabraObjeto: React.FC<PF> = ({ cosa, objeto, zw, zh, g, u, P, A, texto }) => {
  const w = P.mayus ? texto.toUpperCase() : texto, n = Math.max(1, w.length), s = cabe(w, zw * 0.98, zh * 0.42, !!P.mayus), l = Math.min(zw, zh) * 0.96, G = g(0), paso = s * (P.mayus ? 0.6 : 0.53), x0 = zw / 2 - (paso * (n - 1)) / 2, yc = zh * 0.56;
  return <>{cosa(objeto, (zw - l) / 2, zh - l, l, G - 0.78, 1, undefined, { opacity: clamp((G - 0.46) / 0.1), transform: `scale(${muelle(G - 0.46, 11, 8)})`, transformOrigin: '50% 60%' })}
    {[...w].map((c, k) => { const e = muelle(G + 0.36 - 0.028 * k, 13, 9), q = io((G - 0.32 - 0.02 * Math.abs(k - (n - 1) / 2)) / 0.24), a = (azar(k + 3) - 0.5) * 220; if (q >= 1 || e <= 0) return null;
      return <div key={k} style={{ position: 'absolute', left: lerp(x0 + paso * k, zw / 2, q), top: lerp(yc, zh * 0.62, q) - Math.sin(Math.PI * q) * zh * 0.2, ...A, fontSize: s, ...tinta(P, u), opacity: clamp(e * 3) * (1 - q * 0.4), transform: `translate(-50%,-50%) translateY(${(1 - e) * s * 0.7}px) rotate(${a * q}deg) scale(${1 - 0.82 * q})` }}>{c}</div>; })}
    {G > 0.44 && G < 0.8 && <div style={{ position: 'absolute', left: zw / 2, top: zh * 0.62, width: 0, height: 0 }}><div style={{ position: 'absolute', left: -l * 0.6, top: -l * 0.6, width: l * 1.2, height: l * 1.2, borderRadius: '50%', border: `${7 * u}px solid ${P.gama === 'porcelana' ? '#fff' : P.c1}`, opacity: 1 - clamp((G - 0.44) / 0.34), transform: `scale(${0.2 + 0.8 * sale((G - 0.44) / 0.34)})` }} /></div>}</>;
};

const Arco: React.FC<PF> = ({ cosa, objeto, zw, zh, g, t, u, P, A, texto }) => {
  const G = g(0), w = P.mayus ? texto.toUpperCase() : texto, l = zw * 0.25, R = Math.min(zw * 0.43, zh * 0.86), cx = zw / 2, cy = l * 0.62 + R + zw * 0.03, s = cabe(w, R * 2.55, R * 0.34, !!P.mayus), q = io((G + 0.4) / 0.9), sube = sale((G - 0.5) / 0.35), ang = lerp(-86, 86, q), an = (ang * Math.PI) / 180, ox = lerp(cx + (R + s * 0.35) * Math.sin(an), cx, sube), oy = lerp(cy - (R + s * 0.35) * Math.cos(an), cy - R - s * 0.95, sube) - Math.sin(Math.PI * sube) * 0.1 * zh, lk = lerp(l * 0.7, l, sube), tapa = `conic-gradient(from -92deg at ${cx}px ${cy}px, #000 ${Math.max(0, ang + 88)}deg, transparent ${Math.max(0.1, ang + 100)}deg)`;
  const est = tinta(P, u); return <><svg width={zw} height={zh} style={{ position: 'absolute', inset: 0, overflow: 'visible', WebkitMaskImage: q < 1 ? tapa : undefined, maskImage: q < 1 ? tapa : undefined, filter: est.filter as string }}><path id="arcot" d={`M${cx - R} ${cy}A${R} ${R} 0 0 1 ${cx + R} ${cy}`} fill="none" /><text style={{ ...A, fontSize: s, textShadow: est.textShadow, letterSpacing: s * 0.02 }} fill={est.color as string} stroke={P.acabado === 'contorno' ? (P.recorte === 'negro' ? '#0b0b0d' : '#fff') : 'none'} strokeWidth={9 * u} paintOrder="stroke" strokeLinejoin="round" textAnchor="middle"><textPath href="#arcot" startOffset="50%">{w}</textPath></text></svg>
    {cosa(objeto, ox - lk / 2, oy - lk * 0.62 + Math.sin(t * 2) * 3 * u, lk, G - 0.6, 1, undefined, { opacity: clamp((G + 0.42) / 0.12), transform: `rotate(${ang * (1 - sube) * 0.6}deg)` })}</>;
};

const Muro: React.FC<PF> = ({ cosa, objeto, otros, zw, zh, g, t, u, P }) => {
  const cols = zw > zh * 1.2 ? 6 : 4, m = zw / cols, filas = Math.max(2, Math.floor(zh / m)), G = g(0), con = [objeto, ...otros], cs = [P.c1, P.c2, '#F4F1EA', '#20222C']; sembrar(5);
  return <>{Array.from({ length: cols * filas }, (_, n) => {
    const i = n % cols, j = Math.floor(n / cols), dx = i - (cols - 1) / 2, dy = j - (filas - 1) / 2, dist = Math.hypot(dx, dy) / Math.hypot(cols / 2, filas / 2), t0 = -0.42 + 0.55 * dist, e = sale((G - t0) / 0.42); if (e <= 0) return null;
    const ola = Math.sin(t * 2.2 - dist * 5) * 0.035, a = (azar(n) - 0.5) * 60, tipo = (i * 2 + j * 3) % 5, viva = tipo === 0 || tipo === 3, lado = m * 0.9, k = lerp(2.6, 1, e) * (1 + ola + 0.12 * golpe(G - t0 - 0.42, 6)), est = tabla(P, u * 0.55, tipo === 2 || tipo === 0);
    return <div key={n} style={{ position: 'absolute', left: i * m + (m - lado) / 2, top: j * m + (zh - filas * m) / 2 + (m - lado) / 2, width: lado, height: lado, opacity: clamp(e * 1.6), filter: e < 0.9 ? `blur(${(1 - e) * 12 * u}px)` : undefined, transform: `translate(${dx * m * 1.6 * (1 - e)}px, ${(dy * m * 1.6 - zh * 0.2) * (1 - e)}px) rotate(${a * (1 - e)}deg) scale(${k})`, overflow: 'hidden', ...est, borderRadius: P.curva === 'seca' ? 5 * u : 16 * u }}>
      {viva ? cosa(con[(n >> 1) % con.length], lado * 0.06, lado * 0.04, lado * 0.82, G - t0 - 0.2, 1, undefined, {}, `m${n}`) : <svg width="100%" height="100%" viewBox="0 0 100 100">{tipo === 1 ? [30, 46, 62].map((y, k2) => <rect key={y} x={20} y={y} width={[58, 46, 30][k2] * sale((G - t0 - 0.3 - 0.06 * k2) / 0.3)} height={8} rx={4} fill={est.color as string} opacity={0.55} />) : tipo === 2 ? [0, 1, 2, 3].map(b => { const h = (16 + 12 * b) * sale((G - t0 - 0.3 - 0.05 * b) / 0.35); return <rect key={b} x={20 + b * 16} y={76 - h} width={11} height={h} rx={3} fill={est.color as string} opacity={0.6} />; }) : <circle cx={50} cy={48} r={20 * sale((G - t0 - 0.25) / 0.3)} fill={cs[n % 3]} opacity={0.9} />}</svg>}</div>; })}</>;
};

const Delante: React.FC<PF> = ({ cosa, objeto, zw, zh, g, t, u, P, A, texto }) => {
  const l = Math.min(zw, zh) * 0.8, w = (P.mayus ? texto.toUpperCase() : texto).replace(/\s+/g, ''), n = w.length, G = g(0), e = sale((G + 0.42) / 0.8), pon = [[0.04, 0.86, 0.62, 15, 1], [0.94, 0.2, 0.5, 11, -1], [0.82, 0.96, 0.4, 7, 1], [0.12, 0.14, 0.32, 4, -1]];
  const una = (k: number) => { const [px, py, ta, bl, s] = pon[k], c = w[Math.floor((k * n) / 4) % n] || '?'; return <div key={k} style={{ position: 'absolute', left: zw * px + s * (1 - e) * zw * 0.5 + s * t * 7 * u * (bl / 8), top: zh * py + Math.sin(t * 0.8 + k) * 5 * u, ...A, fontSize: zh * ta, ...tinta(P, u, true), filter: `blur(${bl * u}px)`, opacity: 0.82 * e, transform: `translate(-50%,-50%) rotate(${s * (9 + 5 * k)}deg)` }}>{c}</div>; };
  return <>{una(3)}{cosa(objeto, (zw - l) / 2, zh - l * 1.04, l, G)}{una(1)}{una(2)}{una(0)}</>;
};

const Repite: React.FC<PF> = ({ cosa, objeto, zw, zh, g, t, u, P, A, texto }) => {
  const F = 5, w = P.mayus ? texto.toUpperCase() : texto, s = cabe(w, zw * 0.98, (zh / F) * 1.02, !!P.mayus), G = g(0), m = 2;
  return <>{[4, 3, 1, 2].map(k => { const d = k - m, ab = k === m ? muelle(G + 0.36, 12, 9) : muelle(G - 0.02 - 0.07 * (Math.abs(d) - 1), 10, 8); if (ab <= 0) return null; const lleno = k === m, est = tinta(P, u * 0.8), col = P.gama === 'porcelana' ? '#F6F1E7' : P.acabado === 'contorno' && P.gama === 'tinta' ? '#fff' : k % 2 ? P.c1 : P.c2;
    return <div key={k} style={{ position: 'absolute', left: zw / 2, top: zh / 2 + d * (zh / F) * 0.98 * Math.min(1.08, ab), ...A, fontSize: s, ...(lleno ? est : { color: 'transparent', WebkitTextStroke: `${3.2 * u}px ${rgba(col, 0.95 - 0.2 * Math.abs(d))}`, filter: 'drop-shadow(0 2px 3px rgba(0,0,0,.5))' }), opacity: clamp(ab * 2), transform: `translate(-50%,-50%) translateX(${(k % 2 ? 1 : -1) * (lleno ? 0 : (t * 9 - 10) * u)}px) scaleY(${lleno ? 1 + 0.16 * golpe(G, 6) : 1})` }}>{w}</div>; })}
    {cosa(objeto, zw * 0.5 - zh * 0.15, zh * 0.03, zh * 0.3, G - 0.3, 1, undefined, { opacity: clamp((G - 0.25) / 0.12) })}</>;
};

export const FORMAS: Record<string, React.FC<PF>> = { sombra: Sombra, manos: Manos, gesto: Gesto, letrero: Letrero, palabra_objeto: PalabraObjeto, arco: Arco, muro: Muro, delante: Delante, repite: Repite };
/** Las que no se pueden recortar por arriba con la cortina (llegan volando desde los lados). */
export const SIN_CORTINA = new Set(['muro', 'arco', 'delante', 'repite', 'gesto', 'manos']);
