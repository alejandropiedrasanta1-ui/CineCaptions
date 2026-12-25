// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/inmobiliaria.tsx — «Motions del tema» · casas y propiedades.
import { Caja, Chispas, Destello, F, Haz, IsoCaja, L, Letrero, Luz, Obj, Onda, Polvo, Sello, Sombra, Suelo, Vapor, caida, clamp, elp, golpe, io, iso, muelle, pol, rr, sale, tiembla, tr } from './base';

/** Una llave de verdad (cabeza a la izquierda, dientes a la derecha), 150 de largo. */
export const LlaveD: React.FC<{ m?: string }> = ({ m = 'oro' }) => (
  <g><F d="M-28-11H92L104 1V9L92 11H86V24H74V15H64V30H50V11H-28Z" m={m} b="v" /><Luz d="M-26-8H90L95-3H-26Z" o={0.5} />
    <F d={elp(-54, 0, 38, 36) + elp(-62, 0, 15, 15)} m={m} b="d" style={{ fillRule: 'evenodd' }} /><Luz d="M-80-20C-70-34-44-34-32-20C-46-28-66-28-80-20Z" o={0.55} /></g>
);
const Ventana: React.FC<{ x: number; y: number; w: number; h: number; luz: number }> = ({ x, y, w, h, luz }) => (
  <g><F d={rr(x - 5, y - 5, w + 10, h + 10, 3)} m="papel" b="m" /><F d={rr(x, y, w, h, 1)} m="vidrio" b="d" fino />{luz > 0 && <F d={rr(x, y, w, h, 1)} m="luz" b="v" o={luz} fino />}
    <Luz d={pol([[x + 3, y + h * 0.55], [x + w * 0.55, y + 2], [x + w * 0.8, y + 2], [x + 3, y + h * 0.9]])} o={0.35} /><L d={`M${x + w / 2} ${y}V${y + h}M${x} ${y + h / 2}H${x + w}`} m="papel" w={4} punta="butt" /><F d={rr(x - 8, y + h + 4, w + 16, 6, 2)} m="papel" b="s" fino /></g>
);

const Casa: Obj = ({ g, k }) => {
  const p1 = caida(g + 0.42, 190, 0.2), p2 = caida(g + 0.21, 230, 0.2), p3 = caida(g, 260, 0.2), luz = tr(g, 0.2, 0.18), gl = tr(g, 0.35, 0.45, muelle), ll = caida(g - 0.72, 210, 0.24), ap = 1 - 0.05 * golpe(g, 11);
  return <g><Suelo rx={158} x={6} q={clamp((g + 0.62) / 0.2)} />
    <g transform={`translate(0 150) scale(${2 - ap} ${ap}) translate(0 -150)`}>
      <g transform={`translate(138 150) scale(${gl})`}><L d="M0 0V-40" m="roble" w={11} /><F d={elp(0, -72, 30, 38)} m="hoja" b="r" /><F d={elp(-14, -50, 20, 22)} m="hoja" b="r" /><Luz d={elp(-10, -92, 8, 12)} o={0.3} /></g>
      {g > -0.63 && <g transform={`translate(0 ${p1})`}><Caja x={-118} y={62} w={190} h={88} f={42} m="pared"><F d={rr(-118, 140, 190, 10, 0)} m="piedra" b="m" fino /></Caja>
        <F d={rr(-20, 82, 44, 68, [4, 4, 0, 0])} m="madera" b="v" /><F d={rr(-13, 90, 30, 22, 3)} m="roble" b="m" fino /><F d={rr(-13, 118, 30, 26, 3)} m="roble" b="m" fino /><F d={elp(16, 118, 4)} m="oro" b="l" fino />
        <Ventana x={-100} y={84} w={54} h={38} luz={luz} /><F d={rr(34, 78, 30, 8, 2)} m="techo" b="m" fino /><F d={pol([[88, 74], [102, 65], [102, 104], [88, 113]])} m="vidrio" b="m" fino /></g>}
      {g > -0.42 && <g transform={`translate(0 ${p2})`}><Sombra d={pol([[-118, 62], [72, 62], [72, 70], [-118, 70]])} o={0.18} /><Caja x={-118} y={-26} w={190} h={88} f={42} m="pared" /><F d={rr(-124, 56, 202, 9, 2)} m="papel" b="m" />
        <Ventana x={-100} y={-6} w={46} h={42} luz={luz} /><Ventana x={8} y={-6} w={46} h={42} luz={clamp(luz * 1.4 - 0.4)} /><F d={pol([[88, -14], [102, -23], [102, 16], [88, 25]])} m="vidrio" b="m" fino /></g>}
      {g > -0.21 && <g transform={`translate(0 ${p3})`}><F d={rr(38, -128, 24, 52, 0)} m="ladrillo" b="h" /><F d={rr(33, -134, 34, 11, 2)} m="piedra" b="m" />
        <F d={pol([[-23, -122], [22, -148], [136, -46], [92, -18]])} m="techo" b="d" />{[0.25, 0.5, 0.75].map(q => <L key={q} d={`M${-23 + 115 * q} ${-122 + 104 * q}L${22 + 114 * q} ${-148 + 102 * q}`} m="techo" b="s" w={3} o={0.7} />)}
        <F d={pol([[-118, -26], [-23, -108], [72, -26]])} m="pared" b="v" /><F d={elp(-23, -56, 16)} m="papel" b="m" /><F d={elp(-23, -56, 11)} m={luz > 0.5 ? 'luz' : 'vidrio'} b="r" fino />
        <F d={pol([[-23, -124], [-138, -24], [-126, -8], [-23, -99], [80, -8], [92, -24]])} m="techo" b="v" /></g>}
    </g>
    <Polvo g={g} r={135} x={-10} /><Vapor x={50} y={-140} g={g - 0.6} alto={56} n={2} ancho={6} o={0.6} />
    {g > 0.48 && k > 0.3 && <g transform={`translate(-134 ${ll + 66}) rotate(${72 + 46 * tiembla(g - 0.72, 16, 5)}) scale(.86)`}><LlaveD m="a" /></g>}<Chispas x={-132} y={70} r={74} g={g - 0.72} n={9} /></g>;
};

