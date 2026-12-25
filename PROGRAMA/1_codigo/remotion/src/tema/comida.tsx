// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/comida.tsx — «Motions del tema» · comida, cocina y restaurantes.
import { Chispas, Destello, F, L, Letrero, Luz, Obj, Onda, Polvo, Sombra, Suelo, Vapor, Visto, arco, caida, clamp, elp, golpe, io, mezcla, muelle, rr, sale, sector, tiembla, tr } from './base';

/** Llamas de cocina: lenguas que respiran. */
export const Fuego: React.FC<{ x?: number; y: number; w: number; h: number; g: number; n?: number; q?: number }> = ({ x = 0, y, w, h, g, n = 5, q = 1 }) => (
  <g>{Array.from({ length: n }, (_, k) => { const cx = x + (k / (n - 1) - 0.5) * w, a = h * q * (0.72 + 0.28 * Math.sin(g * 17 + k * 2.4)) * (k % 2 ? 0.78 : 1), an = (w / n) * 0.78, d = 6 * Math.sin(g * 11 + k); return a > 3 && <g key={k}>
    <F d={`M${cx - an / 2} ${y}C${cx - an * 0.7} ${y - a * 0.5} ${cx - an * 0.1 + d} ${y - a * 0.55} ${cx + d} ${y - a}C${cx + an * 0.2 + d} ${y - a * 0.6} ${cx + an * 0.75} ${y - a * 0.45} ${cx + an / 2} ${y}Z`} m="naranja" b="v" fino /><F d={`M${cx - an * 0.26} ${y}C${cx - an * 0.4} ${y - a * 0.28} ${cx} ${y - a * 0.34} ${cx + d * 0.5} ${y - a * 0.56}C${cx + an * 0.1} ${y - a * 0.3} ${cx + an * 0.42} ${y - a * 0.24} ${cx + an * 0.26} ${y}Z`} m="amarillo" b="v" sin /></g>; })}</g>
);

const Plato: Obj = ({ g }) => {
  const e = sale((g + 0.42) / 0.3), sube = g < 0 ? 5 * Math.max(0, tiembla(g + 0.16, 40, 10)) : 118 * muelle(g * 0.62, 7, 5), gira = clamp(g / 0.4) * 15, br = tiembla(g, 18, 6);
  return <g><Suelo rx={158} q={e} /><g transform={`translate(${190 * (1 - e)} 0)`} opacity={clamp(e * 2)}><F d={elp(0, 124, 156, 26)} m="claro" b="s" /><F d={elp(0, 116, 156, 27)} m="blanco" b="d" /><F d={elp(0, 114, 112, 18)} m="claro" b="v" fino />
      <g transform={`translate(0 116) scale(${1 + 0.05 * br} ${1 - 0.09 * br}) translate(0 -116)`}><F d="M-84 100C-102 66-72 48-56 60C-50 36-16 40-16 62C-2 54 10 74 0 92C-14 112-64 114-84 100Z" m="hoja" b="r" fino /><L d="M-70 92C-62 78-52 72-44 58M-34 96C-32 82-28 74-24 62" m="hoja" b="s" w={4} />
        <Sombra d={elp(26, 112, 78, 12)} o={0.25} /><F d="M-34 84C-26 56 30 48 70 56C104 62 106 94 82 104C46 118-6 116-26 106C-36 102-38 94-34 84Z" m="carne" b="v" /><F d="M-34 84C-26 56 30 48 70 56C94 60 102 78 94 90C60 98 2 100-34 84Z" m="carne" b="l" fino /><L d="M-4 64L8 92M24 57L40 94M54 56L72 90" m="tinta" w={7} o={0.6} />
        <F d={elp(86, 98, 19)} m="amarillo" b="r" fino /><F d={elp(86, 98, 14)} m="crema" b="m" sin /><L d="M86 84V112M74 91L98 105M74 105L98 91" m="amarillo" w={3} /><F d={elp(18, 50, 10, 6)} m="hoja" b="l" fino t="rotate(-20 18 50)" /><F d={elp(32, 48, 9, 5)} m="hoja" b="m" fino t="rotate(24 32 48)" /></g>
      <Luz d="M-138 112C-120 96-70 92-30 92C-80 98-116 106-128 122Z" o={0.7} />
      <g transform={`translate(${gira * 2.2} ${-sube}) rotate(${gira} 0 90)`} opacity={1 - tr(g, 0.34, 0.24)}><F d="M-126 108C-126 6-66-46 0-46C66-46 126 6 126 108Z" m="metal" b="c" /><Luz d="M-96 88C-96 20-58-18-24-28C-52 0-68 38-70 90Z" o={0.75} /><F d={rr(-138, 102, 276, 15, 8)} m="metal" b="v" /><F d={rr(-9, -62, 18, 18, 4)} m="metal" b="s" /><F d={elp(0, -72, 17)} m="a" b="r" /></g></g>
    <Chispas y={40} r={165} g={g} n={12} d={0.6} /><Vapor x={16} y={42} g={g - 0.1} alto={118} ancho={92} n={4} o={0.85} /></g>;
};

