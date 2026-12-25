// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/estilo/Datos.tsx — v6.14: los gráficos de datos que van con su caption (Unisono.tsx), rehechos con el material de cada estilo: gente que se
// enciende, cubos que saltan, montones de monedas que crecen, el antes que se queda atrás… Eran tarjetas negras con barras grises, de otro programa.
// Reciben lo mismo que los de Unisono (la zona Z en px, los golpes g(n), la piel P con acabado). La salida la hace Unisono.
import React from 'react';
import { Caja, caida, Chispas, Cilindro, clamp, elp, F, golpe as chispa, io, L, Letrero, Lienzo, Luz, Onda, Persona, Piel, pol, Polvo, rr, sale, sobre, tiembla, tr, useC, Visto } from '../tema/base';
import { Bulto } from './Kit';
import { Cosa, Placa, placaDe, quieta, useCuadro, usarPiel } from './comun';
import { PildoraE } from './Pildora';

export type CtxE = { t: number; Z: { x: number; y: number; w: number; h: number }; P: any; U: number; g: (n: number) => number; items: any[]; variante: string };
const mano = (q: number) => { const x = clamp(q); return x * x * (3 - 2 * x); };

/** Un dibujo de an × al unidades encajado en la zona. */
const Marco: React.FC<{ c: CtxE; an: number; al: number; uid: string; children: (p: ReturnType<typeof usarPiel>) => React.ReactNode; objeto?: (k: number, cx: number, cy: number) => React.ReactNode }> = ({ c, an, al, uid, children, objeto }) => {
  const p = usarPiel(c.P), { Z, U } = c, k = Math.min((Z.w * 1.02) / an, (Z.h * 1.06) / al, 1.25 * U), cx = Z.x + Z.w / 2, cy = Z.y + Z.h / 2;
  return <div className={p.clase} style={{ position: 'absolute', inset: 0 }}><style>{p.css}</style><div style={{ position: 'absolute', left: cx - 200 * k, top: cy - 200 * k }}><Lienzo P={p.P} lado={400 * k} uid={'da' + uid}>{children(p)}</Lienzo></div>{objeto && objeto(k, cx, cy)}</div>;
};