const Puerta: Obj = ({ g }) => {
  const e = muelle(g + 0.42, 12, 9), ent = sale((g + 0.3) / 0.3), giro = tr(g, 0.1, 0.18), ab = tr(g, 0.32, 0.5, io) * 0.72 + 0.04 * tiembla(g - 0.8, 10, 5), w = 150, x0 = -75;
  const xr = x0 + w * (1 - ab * 0.86), dy = 34 * ab;                          // el canto libre de la hoja, abierta hacia nosotros
  return <g transform={`translate(0 150) scale(${0.8 + 0.2 * e} ${e}) translate(0 -150)`}><Suelo rx={130} />
    <F d={rr(-104, -150, 208, 300, [10, 10, 0, 0])} m="pared" b="v" /><F d={rr(-88, -134, 176, 284, [6, 6, 0, 0])} m="papel" b="h" />
    <F d={rr(x0, -122, w, 272, 0)} m="noche" b="v" fino />{ab > 0.01 && <><F d={rr(x0, -122, w, 272, 0)} m="luz" b="v" o={clamp(ab * 2)} fino /><F d={pol([[x0 + 36, 150], [x0 + 36, 10], [x0 + 92, -34], [x0 + w, 10], [x0 + w, 150]])} m="crema" b="v" o={ab} fino /><F d={rr(18, 60, 34, 90, [4, 4, 0, 0])} m="hoja" b="v" o={ab} fino />
      <Haz d={pol([[x0, 150], [x0 + w, 150], [x0 + w + 74 * ab, 196], [x0 - 26 * ab, 196]])} o={0.42 * ab} /></>}
    <F d={pol([[x0, -122], [xr, -122 - dy * 0.55], [xr, 150 + dy * 0.55], [x0, 150]])} m="madera" b="h" />
    {[[-0.86, -0.4], [-0.28, 0.42], [0.5, 0.9]].map(([a, b], j) => { const lx = x0 + (xr - x0) * 0.16, rx = x0 + (xr - x0) * 0.84, y = (v: number, q: number) => 14 + v * 136 + (v * dy * 0.55) * q; return <F key={j} d={pol([[lx, y(a, 0.16)], [rx, y(a, 0.84)], [rx, y(b, 0.84)], [lx, y(b, 0.16)]])} m="madera" b="m" fino />; })}
    {ab < 0.55 && <F d={elp(x0 + (xr - x0) * 0.86, 22, 13 * (1 - ab * 0.8), 15)} m="oro" b="r" />}
    {ab < 0.4 && <g transform={`translate(${x0 + (xr - x0) * 0.86 + 128 * (1 - ent) + 8} ${24}) scale(-0.76 ${0.76 * Math.cos(Math.PI * giro)})`} opacity={clamp((g + 0.3) / 0.1) * (1 - clamp((ab - 0.25) / 0.15))}><g transform="translate(-100 0)"><LlaveD m="a" /></g></g>}
    <Chispas x={54} y={22} r={52} g={g} n={8} /><Destello x={10} y={-60} r={46} g={g - 0.55} m="luz" d={0.7} /></g>;
};