const Sarten: Obj = ({ g }) => {
  const e = caida(g, 190, 0.26, 0.05), ciclo = g - 0.12, v = ciclo < 0 ? -1 : (ciclo % 1.15) / 0.72, aire = v >= 0 && v < 1, incl = aire ? -13 * Math.sin(Math.PI * clamp(v * 2.4)) : 0;
  const cosas: [string, number, number, number][] = [['tomate', -56, 108, 18], ['hoja', -22, 150, 20], ['queso', 12, 128, 17], ['tomate', 42, 164, 15], ['hoja', 66, 116, 17], ['naranja', -78, 134, 15]];
  return <g><Suelo rx={130} x={-20} /><Fuego x={-26} y={152} w={170} h={62} g={g} q={clamp((g + 0.1) / 0.25)} />
    <g transform={`translate(0 ${e}) rotate(${incl} 60 80)`}><g transform="rotate(-9 76 72)"><F d={rr(76, 60, 118, 24, 12)} m="roble" b="v" /><F d={rr(70, 58, 26, 28, 6)} m="acero" b="v" fino /><F d={elp(178, 72, 5)} m="noche" b="m" fino /></g>
      <F d="M-138 58C-134 100-104 114-26 114C52 114 82 100 86 58Z" m="goma" b="v" /><F d={elp(-26, 58, 113, 25)} m="acero" b="v" /><F d={elp(-26, 60, 100, 19)} m="noche" b="v" fino /><Luz d="M-118 72C-112 96-90 104-60 106C-84 98-100 88-104 74Z" o={0.4} /></g>
    {cosas.map(([m, x, h, r], n) => { const q = aire ? v : 0, y = 54 - h * 4 * q * (1 - q) + (aire ? 0 : e * 0.9), gir = aire ? 360 * q * (n % 2 ? 1 : -1) : n * 40; return <g key={n} transform={`translate(${x - 26 + (n - 2.5) * 5 * Math.sin(Math.PI * q)} ${y}) rotate(${gir})`}>
      {m === 'hoja' ? <F d={`M${-r} 0C${-r * 0.5} ${-r} ${r * 0.5} ${-r} ${r} 0C${r * 0.5} ${r * 0.7} ${-r * 0.5} ${r * 0.7} ${-r} 0Z`} m={m} b="v" /> : m === 'queso' ? <F d={rr(-r, -r * 0.8, 2 * r, 1.6 * r, 5)} m={m} b="d" /> : <><F d={elp(0, 0, r, r * 0.86)} m={m} b="r" /><Luz d={elp(-r * 0.3, -r * 0.3, r * 0.3, r * 0.18)} o={0.6} /></>}</g>; })}
    <F d="M-138 58A112 24 0 0 0 86 58C82 72 40 88-26 88C-92 88-134 72-138 58Z" m="goma" b="v" t={`translate(0 ${e}) rotate(${incl} 60 80)`} fino /><Vapor x={-26} y={20} g={g - 0.3} alto={96} ancho={100} n={3} o={0.55} /><Polvo g={g} r={90} /></g>;
};

