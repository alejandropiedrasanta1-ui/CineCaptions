// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/tema/educacion.tsx — «Motions del tema» · educación, conocimiento e información.
import { Bola, Chispas, Destello, F, L, Letrero, Luz, Obj, Papelitos, Suelo, Visto, clamp, elp, golpe, io, mezcla, muelle, pol, rr, sale, tr, useC } from './base';

const Birrete: Obj = ({ g }) => {
  const t = Math.max(0, g), y = g < 0 ? 96 * (1 - sale((g + 0.36) / 0.36)) : -96 * 4 * clamp(t / 0.85) * (1 - clamp(t / 0.85)), a = g < 0 ? 0 : 360 * io(clamp(t / 0.85)) - 8, b = 13 * Math.sin(g * 5) * Math.exp(-0.6 * t);
  return <g><Suelo rx={110} q={1 + y / 260} /><g transform={`translate(0 ${y + 34}) rotate(${a})`} opacity={clamp((g + 0.36) / 0.12)}><F d="M-76 0C-76-20 76-20 76 0V52C60 76-60 76-76 52Z" m="noche" b="c" /><F d={pol([[0, -86], [168, -26], [0, 34], [-168, -26]])} m="noche" b="d" /><F d={pol([[-168, -26], [0, 34], [168, -26], [168, -16], [0, 44], [-168, -16]])} m="tinta" b="s" /><Luz d={pol([[-140, -26], [0, -76], [40, -62], [-100, -12]])} o={0.18} /><F d={elp(0, -28, 12, 6)} m="a" b="d" /><g transform={`rotate(${b} 0 -28)`}><L d="M0-28C50-22 100-10 128 0V46" m="a" w={7} /><F d="M118 44H138L144 92H112Z" m="a" b="v" /><L d="M120 60V90M128 60V92M136 60V90" m="a" b="s" w={2.5} /></g></g>
    <Papelitos y={20} g={g - 0.08} n={20} r={170} /><Chispas y={40} r={150} g={g} n={10} desde={-80} hasta={80} /></g>;
};

const Pizarra: Obj = ({ g, v }) => {
  const e = muelle(g + 0.38, 11, 8), q = (n: number) => tr(g, -0.04 + n * 0.17, 0.2), px = [-96, -30, 36, 92], n = Math.min(3, Math.max(0, Math.floor((g + 0.04) / 0.17)));
  return <g transform={`translate(0 150) scale(${e}) translate(0 -150)`}><Suelo rx={140} /><L d="M-88 90L-108 152M88 90L108 152" m="roble" w={13} /><F d={rr(-168, -140, 336, 244, 10)} m="madera" b="d" /><F d={rr(-152, -124, 304, 212, 4)} m="hoja" b="s" /><F d={rr(-152, -124, 304, 212, 4)} m="noche" b="m" o={0.45} sin /><F d={rr(-112, 92, 224, 14, 4)} m="madera" b="l" />
    {v.texto ? <Letrero px={52} max={270} color="#ffffff" y={-60} o={clamp((g + 0.05) / 0.25)}>{v.texto}</Letrero> : <><L d="M-118-44L-96-84L-74-44M-109-58H-83" m="blanco" w={8} q={q(0)} /><L d="M-44-64H-20M-32-76V-52" m="blanco" w={8} q={q(1)} /><L d="M14-84V-44M14-84H28A10 10 0 0 1 28-64H14M28-64A10 10 0 0 1 28-44H14" m="blanco" w={8} q={q(2)} /><L d="M66-70H92M66-54H92" m="blanco" w={8} q={q(3)} /></>}
    <L d="M-118 54H104M-118 54V-8" m="blanco" w={6} q={tr(g, 0.4, 0.3)} /><L d="M-112 46C-60 44-30 20 0 6C34-10 60-6 96-20" m="a" w={10} q={tr(g, 0.6, 0.4)} />{g > 0.95 && <Bola x={96} y={-20} r={11 * muelle(g - 0.95)} m="a" />}
    <g transform={`translate(${g < 0.64 ? px[n] : mezcla(-112, 96, tr(g, 0.6, 0.4))} ${g < 0.64 ? -50 : mezcla(46, -20, tr(g, 0.6, 0.4))}) rotate(32)`} opacity={clamp((g + 0.3) / 0.1) * (1 - tr(g, 1.1, 0.2))}><F d={rr(-6, -46, 13, 48, 5)} m="blanco" b="c" /></g></g>;
};