const Plano: Obj = ({ g, v }) => {
  const e = sale((g + 0.4) / 0.34), sube = (n: number) => 42 * muelle(g + 0.06 - n * 0.07, 14, 9), mue = (n: number) => muelle(g - 0.34 - n * 0.09, 14, 9), S = 116;
  const muro = (x: number, y: number, w: number, d: number, n: number) => ({ x, y, w, d, n, o: x + y + w + d });
  const muros = [muro(-S, -S, 2 * S, 8, 0), muro(-S, -S, 8, 2 * S, 0), muro(-6, -S + 8, 8, 84, 1), muro(-6, 24, 8, S - 24, 2), muro(-S + 8, 10, 62, 8, 2), muro(40, 0, S - 40, 8, 3)].sort((a, b) => a.o - b.o);
  return <g transform={`translate(0 ${26 + 60 * (1 - e)}) scale(${0.7 + 0.3 * e})`} opacity={clamp(e * 2)}>
    <Sombra d={pol([iso(-S, -S + 26, -34), iso(S + 26, -S + 26, -34), iso(S + 26, S + 26, -34), iso(-S, S + 26, -34)])} o={0.26} suelta />
    <IsoCaja x={-S - 8} y={-S - 8} z={-16} w={2 * S + 16} d={2 * S + 16} h={16} m="azul" tapa="papel" />
    {([[-S + 8, -S + 8, 102, 118, 'madera'], [2, -S + 8, 114, 108, 'cielo'], [-S + 8, 18, 102, 98, 'crema'], [2, 8, 114, 108, 'madera']] as [number, number, number, number, string][]).map(([x, y, w, d, m], n) => {
      const q = tr(g, -0.22 + n * 0.05, 0.22); return q > 0 && <F key={n} d={pol([iso(x, y), iso(x + w * q, y), iso(x + w * q, y + d), iso(x, y + d)])} m={m} b="l" fino o={0.95} />; })}
    {muros.slice(0, 2).map((m, j) => <IsoCaja key={j} {...m} h={sube(m.n)} m="pared" tapa="papel" />)}
    {mue(0) > 0 && <g transform={`translate(0 ${-18 * (1 - mue(0))})`} opacity={clamp(mue(0) * 3)}><IsoCaja x={-98} y={-92} w={52} d={66} h={15} m="tela" tapa="blanco" /><IsoCaja x={-94} y={-88} z={15} w={44} d={16} h={8} m="papel" /></g>}
    {mue(1) > 0 && <g transform={`translate(0 ${-18 * (1 - mue(1))})`} opacity={clamp(mue(1) * 3)}><IsoCaja x={24} y={-94} w={78} d={24} h={26} m="claro" tapa="blanco" /><IsoCaja x={76} y={-66} w={26} d={44} h={26} m="claro" tapa="gris" /></g>}
    {muros.slice(2).map((m, j) => <IsoCaja key={j} {...m} h={sube(m.n)} m="pared" tapa="papel" />)}
    {mue(2) > 0 && <g transform={`translate(0 ${-18 * (1 - mue(2))})`} opacity={clamp(mue(2) * 3)}><IsoCaja x={26} y={34} w={24} d={64} h={16} m="a" /><IsoCaja x={26} y={34} z={16} w={9} d={64} h={16} m="a" /><IsoCaja x={66} y={50} w={26} d={30} h={10} m="roble" /></g>}
    {mue(3) > 0 && <g opacity={clamp(mue(3) * 3)}><IsoCaja x={-86} y={44} w={54} d={30} h={18} m="blanco" tapa="agua" /></g>}
    {v.num && <g transform={`translate(0 ${-150 - 8 * Math.sin(g * 2)}) scale(${muelle(g - 0.5, 13, 9)})`}><F d={rr(-72, -25, 144, 50, 25)} m="a" b="d" /><Letrero px={30} max={120} color={undefined} m="tinta">{v.num}</Letrero></g>}</g>;
};