const Hamburguesa: Obj = ({ g }) => {
  const c = (n: number) => caida(g + 0.09 * (6 - n), 240, 0.2, n === 6 ? 0.1 : 0.03), ap = 1 - 0.13 * golpe(g, 7) * Math.cos(g * 22), ver = (n: number) => g + 0.09 * (6 - n) > -0.2, p = caida(g - 0.4, 200, 0.2, 0.05);
  return <g><Suelo rx={142} /><g transform={`translate(0 150) scale(${2 - ap} ${ap}) translate(0 -150)`}>
    {ver(0) && <g transform={`translate(0 ${c(0)})`}><F d="M-118 104H118C122 132 104 150 72 150H-72C-104 150-122 132-118 104Z" m="pan" b="v" /><F d={rr(-116, 98, 232, 12, 6)} m="crema" b="m" fino /></g>}
    {ver(1) && <F t={`translate(0 ${c(1)})`} d="M-132 84C-118 72 118 72 132 84C128 102 112 94 100 104C86 114 74 96 58 104C42 114 28 96 10 104C-6 114-24 96-40 104C-58 114-70 96-86 104C-104 112-128 102-132 84Z" m="hoja" b="v" />}
    {ver(2) && <g transform={`translate(0 ${c(2)})`}><F d={rr(-122, 48, 244, 42, 19)} m="carne" b="v" /><Luz d={rr(-100, 54, 150, 6, 3)} o={0.25} />{[-84, -40, 6, 50, 88].map((x, n) => <F key={x} d={elp(x, 70 + (n % 2) * 6, 7, 4)} m="roble" b="s" sin o={0.55} />)}</g>}
    {ver(3) && <F t={`translate(0 ${c(3)})`} d="M-126 40H126L112 54L84 54L62 82L38 54H-34L-64 72L-88 54H-114Z" m="queso" b="v" />}
    {ver(4) && <g transform={`translate(0 ${c(4)})`}>{[-62, 4, 66].map(x => <g key={x}><F d={rr(x - 44, 24, 88, 19, 9)} m="tomate" b="v" /><Luz d={rr(x - 34, 28, 40, 4, 2)} o={0.5} /></g>)}</g>}
    {ver(5) && <F t={`translate(0 ${c(5)})`} d="M-126 18C-110 8 110 8 126 18C122 34 106 26 92 34C76 44 62 28 46 34C30 42 14 26-4 34C-22 42-36 28-54 34C-72 42-88 26-102 34C-114 38-124 30-126 18Z" m="hoja" b="v" />}
    {ver(6) && <g transform={`translate(0 ${c(6)})`}><F d="M-120 14C-128-62-70-102 0-102C70-102 128-62 120 14C120 22 112 26 104 26H-104C-112 26-120 22-120 14Z" m="pan" b="v" /><Luz d="M-94-22C-84-62-46-84-8-88C-48-70-72-46-78-14Z" o={0.5} />
      {[[-62, -46], [-24, -72], [18, -58], [56, -66], [78, -26], [34, -24], [-20, -34], [-86, -8], [-48, -8]].map(([x, y], n) => <F key={n} d={elp(x, y, 8, 5)} m="crema" b="l" fino t={`rotate(${n * 37} ${x} ${y})`} />)}</g>}
    {g > 0.2 && <g transform={`translate(0 ${p})`}><L d="M0-170V-60" m="madera" w={7} /><F d={`M3-170C24-${180 + 5 * Math.sin(g * 8)} 44-158 66-168V-128C44-118 24-138 3-128Z`} m="a" b="h" /></g>}</g>
    <Chispas y={26} r={178} g={g} n={12} d={0.45} /><Destello x={-84} y={-70} r={34} g={g - 0.55} /></g>;
};