const GenteE: React.FC<{ c: CtxE }> = ({ c }) => {
  const v = clamp((Number(c.items[0]?.valor) || 0) / 100), n = 10, g = c.g(0), q = io(clamp((g + 0.02) / 0.75)), paso = 84;
  return <Marco c={c} an={880} al={210} uid="gen">{({ brinca }) => Array.from({ length: n }, (_, k) => {
    const e = brinca(g + 0.24 - k * 0.022), ll = clamp(v * n * q - k), on = ll > 0.5, gk = g - ((k + 0.5) / Math.max(1, v * n)) * 0.5, salta = on ? -26 * Math.sin(clamp(gk / 0.26) * Math.PI) : 0; if (e <= 0) return null;
    return <g key={k} transform={`translate(${(k - 4.5) * paso} ${28 + salta + (1 - Math.min(1, e)) * 70 + (on ? quieta(g + k * 0.6, 2.4, 2.4) : 0)}) scale(${Math.min(1.06, e)})`}><Persona x={0} y={0} s={0.98} ropa={on ? 'a' : 'gris'} tez={on ? 'piel' : 'claro'} pelo={on ? 'pelo' : 'gris'} largo={k % 3 === 1} o={on ? 1 : 0.72} /></g>;
  })}</Marco>;
};
const CubosE: React.FC<{ c: CtxE }> = ({ c }) => {
  const v = clamp((Number(c.items[0]?.valor) || 0) / 100) * 10, n = 10, g = c.g(0), q = io(clamp((g + 0.02) / 0.7));
  return <Marco c={c} an={900} al={210} uid="cub">{({ brinca }) => Array.from({ length: n }, (_, k) => {
    const e = Math.min(1.05, brinca(g + 0.24 - k * 0.02)), ll = clamp(v * q - k), gk = g - ((k + 0.3) / Math.max(1, v)) * 0.45, alza = ll > 0 ? 26 * Math.min(1, brinca(gk)) : 0, y = 6 + (1 - Math.min(1, e)) * 60, id = `cu${k}`; if (e <= 0) return null;
    return <g key={k} transform={`translate(${(k - 4.5) * 86 - 6} ${y})`}><Caja x={-32} y={-26} w={64} h={64} f={16} m={ll >= 1 ? 'a' : 'gris'} />
      {ll > 0 && <g transform={`translate(0 ${-alza + quieta(g + k * 0.5, 2, 2.2)})`}><clipPath id={id}><rect x={-34} y={-60} width={84 * (ll >= 1 ? 1 : Math.max(0.2, ll))} height={130} /></clipPath><g clipPath={`url(#${id})`}><Caja x={-32} y={-26} w={64} h={64} f={16} m="a" /></g></g>}
      <Onda y={40} r={70} g={ll > 0 ? gk - 0.05 : -1} plana /></g>;
  })}</Marco>;
};
const DineroE: React.FC<{ c: CtxE }> = ({ c }) => {
  const g = c.g(0), m = 6;
  return <Marco c={c} an={860} al={330} uid="din">{() => <g transform="translate(-10 0)">
    {Array.from({ length: m }, (_, k) => { const x = (k - 2.5) * 124, pilas = k + 2; return <g key={k}>{Array.from({ length: pilas }, (_, j) => { const gj = g + 0.2 - k * 0.075 - j * 0.03, y = 130 - j * 25 + caida(gj, 360, 0.2, 0.05); return gj > -0.2 && <Cilindro key={j} x={x} y={y - 20} rx={49} ry={15} h={20} m={k === m - 1 ? 'a' : 'oro'} tapa={k === m - 1 ? 'a' : 'amarillo'} />; })}</g>; })}
    <L d="M-330 40C-190 26-60-14 60-60S230-128 322-150" m="blanco" w={16} q={mano((g - 0.12) / 0.5)} /><L d="M-330 40C-190 26-60-14 60-60S230-128 322-150" m="a" w={9} q={mano((g - 0.12) / 0.5)} />
    {g > 0.5 && <g transform={`translate(336 -154) rotate(-14) scale(${1 + 0.3 * chispa(g - 0.55, 8)})`}><F d={pol([[-26, -28], [36, 0], [-26, 28]])} m="a" b="d" /></g>}
    <Chispas x={336} y={-154} r={84} g={g - 0.55} n={11} /></g>}</Marco>;
};
const TiempoE: React.FC<{ c: CtxE }> = ({ c }) => {
  const [a, b] = c.items, g0 = c.g(0), g1 = c.g(1), an = 820; if (!b) return <Cosa o="cronometro" P={c.P} cx={c.Z.x + c.Z.w / 2} cy={c.Z.y + c.Z.h / 2} lado={Math.min(c.Z.h * 1.25, 380 * c.U)} g={g0} v={{ texto: String(a?.num || '') }} uid="ti" />;
  const m = Math.max(Number(a.valor) || 1, Number(b.valor) || 1), largo = (x: any) => Math.max(0.14, clamp((Number(x.valor) || 0) / m)) * (an - 70);
  return <Marco c={c} an={an + 60} al={270} uid="tie" objeto={(k, cx, cy) => <Cosa o="cronometro" P={c.P} cx={cx - (an / 2 - 34) * k} cy={cy + 62 * k} lado={196 * k} g={g1} v={{ texto: String(b.num) }} uid="tie" style={{ opacity: clamp((g1 + 0.2) / 0.1) }} />}>{({ P, brinca, mide, oscura }) => {
    const q = placaDe(P), w0 = largo(a) * Math.max(0, Math.min(1.02, brinca(g0 + 0.12))), w1 = Math.max(120, largo(b)) * Math.max(0, Math.min(1.04, brinca(g1 + 0.1))), t0 = `${a.num} ${a.unidad}`, t1 = `${b.num} ${b.unidad}`, px = 56, atras = mano((g1 + 0.05) / 0.35), x0 = -an / 2 + 30, fuera = w1 < mide(t1, px) + 130;
    return <g><g opacity={1 - 0.42 * atras} transform={`translate(${-10 * atras} 0)`}><Placa x={x0} y={-124} w={w0} h={104} m={atras > 0.5 ? 'gris' : oscura ? undefined : 'b'} /><Letrero x={x0 + 38} y={-70} px={px} max={Math.max(60, w0 - 60)} ancla="start" color={oscura ? '#fff' : atras > 0.5 ? '#2a2c33' : sobre(P.c2)} o={clamp(g0 / 0.14)}>{t0}</Letrero>
      <L d={`M${x0 + 26} -64C${x0 + 120} -84 ${x0 + 200} -52 ${x0 + 60 + mide(t0, px)} -76`} m="rojo" w={13} q={tr(g1, 0.02, 0.24)} /></g>
      {g1 > -0.12 && <g><Placa x={x0} y={14} w={w1} h={104} m={oscura ? undefined : 'a'} />{fuera && <Placa x={x0 + w1 + 10} y={22} w={(mide(t1, px * 1.12) + 48) * clamp(g1 / 0.16)} h={88} canto={7} />}<Letrero x={fuera ? x0 + w1 + 34 : x0 + 118} y={68} px={px * 1.12} ancla="start" color={oscura ? '#fff' : fuera ? q.letra : sobre(P.c1)} o={clamp((g1 - 0.05) / 0.1)}>{t1}</Letrero><Chispas x={x0 + w1} y={66} r={92} g={g1} n={10} /></g>}</g>; }}</Marco>;
};
const DiasE: React.FC<{ c: CtxE }> = ({ c }) => {
  const n = Math.max(1, Math.min(10, Math.round(Number(c.items[0]?.valor) || 7))), g = c.g(0), paso = 104, rit = Math.min(0.12, 0.8 / n);
  return <Marco c={c} an={n * paso + 40} al={170} uid="dia">{({ P, brinca, oscura }) => Array.from({ length: n }, (_, k) => {
    const e = Math.min(1.05, brinca(g + 0.22 - k * 0.02)), gk = g - 0.04 - k * rit, ya = gk > 0, s = 1 + 0.16 * chispa(gk, 10); if (e <= 0) return null;
    return <g key={k} transform={`translate(${(k - (n - 1) / 2) * paso} ${(1 - Math.min(1, e)) * 60 + quieta(gk + k, 1.8)}) scale(${e * s}) rotate(${tiembla(gk, 24, 8) * 6})`}><Placa x={-44} y={-52} w={88} h={104} r={14} m={ya ? (oscura ? undefined : 'a') : oscura ? undefined : 'papel'} canto={7} /><F d={rr(-44, -52, 88, 26, [14, 14, 0, 0])} m={ya ? 'b' : 'gris'} b="v" />
      {[-20, 20].map(x => <L key={x} d={`M${x}-60V-42`} m="acero" w={7} />)}{ya ? <Visto y={14} s={62} q={tr(gk, 0, 0.18)} m={oscura || sobre(P.c1) === '#ffffff' ? 'blanco' : 'tinta'} w={0.19} /> : <Letrero y={16} px={44} color={oscura ? '#fff' : '#8a8d96'}>{String(k + 1)}</Letrero>}</g>;
  })}</Marco>;
};
const FechaE: React.FC<{ c: CtxE }> = ({ c }) => {
  const g = c.g(0), x = c.items[0] || {}, dia = String(x.num ?? x.dia ?? x.valor ?? ''), mes = String(x.texto ?? x.mes ?? '');
  return <Marco c={c} an={330} al={330} uid="fec">{({ P, oscura }) => { const q = placaDe(P), y = caida(g, 420, 0.24, 0.08), hoja = clamp((g + 0.05) / 0.34);
    return <g><Polvo y={150} r={130} g={g} /><g transform={`translate(0 ${y}) rotate(${tiembla(g, 18, 6) * 5 - 2} 0 -120)`}><Placa x={-122} y={-128} w={244} h={264} r={26} m={oscura ? undefined : 'papel'} canto={12} /><F d={rr(-122, -128, 244, 78, [26, 26, 0, 0])} m="a" b="v" />
      {[-62, 62].map(v => <L key={v} d={`M${v}-150V-104`} m="acero" w={15} />)}<Letrero y={-84} px={44} max={200} color={oscura ? '#fff' : sobre(P.c1)}>{mes}</Letrero><g transform={`translate(0 44) scale(${1 + 0.12 * chispa(g - 0.24, 9)})`}><Letrero px={148} max={210} y={6} color={q.letra}>{dia}</Letrero></g>
      {hoja > 0 && hoja < 1 && <g transform={`translate(${150 * hoja} ${-170 * hoja}) rotate(${46 * hoja} 0 -60)`} opacity={1 - hoja * hoja}><F d={rr(-116, -48, 232, 178, 8)} m={oscura ? 'noche' : 'papel'} b="s" /></g>}</g></g>; }}</Marco>;
};
const PasosE: React.FC<{ c: CtxE }> = ({ c }) => {
  const it = c.items.slice(0, 5), n = Math.max(2, it.length), an = 820, paso = (an - 150) / (n - 1), x0 = -(an - 150) / 2, ultimo = it.reduce((a, _x, k) => (c.g(k) > -0.02 ? k : a), -1);
  return <Marco c={c} an={an + 40} al={250} uid="pas">{({ P, brinca, mide, oscura }) => { const q = placaDe(P), pxL = Math.min(40, (paso - 34) / Math.max(1, ...it.map((x: any) => mide(String(x.texto || ''), 1)))), llega = clamp(it.reduce((a: number, _x: any, k: number) => a + (k ? clamp((c.g(k) + 0.2) / 0.22) : 0), 0) / (n - 1));
    return <g transform="translate(0 -34)"><L d={`M${x0} 0H${x0 + (an - 150)}`} m={oscura ? 'noche' : 'acero'} w={26} q={sale(clamp((c.g(0) + 0.2) / 0.3))} /><L d={`M${x0} 0H${x0 + (an - 150)}`} m="a" w={16} q={llega} />
      {it.map((x: any, k: number) => { const gk = c.g(k), ya = gk > -0.02, hecho = k < ultimo, e = Math.min(1.05, brinca(c.g(0) + 0.2 - k * 0.05)), s = 1 + 0.2 * chispa(gk, 9), w = mide(String(x.texto || ''), pxL) + 40, ap = Math.max(0, Math.min(1.03, brinca(gk + 0.02))); if (e <= 0) return null;
        return <g key={k} transform={`translate(${x0 + k * paso} ${quieta(gk + k, 1.6)})`}><g transform={`scale(${e * s})`}><F d={elp(0, 7, 56)} m={ya ? 'a' : 'gris'} b="s" /><F d={elp(0, 0, 56)} m={ya ? 'a' : 'gris'} b="r" /><Luz d={elp(-20, -26, 14, 8)} o={0.5} t="rotate(-34 -20 -26)" />
          {hecho ? <Visto s={78} q={tr(c.g(k + 1), -0.12, 0.2)} m={oscura || sobre(P.c1) === '#ffffff' ? 'blanco' : 'tinta'} w={0.19} /> : <Letrero px={62} y={3} color={oscura ? '#fff' : ya ? sobre(P.c1) : '#ffffff'}>{String(k + 1)}</Letrero>}</g><Onda r={104} g={gk} />
          {x.texto && ap > 0.01 && <g transform={`translate(0 106) scale(${ap} 1)`}><Placa x={-w / 2} y={-32} w={w} h={64} canto={6} /><Letrero px={pxL} y={2} color={q.letra}>{String(x.texto)}</Letrero></g>}</g>; })}</g>; }}</Marco>;
};
const RutaDosE: React.FC<{ c: CtxE }> = ({ c }) => {
  const [a, b] = c.items, g0 = c.g(0), g1 = c.g(1);
  return <Marco c={c} an={860} al={300} uid="rdo">{({ P, brinca, mide }) => { const q = placaDe(P), v = mano((g1 + 0.75) / 0.75), d = 'M-300 20C-170-170 170-170 300 20', X = (u: number) => -300 * (1 - u) ** 3 + 3 * -170 * (1 - u) ** 2 * u + 3 * 170 * (1 - u) * u * u + 300 * u ** 3, Y = (u: number) => 20 * (1 - u) ** 3 - 510 * (1 - u) ** 2 * u - 510 * (1 - u) * u * u + 20 * u ** 3;
    const ang = (Math.atan2(Y(Math.min(1, v + 0.02)) - Y(v), X(Math.min(1, v + 0.02)) - X(v)) * 180) / Math.PI;
    const sitio = (x: any, px: number, gk: number, m: string) => { const y = caida(gk, 260), t = String(x.texto || ''), w = mide(t, 42) + 44, ap = Math.max(0, Math.min(1.03, brinca(gk + 0.02))); return gk > -0.26 && <g transform={`translate(${px} 0)`}><Onda y={62} r={92} g={gk} plana /><g transform={`translate(0 ${y + 62}) scale(0.62) rotate(${tiembla(gk, 20, 6) * 5})`}><F d="M0 0C-34-64-96-116-96-184A96 96 0 0 1 96-184C96-116 34-64 0 0Z" m={m} b="r" /><F d={elp(0, -184, 44)} m="blanco" b="l" /></g>{ap > 0.01 && <g transform={`translate(0 106) scale(${ap} 1)`}><Placa x={-w / 2} y={-34} w={w} h={68} canto={6} /><Letrero px={42} y={2} color={q.letra}>{t}</Letrero></g>}</g>; };
    return <g><L d={d} m="blanco" w={8} trama="4 20" o={0.55 * clamp((g0 - 0.05) / 0.2)} /><L d={d} m="a" w={12} q={v} />{sitio(a, -300, g0, 'b')}{sitio(b, 300, g1, 'a')}
      {v > 0.01 && v < 0.995 && <g transform={`translate(${X(v)} ${Y(v)}) rotate(${ang}) scale(0.62)`}><F d={pol([[-100, -40], [120, 0], [-100, 40], [-64, 0]])} m="blanco" b="d" /></g>}</g>; }}</Marco>;
};
const OpcionesE: React.FC<{ c: CtxE }> = ({ c }) => {
  const it = c.items.slice(0, 3), n = it.length, paso = n > 2 ? 270 : 330;
  return <Marco c={c} an={paso * n + 20} al={280} uid="opc">{({ P, brinca, oscura }) => it.map((x: any, k: number) => { const gk = c.g(k), e = Math.min(1.05, brinca(gk + 0.14)), m = k === 0 ? 'a' : k === 1 ? 'blanco' : 'b', t = String(x.texto || ''); if (e <= 0) return null;
    return <g key={k} transform={`translate(${(k - (n - 1) / 2) * paso} ${(1 - Math.min(1, e)) * 160 + quieta(gk + k, 3)}) rotate(${(k % 2 ? 4 : -4) + (1 - Math.min(1, e)) * (k % 2 ? 26 : -26)}) scale(${1 + 0.1 * chispa(gk, 9)})`}><Placa x={-paso * 0.41} y={-108} w={paso * 0.82} h={210} r={30} m={oscura ? undefined : m} canto={15} />
      <Letrero px={t.length > 2 ? 74 : 150} max={paso * 0.7} y={4} color={oscura ? (k ? '#fff' : P.c1) : k === 1 ? '#15161a' : sobre(k ? P.c2 : P.c1)}>{t}</Letrero><Chispas r={170} g={gk} n={10} /></g>; })}</Marco>;
};
const ComentarE: React.FC<{ c: CtxE }> = ({ c }) => {
  const g = c.g(0), txt = String(c.items[0]?.texto || ''), an = 780;
  return <Marco c={c} an={an + 30} al={170} uid="com">{({ P, brinca, mide, oscura }) => { const q = placaDe(P), e = Math.max(0, Math.min(1.03, brinca(g + 0.16))), n = Math.round(txt.length * clamp((g - 0.02) / 0.42)), px = Math.min(62, (an - 330) / Math.max(1, mide(txt, 1))), manda = g - 0.62, listo = n >= txt.length && txt.length > 0;
    return <g><Placa x={(-an / 2) * e} y={-62} w={an * e} h={124} /><g opacity={clamp((e - 0.7) / 0.3)}><g transform={`translate(${-an / 2 + 70} 0)`}><F d={elp(0, 0, 42)} m="a" b="r" /><clipPath id="avc"><path d={elp(0, 0, 40)} /></clipPath><g clipPath="url(#avc)"><Persona x={0} y={18} s={0.78} ropa="blanco" /></g></g>
      <Letrero x={-an / 2 + 138} y={3} px={px} ancla="start" color={q.letra}>{txt.slice(0, n)}</Letrero>{manda < 0.1 && Math.floor(g * 3) % 2 === 0 && <L d={`M${-an / 2 + 146 + mide(txt.slice(0, n), px)} -28V28`} m="a" w={6} />}
      <g transform={`translate(${an / 2 - 72} 0) scale(${1 + 0.24 * chispa(manda, 9) - 0.12 * clamp((manda + 0.12) / 0.12) * (manda < 0 ? 1 : 0)})`}><F d={elp(0, 5, 45)} m={listo ? 'a' : 'gris'} b="s" /><F d={elp(0, 0, 45)} m={listo ? 'a' : 'gris'} b="r" /><L d="M0 20V-20M-17-4L0-21L17-4" m={oscura || sobre(P.c1) === '#ffffff' ? 'blanco' : 'tinta'} w={9} /></g><Chispas x={an / 2 - 72} r={88} g={manda} n={11} /></g></g>; }}</Marco>;
};