const Edificio: Obj = ({ g, k }) => {
  const torres: [number, number, number, number, number, string][] = [[-92, 78, 150, 26, 0.16, 'acero'], [72, 74, 190, 26, 0.08, 'metal'], [-14, 98, 276, 34, 0, 'vidrio']];
  return <g><Suelo rx={170} q={clamp((g + 0.4) / 0.2)} />{torres.map(([x, w, h0, f, tarde, m], n) => {
    const h = h0 * (0.35 + 0.65 * clamp(k * 1.2)) * clamp(muelle(g + 0.34 - tarde, 9, 7), 0, 1.06); if (h < 6) return null;
    const y = 150 - h, filas = Math.floor((h - 22) / 26), cols = n === 2 ? 4 : 3, an = (w - 16) / cols;
    return <g key={n}><Caja x={x - w / 2} y={y} w={w} h={h} f={f} m={m} /><Luz d={pol([[x - w / 2, y], [x - w / 2 + w * 0.36, y], [x - w / 2, y + Math.min(h, 120)]])} o={0.2} />
      {Array.from({ length: Math.max(0, filas) }, (_, i) => Array.from({ length: cols }, (_v, j) => { const enc = tr(g, 0.12 + ((i * 5 + j * 3 + n * 4) % 13) * 0.055, 0.1); return <F key={`${i}${j}`} d={rr(x - w / 2 + 8 + j * an + 3, y + 14 + i * 26, an - 6, 15, 1.5)} m={enc > 0.5 && (i * 3 + j * 7 + n) % 5 ? 'luz' : 'noche'} b="m" fino />; }))}
      {n === 2 && h > 200 && <><F d={rr(x - 22, y - 16, 44, 16, 2)} m="acero" b="v" fino /><L d={`M${x} ${y - 16}V${y - 46}`} m="acero" w={5} /><circle cx={x} cy={y - 48} r={5 + 2 * Math.sin(g * 9)} fill="#ff4c4c" /></>}
      <F d={rr(x - 15, 124, 30, 26, [6, 6, 0, 0])} m="a" b="v" /></g>; })}<Polvo g={g + 0.12} r={150} />
    {[-138, 124].map((x, j) => <g key={x} transform={`translate(${x} 150) scale(${muelle(g - 0.25 - j * 0.1)})`}><L d="M0 0V-22" m="roble" w={7} /><F d={elp(0, -38, 19, 24)} m="hoja" b="r" /></g>)}</g>;
};

const Cartel: Obj = ({ g, v }) => {
  const poste = sale((g + 0.4) / 0.24), cae = caida(g, 150, 0.2, 0), osc = 16 * Math.exp(-2.2 * Math.max(0, g)) * Math.sin(7.5 * g) * (g > 0 ? 1 : 0), s = g - 0.62;
  return <g><Suelo rx={96} x={-60} q={poste} /><g transform={`translate(0 ${190 * (1 - poste)})`}><F d={rr(-128, -146, 20, 298, 4)} m="papel" b="h" /><F d={rr(-136, -158, 36, 15, 4)} m="papel" b="m" /><F d={rr(-128, -122, 256, 18, 4)} m="papel" b="v" /><Sombra d={rr(-128, -106, 256, 5, 0)} o={0.2} />
      <F d={elp(-118, 150, 34, 12)} m="pasto" b="v" /></g>
    {g > -0.2 && <g transform={`translate(0 ${cae}) rotate(${osc} 12 -112)`}><L d="M-62-104V-74M86-104V-74" m="acero" w={6} /><F d={rr(-96, -76, 216, 138, 12)} m="a" b="v" /><F d={rr(-86, -66, 196, 118, 7)} m="papel" b="v" fino />
      <F d={pol([[12, -58], [-26, -30], [-18, -30], [-18, -8], [42, -8], [42, -30], [50, -30]])} m="a" b="d" fino /><F d={rr(5, -28, 14, 20, 1)} m="papel" b="m" sin />
      <Letrero x={12} y={22} px={44} max={180}>{v.texto || 'Se vende'}</Letrero><Luz d={pol([[-86, -60], [-20, -66], [-60, 52], [-86, 52]])} o={0.22} />
      {v.texto2 && s > -0.1 && <g transform={`translate(12 20) rotate(-9) scale(${s < 0 ? 1.8 + s * -8 : 1 + 0.12 * golpe(s, 12)})`} opacity={clamp((s + 0.1) / 0.06)}><F d={rr(-104, -31, 208, 62, 9)} m="rojo" b="v" /><path d={rr(-96, -23, 192, 46, 5)} fill="none" stroke="#fff" strokeWidth={3} opacity={0.85} /><Letrero px={44} max={172} color="#ffffff">{v.texto2}</Letrero></g>}</g>}
    <Onda x={12} y={0} r={170} g={s} m="rojo" /></g>;
};