const Pizza: Obj = ({ g }) => {
  const e = muelle(g + 0.3, 11, 8), gira = -70 * (1 - sale((g + 0.36) / 0.5)), s = 54 * muelle((g - 0.16) * 0.6, 9, 6), a0 = 12, a1 = 60, am = ((a0 + a1) / 2 - 90) * (Math.PI / 180), dx = s * Math.cos(am), dy = s * Math.sin(am), R = 138;
  const cosas: [number, number, string][] = [[-70, -58, 'p'], [-6, -86, 'p'], [-96, 14, 'p'], [-30, -14, 'p'], [-58, 72, 'p'], [18, 46, 'p'], [74, 60, 'p'], [4, 100, 'p'], [-36, -98, 'h'], [-66, 22, 'h'], [-14, 34, 'h'], [46, 90, 'h'], [-104, -30, 'h'], [96, 26, 'h'], [-24, 74, 'o'], [-92, 52, 'o'], [-34, -56, 'o'], [56, 34, 'o']];
  const encima = (lista: [number, number, string][]) => lista.map(([x, y, q], n) => q === 'p' ? <g key={n}><Sombra d={elp(x + 2, y + 4, 21)} o={0.2} /><F d={elp(x, y, 20)} m="tomate" b="r" fino /><F d={elp(x - 6, y - 4, 3)} m="vino" b="m" sin o={0.6} /><F d={elp(x + 6, y + 5, 3)} m="vino" b="m" sin o={0.6} /></g>
    : q === 'h' ? <F key={n} d={`M${x - 15} ${y}C${x - 6} ${y - 12} ${x + 8} ${y - 11} ${x + 15} ${y}C${x + 7} ${y + 10} ${x - 7} ${y + 10} ${x - 15} ${y}Z`} m="hoja" b="d" fino t={`rotate(${n * 53} ${x} ${y})`} /> : <F key={n} d={elp(x, y, 9) + elp(x, y, 4)} m="noche" b="m" fino style={{ fillRule: 'evenodd' }} />);
  const grados = (a: number, b: number) => <><F d={sector(0, 0, R + 14, a, b)} m="pan" b="r" /><F d={sector(0, 0, R - 4, a, b)} m="tomate" b="m" sin /><F d={sector(0, 0, R - 10, a, b)} m="queso" b="r" sin /></>;
  return <g transform={`scale(${e})`} opacity={clamp((g + 0.32) / 0.08)}><g transform={`rotate(${gira})`}><F d={elp(0, 5, 174, 174)} m="madera" b="d" /><L d="M-150-60C-60-72 60-52 156-66M-166 34C-60 24 80 44 168 30M-120 116C-40 106 60 124 124 112" m="roble" w={3} o={0.45} /><Sombra d={elp(4, 10, R + 14)} o={0.25} />
      {grados(a1, a0 + 360)}{encima(cosas)}{s > 2 && [0.35, 0.6, 0.85].map((q, n) => { const a = ((a1 - 90) * Math.PI) / 180, x = R * q * Math.cos(a), y = R * q * Math.sin(a); return <L key={n} d={`M${x} ${y}Q${x + dx * 0.4} ${y + dy * 0.4 + 14} ${x + dx} ${y + dy}`} m="queso" w={9 * (1 - s / 130)} />; })}
      <g transform={`translate(${dx} ${dy}) scale(${1 + s * 0.0014})`}><Sombra d={sector(6, 12, R + 14, a0, a1)} o={s > 2 ? 0.3 : 0} />{grados(a0, a1)}{encima([[58, -86, 'p'], [38, -40, 'p'], [88, -42, 'h'], [62, -52, 'o']])}</g><Luz d={arco(0, 0, R + 7, -70, -14)} o={0} /></g>
    <Onda r={190} g={g} /><Vapor y={-70} g={g - 0.2} alto={100} ancho={110} n={3} o={0.6} /></g>;
};

