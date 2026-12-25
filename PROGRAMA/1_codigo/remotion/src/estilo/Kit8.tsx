// CineCaptions · By Cinema Productions
// 1_codigo/remotion/src/estilo/Kit8.tsx — v6.14: el recorte, la selección, el calendario que pasa hojas, la rueda, el abanico, la red, el visor y el aro de la
// cara, con el material de cada estilo (tema/base.tsx). Mismas props y MISMOS instantes que los de Kit7, Kit8 y MotionsPila (sus sonidos no se mueven) más `pielE`.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { arco, caida, Chispas, clamp, elp, F, golpe as chispa, io, L, Letrero, Lienzo, Luz, Onda, Persona, Piel, pol, Polvo, rgba, rr, sale, sector, sobre, tiembla, tr, Visto } from '../tema/base';
import { EmojiAnimado } from '../Emoji';
import { Bulto } from './Kit';
import { Cosa, Placa, placaDe, quieta, useCuadro, usarPiel } from './comun';

type Base = { x?: number; y?: number; escala?: number; salida?: number; pielE?: Partial<Piel> };
const usar = ({ x = 50, y = 50, escala = 1, salida = 0.28, pielE }: Base) => {
  const p = usarPiel(pielE), f = useCurrentFrame(), { fps, width: W, height: H, durationInFrames } = useCuadro(), t = f / fps, dur = durationInFrames / fps, U = (Math.min(W, H) / 1080) * escala;
  const s = io(clamp((t - (dur - salida)) / salida)), cx = (W * x) / 100, cy = (H * y) / 100;
  return { ...p, t, dur, s, U, W, H, cx, cy, cu: { P: p.P, U, cx, cy } };
};
const Hoja: React.FC<{ cu: { P: Piel; U: number; cx: number; cy: number }; uid: string; children: React.ReactNode; o?: number }> = ({ cu, uid, children, o = 1 }) =>
  <div style={{ position: 'absolute', left: cu.cx - 200 * cu.U, top: cu.cy - 200 * cu.U, opacity: o }}><Lienzo P={cu.P} lado={400 * cu.U} uid={uid}>{children}</Lienzo></div>;
/** La placa con su texto que se despliega desde el centro. `q` 0-1 (puede pasarse un poco). */
const Rotulo: React.FC<{ p: ReturnType<typeof usarPiel>; txt: string; y: number; px: number; max: number; q: number; viva?: boolean }> = ({ p, txt, y, px, max, q, viva }) => {
  if (!txt || q <= 0.01) return null;
  const k = Math.min(px, max / Math.max(1, p.mide(txt, 1))), w = p.mide(txt, k) + k * 1.1, h = k * 1.7;
  return <g><Placa x={(-w / 2) * q} y={y - h / 2} w={w * q} h={h} m={viva && !p.oscura ? 'a' : undefined} /><Letrero y={y + 2} px={k} color={viva && !p.oscura ? sobre(p.P.c1) : placaDe(p.P).letra} o={clamp((q - 0.7) / 0.3)}>{txt}</Letrero></g>;
};
const tope = (q: number) => Math.max(0, Math.min(1.04, q));