const Ubicacion: Obj = ({ g, v }) => {
  const e = sale((g + 0.42) / 0.34), S = 124, p = caida(g, 240, 0.26, 0.16), casa = (x: number, y: number, n: number, m: string) => { const q = muelle(g - 0.14 - n * 0.06, 14, 9); return q > 0.02 && <g transform={`translate(${iso(x, y)[0]} ${iso(x, y)[1]}) scale(${q}) translate(${-iso(x, y)[0]} ${-iso(x, y)[1]})`}><IsoCaja x={x - 15} y={y - 15} w={30} d={30} h={19} m="pared" /><F d={pol([iso(x - 18, y - 18, 19), iso(x, y, 42), iso(x - 18, y + 18, 19)])} m={m} b="m" fino /><F d={pol([iso(x - 18, y + 18, 19), iso(x, y, 42), iso(x + 18, y + 18, 19)])} m={m} b="l" fino /><F d={pol([iso(x + 18, y + 18, 19), iso(x, y, 42), iso(x + 18, y - 18, 19)])} m={m} b="s" fino /></g>; };
  return <g transform={`translate(0 ${36 + 50 * (1 - e)}) scale(${0.72 + 0.28 * e})`} opacity={clamp(e * 2)}>
    <Sombra d={pol([iso(-S, -S + 30, -34), iso(S + 30, -S + 30, -34), iso(S + 30, S + 30, -34), iso(-S, S + 30, -34)])} o={0.24} suelta /><IsoCaja x={-S} y={-S} z={-18} w={2 * S} d={2 * S} h={18} m="tierra" tapa="pasto" />
    {([[-26, -S, 26, 2 * S], [-S, 22, 2 * S, 26]] as number[][]).map(([x, y, w, d], n) => <F key={n} d={pol([iso(x, y), iso(x + w, y), iso(x + w, y + d), iso(x, y + d)])} m="gris" b="l" sin />)}
    <L d={`M${iso(-13, -S).join(' ')}L${iso(-13, S).join(' ')}M${iso(-S, 35).join(' ')}L${iso(S, 35).join(' ')}`} m="blanco" w={3} trama="10 9" /><F d={pol([iso(48, 66), iso(S - 10, 66), iso(S - 10, S - 10), iso(48, S - 10)])} m="agua" b="d" fino />
    {casa(-86, -84, 0, 'techo')}{casa(-72, -22, 1, 'azul')}{casa(52, -90, 2, 'techo')}{casa(94, -20, 3, 'naranja')}{casa(-88, 88, 4, 'techo')}
    <Onda x={iso(26, -22)[0]} y={iso(26, -22)[1]} r={110} g={g} plana d={0.7} /><Onda x={iso(26, -22)[0]} y={iso(26, -22)[1]} r={80} g={g - 0.25} plana d={0.7} />
    <Sombra d={elp(iso(26, -22)[0], iso(26, -22)[1], 26, 9)} o={0.3 * clamp(1 + p / 240)} />
    {g > -0.26 && <g transform={`translate(${iso(26, -22)[0]} ${iso(26, -22)[1] + p}) scale(${1 + 0.14 * tiembla(g, 22, 8)} ${1 - 0.2 * tiembla(g, 22, 8)})`}><F d="M0 0C-22-40-52-62-52-96A52 52 0 1 1 52-96C52-62 22-40 0 0Z" m="a" b="d" /><F d={elp(0, -97, 25)} m="papel" b="r" fino /><Luz d="M-38-108C-34-134-10-142 6-140C-14-132-28-122-30-100Z" o={0.42} />
      <F d={pol([[0, -114], [-16, -100], [-11, -100], [-11, -84], [11, -84], [11, -100], [16, -100]])} m="a" b="m" sin /></g>}
    {v.lugares?.[0] && <g transform={`translate(0 104) scale(${muelle(g - 0.3, 13, 9)})`}><F d={rr(-112, -26, 224, 52, 12)} m="papel" b="v" /><Letrero px={32} max={200}>{v.lugares[0]}</Letrero></g>}</g>;
};