const CopaD: React.FC<{ m?: string; q?: number; o?: number }> = ({ m = 'vino', q = 0.55, o = 1 }) => (
  <g opacity={o}><F d="M-6 58H6L9 132H-9Z" m="vidrio" b="h" fino o={0.85} /><F d={elp(0, 136, 44, 9)} m="vidrio" b="d" fino o={0.9} /><F d="M-52-70C-60 6-40 60 0 62C40 60 60 6 52-70Z" m="vidrio" b="h" o={0.62} /><F d={`M${-55 + 8 * q} ${-58 + 70 * (1 - q)}C-52 26-34 54 0 56C34 54 52 26 ${55 - 8 * q} ${-58 + 70 * (1 - q)}Z`} m={m} b="v" fino /><F d={elp(0, -58 + 70 * (1 - q), 54 - 7 * q, 9)} m={m} b="l" fino /><F d={elp(0, -70, 52, 9)} m="vidrio" b="l" o={0.35} fino /><Luz d="M-40-52C-44-6-36 26-22 40C-28 16-30-16-28-52Z" o={0.7} /></g>
);
export const Brindis: Obj = ({ g }) => {
  const e = sale((g + 0.4) / 0.4), r = g < 0 ? 0 : 9 * tiembla(g, 15, 5), ab = 118 * (1 - e * e) - 0, sep = 56 + ab + 7 * tr(g, 0.05, 0.4);
  return <g><Suelo rx={140} q={e} /><g transform={`translate(${-sep} 10) rotate(${13 * e - r - 4 * tr(g, 0.05, 0.4)} 0 136)`} opacity={clamp(e * 2)}><CopaD /></g><g transform={`translate(${sep} 10) rotate(${-13 * e + r + 4 * tr(g, 0.05, 0.4)} 0 136)`} opacity={clamp(e * 2)}><CopaD /></g>
    {g > 0 && Array.from({ length: 11 }, (_, k) => { const a = (-150 + k * 12) * (Math.PI / 180), v = 130 + (k * 37) % 90, x = Math.cos(a) * v * g, y = -58 + Math.sin(a) * v * 1.5 * g + 420 * g * g; return g < 0.75 && <F key={k} d={elp(x, y, 7 - (k % 3), 8 - (k % 3))} m="vino" b="r" sin o={1 - clamp((g - 0.5) / 0.25)} />; })}
    <Chispas y={-66} r={104} g={g} n={11} desde={-80} hasta={80} d={0.55} w={9} /><Destello x={0} y={-74} r={62} g={g} d={0.5} /><Destello x={-84} y={-30} r={26} g={g - 0.5} /></g>;
};

const Receta: Obj = ({ g, v }) => {
  const e = muelle(g + 0.3, 11, 9), filas = v.items?.length ? v.items.slice(0, 4) : ['', '', '', ''], h = (n: number) => tr(g, 0.18 + n * 0.2, 0.16);
  const ico = [<><F d={elp(0, 2, 17, 15)} m="tomate" b="r" fino /><F d="M-9-12L0-8L9-12L4-3H-4Z" m="hoja" b="m" fino /></>, <><F d="M-17 10L14-14C20-8 20 4 17 10Z" m="queso" b="v" fino /><F d={elp(4, 2, 3)} m="naranja" b="m" sin /><F d={elp(12, -3, 2.500)} m="naranja" b="m" sin /></>,
    <><F d="M-16 4C-10-14 10-14 16 4C6 14-8 14-16 4Z" m="hoja" b="d" fino /><L d="M-12 4C-2 2 6-2 12-4" m="hoja" b="s" w={2.500} /></>, <><F d="M-8-14C6-16 18 0 12 10C6 18-14 14-14 0C-14-8-12-12-8-14Z" m="crema" b="r" fino /></>];
  return <g transform={`translate(0 ${60 * (1 - e)}) rotate(${-3 + 8 * (1 - e)})`} opacity={clamp((g + 0.32) / 0.1)}><Suelo rx={108} y={164} /><F d={rr(-112, -138, 224, 296, 16)} m="madera" b="d" /><F d={rr(-97, -116, 194, 262, 8)} m="papel" b="d" /><F d={rr(-42, -152, 84, 30, 9)} m="acero" b="v" />
    <g transform="translate(-60 -78) scale(.62)"><F d="M-34 34V4C-60 0-58-38-28-34C-22-60 22-60 28-34C58-38 60 0 34 4V34Z" m="a" b="v" /><F d={rr(-34, 24, 68, 16, 3)} m="a" b="s" fino /></g><Letrero x={26} y={-78} px={30} max={112}>{v.texto || ''}</Letrero>{!v.texto && <L d="M-16-86H76M-16-66H44" m="gris" w={9} />}<L d="M-82-44H82" m="claro" b="s" w={3} />
    {filas.map((t, n) => <g key={n} transform={`translate(0 ${-12 + n * 42})`}><g transform={`translate(-70 0) scale(${muelle(g + 0.02 - n * 0.05, 14, 9)})`}>{ico[n % 4]}</g>{t ? <Letrero x={-42} px={22} max={98} ancla="start" fina>{t}</Letrero> : <L d={`M-40 0H${n % 2 ? 20 : 38}`} m="gris" b="l" w={9} />}
      <F d={rr(58, -14, 28, 28, 7)} m={h(n) > 0.3 ? 'a' : 'claro'} b={h(n) > 0.3 ? 'd' : 'm'} fino />{h(n) > 0.1 && <Visto x={72} y={0} s={30} q={h(n)} m={'tinta'} />}</g>)}</g>;
};