/* ---------------------------------------------------------------------------------------------------- el recorte: el objeto de verdad, no una foto troquelada */
const DEL_ICONO: Record<string, string> = {
  money_bag: 'monedas', coin: 'monedas', money_with_wings: 'billetes', dollar_banknote: 'billetes', light_bulb: 'bombilla', brain: 'cerebro', alarm_clock: 'cronometro', stopwatch: 'cronometro', timer_clock: 'cronometro', hourglass_done: 'cronometro',
  hourglass_not_done: 'cronometro', trophy: 'trofeo', megaphone: 'megafono', loudspeaker: 'megafono', chart_increasing: 'grafico', bar_chart: 'grafico', bullseye: 'diana', red_heart: 'corazon', house: 'casa', house_with_garden: 'casa', rocket: 'cohete',
  airplane: 'avion', airplane_departure: 'avion', automobile: 'auto', balance_scale: 'balanza', bell: 'campana', birthday_cake: 'pastel', building_construction: 'grua', brick: 'ladrillos', calendar: 'calendario', spiral_calendar: 'calendario',
  tear_off_calendar: 'calendario', camera: 'camara', camera_with_flash: 'camara', cat_face: 'gato', dog_face: 'perro', compass: 'brujula', credit_card: 'tarjeta', factory: 'fabrica', flexed_biceps: 'mancuerna', graduation_cap: 'birrete', hamburger: 'hamburguesa',
  hammer: 'martillo', hammer_and_wrench: 'herramientas', toolbox: 'herramientas', handshake: 'trato', headphone: 'audifonos', hot_beverage: 'cafe', key: 'puerta', door: 'puerta', laptop: 'laptop', desktop_computer: 'laptop', luggage: 'maleta', magnet: 'iman',
  magnifying_glass_tilted_left: 'lupa', microphone: 'microfono', studio_microphone: 'microfono', mobile_phone: 'movil', musical_notes: 'nota_musical', newspaper: 'periodico', rolled_up_newspaper: 'periodico', office_building: 'edificio', open_book: 'libro',
  books: 'libro', package: 'paquete', pencil: 'escritura', writing_hand: 'escritura', memo: 'escritura', pill: 'pastilla', pizza: 'pizza', potted_plant: 'planta', receipt: 'recibo', ring: 'anillo', robot: 'robot', scissors: 'tijeras', seedling: 'brote', shield: 'escudo',
  speech_balloon: 'chat', stethoscope: 'estetoscopio', ringed_planet: 'planeta', wrapped_gift: 'regalo', round_pushpin: 'ubicacion', pushpin: 'ubicacion', mountain: 'montana', movie_camera: 'video', video_camera: 'video', clapper_board: 'video',
};
export const tieneObjeto = (icono?: string) => !!DEL_ICONO[String(icono || '')];
export const RecorteE: React.FC<Base & { icono?: string; palabra?: string }> = ({ icono = '', palabra = '', ...b }) => {
  const p = usar({ y: 40, ...b }), { P, clase, css, brinca, t, s, U, cx, cy, cu } = p, g = t - 0.2;
  return <AbsoluteFill className={clase}><style>{css}</style>
    <Cosa o={DEL_ICONO[icono] || 'bombilla'} P={P} cx={cx} cy={cy - (palabra ? 44 : 0) * U} lado={560 * U} g={g} uid="rec" style={{ opacity: clamp((g + 0.2) / 0.1) * (1 - s), transform: `scale(${1 - 0.3 * s}) rotate(${tiembla(g, 15, 5) * 5}deg)` }} />
    <Hoja cu={cu} uid="rec2"><Rotulo p={p} txt={palabra} y={232} px={62} max={560} q={tope(brinca(g - 0.12)) * (1 - s)} viva /></Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- la palabra seleccionada, con su menú */
export const SeleccionE: React.FC<Base & { arriba?: string; palabra?: string; abajo?: string; idioma?: string }> = ({ arriba = '', palabra = '', abajo = '', idioma = 'es', ...b }) => {
  const { P, clase, css, mide, brinca, oscura, t, s, cu } = usar({ y: 46, ...b }), px = Math.min(150, 820 / Math.max(1, mide(palabra, 1))), an = mide(palabra, px), pxL = (x: string) => Math.min(70, 820 / Math.max(1, mide(x, 1))), q = io(clamp((t - 0.24) / 0.26)), g = t - 0.5, m = t - 0.97;
  const menu = String(idioma).startsWith('en') ? ['Copy', 'Paste', 'Look up'] : ['Copiar', 'Pegar', 'Buscar'], anM = 520, y = 6, h = px * 1.24, tirador = (x: number, sube: number, o: number) => <g opacity={o}><L d={`M${x} ${y - h / 2}V${y + h / 2}`} m="a" w={8} /><F d={elp(x, y + (sube * h) / 2 + sube * 10, 16)} m="a" b="r" /></g>;
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="sel" o={1 - s}>
    {arriba && <Bulto txt={arriba} y={y - h / 2 - 66 + 40 * (1 - sale(clamp(t / 0.3)))} px={pxL(arriba)} m="blanco" fondo={0.4} o={clamp(t / 0.14)} />}
    {q > 0 && <F d={rr(-an / 2 - 18, y - h / 2, (an + 36) * q, h, oscura ? 4 : 14)} m="a" b="v" o={oscura ? 0.45 : 1} />}
    <Letrero y={y + 2} px={px} color={oscura || q < 0.5 ? '#ffffff' : sobre(P.c1)} o={clamp((t - 0.06) / 0.12)}>{palabra}</Letrero>
    {tirador(-an / 2 - 18, -1, clamp((t - 0.24) / 0.06))}{tirador(-an / 2 - 18 + (an + 36) * q, 1, clamp((t - 0.24) / 0.06))}<Chispas r={an * 0.62} g={g} n={12} />
    {abajo && <Bulto txt={abajo} y={y + h / 2 + 62} px={pxL(abajo)} m="blanco" fondo={0.4} o={clamp((t - 0.4) / 0.16)} />}
    {m > -0.12 && <g transform={`translate(0 ${y - h / 2 - (arriba ? 168 : 84)}) scale(${tope(brinca(m + 0.12))})`}><F d={pol([[-22, 34], [22, 34], [0, 62]])} m={placaDe(P).m} b="s" /><Placa x={-anM / 2} y={-40} w={anM} h={80} />
      {menu.map((x, k) => <g key={x}><Letrero x={(k - 1) * 172} y={2} px={36} color={k === 0 ? placaDe(P).vivo : placaDe(P).letra} fina>{x}</Letrero>{k > 0 && <L d={`M${(k - 1.5) * 172} -22V22`} m="gris" w={3} o={0.5} />}</g>)}</g>}
  </Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- el calendario que pasa hojas */
export const CalendarioE: React.FC<Base & { desde?: number; hasta?: number; etiqueta?: string; final?: string }> = ({ desde = 10, hasta = 1, etiqueta = 'DÍA', final = 'check', salida = 0.35, ...b }) => {
  const { P, clase, css, oscura, t, dur, s, cu } = usar({ y: 40, salida, ...b }), q = placaDe(P), a = Math.round(Number(desde) || 1), z = Math.round(Number(hasta) || 1), n = Math.min(9, Math.abs(z - a)), vals = Array.from({ length: n + 1 }, (_, i) => Math.round(a + ((z - a) * i) / Math.max(1, n)));
  const t0 = 0.4, dt = clamp((dur - salida - 1.0 - t0) / Math.max(1, n), 0.13, 0.3), k = Math.max(-1, Math.min(n, Math.floor((t - t0) / dt))), g = t - 0.18, fin = t - (t0 + n * dt + 0.18), y = caida(g, 520, 0.18, 0.08);
  const cara = (v: number) => <g><Letrero px={176} max={250} y={62} color={q.letra}>{String(v)}</Letrero></g>;
  const pagina = (v: number, sin = false) => <g><F d={rr(-150, -76, 300, 240, [0, 0, 28, 28])} m={oscura ? 'noche' : 'papel'} b="v" sin={sin} />{cara(v)}</g>;
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="cal" o={1 - s}>{t > 0.02 && <g transform={`translate(0 ${y + quieta(g, 3)}) rotate(${tiembla(g, 18, 6) * 5 + 1.6 * chispa((t - t0) % dt, 14) * (k >= 0 && k < n ? 1 : 0)} 0 -150)`}>
    <Polvo y={182} r={150} g={g} /><Placa x={-150} y={-160} w={300} h={332} r={28} m={oscura ? undefined : 'papel'} canto={14} />{pagina(vals[Math.max(0, Math.min(n, k + 1))], true)}
    {Array.from({ length: n }, (_, i) => { const u = (t - t0 - i * dt) / 0.34; return u > 0 && u < 1 && <g key={i} transform={`translate(${260 * u * u} ${-150 * Math.sin(u * 2.2) + 60 * u * u}) rotate(${58 * u} -150 -76) scale(1 ${1 - 0.25 * u})`} opacity={1 - u * u * u}>{pagina(vals[i])}</g>; })}
    <F d={rr(-150, -160, 300, 92, [28, 28, 0, 0])} m="a" b="v" />{[-78, 78].map(x => <L key={x} d={`M${x}-188V-130`} m="acero" w={18} />)}<Letrero y={-108} px={52} max={230} color={oscura ? '#fff' : sobre(P.c1)}>{etiqueta}</Letrero>
    {final === 'check' && fin > -0.1 && <g transform={`translate(122 142) scale(${1 + 0.5 * chispa(fin, 9)})`} opacity={clamp((fin + 0.1) / 0.08)}><F d={elp(0, 0, 58)} m={P.gama === 'natural' ? 'verde' : 'a'} b="r" /><Visto s={84} q={tr(fin, 0, 0.2)} m={oscura || P.gama === 'natural' || sobre(P.c1) === '#ffffff' ? 'blanco' : 'tinta'} w={0.2} /><Chispas r={104} g={fin} n={12} /></g>}
  </g>}</Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- la rueda */
export const RuedaE: React.FC<Base & { n?: number; actual?: number; titulo?: string; subtitulo?: string }> = ({ n = 7, actual = 0, titulo = '', subtitulo = '', ...b }) => {
  const p = usar({ y: 56, ...b }), { P, clase, css, brinca, oscura, t, s, cu } = p, m = Math.max(2, Math.min(12, n)), paso = 360 / m, sale1 = Math.max(1, Math.min(m, actual || m)), frena = 1 - Math.pow(1 - clamp((t - 0.05) / 1.1), 3.2), giro = (1 - frena) * -1080 - (sale1 - 1) * paso, g = t - 1.15, R = 230, llega = tope(brinca(t / 1.2 * 1.6));
  const aguja = g < 0 ? Math.abs(Math.sin((giro / paso) * Math.PI)) * 16 * clamp((1 - frena) * 8) : tiembla(g, 26, 8) * 12;
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="rue" o={1 - s}>
    <g transform={`scale(${llega})`}><F d={elp(0, 14, R + 20)} m={oscura ? 'noche' : 'a'} b="s" /><F d={elp(0, 0, R + 20)} m={placaDe(P).m} b="r" />
      <g transform={`rotate(${giro - 90})`}>{Array.from({ length: m }, (_, k) => { const a0 = (k - 0.5) * paso, on = g >= 0 && k === sale1 - 1, par = k % 2 === 0, rad = (k * paso * Math.PI) / 180, mat = on ? 'oro' : m % 2 && k === m - 1 ? 'gris' : par ? 'a' : oscura ? 'b' : 'claro';
        return <g key={k}><F d={sector(0, 0, R + (on ? 12 * tope(brinca(g)) : 0), a0, a0 + paso)} m={mat} b="v" /><g transform={`translate(${Math.cos(rad) * R * 0.7} ${Math.sin(rad) * R * 0.7}) rotate(${k * paso + 90})`}><Letrero px={Math.min(74, 440 / m)} color={oscura ? '#fff' : mat === 'a' ? sobre(P.c1) : '#15161a'}>{String(k + 1)}</Letrero></g></g>; })}</g>
      <F d={elp(0, 0, 46)} m={placaDe(P).m} b="r" /><F d={elp(0, 0, 20)} m="a" b="r" /></g>
    <g transform={`translate(0 ${-R - 16}) rotate(${aguja}) scale(${llega})`}><F d={pol([[-30, -46], [30, -46], [0, 26]])} m="rojo" b="d" /><F d={elp(0, -42, 14)} m="blanco" b="l" /></g><Chispas y={-R} r={120} g={g} n={14} />
    <Rotulo p={p} txt={titulo} y={-R - 150} px={78} max={820} q={tope(brinca(t - 0.1))} viva /><Rotulo p={p} txt={subtitulo} y={R + 104} px={62} max={780} q={tope(brinca(g))} />
  </Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- las cartas en abanico */
export const AbanicoE: React.FC<Base & { n?: number; iconos?: string; numero?: string; titulo?: string; subtitulo?: string; actual?: number }> = ({ n = 3, iconos = '', numero = '', titulo = '', subtitulo = '', actual = 0, ...b }) => {
  const p = usar({ y: 56, ...b }), { P, clase, css, brinca, oscura, t, s, U, cx, cy, cu } = p, m = Math.max(1, Math.min(7, n)), ics = String(iconos || '').split(/[|,]/).map(x => x.trim()).filter(Boolean), q = placaDe(P), abre = 17 - m, w = 210, h = 290, R = 620, rot = `${numero ? numero + ' ' : ''}${titulo}`.trim();
  const cartas = Array.from({ length: m }, (_, k) => { const e = tope(brinca(t - 0.1 - k * 0.05)), a = (k - (m - 1) / 2) * abre * e, on = actual === k + 1, sube = on ? 54 * tope(brinca(t - 0.7)) : 0, r = (a * Math.PI) / 180; return { a, e, on, x: Math.sin(r) * (R + sube), y: R - Math.cos(r) * (R + sube) + 420 * (1 - e) + quieta(t + k * 0.5, 4, 1.9) }; });
  return <AbsoluteFill className={clase}><style>{css}</style>{cartas.map((c, k) => <React.Fragment key={k}><Hoja cu={cu} uid={'aba' + k} o={clamp(c.e * 3) * (1 - s)}><g transform={`translate(${c.x} ${c.y + 260 * s}) rotate(${c.a})`}>
    <Placa x={-w / 2} y={-h / 2} w={w} h={h} r={oscura ? 14 : 26} m={c.on && !oscura ? 'a' : undefined} canto={12} />{ics.length > 0 ? <Letrero x={-w / 2 + 34} y={-h / 2 + 38} px={44} color={c.on && !oscura ? sobre(P.c1) : q.vivo}>{String(k + 1)}</Letrero> : <Letrero px={168} y={6} color={c.on && !oscura ? sobre(P.c1) : q.vivo}>{String(k + 1)}</Letrero>}
    {c.on && <Chispas r={200} g={t - 0.72} n={12} />}</g></Hoja>
    {ics.length > 0 && <div style={{ position: 'absolute', left: cx + c.x * U - 66 * U, top: cy + (c.y + 260 * s) * U - 54 * U, transform: `rotate(${c.a}deg)`, opacity: clamp(c.e * 3) * (1 - s) }}><EmojiAnimado id={ics[k % ics.length]} lado={132 * U} /></div>}</React.Fragment>)}
    <Hoja cu={cu} uid="abat" o={1 - s}><Rotulo p={p} txt={rot} y={-270} px={84} max={820} q={tope(brinca(t - 0.18))} viva /><Rotulo p={p} txt={subtitulo} y={264} px={52} max={760} q={tope(brinca(t - 0.5))} /></Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- la red: de un lado al otro del interruptor */
export const RedE: React.FC<Base & { centro?: string; izq?: string; der?: string; redes?: string }> = ({ centro = '', izq = '', der = '', salida = 0.35, ...b }) => {
  const p = usar({ y: 40, salida, ...b }), { P, clase, css, mide, brinca, oscura, t, dur, s, cu } = p, cambio = Math.max(1.4, (dur - salida) * 0.55), g = t - cambio - 0.3, v = io(clamp((t - cambio - 0.08) / 0.26)), an = 340, px = Math.min(56, 330 / Math.max(1, mide(izq, 1), mide(der, 1)));
  const lado = (txt: string, x: number, on: number) => { const w = mide(txt, px) + 56; return txt && <g transform={`translate(${x} 118) scale(${tope(brinca(t - 0.3)) * (1 + 0.1 * on * chispa(g, 8))})`} opacity={0.5 + 0.5 * on}><Placa x={-w / 2} y={-46} w={w} h={92} m={!oscura && on > 0.5 ? 'a' : undefined} /><Letrero px={px} y={2} color={!oscura && on > 0.5 ? sobre(P.c1) : placaDe(P).letra}>{txt}</Letrero></g>; };
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="red" o={1 - s}>
    <g transform={`scale(${tope(brinca(t - 0.02))})`}><Placa x={-an / 2} y={-96} w={an} h={150} r={75} m={oscura ? undefined : v > 0.5 ? 'a' : 'gris'} canto={13} />
      <g transform={`translate(${(v - 0.5) * (an - 150)} -21)`}><Onda r={130} g={g} /><F d={elp(0, 7, 62)} m="blanco" b="s" /><F d={elp(0, 0, 62)} m={oscura ? 'a' : 'blanco'} b="r" /><Luz d={elp(-20, -26, 16, 9)} o={0.6} t="rotate(-34 -20 -26)" /><g transform="translate(0 14)"><Persona x={0} y={0} s={0.82} /></g></g></g>
    {lado(izq, -230, 1 - v)}{lado(der, 230, v)}<Chispas x={(an - 150) / 2} y={-21} r={120} g={g} n={12} /><Rotulo p={p} txt={centro} y={-176} px={64} max={560} q={tope(brinca(t - 0.14))} />
  </Hoja></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- el visor de la cámara */
export const VisorE: React.FC<Base & { x0?: number; y0?: number; x1?: number; y1?: number; texto?: string }> = ({ x0 = 5.5, y0 = 4.5, x1 = 94.5, y1 = 95.5, texto = 'REC', pielE }) => {
  const { P, clase, css, mide, brinca, oscura, t, s, W, H } = usar({ pielE, salida: 0.2 }), U = Math.min(W, (H * 9) / 16) / 1080, junta = tope(brinca(t + 0.02)), cierra = 34 * (1 - junta) + 60 * s, a = clamp(t / 0.1) * (1 - s), luz = Math.floor(t * 2) % 2 === 0, w = mide(texto, 40) + 112;
  const esquina = (x: number, y: number, sx: number, sy: number, uid: string) => <div key={uid} style={{ position: 'absolute', left: (W * x) / 100 - 200 * U, top: (H * y) / 100 - 200 * U, opacity: a }}><Lienzo P={P} lado={400 * U} uid={uid}><L d={`M${sx * cierra} ${sy * (92 + cierra)}V${sy * cierra}H${sx * (92 + cierra)}`} m={oscura ? 'a' : 'blanco'} w={11} /></Lienzo></div>;
  return <AbsoluteFill className={clase}><style>{css}</style>{esquina(x0, y0, 1, 1, 'v0')}{esquina(x1, y0, -1, 1, 'v1')}{esquina(x0, y1, 1, -1, 'v2')}{esquina(x1, y1, -1, -1, 'v3')}
    <div style={{ position: 'absolute', left: (W * x0) / 100 + 34 * U - 200 * U, top: (H * y0) / 100 + 74 * U - 200 * U, opacity: a }}><Lienzo P={P} lado={400 * U} uid="vr"><Placa x={0} y={-36} w={w * junta} h={72} canto={7} /><g transform={`translate(40 0) scale(${luz ? 1 : 0.8})`}><F d={elp(0, 0, 15)} m="rojo" b="r" o={luz ? 1 : 0.35} /></g><Letrero x={72} y={2} px={40} ancla="start" color={placaDe(P).letra} o={clamp((junta - 0.7) / 0.3)}>{texto}</Letrero></Lienzo></div></AbsoluteFill>;
};

/* ---------------------------------------------------------------------------------------------------- el aro de la cara, con lo que va a decir */
export const AroE: React.FC<Base & { cx?: number; cy?: number; r?: number; texto?: string; lado?: string }> = ({ cx = 50, cy = 40, r = 20, texto = '', lado = 'der', pielE }) => {
  const { P, clase, css, mide, brinca, t, s, W, cu } = usar({ x: cx, y: cy, pielE }), R = (W * r) / 100 / cu.U, q = io(clamp((t - 0.02) / 0.42)), g = t - 0.35, giro = t * 34, w = mide(texto, 44) + 60, n = Math.round(texto.length * clamp((t - 0.42) / 0.4)), sx = lado === 'izq' ? -1 : 1, px = sx * R * 0.5, abre = tope(brinca(g + 0.1));
  return <AbsoluteFill className={clase}><style>{css}</style><Hoja cu={cu} uid="aro" o={1 - s}>
    <g transform={`rotate(-90) scale(${1 + 0.05 * s + 0.03 * chispa(t - 0.44, 9)})`}><L d={arco(0, 0, R, 0, 359.9)} m="a" w={P.acabado === 'linea' ? 7 : 15} q={q} /></g>
    <g transform={`rotate(${giro})`} opacity={clamp((t - 0.4) / 0.2)}><path d={arco(0, 0, R + 22, 0, 64)} fill="none" stroke={rgba(P.tinta, 0.9)} strokeWidth={5} strokeLinecap="round" /><path d={arco(0, 0, R + 22, 180, 244)} fill="none" stroke={rgba(P.tinta, 0.9)} strokeWidth={5} strokeLinecap="round" /></g>
    {texto && abre > 0.01 && <g transform={`translate(${px} ${-R * 0.9})`}><Placa x={sx > 0 ? 0 : -w * abre} y={-42} w={w * abre} h={84} /><Letrero x={sx > 0 ? 30 : -w + 30} y={2} px={44} ancla="start" color={placaDe(P).letra}>{texto.slice(0, n)}</Letrero></g>}
  </Hoja></AbsoluteFill>;
};