const Habitacion: Obj = ({ g }) => {
  const e = muelle(g + 0.4, 12, 9), cama = caida(g, 150, 0.24), sq = tiembla(g, 20, 6), luz = tr(g, 0.32, 0.1), al = (n: number) => caida(g - 0.2 - n * 0.1, 130, 0.22, 0.2);
  return <g><Suelo rx={165} q={clamp(e)} /><g transform={`translate(0 150) scale(${clamp(e, 0, 1.04)}) translate(0 -150)`}><F d={rr(-160, -140, 320, 290, 10)} m="cielo" b="v" /><F d={rr(-160, 96, 320, 54, [0, 0, 10, 10])} m="madera" b="v" />
      <F d={rr(28, -112, 104, 96, 6)} m="papel" b="m" /><F d={rr(36, -104, 88, 80, 2)} m="noche" b="v" fino /><circle cx={100} cy={-78} r={13} fill="#fff6d8" opacity={0.95} /><L d="M80-104V-24M36-64H124" m="papel" w={5} punta="butt" /></g>
    {g > -0.24 && <g transform={`translate(0 ${cama})`}><Sombra d={elp(-6, 146, 136, 12)} o={0.3} /><F d={rr(-140, -34, 24, 180, 8)} m="roble" b="h" /><F d={rr(-128, 88, 258, 38, 6)} m="roble" b="v" /><F d={rr(-122, 124, 14, 24, 3)} m="roble" b="s" fino /><F d={rr(112, 124, 14, 24, 3)} m="roble" b="s" fino />
      <g transform={`translate(0 96) scale(1 ${1 - 0.16 * sq}) translate(0 -96)`}><F d={rr(-122, 44, 250, 50, 16)} m="blanco" b="v" /><F d="M-34 40C10 26 90 28 130 46V100C90 108 6 108-34 98Z" m="a" b="d" /><F d="M-34 40C-28 36-10 34 6 33V102C-10 102-24 100-34 98Z" m="papel" b="v" fino /><L d="M40 46C60 60 90 58 112 54" m="a" b="s" w={4} o={0.6} /></g></g>}
    {[0, 1].map(n => g > -0.02 + n * 0.1 && <g key={n} transform={`translate(${-92 + n * 28} ${26 + al(n) + n * 6}) rotate(${-14 + n * 10})`}><F d="M-34-22C-20-30 20-30 34-22C40-8 40 8 34 22C20 28-20 28-34 22C-40 8-40-8-34-22Z" m={n ? 'papel' : 'crema'} b="v" /></g>)}
    <g transform={`translate(-112 ${-78}) rotate(${6 * tiembla(g - 0.3, 14, 4)} 0 -62)`}><L d="M0-62V-24" m="tinta" w={4} /><F d="M-30 14L-16-24H16L30 14Z" m="crema" b="v" /></g>{luz > 0 && <Haz d="M-142-64H-82L-46 60H-160Z" o={0.32 * luz} />}</g>;
};