const Cuchillo: Obj = ({ g }) => {
  const paso = 0.2, n = g < 0 ? 0 : Math.min(5, Math.floor(g / paso) + 1), f = g < 0 ? 0 : g / paso - Math.floor(g / paso), alza = g < 0 ? 92 * Math.pow(clamp(-g / 0.34), 0.7) : n >= 5 ? 74 * sale((g - 4 * paso) / 0.4) : 52 * Math.sin(Math.PI * f), x0 = 86 - (n < 5 ? io(f) : 0) * 0;
  const corte = 78 - Math.min(n, 5) * 34, e = sale((g + 0.42) / 0.26), tb = 3 * golpe(g % paso, 18) * (n < 5 && g > 0 ? 1 : 0);
  return <g><Suelo rx={170} y={156} q={e} /><g transform={`translate(0 ${tb + 60 * (1 - e)})`} opacity={clamp(e * 2)}><F d="M-172 102L-146 74H152L178 102V128C178 136 172 140 164 140H-158C-166 140-172 136-172 128Z" m="madera" b="v" /><F d="M-172 102L-146 74H152L178 102Z" m="madera" b="l" fino /><L d="M-140 88H40M-60 96H150" m="roble" w={3} o={0.4} />
      <Sombra d={elp((corte - 150) / 2, 98, (corte + 150) / 2, 7)} o={0.22} />{corte > -120 && <><F d={`M${corte} 42C${corte + 14} 44 ${corte + 14} 94 ${corte} 96H-108C-140 94-152 80-152 69C-152 58-140 44-108 42Z`} m="naranja" b="v" /><F d={elp(corte, 69, 12, 27)} m="amarillo" b="r" fino /><F d={elp(corte, 69, 5, 12)} m="naranja" b="m" sin /><Luz d={rr(-126, 49, corte + 112, 7, 4)} o={0.45} /></>}
      <F d="M-146 70C-176 60-182 46-196 34C-176 38-168 44-160 54C-166 36-164 26-168 12C-152 26-150 40-146 56Z" m="hoja" b="v" />
      {Array.from({ length: Math.min(n, 5) }, (_, k) => { const t = g - k * paso, q = muelle(t * 1.4, 10, 8), x = 78 - k * 34 + (46 - k * 3) * q + 30 * (5 - k) * 0.12; return <g key={k} transform={`translate(${mezcla(78 - k * 34, 158 - k * 27, q)} ${74 + 20 * q}) rotate(${76 * q}) scale(1 1)`}><F d={elp(0, 0, 11, 27)} m="naranja" b="h" /><F d={elp(-3, 0, 9, 23)} m="amarillo" b="r" fino /><F d={elp(-3, 0, 4, 10)} m="naranja" b="m" sin />{x < -999 && null}</g>; })}</g>
    <g transform={`translate(${corte + (n >= 5 ? 46 * sale((g - 0.8) / 0.4) : 5)} ${100 - alza * 0.35 + tb}) rotate(${-24 - alza * 0.34})`} opacity={clamp((g + 0.36) / 0.1)}><F d="M-34 2C-8-34 30-58 74-60H128V-14C84-12 30-10-34 2Z" m="metal" b="v" /><Luz d="M4-28C32-46 62-52 122-52V-44C70-44 34-36 4-28Z" o={0.75} /><F d={rr(124, -64, 16, 54, 4)} m="acero" b="v" /><F d="M138-60H206C216-60 218-32 206-32H172C160-32 154-22 138-22Z" m="noche" b="v" />{[154, 174, 194].map(x => <F key={x} d={elp(x, -46, 4)} m="metal" b="l" sin />)}</g>
    {n < 5 && g > 0 && <Chispas x={corte + 34} y={40} r={46} g={f * paso} n={6} desde={-60} hasta={60} d={0.16} w={5} />}</g>;
};

