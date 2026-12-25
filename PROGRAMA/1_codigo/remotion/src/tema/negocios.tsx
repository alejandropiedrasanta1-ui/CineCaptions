// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/negocios.tsx — «Motions del tema» · negocios y ventas, dinero y finanzas.
import { arco, Bola, caida, Caja, Chispas, clamp, Destello, elp, estrella, F, golpe, io, L, Letrero, Luz, mezcla, muelle, Obj, Onda, Persona, pol, Polvo, rr, sale, sobre, Sombra, Suelo, tiembla, tr } from './base';

/** Una moneda de pie con su símbolo; `giro` = medias vueltas. */
export const Moneda: React.FC<{ x: number; y: number; r: number; giro?: number; s?: string; o?: number }> = ({ x, y, r, giro = 0, s = '$', o = 1 }) => {
  const a = Math.max(0.08, Math.abs(Math.cos(giro * Math.PI)));
  return <g transform={`translate(${x} ${y})`} opacity={o}><g transform={`scale(${a} 1)`}><F d={elp(4 / a, 0, r)} m="bronce" b="v" /><F d={elp(0, 0, r)} m="oro" b="d" /><F d={elp(0, 0, r * 0.76)} m="oro" b="v" fino /><Letrero px={r * 1.05} m="bronce" b="s" y={r * 0.04}>{s}</Letrero><Luz d={`M${-r * 0.72} ${-r * 0.2}C${-r * 0.6} ${-r * 0.74} ${-r * 0.1} ${-r * 0.88} ${r * 0.2} ${-r * 0.82}C${-r * 0.2} ${-r * 0.66} ${-r * 0.5} ${-r * 0.4} ${-r * 0.56} ${-r * 0.1}Z`} o={0.6} /></g></g>;
};
/** Una moneda acostada, para pilas. (x, y) = centro de su cara de arriba. */
export const Tumbada: React.FC<{ x: number; y: number; rx: number; h?: number; o?: number }> = ({ x, y, rx, h = 17, o = 1 }) => (
  <g opacity={o}><F d={`M${x - rx} ${y}V${y + h}A${rx} ${rx * 0.27} 0 0 0 ${x + rx} ${y + h}V${y}Z`} m="oro" b="c" />{[-0.7, -0.42, -0.12, 0.2, 0.5, 0.78].map(q => <L key={q} d={`M${x + rx * q} ${y + rx * 0.27 * Math.sqrt(1 - q * q) + 3}v${h - 5}`} m="bronce" w={2.5} o={0.6} />)}
    <F d={elp(x, y, rx, rx * 0.27)} m="oro" b="l" /><F d={elp(x, y, rx * 0.72, rx * 0.19)} m="oro" b="v" fino /></g>
);
export const Billete: React.FC<{ w?: number; s?: string }> = ({ w = 150, s = '$' }) => { const h = w * 0.48; return <g><F d={rr(-w / 2, -h / 2, w, h, 6)} m="billete" b="d" /><F d={rr(-w / 2 + 8, -h / 2 + 8, w - 16, h - 16, 3)} m="billete" b="l" fino /><F d={elp(0, 0, h * 0.3)} m="billete" b="v" fino /><Letrero px={h * 0.42} m="blanco">{s}</Letrero>{[-1, 1].map(l => <F key={l} d={elp(l * w * 0.34, 0, h * 0.09)} m="billete" b="s" sin />)}</g>; };

const Tienda: Obj = ({ g, v }) => {
  const e = caida(g + 0.3, 130, 0.2, 0.05), toldo = clamp(muelle(g + 0.06, 13, 8), 0, 1.1), luz = tr(g, 0.16, 0.12), gira = tr(g, 0.42, 0.3), n = 8, w = 292 / n;
  return <g><Suelo rx={168} q={clamp((g + 0.5) / 0.2)} />{g > -0.5 && <g transform={`translate(0 ${e})`}><F d={rr(-140, -104, 280, 254, 4)} m="pared" b="v" /><F d={rr(-150, -118, 300, 18, 4)} m="piedra" b="v" /><F d={rr(-150, 140, 300, 12, 3)} m="piedra" b="s" />
      <F d={rr(-122, -14, 138, 122, 4)} m="roble" b="v" /><F d={rr(-114, -6, 122, 106, 2)} m="vidrio" b="d" fino /><F d={rr(-114, -6, 122, 106, 2)} m="luz" b="v" o={luz} fino />
      <F d={rr(-114, 58, 122, 8, 1)} m="roble" b="m" fino />{[[-96, 58, 'a'], [-62, 58, 'azul'], [-26, 58, 'rosa']].map(([x, y, m], k) => <g key={k} transform={`translate(${x} ${y}) scale(${muelle(g - 0.2 - k * 0.07)})`}><F d={k === 1 ? 'M-13 0V-34H13V0Z' : 'M-15 0L-10-26H12L17 0Z'} m={String(m)} b="v" fino /><L d="M-6-26C-6-40 8-40 8-26" m={String(m)} b="s" w={3} /></g>)}
      <Luz d={pol([[-110, 66], [-52, -4], [-30, -4], [-106, 92]])} o={0.3} /><F d={rr(36, -14, 84, 164, 4)} m="roble" b="h" /><F d={rr(46, -4, 64, 96, 2)} m="vidrio" b="d" fino /><F d={rr(46, -4, 64, 96, 2)} m="luz" b="v" o={luz * 0.8} fino /><F d={rr(50, 104, 56, 34, 2)} m="roble" b="s" fino /><F d={elp(106, 98, 5)} m="oro" b="l" fino />
      <g transform={`translate(78 34) rotate(${8 * tiembla(g - 0.6, 14, 4)} 0 -26) scale(${Math.max(0.06, Math.abs(Math.cos(gira * Math.PI)))} 1)`}><L d="M-18-14L0-28L18-14" m="tinta" w={3} /><F d={rr(-29, -15, 58, 30, 5)} m={gira > 0.5 ? 'a' : 'gris'} b="v" />{gira > 0.5 && <Letrero px={15} max={50} m="sobre">{v.texto || ''}</Letrero>}{gira > 0.5 && !v.texto && <L d="M-9 1L-2 7L11-6" m="sobre" w={5} />}</g>
      <F d={rr(-96, -168, 192, 46, 8)} m="a" b="d" />{v.texto2 ? <Letrero y={-145} px={30} max={174} m="sobre">{v.texto2}</Letrero> : <F d={estrella(0, -144, 16)} m="sobre" b="m" sin />}
      <Sombra d={rr(-140, -78, 280, 62 * toldo, 0)} o={0.18} />{Array.from({ length: n }, (_, k) => { const x = -146 + k * w, h = 58 * toldo; return <F key={k} d={`M${x + 4} -100H${x + w + (k === n - 1 ? -4 : 0)}L${x + w} ${-100 + h}A${w / 2} ${w * 0.42 * Math.min(1, toldo)} 0 0 1 ${x} ${-100 + h}Z`} m={k % 2 ? 'blanco' : 'a'} b="v" />; })}</g>}
    <Chispas y={-60} r={190} g={g - 0.02} n={10} desde={-90} hasta={90} /></g>;
};