const Examen: Obj = ({ g, v }) => {
  const e = muelle(g + 0.34, 11, 9), h = (n: number) => tr(g, -0.12 + n * 0.12, 0.14), s = g - 0.42;
  return <g><Suelo rx={112} /><g transform={`translate(0 ${70 * (1 - e)}) rotate(${4 - 10 * (1 - e)})`} opacity={clamp((g + 0.34) / 0.1)}><F d={rr(-106, -146, 220, 298, 8)} m="claro" b="s" t="rotate(-5)" /><F d={rr(-112, -152, 222, 300, 8)} m="papel" b="d" />{[0, 1, 2, 3].map(n => <g key={n} transform={`translate(0 ${-34 + n * 42})`}><F d={rr(-92, -13, 26, 26, 5)} m="claro" b="m" fino />{h(n) > 0.05 && <Visto x={-78} y={-2} s={34} q={h(n)} m="hoja" w={0.2} />}<L d={`M-50 0H${[78, 56, 84, 40][n]}`} m="gris" w={9} o={0.7} /></g>)}<L d="M-92-126H-6M-92-104H-30" m="tinta" w={9} o={0.8} />
      {s > -0.1 && <g transform={`translate(56 -104) rotate(-12) scale(${s < 0 ? 1.8 - s * 6 : 1 + 0.14 * golpe(s, 12)})`} opacity={clamp((s + 0.1) / 0.07)}><circle r={43} fill="none" /><L d={elp(0, 0, 45, 42)} m="rojo" w={8} /><Letrero px={v.num ? 46 : 54} max={74} m="rojo">{v.num || 'A+'}</Letrero></g>}</g><Chispas x={62} y={-108} r={90} g={s} n={10} m="rojo" /></g>;
};

const Lupa: Obj = ({ g, v }) => {
  const e = muelle(g + 0.36, 11, 8), x = g < 0 ? 70 * (1 - sale((g + 0.36) / 0.36)) - 64 * 0 : -52 + 58 * Math.sin(g * 1.5 + 0.9) * Math.exp(-0.5 * g) + 10, y = -26 + 20 * Math.sin(g * 1.9), id = useC().id + 'lu', texto = (z: number) => <g transform={`scale(${z})`}><F d={rr(-124, -150, 248, 300, 10)} m="papel" b="d" />{Array.from({ length: 8 }, (_, n) => <L key={n} d={`M-100 ${-118 + n * 34}H${[84, 60, 96, 40, 90, 70, 96, 30][n]}`} m={n === 3 ? 'a' : 'gris'} w={n === 3 ? 17 : 11} o={n === 3 ? 1 : 0.7} />)}</g>;
  return <g><Suelo rx={120} /><g transform={`translate(0 ${50 * (1 - e)}) rotate(-3)`} opacity={clamp((g + 0.36) / 0.1)}>{texto(1)}</g><clipPath id={id}><circle cx={x + 8} cy={y} r={76} /></clipPath><g opacity={clamp((g + 0.3) / 0.12)}><g clipPath={`url(#${id})`}><F d={elp(x + 8, y, 78)} m="papel" b="m" sin /><g transform={`translate(${-x * 0.55} ${-y * 0.55}) rotate(-3)`}>{texto(1.55)}</g><F d={elp(x + 8, y, 78)} m="vidrio" b="r" o={0.22} sin /></g>
      <g transform={`translate(${x + 8} ${y}) rotate(44)`}><F d={rr(78, -13, 24, 26, 4)} m="acero" b="v" /><F d={rr(98, -18, 104, 36, 16)} m="a" b="v" /><Luz d={rr(108, -12, 80, 7, 3)} o={0.45} /></g><F d={elp(x + 8, y, 90) + elp(x + 8, y, 75)} m="acero" b="d" style={{ fillRule: 'evenodd' }} /><Luz d={`M${x - 52} ${y - 22}C${x - 40} ${y - 54} ${x - 10} ${y - 66} ${x + 14} ${y - 64}C${x - 12} ${y - 52} ${x - 30} ${y - 36} ${x - 38} ${y - 12}Z`} o={0.7} /></g>{v.texto && null}<Destello x={x + 60} y={y - 74} r={34} g={g - 0.2} /></g>;
};

export const EDUCACION: Record<string, Obj> = { birrete: Birrete, pizarra: Pizarra, examen: Examen, lupa: Lupa };