export const Cafe: Obj = ({ g }) => {
  const e = caida(g, 170, 0.25, 0.08), q = tr(g, 0.08, 0.6), y = 46 - 48 * q, br = tiembla(g, 20, 7);
  return <g><Suelo rx={140} /><g transform={`translate(0 ${e})`} opacity={g > -0.25 ? 1 : 0}><F d={elp(-8, 132, 142, 21)} m="a" b="s" /><F d={elp(-8, 126, 142, 21)} m="a" b="d" /><F d={elp(-8, 124, 86, 11)} m="a" b="s" fino />
      <g transform={`translate(0 128) scale(${1 + 0.05 * br} ${1 - 0.08 * br}) translate(0 -128)`}><path d="M92 16C140 4 152 76 78 88" fill="none" /><L d="M94 18C140 6 148 70 80 84" m="blanco" w={20} /><F d="M-112-14H98C98 74 62 128 24 128H-38C-76 128-112 74-112-14Z" m="blanco" b="c" /><F d={elp(-7, -14, 105, 26)} m="blanco" b="l" />
        <F d={elp(-7, -12, 94, 21)} m="claro" b="s" fino />{q > 0.05 && <F d={elp(-7, -10 + 5 * (1 - q), 60 + 32 * q, 9 + 11 * q)} m="cafe" b="r" fino />}{q > 0.9 && <g transform={`translate(-7 -8) scale(${0.62 * muelle(g - 0.62, 12, 8)} ${0.2 * muelle(g - 0.62, 12, 8)})`}><F d="M0 62C-74 14-92-20-78-48C-62-80-20-78 0-42C20-78 62-80 78-48C92-20 74 14 0 62Z" m="crema" b="m" sin /></g>}
        <Luz d="M-92 12C-88 60-66 98-46 112C-62 82-72 50-74 12Z" o={0.75} /></g></g>
    {q > 0 && q < 1 && <L d={`M-7-190V${y - 56 + 40}`} m="cafe" w={13 + 2 * Math.sin(g * 40)} />}<Vapor x={-6} y={-26} g={g - 0.4} alto={126} ancho={90} n={3} o={0.85} />
    {[0, 1, 2].map(k => { const p = caida(g - 0.2 - k * 0.08, 200, 0.22, 0.2); return g > 0 && <g key={k} transform={`translate(${-128 + k * 122 + (k === 1 ? 120 : 0)} ${142 + p - (k === 1 ? 4 : 0)}) rotate(${k * 50 + 20})`}><F d={elp(0, 0, 17, 11)} m="cafe" b="r" /><L d="M-14 0C-5-5 5 5 14 0" m="tinta" w={3} /></g>; })}</g>;
};

const Olla: Obj = ({ g }) => {
  const e = caida(g, 180, 0.26, 0.06), hierve = clamp((g - 0.25) / 0.3), tapa = hierve * (6 + 7 * Math.abs(Math.sin(g * 13))), gir = hierve * 4 * Math.sin(g * 17);
  return <g><Suelo rx={140} /><Fuego y={154} w={180} h={50} g={g} n={6} q={clamp((g + 0.05) / 0.2)} /><g transform={`translate(0 ${e - 22})`} opacity={g > -0.26 ? 1 : 0}><F d={rr(-162, 26, 44, 20, 9)} m="acero" b="v" /><F d={rr(118, 26, 44, 20, 9)} m="acero" b="v" /><F d="M-126-8H126V96C126 118 108 132 88 132H-88C-108 132-126 118-126 96Z" m="a" b="c" /><Luz d="M-108 8H-84V96C-84 108-90 116-96 116C-104 112-108 104-108 94Z" o={0.5} />
      {hierve > 0 && [-70, -28, 20, 66].map((x, k) => { const q = (g * 1.3 + k * 0.27) % 1; return <F key={x} d={elp(x, -14 - 16 * q, 13 * Math.sin(Math.PI * q) + 2)} m="crema" b="r" fino />; })}
      <g transform={`translate(0 ${-tapa}) rotate(${gir})`}><F d="M-132-8C-128-52-70-68 0-68C70-68 128-52 132-8Z" m="metal" b="c" /><Luz d="M-104-16C-96-44-58-56-24-58C-60-46-78-32-84-14Z" o={0.7} /><F d={rr(-140, -14, 280, 13, 6)} m="metal" b="v" /><F d={rr(-20, -92, 40, 26, 10)} m="noche" b="v" /></g></g><Vapor y={-86} g={g - 0.3} alto={104} ancho={200} n={5} o={0.75} /><Polvo g={g} r={120} /></g>;
};