/** El de cada tipo, o null: ese sigue con el suyo de Unisono.tsx (los logos de las redes, la imagen de una cosa). */
export const datoE = (tipo: string, c: CtxE): React.ReactNode => {
  if (!c.P?.acabado || c.P.claro) return null;
  switch (tipo) {
    case 'porcentaje': return c.variante === 'gente' ? <GenteE c={c} /> : <CubosE c={c} />;
    case 'dinero': return <DineroE c={c} />;
    case 'tiempo': return <TiempoE c={c} />;
    case 'dias': return <DiasE c={c} />;
    case 'fecha': return <FechaE c={c} />;
    case 'pasos': return <PasosE c={c} />;
    case 'lugar': return c.items.length > 1 ? <RutaDosE c={c} /> : <UnaPildora c={c} tipo="lugar" texto={String(c.items[0]?.texto || '')} pais={c.items[0]?.pais || ''} />;
    case 'opciones': return <OpcionesE c={c} />;
    case 'cta': return c.variante === 'comentar' ? <ComentarE c={c} /> : <UnaPildora c={c} tipo="redes" accion={({ gustar: 'like' } as any)[c.variante] || c.variante} />;
    default: return null;
  }
};
/** La misma píldora, en el sitio del gráfico (el lugar con su bandera; seguir, guardar, compartir, me gusta). */
const UnaPildora: React.FC<any> = ({ c, ...props }) => { const { height: H } = useCuadro(); return <PildoraE {...props} pielE={c.P as Partial<Piel>} golpe={c.t - c.g(0)} y={((c.Z.y + c.Z.h / 2) / H) * 100} escala={Math.max(0.8, Math.min(1.3, c.Z.h / (150 * c.U)))} />; };