const Banera: Obj = ({ g }) => {
  const e = caida(g, 180, 0.26), ll = tr(g, 0.1, 0.75), agua = 34 - 46 * ll;
  return <g><Suelo rx={140} q={clamp((g + 0.3) / 0.25)} /><g transform={`translate(0 ${e})`} opacity={g > -0.26 ? 1 : 0}><L d="M118 40V-78C118-122 58-122 58-84" m="metal" w={15} /><F d={rr(40, -88, 36, 14, 6)} m="metal" b="v" />
      {ll > 0 && ll < 1 && <L d={`M58-74V${agua + 14}`} m="agua" w={17} o={0.9} />}
      {[0, 1, 2, 3, 4, 5, 6].map(n => { const q = muelle(g - 0.3 - n * 0.06, 13, 9), r = 20 + (n * 7) % 13; return q > 0 && <g key={n} transform={`translate(${-104 + n * 31} ${26 - (n % 3) * 15 + 3 * Math.sin(g * 2.4 + n)}) scale(${q})`}><F d={elp(0, 0, r)} m="blanco" b="r" fino /></g>; })}
      <F d="M-112 122L-126 150H-104L-88 124ZM112 122L126 150H104L88 124Z" m="oro" b="v" /><F d="M-146 26H146C144 92 118 128 74 128H-74C-118 128-144 92-146 26Z" m="blanco" b="v" /><Sombra d="M-140 60C-130 104-108 128-74 128H74C108 128 130 104 140 60C124 96 100 108 70 108H-70C-100 108-124 96-140 60Z" o={0.12} /><F d={rr(-158, 14, 316, 20, 10)} m="blanco" b="v" /><Luz d={rr(-120, 44, 90, 12, 6)} o={0.7} />
      {[0, 1, 2].map(n => { const q = (g * 0.4 + n / 3) % 1; return g > 0.5 && <g key={n} opacity={1 - q} transform={`translate(${-60 + n * 54 + 12 * Math.sin(g * 3 + n)} ${-20 - 120 * q}) scale(${0.6 + 0.4 * (n % 2)})`}><F d={elp(0, 0, 15)} m="vidrio" b="r" fino o={0.8} /></g>; })}
      <g transform={`translate(-62 ${-6 + 4 * Math.sin(g * 3)}) rotate(${7 * Math.sin(g * 2.6)}) scale(${muelle(g - 0.5, 13, 8)})`}><F d="M-30 8C-30-10-4-10 4-6C2-34 38-36 36-8C36 14 18 22-2 22C-18 22-30 18-30 8Z" m="amarillo" b="v" /><F d="M34-12L52-8L35-3Z" m="naranja" b="m" fino /><F d={elp(24, -15, 3)} m="tinta" b="m" sin /></g></g><Polvo g={g} r={120} /></g>;
};

/** Una hoja que se firma y se sella: contratos, escrituras, acuerdos (también en «legal»). */
export const Firma: Obj = ({ g, v }) => {
  const e = muelle(g + 0.34, 11, 9), q = tr(g, 0.1, 0.62, (x) => clamp(x)), F0 = 'M-74 78C-60 30-46 34-50 70C-52 92-34 52-22 52C-12 52-26 84-10 80C6 76 4 50 16 52C26 54 8 86 24 82C44 78 60 58 82 62', px = -74 + 156 * q, py = 66 + 18 * Math.sin(q * 21) * (1 - q * 0.5), s = g - 0.86;
  return <g><Suelo rx={118} q={clamp(e)} /><g transform={`translate(0 ${70 * (1 - e)}) rotate(${-4 + 10 * (1 - e)})`} opacity={clamp((g + 0.36) / 0.12)}><Sombra d={rr(-104, -150, 226, 302, 8)} o={0.18} /><F d={rr(-116, -160, 226, 302, 8)} m="papel" b="d" /><F d={pol([[70, 142], [110, 102], [110, 142]])} m="claro" b="s" fino />
      <Letrero x={-3} y={-126} px={26} max={180}>{v.texto || ''}</Letrero>{!v.texto && <L d="M-60-126H54" m="tinta" w={11} />}{[-88, -66, -44, -22, 0].map((y, n) => <L key={y} d={`M-90 ${y}H${n === 4 ? 10 : n % 2 ? 78 : 86}`} m="gris" b="l" w={7} />)}
      <L d="M-90 100H86" m="gris" w={3} /><L d={F0} m="azul" w={7} q={q} /></g>
    <g transform={`translate(${px + 60 * (1 - clamp((g + 0.2) / 0.3)) + 90 * tr(g, 0.8, 0.3)} ${py - 70 * tr(g, 0.8, 0.3)}) rotate(38)`} opacity={clamp((g + 0.2) / 0.12) * (1 - tr(g, 1.0, 0.2))}><F d="M-4-2L-12-30H12L4-2Z" m="oro" b="h" /><F d={rr(-14, -136, 28, 108, 9)} m="noche" b="c" /><F d={rr(-15, -48, 30, 9, 2)} m="oro" b="c" fino /><F d={rr(8, -132, 7, 56, 3)} m="oro" b="m" fino /></g>
    <Sello x={76} y={98} r={46} g={s} m="a" /><Onda x={76} y={98} r={92} g={s} /></g>;
};

export const INMOBILIARIA: Record<string, Obj> = { casa: Casa, puerta: Puerta, plano: Plano, edificio: Edificio, cartel: Cartel, ubicacion: Ubicacion, habitacion: Habitacion, banera: Banera, firma: Firma };