const Mesa: Obj = ({ g, v }) => {
  const e = caida(g, 160, 0.26, 0.06), sil = (l: number) => sale((g + 0.1) / 0.3) * l, c = tr(g, 0.25, 0.2, sale), ll = 1 + 0.14 * Math.sin(g * 21);
  return <g><Suelo rx={176} q={clamp((g + 0.3) / 0.2)} />{[-1, 1].map(l => <g key={l} transform={`translate(${l * 132 - sil(l) * 0 + l * 60 * (1 - sale((g + 0.1) / 0.35))} 0)`} opacity={clamp((g + 0.12) / 0.12)}><F d={rr(l > 0 ? 22 : -36, -54, 14, 204, 6)} m="roble" b="h" /><F d={rr(-36, 58, 72, 17, 8)} m="a" b="v" /><F d={rr(l > 0 ? -34 : 22, 72, 12, 78, 4)} m="roble" b="h" /><F d={rr(l > 0 ? 14 : -26, -50, 14, 74, 7)} m="a" b="h" fino /></g>)}
    <g transform={`translate(0 ${e})`} opacity={g > -0.26 ? 1 : 0}><F d="M-12 34H12L18 140H-18Z" m="roble" b="h" /><F d={elp(0, 144, 58, 11)} m="roble" b="v" /><F d="M-128 22C-128 52-116 74-120 92C-96 84-84 98-60 92C-36 86-22 100 0 94C22 100 36 86 60 92C84 98 96 84 120 92C116 74 128 52 128 22Z" m="blanco" b="v" /><F d={elp(0, 20, 128, 25)} m="blanco" b="l" />
      {[-72, 72].map(x => <g key={x}><F d={elp(x, 20, 38, 9)} m="claro" b="s" fino /><F d={elp(x, 18, 38, 9)} m="blanco" b="d" fino /><g transform={`translate(${x + (x < 0 ? 52 : -52)} -20) scale(.3)`}><CopaD /></g></g>)}
      <F d={rr(-7, -48, 14, 62, 4)} m="crema" b="h" fino /><F d={elp(0, 16, 21, 6)} m="oro" b="d" fino />{c > 0 && <g transform={`translate(0 -50) scale(${c} ${c * ll})`}><circle r={44} cy={-16} fill="#ffd97a" opacity={0.22} /><F d="M0 0C-15-10-10-26 0-42C10-26 15-10 0 0Z" m="naranja" b="v" fino /><F d="M0-3C-6-9-4-16 0-24C4-16 6-9 0-3Z" m="amarillo" b="l" sin /></g>}</g>
    {v.texto && <g transform={`translate(0 ${-128 + caida(g - 0.42, 120, 0.2, 0.1)})`} opacity={clamp((g - 0.22) / 0.1)}><F d={rr(-104, -28, 208, 56, 12)} m="a" b="v" /><Letrero px={34} max={184} m="tinta">{v.texto}</Letrero></g>}</g>;
};

export const COMIDA: Record<string, Obj> = { plato: Plato, sarten: Sarten, hamburguesa: Hamburguesa, pizza: Pizza, brindis: Brindis, receta: Receta, cuchillo: Cuchillo, cafe: Cafe, olla: Olla, mesa: Mesa };