const Grafico: Obj = ({ g, k, v }) => {
  const hs = [0.56, 0.42, 0.2, 0.4, 0.66, 1], w = 40, paso = 54, x0 = -152, H = 232, q = clamp((g + 0.12) / 0.95) * (0.35 + 0.65 * k) * 5, pt = (j: number): [number, number] => [x0 + j * paso + w / 2, 128 - H * hs[j] - 22], i = Math.min(4, Math.floor(q)), f = io(q - i), a = pt(i), b = pt(Math.min(5, i + 1)), p: [number, number] = [mezcla(a[0], b[0], f), mezcla(a[1], b[1], f)];
  const baja = [pt(0), ...(q >= 1 ? [pt(1)] : []), ...(q >= 2 ? [pt(2)] : [p])], sube = q > 2 ? [pt(2), ...(q >= 3 ? [pt(3)] : []), ...(q >= 4 ? [pt(4)] : []), ...(q >= 5 ? [pt(5)] : [p])] : [], ang = (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI, fin = g - 0.83;
  return <g><Suelo rx={176} /><F d={rr(-172, 126, 346, 24, 8)} m="noche" b="v" />{hs.map((h, j) => { const al = Math.max(2, H * h * clamp(muelle(g + 0.3 - j * 0.05, 11, 8), 0, 1.08)); return <Caja key={j} x={x0 + j * paso} y={126 - al} w={w} h={al} f={10} m={j === 5 ? 'a' : j < 3 && q < 3 ? 'gris' : 'metal'} />; })}
    <Sombra d={pol([...baja, ...baja.slice().reverse().map(([x, y]) => [x, y + 10] as [number, number])])} o={0.3} /><L d={pol(baja, false)} m="rojo" w={13} />{sube.length > 1 && <L d={pol(sube, false)} m="a" w={14} />}
    <g transform={`translate(${p[0]} ${p[1]}) rotate(${ang}) scale(${1 + 0.22 * golpe(fin, 7)})`}><F d="M-14-26L28 0L-14 26L-5 0Z" m={q > 2 ? 'a' : 'rojo'} b="v" /></g>
    {v.num && <g transform={`translate(-52 -142) scale(${muelle(fin + 0.08, 13, 8)})`}><F d={rr(-100, -34, 200, 68, 14)} m="papel" b="v" /><Letrero px={46} max={180}>{v.num}</Letrero></g>}<Chispas x={p[0]} y={p[1]} r={70} g={fin} n={9} /></g>;
};

const Diana: Obj = ({ g }) => {
  const e = muelle(g + 0.4, 11, 8), vib = 7 * tiembla(g, 34, 6), f = g < 0 ? clamp(-g / 0.16) : 0, an = -28;
  return <g><Suelo rx={110} q={clamp(e)} /><g transform={`translate(0 150) scale(${e}) translate(0 -150)`}><L d="M-46 40L-84 148M46 40L84 148M0 60V142" m="roble" w={14} /><g transform={`rotate(${vib * 0.5}) translate(0 -26)`}><F d={elp(9, 6, 126)} m="roble" b="s" />{[[126, 'blanco'], [98, 'rojo'], [70, 'blanco'], [43, 'rojo'], [18, 'amarillo']].map(([r, m], k) => <F key={k} d={elp(0, 0, Number(r))} m={String(m)} b="d" fino={k > 0} />)}<Luz d="M-104-30C-92-84-40-112 8-112C-36-96-74-66-86-18Z" o={0.45} /></g></g>
    {g > -0.16 && <g transform={`translate(${4 + 330 * f} ${-26 - 176 * f}) rotate(${an + vib * 1.6})`}><Sombra d={rr(4, 10, 150, 7, 3)} o={g > 0 ? 0.25 : 0} /><F d={rr(0, -4.5, 158, 9, 4)} m="madera" b="v" /><F d="M118-4L140-26H180L160-4Z" m="a" b="v" /><F d="M118 4L140 26H180L160 4Z" m="a" b="s" />{g < 0 && <F d="M-24 0L6-12V12Z" m="acero" b="v" />}</g>}
    <Onda y={-26} r={170} g={g} m="amarillo" /><Chispas y={-26} r={84} g={g} n={12} d={0.4} /></g>;
};

const Cohete: Obj = ({ g }) => {
  const v = g < -0.02 ? 0 : g, y = 34 - 74 * sale(v / 0.9) + 5 * Math.sin(v * 5) * clamp(v * 2), t = g < 0 ? 2.4 * Math.sin(g * 90) : 1.1 * Math.sin(g * 70) * (1 - clamp(v)), llama = clamp((g + 0.3) / 0.25) * (0.86 + 0.14 * Math.sin(g * 47)), e = sale((g + 0.44) / 0.2), h = 34 + 66 * clamp(v / 0.3);
  return <g transform="rotate(11)"><g opacity={0.95}>{Array.from({ length: 13 }, (_, k) => { const q = (g * 1.3 + k / 13 + 4) % 1, l = k % 2 ? 1 : -1; return g > -0.24 && <F key={k} d={elp(l * (10 + 92 * sale(q) * (0.4 + (k % 4) * 0.2)), 142 + 14 * q, 10 + 25 * q)} m="claro" b="r" o={(1 - q) * clamp((g + 0.24) * 5)} sin />; })}</g>
    <g transform={`translate(${t} ${y})`} opacity={clamp(e * 2)}><F d={`M-25 78C-34 ${78 + h * 0.6} -10 ${78 + h * llama} 0 ${78 + h * 1.25 * llama}C10 ${78 + h * llama} 34 ${78 + h * 0.6} 25 78Z`} m="naranja" b="v" fino /><F d={`M-13 78C-17 ${78 + h * 0.4} -5 ${78 + h * 0.6 * llama} 0 ${78 + h * 0.78 * llama}C5 ${78 + h * 0.6 * llama} 17 ${78 + h * 0.4} 13 78Z`} m="amarillo" b="l" sin />
      <F d="M-44 14C-84 34-88 70-80 100C-68 82-52 76-34 76Z" m="a" b="v" /><F d="M44 14C84 34 88 70 80 100C68 82 52 76 34 76Z" m="a" b="s" /><F d={rr(-28, 66, 56, 18, 5)} m="acero" b="c" /><F d="M0-178C44-138 60-76 52-6C50 26 42 52 34 72H-34C-42 52-50 26-52-6C-60-76-44-138 0-178Z" m="blanco" b="c" /><F d="M0-178C24-156 40-128 48-96H-48C-40-128-24-156 0-178Z" m="a" b="c" />
      <F d={elp(0, -42, 29)} m="acero" b="d" /><F d={elp(0, -42, 20)} m="vidrio" b="r" fino /><Luz d={elp(-7, -50, 7, 5)} o={0.85} /><L d="M-49 24H49" m="a" w={8} punta="butt" /><F d="M-8 34C-8 26 8 26 8 34V96C8 104-8 104-8 96Z" m="a" b="v" /><Luz d="M-34-60C-38-20-36 24-26 58C-22 20-24-30-22-76Z" o={0.5} /></g><Onda y={148} r={150} g={g} plana /></g>;
};

const Paquete: Obj = ({ g }) => {
  const e = caida(g, 160, 0.26, 0.08), br = tiembla(g, 20, 7), ab = clamp(muelle(g - 0.26, 9, 6), 0, 1.15), sal = muelle(g - 0.36, 8, 6), F0 = 44;
  return <g><Suelo rx={150} /><g transform={`translate(0 ${e}) translate(0 150) scale(${1 + 0.05 * br} ${1 - 0.07 * br}) translate(0 -150)`} opacity={g > -0.26 ? 1 : 0}>
      {ab > 0.02 && <><F d={pol([[-112, 18], [-112 + F0, -9], [-112 + F0 - 46 * ab, -9 - 30 * ab], [-112 - 58 * ab, 18 - 26 * ab]])} m="carton" b="s" /><F d={pol([[-112, 18], [-68, -9], [142, -9], [98, 18]])} m="roble" b="s" /></>}
      {sal > 0 && <g transform={`translate(8 ${22 - 104 * sal + 6 * Math.sin(g * 3)}) rotate(${-8 + 8 * Math.sin(g * 1.8)}) scale(${0.5 + 0.5 * clamp(sal)})`}><F d="M-46 52L-38-34H40L48 52Z" m="a" b="d" /><Sombra d="M-46 52L-44 30H46L48 52Z" o={0.2} /><L d="M-18-30C-20-72 22-72 20-30" m="tinta" w={6} /><F d={estrella(1, 14, 22)} m="blanco" b="l" fino /></g>}
      <F d={rr(-112, 18, 210, 132, 3)} m="carton" b="v" /><F d={pol([[98, 18], [142, -9], [142, 123], [98, 150]])} m="carton" b="s" /><F d={rr(-26, 18, 38, 132, 0)} m="carton" b="l" fino /><F d={rr(-96, 98, 58, 38, 3)} m="papel" b="v" fino /><L d="M-88 108H-50M-88 118H-60M-88 127H-54" m="tinta" w={4} /><L d="M58 132V104M46 114L58 102L70 114" m="roble" b="s" w={6} />
      {ab < 0.02 && <><F d={pol([[-112, 18], [-68, -9], [142, -9], [98, 18]])} m="carton" b="l" /><F d={pol([[-26, 18], [18, -9], [56, -9], [12, 18]])} m="carton" b="m" fino /></>}
      {ab > 0.02 && <><F d={pol([[98, 18], [142, -9], [142 + 50 * ab, -9 + 8 * ab], [98 + 56 * ab, 18 + 14 * ab]])} m="carton" b="m" /><F d={pol([[-112, 18], [98, 18], [106, 18 + 50 * ab], [-122, 18 + 50 * ab]])} m="carton" b="l" /></>}</g>
    <Polvo g={g} r={120} /><Chispas x={8} y={-80} r={120} g={g - 0.5} n={12} /><Destello x={76} y={-124} r={34} g={g - 0.62} /></g>;
};

const Trato: Obj = ({ g }) => {
  const e = sale((g + 0.36) / 0.36), sep = 118 * (1 - e * e), sac = g > 0 ? 13 * Math.exp(-2.4 * g) * Math.sin(g * 15) : 0;
  return <g transform={`translate(0 ${sac})`}><g transform={`translate(${-sep} 0) rotate(8)`} opacity={clamp(e * 2)}><F d="M-196-46L-72-38V46L-196 60Z" m="tela" b="v" /><F d={rr(-80, -44, 24, 94, 6)} m="blanco" b="h" /><F d="M-58-34C-30-44 18-40 44-20C52-8 50 24 36 34C6 46-34 46-58 40Z" m="piel" b="v" /></g>
    <g transform={`translate(${sep} 0) rotate(-8)`} opacity={clamp(e * 2)}><F d="M196-46L72-38V46L196 60Z" m="a" b="v" /><F d={rr(56, -44, 24, 94, 6)} m="blanco" b="h" /><F d="M-6-40C20-46 52-36 66-30L74 34C50 46 10 50-10 40C-30 30-34-20-6-40Z" m="piel" b="v" />
      {[0, 1, 2, 3].map(k => <F key={k} d={rr(-52 + k * 4, -21 + k * 17, 58 - k * 3, 17, 8)} m="piel" b="v" fino />)}<F d="M10-42C-8-58-34-58-46-46C-52-34-36-28-24-32C-10-34 6-28 18-22Z" m="piel" b="l" /></g>
    <Chispas y={-20} r={150} g={g} n={13} desde={-78} hasta={78} d={0.5} w={9} /><Onda r={170} g={g} /><Destello x={0} y={-104} r={46} g={g - 0.3} m="amarillo" /></g>;
};

const Equipo: Obj = ({ g, k }) => {
  const p = (n: number) => muelle(g + 0.34 - n * 0.12, 12, 8), quienes: [number, number, number, string, string, boolean][] = [[-108, 82, 1.16, 'azul', 'pelo', false], [108, 82, 1.16, 'verde', 'noche', true], [0, 62, 1.56, 'a', 'roble', k > 0.5]], u = clamp((g - 0.12) / 0.3);
  return <g><Suelo rx={170} />{quienes.map(([x, y, s, ropa, pelo, largo], n) => { const q = p(n); return q > 0 && <g key={n} transform={`translate(${x} 150) scale(${clamp(q, 0, 1.1)}) translate(${-x} -150)`}><Persona x={x} y={y + 10} s={s} ropa={ropa} pelo={pelo} largo={largo} />{n === 2 && <F d={pol([[-9, 78], [9, 78], [13, 122], [0, 136], [-13, 122]])} m="sobre" b="v" fino />}</g>; })}
    {u > 0 && <><L d="M-108-42C-90-120-60-140 0-146" m="blanco" w={6} q={u} o={0.9} /><L d="M108-42C90-120 60-140 0-146" m="blanco" w={6} q={u} o={0.9} /></>}
    <g transform={`translate(0 -146) scale(${muelle(g - 0.36, 13, 8)})`}><Bola x={0} y={0} r={33} m="a" brillo={false} /><g transform="scale(.5)">{Array.from({ length: 8 }, (_, j) => <F key={j} d={rr(-7, -46, 14, 20, 3)} m="sobre" b="m" sin t={`rotate(${j * 45 + g * 60})`} />)}<F d={elp(0, 0, 33) + elp(0, 0, 14)} m="sobre" b="m" sin style={{ fillRule: 'evenodd' }} /></g></g><Chispas y={-146} r={68} g={g - 0.38} n={10} /></g>;
};

export const Embudo: Obj = ({ g, v }) => {
  const e = caida(g, 130, 0.24, 0.05), tipos = ['azul', 'rosa', 'verde', 'naranja', 'morado', 'azul', 'rosa', 'verde'], mon = Math.floor(clamp((g - 0.45) / 1.5) * 6);
  return <g><Suelo rx={96} />{tipos.map((m, k) => { const t = g + 0.1 - k * 0.15, y = -190 + 420 * t * t * 0.9, x = (-70 + ((k * 61) % 140)) * (1 - clamp((y + 150) / 130) * 0.6); return t > 0 && y < -66 && <g key={k} transform={`translate(${x} ${Math.max(y, -190)}) scale(.42)`} opacity={clamp(t * 7)}><Persona x={0} y={10} ropa={m} largo={k % 2 === 1} /></g>; })}
    <g transform={`translate(0 ${e}) rotate(${2 * tiembla(g, 22, 5)})`} opacity={g > -0.24 ? 1 : 0}><F d={elp(0, -86, 142, 26)} m="a" b="s" /><F d="M-142-86C-142-70 142-70 142-86L38 26V70L-38 70V26Z" m="a" b="c" /><F d="M-142-86A142 26 0 0 0 142-86L128-70C80-52-80-52-128-70Z" m="a" b="l" fino /><Luz d="M-112-58C-90-50-70-46-54-45L-24 24V62H-32V26Z" o={0.45} /><F d={rr(-46, 14, 92, 14, 6)} m="blanco" b="v" fino /></g>
    {Array.from({ length: Math.min(3, mon) }, (_, k) => <Tumbada key={k} x={0} y={136 - k * 16} rx={48} />)}{g > 0.45 && g < 1.8 && (() => { const q = ((g - 0.45) % 0.25) / 0.25; return <Moneda x={0} y={78 + 50 * q * q} r={19} giro={g * 5} s={v.moneda || '$'} />; })()}</g>;
};

/* ------------------------------------------------------------------------------------------------ dinero y finanzas */
const Monedas: Obj = ({ g, k, v }) => {
  const pilas: [number, number][] = [[-104, 3], [0, 6], [104, 10]], fin = g - 0.62;
  return <g><Suelo rx={174} />{pilas.map(([x, n0], p) => { const n = Math.max(1, Math.round(n0 * (0.25 + 0.75 * k))); return Array.from({ length: n }, (_, j) => { const t = g + 0.2 - p * 0.08 - j * 0.055, y = 134 - j * 20 + caida(t, 130, 0.16, j === n - 1 ? 0.1 : 0.02); return t > -0.16 && <Tumbada key={`${p}${j}`} x={x + ((j * 7) % 5) - 2} y={y} rx={47} h={18} o={clamp((t + 0.16) / 0.06)} />; }); })}
    <L d="M-128 40C-60 34-10-14 44-96" m="a" w={13} q={tr(g, 0.4, 0.4)} />{g > 0.74 && <F d="M-16-22L26 0L-16 22L-6 0Z" m="a" b="v" t={`translate(50 -106) rotate(-56) scale(${muelle(g - 0.74)})`} />}
    <g transform={`translate(-88 ${-56 + 5 * Math.sin(g * 3)}) scale(${muelle(fin, 12, 8)})`}><Moneda x={0} y={0} r={54} s={v.moneda || '$'} giro={g < 1.1 ? (g - 0.62) * 4.17 : 2} /></g><Destello x={-46} y={-100} r={36} g={g - 1.1} /></g>;
};

const Hucha: Obj = ({ g, v }) => {
  const c = caida(g, 118, 0.3, 0), e = muelle(g + 0.56, 11, 8), br = tiembla(g, 20, 6), t = g - 0.5, c2 = caida(t, 118, 0.3, 0);
  return <g><Suelo rx={140} q={clamp(e)} />{g < 0.02 && g > -0.3 && <Moneda x={-2} y={-104 + c} r={32} giro={g * 6} s={v.moneda || '$'} />}{t < 0.02 && t > -0.3 && <Moneda x={-2} y={-104 + c2} r={32} giro={t * 6} s={v.moneda || '$'} />}
    <g transform={`translate(0 150) scale(${e * (1 + 0.05 * br + 0.04 * tiembla(t, 20, 6))} ${e * (1 - 0.08 * br - 0.06 * tiembla(t, 20, 6))}) translate(0 -150)`}><F d={rr(-82, 106, 36, 44, 10)} m="rosa" b="s" /><F d={rr(46, 106, 36, 44, 10)} m="rosa" b="s" /><F d={rr(-60, 110, 36, 42, 10)} m="rosa" b="v" /><F d={rr(66, 110, 36, 42, 10)} m="rosa" b="v" /><L d="M-128 40C-152 34-158 14-146 6C-134 0-130 18-146 22" m="rosa" b="s" w={9} />
      <F d="M-136 36C-136-26-74-66 6-66C86-66 138-24 138 34C138 92 86 130 4 130C-80 130-136 92-136 36Z" m="rosa" b="r" /><F d="M46-56C52-88 78-98 96-92C96-70 90-54 78-42Z" m="rosa" b="v" /><F d="M62-58C66-76 78-84 88-82C86-68 82-58 76-50Z" m="labio" b="l" sin o={0.6} /><F d={elp(136, 42, 25, 31)} m="rosa" b="v" /><F d={elp(129, 40, 5, 8)} m="vino" b="s" sin /><F d={elp(145, 40, 5, 8)} m="vino" b="s" sin />
      <F d={elp(84, 2, 9, clamp(1 - golpe(g, 14)) * 10 + 1)} m="tinta" b="m" sin /><Luz d={elp(87, -2, 3)} o={0.9} /><F d={rr(-38, -68, 72, 9, 4)} m="tinta" b="m" sin /><Luz d="M-108 6C-98-32-52-50-16-52C-54-34-78-14-84 18Z" o={0.5} /></g>
    <Chispas x={-2} y={-74} r={78} g={g} n={8} desde={-80} hasta={80} /><Chispas x={-2} y={-74} r={78} g={t} n={8} desde={-80} hasta={80} /></g>;
};

const Billetes: Obj = ({ g, v }) => {
  const s = v.moneda || '$', ab = muelle(g + 0.08, 9, 7);
  return <g transform="translate(0 74)"><g transform={`translate(0 ${70 * (1 - sale((g + 0.3) / 0.3))})`} opacity={clamp((g + 0.3) / 0.12)}>{[-2, -1, 0, 1, 2].map(k => <g key={k} transform={`rotate(${k * 21 * ab}) translate(0 -92)`}><Sombra d={rr(-40, -78, 86, 162, 7)} o={0.2} /><g transform="rotate(-90)"><Billete w={168} s={s} /></g></g>)}</g>
    {Array.from({ length: 6 }, (_, k) => { const t = g - 0.18 - k * 0.09, q = clamp(t / 1.3), x = (k % 2 ? 1 : -1) * (40 + k * 21) * sale(q * 1.4), y = -60 - 176 * sale(q * 1.6) + 250 * q * q; return t > 0 && q < 1 && <g key={k} transform={`translate(${x} ${y}) rotate(${k * 40 + t * 140}) scale(.42 ${0.42 * Math.cos(t * 7 + k)})`} opacity={1 - clamp((q - 0.75) / 0.25)}><Billete s={s} /></g>; })}<Chispas y={-120} r={170} g={g} n={10} desde={-80} hasta={80} /></g>;
};

const Tarjeta: Obj = ({ g, v }) => {
  const e = caida(g + 0.2, 110, 0.2, 0.05), x = g < 0 ? 170 * Math.pow(clamp(-g / 0.3), 1.6) : 0, ok = g - 0.34;
  return <g><Suelo rx={104} x={-34} /><g transform={`translate(-34 ${e})`} opacity={clamp((g + 0.4) / 0.1)}><F d="M-78-60H78L92 126C94 142 84 152 70 152H-70C-84 152-94 142-92 126Z" m="noche" b="v" /><F d={rr(-66, -48, 132, 78, 8)} m="acero" b="s" /><F d={rr(-58, -40, 116, 62, 4)} m={ok > 0 ? 'billete' : 'vidrio'} b="d" fino />{ok > 0 ? <F d={elp(0, -9, 23 * muelle(ok))} m="blanco" b="l" sin /> : <L d="M-34-20H34M-34-4H14" m="tinta" w={7} o={0.6} />}
      {ok > 0 && <L d="M-11-9L-3 0L13-18" m="billete" b="s" w={7} q={tr(ok, 0.05, 0.16)} />}{[0, 1, 2, 3, 4, 5, 6, 7, 8].map(k => <F key={k} d={rr(-60 + (k % 3) * 44, 46 + Math.floor(k / 3) * 30, 34, 20, 6)} m={k === 8 ? 'a' : 'claro'} b="v" fino />)}</g>
    <g transform={`translate(${50 + x} ${-92 - x * 0.24}) rotate(${-17 + 3 * tiembla(g, 24, 7)})`} opacity={clamp((g + 0.32) / 0.1)}><Sombra d={rr(-92, -46, 190, 120, 14)} o={0.24} /><F d={rr(-96, -58, 190, 118, 14)} m="a" b="d" /><Luz d="M-96-44C-40-58 20-20 94-58V-44C30-6-40-40-96-26Z" o={0.22} /><F d={rr(-76, -22, 34, 26, 5)} m="oro" b="d" fino /><L d="M-76 22H-40M-28 22H8M20 22H56" m="sobre" w={7} /><L d="M-76 40H-16" m="sobre" w={5} o={0.7} /><F d={elp(58, -34, 13)} m="blanco" b="m" sin o={0.85} /><F d={elp(74, -34, 13)} m="blanco" b="m" sin o={0.5} /></g>
    {[0, 1, 2].map(k => { const q = clamp((g - k * 0.09) / 0.4); return q > 0 && q < 1 && <L key={k} d={arco(-34, -60, 34 + k * 22, -40, 40)} m="blanco" w={7} o={1 - q} t="translate(0 -8)" />; })}<Chispas x={-34} y={-8} r={110} g={ok} m="billete" n={12} />{v.num && ok > -0.1 && <g transform={`translate(-34 -150) scale(${muelle(ok + 0.05)})`}><F d={rr(-90, -28, 180, 56, 12)} m="papel" b="v" /><Letrero px={40} max={164}>{v.num}</Letrero></g>}</g>;
};

const CajaFuerte: Obj = ({ g, v }) => {
  const e = caida(g, 130, 0.26, 0.05), gira = tr(g, 0.08, 0.34) * 270, ab = tr(g, 0.42, 0.42) * 0.8, w = 176 * (1 - ab * 0.82), dy = 26 * ab;
  return <g><Suelo rx={158} /><g transform={`translate(0 ${e})`} opacity={g > -0.26 ? 1 : 0}><F d={rr(-112, 132, 34, 20, 4)} m="noche" b="v" /><F d={rr(68, 132, 34, 20, 4)} m="noche" b="v" /><Caja x={-126} y={-104} w={236} h={240} f={34} m="acero" /><F d={rr(-104, -82, 192, 196, 6)} m="noche" b="v" />
      {ab > 0 && <g><F d={rr(-104, 16, 192, 8, 0)} m="acero" b="s" fino />{[0, 1, 2, 3].map(k => <g key={k}>{Array.from({ length: 2 + (k * 5) % 4 }, (_, j) => <Tumbada key={j} x={-50 + k * 40} y={102 - j * 11} rx={22} h={9} />)}</g>)}{[0, 1, 2].map(k => <F key={k} d={pol([[-30 + k * 38, 14], [-24 + k * 38, -10], [4 + k * 38, -10], [10 + k * 38, 14]])} m="oro" b="d" fino />)}<g transform="translate(20 -40) scale(.5)"><Billete s={v.moneda || '$'} /></g></g>}
      <F d={pol([[-104, -82], [-104 + w + 16, -82 - dy], [-104 + w + 16, 114 + dy], [-104, 114]])} m="metal" b="h" />{ab < 0.6 && <g transform={`translate(${-104 + (w + 16) / 2} 16) scale(${1 - ab * 0.82} 1)`}><F d={elp(0, 0, 56)} m="acero" b="d" /><g transform={`rotate(${gira})`}>{[0, 60, 120].map(a => <L key={a} d="M-48 0H48" m="oro" w={10} t={`rotate(${a})`} />)}{[0, 60, 120, 180, 240, 300].map(a => <F key={a} d={elp(0, -48, 8)} m="oro" b="r" fino t={`rotate(${a})`} />)}</g><F d={elp(0, 0, 19)} m="a" b="r" /></g>}</g>
    <Polvo g={g} r={130} /><Chispas x={30} y={10} r={130} g={g - 0.66} m="oro" n={12} /><Destello x={60} y={-30} r={44} g={g - 0.72} m="oro" /></g>;
};

const Recibo: Obj = ({ g, v }) => {
  const l = 214 * tr(g, -0.24, 0.62, (q) => clamp(q)), z = Array.from({ length: 13 }, (_, k) => `${-72 + k * 12} ${-88 + l + (k % 2 ? 9 : 0)}`), y = (n: number) => -88 + l - 196 + n * 26;
  return <g><F d={`M-72-94H72V${-88 + l}L${z.reverse().join('L')}Z`} m="papel" b="d" />{[0, 1, 2, 3].map(n => y(n) > -84 && <g key={n}><L d={`M-54 ${y(n)}H${n % 2 ? -4 : 12}`} m="gris" w={7} /><L d={`M34 ${y(n)}H56`} m="gris" w={7} /></g>)}{y(4) > -84 && <L d={`M-54 ${y(4)}H56`} m="gris" w={3} trama="8 7" />}
      {y(5.5) > -80 && <><F d={rr(-62, y(5.6) - 26, 126, 50, 7)} m="a" b="v" fino /><Letrero x={1} y={y(5.6)} px={36} max={112} m="sobre">{v.num || 'TOTAL'}</Letrero></>}
    <g transform={`translate(0 ${2.5 * Math.sin(g * 60) * (l < 213 && l > 1 ? 1 : 0)})`}><F d="M-116-94C-116-140-100-164-78-164H78C100-164 116-140 116-94C116-78 106-72 94-72H-94C-106-72-116-78-116-94Z" m="noche" b="v" /><F d={rr(-86, -98, 172, 11, 5)} m="tinta" b="s" /><Luz d={rr(-88, -152, 120, 10, 5)} o={0.3} /><F d={elp(84, -128, 8)} m="hoja" b="r" fino /></g><Chispas y={y(5.6)} r={120} g={g - 0.4} n={10} /></g>;
};

const Planta: Obj = ({ g, k, v }) => {
  const c = tr(g, 0.02, 0.5, sale) * (0.3 + 0.7 * k), hoj = (n: number) => muelle(g - 0.16 - n * 0.08, 11, 8) * (n / 6 <= k ? 1 : 0), e = caida(g + 0.1, 110, 0.22, 0.05);
  return <g><Suelo rx={96} /><g transform={`translate(0 ${e})`} opacity={g > -0.32 ? 1 : 0}><L d="M0 70C-6 20 12-30 0-110" m="hoja" b="s" w={12} q={c} />{[[-1, 34, 1], [1, 6, 1.05], [-1, -26, 0.95], [1, -56, 0.8]].map(([l, y, s], n) => <g key={n} transform={`translate(${n % 2 ? 6 : -2} ${y}) rotate(${l * (6 + 3 * Math.sin(g * 2 + n))}) scale(${l * s * hoj(n)} ${s * hoj(n)})`}><F d="M0 0C14-40 58-48 92-34C84 0 40 18 0 0Z" m="hoja" b="v" /><L d="M6-3C30-22 56-28 80-28" m="hoja" b="s" w={4} /></g>)}
      <g transform={`translate(0 -128) scale(${hoj(4) * 1.05})`}><Moneda x={0} y={0} r={44} s={v.moneda || '$'} giro={g < 1 ? clamp((g - 0.48) * 4, 0, 2) : 0} /></g><g transform={`translate(74 -84) scale(${hoj(5)})`}><Moneda x={0} y={0} r={25} s={v.moneda || '$'} /></g><g transform={`translate(-82 -50) scale(${hoj(5.5)})`}><Moneda x={0} y={0} r={25} s={v.moneda || '$'} /></g>
      <F d={elp(0, 66, 66, 15)} m="tierra" b="v" /><F d="M-70 66C-70 82 70 82 70 66L56 138C54 148 48 150 40 150H-40C-48 150-54 148-56 138Z" m="techo" b="c" /><F d="M-80 58C-80 78 80 78 80 58V72C80 92-80 92-80 72Z" m="techo" b="c" /><Luz d="M-62 92L-50 138H-38L-46 94Z" o={0.35} /></g><Destello x={30} y={-160} r={30} g={g - 0.9} /></g>;
};

const Deuda: Obj = ({ g, k }) => {
  const r = g >= 0 && k > 0.5, q = clamp(g / 0.7), cae = r ? 50 * q * q : 0, esl = (x: number, y: number, a: number, n: number) => <g key={n} transform={`translate(${x} ${y}) rotate(${a})`}><L d={rr(-19, -10, 38, 20, 10)} m="acero" w={9} /></g>, tira = g < 0 ? 4 * Math.sin(g * 50) * clamp((g + 0.3) / 0.3) : 0;
  return <g opacity={clamp((g + 0.4) / 0.14)}><Suelo rx={74} x={-86} /><g transform={`translate(${-86 + (r ? -10 * sale(q) : 0)} 0)`}><F d={elp(0, 82, 68)} m="noche" b="r" /><Luz d={elp(-24, 56, 17, 11)} o={0.4} t="rotate(-32 -24 56)" /><Letrero y={86} px={60} color="#ffffff">%</Letrero><F d={rr(-13, 4, 26, 16, 5)} m="acero" b="v" /></g>
    {r ? <>{[0, 1, 2].map(n => esl(-66 + n * 22 - 14 * q, -4 - n * 20 + 100 * q * q + n * 24 * q, 40 + 90 * q * (n - 1), n))}{[0, 1, 2].map(n => esl(28 + n * 26 + 32 * sale(q), -76 - n * 14 - 34 * sale(q) + cae, -24 - 60 * q * (n - 1), n + 5))}</> : [0, 1, 2, 3, 4, 5].map(n => esl(-66 + n * 29, -4 - n * 19 + tira * (n % 2), -32, n))}
    <g transform={`translate(${108 + (r ? 26 * sale(q) : 0)} ${-116 - (r ? 30 * sale(q) : tira)}) rotate(${r ? 14 * sale(q) : 0})`}><F d="M-46 24C-58-16-40-46-8-50C28-54 54-30 50 8C48 34 26 48 0 48C-22 48-40 42-46 24ZM-22 12C-14 28 18 30 26 8C32-12 18-28-4-26C-24-24-28-6-22 12Z" m="a" b="d" style={{ fillRule: 'evenodd' }} /><Luz d="M-36-12C-30-34-10-42 8-42C-8-34-22-22-26-4Z" o={0.6} /></g>
    {r && <><Chispas x={2} y={-52} r={110} g={g} n={14} m="amarillo" w={9} /><Onda x={2} y={-52} r={120} g={g} m="amarillo" /></>}</g>;
};

const Billetera: Obj = ({ g, v }) => {
  const e = caida(g, 130, 0.25, 0.08), ab = muelle(g - 0.08, 10, 8);
  return <g><Suelo rx={130} /><g transform={`translate(0 ${e})`} opacity={g > -0.25 ? 1 : 0}><g transform={`translate(0 ${-20 * ab}) rotate(${-4 * ab} -120 60)`}><F d="M-132-30C-132-52-118-62-98-62H88C108-62 122-52 122-32V60H-132Z" m="roble" b="s" /></g>
      {[0, 1, 2].map(k => { const q = muelle(g - 0.14 - k * 0.09, 9, 7), t = clamp((g - 0.75 - k * 0.24) / 0.8), x = -44 + k * 40; return <g key={k} transform={`translate(${x + (k - 1) * 70 * t} ${20 - 92 * q - 120 * sale(t)}) rotate(${-14 + k * 14 + 40 * t * (k - 1)})`} opacity={1 - clamp((t - 0.6) / 0.4)}><Billete w={138} s={v.moneda || '$'} /></g>; })}
      <F d={rr(-132, -14, 262, 162, 20)} m="madera" b="d" /><L d={rr(-120, -2, 238, 138, 12)} m="crema" w={3} trama="11 9" o={0.7} /><F d={rr(66, 38, 84, 50, [22, 6, 6, 22])} m="a" b="v" /><F d={elp(92, 63, 11)} m="oro" b="r" fino /><Luz d={rr(-104, 8, 130, 10, 5)} o={0.3} /></g><Polvo g={g} r={110} /></g>;
};

export const NEGOCIOS: Record<string, Obj> = { tienda: Tienda, grafico: Grafico, diana: Diana, cohete: Cohete, paquete: Paquete, trato: Trato, equipo: Equipo, embudo: Embudo };
export const FINANZAS: Record<string, Obj> = { monedas: Monedas, hucha: Hucha, billetes: Billetes, tarjeta: Tarjeta, caja_fuerte: CajaFuerte, recibo: Recibo, planta: Planta, deuda: Deuda, billetera: Billetera };
